// Exercise the real catalog changes without a WebView or a model render.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { modelLibrary } from '../app/installed-model.mjs';
import { pairId, configureBody } from '../app/engines/assembly.mjs';
import { detailedBody } from '../app/coach/profiles.mjs';
import { exteriorOptions } from '../app/coach/build.mjs';

const read = (name) => JSON.parse(readFileSync(join(process.argv[2], name), 'utf8'));
const fleet = JSON.parse(readFileSync(new URL('../packs/gm-3800.json', import.meta.url)));
const profile = JSON.parse(readFileSync(new URL('../packs/profiles/rv95.json', import.meta.url)));
for (const car of fleet.cars) {
  for (const variant of car.variants) {
    delete variant.host;
    delete variant.asset;
  }
}
const core = () => ({ desktopModel: pairId, fleet: structuredClone(fleet), geometry: {} });
const files = { 'stock.json': read('stock.json'), 'series.json': read('series.json') };
const requests = [];
let status = 'missing';
async function request(key, method = 'GET') {
  requests.push([key, method]);
  if (key === 'status') return new Response(status);
  if (key === 'install') {
    assert.equal(method, 'POST');
    status = 'ready';
    return new Response('ready');
  }
  return { json: async () => files[key] };
}
const info = core();
const library = modelLibrary(info, request);
assert.equal(await library.restore(), false);
assert.deepEqual(requests, [['status', 'GET']]);
const work = library.install();
assert.equal(library.state.busy, true);
assert.equal(await library.install(), false);
assert.equal(await work, true);
assert.equal(library.state.ready, true);
assert.equal(await library.install(), false);
assert.equal(requests.filter(([name]) => name === 'install').length, 1);
const reopened = core();
requests.length = 0;
assert.ok(await modelLibrary(reopened, request).restore());
assert.deepEqual(requests.map(([name]) => name), ['status', 'stock.json', 'series.json']);
assert.equal(reopened.geometry.stock, files['stock.json']);
assert.equal(reopened.geometry.series, files['series.json']);
const cars = reopened.fleet.cars;
const supported = [];
for (const car of cars) {
  for (const variant of car.variants) {
    assert.equal(variant.host, undefined);
    if (car.model !== 'Riviera' || !Object.values(variant.exterior?.bodies || {}).includes('rv95')) continue;
    const option = exteriorOptions(car, variant, { rv95: profile })[0];
    const detail = detailedBody(cars, car, variant, option);
    if (!detail) continue;
    const body = {};
    configureBody(body, reopened.geometry, car, variant, detail);
    assert.equal(body.frontPlate, true);
    supported.push([car.year, body.power?.engine || null]);
  }
}
assert.equal(supported.length, 9);
assert.deepEqual(supported.filter(([year]) => year === 1997).map(([, id]) => id).sort(), ['L36', 'L67']);
assert.ok(supported.every(([year, engine]) => year === 1997 || !engine));
for (const bad of [{ packId: 'wrong' }, { nativeSurfaces: null }, { referenceFrame: 'other-car' }]) {
  const subject = core();
  const damaged = modelLibrary(subject, async (key) =>
    key === 'series.json' ? { json: async () => ({ ...files[key], ...bad }) } : request(key)
  );
  assert.equal(await damaged.restore(), false);
  assert.ok(damaged.state.error);
  assert.deepEqual(subject.geometry, {});
  assert.ok(subject.fleet.cars.every((c) => c.variants.every((v) => !v.asset)));
}
console.log('Install, deferred activation, offline reopen, both engines, nine Riviera selections and errors passed.');
