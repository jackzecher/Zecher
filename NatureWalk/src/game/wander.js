// Wander: the walk takes itself. A slow amble that drifts toward water,
// clearings and landmarks, keeps off steep ground, steps around trunks,
// pauses now and then, and lets the gaze wander a little.
import {Rng, clamp, smoothstep} from '../core/random.js';

export class Wander {
  constructor(app) {
    this.app = app;
    this.rng = new Rng((Math.random() * 1e9) | 0);
    this.heading = app.walker.yaw;
    this.pause = 0;
    this.goal = null;
    this.goalTimer = 0;
    this.gaze = 0; this.gazeT = 0; this.gazeTimer = 3;
    this.pitchT = -0.04;
    this.s = {};
  }

  // Returns {x, y, running} for the walker and {dx, dy} look deltas.
  update(dt) {
    const app = this.app, w = app.walker, world = app.world;
    this.goalTimer -= dt;
    if (!this.goal || this.goalTimer <= 0 || Math.hypot(this.goal.x - w.x, this.goal.z - w.z) < 8) this.pickGoal();

    // Pauses to look around, longer near water and landmarks.
    if (this.pause > 0) {
      this.pause -= dt;
      this.lookAround(dt, 1);
      return {move: {x: 0, y: 0, running: false}, look: this.turnToward(dt, this.heading + this.gaze, 0.6)};
    }
    if (this.rng.chance(dt / 70)) { this.pause = this.rng.range(4, 12); this.gazeT = this.rng.range(-1.2, 1.2); }

    // Steer: goal direction, plus a feeler fan that scores ground ahead.
    const goalDir = Math.atan2(-(this.goal.x - w.x), -(this.goal.z - w.z));
    let best = this.heading, bestScore = -1e9;
    for (let k = -6; k <= 6; k++) {
      const a = this.heading + k * 0.18;
      let score = -Math.abs(angle(a - goalDir)) * 0.6 - Math.abs(k) * 0.04;
      for (const d of [2.5, 6, 11]) {
        const x = w.x - Math.sin(a) * d, z = w.z - Math.cos(a) * d;
        const q = world.sample(x, z, this.s);
        if (q.water !== undefined && q.water - q.h > 0.35) score -= 6 / d;
        const n = world.normalAt(x, z, 1);
        if (n[1] < 0.78) score -= (0.78 - n[1]) * 30 / d;
        for (const c of w.colliders(x, z)) if (Math.hypot(c.x - x, c.z - z) < c.r + 0.7) score -= 4 / d;
        score -= q.forest * 0.15;   // prefer open ways through the trees
      }
      if (score > bestScore) { bestScore = score; best = a; }
    }
    this.heading += clamp(angle(best - this.heading), -0.8 * dt, 0.8 * dt);
    this.lookAround(dt, 0.35);
    const look = this.turnToward(dt, this.heading + this.gaze * 0.5, 1.6);
    // Move straight along the facing direction.
    const facing = angle(this.heading - w.yaw);
    const go = smoothstep(0.9, 0.2, Math.abs(facing));
    return {move: {x: 0, y: 0.85 * go, running: false}, look};
  }

  lookAround(dt, amount) {
    this.gazeTimer -= dt;
    if (this.gazeTimer <= 0) {
      this.gazeTimer = this.rng.range(3, 9);
      this.gazeT = this.rng.range(-0.9, 0.9) * amount;
      this.pitchT = this.rng.chance(0.15) ? this.rng.range(0.15, 0.45) : this.rng.range(-0.12, 0.05);
    }
    this.gaze += (this.gazeT - this.gaze) * Math.min(1, dt * 0.5);
  }

  turnToward(dt, yaw, rate) {
    const w = this.app.walker;
    const dyaw = angle(yaw - w.yaw) * Math.min(1, dt * rate);
    const dpitch = (this.pitchT - w.pitch) * Math.min(1, dt * 0.6);
    return {dx: dyaw, dy: dpitch};
  }

  pickGoal() {
    const app = this.app, w = app.walker, world = app.world;
    this.goalTimer = this.rng.range(60, 150);
    // Something interesting within reach, else a far point roughly ahead.
    const options = [];
    if (app.nearPond && app.nearPond.dist > 12 && app.nearPond.dist < 120) options.push({x: app.nearPond.pond.x, z: app.nearPond.pond.z, w: 2});
    const nb = world.nearestBrook(w.x, w.z, 100);
    if (nb && nb.dist > 15) options.push({x: nb.brook.x[nb.index], z: nb.brook.z[nb.index], w: 1.5});
    for (const s of world.sitesNear(w.x, w.z, 260)) if (Math.hypot(s.x - w.x, s.z - w.z) > 30) options.push({x: s.x, z: s.z, w: 1});
    if (options.length && this.rng.chance(0.55)) {
      const o = options[this.rng.weighted(options.map(o => o.w))];
      this.goal = {x: o.x, z: o.z};
    } else {
      const a = w.yaw + this.rng.range(-0.9, 0.9), d = this.rng.range(150, 300);
      this.goal = {x: w.x - Math.sin(a) * d, z: w.z - Math.cos(a) * d};
    }
  }
}

function angle(a) {
  a = (a + Math.PI) % (Math.PI * 2);
  if (a < 0) a += Math.PI * 2;
  return a - Math.PI;
}
