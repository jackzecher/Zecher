// Streams the land in and out around you.
//
// A quadtree of chunks: close by, 32 m chunks with 1 m cells; every step out
// doubles the chunk size. A chunk of level L is used within range(L), and
// its shape blends into level L+1 over the last quarter of that range, so
// the switch is never seen. For the seams to close, range(L+1)'s blend must
// start beyond range(L) plus a level-L chunk's diagonal:
// MORPH_START * 6 >= 3 + sqrt(2), which 0.76 satisfies.
//
// As in CDLOD (Strugar 2009), a chunk is split only where its children fall
// within their own range; elsewhere the chunk draws that quarter itself.
// Chunks are built by background workers. Until the finer chunks are ready,
// the coarser one keeps standing in for them.
//
// Distance here is measured across the ground and then combined with your
// height above it, hypot(d, lift), the same in the shaders. That measure
// never grows faster than d, so every margin above still holds, and from
// high up the fine detail you could not see is simply never built.
import * as THREE from 'three';
import workerSource from 'ws:worker';
import {chunkIndex} from './mesher.js';
import {QUADS, TOP, VIEW, chunkSize, range, LAKE_LEVEL} from './world.js';
import {TILE} from './hydrology.js';

const N = QUADS + 1;
const key = (l, x, z) => l + ':' + x + ':' + z;

export class Chunks {
  constructor(scene, materials) {
    this.scene = scene; this.materials = materials;
    this.built = new Map();          // key -> record
    this.pending = new Map();        // key -> {level, ix, iz}
    this.queue = [];
    const shared = chunkIndex();
    this.index = new THREE.BufferAttribute(shared.index, 1);
    this.quarter = shared.quarter;
    this.frame = 0;
    this.lift = 0;
    this.stats = {built: 0, ms: 0};
    const url = URL.createObjectURL(new Blob([workerSource], {type: 'text/javascript'}));
    const count = Math.max(2, Math.min(4, (navigator.hardwareConcurrency || 4) - 1));
    this.workers = [];
    for (let i = 0; i < count; i++) {
      const w = new Worker(url);
      const rec = {w, busy: null, tiles: new Set()};
      w.onmessage = e => this.receive(rec, e.data);
      w.onerror = e => { this.error = e.message || 'worker error'; };
      this.workers.push(rec);
    }
    this.nextId = 1;
    this.jobs = new Map();
  }

  // Choose the chunks to draw around (x, z), request what's missing and
  // show the best set that is ready.
  update(x, z, lift = 0, view = VIEW) {
    this.frame++;
    this.lift = lift;
    const top = chunkSize(TOP);
    const r = Math.ceil(view / top) + 1;
    const cx = Math.floor(x / top), cz = Math.floor(z / top);
    const roots = [];
    for (let j = cz - r; j <= cz + r; j++) for (let i = cx - r; i <= cx + r; i++) {
      if (distToBox(x, z, i * top, j * top, top) < view) roots.push(this.select(TOP, i, j, x, z));
    }
    // Requests: nearest first, and a chunk only once its parent is ready, so
    // the land fills in from coarse to fine.
    this.queue.length = 0;
    for (const n of roots) this.collect(n, null, x, z);
    this.queue.sort((a, b) => a.score - b.score);
    this.dispatch();

    for (const rec of this.built.values()) rec.mask = 0;
    let missing = 0;
    this.missingNear = 0;
    this.cx = x; this.cz = z;
    for (const n of roots) missing += this.show(n);
    for (const rec of this.built.values()) {
      if (rec.mask !== rec.shown) this.applyMask(rec);
      if (rec.mask) rec.used = this.frame;
    }
    this.missing = missing;
    if (this.frame % 120 === 0) this.evict();
  }

  dist(x, z, x0, z0, size) { return Math.hypot(distToBox(x, z, x0, z0, size), this.lift); }

  // kids[q] is a finer node for quarter q, or null where this chunk draws
  // the quarter itself.
  select(level, ix, iz, x, z) {
    const size = chunkSize(level), node = {level, ix, iz, key: key(level, ix, iz), kids: null};
    if (level > 0 && this.dist(x, z, ix * size, iz * size, size) < range(level - 1)) {
      const half = size / 2;
      node.kids = [];
      for (let q = 0; q < 4; q++) {
        const cx = ix * 2 + (q & 1), cz = iz * 2 + (q >> 1);
        node.kids.push(this.dist(x, z, cx * half, cz * half, half) < range(level - 1) ? this.select(level - 1, cx, cz, x, z) : null);
      }
    }
    return node;
  }

