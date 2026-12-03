import * as THREE from 'three';

const V3 = THREE.Vector3;
const TAU = Math.PI * 2;

// Coordinates in the wing plane, measured outward from the thorax.
const BUTTERFLY = [
  [[0.065, 0.151], [0.43, 0.39], [0.78, 0.53], [1.02, 0.43], [1.07, 0.24],
    [0.98, 0.001], [0.77, -0.19], [0.48, -0.22], [0.22, -0.13], [0.066, 0.026]],
  [[0.064, 0.04], [0.40, 0.015], [0.61, -0.092], [0.80, -0.24], [0.81, -0.403],
    [0.66, -0.526], [0.46, -0.58], [0.25, -0.53], [0.113, -0.35], [0.066, -0.132]],
];
const DRAGONFLY = [
  [[0.065, 0.111], [0.29, 0.221], [0.63, 0.217], [0.89, 0.157], [1.01, 0.112], [1.05, 0.047],
    [0.92, -0.001], [0.58, -0.037], [0.28, -0.004], [0.065, 0.059]],
  [[0.065, 0.025], [0.28, 0.046], [0.54, -0.003], [0.84, -0.058], [1.011, -0.120], [1.019, -0.181],
    [0.84, -0.208], [0.46, -0.203], [0.23, -0.156], [0.065, -0.029]],
];

export function insectGeometry(dragonfly) {
  const positions = [], markings = [], parts = [], indices = [];
  const surface = (rows, columns, kind, orientation, point) => {
    const base = positions.length / 3;
    for (let j = 0; j < rows; j++) for (let i = 0; i < columns; i++) {
      const [x, y, z, u, v] = point(j / (rows - 1), i / (columns - 1));
      positions.push(x, y, z);
      markings.push(u, v);
      parts.push(kind, orientation);
    }
    for (let j = 0; j < rows - 1; j++) for (let i = 0; i < columns - 1; i++) {
      const a = base + j * columns + i, b = a + columns;
      if (orientation < 0) indices.push(a, b, a + 1, a + 1, b, b + 1);
      else indices.push(a, a + 1, b, a + 1, b + 1, b);
    }
  };
  const egg = (x, y, z, rx, ry, rz, kind = 0) => surface(9, 12, kind, 0, (t, u) => {
    const latitude = t * Math.PI, phi = u * TAU;
    return [x + rx * Math.cos(phi) * Math.sin(latitude), y + ry * Math.sin(phi) * Math.sin(latitude),
      z - rz * Math.cos(latitude), t, u];
  });
  const tube = (a, b, radius, tip = 0.39) => {
    const axis = new V3().fromArray(b).sub(new V3().fromArray(a));
    const reference = Math.abs(axis.z) < axis.length() * 0.86 ? new V3(0, 0, 1) : new V3(0, 1, 0);
    const side = new V3().crossVectors(axis, reference).normalize(), up = new V3().crossVectors(axis, side).normalize();
    surface(4, 6, 0, 0, (t, u) => {
      const w = radius * (1 - t * (1 - tip)), angle = u * TAU;
      const p = new V3().fromArray(a).addScaledVector(axis, t)
        .addScaledVector(side, Math.cos(angle) * w).addScaledVector(up, Math.sin(angle) * w);
      return [p.x, p.y, p.z, t, u];
    });
  };
  egg(0, 0.007, 0.035, dragonfly ? 0.123 : 0.101, 0.098, dragonfly ? 0.159 : 0.126);
  egg(0, 0.051, dragonfly ? 0.215 : 0.196, dragonfly ? 0.087 : 0.074, 0.059, 0.060);
  const segments = dragonfly ? 10 : 7;
  for (let i = 0; i < segments; i++) {
    const t = i / (segments - 1);
    const taper = (dragonfly ? 0.073 : 0.080) * (1 - 0.62 * t ** 1.19);
    egg(0, -0.005 - 0.046 * t ** 1.38, -0.090 - t * (dragonfly ? 0.99 : 0.43),
      taper, taper * 0.79, dragonfly ? 0.064 : 0.055, 3);
  }
  for (const side of [-1, 1]) {
    if (dragonfly) {
      egg(side * 0.064, 0.078, 0.219, 0.067, 0.069, 0.063, 2);
    } else {
      egg(side * 0.057, 0.050, 0.213, 0.031, 0.033, 0.033, 2);
      const joint = [side * 0.127, 0.184, 0.387], tip = [side * 0.196, 0.256, 0.562];
      tube([side * 0.048, 0.086, 0.235], joint, 0.009, 0.73);
      tube(joint, tip, 0.006, 0.72);
      egg(...tip, 0.012, 0.016, 0.012, 0);
    }
    for (let i = 0; i < 3; i++) {
      const z = 0.110 - i * 0.11;
      const bend = [side * (0.129 + i * 0.009), -0.151, z - 0.036 * (i + 1)];
      const tip = [side * (0.176 + i * 0.014), -0.175 - 0.006 * i, z - 0.14];
      tube([side * 0.044, -0.046, z], bend, 0.011, 0.56);
      tube(bend, tip, 0.006);
    }
  }
  const bodyEnd = indices.length;
  for (const side of [-1, 1]) for (let i = 0; i < 2; i++) {
    const points = (dragonfly ? DRAGONFLY : BUTTERFLY)[i];
    const shape = new THREE.CatmullRomCurve3(points.map(([x, z]) => new V3(x, 0, z)), true);
    const centre = new V3(0.46, 0.0, dragonfly ? 0.078 - i * 0.198 : 0.12 - i * 0.424);
    const axis = 0.12 - 0.18 * i;
    surface(7, 31, i + 4, side, (t, u) => {
      const p = centre.clone().lerp(shape.getPoint(u), Math.max(0.002, t));
      const span = p.x - 0.065;
      const roll = (p.z - axis) * (0.08 - 0.12 * span) + 0.12 * Math.sin(span * Math.PI * 0.95);
      const camb = (dragonfly ? 0.39 : 0.78) * roll + 0.012 * Math.sin(u * TAU * 7) * t ** 2;
      return [side * p.x, 0.031 + camb - i * 0.023, p.z, p.x, p.z];
    });
  }

  const mesh = new THREE.BufferGeometry();
  mesh.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  mesh.setAttribute('aMarking', new THREE.Float32BufferAttribute(markings, 2));
  mesh.setAttribute('aSegment', new THREE.Float32BufferAttribute(parts, 2));
  mesh.setIndex(indices);
  mesh.addGroup(0, bodyEnd, 0);
  mesh.addGroup(bodyEnd, indices.length - bodyEnd, 1);
  mesh.computeVertexNormals();
  mesh.computeBoundingSphere();
  return mesh;
}
