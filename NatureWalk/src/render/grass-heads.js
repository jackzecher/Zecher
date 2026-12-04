import * as THREE from 'three';
import {Rng, clamp, smoothstep} from '../core/random.js';
import {patch, U} from './shared.js';

const TAU = Math.PI * 2;
const HEAD_RADIUS = 10;
const HEAD_CAPACITY = 384;

// Blade dimensions: height, half-width, lean, and taper. Each tier of the
// seed head gives its height, branch length, number of branches, and grains.
export const FORMS = [
  {name: 'fine fescue', shape: [0.16, 0.0012, 0.40, 0.62], tint: [0.76, 0.88, 1.18],
    chance: 0.51, culm: 0.37, head: 0.080, spread: 0.025, kernel: [0.007, 0.00135],
    color: '#967c62', layout: 'open', tiers: [[0.17, 0.66, 2, 3], [0.36, 0.84, 2, 3], [0.57, 0.60, 2, 2], [0.76, 0.30, 1, 2], [0.94, 0.12, 1, 1]]},
  {name: 'common bent', shape: [0.22, 0.0021, 0.50, 0.88], tint: [0.91, 1.03, 0.82],
    chance: 0.59, culm: 0.40, head: 0.097, spread: 0.063, kernel: [0.0043, 0.00112],
    color: '#ad7c88', layout: 'open', tiers: [[0.08, 0.55, 3, 3], [0.24, 1, 4, 3], [0.44, 0.85, 4, 3], [0.65, 0.48, 3, 3], [0.86, 0.23, 2, 2]]},
  {name: "dog's-tail", shape: [0.20, 0.0029, 0.29, 0.82], tint: [0.91, 0.99, 0.69],
    chance: 0.52, culm: 0.42, head: 0.105, spread: 0.009, kernel: [0.008, 0.00175],
    color: '#a5a05a', layout: 'comb', tiers: [[0.08, 0.58, 2, 2], [0.22, 1, 2, 2], [0.36, 1, 2, 2], [0.51, 0.95, 2, 2], [0.67, 0.80, 2, 2], [0.82, 0.55, 2, 2], [0.96, 0.24, 2, 1]]},
  {name: 'sweet vernal grass', shape: [0.26, 0.0032, 0.48, 1.18], tint: [1.06, 1.03, 0.61],
    chance: 0.61, culm: 0.43, head: 0.064, spread: 0.012, kernel: [0.009, 0.0021],
    color: '#a28b4e', layout: 'spike', tiers: [[0.07, 0.60, 3, 3], [0.23, 1, 4, 3], [0.39, 0.94, 4, 3], [0.58, 0.77, 4, 2], [0.76, 0.52, 3, 2], [0.91, 0.22, 3, 1]]},
  {name: 'Yorkshire fog', shape: [0.32, 0.0052, 0.65, 0.93], tint: [1.04, 0.97, 1.07],
    chance: 0.65, culm: 0.49, head: 0.122, spread: 0.031, kernel: [0.0073, 0.00195],
    color: '#b7a0a2', layout: 'plume', tiers: [[0.10, 0.45, 3, 4], [0.25, 0.85, 4, 4], [0.42, 1, 4, 5], [0.58, 0.78, 4, 4], [0.74, 0.59, 3, 4], [0.91, 0.28, 3, 3]]},
  {name: 'cocksfoot', shape: [0.46, 0.0070, 0.49, 0.59], tint: [0.75, 0.91, 1.07],
    chance: 0.61, culm: 0.58, head: 0.146, spread: 0.053, kernel: [0.010, 0.0025],
    color: '#858750', layout: 'tuft', tiers: [[0.13, 1, 2, 10], [0.37, 0.75, 2, 9], [0.59, 0.52, 2, 10], [0.81, 0.28, 2, 8], [0.95, 0.11, 1, 7]]},
  {name: 'tufted hair-grass', shape: [0.33, 0.0018, 1.16, 0.65], tint: [0.66, 0.84, 0.69],
    chance: 0.63, culm: 0.61, head: 0.185, spread: 0.104, kernel: [0.006, 0.00105],
    color: '#b5a078', layout: 'open', tiers: [[0.09, 0.85, 3, 4], [0.28, 1, 4, 5], [0.50, 0.82, 4, 4], [0.69, 0.55, 3, 5], [0.88, 0.24, 2, 3]]},
  {name: 'wood millet', shape: [0.43, 0.0084, 0.96, 1.13], tint: [0.98, 1.12, 0.62],
    chance: 0.39, culm: 0.50, head: 0.17, spread: 0.082, kernel: [0.008, 0.00192],
    color: '#9aaa52', layout: 'droop', tiers: [[0.08, 0.80, 3, 3], [0.27, 1, 3, 4], [0.49, 0.73, 3, 3], [0.69, 0.48, 2, 3], [0.87, 0.25, 2, 2]]},
  {name: 'reed canary grass', shape: [0.74, 0.0105, 0.56, 0.90], tint: [0.87, 1.10, 0.91],
    chance: 0.65, culm: 0.75, head: 0.165, spread: 0.023, kernel: [0.010, 0.0024],
    color: '#a79b63', layout: 'spike', tiers: [[0.05, 0.68, 4, 4], [0.19, 0.96, 4, 5], [0.34, 1, 4, 5], [0.49, 0.93, 4, 5], [0.64, 0.77, 4, 5], [0.78, 0.50, 4, 4], [0.91, 0.25, 3, 3]]},
];

