import * as THREE from 'three';

const BORDER_METRES = 8;
// The light camera's depth range has well over 100 m of slack either side,
// so the cached map can stay anchored through several metres of depth.
const MAX_DEPTH_SHIFT = 8;
// Casters and the ground they shade lie within this depth of the walker, so
// the sun's movement is measured there, not at the ends of the depth range.
const REACH_METRES = 100;
// A replacement map is drawn over this many frames, a share of the casters
// at a time, depth-tested together. Over as many frames after it is done,
// lit surfaces fade from the map before it to the new one, so shadows move
// smoothly and nothing redraws the whole map in one frame.
const PARTS = 16;
// While the sun moves, replacements follow one another once it has moved a
// quarter of half a texel; with time stopped they stop too.
const TURN_START = 0.25;
// A map more than this many half-texels behind the sun is redrawn at once.
const TURN_LIMIT = 20;
// Rows left lit between the two windows of the sun's map, so that filtering
// at the edge of one never reads the other.
const GUTTER = 4;
const ORIGIN = new THREE.Vector3();
const staticCaster = object => object.userData.staticShadow === true;
const movingCaster = object => object.userData.staticShadow !== true;
const keep = () => {};

// The sun's shadow map holds two windows, one above the other: the current
// one, and above it the one it replaces. Lit surfaces fade from the second
// to the first. Both share one texture, because the ground's shader already
// uses as many textures as an iPhone allows. This matrix takes a point from
// the current window to the other; its bottom row, which that does not use,
// carries the other window's weight and whether the map holds two windows.
// Every material that takes lights shares it.
export const SHADOW_FADE = new Float32Array(16);
const FADE_WEIGHT = 3, FADE_STACKED = 7;

