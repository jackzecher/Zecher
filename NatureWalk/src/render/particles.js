// Small things in the air, simulated entirely on the GPU in a box that
// wraps around the camera: rain, snow, falling leaves (or spring petals),
// sunlit motes drifting in the shafts of light, and fireflies on summer nights.
import * as THREE from 'three';
import {U} from './shared.js';

const HEAD = /* glsl */`
uniform float uTime;
uniform vec3 uCam;
uniform float uBox;
uniform float uAmount;
uniform vec3 uWind;
uniform vec3 uLightColor;
uniform vec3 uLightDir;
uniform vec3 uAmbient;
uniform vec3 uFogColor;
uniform float uFogDensity;
uniform float uGround;
attribute vec4 aSeed;
attribute vec2 aCorner;
varying vec2 vUv;
varying float vAlpha;
varying vec3 vColor;
vec3 nwWrap(vec3 p, float box){ return mod(p - uCam + box * 0.5, box) + uCam - box * 0.5; }
float nwFogFade(vec3 p){ return exp(-uFogDensity * 1.6 * length(p - uCam)); }
`;

const RAIN_VS = HEAD + /* glsl */`
void main(){
  if (aSeed.w > uAmount) { gl_Position = vec4(0.0, 0.0, -2.0, 1.0); return; }
  float speed = 7.0 + 2.5 * aSeed.y;
  vec3 vel = vec3(uWind.x * uWind.y * 2.2, -speed, uWind.z * uWind.y * 2.2);
  vec3 p = nwWrap(aSeed.xyz * uBox * vec3(1.0, 7.3, 1.0) + vel * uTime, uBox);
  vec3 axis = normalize(vel);
  vec3 toCam = normalize(uCam - p);
  vec3 side = normalize(cross(axis, toCam));
  float len = 0.32 + 0.25 * aSeed.z;
  vec3 w = p + side * aCorner.x * 0.011 + axis * aCorner.y * len;
  vUv = aCorner + 0.5;
  float d = length(p - uCam);
  vAlpha = smoothstep(0.4, 1.5, d) * (1.0 - smoothstep(uBox * 0.3, uBox * 0.5, d)) * nwFogFade(p);
  vColor = uAmbient * 1.1 + uLightColor * 0.25;
  gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
}`;
const RAIN_FS = /* glsl */`
varying vec2 vUv; varying float vAlpha; varying vec3 vColor;
void main(){
  float a = (1.0 - abs(vUv.x * 2.0 - 1.0)) * smoothstep(0.0, 0.4, vUv.y) * vAlpha * 0.5;
  gl_FragColor = vec4(vColor, a);
}`;

const SNOW_VS = HEAD + /* glsl */`
void main(){
  if (aSeed.w > uAmount) { gl_Position = vec4(0.0, 0.0, -2.0, 1.0); return; }
  float fall = 0.7 + 0.6 * aSeed.y;
  vec3 drift = vec3(uWind.x, 0.0, uWind.z) * uWind.y * 1.4;
  vec3 p = aSeed.xyz * uBox * vec3(1.0, 5.1, 1.0) + vec3(0.0, -fall, 0.0) * uTime + drift * uTime;
  p.x += sin(uTime * (0.7 + aSeed.z) + aSeed.x * 40.0) * 0.35;
  p.z += cos(uTime * (0.6 + aSeed.x) + aSeed.z * 40.0) * 0.35;
  p = nwWrap(p, uBox);
  vec4 mv = viewMatrix * vec4(p, 1.0);
  float size = 0.02 + 0.022 * aSeed.z;
  mv.xy += aCorner * size * 2.0;
  vUv = aCorner + 0.5;
  float d = length(p - uCam);
  vAlpha = smoothstep(0.3, 1.2, d) * (1.0 - smoothstep(uBox * 0.3, uBox * 0.5, d)) * nwFogFade(p);
  vColor = uAmbient * 0.9 + uLightColor * 0.35;
  gl_Position = projectionMatrix * mv;
}`;
const SOFT_FS = /* glsl */`
varying vec2 vUv; varying float vAlpha; varying vec3 vColor;
void main(){
  float r = length(vUv - 0.5) * 2.0;
  float a = smoothstep(1.0, 0.3, r) * vAlpha;
  if (a < 0.01) discard;
  gl_FragColor = vec4(vColor, a);
}`;

