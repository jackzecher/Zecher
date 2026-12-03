// Nature Walk world generator.
// A pure function of the seed: heights, climate, water and rare landforms
// for any (x, z) in metres. Everything visual is derived from these fields.
import {Noise2D} from '../core/noise.js';
import {rngFor, clamp, smoothstep, lerp} from '../core/random.js';

export const GENERATOR_REVISION = 6;
const HYDRO = 512;          // brook region size (m)
const FEATURE = 1024;       // rare landform region size (m)
const GRID = 32;            // water influence lookup cell (m)
const STEP = 2.5;           // brook path sample spacing (m)
const FLOW = 3;             // drainage grid spacing (m)
const MAX_CELLS = 300;      // longest route (~900 m) stays within two regions

const POND_SLICES = 128;
const TAU = Math.PI * 2;

export function brookSurface(b, k, t) {
  if (!b.falls[k]) return lerp(b.level[k], b.level[k + 1], t);
  // A shallow run-up, a concentrated drop beyond the lip, and a short
  // run-out. This same profile drives the ground, water and wading depth.
  const falling = clamp((t - 0.23) / 0.60, 0, 1);
  return lerp(b.level[k], b.level[k + 1], 0.09 * t + 0.91 * falling * falling);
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
    this.rawRegions = new Map();
    this.routeCells = new Map();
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
  smoothHeight(x, z) {
    const wx = x + 90 * this.nWarp.get(x / 800, z / 800), wz = z + 90 * this.nWarp.get(x / 800 + 50, z / 800 - 30);
    const macro = this.nMacro.fbm(x / 2600, z / 2600, 3);
    const hills = this.nHills.fbm(wx / 560, wz / 560, 2);
    const rockField = smoothstep(0.32, 0.78, 0.55 * (0.5 + 0.5 * this.nClimate.fbm(x / 760 - 11, z / 760 + 5, 3)) + 0.55 * clamp(0.5 + macro * 0.65, 0, 1));
    const ridge = this.nRidge.ridged(wx / 380, wz / 380, 2);
    const open = smoothstep(0.12, 0.36, this.nOpen.fbm(x / 430, z / 430, 3) * 0.85);
    let h = macro * 58 + hills * (17 + 9 * rockField) * (1 - 0.35 * open) + ridge * 30 * Math.pow(rockField, 1.4);
    h += this.cliffOffset(x, z);
    return h;
  }

  baseHeight(x, z) {
    let h = this.smoothHeight(x, z);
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
    const base = this.baseHeight(x, z);
    o.h = this.applyWater(x, z, base, o);
    this.climate(x, z, o);
    o.carved = base - o.h;
    const wetBoost = o.waterEdge < 30 ? (1 - o.waterEdge / 30) * 0.45 : 0;
    o.moist = clamp(o.moist + wetBoost, 0, 1);
    // Forest density: thins in meadows, on bare rock, by water and in glades.
    let forest = (1 - o.open) * (1 - 0.65 * smoothstep(0.6, 0.95, o.rock)) * (1 - 0.8 * o.glade);
    if (o.waterEdge < 4) forest *= o.waterEdge / 4;
    o.forest = clamp(forest, 0, 1);
    return o;
  }

  // Distant terrain: no water carving (channels are sub-pixel that far away).
  sampleFar(x, z, o = {}) {
    o.h = this.baseHeight(x, z);
    this.climate(x, z, o);
    o.carved = 0; o.water = undefined; o.waterDepth = 0; o.waterEdge = 999; o.gorgeBank = 0;
    o.forest = clamp((1 - o.open) * (1 - 0.65 * smoothstep(0.6, 0.95, o.rock)) * (1 - 0.8 * o.glade), 0, 1);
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

  cliffOffset(x, z) {
    const fi = Math.floor(x / FEATURE), fj = Math.floor(z / FEATURE);
    let total = 0;
    for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) {
      const reg = this.featureRegion(fi + a, fj + b);
      for (const c of reg.cliffs) {
        const dx = x - c.cx, dz = z - c.cz;
        const u = dx * c.ux + dz * c.uz;
        if (Math.abs(u) > c.half + 10) continue;
        let v = -dx * c.uz + dz * c.ux;
        if (v < -30 || v > 300) continue;
        const along = 1 - smoothstep(c.half - 70, c.half, Math.abs(u));
        if (along <= 0) continue;
        v += 3.2 * this.nMisc.get(u / 14 + c.jag, 3.3) + 1.1 * this.nMisc.get(u / 4.5, c.jag);
        const face = smoothstep(-1.4, 1.6, v);
        // Plateau tilts up away from the face, then falls away again behind.
        const plateau = (1 + 0.35 * smoothstep(0, 120, v)) * (1 - smoothstep(150, 290, v));
        total += c.height * along * face * plateau;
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

  // ---------------------------------------------------------------- water
  // Drainage uses a memoryless flow field on a 3 m grid: from any cell the
  // next cell is a strictly lower neighbour chosen by slope plus a meander
  // field. Routes that reach the same cell share their whole downstream path,
  // so brooks join exactly. At every cell the route with the longest upstream
  // length continues and the others end there as tributaries. This rule is
  // independent of generation order, so the world is identical on every visit.
  ensureHydro(x, z) {
    const hi = Math.floor(x / HYDRO), hj = Math.floor(z / HYDRO);
    const key = hi + ',' + hj;
    if (this.hydroReady.has(key)) return;
    for (let a = -2; a <= 2; a++) for (let b = -2; b <= 2; b++) this.finalRegion(hi + a, hj + b);
    this.hydroReady.add(key);
  }

  rawRegion(i, j) {
    const key = i + ',' + j;
    let reg = this.rawRegions.get(key);
    if (reg) return reg;
    reg = {routes: []};
    this.rawRegions.set(key, reg);
    const rng = rngFor(this.seed, 'hydro', i, j);
    const ox = i * HYDRO, oz = j * HYDRO;
    const c = this.climate(ox + HYDRO / 2, oz + HYDRO / 2, {});
    const springs = [];
    const count = 1 + rng.weighted([0.3 - c.moist * 0.2, 0.4, 0.3 + c.moist * 0.2]);
    for (let k = 0; k < count; k++) {
      let best = null, bh = -1e9;
      for (let t = 0; t < 6; t++) {
        const x = ox + rng.range(20, HYDRO - 20), z = oz + rng.range(20, HYDRO - 20);
        const h = this.smoothHeight(x, z) + rng.range(0, 8);
        if (h > bh) { bh = h; best = {x, z}; }
      }
      springs.push(best);
    }
    // Springs behind escarpments make waterfalls over the face.
    for (const cl of this.cliffsNear(ox + HYDRO / 2, oz + HYDRO / 2, HYDRO)) {
      const along = rngFor(this.seed, 'cliffspring', Math.floor(cl.cx), Math.floor(cl.cz)).range(-0.35, 0.35) * cl.half;
      const sx = cl.cx + cl.ux * along - cl.uz * 100, sz = cl.cz + cl.uz * along + cl.ux * 100;
      if (Math.floor(sx / HYDRO) === i && Math.floor(sz / HYDRO) === j) springs.push({x: sx, z: sz, cliff: true});
    }
    springs.forEach((sp, k) => {
      const route = this.traceRoute(sp, (Math.imul(i, 73856093) ^ Math.imul(j, 19349663) ^ Math.imul(k + 1, 83492791)) >>> 0);
      route.gorge = rngFor(this.seed, 'gorge', i, j, k).chance(0.05);
      route.cliff = !!sp.cliff;
      reg.routes.push(route);
      for (let n = 0; n < route.cells.length; n += 2) {
        const ck = route.cells[n] * 1048576 + route.cells[n + 1];
        let list = this.routeCells.get(ck);
        if (!list) { list = []; this.routeCells.set(ck, list); }
        list.push(route, n >> 1);
      }
    });
    // Occasional still pool with no inflow, in a hollow.
    if (rng.chance(0.22 + c.moist * 0.3)) {
      const x = ox + rng.range(40, HYDRO - 40), z = oz + rng.range(40, HYDRO - 40);
      reg.pool = {x, z, r: rng.range(4.5, 10)};
    }
    return reg;
  }

  traceRoute(spring, hash) {
    const F = FLOW, cells = [];
    let ix = Math.round(spring.x / F), iz = Math.round(spring.z / F);
    let pit = false;
    const nb = [[1,0],[1,1],[0,1],[-1,1],[-1,0],[-1,-1],[0,-1],[1,-1]];
    for (let k = 0; k < MAX_CELLS; k++) {
      cells.push(ix, iz);
      const x = ix * F, z = iz * F;
      const h0 = this.smoothHeight(x, z);
      const hE = this.smoothHeight(x + F, z), hW = this.smoothHeight(x - F, z), hN = this.smoothHeight(x, z + F), hS = this.smoothHeight(x, z - F);
      let gx = hW - hE, gz = hS - hN;
      const gl = Math.hypot(gx, gz) || 1;
      gx = gx / gl + 0.95 * this.nMisc.get(x / 70 + 3.7, z / 70 - 1.3);
      gz = gz / gl + 0.95 * this.nMisc.get(x / 70 - 8.1, z / 70 + 6.6);
      let best = -1, bestScore = -1e9;
      for (let n = 0; n < 8; n++) {
        const dx = nb[n][0], dz = nb[n][1];
        const align = (dx * gx + dz * gz) / (dx && dz ? 1.4142 : 1);
        const h = dx === 1 && dz === 0 ? hE : dx === -1 && dz === 0 ? hW : dx === 0 && dz === 1 ? hN : dx === 0 && dz === -1 ? hS
          : this.smoothHeight(x + dx * F, z + dz * F);
        if (h0 - h <= 1e-3) continue;
        if (align > bestScore) { bestScore = align; best = n; }
      }
      if (best < 0) { pit = true; break; }
      ix += nb[best][0]; iz += nb[best][1];
    }
    return {cells, pit, hash, spring};
  }

  finalRegion(i, j) {
    const key = i + ',' + j;
    if (this.hydroRegions.has(key)) return;
    this.hydroRegions.set(key, true);
    for (let a = -2; a <= 2; a++) for (let b = -2; b <= 2; b++) this.rawRegion(i + a, j + b);
    const reg = this.rawRegion(i, j);
    reg.routes.forEach((route, k) => this.finaliseRoute(route, rngFor(this.seed, 'brook', i, j, k)));
    if (reg.pool) {
      const rng = rngFor(this.seed, 'pool', i, j);
      const low = this.descend(reg.pool.x, reg.pool.z, 160);
      if (low) this.addPond(low.x, low.z, low.level - 0.15, reg.pool.r, rng, false);
    }
  }

  finaliseRoute(route, rng) {
    const cells = route.cells, count = cells.length >> 1;
    let end = count, joined = false;
    for (let k = 1; k < count && !joined; k++) {
      const list = this.routeCells.get(cells[2 * k] * 1048576 + cells[2 * k + 1]);
      for (let n = 0; n < list.length; n += 2) {
        const other = list[n], idx = list[n + 1];
        if (other === route) continue;
        if (idx > k || (idx === k && other.hash > route.hash)) { end = k + 1; joined = true; break; }
      }
    }
    if (end < 10) return;
    // Upstream accumulation (metres of upstream channel) at each cell.
    const acc = new Float32Array(end);
    for (let k = 0; k < end; k++) {
      const list = this.routeCells.get(cells[2 * k] * 1048576 + cells[2 * k + 1]);
      let a = 0;
      for (let n = 0; n < list.length; n += 2) a += list[n + 1] * FLOW;
      acc[k] = a;
    }
    // Smooth the grid path (Chaikin) and resample at STEP spacing.
    let px = [], pz = [], pa = [];
    for (let k = 0; k < end; k++) { px.push(cells[2 * k] * FLOW); pz.push(cells[2 * k + 1] * FLOW); pa.push(acc[k]); }
    for (let it = 0; it < 2; it++) {
      const nx = [px[0]], nz = [pz[0]], na = [pa[0]];
      for (let k = 0; k < px.length - 1; k++) {
        nx.push(px[k] * 0.75 + px[k + 1] * 0.25, px[k] * 0.25 + px[k + 1] * 0.75);
        nz.push(pz[k] * 0.75 + pz[k + 1] * 0.25, pz[k] * 0.25 + pz[k + 1] * 0.75);
        na.push(pa[k] * 0.75 + pa[k + 1] * 0.25, pa[k] * 0.25 + pa[k + 1] * 0.75);
      }
      nx.push(px[px.length - 1]); nz.push(pz[pz.length - 1]); na.push(pa[pa.length - 1]);
      px = nx; pz = nz; pa = na;
    }
    const xs = [px[0]], zs = [pz[0]], as = [pa[0]];
    let carry = 0;
    for (let k = 1; k < px.length; k++) {
      let ax = px[k - 1], az = pz[k - 1];
      const seg = Math.hypot(px[k] - ax, pz[k] - az);
      let pos = STEP - carry;
      while (pos <= seg) {
        const t = pos / seg;
        xs.push(ax + (px[k] - ax) * t); zs.push(az + (pz[k] - az) * t); as.push(pa[k - 1] + (pa[k] - pa[k - 1]) * t);
        pos += STEP;
      }
      carry = seg - (pos - STEP);
    }
    if (joined || Math.hypot(xs[xs.length - 1] - px[px.length - 1], zs[zs.length - 1] - pz[pz.length - 1]) > 0.5) {
      xs.push(px[px.length - 1]); zs.push(pz[pz.length - 1]); as.push(pa[pa.length - 1]);
    }
    const n = xs.length;
    if (n < 6) return;
    const brook = {id: route.hash, x: new Float32Array(xs), z: new Float32Array(zs), level: new Float32Array(n), width: new Float32Array(n),
      depth: new Float32Array(n), bank: new Float32Array(n), skew: new Float32Array(n), falls: new Float32Array(n - 1),
      acc: new Float32Array(as), length: n * STEP,
      gorge: route.gorge, cliff: route.cliff, joined, minX: 1e9, minZ: 1e9, maxX: -1e9, maxZ: -1e9};
    const gStart = rng.range(0.15, 0.4) * n, gEnd = Math.min(n - 10, gStart + rng.range(0.25, 0.45) * n), gDepth = rng.range(6, 11);
    // A brook that neither joins nor reaches a hollow sinks away into the ground.
    const sinks = !joined && !route.pit;
    const grade = new Float32Array(n), phase = (route.hash % 1009) / 1009 * Math.PI * 2;
    for (let k = 0; k < n; k++) {
      const dist = k * STEP;
      const swing = dist / 2.9 + phase + 1.7 * this.nMisc.get(dist / 29 + 5.4, phase);
      const pool = smoothstep(-0.43, 0.72, Math.sin(swing + 0.65));
      let w = (0.42 + 0.36 * Math.sqrt(as[k] / 40)) * lerp(0.67, 1.39, pool);
      w = Math.min(4.6, w + (route.cliff ? 0.3 : 0));
      if (k < 8) w *= 0.55 + 0.45 * k / 8;
      if (sinks && k > n - 16) w *= (n - k) / 16;
      let carve = 0;
      if (route.gorge) carve = gDepth * smoothstep(gStart, gStart + 30, k) * (1 - smoothstep(gEnd - 30, gEnd, k));
      const confined = smoothstep(0.3, 2.5, carve);
      w *= lerp(1, lerp(0.78, 1.29, pool), confined);
      const lo = Math.max(0, k - 1), hi = Math.min(n - 1, k + 1);
      const dx = xs[hi] - xs[lo], dz = zs[hi] - zs[lo], len = Math.hypot(dx, dz) || 1;
      const ends = smoothstep(1, 8, k) * smoothstep(1, 8, n - 1 - k);
      // Stay near the drainage route and keep its spring and outlet fixed.
      const meander = (Math.sin(swing) * 0.83 + Math.sin(swing * 1.89 - 0.55) * 0.17)
        * Math.min(1.45, w * 0.84) * ends * lerp(1, 0.57, confined);
      brook.x[k] = xs[k] - dz / len * meander;
      brook.z[k] = zs[k] + dx / len * meander;
      brook.width[k] = Math.max(0.18, w);
      brook.depth[k] = 0.09 + 0.095 * brook.width[k] + 0.20 * pool;
      brook.skew[k] = Math.sin(swing - 0.70) * 0.32 * lerp(1, 0.5, confined);
      brook.bank[k] = carve > 1 ? 3.2 : 0.5;
      grade[k] = this.baseHeight(brook.x[k], brook.z[k]) - lerp(0.085, 0.20, confined) - carve;
      brook.minX = Math.min(brook.minX, brook.x[k]); brook.maxX = Math.max(brook.maxX, brook.x[k]);
      brook.minZ = Math.min(brook.minZ, brook.z[k]); brook.maxZ = Math.max(brook.maxZ, brook.z[k]);
    }
    let level = Infinity;
    for (let k = 0; k < n; k++) {
      const smoothed = (grade[Math.max(0, k - 1)] + 2 * grade[k] + grade[Math.min(n - 1, k + 1)]) * 0.25;
      level = Math.min(level - 0.003, grade[k] + 0.065, smoothed);
      brook.level[k] = level;
    }
    for (let k = 0; k < n - 1; k++) {
      const drop = brook.level[k] - brook.level[k + 1];
      const before = k > 0 ? brook.level[k - 1] - brook.level[k] : 0;
      const after = k + 2 < n ? brook.level[k + 1] - brook.level[k + 2] : 0;
      const confined = brook.bank[k] > 1 || route.cliff;
      if (drop >= (confined ? 1.05 : 1.65) && (drop >= Math.max(before, after) || drop > 2.65)) brook.falls[k] = drop;
    }
    for (let k = 0; k < n - 1; k++) {
      if (!brook.falls[k]) continue;
      const impact = smoothstep(0.8, 3.5, brook.falls[k]);
      brook.width[k + 1] *= 1 + impact * 0.64;
      brook.depth[k + 1] += impact * 0.18;
    }
    brook.index = this.brooks.length;
    this.brooks.push(brook);
    for (let k = 0; k < n - 1; k++) this.registerSegment(brook, k);
    if (route.pit && !joined) {
      const a = as[n - 1];
      const lake = a > 2200 && rng.chance(0.5);
      const radius = lake ? clamp(18 + a / 160, 22, 52) : clamp(3.5 + Math.sqrt(a) * 0.32 + rng.range(0, 2), 4, 18);
      this.addPond(brook.x[n - 1], brook.z[n - 1], brook.level[n - 1], radius, rng, lake, brook);
    }
  }

  descend(x, z, maxSteps) {
    let minH = this.smoothHeight(x, z), lx = x, lz = z;
    for (let k = 0; k < maxSteps; k++) {
      const e = 3;
      const gx = (this.smoothHeight(x + e, z) - this.smoothHeight(x - e, z)) / (2 * e);
      const gz = (this.smoothHeight(x, z + e) - this.smoothHeight(x, z - e)) / (2 * e);
      const l = Math.hypot(gx, gz);
      if (l < 1e-4) break;
      x -= gx / l * 2.5; z -= gz / l * 2.5;
      const h = this.smoothHeight(x, z);
      if (h < minH) { minH = h; lx = x; lz = z; } else if (h > minH + 0.4) break;
    }
    return {x: lx, z: lz, level: this.baseHeight(lx, lz) - 0.3};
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
      const w = lerp(b.width[k], b.width[k + 1], t) * (1 + skew * sign);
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
        const lip = b.falls[k] ? brookSurface(b, k, Math.min(1, t + 0.13 * Math.sin(Math.PI * t))) : L;
        profile = lip - (lerp(b.depth[k], b.depth[k + 1], t) + impact) * (1 - smoothstep(0.04, 1.0, fromBed));
        inWater = true;
        if (q < bestNorm) {
          bestNorm = q; waterLevel = L; const il = 1 / Math.sqrt(len2); fx = vx * il; fz = vz * il;
          speed = clamp((b.level[k] - b.level[k + 1]) / STEP * 14 + 0.25, 0.2, 3); brookHit = b;
        }
      } else {
        const bankDistance = d - w;
        const side = skew * sign;
        const fault = gorge ? this.nMisc.get(x / 6.4, z / 6.4) : 0;
        const terrace = gorge ? smoothstep(0.2, 0.72, 0.5 + 0.5 * this.nMisc.get(x / 12.3 - 20, z / 12.3 + 4)) : 0;
        const slope = gorge ? 1.88 - side * 2.7 + fault * 0.78 : 0.24 - side * 0.44;
        const merge = gorge ? 12.2 + fault * 2.6 : 6 + side * 6;
        let rise = slope * bankDistance;
        if (gorge) {
          // Bedrock ribs constrict the channel. Where the rock is more
          // eroded, leave a bench between the stream and the upper wall.
          rise -= terrace * 1.34 * smoothstep(0.38, 1.6, bankDistance);
          const bedding = x * 0.053 - z * 0.034 + fault * 0.34;
          const strata = (L + rise + bedding) / 0.84;
          const slab = (Math.floor(strata) + smoothstep(0.13, 0.86, strata - Math.floor(strata))) * 0.84;
          const ledges = smoothstep(0.33, 0.97, bankDistance) * (1 - smoothstep(7, 12, bankDistance));
          rise = lerp(rise, slab - L - bedding + fault * 0.36, ledges * 0.88);
          if (o) o.gorgeBank = Math.max(o.gorgeBank, ledges * smoothstep(0.15, 0.95, h - L - rise));
        }
        if (cascade > 0) {
          const fracture = this.nMisc.get(x / 1.6, z / 1.6);
          const shoulder = cascade * smoothstep(0, 0.39, bankDistance) * (1 - smoothstep(0.70, 3.25, bankDistance + side * 1.05));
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
        profile = p.level - shallows - basin;
        inWater = true;
        if (q < bestNorm) { bestNorm = q; waterLevel = p.level; fx = 0; fz = 0; speed = 0; pondHit = true; brookHit = null; }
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
