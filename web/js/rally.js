// The time rally, ported from godot/addons/time_rally: RallyPlan.cs, RoadDriver.cs, RallyScore.cs and TimeRally.cs.
import { Car, findContacts, radians } from './car.js';
import { Rival, clamp, read, steerFor, toward } from './race.js';

export const TRAP_LENGTH = 80, RAMP = { up: 12, length: 20, height: .85 }, HIGHEST_COMBO = 20;
const LEVELS = ['Easy', 'Medium', 'Hard'], SLOW = 62 / 3.6, TICK = 1 / 60;
const steps = (from, to, step) => { const all = []; for (let s = from; s < to; s += step) all.push(s); return all; };
const sum = (list, of) => list.reduce((n, x) => n + of(x), 0);

/** Where everything is, in meters along the road, and how long the clock gives. */
export function makePlan({ road, line, tuning }, checkpoints, difficulty) {
  const T = (...x) => x[LEVELS.indexOf(difficulty)], begin = road.start, end = road.finish, length = end - begin;
  const pace = line.speeds(tuning, 47, .62, 12, line.roadBend), par = s => read(pace, s), round = v => Math.round(v * 3.6 / 5) * 5;
  const slowest = (a, b) => Math.min(...steps(a, b, 4).map(par));
  const turn = (a, b) => sum(steps(a, b - 4, 4), s => Math.abs(Math.atan2(Math.sin(road.at(s + 4).heading - road.at(s).heading), Math.cos(road.at(s + 4).heading - road.at(s).heading))));
  const taken = [];
  // The best free places for something, none near another of its kind.
  const pick = (count, size, apart, worth) => {
    const chosen = [];
    for (const s of steps(begin + 90, end - size - 40, 4).map(s => [s, worth(s)]).filter(x => x[1] > 0).sort((a, b) => b[1] - a[1]).map(x => x[0])) {
      if (chosen.length === count) break;
      if (chosen.some(c => Math.abs(c - s) < apart) || taken.some(t => s < t[1] && s + size > t[0])) continue;
      chosen.push(s);
      taken.push([s - 15, s + size + 15]);
    }
    return chosen.sort((a, b) => a - b);
  };
  // A car cannot steer in the air, so a jump needs a straight road.
  const jumps = pick(Math.max(1, Math.round(length / 550)), 60, 250, s => slowest(s - 10, s + 10) < 20 ? 0 : .30 - turn(s - 16, s + 56));
  const traps = pick(Math.max(1, Math.round(length / 1000)), TRAP_LENGTH, 400, s => slowest(s, s + TRAP_LENGTH)).map(from => ({ from, kmh: round(slowest(from, from + TRAP_LENGTH) * T(.68, .79, .90)) }));
  const marks = pick(Math.max(1, Math.round(length / 450)), 8, 200, par).map(at => ({ at, kmh: round(par(at) * T(.68, .79, .90)) }));
  const traffic = steps(begin + 125, end - 130, T(95, 82, 70)).filter(s => !jumps.some(j => s > j - 25 && s < j + RAMP.length + 10));
  const fast = steps(begin + 330, end - 250, 620), clock = [];
  let from = 0;
  for (const to of [...checkpoints, end]) {
    clock.push(Math.ceil(sum(steps(Math.max(from, begin), to, 4), s => 4 / par(s)) * T(1.35, 1.14, .96) + (from === 0 ? 4 : 0)));
    from = to;
  }
  return { difficulty, checkpoints, jumps, traps, marks, traffic, fast, clock };
}

/** The corners and triangles of something that lies on the road. left and right go from -1 to 1 across it. */
export function strip(road, from, to, left, right, step, height = () => 0) {
  const at = [], tri = [], uv = [], n = Math.ceil((to - from) / step);
  for (let i = 0; i <= n; i++) {
    const d = Math.min(i * step, to - from), half = road.width(from + d) / 2;
    for (const [k, x] of [left, right].entries()) {
      const p = road.at(from + d, x * half).at;
      at.push(p.x, p.y + height(d) + .04, p.z);
      uv.push(k, d / 4);
    }
    if (i < n) tri.push(...[0, 1, 2, 1, 3, 2].map(k => i * 2 + k));
  }
  return { at, tri, uv, surface: 'Tarmac' };
}

