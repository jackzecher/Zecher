import {smoothstep} from '../core/random.js';

export const SPRUCE_STUDY = {seed: 7, x: 428.805150442617, z: 389.46389782107434};

export function isSpruceStudy(seed, x, z) {
  return seed === SPRUCE_STUDY.seed && Math.hypot(x - SPRUCE_STUDY.x, z - SPRUCE_STUDY.z) < 0.04;
}

export function spruceFloorWeight(seed, x, z) {
  if (seed !== SPRUCE_STUDY.seed) return 0;
  const dx = x - SPRUCE_STUDY.x, dz = z - SPRUCE_STUDY.z;
  const edge = 0.35 * Math.sin(dx * 2.4 + dz * 1.2) + 0.21 * Math.sin(dz * 3.4 - dx * 1.9);
  return 1 - smoothstep(2.45, 5.05, Math.hypot(dx * 1.06, dz * 0.89) + edge);
}
