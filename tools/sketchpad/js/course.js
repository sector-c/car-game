// A course as the sketchpad sees it: points joined by straights, each point rounded by a corner. From them come the same
// numbers a level file holds, and the same road that tools/levelkit/route.py makes of them. No drawing and no page here.
export const STEP = 2, EASE = 19, LIFT = 6, DEEP = 7.5, SHARP = .5, ROOF = 4.8, LID = 5.5;        // from LIFT on: see crossing.py
export const SURFACES = ['Tarmac', 'Gravel', 'Dirt', 'Snow'];
const clamp = (x, a, b) => Math.min(Math.max(x, a), b), deg = 180 / Math.PI;
const even = x => { const f = Math.floor(x), d = x - f; return d > .5 || d === .5 && f % 2 ? f + 1 : f; };      // rounds halves as Python does
const fixed = (x, n = 1) => +x.toFixed(n);

/** What a level file needs: line, heights, width and surface. Also `knots`, where along the road each point ended up, and
 *  `radii`, the radius each corner got, which is less than asked where the straights beside it are too short. */
export function toRoad(sketch) {
  const P = sketch.points, n = P.length, loop = !!sketch.loop && n > 2, edges = loop ? n : n - 1;
  const way = [], long = [], turn = Array(n).fill(0), cut = Array(n).fill(0);
  for (let i = 0; i < edges; i++) {
    const a = P[i], b = P[(i + 1) % n];
    way.push(Math.atan2(b.x - a.x, -(b.z - a.z)));
    long.push(Math.max(Math.hypot(b.x - a.x, b.z - a.z), .01));
  }
  for (let i = loop ? 0 : 1; i < (loop ? n : n - 1); i++) {
    const d = way[i] - way[(i + edges - 1) % edges];
    turn[i] = Math.atan2(Math.sin(d), Math.cos(d));
    if (Math.abs(turn[i]) < .01) turn[i] = 0;
    cut[i] = (P[i].r || 40) * Math.tan(Math.min(Math.abs(turn[i]), 3.1) / 2);
  }
  const share = long.map((l, i) => Math.min(1, l / Math.max(cut[i] + cut[(i + 1) % n], .01)));
  const fit = cut.map((c, i) => c * Math.min(loop || i > 0 ? share[(i + edges - 1) % edges] : 1, loop || i < n - 1 ? share[i] : 1));
  const radii = fit.map((c, i) => turn[i] ? c / Math.tan(Math.min(Math.abs(turn[i]), 3.1) / 2) : 0);

  const line = [], knots = Array(n).fill(0), arcs = [];
  let at = 0;                                            // metres so far, counted in whole steps as the builder does
  const straight = l => { l = fixed(l); if (l >= 1) { line.push(['straight', l]); at += Math.max(1, even(l / STEP)) * STEP; } };
  const corner = i => {
    const r = fixed(radii[i]), d = fixed(Math.abs(turn[i]) * deg, 2), from = at;
    if (turn[i] && r >= 1) { line.push([turn[i] > 0 ? 'right' : 'left', r, d]); at += Math.max(1, even(r * d / deg / STEP)) * STEP; }
    knots[i] = (from + at) / 2;
    if (at > from) arcs.push([from, at, Math.sign(turn[i]) * (P[i].b || 0)]);
  };
  const room = i => long[i] - fit[i] - fit[(i + 1) % n];
  let start = P[0];
  if (loop) {                                            // a lap starts in the middle of the last straight
    const e = n - 1, half = room(e) / 2, t = (fit[e] + half) / long[e];
    start = { x: P[e].x + (P[0].x - P[e].x) * t, z: P[e].z + (P[0].z - P[e].z) * t };
    straight(half);
    for (let i = 0; i < n; i++) { corner(i); straight(i < n - 1 ? room(i) : half); }
  } else
    for (let i = 0; i < n; i++) { corner(i); if (i < n - 1) straight(room(i)); }

  if (loop) close(line);

  const heights = P.map((p, i) => [Math.round(knots[i]), fixed(p.y)]).filter((h, i, a) => !i || h[0] > a[i - 1][0]);
  if (loop && heights[0][0] > 0) {                       // between the last point and the first, halfway round the straight
    const a = P[n - 1].y, b = P[0].y, before = at - knots[n - 1];
    heights.unshift([0, fixed(a + (b - a) * before / (before + knots[0]))]);
  }
  const zones = key => {                                 // each value holds from halfway to the point before, to halfway to the next
    const out = [];
    P.forEach((p, i) => { if (!out.length || out.at(-1)[1] !== p[key]) out.push([i ? Math.round((knots[i - 1] + knots[i]) / 2) : 0, p[key]]); });
    return out;
  };
  const road = { line, heights, width: zones('w'), surface: zones('s'), loop };
  if (arcs.some(a => a[2])) {                            // a bank is full from end to end of its corner, and level 35 m away from it where there is room
    const bank = [[0, 0]], put = (s, b) => { if ((s = Math.round(s)) > bank.at(-1)[0]) bank.push([s, b]); };
    arcs.forEach(([from, to, b], i) => {
      const before = i ? arcs[i - 1][1] : 0, after = i < arcs.length - 1 ? arcs[i + 1][0] : at;
      if (from - before > (i ? 70 : 35)) put(from - 35, 0);
      put(from, b); put(to, b);
      if (after - to > (i < arcs.length - 1 ? 70 : 35)) put(to + 35, 0);
    });
    put(at, 0);
    road.bank = bank;
  }
  return { road, arcs, knots, radii, turn, start, heading: loop ? way[n - 1] : way[0] };
}

