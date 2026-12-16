// Shared helpers for episode scenes. Load after timing.js; the episode defines window.renderEp(t).
const $ = id => document.getElementById(id);
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const ease = p => 1 - Math.pow(1 - p, 3);
const back = p => { const c = 1.70158, d = c + 1; return 1 + d * Math.pow(p - 1, 3) + c * Math.pow(p - 1, 2); };
const prog = (t, a, d) => clamp((t - a) / d);
function show(el, t, t0, dur = 0.45, dy = 26) {
  const p = ease(prog(t, t0, dur));
  el.style.opacity = p; el.style.transform = `translateY(${(1 - p) * dy}px)`;
}
function pop(el, t, t0, dur = 0.5) {
  const p = prog(t, t0, dur); const s = p <= 0 ? 0.6 : back(p) * 0.4 + 0.6;
  el.style.opacity = clamp(p * 3); el.style.transform = `scale(${s})`;
}

// ---- timing (from the voice track) ----
const TM = window.TIMING, SCN = TM.scenes, SIDS = Object.keys(SCN);
const St = id => SCN[id].start, En = id => SCN[id].end;
const L = (id, k, f = 0) => { const l = SCN[id].lines[k]; return l.a + f * (l.b - l.a); };
const LE = (id, k) => SCN[id].lines[k].b;
const inScene = (t, id) => t >= St(id) && t < En(id);
function sceneOpacity(t, id) {
  const last = id === SIDS[SIDS.length - 1];
  const a = St(id), b = last ? 1e9 : En(id);
  const fin = a === 0 ? 1 : clamp((t - a) / 0.3), fout = clamp((b - t) / 0.3);
  return Math.min(fin, fout);
}

// ---- belt + 2 pulleys drawing (needs the standard #diagram SVG ids) ----
const DG = { Y: 140, XT: 150, XH: 510 };
function tang(x1, r1, x2, r2, sgn) {
  const d = x2 - x1, nx = (r1 - r2) / d, ny = sgn * Math.sqrt(1 - nx * nx);
  return [[x1 + r1 * nx, DG.Y + r1 * ny], [x2 + r2 * nx, DG.Y + r2 * ny]];
}
function drawBelt(rH, rT, lagCol = '#16181c', cols = {}) {
  const { Y, XT, XH } = DG, off = 7, RH = rH + off, RT = rT + off;
  const [a1, a2] = tang(XT, RT, XH, RH, -1), [b1, b2] = tang(XT, RT, XH, RH, +1);
  const f = p => p[0].toFixed(2) + ' ' + p[1].toFixed(2);
  const set = (id, d) => { const e = $(id); e.setAttribute('d', d); e.setAttribute('stroke', cols[id] || '#3a3f47'); };
  set('bTop', `M ${f(a1)} L ${f(a2)}`);
  set('bHead', `M ${f(a2)} A ${RH} ${RH} 0 ${rH >= rT ? 1 : 0} 1 ${f(b2)}`);
  set('bBot', `M ${f(b2)} L ${f(b1)}`);
  set('bTail', `M ${f(b1)} A ${RT} ${RT} 0 ${rH >= rT ? 0 : 1} 1 ${f(a1)}`);
  $('pulleys').innerHTML = [[XT, rT], [XH, rH]].map(([x, r]) =>
    `<circle cx="${x}" cy="${Y}" r="${r}" fill="${lagCol}"/>` +
    `<circle cx="${x}" cy="${Y}" r="${r - 8}" fill="#9aa6b6"/>` +
    `<circle cx="${x}" cy="${Y}" r="${r - 18}" fill="none" stroke="#7c8899" stroke-width="3"/>` +
    `<circle cx="${x}" cy="${Y}" r="9" fill="#2b3340"/>`).join('');
}
function line(id, x1, y1, x2, y2) { const e = $(id); e.setAttribute('x1', x1); e.setAttribute('y1', y1); e.setAttribute('x2', x2); e.setAttribute('y2', y2); }
function place(id, x, y) { const e = $(id); e.setAttribute('x', x); e.setAttribute('y', y); }

