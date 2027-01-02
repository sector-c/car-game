// node tests/edit.mjs DIST SHOTS: opens the editor in Chromium, draws, bends, lifts, drives and saves, and takes pictures. Add `phone` for touch sizes.
import { createServer } from 'node:http';
import { readFile, mkdir } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { join, extname, resolve } from 'node:path';
const [dist, shots] = process.argv.slice(2).map(p => resolve(p)), { chromium } = createRequire(import.meta.url)('playwright'), phone = process.argv.includes('phone');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const server = createServer(async (q, r) => { const p = new URL(q.url, 'http://x').pathname; try { r.writeHead(200, { 'content-type': TYPES[extname(p)] ?? 'text/html' }).end(await readFile(join(dist, p === '/' ? 'index.html' : p))); } catch { r.writeHead(404).end(); } }).listen(0);
await mkdir(shots, { recursive: true });
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage(phone ? { viewport: { width: 390, height: 780 }, hasTouch: true } : { viewport: { width: 1280, height: 760 } });
const errors = []; let bad = 0;
const expect = (ok, what) => { console.log(ok ? 'ok  ' : 'FAIL', what); bad += !ok; };
page.on('pageerror', e => errors.push(e.message));
await page.route('**/fonts.g*/**', r => r.abort());
// A stand-in for the place where saved courses live.
await page.addInitScript(() => { const all = new Map(), snap = ([k, v]) => ({ id: k.split('/')[1], data: () => v }); self.claude = { use: async n => n !== 'db' ? null : { doc: k => ({ set: async v => { all.set(k, v); }, delete: async () => all.delete(k) }), collection: () => ({ get: async () => ({ docs: [...all].map(snap) }) }) } }; });
await page.goto(`http://localhost:${server.address().port}/`);
await page.waitForFunction(() => self.editor?.run);
const shoot = async n => { await page.waitForTimeout(350); await page.screenshot({ path: `${shots}/${n}.png` }); };
const get = f => page.evaluate(f), box = await page.locator('#stage').boundingBox(), m = page.mouse;
await shoot('map');
// Bend the road by dragging it, then undo.
const before = await get(() => editor.sketch.points.length);
const spot = await get(() => { const c = editor.course; let best = 0, far = 0; for (let s = 20; s < c.length - 20; s += 10) { const p = c.at(s), d = Math.min(...editor.sketch.points.map(q => Math.hypot(q.x - p.x, q.z - p.z))); if (d > far) { far = d; best = s; } } const p = c.at(best); Object.assign(editor.plan, { x: p.x, z: p.z, zoom: Math.max(editor.plan.zoom, .6) }); return editor.plan.toScreen(p.x, p.z); });
await m.move(box.x + spot[0], box.y + spot[1]); await m.down(); await m.move(box.x + spot[0] + 25, box.y + spot[1] + 20, { steps: 4 }); await m.up();
expect(await get(() => editor.sketch.points.length) === before + 1, 'dragging the road adds a point');
await page.keyboard.press('Control+z');
expect(await get(() => editor.sketch.points.length) === before, 'undo takes it back');
// Lift a point in 3D.
await page.click('[data-view=shape]'); await page.waitForTimeout(800); await shoot('heights');
const ball = await get(() => { const v = editor.view3d, b = v.handles.children.filter(h => h.userData.pole)[4], p = b.position.clone().project(v.camera), r = v.canvas.getBoundingClientRect(); return [r.left + (p.x + 1) / 2 * r.width, r.top + (1 - p.y) / 2 * r.height, editor.sketch.points[4].y]; });
await m.move(ball[0], ball[1]); await m.down(); await m.move(ball[0], ball[1] - 40, { steps: 5 }); await m.up();
const y = await get(() => editor.sketch.points[4].y);
expect(y > ball[2] + 5, `dragging a ball lifts the road from ${ball[2]} to ${y} m`);
await shoot('lifted'); await page.click('#undo');
// A new road, drawn freehand, closed into a circuit.
await page.click('#open'); await page.click('#blank');
const cx = box.x + box.width / 2, cy = box.y + box.height / 2, k = Math.min(box.width, box.height) / 2 * .75;
for (let i = 0; i <= 90; i++) { const a = i / 90 * Math.PI * 2, r = k * (1 - .35 * Math.cos(3 * a)) * .8; await m.move(cx + Math.cos(a) * r * 1.1, cy + Math.sin(a) * r); if (!i) await m.down(); }
await m.up(); await shoot('stroke');
await page.waitForFunction(() => editor.run, null, { timeout: 8000 }).catch(() => console.log(errors));
const drawn = await get(() => ({ loop: editor.sketch.loop, n: editor.sketch.points.length, long: editor.course.length, run: editor.run.finished, fix: editor.course.problems().map(p => p.text) }));
console.log('    ', JSON.stringify(drawn));
expect(drawn.loop && drawn.n > 4 && drawn.run, 'a freehand ring becomes a circuit that can be driven');
await page.click('#fit'); await shoot('drawn');
await page.click('#save'); await page.waitForTimeout(200); await page.click('#open'); await page.waitForTimeout(200);
expect(await page.locator('#saved button').count() === 2, 'a saved course is on the shelf'); await shoot('courses');
await page.locator('#examples button').first().click(); await page.waitForFunction(() => editor.run);
// A figure of eight, all on one level: the list offers a bridge. Then bank a corner.
await get(() => editor.load({ title: 'Eight', loop: true, points: [[-150, -120], [150, 120], [260, 0], [150, -120], [-150, 120], [-260, 0]].map(([x, z]) => ({ x, z, r: 70, y: 0, w: 10, s: 'Tarmac' })) }));
await page.click('.fix'); await page.waitForFunction(() => editor.run);
expect(await get(() => editor.course.crossings[0].ok && editor.run.finished && editor.run.off < .5 && !editor.course.problems().some(p => /cross/.test(p.text))), 'one button makes a bridge where the road crosses itself, and the computer drives over and under it');
const corner = await get(() => { const p = editor.sketch.points[2]; return editor.plan.toScreen(p.x, p.z); });
await m.click(box.x + corner[0], box.y + corner[1]); await page.locator('#b').fill('20');
expect(await get(() => { const c = editor.course; return Math.abs(c.camber[Math.round(c.knots[2] / 2)]) > .3; }), 'the slider banks a corner');
await page.click('#cross .pair button:nth-child(2)'); await page.waitForFunction(() => editor.run);
expect(await get(() => editor.course.crossings[0].tunnel && editor.course.crossings[0].ok && editor.course.tube.some(Boolean) && editor.run.finished && editor.run.off < .5), 'the switch makes it a tunnel, lifts the road above it, and the computer drives through');
await shoot('bridge'); await page.click('[data-view=shape]'); await page.waitForTimeout(300); await shoot('bridge_heights');
// A side route drawn freehand on a stage, driven by the computer, and everything that can lead off the road.
await page.click('[data-view=map]');
await get(() => editor.load({ title: 'Fork', points: [[0, 0], [0, -260], [260, -430], [560, -430], [760, -260], [1040, -260], [1300, -330]].map(([x, z]) => ({ x, z, r: 60, y: 0, w: 10, s: 'Tarmac' })) }));
const on = (x, z) => page.evaluate(([x, z]) => editor.plan.toScreen(x, z), [x, z]).then(p => [box.x + p[0], box.y + p[1]]);
const line = [];
for (const [x, z] of [[300, -430], [400, -400], [500, -330], [600, -230], [720, -190], [820, -215], [900, -260]]) line.push(await on(x, z));
await page.click('#side'); await m.move(...line[0]); await m.down(); for (const p of line.slice(1)) await m.move(...p, { steps: 4 }); await m.up();
await page.waitForFunction(() => editor.run);
console.log('    ', JSON.stringify(await get(() => [editor.sketch.branches, editor.course.problems().map(p => p.text)])));
expect(await get(() => editor.sketch.branches.length === 1 && editor.way !== editor.course && editor.run.finished && editor.run.off < .5 && editor.course.road.layouts[0].via.join() === 'main,route1,main'), 'a side route drawn freehand can be driven');
const place = async (kind, x, z) => { await page.click(`#openings [data-kind=${kind}]`); await page.waitForTimeout(50); const p = await on(x, z); await m.click(...p); };
await place('split', 0, -225); await place('lane', 1, -100); await place('cross', 1000, -260);
await page.waitForFunction(() => editor.run);
const led = await get(() => ({ kinds: editor.course.road.spurs?.map(s => s.kind), loose: editor.course.surface[200], wrong: editor.course.openings.map(o => o.wrong) }));
console.log('    ', JSON.stringify(led));
expect(led.kinds?.join() === 'highway,track_entrance,crossroads' && led.loose === 'Gravel', 'the highway runs on and the race goes onto gravel, with a side road and a crossroads');
const end = await on(...await get(() => { const q = editor.sketch.branches[0].join; return [q.x, q.z]; }));
await m.move(...end); await m.down(); await m.move(end[0] + 12, end[1], { steps: 3 }); await m.up();
expect(await get(() => editor.sketch.branches[0].join.x) > 903, 'where a side route joins can be dragged along the road');
await page.click('#undo'); await page.waitForFunction(() => editor.run); await shoot('fork');
await page.click('#routes button:nth-child(1)'); expect(await get(() => editor.way === editor.course), 'the way to drive can be chosen');
await page.click('#open');
await page.locator('#examples button').first().click(); await page.waitForFunction(() => editor.run);
// Drive it: the page's own loop is slow here, so the clock is run by hand with the computer's steering.
await page.click('[data-view=drive]'); await page.waitForTimeout(300);
await page.evaluate(() => { const c = editor.you.constructor.prototype, step = c.step; c.step = function () { editor.autopilot(editor.course, this, editor.at); step.call(this); }; for (let i = 0; i < 60 * 14; i++) editor.tick(); });
await shoot('drive'); await page.keyboard.press('f');
expect(await get(() => editor.sketch.marks.length) >= 1, 'F leaves a flag');
await page.evaluate(() => { for (let i = 0; i < 60 * 300 && !editor.over; i++) editor.tick(); });
await shoot('finish'); expect(await get(() => document.body.classList.contains('finished')), 'the finish is reached');
await page.click('#edit'); await shoot('after');
const wide = await get(() => document.documentElement.scrollWidth - innerWidth);
expect(wide <= 0, 'nothing wider than the screen');
expect(!errors.length, 'no errors ' + errors.slice(0, 4).join(' | '));
await browser.close(); server.close(); process.exit(bad ? 1 : 0);