/** Small turns are left out and lengths rounded, so a circuit misses its start by a little. Shares that out as closed() in route.py does. */
function close(line) {
  const sign = k => k === 'right' ? 1 : -1, arcs = line.filter(q => q[0] !== 'straight');
  const turn = arcs.reduce((t, q) => t + sign(q[0]) * q[2], 0), total = arcs.reduce((t, q) => t + q[2], 0), missing = Math.round(turn / 360) * 360 - turn;
  if (Math.abs(missing) > 60) return;
  for (const q of arcs) q[2] += sign(q[0]) * missing * q[2] / total;
  const straights = line.filter(q => q[0] === 'straight'), give = straights.map(q => q[1]);
  for (let round = 0; round < 30; round++) {
    let x = 0, z = 0, h = 0;
    const way = [];
    for (const [k, r, d] of line)
      if (k === 'straight') { way.push([Math.sin(h), -Math.cos(h)]); x += Math.sin(h) * r; z -= Math.cos(h) * r; } else {
        const s = sign(k) * r;
        x += Math.cos(h) * s; z += Math.sin(h) * s;
        h += sign(k) * d / deg;
        x -= Math.cos(h) * s; z -= Math.sin(h) * s;
      }
    if (Math.hypot(x, z) < .01) break;
    let a = 0, b = 0, c = 0;
    way.forEach(([u, v], i) => { a += u * u * give[i]; b += u * v * give[i]; c += v * v * give[i]; });
    const det = a * c - b * b;
    if (Math.abs(det) < 1e-6) break;
    const p = (c * x - b * z) / det, q = (a * z - b * x) / det;
    way.forEach(([u, v], i) => { straights[i][1] = Math.max(straights[i][1] - give[i] * (u * p + v * q), 12); if (straights[i][1] <= 12) give[i] = 0; });
  }
}

function smooth(a, metres, loop) {
  const k = Math.max(1, even(metres / STEP)), pad = k - 1, out = [], src = loop ? a.slice(0, -1) : a, n = src.length;
  for (let i = 0; i < n; i++) {
    let sum = 0;
    for (let j = -pad; j <= pad; j++) sum += src[loop ? ((i + j) % n + n) % n : clamp(i + j, 0, n - 1)] * (k - Math.abs(j));
    out.push(sum / (k * k));
  }
  if (loop) out.push(out[0]);
  return out;
}
const lerp = (knots, s) => {
  let i = 0;
  while (i < knots.length && knots[i][0] <= s) i++;
  if (!i) return knots[0][1];
  if (i === knots.length) return knots[i - 1][1];
  const [a, u] = knots[i - 1], [b, v] = knots[i];
  return u + (v - u) * (s - a) / (b - a);
};
const zone = (zones, s) => zones.findLast(z => z[0] <= s)[1];

