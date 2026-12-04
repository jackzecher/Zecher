// GPU grass: thousands of curved blades rooted on a toroidal ground-data
// texture (height, density, length, dryness) that follows the walker.
// Blades thin out continuously with distance and part around the walker.
import * as THREE from 'three';
import {patch, U} from './shared.js';
import {Rng, clamp, smoothstep} from '../core/random.js';
import {CELL} from '../world/scatter.js';
import {spruceFloorWeight} from '../world/spruce-study.js';
import {FORMS, GrassHeads, grassForm} from './grass-heads.js';
import {woodlandFloor, woodlandGrassRetention} from '../world/woodland-floor.js';
import {WoodlandDetail} from './woodland-detail.js';

const N = 160;            // texels per side of the ground-data window
const TEXEL = 0.7;        // metres per texel
const TILE = 4;           // metres per grass patch
const BLADES = 1024;      // blades per patch at full density
const RADIUS = 42;        // grass draw radius
const TURF_ROOTS = 48 ** 2;
const TURF_LEAVES = 4;    // short leaves per root
const COVER_N = 384;      // finer mask for the footprints of rocks and logs
export const COVER_METRES = N * TEXEL;
function keepAt(d) {
  let k = d < 7 ? 1 : Math.pow(7 / d, 1.35);
  return k * (1 - smoothstep(RADIUS - 9, RADIUS, d));
}

function patchRoots(count, seed) {
  const side = Math.ceil(Math.sqrt(count));
  const cells = Array.from({length: side ** 2}, (_, i) => i);
  const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  for (let i = cells.length - 1; i > 0; i--) {
    const k = Math.floor(rnd() * (i + 1));
    [cells[i], cells[k]] = [cells[k], cells[i]];
  }
  return cells.slice(0, count).map((cell, i) => [
    (cell % side + rnd()) / side * TILE,
    (Math.floor(cell / side) + rnd()) / side * TILE,
    rnd(),
    (i + 0.5) / count,
  ]);
}

function patchGeometry(detailed) {
  // The close mesh folds along the midrib and adds a short basal leaf.
  // Both pieces share one root, rank and material, so they thin as a tuft.
  const surfaces = detailed
    ? [{levels: [0, 0.24, 0.51, 0.73, 0.88], sides: 3, kind: 1},
       {levels: [0, 0.36, 0.69], sides: 2, kind: 2}]
    : [{levels: [0, 1 / 3, 2 / 3], sides: 2, kind: 0}];
  const vertsPer = surfaces.reduce((count, {levels, sides}) => count + levels.length * sides + 1, 0);
  const pos = new Float32Array(BLADES * vertsPer * 3);
  const blade = new Float32Array(BLADES * vertsPer * 4);
  const idx = [];
  const roots = patchRoots(BLADES, 9871);
  const tufts = patchRoots(BLADES / 4, 78189);
  const rng = new Rng(9314);
  for (let b = 0; b < BLADES; b++) {
    const root = roots[b];
    if (b % 4 !== 0) {
      const center = tufts[b % tufts.length];
      const angle = rng.next() * Math.PI * 2, offset = rng.range(0.018, 0.10);
      root[0] = clamp(center[0] + Math.cos(angle) * offset, 0.003, TILE - 0.003);
      root[1] = clamp(center[1] + Math.sin(angle) * offset, 0.003, TILE - 0.003);
    }
    let vertex = b * vertsPer;
    const write = (across, t, kind) => {
      pos.set([across, t, kind], vertex * 3);
      blade.set(root, vertex * 4);
      vertex++;
    };
    for (const {levels, sides, kind} of surfaces) {
      const base = vertex;
      for (const t of levels) {
        for (let k = 0; k < sides; k++) write(k * 2 / (sides - 1) - 1, t, kind);
      }
      const tip = vertex;
      write(0, 1, kind);
      for (let row = 0; row < levels.length; row++) {
        for (let k = 0; k < sides - 1; k++) {
          const a = base + row * sides + k;
          if (row === levels.length - 1) idx.push(a, a + 1, tip);
          else idx.push(a, a + 1, a + sides, a + 1, a + sides + 1, a + sides);
        }
      }
    }
  }
  return {position: new THREE.BufferAttribute(pos, 3), aBlade: new THREE.BufferAttribute(blade, 4),
    index: new THREE.BufferAttribute(new Uint16Array(idx), 1), indicesPerBlade: idx.length / BLADES};
}

