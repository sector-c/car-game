// What leaves the course and comes back to it: side routes that can be driven, and side roads and highways that only look as if they could.
// The shapes follow Branch and Lap in route.py, and Highway in split.py.
import { Course, Road, STEP, clamp, even, fixed, smooth } from './course.js';

const deg = 180 / Math.PI;
/** What can open off the road: its kind in the level builder, width, angle from the driving direction, and length. */
export const OPENINGS = {
  lane: { name: 'Side road', kind: 'track_entrance', w: 5, angle: 70, long: 40 },
  gate: { name: 'Field gate', kind: 'farm_gate', w: 4.2, angle: 90, long: 24 },
  cross: { name: 'Crossroads', kind: 'crossroads', w: 7, angle: 90, long: 45, both: true },
  split: { name: 'Highway runs on', kind: 'highway', long: 150 },
  merge: { name: 'Highway comes in', kind: 'highway', long: 150 },
};

const gradient = (a, step = 1) => a.map((_, i) => i === 0 ? (a[1] - a[0]) / step : i === a.length - 1 ? (a[i] - a[i - 1]) / step : (a[i + 1] - a[i - 1]) / 2 / step);
/** Rows of numbers at even distances, measured over the first two of them. */
function spaced(rows, step, loop = false) {
  const d = [0];
  for (let i = 1; i < rows.length; i++) d.push(d[i - 1] + Math.hypot(rows[i][0] - rows[i - 1][0], rows[i][1] - rows[i - 1][1]));
  let n = Math.max(4, even(d.at(-1) / step)), j = 0;
  if (loop) n += n % 2;
  return Array.from({ length: n + 1 }, (_, k) => {
    const t = d.at(-1) * k / n;
    while (j < d.length - 2 && d[j + 1] < t) j++;
    const f = d[j + 1] > d[j] ? clamp((t - d[j]) / (d[j + 1] - d[j]), 0, 1) : 0;
    return rows[j].map((v, c) => v + (rows[j + 1][c] - v) * f);
  });
}
/** The nearest sample of a road to a place on the map, metres ahead of it and metres to its right. */
export function beside(road, x, z, near) {
  let best = Infinity, i = 0;
  for (const k of near ?? road.x.keys()) { const d = (road.x[k] - x) ** 2 + (road.z[k] - z) ** 2; if (d < best) { best = d; i = k; } }
  const h = road.heading[i], dx = x - road.x[i], dz = z - road.z[i];
  return { i, f: dx * Math.sin(h) - dz * Math.cos(h), o: dx * Math.cos(h) + dz * Math.sin(h) };
}
/** Metres from a place to the edge of a road, less than 0 on it. */
export function outside(road, x, z) {
  const { i, f, o } = beside(road, x, z);
  return (Math.abs(f) < 1.5 ? Math.abs(o) : Math.hypot(f, o)) - road.width[i] / 2;
}

/** Sets heading and curvature from the line itself. */
function directions(road, line, loop) {
  const n = road.n = line.length, x = road.x = line.map(p => p[0]), z = road.z = line.map(p => p[1]), dx = gradient(x), dz = gradient(z);
  if (loop) { dx[0] = dx[n - 1] = (x[1] - x[n - 2]) / 2; dz[0] = dz[n - 1] = (z[1] - z[n - 2]) / 2; }
  const h = road.heading = [];
  dx.forEach((u, i) => { let a = Math.atan2(u, -dz[i]); if (i) a += Math.round((h[i - 1] - a) / (2 * Math.PI)) * 2 * Math.PI; h.push(a); });
  const bend = gradient(h, STEP);
  if (loop) bend[0] = bend[n - 1] = (h[1] - h[0] + h[n - 1] - h[n - 2]) / (2 * STEP);
  road.curv = smooth(bend, 5, loop);
  road.length = (n - 1) * STEP;
}
const plain = road => Object.assign(road, { lean: Array(road.n).fill(0), under: Array(road.n).fill(null), tube: Array(road.n).fill(false), steep: Array(road.n).fill(null), verge: Array(road.n).fill(3), crossings: [] });

