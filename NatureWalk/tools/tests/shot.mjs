// Headless screenshots of the built runtime (SwiftShader WebGL2).
// node tools/tests/shot.mjs out.png "seed=7&hour=10&still" [width height] [waitMs]
import {createRequire} from 'node:module';
const {chromium} = createRequire(import.meta.url)('playwright');
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const [out = 'shot.png', query = 'seed=7004&still', w = '430', h = '932', wait = '2500', actions = ''] = process.argv.slice(2);
const browser = await chromium.launch({args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl']});
const page = await browser.newPage({viewport: {width: Number(w), height: Number(h)}, deviceScaleFactor: 1});
const logs = [];
page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.type() + ': ' + m.text()); });
page.on('pageerror', e => logs.push('pageerror: ' + e.message));
const t0 = Date.now();
await page.goto('file://' + path.join(root, 'runtime/index.html') + '?fixedres&' + query);
try {
  await page.waitForFunction(() => window.__nwReady || window.__nwError, null, {timeout: 240000});
} catch (e) { logs.push('timeout waiting for ready'); }
const err = await page.evaluate(() => window.__nwError || null);
const ready = Date.now() - t0;
if (actions) await page.evaluate(actions);
await page.waitForTimeout(Number(wait));
await page.screenshot({path: out});
const info = await page.evaluate(() => { const a = window.__nw; if (!a || !a.renderer) return null; const r = a.renderer.info; return {calls: r.render.calls, tris: r.render.triangles, x: a.walker && a.walker.x, z: a.walker && a.walker.z, season: a.env && a.env.season, hour: a.env && a.env.hour, weather: a.env && a.env.weather, imp: a.trees && a.trees.stats}; });
console.log(JSON.stringify({readyMs: ready, err, info, logs: logs.slice(0, 30)}, null, 1));
await browser.close();
