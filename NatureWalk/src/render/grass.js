// GPU grass: thousands of curved blades rooted on a toroidal ground-data
// texture (height, density, length, dryness) that follows the walker.
// Blades thin out continuously with distance and part around the walker.
import * as THREE from 'three';
import {patch, U} from './shared.js';
import {clamp, smoothstep} from '../core/random.js';

const N = 160;            // texels per side of the ground-data window
const TEXEL = 0.7;        // metres per texel
const TILE = 4;           // metres per grass patch
const BLADES = 2048;      // blades per patch at full density (only the nearest metres reach it)
const RADIUS = 42;        // grass draw radius
const SEG = 3;            // segments per blade

// Fraction of blades kept at distance d: all of them within about 4 m,
// thinning with distance (must match the vertex shader).
function keepAt(d) {
  const k = Math.min(1, 0.5 * Math.pow(7 / Math.max(d, 0.1), 1.35));
  return k * (1 - smoothstep(RADIUS - 9, RADIUS, d));
}
const RING_FRACTIONS = [[0.6, 0.3, 0.12, 0.06], [0.8, 0.4, 0.18, 0.09], [1, 0.5, 0.22, 0.11]];

function patchGeometry() {
  // One 4 m patch; blades are sorted by rank so a draw range thins evenly.
  const vertsPer = SEG * 2 + 1;
  const pos = new Float32Array(BLADES * vertsPer * 3);
  const blade = new Float32Array(BLADES * vertsPer * 4);
  const idx = [];
  // Stratified jitter: a sqrt(B) grid shuffled by rank.
  const side = Math.ceil(Math.sqrt(BLADES));
  const cells = [];
  for (let j = 0; j < side; j++) for (let i = 0; i < side; i++) cells.push([i, j]);
  let seed = 9871;
  const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  for (let i = cells.length - 1; i > 0; i--) { const k = Math.floor(rnd() * (i + 1)); [cells[i], cells[k]] = [cells[k], cells[i]]; }
  for (let b = 0; b < BLADES; b++) {
    const [ci, cj] = cells[b];
    const lx = (ci + rnd()) / side * TILE, lz = (cj + rnd()) / side * TILE;
    const rank = (b + 0.5) / BLADES;
    for (let v = 0; v < vertsPer; v++) {
      const o = b * vertsPer + v;
      const seg = Math.floor(v / 2), tip = v === vertsPer - 1;
      pos[o * 3] = tip ? 0 : (v % 2 ? 1 : -1);
      pos[o * 3 + 1] = tip ? 1 : seg / SEG;
      pos[o * 3 + 2] = 0;
      blade[o * 4] = lx; blade[o * 4 + 1] = lz; blade[o * 4 + 2] = rnd(); blade[o * 4 + 3] = rank;
    }
    const base = b * vertsPer;
    for (let s = 0; s < SEG; s++) {
      const a = base + s * 2;
      if (s < SEG - 1) idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2);
      else idx.push(a, a + 1, a + 2);
    }
  }
  return {position: new THREE.BufferAttribute(pos, 3), aBlade: new THREE.BufferAttribute(blade, 4),
    index: new THREE.BufferAttribute(new Uint16Array(idx), 1), indicesPerBlade: (SEG - 1) * 6 + 3};
}

