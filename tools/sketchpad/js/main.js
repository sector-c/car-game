// The editor: one sketch, its undo history, and the three ways to look at it.
import { Vector3 } from '../lib/three.module.js';
import { Car, World, DEFAULTS } from './car.js';
import { Controls } from './controls.js';
import { Sound } from './sound.js';
import { Course, SURFACES, STEP, autopilot, drive, ground } from './course.js';
import { Plan, Profile } from './plan.js';
import { View } from './view.js';

const $ = q => document.querySelector(q), body = document.body, clamp = (x, a, b) => Math.min(Math.max(x, a), b);
const keep = (k, v) => { try { return v === undefined ? localStorage.getItem(k) : localStorage.setItem(k, v); } catch { return null; } };
const clock = t => `${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, '0')}`;
const plan = new Plan($('#plan')), profile = new Profile($('#profile'));
const { tuning, courses } = await (await fetch('data/start.json')).json(), car = { ...DEFAULTS, ...tuning };
let view3d;
try { view3d = new View($('#view')); } catch { for (const b of document.querySelectorAll('[data-view=shape], [data-view=drive]')) { b.disabled = true; b.title = 'This browser cannot show 3D graphics'; } }

const empty = () => ({ id: null, title: 'New course', loop: false, points: [], marks: [], tunnels: [] });
let sketch = empty(), course = null, run = null, world = null, selected = null, mode = 'map', tool = 'move', stroke = null, hover = null, look = null;
let past = [], ahead = [], calm = JSON.stringify(sketch), saved = calm, later = 0, db = null;

// ------------------------------------------------------------ changing the course
/** After every change, also halfway through a drag. */
function change() {
  if (selected !== null && !sketch.points[selected]) selected = null;
  course = sketch.points.length > 1 ? new Course(sketch) : null;
  if (course) for (const q of course.crossings) if (q.mark) Object.assign(q.mark, { x: +q.x.toFixed(1), z: +q.z.toFixed(1) });       // a tunnel moves with its crossing
  run = world = null;
  if (course) for (const m of sketch.marks) m.at = clamp(m.at, 0, course.length);
  if (mode === 'shape' && course) { view3d.setRoad(course); view3d.setModel(course); view3d.setHandles(course, selected); }
  clearTimeout(later);
  later = setTimeout(settle, 220);
  panel();
  redraw();
}
/** Once the pointer rests: lets the computer drive it, and looks for problems. */
function settle() {
  clearTimeout(later);
  if (course && !run) {
    world = new World(ground(course));
    const c = new Car(world, car);
    const place = c.place.bind(c);
    c.place = (p, heading) => place(new Vector3(p.x, p.y, p.z), heading);
    run = drive(course, c);
  }
  keep('course-draft', JSON.stringify(sketch));
  panel(); list(); redraw();
}
/** Makes a change one step of the history. */
function commit() {
  const now = JSON.stringify(sketch);
  if (now === calm) return;
  past.push(calm); if (past.length > 200) past.shift();
  ahead = []; calm = now;
  panel();
}
function travel(from, to) {
  if (!from.length) return;
  to.push(calm);
  sketch = JSON.parse(calm = from.pop());
  change(); title();
}
function load(next, fresh = true) {
  const num = (v, or) => Number.isFinite(+v) ? +v : or;
  sketch = { id: next.id ?? null, title: String(next.title || 'Course').slice(0, 40), loop: !!next.loop,
    points: (next.points ?? []).slice(0, 400).map(p => ({ x: num(p.x, 0), z: num(p.z, 0), r: clamp(num(p.r, 40), 5, 2000), y: num(p.y, 0), w: clamp(num(p.w, 11), 5, 20), b: clamp(num(p.b, 0), 0, 30), s: SURFACES.includes(p.s) ? p.s : 'Tarmac' })),
    marks: (next.marks ?? []).slice(0, 200).map(m => ({ at: num(m.at, 0), text: String(m.text ?? '') })),
    tunnels: (next.tunnels ?? []).slice(0, 50).map(m => ({ x: num(m.x, 0), z: num(m.z, 0) })) };
  if (fresh) { past = []; ahead = []; }
  calm = saved = JSON.stringify(sketch);
  selected = look = null;
  title(); show('map'); change(); plan.fit(course ? road2() : sketch.points); settle();
  if (!sketch.points.length) pick('draw'); else pick('move');
}
const road2 = () => course.x.map((x, i) => ({ x, z: course.z[i] })), title = () => { $('#title').value = sketch.title; };

