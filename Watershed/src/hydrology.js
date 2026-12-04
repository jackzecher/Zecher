// Where the water goes. The world is cut into 1 km tiles; each tile studies
// its own square plus a 768 m apron around it on an 8 m grid, so two
// neighbouring tiles see the same hills and agree about the water between them.
//
//  1. Priority-flood fills every hollow to its lip (with a tiny tilt so flats
//     still drain). Anything below sea level drains straight to the sea.
//  2. Each cell passes its water to its steepest downhill neighbour, gathering
//     rain on the way. Lower ground is wetter, so the same catchment yields
//     more water near the coast than up in the hills. Flow fades with travel
//     distance (about 300 m), which keeps the answer local to the apron.
//  3. Filled hollows become lakes when their inflow outweighs evaporation from
//     their surface. A thirsty hollow holds a smaller, lower lake; a well fed
//     one fills to the brim and spills.
//  4. Cells carrying enough water become streams, traced downhill as smooth,
//     gently meandering lines that end in a lake, the sea or a larger stream.
import {macroHeight} from './terrain.js';
import {noise} from './noise.js';

export const TILE = 1024, CELL = 8, APRON = 768;
const CELLS = (TILE + 2 * APRON) / CELL + 1;   // 321 samples per side
const COUNT = CELLS * CELLS;
const DECAY = 300;                             // metres of travel per e-fold of flow
const LAKE_DEPTH = 0.3;                        // shallower fills are left dry
const EVAPORATION = 2.6;                       // lake surface loss vs. rainfall per unit area
const STREAM_START = 26000;                    // effective catchment (m²) where a stream begins
const SEED = 4407;

// Effective rain per square metre at a given elevation: lowlands gather more.
export const wetness = h => 0.45 + 1.9 * Math.exp(-Math.max(0, h) / 85);

const NX = [1, -1, 0, 0, 1, 1, -1, -1], NZ = [0, 0, 1, -1, 1, -1, 1, -1];
const ND = [1, 1, 1, 1, Math.SQRT2, Math.SQRT2, Math.SQRT2, Math.SQRT2];

// A binary min-heap of cell indices keyed by a Float64Array.
class Heap {
  constructor(n, key) { this.a = new Int32Array(n); this.n = 0; this.k = key; }
  push(i) {
    const a = this.a, k = this.k; let c = this.n++;
    while (c > 0) { const p = (c - 1) >> 1; if (k[a[p]] <= k[i]) break; a[c] = a[p]; c = p; }
    a[c] = i;
  }
  pop() {
    const a = this.a, k = this.k, top = a[0], last = a[--this.n];
    let c = 0;
    for (;;) {
      let l = 2 * c + 1; if (l >= this.n) break;
      if (l + 1 < this.n && k[a[l + 1]] < k[a[l]]) l++;
      if (k[a[l]] >= k[last]) break;
      a[c] = a[l]; c = l;
    }
    a[c] = last;
    return top;
  }
}

// Heights on the global 8 m lattice, cached in 256 m blocks: neighbouring
// tiles overlap heavily, so most of a new tile's ground is already known.
const BLOCK = 32, blocks = new Map(), MAX_BLOCKS = 2400;
function block(bx, bz) {
  const key = bx + ',' + bz;
  let b = blocks.get(key);
  if (b) { blocks.delete(key); blocks.set(key, b); return b; }
  b = new Float32Array(BLOCK * BLOCK);
  for (let j = 0; j < BLOCK; j++) for (let k = 0; k < BLOCK; k++) b[j * BLOCK + k] = macroHeight((bx * BLOCK + k) * CELL, (bz * BLOCK + j) * CELL);
  blocks.set(key, b);
  if (blocks.size > MAX_BLOCKS) blocks.delete(blocks.keys().next().value);
  return b;
}

// Copy a W x D window of the 8 m lattice, starting at lattice point (gx0, gz0).
function lattice(gx0, gz0, W, D) {
  const h = new Float32Array(W * D);
  for (let j = 0; j < D; j++) {
    const gz = gz0 + j, bz = Math.floor(gz / BLOCK), lz = gz - bz * BLOCK;
    for (let k = 0; k < W;) {
      const gx = gx0 + k, bx = Math.floor(gx / BLOCK), lx = gx - bx * BLOCK;
      const b = block(bx, bz), run = Math.min(BLOCK - lx, W - k);
      for (let r = 0; r < run; r++) h[j * W + k + r] = b[lz * BLOCK + lx + r];
      k += run;
    }
  }
  return h;
}

