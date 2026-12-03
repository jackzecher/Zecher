// Rocks, fallen logs and ground plants, drawn as instanced meshes from the
// scatter cells around the walker, with dithered distance fades.
import * as THREE from 'three';
import {Rng} from '../core/random.js';
import {Noise2D} from '../core/noise.js';
import {patch} from './shared.js';
import {ATLAS_COLS, ATLAS_ROWS, CELL as ACELL} from './foliage-atlas.js';
import {PLANT} from '../world/scatter.js';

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

export function logGeometry(variant) {
  // Unit log along +x from -0.5 to 0.5, radius 1; scaled per instance.
  const rng = new Rng(5000 + variant * 313);
  const noise = new Noise2D(5100 + variant);
  const sides = 12, segs = 14;
  const pos = [], nor = [], idx = [], cap = [];
  const bend = rng.range(-0.04, 0.04), broken = variant === 1 || variant === 3;
  for (let i = 0; i <= segs; i++) {
    const t = i / segs, x = t - 0.5;
    const taper = 1 - 0.22 * t;
    for (let k = 0; k <= sides; k++) {
      const a = k / sides * Math.PI * 2;
      let r = taper * (1 + 0.07 * noise.get(t * 6, a * 1.3) + 0.03 * noise.get(t * 30, a * 4));
      if (broken && i === segs) r *= 0.85;
      const y = Math.cos(a) * r, z = Math.sin(a) * r;
      pos.push(x, y + bend * Math.sin(t * Math.PI) * 4, z);
      nor.push(0, Math.cos(a), Math.sin(a));
      cap.push(0);
    }
  }
  const ring = sides + 1;
  for (let i = 0; i < segs; i++) for (let k = 0; k < sides; k++) {
    const a = i * ring + k, b = a + ring;
    idx.push(a, b, a + 1, a + 1, b, b + 1);
  }
  // End caps (jagged when broken).
  for (const end of [0, 1]) {
    const center = pos.length / 3;
    const x = end ? 0.5 : -0.5, taper = end ? 0.78 : 1;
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
  g.computeBoundingSphere();
  return g;
}

function frondGeometry({fronds, length, width, rise, arch, cell, atlas, droop = 0}) {
  // Arching fronds around a centre; each frond is a bent strip.
  const pos = [], nor = [], uv = [], idx = [], h = [];
  const segs = 4;
  for (let f = 0; f < fronds; f++) {
    const az = f / fronds * Math.PI * 2 + (f % 2) * 0.3;
    const dir = new V3(Math.cos(az), 0, Math.sin(az));
    const side = new V3(-dir.z, 0, dir.x);
    const len = length * (0.75 + 0.25 * ((f * 7) % 5) / 4);
    const base = pos.length / 3;
    for (let s = 0; s <= segs; s++) {
      const t = s / segs;
      const out = len * t * Math.cos(rise * (1 - t * arch));
      const up = len * Math.sin(rise) * t * (1 - t * (arch + droop));
      const c = dir.clone().multiplyScalar(out).add(new V3(0, Math.max(0.02, up), 0));
      const n = new V3(0, 1, 0).addScaledVector(dir, 0.3).normalize();
      const w = width * (atlas ? 0.5 : 0.5);
      for (const sgn of [-1, 1]) {
        const p = c.clone().addScaledVector(side, sgn * w);
        pos.push(p.x, p.y, p.z); nor.push(n.x, n.y, n.z);
        if (atlas) {
          const cu = (cell % ATLAS_COLS) / ATLAS_COLS, cv = 1 - (Math.floor(cell / ATLAS_COLS) + 1) / ATLAS_ROWS;
          uv.push(cu + (0.5 + sgn * 0.5) / ATLAS_COLS * 0.98 + 0.002, cv + t / ATLAS_ROWS * 0.98 + 0.002);
        } else uv.push(0.5 + sgn * 0.5, t);
        h.push(t);
      }
    }
    for (let s = 0; s < segs; s++) { const a = base + s * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('aH', new THREE.Float32BufferAttribute(h, 1));
  g.setIndex(idx);
  return g;
}

function crossCards(width, height, cards, uvRect) {
  const pos = [], nor = [], uv = [], idx = [], h = [];
  for (let c = 0; c < cards; c++) {
    const a = c / cards * Math.PI;
    const dx = Math.cos(a) * width / 2, dz = Math.sin(a) * width / 2;
    const base = pos.length / 3;
    const corners = [[-1, 0], [1, 0], [-1, 1], [1, 1]];
    for (const [sx, sy] of corners) {
      pos.push(dx * sx, sy * height, dz * sx);
      nor.push(0, 1, 0);
      uv.push(uvRect[0] + (sx * 0.5 + 0.5) * uvRect[2], uvRect[1] + sy * uvRect[3]);
      h.push(sy);
    }
    idx.push(base, base + 1, base + 2, base + 1, base + 3, base + 2);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('aH', new THREE.Float32BufferAttribute(h, 1));
  g.setIndex(idx);
  return g;
}

function mushroomGeometry() {
  const pts = [];
  // Lathe profile: stem then cap (radius, height).
  const prof = [[0.0, 0], [0.11, 0], [0.09, 0.25], [0.085, 0.55], [0.5, 0.58], [0.48, 0.66], [0.38, 0.78], [0.2, 0.86], [0.0, 0.88]];
  for (const [r, y] of prof) pts.push(new THREE.Vector2(r, y));
  const g = new THREE.LatheGeometry(pts, 10);
  const pos = g.getAttribute('position');
  const h = [];
  for (let i = 0; i < pos.count; i++) h.push(pos.getY(i) > 0.56 ? 1 : 0);
  g.setAttribute('aH', new THREE.Float32BufferAttribute(h, 1));
  g.scale(0.16, 0.16, 0.16);
  return g;
}

function lilyGeometry() {
  const g = new THREE.CircleGeometry(0.22, 16, 0.25, Math.PI * 2 - 0.5);
  g.rotateX(-Math.PI / 2);
  const h = new Float32Array(g.getAttribute('position').count);
  g.setAttribute('aH', new THREE.BufferAttribute(h, 1));
  return g;
}

export function createFlowerAtlas(cell = 128) {
  // Columns: daisy, buttercup, bluebell, poppy, cornflower, foxglove, clover, anemone.
  const canvas = document.createElement('canvas');
  canvas.width = cell * 8; canvas.height = cell;
  const ctx = canvas.getContext('2d');
  const rng = new Rng(31337);
  const stem = (x, y0, y1, bend) => {
    ctx.strokeStyle = '#4d6b26'; ctx.lineWidth = cell * 0.025; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(x, y0); ctx.quadraticCurveTo(x + bend, (y0 + y1) / 2, x + bend * 0.6, y1); ctx.stroke();
  };
  const leaf = (x, y, a, l) => {
    ctx.save(); ctx.translate(x, y); ctx.rotate(a); ctx.fillStyle = '#557a2a';
    ctx.beginPath(); ctx.ellipse(0, -l / 2, l * 0.18, l / 2, 0, 0, Math.PI * 2); ctx.fill(); ctx.restore();
  };
  const petals = (x, y, n, r, w, col, center, cr) => {
    for (let i = 0; i < n; i++) {
      const a = i / n * Math.PI * 2;
      ctx.fillStyle = col; ctx.beginPath(); ctx.ellipse(x + Math.cos(a) * r * 0.55, y + Math.sin(a) * r * 0.35, r * 0.55, w, a, 0, Math.PI * 2); ctx.fill();
    }
    ctx.fillStyle = center; ctx.beginPath(); ctx.arc(x, y, cr, 0, Math.PI * 2); ctx.fill();
  };
  const draw = (i, fn) => { ctx.save(); ctx.translate(i * cell, 0); fn(cell); ctx.restore(); };
  draw(0, s => { for (let k = 0; k < 3; k++) { const x = s * (0.3 + k * 0.2), top = s * rng.range(0.15, 0.4); stem(x, s, top, rng.range(-8, 8)); petals(x, top, 13, s * 0.13, s * 0.03, '#f4f2ea', '#e2b51c', s * 0.04); } leaf(s * 0.4, s, -0.6, s * 0.25); });
  draw(1, s => { for (let k = 0; k < 4; k++) { const x = s * (0.25 + k * 0.17), top = s * rng.range(0.15, 0.45); stem(x, s, top, rng.range(-10, 10)); petals(x, top, 5, s * 0.09, s * 0.04, '#f1cf1c', '#c89a0c', s * 0.025); } });
  draw(2, s => { for (let k = 0; k < 2; k++) { const x = s * (0.35 + k * 0.3); stem(x, s, s * 0.15, 16); for (let b = 0; b < 6; b++) { const y = s * (0.22 + b * 0.08), bx = x + 10 + b * 1.5; ctx.fillStyle = '#5a5fc8'; ctx.beginPath(); ctx.ellipse(bx + 5, y + 6, s * 0.03, s * 0.05, 0.3, 0, Math.PI * 2); ctx.fill(); } leaf(x - 4, s, -0.2, s * 0.6); leaf(x + 4, s, 0.25, s * 0.55); } });
  draw(3, s => { for (let k = 0; k < 2; k++) { const x = s * (0.33 + k * 0.32), top = s * rng.range(0.12, 0.3); stem(x, s, top, rng.range(-12, 12)); petals(x, top, 4, s * 0.13, s * 0.09, '#d8261b', '#2a1a12', s * 0.035); } });
  draw(4, s => { for (let k = 0; k < 3; k++) { const x = s * (0.28 + k * 0.22), top = s * rng.range(0.15, 0.4); stem(x, s, top, rng.range(-8, 8)); for (let i = 0; i < 9; i++) { const a = i / 9 * 6.28; ctx.fillStyle = '#3e63d6'; ctx.beginPath(); ctx.ellipse(x + Math.cos(a) * 7, top + Math.sin(a) * 5, 5, 2.5, a, 0, 6.28); ctx.fill(); } } });
  draw(5, s => { stem(s * 0.5, s, s * 0.03, 3); for (let b = 0; b < 9; b++) { const y = s * (0.08 + b * 0.065); ctx.fillStyle = b % 2 ? '#c7559a' : '#b4498a'; ctx.beginPath(); ctx.ellipse(s * 0.5 + 9, y + 5, s * 0.045, s * 0.03, 0.4, 0, 6.28); ctx.fill(); } leaf(s * 0.45, s, -0.5, s * 0.35); leaf(s * 0.55, s, 0.5, s * 0.35); });
  draw(6, s => { for (let k = 0; k < 4; k++) { const x = s * (0.22 + k * 0.18), top = s * rng.range(0.5, 0.7); stem(x, s, top, rng.range(-6, 6)); ctx.fillStyle = '#ebe3e6'; for (let i = 0; i < 16; i++) { ctx.beginPath(); ctx.arc(x + rng.range(-7, 7), top + rng.range(-7, 7), 2.5, 0, 6.28); ctx.fill(); } leaf(x, s, rng.range(-0.8, 0.8), s * 0.2); } });
  draw(7, s => { for (let k = 0; k < 3; k++) { const x = s * (0.28 + k * 0.22), top = s * rng.range(0.25, 0.5); stem(x, s, top, rng.range(-8, 8)); petals(x, top, 6, s * 0.1, s * 0.05, '#f6f2f4', '#e8d36a', s * 0.025); leaf(x, top + 14, 1.2, s * 0.12); leaf(x, top + 14, -1.2, s * 0.12); } });
  return canvas;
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
    const mesh = new THREE.InstancedMesh(geometry, material, capacity);
    mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    geometry.setAttribute('aProp', new THREE.InstancedBufferAttribute(new Float32Array(capacity * 4), 4).setUsage(THREE.DynamicDrawUsage));
    mesh.count = 0; mesh.frustumCulled = false; mesh.castShadow = shadow; mesh.receiveShadow = receive;
    this.group.add(mesh);
    const p = {mesh, n: 0};
    this.pools.push(p);
    return p;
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

    // Rocks: triplanar stone, moss and lichen on top, snow.
    const rockMat = new THREE.MeshStandardMaterial({map: t.stone, normalMap: t.stoneN, roughness: 0.88});
    patch(rockMat, {key: 'rock', uniforms: Object.assign(fadeU(RANGES.rock), {tStone: {value: t.stone}, tMoss: {value: t.litter}}), vertexHead, fragmentHead: fragmentHead + 'uniform sampler2D tStone; uniform sampler2D tMoss;',
      vertex: [['#include <begin_vertex>', baseVertex]],
      fragment: [['#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n' + FADE_OUT],
        ['#include <map_fragment>', `
        vec3 an = abs(vWorldN); an /= (an.x + an.y + an.z);
        vec3 sc = texture2D(tStone, vWorldP.zy / 2.6).rgb * an.x + texture2D(tStone, vWorldP.xz / 2.6).rgb * an.y + texture2D(tStone, vWorldP.xy / 2.6).rgb * an.z;
        sc *= 0.75 + 0.5 * vProp.y;
        float top = smoothstep(0.15, 0.75, vWorldN.y + 0.3 * (nwNoise(vWorldP.xz * 1.7) - 0.5));
        float moss = vProp.x * top * smoothstep(0.25, 0.6, nwNoise(vWorldP.xz * 0.9 + vProp.z * 9.0) + 0.25);
        vec3 mossC = mix(vec3(0.12, 0.2, 0.05), vec3(0.24, 0.3, 0.08), nwNoise(vWorldP.xz * 6.0)) * (0.7 + 0.6 * texture2D(tMoss, vWorldP.xz).g);
        sc = mix(sc, mossC, moss);
        // Crusty lichen: many small soft-edged flecks, not big spots.
        float ln = nwNoise(vWorldP.xy * 11.0 + vWorldP.z * 3.0) * 0.6 + nwNoise(vWorldP.zy * 27.0 + 5.0) * 0.4;
        float lichen = smoothstep(0.64, 0.74, ln) * (1.0 - moss);
        sc = mix(sc, vec3(0.5, 0.52, 0.4), lichen * 0.3);
        sc = mix(sc, vec3(0.92, 0.94, 1.0), uSnow * smoothstep(0.5, 0.8, vWorldN.y));
        sc *= 1.0 - 0.35 * uWet;
        diffuseColor.rgb = sc;`],
        ['#include <roughnessmap_fragment>', 'float roughnessFactor = mix(0.9, 0.45, uWet);'],
        ['#include <normal_fragment_maps>', '']]});
    this.rocks = [];
    for (let v = 0; v < 12; v++) this.rocks.push(this.pool(rockGeometry(v), rockMat, 64));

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
        vec3 bc = texture2D(tBark, vBarkUv).rgb * vec3(0.85, 0.8, 0.75);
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
    for (let v = 0; v < 4; v++) this.logs.push(this.pool(logGeometry(v), logMat, 32));

    // Ground plants share a foliage-style material with wind sway.
    const plantMat = (map, key, range, colorCode, extra = {}) => {
      const m = new THREE.MeshStandardMaterial({map, alphaTest: 0.45, side: THREE.DoubleSide, roughness: 0.8});
      m.alphaToCoverage = !!t.msaa;
      patch(m, {key: 'plant:' + key, uniforms: Object.assign(fadeU(range), extra.uniforms || {}),
        vertexHead: vertexHead + 'attribute float aH;' + (extra.vertexHead || ''), fragmentHead: fragmentHead + (extra.fragmentHead || ''),
        vertex: [['#include <begin_vertex>', baseVertex + `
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
            transformed += (wl * s * 0.12 * sway + pl) * aH * aH; }` + (extra.vertex || '')]],
        fragment: [['#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n' + FADE_OUT],
          ['#include <map_fragment>', '#include <map_fragment>\n' + colorCode],
          ['#include <lights_fragment_end>', '#include <lights_fragment_end>\n reflectedLight.directDiffuse += uLightColor * diffuseColor.rgb * 0.12 * pow(max(dot(normalize(vViewPosition), (viewMatrix * vec4(uLightDir, 0.0)).xyz), 0.0), 2.0);']]});
      return m;
    };
    const atlasUv = cell => [(cell % ATLAS_COLS) / ATLAS_COLS + 0.003, 1 - (Math.floor(cell / ATLAS_COLS) + 1) / ATLAS_ROWS + 0.003, 1 / ATLAS_COLS - 0.006, 1 / ATLAS_ROWS - 0.006];
    const atlasColor = (a, b, aut) => `{
      vec4 tl = diffuseColor;
      vec3 c = mix(vec3(${a}), vec3(${b}), tl.g) * (0.5 + 0.75 * tl.r);
      c = mix(c, vec3(${aut}) * (0.6 + 0.6 * tl.r), uAutumn * smoothstep(0.2, 0.7, vProp.x + 0.3));
      c = mix(c, vec3(0.45, 0.36, 0.22) * (0.6 + 0.5 * tl.r), uBare * 0.85);
      c = mix(c, c * vec3(1.1, 1.15, 0.8), uSpring * 0.6);
      diffuseColor.rgb = c * (0.85 + 0.3 * vProp.x) * (1.0 - 0.25 * uWet);
    }`;
    this.plants = {};
    this.plants[PLANT.fern] = this.pool(frondGeometry({fronds: 8, length: 0.95, width: 0.32, rise: 0.95, arch: 0.65}),
      plantMat(t.fern, 'fern', RANGES.plant, `diffuseColor.rgb *= vec3(0.9, 1.0, 0.85) * (0.8 + 0.4 * vProp.x);
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.5, 0.33, 0.14) * dot(diffuseColor.rgb, vec3(1.2)), uAutumn * 0.45 * step(0.5, vProp.x) + uBare * 0.6);`), 256, {shadow: false});
    this.plants[PLANT.bracken] = this.pool(frondGeometry({fronds: 3, length: 1.0, width: 0.75, rise: 1.1, arch: 0.9, droop: 0.1, cell: ACELL.bracken, atlas: true}),
      plantMat(t.foliage, 'bracken', RANGES.plant, atlasColor('0.18, 0.32, 0.07', '0.3, 0.42, 0.1', '0.62, 0.36, 0.12')), 256, {shadow: false});
    this.plants[PLANT.reed] = this.pool(crossCards(0.8, 1.25, 3, atlasUv(ACELL.reed)),
      plantMat(t.foliage, 'reed', RANGES.reed, atlasColor('0.07, 0.13, 0.03', '0.14, 0.19, 0.05', '0.36, 0.3, 0.14')), 256, {shadow: false});
    const flowerAtlas = t.flowers;
    this.plants[PLANT.flower] = this.pool(crossCards(0.42, 0.42, 2, [0.002, 0.0, 1 / 8 - 0.004, 0.99]),
      plantMat(flowerAtlas, 'flower', RANGES.flower, `diffuseColor.rgb *= 0.95 + 0.1 * vProp.x;`, {
        vertex: `\n vUvShift = floor(aProp.y + 0.5) / 8.0;`, vertexHead: 'varying float vUvShift;', fragmentHead: 'varying float vUvShift;'}), 512, {shadow: false});
    // Flowers pick their atlas column per instance.
    const fm = this.plants[PLANT.flower].mesh.material;
    const prev = fm.onBeforeCompile;
    fm.onBeforeCompile = (shader, r) => { prev(shader, r); shader.fragmentShader = shader.fragmentShader.replace('#include <map_fragment>', 'vec4 sampledDiffuseColor = texture2D(map, vec2(vMapUv.x + vUvShift, vMapUv.y)); diffuseColor *= sampledDiffuseColor;'); };
    const mushMat = new THREE.MeshStandardMaterial({roughness: 0.7});
    patch(mushMat, {key: 'mushroom', uniforms: fadeU(RANGES.mushroom), vertexHead: vertexHead + 'attribute float aH; varying float vH;', fragmentHead: fragmentHead + 'varying float vH;',
      vertex: [['#include <begin_vertex>', baseVertex + '\n vH = aH;']],
      fragment: [['#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n' + FADE_OUT],
        ['#include <map_fragment>', `
        vec3 stemC = vec3(0.86, 0.82, 0.72);
        vec3 capC = vProp.y < 0.5 ? vec3(0.42, 0.26, 0.14) : vProp.y < 1.5 ? vec3(0.78, 0.66, 0.48) : vec3(0.75, 0.08, 0.04);
        capC *= 0.85 + 0.3 * vProp.x;
        if (vProp.y > 1.5 && vH > 0.5) capC = mix(capC, vec3(0.95), step(0.78, nwNoise(vLocal.xz * 90.0 + vLocal.y * 40.0)));
        diffuseColor.rgb = mix(stemC, capC, vH);`]]});
    this.plants[PLANT.mushroom] = this.pool(mushroomGeometry(), mushMat, 128, {shadow: false});
    const lilyMat = new THREE.MeshStandardMaterial({color: 0x3f6a22, roughness: 0.45, side: THREE.DoubleSide});
    patch(lilyMat, {key: 'lily', uniforms: fadeU(RANGES.lily), vertexHead: vertexHead + 'attribute float aH;', fragmentHead,
      vertex: [['#include <begin_vertex>', baseVertex + '\n transformed.y += sin(uTime * 0.9 + aProp.w * 9.0) * 0.006;']],
      fragment: [['#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n' + FADE_OUT],
        ['#include <map_fragment>', `#include <map_fragment>
         float r = length(vLocal.xz); float a = atan(vLocal.z, vLocal.x);
         diffuseColor.rgb *= (0.8 + 0.25 * vProp.x) * (0.85 + 0.15 * smoothstep(0.02, 0.0, abs(sin(a * 7.0)) * r));
         diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.45, 0.35, 0.15), uAutumn * 0.5);`]]});
    this.plants[PLANT.lily] = this.pool(lilyGeometry(), lilyMat, 128, {shadow: false});
  }

  update(cells, cx, cz) {
    for (const p of this.pools) p.n = 0;
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), s = new V3(), pv = new V3();
    const put = (pool, x, y, z, rx, ry, rz, sx, sy, sz, a, b, c, d) => {
      let mesh = pool.mesh;
      if (pool.n >= mesh.instanceMatrix.count) this.grow(pool);
      mesh = pool.mesh;
      pv.set(x, y, z); e.set(rx, ry, rz); q.setFromEuler(e); s.set(sx, sy, sz);
      m.compose(pv, q, s); m.toArray(mesh.instanceMatrix.array, pool.n * 16);
      const at = mesh.geometry.getAttribute('aProp').array, o = pool.n * 4;
      at[o] = a; at[o + 1] = b; at[o + 2] = c; at[o + 3] = d;
      pool.n++;
    };
    for (const cell of cells) {
      const ccx = (cell.cx + 0.5) * 32, ccz = (cell.cz + 0.5) * 32;
      const cd = Math.hypot(ccx - cx, ccz - cz);
      if (cd < RANGES.rock[1] + 24) for (const r of cell.rocks) {
        if (Math.hypot(r.x - cx, r.z - cz) > RANGES.rock[1] + 4) continue;
        put(this.rocks[r.variant], r.x, r.y, r.z, r.tilt, r.rot, r.tilt * 0.7, r.sx, r.sy, r.sz, r.moss, 0.5 + 0.5 * Math.sin(r.x * 3.1 + r.z), (r.x * 0.37 + r.z * 0.11) % 1, 0);
      }
      if (cd < RANGES.log[1] + 24) for (const l of cell.logs) {
        if (Math.hypot(l.x - cx, l.z - cz) > RANGES.log[1] + 4) continue;
        put(this.logs[l.variant], l.x, l.y, l.z, 0, -l.rot, l.pitch, l.length, l.radius, l.radius, l.moss, 0, 0, 0);
      }
      if (cd < RANGES.lily[1] + 24) for (const p of cell.plants) {
        const pool = this.plants[p.type];
        if (!pool) continue;
        const d = Math.hypot(p.x - cx, p.z - cz);
        const range = p.type === PLANT.reed ? RANGES.reed : p.type === PLANT.lily ? RANGES.lily : p.type === PLANT.flower ? RANGES.flower : p.type === PLANT.mushroom ? RANGES.mushroom : RANGES.plant;
        if (d > range[1] + 4) continue;
        put(pool, p.x, p.y, p.z, 0, p.rot, 0, p.scale, p.scale, p.scale, p.hue, p.kind || 0, 0, p.hue);
      }
    }
    for (const p of this.pools) {
      const mesh = p.mesh;
      mesh.count = p.n; mesh.visible = p.n > 0;
      mesh.instanceMatrix.needsUpdate = true;
      mesh.geometry.getAttribute('aProp').needsUpdate = true;
    }
  }

  grow(pool) {
    const mesh = pool.mesh, cap = mesh.instanceMatrix.count * 2;
    const im = new THREE.InstancedBufferAttribute(new Float32Array(cap * 16), 16).setUsage(THREE.DynamicDrawUsage);
    im.array.set(mesh.instanceMatrix.array);
    const old = mesh.geometry.getAttribute('aProp');
    const at = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4).setUsage(THREE.DynamicDrawUsage);
    at.array.set(old.array);
    mesh.instanceMatrix = im; mesh.geometry.setAttribute('aProp', at);
  }

  dispose() {
    for (const p of this.pools) { p.mesh.geometry.dispose(); p.mesh.dispose(); }
    this.scene.remove(this.group);
  }
}
