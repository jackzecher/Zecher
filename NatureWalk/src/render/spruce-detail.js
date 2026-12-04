import * as THREE from 'three';
import {Noise2D} from '../core/noise.js';
import {Rng} from '../core/random.js';
import {patch} from './shared.js';

const V3 = THREE.Vector3;
const TAU = Math.PI * 2;

function meshParts(index, count, start = 0, end = index.length) {
  const parents = Int32Array.from({length: count}, (_, i) => i);
  const root = i => {
    while (parents[i] !== i) {
      parents[i] = parents[parents[i]];
      i = parents[i];
    }
    return i;
  };
  for (let i = start; i < end; i += 3) {
    const r = root(index[i]);
    parents[root(index[i + 1])] = r;
    parents[root(index[i + 2])] = r;
  }
  const parts = new Map();
  for (let i = start; i < end; i++) {
    const key = root(index[i]);
    let part = parts.get(key);
    if (!part) { part = {ids: new Set(), faces: []}; parts.set(key, part); }
    part.ids.add(index[i]);
    part.faces.push(index[i]);
  }
  return parts.values();
}

function sortedRows(position, uv, ids) {
  const rows = new Map();
  for (const i of ids) {
    const key = Math.round(uv.getY(i) * 1000);
    const point = new V3().fromBufferAttribute(position, i);
    if (!rows.has(key)) rows.set(key, []);
    rows.get(key).push({point, u: uv.getX(i)});
  }
  return [...rows.entries()].sort((a, b) => a[0] - b[0]).map(([, points]) => {
    points.sort((a, b) => a.u - b.u);
    const left = points[0].point, right = points[points.length - 1].point;
    return {at: left.clone().lerp(right, 0.5), across: right.clone().sub(left)};
  });
}

function axes(axis) {
  const side = new V3().crossVectors(axis, Math.abs(axis.y) < 0.85 ? new V3(0, 1, 0) : new V3(0, 0, 1)).normalize();
  return [side, new V3().crossVectors(axis, side).normalize()];
}

export function shapeSpruce(source, profile, seed, wood) {
  const geometry = source.clone();
  const position = geometry.getAttribute('position');
  const normal = geometry.getAttribute('normal');
  const rng = new Rng(seed);
  if (wood && geometry.groups[1]) {
    const uv = geometry.getAttribute('uv');
    const start = geometry.groups[1].start;
    const indices = geometry.index.array;
    const parts = [...meshParts(indices, position.count, start)];
    const hidden = new Set(), moved = new Map();
    const key = i => `${position.getX(i)},${position.getY(i)},${position.getZ(i)}`;
    for (const part of parts) {
      if (part.ids.size !== 10) continue;
      const roots = [...part.ids].filter(i => uv.getY(i) < 0.002);
      if (roots.length < 3 || roots.length > 6) continue;
      const base = new V3();
      for (const i of roots) base.add(new V3().fromBufferAttribute(position, i));
      base.divideScalar(roots.length);
      const points = [...part.ids].map(i => new V3().fromBufferAttribute(position, i));
      if (base.y > 9 || points.some(p => p.distanceTo(base) > 1.13)) continue;
      const reach = rng.range(0.17, 0.57);
      const keep = rng.chance(0.26 + profile.skirt * 0.20);
      for (const [j, i] of [...part.ids].entries()) {
        const p = points[j];
        if (!keep) hidden.add(key(i));
        else {
          const t = THREE.MathUtils.smoothstep(uv.getY(i), 0.0, 0.98);
          p.lerp(base, t * (1 - reach));
          p.y -= t * (0.04 + 0.10 * reach);
          moved.set(key(i), p);
        }
      }
    }
    const kept = Array.from(indices.subarray(0, start));
    for (const part of parts) {
      if ([...part.ids].some(i => hidden.has(key(i)))) continue;
      kept.push(...part.faces);
    }
    for (let i = 0; i < position.count; i++) {
      const p = moved.get(key(i));
      if (p) position.setXYZ(i, p.x, p.y, p.z);
    }
    geometry.setIndex(kept);
    geometry.groups[1].count = kept.length - start;
  }

  // Both the live wood and the needles follow the same deformation. The
  // butt stays at ground level, while the older boughs sag toward their ends.
  for (let i = 0; i < position.count; i++) {
    const x = position.getX(i), y = position.getY(i), z = position.getZ(i);
    const r = Math.hypot(x, z), angle = Math.atan2(z, x);
    const w = THREE.MathUtils.smoothstep(y, 0.45, 3.1);
    const length = profile.width * (1 + w * (0.13 * Math.sin(y * 0.48 + seed)
      + 0.17 * Math.cos(angle - seed + y * 0.14)));
    const fall = r ** 1.21 * w * (0.035 + 0.092 * profile.skirt)
      * (1 - THREE.MathUtils.smoothstep(y, 7, 17));
    const lean = Math.max(0, y) ** 1.22 * profile.lean;
    position.setXYZ(i, x * length + lean * Math.cos(seed), y * profile.height - fall,
      z * length + lean * Math.sin(seed));
    const n = new V3(normal.getX(i) / length, normal.getY(i) / profile.height, normal.getZ(i) / length).normalize();
    normal.setXYZ(i, n.x, n.y, n.z);
  }
  geometry.computeBoundingBox();
  geometry.computeBoundingSphere();
  return geometry;
}

