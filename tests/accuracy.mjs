import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { gunzipSync } from 'node:zlib';
import { BoxGeometry, Group, Mesh } from 'three';
import {
  bodyAccuracy,
  diagramAccuracy,
  engineAccuracy,
  exportRating,
  hardwareAccuracy,
  rivieraScale,
  summary,
  unrated,
  viewAccuracy,
} from '../app/accuracy.mjs';
import { makeAssetStore } from '../app/library.mjs';
import { availableLayers, isolateBody } from '../app/coach/detail-parts.mjs';

const fleet = JSON.parse(readFileSync(new URL('../packs/gm-3800.json', import.meta.url)));
const car = fleet.cars.find((c) => c.make === 'Buick' && c.model === 'Riviera' && c.year === 1997);
const families = new Map();
for (const [id, x, z] of [
  ['FL', 793.75, 1445.26],
  ['FR', -793.75, 1445.26],
  ['RL', 795.02, -1445.26],
  ['RR', -795.02, -1445.26],
]) {
  const group = new Group();
  const tire = new Mesh(new BoxGeometry(0.225, 0.65, 0.67).translate(x / 1000, 0, z / 1000));
  tire.material.name = 'tire';
  group.position.z = id === 'FL' ? 0.5 : 0;
  group.add(tire);
  families.set('stock.rolling|' + id + '|other', group);
}

function checkScale(groups) {
  const scale = rivieraScale(groups, car);
  assert.equal(scale.matched, true);
  assert.deepEqual(
    scale.checks.map((c) => c.reading),
    ['113.8 in', '62.5 in', '62.6 in']
  );
  assert.deepEqual(scale.heights, [55.2, 54.6]);
  return scale;
}
const scale = checkScale(families);
for (const other of [
  { year: 1996 },
  { model: 'Other' },
  { origin: 'CA' },
  { record: {} },
  { dimensionSets: [] },
]) {
  assert.equal(rivieraScale(families, { ...car, ...other }), null);
}
const conflict = structuredClone(car);
conflict.dimensionSets.find((t) => t.source === 'rv97sales').values.frontTrack += 1;
assert.equal(rivieraScale(families, conflict), null);

const cfg = { style: 'stock', hidden: new Set(), groups: ['mounts', 'frontMounts', 'fuelDoor'] };
const rate = (shared = false, dimensions = scale) =>
  bodyAccuracy(cfg, shared, availableLayers(cfg, shared), dimensions);
assert.equal(rate().accuracy, 'Scale checked');
assert.equal(rate().confidence, 'Moderate');
assert.match(rate(true).basis, /Supercharged/);
assert.equal(rate(true, null).confidence, 'Low');
assert.equal(rate(false, null).checks.length, 0);
for (const key of rate().sources) assert.ok(fleet.sources[key]);
const front = families.get('stock.rolling|FR|other').children[0];
front.geometry.translate(0, 0, 0.01);
const wrong = rivieraScale(families, car);
assert.equal(wrong.matched, false);
assert.equal(wrong.checks[0].match, false);
assert.equal(wrong.checks[1].match, true);
assert.equal(rate(false, wrong).confidence, 'Low');
assert.equal(rate(false, wrong).accuracy, 'Mismatch');
front.material.name = 'other';
assert.equal(rivieraScale(families, car), null);
for (const id of ['inside', 'frontMounts', 'lid', 'rolling']) {
  isolateBody(cfg, false, id);
  const result = rate();
  assert.equal(result.checks.length, 0);
  assert.equal(result.confidence, ['lid', 'rolling'].includes(id) ? 'Moderate' : 'Low');
  assert.equal(exportRating(result).scope, result.scope);
}
isolateBody(cfg, false, 'all');
cfg.hidden.add('rolling');
assert.equal(rate().checks.length, 0);
cfg.hidden = new Set(Object.keys(availableLayers(cfg, false)));
assert.equal(rate(), unrated);
cfg.style = 'wide';
assert.equal(rate().confidence, 'Low');
{
  // A person's own cabin part never inherits the rating of the car around it.
  const own = { ...cfg, style: 'stock', hidden: new Set() };
  const rateOwn = () => bodyAccuracy(own, false, availableLayers(own, false), scale, true);
  assert.equal(rateOwn().accuracy, 'Scale checked');
  assert.match(rateOwn().limits, /Local cabin parts have no rating/);
  assert.doesNotMatch(bodyAccuracy(own, false, availableLayers(own, false), scale).limits, /Local cabin/);
  isolateBody(own, false, 'inside');
  assert.equal(rateOwn().confidence, 'Unrated');
  assert.equal(bodyAccuracy(own, false, availableLayers(own, false), scale).confidence, 'Low');
}

for (const id of ['exterior', 'combinations', 'grand-prix', 'bench']) {
  const result = viewAccuracy(id);
  assert.equal(result.confidence, 'Low');
  assert.match(summary(result), /Accuracy.*Confidence/);
}
for (const id of ['layout', 'future', 'constructor', '__proto__'])
  assert.equal(viewAccuracy(id).confidence, 'Unrated');
assert.equal(diagramAccuracy({}).confidence, 'Unrated');
assert.equal(diagramAccuracy(car.dimensionSets[0], true).confidence, 'Moderate');
const part = { kind: 'screw' },
  cad = { valid: true, solids: 1, maxErrorMm: 0.000001 };
assert.equal(hardwareAccuracy(part, cad, 'single').confidence, 'High');
for (const change of [{ valid: false }, { solids: 2 }, { maxErrorMm: null }, { maxErrorMm: 0.01 }])
  assert.equal(hardwareAccuracy(part, { ...cad, ...change }, 'single'), unrated);
assert.equal(hardwareAccuracy({ kind: 'future' }, cad, 'single'), unrated);
for (const kind of ['wheelNut', 'wheelStud'])
  assert.equal(hardwareAccuracy({ kind }, cad, 'single').confidence, 'Low');
for (const mode of ['stack', 'explode']) assert.equal(hardwareAccuracy(part, cad, mode).confidence, 'Low');
const engine = { power: { meta: { routes: { hose: {} } } }, visible: new Set(['hose']) };
assert.match(engineAccuracy(engine).scope, /route/);
assert.equal(engineAccuracy(engine, true).confidence, 'Unrated');
engine.visible.add('block');
assert.equal(engineAccuracy(engine).confidence, 'Low');
engine.power.comparison = {};
assert.equal(engineAccuracy(engine).accuracy, 'Concept');

// Optional test on a full stock pack, using the same decoded geometry as Garage.
if (process.argv[2]) {
  const store = makeAssetStore();
  const table = JSON.parse(readFileSync(join(process.argv[2], 'stock.json')));
  const bytes = gunzipSync(readFileSync(join(process.argv[2], 'stock.gz')));
  store.read(table, bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength));
  checkScale(store.families);
}
console.log('Accuracy scopes, drawing references, axle checks and conservative fallbacks passed.');