const LEAF_VS = HEAD + /* glsl */`
uniform float uPetals;
uniform float uAutumn;
varying float vKind;
void main(){
  if (aSeed.w > uAmount) { gl_Position = vec4(0.0, 0.0, -2.0, 1.0); return; }
  float fall = mix(0.6 + 0.6 * aSeed.y, 0.35 + 0.3 * aSeed.y, uPetals);
  float t = uTime + aSeed.w * 300.0;
  vec3 drift = vec3(uWind.x, 0.0, uWind.z) * (0.3 + uWind.y * 1.6);
  vec3 p = aSeed.xyz * uBox;
  p.xz += drift.xz * t;
  // Fall and wrap vertically between the ground and the crowns.
  float H = 15.0;
  p.y = uGround + 15.0 - mod(aSeed.y * H + fall * t, H);
  // Leaves swing like a pendulum as they fall.
  float sw = sin(t * (1.3 + aSeed.z) + aSeed.x * 20.0);
  p.x += sw * 0.45; p.z += cos(t * (1.1 + aSeed.x) + aSeed.z * 20.0) * 0.3;
  p = vec3(mod(p.x - uCam.x + uBox * 0.5, uBox) + uCam.x - uBox * 0.5, p.y, mod(p.z - uCam.z + uBox * 0.5, uBox) + uCam.z - uBox * 0.5);
  float ang = t * (2.0 + 3.0 * aSeed.z) + sw;
  float flip = cos(t * (1.7 + aSeed.y * 2.0));
  vec2 c = aCorner * vec2(abs(flip) * 0.85 + 0.15, 1.0);
  c = mat2(cos(ang), sin(ang), -sin(ang), cos(ang)) * c;
  vec4 mv = viewMatrix * vec4(p, 1.0);
  float size = mix(0.055 + 0.03 * aSeed.z, 0.018 + 0.01 * aSeed.z, uPetals);
  mv.xy += c * size * 2.0;
  vUv = aCorner + 0.5;
  float d = length(p - uCam);
  vAlpha = (1.0 - smoothstep(uBox * 0.32, uBox * 0.5, d)) * smoothstep(0.0, 1.0, p.y - uGround + 0.6) * nwFogFade(p);
  vec3 leaf = aSeed.x < 0.33 ? vec3(0.5, 0.2, 0.04) : aSeed.x < 0.66 ? vec3(0.55, 0.38, 0.06) : vec3(0.3, 0.12, 0.04);
  leaf = mix(vec3(0.22, 0.3, 0.07), leaf, uAutumn * 0.85 + 0.15);
  vec3 petal = aSeed.z < 0.6 ? vec3(0.85, 0.8, 0.78) : vec3(0.85, 0.62, 0.66);
  vec3 base = mix(leaf, petal, uPetals);
  // Light shines through a leaf turned toward the sun.
  float through = pow(max(dot(normalize(p - uCam), uLightDir), 0.0), 4.0) * 0.8;
  vColor = base * (uAmbient * 0.75 + uLightColor * (0.35 * abs(flip) + through));
  vKind = uPetals;
  gl_Position = projectionMatrix * mv;
}`;
const LEAF_FS = /* glsl */`
varying vec2 vUv; varying float vAlpha; varying vec3 vColor; varying float vKind;
void main(){
  vec2 q = vUv * 2.0 - 1.0;
  float shape = vKind > 0.5 ? length(q * vec2(1.0, 0.8)) : length(vec2(q.x * 1.8 / (1.15 - 0.5 * q.y), q.y));
  if (shape > 1.0 || vAlpha < 0.02) discard;
  float vein = smoothstep(0.08, 0.0, abs(q.x)) * 0.25 * (1.0 - vKind);
  gl_FragColor = vec4(vColor * (1.0 - vein), vAlpha);
}`;