/** The road, sampled every 2 m. Follows Route in route.py, without its small random bumps. */
export class Course {
  constructor(sketch) {
    const made = toRoad(sketch), { road, start } = made, loop = this.loop = road.loop;
    Object.assign(this, made, { sketch });
    let kap = [];
    for (const [kind, v, d] of road.line) {
      const n = Math.max(1, even(kind === 'straight' ? v / STEP : v * (d / deg) / STEP));
      const k = kind === 'straight' ? 0 : (kind === 'right' ? 1 : -1) * (d / deg) / (n * STEP);
      for (let i = 0; i < n; i++) kap.push(k);
    }
    if (loop) kap.push(...Array(kap.length % 2 + 1).fill(0));
    while (kap.length < 6) kap.push(0);
    kap = smooth(kap, 14, loop);
    if (loop) kap.pop();
    const n = this.n = kap.length + 1, h = this.heading = [made.heading];
    const x = [start.x], z = [start.z];
    for (let i = 0; i < n - 1; i++) {
      h.push(h[i] + kap[i] * STEP);
      const mid = (h[i] + h[i + 1]) / 2;
      x.push(x[i] + Math.sin(mid) * STEP);
      z.push(z[i] - Math.cos(mid) * STEP);
    }
    this.curv = [...kap, kap.at(-1)];
    this.length = (n - 1) * STEP;
    if (loop) {
      const ex = x[n - 1] - x[0], ez = z[n - 1] - z[0];
      for (let i = 0; i < n; i++) { x[i] -= ex * i / (n - 1); z[i] -= ez * i / (n - 1); }
    }
    const s = Array.from({ length: n }, (_, i) => i * STEP);
    const heights = loop ? [...road.heights.filter(q => q[0] < this.length), [this.length, road.heights[0][1]]] : road.heights;
    const y = smooth(s.map(q => lerp(heights, q)), 50, loop);
    this.width = smooth(s.map(q => zone(road.width, q)), EASE + 1, loop);
    const flat = this.curv.map(k => clamp(k * 2.2, -.05, .05)), usual = smooth(flat, 16, loop);
    this.camber = road.bank ? smooth(s.map((q, i) => { const t = Math.tan(lerp(road.bank, q) / deg); return Math.abs(t) > Math.abs(flat[i]) ? t : flat[i]; }), 16, loop) : usual;
    this.lean = this.camber.map((c, i) => Math.abs(c - usual[i]) * this.width[i] / 2);         // metres that banking lifts one edge and lowers the other
    this.surface = s.map(q => zone(road.surface, q));
    this.x = x; this.y = y; this.z = z;
    this.grade = y.map((_, i) => {
      const a = loop ? (i - 1 + n - 1) % (n - 1) : Math.max(i - 1, 0), b = loop ? (i + 1) % (n - 1) : Math.min(i + 1, n - 1);
      return (y[b] - y[a]) / ((loop ? 2 : b - a) * STEP);
    });
    this.corners = this.findCorners();
    this.crossings = this.findCrossings();
    this.under = Array(n).fill(null);                    // on a bridge: the height of the road below
    this.verge = Array(n).fill(3);                       // metres between the road and what stops a car
    this.tube = Array(n).fill(false);                    // in a tunnel
    this.steep = Array(n).fill(null);                    // beside a bridge: how far down its walls go
    if (this.crossings.some(q => q.tunnel)) road.tunnels = this.crossings.filter(q => q.tunnel).map(q => Math.round(q.under));
    for (const q of this.crossings) if (q.ok && q.tunnel) {
      const [a, b] = q.ends, last = loop ? n - 1 : n;
      for (let i = a; ; i = (i + 1) % last) { this.tube[i] = true; if (i === b) break; }
      if (loop) this.tube[n - 1] = this.tube[0];
      for (let i = 0; i < n; i++) { const d = this.tube[i] ? 0 : Math.min(this.apart(i * STEP, a * STEP), this.apart(i * STEP, b * STEP)); this.verge[i] = Math.min(this.verge[i], .5 + Math.max(d - 2, 0) / 12 * 2.5); }
    }
    for (const q of this.crossings) if (q.ok && !q.tunnel)
      for (let i = 0; i < n; i++) {
        const d = this.apart(i * STEP, q.over), low = this.y[Math.floor(q.under / STEP)];
        if (d <= q.half) this.under[i] = low;
        if (d < q.half + 14) this.verge[i] = Math.min(this.verge[i], .4 + Math.max(d - q.half - 2, 0) / 12 * 2.6);
        if (d <= q.half + 30 / q.sine) this.steep[i] = low - 3;
      }
  }

