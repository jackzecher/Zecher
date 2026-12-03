import * as THREE from 'three';

// Keep the scanned contact surface serializable for background placement.
export function veteranBaseVertices(geometry) {
  const positions = geometry.getAttribute('position');
  const indices = geometry.getIndex();
  const vertices = [];
  for (let i = 0; i < geometry.groups[0].count; i += 3) {
    const a = indices.getX(i), b = indices.getX(i + 1), c = indices.getX(i + 2);
    if (Math.min(positions.getY(a), positions.getY(b), positions.getY(c)) > 3.2) continue;
    for (const j of [a, b, c]) vertices.push(positions.getX(j), positions.getY(j), positions.getZ(j));
  }
  return Float32Array.from(vertices);
}

// The walker collider is wider than the scanned bark in several directions.
export function createVeteranBaseSampler(vertices) {
  const baseTriangles = [], trunkTriangles = [];
  for (let i = 0; i < vertices.length; i += 9) {
    const a = new THREE.Vector3().fromArray(vertices, i);
    const b = new THREE.Vector3().fromArray(vertices, i + 3);
    const c = new THREE.Vector3().fromArray(vertices, i + 6);
    const triangle = [a, b, c];
    trunkTriangles.push(triangle);
    if (Math.min(a.y, b.y, c.y) <= 0.9) baseTriangles.push(triangle);
  }
  return (tree, world, angles, {elevations, groundEdge = false} = {}) => {
    const rotation = new THREE.Quaternion().setFromEuler(new THREE.Euler(tree.tiltX, tree.rot, tree.tiltZ));
    const inverse = new THREE.Matrix4().compose(new THREE.Vector3(tree.x, tree.y, tree.z),
      rotation, new THREE.Vector3().setScalar(tree.scale)).invert();
    const ray = new THREE.Ray(), hit = new THREE.Vector3();
    const reach = 2.5 * tree.scale, centerY = world.heightAt(tree.x, tree.z);
    return angles.map((angle, index) => {
      const dx = Math.cos(angle), dz = Math.sin(angle);
      const x = tree.x + dx * reach, z = tree.z + dz * reach;
      const probe = (height, slope, triangles) => {
        ray.origin.set(x, centerY + height + slope * reach, z);
        ray.direction.set(-dx, -slope, -dz).normalize();
        ray.applyMatrix4(inverse);
        let closest = Infinity;
        for (const [a, b, c] of triangles) {
          if (ray.intersectTriangle(a, b, c, false, hit)) closest = Math.min(closest, ray.origin.distanceTo(hit));
        }
        const distance = closest * tree.scale / Math.hypot(1, slope);
        return distance < reach ? reach - distance : null;
      };
      if (elevations) return probe(elevations[index], 0, trunkTriangles);
      let slope = (world.heightAt(x, z) - centerY) / reach;
      let radius = null;
      const clearances = groundEdge ? [0.004, 0.004, 0.004, 0.004] : [0.055, 0.085];
      for (const clearance of clearances) {
        const hitRadius = probe(clearance, slope, baseTriangles);
        if (hitRadius === null) continue;
        radius = hitRadius;
        slope = (world.heightAt(tree.x + dx * radius, tree.z + dz * radius) - centerY) / Math.max(radius, 0.02);
      }
      if (groundEdge && radius === null) return probe(0.028, slope, baseTriangles);
      return radius;
    });
  };
}