export const ramp = (road, at) => strip(road, at, at + RAMP.length, -.98, .98, 1, d => RAMP.height * (d < RAMP.up ? d / RAMP.up : (RAMP.length - d) / (RAMP.length - RAMP.up)));

/** One player's points. Every bonus is worth more than the one before it, until the combo breaks. */
class Score {
  constructor() { Object.assign(this, { total: 0, combo: 1, best: 1, counts: {} }); }
  add(bonus, points) {
    const got = Math.round(points / 10) * 10 * this.combo;
    this.total += got;
    this.counts[bonus] = (this.counts[bonus] ?? 0) + 1;
    this.raise(this.combo + 1);
    return got;
  }
  raise(combo) { this.combo = clamp(combo, this.combo, HIGHEST_COMBO); this.best = Math.max(this.best, this.combo); }
}

/** What the slow and the fast car share: following the road at a chosen place across it. */
class RoadDriver {
  constructor(rally, self, speeds) { Object.assign(this, { rally, self, speeds, line: rally.line, aim: 0 }); }
  reset() { this.aim = this.self.side; }
  cruise(s) { return read(this.speeds, s); }

  drive(side, limit) {
    const { car, distance: s } = this.self, v = car.speed;
    this.aim = toward(this.aim, side, Math.min(.5 + v * .15, 4.5) / 60);
    const ahead = 5 + v * .38, room = this.line.room(s + ahead), to = this.rally.road.at(s + ahead, clamp(this.aim, -room, room)).at.sub(car.at);
    const h = radians(car.model.heading), x = to.x * Math.cos(h) + to.z * Math.sin(h), z = -to.x * Math.sin(h) + to.z * Math.cos(h);
    car.steer = clamp(steerFor(car, 2 * v * x / (x * x + z * z)), -1, 1);
    car.gas = limit < .5 ? 0 : clamp(.6 + (limit - v) * .5, 0, 1);
    car.brake = limit < .5 ? 1 : clamp((v - limit - .5) * .5, 0, 1);
  }
}
const follow = (other, gap, space) => Math.max(other.car.speed + (gap - space) * 1.2, gap > 7 ? 2 : 0);

/** Keeps to its own side, and moves right over for anyone who comes up behind it. */
class SlowDriver extends RoadDriver {
  step() {
    const { self } = this, s = self.distance, room = this.line.room(s);
    let limit = this.cruise(s + 3), over = false;
    for (const other of this.rally.entrants) {
      if (other === self) continue;
      const gap = other.distance - s;
      if (gap > 1 && gap < 25 && Math.abs(other.side - self.side) < 2) limit = Math.min(limit, follow(other, gap, 8));
      if (!other.slow && gap < 6 && gap > -14 - other.car.speed * 1.2) over = true;
    }
    this.drive(over ? Math.sign(this.home) * room : clamp(this.home, -room, room), over ? limit * .85 : limit);
  }
}

/**
 * Much faster. It only passes a player who leaves it room, unless it has lost its patience. It looks where a player is
 * heading, and drops back from one who moves over on it.
 */
class FastDriver extends RoadDriver {
  reset() { super.reset(); this.impatient = false; this.heldUpBy = null; this.seen = new Map(); }
  /** On a wide road it wants a player to leave it half of the road, or nobody would ever have to move over. */
  space(other) { return other.player ? this.impatient ? 2.5 : Math.max(3.1, this.line.room(other.distance) * 1.2) : 2.2; }
  reach(other) { return 14 + Math.max(this.cruise(other.distance) - other.car.speed, 0) * 2; }

  /** Where a car will be across the road in half a second. */
  watch(other) {
    const was = this.seen.get(other) ?? { side: other.side, rate: 0 }, rate = was.rate + ((other.side - was.side) * 60 - was.rate) * .2;
    this.seen.set(other, { side: other.side, rate });
    const edge = this.line.room(other.distance);
    return clamp(other.side + rate * .5, Math.min(-edge, other.side), Math.max(edge, other.side));
  }

