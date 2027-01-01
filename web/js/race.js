// The road, the rivals and the race, ported from godot/addons/level_kit/Level.cs and godot/addons/racing.
import { Vector3 } from '../lib/three.module.js';
import { Car, World, DEFAULTS, SURFACES, findContacts, fromRadians, radians } from './car.js';

export const clamp = (x, a, b) => Math.min(Math.max(x, a), b), mix = (a, b, t) => a + (b - a) * t;
export const toward = (x, to, step) => Math.abs(to - x) <= step ? to : x + Math.sign(to - x) * step;

export class Road {
  constructor(data) {
    this.step = data.route_step;
    this.length = data.length;
    this.finish = data.finish;
    this.start = data.start;
    this.notes = data.pace_notes;
    this.surfaces = data.surfaces;
    const r = data.route;
    this.points = Array.from({ length: r.length / 5 }, (_, i) => ({ at: new Vector3(r[i * 5], r[i * 5 + 1], r[i * 5 + 2]), heading: r[i * 5 + 3], width: r[i * 5 + 4] }));
  }

  /** A place on the road: meters from the start, meters right of the middle. */
  at(distance, right = 0) {
    const t = clamp(distance / this.step, 0, this.points.length - 1.001), i = Math.floor(t), a = this.points[i], b = this.points[i + 1];
    const heading = mix(a.heading, b.heading, t - i), x = new Vector3(Math.cos(heading), 0, Math.sin(heading));
    return { at: a.at.clone().lerp(b.at, t - i).addScaledVector(x, right), heading, right: x };
  }

  width(distance) { return this.points[clamp(Math.floor(distance / this.step), 0, this.points.length - 1)].width; }

  surface(distance) { return SURFACES.indexOf(this.surfaces.findLast(s => s[0] <= distance)?.[1] ?? 'Tarmac'); }

  /** Meters from the start to the nearest point of the road, looking close to where the car last was. */
  along(place, from) {
    const near = Math.floor(from / this.step), last = Math.min(this.points.length - 2, near + 12);
    let best = Infinity, found = 0;
    for (let i = Math.max(0, near - 8); i <= last; i++) {
      const a = this.points[i].at, leg = this.points[i + 1].at.clone().sub(a), t = clamp(place.clone().sub(a).dot(leg) / leg.lengthSq(), 0, 1);
      const far = leg.multiplyScalar(t).add(a).distanceToSquared(place);
      if (far < best) { best = far; found = (i + t) * this.step; }
    }
    return found;
  }
}

/** The fastest way down the road, and how fast a car can take every meter of it. */
export class RacingLine {
  constructor(road) {
    this.road = road;
    const n = Math.floor(road.length / 4) + 1, mid = [], right = [], room = [];
    this.surface = [];
    for (let i = 0; i < n; i++) {
      const p = road.at(i * 4);
      mid.push([p.at.x, p.at.z]); right.push([p.right.x, p.right.z]); room.push(this.room(i * 4)); this.surface.push(road.surface(i * 4));
    }
    const o = this.offset = new Float64Array(n), line = mid.map(p => [...p]);
    for (let pass = 0; pass < 1500; pass++)
      for (let i = 2; i < n - 2; i++) {
        const x = ((line[i - 1][0] + line[i + 1][0]) * 4 - line[i - 2][0] - line[i + 2][0]) / 6, z = ((line[i - 1][1] + line[i + 1][1]) * 4 - line[i - 2][1] - line[i + 2][1]) / 6;
        o[i] = clamp((x - mid[i][0]) * right[i][0] + (z - mid[i][1]) * right[i][1], -room[i], room[i]);
        line[i][0] = mid[i][0] + right[i][0] * o[i];
        line[i][1] = mid[i][1] + right[i][1] * o[i];
      }
    const bends = p => p.map((_, i) => {
      if (i < 2 || i >= n - 2) return 0;
      const ax = p[i][0] - p[i - 2][0], az = p[i][1] - p[i - 2][1], bx = p[i + 2][0] - p[i][0], bz = p[i + 2][1] - p[i][1];
      return Math.abs(Math.atan2(ax * bz - az * bx, ax * bx + az * bz)) / ((Math.hypot(ax, az) + Math.hypot(bx, bz)) / 2);
    });
    this.lineBend = bends(line);
    this.roadBend = bends(mid);
  }

