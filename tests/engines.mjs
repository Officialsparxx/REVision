import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { gunzipSync } from 'node:zlib';
import { Group, Vector3 } from 'three';
import { makeAssetStore } from '../app/library.mjs';
import {
  pairId,
  cutId,
  validateSeries,
  installedEngine,
  selectPower,
  bodyResources,
  bodyStyles,
  configureBody,
} from '../app/engines/assembly.mjs';
import { initialStudy, inspect, changeEngine, referenceFile, findParts } from '../app/engines/inspection.mjs';
import { engineScene, exportEngine } from '../app/engines/scene.mjs';
import { transmissionInfo, transmissionLabel } from '../app/engines/driveline.mjs';
import { showBody, availableLayers, isolateBody, detailLayer } from '../app/coach/detail-parts.mjs';
import { poseBody } from '../app/coach/detail-motion.mjs';
import { exportBody } from '../app/coach/detail-export.mjs';

const read = (p) => JSON.parse(readFileSync(p));
const fleet = read(new URL('../packs/gm-3800.json', import.meta.url)).cars;
const riv = fleet.find((c) => c.year === 1997 && c.model === 'Riviera');
const sc = riv.variants.find((v) => v.engine === 'L67');
const na = riv.variants.find((v) => v.engine === 'L36');
assert.equal(installedEngine(riv, na), 'L36');
assert.equal(installedEngine(riv, sc), 'L67');
assert.equal(installedEngine(riv, { ...sc }), null);
assert.equal(installedEngine({ ...riv, record: {} }, na), null);
assert.equal(fleet.flatMap((c) => c.variants.filter((v) => installedEngine(c, v))).length, 2);

const part = (name, engine = 'both', system = 'longblock', layer = 'engine', use = 'engine') => ({
  name,
  engine,
  system,
  layer,
  use,
  offset: [17, 9, -5],
  summary: 'Fixture',
  scope: 'estimate',
  refs: ['demo'],
});
const components = {
  block: part('Block'),
  case: part('Case', 'L67', 'gearbox', 'transmission', 'transmission'),
  natural: part('Intake', 'L36', 'induction'),
  vehicle: part('Vehicle', 'both', 'vehicle', 'baySystems', 'host'),
  hose: { ...part('Bypass', 'both', 'cooling'), scope: 'route' },
  shield: part('Cover', 'L36', 'induction', 'cover'),
  m90: part('Blower', 'L67', 'induction'),
  ...Object.fromEntries(
    ['38', '34', '28'].map((code) => [
      'sc' + code,
      { ...part('Pulley ' + code, 'L67', 'drive'), only: 'pulley' + code },
    ])
  ),
};
const stock = { packId: pairId, requires: ['series'], entries: [] };
const buildEntries = (parts) =>
  Object.entries(parts).map(([name, p]) => ({ group: ['s2.' + p.engine, p.use, name].join('|') }));
const meta = {
  schema: 1,
  packId: pairId,
  referenceFrame: 'riviera-1997-xyz-mm',
  components,
  entries: buildEntries(components),
  sources: { demo: { url: 'https://example.org', label: 'Fixture' } },
  routes: {
    hose: {
      ends: ['a', 'b'],
      nodes: [
        [0, 0, 0],
        [2, 0, 0],
      ],
      curve: [
        [0, 0, 0],
        [2, 0, 0],
      ],
      lengthMM: 2,
      odMM: 1,
      role: 'hose',
    },
  },
  ports: {
    a: { part: 'block', name: 'Plug', kind: 'connection', xyz: [0, 0, 0] },
    b: { part: '', name: 'End', kind: 'boundary', xyz: [2, 0, 0] },
  },
  checks: { pulley: { 38: { inches: 3.8 }, 34: { inches: 3.4 }, 28: { inches: 2.8 } } },
};
validateSeries({ stock, series: meta });
validateSeries({ stock: { entries: [{ group: 'all|body|engine' }] } });
for (const pair of [
  { stock },
  { series: meta },
  { stock: {}, series: meta },
  { stock: { ...stock, entries: [{ group: 'all|body|cover' }] }, series: meta },
  { stock: { ...stock, requires: ['series', 'private'] }, series: meta },
  ...[
    { packId: 'wrong' },
    { schema: 2 },
    { referenceFrame: 'other' },
    { entries: meta.entries.slice(1) },
    { ports: { ...meta.ports, a: { ...meta.ports.a, xyz: [1, 0, 0] } } },
    { sources: {} },
    { ports: { ...meta.ports, a: { ...meta.ports.a, part: 'case' } } },
  ].map((change) => ({ stock, series: { ...meta, ...change } })),
])
  assert.throws(() => validateSeries(pair));