function turfGeometry() {
  // Two sections keep the thin leaf curved from the crown to its tip.
  const leaf = [[0, 0], [-1, 0.32], [0.93, 0.32], [-0.60, 0.68], [0.59, 0.68], [0, 1]];
  const pos = new Float32Array(TURF_ROOTS * TURF_LEAVES * leaf.length * 3);
  const roots = new Float32Array(TURF_ROOTS * TURF_LEAVES * leaf.length * 4);
  const indices = new Uint16Array(TURF_ROOTS * TURF_LEAVES * 12);
  let vertex = 0, index = 0;
  for (const root of patchRoots(TURF_ROOTS, 39019)) {
    for (let i = 0; i < TURF_LEAVES; i++) {
      const b = vertex;
      for (const [across, t] of leaf) {
        pos.set([across, t, i], vertex * 3);
        roots.set(root, vertex * 4);
        vertex++;
      }
      indices.set([b, b + 1, b + 2, b + 1, b + 3, b + 2, b + 2, b + 3, b + 4, b + 3, b + 5, b + 4], index);
      index += 12;
    }
  }
  return {position: new THREE.BufferAttribute(pos, 3), aBlade: new THREE.BufferAttribute(roots, 4),
    index: new THREE.BufferAttribute(indices, 1), indicesPerBlade: TURF_LEAVES * 12};
}

const GRASS_GROUND = /* glsl */`
  attribute vec4 aBlade; attribute vec3 iTile;
  uniform sampler2D uGrassData; uniform sampler2D uGrassCover;
  uniform vec2 uGrassCoverOrigin;
  uniform vec4 uGrassValid; uniform vec4 uGrassParams;
  uniform vec3 uGrassColor; uniform vec3 uGrassDry;
  vec2 nwGrassRoot() {
    float size = uGrassParams.w;
    vec2 local = aBlade.xy;
    float o = iTile.z;
    if (mod(o, 2.0) >= 1.0) local = local.yx;
    if (mod(floor(o / 2.0), 2.0) >= 1.0) local.x = size - local.x;
    if (o >= 4.0) local.y = size - local.y;
    return iTile.xy + local;
  }
  vec4 nwGrassFetch(vec2 c) { return texelFetch(uGrassData, ivec2(mod(c, uGrassParams.y)), 0); }
  vec4 nwGrassGround(vec2 root, out vec2 slope, out float clearance) {
    vec2 g = root / uGrassParams.x;
    vec2 c = floor(g), f = fract(g);
    vec4 a = nwGrassFetch(c), b = nwGrassFetch(c + vec2(1.0, 0.0));
    vec4 cc = nwGrassFetch(c + vec2(0.0, 1.0)), dd = nwGrassFetch(c + vec2(1.0, 1.0));
    slope = vec2(mix(b.r - a.r, dd.r - cc.r, f.y), mix(cc.r - a.r, dd.r - b.r, f.x)) / uGrassParams.x;
    bool inside = all(greaterThan(root, uGrassValid.xy)) && all(lessThan(root, uGrassValid.zw));
    clearance = inside ? texture2D(uGrassCover, (root - uGrassCoverOrigin) / ${COVER_METRES.toFixed(1)}).r : 0.0;
    return mix(mix(a, b, f.x), mix(cc, dd, f.x), f.y);
  }
`;

