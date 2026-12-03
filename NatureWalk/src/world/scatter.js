// Deterministic placement of trees, understory, rocks, logs and ground
// plants in 32 m cells. A cell is identical whenever it is regenerated.
import {rngFor, clamp, smoothstep, hashString, hashUnit} from '../core/random.js';
import {Noise2D} from '../core/noise.js';

export const CELL = 32;
const hash = key => hashString(key) >>> 0;

// Height of a stone's highest bottom corner above the ground beneath it, using
// the rotation the renderer builds: Euler(roll, yaw, pitch, 'YZX'). Corners
// are pulled in a little for the rounding of the mesh.
export function cornerGap(world, st) {
  const a = Math.cos(st.roll || 0), b = Math.sin(st.roll || 0), c = Math.cos(st.yaw || 0), d = Math.sin(st.yaw || 0);
  const e = Math.cos(st.pitch || 0), f = Math.sin(st.pitch || 0);
  const r = [c * e, b * d - a * c * f, b * c * f + a * d, f, a * e, -b * e, -d * e, a * d * f + b * c, a * c - b * d * f];
  let gap = -Infinity;
  for (const [i, k] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) {
    const vx = i * st.hx * 0.85, vy = -st.hy, vz = k * st.hz * 0.85;
    const x = st.x + r[0] * vx + r[1] * vy + r[2] * vz, z = st.z + r[6] * vx + r[7] * vy + r[8] * vz;
    gap = Math.max(gap, st.y + r[3] * vx + r[4] * vy + r[5] * vz - world.heightAt(x, z));
  }
  return gap;
}

export const PLANT = {fern: 0, bracken: 1, reed: 2, mushroom: 3, flower: 4, lily: 5, moss: 6};
export const FLOWER = {daisy: 0, buttercup: 1, bluebell: 2, poppy: 3, cornflower: 4, foxglove: 5, clover: 6, anemone: 7};

export class Scatter {
  constructor(world, treeVariants, season) {
    this.world = world;
    this.seed = world.seed;
    this.tv = treeVariants;          // species -> [variant indices]
    this.season = season;
    this.cells = new Map();
    this.nStand = new Noise2D(world.seed ^ 0x57a4d);
    this.nPatch = new Noise2D(world.seed ^ 0x9a7c4);
    this.s = {};
  }

  key(cx, cz) { return cx + ',' + cz; }

  // Far cells hold only trees (for impostors); near cells add everything.
  get(cx, cz, full = true) {
    const k = this.key(cx, cz);
    let c = this.cells.get(k);
    if (!c || (full && !c.full)) { c = this.generate(cx, cz, full); this.cells.set(k, c); }
    c.used = performance.now();
    return c;
  }

  has(cx, cz, full = false) { const c = this.cells.get(this.key(cx, cz)); return !!c && (!full || c.full); }

  prune(cx, cz, keepRadiusCells) {
    if (this.cells.size < 2600) return;
    for (const [k, c] of this.cells) if (Math.max(Math.abs(c.cx - cx), Math.abs(c.cz - cz)) > keepRadiusCells) this.cells.delete(k);
  }

  speciesWeights(x, z, c, sites) {
    const stand = this.nStand.get(x / 70, z / 70), stand2 = this.nStand.get(x / 55 + 40, z / 55 - 9);
    const con = c.conifer, bir = c.birch * (1 - con * 0.7);
    const broad = (1 - con) * (1 - bir * 0.6);
    let birchW = bir * 1.3 + (1 - c.mature) * 0.25;
    for (const s of sites) if (s.id === 'birch-glade' && Math.hypot(s.x - x, s.z - z) < 45) birchW += 3;
    return [
      broad * (0.5 + 0.7 * c.open) * (0.6 + 0.6 * stand),                // oak
      broad * (0.25 + c.mature) * (0.5 + c.moist) * (0.6 - 0.5 * stand),  // beech
      birchW * (0.7 + 0.5 * stand2),                                      // birch
      broad * 0.45 * (0.7 + 0.6 * stand2),                                // maple
      con * 1.4 * (0.35 + c.moist),                                       // spruce
      con * 0.8 * (0.3 + c.rock + (1 - c.moist) * 0.5),                   // pine
      0.05 * c.mature,                                                    // snag
    ];
  }

  generate(cx, cz, full = true) {
    const w = this.world, s = this.s;
    const rng = rngFor(this.seed, 'cell', cx, cz);
    const x0 = cx * CELL, z0 = cz * CELL;
    const cell = {cx, cz, full, trees: [], rocks: [], logs: [], plants: [], colliders: [], features: [], landmarks: []};
    const sites = w.sitesNear(x0 + CELL / 2, z0 + CELL / 2, 60);
    const near = (id, r) => sites.find(q => q.id === id && Math.hypot(q.x - (x0 + CELL / 2), q.z - (z0 + CELL / 2)) < r + 30);
    // Landmarks planned as a whole (the wall, the giant log) claim their ground
    // first, so nothing else grows through them in any cell they cross.
    const wallSite = near('stone-wall', 40), giantSite = near('giant-log', 10);
    const torSite = near('tor', 22), fieldSite = near('boulder-field', 30), ringSite = near('standing-stones', 20);
    const plans = [];
    if (wallSite) plans.push(this.wallPath(wallSite));
    if (giantSite) plans.push(this.giantPlan(giantSite));
    if (torSite) plans.push(this.stonePlan(torSite, 'tor'));
    if (fieldSite) plans.push(this.stonePlan(fieldSite, 'boulder-field'));
    if (ringSite) plans.push(this.stonePlan(ringSite, 'standing-stones'));
    const claimed = plans.length ? (x, z, r) => plans.some(p => p.blocks(x, z, r)) : () => false;
    const names = ['oak', 'beech', 'birch', 'maple', 'spruce', 'pine', 'snag'];
    const season = this.season;

    // ---- trees on a jittered 4 m lattice
    for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) {
      const x = x0 + i * 4 + rng.range(0.3, 3.7), z = z0 + j * 4 + rng.range(0.3, 3.7);
      const roll = rng.next(), r2 = rng.next(), r3 = rng.next(), r4 = rng.next(), r5 = rng.next();
      w.sample(x, z, s);
      if (s.water !== undefined || s.waterEdge < 1.6) continue;
      let p = s.forest * 0.4;
      if (s.open > 0.6) p = Math.max(p, 0.0045);           // lone meadow trees
      if (roll > p || claimed(x, z, 0.9)) continue;
      const n = w.normalAt(x, z, 1.2);
      if (n[1] < 0.8) continue;
      const weights = this.speciesWeights(x, z, s, sites);
      if (s.forest < 0.15) { weights[0] *= 3; weights[4] *= 0.3; }   // meadow trees: mostly oaks
      let k = 0, tot = 0; for (const v of weights) tot += v;
      let r = r2 * tot; for (k = 0; k < weights.length - 1; k++) { r -= weights[k]; if (r <= 0) break; }
      const list = this.tv[names[k]];
      if (!list || !list.length) continue;
      const variant = list[Math.floor(r3 * list.length) % list.length];
      const age = Math.pow(r4, 0.65);
      let scale = (0.55 + 0.6 * age) * (0.8 + 0.4 * s.mature);
      if (s.forest < 0.2) scale *= 1.15;
      this.addTree(cell, variant, x, z, scale, rng, s, names[k]);
    }

    // ---- rare landmark trees
    const ancient = near('ancient-tree', 0);
    if (ancient && Math.floor(ancient.x / CELL) === cx && Math.floor(ancient.z / CELL) === cz) {
      this.addTree(cell, this.tv.ancient[0], ancient.x, ancient.z, 1, rng, w.sample(ancient.x, ancient.z, s), 'ancient');
      cell.features.push({id: 'ancient-tree', x: ancient.x, z: ancient.z, y: s.h + 12});
    }
    if (!full) return cell;

    // ---- understory shrubs and saplings
    for (let k = 0; k < 14; k++) {
      const x = x0 + rng.range(0, CELL), z = z0 + rng.range(0, CELL);
      const roll = rng.next(), pick = rng.next(), vr = rng.next(), sc = rng.next();
      w.sample(x, z, s);
      if (s.water !== undefined || s.waterEdge < 1) continue;
      const edge = s.forest * (1 - s.forest) * 4;
      const p = 0.1 * edge + 0.04 * s.forest + 0.06 * s.glade * s.forest;
      if (roll > p) continue;
      if (this.blocked(cell, x, z, 1.2) || claimed(x, z, 1)) continue;
      const sp = s.conifer > 0.5 ? (pick < 0.6 ? 'fir' : 'sapling') : (pick < 0.55 ? 'hazel' : 'sapling');
      const list = this.tv[sp];
      this.addTree(cell, list[Math.floor(vr * list.length) % list.length], x, z, 0.7 + 0.5 * sc, rng, s, sp);
    }