assert.throws(() => selectPower(meta, 'L26'));
assert.throws(() => selectPower(meta, 'L36', { pulley: '28' }));
const state = initialStudy(),
  cfg = { style: 'stock', hidden: new Set() };
assert.deepEqual([...inspect(meta, state).visible], ['block', 'hose', 'm90', 'sc38']);
state.pulley = '28';
state.bay = true;
state.part = 'hose';
state.focus = 'linked';
let view = inspect(meta, state);
assert.deepEqual(view.neighbors, ['block']);
assert.deepEqual([...view.visible], ['hose', 'block']);
assert.ok(view.power.ids.has('case') && view.power.ids.has('sc28') && !view.power.ids.has('sc38'));
assert.deepEqual(findParts(meta, view.pool, 'plug'), ['hose']);
const ref = referenceFile(view.power, view.visible);
assert.deepEqual(Object.keys(ref.routes), ['hose']);
assert.deepEqual(Object.keys(ref.ports), ['a', 'b']);
assert.throws(() => referenceFile(view.power, ['natural']));
state.system = 'gearbox';
changeEngine(state, 'L36');
view = inspect(meta, state);
assert.equal(state.system, 'all');
assert.equal(state.pulley, '38');
assert.ok(view.visible.has('natural') && !view.visible.has('case'));
configureBody(cfg, { stock, series: meta }, riv, na, { shared: true });
assert.deepEqual(bodyResources(cfg), ['stock', 'series']);
assert.ok(availableLayers(cfg, true).engine);
configureBody(cfg, { stock, series: meta }, { ...riv, year: 1995 }, na, { shared: true });
assert.deepEqual(bodyResources(cfg), ['stock']);
assert.ok(!availableLayers(cfg, true).engine);
assert.ok(!showBody({ zone: 's2.both', motion: 'engine', piece: 'block' }, cfg, true));
configureBody(cfg, { stock: {} }, riv, sc, { shared: false });
assert.ok(showBody({ zone: 'all', motion: 'body', piece: 'engine' }, cfg, false));
assert.equal(cfg.frontPlate, undefined);
for (const variant of [sc, na]) {
  const shared = variant === na;
  const geometry = { stock: { ...stock, frontPlate: 'riviera-script-1' }, series: meta };
  const body = { style: 'stock', hidden: new Set(), spread: 0 };
  const [plate, nose] = ['plate', 'frontskin'].map((piece) => {
    const group = new Group();
    group.userData = { zone: 'stock.nose', motion: 'body', piece };
    return group;
  });
  const update = () => {
    configureBody(body, geometry, riv, variant, { shared });
    poseBody([plate, nose], geometry.stock, body, shared);
  };
  update();
  assert.ok(plate.visible && nose.visible && availableLayers(body, shared).plate);
  body.spread = 80;
  update();
  assert.ok(nose.position.z > 0 && plate.position.equals(nose.position));
  isolateBody(body, shared, 'plate');
  update();
  assert.ok(plate.visible && !nose.visible && plate.position.length() === 0);
  isolateBody(body, shared, 'all');
  for (const style of ['cut', 'wide']) {
    body.style = style;
    update();
    assert.ok(!plate.visible && !availableLayers(body, shared).plate);
  }
  body.style = 'stock';
  update();
  assert.ok(plate.visible);
  body.frontPlate = false;
  update();
  assert.ok(nose.visible && !plate.visible && !availableLayers(body, shared).plate);
  configureBody(body, geometry, { ...riv, year: 1993 }, variant, { shared: true });
  assert.equal(body.frontPlate, undefined);
  update();
  assert.ok(plate.visible);
  configureBody(body, geometry, riv, variant, null);
  assert.equal(body.frontPlate, undefined);
  const options = (data) => bodyStyles(body, data).map(([id]) => id);
  assert.deepEqual(options(geometry), ['stock']);
  const cut = { packId: cutId, basePackId: pairId };
  const preview = { ...geometry, cut };
  const local = { ...geometry, mod: {} };
  const select = (data) => configureBody(body, data, riv, variant, { shared });
  select(preview);
  assert.deepEqual(options(preview), ['stock', 'cut']);
  assert.deepEqual(bodyResources(body), ['stock', 'series']);
  body.style = 'cut';
  body.spoiler = true;
  select(preview);
  assert.deepEqual(bodyResources(body), ['stock', 'cut', 'series']);
  assert.ok(!availableLayers(body, shared).lip && !showBody(plate.userData, body, shared));
  assert.throws(() => select({ ...local, cut }), /separate Cut/);
  assert.throws(() => select({ ...preview, cut: { ...cut, basePackId: 'other' } }), /matching/);
  configureBody(body, preview, { ...riv, year: 1996 }, variant, { shared: true });
  assert.equal(body.style, 'stock');
  assert.deepEqual(options(preview), ['stock']);
  body.style = 'wide';
  select(local);
  assert.deepEqual(options(local), ['stock', 'cut', 'wide']);
  assert.deepEqual(bodyResources(body), ['stock', 'mod', 'series']);
  assert.ok(availableLayers(body, shared).lip);
}
console.log('Series II revisions, trim, equipment, scope, part search and route boundaries passed.');

