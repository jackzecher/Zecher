// Butterflies over sunny meadows and flowers, dragonflies patrolling the
// water, and rings where a fish rises on a still pond.
import * as THREE from 'three';
import {patch} from '../render/shared.js';
import {Rng, clamp, lerp, smoothstep} from '../core/random.js';
import {insectGeometry} from './insect-geometry.js';

// id, wing pattern index, seasons, weight, rarity id
const BUTTERFLIES = [
  {id: 'butterfly-white', pattern: 0, seasons: ['spring', 'summer', 'autumn'], w: 4},
  {id: 'butterfly-brimstone', pattern: 1, seasons: ['spring', 'summer'], w: 2},
  {id: 'butterfly-peacock', pattern: 2, seasons: ['spring', 'summer', 'autumn'], w: 2},
  {id: 'butterfly-orange-tip', pattern: 3, seasons: ['spring'], w: 2},
  {id: 'butterfly-blue', pattern: 4, seasons: ['summer'], w: 1.5},
  {id: 'butterfly-red-admiral', pattern: 5, seasons: ['summer', 'autumn'], w: 1.2},
  {id: 'butterfly-swallowtail', pattern: 6, seasons: ['summer'], w: 0.015},
];

const SCALE_PIGMENT = /* glsl */`
vec3 nwWingPigment(vec2 p, float hind, int pattern) {
  float tip = smoothstep(0.73, 1.05, p.x + p.y * 0.25);
  float dotMark = 1.0 - smoothstep(0.032, 0.064, length(p - vec2(0.70, 0.19)));
  float rim = smoothstep(0.79, 1.08, p.x - min(0.0, p.y + 0.26) * 1.27);
  if (pattern == 0) return mix(vec3(0.93, 0.90, 0.78), vec3(0.042, 0.040, 0.032), tip * (1.0 - hind) + dotMark * 0.89);
  if (pattern == 1) return mix(vec3(0.66, 0.76, 0.23), vec3(0.49, 0.24, 0.067), dotMark * 0.80 + rim * 0.15);
  if (pattern == 2) {
    vec2 eye = mix(vec2(0.80, 0.294), vec2(0.635, -0.36), hind);
    float r = length((p - eye) * vec2(1.0, 1.19));
    vec3 red = mix(vec3(0.48, 0.11, 0.045), vec3(0.22, 0.042, 0.017), rim);
    red = mix(red, vec3(0.59, 0.46, 0.24), 1.0 - smoothstep(0.138, 0.18, r));
    red = mix(red, vec3(0.09, 0.11, 0.23), 1.0 - smoothstep(0.100, 0.126, r));
    return mix(red, vec3(0.017, 0.014, 0.015), 1.0 - smoothstep(0.060, 0.077, r));
  }
  if (pattern == 3) {
    vec3 white = mix(vec3(0.92, 0.87, 0.73), vec3(0.82, 0.23, 0.032), tip * (1.0 - hind));
    return mix(white, vec3(0.13, 0.12, 0.095), dotMark * 0.72);
  }
  if (pattern == 4) return mix(mix(vec3(0.123, 0.29, 0.52), vec3(0.034, 0.061, 0.12), rim * 0.91),
    vec3(0.72, 0.74, 0.70), smoothstep(0.76, 0.97, rim));
  if (pattern == 5) {
    float band = 1.0 - smoothstep(0.048, 0.096, abs(p.x - p.y * 0.45 - 0.58));
    float spots = 1.0 - smoothstep(0.027, 0.063, length(p - vec2(0.914, 0.292)));
    spots = max(spots, 1.0 - smoothstep(0.025, 0.053, length(p - vec2(0.876, 0.398))));
    vec3 red = mix(vec3(0.039, 0.026, 0.023), vec3(0.68, 0.088, 0.028), mix(band, rim, hind));
    return mix(red, vec3(0.92, 0.89, 0.78), spots * (1.0 - hind));
  }
  float veins = 0.14 + 0.10 * pow(max(0.0, cos(asin(p.y / max(0.16, length(p))) * 15.0)), 7.0);
  return mix(vec3(0.83, 0.71, 0.31), vec3(0.044, 0.049, 0.046), max(rim, veins));
}
`;