export class Grass {
  constructor(world, scene) {
    this.world = world;
    this.scene = scene;
    this.data = new Float32Array(N * N * 4);
    this.texture = new THREE.DataTexture(this.data, N, N, THREE.RGBAFormat, THREE.FloatType);
    this.texture.magFilter = this.texture.minFilter = THREE.NearestFilter;
    this.texture.generateMipmaps = false;
    this.texture.needsUpdate = true;
    this.window = null;            // {i0, j0}: integer texel coordinate of the window's min corner
    this.valid = new THREE.Vector4(1e9, 1e9, -1e9, -1e9);
    this.pending = null;
    this.s = {};
    this.uniforms = {
      uGrassData: {value: this.texture},
      uGrassValid: {value: this.valid},
      uGrassParams: {value: new THREE.Vector4(TEXEL, N, RADIUS, TILE)},
    };
    this.material = this.createMaterial();
    const g = patchGeometry();
    this.indicesPerBlade = g.indicesPerBlade;
    this.rings = RING_FRACTIONS[2].map((fraction, r) => {
      const geo = new THREE.InstancedBufferGeometry();
      geo.setAttribute('position', g.position);
      geo.setAttribute('aBlade', g.aBlade);
      geo.setIndex(g.index);
      geo.setDrawRange(0, Math.ceil(BLADES * fraction) * this.indicesPerBlade);
      const cap = 512;
      geo.setAttribute('iTile', new THREE.InstancedBufferAttribute(new Float32Array(cap * 3), 3).setUsage(THREE.DynamicDrawUsage));
      geo.instanceCount = 0;
      const mesh = new THREE.Mesh(geo, this.material);
      mesh.frustumCulled = false; mesh.receiveShadow = true; mesh.castShadow = false;
      mesh.renderOrder = 1 + r; mesh.name = 'grass' + r;
      scene.add(mesh);
      return {mesh, geo, fraction, cap};
    });
    this.frustum = new THREE.Frustum();
    this.box = new THREE.Box3();
    this.mat4 = new THREE.Matrix4();
    this.enabled = true;
    this.density = 1;
  }

