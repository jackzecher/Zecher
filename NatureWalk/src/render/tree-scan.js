import * as THREE from 'three';
import MESHES from 'nw:meshes';
import {GLSL_SURFACE_RELIEF, patch} from './shared.js';

const meshFiles = new Map();
export async function loadScanMeshes() {
  await Promise.all(Object.entries(MESHES).map(async ([name, url]) => {
    if (url.startsWith('data:') || meshFiles.has(name)) return;
    const response = await fetch(url);
    if (!response.ok) throw new Error(`Could not load ${name} (${response.status}).`);
    meshFiles.set(name, new Uint8Array(await response.arrayBuffer()));
  }));
}

// A scan stores position and UV as 16-bit integers within per-axis bounds,
// then packed signed normals and indices. The third header field is
// the wood material boundary or the number of vertices per leaf.
export function scanGeometry(name, leaves = false, sinkBase = !leaves) {
  const file = name + '.bin';
  let bytes = meshFiles.get(file);
  if (!bytes) {
    const encoded = MESHES[file];
    if (!encoded?.startsWith('data:')) throw new Error('Missing mesh: ' + file);
    const raw = atob(encoded.slice(encoded.indexOf(',') + 1));
    bytes = Uint8Array.from(raw, char => char.charCodeAt(0));
    meshFiles.set(file, bytes);
  }
  const [vertices, indices, split] = new Uint32Array(bytes.buffer, 0, 3);
  const Index = vertices > 65535 ? Uint32Array : Uint16Array;
  const stride = Index.BYTES_PER_ELEMENT;
  const indexOffset = Math.ceil((52 + vertices * 13) / stride) * stride;
  if (!vertices || indexOffset + indices * stride !== bytes.length || split < 1) {
    throw new Error('Invalid offline tree mesh: ' + name);
  }
  const geometry = new THREE.BufferGeometry();
  const range = new Float32Array(bytes.buffer, 12, 10);
  const coords = new Uint16Array(bytes.buffer, 52, vertices * 5);
  const normal = new Int8Array(bytes.buffer, 52 + vertices * 10, vertices * 3);
  const unpacked = new Float32Array(vertices * 8);
  for (let i = 0; i < vertices; i++) {
    const at = i * 8, q = i * 5, n = i * 3;
    for (let a = 0; a < 3; a++) {
      unpacked[at + a] = range[a] + range[5 + a] * coords[q + a] / 65535;
      unpacked[at + a + 3] = normal[n + a] / 127;
    }
    for (let a = 3; a < 5; a++) unpacked[at + a + 3] = range[a] + range[5 + a] * coords[q + a] / 65535;
    if (sinkBase) {
      // Let the grass and terrain cover the thin ground pad from the scan.
      const y = unpacked[at + 1];
      unpacked[at + 1] = y - 0.45 * (1 - THREE.MathUtils.smoothstep(y, 0.03, 0.56));
    }
  }
  const buffer = new THREE.InterleavedBuffer(unpacked, 8);
  geometry.setAttribute('position', new THREE.InterleavedBufferAttribute(buffer, 3, 0));
  geometry.setAttribute('normal', new THREE.InterleavedBufferAttribute(buffer, 3, 3));
  geometry.setAttribute('uv', new THREE.InterleavedBufferAttribute(buffer, 2, 6));
  geometry.setIndex(new THREE.BufferAttribute(new Index(bytes.buffer, indexOffset, indices), 1));
  if (leaves) {
    const ranks = new Float32Array(vertices);
    for (let start = 0; start < vertices; start += split) {
      const rank = ((Math.imul(start / split + 1, 0x9e3779b1) >>> 0) % 8191) / 8191;
      ranks.fill(rank, start, start + split);
    }
    geometry.setAttribute('aLeafRank', new THREE.BufferAttribute(ranks, 1));
  } else if (split < indices) {
    geometry.addGroup(0, split, 0);
    geometry.addGroup(split, indices - split, 1);
  }
  geometry.computeBoundingBox();
  geometry.computeBoundingSphere();
  return geometry;
}

export function trunkFootprint(geometry) {
  const pos = geometry.getAttribute('position'), indices = geometry.getIndex();
  const slices = [0.045, 0.215];
  const rays = 32;
  const points = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
  const a = new THREE.Vector3(), b = new THREE.Vector3();
  return slices.map(height => {
    const outline = new Float32Array(rays);
    for (let i = 0; i < indices.count; i += 3) {
      const i0 = indices.getX(i), i1 = indices.getX(i + 1), i2 = indices.getX(i + 2);
      const y0 = pos.getY(i0), y1 = pos.getY(i1), y2 = pos.getY(i2);
      if (height < Math.min(y0, y1, y2) || height >= Math.max(y0, y1, y2)) continue;
      points[0].fromBufferAttribute(pos, i0);
      points[1].fromBufferAttribute(pos, i1);
      points[2].fromBufferAttribute(pos, i2);
      let count = 0;
      for (let j = 0; j < points.length; j++) {
        const p = points[j], q = points[(j + 1) % points.length];
        if ((p.y > height) === (q.y > height)) continue;
        const hit = count++ === 0 ? a : b;
        hit.lerpVectors(p, q, (height - p.y) / (q.y - p.y));
      }
      if (count !== 2) continue;
      const sx = b.x - a.x, sz = b.z - a.z;
      for (let j = 0; j < rays; j++) {
        const angle = j * Math.PI * 2 / rays;
        const dx = Math.cos(angle), dz = Math.sin(angle), divisor = dx * sz - dz * sx;
        if (Math.abs(divisor) < 1e-7) continue;
        const edge = (a.x * dz - a.z * dx) / divisor;
        const distance = (a.x * sz - a.z * sx) / divisor;
        if (edge >= 0 && edge <= 1 && distance > outline[j]) outline[j] = distance;
      }
    }
    return outline;
  });
}

