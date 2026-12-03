// Procedural trees with one branching skeleton per variant. Nearby trees
// use folded leaves and curved sprays, with simplified crowns farther away.
import * as THREE from 'three';
import {Rng} from '../core/random.js';
import {GLSL_SURFACE_RELIEF, patch, U} from './shared.js';
import {ATLAS_COLS, ATLAS_ROWS, CELL} from './foliage-atlas.js';

const V3 = THREE.Vector3;
const LOD = {near: [22, 30], far: [112, 130], shrub: [62, 74]};

// ------------------------------------------------------------------ species
export const SPECIES = {
  oak: {cell: CELL.oak, bark: 'rough', height: [15, 22], trunkR: [0.38, 0.62], bole: 0.28, trunkTop: 0.72, crown: 'spread',
    levels: 3, children: [7, 5, 4], angle: [62, 48, 42], len: [0.62, 0.55, 0.5], rad: [0.62, 0.55, 0.6], up: [0.02, 0.05, 0.08],
    droop: [0.04, 0.12, 0.12], wiggle: [0.06, 0.2, 0.25], leafSize: [1.05, 1.5], leafDensity: 3.4, leafLevel: 2, variants: 4,
    summer: [[0.16, 0.27, 0.07], [0.27, 0.36, 0.1]], autumn: [[0.55, 0.32, 0.08], [0.42, 0.24, 0.07]], marcescent: 0.35, impostor: true},
  beech: {cell: CELL.beech, bark: 'smooth', height: [19, 27], trunkR: [0.3, 0.48], bole: 0.32, trunkTop: 0.85, crown: 'ellipse',
    levels: 3, children: [9, 5, 4], angle: [48, 45, 40], len: [0.5, 0.55, 0.5], rad: [0.55, 0.55, 0.6], up: [0.06, 0.05, 0.05],
    droop: [0.02, 0.1, 0.12], wiggle: [0.04, 0.15, 0.2], leafSize: [0.95, 1.35], leafDensity: 4.2, leafLevel: 2, variants: 3,
    summer: [[0.17, 0.3, 0.06], [0.3, 0.42, 0.1]], autumn: [[0.72, 0.36, 0.08], [0.58, 0.28, 0.06]], marcescent: 0.5, impostor: true},
  birch: {cell: CELL.birch, bark: 'birch', height: [13, 19], trunkR: [0.13, 0.22], bole: 0.3, trunkTop: 0.92, crown: 'narrow',
    levels: 3, children: [10, 4, 3], angle: [38, 40, 30], len: [0.36, 0.6, 0.55], rad: [0.45, 0.5, 0.6], up: [0.07, 0.02, -0.04],
    droop: [0.08, 0.3, 0.45], wiggle: [0.05, 0.15, 0.2], leafSize: [0.7, 1.0], leafDensity: 4.4, leafLevel: 2, variants: 4,
    summer: [[0.24, 0.36, 0.08], [0.38, 0.46, 0.12]], autumn: [[0.86, 0.68, 0.12], [0.75, 0.55, 0.1]], marcescent: 0, impostor: true},
  maple: {cell: CELL.maple, bark: 'rough', height: [13, 19], trunkR: [0.26, 0.4], bole: 0.26, trunkTop: 0.75, crown: 'ellipse',
    levels: 3, children: [8, 5, 4], angle: [50, 45, 40], len: [0.56, 0.55, 0.5], rad: [0.55, 0.55, 0.6], up: [0.07, 0.06, 0.06],
    droop: [0.02, 0.08, 0.1], wiggle: [0.06, 0.18, 0.22], leafSize: [1.0, 1.4], leafDensity: 3.8, leafLevel: 2, variants: 3,
    summer: [[0.15, 0.28, 0.06], [0.26, 0.38, 0.08]], autumn: [[0.75, 0.13, 0.04], [0.92, 0.42, 0.05]], marcescent: 0, impostor: true},
  spruce: {cell: CELL.spruce, bark: 'conifer', height: [18, 29], trunkR: [0.26, 0.45], bole: 0.08, crown: 'cone', conifer: true, evergreen: true,
    levels: 2, children: [0, 4], angle: [92, 50], len: [0.38, 0.45], rad: [0.35, 0.5], up: [0, 0.0], droop: [0.18, 0.25], wiggle: [0.02, 0.1],
    leafSize: [0.9, 1.25], leafDensity: 3.4, leafLevel: 1, variants: 4, whorl: 0.5,
    summer: [[0.05, 0.12, 0.05], [0.1, 0.18, 0.07]], autumn: [[0.05, 0.12, 0.05], [0.1, 0.18, 0.07]], impostor: true},
  pine: {cell: CELL.pine, bark: 'pine', height: [17, 25], trunkR: [0.26, 0.42], bole: 0.58, crown: 'umbrella', conifer: true, evergreen: true,
    levels: 2, children: [0, 5], angle: [62, 45], len: [0.3, 0.5], rad: [0.38, 0.5], up: [0.12, 0.1], droop: [0.02, 0.05], wiggle: [0.1, 0.2],
    leafSize: [1.1, 1.5], leafDensity: 2.4, leafLevel: 1, variants: 3, whorl: 0.85,
    summer: [[0.1, 0.17, 0.06], [0.17, 0.24, 0.08]], autumn: [[0.1, 0.17, 0.06], [0.17, 0.24, 0.08]], impostor: true},
  snag: {cell: CELL.oak, bark: 'dead', height: [9, 16], trunkR: [0.26, 0.44], bole: 0.35, trunkTop: 0.9, crown: 'spread',
    levels: 2, children: [5, 3], angle: [55, 45], len: [0.4, 0.45], rad: [0.5, 0.5], up: [0.03, 0.05], droop: [0.05, 0.1],
    wiggle: [0.12, 0.3], leafSize: [0, 0], leafDensity: 0, leafLevel: 9, variants: 2, dead: true,
    summer: [[0.2, 0.2, 0.2], [0.2, 0.2, 0.2]], autumn: [[0.2, 0.2, 0.2], [0.2, 0.2, 0.2]], impostor: true},
  ancient: {cell: CELL.oak, bark: 'rough', height: [20, 23], trunkR: [1.25, 1.45], bole: 0.16, trunkTop: 0.55, crown: 'spread',
    levels: 3, children: [9, 6, 5], angle: [70, 50, 42], len: [0.95, 0.5, 0.5], rad: [0.55, 0.55, 0.6], up: [0.03, 0.06, 0.08],
    droop: [0.05, 0.12, 0.12], wiggle: [0.12, 0.25, 0.3], leafSize: [1.2, 1.7], leafDensity: 3.2, leafLevel: 2, variants: 1,
    summer: [[0.15, 0.26, 0.07], [0.26, 0.35, 0.1]], autumn: [[0.58, 0.34, 0.08], [0.45, 0.26, 0.07]], marcescent: 0.3, impostor: true},
  hazel: {cell: CELL.hazel, bark: 'smooth', height: [3, 5.5], trunkR: [0.04, 0.07], bole: 0.15, trunkTop: 0.95, crown: 'shrub', shrub: true,
    levels: 2, children: [5, 4], angle: [40, 45], len: [0.55, 0.5], rad: [0.6, 0.6], up: [0.05, 0.03], droop: [0.15, 0.2],
    wiggle: [0.15, 0.25], leafSize: [0.55, 0.8], leafDensity: 5, leafLevel: 1, variants: 3, stems: [3, 6],
    summer: [[0.2, 0.33, 0.08], [0.32, 0.43, 0.12]], autumn: [[0.75, 0.62, 0.15], [0.6, 0.5, 0.12]], impostor: false},
  sapling: {cell: CELL.beech, bark: 'smooth', height: [2.5, 5], trunkR: [0.04, 0.07], bole: 0.3, trunkTop: 0.9, crown: 'ellipse', shrub: true,
    levels: 2, children: [6, 3], angle: [45, 40], len: [0.5, 0.5], rad: [0.55, 0.6], up: [0.06, 0.05], droop: [0.05, 0.1],
    wiggle: [0.08, 0.2], leafSize: [0.5, 0.7], leafDensity: 5.5, leafLevel: 1, variants: 3,
    summer: [[0.22, 0.36, 0.08], [0.34, 0.46, 0.12]], autumn: [[0.7, 0.4, 0.1], [0.6, 0.3, 0.08]], marcescent: 0.6, impostor: false},
  fir: {cell: CELL.fir, bark: 'conifer', height: [2.2, 4.5], trunkR: [0.05, 0.08], bole: 0.05, crown: 'cone', conifer: true, evergreen: true, shrub: true,
    levels: 2, children: [0, 3], angle: [85, 50], len: [0.45, 0.45], rad: [0.4, 0.5], up: [0.02, 0], droop: [0.08, 0.1], wiggle: [0.03, 0.1],
    leafSize: [0.45, 0.62], leafDensity: 6, leafLevel: 1, variants: 2, whorl: 0.3,
    summer: [[0.06, 0.15, 0.06], [0.12, 0.22, 0.08]], autumn: [[0.06, 0.15, 0.06], [0.12, 0.22, 0.08]], impostor: false},
};
export const SPECIES_NAMES = Object.keys(SPECIES);

