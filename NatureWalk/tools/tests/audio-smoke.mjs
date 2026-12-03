// Checks that the soundscape builds, decodes its recordings and schedules voices.
import {createRequire} from 'node:module';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const {chromium} = createRequire(import.meta.url)('playwright');
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const browser = await chromium.launch({args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required']});
const page = await browser.newPage({viewport: {width: 430, height: 932}});
const logs = [];
page.on('pageerror', e => logs.push('pageerror: ' + e.message));
page.on('console', m => { if (m.type() === 'error') logs.push(m.text()); });
await page.goto('file://' + path.join(root, 'runtime/index.html') + '?fixedres&seed=7004&hour=6.2&still');
await page.waitForFunction(() => window.__nwReady || window.__nwError, null, {timeout: 240000});
await page.mouse.click(300, 400);
await page.evaluate(() => { const a = window.__nw.audio; a.an = a.ctx.createAnalyser(); a.an.fftSize = 32768; a.master.connect(a.an);
  a.bedAn = a.ctx.createAnalyser(); a.bedAn.fftSize = 32768; a.bedGain.connect(a.bedAn); a.natAn = a.ctx.createAnalyser(); a.natAn.fftSize = 32768; a.nature.connect(a.natAn); });
await page.keyboard.down('KeyW');
await page.waitForTimeout(9000);
await page.keyboard.up('KeyW');
const r = await page.evaluate(() => {
  const a = window.__nw.audio;
  return {state: a.ctx && a.ctx.state, ready: a.ready, calls: a.calls && a.calls.size, callFiles: a.callInfo.length, bed: !!a.bedSource, bedId: a.bedId,
    singers: a.singers.map(s => s.kind), events: a.events.length, brook: a.brookVoices && a.brookVoices.map(v => +v.target.toFixed(3)),
    levels: [a.an, a.bedAn, a.natAn].map(n => { const d = new Float32Array(n.fftSize); n.getFloatTimeDomainData(d); let s = 0, pk = 0; for (const v of d) { s += v * v; pk = Math.max(pk, Math.abs(v)); } return {rmsDb: +(10 * Math.log10(s / d.length + 1e-12)).toFixed(1), peak: +pk.toFixed(3)}; }),
    walked: Math.round(window.__nw.walker.speed * 100) / 100, surface: window.__nw.walker.surface};
});
console.log(JSON.stringify({r, logs}, null, 1));
await browser.close();