/** A side route: leaves the course at one place, flows back into it at another. Its points are only passed near, so that it never has a corner. */
export class Branch extends Road {
  constructor(main, q, name) {
    super();
    Object.assign(this, { loop: false, name, main, points: q.points, w: q.w, s: q.s });
    const a = main.along(q.leave.x, q.leave.z).s, b = main.along(q.join.x, q.join.z).s;
    this.leave = even(a / STEP) * STEP; this.join = even(b / STEP) * STEP;
    const A = this.leave / STEP, B = this.join / STEP, go = i => [Math.sin(main.heading[i]), -Math.cos(main.heading[i])], pa = [main.x[A], main.z[A]], pb = [main.x[B], main.z[B]], ta = go(A), tb = go(B);
    const on = (p, t, m) => [p[0] + t[0] * m, p[1] + t[1] * m];
    const rough = spaced([on(pa, ta, -80), pa, on(pa, ta, 10), ...q.points.map(p => [p.x, p.z]), on(pb, tb, -10), pb, on(pb, tb, 80)], 1);
    const sx = smooth(rough.map(p => p[0]), 52), sz = smooth(rough.map(p => p[1]), 52), near = p => { let best = Infinity, at = 0; sx.forEach((x, i) => { const d = Math.hypot(x - p[0], sz[i] - p[1]); if (d < best) { best = d; at = i; } }); return at; };
    const from = near(pa), to = Math.max(near(pb), from + 4), line = [];
    for (let i = from; i <= to && i < sx.length; i++) line.push([sx[i], sz[i]]);
    const fade = d => { const u = clamp(d / 40, 0, 1); return 1 - u * u * (3 - 2 * u); }, l = line.length, first = [...line[0]], last = [...line[l - 1]];
    line.forEach((p, i) => { for (const c of [0, 1]) p[c] += (pa[c] - first[c]) * fade(i) + (pb[c] - last[c]) * fade(l - 1 - i); });
    directions(this, spaced(line, STEP), false);
    const n = this.n, flare = d => { const u = clamp(d / Math.min(34, this.length * .8), 0, 1); return 1 - u * u * (3 - 2 * u); };
    this.width = this.x.map((_, i) => q.w + (main.width[A] - q.w) * flare(i * STEP) + (main.width[B] - q.w) * flare((n - 1 - i) * STEP));
    this.knots = q.points.map(p => this.along(p.x, p.z).s);
    this.heights = q.points.map((p, i) => [Math.round(this.knots[i]), p.y]).filter(h => Number.isFinite(h[1])).filter((h, i, all) => !i || h[0] > all[i - 1][0]);
    this.climb(main);
    this.surface = Array(n).fill(q.s);
    plain(this);
    this.corners = this.findCorners();
  }

  /** On the road it meets it lies in that road's surface. Between them it climbs evenly, or through the heights of its points. */
  climb(main) {
    const n = this.n, lean = this.curv.map(k => clamp(k * 2.2, -.05, .05)), hold = Array(n).fill(0), y = Array(n).fill(0), knots = [];
    for (const end of [0, 1]) {
      const at = i => end ? n - 1 - i : i;
      let m = 0;
      while (m < n && outside(main, this.x[at(m)], this.z[at(m)]) < this.width[at(m)] / 2 * (n > 100 ? 1.1 : .75)) m++;
      m = Math.max(3, m === n ? n >> 1 : m);
      for (let j = 0; j < m; j++) {
        const q = at(j), { i, f, o } = beside(main, this.x[q], this.z[q]), h = main.heading[i], k = this.heading[q];
        y[q] = main.y[i] + main.grade[i] * f - main.camber[i] * o;
        const u = main.grade[i] * Math.sin(h) - main.camber[i] * Math.cos(h), v = -main.grade[i] * Math.cos(h) - main.camber[i] * Math.sin(h);
        lean[q] = -(u * Math.cos(k) + v * Math.sin(k));
      }
      for (let j = 0; j < n; j++) hold[at(j)] = Math.max(hold[at(j)], 1 - clamp((j - m + 1) / Math.min(8, n / 5), 0, 1));
      const last = at(m - 1);
      knots.push([last, m + 5 < n >> 1 ? at(Math.min(m + 5, (n >> 1) - 1)) : last, (y[last] - y[at(m - 3)]) / 2]);
    }
    const [[a, a1, ga], [b, b1, gb]] = knots, ks = [[a, y[a]]];
    if (a1 > a) ks.push([a1, y[a] + ga * (a1 - a)]);
    for (const [s, h] of this.heights) if (a1 < s / STEP && s / STEP < b1) ks.push([s / STEP, h]);
    if (b1 < b) ks.push([b1, y[b] + gb * (b - b1)]);
    ks.push([b, y[b]]);
    let free = y.map((v, i) => { if (i < a || i > b) return v; let k = 1; while (k < ks.length - 1 && ks[k][0] < i) k++; const [p, u] = ks[k - 1], [q, w] = ks[k]; return u + (w - u) * clamp((i - p) / Math.max(q - p, 1e-9), 0, 1); });
    if (b - a < 60 && !this.heights.length) {
      const L = b - a;
      free = free.map((v, i) => { if (i < a || i > b) return y[i]; const t = clamp((i - a) / Math.max(1, L), 0, 1); return y[a] * (1 + 2 * t) * (1 - t) ** 2 + ga * L * t * (1 - t) ** 2 + y[b] * t * t * (3 - 2 * t) + gb * L * t * t * (t - 1); });
      hold.fill(1);
    }
    const easy = smooth(free, 26), soft = smooth(lean, 10), tight = Math.min(...hold) < 1 ? lean : smooth(lean, 4);
    for (let i = 0; i < n; i++) if (i <= a || i >= b) free[i] = y[i];
    this.y = free.map((v, i) => easy[i] * (1 - hold[i]) + v * hold[i]);
    this.camber = tight.map((v, i) => soft[i] * (1 - hold[i]) + v * hold[i]);
    this.grade = gradient(this.y, STEP);
  }
}

