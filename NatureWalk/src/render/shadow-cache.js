import * as THREE from 'three';
import {setRegionFrustum} from './frustum-region.js';

const BORDER_METRES = 8;
const MAX_DEPTH_SHIFT = 1.8;
const staticCaster = object => object.userData.staticShadow === true;
const movingCaster = object => object.userData.staticShadow !== true;

// Cache an overscanned directional shadow map at the original world units
// per texel. A frame copies its window of both attachments, then draws the
// moving casters against that same depth buffer.
export class ShadowCache {
  constructor(renderer, light, prepareBatches, hideBatches) {
    this.renderer = renderer;
    this.light = light;
    this.prepareBatches = prepareBatches;
    this.hideBatches = hideBatches;
    this.enabled = true;
    this.valid = false;
    this.staticMap = null;
    this.basis = new THREE.Matrix4();
    this.inverse = new THREE.Matrix4();
    this.currentBasis = new THREE.Matrix4();
    this.orientation = new THREE.Quaternion();
    this.currentOrientation = new THREE.Quaternion();
    this.origin = new THREE.Vector3();
    this.direction = new THREE.Vector3();
    this.currentDirection = new THREE.Vector3();
    this.target = new THREE.Vector3();
    this.position = new THREE.Vector3();
    this.centre = new THREE.Vector3();
    this.anchor = new THREE.Vector3();
    this.frame = new THREE.Vector3();
    this.dirty = [];
    this.region = new THREE.Vector4();
    this.regionFrustum = new THREE.Frustum();
    this.regionTransform = new THREE.Matrix4();
    this.viewProjection = new THREE.Matrix4();
    this.localBounds = new THREE.Box3();
    this.rotationDelta = new THREE.Matrix4();
    this.corner = new THREE.Vector3();
    this.rotated = new THREE.Vector3();
    this.staticPasses = 0;
    this.partialPasses = 0;
    this.movingPasses = 0;
    this.cacheHits = 0;
    this.copyWindow = destination => this.copy(destination);
    this.markDirty = box => { if (this.valid) this.dirty.push(box); };
  }

  invalidate() { this.valid = false; this.dirty.length = 0; }

  locate(texelX, texelY) {
    this.frame.copy(this.target).applyMatrix4(this.inverse);
    this.frame.x = Math.round(this.frame.x / texelX);
    this.frame.y = Math.round(this.frame.y / texelY);
  }

  place(x, y, z, texelX, texelY) {
    const light = this.light;
    this.centre.set(x * texelX, y * texelY, z).applyMatrix4(this.basis);
    light.target.position.copy(this.centre);
    light.position.copy(this.centre).addScaledVector(this.direction, this.distance);
    light.target.updateMatrixWorld();
    light.updateMatrixWorld();
  }

  draw(native, lights, scene, camera, mode, options, region = null) {
    const shadowMap = this.renderer.shadowMap;
    const shadow = this.light.shadow;
    shadow.updateMatrices(this.light);
    let frustum = lights.length === 1 ? shadow.getFrustum() : null;
    if (region) {
      const view = shadow.camera;
      this.viewProjection.multiplyMatrices(view.projectionMatrix, view.matrixWorldInverse);
      frustum = setRegionFrustum(this.regionFrustum, this.viewProjection, this.staticMap, region, this.regionTransform);
    }
    this.prepareBatches(mode, frustum);
    try {
      native.call(shadowMap, lights, scene, camera, options);
    } finally {
      this.hideBatches();
    }
  }

  rotationExceeds(left, right, bottom, top, loZ, hiZ, tolerance) {
    const radius = Math.hypot(Math.max(-left, right), Math.max(-bottom, top), Math.max(-loZ, hiZ));
    if (this.orientation.angleTo(this.currentOrientation) * radius < tolerance) return false;
    // The exact displacement over a box is bounded by its corners. A turn
    // about one axis does not move points along that axis.
    this.rotationDelta.copy(this.currentBasis).transpose().multiply(this.basis);
    const limit = tolerance * tolerance;
    for (const x of [left, right]) for (const y of [bottom, top]) for (const z of [loZ, hiZ]) {
      this.corner.set(x, y, z);
      if (this.rotated.copy(this.corner).applyMatrix4(this.rotationDelta).distanceToSquared(this.corner) >= limit) return true;
    }
    return false;
  }

