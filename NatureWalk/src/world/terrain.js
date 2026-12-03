// Streaming quadtree terrain. Nodes share one 32x32 grid topology with
// skirts; finer nodes appear near the walker. Building is time-sliced and
// the visible set only changes once its replacements are ready (no holes).
import * as THREE from 'three';
import {patch, U} from '../render/shared.js';
import {smoothstep, clamp} from '../core/random.js';

const N = 32;                 // segments per node
const ROOT = 2048;
const MIN = 32;
const SPLIT_K = 1.75;
const CHANNEL_MIN = 8;
const CHANNEL_DETAIL_RADIUS = 30;

function sharedIndex() {
  const idx = [];
  const V = N + 1;
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const a = j * V + i, b = a + 1, c = a + V, d = c + 1;
    idx.push(a, c, b, b, c, d);
  }
  // Skirts: four edges duplicated below the surface.
  const base = V * V;
  const edges = [];
  for (let i = 0; i < V; i++) edges.push([i, base + i]);                         // z = 0 edge
  for (let i = 0; i < V; i++) edges.push([N * V + i, base + V + i]);             // z = N edge
  for (let j = 0; j < V; j++) edges.push([j * V, base + 2 * V + j]);             // x = 0 edge
  for (let j = 0; j < V; j++) edges.push([j * V + N, base + 3 * V + j]);         // x = N edge
  for (let e = 0; e < 4; e++) for (let k = 0; k < N; k++) {
    const [a, as] = edges[e * V + k], [b, bs] = edges[e * V + k + 1];
    idx.push(a, as, b, b, as, bs, a, b, as, b, bs, as);   // both windings
  }
  return new THREE.BufferAttribute(new Uint16Array(idx), 1);
}

export class Terrain {
  constructor(world, textures, scene) {
    this.world = world;
    this.scene = scene;
    this.index = sharedIndex();
    this.cache = new Map();         // key -> mesh
    this.visible = new Set();
    this.queue = [];
    this.material = this.createMaterial(textures);
    this.group = new THREE.Group();
    this.group.name = 'terrain';
    scene.add(this.group);
    this.lastX = 1e9; this.lastZ = 1e9;
    this.desired = null;
  }

