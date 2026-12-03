import * as THREE from 'three';

function instanceAttribute(count, size) {
  return new THREE.InstancedBufferAttribute(new Float32Array(count * size), size).setUsage(THREE.DynamicDrawUsage);
}

const instanceMatrix = new THREE.Matrix4();
const instanceBounds = new THREE.Sphere();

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
    const key = `${Math.floor(x / this.tileSize)},${Math.floor(z / this.tileSize)}`;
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
    for (let i = 0; i < this.used; i++) {
      const tile = this.chunks[i];
      tile.bounds.makeEmpty();
      for (let j = 0; j < tile.count; j++) {
        instanceMatrix.fromArray(tile.matrices, j * 16);
        tile.bounds.union(instanceBounds.copy(this.geometry.boundingSphere).applyMatrix4(instanceMatrix));
      }
      // Shader deformation extends past the rest-pose geometry bounds.
      tile.bounds.radius += tile.padding;
    }
  }

  // Static depth materials use the instance transform and the source mesh.
  // Keep the old bounds as well so a removed caster erases its old pixels.
  trackShadowTiles(dirty) {
    if (!this.castShadow || this.customDepthMaterial) return;
    const previous = this.shadowTiles;
    const next = this.shadowTiles = new Map();
    for (const [key, tile] of this.tiles) {
      const old = previous.get(key);
      const matrices = tile.matrices.subarray(0, tile.count * 16);
      if (old && old.matrices.length === matrices.length && matrices.every((value, i) => value === old.matrices[i])) {
        next.set(key, old);
      } else {
        const bounds = tile.bounds.getBoundingBox(new THREE.Box3());
        next.set(key, {matrices: matrices.slice(), bounds});
        if (old) dirty(old.bounds);
        dirty(bounds);
      }
    }
    for (const [key, old] of previous) if (!next.has(key)) dirty(old.bounds);
  }

  prepare(frustum, pass) {
    const selected = this.selection;
    selected.length = 0;
    const planes = this.edgePlanes;
    let count = 0;
    for (let i = 0; i < this.used; i++) {
      const tile = this.chunks[i];
      planes.length = 0;
      if (frustum) {
        if (!frustum.intersectsSphere(tile.bounds)) continue;
        for (const plane of frustum.planes) {
          if (plane.distanceToPoint(tile.bounds.center) < tile.bounds.radius) planes.push(plane);
        }
      }
      if (planes.length === 0) {
        selected.push(i, 0, tile.count);
        count += tile.count;
        continue;
      }
      // Merge consecutive visible instances so the upload is still a bulk copy.
      let start = -1;
      for (let j = 0; j < tile.count; j++) {
        if (intersectsInstance(tile.matrices, j * 16, this.localCentre, this.localHalf, planes, tile.padding + 0.01)) {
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

    let drawable = this.drawables[pass];
    if (count === 0) {
      if (drawable) drawable.mesh.visible = false;
      return;
    }
    if (!drawable) {
      const mesh = this.createMesh(count);
      mesh.name = this.name;
      mesh.castShadow = pass === 'shadow';
      mesh.receiveShadow = this.receiveShadow;
      mesh.customDepthMaterial = this.customDepthMaterial;
      mesh.userData.staticShadow = !this.customDepthMaterial;
      mesh.frustumCulled = false;
      mesh.boundingSphere = new THREE.Sphere();
      drawable = this.drawables[pass] = {mesh, revision: -1, ranges: []};
      this.group.add(mesh);
    }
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