  dirtyRegion(left, bottom, near, far, padX, padY, texelX, texelY) {
    const {width, height} = this.staticMap;
    const x0 = this.anchor.x + left / texelX - padX;
    const y0 = this.anchor.y + bottom / texelY - padY;
    const z0 = this.anchor.z + this.distance - far, z1 = this.anchor.z + this.distance - near;
    let loX = width, loY = height, hiX = 0, hiY = 0;
    for (const box of this.dirty) {
      const {min, max} = this.localBounds.copy(box).applyMatrix4(this.inverse);
      if (max.z < z0 || min.z > z1) continue;
      const x = Math.max(0, Math.floor(min.x / texelX - x0) - 2);
      const y = Math.max(0, Math.floor(min.y / texelY - y0) - 2);
      const right = Math.min(width, Math.ceil(max.x / texelX - x0) + 2);
      const top = Math.min(height, Math.ceil(max.y / texelY - y0) + 2);
      if (x >= right || y >= top) continue;
      loX = Math.min(loX, x); loY = Math.min(loY, y);
      hiX = Math.max(hiX, right); hiY = Math.max(hiY, top);
    }
    return hiX > loX && hiY > loY ? this.region.set(loX, loY, hiX - loX, hiY - loY) : null;
  }

  drawStatic(native, lights, scene, camera, view, shadow, bounds, padX, padY, texelX, texelY, region) {
    const {left, right, bottom, top, width, height} = bounds;
    const target = shadow.map;
    const atlas = this.staticMap;
    shadow.map = atlas;
    shadow.mapSize.set(atlas.width, atlas.height);
    view.left = left - padX * texelX; view.right = right + padX * texelX;
    view.bottom = bottom - padY * texelY; view.top = top + padY * texelY;
    view.updateProjectionMatrix();
    if (region) atlas.scissor.copy(region);
    atlas.scissorTest = !!region;
    const include = region ? object => staticCaster(object) &&
      (!object.frustumCulled || this.regionFrustum.intersectsObject(object)) : staticCaster;
    try {
      this.place(this.anchor.x, this.anchor.y, this.anchor.z, texelX, texelY);
      this.draw(native, lights, scene, camera, 'static', {include}, region);
      this.staticPasses++;
      if (region) this.partialPasses++;
      this.valid = true;
      this.dirty.length = 0;
    } finally {
      atlas.scissorTest = false;
      shadow.map = target;
      shadow.mapSize.set(width, height);
      view.left = left; view.right = right; view.bottom = bottom; view.top = top;
      view.updateProjectionMatrix();
    }
  }