export class Grass {
  constructor(world, scene, scatter, leafScan) {
    this.world = world;
    this.scene = scene;
    this.scatter = scatter;
    this.data = new Float32Array(N * N * 4);
    this.texture = new THREE.DataTexture(this.data, N, N, THREE.RGBAFormat, THREE.FloatType);
    this.texture.magFilter = this.texture.minFilter = THREE.NearestFilter;
    this.texture.generateMipmaps = false;
    this.texture.needsUpdate = true;
    this.habitat = new Uint8Array(N * N * 4);
    this.woodlandWeights = new Uint8Array(N * N * 4);
    this.woodlandSample = {};
    this.habitatTexture = new THREE.DataTexture(this.habitat, N, N);
    this.habitatTexture.wrapS = this.habitatTexture.wrapT = THREE.RepeatWrapping;
    this.habitatTexture.magFilter = this.habitatTexture.minFilter = THREE.LinearFilter;
    this.cover = new Uint8Array(COVER_N * COVER_N);
    this.coverTexture = new THREE.DataTexture(this.cover, COVER_N, COVER_N, THREE.RedFormat);
    this.coverTexture.magFilter = this.coverTexture.minFilter = THREE.LinearFilter;
    this.coverOrigin = new THREE.Vector2();
    this.window = null;            // {i0, j0}: integer texel coordinate of the window's min corner
    this.valid = new THREE.Vector4(1e9, 1e9, -1e9, -1e9);
    this.pending = null;
    this.s = {};
    this.uniforms = {
      uGrassData: {value: this.texture},
      uGrassHabitat: {value: this.habitatTexture},
      uGrassCover: {value: this.coverTexture},
      uGrassCoverOrigin: {value: this.coverOrigin},
      uGrassValid: {value: this.valid},
      uGrassParams: {value: new THREE.Vector4(TEXEL, N, RADIUS, TILE)},
      uGrassColor: U.uGrassColor, uGrassDry: U.uGrassDry,
      uGrassShape: {value: FORMS.map(f => new THREE.Vector4(...f.shape))},
      uGrassTint: {value: FORMS.map(f => new THREE.Vector3(...f.tint))},
    };
    this.material = this.createMaterial();
    const near = patchGeometry(true);
    const far = patchGeometry(false);
    const makeBatch = (g, material, name, order) => {
      const geo = new THREE.InstancedBufferGeometry();
      geo.setAttribute('position', g.position);
      geo.setAttribute('aBlade', g.aBlade);
      geo.setIndex(g.index);
      const cap = 512;
      geo.setAttribute('iTile', new THREE.InstancedBufferAttribute(new Float32Array(cap * 3), 3).setUsage(THREE.DynamicDrawUsage));
      geo.instanceCount = 0;
      const mesh = new THREE.Mesh(geo, material);
      mesh.frustumCulled = false; mesh.receiveShadow = true; mesh.castShadow = false;
      mesh.renderOrder = order; mesh.name = name;
      scene.add(mesh);
      return {mesh, geo, cap, indicesPerBlade: g.indicesPerBlade};
    };
    this.rings = [near, far, far].map((g, i) => makeBatch(g, this.material, 'grass' + i, i + 1));
    this.turfRange = {value: 13};
    this.turf = makeBatch(turfGeometry(), this.createTurfMaterial(), 'grassTurf', 1);
    this.batches = [...this.rings, this.turf];
    this.heads = new GrassHeads(scene, patchRoots(81, 60873), TILE);
    this.floorDetail = new WoodlandDetail(scene, patchRoots(400, 86131), TILE, leafScan);
    this.frustum = new THREE.Frustum();
    this.box = new THREE.Box3();
    this.mat4 = new THREE.Matrix4();
    this.enabled = true;
    this.setQuality(2);
  }

