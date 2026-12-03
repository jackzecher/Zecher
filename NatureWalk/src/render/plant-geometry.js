// Meshes for the ground flowers and reeds. Each stalk, leaf and bloom has
// its own silhouette so it can be viewed from above or from the side.
import * as THREE from 'three';
import {Rng} from '../core/random.js';
import {FLOWER} from '../world/scatter.js';

const TAU = Math.PI * 2;
const STEM = new THREE.Color('#4e641f');
const LEAF = new THREE.Color('#507136');
const PETAL = {
  [FLOWER.daisy]: {count: 12, radius: 0.030, width: 0.0050, cup: 0.004, color: '#f2eadd', base: '#c3a795', centre: '#bf891d'},
  [FLOWER.buttercup]: {count: 5, radius: 0.019, width: 0.009, cup: 0.009, color: '#edca21', base: '#a6740e', centre: '#a46e15'},
  [FLOWER.poppy]: {count: 4, radius: 0.046, width: 0.036, cup: 0.018, color: '#d52a1c', base: '#491b1a', centre: '#30231b'},
  [FLOWER.cornflower]: {count: 9, radius: 0.024, width: 0.008, cup: 0.010, color: '#5373c8', base: '#272e74', centre: '#252e62'},
  [FLOWER.anemone]: {count: 7, radius: 0.027, width: 0.011, cup: 0.007, color: '#f2e5e9', base: '#cdb1c8', centre: '#ad8a3f'},
};

function meshWriter() {
  const p = [], c = [], h = [], index = [];
  return {
    surface(rows, cols, point) {
      const start = p.length / 3;
      for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
        const {x, y, z, color} = point(j / (rows - 1), i / (cols - 1));
        p.push(x, y, z); c.push(color.r, color.g, color.b);
        h.push(Math.min(1, Math.max(0, y) / 0.72));
      }
      for (let j = 0; j < rows - 1; j++) for (let i = 0; i < cols - 1; i++) {
        const a = start + j * cols + i;
        index.push(a, a + cols, a + 1, a + 1, a + cols, a + cols + 1);
      }
    },
    finish() {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
      g.setAttribute('color', new THREE.Float32BufferAttribute(c, 3));
      g.setAttribute('aH', new THREE.Float32BufferAttribute(h, 1));
      g.setIndex(index);
      g.computeVertexNormals();
      g.computeBoundingSphere();
      return g;
    },
  };
}

function stalk(mesh, x, z, height, bend, angle, radius) {
  const dx = Math.cos(angle) * bend, dz = Math.sin(angle) * bend;
  const at = t => new THREE.Vector3(x + dx * t * t, height * t, z + dz * t * t);
  mesh.surface(5, 6, (t, u) => {
    const p = at(t), r = radius * (1 - t * 0.54), a = u * TAU;
    p.x += Math.cos(a) * r; p.z += Math.sin(a) * r;
    return {...p, color: STEM};
  });
  return at;
}

function leaf(mesh, at, angle, length, width, rise, droop) {
  const dx = Math.cos(angle), dz = Math.sin(angle);
  mesh.surface(5, 3, (t, u) => {
    const across = (u * 2 - 1) * width * Math.sin(Math.PI * t) * (1 - 0.30 * t);
    const run = length * t;
    const cup = width * 0.30 * Math.sin(Math.PI * t) * (1 - Math.abs(u * 2 - 1));
    return {
      x: at.x + dx * run - dz * across, y: at.y + run * (rise - droop * t) + cup, z: at.z + dz * run + dx * across,
      color: LEAF.clone().multiplyScalar(0.69 + 0.28 * t + (u === 0.5 ? 0.12 : 0)),
    };
  });
}

function tube(mesh, at, axis, length, profile, colorA, colorB, sides) {
  const side = new THREE.Vector3(0, 0, 1).cross(axis).normalize();
  const other = new THREE.Vector3().crossVectors(axis, side);
  mesh.surface(profile.length, sides + 1, (t, u) => {
    const a = u * TAU, radius = profile[Math.round(t * (profile.length - 1))];
    const shade = 0.93 + 0.07 * Math.cos(a * 5);
    const p = at.clone().addScaledVector(axis, t * length)
      .addScaledVector(side, Math.cos(a) * radius).addScaledVector(other, Math.sin(a) * radius);
    return {...p, color: colorA.clone().lerp(colorB, t).multiplyScalar(shade)};
  });
}

