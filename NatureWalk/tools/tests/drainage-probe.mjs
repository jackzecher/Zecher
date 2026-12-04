import assert from 'node:assert/strict';
import {DRAINAGE_SECTION, STREAM_SAMPLE_STEP} from '../../src/world/drainage.js';
import {brookBankWidth, brookSurface, WorldGen} from '../../src/world/worldgen.js';

const first = -15, last = 39;
const seeds = [1, 7, 23, 64];
const fields = ['x', 'z', 'level', 'width', 'depth', 'skew'];
for (const seed of seeds) {
  const world = new WorldGen(seed);
  const reversed = new WorldGen(seed);
  for (let row = first; row <= last; row++) {
    world.finalRegion(0, row);
    reversed.finalRegion(0, first + last - row);
  }
  const courses = world.brooks.slice();
  const byId = new Map(reversed.brooks.map(b => [b.id, b]));
  const channels = new Map(courses.filter(b => b.side === 0).map(b => [b.section, b]));
  let wet = 0, outlets = 0;
  for (const brook of courses) {
    const end = brook.x.length - 1, match = byId.get(brook.id);
    const id = `seed ${seed}, section ${brook.section}, branch ${brook.side}`;
    for (const field of fields) assert.deepEqual(brook[field], match[field], `${id} depends on generation order`);

    const next = brook.side === 0 ? channels.get(brook.section + 1) : channels.get(brook.section);
    if (next) {
      const join = brook.side === 0 ? 0 : (brook.z[end] - brook.section * DRAINAGE_SECTION) / STREAM_SAMPLE_STEP;
      for (const field of ['x', 'z', 'level']) assert.equal(brook[field][end], next[field][join], `${id} has a disconnected outlet`);
      if (brook.side === 0) {
        for (const side of [-1, 1]) assert.equal(brookBankWidth(brook, end - 1, 1, side), brookBankWidth(next, 0, 0, side), `${id} has a split bank`);
      }
    }

    let previous = brook.level[0], enteredPond = false, exitedPond = false;
    for (let k = 0; k < end; k++) {
      for (const fraction of [0.25, 0.5, 0.75, 1]) {
        const level = brookSurface(brook, k, fraction);
        assert(level <= previous + 1e-8, `${id} climbs uphill at sample ${k}`);
        previous = level;
      }
      if (k % 3 && !brook.pond) continue;
      const x = (brook.x[k] + brook.x[k + 1]) / 2;
      const z = (brook.z[k] + brook.z[k + 1]) / 2;
      const water = world.waterAt(x, z);
      assert(water && water.waterDepth > 0.005, `${id} runs dry at sample ${k}`);
      wet++;
      if (water.inPond && brook.pond && water.water === brook.pond.level) enteredPond = true;
      if (enteredPond && !water.inPond && water.water < brook.pond.level) exitedPond = true;
    }
    if (brook.pond) {
      assert(enteredPond && exitedPond, `${id} has no wet downhill outlet from its pond`);
      outlets++;
    }
  }
  console.log(`Seed ${seed}: ${(last - first + 1) * DRAINAGE_SECTION / 1000} km, ${wet} wet samples, ${outlets} through-flow ponds and lakes`);
}
