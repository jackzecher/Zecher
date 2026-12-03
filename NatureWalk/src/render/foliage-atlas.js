// Runtime-drawn foliage atlas. Channels are data, not colour:
//   R = leaf lightness, G = per-leaf variation (drives colour mixing,
//   autumn mottling and blossom), B = vein darkening (0..0.6) or woody
//   twig (>0.85), A = coverage.
// Shaders colourise by species, season and tree, so one atlas serves the year.
import {Rng} from '../core/random.js';

export const ATLAS_COLS = 4, ATLAS_ROWS = 3;
export const CELL = {oak: 0, beech: 1, birch: 2, maple: 3, spruce: 4, pine: 5, hazel: 6, blossom: 7, fir: 8, holly: 9, reed: 10, bracken: 11};

function leafPath(ctx, kind, len, wid) {
  ctx.beginPath();
  if (kind === 'oak') {
    // Lobed oak leaf.
    ctx.moveTo(0, 0);
    const lobes = 4;
    for (let i = 0; i <= lobes; i++) {
      const t = (i + 0.5) / (lobes + 0.6), y = -len * t, w = wid * Math.sin(Math.PI * (0.15 + 0.85 * t)) * (i % 2 ? 0.78 : 1);
      ctx.quadraticCurveTo(w * 1.15, y + len * 0.07, w * 0.55, y - len * 0.04);
    }
    ctx.quadraticCurveTo(0, -len * 1.06, -wid * 0.45, -len * 0.96);
    for (let i = lobes; i >= 0; i--) {
      const t = (i + 0.5) / (lobes + 0.6), y = -len * t, w = wid * Math.sin(Math.PI * (0.15 + 0.85 * t)) * (i % 2 ? 0.78 : 1);
      ctx.quadraticCurveTo(-w * 1.15, y - len * 0.02, -w * 0.5, y + len * 0.08);
    }
  } else if (kind === 'maple') {
    const pts = 5;
    ctx.moveTo(0, 0);
    for (let i = 0; i <= pts * 2; i++) {
      const a = -Math.PI / 2 + (i / (pts * 2) - 0.5) * Math.PI * 1.55;
      const r = (i % 2 === 0 ? len : len * 0.45) * (i === pts ? 1.05 : 0.9);
      ctx.lineTo(Math.cos(a) * r * 0.62, Math.sin(a) * r * 0.62 - len * 0.38);
    }
    ctx.closePath();
  } else {
    // Ovate leaf with a pointed tip; serration suggested by a wobble.
    const steps = 14;
    ctx.moveTo(0, 0);
    for (let i = 1; i <= steps; i++) {
      const t = i / steps, w = wid * Math.pow(Math.sin(Math.PI * Math.pow(t, kind === 'birch' ? 0.7 : 0.85)), 0.9);
      ctx.lineTo(w * (1 + (kind === 'birch' || kind === 'hazel' ? 0.06 * (i % 2) : 0)), -len * t);
    }
    for (let i = steps - 1; i >= 1; i--) {
      const t = i / steps, w = wid * Math.pow(Math.sin(Math.PI * Math.pow(t, kind === 'birch' ? 0.7 : 0.85)), 0.9);
      ctx.lineTo(-w * (1 + (kind === 'birch' || kind === 'hazel' ? 0.06 * (i % 2) : 0)), -len * t);
    }
    ctx.closePath();
  }
}

