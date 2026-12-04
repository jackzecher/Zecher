import * as THREE from 'three';

function instanceAttribute(count, size) {
  return new THREE.InstancedBufferAttribute(new Float32Array(count * size), size).setUsage(THREE.DynamicDrawUsage);
}


function intersectsInstance(m, i, centre, half, planes, padding) {
  const x = m[i + 12] + m[i] * centre.x + m[i + 4] * centre.y + m[i + 8] * centre.z;
  const y = m[i + 13] + m[i + 1] * centre.x + m[i + 5] * centre.y + m[i + 9] * centre.z;
  const z = m[i + 14] + m[i + 2] * centre.x + m[i + 6] * centre.y + m[i + 10] * centre.z;
  for (const {normal: n, constant} of planes) {
    const radius = Math.abs(n.x * m[i] + n.y * m[i + 1] + n.z * m[i + 2]) * half.x +
      Math.abs(n.x * m[i + 4] + n.y * m[i + 5] + n.z * m[i + 6]) * half.y +
      Math.abs(n.x * m[i + 8] + n.y * m[i + 9] + n.z * m[i + 10]) * half.z;
    if (n.x * x + n.y * y + n.z * z + constant < -radius - padding) return false;
  }
  return true;
}

function sameValues(a, b) {
  if (a.length !== b.length) return false;
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return false;
  return true;
}

// Whether a list of instance matrices holds one at the same place as list
// `from` at offset `i`. Placements never move, so position identifies them.
function holds(list, from, i) {
  const x = from[i + 12], y = from[i + 13], z = from[i + 14];
  for (let j = 0; j < list.length; j += 16) {
    if (list[j + 12] === x && list[j + 14] === z && list[j + 13] === y) return true;
  }
  return false;
}

let batches = 0;

// Tiles keep their own bounds. After culling, the surviving instances share
// one draw per model and material group in each render pass.
export class InstanceBatches {
  constructor(group, geometry, material, attribute, tileSize, capacity) {
    this.group = group;
    this.geometry = geometry;
    this.material = material;
    this.attribute = attribute;
    this.tileSize = tileSize;
    this.capacity = Math.min(capacity, 8);
    this.castShadow = true;
    this.receiveShadow = true;
    this.name = '';
    this.tiles = new Map();
    this.chunks = [];
    this.used = 0;
    this.revision = 0;
    this.drawables = {};
    this.selection = [];
    this.edgePlanes = [];
    this.shadowTiles = new Map();
    this.corner = new THREE.Vector3();
    // Where this model's instances start when a pass is split into parts,
    // so models with few instances do not all land in the same part.
    this.stagger = batches++;
    if (!geometry.boundingSphere) geometry.computeBoundingSphere();
    if (!geometry.boundingBox) geometry.computeBoundingBox();
    this.localCentre = geometry.boundingBox.getCenter(new THREE.Vector3());
    this.localHalf = geometry.boundingBox.getSize(new THREE.Vector3()).multiplyScalar(0.5);
  }

  begin() {
    this.tiles.clear();
    this.used = 0;
  }

  acquire(x, z, padding) {
    // A numeric key: a string per instance per refresh fed the collector.
    const key = Math.floor(x / this.tileSize) * 1048576 + Math.floor(z / this.tileSize);
    let tile = this.tiles.get(key);
    if (!tile) {
      if (this.used === this.chunks.length) {
        this.chunks.push({matrices: new Float32Array(this.capacity * 16), data: new Float32Array(this.capacity * 4),
          bounds: new THREE.Sphere(), count: 0, padding: 0});
      }
      tile = this.chunks[this.used++];
      tile.count = 0;
      tile.padding = 0;
      this.tiles.set(key, tile);
    }
    tile.padding = Math.max(tile.padding, padding);
    if (tile.count * 16 === tile.matrices.length) {
      const matrices = new Float32Array(tile.matrices.length * 2);
      const data = new Float32Array(tile.data.length * 2);
      matrices.set(tile.matrices); data.set(tile.data);
      tile.matrices = matrices; tile.data = data;
    }
    return tile;
  }

  resize(mesh, capacity) {
    mesh.instanceMatrix = instanceAttribute(capacity, 16);
    mesh.geometry.setAttribute(this.attribute, instanceAttribute(capacity, 4));
  }

  createMesh(capacity) {
    const source = this.geometry;
    const geometry = new THREE.BufferGeometry();
    geometry.setIndex(source.index);
    for (const [name, data] of Object.entries(source.attributes)) {
      if (name !== this.attribute) geometry.setAttribute(name, data);
    }
    geometry.setAttribute(this.attribute, instanceAttribute(capacity, 4));
    geometry.boundingSphere = source.boundingSphere;
    geometry.setDrawRange(source.drawRange.start, source.drawRange.count);
    for (const {start, count, materialIndex} of source.groups) geometry.addGroup(start, count, materialIndex);

    const mesh = new THREE.InstancedMesh(geometry, this.material, capacity);
    mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    return mesh;
  }

