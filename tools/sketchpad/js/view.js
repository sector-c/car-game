// The course in 3D: for raising and lowering its points, and for driving it. Plain on purpose: this is about the road.
import * as THREE from '../lib/three.module.js';
import { LID, ROOF, STEP } from './course.js';
import { beside, closings, outside } from './network.js';

const COLOR = { Tarmac: 0x4a4d50, Gravel: 0x9b8b70, Dirt: 0x7d6046, Snow: 0xe4eaf0 }, GRASS = new THREE.Color(0x71805a), HIGH = new THREE.Color(0x97946f);
const random = seed => () => (seed = Math.imul(seed ^ seed >>> 15, 0x2c1b3c6d) + 0x6d2b79f5 | 0, ((seed ^ seed >>> 14) >>> 0) / 4294967296);

export class View {
  constructor(canvas) {
    this.canvas = canvas;
    const r = this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    r.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
    const scene = this.scene = new THREE.Scene();
    scene.background = new THREE.Color(0xc3d6e2);
    scene.fog = new THREE.Fog(0xc3d6e2, 250, 1900);
    scene.add(new THREE.HemisphereLight(0xe8f1ff, 0x6b6a58, 1.9));
    const sun = new THREE.DirectionalLight(0xfff1da, 2.3);
    sun.position.set(.5, .8, .35);
    scene.add(sun);
    this.camera = new THREE.PerspectiveCamera(60, 1, .3, 6000);
    this.road = new THREE.Group(); this.land = new THREE.Group(); this.handles = new THREE.Group(); this.model = new THREE.Group();
    this.car = makeCar();
    scene.add(this.road, this.land, this.handles, this.model, this.car);
    this.fog = scene.fog;
    this.orbit = { x: 0, y: 0, z: 0, turn: .6, tilt: .75, far: 500 };
    this.ray = new THREE.Raycaster();
  }

