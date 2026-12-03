// Birds: songbird flocks that sit in the crowns or forage in the grass and
// lift away when the walker comes near; crows crossing the sky; a buzzard
// circling over open ground; ducks on ponds; now and then a heron.
import * as THREE from 'three';
import {patch} from '../render/shared.js';
import {Rng, clamp, smoothstep, lerp} from '../core/random.js';

// Species: size (m), wing span factor, palette index, flap rate (Hz), cruise speed.
export const BIRD = {
  finch: {size: 0.15, span: 1.6, color: 1, flap: 14, speed: 8, bound: true},
  sparrow: {size: 0.15, span: 1.5, color: 0, flap: 15, speed: 8, bound: true},
  tit: {size: 0.13, span: 1.5, color: 2, flap: 16, speed: 7, bound: true},
  starling: {size: 0.2, span: 1.7, color: 7, flap: 10, speed: 11, bound: false},
  crow: {size: 0.46, span: 2.1, color: 4, flap: 3.2, speed: 9, bound: false},
  buzzard: {size: 0.55, span: 2.4, color: 5, flap: 2.6, speed: 8, bound: false},
  duck: {size: 0.55, span: 1.7, color: 6, flap: 7, speed: 14, bound: false},
};

function birdGeometry() {
  // Forward is +z, up +y. Attribute aPart: 0 body, 1 wing (x = span fraction).
  const pos = [], part = [], shade = [];
  const tri = (a, b, c, p, s) => { pos.push(...a, ...b, ...c); for (let i = 0; i < 3; i++) { part.push(p[i]); shade.push(s[i]); } };
  const nose = [0, 0.02, 0.5], tail = [0, 0.02, -0.42], L = [-0.12, 0, 0.02], R = [0.12, 0, 0.02], T = [0, 0.11, 0.08], B = [0, -0.1, 0.04];
  // Body (shade: 1 back, 0 belly).
  tri(nose, T, L, [0, 0, 0], [1, 1, 0.6]); tri(nose, R, T, [0, 0, 0], [1, 0.6, 1]);
  tri(nose, L, B, [0, 0, 0], [0.4, 0.6, 0]); tri(nose, B, R, [0, 0, 0], [0.4, 0, 0.6]);
  tri(tail, L, T, [0, 0, 0], [0.8, 0.6, 1]); tri(tail, T, R, [0, 0, 0], [0.8, 1, 0.6]);
  tri(tail, B, L, [0, 0, 0], [0.5, 0, 0.6]); tri(tail, R, B, [0, 0, 0], [0.5, 0.6, 0]);
  // Head bump.
  const H = [0, 0.13, 0.33];
  tri(nose, H, [-0.07, 0.04, 0.3], [0, 0, 0], [0.9, 1, 0.8]); tri(nose, [0.07, 0.04, 0.3], H, [0, 0, 0], [0.9, 0.8, 1]);
  // Tail fan.
  tri([0, 0.03, -0.36], [-0.1, 0.03, -0.66], [0.1, 0.03, -0.66], [0, 0, 0], [0.8, 0.7, 0.7]);
  // Wings: root at x = 0.08, tip at x = 1 (scaled by span in the shader).
  for (const sgn of [-1, 1]) {
    const r0 = [sgn * 0.08, 0.05, 0.16], r1 = [sgn * 0.08, 0.05, -0.12];
    const m0 = [sgn * 0.5, 0.05, 0.12], m1 = [sgn * 0.5, 0.05, -0.2];
    const tip = [sgn * 1.0, 0.05, -0.18];
    const wp = (p) => Math.abs(p[0]);
    const w = (a, b, c) => sgn > 0 ? [a, b, c] : [a, c, b];
    tri(...w(r0, m0, r1), [wp(r0), wp(m0), wp(r1)].map(v => 1 + v), [0.9, 0.9, 0.9]);
    tri(...w(r1, m0, m1), [wp(r1), wp(m0), wp(m1)].map(v => 1 + v), [0.9, 0.9, 0.9]);
    tri(...w(m0, tip, m1), [wp(m0), wp(tip), wp(m1)].map(v => 1 + v), [0.85, 0.7, 0.85]);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('aPart', new THREE.Float32BufferAttribute(part, 1));
  g.setAttribute('aShade', new THREE.Float32BufferAttribute(shade, 1));
  g.computeVertexNormals();
  return g;
}

function heronGeometry() {
  // A grey heron standing: long legs, S-neck, dagger bill. Flying pose
  // tucks the neck and trails the legs (blended in the shader by aBird.z).
  const parts = [];
  const add = (geo, m, shade) => { geo.applyMatrix4(m); const n = geo.getAttribute('position').count; geo.setAttribute('aShade', new THREE.Float32BufferAttribute(new Array(n).fill(shade), 1)); parts.push(geo.toNonIndexed()); };
  const M = (x, y, z, rx = 0, ry = 0, rz = 0, sx = 1, sy = 1, sz = 1) => new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz)), new THREE.Vector3(sx, sy, sz));
  add(new THREE.SphereGeometry(0.5, 8, 6), M(0, 0.82, 0, 0, 0, 0, 0.24, 0.26, 0.48), 0.75);           // body
  add(new THREE.CylinderGeometry(0.035, 0.05, 0.5, 5), M(0, 1.1, 0.2, -0.5), 0.95);                    // neck
  add(new THREE.SphereGeometry(0.06, 6, 4), M(0, 1.33, 0.32), 1.0);                                   // head
  add(new THREE.ConeGeometry(0.02, 0.2, 4), M(0, 1.32, 0.46, Math.PI / 2), 0.4);                     // bill
  for (const sx of [-0.06, 0.06]) add(new THREE.CylinderGeometry(0.01, 0.012, 0.62, 4), M(sx, 0.36, -0.02), 0.15); // legs
  const merged = mergeGeos(parts);
  merged.computeVertexNormals();
  return merged;
}

