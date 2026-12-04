// Headless movement check: walk, fly up, stay up, fly along, come back down.
// Reports distances, heights above the ground, and the main-thread cost of
// choosing chunks each frame.
import {createRequire} from 'node:module';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const {chromium} = createRequire(import.meta.url)('playwright');
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const browser = await chromium.launch({args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']});
const page = await browser.newPage({viewport: {width: 640, height: 360}});
const errors = [];
page.on('pageerror', e => errors.push(e.message));
await page.goto('file://' + path.join(root, 'runtime/index.html'));
await page.waitForFunction(() => window.__ws && window.__ws.ready, null, {timeout: 240000, polling: 500});
await page.evaluate(() => {
  const c = window.__ws.chunks, orig = c.update.bind(c);
  window.__cost = {n: 0, ms: 0, max: 0};
  c.update = (...args) => { const t = performance.now(); orig(...args); const d = performance.now() - t; window.__cost.n++; window.__cost.ms += d; window.__cost.max = Math.max(window.__cost.max, d); };
});
const pos = () => page.evaluate(() => {
  const m = window.__ws.me, s = window.__ws.chunks.sample(m.x, m.z);
  return {x: +m.x.toFixed(1), z: +m.z.toFixed(1), above: s ? +(m.eye - Math.max(s.h, s.water)).toFixed(2) : null};
});
const hold = async (keys, ms) => { for (const k of keys) await page.keyboard.down(k); await page.waitForTimeout(ms); for (const k of keys) await page.keyboard.up(k); };
const dist = (a, b) => +Math.hypot(b.x - a.x, b.z - a.z).toFixed(1);

const a = await pos();
await hold(['KeyW'], 5000);
const b = await pos();
await hold(['KeyE'], 4000);
const c = await pos();
await page.waitForTimeout(2000);
const d = await pos();
await hold(['KeyW'], 4000);
const e = await pos();
await hold(['KeyQ'], 9000);
await page.waitForTimeout(1500);
const f = await pos();
const cost = await page.evaluate(() => window.__cost);
console.log(JSON.stringify({
  walk5s: {metres: dist(a, b), eyeAboveGround: b.above},
  afterUp4s: c.above, twoSecondsLater: d.above,
  fly4s: {metres: dist(d, e), above: e.above},
  afterDown: f.above,
  chooseMsAvg: (cost.ms / cost.n).toFixed(2), chooseMsMax: cost.max.toFixed(1), frames: cost.n, errors}, null, 1));
await browser.close();