  resize() {
    const { clientWidth: w, clientHeight: h } = this.canvas;
    if (!w || !h) return;
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  clear(group) {
    for (const m of [...group.children]) { group.remove(m); m.geometry?.dispose(); if (m.isInstancedMesh) m.dispose(); }
  }

  /** The road itself: quick enough to redo on every move of the pointer. */
  setRoad(course, way = null) {
    this.clear(this.road);
    const bands = new Map(), posts = [], rail = [[], []], put = new THREE.Object3D();
    for (const road of course.roads) this.strip(course, road, bands, posts, rail, put);
    this.finish(course, way, bands, posts, rail, put);
  }

  /** One road, with what stands beside it. Where it lies on another road, the course goes first. */
  strip(course, c, bands, posts, rail, put) {
    const others = course.roads.filter(r => r !== c), sink = c === course ? 0 : -.03, edge = (i, k) => c.at(i === c.n - 1 && c.loop ? 0 : i * STEP, k);
    const quad = (color, i, a, b, lift = 0, drop = 0) => {
      if (!bands.has(color)) bands.set(color, []);
      const v = bands.get(color), half = c.width[i] / 2, half2 = c.width[i + 1] / 2, side = Math.sign(a + b);
      const at = (k, h, t) => { const p = edge(k, (Math.abs(t) > 1 ? Math.sign(t) * (h + Math.abs(t) - 1) : t * h)); return [p.x, drop && Math.abs(t) > 4.5 ? edge(k, 0).y - drop - c.lean[k] : p.y + lift, p.z]; };
      if (close && lift <= 0) lift += sink;
      if (close && (Math.abs(a) !== 1 || Math.abs(b) !== 1)) { const m = at(i, half, (a + b) / 2), n = at(i + 1, half2, (a + b) / 2); if (close.some(o => outside(o, m[0], m[2]) < .2 && outside(o, n[0], n[2]) < .2)) return; }
      const p = at(i, half, a), q = at(i, half, b), r = at(i + 1, half2, a), s = at(i + 1, half2, b);
      v.push(...p, ...r, ...q, ...q, ...r, ...s);
      return side;
    };
    let close = null;                                    // the roads that are near enough to be in the way
    // A bridge: parapets and a slab. Beside it the road stands between walls that go down to the lower road.
    const structure = (i, deck) => {
      const face = (color, p) => { if (!bands.has(color)) bands.set(color, []); const [a, b, d, e] = p; bands.get(color).push(...a, ...b, ...d, ...d, ...b, ...e); };
      const post = (k, side, y, more = 0) => { const p = edge(k, side * (c.width[k] / 2 + c.verge[k] + more)); return [p.x, y === null ? c.steep[k] ?? p.y - 3 : p.y + y, p.z]; };
      for (const side of [-1, 1]) {
        face(deck ? 0xb4b6b0 : 0x8d8f88, [post(i, side, 0), post(i, side, deck ? -1.1 : null), post(i + 1, side, 0), post(i + 1, side, deck ? -1.1 : null)]);
        if (c.verge[i] < 2.9) for (const [u, v, a, b] of [[0, 0, 0, .8], [0, .3, .8, .8], [.3, .3, .8, -1.1]]) face(0xc6c8c2, [post(i, side, a, u), post(i, side, b, v), post(i + 1, side, a, u), post(i + 1, side, b, v)]);
      }
      if (deck) face(0x6d6f6b, [post(i, -1, -1.1), post(i, 1, -1.1), post(i + 1, -1, -1.1), post(i + 1, 1, -1.1)]);
      for (const [k, next] of [[i, i - 1], [i + 1, i + 2]]) if (deck && (c.under[next] ?? null) === null) face(0x7e807a, [post(k, -1, -.1), post(k, -1, null), post(k, 1, -.1), post(k, 1, null)]);
    };
    // A tunnel: walls and a roof round the lower road, lamps, and a wall across each mouth with the hill on top.
    const spot = (k, across, y, along = 0) => { const p = edge(k, across), h = p.heading; return [p.x + Math.sin(h) * along, edge(k, 0).y + y, p.z - Math.cos(h) * along]; };
    const sheet = (color, a, b, d, e) => { if (!bands.has(color)) bands.set(color, []); bands.get(color).push(...a, ...b, ...d, ...d, ...b, ...e); };
    for (let i = 0; i < c.n - 1; i++) if (c.tube[i] && c.tube[i + 1]) {
      const w = k => c.width[k] / 2 + .6, low = -.8;
      for (const t of [-1, 1]) sheet(0xb0aa98, spot(i, t * w(i), low), spot(i, t * w(i), ROOF), spot(i + 1, t * w(i + 1), low), spot(i + 1, t * w(i + 1), ROOF));
      sheet(0x77746c, spot(i, -w(i), ROOF), spot(i, w(i), ROOF), spot(i + 1, -w(i + 1), ROOF), spot(i + 1, w(i + 1), ROOF));
      if (i % 6 === 0) for (const t of [-1, 1]) sheet(0xffc873, spot(i, t * (w(i) - .8), ROOF - .1), spot(i, t * (w(i) - .5), ROOF - .1), spot(i + 1, t * (w(i) - .8), ROOF - .1), spot(i + 1, t * (w(i) - .5), ROOF - .1));
    }
    for (const q of c.crossings) if (q.ok && q.tunnel) q.ends.forEach((k, end) => {
      const w = c.width[k] / 2 + .6, wide = w + 22, top = LID + 1.1, out = end ? .02 : -.02;
      sheet(0xa9aaa4, spot(k, -w, ROOF, out), spot(k, w, ROOF, out), spot(k, -w, top, out), spot(k, w, top, out));
      for (const t of [-1, 1]) sheet(0xa9aaa4, spot(k, t * w, -4, out), spot(k, t * wide, -4, out), spot(k, t * w, top, out), spot(k, t * wide, LID - 1, out));
      sheet(0x6c7a56, spot(k, -wide, LID - .1, out), spot(k, wide, LID - .1, out), spot(k, -wide, LID - .1, -out * 800), spot(k, wide, LID - .1, -out * 800));
    });
    for (let i = 0; i < c.n - 1; i++) {
      const met = others.filter(o => { const { i: k, f, o: across } = beside(o, c.x[i], c.z[i]); return Math.hypot(f, across) < o.width[k] / 2 + c.width[i] / 2 + 16 && Math.abs(o.y[k] - c.y[i]) < 4; });
      close = met.length ? met : null;
      const surface = COLOR[c.surface[i]];
      quad(surface, i, -1, 1);                            // numbers past 1 are metres past the road's edge, plus 1
      const deck = c.under[i] !== null && c.under[i + 1] !== null, verge = 1 + Math.max(c.verge[i], c.verge[i + 1]);
      quad(deck ? 0x9a9c98 : 0x7f8166, i, 1, verge); quad(deck ? 0x9a9c98 : 0x7f8166, i, -verge, -1);
      if (deck || c.steep[i] !== null) structure(i, deck); else if (!c.tube[i] || !c.tube[i + 1]) { quad(0x6c7a56, i, 4, 14, 0, 2.9); quad(0x6c7a56, i, -14, -4, 0, 2.9); }
      if (c.surface[i] === 'Tarmac') {
        quad(0xf2f2ec, i, -.96, -.92, .03); quad(0xf2f2ec, i, .92, .96, .03);
        if (i % 6 < 2) quad(0xf2f2ec, i, -.012, .012, .03);
      }
    }
    // Posts every 24 m, and a red and white rail round the outside of slow corners.
    const clear = (s, k) => { const p = c.at(s, k); return others.every(o => outside(o, p.x, p.z) > 1) && course.openings.every(o => [o.line, o.other ?? []].every(line => line.every(q => Math.hypot(q.x - p.x, q.z - p.z) > o.w / 2 + 2.5))); };
    const stand = (list, s, k, high) => { const p = c.at(s, k); if (!clear(s, k)) return; put.position.set(p.x, p.y + high, p.z); put.rotation.y = -p.heading; put.updateMatrix(); list.push(put.matrix.clone()); };
    for (let s = 12; s < c.length - 6; s += 24) if (c.verge[Math.round(s / STEP)] > 2.9) for (const side of [-1, 1]) stand(posts, s, side * (c.at(s).width / 2 + 1), .45);
    for (const q of c.corners) if (q.radius < 75) for (let s = q.start - 10, i = 0; s < q.end + 6; s += 2, i++) if (c.verge[Math.round(c.wrap(s) / STEP)] > 2.9) stand(rail[i >> 1 & 1], s, (q.side === 'right' ? -1 : 1) * (c.at(s).width / 2 + 2.9), .55);
  }

  /** Everything that is not one of the roads: what leads off them, barriers, the boards at the start and finish. */
  finish(c, way, bands, posts, rail, put) {
    const flat = (color, rows) => { if (!bands.has(color)) bands.set(color, []); for (let i = 0; i + 1 < rows.length; i++) { const [a, b] = rows[i], [d, e] = rows[i + 1]; bands.get(color).push(...a, ...b, ...d, ...d, ...b, ...e); } };
    const boards = [], board = (x, y, z, heading) => { put.position.set(x, y + .55, z); put.rotation.y = -heading; put.updateMatrix(); boards.push(put.matrix.clone()); };
    for (const o of c.openings) for (const line of [o.line, o.other ?? []]) if (line.length > 1) {
      const a = line[0], b = line.at(-1), l = Math.hypot(b.x - a.x, b.z - a.z), dx = (b.x - a.x) / l, dz = (b.z - a.z) / l, high = o.kind.kind === 'highway';
      const rows = (from, to, lift, keep = () => true) => { let part = []; for (const p of line) { const m = [p.x - dz * (from + to) / 2, p.z + dx * (from + to) / 2], row = [[p.x - dz * from, p.y + lift, p.z + dx * from], [p.x - dz * to, p.y + lift, p.z + dx * to]]; if (keep(...m)) part.push(row); else if (part.length) { flat.rows.push(part); part = []; } } if (part.length) flat.rows.push(part); };
      const lay = (color, from, to, lift, keep) => { flat.rows = []; rows(from, to, lift, keep); for (const r of flat.rows) flat(color, r); };
      const w = o.w / 2, off = (x, z) => outside(c, x, z) > .3;
      lay(COLOR[high ? 'Tarmac' : 'Dirt'], -w, w, -.05); lay(0x7f8166, w, w + 2.5, -.08, off); lay(0x7f8166, -w - 2.5, -w, -.08, off);
      if (high) { lay(0xf2f2ec, w - .35, w - .2, -.015, off); lay(0xf2f2ec, .2 - w, .35 - w, -.015, off); line.forEach((p, i) => { if (i % 2 && i + 1 < line.length && off(p.x, p.z)) { const q = line[i + 1], at = (v, t) => [v.x - dz * t, v.y - .015, v.z + dx * t]; flat(0xf2f2ec, [[at(p, -.08), at(p, .08)], [at(q, -.08), at(q, .08)]]); } }); }
      // the road is closed where it meets the verge
      for (let i = 0, last = null; i < c.n - 1; i++) for (const side of [-1, 1]) { const e = c.at(i * STEP, side * (c.width[i] / 2 + 3)), u = (e.x - a.x) * dx + (e.z - a.z) * dz, v = Math.abs((e.z - a.z) * dx - (e.x - a.x) * dz); if (u > 0 && u < l && v < w + 1 && Math.abs(e.y - a.y) < 15 && (!last || Math.hypot(e.x - last.x, e.z - last.z) > 2.9)) { last = e; board(e.x, e.y, e.z, e.heading + Math.PI / 2); } }
    }
    if (way) for (const q of closings(c, way)) { const n = Math.max(2, Math.round(Math.hypot(q.b.x - q.a.x, q.b.z - q.a.z) / 3)); for (let i = 0; i < n; i++) { const t = (i + .5) / n; board(q.a.x + (q.b.x - q.a.x) * t, q.a.y + (q.b.y - q.a.y) * t, q.a.z + (q.b.z - q.a.z) * t, q.a.heading); } }
    this.skirts = [];
    for (const [color, at] of bands) {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(at, 3));
      g.computeVertexNormals();
      const m = new THREE.Mesh(g, new THREE[color === 0xffc873 ? 'MeshBasicMaterial' : 'MeshLambertMaterial']({ color, side: THREE.DoubleSide }));
      this.road.add(m);
      if (color === 0x6c7a56) { m.visible = this.land.visible; this.skirts.push(m); }
    }
    // Boards at the start and finish.
    const stand = (list, s, k, high) => { const p = c.at(s, k); put.position.set(p.x, p.y + high, p.z); put.rotation.y = -p.heading; put.updateMatrix(); list.push(put.matrix.clone()); };
    const many = (list, size, color) => {
      if (!list.length) return;
      const m = new THREE.InstancedMesh(new THREE.BoxGeometry(...size), new THREE.MeshLambertMaterial({ color }), list.length);
      list.forEach((x, i) => m.setMatrixAt(i, x));
      this.road.add(m);
    };
    many(posts, [.14, .9, .1], 0xf5f5f0); many(rail[0], [.16, .7, 2.05], 0xd2301c); many(rail[1], [.16, .7, 2.05], 0xf5f5f0); many(boards, [2.7, 1, .22], 0xd2301c); many(boards, [2.4, .3, .26], 0xf5f5f0);
    for (const s of c.loop ? [0] : [10, c.length - 30]) {
      const beam = [], legs = [], w = c.at(s).width + 3;
      stand(beam, s, 0, 5.4); stand(legs, s, -w / 2, 2.8); stand(legs, s, w / 2, 2.8);
      many(beam, [w, .9, .4], 0xd2301c); many(legs, [.35, 5.6, .35], 0x2b2e2d);
    }
  }