  collect(node, parentReady, x, z) {
    const ready = this.built.has(node.key);
    if (!ready && !this.pending.has(node.key) && parentReady !== false) {
      const size = chunkSize(node.level);
      const d = this.dist(x, z, node.ix * size, node.iz * size, size);
      this.queue.push({level: node.level, ix: node.ix, iz: node.iz, key: node.key, score: d / size * 0.5 + d * 0.0015 - (node.level >= TOP - 1 ? 2 : 0)});
    }
    if (node.kids) for (const k of node.kids) if (k) this.collect(k, ready, x, z);
  }

  // Can this node's area be drawn from what is built?
  drawable(node) {
    if (node.ok !== undefined) return node.ok;
    let ok = this.built.has(node.key);
    if (!ok && node.kids && node.kids.every(k => k)) ok = node.kids.every(k => this.drawable(k));
    return (node.ok = ok);
  }

  // Marks quarters to draw; returns how many wanted chunks are not ready.
  show(node) {
    const rec = this.built.get(node.key);
    if (!node.kids) {
      if (rec) { rec.mask = 15; return 0; }
      const size = chunkSize(node.level);
      if (this.dist(this.cx, this.cz, node.ix * size, node.iz * size, size) < 1200) this.missingNear++;
      return 1;
    }
    const kidsReady = node.kids.every(k => !k || this.drawable(k));
    if (kidsReady && (rec || node.kids.every(k => k))) {
      let m = 0;
      node.kids.forEach((k, q) => { if (k) m += this.show(k); else rec.mask |= 1 << q; });
      return m;
    }
    if (rec) { rec.mask = 15; return 1; }
    let m = 1;
    for (const k of node.kids) if (k) m += this.show(k);
    return m;
  }

  applyMask(rec) {
    rec.shown = rec.mask;
    setGroups(rec.mesh.geometry, rec.mask, [this.quarter, this.quarter, this.quarter, this.quarter]);
    if (rec.water) setGroups(rec.water.geometry, rec.mask, rec.c.water.parts);
    rec.mesh.visible = rec.mask !== 0;
    if (rec.water) rec.water.visible = rec.mask !== 0;
  }

  dispatch() {
    for (const rec of this.workers) {
      if (rec.busy || !this.queue.length) continue;
      // Prefer jobs whose water tile this worker already has.
      let best = 0, bestScore = Infinity;
      for (let q = 0; q < Math.min(this.queue.length, 24); q++) {
        const job = this.queue[q];
        let s = job.score;
        if (job.level <= LAKE_LEVEL) {
          const t = tileKey(job);
          if (rec.tiles.has(t)) s -= 2.0;
          else if (this.workers.some(o => o !== rec && o.busy && o.busy.tile === t)) s += 3.0;
        }
        if (s < bestScore) { bestScore = s; best = q; }
      }
      const job = this.queue.splice(best, 1)[0];
      if (this.pending.has(job.key)) continue;
      const id = this.nextId++;
      job.tile = job.level <= LAKE_LEVEL ? tileKey(job) : null;
      rec.busy = job;
      this.pending.set(job.key, job);
      this.jobs.set(id, job);
      rec.w.postMessage({id, level: job.level, ix: job.ix, iz: job.iz});
    }
  }

  receive(rec, msg) {
    const job = this.jobs.get(msg.id);
    this.jobs.delete(msg.id);
    rec.busy = null;
    if (job) {
      this.pending.delete(job.key);
      if (job.tile) { rec.tiles.add(job.tile); if (rec.tiles.size > 10) rec.tiles.delete(rec.tiles.values().next().value); }
    }
    if (msg.error) { this.error = msg.error; return; }
    this.add(msg.chunk);
    this.stats.built++; this.stats.ms += msg.chunk.ms;
    this.dispatch();
  }

