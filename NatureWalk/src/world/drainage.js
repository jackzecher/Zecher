import {clamp, hash4, hashUnit, lerp, rngFor, smoothstep} from '../core/random.js';

export const DRAINAGE_SPACING = 1080;
export const DRAINAGE_SECTION = 500;
export const STREAM_SAMPLE_STEP = 2.5;
const MAIN_DROP = 4.6;

export function channelLane(x) {
  return Math.round(x / DRAINAGE_SPACING);
}

export function channelX(seed, lane, z) {
  const phase = hashUnit(seed, lane, 324) * Math.PI * 2;
  return lane * DRAINAGE_SPACING + 142 * Math.sin(z / 293 + phase)
    + 48 * Math.sin(z / 87 - phase * 1.31) + 13 * Math.sin(z / 27 + phase * 0.7);
}

export function channelLevel(seed, lane, z) {
  const row = Math.floor(z / DRAINAGE_SECTION);
  const t = z / DRAINAGE_SECTION - row;
  const phase = hashUnit(seed, lane, 821);
  const basinDatum = -17 + 7 * phase;
  const waterfall = hashUnit(seed, lane, row, 812) < 0.12;
  const ledge = 0.29 + 0.44 * hashUnit(seed, lane, row, 932);
  const pass = waterfall ? smoothstep(ledge - 0.004, ledge + 0.004, t) : t;
  const progress = 0.53 * t + 0.47 * pass;
  return basinDatum - (row + progress) * MAIN_DROP;
}

export function valleyHeight(seed, x, z, relief) {
  const lane = channelLane(x);
  const slope = MAIN_DROP / DRAINAGE_SECTION;
  const terrain = relief - z * slope;
  const offset = x - lane * DRAINAGE_SPACING;
  const edge = Math.abs(offset) / DRAINAGE_SPACING;
  const d = Math.abs(x - channelX(seed, lane, z));
  const at = channelLevel(seed, lane, z);
  let floor = at + 0.26 + d * 0.036;
  if (edge > 0.34) {
    const other = lane + Math.sign(offset);
    const otherFloor = channelLevel(seed, other, z) + 0.26 + Math.abs(x - channelX(seed, other, z)) * 0.036;
    floor = lerp(floor, otherFloor, 0.5 * smoothstep(0.34, 0.5, edge));
  }
  const bench = at + 0.28 + Math.max(0, d - 3.2) * 0.115;
  const settle = 1 - smoothstep(18, 190, d);
  const enclosingHill = Math.max(terrain, floor);
  return lerp(enclosingHill, bench + clamp(relief * 0.045, -0.14, 1.1), settle);
}

function route(lane, section, side, seed, n) {
  return {
    id: hash4(seed, lane, section, side + 8729),
    lane, section, side, x: new Float64Array(n), z: new Float64Array(n), level: new Float64Array(n),
    width: new Float32Array(n), depth: new Float32Array(n), bank: new Float32Array(n), skew: new Float32Array(n),
    falls: new Float32Array(n - 1), runout: new Float32Array(n - 1), cascadeRocks: new Map(),
    joined: !!side, gorge: false, length: 0,
    minX: Infinity, minZ: Infinity, maxX: -Infinity, maxZ: -Infinity,
  };
}

function crossSection(brook, k, seed, lane, phase) {
  const z = brook.z[k];
  const segment = brook.side ? k * STREAM_SAMPLE_STEP : z;
  const swing = segment / 6.7 + phase;
  const pool = smoothstep(-0.57, 0.84, 0.66 * Math.sin(swing) + 0.34 * Math.sin(segment / 2.96 + phase * 1.63));
  const width = 0.83 + 0.29 * Math.sin(z / 43 + phase) + pool * 0.55;
  const t = k / (brook.x.length - 1);
  const terminal = smoothstep(0.88, 1, t);
  brook.width[k] = brook.side
    ? lerp(0.27 + t * 0.71, width, terminal * 0.72) * (0.76 + 0.37 * pool)
    : width * (0.97 + 0.24 * hashUnit(seed, lane, 8433));
  brook.depth[k] = (brook.side ? 0.095 + t * 0.15 : 0.24) + 0.31 * pool;
  if (brook.side) {
    // A small seep spreads into a visible channel over the first few metres.
    const developed = smoothstep(0, 13, k * STREAM_SAMPLE_STEP);
    brook.width[k] *= lerp(0.08, 1, developed);
    brook.depth[k] *= lerp(0.28, 1, developed);
  }
  brook.skew[k] = Math.sin(swing - 0.84) * 0.29;
  brook.bank[k] = 0.4;
}

