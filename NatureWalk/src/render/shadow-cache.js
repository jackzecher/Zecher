import * as THREE from 'three';

const BORDER_METRES = 8;
// The light camera's depth range has well over 100 m of slack either side,
// so the cached map can stay anchored through several metres of depth.
const MAX_DEPTH_SHIFT = 8;
// Casters and the ground they shade lie within this depth of the walker, so
// the sun's movement is measured there, not at the ends of the depth range.
const REACH_METRES = 100;
// A replacement map is drawn over several frames, a share of the casters at
// a time, and depth-tested together. Walking, the moving sun and changing
// casters never redraw the whole map in one frame.
const PARTS = 8;
// A replacement starts at half the walking and depth limits and at the
// usual sun-angle limit. While it is drawn, the current map may run on to
// this many times that angle before it is redrawn at once.
const ROTATION_SLACK = 3;
const ORIGIN = new THREE.Vector3();
const staticCaster = object => object.userData.staticShadow === true;
const movingCaster = object => object.userData.staticShadow !== true;
const keep = () => {};

// One cached map and the light frame it was drawn in. The frame turns about
// its own origin near the walker, not the world's: turning about a point a
// kilometre away would shift the texel grid under the walker by whole
// texels, and every replacement map would visibly jump.
class Layer {
  constructor() {
    this.map = null;
    this.origin = new THREE.Vector3();
    this.step = new THREE.Vector3();
    this.basis = new THREE.Matrix4();
    this.inverse = new THREE.Matrix4();
    this.orientation = new THREE.Quaternion();
    this.direction = new THREE.Vector3();
    this.anchor = new THREE.Vector3();
    this.distance = 0;
    this.signature = '';
  }

  aim(direction, distance, up, signature) {
    this.direction.copy(direction);
    this.basis.lookAt(direction, ORIGIN, up);
    this.inverse.copy(this.basis).transpose();
    this.orientation.setFromRotationMatrix(this.basis);
    this.distance = distance;
    this.signature = signature;
  }

  // Move the origin from `from` to the texel corner nearest `target` in this
  // frame. Whole-texel moves leave the texel grid where it was.
  pivot(from, target, texelX, texelY) {
    const d = this.step.copy(target).sub(from).applyMatrix4(this.inverse);
    d.set(Math.round(d.x / texelX) * texelX, Math.round(d.y / texelY) * texelY, d.z).applyMatrix4(this.basis);
    this.origin.copy(from).add(d);
  }