  /** The country around it, which follows the road's height. Slower, so it waits until the road rests. */
  setLand(c) {
    this.clear(this.land);
    const cell = Math.max(10, c.length / 260), pad = 220, lo = a => Math.min(...a) - pad, hi = a => Math.max(...a) + pad;
    const x0 = lo(c.x), z0 = lo(c.z), nx = Math.ceil((hi(c.x) - x0) / cell), nz = Math.ceil((hi(c.z) - z0) / cell);
    const every = Math.max(1, Math.floor(c.n / 260)), at = [], color = [], tri = [], low = Math.min(...c.y), span = Math.max(Math.max(...c.y) - low, 30), tint = new THREE.Color();
    const spare = [];                                    // side routes, and what leads off the road: the land lies below them too
    for (const b of c.branches) for (let i = 0; i < b.n; i += every) spare.push([b.x[i], b.z[i], b.y[i], .5 + Math.abs(b.camber[i]) * b.width[i] / 2]);
    for (const o of c.openings) for (const line of [o.line, o.other ?? []]) for (const p of line) spare.push([p.x, p.z, p.y, .3]);
    const near = [], bridges = [];                       // the land keeps off the road below a bridge
    for (const q of c.crossings) if (q.ok && !q.tunnel) for (let d = -q.half - 40; d <= q.half + 40; d += 4) { const i = Math.round(c.wrap(q.under + d) / STEP); bridges.push({ i, r: (c.width[i] / 2 + 4 + cell * 1.45) ** 2 }); }
    const over = new Set(), front = new Set(), tubes = c.crossings.filter(q => q.ok && q.tunnel).map(q => { const list = []; for (let i = q.ends[0]; ; i = (i + 1) % (c.loop ? c.n - 1 : c.n)) { list.push([i, i === q.ends[0] ? -1 : i === q.ends[1] ? 1 : 0]); if (i === q.ends[1]) return list; } });
    for (let k = 0; k <= nz; k++) for (let i = 0; i <= nx; i++) {
      const x = x0 + i * cell, z = z0 + k * cell;
      let sum = 0, all = 0, close = Infinity, under = 0, cap = Infinity;
      for (const b of bridges) { const d = (c.x[b.i] - x) ** 2 + (c.z[b.i] - z) ** 2; if (d < b.r) cap = Math.min(cap, c.y[b.i] - 2.4 - c.lean[b.i]); }
      for (let q = 0; q < c.n; q += every) {
        if (c.under[q] !== null || c.tube[q]) continue;
        const d = (c.x[q] - x) ** 2 + (c.z[q] - z) ** 2, w = 1 / (d + 60) ** 2;
        sum += w * c.y[q]; all += w;
        if (d < close) { close = d; under = c.y[q] - c.lean[q]; }
      }
      for (const [px, pz, py, lean] of spare) {
        const d = (px - x) ** 2 + (pz - z) ** 2, w = 1 / (d + 60) ** 2;
        sum += w * py; all += w;
        if (d < close) { close = d; under = py - lean; }
      }
      let floor = -Infinity, open = Infinity;               // over a tunnel the ground stays above its roof, and in front of a mouth it stays below the road
      for (const q of tubes) for (const [i, end] of q) {
        const dx = x - c.x[i], dz = z - c.z[i];
        if (dx * dx + dz * dz > 900) continue;
        const h = c.heading[i], out = (dx * Math.sin(h) - dz * Math.cos(h)) * end, side = Math.abs(dx * Math.cos(h) + dz * Math.sin(h));
        if (side > c.width[i] / 2 + 2 + cell * 1.42) continue;
        if (end && out > 0) { if (out < cell * 1.45) open = Math.min(open, c.y[i] - 2.4); } else if (!end ? Math.abs(out) < 1 || dx * dx + dz * dz < side * side + 9 : out > -3) floor = Math.max(floor, c.y[i] + LID + .1);
      }
      if (floor > -Infinity) over.add(at.length / 3); else if (open < Infinity) { front.add(at.length / 3); cap = Math.min(cap, open); }
      const far = Math.sqrt(close), y = sum / all, hill = Math.sin(x * .013) * Math.cos(z * .011) * Math.min(Math.max(far - 40, 0) * .09, 12);
      near.push(far);
      at.push(x, Math.max(floor, Math.min(far < 30 ? Math.min(y, under) - 2.4 : y - 2.4 + hill, cap)), z);
      tint.copy(GRASS).lerp(HIGH, Math.min(Math.max((y - low) / span, 0), 1) * .8 + hill * .02);
      color.push(tint.r, tint.g, tint.b);
    }
    for (let k = 0; k < nz; k++) for (let i = 0; i < nx; i++) { const a = k * (nx + 1) + i, b = a + nx + 1; for (const t of [[a, b, a + 1], [a + 1, b, b + 1]]) if (!(t.some(v => over.has(v)) && t.some(v => front.has(v)))) tri.push(...t); }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(at, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(color, 3));
    g.setIndex(tri);
    g.computeVertexNormals();
    this.land.add(new THREE.Mesh(g, new THREE.MeshLambertMaterial({ vertexColors: true })));
    // Simple trees, so that speed can be felt.
    const next = random(7), spots = [], put = new THREE.Object3D();
    for (let k = 0; k < 1500 && spots.length < 900; k++) {
      const i = Math.floor(next() * c.n), side = next() < .5 ? -1 : 1, p = c.at(i * STEP, side * (c.width[i] / 2 + 15 + next() ** 2 * 70));
      let clear = Infinity;
      for (let q = 0; q < c.n; q += 3) clear = Math.min(clear, Math.hypot(c.x[q] - p.x, c.z[q] - p.z) - c.width[q] / 2);
      for (const [x, z] of spare) clear = Math.min(clear, Math.hypot(x - p.x, z - p.z) - 5);
      if (clear < 11) continue;
      const gx = (p.x - x0) / cell, gz = (p.z - z0) / cell, a = Math.floor(gz) * (nx + 1) + Math.floor(gx), fx = gx % 1, fz = gz % 1, h = j => at[j * 3 + 1];
      const y = (h(a) * (1 - fx) + h(a + 1) * fx) * (1 - fz) + (h(a + nx + 1) * (1 - fx) + h(a + nx + 2) * fx) * fz, size = .7 + next() * .8;
      put.position.set(p.x, y + 4 * size, p.z); put.scale.setScalar(size); put.updateMatrix();
      spots.push(put.matrix.clone());
    }
    const trees = new THREE.InstancedMesh(new THREE.ConeGeometry(2.1, 8.6, 7), new THREE.MeshLambertMaterial({ color: 0x45583c }), spots.length);
    spots.forEach((m, i) => trees.setMatrixAt(i, m));
    this.land.add(trees);
  }