  createTurfMaterial() {
    const m = new THREE.MeshLambertMaterial({side: THREE.DoubleSide});
    patch(m, {key: 'grassTurf', uniforms: {...this.uniforms, uTurfRange: this.turfRange},
      vertexHead: GRASS_GROUND + `uniform sampler2D uGrassHabitat; uniform float uTurfRange; varying vec3 vTurfColor; vec3 nwTurfPos;`,
      fragmentHead: 'varying vec3 vTurfColor;',
      vertex: [['#include <beginnormal_vertex>', `
        vec2 root = nwGrassRoot();
        vec2 slope;
        float clearance;
        vec4 data = nwGrassGround(root, slope, clearance);
        float d = distance(root, cameraPosition.xz);
        vec2 habitatUv = (root / uGrassParams.x + 0.5) / uGrassParams.y;
        float growth = nwTurfGrowth(root, data.a);
        float cover = min(1.0, texture2D(uGrassHabitat, habitatUv).a * mix(0.86, 1.19, growth)) * clearance;
        cover *= (1.0 - smoothstep(0.38, 0.78, length(slope))) * (1.0 - uSnow * 0.91);
        float appear = smoothstep(0.0, 0.12, cover - aBlade.w);
        float fade = appear * (1.0 - smoothstep(uTurfRange * 0.72, uTurfRange, d));

        // Each short leaf grows out from a slightly different point on the
        // crown. Vary its pitch and length so tufts overlap at ground level.
        float leaf = position.z;
        float ran = fract(aBlade.z * 7.31 + leaf * 0.618);
        float phase = nwHash(root * 2.81) * 6.283185 + leaf * 2.39996;
        vec2 dir = vec2(cos(phase), sin(phase)), side = vec2(-dir.y, dir.x);
        float t = position.y;
        float height = mix(0.049, 0.136, ran) * clamp(data.b, 0.73, 1.47) * mix(0.73, 1.13, growth) * fade;
        float spread = mix(0.024, 0.086, fract(ran * 5.51)) * fade;
        float width = mix(0.0016, 0.0043, ran) * fade;
        vec2 wind = normalize(uWind.xz + 0.0001) * uWind.y * 0.016 * uMovement;
        wind *= sin(uTime * 1.9 + dot(root, vec2(0.43, 0.31))) * fade;
        vec2 offset = dir * (0.021 * ran * fade + spread * pow(t, 1.47)) + wind * t * t;
        offset += side * position.x * width;
        nwTurfPos = vec3(root.x + offset.x, data.r - 0.008 + dot(slope, offset) + height * t * (1.0 - 0.19 * t), root.y + offset.y);
        vec3 objectNormal = normalize(vec3(-slope.x + dir.x * 0.39 * t, 1.0, -slope.y + dir.y * 0.39 * t));
        vec3 leafColor = mix(uGrassColor * vec3(0.78, 0.94, 0.72), uGrassDry * vec3(0.69, 0.68, 0.46),
          clamp(data.a * 0.56 + ran * 0.21 - growth * 0.14, 0.0, 1.0));
        vTurfColor = leafColor * mix(0.27, 1.02, smoothstep(0.0, 0.9, t)) * mix(0.73, 1.14, aBlade.z);
      `], ['#include <begin_vertex>', 'vec3 transformed = nwTurfPos;']],
      fragment: [['#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n normal = normalize(vNormal); nonPerturbedNormal = normal;'],
        ['#include <color_fragment>', 'diffuseColor.rgb = vTurfColor;']],
    });
    return m;
  }

