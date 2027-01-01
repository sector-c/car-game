// The two kinds of computer driver, ported from godot/addons/racing/RivalDriver.cs and ArcadeDriver.cs.
import { fromRadians, radians } from './car.js';
import { LANES, clamp, mix, read, toward } from './road.js';

/** Paces are for Hard. Nobody speeds up or waits because of where you are. */
export const DIFFICULTIES = {
  Easy: p => ({ top: p.top * .82, commitment: p.commitment * .66, braking: p.braking * .7, reaction: p.reaction + .35 }),
  Medium: p => ({ top: p.top * .91, commitment: p.commitment * .81, braking: p.braking * .85, reaction: p.reaction + .15 }),
  Hard: p => p,
};

/** The same for arcade rivals, who have one number that matters. */
export const ARCADE_DIFFICULTIES = { Easy: .8, Medium: .9, Hard: 1 };

/** Meters: a car's length and width with a little air, how much further a pass has to get, and ticks between two plans. */
const LONG = 4.7, WIDE = 2.2, REPLAN = 6;
/** The look ahead: steps of a quarter second. */
const STEP = .25, STEPS = 24;

/**
 * The racing driver. It follows the racing line until someone is in the way. Then, ten times a second, it drives the
 * next six seconds in its head once for every place across the road, with the other cars going on as they
 * do now, and picks the place that gets it furthest without touching anyone. That is how it finds the inside of the
 * next corner, gives up a pass that will not fit, and leaves a car's width to whoever is beside it.
 */
export class Rival {
  constructor(race, self, pace) {
    Object.assign(this, { race, self, pace, line: race.line, wait: pace.reaction, park: null, hold: null, lane: -1, error: 0, think: 0, seen: new Map() });
    const c = self.car.tuning, top = pace.top / 3.6, { lineBend, laneBend } = this.line;
    this.fast = this.line.speeds(c, top, pace.commitment, pace.braking, lineBend);
    // Off the line it tries a little harder, or a pass would never pay.
    this.lanes = laneBend.map(b => this.line.speeds(c, top * 1.05, Math.min(pace.commitment * PUSH, 1), pace.braking * PUSH, b));
    this.reset();
  }

  /** Set hold to meters right of the middle to keep it there, instead of letting it choose. */
  reset() {
    this.lane = -1;
    this.error = this.self.side - this.want(this.self.distance);
  }

  /** Where the plan wants the car: on the racing line, or in a lane. */
  want(s, lane = this.lane) { return lane < 0 ? read(this.line.offset, s) : LANES[lane] * this.line.room(s); }

  /** How fast it dares to go at a place on the road. */
  cruise(s, side) {
    const room = this.line.room(s), off = Math.abs(side - read(this.line.offset, s)), fast = read(this.fast, s);
    if (off < .3) return fast;
    const t = clamp((side / room + 1) * 4, 0, 7.999), i = Math.floor(t);
    return mix(fast, mix(read(this.lanes[i], s), read(this.lanes[i + 1], s), t - i), clamp((off - .3) / 1.2, 0, 1));
  }

  step() {
    const { car, distance: s, side } = this.self, v = car.speed;
    this.wait -= 1 / 60;
    if (this.wait > 0) return;
    const fixed = this.park ? this.park.right : this.hold;
    if (fixed !== null) { this.lane = -1; this.error = toward(this.error, clamp(fixed, -this.line.room(s), this.line.room(s)) - this.want(s), drift(v) / 60); }
    else {
      if (--this.think <= 0) this.plan(s, v, side);
      this.error = toward(this.error, 0, drift(v) / 60);
    }

    // Steer at a point ahead, by asking for just the turn that leads there, but never into a car beside this one.
    const ahead = 5 + v * .38, far = this.line.room(s + ahead);
    let right = clamp(this.want(s + ahead) + this.error, -far, far), limit = this.cruise(s + v * .1, side);
    for (const other of this.race.entrants) {
      const gap = other.distance - s;
      if (other === this.self || Math.abs(gap) > LONG + 1) continue;
      const edge = other.side + Math.sign(side - other.side) * WIDE;
      right = side > other.side ? Math.max(right, Math.min(edge, far)) : Math.min(right, Math.max(edge, -far));
      if (Math.abs(edge) > far + .2 && gap > 0) limit = Math.min(limit, Math.max(other.car.speed - 2, 3));      // no room left there, so back out
    }
    const to = this.line.road.at(s + ahead, right).at.sub(car.at);
    const h = radians(car.model.heading), x = to.x * Math.cos(h) + to.z * Math.sin(h), z = -to.x * Math.sin(h) + to.z * Math.cos(h);
    car.steer = clamp(steerFor(car, 2 * v * x / (x * x + z * z)), -1, 1);

    limit = Math.min(limit, this.behind(s, v, side));
    if (this.park) limit = Math.min(limit, Math.sqrt(18 * Math.max(this.park.distance - s, 0)));
    car.gas = limit < .5 ? 0 : clamp(.6 + (limit - v) * .5, 0, 1);
    car.brake = limit < .5 ? 1 : clamp((v - limit - .5) * .5, 0, 1);
  }

  /** Chooses the racing line or a lane for the next moments. */
  plan(s, v, side) {
    this.think = REPLAN;
    const others = [];
    for (const e of this.race.entrants) {
      if (e === this.self || e.time !== null) continue;
      // How fast that driver goes, compared with this one in the same place. Learned by watching.
      const now = clamp(e.car.speed / read(this.fast, e.distance), .1, 1.3), pace = mix(this.seen.get(e) ?? now, now, .06);
      this.seen.set(e, pace);
      const gap = e.distance - s;
      if (gap > -LONG - 1 && gap < 15 + v * 1.6) others.push(this.foresee(e, pace, Math.abs(gap) < LONG + 2));
    }
    let best = -1, most = -Infinity;
    if (others.length) for (let lane = -1; lane < LANES.length; lane++) {
      const score = this.imagine(lane, s, v, side, others) + (lane === this.lane ? STICK : 0) + (lane < 0 ? HOME : 0);
      if (score > most) { most = score; best = lane; }
    }
    if (best === this.lane) return;
    this.lane = best;
    this.error = side - this.want(s);
  }