const LEAF_SWAY = `
  float wind = uMovement * (1.0 - uBake) * uWind.y * smoothstep(1.0, 15.0, position.y);
  vec3 gust = vec3(uWind.x, 0.12, uWind.z) * sin(uTime * 1.91 + position.x * 0.71 + position.z * 0.4);
  transformed += gust * wind * 0.09;
`;
const LEAF_MOVEMENT = `${LEAF_SWAY}
  if (aLeafRank < uBare * 0.99) transformed = vec3(0.0);
`;

export function createScannedTreeMaterials(textures) {
  const wood = ['trunk', 'bough'].map(name => {
    const data = textures[name];
    const material = new THREE.MeshStandardMaterial({
      map: data.color, normalMap: data.normal, aoMap: data.arm, aoMapIntensity: 0.83,
      roughnessMap: data.arm, roughness: 0.91, metalness: 0,
    });
    patch(material, {name: 'scanned-' + name,
      fragment: [['#include <map_fragment>', '#include <map_fragment>\n diffuseColor.rgb *= 1.0 - uWet * 0.19;']],
    });
    return material;
  });
  const leaf = new THREE.MeshStandardMaterial({
    map: textures.leaves, alphaTest: 0.39, side: THREE.DoubleSide, roughness: 0.78,
  });
  leaf.alphaToCoverage = textures.msaa;
  const leafVertex = {vertexHead: 'attribute float aLeafRank;',
    vertex: [['#include <begin_vertex>', '#include <begin_vertex>\n' + LEAF_MOVEMENT]]};
  patch(leaf, {name: 'scanned-leaf', ...leafVertex,
    fragment: [
      ['#include <map_fragment>', `#include <map_fragment>
        diffuseColor.rgb *= mix(vec3(1.04, 1.16, 0.86), vec3(1.9, 0.91, 0.35), uAutumn);
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.91, 0.95, 1.0), uSnow * 0.29);`],
      ['#include <opaque_fragment>', `
        vec3 sunView = normalize(mat3(viewMatrix) * uLightDir);
        float transmission = max(0.0, -dot(normal, sunView));
        outgoingLight += diffuseColor.rgb * uLightColor * transmission * (1.0 - uBake) * 0.38;
        #include <opaque_fragment>`],
    ],
  });
  const depth = new THREE.MeshDepthMaterial({map: textures.leaves, alphaTest: 0.39,
    side: THREE.DoubleSide, depthPacking: THREE.RGBADepthPacking});
  patch(depth, {name: 'scanned-leaf-depth', ...leafVertex});
  return {wood, leaf, depth};
}

