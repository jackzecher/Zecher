// Builds one chunk of ground and the water lying on it. Runs in workers.
//
// Every vertex carries its own height and the height the next coarser level
// would give at the same spot, so the GPU can slide between the two with
// distance and neighbouring chunks of different detail always meet.
// Streams are cut into the ground here, using the tile's stream lines, and
// each vertex records the water surface above it (the sea, a lake or a
// stream) so shorelines fall exactly where water meets the drawn ground.
import {macroHeight, microHeight, G} from './terrain.js';
import {buildTile, seaDistance, SEA_REACH, TILE, CELL, APRON} from './hydrology.js';
import {QUADS, chunkSize, CARVE_LEVEL, LAKE_LEVEL, SUN} from './world.js';

const N = QUADS + 1, P = N + 4;            // vertices per side, padded side
const SKIRT = 20000;                       // skirt marker; matches the ground vertex shader
const tiles = new Map();

function tileFor(tx, tz) {
  const key = tx + ',' + tz;
  let t = tiles.get(key);
  if (t) { tiles.delete(key); tiles.set(key, t); return t; }
  t = prepare(buildTile(tx, tz));
  tiles.set(key, t);
  if (tiles.size > 10) tiles.delete(tiles.keys().next().value);
  return t;
}
export const hasTile = (tx, tz) => tiles.has(tx + ',' + tz);
export const warmTile = (tx, tz) => { tileFor(tx, tz); };

// A coarse spatial index of stream segments over the tile's square.
const HC = 16, PAD = 64, HN = (TILE + 2 * PAD) / HC;
function prepare(T) {
  const cells = Array.from({length: HN * HN}, () => []);
  const segs = [];
  const x0 = T.tx * TILE - PAD, z0 = T.tz * TILE - PAD;
  for (const L of T.lines) {
    for (let k = 0; k + 5 < L.length; k += 5) {
      const reach = Math.max(L[k + 3], L[k + 8]) * 0.5 + 16;
      const ax = L[k], az = L[k + 1], bx = L[k + 5], bz = L[k + 6];
      const i0 = Math.max(0, Math.floor((Math.min(ax, bx) - reach - x0) / HC)), i1 = Math.min(HN - 1, Math.floor((Math.max(ax, bx) + reach - x0) / HC));
      const j0 = Math.max(0, Math.floor((Math.min(az, bz) - reach - z0) / HC)), j1 = Math.min(HN - 1, Math.floor((Math.max(az, bz) + reach - z0) / HC));
      if (i0 > i1 || j0 > j1) continue;
      const id = segs.length / 2;
      segs.push(L, k);
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) cells[j * HN + i].push(id);
    }
  }
  return {T, cells, segs, x0, z0};
}

const smin = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * 0.25; };

// Cut the channel into ground height h at (x, z). Fills C with the carved
// height and, near water, the stream surface and its flow.
const C = {h: 0, half: 0, w: -1e4, fx: 0, fz: 0, bank: 0};
function carve(t, x, z, h, near) {
  C.h = h; C.half = 0; C.w = -1e4; C.fx = 0; C.fz = 0; C.bank = 0;
  const i = Math.floor((x - t.x0) / HC), j = Math.floor((z - t.z0) / HC);
  if (i < 0 || j < 0 || i >= HN || j >= HN) return;
  const list = t.cells[j * HN + i];
  let best = Infinity, bd = 0, ba = 0, bl = 0, bdx = 0, bdz = 0, bs = 0;
  for (let n = 0; n < list.length; n++) {
    const L = t.segs[list[n] * 2], k = t.segs[list[n] * 2 + 1];
    const ax = L[k], az = L[k + 1], ex = L[k + 5] - ax, ez = L[k + 6] - az;
    const len2 = ex * ex + ez * ez || 1e-6;
    const u = Math.min(1, Math.max(0, ((x - ax) * ex + (z - az) * ez) / len2));
    const d = Math.hypot(x - ax - ex * u, z - az - ez * u);
    const lvl = L[k + 2] + (L[k + 7] - L[k + 2]) * u;
    const a = 0.5 * (L[k + 3] + (L[k + 8] - L[k + 3]) * u), D = L[k + 4] + (L[k + 9] - L[k + 4]) * u;
    if (d > a + 16) continue;
    const q = d / a, prof = q < 1 ? lvl - D * (1 - q * q) : lvl + (d - a) * 0.55;
    if (prof < best) {
      best = prof; bd = d; ba = a; bl = lvl;
      const len = Math.sqrt(len2); bdx = ex / len; bdz = ez / len;
      bs = Math.max(0, L[k + 2] - L[k + 7]) / len;
    }
  }
  if (best === Infinity) return;
  C.h = smin(h, best, 0.9); C.half = ba;
  C.bank = bd < ba ? 1 : Math.max(0, 1 - (bd - ba) / (1.2 + ba * 0.6));
  if (bd < ba + near) {
    C.w = bd < ba ? bl : Math.min(bl, C.h - 0.03);
    const speed = Math.min(2.4, 0.35 + bs * 40);
    C.fx = bdx * speed; C.fz = bdz * speed;
  }
}