export function buildSpruceWood(source) {
  const pos = source.getAttribute('position'), normal = source.getAttribute('normal'), uv = source.getAttribute('uv');
  const positions = [], normals = [], uvs = [], exposed = [], index = [];
  const original = source.index.array, split = source.groups[0].count;
  const points = Array.from({length: pos.count}, (_, i) => new V3().fromBufferAttribute(pos, i));
  const barkNoise = new Noise2D(71108);
  const write = (p, n, u, v, fiber = 0) => {
    const i = positions.length / 3;
    positions.push(p.x, p.y, p.z);
    normals.push(n.x, n.y, n.z);
    uvs.push(u, v);
    exposed.push(fiber);
    return i;
  };
  for (let i = 0; i < points.length; i++) {
    write(points[i], new V3().fromBufferAttribute(normal, i), uv.getX(i), uv.getY(i));
  }

  const trunk = [...meshParts(original, pos.count, 0, split)]
    .reduce((largest, part) => part.ids.size > largest.ids.size ? part : largest);
  const sections = [];
  for (let i = 0; i < trunk.faces.length; i += 3) {
    const ids = trunk.faces.slice(i, i + 3);
    const face = ids.map(id => points[id]);
    const smooth = ids.map(id => new V3().fromBufferAttribute(normal, id).normalize());
    const steps = 6;
    const rows = [];
    for (let row = 0; row <= steps; row++) {
      const vertices = [];
      for (let column = 0; column <= steps - row; column++) {
        const weights = [1 - (row + column) / steps, row / steps, column / steps];
        const flat = new V3(), direction = new V3(), projection = new V3(), delta = new V3();
        let u = 0, v = 0;
        for (let j = 0; j < 3; j++) {
          flat.addScaledVector(face[j], weights[j]);
          direction.addScaledVector(smooth[j], weights[j]);
          u += weights[j] * uv.getX(ids[j]);
          v += weights[j] * uv.getY(ids[j]);
        }
        direction.normalize();
        // Project onto the vertex tangent planes to round the original facets.
        for (let j = 0; j < 3; j++) {
          const separation = projection.subVectors(flat, face[j]).dot(smooth[j]);
          delta.addScaledVector(smooth[j], -separation * weights[j] * 0.61);
        }
        const grain = barkNoise.get(flat.x * 29 + flat.z * 18, flat.y * 5.1 + flat.z * 21);
        flat.add(delta);
        flat.addScaledVector(direction, grain * 0.008 * (1 - THREE.MathUtils.smoothstep(flat.y, 4, 6)));
        vertices.push(write(flat, direction, u, v));
      }
      rows.push(vertices);
    }
    for (let row = 0; row < steps; row++) {
      for (let column = 0; column < steps - row; column++) {
        const a = rows[row][column], b = rows[row + 1][column], c = rows[row][column + 1];
        index.push(a, b, c);
        if (column + 1 < steps - row) index.push(b, rows[row + 1][column + 1], c);
      }
    }
    if (Math.min(...face.map(p => p.y)) < 4.5) sections.push(face);
  }
  for (let i = 0; i < split; i += 3) {
    if (!trunk.ids.has(original[i])) index.push(original[i], original[i + 1], original[i + 2]);
  }
  const trunkEnd = index.length;

  const branches = [...meshParts(original, pos.count, split)];
  // A low dead branch consists of a two-ring tube and a disconnected cap.
  // The cap duplicates the tube's rim vertices so it can use a different UV chart.
  const coordinate = i => points[i].toArray().join(',');
  const dead = new Set(), tips = new Set(), ends = [];
  for (const part of branches) {
    const ids = [...part.ids];
    if (ids.length !== 10 || ids.some(i => points[i].y > 4.3)) continue;
    const root = new Map(), rim = new Map();
    for (const i of ids) {
      const ring = uv.getY(i) < 0.001 ? root : rim;
      ring.set(coordinate(i), points[i]);
    }
    if (!root.size || !rim.size) continue;
    dead.add(part);
    for (const key of rim.keys()) tips.add(key);
    const center = ring => [...ring.values()].reduce((sum, p) => sum.add(p), new V3()).divideScalar(ring.size);
    const base = center(root), tip = center(rim);
    const radius = base.distanceTo(root.values().next().value);
    const axis = tip.clone().sub(base).normalize();
    const ray = new THREE.Ray(tip.clone().addScaledVector(axis, 0.35), axis.clone().negate());
    const hit = new V3();
    let distance = Infinity;
    for (const face of sections) {
      if (ray.intersectTriangle(...face, false, hit)) distance = Math.min(distance, hit.distanceTo(ray.origin));
    }
    if (distance < 0.37) ends.push({base: ray.at(distance, new V3()), axis, radius, reach: 0.35 - distance});
  }
  for (const part of branches) {
    if (!dead.has(part) && ![...part.ids].some(i => tips.has(coordinate(i)))) {
      for (const i of part.faces) index.push(i);
    }
  }
  const branchEnd = index.length;
  const rng = new Rng(883334);
  for (const end of ends) addSpruceBreak(end, rng, write, index);

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setAttribute('normal', new THREE.Float32BufferAttribute(normals, 3));
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geometry.setAttribute('aExposedWood', new THREE.Float32BufferAttribute(exposed, 1));
  geometry.setIndex(index);
  geometry.addGroup(0, trunkEnd, 0);
  geometry.addGroup(trunkEnd, branchEnd - trunkEnd, 1);
  geometry.addGroup(branchEnd, index.length - branchEnd, 2);
  geometry.computeBoundingBox();
  geometry.computeBoundingSphere();
  return geometry;
}

