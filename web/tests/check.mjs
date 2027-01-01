// node tests/check.mjs DIST: compares the browser port with the recordings the Godot version is checked against,
// then drives whole races. DIST is the folder build.py wrote.
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const dist = resolve(process.argv[2]), load = f => import(pathToFileURL(`${dist}/${f}`));
const { Handling, Car, overlap, DEFAULTS } = await load('js/car.js');
const { Race, RIVALS, makeTrack } = await load('js/race.js');
const { CarCamera } = await load('js/camera.js');
const { Vector3, Matrix4, Euler, Quaternion, PerspectiveCamera } = await load('lib/three.module.js');
const data = JSON.parse(readFileSync(`${dist}/data/level.json`, 'utf8')), tests = new URL('../../godot/tests/', import.meta.url);
const rows = f => readFileSync(new URL(f, tests), 'utf8').trim().split('\n').slice(1).map(l => l.split(','));
let failed = 0;
const expect = (ok, what) => { console.log(ok ? 'ok  ' : 'FAIL', what); if (!ok) failed++; };

let model, worst = 0, ticks = 0;
for (const c of rows('drives.txt').filter(c => c[0] === 'awd')) {
  const n = c.map(Number);
  if (n[1] === 0) model = new Handling({ ...DEFAULTS, ...data.tuning });
  model.step({ steer: n[2], gas: n[3], brake: n[4], handbrake: !!n[5], manualGear: n[6], surface: n.slice(7, 11), airborne: !!n[11], wallPush: n[12], carPush: n[13] });
  worst = Math.max(worst, Math.abs(model.speed - n[14]), Math.abs(model.slide - n[18]) / 1000, Math.abs(model.power - n[21]));
  ticks++;
}
expect(ticks > 1000 && worst < .001, `${ticks} ticks of handling match, largest gap ${worst.toPrecision(2)}`);

let wrong = 0, far = 0, pairs = rows('contacts.txt');
for (const c of pairs) {
  const v = c.map(Number), V = i => new Vector3(v[i], v[i + 1], v[i + 2]);
  const box = i => new Matrix4().makeRotationFromEuler(new Euler(-v[i + 4], -v[i + 3], -v[i + 5], 'YXZ')).setPosition(V(i));
  const push = overlap(box(0), V(6), box(9), V(15));
  if (!!push !== v.length > 18) wrong++;
  else if (push) far = Math.max(far, push.distanceTo(V(18)));
}
expect(!wrong && far < .001, `${pairs.length} overlaps match, largest gap ${far.toPrecision(2)} m`);

// The camera: where it rests, and how far it trails a car that turns evenly.
{
  const car = { at: new Vector3(), before: new Vector3(), turned: new Quaternion(), turnedBefore: new Quaternion(), pitch: 0, model: { heading: 0, visibleSlide: 0 } };
  const view = new CarCamera(car), eye = new PerspectiveCamera();
  view.place(eye, 1);
  const rest = eye.position.clone();
  for (let i = 0; i < 300; i++) { car.model.heading += 100; car.model.visibleSlide += 20; view.step(); }
  const trails = (car.model.heading + car.model.visibleSlide - view.yaw * 32768 / Math.PI) / 120;
  expect(Math.abs(rest.z - 4.94) < .03 && Math.abs(rest.y - 2.16) < .03 && Math.abs(trails - 15) < .01, `the camera sits ${rest.z.toFixed(2)} m behind and ${rest.y.toFixed(2)} m up, and trails a turning car by ${trails.toFixed(1)} ticks`);
}

const track = makeTrack(data);
for (const [difficulty, commitment, style] of [['Easy', .7], ['Medium', .8], ['Hard', .85], ['Hard', .6], ['Easy', .7, 'arcade'], ['Medium', .8, 'arcade'], ['Hard', .8, 'arcade']]) {
  const race = new Race(track, difficulty, { top: 265, commitment, braking: 18, reaction: .2 }, { style }), off = new Map();
  race.begin();
  while (race.state !== 'over' && race.time < 200) {
    race.step();
    for (const e of race.entrants) if (Math.abs(e.side) > race.road.width(e.distance) / 2) off.set(e, (off.get(e) ?? 0) + 1 / 60);
  }
  expect(race.entrants.every(e => e.time && !e.rescues && (off.get(e) ?? 0) < 1), `${difficulty}${style ? ' arcade' : ''}: ` + race.order.map(e => `${e.name} ${e.time?.toFixed(2)}${e.rescues ? ' RESCUED' : ''}`).join(', '));
}

// A quicker racing driver starts right behind a slower one and has to get past without touching it.
{
  let passed = 0, duels = 0, touching = 0;
  for (const lead of [.5, .57, .64, .7, .76])
    for (const quicker of [1.06, 1.1, 1.15, 1.22]) {
      const pace = k => ({ top: (100 + 100 * lead) * (1 + (k - 1) * .6), commitment: lead * k, braking: (4 + 17 * lead) * k });
      const race = new Race(track, 'Hard', { ...pace(quicker), reaction: .3 }, { rivals: [{ ...RIVALS[0], pace: { ...pace(1), reaction: 0 } }] });
      race.begin();
      while (race.state !== 'over' && race.time < 200) { race.step(); if (race.entrants[0].car.contact && race.entrants.every(e => e.time === null)) touching += 1 / 60; }
      duels++;
      if (race.you.position === 1) passed++;
    }
  expect(passed >= duels * .9 && touching < 1, `overtaking: ${passed} of ${duels} passes completed, ${touching.toFixed(1)} s touching in all`);
}

// Full gas and no steering runs along the guardrail without going through it.
{
  const race = new Race(track, 'Easy', car => { car.gas = 1; car.steer = race.time % 6 < 3 ? -.5 : .5; });
  race.begin();
  let wide = 0;
  while (race.time < 40) { race.step(); wide = Math.max(wide, Math.abs(race.you.side)); }
  expect(race.you.rescues === 0 && race.you.distance > 200, `swerving into the walls for 40 s: ${race.you.distance.toFixed(0)} m, at most ${wide.toFixed(1)} m from the middle, put back ${race.you.rescues} times`);
}
process.exit(failed ? 1 : 0);
