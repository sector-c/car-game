// The road and the racing line, ported from godot/addons/level_kit/Level.cs and godot/addons/racing/RacingLine.cs.
import { Vector3 } from '../lib/three.module.js';
import { SURFACES, radians } from './car.js';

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

/** Places across the road a racing driver can hold, as shares of the room from the middle to the side. Left is minus. */
export const LANES = [-1, -.75, -.5, -.25, 0, .25, .5, .75, 1];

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
    this.laneBend = LANES.map(f => bends(mid.map((p, i) => [p[0] + right[i][0] * f * room[i], p[1] + right[i][1] * f * room[i]])));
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

/** A value from a row with one entry per 4 m. */
export const read = (values, distance) => {
  const t = clamp(distance / 4, 0, values.length - 1.001), i = Math.floor(t);
  return mix(values[i], values[i + 1], t - i);
};
