// Deterministic placement of trees, understory, rocks, logs and ground
// plants in 32 m cells. A cell is identical whenever it is regenerated.
import {rngFor, clamp, smoothstep} from '../core/random.js';
import {Noise2D} from '../core/noise.js';

export const CELL = 32;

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
    const cell = {cx, cz, full, trees: [], rocks: [], logs: [], plants: [], colliders: [], features: []};
    const sites = w.sitesNear(x0 + CELL / 2, z0 + CELL / 2, 60);
    const near = (id, r) => sites.find(q => q.id === id && Math.hypot(q.x - (x0 + CELL / 2), q.z - (z0 + CELL / 2)) < r + 30);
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
      if (roll > p) continue;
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
      if (this.blocked(cell, x, z, 1.2)) continue;
      const sp = s.conifer > 0.5 ? (pick < 0.6 ? 'fir' : 'sapling') : (pick < 0.55 ? 'hazel' : 'sapling');
      const list = this.tv[sp];
      this.addTree(cell, list[Math.floor(vr * list.length) % list.length], x, z, 0.7 + 0.5 * sc, rng, s, sp);
    }

    // ---- rocks
    const tor = near('tor', 12), field = near('boulder-field', 30);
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
      if (field && Math.hypot(field.x - x, field.z - z) < 32) p += 0.5;
      if (roll > p) continue;
      let size = big < 0.7 ? 0.25 + big * 0.9 : 0.9 + Math.pow((big - 0.7) / 0.3, 2) * 2.6;
      if (s.water !== undefined) size = 0.2 + big * 0.5;
      if (field) size *= 1.4;
      this.addRock(cell, x, z, size, vr, rng, s);
      rockCount++;
    }
    this.addBrookStones(cell, x0, z0);
    this.addPondBanks(cell, x0, z0);
    if (tor && Math.floor(tor.x / CELL) === cx && Math.floor(tor.z / CELL) === cz) {
      // A tor: a stack of large weathered boulders on high ground.
      const count = rng.int(5, 9);
      for (let k = 0; k < count; k++) {
        const a = rng.range(0, Math.PI * 2), d = rng.range(0, 5);
        this.addRock(cell, tor.x + Math.cos(a) * d, tor.z + Math.sin(a) * d, rng.range(2.2, 4.2), rng.next(), rng, w.sample(tor.x, tor.z, s), k > 3 ? 1.6 : 0);
      }
      cell.features.push({id: 'tor', x: tor.x, z: tor.z, y: s.h + 3});
    }
    const stones = near('standing-stones', 9);
    if (stones && Math.floor(stones.x / CELL) === cx && Math.floor(stones.z / CELL) === cz) {
      const count = rng.int(7, 12), R = rng.range(6, 9);
      for (let k = 0; k < count; k++) {
        const a = k / count * Math.PI * 2 + rng.range(-0.1, 0.1);
        const x = stones.x + Math.cos(a) * R, z = stones.z + Math.sin(a) * R;
        const h = w.heightAt(x, z);
        cell.rocks.push({variant: 10 + (k % 2), x, y: h - 0.3, z, rot: a + Math.PI / 2, sx: rng.range(0.7, 1.0), sy: rng.range(1.6, 2.6), sz: rng.range(0.45, 0.6),
          moss: 0.5, tilt: rng.range(-0.06, 0.06)});
        cell.colliders.push({x, z, r: 0.8});
      }
      cell.features.push({id: 'standing-stones', x: stones.x, z: stones.z, y: w.heightAt(stones.x, stones.z) + 1.5});
    }

    // ---- fallen logs
    const logP = 0.45 * (0.3 + 0.7 * this.world.climate(x0 + 16, z0 + 16, {}).mature);
    for (let k = 0; k < 2; k++) {
      const x = x0 + rng.range(2, CELL - 2), z = z0 + rng.range(2, CELL - 2);
      const roll = rng.next(), vr = rng.next();
      w.sample(x, z, s);
      if (s.water !== undefined || s.forest < 0.35 || roll > logP * s.forest) continue;
      if (this.blocked(cell, x, z, 2)) continue;
      this.addLog(cell, x, z, rng.range(0, Math.PI), rng.range(4, 11), rng.range(0.18, 0.42), Math.floor(vr * 4), rng, s);
    }
    const giant = near('giant-log', 10);
    if (giant && Math.floor(giant.x / CELL) === cx && Math.floor(giant.z / CELL) === cz) {
      // A huge fallen trunk bridging a brook.
      const ang = Math.atan2(giant.dirZ, giant.dirX) + Math.PI / 2 + rng.range(-0.3, 0.3);
      this.addLog(cell, giant.x, giant.z, ang, Math.max(14, giant.span + 6), 0.75, 1, rng, w.sample(giant.x, giant.z, s), true);
      cell.features.push({id: 'giant-log', x: giant.x, z: giant.z, y: s.h + 1});
    }
    const wall = near('stone-wall', 40);
    if (wall) this.addWall(cell, wall, rng);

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
      if (this.blocked(cell, x, z, 0.5)) continue;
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

  addWall(cell, wall, rng) {
    // A tumbled dry-stone wall: a line of stones crossing this cell, with gaps.
    const w = this.world;
    const ang = (wall.r || 0.3) * Math.PI;
    const ux = Math.cos(ang), uz = Math.sin(ang);
    const x0 = cell.cx * CELL, z0 = cell.cz * CELL;
    for (let t = -40; t <= 40; t += 0.9) {
      const x = wall.x + ux * t + Math.sin(t * 0.05) * 2, z = wall.z + uz * t + Math.cos(t * 0.04) * 2;
      if (x < x0 || x >= x0 + CELL || z < z0 || z >= z0 + CELL) continue;
      const gap = Math.sin(t * 0.17 + wall.r * 10) + Math.sin(t * 0.41);
      if (gap > 1.25) continue;
      const y = w.heightAt(x, z);
      const layers = gap > 0.6 ? 1 : 2;
      for (let l = 0; l < layers; l++) {
        cell.rocks.push({variant: rng.int(0, 9), x: x + rng.range(-0.15, 0.15), y: y + 0.12 + l * 0.38, z: z + rng.range(-0.15, 0.15), rot: ang + rng.range(-0.4, 0.4),
          sx: rng.range(0.5, 0.75), sy: rng.range(0.28, 0.4), sz: rng.range(0.35, 0.5), moss: 0.75, tilt: rng.range(-0.1, 0.1)});
      }
      cell.colliders.push({x, z, r: 0.45, wall: true});
    }
    if (!cell.features.some(f => f.id === 'stone-wall')) cell.features.push({id: 'stone-wall', x: wall.x, z: wall.z, y: w.heightAt(wall.x, wall.z) + 0.6});
  }
}