  render(native, lights, scene, camera) {
    const renderer = this.renderer;
    const shadowMap = renderer.shadowMap;
    if (!shadowMap.enabled || (!shadowMap.autoUpdate && !shadowMap.needsUpdate) || !lights.length) return;
    const light = this.light;
    const shadow = light.shadow;
    if (!shadow.autoUpdate && !shadow.needsUpdate && lights.length === 1) return;
    const view = shadow.camera;
    const {left, right, bottom, top, near, far} = view;
    const {x: width, y: height} = shadow.mapSize;
    const limit = renderer.capabilities.maxTextureSize;
    const packedDepth = shadowMap.type === THREE.PCFSoftShadowMap || shadowMap.type === THREE.PCFShadowMap;
    if (!this.enabled || !packedDepth || lights.length !== 1 || lights[0] !== light ||
        !view.isOrthographicCamera || view.zoom !== 1 || view.view?.enabled || width > limit || height > limit) {
      this.invalidate();
      this.draw(native, lights, scene, camera, 'all');
      return;
    }
    if (shadow.map && (shadow.map.width !== width || shadow.map.height !== height)) shadow.map.setSize(width, height);

    const texelX = (right - left) / width, texelY = (top - bottom) / height;
    const padX = Math.min(Math.ceil(BORDER_METRES / texelX), Math.floor((limit - width) / 2));
    const padY = Math.min(Math.ceil(BORDER_METRES / texelY), Math.floor((limit - height) / 2));
    const signature = `${left},${right},${bottom},${top},${near},${far},${width},${height},${camera.layers.mask}`;
    this.position.copy(light.position);
    this.target.copy(light.target.position);
    this.currentDirection.subVectors(this.position, this.target);
    const distance = this.currentDirection.length();
    this.currentDirection.divideScalar(distance);
    this.currentBasis.lookAt(this.currentDirection, this.origin, view.up);
    this.currentOrientation.setFromRotationMatrix(this.currentBasis);
    this.locate(texelX, texelY);
    // Rebuild before rotation can move any part of the map by half a texel.
    const rebuild = !this.valid || signature !== this.signature || Math.abs(distance - this.distance) > 0.001 ||
      this.rotationExceeds(left - padX * texelX, right + padX * texelX, bottom - padY * texelY, top + padY * texelY,
        distance - far - MAX_DEPTH_SHIFT, distance - near + MAX_DEPTH_SHIFT, Math.min(texelX, texelY) * 0.45) ||
      Math.abs(this.frame.x - this.anchor.x) > padX ||
      Math.abs(this.frame.y - this.anchor.y) > padY || Math.abs(this.frame.z - this.anchor.z) > MAX_DEPTH_SHIFT;

    try {
      if (rebuild) {
        this.basis.copy(this.currentBasis);
        this.inverse.copy(this.basis).transpose();
        this.orientation.copy(this.currentOrientation);
        this.direction.copy(this.currentDirection);
        this.distance = distance;
        this.locate(texelX, texelY);
        this.anchor.copy(this.frame);
        this.signature = signature;
        if (!this.staticMap) {
          this.staticMap = new THREE.WebGLRenderTarget(width + 2 * padX, height + 2 * padY,
            {magFilter: THREE.NearestFilter, minFilter: THREE.NearestFilter});
        } else this.staticMap.setSize(width + 2 * padX, height + 2 * padY);

      }
      const region = !rebuild && this.dirty.length ? this.dirtyRegion(left, bottom, near, far, padX, padY, texelX, texelY) : null;
      if (rebuild || region) {
        const bounds = {left, right, bottom, top, width, height};
        this.drawStatic(native, lights, scene, camera, view, shadow, bounds, padX, padY, texelX, texelY, region);
      } else {
        this.dirty.length = 0;
        this.cacheHits++;
      }

      this.offsetX = padX + this.frame.x - this.anchor.x;
      this.offsetY = padY + this.frame.y - this.anchor.y;
      // A shared depth origin lets the cached and moving casters depth-test
      // together without repacking or rounding the stored depths.
      this.place(this.frame.x, this.frame.y, this.anchor.z, texelX, texelY);
      shadowMap.needsUpdate = true;
      shadow.needsUpdate = true;
      this.draw(native, lights, scene, camera, 'moving', {include: movingCaster, initialize: this.copyWindow});
      this.movingPasses++;
    } finally {
      light.position.copy(this.position);
      light.target.position.copy(this.target);
      light.updateMatrixWorld();
      light.target.updateMatrixWorld();
    }
  }

  copy(destination) {
    const r = this.renderer, gl = r.getContext();
    // Both are Three's non-multisampled RGBA8 shadow targets with depth buffers.
    const src = r.properties.get(this.staticMap).__webglFramebuffer;
    const dst = r.properties.get(destination).__webglFramebuffer;
    const {width, height} = destination;
    r.state.bindFramebuffer(gl.READ_FRAMEBUFFER, src);
    try {
      gl.blitFramebuffer(this.offsetX, this.offsetY, this.offsetX + width, this.offsetY + height,
        0, 0, width, height, gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT, gl.NEAREST);
    } finally {
      r.state.bindFramebuffer(gl.READ_FRAMEBUFFER, dst);
    }
  }

  dispose() { this.staticMap?.dispose(); }
}
