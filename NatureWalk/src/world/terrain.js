// Streaming quadtree terrain. Nodes share one 32x32 grid topology with
// skirts; finer nodes appear near the walker. Building is time-sliced and
// the visible set only changes once its replacements are ready (no holes).
import * as THREE from 'three';
import {SPRUCE_STUDY} from './spruce-study.js';
import {generateTerrainMesh, TERRAIN_SEGMENTS as N} from './terrain-mesh.js';
import {COVER_METRES} from '../render/grass.js';
import {GLSL_SURFACE_RELIEF, patch, U} from '../render/shared.js';
const ROOT = 2048;
const MIN = 32;
const SPLIT_K = 1.75;
const CHANNEL_MIN = 8;
const CHANNEL_DETAIL_RADIUS = 30;

function sharedIndex() {
  const idx = [];
  const V = N + 1;
  for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) {
    const a = j * V + i, b = a + 1, c = a + V, d = c + 1;
    idx.push(a, c, b, b, c, d);
  }
  // Skirts: four edges duplicated below the surface.
  const base = V * V;
  const edges = [];
  for (let i = 0; i < V; i++) edges.push([i, base + i]);                         // z = 0 edge
  for (let i = 0; i < V; i++) edges.push([N * V + i, base + V + i]);             // z = N edge
  for (let j = 0; j < V; j++) edges.push([j * V, base + 2 * V + j]);             // x = 0 edge
  for (let j = 0; j < V; j++) edges.push([j * V + N, base + 3 * V + j]);         // x = N edge
  for (let e = 0; e < 4; e++) for (let k = 0; k < N; k++) {
    const [a, as] = edges[e * V + k], [b, bs] = edges[e * V + k + 1];
    idx.push(a, as, b, b, as, bs, a, b, as, b, bs, as);   // both windings
  }
  return new THREE.BufferAttribute(new Uint16Array(idx), 1);
}

export class Terrain {
  constructor(world, textures, scene, stream) {
    this.world = world;
    this.scene = scene;
    this.stream = stream;
    this.index = sharedIndex();
    this.cache = new Map();         // key -> mesh
    this.prepared = new Map();
    this.visible = new Set();
    this.material = this.createMaterial(textures);
    this.group = new THREE.Group();
    this.shadowRevision = 0;
    this.shadowChanges = [];
    this.group.name = 'terrain';
    scene.add(this.group);
    this.lastX = 1e9; this.lastZ = 1e9;
    this.desired = null;
  }