  /** For shaping heights the country makes way for a flat table, and the road stands on walls that show how high it is. */
  setModel(c) {
    this.clear(this.model);
    const main = c, low = Math.min(...c.roads.flatMap(r => r.y)) - 8, at = [], tri = [], color = [], tint = new THREE.Color(), span = Math.max(Math.max(...c.y) - low, 40);
    for (const c of main.roads) {
    const base = at.length / 3, hidden = new Set();
    for (let i = 0; i < c.n; i++) for (const side of [-1, 1]) {
      const p = c.at(i === c.n - 1 && c.loop ? 0 : i * STEP, side * (c.width[i] / 2 + c.verge[i] - (c.steep[i] === null ? 0 : .4)));      // behind the walls of a bridge
      if (main.roads.some(o => o !== c && outside(o, p.x, p.z) < 2.5 && Math.abs(o.y[beside(o, p.x, p.z).i] - p.y) < 3)) hidden.add(i * 4 + side + 1);
      tint.setHex(0xb98a5a).lerp(HIGH.clone().setHex(0xe9dcb8), (p.y - low) / span);
      at.push(p.x, p.y - .05, p.z, p.x, low, p.z); color.push(tint.r, tint.g, tint.b, tint.r * .55, tint.g * .55, tint.b * .55);
    }
    for (let i = 0; i < c.n - 1; i++) if (c.under[i] === null || c.under[i + 1] === null) for (const k of [0, 2]) { if (hidden.has(i * 4 + k) || hidden.has(i * 4 + 4 + k)) continue; const a = base + i * 4 + k; tri.push(a, a + 4, a + 1, a + 1, a + 4, a + 5); }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(at, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(color, 3)); g.setIndex(tri);
    this.model.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide })));
    const mid = a => (Math.min(...a) + Math.max(...a)) / 2, size = Math.ceil((Math.max(Math.max(...c.x) - Math.min(...c.x), Math.max(...c.z) - Math.min(...c.z)) + 400) / 200) * 200;
    const table = new THREE.Mesh(new THREE.PlaneGeometry(size, size).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xdfe3da })), lines = new THREE.GridHelper(size, size / 100, 0xb4bcae, 0xc6ccc0);
    table.position.set(mid(c.x), low - .5, mid(c.z)); lines.position.set(mid(c.x), low, mid(c.z));
    this.model.add(table, lines);
  }

  /** 'shape' for the table with handles, 'drive' for the country with the car. */
  stand(mode) {
    const shape = mode === 'shape';
    this.model.visible = this.handles.visible = shape;
    this.land.visible = this.car.visible = !shape;
    this.scene.fog = shape ? null : this.fog;
    this.skirts?.forEach(m => { m.visible = !shape; });
  }

  /** A ball on a pole above every point of the course. */
  setHandles(course, selected, branch = null) {
    this.clear(this.handles);
    course.roads.forEach((c, r) => c.knots.forEach((_, i) => {
      const p = c.at(c.knots[i]), mine = r ? r - 1 : null, on = i === selected && mine === branch;
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(.5, .5, 1, 6), new THREE.MeshBasicMaterial({ color: on ? 0xd2301c : 0xffffff, fog: false }));
      const ball = new THREE.Mesh(new THREE.SphereGeometry(1, 20, 14), new THREE.MeshLambertMaterial({ color: on ? 0xd2301c : 0xffffff, emissive: on ? 0x7a1408 : 0x555555, fog: false }));
      ball.userData.point = { i, on: mine };
      Object.assign(ball.userData, { pole, road: new THREE.Vector3(p.x, p.y, p.z) });
      this.handles.add(pole, ball);
    }));
  }

  aimOrbit() {
    const o = this.orbit, flat = Math.cos(o.tilt) * o.far;
    this.camera.fov = 50;
    this.camera.position.set(o.x + Math.sin(o.turn) * flat, o.y + Math.sin(o.tilt) * o.far, o.z + Math.cos(o.turn) * flat);
    this.camera.lookAt(o.x, o.y, o.z);
    this.camera.updateProjectionMatrix();
    for (const b of this.handles.children) if (b.userData.pole) {              // the same size on screen near and far
      const { road, pole } = b.userData, size = Math.max(this.camera.position.distanceTo(road) * .0125, .8), up = size * 4;
      b.position.copy(road).y += up; b.scale.setScalar(size);
      pole.position.copy(road).y += up / 2; pole.scale.set(size * .22, up, size * .22);
    }
  }

  frame(c) {
    const mid = a => (Math.min(...a) + Math.max(...a)) / 2, wide = a => Math.max(...a) - Math.min(...a);
    Object.assign(this.orbit, { x: mid(c.x), y: mid(c.y), z: mid(c.z), far: Math.max(wide(c.x) / Math.min(this.camera.aspect, 1.6), wide(c.z)) * 1.15 + 120 });
  }

  pick(x, y) {
    const box = this.canvas.getBoundingClientRect();
    this.camera.updateMatrixWorld();
    const p = new THREE.Vector3();
    let best = null, least = 26;
    for (const b of this.handles.children) if (b.userData.pole) {
      p.copy(b.position).project(this.camera);
      const d = Math.hypot((p.x + 1) / 2 * box.width - x + box.left, (1 - p.y) / 2 * box.height - y + box.top);
      if (p.z < 1 && d < least) { least = d; best = b.userData.point; }
    }
    return best;
  }

  /** Metres of height that one pixel of screen stands for, at a point of the course. */
  perPixel(p) { return 2 * Math.tan(this.camera.fov * Math.PI / 360) * this.camera.position.distanceTo(new THREE.Vector3(p.x, p.y, p.z)) / this.canvas.clientHeight / Math.max(Math.cos(this.orbit.tilt), .35); }

  render() { this.renderer.render(this.scene, this.camera); }
}

