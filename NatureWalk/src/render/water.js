// Brooks and ponds: ribbons and discs laid on the carved channels, shaded
// with flowing ripples, sky and treeline reflections, depth-based clarity
// and foam where the water hurries.
import * as THREE from 'three';
import {U} from './shared.js';
import {SKY} from './sky.js';

const VERT = /* glsl */`
#include <common>
attribute vec4 aInfo;      // speed, depth, along (m), across (-1..1)
attribute vec3 aFlow;      // flow dir xz, canopy
uniform float uTime;
varying vec3 vWorld; varying vec4 vInfo; varying vec3 vFlow;
#include <fog_pars_vertex>
void main() {
  vInfo = aInfo; vFlow = aFlow;
  vec3 p = position;
  vWorld = p;
  vec4 mvPosition = viewMatrix * vec4(p, 1.0);
  gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;

const FRAG = /* glsl */`
#include <common>
uniform float uTime; uniform vec3 uSunDir; uniform vec3 uLightDir; uniform vec3 uLightColor; uniform vec3 uWind; uniform float uNight; uniform float uWet;
uniform vec3 uZenith; uniform vec3 uHorizon; uniform vec3 uAmb; uniform vec3 uTreeline; uniform float uRain; uniform float uSnow;
varying vec3 vWorld; varying vec4 vInfo; varying vec3 vFlow;
#include <fog_pars_fragment>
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
  float amp = mix(0.018 + 0.022 * speed, 0.006 + 0.02 * paws, still);
  vec2 slope = mix(g, gw, still) * amp;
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
  float NdV = max(dot(N, V), 0.0);
  float F = 0.02 + 0.98 * pow(1.0 - NdV, 5.0);
  vec3 R = reflect(-V, N);
  float ry = max(R.y, 0.0);
  vec3 sky = mix(uHorizon, uZenith, pow(ry, 0.45));
  // Nearby trees fill the low part of the reflection.
  float tree = vFlow.z * (1.0 - smoothstep(0.08, 0.5 + 0.3 * vFlow.z, ry));
  vec3 refl = mix(sky, uTreeline, tree);
  float sun = pow(max(dot(R, uLightDir), 0.0), 900.0) * 5.0 + pow(max(dot(R, uLightDir), 0.0), 80.0) * 0.25;
  refl += uLightColor * sun * (1.0 - tree * 0.9);
  // Body: peaty clear water, deepening to brown-green.
  float path = depth / max(NdV, 0.25);
  float trans = exp(-path * 1.6);
  vec3 body = vec3(0.035, 0.05, 0.035) * (uAmb + uLightColor * max(uLightDir.y, 0.0) * 0.25);
  // Shallow water still darkens and tints the bed a little.
  float tint = 0.22 + 0.5 * (1.0 - trans);
  vec3 col = mix(body, refl, F);
  float alpha = clamp(F * 0.95 + tint, 0.0, 1.0);
  // Sunlight flickering through the ripples onto the stream bed.
  float caust = pow(abs(sin(dot(g, vec2(6.0, 4.0)) + vnoise(vWorld.xz * 3.5 - flow * uTime * speed) * 6.0)), 14.0);
  vec3 bedLight = uLightColor * max(uLightDir.y, 0.0) * caust * 0.07 * trans * (1.0 - still * 0.6);
  col += bedLight / max(alpha, 0.2);
  // Ripple crests catch the sky.
  col += uZenith * smoothstep(0.03, 0.09, length(slope)) * 0.35 * (1.0 - still);
  // Foam where the water hurries over steps.
  float fast = smoothstep(1.2, 3.0, speed);
  float along = vInfo.z - uTime * (0.8 + speed * 1.2);
  float streak = vnoise(vec2(along * 1.3, vInfo.w * 7.0)) * 0.65 + vnoise(vec2(along * 4.1, vInfo.w * 15.0 + 3.0)) * 0.35;
  float bubbles = vnoise(vWorld.xz * 9.0 - flow * uTime * (1.0 + speed) * 3.0);
  float foam = fast * smoothstep(0.5, 0.78, streak) * (0.55 + 0.45 * bubbles);
  foam += fast * smoothstep(0.82, 0.95, bubbles) * 0.5;
  foam = clamp(foam, 0.0, 0.85) * (1.0 - still) * smoothstep(0.02, 0.12, depth);
  vec3 foamCol = vec3(0.86, 0.9, 0.88) * (uAmb * 0.8 + uLightColor * max(uLightDir.y, 0.1) * 0.55);
  col = mix(col, foamCol, foam);
  alpha = max(alpha, foam * 0.8);
  // Soft shoreline.
  alpha *= smoothstep(0.0, 0.05, depth);
  // Snow lies on still winter ponds as ice.
  col = mix(col, vec3(0.75, 0.8, 0.85) * (uAmb + uLightColor * 0.5), uSnow * still * 0.65);
  alpha = max(alpha, uSnow * still * 0.9 * smoothstep(0.0, 0.05, depth));
  gl_FragColor = vec4(col, alpha);
  #include <fog_fragment>
}`;

export class Water {
  constructor(world, scene) {
    this.world = world;
    this.scene = scene;
    this.group = new THREE.Group(); this.group.name = 'water';
    scene.add(this.group);
    this.meshes = new Map();       // key -> mesh
    this.queue = [];
    this.last = null;
    this.uniforms = Object.assign({}, THREE.UniformsLib.fog, U, {
      uZenith: SKY.uZenith, uHorizon: SKY.uHorizon, uAmb: {value: new THREE.Color(0.3, 0.35, 0.4)},
      uTreeline: {value: new THREE.Color(0.02, 0.03, 0.02)}, uRain: {value: 0},
    });
    this.material = new THREE.ShaderMaterial({vertexShader: VERT, fragmentShader: FRAG, uniforms: this.uniforms,
      transparent: true, depthWrite: false, fog: true, side: THREE.DoubleSide});
    this.material.extensions = {};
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
    const n = b.x.length, across = [-1, -0.55, 0, 0.55, 1];
    const A = across.length;
    const pos = new Float32Array(n * A * 3), info = new Float32Array(n * A * 4), flow = new Float32Array(n * A * 3);
    let along = 0;
    for (let k = 0; k < n; k++) {
      const k0 = Math.max(0, k - 1), k1 = Math.min(n - 1, k + 1);
      let tx = b.x[k1] - b.x[k0], tz = b.z[k1] - b.z[k0];
      const tl = Math.hypot(tx, tz) || 1; tx /= tl; tz /= tl;
      const nx = -tz, nz = tx;
      if (k > 0) along += Math.hypot(b.x[k] - b.x[k - 1], b.z[k] - b.z[k - 1]);
      const kn = Math.min(n - 2, k);
      const speed = Math.min(3, Math.max(0.2, (b.level[kn] - b.level[kn + 1]) / 2.5 * 14 + 0.25));
      const half = b.width[k] + 0.55;
      const canopy = this.canopyAt(b.x[k], b.z[k]);
      for (let a = 0; a < A; a++) {
        const o = (k * A + a);
        const x = b.x[k] + nx * across[a] * half, z = b.z[k] + nz * across[a] * half;
        const y = b.level[k];
        const ground = this.world.heightAt(x, z);
        pos[o * 3] = x; pos[o * 3 + 1] = y; pos[o * 3 + 2] = z;
        info[o * 4] = speed; info[o * 4 + 1] = y - ground; info[o * 4 + 2] = along; info[o * 4 + 3] = across[a];
        flow[o * 3] = tx; flow[o * 3 + 1] = tz; flow[o * 3 + 2] = canopy;
      }
    }
    const idx = [];
    for (let k = 0; k < n - 1; k++) for (let a = 0; a < A - 1; a++) {
      const i0 = k * A + a, i1 = i0 + 1, i2 = i0 + A, i3 = i2 + 1;
      idx.push(i0, i2, i1, i1, i2, i3);
    }
    return this.finish(pos, info, flow, idx, (b.minX + b.maxX) / 2, (b.minZ + b.maxZ) / 2);
  }

  pondMesh(p) {
    const segs = p.lake ? 72 : 44, rings = p.lake ? 10 : 6;
    const count = 1 + segs * rings;
    const pos = new Float32Array(count * 3), info = new Float32Array(count * 4), flow = new Float32Array(count * 3);
    const canopy = this.canopyAt(p.x, p.z);
    const put = (o, x, z) => {
      const ground = this.world.heightAt(x, z);
      pos[o * 3] = x; pos[o * 3 + 1] = p.level; pos[o * 3 + 2] = z;
      info[o * 4] = 0; info[o * 4 + 1] = p.level - ground; info[o * 4 + 2] = 0; info[o * 4 + 3] = 0;
      flow[o * 3] = 0; flow[o * 3 + 1] = 0; flow[o * 3 + 2] = canopy;
    };
    put(0, p.x, p.z);
    for (let r = 1; r <= rings; r++) {
      const f = r / rings;
      const t = f < 0.75 ? f / 0.75 * 0.85 : 0.85 + (f - 0.75) / 0.25 * 0.33;   // denser near the shore
      for (let s = 0; s < segs; s++) {
        const a = s / segs * Math.PI * 2;
        const R = this.world.pondRadius(p, a) * t + (r === rings ? 0.8 : 0);
        put(1 + (r - 1) * segs + s, p.x + Math.cos(a) * R, p.z + Math.sin(a) * R);
      }
    }
    const idx = [];
    for (let s = 0; s < segs; s++) idx.push(0, 1 + (s + 1) % segs, 1 + s);
    for (let r = 1; r < rings; r++) for (let s = 0; s < segs; s++) {
      const a = 1 + (r - 1) * segs + s, b = 1 + (r - 1) * segs + (s + 1) % segs, c = a + segs, d = b + segs;
      idx.push(a, b, c, b, d, c);
    }
    return this.finish(pos, info, flow, idx, p.x, p.z);
  }

  finish(pos, info, flow, idx, cx, cz) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('aInfo', new THREE.BufferAttribute(info, 4));
    g.setAttribute('aFlow', new THREE.BufferAttribute(flow, 3));
    g.setIndex(idx);
    g.computeBoundingSphere();
    const m = new THREE.Mesh(g, this.material);
    m.renderOrder = 5;
    m.userData.cx = cx; m.userData.cz = cz;
    m.matrixAutoUpdate = false;
    return m;
  }

  dispose() {
    for (const m of this.meshes.values()) m.geometry.dispose();
    this.meshes.clear();
    this.scene.remove(this.group);
  }
}