  /** Where another car will be at each step, if it goes on as it does now. */
  foresee(e, pace, beside) {
    const path = [], share = e.side / this.line.room(e.distance), aside = e.side - read(this.line.offset, e.distance);
    let s = e.distance, v = e.car.speed;
    for (let k = 0; k < STEPS; k++) {
      v = clamp(read(this.fast, s) * pace, v - 20 * STEP, v + gain(v) * STEP);
      s += v * STEP;
      path.push(s, beside ? share * this.line.room(s) : read(this.line.offset, s) + aside * (1 - k / STEPS), v);
    }
    return path;
  }

  /** How far this car gets in one lane, less what it costs to touch someone. */
  imagine(lane, s, v, side, others) {
    let cost = 0;
    for (let k = 0; k < STEPS; k++) {
      side = toward(side, this.want(s, lane), drift(v) * STEP);
      let limit = this.cruise(s, side);
      for (const o of others) {
        const gap = o[k * 3] - s - v * STEP, apart = Math.abs(o[k * 3 + 1] - side), speed = o[k * 3 + 2];
        if (apart >= WIDE) continue;
        if (Math.abs(gap) < LONG) cost += (WIDE - apart) * (3 - k / 12);
        if (gap > 0 && gap < LONG + 2 + Math.max(v - speed, 0) * .7) limit = Math.min(limit, speed + (gap - LONG - .8) * 1.2);
      }
      v = clamp(Math.max(limit, 0), v - 22 * STEP, v + gain(v) * STEP);
      s += v * STEP;
    }
    return s - cost;
  }

  /** The speed that keeps it from running into a car it has not steered clear of. */
  behind(s, v, side) {
    let limit = Infinity;
    for (const other of this.race.entrants) {
      const gap = other.distance - s;
      if (other === this.self || gap <= 1 || gap > 40 || Math.abs(other.side - side) > WIDE - .1) continue;
      limit = Math.min(limit, Math.max(other.car.speed + (gap - LONG - .8) * 1.2, 3));
    }
    return limit;
  }
}
const PUSH = 1.16, STICK = .8, HOME = .3;
/** Meters per second a car can move across the road, and the meters per second it gains each second, at a speed. */
const drift = v => Math.min(.5 + v * .25, 4.5), gain = v => Math.max(14 * (1 - v / 74), 2);

/** The handling model's own turning rule, solved for the steering wheel. */
export function steerFor(car, turn) {
  const m = car.model, t = car.tuning, out = m.slide > 0 ? 0 : 1, share = m.speed / (t.TopSpeed * .278);
  const full = t.Surfaces[car.surface[out]].Turn * ((1 - m.power) * t.TurnOffGas + (1 - share) * t.TurnLowSpeed + t.TurnBase);
  return (fromRadians(turn / 60) - m.slideTurn * t.Surfaces[car.surface[out + 2]].SlideTurn) / Math.max(full, 1);
}

/**
 * The arcade driver, with the rules read from Sega Rally 2 (docs/srally2/opponents-and-linked-play.md). It runs on
 * rails: everyone follows one line at a fixed speed, slows a little in sharp bends without braking first, and never
 * looks at the player. It has no steering wheel, so the handling model is left out. The body turns into a bend
 * before the car does, which looks like a slide.
 */
export class ArcadeRival {
  constructor(race, self, pace) {
    Object.assign(this, { race, self, pace, line: race.line, park: null });
    this.reset();
  }

  /** Arcade rivals have no standing start: they are at full speed from the first tick. */
  reset() {
    this.speed = this.pace.top / 3.6;
    this.travel = this.body = radians(this.self.car.model.heading);
  }

  /** The middle of the line a distance down the road. */
  point(s) { return this.line.road.at(s, read(this.line.offset, s)).at; }

  step() {
    const { car, distance: s } = this.self, { top, accel } = this.pace;
    const corner = clamp(.0002 * this.point(s - 50).distanceToSquared(this.point(s + 50)), .4, 1);
    this.speed = Math.min(this.speed + accel / 3.6, top / 3.6 * corner);
    if (this.park) this.speed = Math.min(this.speed, Math.sqrt(18 * Math.max(this.park.distance - s, 0)));
    // The only thing it does about another rival: it stays behind, a little slower.
    for (const e of this.race.entrants)
      if (e !== this.self && e.rival instanceof ArcadeRival && e.distance > s && e.distance - s < 10 && e.time === null && this.speed > e.car.speed) this.speed = Math.max(e.car.speed - 1 / 3.6, 0);
    this.travel += this.angle(this.travel, s + 10, car) / 12;
    this.body += this.angle(this.body, s + 10 + Math.trunc((corner - .4) * 7) * 10, car) / 16;
    car.rails = { heading: this.travel, body: this.body, speed: this.speed };
    car.steer = clamp((this.travel - this.body) / .5585, -1, 1);          // the front wheels keep pointing down the road
  }

  /** How far a direction is from pointing at a place down the road, in radians. */
  angle(from, s, car) {
    const at = this.point(s), to = Math.atan2(at.x - car.at.x, car.at.z - at.z) - from;
    return Math.atan2(Math.sin(to), Math.cos(to));
  }
}