  createMaterial(t) {
    const m = new THREE.MeshStandardMaterial({color: 0xffffff, roughness: 0.92, metalness: 0});
    const uniforms = {
      tGround: {value: t.ground}, tGroundN: {value: t.groundN}, tLitter: {value: t.litter},
      tStone: {value: t.stone}, tStoneN: {value: t.stoneN}, tMoss: {value: t.moss}, uCanopyFar: U.uCanopyFar,
      uGrassColor: U.uGrassColor, uGrassDry: U.uGrassDry,
    };
    patch(m, {
      name: 'terrain', uniforms,
      vertexHead: `attribute vec4 aSplat; attribute vec4 aExtra; attribute vec2 aGorge;
        varying vec4 vSplat; varying vec4 vExtra; varying vec2 vGorge; varying vec3 vWorld; varying vec3 vWNormal;`,
      vertex: [['#include <begin_vertex>', `#include <begin_vertex>
        vSplat = aSplat; vExtra = aExtra; vGorge = aGorge; vWorld = (modelMatrix * vec4(transformed, 1.0)).xyz; vWNormal = normal;`]],
      fragmentHead: `uniform sampler2D tGround; uniform sampler2D tGroundN; uniform sampler2D tLitter; uniform sampler2D tStone; uniform sampler2D tStoneN; uniform sampler2D tMoss;
        uniform vec3 uCanopyFar; uniform vec3 uGrassColor; uniform vec3 uGrassDry;
        varying vec4 vSplat; varying vec4 vExtra; varying vec2 vGorge; varying vec3 vWorld; varying vec3 vWNormal;
        vec3 nwDetailNormal; float nwRough;
        vec4 nwTex2(sampler2D t, vec2 uv){
          // Two rotated scales blended by a slow noise hide tiling.
          float n = nwNoise(uv * 0.11);
          vec2 uv2 = mat2(0.8, -0.6, 0.6, 0.8) * uv * 0.43 + 0.37;
          return mix(texture2D(t, uv), texture2D(t, uv2), smoothstep(0.3, 0.7, n));
        }`,
      fragment: [
        ['#include <map_fragment>', `
        {
          vec2 uvG = vWorld.xz / 2.3;
          vec2 uvL = vWorld.xz / 2.9;
          vec2 uvS = vec2(vWorld.x + vWorld.z * 0.4, vWorld.y) / 3.0;
          vec3 nW = normalize(vWNormal);
          if (abs(nW.y) > 0.75) uvS = vWorld.xz / 3.0;
          else if (abs(nW.x) > abs(nW.z)) uvS = vec2(vWorld.z, vWorld.y) / 3.0;
          else uvS = vec2(vWorld.x, vWorld.y) / 3.0;
          float dist = length(vWorld - cameraPosition);
          vec4 w = vSplat;
          float macro = nwNoise(vWorld.xz * 0.021) * 0.6 + nwNoise(vWorld.xz * 0.083) * 0.4;
          vec3 ground = nwTex2(tGround, uvG).rgb;
          float gl = dot(ground, vec3(0.299, 0.587, 0.114));
          vec3 grass = mix(uGrassColor, uGrassDry, clamp(vExtra.w * 0.9 + (macro - 0.5) * 0.55, 0.0, 1.0));
          grass *= 0.25 + 0.79 * gl;
          // Between the grass clumps, retain the photographed soil and fine
          // litter detail under a broken cover of short, dry stems.
          float gaps = nwNoise(vWorld.xz * 0.74 + 10.0) * 0.64 + nwNoise(vWorld.xz * 3.0 - 7.0) * 0.36;
          float soil = mix(0.25, 0.67, smoothstep(0.32, 0.76, gaps + vExtra.w * 0.14));
          grass = mix(grass, ground * vec3(0.78, 0.67, 0.55), soil);
          vec3 litter = nwTex2(tLitter, uvL * 0.75).rgb;
          float lmac = nwNoise(vWorld.xz * 0.05 + 11.0);
          litter *= mix(vec3(0.85, 0.82, 0.8), vec3(1.12, 1.0, 0.86), lmac);
          litter = mix(litter, litter * vec3(1.3, 1.0, 0.68), uAutumn * 0.65);
          vec3 stone = texture2D(tStone, uvS).rgb * (0.82 + 0.3 * macro);
          float gorgeDamp = 0.0;
          if (vGorge.x > 0.01) {
            // Mineral seams persist along the wall, while runoff cuts across them.
            float broken = nwNoise(vWorld.xz * 0.54);
            float strata = (vWorld.y + dot(vWorld.xz, vec2(0.053, -0.034)) + 0.30 * broken) / 0.84;
            float seam = 1.0 - smoothstep(0.014, 0.135 + 0.03 * broken, abs(fract(strata) - 0.5));
            float mineral = nwNoise(vec2(strata * 0.55, (vWorld.x + vWorld.z) * 0.11));
            vec3 beds = mix(vec3(0.68, 0.70, 0.69), vec3(1.19, 1.12, 1.015), mineral);
            stone *= mix(vec3(1.0), beds * (1.0 - 0.36 * seam), vGorge.x);
            float runoff = nwNoise(vWorld.xz * 0.82 + vec2(0.0, vWorld.y * 0.062));
            gorgeDamp = vGorge.y * (0.39 + 0.47 * smoothstep(0.28, 0.71, runoff));
          }
          vec3 mud = ground * vec3(0.55, 0.5, 0.42);
          // Fine mineral detail in the wet sediment between modeled stones.
          if (w.w > 0.2 && dist < 24.0) {
            vec3 grit = nwTex2(tStone, vWorld.xz / 0.77).rgb * vec3(0.68, 0.62, 0.53);
            float bed = smoothstep(0.22, 0.56, w.w) * (1.0 - smoothstep(13.0, 24.0, dist));
            mud = mix(mud, grit, bed * (0.48 + 0.32 * gaps));
          }
          // Moss creeps over damp litter and the tops of stones.
          vec3 moss = nwTex2(tMoss, vWorld.xz / 1.7).rgb * vec3(0.85, 1.0, 0.7);
          float mossAmt = clamp(vExtra.x * (0.5 + 0.8 * nwNoise(vWorld.xz * 0.35)) , 0.0, 1.0);
          vec3 col = grass * w.x + mix(litter, moss, mossAmt * 0.6) * w.y + mix(stone, moss, mossAmt * smoothstep(0.55, 0.9, nW.y) * 0.8) * w.z + mud * w.w;
          col *= 0.9 + 0.2 * macro;
          // Shade beneath distant canopy where shadows no longer reach.
          col *= 1.0 - 0.35 * vExtra.y * smoothstep(55.0, 95.0, dist);
          // Beyond the trees' range, forested ground reads as canopy.
          float far = smoothstep(620.0, 860.0, dist) * vExtra.z;
          vec3 canopy = uCanopyFar * (0.65 + 0.7 * nwNoise(vWorld.xz * 0.06) * nwNoise(vWorld.xz * 0.021 + 3.0));
          col = mix(col, canopy, far);
          // Snow lies on gentle slopes; wet ground darkens.
          float snow = uSnow * smoothstep(0.55, 0.85, nW.y) * (1.0 - w.w * 0.7) * (0.85 + 0.3 * nwNoise(vWorld.xz * 0.5));
          col = mix(col, vec3(0.93, 0.95, 1.0), clamp(snow, 0.0, 1.0));
          float wet = clamp(uWet + w.w * 0.7 + gorgeDamp, 0.0, 1.0);
          col *= 1.0 - 0.32 * wet * (1.0 - snow);
          diffuseColor.rgb *= col;
          nwRough = mix(0.95, 0.45, wet * (1.0 - snow));
          vec3 ng = nwTex2(tGroundN, uvG).xyz * 2.0 - 1.0;
          vec3 ns = texture2D(tStoneN, uvS).xyz * 2.0 - 1.0;
          nwDetailNormal = normalize(mix(ng * vec3(1.0, 1.0, 1.6), ns, w.z));
          nwDetailNormal = normalize(mix(vec3(0.0, 0.0, 1.0), nwDetailNormal, (1.0 - snow * 0.8) * (1.0 - smoothstep(25.0, 70.0, dist))));
        }`],
        ['#include <roughnessmap_fragment>', `float roughnessFactor = nwRough;`],
        ['#include <normal_fragment_maps>', `
        {
          vec3 Nw = normalize(vWNormal);
          vec3 tw = abs(Nw.y) <= 0.75 && abs(Nw.x) > abs(Nw.z) ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0);
          vec3 Tw = normalize(tw - Nw * dot(Nw, tw));
          vec3 Bw = cross(Nw, Tw);
          vec3 nw = normalize(Tw * nwDetailNormal.x + Bw * nwDetailNormal.y + Nw * nwDetailNormal.z);
          normal = normalize((viewMatrix * vec4(nw, 0.0)).xyz);
        }`],
      ],
    });
    return m;
  }