  createMaterial() {
    const m = new THREE.MeshLambertMaterial({side: THREE.DoubleSide});
    patch(m, {key: 'grass', uniforms: this.uniforms,
      vertexHead: GRASS_GROUND + `uniform sampler2D uGrassHabitat;
        uniform vec4 uGrassShape[${FORMS.length}];
        uniform vec3 uGrassTint[${FORMS.length}];
        varying vec3 vGColor; varying vec2 vBladeUV;
        int nwGrassForm(vec2 g) {
          vec2 blend = vec2(aBlade.z, fract(aBlade.z * 17.271)) - 0.5;
          ivec2 cell = ivec2(mod(floor(g + 0.5 + blend * 0.86), uGrassParams.y));
          return int(round(texelFetch(uGrassHabitat, cell, 0).b * 255.0));
        }
        vec3 nwBladePos;`,
      fragmentHead: `varying vec3 vGColor; varying vec2 vBladeUV;`,
      vertex: [['#include <beginnormal_vertex>', `
        vec3 objectNormal = vec3(0.0, 1.0, 0.0);
        {
          vec2 root = nwGrassRoot();
          float rnd = nwHash(root * 1.731 + aBlade.z);
          float rnd2 = nwHash(root.yx * 2.317 + 7.0);
          float d = distance(root, cameraPosition.xz);
          float keep = d < 7.0 ? 1.0 : pow(7.0 / d, 1.35);
          keep *= 1.0 - smoothstep(uGrassParams.z - 9.0, uGrassParams.z, d);
          vec2 g = root / uGrassParams.x;
          vec2 grad;
          float clearance;
          vec4 data = nwGrassGround(root, grad, clearance);
          float slope = length(grad);
          float dens = data.g * (1.0 - smoothstep(0.42, 0.85, slope)) * (1.0 - 0.65 * uSnow);
          float thr = keep * dens * clearance;
          float vis = clamp((thr - aBlade.w) / max(0.1 * thr, 0.012), 0.0, 1.0);
          int form = nwGrassForm(g);
          vec4 shape = uGrassShape[form];
          float t = position.y;
          float basal = step(1.5, position.z);
          float folded = step(0.5, position.z) * (1.0 - basal);
          float H = shape.x * mix(0.45, 1.41, rnd * rnd) * data.b * sqrt(vis) * (1.0 - 0.8 * uSnow);
          float shortLeaf = 1.0 - smoothstep(6.0, 9.0, d);
          H *= mix(1.0, mix(0.38, 0.69, rnd2) * shortLeaf, basal);
          float grassyBase = form == 0 || form == 6 ? 0.61 : 0.82;
          float bladeProfile = mix(grassyBase, 1.0, smoothstep(0.0, 0.27, t));
          float width = shape.y * bladeProfile * pow(max(0.0, 1.0 - t), shape.w);
          float W = width * mix(0.76, 1.26, rnd2) * step(0.001, vis);
          W *= mix(1.0, shortLeaf, basal);
          float ang = rnd2 * 6.2831 + basal * 2.40;
          vec2 dir = vec2(cos(ang), sin(ang));
          float turn = ang + folded * (rnd - 0.5) * t * 2.0;
          vec2 sideV = vec2(-sin(turn), cos(turn));
          float gust = nwGust(root);
          vec2 wdir = normalize(uWind.xz + 1e-4);
          float wind = uWind.y * (0.2 + 0.9 * gust) * uMovement;
          float flutter = sin(uTime * (2.3 + rnd * 2.4) + root.x * 1.3 + root.y * 0.7) * (0.06 + 0.16 * wind);
          vec2 bend = dir * shape.z * mix(0.45, 1.15, rnd) + wdir * (wind * 0.55 + flutter);
          bend += basal * dir * 0.77;
          vec2 away = root - uPlayer.xz; float pd = length(away);
          float push = (1.0 - smoothstep(0.2, 0.85, pd)) * step(abs(uPlayer.y - data.r), 2.5);
          bend += away / max(pd, 1e-3) * push * 1.6;
          float bl = min(length(bend), 1.6);
          vec3 p = vec3(root.x, data.r - 0.018, root.y);
          float crease = (1.0 - abs(position.x)) * folded * W * mix(0.48, 0.94, rnd2);
          float arc = pow(t, form == 7 || form == 8 ? 1.28 : mix(1.6, 2.9, rnd2));
          p.xz += dir * (basal * shortLeaf * 0.018 - crease) + bend * arc * H + sideV * position.x * W;
          p.y += t * H * (1.0 - 0.46 * bl * t);
          nwBladePos = p;
          vec2 n = -grad + dir * (0.26 + 0.46 * t) + sideV * position.x * 0.19;
          objectNormal = normalize(vec3(n.x, mix(1.0, 0.55, t), n.y));
          // Colour matches the terrain's grass layer so the far fade is seamless.
          float macro = nwNoise(root * 0.021) * 0.6 + nwNoise(root * 0.083) * 0.4;
          vec3 col = mix(uGrassColor, uGrassDry, clamp(data.a * 0.9 + (macro - 0.5) * 0.55 + (rnd - 0.5) * 0.3, 0.0, 1.0));
          col *= uGrassTint[form] * mix(0.66, 0.99, rnd2);
          col = mix(col, uGrassDry * vec3(0.62, 0.55, 0.43), basal * step(0.82, rnd2) * 0.68);
          col = mix(col, col * vec3(1.12, 1.08, 0.85), t * t * 0.36);
          col = mix(col, vec3(0.88, 0.9, 0.95), uSnow * t * 0.6);
          float aging = smoothstep(0.67, 0.97, t) * smoothstep(0.70, 1.0, rnd2 + data.a * 0.21);
          col = mix(col, uGrassDry * vec3(0.87, 0.76, 0.51), aging * 0.54);
          vGColor = col * mix(0.39, 1.0, smoothstep(0.0, 0.58, t)) * (1.0 - 0.27 * uWet);
          vBladeUV = vec2(position.x, t);
        }
        `], ['#include <begin_vertex>', 'vec3 transformed = nwBladePos;']],
      fragment: [
        // Blades carry a ground-like normal; never flip it for the back face.
        ['#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n normal = normalize(vNormal); nonPerturbedNormal = normal;'],
        ['#include <color_fragment>', `
          float across = abs(vBladeUV.x);
          float midrib = 1.0 - smoothstep(0.06, 0.30, across);
          float vein = cos(vBladeUV.x * 25.0 + 1.8 * vBladeUV.y) * 0.022;
          diffuseColor.rgb = vGColor * (0.94 + midrib * 0.10 + vein);`],
        ['#include <lights_fragment_end>', `#include <lights_fragment_end>
          { vec3 L = (viewMatrix * vec4(uLightDir, 0.0)).xyz;
            float back = pow(max(dot(normalize(vViewPosition), L), 0.0), 3.0);
            reflectedLight.directDiffuse += uLightColor * vGColor * back * vBladeUV.y * 0.34; }`]]});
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
    const dry = clamp(1 - s.moist * 1.2, 0, 1);
    const bank = 1 - smoothstep(0.6, 5.5, s.waterEdge);
    const patch = clamp(0.5 + w.nMisc.get(x / 7.3 + 31, z / 7.3 - 17) * 0.78, 0, 1);
    const slope = s.forest >= 0.37 && (s.rock >= 0.24 || s.gorgeBank > 0.10) ? 1 - w.normalAt(x, z, 1)[1] : 0;
    const woodland = woodlandFloor(w, x, z, s, slope, this.woodlandSample);
    this.woodlandWeights[o] = woodland.needles * 255;
    this.woodlandWeights[o + 1] = woodland.leaves * 255;
    this.woodlandWeights[o + 2] = woodland.carpet * 255;
    this.woodlandWeights[o + 3] = woodland.earth * 255;
    this.habitat[o] = Math.round(s.forest * 255);
    this.habitat[o + 1] = Math.round(bank * 255);
    const grouping = clamp(0.52 + w.nMisc.get(x * 0.12 + 4.3, z * 0.12 + 7.1) * 0.62, 0, 1);
    this.habitat[o + 2] = grassForm(s.forest, bank, patch, dry, grouping);
    let dens = 0, turf = 0, len = 1;
    if (s.water === undefined) {
      const outcrop = s.rock * smoothstep(0.45, 0.75, 0.5 + 0.5 * w.nMisc.get(x / 23, z / 23));
      const wet = smoothstep(2.2, 0.0, s.waterEdge) * 0.8;
      const gap = smoothstep(0.35, 0.75, patch);
      const grassy = clamp(1 - s.forest * (0.95 - 0.55 * gap * (1 - s.conifer)), 0, 1) * woodlandGrassRetention(woodland);
      dens = grassy * (1 - clamp(outcrop * 0.7, 0, 1)) * (1 - wet * 0.85);
      dens = clamp(dens * (0.48 + 0.68 * smoothstep(0.16, 0.62, patch)), 0, 1);
      // Short turf fills between the tall stands. In a meadow, variations
      // in tall stems should read as cuts in height, not missing ground cover.
      turf = Math.pow(grassy, 1.10) * (1 - outcrop * 0.94) * (1 - wet * 0.94) * (0.90 + 0.24 * patch);
      const scree = Math.max(s.cliffTalus * 0.9, s.cliffFace * 0.98);
      dens *= 1 - scree;
      turf *= 1 - scree;
      if (s.waterEdge < 0.4) dens = turf = 0;
      len = (0.55 + 0.85 * s.open * (0.45 + s.moist) * (0.5 + patch)) * (1 - 0.35 * s.rock) * (1 - 0.3 * s.forest);
      len = clamp(len, 0.35, 1.7);
      if (s.waterEdge < 4) len *= 1.15;
      const needles = spruceFloorWeight(w.seed, x, z);
      dens *= 1 - needles * 0.92;
      turf *= 1 - needles * 0.91;
      len *= 1 - needles * 0.53;
    }
    this.habitat[o + 3] = Math.round(clamp(turf, 0, 1) * 255);
    d[o + 1] = dens; d[o + 2] = len; d[o + 3] = dry;
  }

