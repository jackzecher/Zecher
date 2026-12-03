// Rocks, fallen logs and ground plants, drawn as instanced meshes from the
// scatter cells around the walker, with dithered distance fades.
import * as THREE from 'three';
import {Rng} from '../core/random.js';
import {Noise2D} from '../core/noise.js';
import {GLSL_SURFACE_RELIEF, patch} from './shared.js';
import {scanGeometry} from './tree-scan.js';
import {InstanceBatches} from './instance-batches.js';
import {FLOWER, PLANT} from '../world/scatter.js';
import {brackenGeometry, fernCanopyGeometry, flowerGeometry, fungusGeometry, ivyGeometry, ivyVineGeometry, IVY_SEGMENT_LENGTH, lilyPadGeometry,
  reedGeometry, woodlandGrassGeometry, woodSedgeGeometry, woodSorrelGeometry} from './plant-geometry.js';

const V3 = THREE.Vector3;
export const RANGES = {rock: [150, 175], log: [120, 140], plant: [48, 60], reed: [70, 85], lily: [80, 95], flower: [40, 50], mushroom: [30, 38]};

const FADE_OUT = `if (uBake < 0.5) {
  float d = length(vInstPos - cameraPosition);
  if (nwBayer(gl_FragCoord.xy) >= 1.0 - smoothstep(uFade.x, uFade.y, d)) discard;
}`;

// ------------------------------------------------------------------ geometry
function mergeByPosition(geo) {
  const pos = geo.getAttribute('position');
  const map = new Map(), verts = [], idx = [];
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const k = Math.round(x * 1e4) + ',' + Math.round(y * 1e4) + ',' + Math.round(z * 1e4);
    let v = map.get(k);
    if (v === undefined) { v = verts.length / 3; map.set(k, v); verts.push(x, y, z); }
    idx.push(v);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
  g.setIndex(idx);
  return g;
}

export function rockGeometry(variant) {
  const rng = new Rng(4000 + variant * 977);
  const noise = new Noise2D(4100 + variant);
  const base = mergeByPosition(new THREE.IcosahedronGeometry(1, variant >= 10 ? 3 : 3));
  const pos = base.getAttribute('position');
  const family = variant >= 10 ? 'standing' : variant < 3 ? 'round' : variant < 6 ? 'angular' : variant < 8 ? 'slab' : 'long';
  const planes = [];
  const cuts = {round: 2, angular: 7, slab: 5, long: 5, standing: 6}[family];
  for (let k = 0; k < cuts; k++) {
    const n = new V3(rng.range(-1, 1), rng.range(-0.6, 1), rng.range(-1, 1)).normalize();
    planes.push({n, d: rng.range(0.62, 0.9)});
  }
  if (family === 'slab' || family === 'standing') planes.push({n: new V3(0, -1, 0), d: 0.35});
  const v = new V3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i);
    const n = v.clone().normalize();
    let r = 1 + 0.16 * noise.get(n.x * 1.7 + n.y, n.z * 1.7 - n.y) + 0.06 * noise.get(n.x * 5 + 3, n.z * 5 + n.y * 4);
    v.copy(n).multiplyScalar(r);
    for (const p of planes) { const dd = v.dot(p.n); if (dd > p.d) v.addScaledVector(p.n, p.d - dd); }
    if (family === 'long') v.x *= 1.7;
    if (family === 'slab') v.y *= 0.55;
    if (family === 'standing') { v.y = v.y * 1.0; v.z *= 0.55; }
    pos.setXYZ(i, v.x, v.y, v.z);
  }
  base.computeVertexNormals();
  base.computeBoundingSphere();
  return base;
}

function wallStoneGeometry(variant) {
  const rng = new Rng(7750 + 273 * variant);
  const corners = [[-0.74, -1], [0.71, -1], [1, -0.71], [1, 0.66],
    [0.76, 1], [-0.68, 1], [-1, 0.76], [-1, -0.67]];
  const fracture = rng.range(-0.23, 0.24), taper = rng.range(-0.23, 0.25);
  const outline = corners.map(([x, z]) => [x + fracture * z + rng.range(-0.15, 0.15),
    z * (1 + taper * x) + rng.range(-0.16, 0.16)]);
  const positions = [], indices = [];
  const rings = [[-1, 0.83], [-0.66, 1], [rng.range(0.08, 0.34), 0.93], [0.71, 1], [1, rng.range(0.67, 0.90)]];
  const bedding = rng.range(-0.38, 0.41);
  for (const [height, inset] of rings) {
    for (const [x, z] of outline) {
      positions.push(x * inset + 0.077 * height + rng.range(-0.060, 0.060),
        height + x * bedding + rng.range(-0.15, 0.15), z * inset + rng.range(-0.098, 0.098));
    }
  }
  for (let row = 0; row < rings.length - 1; row++) for (let i = 0; i < corners.length; i++) {
    const a = row * corners.length + i;
    const b = row * corners.length + (i + 1) % corners.length;
    indices.push(a, a + corners.length, b, b, a + corners.length, b + corners.length);
  }
  const top = (rings.length - 1) * corners.length;
  for (let i = 1; i < corners.length - 1; i++) indices.push(0, i, i + 1, top, top + i + 1, top + i);
  const surface = new THREE.BufferGeometry();
  surface.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  surface.setIndex(indices);
  const stone = surface.toNonIndexed();
  stone.computeVertexNormals();
  stone.computeBoundingSphere();
  return stone;
}

