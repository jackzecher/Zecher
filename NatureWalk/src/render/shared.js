// Shared shader uniforms, GLSL helpers and the material patching hook.
// Every scene material goes through patch() so it receives the same wind,
// season, weather and atmosphere state.
import * as THREE from 'three';

export const U = {
  uTime: {value: 0},
  uWind: {value: new THREE.Vector3(1, 0, 0.35)},   // xz direction, y = strength 0..1.5
  uSunDir: {value: new THREE.Vector3(0.3, 0.6, 0.4).normalize()},
  uSunColor: {value: new THREE.Color(1, 0.9, 0.75)},
  uLightDir: {value: new THREE.Vector3(0.3, 0.6, 0.4).normalize()},   // sun by day, moon by night
  uLightColor: {value: new THREE.Color(1, 0.9, 0.75)},
  uFogColor: {value: new THREE.Color(0.6, 0.7, 0.8)},
  uSunFogColor: {value: new THREE.Color(1, 0.85, 0.6)},
  uFogDensity: {value: 0.00045},
  uHeightFog: {value: new THREE.Vector3(0.004, 0.0, 0.08)},  // density, base height, falloff
  uSnow: {value: 0},
  uWet: {value: 0},
  uLeafTint: {value: new THREE.Color(1, 1, 1)},
  uAutumn: {value: 0},
  uSpring: {value: 0},
  uBare: {value: 0},             // deciduous leaf loss (winter)
  uGrassColor: {value: new THREE.Color(0.32, 0.42, 0.13)},
  uGrassDry: {value: new THREE.Color(0.56, 0.5, 0.25)},
  uPlayer: {value: new THREE.Vector3()},
  uNight: {value: 0},
  uCanopyFar: {value: new THREE.Color(0.1, 0.16, 0.07)},
  uMovement: {value: 1},
  uBake: {value: 0},
};

export const GLSL_COMMON = /* glsl */`
uniform float uTime;
uniform vec3 uWind;
uniform vec3 uSunDir;
uniform vec3 uSunColor;
uniform vec3 uLightDir;
uniform vec3 uLightColor;
uniform float uSnow;
uniform float uWet;
uniform float uAutumn;
uniform float uSpring;
uniform float uBare;
uniform vec3 uPlayer;
uniform float uNight;
uniform float uMovement;
uniform float uBake;
float nwBayer(vec2 p){
  ivec2 i = ivec2(mod(p, 4.0));
  int k = i.x + i.y * 4;
  float m[16] = float[16](0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0);
  return (m[k] + 0.5) / 16.0;
}
float nwHash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float nwNoise(vec2 p){
  vec2 i = floor(p), f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(nwHash(i), nwHash(i + vec2(1,0)), u.x), mix(nwHash(i + vec2(0,1)), nwHash(i + vec2(1,1)), u.x), u.y);
}
float nwTurfGrowth(vec2 p, float dry) {
  float patches = 0.68 * nwNoise(p * 0.32 + 2.7) + 0.32 * nwNoise(p * 1.25 - 7.1);
  return smoothstep(0.24, 0.74, patches + 0.13 * (1.0 - dry));
}
// Travelling gusts: slow large waves of wind moving with the wind direction.
float nwGust(vec2 xz){
  vec2 d = normalize(uWind.xz + 1e-4);
  float along = dot(xz, d) - uTime * (3.0 + 4.0 * uWind.y);
  float g = nwNoise(vec2(along * 0.045, dot(xz, vec2(-d.y, d.x)) * 0.03));
  g = g * 0.7 + 0.3 * nwNoise(vec2(along * 0.13, uTime * 0.05));
  return smoothstep(0.2, 0.85, g);
}
`;

// Trace through a scanned height field in the surface's texture space.
// Explicit gradients keep the mip level stable as the ray crosses grooves.
export const GLSL_SURFACE_RELIEF = /* glsl */`
vec2 nwReliefUv(sampler2D heights, vec2 uv, vec2 dx, vec2 dy, vec3 eye, vec2 depthScale) {
  if (depthScale.x < 0.0001 || eye.z < 0.08) return uv;
  float grazingFade = smoothstep(0.08, 0.30, eye.z);
  vec2 ray = clamp(eye.xy / max(eye.z, 0.22), vec2(-2.6), vec2(2.6)) * depthScale * grazingFade;
  int steps = int(mix(15.0, 7.0, smoothstep(0.25, 0.95, eye.z)));
  float layer = 1.0 / float(steps);
  vec2 prev = uv;
  float prevGap = 1.0 - textureGrad(heights, uv, dx, dy).r;
  for (int i = 1; i <= 15; i++) {
    float t = float(i) * layer;
    vec2 at = uv - t * ray;
    float gap = 1.0 - textureGrad(heights, at, dx, dy).r - t;
    if (gap <= 0.0 || i == steps) {
      return mix(prev, at, clamp(prevGap / max(prevGap - gap, 1e-5), 0.0, 1.0));
    }
    prev = at;
    prevGap = gap;
  }
  return uv - ray;
}
`;

