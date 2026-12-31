// node tests/malibu.mjs <export-directory> <built-review.html>
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { availability, garageMode, reviewTarget } from '../app/coach/availability.mjs';
import {
  exportReview,
  finishes,
  isolateReview,
  reviewConfig,
  reviewModel,
} from '../app/coach/exterior-review.mjs';
import { makeAssetStore } from '../app/library.mjs';
import { decode, digest } from '../vehicles/mal14/display.mjs';

const root = process.argv[2];
function unpack(html) {
  function block(id) {
    const token = 'id="' + id + '">';
    const i = html.indexOf(token);
    assert.ok(i >= 0 && i === html.lastIndexOf(token));
    return html.slice(i + token.length, html.indexOf('</script>', i));
  }
  return { data: JSON.parse(block('content')), bytes: Buffer.from(block('data-review'), 'base64') };
}
const { data, bytes } = unpack(readFileSync(process.argv[3], 'utf8'));
const {
  geometry: { review: table },
  fleet: { cars, sources },
  profiles,
} = data;
const { localCatalog, ...master } = JSON.parse(readFileSync(join(root, 'Malibu-2014.json')));
assert.ok(bytes.equals(readFileSync(join(root, 'Malibu-2014.gz'))));
assert.deepEqual(master, table);
const lib = decode(table, bytes);
const { car, variant: base } = reviewTarget(cars, table);
assert.equal(base.trim, 'LS · 1LS');
assert.deepEqual(car.variants, localCatalog.car.variants);
assert.equal(car.variants.length, 10);
const profile = profiles[localCatalog.id];
assert.deepEqual(profile, localCatalog.profile);
assert.ok(profile.diagramOnly);
assert.equal(reviewTarget([...cars, car], table), null);
const repeated = { ...table, applications: table.applications.concat(table.applications[0]) };
assert.equal(reviewTarget(cars, repeated), null);
const all = [...lib.families.values()];
const layers = Object.keys(table.layers);
assert.equal(layers.length, 51);
assert.equal(table.cabinLayers.length,21);
assert.ok(table.cabinLayers.every((layer) => layers.includes(layer)));
const entries = new Map();
for (const row of table.entries) {
  if (!entries.has(row.group)) entries.set(row.group, []);
  entries.get(row.group).push(row);
}
assert.equal(entries.size, all.length);

function readGlb(buf) {
  assert.equal(buf.readUInt32LE(), 0x46546c67);
  assert.equal(buf.readUInt32LE(4), 2);
  assert.equal(buf.readUInt32LE(8), buf.length);
  const end = 20 + buf.readUInt32LE(12);
  const doc = JSON.parse(buf.toString('utf8', 20, end));
  function array(i) {
    const a = doc.accessors[i],
      v = doc.bufferViews[a.bufferView];
    const ctor = { 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }[a.componentType];
    const offset = buf.byteOffset + end + 8 + (v.byteOffset || 0) + (a.byteOffset || 0);
    const n = a.count * { VEC3: 3, SCALAR: 1 }[a.type];
    assert.equal(n * ctor.BYTES_PER_ELEMENT, v.byteLength);
    return new ctor(buf.buffer, offset, n);
  }
  return { doc, array };
}
const visible = (row, app) =>
  row.finishes?.[app.equipment[row.slot]] || (row.choice === app.equipment[row.slot] ? row.mat : null);
function compare(buf, review, expected, layer, cfg) {
  const { doc, array } = readGlb(buf);
  const extras = doc.asset.extras;
  assert.equal(extras.units, 'metre');
  assert.equal(extras.pose, 'Assembled');
  assert.equal(extras.origin, table.origin);
  assert.equal(extras.assessment.confidence, 'Low');
  assert.equal(extras.assessment.accuracy, layer ? 'Estimated' : 'Visual study');
  assert.equal(extras.assessment.scope, layer ? table.layers[layer] : review.assessment.scope);
  assert.deepEqual(extras.application, review.target);
  assert.deepEqual(extras.equipment, review.equipment);
  assert.equal(extras.revision, table.revision);
  assert.equal(extras.layers.length, layer ? 1 : layers.length);
  assert.ok(doc.nodes.every((n) => !n.matrix && !n.translation && !n.rotation && !n.scale));
  assert.deepEqual(
    doc.nodes.filter((n) => n.mesh !== undefined).map((n) => n.extras.key),
    expected.map((g) => g.name)
  );
  let triangles = 0;
  for (const [i, g] of expected.entries()) {
    const m = doc.meshes[i];
    assert.equal(m.name, g.userData.motion);
    assert.equal(m.primitives.length, g.children.length);
    for (const [j, p] of m.primitives.entries()) {
      const row = entries.get(g.name)[j];
      const mesh = g.children[j];
      const geo = mesh.geometry;
      const mat = doc.materials[p.material];
      const key = visible(row, review);
      assert.equal(p.extras.sourceEncoding, 'native-f64-v1');
      assert.equal(mat.name, key);
      const [color, metal, rough, opacity] = table.palette[key];
      const [rgb, metallic, roughness] =
        key === 'review.pearl' ? finishes(review)[cfg.paint].slice(2) : [color, metal, rough];
      assert.deepEqual(mat.pbrMetallicRoughness, {
        baseColorFactor: [...rgb, opacity],
        metallicFactor: metallic,
        roughnessFactor: roughness,
      });
      // decode() has already compared these buffers with the exact native
      // coordinate hashes and the triangulation of every original polygon.
      const position = array(p.attributes.POSITION),
        index = array(p.indices);
      assert.equal(digest(position), digest(geo.getAttribute('position').array));
      const source = geo.getIndex().array;
      assert.equal(index.length, row.t * 3);
      if (index.constructor === source.constructor) assert.equal(digest(index), digest(source));
      else assert.ok(index.every((v, k) => v === source[k]));
      triangles += index.length / 3;
    }
  }
  assert.equal(triangles, extras.triangles);
  return triangles;
}

