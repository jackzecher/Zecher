import * as THREE from 'three';
import {rngFor} from '../core/random.js';
import {U} from './shared.js';

export function sprayMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: {uTime: U.uTime, uLightColor: U.uLightColor, uSnow: U.uSnow},
    transparent: true, depthWrite: false,
    vertexShader: `
      attribute vec4 aSpray;
      attribute vec3 aVelocity;
      uniform float uTime;
      varying float vAlpha;
      void main() {
        float t = fract(uTime * aSpray.y + aSpray.x);
        float age = t / aSpray.y;
        vec3 lift = aVelocity * age;
        lift.y -= age * age * 4.9;
        vec3 point = position + lift;
        float d = distance(point, cameraPosition);
        vAlpha = aSpray.z * smoothstep(0.005, 0.12, t) * (1.0 - smoothstep(0.55, 1.0, t))
          * (1.0 - smoothstep(16.0, 34.0, d)) * step(-0.08, lift.y);
        gl_Position = projectionMatrix * modelViewMatrix * vec4(point, 1.0);
        gl_PointSize = clamp(aSpray.w / max(gl_Position.w, 0.2), 1.0, 10.0);
      }`,
    fragmentShader: `
      uniform vec3 uLightColor; uniform float uSnow;
      varying float vAlpha;
      void main() {
        float soft = 1.0 - smoothstep(0.06, 0.5, length(gl_PointCoord - 0.5));
        gl_FragColor = vec4(vec3(0.54, 0.65, 0.68) + uLightColor * 0.15, soft * vAlpha * (1.0 - uSnow * 0.35));
      }`,
  });
}

export function makeSpray(brook, material) {
  const positions = [], parameters = [], velocities = [];
  for (let k = 0; k < brook.falls.length; k++) {
    const drop = brook.falls[k];
    if (drop < 0.68 || brook.pond && Math.hypot(brook.x[k] - brook.pond.x, brook.z[k] - brook.pond.z) < brook.pond.maxRadius) continue;
    const rng = rngFor(brook.id, 'spray', k);
    const dx = brook.x[k + 1] - brook.x[k], dz = brook.z[k + 1] - brook.z[k];
    const length = Math.hypot(dx, dz);
    if (length < 0.02) continue;
    const tx = dx / length, tz = dz / length;
    const strength = Math.min(2.1, Math.sqrt(drop));
    const count = Math.round(33 + 32 * strength);
    for (let j = 0; j < count; j++) {
      const reach = rng.range(0.79, 1.11), across = rng.range(-0.77, 0.81) * brook.width[k + 1];
      positions.push(brook.x[k] + dx * reach - tz * across, brook.level[k + 1] + rng.range(0.013, 0.075),
        brook.z[k] + dz * reach + tx * across);
      const spread = rng.range(-0.73, 0.73) * strength, drift = rng.range(-0.31, 0.95) * strength;
      velocities.push(tx * drift - tz * spread, rng.range(0.66, 1.79) * strength, tz * drift + tx * spread);
      parameters.push(rng.next(), rng.range(1.6, 3.2), rng.range(0.13, 0.48), rng.range(19, 53));
    }
  }
  if (!positions.length) return null;
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setAttribute('aSpray', new THREE.Float32BufferAttribute(parameters, 4));
  geometry.setAttribute('aVelocity', new THREE.Float32BufferAttribute(velocities, 3));
  geometry.computeBoundingSphere();
  geometry.boundingSphere.radius += 3;
  const points = new THREE.Points(geometry, material);
  points.name = 'Cascade droplets';
  points.renderOrder = 6;
  return points;
}
