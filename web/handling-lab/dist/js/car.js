// The car, ported line by line from godot/addons/slide_car. docs/srally2/handling.md explains the numbers.
// Distances are meters, one tick is 1/60 s, and handling angles are 65536 to a full turn.
import { Vector3, Matrix4, Euler, Quaternion } from '../lib/three.module.js';

const clamp = (x, a, b) => Math.min(Math.max(x, a), b);
export const SURFACES = 'Tarmac Tarmac2 Gravel Gravel2 Water Water2 Dirt Dirt2 Tunnel Tunnel2 Snow Snow2 Wet Wet2'.split(' ');
export const radians = a => a * (Math.PI * 2 / 65536);
export const fromRadians = r => r * (65536 / (Math.PI * 2));
const MAX_RPM = 9000;

/** The values CarTuning.cs uses when a preset does not set them. */
export const DEFAULTS = {
  TopSpeed: 265, TurnOffGas: .55, TurnLowSpeed: 1.05, TurnBase: .25, TurnLimit: 100000, GasWeakensHandbrake: true,
  MaxSlide: 8192, SlideRecovery: 50, SlideRecoveryLimit: 25000, BrakeSlide: 5, BodyFollow: .11, SlideTurnFollow: .04,
  BrakeAutomatic: .561, BrakeManual: .33, HandbrakeLoss: .1, SteerLoss: .001, LostTurnLoss: .1, SlideLoss: 2e-6, WallLoss: 1.5, CarLoss: .2,
  HitPush: .1, HitFade: .8, GasFollow: [.2, .2, .1, .03, .01], GearReach: [0, .5, .65, .85, 1], ShiftPoint: .78,
  SpeedUpInertia: [16, 32, 48, 75, 250], SlowDownInertia: [32, 48, 64, 256, 512],
};

/** How the car answers to steering, gas and brakes. It knows nothing about the world. */
export class Handling {
  constructor(car, heading = 0) {
    Object.assign(this, { car, speed: 0, rpm: 0, gear: 0, heading, slide: 0, visibleSlide: 0, slideTurn: 0, steer: 0, power: 0, turn: 0, wheelspin: 0, slideShare: 0 });
  }

