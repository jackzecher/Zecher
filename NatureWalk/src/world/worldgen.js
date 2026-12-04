// Nature Walk world generator.
// A pure function of the seed: heights, climate and rare landforms for any
// (x, z) in metres. Everything visual is derived from these fields.
import {Noise2D} from '../core/noise.js';
import {hashUnit, rngFor, clamp, smoothstep, lerp} from '../core/random.js';

export const GENERATOR_REVISION = 11;
const FEATURE = 1024;       // rare landform region size (m)

function jointOffset(s, seed) {
  const block = Math.floor(s);
  const edge = smoothstep(0.61, 0.94, s - block);
  return lerp(hashUnit(block, seed), hashUnit(block + 1, seed), edge) * 2 - 1;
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
  // Large-scale relief (no small detail).
  smoothHeight(x, z, landform) {
    const wx = x + 90 * this.nWarp.get(x / 800, z / 800), wz = z + 90 * this.nWarp.get(x / 800 + 50, z / 800 - 30);
    const macro = this.nMacro.fbm(x / 2600, z / 2600, 3);
    const hills = this.nHills.fbm(wx / 560, wz / 560, 2);
    const rockField = smoothstep(0.32, 0.78, 0.55 * (0.5 + 0.5 * this.nClimate.fbm(x / 760 - 11, z / 760 + 5, 3)) + 0.55 * clamp(0.5 + macro * 0.65, 0, 1));
    const ridge = this.nRidge.ridged(wx / 380, wz / 380, 2);
    const open = smoothstep(0.12, 0.36, this.nOpen.fbm(x / 430, z / 430, 3) * 0.85);
    let h = macro * 58 + hills * (17 + 9 * rockField) * (1 - 0.35 * open) + ridge * 30 * Math.pow(rockField, 1.4);
    return h + this.cliffOffset(x, z, landform);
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

  heightAt(x, z) {
    return this.baseHeight(x, z);
  }

  // Ground height and climate in one evaluation.
  sample(x, z, o = {}) {
    o.h = this.baseHeight(x, z, o);
    this.climate(x, z, o);
    // Forest density: thins in meadows, on bare rock, in glades and below cliffs.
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
          case 'giant-log':
            score = c.forest >= 0.35 ? c.forest * 2 + c.mature + flat * 2 - c.rock - c.conifer * 1.5 : -1e9;
            break;
        }
        if (score > bestScore) { bestScore = score; best = {x, z}; }
      }
      if (!best) { s.ok = false; continue; }
      if (s.id === 'giant-log') {
        // The trunk lies along the contour, across the fall line.
        if (bestScore < -1e8) { s.ok = false; continue; }
        const n = this.normalAt(best.x, best.z, 4), downhill = Math.atan2(n[2], n[0]) + rng.range(-0.5, 0.5);
        s.dirX = Math.cos(downhill); s.dirZ = Math.sin(downhill);
        s.span = rng.range(6, 12);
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

  // A pleasant, walkable starting point near the origin.
  findStart(rngSeed) {
    const rng = rngFor(this.seed, 'start', rngSeed);
    const c = {};
    let best = null, bestScore = -1e9;
    for (let k = 0; k < 40; k++) {
      const x = rng.range(-300, 300), z = rng.range(-300, 300);
      this.sample(x, z, c);
      const n = this.normalAt(x, z, 2);
      if (n[1] < 0.93) continue;
      let score = rng.range(0, 1.2);
      score += c.forest > 0.25 && c.forest < 0.75 ? 1 : 0;             // forest edge
      score += c.open > 0.6 ? 0.4 : 0;
      if (score > bestScore) { bestScore = score; best = {x, z}; }
    }
    best = best || {x: 0, z: 0};
    best.yaw = rng.range(0, Math.PI * 2);
    return best;
  }
}

export {lerp};
