// Keyboard, gamepad and touch, all feeding the same four controls. The arrow keys work as well as WASD.
// With two players, the first has WASD and Space and the second has the arrows and the slash key.
const KEYS = { KeyA: 'left', ArrowLeft: 'left', KeyD: 'right', ArrowRight: 'right', KeyW: 'gas', ArrowUp: 'gas', KeyS: 'brake', ArrowDown: 'brake', Space: 'hand', Slash: 'hand' };
const HALVES = [['KeyA', 'KeyD', 'KeyW', 'KeyS', 'Space'], ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Slash']];
const clamp = (x, a, b) => Math.min(Math.max(x, a), b);

export class Controls {
  constructor(pad) {
    this.held = new Set();
    this.touch = { steer: 0, gas: 0, brake: 0, hand: 0 };
    this.steer = [0, 0];
    addEventListener('keydown', e => {
      if (!KEYS[e.code] || e.target.closest?.('button') && e.code === 'Space') return;
      this.held.add(e.code);
      e.preventDefault();
    });
    addEventListener('keyup', e => this.held.delete(e.code));
    addEventListener('blur', () => this.held.clear());
    addEventListener('touchstart', () => document.body.classList.add('touch'), { once: true, passive: true });
    if (matchMedia('(pointer: coarse)').matches) document.body.classList.add('touch');

    // The steering thumb drags sideways from wherever it lands.
    const wheel = pad.querySelector('#wheel'), knob = wheel.querySelector('i');
    let from = null;
    const turn = e => {
      if (from === null) return;
      this.touch.steer = clamp((e.clientX - from) / 62, -1, 1);
      knob.style.transform = `translateX(${this.touch.steer * 46}px)`;
    };
    wheel.addEventListener('pointerdown', e => { from = e.clientX; wheel.setPointerCapture(e.pointerId); e.preventDefault(); });
    wheel.addEventListener('pointermove', turn);
    for (const end of ['pointerup', 'pointercancel']) wheel.addEventListener(end, () => { from = null; this.touch.steer = 0; knob.style.transform = ''; });
    for (const b of pad.querySelectorAll('[data-pedal]')) {
      const set = on => e => { this.touch[b.dataset.pedal] = on; b.classList.toggle('on', !!on); e.preventDefault(); };
      b.addEventListener('pointerdown', e => { b.setPointerCapture(e.pointerId); set(1)(e); });
      for (const end of ['pointerup', 'pointercancel']) b.addEventListener(end, set(0));
    }
    pad.addEventListener('contextmenu', e => e.preventDefault());
  }

  gamepad(who) {
    try { return [...(navigator.getGamepads?.() ?? [])].filter(g => g?.connected)[who ?? 0]; } catch { return null; }
  }

  /** One tick. who is 0 or 1 with two players, and null for a player who has all the keys. */
  drive(car, who = null) {
    const h = new Set([...this.held].filter(k => who === null ? k !== 'Slash' : HALVES[who].includes(k)).map(k => KEYS[k]));
    const t = this.touch, g = this.gamepad(who), i = who ?? 0, stick = g?.axes[0] ?? 0;
    const want = clamp((h.has('right') ? 1 : 0) - (h.has('left') ? 1 : 0) + t.steer + (Math.abs(stick) > .1 ? stick : 0), -1, 1);
    this.steer[i] += clamp(want - this.steer[i], -5 / 60, 5 / 60);
    car.steer = this.steer[i];
    car.gas = clamp((h.has('gas') ? 1 : 0) + t.gas + (g?.buttons[7]?.value ?? 0), 0, 1);
    car.brake = clamp((h.has('brake') ? 1 : 0) + t.brake + (g?.buttons[6]?.value ?? 0), 0, 1);
    car.handbrake = h.has('hand') || !!t.hand || !!g?.buttons[0]?.pressed;
  }
}