// If Three's shadow code is not the one expected, shadows step instead.
function installBlend() {
  const C = THREE.ShaderChunk;
  if (C.shadowmap_pars_fragment.includes('nwDirectionalShadow')) return true;
  const signature = 'float getShadow( sampler2D shadowMap, vec2 shadowMapSize, float shadowIntensity, float shadowBias, float shadowRadius, vec4 shadowCoord )';
  const lit = 'getShadow( directionalShadowMap[ i ], directionalLightShadow.shadowMapSize, directionalLightShadow.shadowIntensity, directionalLightShadow.shadowBias, directionalLightShadow.shadowRadius, vDirectionalShadowCoord[ i ] )';
  const mask = 'getShadow( directionalShadowMap[ i ], directionalLight.shadowMapSize, directionalLight.shadowIntensity, directionalLight.shadowBias, directionalLight.shadowRadius, vDirectionalShadowCoord[ i ] )';
  if (!C.shadowmap_pars_fragment.includes(signature) || C.lights_fragment_begin.split(lit).length !== 2 ||
      C.shadowmask_pars_fragment.split(mask).length !== 2) return false;
  const g = GUTTER.toFixed(1);
  C.shadowmap_pars_fragment += `
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
	uniform mat4 nwShadowFade;
	float nwShadowWindow( sampler2D map, vec2 size, float rows, float intensity, float bias, float radius, vec3 coord, float row ) {
		if ( coord.x < 0.0 || coord.x > 1.0 || coord.y < 0.0 || coord.y > 1.0 ) return 1.0;
		return getShadow( map, vec2( size.x, rows ), intensity, bias, radius, vec4( coord.x, ( coord.y * size.y + row ) / rows, coord.z, 1.0 ) );
	}
	float nwDirectionalShadow( sampler2D map, vec2 size, float intensity, float bias, float radius, vec4 coord, int index ) {
		if ( index != 0 || nwShadowFade[ 1 ][ 3 ] < 0.5 ) return getShadow( map, size, intensity, bias, radius, coord );
		vec3 now = coord.xyz / coord.w;
		float rows = size.y * 2.0 + ${g};
		float shadow = nwShadowWindow( map, size, rows, intensity, bias, radius, now, 0.0 );
		float fade = nwShadowFade[ 0 ][ 3 ];
		if ( fade <= 0.0 ) return shadow;
		vec3 before = ( nwShadowFade * vec4( now, 1.0 ) ).xyz;
		return mix( shadow, nwShadowWindow( map, size, rows, intensity, bias, radius, before, size.y + ${g} ), fade );
	}
#endif`;
  const call = text => 'nwDirectionalShadow' + text.slice('getShadow'.length, -2) + ', UNROLLED_LOOP_INDEX )';
  C.lights_fragment_begin = C.lights_fragment_begin.replace(lit, call(lit));
  C.shadowmask_pars_fragment = C.shadowmask_pars_fragment.replace(mask, call(mask));
  // Built-in materials copy these per material, the array by reference.
  for (const lib of Object.values(THREE.ShaderLib)) {
    if (lib.uniforms && 'directionalShadowMatrix' in lib.uniforms) lib.uniforms.nwShadowFade = {value: SHADOW_FADE};
  }
  THREE.UniformsLib.lights.nwShadowFade = {value: SHADOW_FADE};
  return true;
}
// Before any material is built, including those that copy the chunks.
const BLEND = installBlend();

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
    this.direction = new THREE.Vector3();
    this.anchor = new THREE.Vector3();
    this.distance = 0;
    this.signature = '';
  }

  aim(direction, distance, up, signature) {
    this.direction.copy(direction);
    this.basis.lookAt(direction, ORIGIN, up);
    this.inverse.copy(this.basis).transpose();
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
    // The map lit surfaces fade from, the one they fade to, and the one
    // being drawn. `fade` is the weight of the first.
    this.prior = new Layer();
    this.live = new Layer();
    this.next = new Layer();
    this.fade = 0;
    this.part = {index: -1, count: PARTS};
    this.ready = false;
    this.again = false;
    this.blend = BLEND;
    // The sun's map, stacked, and a stand-in light that draws the window
    // being faded out into its upper half. The stand-in is not in the scene.
    this.atlas = null;
    // Rows of one window, of the whole map, and where the upper window starts.
    this.rows = new THREE.Vector3(1, 1, 0);
    this.echo = new THREE.DirectionalLight(0xffffff, 0);
    this.echoViewport = new THREE.Vector4(0, 1, 1, 1);
    this.echo.shadow.getViewport = () => this.echoViewport;
    this.fadeMatrix = new THREE.Matrix4();
    this.liveInverse = new THREE.Matrix4();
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
    this.source = null;
    this.copyRow = 0;
    this.staticPasses = 0;
    this.partPasses = 0;
    this.swaps = 0;
    this.movingPasses = 0;
    this.cacheHits = 0;
    this.copyWindow = destination => this.copy(destination);
    this.markDirty = box => { if (this.valid) this.dirty.push(box); };
  }

  invalidate() {
    this.valid = false; this.dirty.length = 0; this.part.index = -1;
    this.ready = false; this.again = false; this.fade = 0;
    SHADOW_FADE[FADE_WEIGHT] = 0;
  }

  // Give the sun the stacked map, or take it back.
  stack(on, width, height) {
    const shadow = this.light.shadow, rows = height * 2 + GUTTER;
    if (!on) {
      if (this.atlas && shadow.map === this.atlas) shadow.map = null;
      this.atlas?.dispose();
      this.atlas = null;
      this.echo.shadow.map = null;
      this.rows.set(height, height, 0);
      return;
    }
    if (!this.atlas || this.atlas.width !== width || this.atlas.height !== rows) {
      if (this.atlas) this.atlas.setSize(width, rows);
      else {
        this.atlas = new THREE.WebGLRenderTarget(width, rows, {magFilter: THREE.NearestFilter, minFilter: THREE.NearestFilter});
        this.atlas.texture.name = `${this.light.name}.shadowMap`;
      }
      // Lit throughout, the gutter for good.
      const r = this.renderer, before = r.getRenderTarget(), face = r.getActiveCubeFace(), level = r.getActiveMipmapLevel();
      r.setRenderTarget(this.atlas);
      r.state.buffers.color.setMask(true);
      r.state.buffers.depth.setMask(true);
      r.state.buffers.color.setClear(1, 1, 1, 1);
      r.clear(true, true, false);
      r.setRenderTarget(before, face, level);
    }
    if (shadow.map !== this.atlas) {
      shadow.map?.dispose();
      shadow.map = this.atlas;
    }
    this.echo.shadow.map = this.atlas;
    this.echoViewport.set(0, (height + GUTTER) / height, 1, 1);
    this.rows.set(height, rows, height + GUTTER);
  }

  // The stand-in matches the sun's shadow camera and filtering.
  syncEcho() {
    const echo = this.echo.shadow, sun = this.light.shadow, a = echo.camera, b = sun.camera;
    echo.bias = sun.bias; echo.normalBias = sun.normalBias; echo.radius = sun.radius;
    echo.mapSize.copy(sun.mapSize);
    if (a.left !== b.left || a.right !== b.right || a.top !== b.top || a.bottom !== b.bottom || a.near !== b.near || a.far !== b.far) {
      a.left = b.left; a.right = b.right; a.top = b.top; a.bottom = b.bottom; a.near = b.near; a.far = b.far;
      a.updateProjectionMatrix();
    }
    a.up.copy(b.up);
  }

  // The light target in a layer's frame, in texels across and metres deep.
  locate(layer, texelX, texelY) {
    this.frame.copy(this.target).sub(layer.origin).applyMatrix4(layer.inverse);
    this.frame.x = Math.round(this.frame.x / texelX);
    this.frame.y = Math.round(this.frame.y / texelY);
    return this.frame;
  }

  place(light, layer, x, y, z, texelX, texelY) {
    this.centre.set(x * texelX, y * texelY, z).applyMatrix4(layer.basis).add(layer.origin);
    light.target.position.copy(this.centre);
    light.position.copy(this.centre).addScaledVector(layer.direction, layer.distance);
    light.target.updateMatrixWorld();
    light.updateMatrixWorld();
  }

  draw(native, light, lights, scene, camera, mode, options, part = null) {
    const shadowMap = this.renderer.shadowMap;
    const shadow = light.shadow;
    shadow.updateMatrices(light);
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
  drawStatic(native, scene, camera, layer, bounds, padX, padY, texelX, texelY, part) {
    const light = this.light, shadow = light.shadow, view = shadow.camera;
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
      this.place(light, layer, layer.anchor.x, layer.anchor.y, layer.anchor.z, texelX, texelY);
      this.draw(native, light, [light], scene, camera, 'static', options, part);
    } finally {
      shadow.map = target;
      shadow.mapSize.set(width, height);
      view.left = left; view.right = right; view.bottom = bottom; view.top = top;
      view.updateProjectionMatrix();
    }
  }

  // Fill a light's window of the shadow map from a cached layer, then draw
  // the moving casters over it.
  window(native, light, layer, scene, camera, texelX, texelY, padX, padY, row) {
    const frame = this.locate(layer, texelX, texelY);
    this.source = layer;
    this.copyRow = row;
    this.offsetX = padX + frame.x - layer.anchor.x;
    this.offsetY = padY + frame.y - layer.anchor.y;
    // A shared depth origin lets the cached and moving casters depth-test
    // together without repacking or rounding the stored depths.
    this.place(light, layer, frame.x, frame.y, layer.anchor.z, texelX, texelY);
    this.renderer.shadowMap.needsUpdate = true;
    light.shadow.needsUpdate = true;
    this.draw(native, light, [light], scene, camera, 'moving', {include: movingCaster, initialize: this.copyWindow});
    this.movingPasses++;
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
    // The sun's map is stacked whenever its shaders expect it.
    const stacked = this.blend && packedDepth && lights.includes(light) && width <= limit && height * 2 + GUTTER <= limit;
    this.stack(stacked, width, height);
    SHADOW_FADE[FADE_WEIGHT] = 0;
    SHADOW_FADE[FADE_STACKED] = stacked ? 1 : 0;
    if (!this.enabled || !packedDepth || lights.length !== 1 || lights[0] !== light ||
        !view.isOrthographicCamera || view.zoom !== 1 || view.view?.enabled || width > limit || height > limit) {
      this.invalidate();
      this.draw(native, light, lights, scene, camera, 'all');
      return;
    }
    if (!stacked && shadow.map && (shadow.map.width !== width || shadow.map.height !== height)) shadow.map.setSize(width, height);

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
    // How far the walker and the sun have gone from a layer: `move` is 1 at
    // the edge of its border or depth range, `turn` counts half-texels.
    const strain = layer => {
      if (layer.signature !== signature || Math.abs(distance - layer.distance) > 0.001) return {move: Infinity, turn: Infinity};
      const f = this.locate(layer, texelX, texelY), a = layer.anchor;
      return {
        move: Math.max(Math.abs(f.x - a.x) / padX, Math.abs(f.y - a.y) / padY, Math.abs(f.z - a.z) / MAX_DEPTH_SHIFT),
        turn: this.turn(layer, volume) / tolerance,
      };
    };
    const width2 = width + 2 * padX, height2 = height + 2 * padY;

    try {
      const now = this.valid ? strain(this.live) : null;
      if (!now || now.move > 1 || now.turn > TURN_LIMIT) {
        // No usable map: draw one whole, at once.
        const live = this.live;
        live.aim(this.currentDirection, distance, view.up, signature);
        live.pivot(this.valid ? live.origin : this.target, this.target, texelX, texelY);
        live.anchor.copy(this.locate(live, texelX, texelY));
        live.fit(width2, height2);
        this.drawStatic(native, scene, camera, live, bounds, padX, padY, texelX, texelY, null);
        this.staticPasses++;
        this.valid = true;
        this.part.index = -1;
        this.ready = false;
        this.again = false;
        this.fade = 0;
        this.dirty.length = 0;
      } else {
        // A change the current map shows starts a replacement. One that
        // comes after a replacement has started drawing needs another.
        const part = this.part, building = part.index >= 0;
        let touched = false;
        for (const box of this.dirty) {
          if (!building && !this.ready) touched ||= this.covers(this.live, box, bounds, padX, padY, texelX, texelY);
          else this.again ||= this.covers(this.next, box, bounds, padX, padY, texelX, texelY);
        }
        this.dirty.length = 0;
        if (this.fade > 0) this.fade = Math.max(0, this.fade - 1 / PARTS);
        if (!building && !this.ready && (touched || this.again || now.move > 0.5 || now.turn > TURN_START)) {
          this.begin(distance, view.up, signature, texelX, texelY, padX, padY, width2, height2);
        }
        if (part.index >= 0) {
          this.drawStatic(native, scene, camera, this.next, bounds, padX, padY, texelX, texelY, part);
          this.partPasses++;
          if (++part.index === PARTS) { part.index = -1; this.ready = true; }
        } else this.cacheHits++;
        // A finished replacement waits for the last fade to end, then the
        // current map becomes the one faded from.
        if (this.ready && this.fade === 0) {
          this.ready = false;
          const done = strain(this.next);
          if (done.move <= 1 && done.turn <= TURN_LIMIT) {
            const {prior, live, next} = this;
            this.prior = live; this.live = next; this.next = prior;
            this.fade = stacked ? 1 : 0;
            this.swaps++;
          } else this.again = true;
        }
      }

      this.window(native, light, this.live, scene, camera, texelX, texelY, padX, padY, 0);
      // The map faded from must still cover the walker's window.
      if (this.fade > 0 && !(strain(this.prior).move <= 1)) this.fade = 0;
      if (stacked && this.fade > 0) {
        this.syncEcho();
        this.window(native, this.echo, this.prior, scene, camera, texelX, texelY, padX, padY, height + GUTTER);
        this.fadeMatrix.multiplyMatrices(this.echo.shadow.matrix, this.liveInverse.copy(shadow.matrix).invert());
        SHADOW_FADE.set(this.fadeMatrix.elements);
        SHADOW_FADE[FADE_WEIGHT] = this.fade;
        SHADOW_FADE[FADE_STACKED] = 1;
      }
    } finally {
      light.position.copy(this.position);
      light.target.position.copy(this.target);
      light.updateMatrixWorld();
      light.target.updateMatrixWorld();
    }
  }

  // Aim the replacement at the sun as it is now, and ahead of the walker by
  // as far as they have come from the current map, up to half its border.
  begin(distance, up, signature, texelX, texelY, padX, padY, width, height) {
    const live = this.live, next = this.next;
    next.aim(this.currentDirection, distance, up, signature);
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
    const src = r.properties.get(this.source.map).__webglFramebuffer;
    const dst = r.properties.get(destination).__webglFramebuffer;
    const {x: width, y: height} = this.light.shadow.mapSize, row = this.copyRow;
    r.state.bindFramebuffer(gl.READ_FRAMEBUFFER, src);
    try {
      gl.blitFramebuffer(this.offsetX, this.offsetY, this.offsetX + width, this.offsetY + height,
        0, row, width, row + height, gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT, gl.NEAREST);
    } finally {
      r.state.bindFramebuffer(gl.READ_FRAMEBUFFER, dst);
    }
  }

  dispose() {
    for (const layer of [this.prior, this.live, this.next]) layer.map?.dispose();
    this.stack(false, 1, 1);
    SHADOW_FADE[FADE_WEIGHT] = 0;
    SHADOW_FADE[FADE_STACKED] = 0;
  }
}