// The lake near (x, z). L.level: the surface of the nearest lake within
// reach (so shore triangles see it); L.member: whether one of the four
// cells around the point lies in that lake's basin. Water may only stand
// where both hold, which keeps a lake from spilling down its own outlet.
const L = {level: -1e4, member: false};
function lakeAt(t, x, z, reach) {
  const T = t.T, n = (TILE + 2 * APRON) / CELL + 1;
  const fx = (x - T.ox) / CELL, fz = (z - T.oz) / CELL;
  const ci = Math.floor(fx), cj = Math.floor(fz);
  L.level = -1e4; L.member = false;
  if (ci < 0 || cj < 0 || ci >= n - 1 || cj >= n - 1) return L;
  for (let j = cj; j <= cj + 1; j++) for (let i = ci; i <= ci + 1; i++) {
    const v = T.lake[j * n + i];
    if (v > L.level) { L.level = v; L.member = true; }
  }
  if (L.member) return L;
  for (let j = Math.max(0, cj - reach); j <= Math.min(n - 1, cj + 1 + reach); j++)
    for (let i = Math.max(0, ci - reach); i <= Math.min(n - 1, ci + 1 + reach); i++) L.level = Math.max(L.level, T.lake[j * n + i]);
  return L;
}

// Fraction of sunlight reaching (x, z, h): walk toward the sun and find how
// high the land rises against it. Soft edges stand in for the sun's width.
const tanSun = SUN[1] / Math.hypot(SUN[0], SUN[2]);
const sdx = SUN[0] / Math.hypot(SUN[0], SUN[2]), sdz = SUN[2] / Math.hypot(SUN[0], SUN[2]);
function sunlight(x, z, h, spacing) {
  let horizon = -1;
  for (let d = 2.5; d < 1400; d *= 1.55) {
    const t = (macroHeight(x + sdx * d, z + sdz * d) - h) / d;
    if (t > horizon) { horizon = t; if (horizon > tanSun + 0.08) break; }
  }
  const s = Math.min(1, Math.max(0, (tanSun + 0.06 - horizon) / 0.12));
  return s * s * (3 - 2 * s);
}

// How much of a channel's cut a level keeps: all of it where the grid can
// hold the channel, fading as cells grow wider than it (far away, the
// stream is drawn as a ribbon instead), and none past the levels with water.
const cutAt = (level, half) => level <= CARVE_LEVEL ? 1 : level > LAKE_LEVEL ? 0 : Math.min(1, 3.2 * half * QUADS / chunkSize(level));