function openBloom(mesh, at, spec, angle, scale, rng) {
  const color = new THREE.Color(spec.color), base = new THREE.Color(spec.base);
  const rotation = new THREE.Matrix4().makeRotationAxis(new THREE.Vector3(Math.cos(angle), 0, Math.sin(angle)), rng.range(-0.41, 0.41));
  for (let k = 0; k < spec.count; k++) {
    const a = angle + k / spec.count * TAU, dx = Math.cos(a), dz = Math.sin(a);
    const len = spec.radius * scale * rng.range(0.90, 1.10);
    const lift = spec.cup * scale * rng.range(0.78, 1.24);
    mesh.surface(4, 3, (t, u) => {
      const v = u * 2 - 1;
      const width = spec.width * scale * Math.pow(Math.sin(t * Math.PI * 0.87), 0.72);
      const across = v * width;
      const run = 0.002 + t * len * (1 - v * v * t * 0.13);
      const ripple = Math.cos(k * 2.2 + u * 3.8) * t * t * 0.19 + v * v * 0.23;
      const p = new THREE.Vector3(dx * run - dz * across, lift * (t * t + ripple), dz * run + dx * across)
        .applyMatrix4(rotation).add(at);
      const pigment = THREE.MathUtils.smoothstep(t, 0.12, 0.66);
      return {...p, color: base.clone().lerp(color, pigment).multiplyScalar(0.88 + 0.10 * t + (1 - Math.abs(v)) * 0.08)};
    });
  }
  const centre = new THREE.Color(spec.centre);
  const r = spec.radius * (spec.count === 4 ? 0.26 : 0.31) * scale;
  const axis = new THREE.Vector3(0, 1, 0).applyMatrix4(rotation);
  tube(mesh, at, axis, r * 0.63, [r * 0.50, r, r * 0.68, 0.0004], base, centre, 10);
}

export function flowerGeometry(kind) {
  const mesh = meshWriter(), rng = new Rng(10227 + kind * 371);
  const count = kind === FLOWER.foxglove ? 1 : 2;
  for (let i = 0; i < count; i++) {
    const angle = rng.range(0, TAU);
    const height = (kind === FLOWER.foxglove ? 0.72 : kind === FLOWER.poppy ? 0.42 : 0.25) * rng.range(0.81, 1.14);
    const at = stalk(mesh, rng.range(-0.048, 0.048), rng.range(-0.048, 0.048), height, rng.range(0.018, 0.054), angle, 0.0027);
    leaf(mesh, at(0.19), angle + 1.1, 0.081, 0.013, 0.40, 0.29);
    leaf(mesh, at(0.38), angle - 2.0, 0.063, 0.011, 0.35, 0.24);
    if (PETAL[kind]) {
      openBloom(mesh, at(1), PETAL[kind], angle, rng.range(0.83, 1.18), rng);
    } else if (kind === FLOWER.clover) {
      const base = new THREE.Color('#9d5f83'), tip = new THREE.Color('#e5bcc6');
      for (let k = 0; k < 9; k++) {
        const a = k * 2.39996, axis = new THREE.Vector3(Math.cos(a) * 0.72, rng.range(0.5, 1.0), Math.sin(a) * 0.72).normalize();
        tube(mesh, at(1), axis, rng.range(0.018, 0.027), [0.002, 0.006, 0.0055, 0.0005], base, tip, 5);
      }
    } else {
      const foxglove = kind === FLOWER.foxglove;
      const base = new THREE.Color(foxglove ? '#834361' : '#34418f');
      const tip = new THREE.Color(foxglove ? '#cf83a7' : '#6c76c5');
      const bells = foxglove ? 9 : 5;
      for (let k = 0; k < bells; k++) {
        const a = angle + k * (foxglove ? 2.39996 : 0.34);
        const axis = new THREE.Vector3(Math.cos(a), foxglove ? -0.40 : -1.34, Math.sin(a)).normalize();
        const r = (foxglove ? 0.011 : 0.007) * (1 - 0.33 * k / bells);
        tube(mesh, at(0.49 + 0.50 * k / bells), axis, r * 3.0, [r * 0.22, r * 0.61, r * 0.72, r], base, tip, 7);
      }
    }
  }
  return mesh.finish();
}

export function reedGeometry() {
  const mesh = meshWriter(), rng = new Rng(7212);
  const spike = new THREE.Color('#54462a');
  for (let i = 0; i < 9; i++) {
    const angle = i * 2.39996;
    const at = stalk(mesh, rng.range(-0.15, 0.15), rng.range(-0.15, 0.15), rng.range(0.40, 1.09), rng.range(0.025, 0.13), angle, 0.0033);
    leaf(mesh, at(0.30), angle + 0.6, rng.range(0.13, 0.29), 0.010, 0.94, 0.62);
    leaf(mesh, at(0.52), angle - 1.4, rng.range(0.13, 0.26), 0.012, 0.72, 0.62);
    if (i % 3 !== 0) tube(mesh, at(1), new THREE.Vector3(Math.cos(angle) * 0.17, 0.98, Math.sin(angle) * 0.17),
      rng.range(0.10, 0.15), [0.003, 0.007, 0.005, 0.0004], STEM, spike, 6);
  }
  return mesh.finish();
}