/** Between two points, everything about the new one is between theirs. */
function insert(i, x, z) {
  const a = sketch.points[i], b = sketch.points[(i + 1) % sketch.points.length], t = clamp(Math.hypot(x - a.x, z - a.z) / Math.max(Math.hypot(b.x - a.x, b.z - a.z), 1), 0, 1);
  sketch.points.splice(i + 1, 0, { x, z, r: 50, y: +(a.y + (b.y - a.y) * t).toFixed(1), w: a.w, b: 0, s: a.s });
  selected = i + 1;
}
/** The leg of the drawn line closest to a place on the map. */
function leg(x, z) {
  const P = sketch.points;
  let best = Infinity, found = 0;
  for (let i = 0; i < (sketch.loop ? P.length : P.length - 1); i++) {
    const a = P[i], b = P[(i + 1) % P.length], ux = b.x - a.x, uz = b.z - a.z, t = clamp(((x - a.x) * ux + (z - a.z) * uz) / (ux * ux + uz * uz || 1), 0, 1), d = Math.hypot(x - a.x - ux * t, z - a.z - uz * t);
    if (d < best) { best = d; found = i; }
  }
  return found;
}
/** A freehand line becomes points: as few as follow it within a few metres, each with a corner that fits. */
function finishStroke(line) {
  const thin = (a, b) => {
    let far = 0, at = 0;
    const p = line[a], q = line[b], long = Math.hypot(q.x - p.x, q.z - p.z);
    for (let i = a + 1; i < b; i++) { const x = line[i].x - p.x, z = line[i].z - p.z, d = long < 30 ? Math.hypot(x, z) : Math.abs(x * (q.z - p.z) - z * (q.x - p.x)) / long; if (d > far) { far = d; at = i; } }
    return far > 11 ? [...thin(a, at), ...thin(at, b).slice(1)] : [line[a], line[b]];
  };
  let size = 0;
  for (let i = 1; i < line.length; i++) size += Math.hypot(line[i].x - line[i - 1].x, line[i].z - line[i - 1].z);
  if (size < 60) return;
  const P = sketch.points, end = P.at(-1), near = (a, b, d) => Math.hypot(a.x - b.x, a.z - b.z) < d, reach = Math.max(25, 22 / plan.zoom);
  const on = end && !sketch.loop && near(line[0], end, reach), first = on ? P[0] : line[0];
  let found = thin(0, line.length - 1).filter((p, i, a) => !i || !near(p, a[i - 1], 22));
  const closes = near(line.at(-1), first, reach) && (on || size > 300);
  if (closes) found.pop();
  if (on) found.shift();
  const base = on ? end : { y: 0, w: 11, s: 'Tarmac' };
  found = found.map(p => ({ x: Math.round(p.x), z: Math.round(p.z), r: 40, y: base.y, w: base.w, b: 0, s: base.s }));
  const all = on ? [...P, ...found] : found, n = all.length, from = on ? P.length : 0;
  if (n < 2) return;
  for (let i = Math.max(from, closes ? 0 : 1); i < (closes ? n : n - 1); i++) {
    const a = all[(i + n - 1) % n], b = all[i], c = all[(i + 1) % n], d = Math.atan2(c.x - b.x, b.z - c.z) - Math.atan2(b.x - a.x, a.z - b.z), turn = Math.abs(Math.atan2(Math.sin(d), Math.cos(d)));
    b.r = Math.round(clamp(Math.min(Math.hypot(b.x - a.x, b.z - a.z), Math.hypot(c.x - b.x, c.z - b.z)) * .48 / Math.max(Math.tan(Math.min(turn, 3) / 2), .05), 14, 200));
  }
  sketch.points = all; sketch.loop = closes && n > 2;
  if (!on) sketch.marks = [];
  selected = null;
  change(); commit(); pick('move');
}