function insectMaterial(clearWing = false) {
  const material = new THREE.MeshStandardMaterial({side: THREE.DoubleSide, transparent: clearWing,
    depthWrite: !clearWing, roughness: clearWing ? 0.32 : 0.79, forceSinglePass: true});
  return patch(material, {key: clearWing ? 'insect-membrane' : 'insect-cuticle',
    vertexHead: `attribute vec4 aFly; attribute vec2 aMarking; attribute vec2 aSegment;
      varying vec4 vMarking; varying vec2 vInsect;
      vec3 nwInsectPose(vec3 p, bool normalOnly) {
        if (abs(aSegment.y) < 0.5) return p;
        float hind = step(4.5, aSegment.x), side = aSegment.y;
        vec3 hinge = vec3(side * 0.071, 0.027 - hind * 0.017, 0.109 - hind * 0.17);
        vec3 v = normalOnly ? p : p - hinge;
        v.x *= side;
        float beat = aFly.x - hind * mix(0.16, 0.67, aFly.z) - v.x * 0.43;
        float lift = mix((0.41 + 0.52 * sin(beat)) * aFly.y + 0.06, sin(beat) * 0.45, aFly.z);
        float sweep = sin(beat + 0.52) * (aFly.z * 0.09 + hind * 0.19) + 0.11 * hind;
        float c = cos(sweep), s = sin(sweep);
        v.xz = vec2(c * v.x + s * v.z, c * v.z - s * v.x);
        c = cos(lift); s = sin(lift);
        v.xy = vec2(c * v.x - s * v.y, s * v.x + c * v.y);
        if (!normalOnly && aFly.z < 0.5 && aFly.w > 5.5) {
          float tail = exp(-pow((p.x * side - 0.64) * 12.0, 2.0));
          v.z -= hind * tail * 0.24 * (1.0 - smoothstep(-0.52, -0.31, p.z));
        }
        v.x *= side;
        return normalOnly ? normalize(v) : v + hinge;
      }`,
    fragmentHead: 'varying vec4 vMarking; varying vec2 vInsect;' + SCALE_PIGMENT,
    vertex: [['#include <beginnormal_vertex>', '#include <beginnormal_vertex>\n objectNormal = nwInsectPose(objectNormal, true);'],
      ['#include <begin_vertex>', `#include <begin_vertex>
        transformed = nwInsectPose(transformed, false);
        vMarking = vec4(aMarking, aSegment);
        vInsect = aFly.zw;
      `]],
    fragment: [['#include <color_fragment>', `#include <color_fragment>
      vec2 p = vMarking.xy;
      float kind = vMarking.z;
      float detail = nwNoise(vec2(p.x * 172.0 + 14.0, p.y * 103.0));
      if (kind > 3.5) {
        float hind = step(4.5, kind);
        if (vInsect.x < 0.5) {
          vec3 pigment = nwWingPigment(p, hind, int(vInsect.y + 0.5));
          float vein = pow(max(0.0, cos(atan(p.y + 0.10 - 0.16 * hind, p.x + 0.04) * 23.0)), 12.0);
          diffuseColor.rgb *= pigment * (0.83 + 0.25 * detail - 0.10 * vein);
        } else {
          float mid = mix(0.082, -0.120, hind);
          float web = (p.y - mid) * 25.0;
          float longVein = pow(1.0 - abs(sin(web + 1.6 * p.x * p.x)), 11.0);
          float crossVein = pow(1.0 - abs(sin(p.x * 73.0 + web * 0.48 + detail * 0.37)), 10.0);
          float vein = max(longVein, crossVein * (0.37 + 0.63 * detail));
          float stigma = smoothstep(0.79, 0.83, p.x) * (1.0 - smoothstep(0.91, 0.953, p.x))
            * smoothstep(mid + 0.020, mid + 0.071, p.y);
          diffuseColor.rgb *= mix(vec3(0.75, 0.77, 0.72), vec3(0.091, 0.073, 0.056), max(vein * 0.53, stigma));
          diffuseColor.a = 0.13 + 0.50 * vein + 0.27 * stigma;
        }
      } else if (kind > 1.5 && kind < 2.5) {
        float facet = nwHash(floor(vec2(p.x * 34.0, p.y * 57.0)));
        diffuseColor.rgb *= (vInsect.x > 0.5 ? vec3(0.18, 0.103, 0.041) : vec3(0.033, 0.027, 0.020))
          * (0.62 + 0.59 * facet);
      } else {
        vec3 cuticle = vInsect.x > 0.5 ? mix(vec3(0.29, 0.159, 0.046), vec3(0.53, 0.104, 0.041), step(2.5, kind))
          : vec3(0.074, 0.066, 0.043);
        diffuseColor.rgb *= cuticle * (0.67 + 0.46 * detail);
      }
    `], ['#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
      if (vMarking.z > 1.5 && vMarking.z < 2.5) roughnessFactor = 0.25;`]]});
}

function ringMaterial() {
  return new THREE.ShaderMaterial({transparent: true, depthWrite: false,
    uniforms: {uSky: {value: new THREE.Color()}},
    vertexShader: `attribute vec2 aRing; varying vec2 vUv; varying vec2 vRing;
      void main(){ vUv = uv; vRing = aRing; vec3 p = position * aRing.x; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(p, 1.0); }`,
    fragmentShader: `uniform vec3 uSky; varying vec2 vUv; varying vec2 vRing;
      void main(){
        float r = length(vUv - 0.5) * 2.0;
        float ring = smoothstep(0.1, 0.0, abs(r - 0.9)) + 0.6 * smoothstep(0.08, 0.0, abs(r - 0.62)) * step(0.3, vRing.y);
        float a = ring * vRing.y * 0.55;
        if (a < 0.01) discard;
        gl_FragColor = vec4(uSky, a);
      }`});
}

export class Insects {
  constructor(app) {
    this.app = app;
    this.rng = new Rng((app.seed ^ 0x1b5ec7) >>> 0);
    this.cap = 24;
    const cuticle = insectMaterial();
    this.materials = [cuticle, insectMaterial(true)];
    this.models = [false, true].map(dragonfly => {
      const g = insectGeometry(dragonfly);
      g.setAttribute('aFly', new THREE.InstancedBufferAttribute(new Float32Array(this.cap * 4), 4).setUsage(THREE.DynamicDrawUsage));
      const mesh = new THREE.InstancedMesh(g, [cuticle, this.materials[Number(dragonfly)]], this.cap);
      mesh.name = dragonfly ? 'Dragonflies' : 'Butterflies';
      mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      mesh.frustumCulled = false; mesh.count = 0;
      app.scene.add(mesh);
      return mesh;
    });
    const rg = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
    rg.setAttribute('aRing', new THREE.InstancedBufferAttribute(new Float32Array(8 * 2), 2).setUsage(THREE.DynamicDrawUsage));
    this.rings = new THREE.InstancedMesh(rg, ringMaterial(), 8);
    this.rings.frustumCulled = false; this.rings.count = 0; this.rings.renderOrder = 4;
    app.scene.add(this.rings);
    this.flies = [];
    this.ripples = [];
    this.timers = {butterfly: 2, dragonfly: 3, fish: 8};
    this.m = new THREE.Matrix4(); this.q = new THREE.Quaternion(); this.e = new THREE.Euler(0, 0, 0, 'YXZ'); this.v = new THREE.Vector3(); this.sc = new THREE.Vector3();
    this.s = {};
  }

  update(dt) {
    const app = this.app, env = app.env, w = app.walker;
    const T = this.timers;
    for (const k in T) T[k] -= dt;
    const warm = env.season === 'summer' ? 1 : env.season === 'spring' ? 0.75 : env.season === 'autumn' ? 0.35 : 0;
    const sunny = env.state.sun * smoothstep(8, 22, env.elevation) * (1 - env.rain) * (1 - smoothstep(0.4, 0.9, env.state.wind));
    const q = app.world.sample(w.x, w.z, this.s);
    if (T.butterfly <= 0) {
      T.butterfly = this.rng.range(3, 9);
      const max = Math.round(5 * warm * sunny * (0.3 + 0.7 * q.open));
      if (this.count(0) < max) this.spawnButterfly();
    }
    if (T.dragonfly <= 0) {
      T.dragonfly = this.rng.range(4, 10);
      const water = q.waterEdge < 25;
      if (water && env.season === 'summer' && sunny > 0.3 && this.count(1) < 3) this.spawnDragonfly();
    }
    if (T.fish <= 0) {
      T.fish = this.rng.range(5, 18);
      this.fishRise(env);
    }
    for (const f of this.flies) (f.kind ? this.dragonfly : this.butterfly).call(this, f, dt);
    this.flies = this.flies.filter(f => !f.gone);
    for (const r of this.ripples) r.t += dt;
    this.ripples = this.ripples.filter(r => r.t < 3.2);
    this.write(env);
  }

  count(kind) { let n = 0; for (const f of this.flies) if (f.kind === kind) n++; return n; }

  spawnButterfly() {
    const app = this.app, w = app.walker, env = app.env;
    const choices = BUTTERFLIES.filter(b => b.seasons.includes(env.season));
    if (!choices.length) return;
    const type = choices[this.rng.weighted(choices.map(b => b.w))];
    for (let k = 0; k < 6; k++) {
      const a = w.yaw + this.rng.range(-1.4, 1.4), d = this.rng.range(8, 22);
      const x = w.x - Math.sin(a) * d, z = w.z - Math.cos(a) * d;
      const s = app.world.sample(x, z, {});
      if (s.water !== undefined || s.forest > 0.6) continue;
      const g = app.world.heightAt(x, z);
      this.flies.push({kind: 0, type, p: new THREE.Vector3(x, g + this.rng.range(0.4, 1.4), z), vel: new THREE.Vector3(), target: null, phase: this.rng.range(0, 6),
        rest: 0, life: this.rng.range(30, 80), yaw: this.rng.range(0, 6.28), seen: false, flap: 1});
      return;
    }
  }

  spawnDragonfly() {
    const app = this.app, w = app.walker;
    // Over the nearest open water.
    let spot = null;
    const nb = app.world.nearestBrook(w.x, w.z, 30);
    if (app.nearPond && app.nearPond.dist < 25) {
      const p = app.nearPond.pond, a = this.rng.range(0, 6.28), R = app.world.pondRadius(p, a) * this.rng.range(0.3, 0.85);
      spot = {x: p.x + Math.cos(a) * R, z: p.z + Math.sin(a) * R, y: p.level};
    } else if (nb) spot = {x: nb.brook.x[nb.index], z: nb.brook.z[nb.index], y: nb.brook.level[nb.index]};
    if (!spot) return;
    this.flies.push({kind: 1, type: {id: 'dragonfly', pattern: 0}, p: new THREE.Vector3(spot.x, spot.y + this.rng.range(0.5, 1.4), spot.z), home: spot, vel: new THREE.Vector3(),
      target: null, phase: 0, rest: this.rng.range(0.5, 2), life: this.rng.range(40, 90), yaw: this.rng.range(0, 6.28), seen: false});
  }

  butterfly(f, dt) {
    const app = this.app, w = app.walker;
    f.life -= dt;
    const d = Math.hypot(f.p.x - w.x, f.p.z - w.z);
    if (f.life < 0 || d > 45) { f.gone = true; return; }
    if (f.rest > 0) {
      // Settled on a flower: wings open and close slowly.
      f.rest -= dt;
      f.flap = 0.35; f.phase += dt * 1.5;
      if (d < 3.5 && w.speed > 0.2) f.rest = 0;
      this.seen(f, d);
      return;
    }
    if (!f.target || f.p.distanceTo(f.target) < 0.4) {
      // Wander to a new spot nearby; sometimes come down to rest.
      const a = this.rng.range(0, 6.28), r = this.rng.range(1.5, 5);
      const tx = f.p.x + Math.cos(a) * r, tz = f.p.z + Math.sin(a) * r;
      const g = app.world.heightAt(tx, tz);
      const land = this.rng.chance(0.18);
      f.target = new THREE.Vector3(tx, g + (land ? 0.35 : this.rng.range(0.4, 1.8)), tz);
      f.landing = land;
    }
    // Erratic, bobbing flight.
    const to = this.v.copy(f.target).sub(f.p);
    const dist = to.length();
    if (f.landing && dist < 0.45) { f.rest = this.rng.range(3, 12); f.target = null; return; }
    to.normalize().multiplyScalar(1.2);
    f.vel.lerp(to, Math.min(1, dt * 2));
    f.vel.x += (this.rng.next() - 0.5) * 6 * dt; f.vel.z += (this.rng.next() - 0.5) * 6 * dt;
    f.vel.y += Math.sin(f.phase * 0.5) * 1.5 * dt;
    if (d < 3 && w.speed > 0.2) { f.vel.x += (f.p.x - w.x) / d * 2 * dt; f.vel.z += (f.p.z - w.z) / d * 2 * dt; f.vel.y += 1 * dt; }
    f.p.addScaledVector(f.vel, dt);
    const g = app.world.heightAt(f.p.x, f.p.z);
    if (f.p.y < g + 0.25) f.p.y = g + 0.25;
    f.yaw = Math.atan2(f.vel.x, f.vel.z);
    f.phase += dt * 2 * Math.PI * 8;
    f.flap = 1;
    this.seen(f, d);
  }

  dragonfly(f, dt) {
    const app = this.app, w = app.walker;
    f.life -= dt;
    const d = Math.hypot(f.p.x - w.x, f.p.z - w.z);
    if (f.life < 0 || d > 50) { f.gone = true; return; }
    f.phase += dt * 2 * Math.PI * 30;
    if (f.rest > 0) {
      // Hovering: tiny corrections, then a sudden dart.
      f.rest -= dt;
      f.p.y += Math.sin(app.time * 3 + f.life) * 0.002;
      if (f.rest <= 0) {
        const a = this.rng.range(0, 6.28), r = this.rng.range(1.5, 6);
        const h = f.home;
        let tx = f.p.x + Math.cos(a) * r, tz = f.p.z + Math.sin(a) * r;
        if (Math.hypot(tx - h.x, tz - h.z) > 9) { tx = h.x + (tx - h.x) * 0.3; tz = h.z + (tz - h.z) * 0.3; }
        f.target = new THREE.Vector3(tx, h.y + this.rng.range(0.3, 1.5), tz);
      }
    } else if (f.target) {
      const to = this.v.copy(f.target).sub(f.p), dist = to.length();
      if (dist < 0.1) { f.target = null; f.rest = this.rng.range(0.6, 3); }
      else {
        const step = Math.min(dist, dt * 7);
        f.p.addScaledVector(to.normalize(), step);
        f.yaw = Math.atan2(to.x, to.z);
      }
    }
    this.seen(f, d);
  }

  seen(f, d) {
    if (f.seen || d > (f.kind ? 18 : 12)) return;
    this.v.copy(f.p).project(this.app.camera);
    if (this.v.z < 1 && Math.abs(this.v.x) < 0.8 && Math.abs(this.v.y) < 0.8) {
      f.seen = true;
      this.app.sighted && this.app.sighted(f.type.id, f.p);
    }
  }

  fishRise(env) {
    const app = this.app, w = app.walker;
    if (env.rain > 0.3 || env.season === 'winter' && env.snowCover > 0.3) return;
    let spot = null;
    if (app.nearPond && app.nearPond.dist < 45) {
      const p = app.nearPond.pond, a = this.rng.range(0, 6.28), R = app.world.pondRadius(p, a) * this.rng.range(0.15, 0.8);
      spot = {x: p.x + Math.cos(a) * R, z: p.z + Math.sin(a) * R, y: p.level};
    } else {
      const nb = app.world.nearestBrook(w.x, w.z, 35);
      if (nb && nb.brook.width[nb.index] > 1.1) spot = {x: nb.brook.x[nb.index], z: nb.brook.z[nb.index], y: nb.brook.level[nb.index]};
    }
    if (!spot) return;
    const d = Math.hypot(spot.x - w.x, spot.z - w.z);
    // Evening rises are the busiest.
    if (!(env.hour > 17 || env.hour < 9 || this.rng.chance(0.4))) return;
    this.ripples.push({x: spot.x, y: spot.y + 0.015, z: spot.z, t: 0, size: this.rng.range(0.6, 1.4)});
    app.audio && app.audio.plop(spot.x, spot.y, spot.z, d, this.rng.range(0.3, 0.8));
    if (d < 40) app.sighted && app.sighted('fish-rise', spot);
  }

  write(env) {
    const counts = [0, 0];
    for (const f of this.flies) {
      const mesh = this.models[f.kind], n = counts[f.kind];
      if (n >= this.cap) continue;
      const size = f.kind ? 0.045 : f.type.pattern === 6 ? 0.045 : 0.03;
      this.e.set(f.kind ? 0 : -0.25, f.yaw, 0, 'YXZ'); this.q.setFromEuler(this.e);
      this.m.compose(f.p, this.q, this.sc.set(size, size, size * (f.kind ? 1.12 : 1)));
      this.m.toArray(mesh.instanceMatrix.array, n * 16);
      mesh.geometry.getAttribute('aFly').setXYZW(n, f.phase, f.kind ? 1 : f.flap, f.kind, f.type.pattern);
      counts[f.kind]++;
    }
    for (const [kind, mesh] of this.models.entries()) {
      mesh.count = counts[kind];
      mesh.instanceMatrix.needsUpdate = true;
      mesh.geometry.getAttribute('aFly').needsUpdate = true;
    }
    let r = 0;
    const R = this.rings.geometry.getAttribute('aRing').array;
    for (const rp of this.ripples) {
      const k = rp.t / 3.2;
      this.m.makeTranslation(rp.x, rp.y, rp.z);
      this.m.toArray(this.rings.instanceMatrix.array, r * 16);
      R[r * 2] = rp.size * (0.15 + 2.2 * Math.sqrt(k)); R[r * 2 + 1] = (1 - k) * smoothstep(0, 0.05, k);
      if (++r >= 8) break;
    }
    this.rings.count = r;
    this.rings.instanceMatrix.needsUpdate = true;
    this.rings.geometry.getAttribute('aRing').needsUpdate = true;
    this.rings.material.uniforms.uSky.value.copy(env.ambientSky).multiplyScalar(env.ambientIntensity * 1.3);
  }

  dispose() {
    for (const m of [...this.models, this.rings]) { this.app.scene.remove(m); m.geometry.dispose(); m.dispose(); }
    for (const material of [...this.materials, this.rings.material]) material.dispose();
  }
}
