import * as T from 'three';

export function cadMesh(part, buffer, color) {
  const { offset, vertices, triangles } = part.mesh;
  const geometry = new T.BufferGeometry();
  geometry.setAttribute('position', new T.BufferAttribute(new Float32Array(buffer, offset, vertices * 3), 3));
  geometry.setIndex(new T.BufferAttribute(new Uint32Array(buffer, offset + 12 * vertices, triangles * 3), 1));
  geometry.computeVertexNormals();
  const mat = new T.MeshStandardMaterial({ color, metalness: 0.77, roughness: 0.32, side: T.DoubleSide });
  const solid = new T.Mesh(geometry, mat);
  return solid;
}