  step(i) {
    const c = this.car;
    let steer = clamp(i.steer, -1, 1), brake = clamp(i.brake, 0, 1);
    const gas = clamp(i.gas, 0, 1), vmax = .278 * c.TopSpeed, v = this.speed / vmax;
    const left = this.slide > 0;                       // grip comes from the wheels on the outside of the slide
    const front = c.Surfaces[i.surface[left ? 0 : 1]], rear = c.Surfaces[i.surface[left ? 2 : 3]];
    if (this.gear === 0) this.power += (1 - this.power) * c.GasFollow[0];
    else {
      this.power += (gas - this.power) * c.GasFollow[this.gear];
      this.power += (gas - this.power) * brake * .2;
    }
    this.visibleSlide += (this.slide - this.visibleSlide) * c.BodyFollow;
    this.slideTurn += (this.slide - this.visibleSlide) * c.SlideTurnFollow;
    if (v < .1) steer *= 10 * v;
    if (v < .45) {
      this.heading += this.slide * .005;
      this.slide *= .995;
    }
    this.steer += (steer - this.steer) * (1 - this.slideShare);

    // Turning. The handbrake only helps while steering the way the car already slides.
    let hand = 0;
    if (i.handbrake && this.slide >= 0 === steer >= 0) {
      hand = this.steer * rear.HandbrakeTurn * (1 - v);
      if (c.GasWeakensHandbrake) hand *= 1 - this.power;
      if (v < .1) hand *= v;
    }
    const want = this.steer * front.Turn * ((1 - this.power) * c.TurnOffGas + (1 - v) * c.TurnLowSpeed + c.TurnBase) + this.slideTurn * rear.SlideTurn + hand;
    const limit = c.TurnLimit * (1 - v) / (want * v * gas + 1e-5);
    this.turn = Math.min(Math.abs(limit), Math.abs(want)) * (want < 0 ? -1 : 1);
    if (i.airborne) this.turn = 0;
    this.heading += this.turn;
    const scrubbed = want === 0 ? 0 : 1 - Math.abs(this.turn) / Math.abs(want);
    if (i.airborne) { steer *= .1; brake = 0; }

    // Sliding.
    const push = steer * Math.abs(steer);
    if (this.gear !== 0) this.slide += push * rear.SlideBuild * .9;
    this.slide += push * c.BrakeSlide * brake;
    let recovery = c.SlideRecovery;
    if (Math.abs(this.slide) >= rear.SlideFloor * 10) recovery *= 1 - rear.SlideHold * this.power;
    const resisted = Math.abs(recovery) * v * (1 + gas);
    if (resisted > 0) recovery = Math.min(recovery, c.SlideRecoveryLimit / resisted);
    this.slide = this.slide >= 0 ? Math.max(this.slide - recovery, 0) : Math.min(this.slide + recovery, 0);
    this.slide = clamp(this.slide, -c.MaxSlide, c.MaxSlide);
    this.slideShare = Math.abs(this.slide) / c.MaxSlide;

    // Speed.
    const loss = i.airborne ? 0 : Math.abs(steer) * c.SteerLoss + scrubbed * c.LostTurnLoss + Math.abs(this.slide) * c.SlideLoss
      + i.wallPush * c.WallLoss + i.carPush * c.CarLoss + (i.handbrake ? c.HandbrakeLoss : 0)
      + brake * (i.manualGear ? c.BrakeManual : c.BrakeAutomatic) + this.wheelspin * 1e-5 + Math.max(front.Drag, rear.Drag);
    let gear = clamp(i.manualGear || 0, 0, 4);
    if (gear === 0) for (gear = 1; gear < 4 && v >= c.GearReach[gear] * c.ShiftPoint;) gear++;
    if (i.airborne) gear = 0;
    const reach = c.GearReach[gear] * vmax;
    if (gear !== 0 && gear !== this.gear) this.wheelspin = clamp(this.rpm - this.speed / reach * MAX_RPM, 0, MAX_RPM);
    this.speed -= loss;
    const road = gear === 0 ? this.rpm : this.speed / reach * MAX_RPM, wanted = 500 + 8000 * gas;
    this.rpm = road + (wanted - road) / (wanted > road ? c.SpeedUpInertia : c.SlowDownInertia)[gear];
    if (gear !== 0) this.speed += (reach * this.rpm / MAX_RPM - this.speed) * .5;
    this.speed = Math.max(this.speed, 0);
    this.rpm = Math.max(this.rpm, 0);
    this.wheelspin = gear === 0 ? 0 : Math.max(this.wheelspin - MAX_RPM / (this.wheelspin * gas * rear.Wheelspin[gear] + 1), 0);
    this.gear = gear;
    if (Math.abs(this.heading) > 65536) this.heading -= Math.trunc(this.heading / 65536) * 65536;
  }
}

