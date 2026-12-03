// Restrict culling to target pixels while keeping the camera projection and
// viewport used for rasterization intact.
export function setRegionFrustum(frustum, projection, target, rect, transform) {
  const {width, height} = target;
  const {x, y, z: w, w: h} = rect;
  transform.set(width / w, 0, 0, (width - 2 * x - w) / w,
    0, height / h, 0, (height - 2 * y - h) / h,
    0, 0, 1, 0,
    0, 0, 0, 1).multiply(projection);
  return frustum.setFromProjectionMatrix(transform);
}