export function grassForm(forest, bank, patch, dry, grouping) {
  const shade = smoothstep(0.28, 0.78, forest);
  const damp = Math.max(shade, bank, (1 - dry) * 0.36);
  const poor = smoothstep(0.20, 0.72, dry) * (1 - damp);
  if (grouping < damp * 0.83) {
    if (bank > 0.40 + patch * 0.37) return 8;
    return patch + shade * 0.26 > 0.62 ? 7 : 6;
  }
  return (grouping > 1 - poor * 0.84 ? 0 : 3) + Math.min(2, Math.floor(patch * 3));
}

function perpendicular(axis) {
  const side = new THREE.Vector3().crossVectors(axis, Math.abs(axis.y) > 0.8 ?
    new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 1, 0)).normalize();
  return [side, new THREE.Vector3().crossVectors(axis, side)];
}

function headGeometry(form, variant) {
  const rng = new Rng(25921 + variant * 711);
  const positions = [], colors = [], flex = [], indices = [];
  const pigment = new THREE.Color(form.color);
  const stem = new THREE.Color('#788447');
  const stalkHeight = form.culm + form.head;
  const put = (p, color) => {
    positions.push(p.x, p.y, p.z);
    colors.push(color.r, color.g, color.b);
    flex.push(clamp(p.y / stalkHeight, 0, 1.1));
    return flex.length - 1;
  };
  const branch = (a, b, width, color) => {
    const axis = b.clone().sub(a).normalize();
    const [side, other] = perpendicular(axis);
    const start = flex.length;
    for (const [end, taper] of [[a, 1], [b, 0.58]]) {
      for (let i = 0; i < 3; i++) {
        const az = TAU * i / 3;
        put(end.clone().addScaledVector(side, width * taper * Math.cos(az))
          .addScaledVector(other, width * taper * Math.sin(az)), color);
      }
    }
    for (let i = 0; i < 3; i++) {
      const l = start + i, r = start + (i + 1) % 3;
      indices.push(l, r, l + 3, r, r + 3, l + 3);
    }
  };
  const grain = (base, direction, length, radius) => {
    const axis = direction.clone().normalize();
    const [side, other] = perpendicular(axis);
    const shade = rng.range(0.71, 1.14);
    const bottom = put(base, pigment.clone().multiplyScalar(shade * 0.82));
    const middle = base.clone().addScaledVector(axis, length * 0.44);
    for (const vec of [side, other, side.clone().negate(), other.clone().negate()]) {
      put(middle.clone().addScaledVector(vec, radius), pigment.clone().multiplyScalar(shade));
    }
    const tip = put(base.clone().addScaledVector(axis, length), pigment.clone().multiplyScalar(shade * 1.08));
    for (let i = 0; i < 4; i++) {
      const a = bottom + 1 + i, b = bottom + 1 + (i + 1) % 4;
      indices.push(bottom, b, a, a, b, tip);
    }
  };

  const lean = form.layout === 'droop' ? 0.105 : form.layout === 'open' ? 0.045 : 0.023;
  const rachis = y => new THREE.Vector3(lean * (y / stalkHeight) ** 2, y, -0.012 * (y / stalkHeight) ** 2);
  for (let i = 0; i < 7; i++) {
    branch(rachis(stalkHeight * i / 7), rachis(stalkHeight * (i + 1) / 7),
      (variant === 8 ? 0.0020 : 0.00135) * (1 - i * 0.107), stem);
  }
  form.tiers.forEach(([height, reach, spokes, grains], row) => {
    const root = rachis(form.culm + form.head * height);
    for (let i = 0; i < spokes; i++) {
      const az = form.layout === 'comb' ? 0.4 + 0.65 * i + rng.range(-0.22, 0.22) :
        (i / spokes * TAU + row * 1.72 + rng.range(-0.39, 0.39));
      const radial = new THREE.Vector3(Math.cos(az), 0, Math.sin(az));
      const spread = form.spread * reach * rng.range(0.82, 1.16);
      const lift = form.layout === 'droop' ? -0.36 : form.layout === 'open' ? 0.34 : 0.55;
      const end = root.clone().addScaledVector(radial, spread);
      end.y += spread * lift + form.head * 0.025;
      const joint = root.clone().lerp(end, 0.55);
      joint.y += spread * (form.layout === 'droop' ? 0.19 : 0.10);
      branch(root, joint, 0.00047, stem);
      branch(joint, end, 0.00032, stem);
      for (let j = 0; j < grains; j++) {
        const clustered = form.layout === 'tuft';
        const placement = clustered ? rng.range(0.78, 1.04) : (j + 1) / grains;
        const base = placement <= 0.55 ? root.clone().lerp(joint, placement / 0.55) :
          joint.clone().lerp(end, (placement - 0.55) / 0.45);
        const tangent = new THREE.Vector3(-radial.z, 0, radial.x);
        const floret = base.clone().addScaledVector(tangent, rng.range(-1,1) *
          (clustered ? 0.009 : form.layout === 'open' || form.layout === 'droop' ? 0.010 : 0.003));
        floret.y += clustered ? rng.range(-0.012, 0.015) : rng.range(-0.0024, 0.0045);
        if (floret.distanceToSquared(base) > 0.000015) branch(base, floret, 0.00023, stem);
        const axis = new THREE.Vector3(radial.x * 0.29, form.layout === 'droop' ? 0.20 : 0.87, radial.z * 0.29)
          .addScaledVector(tangent, rng.range(-0.48, 0.48));
        grain(floret, axis, form.kernel[0] * rng.range(0.71, 1.20), form.kernel[1] * rng.range(0.68, 1.25));
      }
    }
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  geometry.setAttribute('aCulmFlex', new THREE.Float32BufferAttribute(flex, 1));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  geometry.computeBoundingSphere();
  return geometry;
}

export class GrassHeads {
  constructor(scene, roots, tileSize) {
    this.scene = scene;
    this.roots = roots;
    this.tileSize = tileSize;
    this.material = new THREE.MeshLambertMaterial({vertexColors:true});
    patch(this.material, {
      key: 'grass-seed-heads',
      vertexHead: 'attribute float aCulmFlex; varying float vCulmFlex;',
      fragmentHead: 'varying float vCulmFlex;',
      vertex: [['#include <begin_vertex>', `#include <begin_vertex>
        vec3 root = instanceMatrix[3].xyz;
        float sway = sin(uTime * 1.8 + root.x * 0.9 + root.z * 0.57);
        vec3 wind = vec3(uWind.x, 0.0, uWind.z);
        vec3 localWind = transpose(mat3(instanceMatrix)) * wind;
        vec2 away = root.xz - uPlayer.xz;
        float distanceToPlayer = length(away);
        vec3 push = vec3(away.x, 0.0, away.y) / max(0.01, distanceToPlayer)
          * (1.0 - smoothstep(0.20, 0.85, distanceToPlayer)) * step(abs(root.y-uPlayer.y), 2.0);
        transformed += (localWind * (0.045 + 0.025 * sway) * nwGust(root.xz) * uWind.y * uMovement
          + transpose(mat3(instanceMatrix)) * push * 0.13) * aCulmFlex * aCulmFlex;
        vCulmFlex = aCulmFlex;`]],
      fragment: [['#include <color_fragment>', `#include <color_fragment>
        diffuseColor.rgb *= (0.80 + 0.20 * smoothstep(0.0, 0.62, vCulmFlex)) * (1.0 - 0.21 * uWet);
        diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(1.06, 0.81, 0.63), uAutumn * 0.63);`]],
    });
    this.meshes = FORMS.map((form, i) => {
      const mesh = new THREE.InstancedMesh(headGeometry(form, i), this.material, HEAD_CAPACITY);
      mesh.name = form.name + ' seed heads';
      mesh.count = 0;
      mesh.frustumCulled = false;
      mesh.receiveShadow = true;
      mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      scene.add(mesh);
      return mesh;
    });
    this.sample = {};
    this.object = new THREE.Object3D();
    this.forward = new THREE.Vector3();
    this.sphere = new THREE.Sphere();
    this.last = null;
  }

  update(ground, camera) {
    const {x,z} = camera.position;
    camera.getWorldDirection(this.forward);
    const season = U.uBare.value > 0.5 ? 0 : 1 - U.uSnow.value * 0.92;
    const visibility = ground.enabled ? season * (0.68 + 0.32 * ground.density) : 0;
    const last = this.last;
    if (last && Math.hypot(x - last.x, z - last.z) < 0.75 &&
        last.forward.dot(this.forward) > 0.996 && last.window === ground.window &&
        Math.abs(last.visibility - visibility) < 0.08) return;
    this.last = {x, z, forward: this.forward.clone(), window: ground.window, visibility};
    for (const mesh of this.meshes) mesh.count = 0;
    if (visibility < 0.08) return;
    const tile = this.tileSize;
    for (let j = Math.floor((z - HEAD_RADIUS) / tile); j <= Math.floor((z + HEAD_RADIUS) / tile); j++) {
      for (let i = Math.floor((x - HEAD_RADIUS) / tile); i <= Math.floor((x + HEAD_RADIUS) / tile); i++) {
        const pattern = Math.imul(i * 73856093 ^ j * 19349663, 0x9e3779b1) >>> 29;
        for (const [px, pz, chance, rank] of this.roots) {
          const u = (pattern & 1) ? pz : px, v = (pattern & 1) ? px : pz;
          const rx = i * tile + ((pattern & 2) ? tile - u : u);
          const rz = j * tile + ((pattern & 4) ? tile - v : v);
          const distance = Math.hypot(rx - x, rz - z);
          if (distance >= HEAD_RADIUS || !ground.sampleHead(rx, rz, chance, this.sample)) continue;
          const {form, height, length, density} = this.sample;
          const fade = 1 - smoothstep(7.2, HEAD_RADIUS, distance);
          if (rank > visibility * density * fade * FORMS[form].chance) continue;
          this.sphere.center.set(rx, height + 0.45, rz);
          this.sphere.radius = 0.80 + distance * 0.11;
          if (!ground.frustum.intersectsSphere(this.sphere)) continue;
          const mesh = this.meshes[form];
          if (mesh.count >= HEAD_CAPACITY) continue;
          const obj = this.object;
          const scale = (0.73 + chance * 0.55) * length;
          obj.position.set(rx, height - 0.029, rz);
          obj.rotation.y = chance * TAU;
          obj.scale.set(0.88 + scale * 0.12, scale, 0.88 + scale * 0.12);
          obj.updateMatrix();
          mesh.setMatrixAt(mesh.count++, obj.matrix);
        }
      }
    }
    for (const mesh of this.meshes) {
      if (mesh.count === 0) continue;
      mesh.instanceMatrix.clearUpdateRanges();
      mesh.instanceMatrix.addUpdateRange(0, mesh.count * 16);
      mesh.instanceMatrix.needsUpdate = true;
    }
  }

  dispose() {
    for (const mesh of this.meshes) {
      this.scene.remove(mesh);
      mesh.geometry.dispose();
      mesh.dispose();
    }
    this.material.dispose();
  }
}
