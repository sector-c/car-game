// The game itself: loading, the menu, the clock that drives the race, the cameras and what you read on screen.
import { TextureLoader, Vector3 } from '../lib/three.module.js';
import { radians } from './car.js';
import { Race, RIVALS, makeTrack } from './race.js';
import { View } from './view.js';
import { Controls } from './controls.js';
import { Sound } from './sound.js';
import { CarCamera } from './camera.js';
import { Rumble } from './rumble.js';

const $ = s => document.querySelector(s), body = document.body, url = new URLSearchParams(location.search);
const remember = (key, value) => { try { if (value === undefined) return localStorage.getItem(key); localStorage.setItem(key, value); } catch { return null; } };
const clock = s => `${Math.floor(s / 60)}:${(Math.floor(s * 100) / 100 % 60).toFixed(2).padStart(5, '0')}`;
const ordinal = n => ['', '1st', '2nd', '3rd'][n] ?? n + 'th';
const fail = text => { body.className = 'loading'; $('#load p').textContent = text; $('#bar').hidden = true; };

const FILES = ['level', 'plants', 'kestrel_rs', 'driver', ...RIVALS.flatMap(r => [r.car, r.driver])];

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
    return new Blob(parts);
  };
  const [level, ...models] = await Promise.all([take('data/level.json'), ...FILES.map(f => take(`data/${f}.glb`))]);
  return [JSON.parse(await level.text()), Object.fromEntries(await Promise.all(FILES.map(async (f, i) => [f, await models[i].arrayBuffer()])))];
}

