// Runtime-drawn foliage atlas. Channels are data, not colour:
//   R = leaf lightness, G = per-leaf variation (drives colour mixing,
//   autumn mottling and blossom), B = vein darkening (0..0.6) or woody
//   twig (>0.85), A = coverage.
// Shaders colourise by species, season and tree, so one atlas serves the year.
import {Rng} from '../core/random.js';

export const ATLAS_COLS = 4, ATLAS_ROWS = 3;
export const CELL = {oak: 0, beech: 1, birch: 2, maple: 3, spruce: 4, pine: 5, hazel: 6, blossom: 7, fir: 8, holly: 9, reed: 10, bracken: 11};

export function leafPath(ctx, kind, len, wid) {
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

// A leafy shoot: a branched twig carrying many true-to-size leaves, drawn
// back to front (far leaves darker), so a card reads as depth, not a cut-out.
function drawBroadleafCluster(ctx, size, kind, rng, opts = {}) {
  ctx.lineCap = 'round';
  const twigs = [];
  const main = polyline(size * (0.5 + rng.range(-0.03, 0.03)), size * 0.97, -Math.PI / 2 + rng.range(-0.15, 0.15), size * 0.86, rng.range(-0.4, 0.4), 6);
  twigs.push({pts: main, w: size * 0.01, from: 0.35});
  const sides = opts.sides || 7;
  for (let i = 0; i < sides; i++) {
    const t = 0.12 + 0.78 * (i + rng.range(0.2, 0.8)) / sides, side = i % 2 ? 1 : -1;
    const p = pointOn(main, t);
    const len = size * rng.range(0.26, 0.42) * (1 - 0.45 * t);
    const sp = polyline(p.x, p.y, Math.atan2(p.ty, p.tx) + side * rng.range(0.55, 1.0), len, -side * rng.range(0.15, 0.5), 5);
    twigs.push({pts: sp, w: size * 0.006, from: 0.2});
    if (len > size * 0.2) for (let k = 0; k < 2; k++) {
      const q = pointOn(sp, 0.35 + 0.3 * k);
      twigs.push({pts: polyline(q.x, q.y, Math.atan2(q.ty, q.tx) + (k ? 1 : -1) * rng.range(0.5, 0.9), len * rng.range(0.35, 0.5), 0, 3), w: size * 0.0042, from: 0.15});
    }
  }
  const leaves = [];
  for (const tw of twigs) {
    const n = Math.round(polyLength(tw.pts) / size * (opts.perLen || 30));
    for (let j = 0; j < n; j++) {
      const t = tw.from + (1 - tw.from) * Math.min(1, (j + rng.range(0.2, 1)) / n);
      const p = pointOn(tw.pts, t), side = j % 2 ? 1 : -1;
      const tip = j === n - 1;
      leaves.push({x: p.x, y: p.y, a: Math.atan2(p.ty, p.tx) + Math.PI / 2 + (tip ? rng.range(-0.2, 0.2) : side * rng.range(0.55, 1.15)),
        z: rng.next(), s: rng.range(0.75, 1.15) * (tip ? 1.1 : 1), fs: rng.range(0.5, 1.0)});
    }
  }
  const len = size * (opts.len || 0.09), wid = size * (opts.wid || 0.038);
  const drawLeaf = L => {
    ctx.save(); ctx.translate(L.x, L.y); ctx.rotate(L.a);
    ctx.scale(L.s * L.fs, L.s);
    // Petiole, then the blade a little way out.
    ctx.strokeStyle = 'rgba(70,40,240,1)'; ctx.lineWidth = len * 0.05;
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, -len * 0.12); ctx.stroke();
    ctx.translate(0, -len * 0.1);
    const far = L.z < 0.45;
    const light = Math.round(far ? rng.range(95, 170) : rng.range(150, 240)), vary = Math.round(rng.range(0, 255));
    leafPath(ctx, kind, len, wid);
    ctx.fillStyle = `rgb(${light},${vary},${far ? 70 : 30})`; ctx.fill();
    ctx.globalCompositeOperation = 'source-atop';
    ctx.strokeStyle = 'rgba(0,0,200,0.6)'; ctx.lineWidth = len * 0.045;
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, -len * 0.95); ctx.stroke();
    ctx.lineWidth = len * 0.022;
    for (let v = 1; v < 6; v++) { const y = -len * v / 6.2; ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(wid * 0.85, y - len * 0.13); ctx.moveTo(0, y); ctx.lineTo(-wid * 0.85, y - len * 0.13); ctx.stroke(); }
    const grd = ctx.createLinearGradient(-wid, 0, wid, 0);
    grd.addColorStop(0, 'rgba(0,0,0,0.25)'); grd.addColorStop(0.5, 'rgba(255,255,255,0.08)'); grd.addColorStop(1, 'rgba(0,0,0,0.3)');
    ctx.fillStyle = grd; ctx.fillRect(-wid * 1.3, -len * 1.1, wid * 2.6, len * 1.2);
    ctx.globalCompositeOperation = 'source-over';
    ctx.restore();
  };
  for (const L of leaves) if (L.z < 0.45) drawLeaf(L);
  ctx.strokeStyle = 'rgba(70,40,240,1)';
  for (const tw of twigs) { ctx.lineWidth = tw.w; ctx.beginPath(); ctx.moveTo(...tw.pts[0]); for (const q of tw.pts) ctx.lineTo(...q); ctx.stroke(); }
  for (const L of leaves) if (L.z >= 0.45) drawLeaf(L);
}

