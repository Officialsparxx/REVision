// The optional study must be usable without the Swap Bench or the frame.
// Exercise the entire catalog even on a checkout without any model files.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { availability, garageMode, grandPrixAssemblyId, grandPrixId } from '../app/coach/availability.mjs';
import { assemblyLayout, inStudy, photoStudy } from '../app/coach/grand-prix-systems.mjs';
import { anchorPoints, cameraFit, CameraFitError } from '../app/coach/camera.mjs';
import { makeAssetStore } from '../app/library.mjs';
import { exteriorOptions, brakeStudy } from '../app/coach/build.mjs';
import {
  gpAccuracy,
  gpExtents,
  gpLayers,
  gpOptions,
  gpPaint,
  gpParts,
  gpVisible,
  gpWheels,
  readGrandPrix,
  reassembleGrandPrix,
} from '../app/coach/grand-prix.mjs';
import { applicable } from '../app/vehicles.mjs';

const load = (path) => JSON.parse(readFileSync(new URL('../packs/' + path, import.meta.url)));
const profiles = {};
for (const file of readdirSync(new URL('../packs/profiles/', import.meta.url))) {
  if (file.endsWith('.json')) profiles[file.slice(0, -5)] = load('profiles/' + file);
}
const { cars } = load('gm-3800.json');
const car = cars.find((c) => c.year === 1997 && c.model === 'Grand Prix' && c.origin === 'US');
const variant = car.variants.find((v) => v.trim === 'GTP');
const options = exteriorOptions(car, variant, profiles);
const sedan = options.find((o) => o.body === 'Sedan');
const coupe = options.find((o) => o.body === 'Coupe');
const model = (opt = sedan) => availability(cars, car, variant, opt);
assert.equal(garageMode(model(), 'model'), 'frame');
assert.equal(model().grandPrix, false);

