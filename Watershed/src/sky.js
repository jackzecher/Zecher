// The sky and the air: one small analytic model shared by every shader, so
// the haze on distant hills, the reflections on water and the sky itself
// always agree in colour.
import * as THREE from 'three';
import {SUN} from './world.js';

export const sunDir = new THREE.Vector3(...SUN).normalize();

export const shared = {
  uSun: {value: sunDir},
  uSunColor: {value: new THREE.Color(1.0, 0.93, 0.82).multiplyScalar(3.1)},
  uTime: {value: 0},
};

export const SKY_GLSL = /* glsl */`
uniform vec3 uSun;
uniform vec3 uSunColor;
uniform float uTime;

float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float vnoise(vec2 p) {
  vec2 i = floor(p), f = fract(p), u = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash12(i), hash12(i + vec2(1.0, 0.0)), u.x), mix(hash12(i + vec2(0.0, 1.0)), hash12(i + 1.0), u.x), u.y);
}

// Clear-day sky: Rayleigh blue overhead paling to a hazy horizon, with a
// forward-scattering glow around the sun.
vec3 skyBase(vec3 d) {
  float y = max(d.y, 0.0);
  vec3 zenith = vec3(0.10, 0.25, 0.62);
  vec3 horizon = vec3(0.56, 0.68, 0.80);
  vec3 col = mix(horizon, zenith, pow(y, 0.5));
  float mu = max(dot(d, uSun), 0.0);
  col += uSunColor * (0.035 * pow(mu, 6.0) + 0.09 * pow(mu, 48.0));
  col += vec3(0.10, 0.09, 0.07) * exp(-y * 9.0);
  return col;
}

vec3 skyColor(vec3 d) {
  vec3 col = skyBase(d);
  if (d.y < 0.0) col = mix(col, vec3(0.30, 0.34, 0.36), clamp(-d.y * 4.0, 0.0, 1.0) * 0.6);
  return col;
}

// Height-falling exponential haze: thicker low down, thinner on hilltops.
float fogTrans(vec3 wp) {
  vec3 v = wp - cameraPosition;
  float dist = length(v);
  float dy = v.y / max(dist, 1e-3);
  const float density = 0.000115, falloff = 0.0042;
  float camH = max(cameraPosition.y, -50.0);
  float k = dy * falloff * dist;
  float integral = abs(k) > 1e-4 ? (1.0 - exp(-k)) / k : 1.0 - 0.5 * k;
  return exp(-density * exp(-camH * falloff) * dist * integral);
}
vec3 hazeColor(vec3 wp) {
  vec3 dir = normalize(wp - cameraPosition);
  return skyBase(normalize(vec3(dir.x, max(dir.y, 0.0) * 0.5 + 0.02, dir.z))) * 0.96;
}
vec3 applyFog(vec3 col, vec3 wp) {
  float t = fogTrans(wp);
  return col * t + hazeColor(wp) * (1.0 - t);
}
// Tone map and encode for the screen (for shaders that blend by hand).
vec3 toScreen(vec3 c) {
  #if defined( TONE_MAPPING )
  c = toneMapping(c);
  #endif
  return linearToOutputTexel(vec4(c, 1.0)).rgb;
}
`;

export function makeSky() {
  const material = new THREE.ShaderMaterial({
    uniforms: {...shared},
    vertexShader: /* glsl */`
      varying vec3 vDir;
      void main() {
        vDir = position;
        vec4 p = projectionMatrix * viewMatrix * vec4(position + cameraPosition, 1.0);
        gl_Position = p.xyww;
      }`,
    fragmentShader: /* glsl */`
      ${SKY_GLSL}
      varying vec3 vDir;
      void main() {
        vec3 d = normalize(vDir);
        vec3 col = skyColor(d);
        // Fair-weather cumulus drifting on a high layer.
        if (d.y > 0.0) {
          vec2 p = d.xz / (d.y + 0.08) * 1.4 + vec2(uTime * 0.004, uTime * 0.0015);
          float c = vnoise(p) * 0.55 + vnoise(p * 2.3 + 7.1) * 0.28 + vnoise(p * 5.1 - 3.7) * 0.17;
          float cover = smoothstep(0.56, 0.78, c) * smoothstep(0.0, 0.18, d.y);
          float lit = 0.75 + 0.25 * dot(d, uSun);
          vec3 cloud = mix(vec3(0.62, 0.66, 0.72), vec3(1.15, 1.10, 1.02), smoothstep(0.56, 0.9, c)) * lit * 1.25;
          col = mix(col, cloud, cover * 0.85);
        }
        float mu = dot(d, uSun);
        col += uSunColor * 14.0 * smoothstep(0.99985, 0.99993, mu);
        gl_FragColor = vec4(col, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
    side: THREE.BackSide, depthWrite: false, depthTest: false,
  });
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(100, 32, 16), material);
  mesh.frustumCulled = false;
  mesh.renderOrder = -10;
  return mesh;
}