const MOTE_VS = HEAD + /* glsl */`
uniform float uShafts;
void main(){
  if (aSeed.w > uAmount) { gl_Position = vec4(0.0, 0.0, -2.0, 1.0); return; }
  vec3 p = aSeed.xyz * uBox;
  p += vec3(sin(uTime * 0.11 + aSeed.w * 30.0), sin(uTime * 0.07 + aSeed.x * 30.0) * 0.6, cos(uTime * 0.09 + aSeed.y * 30.0)) * 0.8;
  p += vec3(uWind.x, 0.05, uWind.z) * uWind.y * uTime * 0.25;
  p = nwWrap(p, uBox);
  vec4 mv = viewMatrix * vec4(p, 1.0);
  float size = 0.006 + 0.008 * aSeed.z;
  mv.xy += aCorner * size * 2.0;
  vUv = aCorner + 0.5;
  float d = length(p - uCam);
  // Only visible when the sun is behind them: forward scattering.
  float fwd = pow(max(dot(normalize(p - uCam), uLightDir), 0.0), 10.0);
  vAlpha = fwd * smoothstep(0.4, 1.5, d) * (1.0 - smoothstep(uBox * 0.3, uBox * 0.5, d)) * uShafts;
  vColor = uLightColor * 2.2;
  gl_Position = projectionMatrix * mv;
}`;
const GLOW_FS = /* glsl */`
varying vec2 vUv; varying float vAlpha; varying vec3 vColor;
void main(){
  float r = length(vUv - 0.5) * 2.0;
  float a = (exp(-r * r * 9.0) + 0.25 * exp(-r * r * 2.0)) * vAlpha;
  if (a < 0.003) discard;
  gl_FragColor = vec4(vColor * a, 1.0);
}`;

const FIREFLY_VS = HEAD + /* glsl */`
void main(){
  if (aSeed.w > uAmount) { gl_Position = vec4(0.0, 0.0, -2.0, 1.0); return; }
  float t = uTime * (0.15 + 0.1 * aSeed.z);
  vec3 p = aSeed.xyz * uBox;
  p.x += sin(t * 3.1 + aSeed.w * 50.0) * 2.5 + sin(t * 7.3 + aSeed.y * 20.0) * 0.5;
  p.z += cos(t * 2.7 + aSeed.x * 50.0) * 2.5 + cos(t * 6.1 + aSeed.z * 20.0) * 0.5;
  p = nwWrap(p, uBox);
  p.y = uGround + 0.25 + aSeed.y * 2.2 + sin(t * 4.0 + aSeed.x * 9.0) * 0.3;
  vec4 mv = viewMatrix * vec4(p, 1.0);
  mv.xy += aCorner * 0.22;
  vUv = aCorner + 0.5;
  float blink = pow(max(0.0, sin(uTime * (0.7 + 0.5 * aSeed.z) + aSeed.w * 80.0)), 6.0);
  float d = length(p - uCam);
  vAlpha = blink * (1.0 - smoothstep(uBox * 0.3, uBox * 0.5, d));
  vColor = vec3(0.55, 1.0, 0.18) * 3.5;
  gl_Position = projectionMatrix * mv;
}`;

function quadField(count) {
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], 3));
  g.setAttribute('aCorner', new THREE.Float32BufferAttribute([-0.5, -0.5, 0.5, -0.5, 0.5, 0.5, -0.5, 0.5], 2));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  const seeds = new Float32Array(count * 4);
  for (let i = 0; i < seeds.length; i++) seeds[i] = Math.random();
  // Sort by the visibility threshold so a partial amount fills evenly.
  g.setAttribute('aSeed', new THREE.InstancedBufferAttribute(seeds, 4));
  g.instanceCount = count;
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e7);
  return g;
}

