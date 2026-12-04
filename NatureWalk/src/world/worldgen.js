// Nature Walk world generator.
// A pure function of the seed: heights, climate, water and rare landforms
// for any (x, z) in metres. Everything visual is derived from these fields.
import {Noise2D} from '../core/noise.js';
import {hashUnit, rngFor, clamp, smoothstep, lerp} from '../core/random.js';
import {channelLane, DRAINAGE_SECTION, mainChannel, STREAM_SAMPLE_STEP, tributary, valleyHeight} from './drainage.js';

export const GENERATOR_REVISION = 10;
const HYDRO = DRAINAGE_SECTION;
const FEATURE = 1024;       // rare landform region size (m)
const GRID = 32;            // water influence lookup cell (m)
const STEP = STREAM_SAMPLE_STEP;

const POND_SLICES = 128;
const TAU = Math.PI * 2;

function jointOffset(s, seed) {
  const block = Math.floor(s);
  const edge = smoothstep(0.61, 0.94, s - block);
  return lerp(hashUnit(block, seed), hashUnit(block + 1, seed), edge) * 2 - 1;
}

export function brookSurface(b, k, t) {
  if (!b.falls[k]) {
    // Runoff loses height in short riffles separated by quieter pools.
    const runout = b.runout[k];
    const grade = runout ? lerp(t, smoothstep(0.34, 0.81, t), runout * 0.84) : t;
    return lerp(b.level[k], b.level[k + 1], grade);
  }
  // A shallow run-up, a concentrated drop beyond the lip, and a short
  // run-out. This same profile drives the ground, water and wading depth.
  const falling = clamp((t - 0.23) / 0.60, 0, 1);
  return lerp(b.level[k], b.level[k + 1], 0.09 * t + 0.91 * falling * falling);
}

export function brookHalfWidth(b, k, t) {
  const shoulder = b.runout[k] * 0.62 * smoothstep(0, 0.30, t) * (1 - smoothstep(0.45, 1, t));
  return lerp(b.width[k], b.width[k + 1], t) * (1 + shoulder);
}

export function brookBankWidth(b, k, t, side) {
  const skew = lerp(b.skew[k], b.skew[k + 1], t);
  const s = (k + t) * STEP + (b.side ? 0 : b.section * HYDRO);
  const wave = Math.sin(s * 0.83 + side * 1.9) * 0.073 + Math.sin(s * 1.74 + side * 3.8) * 0.035;
  return brookHalfWidth(b, k, t) * (1 + skew * side + wave);
}

function pondShoreSample(p, angle, channel) {
  const u = ((angle / TAU % 1 + 1) % 1) * POND_SLICES;
  const i = Math.floor(u), next = (i + 1) % POND_SLICES;
  return lerp(p.shore[i * 2 + channel], p.shore[next * 2 + channel], u - i);
}

export class WorldGen {
  constructor(seed) {
    this.seed = seed >>> 0;
    const s = this.seed;
    this.nMacro = new Noise2D(s ^ 0x1a2b3c);
    this.nHills = new Noise2D(s ^ 0x55aa11);
    this.nRidge = new Noise2D(s ^ 0x9e3779);
    this.nDetail = new Noise2D(s ^ 0x31415);
    this.nWarp = new Noise2D(s ^ 0x777777);
    this.nClimate = new Noise2D(s ^ 0xc11a7e);
    this.nOpen = new Noise2D(s ^ 0x0be4);
    this.nSpecies = new Noise2D(s ^ 0x5bec1e);
    this.nMisc = new Noise2D(s ^ 0xabcdef);
    this.featureRegions = new Map();
    this.hydroRegions = new Map();
    this.hydroReady = new Set();
    this.waterGrid = new Map();
    this.brooks = [];
    this.ponds = [];
    this._climate = {};
  }

