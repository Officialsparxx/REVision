/** Assemble a standalone local viewer. The CAD and mesh stages run independently. */
import { build } from 'esbuild';
import { createHash } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';

const here = fileURLToPath(new URL('.', import.meta.url));
if (process.argv.length < 3 || process.argv.length > 4)
  throw Error('Supply the verified CAD folder and optional HTML filename');
const folder = resolve(process.argv[2]);
const filename = process.argv[3] ?? 'LS1.html';
if (!/^[a-z0-9_-]+\.html$/i.test(filename)) throw Error('Use a local HTML filename');
const output = join(folder, filename);
const text = (file) => readFile(file, 'utf8');
const data = async (file) => JSON.parse(await text(file));
const staged = (name) => data(join(folder, name + '.json'));
const digest = (payload) => createHash('sha256').update(payload).digest('hex');

const assembly = await staged('step-checks');
const contacts = await staged('contacts');
const mesh = await staged('glb-checks');
const sections = await staged('sections');
const seats = await staged('seats');
const floor = await staged('floor');
const checked = await staged('glb-readback');
const seams = await staged('seams');

const parts = {};
for (const name of ['block', 'housing', 'mount', 'sump']) {
  parts[name] = await data(join(here, 'casting', name + '.json'));
}
const core = await data(join(here, 'core.json'));
const geometry = {};
for (const [key, meta] of Object.entries(assembly.parts)) {
  geometry[key] = { name: meta.label, group: meta.group, box: meta.native.boundsMM };
}

const name = 'LS1-F-body-study';
const resources = [];
for (const type of ['glb', 'step']) {
  const file = name + '.' + type;
  const bytes = await readFile(join(folder, file));
  const sha = digest(bytes);
  if (sha !== (type === 'step' ? assembly : mesh).sha256) throw Error('Changed ' + file);
  resources.push({
    file,
    type,
    sha,
    length: bytes.length,
    encoded: gzipSync(bytes, { level: 8 }).toString('base64'),
  });
}
for (const item of [contacts, sections, seats, floor]) {
  if (item.sha256 !== assembly.sha256) throw Error('Checks are for an earlier STEP');
}
if (checked.sha256 !== mesh.sha256 || seams.sha256 !== mesh.sha256 || mesh.step !== assembly.sha256)
  throw Error('Stale triangle data');
if (Object.keys(seams.designs).length !== assembly.masters) throw Error('Incomplete seam checks');
for (const [key, part] of Object.entries(checked.designs)) {
  const row = seams.designs[key];
  if (row?.triangles !== part.triangles || row.unpairedDirections !== 0 || row.extraDirections !== 0)
    throw Error('Unpaired edges in ' + key);
}
if (seats.joints.some((j) => j.blocked || !j.landSamples)) throw Error('Unresolved joint');
for (const stage of ['Native', 'Reopened']) {
  if (floor['covers' + stage]?.length !== 4 || floor['walls' + stage]?.length !== 4)
    throw Error('Missing pan wall results');
}
for (const sample of [...floor.native, ...floor.reopened]) {
  if (sample.open || sample.odd || sample.belowOneMM) throw Error('Incomplete pan floor');
}

if (checked.assessment?.accuracy !== 'Estimated' || checked.assessment.confidence !== 'Low')
  throw Error('Missing or inconsistent LS1 assessment');
const summary = {
  assessment: checked.assessment,
  solids: assembly.instances,
  designs: assembly.masters,
  pairs: contacts.reopened.candidatePairs,
  checked: contacts.reopened.evaluated,
  joints: seats.joints.length,
  floor: floor.reopened.reduce((n, s) => n + s.count, 0),
  partial: seats.joints.filter((j) => j.landSamples < seats.samples).length,
  triangles: mesh.assembledTriangles,
  bores: Object.values(assembly.parts).reduce((s, r) => s + r.native.bores, 0),
  transfer: Math.max(...Object.values(checked.parts).map((r) => r.maxBoundsErrorMM)),
};
// A separately approved CPU inspection sheet can travel with the model.
// A missing pair is allowed. Never attach a leftover image to a new revision.
const inspection = await staged('inspection').catch((e) => {
  if (e.code === 'ENOENT') return null;
  throw e;
});
if (inspection) {
  const png = await readFile(join(folder, 'LS1-inspection.png'));
  if (mesh.sha256 !== inspection.mesh || inspection.sha256 !== digest(png))
    throw Error('Inspection sheet does not match the checked GLB');
  if (
    !png.subarray(0, 8).equals(Buffer.from('89504e470d0a1a0a', 'hex')) ||
    png.readUInt32BE(16) !== inspection.width ||
    png.readUInt32BE(20) !== inspection.height
  )
    throw Error('Inspection image format or size changed');
  inspection.encoded = png.toString('base64');
}
const payload = {
  geometry,
  refs: { core, ...parts },
  summary,
  sections: sections.sections,
  points: sections.points,
  box: assembly.boundsMM,
  resources,
  inspection,
};

const bundle = await build({
  entryPoints: [join(here, 'viewer.js')],
  bundle: true,
  platform: 'browser',
  format: 'iife',
  target: 'es2022',
  charset: 'utf8',
  write: false,
  minify: true,
  legalComments: 'inline',
});
const template = await text(join(here, 'viewer.html'));
const license = await text(new URL('../LICENSE', import.meta.resolve('three')));
const script = bundle.outputFiles[0].text;
if (/<\/script/i.test(script)) throw Error('Unsafe script terminator');
const css = await text(join(here, 'viewer.css'));
const page = template
  .replace('@@STYLE@@', () => css)
  .replace('@@APP@@', () => script)
  .replace('@@LICENSE@@', () => license.replaceAll('&', '&amp;').replaceAll('<', '&lt;'))
  .replace('@@DATA@@', () => JSON.stringify(payload).replaceAll('<', '\\u003c'));
if (/@@(STYLE|APP|LICENSE|DATA)@@/.test(page)) throw Error('Missing template data');
await writeFile(output, page, { flag: 'wx' });
console.log('Offline LS1 study', Buffer.byteLength(page), 'bytes', digest(page));
