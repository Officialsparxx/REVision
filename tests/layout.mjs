import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { Euler, Vector3 } from 'three';
import {
  project,
  vehicleKey,
  isSharedLayout,
  validateLayout,
  originsCsv,
  chords,
  patternOrigins,
  locate,
  localSource,
  newLayer,
} from '../app/layout-core.mjs';
import { readStl, decodeStl } from '../app/stl.mjs';
import { applies, matches, wheelLayer, wheelScope, guardNote } from '../app/wheel.mjs';
import { vehicleAndHardwareReferences } from '../app/search.mjs';

const load = async (path) => JSON.parse(await readFile(new URL('../' + path, import.meta.url), 'utf8'));
const hub = await load('packs/riviera-front-hub.json'),
  fleet = await load('packs/gm-3800.json');
const parts = [{ id: hub.part, sha256: 'a'.repeat(64), mesh: { triangles: 1904 } }];
const car = fleet.cars[0],
  key = vehicleKey(car, car.variants[0]),
  layer = wheelLayer(parts, hub);
const data = project(key, [layer]),
  validate = (obj) => validateLayout(obj, key, parts);
assert.equal(validate(data), data);
const gp=fleet.cars.find(c=>c.model==='Grand Prix'&&c.year===1997);
const gt=gp.variants.find(v=>v.trim==='GT');
const legacy=project(vehicleKey(gp,gt)),coupe=vehicleKey(gp,gt,'Coupe'),sedan=vehicleKey(gp,gt,'Sedan');
assert.equal(legacy.vehicle[4],'Coupe or sedan');
assert(isSharedLayout(legacy,gp,gt,'Coupe')&&isSharedLayout(legacy,gp,gt,'Sedan'));
assert(!isSharedLayout(legacy,{...gp,year:1998},gt,'Sedan'));
assert(!isSharedLayout(project(coupe),gp,gt,'Sedan'));
assert(!isSharedLayout(legacy,gp,gt,'Wagon'));
assert.throws(()=>vehicleKey(gp,gt,'Wagon'));
assert.throws(()=>validateLayout(project(coupe),sedan,parts));
assert.throws(()=>validateLayout(legacy,sedan,parts));
assert.equal(validateLayout(project(sedan),sedan,parts).vehicle[4],'Sedan');
assert(applies(key, hub) && matches(layer, key, hub));
assert.equal(fleet.cars.flatMap((c) => c.variants.filter((v) => applies(vehicleKey(c, v), hub))).length, 2);
assert(!matches({ ...layer, pcd: 114.3 }, key, hub));
assert.match(layer.note, /5 × 115 mm/);
assert.match(wheelScope({ ...layer, pcd: 114.3 }, key, hub), /Custom placement/);
assert.match(wheelScope({ ...layer, count: 4 }, key, hub), /5 × 115 mm/);
assert(!wheelScope(undefined, key, hub));
const custom = { ...layer, pcd: 114.3, note: 'Edit for 114.3 only' };
assert.equal(guardNote(custom, key, hub), custom);
assert(!applies([...key.slice(0, -1), 'local'], hub));
const refs = vehicleAndHardwareReferences({ hub, fleet, hardware: { parts: [] } }).filter(
  (r) => r.num === '513121'
);
assert.equal(refs.length, 2);
assert(refs.every((r) => r.status === 'conflict' && r.url.startsWith('https:')));
assert(refs[0].value.includes('91.4 mm') && refs[1].value.includes('91.25 mm'));
const near = (m, n, e = 1e-8) => assert(Math.abs(m - n) <= e, m + ' ≠ ' + n);
const c = chords(layer);
near(c.step, 72);
near(c.radius, 57.5);
near(c.adjacent, 67.5953040136);
near(c.farthest, 109.3714993739);
near(chords({ ...layer, count: 6 }).farthest, 115);
const pts = patternOrigins(layer);
near(pts[0][0], 0);
near(pts[0][1], 57.5);
for (let i = 0; i < 5; i++)
  for (let j = i + 1; j < 5; j++) {
    const d = Math.hypot(...pts[i].map((v, k) => v - pts[j][k]));
    near(d, Math.min(j - i, 5 - j + i) === 1 ? c.adjacent : c.farthest);
  }