/** A way round: the course with some of its side routes in place of the stretches beside them. */
class Way extends Road {
  constructor(main, taken, name) {
    super();
    const loop = this.loop = main.loop, list = [...taken].sort((a, b) => a.leave - b.leave), rows = [], back = loop && list.some(b => b.join < b.leave);
    this.name = name; this.taken = list;
    const add = (road, from, to) => { for (let i = from; i <= to; i++) { const last = rows.at(-1); if (!last || Math.hypot(last[0] - road.x[i], last[1] - road.z[i]) > .5) rows.push([road.x[i], road.z[i], road.y[i], road.width[i], road.camber[i], road === main ? -1 : main.branches.indexOf(road), i]); } };
    this.start = back ? even((list[0].join + list[0].leave) / 4) * 2 : 0;
    let at = this.start / STEP;
    for (const b of list) { add(main, at, b.leave / STEP); add(b, 1, b.n - 2); at = b.join / STEP; }
    add(main, at, back ? this.start / STEP : main.n - 1);
    const line = spaced(rows.map((r, i) => [r[0], r[1], r[2], r[3], r[4], i]), STEP, loop);
    directions(this, line, loop);
    this.parts = line.map(p => rows[Math.round(p[5])].slice(5));           // for each sample, the road it lies on and the sample there
    this.y = smooth(line.map(p => p[2]), 4, loop); this.width = smooth(line.map(p => p[3]), 12, loop); this.camber = line.map(p => p[4]);
    this.grade = gradient(this.y, STEP);
    this.surface = this.parts.map(([r, i]) => (r < 0 ? main : main.branches[r]).surface[i]);
    plain(this);
    this.corners = this.findCorners();
  }
}

/** Where a highway and the race part, or meet: the highway runs on along the road's own direction from where the bend begins. */
function highway(main, q, s) {
  const way = q.kind === 'merge' ? -1 : 1, end = c => way > 0 ? c.start : c.end;
  const bend = main.corners.filter(c => c.degrees >= 18).reduce((a, c) => !a || Math.abs(end(c) - s) < Math.abs(end(a) - s) ? c : a, null);
  if (!bend || Math.abs(end(bend) - s) > 200) return { s, line: [], wrong: 'A highway needs a bend that the race takes and it does not. Put it closer to one.' };
  const from = Math.round(end(bend) / STEP) * STEP, k = clamp(from / STEP, 0, main.n - 1), side = bend.side === 'right' ? -1 : 1, h = main.heading[k], f = [Math.sin(h) * way, -Math.cos(h) * way];
  const near = [...new Set(Array.from({ length: 94 }, (_, i) => clamp(k + way * (i - 4), 0, main.n - 1)))];
  let gone = -1;
  for (let u = 0; u < 240; u++) { const { i, o } = beside(main, main.x[k] + f[0] * u, main.z[k] + f[1] * u, near); if (side * o - main.width[i] / 2 < 0) gone = u; }
  const t0 = gone + 1, p = beside(main, main.x[k] + f[0] * t0, main.z[k] + f[1] * t0, near), at = p.i * STEP + p.f, line = [];
  for (let t = 0; t <= t0 + 150; t += 5) line.push({ x: main.x[k] + f[0] * t, z: main.z[k] + f[1] * t, y: t < t0 ? main.y[clamp(k + way * Math.round(t / STEP), 0, main.n - 1)] : line.at(-1).y });
  const wide = main.width[k];
  return { s: at, from, side, w: wide, line, wrong: gone < 0 || t0 >= 80 ? 'The race does not bend away from the highway soon enough. Make the bend tighter.' : null };
}