  /** Metres of road between two places on it. */
  apart(a, b) { const d = Math.abs(a - b); return this.loop ? Math.min(d, this.length - d) : d; }

  /** Where the road crosses itself, as find() in crossing.py: metres along the upper and the lower stretch, and half the length of the deck. */
  findCrossings() {
    const { x, z, y, n } = this, out = [];
    for (let i = 0; i < n - 1; i++)
      for (let j = i + 16; j < n - 1; j++) {
        const wx = x[j] - x[i], wz = z[j] - z[i], far = wx * wx + wz * wz;
        if (far > 9) { j += Math.max(Math.floor((Math.sqrt(far) - 3) / STEP) - 1, 0); continue; }
        if (this.loop && n - 1 - j + i <= 15) continue;
        const ux = x[i + 1] - x[i], uz = z[i + 1] - z[i], vx = x[j + 1] - x[j], vz = z[j + 1] - z[j], det = ux * vz - uz * vx;
        if (Math.abs(det) < 1e-9) continue;
        const s = (wx * vz - wz * vx) / det, t = (wx * uz - wz * ux) / det;
        if (s < 0 || s >= 1 || t < 0 || t >= 1) continue;
        const first = y[i] > y[j], [over, under] = first ? [i + s, j + t] : [j + t, i + s], lift = Math.abs(y[i] - y[j]), sine = Math.abs(det) / Math.hypot(ux, uz) / Math.hypot(vx, vz);
        let mark = null, close = 80;                     // is this one marked as a tunnel?
        for (const m of this.sketch.tunnels ?? []) { const d = Math.hypot(m.x - x[i], m.z - z[i]); if (d < close) { close = d; mark = m; } }
        const need = mark ? DEEP : LIFT, cover = Math.max((this.width[Math.floor(over)] / 2 + 13) / Math.max(sine, SHARP), 30);
        const row = d => { const k = even((under + d / STEP) / 2) * 2; return this.loop ? (k % (n - 1) + n - 1) % (n - 1) : clamp(k, 0, n - 1); };
        out.push({ x: x[i], z: z[i], mark, tunnel: !!mark, need, ends: [row(-cover), row(cover)], over: over * STEP, under: under * STEP, lift, sine, half: (this.width[Math.floor(under)] / 2 + 3 + .9 * lift) / Math.max(sine, SHARP), ok: lift >= need && sine >= SHARP });
      }
    return out;
  }

