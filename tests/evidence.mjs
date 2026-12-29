import { readFile } from 'node:fs/promises';
import assert from 'node:assert/strict';
import { asMM, checkRecord, webAddress } from '../app/records.mjs';
const example = JSON.parse(
  await readFile(new URL('../examples/riviera-wheel-nut.json', import.meta.url), 'utf8')
);
const report = checkRecord(example);
assert.deepEqual(report.errors, []);
assert.equal(report.cautions.length, 3);
assert.equal(asMM(example.dimensions.find((x) => x.id === 'length')), 22.987);
assert.equal(asMM({ unit: 'deg', value: 60 }), null);
assert.equal(asMM({ unit: 'mm', value: null }), null);
for (const v of [
  'http://example.org',
  'file:///tmp/example',
  'data:text/plain,abc',
  'javascript:void 0',
  'https://u@example.org',
  '//example.org',
  null,
])
  assert(!webAddress(v));
const rejected = [
  (x) => {
    x.method = 'sculpt';
  },
  (x) => {
    x.dimensions.at(-1).value = 0;
  },
  (x) => {
    x.dimensions[0].sources = ['photo'];
  },
  (x) => {
    x.dimensions[0].sources = ['made-up'];
  },
  (x) => {
    x.dimensions[0].status = 'measured';
  },
  (x) => {
    x.dimensions[0].tolerance = [13, 14];
  },
  (x) => {
    x.dimensions[0].uncertainty = -1;
  },
  (x) => {
    x.dimensions[0].value = Infinity;
  },
  (x) => {
    x.dimensions.push(x.dimensions[0]);
  },
  (x) => {
    x.evidence[1].url = 'javascript:example';
  },
  (x) => {
    x.evidence = [x.evidence[1]];
    x.dimensions.forEach((d) => {
      d.sources = ['product'];
    });
  },
  (x) => {
    x.evidence[0].type = 'illustration';
  },
  (x) => {
    x.evidence.push(x.evidence[0]);
  },
  (x) => {
    x.credit.handle = 'do not expose';
  },
  (x) => {
    x.checks = [];
  },
  (x) => {
    x.dimensions = [null];
  },
  (x) => {
    x.confirmedFit = true;
  },
];
for (const change of rejected) {
  const x = structuredClone(example);
  change(x);
  assert(checkRecord(x).errors.length, change.toString());
}
for (const input of [null, [], {}, '', 0, true]) assert(checkRecord(input).errors.length);
const observation = {
  ...example,
  method: 'note',
  purpose: 'observation',
  evidence: [],
  dimensions: [],
  checks: [],
};
assert.deepEqual(checkRecord(observation).errors, []);
console.log(
  'Evidence example, conversion, anonymous observation and',
  rejected.length,
  'negative revisions passed.'
);
