// Shakes the gamepad, or the phone, like the arcade steering wheel. Ported from PlayerDriver.cs.
const SHAKE = [500, 500, 10000, 10000, 80, 80, 12000, 12000, 400, 400, 2000, 2000, 3000, 3000];       // by surface number

export class Rumble {
  constructor() { Object.assign(this, { travel: [0, 0, 0, 0], gear: 0, speed: 0, inAir: 0, thump: 0, pulse: 0, ticks: 0, sent: 0 }); }

  /** Once per tick. pad is a gamepad or null, and phone says whether to use the phone's own motor. */
  step(car, pad, phone) {
    const move = Math.max(...car.travel.map((t, i) => Math.abs(t - this.travel[i])));
    this.travel = [...car.travel];
    const shake = car.airborne ? 0 : Math.min(move * SHAKE[car.surface[car.model.slide > 0 ? 0 : 2]], 20) / 20, gear = car.model.gear;
    if (car.airborne) this.inAir++;
    else {
      if (this.inAir > 3) this.thump = Math.min(Math.max(this.inAir, 5), 30);
      this.inAir = 0;
    }
    if (gear !== this.gear && gear > 0 && this.gear > 0 || this.speed - car.speed > .2 || car.contact) this.thump = Math.max(this.thump, 5);
    Object.assign(this, { gear, speed: car.speed });
    if (this.thump > 0) this.thump--;
    this.pulse = Math.max(this.pulse, this.thump > 0 ? .6 : 0);
    if (++this.ticks % 4) return;
    const weak = shake * (.3 + Math.random() * .4), { pulse } = this;
    this.pulse = 0;
    if (pad?.vibrationActuator?.playEffect) pad.vibrationActuator.playEffect('dual-rumble', { duration: 100, weakMagnitude: weak, strongMagnitude: pulse }).catch(() => {});
    // A phone only knows on and off, so it just gets the thumps. Shaking all the time would be a nuisance and eat the battery.
    else if (phone && pulse && ++this.sent < 8) navigator.vibrate?.(30);
    if (!pulse) this.sent = 0;
  }
}