let turns = 0;
for (let q = 0; q < 90; q++) {
  const rotation = [q, q * 2 - 70, 270 - 3 * q],
    position = [q / 10, 13, -q * 2];
  const r = { ...layer, rotation, position, visible: false, angle: q - 90, label: '=1+1' };
  const doc = validate(project(key, [r]));
  const lines = originsCsv(doc).trim().split('\r\n');
  assert.equal(lines.length, 6);
  assert(!lines.join('').includes('=1+1'));
  const rot = new Euler(...rotation.map((v) => (v * Math.PI) / 180), 'ZYX');
  for (const [j, p] of patternOrigins(r).entries()) {
    const actual = locate(r, p);
    const serialized = lines[j + 1].split(',');
    assert.equal(serialized[3], '0');
    const expected = new Vector3(...p)
      .applyEuler(rot)
      .add(new Vector3(...position))
      .toArray();
    actual.forEach((n, i) => {
      near(expected[i], n);
      near(n, Number(serialized[4 + i]));
    });
    turns++;
  }
}
const sample =
  'solid demo\nfacet normal 0 0 1\nouter loop\nvertex 0 0 0\nvertex 1.0 0e0 0\nvertex 0 2.5 0\nendloop\nendfacet\nendsolid demo\n';
const enc = (s) => new TextEncoder().encode(s).buffer;
const stl = await readStl(enc(sample), 'in');
assert.equal(stl.triangles, 1);
near(stl.max[0], 25.4, 1e-5);
near(stl.max[1], 63.5);
assert.deepEqual(decodeStl(enc(sample), 'm').max, [1000, 2500, 0]);
const binary = new ArrayBuffer(134),
  view = new DataView(binary);
new Uint8Array(binary).set(new TextEncoder().encode('solid does not force ASCII'));
view.setUint32(80, 1, true);
view.setFloat32(108, 1, true);
view.setFloat32(124, 2.5, true);
const bin = await readStl(binary, 'in');
assert.deepEqual(bin.points, stl.points);
assert.notEqual(bin.hash, stl.hash);
const stlLayer = newLayer(localSource(stl), 'Example');
const saved = JSON.stringify(validate(project(key, [layer, stlLayer])));
assert(!/demo|points|triangles":\[|fileName|<script/i.test(saved));
assert.deepEqual(validate(JSON.parse(saved)).layers[1], stlLayer);
const mutations = [
  (r) => (r.units = 'in'),
  (r) => (r.fit = true),
  (r) => (r.vehicle[1] = 'Chevrolet'),
  (r) => (r.vehicle[3] = 'Another trim'),
  (r) => (r.layers[0].visible = 0),
  (r) => (r.layers[0].rotation.length = 2),
  (r) => (r.layers[0].position[0] = NaN),
  (r) => (r.layers[0].angle = Infinity),
  (r) => (r.layers[0].count = 1),
  (r) => (r.layers[0].pcd = -0.1),
  (r) => (r.layers[0].source.hash = 'b'.repeat(64)),
  (r) => (r.layers[0].source.id = 'constructor'),
  (r) => (r.layers[0].label = 'one\ntwo'),
  (r) => (r.layers[0].source.fit = true),
  (r) => (r.layers[1].source.path = 'file.stl'),
  (r) => (r.layers[1].source.unit = 'toString'),
  (r) => (r.layers[1].source.triangles = 300000),
  (r) => (r.layers[1].source.hash = 'STL'),
  (r) => (r.layers[1].source.triangles = 1.7),
  (r) => r.layers.push({ ...r.layers[1], source: { ...r.layers[1].source, triangles: 2 } }),
  (r) => (r.layers = Array(21).fill(r.layers[0])),
  (r) => (r.layers = Array(10).fill({ ...r.layers[0], count: 17 })),
  (r) => (r.layers = Array(8).fill({ ...r.layers[1], source: { ...r.layers[1].source, triangles: 180000 } })),
];
for (const mutate of mutations) {
  const tmp = JSON.parse(saved);
  mutate(tmp);
  assert.throws(() => validate(tmp));
}
for (const input of [
  '',
  '<html>',
  sample + sample,
  sample.slice(0, -16),
  sample.replace('2.5', 'NaN'),
  sample.replace('2.5', '1e309'),
  sample.replace('2.5', '0'),
  sample.replace('normal', 'broken'),
  sample.replace('2.5', '1e6'),
  sample + '\0',
])
  assert.throws(() => decodeStl(enc(input), 'mm'));
assert.throws(() => decodeStl(binary.slice(0, 133), 'mm'));
assert.throws(() => decodeStl(binary, 'cm'));
view.setFloat32(108, NaN, true);
assert.throws(() => decodeStl(binary, 'mm'));
console.log(
  'Verified hub pattern,',
  turns,
  '3D positions, two STL formats, saved references and',
  mutations.length,
  'invalid layouts.'
);