let checked = 0;
for (const id of [grandPrixId, grandPrixAssemblyId]) {
  let matching = 0;
  for (const c of cars)
    for (const v of c.variants) {
      assert(!v.exteriorStudy);
      v.exteriorStudy = id;
      for (const opt of exteriorOptions(c, v, profiles)) {
        const result = availability(cars, c, v, opt);
        const expected = c === car && v === variant && opt.body === 'Sedan';
        assert.equal(result.grandPrix, expected);
        if (result.grandPrix) {
          assert.equal(result.label, id === grandPrixId ? 'Visual exterior study' : 'Visual assembly study');
          matching++;
        }
        checked++;
      }
      delete v.exteriorStudy;
    }
  assert.equal(matching, 1);
}
variant.exteriorStudy = grandPrixId;
assert(model().grandPrix && model().cradle && !model().placeholder);
assert.equal(garageMode(model(), 'frame'), 'frame');
assert.equal(garageMode(model(coupe), 'study'), 'frame');
assert(!availability([], car, variant, sedan).grandPrix);
assert(!availability(cars, car, { ...variant }, sedan).grandPrix);
assert(!availability(cars, car, variant, null).grandPrix);
assert(!model(brakeStudy(sedan, 1, 0)).grandPrix);
assert(!model(brakeStudy(sedan, 0, 1)).grandPrix);
delete variant.host;
delete variant.asset;
assert(!applicable(car, variant));
assert.equal(garageMode(model(), 'frame'), 'model');
assert.equal(garageMode(model(), 'study'), 'study');
assert.equal(garageMode(model(), 'dimensions'), 'dimensions');
assert.equal(garageMode(model(), 'placeholder'), 'model');
assert.equal(garageMode(model(coupe), 'model'), 'dimensions');
assert.equal(garageMode(model(coupe), 'placeholder'), 'placeholder');
assert.equal(model().label, 'Visual exterior study');
for (const [item, patch] of [
  [car, { record: {} }],
  [car, { year: 1998 }],
  [car, { origin: 'CA' }],
  [car, { code: 'H' }],
  [variant, { trim: 'GT' }],
  [variant, { exteriorStudy: 'other' }],
  [variant, { engine: 'L36' }],
  [variant, { transmission: '4T60-E' }],
  [sedan, { body: 'Coupe' }],
  [sedan, { id: 'gp97c' }],
  [sedan.features, { spoiler: false }],
  [sedan.features, { type: 'se' }],
  [sedan.wheel, { pcd: 114.3 }],
  [sedan.wheel, { cover: true }],
  [variant.exterior.wheel, { spokes: 6 }],
  [variant.exterior.wheel.brakes.front, { thickness: 32.3 }],
  [car.dimensionSets[0].values, { wheelbase: 281 }],
]) {
  const saved = { ...item };
  Object.assign(item, patch);
  assert(!model().grandPrix, JSON.stringify(patch));
  for (const key of Object.keys(patch)) delete item[key];
  Object.assign(item, saved);
  assert(model().grandPrix);
}
assert.throws(() => gpOptions({ packId: grandPrixAssemblyId, schema: 1 }), /assembly/);
assert(inStudy('wheels.front.brakes.L', gpParts.get('wheels.front.brakes.L'), 'front'));
assert(!inStudy('wheels.rear.brakes.L', gpParts.get('wheels.rear.brakes.L'), 'front'));
assert(!inStudy('power.frontLoomL67', { layer: 'wireGuide' }, 'bay'));
assert(inStudy('gauges', { layer: 'cockpit' }, 'cabin'));
assert.throws(() => assemblyLayout({ entries: [], normalBytes: 8 }, gpParts), /assembly/);
{
  const sample = gpOptions();
  assert.match(gpAccuracy(sample).scope, /exterior/);
  sample.only = 'layer.backing';
  assert.equal(gpAccuracy(sample).accuracy, 'Rough');
  sample.only = 'doorRear.R';
  sample.spread = 70;
  assert.equal(gpAccuracy(sample, false, true).accuracy, 'Display only');
  assert.equal(gpAccuracy(sample).scope, gpParts.get(sample.only).name);
  assert.match(gpAccuracy(sample, true, true).scope, /exterior/);
  sample.expanded = true;
  sample.only = 'study.glass';
  assert.equal(gpAccuracy(sample).scope, 'Glass and roof');
  assert.equal(gpAccuracy(sample).confidence, 'Low');
  assert.match(gpAccuracy(sample, true, true).scope, /assembly/);
  assert.deepEqual(gpAccuracy(sample).checks, []);
}

const cfg = gpOptions();
assert.deepEqual(
  gpPaint.map(([label]) => label.slice(0, 2)),
  ['16', '35', '41', '53', '81', '89']
);
assert(gpPaint[cfg.paint][0].includes('Bright Red'));
assert.equal(gpParts.size, new Set([...gpParts.values()].map((p) => p.name)).size);
assert.equal(gpParts.size, 76);
assert.equal(Object.keys(gpLayers).length, 20);
assert.equal(gpWheels[cfg.wheel], 'QD1 + V2C · polished');
assert(gpVisible('highStop', cfg));
assert(!gpVisible('heater', cfg) && !gpVisible('heater', cfg, true));
assert(!gpVisible('insideMirror', cfg) && !gpVisible('insideMirror', cfg, true));
cfg.hidden.clear();
assert(gpVisible('heater', cfg) && gpVisible('heater', cfg, true));
cfg.only = 'doorRear.R';
cfg.spread = 70;
cfg.wheel = 'white';
reassembleGrandPrix(cfg);
assert.deepEqual(cfg, { ...gpOptions(), wheel: 'white' });
for (const blade of ['manual', 'service']) {
  cfg.blade = blade;
  for (const layer of Object.keys(gpLayers)) {
    cfg.only = 'layer.' + layer;
    const visible = [...gpParts.keys()].filter((k) => gpVisible(k, cfg));
    assert(visible.length > 0);
    assert(visible.every((k) => gpParts.get(k).layer === layer));
    if (layer === 'wipers') assert.deepEqual(visible, ['wiper.' + blade + '.L', 'wiper.' + blade + '.R']);
  }
  for (const [key, part] of gpParts) {
    cfg.only = key;
    const visible = [...gpParts.keys()].filter((k) => gpVisible(k, cfg));
    assert.deepEqual(visible, part.blade && part.blade !== blade ? [] : [key]);
  }
  cfg.only = '';
  cfg.hidden = new Set(Object.keys(gpLayers));
  assert(![...gpParts.keys()].some((k) => gpVisible(k, cfg)));
  assert.equal([...gpParts.keys()].filter((k) => gpVisible(k, cfg, true)).length, 72);
}
assert.throws(() => readGrandPrix(null), /mismatched/);
// Small synthetic index. A left/right split, multiple material rows and
// a layer change must produce the same selection as the viewer and export.
const partBounds = {},
  entries = [];
