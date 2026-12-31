// Usage: node tests/regal-garage.mjs <export-directory> <built-review.html>
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { gunzipSync } from 'node:zlib';
import { makeAssetStore } from '../app/library.mjs';
import { availability, garageMode, reviewTarget } from '../app/coach/availability.mjs';
import {
  exportReview,
  isolateReview,
  reviewConfig,
  reviewFrame,
  reviewModel,
} from '../app/coach/exterior-review.mjs';
import { profileUses } from '../app/coach/profiles.mjs';

const stem = join(process.argv[2], 'Regal-GS-1997-Study');
const html = readFileSync(process.argv[3], 'utf8');
function tag(id) {
  const token = 'id="' + id + '">';
  const start = html.indexOf(token);
  assert.ok(start >= 0 && html.lastIndexOf(token) === start);
  return html.slice(start + token.length, html.indexOf('</script>', start));
}
const {
  geometry,
  fleet: { cars, sources },
  profiles,
} = JSON.parse(tag('content'));
const table = geometry.review;
const bytes = Buffer.from(tag('data-review'), 'base64');
assert.ok(bytes.equals(readFileSync(stem + '.gz')));
assert.equal(createHash('sha256').update(bytes).digest('hex'), table.geometrySha256);
const raw = gunzipSync(bytes);
assert.equal(raw.length, table.bytes);
const master = JSON.parse(readFileSync(stem + '.json'));
assert.deepEqual(master.nativeSurfaces, table.nativeSurfaces);
assert.equal(table.revision, master.revision);
assert.deepEqual(table.assessment, master.assessment);