  /** Raises the upper road of a crossing until its bridge or tunnel fits, and eases its neighbours up with it. Returns the new points. */
  bridge(q) {
    const sketch = { ...this.sketch, points: this.sketch.points.map(p => ({ ...p })) }, P = sketch.points;
    const inside = this.arcs.some(([a, b]) => q.over > a - 6 && q.over < b + 6);
    let over = q.over;
    if (!inside) {                                       // a point of its own, on the straight that crosses
      const p = this.at(over), i = this.knots.findLastIndex(k => k <= over), a = P[i < 0 ? P.length - 1 : i];
      P.splice(i < 0 ? P.length : i + 1, 0, { ...a, x: fixed(p.x), z: fixed(p.z), r: 50, b: 0, y: fixed(this.y[Math.round(over / STEP)]) });
    }
    for (let round = 0; round < 12; round++) {
      const c = new Course(sketch), now = c.crossings.reduce((a, b) => !a || c.apart(b.over, over) + c.apart(b.under, q.under) < c.apart(a.over, over) + c.apart(a.under, q.under) ? b : a, null);
      if (!now) break;
      const up = Math.abs(now.over - over) > Math.abs(now.under - over), lift = up ? -now.lift : now.lift;       // the other road may still be the higher one
      if (lift >= q.need + .3) break;
      P.forEach((p, i) => {
        const d = c.apart(c.knots[i], over), low = c.apart(c.knots[i], q.under);
        if (low > d) p.y = fixed(p.y + (q.need + .5 - lift) * clamp(1.15 - d / 150, 0, 1));
      });
    }
    return P;
  }

  findCorners() {
    const out = [], sign = this.curv.map(k => Math.abs(k) > 1 / 200 ? Math.sign(k) : 0);
    for (let i = 0, j; i < this.n; i = j) {
      for (j = i; j < this.n && sign[j] === sign[i];) j++;
      let sum = 0, most = 0, apex = i;
      for (let k = i; k < j; k++) { const c = Math.abs(this.curv[k]); sum += c * STEP; if (c > most) { most = c; apex = k; } }
      if (sign[i] && sum * deg >= 12) out.push({ start: i * STEP, end: Math.min(j, this.n - 1) * STEP, side: sign[i] > 0 ? 'right' : 'left', degrees: Math.round(sum * deg), radius: 1 / most, apex: apex * STEP });
    }
    return out;
  }

  wrap(s) { return this.loop ? ((s % this.length) + this.length) % this.length : clamp(s, 0, this.length); }

  /** A place on the road: metres from the start, metres to the right of the middle. */
  at(distance, right = 0) {
    const t = Math.min(this.wrap(distance) / STEP, this.n - 1.001), i = Math.floor(t), f = t - i, mix = a => a[i] + (a[i + 1] - a[i]) * f;
    const heading = mix(this.heading), cos = Math.cos(heading), sin = Math.sin(heading), lean = mix(this.camber), wide = mix(this.width) / 2;       // beyond the edge a bank ends
    return { x: mix(this.x) + cos * right, y: mix(this.y) - clamp(right, -wide, wide) * lean - (right - clamp(right, -wide, wide)) * clamp(lean, -.05, .05), z: mix(this.z) + sin * right, heading, width: mix(this.width) };
  }

  /** Metres from the start to the nearest point of the road, and metres to its right. Looks near `from` when that is given. */
  along(x, z, from) {
    let a = 0, b = this.n - 2, best = Infinity, found = 0, side = 0;
    if (from !== undefined) { a = Math.floor(from / STEP) - 10; b = a + 24; if (!this.loop) { a = Math.max(a, 0); b = Math.min(b, this.n - 2); } }
    for (let k = a; k <= b; k++) {
      const i = ((k % (this.n - 1)) + this.n - 1) % (this.n - 1), ux = this.x[i + 1] - this.x[i], uz = this.z[i + 1] - this.z[i], px = x - this.x[i], pz = z - this.z[i];
      const t = clamp((px * ux + pz * uz) / (ux * ux + uz * uz), 0, 1), far = Math.hypot(px - ux * t, pz - uz * t);
      if (far < best) { best = far; found = (i + t) * STEP; side = far * (ux * pz - uz * px < 0 ? -1 : 1); }
    }
    return { s: found, side };
  }