export function buildChunk(level, ix, iz) {
  const size = chunkSize(level), s = size / QUADS, x0 = ix * size, z0 = iz * size;
  const tx = Math.floor(x0 / TILE), tz = Math.floor(z0 / TILE);
  const t = level <= LAKE_LEVEL ? tileFor(tx, tz) : null;
  // Channels are cut at every level that has water data; stream water
  // itself is only part of the grid close up.
  const carving = !!t, streams = level <= CARVE_LEVEL;

  // Heights on a grid padded by two cells for normals and coarse normals.
  // HC holds, at even vertices, the height the next level builds there:
  // what this level blends into, so the two always meet exactly.
  const H = new Float64Array(P * P), HC = new Float64Array(P * P), slope = new Float32Array(P * P);
  const W = new Float32Array(N * N), FX = new Float32Array(N * N), FZ = new Float32Array(N * N), kind = new Uint8Array(N * N);
  const bank = new Float32Array(N * N), RAW = new Float32Array(N * N);
  for (let j = 0; j < P; j++) {
    for (let i = 0; i < P; i++) {
      const x = x0 + (i - 2) * s, z = z0 + (j - 2) * s;
      const m = macroHeight(x, z);
      const sl = Math.hypot(G.x, G.z);
      const raw = m + microHeight(x, z, sl, m);
      let h = raw, hc = raw;
      slope[j * P + i] = sl;
      const inside = i >= 2 && j >= 2 && i < N + 2 && j < N + 2, v = (j - 2) * N + (i - 2);
      if (inside) RAW[v] = raw;
      let stream = -1e4;
      if (carving) {
        carve(t, x, z, raw, 2 * s + 1);
        if (C.half > 0) {
          h = raw + (C.h - raw) * cutAt(level, C.half);
          hc = raw + (C.h - raw) * cutAt(level + 1, C.half);
        }
        if (inside) {
          bank[v] = streams ? C.bank : 0;
          if (streams && C.w > -1e3) { stream = C.w; FX[v] = C.fx; FZ[v] = C.fz; }
        }
      }
      H[j * P + i] = h; HC[j * P + i] = hc;
      if (inside) {
        // Lakes and the sea cover only ground whose broad shape lies below
        // their surface; small bumps and dips outside never flood.
        const near = t ? lakeAt(t, x, z, Math.ceil(s / CELL) + 1) : null;
        const lake = near && near.level > 0;
        const level = lake ? near.level : 0;
        const allowed = lake ? near.member : true;
        // Within a lake's basin, any ground below its surface is under water
        // (judged before channels are cut, so a channel can't carry a lake
        // out of its basin); the sea also needs the broad shape below, so
        // dips behind a beach stay dry.
        const standing = allowed && (lake ? raw < level : m < level);
        // Where a stream runs into a lake or the sea, the higher surface wins.
        if (stream > -1e3 && !(standing && level >= stream)) { W[v] = stream; kind[v] = 2; }
        else {
          kind[v] = lake ? 1 : 0;
          W[v] = standing || h >= level ? level : h - 0.02;
          FX[v] = FZ[v] = 0;
        }
        // Shore shading by height above the lake alone, so it follows the
        // ground's contours rather than the basin's 8 m cells.
        if (lake) bank[v] = Math.max(bank[v], Math.min(1, Math.max(0, 1 - (m - level) / 0.9)));
      }
    }
  }

  // Vertex attributes for the ground, plus a skirt hanging from the border.
  const skirt = 4 * QUADS, V = N * N + 2 * skirt;
  const pos = new Float32Array(V * 3), morph = new Float32Array(V), nrm = new Int8Array(V * 4);
  const water = new Float32Array(V), waterC = new Float32Array(V), shade = new Uint8Array(V * 4), coast = new Uint8Array(V);
  const at = (i, j) => H[(j + 2) * P + i + 2];
  // The coarser level, as seen from this vertex: odd vertices slide onto
  // the even vertex below them (the shader moves them there with distance),
  // so a fully blended chunk is exactly the next level's mesh, corner for
  // corner, with no T-junctions along its edges.
  const atC = (i, j) => HC[(j + 2) * P + i + 2];
  const coarse = (i, j) => atC(i - (i & 1), j - (j & 1));
  const normal = (f, i, j, r) => {
    const nx = -(f(i + r, j) - f(i - r, j)) / (2 * r * s), nz = -(f(i, j + r) - f(i, j - r)) / (2 * r * s);
    const l = Math.hypot(nx, 1, nz);
    return [nx / l, nz / l];
  };
  const fine = [], coarseN = [];
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    fine.push(normal(at, i, j, 1));
    coarseN.push(normal(atC, i - (i & 1), j - (j & 1), 2));
  }
  const q8 = v => Math.max(-127, Math.min(127, Math.round(v * 127)));
  const write = (v, i, j, drop) => {
    // drop < 0 marks a ground vertex; drop >= 0 a skirt vertex that far down.
    const g = j * N + i, h = at(i, j) - Math.max(0, drop), hc = coarse(i, j) - Math.max(0, drop);
    // World coordinates, so a vertex shared by two chunks is bit-identical in
    // both and their edges rasterise without hairline gaps.
    pos[v * 3] = x0 + i * s; pos[v * 3 + 1] = h; pos[v * 3 + 2] = z0 + j * s;
    morph[v] = hc;
    nrm[v * 4] = q8(fine[g][0]); nrm[v * 4 + 1] = q8(fine[g][1]); nrm[v * 4 + 2] = q8(coarseN[g][0]); nrm[v * 4 + 3] = q8(coarseN[g][1]);
    // Skirt vertices keep their water level, offset by SKIRT so the shader can
    // tell them apart; under water they must shade like the bed around them.
    water[v] = drop >= 0 ? W[g] - SKIRT : W[g];
    // The coarser level's water surface here, blended like the height.
    const wc = W[(j - (j & 1)) * N + i - (i & 1)];
    waterC[v] = drop >= 0 ? wc - SKIRT : wc;
  };
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) write(j * N + i, i, j, -1);

  // Light: sunlight by horizon search, and a broad hollow-darkening term.
  const sun = new Float32Array(N * N);
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const g = j * N + i, x = x0 + i * s, z = z0 + j * s;
    // From the ground before channels are cut: a channel's own walls would
    // otherwise shade it in a vertex-by-vertex saw-tooth.
    sun[g] = sunlight(x, z, Math.max(at(i, j), RAW[g]) + 0.3, s);
    // Broad hollows only, measured the same way at every level of detail so
    // neighbouring chunks agree along their shared edges.
    const m0 = macroHeight(x, z);
    let hollow = 0;
    for (const r of [7, 26]) {
      const around = (macroHeight(x + r, z) + macroHeight(x - r, z) + macroHeight(x, z + r) + macroHeight(x, z - r)) * 0.25;
      hollow += Math.max(0, around - m0) / r * 1.4;
    }
    // Nearness to the sea, for beaches. Far detail levels only mark the
    // water's edge itself, where a beach is a pixel or two wide anyway.
    const sea = m0 <= 0 ? 0 : m0 > 9 ? SEA_REACH : level <= LAKE_LEVEL ? seaDistance(x, z) : m0 < 0.8 ? 0 : SEA_REACH;
    coast[g] = Math.round(255 * (1 - sea / SEA_REACH));
    shade[g * 4] = Math.round(sun[g] * 255);
    shade[g * 4 + 1] = Math.round(255 * Math.max(0.35, 1 - hollow));
    shade[g * 4 + 2] = Math.round(bank[g] * 255);
    shade[g * 4 + 3] = kind[g] * 120;
  }

  let v = N * N;
  const border = [];
  for (let i = 0; i < QUADS; i++) border.push([i, 0]);
  for (let j = 0; j < QUADS; j++) border.push([QUADS, j]);
  for (let i = QUADS; i > 0; i--) border.push([i, QUADS]);
  for (let j = QUADS; j > 0; j--) border.push([0, j]);
  // Skirt: a top row (pushed just under the surface by the shader, so it
  // never competes with the ground for the same pixels) and a bottom row.
  const drop = 2 * s + 1;
  for (const d of [0, drop]) for (const [i, j] of border) {
    write(v, i, j, d);
    const g = j * N + i;
    shade.set(shade.subarray(g * 4, g * 4 + 4), v * 4);
    coast[v] = coast[g];
    v++;
  }

  // Water: the same grid, keeping only triangles with a wet corner.
  const parts = [[], [], [], []];
  const wet = g => W[g] > at(g % N, (g / N) | 0) + 0.002;
  for (let j = 0; j < QUADS; j++) for (let i = 0; i < QUADS; i++) {
    const a = j * N + i, b = a + 1, c = a + N, d = c + 1, list = parts[(i < HALF ? 0 : 1) + (j < HALF ? 0 : 2)];
    if (wet(a) || wet(c) || wet(d)) list.push(a, c, d);
    if (wet(a) || wet(d) || wet(b)) list.push(a, d, b);
  }
  // Grid vertices first; far chunks then add their streams as ribbons.
  const vx = [], vt = [], vf = [];
  for (let g = 0; g < N * N; g++) {
    const i = g % N, j = (g / N) | 0;
    vx.push(x0 + i * s, W[g], z0 + j * s);
    // Ground below, the coarser level's ground, and the coarser level's
    // water surface (so streams blend between detail levels without gaps).
    vt.push(at(i, j), coarse(i, j), W[(j - (j & 1)) * N + i - (i & 1)]);
    vf.push(q8(FX[g] / 2.5), q8(FZ[g] / 2.5), kind[g] * 60, q8(sun[g]));
  }
  if (t && !streams) ribbons(t.T.lines, level, x0, z0, size, s, sun, vx, vt, vf, parts);
  const wetIdx = parts.flat();
  let waterMesh = null;
  if (wetIdx.length) {
    const count = vx.length / 3;
    waterMesh = {pos: new Float32Array(vx), terrain: new Float32Array(vt), flow: new Int8Array(vf),
      index: count > 65535 ? new Uint32Array(wetIdx) : new Uint16Array(wetIdx), parts: parts.map(p => p.length)};
  }

  let minY = Infinity, maxY = -Infinity;
  for (let g = 0; g < N * N; g++) { const h = pos[g * 3 + 1]; if (h < minY) minY = h; if (h > maxY) maxY = h; }
  return {level, ix, iz, x0, z0, size, minY, maxY, ground: {pos, morph, nrm, water, waterC, shade, coast}, water: waterMesh};
}

