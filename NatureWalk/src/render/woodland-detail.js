import * as THREE from 'three';
import {Rng, smoothstep} from '../core/random.js';
import {patch, U} from './shared.js';

const TAU = Math.PI * 2;
const RADIUS = 19;
const LEAF_DETAIL_RADIUS = 7.8;
const BATCH_CAPACITY = 2304;

// Width and scan UV at the left edge, midrib, and right edge of each row.
const LEAF_PROFILES = [
  [
    [-0.018, 0.26067, 0.97396, -0.0006, 0.24705, 0.97428, 0.008, 0.2403, 0.97444],
    [-0.2412, 0.43199, 0.91379, -0.004, 0.24582, 0.91815, 0.1746, 0.10563, 0.92143],
    [-0.2766, 0.45587, 0.85706, -0.0023, 0.2406, 0.8621, 0.2382, 0.05183, 0.86653],
    [-0.2757, 0.45127, 0.80101, -0.0028, 0.23714, 0.80602, 0.2282, 0.05579, 0.81027],
    [-0.2597, 0.4348, 0.74523, -0.0035, 0.23378, 0.74994, 0.201, 0.07328, 0.75369],
    [-0.2141, 0.39514, 0.68999, -0.0002, 0.22727, 0.69392, 0.2109, 0.0616, 0.6978],
    [-0.153, 0.34329, 0.63504, 0.0016, 0.22193, 0.63788, 0.1805, 0.08159, 0.64117],
    [-0.0812, 0.28303, 0.58029, 0.0023, 0.21751, 0.58182, 0.1198, 0.12529, 0.58398],
    [0.0003, 0.21518, 0.52571, 0.0002, 0.21528, 0.52571, 0.003, 0.21306, 0.52576]
  ],
  [
    [-0.0142, 0.53535, 0.76354, 0.0002, 0.53573, 0.75418, 0.0177, 0.5362, 0.74279],
    [-0.154, 0.58524, 0.85939, 0.0031, 0.58942, 0.75718, 0.2055, 0.5948, 0.62543],
    [-0.2401, 0.63656, 0.92031, 0.0016, 0.64299, 0.76304, 0.2664, 0.65003, 0.5907],
    [-0.263, 0.68956, 0.94008, 0.0031, 0.69664, 0.76692, 0.3149, 0.70493, 0.56398],
    [-0.2452, 0.74364, 0.93342, 0.0046, 0.75028, 0.77084, 0.3217, 0.75872, 0.56444],
    [-0.2027, 0.79838, 0.91059, 0.005, 0.8039, 0.77544, 0.2861, 0.81138, 0.59248],
    [-0.1265, 0.85402, 0.86589, 0.0052, 0.85752, 0.78018, 0.2135, 0.86306, 0.64465],
    [-0.0603, 0.90939, 0.82767, 0.0022, 0.91105, 0.787, 0.0976, 0.91358, 0.72496],
    [0.0043, 0.96471, 0.79052, 0.0001, 0.9646, 0.79324, -0.002, 0.96454, 0.79466]
  ],
  [
    [0.001, 0.03496, 0.09329, 0.0001, 0.03477, 0.0938, 0.0007, 0.0349, 0.09344],
    [-0.095, 0.06828, 0.18557, 0.0015, 0.08888, 0.1285, 0.1195, 0.11408, 0.05869],
    [-0.1516, 0.11001, 0.25454, 0.0028, 0.14298, 0.16322, 0.1986, 0.18479, 0.04738],
    [-0.1884, 0.15595, 0.31187, 0.0031, 0.19686, 0.19855, 0.2407, 0.2476, 0.05799],
    [-0.2151, 0.20407, 0.36315, 0.0026, 0.25056, 0.23438, 0.2584, 0.30519, 0.08303],
    [-0.232, 0.25427, 0.40868, 0.0014, 0.30412, 0.27058, 0.256, 0.35848, 0.12],
    [-0.2269, 0.30917, 0.44116, 0.0002, 0.35768, 0.3068, 0.2308, 0.40692, 0.17039],
    [-0.1808, 0.37282, 0.44943, -0.0015, 0.41112, 0.34334, 0.1561, 0.44476, 0.25014],
    [-0.052, 0.45415, 0.40871, -0.0029, 0.46463, 0.37969, 0.0035, 0.466, 0.37589]
  ],
  [
    [-0.0063, 0.58597, 0.47189, -0.0007, 0.58, 0.47163, -0.0047, 0.58434, 0.47182],
    [-0.1671, 0.77109, 0.4238, -0.0088, 0.60193, 0.4166, 0.0209, 0.57021, 0.41525],
    [-0.2523, 0.87543, 0.37227, -0.0141, 0.6209, 0.36144, 0.0171, 0.58757, 0.36003],
    [-0.282, 0.92047, 0.31822, -0.015, 0.63517, 0.30608, 0.0312, 0.5857, 0.30398],
    [-0.2826, 0.93435, 0.26285, -0.0149, 0.64823, 0.25068, 0.0349, 0.59503, 0.24841],
    [-0.263, 0.92665, 0.20655, -0.0145, 0.66111, 0.19526, 0.0213, 0.62282, 0.19363],
    [-0.2117, 0.88512, 0.14882, -0.0108, 0.67043, 0.13969, 0.0317, 0.62503, 0.13776],
    [-0.1257, 0.80646, 0.08951, -0.0055, 0.678, 0.08405, 0.0345, 0.63532, 0.08223],
    [-0.0017, 0.6872, 0.02847, 0.0, 0.68541, 0.0284, 0.0018, 0.68352, 0.02832]
  ]
];

