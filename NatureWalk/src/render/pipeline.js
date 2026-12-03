// Render pipeline: multisampled HDR scene, a low-resolution volumetric
// light pass through the sun's shadow map (light shafts through the canopy
// and mist), and a final composite with filmic tone mapping.
import * as THREE from 'three';

const FULLSCREEN = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

const VOLUME = /* glsl */`
precision highp float;
#include <packing>
varying vec2 vUv;
uniform sampler2D tDepth; uniform sampler2D tShadow;
uniform mat4 inverseProjection; uniform mat4 cameraWorld; uniform mat4 sunMatrix;
uniform vec3 lightDir; uniform vec3 lightColor; uniform vec3 ambientColor; uniform vec3 eye;
uniform float density; uniform float scatter; uniform float time; uniform float mistBase; uniform float mist;
uniform int stepCount; uniform float maxDistance;
vec3 unproject(vec2 uv, float z){ vec4 v = inverseProjection * vec4(uv * 2.0 - 1.0, z * 2.0 - 1.0, 1.0); return (cameraWorld * vec4(v.xyz / v.w, 1.0)).xyz; }
float lit(vec3 p){
  vec4 v = sunMatrix * vec4(p, 1.0); vec3 s = v.xyz / v.w;
  if (s.z <= 0.0 || s.z >= 1.0 || s.x <= 0.0 || s.x >= 1.0 || s.y <= 0.0 || s.y >= 1.0) return 1.0;
  float d = unpackRGBAToDepth(texture2D(tShadow, s.xy));
  float edge = min(min(s.x, s.y), min(1.0 - s.x, 1.0 - s.y));
  return mix(1.0, step(s.z - 0.0004, d), smoothstep(0.0, 0.08, edge));
}
void main(){
  float depth = texture2D(tDepth, vUv).r;
  vec3 end = unproject(vUv, depth);
  vec3 dl = end - eye; float len = length(dl); vec3 dir = dl / max(len, 1e-3);
  float far = min(len, maxDistance);
  float mu = dot(dir, lightDir);
  float g = 0.55;
  float phase = (1.0 - g * g) / pow(max(1.0 + g * g - 2.0 * g * mu, 0.02), 1.5) * 0.25 + 0.12;
  float dt = far / float(stepCount);
  float jitter = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  vec3 rad = vec3(0.0); float trans = 1.0;
  for (int i = 0; i < 64; i++) {
    if (i >= stepCount) break;
    vec3 p = eye + dir * ((float(i) + jitter) * dt);
    float hgt = exp(-max(p.y - mistBase, 0.0) * mix(0.2, 0.08, mist));
    float eddy = 0.8 + 0.2 * sin(p.x * 0.23 + p.z * 0.17 - time * 0.07) * sin(p.z * 0.31 + time * 0.05);
    float dens = density * (0.35 + 0.65 * hgt) * eddy;
    float ext = exp(-dens * dt);
    vec3 src = ambientColor * 0.35 + lightColor * lit(p) * phase * scatter;
    rad += trans * (1.0 - ext) * src;
    trans *= ext;
  }
  gl_FragColor = vec4(rad, trans);
}`;

const COMPOSITE = /* glsl */`
precision highp float;
varying vec2 vUv;
uniform sampler2D tColor; uniform sampler2D tDepth; uniform sampler2D tVolume;
uniform vec2 volumeSize; uniform float exposure; uniform float nearPlane; uniform float farPlane;
uniform vec3 grade; uniform float vignette; uniform float saturation;
float viewDepth(float d){ return nearPlane * farPlane / (farPlane - (farPlane - nearPlane) * d); }
vec4 volume(float depth){
  vec2 st = vUv * volumeSize - 0.5; vec2 b = floor(st), f = fract(st);
  vec4 v = vec4(0.0); float tot = 0.0;
  for (int y = 0; y < 2; y++) for (int x = 0; x < 2; x++) {
    vec2 q = (b + vec2(float(x), float(y)) + 0.5) / volumeSize;
    float d = viewDepth(texture2D(tDepth, q).r);
    vec2 w = mix(1.0 - f, f, vec2(float(x), float(y)));
    float wt = w.x * w.y * exp(-abs(d - depth) / max(0.4, depth * 0.08)) + 1e-4;
    v += texture2D(tVolume, q) * wt; tot += wt;
  }
  return v / tot;
}
vec3 aces(vec3 x){ return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
vec3 toSRGB(vec3 c){ return mix(12.92 * c, 1.055 * pow(max(c, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c)); }
void main(){
  float d = viewDepth(texture2D(tDepth, vUv).r);
  vec4 vol = volume(d);
  vec3 c = texture2D(tColor, vUv).rgb * vol.a + vol.rgb;
  c *= exposure * grade;
  float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
  c = max(mix(vec3(l), c, saturation), 0.0);
  c = toSRGB(aces(c));
  vec2 q = vUv - 0.5;
  c *= 1.0 - vignette * dot(q, q) * 1.6;
  c += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 255.0;
  gl_FragColor = vec4(c, 1.0);
}`;

