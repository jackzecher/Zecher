// Ground clutter: the small things lying on the floor within a few strides,
// fallen leaves, twigs, cones, pebbles, nuts, bark, moss and the odd
// feather, chosen by what grows overhead. Instanced 4 m patches like the
// grass, rooted on the grass's ground-data window, thinned by rank so they
// fade out before 13 m. Sprites are drawn in code.
import * as THREE from 'three';
import {patch} from './shared.js';
import {Rng} from '../core/random.js';
import {leafPath} from './foliage-atlas.js';

const TILE = 4;
const ITEMS = 224;           // items per patch at full density
const RADIUS = 13;

// Atlas cells.
const C = {oak: 0, beech: 1, maple: 2, birch: 3, curled: 4, twig: 5, forked: 6, spruceCone: 7, pineCone: 8,
  pebble: 9, ochre: 10, nuts: 11, needles: 12, bark: 13, moss: 14, feather: 15};

function drawAtlas(cell = 128) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = cell * 4;
  const ctx = canvas.getContext('2d');
  const rng = new Rng(4242);
  const at = (i, fn) => {
    ctx.save();
    const x = (i % 4) * cell, y = Math.floor(i / 4) * cell;
    ctx.beginPath(); ctx.rect(x, y, cell, cell); ctx.clip();
    ctx.translate(x + cell / 2, y + cell / 2);
    fn(cell / 2);
    ctx.restore();
  };
  const leaf = (kind, base, vein, len, wid, curl) => R => {
    ctx.rotate(rng.range(-0.3, 0.3));
    ctx.translate(0, len * R * 0.5);
    leafPath(ctx, kind, len * R, wid * R);
    const g = ctx.createLinearGradient(-wid * R, 0, wid * R, 0);
    g.addColorStop(0, shade(base, 0.72 - curl)); g.addColorStop(0.55, base); g.addColorStop(1, shade(base, 0.85 - curl * 0.5));
    ctx.fillStyle = g; ctx.fill();
    ctx.globalCompositeOperation = 'source-atop';
    ctx.strokeStyle = vein; ctx.lineWidth = R * 0.035;
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, -len * R * 0.95); ctx.stroke();
    ctx.lineWidth = R * 0.018;
    for (let v = 1; v < 6; v++) { const y = -len * R * v / 6.2; ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(wid * R * 0.85, y - len * R * 0.13); ctx.moveTo(0, y); ctx.lineTo(-wid * R * 0.85, y - len * R * 0.13); ctx.stroke(); }
    // Blotches of decay.
    for (let k = 0; k < 7; k++) { ctx.fillStyle = `rgba(40,25,12,${rng.range(0.15, 0.35)})`; ctx.beginPath(); ctx.arc(rng.range(-wid, wid) * R * 0.7, -rng.range(0.1, 0.9) * len * R, rng.range(0.03, 0.09) * R, 0, Math.PI * 2); ctx.fill(); }
    ctx.globalCompositeOperation = 'source-over';
    ctx.strokeStyle = 'rgba(70,50,30,0.9)'; ctx.lineWidth = R * 0.05;
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, R * 0.16); ctx.stroke();
  };
  at(C.oak, leaf('oak', '#7d5b32', 'rgba(60,40,20,0.6)', 1.55, 0.62, 0.05));
  at(C.beech, leaf('beech', '#94582b', 'rgba(70,40,18,0.6)', 1.45, 0.6, 0.08));
  at(C.maple, leaf('maple', '#a06a28', 'rgba(80,50,20,0.55)', 1.6, 0.8, 0.02));
  at(C.birch, leaf('birch', '#ad8c3c', 'rgba(90,70,30,0.5)', 1.15, 0.72, 0.04));
  at(C.curled, R => {
    // A dry leaf curled into a tube: a dark crescent with a pale rim.
    ctx.rotate(0.5);
    ctx.fillStyle = '#4b3523'; ctx.beginPath(); ctx.ellipse(0, 0, R * 0.8, R * 0.3, 0, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#6e5232'; ctx.beginPath(); ctx.ellipse(0, -R * 0.08, R * 0.75, R * 0.14, 0, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = '#2c1f14'; ctx.lineWidth = R * 0.05; ctx.beginPath(); ctx.moveTo(-R * 0.78, R * 0.05); ctx.lineTo(R * 0.78, R * 0.05); ctx.stroke();
  });
  // Twigs fill the cell's width; the quad squashes them to their real slenderness.
  const twig = forked => R => {
    const pts = [];
    for (let i = 0; i <= 10; i++) pts.push([-R * 0.95 + R * 1.9 * i / 10, Math.sin(i * 0.9 + 1) * R * 0.08 + rng.range(-1, 1) * R * 0.02]);
    const stroke = (w, col, dy) => { ctx.strokeStyle = col; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1] + dy); for (const p of pts) ctx.lineTo(p[0], p[1] + dy); ctx.stroke(); };
    ctx.lineCap = 'round';
    if (forked) {
      ctx.strokeStyle = '#4e3d2c'; ctx.lineWidth = R * 0.2;
      for (const [k, s] of [[3, -1], [7, 1]]) { ctx.beginPath(); ctx.moveTo(...pts[k]); ctx.lineTo(pts[k][0] + R * 0.35, pts[k][1] + s * R * 0.75); ctx.stroke(); }
    }
    stroke(R * 0.34, '#3e3024', 0);
    stroke(R * 0.2, '#6b5640', -R * 0.05);
    for (let k = 0; k < 9; k++) { ctx.fillStyle = rng.chance(0.5) ? 'rgba(150,160,120,0.7)' : 'rgba(30,22,14,0.6)'; ctx.beginPath(); ctx.arc(rng.range(-0.85, 0.85) * R, rng.range(-0.1, 0.06) * R, rng.range(0.03, 0.07) * R, 0, Math.PI * 2); ctx.fill(); }
  };
  at(C.twig, twig(false));
  at(C.forked, twig(true));
  at(C.spruceCone, R => {
    ctx.rotate(-0.2);
    ctx.fillStyle = '#4f3220'; ctx.beginPath(); ctx.ellipse(0, 0, R * 0.88, R * 0.33, 0, 0, Math.PI * 2); ctx.fill();
    for (let i = 0; i < 9; i++) for (let j = -2; j <= 2; j++) {
      const x = -R * 0.7 + i * R * 0.17 + (j % 2 ? R * 0.08 : 0), w = R * 0.33 * Math.sqrt(1 - Math.pow(x / (R * 0.9), 2));
      const y = j * w * 0.4;
      ctx.fillStyle = shade('#8a5a33', 0.75 + 0.25 * (1 - Math.abs(j) / 2.5) + rng.range(-0.08, 0.08));
      ctx.beginPath(); ctx.ellipse(x, y, R * 0.1, R * 0.075, 0, -Math.PI / 2, Math.PI / 2); ctx.fill();
    }
  });
  at(C.pineCone, R => {
    ctx.rotate(0.3);
    ctx.fillStyle = '#3a2618'; ctx.beginPath(); ctx.ellipse(0, 0, R * 0.62, R * 0.4, 0, 0, Math.PI * 2); ctx.fill();
    for (let i = 0; i < 7; i++) for (let j = -3; j <= 3; j++) {
      const x = -R * 0.48 + i * R * 0.16, w = R * 0.4 * Math.sqrt(Math.max(0, 1 - Math.pow(x / (R * 0.63), 2)));
      const y = j * w * 0.28;
      if (Math.abs(y) > w * 0.9) continue;
      ctx.fillStyle = shade('#7a5434', 0.7 + 0.35 * (1 - Math.abs(j) / 3.5) + rng.range(-0.08, 0.08));
      ctx.beginPath(); ctx.moveTo(x - R * 0.07, y); ctx.lineTo(x, y - R * 0.06); ctx.lineTo(x + R * 0.08, y); ctx.lineTo(x, y + R * 0.06); ctx.closePath(); ctx.fill();
    }
  });
  const pebble = (base, n) => R => {
    for (let s = 0; s < n; s++) {
      const r = R * (n > 1 ? rng.range(0.22, 0.4) : 0.8), cx = n > 1 ? rng.range(-0.5, 0.5) * R : 0, cy = n > 1 ? rng.range(-0.5, 0.5) * R : 0;
      const ang = rng.range(0, 6.28), pts = [];
      for (let k = 0; k < 14; k++) { const a = k / 14 * Math.PI * 2; pts.push([cx + Math.cos(a) * r * (0.82 + rng.range(0, 0.2)) * 1.15, cy + Math.sin(a) * r * (0.82 + rng.range(0, 0.2)) * 0.85]); }
      ctx.save(); ctx.translate(cx, cy); ctx.rotate(ang); ctx.translate(-cx, -cy);
      ctx.beginPath(); ctx.moveTo(...pts[0]); for (const p of pts) ctx.lineTo(...p); ctx.closePath();
      const g = ctx.createRadialGradient(cx - r * 0.25, cy - r * 0.3, r * 0.1, cx, cy, r * 1.1);
      g.addColorStop(0, shade(base, 1.25)); g.addColorStop(0.7, base); g.addColorStop(1, shade(base, 0.5));
      ctx.fillStyle = g; ctx.fill();
      ctx.globalCompositeOperation = 'source-atop';
      for (let k = 0; k < 30; k++) { ctx.fillStyle = `rgba(${rng.chance(0.5) ? '255,255,255' : '0,0,0'},${rng.range(0.05, 0.18)})`; ctx.fillRect(cx + rng.range(-r, r), cy + rng.range(-r, r), r * 0.08, r * 0.08); }
      ctx.globalCompositeOperation = 'source-over';
      ctx.restore();
    }
  };
  at(C.pebble, pebble('#8d8b84', 3));
  at(C.ochre, pebble('#8f7a5c', 1));
  at(C.nuts, R => {
    // An acorn and its cup.
    ctx.fillStyle = '#8b6a2c'; ctx.beginPath(); ctx.ellipse(-R * 0.15, 0, R * 0.42, R * 0.27, 0.4, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = 'rgba(255,240,200,0.25)'; ctx.beginPath(); ctx.ellipse(-R * 0.2, -R * 0.08, R * 0.25, R * 0.08, 0.4, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#5b4b2e'; ctx.beginPath(); ctx.arc(R * 0.45, R * 0.35, R * 0.26, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#3e3220'; ctx.beginPath(); ctx.arc(R * 0.45, R * 0.35, R * 0.16, 0, Math.PI * 2); ctx.fill();
    for (let k = 0; k < 16; k++) { ctx.fillStyle = 'rgba(110,95,60,0.8)'; const a = rng.range(0, 6.28); ctx.fillRect(R * 0.45 + Math.cos(a) * R * 0.21, R * 0.35 + Math.sin(a) * R * 0.21, R * 0.05, R * 0.05); }
  });
  at(C.needles, R => {
    ctx.lineCap = 'round';
    for (let k = 0; k < 220; k++) {
      const a = rng.range(0, 6.28), d = Math.sqrt(rng.next()) * R * 0.75, x = Math.cos(a) * d, y = Math.sin(a) * d, b = rng.range(0, 6.28), l = R * rng.range(0.12, 0.22);
      ctx.strokeStyle = rng.chance(0.5) ? '#7b4c28' : rng.chance(0.5) ? '#5d3b22' : '#93623a'; ctx.lineWidth = R * 0.025;
      ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + Math.cos(b) * l, y + Math.sin(b) * l); ctx.stroke();
    }
  });
  at(C.bark, R => {
    const pts = [];
    for (let k = 0; k < 9; k++) { const a = k / 9 * Math.PI * 2; pts.push([Math.cos(a) * R * rng.range(0.55, 0.85) * 1.2, Math.sin(a) * R * rng.range(0.4, 0.6)]); }
    ctx.fillStyle = '#4d3d30'; ctx.beginPath(); ctx.moveTo(...pts[0]); for (const p of pts) ctx.lineTo(...p); ctx.closePath(); ctx.fill();
    ctx.globalCompositeOperation = 'source-atop';
    ctx.strokeStyle = '#2a2018'; ctx.lineWidth = R * 0.06;
    for (let k = 0; k < 5; k++) { const x = rng.range(-0.8, 0.8) * R; ctx.beginPath(); ctx.moveTo(x, -R); ctx.lineTo(x + rng.range(-0.2, 0.2) * R, R); ctx.stroke(); }
    ctx.fillStyle = 'rgba(160,170,130,0.5)'; for (let k = 0; k < 6; k++) { ctx.beginPath(); ctx.arc(rng.range(-0.7, 0.7) * R, rng.range(-0.4, 0.4) * R, R * rng.range(0.05, 0.12), 0, 6.28); ctx.fill(); }
    ctx.globalCompositeOperation = 'source-over';
  });
  at(C.moss, R => {
    ctx.fillStyle = '#2f4416';
    ctx.beginPath(); for (let k = 0; k <= 16; k++) { const a = k / 16 * Math.PI * 2, r = R * rng.range(0.7, 0.92); k ? ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r * 0.85) : ctx.moveTo(Math.cos(a) * r, Math.sin(a) * r * 0.85); } ctx.closePath(); ctx.fill();
    ctx.globalCompositeOperation = 'source-atop';
    for (let k = 0; k < 500; k++) {
      const a = rng.range(0, 6.28), d = Math.sqrt(rng.next()) * R * 0.9;
      const l = 0.6 + 0.4 * (1 - d / R);
      ctx.fillStyle = `rgb(${Math.round(70 * l + rng.range(0, 30))},${Math.round(110 * l + rng.range(0, 40))},${Math.round(30 * l)})`;
      ctx.fillRect(Math.cos(a) * d, Math.sin(a) * d * 0.85, R * 0.045, R * 0.045);
    }
    ctx.globalCompositeOperation = 'source-over';
  });
  at(C.feather, R => {
    ctx.rotate(-0.5);
    ctx.fillStyle = '#b8b2a6';
    ctx.beginPath(); ctx.moveTo(-R * 0.9, 0); ctx.quadraticCurveTo(-R * 0.2, -R * 0.32, R * 0.85, -R * 0.04); ctx.quadraticCurveTo(-R * 0.1, R * 0.26, -R * 0.9, 0); ctx.fill();
    ctx.globalCompositeOperation = 'source-atop';
    for (let k = 0; k < 6; k++) { ctx.fillStyle = 'rgba(70,60,50,0.55)'; ctx.fillRect(-R * 0.7 + k * R * 0.26, -R * 0.4, R * 0.1, R * 0.8); }
    ctx.globalCompositeOperation = 'source-over';
    ctx.strokeStyle = '#e8e2d6'; ctx.lineWidth = R * 0.035;
    ctx.beginPath(); ctx.moveTo(-R * 0.98, R * 0.02); ctx.lineTo(R * 0.85, -R * 0.04); ctx.stroke();
  });
  return canvas;
}

