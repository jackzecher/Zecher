import {smoothstep, clamp} from '../core/random.js';
import {woodlandFloor, woodlandGrassRetention} from './woodland-floor.js';

export const TERRAIN_SEGMENTS = 32;
const N = TERRAIN_SEGMENTS;

export function generateTerrainMesh(world, n) {
  const V = N + 1, size = n.size, step = size / N;
  const P = V + 2;                     // one-vertex border for normals
  const heights = new Float32Array(P * P);
  const s = {};
  const pos = new Float32Array((V * V + 4 * V) * 3);
  const nor = new Float32Array((V * V + 4 * V) * 3);
  const splat = new Float32Array((V * V + 4 * V) * 3);
  const extra = new Float32Array((V * V + 4 * V) * 4);
  const woodland = new Float32Array((V * V + 4 * V) * 4);
  const woodlandSample = {};
  const cliff = new Float32Array((V * V + 4 * V) * 3);
  const info = [];
  for (let j = 0; j < P; j++) for (let i = 0; i < P; i++) {
    const x = n.x0 + (i - 1) * step, z = n.z0 + (j - 1) * step;
    if (i >= 1 && i <= V && j >= 1 && j <= V) {
      world.sample(x, z, s);
      heights[j * P + i] = s.h;
      info[(j - 1) * V + (i - 1)] = {rock: s.rock, moist: s.moist, forest: s.forest,
        mature: s.mature, glade: s.glade, conifer: s.conifer,
        cliffFace: s.cliffFace, cliffAlong: s.cliffAlong, cliffTalus: s.cliffTalus};
    } else heights[j * P + i] = world.heightAt(x, z);
  }
  let minY = 1e9, maxY = -1e9;
  for (let j = 0; j < V; j++) for (let i = 0; i < V; i++) {
    const v = j * V + i, hp = (j + 1) * P + (i + 1);
    const y = heights[hp];
    pos[v * 3] = n.x0 + i * step; pos[v * 3 + 1] = y; pos[v * 3 + 2] = n.z0 + j * step;
    minY = Math.min(minY, y); maxY = Math.max(maxY, y);
    const nx = heights[hp - 1] - heights[hp + 1], nz = heights[hp - P] - heights[hp + P], ny = 2 * step;
    const l = Math.hypot(nx, ny, nz);
    nor[v * 3] = nx / l; nor[v * 3 + 1] = ny / l; nor[v * 3 + 2] = nz / l;
    const c = info[v];
    const slope = 1 - ny / l;
    const outcrop = c.rock * smoothstep(0.45, 0.75, 0.5 + 0.5 * world.nMisc.get(pos[v * 3] / 23, pos[v * 3 + 2] / 23));
    let rock = clamp(smoothstep(0.17, 0.36, slope) + outcrop * 0.7 * smoothstep(0.04, 0.14, slope) + outcrop * 0.25, 0, 1);
    const outcropFace = c.cliffFace * smoothstep(0.07, 0.35, slope);
    cliff[v * 3] = outcropFace;
    cliff[v * 3 + 1] = c.cliffAlong;
    cliff[v * 3 + 2] = c.cliffTalus;
    rock = Math.max(rock, outcropFace);
    const forest = c.forest;
    const gap = smoothstep(0.35, 0.75, 0.5 + 0.5 * world.nMisc.get(pos[v * 3] / 7.3 + 31, pos[v * 3 + 2] / 7.3 - 17));
    const ground = woodlandFloor(world, pos[v * 3], pos[v * 3 + 2], c, slope, woodlandSample);
    const wi = v * 4;
    woodland[wi] = ground.needles; woodland[wi + 1] = ground.leaves;
    woodland[wi + 2] = ground.carpet; woodland[wi + 3] = ground.earth;
    const grassy = clamp(1 - forest * (0.95 - 0.55 * gap * (1 - c.conifer)), 0, 1) * woodlandGrassRetention(ground);
    const grass = grassy * (1 - rock);
    const litter = (1 - grassy) * (1 - rock);
    const sum = grass + litter + rock + 1e-5;
    splat[v * 3] = grass / sum; splat[v * 3 + 1] = litter / sum; splat[v * 3 + 2] = rock / sum;
    const moss = clamp(c.moist * (0.4 + 0.6 * c.mature) * (forest * 0.8 + 0.2), 0, 1);
    extra[v * 4] = moss; extra[v * 4 + 1] = forest * (1 - c.glade); extra[v * 4 + 2] = forest; extra[v * 4 + 3] = clamp(1 - c.moist * 1.2, 0, 1);
  }
  // Skirts.
  const drop = Math.max(0.6, step * 1.5);
  const edgeIdx = [];
  for (let i = 0; i < V; i++) edgeIdx.push(i);
  for (let i = 0; i < V; i++) edgeIdx.push(N * V + i);
  for (let j = 0; j < V; j++) edgeIdx.push(j * V);
  for (let j = 0; j < V; j++) edgeIdx.push(j * V + N);
  edgeIdx.forEach((src, k) => {
    const v = V * V + k;
    pos[v * 3] = pos[src * 3]; pos[v * 3 + 1] = pos[src * 3 + 1] - drop; pos[v * 3 + 2] = pos[src * 3 + 2];
    for (let q = 0; q < 3; q++) nor[v * 3 + q] = nor[src * 3 + q];
    for (let q = 0; q < 4; q++) { extra[v * 4 + q] = extra[src * 4 + q]; woodland[v * 4 + q] = woodland[src * 4 + q]; }
    for (let q = 0; q < 3; q++) { splat[v * 3 + q] = splat[src * 3 + q]; cliff[v * 3 + q] = cliff[src * 3 + q]; }
  });
  return {pos, nor, splat, extra, woodland, cliff, minY: minY - drop, maxY};
}