  // ---------------------------------------------------------------- climate
  // All fields are 0..1. Cheap enough to evaluate per vertex.
  climate(x, z, o = this._climate) {
    const n = this.nClimate, m = this.nMisc;
    const macro = this.nMacro.fbm(x / 2600, z / 2600, 3);
    const elev = clamp(0.5 + macro * 0.65, 0, 1);
    o.elev = elev;
    o.moist = clamp(0.5 + 0.55 * n.fbm(x / 1100 + 3.1, z / 1100 - 7.4, 3) - (elev - 0.5) * 0.35, 0, 1);
    o.rock = smoothstep(0.32, 0.78, 0.55 * (0.5 + 0.5 * n.fbm(x / 760 - 11, z / 760 + 5, 3)) + 0.55 * elev);
    const openBase = this.nOpen.fbm(x / 430, z / 430, 3) * 0.85 + this.nOpen.get(x / 140 + 9, z / 140 - 2) * 0.22;
    o.open = smoothstep(0.12, 0.36, openBase + 0.12 * (0.5 - o.moist));
    // Small glades within the forest.
    const glade = smoothstep(0.58, 0.78, m.get(x / 85 + 40, z / 85 - 17));
    o.glade = glade;
    o.conifer = smoothstep(0.42, 0.72, 0.45 * (0.5 + 0.5 * this.nSpecies.fbm(x / 640, z / 640, 2)) + 0.45 * elev + 0.25 * o.rock);
    o.birch = smoothstep(0.25, 0.6, this.nSpecies.fbm(x / 410 + 21, z / 410 - 13, 2));
    o.mature = clamp(0.5 + 0.6 * this.nSpecies.fbm(x / 520 - 33, z / 520 + 8, 2), 0, 1);
    return o;
  }

  // ---------------------------------------------------------------- heights
  // Large-scale relief used for drainage (no small detail, no carving).
  smoothHeight(x, z, landform) {
    const wx = x + 90 * this.nWarp.get(x / 800, z / 800), wz = z + 90 * this.nWarp.get(x / 800 + 50, z / 800 - 30);
    const macro = this.nMacro.fbm(x / 2600, z / 2600, 3);
    const hills = this.nHills.fbm(wx / 560, wz / 560, 2);
    const rockField = smoothstep(0.32, 0.78, 0.55 * (0.5 + 0.5 * this.nClimate.fbm(x / 760 - 11, z / 760 + 5, 3)) + 0.55 * clamp(0.5 + macro * 0.65, 0, 1));
    const ridge = this.nRidge.ridged(wx / 380, wz / 380, 2);
    const open = smoothstep(0.12, 0.36, this.nOpen.fbm(x / 430, z / 430, 3) * 0.85);
    let h = macro * 58 + hills * (17 + 9 * rockField) * (1 - 0.35 * open) + ridge * 30 * Math.pow(rockField, 1.4);
    h += this.cliffOffset(x, z, landform);
    return valleyHeight(this.seed, x, z, h);
  }

  baseHeight(x, z, landform) {
    let h = this.smoothHeight(x, z, landform);
    const d = this.nDetail;
    const open = smoothstep(0.12, 0.36, this.nOpen.fbm(x / 430, z / 430, 3) * 0.85);
    h += d.fbm(x / 150 + 7.7, z / 150 - 2.2, 2) * 4.2 * (1 - 0.4 * open);
    h += d.fbm(x / 58, z / 58, 3) * 2.2 * (1 - 0.5 * open);
    h += d.get(x / 17 + 5, z / 17 - 3) * 0.42 + d.get(x / 6.5 - 8, z / 6.5 + 1) * 0.12;
    return h;
  }

  // Final ground height including water carving.
  heightAt(x, z) {
    const h = this.baseHeight(x, z);
    return this.applyWater(x, z, h, null);
  }

  // Ground height plus water and climate details in one evaluation.
  sample(x, z, o = {}) {
    const base = this.baseHeight(x, z, o);
    o.h = this.applyWater(x, z, base, o);
    this.climate(x, z, o);
    o.carved = base - o.h;
    const wetBoost = o.waterEdge < 30 ? (1 - o.waterEdge / 30) * 0.45 : 0;
    o.moist = clamp(o.moist + wetBoost, 0, 1);
    // Forest density: thins in meadows, on bare rock, by water and in glades.
    let forest = (1 - o.open) * (1 - 0.65 * smoothstep(0.6, 0.95, o.rock)) * (1 - 0.8 * o.glade);
    forest *= (1 - 0.72 * o.gorgeBank) * (1 - 0.84 * Math.max(o.cliffFace, o.cliffTalus * 0.72));
    if (o.waterEdge < 4) forest *= o.waterEdge / 4;
    o.forest = clamp(forest, 0, 1);
    return o;
  }

  // Distant terrain: no water carving (channels are sub-pixel that far away).
  sampleFar(x, z, o = {}) {
    o.h = this.baseHeight(x, z, o);
    this.climate(x, z, o);
    o.carved = 0; o.water = undefined; o.waterDepth = 0; o.waterEdge = 999; o.gorgeBank = 0;
    o.forest = clamp((1 - o.open) * (1 - 0.65 * smoothstep(0.6, 0.95, o.rock)) * (1 - 0.8 * o.glade)
      * (1 - 0.84 * Math.max(o.cliffFace, o.cliffTalus * 0.72)), 0, 1);
    return o;
  }

