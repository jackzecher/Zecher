// The land: one deterministic height function, in metres, with the sea at 0.
// Broad regions decide whether a place is lowland, rolling hills or mountains;
// an erosion filter then cuts slope-aligned gullies so ridges and valleys read
// like weathered ground rather than lumpy noise. macroHeight() is what water
// sees; height() adds the small bumps you only notice underfoot.
import {noise, N, hash, smoothstep} from './noise.js';

export const SEED = 90217;
const TAU = Math.PI * 2;

// Gradient of the last macro evaluation (metres per metre), for slope-aware callers.
export const G = {x: 0, z: 0};

function fbm(x, z, octaves, seed) {
  let v = 0, a = 0.5, f = 1;
  for (let i = 0; i < octaves; i++) {
    v += a * noise(x * f, z * f, seed + i * 131);
    a *= 0.5; f *= 2.03;
  }
  return v;
}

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

export function macroHeight(x, z) {
  // Continental shelf: where land and sea lie, a few kilometres across.
  let c = 0, cdx = 0, cdz = 0, a = 1, f = 1 / 6500;
  for (let i = 0; i < 5; i++) {
    c += a * noise(x * f, z * f, SEED + i * 31);
    cdx += a * N.dx * f; cdz += a * N.dz * f;
    a *= 0.5; f *= 2.07;
  }
  let base = 34 + 190 * c, bdx = 190 * cdx, bdz = 190 * cdz;

  // Regional character, 0..1 each: how mountainous and how hilly a place is.
  const mountain = smooth(0.08, 0.6, noise(x / 9000 + 17.3, z / 9000 - 4.1, SEED + 7) + 0.5 * noise(x / 4100, z / 4100, SEED + 8));
  const hilly = smooth(-0.35, 0.35, noise(x / 5200 - 9.2, z / 5200 + 3.3, SEED + 9));
  const inland = smooth(-10, 70, base);

  // Rolling hills: derivative-damped fBm keeps valley floors smooth.
  let hs = 0, sx = 0, sz = 0, hdx = 0, hdz = 0; a = 1; f = 1 / 1400;
  for (let i = 0; i < 5; i++) {
    noise(x * f + 3.1 * i, z * f - 1.7 * i, SEED + 100 + i);
    sx += N.dx; sz += N.dz;
    const damp = 1 / (1 + 0.6 * (sx * sx + sz * sz));
    hs += a * N.v * damp; hdx += a * N.dx * f * damp; hdz += a * N.dz * f * damp;
    a *= 0.48; f *= 2.1;
  }
  const hillAmp = (18 + 95 * hilly + 60 * mountain) * (0.35 + 0.65 * inland);
  let h = base + hillAmp * hs;
  let gx = bdx + hillAmp * hdx, gz = bdz + hillAmp * hdz;

  // Mountains: ridged noise, sharpened and weighted so peaks keep detail.
  if (mountain * inland > 0.001) {
    let r = 0, rdx = 0, rdz = 0, w = 1; a = 1; f = 1 / 2600;
    for (let i = 0; i < 5; i++) {
      const n = noise(x * f - 7.7 * i, z * f + 2.9 * i, SEED + 200 + i);
      const s = n < 0 ? -1 : 1, q = 1 - Math.abs(n) * 1.6;
      const v = q * q * w;
      r += a * v; rdx += a * 2 * q * w * -1.6 * s * N.dx * f; rdz += a * 2 * q * w * -1.6 * s * N.dz * f;
      w = Math.min(1, Math.max(0, v * 1.4));
      a *= 0.47; f *= 2.05;
    }
    const amp = 520 * mountain * inland;
    h += amp * (r - 0.25); gx += amp * rdx; gz += amp * rdz;
  }

  // Gullies scaled by steepness: none on flats, strong on mountainsides.
  let slope = Math.hypot(gx, gz);
  if (slope > 0.01) {
    let dX = -gz / slope, dZ = gx / slope;
    let strength = Math.min(1, slope * 2.2) * (8 + 26 * mountain + 8 * hilly);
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

  // Coasts: ease the land into the sea so shores have beaches and shallows.
  h = h - 7 * Math.tanh(h / 9);
  G.x = gx; G.z = gz;
  return h;
}

// Small-scale ground relief, added after the water has been worked out.
// Small ground relief. Calmer by the sea, where waves smooth sand and mud
// flat, so shallows do not break up into a scatter of tiny islands.
export function microHeight(x, z, slope, h) {
  const calm = 0.25 + 0.75 * smoothstep(-1.5, 3.5, h);
  const r = (0.5 + Math.min(2.5, slope * 3)) * calm;
  return r * (0.55 * noise(x / 23, z / 23, SEED + 500) + 0.28 * noise(x / 9.3, z / 9.3, SEED + 501))
    + 0.09 * calm * noise(x / 3.1, z / 3.1, SEED + 502);
}

export function height(x, z) {
  const h = macroHeight(x, z);
  return h + microHeight(x, z, Math.hypot(G.x, G.z), h);
}

// Find a dry, gentle place near the origin to start, facing downhill.
export function findSpawn() {
  let best = null;
  for (let ring = 0; ring < 60 && !best; ring++) {
    for (let k = 0; k < 24; k++) {
      const ang = k / 24 * TAU + ring * 0.37, rad = ring * 90;
      const x = Math.cos(ang) * rad, z = Math.sin(ang) * rad;
      const h = macroHeight(x, z), slope = Math.hypot(G.x, G.z);
      if (h < 12 || h > 70 || slope > 0.14) continue;
      // Prefer a spot with lower ground (and so water) somewhere in view.
      let low = Infinity, dir = 0;
      for (let d = 0; d < 16; d++) {
        const a = d / 16 * TAU, hh = macroHeight(x + Math.cos(a) * 500, z + Math.sin(a) * 500);
        if (hh < low) { low = hh; dir = a; }
      }
      if (h - low < 12) continue;
      best = {x, z, yaw: Math.atan2(-Math.cos(dir), -Math.sin(dir))};
      break;
    }
  }
  return best || {x: 0, z: 0, yaw: 0};
}
