// node tests/rally.mjs DIST: whole drives of the time rally without a picture. DIST is the folder build.py --rally wrote.
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const dist = resolve(process.argv[2]), load = f => import(pathToFileURL(`${dist}/${f}`)), trace = process.argv.includes('trace');
const { Rally, makePlan, ramp } = await load('js/rally.js'), { makeTrack } = await load('js/race.js');
const data = JSON.parse(readFileSync(`${dist}/data/level.json`, 'utf8')), track = makeTrack(data);
let failed = 0;
const expect = (ok, what) => { console.log(ok ? 'ok  ' : 'FAIL', what); if (!ok) failed++; };
const plan = makePlan(track, data.checkpoints, 'Medium');
console.log(JSON.stringify(plan));
for (const at of plan.jumps) track.world.addGround(ramp(track.road, at));
const looks = { players: [{ name: 'Player 1' }, { name: 'Player 2' }], slow: Array.from({ length: 10 }, () => ({ name: 'Traffic' })), fast: [{ name: 'Fast car' }, { name: 'Fast car' }] };
const ai = commitment => ({ top: 265, commitment, braking: 18, reaction: .2 });

function drive(difficulty, drivers, each = () => {}) {
  const rally = new Rally(track, makePlan(track, data.checkpoints, difficulty), drivers, looks), seen = {};
  rally.tell = (p, e) => {
    seen[e.what] = (seen[e.what] ?? 0) + 1;
    if (trace && e.what !== 'call') console.log(`  ${rally.time.toFixed(1)} s ${p?.name ?? ''} ${p?.distance.toFixed(0) ?? ''} m ${e.what} ${e.text ?? ''} ${e.points ?? ''}`);
  };
  rally.begin();
  while (rally.state !== 'over' && rally.time < 200) { each(rally); rally.step(); }
  return { rally, seen, text: `${difficulty}, ${rally.time.toFixed(1)} s: ` + rally.players.map(p => `${p.finished ? `${p.clock.toFixed(1)} s left` : `time up at ${p.distance.toFixed(0)} m`}, ${Math.floor(p.score.total)} points, x${p.score.best}, ${JSON.stringify(p.score.counts)}`).join(' | ') };
}
// Moves over for a fast car unless it is behind traffic itself, or stays in the middle.
const stuck = (r, p) => r.slow.some(e => !e.parked && e.distance > p.distance && e.distance < p.distance + 20 && Math.abs(e.side - p.side) < 2);
const polite = r => { for (const p of r.players) if (p.rival && !r.done(p)) p.rival.hold = p.behind !== null && p.behind < 30 && !stuck(r, p) ? 3 * (Math.sign(p.side) || 1) : null; };
const rude = r => { for (const p of r.players) if (p.rival && !r.done(p)) p.rival.hold = p.behind !== null && p.behind < 30 ? 0 : null; };

for (const [d, c] of [['Easy', .6], ['Medium', .8], ['Hard', .95]]) {
  const { rally, seen, text } = drive(d, [ai(c)], polite), [p] = rally.players;
  expect(p.finished && !p.rescues && p.score.counts.overtake > 5 && p.score.counts.jump && seen.checkpoint === 2, text);
}
{
  const { rally, text } = drive('Medium', [ai(.8), ai(.72)], polite);
  expect(rally.players.every(p => p.finished && !p.rescues) && rally.players.some(p => p.score.counts.giveWay), 'two players, ' + text);
}
{
  const lost = [];
  const { text } = drive('Medium', [ai(.8)], r => { rude(r); if (!r.hooked) { const was = r.tell; r.hooked = true; r.tell = (p, e) => { if (e.what === 'comboLost') lost.push(e.text); was(p, e); }; } });
  expect(lost.includes('Blocked the fast car') || lost.includes('Touched a car'), `in the way of fast cars (${lost.join(', ')}), ${text}`);
}
// Whatever a player does in front of a fast car, its touch never pushes or slows them, and never costs the combo.
const close = (p, d) => p.behind !== null && p.behind < d, beside = (r, p) => r.fast.find(f => !f.parked && Math.abs(f.distance - p.distance) < 5.5);
const styles = {
  'stays in the middle': (r, p) => close(p, 40) ? 0 : null,
  'keeps its line': (r, p) => close(p, 40) ? p.rival.hold ?? p.side : null,
  'weaves': (r, p) => close(p, 40) ? 2.4 * Math.sign(Math.sin(r.time * 2.5)) : null,
  'brakes hard': (r, p) => { p.slam = close(p, 12) && (p.slam ?? -301) < -300 ? 40 : (p.slam ?? -301) - 1; return close(p, 30) ? p.side : null; },
  'moves to its side late': (r, p) => close(p, 9) && r.fast[0].target === p ? 3 * Math.sign(r.fast[0].side - p.side) : close(p, 30) ? 2 * (Math.sign(p.side) || 1) : null,
  'turns into it': (r, p) => beside(r, p)?.side ?? (close(p, 30) ? 3 * (Math.sign(p.side) || 1) : null),
};
for (const [name, side] of Object.entries(styles)) {
  let touches = 0, unfair = 0;
  for (const [d, ...drivers] of [['Easy', ai(.45)], ['Easy', ai(.55)], ['Easy', ai(.75)], ['Medium', ai(.45)], ['Easy', ai(.65), ai(.61)], ['Medium', ai(.45), ai(.41)]]) {
    const was = new Map();
    drive(d, drivers, r => {
      for (const p of r.players) {
        // What the tick before did, while only the fast car touched this player.
        const { car } = p, before = was.get(p);
        if (before && r.fast.some(f => f.car === car.contactWith)) {
          touches++;
          if (car.pushed || Math.hypot(car.shoveX, car.shoveZ) > before.shove + 1e-9 || (p.score.combo === 1 && before.combo > 1 && car.wallPush < .03 && p.off < .12 && !p.blocking && !p.rescues)) unfair++;
        }
        was.set(p, { shove: Math.hypot(car.shoveX, car.shoveZ), combo: p.score.combo });
        if (r.done(p)) continue;
        p.rival.hold = side(r, p);
        if (!p.braker) { const control = p.control; p.braker = true; p.control = c => { control(c); if (p.slam > 0 && !r.done(p)) { c.gas = 0; c.brake = 1; } }; }
      }
    });
  }
  expect(!unfair, `a player who ${name}: ${touches} ticks touched by a fast car, ${unfair} of them unfair`);
}
{
  const { rally, text } = drive('Hard', [ai(.3)]);
  expect(rally.players[0].timeUp, 'too slow, ' + text);
}
{
  const { seen, rally } = drive('Easy', [car => { car.gas = 1; car.steer = 0; }], r => { if (r.time > 5 && !r.turned) { r.turned = true; const p = r.road.at(200); r.players[0].car.place(p.at, p.heading + Math.PI); } });
  expect(seen.wrongWay && rally.players[0].timeUp, `driving backwards: ${JSON.stringify(seen)}`);
}
process.exit(failed ? 1 : 0);