  room(distance) { return this.road.width(distance) / 2 - 1.25; }

  speeds(car, top, commitment, braking, bend) {
    const fastest = car.TopSpeed * .278, speed = bend.map((b, i) => {
      const turn = commitment * radians(car.Surfaces[this.surface[i]].Turn) * 60;
      return Math.min(top, turn * (car.TurnBase + car.TurnLowSpeed) / (b + turn * car.TurnLowSpeed / fastest));
    });
    for (let i = speed.length - 2; i >= 0; i--) speed[i] = Math.min(speed[i], Math.sqrt(speed[i + 1] ** 2 + 8 * braking));
    return speed;
  }
}

export const read = (values, distance) => {
  const t = clamp(distance / 4, 0, values.length - 1.001), i = Math.floor(t);
  return mix(values[i], values[i + 1], t - i);
};

/** Paces are for Hard. Nobody speeds up or waits because of where you are. */
export const DIFFICULTIES = {
  Easy: p => ({ top: p.top * .82, commitment: p.commitment * .66, braking: p.braking * .7, reaction: p.reaction + .35 }),
  Medium: p => ({ top: p.top * .91, commitment: p.commitment * .81, braking: p.braking * .85, reaction: p.reaction + .15 }),
  Hard: p => p,
};

export const RIVALS = [
  { name: 'Otis', car: 'bubbi', driver: 'otis_driver', color: '#ff6fa8', pace: { top: 158, commitment: .68, braking: 14, reaction: .25 } },
  { name: 'Ren', car: 'hibari', driver: 'ren_driver', color: '#f7bd3b', pace: { top: 180, commitment: .70, braking: 17, reaction: .1 } },
  { name: 'Mika', car: 'falcata', driver: 'mika_driver', color: '#c3a1ff', pace: { top: 170, commitment: .76, braking: 18, reaction: .15 } },
];

const SIDE_BY_SIDE = 2.3, BESIDE = 5, ATTACK = 1.25;

/** Steers and brakes one car along the racing line, goes around other cars and passes them. */
export class Rival {
  constructor(race, self, pace) {
    Object.assign(this, { race, self, pace, line: race.line, wait: pace.reaction, attack: 0, park: null, hold: null });
    const c = self.car.tuning, top = pace.top / 3.6, { lineBend, roadBend } = this.line;
    this.fast = this.line.speeds(c, top, pace.commitment, pace.braking, lineBend);
    this.road = this.line.speeds(c, top, pace.commitment, pace.braking, roadBend);
    this.push = this.line.speeds(c, top * 1.08, Math.min(pace.commitment * ATTACK, 1), pace.braking * ATTACK, roadBend);
    this.reset();
  }

  reset() { this.aside = this.self.side - read(this.line.offset, this.self.distance); }

  step() {
    const { car, distance: s } = this.self, v = car.speed;
    this.wait -= 1 / 60;
    if (this.wait > 0) return;
    const wanted = this.park ? this.park.right - read(this.line.offset, s)
      : this.hold !== null ? clamp(this.hold, -this.line.room(s), this.line.room(s)) - read(this.line.offset, s) : this.choose(s);
    this.aside = toward(this.aside, wanted, Math.min(.5 + v * .15, 4.5) / 60);

    // Steer at a point ahead, by asking for just the turn that leads there.
    const ahead = 5 + v * .38, far = this.line.room(s + ahead);
    const to = this.line.road.at(s + ahead, clamp(read(this.line.offset, s + ahead) + this.aside, -far, far)).at.sub(car.at);
    const h = radians(car.model.heading), x = to.x * Math.cos(h) + to.z * Math.sin(h), z = -to.x * Math.sin(h) + to.z * Math.cos(h);
    car.steer = clamp(steerFor(car, 2 * v * x / (x * x + z * z)), -1, 1);

    let limit = Math.min(this.cruise(s + v * .1), this.behind(s, v));
    this.attack = this.heldUp ? 3 : this.attack - 1 / 60;
    if (this.park) limit = Math.min(limit, Math.sqrt(18 * Math.max(this.park.distance - s, 0)));
    car.gas = limit < .5 ? 0 : clamp(.6 + (limit - v) * .5, 0, 1);
    car.brake = limit < .5 ? 1 : clamp((v - limit - .5) * .5, 0, 1);
  }

