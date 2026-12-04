// Ground animals: roe deer grazing at the forest edge, now and then a red
// deer stag, foxes at dusk, hares in the meadows, squirrels that race up a
// trunk when you come near. Each is a small rigged mesh: legs, head and tail
// swing in the vertex shader from a handful of per-instance numbers.
import * as THREE from 'three';
import {patch, patchedDepth} from '../render/shared.js';
import {Rng, clamp, smoothstep, lerp} from '../core/random.js';
import {animalSurface} from './animal-surface.js';

// ------------------------------------------------------------------ shading
const RIG = `
attribute vec4 aRig;
attribute vec3 aSkin;    // blend into the body, knee height, knee depth
attribute vec4 aAnim;    // x gait phase, y stride angle, z head down, w gait (0 walk, .5 trot, 1 bound)
attribute vec4 aAnim2;   // x tail lift, y head turn, z unused, w coat brightness
mat3 nwRotX(float a){ float c = cos(a), s = sin(a); return mat3(1.0, 0.0, 0.0, 0.0, c, s, 0.0, -s, c); }
void nwRig(out mat3 R, out vec3 P, out mat3 joint){
  R = mat3(1.0); joint = mat3(1.0); P = vec3(0.0, aRig.y, aRig.z);
  if (aRig.x > 0.5 && aRig.x < 1.5) {
    int i = int(aRig.w + 0.5);
    float walkO = i == 0 ? 1.5708 : i == 1 ? 4.7124 : i == 2 ? 0.0 : 3.1416;
    float trotO = (i == 0 || i == 3) ? 0.0 : 3.1416;
    float bndO = i == 0 ? 0.0 : i == 1 ? 0.4 : i == 2 ? 3.1416 : 3.54;
    float g = aAnim.w;
    float o = g < 0.5 ? mix(walkO, trotO, g * 2.0) : mix(trotO, bndO, g * 2.0 - 1.0);
    float a = sin(aAnim.x + o) * aAnim.y;
    // Bounding legs fold under the body in the air.
    a += g > 0.5 && i >= 2 ? (g - 0.5) * 0.5 : 0.0;
    R = nwRotX(a);
    float bend = max(0.0, cos(aAnim.x + o)) * min(0.76, aAnim.y * 0.74);
    joint = nwRotX(bend * (i >= 2 ? -1.0 : 1.0));
  } else if (aRig.x > 1.5 && aRig.x < 2.5) {
    float t = aAnim2.y, ct = cos(t), st = sin(t);
    R = mat3(ct, 0.0, -st, 0.0, 1.0, 0.0, st, 0.0, ct) * nwRotX(aAnim.z * 1.9);
  } else if (aRig.x > 2.5) {
    R = nwRotX(-aAnim2.x * 0.79);
  }
}
vec3 nwSkin(vec3 p, mat3 base, vec3 pivot, mat3 joint){
  vec3 knee = vec3(0.0, aSkin.y, aSkin.z);
  float distal = 1.0 - smoothstep(knee.y - 0.04, knee.y + 0.04, p.y);
  p = mix(p, joint * (p - knee) + knee, distal * aSkin.x);
  return mix(p, base * (p - pivot) + pivot, aSkin.x);
}`;

