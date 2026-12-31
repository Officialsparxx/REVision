/** Export the exact same SVG and coordinate files as the offline model viewer. */
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { drawing } from './drawing.js';
import { coordinates } from './gauge.js';

if (process.argv.length !== 3) throw Error('Supply a checked assembly directory');
const root = resolve(process.argv[2]);
const directory = join(root, 'sheets');
const json = async (name) => JSON.parse(await readFile(join(root, name + '.json'), 'utf8'));
const checks = await json('step-checks');
const set = await json('sections');
const sha = createHash('sha256')
  .update(await readFile(join(root, 'LS1-F-body-study.step')))
  .digest('hex');
if (sha !== set.sha256 || sha !== checks.sha256) throw Error('Sections do not match STEP');
const geometry = Object.fromEntries(
  Object.entries(checks.parts).map(([id, p]) => [id, { name: p.label, group: p.group }])
);
const files = new Map();
for (const cut of set.sections) {
  if (!/^[a-z0-9-]+$/i.test(cut.id)) throw Error('Invalid sheet identifier');
  files.set('LS1-study-' + cut.id + '.svg', drawing(cut, geometry).svg);
}
if (files.size !== set.sections.length) throw Error('Duplicate section ID');
files.set('LS1-study-points.csv', '\uFEFF' + coordinates(set.points));
await mkdir(directory);
for (const [name, content] of files) {
  await writeFile(join(directory, name), content, { flag: 'wx' });
}
console.log('Exported', set.sections.length, 'SVG files and', set.points.length, 'model points');