    // ---- rocks
    let rockCount = 0;
    for (let k = 0; k < 16; k++) {
      const x = x0 + rng.range(0, CELL), z = z0 + rng.range(0, CELL);
      const roll = rng.next(), big = rng.next(), vr = rng.next();
      w.sample(x, z, s);
      const n = w.normalAt(x, z, 1);
      const slope = 1 - n[1];
      let p = 0.04 + 0.3 * s.rock * s.rock + 0.6 * smoothstep(0.12, 0.35, slope) * (0.3 + s.rock);
      if (s.waterEdge < 3 && s.water === undefined) p += 0.25;
      if (s.water !== undefined) p = s.waterDepth < 0.5 ? 0.35 : 0;
      if (roll > p) continue;
      let size = big < 0.7 ? 0.25 + big * 0.9 : 0.9 + Math.pow((big - 0.7) / 0.3, 2) * 2.6;
      if (s.water !== undefined) size = 0.2 + big * 0.5;
      if (claimed(x, z, size * 0.8)) continue;
      this.addRock(cell, x, z, size, vr, rng, s);
      rockCount++;
    }
    this.addBrookStones(cell, x0, z0);
    this.addPondBanks(cell, x0, z0);
    if (torSite) this.addStoneSite(cell, this.stonePlan(torSite, 'tor'));
    if (fieldSite) this.addStoneSite(cell, this.stonePlan(fieldSite, 'boulder-field'));
    if (ringSite) this.addStoneSite(cell, this.stonePlan(ringSite, 'standing-stones'));

    // ---- fallen logs
    const logP = 0.45 * (0.3 + 0.7 * this.world.climate(x0 + 16, z0 + 16, {}).mature);
    for (let k = 0; k < 2; k++) {
      const x = x0 + rng.range(2, CELL - 2), z = z0 + rng.range(2, CELL - 2);
      const roll = rng.next(), vr = rng.next();
      w.sample(x, z, s);
      if (s.water !== undefined || s.forest < 0.35 || roll > logP * s.forest) continue;
      if (this.blocked(cell, x, z, 2) || claimed(x, z, 2.5)) continue;
      this.addLog(cell, x, z, rng.range(0, Math.PI), rng.range(4, 11), rng.range(0.18, 0.42), Math.floor(vr * 4), rng, s);
    }
    const giant = near('giant-log', 10);
    if (giant && Math.floor(giant.x / CELL) === cx && Math.floor(giant.z / CELL) === cz) {
      // A huge fallen trunk bridging a brook.
      rng.range(-0.3, 0.3);                // keeps this cell's sequence as it was
      this.addGiantLog(cell, this.giantPlan(giant));
      cell.features.push({id: 'giant-log', x: giant.x, z: giant.z, y: w.heightAt(giant.x, giant.z) + 1});
    }
    if (wallSite) this.addWall(cell, this.wallPlan(wallSite));

