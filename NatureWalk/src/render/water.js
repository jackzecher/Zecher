// Brooks and ponds: ribbons and discs laid on the carved channels, shaded
// with flowing ripples, sky and treeline reflections, depth-based clarity
// and foam where the water hurries.
import * as THREE from 'three';
import {U} from './shared.js';
import {SKY} from './sky.js';
import {PondReflection} from './pond-reflection.js';
import {brookBankWidth, brookSurface} from '../world/worldgen.js';
import {channelX, STREAM_SAMPLE_STEP} from '../world/drainage.js';
import {makeSpray, sprayMaterial} from './water-spray.js';

const VERT = /* glsl */`
#include <common>
attribute vec4 aInfo;      // speed, depth, along (m), across (-1..1)
attribute vec3 aFlow;      // flow dir xz, canopy
attribute vec4 aCascade;   // falling sheet, impact turbulence, runoff riffle, rock wake
uniform float uTime;
varying vec3 vWorld; varying vec4 vInfo; varying vec3 vFlow; varying vec4 vCascade;
#include <fog_pars_vertex>
void main() {
  vInfo = aInfo; vFlow = aFlow; vCascade = aCascade;
  vec3 p = position;
  float edge = 1.0 - smoothstep(0.60, 1.0, abs(aInfo.w));
  float running = min(1.0, length(aFlow.xy));
  float wave = sin(dot(p.xz, vec2(8.1, 10.7)) - uTime * 2.8) * 0.006
             + sin(dot(p.xz, vec2(-17.2, 13.1)) + uTime * 4.3) * 0.003;
  p.y += wave * smoothstep(0.015, 0.14, aInfo.y) * mix(0.55, 1.0, running * edge);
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
varying vec3 vWorld; varying vec4 vInfo; varying vec3 vFlow; varying vec4 vCascade;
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
  float amp = mix(0.023 + 0.019 * speed, 0.007 + 0.016 * paws, still);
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
  // The riffle stays over a bedrock step. Small crests and foam move
  // through it and fan across the wider, deeper water below.
  float runoff = vCascade.z;
  float brokenCrest = 0.0;
  if (runoff > 0.0) {
    vec2 downstream = normalize(flow);
    vec2 acrossFlow = vec2(-downstream.y, downstream.x);
    vec2 wake = vec2(vInfo.z * 4.7 - uTime * (2.7 + speed), vInfo.w * 3.9);
    float bend = vnoise(vec2(wake.y * 0.56, wake.x * 0.26));
    wake.x += bend * 1.55 + abs(vInfo.w) * 1.75;
    vec2 chop = grad(wake) * 0.69 + grad(wake * 2.29 + 2.0) * 0.31;
    float detail = runoff * (1.0 - smoothstep(14.0, 34.0, dist));
    slope += detail * (downstream * chop.x * 0.23 + acrossFlow * chop.y * 0.18);
    float pieces = vnoise(wake * vec2(1.32, 1.75) + 13.9);
    brokenCrest = smoothstep(0.49, 0.83, pieces + chop.x * 0.17) * runoff;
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
  float F = 0.024 + mix(0.976, 0.77, roughCurrent) * pow(1.0 - NdV, 4.5) * (1.0 - 0.39 * runoff);
  F *= 1.0 - 0.56 * vCascade.x - 0.21 * vCascade.y;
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
  // Transmittance decays along the actual underwater path. A pond falls
  // away into absorption, while shallow riffles reveal sorted gravel.
  float path = depth / max(NdV, 0.20);
  float absorption = mix(1.55, 2.32, still);
  float trans = exp(-path * absorption);
  float tint = mix(0.11, 0.96, 1.0 - trans);
  float alpha = F + (1.0 - F) * tint;
  vec3 body = mix(vec3(0.037, 0.063, 0.052), vec3(0.022, 0.044, 0.038), still)
    * (uAmb + uLightColor * max(uLightDir.y, 0.0) * sunlit * 0.32);
  vec3 col = (refl * F + body * (1.0 - F) * tint) / max(alpha, 0.001);

  vec3 Half = normalize(V + uLightDir);
  float sparkle = pow(max(dot(N, Half), 0.0), mix(110.0, 290.0, still));
  col += uLightColor * sparkle * (0.12 + 0.43 * riffle) * sunlit;
  col += mix(uZenith, uHorizon, 0.72) * brightFace * riffle * (0.030 + 0.094 * sunlit);

  // Small fragmented pockets of foam are generated by turbulence rather
  // than a continuous white stripe down the middle of a laminar reach.
  float along = vInfo.z - uTime * (0.52 + speed * 1.32);
  vec2 eddy = vec2(along * 8.3, vInfo.w * 21.0);
  float cluster = vnoise(vec2(along * 2.1, vInfo.w * 6.4));
  eddy.y += vnoise(vec2(along * 3.3, vInfo.w * 3.7)) * 3.5;
  float membrane = abs(vnoise(eddy) - 0.53);
  float lace = (1.0 - smoothstep(0.014, 0.071, membrane)) * smoothstep(0.48, 0.76, cluster);
  float bubbles = vnoise(eddy * 2.1 + 3.7);
  float rapid = smoothstep(1.4, 2.85, speed) * (1.0 - still);
  float foam = (rapid * (0.14 + 0.52 * runoff + 0.34 * vCascade.w) * lace + brokenCrest * 0.21 * bubbles)
    * smoothstep(0.024, 0.17, depth);
  vec3 foamCol = vec3(0.77, 0.83, 0.81) * (uAmb * 0.87 + uLightColor * max(uLightDir.y, 0.0) * sunlit * 0.42);
  col = mix(col, foamCol, clamp(foam, 0.0, 0.70));
  alpha = max(alpha, foam * 0.74);

  if (max(vCascade.x, vCascade.y) > 0.0) {
    float across = vInfo.w;
    float rushing = vInfo.z - uTime * (2.7 + speed);
    float wobble = vnoise(vec2(vInfo.z * 0.92, across * 4.2));
    float twist = across * 9.3 + (wobble - 0.5) * 1.4;
    float ropes = vnoise(vec2(twist, rushing * 3.1));
    float wisps = vnoise(vec2(twist * 2.14 - rushing * 0.44, rushing * 7.7 + 3.3));
    float head = vnoise(vec2(twist * 0.45, vWorld.x * 0.51 + vWorld.z * 0.37));
    float rills = smoothstep(0.41, 0.82, ropes * 0.46 + wisps * 0.24 + head * 0.30);
    float threads = rills * (1.0 - 0.63 * vCascade.w) * (1.0 - smoothstep(0.56, 1.0, abs(across)));
    float churn = smoothstep(0.31, 0.71, bubbles * 0.52 + lace * 0.41 + head * 0.19);
    float poolFoam = vCascade.y * churn * (0.47 + 0.39 * vCascade.w);
    float aerated = clamp(vCascade.x * (0.08 + threads * 0.57) + poolFoam, 0.0, 0.84);
    col = mix(col, foamCol * (0.73 + 0.23 * wisps), aerated);
    alpha = max(alpha, aerated * 0.91);
    alpha *= mix(1.0, 0.42 + 0.56 * threads, vCascade.x * (1.0 - poolFoam));
  }
  // A thin edge at the waterline catches the sky in grazing views.
  float edge = (1.0 - smoothstep(0.020, 0.093, depth)) * smoothstep(0.003, 0.018, depth);
  col += uHorizon * edge * pow(1.0 - NdV, 3.0) * 0.16;
  alpha *= smoothstep(0.0, 0.036, depth);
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
    this.sprayMaterial = sprayMaterial();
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

  prepareReflection(renderer, camera, time, target, hdr, enabled, economical = false, prepareView) {
    if (!enabled) { this.reflection.body = null; return; }
    this.reflection.prepare(renderer, this.scene, camera, this.group, this.meshes.values(), time, target.width, target.height, hdr, economical, prepareView);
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
        if (!want.has(k) && Math.hypot(m.userData.cx - x, m.userData.cz - z) > 600) { this.group.remove(m); this.disposeMesh(m); this.meshes.delete(k); }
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
    const n = b.x.length, across = [-1, -0.85, -0.62, -0.39, -0.17, 0, 0.19, 0.41, 0.64, 0.84, 1];
    const A = across.length;
    const rows = [];
    for (let k = 0; k < n - 1; k++) {
      const count = b.falls[k] ? 15 : b.runout[k] > 0.16 ? 5 : 2;
      for (let i = 0; i < count; i++) rows.push([k, i / count]);
    }
    rows.push([n - 2, 1]);
    const length = rows.length;
    const pos = new Float32Array(length * A * 3), info = new Float32Array(length * A * 4), flow = new Float32Array(length * A * 3);
    const cascade = new Float32Array(length * A * 4), hidden = new Uint8Array(length);
    let along = 0, px, py, pz;
    for (let row = 0; row < length; row++) {
      const [k, t] = rows[row];
      const mix = arr => arr[k] + (arr[k + 1] - arr[k]) * t;
      const prev = Math.max(0, k - 1), next = Math.min(n - 1, k + 2);
      let tx = (b.x[k + 1] - b.x[prev]) * (1 - t) + (b.x[next] - b.x[k]) * t;
      let tz = (b.z[k + 1] - b.z[prev]) * (1 - t) + (b.z[next] - b.z[k]) * t;
      const tl = Math.hypot(tx, tz) || 1; tx /= tl; tz /= tl;
      const cx = mix(b.x), cz = mix(b.z), y = brookSurface(b, k, t);
      if (!b.side && (row === 0 || row === length - 1)) {
        tx = channelX(this.world.seed, b.lane, cz + STREAM_SAMPLE_STEP)
          - channelX(this.world.seed, b.lane, cz - STREAM_SAMPLE_STEP);
        const scale = Math.hypot(tx, STREAM_SAMPLE_STEP * 2);
        tx /= scale; tz = STREAM_SAMPLE_STEP * 2 / scale;
      }
      const nx = -tz, nz = tx;
      if (b.pond) {
        const dx = cx - b.pond.x, dz = cz - b.pond.z;
        const inside = Math.hypot(dx, dz) < this.world.pondRadius(b.pond, Math.atan2(dz, dx)) - 0.17;
        hidden[row] = inside && y <= b.pond.level + 0.02;
      }
      if (row > 0) along += Math.hypot(cx - px, y - py, cz - pz);
      px = cx; py = y; pz = cz;
      const drop = b.falls[k], landed = b.falls[k - 1];
      const rock = b.cascadeRocks.get(k) || b.cascadeRocks.get(k - 1);
      const falling = drop ? THREE.MathUtils.smoothstep(t, 0.20, 0.57) * (1 - THREE.MathUtils.smoothstep(t, 0.80, 1)) : 0;
      const impact = (drop ? THREE.MathUtils.smoothstep(t, 0.74, 1) : 0)
        + (landed ? (1 - THREE.MathUtils.smoothstep(t, 0.15, 0.81)) * 0.96 : 0);
      const runoff = b.runout[k] * THREE.MathUtils.smoothstep(t, 0.10, 0.48) * (1 - THREE.MathUtils.smoothstep(t, 0.78, 1));
      const speed = Math.min(3, (b.level[k] - b.level[k + 1]) / 2.5 * 13 + 0.24 + 0.23 / (b.width[k] + 0.5));
      const canopy = this.canopyAt(cx, cz), skew = mix(b.skew);
      for (let a = 0; a < A; a++) {
        const o = row * A + a;
        const side = across[a], edgeWidth = brookBankWidth(b, k, t, Math.sign(side));
        const channel = side * edgeWidth;
        const ahead = rock ? (cx - rock.x) * tx + (cz - rock.z) * tz : -1;
        const eddy = rock ? (1 - THREE.MathUtils.smoothstep(Math.abs(channel - rock.across), rock.size * 0.16,
          rock.size * (0.78 + Math.max(0, ahead) * 0.37)))
          * THREE.MathUtils.smoothstep(ahead, -rock.size * 1.22, rock.size * 0.24)
          * (1 - THREE.MathUtils.smoothstep(ahead, 0.48, 2.1)) : 0;
        const split = rock ? THREE.MathUtils.clamp((channel - rock.across) / (0.8 * rock.size), -1, 1) * rock.size * 0.38 * eddy : 0;
        const offset = channel * (1 - falling * (0.24 + side * 0.15)) + skew * edgeWidth * falling * 0.36
          + split * (1 - side ** 2);
        const x = cx + nx * offset, z = cz + nz * offset;
        const ground = this.world.heightAt(x, z);
        const lip = Math.sin(side * 8.3 + b.id % 11 + t * 1.43) * 0.65 + 0.35 * Math.sin(side * 15.9 - t * 3.4);
        const roll = falling * Math.min(drop * 0.073, 0.25) * lip;
        pos[o * 3] = x; pos[o * 3 + 1] = y + 0.012 + roll; pos[o * 3 + 2] = z;
        info[o * 4] = speed; info[o * 4 + 1] = Math.abs(side) === 1 && !falling ? 0 : Math.max(falling * 0.062, y - ground);
        info[o * 4 + 2] = b.side ? along : cz; info[o * 4 + 3] = across[a];
        flow[o * 3] = tx; flow[o * 3 + 1] = tz; flow[o * 3 + 2] = canopy;
        cascade[o * 4] = falling; cascade[o * 4 + 1] = Math.min(1, impact); cascade[o * 4 + 2] = runoff; cascade[o * 4 + 3] = eddy;
      }
    }
    const idx = [];
    for (let k = 0; k < length - 1; k++) {
      if (hidden[k] && hidden[k + 1]) continue;
      for (let a = 0; a < A - 1; a++) {
        const i0 = k * A + a, i1 = i0 + 1, i2 = i0 + A, i3 = i2 + 1;
        idx.push(i0, i2, i1, i1, i2, i3);
      }
    }
    const mesh = this.finish(pos, info, flow, idx, (b.minX + b.maxX) / 2, (b.minZ + b.maxZ) / 2, cascade);
    const spray = makeSpray(b, this.sprayMaterial);
    if (spray) {
      mesh.add(spray);
      mesh.userData.spray = spray;
    }
    return mesh;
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

  finish(pos, info, flow, idx, cx, cz, cascade = new Float32Array(pos.length / 3 * 4)) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('aInfo', new THREE.BufferAttribute(info, 4));
    g.setAttribute('aFlow', new THREE.BufferAttribute(flow, 3));
    g.setAttribute('aCascade', new THREE.BufferAttribute(cascade, 4));
    g.setIndex(idx);
    g.computeBoundingSphere();
    const m = new THREE.Mesh(g, this.material);
    m.onBeforeRender = () => this.bindSurface(m);
    m.renderOrder = 5;
    m.userData.cx = cx; m.userData.cz = cz;
    m.matrixAutoUpdate = false;
    return m;
  }

  disposeMesh(mesh) {
    mesh.geometry.dispose();
    mesh.userData.spray?.geometry.dispose();
  }

  dispose() {
    for (const m of this.meshes.values()) this.disposeMesh(m);
    this.meshes.clear();
    this.reflection.dispose();
    this.material.dispose();
    this.sprayMaterial.dispose();
    this.scene.remove(this.group);
  }
}
