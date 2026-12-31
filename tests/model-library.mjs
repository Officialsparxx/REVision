import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { vehicleIndex, filterVehicles } from '../app/fleet.mjs';
import { pairId } from '../app/engines/assembly.mjs';
import { assignedPackage, groupModels, modelIndex, matchingPackages } from '../app/model-library.mjs';

// Check the index for staged models (including LFS pointers), leaving locally
// downloaded packages alone. Source ZIPs have the manifest but no Git index.
const root = new URL('../', import.meta.url);
const files = existsSync(new URL('.git', root))
  ? execFileSync('git', ['ls-files', '--cached', '-z'], { cwd: root, encoding: 'utf8' }).split('\0')
  : readFileSync(new URL('tools/community-files.txt', root), 'utf8').split(/\r?\n/);
const payload = (name) =>
  /\.(?:zip|gz|tgz|7z|glb|gltf|obj|fbx|3ds|usdz|stl|stp|step|3mf|ply|blend\d*)$/i.test(name) ||
  /(?:^|\/)REVision-(?:Stock|Community|Private)\.html$/i.test(name);
assert.ok(payload('models/example/Stock.ZIP') && payload('vehicles/body/stock.gz'));
assert.ok(!payload('packs/model-downloads.json'));
const tracked = files.filter(payload);
assert.equal(tracked.length, 0, 'Keep built models in release assets. Check ' + tracked.join(', '));

const read = (file) => JSON.parse(readFileSync(new URL('../packs/' + file, import.meta.url)));
const profiles = Object.fromEntries(
  readdirSync(new URL('../packs/profiles/', import.meta.url))
    .filter((f) => f.endsWith('.json'))
    .map((f) => [f.slice(0, -5), read('profiles/' + f)])
);
const fleet = read('gm-3800.json');
const hosted = read('model-downloads.json');
const original = structuredClone(fleet);
const info = { desktopModel: pairId, modelDownloads: hosted, fleet, geometry: {} };
for (const car of fleet.cars) {
  for (const variant of car.variants) {
    delete variant.host;
    delete variant.asset;
  }
}
const rows = vehicleIndex(fleet.cars, profiles, fleet.units);
const fresh = modelIndex(info, rows);
const pack = fresh.packages.get(pairId);
assert.equal(pack.status, 'Available to install');
assert.equal(pack.rows.length, 2);
assert.equal(pack.item.bytes, read('desktop-model.json').bytes);
assert.deepEqual(pack.rows.map((r) => r.variant.engine).sort(), ['L36', 'L67']);
assert.ok(pack.rows.every((r) => r.car.year === 1997 && r.body === 'Coupe' && r.car.model === 'Riviera'));
assert.ok(pack.rows.every((r) => !fresh.models.get(r).local && fresh.models.get(r).priority === 0));
const rivieras = filterVehicles(rows, 'Riviera');
const [tile] = groupModels(rivieras, fresh.models, rivieras[0]);
assert.equal(tile.preferred.car.year, 1997);
assert.equal(tile.caption, '1997 · Available to install');
assert.equal(tile.years, '1995–1999');
assert.equal(tile.coverage, '2 trims · 7 other choices');
assert.equal(groupModels(pack.rows, fresh.models, pack.rows[1])[0].preferred, pack.rows[1]);
for (const query of ['97 Riviera', 'Riviera Base', 'Riviera Supercharged', 'L36', 'L67', '3800']) {
  const found = matchingPackages(fresh.packages, filterVehicles(rows, query));
  assert.deepEqual(
    found.filter((p) => p.id === pairId),
    [pack]
  );
  assert.equal(pack.rows.length, 2);
}
for (const q of ['95 Riviera', '99 Riviera', '97 Grand Prix', 'not-a-vehicle']) {
  assert.ok(!matchingPackages(fresh.packages, filterVehicles(rows, q)).includes(pack), q);
}