  /** What the level builder would refuse, and what makes a course dull. Each has a place on the road to look at. */
  problems() {
    const out = [], say = (at, text) => out.push({ at, text });
    let tight = 0, steep = 0, kink = 0;
    const spare = i => 1 / Math.max(Math.abs(this.curv[i]), 1e-9) - this.width[i] / 2 - 6;
    for (let i = 1; i < this.n; i++) {
      if (spare(i) < spare(tight)) tight = i;
      if (Math.abs(this.grade[i]) > Math.abs(this.grade[steep])) steep = i;
      if (i < this.n - 1 && Math.abs(this.grade[i + 1] - this.grade[i]) > Math.abs(this.grade[kink + 1] - this.grade[kink])) kink = i;
    }
    if (spare(tight) <= 0) say(tight * STEP, `Corner too tight for its width: ${(1 / Math.abs(this.curv[tight])).toFixed(0)} m radius, and it needs ${(this.width[tight] / 2 + 6).toFixed(0)} m. Give it a bigger radius or longer straights beside it.`);
    if (Math.abs(this.grade[steep]) >= .17) say(steep * STEP, `Too steep: ${(Math.abs(this.grade[steep]) * 100).toFixed(0)}%, and 17% is the limit.`);
    if (Math.abs(this.grade[kink + 1] - this.grade[kink]) / STEP >= .02) say(kink * STEP, 'Crest or dip too sharp. Spread the change of height over more road.');
    for (const q of this.crossings) {
      if (q.sine < SHARP) say(q.over, `The road crosses itself at ${(Math.asin(q.sine) * deg).toFixed(0)} degrees. It needs 30 or more, so turn one of the two roads.`);
      else if (q.lift < q.need) out.push({ at: q.over, text: `The road crosses itself with ${q.lift.toFixed(1)} m between the two. A ${q.tunnel ? 'tunnel' : 'bridge'} needs ${q.need} m.`, bridge: q });
      if (!this.loop && Math.min(q.over, this.length - q.over) <= q.half + 10) say(q.over, 'The crossing is too close to the end of the road.');
    }
    const beside = (i, j) => this.crossings.some(q => { const reach = Math.max(q.half, 24) + 30 / Math.max(q.sine, SHARP), hit = (a, b) => this.apart(a * STEP, q.over) < reach && this.apart(b * STEP, q.under) < reach; return hit(i, j) || hit(j, i); });
    let near = Infinity, where = 0, other = 0;
    const widest = Math.max(...this.width);
    for (let i = 0; i < this.n - 30; i += 2)
      for (let j = i + 30; j < (this.loop ? this.n - Math.max(0, 30 - i) : this.n); j += 2) {
        const d = Math.hypot(this.x[i] - this.x[j], this.z[i] - this.z[j]);
        if (d < near && !(d < 120 && this.crossings.length && beside(i, j))) { near = d; where = i; other = j; }
      }
    const lift = Math.abs(this.y[where] - this.y[other]);
    if (near <= widest + 5) say(where * STEP, `Two stretches are ${near.toFixed(0)} m apart, and ${(widest + 5).toFixed(0)} m is the least. Move them apart, or let them cross.`);
    else if (near <= 30 && lift >= (near - widest - 3) * 1.6) say(where * STEP, `Two stretches ${near.toFixed(0)} m apart differ ${lift.toFixed(0)} m in height. The slope between them cannot hold that.`);
    let gap = 0, from = 0, last = 0;
    for (const c of this.corners) { if (last && c.start - last > gap) { gap = c.start - last; from = last; } last = c.end; }
    if (this.loop && this.corners.length && this.corners[0].start + this.length - last > gap) { gap = this.corners[0].start + this.length - last; from = last; }
    if (gap > 320) say((from + gap / 2) % this.length, `${gap.toFixed(0)} m without a corner. Country roads feel empty after 320 m, city roads after 500 m.`);
    if (Math.max(...this.width) - Math.min(...this.width) < 2.5) say(0, 'The whole road is nearly one width. Make a few places 2.5 m wider or narrower, where the driver can see why.');
    return out;
  }
}