function addSpruceBreak({base, axis, radius, reach}, rng, write, index) {
  const [side, other] = axes(axis);
  const length = THREE.MathUtils.clamp(reach * rng.range(0.44, 0.86), 0.023, 0.22);
  const width = radius * rng.range(0.65, 0.90);
  const sides = 13, rings = [];
  const radialShape = Array.from({length: sides}, () => rng.range(0.77, 1.25));
  const torn = Array.from({length: sides}, () => rng.range(-0.44, 0.47));
  const twist = rng.range(0, TAU), offset = rng.range(0, 6);
  const rows = [
    {distance: -0.046, width: 1.39, fiber: 0, slope: 0.64},
    {distance: -0.003, width: 1.04, fiber: 0, slope: 0.52},
    {distance: length * 0.48, width: 0.67, fiber: 0, slope: 0.22},
    {distance: length, width: 0.55, fiber: 0.60, slope: 0.89},
    {distance: length - width * 0.13, width: 0.31, fiber: 1, slope: 2.9},
  ];
  for (let j = 0; j < rows.length; j++) {
    const row = rows[j], ring = [];
    for (let i = 0; i <= sides; i++) {
      const k = i % sides, angle = twist + k * TAU / sides;
      const radial = side.clone().multiplyScalar(Math.cos(angle)).addScaledVector(other, Math.sin(angle));
      const distance = row.distance + (j >= 2 ? torn[k] * width * (j >= 3 ? 0.9 : 0.22) : 0);
      const p = base.clone().addScaledVector(axis, distance)
        .addScaledVector(radial, width * row.width * radialShape[k]);
      if (j < 2) p.y += radial.y * width * (j === 0 ? 0.42 : 0.21);
      p.y -= Math.max(distance, 0) ** 2 * 0.68;
      const n = radial.clone().addScaledVector(axis, row.slope).normalize();
      ring.push(write(p, n, offset + i / sides, distance * 4.1, row.fiber));
    }
    rings.push(ring);
    if (j === 0) continue;
    const previous = rings[j - 1];
    for (let i = 0; i < sides; i++) index.push(previous[i], previous[i + 1], ring[i], previous[i + 1], ring[i + 1], ring[i]);
  }
  const end = base.clone().addScaledVector(axis, length - width * 0.18);
  end.y -= length ** 2 * 0.68;
  const center = write(end, axis, offset + 0.5, length * 4.1, 1);
  for (let i = 0; i < sides; i++) index.push(rings[4][i], rings[4][i + 1], center);
}

