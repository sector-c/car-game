// node tests/rally-play.mjs DIST SHOTS [two|phone]: opens the built time rally in Chromium, plays it through the real page
// with the keyboard, and saves pictures. The page's own clock is off (?test), so a slow computer still sees every moment.
import { createServer } from 'node:http';
import { readFile, mkdir } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { join, extname, resolve } from 'node:path';

const [dist, shots] = process.argv.slice(2, 4).map(p => resolve(p)), { chromium } = createRequire(import.meta.url)('playwright');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.jpg': 'image/jpeg', '.ttf': 'font/ttf', '.mp3': 'audio/mpeg' };
// About what the artifact viewer allows, so that a blocked file fails here first.
const CSP = "default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self'";
const server = createServer(async (q, r) => {
  const path = new URL(q.url, 'http://x').pathname;
  try { r.writeHead(200, { 'content-security-policy': CSP, 'content-type': TYPES[extname(path)] ?? (path === '/' ? 'text/html' : 'application/octet-stream') }).end(await readFile(join(dist, path === '/' ? 'index.html' : path))); } catch { r.writeHead(404).end(); }
}).listen(0);
await mkdir(shots, { recursive: true });
const phone = process.argv.includes('phone'), tall = process.argv.includes('tall'), two = process.argv.includes('two');
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage(phone ? { viewport: tall ? { width: 390, height: 800 } : { width: 740, height: 360 }, hasTouch: true, isMobile: true } : { viewport: { width: 1280, height: 720 } });
const errors = [];
page.on('pageerror', e => errors.push(e.message));
page.on('console', m => ['error', 'warning'].includes(m.type()) && !/GPU stall|GL Driver|KHR_parallel/.test(m.text()) && errors.push(m.text()));
await page.goto(`http://localhost:${server.address().port}/?test`);
await page.waitForFunction(() => self.game, null, { timeout: 60000 });
const shoot = async name => { await page.evaluate(() => { game.draw(1, .03); game.draw(1, .03); }); await page.screenshot({ path: `${shots}/${name}.png` }); };
/** Ticks until something is true, with the keys a simple driver would press for each player. */
const play = (until, most = 12000) => page.evaluate(([until, most]) => {
  const key = (code, on) => dispatchEvent(new KeyboardEvent(on ? 'keydown' : 'keyup', { code, bubbles: true })), stop = Function('r', 'p', 'return ' + until);
  const sets = [['KeyA', 'KeyD', 'KeyW', 'KeyS'], ['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown']], { rally } = game, { road } = game.track;
  for (let n = 0; n < most && rally.state !== 'over' && !stop(rally, rally.players[0]); n++) {
    rally.players.forEach((p, i) => {
      const s = p.distance, v = p.car.speed, slow = rally.entrants.find(e => e.slow && e.distance > s - 4 && e.distance < s + 12 + v), edge = road.width(s) / 2 - 1.4;
      const side = slow ? -Math.sign(slow.side) * edge * .7 : p.behind !== null && p.behind < 30 ? edge : (rally.players.length - 1) * (i ? 1.3 : -1.3);
      const to = road.at(s + 8 + v * .5, side).at.sub(p.car.at), h = p.car.model.heading * Math.PI / 32768, off = Math.atan2(to.x * Math.cos(h) + to.z * Math.sin(h), to.x * Math.sin(h) - to.z * Math.cos(h));
      const bend = road.at(s + 15 + v * 1.1).heading - road.at(s + 5).heading, quick = v > 42 - Math.min(Math.abs(bend) * 26, 29), [left, right, gas, brake] = sets[i];
      key(left, off < -.05); key(right, off > .05); key(gas, !quick); key(brake, quick);
    });
    game.tick();
    if (n % 6 === 0) for (const half of game.halves) half.show(.1);
  }
  for (const code of sets.flat()) key(code, false);
  return rally.time.toFixed(1) + ' s: ' + rally.players.map(p => `${p.distance.toFixed(0)} m, ${Math.floor(p.score.total)} points, best x${p.score.best}, ${JSON.stringify(p.score.counts)}, ${p.rescues} rescues`).join(' | ');
}, [until, most]);

if (two) await page.keyboard.press('ArrowDown');
await page.keyboard.press('ArrowLeft');
console.log('chosen', await page.$$eval('[aria-pressed=true]', all => all.map(b => b.textContent)));
await shoot('menu');
if (phone) await page.tap('#go'); else await page.keyboard.press('Enter');
await page.evaluate(() => { for (let i = 0; i < 65; i++) game.tick(); });
await shoot('countdown');
const stops = phone ? { drive: 'r.time > 9' } : two ? { early: 'r.time > 8', fast: 'r.players.some(p => p.blocking || p.behind < 20 && p.behind)', late: 'r.time > 32' }
  : { start: 'r.time > 5', trap: 'p.trap >= 0', fast: 'p.behind !== null && p.behind < 25', jump: 'p.distance > 655', air: 'p.car.airborne && p.distance > 675', late: 'r.time > 40' };
for (const [name, until] of Object.entries(stops)) { console.log(name, await play(until)); await shoot(name); }
if (!phone) {
  console.log('end', await play('false'));
  await page.evaluate(() => { for (let i = 0; i < 100; i++) game.tick(); for (let i = 0; i < 30; i++) game.draw(1, .1); });
  await shoot('results');
  await page.keyboard.press('Enter');
  console.log('after Enter:', await page.evaluate(() => [game.rally.state, document.body.className, document.querySelector('#best').textContent]));
}
// Once more with the page's own clock.
await page.goto(`http://localhost:${server.address().port}/`);
await page.waitForFunction(() => !document.body.classList.contains('loading'), null, { timeout: 60000 });
await page.click('#go');
if (!phone) await page.keyboard.down('KeyW');
await page.waitForFunction(() => +document.querySelector('.speed b').textContent > 5 || document.body.classList.contains('touch') && +document.querySelector('.clock').textContent < 25.5, null, { timeout: 90000 });
console.log('live:', await page.evaluate(() => document.querySelector('.clock').textContent + ' s, ' + document.querySelector('.speed').textContent));
console.log(errors.length ? errors.slice(0, 8) : 'no errors');
await browser.close();
server.close();
process.exit(errors.length ? 1 : 0);