function drawBroadleafCluster(ctx, size, kind, rng, opts = {}) {
  const cx = size / 2, base = size * 0.96;
  ctx.lineCap = 'round';
  // Twig skeleton.
  const twigs = [];
  const main = {x0: cx + rng.range(-8, 8), y0: base, x1: cx + rng.range(-25, 25), y1: size * 0.1};
  twigs.push(main);
  for (let i = 0; i < 5; i++) {
    const t = 0.25 + i * 0.14, x0 = main.x0 + (main.x1 - main.x0) * t, y0 = main.y0 + (main.y1 - main.y0) * t, side = i % 2 ? 1 : -1;
    twigs.push({x0, y0, x1: x0 + side * size * rng.range(0.22, 0.38), y1: y0 - size * rng.range(0.08, 0.22)});
  }
  ctx.strokeStyle = 'rgba(70,40,255,1)';
  for (const t of twigs) { ctx.lineWidth = t === main ? size * 0.012 : size * 0.007; ctx.beginPath(); ctx.moveTo(t.x0, t.y0); ctx.lineTo(t.x1, t.y1); ctx.stroke(); }
  const count = opts.count || 22;
  const leaves = [];
  for (let i = 0; i < count; i++) {
    const tw = twigs[rng.int(0, twigs.length - 1)], t = rng.range(0.25, 1.0);
    leaves.push({x: tw.x0 + (tw.x1 - tw.x0) * t + rng.range(-6, 6), y: tw.y0 + (tw.y1 - tw.y0) * t + rng.range(-6, 6),
      a: Math.atan2(tw.y1 - tw.y0, tw.x1 - tw.x0) + Math.PI / 2 + rng.range(-1.1, 1.1) + (rng.chance(0.5) ? 0.6 : -0.6)});
  }
  leaves.sort((a, b) => a.y - b.y);
  const len = size * (opts.len || 0.2), wid = size * (opts.wid || 0.08);
  for (const L of leaves) {
    ctx.save(); ctx.translate(L.x, L.y); ctx.rotate(L.a);
    const sc = rng.range(0.75, 1.15); ctx.scale(sc, sc * rng.range(0.85, 1.05));
    const light = Math.round(rng.range(150, 235)), vary = Math.round(rng.range(0, 255));
    leafPath(ctx, kind, len, wid);
    ctx.fillStyle = `rgb(${light},${vary},40)`; ctx.fill();
    // Edge and vein darkening in B.
    ctx.globalCompositeOperation = 'source-atop';
    ctx.strokeStyle = 'rgba(0,0,200,0.6)'; ctx.lineWidth = size * 0.006;
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, -len * 0.95); ctx.stroke();
    ctx.lineWidth = size * 0.003;
    for (let v = 1; v < 5; v++) { const y = -len * v / 5.2; ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(wid * 0.8, y - len * 0.12); ctx.moveTo(0, y); ctx.lineTo(-wid * 0.8, y - len * 0.12); ctx.stroke(); }
    const grd = ctx.createLinearGradient(-wid, 0, wid, 0);
    grd.addColorStop(0, 'rgba(0,0,0,0.25)'); grd.addColorStop(0.5, 'rgba(255,255,255,0.08)'); grd.addColorStop(1, 'rgba(0,0,0,0.3)');
    ctx.fillStyle = grd; ctx.fillRect(-wid * 1.3, -len * 1.1, wid * 2.6, len * 1.2);
    ctx.globalCompositeOperation = 'source-over';
    ctx.restore();
  }
}

function drawNeedleSpray(ctx, size, rng, {long = false, droop = 0.1} = {}) {
  ctx.lineCap = 'round';
  const shoots = long ? 5 : 7;
  for (let s = 0; s < shoots; s++) {
    const x0 = size * 0.5 + rng.range(-size * 0.12, size * 0.12), y0 = size * 0.97;
    const ang = -Math.PI / 2 + (s - (shoots - 1) / 2) * 0.32 + rng.range(-0.1, 0.1);
    const L = size * rng.range(0.6, 0.9);
    const pts = [];
    for (let i = 0; i <= 10; i++) {
      const t = i / 10, a = ang + droop * t * t * (ang < -Math.PI / 2 ? -1 : 1);
      pts.push([x0 + Math.cos(a) * L * t, y0 + Math.sin(a) * L * t]);
    }
    ctx.strokeStyle = 'rgba(70,40,255,1)'; ctx.lineWidth = size * 0.008;
    ctx.beginPath(); ctx.moveTo(...pts[0]); for (const p of pts) ctx.lineTo(...p); ctx.stroke();
    const needles = long ? 34 : 60;
    for (let i = 0; i < needles; i++) {
      const t = 0.08 + 0.92 * i / needles, k = Math.min(9, Math.floor(t * 10)), f = t * 10 - k;
      const px = pts[k][0] + (pts[k + 1][0] - pts[k][0]) * f, py = pts[k][1] + (pts[k + 1][1] - pts[k][1]) * f;
      const nl = size * (long ? rng.range(0.11, 0.16) : rng.range(0.045, 0.07)) * (1 - 0.35 * t);
      for (const side of [-1, 1]) {
        const a = ang + side * (long ? rng.range(0.35, 0.7) : rng.range(0.7, 1.2)) - 0.25;
        const light = Math.round(rng.range(140, 220)), vary = Math.round(rng.range(0, 255));
        ctx.strokeStyle = `rgb(${light},${vary},30)`; ctx.lineWidth = size * (long ? 0.006 : 0.007);
        ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(px + Math.cos(a) * nl, py + Math.sin(a) * nl); ctx.stroke();
      }
    }
  }
}