  createMaterial(t) {
    const m = new THREE.MeshStandardMaterial({color: 0xffffff, roughness: 0.92, metalness: 0});
    const uniforms = {
      tGround: {value: t.ground}, tGroundN: {value: t.groundN}, tLitter: {value: t.litter},
      tStone: {value: t.stone}, tStoneN: {value: t.stoneN},
      tCliff: {value: t.cliff}, tCliffN: {value: t.cliffN},
      tCliffRelief: {value: t.cliffRelief}, tCliffTalus: {value: t.cliffTalus},
      tMoss: {value: t.moss}, uCanopyFar: U.uCanopyFar,
      tTurf: {value: t.turf}, tTurfRelief: {value: t.turfRelief},
      tWoodland: {value: t.woodland}, tWoodlandN: {value: t.woodlandN},
      tContact: {value: t.contactTexture}, uContactOrigin: {value: t.contactOrigin},
      uSpruceFloor: {value: new THREE.Vector3(SPRUCE_STUDY.x, SPRUCE_STUDY.z, Number(this.world.seed === SPRUCE_STUDY.seed))},
      uGrassColor: U.uGrassColor, uGrassDry: U.uGrassDry,
    };
    patch(m, {
      name: 'terrain', uniforms,
      vertexHead: `attribute vec4 aSplat; attribute vec4 aExtra; attribute vec2 aGorge; attribute vec3 aCliff; attribute vec4 aWoodland;
        varying vec4 vSplat; varying vec4 vExtra; varying vec2 vGorge; varying vec3 vCliff; varying vec3 vWorld; varying vec3 vWNormal;
        varying vec4 vWoodland;`,
      vertex: [['#include <begin_vertex>', `#include <begin_vertex>
        vSplat = aSplat; vExtra = aExtra; vGorge = aGorge; vCliff = aCliff; vWoodland = aWoodland;
        vWorld = (modelMatrix * vec4(transformed, 1.0)).xyz; vWNormal = normal;`]],
      fragmentHead: `uniform sampler2D tGround; uniform sampler2D tGroundN; uniform sampler2D tLitter; uniform sampler2D tStone; uniform sampler2D tStoneN; uniform sampler2D tMoss;
        uniform sampler2D tCliff; uniform sampler2D tCliffN; uniform sampler2D tCliffRelief; uniform sampler2D tCliffTalus;
        uniform sampler2D tTurf; uniform sampler2D tTurfRelief;
        uniform sampler2D tWoodland; uniform sampler2D tWoodlandN; uniform vec3 uSpruceFloor;
        uniform sampler2D tContact; uniform vec2 uContactOrigin;
        uniform vec3 uCanopyFar; uniform vec3 uGrassColor; uniform vec3 uGrassDry;
        varying vec4 vSplat; varying vec4 vExtra; varying vec2 vGorge; varying vec3 vCliff; varying vec3 vWorld; varying vec3 vWNormal;
        varying vec4 vWoodland;
        vec3 nwDetailNormal; vec3 nwCliffNormal; float nwRough;
        ${GLSL_SURFACE_RELIEF}
        vec4 nwTex2(sampler2D t, vec2 uv){
          // Two rotated scales blended by a slow noise hide tiling.
          float n = nwNoise(uv * 0.11);
          vec2 uv2 = mat2(0.8, -0.6, 0.6, 0.8) * uv * 0.43 + 0.37;
          return mix(texture2D(t, uv), texture2D(t, uv2), smoothstep(0.3, 0.7, n));
        }
        vec3 nwFloorTap(sampler2D atlas, vec2 uv, vec2 tile){
          // Three 512px seamless materials with 32px wrapping gutters.
          vec2 scale = vec2(512.0 / 1152.0);
          vec2 atlasUV = tile + (32.0 / 1152.0) + fract(uv) * scale;
          return textureGrad(atlas, atlasUV, dFdx(uv) * scale, dFdy(uv) * scale).rgb;
        }
        vec3 nwFloorTex(sampler2D atlas, vec2 uv, vec2 tile){
          vec2 rotated = mat2(0.8, -0.6, 0.6, 0.8) * uv * 0.43 + 0.37;
          return mix(nwFloorTap(atlas, uv, tile), nwFloorTap(atlas, rotated, tile),
            smoothstep(0.3, 0.7, nwNoise(uv * 0.11)));
        }`,
      fragment: [
        ['#include <map_fragment>', `
        {
          vec2 uvG = vWorld.xz / 2.3;
          vec2 uvL = vWorld.xz / 2.9;
          vec2 uvS = vec2(vWorld.x + vWorld.z * 0.4, vWorld.y) / 3.0;
          vec3 nW = normalize(vWNormal);
          if (abs(nW.y) > 0.75) uvS = vWorld.xz / 3.0;
          else if (abs(nW.x) > abs(nW.z)) uvS = vec2(vWorld.z, vWorld.y) / 3.0;
          else uvS = vec2(vWorld.x, vWorld.y) / 3.0;
          float dist = length(vWorld - cameraPosition);
          vec4 w = vSplat;
          float macro = nwNoise(vWorld.xz * 0.021) * 0.6 + nwNoise(vWorld.xz * 0.083) * 0.4;
          vec3 ground = nwTex2(tGround, uvG).rgb;
          float gl = dot(ground, vec3(0.299, 0.587, 0.114));
          vec3 grass = mix(uGrassColor, uGrassDry, clamp(vExtra.w * 0.9 + (macro - 0.5) * 0.55, 0.0, 1.0));
          grass *= 0.25 + 0.79 * gl;
          // Between the grass clumps, retain the photographed soil and fine
          // litter detail under a broken cover of short, dry stems.
          float gaps = nwNoise(vWorld.xz * 0.74 + 10.0) * 0.64 + nwNoise(vWorld.xz * 3.0 - 7.0) * 0.36;
          float soil = mix(0.25, 0.67, smoothstep(0.32, 0.76, gaps + vExtra.w * 0.14));
          grass = mix(grass, ground * vec3(0.78, 0.67, 0.55), soil);
          vec2 turfUV = vWorld.xz / 2.1;
          vec2 turfDx = dFdx(turfUV), turfDy = dFdy(turfUV);
          vec2 turfBump = vec2(0.0);
          float turfAmount = 0.0;
          if (w.x > 0.02) {
            // Low turf continues behind the modeled leaves. Use matching
            // albedo and relief from two scales to keep the scan seamless.
            float growth = nwTurfGrowth(vWorld.xz, vExtra.w);
            float worn = smoothstep(0.19, 0.70, growth);
            turfAmount = (0.46 + 0.53 * worn) * smoothstep(0.02, 0.24, w.x);
            vec3 eye = normalize(cameraPosition - vWorld);
            float close = (1.0 - smoothstep(1.9, 6.4, dist)) * smoothstep(0.53, 0.89, nW.y) * turfAmount;
            vec2 turfAt = nwReliefUv(tTurfRelief, turfUV, turfDx, turfDy, eye.xzy, vec2(0.019 * close));
            mat2 other = mat2(0.79, 0.61, -0.61, 0.79);
            vec2 broad = other * turfAt * 0.52 + vec2(0.19, 0.71);
            vec2 broadDx = other * turfDx * 0.52, broadDy = other * turfDy * 0.52;
            float overlap = smoothstep(0.24, 0.77, nwNoise(vWorld.xz * 0.37 + 12.3));
            vec3 surface = mix(textureGrad(tTurf, turfAt, turfDx, turfDy).rgb,
              textureGrad(tTurf, broad, broadDx, broadDy).rgb, overlap);
            vec3 reliefA = textureGrad(tTurfRelief, turfAt, turfDx, turfDy).rgb;
            vec3 reliefB = textureGrad(tTurfRelief, broad, broadDx, broadDy).rgb;
            turfBump = mix(reliefA.gb * 2.0 - 1.0, transpose(other) * (reliefB.gb * 2.0 - 1.0), overlap);
            float crevices = mix(reliefA.r, reliefB.r, overlap);
            vec3 fresh = vec3(0.78, 0.94, 0.78), faded = vec3(1.02, 0.91, 0.76);
            float age = clamp(vExtra.w * (0.72 - 0.28 * growth) + uAutumn * 0.38 + uBare * 0.44, 0.0, 1.0);
            surface *= mix(fresh, faded, age) * (0.66 + 0.21 * growth + 0.13 * crevices);
            grass = mix(grass, surface, turfAmount);
          }
          vec3 litter = nwTex2(tLitter, uvL * 0.75).rgb;
          float lmac = nwNoise(vWorld.xz * 0.05 + 11.0);
          litter *= mix(vec3(0.85, 0.82, 0.8), vec3(1.12, 1.0, 0.86), lmac);
          litter = mix(litter, litter * vec3(1.3, 1.0, 0.68), uAutumn * 0.65);
          vec3 stone = texture2D(tStone, uvS).rgb * (0.82 + 0.3 * macro);
          vec2 wall = vec2(vCliff.y, vWorld.y);
          vec2 cliffUV = wall / vec2(2.4, 2.85);
          vec2 cliffDx = dFdx(cliffUV), cliffDy = dFdy(cliffUV);
          mat2 cliffTurn = mat2(0.73, 0.68, -0.68, 0.73);
          nwCliffNormal = nW;
          if (vCliff.x > 0.01) {
            // Use two scales and orientations of the scanned fracture network.
            vec3 tangent = normalize(vec3(-nW.z, 0.0, nW.x) + vec3(1e-6, 0.0, 0.0));
            vec3 up = cross(tangent, nW);
            vec3 eye = normalize(cameraPosition - vWorld);
            vec3 localEye = vec3(dot(eye, tangent), dot(eye, up), dot(eye, nW));
            float near = vCliff.x * (1.0 - smoothstep(6.0, 12.0, dist));
            vec2 relief = nwReliefUv(tCliffRelief, cliffUV, cliffDx, cliffDy, localEye, vec2(0.061 * near));
            vec2 secondary = cliffTurn * relief * 0.56 + vec2(0.23, 0.59);
            vec2 dx2 = cliffTurn * cliffDx * 0.56, dy2 = cliffTurn * cliffDy * 0.56;
            float scanBlend = smoothstep(0.31, 0.69, nwNoise(wall * vec2(0.31, 0.27)));
            vec3 scan = mix(textureGrad(tCliff, relief, cliffDx, cliffDy).rgb, textureGrad(tCliff, secondary, dx2, dy2).rgb, scanBlend);
            vec3 detail = textureGrad(tCliffN, relief, cliffDx, cliffDy).xyz * 2.0 - 1.0;
            vec3 detail2 = textureGrad(tCliffN, secondary, dx2, dy2).xyz * 2.0 - 1.0;
            detail2.xy = transpose(cliffTurn) * detail2.xy;
            detail = mix(detail, detail2, scanBlend);
            float strength = 1.0 - smoothstep(21.0, 55.0, dist);
            nwCliffNormal = normalize(nW * max(0.25, detail.z) + strength * (tangent * detail.x + up * detail.y));
            float occlusion = mix(textureGrad(tCliffRelief, relief, cliffDx, cliffDy).g,
              textureGrad(tCliffRelief, secondary, dx2, dy2).g, scanBlend);
            float exposed = nwNoise(vec2(wall.x * 0.16, (wall.y + wall.x * 0.07) * 0.37));
            float seep = smoothstep(0.50, 0.83, nwNoise(wall * vec2(0.51, 0.087)));
            float luma = dot(scan, vec3(0.299, 0.587, 0.114));
            vec3 weathered = mix(scan, vec3(luma), 0.23) * (1.27 + 0.64 * exposed) * (0.62 + 0.38 * occlusion);
            weathered *= mix(vec3(1.14, 1.07, 0.99), vec3(0.66, 0.71, 0.62), seep * 0.68);
            float cleanBreak = smoothstep(0.44, 0.78, exposed) * smoothstep(0.2, 0.76, occlusion) * (1.0 - seep);
            weathered = mix(weathered, mix(scan, vec3(luma), 0.67) * vec3(2.08, 2.04, 1.99), cleanBreak);
            stone = mix(stone, mix(weathered, stone * vec3(0.91, 0.87, 0.81), exposed * exposed * 0.35), vCliff.x);
          }
          float gorgeDamp = 0.0;
          if (vGorge.x > 0.01) {
            // Mineral seams persist along the wall, while runoff cuts across them.
            float broken = nwNoise(vWorld.xz * 0.54);
            float strata = (vWorld.y + dot(vWorld.xz, vec2(0.053, -0.034)) + 0.30 * broken) / 1.12;
            float course = fract(strata);
            float seam = 1.0 - smoothstep(0.03, 0.15 + 0.04 * broken, min(course, 1.0 - course));
            float mineral = nwNoise(vec2(strata * 0.55, (vWorld.x + vWorld.z) * 0.11));
            vec3 beds = mix(vec3(0.68, 0.70, 0.69), vec3(1.19, 1.12, 1.015), mineral);
            stone *= mix(vec3(1.0), beds * (1.0 - 0.36 * seam), vGorge.x);
            float runoff = nwNoise(vWorld.xz * 0.82 + vec2(0.0, vWorld.y * 0.062));
            gorgeDamp = vGorge.y * (0.39 + 0.47 * smoothstep(0.28, 0.71, runoff));
          }
          vec3 mud = ground * vec3(0.49, 0.42, 0.33);
          vec3 streamN = vec3(0.0, 0.0, 1.0);
          float bed = smoothstep(0.14, 0.68, w.w);
          if (bed > 0.002) {
            const vec2 tile = vec2(0.5, 0.5);
            vec2 gravelUv = vWorld.xz / 2.33;
            vec3 gravel = nwFloorTex(tWoodland, gravelUv, tile) * vec3(0.80, 0.82, 0.77);
            float sorted = (0.37 + 0.63 * smoothstep(0.22, 0.70, gaps + 0.22 * macro)) * bed;
            mud = mix(mud, gravel, sorted);
            streamN = nwFloorTex(tWoodlandN, gravelUv, tile) * 2.0 - 1.0;
          }
          // Moss creeps over damp litter and the tops of stones.
          vec3 moss = nwTex2(tMoss, vWorld.xz / 1.7).rgb * vec3(0.85, 1.0, 0.7);
          float mossAmt = clamp(vExtra.x * (0.5 + 0.8 * nwNoise(vWorld.xz * 0.35)) , 0.0, 1.0);
          vec3 col = grass * w.x + mix(litter, moss, mossAmt * 0.6) * w.y + mix(stone, moss, mossAmt * smoothstep(0.55, 0.9, nW.y) * 0.8) * w.z + mud * w.w;
          vec4 woodland = vWoodland * (1.0 - w.w) * (1.0 - vCliff.x);
          float woodlandAmount = dot(woodland, vec4(1.0));
          vec3 woodlandN = vec3(0.0);
          if (woodlandAmount > 0.005) {
            vec3 floorColor = vec3(0.0);
            float activeWeight = 0.0;
            vec2 floorUv = vWorld.xz / 1.55;
            vec2 mossUv = vWorld.xz / 0.72;
            vec3 mossGrain = nwTex2(tTurf, mossUv).rgb;
            vec3 mossNap = mix(mossGrain, vec3(dot(mossGrain, vec3(0.30, 0.59, 0.11))), 0.64)
              * vec3(0.44, 0.55, 0.28);
            vec2 mossSlope = nwTex2(tTurfRelief, mossUv).gb * 2.0 - 1.0;
            vec3 mossN = normalize(vec3(mossSlope * 0.75, 1.0));
            if (woodland.x > 0.005) {
              vec3 needles = nwFloorTex(tWoodland, floorUv, vec2(0.0)) * vec3(0.61, 0.54, 0.43);
              float mats = smoothstep(0.38, 0.72, 0.52 * nwNoise(vWorld.xz * 0.69)
                + 0.24 * gaps + 0.23 * mossAmt);
              floorColor += mix(needles, mossNap, mats * 0.94) * woodland.x;
              woodlandN += mix(nwFloorTex(tWoodlandN, floorUv, vec2(0.0)) * 2.0 - 1.0, mossN, mats) * woodland.x;
              activeWeight += woodland.x;
            }
            if (woodland.y > 0.005) {
              vec3 deadLeaves = nwFloorTex(tWoodland, floorUv, vec2(0.5, 0.0));
              float damp = nwNoise(vWorld.xz * 0.48 + 3.4) * vExtra.x;
              vec3 humus = ground * mix(vec3(0.53, 0.44, 0.36), vec3(0.31, 0.25, 0.20), damp);
              float compressed = (1.0 - smoothstep(9.0, 18.0, dist)) * (0.44 + 0.38 * gaps);
              deadLeaves = mix(deadLeaves, humus, compressed);
              deadLeaves *= mix(vec3(0.83, 0.87, 0.92), vec3(1.19, 1.13, 1.04), gaps);
              floorColor += deadLeaves * woodland.y;
              woodlandN += (nwFloorTex(tWoodlandN, floorUv, vec2(0.5, 0.0)) * 2.0 - 1.0) * woodland.y;
              activeWeight += woodland.y;
            }
            if (woodland.z > 0.005) {
              float greenery = smoothstep(0.25, 0.72, gaps + 0.16 * mossAmt);
              vec3 cover = mix(ground * vec3(0.46, 0.39, 0.30),
                mossNap * vec3(0.74, 0.85, 0.71), 0.35 + 0.60 * greenery);
              floorColor += cover * woodland.z;
              woodlandN += mossN * woodland.z;
              activeWeight += woodland.z;
            }
            if (woodland.w > 0.005) {
              vec3 planes = pow(abs(nW), vec3(4.0));
              planes /= dot(planes, vec3(1.0));
              vec2 bankTile = vec2(0.0, 0.5);
              vec3 loam = nwFloorTex(tWoodland, vWorld.zy / 1.55, bankTile) * planes.x
                + nwFloorTex(tWoodland, floorUv, bankTile) * planes.y
                + nwFloorTex(tWoodland, vWorld.xy / 1.55, bankTile) * planes.z;
              loam *= vec3(1.05, 0.78, 0.63);
              float stones = clamp(w.z * (0.42 + 0.51 * gaps), 0.08, 0.77);
              floorColor += mix(loam, mix(stone * 0.86, mossNap, mossAmt * 0.72), stones) * woodland.w;
              vec3 bankN = nwFloorTex(tWoodlandN, floorUv, bankTile) * 2.0 - 1.0;
              woodlandN += mix(vec3(0.0, 0.0, 1.0), bankN, planes.y) * woodland.w;
              activeWeight += woodland.w;
            }
            col = mix(col, floorColor / max(activeWeight, 0.001), woodlandAmount);
            woodlandN /= max(activeWeight, 0.001);
          }
          vec2 spruceLocal = vWorld.xz - uSpruceFloor.xy;
          float spruceEdge = 0.35 * sin(spruceLocal.x * 2.4 + spruceLocal.y * 1.2)
            + 0.21 * sin(spruceLocal.y * 3.4 - spruceLocal.x * 1.9);
          float spruceFloor = uSpruceFloor.z * (1.0 - smoothstep(2.45, 5.05,
            length(spruceLocal * vec2(1.06, 0.89)) + spruceEdge)) * (1.0 - w.w);
          vec2 spruceUV = vWorld.xz / 2.4;
          if (spruceFloor > 0.002) {
            vec3 needles = nwFloorTex(tWoodland, spruceUV, vec2(0.0));
            float colonies = nwNoise(spruceLocal * 1.32 + 4.1) * 0.71 + nwNoise(spruceLocal * 3.6) * 0.29;
            vec3 floorColor = mix(needles * vec3(0.87, 0.77, 0.64), moss * vec3(0.75, 0.91, 0.72),
              smoothstep(0.32, 0.71, colonies) * 0.89);
            floorColor *= mix(0.70, 1.0, smoothstep(0.26, 1.45, length(spruceLocal)));
            col = mix(col, floorColor, spruceFloor);
          }
          if (vCliff.z > 0.01) {
            vec3 crushed = nwTex2(tCliffTalus, vWorld.xz / 4.5).rgb * vec3(0.94, 1.04, 0.87);
            col = mix(col, crushed, vCliff.z * (1.0 - vCliff.x) * (0.65 + 0.33 * gaps));
          }
          col *= 0.9 + 0.2 * macro;
          vec2 contactUv = (vWorld.xz - uContactOrigin) / ${COVER_METRES.toFixed(1)};
          if (dist < 24.0 && all(greaterThan(contactUv, vec2(0.0))) && all(lessThan(contactUv, vec2(1.0)))) {
            float contact = 1.0 - texture2D(tContact, contactUv).r;
            col *= 1.0 - 0.27 * contact * (1.0 - smoothstep(13.0, 24.0, dist)) * (1.0 - 0.44 * w.w);
          }
          // Shade beneath distant canopy where shadows no longer reach.
          col *= 1.0 - 0.35 * vExtra.y * smoothstep(55.0, 95.0, dist);
          // Beyond the trees' range, forested ground reads as canopy.
          float far = smoothstep(620.0, 860.0, dist) * vExtra.z;
          vec3 canopy = uCanopyFar * (0.65 + 0.7 * nwNoise(vWorld.xz * 0.06) * nwNoise(vWorld.xz * 0.021 + 3.0));
          col = mix(col, canopy, far);
          // Snow lies on gentle slopes; wet ground darkens.
          float snow = uSnow * smoothstep(0.55, 0.85, nW.y) * (1.0 - w.w * 0.7) * (0.85 + 0.3 * nwNoise(vWorld.xz * 0.5));
          col = mix(col, vec3(0.93, 0.95, 1.0), clamp(snow, 0.0, 1.0));
          float wet = clamp(uWet + w.w * 0.7 + gorgeDamp, 0.0, 1.0);
          col *= 1.0 - 0.32 * wet * (1.0 - snow);
          diffuseColor.rgb *= col;
          nwRough = mix(0.95, 0.45, wet * (1.0 - snow));
          vec3 ng = nwTex2(tGroundN, uvG).xyz * 2.0 - 1.0;
          vec3 turfN = normalize(vec3(turfBump.x, -turfBump.y, sqrt(max(0.12, 1.0 - dot(turfBump, turfBump)))));
          ng = mix(ng, turfN, turfAmount);
          if (spruceFloor > 0.002) ng = mix(ng, nwFloorTex(tWoodlandN, spruceUV, vec2(0.0)) * 2.0 - 1.0, spruceFloor);
          vec3 ns = texture2D(tStoneN, uvS).xyz * 2.0 - 1.0;
          vec3 splatNormal = mix(ng * vec3(1.0, 1.0, 1.6), ns, w.z);
          splatNormal = mix(splatNormal, streamN, bed * 0.92);
          nwDetailNormal = normalize(mix(splatNormal, woodlandN, woodlandAmount * (1.0 - spruceFloor)));
          nwDetailNormal = normalize(mix(vec3(0.0, 0.0, 1.0), nwDetailNormal, (1.0 - snow * 0.8) * (1.0 - smoothstep(25.0, 70.0, dist))));
        }`],
        ['#include <roughnessmap_fragment>', `float roughnessFactor = nwRough;`],
        ['#include <normal_fragment_maps>', `
        {
          vec3 Nw = normalize(vWNormal);
          vec3 tw = abs(Nw.y) <= 0.75 && abs(Nw.x) > abs(Nw.z) ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0);
          vec3 Tw = normalize(tw - Nw * dot(Nw, tw));
          vec3 Bw = cross(Nw, Tw);
          vec3 nw = normalize(Tw * nwDetailNormal.x + Bw * nwDetailNormal.y + Nw * nwDetailNormal.z);
          normal = normalize((viewMatrix * vec4(mix(nw, nwCliffNormal, vCliff.x), 0.0)).xyz);
        }`],
      ],
    });
    return m;
  }

