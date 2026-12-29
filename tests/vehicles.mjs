import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import {
  applicable,
  asCar,
  canShowDimensions,
  datumLayout,
  deltaRows,
  dimensionOptions,
  renderDimensions,
  FORMAT,
  validateVehicle,
} from '../app/vehicles.mjs';
import { webAddress } from '../app/records.mjs';

const data = JSON.parse(await readFile(new URL('../packs/gm-3800.json', import.meta.url), 'utf8'));
const hosts = [],
  used = new Set(),
  keys = new Set();
let configs = 0,
  sets = 0;
for (const car of data.cars) {
  for (const k of car.refs) used.add(k);
  for (const set of car.dimensionSets) {
    sets++;
    used.add(set.source);
    if (set.trims)
      for (const name of set.trims)
        assert(
          car.variants.some((v) => v.trim === name),
          'Orphaned trim ' + name
        );
  }
  for (const v of car.variants) {
    configs++;
    const id = [car.year, car.make, car.model, v.trim].join(' ');
    assert(!keys.has(id), 'Duplicate ' + id);
    keys.add(id);
    if (v.host) assert(applicable(car, v), id);
    if (applicable(car, v)) hosts.push(v.host);
    const groups = dimensionOptions(car, v);
    assert(groups.length > 0, id);
    for (const item of groups) {
      const {dims,values,unit}=item;
      const drawing=renderDimensions(item);
      assert(canShowDimensions(dims), id);
      assert.equal(Object.keys(drawing).length, dims.frontOverhang?7:6, id);
      if(item.illustration){
        assert(car.refs.includes(item.illustration.source));
        assert(item.illustration.note.length>20);
        for(const key in item.illustration.values){
          assert(!Object.hasOwn(dims,key));
          assert(drawing[key]>0&&drawing[key]<dims.width);
        }
      }
      assert(dims.length > dims.wheelbase && dims.wheelbase > 0);
      assert(dims.width > drawing.frontTrack && dims.width > drawing.rearTrack);
      const diagram = datumLayout(dims);
      if(dims.frontOverhang){
        assert(diagram.placed&&diagram.offset===0);
        assert(dims.frontOverhang+dims.wheelbase<dims.length);
        if(item.reportedRearOverhang)assert(Math.abs((values.length-values.wheelbase-values.frontOverhang)-item.reportedRearOverhang)<1e-6);
      }else assert(diagram.offset > 0 && !diagram.placed, 'Do not overlap axles without a datum.');
      for (const { key, start, end } of diagram.shapes) {
        const delta = start.map((n, i) => n - end[i]);
        assert(Math.abs(Math.hypot(...delta) - dims[key]) < 1e-6, id + ' ' + key);
        assert(Math.abs(dims[key] - values[key] * { mm: 1, cm: 10, in: 25.4 }[unit]) < 1e-6);
      }
    }
  }
}
assert.deepEqual(hosts, ['riv', 'gp97']);
for (const id of used) {
  assert(data.sources[id], id);
  const [title, url] = data.sources[id];
  assert(title && webAddress(url), id);
}
const byYear = (y) => data.cars.find((c) => c.make === 'Pontiac' && c.year === y);
const riv = data.cars[0],
  r = dimensionOptions(riv, riv.variants[0]);
assert.equal(r[0].dims.wheelbase, 2890.52);
assert.equal(Object.fromEntries(deltaRows(r[0].dims, r[1].dims)).wheelbase, -0.52);
assert.equal(Object.fromEntries(deltaRows(r[0].dims, r[1].dims)).height, -2.08);
const a = byYear(1997),
  b = byYear(2000),
  c = byYear(2002);
assert.equal(a.variants.find((v) => v.trim.startsWith('SE')).body, 'Sedan');
assert.equal(dimensionOptions(a, a.variants[0])[0].dims.frontTrack, 1568);
assert.equal(dimensionOptions(b, b.variants[0])[0].dims.frontTrack, 1575);
const records = dimensionOptions(c, c.variants[0]);
assert.equal(records.length, 3);
assert.equal(records[0].source, 's02gtp');
assert.equal(records[1].source, 'c02gtp');
assert.equal(Object.fromEntries(deltaRows(records[0].dims, records[1].dims)).length, 25.4);
assert(!applicable(a, byYear(1998).variants[0]));
assert(!applicable(a, riv.variants[0]));

const draft = {
  format: FORMAT,
  vehicle: {
    year: 1997,
    make: 'Pontiac',
    model: 'Grand Prix',
    market: 'US',
    trim: 'GTP',
    body: 'test',
    engine: 'L67',
    transmission: 'unknown',
  },
  dimensions: { wheelbase: 2700 },
  units: 'mm',
  basis: { wheelbase: 'estimated' },
  source: 'synthetic test',
  notes: '',
};
const local = asCar(draft);
assert(!applicable(local, local.variants[0]), 'Local draft acquired a built-in assembly.');
assert.equal(dimensionOptions(local, local.variants[0])[0].dims.wheelbase, 2700);
assert.deepEqual(validateVehicle(draft), draft);
assert.equal(canShowDimensions({}), false);
for (const x of [null, [], {}, 'x', 42]) assert.throws(() => validateVehicle(x));
const bad = [
  (d) => (d.vehicle.host = 'riv'),
  (d) => (d.dimensions.wheelbase = -2700),
  (d) => (d.dimensions.wheelbase = NaN),
  (d) => (d.dimensions.frontOverhang = Infinity),
  (d) => (d.source = ''),
  (d) => (d.units = 'in'),
  (d) => (d.vehicle.make = ' '),
  (d) => (d.vehicle.year = 1790),
  (d) => (d.basis.wheelbase = 'unknown'),
  (d) => (d.basis.wheelbase = 'validated'),
  (d) => (d.dimensions.badKey = 0),
  (d) => (d.format = 'wrong'),
  (d) => {
    d.dimensions.length = 2700;
    d.basis.length = 'estimated';
  },
  (d) => (d.script = 'example'),
  (d) => (d.notes = 'x'.repeat(2401)),
];
for (const op of bad) {
  const d = structuredClone(draft);
  op(d);
  assert.throws(() => validateVehicle(d), op.toString());
}
const example = datumLayout({ width: 1800, length: 4800, wheelbase: 2600, frontOverhang: 940 });
assert.equal(example.offset, 0);
assert.equal(example.front, -940);
assert(example.placed);
console.log(
  configs +
    ' vehicle configurations, ' +
    sets +
    ' dimensional records, ' +
    used.size +
    ' sources, ' +
    bad.length +
    ' invalid projects checked.'
);