function studyBarkMaterial(textures, broken = false) {
  const material = new THREE.MeshStandardMaterial({
    map: textures.studyBark, normalMap: textures.studyBarkNormal,
    normalScale: new THREE.Vector2(1.12, 1.12), roughness: 0.9,
  });
  const fiber = broken ? 'varying float vSpruceFiber; varying vec3 vSpruceWood;' : '';
  return patch(material, {
    name: broken ? 'spruce-study-broken-wood' : 'spruce-study-bark',
    uniforms: {tSpruceRelief: {value: textures.studyBarkRelief}},
    vertexHead: (broken ? 'attribute float aExposedWood;' : '') + fiber,
    fragmentHead: 'uniform sampler2D tSpruceRelief;' + fiber + GLSL_SURFACE_RELIEF,
    vertex: [['#include <uv_vertex>', `#include <uv_vertex>
      vMapUv = uv * vec2(${broken ? '1.0, 1.8' : '2.0, 8.65'});
      vNormalMapUv = vMapUv;
      ${broken ? 'vSpruceFiber = aExposedWood; vSpruceWood = position;' : ''}`]],
    fragment: [
      ['#include <map_fragment>', `
        vec2 barkDx = dFdx(vMapUv), barkDy = dFdy(vMapUv);
        mat3 barkFrame = getTangentFrame(-vViewPosition, normalize(vNormal), vMapUv);
        vec3 barkEye = normalize(transpose(barkFrame) * vViewPosition);
        float nearBark = 1.0 - smoothstep(2.9, 6.5, length(vViewPosition));
        float fiber = ${broken ? 'vSpruceFiber' : '0.0'};
        vec2 barkUV = nwReliefUv(tSpruceRelief, vMapUv, barkDx, barkDy, barkEye,
          vec2(${broken ? '0.015, 0.012' : '0.022, 0.041'}) * nearBark * (1.0 - fiber));
        vec3 barkRelief = textureGrad(tSpruceRelief, barkUV, barkDx, barkDy).rgb;
        vec3 barkColor = textureGrad(map, barkUV, barkDx, barkDy).rgb;
        vec3 shade = mix(vec3(0.64, 0.65, 0.65), vec3(1.19, 1.18, 1.15), barkRelief.g);
        diffuseColor.rgb *= barkColor * shade;
        ${broken ? `
          float grain = nwNoise(vec2(vSpruceWood.x + vSpruceWood.z * 0.82, vSpruceWood.y) * vec2(880.0, 76.0));
          float split = nwNoise(vec2(vSpruceWood.z + vSpruceWood.y * 0.57, vSpruceWood.x) * vec2(310.0, 81.0));
          vec3 weathered = mix(vec3(0.100, 0.070, 0.046), vec3(0.36, 0.27, 0.19), 0.56 * split + 0.44 * grain);
          diffuseColor.rgb = mix(diffuseColor.rgb, weathered, smoothstep(0.16, 0.96, fiber));` : ''}
        diffuseColor.rgb *= 1.0 - uWet * 0.23;`],
      ['#include <roughnessmap_fragment>', `
        float roughnessFactor = clamp(mix(0.78, 1.0, barkRelief.b) - uWet * 0.17, 0.4, 1.0);`],
      ['#include <normal_fragment_maps>', `
        vec3 barkNormal = textureGrad(normalMap, barkUV, barkDx, barkDy).xyz * 2.0 - 1.0;
        barkNormal.xy *= normalScale * (1.0 - fiber * 0.75);
        normal = normalize(tbn * barkNormal);`],
    ],
  });
}

export function createSpruceMaterials(textures, study = false, {closeSprays = false, msaa = false} = {}) {
  const wood = [1, 0.52].map((shade, index) => {
    if (study && index === 0) return studyBarkMaterial(textures);
    const material = new THREE.MeshStandardMaterial({
      map: textures.bark, normalMap: textures.barkNormal,
      color: new THREE.Color(shade, shade * 0.94, shade * 0.89),
      normalScale: new THREE.Vector2(0.86, 0.86), roughness: 0.91,
    });
    patch(material, {name: 'spruce-wood-' + index,
      fragment: [['#include <map_fragment>',
      '#include <map_fragment>\n diffuseColor.rgb *= 1.0 - uWet * 0.23;']]});
    return material;
  });
  if (study) wood.push(studyBarkMaterial(textures, true));
  const leaf = new THREE.MeshStandardMaterial({
    map: textures.needles, normalMap: textures.needlesNormal, alphaTest: 0.48,
    normalScale: new THREE.Vector2(0.72, 0.72), side: THREE.DoubleSide, roughness: 0.84,
  });
  leaf.alphaToCoverage = msaa;
  const vertex = [['#include <begin_vertex>', '#include <begin_vertex>\n' + LEAF_SWAY]];
  const close = closeSprays || study;
  const viewHead = close ? 'varying vec3 vSpruceWorld; varying float vSpruceHeight;' : '';
  const closeNeedles = close ? `
      float eyeDistance = distance(vSpruceWorld, cameraPosition);
      float lower = 1.0 - smoothstep(4.65, 5.55, vSpruceHeight);
      diffuseColor.a *= mix(1.0, smoothstep(0.92, 3.0, eyeDistance), lower * ${study ? '1.0' : '0.72'});
    ` : '';
  patch(leaf, {key: study ? 'spruce-study-sprays' : close ? 'spruce-near-sprays' : 'spruce-needle-sprays',
    vertexHead: viewHead, fragmentHead: viewHead,
    vertex: close ? [['#include <begin_vertex>', '#include <begin_vertex>\n' + LEAF_SWAY + `
      vSpruceWorld = (modelMatrix * instanceMatrix * vec4(transformed, 1.0)).xyz;
      vSpruceHeight = position.y;`]] : vertex, fragment: [
    ['#include <map_fragment>', `#include <map_fragment>
      diffuseColor.rgb *= vec3(1.48, 1.57, 1.35) * (1.0 - uWet * 0.19);
      ${closeNeedles}`],
    ['#include <lights_fragment_end>', `#include <lights_fragment_end>
      vec3 lightView = normalize(mat3(viewMatrix) * uLightDir);
      float backlight = 0.15 + 0.32 * max(0.0, -dot(normal, lightView));
      reflectedLight.indirectDiffuse += diffuseColor.rgb * uLightColor * backlight * (1.0 - uBake);`],
  ]});
  const depth = new THREE.MeshDepthMaterial({map: textures.needles, alphaTest: 0.48,
    side: THREE.DoubleSide, depthPacking: THREE.RGBADepthPacking});
  patch(depth, {name: 'spruce-needle-depth', vertex});
  return {wood, leaf, depth};
}
