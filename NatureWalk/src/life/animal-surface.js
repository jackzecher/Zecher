import * as THREE from 'three';
import {smoothstep} from '../core/random.js';
import {scanGeometry} from '../render/tree-scan.js';
import {squirrelCoat} from './squirrel-coat.js';

const palettes = {
  roe: ['#865b43', '#59413a', '#ad876b', '#c5ac95', '#54433d', '#d4c5ae'],
  stag: ['#77523e', '#483630', '#a17b5c', '#a98b73', '#403332', '#c3af91'],
  fox: ['#af653e', '#7d4834', '#c17a4c', '#d5c7ae', '#352b2b', '#d5c9b0'],
  hare: ['#87755d', '#534a3d', '#9f8a6a', '#c2ae91', '#51483e', '#beb29a'],
  squirrel: ['#9b553a', '#773c31', '#c87a50', '#d7c5ac', '#513631', '#a46147'],
};

const deer = {spine: 0.71, belly: 0.60, neckY: 0.77, neckZ: 0.29, tailY: 0.77, tailZ: -0.41,
  frontZ: 0.232, backZ: -0.28, kneeY: [0.40, 0.28], kneeZ: [0.24, -0.34], eye: [0.054, 1.066, 0.486, 0.018], tip: 0.592};
const anatomy = {
  roe: {...deer, scale: 1},
  stag: {...deer, scale: 1.44},
  fox: {scale: 1, spine: 0.345, belly: 0.292, neckY: 0.36, neckZ: 0.233, tailY: 0.347, tailZ: -0.27,
    frontZ: 0.175, backZ: -0.207, kneeY: [0.185, 0.094], kneeZ: [0.174, -0.233], eye: [0.054, 0.453, 0.368, 0.017], tip: 0.512},
  hare: {scale: 1, spine: 0.211, belly: 0.161, neckY: 0.24, neckZ: 0.112, tailY: 0.237, tailZ: -0.25,
    frontZ: 0.11, backZ: -0.14, kneeY: [0.11, 0.075], kneeZ: [0.086, -0.19], eye: [0.049, 0.334, 0.213, 0.020], tip: 0.286},
  squirrel: {scale: 1, spine: 0.078, belly: 0.055, neckY: 0.093, neckZ: 0.056, tailY: 0.084, tailZ: -0.069,
    frontZ: 0.06, backZ: -0.038, kneeY: [0.034, 0.032], kneeZ: [0.078, -0.037], eye: [0.028, 0.126, 0.126, 0.013], tip: 0.165},
};
const eyeShade = new THREE.Color('#161619');
const eyeGlint = new THREE.Color('#62716e');
const horn = new THREE.Color('#a89574');

function coatColor(key, spec, p, palette, out) {
  const {y, z} = p, x = Math.abs(p.x);
  const [coat, upper, side, belly, foot, pale] = palette;
  const broadY = spec.spine * 0.37;
  const top = smoothstep(spec.spine * 1.03, spec.spine * 1.27, y) * (1 - smoothstep(spec.neckZ, spec.neckZ + 0.12, z));
  const flank = smoothstep(0.028, broadY * 0.69, x) * (1 - top) * (0.77 + 0.22 * Math.sin(z * 16 + y * 22));
  const underside = (1 - smoothstep(spec.belly * 0.85, spec.belly * 1.11, y)) * smoothstep(spec.spine * 0.46, spec.spine * 0.71, y);
  const feet = 1 - smoothstep(spec.spine * 0.15, spec.spine * 0.55, y);
  out.copy(coat).lerp(upper, top * 0.67).lerp(side, flank * 0.67).lerp(belly, underside * 0.88).lerp(foot, feet);
  if (key === 'roe' || key === 'stag') {
    const rump = smoothstep(0.33, 0.445, -z) * smoothstep(0.61, 0.73, y);
    const face = smoothstep(0.51, 0.61, z) * 0.65;
    out.lerp(pale, rump * 0.83).lerp(foot, face);
    out.lerp(upper, smoothstep(1.10, 1.18, y) * smoothstep(0.046, 0.095, x) * 0.69);
    if (key === 'stag') out.lerp(horn, smoothstep(1.15, 1.29, y) * (1 - smoothstep(0.55, 0.64, z)));
  } else if (key === 'fox') {
    const throat = smoothstep(0.18, 0.36, z) * (1 - smoothstep(0.389, 0.444, y)) * smoothstep(0.25, 0.31, y);
    const brushTip = smoothstep(0.655, 0.77, -z);
    const ear = smoothstep(0.476, 0.568, y) * smoothstep(0.045, 0.086, x);
    out.lerp(pale, Math.max(throat * 0.96, brushTip)).lerp(foot, ear * 0.87);
  } else if (key === 'hare') {
    out.lerp(foot, smoothstep(0.475, 0.54, y) * 0.94);
    out.lerp(pale, smoothstep(0.265, 0.321, -z) * (1 - smoothstep(0.25, 0.31, y)));
  } else {
    out.lerp(upper, smoothstep(0.15, 0.27, -z) * 0.42);
  }
  const [ex, ey, ez, radius] = spec.eye;
  const eye = Math.hypot((x - ex) * 1.25, (y - ey) * 1.31, z - ez) / radius;
  const shine = Math.hypot(x - ex * 1.17, y - (ey + radius * 0.32), z - (ez + radius * 0.28));
  out.lerp(eyeShade, 1 - smoothstep(0.57, 1.23, eye));
  if (eye < 0.78) out.lerp(eyeGlint, (1 - smoothstep(radius * 0.08, radius * 0.38, shine)) * 0.67);
  out.lerp(eyeShade, smoothstep(spec.tip - broadY * 0.10, spec.tip + broadY * 0.08, z) * 0.97);
}