  step() {
    const { self } = this, s = self.distance, v = self.car.speed, room = this.line.room(s), line = read(this.line.offset, s + v * .3);
    const near = [];
    for (const other of this.rally.entrants) {
      const gap = other.distance - s;
      if (other === self || gap < -5 || gap > this.reach(other)) continue;
      const soon = this.watch(other), low = Math.min(other.side, soon), high = Math.max(other.side, soon);
      near.push({ other, gap, away: x => Math.max(low - x, x - high, 0) });      // meters to the strip of road it needs
    }
    let limit = this.cruise(s + v * .1), best = this.aim, least = Infinity;
    for (let i = -8; i <= 8; i++) {
      const x = room * i / 8;
      let cost = Math.abs(x - line) * .5 + Math.abs(x - this.aim) * .35;
      for (const { other, gap, away } of near) {
        cost += Math.max(this.space(other) - away(x), 0) * 30;
        if (Math.abs(gap) < 5 && x > other.side !== self.side > other.side) cost += 200;      // never through a car beside it
        if (other.player && gap < 12 && away(x) < 2.3) cost += 100;                           // rather behind traffic than into a player
      }
      if (cost < least) { least = cost; best = x; }
    }
    this.heldUpBy = null;
    for (const { other, gap, away } of near) {
      const closed = away(best) < this.space(other) - .25, clear = away(self.side) >= 2.2, speed = other.car.speed;      // closed: no way past
      if (gap > 4.5) {
        if (closed || !clear) limit = Math.min(limit, follow(other, gap, closed && other.player ? 9 : 7.5));
        if (closed && other.player) this.heldUpBy = other;
      } else if (other.player && gap > -4.5) { if (!clear && gap > 0) limit = Math.min(limit, speed < 3 ? 3 : Math.max(speed - 6, 0)); }      // beside it, and round it if it stands still
      else if (gap > 1 && !clear) limit = Math.min(limit, follow(other, gap, 7.5));
    }
    this.drive(best, limit);
  }
}

/**
 * A drive against the clock through slow traffic, for one player or two. Each of `drivers` is a function that sets a
 * car's controls, or a pace for the computer. tell(player, event) hears everything that happens.
 */
export class Rally {
  constructor(track, plan, drivers, looks) {
    Object.assign(this, { track, plan, road: track.road, line: track.line, state: 'grid', time: 0, clock: 0, count: 4, entrants: [], players: [], slow: [], fast: [], nextSlow: 0, served: new Set(), tell: () => {} });
    const lane = this.road.width(this.road.start) * .22;
    drivers.forEach((driver, i) => {
      const p = {
        ...looks.players[i], player: true, car: new Car(track.world, track.tuning), score: new Score(), clock: plan.clock[0], checkpoint: 0, trap: -1, behind: null, rescues: 0,
        finished: false, timeUp: false, wrongWay: false, blocking: false, clean: true, ahead: new Set(), passed: new Set(), note: 0,
        farthest: this.road.start, shock: 0, off: 0, backwards: 0, stuck: 0, safe: 0, air: 0, airFrom: 0, ground: 0, drift: 0, driftTime: 0, straight: 0, trapSlowest: 0,
      };
      this.put(p, this.road.start, drivers.length === 1 ? 0 : i ? lane : -lane);
      p.rival = typeof driver === 'function' ? null : new Rival(this, p, driver);
      p.control = p.rival ? () => p.rival.step() : driver;
      p.car.brake = 1;
      this.players.push(p);
      this.entrants.push(p);
    });
    const gentle = { ...track.tuning, HitPush: .2, HitFade: .4, CarLoss: 0 };
    const quick = { ...gentle, TopSpeed: gentle.TopSpeed * 1.15, SpeedUpInertia: gentle.SpeedUpInertia.map(x => x * .6), Surfaces: gentle.Surfaces.map(s => ({ ...s, Turn: s.Turn * 1.35 })) };
    const slowSpeeds = this.line.speeds(gentle, SLOW, .45, 8, this.line.roadBend), fastSpeeds = this.line.speeds(quick, 70, .92, 20, this.line.lineBend);
    for (const look of looks.slow) {
      const e = { ...look, plain: true, slow: true, car: new Car(track.world, gentle), parked: true, distance: 0, side: 0 };
      e.brain = new SlowDriver(this, e, slowSpeeds);
      this.slow.push(e);
    }
    for (const look of looks.fast.slice(0, drivers.length)) {
      const e = { ...look, plain: true, car: new Car(track.world, quick), parked: true, distance: 0, side: 0, target: null };
      e.car.yields = true;      // whoever it touches feels nothing
      e.brain = new FastDriver(this, e, fastSpeeds);
      this.fast.push(e);
    }
    for (const e of [...this.slow, ...this.fast]) e.control = () => e.brain.step();
  }

