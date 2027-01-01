// The arcade game's two cameras: behind the car, and from the driver's seat. Ported from slide_car/CarCamera.cs.
import { Vector3, Quaternion, Euler } from '../lib/three.module.js';
import { radians } from './car.js';

const FOLLOW = 1 / 16, LOOK = 1.23, DOWN = radians(910), ABOVE = .5, BEHIND = 5, SEAT = new Vector3(0, 1.38, -.2), TURN = Math.PI * 2;
export const CHASE_FOV = 63.3, SEAT_FOV = 50.6;
const euler = new Euler(0, 0, 0, 'YXZ'), target = new Vector3(), chase = new Quaternion(), seat = new Vector3(), mix = (a, b, t) => a + (b - a) * t;

export class CarCamera {
  constructor(car, inCar = false) { this.inCar = inCar; this.follow(car); }

  /** Starts behind this car. */
  follow(car) {
    this.car = car;
    this.inside = this.insideBefore = this.inCar ? 1 : 0;
    this.snap();
  }

  get body() { return radians(this.car.model.heading + this.car.model.visibleSlide); }

  snap() {
    this.model = this.car.model;
    this.yaw = this.yawBefore = this.body;
    this.pitch = this.pitchBefore = this.car.pitch;
  }

  /** Once per tick, after the cars have moved. The view turns with the car's body, but slowly, so a slide first shows its side. */
  step() {
    if (this.car.model !== this.model) this.snap();      // just put somewhere else
    Object.assign(this, { yawBefore: this.yaw, pitchBefore: this.pitch, insideBefore: this.inside, pitch: this.car.pitch });
    const off = this.body - this.yaw;
    this.yaw += (off - TURN * Math.round(off / TURN)) * FOLLOW;
    this.inside = mix(this.inCar ? 1 : 0, this.inside, .9);
    if (Math.abs(this.inside - Math.round(this.inside)) < .002) this.inside = Math.round(this.inside);
  }

  /** Whether to leave out the car it sits in. */
  get hides() { return this.inside > .5; }

  /** t is how far the picture is between the last two ticks. fov and seatFov are for a screen that is wider than tall. */
  place(eye, t, fov = CHASE_FOV, seatFov = SEAT_FOV) {
    const { car } = this, inside = mix(this.insideBefore, this.inside, t);
    target.lerpVectors(car.before, car.at, t);
    chase.setFromEuler(euler.set(mix(this.pitchBefore, this.pitch, t) / 2 - DOWN, -mix(this.yawBefore, this.yaw, t), 0));
    eye.position.set(0, ABOVE, BEHIND).applyQuaternion(chase).add(target);
    eye.position.y += LOOK;
    eye.quaternion.copy(chase);
    if (inside > 0) {
      chase.slerpQuaternions(car.turnedBefore, car.turned, t);
      eye.position.lerp(seat.copy(SEAT).applyQuaternion(chase).add(target), inside);
      eye.quaternion.slerp(chase, inside);
    }
    eye.fov = mix(fov, seatFov, inside);
    eye.updateProjectionMatrix();
  }
}
