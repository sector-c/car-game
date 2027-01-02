// The map from above and the strip with heights and speed. Draws only: main.js decides what a drag or a click does.
import { STEP } from './course.js';
import { closings } from './network.js';

/** Slow is red, fast is blue, in between yellow. */
export const speedColor = v => { const t = Math.min(Math.max((v - 50) / 130, 0), 1); return `hsl(${t < .5 ? 8 + t * 2 * 40 : 48 + (t - .5) * 2 * 160} ${t < .5 ? 82 : 72}% ${t < .5 ? 52 : 48}%)`; };

const ready = canvas => {
  const ratio = Math.min(devicePixelRatio || 1, 2), w = canvas.clientWidth, h = canvas.clientHeight, g = canvas.getContext('2d');
  if (canvas.width !== Math.round(w * ratio) || canvas.height !== Math.round(h * ratio)) { canvas.width = Math.round(w * ratio); canvas.height = Math.round(h * ratio); }
  g.setTransform(ratio, 0, 0, ratio, 0, 0);
  g.clearRect(0, 0, w, h);
  g.font = '600 14px "Barlow Semi Condensed", "Arial Narrow", sans-serif';
  const css = getComputedStyle(document.body), probe = name => { probe.el ??= document.body.appendChild(Object.assign(document.createElement('i'), { hidden: true })); probe.el.style.color = `var(--${name})`; return getComputedStyle(probe.el).color; };
  const ink = Object.fromEntries(['ink', 'quiet', 'line', 'grid', 'road', 'hot', 'sheet', 'panel'].map(n => [n, probe(n)]));
  probe.el.remove();
  return { g, w, h, ink, css };
};

export class Plan {
  constructor(canvas) { this.canvas = canvas; this.zoom = .4; this.x = 0; this.z = 0; }

  toScreen(x, z) { return [(x - this.x) * this.zoom + this.canvas.clientWidth / 2, (z - this.z) * this.zoom + this.canvas.clientHeight / 2]; }
  toWorld(u, v) { return { x: (u - this.canvas.clientWidth / 2) / this.zoom + this.x, z: (v - this.canvas.clientHeight / 2) / this.zoom + this.z }; }

  fit(points) {
    if (!points.length) { this.x = this.z = 0; this.zoom = .6; return; }
    const xs = points.map(p => p.x), zs = points.map(p => p.z), lo = [Math.min(...xs), Math.min(...zs)], hi = [Math.max(...xs), Math.max(...zs)];
    this.x = (lo[0] + hi[0]) / 2; this.z = (lo[1] + hi[1]) / 2;
    this.zoom = Math.min((this.canvas.clientWidth - 90) / (hi[0] - lo[0] + 40), (this.canvas.clientHeight - 130) / (hi[1] - lo[1] + 40), 3);
  }

  /** Where the marker of an opening stands: beside the road, at the same distance on screen whatever the zoom. */
  sign(o) { const c = this.course, s = o.from ?? o.s, p = c.at(s, (o.side || 1) * (c.at(s).width / 2 + 17 / this.zoom)); return { x: p.x, z: p.z }; }