const { car, variant } = pack.rows[0];
assert.equal(assignedPackage(info, car, variant, 'Sedan'), null);
assert.equal(assignedPackage(info, car, { ...variant }, 'Coupe'), null);
assert.equal(assignedPackage(info, { ...car, record: {} }, variant, 'Coupe'), null);
assert.equal(assignedPackage(info, car, variant, '__proto__'), null);
const noRelease = modelIndex({ ...info, modelDownloads: {} }, rows);
assert.equal(noRelease.packages.size, 0);
assert.ok(pack.rows.every((r) => !noRelease.models.get(r).pack && !noRelease.models.get(r).local));
const missing = { car, variant, body: 'Sedan', refs: [] };
assert.equal(modelIndex(info, [missing]).models.get(missing).label, 'Catalog record');
const unassigned = { ...info, modelDownloads: { ...hosted, bogus: hosted[pairId] } };
assert.equal(modelIndex(unassigned, rows).packages.has('bogus'), false);
assert.equal(modelIndex(info, rows, { busy: true }).packages.get(pairId).status, 'Installing…');
assert.equal(modelIndex(info, rows, { error: 'missing' }).packages.get(pairId).status, 'Check installation');
const manual = { ...info, modelDownloads: { [pairId]: read('desktop-model.json') } };
assert.equal(modelIndex(manual, rows).packages.get(pairId).status, 'Install from ZIP');
const core = { ...info, desktopModel: null };
assert.equal(modelIndex(core, rows).packages.get(pairId).status, 'Download ZIP');
const present = { stock: { packId: pairId }, series: { packId: pairId } };
assert.equal(
  modelIndex({ ...core, geometry: present }, rows).packages.get(pairId).status,
  'Available offline'
);

// Metadata changes in place when a verified installation finishes. A reference
// shell for another year or a component study is never another model package.
const primary = pack.rows.find((r) => r.variant.engine === 'L67');
primary.variant.asset = 'riviera';
info.geometry.series = { packId: pairId };
const installed = modelIndex(info, rows, { ready: true });
assert.equal(installed.packages.get(pairId).status, 'Installed on this PC');
assert.equal(groupModels(rivieras, installed.models)[0].coverage, '2 trims · 7 references');
for (const item of pack.rows) {
  const view = installed.models.get(item);
  assert.equal(view.local, true);
  assert.equal(view.label, 'Stock reconstruction');
}
const reference = filterVehicles(rows, '95 Riviera')[0];
assert.equal(installed.models.get(reference).label, '1997 exterior reference');
assert.equal(installed.models.get(reference).pack, undefined);
assert.equal(installed.models.get(reference).priority, 1);
const editions = filterVehicles(rows, 'Silver Arrow');
assert.equal(editions.length, 1);
assert.equal(editions[0].car.year, 1999);
assert.equal(editions[0].variant.trim, 'Silver Arrow');
assert.equal(installed.models.get(editions[0]).label, '1997 exterior reference');
assert.equal(installed.models.get(editions[0]).pack, undefined);
assert.equal(groupModels(filterVehicles(rows, '99 Riviera'), installed.models)[0].preferred, editions[0]);
const offlineRows = vehicleIndex(original.cars, profiles, original.units);
const viewer = { ...manual, desktopModel: null, fleet: original };
const offline = modelIndex(viewer, offlineRows);
assert.equal(offline.packages.get(pairId).status, 'Included offline');
const cradles = offlineRows.filter((r) => offline.models.get(r).cradle);
assert.ok(cradles.length > 0);
assert.ok(cradles.every((r) => offline.models.get(r).label === 'Front cradle only'));
assert.ok(cradles.every((r) => !offline.models.get(r).pack));
const studies = offlineRows.filter((r) => offline.models.get(r).local || offline.models.get(r).pack);
const groups = groupModels(studies, offline.models);
assert.equal(groups.filter((g) => g.preferred.car.model === 'Grand Prix').length, 2);
assert.equal(groups.filter((g) => g.preferred.car.model === 'Riviera').length, 1);
// A local study for several cars is listed for exactly these cars, without a package of its own.
const target = (year) => ({
  make: 'Buick',
  model: 'Regal',
  year,
  origin: 'US',
  trim: 'GS',
  body: 'Sedan',
  engine: 'L67',
  transmission: '4T65-E HD',
  profile: 'reg97',
  tire: '225/60R16',
});
const applications = [1997, 1998].map((year) => ({ vehicle: String(year), target: target(year) }));
const local = modelIndex({ ...viewer, geometry: { review: { applications } } }, offlineRows);
const reviewed = offlineRows.filter((r) => local.models.get(r).review);
assert.deepEqual(
  reviewed.map((r) => [r.car.year, r.variant.trim]),
  [
    [1997, 'GS'],
    [1998, 'GS'],
  ]
);
for (const row of reviewed) {
  const { label, local: here, pack: own, priority } = local.models.get(row);
  assert.deepEqual([label, here, own, priority], ['Exterior study', true, undefined, 2]);
}
const [regal] = groupModels(filterVehicles(offlineRows, 'Regal'), local.models).filter((g) =>
  reviewed.includes(g.preferred)
);
assert.equal(regal.caption, '1997–1998 GS · Exterior study');
assert.ok(offlineRows.every((r) => !offline.models.get(r).review));
console.log(
  'Model library verified across',
  rows.length,
  'configurations, including shared packages and references.'
);