// ------------------------------------------------------------------ skeleton
function crownEnvelope(kind, t) {
  switch (kind) {
    case 'cone': return 0.08 + 0.92 * Math.pow(1 - t, 0.95);
    case 'umbrella': return t < 0.55 ? 0.55 + t * 0.6 : 0.9 - (t - 0.55) * 1.4;
    case 'spread': return 0.75 + 0.3 * Math.sin(Math.PI * Math.min(1, t * 1.1));
    case 'narrow': return 0.5 + 0.5 * Math.sin(Math.PI * (0.15 + 0.85 * t));
    case 'shrub': return 0.8 + 0.2 * Math.sin(Math.PI * t);
    default: return 0.35 + 0.65 * Math.sin(Math.PI * (0.12 + 0.88 * t));
  }
}

function perpendicular(d, out) {
  const a = Math.abs(d.y) < 0.9 ? new V3(0, 1, 0) : new V3(1, 0, 0);
  return out.crossVectors(d, a).normalize();
}

function rotateAround(v, axis, ang) { return v.applyAxisAngle(axis, ang); }

export function growTree(spec, seed) {
  const rng = new Rng(seed);
  const H = rng.range(spec.height[0], spec.height[1]);
  const R0 = rng.range(spec.trunkR[0], spec.trunkR[1]);
  const branches = [], leaves = [];
  const segLen = 0.55;
  const crownCenter = new V3(0, H * (spec.conifer ? 0.5 : 0.68), 0);
  let crownRadius = H * 0.32;

  const grow = (start, dir, length, radius, level, phase, parentIdx) => {
    const segs = Math.max(2, Math.ceil(length / (segLen * (level === 0 ? 1.4 : 1))));
    const pts = [], radii = [];
    const p = start.clone(), d = dir.clone().normalize();
    const wig = spec.wiggle[Math.min(level, spec.wiggle.length - 1)];
    const up = spec.up[Math.min(level, spec.up.length - 1)], droop = spec.droop[Math.min(level, spec.droop.length - 1)];
    const step = length / segs;
    for (let i = 0; i <= segs; i++) {
      const t = i / segs;
      let r = radius * (1 - t * (level === 0 ? (spec.conifer ? 0.92 : 0.7) : 0.8));
      if (level === 0) r *= 1 + 0.55 * Math.exp(-((p.y + 0.3) / (R0 * 1.4)) * 2.2);
      pts.push(p.clone()); radii.push(Math.max(r, 0.008));
      if (i === segs) break;
      d.x += rng.range(-wig, wig) * 0.6; d.z += rng.range(-wig, wig) * 0.6; d.y += rng.range(-wig, wig) * 0.3;
      d.y += up - droop * t * (level ? 1 : 0);
      d.normalize();
      p.addScaledVector(d, step);
    }
    const index = branches.length;
    branches.push({pts, radii, level, phase, length, parent: parentIdx});
    // Children.
    if (level < spec.levels) {
      const at = (t) => {
        const f = t * (pts.length - 1), k = Math.min(pts.length - 2, Math.floor(f)), u = f - k;
        return {p: pts[k].clone().lerp(pts[k + 1], u), r: radii[k] + (radii[k + 1] - radii[k]) * u,
          d: pts[Math.min(pts.length - 1, k + 1)].clone().sub(pts[k]).normalize()};
      };
      if (level === 0 && spec.conifer) {
        // Branch tiers are irregular, with gaps and unequal limbs within
        // each tier. Spruce retains a skirt and pine a raised umbrella.
        const spacing = spec.whorl * (spec.shrub || spec.crown === 'umbrella' ? 1 : 1.42);
        const startY = Math.max(spec.bole * H, 0.6);
        let whorlAngle = rng.range(0, Math.PI * 2);
        for (let y = startY; y < length * 0.97; y += spacing * rng.range(0.72, 1.58)) {
          const count = rng.int(spec.shrub ? 2 : 3, 5);
          whorlAngle += rng.range(0.55, 1.9);
          for (let k = 0; k < count; k++) {
            const t = THREE.MathUtils.clamp((y + spacing * rng.range(-0.42, 0.42)) / length, 0.02, 0.99);
            const base = at(t);
            const env = crownEnvelope(spec.crown, Math.max(0, (t - spec.bole) / (1 - spec.bole)));
            const az = (k / count) * Math.PI * 2 + rng.range(-0.46, 0.46) + whorlAngle;
            const incl = (spec.angle[0] + rng.range(-14, 13) - t * 12) * Math.PI / 180;
            const cd = new V3(Math.cos(az) * Math.sin(incl), Math.cos(incl), Math.sin(az) * Math.sin(incl));
            const L = H * spec.len[0] * env * rng.range(0.63, 1.16);
            if (L < 0.25) continue;
            grow(base.p, cd, L, Math.max(base.r * spec.rad[0], 0.02), 1, rng.next() * 6.28, index);
          }
        }
      } else {
        const count = Math.max(1, spec.children[level] + rng.int(-1, 1));
        const startT = level === 0 ? spec.bole / (spec.trunkTop || 1) : 0.2;
        const perp = new V3();
        let az = rng.range(0, Math.PI * 2);
        for (let k = 0; k < count; k++) {
          const t = Math.min(0.985, startT + (1 - startT) * ((k + rng.range(0.0, 1.35)) / count) * 0.96);
          const base = at(t);
          az += 2.4 + rng.range(-0.3, 0.3);
          const incl = (spec.angle[level] + rng.range(-17, 16) - (level === 0 ? t * 11 : 0)) * Math.PI / 180;
          perpendicular(base.d, perp);
          const cd = base.d.clone();
          rotateAround(perp, base.d, az);
          rotateAround(cd, perp, incl);
          let L;
          if (level === 0) {
            const tc = (t * length / H - spec.bole) / Math.max(0.1, 1 - spec.bole);
            L = H * spec.len[0] * crownEnvelope(spec.crown, Math.min(1, Math.max(0, tc))) * rng.range(0.82, 1.12);
          } else L = length * spec.len[level] * (1 - 0.45 * t) * rng.range(0.8, 1.15);
          if (L < 0.2) continue;
          grow(base.p, cd, L, Math.max(base.r * spec.rad[level], 0.01), level + 1, level === 0 ? rng.next() * 6.28 : phase + rng.range(-0.5, 0.5), index);
        }
      }
    }
    // Foliage on outer branches.
    if (spec.leafDensity > 0 && level >= spec.leafLevel) {
      const density = spec.leafDensity * (spec.conifer && level === 1 ? 0.76 : 1);
      const count = Math.max(1, Math.round(length * density));
      const from = spec.conifer ? 0.14 : 0.22;
      for (let k = 0; k < count; k++) {
        const t = from + (1 - from) * (k + rng.next()) / count;
        const f = t * (pts.length - 1), i0 = Math.min(pts.length - 2, Math.floor(f)), u = f - i0;
        const pos = pts[i0].clone().lerp(pts[i0 + 1], u);
        const bd = pts[i0 + 1].clone().sub(pts[i0]).normalize();
        leaves.push({pos, dir: bd, size: rng.range(spec.leafSize[0], spec.leafSize[1]),
          spin: rng.range(0, Math.PI * 2), rnd: rng.next(), phase: phase + rng.range(-0.3, 0.3)});
      }
    }
  };

  const stems = spec.stems ? rng.int(spec.stems[0], spec.stems[1]) : 1;
  for (let s = 0; s < stems; s++) {
    const lean = spec.stems ? rng.range(0.12, 0.35) : rng.range(0, 0.06), az = rng.range(0, Math.PI * 2);
    const dir = new V3(Math.cos(az) * lean, 1, Math.sin(az) * lean).normalize();
    const start = new V3(spec.stems ? Math.cos(az) * 0.1 : 0, -0.35, spec.stems ? Math.sin(az) * 0.1 : 0);
    const trunkLen = H * (spec.conifer ? 1 : spec.trunkTop) * (spec.stems ? rng.range(0.7, 1) : 1);
    const r = spec.stems ? R0 * rng.range(0.7, 1) : R0;
    grow(start, dir, trunkLen, r, 0, rng.next() * 6.28, -1);
  }
  // Dead trees: snap the top off.
  if (spec.dead) {
    const trunk = branches[0];
    const keep = Math.max(3, Math.floor(trunk.pts.length * rng.range(0.6, 0.85)));
    trunk.pts.length = keep; trunk.radii.length = keep;
  }
  // Crown extent for impostors, collision and bent normals.
  let maxR = 0, maxY = 0;
  for (const b of branches) for (const p of b.pts) { maxR = Math.max(maxR, Math.hypot(p.x, p.z)); maxY = Math.max(maxY, p.y); }
  for (const l of leaves) { maxR = Math.max(maxR, Math.hypot(l.pos.x, l.pos.z) + l.size * 0.6); maxY = Math.max(maxY, l.pos.y + l.size); }
  crownRadius = Math.max(1, maxR);
  if (leaves.length) {
    const c = new V3(); for (const l of leaves) c.add(l.pos); c.multiplyScalar(1 / leaves.length);
    crownCenter.copy(c);
  }
  return {H, R0, branches, leaves, crownCenter, crownRadius, height: maxY};
}