  draw({ course, way, sketch, selected, on, run, stroke, hover, look }) {
    this.course = course;
    const { g, w, h, ink } = ready(this.canvas), a = this.toWorld(0, 0), b = this.toWorld(w, h);
    const big = [50, 100, 200, 500, 1000, 2000].find(s => s * this.zoom > 70) ?? 5000;
    g.lineWidth = 1; g.strokeStyle = ink.grid;
    g.beginPath();
    for (let x = Math.ceil(a.x / big) * big; x < b.x; x += big) { const [u] = this.toScreen(x, 0); g.moveTo(u, 0); g.lineTo(u, h); }
    for (let z = Math.ceil(a.z / big) * big; z < b.z; z += big) { const [, v] = this.toScreen(0, z); g.moveTo(0, v); g.lineTo(w, v); }
    g.stroke();
    g.strokeStyle = g.fillStyle = ink.quiet; g.lineWidth = 2; g.textAlign = 'right';
    g.beginPath(); g.moveTo(w - 16 - big * this.zoom, h - 16); g.lineTo(w - 16, h - 16); g.stroke();
    g.fillText(`${big} m`, w - 16, h - 24);
    g.lineCap = 'round'; g.lineJoin = 'round';
    if (course) {
      const c = course, p = Array.from({ length: c.n }, (_, i) => this.toScreen(c.x[i], c.z[i]));
      const speed = c.roads.map(r => []);                 // of the chosen way, on each of its roads
      if (run) if (way === c) speed[0] = run.speed; else way.parts.forEach(([r, i], k) => { for (const j of [i - 1, i, i + 1]) speed[r + 1][j] ??= run.speed[k]; speed[r + 1][i] = run.speed[k]; });
      const trace = (points, color, wide, dash = []) => { g.strokeStyle = color; g.lineWidth = wide; g.setLineDash(dash); g.beginPath(); points.forEach((q, i) => g[i ? 'lineTo' : 'moveTo'](...this.toScreen(q.x, q.z))); g.stroke(); g.setLineDash([]); };
      for (const o of c.openings) if (o.line.length) for (const line of [o.line, o.other ?? []]) { g.lineCap = 'butt'; trace(line, ink.road, Math.max(o.w * this.zoom, 4) + 4); trace(line, ink.grid, Math.max(o.w * this.zoom, 4)); g.lineCap = 'round'; }
      c.branches.forEach((b, r) => {
        const line = b.x.map((x, i) => ({ x, z: b.z[i] }));
        trace(line, ink.road, Math.max(b.w * this.zoom, 4) + 5);
        for (let i = 0; i < b.n - 1; i += 2) trace(line.slice(i, i + 3), speed[r + 1][i] === undefined ? ink.sheet : speedColor(speed[r + 1][i]), Math.max(b.width[i] * this.zoom, 4));
      });
      const band = (extra, color) => { g.strokeStyle = color; for (let i = 0; i < c.n - 1; i += 2) { const e = Math.min(i + 2, c.n - 1); g.lineWidth = Math.max(c.width[i] * this.zoom, 5) + extra; g.beginPath(); g.moveTo(...p[i]); g.lineTo(...p[Math.min(i + 1, c.n - 1)]); g.lineTo(...p[e]); g.stroke(); } };
      band(5, ink.road);
      const paint = i => {
        g.strokeStyle = speed[0][i] === undefined ? ink.sheet : speedColor(speed[0][i]);
        g.lineWidth = Math.max(c.width[i] * this.zoom, 5);
        g.beginPath(); g.moveTo(...p[i]); g.lineTo(...p[Math.min(i + 1, c.n - 1)]); g.lineTo(...p[Math.min(i + 2, c.n - 1)]); g.stroke();
      };
      for (let i = 0; i < c.n - 1; i += 2) paint(i);
      for (const q of c.crossings) {                      // the upper road goes on top, between the two lines of its parapets
        const from = Math.max(Math.floor((q.over - q.half) / STEP / 2) * 2, 0), to = Math.min(Math.ceil((q.over + q.half) / STEP), c.n - 2);
        g.lineCap = 'butt';
        for (const wide of [9, 0]) for (let i = from; i < to; i += 2) if (wide) { g.strokeStyle = q.ok ? q.tunnel ? ink.road : ink.ink : ink.hot; g.lineWidth = Math.max(c.width[i] * this.zoom, 5) + wide; g.beginPath(); g.moveTo(...p[i]); g.lineTo(...p[i + 1]); g.lineTo(...p[Math.min(i + 2, c.n - 1)]); g.stroke(); } else paint(i);
        g.lineCap = 'round';
        if (q.ok && q.tunnel) q.ends.forEach((k, end) => {  // the mouths of a tunnel, and the road between them dashed
          const m = c.at(k * STEP), [u, v] = p[k], cos = Math.cos(m.heading), sin = Math.sin(m.heading), w = Math.max(m.width * this.zoom, 5) / 2 + 7, t = end ? 1 : -1;
          g.strokeStyle = ink.ink; g.lineWidth = 3; g.beginPath(); g.moveTo(u - cos * w + sin * 6 * t, v - sin * w - cos * 6 * t); g.lineTo(u - cos * (w - 4), v - sin * (w - 4)); g.lineTo(u + cos * (w - 4), v + sin * (w - 4)); g.lineTo(u + cos * w + sin * 6 * t, v + sin * w - cos * 6 * t); g.stroke();
        });
      }
      // Loose surfaces are speckled.
      g.fillStyle = '#0007';
      for (let i = 0; i < c.n; i += Math.max(2, Math.round(5 / this.zoom / STEP))) if (c.surface[i] !== 'Tarmac') { g.beginPath(); g.arc(p[i][0], p[i][1], 1.5, 0, 7); g.fill(); }
      for (const b of c.branches) if (b.s !== 'Tarmac') for (let i = 0; i < b.n; i += Math.max(2, Math.round(5 / this.zoom / STEP))) { g.beginPath(); g.arc(...this.toScreen(b.x[i], b.z[i]), 1.5, 0, 7); g.fill(); }
      for (const q of closings(c, way)) trace([q.a, q.b], ink.hot, 4);
      g.strokeStyle = ink.line; g.lineWidth = 1.5; g.setLineDash([4, 5]);
      g.beginPath(); sketch.points.forEach((q, i) => g[i ? 'lineTo' : 'moveTo'](...this.toScreen(q.x, q.z))); if (c.loop) g.closePath(); g.stroke(); g.setLineDash([]);
      // Direction of travel, start and finish.
      const label = (text, s, side) => { const q = c.at(s, side * (c.at(s).width / 2)), [u, v] = this.toScreen(q.x, q.z), cos = Math.cos(q.heading) * side, sin = Math.sin(q.heading) * side; g.fillStyle = ink.ink; g.textAlign = cos < -.3 ? 'right' : cos > .3 ? 'left' : 'center'; g.textBaseline = 'middle'; g.fillText(text, u + cos * 20, v + sin * 20); };
      const arrow = s => { const q = c.at(s), [u, v] = this.toScreen(q.x, q.z); g.save(); g.translate(u, v); g.rotate(q.heading); g.fillStyle = ink.ink; g.beginPath(); g.moveTo(0, -11); g.lineTo(8, 7); g.lineTo(0, 3); g.lineTo(-8, 7); g.fill(); g.restore(); };
      arrow(c.loop ? 0 : 12);
      label(c.loop ? 'Start and finish' : 'Start', c.loop ? 0 : 12, -1);
      if (!c.loop) label('Finish', c.length - 4, 1);
      for (const q of c.corners) { const m = c.at(q.apex), t = q.side === 'right' ? -1 : 1, e = c.at(q.apex, t * (m.width / 2)), [u, v] = this.toScreen(e.x, e.z); if (q.end - q.start < 5) continue; g.fillStyle = ink.quiet; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(`${q.radius.toFixed(0)} m`, u + Math.cos(m.heading) * t * 24, v + Math.sin(m.heading) * t * 17); }
      for (const [i, m] of (sketch.marks ?? []).entries()) { const q = c.at(m.at), [u, v] = this.toScreen(q.x, q.z); g.strokeStyle = ink.ink; g.fillStyle = ink.hot; g.lineWidth = 2; g.beginPath(); g.moveTo(u, v); g.lineTo(u, v - 30); g.stroke(); g.beginPath(); g.moveTo(u, v - 30); g.lineTo(u + 18, v - 23); g.lineTo(u, v - 16); g.fill(); g.textAlign = 'left'; g.fillStyle = ink.ink; g.fillText(i + 1, u + 20, v - 23); }
      if (look !== null && look !== undefined) { const q = c.at(look), [u, v] = this.toScreen(q.x, q.z); g.strokeStyle = ink.hot; g.lineWidth = 3; g.beginPath(); g.arc(u, v, 24, 0, 7); g.stroke(); }
    }
    const dot = (q, mine, size = 7) => {
      const [u, v] = this.toScreen(q.x, q.z);
      g.beginPath(); g.arc(u, v, mine ? 10 : size, 0, 7);
      g.fillStyle = mine ? ink.hot : ink.panel; g.fill();
      g.strokeStyle = mine ? ink.panel : ink.ink; g.lineWidth = 2; g.stroke();
    };
    sketch.points.forEach((q, i) => dot(q, on === null && i === selected));
    sketch.branches.forEach((b, k) => { b.points.forEach((q, i) => dot(q, on === k && i === selected)); for (const end of [b.leave, b.join]) { const [u, v] = this.toScreen(end.x, end.z); g.fillStyle = ink.panel; g.strokeStyle = ink.ink; g.lineWidth = 2; g.beginPath(); g.moveTo(u, v - 10); g.lineTo(u + 10, v); g.lineTo(u, v + 10); g.lineTo(u - 10, v); g.closePath(); g.fill(); g.stroke(); } });
    if (course) for (const o of course.openings) { const q = this.sign(o), [u, v] = this.toScreen(q.x, q.z); g.fillStyle = o.wrong ? ink.hot : ink.panel; g.strokeStyle = ink.ink; g.lineWidth = 2; g.beginPath(); g.rect(u - 8, v - 8, 16, 16); g.fill(); g.stroke(); }
    if (hover) { g.beginPath(); g.arc(...this.toScreen(hover.x, hover.z), 7, 0, 7); g.strokeStyle = ink.hot; g.lineWidth = 2.5; g.stroke(); }
    if (stroke?.length > 1) { g.strokeStyle = ink.hot; g.lineWidth = 4; g.beginPath(); stroke.forEach((q, i) => g[i ? 'lineTo' : 'moveTo'](...this.toScreen(q.x, q.z))); g.stroke(); }
  }
}