function mergeGeos(list) {
  let count = 0; for (const g of list) count += g.getAttribute('position').count;
  const pos = new Float32Array(count * 3), shade = new Float32Array(count);
  let o = 0;
  for (const g of list) {
    pos.set(g.getAttribute('position').array, o * 3);
    shade.set(g.getAttribute('aShade').array, o);
    o += g.getAttribute('position').count;
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  out.setAttribute('aShade', new THREE.BufferAttribute(shade, 1));
  out.setAttribute('aPart', new THREE.BufferAttribute(new Float32Array(count), 1));
  return out;
}

const PALETTE = `
vec3 nwBirdBack(float i){
  if (i < 0.5) return vec3(0.28, 0.18, 0.1);      // sparrow
  if (i < 1.5) return vec3(0.3, 0.24, 0.2);       // finch
  if (i < 2.5) return vec3(0.25, 0.3, 0.14);      // tit
  if (i < 3.5) return vec3(0.25, 0.17, 0.1);      // robin
  if (i < 4.5) return vec3(0.025, 0.025, 0.03);   // crow
  if (i < 5.5) return vec3(0.22, 0.15, 0.09);     // buzzard
  if (i < 6.5) return vec3(0.2, 0.16, 0.1);       // duck
  if (i < 7.5) return vec3(0.05, 0.05, 0.05);     // starling
  return vec3(0.36, 0.38, 0.4);                   // heron
}
vec3 nwBirdBelly(float i){
  if (i < 0.5) return vec3(0.5, 0.45, 0.38);
  if (i < 1.5) return vec3(0.55, 0.32, 0.25);
  if (i < 2.5) return vec3(0.65, 0.58, 0.15);
  if (i < 3.5) return vec3(0.75, 0.35, 0.12);
  if (i < 4.5) return vec3(0.03, 0.03, 0.035);
  if (i < 5.5) return vec3(0.5, 0.42, 0.32);
  if (i < 6.5) return vec3(0.35, 0.3, 0.22);
  if (i < 7.5) return vec3(0.07, 0.07, 0.08);
  return vec3(0.75, 0.76, 0.78);
}`;

function birdMaterial(key) {
  const m = new THREE.MeshLambertMaterial({side: THREE.DoubleSide});
  patch(m, {key: 'bird:' + key,
    vertexHead: `attribute vec4 aBird; attribute float aPart; attribute float aShade; varying vec3 vBirdCol;` + PALETTE,
    vertex: [['#include <begin_vertex>', `#include <begin_vertex>
      {
        // aBird: x flap phase, y flap amplitude, z wing fold (0 open, 1 folded), w species colour.
        float w = aPart > 0.5 ? aPart - 1.0 : 0.0;
        if (aPart > 0.5) {
          float s = sign(transformed.x);
          float span = mix(1.0, 0.18, aBird.z);
          float ang = sin(aBird.x) * aBird.y + 0.12 * (1.0 - aBird.z);
          float r = (abs(transformed.x) - 0.08) * span;
          float outer = max(0.0, r - 0.4) * sin(aBird.x - 0.6) * aBird.y * 0.5;
          transformed.x = s * (0.08 + r * cos(ang));
          transformed.y += r * sin(ang) + outer;
          transformed.z -= aBird.z * r * 0.9;
        }
        vBirdCol = mix(nwBirdBelly(aBird.w), nwBirdBack(aBird.w), aShade);
      }`]],
    fragmentHead: 'varying vec3 vBirdCol;',
    fragment: [['#include <color_fragment>', 'diffuseColor.rgb = vBirdCol;']]});
  return m;
}

export class Birds {
  constructor(app) {
    this.app = app;
    this.rng = new Rng((app.seed ^ 0xb1d5) >>> 0);
    this.group = new THREE.Group(); this.group.name = 'birds';
    app.scene.add(this.group);
    this.capacity = 256;
    this.mesh = new THREE.InstancedMesh(birdGeometry(), birdMaterial('small'), this.capacity);
    this.mesh.geometry.setAttribute('aBird', new THREE.InstancedBufferAttribute(new Float32Array(this.capacity * 4), 4).setUsage(THREE.DynamicDrawUsage));
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.frustumCulled = false; this.mesh.castShadow = false; this.mesh.count = 0;
    this.group.add(this.mesh);
    this.heronMesh = new THREE.InstancedMesh(heronGeometry(), birdMaterial('heron'), 4);
    this.heronMesh.geometry.setAttribute('aBird', new THREE.InstancedBufferAttribute(new Float32Array(16), 4).setUsage(THREE.DynamicDrawUsage));
    this.heronMesh.frustumCulled = false; this.heronMesh.count = 0; this.heronMesh.castShadow = true;
    this.group.add(this.heronMesh);
    this.flocks = [];
    this.fliers = [];       // crows, buzzards
    this.herons = [];
    this.m = new THREE.Matrix4(); this.q = new THREE.Quaternion(); this.e = new THREE.Euler(0, 0, 0, 'YXZ'); this.v = new THREE.Vector3(); this.s = new THREE.Vector3();
    this.timers = {flock: 1, ground: 6, crow: this.rng.range(20, 90), buzzard: this.rng.range(60, 300), heron: 5, ducks: 2};
  }

  // ------------------------------------------------------------- spawning
  spawnTreeFlock(near) {
    const app = this.app, w = app.walker;
    // Prefer trees ahead of the walker so flocks are met, not left behind.
    const fx = -Math.sin(w.yaw), fz = -Math.cos(w.yaw);
    let best = null;
    for (let k = 0; k < 10; k++) {
      const p = app.randomPerch(near ? 18 : 30, near ? 45 : 75);
      if (!p) continue;
      const ahead = ((p.x - w.x) * fx + (p.z - w.z) * fz) / Math.hypot(p.x - w.x, p.z - w.z);
      if (!best || ahead > best.ahead) best = {p, ahead};
    }
    if (!best) return;
    const t = best.p.tree, v = app.trees.variants[t.variant];
    if (!v || v.spec.shrub && v.height * t.scale < 2) return;
    const species = this.rng.pick(['finch', 'finch', 'sparrow', 'tit', 'tit']);
    const n = this.rng.int(4, species === 'tit' ? 9 : 14);
    const crown = {x: t.x + v.crownCenter.x * t.scale, y: t.y + v.crownCenter.y * t.scale, z: t.z + v.crownCenter.z * t.scale, r: v.crownRadius * t.scale};
    const flock = {kind: 'tree', species, state: 'perched', x: crown.x, y: crown.y, z: crown.z, birds: [], timer: 0, wary: this.rng.range(0.8, 1.3)};
    for (let i = 0; i < n; i++) flock.birds.push(this.perchBird(species, crown));
    this.flocks.push(flock);
  }

  perchBird(species, crown) {
    const a = this.rng.range(0, Math.PI * 2), r = crown.r * this.rng.range(0.55, 0.95), h = this.rng.range(-0.5, 0.6) * crown.r * 0.8;
    const p = new THREE.Vector3(crown.x + Math.cos(a) * r, crown.y + h, crown.z + Math.sin(a) * r);
    return {species, p, vel: new THREE.Vector3(), perch: p.clone(), yaw: this.rng.range(0, 6.28), phase: this.rng.range(0, 6.28), state: 'perched',
      hop: this.rng.range(1, 8), delay: 0, flapT: 0};
  }

  spawnGroundFlock() {
    const app = this.app, w = app.walker;
    for (let k = 0; k < 6; k++) {
      const a = w.yaw + Math.PI + this.rng.range(-0.9, 0.9), d = this.rng.range(25, 55);
      const x = w.x - Math.sin(a + Math.PI) * d, z = w.z - Math.cos(a + Math.PI) * d;
      const s = app.world.sample(x, z, {});
      if (s.water !== undefined || s.forest > 0.35 || s.open < 0.4) continue;
      const species = this.rng.pick(['sparrow', 'finch', 'starling', 'starling']);
      const n = this.rng.int(5, species === 'starling' ? 22 : 12);
      const flock = {kind: 'ground', species, state: 'ground', x, y: s.h, z, birds: [], timer: 0, wary: this.rng.range(0.9, 1.4)};
      for (let i = 0; i < n; i++) {
        const bx = x + this.rng.range(-4, 4), bz = z + this.rng.range(-4, 4);
        const p = new THREE.Vector3(bx, app.world.heightAt(bx, bz) + 0.02, bz);
        flock.birds.push({species, p, vel: new THREE.Vector3(), perch: p.clone(), yaw: this.rng.range(0, 6.28), phase: 0, state: 'ground', hop: this.rng.range(0.3, 3), delay: 0, flapT: 0});
      }
      this.flocks.push(flock);
      return;
    }
  }

  spawnFlier(species) {
    const app = this.app, w = app.walker;
    const a = this.rng.range(0, Math.PI * 2), d = 160;
    const x = w.x + Math.cos(a) * d, z = w.z + Math.sin(a) * d;
    const ground = app.world.smoothHeight(x, z);
    const n = species === 'crow' ? this.rng.int(1, 3) : 1;
    const f = {species, birds: [], life: species === 'buzzard' ? this.rng.range(90, 200) : 60};
    // Crows cross the sky past the walker; a buzzard circles a thermal.
    const tx = w.x + this.rng.range(-50, 50) - x, tz = w.z + this.rng.range(-50, 50) - z, tl = Math.hypot(tx, tz);
    f.centre = new THREE.Vector3(w.x + this.rng.range(-60, 60), 0, w.z + this.rng.range(-60, 60));
    f.radius = this.rng.range(25, 45); f.alt = this.rng.range(45, 80); f.dir = this.rng.sign();
    for (let i = 0; i < n; i++) {
      f.birds.push({species, p: new THREE.Vector3(x + i * 3, ground + this.rng.range(25, 40), z + i * 2), vel: new THREE.Vector3(tx / tl, 0, tz / tl).multiplyScalar(BIRD[species].speed),
        yaw: 0, phase: this.rng.range(0, 6), state: 'flying', delay: 0, flapT: this.rng.range(0, 2), glide: 0, angle: this.rng.range(0, 6.28)});
    }
    this.fliers.push(f);
    if (species === 'buzzard') app.audio && (f.callTimer = this.rng.range(5, 20));
  }

  spawnDucks() {
    const p = this.app.nearPond && this.app.nearPond.pond;
    if (!p || this.flocks.some(f => f.kind === 'ducks' && f.pond === p) || this.app.env.season === 'winter') return;
    if (this.app.nearPond.dist > 90 || this.app.nearPond.dist < 25) return;
    const n = this.rng.int(2, 5);
    const flock = {kind: 'ducks', species: 'duck', state: 'swim', pond: p, x: p.x, y: p.level, z: p.z, birds: [], timer: 0, wary: 1};
    for (let i = 0; i < n; i++) {
      const a = this.rng.range(0, 6.28), r = this.rng.range(0, 0.6) * p.radius;
      const pos = new THREE.Vector3(p.x + Math.cos(a) * r, p.level, p.z + Math.sin(a) * r);
      flock.birds.push({species: 'duck', p: pos, vel: new THREE.Vector3(), perch: pos.clone(), yaw: this.rng.range(0, 6.28), phase: 0, state: 'swim', hop: this.rng.range(2, 8), delay: 0, flapT: 0});
    }
    this.flocks.push(flock);
  }

  spawnHeron() {
    const app = this.app, w = app.walker;
    if (this.herons.length) return;
    // Stand at the shallow margin of a pond or a wide brook, ahead of the walker.
    let spot = null;
    if (app.nearPond && app.nearPond.dist > 40 && app.nearPond.dist < 110) {
      const p = app.nearPond.pond, a = Math.atan2(w.z - p.z, w.x - p.x) + this.rng.range(-1.2, 1.2);
      const R = app.world.pondRadius(p, a) * 0.92;
      spot = {x: p.x + Math.cos(a) * R, z: p.z + Math.sin(a) * R, y: p.level - 0.12, face: a + Math.PI};
    } else {
      const nb = app.world.nearestBrook(w.x, w.z, 120);
      if (nb && nb.dist > 45 && nb.brook.width[nb.index] > 0.7) {
        const b = nb.brook, k = nb.index;
        spot = {x: b.x[k], z: b.z[k], y: b.level[k] - 0.1, face: this.rng.range(0, 6.28)};
      }
    }
    if (!spot) return;
    this.herons.push({p: new THREE.Vector3(spot.x, spot.y, spot.z), vel: new THREE.Vector3(), yaw: spot.face, state: 'stand', phase: 0, t: 0, fold: 1, lift: 0});
    return true;
  }

  // ------------------------------------------------------------- update
  update(dt) {
    const app = this.app, env = app.env, w = app.walker;
    const day = env.elevation > -4;
    const act = app.audio ? app.audio.activity({env}) : 0.5;
    const T = this.timers;
    for (const k in T) T[k] -= dt;
    if (day && T.flock <= 0) {
      T.flock = this.rng.range(14, 40) / Math.max(0.35, act);
      if (this.flocks.filter(f => f.kind === 'tree' && f.state !== 'gone').length < 3) this.spawnTreeFlock(this.flocks.length === 0);
    }
    if (day && T.ground <= 0) { T.ground = this.rng.range(30, 90); if (env.season !== 'winter' || this.rng.chance(0.5)) this.spawnGroundFlock(); }
    if (day && T.crow <= 0) { T.crow = this.rng.range(60, 220); this.spawnFlier('crow'); }
    if (day && T.buzzard <= 0) {
      T.buzzard = this.rng.range(150, 500);
      const s = app.world.sample(w.x, w.z, {});
      if (s.open > 0.35 && env.rain < 0.2 && env.elevation > 12 && !this.fliers.some(f => f.species === 'buzzard')) this.spawnFlier('buzzard');
    }
    if (T.ducks <= 0) { T.ducks = 6; if (day) this.spawnDucks(); }
    if (T.heron <= 0) { T.heron = 30; if (day && this.rng.chance(0.008)) this.spawnHeron(); }

    const threat = this.threat();
    for (const f of this.flocks) this.updateFlock(f, dt, threat);
    this.flocks = this.flocks.filter(f => f.state !== 'gone' && Math.hypot(f.x - w.x, f.z - w.z) < 260);
    for (const f of this.fliers) this.updateFlier(f, dt);
    this.fliers = this.fliers.filter(f => f.life > 0);
    for (const h of this.herons) this.updateHeron(h, dt, threat);
    this.herons = this.herons.filter(h => h.state !== 'gone');
    this.write();
  }

  threat() {
    // How alarming the walker is: running is loud, sitting still is calm.
    const w = this.app.walker;
    const pace = w.speed / Math.max(w.walkSpeed, 0.1);
    return w.sitTarget > 0.5 ? 0.25 : 0.6 + 0.5 * Math.min(pace, 2.2);
  }

  updateFlock(f, dt, threat) {
    const app = this.app, w = app.walker;
    const d = Math.hypot(f.x - w.x, f.z - w.z);
    const spec = BIRD[f.species];
    if (f.state === 'perched' || f.state === 'ground' || f.state === 'swim') {
      const flushAt = (f.kind === 'ducks' ? 16 : f.kind === 'ground' ? 15 : 11) * threat * f.wary;
      if (d < flushAt && w.speed > 0.1) this.flush(f);
      else if (f.kind === 'ground' && w.sitTarget > 0.5 && d < 30) { /* stay and feed */ }
      for (const b of f.birds) {
        b.hop -= dt;
        if (f.state === 'ground') {
          if (b.hop <= 0) {
            b.hop = this.rng.range(0.4, 3);
            // Little hops while feeding; drift away from a nearby walker.
            const away = Math.atan2(b.p.z - w.z, b.p.x - w.x);
            const a = d < 22 ? away + this.rng.range(-0.8, 0.8) : this.rng.range(0, 6.28);
            const step = this.rng.range(0.08, 0.35);
            b.perch.set(b.p.x + Math.cos(a) * step, 0, b.p.z + Math.sin(a) * step);
            b.perch.y = app.world.heightAt(b.perch.x, b.perch.z) + 0.02;
            b.yaw = Math.atan2(Math.cos(a), Math.sin(a));
            b.flapT = 0.12;
          }
          b.p.lerp(b.perch, Math.min(1, dt * 12));
          b.peck = Math.max(0, Math.sin(app.time * 3 + b.phase)) > 0.7 ? 1 : 0;
        } else if (f.state === 'swim') {
          if (b.hop <= 0) {
            b.hop = this.rng.range(3, 9);
            const p = f.pond, away = Math.atan2(b.p.z - w.z, b.p.x - w.x);
            const a = d < 40 ? away : this.rng.range(0, 6.28);
            const R = app.world.pondRadius(p, Math.atan2(b.p.z - p.z, b.p.x - p.x)) * 0.75;
            b.perch.set(clamp(b.p.x + Math.cos(a) * 3, p.x - R, p.x + R), p.level, clamp(b.p.z + Math.sin(a) * 3, p.z - R, p.z + R));
          }
          const dx = b.perch.x - b.p.x, dz = b.perch.z - b.p.z, dl = Math.hypot(dx, dz);
          if (dl > 0.05) { b.p.x += dx / dl * Math.min(dl, dt * 0.45); b.p.z += dz / dl * Math.min(dl, dt * 0.45); b.yaw = Math.atan2(dx, dz); }
          b.p.y = f.pond.level - 0.05 + Math.sin(app.time * 1.3 + b.phase) * 0.012;
        } else {
          if (b.hop <= 0) { b.hop = this.rng.range(2, 9); b.yaw += this.rng.range(-1.5, 1.5); b.flapT = this.rng.chance(0.2) ? 0.25 : 0; }
          b.p.y = b.perch.y + (b.flapT > 0 ? 0.06 : 0);
        }
        b.flapT = Math.max(0, b.flapT - dt);
      }
      return;
    }
    // Flying away.
    f.timer += dt;
    let cx = 0, cy = 0, cz = 0, n = 0;
    for (const b of f.birds) if (b.state === 'flying') { cx += b.p.x; cy += b.p.y; cz += b.p.z; n++; }
    if (n) { cx /= n; cy /= n; cz /= n; }
    for (const b of f.birds) {
      if (b.state !== 'flying') {
        b.delay -= dt;
        if (b.delay <= 0) {
          b.state = 'flying';
          const away = new THREE.Vector3(b.p.x - w.x, 0, b.p.z - w.z).normalize();
          b.vel.set(away.x * spec.speed * 0.6 + this.rng.range(-1.5, 1.5), this.rng.range(2.5, 4.5), away.z * spec.speed * 0.6 + this.rng.range(-1.5, 1.5));
        }
        continue;
      }
      // Loose cohesion toward the flock and a shared heading.
      const ground = app.world.heightAt(b.p.x, b.p.z);
      const toC = new THREE.Vector3(cx - b.p.x, cy - b.p.y, cz - b.p.z).multiplyScalar(0.6);
      const head = f.heading;
      b.vel.x += (toC.x + head.x * spec.speed - b.vel.x) * dt * 1.2;
      b.vel.z += (toC.z + head.z * spec.speed - b.vel.z) * dt * 1.2;
      const wantAlt = f.kind === 'ducks' ? 18 : 9 + 4 * Math.sin(b.phase);
      b.vel.y += ((ground + wantAlt - b.p.y) * 0.5 - b.vel.y) * dt * 1.5;
      if (spec.bound) {
        // Finch-like bounding: bursts of wingbeats, then closed-wing swoops.
        b.flapT -= dt;
        if (b.flapT < -0.25) b.flapT = this.rng.range(0.2, 0.4);
        if (b.flapT < 0) b.vel.y -= 4 * dt;
      }
      b.p.addScaledVector(b.vel, dt);
      b.yaw = Math.atan2(b.vel.x, b.vel.z);
      b.phase += dt * spec.flap * 6.283 * (spec.bound && b.flapT < 0 ? 0 : 1);
    }
    f.x = cx || f.x; f.z = cz || f.z;
    if (f.timer > 14 || Math.hypot(f.x - w.x, f.z - w.z) > 150) f.state = 'gone';
  }

  flush(f) {
    const app = this.app, w = app.walker;
    if (f.state === 'flying') return;
    f.state = 'flying'; f.timer = 0;
    const away = Math.atan2(f.z - w.z, f.x - w.x) + this.rng.range(-0.6, 0.6);
    f.heading = new THREE.Vector3(Math.cos(away), 0, Math.sin(away));
    for (const b of f.birds) { b.delay = this.rng.range(0, f.kind === 'ducks' ? 0.4 : 0.7); b.state = 'waiting'; }
    if (app.audio) app.audio.flush(f.x, f.y + 1, f.z, f.birds.length, Math.hypot(f.x - w.x, f.z - w.z));
    if (f.kind === 'ducks' && app.audio && app.audio.quack) app.audio.quack(f.x, f.y, f.z, Math.hypot(f.x - w.x, f.z - w.z));
    const id = f.kind === 'ducks' ? 'ducks' : f.species === 'starling' ? 'starlings' : 'flock-flush';
    app.sighted && app.sighted(id, {x: f.x, y: f.y, z: f.z});
  }

  updateFlier(f, dt) {
    const app = this.app, w = app.walker, spec = BIRD[f.species];
    f.life -= dt;
    for (const b of f.birds) {
      if (f.species === 'buzzard') {
        // Soar in wide circles, drifting slowly with the wind.
        b.angle += dt * f.dir * spec.speed / f.radius;
        f.centre.x += dt * 0.6; f.centre.z += dt * 0.25;
        const ground = app.world.smoothHeight(f.centre.x, f.centre.z);
        const tx = f.centre.x + Math.cos(b.angle) * f.radius, tz = f.centre.z + Math.sin(b.angle) * f.radius;
        const ty = ground + f.alt + Math.sin(b.angle * 0.5) * 5;
        b.vel.set((tx - b.p.x), (ty - b.p.y) * 0.3, (tz - b.p.z)).clampLength(0, spec.speed * 1.4);
        b.p.addScaledVector(b.vel, dt);
        b.yaw = Math.atan2(b.vel.x, b.vel.z);
        b.bank = -f.dir * 0.35;
        b.flapT -= dt;
        if (b.flapT < -8) b.flapT = this.rng.range(0.8, 1.6);
        b.phase += dt * spec.flap * 6.283 * (b.flapT > 0 ? 1 : 0);
        if (f.callTimer !== undefined) {
          f.callTimer -= dt;
          if (f.callTimer <= 0) { f.callTimer = this.rng.range(12, 40); app.audio && app.audio.mew && app.audio.mew(b.p.x, b.p.y, b.p.z, b.p.distanceTo(app.camera.position)); }
        }
        if (Math.hypot(b.p.x - w.x, b.p.z - w.z) < 150 && b.p.distanceTo(app.camera.position) < 140) app.sighted && app.sighted('buzzard', b.p);
      } else {
        const ground = app.world.smoothHeight(b.p.x, b.p.z);
        b.vel.y = ((ground + 30) - b.p.y) * 0.2;
        b.p.addScaledVector(b.vel, dt);
        b.yaw = Math.atan2(b.vel.x, b.vel.z);
        b.flapT -= dt;
        if (b.flapT < -1.2) b.flapT = this.rng.range(1.5, 3);
        b.phase += dt * spec.flap * 6.283 * (b.flapT > 0 ? 1 : 0);
        if (Math.hypot(b.p.x - w.x, b.p.z - w.z) > 220) f.life = 0;
      }
    }
  }

  updateHeron(h, dt, threat) {
    const app = this.app, w = app.walker;
    const d = Math.hypot(h.p.x - w.x, h.p.z - w.z);
    h.t += dt;
    if (h.state === 'stand') {
      if (d < 70 && d > 30) app.sighted && app.sighted('heron', h.p);
      if (d < 32 * threat) {
        h.state = 'fly'; h.t = 0;
        const away = Math.atan2(h.p.z - w.z, h.p.x - w.x) + this.rng.range(-0.5, 0.5);
        h.vel.set(Math.cos(away) * 3, 1.5, Math.sin(away) * 3);
        app.audio && app.audio.croak && app.audio.croak(h.p.x, h.p.y + 1, h.p.z, d);
        app.sighted && app.sighted('heron', h.p);
      }
      // A slow head-turn now and then.
      if (Math.sin(h.t * 0.3) > 0.98) h.yaw += dt * 0.5;
      if (d > 220) h.state = 'gone';
      return;
    }
    // Heavy, slow wingbeats; the neck draws in and the legs trail.
    h.fold = Math.max(0, h.fold - dt * 1.5);
    const spd = Math.min(10, 3 + h.t * 2.5);
    const dir = new THREE.Vector3(h.vel.x, 0, h.vel.z).normalize();
    h.vel.set(dir.x * spd, Math.max(0, 2.2 - h.t * 0.4), dir.z * spd);
    h.p.addScaledVector(h.vel, dt);
    h.yaw = Math.atan2(h.vel.x, h.vel.z);
    h.phase += dt * 2.1 * 6.283;
    h.lift = Math.min(1, h.t);
    if (h.t > 25) h.state = 'gone';
  }

  // ------------------------------------------------------------- drawing
  write() {
    let n = 0;
    const put = (b, spec, flapAmp, fold, pitch = 0) => {
      if (n >= this.capacity) return;
      this.e.set(pitch, b.yaw, b.bank || 0, 'YXZ');
      this.q.setFromEuler(this.e);
      this.s.set(spec.size * spec.span, spec.size, spec.size);
      // Wing span is in x; body length uses the size directly.
      this.m.compose(b.p, this.q, this.s.set(spec.size * (fold > 0.5 ? 1 : spec.span), spec.size, spec.size));
      this.m.toArray(this.mesh.instanceMatrix.array, n * 16);
      const a = this.mesh.geometry.getAttribute('aBird').array;
      a[n * 4] = b.phase; a[n * 4 + 1] = flapAmp; a[n * 4 + 2] = fold; a[n * 4 + 3] = spec.color;
      n++;
    };
    for (const f of this.flocks) {
      const spec = BIRD[f.species];
      for (const b of f.birds) {
        if (b.state === 'flying') {
          const flapping = !spec.bound || b.flapT > 0;
          put(b, spec, flapping ? 0.9 : 0.05, flapping ? 0 : 0.7, -b.vel.y / spec.speed * 0.4);
        } else {
          const hopping = b.flapT > 0;
          if (hopping) b.phase += 0.9;
          put(b, spec, hopping ? 0.8 : 0, hopping ? 0.2 : 1, b.peck ? 0.5 : 0);
        }
      }
    }
    for (const f of this.fliers) {
      const spec = BIRD[f.species];
      for (const b of f.birds) put(b, spec, b.flapT > 0 ? (f.species === 'crow' ? 0.7 : 0.45) : 0.03, 0);
    }
    this.mesh.count = n;
    this.mesh.instanceMatrix.needsUpdate = true;
    this.mesh.geometry.getAttribute('aBird').needsUpdate = true;
    // Herons.
    let h = 0;
    for (const her of this.herons) {
      this.e.set(her.state === 'fly' ? -0.1 : 0, her.yaw, 0, 'YXZ'); this.q.setFromEuler(this.e);
      this.m.compose(her.p, this.q, this.s.set(1, 1, 1));
      this.m.toArray(this.heronMesh.instanceMatrix.array, h * 16);
      const a = this.heronMesh.geometry.getAttribute('aBird').array;
      a[h * 4] = her.phase; a[h * 4 + 1] = 0; a[h * 4 + 2] = 0; a[h * 4 + 3] = 8;
      h++;
    }
    this.heronMesh.count = h;
    this.heronMesh.instanceMatrix.needsUpdate = true;
    this.heronMesh.geometry.getAttribute('aBird').needsUpdate = true;
    // A flying heron is drawn as a big grey bird with slow wingbeats.
    for (const her of this.herons) if (her.state === 'fly' && n < this.capacity) {
      this.heronMesh.count = 0;
      put({p: her.p, yaw: her.yaw, phase: her.phase}, {size: 0.95, span: 1.9, color: 8}, 0.75, 0);
      this.mesh.count = n;
    }
  }

  dispose() {
    this.app.scene.remove(this.group);
    this.mesh.geometry.dispose(); this.mesh.material.dispose();
    this.heronMesh.geometry.dispose(); this.heronMesh.material.dispose();
  }
}