export class Pipeline {
  constructor(renderer, scene, camera, light) {
    this.renderer = renderer; this.scene = scene; this.camera = camera; this.light = light;
    const gl = renderer.getContext();
    this.hdr = !!gl.getExtension('EXT_color_buffer_float') || !!gl.getExtension('EXT_color_buffer_half_float');
    const type = this.hdr ? THREE.HalfFloatType : THREE.UnsignedByteType;
    this.target = new THREE.WebGLRenderTarget(1, 1, {type, depthBuffer: true, stencilBuffer: false});
    this.target.depthTexture = new THREE.DepthTexture(1, 1, THREE.UnsignedIntType);
    this.target.depthTexture.format = THREE.DepthFormat;
    let samples = 0;
    try {
      const cs = gl.getInternalformatParameter(gl.RENDERBUFFER, this.hdr ? gl.RGBA16F : gl.RGBA8, gl.SAMPLES);
      const ds = gl.getInternalformatParameter(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, gl.SAMPLES);
      samples = Math.max(0, ...[...cs].filter(n => n <= 4 && [...ds].includes(n)));
    } catch (e) { samples = 0; }
    this.target.samples = samples;
    this.samples = samples;
    this.volumeTarget = new THREE.WebGLRenderTarget(1, 1, {type, depthBuffer: false});
    this.post = new THREE.Scene();
    this.ortho = new THREE.Camera();
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), null);
    this.quad.frustumCulled = false;
    this.post.add(this.quad);
    this.volumeMaterial = new THREE.ShaderMaterial({vertexShader: FULLSCREEN, fragmentShader: VOLUME, depthTest: false, depthWrite: false, uniforms: {
      tDepth: {value: this.target.depthTexture}, tShadow: {value: null}, inverseProjection: {value: camera.projectionMatrixInverse},
      cameraWorld: {value: camera.matrixWorld}, sunMatrix: {value: light.shadow.matrix}, lightDir: {value: new THREE.Vector3()},
      lightColor: {value: new THREE.Color()}, ambientColor: {value: new THREE.Color()}, eye: {value: camera.position},
      density: {value: 0.005}, scatter: {value: 1.5}, time: {value: 0}, mistBase: {value: 0}, mist: {value: 0},
      stepCount: {value: 40}, maxDistance: {value: 70},
    }});
    this.compositeMaterial = new THREE.ShaderMaterial({vertexShader: FULLSCREEN, fragmentShader: COMPOSITE, depthTest: false, depthWrite: false, uniforms: {
      tColor: {value: this.target.texture}, tDepth: {value: this.target.depthTexture}, tVolume: {value: this.volumeTarget.texture},
      volumeSize: {value: new THREE.Vector2(1, 1)}, exposure: {value: 1}, nearPlane: {value: camera.near}, farPlane: {value: camera.far},
      grade: {value: new THREE.Vector3(1, 1, 1)}, vignette: {value: 0.22}, saturation: {value: 1.05},
    }});
    this.ratio = 1; this.volumeScale = 0.33; this.volumetric = true; this.reflections = true;
  }

  setSize(w, h, ratio) {
    this.cssW = w; this.cssH = h; this.ratio = ratio;
    this.renderer.setPixelRatio(ratio);
    this.renderer.setSize(w, h, false);
    const pw = Math.max(1, Math.round(w * ratio)), ph = Math.max(1, Math.round(h * ratio));
    this.target.setSize(pw, ph);
    this.resizeVolume();
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  resizeVolume() {
    const vw = Math.max(1, Math.round(this.target.width * this.volumeScale)), vh = Math.max(1, Math.round(this.target.height * this.volumeScale));
    this.volumeTarget.setSize(vw, vh);
    this.compositeMaterial.uniforms.volumeSize.value.set(vw, vh);
  }

  render(env, time, water) {
    const r = this.renderer;
    const vu = this.volumeMaterial.uniforms, cu = this.compositeMaterial.uniforms;
    water?.prepareReflection(r, this.camera, time, this.target, this.hdr, this.reflections);
    r.setRenderTarget(this.target);
    r.clear();
    r.render(this.scene, this.camera);
    vu.tShadow.value = this.light.shadow.map ? this.light.shadow.map.texture : null;
    vu.lightDir.value.copy(env.lightDir); vu.lightColor.value.copy(env.lightColor);
    vu.ambientColor.value.copy(env.ambientSky).multiplyScalar(0.6);
    vu.density.value = this.volumetric ? env.haze : 0.0;
    vu.scatter.value = env.scatter; vu.time.value = time;
    vu.mistBase.value = env.fogBase ?? 0; vu.mist.value = env.mist;
    cu.exposure.value = env.exposure;
    cu.nearPlane.value = this.camera.near; cu.farPlane.value = this.camera.far;
    if (this.volumetric && vu.tShadow.value) {
      this.quad.material = this.volumeMaterial;
      r.setRenderTarget(this.volumeTarget); r.render(this.post, this.ortho);
    } else {
      r.setRenderTarget(this.volumeTarget); r.setClearColor(0x000000, 1); r.clear();
    }
    this.quad.material = this.compositeMaterial;
    r.setRenderTarget(null);
    r.render(this.post, this.ortho);
  }

  dispose() {
    this.target.dispose(); this.volumeTarget.dispose(); this.volumeMaterial.dispose(); this.compositeMaterial.dispose();
  }
}