function shade(hex, k) {
  const n = parseInt(hex.slice(1), 16);
  const c = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map(v => Math.round(Math.max(0, Math.min(255, v * k))));
  return `rgb(${c[0]},${c[1]},${c[2]})`;
}

function patchGeometry() {
  const pos = new Float32Array(ITEMS * 4 * 3), uv = new Float32Array(ITEMS * 4 * 2), item = new Float32Array(ITEMS * 4 * 4);
  const idx = new Uint16Array(ITEMS * 6);
  const side = Math.ceil(Math.sqrt(ITEMS));
  const cells = [];
  for (let j = 0; j < side; j++) for (let i = 0; i < side; i++) cells.push([i, j]);
  let seed = 5519;
  const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
  for (let i = cells.length - 1; i > 0; i--) { const k = Math.floor(rnd() * (i + 1)); [cells[i], cells[k]] = [cells[k], cells[i]]; }
  const corners = [[-1, -1], [1, -1], [-1, 1], [1, 1]];
  for (let b = 0; b < ITEMS; b++) {
    const [ci, cj] = cells[b];
    const lx = (ci + rnd()) / side * TILE, lz = (cj + rnd()) / side * TILE, r = rnd(), rank = (b + 0.5) / ITEMS;
    for (let v = 0; v < 4; v++) {
      const o = b * 4 + v;
      pos[o * 3] = corners[v][0]; pos[o * 3 + 1] = 0; pos[o * 3 + 2] = corners[v][1];
      uv[o * 2] = (corners[v][0] + 1) / 2; uv[o * 2 + 1] = (corners[v][1] + 1) / 2;
      item[o * 4] = lx; item[o * 4 + 1] = lz; item[o * 4 + 2] = r; item[o * 4 + 3] = rank;
    }
    idx.set([b * 4, b * 4 + 2, b * 4 + 1, b * 4 + 1, b * 4 + 2, b * 4 + 3], b * 6);
  }
  return {pos, uv, item, idx};
}

