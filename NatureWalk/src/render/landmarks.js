// Landmarks built as real, site-specific geometry: the fallen giant, the
// dry-stone wall, the granite tor, the boulder field and the stone ring.
// Scatter cells describe each one (placement, collision and a small grid of
// ground heights); this module turns a description into a mesh once, while
// its cell is near, and frees it when the cell goes. Stone landmarks share the
// scanned rock material from the prop system, so their surfaces match every
// other rock in the walk.
import * as THREE from 'three';
import {Rng, clamp, smoothstep} from '../core/random.js';
import {Noise2D} from '../core/noise.js';
import {patch, GLSL_SURFACE_RELIEF} from './shared.js';

const V3 = THREE.Vector3;
const UP = new V3(0, 1, 0);
const FADE = [120, 140];

// Ground height from a landmark's grid (world coordinates).
export function groundFrom(grid, x, z) {
  const fx = clamp((x - grid.x0) / grid.step, 0, grid.nx - 1.001), fz = clamp((z - grid.z0) / grid.step, 0, grid.nz - 1.001);
  const i = Math.floor(fx), j = Math.floor(fz), u = fx - i, v = fz - j, n = grid.nx, h = grid.h;
  const a = h[j * n + i], b = h[j * n + i + 1], c = h[(j + 1) * n + i], d = h[(j + 1) * n + i + 1];
  return (a + (b - a) * u) + ((c + (d - c) * u) - (a + (b - a) * u)) * v;
}

const angDist = (a, b) => { const d = Math.abs(((a - b) % (Math.PI * 2) + Math.PI * 3) % (Math.PI * 2) - Math.PI); return d; };

// ------------------------------------------------------------------ mesh building
class Builder {
  constructor() { this.pos = []; this.uv = []; this.mat = []; this.gnd = []; this.idx = []; }
  get count() { return this.pos.length / 3; }
  vert(p, u, v, m = [0, 0, 0, 0], g = 1) {
    this.pos.push(p.x, p.y, p.z); this.uv.push(u, v); this.mat.push(m[0], m[1], m[2], m[3]); this.gnd.push(g);
    return this.count - 1;
  }
  tri(a, b, c) { this.idx.push(a, b, c); }
  quad(a, b, c, d) { this.idx.push(a, b, d, a, d, c); }
  geometry(seams = []) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(this.uv, 2));
    g.setAttribute('aMat', new THREE.Float32BufferAttribute(this.mat, 4));
    g.setAttribute('aGround', new THREE.Float32BufferAttribute(this.gnd, 1));
    g.setIndex(this.idx);
    g.computeVertexNormals();
    // Tubes duplicate a seam column for texture wrap; share its normal.
    const n = g.getAttribute('normal');
    for (const [a, b] of seams) {
      const x = n.getX(a) + n.getX(b), y = n.getY(a) + n.getY(b), z = n.getZ(a) + n.getZ(b), l = Math.hypot(x, y, z) || 1;
      n.setXYZ(a, x / l, y / l, z / l); n.setXYZ(b, x / l, y / l, z / l);
    }
    g.computeBoundingSphere();
    return g;
  }
}

// A tapered tube along a polyline, with a parallel-transported frame.
// rad(i, k, theta) gives the radius; mat(i, k) the material weights.
function tube(B, pts, sides, rad, mat, {cap = 'wood', uScale = 1, seams, ground} = {}) {
  const base = B.count;
  const n0 = new V3(), b0 = new V3();
  let prevT = null;
  let vAcc = 0;
  for (let i = 0; i < pts.length; i++) {
    const t = (i < pts.length - 1 ? pts[i + 1].clone().sub(pts[i]) : pts[i].clone().sub(pts[i - 1])).normalize();
    if (!prevT) { n0.crossVectors(t, Math.abs(t.y) < 0.9 ? UP : new V3(1, 0, 0)).normalize(); }
    else { const ax = new V3().crossVectors(prevT, t); const s = ax.length(); if (s > 1e-6) n0.applyAxisAngle(ax.normalize(), Math.asin(Math.min(1, s))); }
    b0.crossVectors(t, n0).normalize();
    prevT = t;
    if (i > 0) vAcc += pts[i].distanceTo(pts[i - 1]);
    for (let k = 0; k <= sides; k++) {
      const a = k / sides * Math.PI * 2;
      const r = rad(i, k % sides, a);
      const p = pts[i].clone().addScaledVector(n0, Math.cos(a) * r).addScaledVector(b0, Math.sin(a) * r);
      B.vert(p, k / sides * uScale, vAcc / 1.1, mat(i, k % sides), ground ? ground(p) : 1);
    }
    if (seams) seams.push([base + i * (sides + 1), base + i * (sides + 1) + sides]);
  }
  const ring = sides + 1;
  for (let i = 0; i < pts.length - 1; i++) for (let k = 0; k < sides; k++) {
    const a = base + i * ring + k;
    B.quad(a, a + 1, a + ring, a + ring + 1);
  }
  if (cap) {
    // A broken end: a ragged cone of exposed wood.
    const last = pts.length - 1, dir = pts[last].clone().sub(pts[last - 1]).normalize();
    const tip = pts[last].clone().addScaledVector(dir, rad(last, 0, 0) * 0.6);
    const c = B.vert(tip, 0.5, vAcc / 1.1 + 0.2, [0, 1, 0, 0], ground ? ground(tip) : 1);
    const lr = base + last * ring;
    for (let k = 0; k < sides; k++) B.tri(lr + k, c, lr + k + 1);
  }
}