export function animalSurface(key) {
  const spec = anatomy[key];
  const geometry = scanGeometry('animal-' + key, false, false);
  const positions = geometry.getAttribute('position');
  const colors = new Float32Array(positions.count * 3);
  const rigs = new Float32Array(positions.count * 4);
  const weights = new Float32Array(positions.count * 3);
  const p = new THREE.Vector3(), color = new THREE.Color();
  const palette = palettes[key].map(hex => new THREE.Color(hex));
  const scale = spec.scale;
  for (let i = 0; i < positions.count; i++) {
    p.fromBufferAttribute(positions, i);
    coatColor(key, spec, p, palette, color);
    const offset = i * 3;
    colors.set([color.r, color.g, color.b], offset);
    const fore = p.z > (spec.frontZ + spec.backZ) * 0.5;
    const knee = fore ? 0 : 1;
    const limb = (1 - smoothstep(spec.belly * 0.67, spec.spine * 1.06, p.y))
      * smoothstep(spec.spine * 0.05, spec.spine * 0.106, Math.abs(p.x))
      * (fore ? 1 - smoothstep(spec.frontZ + spec.spine * 0.06, spec.frontZ + spec.spine * 0.24, p.z)
        : smoothstep(spec.backZ - spec.spine * 0.22, spec.backZ - spec.spine * 0.08, p.z));
    const head = smoothstep(spec.neckZ - spec.spine * 0.10, spec.neckZ + spec.spine * 0.14, p.z)
      * smoothstep(spec.neckY - spec.spine * 0.30, spec.neckY + spec.spine * 0.12, p.y);
    const tail = 1 - smoothstep(spec.tailZ - spec.spine * 0.15, spec.tailZ + spec.spine * 0.04, p.z);
    const rigOffset = i * 4;
    if (head >= limb && head >= tail) {
      rigs.set([2, spec.neckY * scale, spec.neckZ * scale, 0], rigOffset);
      weights.set([head, 0, 0], offset);
    } else if (tail >= limb) {
      rigs.set([3, spec.tailY * scale, spec.tailZ * scale, 0], rigOffset);
      weights.set([tail, 0, 0], offset);
    } else {
      const index = (fore ? 0 : 2) + (p.x < 0 ? 0 : 1);
      rigs.set([1, spec.spine * scale, (fore ? spec.frontZ : spec.backZ) * scale, index], rigOffset);
      weights.set([limb, spec.kneeY[knee] * scale, spec.kneeZ[knee] * scale], offset);
    }
    positions.setXYZ(i, p.x * scale, p.y * scale, p.z * scale);
  }
  geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  geometry.setAttribute('aRig', new THREE.BufferAttribute(rigs, 4));
  geometry.setAttribute('aSkin', new THREE.BufferAttribute(weights, 3));
  geometry.computeBoundingBox();
  geometry.computeBoundingSphere();
  return key === 'squirrel' ? squirrelCoat(geometry) : geometry;
}