// Conifer foliage seen from the side: shoots clothed all round in needles.
// Each needle is projected from 3D (angle off its shoot, azimuth around it),
// so needles pointing at the eye are short and those to the side full length.
// The far side is drawn first and darker, then the twigs, then the near side.
function polyline(x0, y0, ang, len, bend, n = 8) {
  const pts = [[x0, y0]];
  let a = ang, x = x0, y = y0;
  for (let i = 1; i <= n; i++) { a += bend / n; x += Math.cos(a) * len / n; y += Math.sin(a) * len / n; pts.push([x, y]); }
  return pts;
}

function pointOn(pts, t) {
  const f = t * (pts.length - 1), k = Math.min(pts.length - 2, Math.floor(f)), u = f - k;
  const [ax, ay] = pts[k], [bx, by] = pts[k + 1];
  const dx = bx - ax, dy = by - ay, l = Math.hypot(dx, dy) || 1;
  return {x: ax + dx * u, y: ay + dy * u, tx: dx / l, ty: dy / l};
}

function polyLength(pts) {
  let L = 0;
  for (let i = 1; i < pts.length; i++) L += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  return L;
}

function needleShoot(rng, pts, o, back, front) {
  const n = Math.round(polyLength(pts) * o.perPx);
  for (let i = 0; i < n; i++) {
    const r = rng.next();
    const t = o.tuft ? 1 - (1 - o.from) * Math.pow(r, 1.7) : o.from + (1 - o.from) * r;
    const p = pointOn(pts, t);
    const phi = o.flat ? (rng.chance(0.5) ? 0 : Math.PI) + rng.range(-0.45, 0.45) + (rng.chance(0.2) ? Math.PI / 2 : 0) : rng.range(0, Math.PI * 2);
    const pairs = o.pair ? 2 : 1;
    for (let k = 0; k < pairs; k++) {
      const th = rng.range(o.th[0], o.th[1]) + k * 0.12;
      const sx = -p.ty, sy = p.tx;
      const c = Math.cos(phi + k * 0.3) * Math.sin(th), z = Math.sin(phi + k * 0.3) * Math.sin(th), a = Math.cos(th);
      const len = o.nl * rng.range(0.72, 1.15) * (1 - (o.taper ?? 0.3) * t);
      (z < 0 ? back : front).push({x: p.x, y: p.y, dx: p.tx * a + sx * c, dy: p.ty * a + sy * c, len, z, t,
        w: o.w, curve: o.curve ? rng.range(-o.curve, o.curve) : 0});
    }
  }
}

function drawNeedles(ctx, rng, list, far) {
  for (const n of list) {
    const lit = 0.5 + 0.5 * n.z;
    const R = Math.round(Math.min(255, Math.max(30, (far ? 70 : 120) + 105 * lit + rng.range(-28, 28) + (n.t > 0.85 ? 25 : 0))));
    const G = Math.round(n.t > 0.86 ? rng.range(170, 255) : rng.range(0, 175));
    const B = Math.round(far ? rng.range(45, 105) : rng.range(0, 28));
    ctx.strokeStyle = `rgb(${R},${G},${B})`;
    ctx.lineWidth = n.w;
    const ex = n.x + n.dx * n.len, ey = n.y + n.dy * n.len;
    ctx.beginPath(); ctx.moveTo(n.x, n.y);
    if (n.curve) ctx.quadraticCurveTo((n.x + ex) / 2 - n.dy * n.len * n.curve, (n.y + ey) / 2 + n.dx * n.len * n.curve, ex, ey);
    else ctx.lineTo(ex, ey);
    ctx.stroke();
  }
}

function drawTwigs(ctx, twigs) {
  ctx.strokeStyle = 'rgba(70,40,240,1)';
  for (const tw of twigs) {
    ctx.lineWidth = tw.w;
    ctx.beginPath(); ctx.moveTo(...tw.pts[0]);
    for (const q of tw.pts) ctx.lineTo(...q);
    ctx.stroke();
  }
}

