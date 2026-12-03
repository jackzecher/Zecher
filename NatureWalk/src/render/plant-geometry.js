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

function meshWriter(foliar = false) {
  const p = [], c = [], h = [], index = [], leaves = [];
  return {
    surface(rows, cols, point, leaf = false) {
      const start = p.length / 3;
      for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
        const {x, y, z, color} = point(j / (rows - 1), i / (cols - 1));
        p.push(x, y, z); c.push(color.r, color.g, color.b);
        h.push(Math.min(1, Math.max(0, y) / 0.72));
        if (foliar) leaves.push(2 * i / (cols - 1) - 1, j / (rows - 1), Number(leaf));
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
      if (foliar) g.setAttribute('aLeaf', new THREE.Float32BufferAttribute(leaves, 3));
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

export function brackenGeometry(variant, detail = true) {
  const mesh = meshWriter();
  const rng = new Rng(4413 + variant * 423);
  const baseColor = new THREE.Color('#4c682f');
  const edgeColor = new THREE.Color('#2d4827');
  const stemColor = new THREE.Color('#847747');
  const tipColor = new THREE.Color('#698341');
  const rootAngle = rng.range(-0.5, 0.5);
  const forward = new THREE.Vector3(Math.cos(rootAngle), 0, Math.sin(rootAngle));
  const across = new THREE.Vector3(-forward.z, 0, forward.x);
  const height = rng.range(0.56, 0.79);
  const reach = rng.range(0.32, 0.46);
  const crown = new THREE.Vector3(0, height, 0).addScaledVector(forward, rng.range(0.10, 0.22));
  const stemCurve = t => crown.clone().multiplyScalar(t).addScaledVector(forward, -0.12 * Math.sin(t * Math.PI));
  mesh.surface(8, 6, (t, u) => {
    const p = stemCurve(t);
    const a = TAU * u, width = 0.0048 * (1 - 0.59 * t);
    p.x += Math.cos(a) * width;
    p.z += Math.sin(a) * width;
    return {...p, color: stemColor.clone().lerp(tipColor, t)};
  });

  // Bracken's triangular blade starts high on a bare stalk. The lowest
  // pair of pinnae is disproportionately long and each pinna divides again.
  const rachis = t => crown.clone().addScaledVector(forward, t * reach)
    .addScaledVector(across, 0.029 * t * t)
    .add(new THREE.Vector3(0, 0.21 * t - 0.24 * t * t, 0));
  for (let i = 0; i < 5; i++) {
    const start = rachis(i / 5), end = rachis((i + 1) / 5).sub(start);
    const radius = 0.0028 * (1 - i * 0.14);
    tube(mesh, start, end.clone().normalize(), end.length(), [radius, radius * 0.82], stemColor, tipColor, 5);
  }
  const sections = [
    [0.015, 0.39, 9], [0.22, 0.26, 7], [0.39, 0.19, 6], [0.54, 0.135, 5],
    [0.67, 0.094, 4], [0.79, 0.062, 3], [0.90, 0.034, 2],
  ];
  for (const [location, scale, count] of sections) {
    for (const side of [-1, 1]) {
      const start = rachis(location + (side > 0 ? 0.022 : 0));
      const width = scale * rng.range(0.83, 1.13);
      const tilt = rng.range(-0.30, 0.28);
      const direction = across.clone().multiplyScalar(side).addScaledVector(forward, 0.27 + location * 0.63).normalize();
      const wing = new THREE.Vector3(-direction.z, 0, direction.x);
      const branch = t => start.clone().addScaledVector(direction, width * t)
        .addScaledVector(forward, width * t * t * 0.17)
        .add(new THREE.Vector3(0, width * t * (tilt - 0.37 * t), 0));
      const radius = 0.0014 * (0.48 + width * 1.32);
      for (let k = 0; k < 4; k++) {
        const joint = branch(k / 4), segment = branch((k + 1) / 4).sub(joint);
        tube(mesh, joint, segment.clone().normalize(), segment.length(),
          [radius * (1 - 0.20 * k), radius * (0.80 - 0.20 * k)], stemColor, tipColor, 4);
      }

      const tint = baseColor.clone().lerp(tipColor, rng.range(0.02, 0.70));
      const leafRng = new Rng(rng.int(1, 0x7fffffff));
      const divisions = detail ? count : Math.max(2, Math.round(count * 0.60));
      for (let j = 0; j < divisions; j++) for (const edge of [-1, 1]) {
        const t = (j + (edge > 0 ? 0.63 : 0.38)) / divisions;
        const from = branch(t);
        const shoot = wing.clone().multiplyScalar(edge).addScaledVector(direction, 0.28 + t * 0.65).normalize();
        const margin = new THREE.Vector3(-shoot.z, 0, shoot.x);
        const length = width * (0.13 + 0.20 * Math.sin(Math.PI * (0.2 + 0.8 * t))) * leafRng.range(0.89, 1.15);
        const halfWidth = Math.min(length * 0.34, width / divisions * 0.49);
        const bend = leafRng.range(-0.20, 0.30), notch = leafRng.range(0, TAU);
        mesh.surface(detail ? 6 : 4, detail ? 3 : 2, (s, u) => {
          const cross = u * 2 - 1;
          const lobe = 0.82 + 0.18 * Math.cos(s * TAU * 3.3 + notch);
          const span = halfWidth * lobe * Math.pow(Math.sin(Math.PI * s), 0.66);
          const p = from.clone().addScaledVector(shoot, s * length)
            .addScaledVector(margin, cross * span);
          p.y += length * s * (bend - 0.27 * s) + span * (0.30 - Math.abs(cross) * 0.51);
          const color = tint.clone().lerp(edgeColor, 0.12 + 0.23 * Math.abs(cross))
            .multiplyScalar(0.83 + 0.22 * s);
          return {...p, color};
        });
      }
    }
  }
  leaf(mesh, rachis(0.91), rootAngle, 0.071, 0.010, 0.02, 0.08);
  return mesh.finish();
}

export function woodSedgeGeometry() {
  const mesh = meshWriter(), rng = new Rng(8132);
  const color = new THREE.Color('#78863e');
  for (let i = 0; i < 23; i++) {
    const angle = i * 2.39996 + rng.range(-0.45, 0.45);
    const dx = Math.cos(angle), dz = Math.sin(angle);
    const reach = rng.range(0.06, 0.38), height = rng.range(0.25, 0.55);
    const width = rng.range(0.004, 0.011), root = rng.range(0.012, 0.079);
    const arch = rng.range(0.0, 0.74), tint = rng.range(0.63, 1.17);
    mesh.surface(8, 3, (t, u) => {
      const across = u * 2 - 1;
      const w = width * (0.41 + Math.sin(t * Math.PI) * 0.59) * (1 - t);
      const r = root + reach * t * t;
      return {
        x: dx * r - dz * across * w,
        y: height * t * (1 - t * arch) + (1 - Math.abs(across)) * w * 0.44,
        z: dz * r + dx * across * w,
        color: color.clone().multiplyScalar(tint * (0.68 + 0.41 * t + 0.08 * (1 - Math.abs(across)))),
      };
    });
  }
  return mesh.finish();
}

export function woodlandGrassGeometry(variant = 0, detailed = true) {
  const mesh = meshWriter(), rng = new Rng(9132 + variant * 1807);
  const leafColor = new THREE.Color(['#607a3b', '#647945', '#547247'][variant]), seedColor = new THREE.Color('#93845b');
  const count = detailed ? 21 : 9;
  for (let i = 0; i < count; i++) {
    // The crown is a few millimetres wide. Blades only fan out above the bark line.
    const rootX = rng.range(0, 0.002), rootZ = rng.range(-0.0035, 0.0035);
    const az = rng.range(-1.44, 1.44), dx = Math.cos(az), dz = Math.sin(az);
    const height = (i < count * 0.28 ? rng.range(0.21, 0.45) : rng.range(0.52, 1.02)) * [0.98, 0.75, 0.92][variant];
    const reach = rng.range(0.12, 0.49) * [1.0, 1.21, 0.67][variant], droop = rng.range(0.12, 0.51);
    const width = rng.range(0.006, 0.013), tint = rng.range(0.58, 1.29);
    mesh.surface(detailed ? 7 : 5, detailed ? 3 : 2, (t, u) => {
      const across = u * 2 - 1;
      const w = width * (0.30 + 0.70 * Math.sin(Math.PI * t)) * (1 - t);
      const run = reach * t * t;
      return {
        x: rootX + dx * run - dz * across * w,
        y: height * t * (1 - droop * t) + (1 - Math.abs(across)) * w * 0.55,
        z: rootZ + dz * run + dx * across * w,
        color: leafColor.clone().multiplyScalar(tint * (0.58 + 0.51 * t + 0.09 * (1 - Math.abs(across)))),
      };
    });
  }
  if (!detailed || variant === 1) return mesh.finish();
  const az = rng.range(-1.3, 1.3);
  const tip = stalk(mesh, 0.002, 0, rng.range(0.83, 0.98), rng.range(0.12, 0.23), az, 0.0015)(1);
  tube(mesh, tip, new THREE.Vector3(0, 1, 0), 0.083, [0.001, 0.0007, 0.0], STEM, seedColor, 5);
  for (let i = 0; i < 5; i++) {
    const angle = az + i * 2.39996;
    const axis = new THREE.Vector3(Math.cos(angle) * 0.67, 0.68, Math.sin(angle) * 0.67).normalize();
    const base = tip.clone().add(new THREE.Vector3(0, 0.016 * i, 0));
    const length = rng.range(0.02, 0.053) * (1 - 0.10 * i);
    tube(mesh, base, axis, length, [0.0012, 0.0007], STEM, seedColor, 4);
    const end = base.addScaledVector(axis, length);
    tube(mesh, end, axis, 0.014, [0.0015, 0.0028, 0.0016, 0.0], seedColor, seedColor, 4);
  }
  return mesh.finish();
}

export function woodSorrelGeometry(variant = 0, detailed = true) {
  const mesh = meshWriter(true), rng = new Rng(19041 + 619 * variant);
  const dark = new THREE.Color('#396340'), light = new THREE.Color('#638641');
  const count = detailed ? rng.int(7, 12) : 5;
  for (let i = 0; i < count; i++) {
    const angle = i * 2.39996, r = rng.range(0.017, 0.15);
    const height = rng.range(0.044, 0.17);
    const at = stalk(mesh, Math.cos(angle) * r, Math.sin(angle) * r, height, rng.range(0.018, 0.119), angle, 0.0009)(1);
    const tint = rng.range(0.78, 1.09);
    const color = dark.clone().lerp(light, rng.next());
    for (let j = 0; j < 3; j++) {
      const az = angle + j * TAU / 3 + rng.range(-0.18, 0.18);
      const dx = Math.cos(az), dz = Math.sin(az), len = rng.range(0.026, 0.056);
      const slope = rng.range(-0.72, 0.50), roll = rng.range(-0.41, 0.41);
      const cup = rng.range(0.07, 0.25);
      mesh.surface(detailed ? 6 : 4, detailed ? 7 : 5, (t, u) => {
        const side = u * 2 - 1;
        const width = len * 0.61 * Math.pow(Math.sin(t * Math.PI * 0.78), 0.77);
        const notch = 0.26 * (1 - Math.abs(side)) ** 2 + 0.16 * side ** 4;
        const run = len * (t - notch * t ** 4);
        const across = side * width;
        const curl = len * Math.sin(t * Math.PI) * cup - 0.30 * Math.abs(across) + roll * across;
        return {x: at.x + dx * run - dz * across, z: at.z + dz * run + dx * across,
          y: at.y + slope * run + curl,
          color: color.clone().multiplyScalar(tint * (0.77 + 0.19 * t + 0.12 * (1 - Math.abs(side))))};
      }, true);
    }
  }
  return mesh.finish();
}

// Lobed juvenile ivy leaves along low, spreading shoots.
const IVY_PROFILE = [
  [0.98, 0], [0.58, 0.17], [0.47, 0.34], [0.40, 0.67], [0.17, 0.73], [-0.04, 0.52],
  [-0.27, 0.55], [-0.46, 0.35], [-0.36, 0.10], [-0.44, 0.01],
  [-0.39, -0.17], [-0.43, -0.37], [-0.25, -0.61], [-0.02, -0.53],
  [0.19, -0.68], [0.40, -0.63], [0.48, -0.35], [0.65, -0.18],
];
const IVY_OUTLINE = new THREE.CatmullRomCurve3(IVY_PROFILE.map(([x,z]) => new THREE.Vector3(x, 0, z)), true);
const IVY_GREEN = new THREE.Color('#3e5e31'), IVY_VEIN = new THREE.Color('#7d9361');

function ivyLeaf(mesh, at, az, len, pitch, roll, tint, climbing = false) {
  const dx = Math.cos(az), dz = Math.sin(az);
  mesh.surface(6, 35, (t, u) => {
    const edge = IVY_OUTLINE.getPoint(u);
    const run = edge.x * t * len;
    const side = edge.z * t * len * (0.91 + 0.09 * tint);
    const up = pitch * run + roll * side + len * (0.082 + 0.18 * Math.sin(t * Math.PI) - 0.14 * t ** 3);
    const along = dz * (run + len * 0.38) + dx * side;
    const angle = Math.atan2(edge.z, edge.x + 0.42);
    const veins = (1 - Math.min(1, Math.abs(Math.sin(angle * 3.7 + 0.09 * t)) * 9)) * 0.52;
    const midrib = 1 - Math.min(1, Math.abs(side) / (0.004 + 0.005 * (1 - t)));
    const mottling = 0.92 + 0.059 * Math.sin(u * 35 + t * 28) + 0.054 * Math.sin(u * 79 - t * 16);
    return {
      x: at.x + dx * (run + len * 0.38) - dz * side,
      y: at.y + (climbing ? along : up),
      z: at.z + (climbing ? up : along),
      color: IVY_GREEN.clone().lerp(IVY_VEIN, (midrib * 0.38 + veins * 0.29) * (1 - t * 0.42))
        .multiplyScalar(tint * mottling),
    };
  });
}

export function ivyGeometry() {
  const mesh = meshWriter(), rng = new Rng(7339);
  for (let shoot = 0; shoot < 3; shoot++) {
    const angle = (shoot - 1) * 0.89 + rng.range(-0.16, 0.16);
    const xDir = Math.cos(angle), zDir = Math.sin(angle);
    const length = rng.range(0.43, 0.69), rise = rng.range(0.055, 0.16);
    const stem = t => new THREE.Vector3(xDir * t * length, 0.022 + rise * Math.sin(Math.PI * t * 0.91), zDir * t * length);
    mesh.surface(9, 5, (t, u) => {
      const p = stem(t), phase = u * TAU, r = 0.0024 * (1 - 0.58 * t);
      return {x: p.x - zDir * Math.cos(phase) * r, y: p.y + Math.sin(phase) * r, z: p.z + xDir * Math.cos(phase) * r, color: STEM};
    });
    for (let i = 0; i < 6; i++) {
      const at = stem(0.08 + i * 0.166);
      const az = angle + (i % 2 === 0 ? 1 : -1) * rng.range(0.66, 1.46);
      const len = rng.range(0.070, 0.111), pitch = rng.range(-0.10, 0.84), roll = rng.range(-0.49, 0.49);
      ivyLeaf(mesh, at, az, len, pitch, roll, rng.range(0.77, 1.27));
    }
  }
  return mesh.finish();
}

export const IVY_SEGMENT_LENGTH = 0.20;

export function ivyVineGeometry() {
  const mesh = meshWriter(), rng = new Rng(6129);
  const stem = new THREE.Color('#65573a'), tip = new THREE.Color('#58713a');
  tube(mesh, new THREE.Vector3(), new THREE.Vector3(0, 1, 0), IVY_SEGMENT_LENGTH, [0.0055, 0.0047], stem, tip, 6);
  for (let i = 0; i < 4; i++) {
    const at = new THREE.Vector3(0, 0.018 + 0.049 * i, 0);
    const angle = Math.PI / 2 + (i % 2 ? 1 : -1) * rng.range(0.58, 1.71);
    const axis = new THREE.Vector3(Math.cos(angle), Math.sin(angle) * 0.74, rng.range(0.13, 0.37)).normalize();
    const length = rng.range(0.022, 0.062);
    tube(mesh, at, axis, length, [0.0019, 0.0013], stem, tip, 5);
    const leaf = at.clone().addScaledVector(axis, length);
    ivyLeaf(mesh, leaf, angle, rng.range(0.078, 0.118), rng.range(-0.16, 0.38), rng.range(-0.52, 0.52),
      rng.range(0.72, 1.16), true);
  }
  return mesh.finish();
}

export function fernCanopyGeometry(variant) {
  const mesh = meshWriter(true), rng = new Rng(6934 + variant * 719);
  const dark = new THREE.Color('#2d4a2b'), light = new THREE.Color('#63864a');
  const rachisColor = new THREE.Color('#655432');
  const count = rng.int(7, 10), start = rng.range(0, TAU);
  for (let j = 0; j < count; j++) {
    const angle = start + j * 2.39996 + rng.range(-0.37, 0.39);
    const dx = Math.cos(angle), dz = Math.sin(angle);
    const young = j < 2;
    const length = rng.range(0.42, 0.79), up = rng.range(0.25, 0.55);
    const arc = young ? rng.range(0.46, 0.61) : rng.range(0.67, 1.0), bow = rng.range(-0.17, 0.17);
    const retrace = t => new THREE.Vector3(
      dx * length * t - dz * bow * t ** 2,
      0.021 + up * Math.sin(t * Math.PI * arc) + 0.084 * t,
      dz * length * t + dx * bow * t ** 2,
    );
    for (let i = 0; i < 6; i++) {
      const at = retrace(i / 6), segment = retrace((i + 1) / 6).sub(at);
      const width = 0.0028 * (1 - i * 0.13);
      tube(mesh, at, segment.clone().normalize(), segment.length(), [width, width * 0.83], rachisColor, light, 4);
    }
    const pinnae = rng.int(12, 17);
    for (let i = 0; i < pinnae; i++) for (const side of [-1, 1]) {
      const q = (i + (side > 0 ? 0.57 : 0.10)) / pinnae, t = 0.19 + 0.79 * q;
      const from = retrace(t);
      const across = angle + side * (1.04 - 0.58 * q) + rng.range(-0.11, 0.11);
      const nx = Math.cos(across), nz = Math.sin(across);
      const span = length * (0.024 + 0.245 * Math.sin(Math.PI * q ** 0.77)) * rng.range(0.81, 1.18);
      const width = span * rng.range(0.126, 0.183);
      const curl = rng.range(-0.41, 0.32), age = rng.range(0.00, 0.84), listed = rng.range(-0.48, 0.48);
      const serrations = q > 0.72 ? 4 : 6;
      mesh.surface(serrations * 2 + 1, 3, (s, u) => {
        const edge = u * 2 - 1;
        const lobe = (1 - Math.cos(s * TAU * serrations)) * 0.5;
        const divided = 0.29 + 0.71 * lobe;
        const w = width * Math.sin(Math.PI * s ** 0.79) ** 0.71 * divided;
        const rib = width * 0.32 * Math.sin(s * Math.PI) * (1 - Math.abs(edge));
        const r = s * span + Math.abs(edge) * w * 0.48;
        return {x: from.x + nx * r - nz * edge * w,
          y: from.y + r * (curl - s * 0.33) + rib + listed * edge * w - lobe * Math.abs(edge) * w * 0.39,
          z: from.z + nz * r + nx * edge * w,
          color: dark.clone().lerp(light, age * 0.65 + s * 0.16)
            .multiplyScalar(0.89 + 0.12 * s + (u === 0.5 ? 0.11 : 0))};
      }, true);
    }
  }
  return mesh.finish();
}

export function fungusGeometry(kind) {
  const mesh = meshWriter();
  const rng = new Rng(1731 + kind * 418);
  const palettes = [
    ['#806147', '#4e3428', '#b9a382', '#dfc6a1'],
    ['#bdab91', '#a08874', '#745342', '#d3c3a5'],
    ['#b34930', '#7f271b', '#d1c6ac', '#e1d3b7'],
  ];
  const [cap, rim, gills, stipe] = palettes[kind].map(hex => new THREE.Color(hex));
  const count = kind === 0 ? 2 : kind === 1 ? 3 : 1;
  for (let j = 0; j < count; j++) {
    const size = j === 0 ? 1 : rng.range(0.41, 0.72);
    const x = j ? rng.range(-0.092, 0.087) : 0, z = j ? rng.range(-0.08, 0.055) : 0;
    const height = (kind === 0 ? 0.084 : kind === 1 ? 0.054 : 0.115) * size;
    const width = (kind === 0 ? 0.076 : kind === 1 ? 0.047 : 0.081) * size;
    const stalkWidth = width * (kind === 0 ? 0.29 : 0.15);
    const lean = rng.range(-0.26, 0.31);
    mesh.surface(9, 13, (t, u) => {
      const angle = TAU * u;
      const swell = kind === 0 ? 1.10 - t * 0.38 : 0.62 + 0.38 * Math.exp(-t * 8.0);
      const radius = stalkWidth * swell * (0.87 + 0.14 * Math.sin(angle * 3.0 + t * 9.0));
      const center = x + t * height * lean;
      const fibres = 0.79 + 0.22 * Math.cos(angle * 11 + t * 3) ** 2;
      return {x: center + Math.cos(angle) * radius, y: t * height, z: z + Math.sin(angle) * radius,
        color: stipe.clone().multiplyScalar(fibres * (0.70 + 0.28 * t))};
    });
    const centre = new THREE.Vector3(x + height * lean, height, z);
    const spots = Array.from({length: kind === 2 ? 18 : 0}, () => {
      const a = rng.range(0, TAU), r = Math.sqrt(rng.next()) * 0.92;
      return [Math.cos(a) * r, Math.sin(a) * r, rng.range(0.034, 0.092)];
    });
    const shape = (r, angle) => {
      const wide = width * (1 + 0.073 * Math.sin(angle * 2 + 0.43) + 0.051 * Math.sin(angle * 5.0 - 0.61));
      const dome = kind === 0 ? 0.72 : kind === 1 ? 0.43 : 0.58;
      return {wide, rise: (Math.max(0, 1 - r * r) ** (kind === 0 ? 0.62 : 0.91)) * dome * width
        + r ** 3 * Math.sin(angle * 5.0 + 1.7) * width * 0.071};
    };
    mesh.surface(14, 73, (r, u) => {
      const az = u * TAU;
      const cast = shape(r, az), dx = Math.cos(az) * r, dz = Math.sin(az) * r;
      let crust = 0;
      for (const [sx, sz, fr] of spots) {
        const d = Math.hypot(dx - sx, dz - sz);
        crust = Math.max(crust, 1 - THREE.MathUtils.smoothstep(d, fr * 0.44, fr * 1.09));
      }
      const grain = 0.92 + 0.08 * Math.sin(az * 11 + r * 8.6) + 0.065 * Math.sin(az * 17 - r * 21);
      const pigment = cap.clone().lerp(rim, r ** 2 * 0.72).multiplyScalar(grain).lerp(stipe, crust * 0.94);
      return {x: centre.x + dx * cast.wide, y: centre.y + cast.rise + width * crust * 0.042, z: centre.z + dz * cast.wide, color: pigment};
    });
    mesh.surface(6, 97, (t, u) => {
      const az = TAU * u, r = THREE.MathUtils.lerp(0.12, 1, t);
      const wide = shape(r, az).wide;
      const blade = kind === 0 ? Math.sin(az * 21 + r * 23) * Math.sin(az * 16 + r * 29) : Math.cos(az * 47.0) ** 10;
      const fluting = width * (kind === 0 ? 0.008 : 0.026) * blade;
      return {x: centre.x + Math.cos(az) * r * wide,
        y: height - width * 0.10 * Math.sin(t * Math.PI) + fluting * Math.sin(t * Math.PI),
        z: centre.z + Math.sin(az) * r * wide, color: gills.clone().multiplyScalar(0.61 + 0.32 * t + 0.16 * blade)};
    });
    if (kind === 2) tube(mesh, new THREE.Vector3(x + height * lean * 0.68, height * 0.68, z),
      new THREE.Vector3(0, 1, 0), 0.006 * size, [stalkWidth * 1.62, stalkWidth * 1.06], gills, stipe, 14);
  }
  return mesh.finish();
}

export function lilyPadGeometry(variant, blossom = false, distant = false) {
  const mesh = meshWriter(), rng = new Rng(3921 + variant * 613);
  const lo = new THREE.Color('#344f26'), hi = new THREE.Color('#627742'), rib = new THREE.Color('#84925b');
  const turn = rng.range(-0.28, 0.21), radius = rng.range(0.18, 0.258);
  const notch = rng.range(0.17, 0.42);
  mesh.surface(distant ? 4 : 9, distant ? 23 : 50, (r, u) => {
    const angle = notch + u * (TAU - 2 * notch);
    const waviness = Math.sin(angle * 3 + turn) * 0.08 + Math.sin(angle * 11 - turn) * 0.027;
    const reach = radius * r * (1 + waviness);
    const angleFold = (1 - Math.cos(angle - turn * 3)) * 0.015;
    const lip = (angleFold + 0.009 * Math.sin(angle * 7)) * r ** 4;
    const edge = Math.max(0.0, 1 - r * 1.02);
    const vein = Math.pow(1 - Math.abs(Math.sin(angle * 10.65 + r * 0.41)), 9) * Math.sin(r * Math.PI);
    const leaf = lo.clone().lerp(hi, 0.45 + 0.25 * Math.cos(angle * 2 + r * 5))
      .lerp(rib, Math.min(0.40, 0.26 * vein + edge * 0.24));
    return {x: Math.cos(angle) * reach, y: lip - 0.007 * Math.sin(r * Math.PI) + vein * 0.0019,
      z: Math.sin(angle) * reach * (0.86 + variant * 0.027), color: leaf};
  });
  if (blossom) {
    const at = new THREE.Vector3(-radius * 0.52, 0.061, radius * 0.41);
    tube(mesh, new THREE.Vector3(at.x, -0.035, at.z), new THREE.Vector3(0, 1, 0), 0.10,
      [0.0084, 0.0065], lo, hi, 8);
    for (const [i, rad] of [0.084, 0.062, 0.041].entries()) {
      openBloom(mesh, at.clone().setY(at.y + i * 0.009),
        {count: 8 - i, radius: rad, width: rad * 0.235, cup: 0.016 + i * 0.005,
          color: i === 0 ? '#e7d9d8' : '#fff1d9', base: '#ddc3a1', centre: '#bc8f3d'},
        i * 0.36, 1, rng);
    }
  }
  return mesh.finish();
}
