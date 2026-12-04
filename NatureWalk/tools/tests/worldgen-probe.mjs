import {WorldGen} from '../../src/world/worldgen.js';
for (const seed of (process.argv[2]||"1").split(",").map(Number)) {
  const w = new WorldGen(seed);
  let t = performance.now();
  const start = w.findStart(0);
  const t1 = performance.now() - t;
  t = performance.now();
  let n = 0, minH = 1e9, maxH = -1e9; const o = {};
  for (let x = -600; x < 600; x += 4) for (let z = -600; z < 600; z += 4) { w.sample(x, z, o); n++; minH = Math.min(minH, o.h); maxH = Math.max(maxH, o.h); }
  const t2 = performance.now() - t;
  const sites = w.sitesNear(0, 0, 1500).map(s => s.id);
  console.log(JSON.stringify({seed, start: [start.x|0, start.z|0], startMs: t1|0, samples: n, usPerSample: (t2*1000/n).toFixed(1), minH: minH|0, maxH: maxH|0,
    cliffs: [...w.featureRegions.values()].reduce((a,r)=>a+r.cliffs.length,0), sites}));
}