const pub = reviewTarget(cars, table);
assert.equal(pub.car.year, 1997);
assert.equal(pub.variant.trim, 'GS');
assert.equal(pub.variant.engine, 'L67');
assert.equal(reviewTarget([...cars, pub.car], table), null);
for (const key of ['asset', 'exteriorStudy']) {
  const occupied = { ...pub.car, variants: [{ ...pub.variant, [key]: 'existing' }] };
  assert.equal(reviewTarget([occupied], table), null);
  assert.equal(reviewTarget([...cars, occupied], table), null);
}
for (const [key, val] of Object.entries({
  trim: 'LS',
  engine: 'L36',
  market: 'Canada',
  transmission: 'unknown',
  body: 'Coupe',
  tire: 'unknown',
})) {
  const target = { ...table.target, [key === 'market' ? 'origin' : key]: val };
  assert.equal(reviewTarget(cars, { target }), null);
}
const uses = profileUses(cars, 'reg97');
assert.ok(uses.length > 2);
for (const { car, variant, body } of uses) {
  const option = { id: 'reg97', body, spec: profiles.reg97 };
  const view = availability(cars, car, variant, option, table);
  assert.equal(!!view.review, car === pub.car && variant === pub.variant);
  assert.equal(garageMode(view, 'model'), view.review ? 'model' : 'dimensions');
  assert.ok(!view.review || !view.placeholder);
}
assert.ok(
  !availability(cars, pub.car, pub.variant, { id: 'reg97', body: 'Sedan', spec: profiles.reg97 }).review
);
const scene = makeAssetStore();
scene.floor = {};
const cfg = reviewConfig();
assert.throws(() => reviewModel(scene, cfg, table), /completely/);
scene.read(table, raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength));
const study = reviewModel(scene, cfg, table);
const f = reviewFrame(table);
assert.ok(Math.abs(f.rear - f.front - 2768.6) < 1e-9);
assert.deepEqual(f.cap, [100, 100]);
assert.equal(study.assess().confidence, 'Low');
for (const source of study.assess().sources) assert.ok(sources[source], source);
study.update();
assert.ok(scene.floor.visible);
assert.ok(study.focusBounds('hoodDetail') && study.focusBounds('trunkDetail'));
assert.throws(() => isolateReview(cfg, table, 'not-a-part'), /Unknown/);
const unpack = (b) => {
  const end = 20 + b.readUInt32LE(12);
  const doc = JSON.parse(b.toString('utf8', 20, end));
  function attr(i) {
    const a = doc.accessors[i],
      view = doc.bufferViews[a.bufferView];
    const Type = { 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }[a.componentType];
    return new Type(
      b.buffer,
      b.byteOffset + end + 8 + (view.byteOffset || 0) + (a.byteOffset || 0),
      view.byteLength / Type.BYTES_PER_ELEMENT
    );
  }
  return { doc, attr };
};
const original = unpack(readFileSync(stem + '.glb'));
const parts = new Map(original.doc.meshes.map((m) => [m.name, m]));
const groups = [...scene.families.values()];
assert.equal(groups.length, parts.size);
assert.equal(Object.keys(table.layers).length, 25);
async function check(layer) {
  isolateReview(cfg, table, layer);
  const partial = layer !== 'all';
  cfg.spread = 73;
  study.update();
  assert.ok(!scene.floor.visible && study.lock());
  assert.equal(study.assess().accuracy, partial ? 'Estimated' : 'Visual study');
  if (partial) assert.ok(study.assess().basis && study.assess().basis === table.layerNotes[layer]);
  const active = groups.filter((g) => g.visible);
  assert.ok(active.length && active.every((g) => !partial || g.userData.piece === layer));
  assert.ok(
    active.some(
      (g) =>
        g.position.y !== f.radius * 0.001 ||
        g.position.x !== 0 ||
        g.position.z !== (f.l / 2 - f.front) * 0.001
    )
  );
  const out = unpack(Buffer.from(await exportReview(groups, cfg, table).arrayBuffer()));
  const details = out.doc.asset.extras;
  assert.equal(details.assessment.basis, study.assess().basis);
  assert.equal(details.assessment.confidence, 'Low');
  assert.equal(details.assessment.scope, partial ? table.layers[layer] : table.assessment.scope);
  assert.equal(details.pose, 'Assembled');
  assert.equal(details.origin, table.origin);
  assert.equal(details.layers.length, partial ? 1 : 25);
  assert.ok(out.doc.nodes.every((n) => !n.matrix && !n.translation && !n.rotation && !n.scale));
  assert.deepEqual(
    out.doc.meshes.map((m) => m.name),
    active.map((g) => g.userData.motion)
  );
  let triangles = 0;
  for (const mesh of out.doc.meshes) {
    const expected = parts.get(mesh.name);
    assert.equal(mesh.primitives.length, expected.primitives.length);
    for (const [i, p] of mesh.primitives.entries()) {
      const e = expected.primitives[i];
      const a = out.attr(p.attributes.POSITION),
        b = original.attr(e.attributes.POSITION);
      assert.ok(a.length === b.length && a.every((x, k) => x === b[k]), mesh.name + ' changed position');
      const t = out.attr(p.indices),
        u = original.attr(e.indices);
      assert.ok(t.length === u.length && t.every((x, k) => x === u[k]), mesh.name + ' changed topology');
      triangles += t.length / 3;
    }
  }
  assert.equal(details.triangles, triangles);
  study.assembled();
  assert.equal(study.assess(true).accuracy, 'Visual study');
  assert.ok(scene.floor.visible && groups.every((g) => g.visible));
  study.update();
  assert.equal(groups.filter((g) => g.visible).length, active.length);
  return triangles;
}
const all = await check('all');
assert.equal(all, table.faces);
let layers = 0;
for (const layer of Object.keys(table.layers)) layers += await check(layer);
assert.equal(all, layers);
isolateReview(cfg, table, 'all');
cfg.hidden.add('hood');
assert.equal(study.assess().scope, '24 of 25 exterior layers');
assert.equal(study.assess(true).scope, table.assessment.scope);
cfg.hidden = new Set(Object.keys(table.layers));
study.update();
assert.equal(study.assess().confidence, 'Unrated');
assert.throws(() => exportReview(groups, cfg, table), /Show at least/);
console.log(
  'Garage verified the exact selection, compressed source, review labels, assembled export and 25 separate layers.',
  { parts: groups.length, triangles: all }
);
