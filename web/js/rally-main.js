// The time rally page: loading, the menu, the clock that drives the game, one or two pictures, and what you read on them.
import { PerspectiveCamera, TextureLoader, Vector3 } from '../lib/three.module.js';
import { radians } from './car.js';
import { clamp, makeTrack } from './race.js';
import { Rally, makePlan, ramp } from './rally.js';
import { buildCourse, dropCourse } from './course.js';
import { View } from './view.js';
import { Controls } from './controls.js';
import { CarCamera } from './camera.js';
import { Rumble } from './rumble.js';
import { Sound } from './sound.js';
import { Announcer, LINES } from './announcer.js';

const $ = (s, on = document) => on.querySelector(s), body = document.body, url = new URLSearchParams(location.search);
const remember = (key, value) => { try { if (value === undefined) return localStorage.getItem(key); localStorage.setItem(key, value); } catch { return null; } };
const fail = text => { body.className = 'loading'; $('#load p').textContent = text; $('#bar').hidden = true; };
const number = n => Math.floor(n).toLocaleString('en-US');

const SLOW = ['tabi', 'dachs', 'bubbi', 'pronghorn', 'hibari', 'coyote', 'tabi', 'dachs', 'bubbi', 'pronghorn'], FAST = ['vantir_s4', 'suzaku'];
const WHO = [{ name: 'Player 1', model: 'kestrel_rs', driver: 'driver', color: '#ffc93c' }, { name: 'Player 2', model: 'falcata', driver: 'driver', color: '#35d0ff' }];
const MODELS = [...new Set([...WHO.map(w => w.model), ...SLOW, ...FAST])];

/** Fetches every file and moves the loading bar by the bytes that arrive. */
async function fetchAll() {
  let got = 0;
  const all = BYTES;
  const take = async path => {
    const r = await fetch(path);
    if (!r.ok) throw Error(`${path}: ${r.status}`);
    const reader = r.body.getReader(), parts = [];
    for (let p; !(p = await reader.read()).done;) {
      parts.push(p.value);
      got += p.value.length;
      $('#bar i').style.width = `${Math.min(got / all, 1) * 100}%`;
    }
    return new Blob(parts).arrayBuffer();
  };
  const group = async (names, path) => Object.fromEntries(await Promise.all(names.map(async n => [n, await take(path(n))])));
  const [level, models, sounds] = await Promise.all([take('data/level.json'), group(['level', 'plants', 'driver', ...MODELS], n => `data/${n}.glb`), group(LINES, n => `sounds/${n}.mp3`)]);
  return [JSON.parse(new TextDecoder().decode(level)), models, sounds];
}

/** One player's part of the screen: a camera, and everything written on top of it. */
class Half {
  constructor(game, player, seat) {
    this.game = game;
    this.player = player;
    this.camera = new PerspectiveCamera(65, 1, .2, 3000);
    this.focus = new Vector3();
    this.chase = new CarCamera(player.car, seat);
    this.rumble = new Rumble();
    this.root = $('#half').content.firstElementChild.cloneNode(true);
    $('#halves').append(this.root);
    this.el = Object.fromEntries(['score', 'combo', 'news', 'clock', 'next', 'note', 'warning', 'mirror', 'middle', 'card'].map(k => [k, $('.' + k, this.root)]));
    this.fill = $('.bar i', this.root);
    this.speed = $('.speed b', this.root);
    this.glass = this.el.mirror.getContext('2d');
    Object.assign(this, { noteAge: 9, warningAge: 9, warned: '', after: 0, seconds: 0, combo: 1 });
  }

  hear({ what, text, points }) {
    if (['count', 'finished', 'timeUp'].includes(what)) {
      const m = this.el.middle;
      m.textContent = text;
      m.className = 'middle' + (what === 'count' ? '' : ' word');
      void m.offsetWidth;
      m.classList.add('pop');
    } else if (what === 'call') { this.el.note.textContent = text; this.noteAge = 0; }
    else if (what === 'crash' || what === 'fastCar') { this.warned = text; this.warningAge = 0; }
    const color = { bonus: 'good', stolen: 'sun', checkpoint: 'sun', comboLost: 'bad', missed: 'quiet' }[what];
    if (!color) return;
    const li = document.createElement('li');
    li.className = color;
    li.textContent = points ? `${text} +${number(points)}` : text;
    li.onanimationend = () => li.remove();
    this.el.news.prepend(li);
    while (this.el.news.children.length > 5) this.el.news.lastChild.remove();
  }

