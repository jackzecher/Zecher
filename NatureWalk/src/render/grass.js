// GPU grass: thousands of curved blades rooted on a toroidal ground-data
// texture (height, density, length, dryness) that follows the walker.
// Blades thin out continuously with distance and part around the walker.
import * as THREE from 'three';
import {patch, U} from './shared.js';
import {clamp, smoothstep} from '../core/random.js';
import {CELL} from '../world/scatter.js';

const N = 160;            // texels per side of the ground-data window
const TEXEL = 0.7;        // metres per texel
const TILE = 4;           // metres per grass patch
const BLADES = 1024;      // blades per patch at full density
const RADIUS = 42;        // grass draw radius
const TURF_ROOTS = 32 ** 2;
const TURF_LEAVES = 8;    // short leaves per root
const COVER_N = 384;      // finer mask for the footprints of rocks and logs
const COVER_METRES = N * TEXEL;
// Dry ground, meadow and damp/shaded ground, in that order. Shape values are
// blade height (m), half width (m), lean and taper. Seed values are spawn
// probability, plume width and height multiplier.
const FORMS = [
  {shape: [0.21, 0.0020, 0.39, 0.47], tint: [0.88, 0.95, 1.12], seed: [0.04, 0.032, 1.54], seedColor: [0.30, 0.24, 0.12]}, // fine fescue
  {shape: [0.29, 0.0026, 0.54, 0.83], tint: [0.83, 1.02, 0.89], seed: [0.12, 0.068, 1.39], seedColor: [0.37, 0.25, 0.13]}, // common bent
  {shape: [0.23, 0.0037, 0.28, 0.61], tint: [0.98, 0.94, 0.76], seed: [0.08, 0.037, 1.64], seedColor: [0.31, 0.23, 0.10]}, // dog's-tail
  {shape: [0.36, 0.0045, 0.45, 1.04], tint: [0.96, 0.96, 0.70], seed: [0.12, 0.038, 1.38], seedColor: [0.44, 0.33, 0.13]}, // sweet vernal grass
  {shape: [0.41, 0.0064, 0.62, 0.81], tint: [1.10, 1.04, 0.93], seed: [0.18, 0.075, 1.47], seedColor: [0.53, 0.30, 0.27]}, // Yorkshire fog
  {shape: [0.49, 0.0076, 0.36, 0.48], tint: [0.76, 0.89, 0.88], seed: [0.20, 0.091, 1.51], seedColor: [0.38, 0.32, 0.14]}, // cocksfoot
  {shape: [0.38, 0.0031, 0.85, 0.72], tint: [0.71, 0.81, 0.71], seed: [0.16, 0.072, 1.76], seedColor: [0.39, 0.30, 0.16]}, // tufted hair-grass
  {shape: [0.46, 0.0084, 0.76, 0.92], tint: [0.72, 1.00, 0.85], seed: [0.05, 0.038, 1.28], seedColor: [0.31, 0.31, 0.16]}, // wood millet
  {shape: [0.77, 0.0110, 0.45, 0.87], tint: [0.98, 1.02, 0.86], seed: [0.16, 0.065, 1.37], seedColor: [0.43, 0.36, 0.20]}, // reed canary grass
];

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
  for (const [b, root] of patchRoots(BLADES, 9871).entries()) {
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
  const leaf = [[-1, 0], [1, 0], [-0.72, 0.49], [0.72, 0.49], [0, 1]];
  const pos = new Float32Array(TURF_ROOTS * TURF_LEAVES * leaf.length * 3);
  const roots = new Float32Array(TURF_ROOTS * TURF_LEAVES * leaf.length * 4);
  const indices = new Uint16Array(TURF_ROOTS * TURF_LEAVES * 9);
  let vertex = 0, index = 0;
  for (const root of patchRoots(TURF_ROOTS, 39019)) {
    for (let i = 0; i < TURF_LEAVES; i++) {
      const b = vertex;
      for (const [across, t] of leaf) {
        pos.set([across, t, i], vertex * 3);
        roots.set(root, vertex * 4);
        vertex++;
      }
      indices.set([b, b + 1, b + 2, b + 1, b + 3, b + 2, b + 2, b + 3, b + 4], index);
      index += 9;
    }
  }
  return {position: new THREE.BufferAttribute(pos, 3), aBlade: new THREE.BufferAttribute(roots, 4),
    index: new THREE.BufferAttribute(indices, 1), indicesPerBlade: TURF_LEAVES * 9};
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
  constructor(world, scene, scatter) {
    this.world = world;
    this.scene = scene;
    this.scatter = scatter;
    this.data = new Float32Array(N * N * 4);
    this.texture = new THREE.DataTexture(this.data, N, N, THREE.RGBAFormat, THREE.FloatType);
    this.texture.magFilter = this.texture.minFilter = THREE.NearestFilter;
    this.texture.generateMipmaps = false;
    this.texture.needsUpdate = true;
    this.habitat = new Uint8Array(N * N * 4);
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
      uGrassSeed: {value: FORMS.map(f => new THREE.Vector3(...f.seed))},
      uGrassSeedColor: {value: FORMS.map(f => new THREE.Vector3(...f.seedColor))},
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
        float cover = texture2D(uGrassHabitat, habitatUv).a * clearance;
        cover *= (1.0 - smoothstep(0.38, 0.78, length(slope))) * (1.0 - uSnow * 0.91);
        float appear = smoothstep(0.0, 0.12, cover - aBlade.w);
        float fade = appear * (1.0 - smoothstep(uTurfRange * 0.58, uTurfRange, d));

        // Each short leaf grows out from a slightly different point on the
        // crown. Vary its pitch and length so tufts overlap at ground level.
        float leaf = position.z;
        float ran = fract(aBlade.z * 7.31 + leaf * 0.618);
        float phase = nwHash(root * 2.81) * 6.283185 + leaf * 2.39996;
        vec2 dir = vec2(cos(phase), sin(phase)), side = vec2(-dir.y, dir.x);
        float t = position.y;
        float height = mix(0.115, 0.245, ran) * clamp(data.b, 0.60, 1.35) * fade;
        float spread = mix(0.059, 0.133, fract(ran * 5.51)) * fade;
        float width = mix(0.0043, 0.0076, ran) * fade;
        vec2 wind = normalize(uWind.xz + 0.0001) * uWind.y * 0.016 * uMovement;
        wind *= sin(uTime * 1.9 + dot(root, vec2(0.43, 0.31))) * fade;
        vec2 offset = dir * (0.016 * ran * fade + spread * t * t) + wind * t * t;
        offset += side * position.x * width;
        nwTurfPos = vec3(root.x + offset.x, data.r - 0.018 + dot(slope, offset) + height * t * (1.0 - 0.21 * t), root.y + offset.y);
        vec3 objectNormal = normalize(vec3(-slope.x + dir.x * 0.39 * t, 1.0, -slope.y + dir.y * 0.39 * t));
        vec3 leafColor = mix(uGrassColor * vec3(0.81, 0.91, 0.82), uGrassDry * vec3(0.71, 0.66, 0.47),
          clamp(data.a * 0.52 + ran * 0.24, 0.0, 1.0));
        vTurfColor = leafColor * mix(0.31, 0.94, smoothstep(0.0, 1.0, t)) * mix(0.79, 1.08, aBlade.z);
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
        uniform vec3 uGrassSeed[${FORMS.length}];
        uniform vec3 uGrassSeedColor[${FORMS.length}];
        varying vec3 vGColor; varying vec2 vBladeUV; varying vec3 vSeedHead;
        int nwGrassForm(vec3 habitat, float dry, vec2 root, float chance) {
          // A patch has a dominant form, with enough variation at its edges
          // to mix naturally with the adjacent patch.
          float shade = smoothstep(0.28, 0.78, habitat.x);
          float bank = habitat.y;
          float damp = max(max(shade, bank), (1.0 - dry) * 0.36);
          float poor = smoothstep(0.20, 0.72, dry) * (1.0 - damp);
          float group = nwNoise(root * 0.19 + vec2(4.3, 7.1)) * 0.65 + chance * 0.35;
          float form = habitat.z * 0.8 + chance * 0.2;
          if (group < damp * 0.83) {
            if (bank > mix(0.4, 0.77, form)) return 8;
            return form + shade * 0.26 > 0.62 ? 7 : 6;
          }
          int variant = int(min(2.0, floor(form * 3.0)));
          return (group > 1.0 - poor * 0.84 ? 0 : 3) + variant;
        }
        vec3 nwBladePos;`,
      fragmentHead: `varying vec3 vGColor; varying vec2 vBladeUV; varying vec3 vSeedHead;`,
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
          vec3 habitat = texture2D(uGrassHabitat, (g + 0.5) / uGrassParams.y).rgb;
          float slope = length(grad);
          float dens = data.g * (1.0 - smoothstep(0.42, 0.85, slope)) * (1.0 - 0.65 * uSnow);
          float thr = keep * dens * clearance;
          float vis = clamp((thr - aBlade.w) / max(0.1 * thr, 0.012), 0.0, 1.0);
          int form = nwGrassForm(habitat, data.a, root, rnd);
          vec4 shape = uGrassShape[form];
          vec3 seed = uGrassSeed[form];
          float t = position.y;
          float basal = step(1.5, position.z);
          float folded = step(0.5, position.z) * (1.0 - basal);
          float seedChance = seed.x * mix(1.0, 0.67, uSpring);
          float stalk = step(1.0 - seedChance, aBlade.z) * folded * (1.0 - smoothstep(7.0, 10.0, d));
          stalk *= 1.0 - max(uSnow, uBare);
          float head = smoothstep(0.66, 0.85, t) * (1.0 - smoothstep(0.91, 1.0, t));
          float H = shape.x * mix(0.52, 1.34, rnd) * data.b * sqrt(vis) * (1.0 - 0.8 * uSnow);
          H *= mix(1.0, seed.z, stalk);
          float shortLeaf = 1.0 - smoothstep(6.0, 9.0, d);
          H *= mix(1.0, mix(0.38, 0.69, rnd2) * shortLeaf, basal);
          float width = shape.y * pow(max(0.0, 1.0 - t), shape.w);
          float stemWidth = mix(0.0012, seed.y * 0.24, head);
          float W = mix(width, stemWidth, stalk) * mix(0.76, 1.26, rnd2) * step(0.001, vis);
          W *= mix(1.0, shortLeaf, basal);
          float ang = rnd2 * 6.2831 + basal * 2.40;
          vec2 dir = vec2(cos(ang), sin(ang));
          float turn = ang + folded * (1.0 - stalk) * (rnd - 0.5) * t * 2.0;
          vec2 sideV = vec2(-sin(turn), cos(turn));
          float gust = nwGust(root);
          vec2 wdir = normalize(uWind.xz + 1e-4);
          float wind = uWind.y * (0.2 + 0.9 * gust) * uMovement;
          float flutter = sin(uTime * (2.3 + rnd * 2.4) + root.x * 1.3 + root.y * 0.7) * (0.06 + 0.16 * wind);
          vec2 bend = dir * shape.z * mix(0.45, 1.15, rnd) * mix(1.0, 0.38, stalk) + wdir * (wind * 0.55 + flutter);
          bend += basal * dir * 0.77;
          vec2 away = root - uPlayer.xz; float pd = length(away);
          float push = (1.0 - smoothstep(0.2, 0.85, pd)) * step(abs(uPlayer.y - data.r), 2.5);
          bend += away / max(pd, 1e-3) * push * 1.6;
          float bl = min(length(bend), 1.6);
          vec3 p = vec3(root.x, data.r - 0.04, root.y);
          float crease = (1.0 - abs(position.x)) * folded * (1.0 - stalk) * W * 0.64;
          p.xz += dir * (basal * shortLeaf * 0.022 - crease) + bend * t * t * H + sideV * position.x * W;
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
          col = mix(col, uGrassSeedColor[form], stalk * smoothstep(0.61, 0.85, t));
          col = mix(col, vec3(0.88, 0.9, 0.95), uSnow * t * 0.6);
          vGColor = col * mix(0.38, 1.0, smoothstep(0.0, 0.62, t)) * (1.0 - 0.3 * uWet);
          vBladeUV = vec2(position.x, t);
          vSeedHead = vec3(stalk, clamp((seed.y - 0.031) * 16.0, 0.0, 1.0), rnd);
        }
        `], ['#include <begin_vertex>', 'vec3 transformed = nwBladePos;']],
      fragment: [
        // Blades carry a ground-like normal; never flip it for the back face.
        ['#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n normal = normalize(vNormal); nonPerturbedNormal = normal;'],
        ['#include <color_fragment>', `
          float across = abs(vBladeUV.x);
          float midrib = 1.0 - smoothstep(0.06, 0.30, across);
          vec2 bladePixel = fwidth(vBladeUV);
          diffuseColor.rgb = vGColor * (0.95 + midrib * 0.075);
          if (vSeedHead.x > 0.72 && vBladeUV.y > 0.73) {
            // Alternate small florets on each side of the stalk. Wider
            // panicles have more space between florets than tight spikes.
            float row = (vBladeUV.y - 0.73) * mix(34.0, 24.0, vSeedHead.y);
            float side = mod(floor(row), 2.0) * 2.0 - 1.0;
            float offset = mix(0.23, 0.48, vSeedHead.y) * side;
            float width = mix(0.62, 0.38, vSeedHead.y);
            float y = (fract(row) - 0.5) * 1.65;
            float floret = length(vec2((vBladeUV.x - offset) / width, y));
            float stem = mix(0.21, 0.10, vSeedHead.y);
            float aa = clamp((bladePixel.x / width + bladePixel.y * 48.0) * 0.3, 0.03, 0.32);
            float cover = max(1.0 - smoothstep(1.0 - aa, 1.0 + aa, floret),
                              1.0 - smoothstep(stem, stem + aa, across));
            if (cover < 0.32) discard;
            float shade = fract(floor(row) * 0.618 + vSeedHead.z);
            diffuseColor.rgb *= mix(0.75, 1.11, shade);
          }`],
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
    this.habitat[o] = Math.round(s.forest * 255);
    this.habitat[o + 1] = Math.round(bank * 255);
    this.habitat[o + 2] = Math.round(patch * 255);
    let dens = 0, turf = 0, len = 1;
    if (s.water === undefined) {
      const outcrop = s.rock * smoothstep(0.45, 0.75, 0.5 + 0.5 * w.nMisc.get(x / 23, z / 23));
      const wet = smoothstep(2.2, 0.0, s.waterEdge) * 0.8;
      const gap = smoothstep(0.35, 0.75, patch);
      const grassy = clamp(1 - s.forest * (0.95 - 0.55 * gap * (1 - s.conifer)), 0, 1);
      dens = grassy * (1 - clamp(outcrop * 0.7, 0, 1)) * (1 - wet * 0.85);
      dens = clamp(dens * (0.40 + 0.75 * smoothstep(0.19, 0.63, patch)), 0, 1);
      // Short turf fills between the tall stands. In a meadow, variations
      // in tall stems should read as cuts in height, not missing ground cover.
      turf = Math.pow(grassy, 1.6) * (1 - outcrop * 0.97) * (1 - wet * 0.95) * (0.84 + 0.16 * patch);
      if (s.waterEdge < 0.4) dens = turf = 0;
      len = (0.55 + 0.85 * s.open * (0.45 + s.moist) * (0.5 + patch)) * (1 - 0.35 * s.rock) * (1 - 0.3 * s.forest);
      len = clamp(len, 0.35, 1.7);
      if (s.waterEdge < 4) len *= 1.15;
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
          const long = r.variant === 8 || r.variant === 9;
          paint(r.x, r.z, r.sx * (long ? 1.7 : 1) + 0.14, r.sz + 0.14, r.rot);
        }
        for (const l of cell.logs) paint(l.x, l.z, l.length * 0.5 + 0.16, l.radius + 0.13, -l.rot, true);
        for (const c of cell.colliders) if (c.tree) paint(c.x, c.z, c.r, c.r, 0);
        for (const d of cell.landmarks || []) for (const f of d.cover || []) paint(f[0], f[1], f[2], f[3], f[4], f[5] === 1);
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
    return !this.pending;
  }

  setValid(w) { this.valid.set((w.i0 + 1) * TEXEL, (w.j0 + 1) * TEXEL, (w.i0 + N - 2) * TEXEL, (w.j0 + N - 2) * TEXEL); }

  heightAtTexel(x, z) {
    const I = Math.round(x / TEXEL), J = Math.round(z / TEXEL);
    return this.data[((((J % N) + N) % N) * N + (((I % N) + N) % N)) * 4];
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
    for (const r of this.batches) { this.scene.remove(r.mesh); r.geo.dispose(); }
    this.turf.mesh.material.dispose();
    this.material.dispose(); this.texture.dispose(); this.habitatTexture.dispose(); this.coverTexture.dispose();
  }
}