function opening(main, q) {
  const s = main.along(q.x, q.z).s, kind = OPENINGS[q.kind];
  if (q.kind === 'split' || q.kind === 'merge') return { q, kind, ...highway(main, q, s) };
  const p = main.at(s), sides = kind.both ? [-1, 1] : [q.side], lines = sides.map(side => {
    const e = main.at(s, side * p.width / 2), a = kind.angle / deg, h = p.heading, dx = Math.cos(a) * Math.sin(h) + Math.sin(a) * Math.cos(h) * side, dz = -Math.cos(a) * Math.cos(h) + Math.sin(a) * Math.sin(h) * side;
    return Array.from({ length: Math.round(kind.long / 4) + 1 }, (_, i) => ({ x: e.x + dx * (i * 4 - .5), z: e.z + dz * (i * 4 - .5), y: e.y - .04 }));
  });
  return { q, kind, s, side: sides[0], w: kind.w, line: lines[0], other: lines[1] };
}

/** Between a highway that runs on and one that comes in, the race is on loose ground. The change lies where the roads part. */
function surfaces(main, hw) {
  const marks = hw.filter(h => !h.wrong).sort((a, b) => a.s - b.s);
  if (!marks.length) return;
  const base = s => main.road.surface.findLast(z => z[0] <= s)[1], spans = [], L = main.length;
  marks.forEach((m, i) => {
    const next = marks[i + 1], before = marks[i - 1];
    if (m.q.kind === 'split') { const end = next ? next.s : main.loop && marks[0].q.kind === 'merge' ? L + marks[0].s : L; spans.push([m.s, end, m.q.s]); }
    else if (!before && !(main.loop && marks.at(-1).q.kind === 'split')) spans.push([0, m.s, m.q.s]);
  });
  const value = s => {
    for (const [a, b, loose] of spans) for (const t of [s, s + L]) if (t >= a && t < b) return base(s) === 'Tarmac' ? loose : base(s);
    return marks.some(m => Math.abs(m.s - s) < 200) ? 'Tarmac' : base(s);
  };
  const cuts = [...new Set([0, ...main.road.surface.map(z => z[0]), ...marks.flatMap(m => [m.s, m.s - 200, m.s + 200])].map(s => Math.round(s)))].filter(s => s >= 0 && s < L).sort((a, b) => a - b), out = [];
  for (const s of cuts) { const v = value(s + .5); if (!out.length || out.at(-1)[1] !== v) out.push([s, v]); }
  main.road.surface = out;
  main.surface = main.x.map((_, i) => out.findLast(z => z[0] <= i * STEP)[1]);
}

