// The walker: an unhurried first-person body that follows the ground,
// slows on slopes and in water, steps around trunks and over small logs,
// and reports footsteps by surface.
import * as THREE from 'three';
import {clamp, lerp, smoothstep} from '../core/random.js';

export const EYE = 1.62;

export class Walker {
  constructor(world, scatter, camera) {
    this.world = world; this.scatter = scatter; this.camera = camera;
    this.x = 0; this.z = 0; this.y = 0; this.ground = 0;
    this.yaw = 0; this.pitch = -0.04;
    this.vx = 0; this.vz = 0;
    this.speed = 0;
    this.walkSpeed = 1.35; this.runSpeed = 2.6;
    this.bob = 0; this.bobAmount = 1; this.stepPhase = 0;
    this.sitting = 0; this.sitTarget = 0;
    this.s = {};
    this.surface = 'grass';
    this.inWater = 0;
    this.onStep = null;
    this.eyeY = 0;
    this.lean = 0;
    this.fovBase = 62;
  }

  place(x, z, yaw) {
    this.x = x; this.z = z; this.yaw = yaw;
    this.ground = this.groundAt(x, z);
    this.y = this.ground;
    this.eyeY = this.y + EYE;
  }

  groundAt(x, z) {
    const s = this.world.sample(x, z, this.s);
    let g = s.h;
    if (s.water !== undefined) g = Math.max(s.h, Math.min(s.water - 0.25, s.h + 0.0));
    return g;
  }

  colliders(x, z) {
    const out = [];
    const cx = Math.floor(x / 32), cz = Math.floor(z / 32);
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
      if (!this.scatter.has(cx + i, cz + j, true)) continue;
      const c = this.scatter.get(cx + i, cz + j, true);
      for (const k of c.colliders) if (Math.abs(k.x - x) < 6 && Math.abs(k.z - z) < 6) out.push(k);
    }
    return out;
  }

  update(dt, input, look) {
    // Looking.
    this.yaw += look.dx;
    this.pitch = clamp(this.pitch + look.dy, -1.25, 1.2);
    this.sitting = lerp(this.sitting, this.sitTarget, 1 - Math.exp(-dt * 2.2));
    const seated = this.sitTarget > 0.5;

    // Desired velocity in world space.
    const fwdX = -Math.sin(this.yaw), fwdZ = -Math.cos(this.yaw);
    const rightX = Math.cos(this.yaw), rightZ = -Math.sin(this.yaw);
    let target = (input.running ? this.runSpeed : this.walkSpeed) * (seated ? 0 : 1);
    let dx = (fwdX * input.y + rightX * input.x) * target;
    let dz = (fwdZ * input.y + rightZ * input.x) * target;

    // Slopes and water slow the stride.
    const s = this.world.sample(this.x, this.z, this.s);
    const n = this.world.normalAt(this.x, this.z, 0.8);
    const sp = Math.hypot(dx, dz);
    if (sp > 1e-3) {
      const ux = dx / sp, uz = dz / sp;
      const along = -(n[0] * ux + n[2] * uz) / Math.max(n[1], 0.2);   // rise per metre along travel
      let k = along > 0 ? clamp(1 - along * 1.4, 0.3, 1) : clamp(1 + along * 0.35, 0.75, 1);
      const depth = s.water !== undefined ? s.water - s.h : 0;
      if (depth > 0) k *= clamp(1 - depth * 1.1, 0.35, 1);
      dx *= k; dz *= k;
    }
    const acc = 1 - Math.exp(-dt * (sp > 1e-3 ? 4.5 : 6));
    this.vx = lerp(this.vx, dx, acc); this.vz = lerp(this.vz, dz, acc);

    let nx = this.x + this.vx * dt, nz = this.z + this.vz * dt;
    // Too steep or too deep: slide back along the contour.
    const blocked = (x, z) => {
      const q = this.world.sample(x, z, {});
      if (q.water !== undefined && q.water - q.h > 0.75) return true;
      const qn = this.world.normalAt(x, z, 0.6);
      return qn[1] < 0.6 && q.h > this.ground + 0.05;
    };
    if (blocked(nx, nz)) {
      if (!blocked(nx, this.z)) nz = this.z;
      else if (!blocked(this.x, nz)) nx = this.x;
      else { nx = this.x; nz = this.z; this.vx *= 0.2; this.vz *= 0.2; }
    }
    // Trunks, boulders, walls; small logs can be stepped over.
    for (const c of this.colliders(nx, nz)) {
      if (c.log && c.top !== undefined && c.top - this.ground < 0.55) continue;
      if (c.log && c.bottom > this.ground + 1.90) continue;
      const ox = nx - c.x, oz = nz - c.z, d = Math.hypot(ox, oz), r = c.r + 0.28;
      if (d < r && d > 1e-4) { nx = c.x + ox / d * r; nz = c.z + oz / d * r; }
    }
    const moved = Math.hypot(nx - this.x, nz - this.z);
    this.x = nx; this.z = nz;
    this.speed = moved / Math.max(dt, 1e-4);

    // Ground following, smoothed so small bumps do not jolt the view.
    const g = this.groundAt(this.x, this.z);
    let step = 0;
    for (const c of this.colliders(this.x, this.z)) {
      if (c.log && c.top !== undefined && Math.hypot(this.x - c.x, this.z - c.z) < c.r + 0.1 && c.top - g < 0.55) step = Math.max(step, c.top - g);
    }
    this.ground = g + step;
    this.y = lerp(this.y, this.ground, 1 - Math.exp(-dt * (this.ground > this.y ? 14 : 9)));
    const q = this.world.sample(this.x, this.z, this.s);
    this.inWater = q.water !== undefined ? clamp((q.water - q.h) / 0.5, 0, 1) : 0;
    this.surface = this.surfaceAt(q);

    // Head bob and footsteps.
    const pace = this.speed / this.walkSpeed;
    if (this.speed > 0.15) {
      const prev = this.stepPhase;
      this.stepPhase += dt * (1.75 + 0.45 * Math.min(pace, 2)) * Math.PI;
      if (Math.floor(prev / Math.PI) !== Math.floor(this.stepPhase / Math.PI) && this.onStep) this.onStep(this.surface, Math.min(pace, 2), this.inWater);
    }
    const amp = smoothstep(0.1, 1.2, this.speed) * this.bobAmount;
    const bobY = Math.abs(Math.sin(this.stepPhase)) * 0.035 * amp - 0.017 * amp;
    const bobX = Math.sin(this.stepPhase) * 0.018 * amp;
    // Breathing while still.
    const breathe = Math.sin(performance.now() * 0.0011) * 0.006;
    const sitDrop = this.sitting * 0.95;
    const eye = this.y + EYE - sitDrop + bobY + breathe;
    this.eyeY = eye;

    const cam = this.camera;
    cam.position.set(this.x + rightX * bobX, eye, this.z + rightZ * bobX);
    cam.rotation.order = 'YXZ';
    cam.rotation.set(this.pitch, this.yaw, Math.sin(this.stepPhase) * 0.004 * amp);
    cam.updateMatrixWorld();
  }

  surfaceAt(q) {
    if (q.water !== undefined) return 'water';
    if (this.snow > 0.3) return 'snow';
    if (q.waterEdge < 1.2) return 'mud';
    const n = this.world.normalAt(this.x, this.z, 0.8);
    if (q.rock > 0.6 || n[1] < 0.75) return 'rock';
    return q.forest > 0.5 ? 'litter' : 'grass';
  }
}