/** What cars stand on and run into, sorted into squares so that looking something up is quick. */
export class World {
  constructor(level) {
    this.cell = 8;
    this.ground = new Map();
    this.walls = new Map();
    for (const part of level.ground) {
      const surface = Math.max(SURFACES.indexOf(part.surface), 0), at = part.at;
      for (let k = 0; k < part.tri.length; k += 3) {
        const [a, b, c] = [0, 1, 2].map(j => at.slice(part.tri[k + j] * 3, part.tri[k + j] * 3 + 3));
        const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2], vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
        let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
        const size = Math.hypot(nx, ny, nz) * (ny < 0 ? -1 : 1);
        if (Math.abs(ny) < 1e-9) continue;
        nx /= size; ny /= size; nz /= size;
        this.put(this.ground, a, b, c, { a, ux, uz, vx, vz, det: ux * vz - uz * vx, nx, ny, nz, surface });
      }
    }
    for (const [x, z, x2, z2, low, high] of level.walls) {
      const length = Math.hypot(x2 - x, z2 - z);
      this.put(this.walls, [x, 0, z], [x2, 0, z2], [x, 0, z], { x, z, tx: (x2 - x) / length, tz: (z2 - z) / length, length, low, high });
    }
  }

  put(map, a, b, c, item) {
    const s = this.cell, f = Math.floor;
    for (let i = f(Math.min(a[0], b[0], c[0]) / s); i <= f(Math.max(a[0], b[0], c[0]) / s); i++)
      for (let k = f(Math.min(a[2], b[2], c[2]) / s); k <= f(Math.max(a[2], b[2], c[2]) / s); k++) {
        const key = i * 100003 + k;
        map.has(key) ? map.get(key).push(item) : map.set(key, [item]);
      }
  }

  /** The highest ground between two heights, or null. */
  below(x, top, bottom, z) {
    let best = null;
    for (const t of this.ground.get(Math.floor(x / this.cell) * 100003 + Math.floor(z / this.cell)) || []) {
      const px = x - t.a[0], pz = z - t.a[2], u = (px * t.vz - pz * t.vx) / t.det, v = (t.ux * pz - t.uz * px) / t.det;
      if (u < -1e-4 || v < -1e-4 || u + v > 1.0001) continue;
      const y = t.a[1] - (t.nx * px + t.nz * pz) / t.ny;
      if (y <= top && y >= bottom && (!best || y > best.y)) best = { y, nx: t.nx, ny: t.ny, nz: t.nz, surface: t.surface };
    }
    return best;
  }

  /** Moves a box on the ground plane out of the walls. Returns how far the walls pushed it. */
  hold(at, yaw, fromX, fromZ) {
    const s = this.cell, seen = new Set(), cos = Math.cos(yaw), sin = Math.sin(yaw);
    let pushed = 0;
    for (let i = Math.floor((at.x - 3) / s); i <= Math.floor((at.x + 3) / s); i++)
      for (let k = Math.floor((at.z - 3) / s); k <= Math.floor((at.z + 3) / s); k++)
        for (const w of this.walls.get(i * 100003 + k) || []) {
          if (seen.has(w) || at.y + 1.25 < w.low || at.y + .35 > w.high) continue;
          seen.add(w);
          let nx = -w.tz, nz = w.tx;
          if ((fromX - w.x) * nx + (fromZ - w.z) * nz < 0) { nx = -nx; nz = -nz; }
          // The box's axes, and its corner that reaches farthest into the wall.
          const r = nx * cos - nz * sin, f = nx * sin + nz * cos;
          const side = r > 0 ? -.9 : .9, end = f > 0 ? -2 : 2;
          const cx = at.x + cos * side + sin * end, cz = at.z - sin * side + cos * end;
          const deep = -((cx - w.x) * nx + (cz - w.z) * nz);
          const along = (cx - w.x) * w.tx + (cz - w.z) * w.tz;
          if (deep <= 0 || deep > 3 || along < -.02 || along > w.length + .02) continue;
          at.x += nx * deep;
          at.z += nz * deep;
          pushed += deep;
        }
    return pushed;
  }
}

const WHEELS = [[-.85, -1.3], [.85, -1.3], [-.85, 1.3], [.85, 1.3]];     // front left, front right, rear left, rear right
const REST = .125, TRAVEL = .2;
const euler = new Euler(0, 0, 0, 'YXZ'), foot = new Vector3(), boxPlace = new Matrix4().makeTranslation(0, .8, 0);

/** A drivable car. Set steer, gas, brake and handbrake. Its place is on the ground between the axles, and -Z is forward. */
export class Car {
  constructor(world, tuning) {
    Object.assign(this, { world, tuning, steer: 0, gas: 0, brake: 0, handbrake: false, at: new Vector3(), before: new Vector3(), turned: new Quaternion(), turnedBefore: new Quaternion(), box: new Matrix4() });
    this.place(new Vector3(), 0);
  }

  get speed() { return this.model.speed; }

  /** Puts the car somewhere, standing still. heading is in radians, positive to the right. */
  place(at, heading) {
    this.model = new Handling(this.tuning, fromRadians(heading));
    this.at.copy(at);
    Object.assign(this, { rise: 0, pitch: 0, roll: 0, pitchRate: 0, rollRate: 0, wallPush: 0, shoveX: 0, shoveZ: 0, contact: null, airborne: false });
    this.travel = [REST, REST, REST, REST];
    this.grounded = [false, false, false, false];
    this.surface = [0, 0, 0, 0];
    this.pose();
    this.before.copy(this.at);
    this.turnedBefore.copy(this.turned);
  }