  createMaterial() {
    const m = new THREE.MeshLambertMaterial({side: THREE.DoubleSide});
    patch(m, {key: 'grass', uniforms: Object.assign({}, this.uniforms, {uGrassColor: U.uGrassColor, uGrassDry: U.uGrassDry}),
      vertexHead: `attribute vec4 aBlade; attribute vec3 iTile;
        uniform sampler2D uGrassData; uniform vec4 uGrassValid; uniform vec4 uGrassParams;
        uniform vec3 uGrassColor; uniform vec3 uGrassDry;
        varying vec3 vGColor; varying float vGTip;
        vec4 nwGrassFetch(vec2 c){ return texelFetch(uGrassData, ivec2(mod(c, uGrassParams.y)), 0); }
        vec3 nwBladePos;`,
      fragmentHead: `varying vec3 vGColor; varying float vGTip;`,
      vertex: [['#include <beginnormal_vertex>', `
        vec3 objectNormal = vec3(0.0, 1.0, 0.0);
        {
          float T = uGrassParams.w;
          vec2 local = aBlade.xy;
          float o = iTile.z;
          if (mod(o, 2.0) >= 1.0) local = local.yx;
          if (mod(floor(o / 2.0), 2.0) >= 1.0) local.x = T - local.x;
          if (o >= 4.0) local.y = T - local.y;
          vec2 root = iTile.xy + local;
          float rnd = nwHash(root * 1.731 + aBlade.z);
          float rnd2 = nwHash(root.yx * 2.317 + 7.0);
          float d = distance(root, cameraPosition.xz);
          float keep = min(1.0, 0.5 * pow(7.0 / max(d, 0.1), 1.35));
          keep *= 1.0 - smoothstep(uGrassParams.z - 9.0, uGrassParams.z, d);
          bool inside = root.x > uGrassValid.x && root.y > uGrassValid.y && root.x < uGrassValid.z && root.y < uGrassValid.w;
          vec2 g = root / uGrassParams.x;
          vec2 c = floor(g); vec2 f = g - c;
          vec4 a = nwGrassFetch(c), b = nwGrassFetch(c + vec2(1.0, 0.0)), cc = nwGrassFetch(c + vec2(0.0, 1.0)), dd = nwGrassFetch(c + vec2(1.0, 1.0));
          vec4 data = mix(mix(a, b, f.x), mix(cc, dd, f.x), f.y);
          float dhx = mix(b.r - a.r, dd.r - cc.r, f.y) / uGrassParams.x, dhz = mix(cc.r - a.r, dd.r - b.r, f.x) / uGrassParams.x;
          float slope = length(vec2(dhx, dhz));
          float dens = data.g * (1.0 - smoothstep(0.42, 0.85, slope)) * (1.0 - 0.65 * uSnow);
          // Sparse grass (woodland, rocky ground) grows in tufts: gather the
          // same cover into clumps rather than scattering single blades.
          float clumpy = 1.0 - smoothstep(0.3, 0.75, dens);
          float tn = nwNoise(root * 2.7 + 17.0) * 0.6 + nwNoise(root * 6.9 - 3.0) * 0.4;
          float cover = clamp(dens * 1.2, 0.01, 0.9);           // share of ground in tufts
          float thr = 0.73 - 0.46 * cover + 0.5 * max(0.0, 0.12 - cover);
          float tuft = smoothstep(thr - 0.025, thr + 0.025, tn);
          dens = mix(dens, tuft * min(1.0, dens / cover), clumpy);
          float thr = keep * dens;
          float vis = inside ? clamp((thr - aBlade.w) / max(0.1 * thr, 0.012), 0.0, 1.0) : 0.0;
          float H = (0.16 + 0.34 * rnd * rnd + 0.12 * rnd2) * data.b * sqrt(vis) * (1.0 - 0.8 * uSnow) * (1.0 + 0.45 * clumpy * tuft);
          // Narrow blades up close, widening with distance to keep the cover.
          float W = 0.0125 * (0.7 + 0.6 * rnd2) * clamp(inversesqrt(max(keep, 0.02)), 1.0, 7.0) * (1.0 + 0.6 * smoothstep(4.0, 20.0, d)) * step(0.001, vis);
          float ang = rnd2 * 6.2831;
          vec2 dir = vec2(cos(ang), sin(ang));
          vec2 sideV = vec2(-dir.y, dir.x);
          float t = position.y;
          float gust = nwGust(root);
          vec2 wdir = normalize(uWind.xz + 1e-4);
          float wind = uWind.y * (0.2 + 0.9 * gust) * uMovement;
          float flutter = sin(uTime * (2.3 + rnd * 2.4) + root.x * 1.3 + root.y * 0.7) * (0.06 + 0.16 * wind);
          vec2 bend = dir * (0.12 + 0.4 * rnd + 0.35 * clumpy) + wdir * (wind * 0.55 + flutter);
          vec2 away = root - uPlayer.xz; float pd = length(away);
          float push = (1.0 - smoothstep(0.2, 0.85, pd)) * step(abs(uPlayer.y - data.r), 2.5);
          bend += away / max(pd, 1e-3) * push * 1.6;
          float bl = min(length(bend), 1.6);
          vec3 p = vec3(root.x, data.r - 0.04, root.y);
          p.xz += bend * t * t * H + sideV * position.x * W * (1.0 - t * 0.9);
          p.y += t * H * (1.0 - 0.38 * bl * t);
          nwBladePos = p;
          objectNormal = normalize(vec3(-dhx + dir.x * 0.35 * (position.x), 1.0, -dhz + dir.y * 0.35 * (position.x)));
          // Colour matches the terrain's grass layer so the far fade is seamless.
          float macro = nwNoise(root * 0.021) * 0.6 + nwNoise(root * 0.083) * 0.4;
          vec3 col = mix(uGrassColor, uGrassDry, clamp(data.a * 0.9 + (macro - 0.5) * 0.55 + (rnd - 0.5) * 0.3, 0.0, 1.0));
          col *= (0.74 + 0.36 * rnd2) * (1.0 - 0.28 * clumpy);
          col = mix(col, col * vec3(0.7, 0.9, 1.05), smoothstep(0.6, 1.0, fract(rnd * 5.3)) * 0.6);
          col = mix(col, col * vec3(1.12, 1.08, 0.8), t * t * 0.4);
          col = mix(col, vec3(0.88, 0.9, 0.95), uSnow * t * 0.6);
          vGColor = col * mix(0.62, 1.0, t) * (1.0 - 0.3 * uWet);
          vGTip = t;
        }
        `], ['#include <begin_vertex>', 'vec3 transformed = nwBladePos;']],
      fragment: [
        // Blades carry a ground-like normal; never flip it for the back face.
        ['#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n normal = normalize(vNormal); nonPerturbedNormal = normal;'],
        ['#include <color_fragment>', 'diffuseColor.rgb = vGColor;'],
        ['#include <lights_fragment_end>', `#include <lights_fragment_end>
          { vec3 L = (viewMatrix * vec4(uLightDir, 0.0)).xyz;
            float back = pow(max(dot(normalize(vViewPosition), L), 0.0), 3.0);
            reflectedLight.directDiffuse += uLightColor * vGColor * back * vGTip * 0.6; }`]]});
    return m;
  }

