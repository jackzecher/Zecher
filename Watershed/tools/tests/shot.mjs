// Headless screenshots of the built runtime for checking changes.
// Usage: node tests/shot.mjs out.png [query string, e.g. "x=0&z=0&yaw=1&pitch=-0.1&h=0"]
import {createRequire} from 'node:module';
const {chromium} = createRequire(import.meta.url)('playwright');
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const [,, out = 'shot.png', query = '', width = '1000', height = '560'] = process.argv;
const browser = await chromium.launch({args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']});
const page = await browser.newPage({viewport: {width: +width, height: +height}, deviceScaleFactor: 1});
const logs = [];
page.on('console', m => logs.push(m.type() + ': ' + m.text()));
page.on('pageerror', e => logs.push('pageerror: ' + e.message));
const t0 = Date.now();
await page.goto('file://' + (process.env.HTML || path.join(root, 'runtime/index.html')) + (query ? '?' + query : ''));
await page.waitForFunction(() => window.__ws && window.__ws.ready, null, {timeout: 240000, polling: 500}).catch(e => logs.push('wait: ' + e.message));
await page.waitForFunction(() => window.__ws.chunks.missing === 0, null, {timeout: +(process.env.WAIT || 90000), polling: 500}).catch(() => logs.push('still missing chunks'));
await page.waitForTimeout(1500);
const info = await page.evaluate(() => {
  const w = window.__ws; if (!w) return null;
  const r = w.renderer.info.render;
  return {built: w.chunks.built.size, missing: w.chunks.missing, avgMs: w.chunks.stats.ms / Math.max(1, w.chunks.stats.built), calls: r.calls, tris: r.triangles,
    me: {x: +w.me.x.toFixed(1), z: +w.me.z.toFixed(1), y: +w.me.eye.toFixed(1), yaw: +w.me.yaw.toFixed(2)}, line: document.getElementById('loading-line').textContent};
});
await page.screenshot({path: out, timeout: 0});
console.log(JSON.stringify({seconds: (Date.now() - t0) / 1000, info, logs: logs.slice(0, 12)}, null, 0));
await browser.close();
