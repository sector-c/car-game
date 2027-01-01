// node tests/play.mjs DIST SHOTS: opens the built page in Chromium, plays a race through the real page with the
// keyboard, and saves pictures. Add arcade for the arcade rivals. The page's own clock is off (?test), so a slow computer still sees every moment.
import { createServer } from 'node:http';
import { readFile, mkdir } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { join, extname, resolve } from 'node:path';

const [dist, shots] = process.argv.slice(2).map(p => resolve(p)), { chromium } = createRequire(import.meta.url)('playwright');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.jpg': 'image/jpeg', '.ttf': 'font/ttf' };
// About what the artifact viewer allows, so that a blocked file fails here first.
const CSP = "default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self'";
const server = createServer(async (q, r) => {
  const path = new URL(q.url, 'http://x').pathname;
  try { r.writeHead(200, { 'content-security-policy': CSP, 'content-type': TYPES[extname(path)] ?? (path === '/' ? 'text/html' : 'application/octet-stream') }).end(await readFile(join(dist, path === '/' ? 'index.html' : path))); } catch { r.writeHead(404).end(); }
}).listen(0);
await mkdir(shots, { recursive: true });
const phone = process.argv.includes('phone'), tall = process.argv.includes('tall');
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage(phone ? { viewport: tall ? { width: 390, height: 800 } : { width: 740, height: 360 }, hasTouch: true, isMobile: true } : { viewport: { width: 1280, height: 720 } });
const errors = [];
page.on('pageerror', e => errors.push(e.message));
page.on('console', m => ['error', 'warning'].includes(m.type()) && !/GPU stall|GL Driver|KHR_parallel/.test(m.text()) && errors.push(m.text()));
await page.goto(`http://localhost:${server.address().port}/?test`);
await page.waitForFunction(() => self.game, null, { timeout: 60000 });
const shoot = async name => { await page.evaluate(() => { game.draw(1, .06); }); await page.screenshot({ path: `${shots}/${name}.png` }); };
/** Ticks until the race clock reaches a time, with the keys a simple driver would press. */
const play = until => page.evaluate(async until => {
  const key = (code, on) => dispatchEvent(new KeyboardEvent(on ? 'keydown' : 'keyup', { code, bubbles: true }));
  const { Race } = await import('./js/race.js');
  let n = 0;
  while (game.race.time < until && game.race.you.time === null && n++ < 12000) {
    const { race } = game, e = race.you, p = race.road.at(e.distance + 8 + e.car.speed * .5).at.sub(e.car.at);
    const h = e.car.model.heading * Math.PI / 32768, off = Math.atan2(p.x * Math.cos(h) + p.z * Math.sin(h), p.x * Math.sin(h) - p.z * Math.cos(h));
    const ahead = race.road.at(e.distance + 15 + e.car.speed * 1.1).heading - race.road.at(e.distance + 5).heading, quick = e.car.speed > 42 - Math.min(Math.abs(ahead) * 26, 29);
    key('KeyA', off < -.05); key('KeyD', off > .05); key('KeyW', !quick); key('KeyS', quick);
    game.tick();
  }
  return { time: game.race.time, distance: game.race.you.distance, position: game.race.you.position, finish: game.race.you.time };
}, until);

await shoot('menu');
if (phone) await page.tap('[data-level=Easy]'); else await page.keyboard.press('ArrowLeft');
if (process.argv.includes('arcade')) { if (phone) await page.tap('[data-style=arcade]'); else await page.keyboard.press('ArrowUp'); await shoot('menu-arcade'); }
console.log('chosen', await page.evaluate(() => [...document.querySelectorAll('[aria-pressed=true]')].map(b => b.textContent).join(', ')));
if (phone) await page.tap('#go'); else await page.keyboard.press('Enter');
await page.evaluate(() => { for (let i = 0; i < 65; i++) game.tick(); });
await shoot('countdown');
for (const t of phone ? [12] : [4, 12, 24, 40]) { console.log(await play(t)); await shoot(`race-${t}s`); }
if (phone) {
  const g = await page.locator('[data-pedal=gas]').boundingBox();
  await page.evaluate(() => document.querySelector('[data-pedal=gas]').dispatchEvent(new PointerEvent('pointerdown', { pointerId: 1, bubbles: true }))).catch(() => {});
  console.log('gas button', g);
} else {
  console.log(await play(200));
  await page.evaluate(() => { for (let i = 0; i < 90; i++) game.tick(); game.draw(1, 1.6); });
  await shoot('results');
  await page.keyboard.press('Enter');
  console.log('after Enter:', await page.evaluate(() => [game.race.state, document.body.className, document.querySelector('#best').textContent]));
}
// Once more with the page's own clock.
await page.goto(`http://localhost:${server.address().port}/`);
await page.waitForFunction(() => !document.body.classList.contains('loading'), null, { timeout: 60000 });
await page.click('#go');
if (!phone) await page.keyboard.down('KeyW');
await page.waitForFunction(() => parseFloat(document.querySelector('#clock').textContent.split(':')[1]) > .5, null, { timeout: 60000 });
console.log('live:', await page.evaluate(() => document.querySelector('#clock').textContent + ' ' + document.querySelector('#speed').textContent));
console.log(errors.length ? errors.slice(0, 8) : 'no errors');
await browser.close();
server.close();
process.exit(errors.length ? 1 : 0);
