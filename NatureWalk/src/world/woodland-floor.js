import {clamp, smoothstep} from '../core/random.js';

// The same continuous habitat weights drive ground shading and what grows
// or accumulates on top. Uncovered ground keeps the ordinary meadow splat.
export function woodlandFloor(world, x, z, sample, slope, out) {
  const forest = sample.inWater || sample.water !== undefined ? 0 : sample.forest;
  const canopy = smoothstep(0.37, 0.81, forest);
  if (canopy < 0.001) {
    out.needles = out.leaves = out.carpet = out.earth = 0;
    return out;
  }
  const noise = world.nMisc;
  const patch = noise.get(x * 0.085 + 12.3, z * 0.085 - 13.4);
  const pockets = noise.get(x * 0.27 - 7.3, z * 0.27 + 5.8);
  const cliff = Math.max(sample.cliffFace, sample.cliffTalus);
  const bank = smoothstep(0.062, 0.225, slope)
    * smoothstep(0.24, 0.61, sample.rock + sample.gorgeBank * 0.66 + 0.16 * patch)
    * (1 - smoothstep(0.12, 0.78, cliff));
  out.earth = canopy * bank;
  const unbroken = canopy - out.earth;
  const conifer = smoothstep(0.41, 0.73, sample.conifer + patch * 0.08);
  out.needles = unbroken * conifer;
  const broadleaf = unbroken - out.needles;
  const shade = 0.5 + 0.5 * noise.get(x / 5.7 + 42, z / 5.7 - 39);
  const cover = smoothstep(0.44, 0.75, sample.moist * 0.81 + 0.22 * patch + 0.105 * pockets)
    * smoothstep(0.14, 0.59, shade + 0.14 * pockets);
  out.carpet = broadleaf * cover;
  out.leaves = broadleaf - out.carpet;
  return out;
}

export function woodlandGrassRetention(floor) {
  return clamp(1 - floor.needles * 0.98 - floor.leaves * 0.99 -
    floor.carpet * 0.98 - floor.earth * 0.98, 0.01, 1);
}