  normalAt(x, z, e = 0.75) {
    const hx = this.heightAt(x + e, z) - this.heightAt(x - e, z);
    const hz = this.heightAt(x, z + e) - this.heightAt(x, z - e);
    const nx = -hx, ny = 2 * e, nz = -hz, l = Math.hypot(nx, ny, nz);
    return [nx / l, ny / l, nz / l];
  }

  // ---------------------------------------------------------------- landforms
  featureRegion(i, j) {
    const key = i + ',' + j;
    let r = this.featureRegions.get(key);
    if (r) return r;
    const rng = rngFor(this.seed, 'feature', i, j);
    r = {i, j, cliffs: [], sites: []};
    const ox = i * FEATURE, oz = j * FEATURE;
    // Escarpment: a sheer rock face with a raised plateau behind it.
    if (rng.chance(0.11)) {
      const a = rng.range(0, Math.PI * 2);
      r.cliffs.push({cx: ox + rng.range(220, 800), cz: oz + rng.range(220, 800), ux: Math.cos(a), uz: Math.sin(a),
        half: rng.range(90, 190), height: rng.range(11, 26), jag: rng.next() * 100});
    }
    // Point features are sited later against the actual terrain.
    const roll = (id, p) => { if (rng.chance(p)) r.sites.push({id, x: ox + rng.range(80, 944), z: oz + rng.range(80, 944), r: rng.next()}); };
    roll('tor', 0.28);
    roll('boulder-field', 0.22);
    roll('stone-wall', 0.16);
    roll('wildflowers', 0.34);
    roll('ancient-tree', 0.06);
    roll('fairy-ring', 0.09);
    roll('standing-stones', 0.035);
    roll('giant-log', 0.08);
    roll('birch-glade', 0.2);
    this.featureRegions.set(key, r);
    return r;
  }

  cliffCross(c, u) {
    const arc = (c.height > 21 ? -9 : -5) * (u / c.half) ** 2;
    const shelf = 2.7 * jointOffset(u / 21.8 + c.jag, c.jag * 431);
    const warp = this.nMisc.get(u / 37 + c.jag, 3.3) * 1.2;
    const recess = 1.9 * smoothstep(0.05, 0.63, this.nMisc.get(u / 8.2 - c.jag, 4.4));
    return arc + shelf + warp + recess;
  }