  /** The speed it would drive at a place with nobody in the way. */
  cruise(distance) {
    const line = read(this.fast, distance);
    const road = this.attack > 0 ? Math.max(read(this.push, distance), line) : Math.min(read(this.road, distance), line);
    return mix(line, road, clamp(Math.abs(this.aside) / 2, 0, 1));
  }

  /** Picks how far to drive from the racing line: near it, and clear of every car beside or ahead. */
  choose(s) {
    const room = this.line.room(s), line = read(this.line.offset, s);
    let best = this.aside, least = Infinity;
    for (let x = -room; x <= room + .01; x += room / 8) {
      let cost = Math.abs(x - line) * .5 + Math.abs(x - line - this.aside) * .35;
      for (const other of this.race.entrants) {
        if (other === this.self) continue;
        const gap = other.distance - s, reach = 12 + Math.max(this.cruise(other.distance) - other.car.speed, 0) * 2;
        if (gap < -BESIDE || gap > reach) continue;
        cost += Math.max(SIDE_BY_SIDE - Math.abs(x - other.side), 0) * 6 * (gap < BESIDE ? 1 : 1 - .7 * (gap - BESIDE) / (reach - BESIDE));
        if (Math.abs(gap) < BESIDE && x > other.side !== this.self.side > other.side) cost += 20;      // never through a car beside it
      }
      if (cost < least) { least = cost; best = x - line; }
    }
    return best;
  }

  /** The speed that keeps it from running into a car it has not steered clear of. */
  behind(s, v) {
    let limit = Infinity;
    this.heldUp = false;
    for (const other of this.race.entrants) {
      const gap = other.distance - s;
      if (other === this.self || gap <= 1 || gap > 40 || Math.abs(other.side - this.self.side) > SIDE_BY_SIDE - .3) continue;
      const mine = Math.max(other.car.speed + (gap - 6.5) * 1.2, 2);
      if (mine < v + 1) this.heldUp = true;
      limit = Math.min(limit, mine);
    }
    return limit;
  }
}

/** The handling model's own turning rule, solved for the steering wheel. */
export function steerFor(car, turn) {
  const m = car.model, t = car.tuning, out = m.slide > 0 ? 0 : 1, share = m.speed / (t.TopSpeed * .278);
  const full = t.Surfaces[car.surface[out]].Turn * ((1 - m.power) * t.TurnOffGas + (1 - share) * t.TurnLowSpeed + t.TurnBase);
  return (fromRadians(turn / 60) - m.slideTurn * t.Surfaces[car.surface[out + 2]].SlideTurn) / Math.max(full, 1);
}

/** You against three rivals. `you` is a function that sets your car's controls each tick, or a pace for the computer. */
export class Race {
  constructor(track, difficulty, you) {
    Object.assign(this, { road: track.road, line: track.line, state: 'grid', time: 0, clock: 0, count: 4, entrants: [], note: 0, on: {} });
    for (const r of RIVALS) this.add(r, { ...track.tuning, HitPush: .2, HitFade: .4, CarLoss: 0 }, DIFFICULTIES[difficulty](r.pace), track.world);
    this.you = this.add({ name: 'You', car: 'kestrel_rs', driver: 'driver', color: '#ffc93c' }, track.tuning, you, track.world);
  }