  channelDetail(cx, cz) {
    // The normal one-metre terrain grid can bridge a narrow stream. Refine
    // just the tiles touching its channel to a quarter-metre grid nearby.
    const r = CHANNEL_DETAIL_RADIUS;
    const {brooks, ponds} = this.world.waterIn(cx - r, cz - r, cx + r, cz + r);
    const split = new Set();
    const mark = (x0, x1, z0, z1) => {
      if (x0 > cx + r || x1 < cx - r || z0 > cz + r || z1 < cz - r) return;
      for (let size = MIN; size > CHANNEL_MIN; size /= 2) {
        for (let z = Math.floor(z0 / size) * size; z <= z1; z += size) {
          for (let x = Math.floor(x0 / size) * size; x <= x1; x += size) split.add(x + ',' + z + ',' + size);
        }
      }
    };
    for (const b of brooks) for (let i = 1; i < b.x.length; i++) {
      const wall = b.bank[i - 1] > 1 || b.bank[i] > 1;
      const drop = b.falls[i - 1] || b.falls[i - 2];
      const reach = 1.32 * Math.max(b.width[i - 1], b.width[i]) + (wall ? 6 : drop ? 3.4 : 0.85);
      mark(Math.min(b.x[i - 1], b.x[i]) - reach, Math.max(b.x[i - 1], b.x[i]) + reach,
        Math.min(b.z[i - 1], b.z[i]) - reach, Math.max(b.z[i - 1], b.z[i]) + reach);
    }
    for (const pond of ponds) {
      if (Math.hypot(pond.x - cx, pond.z - cz) > pond.maxRadius + r * 1.42 + 6) continue;
      for (let i = 0; i < 64; i++) {
        const a = i * Math.PI / 32, edge = this.world.pondRadius(pond, a);
        const x = pond.x + Math.cos(a) * edge, z = pond.z + Math.sin(a) * edge;
        const reach = Math.max(1.10, this.world.pondShelf(pond, a) * 0.64, pond.radius * 0.063);
        mark(x - reach, x + reach, z - reach, z + reach);
      }
    }
    return split;
  }