// Distance to the sea in metres (capped at SEA_REACH), on the same lattice
// and cached in the same blocks. Beaches form only within reach of the sea,
// not on every patch of low ground inland.
export const SEA_REACH = 120;
const REACH = Math.ceil(SEA_REACH / CELL), seaBlocks = new Map();
function seaBlock(bx, bz) {
  const key = bx + ',' + bz;
  let d = seaBlocks.get(key);
  if (d) { seaBlocks.delete(key); seaBlocks.set(key, d); return d; }
  const S = BLOCK + 2 * REACH, h = lattice(bx * BLOCK - REACH, bz * BLOCK - REACH, S, S);
  const f = new Float32Array(S * S);
  for (let i = 0; i < S * S; i++) f[i] = h[i] < 0 ? 0 : SEA_REACH;
  // Two-pass chamfer distance (straight steps 1 cell, diagonals sqrt 2).
  const a = CELL, b = CELL * Math.SQRT2;
  for (let j = 0; j < S; j++) for (let k = 0; k < S; k++) {
    const i = j * S + k; let v = f[i];
    if (k > 0) v = Math.min(v, f[i - 1] + a);
    if (j > 0) {
      v = Math.min(v, f[i - S] + a);
      if (k > 0) v = Math.min(v, f[i - S - 1] + b);
      if (k < S - 1) v = Math.min(v, f[i - S + 1] + b);
    }
    f[i] = v;
  }
  for (let j = S - 1; j >= 0; j--) for (let k = S - 1; k >= 0; k--) {
    const i = j * S + k; let v = f[i];
    if (k < S - 1) v = Math.min(v, f[i + 1] + a);
    if (j < S - 1) {
      v = Math.min(v, f[i + S] + a);
      if (k < S - 1) v = Math.min(v, f[i + S + 1] + b);
      if (k > 0) v = Math.min(v, f[i + S - 1] + b);
    }
    f[i] = v;
  }
  d = new Float32Array(BLOCK * BLOCK);
  for (let j = 0; j < BLOCK; j++) for (let k = 0; k < BLOCK; k++) d[j * BLOCK + k] = Math.min(SEA_REACH, f[(j + REACH) * S + k + REACH]);
  seaBlocks.set(key, d);
  if (seaBlocks.size > 600) seaBlocks.delete(seaBlocks.keys().next().value);
  return d;
}
const seaAt = (gx, gz) => {
  const bx = Math.floor(gx / BLOCK), bz = Math.floor(gz / BLOCK);
  return seaBlock(bx, bz)[(gz - bz * BLOCK) * BLOCK + gx - bx * BLOCK];
};
// Smoothly interpolated distance to the sea at any point.
export function seaDistance(x, z) {
  const fx = x / CELL, fz = z / CELL, gx = Math.floor(fx), gz = Math.floor(fz), u = fx - gx, v = fz - gz;
  return (seaAt(gx, gz) * (1 - u) + seaAt(gx + 1, gz) * u) * (1 - v) + (seaAt(gx, gz + 1) * (1 - u) + seaAt(gx + 1, gz + 1) * u) * v;
}