async function main() {
  const [[data, files], sky] = await Promise.all([fetchAll(), new TextureLoader().loadAsync('data/sky.jpg'), document.fonts.load('800 72px "Barlow Condensed"')]);
  $('#load p').textContent = 'Lining up the cars';
  await new Promise(r => setTimeout(r, 30));
  let view;
  try { view = new View($('#view')); } catch { return fail('This browser cannot show 3D graphics (WebGL 2). Try another browser or device.'); }
  await view.load(data, files, sky);
  const track = makeTrack(data), road = track.road, controls = new Controls($('#pad')), sound = new Sound();
  let race, difficulty = remember('cedar-level') ?? 'Medium', finished = 0, waited = 0, callAge = 9, paused = false, chase;
  const rumble = new Rumble();
  if (!['Easy', 'Medium', 'Hard'].includes(difficulty)) difficulty = 'Medium';
  let style = remember('cedar-style') === 'arcade' ? 'arcade' : 'racing';
  const ABOUT = { racing: 'They start beside you, fight for the line and overtake.', arcade: 'They start down the road and never move over. Catch them all before the finish.' };
  const bestKey = () => 'cedar-best-' + (style === 'arcade' ? 'arcade-' : '') + difficulty;

  function setUp() {
    race = new Race(track, difficulty, car => controls.drive(car), { style });
    race.on = { count: n => {
      const m = $('#middle');
      m.textContent = n || 'GO!';
      m.classList.remove('pop'); void m.offsetWidth; m.classList.add('pop');
      sound.beep(n ? 520 : 1040, n ? .18 : .5);
    }, call: n => { $('#call').textContent = (n.into ? 'into ' : '') + n.call; callAge = 0; }, finish: e => { if (e === race.you) finish(); } };
    view.lineUp(race.entrants);
    chase = new CarCamera(race.you.car, remember('cedar-seat') === '1');
    finished = waited = 0;
    callAge = 9;
    sound.rest();
    body.classList.remove('driving', 'done');
    for (const b of document.querySelectorAll('[data-level]')) b.setAttribute('aria-pressed', b.dataset.level === difficulty);
    for (const b of document.querySelectorAll('[data-style]')) b.setAttribute('aria-pressed', b.dataset.style === style);
    $('#about').textContent = ABOUT[style];
    const best = +remember(bestKey());
    $('#best').textContent = best ? `Your best on ${difficulty}: ${clock(best)}` : `No best time on ${difficulty} yet`;
  }

  function begin() {
    if (race.state !== 'grid') return;
    sound.start();
    document.activeElement?.blur();
    self.focus();
    body.classList.add('driving');
    race.begin();
  }

  function finish() {
    body.classList.replace('driving', 'done');
    const key = bestKey(), best = +remember(key), { time, position } = race.you;
    if (!best || time < best) remember(key, time);
    $('#results h2').textContent = position === 1 ? 'You win!' : `${ordinal(position)} place`;
    $('#record').textContent = !best ? `First time on ${difficulty}` : time < best ? `New best on ${difficulty}, by ${(best - time).toFixed(2)} s` : `Your best on ${difficulty}: ${clock(best)}`;
  }

  const rows = race => race.order.map(e => [e, e === race.you ? 'you' : '']);
  let shown = '';
  function results() {
    const key = race.order.map(e => e.name + e.time).join();
    if (key === shown) return;
    shown = key;
    const first = race.order[0].time;
    $('#results tbody').innerHTML = rows(race).map(([e, c]) => `<tr class="${c}"><td>${e.position}</td><td>${e.name}</td><td>${e.time === null ? 'Driving' : clock(e.time)}</td><td>${e.time === null || e.position === 1 ? '' : '+' + (e.time - first).toFixed(2)}</td></tr>`).join('');
  }

  let hudAge = 1;
  function hud(delta) {
    $('#call').style.opacity = (callAge += delta) < 2.5 ? 1 : 0;
    if ((hudAge += delta) < .05) return;              // twenty times a second is plenty to read
    hudAge = 0;
    const you = race.you;
    $('#place b').textContent = you.position;
    $('#clock').textContent = clock(race.time);
    $('#speed b').textContent = Math.round(you.car.speed * 3.6);
    $('#order').innerHTML = rows(race).map(([e, c]) => {
      const m = you.distance - e.distance, s = m / Math.max((m > 0 ? you : e).car.speed, 10);
      return `<li class="${c}"><span>${e.position}</span><span>${e.name}</span><span>${e === you || race.time < 2 ? '' : e.time !== null ? 'Finished' : (s > 0 ? '+' : '') + s.toFixed(1)}</span></li>`;
    }).join('');
  }

  // ------------------------------------------------------------ cameras, as in RaceDemo.cs
  const eye = view.camera, at = new Vector3(), aim = new Vector3();
  function look(t) {
    const car = race.you.car;
    at.lerpVectors(car.before, car.at, t);
    const narrow = innerWidth < innerHeight;
    if (race.state !== 'grid' && !finished) {
      view.hidden = chase.hides ? race.you : null;
      chase.place(eye, t, narrow ? 82 : undefined, narrow ? 70 : undefined);
      return;
    }
    view.hidden = null;
    if (race.state === 'grid') {
      eye.position.copy(road.at(21.5, .2 + Math.sin(waited * .35) * .8).at).y += 2.3;
      aim.copy(road.at(8).at).y -= narrow ? 1.6 : .6;
    } else {
      const h = radians(car.model.heading) - finished * .3;
      eye.position.set(at.x - Math.sin(h) * 7, at.y + 2.2, at.z + Math.cos(h) * 7);
      aim.copy(at).y += .8;
    }
    eye.fov = narrow ? 82 : race.state === 'grid' ? 48 : 65;
    eye.updateProjectionMatrix();
    eye.lookAt(aim);
  }

  // ------------------------------------------------------------ the loop
  let last = performance.now(), left = 0, slow = 0, count = 0, touched = 9, hitWall = 9;
  function tick() {
    race.step();
    const car = race.you.car;
    chase.step();
    sound.step(car);
    if (race.state !== 'grid' && !finished) rumble.step(car, controls.gamepad(), document.body.classList.contains('touch'));
    touched += 1 / 60; hitWall += 1 / 60;
    if (car.contact) { if (touched > .5) sound.bump(car.contact.length() * 3 + .25); touched = 0; }
    if (car.wallPush > .02) { if (hitWall > .4) sound.bump(car.wallPush * 4); hitWall = 0; }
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
  function draw(t, delta) {
    waited += delta;
    if (race.you.time !== null) { finished += delta; results(); }
    look(t);
    view.draw(t, delta, at);
    if (body.classList.contains('driving')) hud(delta);
    if (race.state !== 'grid') {
      const near = race.entrants.filter(e => e !== race.you).map(e => [e.car, e.car.at.distanceTo(at)]).sort((a, b) => a[1] - b[1])[0];
      sound.update(race.you.car, ...near);
    }
  }

  // ------------------------------------------------------------ buttons and keys
  const again = () => { shown = ''; setUp(); };
  const choose = d => { difficulty = d; remember('cedar-level', d); setUp(); };
  const chooseStyle = s => { style = s; remember('cedar-style', s); setUp(); };
  const mute = () => { sound.mute(!sound.muted); $('#mute').textContent = sound.muted ? 'Sound off' : 'Sound on'; remember('cedar-muted', sound.muted ? 1 : 0); };
  const swap = () => { chase.inCar = !chase.inCar; remember('cedar-seat', chase.inCar ? 1 : 0); };
  for (const b of document.querySelectorAll('[data-level]')) b.onclick = () => choose(b.dataset.level);
  for (const b of document.querySelectorAll('[data-style]')) b.onclick = () => chooseStyle(b.dataset.style);
  $('#go').onclick = begin;
  $('#next').onclick = $('#again').onclick = e => { again(); e.currentTarget.blur(); };
  $('#back').onclick = e => { race.rescue(race.you); e.currentTarget.blur(); };
  $('#seat').onclick = e => { swap(); e.currentTarget.blur(); };
  $('#mute').onclick = e => { mute(); e.currentTarget.blur(); };
  if (remember('cedar-muted') === '1') mute();
  addEventListener('keydown', e => {
    if (e.repeat || e.ctrlKey || e.metaKey) return;
    const grid = race.state === 'grid', step = { ArrowRight: 1, KeyD: 1, ArrowLeft: -1, KeyA: -1 }[e.code];
    if (grid && step) { const all = ['Easy', 'Medium', 'Hard']; choose(all[(all.indexOf(difficulty) + step + 3) % 3]); }
    else if (grid && ['ArrowUp', 'ArrowDown', 'KeyW', 'KeyS'].includes(e.code)) chooseStyle(style === 'arcade' ? 'racing' : 'arcade');
    else if (e.code === 'Enter' && !e.target.closest?.('button')) { if (grid) begin(); else if (finished > 1) again(); }
    else if (e.code === 'KeyR') race.rescue(race.you);
    else if (e.code === 'Escape') again();
    else if (e.code === 'KeyM') mute();
    else if (e.code === 'KeyC') swap();
  });
  // A gamepad's view button.
  let held = false;
  setInterval(() => { const now = !!controls.gamepad()?.buttons[8]?.pressed; if (now && !held) swap(); held = now; }, 50);
  document.addEventListener('visibilitychange', () => { paused = document.hidden; if (paused) sound.rest(); });

  setUp();
  look(1);
  await view.renderer.compileAsync(view.scene, eye);
  body.classList.remove('loading');
  if (url.has('test')) self.game = { get race() { return race; }, view, tick, draw, setUp, begin, choose };      // for tests/play.mjs, which runs the clock itself
  else requestAnimationFrame(t => { last = t; frame(t); });
}

main().catch(e => { console.error(e); fail('The game could not load. Reload the page to try again.'); });
