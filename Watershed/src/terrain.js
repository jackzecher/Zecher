// The land: one deterministic height function, in metres. Broad regions
// decide whether a place is low rolling country, hills or mountains; an
// erosion filter then cuts slope-aligned gullies so ridges and valleys read
// like weathered ground, and a little small relief roughens the surface.
import {noise, N, hash} from './noise.js';

export const SEED = 90217;
const TAU = Math.PI * 2;

// Gradient of the last macroHeight() call (metres per metre).
export const G = {x: 0, z: 0};

// Slope-aligned gully noise (after Clay John and Rune Skovbo Johansen):
// stripes oriented down the slope, blended over a jittered cell grid.
const E = {v: 0, dx: 0, dz: 0};
function gullies(x, z, dirX, dirZ, seed) {
  const ix = Math.floor(x), iz = Math.floor(z), fx = x - ix, fz = z - iz;
  let v = 0, dx = 0, dz = 0, wt = 1e-6;
  for (let j = -1; j <= 2; j++) {
    for (let i = -1; i <= 2; i++) {
      const h = hash(ix + i, iz + j, seed);
      const px = fx - i - ((h & 1023) / 1023 - 0.5) * 0.9;
      const pz = fz - j - (((h >>> 10) & 1023) / 1023 - 0.5) * 0.9;
      const q = 1 - (px * px + pz * pz) * 0.42;
      if (q <= 0) continue;
      const w = q * q;
      const m = (px * dirX + pz * dirZ) * TAU;
      const s = Math.sin(m);
      v += Math.cos(m) * w; dx -= s * dirX * w; dz -= s * dirZ * w;
      wt += w;
    }
  }
  E.v = v / wt; E.dx = dx / wt * TAU; E.dz = dz / wt * TAU;
}

const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

// The land's large shapes, without the small relief.
export function macroHeight(x, z) {
  // Broad swells and basins, several kilometres across.
  let c = 0, cdx = 0, cdz = 0, a = 1, f = 1 / 6500;
  for (let i = 0; i < 5; i++) {
    c += a * noise(x * f, z * f, SEED + i * 31);
    cdx += a * N.dx * f; cdz += a * N.dz * f;
    a *= 0.5; f *= 2.07;
  }
  const base = 34 + 190 * c, bdx = 190 * cdx, bdz = 190 * cdz;

  // Regional character, 0..1 each: how mountainous and how hilly a place is.
  const mountain = smooth(0.08, 0.6, noise(x / 9000 + 17.3, z / 9000 - 4.1, SEED + 7) + 0.5 * noise(x / 4100, z / 4100, SEED + 8));
  const hilly = smooth(-0.35, 0.35, noise(x / 5200 - 9.2, z / 5200 + 3.3, SEED + 9));
  const upland = smooth(-10, 70, base);

  // Rolling hills: derivative-damped fBm keeps valley floors smooth.
  let hs = 0, sx = 0, sz = 0, hdx = 0, hdz = 0; a = 1; f = 1 / 1400;
  for (let i = 0; i < 5; i++) {
    noise(x * f + 3.1 * i, z * f - 1.7 * i, SEED + 100 + i);
    sx += N.dx; sz += N.dz;
    const damp = 1 / (1 + 0.6 * (sx * sx + sz * sz));
    hs += a * N.v * damp; hdx += a * N.dx * f * damp; hdz += a * N.dz * f * damp;
    a *= 0.48; f *= 2.1;
  }
  const hillAmp = (18 + 95 * hilly + 60 * mountain) * (0.35 + 0.65 * upland);
  let h = base + hillAmp * hs;
  let gx = bdx + hillAmp * hdx, gz = bdz + hillAmp * hdz;

  // Mountains: ridged noise, sharpened and weighted so peaks keep detail.
  if (mountain * upland > 0) {   // exactly 0 outside, so no step at the edge
    let r = 0, rdx = 0, rdz = 0, w = 1; a = 1; f = 1 / 2600;
    for (let i = 0; i < 5; i++) {
      const n = noise(x * f - 7.7 * i, z * f + 2.9 * i, SEED + 200 + i);
      // A rounded |n|: broad ridges are rounded, fine ones sharp. A true
      // |n| creases every zero line of the noise, and those are closed
      // loops that read as crater rims on open slopes.
      const e = 0.16 / (1 + 1.5 * i), an = Math.sqrt(n * n + e * e) - e, ds = n / (an + e);
      const q = 1 - an * 1.6;
      const v = q * q * w;
      r += a * v; rdx += a * 2 * q * w * -1.6 * ds * N.dx * f; rdz += a * 2 * q * w * -1.6 * ds * N.dz * f;
      w = Math.tanh(v * 1.5);
      a *= 0.47; f *= 2.05;
    }
    const amp = 520 * mountain * upland;
    h += amp * (r - 0.25); gx += amp * rdx; gz += amp * rdz;
  }

  // Gullies scaled by steepness: none on flats, strong on mountainsides.
  const slope = Math.hypot(gx, gz);
  if (slope > 1e-6) {
    let dX = -gz / slope, dZ = gx / slope;
    // (Eased in with tanh: a hard cap here leaves a crease along every line
    // where the slope crosses it.)
    const strength = Math.tanh(slope * 2.6) * (8 + 26 * mountain + 8 * hilly);
    let scale = 1 / 140, amp = 1, acc = 0;
    for (let i = 0; i < 3; i++) {
      gullies(x * scale, z * scale, dX, dZ, SEED + 300 + i);
      acc += amp * E.v;
      // Bend the next octave's stripes along this octave's own slope.
      const ndx = gx + strength * amp * E.dx * scale, ndz = gz + strength * amp * E.dz * scale;
      const l = Math.hypot(ndx, ndz) || 1;
      dX = -ndz / l; dZ = ndx / l;
      amp *= 0.45; scale *= 2.1;
    }
    h += strength * (acc - 0.35);
  }

  G.x = gx; G.z = gz;
  return h;
}

// Small relief: stronger on slopes, gentle on flats.
export function microHeight(x, z, slope) {
  const r = 0.5 + Math.min(2.5, slope * 3);
  return r * (0.55 * noise(x / 23, z / 23, SEED + 500) + 0.28 * noise(x / 9.3, z / 9.3, SEED + 501))
    + 0.09 * noise(x / 3.1, z / 3.1, SEED + 502);
}

export function height(x, z) {
  const h = macroHeight(x, z);
  return h + microHeight(x, z, Math.hypot(G.x, G.z));
}