function drawBlossom(ctx, size, rng) {
  drawBroadleafCluster(ctx, size, 'beech', rng, {count: 10, len: 0.13, wid: 0.06});
  for (let i = 0; i < 26; i++) {
    const x = size * rng.range(0.15, 0.85), y = size * rng.range(0.1, 0.8), r = size * rng.range(0.025, 0.04);
    for (let p = 0; p < 5; p++) {
      const a = p / 5 * Math.PI * 2 + rng.next();
      ctx.fillStyle = `rgb(${Math.round(rng.range(215, 255))},${Math.round(rng.range(0, 30))},10)`;
      ctx.beginPath(); ctx.ellipse(x + Math.cos(a) * r, y + Math.sin(a) * r, r * 0.9, r * 0.6, a, 0, Math.PI * 2); ctx.fill();
    }
    ctx.fillStyle = 'rgb(160,10,200)'; ctx.beginPath(); ctx.arc(x, y, r * 0.4, 0, Math.PI * 2); ctx.fill();
  }
}

function drawReeds(ctx, size, rng) {
  for (let i = 0; i < 28; i++) {
    const x0 = size * rng.range(0.2, 0.8), lean = rng.range(-0.25, 0.25), h = size * rng.range(0.55, 0.97);
    const w = size * rng.range(0.008, 0.016);
    const light = Math.round(rng.range(140, 220)), vary = Math.round(rng.range(0, 255));
    ctx.fillStyle = `rgb(${light},${vary},30)`;
    ctx.beginPath(); ctx.moveTo(x0 - w, size); ctx.quadraticCurveTo(x0 + lean * h * 0.4, size - h * 0.5, x0 + lean * h, size - h);
    ctx.quadraticCurveTo(x0 + lean * h * 0.4 + w, size - h * 0.5, x0 + w, size); ctx.fill();
  }
}

function drawBracken(ctx, size, rng) {
  ctx.lineCap = 'round';
  const fronds = 3;
  for (let f = 0; f < fronds; f++) {
    const ang = -Math.PI / 2 + (f - 1) * 0.5 + rng.range(-0.1, 0.1);
    const L = size * rng.range(0.7, 0.92), x0 = size * 0.5, y0 = size * 0.98;
    ctx.strokeStyle = 'rgb(120,90,90)'; ctx.lineWidth = size * 0.008;
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x0 + Math.cos(ang) * L, y0 + Math.sin(ang) * L); ctx.stroke();
    for (let i = 2; i < 18; i++) {
      const t = i / 18, px = x0 + Math.cos(ang) * L * t, py = y0 + Math.sin(ang) * L * t;
      const pl = size * 0.2 * Math.sin(Math.PI * (0.15 + 0.85 * (1 - t)));
      for (const side of [-1, 1]) {
        const a = ang + side * 1.25;
        for (let k = 1; k < 7; k++) {
          const q = k / 7, lx = px + Math.cos(a) * pl * q, ly = py + Math.sin(a) * pl * q, ll = size * 0.03 * (1 - q * 0.6);
          ctx.strokeStyle = `rgb(${Math.round(rng.range(150, 220))},${Math.round(rng.range(0, 255))},30)`; ctx.lineWidth = size * 0.012;
          ctx.beginPath(); ctx.moveTo(lx, ly); ctx.lineTo(lx + Math.cos(ang) * ll, ly + Math.sin(ang) * ll); ctx.stroke();
        }
      }
    }
  }
}

