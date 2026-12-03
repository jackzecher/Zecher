// Sky dome: scattering gradient, sun and moon, drifting clouds, stars and
// an occasional rainbow. Output is linear HDR, tone mapped in post.
import * as THREE from 'three';
import {U} from './shared.js';

export const SKY = {
  uZenith: {value: new THREE.Color(0.18, 0.34, 0.7)},
  uHorizon: {value: new THREE.Color(0.65, 0.76, 0.9)},
  uMoonDir: {value: new THREE.Vector3(-0.3, 0.5, -0.2).normalize()},
  uCloudCover: {value: 0.35},
  uCloudDark: {value: 0},
  uStars: {value: 0},
  uRainbow: {value: 0},
  uSunVisible: {value: 1},
  uMoonPhase: {value: 0.7},
};

const vertexShader = /* glsl */`
varying vec3 vDir;
void main(){
  vDir = position;
  vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.0);
  gl_Position = p.xyww;
}`;

const fragmentShader = /* glsl */`
uniform vec3 uZenith; uniform vec3 uHorizon; uniform vec3 uSunDir; uniform vec3 uSunColor; uniform vec3 uSunFogColor; uniform vec3 uFogColor;
uniform vec3 uMoonDir; uniform float uCloudCover; uniform float uCloudDark; uniform float uStars; uniform float uRainbow; uniform float uTime;
uniform vec3 uWind; uniform float uSunVisible; uniform float uMoonPhase;
varying vec3 vDir;
float h21(vec2 p){ p = fract(p * vec2(234.34, 435.345)); p += dot(p, p + 34.23); return fract(p.x * p.y); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); vec2 u = f*f*(3.0-2.0*f);
  return mix(mix(h21(i), h21(i+vec2(1,0)), u.x), mix(h21(i+vec2(0,1)), h21(i+vec2(1,1)), u.x), u.y); }
float fbm(vec2 p){ float s = 0.0, a = 0.5; for (int i = 0; i < 5; i++){ s += a * vn(p); p = p * 2.03 + 11.7; a *= 0.5; } return s; }
vec3 rainbowColor(float t){
  // t: 0 inner (violet) .. 1 outer (red)
  vec3 c = vec3(smoothstep(0.45, 0.95, t), smoothstep(0.15, 0.55, t) * (1.0 - smoothstep(0.6, 0.95, t)), 1.0 - smoothstep(0.1, 0.5, t));
  return c * smoothstep(0.0, 0.12, t) * (1.0 - smoothstep(0.88, 1.0, t));
}
void main(){
  vec3 d = normalize(vDir);
  float h = d.y;
  float hp = max(h, 0.0);
  vec3 col = mix(uHorizon, uZenith, pow(hp, 0.5));
  // Below the horizon the sky fades into the distant haze colour.
  col = mix(col, uFogColor, smoothstep(0.02, -0.12, h));
  float sd = max(dot(d, uSunDir), 0.0);
  // Low sun warms the whole horizon band around it.
  float low = 1.0 - smoothstep(0.0, 0.35, uSunDir.y);
  col += uSunFogColor * pow(sd, 3.0) * pow(1.0 - hp, 5.0) * low * 0.9 * uSunVisible;
  col += uSunColor * (pow(sd, 12.0) * 0.12 + pow(sd, 120.0) * 0.6) * uSunVisible;
  float disc = smoothstep(0.99985, 0.99993, sd);
  col += uSunColor * disc * 18.0 * uSunVisible * (1.0 - uCloudCover * 0.6);
  // Moon.
  float md = dot(d, uMoonDir);
  float moonDisc = smoothstep(0.99955, 0.99965, md);
  vec2 mp = vec2(dot(d, normalize(cross(uMoonDir, vec3(0,1,0)))), d.y - uMoonDir.y);
  float phase = smoothstep(-0.006, 0.006, mp.x * 90.0 + (uMoonPhase - 0.5) * 1.6);
  vec3 moonCol = vec3(0.9, 0.92, 1.0) * (0.75 + 0.25 * vn(mp * 3000.0));
  col += moonCol * moonDisc * mix(0.25, 1.0, phase) * 2.2 * uStars;
  col += vec3(0.25, 0.3, 0.45) * pow(max(md, 0.0), 200.0) * 0.5 * uStars;
  // Stars.
  if (uStars > 0.01 && h > 0.0) {
    // One possible star per cell of a 3D grid, drawn as a tiny round point.
    vec3 p = d * 150.0, c = floor(p);
    float star = h21(c.xz * 1.37 + c.y * 3.17);
    vec3 r = vec3(h21(c.xy + c.z * 17.0), h21(c.yz + c.x * 31.0), h21(c.zx + c.y * 7.0));
    vec3 sp = normalize(c + 0.3 + 0.4 * r);
    float dist = length(d - sp);
    float mag = pow(h21(c.zy * 2.3 + 5.1), 3.0);
    float tw = 0.7 + 0.3 * sin(uTime * (1.5 + star * 4.0) + star * 40.0);
    float s = step(0.965, star) * smoothstep(0.0021 + 0.0012 * mag, 0.0004, dist) * (0.25 + 1.6 * mag) * tw * smoothstep(0.0, 0.2, h);
    col += mix(vec3(1.0, 0.85, 0.7), vec3(0.8, 0.88, 1.0), r.x) * s * uStars * (1.0 - uCloudCover);
    // The faint band of the galaxy.
    float band = exp(-pow(dot(d, normalize(vec3(0.3, 0.55, 0.78))) * 3.2, 2.0));
    col += vec3(0.05, 0.055, 0.08) * band * fbm(d.xz * 9.0) * uStars * (1.0 - uCloudCover);
  }
  // Clouds on a curved layer, drifting with the wind.
  if (h > -0.02) {
    vec2 uv = d.xz / (h + 0.1) * 0.85 + uWind.xz * uTime * 0.0035;
    float n = fbm(uv * 1.6);
    n += 0.35 * fbm(uv * 5.0 + 3.0) - 0.15;
    float cover = smoothstep(1.0 - uCloudCover * 1.05, 1.18 - uCloudCover * 0.75, n);
    float thick = smoothstep(0.4, 1.0, n);
    // Cloud tops are only as bright as the sky around them (dim at night,
    // with a little moonlight).
    float skyL = clamp(dot(uHorizon, vec3(0.3, 0.5, 0.2)) * 1.4, 0.0, 1.0);
    vec3 lit = mix(uHorizon * 1.15, vec3(skyL), 0.55) * (0.7 + 0.6 * pow(sd, 4.0)) + vec3(0.035, 0.04, 0.055) * uStars;
    lit += uSunFogColor * pow(sd, 2.0) * low * 0.8;
    vec3 shade = mix(uHorizon, uZenith, 0.4) * 0.62;
    vec3 cloud = mix(lit, shade, thick * (0.6 + 0.4 * uCloudDark));
    cloud = mix(cloud, vec3(dot(cloud, vec3(0.33))) * 0.85, uCloudDark * 0.7);
    float fade = smoothstep(-0.02, 0.18, h);
    col = mix(col, cloud, cover * fade * 0.95);
    // Silver lining near the sun.
    col += uSunColor * pow(sd, 30.0) * cover * (1.0 - thick) * 0.6 * uSunVisible;
  }
  // Rainbow: a 42 degree circle around the antisolar point.
  if (uRainbow > 0.01) {
    float a = degrees(acos(clamp(dot(d, -uSunDir), -1.0, 1.0)));
    float t = (a - 40.0) / 2.8;
    vec3 rb = rainbowColor(clamp(t, 0.0, 1.0)) * step(0.0, t) * step(t, 1.0);
    float t2 = (a - 50.5) / 3.5;   // faint secondary bow, colours reversed
    rb += rainbowColor(1.0 - clamp(t2, 0.0, 1.0)) * step(0.0, t2) * step(t2, 1.0) * 0.3;
    col += rb * uRainbow * 0.5 * smoothstep(0.0, 0.08, h) * mix(uHorizon, vec3(1.0), 0.3);
  }
  gl_FragColor = vec4(col, 1.0);
}`;

export function createSky() {
  const geo = new THREE.SphereGeometry(1000, 48, 24);
  const mat = new THREE.ShaderMaterial({
    vertexShader, fragmentShader, side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: Object.assign({}, SKY, {uSunDir: U.uSunDir, uSunColor: U.uSunColor, uSunFogColor: U.uSunFogColor, uFogColor: U.uFogColor, uTime: U.uTime, uWind: U.uWind}),
  });
  const mesh = new THREE.Mesh(geo, mat);
  mesh.frustumCulled = false;
  mesh.renderOrder = -100;
  mesh.name = 'sky';
  return mesh;
}