const header = async (blob) => {
  const v = await blob.slice(0, 20).arrayBuffer();
  const size = new DataView(v).getUint32(12, true);
  return JSON.parse(await blob.slice(20, 20 + size).text());
};

async function checkPacked(directory, stockOnly) {
  const lib = makeAssetStore();
  lib.floor = new Group();
  function load(key) {
    const table = read(join(directory, key + '.json'));
    const bytes = gunzipSync(readFileSync(join(directory, key + '.gz')));
    lib.read(table, bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength));
    return table;
  }
  const stock = load('stock'),
    series = load('series'),
    geometry = { stock, series };
  if (!stockOnly) load('mod');
  validateSeries(geometry);
  if (series.transmissions) {
    const tx = series.transmissions;
    const parts = series.components;
    for (const bad of [
      { transmissions: null },
      { transmissions: undefined },
      { transmissions: { L67: tx.L67, L36: tx.L67 } },
      { components: { ...parts, cvRightL36: { ...parts.cvRightL36, splines: 39 } } },
      { components: { ...parts, extensionL67: { ...parts.extensionL67, housing: '8651908' } } },
      { components: { ...parts, chainL67: { ...parts.chainL67, toothPair: [35, 35] } } },
      { components: { ...parts, reluctorL36: { ...parts.reluctorL36, toothCount: 31 } } },
    ])
      assert.throws(() => validateSeries({ stock, series: { ...series, ...bad } }));
    assert.throws(() =>
      validateSeries({
        stock: { ...stock, entries: [...stock.entries, { group: 'all|body|axles' }] },
        series,
      })
    );
  }
  const groups = [...lib.families.values()];
  const seriesGroups = groups.filter((g) => g.userData.zone.startsWith('s2.'));
  assert.equal(seriesGroups.length, Object.keys(series.components).length);
  const ids = () => new Set(seriesGroups.filter((g) => g.visible).map((g) => g.userData.piece));
  const body = { style: 'stock', hood: 0, trunk: 0, spread: 0, hidden: new Set(), spoiler: true };
  for (const variant of [sc, na]) {
    const engine = variant.engine;
    const shared = variant === na;
    configureBody(body, geometry, riv, variant, { shared });
    assert.equal(body.power.engine, engine);
    if (series.transmissions) {
      const spec = transmissionInfo(body.power);
      assert.equal(spec.rpo, shared ? 'MN3' : 'MN7');
      assert.equal(spec.passengerSplines, shared ? 34 : 39);
      assert.equal(spec.label, variant.transmission);
      const layers = availableLayers(body, shared);
      assert.equal(layers.transmission, transmissionLabel(body.power));
      assert.ok(layers.axles);
      const cfg = {
        ...initialStudy(engine),
        bay: true,
        system: 'outputs',
        part: 'extension' + engine,
        focus: 'linked',
      };
      const connected = inspect(series, cfg);
      for (const key of [
        'extensionBolts',
        'caseBrace',
        'caseRing',
        'mainCase',
        'speedFix' + engine,
        'shaftSeal' + engine,
      ])
        assert.ok(connected.visible.has(key));
      assert.ok(connected.visible.has(shared ? 'speedSensorL36' : 'speedSensor'));
      const ref = referenceFile(body.power, connected.visible);
      assert.deepEqual(ref.transmission, spec);
      assert.ok(ref.sources[spec.source]);
      for (const pair of ref.relatedParts) for (const key of pair) assert.ok(body.power.ids.has(key));
      for (const system of ['outputs', 'rotary', 'shaft', 'atControls', 'atCooling', 'gearcase', 'gearbox']) {
        const group = inspect(series, { ...initialStudy(engine), bay: true, system });
        assert.ok(group.bySystem.get(system)?.ids.length);
        for (const id of group.visible) assert.equal(series.components[id].use, 'transmission');
      }
      const shafts = inspect(series, { ...initialStudy(engine), bay: true, system: 'shaft' });
      assert.deepEqual(shafts.visible, new Set(['leftStub', 'cvLeft', 'cvRight' + engine]));
      assert.ok(!body.power.ids.has('cvRight' + (shared ? 'L67' : 'L36')));
    } else assert.equal(body.power.ids.has('hdCase'), !shared);
    assert.equal(body.power.ids.has('m90'), !shared);
    assert.equal(body.power.ids.has('upperL36'), shared);
    assert.ok(body.power.ids.has('cover' + engine));
    assert.equal([...body.power.ids].filter((id) => id.startsWith('injector')).length, 6);
    assert.equal([...body.power.ids].filter((id) => /^wire(L\d\d)?\d$/.test(id)).length, 6);
    for (const style of stockOnly ? ['stock'] : ['stock', 'cut', 'wide']) {
      body.style = style;
      isolateBody(body, shared, 'all');
      poseBody(groups, stock, body, shared);
      assert.deepEqual(ids(), body.power.ids);
      const layers = availableLayers(body, shared);
      const present = new Set(
        groups
          .filter((g) => g.visible)
          .map(({ userData: { zone, piece, motion } }) => detailLayer(zone, piece, motion, body))
      );
      assert.deepEqual(present, new Set(Object.keys(layers)), style + ' · ' + engine + ' layer listing');
      for (const layer of present) {
        isolateBody(body, shared, layer);
        poseBody(groups, stock, body, shared);
        assert.ok(groups.some((g) => g.visible));
        for (const g of groups) {
          const { zone, piece, motion } = g.userData;
          if (g.visible) assert.equal(detailLayer(zone, piece, motion, body), layer);
          assert.equal(showBody(g.userData, body, shared), g.visible);
        }
      }
    }
    body.style = 'stock';
    isolateBody(body, shared, 'cover');
    body.hood = 72;
    body.trunk = 50;
    body.spread = 70;
    poseBody(groups, stock, body, shared);
    const key = 'cover' + engine;
    const shield = seriesGroups.find((g) => g.userData.piece === key);
    assert.deepEqual(ids(), new Set([key]));
    assert.ok(shield.position.y > 0.2);
    const exported = exportBody(groups, riv, variant, body, shared);
    const doc = await header(exported);
    assert.deepEqual(
      doc.nodes.filter((n) => n.extras).map((n) => n.extras.part),
      [key]
    );
    assert.equal(doc.asset.extras.referenceEngine, engine);
    assert.equal(doc.asset.extras.assessment.confidence, 'Low');
    if (series.transmissions)
      assert.deepEqual(doc.asset.extras.referenceTransmission, series.transmissions[engine]);
    assert.equal(doc.asset.extras.pose, 'Assembled');
    isolateBody(body, shared, 'all');
    poseBody(groups, stock, body, shared);
    assert.equal(shield.position.length(), 0);
    const trial = initialStudy(engine);
    for (const bay of [false, true]) {
      for (const pulley of shared ? ['38'] : ['38', '34', '28']) {
        Object.assign(trial, { bay, pulley, part: '', focus: 'context', cover: true, spread: 0 });
        let selection = inspect(series, trial);
        const scene = engineScene(
          lib,
          trial,
          () => selection,
          () => {}
        );
        scene.update();
        assert.equal(scene.assess().confidence, 'Low');
        if (bay && pulley === '38') assert.deepEqual(selection.visible, body.power.ids);
        if (!bay) assert.ok([...selection.visible].every((id) => series.components[id].use === 'engine'));
        assert.deepEqual(selection.visible, ids());
        for (const id of selection.visible) {
          if (!series.routes[id]) continue;
          trial.part = id;
          trial.focus = 'linked';
          const connection = inspect(series, trial);
          for (const k of series.routes[id].ends) {
            const owner = series.ports[k].part;
            if (selection.visible.has(owner)) assert.ok(connection.visible.has(owner));
          }
        }
        trial.part = 'wire3';
        trial.focus = 'solo';
        selection = inspect(series, trial);
        scene.update();
        assert.equal(scene.labels().length, 2);
        const original = exportEngine(groups, selection);
        assert.equal((await header(original)).asset.extras.assessment.confidence, 'Low');
        trial.spread = 80;
        scene.update();
        assert.ok(scene.lock());
        assert.deepEqual(scene.labels(), []);
        const separated = exportEngine(groups, selection);
        assert.deepEqual(await original.arrayBuffer(), await separated.arrayBuffer());
        const right = new Vector3(1, 0, 1).normalize(),
          up = new Vector3(0, 1, 0);
        const bound = scene.projectedBounds(right, up);
        const run = seriesGroups.find((g) => g.visible);
        assert.ok(run.position.length() > 0);
        for (const mesh of run.children) {
          const points = mesh.geometry.getAttribute('position');
          for (let i = 0; i < points.count; i++) {
            const v = new Vector3().fromBufferAttribute(points, i).add(run.position);
            assert.ok(v.dot(right) >= bound.left - 1e-7 && v.dot(right) <= bound.right + 1e-7);
            assert.ok(v.dot(up) >= bound.bottom - 1e-7 && v.dot(up) <= bound.top + 1e-7);
          }
        }
        scene.dispose();
      }
    }
    console.log(
      engine,
      body.power.ids.size,
      'components,', stockOnly ? 'stock style,' : 'all styles,', 'ratings, layers, routes and assembled coordinates passed.'
    );
  }
  configureBody(body, geometry, { ...riv, year: 1999 }, sc, { shared: true });
  poseBody(groups, stock, body, true);
  assert.equal(ids().size, 0);
}
if (process.argv[2]) await checkPacked(process.argv[2], process.argv[3] === '--stock-only');