// ------------------------------------------------------------------ the fallen giant
function giantLogGeometry(d) {
  const rng = new Rng(d.seed), noise = new Noise2D(d.seed & 0xffff);
  const B = new Builder(), seams = [];
  const L = d.length, cs = Math.cos(d.pitch);
  const A = new V3(d.ux * cs, Math.sin(d.pitch), d.uz * cs).normalize();
  const side = new V3().crossVectors(A, UP).normalize();
  const upv = new V3().crossVectors(side, A).normalize();
  const origin = new V3(d.x, d.y, d.z);
  const toWorld = p => p.clone().add(origin);
  const ground = p => { const w = toWorld(p); return w.y - groundFrom(d.ground, w.x, w.z); };
  const axis = t => A.clone().multiplyScalar(t);
  const dirAt = a => upv.clone().multiplyScalar(Math.cos(a)).addScaledVector(side, Math.sin(a));

  // Noise round the trunk must wrap, or the seam column would crack open.
  const pn = (a, f, t = 0, o = 0) => noise.get(Math.cos(a) * f + t, Math.sin(a) * f + o);
  const phase = rng.range(0, 6.28), lobes = rng.int(5, 7);
  const splitA = rng.range(-1.1, 1.1), split0 = L * rng.range(0.35, 0.5), split1 = L * rng.range(0.72, 0.88);
  const endLen = rng.range(0.8, 1.4), Lb = L - endLen;
  const hinge = rng.range(0, 6.28), spikes = [];
  for (let k = 0, n = rng.int(6, 10); k < n; k++) spikes.push({a: hinge + rng.gauss(0, 0.8), w: rng.range(0.08, 0.22), h: rng.range(0.2, 0.75) * (k < 2 ? 1.25 : 1), rho: rng.range(0.3, 1)});
  const baseR = t => d.r0 + (d.r1 - d.r0) * t / L;
  const bareAt = (t, a) => smoothstep(0.22, 0.38, noise.get(t * 0.22, Math.cos(a) * 0.9 + 3) * 0.55 + noise.get(t * 0.6 + 7, Math.sin(a) * 1.4) * 0.3 + 0.32 * t / L + 0.18 * Math.max(0, Math.cos(a)) - 0.25);
  const splitAt = (t, a) => t < split0 || t > split1 ? 0 : smoothstep(0.1, 0.025, angDist(a, splitA)) * Math.pow(Math.sin(Math.PI * (t - split0) / (split1 - split0)), 0.6);
  const radius = (t, a) => {
    let r = baseR(t) * (1 + 0.38 * Math.exp(-t / 0.8));
    r *= 1 + 0.42 * Math.exp(-t / 0.7) * Math.pow(0.5 + 0.5 * Math.cos(lobes * a + phase), 3);
    r *= 1 - 0.045 * Math.cos(2 * a);
    r += 0.035 * pn(a, 1.3, t * 0.8) + 0.012 * pn(a, 5, t * 3.1, 11);
    // Deep bark fissures running along the trunk.
    r += 0.016 * (1 - Math.abs(Math.sin(a * 17 + 2.2 * pn(a, 0.7, t * 0.35, 5))));
    r -= 0.03 * bareAt(t, a);
    r -= 0.32 * baseR(t) * splitAt(t, a);
    return r;
  };
  // Angular samples, refined around the split so it reads as a real crack.
  const thetas = [];
  const SIDES = 44;
  for (let k = 0; k < SIDES; k++) thetas.push(k / SIDES * Math.PI * 2);
  for (const o of [-0.09, -0.045, -0.018, 0.018, 0.045, 0.09]) thetas.push(((splitA + o) % (Math.PI * 2) + Math.PI * 2) % (Math.PI * 2));
  thetas.sort((a, b) => a - b);
  thetas.push(thetas[0] + Math.PI * 2);
  const ring = thetas.length;
  // Bark texture at the trees' density, about one repeat per metre each way.
  const uWrap = Math.max(3, Math.round(Math.PI * 2 * d.r0)), vPerM = uWrap / (Math.PI * 2 * d.r0);
  const ts = [];
  for (let t = 0; t < 1.6; t += 0.12) ts.push(t);
  for (let t = 1.6; t < Lb; t += 0.24) ts.push(t);
  ts.push(Lb);
  const base = B.count;
  for (const t of ts) {
    for (let k = 0; k < ring; k++) {
      const a = thetas[k];
      const r = radius(t, a);
      const p = axis(t).addScaledVector(dirAt(a), r);
      const sp = splitAt(t, a);
      B.vert(p, a / (Math.PI * 2) * uWrap, t * vPerM, [bareAt(t, a) * (1 - sp), sp, 0, 0], ground(p));
    }
    seams.push([B.count - ring, B.count - 1]);
  }
  for (let i = 0; i < ts.length - 1; i++) for (let k = 0; k < ring - 1; k++) {
    const a = base + i * ring + k;
    B.quad(a, a + 1, a + ring, a + ring + 1);
  }
  // Snapped crown end: a jagged lip of bark, then a fractured face of long
  // splinters along the grain, longest on the hinge side where the fibres tore.
  const rim = a => 0.06 + 0.16 * Math.abs(pn(a, 2.3, 0, 4.1)) + 0.1 * Math.max(0, pn(a, 6.1, 0, 2.7));
  const height = (rho, a) => {
    let h = rim(a) * (0.5 + 0.5 * rho) + 0.05 * pn(a, 9, rho * 4);
    for (const q of spikes) h = Math.max(h, endLen * q.h * Math.exp(-Math.pow(angDist(a, q.a) / q.w, 2)) * Math.exp(-Math.pow((rho - q.rho) / 0.32, 2)));
    return h + 0.14 * Math.max(0, pn(a, 15, rho * 3, 11)) * (1 - 0.4 * rho);
  };
  let prev = base + (ts.length - 1) * ring;
  const endRings = [[1, 0.985], [0.93, 0.93], [0.8, 0.8], [0.62, 0.62], [0.42, 0.42], [0.22, 0.22], [0.07, 0.07]];
  for (const [rho, rf] of endRings) {
    const start = B.count;
    for (let k = 0; k < ring; k++) {
      const a = thetas[k];
      const t = Lb + (rho === 1 ? rim(a) : height(rho, a));
      const p = axis(t).addScaledVector(dirAt(a), radius(Lb, a) * rf * (1 + (rho < 1 ? 0.05 * pn(a, 5, rho * 7) : 0)));
      B.vert(p, a / (Math.PI * 2) * uWrap, t * vPerM, rho === 1 ? [bareAt(Lb, a), 0, 0, 0] : [0, 1, 0, 0], ground(p));
    }
    seams.push([start, start + ring - 1]);
    for (let k = 0; k < ring - 1; k++) B.quad(prev + k, prev + k + 1, start + k, start + k + 1);
    prev = start;
  }
  {
    const tip = axis(Lb + height(0, 0)), c = B.vert(tip, 0, (Lb + height(0, 0)) * vPerM, [0, 1, 0, 0], ground(tip));
    for (let k = 0; k < ring - 1; k++) B.tri(prev + k, prev + k + 1, c);
  }
  // The root plate, torn up when the tree went over: a broad, rough disc of
  // soil and roots standing across the trunk's foot.
  {
    const R0 = d.r0 * rng.range(2.0, 2.4);
    const plateR = a => R0 * (1 + 0.16 * pn(a, 1.6, 31) + 0.08 * pn(a, 4.5, 37));
    // The torn face: soil slumped into clods, bulging most toward the middle.
    const faceAt = (f, a) => {
      const x = Math.cos(a) * f * R0, y = Math.sin(a) * f * R0;
      const lump = 0.11 * noise.get(x * 1.2 + 60, y * 1.2 + 60) + 0.045 * noise.get(x * 3.1 + 70, y * 3.1 + 70);
      return -0.32 - 0.26 * smoothstep(1.02, 0.2, f) - lump * smoothstep(1.02, 0.75, f);
    };
    // [radius as a fraction of the plate (or of the trunk at the first ring), position along the axis, soil weight]
    const profile = [[0.92, 0.5, 0.2], [0.72, 0.18, 0.55], [1, -0.06, 0.85], [1.02, -0.32, 1]];
    for (const f of [0.88, 0.74, 0.6, 0.46, 0.32, 0.18, 0.07]) profile.push([f, null, 1]);
    let prevR = -1;
    profile.forEach(([f, back, soil], pi) => {
      const start = B.count;
      for (let k = 0; k < ring; k++) {
        const a = thetas[k];
        const r = pi === 0 ? radius(0.5, a) * f : plateR(a) * f * (1 + 0.05 * pn(a, 7, pi * 3));
        const p = axis(back === null ? faceAt(f, a) : back + 0.07 * pn(a, 5, pi * 5 + 50)).addScaledVector(dirAt(a), r);
        B.vert(p, a / (Math.PI * 2) * uWrap, f * 1.4 + pi, [0, 0.15 * (1 - soil), 0, soil], ground(p));
      }
      seams.push([start, start + ring - 1]);
      if (prevR >= 0) for (let k = 0; k < ring - 1; k++) B.quad(start + k, start + k + 1, prevR + k, prevR + k + 1);
      prevR = start;
    });
    const c = B.vert(axis(faceAt(0, 0)), 0, 0, [0, 0, 0, 1], ground(axis(faceAt(0, 0))));
    for (let k = 0; k < ring - 1; k++) B.tri(c, prevR + k + 1, prevR + k);
    // Snapped roots sticking out of the rim and the face of the plate, still caked in soil.
    for (let k = 0, n = rng.int(12, 18); k < n; k++) {
      const a = rng.range(0, Math.PI * 2), onRim = rng.chance(0.55);
      const f = onRim ? 0.98 : rng.range(0.25, 0.75), r = plateR(a) * f;
      const start = axis(onRim ? -0.2 : faceAt(f, a) + 0.08).addScaledVector(dirAt(a), r);
      const dir = dirAt(a).multiplyScalar(onRim ? 0.8 : 0.35).addScaledVector(A, onRim ? rng.range(-0.6, 0.2) : -0.9).add(new V3(rng.range(-0.2, 0.2), rng.range(-0.25, 0.1), rng.range(-0.2, 0.2))).normalize();
      const len = rng.range(0.25, 1.1), r0 = rng.range(0.025, 0.09);
      const pts = []; for (let i = 0; i <= 3; i++) pts.push(start.clone().addScaledVector(dir, len * i / 3).addScaledVector(UP, -0.08 * len * (i / 3) ** 2));
      tube(B, pts, 6, (i, kk, th) => r0 * (1 - 0.55 * i / 3), i => [0.25, 0.1, 0, 0.8 - 0.25 * i / 3], {seams, ground});
    }
    // Fine roots matted across the face, a few hanging over the rim.
    for (let k = 0, n = rng.int(26, 38); k < n; k++) {
      const a0 = rng.range(0, Math.PI * 2), bend = rng.range(-0.45, 0.45), f0 = rng.range(0.04, 0.45), f1 = rng.range(0.7, 1.0);
      const r0 = rng.range(0.01, 0.032), hang = rng.chance(0.3), pts = [];
      for (let i = 0; i <= 6; i++) {
        const s = i / 6, a = a0 + bend * s, f = f0 + (f1 - f0) * s;
        pts.push(axis(faceAt(f, a) - r0 * 0.4).addScaledVector(dirAt(a), plateR(a) * f));
      }
      if (hang) {
        const last = pts[pts.length - 1], len = rng.range(0.2, 0.6);
        for (let i = 1; i <= 2; i++) pts.push(last.clone().addScaledVector(A, -0.1 * i).addScaledVector(UP, -len * i / 2));
      }
      const m = pts.length - 1;
      tube(B, pts, 5, (i, kk, th) => r0 * (1 - 0.5 * i / m), i => [0.08, 0.12, 0, 0.8], {seams, ground});
    }
  }
  // Torn roots: tapering arms out from the flare, bending down into the soil.
  const nRoots = rng.int(6, 9);
  for (let k = 0; k < nRoots; k++) {
    const a = phase / lobes + k / nRoots * Math.PI * 2 + rng.range(-0.2, 0.2);
    const dir = dirAt(a);
    const start = axis(rng.range(0.05, 0.3)).addScaledVector(dir, radius(0.1, a) * 0.8);
    const len = rng.range(0.9, 2.1), r0 = rng.range(0.1, 0.22);
    const pts = [];
    for (let i = 0; i <= 6; i++) {
      const s = i / 6;
      const p = start.clone().addScaledVector(dir, len * s * 0.85).addScaledVector(A, -len * s * 0.45);
      p.y -= len * s * s * 0.5;
      // Roots that reach the ground follow it.
      const g = groundFrom(d.ground, p.x + origin.x, p.z + origin.z) - origin.y;
      if (p.y < g - 0.05) p.y = g - 0.05 + (p.y - g) * 0.15;
      pts.push(p);
    }
    tube(B, pts, 7, (i, kk, th) => r0 * (1 - 0.75 * i / 6) * (1 + 0.15 * Math.sin(th * 3 + k)), i => [0.3, 0, 0, 0.35 * (1 - i / 6)], {seams, ground});
  }
  // Snapped branch stubs along the upper trunk.
  const nStubs = rng.int(6, 10);
  for (let k = 0; k < nStubs; k++) {
    const t = L * rng.range(0.3, 0.9) * (Lb / L);
    const a = rng.range(-1.9, 1.9) + (rng.chance(0.3) ? Math.PI : 0) * 0;
    const dir = dirAt(a).addScaledVector(A, rng.range(0.4, 0.9)).normalize();
    const r0 = baseR(t) * rng.range(0.12, 0.26), len = rng.range(0.25, 1.1) * (r0 / 0.15);
    const start = axis(t).addScaledVector(dirAt(a), radius(t, a) * 0.7);
    const pts = [];
    for (let i = 0; i <= 4; i++) pts.push(start.clone().addScaledVector(dir, len * i / 4).addScaledVector(UP, -0.05 * len * (i / 4) * (i / 4)));
    tube(B, pts, 9, (i, kk, th) => r0 * (1 + 0.5 * Math.exp(-i * 1.6)) * (1 - 0.25 * i / 4) * (1 + 0.06 * Math.sin(th * 5 + k)), i => [i > 2 ? 0.5 : 0.1, 0, 0, 0], {seams, ground});
  }
  // Limbs on the underside, driven into the ground when the tree fell, prop
  // the crown end where it lies clear of the ground: a splayed pair nearest
  // the break, single limbs further back.
  let lastProp = -9;
  for (let t = Lb - 0.3; t > L * 0.5; t -= 0.5) {
    const p0 = axis(t).addScaledVector(dirAt(Math.PI), radius(t, Math.PI));
    const clear = ground(p0);
    if (clear < 0.18 || clear > 1.8 || Math.abs(t - lastProp) < 2.4 || (lastProp > 0 && !rng.chance(0.5))) continue;
    const legs = lastProp < 0 ? 2 : 1;
    lastProp = t;
    for (let j = 0; j < legs; j++) {
      const a = Math.PI + (legs === 2 ? (j ? 1 : -1) * rng.range(0.35, 0.65) : rng.range(-0.5, 0.5)), beta = rng.range(0.2, 0.5);
      const dir = UP.clone().multiplyScalar(-Math.cos(beta)).addScaledVector(A, Math.sin(beta)).addScaledVector(side, Math.sin(a) * 0.6).normalize();
      const start = axis(t).addScaledVector(dirAt(a), radius(t, a) * 0.7);
      // Long enough to bite well into the soil wherever its foot lands.
      let len = 0.2;
      while (len < 3.2 && ground(start.clone().addScaledVector(dir, len)) > -0.15) len += 0.08;
      const r0 = rng.range(0.09, 0.16);
      const pts = []; for (let i = 0; i <= 4; i++) pts.push(start.clone().addScaledVector(dir, len * i / 4));
      tube(B, pts, 8, (i, kk, th) => r0 * (1 + 0.5 * Math.exp(-i * 1.5)) * (1 - 0.15 * i / 4) * (1 + 0.06 * Math.sin(th * 4 + j)), i => [0.25 + 0.15 * i, 0, 0, i > 3 ? 0.3 : 0], {seams, ground, cap: false});
    }
  }
  // Bracket fungi on the damp lower flank.
  const nFungi = rng.int(4, 8), fungusSide = rng.chance(0.5) ? 1 : -1;
  for (let k = 0; k < nFungi; k++) {
    const t = L * rng.range(0.15, 0.7), a = fungusSide * rng.range(1.5, 2.3);
    const out = dirAt(a), R = rng.range(0.07, 0.17);
    const centre = axis(t).addScaledVector(out, radius(t, a) - 0.02);
    const tang = new V3().crossVectors(UP, out).normalize();
    const start = B.count;
    const PH = 9, RR = 4;
    for (const sideY of [1, -1]) for (let i = 0; i <= RR; i++) for (let j = 0; j <= PH; j++) {
      const rho = i / RR, ph = -Math.PI / 2 + j / PH * Math.PI;
      const p = centre.clone().addScaledVector(out, Math.cos(ph) * rho * R * 1.1).addScaledVector(tang, Math.sin(ph) * rho * R)
        .addScaledVector(UP, sideY > 0 ? R * 0.28 * (1 - rho * rho) : -R * 0.06);
      B.vert(p, rho, j / PH, [0, 0, 1, 0], ground(p));
    }
    const row = PH + 1, half = (RR + 1) * row;
    for (let i = 0; i < RR; i++) for (let j = 0; j < PH; j++) {
      const a0 = start + i * row + j;
      B.quad(a0 + row, a0 + row + 1, a0, a0 + 1);
      const b0 = start + half + i * row + j;
      B.quad(b0, b0 + 1, b0 + row, b0 + row + 1);
    }
  }
  return B.geometry(seams);
}

