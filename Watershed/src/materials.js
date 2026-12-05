// The ground's look: elevation only. No light, shading or haze: each point
// is a shade of grey set by its height, dark at the tile's lowest point and
// light at its highest.
import * as THREE from 'three';

export function makeGround(lo, hi) {
  return new THREE.ShaderMaterial({
    uniforms: {uLo: {value: lo}, uHi: {value: hi}},
    vertexShader: /* glsl */`
      varying float vHeight;
      void main() {
        vHeight = position.y;
        gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0);
      }`,
    fragmentShader: /* glsl */`
      uniform float uLo, uHi;
      varying float vHeight;
      void main() {
        float t = clamp((vHeight - uLo) / (uHi - uLo), 0.0, 1.0);
        gl_FragColor = vec4(vec3(mix(0.08, 0.96, t)), 1.0);
      }`,
  });
}
