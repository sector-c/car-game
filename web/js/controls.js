// Keyboard, gamepad and touch, all feeding the same four controls. The arrow keys work as well as WASD.
const KEYS = { KeyA: 'left', ArrowLeft: 'left', KeyD: 'right', ArrowRight: 'right', KeyW: 'gas', ArrowUp: 'gas', KeyS: 'brake', ArrowDown: 'brake', Space: 'hand' };
const clamp = (x, a, b) => Math.min(Math.max(x, a), b);

export class Controls {
  constructor(pad) {
    this.held = new Set();
    this.touch = { steer: 0, gas: 0, brake: 0, hand: 0 };
    this.steer = 0;
    addEventListener('keydown', e => {
      if (!KEYS[e.code] || e.target.closest?.('button') && e.code === 'Space') return;
      this.held.add(KEYS[e.code]);
      e.preventDefault();
    });
    addEventListener('keyup', e => this.held.delete(KEYS[e.code]));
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

  gamepad() {
    try { return [...(navigator.getGamepads?.() ?? [])].find(g => g?.connected); } catch { return null; }
  }

  /** One tick. */
  drive(car) {
    const h = this.held, t = this.touch, g = this.gamepad(), stick = g?.axes[0] ?? 0;
    const want = clamp((h.has('right') ? 1 : 0) - (h.has('left') ? 1 : 0) + t.steer + (Math.abs(stick) > .1 ? stick : 0), -1, 1);
    this.steer += clamp(want - this.steer, -5 / 60, 5 / 60);
    car.steer = this.steer;
    car.gas = clamp((h.has('gas') ? 1 : 0) + t.gas + (g?.buttons[7]?.value ?? 0), 0, 1);
    car.brake = clamp((h.has('brake') ? 1 : 0) + t.brake + (g?.buttons[6]?.value ?? 0), 0, 1);
    car.handbrake = h.has('hand') || !!t.hand || !!g?.buttons[0]?.pressed;
  }
}
