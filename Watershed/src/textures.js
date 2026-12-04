// Ground textures (embedded JPEGs) packed into two texture arrays, and a
// procedurally made, seamlessly tiling ripple normal map for water.
import * as THREE from 'three';
import sources from 'ws:textures';

export const LAYERS = ['grass', 'mud', 'rock', 'sand', 'shore'];
const SIZE = 1024;

function decode(src) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error('Could not decode a ground texture'));
    img.src = src;
  });
}

export async function loadGround(renderer) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = SIZE;
  const ctx = canvas.getContext('2d', {willReadFrequently: true});
  const make = async suffix => {
    const data = new Uint8Array(SIZE * SIZE * 4 * LAYERS.length);
    for (let l = 0; l < LAYERS.length; l++) {
      const img = await decode(sources[LAYERS[l] + suffix]);
      ctx.clearRect(0, 0, SIZE, SIZE);
      ctx.drawImage(img, 0, 0, SIZE, SIZE);
      data.set(ctx.getImageData(0, 0, SIZE, SIZE).data, l * SIZE * SIZE * 4);
    }
    const tex = new THREE.DataArrayTexture(data, SIZE, SIZE, LAYERS.length);
    tex.format = THREE.RGBAFormat;
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.minFilter = THREE.LinearMipmapLinearFilter;
    tex.magFilter = THREE.LinearFilter;
    tex.generateMipmaps = true;
    tex.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
    tex.needsUpdate = true;
    return tex;
  };
  const color = await make('_color');
  color.colorSpace = THREE.SRGBColorSpace;
  const normal = await make('_normal');
  return {color, normal};
}

// Tileable ripples: a sum of waves whose wave numbers are whole numbers of
// cycles across the tile, so the map wraps without a seam.
export function makeRipples() {
  const S = 256, data = new Uint8Array(S * S * 4);
  const waves = [];
  let seed = 7;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (let n = 0; n < 48; n++) {
    let kx = 0, kz = 0;
    while (kx === 0 && kz === 0) { kx = Math.round((rnd() * 2 - 1) * 14); kz = Math.round((rnd() * 2 - 1) * 14); }
    const k = Math.hypot(kx, kz);
    waves.push([kx, kz, 1 / Math.pow(k, 1.6), rnd() * Math.PI * 2]);
  }
  for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) {
    let dx = 0, dz = 0;
    for (const [kx, kz, a, p] of waves) {
      const c = Math.cos((kx * i + kz * j) / S * Math.PI * 2 + p) * a * Math.PI * 2;
      dx += c * kx; dz += c * kz;
    }
    const o = (j * S + i) * 4, sc = 0.022;
    const nx = -dx * sc, nz = -dz * sc, l = Math.hypot(nx, nz, 1);
    data[o] = Math.round((nx / l * 0.5 + 0.5) * 255);
    data[o + 1] = Math.round((nz / l * 0.5 + 0.5) * 255);
    data[o + 2] = Math.round((1 / l * 0.5 + 0.5) * 255);
    data[o + 3] = 255;
  }
  const tex = new THREE.DataTexture(data, S, S, THREE.RGBAFormat);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.generateMipmaps = true;
  tex.needsUpdate = true;
  return tex;
}
