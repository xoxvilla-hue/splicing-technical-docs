// EP1 build pipeline (voice first, visuals follow the voice).
// Usage: node build.js <step>   step = tts | timing   (one step per call)
// Work files go to $WORK (default: ./work, git-ignored).
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const DIR = __dirname;
const WORK = process.env.WORK || path.join(DIR, 'work');
const S = JSON.parse(fs.readFileSync(path.join(DIR, 'script.json'), 'utf8'));
fs.mkdirSync(path.join(WORK, 'voice'), { recursive: true });

const wavPath = (sid, i) => path.join(WORK, 'voice', `${sid}_${i}.wav`);
const dur = f => Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).toString());

async function tts() {
  const { MsEdgeTTS, OUTPUT_FORMAT } = require('msedge-tts');
  const { HttpsProxyAgent } = require('https-proxy-agent');
  const agent = process.env.HTTPS_PROXY ? new HttpsProxyAgent(process.env.HTTPS_PROXY) : undefined;
  for (const sc of S.scenes) {
    for (const [i, ln] of sc.lines.entries()) {
      const out = wavPath(sc.id, i);
      if (fs.existsSync(out)) continue;
      let buf;
      for (let attempt = 1; attempt <= 4 && !buf; attempt++) {
        try {
          const t = new MsEdgeTTS(agent ? { agent } : {});
          await t.setMetadata(S.voice, OUTPUT_FORMAT.AUDIO_24KHZ_96KBITRATE_MONO_MP3);
          const { audioStream } = t.toStream(ln.say, { rate: S.rate });
          buf = await new Promise((res, rej) => {
            const parts = [];
            audioStream.on('data', d => parts.push(d));
            audioStream.on('end', () => res(Buffer.concat(parts)));
            audioStream.on('error', rej);
          });
          t.close && t.close();
          if (!buf.length) throw new Error('empty audio');
        } catch (e) {
          buf = undefined;
          console.log(`retry ${sc.id}_${i} (${attempt}): ${e.message}`);
          await new Promise(r => setTimeout(r, 1000 * attempt));
        }
      }
      if (!buf) throw new Error(`TTS failed: ${sc.id}_${i}`);
      const mp3 = out.replace(/\.wav$/, '.mp3');
      fs.writeFileSync(mp3, buf);
      execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', mp3, '-af',
        'silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse',
        '-ar', '48000', '-ac', '2', out]);
      console.log(`${sc.id}_${i}  ${dur(out).toFixed(2)}s  ${ln.say}`);
    }
  }
}

// split display text into chunks of <= 24 chars at spaces
function chunks(text, max = 24) {
  const words = text.split(' '); const out = []; let cur = '';
  for (const w of words) {
    if (cur && (cur + ' ' + w).length > max) { out.push(cur); cur = w; } else cur = cur ? cur + ' ' + w : w;
  }
  if (cur) out.push(cur);
  return out;
}

function timing() {
  let c = 0; const scenes = {}; const subs = []; const voice = [];
  for (const sc of S.scenes) {
    const start = c; let cur = start + S.lead; const lines = [];
    for (const [i, ln] of sc.lines.entries()) {
      const f = wavPath(sc.id, i); const d = dur(f);
      lines.push({ a: +cur.toFixed(3), b: +(cur + d).toFixed(3), show: ln.show });
      voice.push({ file: f, at: +cur.toFixed(3) });
      const parts = chunks(ln.show); const total = parts.reduce((s, p) => s + p.length, 0);
      let a = cur;
      for (const p of parts) { const l = d * p.length / total; subs.push({ a: +a.toFixed(3), b: +(a + l).toFixed(3), text: p }); a += l; }
      cur += d + S.gap;
    }
    const end = cur - S.gap + (sc.extra || 0) + S.tail;
    scenes[sc.id] = { start: +start.toFixed(3), end: +end.toFixed(3), lines };
    c = end;
  }
  const T = { total: +c.toFixed(3), scenes, subs, voice };
  fs.writeFileSync(path.join(WORK, 'timing.json'), JSON.stringify(T, null, 1));
  fs.writeFileSync(path.join(DIR, 'timing.js'), 'window.TIMING = ' + JSON.stringify({ total: T.total, scenes, subs }) + ';\n');
  for (const [id, s] of Object.entries(scenes)) console.log(id, s.start, '→', s.end, `(${(s.end - s.start).toFixed(1)}s)`);
  console.log('total body', T.total.toFixed(2), 's');
}

const step = process.argv[2];
({ tts, timing }[step] || (() => { console.log('unknown step', step); process.exit(1); }))();