  cliffOffset(x, z, landform) {
    const fi = Math.floor(x / FEATURE), fj = Math.floor(z / FEATURE);
    let total = 0;
    if (landform) { landform.cliffFace = 0; landform.cliffAlong = 0; landform.cliffTalus = 0; }
    for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) {
      const reg = this.featureRegion(fi + a, fj + b);
      for (const c of reg.cliffs) {
        const dx = x - c.cx, dz = z - c.cz;
        const u = dx * c.ux + dz * c.uz;
        if (Math.abs(u) > c.half + 10) continue;
        const cross = -dx * c.uz + dz * c.ux;
        if (cross < -42 || cross > 304) continue;
        const along = 1 - smoothstep(c.half - 70, c.half, Math.abs(u));
        if (along <= 0) continue;
        const v = cross - this.cliffCross(c, u);
        const great = c.height > 21;
        // Joints in individual rock beds have independent offsets and
        // widths. A recess in one bed does not repeat through the full face.
        const fault = jointOffset(u / 9.1 + 0.39, c.jag * 519);
        const bottom = -3.2 + 1.25 * fault;
        const undercut = smoothstep(0.10, 0.67, this.nMisc.get(u / 5.4 + c.jag, -8.1));
        const bottomEnd = bottom + lerp(0.84, 2.17, 0.5 + 0.5 * fault) + 0.65 * undercut;
        const middleStart = Math.max(bottomEnd + 0.35, 0.3 + 2.25 * jointOffset(u / 12.6 + 0.72, c.jag * 269));
        const middleEnd = middleStart + 1.29 + 0.46 * this.nMisc.get(u / 5.6, c.jag + 5);
        const capStart = Math.max(middleEnd + 0.24, 3.65 + 2.25 * jointOffset(u / 7.3 - 0.31, c.jag * 181) + 0.93 * undercut);
        const thick = this.nMisc.get(u / 11.3, c.jag + 7);
        const baseHeight = (great ? 0.52 : 0.37) + 0.12 * thick;
        const middleHeight = (great ? 0.21 : 0.31) - 0.052 * thick;
        const apron = 0.13 * smoothstep(-23 + 3.4 * fault, bottom, v);
        const base = baseHeight * smoothstep(bottom, bottomEnd, v);
        const middle = middleHeight * smoothstep(middleStart, middleEnd, v);
        const crest = (0.87 - baseHeight - middleHeight) * smoothstep(capStart, capStart + 1.38, v);
        const face = apron + base + middle + crest;
        // Plateau tilts up away from the face, then falls away again behind.
        const plateau = (1 + 0.35 * smoothstep(0, 120, v)) * (1 - smoothstep(150, 290, v));
        const exposed = along * smoothstep(bottom - 2.7, bottom, v) * (1 - smoothstep(capStart + 1.45, capStart + 4.6, v));
        // Blend fine relief out on the crest so sub-metre detail on a
        // steep slope does not turn the skyline into a row of mesh spikes.
        const wallRelief = exposed * (1 - smoothstep(capStart, capStart + 1.7, v));
        const erosion = wallRelief ? this.nDetail.get(u * 0.71 + c.jag, v * 0.67) * 0.32
          + this.nDetail.get(u * 1.8, v * 1.38 + c.jag) * 0.08 : 0;
        total += c.height * along * face * plateau + erosion * wallRelief;
        if (landform) {
          if (exposed > landform.cliffFace) {
            landform.cliffFace = exposed;
            landform.cliffAlong = u + c.jag;
          }
          if (v > -22 && v < capStart + 4) {
            const debris = this.nMisc.get(u / 5.4 + c.jag, v / 6.3) * 3.75;
            const foot = smoothstep(-20 + debris, bottom - 3 + debris * 0.52, v);
            const shoulder = (1 - smoothstep(bottom - 1.1, bottom + 1.3, v));
            landform.cliffTalus = Math.max(landform.cliffTalus, along * foot * shoulder);
          }
        }
      }
    }
    return total;
  }

  cliffsNear(x, z, radius) {
    const out = [];
    const fi = Math.floor(x / FEATURE), fj = Math.floor(z / FEATURE);
    for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++)
      for (const c of this.featureRegion(fi + a, fj + b).cliffs)
        if (Math.hypot(c.cx - x, c.cz - z) < radius + c.half) out.push(c);
    return out;
  }

  // Sited point features near a location, resolved lazily against terrain.
  sitesNear(x, z, radius) {
    const out = [];
    const fi = Math.floor(x / FEATURE), fj = Math.floor(z / FEATURE);
    const span = Math.ceil(radius / FEATURE);
    for (let a = -span; a <= span; a++) for (let b = -span; b <= span; b++) {
      const reg = this.featureRegion(fi + a, fj + b);
      if (!reg.resolved) this.resolveSites(reg);
      for (const s of reg.sites) if (s.ok && Math.hypot(s.x - x, s.z - z) < radius + (s.radius || 0)) out.push(s);
    }
    return out;
  }

  resolveSites(reg) {
    reg.resolved = true;
    const c = {};
    for (const s of reg.sites) {
      const rng = rngFor(this.seed, 'site', s.id, reg.i, reg.j);
      let best = null, bestScore = -1e9;
      for (let k = 0; k < 14; k++) {
        const x = reg.i * FEATURE + rng.range(90, 934), z = reg.j * FEATURE + rng.range(90, 934);
        this.sample(x, z, c);
        if (c.water !== undefined && c.waterEdge < 6) continue;
        const n = this.normalAt(x, z, 2.5), flat = n[1];
        let score = -1e9;
        switch (s.id) {
          case 'standing-stones': score = c.open * 3 + flat * 2 - c.rock; break;
          case 'ancient-tree': score = (c.open > 0.5 ? 2 : 0) + flat + c.moist * 0.5; break;
          case 'wildflowers': score = c.open * 3 + flat; break;
          case 'fairy-ring': score = c.forest * 2 + flat * 2 + c.moist; break;
          case 'tor': score = c.h * 0.05 + c.rock * 2; break;
          case 'boulder-field': score = c.rock + flat + c.forest * 0.5; break;
          case 'stone-wall': score = flat * 2 + c.forest * 0.6 + c.open * 0.6; break;
          case 'birch-glade': score = c.forest + flat; break;
          case 'giant-log': {
            const w = this.nearestBrook(x, z, 140);
            if (w && w.brook.width[w.index] < 3.2) { score = 4 - w.dist / 50; s.brook = w; }
            break;
          }
        }
        if (score > bestScore) { bestScore = score; best = {x, z}; }
      }
      if (!best) { s.ok = false; continue; }
      if (s.id === 'giant-log') {
        if (!s.brook) { s.ok = false; continue; }
        const b = s.brook.brook, i = Math.max(2, Math.min(b.x.length - 3, s.brook.index));
        best = {x: b.x[i], z: b.z[i]};
        s.dirX = b.x[i + 1] - b.x[i - 1]; s.dirZ = b.z[i + 1] - b.z[i - 1];
        const l = Math.hypot(s.dirX, s.dirZ) || 1; s.dirX /= l; s.dirZ /= l;
        s.span = b.width[i] * 2 + 6;
      }
      if (s.id === 'standing-stones' || s.id === 'ancient-tree') {
        this.sample(best.x, best.z, c);
        if (c.open < 0.35) { s.ok = false; continue; }
      }
      s.x = best.x; s.z = best.z; s.ok = true;
      s.radius = {'standing-stones': 9, 'ancient-tree': 14, wildflowers: 45, 'fairy-ring': 3, tor: 12,
        'boulder-field': 30, 'stone-wall': 40, 'birch-glade': 40, 'giant-log': 10}[s.id];
      s.rare = true;
    }
  }

  // A tile owns one section of the perennial channel and two tributaries.
  // The shared channel functions give adjoining tiles the exact same position,
  // elevation, and width at their join, regardless of streaming order.
  ensureHydro(x, z) {
    const lane = channelLane(x), row = Math.floor(z / HYDRO);
    const key = lane + ',' + row;
    if (this.hydroReady.has(key)) return;
    this.hydroReady.add(key);
    for (let i = lane - 1; i <= lane + 1; i++) {
      for (let j = row - 1; j <= row + 1; j++) this.finalRegion(i, j);
    }
  }

  finalRegion(lane, row) {
    const key = lane + ',' + row;
    if (this.hydroRegions.has(key)) return;
    this.hydroRegions.set(key, true);
    for (const brook of [mainChannel(this.seed, lane, row), tributary(this, lane, row, -1), tributary(this, lane, row, 1)]) {
      brook.index = this.brooks.length;
      this.brooks.push(brook);
      for (let k = 0; k < brook.x.length - 1; k++) this.registerSegment(brook, k);
    }
  }

  addPond(x, z, level, radius, rng, lake, brook = null) {
    const phase = rng.range(0, TAU), second = rng.range(0, TAU);
    const broad = rng.range(0.14, 0.28), bays = rng.range(0.06, 0.14);
    const pond = {x, z, level, radius, depth: lake ? rng.range(2.5, 4) : rng.range(1.2, 2.2), lake, brook,
      shore: new Float32Array(POND_SLICES * 2), maxRadius: 0,
      index: this.ponds.length, id: (this.seed ^ Math.floor(x * 7 + z * 13)) >>> 0};
    for (let i = 0; i < POND_SLICES; i++) {
      const a = i * TAU / POND_SLICES, dx = Math.cos(a), dz = Math.sin(a);
      const bay = this.nMisc.get(dx * 3.4 + phase, dz * 3.4 + second);
      const rim = this.nMisc.get(dx * 9.8 + second, dz * 9.8 - phase);
      const edge = radius * (1 + broad * Math.sin(a * 2 + phase) + bays * Math.sin(a * 3 + second)
        + 0.115 * bay + 0.037 * rim);
      const test = Math.min(2.6, radius * 0.20);
      const outside = this.baseHeight(x + dx * (edge + test), z + dz * (edge + test));
      const inside = this.baseHeight(x + dx * (edge - test), z + dz * (edge - test));
      const steep = smoothstep(0.05, 0.44, Math.abs(outside - inside) / (2 * test));
      const shelf = Math.min(edge * 0.53, lerp(lake ? 7.2 : 2.65, lake ? 1.35 : 0.61, steep) * (0.86 + 0.28 * bay));
      pond.shore[i * 2] = edge;
      pond.shore[i * 2 + 1] = shelf;
      pond.maxRadius = Math.max(pond.maxRadius, edge);
    }
    this.ponds.push(pond);
    const reach = pond.maxRadius + 15;
    for (let gx = Math.floor((x - reach) / GRID); gx <= Math.floor((x + reach) / GRID); gx++)
      for (let gz = Math.floor((z - reach) / GRID); gz <= Math.floor((z + reach) / GRID); gz++) this.gridCell(gx, gz).ponds.push(pond);
    return pond;
  }

  pondRadius(p, ang) { return pondShoreSample(p, ang, 0); }
  pondShelf(p, ang) { return pondShoreSample(p, ang, 1); }

  gridCell(gx, gz) {
    const key = gx + ',' + gz;
    let c = this.waterGrid.get(key);
    if (!c) { c = {segs: [], ponds: []}; this.waterGrid.set(key, c); }
    return c;
  }

  registerSegment(b, k) {
    const width = Math.max(b.width[k], b.width[k + 1]);
    const reach = width * 1.32 + (b.bank[k] > 1 || b.bank[k + 1] > 1 ? 14 : 9);
    const x0 = Math.min(b.x[k], b.x[k + 1]) - reach, x1 = Math.max(b.x[k], b.x[k + 1]) + reach;
    const z0 = Math.min(b.z[k], b.z[k + 1]) - reach, z1 = Math.max(b.z[k], b.z[k + 1]) + reach;
    for (let gx = Math.floor(x0 / GRID); gx <= Math.floor(x1 / GRID); gx++)
      for (let gz = Math.floor(z0 / GRID); gz <= Math.floor(z1 / GRID); gz++) this.gridCell(gx, gz).segs.push(b, k);
  }

  // Carves channels, pools and their banks into the base height. When `o`
  // is given it receives water details for that point.
  applyWater(x, z, h, o) {
    this.ensureHydro(x, z);
    const cell = this.waterGrid.get(Math.floor(x / GRID) + ',' + Math.floor(z / GRID));
    if (o) { o.water = undefined; o.waterDepth = 0; o.waterEdge = 999; o.flowX = 0; o.flowZ = 0; o.flowSpeed = 0; o.inPond = false; o.brook = null; o.gorgeBank = 0; }
    if (!cell) return h;
    let carved = h, inWater = false, levee = -1e9, bestNorm = 9, waterLevel = 0, edge = 999;
    let fx = 0, fz = 0, speed = 0, pondHit = false, brookHit = null;
    const segs = cell.segs;
    for (let s = 0; s < segs.length;) {
      // The grid holds each brook's segments consecutively. Choose one
      // cross-section from that brook so downstream segments cannot cut
      // rectangular shelves into the bank at an upstream bend.
      const b = segs[s];
      let k = 0, t = 0, best = Infinity, vx = 0, vz = 0, sign = 1, len2 = 1;
      do {
        const n = segs[s + 1];
        const ax = b.x[n], az = b.z[n], dx = b.x[n + 1] - ax, dz = b.z[n + 1] - az;
        const lengthSq = dx * dx + dz * dz;
        if (lengthSq > 1e-8) {
          const u = clamp(((x - ax) * dx + (z - az) * dz) / lengthSq, 0, 1);
          const px = x - (ax + dx * u), pz = z - (az + dz * u);
          const d2 = px * px + pz * pz;
          if (d2 < best) {
            best = d2; k = n; t = u; vx = dx; vz = dz; len2 = lengthSq;
            sign = dx * pz - dz * px < 0 ? -1 : 1;
          }
        }
        s += 2;
      } while (segs[s] === b);
      const d = Math.sqrt(best);
      const skew = lerp(b.skew[k], b.skew[k + 1], t);
      const w = brookBankWidth(b, k, t, sign);
      const L = brookSurface(b, k, t);
      const gorge = lerp(b.bank[k], b.bank[k + 1], t) > 1;
      const reach = w + (gorge ? 14 : 9);
      if (d > reach) continue;
      const cascade = Math.max(
        smoothstep(0.8, 2.4, b.falls[k] || 0),
        smoothstep(0.8, 2.4, b.falls[k - 1] || 0) * (1 - smoothstep(0, 0.9, t)),
        smoothstep(0.8, 2.4, b.falls[k + 1] || 0) * smoothstep(0.24, 1, t),
      );
      let profile;
      if (d < w) {
        const q = d / w;
        const thalweg = -skew * 0.78;
        const across = sign * q;
        const fromBed = Math.abs(across - thalweg) / (across < thalweg ? 1 + thalweg : 1 - thalweg);
        const impact = (b.falls[k] ? smoothstep(0.68, 1, t) : b.falls[k - 1] ? 1 - t : 0) * 0.24;
        const pool = b.runout[k] * 0.37 * smoothstep(0.0, 0.30, t) * (1 - smoothstep(0.46, 0.68, t));
        const lip = b.falls[k] ? brookSurface(b, k, Math.min(1, t + 0.055 * Math.sin(Math.PI * t))) : L;
        const texture = this.nMisc.get(x * 0.46 + 8, z * 0.46 - 6) * 0.16 + this.nMisc.get(x * 1.15, z * 1.15) * 0.046;
        const scour = smoothstep(0, 0.33, Math.abs(skew)) * 0.13;
        const depth = Math.max(0.078, lerp(b.depth[k], b.depth[k + 1], t) + impact + pool + scour + texture);
        profile = lip - depth * (1 - smoothstep(0.02, 1.0, fromBed));
        inWater = true;
        if (q < bestNorm) {
          bestNorm = q; waterLevel = L; const il = 1 / Math.sqrt(len2); fx = vx * il; fz = vz * il;
          speed = clamp((b.level[k] - b.level[k + 1]) / Math.sqrt(len2) * 15 + 0.32, 0.23, 3); brookHit = b;
        }
      } else {
        const bankDistance = d - w;
        const side = skew * sign;
        const fault = gorge ? this.nMisc.get(x / 6.4, z / 6.4) : 0;
        const terrace = gorge ? smoothstep(0.2, 0.72, 0.5 + 0.5 * this.nMisc.get(x / 12.3 - 20, z / 12.3 + 4)) : 0;
        const bankTexture = this.nMisc.get(x * 0.37 + 24, z * 0.37 - 8);
        const floodplain = this.nMisc.get(x / 5.2 - 17, z / 5.2 + 5);
        const bar = smoothstep(-0.2, 0.44, side + floodplain * 0.62);
        const slope = gorge ? 1.54 - side * 1.56 + fault * 0.67 : lerp(0.31, 0.066, bar);
        const merge = gorge ? 12.2 + fault * 2.6 : 4.4 + 2.2 * bar + bankTexture * 1.65;
        let rise = slope * bankDistance + bankTexture * 0.21 * smoothstep(0.0, 1.3, bankDistance);
        if (!gorge) {
          const terrace = smoothstep(0.62 + floodplain * 0.42, 2.15 + floodplain * 1.05, bankDistance);
          rise = Math.max(0, rise + bar * terrace * (0.14 + 0.18 * floodplain));
        }
        if (gorge) {
          // Bedrock ribs constrict the channel. Where the rock is more
          // eroded, leave a bench between the stream and the upper wall.
          rise -= terrace * 1.92 * smoothstep(0.38, 2.42, bankDistance);
          const bedding = x * 0.053 - z * 0.034 + fault * 0.34;
          const strata = (L + rise + bedding) / 1.12;
          const slab = (Math.floor(strata) + smoothstep(0.25, 0.72, strata - Math.floor(strata))) * 1.12;
          const ledges = smoothstep(0.33, 0.97, bankDistance) * (1 - smoothstep(7, 12, bankDistance));
          rise = lerp(rise, slab - L - bedding + fault * 0.36, ledges * 0.88);
          if (o) o.gorgeBank = Math.max(o.gorgeBank, ledges * smoothstep(0.15, 0.95, h - L - rise));
        }
        if (cascade > 0 || b.runout[k]) {
          const fracture = this.nMisc.get(x / 1.6, z / 1.6);
          const runout = b.runout[k] * smoothstep(0.0, 0.24, t) * (1 - smoothstep(0.72, 1, t));
          const shoulder = Math.max(cascade, runout) * smoothstep(0, 0.32, bankDistance)
            * (1 - smoothstep(0.79, 3.48, bankDistance + side * 1.05));
          const bed = L + rise + 0.33 * fracture;
          const strata = bed / 0.57;
          const layer = (Math.floor(strata) + smoothstep(0.22, 0.72, strata - Math.floor(strata))) * 0.57;
          rise += shoulder * (layer - L - rise + 0.54 * smoothstep(0, 1.32, bankDistance));
          if (o) o.gorgeBank = Math.max(o.gorgeBank, shoulder);
        }
        profile = lerp(L + rise, h, smoothstep(0.0, merge, bankDistance));
        // Bring low ground up only at the wet edge, fading immediately
        // into its natural grade instead of building a continuous berm.
        if (bankDistance < 1.05 && h < profile) {
          levee = Math.max(levee, lerp(profile, h, smoothstep(0.22, 1.05, bankDistance)));
        }
      }
      if (profile < carved) carved = profile;
      if (d - w < edge) edge = d - w;
    }
    for (const p of cell.ponds) {
      const dx = x - p.x, dz = z - p.z, d = Math.sqrt(dx * dx + dz * dz);
      if (d > p.maxRadius + 15) continue;
      const angle = Math.atan2(dz, dx);
      const R = this.pondRadius(p, angle), shelf = this.pondShelf(p, angle);
      let profile;
      if (d < R) {
        const q = d / R;
        const inland = R - d;
        const shallows = 0.22 * smoothstep(0, shelf, inland);
        const basin = (p.depth - 0.22) * smoothstep(shelf * 0.70, R, inland);
        // An inflow or spillway cuts a wet notch through the pond's rim.
        const notch = brookHit === p.brook ? 0.10 * (1 - smoothstep(0.15, 0.83, bestNorm)) : 0;
        profile = p.level - Math.max(shallows + basin, notch);
        inWater = true;
        if (!pondHit || q < bestNorm) { bestNorm = q; waterLevel = p.level; fx = 0; fz = 0; speed = 0; pondHit = true; brookHit = null; }
      } else {
        const bank = d - R;
        const approach = 1.6 + shelf * 1.4;
        if (bank > approach) continue;
        const merge = smoothstep(0.0, approach, bank);
        profile = lerp(p.level + bank * (0.16 + 0.14 / (0.6 + shelf)), h, merge);
        if (h < profile) levee = Math.max(levee, profile);
      }
      if (profile < carved) carved = profile;
      if (d - R < edge) edge = d - R;
    }
    if (!inWater && levee > carved) carved = levee;
    if (o) {
      o.waterEdge = Math.max(edge, inWater ? 0 : 0.001);
      if (inWater) {
        o.water = waterLevel; o.waterDepth = Math.max(0, waterLevel - carved);
        o.flowX = fx; o.flowZ = fz; o.flowSpeed = speed; o.inPond = pondHit; o.brook = brookHit;
      }
    }
    return carved;
  }

  waterAt(x, z) {
    const o = {};
    this.applyWater(x, z, this.baseHeight(x, z), o);
    return o.water === undefined ? null : o;
  }

  // Water bodies overlapping a rectangle (for mesh building).
  waterIn(minX, minZ, maxX, maxZ) {
    this.ensureHydro((minX + maxX) / 2, (minZ + maxZ) / 2);
    const brooks = new Set(), ponds = new Set();
    for (let gx = Math.floor(minX / GRID); gx <= Math.floor(maxX / GRID); gx++)
      for (let gz = Math.floor(minZ / GRID); gz <= Math.floor(maxZ / GRID); gz++) {
        const c = this.waterGrid.get(gx + ',' + gz);
        if (!c) continue;
        for (let s = 0; s < c.segs.length; s += 2) brooks.add(c.segs[s]);
        for (const p of c.ponds) ponds.add(p);
      }
    return {brooks: [...brooks], ponds: [...ponds]};
  }

  nearestBrook(x, z, radius) {
    this.ensureHydro(x, z);
    let best = null;
    for (const b of this.brooks) {
      if (x < b.minX - radius || x > b.maxX + radius || z < b.minZ - radius || z > b.maxZ + radius) continue;
      for (let k = 0; k < b.x.length; k += 2) {
        const d = Math.hypot(b.x[k] - x, b.z[k] - z);
        if (d < radius && (!best || d < best.dist)) best = {brook: b, index: k, dist: d};
      }
    }
    return best;
  }

  // A pleasant, walkable starting point near the origin.
  findStart(rngSeed) {
    const rng = rngFor(this.seed, 'start', rngSeed);
    const c = {};
    let best = null, bestScore = -1e9;
    for (let k = 0; k < 40; k++) {
      const x = rng.range(-300, 300), z = rng.range(-300, 300);
      this.sample(x, z, c);
      if (c.water !== undefined) continue;
      const n = this.normalAt(x, z, 2);
      if (n[1] < 0.93) continue;
      let score = rng.range(0, 1.2);
      if (c.waterEdge > 6 && c.waterEdge < 45) score += 1.4;          // within earshot of water
      score += c.forest > 0.25 && c.forest < 0.75 ? 1 : 0;             // forest edge
      score += c.open > 0.6 ? 0.4 : 0;
      if (score > bestScore) { bestScore = score; best = {x, z}; }
    }
    best = best || {x: 0, z: 0};
    // Face toward the nearest water if there is some, otherwise into the open.
    const w = this.nearestBrook(best.x, best.z, 80);
    best.yaw = w ? Math.atan2(-(w.brook.x[w.index] - best.x), -(w.brook.z[w.index] - best.z)) : rng.range(0, Math.PI * 2);
    return best;
  }
}

export const WORLD_CONSTANTS = {HYDRO, FEATURE, GRID, STEP};
export {lerp};
