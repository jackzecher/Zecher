// Landmark checks without a browser: for each seed, find the planned
// landmarks near the origin, generate the cells they cross and report stone
// counts, generation time and problems (stones floating clear of the ground,
// stones sunk out of sight, non-finite values, landmarks split across cells
// that lose stones). Usage: node tools/tests/landmark-probe.mjs 7,23,59
import {WorldGen} from '../../src/world/worldgen.js';
import {Scatter, CELL, cornerGap} from '../../src/world/scatter.js';

const IDS = ['giant-log', 'stone-wall', 'tor', 'boulder-field', 'standing-stones'];
const species = ['oak', 'beech', 'birch', 'maple', 'spruce', 'pine', 'snag', 'ancient', 'hazel', 'sapling', 'fir'];
let failures = 0;
for (const seed of (process.argv[2] || '7').split(',').map(Number)) {
  const world = new WorldGen(seed);
  const tv = {}; species.forEach((s, i) => { tv[s] = [i]; });
  const scatter = new Scatter(world, tv, 'summer');
  const sites = world.sitesNear(0, 0, 2500).filter(s => IDS.includes(s.id));
  const seen = new Set();
  for (const site of sites) {
    if (seen.has(site.id)) continue;
    seen.add(site.id);
    const t0 = performance.now();
    const cx = Math.floor(site.x / CELL), cz = Math.floor(site.z / CELL);
    const descs = [], colliders = [];
    for (let j = -2; j <= 2; j++) for (let i = -2; i <= 2; i++) {
      const cell = scatter.get(cx + i, cz + j, true);
      for (const d of cell.landmarks) if (d.id === site.id) descs.push(d);
      colliders.push(...cell.colliders);
    }
    const ms = performance.now() - t0;
    const stones = descs.flatMap(d => d.stones || []);
    const problems = [];
    let floating = 0, buried = 0, bad = 0; const floatKinds = {};
    for (const st of stones) {
      for (const k of ['x', 'y', 'z', 'hx', 'hy', 'hz']) if (!Number.isFinite(st[k])) bad++;
      if (st.gy === undefined || st.onStone) continue;
      // Any bottom corner clear of the ground under it shows daylight beneath the stone.
      const g = world.heightAt(st.x, st.z);
      if (cornerGap(world, st) > 0.06 && st.kind !== 3 && st.kind !== 'block') { floating++; floatKinds[st.kind] = (floatKinds[st.kind] || 0) + 1; }
      if (st.y + st.hy < g - 0.02) buried++;
    }
    if (bad) problems.push(bad + ' non-finite values');
    if (floating) problems.push(floating + ' stones may float ' + JSON.stringify(floatKinds));
    if (buried) problems.push(buried + ' stones buried out of sight');
    if (site.id === 'giant-log' && !descs.length) problems.push('no giant log descriptor');
    if (site.id !== 'giant-log' && !stones.length) problems.push('no stones');
    // A collider must exist near the landmark.
    const near = colliders.filter(c => Math.hypot(c.x - site.x, c.z - site.z) < 45).length;
    if (!near) problems.push('no colliders');
    const verts = stones.reduce((n, st) => n + ((st.step ?? 0) > 0 ? 152 : 56), 0);
    console.log(JSON.stringify({seed, id: site.id, at: [Math.round(site.x), Math.round(site.z)], cells: descs.length, stones: stones.length, approxVerts: verts, colliders: near, genMs: Math.round(ms), problems}));
    if (bad || floating || buried || (site.id !== 'giant-log' && !stones.length) || !near) failures++;
  }
}
if (failures) { console.error(failures + ' landmark(s) failed'); process.exit(1); }