export function createFoliageAtlas(cell = 256) {
  const canvas = document.createElement('canvas');
  canvas.width = cell * ATLAS_COLS; canvas.height = cell * ATLAS_ROWS;
  const ctx = canvas.getContext('2d');
  const draw = (index, fn) => {
    const x = (index % ATLAS_COLS) * cell, y = Math.floor(index / ATLAS_COLS) * cell;
    ctx.save(); ctx.beginPath(); ctx.rect(x, y, cell, cell); ctx.clip(); ctx.translate(x, y);
    fn(ctx, cell, new Rng(9137 + index * 101));
    ctx.restore();
  };
  draw(CELL.oak, (c, s, r) => drawBroadleafCluster(c, s, 'oak', r, {count: 18, len: 0.24, wid: 0.1}));
  draw(CELL.beech, (c, s, r) => drawBroadleafCluster(c, s, 'beech', r, {count: 24, len: 0.19, wid: 0.085}));
  draw(CELL.birch, (c, s, r) => drawBroadleafCluster(c, s, 'birch', r, {count: 30, len: 0.13, wid: 0.075}));
  draw(CELL.maple, (c, s, r) => drawBroadleafCluster(c, s, 'maple', r, {count: 15, len: 0.27, wid: 0.12}));
  draw(CELL.spruce, (c, s, r) => drawNeedleSpray(c, s, r, {long: false, droop: 0.25}));
  draw(CELL.pine, (c, s, r) => drawNeedleSpray(c, s, r, {long: true, droop: 0.1}));
  draw(CELL.hazel, (c, s, r) => drawBroadleafCluster(c, s, 'hazel', r, {count: 16, len: 0.23, wid: 0.12}));
  draw(CELL.blossom, (c, s, r) => drawBlossom(c, s, r));
  draw(CELL.fir, (c, s, r) => drawNeedleSpray(c, s, r, {long: false, droop: 0.05}));
  draw(CELL.holly, (c, s, r) => drawBroadleafCluster(c, s, 'beech', r, {count: 14, len: 0.2, wid: 0.1}));
  draw(CELL.reed, drawReeds);
  draw(CELL.bracken, drawBracken);
  // Alpha must be crisp for alpha testing: premultiplied canvas edges are
  // already anti-aliased, which alpha-to-coverage turns into soft edges.
  return canvas;
}

// Birch bark: chalk white with dark lenticels and black patches.
export function createBirchBark(size = 512) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext('2d');
  const rng = new Rng(77);
  ctx.fillStyle = '#e4e0d6'; ctx.fillRect(0, 0, size, size);
  for (let i = 0; i < 900; i++) {
    const g = Math.round(rng.range(200, 240));
    ctx.fillStyle = `rgba(${g},${g - 3},${g - 10},0.35)`;
    ctx.fillRect(rng.range(0, size), rng.range(0, size), rng.range(4, 30), rng.range(1, 4));
  }
  for (let i = 0; i < 170; i++) {
    const x = rng.range(0, size), y = rng.range(0, size), w = rng.range(8, 46), h = rng.range(1.2, 3.5);
    ctx.fillStyle = `rgba(40,34,30,${rng.range(0.5, 0.95)})`;
    ctx.beginPath(); ctx.ellipse(x, y, w / 2, h / 2, 0, 0, Math.PI * 2); ctx.fill();
    if (x + w > size) { ctx.beginPath(); ctx.ellipse(x - size, y, w / 2, h / 2, 0, 0, Math.PI * 2); ctx.fill(); }
  }
  for (let i = 0; i < 22; i++) {
    const x = rng.range(0, size), y = rng.range(0, size), r = rng.range(8, 26);
    ctx.fillStyle = 'rgba(25,22,20,0.92)';
    ctx.beginPath(); ctx.moveTo(x - r * 1.3, y); ctx.quadraticCurveTo(x, y - r * 0.9, x + r * 1.3, y); ctx.quadraticCurveTo(x, y + r * 0.6, x - r * 1.3, y); ctx.fill();
  }
  return canvas;
}

