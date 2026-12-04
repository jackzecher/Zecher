import * as THREE from 'three';
import {lerp, Rng} from '../core/random.js';

const TAU = Math.PI * 2;

export function birdGeometry() {
  const positions = [], section = [], shades = [], indices = [];
  const rng = new Rng(62518);

  const surface = (rows, columns, wing, point) => {
    const base = positions.length / 3;
    for (let j = 0; j < rows; j++) for (let i = 0; i < columns; i++) {
      const [x, y, z, shade, kind = 0, vein = 0] = point(j / (rows - 1), i / (columns - 1));
      positions.push(x, y, z);
      section.push(wing);
      shades.push(shade, kind, vein);
    }
    for (let j = 0; j < rows - 1; j++) for (let i = 0; i < columns - 1; i++) {
      const a = base + j * columns + i, b = a + columns;
      if (wing < 0) indices.push(a, b, a + 1, a + 1, b, b + 1);
      else indices.push(a, a + 1, b, a + 1, b + 1, b);
    }
  };

  // Cross-sections blend the chest, shoulders, throat, and head into one
  // feathered outline. The separate upper and lower beak taper to a point.
  const core = new THREE.CatmullRomCurve3([
    [-0.40, -0.004, 0.004], [-0.29, -0.031, 0.082], [-0.14, -0.037, 0.126],
    [0.016, -0.033, 0.145], [0.151, -0.015, 0.111], [0.228, 0.019, 0.080],
    [0.294, 0.041, 0.088], [0.367, 0.039, 0.077], [0.425, 0.030, 0.051], [0.450, 0.021, 0.02],
  ].map(p => new THREE.Vector3(...p)));
  surface(30, 25, 0, (t, u) => {
    const c = core.getPoint(t), angle = u * TAU;
    const width = c.z * (c.x >= 0.24 ? 0.80 : 1.12);
    const feather = 1 + 0.014 * Math.sin(angle * 15 + t * 19);
    const y = Math.sin(angle);
    return [Math.cos(angle) * width * feather, c.y + y * c.z * feather, c.x,
      0.53 + y * 0.43 + 0.036 * Math.sin(angle * 11 + t * 41)];
  });
  for (const upper of [-1, 1]) {
    surface(10, 17, 0, (t, u) => {
      const angle = u * TAU, width = lerp(0.047, 0.002, t ** 0.93);
      const y = Math.sin(angle) * width * (upper > 0 ? 0.70 : 0.29);
      return [Math.cos(angle) * width, 0.015 + upper * 0.012 * (1 - t) + y - 0.024 * t ** 2,
        0.38 + 0.195 * t, 0.60, 1];
    });
  }
  for (const side of [-1, 1]) {
    surface(8, 13, 0, (t, u) => {
      const latitude = t * Math.PI, az = u * TAU;
      return [side * (0.069 + 0.014 * Math.cos(az) * Math.sin(latitude)),
        0.065 + 0.017 * Math.cos(latitude), 0.345 + 0.019 * Math.sin(az) * Math.sin(latitude), 0.5, 2];
    });
    for (let toe = -1; toe <= 1; toe++) {
      surface(5, 6, 0, (t, u) => {
        const radius = 0.009 * (1 - 0.81 * t), a = u * TAU;
        return [side * 0.065 + toe * 0.019 * t + Math.cos(a) * radius,
          -0.107 - 0.038 * t + Math.sin(a) * radius, -0.182 - t * 0.19, 0.60, 1];
      });
    }
  }

  const feather = (side, wing, start, tip, width, tone) => {
    const [x0, y0, z0] = start, [x1, y1, z1] = tip;
    const dx = x1 - x0, dz = z1 - z0, length = Math.hypot(dx, dz);
    surface(8, 5, wing ? side : 0, (t, u) => {
      const v = u * 2 - 1;
      const outline = Math.sin(Math.PI * t ** 0.70) ** 0.58 * width * (1 - 0.36 * Math.max(0, v));
      const edge = v * outline;
      const roll = width * Math.sin(t * Math.PI) * (0.24 - 0.27 * v * v);
      return [side * (lerp(x0, x1, t) + dz / length * edge), lerp(y0, y1, t) + roll,
        lerp(z0, z1, t) - dx / length * edge, tone * (0.89 + 0.14 * t), 3, (1 - Math.abs(v)) ** 5];
    });
  };

  for (const side of [-1, 1]) {
    // Cambered coverts give the wing a rounded shoulder and solid leading edge.
    surface(16, 18, side, (t, u) => {
      const x = lerp(0.075, 0.805, t), angle = u * TAU;
      const centre = lerp(-0.025, -0.104, t ** 1.48);
      const chord = lerp(0.219, 0.089, t) * (1 + 0.12 * Math.sin(Math.PI * t));
      const camber = 0.076 * (1 - t) ** 1.07 + 0.008;
      return [x * side, lerp(0.036, 0.022, t) + Math.sin(angle) * camber,
        centre + Math.cos(angle) * chord, 0.64 + 0.22 * Math.sin(angle)];
    });
    for (let j = 0; j < 10; j++) {
      const t = j / 9;
      feather(side, true, [0.092 + t * 0.51, 0.022, 0.028 - t * 0.11],
        [0.13 + t * 0.60, -0.015 + 0.021 * t, -0.354 - t * 0.082],
        0.071 - 0.020 * t, rng.range(0.60, 0.84));
      feather(side, true, [0.098 + t * 0.48, 0.063 - 0.024 * t, 0.10 - 0.14 * t],
        [0.17 + t * 0.54, 0.044 - 0.027 * t, -0.178 - 0.061 * t],
        0.054 - 0.018 * t, rng.range(0.66, 0.93));
    }
    for (let j = 0; j < 8; j++) {
      const t = j / 7;
      feather(side, true, [0.494 + 0.27 * t, 0.024 - 0.008 * t, -0.123 + 0.083 * t],
        [0.69 + 0.43 * t, -0.018 + 0.044 * t, -0.437 + 0.372 * t ** 1.23],
        0.054 - 0.018 * t, rng.range(0.70, 0.93));
    }
    for (let j = 0; j < 6; j++) {
      const t = j / 5;
      feather(side, false, [0.008 + 0.045 * t, 0.008, -0.25],
        [0.021 + 0.156 * t, -0.021 - t * 0.012, -0.805 + t * 0.104], 0.04, rng.range(0.71, 0.88));
    }
  }
  const mesh = new THREE.BufferGeometry();
  mesh.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  mesh.setAttribute('aWing', new THREE.Float32BufferAttribute(section, 1));
  mesh.setAttribute('aShade', new THREE.Float32BufferAttribute(shades, 3));
  mesh.setIndex(indices);
  mesh.computeVertexNormals();
  mesh.computeBoundingSphere();
  return mesh;
}