  look(t, waited) {
    const { player: p, camera, focus } = this, { car } = p, two = this.game.rally.players.length === 2, narrow = camera.aspect < 1;
    focus.lerpVectors(car.before, car.at, t);
    const over = p.finished || p.timeUp, wide = narrow ? 82 : two ? 52 : undefined;
    this.hides = !over && this.chase.hides;
    if (!over) { this.chase.place(camera, t, wide, narrow ? 70 : two ? 42 : undefined); return; }
    const grid = this.game.rally.state === 'grid';
    // Behind the way the car travels, not the way it points, so a slide shows.
    const h = radians(car.model.heading - (over ? 0 : car.model.turn * (1 - t))) - (over ? this.after * .3 : 0) - (grid ? Math.sin(waited * .3) * .25 : 0), back = over ? 7 : 6.2;
    camera.position.set(focus.x - Math.sin(h) * back, focus.y + 2.4, focus.z + Math.cos(h) * back);
    camera.fov = narrow ? 82 : two ? 52 : 65;
    camera.updateProjectionMatrix();
    camera.lookAt(focus.x, focus.y + 1.1, focus.z);
  }

  show(delta) {
    const { player: p, el, game } = this, { rally } = game, { plan, road } = rally, over = p.finished || p.timeUp;
    this.noteAge += delta;
    this.warningAge += delta;
    if (over) {
      this.root.classList.add('done');
      this.after += delta;
      if (this.after > 1.1 && (this.cardAge = (this.cardAge ?? 1) + delta) > .5) { this.cardAge = 0; this.results(); }
      return;
    }
    const text = (e, v) => { if (e.textContent !== v) e.textContent = v; };
    text(el.score, number(p.score.total));
    if (p.score.combo !== this.combo) {
      text(el.combo, p.score.combo > 1 ? 'x' + p.score.combo : '');
      el.combo.classList.remove('up');
      if (p.score.combo > this.combo) { void el.combo.offsetWidth; el.combo.classList.add('up'); }
      this.combo = p.score.combo;
    }
    const low = p.clock < 5.95 && rally.state === 'running', seconds = Math.ceil(p.clock);
    if (low && seconds !== this.seconds && seconds > 0 && seconds <= 5) game.announcer.effect('tick');
    this.seconds = seconds;
    text(el.clock, (Math.floor(p.clock * 10) / 10).toFixed(1));
    el.clock.classList.toggle('low', low);
    text(this.speed, String(Math.round(p.car.speed * 3.6)));
    const from = p.checkpoint ? plan.checkpoints[p.checkpoint - 1] : road.start, last = p.checkpoint >= plan.checkpoints.length, to = last ? road.finish : plan.checkpoints[p.checkpoint];
    this.fill.style.width = `${clamp((p.distance - from) / (to - from), 0, 1) * 100}%`;
    text(el.next, `${last ? 'Finish' : `Checkpoint ${p.checkpoint + 1}`} in ${Math.max(Math.round(to - p.distance), 0)} m`);
    el.note.style.opacity = this.noteAge < 2.5 ? 1 : 0;
    // Only one warning at a time, the most urgent one.
    const near = p.behind !== null && p.behind < 38;
    text(el.warning, p.wrongWay ? 'Wrong way' : p.blocking ? 'Give way' : p.trap >= 0 ? `Stay above ${plan.traps[p.trap].kmh}` : near ? 'Check behind' : this.warningAge < 1.8 ? this.warned : '');
    el.warning.classList.toggle('now', p.wrongWay || p.blocking);
    el.mirror.classList.toggle('on', p.behind !== null);
    el.mirror.classList.toggle('now', p.blocking);
  }

