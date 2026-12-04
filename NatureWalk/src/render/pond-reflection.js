// One reusable planar reflection for the most prominent still-water body.
// The mirror camera clips at the water plane, so submerged geometry is
// shown by the main pass through the shallows, never by the reflection.
import * as THREE from 'three';

const MIN_SAMPLE_W = 0.001; // Same near limit as the pond's sampling shader.

export class PondReflection {
  constructor() {
    this.camera = new THREE.PerspectiveCamera();
    this.matrix = new THREE.Matrix4();
    this.frustum = new THREE.Frustum();
    this.selectProjection = new THREE.Matrix4();
    this.plane = new THREE.Plane(new THREE.Vector3(0, 1, 0));
    this.clip = new THREE.Vector4();
    this.corner = new THREE.Vector4();
    this.forward = new THREE.Vector3();
    this.up = new THREE.Vector3();
    this.look = new THREE.Vector3();
    this.region = new THREE.Vector4();
    this.corners = Array.from({length: 8}, () => new THREE.Vector4());
    this.intersection = new THREE.Vector4();
    this.body = null;
    this.previous = null;
    this.lastTime = -Infinity;
    this.lastPosition = new THREE.Vector3();
    this.lastRotation = new THREE.Quaternion();
    this.target = null;
    this.texture = {value: null};
    this.renderCount = 0;
  }

  choose(meshes, camera, economical) {
    let body = null, best = Infinity;
    for (const mesh of meshes) {
      const p = mesh.userData.pond;
      if (!p || camera.position.y <= p.level + 0.05 || !this.frustum.intersectsSphere(mesh.geometry.boundingSphere)) continue;
      const range = Math.hypot(camera.position.x - p.x, camera.position.z - p.z);
      const bankRange = Math.max(0, range - p.maxRadius);
      if (bankRange > (economical ? 13 : 32) || camera.position.y - p.level > (economical ? 6 : 22)) continue;
      const score = bankRange + range * 0.22 - Math.min(5, p.radius * 0.21);
      if (score < best) { body = mesh; best = score; }
    }
    return body;
  }

  sampleRegion(mesh, width, height) {
    const geometry = mesh.geometry;
    if (!geometry.boundingBox) geometry.computeBoundingBox();
    const {min, max} = geometry.boundingBox;
    // Project the entire pond, including points that may be revealed while
    // this reflection is reused. Vertical padding covers the surface waves.
    let loX = Infinity, loY = Infinity, hiX = -Infinity, hiY = -Infinity;
    const include = c => {
      const x = 0.5 + 0.5 * c.x / c.w, y = 0.5 + 0.5 * c.y / c.w;
      loX = Math.min(loX, x); loY = Math.min(loY, y);
      hiX = Math.max(hiX, x); hiY = Math.max(hiY, y);
    };
    for (let i = 0; i < 8; i++) {
      const c = this.corners[i].set(i & 1 ? max.x : min.x, i & 2 ? max.y + 0.006 : min.y - 0.006,
        i & 4 ? max.z : min.z, 1).applyMatrix4(this.matrix);
      if (c.w >= MIN_SAMPLE_W) include(c);
    }
    // Points behind the mirror camera have zero weight. Clip intersecting
    // edges before the perspective divide to bound the remaining points.
    for (let i = 0; i < 8; i++) for (const axis of [1, 2, 4]) {
      if (i & axis) continue;
      const a = this.corners[i], b = this.corners[i | axis];
      if ((a.w < MIN_SAMPLE_W) === (b.w < MIN_SAMPLE_W)) continue;
      const c = this.intersection.copy(a).lerp(b, (MIN_SAMPLE_W - a.w) / (b.w - a.w));
      c.w = MIN_SAMPLE_W;
      include(c);
    }
    // Wind and rain can displace a pond sample by up to 0.037 UV. Leave
    // additional room for the four taps and bilinear texture filtering.
    const x = Math.max(0, Math.floor((loX - 0.05) * width) - 2);
    const y = Math.max(0, Math.floor((loY - 0.05) * height) - 2);
    const right = Math.min(width, Math.ceil((hiX + 0.05) * width) + 2);
    const top = Math.min(height, Math.ceil((hiY + 0.05) * height) + 2);
    if (right <= x || top <= y || (right - x === width && top - y === height)) return null;
    return this.region.set(x, y, right - x, top - y);
  }