    // ---- ground plants
    const flowersSeason = {spring: 1, summer: 0.85, autumn: 0.2, winter: 0}[season];
    const wild = near('wildflowers', 45);
    for (let j = 0; j < 16; j++) for (let i = 0; i < 16; i++) {
      const x = x0 + i * 2 + rng.range(0, 2), z = z0 + j * 2 + rng.range(0, 2);
      const roll = rng.next(), kind = rng.next(), sc = rng.next(), hue = rng.next();
      w.sample(x, z, s);
      const patch = 0.5 + 0.5 * this.nPatch.get(x / 9, z / 9);
      if (s.water !== undefined) {
        if (s.inPond && s.waterDepth < 1.6 && roll < 0.09 && season !== 'winter') cell.plants.push({type: PLANT.lily, x, y: s.water + 0.02, z, rot: hue * 6.28, scale: 0.6 + sc * 0.6, hue});
        continue;
      }
      // Reeds hug the water's edge.
      if (s.waterEdge < 2.5 && roll < 0.55 * (1 - s.waterEdge / 2.5)) {
        cell.plants.push({type: PLANT.reed, x, y: s.h - 0.05, z, rot: hue * 6.28, scale: 0.6 + sc * 0.55, hue});
        continue;
      }
      if (this.blocked(cell, x, z, 0.5) || claimed(x, z, 0.3)) continue;
      const fernP = s.forest * s.moist * smoothstep(0.35, 0.75, patch) * 0.75;
      const brackenP = (s.forest * (1 - s.forest) * 2.4 + s.glade * 0.4) * smoothstep(0.45, 0.8, 1 - patch) * 0.5;
      let flowerP = (1 - s.forest) * (1 - s.rock) * flowersSeason * smoothstep(0.3, 0.8, patch) * 0.32;
      if (wild && Math.hypot(wild.x - x, wild.z - z) < 48) flowerP = Math.min(0.95, flowerP * 3.5 + 0.25 * flowersSeason);
      const bluebellP = season === 'spring' ? s.forest * smoothstep(0.55, 0.85, patch) * 0.6 * (1 - s.conifer) : 0;
      const mushP = s.forest * s.moist * (season === 'autumn' ? 0.06 : 0.012);
      if (roll < fernP) cell.plants.push({type: PLANT.fern, x, y: s.h - 0.05, z, rot: hue * 6.28, scale: 0.65 + sc * 0.75, hue});
      else if (roll < fernP + brackenP) cell.plants.push({type: PLANT.bracken, x, y: s.h - 0.05, z, rot: hue * 6.28, scale: 0.7 + sc * 0.6, hue});
      else if (roll < fernP + brackenP + bluebellP) cell.plants.push({type: PLANT.flower, kind: FLOWER.bluebell, x, y: s.h, z, rot: hue * 6.28, scale: 0.8 + sc * 0.4, hue});
      else if (roll < fernP + brackenP + bluebellP + flowerP) {
        const meadow = [FLOWER.daisy, FLOWER.buttercup, FLOWER.clover, FLOWER.cornflower, FLOWER.poppy, FLOWER.anemone];
        let f = meadow[Math.floor(kind * meadow.length) % meadow.length];
        if (season === 'spring' && f === FLOWER.poppy) f = FLOWER.anemone;
        if (season !== 'spring' && f === FLOWER.anemone) f = FLOWER.daisy;
        if (s.forest > 0.25 && kind < 0.3 && season === 'summer') f = FLOWER.foxglove;
        cell.plants.push({type: PLANT.flower, kind: f, x, y: s.h, z, rot: hue * 6.28, scale: 0.7 + sc * 0.6, hue});
      } else if (roll < fernP + brackenP + bluebellP + flowerP + mushP) {
        cell.plants.push({type: PLANT.mushroom, x, y: s.h, z, rot: hue * 6.28, scale: 0.6 + sc * 0.8, hue, kind: kind < 0.04 ? 2 : kind < 0.5 ? 0 : 1});
      }
    }
    const ring = near('fairy-ring', 3);
    if (ring && Math.floor(ring.x / CELL) === cx && Math.floor(ring.z / CELL) === cz) {
      const count = rng.int(14, 22), R = rng.range(1.6, 2.6);
      for (let k = 0; k < count; k++) {
        const a = k / count * Math.PI * 2 + rng.range(-0.08, 0.08), x = ring.x + Math.cos(a) * R, z = ring.z + Math.sin(a) * R;
        cell.plants.push({type: PLANT.mushroom, x, y: w.heightAt(x, z), z, rot: rng.range(0, 6.28), scale: rng.range(0.8, 1.3), hue: rng.next(), kind: 1});
      }
      cell.features.push({id: 'fairy-ring', x: ring.x, z: ring.z, y: w.heightAt(ring.x, ring.z) + 0.3});
    }
    return cell;
  }

  blocked(cell, x, z, r) {
    for (const c of cell.colliders) if (Math.hypot(c.x - x, c.z - z) < c.r + r) return true;
    return false;
  }

  addTree(cell, variant, x, z, scale, rng, s, species) {
    const y = this.world.heightAt(x, z);
    const conifer = species === 'spruce' || species === 'pine' || species === 'fir';
    const t = {variant, species, x, y: y - 0.05, z, rot: rng.range(0, Math.PI * 2), scale,
      tiltX: conifer ? rng.range(-0.015, 0.015) : rng.range(-0.04, 0.04), tiltZ: conifer ? rng.range(-0.015, 0.015) : rng.range(-0.04, 0.04),
      hue: rng.next(), moss: clamp((s.moist - 0.3) * 1.4 * (0.4 + 0.6 * s.mature), 0, 1), lag: rng.next(), phase: rng.next(), flip: rng.chance(0.5) ? 1 : 0};
    cell.trees.push(t);
    const trunk = {oak: 0.5, beech: 0.4, birch: 0.18, maple: 0.33, spruce: 0.36, pine: 0.34, snag: 0.35, ancient: 1.35, hazel: 0.25, sapling: 0.06, fir: 0.15}[species] || 0.3;
    cell.colliders.push({x, z, r: trunk * scale + 0.15, tree: true});
  }

  addRock(cell, x, z, size, vr, rng, s, lift = 0) {
    const y = this.world.heightAt(x, z);
    const variant = Math.floor(vr * 10) % 10;
    const flat = rng.range(0.55, 0.9);
    const rock = {variant, x, y: y - size * 0.25 + lift, z, rot: rng.range(0, Math.PI * 2), sx: size * rng.range(0.85, 1.2), sy: size * flat, sz: size * rng.range(0.85, 1.2),
      moss: clamp(s.moist * 0.9 + s.forest * 0.3, 0, 1), tilt: rng.range(-0.15, 0.15)};
    cell.rocks.push(rock);
    if (size > 0.45) cell.colliders.push({x, z, r: size * 0.85});
    return rock;
  }

  addBrookStones(cell, x0, z0) {
    const w = this.world;
    const {brooks} = w.waterIn(x0 - 7, z0 - 7, x0 + CELL + 7, z0 + CELL + 7);
    for (const b of brooks) for (let i = 0; i < b.x.length - 1; i++) {
      const x = b.x[i], z = b.z[i];
      if (x < x0 - 7 || x > x0 + CELL + 7 || z < z0 - 7 || z > z0 + CELL + 7) continue;
      if (b.falls[i]) this.addCascadeLedges(cell, x0, z0, b, i);
      if (i === 0) continue;
      const rng = rngFor(this.seed, 'brook-stones', b.id, i);
      const shallow = 1 - smoothstep(0.20, 0.55, b.depth[i]);
      if (!rng.chance(0.18 + 0.42 * shallow)) continue;
      const dx = b.x[i + 1] - b.x[i - 1], dz = b.z[i + 1] - b.z[i - 1], length = Math.hypot(dx, dz);
      if (length < 0.001) continue;
      const tx = dx / length, tz = dz / length;
      const side = b.skew[i] >= 0 ? 1 : -1;
      const width = b.width[i] * (1 + Math.abs(b.skew[i]));
      const centre = width * rng.range(0.45, 0.95);
      const count = rng.int(4, 11);
      for (let j = 0; j < count; j++) {
        const along = rng.range(-1.05, 1.05);
        const across = side * (centre + rng.range(-0.5, 0.57));
        const px = x + tx * along - tz * across, pz = z + tz * along + tx * across;
        if (px < x0 || px >= x0 + CELL || pz < z0 || pz >= z0 + CELL) continue;
        const s = w.sample(px, pz, this.s);
        if (s.waterEdge > 0.75 || s.waterDepth > 0.48) continue;
        const stone = rngFor(this.seed, 'brook-pebble', b.id, i, j);
        const size = j < 2 ? stone.range(0.25, 0.47) : stone.range(0.055, 0.20);
        this.addRock(cell, px, pz, size, stone.next(), stone, s, size * 0.08);
      }
    }
  }

  addCascadeLedges(cell, x0, z0, b, k) {
    const x = b.x[k], z = b.z[k], dx = b.x[k + 1] - x, dz = b.z[k + 1] - z;
    const length = Math.hypot(dx, dz);
    if (length < 0.001) return;
    const heading = Math.atan2(-dz, dx);
    for (const side of [-1, 1]) {
      for (let j = 0; j < 3; j++) {
        const rng = rngFor(this.seed, 'cascade-ledge', b.id, k, side, j);
        const t = (j + rng.range(0.13, 0.90)) / 3;
        const width = b.width[k] + (b.width[k + 1] - b.width[k]) * t;
        const skew = b.skew[k] + (b.skew[k + 1] - b.skew[k]) * t;
        const size = rng.range(0.54, 0.94) * (0.73 + 0.31 * Math.min(2.1, b.falls[k]));
        const across = side * (width * (1 + side * skew) + size * rng.range(0.39, 0.82));
        const px = x + dx * t - dz / length * across, pz = z + dz * t + dx / length * across;
        if (px < x0 || px >= x0 + CELL || pz < z0 || pz >= z0 + CELL) continue;
        const s = this.world.sample(px, pz, this.s);
        if (s.waterDepth > 0.12) continue;
        // Bury a thick root in the slope. A thin slab centred at ground
        // height can hang entirely over the downhill side of a steep chute.
        const rock = this.addRock(cell, px, pz, size, j === 1 ? 0.45 : 0.55, rng, s, -size * 0.21);
        rock.rot = heading + rng.range(-0.42, 0.42);
        rock.sy = size * rng.range(0.96, 1.36);
        rock.moss *= rng.range(0.22, 0.63);
      }
    }
  }

  addPondBanks(cell, x0, z0) {
    const w = this.world;
    const {ponds} = w.waterIn(x0 - 5, z0 - 5, x0 + CELL + 5, z0 + CELL + 5);
    for (const p of ponds) {
      if (p.x + p.maxRadius + 3 < x0 || p.x - p.maxRadius - 3 > x0 + CELL ||
          p.z + p.maxRadius + 3 < z0 || p.z - p.maxRadius - 3 > z0 + CELL) continue;
      const sectors = Math.max(8, Math.ceil(p.radius * 1.16));
      for (let i = 0; i < sectors; i++) {
        const rng = rngFor(this.seed, 'pond-shore', p.id, i);
        const angle = (i + rng.range(0.0, 0.84)) / sectors * Math.PI * 2;
        const shelf = w.pondShelf(p, angle);
        const plants = rng.chance((p.lake ? 0.34 : 0.61) * smoothstep(0.42, 2.15, shelf));
        const count = plants ? rng.int(3, 7) : rng.int(2, 6);
        for (let j = 0; j < count; j++) {
          const detail = rngFor(this.seed, 'pond-shore-prop', p.id, i, j);
          const a = angle + detail.range(-1.7, 1.7) / Math.max(4, p.radius);
          const edge = w.pondRadius(p, a);
          const d = edge + detail.range(-Math.min(1.8, shelf * 0.61), 0.82);
          const x = p.x + Math.cos(a) * d, z = p.z + Math.sin(a) * d;
          if (x < x0 || x >= x0 + CELL || z < z0 || z >= z0 + CELL) continue;
          const s = w.sample(x, z, this.s);
          if (s.waterDepth > 0.24 || Math.abs(s.h - p.level) > 0.67) continue;
          if (plants) {
            const hue = detail.next();
            cell.plants.push({type: PLANT.reed, x, y: s.h - 0.018, z, rot: hue * 6.28, scale: detail.range(0.50, 0.98), hue});
          } else {
            const size = j === 0 ? detail.range(0.25, p.lake ? 0.61 : 0.40) : detail.range(0.06, 0.21);
            this.addRock(cell, x, z, size, detail.next(), detail, s, size * 0.08);
          }
        }
      }
    }
  }

  addLog(cell, x, z, ang, length, radius, variant, rng, s, giant = false) {
    const dx = Math.cos(ang) * length / 2, dz = Math.sin(ang) * length / 2;
    const ya = this.world.heightAt(x - dx, z - dz), yb = this.world.heightAt(x + dx, z + dz);
    const y = Math.max(ya, yb, this.world.heightAt(x, z)) * 0 + (ya + yb) / 2;
    const pitch = Math.atan2(yb - ya, length);
    cell.logs.push({variant, x, y: y + radius * (giant ? 0.9 : 0.55), z, rot: ang, pitch, length, radius, moss: clamp(s.moist * 0.8 + 0.3, 0, 1), giant});
    const segs = Math.ceil(length / 1.5);
    for (let k = 0; k <= segs; k++) {
      const t = k / segs - 0.5;
      cell.colliders.push({x: x + Math.cos(ang) * length * t, z: z + Math.sin(ang) * length * t, r: radius + 0.15, log: true, top: y + radius * 2});
    }
  }

  // Terrain heights on a small world-aligned grid, so a landmark's mesh can
  // be seated on the ground without access to the world generator.
  groundGrid(x0, z0, x1, z1, step = 0.5) {
    const nx = Math.ceil((x1 - x0) / step) + 1, nz = Math.ceil((z1 - z0) / step) + 1;
    const h = new Float32Array(nx * nz);
    for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) h[j * nx + i] = this.world.heightAt(x0 + i * step, z0 + j * step);
    return {x0, z0, step, nx, nz, h};
  }

  plan(key, make) {
    if (!this.plans) this.plans = new Map();
    let p = this.plans.get(key);
    if (!p) { p = make(); this.plans.set(key, p); }
    return p;
  }

  giantPlan(site) {
    return this.plan('giant-log:' + Math.round(site.x) + ',' + Math.round(site.z), () => this.makeGiant(site));
  }

  makeGiant(site) {
    const rng = rngFor(this.seed, 'giant-log', Math.round(site.x * 10), Math.round(site.z * 10));
    const s = this.world.sample(site.x, site.z, {});
    const ang = Math.atan2(site.dirZ, site.dirX) + Math.PI / 2 + rng.range(-0.3, 0.3);
    const span = Math.max(14, site.span + 6);
    const length = span * rng.range(1.1, 1.3);
    const dir = rng.chance(0.5) ? 1 : -1;
    const ux = Math.cos(ang) * dir, uz = Math.sin(ang) * dir;
    const shift = rng.range(-0.08, 0.08) * length;
    const rx = site.x - ux * (length / 2 + shift), rz = site.z - uz * (length / 2 + shift);
    const r0 = rng.range(0.74, 0.86), r1 = r0 * rng.range(0.48, 0.58);
    const radius = t => (r0 + (r1 - r0) * t / length) * (1 + 0.38 * Math.exp(-t / 0.8));
    // Centre-line heights it would need to rest on the ground, slightly sunk.
    const pts = [];
    for (let t = 0; t <= length + 1e-6; t += 0.5) {
      const g = this.world.heightAt(rx + ux * t, rz + uz * t);
      pts.push([t, g + radius(t) * 0.94 - 0.16]);
    }
    const hull = [];
    for (const p of pts) {
      while (hull.length >= 2) {
        const [a, b] = [hull[hull.length - 2], hull[hull.length - 1]];
        if ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= 0) hull.pop(); else break;
      }
      hull.push(p);
    }
    const tm = length * 0.36;             // the heavy root end shifts the balance point
    let a = hull[0], b = hull[hull.length - 1];
    for (let k = 0; k < hull.length - 1; k++) if (hull[k][0] <= tm && hull[k + 1][0] >= tm) { a = hull[k]; b = hull[k + 1]; break; }
    const slope = (b[1] - a[1]) / Math.max(0.01, b[0] - a[0]);
    const y0 = a[1] - slope * a[0];
    const pitch = Math.atan(slope);
    const cs = Math.cos(pitch);
    const reach = length * cs;
    const minX = Math.min(rx, rx + ux * reach) - 4, maxX = Math.max(rx, rx + ux * reach) + 4;
    const minZ = Math.min(rz, rz + uz * reach) - 4, maxZ = Math.max(rz, rz + uz * reach) + 4;
    const key = 'giant-log:' + Math.round(site.x) + ',' + Math.round(site.z);
    const desc = {id: 'giant-log', key, seed: hash(this.seed + ':' + key), x: rx, y: y0, z: rz, ux, uz, pitch, length, r0, r1,
      moss: clamp(s.moist * 0.8 + 0.35, 0, 1), ground: this.groundGrid(minX, minZ, maxX, maxZ),
      targets: [0.1, 0.5, 0.85].map(f => ({x: rx + ux * length * f * cs, y: y0 + slope * length * f, z: rz + uz * length * f * cs})),
      cover: this.logCover(rx, rz, ux * cs, uz * cs, length, radius)};
    // Collision along the trunk, and the root plate.
    const colliders = [];
    for (let t = 0.4; t <= length; t += 0.8) {
      const r = radius(t);
      colliders.push({x: rx + ux * t * cs, z: rz + uz * t * cs, r: r + 0.12, log: true, top: y0 + slope * t + r});
    }
    // The root plate stands across the trunk's foot, about 2.2 trunk radii out.
    for (const o of [-1, 0, 1]) colliders.push({x: rx - ux * 0.25 - uz * o * r0 * 1.25, z: rz - uz * 0.25 + ux * o * r0 * 1.25, r: r0 * 1.1, log: true, top: y0 + r0 * 2.2});
    const blocks = (x, z, r) => {
      const dx = x - rx, dz = z - rz, t = clamp(dx * ux + dz * uz, -1.4, reach);
      return Math.hypot(dx - ux * t, dz - uz * t) < radius(Math.max(0, t)) * (t < 0.5 ? 1.7 : 1) + r;
    };
    return {desc, colliders, blocks};
  }

  // A fallen giant: an old trunk lying across a brook, its root end torn from
  // one bank and its snapped crown end on the other. The trunk is rigid, so it
  // rests on the highest ground under it: the upper hull of the bank profile.
  addGiantLog(cell, plan) {
    cell.landmarks.push(plan.desc);
    for (const c of plan.colliders) cell.colliders.push(c);
  }

  // Footprints that clear grass from under a landmark: [x, z, rx, rz, angle, box].
  logCover(rx, rz, ux, uz, length, radius) {
    const angle = -Math.atan2(uz, ux);
    const out = [[rx - ux * 0.2, rz - uz * 0.2, 0.7, radius(0) * 1.6, angle, 1]];
    for (let t = 1; t < length; t += 2) out.push([rx + ux * t, rz + uz * t, 1.1, radius(t) * 0.85 + 0.12, angle, 1]);
    return out;
  }

  // ---- stone sites: the tor, the boulder field and the stone ring
  stonePlan(site, id) {
    return this.plan(id + ':' + Math.round(site.x) + ',' + Math.round(site.z), () => {
      const key = id + ':' + Math.round(site.x) + ',' + Math.round(site.z);
      const rng = rngFor(this.seed, id, Math.round(site.x * 10), Math.round(site.z * 10));
      const plan = {id, key, seed: hash(this.seed + ':' + key), site, stones: [], moss: 0.5};
      if (id === 'tor') this.makeTor(plan, rng);
      else if (id === 'boulder-field') this.makeField(plan, rng);
      else this.makeRing(plan, rng);
      this.finishStones(plan);
      return plan;
    });
  }

  // A stone resting on the ground, bedded into it by a fraction of its height
  // and partly following the slope.
  restOn(x, z, st, sink, rng) {
    const w = this.world, g = w.heightAt(x, z);
    const gx = (w.heightAt(x + 0.5, z) - g) * 2, gz = (w.heightAt(x, z + 0.5) - g) * 2;
    const yaw = st.yaw ?? rng.range(0, Math.PI * 2), c = Math.cos(yaw), s = Math.sin(yaw);
    const follow = st.follow ?? 0.7;
    const out = {...st, x, z, yaw, gy: g, gx, gz, seed: rng.int(1, 2147483646)};
    out.pitch = (st.pitch || 0) + Math.atan(gx * c - gz * s) * follow;
    out.roll = (st.roll || 0) - Math.atan(gx * s + gz * c) * follow;
    out.y = g + st.hy * (1 - 2 * sink) - 0.3 * Math.hypot(gx, gz) * Math.max(st.hx, st.hz) * (1 - follow * 0.6);
    const gap = cornerGap(w, out);              // uneven ground can still leave a corner in the air
    if (gap > 0.03) out.y -= gap - 0.03;
    return out;
  }

  // A granite tor: a whaleback of bedrock carrying two or three stacks of
  // rounded blocks split along level sheet joints and upright joints, with a
  // clitter of fallen blocks spread down the slope below it.
  makeTor(plan, rng) {
    const w = this.world, {x: cx, z: cz} = plan.site, st = plan.stones;
    plan.moss = clamp(w.sample(cx, cz, {}).moist * 0.5 + 0.2, 0.15, 0.6);
    const dipA = rng.range(0, Math.PI * 2), dip = rng.range(0.03, 0.09);     // one bedding dip for the whole tor
    const tilt = yaw => ({pitch: Math.atan(Math.cos(dipA + yaw) * dip), roll: Math.atan(Math.sin(dipA + yaw) * dip)});
    const grain = rng.range(0, Math.PI);                                       // joints run along the grain
    const granite = () => rng.range(0.45, 0.75);
    // Bedrock: broad, low and mostly buried.
    const g0 = w.heightAt(cx, cz);
    for (let k = 0, n = rng.int(2, 3); k < n; k++) {
      const yaw = grain + rng.range(-0.3, 0.3), hx = rng.range(4.2, 6.2) * (k ? 0.7 : 1), hz = rng.range(3, 4.2) * (k ? 0.75 : 1), hy = rng.range(1.5, 2.1);
      const a = rng.range(0, Math.PI * 2), ox = k ? Math.cos(a) * rng.range(3, 5) : 0, oz = k ? Math.sin(a) * rng.range(3, 5) : 0;
      st.push(this.restOn(cx + ox, cz + oz, {yaw, hx, hy, hz, ...tilt(yaw), follow: 0.3, kind: 'bed', round: 0.55, roundTop: 0.9, step: 0.55, tilt: 0.03, bulge: 0.12, rough: 0.05, tint: granite()}, k ? 0.6 : 0.52, rng));
    }
    const bedTop = (x, z) => { let h = w.heightAt(x, z); for (const b of st) if (b.kind === 'bed') { const dx = x - b.x, dz = z - b.z, c = Math.cos(b.yaw), s = Math.sin(b.yaw); const u = (dx * c - dz * s) / b.hx, v = (dx * s + dz * c) / b.hz; if (u * u + v * v < 0.85) h = Math.max(h, b.y + b.hy * 0.92 * Math.sqrt(1 - Math.min(1, u * u + v * v) * 0.6)); } return h; };
    // Stacks of sheet-jointed blocks.
    const stacks = rng.int(2, 4);
    let peak = null;
    for (let k = 0; k < stacks; k++) {
      const a = grain + k * (Math.PI * 2 / stacks) + rng.range(-0.5, 0.5), d = k === 0 ? rng.range(0, 1.2) : rng.range(3, 4.6);
      let x = cx + Math.cos(a) * d, z = cz + Math.sin(a) * d, y = bedTop(x, z) - 0.2;
      let W = rng.range(2, 2.8) * (k === 0 ? 1.1 : 0.8), D = rng.range(1.6, 2.2) * (k === 0 ? 1 : 0.85);
      const layers = k === 0 ? rng.int(5, 7) : rng.int(2, 5);
      for (let l = 0; l < layers; l++) {
        const th = rng.range(0.55, 1.4) * Math.pow(0.9, l), yaw = grain + rng.range(-0.2, 0.2);
        const c = Math.cos(yaw), s = Math.sin(yaw);
        // Upright joints split most layers into two or three blocks.
        const nParts = W > 1.1 && rng.chance(0.7) ? (W > 1.8 && rng.chance(0.4) ? 3 : 2) : 1;
        const cuts = [0];
        for (let pi = 1; pi < nParts; pi++) cuts.push(pi / nParts + rng.range(-0.12, 0.12));
        cuts.push(1);
        for (let pi = 0; pi < nParts; pi++) {
          const gap = nParts > 1 ? rng.range(0.04, 0.15) : 0;
          const u0 = cuts[pi], u1 = cuts[pi + 1];
          const hx = W * (u1 - u0) - gap / 2, along = -W + W * (u0 + u1);
          const bx = x + c * along, bz = z - s * along;
          const tk = th * rng.range(0.85, 1.1);
          const block = {x: bx, y: y + tk / 2 + rng.range(-0.05, 0.05), z: bz, yaw: yaw + rng.range(-0.05, 0.05), ...tilt(yaw), hx, hy: tk / 2, hz: D * rng.range(0.85, 1.08), warp: 0.35, chips: rng.int(0, 2),
            kind: 'block', round: 0.38, roundTop: 0.8, step: 0.4, tilt: 0.05, bulge: 0.05, rough: 0.05, tint: granite(), seed: rng.int(1, 2147483646)};
          block.pitch += rng.range(-0.03, 0.03); block.roll += rng.range(-0.03, 0.03);
          st.push(block);
          if (!peak || block.y + block.hy > peak.y + peak.hy) peak = block;
        }
        y += th - 0.04;
        x += rng.range(-0.5, 0.5); z += rng.range(-0.5, 0.5);
        W *= rng.range(0.72, 1.06); D *= rng.range(0.75, 1.04);
        if (W < 0.8 || D < 0.7) break;
      }
    }
    if (peak) { peak.step = 0.22; peak.basin = {x: rng.range(-0.3, 0.3) * peak.hx, z: rng.range(-0.3, 0.3) * peak.hz, r: Math.min(peak.hx, peak.hz) * rng.range(0.3, 0.45), d: rng.range(0.06, 0.12)}; }
    // Clitter: fallen blocks, more and further downslope.
    const n = w.normalAt(cx, cz, 4), down = Math.atan2(n[2], n[0]);
    for (let k = 0, m = rng.int(36, 52); k < m; k++) {
      const a = rng.chance(0.65) ? down + rng.gauss(0, 0.9) : rng.range(0, Math.PI * 2);
      const d = 7 + Math.abs(rng.gauss(0, 1)) * 7;
      const size = Math.min(2.1, 0.3 * Math.pow(1 - rng.next() * 0.97, -1 / 1.5));
      const x = cx + Math.cos(a) * d, z = cz + Math.sin(a) * d;
      if (w.sample(x, z, {}).water !== undefined) continue;
      st.push(this.restOn(x, z, {hx: size * rng.range(0.6, 1), hy: size * rng.range(0.5, 0.85), hz: size * rng.range(0.5, 0.85), kind: 'clitter',
        round: rng.range(0.25, 0.55), roundTop: rng.range(0.45, 0.8), step: size > 0.5 ? 0.35 : 0, tilt: 0.1, bulge: 0.06, rough: 0.07, tint: granite(),
        pitch: rng.range(-0.15, 0.15), roll: rng.range(-0.15, 0.15)}, rng.range(0.2, 0.5), rng));
    }
    // Rubble at the foot of the stacks.
    for (let k = 0, m = rng.int(18, 28); k < m; k++) {
      const a = rng.range(0, Math.PI * 2), d = rng.range(4.5, 7.5), size = rng.range(0.12, 0.45);
      const x = cx + Math.cos(a) * d, z = cz + Math.sin(a) * d;
      st.push(this.restOn(x, z, {hx: size, hy: size * rng.range(0.4, 0.7), hz: size * rng.range(0.6, 0.9), kind: 'rubble', round: 0.35, step: 0, tilt: 0.14, rough: 0.08, tint: granite()}, rng.range(0.25, 0.5), rng));
    }
    plan.feature = {id: 'tor', x: cx, z: cz, y: g0 + 4};
  }

  // A field of boulders: clusters of mixed sizes and shapes with open ground
  // between them, small stones scattered through, all bedded into the soil.
  makeField(plan, rng) {
    const w = this.world, {x: fx, z: fz} = plan.site, R = plan.site.radius || 30, st = plan.stones;
    plan.moss = clamp(w.sample(fx, fz, {}).moist * 0.5 + 0.25, 0.25, 0.75);
    const shapes = [
      {round: 0.75, roundTop: 0.9, tilt: 0.05, bulge: 0.1, flat: [0.55, 0.8]},       // rounded erratic
      {round: 0.2, roundTop: 0.35, tilt: 0.12, bulge: 0.03, flat: [0.5, 0.85], warp: 0.3},   // angular block
      {round: 0.4, roundTop: 0.6, tilt: 0.08, bulge: 0.05, flat: [0.28, 0.42]},      // slab
      {round: 0.5, roundTop: 0.75, tilt: 0.1, bulge: 0.06, flat: [0.6, 0.95]},       // tall, weathered
    ];
    const boulder = (x, z, size, extra = {}) => {
      if (w.sample(x, z, {}).water !== undefined) return null;
      const sh = shapes[rng.weighted([3, 3, 1.5, 1])];
      const hx = size * rng.range(0.75, 1.15), hz = size * rng.range(0.6, 1), hy = size * rng.range(sh.flat[0], sh.flat[1]);
      const sink = rng.range(0.18, 0.4) + Math.min(0.15, size * 0.05);
      const b = this.restOn(x, z, {hx, hy, hz, kind: 'boulder', round: sh.round, roundTop: sh.roundTop, step: size > 0.6 ? 0.35 : 0, tilt: sh.tilt, bulge: sh.bulge, rough: 0.06, warp: sh.warp ?? 0.4,
        pitch: rng.range(-0.12, 0.12), roll: rng.range(-0.12, 0.12), ...extra}, sink, rng);
      st.push(b);
      return b;
    };
    const sizeDraw = () => Math.min(1.7, 0.22 * Math.pow(1 - rng.next() * 0.985, -1 / 1.45));
    const clusters = rng.int(6, 9);
    for (let k = 0; k < clusters; k++) {
      const a = rng.range(0, Math.PI * 2), d = R * Math.sqrt(rng.next()) * 0.85, cr = rng.range(3, 7);
      const ccx = fx + Math.cos(a) * d, ccz = fz + Math.sin(a) * d;
      for (let j = 0, m = rng.int(4, 11); j < m; j++) {
        const b2 = rng.range(0, Math.PI * 2), r2 = cr * Math.sqrt(rng.next());
        const x = ccx + Math.cos(b2) * r2, z = ccz + Math.sin(b2) * r2, size = sizeDraw();
        if (st.some(o => Math.hypot(o.x - x, o.z - z) < (Math.max(o.hx, o.hz) + size) * 0.75)) continue;
        if (size > 0.7 && rng.chance(0.22)) {
          // A boulder split by frost: two halves with a gap between them.
          const yaw = rng.range(0, Math.PI * 2), gap = rng.range(0.06, 0.22), c = Math.cos(yaw), s = Math.sin(yaw), half = size * 0.5;
          const sh = rng.int(0, 2);
          for (const sg of [-1, 1]) {
            const off = sg * (half * 0.95 + gap / 2);
            const part = boulder(x + c * off, z - s * off, size, {yaw: yaw + sg * rng.range(0, 0.08), roll: sg * rng.range(0.03, 0.12)});
            if (part) { part.hx = half * rng.range(0.9, 1); part.round = 0.3; part.seed = (plan.seed + k * 31 + j) >>> 0 | 1; part.mirror = sg; part.split = sh; }
          }
          continue;
        }
        boulder(x, z, size);
      }
    }
    // A scatter of lone boulders.
    for (let k = 0, m = rng.int(8, 14); k < m; k++) {
      const a = rng.range(0, Math.PI * 2), d = R * Math.sqrt(rng.next()), x = fx + Math.cos(a) * d, z = fz + Math.sin(a) * d, size = sizeDraw();
      if (!st.some(o => Math.hypot(o.x - x, o.z - z) < (Math.max(o.hx, o.hz) + size) * 0.9)) boulder(x, z, size);
    }
    // Small stones gather near the boulders.
    const big = st.slice();
    for (let k = 0, m = rng.int(70, 110); k < m; k++) {
      const o = rng.pick(big), a = rng.range(0, Math.PI * 2), d = Math.max(o.hx, o.hz) + Math.abs(rng.gauss(0, 1)) * 1.4;
      const x = o.x + Math.cos(a) * d, z = o.z + Math.sin(a) * d, size = rng.range(0.05, 0.2);
      if (w.sample(x, z, {}).water !== undefined) continue;
      st.push(this.restOn(x, z, {hx: size, hy: size * rng.range(0.45, 0.8), hz: size * rng.range(0.6, 0.95), kind: 'pebble', round: 0.5, step: 0, tilt: 0.12, rough: 0.07}, rng.range(0.2, 0.5), rng));
    }
  }

  // A stone ring: upright slabs of varied height and shape, irregularly spaced
  // round a slightly oval circle, leaning where the ground has moved; one has
  // fallen and one stands alone outside the ring.
  makeRing(plan, rng) {
    const w = this.world, {x: cx, z: cz} = plan.site, st = plan.stones;
    plan.moss = 0.55;
    const R = rng.range(7, 10.5), squash = rng.range(0.86, 1), rot = rng.range(0, Math.PI);
    const count = rng.int(10, 15), tall = rng.range(0, Math.PI * 2);
    const tint = rng.range(0.5, 0.68);         // one quarry, one weathering
    const profiles = ['flat', 'slope', 'point', 'round', 'shoulder'];
    const fallenAt = count >= 11 ? rng.int(0, count - 1) : -1;
    let a = rng.range(0, Math.PI * 2);
    for (let k = 0; k < count; k++) {
      a += Math.PI * 2 / count * rng.range(0.7, 1.3);
      if (k !== fallenAt && rng.chance(0.08)) continue;              // gone, perhaps for a gatepost
      const c = Math.cos(a), s = Math.sin(a);
      const ex = R * c, ez = R * s * squash, x = cx + ex * Math.cos(rot) - ez * Math.sin(rot), z = cz + ex * Math.sin(rot) + ez * Math.cos(rot);
      const toward = 0.5 + 0.5 * Math.cos(a - tall);                   // the ring rises toward one side
      const height = rng.range(0.9, 1.5) + toward * rng.range(0.4, 1.1);
      const broad = rng.chance(0.35), hx = broad ? rng.range(0.55, 0.85) : rng.range(0.28, 0.5), hz = rng.range(0.16, 0.3), bury = rng.range(0.4, 0.65);
      const tangent = Math.atan2(-(z - cz), (x - cx)) + Math.PI / 2 + rng.range(-0.18, 0.18);
      const profile = rng.pick(profiles);
      const shape = {kind: 'standing', round: rng.range(0.3, 0.5), roundTop: profile === 'round' ? rng.range(0.6, 0.9) : rng.range(0.3, 0.55), step: 0.2, tilt: 0.06, bulge: 0.08, rough: 0.07, tint: tint + rng.range(-0.05, 0.05),
        profile, taper: rng.range(0, 0.35), topAmt: rng.range(0.2, 0.55), mirror: rng.chance(0.5) ? 1 : -1};
      const g = w.heightAt(x, z);
      if (k === fallenAt) {
        // Fallen outward, lying on its broad face and half sunk in the turf.
        const out = Math.atan2(-(z - cz), x - cx), d = height * 0.5 + 0.4;
        const fx = x + (x - cx) / R * d, fz = z + (z - cz) / R * d;
        st.push(this.restOn(fx, fz, {...shape, yaw: out + rng.range(-0.2, 0.2), hx: height / 2 + 0.2, hy: hz, hz: hx, follow: 0.85, fallen: true}, rng.range(0.25, 0.4), rng));
        continue;
      }
      const lean = rng.chance(0.15) ? rng.range(0.18, 0.32) : rng.range(0, 0.08), leanA = rng.range(0, Math.PI * 2);
      const hy = (height + bury) / 2;
      const stone = {...shape, x, y: g - bury + hy, z, yaw: tangent, pitch: Math.cos(leanA) * lean, roll: Math.sin(leanA) * lean, hx, hy, hz, gy: g, gx: 0, gz: 0, seed: rng.int(1, 2147483646)};
      st.push(stone);
      // Packing stones round the foot.
      for (let j = rng.int(0, 3); j > 0; j--) {
        const b = rng.range(0, Math.PI * 2), d = Math.max(hx, hz) + rng.range(0.05, 0.3), sz = rng.range(0.08, 0.2);
        st.push(this.restOn(x + Math.cos(b) * d, z + Math.sin(b) * d, {hx: sz, hy: sz * 0.6, hz: sz * 0.8, kind: 'pebble', round: 0.45, step: 0, tilt: 0.12, rough: 0.07, tint}, rng.range(0.35, 0.55), rng));
      }
    }
    // An outlier, taller than any in the ring.
    {
      const b = tall + rng.range(-0.4, 0.4), d = R * rng.range(1.7, 2.2), x = cx + Math.cos(b) * d, z = cz + Math.sin(b) * d;
      if (w.sample(x, z, {}).water === undefined) {
        const g = w.heightAt(x, z), height = rng.range(2.4, 2.9), bury = 0.65, hy = (height + bury) / 2;
        st.push({kind: 'standing', round: 0.45, roundTop: 0.9, step: 0.2, tilt: 0.06, bulge: 0.08, rough: 0.07, tint, profile: 'point', taper: 0.3, topAmt: 0.35, mirror: 1,
          x, y: g - bury + hy, z, yaw: rng.range(0, Math.PI), pitch: rng.range(-0.05, 0.05), roll: rng.range(-0.05, 0.05), hx: 0.55, hy, hz: 0.3, gy: g, gx: 0, gz: 0, seed: rng.int(1, 2147483646)});
      }
    }
    plan.feature = {id: 'standing-stones', x: cx, z: cz, y: w.heightAt(cx, cz) + 1.5};
  }

  // Ground slope, collision, grass cover and claims for a planned stone site.
  finishStones(plan) {
    const w = this.world;
    plan.colliders = [];
    for (const st of plan.stones) {
      if (st.gy === undefined) st.gy = w.heightAt(st.x, st.z);
      if (st.gx === undefined || (st.gx === 0 && st.gz === 0)) {
        st.gx = (w.heightAt(st.x + 0.5, st.z) - st.gy) * 2; st.gz = (w.heightAt(st.x, st.z + 0.5) - st.gy) * 2;
      }
      if (st.seed === undefined) st.seed = (hash(plan.key + ':' + plan.colliders.length + ':' + st.x.toFixed(2)) | 1) >>> 0;
      const L = Math.max(st.hx, st.hz), W = Math.min(st.hx, st.hz);
      if (L < 0.18) continue;
      const top = st.y + st.hy * Math.cos(st.pitch || 0), low = top - st.gy < 0.5;
      const add = (x, z, r) => plan.colliders.push(low ? {x, z, r, log: true, top} : {x, z, r});
      if (L > W * 1.6) {
        const ax = st.hx >= st.hz ? [Math.cos(st.yaw), -Math.sin(st.yaw)] : [Math.sin(st.yaw), Math.cos(st.yaw)];
        for (let t = -L + W; t <= L - W + 1e-6; t += W) add(st.x + ax[0] * t, st.z + ax[1] * t, W * 0.9);
      } else add(st.x, st.z, L * 0.85);
    }
    plan.cover = plan.stones.filter(st => Math.max(st.hx, st.hz) > 0.12 && st.y - st.hy < st.gy + 0.2)
      .map(st => [st.x, st.z, st.hx * 1.05 + 0.08, st.hz * 1.05 + 0.08, st.yaw, 0]);
    const big = plan.stones.filter(st => Math.max(st.hx, st.hz) > 0.25);
    plan.blocks = (x, z, r) => big.some(st => Math.hypot(st.x - x, st.z - z) < Math.max(st.hx, st.hz) + r);
    let top = null;
    for (const st of plan.stones) if (!top || st.y + st.hy > top.y + top.hy) top = st;
    plan.targets = [{x: plan.site.x, y: top ? top.y : w.heightAt(plan.site.x, plan.site.z) + 1, z: plan.site.z}];
  }

  addStoneSite(cell, plan) {
    const x0 = cell.cx * CELL, z0 = cell.cz * CELL;
    const inCell = (x, z) => x >= x0 && x < x0 + CELL && z >= z0 && z < z0 + CELL;
    const stones = plan.stones.filter(st => inCell(st.x, st.z));
    if (plan.feature && inCell(plan.site.x, plan.site.z)) cell.features.push(plan.feature);
    for (const c of plan.colliders) if (inCell(c.x, c.z)) cell.colliders.push(c);
    if (!stones.length) return;
    cell.landmarks.push({id: plan.id, key: plan.key + ':' + cell.cx + ',' + cell.cz, seed: plan.seed, x: x0 + CELL / 2, y: stones[0].y, z: z0 + CELL / 2,
      stones, moss: plan.moss, cover: plan.cover.filter(c => inCell(c[0], c[1])), targets: plan.targets.filter(t => inCell(t.x, t.z)), site: {x: plan.site.x, z: plan.site.z}});
  }

  wallPlan(site) {
    return this.plan('stone-wall:' + Math.round(site.x) + ',' + Math.round(site.z), () => this.makeWall(site));
  }

  // The wall's line and condition, cheap enough to plan for distant cells
  // (trees keep clear of it); the stones themselves wait for near cells.
  wallPath(site) {
    return this.plan('stone-wall-path:' + Math.round(site.x) + ',' + Math.round(site.z), () => this.makeWallPath(site));
  }

  makeWallPath(site) {
    const w = this.world, q = {};
    const key = 'stone-wall:' + Math.round(site.x) + ',' + Math.round(site.z);
    const seed = hash(this.seed + ':' + key);
    const rng = rngFor(this.seed, 'stone-wall', Math.round(site.x * 10), Math.round(site.z * 10));
    const n1 = (v, o) => {            // smooth value noise in [-1, 1]
      const i = Math.floor(v), f = v - i, k = f * f * (3 - 2 * f);
      return 2 * (hashUnit(seed, i, o) * (1 - k) + hashUnit(seed, i + 1, o) * k) - 1;
    };
    const ang = (site.r || 0.3) * Math.PI, ux = Math.cos(ang), uz = Math.sin(ang);
    const P = [];
    let len = 0;
    for (let t = -40; t <= 40.001; t += 0.25) {
      const x = site.x + ux * t + Math.sin(t * 0.05) * 2, z = site.z + uz * t + Math.cos(t * 0.04) * 2;
      if (P.length) len += Math.hypot(x - P[P.length - 1].x, z - P[P.length - 1].z);
      w.sample(x, z, q);
      P.push({x, z, s: len, g: q.h, wet: q.water !== undefined || q.waterEdge < 0.8});
    }
    const S = len;
    const at = sv => {
      sv = clamp(sv, 0, S);
      let lo = 0, hi = P.length - 1;
      while (hi - lo > 1) { const m = (lo + hi) >> 1; if (P[m].s <= sv) lo = m; else hi = m; }
      const a = P[lo], b = P[hi], f = clamp((sv - a.s) / Math.max(1e-6, b.s - a.s), 0, 1);
      const tx = b.x - a.x, tz = b.z - a.z, tl = Math.hypot(tx, tz) || 1;
      return {x: a.x + tx * f, z: a.z + tz * f, g: a.g + (b.g - a.g) * f, tx: tx / tl, tz: tz / tl, wet: a.wet || b.wet};
    };
    // Condition along the wall: 1 is as built, 0 is down to the footings.
    const breaches = [];
    for (let k = 0, n = rng.int(2, 3); k < n; k++) breaches.push({s: rng.range(10, S - 10), w: rng.range(1.3, 2.3)});
    const cond = sv => {
      let c = 0.68 + 0.3 * n1(sv / 11, 1) + 0.16 * n1(sv / 3.7, 2);
      for (const b of breaches) c = Math.min(c, 0.95 * smoothstep(b.w, b.w + 2.4, Math.abs(sv - b.s)));
      if (at(sv).wet || at(sv - 0.8).wet || at(sv + 0.8).wet) c = 0;
      return clamp(c, 0, 1) * smoothstep(0, 7, sv) * smoothstep(S, S - 7, sv);
    };
    const minX = Math.min(...P.map(p => p.x)) - 3, maxX = Math.max(...P.map(p => p.x)) + 3;
    const minZ = Math.min(...P.map(p => p.z)) - 3, maxZ = Math.max(...P.map(p => p.z)) + 3;
    const blocks = (x, z, r) => {
      if (x < minX - r || x > maxX + r || z < minZ - r || z > maxZ + r) return false;
      let bi = 0, bd = Infinity;
      for (let i = 0; i < P.length; i += 4) { const d = (P[i].x - x) ** 2 + (P[i].z - z) ** 2; if (d < bd) { bd = d; bi = i; } }
      for (let i = Math.max(0, bi - 4); i <= Math.min(P.length - 1, bi + 4); i++) { const d = (P[i].x - x) ** 2 + (P[i].z - z) ** 2; if (d < bd) { bd = d; bi = i; } }
      return Math.sqrt(bd) < 0.5 + r && cond(P[bi].s) > 0.05;
    };
    return {key, seed, site, rng, n1, P, S, at, breaches, cond, blocks};
  }

  // An old dry-stone wall, planned stone by stone along its whole length so it
  // runs on unbroken across cells. Two battered faces of coursed stone stand on
  // wider footings, tied by through-stones and topped with copes set on edge.
  // Long neglect has lowered it in stretches and breached it in a few places,
  // and the stones that came down lie at its foot.
  makeWall(site) {
    const w = this.world, q = {};
    const path = this.wallPath(site);
    const {key, seed, rng, n1, P, S, at, breaches, cond, blocks} = path;
    const TOP = 0.94;                                  // top of the coursed stone
    const stand = sv => (TOP + 0.12) * Math.pow(smoothstep(0.08, 0.62, cond(sv)), 0.8);
    const hw = y => 0.44 - 0.2 * y;                    // half width of the battered faces
    const BATTER = Math.atan(0.2);
    const slopeAt = sv => clamp((at(sv + 0.4).g - at(sv - 0.4).g) / 0.8, -0.45, 0.45);
    const stones = [];
    const put = (st) => { st.seed = rng.int(1, 2147483646); st.tint = rng.range(0.2, 0.85); stones.push(st); return st; };
    // A stone of length s1 - s0 laid in a face (side ±1) or through the wall
    // (side 0); y0 is its bottom above the wall's base line.
    const laid = (s0, s1, y0, hgt, depth, side, kind) => {
      const sm = (s0 + s1) / 2, f = at(sm), yMid = y0 + hgt / 2;
      const off = side ? side * (hw(yMid) - depth / 2 + rng.range(-0.012, 0.03)) : rng.range(-0.04, 0.04);
      return {x: f.x - f.tz * off, y: f.g - 0.1 + yMid, z: f.z + f.tx * off, yaw: Math.atan2(-f.tz, f.tx) + rng.range(-0.05, 0.05),
        pitch: Math.atan(slopeAt(sm)) + rng.range(-0.04, 0.04), roll: -side * BATTER + rng.range(-0.04, 0.04),
        hx: (s1 - s0) / 2, hy: hgt / 2, hz: depth / 2, kind, s: sm, side};
    };
    // Stones from above the standing height lie at the wall's foot, mostly on
    // the downhill side, resting on their broadest face.
    const fallenNear = [];
    const fallen = (st) => {
      const f = at(st.s + rng.range(-0.6, 0.6));
      let side = rng.chance(0.5) ? 1 : -1;
      if (rng.chance(0.4)) side = w.heightAt(f.x - f.tz * 1.2, f.z + f.tx * 1.2) < w.heightAt(f.x + f.tz * 1.2, f.z - f.tx * 1.2) ? 1 : -1;
      const off = side * (0.48 + Math.abs(rng.gauss(0, 0.5)) * 0.9);
      const x = f.x - f.tz * off + rng.range(-0.15, 0.15), z = f.z + f.tx * off + rng.range(-0.15, 0.15);
      const d = [st.hx, st.hy, st.hz].sort((a, b) => b - a);
      const sink = rng.range(0.3, 0.6), g = w.heightAt(x, z);
      // Stones that land on others rest on top of them, building a rubble bank.
      let y = g + d[2] * (1 - 2 * sink), lean = 0.35, onStone = false;
      for (const o of fallenNear) if (Math.hypot(o.x - x, o.z - z) < (o.hx + d[0]) * 0.7 && o.y + o.hy + d[2] * 0.7 > y) { y = o.y + o.hy + d[2] * 0.7; lean = 0.45; onStone = true; }
      // Some came to rest against the foot of the wall, on edge.
      const edge = Math.abs(off) < 0.7 && rng.chance(0.45);
      const out = {x, y: edge ? g + d[1] * 0.7 : y, z, yaw: edge ? Math.atan2(-f.tz, f.tx) + rng.range(-0.3, 0.3) : rng.range(0, Math.PI * 2),
        pitch: rng.range(-lean, lean), roll: edge ? -side * rng.range(0.25, 0.6) : rng.range(-lean, lean),
        hx: d[0], hy: edge ? d[1] : d[2], hz: edge ? d[2] : d[1], kind: 4, s: st.s, side: 0, ground: true, onStone: onStone && !edge};
      // Tilting lifts one corner: settle the stone until that corner meets the turf.
      if (!out.onStone) { const gap = cornerGap(w, out); if (gap > 0.02) out.y -= gap - 0.02; }
      fallenNear.push(out);
      if (fallenNear.length > 24) fallenNear.shift();
      return out;
    };
    const place = (st, top) => {
      if (top <= stand(st.s) + rng.range(-0.05, 0.11)) return put(st);
      if (rng.chance(0.55)) put(fallen(st));
      return null;
    };
    // Lay one course along the whole wall, keeping its joints off the joints
    // of the course below ("one over two") and leaving room for through-stones.
    const course = (lenR, below, gaps = []) => {
      const out = [];
      let p = rng.range(0, lenR[0]), gi = 0;
      while (p < S - 0.12) {
        if (gi < gaps.length && p > gaps[gi][0] - 0.02) { p = gaps[gi][1] + 0.01; gi++; continue; }
        const limit = gi < gaps.length ? gaps[gi][0] : S;
        let L = rng.range(lenR[0], lenR[1]);
        for (let k = 0; k < 3 && below.some(j => Math.abs(j - (p + L)) < 0.08); k++) L += 0.11;
        if (limit - (p + L) < lenR[0] * 0.7) L = limit - p;
        if (L > 0.08) {
          const gap = rng.range(0.008, 0.035);
          out.push([p + gap / 2, p + L - gap / 2]);
        }
        p += L;
      }
      return out;
    };
    // Footings: the biggest stones, set into the ground and following it.
    const joints = {};
    for (const side of [1, -1]) {
      joints[side] = [];
      for (const [a, b] of course([0.5, 0.92], [])) {
        const sm = (a + b) / 2, c = cond(sm), f = at(sm);
        if (f.wet || (c < 0.12 && rng.chance(0.45))) continue;
        const gFace = w.heightAt(f.x - f.tz * side * 0.36, f.z + f.tx * side * 0.36);
        const y0 = Math.min(0, gFace - (f.g - 0.1) - 0.06) - (1 - c) * 0.12;
        const hgt = rng.range(0.3, 0.42) - y0;
        const st = put(laid(a, b, y0, hgt, rng.range(0.34, 0.5), side, 0));
        st.ground = true;
        joints[side].push(b);
      }
    }
    // Courses, with through-stones in the second.
    const COURSES = [{y: 0.36, h: 0.22, len: [0.3, 0.62]}, {y: 0.58, h: 0.19, len: [0.26, 0.52]}, {y: 0.77, h: 0.17, len: [0.22, 0.46]}];
    const throughs = [];
    for (let p = rng.range(0.5, 1); p < S - 1; p += rng.range(0.9, 1.4)) throughs.push([p, p + rng.range(0.3, 0.42)]);
    COURSES.forEach((c, ci) => {
      const gaps = ci === 1 ? throughs : [];
      for (const side of [1, -1]) {
        const next = [];
        for (const [a, b] of course(c.len, joints[side], gaps)) {
          const hgt = c.h * rng.range(0.85, 1.08), y0 = c.y + rng.range(-0.01, 0.02);
          place(laid(a, b, y0, hgt, rng.range(0.24, 0.4), side, 1), y0 + hgt);
          next.push(b);
        }
        joints[side] = next;
      }
      if (ci === 1) for (const [a, b] of throughs) {
        const hgt = c.h * rng.range(0.95, 1.1), yMid = c.y + hgt / 2;
        place(laid(a, b, c.y, hgt, 2 * hw(yMid) + rng.range(0.06, 0.18), 0, 2), c.y + hgt);
      }
    });
    // Copes on edge along the top where the wall still stands to full height.
    for (let p = rng.range(0, 0.2); p < S - 0.2;) {
      const th = rng.range(0.1, 0.2);
      const sm = p + th / 2;
      if (cond(sm) > 0.74 && !rng.chance(0.08)) {
        const hgt = rng.range(0.22, 0.34);
        const st = laid(p, p + th, TOP - 0.03, hgt, 2 * hw(TOP) + rng.range(0.02, 0.1), 0, 3);
        st.pitch += 0.16 * n1(sm / 5, 3) + rng.range(-0.06, 0.06);
        put(st);
      } else if (cond(sm) > 0.6 && rng.chance(0.3)) put(fallen(laid(p, p + th, TOP, 0.28, 0.5, 0, 3)));
      p += th + rng.range(0.004, 0.02);
    }
    // Hearting shows where the wall has come down: small packed stones.
    for (let p = 0.3; p < S - 0.3; p += 0.2) {
      const h = stand(p);
      if (h > 0.86 || h < 0.08 || at(p).wet) continue;
      for (let k = rng.int(1, 2); k > 0; k--) {
        const f = at(p + rng.range(-0.1, 0.1)), y = h - 0.03, lat = rng.range(-1, 1) * Math.max(0, hw(y) - 0.12), sz = rng.range(0.035, 0.08);
        put({x: f.x - f.tz * lat, y: f.g - 0.1 + y, z: f.z + f.tx * lat, yaw: rng.range(0, 6.28), pitch: rng.range(-0.3, 0.3), roll: rng.range(-0.3, 0.3),
          hx: sz * rng.range(1, 1.6), hy: sz * rng.range(0.6, 0.9), hz: sz, kind: 5, s: p, side: 0});
      }
    }
    // The hidden core of the wall, as a lofted section every half metre.
    const core = [];
    for (let p = 0; p <= S + 0.01; p += 0.5) {
      const f = at(p), h = stand(p);
      core.push({x: f.x, z: f.z, tx: f.tx, tz: f.tz, base: f.g - 0.12, top: f.g - 0.1 + Math.max(0.12, h - 0.05), s: p, wet: f.wet});
    }
    for (const st of stones) if (st.ground) {
      st.gy = w.heightAt(st.x, st.z);
      st.gx = (w.heightAt(st.x + 0.5, st.z) - st.gy) * 2; st.gz = (w.heightAt(st.x, st.z + 0.5) - st.gy) * 2;
    }
    const colliders = [];
    for (let p = 0.3; p < S; p += 0.6) {
      const f = at(p), h = stand(p);
      if (h > 0.5) colliders.push({x: f.x, z: f.z, r: 0.42, wall: true});
      else if (h > 0.12) colliders.push({x: f.x, z: f.z, r: 0.42, log: true, top: f.g - 0.1 + h + 0.05});
    }
    for (const st of stones) if (st.kind === 4 && st.hx > 0.3) colliders.push({x: st.x, z: st.z, r: st.hx * 0.8, log: true, top: st.y + st.hy});
    // Points worth a look, for visitors and tests: an intact stretch, a breach.
    let best = 0;
    for (let p = 8; p < S - 8; p += 0.5) if (cond(p) > cond(best)) best = p;
    const look = sv => { const f = at(sv); return {x: f.x, y: f.g + 0.5, z: f.z, tx: f.tx, tz: f.tz}; };
    const targets = [{...look(best), kind: 'intact'}, ...breaches.map(b => ({...look(b.s), kind: 'breach'}))];
    // Journal marks along the standing wall, so seeing any good stretch of it counts.
    const marks = [];
    for (let p = 4; p < S - 4; p += 12) { const f = at(p), h = stand(p); if (h > 0.5) marks.push({id: 'stone-wall', x: f.x, z: f.z, y: f.g + h * 0.7}); }
    return {key, seed, site, stones, core, colliders, targets, marks, blocks, moss: clamp(w.sample(site.x, site.z, q).moist * 0.6 + 0.45, 0, 1)};
  }

  addWall(cell, plan) {
    const x0 = cell.cx * CELL, z0 = cell.cz * CELL;
    const inCell = (x, z) => x >= x0 && x < x0 + CELL && z >= z0 && z < z0 + CELL;
    // The wall in this cell, in 8 m chunks along its length: each chunk is
    // its own mesh, so streaming one in is quick and culling is finer.
    const CHUNK = 8, chunks = new Map();
    const chunk = sv => { const k = Math.floor(sv / CHUNK); if (!chunks.has(k)) chunks.set(k, {stones: [], core: []}); return chunks.get(k); };
    for (const st of plan.stones) if (inCell(st.x, st.z)) chunk(st.s).stones.push(st);
    // Core sections, with one more on each side so the loft meets its
    // neighbours without a seam.
    plan.core.forEach((c, i) => {
      const prev = plan.core[i - 1], next = plan.core[i + 1];
      if (inCell(c.x, c.z)) chunk(c.s).core.push(c);
      else if ((prev && inCell(prev.x, prev.z))) chunk(prev.s).core.push(c);
      else if ((next && inCell(next.x, next.z))) chunk(next.s).core.push(c);
      if (inCell(c.x, c.z) && prev && inCell(prev.x, prev.z) && Math.floor(prev.s / CHUNK) !== Math.floor(c.s / CHUNK)) chunk(c.s).core.unshift(prev);
    });
    const cover = [];
    for (const c of plan.core) if (inCell(c.x, c.z) && c.top - c.base > 0.2) cover.push([c.x, c.z, 0.5, 0.56, -Math.atan2(c.tz, c.tx), 1]);
    for (const st of plan.stones) if (inCell(st.x, st.z)) {
      // Grass grows right up to fallen stones, so clear only under their middle.
      if (st.kind === 4) cover.push([st.x, st.z, st.hx * 0.75, st.hz * 0.75, st.yaw, 0]);
      // Footings left standing in a breach.
      else if (st.kind === 0 && !plan.core.some(c => Math.abs(c.s - st.s) < 0.3 && c.top - c.base > 0.2)) cover.push([st.x, st.z, st.hx * 0.9, st.hz * 0.9, st.yaw, 1]);
    }
    const targets = plan.targets.filter(t => inCell(t.x, t.z));
    let first = true;
    for (const [k, ch] of [...chunks].sort((a, b) => a[0] - b[0])) {
      if (!ch.stones.length && ch.core.length < 2) continue;
      ch.core.sort((a, b) => a.s - b.s);
      const ref = ch.stones[0] || ch.core[0];
      cell.landmarks.push({id: 'stone-wall', key: plan.key + ':' + cell.cx + ',' + cell.cz + ':' + k, seed: plan.seed,
        x: ref.x, y: ref.y ?? ref.base, z: ref.z, stones: ch.stones, core: ch.core, moss: plan.moss,
        cover: first ? cover : [], targets: first ? targets : []});
      first = false;
    }
    for (const c of plan.colliders) if (inCell(c.x, c.z)) cell.colliders.push(c);
    for (const m of plan.marks) if (inCell(m.x, m.z)) cell.features.push(m);
    if (!cell.features.some(f => f.id === 'stone-wall')) cell.features.push({id: 'stone-wall', x: plan.site.x, z: plan.site.z, y: this.world.heightAt(plan.site.x, plan.site.z) + 0.6});
  }

}
