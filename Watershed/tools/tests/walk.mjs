// Headless walking check: walks forward, then into the nearest water, and
// reports distance covered, whether deep water stopped the walker, and the
// main-thread cost of choosing chunks each frame.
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
  c.update = (x, z) => { const t = performance.now(); orig(x, z); const d = performance.now() - t; window.__cost.n++; window.__cost.ms += d; window.__cost.max = Math.max(window.__cost.max, d); };
});
const pos = () => page.evaluate(() => { const m = window.__ws.me, s = window.__ws.chunks.sample(m.x, m.z); return {x: m.x, z: m.z, eye: m.eye, h: s && s.h, water: s && s.water}; });
const a = await pos();
await page.keyboard.down('KeyW'); await page.waitForTimeout(8000); await page.keyboard.up('KeyW');
const b = await pos();
// Face the lowest nearby water and keep walking into it.
await page.evaluate(() => {
  const w = window.__ws, m = w.me;
  let best = null;
  for (let r = 4; r < 200 && !best; r += 4) for (let k = 0; k < 32; k++) {
    const a = k / 32 * Math.PI * 2, s = w.chunks.sample(m.x + Math.cos(a) * r, m.z + Math.sin(a) * r);
    if (s && s.water - s.h > 1.0) { best = a; break; }
  }
  window.__target = best;
  if (best !== null) m.yaw = Math.atan2(-Math.cos(best), -Math.sin(best));
});
await page.keyboard.down('ShiftLeft'); await page.keyboard.down('KeyW'); await page.waitForTimeout(12000); await page.keyboard.up('KeyW'); await page.keyboard.up('ShiftLeft');
const c = await pos();
const cost = await page.evaluate(() => window.__cost);
const target = await page.evaluate(() => window.__target);
console.log(JSON.stringify({start: a, afterWalk: b, walked: Math.hypot(b.x - a.x, b.z - a.z).toFixed(1), waterDir: target,
  afterWade: c, depthAtStop: c.water - c.h, chooseMsAvg: (cost.ms / cost.n).toFixed(2), chooseMsMax: cost.max.toFixed(1), frames: cost.n, errors}, null, 1));
await browser.close();