// ------------------------------------------------------------ what the page shows
function show(next) {
  if (next !== 'map' && !course) return toast('Draw a road first.');
  if (mode === 'drive' && next !== 'drive') { sound.rest(); }
  mode = next;
  body.classList.remove('map', 'shape', 'drive', 'finished');
  body.classList.add(mode);
  for (const b of document.querySelectorAll('[data-view]')) b.setAttribute('aria-pressed', b.dataset.view === mode);
  if (mode !== 'map') {
    if (!run) settle();
    view3d.resize();
    view3d.stand(mode);
    view3d.setRoad(course);
    if (mode === 'shape') { view3d.setModel(course); view3d.setHandles(course, selected); } else view3d.setLand(course);
    if (mode === 'shape') view3d.frame(course); else startDrive();
  }
  hint(); redraw();
}
function pick(next) {
  tool = next;
  $('#move').setAttribute('aria-pressed', tool === 'move'); $('#draw').setAttribute('aria-pressed', tool === 'draw');
  hint();
}
function hint() {
  const touch = body.classList.contains('touch');
  $('#hint').textContent = mode === 'shape' ? (touch ? 'Drag a ball up or down to change the height. One finger turns the view, two move and zoom.' : 'Drag a ball up or down to change the height. Drag the ground to turn, right drag to move, wheel to zoom.')
    : tool === 'draw' ? (sketch.points.length ? 'Draw on from the end to make the road longer. Start anywhere else for a new road. End at the start for a circuit.' : 'Draw your road here. End where you started for a circuit.')
      : 'Drag a point to move it. Drag the road itself to bend it. Drag the paper to look around.';
}
function panel() {
  const facts = [], p = selected === null ? null : sketch.points[selected];
  const fact = (value, name) => facts.push([value, name]);
  if (course) {
    fact(course.length >= 1000 ? `${(course.length / 1000).toFixed(2)} km` : `${course.length} m`, 'long');
    fact(run ? run.finished ? clock(run.time) : 'Stuck' : '...', run && !run.finished ? `at ${run.stopped.toFixed(0)} m` : 'by the computer');
    fact(run ? `${run.top.toFixed(0)} km/h` : '...', 'top speed');
    fact(course.corners.length, 'corners');
    for (const kind of ['bridge', 'tunnel']) { const many = course.crossings.filter(q => q.ok && q.tunnel === (kind === 'tunnel')).length; if (many) fact(many, many === 1 ? kind : kind + 's'); }
  }
  $('#facts').replaceChildren(...facts.map(([v, n]) => { const d = document.createElement('div'), b = document.createElement('b'); b.textContent = v; d.append(b, n); return d; }));
  $('#point').hidden = !p;
  if (p) {
    $('#point h2').textContent = `Point ${selected + 1} of ${sketch.points.length}`;
    const got = course?.radii[selected] ?? 0, turns = !!course?.turn[selected];
    $('#r-out').textContent = !turns ? 'straight here' : got < p.r - 1 ? `${got.toFixed(0)} m, no room for ${p.r.toFixed(0)}` : `${p.r.toFixed(0)} m`;
    $('#y-out').textContent = `${p.y.toFixed(1)} m`; $('#w-out').textContent = `${p.w} m`;
    $('#b-out').textContent = !turns ? 'straight here' : p.b ? `${p.b}°` : 'nearly flat';
    for (const k of ['r', 'y', 'w', 'b']) { const e = $('#' + k); if (k === 'y') { e.min = Math.min(-20, p.y); e.max = Math.max(120, p.y); } if (k === 'r' || k === 'b') e.disabled = !turns; if (document.activeElement !== e || +e.value !== p[k]) e.value = p[k]; }
    for (const b of document.querySelectorAll('#s button')) b.setAttribute('aria-pressed', b.textContent === p.s);
    $('#remove').disabled = sketch.points.length < 3;
  }
  $('#loop').checked = sketch.loop; $('#loop').disabled = sketch.points.length < 3;
  $('#undo').disabled = !past.length; $('#redo').disabled = !ahead.length;
}
/** Problems and flags. Slower to work out, so only when the course rests. */
function list() {
  const found = course ? course.problems() : [], say = (at, text) => found.push({ at, text });
  if (run && !run.finished) say(run.stopped, `The computer driver got stuck at ${run.stopped.toFixed(0)} m.`);
  else if (run?.off > .5) say(0, `The computer driver left the road for ${run.off.toFixed(1)} s.`);
  $('#checks ul').replaceChildren(...found.map(q => { const li = document.createElement('li'), b = document.createElement('button'); b.textContent = q.text; b.onclick = () => lookAt(q.at); li.append(b); if (q.bridge) { const fix = document.createElement('button'); fix.className = 'fix'; fix.textContent = q.bridge.tunnel ? 'Make room for the tunnel' : 'Make a bridge'; fix.onclick = () => { sketch.points = course.bridge(q.bridge); selected = null; change(); commit(); settle(); }; li.append(fix); } return li; }));
  if (!found.length) { const li = document.createElement('li'); li.className = 'fine'; li.textContent = course ? 'Nothing. The level builder can use this road.' : 'Draw a road first.'; $('#checks ul').append(li); }
  const cross = course?.crossings ?? [];
  $('#cross').hidden = !cross.length;
  $('#cross ul').replaceChildren(...cross.map((q, i) => {
    const li = document.createElement('li'), go = document.createElement('button'), pair = document.createElement('div');
    go.textContent = `Crossing ${i + 1}: over at ${q.over.toFixed(0)} m, under at ${q.under.toFixed(0)} m`; go.onclick = () => lookAt(q.over);
    pair.className = 'pair';
    for (const kind of ['Bridge', 'Tunnel']) {
      const b = document.createElement('button');
      b.textContent = kind; b.setAttribute('aria-pressed', q.tunnel === (kind === 'Tunnel'));
      b.onclick = () => {
        if (q.tunnel === (kind === 'Tunnel')) return;
        if (q.mark) sketch.tunnels = sketch.tunnels.filter(m => m !== q.mark); else sketch.tunnels.push({ x: +q.x.toFixed(1), z: +q.z.toFixed(1) });
        change();
        const now = course.crossings.find(k => Math.hypot(k.x - q.x, k.z - q.z) < 5);
        if (now && now.lift < now.need && q.ok) { sketch.points = course.bridge(now); selected = null; change(); }      // a tunnel needs more height than a bridge
        commit(); settle();
        if (mode === 'drive') show('map');
      };
      pair.append(b);
    }
    li.append(go, pair);
    return li;
  }));
  $('#flags').hidden = !sketch.marks.length;
  $('#flags ul').replaceChildren(...sketch.marks.map((m, i) => {
    const li = document.createElement('li'), go = document.createElement('button'), t = document.createElement('input'), x = document.createElement('button');
    go.textContent = `${i + 1}: ${m.at.toFixed(0)} m`; go.onclick = () => lookAt(m.at);
    t.value = m.text; t.placeholder = 'What about it?'; t.setAttribute('aria-label', `Note on flag ${i + 1}`); t.oninput = () => { m.text = t.value; keep('course-draft', JSON.stringify(sketch)); }; t.onchange = commit;
    x.textContent = 'Remove'; x.onclick = () => { sketch.marks.splice(i, 1); commit(); settle(); };
    li.append(go, t, x);
    return li;
  }));
}
function lookAt(s) {
  show('map');
  look = s;
  const p = course.at(s);
  plan.x = p.x; plan.z = p.z; plan.zoom = Math.max(plan.zoom, .9);
  redraw();
}
let dirty = false;
function redraw() { dirty = true; }
let quiet = 0;
function toast(text) { const t = $('#toast'); t.textContent = text; t.classList.add('on'); clearTimeout(quiet); quiet = setTimeout(() => t.classList.remove('on'), 3200); }