  finish() {
    this.revision++;
    const {center: c, radius: r} = this.geometry.boundingSphere;
    for (let i = 0; i < this.used; i++) {
      const tile = this.chunks[i], m = tile.matrices;
      // Box around each instance's bounding sphere, then a sphere around the
      // box: slightly looser than an exact union and far cheaper.
      let x0 = Infinity, y0 = Infinity, z0 = Infinity, x1 = -Infinity, y1 = -Infinity, z1 = -Infinity;
      for (let o = 0, end = tile.count * 16; o < end; o += 16) {
        const x = m[o + 12] + m[o] * c.x + m[o + 4] * c.y + m[o + 8] * c.z;
        const y = m[o + 13] + m[o + 1] * c.x + m[o + 5] * c.y + m[o + 9] * c.z;
        const z = m[o + 14] + m[o + 2] * c.x + m[o + 6] * c.y + m[o + 10] * c.z;
        const scale = Math.sqrt(Math.max(m[o] * m[o] + m[o + 1] * m[o + 1] + m[o + 2] * m[o + 2],
          m[o + 4] * m[o + 4] + m[o + 5] * m[o + 5] + m[o + 6] * m[o + 6],
          m[o + 8] * m[o + 8] + m[o + 9] * m[o + 9] + m[o + 10] * m[o + 10]));
        const e = r * scale;
        if (x - e < x0) x0 = x - e; if (x + e > x1) x1 = x + e;
        if (y - e < y0) y0 = y - e; if (y + e > y1) y1 = y + e;
        if (z - e < z0) z0 = z - e; if (z + e > z1) z1 = z + e;
      }
      if (tile.count === 0) { tile.bounds.makeEmpty(); continue; }
      tile.bounds.center.set((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2);
      // Shader deformation extends past the rest-pose geometry bounds.
      tile.bounds.radius = Math.hypot(x1 - x0, y1 - y0, z1 - z0) / 2 + tile.padding;
    }
  }

  // Static depth materials use the instance transform and the source mesh.
  // Only the casters that appeared or went away are marked, so a removed
  // caster erases its old pixels and a reordered tile redraws nothing.
  trackShadowTiles(dirty) {
    if (!this.castShadow || this.customDepthMaterial) return;
    const previous = this.shadowTiles;
    const next = this.shadowTiles = new Map();
    for (const [key, tile] of this.tiles) {
      const old = previous.get(key);
      const matrices = tile.matrices.subarray(0, tile.count * 16);
      if (old && sameValues(old.matrices, matrices)) {
        next.set(key, old);
      } else {
        const now = {matrices: matrices.slice(), padding: tile.padding};
        next.set(key, now);
        this.markChanges(old, now, dirty);
      }
    }
    for (const [key, old] of previous) if (!next.has(key)) this.markChanges(old, null, dirty);
  }

  markChanges(before, after, dirty) {
    const box = new THREE.Box3();
    const {center: c, radius: r} = this.geometry.boundingSphere;
    const add = (m, i, padding) => {
      const scale = Math.sqrt(Math.max(m[i] * m[i] + m[i + 1] * m[i + 1] + m[i + 2] * m[i + 2],
        m[i + 4] * m[i + 4] + m[i + 5] * m[i + 5] + m[i + 6] * m[i + 6],
        m[i + 8] * m[i + 8] + m[i + 9] * m[i + 9] + m[i + 10] * m[i + 10]));
      const e = r * scale + padding;
      const x = m[i + 12] + m[i] * c.x + m[i + 4] * c.y + m[i + 8] * c.z;
      const y = m[i + 13] + m[i + 1] * c.x + m[i + 5] * c.y + m[i + 9] * c.z;
      const z = m[i + 14] + m[i + 2] * c.x + m[i + 6] * c.y + m[i + 10] * c.z;
      box.expandByPoint(this.corner.set(x - e, y - e, z - e)).expandByPoint(this.corner.set(x + e, y + e, z + e));
    };
    // Matching is quadratic in a tile's size; a crowded tile is marked whole.
    const crowded = (before?.matrices.length ?? 0) + (after?.matrices.length ?? 0) > 16 * 256;
    for (const [list, other] of [[before, after], [after, before]]) {
      if (!list) continue;
      const m = list.matrices;
      for (let i = 0; i < m.length; i += 16) if (crowded || !other || !holds(other.matrices, m, i)) add(m, i, list.padding);
    }
    if (!box.isEmpty()) dirty(box);
  }

  // Draw one off-screen instance in this pass so its shader is compiled
  // while loading instead of the first time this model comes into view.
  warm(pass) {
    const drawable = this.drawable(pass, 1);
    const {mesh} = drawable;
    mesh.visible = true;
    mesh.count = 1;
    mesh.instanceMatrix.array.set([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, -1e5, 0, 1]);
    mesh.instanceMatrix.clearUpdateRanges();
    mesh.instanceMatrix.needsUpdate = true;
    drawable.revision = -1;
  }

  drawable(pass, count) {
    let drawable = this.drawables[pass];
    if (!drawable) {
      const mesh = this.createMesh(count);
      mesh.name = this.name;
      mesh.castShadow = pass === 'shadow';
      mesh.receiveShadow = this.receiveShadow;
      mesh.customDepthMaterial = this.customDepthMaterial;
      mesh.userData.staticShadow = !this.customDepthMaterial;
      mesh.userData.batched = true;
      mesh.frustumCulled = false;
      mesh.boundingSphere = new THREE.Sphere();
      drawable = this.drawables[pass] = {mesh, revision: -1, ranges: []};
      this.group.add(mesh);
    }
    return drawable;
  }

  // With a part, only every part.count-th instance is drawn, the rest in
  // the other parts of the same pass.
  prepare(frustum, pass, part = null) {
    if (this.warming) { this.warm(pass); return; }
    const selected = this.selection;
    selected.length = 0;
    const planes = this.edgePlanes;
    let count = 0, first = this.stagger;
    for (let i = 0; i < this.used; i++) {
      const tile = this.chunks[i];
      const base = first;
      first += tile.count;
      planes.length = 0;
      if (frustum) {
        if (!frustum.intersectsSphere(tile.bounds)) continue;
        for (const plane of frustum.planes) {
          if (plane.distanceToPoint(tile.bounds.center) < tile.bounds.radius) planes.push(plane);
        }
      }
      if (planes.length === 0 && !part) {
        selected.push(i, 0, tile.count);
        count += tile.count;
        continue;
      }
      // Merge consecutive visible instances so the upload is still a bulk copy.
      let start = -1;
      for (let j = 0; j < tile.count; j++) {
        if ((!part || (base + j) % part.count === part.index) && (planes.length === 0 ||
            intersectsInstance(tile.matrices, j * 16, this.localCentre, this.localHalf, planes, tile.padding + 0.01))) {
          if (start < 0) start = j;
        } else if (start >= 0) {
          selected.push(i, start, j - start);
          count += j - start;
          start = -1;
        }
      }
      if (start >= 0) {
        selected.push(i, start, tile.count - start);
        count += tile.count - start;
      }
    }

    if (count === 0) {
      if (this.drawables[pass]) this.drawables[pass].mesh.visible = false;
      return;
    }
    const drawable = this.drawable(pass, count);
    const {mesh} = drawable;
    mesh.visible = true;
    if (drawable.revision === this.revision && drawable.ranges.length === selected.length &&
        selected.every((value, i) => drawable.ranges[i] === value)) return;

    drawable.revision = this.revision;
    drawable.ranges.length = selected.length;
    if (mesh.instanceMatrix.count < count) this.resize(mesh, Math.max(count, mesh.instanceMatrix.count * 2));
    mesh.count = count;
    mesh.boundingSphere.makeEmpty();
    const data = mesh.geometry.getAttribute(this.attribute);
    let offset = 0;
    for (let i = 0; i < selected.length; i += 3) {
      const index = drawable.ranges[i] = selected[i];
      const start = drawable.ranges[i + 1] = selected[i + 1];
      const length = drawable.ranges[i + 2] = selected[i + 2];
      const tile = this.chunks[index];
      mesh.instanceMatrix.array.set(tile.matrices.subarray(start * 16, (start + length) * 16), offset * 16);
      data.array.set(tile.data.subarray(start * 4, (start + length) * 4), offset * 4);
      if (i === 0 || index !== selected[i - 3]) mesh.boundingSphere.union(tile.bounds);
      offset += length;
    }
    mesh.instanceMatrix.clearUpdateRanges();
    mesh.instanceMatrix.addUpdateRange(0, count * 16);
    mesh.instanceMatrix.needsUpdate = true;
    data.clearUpdateRanges();
    data.addUpdateRange(0, count * 4);
    data.needsUpdate = true;
  }

  hide(pass) { if (this.drawables[pass]) this.drawables[pass].mesh.visible = false; }

  hideShadow() { this.hide('shadow'); }

  dispose() {
    for (const {mesh} of Object.values(this.drawables)) {
      this.group.remove(mesh);
      mesh.dispose();
      mesh.geometry.dispose();
    }
    this.geometry.dispose();
  }
}