  /** Every car there is, also those that are off the road for now. */
  get cars() { return [...this.players, ...this.slow, ...this.fast]; }
  get active() { return this.players.filter(p => !this.done(p)); }
  done(p) { return p.finished || p.timeUp; }

  begin() { if (this.state === 'grid') this.state = 'countdown'; }

  put(e, distance, side, speed = 0) {
    const p = this.road.at(distance, side);
    e.car.place(p.at, p.heading);
    e.car.model.speed = speed;
    Object.assign(e, { distance, side });
  }

  park(e) { e.parked = true; this.entrants = this.entrants.filter(x => x !== e); }

  send(e, distance, side, speed) {
    this.put(e, distance, side, speed);
    e.parked = false;
    this.entrants.push(e);
    e.brain.reset();
  }

  /** One tick, 1/60 s. */
  step() {
    if (this.state === 'countdown') {
      this.clock += TICK;
      const left = 3 - Math.floor(this.clock + 1e-9);
      if (left < this.count && left >= 0) {
        this.count = left;
        this.tell(null, { what: 'count', text: left || 'GO!', line: { 3: 'ready', 0: 'go' }[left] });
      }
      if (left <= 0) {
        this.state = 'running';
        for (const p of this.players) p.car.brake = 0;
      }
    }
    const go = this.state === 'running' || this.state === 'over';
    if (go) for (const e of this.entrants) this.locate(e);
    if (this.state === 'running') {
      this.time += TICK;
      this.sendSlow();
      for (const f of this.fast) this.watchFast(f);
      this.sendFast();
      for (const p of this.players) if (!this.done(p)) this.watch(p);
      if (!this.active.length) this.state = 'over';
    }
    findContacts(this.entrants.map(e => e.car));
    for (const e of [...this.entrants]) {
      e.car.step();
      if (go) e.control(e.car);
    }
  }

  locate(e) {
    e.distance = this.road.along(e.car.at, e.distance);
    const p = this.road.at(e.distance);
    e.side = e.car.at.clone().sub(p.at).dot(p.right);
  }

  // ------------------------------------------------------------ cars coming and going
  sendSlow() {
    const all = this.active.map(p => p.distance);
    if (!all.length) return;
    const first = Math.max(...all), last = Math.min(...all), { traffic } = this.plan;
    for (const e of this.slow) if (!e.parked && (e.distance < last - 50 || e.distance > this.road.length - 14)) this.park(e);
    while (this.nextSlow < traffic.length && first > traffic[this.nextSlow] - 160) {
      const at = traffic[this.nextSlow];
      if (first > at - 70) { this.nextSlow++; continue; }      // too late to put a car there unseen
      const i = this.slow.findIndex(e => e.parked);
      if (i < 0) break;
      const [e] = this.slow.splice(i, 1);
      this.slow.push(e);                                       // not the same car twice in a row
      const side = this.line.room(at) * (this.nextSlow % 3 === 2 ? .45 : -.45);
      e.brain.home = side;
      this.send(e, at, side, SLOW * .9);
      for (const p of this.players) { p.ahead.delete(e); p.passed.delete(e); }
      this.nextSlow++;
    }
  }