  prepare(renderer, scene, camera, waterGroup, meshes, time, width, height, hdr, economical = false, prepareView) {
    camera.updateMatrixWorld();
    // Keep the sampling matrix intact while looking for a visible pond.
    this.frustum.setFromProjectionMatrix(this.selectProjection.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const surface = this.choose(meshes, camera, economical);
    const body = surface?.userData.pond || null;
    this.body = body;
    if (!body) { this.previous = null; return; }

    const scale = Math.min(economical ? 0.38 : 0.57, (economical ? 248 : 520) / Math.max(width, height));
    const w = Math.max(1, Math.round(width * scale)), h = Math.max(1, Math.round(height * scale));
    const changed = body !== this.previous || !this.target || this.target.width !== w || this.target.height !== h || time < this.lastTime;
    const moved = camera.position.distanceToSquared(this.lastPosition) > 0.0144 || camera.quaternion.angleTo(this.lastRotation) > 0.016;
    const age = time - this.lastTime;
    if (!changed && age < (economical ? (moved ? 0.27 : 0.72) : (moved ? 0.16 : 0.40))) return;
    if (!this.target) {
      this.target = new THREE.WebGLRenderTarget(w, h, {type: hdr ? THREE.HalfFloatType : THREE.UnsignedByteType});
      this.texture.value = this.target.texture;
    } else if (this.target.width !== w || this.target.height !== h) this.target.setSize(w, h);

    const mirror = this.camera;
    mirror.position.copy(camera.position);
    mirror.position.y = 2 * body.level - camera.position.y;
    camera.getWorldDirection(this.forward);
    this.forward.y *= -1;
    this.up.copy(camera.up).applyQuaternion(camera.quaternion);
    this.up.y *= -1;
    mirror.up.copy(this.up);
    mirror.lookAt(this.look.copy(mirror.position).add(this.forward));
    mirror.near = camera.near;
    mirror.far = camera.far;
    mirror.layers.mask = camera.layers.mask;
    mirror.projectionMatrix.copy(camera.projectionMatrix);
    mirror.updateMatrixWorld();
    this.clipAtWater(mirror, body.level);
    this.matrix.multiplyMatrices(mirror.projectionMatrix, mirror.matrixWorldInverse);
    const region = this.sampleRegion(surface, w, h);
    if (region) this.target.scissor.copy(region);
    this.target.scissorTest = !!region;

    const currentTarget = renderer.getRenderTarget();
    const autoShadow = renderer.shadowMap.autoUpdate, requestedShadow = renderer.shadowMap.needsUpdate;
    const visible = waterGroup.visible;
    waterGroup.visible = false;
    const detail = economical ? scene.children.filter(object => object.visible && (object.name.startsWith('grass')
      || object.name === 'Curled fallen leaves' || object.name === 'Loose needles' || object.name === 'Wood sorrel carpet'
      || object.name === 'Moss tips')) : [];
    for (const object of detail) object.visible = false;
    renderer.shadowMap.autoUpdate = renderer.shadowMap.needsUpdate = false;
    try {
      prepareView?.(mirror, this.target, region);
      renderer.setRenderTarget(this.target);
      renderer.clear();
      renderer.render(scene, mirror);
    } finally {
      waterGroup.visible = visible;
      for (const object of detail) object.visible = true;
      renderer.shadowMap.autoUpdate = autoShadow;
      renderer.shadowMap.needsUpdate = requestedShadow;
      renderer.setRenderTarget(currentTarget);
      this.target.scissorTest = false;
    }
    this.previous = body;
    this.lastPosition.copy(camera.position);
    this.lastRotation.copy(camera.quaternion);
    this.lastTime = time;
    this.renderCount++;
  }

  clipAtWater(camera, level) {
    // Oblique near plane. Preserve screen X and Y so a point on the water
    // samples the same pixel from the reflected view.
    this.plane.normal.set(0, 1, 0);
    this.plane.constant = -level - 0.012;
    this.plane.applyMatrix4(camera.matrixWorldInverse);
    const n = this.plane.normal;
    this.clip.set(n.x, n.y, n.z, this.plane.constant);
    const p = camera.projectionMatrix.elements;
    this.corner.set((Math.sign(n.x) + p[8]) / p[0], (Math.sign(n.y) + p[9]) / p[5], -1, (1 + p[10]) / p[14]);
    this.clip.multiplyScalar(2 / this.clip.dot(this.corner));
    p[2] = this.clip.x; p[6] = this.clip.y; p[10] = this.clip.z + 1; p[14] = this.clip.w;
    camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
  }

  dispose() {
    this.target?.dispose();
    this.texture.value = null;
  }
}