// Streams on far chunks, whose cells are too coarse to hold them: a ribbon
// of three vertices across (bank, middle, bank) along each stream line,
// sorted into the chunk's quarters like the rest of its water.
const RIBBON = 100000;                     // marker; matches the water vertex shader
function ribbons(lines, level, x0, z0, size, s, sun, vx, vt, vf, parts) {
  const step = 1 << Math.max(0, level - 2); // line points are about 1 m apart
  const cs = size / 2, q8 = v => Math.max(-127, Math.min(127, Math.round(v * 127)));
  const sunAt = (x, z) => sun[Math.max(0, Math.min(QUADS, Math.round((z - z0) / s))) * N + Math.max(0, Math.min(QUADS, Math.round((x - x0) / s)))];
  for (const L of lines) {
    const n = L.length / 5;
    let prev = -1;
    for (let p = 0; p < n; p += step) {
      const k = p + step < n ? p : n - 1;
      const x = L[k * 5], z = L[k * 5 + 1], lvl = L[k * 5 + 2], half = L[k * 5 + 3] * 0.55, depth = Math.max(0.6, L[k * 5 + 4]);
      const a = Math.max(0, k - step), b = Math.min(n - 1, k + step);
      let tx = L[b * 5] - L[a * 5], tz = L[b * 5 + 1] - L[a * 5 + 1];
      const len = Math.hypot(tx, tz) || 1; tx /= len; tz /= len;
      const speed = Math.min(2.4, 0.35 + Math.max(0, L[a * 5 + 2] - L[b * 5 + 2]) / len * 40);
      const base = vx.length / 3, light = q8(sunAt(x, z));
      for (let e = -1; e <= 1; e++) {
        // The bank vertices also carry their offset from the middle, so the
        // shader can widen a far stream to stay a couple of pixels across.
        vx.push(x - tz * half * e, lvl, z + tx * half * e);
        vt.push(lvl - (e === 0 ? depth : 0) - RIBBON, -tz * half * e, tx * half * e);
        vf.push(q8(tx * speed / 2.5), q8(tz * speed / 2.5), 120, light);
      }
      if (prev >= 0) {
        const mx = (x + L[prev * 5]) / 2, mz = (z + L[prev * 5 + 1]) / 2;
        if (mx >= x0 && mz >= z0 && mx < x0 + size && mz < z0 + size) {
          const list = parts[(mx - x0 < cs ? 0 : 1) + (mz - z0 < cs ? 0 : 2)], o = base - 3;
          for (const [A, B, C] of [[o, o + 1, base], [o + 1, base + 1, base], [o + 1, o + 2, base + 1], [o + 2, base + 2, base + 1]]) {
            // Face upward, like the rest of the water.
            const ux = vx[B * 3] - vx[A * 3], uz = vx[B * 3 + 2] - vx[A * 3 + 2], wx = vx[C * 3] - vx[A * 3], wz = vx[C * 3 + 2] - vx[A * 3 + 2];
            if (uz * wx - ux * wz > 0) list.push(A, B, C); else list.push(A, C, B);
          }
        }
      }
      prev = k;
      if (k === n - 1) break;
    }
  }
}

