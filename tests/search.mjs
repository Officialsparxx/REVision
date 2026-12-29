import { strict as assert } from 'node:assert';
import { readFile } from 'node:fs/promises';
import { candidate, indexRecords, search } from '../app/search.mjs';

const generic = { id: 'hex-M8x35', kind: 'screw', diameter: 8, pitch: 1.25, length: 35 };
const wheel = { id: 'wheel-nut-611-964-1', kind: 'wheelNut', diameter: 12, pitch: 1.5, part: '611-964.1' };
const parts = [generic, wheel];
const sample = {
  num: '10137087',
  group: 'facts',
  kind: 'GM catalog',
  area: 'Bumpers',
  name: 'Rail-to-impact bracket bolts',
  value: 'M8 × 1.25 × 35',
  status: 'listed',
};
for (const value of ['M8 × 1.25 × 35', 'M8X1.25X35.0', 'M8x1.25x35 mm · length']) {
  assert.deepEqual(candidate({ ...sample, value }, parts), { part: generic, direct: false });
}
for (const value of ['M8x1.5x35', 'M8 × 1.25', 'M8x1.25x35.6', 'M8x1.25x350', '8x35', '3/8-16', 'M8 x 35']) {
  assert.equal(candidate({ ...sample, value }, parts), null);
}
assert.equal(candidate({ ...sample, name: 'Rear bumper nut' }, parts), null);
assert.equal(candidate({ num: '9598799', name: 'Lug nut', value: 'M12 × 1.5' }, parts), null);
assert.equal(candidate({ num: '611-964.1' }, parts).part, wheel);
const entries = [
  sample,
  { name: '4T80-E housing', group: 'swap', area: 'Driveline', status: 'proxy' },
  { num: '9598799', area: 'Wheels', status: 'listed', name: 'Wheel nuts' },
];
const index = indexRecords(entries);
for (const q of ['M8x1.25x35', '10137087', 'BUMPER bracket', 'M8 1.25', 'rail'])
  assert.equal(search(index, q)[0], sample, q);
assert.equal(search(index, '4t80e')[0], entries[1]);
assert.equal(search(index, '', '', 'Wheels').length, 1);
assert.equal(search(index, '', 'facts', '', 'proxy').length, 0);
assert.equal(search(index, '', 'swap').length, 1);
assert.equal(search(index, '').length, 3);
if (process.argv[2]) {
  const input = JSON.parse(await readFile(process.argv[2], 'utf8'));
  const i = indexRecords(input);
  const found = search(i, '10137087');
  assert(found.some((r) => r.group === 'catalog' && r.qty === '6' && candidate(r, parts)?.part === generic));
  assert(found.some((r) => r.group === 'facts' && candidate(r, parts)?.part === generic));
  assert(search(i, '9598799').every((r) => !candidate(r, parts)));
  assert(search(i, '611-964.1').some((r) => candidate(r, parts)?.part === wheel));
  console.log(input.length, 'private reference records indexed and spot checked.');
}
console.log('Part search, numeric variants and partial-match safeguards passed.');