  sendFast() {
    for (const at of this.plan.fast)
      for (const first of this.active) {
        const key = p => at + ':' + this.players.indexOf(p);
        if (first.distance < at || first.distance > at + 60 || this.served.has(key(first))) continue;
        const f = this.fast.find(f => !f.target);
        if (!f) return;
        // One car for both players when they are close together. It starts behind the one at the back.
        const near = this.active.filter(p => Math.abs(p.distance - first.distance) < 120).sort((a, b) => a.distance - b.distance), back = near[0], from = back.distance - 75;
        if (from < 5 || this.entrants.some(e => Math.abs(e.distance - from) < 9)) continue;
        for (const p of near) this.served.add(key(p));
        this.send(f, from, read(this.line.offset, from), Math.max(back.car.speed, 15));
        Object.assign(f, { target: back, blocked: 0, age: 0, horn: 0, warned: false, spoiled: false });
        this.tell(back, { what: 'fastCar', text: 'Fast car approaching', line: 'fast_car' });
      }
  }

  /** Follows one fast car: who has to give way to it, and whether they do. */
  watchFast(f) {
    const p = f.target;
    if (!p) return;
    f.age += TICK;
    f.horn -= TICK;
    const gap = p.distance - f.distance, passed = gap < -4.5, over = this.done(p);
    if (!over && this.touching(p) === f) f.spoiled = true;
    if (passed || over || f.age > 45) {
      if (passed && !over && !f.spoiled && p.clean) this.award(p, 'giveWay', 500, 'Give way bonus', 'give_way_bonus');
      p.behind = null; p.blocking = false;
      const next = this.active.filter(o => o !== p && o.distance > f.distance + 3 && o.distance < f.distance + 150).sort((a, b) => a.distance - b.distance)[0];
      if (passed && next && f.age < 45) {
        Object.assign(f, { target: next, blocked: 0, age: 0, warned: false, spoiled: false });
        f.brain.impatient = false;
        this.tell(next, { what: 'fastCar', text: 'Fast car approaching', line: 'fast_car' });
        return;
      }
      const leads = this.active.map(o => f.distance - o.distance);
      if (!leads.length || Math.min(...leads) > 130 || Math.max(...leads) < -40 || f.distance > this.road.length - 14) { f.target = null; this.park(f); }
      else Object.assign(f, { spoiled: true, age: 46 });       // still in sight, but nothing left to win
      return;
    }
    p.behind = gap > 0 ? gap : null;
    p.blocking = f.brain.heldUpBy === p && gap < 22;
    if (gap < 38 && !f.warned) { f.warned = true; this.tell(p, { what: 'checkBehind', line: 'check_behind' }); }
    if (!p.blocking || f.brain.impatient) return;
    if (f.horn <= 0) { this.tell(p, { what: 'giveWay', line: f.blocked === 0 ? 'give_way' : undefined }); f.horn = 1.8; }
    f.blocked += TICK;
    if (f.blocked < 3) return;
    f.spoiled = f.brain.impatient = true;
    this.breakCombo(p, 'Blocked the fast car');
  }