  fit(width, height) {
    if (!this.map) {
      this.map = new THREE.WebGLRenderTarget(width, height, {magFilter: THREE.NearestFilter, minFilter: THREE.NearestFilter});
    } else this.map.setSize(width, height);
  }
}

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
    this.live = new Layer();
    this.next = new Layer();
    this.part = {index: -1, count: PARTS};
    this.again = false;
    this.currentBasis = new THREE.Matrix4();
    this.currentDirection = new THREE.Vector3();
    this.target = new THREE.Vector3();
    this.position = new THREE.Vector3();
    this.centre = new THREE.Vector3();
    this.frame = new THREE.Vector3();
    this.dirty = [];
    this.localBounds = new THREE.Box3();
    this.rotationDelta = new THREE.Matrix4();
    this.corner = new THREE.Vector3();
    this.rotated = new THREE.Vector3();
    this.lead = new THREE.Vector3();
    this.staticPasses = 0;
    this.partPasses = 0;
    this.swaps = 0;
    this.movingPasses = 0;
    this.cacheHits = 0;
    this.copyWindow = destination => this.copy(destination);
    this.markDirty = box => { if (this.valid) this.dirty.push(box); };
  }

  invalidate() { this.valid = false; this.dirty.length = 0; this.part.index = -1; this.again = false; }

  // The light target in a layer's frame, in texels across and metres deep.
  locate(layer, texelX, texelY) {
    this.frame.copy(this.target).sub(layer.origin).applyMatrix4(layer.inverse);
    this.frame.x = Math.round(this.frame.x / texelX);
    this.frame.y = Math.round(this.frame.y / texelY);
    return this.frame;
  }

  place(layer, x, y, z, texelX, texelY) {
    const light = this.light;
    this.centre.set(x * texelX, y * texelY, z).applyMatrix4(layer.basis).add(layer.origin);
    light.target.position.copy(this.centre);
    light.position.copy(this.centre).addScaledVector(layer.direction, layer.distance);
    light.target.updateMatrixWorld();
    light.updateMatrixWorld();
  }

  draw(native, lights, scene, camera, mode, options, part = null) {
    const shadowMap = this.renderer.shadowMap;
    const shadow = this.light.shadow;
    shadow.updateMatrices(this.light);
    this.prepareBatches(mode, lights.length === 1 ? shadow.getFrustum() : null, part);
    try {
      native.call(shadowMap, lights, scene, camera, options);
    } finally {
      this.hideBatches();
    }
  }

  // How far the sun has moved any point of the shaded volume since the
  // layer was drawn, in metres. A turn about one axis does not move points
  // along that axis, so the corners bound it.
  turn(layer, box) {
    this.rotationDelta.copy(this.currentBasis).transpose().multiply(layer.basis);
    let most = 0;
    for (const x of [box[0], box[1]]) for (const y of [box[2], box[3]]) for (const z of [box[4], box[5]]) {
      this.corner.set(x, y, z);
      most = Math.max(most, this.rotated.copy(this.corner).applyMatrix4(this.rotationDelta).distanceTo(this.corner));
    }
    return most;
  }

  // Whether a world box falls on a layer's map.
  covers(layer, box, bounds, padX, padY, texelX, texelY) {
    const {width, height} = layer.map;
    const x0 = layer.anchor.x + bounds.left / texelX - padX;
    const y0 = layer.anchor.y + bounds.bottom / texelY - padY;
    const z0 = layer.anchor.z + layer.distance - bounds.far, z1 = layer.anchor.z + layer.distance - bounds.near;
    const local = this.localBounds.copy(box);
    local.min.sub(layer.origin); local.max.sub(layer.origin);
    const {min, max} = local.applyMatrix4(layer.inverse);
    if (max.z < z0 || min.z > z1) return false;
    return Math.floor(min.x / texelX - x0) - 2 < width && Math.ceil(max.x / texelX - x0) + 2 > 0 &&
      Math.floor(min.y / texelY - y0) - 2 < height && Math.ceil(max.y / texelY - y0) + 2 > 0;
  }

  // Draw a layer's casters, or one part of them over what earlier parts drew.
  drawStatic(native, lights, scene, camera, layer, bounds, padX, padY, texelX, texelY, part) {
    const shadow = this.light.shadow, view = shadow.camera;
    const {left, right, bottom, top, width, height} = bounds;
    const target = shadow.map;
    const atlas = layer.map;
    shadow.map = atlas;
    shadow.mapSize.set(atlas.width, atlas.height);
    view.left = left - padX * texelX; view.right = right + padX * texelX;
    view.bottom = bottom - padY * texelY; view.top = top + padY * texelY;
    view.updateProjectionMatrix();
    const options = {include: staticCaster};
    if (part) {
      // Batched models split by instance, other meshes whole.
      options.include = object => staticCaster(object) && (object.userData.batched || object.id % part.count === part.index);
      if (part.index > 0) options.initialize = keep;
    }
    try {
      this.place(layer, layer.anchor.x, layer.anchor.y, layer.anchor.z, texelX, texelY);
      this.draw(native, lights, scene, camera, 'static', options, part);
    } finally {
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
    const bounds = {left, right, bottom, top, near, far, width, height};
    this.position.copy(light.position);
    this.target.copy(light.target.position);
    this.currentDirection.subVectors(this.position, this.target);
    const distance = this.currentDirection.length();
    this.currentDirection.divideScalar(distance);
    this.currentBasis.lookAt(this.currentDirection, ORIGIN, view.up);
    // The shaded volume around the light target, in the light's frame.
    const volume = [left - padX * texelX, right + padX * texelX, bottom - padY * texelY, top + padY * texelY,
      Math.max(distance - far, -REACH_METRES) - MAX_DEPTH_SHIFT, Math.min(distance - near, REACH_METRES) + MAX_DEPTH_SHIFT];
    const tolerance = Math.min(texelX, texelY) * 0.45;
    // How far the walker and the sun have gone from a layer, where 1 is the
    // furthest the layer can serve: past the border, or past the depth or
    // sun-angle limit.
    const strain = layer => {
      if (layer.signature !== signature || Math.abs(distance - layer.distance) > 0.001) return {move: Infinity, turn: Infinity};
      const f = this.locate(layer, texelX, texelY), a = layer.anchor;
      return {
        move: Math.max(Math.abs(f.x - a.x) / padX, Math.abs(f.y - a.y) / padY, Math.abs(f.z - a.z) / MAX_DEPTH_SHIFT),
        turn: this.turn(layer, volume) / tolerance,
      };
    };
    const live = this.live, next = this.next;
    const width2 = width + 2 * padX, height2 = height + 2 * padY;

    try {
      const now = this.valid ? strain(live) : null;
      if (!now || now.move > 1 || now.turn > ROTATION_SLACK) {
        // No usable map: draw one whole, at once.
        live.aim(this.currentDirection, distance, view.up, signature);
        live.pivot(this.valid ? live.origin : this.target, this.target, texelX, texelY);
        live.anchor.copy(this.locate(live, texelX, texelY));
        live.fit(width2, height2);
        this.drawStatic(native, lights, scene, camera, live, bounds, padX, padY, texelX, texelY, null);
        this.staticPasses++;
        this.valid = true;
        this.part.index = -1;
        this.again = false;
        this.dirty.length = 0;
      } else {
        // A change the current map shows starts a replacement. One that
        // comes after a replacement has started drawing needs another.
        const part = this.part;
        let touched = false;
        for (const box of this.dirty) {
          if (part.index < 0) touched ||= this.covers(live, box, bounds, padX, padY, texelX, texelY);
          else if (part.index > 0) this.again ||= this.covers(next, box, bounds, padX, padY, texelX, texelY);
        }
        this.dirty.length = 0;
        if (part.index < 0 && (touched || this.again || now.move > 0.5 || now.turn > 1)) {
          this.begin(now, distance, view.up, signature, texelX, texelY, padX, padY, width2, height2);
        }
        if (part.index >= 0) {
          this.drawStatic(native, lights, scene, camera, next, bounds, padX, padY, texelX, texelY, part);
          this.partPasses++;
          if (++part.index === PARTS) {
            part.index = -1;
            const ready = strain(next);
            if (ready.move <= 1 && ready.turn <= ROTATION_SLACK) {
              this.live = next; this.next = live;
              this.swaps++;
            } else this.again = true;
          }
        } else this.cacheHits++;
      }

      const map = this.live;
      const frame = this.locate(map, texelX, texelY);
      this.offsetX = padX + frame.x - map.anchor.x;
      this.offsetY = padY + frame.y - map.anchor.y;
      // A shared depth origin lets the cached and moving casters depth-test
      // together without repacking or rounding the stored depths.
      this.place(map, frame.x, frame.y, map.anchor.z, texelX, texelY);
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

  // Aim the replacement where the walker and sun are heading: as far ahead
  // of them as they have come from the current map, up to half its limits.
  begin(now, distance, up, signature, texelX, texelY, padX, padY, width, height) {
    const live = this.live, next = this.next;
    const ahead = now.turn > 0 ? Math.min(1, 0.5 / now.turn) : 0;
    this.corner.copy(this.currentDirection).sub(live.direction).multiplyScalar(ahead).add(this.currentDirection).normalize();
    next.aim(this.corner, distance, up, signature);
    next.pivot(live.origin, this.target, texelX, texelY);
    const f = this.locate(live, texelX, texelY);
    this.lead.set(
      THREE.MathUtils.clamp(f.x - live.anchor.x, -padX / 2, padX / 2),
      THREE.MathUtils.clamp(f.y - live.anchor.y, -padY / 2, padY / 2),
      THREE.MathUtils.clamp(f.z - live.anchor.z, -MAX_DEPTH_SHIFT / 2, MAX_DEPTH_SHIFT / 2));
    this.lead.x = Math.round(this.lead.x); this.lead.y = Math.round(this.lead.y);
    next.anchor.copy(this.locate(next, texelX, texelY)).add(this.lead);
    next.fit(width, height);
    this.part.index = 0;
    this.again = false;
  }

  copy(destination) {
    const r = this.renderer, gl = r.getContext();
    // Both are Three's non-multisampled RGBA8 shadow targets with depth buffers.
    const src = r.properties.get(this.live.map).__webglFramebuffer;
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

  dispose() { this.live.map?.dispose(); this.next.map?.dispose(); }
}