export function logGeometry(variant) {
  // Unit log along +x from -0.5 to 0.5, radius 1; scaled per instance.
  const rng = new Rng(5000 + variant * 313);
  const noise = new Noise2D(5100 + variant);
  const small = variant >= 4;
  const sides = small ? 7 : 12, segs = small ? 7 : 14;
  const pos = [], nor = [], idx = [], cap = [];
  const bend = rng.range(-0.04, 0.04), broken = variant === 1 || variant === 3 || variant === 4;
  const crook = small ? rng.range(-1.15, 1.15) : 0;
  const taperAt = t => small ? 1 - (variant === 6 ? 0.9 : 0.62) * t : 1 - 0.22 * t;
  for (let i = 0; i <= segs; i++) {
    const t = i / segs, x = t - 0.5;
    const taper = taperAt(t);
    for (let k = 0; k <= sides; k++) {
      const a = k / sides * Math.PI * 2;
      let r = taper * (1 + 0.07 * noise.get(t * 6, a * 1.3) + 0.03 * noise.get(t * 30, a * 4));
      if (broken && i === segs) r *= 0.85;
      const y = Math.cos(a) * r, z = Math.sin(a) * r;
      pos.push(x, y + bend * Math.sin(t * Math.PI) * 4, z + crook * Math.sin(t * Math.PI));
      nor.push(0, Math.cos(a), Math.sin(a));
      cap.push(0);
    }
  }
  const ring = sides + 1;
  for (let i = 0; i < segs; i++) for (let k = 0; k < sides; k++) {
    const a = i * ring + k, b = a + ring;
    if (small) idx.push(a, a + 1, b, a + 1, b + 1, b);
    else idx.push(a, b, a + 1, a + 1, b, b + 1);
  }
  // End caps (jagged when broken).
  for (const end of [0, 1]) {
    const center = pos.length / 3;
    const x = end ? 0.5 : -0.5;
    const taper = small ? taperAt(end) : end ? 0.78 : 1;
    pos.push(x + (end && broken ? 0.03 : 0), 0, 0); nor.push(end ? 1 : -1, 0, 0); cap.push(1);
    for (let k = 0; k <= sides; k++) {
      const a = k / sides * Math.PI * 2;
      const jag = end && broken ? rng.range(-0.05, 0.08) : 0;
      pos.push(x + jag, Math.cos(a) * taper, Math.sin(a) * taper); nor.push(end ? 1 : -1, 0, 0); cap.push(1);
    }
    for (let k = 0; k < sides; k++) {
      if (end) idx.push(center, center + 1 + k, center + 2 + k); else idx.push(center, center + 2 + k, center + 1 + k);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('aCap', new THREE.Float32BufferAttribute(cap, 1));
  g.setIndex(idx);
  if (small) g.computeVertexNormals();
  g.computeBoundingSphere();
  return g;
}

function fernGeometry(variant, scale) {
  const geometry = scanGeometry('fern-' + variant, false, false).scale(scale, scale, scale);
  const position = geometry.getAttribute('position');
  const wind = Float32Array.from({length: position.count}, (_, i) =>
    THREE.MathUtils.smoothstep(position.getY(i), 0.04, 0.50));
  geometry.setAttribute('aH', new THREE.BufferAttribute(wind, 1));
  return geometry;
}

// ------------------------------------------------------------------ system
export class PropSystem {
  constructor(scene, textures) {
    this.scene = scene; this.textures = textures;
    this.group = new THREE.Group(); this.group.name = 'props'; scene.add(this.group);
    this.pools = [];
    this.build();
  }

  pool(geometry, material, capacity, {shadow = true, receive = true} = {}) {
    const pool = new InstanceBatches(this.group, geometry, material, 'aProp', 16, capacity);
    pool.castShadow = shadow;
    pool.receiveShadow = receive;
    pool.sways = geometry.hasAttribute('aH');
    this.pools.push(pool);
    return pool;
  }

  build() {
    const t = this.textures;
    const fadeU = r => ({uFade: {value: new THREE.Vector2(r[0], r[1])}});
    const vertexHead = `attribute vec4 aProp; varying vec4 vProp; varying vec3 vInstPos; varying vec3 vWorldN; varying vec3 vWorldP; varying vec3 vLocal;`;
    const fragmentHead = `uniform vec2 uFade; varying vec4 vProp; varying vec3 vInstPos; varying vec3 vWorldN; varying vec3 vWorldP; varying vec3 vLocal;`;
    const baseVertex = `#include <begin_vertex>
      vProp = aProp; vInstPos = instanceMatrix[3].xyz; vLocal = position;
      { mat3 im = mat3(instanceMatrix); vec3 n = objectNormal / vec3(dot(im[0], im[0]), dot(im[1], im[1]), dot(im[2], im[2])); vWorldN = normalize(im * n);
        vWorldP = (instanceMatrix * vec4(position, 1.0)).xyz; }`;

    // Project color, relief and normals along the same three axes so a
    // fissure stays aligned when a rock bends between faces.
    const rockMat = new THREE.MeshStandardMaterial({roughness: 0.88});
    patch(rockMat, {key: 'rock', uniforms: {...fadeU(RANGES.rock), tStone: {value: t.stone},
        tStoneNormal: {value: t.stoneN}, tStoneHeight: {value: t.stoneHeight}, tMoss: {value: t.litter}},
      vertexHead, fragmentHead: fragmentHead + `
        uniform sampler2D tStone; uniform sampler2D tStoneNormal;
        uniform sampler2D tStoneHeight; uniform sampler2D tMoss;
        ${GLSL_SURFACE_RELIEF}`,
      vertex: [['#include <begin_vertex>', baseVertex]],
      fragment: [['#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n' + FADE_OUT],
        ['#include <map_fragment>', `
        vec3 stoneN = normalize(vWorldN);
        vec3 an = pow(abs(stoneN), vec3(4.0)); an /= (an.x + an.y + an.z);
        vec3 stoneUV = vWorldP / 2.6 + vProp.z * vec3(1.43, 2.13, 3.29);
        vec3 stoneDx = dFdx(stoneUV), stoneDy = dFdy(stoneUV);
        vec3 eye = normalize(cameraPosition - vWorldP);
        float nearStone = 1.0 - smoothstep(5.5, 9.0, length(vViewPosition));
        vec2 uvX = nwReliefUv(tStoneHeight, stoneUV.zy, stoneDx.zy, stoneDy.zy,
          vec3(eye.zy, eye.x * sign(stoneN.x)), vec2(0.037 * nearStone * smoothstep(0.56, 0.83, an.x)));
        vec2 uvY = nwReliefUv(tStoneHeight, stoneUV.xz, stoneDx.xz, stoneDy.xz,
          vec3(eye.xz, eye.y * sign(stoneN.y)), vec2(0.037 * nearStone * smoothstep(0.56, 0.83, an.y)));
        vec2 uvZ = nwReliefUv(tStoneHeight, stoneUV.xy, stoneDx.xy, stoneDy.xy,
          vec3(eye.xy, eye.z * sign(stoneN.z)), vec2(0.037 * nearStone * smoothstep(0.56, 0.83, an.z)));
        vec3 sc = textureGrad(tStone, uvX, stoneDx.zy, stoneDy.zy).rgb * an.x
                + textureGrad(tStone, uvY, stoneDx.xz, stoneDy.xz).rgb * an.y
                + textureGrad(tStone, uvZ, stoneDx.xy, stoneDy.xy).rgb * an.z;
        sc *= 0.75 + 0.5 * vProp.y;
        float top = smoothstep(0.15, 0.75, vWorldN.y + 0.3 * (nwNoise(vWorldP.xz * 1.7) - 0.5));
        float moss = vProp.x * top * smoothstep(0.25, 0.6, nwNoise(vWorldP.xz * 0.9 + vProp.z * 9.0) + 0.25);
        float mossGrain = texture2D(tMoss, vWorldP.xz * 0.72).g;
        vec3 mossC = mix(vec3(0.065, 0.115, 0.034), vec3(0.17, 0.24, 0.068), nwNoise(vWorldP.xz * 6.0)) * (0.57 + 1.1 * mossGrain);
        float mossCover = moss * smoothstep(0.19, 0.72, moss + 0.46 * nwNoise(vWorldP.xz * 16.0));
        sc = mix(sc, mossC, mossCover);
        // Crusty lichen: many small soft-edged flecks, not big spots.
        float ln = nwNoise(vWorldP.xy * 11.0 + vWorldP.z * 3.0) * 0.6 + nwNoise(vWorldP.zy * 27.0 + 5.0) * 0.4;
        float lichen = smoothstep(0.64, 0.74, ln) * (1.0 - moss);
        sc = mix(sc, vec3(0.5, 0.52, 0.4), lichen * 0.3);
        sc = mix(sc, vec3(0.92, 0.94, 1.0), uSnow * smoothstep(0.5, 0.8, vWorldN.y));
        sc *= 1.0 - 0.35 * uWet;
        diffuseColor.rgb = sc;`],
        ['#include <roughnessmap_fragment>', 'float roughnessFactor = mix(0.89, 0.46, uWet * (1.0 - mossCover * 0.72)) - 0.09 * (1.0 - clamp(dot(sc, vec3(0.33)), 0.0, 1.0));'],
        ['#include <normal_fragment_maps>', `
          float showGrain = 1.0 - smoothstep(16.0, 32.0, length(vViewPosition));
          if (showGrain > 0.0) {
            vec2 nx = textureGrad(tStoneNormal, uvX, stoneDx.zy, stoneDy.zy).xy * 2.0 - 1.0;
            vec2 ny = textureGrad(tStoneNormal, uvY, stoneDx.xz, stoneDy.xz).xy * 2.0 - 1.0;
            vec2 nz = textureGrad(tStoneNormal, uvZ, stoneDx.xy, stoneDy.xy).xy * 2.0 - 1.0;
            vec3 grain = an.x * vec3(0.0, nx.y, nx.x) + an.y * vec3(ny.x, 0.0, ny.y) + an.z * vec3(nz, 0.0);
            grain -= dot(grain, stoneN) * stoneN;
            float detail = mix(0.95, 1.55, nearStone) * showGrain * (1.0 - mossCover * 0.65) * (1.0 - 0.8 * uSnow);
            normal = normalize(normal + mat3(viewMatrix) * grain * detail);
          }`]]});
    const scannedSurface = (scan, label, range) => {
      const material = new THREE.MeshStandardMaterial({
        map: scan.color, normalMap: scan.normal, roughnessMap: scan.rough ?? scan.arm,
        aoMap: scan.arm ?? null, aoMapIntensity: 0.88, roughness: 0.92,
        normalScale: new THREE.Vector2(0.92, 0.92),
      });
      patch(material, {key: 'scanned-prop:' + label, uniforms: fadeU(range), vertexHead, fragmentHead,
        vertex: [['#include <begin_vertex>', baseVertex]],
        fragment: [['#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n' + FADE_OUT],
          ['#include <color_fragment>', `#include <color_fragment>
            float wetStone = max(uWet, vProp.w);
            float weather = nwNoise(vWorldP.xz * 0.57 + vProp.z * 8.0);
            vec3 subtle = mix(vec3(0.79, 0.80, 0.73), vec3(1.16, 1.12, 1.09), weather);
            diffuseColor.rgb *= subtle * (1.0 - wetStone * 0.35);
            float snow = uSnow * smoothstep(0.44, 0.88, vWorldN.y) * (1.0 - vProp.w);
            diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.86, 0.91, 0.94), snow * 0.79);`],
          ['#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
            roughnessFactor = mix(roughnessFactor, 0.31, wetStone * 0.62);`]]});
      return material;
    };
    const stoneScan = scannedSurface(t.stoneScan, 'stone', RANGES.rock);
    this.rocks = [];
    this.rockFar = [];
    this.gravel = [];
    for (let v = 0; v < 12; v++) {
      const stem = 'stone-scan-' + (v % 6);
      this.rocks.push(v < 10 ? this.pool(scanGeometry(stem + '-near', false, false), stoneScan, 36) : this.pool(rockGeometry(v), rockMat, 12));
      this.rockFar.push(v < 10 ? this.pool(scanGeometry(stem + '-far', false, false), stoneScan, 96) : this.rocks[v]);
      if (v < 6) this.gravel.push(this.pool(scanGeometry(stem + '-gravel', false, false), stoneScan, 96, {shadow: false}));
    }
    this.wallStones = Array.from({length: 8}, (_, v) => this.pool(wallStoneGeometry(v), rockMat, 28));

    // Logs: bark wrapped by shader UVs, cut wood on the ends, moss on top.
    const logMat = new THREE.MeshStandardMaterial({map: t.bark, normalMap: t.barkN, roughness: 0.92});
    patch(logMat, {key: 'log', uniforms: Object.assign(fadeU(RANGES.log), {tBark: {value: t.bark}, tMoss: {value: t.litter}}),
      vertexHead: vertexHead + 'attribute float aCap; varying float vCap; varying vec2 vBarkUv;', fragmentHead: fragmentHead + 'uniform sampler2D tBark; uniform sampler2D tMoss; varying float vCap; varying vec2 vBarkUv;',
      vertex: [['#include <begin_vertex>', baseVertex + `
        vCap = aCap;
        { float L = length(instanceMatrix[0].xyz), R = length(instanceMatrix[1].xyz);
          vBarkUv = vec2(atan(position.z, position.y) / 6.2831 * max(1.0, floor(6.28 * R / 0.5)), position.x * L / 1.3); }`]],
      fragment: [['#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n' + FADE_OUT],
        ['#include <map_fragment>', `
        vec3 bc = texture2D(tBark, vBarkUv).rgb * mix(vec3(0.85, 0.8, 0.75), vec3(0.64, 0.52, 0.4), vProp.w);
        float rr = length(vLocal.yz);
        vec3 wood = mix(vec3(0.52, 0.4, 0.27), vec3(0.38, 0.27, 0.17), smoothstep(0.4, 0.6, fract(rr * 9.0 + nwNoise(vLocal.yz * 6.0) * 0.4)));
        wood = mix(wood, vec3(0.2, 0.15, 0.1), smoothstep(0.75, 1.0, rr));
        vec3 c = mix(bc, wood, vCap);
        float moss = vProp.x * smoothstep(-0.1, 0.6, vWorldN.y) * (1.0 - vCap) * smoothstep(0.2, 0.6, nwNoise(vWorldP.xz * 1.3) + 0.3);
        c = mix(c, vec3(0.14, 0.22, 0.05) * (0.7 + 0.6 * texture2D(tMoss, vWorldP.xz).g), moss);
        c = mix(c, vec3(0.92, 0.94, 1.0), uSnow * smoothstep(0.5, 0.85, vWorldN.y));
        c *= 1.0 - 0.3 * uWet;
        diffuseColor.rgb = c;`],
        ['#include <normal_fragment_maps>', '']]});
    this.logs = [];
    this.logFar = [];
    const woodScan = t.deadwood.map((scan, i) => scannedSurface(scan, 'deadwood-' + i, RANGES.log));
    const rootScan = scannedSurface(t.rootScan, 'roots', [18, 32]);
    for (let v = 0; v < 10; v++) {
      if (v < 4) {
        const stem = 'log-scan-' + (v % 2);
        this.logs.push(this.pool(scanGeometry(stem + '-near', false, false), woodScan[v % 2], 12));
        this.logFar.push(this.pool(scanGeometry(stem + '-far', false, false), woodScan[v % 2], 24));
      } else {
        const root = v >= 7;
        const geometry = root ? scanGeometry('root-scan-' + (v - 7) + '-near', false, false) : logGeometry(v);
        this.logs.push(this.pool(geometry, root ? rootScan : logMat, 32, {shadow: root}));
        this.logFar.push(this.logs[v]);
      }
    }

    // Ground plants share a foliage-style material with wind sway.
    const plantMat = (map, key, range, colorCode, normalMap = null, leafDetail = false) => {
      const m = new THREE.MeshStandardMaterial({map, normalMap, normalScale: new THREE.Vector2(0.72, 0.72),
        vertexColors: !map, alphaTest: map ? 0.45 : 0, side: THREE.DoubleSide, roughness: 0.8});
      m.alphaToCoverage = !!t.msaa;
      const leafVarying = leafDetail ? ' varying vec3 vLeaf;' : '';
      patch(m, {key: 'plant:' + key, uniforms: fadeU(range),
        vertexHead: vertexHead + 'attribute float aH;' + (leafDetail ? 'attribute vec3 aLeaf;' : '') + leafVarying,
        fragmentHead: fragmentHead + leafVarying,
        vertex: [['#include <begin_vertex>', baseVertex + (leafDetail ? '\n vLeaf = aLeaf;' : '') + `
          { vec3 ip = instanceMatrix[3].xyz;
            float g = nwGust(ip.xz);
            float s = uWind.y * (0.3 + 0.9 * g) * uMovement;
            vec3 wd = vec3(uWind.x, 0.0, uWind.z);
            vec3 wl = transpose(mat3(instanceMatrix)) * wd / max(dot(instanceMatrix[0].xyz, instanceMatrix[0].xyz), 1e-4);
            float sway = sin(uTime * 2.1 + ip.x * 0.7 + ip.z * 0.5 + aProp.w * 6.28) * 0.5 + 0.6;
            // Plants lean away from the walker as they brush past.
            vec3 away = ip - uPlayer; float pd = length(away.xz);
            vec3 push = vec3(0.0);
            if (pd < 1.2) push = normalize(vec3(away.x, 0.0, away.z) + 1e-4) * (1.0 - pd / 1.2) * 0.35;
            vec3 pl = transpose(mat3(instanceMatrix)) * push / max(dot(instanceMatrix[0].xyz, instanceMatrix[0].xyz), 1e-4);
            transformed += (wl * s * 0.12 * sway + pl) * aH * aH; }`]],
        fragment: [['#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n' + FADE_OUT],
          ['#include <map_fragment>', '#include <map_fragment>\n' + colorCode],
          ['#include <lights_fragment_end>', '#include <lights_fragment_end>\n reflectedLight.directDiffuse += uLightColor * diffuseColor.rgb * 0.12 * pow(max(dot(normalize(vViewPosition), (viewMatrix * vec4(uLightDir, 0.0)).xyz), 0.0), 2.0);']]});
      return m;
    };
    this.plants = {};
    const fernMaterial = plantMat(t.fern, 'fern-clumps', RANGES.plant, `
      diffuseColor.rgb *= vec3(0.90, 0.97, 0.89) * (0.84 + 0.28 * vProp.x);
      float oldFrond = uAutumn * smoothstep(0.1, 0.8, vProp.x) * 0.70 + uBare * 0.60;
      diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(1.20, 0.71, 0.36), min(1.0, oldFrond));
      diffuseColor.rgb *= mix(0.74, 1.0, smoothstep(0.02, 0.19, vLocal.y)) * (1.0 - 0.20 * uWet);`, t.fernNormal);
    const livingFern = plantMat(null, 'fern-pinnae', RANGES.plant, `
      float old = uAutumn * (0.24 + 0.53 * vProp.x) + uBare * 0.48;
      float edge = abs(vLeaf.x);
      float midrib = exp(-41.0 * edge);
      float demarcation = 1.0 - smoothstep(0.06, 0.19, abs(sin(vLeaf.y * 43.0 - edge * 2.4)));
      float vein = midrib * 0.33 + demarcation * (1.0 - smoothstep(0.06, 1.0, edge)) * 0.18;
      float chlorophyll = nwNoise(vLocal.xz * 61.0 + vLocal.y * vec2(28.0, 61.0));
      float faded = smoothstep(0.62, 0.88, chlorophyll + vLeaf.y * 0.12);
      diffuseColor.rgb *= mix(0.67, 1.0, smoothstep(0.03, 0.43, vLocal.y)) * (0.90 + 0.15 * vProp.x);
      diffuseColor.rgb *= mix(vec3(1.0), vec3(0.85 + vein + 0.25 * chlorophyll), vLeaf.z);
      diffuseColor.rgb *= mix(vec3(1.0), vec3(1.09, 0.94, 0.70), faded * vLeaf.z * 0.78);
      diffuseColor.rgb *= mix(vec3(1.0), vec3(1.31, 0.79, 0.52), min(1.0, old));
    `, null, true);
    this.plants[PLANT.fern] = [['a', 1.50], ['b', 1.42], ['c', 1.45], ['d', 1.53]].map(([variant, scale], i) => ({
      near: this.pool(fernCanopyGeometry(i), livingFern, 24, {shadow: true}),
      far: this.pool(fernGeometry(variant + '-far', scale), fernMaterial, 64, {shadow: false}),
    }));
    const brackenMaterial = plantMat(null, 'bracken', RANGES.plant, `
      float dry = max(uAutumn * (0.45 + vProp.x * 0.46), uBare * 0.89);
      diffuseColor.rgb *= (0.84 + 0.29 * vProp.x) * (1.0 - 0.18 * uWet);
      diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(1.52, 0.61, 0.29), dry);`);
    this.plants[PLANT.bracken] = [0, 1, 2].map(variant => ({
      near: this.pool(brackenGeometry(variant), brackenMaterial, 24, {shadow: false}),
      far: this.pool(brackenGeometry(variant, false), brackenMaterial, 48, {shadow: false}),
    }));
    this.plants[PLANT.reed] = this.pool(reedGeometry(),
      plantMat(null, 'reed', RANGES.reed, `diffuseColor.rgb *= mix(1.0, 0.72, uBare * 0.65);`), 128, {shadow: false});
    this.plants[PLANT.ivy] = this.pool(ivyGeometry(),
      plantMat(null, 'ivy', RANGES.plant, `diffuseColor.rgb *= (0.84 + 0.30 * vProp.x) * (1.0 - 0.23 * uWet);`), 16, {shadow: false});
    this.plants[PLANT.vine] = this.pool(ivyVineGeometry(),
      plantMat(null, 'ivy-vine', RANGES.plant, `diffuseColor.rgb *= (0.80 + 0.25 * vProp.x) * (1.0 - 0.23 * uWet);`), 64);
    const sorrelMat = plantMat(null, 'sorrel', RANGES.plant, `
      float midrib = exp(-34.0 * abs(vLeaf.x)) * (1.0 - 0.63 * vLeaf.y);
      float grain = nwNoise(vLocal.xz * 123.0 + vLocal.y * 97.0);
      diffuseColor.rgb *= (0.81 + 0.32 * vProp.x) * (1.0 - 0.20 * uWet);
      diffuseColor.rgb *= 1.0 + (midrib * 0.12 + grain * 0.17 - 0.085) * vLeaf.z;
    `, null, true);
    this.plants[PLANT.sorrel] = [0, 1, 2].map(variant => ({
      near: this.pool(woodSorrelGeometry(variant), sorrelMat, 16, {shadow: false}),
      far: this.pool(woodSorrelGeometry(variant, false), sorrelMat, 48, {shadow: false}),
    }));
    this.plants[PLANT.sedge] = this.pool(woodSedgeGeometry(),
      plantMat(null, 'sedge', RANGES.plant, `diffuseColor.rgb *= mix(vec3(0.94, 1.0, 0.85), vec3(1.18, 0.95, 0.61), uBare * 0.65);`), 16, {shadow: false});
    const woodlandGrass = plantMat(null, 'woodland-grass', RANGES.plant, `
      diffuseColor.rgb *= mix(vec3(0.93, 1.0, 0.90), vec3(1.24, 0.98, 0.62), uBare * 0.73) * (0.85 + 0.31 * vProp.x);`);
    this.plants[PLANT.woodlandGrass] = [0, 1, 2].map(variant => ({
      near: this.pool(woodlandGrassGeometry(variant), woodlandGrass, 24, {shadow: false}),
      far: this.pool(woodlandGrassGeometry(variant, false), woodlandGrass, 64, {shadow: false}),
    }));
    const flowerMat = plantMat(null, 'flower', RANGES.flower, `diffuseColor.rgb *= 0.89 + 0.21 * vProp.x;`);
    this.flowers = Object.values(FLOWER).map(kind => this.pool(flowerGeometry(kind), flowerMat, 48, {shadow: false}));
    const mushMat = new THREE.MeshStandardMaterial({vertexColors: true, roughness: 0.76, side: THREE.DoubleSide});
    patch(mushMat, {key: 'fungi', uniforms: fadeU(RANGES.mushroom), vertexHead, fragmentHead,
      vertex: [['#include <begin_vertex>', baseVertex]],
      fragment: [['#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n' + FADE_OUT],
        ['#include <color_fragment>', `#include <color_fragment>
          float stripe = nwNoise(vLocal.xz * 176.0 + vec2(vLocal.y * 41.0));
          diffuseColor.rgb *= (0.83 + 0.21 * vProp.x + stripe * 0.13) * (1.0 - 0.19 * uWet);`],
        ['#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n roughnessFactor -= uWet * 0.34;']]});
    this.mushrooms = [0, 1, 2].map(kind => this.pool(fungusGeometry(kind), mushMat, 32, {shadow: true}));
    const lilyMat = new THREE.MeshStandardMaterial({vertexColors: true, roughness: 0.49, side: THREE.DoubleSide});
    patch(lilyMat, {key: 'lily-pad', uniforms: fadeU(RANGES.lily), vertexHead, fragmentHead,
      vertex: [['#include <begin_vertex>', baseVertex + '\n transformed.y += sin(uTime * 0.95 + aProp.w * 9.0) * 0.005;']],
      fragment: [['#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n' + FADE_OUT],
        ['#include <color_fragment>', `#include <color_fragment>
          float spots = nwNoise(vLocal.xz * 59.0 + vProp.x * 5.3);
          float age = smoothstep(0.76, 0.96, spots + length(vLocal.xz) * 0.6 + uAutumn * 0.40);
          float leaf = 1.0 - smoothstep(0.025, 0.068, vLocal.y);
          diffuseColor.rgb *= (0.88 + 0.21 * vProp.x) * (1.0 - 0.13 * leaf * spots);
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.145, 0.112, 0.048), age * leaf * 0.55);`]]});
    this.lilies = [0, 1, 2, 3].map(kind => this.pool(lilyPadGeometry(kind), lilyMat, 64, {shadow: false}));
    this.liliesFar = [0, 1, 2, 3].map(kind => this.pool(lilyPadGeometry(kind, false, true), lilyMat, 96, {shadow: false}));
    this.lilyBloom = this.pool(lilyPadGeometry(2, true), lilyMat, 24, {shadow: false});
  }

  update(cells, cx, cz) {
    for (const p of this.pools) p.begin();
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), s = new V3(), pv = new V3();
    const basis = new THREE.Matrix4(), up = new V3(), right = new V3(), outward = new V3();
    const put = (pool, x, y, z, rx, ry, rz, sx, sy, sz, a, b, c, d, axis) => {
      // The plant shader applies wind and player push through the instance
      // transform twice. Vines can have a different scale along their stem.
      const padding = pool.sways ? 0.58 * Math.max(sx * sx, sy * sy, sz * sz) / Math.max(1e-4, sx * sx) : 0.01;
      const tile = pool.acquire(x, z, padding);
      const n = tile.count++;
      if (axis) {
        up.fromArray(axis).normalize();
        outward.set(Math.sin(ry), 0, Math.cos(ry));
        right.crossVectors(up, outward).normalize();
        outward.crossVectors(right, up);
        q.setFromRotationMatrix(basis.makeBasis(right, up, outward));
      } else {
        q.setFromEuler(e.set(rx, ry, rz));
      }
      pv.set(x, y, z); s.set(sx, sy, sz);
      m.compose(pv, q, s); m.toArray(tile.matrices, n * 16);
      const at = tile.data, o = n * 4;
      at[o] = a; at[o + 1] = b; at[o + 2] = c; at[o + 3] = d;
    };
    for (const cell of cells) {
      const ccx = (cell.cx + 0.5) * 32, ccz = (cell.cz + 0.5) * 32;
      const cd = Math.hypot(ccx - cx, ccz - cz);
      if (cd < RANGES.rock[1] + 24) for (const r of cell.rocks) {
        const d = Math.hypot(r.x - cx, r.z - cz);
        if (d > (r.pebble ? 25 : RANGES.rock[1] + 4)) continue;
        const pool = r.wall ? this.wallStones[r.variant] : r.pebble ? this.gravel[r.variant % this.gravel.length]
          : (d < 18 + r.sx * 1.8 ? this.rocks : this.rockFar)[r.variant];
        put(pool, r.x, r.y, r.z, r.tilt, r.rot, r.tilt * 0.7, r.sx, r.sy, r.sz, r.moss,
          0.5 + 0.5 * Math.sin(r.x * 3.1 + r.z), (r.x * 0.37 + r.z * 0.11) % 1, r.wet || 0);
      }
      if (cd < RANGES.log[1] + 24) for (const l of cell.logs) {
        const d = Math.hypot(l.x - cx, l.z - cz);
        if (d > (l.variant < 4 ? RANGES.log[1] + 4 : 32)) continue;
        const pool = (d < 16 + l.length * 0.44 ? this.logs : this.logFar)[l.variant];
        const wear = l.variant >= 4 && l.variant < 7 ? 1 : l.giant ? 0.41 : 0.09;
        put(pool, l.x, l.y, l.z, 0, -l.rot, l.pitch, l.length, l.radius, l.radius, l.moss, 0, l.variant * 0.23, wear);
      }
      if (cd < RANGES.lily[1] + 24) for (const p of cell.plants) {
        const d = Math.hypot(p.x - cx, p.z - cz);
        const model = this.plants[p.type];
        let pool = model;
        if (Array.isArray(model)) pool = model[Math.floor(p.hue * model.length)][d < 13 ? 'near' : 'far'];
        if (p.type === PLANT.flower) pool = this.flowers[p.kind];
        if (p.type === PLANT.mushroom) pool = this.mushrooms[p.kind || 0];
        if (p.type === PLANT.lily) {
          const pads = d < 12 ? this.lilies : this.liliesFar;
          pool = p.kind && d < 17 ? this.lilyBloom : pads[Math.floor(p.hue * pads.length)];
        }
        if (!pool) continue;
        const range = p.type === PLANT.reed ? RANGES.reed : p.type === PLANT.lily ? RANGES.lily : p.type === PLANT.flower ? RANGES.flower : p.type === PLANT.mushroom ? RANGES.mushroom : RANGES.plant;
        if (d > range[1] + 4) continue;
        const heightScale = p.type === PLANT.vine ? p.length / IVY_SEGMENT_LENGTH : p.scale;
        put(pool, p.x, p.y, p.z, 0, p.rot, 0, p.scale, heightScale, p.scale, p.hue, p.kind || 0, 0, p.hue, p.direction);
      }
    }
    for (const p of this.pools) p.finish();
  }

  dispose() {
    for (const p of this.pools) p.dispose();
    this.scene.remove(this.group);
  }
}