  pose() {
    this.turned.setFromEuler(euler.set(this.pitch, -radians(this.model.heading + this.model.visibleSlide), -this.roll));
    this.box.makeRotationFromQuaternion(this.turned).setPosition(this.at).multiply(boxPlace);
  }

  step() {
    this.before.copy(this.at);
    this.turnedBefore.copy(this.turned);
    const t = this.tuning;
    if(this.impulseCollisions){this.shoveX=this.shoveZ=this.wallPush=0;}
    else {
      this.shoveX *= t.HitFade;
      this.shoveZ *= t.HitFade;
      if (this.contact) { this.shoveX += this.contact.x * t.HitPush; this.shoveZ += this.contact.z * t.HitPush; }
    }
    if(this.dsf?.stepCar){
      this.dsf.stepCar(this,{steer:this.steer,gas:this.gas,brake:this.brake,handbrake:this.handbrake,boost:!!this.boost},1/60);
      if(!this.impulseCollisions){
        this.wallPush=this.world.hold(this.at,-radians(this.model.heading+this.model.visibleSlide),this.before.x,this.before.z);
        this.model.speed=Math.max(0,this.model.speed-this.wallPush*this.tuning.WallLoss);
        this.at.x+=this.shoveX;this.at.z+=this.shoveZ;this.pose();
      }
      return;
    }
    if(this.ride) this.advancedSuspension(); else this.suspension();
    const input = { steer: this.steer, gas: this.gas, brake: this.brake, handbrake: this.handbrake, boost: Boolean(this.boost), surface: this.surface, airborne: this.airborne, wallPush: this.wallPush, carPush: Math.abs(this.shoveX) + Math.abs(this.shoveZ) };
    if (this.dsf) this.dsf.step(this.model,input,this.grounded,this.surface,1/60,this.ride?.load); else this.model.step(input);
    const h = radians(this.model.heading), x = this.at.x, z = this.at.z;
    this.at.x += Math.sin(h) * this.model.speed / 60 + this.shoveX;
    this.at.z += -Math.cos(h) * this.model.speed / 60 + this.shoveZ;
    const yaw = -radians(this.model.heading + this.model.visibleSlide);
    this.wallPush = this.impulseCollisions?0:this.world.hold(this.at, yaw, x, z);
    this.pose();
  }

  advancedSuspension(){
    const h=-radians(this.model.heading+this.model.visibleSlide),c=Math.cos(h),s=Math.sin(h),road=[];
    for(let i=0;i<4;i++){
      const [x,z]=this.wheelPositions?.[i]??WHEELS[i];
      const hit=this.world.below(this.at.x+c*x+s*z,this.at.y+1.2,this.at.y-2,this.at.z-s*x+c*z);
      if(hit&&hit.ny>.5){road[i]=hit.y;this.surface[i]=hit.surface;}else road[i]=NaN;
    }
    this.ride.step(road,this.dsf.longitudinalG,this.dsf.lateralG);
    this.grounded=this.ride.contact.slice();this.travel=this.ride.deflection.map(v=>REST+v);this.airborne=!this.grounded.some(Boolean);
    this.pitch=this.ride.pitch;this.roll=this.ride.roll;this.rise=this.ride.verticalSpeed/60;this.at.y=this.ride.height;
  }

