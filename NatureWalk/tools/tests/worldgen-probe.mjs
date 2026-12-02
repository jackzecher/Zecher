import {WorldGen} from '../../src/world/worldgen.js';
for (const seed of (process.argv[2]||"1").split(",").map(Number)) {
  const w = new WorldGen(seed);
  let t = performance.now();
  const start = w.findStart(0);
  const t1 = performance.now() - t;
  t = performance.now();
  let n = 0, minH = 1e9, maxH = -1e9, wet = 0; const o = {};
  for (let x = -600; x < 600; x += 4) for (let z = -600; z < 600; z += 4) { w.sample(x, z, o); n++; minH = Math.min(minH, o.h); maxH = Math.max(maxH, o.h); if (o.water !== undefined) wet++; }
  const t2 = performance.now() - t;
  // monotonic check
  let bad = 0; const snap = [...w.brooks]; for (const b of snap) for (let k = 1; k < b.level.length; k++) if (b.level[k] > b.level[k-1] + 1e-4) bad++;
  // water surface above ground check along brook centers
  let dry = 0, tot = 0; for (const b of snap) for (let k = 0; k < b.x.length; k += 5) { tot++; if (w.heightAt(b.x[k], b.z[k]) > b.level[k]) dry++; }
  const sites = w.sitesNear(0, 0, 1500).map(s => s.id);
  console.log(JSON.stringify({seed, start: [start.x|0, start.z|0], startMs: t1|0, samples: n, usPerSample: (t2*1000/n).toFixed(1), minH: minH|0, maxH: maxH|0,
    wetPct: (100*wet/n).toFixed(1), brooks: w.brooks.length, ponds: w.ponds.length, lakes: w.ponds.filter(p=>p.lake).length, gorges: w.brooks.filter(b=>b.gorge).length, joined: w.brooks.filter(b=>b.joined).length, maxCell: Math.max(...[...w.waterGrid.values()].map(c=>c.segs.length/2)), avgLen: Math.round(w.brooks.reduce((a,b)=>a+b.length,0)/w.brooks.length), maxW: Math.max(...w.brooks.map(b=>Math.max(...b.width))).toFixed(1),
    cliffs: [...w.featureRegions.values()].reduce((a,r)=>a+r.cliffs.length,0), nonMonotonic: bad, dryCenters: dry + '/' + tot, sites}));
}