// ---- end card (#e1..#e7, #sb, #ft in the last scene) ----
function endCard(t, sid) {
  ['e1', 'e2', 'e3', 'e4', 'e5', 'e6', 'e7'].forEach((id, i) => show($(id), t, St(sid) + 0.3 + i * 0.2, 0.4, 20));
  const nx = document.querySelector('.ep.nxt');
  const on = t >= L(sid, 1) && t < LE(sid, 1) + 0.3;
  if (nx) nx.style.boxShadow = on ? `0 0 ${18 + 10 * Math.sin((t - L(sid, 1)) * 8)}px #ffd400` : 'none';
  pop($('sb'), t, L(sid, 2), 0.5);
  if (t > L(sid, 2) + 0.5) $('sb').style.transform = `scale(${1 + 0.035 * Math.sin((t - L(sid, 2)) * 6)})`;
  show($('ft'), t, L(sid, 3));
}

function render(t) {
  for (const k of SIDS) $(k).style.opacity = sceneOpacity(t, k);
  window.renderEp(t);
  const s = TM.subs.find(x => t >= x.a && t < x.b + 0.12);
  const sub = $('subt');
  if (s) { sub.textContent = s.text; sub.style.opacity = 1; } else sub.style.opacity = 0;
}
window.render = render;

// ---- belt around any sequence of pulleys ----
// circles: [{x, y, r, s}] in travel order, s = +1 clockwise on screen, -1 counter-clockwise.
// Returns { lines: 'M..', arcs: 'M..', full: 'M..' } (closed loop).
function beltPath(circles, off = 0) {
  const C = circles.map(c => ({ ...c, R: c.s * (c.r + off) }));
  const N = C.length, tang = [];
  for (let i = 0; i < N; i++) {
    const a = C[i], b = C[(i + 1) % N];
    const vx = b.x - a.x, vy = b.y - a.y, Lv = Math.hypot(vx, vy), ux = vx / Lv, uy = vy / Lv;
    const k = (a.R - b.R) / Lv, q = Math.sqrt(Math.max(0, 1 - k * k));
    let best;
    for (const sg of [1, -1]) {
      const nx = k * ux - sg * q * uy, ny = k * uy + sg * q * ux;
      const p1 = [a.x + a.R * nx, a.y + a.R * ny], p2 = [b.x + b.R * nx, b.y + b.R * ny];
      const dx = p2[0] - p1[0], dy = p2[1] - p1[1];
      if (dx * -ny + dy * nx > 0) best = [p1, p2];
    }
    tang.push(best);
  }
  const f = p => p[0].toFixed(2) + ' ' + p[1].toFixed(2);
  let lines = '', arcs = '', full = 'M ' + f(tang[N - 1][1]);
  for (let i = 0; i < N; i++) {
    const c = C[i], pin = tang[(i - 1 + N) % N][1], pout = tang[i][0], r = Math.abs(c.R);
    let a1 = Math.atan2(pin[1] - c.y, pin[0] - c.x), a2 = Math.atan2(pout[1] - c.y, pout[0] - c.x);
    let sweep = c.s > 0 ? a2 - a1 : a1 - a2; while (sweep < 0) sweep += 2 * Math.PI;
    const arc = `A ${r.toFixed(2)} ${r.toFixed(2)} 0 ${sweep > Math.PI ? 1 : 0} ${c.s > 0 ? 1 : 0} ${f(pout)}`;
    arcs += `M ${f(pin)} ${arc} `; lines += `M ${f(tang[i][0])} L ${f(tang[i][1])} `;
    full += ` ${arc} L ${f(tang[i][1])}`;
  }
  return { lines, arcs, full };
}
function pulleySvg(c, lag = '#16181c') {
  return `<circle cx="${c.x}" cy="${c.y}" r="${c.r}" fill="${lag}"/><circle cx="${c.x}" cy="${c.y}" r="${Math.max(4, c.r - 6)}" fill="#9aa6b6"/><circle cx="${c.x}" cy="${c.y}" r="${Math.max(3, c.r / 4)}" fill="#2b3340"/>`;
}