// Aerial perspective + exponential height fog, evaluated per fragment.
const FOG_PARS_VERTEX = `#ifdef USE_FOG
varying vec3 vFogWorld;
#endif`;
const FOG_VERTEX = `#ifdef USE_FOG
vFogWorld = cameraPosition + transpose(mat3(viewMatrix)) * mvPosition.xyz;
#endif`;
const FOG_PARS_FRAGMENT = `#ifdef USE_FOG
uniform vec3 fogColor;
uniform vec3 uFogColor;
uniform vec3 uSunFogColor;
uniform float uFogDensity;
uniform vec3 uHeightFog;
varying vec3 vFogWorld;
vec3 nwFogApply(vec3 col, vec3 world){
  vec3 d = world - cameraPosition;
  float dist = length(d);
  vec3 rd = d / max(dist, 1e-3);
  float b = uHeightFog.z;
  float camH = cameraPosition.y - uHeightFog.y;
  float ry = abs(rd.y) < 1e-3 ? 1e-3 : rd.y;
  float hf = uHeightFog.x * exp(-b * camH) * (1.0 - exp(-ry * dist * b)) / (ry * b);
  float amount = 1.0 - exp(-(uFogDensity * dist + max(hf, 0.0)));
  float sunAmt = pow(max(dot(rd, uSunDir), 0.0), 6.0);
  vec3 fc = mix(uFogColor, uSunFogColor, sunAmt * 0.85);
  return mix(col, fc, amount);
}
#endif`;
const FOG_FRAGMENT = `#ifdef USE_FOG
gl_FragColor.rgb = nwFogApply(gl_FragColor.rgb, vFogWorld);
#endif`;

let chunksInstalled = false;
export function installChunks() {
  if (chunksInstalled) return;
  chunksInstalled = true;
  THREE.ShaderChunk.fog_pars_vertex = FOG_PARS_VERTEX;
  THREE.ShaderChunk.fog_vertex = FOG_VERTEX;
  THREE.ShaderChunk.fog_pars_fragment = FOG_PARS_FRAGMENT;
  THREE.ShaderChunk.fog_fragment = FOG_FRAGMENT;
}

// Hook a built-in material. `opts.uniforms` adds material-specific uniforms;
// `opts.vertex`/`opts.fragment` are arrays of [search, replace] pairs applied
// to the expanded shader source; `opts.defines` are added as #defines.
export function patch(material, opts = {}) {
  installChunks();
  const key = opts.key || material.type + ':' + (opts.name || 'base');
  material.customProgramCacheKey = () => key;
  if (opts.defines) material.defines = Object.assign(material.defines || {}, opts.defines);
  material.onBeforeCompile = shader => {
    Object.assign(shader.uniforms, U, opts.uniforms || {});
    shader.vertexShader = shader.vertexShader.replace('#include <common>', '#include <common>\n' + GLSL_COMMON + (opts.vertexHead || ''));
    shader.fragmentShader = shader.fragmentShader.replace('#include <common>', '#include <common>\n' + GLSL_COMMON + (opts.fragmentHead || ''));
    for (const [a, b] of opts.vertex || []) {
      if (!shader.vertexShader.includes(a)) console.warn('patch: vertex anchor missing', a, key);
      shader.vertexShader = shader.vertexShader.replace(a, b);
    }
    for (const [a, b] of opts.fragment || []) {
      if (!shader.fragmentShader.includes(a)) console.warn('patch: fragment anchor missing', a, key);
      shader.fragmentShader = shader.fragmentShader.replace(a, b);
    }
    material.userData.shader = shader;
  };
  return material;
}

// Depth material for shadows that reproduces a vertex displacement.
export function patchedDepth(vertexPairs, opts = {}) {
  const m = new THREE.MeshDepthMaterial({depthPacking: THREE.RGBADepthPacking, alphaTest: opts.alphaTest || 0, map: opts.map || null});
  return patch(m, {key: 'depth:' + (opts.key || 'x'), vertex: vertexPairs, vertexHead: opts.vertexHead, fragmentHead: opts.fragmentHead, fragment: opts.fragment, defines: opts.defines, uniforms: opts.uniforms});
}

export function loadTexture(dataUrl, {srgb = true, repeat = true, anisotropy = 4} = {}) {
  const tex = new THREE.Texture();
  const img = new Image();
  const ready = new Promise((resolve, reject) => {
    img.onload = () => { tex.image = img; tex.needsUpdate = true; resolve(tex); };
    img.onerror = () => reject(new Error('A bundled texture could not be decoded.'));
  });
  img.src = dataUrl;
  tex.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  if (repeat) tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.anisotropy = anisotropy;
  tex.generateMipmaps = true;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.ready = ready;
  return tex;
}

export function canvasTexture(canvas, {srgb = true, repeat = false} = {}) {
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  if (repeat) tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.anisotropy = 4;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  return tex;
}
