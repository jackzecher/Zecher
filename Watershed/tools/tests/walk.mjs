// Headless movement check: walk, fly up, stay up, fly along, come back down.
// Reports distances and heights above the ground.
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
const pos = () => page.evaluate(() => {
  const m = window.__ws.me;
  return {x: +m.x.toFixed(1), z: +m.z.toFixed(1), above: +(m.eye - window.__ws.groundAt(m.x, m.z)).toFixed(2)};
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
console.log(JSON.stringify({
  walk5s: {metres: dist(a, b), eyeAboveGround: b.above},
  afterUp4s: c.above, twoSecondsLater: d.above,
  fly4s: {metres: dist(d, e), above: e.above},
  afterDown: f.above, errors}, null, 1));
await browser.close();