// Tileable leaf litter: humus, fallen leaves, twigs and needles.
export function createLitterTexture(size = 512, seed = 7331) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const ctx = canvas.getContext('2d');
  let st = seed;
  const rnd = () => { st = (st * 16807) % 2147483647; return st / 2147483647; };
  ctx.fillStyle = '#35281b';
  ctx.fillRect(0, 0, size, size);
  const wrap = (x, y, r, fn) => {
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
      const px = x + dx * size, py = y + dy * size;
      if (px < -r || py < -r || px > size + r || py > size + r) continue;
      fn(px, py);
    }
  };
  // Humus blotches.
  for (let i = 0; i < 260; i++) {
    const x = rnd() * size, y = rnd() * size, r = 6 + rnd() * 30;
    const l = rnd();
    ctx.fillStyle = `rgba(${l < 0.5 ? '24,17,11' : '78,60,40'},${0.12 + rnd() * 0.2})`;
    wrap(x, y, r, (px, py) => { ctx.beginPath(); ctx.arc(px, py, r, 0, Math.PI * 2); ctx.fill(); });
  }
  const palette = ['#5b3e22', '#6d4826', '#7e5a31', '#4a3320', '#8b6a3b', '#3d3023', '#6a5232', '#93703f', '#57432c', '#a07a45'];
  const leaf = (x, y, len, wid, ang, col, dark) => {
    wrap(x, y, len, (px, py) => {
      ctx.save(); ctx.translate(px, py); ctx.rotate(ang);
      ctx.fillStyle = col;
      ctx.beginPath(); ctx.moveTo(-len / 2, 0);
      ctx.quadraticCurveTo(0, -wid, len / 2, 0); ctx.quadraticCurveTo(0, wid, -len / 2, 0); ctx.fill();
      ctx.strokeStyle = dark; ctx.lineWidth = 0.7;
      ctx.beginPath(); ctx.moveTo(-len / 2, 0); ctx.lineTo(len / 2, 0); ctx.stroke();
      // Curled leaves cast a small shadow along one edge.
      ctx.strokeStyle = 'rgba(15,10,6,0.35)'; ctx.lineWidth = 1.2;
      ctx.beginPath(); ctx.moveTo(-len / 2, 0); ctx.quadraticCurveTo(0, wid, len / 2, 0); ctx.stroke();
      ctx.restore();
    });
  };
  for (let layer = 0; layer < 3; layer++) {
    const n = [900, 700, 420][layer];
    for (let i = 0; i < n; i++) {
      const x = rnd() * size, y = rnd() * size;
      const len = 7 + rnd() * 16, wid = len * (0.22 + rnd() * 0.25);
      const c = palette[Math.floor(rnd() * palette.length)];
      ctx.globalAlpha = 0.55 + layer * 0.15 + rnd() * 0.2;
      leaf(x, y, len, wid, rnd() * Math.PI * 2, c, 'rgba(30,20,12,0.6)');
    }
    // Darken lower layers so the top layer reads as on top.
    if (layer < 2) { ctx.globalAlpha = 0.18; ctx.fillStyle = '#1a130c'; ctx.fillRect(0, 0, size, size); }
  }
  ctx.globalAlpha = 1;
  // Twigs and needles.
  ctx.lineCap = 'round';
  for (let i = 0; i < 160; i++) {
    const x = rnd() * size, y = rnd() * size, len = 10 + rnd() * 40, a = rnd() * Math.PI * 2, bend = (rnd() - 0.5) * 8;
    const w = 0.8 + rnd() * 1.8;
    wrap(x, y, len, (px, py) => {
      ctx.strokeStyle = 'rgba(20,14,9,0.5)'; ctx.lineWidth = w + 1.2;
      ctx.beginPath(); ctx.moveTo(px + 1, py + 1); ctx.quadraticCurveTo(px + Math.cos(a) * len / 2 + bend + 1, py + Math.sin(a) * len / 2 - bend + 1, px + Math.cos(a) * len + 1, py + Math.sin(a) * len + 1); ctx.stroke();
      ctx.strokeStyle = rnd() < 0.5 ? '#6a5136' : '#4b3a28'; ctx.lineWidth = w;
      ctx.beginPath(); ctx.moveTo(px, py); ctx.quadraticCurveTo(px + Math.cos(a) * len / 2 + bend, py + Math.sin(a) * len / 2 - bend, px + Math.cos(a) * len, py + Math.sin(a) * len); ctx.stroke();
    });
  }
  for (let i = 0; i < 900; i++) {
    const x = rnd() * size, y = rnd() * size, len = 4 + rnd() * 6, a = rnd() * Math.PI * 2;
    ctx.strokeStyle = rnd() < 0.5 ? 'rgba(120,72,40,0.7)' : 'rgba(90,60,35,0.7)'; ctx.lineWidth = 0.8;
    wrap(x, y, len, (px, py) => { ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(px + Math.cos(a) * len, py + Math.sin(a) * len); ctx.stroke(); });
  }
  return canvas;
}