// ------------------------------------------------------------ pointers on the map, in 3D and on the height strip
const fingers = new Map(), stage = $('#stage');
let grab = null, pinch = null;
const here = e => { const b = stage.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
function pointAt(u, v) {
  let best = null, least = body.classList.contains('touch') ? 24 : 15;
  sketch.points.forEach((p, i) => { const [x, y] = plan.toScreen(p.x, p.z), d = Math.hypot(x - u, y - v); if (d < least) { least = d; best = i; } });
  return best;
}
const onRoad = w => { if (!course) return false; const a = course.along(w.x, w.z); return Math.abs(a.side) < Math.max(course.at(a.s).width / 2, 9 / plan.zoom); };
function down(e) {
  if (mode === 'drive' || e.button > 2) return;
  if (e.pointerType === 'touch') body.classList.add('touch');
  const [u, v] = here(e);
  fingers.set(e.pointerId, [u, v]);
  e.currentTarget.setPointerCapture(e.pointerId);
  if (document.activeElement !== body) document.activeElement.blur();
  if (fingers.size === 2) { if (grab?.moved) commit(); grab = null; stroke = null; const [a, b] = [...fingers.values()]; pinch = { far: Math.hypot(a[0] - b[0], a[1] - b[1]), u: (a[0] + b[0]) / 2, v: (a[1] + b[1]) / 2 }; return; }
  const from = { u, v, moved: false };
  if (mode === 'shape') {
    const i = view3d.pick(e.clientX, e.clientY);
    if (i !== null && e.button === 0) { selected = i; view3d.setHandles(course, i); panel(); redraw(); grab = { ...from, kind: 'lift', i, y: sketch.points[i].y, per: Math.min(view3d.perPixel(course.at(course.knots[i])), .5) }; } else grab = { ...from, kind: e.button ? 'slide' : 'turn' };
    return;
  }
  const w = plan.toWorld(u, v), i = pointAt(u, v);
  look = null;
  if (tool === 'draw' && e.button === 0) { stroke = [sketch.points.length && !sketch.loop && i === sketch.points.length - 1 ? { ...sketch.points[i] } : w]; grab = { ...from, kind: 'draw' }; }
  else if (i !== null && e.button === 0) { selected = i; grab = { ...from, kind: 'point', i, dx: sketch.points[i].x - w.x, dz: sketch.points[i].z - w.z }; panel(); } else if (e.button === 0 && onRoad(w)) grab = { ...from, kind: 'road', w };
  else grab = { ...from, kind: 'pan' };
  redraw();
}
function move(e) {
  const [u, v] = here(e);
  if (!fingers.has(e.pointerId)) {
    if (mode === 'map' && tool === 'move') { const w = plan.toWorld(u, v), h = pointAt(u, v) === null && onRoad(w) ? w : null; stage.style.cursor = h || pointAt(u, v) !== null ? 'grab' : ''; if (!!h || !!hover) { hover = h; redraw(); } } else stage.style.cursor = mode === 'map' ? 'crosshair' : '';
    return;
  }
  const last = fingers.get(e.pointerId), du = u - last[0], dv = v - last[1];
  fingers.set(e.pointerId, [u, v]);
  if (pinch && fingers.size === 2) {
    const [a, b] = [...fingers.values()], far = Math.hypot(a[0] - b[0], a[1] - b[1]), mu = (a[0] + b[0]) / 2, mv = (a[1] + b[1]) / 2;
    if (mode === 'map') { zoomMap(far / pinch.far, mu, mv); plan.x -= (mu - pinch.u) / plan.zoom; plan.z -= (mv - pinch.v) / plan.zoom; } else { zoom3d(pinch.far / far); slide(mu - pinch.u, mv - pinch.v); }
    pinch = { far, u: mu, v: mv };
    return redraw();
  }
  if (!grab) return;
  if (!grab.moved && Math.hypot(u - grab.u, v - grab.v) < 4) return;
  grab.moved = true;
  const w = plan.toWorld(u, v);
  if (grab.kind === 'road') { insert(leg(grab.w.x, grab.w.z), w.x, w.z); grab = { ...grab, kind: 'point', i: selected, dx: 0, dz: 0 }; }
  if (grab.kind === 'point') { Object.assign(sketch.points[grab.i], { x: +(w.x + grab.dx).toFixed(1), z: +(w.z + grab.dz).toFixed(1) }); hover = null; change(); }
  else if (grab.kind === 'pan') { plan.x -= du / plan.zoom; plan.z -= dv / plan.zoom; redraw(); }
  else if (grab.kind === 'draw') { const q = stroke.at(-1); if (Math.hypot(w.x - q.x, w.z - q.z) > 4 / plan.zoom) stroke.push(w); redraw(); }
  else if (grab.kind === 'lift') { sketch.points[grab.i].y = clamp(+(grab.y - (v - grab.v) * grab.per).toFixed(1), -60, 400); change(); }
  else if (grab.kind === 'turn') { const o = view3d.orbit; o.turn -= du * .006; o.tilt = clamp(o.tilt + dv * .005, .08, 1.5); redraw(); }
  else if (grab.kind === 'slide') { slide(du, dv); redraw(); }
}
function up(e) {
  if (!fingers.delete(e.pointerId)) return;
  if (pinch) { if (fingers.size < 2) pinch = null; return; }
  if (!grab) return;
  if (grab.kind === 'draw') { const line = stroke; stroke = null; if (line.length > 2 && e.type !== 'pointercancel') finishStroke(line); } else if (grab.moved) commit();
  else if (grab.kind === 'pan' || grab.kind === 'road') { selected = null; panel(); }
  grab = null;
  redraw();
}
function slide(du, dv) { const o = view3d.orbit, k = o.far / stage.clientHeight * .95, c = Math.cos(o.turn), s = Math.sin(o.turn); o.x -= (du * c + dv * s) * k; o.z -= (-du * s + dv * c) * k; }
function zoom3d(k) { view3d.orbit.far = clamp(view3d.orbit.far * k, 25, 9000); }
function zoomMap(k, u, v) { const w = plan.toWorld(u, v); plan.zoom = clamp(plan.zoom * k, .03, 8); const n = plan.toWorld(u, v); plan.x += w.x - n.x; plan.z += w.z - n.z; }
for (const c of [plan.canvas, $('#view')]) { c.addEventListener('pointerdown', down); c.addEventListener('pointermove', move); c.addEventListener('pointerup', up); c.addEventListener('pointercancel', up); c.addEventListener('contextmenu', e => e.preventDefault()); c.addEventListener('pointerleave', () => { if (hover) { hover = null; redraw(); } }); }
stage.addEventListener('wheel', e => { if (mode === 'drive') return; e.preventDefault(); const k = Math.exp(clamp(e.deltaY, -120, 120) * .0016); if (mode === 'map') zoomMap(1 / k, ...here(e)); else zoom3d(k); redraw(); }, { passive: false });
{
  const c = profile.canvas, at = e => { const b = c.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
  let held = null;
  c.addEventListener('pointerdown', e => { if (!course) return; const i = profile.pick(course, ...at(e)); if (i === null) return; c.setPointerCapture(e.pointerId); selected = i; profile.held = profile.range(course); held = { i, v: at(e)[1], y: sketch.points[i].y }; if (mode === 'shape') view3d.setHandles(course, i); panel(); redraw(); });
  c.addEventListener('pointermove', e => { if (!held) return; const [lo, hi] = profile.held; sketch.points[held.i].y = +(held.y - (at(e)[1] - held.v) * (hi - lo) / (c.clientHeight - 46)).toFixed(1); change(); });
  for (const end of ['pointerup', 'pointercancel']) c.addEventListener(end, () => { if (!held) return; held = profile.held = null; commit(); redraw(); });
}

// ------------------------------------------------------------ driving
const controls = new Controls($('#pad')), sound = new Sound(), eye = new Vector3();
let you = null, at = 0, gone = 0, time = 0, over = 0, left = 0, mine = null;
function startDrive() {
  you = new Car(world, car);
  put(course.loop ? course.length - 12 : 8);
  gone = course.loop ? -12 : 8; time = over = left = 0;
  body.classList.remove('finished');
  sound.start();
}
function put(s) { at = course.wrap(s); const p = course.at(at); you.place(new Vector3(p.x, p.y, p.z), p.heading); }
const rescue = () => { put(at - 3); };
function flag() {
  if (mode !== 'drive' || !course) return;
  sketch.marks.push({ at: Math.round(at), text: '' }); sketch.marks.sort((a, b) => a.at - b.at);
  commit(); list(); keep('course-draft', JSON.stringify(sketch)); toast(`Flag at ${at.toFixed(0)} m. You can write a note on it after the drive.`);
}
function tick() {
  if (over) { you.gas = 0; you.brake = .6; you.handbrake = false; autopilot(course, you, at); you.gas = 0; you.brake = .6; } else controls.drive(you);
  you.step();
  const now = course.along(you.at.x, you.at.z, at), step = now.s - at;
  gone += step < -course.length / 2 ? step + course.length : step > course.length / 2 ? step - course.length : step;
  at = now.s;
  if (gone > 9 || you.speed > .5 && !course.loop) time += over ? 0 : 1 / 60; else if (course.loop && gone >= 0) time += 1 / 60;
  if (Math.abs(now.side) > 30 || Math.abs(you.at.y - course.at(at).y) > 8) rescue();
  const finish = course.loop ? course.length : course.length - 30;
  if (!over && gone >= finish) {
    over = 1;
    $('#done h2').textContent = clock(time);
    const d = run.finished ? time - run.time : 0;
    $('#done p').textContent = (d ? `${Math.abs(d).toFixed(1)} s ${d < 0 ? 'faster' : 'slower'} than the computer driver.` : '') + (sketch.marks.length ? ` ${sketch.marks.length} ${sketch.marks.length === 1 ? 'flag' : 'flags'} on this course.` : '');
    body.classList.add('finished');
  }
}
function drawDrive(delta) {
  const t = left * 60, m = view3d.car, h = (you.model.heading - you.model.turn * (1 - t)) * Math.PI / 32768;
  eye.lerpVectors(you.before, you.at, t);
  m.position.copy(eye); m.quaternion.slerpQuaternions(you.turnedBefore, you.turned, t);
  m.wheels.forEach((w, i) => { w.position.y = .31 + you.travel[i] - .125; if (i < 2) w.rotation.y = -you.steer * .5; w.children[0].rotation.x += you.speed / .31 * delta; });
  const cam = view3d.camera, narrow = cam.aspect < 1;
  cam.position.set(eye.x - Math.sin(h) * 6.2, eye.y + 2.4, eye.z + Math.cos(h) * 6.2);
  cam.lookAt(eye.x, eye.y + 1.1, eye.z);
  cam.fov = narrow ? 82 : 65; cam.updateProjectionMatrix();
  view3d.render();
  $('#clock').textContent = clock(time); $('#speed b').textContent = Math.round(you.speed * 3.6);
  $('#where').textContent = `${Math.round(at)} of ${Math.round(course.length)} m`;
  sound.update(you, you, 999);
}
let last = performance.now();
function frame(now) {
  requestAnimationFrame(frame);
  const delta = Math.min((now - last) / 1000, .1);
  last = now;
  if (mode === 'drive' && you && !document.hidden) { left += delta; for (; left >= 1 / 60; left -= 1 / 60) tick(); drawDrive(delta); return; }
  if (!dirty) return;
  dirty = false;
  if (mode === 'map') plan.draw({ course, sketch, selected, run, stroke, hover, look }); else if (mode === 'shape') { view3d.aimOrbit(); view3d.render(); }
  if (mode !== 'drive') profile.draw({ course, sketch, selected, run });
}

// ------------------------------------------------------------ buttons, keys, sliders
for (const b of document.querySelectorAll('[data-view]')) b.onclick = e => { b.blur(); show(b.dataset.view); };
$('#move').onclick = () => pick('move'); $('#draw').onclick = () => pick('draw');
$('#fit').onclick = () => { if (mode === 'shape') view3d.frame(course); else plan.fit(course ? road2() : []); redraw(); };
$('#undo').onclick = () => travel(past, ahead); $('#redo').onclick = () => travel(ahead, past);
for (const k of ['r', 'y', 'w', 'b']) { $('#' + k).oninput = e => { sketch.points[selected][k] = +e.target.value; change(); }; $('#' + k).onchange = commit; }
for (const s of SURFACES) { const b = document.createElement('button'); b.textContent = s; b.onclick = () => { sketch.points[selected].s = s; change(); commit(); }; $('#s').append(b); }
const remove = () => { if (selected === null || sketch.points.length < 3) return; sketch.points.splice(selected, 1); if (sketch.points.length < 3) sketch.loop = false; selected = null; change(); commit(); };
$('#remove').onclick = remove;
$('#add').onclick = () => {
  const P = sketch.points, a = P[selected];
  if (selected === P.length - 1 && !sketch.loop) { const p = P[selected - 1], d = Math.hypot(a.x - p.x, a.z - p.z) || 1; P.push({ ...a, x: +(a.x + (a.x - p.x) / d * 90).toFixed(1), z: +(a.z + (a.z - p.z) / d * 90).toFixed(1), r: 40, b: 0 }); selected++; } else { const b = P[(selected + 1) % P.length]; insert(selected, +((a.x + b.x) / 2).toFixed(1), +((a.z + b.z) / 2).toFixed(1)); }
  change(); commit();
};
$('#loop').onchange = e => { sketch.loop = e.target.checked; change(); commit(); };
$('#title').oninput = e => { sketch.title = e.target.value; keep('course-draft', JSON.stringify(sketch)); }; $('#title').onchange = commit;
$('#flag').onclick = e => { flag(); e.currentTarget.blur(); }; $('#back').onclick = e => { rescue(); e.currentTarget.blur(); };
$('#again').onclick = $('#rerun').onclick = e => { startDrive(); e.currentTarget.blur(); }; $('#edit').onclick = () => show('map');
const mute = () => { sound.mute(!sound.muted); $('#mute').textContent = sound.muted ? 'Sound off' : 'Sound on'; keep('course-muted', sound.muted ? 1 : 0); };
$('#mute').onclick = e => { mute(); e.currentTarget.blur(); }; if (keep('course-muted') === '1') mute();
addEventListener('keydown', e => {
  if (e.target.closest?.('input:not([type=range], [type=checkbox]), textarea, dialog')) return;
  const ctrl = e.ctrlKey || e.metaKey;
  if (ctrl && e.code === 'KeyZ' && !e.shiftKey) travel(past, ahead); else if (ctrl && (e.code === 'KeyY' || e.code === 'KeyZ')) travel(ahead, past);
  else if (ctrl) return;
  else if (mode === 'drive') { if (e.repeat) return; if (e.code === 'KeyF') flag(); else if (e.code === 'KeyR') rescue(); else if (e.code === 'Enter') startDrive(); else if (e.code === 'Escape') show('map'); else if (e.code === 'KeyM') mute(); return; }
  else if (e.code === 'Delete' || e.code === 'Backspace') remove();
  else if (mode === 'shape' && selected !== null && !e.target.closest?.('input') && (e.code === 'ArrowUp' || e.code === 'ArrowDown')) { sketch.points[selected].y = +(sketch.points[selected].y + (e.code === 'ArrowUp' ? 1 : -1) * (e.shiftKey ? 5 : 1)).toFixed(1); change(); commit(); } else return;
  e.preventDefault();
});
const resize = new ResizeObserver(() => { view3d?.resize(); redraw(); });
resize.observe(stage); resize.observe(profile.canvas);
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', redraw);
new MutationObserver(redraw).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
document.fonts.ready.then(redraw);

// ------------------------------------------------------------ saving and opening
/** The course with its road worked out, as the level builder wants it. */
const whole = () => ({ title: sketch.title, loop: sketch.loop, points: sketch.points, marks: sketch.marks, tunnels: sketch.tunnels, road: course?.road });
async function store() {
  if (!course) return toast('Draw a road first.');
  commit();
  if (!db) return toast('Saving is not available here. Use Courses, then Copy this course as text.');
  sketch.id ??= crypto.randomUUID();
  const problems = course.problems().length;
  try {
    await db.doc('courses/' + sketch.id).set({ title: sketch.title, length: course.length, time: run?.finished ? +run.time.toFixed(1) : null, problems, course: JSON.stringify(whole()), saved: new Date().toISOString() });
    calm = saved = JSON.stringify(sketch);
    keep('course-draft', saved);
    toast(problems ? `Saved. ${problems} ${problems === 1 ? 'thing is' : 'things are'} still on the list to fix.` : 'Saved.');
  } catch { toast('The course could not be saved. Try again, or copy it as text.'); }
}
$('#save').onclick = store;
const entry = (name, open, ...more) => { const li = document.createElement('li'), b = document.createElement('button'); b.textContent = name; b.onclick = open; li.append(b, ...more); return li; };
const openCourse = q => {
  if (JSON.stringify(sketch) !== saved && sketch.points.length) { keep('course-before', JSON.stringify(sketch)); }
  const old = calm; load(q, false); past.push(old); panel();          // undo brings the last course back
  $('#courses').close();
};
async function shelf() {
  const ul = $('#saved'), note = t => { const li = document.createElement('li'); li.textContent = t; ul.replaceChildren(li); };
  if (!db) return note('Saved courses are not available here.');
  note('Loading');
  try {
    const all = (await db.collection('courses').get()).docs.map(d => ({ id: d.id, version: d, ...d.data() })).sort((a, b) => String(b.saved).localeCompare(String(a.saved)));
    if (!all.length) return note('Nothing yet. Save puts a course here.');
    ul.replaceChildren(...all.map(d => {
      const x = document.createElement('button');
      x.textContent = 'Delete';
      x.onclick = async () => { if (x.textContent === 'Delete') { x.textContent = 'Really delete?'; return; } try { await db.doc('courses/' + d.id).delete(); if (sketch.id === d.id) sketch.id = null; } catch { toast('It could not be deleted.'); } shelf(); };
      return entry(`${d.title}, ${(d.length / 1000).toFixed(2)} km`, () => { try { openCourse({ ...JSON.parse(d.course), id: d.id }); } catch { toast('That course could not be read.'); } }, x);
    }));
  } catch { note('Saved courses could not be loaded.'); }
}
$('#examples').append(...courses.map(q => entry(q.title, () => openCourse({ ...q, title: q.title }))));
$('#open').onclick = () => { $('#courses').showModal(); shelf(); };
$('#close').onclick = () => $('#courses').close();
$('#blank').onclick = () => openCourse(empty());
$('#copy').onclick = async () => { const text = JSON.stringify(whole()); $('#paste').value = text; try { await navigator.clipboard.writeText(text); toast('Copied.'); } catch { $('#paste').select(); toast('Select the text below and copy it.'); } };
$('#load').onclick = () => { try { const q = JSON.parse($('#paste').value); if (!Array.isArray(q.points)) throw 0; openCourse(q); } catch { toast('That text is not a course.'); } };

let draft = null;
try { draft = JSON.parse(keep('course-draft')); } catch { /* a broken draft is no draft */ }
load(draft?.points?.length ? draft : courses[0]);
requestAnimationFrame(frame);
self.editor = { get sketch() { return sketch; }, get course() { return course; }, get run() { return run; }, get you() { return you; }, get at() { return at; }, get over() { return over; }, show, tick, drawDrive, load, plan, view3d, autopilot };      // for tests/edit.mjs
db = await self.claude?.use?.('db') ?? null;
