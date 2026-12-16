// Episode build pipeline (voice first, visuals follow the voice).
// Usage: node engine/build.js <episodeDir> <step>      (one step per call)
//   tts      Niwat voice per line  -> work/voice/*.wav
//   timing   scene/line/subtitle times -> work/timing.json + <ep>/timing.js
//   stills   preview stills -> work/stills (times: STILLS="5 12 30")
//   frames   render JPEG frames (24 fps, 1080x1920) -> work/frames
//   hook     transparent overlays: hook.html (0.15-3.7 s), title.html (4 s to end of opening), closing.html (on closing clip)
//   audio    music bed + SFX + voice -> work/bed.wav, work/voice.wav
//   body     frames + audio -> work/body.mp4 (-16 LUFS)
//   compose  OPENING=<clip> [CLOSING=<clip>] -> <ep>/../EPn_final.mp4
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const EP = path.resolve(process.argv[2] || '.');
const step = process.argv[3];
const WORK = path.join(EP, 'work');
const ENGINE = __dirname;
const S = JSON.parse(fs.readFileSync(path.join(EP, 'script.json'), 'utf8'));
fs.mkdirSync(path.join(WORK, 'voice'), { recursive: true });
const run = (cmd, args) => execFileSync(cmd, args, { stdio: 'inherit' });
const wavPath = (sid, i) => path.join(WORK, 'voice', `${sid}_${i}.wav`);
const dur = f => Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).toString());

async function tts() {
  const { MsEdgeTTS, OUTPUT_FORMAT } = require('msedge-tts');
  const { HttpsProxyAgent } = require('https-proxy-agent');
  const agent = process.env.HTTPS_PROXY ? new HttpsProxyAgent(process.env.HTTPS_PROXY) : undefined;
  for (const sc of S.scenes) for (const [i, ln] of sc.lines.entries()) {
    const out = wavPath(sc.id, i);
    const stamp = out + '.txt';
    if (fs.existsSync(out) && fs.existsSync(stamp) && fs.readFileSync(stamp, 'utf8') === ln.say + '|' + S.rate) continue;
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
    fs.writeFileSync(stamp, ln.say + '|' + S.rate);
    console.log(`${sc.id}_${i}  ${dur(out).toFixed(2)}s  ${ln.say}`);
  }
}

function chunks(text, max = 24) {
  const out = []; let cur = '';
  for (const w of text.split(' ')) {
    if (cur && (cur + ' ' + w).length > max) { out.push(cur); cur = w; } else cur = cur ? cur + ' ' + w : w;
  }
  if (cur) out.push(cur);
  return out;
}

function timing() {
  let c = 0; const scenes = {}; const subs = []; const voice = []; const sfx = [];
  for (const [si, sc] of S.scenes.entries()) {
    const start = c; let cur = start + S.lead; const lines = [];
    if (si > 0) sfx.push({ type: 'whoosh', at: +start.toFixed(3) });
    for (const [i, ln] of sc.lines.entries()) {
      const d = dur(wavPath(sc.id, i));
      lines.push({ a: +cur.toFixed(3), b: +(cur + d).toFixed(3), show: ln.show });
      voice.push({ file: wavPath(sc.id, i), at: +cur.toFixed(3) });
      if (ln.sfx) sfx.push({ type: ln.sfx, at: +cur.toFixed(3) });
      const parts = chunks(ln.show); const total = parts.reduce((s, p) => s + p.length, 0);
      let a = cur;
      for (const p of parts) { const l = d * p.length / total; subs.push({ a: +a.toFixed(3), b: +(a + l).toFixed(3), text: p }); a += l; }
      cur += d + S.gap;
    }
    const end = cur - S.gap + (sc.extra || 0) + S.tail;
    scenes[sc.id] = { start: +start.toFixed(3), end: +end.toFixed(3), lines };
    c = end;
  }
  const last = S.scenes[S.scenes.length - 1].id;
  for (let i = 0; i < 7; i++) sfx.push({ type: 'tick', at: +(scenes[last].start + 0.3 + i * 0.2).toFixed(3) });
  const T = { total: +c.toFixed(3), scenes, subs, voice, sfx };
  fs.writeFileSync(path.join(WORK, 'timing.json'), JSON.stringify(T, null, 1));
  fs.writeFileSync(path.join(EP, 'timing.js'), 'window.TIMING = ' + JSON.stringify({ total: T.total, scenes, subs }) + ';\n');
  for (const [id, s] of Object.entries(scenes)) console.log(id, s.start, '→', s.end, `(${(s.end - s.start).toFixed(1)}s)`);
  console.log('total body', T.total.toFixed(2), 's');
}