function simplifyTree(tree, spec) {
  // Retain the original branch attachments and tips when dropping rings.
  const branches = tree.branches.filter(b => b.level < 2 || b.level === 2 && b.radii[0] >= 0.042)
    .map(b => {
      const keep = (_, i) => i % 3 === 0 || i === b.pts.length - 1;
      return {...b, pts: b.pts.filter(keep), radii: b.radii.filter(keep)};
    });
  const step = spec.conifer && spec.crown === 'cone' ? 5 : 3;
  const leaves = tree.leaves.filter((_, i) => i % step === 0).map(l => ({...l, size: l.size * (spec.conifer ? 1.43 : 1.27)}));
  return {...tree, branches, leaves};
}

// ------------------------------------------------------------------ geometry
function barkGeometry(tree, lod) {
  const pos = [], nor = [], uv = [], wind = [], idx = [];
  const H = tree.height;
  for (const b of tree.branches) {
    const sides = lod === 0 ? [20, 8, 5, 3][Math.min(b.level, 3)] : [8, 4, 3, 3][Math.min(b.level, 3)];
    if (lod === 1 && b.radii[0] < 0.03) continue;
    const pts = b.pts, radii = b.radii;
    const base = pos.length / 3;
    // Use whole repeats around the seam and nearly the same texel density
    // along the stem. Bark Brown covers roughly one metre in both axes.
    const circumference = 2 * Math.PI * radii[Math.min(2, radii.length - 1)];
    const repeats = Math.max(1, Math.round(circumference));
    const repeatsPerMetre = Math.min(4, repeats / circumference);
    let vAcc = 0;
    const frameN = new V3(), frameB = new V3();
    let prevT = null;
    for (let i = 0; i < pts.length; i++) {
      const t = (i < pts.length - 1 ? pts[i + 1].clone().sub(pts[i]) : pts[i].clone().sub(pts[i - 1])).normalize();
      if (!prevT) perpendicular(t, frameN);
      else { const axis = new V3().crossVectors(prevT, t); const s = axis.length(); if (s > 1e-5) frameN.applyAxisAngle(axis.normalize(), Math.asin(Math.min(1, s))); }
      frameB.crossVectors(t, frameN).normalize();
      prevT = t;
      if (i > 0) vAcc += pts[i].distanceTo(pts[i - 1]);
      const r = radii[i];
      const heightW = Math.pow(Math.max(0, pts[i].y) / Math.max(H, 1), 1.5);
      const lateral = b.level > 0 ? Math.min(1, Math.hypot(pts[i].x, pts[i].z) / 6) : 0;
      const flare = b.level === 0 ? 0.15 * Math.exp(-vAcc / Math.max(0.2, radii[0] * 2.3)) : 0;
      const phase = b.phase + vAcc * 0.09;
      const lo = Math.max(0, i - 1), hi = Math.min(pts.length - 1, i + 1);
      const taper = (radii[hi] - radii[lo]) / Math.max(0.001, pts[hi].distanceTo(pts[lo]));
      for (let k = 0; k <= sides; k++) {
        const a = (k / sides) * Math.PI * 2;
        const ca = Math.cos(a), sa = Math.sin(a);
        const nx = frameN.x * ca + frameB.x * sa;
        const ny = frameN.y * ca + frameB.y * sa;
        const nz = frameN.z * ca + frameB.z * sa;
        const lobe = 4 * a - phase, oval = 2 * a + phase;
        const ringScale = 1 + flare * (1 + Math.cos(lobe)) + 0.065 * Math.sin(oval);
        const slope = (-4 * flare * Math.sin(lobe) + 0.13 * Math.cos(oval)) / ringScale;
        const radius = r * ringScale;
        pos.push(pts[i].x + nx * radius, pts[i].y + ny * radius, pts[i].z + nz * radius);
        const invLength = 1 / Math.hypot(1, slope, taper);
        nor.push((nx + slope * (frameN.x * sa - frameB.x * ca) - taper * t.x) * invLength,
          (ny + slope * (frameN.y * sa - frameB.y * ca) - taper * t.y) * invLength,
          (nz + slope * (frameN.z * sa - frameB.z * ca) - taper * t.z) * invLength);
        uv.push(k / sides * repeats + b.phase * 0.29, vAcc * repeatsPerMetre + b.phase * 0.57);
        wind.push(heightW + lateral * 0.5, b.phase, 0, Math.min(1, b.level / 3));
      }
    }
    const ring = sides + 1;
    for (let i = 0; i < pts.length - 1; i++) for (let k = 0; k < sides; k++) {
      const a = base + i * ring + k, c = a + ring;
      idx.push(a, a + 1, c, a + 1, c + 1, c);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('aWind', new THREE.Float32BufferAttribute(wind, 4));
  g.setIndex(idx);
  g.computeBoundingSphere();
  return g;
}

function leafGeometry(tree, spec, lod) {
  const pos = [], nor = [], uv = [], wind = [], idx = [];
  const cell = spec.cell;
  const cu = (cell % ATLAS_COLS) / ATLAS_COLS, cv = 1 - (Math.floor(cell / ATLAS_COLS) + 1) / ATLAS_ROWS;
  const du = 1 / ATLAS_COLS, dv = 1 / ATLAS_ROWS, inset = 0.004;
  const H = tree.height, cc = tree.crownCenter;
  const side = new V3(), along = new V3(), n = new V3(), bent = new V3(), tmp = new V3();
  for (const l of tree.leaves) {
    along.copy(l.dir);
    if (spec.conifer) { along.y *= 0.72; along.normalize(); }
    else { along.lerp(new V3(0, 1, 0), 0.35).normalize(); }
    perpendicular(along, side);
    side.applyAxisAngle(along, l.spin);
    if (spec.conifer) { side.y *= 0.65; side.normalize(); }
    n.crossVectors(side, along).normalize();
    if (n.y < 0) n.negate();
    // Bent normal: mostly outward from the crown centre, slightly up.
    tmp.copy(l.pos).sub(cc); tmp.y *= spec.conifer ? 0.5 : 1;
    bent.copy(tmp).normalize().multiplyScalar(0.75).addScaledVector(n, 0.25).add(new V3(0, 0.3, 0)).normalize();
    const s = l.size, base = pos.length / 3;
    const hw = s * 0.5;
    const o = l.pos.clone().addScaledVector(along, -s * 0.12);
    const rows = lod === 0 ? [0, 0.50, 1] : [0, 1];
    const heightW = Math.pow(Math.max(0, l.pos.y) / Math.max(H, 1), 1.5) + Math.min(1, Math.hypot(l.pos.x, l.pos.z) / 6) * 0.5;
    for (const t of rows) for (const a of [-hw, hw]) {
      const b = s * t, arch = s * 0.14 * Math.sin(t * Math.PI);
      pos.push(o.x + side.x * a + along.x * b + n.x * arch,
        o.y + side.y * a + along.y * b + n.y * arch, o.z + side.z * a + along.z * b + n.z * arch);
      nor.push(bent.x, bent.y, bent.z);
      uv.push(cu + inset + (a / s + 0.5) * (du - 2 * inset), cv + inset + (b / s) * (dv - 2 * inset));
      wind.push(heightW, l.phase, 0.5 + 0.5 * (b / s), l.rnd);
    }
    for (let row = 1; row < rows.length; row++) {
      const i = base + (row - 1) * 2;
      idx.push(i, i + 1, i + 2, i + 1, i + 3, i + 2);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('aWind', new THREE.Float32BufferAttribute(wind, 4));
  g.setIndex(idx);
  g.computeBoundingSphere();
  return g;
}

function broadleafGeometry(tree, species) {
  const pos = [], normals = [], tone = [], wind = [], idx = [];
  const rng = new Rng(Math.floor(tree.H * 9837 + tree.R0 * 733));
  const width = species === 'maple' ? 0.44 : species === 'birch' ? 0.26 : 0.32;
  const stride = species === 'ancient' ? 4 : 3;
  for (let i = 0; i < tree.leaves.length; i += stride) {
    const l = tree.leaves[i];
    const axis = l.dir.clone().add(new V3(0, 0.19, 0)).normalize();
    const radial = perpendicular(axis, new V3()).applyAxisAngle(axis, l.spin);
    const outward = l.pos.clone().sub(tree.crownCenter).normalize();
    const reach = l.size;
    const heightW = Math.pow(Math.max(0, l.pos.y) / tree.height, 1.5) + Math.min(1, Math.hypot(l.pos.x, l.pos.z) / 6) * 0.5;
    const twigAt = t => l.pos.clone().addScaledVector(axis, reach * t).addScaledVector(radial, 0.09 * reach * t * t);
    const twig = pos.length / 3;
    for (const t of [-0.20, 0.44, 1.02]) for (let k = 0; k < 3; k++) {
      const offset = radial.clone().applyAxisAngle(axis, k * Math.PI * 2 / 3);
      const p = twigAt(t).addScaledVector(offset, reach * (0.009 - 0.005 * t));
      pos.push(p.x, p.y, p.z); normals.push(offset.x, offset.y, offset.z);
      tone.push(0.7, 0.5, 1); wind.push(heightW, l.phase, 0.2, 1);
    }
    for (let row = 0; row < 2; row++) for (let k = 0; k < 3; k++) {
      const a = twig + row * 3 + k, b = twig + row * 3 + (k + 1) % 3;
      idx.push(a, b, a + 3, b, b + 3, a + 3);
    }
    // Individual folded leaves occupy space around the twig instead of
    // putting the entire spray in one viewing plane.
    for (let j = 0; j < 11; j++) {
      const t = j / 11, az = j * 2.39996 + rng.range(-0.34, 0.34);
      const side = radial.clone().applyAxisAngle(axis, az);
      const origin = twigAt(t * 1.20 - 0.18);
      const dir = axis.clone().multiplyScalar(rng.range(0.22, 0.71)).add(side).add(new V3(0, rng.range(-0.33, 0.35), 0)).normalize();
      const edge = perpendicular(dir, new V3()).applyAxisAngle(dir, rng.range(-0.7, 0.7));
      const n = new V3().crossVectors(dir, edge).normalize();
      if (n.dot(outward) < 0) n.negate();
      const length = reach * rng.range(0.16, 0.30), w = length * width * rng.range(0.78, 1.17);
      const pigment = rng.next(), fall = rng.next();
      const base = pos.length / 3;
      for (const [along, across, lift] of [[0, 0, 0], [0.54, -1, 0], [0.48, 0, 0.35], [0.59, 1, 0], [1, 0.10, -0.30]]) {
        const p = origin.clone().addScaledVector(dir, along * length).addScaledVector(edge, across * w).addScaledVector(n, lift * w);
        const facing = n.clone().multiplyScalar(0.64).addScaledVector(outward, 0.34).addScaledVector(edge, across * 0.25).normalize();
        pos.push(p.x, p.y, p.z); normals.push(facing.x, facing.y, facing.z);
        tone.push(0.60 + 0.27 * pigment + 0.08 * along, pigment, across === 0 ? 0.15 : 0.02);
        wind.push(heightW, l.phase, 0.48 + 0.28 * along, fall);
      }
      idx.push(base, base + 1, base + 2, base, base + 2, base + 3,
        base + 1, base + 4, base + 2, base + 2, base + 4, base + 3);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(normals, 3));
  g.setAttribute('aFoliageTone', new THREE.Float32BufferAttribute(tone, 3));
  g.setAttribute('aWind', new THREE.Float32BufferAttribute(wind, 4));
  g.setIndex(idx);
  g.computeBoundingSphere();
  return g;
}

// ------------------------------------------------------------------ materials
const WIND_VERTEX = /* glsl */`
  vec3 nwInst = instanceMatrix[3].xyz;
  vTree = aTree;
  {
    float strength = uWind.y * (0.35 + 0.95 * nwGust(nwInst.xz)) * uMovement * (1.0 - uBake);
    vec3 wd = vec3(uWind.x, 0.0, uWind.z);
    float s2 = max(dot(instanceMatrix[0].xyz, instanceMatrix[0].xyz), 1e-4);
    vec3 wl = (transpose(mat3(instanceMatrix)) * wd) / s2;
    float ph = aTree.w * 6.2831;
    float sway = 0.55 + 0.45 * sin(uTime * 0.85 + ph + aWind.y * 0.3);
    float limb = sin(uTime * 1.7 + aWind.y * 3.0 + ph) * aWind.w;
    transformed += wl * aWind.x * strength * (0.22 * sway + 0.08 * limb);
    transformed.y -= aWind.x * strength * strength * 0.03;
    #ifdef NW_LEAF
      float fl = sin(uTime * (6.0 + aWind.w * 4.0) + aWind.w * 40.0 + ph) * aWind.z * strength;
      transformed += objectNormal * fl * 0.045;
    #endif
  }`;

const LEAF_FALL = `
  float gone = (1.0 - uEvergreen) * (uAutumn * aTree.z * 0.45 + uBare * (1.0 - step(aTree.z, uMarcescent) * 0.55));
  if (aWind.w < gone) transformed = vec3(0.0);
`;

export function createTreeMaterials(species, textures, lod) {
  const spec = SPECIES[species];
  const barkTint = {rough: [1, 0.95, 0.9], smooth: [0.78, 0.78, 0.76], birch: [1, 1, 1], conifer: [0.72, 0.6, 0.52], pine: [1.1, 0.72, 0.5], dead: [0.75, 0.72, 0.68]}[spec.bark];
  const barkMap = spec.bark === 'birch' ? textures.birch : textures.bark;
  const bark = new THREE.MeshStandardMaterial({map: barkMap, normalMap: textures.barkN, roughness: 0.9, metalness: 0,
    normalScale: new THREE.Vector2(spec.bark === 'smooth' || spec.bark === 'birch' ? 0.35 : 1, spec.bark === 'smooth' || spec.bark === 'birch' ? 0.35 : 1)});
  const common = {
    uniforms: {uBarkTint: {value: new THREE.Vector3(...barkTint)}, uSmooth: {value: spec.bark === 'smooth' ? 1 : 0}, uPineBark: {value: spec.bark === 'pine' ? 1 : 0}},
    vertexHead: `attribute vec4 aWind; attribute vec4 aTree; varying vec4 vTree; varying vec3 vWN; varying float vLocalY;`,
    fragmentHead: `uniform vec3 uBarkTint; uniform float uSmooth; uniform float uPineBark; varying vec4 vTree; varying vec3 vWN; varying float vLocalY;`,
  };
  const roughBark = lod === 0 && spec.bark !== 'smooth' && spec.bark !== 'birch';
  patch(bark, {
    key: 'bark:' + species + ':' + lod, ...common,
    uniforms: {...common.uniforms, tBarkHeight: {value: textures.barkHeight}},
    vertexHead: common.vertexHead + 'varying vec3 vBarkLocal;',
    fragmentHead: common.fragmentHead + 'varying vec3 vBarkLocal; uniform sampler2D tBarkHeight;' + (roughBark ? GLSL_SURFACE_RELIEF : ''),
    vertex: [['#include <begin_vertex>', '#include <begin_vertex>\n vBarkLocal = position; vLocalY = position.y; vWN = normalize(mat3(instanceMatrix) * objectNormal);' + WIND_VERTEX]],
    fragment: [
      ['#include <map_fragment>', `
        // The same blend drives color and normals. Keep the circumferential
        // scale integral so the two sides of the trunk seam still match.
        vec2 barkUV = vMapUv + vec2(vTree.x * 1.71, vTree.z * 2.43);
        vec2 barkDx = dFdx(vMapUv), barkDy = dFdy(vMapUv);
        float relief = 0.0;
        ${roughBark ? `
          float nearBark = 1.0 - smoothstep(5.5, 9.0, length(vViewPosition));
          mat3 frame = getTangentFrame(-vViewPosition, normalize(vNormal), vMapUv);
          vec3 eye = normalize(transpose(frame) * vViewPosition);
          relief = nearBark * (1.0 - uBake);
          barkUV = nwReliefUv(tBarkHeight, barkUV, barkDx, barkDy, eye, vec2(0.059, 0.036) * relief);` : ''}
        vec2 barkScale2 = vec2(1.0, 0.84);
        vec2 barkUV2 = barkUV * barkScale2 + vec2(0.37, 0.53);
        float barkNoise = nwNoise(vBarkLocal.xz * 2.6 + vec2(0.63, 0.91) * vLocalY + 5.0 * vTree.x);
        float barkMix = smoothstep(0.26, 0.74, barkNoise) * mix(1.0, 0.28, relief);
        vec3 barkColor = mix(textureGrad(map, barkUV, barkDx, barkDy).rgb,
          textureGrad(map, barkUV2, barkDx * barkScale2, barkDy * barkScale2).rgb, barkMix);
        diffuseColor.rgb *= barkColor * mix(0.81, 1.12, barkNoise);
        {
          vec3 t = uBarkTint;
          if (uSmooth > 0.5) diffuseColor.rgb = mix(diffuseColor.rgb, vec3(dot(diffuseColor.rgb, vec3(0.33))), 0.75) * 1.15;
          if (uPineBark > 0.5) t = mix(vec3(0.62, 0.52, 0.46), vec3(1.25, 0.68, 0.42), smoothstep(5.0, 12.0, vLocalY));
          diffuseColor.rgb *= t * (0.9 + 0.2 * vTree.x);
          // Moss on the upper, damp side of trunks and limbs.
          float moss = vTree.y * smoothstep(-0.1, 0.6, vWN.y + 0.25 * vWN.z) * (1.0 - smoothstep(1.5, 6.0, vLocalY) * 0.6);
          float flecks = nwNoise(vBarkLocal.xz * 19.5 + vec2(7.1, 12.7) * vLocalY);
          float cover = moss * smoothstep(0.23, 0.79, barkNoise * 0.54 + flecks * 0.46 + moss * 0.25);
          vec3 mossTint = mix(vec3(0.60, 0.81, 0.39), vec3(0.85, 1.12, 0.54), flecks);
          diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * mossTint, cover);
          float snow = uSnow * smoothstep(0.45, 0.85, vWN.y);
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.92, 0.94, 1.0), snow);
          diffuseColor.rgb *= 1.0 - 0.3 * uWet;
        }`],
      ['#include <roughnessmap_fragment>', `
        float grain = dot(barkColor, vec3(0.2126, 0.7152, 0.0722));
        float roughnessFactor = clamp(roughness + 0.12 * (0.38 - grain) - uWet * 0.24, 0.32, 1.0);`],
      ['#include <normal_fragment_maps>', `
        vec3 mapN = mix(textureGrad(normalMap, barkUV, barkDx, barkDy).xyz,
          textureGrad(normalMap, barkUV2, barkDx * barkScale2, barkDy * barkScale2).xyz, barkMix) * 2.0 - 1.0;
        mapN.xy *= normalScale;
        normal = normalize(tbn * mapN);`],
    ],
  });
  let leaf = null;
  if (spec.leafDensity > 0) {
    const solidLeaves = lod === 0 && !spec.conifer;
    const leafMap = solidLeaves ? null : textures.foliage;
    leaf = new THREE.MeshStandardMaterial({map: leafMap, alphaTest: leafMap ? 0.42 : 0, side: THREE.DoubleSide, roughness: 0.75, metalness: 0});
    leaf.alphaToCoverage = !!leafMap && !!textures.msaa;
    const sc = spec.summer, ac = spec.autumn;
    const lu = {
      uLeafA: {value: new THREE.Color(...sc[0])}, uLeafB: {value: new THREE.Color(...sc[1])},
      uAutA: {value: new THREE.Color(...ac[0])}, uAutB: {value: new THREE.Color(...ac[1])},
      uEvergreen: {value: spec.evergreen ? 1 : 0}, uMarcescent: {value: spec.marcescent || 0}, uBlossom: {value: spec.blossom || 0},
    };
    patch(leaf, {
      key: 'leaf:' + species + ':' + lod, uniforms: Object.assign({}, common.uniforms, lu), defines: {NW_LEAF: 1},
      vertexHead: common.vertexHead + 'uniform float uEvergreen; uniform float uMarcescent; varying float vLeafRnd;'
        + (solidLeaves ? 'attribute vec3 aFoliageTone; varying vec3 vFoliageTone;' : ''),
      fragmentHead: common.fragmentHead + `uniform vec3 uLeafA; uniform vec3 uLeafB; uniform vec3 uAutA; uniform vec3 uAutB; uniform float uEvergreen; uniform float uMarcescent; uniform float uBlossom; varying float vLeafRnd;` + (solidLeaves ? 'varying vec3 vFoliageTone;' : ''),
      vertex: [['#include <begin_vertex>', `#include <begin_vertex>
        vLeafRnd = aWind.w;
        ${solidLeaves ? 'vFoliageTone = aFoliageTone;' : ''}
        ${LEAF_FALL}` + WIND_VERTEX]],
      fragment: [
        ['#include <map_fragment>', `
        vec4 tl = ${solidLeaves ? 'vec4(vFoliageTone, 1.0)' : 'texture2D(map, vMapUv)'};
        float woody = smoothstep(0.8, 0.9, tl.b);
        vec3 lc = mix(uLeafA, uLeafB, tl.g);
        lc = mix(lc, lc * vec3(1.15, 1.18, 0.75), uSpring * 0.7);
        // Autumn: each tree turns at its own pace with mottled colours.
        float turn = uAutumn * (1.0 - uEvergreen) * smoothstep(0.1, 0.6, vTree.z + 0.25);
        vec3 ac = mix(uAutA, uAutB, fract(tl.g * 2.7 + vTree.x * 3.1));
        ac = mix(ac, uLeafB * vec3(1.2, 1.1, 0.5), smoothstep(0.75, 1.0, fract(tl.g * 1.9 + vTree.z)) * 0.6);
        lc = mix(lc, ac, turn);
        // Dry winter leaves.
        lc = mix(lc, vec3(0.55, 0.38, 0.2), uBare * (1.0 - uEvergreen));
        // Spring blossom on some trees.
        float bl = uSpring * uBlossom * step(0.7, vTree.x) * (1.0 - uEvergreen) * step(tl.g, 0.45) * step(0.5, fract(vLeafRnd * 7.3));
        lc = mix(lc, vec3(0.95, 0.86, 0.88), bl);
        lc *= (0.5 + 0.75 * tl.r) * (1.0 - 0.45 * clamp(tl.b * 1.6, 0.0, 1.0) * (1.0 - woody)) * (0.88 + 0.24 * vTree.x);
        lc = mix(lc, vec3(0.16, 0.11, 0.07), woody);
        float snow = uSnow * uEvergreen * smoothstep(0.3, 0.8, vWN.y) * step(0.45, tl.g);
        lc = mix(lc, vec3(0.9, 0.93, 1.0), snow);
        diffuseColor = vec4(lc, tl.a);
        `],
        ['#include <normal_fragment_begin>', `float faceDirection = gl_FrontFacing ? 1.0 : -1.0; vec3 normal = normalize(vNormal); vec3 nonPerturbedNormal = normal;`],
        ['#include <lights_fragment_begin>', 'vec3 nwTrans = vec3(0.0);\n' + THREE.ShaderChunk.lights_fragment_begin.replaceAll('RE_Direct( directLight, geometryPosition',
          'nwTrans += directLight.color * (0.16 + 1.1 * pow(max(dot(-geometryViewDir, directLight.direction), 0.0), 3.0)); RE_Direct( directLight, geometryPosition')],
        ['#include <lights_fragment_end>', '#include <lights_fragment_end>\n reflectedLight.directDiffuse += nwTrans * diffuseColor.rgb * vec3(0.85, 1.0, 0.55) * 0.55 * (1.0 - uBake);'],
        ['#include <dithering_fragment>', '#include <dithering_fragment>\n if (uBake > 0.5) gl_FragColor.a = 1.0;'],
      ],
    });
    // Leaves wave in the wind in the shadow map too.
    leaf.customDepthMaterial = depthMaterial(leafMap, 'leaf:' + species + ':' + lod, lu);
  }
  bark.customDepthMaterial = depthMaterial(null, 'bark:' + species + ':' + lod);
  return {bark, leaf};
}

function depthMaterial(map, key, leafUniforms) {
  const m = new THREE.MeshDepthMaterial({
    depthPacking: THREE.RGBADepthPacking, map, alphaTest: map ? 0.42 : 0,
    side: leafUniforms ? THREE.DoubleSide : THREE.FrontSide,
  });
  return patch(m, {
    key: 'depth:' + key, uniforms: leafUniforms, defines: leafUniforms ? {NW_LEAF: 1} : {},
    vertexHead: `attribute vec4 aWind; attribute vec4 aTree; varying vec4 vTree;
      uniform float uEvergreen; uniform float uMarcescent;`,
    vertex: [['#include <begin_vertex>', `#include <begin_vertex>
      vec3 objectNormal = normal;
      ${leafUniforms ? LEAF_FALL : ''}
      ` + WIND_VERTEX]],
  });
}

// ------------------------------------------------------------------ impostors
const IMP_W = 160, IMP_H = 320, IMP_T = 160;

const IMPOSTOR_VERT = /* glsl */`
attribute vec3 iPos; attribute vec4 iParams; attribute float aCorner;
uniform vec4 uSide[32]; uniform vec4 uTop[32]; uniform vec4 uDims[32];
varying vec2 vUv; varying vec3 vRight; varying vec3 vToCam; varying float vTop; varying float vHue; varying float vY;
#include <fog_pars_vertex>
void main(){
  int v = int(iParams.y + 0.5);
  vec4 dims = uDims[v];               // width, height, yOffset, topSize
  float s = iParams.x;
  vec3 toCam = cameraPosition - iPos;
  float dist = length(toCam);
  vec3 h = vec3(toCam.x, 0.0, toCam.z);
  float hl = max(length(h), 1e-3); h /= hl;
  vec3 right = vec3(h.z, 0.0, -h.x);
  float elev = toCam.y / max(dist, 1e-3);
  bool overhead = elev >= 0.63;
  vec3 p; vec2 uv;
  float flip = iParams.w > 0.5 ? -1.0 : 1.0;
  if (aCorner < 3.5) {
    float cx = (mod(aCorner, 2.0) - 0.5), cy = floor(aCorner / 2.0);
    p = iPos + right * cx * dims.x * s + vec3(0.0, (dims.z + cy * dims.y) * s, 0.0);
    // Lean the card back toward the camera when seen from above.
    p += h * cy * dims.y * s * elev * 0.35;
    uv = uSide[v].xy + vec2(0.5 + cx * flip, cy) * uSide[v].zw;
    vTop = 0.0;
    if (overhead) p = iPos;
  } else {
    float c = aCorner - 4.0;
    float cx = mod(c, 2.0) - 0.5, cz = floor(c / 2.0) - 0.5;
    p = iPos + vec3(cx * dims.w * s, (dims.z + dims.y * 0.62) * s, cz * dims.w * s);
    uv = uTop[v].xy + vec2(cx + 0.5, 0.5 - cz) * uTop[v].zw;
    vTop = 1.0;
    if (!overhead) p = iPos;
  }
  vUv = uv; vRight = right; vToCam = h; vHue = iParams.z; vY = p.y - iPos.y;
  vec4 mvPosition = viewMatrix * vec4(p, 1.0);
  gl_Position = projectionMatrix * mvPosition;
  #include <fog_vertex>
}`;

const IMPOSTOR_FRAG = /* glsl */`
uniform sampler2D tColor; uniform sampler2D tNormal; uniform vec3 uSunDir; uniform vec3 uLightDir; uniform vec3 uLightColor; uniform vec3 uAmbSky; uniform vec3 uAmbGround;
varying vec2 vUv; varying vec3 vRight; varying vec3 vToCam; varying float vTop; varying float vHue; varying float vY;
#include <fog_pars_fragment>
void main(){
  vec4 c = texture2D(tColor, vUv);
  if (c.a < 0.5) discard;
  vec3 n = texture2D(tNormal, vUv).xyz * 2.0 - 1.0;
  vec3 N = vTop > 0.5 ? normalize(vec3(n.x, n.z, -n.y)) : normalize(vRight * n.x + vec3(0.0, n.y, 0.0) + vToCam * n.z);
  float ndl = max(dot(N, uLightDir), 0.0);
  float wrap = max((dot(N, uLightDir) + 0.4) / 1.4, 0.0);
  vec3 amb = mix(uAmbGround, uAmbSky, N.y * 0.5 + 0.5);
  vec3 albedo = c.rgb * (0.9 + 0.2 * vHue);
  // Lower crown sits in its own shade.
  float selfShade = mix(0.55, 1.0, smoothstep(0.0, 1.0, c.a > 0.0 ? clamp(vY / 14.0, 0.0, 1.0) : 1.0));
  vec3 col = albedo * (amb * 0.9 + uLightColor * (wrap * 0.75 + ndl * 0.25) * selfShade);
  gl_FragColor = vec4(col, 1.0);
  #include <fog_fragment>
}`;

// ------------------------------------------------------------------ system
export class TreeSystem {
  constructor(renderer, scene, textures) {
    this.renderer = renderer; this.scene = scene; this.textures = textures;
    this.group = new THREE.Group(); this.group.name = 'trees'; scene.add(this.group);
    this.variants = [];
    this.materials = {};
    this.meshes = [];
    this.detail = new WeakMap();
  }

  // Grows every variant, yielding between species so a loading bar can move.
  async buildAsync(onProgress) {
    let vi = 0, n = 0;
    for (const name of SPECIES_NAMES) {
      vi = this.buildSpecies(name, vi);
      n++;
      if (onProgress) await onProgress(n);
    }
    this.buildImpostors();
  }

  buildSpecies(name, vi) {
    const spec = SPECIES[name];
    this.materials[name] = [createTreeMaterials(name, this.textures, 0), createTreeMaterials(name, this.textures, 1)];
    for (let k = 0; k < spec.variants; k++) {
      const seed = 1000 + vi * 7919 + k * 31;
      const near = growTree(spec, seed);
      const v = {index: vi, species: name, spec, height: near.height, crownRadius: near.crownRadius, trunkR: near.R0,
        crownCenter: near.crownCenter.clone(), lods: []};
      const lods = [[near, 0], [simplifyTree(near, spec), 1]];
      for (const [tree, lod] of lods) {
        const mats = this.materials[name][lod];
        const entry = {bark: this.makeMesh(barkGeometry(tree, lod), mats.bark, 48), leaf: null};
        if (mats.leaf && tree.leaves.length) {
          const g = lod === 0 && !spec.conifer ? broadleafGeometry(tree, name) : leafGeometry(tree, spec, lod);
          entry.leaf = this.makeMesh(g, mats.leaf, 48);
        }
        entry.bark.name = name + v.index + ':bark' + lod;
        v.lods[lod] = entry;
      }
      this.variants.push(v);
      vi++;
    }
    return vi;
  }

  makeMesh(geometry, material, capacity) {
    const mesh = new THREE.InstancedMesh(geometry, material, capacity);
    mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    const tree = new THREE.InstancedBufferAttribute(new Float32Array(capacity * 4), 4);
    tree.setUsage(THREE.DynamicDrawUsage);
    geometry.setAttribute('aTree', tree);
    mesh.count = 0;
    mesh.castShadow = true; mesh.receiveShadow = true;
    mesh.frustumCulled = false;
    this.group.add(mesh);
    this.meshes.push(mesh);
    return mesh;
  }

  grow(mesh, needed) {
    let cap = mesh.instanceMatrix.count;
    if (needed <= cap) return mesh;
    while (cap < needed) cap *= 2;
    const geo = mesh.geometry;
    const im = new THREE.InstancedBufferAttribute(new Float32Array(cap * 16), 16); im.setUsage(THREE.DynamicDrawUsage);
    const at = new THREE.InstancedBufferAttribute(new Float32Array(cap * 4), 4); at.setUsage(THREE.DynamicDrawUsage);
    im.array.set(mesh.instanceMatrix.array); at.array.set(geo.getAttribute('aTree').array);
    geo.setAttribute('aTree', at);
    mesh.instanceMatrix = im;
    return mesh;
  }

  // Bake side and top views of every large variant into an atlas.
  // Re-render the impostor atlas, e.g. when a new walk changes the season.
  rebakeImpostors() {
    if (this.impostors) {
      this.group.remove(this.impostors);
      this.impostors.geometry.dispose(); this.impMaterial.dispose();
      for (const rt of this.impostorTargets) rt.dispose();
    }
    this.buildImpostors();
  }

  buildImpostors() {
    this.bakedSeason = [U.uAutumn.value, U.uSpring.value, U.uBare.value, U.uSnow.value > 0.3 ? 1 : 0].join();
    const list = this.variants.filter(v => v.spec.impostor);
    this.impostorVariants = list;
    const cols = Math.ceil(list.length);
    const W = Math.min(4096, IMP_W * cols), H = IMP_H + IMP_T;
    const gl = this.renderer.getContext();
    const half = !!(gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float'));
    const opts = {type: half ? THREE.HalfFloatType : THREE.UnsignedByteType, depthBuffer: true, generateMipmaps: true,
      minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter};
    const colorRT = new THREE.WebGLRenderTarget(W, H, opts), normalRT = new THREE.WebGLRenderTarget(W, H, opts);
    const scene = new THREE.Scene();
    scene.add(new THREE.AmbientLight(0xffffff, Math.PI));
    const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 200);
    const normalMat = new THREE.ShaderMaterial({
      uniforms: {map: {value: this.textures.foliage}, useMap: {value: 0}},
      vertexShader: `attribute vec4 aWind; varying vec3 vN; varying vec2 vUv; void main(){ vUv = uv; vN = normalize(normalMatrix * mat3(instanceMatrix) * normal); gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform sampler2D map; uniform float useMap; varying vec3 vN; varying vec2 vUv; void main(){ if (useMap > 0.5 && texture2D(map, vUv).a < 0.42) discard; vec3 n = normalize(vN); if (!gl_FrontFacing && useMap < 0.5) n = -n; gl_FragColor = vec4(n * 0.5 + 0.5, 1.0); }`,
      side: THREE.DoubleSide,
    });
    const normalLeaf = normalMat.clone(); normalLeaf.uniforms.useMap.value = 1; normalLeaf.uniforms.map.value = this.textures.foliage;
    const sideRects = [], topRects = [], dims = [];
    const prevBake = U.uBake.value; U.uBake.value = 1;
    const prevTarget = this.renderer.getRenderTarget();
    const clear = new THREE.Color(); this.renderer.getClearColor(clear); const clearA = this.renderer.getClearAlpha();
    this.renderer.setClearColor(0x000000, 0);
    for (const rt of [colorRT, normalRT]) { this.renderer.setRenderTarget(rt); this.renderer.clear(); }
    const prevAuto = this.renderer.autoClear; this.renderer.autoClear = false;
    list.forEach((v, i) => {
      const e = v.lods[1];
      const bark = new THREE.InstancedMesh(e.bark.geometry, e.bark.material, 1);
      bark.setMatrixAt(0, new THREE.Matrix4()); bark.frustumCulled = false;
      const leaf = e.leaf ? new THREE.InstancedMesh(e.leaf.geometry, e.leaf.material, 1) : null;
      if (leaf) { leaf.setMatrixAt(0, new THREE.Matrix4()); leaf.frustumCulled = false; }
      scene.add(bark); if (leaf) scene.add(leaf);
      // aTree defaults: moderate variation, no autumn lag, no bare.
      const setTree = m => { const a = m.geometry.getAttribute('aTree'); a.array.set([0.5, 0.0, 0.5, 0.0], 0); a.needsUpdate = true; };
      setTree(bark); if (leaf) setTree(leaf);
      const w = v.crownRadius * 2.15, h = v.height + 0.8, y0 = -0.4;
      const sx = i * IMP_W;
      dims.push([w, h, y0, w]);
      sideRects.push([sx / W, IMP_T / H, IMP_W / W, IMP_H / H]);
      topRects.push([sx / W, 0, IMP_T / W, IMP_T / H]);
      const sideAspect = IMP_W / IMP_H;
      const sideW = Math.max(w, h * sideAspect), sideH = sideW / sideAspect;
      for (const [rt, normalPass] of [[colorRT, false], [normalRT, true]]) {
        if (normalPass) { bark.material = normalMat; if (leaf) leaf.material = normalLeaf; }
        else { bark.material = e.bark.material; if (leaf) leaf.material = e.leaf.material; }
        this.renderer.setRenderTarget(rt);
        // Side view (looking toward -z).
        cam.left = -sideW / 2; cam.right = sideW / 2; cam.bottom = y0; cam.top = y0 + sideH;
        cam.position.set(0, 0, 100); cam.up.set(0, 1, 0); cam.lookAt(0, 0, 0); cam.updateProjectionMatrix();
        rt.viewport.set(sx, IMP_T, IMP_W, IMP_H); rt.scissor.set(sx, IMP_T, IMP_W, IMP_H); rt.scissorTest = true;
        this.renderer.setRenderTarget(rt);   // binding applies the viewport
        this.renderer.render(scene, cam);
        // Top view (looking down).
        cam.left = -w / 2; cam.right = w / 2; cam.bottom = -w / 2; cam.top = w / 2;
        cam.position.set(0, 120, 0); cam.up.set(0, 0, -1); cam.lookAt(0, 0, 0); cam.updateProjectionMatrix();
        rt.viewport.set(sx, 0, IMP_T, IMP_T); rt.scissor.set(sx, 0, IMP_T, IMP_T);
        this.renderer.setRenderTarget(rt);
        this.renderer.render(scene, cam);
        rt.scissorTest = false; rt.viewport.set(0, 0, W, H); rt.scissor.set(0, 0, W, H);
      }
      // Correct the side rect to the tree's actual extent within the card.
      sideRects[i] = [sx / W + (IMP_W / W) * (0.5 - (w / sideW) / 2), IMP_T / H, (IMP_W / W) * (w / sideW), (IMP_H / H) * (h / sideH)];
      scene.remove(bark); if (leaf) scene.remove(leaf);
      bark.dispose(); if (leaf) leaf.dispose();
    });
    this.renderer.autoClear = prevAuto;
    this.renderer.setRenderTarget(prevTarget);
    this.renderer.setClearColor(clear, clearA);
    U.uBake.value = prevBake;
    normalMat.dispose(); normalLeaf.dispose();
    for (const rt of [colorRT, normalRT]) { rt.texture.generateMipmaps = true; }
    this.impostorTargets = [colorRT, normalRT];
    // Instanced impostor geometry: side quad (corners 0-3) + top quad (4-7).
    const base = new THREE.InstancedBufferGeometry();
    base.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(24), 3));
    base.setAttribute('aCorner', new THREE.Float32BufferAttribute([0, 1, 2, 3, 4, 5, 6, 7], 1));
    base.setIndex([0, 1, 2, 1, 3, 2, 4, 5, 6, 5, 7, 6]);
    this.impCapacity = 16384;
    base.setAttribute('iPos', new THREE.InstancedBufferAttribute(new Float32Array(this.impCapacity * 3), 3).setUsage(THREE.DynamicDrawUsage));
    base.setAttribute('iParams', new THREE.InstancedBufferAttribute(new Float32Array(this.impCapacity * 4), 4).setUsage(THREE.DynamicDrawUsage));
    base.instanceCount = 0;
    const pad = (arr) => { const out = []; for (let i = 0; i < 32; i++) out.push(new THREE.Vector4(...(arr[i] || [0, 0, 0, 0]))); return out; };
    this.impMaterial = new THREE.ShaderMaterial({
      vertexShader: IMPOSTOR_VERT, fragmentShader: IMPOSTOR_FRAG, fog: true, side: THREE.DoubleSide,
      uniforms: Object.assign({}, THREE.UniformsLib.fog, U, {
        tColor: {value: colorRT.texture}, tNormal: {value: normalRT.texture},
        uSide: {value: pad(sideRects)}, uTop: {value: pad(topRects)}, uDims: {value: pad(dims)},
        uAmbSky: {value: new THREE.Color()}, uAmbGround: {value: new THREE.Color()},
      }),
    });
    this.impMaterial.alphaToCoverage = false;
    this.impostors = new THREE.Mesh(base, this.impMaterial);
    this.impostors.frustumCulled = false;
    this.impostors.name = 'impostors';
    this.group.add(this.impostors);
    this.impIndex = new Map(list.map((v, i) => [v.index, i]));
  }

  setAmbient(sky, ground) { this.impMaterial.uniforms.uAmbSky.value.copy(sky); this.impMaterial.uniforms.uAmbGround.value.copy(ground); }

  // Assign instances to levels of detail. `trees` is an array of placements.
  update(trees, cx, cz) {
    const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new V3(), p = new V3(), e = new THREE.Euler();
    for (const mesh of this.meshes) mesh.count = 0;
    let imp = 0, near = 0, mid = 0;
    const geo = this.impostors.geometry;
    let iPos = geo.getAttribute('iPos'), iPar = geo.getAttribute('iParams');
    const write = (mesh, t) => {
      if (!mesh) return;
      const n = mesh.count;
      if (n >= mesh.instanceMatrix.count) this.grow(mesh, n + 1);
      p.set(t.x, t.y, t.z); e.set(t.tiltX, t.rot, t.tiltZ); q.setFromEuler(e); s.setScalar(t.scale);
      m.compose(p, q, s);
      m.toArray(mesh.instanceMatrix.array, n * 16);
      const a = mesh.geometry.getAttribute('aTree').array;
      a[n * 4] = t.hue; a[n * 4 + 1] = t.moss; a[n * 4 + 2] = t.lag; a[n * 4 + 3] = t.phase;
      mesh.count = n + 1;
    };
    for (const t of trees) {
      const d = Math.hypot(t.x - cx, t.z - cz);
      const v = this.variants[t.variant];
      if (!v) continue;
      const previous = this.detail.get(t);
      // Stagger whole-tree switches and give each a small dead band.
      // Adjacent representations never compete for the same screen pixels.
      const limit = (range, level) => THREE.MathUtils.lerp(range[0], range[1], t.phase)
        + (previous === undefined ? 0 : previous <= level ? 1.6 : -1.6);
      const level = d < limit(LOD.near, 0) ? 0 : d < limit(v.spec.shrub ? LOD.shrub : LOD.far, 1) ? 1 : 2;
      this.detail.set(t, level);
      if (level < 2) {
        const lod = v.lods[level];
        write(lod.bark, t); write(lod.leaf, t);
        if (level === 0) near++; else mid++;
      } else if (v.spec.impostor) {
        if (imp >= this.impCapacity) {
          this.impCapacity *= 2;
          geo.setAttribute('iPos', new THREE.InstancedBufferAttribute(new Float32Array(this.impCapacity * 3), 3).setUsage(THREE.DynamicDrawUsage));
          geo.setAttribute('iParams', new THREE.InstancedBufferAttribute(new Float32Array(this.impCapacity * 4), 4).setUsage(THREE.DynamicDrawUsage));
          iPos = geo.getAttribute('iPos'); iPar = geo.getAttribute('iParams');
          imp = 0; // restart fill into the larger buffers
          return this.update(trees, cx, cz);
        }
        iPos.array[imp * 3] = t.x; iPos.array[imp * 3 + 1] = t.y; iPos.array[imp * 3 + 2] = t.z;
        iPar.array[imp * 4] = t.scale; iPar.array[imp * 4 + 1] = this.impIndex.get(t.variant); iPar.array[imp * 4 + 2] = t.hue; iPar.array[imp * 4 + 3] = t.flip;
        imp++;
      }
    }
    for (const mesh of this.meshes) {
      mesh.instanceMatrix.needsUpdate = true;
      mesh.instanceMatrix.clearUpdateRanges(); mesh.instanceMatrix.addUpdateRange(0, Math.max(1, mesh.count) * 16);
      const a = mesh.geometry.getAttribute('aTree'); a.needsUpdate = true; a.clearUpdateRanges(); a.addUpdateRange(0, Math.max(1, mesh.count) * 4);
      mesh.visible = mesh.count > 0;
    }
    geo.instanceCount = imp;
    iPos.needsUpdate = true; iPar.needsUpdate = true;
    iPos.clearUpdateRanges(); iPos.addUpdateRange(0, Math.max(1, imp) * 3);
    iPar.clearUpdateRanges(); iPar.addUpdateRange(0, Math.max(1, imp) * 4);
    this.stats = {near, mid, impostors: imp};
  }

  variantsOf(species) { return this.variants.filter(v => v.species === species).map(v => v.index); }

  dispose() {
    for (const mesh of this.meshes) { mesh.geometry.dispose(); mesh.dispose(); }
    for (const pair of Object.values(this.materials)) for (const m of pair) { m.bark.dispose(); m.leaf && m.leaf.dispose(); }
    if (this.impostorTargets) for (const rt of this.impostorTargets) rt.dispose();
    if (this.impostors) { this.impostors.geometry.dispose(); this.impMaterial.dispose(); }
    this.scene.remove(this.group);
  }
}