for (const [index, variant] of car.variants.entries()) {
  const app = table.applications[index];
  const option = { id: localCatalog.id, body: variant.body, spec: profile, wheel: variant.exterior.wheel };
  const status = availability(cars, car, variant, option, table);
  const review = status.review;
  assert.equal(review.code, app.code);
  const colors = finishes(review);
  assert.equal(colors.length, [6, 6, 7, 9, 9, 8, 8, 6, 7, 8][index]);
  assert.deepEqual(colors[0].slice(2), table.palette['review.pearl'].slice(0, 3));
  assert.equal(
    colors.some(([s]) => s.startsWith('Summit White')),
    !variant.trim.startsWith('LTZ')
  );
  assert.equal(
    colors.some(([s]) => s.startsWith('Crystal Red Tintcoat')),
    [3, 4, 5, 6, 9].includes(index)
  );
  assert.equal(review.target.trim, variant.trim);
  assert.equal(garageMode(status, 'study'), 'study');
  assert.equal(garageMode(status, 'placeholder'), 'model');
  assert.ok(!status.placeholder);
  for (const override of [{ code: 'error' }, { pcd: 115 }, { face: 'unknown' }]) {
    const stale = availability(
      cars,
      car,
      variant,
      { ...option, wheel: { ...option.wheel, ...override } },
      table
    );
    assert.ok(!stale.review && !stale.placeholder);
    assert.equal(garageMode(stale, 'placeholder'), 'dimensions');
  }
  for (const [k, v] of Object.entries({
    make: 'Other',
    year: 2013,
    origin: 'Canada',
    body: 'Coupe',
    trim: 'Unknown',
    engine: 'L67',
    transmission: 'Unknown',
    face: 'Other',
    tire: 'Other',
    pcd: 115,
    profile: 'other',
  })) {
    assert.equal(reviewTarget(cars, { ...app, target: { ...app.target, [k]: v } }), null);
  }
  assert.equal(reviewTarget(cars, { ...app, equipment: { ...app.equipment, roof: 'unknown' } }), null);
  const cfg = reviewConfig();
  assert.throws(() => reviewModel(makeAssetStore(), cfg, review), /completely/);
  assert.throws(() => reviewModel(lib, cfg, { ...review, selectedRows: 0 }), /completely/);
  const model = reviewModel(lib, cfg, review);
  assert.equal(model.reviewLabel,'Body and cabin study');
  assert.deepEqual(model.poses,table.cabinViews);
  for (const view of Object.values(model.poses)){
    assert.ok(view.label && view.width>0 && view.height>0);
    assert.ok(view.eye.concat(view.target).every(Number.isFinite));
  }
  model.update();
  const active = all.filter((g) => visible(entries.get(g.name)[0], app));
  const names = (groups) => groups.map((g) => g.name);
  assert.deepEqual(names(all.filter((g) => g.visible)), names(active));
  assert.ok(lib.floor.visible);
  assert.ok(model.focusBounds('hoodDetail') && model.focusBounds('trunkDetail'));
  for (const k of model.assess().sources) assert.ok(sources[k], k);
  assert.throws(() => isolateReview(cfg, review, 'unknown'), /Unknown/);
  async function check(layer) {
    isolateReview(cfg, review, layer || 'all');
    cfg.spread = 71;
    model.update();
    assert.ok(model.lock() && !lib.floor.visible);
    const shown = layer ? active.filter((g) => g.userData.piece === layer) : active;
    assert.deepEqual(names(all.filter((g) => g.visible)), names(shown));
    if (layer) assert.equal(model.assess().basis, review.layerNotes[layer]);
    const blob = exportReview(lib.families.values(), cfg, review);
    const buf = Buffer.from(await blob.arrayBuffer());
    const size = compare(buf, review, shown, layer, cfg);
    if (!layer) {
      const original = readFileSync(join(root, 'GLB', 'Malibu-2014-' + app.code + '-Visual-Study.glb'));
      assert.equal(digest(original), digest(buf));
    }
    model.assembled();
    assert.ok(lib.floor.visible);
    assert.equal(model.assess(true).accuracy, 'Visual study');
    assert.deepEqual(names(all.filter((g) => g.visible)), names(active));
    assert.ok(active.every((g) => g.position.x === 0));
    model.update();
    assert.deepEqual(names(all.filter((g) => g.visible)), names(shown));
    return size;
  }
  assert.equal(await check(null), review.selectedFaces);
  cfg.paint = colors.length - 1;
  let sum = 0;
  for (const layer of layers) sum += await check(layer);
  assert.equal(sum, review.selectedFaces);
  cfg.hidden = new Set(layers);
  model.update();
  assert.equal(model.assess().confidence, 'Unrated');
  assert.throws(() => exportReview(all, cfg, review), /Show at least/);
  console.log(
    app.code,
    active.length,
    'parts,',
    sum,
    'triangles,',
    layers.length,
    'isolated layers, paint, separation and restore OK.'
  );
}