/** The course as the car feels it: ground to stand on and walls beside it, for the World in car.js. */
export function ground(course) {
  const parts = new Map(), walls = [];
  const put = (surface, a, b, c, d) => {
    if (!parts.has(surface)) parts.set(surface, { surface, at: [], tri: [] });
    const p = parts.get(surface), k = p.at.length / 3;
    for (const v of [a, b, c, d]) p.at.push(v.x, v.y, v.z);
    p.tri.push(k, k + 2, k + 1, k + 1, k + 2, k + 3);
  };
  const edge = (i, side, more = 0) => course.at(i === course.n - 1 && course.loop ? 0 : i * STEP, side * (course.width[i] / 2 + more));
  for (let i = 0; i < course.n - 1; i++) {
    put(course.surface[i], edge(i, -1), edge(i, 1), edge(i + 1, -1), edge(i + 1, 1));
    for (const side of [-1, 1]) {
      const a = edge(i, side, course.verge[i]), b = edge(i + 1, side, course.verge[i + 1]);
      put(course.surface[i] === 'Snow' ? 'Snow' : 'Dirt', edge(i, side), a, edge(i + 1, side), b);
      if (Math.hypot(a.x - b.x, a.z - b.z) > .01) walls.push([a.x, a.z, b.x, b.z, Math.min(a.y, b.y) - 1, Math.max(a.y, b.y) + 3]);
    }
  }
  if (!course.loop)                                      // closes both ends
    for (const i of [0, course.n - 1]) { const a = edge(i, -1, 3), b = edge(i, 1, 3); walls.push([a.x, a.z, b.x, b.z, a.y - 1, a.y + 3]); }
  return { ground: [...parts.values()], walls };
}

/** Steers at a point ahead by asking the handling for just the turn that leads there, and brakes for the tightest bend it can see. */
export function autopilot(course, car, s) {
  const v = car.speed, m = car.model, t = car.tuning, h = m.heading * Math.PI / 32768, p = course.at(s + 5 + v * .38), dx = p.x - car.at.x, dz = p.z - car.at.z;
  const x = dx * Math.cos(h) + dz * Math.sin(h), z = -dx * Math.sin(h) + dz * Math.cos(h), out = m.slide > 0 ? 0 : 1, want = 2 * v * x / (x * x + z * z) / 60 * 32768 / Math.PI;
  const full = t.Surfaces[car.surface[out]].Turn * ((1 - m.power) * t.TurnOffGas + (1 - v / (t.TopSpeed * .278)) * t.TurnLowSpeed + t.TurnBase);
  car.steer = clamp((want - m.slideTurn * t.Surfaces[car.surface[out + 2]].SlideTurn) / Math.max(full, 1), -1, 1);
  let limit = 50;
  for (let d = 4; d < 110; d += 6) {
    const bend = Math.abs(course.at(s + d + 8).heading - course.at(s + d).heading);
    const corner2 = 6 / Math.max((bend > Math.PI ? Math.PI * 2 - bend : bend) / 8, .0015);
    limit = Math.min(limit, Math.sqrt(corner2 + 10 * d));
  }
  car.gas = v < limit ? 1 : 0;
  car.brake = v > limit + 1.5 ? 1 : 0;
}

/** Lets the computer drive the course once. Returns its time and its speed at every sample, in km/h. */
export function drive(course, car) {
  const speed = Array(course.n).fill(0), end = course.loop ? course.length : course.length - 30;
  const p = course.at(8);
  car.place({ x: p.x, y: p.y, z: p.z }, p.heading);
  let s = 8, gone = 8, ticks = 0, off = 0, air = 0, still = 0;
  while (gone < end && ticks < course.length * 15 && still < 180) {
    autopilot(course, car, s);
    car.step();
    ticks++;
    const now = course.along(car.at.x, car.at.z, s), step = now.s - s;
    gone += step < -course.length / 2 ? step + course.length : step > course.length / 2 ? step - course.length : step;
    s = now.s;
    still = car.speed < 1 && ticks > 120 ? still + 1 : 0;
    if (Math.abs(now.side) > course.width[Math.floor(s / STEP)] / 2) off++;
    if (car.airborne) air++;
    speed[Math.round(s / STEP)] = car.speed * 3.6;
  }
  for (let i = 1; i < speed.length; i++) speed[i] ||= speed[i - 1];
  return { time: ticks / 60, finished: gone >= end, off: off / 60, air: air / 60, speed, top: Math.max(...speed), stopped: s };
}
