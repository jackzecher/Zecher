// Deterministic hashing and seeded random streams.
// Every generated thing derives from (worldSeed, purpose, coordinates) so a
// place is identical whenever it is revisited, regardless of load order.

export function hashString(text) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < text.length; i++) { h ^= text.charCodeAt(i); h = Math.imul(h, 16777619); }
  return h >>> 0;
}

// Integer hash of up to four 32-bit values (based on a murmur3 finaliser).
export function hash4(a, b = 0, c = 0, d = 0) {
  let h = Math.imul(a | 0, 0x9e3779b1) ^ Math.imul(b | 0, 0x85ebca77) ^ Math.imul(c | 0, 0xc2b2ae3d) ^ Math.imul(d | 0, 0x27d4eb2f);
  h ^= h >>> 16; h = Math.imul(h, 0x7feb352d);
  h ^= h >>> 15; h = Math.imul(h, 0x846ca68b);
  h ^= h >>> 16;
  return h >>> 0;
}

export const hashUnit = (a, b, c, d) => hash4(a, b, c, d) / 4294967296;

// Small fast PRNG (mulberry32).
export class Rng {
  constructor(seed) { this.s = (seed >>> 0) || 0x6d2b79f5; }
  next() {
    let t = (this.s = (this.s + 0x6d2b79f5) >>> 0);
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  range(a, b) { return a + (b - a) * this.next(); }
  int(a, b) { return a + Math.floor(this.next() * (b - a + 1)); }
  chance(p) { return this.next() < p; }
  pick(list) { return list[Math.floor(this.next() * list.length) % list.length]; }
  sign() { return this.next() < 0.5 ? -1 : 1; }
  // Approximately normal (Irwin–Hall with 3 samples).
  gauss(mean = 0, sd = 1) { return mean + sd * ((this.next() + this.next() + this.next()) * 2 - 3); }
  weighted(weights) {
    let total = 0; for (const w of weights) total += Math.max(0, w);
    let r = this.next() * total;
    for (let i = 0; i < weights.length; i++) { r -= Math.max(0, weights[i]); if (r <= 0) return i; }
    return weights.length - 1;
  }
}

export const rngFor = (...parts) => {
  let h = 0x811c9dc5;
  for (const p of parts) h = hash4(h, typeof p === 'string' ? hashString(p) : p | 0);
  return new Rng(h);
};

export const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
export const lerp = (a, b, t) => a + (b - a) * t;
export const smoothstep = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export const fract = v => v - Math.floor(v);