for (const key of gpParts.keys()) {
  partBounds[key] = key.endsWith('.R') ? [-6, 2, 3, -4, 5, 6] : [1, 2, 3, 4, 5, 6];
  entries.push({ group: 'gp97|body|' + key, n: 15, t: 8 });
}
entries.push({ group: 'gp97|body|doorRear.L', n: 4, t: 2 });
const table = { partBounds, entries };
assert.equal(gpExtents(table, cfg), null);
const all = gpExtents(table, gpOptions());
assert.equal(all.parts.length, 72);
assert.equal(all.vertices, 72 * 15 + 4);
assert.equal(all.triangles, 72 * 8 + 2);
assert.deepEqual(all.span, [10, 3, 3]);
const only = { ...gpOptions(), only: 'doorRear.L' };
const one = gpExtents(table, only);
assert.deepEqual(one.span, [3, 3, 3]);
assert.equal(one.triangles, 10);
assert.deepEqual(one, gpExtents(table, { ...only, spread: 100 }));
assert.equal(gpExtents(table, { ...gpOptions(), hidden: new Set(['sides']) }).parts.length, 66);
assert.throws(
  () => gpExtents({ ...table, partBounds: { ...partBounds, 'doorRear.L': partBounds['doorRear.R'] } }, only),
  /invalid/
);
// Three original float64 vertices with explicit normals, followed by a
// quad in a different source frame. Author each byte independently here.
{
  const row = (part, corners) => ({
    group: 'gp97|body|' + part,
    encoding: 'native-f64-v1',
    mat: 'metal',
    n: corners,
    t: corners - 2,
    corners,
  });
  const points = [
    [0, 0, 0],
    [1, 0, 0],
    [1, 1, 0],
    [0, 1, 0],
  ];
  const bits = new Uint32Array(new Float64Array(points.flat()).buffer);
  function bytes(n) {
    const out = new Uint8Array(24 * n + 4 * n + 4);
    for (let i = 0; i < n; i++) {
      for (let lane = 0; lane < 6; lane++) {
        const delta = bits[6 * i + lane] - (i ? bits[6 * (i - 1) + lane] : 0);
        for (let k = 0; k < 4; k++) out[(lane * 4 + k) * n + i] = delta >>> (8 * k);
      }
      out[n * 24 + 4 * i] = i;
      out[n * 28 + i] = 197;
    }
    return out;
  }
  const buffer = new Uint8Array([...bytes(3), ...bytes(4)]).buffer;
  const meta = {
    palette: { metal: [[0.5, 0.5, 0.5], 0, 0.42] },
    entries: [row('panel', 3), row('power.test', 4)],
    bytes: buffer.byteLength,
    nativeSurfaces: { rows: 2, vertices: 7, polygons: 2 },
  };
  const explicit = new Float64Array([0, 0, 1, 0, 0, 1, 0, 0, 1]);
  const store = makeAssetStore();
  const shift = 600.000000012;
  const layout = {
    authoredRows: 1,
    place(entry, p) {
      if (entry.group === 'gp97|body|power.test') for (let j = 0; j < p.length; j += 3) p[j] += shift;
    },
  };
  const before = buffer.slice(0);
  store.read(meta, buffer, explicit, layout);
  assert.deepEqual(buffer, before);
  const [triangle, quad] = Array.from(store.families.values(), (g) => g.children[0].geometry);
  assert.equal(triangle.index.count, 3);
  assert.equal(triangle.userData.sourceBounds.min.x, 0);
  assert.deepEqual([...quad.index.array], [0, 1, 2, 0, 2, 3]);
  assert.equal(quad.userData.sourceBounds.min.x, shift);
  assert.equal(quad.attributes.position.getX(0), Math.fround(shift * 0.001));
  assert.equal(quad.attributes.normal.getZ(0), 1);
  assert.throws(() => makeAssetStore().read(meta, buffer, explicit), /normal layout/);
  assert.throws(
    () => makeAssetStore().read(meta, buffer, explicit, { ...layout, authoredRows: 2 }),
    /normal layout/
  );
  assert.throws(
    () => makeAssetStore().read(meta, buffer, explicit, { ...layout, authoredRows: 0 }),
    /assembly/
  );
}
// A different but well-formed gzip can have the right decoded length.
// The check happens before either input can reach the model decoder.
const stream = gzipSync('abc');
const hash = createHash('sha256').update(stream).digest('hex');
const data = { textContent: stream.toString('base64') };
globalThis.document = { getElementById: (key) => (key === 'content' ? { textContent: '{}' } : data) };
const { inflate } = await import('../app/ui.mjs');
for (const name of ['gp97', 'gp97Normals']) {
  data.textContent = stream.toString('base64');
  assert.equal(Buffer.from(await inflate(name, hash)).toString(), 'abc');
  data.textContent = gzipSync('xyz').toString('base64');
  await assert.rejects(inflate(name, hash), /does not match/);
  assert.equal(Buffer.from(await inflate('other')).toString(), 'xyz');
}
delete globalThis.document;