export function buildTile(tx, tz) {
  const ox = tx * TILE - APRON, oz = tz * TILE - APRON;
  const h = lattice(ox / CELL, oz / CELL, CELLS, CELLS);

  // 1. Priority flood from the apron's rim and from the sea.
  const F = new Float64Array(COUNT), done = new Uint8Array(COUNT), order = new Int32Array(COUNT);
  const heap = new Heap(COUNT, F);
  for (let i = 0; i < COUNT; i++) {
    const k = i % CELLS, j = (i / CELLS) | 0;
    if (h[i] <= 0 || k === 0 || j === 0 || k === CELLS - 1 || j === CELLS - 1) { F[i] = h[i]; done[i] = 1; heap.push(i); }
  }
  let n = 0;
  while (heap.n) {
    const c = heap.pop(); order[n++] = c;
    const k = c % CELLS, j = (c / CELLS) | 0;
    for (let d = 0; d < 8; d++) {
      const kk = k + NX[d], jj = j + NZ[d];
      if (kk < 0 || jj < 0 || kk >= CELLS || jj >= CELLS) continue;
      const m = jj * CELLS + kk;
      if (done[m]) continue;
      done[m] = 1;
      F[m] = Math.max(h[m], F[c] + 1e-4 * ND[d]);
      heap.push(m);
    }
  }

  // 2. Steepest descent on the filled surface, then decayed accumulation.
  const to = new Int32Array(COUNT).fill(-1), acc = new Float32Array(COUNT);
  for (let i = 0; i < COUNT; i++) {
    if (h[i] <= 0) continue;
    const k = i % CELLS, j = (i / CELLS) | 0;
    let best = 0, bi = -1;
    for (let d = 0; d < 8; d++) {
      const kk = k + NX[d], jj = j + NZ[d];
      if (kk < 0 || jj < 0 || kk >= CELLS || jj >= CELLS) continue;
      const m = jj * CELLS + kk, s = (F[i] - F[m]) / ND[d];
      if (s > best) { best = s; bi = m; }
    }
    to[i] = bi;
  }
  const fade = [Math.exp(-CELL / DECAY), Math.exp(-CELL * Math.SQRT2 / DECAY)];
  for (let q = COUNT - 1; q >= 0; q--) {
    const i = order[q];
    acc[i] += CELL * CELL * wetness(h[i]);
    const r = to[i];
    if (r >= 0) acc[r] += acc[i] * fade[(r - i === 1 || i - r === 1 || r - i === CELLS || i - r === CELLS) ? 0 : 1];
  }

  // 3. Lakes: connected filled cells, levelled by water balance.
  const lakeId = new Int32Array(COUNT).fill(-1), levels = [], closed = [];
  const stack = new Int32Array(COUNT);
  for (let s = 0; s < COUNT; s++) {
    if (lakeId[s] >= 0 || F[s] - h[s] < LAKE_DEPTH || h[s] <= 0) continue;
    const id = levels.length, cells = [];
    let top = 0, spill = Infinity, inflow = 0, rim = false;
    stack[top++] = s; lakeId[s] = id;
    while (top) {
      const c = stack[--top]; cells.push(c);
      spill = Math.min(spill, F[c]); inflow = Math.max(inflow, acc[c]);
      const k = c % CELLS, j = (c / CELLS) | 0;
      if (k < 2 || j < 2 || k > CELLS - 3 || j > CELLS - 3) rim = true;
      for (let d = 0; d < 8; d++) {
        const kk = k + NX[d], jj = j + NZ[d];
        if (kk < 0 || jj < 0 || kk >= CELLS || jj >= CELLS) continue;
        const m = jj * CELLS + kk;
        if (lakeId[m] < 0 && F[m] - h[m] > 1e-3 && h[m] > 0) { lakeId[m] = id; stack[top++] = m; }
      }
    }
    // Area at each candidate level: the lake settles where evaporation from
    // its surface balances what flows in.
    const depths = cells.map(c => h[c]).sort((a, b) => a - b);
    const maxArea = Math.max(1, inflow / (EVAPORATION * CELL * CELL));
    // Settle a hand's breadth below the lip so flat ground just outside
    // the basin never floods between the 8 m samples.
    let level = spill - 0.12;
    if (depths.length > maxArea) level = Math.min(level, depths[Math.max(0, Math.floor(maxArea) - 1)] + 0.05);
    if (level - depths[0] < LAKE_DEPTH) level = -Infinity;
    let wetCells = 0;
    for (const v of depths) if (v < level) wetCells++;
    if (wetCells < 3) level = -Infinity;
    levels.push(rim ? -Infinity : level);
    closed.push(level < spill - 0.2);
  }

  // A lake that never fills to its lip has no outflow: gather the flow again,
  // this time letting such lakes swallow everything that reaches them.
  acc.fill(0);
  for (let q = COUNT - 1; q >= 0; q--) {
    const i = order[q];
    acc[i] += CELL * CELL * wetness(h[i]);
    const r = to[i];
    if (r < 0) continue;
    if (lakeId[i] >= 0 && closed[lakeId[i]] && lakeId[r] !== lakeId[i]) continue;
    acc[r] += acc[i] * fade[(r - i === 1 || i - r === 1 || r - i === CELLS || i - r === CELLS) ? 0 : 1];
  }

  // Lake surface per cell (only cells inside a lake's basin).
  const lake = new Float32Array(COUNT).fill(-1e4);
  for (let i = 0; i < COUNT; i++) if (lakeId[i] >= 0 && levels[lakeId[i]] > -1e3) lake[i] = levels[lakeId[i]];

  // 4. Streams. A cell is a channel once its catchment passes the threshold;
  // each channel is traced downhill until it meets water or another channel.
  const isLakeCell = i => lake[i] > -1e3 && lake[i] > h[i];
  const chan = new Uint8Array(COUNT);
  // Hollows: filled ground deeper than a lake needs to be. A stream ends where
  // it runs into one and a new one starts at its lip, rather than cutting
  // a trench through the rim.
  const hollow = i => F[i] - h[i] > LAKE_DEPTH;
  for (let i = 0; i < COUNT; i++) if (acc[i] > STREAM_START && h[i] > 0 && !isLakeCell(i) && !hollow(i)) chan[i] = 1;
  const hasDonor = new Uint8Array(COUNT);
  for (let i = 0; i < COUNT; i++) if (chan[i] && to[i] >= 0) hasDonor[to[i]] = 1;
  const visited = new Int32Array(COUNT).fill(-1);
  const lines = [];
  for (let q = COUNT - 1; q >= 0; q--) {
    const s = order[q];
    if (!chan[s] || hasDonor[s] || visited[s] >= 0) continue;
    const pts = [];
    let c = s, end = 'rim';
    for (;;) {
      if (visited[c] >= 0) { end = 'join'; pts.push(c); break; }
      if (h[c] <= 0) { end = 'sea'; pts.push(c); break; }
      if (isLakeCell(c)) { end = 'lake'; pts.push(c); break; }
      if (hollow(c)) { end = 'hollow'; break; }
      visited[c] = lines.length; pts.push(c);
      const r = to[c];
      if (r < 0) break;
      c = r;
    }
    if (pts.length >= 3) lines.push({pts, mouth: end === 'sea' || end === 'lake'});
  }

  return {tx, tz, ox, oz, h, acc, lake, lines: lines.map(L => shapeLine(L.pts, L.mouth, h, acc, ox, oz))};
}