export class GroundClutter {
  constructor(grass, scene) {
    this.grass = grass;
    this.scene = scene;
    this.texture = new THREE.CanvasTexture(drawAtlas(128));
    this.texture.colorSpace = THREE.SRGBColorSpace;
    this.texture.anisotropy = 4;
    const g = patchGeometry();
    const geo = new THREE.InstancedBufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(g.pos, 3));
    geo.setAttribute('uv', new THREE.BufferAttribute(g.uv, 2));
    geo.setAttribute('aItem', new THREE.BufferAttribute(g.item, 4));
    geo.setIndex(new THREE.BufferAttribute(g.idx, 1));
    this.cap = 64;
    geo.setAttribute('iTile', new THREE.InstancedBufferAttribute(new Float32Array(this.cap * 3), 3).setUsage(THREE.DynamicDrawUsage));
    geo.instanceCount = 0;
    this.geo = geo;
    this.material = this.createMaterial();
    this.mesh = new THREE.Mesh(geo, this.material);
    this.mesh.frustumCulled = false; this.mesh.receiveShadow = true; this.mesh.castShadow = false;
    this.mesh.renderOrder = 1; this.mesh.name = 'clutter';
    scene.add(this.mesh);
    this.frustum = new THREE.Frustum();
    this.box = new THREE.Box3();
    this.mat4 = new THREE.Matrix4();
    this.density = 1;
  }

  createMaterial() {
    const m = new THREE.MeshLambertMaterial({map: this.texture, alphaTest: 0.5, side: THREE.DoubleSide});
    m.polygonOffset = true; m.polygonOffsetFactor = -2; m.polygonOffsetUnits = -2;
    this.uDensity = {value: 1};
    return patch(m, {key: 'clutter', uniforms: Object.assign({}, this.grass.uniforms, {uClutterDensity: this.uDensity}),
      vertexHead: `attribute vec4 aItem; attribute vec3 iTile;
        uniform sampler2D uGrassData; uniform vec4 uGrassValid; uniform vec4 uGrassParams; uniform float uClutterDensity;
        varying float vKind; varying float vTint;
        vec4 nwClFetch(vec2 c){ return texelFetch(uGrassData, ivec2(mod(c, uGrassParams.y)), 0); }
        vec3 nwClPos;`,
      fragmentHead: `varying float vKind; varying float vTint;`,
      vertex: [['#include <beginnormal_vertex>', `
        vec3 objectNormal = vec3(0.0, 1.0, 0.0);
        {
          float T = ${TILE.toFixed(1)};
          vec2 local = aItem.xy;
          float o = iTile.z;
          if (mod(o, 2.0) >= 1.0) local = local.yx;
          if (mod(floor(o / 2.0), 2.0) >= 1.0) local.x = T - local.x;
          if (o >= 4.0) local.y = T - local.y;
          vec2 root = iTile.xy + local;
          float h1 = nwHash(root * 3.17 + aItem.z), h2 = nwHash(root.yx * 1.93 + 4.1), h3 = nwHash(root * 7.7 - 2.3);
          float d = distance(root, cameraPosition.xz);
          bool inside = root.x > uGrassValid.x && root.y > uGrassValid.y && root.x < uGrassValid.z && root.y < uGrassValid.w;
          vec2 g = root / uGrassParams.x;
          vec2 c = floor(g); vec2 f = g - c;
          vec4 a = nwClFetch(c), b = nwClFetch(c + vec2(1.0, 0.0)), cc = nwClFetch(c + vec2(0.0, 1.0)), dd = nwClFetch(c + vec2(1.0, 1.0));
          float hgt = mix(mix(a.r, b.r, f.x), mix(cc.r, dd.r, f.x), f.y);
          float dens = mix(mix(a.g, b.g, f.x), mix(cc.g, dd.g, f.x), f.y);
          float land = mix(mix(a.b, b.b, f.x), mix(cc.b, dd.b, f.x), f.y);
          vec4 nr = f.x < 0.5 ? (f.y < 0.5 ? a : cc) : (f.y < 0.5 ? b : dd);
          float forest = floor(nr.a / 8.0) / 3.0, conifer = floor(mod(nr.a, 8.0) / 2.0) / 3.0;
          float dhx = mix(b.r - a.r, dd.r - cc.r, f.y) / uGrassParams.x, dhz = mix(cc.r - a.r, dd.r - b.r, f.x) / uGrassParams.x;
          float slope = length(vec2(dhx, dhz));
          // How much lies here: plenty under trees, a little in the open, none in water or snow.
          float amount = step(0.2, land) * (0.1 + 0.9 * forest) * (1.0 - 0.7 * smoothstep(0.2, 0.9, dens)) * (1.0 - smoothstep(0.6, 1.0, slope));
          amount *= (1.0 - 0.92 * uSnow) * uClutterDensity;
          float keep = 1.0 - smoothstep(RADIUS_IN, RADIUS_OUT, d);
          float vis = inside ? step(aItem.w, amount * keep) : 0.0;
          // What it is: by the trees overhead.
          float kind;
          float r = h2;
          float broad = forest * (1.0 - conifer);
          if (r < conifer * 0.5) {
            float q = r / max(conifer * 0.5, 1e-3);
            kind = q < 0.38 ? (h3 < 0.6 ? ${C.spruceCone}.0 : ${C.pineCone}.0) : q < 0.62 ? ${C.needles}.0 : q < 0.84 ? (h3 < 0.5 ? ${C.twig}.0 : ${C.forked}.0) : q < 0.92 ? ${C.bark}.0 : ${C.moss}.0;
          } else if (r < conifer * 0.5 + broad * 0.9) {
            float q = h3;
            kind = q < 0.72 ? floor(q / 0.72 * 5.0) : q < 0.86 ? (h1 < 0.5 ? ${C.twig}.0 : ${C.forked}.0) : q < 0.92 ? ${C.nuts}.0 : q < 0.96 ? ${C.moss}.0 : ${C.bark}.0;
          } else {
            float q = h3;
            kind = q < 0.42 ? (h1 < 0.6 ? ${C.pebble}.0 : ${C.ochre}.0) : q < 0.64 ? ${C.twig}.0 : q < 0.9 ? floor(h1 * 5.0) : q < 0.985 ? ${C.moss}.0 : ${C.feather}.0;
          }
          if (h1 > 0.997) kind = ${C.feather}.0;
          vKind = kind;
          vTint = h1;
          // Size and shape by kind (half extents in metres).
          float s = 0.05;
          vec2 ext;
          if (kind < 4.5) { s = mix(0.045, 0.07, h3); ext = vec2(s); }
          else if (kind < 6.5) { s = mix(0.12, 0.3, h1 * h1); ext = vec2(s, s * 0.11); }
          else if (kind < 8.5) { s = mix(0.05, 0.065, h1); ext = vec2(s); }
          else if (kind < 10.5) { s = mix(0.025, 0.07, h1 * h1); ext = vec2(s); }
          else if (kind < 11.5) { s = 0.035; ext = vec2(s); }
          else if (kind < 12.5) { s = mix(0.07, 0.12, h1); ext = vec2(s); }
          else if (kind < 13.5) { s = mix(0.04, 0.07, h1); ext = vec2(s); }
          else if (kind < 14.5) { s = mix(0.06, 0.13, h1); ext = vec2(s); }
          else { s = 0.07; ext = vec2(s); }
          ext *= vis;
          float yaw = h1 * 41.0 + aItem.z * 6.2831;
          vec2 ax = vec2(cos(yaw), sin(yaw)), az = vec2(-ax.y, ax.x);
          vec2 off = ax * position.x * ext.x + az * position.z * ext.y;
          nwClPos = vec3(root.x + off.x, hgt + 0.018, root.y + off.y);
          // Follow the slope, and let leaves curl up a little at one edge.
          nwClPos.y += off.x * dhx + off.y * dhz;
          if (kind < 4.5) nwClPos.y += max(0.0, position.x) * ext.x * 0.22 * h3;
          objectNormal = normalize(vec3(-dhx, 1.0, -dhz));
          // Atlas cell.
          vec2 cell = vec2(mod(kind, 4.0), 3.0 - floor(kind / 4.0));
          vMapUv = (cell + vec2(0.02) + uv * 0.96) / 4.0;
        }
        `], ['#include <begin_vertex>', 'vec3 transformed = nwClPos;']],
      fragment: [
        ['#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n normal = normalize(vNormal); nonPerturbedNormal = normal;'],
        ['#include <map_fragment>', `#include <map_fragment>
          {
            // Fresh-fallen leaves in autumn are bright; old ones dull and dark.
            if (vKind < 3.5) {
              vec3 fresh = diffuseColor.rgb * mix(vec3(1.25, 1.05, 0.75), vec3(1.4, 0.75, 0.45), step(0.5, vTint));
              diffuseColor.rgb = mix(diffuseColor.rgb * vec3(0.78, 0.74, 0.7), fresh, uAutumn * step(0.35, vTint));
            }
            diffuseColor.rgb *= 0.85 + 0.3 * fract(vTint * 13.7);
            diffuseColor.rgb *= 1.0 - 0.35 * uWet;
          }`],
      ],
      defines: {RADIUS_IN: (RADIUS - 5).toFixed(1), RADIUS_OUT: RADIUS.toFixed(1)}});
  }

  update(camera) {
    const geo = this.geo;
    geo.instanceCount = 0;
    if (!this.enabled && this.enabled !== undefined) { this.mesh.visible = false; return; }
    this.mat4.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    this.frustum.setFromProjectionMatrix(this.mat4);
    const cx = camera.position.x, cz = camera.position.z, v = this.grass.valid;
    const t0x = Math.floor((cx - RADIUS) / TILE), t1x = Math.floor((cx + RADIUS) / TILE);
    const t0z = Math.floor((cz - RADIUS) / TILE), t1z = Math.floor((cz + RADIUS) / TILE);
    let n = 0;
    for (let tz = t0z; tz <= t1z; tz++) for (let tx = t0x; tx <= t1x; tx++) {
      const x0 = tx * TILE, z0 = tz * TILE;
      if (x0 + TILE < v.x || z0 + TILE < v.y || x0 > v.z || z0 > v.w) continue;
      const nx = Math.max(x0 - cx, 0, cx - x0 - TILE), nz = Math.max(z0 - cz, 0, cz - z0 - TILE);
      if (Math.hypot(nx, nz) > RADIUS) continue;
      const h = this.grass.heightAtTexel(x0 + TILE / 2, z0 + TILE / 2);
      this.box.min.set(x0, h - 4, z0); this.box.max.set(x0 + TILE, h + 2, z0 + TILE);
      if (!this.frustum.intersectsBox(this.box)) continue;
      if (n >= this.cap) {
        this.cap *= 2;
        const at = new THREE.InstancedBufferAttribute(new Float32Array(this.cap * 3), 3).setUsage(THREE.DynamicDrawUsage);
        at.array.set(geo.getAttribute('iTile').array);
        geo.setAttribute('iTile', at);
      }
      const a = geo.getAttribute('iTile').array;
      a[n * 3] = x0; a[n * 3 + 1] = z0; a[n * 3 + 2] = Math.imul(tx * 19349663 ^ tz * 83492791, 0x9e3779b1) >>> 29;
      n++;
    }
    geo.instanceCount = n;
    const at = geo.getAttribute('iTile');
    at.needsUpdate = true; at.clearUpdateRanges(); at.addUpdateRange(0, Math.max(1, n) * 3);
    this.mesh.visible = n > 0;
  }

  setQuality(q) { this.uDensity.value = [0.5, 0.8, 1][q] ?? 1; }

  dispose() {
    this.scene.remove(this.mesh);
    this.geo.dispose(); this.material.dispose(); this.texture.dispose();
  }
}
