// Writes the tile seen from straight above: one pixel per grid point (2 m),
// north up, each pixel a shade of grey set by its height exactly as in the
// app (dark at the lowest point, light at the highest).
// Usage: node tools/topdown.mjs [out.png]
import fs from 'node:fs';
import zlib from 'node:zlib';
import {height} from '../src/terrain.js';
import {TILE, CELL, SIDE, ORIGIN} from '../src/world.js';

const out = process.argv[2] || 'tile.png';
const H = new Float32Array(SIDE * SIDE);
let lo = Infinity, hi = -Infinity;
for (let j = 0; j < SIDE; j++) for (let i = 0; i < SIDE; i++) {
  const h = height(ORIGIN.x - TILE / 2 + i * CELL, ORIGIN.z - TILE / 2 + j * CELL);
  H[j * SIDE + i] = h; lo = Math.min(lo, h); hi = Math.max(hi, h);
}
// PNG: 8-bit greyscale, one filter byte per row.
const raw = Buffer.alloc(SIDE * (SIDE + 1));
for (let j = 0; j < SIDE; j++) for (let i = 0; i < SIDE; i++) {
  raw[j * (SIDE + 1) + 1 + i] = Math.round(255 * (0.08 + 0.88 * (H[j * SIDE + i] - lo) / (hi - lo)));
}
const crcTable = Array.from({length: 256}, (_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
const crc = b => { let c = 0xffffffff; for (const x of b) c = crcTable[(c ^ x) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
const chunk = (type, data) => {
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
  const td = Buffer.concat([Buffer.from(type), data]), c = Buffer.alloc(4); c.writeUInt32BE(crc(td));
  return Buffer.concat([len, td, c]);
};
const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(SIDE, 0); ihdr.writeUInt32BE(SIDE, 4); ihdr[8] = 8; ihdr[9] = 0;
fs.writeFileSync(out, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr), chunk('IDAT', zlib.deflateSync(raw, {level: 9})), chunk('IEND', Buffer.alloc(0))]));
console.log(JSON.stringify({out, pixels: SIDE, metresPerPixel: CELL, lowest: +lo.toFixed(1), highest: +hi.toFixed(1)}));