function finish(brook) {
  for (let k = 0; k < brook.x.length; k++) {
    const x = brook.x[k], z = brook.z[k];
    brook.minX = Math.min(brook.minX, x); brook.maxX = Math.max(brook.maxX, x);
    brook.minZ = Math.min(brook.minZ, z); brook.maxZ = Math.max(brook.maxZ, z);
    if (k > 0) brook.length += Math.hypot(x - brook.x[k - 1], z - brook.z[k - 1]);
    if (k >= brook.falls.length) continue;
    const drop = brook.level[k] - brook.level[k + 1];
    if (drop >= 0.49) {
      brook.falls[k] = drop;
      brook.width[k + 1] *= 1 + smoothstep(0.49, 1.5, drop) * 0.23;
      brook.depth[k + 1] += Math.min(0.75, drop * 0.33);
      brook.bank[k] = 1.9 + smoothstep(0.5, 1.45, drop) * 0.8;
      brook.bank[k + 1] = Math.max(brook.bank[k + 1], 1.5);
      if (drop > 1.15) brook.gorge = true;
      if (drop > 0.88) {
        const rng = rngFor(brook.id, 'chute-rock', k);
        const t = rng.range(0.33, 0.64);
        const dx = brook.x[k + 1] - x, dz = brook.z[k + 1] - z;
        const length = Math.hypot(dx, dz);
        const width = lerp(brook.width[k], brook.width[k + 1], t);
        if (length > 0.04 && width > 0.40) {
          const side = rng.sign() * rng.range(0.13, 0.71);
          const across = side * width;
          const size = clamp(width * rng.range(0.29, 0.49), 0.19, 0.85);
          brook.cascadeRocks.set(k, {x: x + dx * t - dz / length * across,
            z: z + dz * t + dx / length * across, t, size, across});
        }
      }
    }
    brook.runout[k] = clamp((drop - 0.035) * 1.2, 0, 0.83);
  }
  return brook;
}

export function mainChannel(seed, lane, section) {
  const segments = Math.round(DRAINAGE_SECTION / STREAM_SAMPLE_STEP);
  const b = route(lane, section, 0, seed, segments + 1);
  const phase = hashUnit(seed, lane, 243) * Math.PI * 2;
  for (let k = 0; k <= segments; k++) {
    const z = section * DRAINAGE_SECTION + k * STREAM_SAMPLE_STEP;
    b.z[k] = z;
    b.x[k] = channelX(seed, lane, z);
    b.level[k] = channelLevel(seed, lane, z);
    crossSection(b, k, seed, lane, phase);
  }
  return finish(b);
}

export function tributary(world, lane, section, side) {
  const seed = world.seed;
  const rng = rngFor(seed, 'tributary', lane, section, side);
  const outletOffset = rng.range(side < 0 ? 72 : 285, side < 0 ? 220 : 426);
  const outletZ = section * DRAINAGE_SECTION + Math.round(outletOffset / STREAM_SAMPLE_STEP) * STREAM_SAMPLE_STEP;
  const outletY = channelLevel(seed, lane, outletZ);
  const reach = rng.range(235, 470), upstream = rng.range(122, 280);
  const segments = Math.ceil(Math.hypot(reach, upstream) / STREAM_SAMPLE_STEP);
  const b = route(lane, section, side, seed, segments + 1);
  const phase = rng.range(0, Math.PI * 2);
  let prev = Infinity;
  for (let k = 0; k <= segments; k++) {
    const t = k / segments;
    const wander = k === segments ? 0 : (Math.sin(t * 13.9 + phase) * 16 + Math.sin(t * 37 + phase * 1.6) * 6.5) * Math.sin(Math.PI * t);
    const approach = (1 - t) ** 1.24;
    const z = outletZ - (1 - t) * upstream + wander * 0.87;
    const x = channelX(seed, lane, z) + side * (reach * approach + wander);
    const ds = k ? Math.hypot(b.x[k - 1] - x, b.z[k - 1] - z) : 0;
    const reserve = outletY + (1 - t) * 0.95;
    const available = world.baseHeight(x, z) - lerp(0.19, 0.43, t);
    b.x[k] = x; b.z[k] = z;
    b.level[k] = k === segments ? outletY : Math.max(reserve, Math.min(prev - 0.0015 * ds, available));
    prev = b.level[k];
    crossSection(b, k, seed, lane, phase);
  }
  // Occasional shallow ponds fill a depression along the same watercourse.
  // The outlet shares the downstream gradient after the shore.
  if (rng.chance(0.40)) {
    const middle = Math.floor(segments * rng.range(0.43, 0.66));
    const lake = reach > 340 && rng.chance(0.14);
    const radius = lake ? rng.range(18, 30) : rng.range(7.0, 15.2);
    const pond = world.addPond(b.x[middle], b.z[middle], b.level[middle], radius, rng, lake, b);
    b.pond = pond;
    const inside = k => {
      const dx = b.x[k] - pond.x, dz = b.z[k] - pond.z;
      return Math.hypot(dx, dz) < world.pondRadius(pond, Math.atan2(dz, dx)) * 0.97;
    };
    let inlet = middle, outlet = middle;
    while (inlet > 0 && inside(inlet - 1)) inlet--;
    while (outlet < segments - 1 && inside(outlet + 1)) outlet++;
    for (let k = inlet; k <= outlet; k++) b.level[k] = pond.level;
    // A level pool on a slope should release through a short riffle rather
    // than create an artificial vertical drop exactly at the shoreline.
    for (let k = outlet + 1; k < Math.min(outlet + 7, segments); k++) {
      const t = (k - outlet) / 7;
      b.level[k] = lerp(pond.level, b.level[k], smoothstep(0, 1, t));
    }
  }
  return finish(b);
}