  add(who, tuning, driver, world) {
    const place = this.entrants.length, front = this.road.start + 1;
    const e = { ...who, car: new Car(world, tuning), model: who.car, position: place + 1, time: null, rescues: 0, stopped: 0 };
    this.entrants.push(e);
    this.put(e, Math.max(front - place * 3.4, 2.2), this.road.width(front) * (place % 2 ? .24 : -.24));
    e.rival = typeof driver === 'function' ? null : new Rival(this, e, driver);
    e.control = e.rival ? () => e.rival.step() : driver;
    e.car.brake = 1;
    return e;
  }

  put(e, distance, side) {
    const p = this.road.at(distance, side);
    e.car.place(p.at, p.heading);
    Object.assign(e, { distance, side, stopped: 0 });
  }

  get order() { return [...this.entrants].sort((a, b) => a.position - b.position); }

  begin() { if (this.state === 'grid') this.state = 'countdown'; }

  /** One tick, 1/60 s. */
  step() {
    if (this.state === 'countdown') {
      this.clock += 1 / 60;
      const left = 3 - Math.floor(this.clock + 1e-9);
      if (left < this.count) this.on.count?.(this.count = left);
      if (left <= 0) {
        this.state = 'racing';
        for (const e of this.entrants) e.car.brake = 0;
      }
    }
    if (this.state === 'racing' || this.state === 'over') {
      this.time += 1 / 60;
      for (const e of this.entrants) this.follow(e);
      [...this.entrants].sort((a, b) => (a.time ?? 1e9) - (b.time ?? 1e9) || b.distance - a.distance).forEach((e, i) => e.position = i + 1);
      if (this.entrants.every(e => e.time !== null)) this.state = 'over';
      const next = this.road.notes[this.note];
      if (next && this.you.distance + Math.max(this.you.car.speed * 3.5, 25) >= next.at) { this.note++; this.on.call?.(next); }
    }
    findContacts(this.entrants.map(e => e.car));
    const go = this.state === 'racing' || this.state === 'over';
    for (const e of this.entrants) {
      e.car.step();
      if (go) e.control(e.car);
    }
  }

  follow(e) {
    e.distance = this.road.along(e.car.at, e.distance);
    const p = this.road.at(e.distance);
    e.side = e.car.at.clone().sub(p.at).dot(p.right);
    if (e.time !== null) return;
    if (e.distance >= this.road.finish) {
      e.time = this.time - Math.min((e.distance - this.road.finish) / Math.max(e.car.speed, 1), 1 / 60);
      const before = this.entrants.filter(x => x !== e && x.time !== null).length;
      if (!e.rival) {                       // the computer takes over and parks the car
        e.rival = new Rival(this, e, { top: 200, commitment: .9, braking: 12, reaction: 0 });
        e.control = () => e.rival.step();
        e.car.handbrake = false;
      }
      e.rival.park = { distance: this.road.length - 9 - before * 6, right: before % 2 ? 1.9 : -1.9 };
      this.on.finish?.(e);
      return;
    }
    const lost = Math.abs(p.at.y - e.car.at.y) > 5 || Math.abs(e.side) > this.road.width(e.distance) / 2 + 8;
    e.stopped = e.car.speed < 1 && this.time > 3 && e.rival ? e.stopped + 1 / 60 : 0;
    if (lost || e.stopped > 2) this.rescue(e);
  }

  /** Puts a car back on the road, a little before where it was, with no other car in the way. */
  rescue(e) {
    if (this.state !== 'racing' || e.time !== null) return;
    for (let s = Math.max(e.distance - 4, 4); ; s = Math.max(s - 7, 4)) {
      const side = [0, -1.8, 1.8].find(x => !this.entrants.some(o => o !== e && Math.abs(o.distance - s) < 7 && Math.abs(o.side - x) < 2.2));
      if (side === undefined && s > 4) continue;
      this.put(e, s, side ?? 0);
      break;
    }
    e.rescues++;
    e.rival?.reset();
  }
}

/** Everything about the level that stays between races. */
export function makeTrack(data) {
  const road = new Road(data);
  return { road, line: new RacingLine(road), world: new World(data), tuning: { ...DEFAULTS, ...data.tuning } };
}
