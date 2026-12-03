// Brooks and ponds: ribbons and discs laid on the carved channels, shaded
// with flowing ripples, sky and treeline reflections, depth-based clarity
// and foam where the water hurries.
import * as THREE from 'three';
import {U} from './shared.js';
import {SKY} from './sky.js';
import {PondReflection} from './pond-reflection.js';
import {brookSurface} from '../world/worldgen.js';

const VERT = /* glsl */`
#include <common>
attribute vec4 aInfo;      // speed, depth, along (m), across (-1..1)
attribute vec3 aFlow;      // flow dir xz, canopy
attribute vec2 aCascade;   // falling water, impact turbulence
uniform float uTime;
varying vec3 vWorld; varying vec4 vInfo; varying vec3 vFlow; varying vec2 vCascade;
#include <fog_pars_vertex>
void main() {
  vInfo = aInfo; vFlow = aFlow; vCascade = aCascade;
  vec3 p = position;
  vWorld = p;
  vec4 mvPosition = viewMatrix * vec4(p, 1.0);
  gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;

const FRAG = /* glsl */`
#include <common>
#include <packing>
uniform float uTime; uniform vec3 uSunDir; uniform vec3 uLightDir; uniform vec3 uLightColor; uniform vec3 uWind; uniform float uNight; uniform float uWet;
uniform vec3 uZenith; uniform vec3 uHorizon; uniform vec3 uAmb; uniform vec3 uTreeline; uniform float uRain; uniform float uSnow;
uniform sampler2D tWaterShadow; uniform mat4 uWaterShadowMatrix;
uniform vec2 uWaterShadowTexel; uniform bool uWaterHasShadow;
uniform sampler2D tPlanarReflection; uniform mat4 uPlanarMatrix; uniform bool uPlanarActive;
varying vec3 vWorld; varying vec4 vInfo; varying vec3 vFlow; varying vec2 vCascade;
#include <fog_pars_fragment>

float waterLight(vec3 p, float canopy) {
  float fallback = mix(1.0, 0.53, canopy);
  if (!uWaterHasShadow) return fallback;
  vec3 q = (uWaterShadowMatrix * vec4(p + vec3(0.0, 0.025, 0.0), 1.0)).xyz;
  if (any(lessThanEqual(q, vec3(0.0))) || any(greaterThanEqual(q, vec3(1.0)))) return fallback;
  float lit = 0.0;
  for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) {
    vec2 offset = (vec2(float(i), float(j)) - 0.5) * uWaterShadowTexel * 2.0;
    float depth = unpackRGBAToDepth(texture2D(tWaterShadow, q.xy + offset));
    lit += step(q.z - 0.00055, depth);
  }
  vec2 edge = min(q.xy, 1.0 - q.xy);
  return mix(fallback, lit * 0.25, smoothstep(0.0, 0.06, min(edge.x, edge.y)));
}