// The old reference camera remains available for frozen silhouette checks.
{
  const camera = {
    d: { frontTrack: 1568, rearTrack: 1552 },
    l: 4991,
    w: 923,
    front: 1087,
    rear: 3894,
    radius: 330.8,
    cap: [63.6, 63.6],
  };
  const exterior = { camera };
  assert.equal(photoStudy(exterior), exterior);
  const assembly = { alignment: { totalToeDeg: [0.1, 0.1], camberDeg: [-0.94, -1] } };
  const active = photoStudy({ camera, assembly }).camera;
  assert.equal(camera.capCenters, undefined);
  assert.deepEqual(anchorPoints(camera, 1), [
    [847.6, 1087, 330.8],
    [839.6, 3894, 330.8],
  ]);
  assert.deepEqual(anchorPoints(active, 1, 63.6), anchorPoints(camera, 1));
  assert.throws(
    () =>
      anchorPoints(
        {
          ...camera,
          capCenters: [
            [1, 2, 3],
            [1, 2, NaN],
          ],
        },
        1
      ),
    CameraFitError
  );
  for (const side of [1, -1]) {
    const points =
      side === 1
        ? [
            [244, 431],
            [873, 420],
          ]
        : [
            [873, 431],
            [244, 420],
          ];
    const fit = cameraFit(active, { points, width: 1090, height: 740, pitch: 8, yaw: 22, hfov: 29 });
    const anchors = anchorPoints(active, side);
    for (const [i, [x, y, z]] of anchors.entries()) {
      const [u, v] = fit.project(anchors[i]);
      const dx = side * x - [784, 776][i],
        dy = y - [1087, 3894][i],
        dz = z - 330.8;
      assert(Math.abs(Math.hypot(dx, dy, dz) - 72.6) < 1e-9);
      assert(Math.abs((Math.atan2(dy, dx) * 180) / Math.PI + 0.05) < 1e-9);
      assert(Math.abs((Math.asin(dz / 72.6) * 180) / Math.PI - [0.94, 1][i]) < 1e-9);
      assert(Math.hypot(u - points[i][0], v - points[i][1]) < 1e-7);
    }
  }
}
console.log(
  'Grand Prix study restricted to one of',
  checked,
  'body selections. Independent cradle, finishes and visibility passed.'
);
