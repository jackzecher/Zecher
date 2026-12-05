// Background work: the heights of a band of the tile's rows.
import {height} from './terrain.js';
import {TILE, CELL, SIDE, ORIGIN} from './world.js';

self.onmessage = e => {
  const {j0, j1} = e.data;
  try {
    const H = new Float32Array((j1 - j0) * SIDE);
    for (let j = j0; j < j1; j++) for (let i = 0; i < SIDE; i++) {
      H[(j - j0) * SIDE + i] = height(ORIGIN.x - TILE / 2 + i * CELL, ORIGIN.z - TILE / 2 + j * CELL);
    }
    self.postMessage({j0, H}, [H.buffer]);
  } catch (error) {
    self.postMessage({error: String(error && error.stack || error)});
  }
};