  // Integer texel coordinates covered by the window around (cx, cz).
  windowFor(cx, cz) {
    const half = N / 2;
    return {i0: Math.floor(cx / TEXEL) - half, j0: Math.floor(cz / TEXEL) - half};
  }

  sampleTexel(I, J) {
    const w = this.world, s = this.s;
    const x = I * TEXEL, z = J * TEXEL;
    w.sample(x, z, s);
    const o = ((((J % N) + N) % N) * N + (((I % N) + N) % N)) * 4;
    const d = this.data;
    d[o] = s.h;
    let dens = 0, len = 1, dry = clamp(1 - s.moist * 1.2, 0, 1);
    if (s.water === undefined) {
      const outcrop = s.rock * smoothstep(0.45, 0.75, 0.5 + 0.5 * w.nMisc.get(x / 23, z / 23));
      const wet = smoothstep(2.2, 0.0, s.waterEdge) * 0.8;
      const patchN = 0.5 + 0.5 * w.nMisc.get(x / 7.3 + 31, z / 7.3 - 17);
      const gap = smoothstep(0.35, 0.75, patchN);
      const grassy = clamp(1 - s.forest * (0.95 - 0.55 * gap * (1 - s.conifer)), 0, 1);
      dens = grassy * (1 - clamp(outcrop * 0.7, 0, 1)) * (1 - wet * 0.85);
      dens = clamp(dens * (0.8 + 0.4 * patchN), 0, 1);
      if (s.waterEdge < 0.4) dens = 0;
      len = (0.55 + 0.85 * s.open * (0.45 + s.moist) * (0.5 + patchN)) * (1 - 0.35 * s.rock) * (1 - 0.3 * s.forest);
      len = clamp(len, 0.35, 1.7);
      if (s.waterEdge < 4) len *= 1.15;
    }
    d[o + 1] = dens; d[o + 2] = len; d[o + 3] = dry;
  }