export class Particles {
  constructor(scene) {
    this.scene = scene;
    this.shared = {uCam: {value: new THREE.Vector3()}, uAmbient: {value: new THREE.Color()}, uGround: {value: 0}};
    const make = (name, count, box, vs, fs, opts = {}) => {
      const uniforms = Object.assign({}, U, this.shared, {uBox: {value: box}, uAmount: {value: 0}}, opts.uniforms || {});
      const m = new THREE.ShaderMaterial({vertexShader: vs, fragmentShader: fs, uniforms, transparent: true, depthWrite: false,
        blending: opts.additive ? THREE.AdditiveBlending : THREE.NormalBlending});
      const mesh = new THREE.Mesh(quadField(count), m);
      mesh.frustumCulled = false; mesh.renderOrder = 5; mesh.name = name; mesh.visible = false;
      scene.add(mesh);
      return mesh;
    };
    this.rain = make('rain', 5000, 26, RAIN_VS, RAIN_FS);
    this.snow = make('snow', 3500, 26, SNOW_VS, SOFT_FS);
    this.leaves = make('leaves', 420, 24, LEAF_VS, LEAF_FS, {uniforms: {uPetals: {value: 0}}});
    this.motes = make('motes', 500, 14, MOTE_VS, GLOW_FS, {additive: true, uniforms: {uShafts: {value: 0}}});
    this.fireflies = make('fireflies', 220, 34, FIREFLY_VS, GLOW_FS, {additive: true});
    this.all = [this.rain, this.snow, this.leaves, this.motes, this.fireflies];
    this.leafLevel = 0; this.fireflyLevel = 0;
  }

  // `s` holds the local landscape around the walker.
  update(dt, camera, env, s) {
    this.shared.uCam.value.copy(camera.position);
    this.shared.uAmbient.value.copy(env.ambientSky).multiplyScalar(env.ambientIntensity);
    this.shared.uGround.value = s.ground;
    const set = (mesh, amount) => { mesh.material.uniforms.uAmount.value = amount; mesh.visible = amount > 0.002; };
    set(this.rain, env.rain * (1 - 0.35 * s.forest));
    set(this.snow, env.snowing * (1 - 0.25 * s.forest));
    // Leaves fall all year under broadleaf trees, most of all in an autumn wind.
    const season = env.season;
    const broadleaf = s.forest * (1 - s.conifer);
    const leaf = broadleaf * ({autumn: 0.55, summer: 0.04, spring: 0.06, winter: 0.015}[season]) * (0.5 + 1.2 * env.state.wind) * (1 - env.rain * 0.5);
    this.leafLevel += (leaf - this.leafLevel) * Math.min(1, dt * 0.3);
    this.leaves.material.uniforms.uPetals.value = season === 'spring' ? 1 : 0;
    set(this.leaves, this.leafLevel);
    // Motes glitter in shafts of sun under the trees and over still water.
    const sunny = env.state.sun * Math.max(0, Math.min(1, (env.elevation - 2) / 10));
    this.motes.material.uniforms.uShafts.value = sunny * (0.35 + 0.65 * s.forest) * (1 - env.rain);
    set(this.motes, sunny > 0.05 ? 0.7 : 0);
    // Fireflies: warm, still summer nights near grass and woodland edges.
    const warmNight = season === 'summer' && env.elevation < -3 && env.rain < 0.1 ? 1 : 0;
    const ff = warmNight * (0.35 + 0.65 * Math.min(1, s.edge)) * (1 - env.state.wind * 0.6);
    this.fireflyLevel += (ff - this.fireflyLevel) * Math.min(1, dt * 0.2);
    set(this.fireflies, this.fireflyLevel);
  }

  dispose() { for (const m of this.all) { this.scene.remove(m); m.geometry.dispose(); m.material.dispose(); } }
}
