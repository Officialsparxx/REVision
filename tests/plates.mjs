import assert from 'node:assert/strict';
import { Vector3 } from 'three';
import { validatePlate, plateFormat } from '../app/plate-design.mjs';
import { plateStl } from '../app/plate-mesh.mjs';
import { newLayer, project, originsCsv, validateLayout } from '../app/layout-core.mjs';
import { readStl } from '../app/stl.mjs';

// Synthetic nominal designs only. No vehicle placement or machining claim.
const base = {
  kind: 'plate',
  format: plateFormat,
  units: 'mm',
  shape: 'round',
  width: 120,
  depth: 120,
  thickness: 9,
  bore: 21,
  holes: 6,
  pcd: 85,
  holeDiameter: 8,
  phase: 0,
};
const key = ['test'];
const layout = project(key, [newLayer(base, 'Private name')]);
assert.equal(layout.format, 'revision-parts/2');
const saved = JSON.parse(JSON.stringify(layout));
validateLayout(saved, key, []);
assert.deepEqual(saved.layers[0].source, base);
assert(!originsCsv(saved).includes('Private name'));
assert(originsCsv(saved).includes('private-plate'));
assert.throws(() => validateLayout({ ...saved, format: 'revision-parts/1' }, key, []));
assert.equal(project(key).format, 'revision-parts/1');
for (const updates of [
  { kind: 'catalog' },
  { units: 'in' },
  { format: 'plate' },
  { shape: 'sphere' },
  { path: 'local.stl' },
  { depth: 80 },
  { width: 0 },
  { thickness: -10 },
  { thickness: NaN },
  { phase: Infinity },
  { phase: '0' },
  { holes: 0 },
  { holes: 1.5 },
  { holes: 33 },
  { bore: 120 },
  { bore: 85 },
  { holeDiameter: 0 },
  { pcd: 0 },
  { shape: 'rectangle', depth: 33 },
  { holes: 25, holeDiameter: 12 },
  { pcd: 115 },
]) {
  const part = { ...base, ...updates };
  assert.throws(() => validatePlate(part));
  assert.throws(() => validateLayout(project(key, [newLayer(part, 'Invalid')]), key, []));
}

// Each exported edge must occur twice with opposite directions. Count by
// position so duplicate vertices at sharp edges do not hide cracks.
async function checkPlate(part) {
  const { volume, triangles } = validatePlate(part);
  const { points, min, max } = await readStl(plateStl(part).buffer, 'mm');
  assert.equal(points.length, 9 * triangles);
  assert.deepEqual(min, [-part.width / 2, -part.depth / 2, 0]);
  assert.deepEqual(max, [part.width / 2, part.depth / 2, part.thickness]);
  const edges = new Map();
  let signed = 0;
  for (let i = 0; i < points.length; i += 9) {
    const verts = [0, 3, 6].map((j) => new Vector3().fromArray(points, i + j));
    const names = verts.map((v) => v.toArray().join(','));
    for (let k = 0; k < 3; k++) {
      const a = names[k],
        b = names[(k + 1) % 3];
      const edge = a < b ? a + '/' + b : b + '/' + a;
      const dir = a < b ? 1 : -1;
      if (edges.has(edge)) {
        assert.equal(edges.get(edge), -dir, 'Reversed or non-manifold surface');
        edges.set(edge, 0);
      } else edges.set(edge, dir);
    }
    signed += verts[0].dot(verts[1].cross(verts[2])) / 6;
  }
  assert(
    [...edges.values()].every((count) => count === 0),
    'Open STL surface'
  );
  assert(Math.abs(signed / volume - 1) < 0.001, 'STL volume differs from analytic volume');
}
for (const shape of ['round', 'rectangle'])
  for (const bore of [0, 21]) {
    const variant = { ...base, shape, bore, depth: shape === 'round' ? 120 : 107 };
    await checkPlate({ ...variant, holes: 0, pcd: 0, holeDiameter: 0 });
    for (const holes of [1, 4, 5, 8, 32])
      await checkPlate({ ...variant, holes, phase: holes === 5 ? 17 : 0, holeDiameter: 6 });
  }
console.log(
  'Private editable layouts, input rejection and 24 closed STL designs with positive volumes passed.'
);