// The triangle list shared by every chunk: grid, then skirt.
// The triangle list shared by every chunk, ordered by quarter (each quarter's
// grid, then its stretch of skirt) so a chunk can draw just some quarters.
export const HALF = QUADS / 2;
export function chunkIndex() {
  const quarters = [[], [], [], []];
  const q = (i, j) => (i < HALF ? 0 : 1) + (j < HALF ? 0 : 2);
  for (let j = 0; j < QUADS; j++) for (let i = 0; i < QUADS; i++) {
    const a = j * N + i, b = a + 1, c = a + N, d = c + 1;
    quarters[q(i, j)].push(a, c, d, a, d, b);
  }
  const ring = [];
  for (let i = 0; i < QUADS; i++) ring.push([i, 0]);
  for (let j = 0; j < QUADS; j++) ring.push([QUADS, j]);
  for (let i = QUADS; i > 0; i--) ring.push([i, QUADS]);
  for (let j = QUADS; j > 0; j--) ring.push([0, j]);
  const base = N * N, R = ring.length;
  for (let k = 0; k < R; k++) {
    const [ia, ja] = ring[k], [ib, jb] = ring[(k + 1) % R];
    const a = base + k, b = base + (k + 1) % R, sa = base + R + k, sb = base + R + (k + 1) % R;
    quarters[q((ia + ib) / 2, (ja + jb) / 2)].push(a, b, sb, a, sb, sa);
  }
  return {index: new Uint16Array(quarters.flat()), quarter: quarters[0].length};
}