/** The whole course of a sketch: its road, what opens off it, and the ways round it. */
export function build(sketch) {
  const main = new Course(sketch), extra = main.extra = [], say = (at, text) => extra.push({ at, text });
  main.name = 'Main road';
  main.openings = (sketch.openings ?? []).map(q => opening(main, q));
  surfaces(main, main.openings.filter(o => o.kind.kind === 'highway'));
  main.branches = (sketch.branches ?? []).map((q, i) => new Branch(main, q, `Side route ${i + 1}`));
  const good = b => main.loop ? Math.abs(b.join - b.leave) > 40 : b.join > b.leave + 40;
  main.roads = [main, ...main.branches];
  main.routes = [main, ...main.branches.filter(good).map(b => new Way(main, [b], b.name))];
  const all = main.branches.filter(good).sort((a, b) => a.leave - b.leave);
  if (all.length > 1 && all.every((b, i) => b.join > b.leave && (!i || b.leave > all[i - 1].join + 20))) main.routes.push(new Way(main, all, 'Every side route'));

  for (const b of main.branches) {
    const tight = b.curv.reduce((m, k, i) => Math.abs(k) > Math.abs(b.curv[m]) ? i : m, 0), steep = b.grade.reduce((m, k, i) => Math.abs(k) > Math.abs(b.grade[m]) ? i : m, 0);
    if (!good(b)) say(b.leave, `${b.name} has to come back to the road further on than it leaves it.`);
    if (1 / Math.abs(b.curv[tight]) < b.width[tight] / 2 + 6) say(b.leave, `${b.name} has a corner that is too tight, ${(1 / Math.abs(b.curv[tight])).toFixed(0)} m. Spread its points, or let it leave and join at a flatter angle.`);
    if (Math.abs(b.grade[steep]) >= .17) say(b.leave, `${b.name} is too steep, ${(Math.abs(b.grade[steep]) * 100).toFixed(0)}%. 17% is the limit.`);
    for (const c of main.crossings) if (main.apart(b.leave, c.over) < 70 || main.apart(b.leave, c.under) < 70 || main.apart(b.join, c.over) < 70 || main.apart(b.join, c.under) < 70) { say(b.leave, `${b.name} meets the road too close to a crossing. Keep 70 m between them.`); break; }
    const ends = [b.leave, b.join];
    for (const s of ends) if (!main.loop && (s < 40 || s > main.length - 90)) { say(s, `${b.name} meets the road too close to the start or the finish.`); break; }
    // once it is clear of the road it left, it must stay clear of every road until it joins
    const gap = b.x.map((x, i) => Math.min(...main.roads.filter(r => r !== b).map(r => outside(r, x, b.z[i]) - b.width[i] / 2)));
    const out = gap.findIndex(g => g > 8), back = gap.findLastIndex(g => g > 8);
    if (out < 0) say(b.leave, `${b.name} never gets clear of the road beside it.`);
    else if (gap.slice(out, back).some(g => g < 5)) say(b.leave, `${b.name} touches another road on its way. It can only leave and join, not cross.`);
  }
  main.openings.forEach((o, i) => {
    if (o.wrong) return say(o.s, o.wrong);
    if (o.s < 40 || o.s > main.length - 90) say(o.s, `${o.kind.name} is too close to the start or the finish.`);
    if (main.openings.some((p, j) => j < i && main.apart(p.s, o.s) < 30) || main.branches.some(b => main.apart(b.leave, o.s) < 50 || main.apart(b.join, o.s) < 50)) say(o.s, `${o.kind.name} is too close to another opening in the road.`);
    for (const line of [o.line, o.other ?? []]) if (line.slice(3).some(p => main.roads.some(r => { const { i: k, f, o: across } = beside(r, p.x, p.z); return !(r === main && main.apart(k * STEP, o.s) < (o.kind.long ?? 0) + 60) && Math.hypot(f, across) < r.width[k] / 2 + 9; }))) { say(o.s, `${o.kind.name} runs into another stretch of road.`); break; }
  });
  const loose = main.openings.filter(o => o.kind.kind === 'highway' && !o.wrong).sort((a, b) => a.s - b.s);
  for (let i = 1; i < loose.length; i++) if (loose[i].q.kind === loose[i - 1].q.kind) say(loose[i].s, 'Two highways of one kind follow each other. After one that runs on, the next one has to come in.');
  if (main.loop && loose.length % 2) say(loose[0].s, 'On a circuit, every highway that runs on needs one that comes back in, or the surface does not match where the lap ends.');
  exported(main);
  return main;
}

/** What the level file needs of all this. */
function exported(main) {
  const road = main.road, x0 = main.x[0], z0 = main.z[0];
  if (main.branches.length) {
    road.heading = fixed(main.heading[0] * deg, 4);      // the points below are places on the map, so the road has to lie on it as drawn
    road.branches = main.branches.map((b, i) => ({ name: `route${i + 1}`, leave: ['main', b.leave], join: ['main', b.join], points: b.points.map(p => [fixed(p.x - x0), fixed(p.z - z0)]), width: b.w, surface: b.s, ...b.heights.length ? { heights: b.heights.map(h => [h[0], fixed(h[1])]) } : {} }));
    road.layouts = main.routes.slice(1).map(r => ({ name: r.taken.length > 1 ? 'all' : road.branches[main.branches.indexOf(r.taken[0])].name, title: `${main.sketch.title}, ${r.name.toLowerCase()}`, via: r.taken.flatMap(b => ['main', road.branches[main.branches.indexOf(b)].name]).concat(main.loop ? [] : ['main']), ...r.start ? { start: r.start } : {} }));
  }
  const spurs = main.openings.filter(o => !o.wrong).map(o => o.kind.kind === 'highway' ? { kind: 'highway', at: o.from, side: o.side < 0 ? 'left' : 'right', ...o.q.kind === 'merge' ? { joins: true } : {} }
    : { kind: o.kind.kind, at: Math.round(o.s), ...o.kind.both ? {} : { side: o.side < 0 ? 'left' : 'right' } });
  if (spurs.length) road.spurs = spurs;
}