/** A plain car of the real size: 1.8 m by 4 m. It is there to judge the road, not to look at. */
function makeCar() {
  const car = new THREE.Group(), body = new THREE.Group(), box = (w, h, l, x, y, z, color) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, l), new THREE.MeshLambertMaterial({ color })); m.position.set(x, y, z); body.add(m); return m; };
  box(1.76, .5, 3.95, 0, .55, 0, 0xf0f0ea); box(1.5, .46, 1.9, 0, 1.0, .25, 0x23282b); box(1.46, .06, 1.6, 0, 1.25, .28, 0xf0f0ea);
  box(.3, .5, 3.96, 0, .56, 0, 0xd2301c); box(1.5, .05, .32, 0, 1.12, 1.85, 0xd2301c);
  for (const x of [-.55, .55]) { box(.4, .14, .05, x, .62, 1.98, 0x8a1a10); box(.4, .16, .05, x, .6, -1.98, 0xfdf6d0); }
  car.wheels = [[-.8, -1.3], [.8, -1.3], [-.8, 1.3], [.8, 1.3]].map(([x, z]) => {
    const hub = new THREE.Group(), w = new THREE.Mesh(new THREE.CylinderGeometry(.31, .31, .22, 14), new THREE.MeshLambertMaterial({ color: 0x17191a }));
    w.rotation.z = Math.PI / 2; hub.position.set(x, .31, z); hub.add(w); car.add(hub);
    return hub;
  });
  car.add(body);
  return car;
}