function fallenLeafGeometry(rng, close) {
  const position = [], color = [], uv = [], index = [];
  const count = close ? 9 : 8;
  for (let leaf = 0; leaf < count; leaf++) {
    const profile = LEAF_PROFILES[rng.int(0, LEAF_PROFILES.length - 1)];
    const angle = rng.range(0, TAU), dx = Math.cos(angle), dz = Math.sin(angle);
    const reach = close ? 0.13 : 0.22;
    const x = rng.range(-reach, reach), z = rng.range(-reach, reach);
    const length = rng.range(0.047, close ? 0.128 : 0.15), lift = rng.range(0.004, 0.020);
    const curl = rng.range(-0.017, 0.046), twist = rng.range(-0.047, 0.047);
    const fold = rng.range(0.003, 0.018), wrinkle = rng.range(0, TAU);
    const age = rng.range(0.53, 1.17), damp = rng.range(0.70, 1.09);
    const rows = close ? profile : profile.filter((_, i) => i % 2 === 0);
    const start = position.length / 3;
    for (const [j, row] of rows.entries()) {
      const t = j / (rows.length - 1);
      const bow = Math.sin(t * Math.PI);
      for (let column = 0; column < 3; column++) {
        const width = row[column * 3];
        const side = column - 1;
        const along = (t - 0.5) * length, across = width * length;
        const ridge = side === 0 ? fold : Math.sin(t * 18 + wrinkle) * fold * 0.72;
        const height = Math.max(0.001, lift + curl * (t ** 3 + (1 - t) ** 4) + (twist * width + ridge) * bow);
        position.push(x + along * dx - dz * across, height, z + along * dz + dx * across);
        uv.push(row[column * 3 + 1], row[column * 3 + 2]);
        const light = age * (0.51 + 0.49 * smoothstep(0.0, 0.031, height));
        color.push(light * (1.13 + 0.13 * damp), light * (0.84 + 0.21 * damp), light * (0.81 + 0.18 * damp));
      }
    }
    for (let j = 0; j < rows.length - 1; j++) for (let column = 0; column < 2; column++) {
      const a = start + j * 3 + column;
      index.push(a, a + 1, a + 3, a + 1, a + 4, a + 3);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(color, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(index);
  g.computeVertexNormals();
  g.computeBoundingSphere();
  return g;
}

function floorGeometry(kind) {
  const rng = new Rng(156043 + kind * 1481);
  if (kind === 1 || kind === 4) return fallenLeafGeometry(rng, kind === 1);
  const position = [], color = [], index = [];
  const palette = kind === 0 ? ['#765938', '#a08657', '#584733'] :
    kind === 2 ? ['#4c692d', '#63803b', '#618142', '#4b6b38'] :
    ['#454c25', '#515e2d', '#536136'];
  const colors = palette.map(hex => new THREE.Color(hex));

  function blade(x, y, z, azimuth, length, width, curl, pigment, live) {
    const base = position.length / 3;
    const dx = Math.cos(azimuth), dz = Math.sin(azimuth);
    const rows = live ? 4 : 3;
    const twist = rng.range(-0.63, 0.63);
    for (let j = 0; j < rows; j++) {
      const t = j / (rows - 1);
      const outline = kind === 0 ? (1 - 0.88 * t) : 0.04 + Math.sin(Math.PI * t * (live ? 0.83 : 1)) ** 0.74;
      const crease = Math.sin(Math.PI * t);
      for (const side of [-1, 0, 1]) {
        const run = length * (t + (live ? 0.30 * Math.abs(side) - 0.20 : 0.04 * Math.abs(side)) * t ** 3);
        const across = side * width * outline;
        const rise = curl * (0.17 * t + 0.90 * t ** 2 - 0.42 * Math.abs(side) * crease + side * crease * twist);
        position.push(x + dx * run - dz * across, y + rise, z + dz * run + dx * across);
        const tint = (0.77 + 0.22 * t + (side === 0 ? 0.13 : 0)) * (1 - 0.12 * side * twist);
        color.push(pigment.r * tint, pigment.g * tint, pigment.b * tint);
      }
    }
    for (let j = 0; j < rows - 1; j++) for (let k = 0; k < 2; k++) {
      const a = base + j * 3 + k;
      index.push(a, a + 1, a + 3, a + 1, a + 4, a + 3);
    }
  }

  if (kind === 2) {
    // Each tuft consists of four separately oriented trifoliate leaves.
    for (let i = 0; i < 4; i++) {
      const x = rng.range(-0.11, 0.11), z = rng.range(-0.11, 0.11), y = rng.range(0.021, 0.069);
      const az = rng.range(0, TAU);
      const leaf = colors[i % colors.length];
      for (let j = 0; j < 3; j++) {
        blade(x, y, z, az + TAU * j / 3, rng.range(0.026, 0.048),
          rng.range(0.014, 0.024), rng.range(0.005, 0.017), leaf, true);
      }
      // Short bent petiole, wide enough to read in a near-ground view.
      const at = position.length / 3;
      position.push(x - 0.024, 0, z, x - 0.021, 0, z + 0.002,
        x, y, z, x + 0.003, y, z + 0.002);
      for (let j = 0; j < 4; j++) color.push(leaf.r * 0.57, leaf.g * 0.57, leaf.b * 0.57);
      index.push(at, at + 2, at + 1, at + 2, at + 3, at + 1);
    }
  } else {
    const count = kind === 0 ? 10 : 9;
    for (let i = 0; i < count; i++) {
      const x = rng.range(-0.088, 0.088), z = rng.range(-0.088, 0.088);
      const az = rng.range(0, TAU);
      const needle = kind === 0;
      const length = needle ? rng.range(0.034, 0.076) : rng.range(0.011, 0.028);
      const width = needle ? rng.range(0.00065, 0.0014) : rng.range(0.0025, 0.0055);
      blade(x, rng.range(0.002, 0.007), z, az, length, width,
        rng.range(0.0015, 0.009), colors[i % colors.length], false);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(color, 3));
  g.setIndex(index);
  g.computeVertexNormals();
  g.computeBoundingSphere();
  return g;
}

export class WoodlandDetail {
  constructor(scene, points, tileSize, leafScan) {
    this.scene = scene;
    this.points = points;
    this.tileSize = tileSize;
    const makeMaterial = (map = null) => {
      const material = new THREE.MeshStandardMaterial({
        map, vertexColors: true, roughness: 0.95, side: THREE.DoubleSide,
      });
      return patch(material, {key: map ? 'fallen-leaf-scan' : 'woodland-floor-detail',
        fragment: [['#include <color_fragment>', `#include <color_fragment>
          diffuseColor.rgb *= 1.0 - uWet * 0.28;
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.84, 0.86, 0.89), uSnow * 0.71);`]]});
    };
    this.material = makeMaterial();
    this.leafMaterial = makeMaterial(leafScan);
    this.meshes = ['Loose needles', 'Curled fallen leaves', 'Wood sorrel carpet', 'Moss tips', 'Leaf drifts'].map((name, i) => {
      const material = i === 1 || i === 4 ? this.leafMaterial : this.material;
      const mesh = new THREE.InstancedMesh(floorGeometry(i), material, BATCH_CAPACITY);
      mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      mesh.count = 0;
      mesh.frustumCulled = false;
      mesh.receiveShadow = true;
      mesh.name = name;
      scene.add(mesh);
      return mesh;
    });
    this.sample = {};
    this.pose = new THREE.Object3D();
    this.up = new THREE.Vector3(0, 1, 0);
    this.normal = new THREE.Vector3();
    this.spin = new THREE.Quaternion();
    this.direction = new THREE.Vector3();
    this.sphere = new THREE.Sphere();
    this.last = null;
    // Ground samples, colony noise and rest poses depend only on where a
    // point lies, so each tile keeps them while it stays near the walker.
    this.cache = new Map();
    this.generation = -1;
    this.stamp = 0;
  }

  // The view-independent part of one point, or null where the floor is bare.
  measure(ground, rx, rz, chance) {
    const s = this.sample;
    if (!ground.sampleWoodland(rx, rz, s)) return null;
    const colony = 0.5 + 0.5 * ground.world.nMisc.get(rx * 0.68 + 5.8, rz * 0.68 - 1.7);
    const pose = this.pose;
    this.normal.set(-s.slopeX, 1, -s.slopeZ).normalize();
    pose.quaternion.setFromUnitVectors(this.up, this.normal)
      .multiply(this.spin.setFromAxisAngle(this.up, TAU * chance));
    pose.position.set(rx, s.height + 0.006, rz);
    const scale = (0.69 + chance * 0.62) * (0.89 + 0.19 * colony);
    pose.scale.set(scale, scale * (0.82 + 0.40 * colony), scale);
    pose.updateMatrix();
    return {height: s.height, needles: s.needles, leaves: s.leaves, carpet: s.carpet, earth: s.earth, colony,
      matrix: pose.matrix.toArray(new Float32Array(16))};
  }

  update(ground, camera) {
    const {x, z} = camera.position;
    const density = ground.enabled ? (1 - U.uSnow.value * 0.91) * (0.60 + 0.40 * ground.density) : 0;
    camera.getWorldDirection(this.direction);
    const last = this.last;
    if (last && Math.hypot(x - last.x, z - last.z) < 0.68 &&
        last.direction.dot(this.direction) > 0.995 && last.window === ground.window &&
        Math.abs(last.density - density) < 0.08) return;
    this.last = {x, z, direction: this.direction.clone(), window: ground.window, density};
    for (const mesh of this.meshes) mesh.count = 0;
    if (density < 0.12) return;
    if (this.generation !== ground.generation) { this.cache.clear(); this.generation = ground.generation; }
    const stamp = ++this.stamp;
    const tile = this.tileSize, points = this.points;
    for (let j = Math.floor((z - RADIUS) / tile); j <= Math.floor((z + RADIUS) / tile); j++) {
      for (let i = Math.floor((x - RADIUS) / tile); i <= Math.floor((x + RADIUS) / tile); i++) {
        // Points are stored in rising rank, and none in this tile can be
        // nearer than its closest edge: stop at the first rank out of reach.
        const tx = i * tile, tz = j * tile;
        const gx = Math.max(tx - x, 0, x - tx - tile), gz = Math.max(tz - z, 0, z - tz - tile);
        const reach = 1.14 * (1 - smoothstep(9.5, RADIUS, Math.sqrt(gx * gx + gz * gz)));
        if (reach < points[0][3]) continue;
        const pattern = Math.imul(i * 73856093 ^ j * 19349663, 0x9e3779b1) >>> 29;
        const key = i * 1048576 + j;
        let entry = this.cache.get(key);
        if (!entry) this.cache.set(key, entry = {points: new Array(points.length), stamp});
        entry.stamp = stamp;
        for (let k = 0; k < points.length; k++) {
          const point = points[k], rank = point[3];
          if (rank > reach) break;
          const px = point[0], pz = point[1], chance = point[2];
          const u = pattern & 1 ? pz : px, v = pattern & 1 ? px : pz;
          const rx = i * tile + (pattern & 2 ? tile - u : u);
          const rz = j * tile + (pattern & 4 ? tile - v : v);
          const distance = Math.hypot(rx - x, rz - z);
          const falloff = 1 - smoothstep(9.5, RADIUS, distance);
          if (falloff * 1.14 < rank || !ground.groundOpen(rx, rz)) continue;
          let s = entry.points[k];
          if (s === undefined) s = entry.points[k] = this.measure(ground, rx, rz, chance);
          if (s === null) continue;
          const colony = s.colony;
          const needles = s.needles * 0.61 * (1 - smoothstep(10.0, 15.3, distance));
          const leaves = s.leaves * (0.71 + 0.57 * colony) + s.earth * 0.26 + s.carpet * 0.12;
          const carpet = s.carpet * (1 - U.uBare.value * 0.94) * (0.43 + 0.72 * smoothstep(0.2, 0.7, colony));
          const moss = (s.needles * 0.51 + s.earth * 0.21) * smoothstep(0.33, 0.74, colony);
          const total = needles + leaves + carpet + moss;
          if (rank > density * total * falloff) continue;
          const selector = chance * total;
          const kind = selector < needles ? 0 : selector < needles + leaves ? 1 :
            selector < needles + leaves + carpet ? 2 : 3;
          const farLeaf = kind === 1 && distance > LEAF_DETAIL_RADIUS + chance * 2.4;
          const mesh = this.meshes[farLeaf ? 4 : kind];
          if (mesh.count >= BATCH_CAPACITY) continue;
          this.sphere.center.set(rx, s.height, rz);
          this.sphere.radius = 0.62 + 0.11 * distance;
          if (!ground.frustum.intersectsSphere(this.sphere)) continue;
          mesh.instanceMatrix.array.set(s.matrix, mesh.count++ * 16);
        }
      }
    }
    for (const [key, entry] of this.cache) if (entry.stamp !== stamp) this.cache.delete(key);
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
    this.leafMaterial.dispose();
  }
}
