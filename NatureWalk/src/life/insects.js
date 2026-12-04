// Butterflies over sunny meadows and flowers.
import * as THREE from 'three';
import {patch} from '../render/shared.js';
import {Rng, smoothstep} from '../core/random.js';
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

export class Insects {
  constructor(app) {
    this.app = app;
    this.rng = new Rng((app.seed ^ 0x1b5ec7) >>> 0);
    this.cap = 24;
    const cuticle = insectMaterial();
    this.materials = [cuticle];
    const g = insectGeometry(false);
    g.setAttribute('aFly', new THREE.InstancedBufferAttribute(new Float32Array(this.cap * 4), 4).setUsage(THREE.DynamicDrawUsage));
    this.mesh = new THREE.InstancedMesh(g, [cuticle, cuticle], this.cap);
    this.mesh.name = 'Butterflies';
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.frustumCulled = false; this.mesh.count = 0;
    app.scene.add(this.mesh);
    this.flies = [];
    this.timers = {butterfly: 2};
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
      if (this.flies.length < max) this.spawnButterfly();
    }
    for (const f of this.flies) this.butterfly(f, dt);
    this.flies = this.flies.filter(f => !f.gone);
    this.write();
  }

  spawnButterfly() {
    const app = this.app, w = app.walker, env = app.env;
    const choices = BUTTERFLIES.filter(b => b.seasons.includes(env.season));
    if (!choices.length) return;
    const type = choices[this.rng.weighted(choices.map(b => b.w))];
    for (let k = 0; k < 6; k++) {
      const a = w.yaw + this.rng.range(-1.4, 1.4), d = this.rng.range(8, 22);
      const x = w.x - Math.sin(a) * d, z = w.z - Math.cos(a) * d;
      const s = app.world.sample(x, z, {});
      if (s.forest > 0.6) continue;
      const g = app.world.heightAt(x, z);
      this.flies.push({type, p: new THREE.Vector3(x, g + this.rng.range(0.4, 1.4), z), vel: new THREE.Vector3(), target: null, phase: this.rng.range(0, 6),
        rest: 0, life: this.rng.range(30, 80), yaw: this.rng.range(0, 6.28), seen: false, flap: 1});
      return;
    }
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

  seen(f, d) {
    if (f.seen || d > 12) return;
    this.v.copy(f.p).project(this.app.camera);
    if (this.v.z < 1 && Math.abs(this.v.x) < 0.8 && Math.abs(this.v.y) < 0.8) {
      f.seen = true;
      this.app.sighted && this.app.sighted(f.type.id, f.p);
    }
  }

  write() {
    const mesh = this.mesh;
    let n = 0;
    for (const f of this.flies) {
      if (n >= this.cap) break;
      const size = f.type.pattern === 6 ? 0.045 : 0.03;
      this.e.set(-0.25, f.yaw, 0, 'YXZ'); this.q.setFromEuler(this.e);
      this.m.compose(f.p, this.q, this.sc.set(size, size, size));
      this.m.toArray(mesh.instanceMatrix.array, n * 16);
      mesh.geometry.getAttribute('aFly').setXYZW(n, f.phase, f.flap, 0, f.type.pattern);
      n++;
    }
    mesh.count = n;
    mesh.instanceMatrix.needsUpdate = true;
    mesh.geometry.getAttribute('aFly').needsUpdate = true;
  }

  dispose() {
    this.app.scene.remove(this.mesh); this.mesh.geometry.dispose(); this.mesh.dispose();
    for (const material of this.materials) material.dispose();
  }
}