  // Keep the data window centred near the walker; returns true when settled.
  update(camera, budgetMs = 2) {
    const cx = camera.position.x, cz = camera.position.z;
    if (this.window && !this.pending) {
      // After a jump (a new walk or a saved place) refill everything at once.
      const w0 = this.window, c0x = (w0.i0 + N / 2) * TEXEL, c0z = (w0.j0 + N / 2) * TEXEL;
      if (Math.max(Math.abs(cx - c0x), Math.abs(cz - c0z)) > N * TEXEL * 0.4) this.window = null;
    }
    if (!this.window) {
      this.window = this.windowFor(cx, cz);
      const {i0, j0} = this.window;
      for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) this.sampleTexel(i0 + i, j0 + j);
      this.setValid(this.window);
      this.texture.needsUpdate = true;
    }
    const w = this.window;
    const centreX = (w.i0 + N / 2) * TEXEL, centreZ = (w.j0 + N / 2) * TEXEL;
    if (!this.pending && Math.max(Math.abs(cx - centreX), Math.abs(cz - centreZ)) > 6) {
      const next = this.windowFor(cx, cz);
      // Rows/columns not already held by the current window need sampling.
      const todo = [];
      for (let j = next.j0; j < next.j0 + N; j++) {
        const rowOld = j >= w.j0 && j < w.j0 + N;
        if (!rowOld) todo.push({j, i0: next.i0, i1: next.i0 + N});
        else {
          if (next.i0 < w.i0) todo.push({j, i0: next.i0, i1: Math.min(w.i0, next.i0 + N)});
          if (next.i0 + N > w.i0 + N) todo.push({j, i0: Math.max(w.i0 + N, next.i0), i1: next.i0 + N});
        }
      }
      // While rows are rewritten only the overlap of both windows is valid.
      const ov = {i0: Math.max(w.i0, next.i0), j0: Math.max(w.j0, next.j0), i1: Math.min(w.i0, next.i0) + N, j1: Math.min(w.j0, next.j0) + N};
      this.valid.set((ov.i0 + 1) * TEXEL, (ov.j0 + 1) * TEXEL, (ov.i1 - 2) * TEXEL, (ov.j1 - 2) * TEXEL);
      this.pending = {next, todo, k: 0};
    }
    if (this.pending) {
      const p = this.pending, t0 = performance.now();
      while (p.k < p.todo.length && performance.now() - t0 < budgetMs) {
        const r = p.todo[p.k++];
        for (let i = r.i0; i < r.i1; i++) this.sampleTexel(i, r.j);
      }
      if (p.k >= p.todo.length) {
        this.window = p.next; this.pending = null;
        this.setValid(this.window);
        this.texture.needsUpdate = true;
      }
    }
    this.place(camera);
    return !this.pending;
  }

  setValid(w) { this.valid.set((w.i0 + 1) * TEXEL, (w.j0 + 1) * TEXEL, (w.i0 + N - 2) * TEXEL, (w.j0 + N - 2) * TEXEL); }

  heightAtTexel(x, z) {
    const I = Math.round(x / TEXEL), J = Math.round(z / TEXEL);
    return this.data[((((J % N) + N) % N) * N + (((I % N) + N) % N)) * 4];
  }

  place(camera) {
    for (const r of this.rings) r.geo.instanceCount = 0;
    if (!this.enabled) return;
    this.mat4.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    this.frustum.setFromProjectionMatrix(this.mat4);
    const cx = camera.position.x, cz = camera.position.z;
    const t0x = Math.floor((cx - RADIUS) / TILE), t1x = Math.floor((cx + RADIUS) / TILE);
    const t0z = Math.floor((cz - RADIUS) / TILE), t1z = Math.floor((cz + RADIUS) / TILE);
    const v = this.valid;
    const list = [];
    for (let tz = t0z; tz <= t1z; tz++) for (let tx = t0x; tx <= t1x; tx++) {
      const x0 = tx * TILE, z0 = tz * TILE;
      if (x0 + TILE < v.x || z0 + TILE < v.y || x0 > v.z || z0 > v.w) continue;
      const nx = Math.max(x0 - cx, 0, cx - x0 - TILE), nz = Math.max(z0 - cz, 0, cz - z0 - TILE);
      const dmin = Math.hypot(nx, nz);
      if (dmin > RADIUS) continue;
      const h = this.heightAtTexel(x0 + TILE / 2, z0 + TILE / 2);
      this.box.min.set(x0, h - 4, z0); this.box.max.set(x0 + TILE, h + 3, z0 + TILE);
      if (!this.frustum.intersectsBox(this.box)) continue;
      const k = keepAt(dmin) * this.density;
      const ring = k > 0.5 ? 0 : k > 0.22 ? 1 : k > 0.11 ? 2 : 3;
      const hsh = Math.imul(tx * 73856093 ^ tz * 19349663, 0x9e3779b1) >>> 29;   // 0..7 patch symmetry
      list.push({ring, x0, z0, o: hsh, d: dmin});
    }
    list.sort((a, b) => a.d - b.d);
    for (const t of list) {
      const r = this.rings[t.ring];
      let n = r.geo.instanceCount;
      if (n >= r.cap) {
        r.cap *= 2;
        const at = new THREE.InstancedBufferAttribute(new Float32Array(r.cap * 3), 3).setUsage(THREE.DynamicDrawUsage);
        at.array.set(r.geo.getAttribute('iTile').array);
        r.geo.setAttribute('iTile', at);
      }
      const a = r.geo.getAttribute('iTile').array;
      a[n * 3] = t.x0; a[n * 3 + 1] = t.z0; a[n * 3 + 2] = t.o;
      r.geo.instanceCount = n + 1;
    }
    for (const r of this.rings) {
      const at = r.geo.getAttribute('iTile');
      at.needsUpdate = true; at.clearUpdateRanges(); at.addUpdateRange(0, Math.max(1, r.geo.instanceCount) * 3);
      r.mesh.visible = r.geo.instanceCount > 0;
    }
  }

  setQuality(q) {
    // q: 0 low, 1 medium, 2 high
    this.density = [0.55, 0.8, 1][q] ?? 1;
    const fractions = RING_FRACTIONS[q] || RING_FRACTIONS[2];
    this.rings.forEach((r, i) => { r.fraction = fractions[i]; r.geo.setDrawRange(0, Math.ceil(BLADES * r.fraction) * this.indicesPerBlade); });
  }

  dispose() {
    for (const r of this.rings) { this.scene.remove(r.mesh); r.geo.dispose(); }
    this.material.dispose(); this.texture.dispose();
  }
}