  add(c) {
    const k = key(c.level, c.ix, c.iz);
    if (this.built.has(k)) return;
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(c.ground.pos, 3));
    g.setAttribute('aMorph', new THREE.BufferAttribute(c.ground.morph, 1));
    g.setAttribute('aNrm', new THREE.BufferAttribute(c.ground.nrm, 4, true));
    g.setAttribute('aWater', new THREE.BufferAttribute(c.ground.water, 1));
    g.setAttribute('aWaterC', new THREE.BufferAttribute(c.ground.waterC, 1));
    g.setAttribute('aShade', new THREE.BufferAttribute(c.ground.shade, 4, true));
    g.setAttribute('aCoast', new THREE.BufferAttribute(c.ground.coast, 1, true));
    g.setIndex(this.index);
    const lo = c.minY - 4 * c.size / QUADS - 2, hi = c.maxY + 1;
    g.boundingBox = new THREE.Box3(new THREE.Vector3(c.x0, lo, c.z0), new THREE.Vector3(c.x0 + c.size, hi, c.z0 + c.size));
    g.boundingSphere = g.boundingBox.getBoundingSphere(new THREE.Sphere());
    const mesh = new THREE.Mesh(g, [this.materials.terrain[c.level]]);
    mesh.matrixAutoUpdate = false;
    mesh.visible = false;
    this.scene.add(mesh);
    let water = null;
    if (c.water) {
      const wg = new THREE.BufferGeometry();
      wg.setAttribute('position', new THREE.BufferAttribute(c.water.pos, 3));
      wg.setAttribute('aTerrain', new THREE.BufferAttribute(c.water.terrain, 3));
      wg.setAttribute('aFlow', new THREE.BufferAttribute(c.water.flow, 4, true));
      wg.setIndex(new THREE.BufferAttribute(c.water.index, 1));
      let wlo = Infinity, whi = -Infinity;
      for (let i = 1; i < c.water.pos.length; i += 3) { const y = c.water.pos[i]; if (y > -1e3) { wlo = Math.min(wlo, y); whi = Math.max(whi, y); } }
      // (Some headroom for far stream ribbons, which widen with distance.)
      wg.boundingBox = new THREE.Box3(new THREE.Vector3(c.x0, wlo - 1, c.z0), new THREE.Vector3(c.x0 + c.size, whi + 1 + c.size / QUADS * 0.15, c.z0 + c.size));
      wg.boundingSphere = wg.boundingBox.getBoundingSphere(new THREE.Sphere());
      water = new THREE.Mesh(wg, [this.materials.water[c.level]]);
      water.matrixAutoUpdate = false;
      water.visible = false;
      water.renderOrder = 1;
      this.scene.add(water);
    }
    this.built.set(k, {c, mesh, water, mask: 0, shown: -1, used: this.frame});
  }

  evict() {
    if (this.built.size < 600) return;
    const old = [...this.built.entries()].filter(([, r]) => !r.mask).sort((a, b) => a[1].used - b[1].used);
    for (const [k, r] of old.slice(0, this.built.size - 450)) {
      this.scene.remove(r.mesh); r.mesh.geometry.dispose();
      if (r.water) { this.scene.remove(r.water); r.water.geometry.dispose(); }
      this.built.delete(k);
    }
  }

  // Ground and water heights under (x, z) from the finest chunk at hand
  // (any level that knows about lakes).
  sample(x, z) {
    for (let level = 0; level <= LAKE_LEVEL; level++) {
      const size = chunkSize(level), ix = Math.floor(x / size), iz = Math.floor(z / size);
      const rec = this.built.get(key(level, ix, iz));
      if (!rec) continue;
      const s = size / QUADS, fx = (x - ix * size) / s, fz = (z - iz * size) / s;
      const i = Math.min(QUADS - 1, Math.floor(fx)), j = Math.min(QUADS - 1, Math.floor(fz));
      const u = fx - i, v = fz - j;
      const p = rec.c.ground.pos, w = rec.c.ground.water;
      const a = j * N + i, b = a + 1, c = a + N, d = c + 1;
      const lerp = (A, B, C, D) => v >= u ? A + (D - C) * u + (C - A) * v : A + (B - A) * u + (D - B) * v;
      const h = lerp(p[a * 3 + 1], p[b * 3 + 1], p[c * 3 + 1], p[d * 3 + 1]);
      const wl = lerp(w[a], w[b], w[c], w[d]);
      return {h, water: wl, level};
    }
    return null;
  }
}

// Draw only the chosen quarters (one draw call when all four are wanted).
function setGroups(geometry, mask, counts) {
  geometry.clearGroups();
  let start = 0, runStart = -1;
  for (let q = 0; q <= 4; q++) {
    const on = q < 4 && (mask >> q) & 1;
    if (on && runStart < 0) runStart = start;
    if (!on && runStart >= 0) { geometry.addGroup(runStart, start - runStart, 0); runStart = -1; }
    if (q < 4) start += counts[q];
  }
}

function tileKey(job) {
  const size = chunkSize(job.level);
  return Math.floor(job.ix * size / TILE) + ',' + Math.floor(job.iz * size / TILE);
}

function distToBox(x, z, x0, z0, size) {
  const dx = Math.max(x0 - x, 0, x - x0 - size), dz = Math.max(z0 - z, 0, z - z0 - size);
  return Math.hypot(dx, dz);
}
