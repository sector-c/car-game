// node tests/check.mjs DIST: compares the browser port with the recordings the Godot version is checked against,
// then drives whole races. DIST is the folder build.py wrote.
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const dist = resolve(process.argv[2]), load = f => import(pathToFileURL(`${dist}/${f}`));
const { Handling, Car, overlap, DEFAULTS } = await load('js/car.js');
const { Race, makeTrack } = await load('js/race.js');
const { Vector3, Matrix4, Euler } = await load('lib/three.module.js');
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

const track = makeTrack(data);
for (const [difficulty, commitment] of [['Easy', .7], ['Medium', .8], ['Hard', .85], ['Hard', .6]]) {
  const race = new Race(track, difficulty, { top: 265, commitment, braking: 18, reaction: .2 }), off = new Map();
  race.begin();
  while (race.state !== 'over' && race.time < 200) {
    race.step();
    for (const e of race.entrants) if (Math.abs(e.side) > race.road.width(e.distance) / 2) off.set(e, (off.get(e) ?? 0) + 1 / 60);
  }
  expect(race.entrants.every(e => e.time && !e.rescues && (off.get(e) ?? 0) < 1), `${difficulty}: ` + race.order.map(e => `${e.name} ${e.time?.toFixed(2)}${e.rescues ? ' RESCUED' : ''}`).join(', '));
}

// Full gas and no steering runs along the guardrail without going through it.
{
  const race = new Race(track, 'Easy', car => { car.gas = 1; car.steer = race.time % 6 < 3 ? .5 : -.5; });
  race.begin();
  let wide = 0;
  while (race.time < 40) { race.step(); wide = Math.max(wide, Math.abs(race.you.side)); }
  expect(race.you.rescues === 0 && race.you.distance > 200, `swerving into the walls for 40 s: ${race.you.distance.toFixed(0)} m, at most ${wide.toFixed(1)} m from the middle, put back ${race.you.rescues} times`);
}

// Nor do wilder swerves, which hit the walls nose first, backwards and where a side road opens: [seconds a swerve takes, how hard, pull to one side].
{
  const styles = [[2, .5, -.15], [2, 1, -.15], [4, .25, -.15], [4, .5, .15], [6, .5, .15], [9, 1, .15], [14, .5, 0], [14, 1, -.15]];
  let rescues = 0, push = 0;
  for (const [period, hard, pull] of styles) {
    const race = new Race(track, 'Easy', car => { car.gas = 1; car.steer = Math.max(-1, Math.min(1, (race.time % period < period / 2 ? hard : -hard) + pull)); });
    race.begin();
    race.step();      // the first step sets the car down
    while (race.time < 60) { race.step(); push = Math.max(push, race.you.car.wallPush); }
    rescues += race.you.rescues;
  }
  expect(rescues === 0 && push < 1, `${styles.length} wilder swerves of 60 s: put back ${rescues} times, moved at most ${push.toFixed(2)} m by walls in one step`);
}
process.exit(failed ? 1 : 0);