  // ------------------------------------------------------------ one player
  watch(p) {
    const s = p.distance, before = p.farthest, kmh = p.car.speed * 3.6, { marks, traps, checkpoints, clock } = this.plan;
    p.clock -= TICK;
    p.clean = true;
    if (this.trouble(p)) return;
    if (s > before) {                          // distance only counts once, and only on the road
      if (p.off === 0) p.score.total += (s - before) * p.score.combo;
      p.farthest = s;
    }
    this.overtakes(p);
    this.jump(p);
    this.drift(p);
    for (const m of marks) {
      if (before >= m.at || s < m.at) continue;
      if (kmh < m.kmh) this.tell(p, { what: 'missed', text: `${Math.round(kmh)} of ${m.kmh} km/h` });
      else {
        const wow = kmh >= m.kmh * 1.15;
        this.award(p, 'speed', 200 + (kmh - m.kmh) * 5, `${wow ? 'Amazing speed' : 'Speed bonus'} ${Math.round(kmh)}`, wow ? 'amazing_speed' : 'speed_bonus');
      }
    }
    traps.forEach((t, i) => {
      if (before < t.from && s >= t.from) { p.trap = i; p.trapSlowest = 999; }
      if (p.trap !== i) return;
      p.trapSlowest = Math.min(p.trapSlowest, kmh);
      if (p.trapSlowest < t.kmh) { p.trap = -1; this.tell(p, { what: 'missed', text: `Too slow, ${Math.round(kmh)} of ${t.kmh}` }); }
      else if (s >= t.from + TRAP_LENGTH) { p.trap = -1; this.award(p, 'speedTrap', 300 + (p.trapSlowest - t.kmh) * 5, `Speed trap ${Math.round(p.trapSlowest)}`, 'speed_trap'); }
    });
    const note = this.road.notes[p.note];
    if (note && s + Math.max(p.car.speed * 3.5, 25) >= note.at) { p.note++; this.tell(p, { what: 'call', text: (note.into ? 'into ' : '') + note.call }); }

    if (s >= this.road.finish) {
      p.finished = true;
      p.score.total += Math.floor(Math.max(p.clock, 0) * 10) * 20;
      this.tell(p, { what: 'finished', text: 'Finish', line: 'finish' });
      this.stop(p);
    } else if (s >= (checkpoints[p.checkpoint] ?? Infinity)) {
      const more = clock[++p.checkpoint];
      p.clock = Math.max(p.clock, 0) + more;
      this.tell(p, { what: 'checkpoint', text: `Time extended +${more}`, line: 'time_extended' });
    } else if (p.clock <= 0) {
      p.clock = 0;
      p.timeUp = true;
      this.tell(p, { what: 'timeUp', text: 'Time up', line: 'game_over' });
      this.stop(p);
    }
  }

  /** Everything that breaks the combo. True when the player was put back on the road. */
  trouble(p) {
    const { car } = p, half = this.road.width(p.distance) / 2, place = this.road.at(p.distance);
    p.safe -= TICK;
    p.off = Math.abs(p.side) > half + .15 ? p.off + TICK : 0;
    if (p.off > .12) this.breakCombo(p, 'Off the road');
    if (car.wallPush > .03) this.breakCombo(p, 'Hit the wall');
    const shock = p.shock;                     // a hit that takes more than 29 km/h in a moment is a crash
    p.shock = Math.max(shock - 12 * TICK, 0) + car.wallPush * car.tuning.WallLoss;
    if (shock < 8 && p.shock >= 8) this.tell(p, { what: 'crash', text: 'Are you okay?', line: 'are_you_okay' });
    const other = this.touching(p);
    if (other) {
      p.passed.add(other);
      if (other.player) this.bump(p, other); else if (other.slow) this.breakCombo(p, 'Touched a car');      // the fast car's touch only costs its bonus
    }
    const was = p.backwards;
    p.backwards = car.speed > 1 && Math.cos(radians(car.model.heading) - place.heading) < -.2 ? was + TICK : 0;
    p.wrongWay = p.backwards > .5;
    if (p.wrongWay && (was <= .5 || Math.floor(was / 3) < Math.floor(p.backwards / 3))) this.tell(p, { what: 'wrongWay', line: 'wrong_way' });
    // The cars have no reverse gear, so someone who drives against a wall needs help.
    p.stuck = car.speed < 1 && car.gas > .5 && this.time > 3 ? p.stuck + TICK : 0;
    if (Math.abs(place.at.y - car.at.y) <= 5 && Math.abs(p.side) <= half + 8 && p.stuck < 2) return false;
    this.rescue(p);
    return true;
  }

  touching(p) { return p.car.contactWith && this.entrants.find(e => e.car === p.car.contactWith); }

