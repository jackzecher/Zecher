import * as THREE from 'three';
import {Rng} from '../core/random.js';

const V3 = THREE.Vector3;
const TAIL = new THREE.CatmullRomCurve3([
  [0, 0.086, -0.059], [0, 0.112, -0.144], [0.012, 0.186, -0.229],
  [0.023, 0.262, -0.239], [0.017, 0.314, -0.187], [0.003, 0.317, -0.123], [-0.011, 0.297, -0.085],
].map(p => new V3(...p)));
const STATIONS = Array.from({length: 21}, (_, i) => TAIL.getPoint(i / 20));

function tailStation(point) {
  let distance = Infinity, index = 0;
  for (let i = 0; i < STATIONS.length; i++) {
    const d = point.distanceToSquared(STATIONS[i]);
    if (d < distance) { distance = d; index = i; }
  }
  return index;
}

export function squirrelCoat(surface) {
  const p = surface.getAttribute('position'), n = surface.getAttribute('normal');
  const c = surface.getAttribute('color'), rig = surface.getAttribute('aRig'), skin = surface.getAttribute('aSkin');
  const indices = Array.from(surface.index.array), position = [], normals = [], colors = [], rigs = [], weights = [];
  const rng = new Rng(72019);
  const light = new THREE.Color('#bf8c65'), umber = new THREE.Color('#493129');
  const points = Array.from({length: p.count}, (_, i) => {
    const point = new V3().fromBufferAttribute(p, i);
    if (rig.getX(i) === 3 && point.y > 0.075) {
      const at = STATIONS[tailStation(point)];
      point.lerp(at, skin.getX(i) * 0.27);
    }
    position.push(point.x, point.y, point.z);
    normals.push(n.getX(i), n.getY(i), n.getZ(i));
    colors.push(c.getX(i), c.getY(i), c.getZ(i));
    rigs.push(rig.getX(i), rig.getY(i), rig.getZ(i), rig.getW(i));
    weights.push(skin.getX(i), skin.getY(i), skin.getZ(i));
    return point;
  });

  const startLength = indices.length;
  const e1 = new V3(), e2 = new V3(), normal = new V3();
  for (let at = 0; at < startLength; at += 3) {
    const [ia, ib, ic] = [indices[at], indices[at + 1], indices[at + 2]];
    const a = points[ia], b = points[ib], d = points[ic];
    const tail = rig.getX(ia) === 3 && rig.getX(ib) === 3 && rig.getX(ic) === 3 && a.z < -0.085 && a.y > 0.091;
    const ear = a.y > 0.157 && a.z > 0.045 && a.z < 0.111 && Math.abs(a.x) > 0.014;
    if (!tail && !ear) continue;
    e1.subVectors(b, a); e2.subVectors(d, a);
    const area = normal.crossVectors(e1, e2).length() * 0.5;
    const count = Math.floor(area * (tail ? 17800 : 17300) + rng.next());
    for (let i = 0; i < count; i++) {
      const u = Math.sqrt(rng.next()), v = rng.next() * u;
      const root = a.clone().addScaledVector(e1, u - v).addScaledVector(e2, v);
      const outward = new V3().fromBufferAttribute(n, ia).multiplyScalar(1 - u)
        .addScaledVector(new V3().fromBufferAttribute(n, ib), u - v).addScaledVector(new V3().fromBufferAttribute(n, ic), v).normalize();
      const along = tail ? TAIL.getTangent(tailStation(root) / 20) : new V3(Math.sign(root.x) * 0.16, 0.97, -0.30);
      const flow = along.addScaledVector(outward, -outward.dot(along) * 0.51).normalize();
      const side = new V3().crossVectors(outward, flow).normalize();
      const length = tail ? rng.range(0.019, 0.058) : rng.range(0.005, 0.019);
      const spread = length * rng.range(0.22, 0.67);
      const width = rng.range(0.00038, tail ? 0.00146 : 0.00087);
      const tint = new THREE.Color(c.getX(ia), c.getY(ia), c.getZ(ia));
      tint.lerp(rng.chance(0.55) ? light : umber, rng.range(0.09, 0.64));
      const base = position.length / 3;
      for (const t of [0, 0.56, 1]) {
        const middle = root.clone().addScaledVector(flow, t * length).addScaledVector(outward, spread * t ** 0.66)
          .addScaledVector(side, Math.sin(t * 1.7) * length * 0.11);
        const shade = 0.72 + t * rng.range(0.32, 0.68);
        // A shallow ridge exposes each ribbon to light from either side.
        for (const flank of [-1, 0, 1]) {
          const point = middle.clone().addScaledVector(side, flank * width * (1 - t * 0.995))
            .addScaledVector(outward, Math.abs(flank) * width * -0.29);
          const norm = outward.clone().addScaledVector(side, flank * 0.56).normalize();
          position.push(point.x, point.y, point.z);
          normals.push(norm.x, norm.y, norm.z);
          colors.push(tint.r * shade, tint.g * shade, tint.b * shade);
          rigs.push(rig.getX(ia), rig.getY(ia), rig.getZ(ia), rig.getW(ia));
          weights.push(skin.getX(ia), skin.getY(ia), skin.getZ(ia));
        }
      }
      for (let j = 0; j < 2; j++) for (let k = 0; k < 2; k++) {
        const q = base + j * 3 + k;
        indices.push(q, q + 1, q + 3, q + 1, q + 4, q + 3);
      }
    }
  }
  const geometry = new THREE.BufferGeometry();
  for (const [key, data, size] of [
    ['position', position, 3], ['normal', normals, 3], ['color', colors, 3], ['aRig', rigs, 4], ['aSkin', weights, 3],
  ]) geometry.setAttribute(key, new THREE.Float32BufferAttribute(data, size));
  geometry.setIndex(indices);
  geometry.computeBoundingSphere();
  surface.dispose();
  return geometry;
}