  surfaceDetail(cx, cz) {
    // Refine nearby waterfalls, channels and cliff faces to a quarter-metre grid.
    const r = CHANNEL_DETAIL_RADIUS;
    const {brooks, ponds} = this.world.waterIn(cx - r, cz - r, cx + r, cz + r);
    const split = new Set();
    const mark = (x0, x1, z0, z1) => {
      if (x0 > cx + r || x1 < cx - r || z0 > cz + r || z1 < cz - r) return;
      for (let size = MIN; size > CHANNEL_MIN; size /= 2) {
        for (let z = Math.floor(z0 / size) * size; z <= z1; z += size) {
          for (let x = Math.floor(x0 / size) * size; x <= x1; x += size) split.add(x + ',' + z + ',' + size);
        }
      }
    };
    for (const b of brooks) for (let i = 1; i < b.x.length; i++) {
      const wall = b.bank[i - 1] > 1 || b.bank[i] > 1;
      const drop = b.falls[i - 1] || b.runout[i - 1];
      const reach = 1.32 * Math.max(b.width[i - 1], b.width[i]) + (wall ? 6 : drop ? 3.4 : 0.85);
      mark(Math.min(b.x[i - 1], b.x[i]) - reach, Math.max(b.x[i - 1], b.x[i]) + reach,
        Math.min(b.z[i - 1], b.z[i]) - reach, Math.max(b.z[i - 1], b.z[i]) + reach);
    }
    for (const pond of ponds) {
      if (Math.hypot(pond.x - cx, pond.z - cz) > pond.maxRadius + r * 1.42 + 6) continue;
      for (let i = 0; i < 64; i++) {
        const a = i * Math.PI / 32, edge = this.world.pondRadius(pond, a);
        const x = pond.x + Math.cos(a) * edge, z = pond.z + Math.sin(a) * edge;
        const reach = Math.max(1.10, this.world.pondShelf(pond, a) * 0.64, pond.radius * 0.063);
        mark(x - reach, x + reach, z - reach, z + reach);
      }
    }
    for (const cliff of this.world.cliffsNear(cx, cz, r)) {
      const along = (cx - cliff.cx) * cliff.ux + (cz - cliff.cz) * cliff.uz;
      const from = Math.max(-cliff.half, along - r - 6);
      const to = Math.min(cliff.half, along + r + 6);
      for (let u = from; u <= to; u += 4) {
        const cross = this.world.cliffCross(cliff, u) + 1;
        const x = cliff.cx + cliff.ux * u - cliff.uz * cross;
        const z = cliff.cz + cliff.uz * u + cliff.ux * cross;
        mark(x - 6, x + 6, z - 6, z + 6);
      }
    }
    return split;
  }

