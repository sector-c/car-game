// All sounds are made on the spot, so there is nothing to download. Browsers only allow sound after a click or key.
export class Sound {
  constructor() { this.muted = false; }

  start() {
    if (this.ctx) { this.ctx.resume(); return; }
    const Ctx = self.AudioContext || self.webkitAudioContext;
    if (!Ctx) return;
    const c = this.ctx = new Ctx();
    this.out = c.createGain();
    this.out.gain.value = this.muted ? 0 : .5;
    this.out.connect(c.destination);
    const noise = c.createBuffer(1, c.sampleRate * 2, c.sampleRate), d = noise.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    const hiss = (type, frequency, q) => {
      const s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain();
      Object.assign(s, { buffer: noise, loop: true });
      f.type = type; f.frequency.value = frequency; f.Q.value = q; g.gain.value = 0;
      s.connect(f).connect(g).connect(this.out);
      s.start();
      return { g, f };
    };
    this.skid = hiss('bandpass', 1900, 5);
    this.stones = hiss('bandpass', 620, .7);
    this.wind = hiss('lowpass', 500, .3);
    this.mine = this.engine();
    this.theirs = this.engine();
  }

  engine() {
    const c = this.ctx, g = c.createGain(), f = c.createBiquadFilter();
    f.type = 'lowpass'; f.Q.value = 1.5; g.gain.value = 0;
    const voices = [['sawtooth', .5, .5], ['square', 1, .22], ['sawtooth', 2.01, .12]].map(([type, ratio, level]) => {
      const o = c.createOscillator(), l = c.createGain();
      o.type = type; l.gain.value = level;
      o.connect(l).connect(f);
      o.start();
      return { o, ratio };
    });
    f.connect(g).connect(this.out);
    return { voices, f, g };
  }

  run(engine, rpm, power, level) {
    const now = this.ctx.currentTime, hz = 28 + rpm / 42;
    for (const { o, ratio } of engine.voices) o.frequency.setTargetAtTime(hz * ratio, now, .025);
    engine.f.frequency.setTargetAtTime(350 + rpm * .16 + power * 900, now, .04);
    engine.g.gain.setTargetAtTime(level * (.45 + power * .55), now, .05);
  }

  /** Call every picture. near is the closest rival and how far away it is. */
  update(car, near, far) {
    if (!this.ctx) return;
    const now = this.ctx.currentTime, set = (x, v) => x.g.gain.setTargetAtTime(v, now, .06);
    const fast = Math.min(car.speed / 45, 1), slide = Math.min(Math.abs(car.model.slide) / 5000, 1) * Math.min(car.speed / 8, 1), loose = car.surface[2] >= 2 && car.surface[2] <= 7;
    this.run(this.mine, car.model.rpm, car.gas, .2);
    this.run(this.theirs, near.model.rpm * 1.06, near.gas, .16 * Math.max(0, 1 - far / 45) ** 2);
    const ground = car.airborne ? 0 : 1;
    set(this.skid, loose ? 0 : ground * (slide * .3 + (car.brake > .5 ? fast * .12 : 0)));
    set(this.stones, loose ? ground * (fast * .3 + slide * .35) : 0);
    set(this.wind, fast * fast * .16);
  }

  beep(hz, seconds) {
    if (!this.ctx) return;
    const c = this.ctx, o = c.createOscillator(), g = c.createGain(), now = c.currentTime;
    o.type = 'square'; o.frequency.value = hz;
    g.gain.setValueAtTime(.16, now);
    g.gain.exponentialRampToValueAtTime(.001, now + seconds);
    o.connect(g).connect(this.out);
    o.start(now); o.stop(now + seconds);
  }

  bump(hard) {
    if (!this.ctx) return;
    const c = this.ctx, o = c.createOscillator(), g = c.createGain(), now = c.currentTime;
    o.frequency.setValueAtTime(130, now);
    o.frequency.exponentialRampToValueAtTime(40, now + .14);
    g.gain.setValueAtTime(Math.min(hard, 1) * .9, now);
    g.gain.exponentialRampToValueAtTime(.001, now + .18);
    o.connect(g).connect(this.out);
    o.start(now); o.stop(now + .2);
  }

  mute(on) {
    this.muted = on;
    if (this.ctx) this.out.gain.setTargetAtTime(on ? 0 : .5, this.ctx.currentTime, .03);
  }

  rest() { if (this.ctx) for (const x of [this.mine, this.theirs, this.skid, this.stones, this.wind]) x.g.gain.setTargetAtTime(0, this.ctx.currentTime, .1); }
}