float h21(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float vnoise(vec2 p){ vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(h21(i), h21(i + vec2(1,0)), u.x), mix(h21(i + vec2(0,1)), h21(i + vec2(1,1)), u.x), u.y); }
vec2 grad(vec2 p){ float e = 0.08; float c = vnoise(p); return vec2(vnoise(p + vec2(e, 0.0)) - c, vnoise(p + vec2(0.0, e)) - c) / e; }
vec2 ripples(vec2 p, vec2 flow, float speed, float t){
  // Two-phase flow map: noise advected along the current, blended to hide resets.
  float ph0 = fract(t * 0.35), ph1 = fract(t * 0.35 + 0.5);
  float w0 = 1.0 - abs(1.0 - 2.0 * ph0);
  vec2 o0 = flow * speed * ph0 * 2.6, o1 = flow * speed * ph1 * 2.6;
  vec2 g0 = grad((p - o0) * 1.7) * 0.55 + grad((p - o0) * 4.3 + 7.1) * 0.3;
  vec2 g1 = grad((p - o1) * 1.7 + 3.3) * 0.55 + grad((p - o1) * 4.3 + 1.9) * 0.3;
  return mix(g1, g0, w0);
}
void main() {
  float speed = vInfo.x, depth = vInfo.y;
  if (depth < -0.02) discard;
  vec3 V = normalize(cameraPosition - vWorld);
  float dist = length(cameraPosition - vWorld);
  vec2 flow = vFlow.xy;
  float still = 1.0 - step(0.01, length(flow));
  // Wind ruffles still water in travelling cat's-paws.
  vec2 wdir = normalize(uWind.xz + 1e-4);
  float paws = smoothstep(0.35, 0.9, vnoise(vWorld.xz * 0.06 - wdir * uTime * 0.6)) * uWind.y;
  vec2 g = ripples(vWorld.xz, flow, speed, uTime);
  vec2 gw = grad(vWorld.xz * 2.2 - wdir * uTime * 0.9) * 0.5 + grad(vWorld.xz * 6.0 + wdir * uTime * 0.5) * 0.25;
  float amp = mix(0.013 + 0.015 * speed, 0.006 + 0.02 * paws, still);
  vec2 slope = mix(g, gw, still) * amp;
  // Short groups of oblique capillary waves collect over the shallows.
  // Two phases break up the crests as they travel down the channel.
  float riffle = 0.0, brightFace = 0.0;
  if (still < 0.5 && dist < 28.0 && depth > 0.02 && depth < 0.62) {
    vec2 downstream = normalize(flow), acrossFlow = vec2(-downstream.y, downstream.x);
    vec2 stream = vec2(dot(vWorld.xz, downstream), dot(vWorld.xz, acrossFlow));
    float waveA = cos(dot(stream, vec2(24.0, 5.1)) - uTime * (4.0 + speed * 4.4) + vnoise(vWorld.xz * 1.3) * 5.0);
    float waveB = cos(dot(stream, vec2(16.0, -8.4)) - uTime * (3.0 + speed * 3.0) + vnoise(vWorld.xz * 0.91 + 7.0) * 4.2);
    float groups = smoothstep(0.26, 0.72, vnoise(vWorld.xz * 1.25 - downstream * uTime * speed * 0.20));
    riffle = smoothstep(0.02, 0.10, depth) * (1.0 - smoothstep(0.25, 0.62, depth));
    riffle *= (0.39 + 0.61 * groups) * (1.0 - smoothstep(13.0, 28.0, dist));
    slope += riffle * (downstream * (waveA * 0.026 + waveB * 0.017) + acrossFlow * (waveA * 0.006 - waveB * 0.008));
    brightFace = smoothstep(0.54, 0.93, 0.65 * waveA + 0.35 * waveB);
  }
  // Rain rings.
  if (uRain > 0.01) {
    vec2 cell = floor(vWorld.xz * 2.0); vec2 f = fract(vWorld.xz * 2.0) - 0.5;
    float ph = fract(uTime * 0.9 + h21(cell) * 7.0);
    vec2 c = vec2(h21(cell + 3.1), h21(cell + 5.7)) - 0.5;
    float r = length(f - c * 0.6);
    float ring = sin((r - ph * 0.5) * 60.0) * smoothstep(0.5, 0.0, r) * (1.0 - ph) * step(r, ph * 0.5 + 0.05);
    slope += (f - c * 0.6) / max(r, 1e-3) * ring * 0.08 * uRain;
  }
  slope *= 1.0 / (1.0 + dist * 0.02);
  vec3 N = normalize(vec3(-slope.x, 1.0, -slope.y));
  vec3 face = normalize(cross(dFdx(vWorld), dFdy(vWorld)));
  if (face.y < 0.0) face = -face;
  N = normalize(mix(N, face + vec3(-slope.x, 0.0, -slope.y), (1.0 - still) * (0.32 + vCascade.x * 0.56)));
  float NdV = max(dot(N, V), 0.0);
  float roughCurrent = (1.0 - still) * smoothstep(0.8, 3.0, speed);
  float F = 0.02 + mix(0.98, 0.65, roughCurrent) * pow(1.0 - NdV, 5.0);
  float sunlit = waterLight(vWorld, vFlow.z);
  vec3 R = reflect(-V, N);
  float ry = max(R.y, 0.0);
  vec3 sky = mix(uHorizon, uZenith, pow(ry, 0.45));
  // Nearby trees fill the low part of the reflection.
  vec2 reflectedPatch = vWorld.xz + R.xz * (4.0 / max(0.20, R.y + 0.16));
  float canopyGaps = smoothstep(0.30, 0.77, vnoise(reflectedPatch * 0.35) * 0.62 + vnoise(reflectedPatch * 1.3) * 0.38);
  float tree = vFlow.z * (1.0 - smoothstep(0.08, 0.5 + 0.3 * vFlow.z, ry)) * mix(0.58, 1.0, canopyGaps);
  vec3 refl = mix(sky, uTreeline, tree);
  if (uPlanarActive) {
    vec4 q = uPlanarMatrix * vec4(vWorld, 1.0);
    vec2 uv = 0.5 + 0.5 * q.xy / max(q.w, 0.001) + slope * (0.125 / (0.38 + NdV));
    vec2 edge = min(uv, 1.0 - uv);
    float amount = step(0.001, q.w) * smoothstep(0.008, 0.075, min(edge.x, edge.y));
    vec2 pixel = 1.0 / vec2(textureSize(tPlanarReflection, 0));
    vec2 footprint = pixel * (0.47 + 0.22 * (1.0 - NdV));
    vec3 mirror = texture2D(tPlanarReflection, uv + footprint * vec2(1.0, 0.45)).rgb
                + texture2D(tPlanarReflection, uv + footprint * vec2(-0.45, 1.0)).rgb
                + texture2D(tPlanarReflection, uv + footprint * vec2(-1.0, -0.45)).rgb
                + texture2D(tPlanarReflection, uv + footprint * vec2(0.45, -1.0)).rgb;
    refl = mix(refl, mirror * 0.25, amount * (1.0 - 0.66 * uSnow));
  }
  float sun = pow(max(dot(R, uLightDir), 0.0), 900.0) * 5.0 + pow(max(dot(R, uLightDir), 0.0), 80.0) * 0.25;
  refl += uLightColor * sun * sunlit * (1.0 - tree * 0.9);
  // Body: peaty clear water, deepening to brown-green.
  float path = depth / max(NdV, 0.25);
  float trans = exp(-path * 1.6);
  vec3 body = vec3(0.048, 0.052, 0.031) * (uAmb + uLightColor * max(uLightDir.y, 0.0) * sunlit * 0.25);
  // Transmit the rendered streambed in shallow water. Reflection increases
  // at grazing angles, while the direct glints stay inside sun patches.
  float tint = 0.08 + 0.60 * (1.0 - trans);
  float alpha = F + (1.0 - F) * tint;
  vec3 col = (refl * F + body * (1.0 - F) * tint) / max(alpha, 0.001);
  float crest = smoothstep(0.028, 0.074, length(slope));
  col += uZenith * crest * (0.03 + 0.08 * sunlit) * (1.0 - still) * F;
  // Ripple faces briefly show a brighter piece of sky. Keep that contrast
  // below direct glints and suppress it under the densest canopy.
  col += mix(uZenith, uHorizon, 0.65) * brightFace * riffle * (0.085 + 0.12 * sunlit) * (1.0 - tree * 0.58);
  // Foam where the water hurries over steps.
  float fast = smoothstep(1.55, 3.0, speed);
  float along = vInfo.z - uTime * (0.8 + speed * 1.2);
  float streak = vnoise(vec2(along * 1.3, vInfo.w * 7.0)) * 0.65 + vnoise(vec2(along * 4.1, vInfo.w * 15.0 + 3.0)) * 0.35;
  float bubbles = vnoise(vWorld.xz * 9.0 - flow * uTime * (1.0 + speed) * 3.0);
  float foam = fast * smoothstep(0.56, 0.81, streak) * (0.32 + 0.50 * bubbles);
  foam = clamp(foam, 0.0, 0.61) * (1.0 - still) * smoothstep(0.025, 0.15, depth);
  vec3 foamCol = vec3(0.86, 0.9, 0.88) * (uAmb * 0.9 + uLightColor * max(uLightDir.y, 0.0) * sunlit * 0.50);
  col = mix(col, foamCol, foam);
  alpha = max(alpha, foam * 0.8);
  if (max(vCascade.x, vCascade.y) > 0.0) {
    // Falling water stretches along the drop. At the bottom the same foam
    // breaks into wider, slower, overlapping patches.
    float across = vInfo.w;
    float fallPhase = vInfo.z - uTime * (2.9 + speed * 0.9);
    float filament = vnoise(vec2(across * 26.0 + vnoise(vec2(fallPhase * 0.57, across * 4.0)) * 2.2, fallPhase * 1.62));
    float air = smoothstep(0.28, 0.84, filament * 0.72 + 0.28 * streak);
    float churn = smoothstep(0.32, 0.76, vnoise(vec2(across * 7.5, vInfo.z * 2.0 - uTime * 2.7)) * 0.72 + 0.28 * bubbles);
    float white = clamp(vCascade.x * (0.46 + 0.52 * air) + vCascade.y * (0.29 + 0.64 * churn), 0.0, 0.94);
    float edgeFlow = 1.0 - smoothstep(0.71 + 0.14 * filament, 1.02, abs(across));
    col = mix(col, foamCol * (0.84 + 0.32 * air), white * edgeFlow);
    alpha = max(alpha, white * edgeFlow * 0.94);
  }
  // Soft shoreline.
  alpha *= smoothstep(0.0, 0.05, depth);
  // Snow lies on still winter ponds as ice.
  col = mix(col, vec3(0.75, 0.8, 0.85) * (uAmb + uLightColor * 0.5), uSnow * still * 0.65);
  alpha = max(alpha, uSnow * still * 0.9 * smoothstep(0.0, 0.05, depth));
  gl_FragColor = vec4(col, alpha);
  #include <fog_fragment>
}`;

export class Water {
  constructor(world, scene, sunShadow) {
    this.world = world;
    this.scene = scene;
    this.group = new THREE.Group(); this.group.name = 'water';
    scene.add(this.group);
    this.meshes = new Map();       // key -> mesh
    this.queue = [];
    this.last = null;
    this.reflection = new PondReflection();
    this.uniforms = Object.assign({}, THREE.UniformsLib.fog, U, {
      uZenith: SKY.uZenith, uHorizon: SKY.uHorizon, uAmb: {value: new THREE.Color(0.3, 0.35, 0.4)},
      uTreeline: {value: new THREE.Color(0.02, 0.03, 0.02)}, uRain: {value: 0},
      tWaterShadow: {value: null}, uWaterHasShadow: {value: false},
      uWaterShadowMatrix: {value: sunShadow.matrix},
      uWaterShadowTexel: {value: new THREE.Vector2(1 / sunShadow.mapSize.x, 1 / sunShadow.mapSize.y)},
      tPlanarReflection: this.reflection.texture, uPlanarMatrix: {value: this.reflection.matrix},
      uPlanarActive: {value: false},
    });
    this.material = new THREE.ShaderMaterial({vertexShader: VERT, fragmentShader: FRAG, uniforms: this.uniforms,
      transparent: true, depthWrite: false, fog: true, side: THREE.DoubleSide});
    this.material.extensions = {};
    // Three renders the light's shadow map before visiting water meshes.
    this.bindSurface = (mesh) => {
      const planar = !!this.reflection.body && mesh.userData.pond === this.reflection.body;
      if (this.uniforms.uPlanarActive.value !== planar) {
        this.uniforms.uPlanarActive.value = planar;
        this.material.uniformsNeedUpdate = true;
      }
      const texture = sunShadow.map?.texture || null;
      if (this.uniforms.tWaterShadow.value !== texture) {
        this.uniforms.tWaterShadow.value = texture;
        this.uniforms.uWaterHasShadow.value = !!texture;
        this.material.uniformsNeedUpdate = true;
      }
    };
  }

  prepareReflection(renderer, camera, time, target, hdr, enabled) {
    if (!enabled) { this.reflection.body = null; return; }
    this.reflection.prepare(renderer, this.scene, camera, this.group, this.meshes.values(), time, target.width, target.height, hdr);
  }

  setLighting(env) {
    this.uniforms.uAmb.value.copy(env.ambientSky).multiplyScalar(0.55);
    // Treeline in reflections: dark foliage lit by the sky.
    this.uniforms.uTreeline.value.setRGB(0.05, 0.08, 0.04).multiply(this.uniforms.uAmb.value).multiplyScalar(1.6)
      .add(new THREE.Color(0.025, 0.035, 0.015).multiplyScalar(env.lightColor.g * 0.4));
    this.uniforms.uRain.value = env.rain;
  }

  update(x, z, budgetMs = 3) {
    if (!this.last || Math.hypot(x - this.last.x, z - this.last.z) > 25) {
      this.last = {x, z};
      const R = 330;
      const {brooks, ponds} = this.world.waterIn(x - R, z - R, x + R, z + R);
      const want = new Set();
      for (const b of brooks) want.add('b' + b.index);
      for (const p of ponds) want.add('p' + p.index);
      for (const [k, m] of this.meshes) {
        if (!want.has(k) && Math.hypot(m.userData.cx - x, m.userData.cz - z) > 600) { this.group.remove(m); m.geometry.dispose(); this.meshes.delete(k); }
      }
      this.queue = [];
      for (const b of brooks) if (!this.meshes.has('b' + b.index)) this.queue.push({k: 'b' + b.index, brook: b, d: Math.hypot((b.minX + b.maxX) / 2 - x, (b.minZ + b.maxZ) / 2 - z)});
      for (const p of ponds) if (!this.meshes.has('p' + p.index)) this.queue.push({k: 'p' + p.index, pond: p, d: Math.hypot(p.x - x, p.z - z)});
      this.queue.sort((a, b) => a.d - b.d);
    }
    const t0 = performance.now();
    while (this.queue.length && performance.now() - t0 < budgetMs) {
      const q = this.queue.shift();
      if (this.meshes.has(q.k)) continue;
      const mesh = q.brook ? this.brookMesh(q.brook) : this.pondMesh(q.pond);
      if (!mesh) continue;
      this.meshes.set(q.k, mesh);
      this.group.add(mesh);
    }
    return this.queue.length === 0;
  }

  canopyAt(x, z) {
    const s = this.cs || (this.cs = {});
    this.world.climate(x, z, s);
    return Math.max(0, Math.min(1, (1 - s.open) * (1 - 0.8 * s.glade)));
  }

  brookMesh(b) {
    const n = b.x.length, across = [-1, -0.84, -0.46, 0, 0.46, 0.84, 1];
    const A = across.length;
    const rows = [];
    for (let k = 0; k < n - 1; k++) {
      const count = b.falls[k] ? 10 : b.falls[k - 1] ? 4 : 1;
      for (let i = 0; i < count; i++) rows.push([k, i / count]);
    }
    rows.push([n - 2, 1]);
    const length = rows.length;
    const pos = new Float32Array(length * A * 3), info = new Float32Array(length * A * 4), flow = new Float32Array(length * A * 3);
    const cascade = new Float32Array(length * A * 2);
    let along = 0, px, py, pz;
    for (let row = 0; row < length; row++) {
      const [k, t] = rows[row];
      const mix = arr => arr[k] + (arr[k + 1] - arr[k]) * t;
      const prev = Math.max(0, k - 1), next = Math.min(n - 1, k + 2);
      let tx = (b.x[k + 1] - b.x[prev]) * (1 - t) + (b.x[next] - b.x[k]) * t;
      let tz = (b.z[k + 1] - b.z[prev]) * (1 - t) + (b.z[next] - b.z[k]) * t;
      const tl = Math.hypot(tx, tz) || 1; tx /= tl; tz /= tl;
      const nx = -tz, nz = tx;
      const cx = mix(b.x), cz = mix(b.z), y = brookSurface(b, k, t);
      if (row > 0) along += Math.hypot(cx - px, y - py, cz - pz);
      px = cx; py = y; pz = cz;
      const drop = b.falls[k], landed = b.falls[k - 1];
      const falling = drop ? THREE.MathUtils.smoothstep(t, 0.20, 0.57) * (1 - THREE.MathUtils.smoothstep(t, 0.80, 1)) : 0;
      const impact = (drop ? THREE.MathUtils.smoothstep(t, 0.73, 1) : 0) + (landed ? (1 - t) * 0.84 : 0);
      const speed = Math.min(3, (b.level[k] - b.level[k + 1]) / 2.5 * 13 + 0.24 + 0.23 / (b.width[k] + 0.5));
      const half = mix(b.width) * (1 - 0.11 * falling);
      const canopy = this.canopyAt(cx, cz), skew = mix(b.skew);
      for (let a = 0; a < A; a++) {
        const o = row * A + a;
        const side = across[a], offset = side * half * (1 + Math.sign(side) * skew);
        const x = cx + nx * offset, z = cz + nz * offset;
        const ground = this.world.heightAt(x, z);
        pos[o * 3] = x; pos[o * 3 + 1] = y + 0.012; pos[o * 3 + 2] = z;
        info[o * 4] = speed; info[o * 4 + 1] = Math.abs(side) === 1 ? 0 : Math.max(0, y - ground);
        info[o * 4 + 2] = along; info[o * 4 + 3] = across[a];
        flow[o * 3] = tx; flow[o * 3 + 1] = tz; flow[o * 3 + 2] = canopy;
        cascade[o * 2] = falling; cascade[o * 2 + 1] = Math.min(1, impact);
      }
    }
    const idx = [];
    for (let k = 0; k < length - 1; k++) for (let a = 0; a < A - 1; a++) {
      const i0 = k * A + a, i1 = i0 + 1, i2 = i0 + A, i3 = i2 + 1;
      idx.push(i0, i2, i1, i1, i2, i3);
    }
    return this.finish(pos, info, flow, idx, (b.minX + b.maxX) / 2, (b.minZ + b.maxZ) / 2, cascade);
  }

  pondMesh(p) {
    const segs = 128;
    const interior = [0.24, 0.50, 0.76, 1.0];
    const shallows = [0.20, 0.40, 0.62, 0.80, 0.92, 1.0];
    const rings = interior.length + shallows.length;
    const count = 1 + segs * rings;
    const pos = new Float32Array(count * 3), info = new Float32Array(count * 4), flow = new Float32Array(count * 3);
    const put = (o, x, z, edge = false) => {
      const ground = this.world.heightAt(x, z);
      pos[o * 3] = x; pos[o * 3 + 1] = p.level; pos[o * 3 + 2] = z;
      info[o * 4 + 1] = edge ? 0 : Math.max(0, p.level - ground);
      flow[o * 3 + 2] = this.canopyAt(x, z);
    };
    put(0, p.x, p.z);
    for (let s = 0; s < segs; s++) {
      const a = s / segs * Math.PI * 2, dx = Math.cos(a), dz = Math.sin(a);
      const edge = this.world.pondRadius(p, a), shelf = this.world.pondShelf(p, a);
      const distances = [...interior.map(t => (edge - shelf) * t), ...shallows.map(t => edge - shelf * (1 - t))];
      for (let r = 0; r < rings; r++) {
        const d = distances[r];
        put(1 + r * segs + s, p.x + dx * d, p.z + dz * d, r === rings - 1);
      }
    }
    const idx = [];
    for (let s = 0; s < segs; s++) idx.push(0, 1 + (s + 1) % segs, 1 + s);
    for (let r = 1; r < rings; r++) for (let s = 0; s < segs; s++) {
      const a = 1 + (r - 1) * segs + s, b = 1 + (r - 1) * segs + (s + 1) % segs, c = a + segs, d = b + segs;
      idx.push(a, b, c, b, d, c);
    }
    const mesh = this.finish(pos, info, flow, idx, p.x, p.z);
    mesh.userData.pond = p;
    return mesh;
  }

  finish(pos, info, flow, idx, cx, cz, cascade = new Float32Array(pos.length / 3 * 2)) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('aInfo', new THREE.BufferAttribute(info, 4));
    g.setAttribute('aFlow', new THREE.BufferAttribute(flow, 3));
    g.setAttribute('aCascade', new THREE.BufferAttribute(cascade, 2));
    g.setIndex(idx);
    g.computeBoundingSphere();
    const m = new THREE.Mesh(g, this.material);
    m.onBeforeRender = () => this.bindSurface(m);
    m.renderOrder = 5;
    m.userData.cx = cx; m.userData.cz = cz;
    m.matrixAutoUpdate = false;
    return m;
  }

  dispose() {
    for (const m of this.meshes.values()) m.geometry.dispose();
    this.meshes.clear();
    this.reflection.dispose();
    this.material.dispose();
    this.scene.remove(this.group);
  }
}