  // Desired leaf nodes for a camera position.
  computeDesired(cx, cz) {
    const out = [];
    const detailed = this.surfaceDetail(cx, cz);
    const rx = Math.floor(cx / ROOT), rz = Math.floor(cz / ROOT);
    const visit = (x0, z0, size) => {
      const dx = Math.max(x0 - cx, 0, cx - (x0 + size)), dz = Math.max(z0 - cz, 0, cz - (z0 + size));
      const d = Math.hypot(dx, dz);
      const key = x0 + ',' + z0 + ',' + size;
      if ((size > MIN && d < size * SPLIT_K) || detailed.has(key)) {
        const h = size / 2;
        visit(x0, z0, h); visit(x0 + h, z0, h); visit(x0, z0 + h, h); visit(x0 + h, z0 + h, h);
      } else out.push({x0, z0, size, d, key});
    };
    for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) visit((rx + a) * ROOT, (rz + b) * ROOT, ROOT);
    return out;
  }

  buildNode(n, data = generateTerrainMesh(this.world, n)) {
    const {pos, nor, splat, extra, woodland, gorge, cliff, minY, maxY} = data;
    const {size} = n;
    const g = new THREE.BufferGeometry();
    g.setIndex(this.index);
    g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    g.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
    g.setAttribute('aSplat', new THREE.BufferAttribute(splat, 4));
    g.setAttribute('aExtra', new THREE.BufferAttribute(extra, 4));
    g.setAttribute('aWoodland', new THREE.BufferAttribute(woodland, 4));
    g.setAttribute('aGorge', new THREE.BufferAttribute(gorge, 2));
    g.setAttribute('aCliff', new THREE.BufferAttribute(cliff, 3));
    g.boundingBox = new THREE.Box3(new THREE.Vector3(n.x0, minY, n.z0), new THREE.Vector3(n.x0 + size, maxY, n.z0 + size));
    g.boundingSphere = g.boundingBox.getBoundingSphere(new THREE.Sphere());
    const mesh = new THREE.Mesh(g, this.material);
    mesh.matrixAutoUpdate = false;
    mesh.receiveShadow = true;
    mesh.castShadow = size <= 256;
    mesh.userData.staticShadow = true;
    mesh.userData.size = size;
    mesh.userData.lastUsed = performance.now();
    return mesh;
  }

  // Returns true when the visible set matches the desired set.
  update(cx, cz, budgetMs = 5, force = false) {
    const moved = Math.hypot(cx - this.lastX, cz - this.lastZ);
    if (force || moved > 6 || !this.desired) {
      this.lastX = cx; this.lastZ = cz;
      this.desired = this.computeDesired(cx, cz).sort((a, b) => a.d - b.d);
      this.pending = this.desired.filter(n => !this.cache.has(n.key));
      this.pendingKeys = new Set(this.pending.map(n => n.key));
      for (const key of this.prepared.keys()) if (!this.pendingKeys.has(key)) this.prepared.delete(key);
      this.needsApply = true;
    }
    if (!this.needsApply) return true;
    for (const {node, mesh} of this.stream?.take('terrain') || []) {
      if (this.pendingKeys.has(node.key)) this.prepared.set(node.key, mesh);
    }
    const background = !force && this.stream?.enabled;
    const t0 = performance.now();
    while (this.pending.length && performance.now() - t0 < budgetMs) {
      const n = this.pending[0];
      const data = this.prepared.get(n.key);
      if (background && !data) break;
      this.pending.shift();
      this.pendingKeys.delete(n.key);
      this.prepared.delete(n.key);
      this.cache.set(n.key, this.buildNode(n, data));
    }
    if (this.pending.length) {
      if (background) this.stream.request('terrain', this.pending.filter(n => !this.prepared.has(n.key)).slice(0, 6));
      return false;
    }
    this.applyDesired();
    this.needsApply = false;
    return true;
  }

  applyDesired() {
    const want = new Set(this.desired.map(n => n.key));
    let changed = false, shadowsChanged = false;
    for (const key of this.visible) if (!want.has(key)) {
      const mesh = this.cache.get(key);
      this.group.remove(mesh);
      changed = true;
      if (mesh.castShadow) { shadowsChanged = true; this.shadowChanges.push(mesh.geometry.boundingBox); }
    }
    for (const key of want) if (!this.visible.has(key)) {
      const mesh = this.cache.get(key);
      mesh.userData.lastUsed = performance.now();
      this.group.add(mesh);
      changed = true;
      if (mesh.castShadow) { shadowsChanged = true; this.shadowChanges.push(mesh.geometry.boundingBox); }
    }
    this.visible = want;
    if (shadowsChanged) this.shadowRevision++;
    if (changed) this.evict();
  }

  evict() {
    if (this.cache.size < 260) return;
    const spare = [...this.cache.entries()].filter(([k]) => !this.visible.has(k)).sort((a, b) => a[1].userData.lastUsed - b[1].userData.lastUsed);
    for (let i = 0; i < spare.length - 80; i++) { spare[i][1].geometry.dispose(); this.cache.delete(spare[i][0]); }
  }

  dispose() {
    for (const m of this.cache.values()) m.geometry.dispose();
    this.cache.clear(); this.prepared.clear(); this.scene.remove(this.group); this.material.dispose();
  }
}
