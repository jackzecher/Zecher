// Deterministic hashing and 2D gradient noise with analytic derivatives.
// Everything the land is made of comes from here, so the same seed always
// gives the same world, in any worker and on the main thread.

export function hash(ix, iz, seed) {
  let h = (Math.imul(ix | 0, 0x27d4eb2d) ^ Math.imul(iz | 0, 0x165667b1) ^ seed) | 0;
  h = Math.imul(h ^ (h >>> 15), 0x85ebca6b);
  h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35);
  return (h ^ (h >>> 16)) >>> 0;
}

const GX = new Float64Array(256), GZ = new Float64Array(256);
for (let i = 0; i < 256; i++) {
  const a = (i + 0.5) / 256 * Math.PI * 2;
  GX[i] = Math.cos(a); GZ[i] = Math.sin(a);
}

// The last noise() result: value in about [-0.7, 0.7] and its derivatives.
export const N = {v: 0, dx: 0, dz: 0};

export function noise(x, z, seed) {
  const ix = Math.floor(x), iz = Math.floor(z);
  const fx = x - ix, fz = z - iz;
  const ux = fx * fx * fx * (fx * (fx * 6 - 15) + 10), uz = fz * fz * fz * (fz * (fz * 6 - 15) + 10);
  const dux = 30 * fx * fx * (fx * (fx - 2) + 1), duz = 30 * fz * fz * (fz * (fz - 2) + 1);
  const a = hash(ix, iz, seed) & 255, b = hash(ix + 1, iz, seed) & 255;
  const c = hash(ix, iz + 1, seed) & 255, d = hash(ix + 1, iz + 1, seed) & 255;
  const gax = GX[a], gaz = GZ[a], gbx = GX[b], gbz = GZ[b], gcx = GX[c], gcz = GZ[c], gdx = GX[d], gdz = GZ[d];
  const va = gax * fx + gaz * fz;
  const vb = gbx * (fx - 1) + gbz * fz;
  const vc = gcx * fx + gcz * (fz - 1);
  const vd = gdx * (fx - 1) + gdz * (fz - 1);
  const k = va - vb - vc + vd;
  N.v = va + ux * (vb - va) + uz * (vc - va) + ux * uz * k;
  N.dx = gax + ux * (gbx - gax) + uz * (gcx - gax) + ux * uz * (gax - gbx - gcx + gdx) + dux * (uz * k + vb - va);
  N.dz = gaz + ux * (gbz - gaz) + uz * (gcz - gaz) + ux * uz * (gaz - gbz - gcz + gdz) + duz * (ux * k + vc - va);
  return N.v;
}

export const smoothstep = (a, b, x) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};