// Spruce and fir: a branchlet with alternate side shoots and short stiff
// needles (spruce all round the shoot, fir in two flat ranks).
function drawConiferSpray(ctx, S, rng, {flat = false, nl = 0.05, th = [0.5, 1.25], sides = 11, reach = 0.52, perPx = 1.05} = {}) {
  ctx.lineCap = 'round';
  const back = [], front = [], twigs = [], shoots = [];
  const main = polyline(S * (0.5 + rng.range(-0.03, 0.03)), S * 0.985, -Math.PI / 2 + rng.range(-0.08, 0.08), S * 0.9, rng.range(-0.3, 0.3));
  twigs.push({pts: main, w: S * 0.0065}); shoots.push(main);
  for (let i = 0; i < sides; i++) {
    const t = 0.06 + 0.82 * (i + rng.range(0.15, 0.85)) / sides;
    const p = pointOn(main, t), side = i % 2 ? 1 : -1;
    const ang = Math.atan2(p.ty, p.tx) + side * rng.range(0.7, 1.05);
    const len = S * reach * (1 - 0.72 * t) * rng.range(0.8, 1.1);
    const sp = polyline(p.x, p.y, ang, len, -side * rng.range(0.1, 0.35), 6);
    twigs.push({pts: sp, w: S * 0.0045}); shoots.push(sp);
    const subs = len > S * 0.24 ? 3 : len > S * 0.13 ? 2 : 0;
    for (let k = 0; k < subs; k++) {
      const q = pointOn(sp, 0.22 + 0.5 * k / subs), qa = Math.atan2(q.ty, q.tx) + (k % 2 ? 1 : -1) * rng.range(0.6, 0.95);
      const tp = polyline(q.x, q.y, qa, len * rng.range(0.28, 0.42), 0, 4);
      twigs.push({pts: tp, w: S * 0.003}); shoots.push(tp);
    }
  }
  const o = {nl: S * nl, perPx, th, from: 0.02, flat, w: S * 0.0038, taper: 0.35};
  for (const sp of shoots) needleShoot(rng, sp, o, back, front);
  drawNeedles(ctx, rng, back, true);
  drawTwigs(ctx, twigs);
  drawNeedles(ctx, rng, front, false);
}

// Pine: a fan of shoots, bare below, ending in brushes of long paired needles.
function drawPineTufts(ctx, S, rng) {
  ctx.lineCap = 'round';
  const back = [], front = [], twigs = [];
  const shoots = 5;
  for (let s = 0; s < shoots; s++) {
    const ang = -Math.PI / 2 + (s - (shoots - 1) / 2) * 0.36 + rng.range(-0.12, 0.12);
    const sp = polyline(S * (0.5 + rng.range(-0.05, 0.05)), S * 0.985, ang, S * rng.range(0.55, 0.8), rng.range(-0.35, 0.35), 8);
    twigs.push({pts: sp, w: S * 0.008});
    needleShoot(rng, sp, {nl: S * 0.11, perPx: 0.55, th: [0.25, 0.95], from: 0.3, tuft: true, pair: true, w: S * 0.0036, taper: 0.15, curve: 0.18}, back, front);
  }
  drawNeedles(ctx, rng, back, true);
  drawTwigs(ctx, twigs);
  drawNeedles(ctx, rng, front, false);
}

function drawBlossom(ctx, size, rng) {
  drawBroadleafCluster(ctx, size, 'beech', rng, {perLen: 18, len: 0.07, wid: 0.032});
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
  draw(CELL.oak, (c, s, r) => drawBroadleafCluster(c, s, 'oak', r, {perLen: 28, len: 0.088, wid: 0.038}));
  draw(CELL.beech, (c, s, r) => drawBroadleafCluster(c, s, 'beech', r, {perLen: 42, len: 0.072, wid: 0.032}));
  draw(CELL.birch, (c, s, r) => drawBroadleafCluster(c, s, 'birch', r, {perLen: 40, len: 0.066, wid: 0.04}));
  draw(CELL.maple, (c, s, r) => drawBroadleafCluster(c, s, 'maple', r, {perLen: 20, len: 0.1, wid: 0.05}));
  draw(CELL.spruce, (c, s, r) => drawConiferSpray(c, s, r));
  draw(CELL.pine, (c, s, r) => drawPineTufts(c, s, r));
  draw(CELL.hazel, (c, s, r) => drawBroadleafCluster(c, s, 'hazel', r, {perLen: 15, len: 0.13, wid: 0.065, sides: 6}));
  draw(CELL.blossom, (c, s, r) => drawBlossom(c, s, r));
  draw(CELL.fir, (c, s, r) => drawConiferSpray(c, s, r, {flat: true, nl: 0.05, th: [1.15, 1.4], sides: 9, reach: 0.46, perPx: 0.75}));
  draw(CELL.holly, (c, s, r) => drawBroadleafCluster(c, s, 'beech', r, {perLen: 26, len: 0.1, wid: 0.045}));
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
