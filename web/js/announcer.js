// Says and plays what happens, as Announcer.cs does. One line at a time: an urgent one cuts in, and others wait a moment.
export const LINES = ['ready', 'go', 'time_extended', 'overtake', 'jump', 'good_jump', 'nice_jump', 'speed_bonus', 'amazing_speed', 'speed_trap', 'nice_drift',
  'fast_car', 'check_behind', 'give_way', 'give_way_bonus', 'wrong_way', 'are_you_okay', 'finish', 'game_over',
  'fx_bonus', 'fx_checkpoint', 'fx_combo_lost', 'fx_tick', 'fx_time_up', 'fx_horn'];
const EFFECT = { count: 'tick', bonus: 'bonus', stolen: 'bonus', comboLost: 'combo_lost', checkpoint: 'checkpoint', finished: 'checkpoint', timeUp: 'time_up', giveWay: 'horn' };
const WEIGHT = { finished: 4, timeUp: 4, count: 4, checkpoint: 3, fastCar: 3, checkBehind: 3, giveWay: 3, wrongWay: 2, crash: 2 };

export class Announcer {
  constructor(sound, files) { Object.assign(this, { sound, files, clips: {}, voice: null, weight: 0, next: null }); }

  /** Call from a click or key, after sound.start(). */
  start() {
    const { ctx } = this.sound;
    if (!ctx || this.ready) return;
    this.ready = true;
    for (const [name, data] of Object.entries(this.files)) ctx.decodeAudioData(data.slice(0)).then(c => { this.clips[name] = c; }, () => {});
  }

  play(name, level) {
    const { ctx, out } = this.sound, clip = this.clips[name];
    if (!ctx || !clip) return null;
    const s = ctx.createBufferSource(), g = ctx.createGain();
    s.buffer = clip;
    g.gain.value = level;
    s.connect(g).connect(out);
    s.start();
    return s;
  }

  effect(name) { this.play('fx_' + name, 1); }

  hear({ what, line }) {
    if (EFFECT[what]) this.effect(EFFECT[what]);
    if (!line) return;
    const weight = WEIGHT[what] ?? 1;
    if (!this.voice || weight > this.weight) this.say(line, weight);
    else if (weight > 1 || line !== 'overtake') this.next = { line, until: performance.now() + 1200 };
  }

  say(line, weight) {
    this.voice?.stop();
    const voice = this.voice = this.play(line, 2.2);
    this.weight = weight;
    this.next = null;
    if (voice) voice.onended = () => {
      if (this.voice !== voice) return;
      this.voice = null;
      if (this.next && performance.now() < this.next.until) this.say(this.next.line, 1);
    };
  }
}