  uploadWindow(w) {
    this.setValid(w);
    this.texture.needsUpdate = true;
    this.habitatTexture.needsUpdate = true;
    this.cover.fill(255);
    const x0 = w.i0 * TEXEL, z0 = w.j0 * TEXEL;
    this.coverOrigin.set(x0, z0);
    const step = COVER_METRES / COVER_N;
    const paint = (x, z, rx, rz, angle, log = false) => {
      const extent = Math.hypot(rx, rz) + step;
      const i0 = Math.max(0, Math.floor((x - extent - x0) / step));
      const j0 = Math.max(0, Math.floor((z - extent - z0) / step));
      const i1 = Math.min(COVER_N - 1, Math.ceil((x + extent - x0) / step));
      const j1 = Math.min(COVER_N - 1, Math.ceil((z + extent - z0) / step));
      const c = Math.cos(angle), s = Math.sin(angle);
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
        const dx = x0 + (i + 0.5) * step - x, dz = z0 + (j + 0.5) * step - z;
        const u = (dx * c - dz * s) / rx, v = (dx * s + dz * c) / rz;
        const edge = log ? Math.max(Math.abs(u), Math.abs(v)) : Math.hypot(u, v);
        const k = j * COVER_N + i;
        this.cover[k] = Math.min(this.cover[k], Math.round(255 * smoothstep(0.93, 1.16, edge)));
      }
    };
    // Include the neighbouring cells for objects that cross a cell edge.
    for (let cz = Math.floor(z0 / CELL) - 1; cz <= Math.floor((z0 + COVER_METRES) / CELL) + 1; cz++) {
      for (let cx = Math.floor(x0 / CELL) - 1; cx <= Math.floor((x0 + COVER_METRES) / CELL) + 1; cx++) {
        const cell = this.scatter.get(cx, cz, true);
        for (const r of cell.rocks) {
          if (r.sy < 0.15) continue;
          paint(r.x, r.z, r.sx + 0.09, r.sz + 0.09, r.rot, r.wall);
        }
        for (const l of cell.logs) if (l.variant < 4) {
          paint(l.x, l.z, l.length * 0.5 + 0.16, l.radius + 0.13, -l.rot, true);
        }
        for (const c of cell.colliders) if (c.tree) {
          const bark = Math.max(0.04, c.r - 0.13);
          paint(c.x, c.z, bark, bark, 0);
        }
      }
    }
    this.coverTexture.needsUpdate = true;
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
      this.uploadWindow(this.window);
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
        this.uploadWindow(this.window);
      }
    }
    this.place(camera);
    this.heads.update(this, camera);
    this.floorDetail.update(this, camera);
    return !this.pending;
  }

  setValid(w) { this.valid.set((w.i0 + 1) * TEXEL, (w.j0 + 1) * TEXEL, (w.i0 + N - 2) * TEXEL, (w.j0 + N - 2) * TEXEL); }

  texelIndex(i, j) {
    return ((((j % N) + N) % N) * N + (((i % N) + N) % N)) * 4;
  }

  sampleGround(x, z, sample) {
    const v = this.valid;
    if (x < v.x || x > v.z || z < v.y || z > v.w) return false;
    const cover = COVER_METRES / COVER_N;
    const coverX = Math.floor((x - this.coverOrigin.x) / cover);
    const coverZ = Math.floor((z - this.coverOrigin.y) / cover);
    if (this.cover[coverZ * COVER_N + coverX] < 224) return false;

    const gX = x / TEXEL, gZ = z / TEXEL;
    const i = Math.floor(gX), j = Math.floor(gZ);
    const u = gX - i, v0 = gZ - j;
    sample.a = this.texelIndex(i, j); sample.b = this.texelIndex(i + 1, j);
    sample.c = this.texelIndex(i, j + 1); sample.d = this.texelIndex(i + 1, j + 1);
    sample.u = u; sample.v = v0;
    const {a, b, c, d} = sample;
    const data = this.data;
    sample.slopeX = ((data[b] - data[a]) * (1 - v0) + (data[d] - data[c]) * v0) / TEXEL;
    sample.slopeZ = ((data[c] - data[a]) * (1 - u) + (data[d] - data[b]) * u) / TEXEL;
    sample.height = this.interpolateGround(data, 0, sample);
    return true;
  }

  interpolateGround(data, channel, {a, b, c, d, u, v}) {
    const top = data[a + channel] * (1 - u) + data[b + channel] * u;
    const bottom = data[c + channel] * (1 - u) + data[d + channel] * u;
    return top * (1 - v) + bottom * v;
  }

  sampleHead(x, z, random, sample) {
    if (!this.sampleGround(x, z, sample)) return false;
    sample.density = this.interpolateGround(this.data, 1, sample) *
      (1 - smoothstep(0.42, 0.85, Math.hypot(sample.slopeX, sample.slopeZ)));
    if (sample.density < 0.06) return false;
    sample.length = this.interpolateGround(this.data, 2, sample);
    const shuffle = random * 17.271 % 1;
    const formI = Math.floor(x / TEXEL + 0.5 + (random - 0.5) * 0.86);
    const formJ = Math.floor(z / TEXEL + 0.5 + (shuffle - 0.5) * 0.86);
    sample.form = this.habitat[this.texelIndex(formI, formJ) + 2];
    return true;
  }

  sampleWoodland(x, z, sample) {
    if (!this.sampleGround(x, z, sample)) return false;
    const weights = this.woodlandWeights;
    sample.needles = this.interpolateGround(weights, 0, sample) / 255;
    sample.leaves = this.interpolateGround(weights, 1, sample) / 255;
    sample.carpet = this.interpolateGround(weights, 2, sample) / 255;
    sample.earth = this.interpolateGround(weights, 3, sample) / 255;
    return sample.needles + sample.leaves + sample.carpet + sample.earth > 0.025;
  }

  heightAtTexel(x, z) {
    const I = Math.round(x / TEXEL), J = Math.round(z / TEXEL);
    return this.data[this.texelIndex(I, J)];
  }

  place(camera) {
    for (const r of this.batches) {
      r.geo.instanceCount = 0;
      if (!this.enabled) r.mesh.visible = false;
    }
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
      const ring = k > 0.5 ? 0 : k > 0.22 ? 1 : 2;
      const hsh = Math.imul(tx * 73856093 ^ tz * 19349663, 0x9e3779b1) >>> 29;   // 0..7 patch symmetry
      list.push({ring, x0, z0, o: hsh, d: dmin});
    }
    list.sort((a, b) => a.d - b.d);
    const placeTile = (r, t) => {
      const n = r.geo.instanceCount;
      if (n >= r.cap) {
        r.cap *= 2;
        const at = new THREE.InstancedBufferAttribute(new Float32Array(r.cap * 3), 3).setUsage(THREE.DynamicDrawUsage);
        at.array.set(r.geo.getAttribute('iTile').array);
        r.geo.setAttribute('iTile', at);
      }
      const a = r.geo.getAttribute('iTile').array;
      a[n * 3] = t.x0; a[n * 3 + 1] = t.z0; a[n * 3 + 2] = t.o;
      r.geo.instanceCount = n + 1;
    };
    for (const t of list) {
      placeTile(this.rings[t.ring], t);
      if (t.d < this.turfRange.value) placeTile(this.turf, t);
    }
    for (const r of this.batches) {
      const at = r.geo.getAttribute('iTile');
      at.needsUpdate = true; at.clearUpdateRanges(); at.addUpdateRange(0, Math.max(1, r.geo.instanceCount) * 3);
      r.mesh.visible = r.geo.instanceCount > 0;
    }
  }

  setQuality(q) {
    // q: 0 low, 1 medium, 2 high
    this.density = [0.55, 0.8, 1][q] ?? 1;
    const fractions = [[0.6, 0.3, 0.12], [0.8, 0.4, 0.18], [1, 0.5, 0.22]][q] || [1, 0.5, 0.22];
    this.rings.forEach((r, i) => { r.geo.setDrawRange(0, Math.ceil(BLADES * fractions[i]) * r.indicesPerBlade); });
    this.turfRange.value = [7.5, 10, 13][q] ?? 13;
    const turfFraction = [0.64, 0.85, 1][q] ?? 1;
    this.turf.geo.setDrawRange(0, Math.ceil(TURF_ROOTS * turfFraction) * this.turf.indicesPerBlade);
  }

  dispose() {
    this.floorDetail.dispose();
    this.heads.dispose();
    for (const r of this.batches) { this.scene.remove(r.mesh); r.geo.dispose(); }
    this.turf.mesh.material.dispose();
    this.material.dispose(); this.texture.dispose(); this.habitatTexture.dispose(); this.coverTexture.dispose();
  }
}