  /** Two players touch. The one who came from behind, or else the faster one, takes the other's combo. */
  bump(a, b) {
    if (a.safe > 0 || b.safe > 0 || this.done(b)) return;
    a.safe = b.safe = 3;
    const gap = a.distance - b.distance, [thief, victim] = (Math.abs(gap) > 1.5 ? gap < 0 : a.car.speed > b.car.speed) ? [a, b] : [b, a];
    if (victim.score.combo === 1) return;
    thief.score.raise(victim.score.combo);
    victim.score.combo = 1;
    this.tell(thief, { what: 'stolen', text: `Combo stolen x${thief.score.combo}` });
    this.tell(victim, { what: 'comboLost', text: `${thief.name} stole your combo` });
  }

  overtakes(p) {
    for (const e of this.entrants) {
      if (!e.slow || p.passed.has(e)) continue;
      const gap = e.distance - p.distance;
      if (gap > 3) p.ahead.add(e);
      else if (gap < -3 && p.ahead.has(e)) {
        p.passed.add(e);
        if (p.off === 0) this.award(p, 'overtake', 100, 'Overtake', 'overtake');
      }
    }
  }

  jump(p) {
    if (!p.clean) p.air = -1;                  // no points for this one
    if (p.car.airborne) {
      if (p.air === 0) p.airFrom = p.distance;
      if (p.air >= 0) p.air += TICK;
      p.ground = 0;
      return;
    }
    if ((p.ground += TICK) < .07) return;      // a bounce does not end a jump
    const { air } = p, far = p.distance - p.airFrom;
    p.air = 0;
    if (air < .2 || far < 12 || p.off > 0) return;
    const [name, line] = air > .5 ? ['Nice jump', 'nice_jump'] : air > .38 ? ['Jump', 'jump'] : ['Good jump', 'good_jump'];
    this.award(p, 'jump', 100 + (air - .2) * 800, `${name} ${Math.round(far)} m`, line);
  }

  /** Longer and deeper slides score more. The slide counts once the car is straight again. */
  drift(p) {
    const angle = Math.abs(radians(p.car.model.visibleSlide)) * 180 / Math.PI;
    if (!p.clean || p.off > 0) p.drift = p.driftTime = 0;
    else if (angle > 12 && p.car.speed > 10) {
      p.drift += angle * TICK;
      p.driftTime += TICK;
      p.straight = 0;
      return;
    }
    if ((p.straight += TICK) < .3) return;
    if (p.driftTime > .7) this.award(p, 'drift', 50 + p.drift * 6, `Nice drift ${p.driftTime.toFixed(1)} s`, 'nice_drift');
    p.drift = p.driftTime = 0;
  }

  award(p, bonus, points, text, line) { this.tell(p, { what: 'bonus', text, line, points: p.score.add(bonus, points) }); }

  breakCombo(p, why) {
    p.clean = false;
    if (p.score.combo === 1) return;
    p.score.combo = 1;
    this.tell(p, { what: 'comboLost', text: why });
  }

  /** Puts a player back on the road, a little before where they were. It costs the combo. */
  rescue(p) {
    if (!p || this.state !== 'running' || this.done(p)) return;
    this.breakCombo(p, 'Back on the road');
    for (let s = Math.max(p.distance - 4, 4); ; s = Math.max(s - 7, 4)) {
      const free = !this.plan.jumps.some(j => s > j - 4 && s < j + RAMP.length + 3) && !this.entrants.some(e => e !== p && Math.abs(e.distance - s) < 7 && Math.abs(e.side) < 2.2);
      if (!free && s > 4) continue;
      this.put(p, s, 0);
      break;
    }
    p.rescues++;
    p.stuck = p.off = p.backwards = p.air = p.drift = p.driftTime = 0;
    p.rival?.reset();
  }

  /** The computer brakes for a player who is done. */
  stop(p) {
    Object.assign(p, { trap: -1, behind: null, blocking: false, wrongWay: false });
    p.car.handbrake = false;
    p.rival = new Rival(this, p, { top: 200, commitment: .9, braking: 12, reaction: 0 });
    p.rival.park = { distance: Math.min(p.distance + Math.max(p.car.speed ** 2 / 20, 2), this.road.length - 8), right: this.players.length === 1 ? 0 : p === this.players[0] ? -2 : 2 };
    p.control = () => p.rival.step();
  }
}
