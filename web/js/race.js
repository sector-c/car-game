// The race and its rivals, ported from godot/addons/racing/Race.cs.
import { Car, World, DEFAULTS, findContacts } from './car.js';
import { Road, RacingLine, read } from './road.js';
import { ARCADE_DIFFICULTIES, ArcadeRival, DIFFICULTIES, Rival } from './drivers.js';

export * from './road.js';
export * from './drivers.js';

/** pace is for the racing driver and arcade for the arcade one: km/h, km/h gained per tick, and meters ahead of the grid. */
export const RIVALS = [
  { name: 'Otis', car: 'bubbi', driver: 'otis_driver', color: '#ff6fa8', pace: { top: 158, commitment: .68, braking: 14, reaction: .25 }, arcade: { top: 110, accel: .1, lead: 160 } },
  { name: 'Ren', car: 'hibari', driver: 'ren_driver', color: '#f7bd3b', pace: { top: 180, commitment: .70, braking: 17, reaction: .1 }, arcade: { top: 115, accel: .1, lead: 180 } },
  { name: 'Mika', car: 'falcata', driver: 'mika_driver', color: '#c3a1ff', pace: { top: 170, commitment: .76, braking: 18, reaction: .15 }, arcade: { top: 120, accel: .1, lead: 200 } },
];

/** You against three rivals, of the 'racing' or the 'arcade' kind. `you` is a function that sets your car's controls each tick, or a pace for the computer. */
export class Race {
  constructor(track, difficulty, you, { style = 'racing', rivals = RIVALS } = {}) {
    Object.assign(this, { road: track.road, line: track.line, state: 'grid', time: 0, clock: 0, count: 4, entrants: [], note: 0, on: {} });
    for (const r of rivals) {
      const pace = style === 'arcade' ? { ...r.arcade, top: r.arcade.top * ARCADE_DIFFICULTIES[difficulty] } : DIFFICULTIES[difficulty](r.pace);
      this.add(r, { ...track.tuning, HitPush: .2, HitFade: .4, CarLoss: 0 }, pace, track.world);
    }
    this.you = this.add({ name: 'You', car: 'kestrel_rs', driver: 'driver', color: '#ffc93c' }, track.tuning, you, track.world);
  }

  add(who, tuning, driver, world) {
    const lead = driver.lead, place = this.entrants.filter(e => !e.lead).length, front = this.road.start + 1;
    const e = { ...who, car: new Car(world, tuning), model: who.car, position: this.entrants.length + 1, lead, time: null, rescues: 0, stopped: 0 };
    this.entrants.push(e);
    if (lead) this.put(e, front + lead, read(this.line.offset, front + lead));
    else this.put(e, Math.max(front - place * 3.4, 2.2), this.road.width(front) * (place % 2 ? .24 : -.24));
    e.rival = typeof driver === 'function' ? null : new (lead ? ArcadeRival : Rival)(this, e, driver);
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
