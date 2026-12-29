import { BufferGeometry, Float32BufferAttribute, Mesh, ShapeUtils, Vector2 } from 'three';
import { STLExporter } from 'three/examples/jsm/exporters/STLExporter.js';
import { segments, validatePlate } from './plate-design.mjs';

function circle(x, y, diameter, direction) {
  const count = segments(diameter);
  return Array.from({ length: count }, (_, i) => {
    const a = (direction * i * 2 * Math.PI) / count;
    return new Vector2(
      Math.fround(x + (diameter / 2) * Math.cos(a)),
      Math.fround(y + (diameter / 2) * Math.sin(a))
    );
  });
}

// Triangulate caps once. Reuse identical boundary positions on every wall.
// Normals may differ at a sharp edge, but the coordinates never do.
export function plateGeometry(part) {
  const { cuts, triangles } = validatePlate(part);
  const round = part.shape === 'round';
  const x = part.width / 2,
    y = part.depth / 2,
    z = part.thickness;
  const outer = round
    ? circle(0, 0, part.width, 1)
    : [new Vector2(-x, -y), new Vector2(x, -y), new Vector2(x, y), new Vector2(-x, y)];
  const holes = cuts.map((h) => circle(h.x, h.y, h.diameter, -1));
  const faces = ShapeUtils.triangulateShape(outer, holes);
  const loops = [outer, ...holes],
    points = loops.flat();
  const positions = [],
    normals = [],
    indices = [],
    n = points.length;
  for (const top of [false, true]) {
    for (const p of points) {
      positions.push(p.x, p.y, top ? z : 0);
      normals.push(0, 0, top ? 1 : -1);
    }
  }
  for (const [a, b, c] of faces) indices.push(a, c, b, n + a, n + b, n + c);
  for (const [k, loop] of loops.entries()) {
    const center = k ? cuts[k - 1] : { x: 0, y: 0 };
    for (const [i, a] of loop.entries()) {
      const b = loop[(i + 1) % loop.length];
      const first = positions.length / 3;
      for (const p of [a, b]) {
        const normal =
          k || round
            ? new Vector2(p.x - center.x, p.y - center.y).multiplyScalar(k ? -1 : 1)
            : new Vector2(b.y - a.y, a.x - b.x);
        normal.normalize();
        positions.push(p.x, p.y, 0, p.x, p.y, z);
        normals.push(normal.x, normal.y, 0, normal.x, normal.y, 0);
      }
      indices.push(first, first + 2, first + 1, first + 1, first + 2, first + 3);
    }
  }
  if (indices.length !== triangles * 3)
    throw Error('Could not close this plate mesh. Check the cut spacing.');
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute(positions, 3));
  geometry.setAttribute('normal', new Float32BufferAttribute(normals, 3));
  geometry.setIndex(indices);
  return geometry;
}

export function plateStl(part) {
  // One design, in its own millimetre frame. Never export layer placements,
  // exploded offsets, attached files, a vehicle name or personal notes.
  const mesh = new Mesh(plateGeometry(part));
  try {
    return new STLExporter().parse(mesh, { binary: true });
  } finally {
    mesh.geometry.dispose();
    mesh.material.dispose();
  }
}
