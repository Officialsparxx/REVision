import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { deform, editDraft, guide, newDraft, totalMM, validateDraft } from '../app/engines/paths.mjs';
import { buildCandidate, exportCandidate } from '../app/engines/route-shape.mjs';
import { Vector3 } from 'three';
import { xyz } from '../app/coordinates.mjs';

const curve = Array.from({ length: 23 }, (_, i) => [i * 2, 0, 0]);
const meta = {
  packId: 'sample',
  referenceFrame: 'xyz',
  components: { line: { engine: 'both' } },
  routes: { line: { odMM: 9.5, ends: ['start', 'end'], curve } },
  ports: { branch: { part: 'line', xyz: [21.8, 0, 0] } },
};
const path = guide(meta, 'line');
assert.deepEqual(
  [...path.fixed].sort((a, b) => a - b),
  [0, 1, 9, 10, 11, 12, 13, 21, 22]
);
const draft = newDraft(meta, 'L67', path);
assert.deepEqual(deform(path, draft.changes), curve);
const edit = editDraft(draft, 6, [0, 1, 2], 11.2);
assert.deepEqual(deform(path, edit.changes)[6], [12, 1, 2]);
assert.deepEqual(editDraft(edit, 6, [0, 0, 0], draft.odMM), draft);
const validate = (data) => validateDraft(data, meta, 'L67', path);
assert.deepEqual(validate(JSON.parse(JSON.stringify(edit))), edit);
for (const bad of [
  null,
  false,
  [],
  {},
  { ...edit, extra: 1 },
  { ...edit, engine: 'L36' },
  { ...edit, id: 'other' },
  { ...edit, model: 'stale' },
  { ...edit, frame: 'inch' },
  { ...edit, format: 'future' },
  { ...edit, source: { ...edit.source, curve: curve.slice(1) } },
  { ...edit, source: { ...edit.source, ends: ['end', 'start'] } },
  ...[0, '12', NaN, Infinity, -1, 220, null].map((odMM) => ({ ...edit, odMM })),
  ...[0, 1, 11, 13, 21, 22, -1, 35, 3.5, '2'].map((i) => editDraft(draft, i, [1, 0, 0], 9)),
  ...[
    [0, 0],
    ['2', 0, 0],
    [1e6, 0, 0],
    [0, NaN, 1],
    [-2, 0, 0],
  ].map((deltaMM) => ({ ...draft, changes: [{ index: 2, deltaMM }] })),
  { ...edit, changes: edit.changes.concat(edit.changes) },
  { ...edit, changes: [{ index: 5, deltaMM: [0, 0, 0], userField: 2 }] },
])
  assert.throws(() => validate(bad), undefined, JSON.stringify(bad));
const candidate = buildCandidate(path, edit);
candidate.group.position.set(5, 8, 40);
const first = await exportCandidate(candidate).arrayBuffer();
const header = new DataView(first);
const doc = JSON.parse(new TextDecoder().decode(new Uint8Array(first, 20, header.getUint32(12, true))));
assert.equal(doc.asset.extras.assessment.confidence, 'Unrated');
candidate.group.position.set(0, 0, 0);
assert.deepEqual(await exportCandidate(candidate).arrayBuffer(), first);
candidate.dispose();
assert.deepEqual(curve[6], [12, 0, 0]);

function check(meta) {
  const before = JSON.stringify(meta);
  let count = 0;
  for (const id of Object.keys(meta.routes)) {
    const route = guide(meta, id);
    const engine = meta.components[id].engine === 'L36' ? 'L36' : 'L67';
    const reset = newDraft(meta, engine, route);
    const index = route.allowed[Math.floor(route.allowed.length / 2)];
    const next = editDraft(reset, index, [2.5, -3, 1], route.run.odMM);
    validateDraft(next, meta, engine, route);
    const candidate = buildCandidate(route, next);
    const after = candidate.curve;
    for (const j of route.fixed) assert.deepEqual(after[j], route.curve[j]);
    assert.ok(totalMM(after) > 0);
    const geom = candidate.group.children[0].geometry;
    const vertices = geom.getAttribute('position'),
      n = geom.getAttribute('normal');
    assert.equal(vertices.count, after.length * 33);
    for (const j of [0, index, after.length - 1]) {
      const expected = xyz(...after[j]);
      const mean = new Vector3();
      for (let s = 0; s < 32; s++) {
        const v = new Vector3().fromBufferAttribute(vertices, j * 33 + s);
        assert.ok(Math.abs(v.distanceTo(expected) * 2000 - next.odMM) < 0.002);
        assert.ok(Math.abs(new Vector3().fromBufferAttribute(n, j * 33 + s).length() - 1) < 0.00001);
        mean.add(v);
      }
      assert.ok(mean.multiplyScalar(1 / 32).distanceTo(expected) < 0.000002);
    }
    candidate.dispose();
    count++;
  }
  assert.equal(JSON.stringify(meta), before);
  console.log(
    count +
      ' routes · fixed junctions, editable bends, OD, centerlines, GLB coordinates and private data checks passed.'
  );
}
check(meta);
if (process.argv[2]) check(JSON.parse(readFileSync(join(process.argv[2], 'series.json'))));