export class Profile {
  constructor(canvas) { this.canvas = canvas; this.held = null; }

  /** The range of heights shown. It stays still while a point is dragged. */
  range(c) {
    if (this.held) return this.held;
    const lo = Math.min(...c.y), hi = Math.max(...c.y), pad = Math.max((hi - lo) * .15, 6);
    return [lo - pad, hi + pad];
  }

  /** The points that the chosen way passes, and where on it. */
  dots(w) {
    if (!w.parts) return w.knots.map((s, i) => ({ s, i, on: null }));
    const all = [], main = w.taken[0].main;
    for (const [on, knots] of [[null, main.knots], ...main.branches.map((b, k) => [k, b.knots])]) knots.forEach((s, i) => { const k = w.parts.findIndex(([r, j]) => r === (on ?? -1) && Math.abs(j - s / STEP) < 2); if (k >= 0) all.push({ s: k * STEP, i, on }); });
    return all;
  }

  place(c, s, y) { const [lo, hi] = this.range(c), w = this.canvas.clientWidth, h = this.canvas.clientHeight; return [14 + s / c.length * (w - 28), h - 24 - (y - lo) / (hi - lo) * (h - 46)]; }

  draw({ course: c, selected, on, run }) {
    const { g, w, h, ink } = ready(this.canvas);
    if (!c) return;
    const line = (key, color, width, fill) => { g.beginPath(); for (let i = 0; i < c.n; i++) g[i ? 'lineTo' : 'moveTo'](...key(i)); if (fill) { g.lineTo(w - 14, h - 24); g.lineTo(14, h - 24); g.fillStyle = color; g.fill(); } else { g.strokeStyle = color; g.lineWidth = width; g.stroke(); } };
    line(i => this.place(c, i * STEP, c.y[i]), ink.grid, 0, true);
    if (run) for (let i = 0; i < c.n - 1; i++) { g.strokeStyle = speedColor(run.speed[i]); g.lineWidth = 4; g.beginPath(); g.moveTo(...this.place(c, i * STEP, c.y[i])); g.lineTo(...this.place(c, i * STEP + STEP, c.y[i + 1])); g.stroke(); } else line(i => this.place(c, i * STEP, c.y[i]), ink.road, 3);
    for (const q of c.crossings) {                        // the road that passes below, and how high this one has to be
      const low = c.y[Math.floor(q.under / STEP)], [u, a] = this.place(c, q.over, low), [, b] = this.place(c, q.over, low + q.need);
      g.strokeStyle = q.lift >= q.need ? ink.ink : ink.hot; g.lineWidth = 2; g.beginPath(); g.moveTo(u - 9, a); g.lineTo(u + 9, a); g.moveTo(u - 6, b); g.lineTo(u + 6, b); g.moveTo(u, a); g.lineTo(u, b); g.stroke();
    }
    g.fillStyle = ink.quiet; g.textBaseline = 'alphabetic'; g.textAlign = 'center';
    const every = [100, 250, 500, 1000, 2000].find(s => s / c.length * w > 70) ?? 5000;
    for (let s = 0; s <= c.length; s += every) { const [u] = this.place(c, s, 0); if (u > 30 && u < w - 40) g.fillText(`${s} m`, u, h - 7); }
    g.textAlign = 'left'; g.fillText('Height, coloured by speed', 14, 16);
    this.dots(c).forEach(q => { const [u, v] = this.place(c, q.s, c.at(q.s).y), mine = q.i === selected && q.on === on; g.beginPath(); g.arc(u, v, mine ? 9 : 6, 0, 7); g.fillStyle = mine ? ink.hot : ink.panel; g.fill(); g.strokeStyle = mine ? ink.panel : ink.ink; g.lineWidth = 2; g.stroke(); });
  }

  pick(c, u, v) {
    let best = null, least = 16;
    for (const q of this.dots(c)) { const [x, y] = this.place(c, q.s, c.at(q.s).y), d = Math.hypot((x - u) * 1.2, (y - v) * .6); if (d < least) { least = d; best = q; } }
    return best;
  }
}
