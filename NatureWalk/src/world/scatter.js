// Deterministic placement of trees, understory, rocks, logs and ground
// plants in 32 m cells. A cell is identical whenever it is regenerated.
import {rngFor, clamp, lerp, smoothstep} from '../core/random.js';
import {Noise2D} from '../core/noise.js';
import {isSpruceStudy} from './spruce-study.js';
import {woodlandFloor} from './woodland-floor.js';
import {brookBankWidth, brookSurface} from './worldgen.js';

export const CELL = 32;

export const PLANT = {fern: 0, bracken: 1, reed: 2, mushroom: 3, flower: 4, lily: 5, moss: 6, ivy: 7,
  sorrel: 8, sedge: 9, vine: 10, woodlandGrass: 11};
export const FLOWER = {daisy: 0, buttercup: 1, bluebell: 2, poppy: 3, cornflower: 4, foxglove: 5, clover: 6, anemone: 7};

// Two points on the underside of each normalized deadwood scan. The first
// scan sits on its stem, and the second bears on the root plate and stem.
const DEADWOOD_CONTACTS = [
  [[-0.299, -0.395, -0.807], [0.351, -0.567, -0.609]],
  [[-0.317, -2.334, -1.144], [0.327, -0.761, 0.418]],
];

export class Scatter {
  constructor(world, treeVariants, season, sampleVeteranBase, baseFootprints = []) {
    this.world = world;
    this.seed = world.seed;
    this.tv = treeVariants;          // species -> [variant indices]
    this.season = season;
    this.sampleVeteranBase = sampleVeteranBase;
    this.baseFootprints = baseFootprints;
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

  install(cell) {
    if (this.has(cell.cx, cell.cz, cell.full)) return false;
    cell.used = performance.now();
    this.cells.set(this.key(cell.cx, cell.cz), cell);
    return true;
  }

  prune(cx, cz, keepRadiusCells) {
    if (this.cells.size < 2600) return;
    for (const [k, c] of this.cells) if (Math.max(Math.abs(c.cx - cx), Math.abs(c.cz - cz)) > keepRadiusCells) this.cells.delete(k);
  }

  speciesWeights(x, z, c) {
    const stand = this.nStand.get(x / 70, z / 70), stand2 = this.nStand.get(x / 55 + 40, z / 55 - 9);
    const con = c.conifer, bir = c.birch * (1 - con * 0.7);
    const broad = (1 - con) * (1 - bir * 0.6);
    const birchW = bir * 1.3 + (1 - c.mature) * 0.25;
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
    const glade = near('birch-glade', 42), ancient = near('ancient-tree', 0);

    // Uneven spacing leaves real gaps between stands and room for saplings.
    for (let i = 0; i < 75; i++) {
      const x = x0 + rng.range(0, CELL), z = z0 + rng.range(0, CELL);
      const roll = rng.next(), r2 = rng.next(), r3 = rng.next(), r4 = rng.next();
      w.sample(x, z, s);
      if (s.water !== undefined || s.waterEdge < 1.6) continue;
      const stand = smoothstep(0.26, 0.76, 0.51 + this.nStand.get(x / 12.5 + 39, z / 12.5 - 20) * 0.67);
      let p = s.forest * (0.21 + stand * 0.36);
      if (s.open > 0.6) p = Math.max(p, 0.0045);           // lone meadow trees
      if (glade) p *= 0.15 + 0.85 * smoothstep(26, 43, Math.hypot(glade.x - x, glade.z - z));
      if (ancient) p *= smoothstep(3.1, 7.7, Math.hypot(ancient.x - x, ancient.z - z));
      if (roll > p || this.blocked(cell, x, z, 1.12 + s.mature * 0.85)) continue;
      const n = w.normalAt(x, z, 1.2);
      if (n[1] < 0.8) continue;
      const weights = this.speciesWeights(x, z, s);
      if (s.forest < 0.15) { weights[0] *= 3; weights[4] *= 0.3; }   // meadow trees: mostly oaks
      let k = 0, tot = 0; for (const v of weights) tot += v;
      let r = r2 * tot; for (k = 0; k < weights.length - 1; k++) { r -= weights[k]; if (r <= 0) break; }
      const list = this.tv[names[k]];
      if (!list || !list.length) continue;
      const variant = list[Math.floor(r3 * list.length) % list.length];
      const age = Math.pow(r4, 0.53);
      let scale = (0.43 + 0.79 * age) * (0.8 + 0.4 * s.mature);
      if (s.forest < 0.2) scale *= 1.15;
      this.addTree(cell, variant, x, z, scale, rng, s, names[k]);
    }

    // ---- rare landmark trees
    if (glade) this.addBirchGlade(cell, glade, ancient, x0, z0);
    if (ancient && Math.floor(ancient.x / CELL) === cx && Math.floor(ancient.z / CELL) === cz) {
      const oak = rngFor(this.seed, 'veteran-oak', ancient.x, ancient.z);
      const tree = this.addTree(cell, this.tv.ancient[0], ancient.x, ancient.z, oak.range(0.93, 1.13), oak, w.sample(ancient.x, ancient.z, s), 'ancient');
      cell.features.push({id: 'ancient-tree', x: ancient.x, z: ancient.z, y: s.h + 4.8});
      if (full && this.sampleVeteranBase) this.addOakGroundCover(cell, tree);
    }
    if (!full) return cell;
    if (ancient && season !== 'winter') this.addOakUnderstory(cell, ancient, x0, z0);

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
      if (s.cliffFace > 0.35 && slope > 0.13) continue;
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
    this.addCliffScree(cell, x0, z0);
    if (tor && Math.floor(tor.x / CELL) === cx && Math.floor(tor.z / CELL) === cz) {
      const bearing = rng.range(0, Math.PI * 2);
      const footings = [];
      for (let k = 0; k < 3; k++) {
        const heading = bearing + k * Math.PI * 2 / 3;
        const x = tor.x + Math.cos(heading) * 1.96, z = tor.z + Math.sin(heading) * 1.96;
        const rock = this.addRock(cell, x, z, rng.range(2.0, 2.8), rng.next(), rng, w.sample(x, z, s), -0.17);
        rock.sy = rng.range(0.91, 1.47);
        footings.push(rock.y + rock.sy * 0.70);
      }
      const footing = footings.sort((a, b) => a - b)[1];
      const crown = this.addRock(cell, tor.x, tor.z, rng.range(2.5, 3.3), rng.next(), rng, w.sample(tor.x, tor.z, s));
      crown.sy = rng.range(0.75, 1.25);
      crown.y = footing + crown.sy * 0.41;
      for (let k = 0; k < 7; k++) {
        const heading = bearing + k * 2.4, radius = rng.range(2.6, 5.5);
        const x = tor.x + Math.cos(heading) * radius, z = tor.z + Math.sin(heading) * radius;
        this.addRock(cell, x, z, rng.range(0.16, 0.65), rng.next(), rng, w.sample(x, z, s));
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
      const ground = w.sample(giant.x, giant.z, s), y = ground.h + 1;
      this.addLog(cell, giant.x, giant.z, ang, Math.max(14, giant.span + 6), 0.75, 1, rng, ground, true);
      cell.features.push({id: 'giant-log', x: giant.x, z: giant.z, y});
    }
    const wall = near('stone-wall', 40);
    if (wall) this.addWall(cell, wall);

    // ---- ground plants
    const flowersSeason = {spring: 1, summer: 0.85, autumn: 0.2, winter: 0}[season];
    const wild = near('wildflowers', 45);
    for (let j = 0; j < 16; j++) for (let i = 0; i < 16; i++) {
      const x = x0 + i * 2 + rng.range(0, 2), z = z0 + j * 2 + rng.range(0, 2);
      const roll = rng.next(), kind = rng.next(), sc = rng.next(), hue = rng.next();
      w.sample(x, z, s);
      const patch = 0.5 + 0.5 * this.nPatch.get(x / 9, z / 9);
      if (s.water !== undefined) {
        if (s.inPond && s.waterDepth < 1.5 && season !== 'winter') {
          const bed = this.nPatch.get(x * 0.12 - 17, z * 0.12 + 44);
          if (roll < 0.14 + 0.53 * smoothstep(-0.25, 0.58, bed)) {
            const pads = rngFor(this.seed, 'lilies', x * 32, z * 32);
            const count = pads.int(3, 7);
            for (let k = 0; k < count; k++) {
              const px = x + pads.range(-0.65, 0.65), pz = z + pads.range(-0.65, 0.65);
              const water = w.waterAt(px, pz);
              if (water?.inPond) cell.plants.push({type: PLANT.lily, x: px, y: water.water + 0.005,
                z: pz, rot: pads.range(0, Math.PI * 2), scale: pads.range(0.51, 1.29), hue: pads.next(),
                kind: season === 'summer' && pads.chance(0.075) ? 1 : 0});
            }
          }
        }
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
    this.addSpruceUnderstory(cell);
    this.addTreeBasePlants(cell);
    const ring = near('fairy-ring', 3);
    if (ring && Math.floor(ring.x / CELL) === cx && Math.floor(ring.z / CELL) === cz) {
      const count = rng.int(14, 22), R = rng.range(1.6, 2.6);
      for (let k = 0; k < count; k++) {
        const a = k / count * Math.PI * 2 + rng.range(-0.08, 0.08), x = ring.x + Math.cos(a) * R, z = ring.z + Math.sin(a) * R;
        cell.plants.push({type: PLANT.mushroom, x, y: w.heightAt(x, z), z, rot: rng.range(0, 6.28), scale: rng.range(0.8, 1.3), hue: rng.next(), kind: 1});
      }
      cell.features.push({id: 'fairy-ring', x: ring.x, z: ring.z, y: w.heightAt(ring.x, ring.z) + 0.3});
    }
    this.addWoodlandDebris(cell, x0, z0);
    return cell;
  }

  addWoodlandDebris(cell, x0, z0) {
    const w = this.world, s = this.s, floor = {};
    const rng = rngFor(this.seed, 'woodland-debris', cell.cx, cell.cz);
    const place = (ax, az, ay, bx, bz, by, radius, variant, moss) => {
      const length = Math.hypot(bx - ax, bz - az);
      const x = (ax + bx) / 2, z = (az + bz) / 2;
      const y = (ay + by) / 2;
      if (Math.abs(w.heightAt(x, z) - y) > 0.13 + radius) return;
      cell.logs.push({variant, x, y: y + radius * 0.42, z, rot: Math.atan2(bz - az, bx - ax),
        pitch: Math.atan2(by - ay, length), length: Math.hypot(length, by - ay), radius, moss});
    };
    for (let k = 0; k < 105; k++) {
      const x = x0 + rng.range(0, CELL), z = z0 + rng.range(0, CELL);
      if (w.sampleFar(x, z, s).forest < 0.45) continue;
      w.sample(x, z, s);
      if (s.waterEdge < 0.55 || this.blocked(cell, x, z, 0.09)) continue;
      const slope = s.rock >= 0.24 || s.gorgeBank > 0.1 ? 1 - w.normalAt(x, z, 1)[1] : 0;
      woodlandFloor(w, x, z, s, slope, floor);
      const chance = floor.leaves * 1.15 + floor.needles * 0.57 + floor.earth * 0.61 + floor.carpet * 0.23;
      if (rng.next() > chance) continue;
      const angle = rng.range(0, Math.PI * 2), reach = rng.range(0.12, 0.64);
      const dx = Math.cos(angle) * reach, dz = Math.sin(angle) * reach;
      place(x - dx, z - dz, w.heightAt(x - dx, z - dz), x + dx, z + dz, w.heightAt(x + dx, z + dz),
        rng.range(0.009, 0.039), rng.int(4, 5), s.moist * rng.range(0.12, 0.77));
    }
    for (const tree of cell.trees) {
      w.sample(tree.x, tree.z, s);
      if (s.rock < 0.24 && s.gorgeBank <= 0.1) continue;
      const n = w.normalAt(tree.x, tree.z, 1);
      if (woodlandFloor(w, tree.x, tree.z, s, 1 - n[1], floor).earth < 0.28) continue;
      const downslope = Math.atan2(n[2], n[0]);
      for (let root = 0; root < 3; root++) {
        const angle = downslope + (root - 1) * rng.range(0.48, 1.14);
        const dx = Math.cos(angle), dz = Math.sin(angle);
        const length = rng.range(0.68, 1.63) * tree.scale;
        const ax = tree.x + dx * 0.18, az = tree.z + dz * 0.18;
        const bx = ax + dx * length, bz = az + dz * length;
        place(ax, az, w.heightAt(ax, az) + 0.045, bx, bz, w.heightAt(bx, bz) - 0.016,
          tree.scale * rng.range(0.070, 0.131), 7 + root, s.moist * 0.72);
      }
    }
  }

  blocked(cell, x, z, r) {
    for (const c of cell.colliders) if (Math.hypot(c.x - x, c.z - z) < c.r + r) return true;
    return false;
  }

  addTreeBasePlants(cell) {
    if (this.season === 'winter') return;
    const w = this.world, s = this.s;
    for (const tree of cell.trees) {
      if (tree.species === 'ancient' || tree.species === 'snag' || tree.scale < 0.53) continue;
      const rng = rngFor(this.seed, 'tree-base-plants', tree.x, tree.z);
      w.sample(tree.x, tree.z, s);
      if (s.waterEdge < 0.38 || s.moist < 0.20) continue;
      const wet = s.moist > 0.65;
      const trunk = cell.colliders.find(c => c.tree && c.x === tree.x && c.z === tree.z);
      if (!trunk) continue;
      const bark = Math.max(0.065, trunk.r - 0.134);
      const footprint = this.baseFootprints[tree.variant];
      const windward = rng.range(0, Math.PI * 2);
      const groups = rng.int(wet ? 4 : 3, wet ? 7 : 5);
      const closeShoots = Math.round(3 + 3 * smoothstep(0.16, 0.65, bark));
      for (let patch = 0; patch < groups; patch++) {
        const centre = windward + patch * 2.39996 + rng.range(-0.53, 0.47);
        const spread = rng.range(0.13, 0.55);
        const reach = rng.range(0.19, 0.88) * tree.scale;
        const closeCount = closeShoots + rng.int(-1, wet ? 2 : 1);
        const count = closeCount + rng.int(2, wet ? 4 : 3);
        for (let i = 0; i < count; i++) {
          const atBark = i < Math.ceil(closeCount * 0.55);
          const inFringe = i < closeCount;
          const a = centre + rng.range(-spread, spread) * (atBark ? 0.91 : 1.26);
          const dx = Math.cos(a), dz = Math.sin(a);
          let aroundBark = bark;
          if (footprint) {
            const [low, high] = footprint, rays = low.length;
            const turn = (a + tree.rot) / (Math.PI * 2);
            const ray = (turn - Math.floor(turn)) * rays;
            const j = Math.floor(ray), next = (j + 1) % rays, blend = ray - j;
            const elevation = (w.heightAt(tree.x + dx * bark, tree.z + dz * bark) - tree.y) / tree.scale;
            const radius = lerp(lerp(low[j], low[next], blend), lerp(high[j], high[next], blend),
              smoothstep(0.045, 0.215, elevation));
            if (radius > 0.032) aroundBark = radius * tree.scale;
          }
          const gap = atBark ? rng.range(0.009, 0.023) : inFringe ? rng.range(0.032, 0.148)
            : reach * rng.range(0.54, 1.53);
          const r = aroundBark + gap;
          const x = tree.x + dx * r, z = tree.z + dz * r;
          w.sample(x, z, s);
          if (s.water !== undefined || s.cliffFace > 0.4 || w.normalAt(x, z, 0.28)[1] < (inFringe ? 0.66 : 0.74)) continue;
          const hue = rng.next();
          const type = atBark || hue < (inFringe ? 0.68 : 0.27) ? PLANT.woodlandGrass : hue < 0.72 ? PLANT.sedge
            : hue < 0.85 && wet ? PLANT.sorrel : wet && i === closeCount ? PLANT.fern : PLANT.ivy;
          const scale = atBark ? rng.range(0.74, 1.42) : inFringe ? rng.range(0.59, 1.22) : rng.range(0.47, 1.09);
          cell.plants.push({type, x, z, y: s.h - 0.013, rot: -a + rng.range(-0.62, 0.62), hue, scale});
        }
      }
    }
  }

  addSpruceUnderstory(cell) {
    if (this.season === 'winter') return;
    for (const tree of cell.trees) {
      if (tree.species !== 'spruce') continue;
      if (tree.spruceStudy) {
        this.addSpruceStudyUnderstory(cell, tree);
        continue;
      }
      const rng = rngFor(this.seed, 'spruce-understory', tree.x, tree.z);
      const phase = rng.range(0, 2 * Math.PI);
      const damp = this.world.sample(tree.x, tree.z, this.s).moist;
      const patches = damp > 0.62 ? 4 : 3;
      for (let patch = 0; patch < patches; patch++) {
        const a = phase + patch * 2.39996 + rng.range(-0.49, 0.47);
        const reach = tree.scale * rng.range(0.78, 2.06);
        const cx = tree.x + Math.cos(a) * reach, cz = tree.z + Math.sin(a) * reach;
        const count = rng.int(12, 17);
        for (let i = 0; i < count; i++) {
          const az = a + i * 2.39996 + rng.range(-0.38, 0.38);
          const spread = Math.sqrt(i / count) * rng.range(0.44, 1.18);
          const x = cx + Math.cos(az) * spread, z = cz + Math.sin(az) * spread;
          if (Math.hypot(x - tree.x, z - tree.z) < tree.scale * 0.43 || this.blocked(cell, x, z, 0.04)) continue;
          const s = this.world.sample(x, z, this.s);
          if (s.water !== undefined || s.cliffFace > 0.32) continue;
          const type = i < 4 ? PLANT.fern : i < 8 ? PLANT.sedge : PLANT.sorrel;
          const scale = type === PLANT.fern ? rng.range(0.92, 1.53) : rng.range(0.75, 1.27);
          cell.plants.push({type, x, y: s.h - 0.016, z, rot: rng.range(0, 2 * Math.PI), scale, hue: rng.next()});
        }
      }
    }
  }

  addSpruceStudyUnderstory(cell, tree) {
    const rng = rngFor(this.seed, 'spruce-study-understory', tree.x, tree.z);
    const patches = [
      {angle: 2.0, reach: 0.82, width: 0.82, count: 21},
      {angle: 3.3, reach: 1.40, width: 1.04, count: 23},
      {angle: 3.9, reach: 2.8, width: 1.31, count: 26},
      {angle: 0.24, reach: 1.85, width: 1.05, count: 20},
      {angle: 1.94, reach: 3.58, width: 0.88, count: 17},
    ];
    for (const {angle, reach, width, count} of patches) {
      const cx = tree.x + Math.cos(angle) * reach, cz = tree.z + Math.sin(angle) * reach;
      for (let i = 0; i < count; i++) {
        const a = i * 2.39996 + rng.range(-0.43, 0.43);
        const r = Math.sqrt(i / count) * width * rng.range(0.65, 1.28);
        const x = cx + Math.cos(a) * r, z = cz + Math.sin(a) * r;
        if (this.blocked(cell, x, z, 0.06)) continue;
        const s = this.world.sample(x, z, this.s);
        if (s.water !== undefined || s.cliffFace > 0.32) continue;
        const type = i < 4 ? PLANT.fern : i < 10 ? PLANT.sedge : reach > 2.7 && i % 3 === 0 ? PLANT.woodlandGrass : PLANT.sorrel;
        const scale = type === PLANT.fern ? rng.range(0.88, 1.46) : rng.range(0.67, 1.23);
        cell.plants.push({type, x, y: s.h - 0.014, z, rot: rng.range(0, 2 * Math.PI), scale, hue: rng.next()});
      }
    }
  }

  addBirchGlade(cell, site, ancient, x0, z0) {
    const w = this.world, variants = this.tv.birch;
    if (!variants?.length) return;
    const layout = rngFor(this.seed, 'birch-cohorts', site.x, site.z);
    const offset = layout.range(0, Math.PI * 2);
    for (let group = 0; group < 11; group++) {
      const az = offset + group * 2.39996 + layout.range(-0.38, 0.38);
      const radius = Math.sqrt((group + 0.5) / 11) * layout.range(23, 34);
      const gx = site.x + Math.cos(az) * radius, gz = site.z + Math.sin(az) * radius;
      const cohort = layout.int(3, 7);
      const age = layout.range(0.52, 1.07);
      for (let i = 0; i < cohort; i++) {
        const rng = rngFor(this.seed, 'birch-stem', site.x, site.z, group, i);
        const turn = az + i * 2.39996 + rng.range(-0.65, 0.65);
        const spread = i === 0 ? 0 : Math.sqrt(i) * rng.range(0.88, 2.08);
        const x = gx + Math.cos(turn) * spread, z = gz + Math.sin(turn) * spread;
        if (x < x0 || x >= x0 + CELL || z < z0 || z >= z0 + CELL) continue;
        const underOak = ancient && Math.hypot(ancient.x - x, ancient.z - z) < 4.8;
        if (underOak || this.blocked(cell, x, z, 0.65)) continue;
        const s = w.sample(x, z, this.s);
        if (s.water !== undefined || s.waterEdge < 1.4 || w.normalAt(x, z, 1)[1] < 0.81) continue;
        const scale = i === cohort - 1 ? rng.range(0.22, 0.41) : age * rng.range(0.78, 1.16);
        this.addTree(cell, variants[rng.int(0, variants.length - 1)], x, z, scale, rng, s, 'birch');
      }
      if (cell.full && this.season !== 'winter') {
        for (let i = 0; i < cohort + 3; i++) {
          const rng = rngFor(this.seed, 'birch-fern', site.x, site.z, group, i);
          const a = az + rng.range(-1.15, 1.07), d = rng.range(2.2, 7.2);
          const x = gx + Math.cos(a) * d, z = gz + Math.sin(a) * d;
          if (x < x0 || x >= x0 + CELL || z < z0 || z >= z0 + CELL || this.blocked(cell, x, z, 0.36)) continue;
          const s = w.sample(x, z, this.s);
          if (s.water !== undefined || s.cliffFace > 0.4) continue;
          cell.plants.push({type: rng.chance(0.63) ? PLANT.bracken : PLANT.fern, x, y: s.h, z,
            rot: rng.range(0, Math.PI * 2), scale: rng.range(0.52, 1.03), hue: rng.next()});
        }
      }
    }
  }

  addOakUnderstory(cell, site, x0, z0) {
    const layout = rngFor(this.seed, 'oak-understory', site.x, site.z);
    const bearing = layout.range(0, Math.PI * 2);
    for (let group = 0; group < 5; group++) {
      const angle = bearing + group * 2.39996 + layout.range(-0.36, 0.38);
      const d = group === 3 ? layout.range(2.55, 4.15) : layout.range(1.72, 2.16);
      const gx = site.x + Math.cos(angle) * d, gz = site.z + Math.sin(angle) * d;
      const count = layout.int(6, 12);
      for (let i = 0; i < count; i++) {
        const rng = rngFor(this.seed, 'oak-base-plant', site.x, site.z, group, i);
        const spread = i === 0 ? 0 : rng.range(0.12, 0.93);
        const turn = i * 2.39996 + rng.range(-0.65, 0.65);
        const x = gx + Math.cos(turn) * spread, z = gz + Math.sin(turn) * spread;
        if (x < x0 || x >= x0 + CELL || z < z0 || z >= z0 + CELL) continue;
        if (Math.hypot(x - site.x, z - site.z) < 1.52 || this.blocked(cell, x, z, 0)) continue;
        const s = this.world.sample(x, z, this.s);
        if (s.water !== undefined || s.cliffFace > 0.32) continue;
        const fern = i === 0 || (group < 3 && i === 2);
        cell.plants.push({type: fern ? PLANT.fern : PLANT.flower, kind: FLOWER.clover,
          x, y: s.h - 0.014, z, rot: rng.range(0, Math.PI * 2),
          scale: fern ? rng.range(0.48, 0.84) : rng.range(0.59, 0.96), hue: rng.next()});
      }
    }
  }

  addOakGroundCover(cell, tree) {
    const layout = rngFor(this.seed, 'oak-ground-cover', tree.x, tree.z);
    // Different footprints give the colonies space to run out into the
    // surrounding grass, with smaller tufts tucked against the bark.
    const patches = [
      {type: PLANT.ivy, arc: 0.95, spread: 1.30},
      {type: PLANT.sorrel, arc: 0.66, spread: 0.84},
      {type: PLANT.sedge, arc: 0.56, spread: 0.61},
      {type: PLANT.ivy, arc: 0.80, spread: 0.99},
      {type: PLANT.sorrel, arc: 0.77, spread: 0.98},
      {type: PLANT.ivy, arc: 0.90, spread: 1.24},
      {type: PLANT.sedge, arc: 0.64, spread: 0.74},
    ];
    const offset = layout.range(0, Math.PI * 2);
    const shoots = [];
    for (let group = 0; group < patches.length; group++) {
      const {type, arc, spread} = patches[group];
      const angle = offset + group * Math.PI * 2 / patches.length + layout.range(-0.16, 0.16);
      const count = Math.ceil(arc / 0.15);
      for (let i = 0; i < count; i++) {
        const cross = (i + 0.5) / count * 2 - 1;
        const bearing = angle + arc * cross * 0.5 + layout.range(-0.08, 0.08);
        const depth = spread * (0.42 + 0.58 * Math.sqrt(1 - cross * cross)) * layout.range(0.72, 1.12);
        const climb = type === PLANT.ivy ? (i === 1 || i === count - 2) : type === PLANT.sedge && i === 1;
        shoots.push({type, bearing, depth, climb});
      }
    }
    const radii = this.sampleVeteranBase(tree, this.world, shoots.map(shoot => shoot.bearing));
    for (let i = 0; i < shoots.length; i++) {
      const {bearing, depth, type, climb} = shoots[i];
      if (radii[i] === null || (this.season === 'winter' && type === PLANT.sorrel)) continue;
      const rng = rngFor(this.seed, 'oak-colony-shoot', tree.x, tree.z, i);
      const gaps = [rng.range(0.045, 0.17), depth * rng.range(0.40, 0.73)];
      if (rng.chance(0.53)) gaps.push(depth * rng.range(0.78, 1.13));
      for (const gap of gaps) {
        const distance = radii[i] + gap, angle = bearing + rng.range(-0.055, 0.055);
        const x = tree.x + Math.cos(angle) * distance, z = tree.z + Math.sin(angle) * distance;
        const s = this.world.sample(x, z, this.s);
        if (s.water !== undefined) continue;
        cell.plants.push({type, x, y: s.h - 0.012, z, rot: -angle + rng.range(-1.05, 1.05),
          scale: rng.range(0.82, type === PLANT.sorrel ? 1.19 : 1.40), hue: rng.next()});
      }
      if (climb) this.addOakVine(cell, tree, bearing, radii[i], rng);
    }
    this.addOakGrass(cell, tree);
  }

  addOakGrass(cell, tree) {
    const layout = rngFor(this.seed, 'oak-grass-colonies', tree.x, tree.z);
    const turn = Math.PI * 2;
    const start = layout.range(0, turn);
    const colonies = Array.from({length: 6}, (_, i) => ({
      bearing: start + (i + layout.range(0.10, 0.90)) * turn / 6,
      spread: layout.range(0.09, 0.23),
      depth: layout.range(0.12, 0.88),
      weight: layout.range(0.45, 1.75),
    }));
    const weights = colonies.map(colony => colony.weight);
    // Leave room for the narrow crown on each side of the root point so
    // its stems stay inside the corresponding distance band.
    const bands = [
      {seed: 'oak-grass', roots: 152, minGap: 0.008, maxGap: 0.016},
      {seed: 'oak-grass-fringe', roots: 136, minGap: 0.034, maxGap: 0.144},
    ];
    const plant = (rng, phase, shoots) => {
      const angles = shoots.map(shoot => shoot.angle);
      const radii = this.sampleVeteranBase(tree, this.world, angles, {groundEdge: true});
      for (let i = 0; i < shoots.length; i++) {
        if (radii[i] === null) continue;
        const {angle, gap, size = 1} = shoots[i];
        const radius = radii[i] + gap;
        const x = tree.x + Math.cos(angle) * radius;
        const z = tree.z + Math.sin(angle) * radius;
        const s = this.world.sample(x, z, this.s);
        if (s.water !== undefined) continue;
        const growth = 0.5 + 0.5 * Math.sin(angle * 3 + phase);
        cell.plants.push({type: PLANT.woodlandGrass, x, y: s.h - 0.012, z,
          rot: -angle + rng.range(-0.32, 0.32), scale: size * (rng.range(0.62, 1.04) + 0.12 * growth), hue: rng.next()});
      }
    };
    for (const {seed, roots, minGap, maxGap} of bands) {
      const rng = rngFor(this.seed, seed, tree.x, tree.z);
      const phase = rng.range(0, turn);
      const count = Math.round(roots * tree.scale);
      // Scattered roots connect the colonies around the whole trunk.
      const scattered = Math.round(count * 0.36);
      const shoots = [];
      for (let i = 0; i < scattered; i++) {
        shoots.push({angle: phase + (i + rng.next()) * turn / scattered, gap: rng.range(minGap, maxGap)});
      }
      for (let i = scattered; i < count; i++) {
        const colony = colonies[rng.weighted(weights)];
        const angle = rng.gauss(colony.bearing, colony.spread);
        const depth = clamp(rng.gauss(colony.depth, 0.19), 0, 1);
        shoots.push({angle, gap: minGap + (maxGap - minGap) * depth});
      }
      plant(rng, phase, shoots);
    }

    // Stronger colonies extend into the clearing and taper into the short grass.
    const rng = rngFor(this.seed, 'oak-grass-spread', tree.x, tree.z);
    const strongest = colonies.slice().sort((a, b) => b.weight - a.weight);
    const extensions = [{reach: 1.48, roots: 44}, {reach: 0.89, roots: 27}, {reach: 0.43, roots: 13}];
    const shoots = [];
    for (let patch = 0; patch < extensions.length; patch++) {
      const colony = strongest[patch];
      const {reach, roots} = extensions[patch];
      const bend = rng.range(-0.32, 0.32);
      for (let i = 0; i < roots; i++) {
        const t = Math.sqrt(rng.next());
        const width = (colony.spread + 0.12) * (1 - 0.72 * t * t);
        const angle = rng.gauss(colony.bearing + bend * t * t, width);
        shoots.push({angle, gap: 0.165 + reach * tree.scale * t, size: 1.05 - 0.42 * t * t});
      }
    }
    plant(rng, start, shoots);
  }

  addOakVine(cell, tree, bearing, baseRadius, rng) {
    const world = this.world, centerY = world.heightAt(tree.x, tree.z);
    const baseX = tree.x + Math.cos(bearing) * (baseRadius + 0.04);
    const baseZ = tree.z + Math.sin(bearing) * (baseRadius + 0.04);
    const ground = world.sample(baseX, baseZ, this.s);
    if (ground.water !== undefined) return;
    const rootY = ground.h;
    const height = rng.range(1.45, 2.38), stepCount = Math.ceil(height / 0.20);
    const drift = rng.range(-0.39, 0.39), bend = rng.range(-0.18, 0.18);
    const angles = [], elevations = [];
    for (let i = 1; i <= stepCount; i++) {
      const t = i / stepCount;
      angles.push(bearing + drift * t + bend * Math.sin(t * Math.PI * 2.1));
      elevations.push(rootY - centerY + height * t);
    }
    const radii = this.sampleVeteranBase(tree, world, angles, {elevations});
    let x = baseX, y = rootY, z = baseZ;
    for (let i = 0; i < radii.length; i++) {
      if (radii[i] === null) break;
      const angle = angles[i], radius = radii[i] + 0.052;
      const nextX = tree.x + Math.cos(angle) * radius;
      const nextZ = tree.z + Math.sin(angle) * radius;
      const nextY = centerY + elevations[i];
      const direction = [nextX - x, nextY - y, nextZ - z];
      const length = Math.hypot(...direction);
      if (length > 0.56) break;
      cell.plants.push({type: PLANT.vine, x, y, z, rot: Math.PI / 2 - angle, direction, length,
        scale: rng.range(0.85, 1.25) * (1 - 0.38 * (i / stepCount) ** 3), hue: rng.next()});
      x = nextX; y = nextY; z = nextZ;
    }
  }

  addTree(cell, variant, x, z, scale, rng, s, species) {
    const y = this.world.heightAt(x, z);
    const conifer = species === 'spruce' || species === 'pine' || species === 'fir';
    const t = {variant, species, x, y: y - 0.05, z, rot: rng.range(0, Math.PI * 2), scale,
      tiltX: conifer ? rng.range(-0.015, 0.015) : rng.range(-0.04, 0.04), tiltZ: conifer ? rng.range(-0.015, 0.015) : rng.range(-0.04, 0.04),
      hue: rng.next(), moss: clamp((s.moist - 0.3) * 1.4 * (0.4 + 0.6 * s.mature), 0, 1), lag: rng.next(), phase: rng.next(), flip: rng.chance(0.5) ? 1 : 0};
    if (species === 'spruce' && isSpruceStudy(this.seed, x, z)) t.spruceStudy = true;
    cell.trees.push(t);
    const trunk = {oak: 0.5, beech: 0.4, birch: 0.18, maple: 0.33, spruce: 0.36, pine: 0.34, snag: 0.35, ancient: 1.35, hazel: 0.25, sapling: 0.06, fir: 0.15}[species] || 0.3;
    cell.colliders.push({x, z, r: trunk * scale + 0.15, tree: true});
    return t;
  }

  addRock(cell, x, z, size, vr, rng, s, lift = 0) {
    const y = this.world.heightAt(x, z);
    const variant = Math.floor(vr * 10) % 10;
    const flat = rng.range(0.55, 0.9);
    const rock = {variant, x, y: y - size * 0.25 + lift, z, rot: rng.range(0, Math.PI * 2), sx: size * rng.range(0.85, 1.2), sy: size * flat, sz: size * rng.range(0.85, 1.2),
      moss: clamp(s.moist * 0.82 + s.forest * 0.27, 0, 1), wet: s.water !== undefined ? 1 : 1 - smoothstep(0.05, 0.92, s.waterEdge),
      tilt: rng.range(-0.19, 0.19)};
    cell.rocks.push(rock);
    if (size > 0.45) cell.colliders.push({x, z, r: size * 0.85});
    return rock;
  }

  addCliffScree(cell, x0, z0) {
    const w = this.world, cx = x0 + CELL / 2, cz = z0 + CELL / 2;
    for (const cliff of w.cliffsNear(cx, cz, CELL + 18)) {
      const along = (cx - cliff.cx) * cliff.ux + (cz - cliff.cz) * cliff.uz;
      const first = Math.ceil(Math.max(-cliff.half + 28, along - CELL) / 2.8);
      const last = Math.floor(Math.min(cliff.half - 28, along + CELL) / 2.8);
      for (let i = first; i <= last; i++) {
        const apron = rngFor(this.seed, 'cliff-scree', cliff.cx, cliff.cz, i);
        const cluster = apron.next();
        if (cluster < 0.23) continue;
        const count = 2 + Math.floor(cluster * 5);
        for (let j = 0; j < count; j++) {
          const rng = rngFor(this.seed, 'cliff-fragment', cliff.cx, cliff.cz, i, j);
          const u = i * 2.8 + rng.range(-1.9, 1.9);
          const distance = rng.range(4.9, 8.2 + cluster * 10.1);
          const v = w.cliffCross(cliff, u) - distance;
          const x = cliff.cx + cliff.ux * u - cliff.uz * v;
          const z = cliff.cz + cliff.uz * u + cliff.ux * v;
          if (x < x0 || x >= x0 + CELL || z < z0 || z >= z0 + CELL) continue;
          const s = w.sample(x, z, this.s);
          if (s.waterDepth > 0.08 || this.blocked(cell, x, z, 0.18)) continue;
          if (s.cliffFace > 0.35 && w.normalAt(x, z, 0.85)[1] < 0.86) continue;
          const size = j === 0
            ? rng.range(0.55, 1.61 + (cliff.height > 21 ? 0.56 : 0)) * (1 - distance / 32)
            : rng.range(0.10, 0.43);
          this.addRock(cell, x, z, size, rng.range(0.31, 0.59), rng, s, -0.11 * size);
        }
      }
    }
  }

  addBrookStones(cell, x0, z0) {
    const w = this.world;
    const margin = 8;
    const {brooks} = w.waterIn(x0 - margin, z0 - margin, x0 + CELL + margin, z0 + CELL + margin);
    for (const b of brooks) for (let i = 0; i < b.x.length - 1; i++) {
      const x = b.x[i], z = b.z[i];
      if (x < x0 - margin || x > x0 + CELL + margin || z < z0 - margin || z > z0 + CELL + margin) continue;
      if (b.falls[i]) this.addCascadeLedges(cell, x0, z0, b, i);
      if (i === 0) continue;
      const rng = rngFor(this.seed, 'brook-stones', b.id, i);
      const shallow = 1 - smoothstep(0.22, 0.64, b.depth[i]);
      const deposit = rng.chance(0.29 + 0.54 * shallow);
      const dx = b.x[i + 1] - b.x[i - 1], dz = b.z[i + 1] - b.z[i - 1], length = Math.hypot(dx, dz);
      if (length < 0.001) continue;
      const tx = dx / length, tz = dz / length;
      const side = b.skew[i] + rng.range(-0.3, 0.3) >= 0 ? 1 : -1;
      const width = brookBankWidth(b, i, 0, side);
      for (const bank of [-1, 1]) {
        const cover = this.nPatch.get((x - tz * bank * 3) / 8 + 21, (z + tx * bank * 3) / 8 - 9);
        if (cover + rng.range(-0.36, 0.36) < -0.12) continue;
        const stoneBar = rng.chance(0.27 + 0.23 * shallow);
        const edge = brookBankWidth(b, i, 0, bank);
        const count = stoneBar ? rng.int(6, 12) : rng.int(6, 13);
        for (let j = 0; j < count; j++) {
          const detail = rngFor(this.seed, 'brook-bank-cover', b.id, i, bank, j);
          const along = detail.range(-2.1, 2.1);
          const reach = (edge + (stoneBar ? detail.range(-0.42, 0.95) : detail.range(-0.12, 2.65))) * bank;
          const px = x + tx * along - tz * reach, pz = z + tz * along + tx * reach;
          if (px < x0 || px >= x0 + CELL || pz < z0 || pz >= z0 + CELL) continue;
          const s = w.sample(px, pz, this.s);
          if (s.gorgeBank > 0.68 || s.waterDepth > 0.18 || this.blocked(cell, px, pz, 0.08)) continue;
          if (stoneBar) {
            const size = j === 0 ? detail.range(0.39, 0.91) : j < 3 ? detail.range(0.20, 0.45) : detail.range(0.08, 0.21);
            const rock = this.addRock(cell, px, pz, size, detail.next(), detail, s, size * 0.04);
            rock.sy *= detail.range(0.54, 0.92);
            rock.pebble = j > 1;
          } else if (this.season !== 'winter') {
            const hue = detail.next();
            const type = s.water !== undefined ? PLANT.reed : j % 4 === 0 && s.forest > 0.23 ? PLANT.fern
              : hue < 0.62 ? PLANT.sedge : hue < 0.88 ? PLANT.woodlandGrass : PLANT.sorrel;
            cell.plants.push({type, x: px, y: s.h - 0.019, z: pz, rot: detail.range(0, Math.PI * 2),
              hue, scale: type === PLANT.fern ? detail.range(0.78, 1.38) : detail.range(0.67, 1.41)});
          }
        }
      }
      if (!deposit) continue;
      const centre = width * rng.range(0.26, 0.89);
      const count = rng.int(7, 14);
      for (let j = 0; j < count; j++) {
        const along = rng.range(-1.05, 1.05);
        const across = side * (centre + rng.range(-0.5, 0.57));
        const px = x + tx * along - tz * across, pz = z + tz * along + tx * across;
        if (px < x0 || px >= x0 + CELL || pz < z0 || pz >= z0 + CELL) continue;
        const s = w.sample(px, pz, this.s);
        if (s.waterEdge > 0.75 || s.waterDepth > 0.48) continue;
        const stone = rngFor(this.seed, 'brook-pebble', b.id, i, j);
        const size = j < 2 ? stone.range(0.21, j === 0 ? 0.68 : 0.42) : stone.range(0.043, 0.18);
        const rock = this.addRock(cell, px, pz, size, stone.next(), stone, s, size * 0.05);
        rock.pebble = j >= 2;
        rock.sy *= stone.range(0.49, 0.81);
        rock.rot = Math.atan2(-tz, tx) + stone.range(-0.64, 0.64);
      }
    }
  }

  addCascadeLedges(cell, x0, z0, b, k) {
    const x = b.x[k], z = b.z[k], dx = b.x[k + 1] - x, dz = b.z[k + 1] - z;
    const length = Math.hypot(dx, dz);
    if (length < 0.001) return;
    const heading = Math.atan2(-dz, dx);
    const divider = b.cascadeRocks.get(k);
    if (divider && divider.x >= x0 && divider.x < x0 + CELL && divider.z >= z0 && divider.z < z0 + CELL) {
      const {x, z, t, size} = divider;
      const rng = rngFor(this.seed, 'cascade-divider', b.id, k);
      const s = this.world.sample(x, z, this.s);
      const top = brookSurface(b, k, t) + size * rng.range(0.33, 0.59);
      const height = Math.max(size * 0.41, top - s.h);
      const rock = this.addRock(cell, x, z, size, rng.next(), rng, s);
      rock.y = top - height * 0.64;
      rock.sy = height * 0.68;
      rock.rot = heading + rng.range(-0.55, 0.57);
      rock.wet = 1;
      rock.moss *= 0.48;
    }
    for (const side of [-1, 1]) {
      for (let j = 0; j < 3; j++) {
        const rng = rngFor(this.seed, 'cascade-ledge', b.id, k, side, j);
        const t = (j + rng.range(0.13, 0.90)) / 3;
        if (j !== 1 && rng.chance(0.28)) continue;
        const width = brookBankWidth(b, k, t, side);
        const skew = b.skew[k] + (b.skew[k + 1] - b.skew[k]) * t;
        const size = rng.range(0.39, 0.89) * (0.71 + 0.27 * Math.min(2.1, b.falls[k]));
        const across = side * (width + size * rng.range(-0.13, 0.86)) - skew * 0.13;
        const px = x + dx * t - dz / length * across, pz = z + dz * t + dx / length * across;
        if (px < x0 || px >= x0 + CELL || pz < z0 || pz >= z0 + CELL) continue;
        const s = this.world.sample(px, pz, this.s);
        if (s.waterDepth > 0.12) continue;
        // Bury a thick root in the slope. A thin slab centred at ground
        // height can hang entirely over the downhill side of a steep chute.
        const rock = this.addRock(cell, px, pz, size, rng.next(), rng, s, -size * 0.26);
        rock.rot = heading + rng.range(-0.42, 0.42);
        rock.sy = size * rng.range(0.42, 1.02);
        rock.moss *= rng.range(0.35, 0.81);
      }
    }
  }

  addPondBanks(cell, x0, z0) {
    const w = this.world;
    const {ponds} = w.waterIn(x0 - 6, z0 - 6, x0 + CELL + 6, z0 + CELL + 6);
    for (const p of ponds) {
      if (p.x + p.maxRadius + 3 < x0 || p.x - p.maxRadius - 3 > x0 + CELL ||
          p.z + p.maxRadius + 3 < z0 || p.z - p.maxRadius - 3 > z0 + CELL) continue;
      const sectors = Math.max(8, Math.ceil(p.radius * 1.16));
      for (let i = 0; i < sectors; i++) {
        const rng = rngFor(this.seed, 'pond-shore', p.id, i);
        const angle = (i + rng.range(0.0, 0.84)) / sectors * Math.PI * 2;
        const shelf = w.pondShelf(p, angle);
        const colony = this.nPatch.get((p.x + Math.cos(angle) * p.radius) / 7.5, (p.z + Math.sin(angle) * p.radius) / 7.5);
        const plants = this.season !== 'winter' && colony + rng.range(-0.26, 0.27) > -0.16 - 0.16 * smoothstep(0.42, 2.15, shelf);
        const count = plants ? rng.int(7, 15) : rng.int(2, 6);
        for (let j = 0; j < count; j++) {
          const detail = rngFor(this.seed, 'pond-shore-prop', p.id, i, j);
          const a = angle + detail.range(-1.95, 1.95) / Math.max(4, p.radius);
          const edge = w.pondRadius(p, a);
          const d = edge + detail.range(-Math.min(1.8, shelf * 0.61), plants ? 2.33 : 0.87);
          const x = p.x + Math.cos(a) * d, z = p.z + Math.sin(a) * d;
          if (x < x0 || x >= x0 + CELL || z < z0 || z >= z0 + CELL) continue;
          const s = w.sample(x, z, this.s);
          if (s.waterDepth > 0.24 || Math.abs(s.h - p.level) > 1.08 || this.blocked(cell, x, z, 0.08)) continue;
          if (plants) {
            const hue = detail.next();
            const type = d < edge + 0.20 ? PLANT.reed : j === 0 && s.forest > 0.30 ? PLANT.fern
              : hue < 0.73 ? PLANT.sedge : PLANT.woodlandGrass;
            cell.plants.push({type, x, y: s.h - 0.018, z, rot: hue * 6.28, scale: detail.range(0.56, 1.23), hue});
          } else {
            const size = j === 0 ? detail.range(0.25, p.lake ? 0.61 : 0.40) : detail.range(0.06, 0.21);
            this.addRock(cell, x, z, size, detail.next(), detail, s, size * 0.08);
          }
        }
      }
    }
  }

  addLog(cell, x, z, ang, length, radius, variant, rng, s, giant = false) {
    const fit = angle => {
      const cos = Math.cos(angle), sin = Math.sin(angle);
      const points = DEADWOOD_CONTACTS[variant % 2].map(([u, v, w]) => ({u: u * length, v: v * radius, w: w * radius}));
      const [a, b] = points;
      const locate = (p, pitch) => {
        const run = p.u * Math.cos(pitch) - p.v * Math.sin(pitch);
        const px = x + cos * run - sin * p.w, pz = z + sin * run + cos * p.w;
        const ground = this.world.heightAt(px, pz);
        return {x: px, z: pz, ground, offset: p.u * Math.sin(pitch) + p.v * Math.cos(pitch)};
      };
      let pitch = 0;
      for (let pass = 0; pass < 3; pass++) {
        const low = locate(a, pitch), high = locate(b, pitch);
        pitch += Math.atan2(high.ground - low.ground - (high.offset - low.offset), b.u - a.u);
      }
      const support = points.map(p => locate(p, pitch));
      const y = support.reduce((total, p) => total + p.ground - p.offset, 0) / support.length - radius * 0.045;
      return {angle, y, pitch, support};
    };
    let resting = fit(ang);
    if (giant) {
      const reverse = fit(ang + Math.PI);
      if (Math.abs(reverse.pitch) < Math.abs(resting.pitch)) resting = reverse;
    }
    const {angle, y, pitch, support} = resting;
    cell.logs.push({variant, x, y, z, rot: angle, pitch, length, radius, moss: clamp(s.moist * 0.8 + 0.3, 0, 1), giant});
    const segs = Math.ceil(length / 1.5);
    for (let k = 0; k <= segs; k++) {
      const t = k / segs - 0.5;
      const run = length * t * Math.cos(pitch), stem = y + length * t * Math.sin(pitch);
      cell.colliders.push({x: x + Math.cos(angle) * run, z: z + Math.sin(angle) * run, r: radius + 0.15,
        log: true, top: stem + radius * 1.16, bottom: stem - radius * 0.86});
    }
    if (!giant) return;
    for (const p of support) {
      for (let i = 0; i < 4; i++) {
        const angle = rng.range(0, Math.PI * 2), distance = rng.range(0.20, 0.71);
        const px = p.x + Math.cos(angle) * distance, pz = p.z + Math.sin(angle) * distance;
        const sample = this.world.sample(px, pz, this.s);
        if (sample.water !== undefined) continue;
        const size = rng.range(0.16, 0.39);
        this.addRock(cell, px, pz, size, rng.next(), rng, sample, size * 0.04);
        if (this.season !== 'winter' && i % 2 === 0) {
          const dx = px + Math.cos(angle) * 0.38, dz = pz + Math.sin(angle) * 0.38;
          this.world.sample(dx, dz, sample);
          if (sample.water === undefined) cell.plants.push({type: i === 0 ? PLANT.fern : PLANT.sedge,
            x: dx, z: dz, y: sample.h - 0.015, rot: angle, hue: rng.next(), scale: rng.range(0.62, 1.22)});
        }
      }
    }
  }

  addWall(cell, wall) {
    const w = this.world;
    const heading = (wall.r || 0.3) * Math.PI;
    const ux = Math.cos(heading), uz = Math.sin(heading);
    const x0 = cell.cx * CELL, z0 = cell.cz * CELL;
    const curve = t => Math.sin(t * 0.091 + wall.r * 9.7) * 1.15 + Math.sin(t * 0.22 - wall.r * 5.8) * 0.28;
    const seam = (t, course) => [0, 0.302, 0.532, 0.733, 0.914][course] + (course === 0 ? 0
      : 0.052 * Math.sin(t * 0.69 + course * 2.51) + 0.044 * Math.sin(t * 0.29 + wall.r * 12 - course * 1.30));
    for (let course = 0; course < 4; course++) {
      const rng = rngFor(this.seed, 'walls', wall.x, wall.z, course);
      for (let left = -40 + rng.range(-0.54, 0.54); left < 40;) {
        const length = rng.range(0.31, rng.chance(0.27) ? 1.63 : 1.02) * (1 - course * 0.052);
        const t = left + length * 0.5;
        left += length + rng.range(0.005, 0.045);
        const edge = curve(t) + rng.range(-0.085, 0.085);
        const x = wall.x + ux * t - uz * edge;
        const z = wall.z + uz * t + ux * edge;
        const washout = Math.sin(t * 0.16 + wall.r * 13) * 0.63 + Math.sin(t * 0.36) * 0.34;
        const ruin = washout + course * 0.21 > 1.02 || course === 3 && rng.chance(0.14);
        const lean = rng.range(-0.25, 0.25);
        const bottom = seam(t, course), top = Math.max(bottom + 0.072, seam(t, course + 1));
        const sx = length * rng.range(0.52, 0.59), sy = (top - bottom) * rng.range(0.49, 0.58);
        const sz = rng.range(0.30, 0.52) * (1 - course * 0.105);
        const variant = rng.int(0, 7), tilt = rng.range(-0.23, 0.23);
        const debris = course === 0 && rng.chance(0.34);
        if (ruin || x < x0 || x >= x0 + CELL || z < z0 || z >= z0 + CELL) continue;
        const sample = w.sample(x, z, this.s);
        if (sample.water !== undefined) continue;
        const grade = w.heightAt(x + ux * 1.11, z + uz * 1.11) - w.heightAt(x - ux * 1.11, z - uz * 1.11);
        cell.rocks.push({variant, wall: true, x, z, y: sample.h + (bottom + top) * 0.5 - 0.035,
          rot: -heading + lean, sx, sy, sz, moss: sample.moist * (0.58 + washout * 0.32), tilt: tilt + grade * 0.18});
        if (course === 0) cell.colliders.push({x, z, r: Math.max(0.38, sx * 0.92), wall: true});
        if (debris) {
          const litter = rngFor(this.seed, 'wall-toe', wall.x, wall.z, t * 331);
          const side = litter.sign() * litter.range(0.40, 0.96);
          const px = x - uz * side, pz = z + ux * side;
          const ground = w.sample(px, pz, this.s);
          if (ground.water !== undefined) continue;
          const size = litter.range(0.09, 0.23);
          const chip = this.addRock(cell, px, pz, size, litter.next(), litter, ground);
          chip.sy *= 0.55;
          if (this.season !== 'winter' && litter.chance(0.66)) cell.plants.push({type: litter.pick([PLANT.ivy, PLANT.sedge]),
            x: px, y: ground.h - 0.012, z: pz, rot: heading * litter.sign(), hue: litter.next(), scale: litter.range(0.58, 1.06)});
        }
      }
    }
    cell.features.push({id: 'stone-wall', x: wall.x, z: wall.z, y: w.heightAt(wall.x, wall.z) + 0.6});

  }
}
