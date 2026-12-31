import assert from 'node:assert/strict';
import { makeAssetStore, paintOptions } from '../app/library.mjs';
import {
  finishInfo,
  listedLeathers,
  paintChoices,
  trimChoices,
  trimsFor,
  selectFinishes,
  resetColors,
} from '../app/coach/finishes.mjs';
import { readFileSync } from 'node:fs';
import { geometryRowBytes } from '../app/native-geometry.mjs';

// One small packed triangle per material exercises the shared store without
// opening the renderer or depending on an installed vehicle.
const keys = ['paint', 'satin', 'trim_seat', 'trim_padtop', 'trim_thread', 'chrome'];
const group = 'all|body|shell';
const palette = Object.fromEntries(keys.map((name) => [name, [[0.4, 0.35, 0.32], 0, 0.3]]));
const entries = keys.map((mat) => ({ group, mat, n: 3, t: 1 }));
const stride = geometryRowBytes(entries[0]);
const data = new ArrayBuffer(stride * entries.length);
for (let offset = 0; offset < data.byteLength; offset += stride) {
  new Int16Array(data, offset, 9).set([0, 0, 0, 1, 0, 0, -1, 1, 0]);
  new Uint32Array(data, offset + 36, 3).set([0, 1, 2]);
}
const store = makeAssetStore();
store.read({ entries, palette, bytes: data.byteLength }, data);
const materials = Object.fromEntries(store.families.get(group).children.map((m) => [m.name, m.material]));
const hex = (key) => '#' + materials[key].color.getHexString();
const paints = paintChoices(paintOptions);
assert.equal(paintOptions.length, 5);
assert.deepEqual(paints.slice(0, 5), paintOptions);
assert.equal(paints.length, 17);
assert.equal(finishInfo({ paint: 3 }), null);
assert.equal(finishInfo({ paint: 3, cabinTrim: 'gray' }), null);
assert.equal(finishInfo({ paint: 0 }).paint, 'Silver');
assert.equal(finishInfo({ paint: 3, cabinTrim: 'burgundy' }).trim, 'Burgundy sample');

const leathers = trimChoices.slice(2);
const all = ['174', '304', '374', '514', '564'];
assert.deepEqual(
  leathers.map(([id]) => id),
  all
);
const chart = {
  16: all,
  17: all,
  30: ['174', '304', '564'],
  34: ['174', '374'],
  36: ['174', '304'],
  41: all,
  43: ['174', '374', '564'],
  47: ['174', '564'],
  50: all,
  51: ['174', '514', '564'],
  53: ['174', '564'],
  78: all,
};
const seen = new Set();
for (let paint = 5; paint < paints.length; paint++) {
  const [name, css, , metal, rough] = paints[paint];
  const code = name.slice(0, 2);
  seen.add(code);
  assert.deepEqual(
    listedLeathers(paint).map(([id]) => id),
    chart[code]
  );
  store.setPaint(paint, paints);
  for (const key of ['paint', 'satin']) {
    assert.equal(hex(key), css);
    assert.equal(materials[key].metalness, metal);
    assert.equal(materials[key].roughness, rough);
  }
  assert.equal(finishInfo({ paint }).pairing, '1997 paint preview');
  for (const [cabinTrim, trim, swatch] of leathers) {
    const cfg = { paint, cabinTrim };
    const pairing = chart[code].includes(cabinTrim) ? '1997 brochure pairing' : 'Custom pairing';
    assert.deepEqual(finishInfo(cfg), { paint: name, trim, pairing });
    store.setCabin(cfg);
    assert.equal(hex('trim_seat'), swatch);
    assert.notEqual(hex('trim_padtop'), swatch);
    assert.notEqual(hex('trim_thread'), swatch);
    assert.equal(hex('paint'), css);
    assert.deepEqual(materials.chrome.color.toArray(), palette.chrome[0]);
  }
}
assert.equal(seen.size, 12);
store.setCabin({ cabinTrim: 'burgundy' });
assert.equal(hex('trim_seat'), '#8b4649');
store.setCabin({});
for (const key of keys.filter((k) => k.startsWith('trim_')))
  assert.deepEqual(materials[key].color.toArray(), palette[key][0]);
store.setPaint(3, paints);
assert.deepEqual(materials.paint.color.toArray(), paintOptions[3][2]);
const fleet = JSON.parse(readFileSync(new URL('../packs/gm-3800.json', import.meta.url)));
const expected = {
  1995: '14 16 18 30 34 36 41 72 77 83 89 91',
  1996: '03 16 30 34 36 41 43 47 50 72 77 78',
  1997: Object.keys(chart).join(' '),
  1998: '16 17 27 28 38 41 43 50 51 53 61 78 83',
  1999: '16 28 38 41 51 53 60 76 78 83',
};
const cfg = {};
let count = 0;
for (const car of fleet.cars.filter((c) => c.model === 'Riviera' && c.year in expected)) {
  if (car.year === 1999)
    assert.deepEqual(
      car.variants.map((v) => v.trim),
      ['Silver Arrow', 'Supercharged']
    );
  for (const variant of car.variants) {
    selectFinishes(cfg, car, variant);
    const silver = variant.trim === 'Silver Arrow';
    assert.equal(cfg.silverArrow, silver);
    assert.equal(cfg.finishYear, car.year);
    const options = paintChoices(paintOptions, cfg);
    const codes = options
      .slice(5)
      .map(([name]) => name.slice(0, 2))
      .sort()
      .join(' ');
    assert.equal(codes, (silver ? '12 ' : '') + expected[car.year]);
    const trim = trimsFor(cfg).slice(2);
    assert.equal(trim.length, silver ? 6 : 5);
    if (silver) {
      assert.equal(finishInfo(cfg).paint, '12 · Sterling Silver Metallic');
      assert.equal(finishInfo(cfg).pairing, 'Silver Arrow reference colors');
      cfg.paint = 0;
      assert.equal(finishInfo(cfg).pairing, 'Custom Silver Arrow colors');
    }
    for (let p = 5; p < options.length; p++) {
      store.setPaint(p, options);
      assert.equal(hex('paint'), options[p][1]);
      for (const [id, , swatch] of trim) {
        const choice = { ...cfg, paint: p, cabinTrim: id };
        store.setCabin(choice);
        assert.equal(hex('trim_seat'), swatch);
        if (car.year !== 1997) {
          assert(!listedLeathers(p, choice));
          assert(!finishInfo(choice).pairing.includes('brochure'));
        }
      }
    }
    resetColors(cfg);
    if (silver) assert.equal(finishInfo(cfg).pairing, 'Silver Arrow reference colors');
    count++;
  }
}
assert.equal(count, 9);
console.log(
  '1995–99 Riviera paint and leather charts, all 60 Buick 1997 pairings and Silver Arrow resets passed.'
);
