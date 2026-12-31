// One local exterior for several catalog cars.
// node tests/shared-exterior.mjs [folder with study.json and study.gz]
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { gunzipSync } from 'node:zlib';
import { availability, garageMode, reviewTarget } from '../app/coach/availability.mjs';
import { profileUses } from '../app/coach/profiles.mjs';

const pack = (name) => JSON.parse(readFileSync(new URL('../packs/' + name + '.json', import.meta.url)));
const { cars, sources } = pack('gm-3800');
const spec = pack('profiles/reg97');
const target = (year, trim = 'GS') => ({
  make: 'Buick',
  model: 'Regal',
  year,
  origin: 'US',
  trim,
  body: 'Sedan',
  engine: 'L67',
  transmission: '4T65-E HD',
  profile: 'reg97',
  tire: '225/60R16',
});
const offered = (table) =>
  profileUses(cars, 'reg97')
    .map(({ car, variant, body }) => {
      const view = availability(cars, car, variant, { id: 'reg97', body, spec }, table);
      if (view.review) assert.equal(garageMode(view, 'model'), 'model');
      return view.review && { car, variant, review: view.review };
    })
    .filter(Boolean);
const names = (rows) => rows.map(({ car, variant }) => car.year + ' ' + variant.trim);

// Each car gets its own record. The shared body and its list stay the same.
const table = {
  vehicle: 'Both',
  layers: { hood: 'Hood' },
  applications: [
    { vehicle: 'First', target: target(1997), reference: { label: 'A' } },
    { vehicle: 'Second', target: target(1998), reference: { label: 'B' } },
  ],
};
const before = structuredClone(table);
const rows = offered(table);
assert.deepEqual(names(rows), ['1997 GS', '1998 GS']);
assert.deepEqual(
  rows.map((r) => [r.review.vehicle, r.review.reference.label]),
  [
    ['First', 'A'],
    ['Second', 'B'],
  ]
);
assert.ok(rows.every((r) => r.review.layers === table.layers && !r.review.applications));
assert.deepEqual(table, before);
assert.deepEqual([reviewTarget(cars, table).car.year, reviewTarget(cars, table).variant.trim], [1997, 'GS']);
// A repeated or unknown application must not pick a car by itself.
const twice = { ...table, applications: [table.applications[0], table.applications[0]] };
assert.equal(reviewTarget(cars, twice), null);
assert.equal(offered(twice).length, 0);
const unknown = { ...table, applications: [table.applications[0], { target: target(1998, 'LS') }] };
assert.deepEqual(names(offered(unknown)), ['1997 GS']);
console.log('One body offered for exactly', names(rows).join(' and '));

if (process.argv[2]) await study(process.argv[2]);

// Open a finished study with the same code as the page and compare every exported point.
async function study(folder) {
  const { makeAssetStore } = await import('../app/library.mjs');
  const { exportReview, isolateReview, reviewConfig, reviewFrame, reviewModel } =
    await import('../app/coach/exterior-review.mjs');
  const { readNative } = await import('../app/native-geometry.mjs');
  const info = JSON.parse(readFileSync(join(folder, 'study.json')));
  const packed = readFileSync(join(folder, 'study.gz'));
  assert.equal(createHash('sha256').update(packed).digest('hex'), info.geometrySha256);
  const raw = gunzipSync(packed);
  assert.equal(raw.length, info.bytes);
  const buffer = raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength);
  const all = offered(info);
  assert.equal(all.length, info.applications?.length ?? 1);

  const want = new Map();
  let offset = 0;
  for (const row of info.entries) {
    const got = readNative(buffer, offset, row);
    offset = got.end;
    if (!want.has(row.group)) want.set(row.group, []);
    want.get(row.group).push(got.points);
  }
  const lib = makeAssetStore();
  lib.floor = {};
  lib.read(info, buffer);
  const groups = [...lib.families.values()];
  const faces = groups.flatMap((g) => g.children).reduce((n, m) => n + m.geometry.getIndex().count / 3, 0);
  for (const { car, review } of all) {
    const cfg = reviewConfig();
    const model = reviewModel(lib, cfg, review);
    model.update();
    assert.equal(reviewFrame(review).l, info.nominalMM.length);
    assert.equal(model.assess().confidence, 'Low');
    for (const key of model.assess().sources) assert.ok(sources[key] || info.extraSources?.[key], key);
    let sum = 0;
    for (const layer of Object.keys(info.layers)) {
      isolateReview(cfg, review, layer);
      cfg.spread = 73;
      model.update();
      const b = Buffer.from(await exportReview(groups, cfg, review).arrayBuffer());
      const end = 20 + b.readUInt32LE(12);
      const doc = JSON.parse(b.toString('utf8', 20, end));
      assert.ok(doc.asset.extras.title.startsWith(review.vehicle));
      for (const mesh of doc.meshes) {
        const [key] = [...want.keys()].filter((k) => k.split('|')[1] === mesh.name);
        for (const [i, p] of mesh.primitives.entries()) {
          const view = doc.bufferViews[doc.accessors[p.attributes.POSITION].bufferView];
          const got = new Float32Array(
            b.buffer,
            b.byteOffset + end + 8 + (view.byteOffset || 0),
            view.byteLength / 4
          );
          const exact = want.get(key)[i];
          assert.equal(got.length, exact.length);
          assert.ok(
            got.every((v, k) => v === Math.fround(exact[k] * 0.001)),
            mesh.name + ' moved'
          );
        }
      }
      sum += doc.asset.extras.triangles;
    }
    assert.equal(sum, faces);
    console.log(
      car.year,
      review.vehicle,
      '·',
      review.reference.label,
      '·',
      Object.keys(info.layers).length,
      'layers and',
      faces,
      'triangles exported in place'
    );
  }
}