function logMaterial(t) {
  const m = new THREE.MeshStandardMaterial({map: t.bark, normalMap: t.barkN, roughness: 0.92, metalness: 0});
  return patch(m, {key: 'landmark-log', uniforms: {tBarkH: {value: t.barkHeight || t.bark}, tMoss: {value: t.moss}, uMoss: {value: 0.8}, uFade: {value: new THREE.Vector2(FADE[0], FADE[1])}},
    vertexHead: 'attribute vec4 aMat; attribute float aGround; varying vec4 vMat; varying float vGround; varying vec3 vWPos; varying vec3 vWNorm;',
    fragmentHead: `uniform sampler2D tBarkH; uniform sampler2D tMoss; uniform float uMoss; uniform vec2 uFade; varying vec4 vMat; varying float vGround; varying vec3 vWPos; varying vec3 vWNorm; float nwBarkW; float nwGrainH; vec2 nwBarkUV; vec2 nwBarkUV2; float nwBarkMix; vec2 nwBarkDx; vec2 nwBarkDy;
      ${GLSL_SURFACE_RELIEF}
      vec3 nwBump(vec3 p, vec3 n, float h) {
        vec3 sx = dFdx(p), sy = dFdy(p), r1 = cross(sy, n), r2 = cross(n, sx);
        float det = dot(sx, r1);
        vec3 g = sign(det) * (dFdx(h) * r1 + dFdy(h) * r2);
        return normalize(abs(det) * n - g);
      }`,
    vertex: [['#include <begin_vertex>', `#include <begin_vertex>
      vMat = aMat; vGround = aGround; vWPos = (modelMatrix * vec4(position, 1.0)).xyz; vWNorm = normalize(mat3(modelMatrix) * normal);`]],
    fragment: [
      ['#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
        if (nwBayer(gl_FragCoord.xy) >= 1.0 - smoothstep(uFade.x, uFade.y, length(vWPos - cameraPosition))) discard;`],
      ['#include <map_fragment>', `
        // Bark as on the trees: relief-mapped up close and blended between two
        // scales so the long trunk does not show the texture repeating.
        nwBarkDx = dFdx(vMapUv); nwBarkDy = dFdy(vMapUv);
        nwBarkUV = vMapUv;
        {
          float nearBark = (1.0 - smoothstep(5.5, 9.0, length(vViewPosition))) * (1.0 - uBake);
          mat3 frame = getTangentFrame(-vViewPosition, normalize(vNormal), vMapUv);
          vec3 eye = normalize(transpose(frame) * vViewPosition);
          nwBarkUV = nwReliefUv(tBarkH, vMapUv, nwBarkDx, nwBarkDy, eye, vec2(0.059, 0.036) * nearBark * max(0.0, 1.0 - vMat.x - vMat.y));
        }
        nwBarkUV2 = nwBarkUV * vec2(1.0, 0.84) + vec2(0.37, 0.53);
        nwBarkMix = smoothstep(0.26, 0.74, nwNoise(vWPos.xz * 0.9 + vWPos.y * 0.6));
        vec3 barkC = mix(textureGrad(map, nwBarkUV, nwBarkDx, nwBarkDy).rgb,
          textureGrad(map, nwBarkUV2, nwBarkDx * vec2(1.0, 0.84), nwBarkDy * vec2(1.0, 0.84)).rgb, nwBarkMix) * vec3(0.82, 0.77, 0.72);
        float bh = textureGrad(tBarkH, nwBarkUV, nwBarkDx, nwBarkDy).r;
        barkC *= 0.7 + 0.5 * bh;
        // The procedural wood was tuned for 0.6 m round and 1.1 m along per unit of uv.
        vec2 wuv = vMapUv * vec2(1.667, 0.909);
        // Weathered heartwood where the bark has gone: silver-grey, grained along the trunk.
        // uv.x wraps the trunk about every 0.6 m; uv.y runs along it in 1.1 m steps.
        float grain = nwNoise(vec2(wuv.x * 7.0, wuv.y * 0.45)) * 0.55 + nwNoise(vec2(wuv.x * 23.0, wuv.y * 1.3)) * 0.45;
        float checks = smoothstep(0.8, 0.9, nwNoise(vec2(wuv.x * 13.0, wuv.y * 0.35)));
        nwGrainH = vMat.x * (0.004 * grain - 0.012 * checks);
        vec3 bareC = mix(vec3(0.11, 0.1, 0.088), vec3(0.23, 0.21, 0.18), grain);
        bareC *= 1.0 - 0.6 * checks;
        // Torn wood: fibres along the trunk with dark splits between them.
        float fibre = nwNoise(vec2(wuv.x * 19.0, wuv.y * 0.9)) * 0.6 + nwNoise(vec2(wuv.x * 47.0, wuv.y * 2.3)) * 0.4;
        float split = smoothstep(0.72, 0.86, nwNoise(vec2(wuv.x * 31.0, wuv.y * 0.6)));
        vec3 woodC = mix(mix(vec3(0.075, 0.05, 0.03), vec3(0.19, 0.135, 0.08), fibre), bareC, 0.3) * (1.0 - 0.65 * split);
        nwGrainH += vMat.y * (0.003 * fibre - 0.008 * split);
        // Bracket fungus: brown growth zones darkening toward the log, pale at the growing rim.
        float fr = vMapUv.x;
        float zone = 0.5 + 0.5 * sin(fr * 20.0 + nwNoise(vWPos.xz * 8.0 + vWPos.y * 5.0) * 3.0);
        vec3 fungusC = mix(vec3(0.07, 0.045, 0.028), vec3(0.17, 0.12, 0.075), zone * 0.55 + 0.25 * fr);
        fungusC = mix(fungusC, vec3(0.3, 0.27, 0.22), smoothstep(0.82, 0.97, fr));
        // Torn soil: dark humus and paler subsoil in clods, laced with root hairs,
        // with a few small stones and damp hollows. Noise is triplanar so the
        // upright face of the root plate is not smeared, and only soil pays for it.
        vec3 soilC = vec3(0.0);
        if (vMat.w > 0.002) {
          vec3 tw = pow(abs(vWNorm), vec3(4.0)); tw /= tw.x + tw.y + tw.z;
          #define NW_TRI(f, o) (nwNoise(vWPos.zy * (f) + (o)) * tw.x + nwNoise(vWPos.xz * (f) + (o)) * tw.y + nwNoise(vWPos.xy * (f) + (o)) * tw.z)
          float clod = NW_TRI(4.0, 0.0) * 0.6 + NW_TRI(13.0, 5.0) * 0.4;
          float layer = NW_TRI(1.3, 9.0);
          soilC = mix(vec3(0.05, 0.032, 0.018), vec3(0.19, 0.125, 0.065), smoothstep(0.25, 0.85, clod * 0.6 + layer * 0.5));
          float hair = smoothstep(0.93, 0.98, 1.0 - abs(NW_TRI(9.0, 3.0) * 2.0 - 1.0)) * smoothstep(0.5, 0.75, NW_TRI(3.0, -7.0));
          soilC = mix(soilC, vec3(0.05, 0.034, 0.02), hair * 0.5);
          float stone = smoothstep(0.8, 0.9, NW_TRI(6.0, 11.0));
          soilC = mix(soilC, vec3(0.13, 0.115, 0.095), stone * 0.7);
          soilC *= 1.0 - 0.3 * smoothstep(0.5, 0.85, NW_TRI(2.2, 17.0));
          nwGrainH += vMat.w * (0.012 * clod + 0.004 * stone);
          #undef NW_TRI
        }
        float wSum = vMat.x + vMat.y + vMat.z + vMat.w;
        nwBarkW = clamp(1.0 - wSum, 0.0, 1.0);
        vec3 c = barkC * nwBarkW + bareC * vMat.x + woodC * vMat.y + fungusC * vMat.z + soilC * vMat.w;
        c /= max(1.0, wSum + nwBarkW);
        // Moss on the upper side and where the trunk meets damp ground.
        float top = smoothstep(0.15, 0.85, vWNorm.y);
        float patchN = nwNoise(vWPos.xz * 1.1 + vWPos.y * 0.7) * 0.65 + nwNoise(vWPos.xz * 5.0 + vWPos.y * 3.0) * 0.35;
        float damp = smoothstep(0.45, 0.0, vGround);
        float moss = uMoss * (top * smoothstep(0.3, 0.62, patchN + 0.1) + damp * 0.7 * smoothstep(0.25, 0.6, patchN)) * (1.0 - vMat.z) * (1.0 - vMat.w * 0.85);
        moss = clamp(moss, 0.0, 1.0);
        vec3 mossC = mix(vec3(0.07, 0.12, 0.035), vec3(0.19, 0.26, 0.07), nwNoise(vWPos.xz * 7.0)) * (0.6 + 1.0 * texture2D(tMoss, vWPos.xz * 0.8 + vWPos.y * 0.3).g);
        c = mix(c, mossC, moss);
        c *= 1.0 - 0.3 * damp * (1.0 - moss);
        c = mix(c, vec3(0.92, 0.94, 1.0), uSnow * smoothstep(0.5, 0.85, vWNorm.y));
        c *= 1.0 - 0.3 * uWet;
        diffuseColor.rgb = c;
        nwBarkW *= 1.0 - moss;`],
      ['#include <roughnessmap_fragment>', 'float roughnessFactor = mix(0.92, 0.55, uWet);'],
      ['#include <normal_fragment_maps>', `
        vec3 mapN = mix(textureGrad(normalMap, nwBarkUV, nwBarkDx, nwBarkDy).xyz,
          textureGrad(normalMap, nwBarkUV2, nwBarkDx * vec2(1.0, 0.84), nwBarkDy * vec2(1.0, 0.84)).xyz, nwBarkMix) * 2.0 - 1.0;
        mapN.xy *= normalScale * nwBarkW;
        normal = normalize(tbn * mapN);
        // Checks and grain in the weathered wood, as a derivative bump.
        normal = nwBump(-vViewPosition, normal, nwGrainH * (1.0 - smoothstep(4.0, 10.0, length(vViewPosition))));`],
    ]});
}

// ------------------------------------------------------------------ stone
// Stone landmarks are drawn with the prop system's scanned rock material.
// Each vertex carries aProp: moss, tint, texture seed, and moss that grows
// regardless of facing (at the soil line and on the shaded north side).
class StoneBuilder {
  constructor() { this.pos = []; this.prop = []; this.idx = []; }
  get count() { return this.pos.length / 3; }
  vert(x, y, z, a, b, c, d) { this.pos.push(x, y, z); this.prop.push(a, b, c, d); return this.count - 1; }
  geometry() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    g.setAttribute('aProp', new THREE.Float32BufferAttribute(this.prop, 4));
    g.setIndex(this.count > 65535 ? new THREE.Uint32BufferAttribute(this.idx, 1) : new THREE.Uint16BufferAttribute(this.idx, 1));
    g.computeVertexNormals();
    g.computeBoundingSphere();
    return g;
  }
}

const stoneNoise = new Noise2D(7717);
const _euler = new THREE.Euler(), _mat = new THREE.Matrix4(), _p = new V3(), _n = new V3();
const latticeCoords = (h, r, step) => {
  if (!step) return [-h, -h + r, h - r, h];
  const out = [-h, -h + r * 0.3, -h + r], inner = 2 * (h - r), n = Math.max(0, Math.round(inner / step) - 1);
  for (let i = 1; i <= n; i++) out.push(-h + r + inner * i / (n + 1));
  out.push(h - r, h - r * 0.3, h);
  return out;
};

// A rounded, irregular block: a box lattice pushed out to rounded edges, its
// faces tilted and bulged as split and weathered stone is, then roughened.
// st: centre (world), yaw/pitch/roll, half extents hx/hy/hz, seed, tint.
// o: origin, round (fraction of the smallest half extent; roundTop for the
// top edges), step (lattice spacing; 0 for a small low-poly stone), tilt,
// bulge, rough, moss, wet(x, y, z, nx, ny, nz) for the facing-free moss, and
// shape(P, H, n, rng) for extra sculpting in local space.
function stoneBlock(SB, st, o) {
  const rng = new Rng(st.seed);
  const H = [st.hx, st.hy, st.hz], m = Math.min(st.hx, st.hy, st.hz);
  const rB = clamp((o.round ?? 0.45) * m, 0.004, m * 0.96), rT = clamp((o.roundTop ?? o.round ?? 0.45) * m, 0.004, m * 0.96);
  const rMax = Math.max(rB, rT);
  const C = H.map(h => latticeCoords(h, rMax, o.step || 0));
  const N = C.map(c => c.length);
  const tilt = o.tilt ?? 0.1, faces = [];
  for (let f = 0; f < 6; f++) faces.push([rng.range(-tilt, tilt), rng.range(-tilt, tilt), rng.range(0, o.bulge ?? 0.05)]);
  const ox = rng.range(0, 200), oz = rng.range(0, 200), rough = (o.rough ?? 0.06) * m, freq = 1.6 / Math.max(0.15, m);
  const tint = st.tint ?? rng.range(0.25, 0.8), uvSeed = rng.next(), moss = (o.moss ?? 0.6) * rng.range(0.75, 1.05);
  // Out of square: skewed and tapered in plan, wedged and bowed in height.
  const wp = o.warp ?? 0, skew = rng.range(-0.25, 0.25) * wp, taper = rng.range(-0.3, 0.3) * wp, wedge = rng.range(-0.3, 0.3) * wp, bow = rng.range(-0.15, 0.15) * wp;
  // Chipped corners: planes that cut a corner back.
  const chips = [];
  for (let k = 0, n = o.chips ?? 0; k < n; k++) {
    const c = [rng.sign() * H[0], rng.sign() * H[1], rng.sign() * H[2]];
    const nn = new V3(c[0] / H[0] + rng.range(-0.4, 0.4), c[1] / H[1] + rng.range(-0.4, 0.4), c[2] / H[2] + rng.range(-0.4, 0.4)).normalize();
    chips.push([nn, (nn.x * c[0] + nn.y * c[1] + nn.z * c[2]) * (1 - rng.range(0.1, 0.28))]);
  }
  _euler.set(st.roll || 0, st.yaw || 0, st.pitch || 0, 'YZX'); _mat.makeRotationFromEuler(_euler);
  const tx = st.x - o.origin.x, ty = st.y - o.origin.y, tz = st.z - o.origin.z;
  const map = new Map();
  const vid = (i, j, k) => {
    const key = i + N[0] * (j + N[1] * k);
    let v = map.get(key);
    if (v !== undefined) return v;
    const P = [C[0][i], C[1][j], C[2][k]];
    const r = rB + (rT - rB) * clamp(P[1] / H[1] * 0.5 + 0.5, 0, 1);
    const I = P.map((q, a) => clamp(q, -(H[a] - r), H[a] - r));
    const D = [P[0] - I[0], P[1] - I[1], P[2] - I[2]], dl = Math.hypot(D[0], D[1], D[2]) || 1;
    const n = [D[0] / dl, D[1] / dl, D[2] / dl];
    for (let a = 0; a < 3; a++) P[a] = I[a] + n[a] * r;
    const Q = P.slice();
    for (let a = 0; a < 3; a++) {
      const sg = n[a] >= 0 ? 1 : -1, wgt = n[a] * n[a], b = (a + 1) % 3, c = (a + 2) % 3, F = faces[a * 2 + (sg > 0 ? 0 : 1)];
      const u = Q[b] / H[b], v2 = Q[c] / H[c];
      P[a] += sg * wgt * (F[0] * Q[b] + F[1] * Q[c] + F[2] * H[a] * Math.max(0, 1 - u * u) * Math.max(0, 1 - v2 * v2));
    }
    const e = stoneNoise.get(Q[0] * freq + ox + Q[1] * 0.71 * freq, Q[2] * freq + oz - Q[1] * 0.53 * freq) * 0.7
      + stoneNoise.get(Q[0] * freq * 2.7 - ox, Q[2] * freq * 2.7 + Q[1] * freq * 1.9 + oz) * 0.3;
    for (let a = 0; a < 3; a++) P[a] += n[a] * rough * e;
    if (wp) {
      const ux = Q[0] / H[0];
      P[0] += skew * Q[2];
      P[2] *= 1 + taper * ux;
      P[1] = P[1] * (1 + wedge * ux) + bow * H[1] * (ux * ux - 0.33);
    }
    for (const [cn, cd] of chips) { const dd = P[0] * cn.x + P[1] * cn.y + P[2] * cn.z; if (dd > cd) { P[0] -= cn.x * (dd - cd); P[1] -= cn.y * (dd - cd); P[2] -= cn.z * (dd - cd); } }
    if (o.shape) o.shape(P, H, n, Q, st);
    _p.set(P[0], P[1], P[2]).applyMatrix4(_mat); _n.set(n[0], n[1], n[2]).applyMatrix4(_mat);
    const wx = _p.x + st.x, wy = _p.y + st.y, wz = _p.z + st.z;
    v = SB.vert(_p.x + tx, _p.y + ty, _p.z + tz, moss, tint, uvSeed, o.wet ? o.wet(wx, wy, wz, _n.x, _n.y, _n.z, st) : 0);
    map.set(key, v);
    return v;
  };
  // Faces: for each axis, the two cyclic axes (a, b) with a x b = axis.
  for (let ax = 0; ax < 3; ax++) {
    const a = (ax + 1) % 3, b = (ax + 2) % 3;
    for (const end of [0, 1]) {
      if (o.skip && o.skip.includes(ax * 2 + end)) continue;
      const fix = end ? N[ax] - 1 : 0;
      for (let ia = 0; ia < N[a] - 1; ia++) for (let ib = 0; ib < N[b] - 1; ib++) {
        const at = (da, db) => { const L = [0, 0, 0]; L[ax] = fix; L[a] = ia + da; L[b] = ib + db; return vid(L[0], L[1], L[2]); };
        const p00 = at(0, 0), p10 = at(1, 0), p11 = at(1, 1), p01 = at(0, 1);
        if (end) SB.idx.push(p00, p10, p11, p00, p11, p01);
        else SB.idx.push(p00, p11, p10, p00, p01, p11);
      }
    }
  }
}

// Moss that ignores facing: at the soil line, and on the shaded north side
// (north is -z in this world).
function wetMoss(groundAt, contact = 0.32, north = 0.45) {
  return (x, y, z, nx, ny, nz, st) => {
    const g = groundAt(x, z, st);
    const soil = g === null ? 0 : smoothstep(contact, 0, y - g);
    return clamp(Math.max(soil, north * smoothstep(0.15, 0.8, -nz) * smoothstep(-0.4, 0.3, ny)), 0, 1);
  };
}

function stoneMesh(SB, material, origin) {
  const mesh = new THREE.InstancedMesh(SB.geometry(), material, 1);
  mesh.setMatrixAt(0, new THREE.Matrix4().makeTranslation(origin.x, origin.y, origin.z));
  mesh.computeBoundingSphere();
  return mesh;
}

// ------------------------------------------------------------------ the wall
function wallMesh(d, material) {
  const SB = new StoneBuilder(), origin = new V3(d.x, d.y, d.z);
  const ground = (x, z, st) => st.gy === undefined ? null : st.gy + st.gx * (x - st.x) + st.gz * (z - st.z);
  const wet = wetMoss(ground);
  for (const st of d.stones) {
    const big = st.kind === 0 || st.kind === 2;
    // Faces nobody can see: bottoms bedded on the course below, and the
    // backs of face stones buried in the hearting (local +z faces north).
    const skip = st.kind === 0 ? [2, st.side > 0 ? 4 : 5] : st.kind === 1 ? [2, st.side > 0 ? 4 : 5] : st.kind === 2 || st.kind === 3 ? [2] : null;
    stoneBlock(SB, st, {origin, skip, round: st.kind === 3 ? 0.35 : 0.24, step: big ? 0.3 : 0, tilt: st.kind === 4 ? 0.2 : 0.15,
      bulge: 0.1, rough: 0.12, warp: st.kind === 5 ? 0.5 : 1, chips: st.kind === 5 ? 1 : 3, moss: d.moss, wet});
  }
  // The hidden core: rubble behind the faces, seen only through gaps and
  // where the wall has come down.
  const hw = y => 0.44 - 0.2 * y;
  let prev = null;
  for (const c of d.core) {
    const h = c.top - (c.base + 0.02), nx = -c.tz, nz = c.tx;
    const section = [[-hw(0) + 0.1, 0], [-hw(h * 0.5) + 0.12, h * 0.5], [-hw(h) + 0.13, h], [0, h + 0.03], [hw(h) - 0.13, h], [hw(h * 0.5) - 0.12, h * 0.5], [hw(0) - 0.1, 0]];
    const ids = section.map(([l, y]) => SB.vert(c.x + nx * l - origin.x, c.base + y - origin.y, c.z + nz * l - origin.z, d.moss * 0.5, 0.1, 0.37, 0));
    if (prev && !c.wet && !prev.c.wet && (h > 0.1 || prev.h > 0.1)) for (let k = 0; k < section.length - 1; k++) {
      const a = prev.ids[k], b = prev.ids[k + 1], e = ids[k], f = ids[k + 1];
      SB.idx.push(a, e, b, b, e, f);
    }
    prev = {ids, c, h};
  }
  return stoneMesh(SB, material, origin);
}

// ------------------------------------------------------------------ tor, boulders, stone ring
const DEFAULT_LOOK = {
  bed: {warp: 0.2, chips: 0}, block: {warp: 0.15, chips: 0}, clitter: {warp: 0.5, chips: 2}, rubble: {warp: 0.5, chips: 2},
  boulder: {warp: 0.45, chips: 2}, pebble: {warp: 0.5, chips: 1}, standing: {warp: 0.3, chips: 1},
};

// Shaping for standing stones (tapers and tops) and for rock basins.
function siteShape(P, H, n, Q, st) {
  if (st.profile && !st.fallen) {
    const fy = clamp(Q[1] / H[1] * 0.5 + 0.5, 0, 1), u = clamp(Q[0] / H[0], -1, 1) * (st.mirror || 1);
    P[0] *= 1 - st.taper * fy; P[2] *= 1 - st.taper * 0.45 * fy;
    const drop = st.topAmt * 2 * H[0];
    const f = {flat: 0, slope: (1 - u) * 0.5, point: Math.abs(u), round: u * u, shoulder: 1.5 * Math.max(0, u) ** 2}[st.profile] || 0;
    P[1] -= drop * f * smoothstep(0.55, 1, fy);
  } else if (st.profile) {
    P[2] *= 1 - st.taper * (Q[0] / H[0] * 0.5 + 0.5);
  }
  if (st.basin && n[1] > 0.4) {
    const b = st.basin, d2 = ((Q[0] - b.x) ** 2 + (Q[2] - b.z) ** 2) / (b.r * b.r);
    P[1] -= b.d * Math.exp(-d2 * 1.6) * smoothstep(0.4, 0.9, n[1]);
  }
}

function siteMesh(d, material) {
  const SB = new StoneBuilder(), origin = new V3(d.x, d.y, d.z);
  const wet = wetMoss((x, z, st) => st.gy + st.gx * (x - st.x) + st.gz * (z - st.z), 0.34, d.id === 'tor' ? 0.3 : 0.5);
  for (const st of d.stones) {
    const look = DEFAULT_LOOK[st.kind] || {};
    stoneBlock(SB, st, {origin, round: st.round, roundTop: st.roundTop, step: st.step, tilt: st.tilt, bulge: st.bulge, rough: st.rough,
      warp: st.warp ?? look.warp, chips: st.chips ?? look.chips, moss: d.moss, wet, shape: siteShape});
  }
  return stoneMesh(SB, material, origin);
}

// ------------------------------------------------------------------ system
export class Landmarks {
  constructor(scene, textures, props) {
    this.scene = scene; this.textures = textures; this.props = props;
    this.group = new THREE.Group(); this.group.name = 'landmarks'; scene.add(this.group);
    this.items = new Map();
    this.pending = new Map();
    this.materials = {};
  }

  material(kind) {
    if (!this.materials[kind]) {
      if (kind === 'log') this.materials.log = logMaterial(this.textures);
    }
    return this.materials[kind];
  }

  // Landmarks enter range well before they can be seen, so new ones are
  // built a few per frame (tick) rather than all at once; force builds now.
  update(cells, force = false) {
    const seen = new Set();
    for (const c of cells) for (const d of c.landmarks || []) {
      const k = d.key + '|' + d.seed;
      seen.add(k);
      if (!this.items.has(k)) { this.items.set(k, null); this.pending.set(k, d); }
    }
    for (const [k, item] of this.items) if (!seen.has(k)) {
      if (item) { this.group.remove(item); item.geometry.dispose(); if (item.isInstancedMesh) item.dispose(); }
      this.items.delete(k); this.pending.delete(k);
    }
    if (force) this.tick(Infinity);
  }

  tick(budgetMs = 6) {
    if (!this.pending.size) return;
    const t0 = performance.now();
    for (const [k, d] of this.pending) {
      this.pending.delete(k);
      this.items.set(k, this.build(d));
      if (performance.now() - t0 > budgetMs) break;
    }
  }

  build(d) {
    let mesh = null;
    if (d.id === 'giant-log') {
      mesh = new THREE.Mesh(giantLogGeometry(d), this.material('log'));
      mesh.position.set(d.x, d.y, d.z);
    } else if (d.id === 'stone-wall') mesh = wallMesh(d, this.props.rockMat);
    else if (d.id === 'tor' || d.id === 'boulder-field' || d.id === 'standing-stones') mesh = siteMesh(d, this.props.rockMat);
    if (!mesh) return null;
    mesh.castShadow = true; mesh.receiveShadow = true; mesh.name = d.key;
    mesh.updateMatrixWorld();
    this.group.add(mesh);
    return mesh;
  }

  dispose() {
    for (const item of this.items.values()) if (item) item.geometry.dispose();
    this.items.clear(); this.pending.clear();
    this.scene.remove(this.group);
  }
}