const total = () => JSON.parse(fs.readFileSync(path.join(WORK, 'timing.json'), 'utf8')).total;
const steps = {
  tts, timing,
  stills: () => run('node', [path.join(ENGINE, 'render.js'), EP, 'stills', path.join(WORK, 'stills'), ...(process.env.STILLS || '1 5 10').split(' ')]),
  frames: () => { fs.rmSync(path.join(WORK, 'frames'), { recursive: true, force: true }); run('node', [path.join(ENGINE, 'render.js'), EP, 'frames', path.join(WORK, 'frames'), String(total()), '4']); },
  hook: () => {
    run('node', [path.join(ENGINE, 'render.js'), EP, 'hook', path.join(WORK, 'hook.png'), 'hook.html']);
    for (const f of ['title', 'closing']) if (fs.existsSync(path.join(EP, f + '.html'))) run('node', [path.join(ENGINE, 'render.js'), EP, 'hook', path.join(WORK, f + '.png'), f + '.html']);
  },
  audio: () => run('python3', [path.join(ENGINE, 'music.py'), path.join(WORK, 'timing.json'), path.join(WORK, 'bed.wav'), path.join(WORK, 'voice.wav')]),
  body: () => run('ffmpeg', ['-v', 'error', '-y', '-framerate', '24', '-i', path.join(WORK, 'frames', '%05d.jpg'),
    '-i', path.join(WORK, 'voice.wav'), '-i', path.join(WORK, 'bed.wav'), '-filter_complex',
    '[2:a]volume=-13dB[b];[1:a][b]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[a]',
    '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p',
    '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', path.join(WORK, 'body.mp4')]),
  compose: () => {
    // OPENING=<host clip> [CLOSING=<host clip>]: opening (+hook/title overlays) -> body -> closing (+closing overlay).
    // With CLOSING, the body is cut where its last scene (the end card) starts; the closing clip replaces it.
    const op = process.env.OPENING; if (!op) throw new Error('set OPENING=<host clip>');
    const cl = process.env.CLOSING;
    const T = JSON.parse(fs.readFileSync(path.join(WORK, 'timing.json'), 'utf8'));
    const lastStart = Object.values(T.scenes).slice(-1)[0].start;
    const bodyDur = cl ? lastStart : dur(path.join(WORK, 'body.mp4'));
    const od = dur(op), out = path.join(EP, '..', `${S.name}_final.mp4`), X = 0.35;
    const args = ['-v', 'error', '-y', '-i', op, '-i', path.join(WORK, 'body.mp4')];
    const fc = [`[0:v]scale=1080:1920:flags=lanczos,fps=24,setsar=1,format=yuv420p,trim=duration=${od},setpts=PTS-STARTPTS[op0]`];
    let n = 2;
    const overlay = (src, dst, file, tin, tout, len) => {
      args.push('-loop', '1', '-t', String(len), '-i', path.join(WORK, file));
      const fades = `fade=t=in:st=${tin}:d=0.3:alpha=1` + (tout ? `,fade=t=out:st=${tout}:d=0.3:alpha=1` : '');
      fc.push(`[${n}:v]format=rgba,fps=24,${fades}[ov${n}]`, `[${src}][ov${n}]overlay=0:0:shortest=1,format=yuv420p[${dst}]`);
      n++;
    };
    const ov = [['hook.png', 0.15, 3.4], ['title.png', 4.0, null]].filter(([f]) => fs.existsSync(path.join(WORK, f)));
    ov.forEach(([f, tin, tout], i) => overlay(`op${i}`, `op${i + 1}`, f, tin, tout, od));
    fc.push(`[op${ov.length}]setpts=PTS-STARTPTS[v0]`,
      `[1:v]fps=24,setsar=1,format=yuv420p,trim=duration=${bodyDur},setpts=PTS-STARTPTS[v1]`,
      `[v0][v1]xfade=transition=slideup:duration=${X}:offset=${(od - X).toFixed(3)}[vA]`,
      `[0:a]atrim=duration=${od},loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,aformat=channel_layouts=stereo[a0]`,
      `[1:a]atrim=duration=${bodyDur},aformat=sample_rates=48000:channel_layouts=stereo[a1]`,
      `[a0][a1]acrossfade=d=${X}[aA]`);
    if (cl) {
      const cd = dur(cl), ci = n; args.push('-i', cl); n++;
      fc.push(`[${ci}:v]scale=1080:1920:flags=lanczos,fps=24,setsar=1,format=yuv420p,trim=duration=${cd},setpts=PTS-STARTPTS[cl0]`);
      if (fs.existsSync(path.join(WORK, 'closing.png'))) overlay('cl0', 'cl1', 'closing.png', 0.8, null, cd); else fc.push('[cl0]null[cl1]');
      fc.push(`[vA][cl1]xfade=transition=slideup:duration=${X}:offset=${(od + bodyDur - 2 * X).toFixed(3)}[v]`,
        `[${ci}:a]atrim=duration=${cd},loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,aformat=channel_layouts=stereo[a2]`,
        `[aA][a2]acrossfade=d=${X}[a]`);
    } else fc.push('[vA]null[v]', '[aA]anull[a]');
    run('ffmpeg', [...args, '-filter_complex', fc.join(';'), '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18',
      '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out]);
    console.log('wrote', out, cl ? '(with closing)' : '');
  },
};
if (!steps[step]) { console.log('unknown step:', step, '| steps:', Object.keys(steps).join(' ')); process.exit(1); }
Promise.resolve(steps[step]()).catch(e => { console.error(e.message); process.exit(1); });