/** The course as the car feels it: ground to stand on and walls beside it, for the World in car.js. Roads that the chosen way leaves out are closed. */
export function ground(main, way = main) {
  const parts = new Map(), walls = [], roads = main.roads ?? [main];
  const put = (surface, a, b, c, d, drop = 0) => {
    if (!parts.has(surface)) parts.set(surface, { surface, at: [], tri: [] });
    const p = parts.get(surface), k = p.at.length / 3;
    for (const v of [a, b, c, d]) p.at.push(v.x, v.y - drop, v.z);
    p.tri.push(k, k + 2, k + 1, k + 1, k + 2, k + 3);
  };
  for (const road of roads) {
    const edge = (i, side, more = 0) => road.at(i === road.n - 1 && road.loop ? 0 : i * STEP, side * (road.width[i] / 2 + more)), others = roads.filter(r => r !== road), drop = road === main ? 0 : .02;
    // only near a place where roads meet can another road be in the way
    const met = i => others.filter(o => { const { i: k, f, o: across } = beside(o, road.x[i], road.z[i]); return Math.hypot(f, across) < o.width[k] / 2 + road.width[i] / 2 + 9 && Math.abs(o.y[k] - road.y[i]) < 3; });
    for (let i = 0; i < road.n - 1; i++) {
      put(road.surface[i], edge(i, -1), edge(i, 1), edge(i + 1, -1), edge(i + 1, 1), drop);
      const close = others.length ? met(i) : [];
      for (const side of [-1, 1]) {
        const a = edge(i, side, road.verge[i]), b = edge(i + 1, side, road.verge[i + 1]), mid = edge(i, side, 1.5);
        if (!close.some(o => outside(o, mid.x, mid.z) < 0)) put(road.surface[i] === 'Snow' ? 'Snow' : 'Dirt', edge(i, side), a, edge(i + 1, side), b, .03 + drop);
        const n = close.length ? 8 : 1;                  // near another road in small pieces, so that the wall ends where that road begins
        for (let k = 0; k < n; k++) {
          const at = t => [a.x + (b.x - a.x) * t, a.z + (b.z - a.z) * t], p = at(k / n), q = at((k + 1) / n);
          if (Math.hypot(p[0] - q[0], p[1] - q[1]) < .005 || close.some(o => outside(o, (p[0] + q[0]) / 2, (p[1] + q[1]) / 2) < 2.7)) continue;
          walls.push([...p, ...q, Math.min(a.y, b.y) - 1, Math.max(a.y, b.y) + 3]);
        }
      }
    }
    if (!road.loop && road === main)                     // closes both ends
      for (const i of [0, road.n - 1]) { const a = edge(i, -1, 3), b = edge(i, 1, 3); walls.push([a.x, a.z, b.x, b.z, a.y - 1, a.y + 3]); }
  }
  for (const c of closings(main, way)) walls.push([c.a.x, c.a.z, c.b.x, c.b.z, c.a.y - 1, c.a.y + 3]);
  return { ground: [...parts.values()], walls };
}

/** Where barriers stand when one way round is chosen: across every stretch that it leaves out, as soon as that is clear of it. */
export function closings(main, way) {
  const out = [], roads = main.roads ?? [main];
  if (roads.length < 2) return out;
  const used = roads.map(r => new Uint8Array(r.n));
  if (way === main) used[0].fill(1); else way.parts.forEach(([r, i]) => { const u = used[r + 1]; for (let k = Math.max(i - 2, 0); k <= Math.min(i + 2, u.length - 1); k++) u[k] = 1; });
  const clear = (road, i) => { const { i: k, f, o } = beside(way, road.x[i], road.z[i]); return Math.hypot(f, o) > way.width[k] / 2 + road.width[i] / 2 + 3.5; };
  roads.forEach((road, r) => {
    for (let i = 0, j; i < road.n; i = j) {
      for (j = i; j < road.n && used[r][j] === used[r][i];) j++;
      if (used[r][i]) continue;
      for (const [from, step] of [[i, 1], [j - 1, -1]]) {
        if (from === 0 && !road.loop && r === 0 || from === road.n - 1 && !road.loop && r === 0) continue;
        let k = from;
        while (k >= i && k < j && !clear(road, k)) k += step;
        if (k >= i && k < j) out.push({ road, i: k, a: road.at(k * STEP, -(road.width[k] / 2 + 3)), b: road.at(k * STEP, road.width[k] / 2 + 3) });
      }
    }
  });
  return out;
}
