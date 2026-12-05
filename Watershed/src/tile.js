// The tile: its heights are worked out in background workers (a band of
// rows each), then drawn as a grid of blocks. Coordinates are local: the
// tile spans -TILE/2..TILE/2 in x and z.
import * as THREE from 'three';
import workerSource from 'ws:worker';
import {TILE, CELL, SIDE, BLOCKS} from './world.js';

export async function buildTile() {
  const count = Math.max(1, Math.min(4, (navigator.hardwareConcurrency || 2) - 1));
  const url = URL.createObjectURL(new Blob([workerSource], {type: 'text/javascript'}));
  const workers = Array.from({length: count}, () => new Worker(url));
  const H = new Float32Array(SIDE * SIDE);
  try {
    await Promise.all(workers.map((w, k) => new Promise((resolve, reject) => {
      w.onmessage = e => { if (e.data.error) reject(new Error(e.data.error)); else { H.set(e.data.H, e.data.j0 * SIDE); resolve(); } };
      w.onerror = e => reject(new Error(e.message || 'Worker failed'));
      w.postMessage({j0: Math.floor(k * SIDE / count), j1: Math.floor((k + 1) * SIDE / count)});
    })));
  } finally {
    workers.forEach(w => w.terminate());
    URL.revokeObjectURL(url);
  }
  let lo = Infinity, hi = -Infinity;
  for (const h of H) { lo = Math.min(lo, h); hi = Math.max(hi, h); }
  return {H, lo, hi};
}

// Ground height at a local point (bilinear between grid points).
export function heightAt(tile, x, z) {
  const u = Math.min(SIDE - 1, Math.max(0, (x + TILE / 2) / CELL)), v = Math.min(SIDE - 1, Math.max(0, (z + TILE / 2) / CELL));
  const i = Math.min(SIDE - 2, Math.floor(u)), j = Math.min(SIDE - 2, Math.floor(v)), fu = u - i, fv = v - j, H = tile.H;
  const a = H[j * SIDE + i], b = H[j * SIDE + i + 1], c = H[(j + 1) * SIDE + i], d = H[(j + 1) * SIDE + i + 1];
  return a + (b - a) * fu + (c - a) * fv + (a - b - c + d) * fu * fv;
}

export function tileMeshes(tile, material) {
  const H = tile.H, group = new THREE.Group();
  const Q = (SIDE - 1) / BLOCKS, P = Q + 1;     // cells and vertices along a block
  for (let bj = 0; bj < BLOCKS; bj++) for (let bi = 0; bi < BLOCKS; bi++) {
    const pos = new Float32Array(P * P * 3);
    for (let j = 0; j < P; j++) for (let i = 0; i < P; i++) {
      const gi = bi * Q + i, gj = bj * Q + j, v = j * P + i;
      pos[v * 3] = gi * CELL - TILE / 2; pos[v * 3 + 1] = H[gj * SIDE + gi]; pos[v * 3 + 2] = gj * CELL - TILE / 2;
    }
    // Split each cell along its lower diagonal, so valleys stay valleys and
    // ridges stay ridges instead of being cut across.
    const index = new Uint16Array(Q * Q * 6);
    let k = 0;
    for (let j = 0; j < Q; j++) for (let i = 0; i < Q; i++) {
      const a = j * P + i, b = a + 1, c = a + P, d = c + 1;
      if (pos[a * 3 + 1] + pos[d * 3 + 1] < pos[b * 3 + 1] + pos[c * 3 + 1]) {
        index[k++] = a; index[k++] = c; index[k++] = d; index[k++] = a; index[k++] = d; index[k++] = b;
      } else {
        index[k++] = a; index[k++] = c; index[k++] = b; index[k++] = b; index[k++] = c; index[k++] = d;
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setIndex(new THREE.BufferAttribute(index, 1));
    geo.computeBoundingBox(); geo.computeBoundingSphere();
    group.add(new THREE.Mesh(geo, material));
  }
  return group;
}