// Turn a chain of grid cells into a smooth, meandering polyline carrying a
// water surface height, width and depth at every point.
function shapeLine(cells, mouth, h, acc, ox, oz) {
  let pts = cells.map(c => [ox + (c % CELLS) * CELL, oz + ((c / CELLS) | 0) * CELL, acc[c], h[c]]);
  for (let it = 0; it < 3; it++) {
    const out = [pts[0]];
    for (let i = 0; i < pts.length - 1; i++) {
      const a = pts[i], b = pts[i + 1];
      out.push(a.map((v, k) => v * 0.75 + b[k] * 0.25), a.map((v, k) => v * 0.25 + b[k] * 0.75));
    }
    out.push(pts[pts.length - 1]);
    pts = out;
  }
  // Meander: a gentle sideways wander, stronger on flat ground, none at the ends.
  const n = pts.length, xs = new Float32Array(n), zs = new Float32Array(n);
  for (let i = 0; i < n; i++) {
    const p = pts[i], a = pts[Math.max(0, i - 1)], b = pts[Math.min(n - 1, i + 1)];
    let tx = b[0] - a[0], tz = b[1] - a[1]; const l = Math.hypot(tx, tz) || 1; tx /= l; tz /= l;
    const drop = Math.abs(b[3] - a[3]) / Math.max(1, Math.hypot(b[0] - a[0], b[1] - a[1]));
    const ends = Math.min(1, i / 6, (n - 1 - i) / 6);
    const m = ends * 5.5 * Math.max(0, 1 - drop * 7) * (noise(p[0] / 41, p[1] / 41, SEED) + 0.7 * noise(p[0] / 97, p[1] / 97, SEED + 1));
    xs[i] = p[0] - tz * m; zs[i] = p[1] + tx * m;
  }
  // Water surface: the ground below, never rising downstream.
  const out = [];
  let level = Infinity;
  for (let i = 0; i < n; i++) {
    const q = pts[i][2];
    const r = Math.max(0, Math.sqrt(q) - Math.sqrt(STREAM_START));
    const width = Math.min(16, 0.8 + 0.012 * r) * (1 + 0.45 * noise(xs[i] / 19, zs[i] / 19, SEED + 2));
    let depth = Math.min(1.7, 0.16 + 0.0028 * r), spread = 1;
    // At a mouth the channel shoals and spreads out into the still water.
    if (mouth) { const f = Math.min(1, (n - 1 - i) / 48); depth *= 0.3 + 0.7 * f; spread = 1.6 - 0.6 * f; }
    const ground = macroHeight(xs[i], zs[i]);
    level = Math.min(level, ground - depth * 0.35);
    out.push(xs[i], zs[i], level, width * spread, depth);
  }
  return new Float32Array(out);
}