  // Desired leaf nodes for a camera position.
  computeDesired(cx, cz) {
    const out = [];
    const channels = this.channelDetail(cx, cz);
    const rx = Math.floor(cx / ROOT), rz = Math.floor(cz / ROOT);
    const visit = (x0, z0, size) => {
      const dx = Math.max(x0 - cx, 0, cx - (x0 + size)), dz = Math.max(z0 - cz, 0, cz - (z0 + size));
      const d = Math.hypot(dx, dz);
      const key = x0 + ',' + z0 + ',' + size;
      if ((size > MIN && d < size * SPLIT_K) || channels.has(key)) {
        const h = size / 2;
        visit(x0, z0, h); visit(x0 + h, z0, h); visit(x0, z0 + h, h); visit(x0 + h, z0 + h, h);
      } else out.push({x0, z0, size, d, key});
    };
    for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) visit((rx + a) * ROOT, (rz + b) * ROOT, ROOT);
    return out;
  }

  buildNode(n) {
    const world = this.world, V = N + 1, size = n.size, step = size / N;
    const far = step > 4;
    const P = V + 2;                     // one-vertex border for normals
    const heights = new Float32Array(P * P);
    const s = {};
    const pos = new Float32Array((V * V + 4 * V) * 3);
    const nor = new Float32Array((V * V + 4 * V) * 3);
    const splat = new Float32Array((V * V + 4 * V) * 4);
    const extra = new Float32Array((V * V + 4 * V) * 4);
    const gorge = new Float32Array((V * V + 4 * V) * 2);
    const info = [];
    for (let j = 0; j < P; j++) for (let i = 0; i < P; i++) {
      const x = n.x0 + (i - 1) * step, z = n.z0 + (j - 1) * step;
      if (i >= 1 && i <= V && j >= 1 && j <= V) {
        if (far) world.sampleFar(x, z, s); else world.sample(x, z, s);
        heights[j * P + i] = s.h;
        info[(j - 1) * V + (i - 1)] = {rock: s.rock, moist: s.moist, forest: s.forest, edge: s.waterEdge, inWater: s.water !== undefined, mature: s.mature, glade: s.glade, conifer: s.conifer, gorgeBank: s.gorgeBank};
      } else heights[j * P + i] = far ? world.baseHeight(x, z) : world.heightAt(x, z);
    }
    let minY = 1e9, maxY = -1e9;
    for (let j = 0; j < V; j++) for (let i = 0; i < V; i++) {
      const v = j * V + i, hp = (j + 1) * P + (i + 1);
      const y = heights[hp];
      pos[v * 3] = n.x0 + i * step; pos[v * 3 + 1] = y; pos[v * 3 + 2] = n.z0 + j * step;
      minY = Math.min(minY, y); maxY = Math.max(maxY, y);
      const nx = heights[hp - 1] - heights[hp + 1], nz = heights[hp - P] - heights[hp + P], ny = 2 * step;
      const l = Math.hypot(nx, ny, nz);
      nor[v * 3] = nx / l; nor[v * 3 + 1] = ny / l; nor[v * 3 + 2] = nz / l;
      const c = info[v];
      const slope = 1 - ny / l;
      const outcrop = c.rock * smoothstep(0.45, 0.75, 0.5 + 0.5 * world.nMisc.get(pos[v * 3] / 23, pos[v * 3 + 2] / 23));
      let rock = clamp(smoothstep(0.17, 0.36, slope) + outcrop * 0.7 * smoothstep(0.04, 0.14, slope) + outcrop * 0.25, 0, 1);
      const exposed = c.gorgeBank * smoothstep(0.10, 0.32, slope);
      gorge[v * 2] = exposed;
      gorge[v * 2 + 1] = exposed * smoothstep(5.0, 0.4, c.edge);
      rock = Math.max(rock, exposed * 0.93);
      const wet = c.inWater ? 0.85 : smoothstep(2.2, 0.0, c.edge) * 0.8;
      if (c.inWater) rock = Math.max(rock, 0.55);
      const forest = c.forest;
      const gap = smoothstep(0.35, 0.75, 0.5 + 0.5 * world.nMisc.get(pos[v * 3] / 7.3 + 31, pos[v * 3 + 2] / 7.3 - 17));
      const grassy = clamp(1 - forest * (0.95 - 0.55 * gap * (1 - c.conifer)), 0, 1);
      let grass = grassy * (1 - rock) * (1 - wet);
      let litter = (1 - grassy) * (1 - rock) * (1 - wet);
      const sum = grass + litter + rock + wet + 1e-5;
      splat[v * 4] = grass / sum; splat[v * 4 + 1] = litter / sum; splat[v * 4 + 2] = rock / sum; splat[v * 4 + 3] = wet / sum;
      const moss = clamp(c.moist * (0.4 + 0.6 * c.mature) * (forest * 0.8 + 0.2) + smoothstep(8, 0, c.edge) * 0.5, 0, 1);
      extra[v * 4] = moss; extra[v * 4 + 1] = forest * (1 - c.glade); extra[v * 4 + 2] = forest; extra[v * 4 + 3] = clamp(1 - c.moist * 1.2, 0, 1);
    }
    // Skirts.
    const drop = Math.max(0.6, step * 1.5);
    const edgeIdx = [];
    for (let i = 0; i < V; i++) edgeIdx.push(i);
    for (let i = 0; i < V; i++) edgeIdx.push(N * V + i);
    for (let j = 0; j < V; j++) edgeIdx.push(j * V);
    for (let j = 0; j < V; j++) edgeIdx.push(j * V + N);
    edgeIdx.forEach((src, k) => {
      const v = V * V + k;
      pos[v * 3] = pos[src * 3]; pos[v * 3 + 1] = pos[src * 3 + 1] - drop; pos[v * 3 + 2] = pos[src * 3 + 2];
      for (let q = 0; q < 3; q++) nor[v * 3 + q] = nor[src * 3 + q];
      for (let q = 0; q < 4; q++) { splat[v * 4 + q] = splat[src * 4 + q]; extra[v * 4 + q] = extra[src * 4 + q]; }
      gorge[v * 2] = gorge[src * 2]; gorge[v * 2 + 1] = gorge[src * 2 + 1];
    });
    const g = new THREE.BufferGeometry();
    g.setIndex(this.index);
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
    g.setAttribute('aSplat', new THREE.BufferAttribute(splat, 4));
    g.setAttribute('aExtra', new THREE.BufferAttribute(extra, 4));
    g.setAttribute('aGorge', new THREE.BufferAttribute(gorge, 2));
    g.boundingBox = new THREE.Box3(new THREE.Vector3(n.x0, minY - drop, n.z0), new THREE.Vector3(n.x0 + size, maxY, n.z0 + size));
    g.boundingSphere = g.boundingBox.getBoundingSphere(new THREE.Sphere());
    const mesh = new THREE.Mesh(g, this.material);
    mesh.matrixAutoUpdate = false;
    mesh.receiveShadow = true;
    mesh.castShadow = size <= 256;
    mesh.userData.size = size;
    mesh.userData.lastUsed = performance.now();
    return mesh;
  }

  // Returns true when the visible set matches the desired set.
  update(cx, cz, budgetMs = 5, force = false) {
    const moved = Math.hypot(cx - this.lastX, cz - this.lastZ);
    if (force || moved > 6 || !this.desired) {
      this.lastX = cx; this.lastZ = cz;
      this.desired = this.computeDesired(cx, cz).sort((a, b) => a.d - b.d);
      this.pending = this.desired.filter(n => !this.cache.has(n.key));
    }
    const t0 = performance.now();
    while (this.pending.length && performance.now() - t0 < budgetMs) {
      const n = this.pending.shift();
      if (!this.cache.has(n.key)) this.cache.set(n.key, this.buildNode(n));
    }
    if (this.pending.length) return false;
    this.applyDesired();
    return true;
  }

  applyDesired() {
    const want = new Set(this.desired.map(n => n.key));
    let changed = false;
    for (const key of this.visible) if (!want.has(key)) { this.group.remove(this.cache.get(key)); changed = true; }
    for (const key of want) if (!this.visible.has(key)) { const m = this.cache.get(key); m.userData.lastUsed = performance.now(); this.group.add(m); changed = true; }
    this.visible = want;
    if (changed) this.evict();
  }

  evict() {
    if (this.cache.size < 260) return;
    const spare = [...this.cache.entries()].filter(([k]) => !this.visible.has(k)).sort((a, b) => a[1].userData.lastUsed - b[1].userData.lastUsed);
    for (let i = 0; i < spare.length - 80; i++) { spare[i][1].geometry.dispose(); this.cache.delete(spare[i][0]); }
  }

  dispose() {
    for (const m of this.cache.values()) m.geometry.dispose();
    this.cache.clear(); this.scene.remove(this.group); this.material.dispose();
  }
}
