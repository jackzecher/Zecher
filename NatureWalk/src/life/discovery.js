// Notices things worth remembering: landmarks in view, water, cliffs, the
// sky and weather, and now and then a shooting star on a clear night.
import * as THREE from 'three';
import {SKY} from '../render/sky.js';
import {PLANT} from '../world/scatter.js';
import {brookSurface} from '../world/worldgen.js';
import {Rng, smoothstep} from '../core/random.js';

const FEATURE_RANGE = {'ancient-tree': 40, tor: 45, 'standing-stones': 40, 'giant-log': 22, 'fairy-ring': 9, 'stone-wall': 24};

export class Discovery {
  constructor(app) {
    this.app = app;
    this.rng = new Rng((Math.random() * 1e9) | 0);
    this.timer = 0; this.slow = 0;
    this.hold = {};           // seconds a condition has held
    this.v = new THREE.Vector3(); this.fwd = new THREE.Vector3();
    this.s = {};
    this.thunderTimer = this.rng.range(20, 60);
    this.flash = 0;
    // Shooting star: a short streak, drawn additively in the far sky.
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(12), 3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 0, 1, 1, 1, 1, 0], 2));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    this.meteorMesh = new THREE.Mesh(g, new THREE.ShaderMaterial({transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false,
      uniforms: {uFade: {value: 0}},
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `uniform float uFade; varying vec2 vUv;
        void main(){ float across = 1.0 - abs(vUv.y * 2.0 - 1.0); float a = pow(vUv.x, 2.5) * across * across * uFade;
          gl_FragColor = vec4(vec3(1.0, 0.95, 0.85) * 9.0 * a, 1.0); }`}));
    this.meteorMesh.frustumCulled = false; this.meteorMesh.visible = false; this.meteorMesh.renderOrder = 6;
    app.scene.add(this.meteorMesh);
    this.meteor = null;
  }

  held(key, cond, dt, need) {
    this.hold[key] = cond ? (this.hold[key] || 0) + dt : 0;
    return this.hold[key] >= need;
  }

  inView(x, y, z, margin = 0.9) {
    this.v.set(x, y, z).project(this.app.camera);
    if (!(this.v.z < 1 && Math.abs(this.v.x) < margin && Math.abs(this.v.y) < margin)) return false;
    // Not hidden behind a rise in the ground.
    const c = this.app.camera.position, world = this.app.world;
    for (let k = 1; k < 8; k++) {
      const t = k / 8, px = c.x + (x - c.x) * t, pz = c.z + (z - c.z) * t, py = c.y + (y - c.y) * t;
      if (world.heightAt(px, pz) > py + 0.3) return false;
    }
    return true;
  }

  update(dt) {
    const app = this.app;
    this.updateMeteor(dt);
    this.flash = Math.max(0, this.flash - dt * 3);
    this.timer -= dt;
    this.age = (this.age || 0) + dt;
    if (this.timer > 0 || this.age < 5) return;
    const step = 0.5;
    this.timer = step;
    const env = app.env, w = app.walker, world = app.world, see = (id, p) => app.sighted(id, p);
    const q = world.sample(w.x, w.z, this.s);
    app.camera.getWorldDirection(this.fwd);
    const fx = this.fwd.x, fz = this.fwd.z, fl = Math.hypot(fx, fz) || 1;

    // Landmarks in the generated cells around the walker.
    for (const cell of app.nearCells || []) for (const f of cell.features) {
      const r = FEATURE_RANGE[f.id] || 30;
      const d = Math.hypot(f.x - w.x, f.z - w.z);
      if (d < r && (d < 6 || this.inView(f.x, f.y, f.z))) see(f.id, f);
    }
    // Broad areas: being inside one is enough.
    for (const site of world.sitesNear(w.x, w.z, 50)) {
      if (site.id !== 'wildflowers' && site.id !== 'boulder-field' && site.id !== 'birch-glade') continue;
      if (site.id === 'wildflowers' && (env.season === 'winter' || env.season === 'autumn')) continue;
      if (Math.hypot(site.x - w.x, site.z - w.z) < site.radius * 0.75) see(site.id, site);
    }
    // Water.
    if (app.nearPond && app.nearPond.dist < 28) {
      const p = app.nearPond.pond;
      if (this.inView(p.x, p.level, p.z, 1.1) || app.nearPond.dist < 4) see(p.lake ? 'lake' : 'pond', p);
    }
    const nb = world.nearestBrook(w.x, w.z, 26);
    if (nb) {
      const b = nb.brook, k = nb.index, n = b.x.length;
      for (let i = Math.max(0, k - 4); i <= Math.min(n - 2, k + 4); i++) {
        if (!b.falls[i]) continue;
        const t = 0.64;
        const x = b.x[i] + (b.x[i + 1] - b.x[i]) * t, z = b.z[i] + (b.z[i + 1] - b.z[i]) * t;
        const y = brookSurface(b, i, t);
        if (Math.hypot(x - w.x, z - w.z) < 22 && this.inView(x, y, z, 1)) { see('cascade', {x, z}); break; }
      }
      if (b.gorge && b.bank[k] > 1 && nb.dist < 20) see('gorge', {x: b.x[k], z: b.z[k]});
    }
    // Cliffs: near the face and looking at it.
    for (const c of world.cliffsNear(w.x, w.z, 70)) {
      const dx = w.x - c.cx, dz = w.z - c.cz;
      const u = dx * c.ux + dz * c.uz;
      const face = world.cliffCross(c, u) - 2.2;
      const v = -dx * c.uz + dz * c.ux - face;
      if (Math.abs(u) > c.half - 40 || v > 8 || v < -55) continue;
      const fx0 = c.cx + c.ux * u - c.uz * face, fz0 = c.cz + c.uz * u + c.ux * face;
      if (!this.inView(fx0, world.heightAt(fx0, fz0) + c.height * 0.34, fz0, 1)) continue;
      see('cliff', {x: fx0, z: fz0});
      if (c.height > 21) see('great-cliff', {x: fx0, z: fz0});
    }
    // Mushrooms in the litter close by.
    if (env.season === 'autumn' || q.moist > 0.6) {
      for (const cell of app.nearCells || []) {
        if (Math.abs(cell.cx * 32 + 16 - w.x) > 40 || Math.abs(cell.cz * 32 + 16 - w.z) > 40) continue;
        for (const p of cell.plants) if (p.type === PLANT.mushroom && Math.hypot(p.x - w.x, p.z - w.z) < 5) { see('mushrooms', p); break; }
      }
    }
    // A view from on high.
    this.slow -= step;
    if (this.slow <= 0) {
      this.slow = 3;
      let sum = 0;
      for (let k = 0; k < 8; k++) { const a = k / 8 * Math.PI * 2; sum += world.smoothHeight(w.x + Math.cos(a) * 160, w.z + Math.sin(a) * 160); }
      if (q.h - sum / 8 > 17 && q.forest < 0.55) see('hilltop', {x: w.x, z: w.z});
    }

    // Seasons.
    if (this.held('autumn', env.season === 'autumn' && q.forest > 0.4 && env.elevation > 5, step, 20)) see('autumn-woods');
    if (this.held('blossom', env.season === 'spring' && app.particles && app.particles.leafLevel > 0.02, step, 8)) see('blossom');

    // Sky and weather.
    const sun = env.sunDir, sunAhead = (fx * sun.x + fz * sun.z) / fl / (Math.hypot(sun.x, sun.z) || 1);
    const clearish = env.state.sun > 0.4;
    if (this.held('sunrise', env.isDawn && env.elevation > -1 && env.elevation < 6 && clearish && sunAhead > 0.4, step, 4)) see('sunrise');
    if (this.held('sunset', env.isDusk && env.elevation > -1 && env.elevation < 6 && clearish && sunAhead > 0.4, step, 4)) see('sunset');
    const lookingUp = w.pitch > 0.12 || q.forest < 0.45;
    if (this.held('stars', SKY.uStars.value > 0.75 && env.state.cover < 0.45 && lookingUp, step, 6)) see('starry-night');
    const moonFull = Math.abs(env.moonPhase - 0.5) < 0.09 && env.moonDir.y > 0.08 && env.elevation < -6 && env.state.cover < 0.6;
    if (moonFull && this.inView(app.camera.position.x + env.moonDir.x * 500, app.camera.position.y + env.moonDir.y * 500, app.camera.position.z + env.moonDir.z * 500, 0.8)) see('full-moon');
    if (this.held('mist', env.mist > 0.45, step, 8)) see('morning-mist');
    if (this.held('rain', env.rain > 0.3, step, 10)) see('rain-shower');
    if (this.held('snow', env.snowing > 0.3, step, 6)) see('snowfall');
    if (env.rainbow > 0.45 && sunAhead < -0.4 && w.pitch > -0.3) see('rainbow');

    // Thunder rolls during the heaviest rain.
    if (env.rain > 0.7 && env.state.cover > 0.8) {
      this.thunderTimer -= step;
      if (this.thunderTimer <= 0) {
        this.thunderTimer = this.rng.range(40, 160);
        if (this.rng.chance(0.5)) {
          const dist = this.rng.range(1500, 6000);
          this.flash = 0.6 * Math.exp(-dist / 3000);
          app.audio && app.audio.thunder(dist);
          app.heard('thunder');
        }
      }
    }
    // Shooting stars are rare: roughly one in a long clear night.
    if (SKY.uStars.value > 0.85 && env.state.cover < 0.35 && !this.meteor && w.pitch > -0.15 && this.rng.chance(step / 7200)) this.startMeteor();
  }

  startMeteor() {
    const cam = this.app.camera;
    cam.getWorldDirection(this.fwd);
    const yaw = Math.atan2(this.fwd.x, this.fwd.z) + this.rng.range(-0.35, 0.35);
    const el = Math.max(0.35, Math.asin(Math.max(-1, Math.min(1, this.fwd.y))) + this.rng.range(0.05, 0.3));
    const start = new THREE.Vector3(Math.sin(yaw) * Math.cos(el), Math.sin(el), Math.cos(yaw) * Math.cos(el)).multiplyScalar(1500);
    const across = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw)).multiplyScalar(this.rng.sign());
    const dir = across.multiplyScalar(0.9).add(new THREE.Vector3(0, -0.45, 0)).normalize();
    this.meteor = {start, dir, t: 0, dur: this.rng.range(0.6, 1.1), len: this.rng.range(60, 140), speed: this.rng.range(250, 420), seen: false};
  }

  updateMeteor(dt) {
    const m = this.meteor, mesh = this.meteorMesh;
    if (!m) { mesh.visible = false; return; }
    m.t += dt;
    if (m.t > m.dur) { this.meteor = null; mesh.visible = false; return; }
    const cam = this.app.camera.position;
    const head = m.start.clone().addScaledVector(m.dir, m.speed * m.t).add(cam);
    const tail = head.clone().addScaledVector(m.dir, -Math.min(m.len, m.speed * m.t + 5));
    const side = new THREE.Vector3().crossVectors(m.dir, head.clone().sub(cam).normalize()).normalize().multiplyScalar(1.4);
    const a = mesh.geometry.getAttribute('position').array;
    const put = (i, p, s) => { a[i * 3] = p.x + side.x * s; a[i * 3 + 1] = p.y + side.y * s; a[i * 3 + 2] = p.z + side.z * s; };
    put(0, tail, -1); put(1, tail, 1); put(2, head, 1); put(3, head, -1);
    mesh.geometry.getAttribute('position').needsUpdate = true;
    mesh.material.uniforms.uFade.value = smoothstep(0, 0.12, m.t) * (1 - smoothstep(m.dur * 0.6, m.dur, m.t));
    mesh.visible = true;
    if (!m.seen && m.t > 0.2 && this.inView(head.x, head.y, head.z, 0.95)) { m.seen = true; this.app.sighted('meteor'); }
  }

  dispose() { this.app.scene.remove(this.meteorMesh); this.meteorMesh.geometry.dispose(); this.meteorMesh.material.dispose(); }
}
