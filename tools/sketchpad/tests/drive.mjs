// node tests/drive.mjs DIST: the computer drives every course the editor can open. DIST is the folder build.py wrote.
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
const dist = resolve(process.argv[2]), { drive } = await import(`file://${dist}/js/course.js`), { build, ground } = await import(`file://${dist}/js/network.js`), { Car, World, DEFAULTS } = await import(`file://${dist}/js/car.js`), { Vector3 } = await import(`file://${dist}/lib/three.module.js`);
const { tuning, courses } = JSON.parse(readFileSync(`${dist}/data/start.json`));
let bad = 0;
for (const q of courses) {
  const t0 = performance.now(), c = build(q), t1 = performance.now(), problems = c.problems(), t2 = performance.now(), car = new Car(new World(ground(c)), { ...DEFAULTS, ...tuning }), place = car.place.bind(car);
  car.place = (p, h) => place(new Vector3(p.x, p.y, p.z), h);
  for (const w of c.routes.slice(1)) {
    const you = new Car(new World(ground(c, w)), { ...DEFAULTS, ...tuning }), put = you.place.bind(you);
    you.place = (p, h) => put(new Vector3(p.x, p.y, p.z), h);
    const r = drive(w, you), ok = r.finished && r.off < .5;
    bad += !ok;
    console.log(ok ? 'ok  ' : 'FAIL', `${q.title}, ${w.name}: ${w.length} m in ${r.time.toFixed(1)} s, ${r.off.toFixed(1)} s off the road`, ok ? '' : `stopped at ${r.stopped}`);
  }
  const r = drive(c, car), ok = r.finished && r.off < .5;
  bad += !ok;
  console.log(ok ? 'ok  ' : 'FAIL', `${q.title}: ${c.length} m in ${r.time.toFixed(1)} s, top ${r.top.toFixed(0)} km/h, ${r.off.toFixed(1)} s off the road, ${r.air.toFixed(1)} s in the air, ${c.corners.length} corners`, `[${(t1 - t0).toFixed(0)}, ${(t2 - t1).toFixed(0)}, ${(performance.now() - t2).toFixed(0)} ms]`, problems.map(p => `\n       ${p.at.toFixed(0)} m: ${p.text}`).join(''));
}
process.exit(bad ? 1 : 0);
