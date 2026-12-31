// Pose an inspectable part in assembled coordinates. The same BufferGeometry
// feeds rendering, ray tests and export. Never accumulate floating-point turns.
import { Box3, Matrix3, Matrix4, Vector3 } from 'three';

const original = new WeakMap();
// A replacement can be installed while a storage lid is still open.
export function restBounds(geometry) {
  const saved = original.get(geometry);
  if (saved?.active) return new Box3().setFromArray(saved.position);
  return geometry.boundingBox ?? new Box3().setFromBufferAttribute(geometry.attributes.position);
}

export function poseCabinPart(geometry, tag, {pivotMM, offsetMM, axis, angle} = {}) {
  let saved = original.get(geometry);
  if (tag === (saved?.active ?? null)) return;
  const position = geometry.getAttribute('position');
  const normal = geometry.getAttribute('normal');
  if (!saved) {
    saved = {position:position.array.slice(), normal:normal?.array.slice()};
    original.set(geometry, saved);
  }
  position.array.set(saved.position);
  if (normal) normal.array.set(saved.normal);
  if (tag != null) {
    const pivot = pivotMM ? new Vector3(...pivotMM).multiplyScalar(.001) : new Vector3();
    const end = pivot.clone();
    if (offsetMM) end.addScaledVector(new Vector3(...offsetMM),.001);
    const transform = new Matrix4().makeTranslation(end);
    if (angle) {
      const rotation = new Matrix4().makeRotationAxis(new Vector3(...axis).normalize(), angle);
      transform.multiply(rotation);
      normal?.applyNormalMatrix(new Matrix3().setFromMatrix4(rotation));
    }
    transform.multiply(new Matrix4().makeTranslation(pivot.negate()));
    position.applyMatrix4(transform);
  }
  position.needsUpdate = true;
  if (normal) normal.needsUpdate = true;
  geometry.computeBoundingBox();
  geometry.computeBoundingSphere();
  saved.active = tag;
}