  results() {
    const { player: p, game } = this, { rally } = game, other = rally.players.find(o => o !== p), over = rally.state === 'over', mine = Math.floor(p.score.total), theirs = other && Math.floor(other.score.total);
    const won = other && over && mine > theirs, count = b => p.score.counts[b] ?? 0;
    const title = !other || !over ? p.finished ? 'Finished!' : 'Time up' : won ? 'You win!' : mine === theirs ? 'A tie!' : `${other.name} wins`;
    const note = other ? over ? '' : `${other.name} is still driving` : mine > game.best ? game.best ? 'New best score!' : 'First score on this level' : `Your best is ${number(game.best)}`;
    const rows = [['Overtakes', count('overtake')], ['Drifts', count('drift')], ['Jumps', count('jump')], ['Give ways', count('giveWay')], ['Speed bonuses', count('speed')], ['Speed traps', count('speedTrap')], ['Best combo', 'x' + p.score.best], ['Time left', p.finished ? p.clock.toFixed(1) + ' s' : 'None']];
    this.el.card.innerHTML = `<h2>${title}</h2><div class="sum">${number(mine)}</div><p>${note}</p><dl>${rows.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl>`;
    this.el.card.classList.add('on');
  }
}

async function main() {
  const [[data, files, sounds], sky] = await Promise.all([fetchAll(), new TextureLoader().loadAsync('data/sky.jpg'), document.fonts.load('800 72px "Barlow Condensed"')]);
  $('#load p').textContent = 'Lining up the cars';
  await new Promise(r => setTimeout(r, 30));
  let view;
  try { view = new View($('#view')); } catch { return fail('This browser cannot show 3D graphics (WebGL 2). Try another browser or device.'); }
  await view.load(data, files, sky);
  const track = makeTrack(data), controls = new Controls($('#pad')), sound = new Sound(), announcer = new Announcer(sound, sounds);
  const pick = (value, allowed, otherwise) => allowed.includes(value) ? value : otherwise;
  let difficulty = pick(remember('rally-level'), ['Easy', 'Medium', 'Hard'], 'Medium'), players = pick(+remember('rally-players'), [1, 2], 1);
  let halves = [], course, waited = 0, over = 0, paused = false;
  const game = { announcer, best: 0, rally: null };
  const bestKey = () => 'rally-best-' + difficulty;
  // The ramps are in the same places at every difficulty, so they go into the ground once.
  for (const at of makePlan(track, data.checkpoints, 'Medium').jumps) track.world.addGround(ramp(track.road, at));

  function setUp() {
    const plan = makePlan(track, data.checkpoints, difficulty), slow = SLOW.map(model => ({ name: 'Traffic', model, driver: 'driver' })), fast = FAST.map(model => ({ name: 'Fast car', model, driver: 'driver' }));
    const rally = game.rally = new Rally(track, plan, players === 2 ? [0, 1].map(i => car => controls.drive(car, i)) : [car => controls.drive(car)], { players: players === 2 ? WHO : [{ ...WHO[0], name: 'You' }], slow, fast });
    for (const h of halves) h.root.remove();
    halves = rally.players.map((p, i) => new Half(game, p, remember('rally-seat-' + i) === '1'));
    $('#halves').classList.toggle('two', players === 2);
    rally.tell = (who, what) => {
      for (const h of halves) if (!who || h.player === who) h.hear(what);
      announcer.hear(what);
    };
    if (course) dropCourse(course);
    view.scene.add(course = buildCourse(track.road, plan));
    view.lineUp(rally.cars);
    over = 0;
    sound.rest();
    body.classList.remove('driving', 'done', 'over');
    body.classList.toggle('duo', players === 2);
    for (const b of document.querySelectorAll('[data-level]')) b.setAttribute('aria-pressed', b.dataset.level === difficulty);
    for (const b of document.querySelectorAll('[data-players]')) b.setAttribute('aria-pressed', +b.dataset.players === players);
    game.best = +remember(bestKey()) || 0;
    $('#best').textContent = players === 2 ? 'Highest score wins. Bump the other player from behind to steal their combo.' : game.best ? `Your best on ${difficulty}: ${number(game.best)}` : `No score on ${difficulty} yet`;
  }

  function begin() {
    if (game.rally.state !== 'grid') return;
    sound.start();
    announcer.start();
    document.activeElement?.blur();
    self.focus();
    body.classList.add('driving');
    game.rally.begin();
  }

  function finish() {
    body.classList.add('over');
    if (players === 2) return;
    const score = Math.floor(game.rally.players[0].score.total);
    if (score > game.best) remember(bestKey(), score);
  }

  // ------------------------------------------------------------ pictures
  const mirror = new PerspectiveCamera(26, 3.5, .2, 3000);
  let frames = 0;
  function drawMirror(h, t) {
    const { player: p, glass } = h, { car } = p, r = view.renderer, [w, tall] = [210, 60], a = radians(car.model.heading);
    mirror.position.copy(h.focus).add(new Vector3(-Math.sin(a) * 1.6, 1.9, Math.cos(a) * 1.6));
    // Along the road rather than straight back, so that the fast car stays in the picture in bends.
    const to = track.road.at(Math.max(p.distance - 25, 0), p.side * .5).at;
    mirror.lookAt(to.x, to.y + .8, to.z);
    r.setViewport(0, 0, w, tall);
    r.setScissor(0, 0, w, tall);
    view.hidden = null;
    view.aim(mirror, t, 0, h.focus);
    r.shadowMap.autoUpdate = false;
    r.render(view.scene, mirror);
    r.shadowMap.autoUpdate = true;
    const k = r.getPixelRatio(), c = r.domElement;
    glass.drawImage(c, 0, c.height - tall * k, w * k, tall * k, 0, 0, 420, 120);
  }

  function draw(t, delta) {
    const { rally } = game, r = view.renderer, W = innerWidth, H = innerHeight, tall = halves.length === 2 ? (H - 4) / 2 : H;
    waited += delta;
    frames++;
    r.setScissorTest(true);
    for (const [i, h] of halves.entries()) {
      h.camera.aspect = W / tall;
      h.look(t, waited);
      if (h.player.behind !== null && (frames + i) % 2 === 0) drawMirror(h, t);
    }
    halves.forEach((h, i) => {
      const y = H - tall - i * (tall + 4);
      r.setViewport(0, y, W, tall);
      r.setScissor(0, y, W, tall);
      view.hidden = h.hides ? h.player : null;
      view.aim(h.camera, t, i ? 0 : delta, h.focus);
      r.render(view.scene, h.camera);
    });
    if (rally.state === 'grid') return;
    for (const h of halves) h.show(delta);
    const me = rally.players[0], near = rally.entrants.filter(e => e !== me).map(e => [e.car, e.car.at.distanceTo(me.car.at)]).sort((a, b) => a[1] - b[1])[0];
    if (players === 2) sound.update(me.car, rally.players[1].car, 0);      // both engines, as both are on the screen
    else sound.update(me.car, ...(near ?? [me.car, 99]));
    if (rally.state !== 'over') return;
    if (!over) finish();
    over += delta;
    if (over > 1.5) body.classList.add('done');
  }

  // ------------------------------------------------------------ the loop
  let last = performance.now(), left = 0, slow = 0, count = 0;
  const touched = new Map();
  function tick() {
    game.rally.step();
    for (const [i, h] of halves.entries()) {
      h.chase.step();
      if (game.rally.state === 'running' && !h.player.finished && !h.player.timeUp) h.rumble.step(h.player.car, controls.gamepad(players === 2 ? i : null), i === 0 && body.classList.contains('touch'));
    }
    sound.step(game.rally.players[0].car);
    for (const p of game.rally.players) {
      const hit = Math.max(p.car.contact ? p.car.contact.length() * 3 + .25 : 0, p.car.wallPush > .02 ? p.car.wallPush * 4 : 0), ago = (touched.get(p) ?? 9) + 1 / 60;
      if (hit && ago > .5) sound.bump(hit);
      touched.set(p, hit ? 0 : ago);
    }
  }
  function frame(now) {
    requestAnimationFrame(frame);
    const delta = Math.min((now - last) / 1000, .1);
    last = now;
    if (paused) return;
    left += delta;
    for (; left >= 1 / 60; left -= 1 / 60) tick();
    draw(left * 60, delta);
    // Too slow for this device? Draw fewer pixels.
    slow += delta; count++;
    if (count === 90) {
      if (slow / count > 1 / 40 && view.quality > .6) { view.quality = Math.max(view.quality * .75, .6); view.resize(); }
      slow = count = 0;
    }
  }

  // ------------------------------------------------------------ buttons, keys and gamepads
  const choose = d => { difficulty = d; remember('rally-level', d); setUp(); };
  const invite = n => { players = n; remember('rally-players', n); setUp(); };
  const back = i => game.rally.rescue(game.rally.players[i]);
  const swap = i => { const c = halves[i].chase; c.inCar = !c.inCar; remember('rally-seat-' + i, c.inCar ? 1 : 0); };
  const mute = () => { sound.mute(!sound.muted); $('#mute').textContent = sound.muted ? 'Sound off' : 'Sound on'; remember('rally-muted', sound.muted ? 1 : 0); };
  for (const b of document.querySelectorAll('[data-level]')) b.onclick = () => choose(b.dataset.level);
  for (const b of document.querySelectorAll('[data-players]')) b.onclick = () => invite(+b.dataset.players);
  $('#go').onclick = begin;
  $('#next').onclick = $('#again').onclick = e => { setUp(); e.currentTarget.blur(); };
  $('#back').onclick = e => { back(0); e.currentTarget.blur(); };
  $('#seat').onclick = e => { swap(0); e.currentTarget.blur(); };
  $('#mute').onclick = e => { mute(); e.currentTarget.blur(); };
  if (remember('rally-muted') === '1') mute();
  addEventListener('keydown', e => {
    if (e.repeat || e.ctrlKey || e.metaKey) return;
    const grid = game.rally.state === 'grid', step = { ArrowRight: 1, KeyD: 1, ArrowLeft: -1, KeyA: -1 }[e.code], other = ['ArrowUp', 'ArrowDown', 'KeyW', 'KeyS'].includes(e.code);
    if (grid && step) { const all = ['Easy', 'Medium', 'Hard']; choose(all[(all.indexOf(difficulty) + step + 3) % 3]); }
    else if (grid && other) invite(3 - players);
    else if (e.code === 'Enter' && !e.target.closest?.('button')) { if (grid) begin(); else if (over > 1.5) setUp(); }
    else if (e.code === 'KeyC') swap(0);
    else if (e.code === 'Comma' && players === 2) swap(1);
    else if (e.code === 'KeyR') back(0);
    else if (e.code === 'Period' && players === 2) back(1);
    else if (e.code === 'Escape') setUp();
    else if (e.code === 'KeyM') mute();
  });
  // On a gamepad, A starts, Y goes back on the road and the view button changes the view.
  const held = [{}, {}];
  function pads() {
    for (const i of [0, 1]) {
      const b = controls.gamepad(i)?.buttons, now = { a: !!b?.[0]?.pressed, y: !!b?.[3]?.pressed, view: !!b?.[8]?.pressed };
      if (now.a && !held[i].a) { if (game.rally.state === 'grid') begin(); else if (over > 1.5) setUp(); }
      if (now.view && !held[i].view && i < players) swap(i);
      if (now.y && !held[i].y && i < players) back(i);
      held[i] = now;
    }
  }
  setInterval(pads, 50);
  document.addEventListener('visibilitychange', () => { paused = document.hidden; if (paused) sound.rest(); });

  setUp();
  halves[0].look(1, 0);
  await view.renderer.compileAsync(view.scene, halves[0].camera);
  body.classList.remove('loading');
  if (url.has('test')) self.game = { get rally() { return game.rally; }, get halves() { return halves; }, track, announcer, view, tick, draw, setUp, begin };      // for tests/rally-play.mjs, which runs the clock itself
  else requestAnimationFrame(t => { last = t; frame(t); });
}

main().catch(e => { console.error(e); fail('The game could not load. Reload the page to try again.'); });