function animalMaterial(key) {
  const m = new THREE.MeshStandardMaterial({vertexColors: true, roughness: 0.84,
    side: key === 'squirrel' ? THREE.DoubleSide : THREE.FrontSide});
  patch(m, {key: 'animal:' + key,
    vertexHead: RIG + 'varying vec3 vCoatPos;',
    fragmentHead: 'varying vec3 vCoatPos;',
    vertex: [
      ['#include <beginnormal_vertex>', `#include <beginnormal_vertex>
        mat3 nwR; mat3 nwJoint; vec3 nwPiv;
        nwRig(nwR, nwPiv, nwJoint);
        float flex = (1.0 - smoothstep(aSkin.y - 0.04, aSkin.y + 0.04, position.y)) * aSkin.x;
        objectNormal = normalize(mix(objectNormal, nwR * mix(objectNormal, nwJoint * objectNormal, flex), aSkin.x));`],
      ['#include <begin_vertex>', `#include <begin_vertex>
        vCoatPos = position;
        transformed = nwSkin(transformed, nwR, nwPiv, nwJoint);`],
      ['#include <color_vertex>', `#include <color_vertex>
        vColor.rgb *= aAnim2.w;`],
    ],
    fragment: [
      ['#include <color_fragment>', `#include <color_fragment>
        float back = nwNoise(vec2(vCoatPos.y * 13.0 + vCoatPos.x * 6.1, vCoatPos.z * 17.0));
        float underfur = nwNoise(vec2(vCoatPos.x * 118.0 + vCoatPos.y * 83.0, vCoatPos.z * 48.0 + vCoatPos.y * 19.0));
        float tips = nwNoise(vec2(vCoatPos.x * 236.0 - vCoatPos.y * 174.0, vCoatPos.z * 138.0));
        float sable = 0.76 + 0.25 * back + 0.29 * underfur + 0.14 * tips;
        diffuseColor.rgb *= mix(1.0, sable, smoothstep(0.016, 0.097, dot(diffuseColor.rgb, vec3(0.31,0.55,0.14))));
        diffuseColor.rgb *= 1.0 - uWet * 0.20;`],
      ['#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        roughnessFactor = mix(0.31, mix(0.88, 0.60, uWet), smoothstep(0.012, 0.047, dot(diffuseColor.rgb, vec3(0.3,0.55,0.15))));`],
    ],
  });
  return m;
}
function animalDepth(key) {
  return patchedDepth([['#include <begin_vertex>', `#include <begin_vertex>
    { mat3 base; mat3 joint; vec3 pivot; nwRig(base, pivot, joint); transformed = nwSkin(transformed, base, pivot, joint); }`]],
    {key: 'animal:' + key, vertexHead: RIG});
}

// ------------------------------------------------------------------ species
// cycle: metres travelled per full gait cycle at walk and at full gallop.
const KIND = {
  roe: {cap: 8, shadow: true, walk: 0.7, run: 9, cycle: [1.3, 3.6], stride: [0.32, 0.8], alert: 55, flee: 34, id: 'roe-deer', bodyLen: 1},
  stag: {cap: 2, shadow: true, walk: 0.9, run: 10, cycle: [1.9, 5], stride: [0.3, 0.75], alert: 75, flee: 48, id: 'red-deer-stag', bodyLen: 1.45},
  fox: {cap: 2, shadow: true, walk: 1.1, run: 7.5, cycle: [0.75, 1.8], stride: [0.4, 0.8], alert: 35, flee: 22, id: 'fox', bodyLen: 0.6},
  hare: {cap: 4, shadow: false, walk: 0.5, run: 11, cycle: [0.45, 2.2], stride: [0.35, 1.0], alert: 30, flee: 18, id: 'hare', bodyLen: 0.4},
  squirrel: {cap: 6, shadow: false, walk: 0.9, run: 4.5, cycle: [0.22, 0.45], stride: [0.5, 0.9], alert: 16, flee: 9, id: 'squirrel', bodyLen: 0.2},
};

export class Animals {
  constructor(app) {
    this.app = app;
    this.rng = new Rng((app.seed ^ 0xdee7) >>> 0);
    this.group = new THREE.Group(); this.group.name = 'animals';
    app.scene.add(this.group);
    this.meshes = {};
    for (const [name, k] of Object.entries(KIND)) {
      const geo = animalSurface(name);
      geo.setAttribute('aAnim', new THREE.InstancedBufferAttribute(new Float32Array(k.cap * 4), 4).setUsage(THREE.DynamicDrawUsage));
      geo.setAttribute('aAnim2', new THREE.InstancedBufferAttribute(new Float32Array(k.cap * 4), 4).setUsage(THREE.DynamicDrawUsage));
      const mesh = new THREE.InstancedMesh(geo, animalMaterial(name), k.cap);
      mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      mesh.frustumCulled = false; mesh.count = 0;
      mesh.castShadow = k.shadow;
      mesh.receiveShadow = true;
      if (k.shadow) mesh.customDepthMaterial = animalDepth(name);
      this.group.add(mesh);
      this.meshes[name] = mesh;
    }
    this.list = [];
    this.timers = {deer: this.rng.range(8, 40), fox: this.rng.range(60, 200), hare: this.rng.range(10, 60), squirrel: this.rng.range(5, 25)};
    this.sitTime = 0;
    this.m = new THREE.Matrix4(); this.q = new THREE.Quaternion(); this.e = new THREE.Euler(0, 0, 0, 'YXZ'); this.v = new THREE.Vector3(); this.sc = new THREE.Vector3();
    this.s = {};
  }

  count(kind) { let n = 0; for (const a of this.list) if (a.kind === kind) n++; return n; }

  // A spot ahead of the walker, out at the edge of sight, that suits `test`.
  findSpot(minD, maxD, test, spread = 1.1) {
    const w = this.app.walker, s = this.s;
    for (let k = 0; k < 14; k++) {
      const a = w.yaw + this.rng.range(-spread, spread), d = this.rng.range(minD, maxD);
      const x = w.x - Math.sin(a) * d, z = w.z - Math.cos(a) * d;
      this.app.world.sample(x, z, s);
      if (s.water !== undefined || s.waterEdge < 1.5) continue;
      if (this.app.world.normalAt(x, z, 1)[1] < 0.8) continue;
      if (test(s, x, z)) return {x, z, s: {...s}};
    }
    return null;
  }

  spawn(kind, x, z, extra = {}) {
    const K = KIND[kind];
    const a = {kind, K, x, z, y: this.app.world.heightAt(x, z), yaw: this.rng.range(0, 6.28), pitch: 0, speed: 0, target: 0, gait: 0, phase: this.rng.range(0, 6.28),
      head: 1, headT: 1, turn: 0, tail: 0, state: 'graze', t: this.rng.range(1, 5), tint: this.rng.range(0.85, 1.12), heading: 0, seen: false, ...extra};
    a.heading = a.yaw;
    this.list.push(a);
    return a;
  }

  update(dt) {
    const app = this.app, env = app.env, w = app.walker;
    const h = env.hour, night = env.elevation < -5;
    const twilight = smoothstep(4.5, 6, h) * (1 - smoothstep(8.5, 10, h)) + smoothstep(17, 18.5, h) * (1 - smoothstep(21, 22.5, h));
    const sitting = w.sitTarget > 0.5;
    this.sitTime = sitting ? this.sitTime + dt : 0;
    const T = this.timers;
    for (const k in T) T[k] -= dt * (sitting ? 1.8 : 1);

    if (T.deer <= 0) {
      T.deer = this.rng.range(80, 220) / (0.35 + 1.2 * twilight + (sitting ? 0.6 : 0));
      // Deer lie up through the middle of the day and are rarely abroad at night.
      const resting = twilight < 0.1 && this.rng.chance(night ? 0.7 : 0.6);
      if (this.count('roe') + this.count('stag') < 4 && !resting) {
        const near = sitting && this.sitTime > 20;
        const spot = this.findSpot(near ? 30 : 45, near ? 55 : 90, s => s.forest > 0.12 && s.forest < 0.75 || s.glade > 0.4, near ? 1.4 : 1.0);
        if (spot) {
          if (this.rng.chance(env.season === 'autumn' ? 0.012 : 0.004) && !this.count('stag')) this.spawn('stag', spot.x, spot.z);
          else {
            const n = this.rng.weighted([0.4, 0.4, 0.2]) + 1;
            for (let i = 0; i < n; i++) {
              const x = spot.x + this.rng.range(-4, 4), z = spot.z + this.rng.range(-4, 4);
              if (app.world.sample(x, z, this.s).water === undefined) this.spawn('roe', x, z, {tint: this.rng.range(0.85, 1.1) * (env.season === 'winter' ? 0.75 : 1)});
            }
          }
        }
      }
    }
    if (T.fox <= 0) {
      T.fox = this.rng.range(150, 400);
      if (!this.count('fox') && (twilight > 0.3 || night) && this.rng.chance(0.15)) {
        const spot = this.findSpot(35, 70, s => s.forest < 0.8);
        if (spot) { const f = this.spawn('fox', spot.x, spot.z, {state: 'trot', t: this.rng.range(6, 14)}); f.heading = f.yaw = w.yaw + Math.PI / 2 * this.rng.sign(); }
      }
    }
    if (T.hare <= 0) {
      T.hare = this.rng.range(40, 120);
      if (this.count('hare') < 2 && !night) {
        const spot = this.findSpot(28, 60, s => s.open > 0.5 && s.forest < 0.3);
        if (spot) this.spawn('hare', spot.x, spot.z, {head: 0, headT: 0});
      }
    }
    if (T.squirrel <= 0) {
      T.squirrel = this.rng.range(25, 70) * (env.season === 'winter' ? 2 : 1);
      if (this.count('squirrel') < 2 && !night && env.rain < 0.5) {
        const near = sitting && this.sitTime > 10;
        const spot = this.findSpot(near ? 8 : 16, near ? 16 : 32, s => s.forest > 0.45, 1.3);
        const tree = spot && this.nearestTree(spot.x, spot.z, 9);
        if (tree) this.spawn('squirrel', spot.x, spot.z, {tree, state: 'forage', t: this.rng.range(1, 4), head: 0.6, headT: 0.6});
      }
    }

    const threat = w.sitTarget > 0.5 ? 0.35 : 0.65 + 0.45 * Math.min(w.speed / Math.max(w.walkSpeed, 0.1), 2.2);
    for (const a of this.list) this.step(a, dt, threat);
    this.list = this.list.filter(a => a.state !== 'gone' && Math.hypot(a.x - w.x, a.z - w.z) < 230);
    this.write();
  }

  nearestTree(x, z, r) {
    let best = null, bd = r;
    for (const c of this.app.nearCells || []) for (const t of c.trees) {
      const v = this.app.trees.variants[t.variant];
      if (!v || v.spec.shrub || v.spec.dead) continue;
      const d = Math.hypot(t.x - x, t.z - z);
      if (d < bd) { bd = d; best = {t, r: Math.max(0.12, v.trunkR * t.scale), h: v.height * t.scale}; }
    }
    return best;
  }

  step(a, dt, threat) {
    const app = this.app, w = app.walker, K = a.K;
    const dx = w.x - a.x, dz = w.z - a.z, d = Math.hypot(dx, dz);
    const toWalker = Math.atan2(dx, dz);
    a.t -= dt;
    const moving = w.speed > 0.15;
    const alarm = K.flee * threat;

    if (a.state !== 'flee' && a.state !== 'climb' && a.state !== 'gone') {
      if (d < alarm && (moving || d < alarm * 0.5)) this.startFlee(a, d);
      else if (d < K.alert * threat && a.state !== 'alert' && moving && a.kind !== 'squirrel') { a.state = 'alert'; a.t = this.rng.range(3, 8); }
    }
    let speed = 0, gait = 0;
    switch (a.state) {
      case 'graze':
        a.headT = 1;
        if (a.t <= 0) {
          a.t = this.rng.range(2, 7);
          if (this.rng.chance(0.25)) { a.state = 'look'; a.t = this.rng.range(1.5, 4); }
          else if (this.rng.chance(0.5)) {
            // A few slow paces to fresh grass; drift toward a still walker.
            a.heading = this.sitTime > 15 && d > 20 ? toWalker + this.rng.range(-0.8, 0.8) : a.yaw + this.rng.range(-1.2, 1.2);
            a.walkFor = this.rng.range(1, 3.5);
          }
        }
        if (a.walkFor > 0) { a.walkFor -= dt; speed = K.walk; }
        break;
      case 'look':
        a.headT = 0;
        a.turnT = clamp(angleDiff(toWalker, a.yaw), -1.1, 1.1) * (d < 90 ? 1 : 0);
        if (a.t <= 0) { a.state = a.kind === 'fox' ? 'trot' : 'graze'; a.t = this.rng.range(3, 8); a.turnT = 0; }
        break;
      case 'alert':
        // Head up, staring, tail flicking: one more step and it is gone.
        a.headT = 0; a.tailT = 0.6;
        a.turnT = clamp(angleDiff(toWalker, a.yaw), -1.2, 1.2);
        if (a.t <= 0) { a.state = a.kind === 'fox' ? 'trot' : 'graze'; a.t = this.rng.range(2, 6); a.turnT = 0; a.tailT = 0; }
        if (!a.barked && a.kind !== 'hare' && a.kind !== 'fox' && this.rng.chance(dt * 0.08)) { a.barked = true; app.audio && app.audio.bark(a.x, a.y + 1, a.z, d); }
        break;
      case 'trot':
        a.headT = 0.25;
        speed = K.walk * 2.4; gait = 0.5;
        if (a.t <= 0) {
          if (this.rng.chance(0.4)) { a.state = 'look'; a.t = this.rng.range(1.5, 3.5); }
          else { a.t = this.rng.range(4, 10); a.heading += this.rng.range(-0.9, 0.9); }
        }
        break;
      case 'forage':
        // Squirrel: dashes and pauses, nose to the leaf litter.
        a.headT = a.walkFor > 0 ? 0.2 : 0.7;
        a.tailT = 0.3;
        if (a.t <= 0) { a.t = this.rng.range(0.6, 2.5); a.heading = a.yaw + this.rng.range(-2, 2); a.walkFor = this.rng.range(0.2, 0.8); }
        if (a.walkFor > 0) { a.walkFor -= dt; speed = K.run * 0.6; gait = 1; }
        break;
      case 'flee':
        a.headT = 0; a.tailT = 1; a.turnT = 0;
        speed = K.run * Math.min(1, 0.4 + a.fleeT * 1.5); gait = 1;
        a.fleeT += dt;
        if (a.kind === 'hare' && a.t <= 0) { a.t = this.rng.range(0.5, 1.4); a.heading += this.rng.range(-0.7, 0.7); }   // jinking
        if (a.kind === 'squirrel' && a.tree) {
          const tx = a.tree.t.x - a.x, tz = a.tree.t.z - a.z, td = Math.hypot(tx, tz);
          a.heading = Math.atan2(tx, tz);
          if (td < a.tree.r + 0.15) { a.state = 'climb'; a.climb = 0; a.around = Math.atan2(-tx, -tz); }
        }
        if (d > 110 || a.fleeT > 25) a.state = 'gone';
        break;
      case 'climb': {
        // Spiral up the trunk, then sit tight among the branches.
        const t = a.tree;
        a.climb = Math.min(t.h * 0.55, a.climb + dt * (a.climb < t.h * 0.5 ? 2.2 : 0));
        a.around += dt * (a.climb < t.h * 0.5 ? 0.9 : 0);
        const r = t.r * (1 - 0.45 * a.climb / t.h) + 0.05;
        a.x = t.t.x + Math.sin(a.around) * r; a.z = t.t.z + Math.cos(a.around) * r;
        a.y = t.t.y + 0.2 + a.climb;
        a.yaw = a.around + Math.PI; a.pitch = -Math.PI / 2;
        a.phase += dt * (a.climb < t.h * 0.5 ? 14 : 0);
        a.head = lerp(a.head, 0, dt * 4); a.tail = lerp(a.tail, 0.8, dt * 4);
        if (d > 60) a.state = 'gone';
        this.sighted(a, d);
        return;
      }
    }

    // Turn toward the heading, move, follow the ground and keep out of water.
    const turnRate = a.state === 'flee' ? 4 : 1.6;
    a.yaw += clamp(angleDiff(a.heading, a.yaw), -turnRate * dt, turnRate * dt);
    a.speed = lerp(a.speed, speed, 1 - Math.exp(-dt * (speed > a.speed ? 3 : 2.5)));
    a.gait = lerp(a.gait, gait, 1 - Math.exp(-dt * 3));
    if (a.speed > 0.02) {
      const nx = a.x + Math.sin(a.yaw) * a.speed * dt, nz = a.z + Math.cos(a.yaw) * a.speed * dt;
      const q = app.world.sample(nx + Math.sin(a.yaw) * 1.5, nz + Math.cos(a.yaw) * 1.5, this.s);
      const steep = app.world.normalAt(nx, nz, 0.8)[1] < 0.72;
      if ((q.water !== undefined && q.waterDepth > 0.25) || steep) { a.heading = a.yaw + (this.rng.chance(0.5) ? 1.6 : -1.6); a.speed *= 0.6; }
      else { a.x = nx; a.z = nz; }
      const cyc = lerp(K.cycle[0], K.cycle[1], a.gait);
      a.phase += a.speed / cyc * Math.PI * 2 * dt;
    }
    const ahead = app.world.heightAt(a.x + Math.sin(a.yaw) * K.bodyLen * 0.5, a.z + Math.cos(a.yaw) * K.bodyLen * 0.5);
    const behind = app.world.heightAt(a.x - Math.sin(a.yaw) * K.bodyLen * 0.5, a.z - Math.cos(a.yaw) * K.bodyLen * 0.5);
    a.y = (ahead + behind) / 2;
    const bound = a.gait > 0.6 ? Math.abs(Math.sin(a.phase)) * (a.gait - 0.6) * 0.4 * K.bodyLen : 0;
    a.lift = bound;
    a.pitch = -Math.atan2(ahead - behind, K.bodyLen) + (a.gait > 0.6 ? Math.sin(a.phase + 0.6) * 0.12 * (a.gait - 0.6) : 0) + a.head * 0.08;
    a.head = lerp(a.head, a.headT, 1 - Math.exp(-dt * 2.5));
    a.turn = lerp(a.turn, a.turnT || 0, 1 - Math.exp(-dt * 3));
    a.tail = lerp(a.tail, a.tailT || 0, 1 - Math.exp(-dt * 5));
    if (a.state === 'graze' && a.head > 0.5) a.tail = 0.15 * Math.max(0, Math.sin(app.time * 5 + a.phase)) * (Math.sin(app.time * 0.7 + a.tint * 9) > 0.6 ? 1 : 0);
    this.sighted(a, d);
  }

  startFlee(a, d) {
    const app = this.app, w = app.walker;
    a.state = 'flee'; a.fleeT = 0; a.t = this.rng.range(0.4, 1);
    const away = Math.atan2(a.x - w.x, a.z - w.z);
    a.heading = away + this.rng.range(-0.5, 0.5);
    if (a.kind === 'squirrel') { if (!a.tree) a.tree = this.nearestTree(a.x, a.z, 12); }
    if (!app.audio) return;
    if ((a.kind === 'roe' || a.kind === 'stag') && this.rng.chance(0.45)) app.audio.bark(a.x, a.y + 1, a.z, d);
    if (d < 45) app.audio.rustleAway(a.x, a.y + 0.5, a.z, d, a.kind === 'roe' || a.kind === 'stag' ? 0.9 : a.kind === 'squirrel' ? 0.1 : 0.4);
    // Neighbours catch the panic.
    for (const b of this.list) if (b !== a && b.state !== 'flee' && b.state !== 'climb' && Math.hypot(b.x - a.x, b.z - a.z) < 20 && b.kind === a.kind) {
      b.state = 'flee'; b.fleeT = -this.rng.range(0.1, 0.6); b.t = a.t; b.heading = a.heading + this.rng.range(-0.3, 0.3);
    }
  }

  sighted(a, d) {
    if (a.seen || d > (a.kind === 'squirrel' ? 30 : 95)) return;
    const cam = this.app.camera;
    this.v.set(a.x, a.y + 0.5, a.z).project(cam);
    if (this.v.z < 1 && Math.abs(this.v.x) < 0.85 && Math.abs(this.v.y) < 0.85) {
      a.seen = true;
      this.app.sighted && this.app.sighted(a.kind === 'stag' ? 'red-deer-stag' : a.K.id, {x: a.x, y: a.y, z: a.z});
    }
  }

  write() {
    const counts = {};
    for (const name in this.meshes) counts[name] = 0;
    for (const a of this.list) {
      const mesh = this.meshes[a.kind], i = counts[a.kind];
      if (i >= a.K.cap) continue;
      counts[a.kind]++;
      this.e.set(a.pitch, a.yaw, 0, 'YXZ'); this.q.setFromEuler(this.e);
      this.v.set(a.x, a.y + (a.lift || 0), a.z);
      this.m.compose(this.v, this.q, this.sc.set(1, 1, 1));
      this.m.toArray(mesh.instanceMatrix.array, i * 16);
      const A = mesh.geometry.getAttribute('aAnim').array, B = mesh.geometry.getAttribute('aAnim2').array;
      const stride = lerp(a.K.stride[0], a.K.stride[1], a.gait) * clamp(a.speed / Math.max(a.K.walk, 0.1), 0, 1.2);
      A[i * 4] = a.phase; A[i * 4 + 1] = stride; A[i * 4 + 2] = a.head; A[i * 4 + 3] = a.gait;
      B[i * 4] = a.tail; B[i * 4 + 1] = a.turn; B[i * 4 + 2] = 0; B[i * 4 + 3] = a.tint;
    }
    for (const name in this.meshes) {
      const mesh = this.meshes[name];
      mesh.count = counts[name];
      mesh.instanceMatrix.needsUpdate = true;
      mesh.geometry.getAttribute('aAnim').needsUpdate = true;
      mesh.geometry.getAttribute('aAnim2').needsUpdate = true;
    }
  }

  dispose() {
    this.app.scene.remove(this.group);
    for (const m of Object.values(this.meshes)) { m.geometry.dispose(); m.material.dispose(); if (m.customDepthMaterial) m.customDepthMaterial.dispose(); }
  }
}

function angleDiff(a, b) {
  let d = (a - b) % (Math.PI * 2);
  if (d > Math.PI) d -= Math.PI * 2;
  if (d < -Math.PI) d += Math.PI * 2;
  return d;
}