export function buildSpruceDetail(foliage, {limit = Infinity, maxHeight = 5.55, densityScale = 1, seed = 317832} = {}) {
  const pos = foliage.getAttribute('position'), uv = foliage.getAttribute('uv');
  const original = foliage.index.array;
  const positions = [], normals = [], colors = [], triangles = [];
  const rng = new Rng(seed);
  const twigColor = new THREE.Color('#725642'), needlesA = new THREE.Color('#364a26'), needlesB = new THREE.Color('#637137');
  const write = (p, n, c) => {
    positions.push(p.x, p.y, p.z); normals.push(n.x, n.y, n.z);
    colors.push(c.r, c.g, c.b);
  };

  const twig = (a, b, radius, density, reach) => {
    const axis = b.clone().sub(a), length = axis.length();
    if (length < 0.01) return;
    axis.divideScalar(length);
    const [side, other] = axes(axis);
    const base = positions.length / 3, pigment = twigColor.clone().multiplyScalar(rng.range(0.75, 1.17));
    for (const end of [0, 1]) {
      const point = end ? b : a;
      for (let k = 0; k < 3; k++) {
        const phi = k * TAU / 3;
        const n = side.clone().multiplyScalar(Math.cos(phi)).addScaledVector(other, Math.sin(phi));
        write(point.clone().addScaledVector(n, radius * (end ? 0.40 : 1)), n, pigment);
      }
    }
    for (let k = 0; k < 3; k++) {
      const i = base + k, j = base + (k + 1) % 3;
      triangles.push(i, j, i + 3, j, j + 3, i + 3);
    }
    const count = Math.min(19, Math.max(4, Math.round(Math.max(7, length * density) * densityScale)));
    for (let i = 0; i < count; i++) {
      const t = (i + rng.range(0.02, 0.98)) / count;
      const phi = i * 2.39996 + rng.range(-0.42, 0.42);
      const radial = side.clone().multiplyScalar(Math.cos(phi)).addScaledVector(other, Math.sin(phi));
      const needle = axis.clone().multiplyScalar(rng.range(0.31, 0.89)).add(radial).normalize();
      const [across, face] = axes(needle);
      const foot = a.clone().addScaledVector(axis, t * length).addScaledVector(radial, radius * (1 - t * 0.5));
      const tip = foot.clone().addScaledVector(needle, rng.range(0.013, reach));
      const width = rng.range(0.0011, 0.0023);
      const c = needlesA.clone().lerp(needlesB, 0.14 + 0.36 * t + 0.49 * rng.next());
      const start = positions.length / 3;
      write(foot.clone().addScaledVector(across, width), radial, c);
      write(foot.clone().addScaledVector(across, -width), radial, c);
      write(foot.clone().addScaledVector(face, width * 0.75), radial, c);
      write(tip, radial, c.clone().multiplyScalar(1.08));
      triangles.push(start, start + 3, start + 1, start, start + 2, start + 3, start + 1, start + 3, start + 2);
    }
  };

  let sprays = 0;
  for (const part of meshParts(original, pos.count)) {
    let low = Infinity;
    for (const i of part.ids) low = Math.min(low, pos.getY(i));
    if (low >= maxHeight || rng.chance(0.48)) continue;
    const rows = sortedRows(pos, uv, part.ids);
    if (rows.length < 2) continue;
    const tip = rows[rows.length - 1].at;
    const base = rows[0].at;
    if (base.distanceTo(tip) < 0.055) continue;
    const curve = new THREE.CatmullRomCurve3(rows.map(row => row.at));
    const side = rows[Math.floor(rows.length / 2)].across;
    const width = side.length();
    if (width < 0.025) continue;
    if (sprays++ >= limit) break;
    side.normalize();
    const stemColorLength = rng.range(0.024, 0.034);
    for (let i = 0; i < 4; i++) twig(curve.getPoint(i / 4), curve.getPoint((i + 1) / 4), 0.0018, 91, stemColorLength);
    for (let j = 0; j < 6; j++) {
      const t = (j + 0.8 + rng.range(-0.26, 0.35)) / 7;
      const begin = curve.getPoint(t), direction = curve.getTangentAt(t);
      const spread = Math.min(0.29, width * rng.range(0.25, 0.49)) * (1 - 0.48 * t);
      const turn = side.clone().multiplyScalar(j % 2 ? -1 : 1).addScaledVector(direction, rng.range(0.24, 0.64));
      turn.y -= rng.range(0.07, 0.53);
      turn.normalize();
      const bend = begin.clone().addScaledVector(turn, spread * 0.61);
      const end = begin.clone().addScaledVector(turn, spread).addScaledVector(direction, 0.032);
      twig(begin, bend, 0.0013, 103, stemColorLength);
      twig(bend, end, 0.0008, 111, stemColorLength);
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setAttribute('normal', new THREE.Float32BufferAttribute(normals, 3));
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  geometry.setIndex(triangles);
  geometry.computeBoundingSphere();
  return geometry;
}

export function spruceDetailMaterial() {
  const material = new THREE.MeshStandardMaterial({vertexColors: true, side: THREE.DoubleSide, roughness: 0.82});
  patch(material, {key: 'spruce-study-needles', fragment: [
    ['#include <lights_fragment_end>', `#include <lights_fragment_end>
      vec3 lightView = normalize(mat3(viewMatrix) * uLightDir);
      reflectedLight.indirectDiffuse += diffuseColor.rgb * uLightColor * (0.13 + 0.26 * max(0.0, -dot(normal, lightView)));`],
  ]});
  return material;
}