  /** Springs, gravity, lean and pitch. The handling only uses airborne from this. */
  suspension() {
    let force = 0, pitch = 0, roll = 0;
    const rawShare = Math.abs(this.model.slide) / this.tuning.MaxSlide;
    const share = this.dsf ? Math.min(1,rawShare) : rawShare;
    this.rise -= .004446924;
    if (!(this.grounded[0] && this.grounded[1])) this.rise = Math.min(this.rise, .03);
    this.turned.setFromEuler(euler.set(this.pitch, -radians(this.model.heading + this.model.visibleSlide), -this.roll));
    for (let i = 0; i < 4; i++) {
      const [x, z] = this.wheelPositions?.[i] ?? WHEELS[i];
      foot.set(x, 0, z).applyQuaternion(this.turned).add(this.at);
      const hit = this.world.below(foot.x, foot.y + 1, foot.y - 1, foot.z);
      let deep = -1;
      if (hit && hit.ny > .5) {
        deep = hit.y - foot.y + REST;
        this.surface[i] = hit.surface;
      }
      this.grounded[i] = deep > 0;
      if (deep <= 0) { this.travel[i] *= .92; continue; }
      const spring = Math.min(deep, TRAVEL);
      const push = Math.max(spring * 8.893848 + (deep - spring) * 500 + (spring - this.travel[i]) * 15, 0) * hit.ny;
      force += push;
      pitch -= push * z;
      roll -= push * x;
      const outer = (i % 2 === 0) === (this.model.slide > 0);      // the outer wheels sink during a slide, which leans the car
      this.travel[i] += (Math.min(spring + share * (outer ? .1 : -.01), TRAVEL) - this.travel[i]) * .2;
    }
    this.airborne = !this.grounded.some(Boolean);
    this.rise += force * .001;
    this.pitchRate = clamp(this.pitchRate + pitch * .001, -.03, .03);
    this.rollRate = clamp(this.rollRate + roll * .002, -.1, .1);
    this.pitch += this.pitchRate - this.pitch * Math.abs(this.pitch) * 1.02;
    this.roll += this.rollRate - this.roll * Math.abs(this.roll) * 2.6;
    this.at.y += this.rise;
  }
}

// ------------------------------------------------------------ hits between cars, from CarContact.cs
const HALF = new Vector3(.9, .45, 2);

/** Finds cars that overlap. Call once per tick, before any car moves. */
export function findContacts(cars) {
  for (const c of cars) c.contact = null;
  for (let i = 0; i < cars.length; i++)
    for (let j = i + 1; j < cars.length; j++) {
      const push = overlap(cars[i].box, HALF, cars[j].box, HALF);
      if (!push) continue;
      cars[i].contact ??= push;
      cars[j].contact ??= push.clone().negate();
    }
}

/** The vector that pushes box a away from box b, or null. */
export function overlap(a, halfA, b, halfB) {
  const from = new Vector3().setFromMatrixPosition(a), gap = new Vector3().setFromMatrixPosition(b).sub(from);
  if (gap.length() >= halfA.length() + halfB.length()) return null;
  const points = [...crossings(a, halfA, b, halfB), ...crossings(b, halfB, a, halfA)];
  if (!points.length) return null;
  const middle = points.reduce((sum, p) => sum.add(p), new Vector3()).divideScalar(points.length);
  gap.normalize();
  return exit(b, gap.clone().negate(), middle, halfA).sub(exit(a, gap, middle, halfB));
}

const onFace = (p, half, axis) => [0, 1, 2].every(k => k === axis || Math.abs(p.getComponent(k)) <= half.getComponent(k));

/** Where the edges of one box pass through the faces of the other. */
function crossings(box, half, other, otherHalf) {
  const inward = box.clone().invert().multiply(other), found = [];
  const corner = Array.from({ length: 8 }, (_, i) => new Vector3(i & 1 ? -1 : 1, i & 2 ? -1 : 1, i & 4 ? -1 : 1).multiply(otherHalf).applyMatrix4(inward));
  for (let i = 0; i < 8; i++)
    for (const bit of [1, 2, 4]) {
      if (i & bit) continue;
      const from = corner[i], to = corner[i | bit];
      for (let face = 0; face < 6; face++) {
        const axis = face >> 1, side = half.getComponent(axis) * (face % 2 ? 1 : -1), a = from.getComponent(axis), b = to.getComponent(axis);
        if (a === b || side < Math.min(a, b) || side > Math.max(a, b)) continue;
        const p = from.clone().lerp(to, (side - a) / (b - a)).setComponent(axis, side);
        if (onFace(p, half, axis)) found.push(p.applyMatrix4(box));
      }
    }
  return found;
}

/** Goes from a point inside the box until it leaves through a face. */
function exit(box, direction, from, half) {
  const back = box.clone().invert(), start = from.clone().applyMatrix4(back), step = direction.clone().transformDirection(back);
  for (let axis = 0; axis < 3; axis++) {
    const d = step.getComponent(axis);
    if (d === 0) continue;
    const side = half.getComponent(axis) * Math.sign(d);
    const p = start.clone().addScaledVector(step, (side - start.getComponent(axis)) / d).setComponent(axis, side);
    if (onFace(p, half, axis)) return p.applyMatrix4(box);
  }
  return from.clone();
}

