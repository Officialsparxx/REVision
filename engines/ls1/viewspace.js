/** Display-only transforms in glTF metres. They never change a measurement. */
import { Box3, Matrix4, Vector3 } from 'three';

export const directions = {
  iso: [1.05, 0.88, 1.35],
  front: [0, 0, 1],
  rear: [0, 0, -1],
  left: [1, 0, 0],
  right: [-1, 0, 0],
  top: [0, 1, -0.000002],
  bottom: [0, -1, -0.000002],
};

function offset(id, group) {
  if (group === 'block') return [0, 0, 0];
  if (group === 'housing') return [0, 0, -0.21];
  if (group === 'pan') return [0, -0.34, 0];
  if (group === 'baffle') return [0, -0.19, 0];
  if (group === 'union') return [0, -0.49, 0];
  if (group === 'liners') return [Number(id.slice(-1)) % 2 ? 0.14 : -0.14, 0.14, 0];
  if (group === 'caps') return [0, -0.094, 0];
  const side = group === 'lh' ? 1 : -1;
  const delta = { pressing: 0.08, shell: 0.28, rubber: 0.17, sleeve: 0.17 }[id.split('-')[1]];
  return [side * delta, -delta, id.endsWith('sleeve') ? 0.16 * side : 0];
}

/** Only translations vary when the slider moves. Reuse the tight projected
 * limits for each rigid mesh while the camera and part keep their orientation.
 */
const lastBounds = new WeakMap();
function projectedBounds(obj, view) {
  const matrix = new Matrix4().multiplyMatrices(view, obj.matrixWorld);
  const origin = new Vector3().setFromMatrixPosition(matrix);
  matrix.setPosition(0, 0, 0);
  let entry = lastBounds.get(obj);
  if (!entry || !matrix.elements.every((x, i) => Math.abs(entry.rotation.elements[i] - x) < 1e-10)) {
    const points = obj.geometry.getAttribute('position');
    const bounds = new Box3();
    const point = new Vector3();
    for (let i = 0; i < points.count; i++) {
      bounds.expandByPoint(point.fromBufferAttribute(points, i).applyMatrix4(matrix));
    }
    entry = { rotation: matrix, bounds };
    lastBounds.set(obj, entry);
  }
  return entry.bounds.clone().translate(origin);
}

export function displayPart({ object, base }, id, group, hidden, spread, measuring) {
  const shift = new Vector3(...offset(id, group));
  object.visible = measuring || !hidden;
  object.position.copy(base).addScaledVector(shift, measuring ? 0 : spread / 100);
}

export function frame(camera, meshes, dir, width, height) {
  // Orthographic projections use one scale for both axes. Fit the visible
  // vertices, including the temporary exploded offsets, before adding margins.
  camera.position.copy(dir).normalize();
  camera.lookAt(0, 0, 0);
  const view = new Matrix4().makeRotationFromQuaternion(camera.quaternion.clone().invert());
  const bounds = new Box3();
  for (const { object } of meshes.values()) {
    if (!object.visible) continue;
    object.updateWorldMatrix(true, true);
    object.traverseVisible((m) => {
      if (m.isMesh) bounds.union(projectedBounds(m, view));
    });
  }
  if (bounds.isEmpty()) throw Error('Cannot frame an empty assembly');
  const center = bounds.getCenter(new Vector3()).applyQuaternion(camera.quaternion);
  camera.position.copy(center).addScaledVector(dir.clone().normalize(), 3);
  camera.updateMatrixWorld();
  const size = bounds.getSize(new Vector3());
  const above = Math.min(124, height * 0.3);
  const below = Math.min(52, height * 0.13);
  const metresPerPixel = Math.max(size.x / (width * 0.91), size.y / (height - above - below), 0.018 / height);
  const halfWidth = (width * metresPerPixel) / 2;
  const halfHeight = (height * metresPerPixel) / 2;
  const shift = ((above - below) * metresPerPixel) / 2;
  Object.assign(camera, {
    left: -halfWidth,
    right: halfWidth,
    top: halfHeight + shift,
    bottom: -halfHeight + shift,
    zoom: 1,
  });
  camera.updateProjectionMatrix();
  return center;
}
