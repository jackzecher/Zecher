// Seeded 2D simplex noise (after Stefan Gustavson) with fbm helpers.
import {Rng} from './random.js';

const F2 = 0.5 * (Math.sqrt(3) - 1), G2 = (3 - Math.sqrt(3)) / 6;
const GRAD = new Float32Array([1,1, -1,1, 1,-1, -1,-1, 1,0, -1,0, 0,1, 0,-1, 0.7,0.7, -0.7,0.7, 0.7,-0.7, -0.7,-0.7]);

export class Noise2D {
  constructor(seed) {
    const rng = new Rng(seed);
    const p = new Uint8Array(256);
    for (let i = 0; i < 256; i++) p[i] = i;
    for (let i = 255; i > 0; i--) { const j = Math.floor(rng.next() * (i + 1)); const t = p[i]; p[i] = p[j]; p[j] = t; }
    this.perm = new Uint8Array(512); this.permMod = new Uint8Array(512);
    for (let i = 0; i < 512; i++) { this.perm[i] = p[i & 255]; this.permMod[i] = this.perm[i] % 12; }
  }
  // Returns roughly [-1, 1].
  get(xin, yin) {
    const perm = this.perm, pm = this.permMod;
    const s = (xin + yin) * F2;
    const i = Math.floor(xin + s), j = Math.floor(yin + s);
    const t = (i + j) * G2;
    const x0 = xin - (i - t), y0 = yin - (j - t);
    const i1 = x0 > y0 ? 1 : 0, j1 = 1 - i1;
    const x1 = x0 - i1 + G2, y1 = y0 - j1 + G2;
    const x2 = x0 - 1 + 2 * G2, y2 = y0 - 1 + 2 * G2;
    const ii = i & 255, jj = j & 255;
    let n = 0, tt, g;
    tt = 0.5 - x0 * x0 - y0 * y0;
    if (tt > 0) { g = pm[ii + perm[jj]] * 2; tt *= tt; n += tt * tt * (GRAD[g] * x0 + GRAD[g + 1] * y0); }
    tt = 0.5 - x1 * x1 - y1 * y1;
    if (tt > 0) { g = pm[ii + i1 + perm[jj + j1]] * 2; tt *= tt; n += tt * tt * (GRAD[g] * x1 + GRAD[g + 1] * y1); }
    tt = 0.5 - x2 * x2 - y2 * y2;
    if (tt > 0) { g = pm[ii + 1 + perm[jj + 1]] * 2; tt *= tt; n += tt * tt * (GRAD[g] * x2 + GRAD[g + 1] * y2); }
    return 70 * n;
  }
  fbm(x, y, octaves, lacunarity = 2.03, gain = 0.5) {
    let sum = 0, amp = 1, norm = 0;
    for (let o = 0; o < octaves; o++) {
      sum += amp * this.get(x, y); norm += amp;
      amp *= gain; x = x * lacunarity + 17.13; y = y * lacunarity - 9.71;
    }
    return sum / norm;
  }
  // Ridged multifractal in [0, 1]: sharp crests where the base noise crosses zero.
  ridged(x, y, octaves, lacunarity = 2.1, gain = 0.5) {
    let sum = 0, amp = 1, norm = 0, weight = 1;
    for (let o = 0; o < octaves; o++) {
      let v = 1 - Math.abs(this.get(x, y));
      v *= v; v *= weight; weight = Math.min(1, v * 1.6);
      sum += v * amp; norm += amp;
      amp *= gain; x = x * lacunarity + 31.7; y = y * lacunarity + 7.3;
    }
    return sum / norm;
  }
}
