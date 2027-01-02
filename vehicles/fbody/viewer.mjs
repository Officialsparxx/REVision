/** Stream a local, lossless inspection file from reviewed inputs. No mesh builds or rendering. */
import { build } from 'esbuild';
import { createHash } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { mkdir, open, readFile, stat } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { Readable } from 'node:stream';
import { fileURLToPath } from 'node:url';
import { createGzip } from 'node:zlib';
import { isDeepStrictEqual as same } from 'node:util';

import { checkRecord } from '../../app/records.mjs';
import { decodeHeader } from './readback.mjs';

const root = fileURLToPath(new URL('../../', import.meta.url));
const here = fileURLToPath(new URL('.', import.meta.url));
const text = (f) => readFile(f, 'utf8');
const json = async (f) => JSON.parse(await text(f));
const sha = (b) => createHash('sha256').update(b).digest('hex');
const scriptJSON = (o) => JSON.stringify(o).replaceAll('<', '\\u003c');
const escape = (s) => s.replaceAll('&', '&amp;').replaceAll('<', '&lt;');
const carFile = 'Camaro-2002-Z28-study-estimated.glb';
const engineFile = 'LS1-F-body-study';
const recordFiles = ['camaro', 'body', 'cabin', 'chassis', 'braking', 'rotor', 'rear-disc', 'suspension', 'driveline', 'transmission'];
const methods = ['compare.py', 'survey.py', '../common/cameras.py'];

function require(ok, reason) {
  if (!ok) throw Error(reason);
}

async function sourceCheck(hashes) {
  for (const [file, sum] of Object.entries(hashes)) {
    require(/^(vehicles|cabin|engines|packs|hardware)\/[a-zA-Z0-9_./-]+$/.test(file) && !file.includes('..'), 'Source path');
    const actual = sha((await text(join(root, file))).replaceAll('\r\n', '\n'));
    require(sum === actual, 'Changed source ' + file);
  }
}

async function readVehicle(folder) {
  const report = await json(join(folder, 'review.json'));
  require(report.file === carFile, 'Unexpected body file');
  const bytes = await readFile(join(folder, carFile));
  require(sha(bytes) === report.sha256, 'Joined car has changed');
  const { document: doc, start } = decodeHeader(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.length));
  const extras = doc.asset.extras;
  require(same(extras.sections, report.sections) && same(extras.assessment, report.assessment), 'Stale join report');
  require(extras.vehicle.year === 2002 && extras.vehicle.model === 'Camaro' && extras.vehicle.trim === 'Z28 coupe' &&
    extras.assessment.confidence === 'Low' && extras.engine.hostTransform === null, 'Unreviewed configuration');
  await sourceCheck(extras.sourceSha256);
  const names = new Set();
  let offset = start;
  for (const [i, r] of report.sections.entries()) {
    const label = doc.nodes[doc.scenes[doc.scene].nodes[i]].name;
    require(r.section === label && /^[a-zA-Z]+$/.test(label) && !names.has(label), 'Section identity');
    names.add(label);
    require(sha(bytes.subarray(offset, offset + r.bytes)) === r.streamSha256, 'Section bytes ' + label);
    offset += r.bytes;
  }
  require(offset === bytes.length && doc.scenes[doc.scene].nodes.length === names.size, 'Incomplete vehicle');
  return { kind: 'car', ...report };
}

async function readEngine(folder) {
  const input = (f) => json(join(folder, f + '.json'));
  const cad = await input('step-checks');
  const mesh = await input('glb-checks');
  const readback = await input('glb-readback');
  const seams = await input('seams');
  require(cad.instances === 26 && cad.masters === 13 && mesh.step === cad.sha256 &&
    mesh.sha256 === readback.sha256 && seams.sha256 === mesh.sha256, 'Stale LS1 evidence');
  for (const [key, item] of Object.entries(mesh.masters)) {
    const seam = seams.designs[key];
    require(item.triangles === readback.designs[key].triangles && item.triangles === seam.triangles &&
      seam.unpairedDirections === 0 && seam.extraDirections === 0, 'LS1 seam ' + key);
  }
  return {
    kind: 'engine', file: engineFile + '.glb', sha256: mesh.sha256, assessment: readback.assessment,
    step: cad.sha256, sceneTriangles: mesh.assembledTriangles, meshes: cad.masters,
  };
}

async function readReference({ dir, cad }) {
  const spec = await json(join(dir, 'reference.json'));
  const { key, originals } = spec;
  require(/^[a-z][A-Za-z]+$/.test(key) && spec.kind === 'part' && spec.section === key &&
    spec.file === 'study.glb' && spec.glbSha256 === spec.sha256 && spec.title && spec.frame &&
    spec.instances === 1 && spec.sceneTriangles === spec.triangles, 'Independent part manifest');
  const file = await readFile(join(dir, spec.file));
  const { document: doc, start } = decodeHeader(file.buffer.slice(file.byteOffset, file.byteOffset + file.length));
  const meta = doc.asset.extras;
  require(meta.hostTransform === null && !meta.placements && meta.frame === spec.frame &&
    meta.assessment === spec.scope && (meta.group ?? meta.comparison?.axle + 'Brake') === key,
    'Uninstalled reference ' + key);
  require(sha(file) === spec.sha256 && file.length - start === spec.bytes &&
    sha(file.subarray(start)) === spec.streamSha256 && doc.meshes.length === spec.meshes, 'Changed part ' + key);
  const hashes = meta.sourceSha256 ?? meta.sources;
  require(hashes['vehicles/fbody/export.py'], 'Missing part sources');
  await sourceCheck(hashes);
  const names = Object.keys(originals);
  require(Boolean(cad) === Boolean(meta.reportSha256) && Boolean(cad) === (names.length > 0),
    'Supply --cad with the original CAD directory only for solid references');
  if (cad) {
    const axle = meta.reference?.axle;
    const report = axle ? axle + '.json' : 'components.json';
    require(originals[report] === meta.reportSha256, 'Changed CAD report');
    const info = await json(join(cad, report));
    const wanted = { [report]: meta.reportSha256 };
    if (axle) {
      require(same(info.recipe, meta.reference), 'Changed disc dimensions');
      wanted[info.step] = info.stepSha256;
    } else {
      require(same(info.metadata.layout, meta.layout), 'Changed local assembly');
      for (const [name, m] of Object.entries(info.masters)) {
        wanted[name + '.step'] = m.stepSha256;
        wanted[name + '.brep'] = m.brepSha256;
      }
    }
    require(same(wanted, originals) && names.every((n) => /^[A-Za-z0-9-]+\.(json|step|brep)$/.test(n)),
      'Invalid archive paths or incomplete CAD files');
  }
  return spec;
}

async function readReports(paths, car, photos) {
  const result = [];
  const sections = new Map(car.sections.map((r) => [r.section, r]));
  for (const [i, file] of paths.entries()) {
    const report = await json(file);
    const stage = ['development views', 'check views'][i];
    require(report.stage === stage && report.observationsSha256 === sha(await readFile(join(here, 'photos.json'))),
      'Changed photo observations or stage ' + stage);
    for (const key of methods)
      require(report.methodSha256[key] === sha(await readFile(join(here, key))), 'Changed comparison ' + key);
    for (const key of ['canopy', 'equipment', 'front', 'rear', 'sides', 'lids', 'wheel']) {
      const m = sections.get(key);
      const pair = report.inputs[key];
      require(m && pair?.nativeSha256 === m.nativeSha256 && pair.glbSha256 === m.glbSha256,
        'Stale photo geometry ' + key);
    }
    const ids = i ? photos.checkSources : photos.fitSources;
    const keys = Object.keys(photos.views).filter((k) => ids.includes(photos.views[k].source));
    require(same(Object.keys(report.views).sort(), keys.sort()), 'Unexpected photo split');
    for (const k of keys) {
      const v = report.views[k];
      const marks = Object.keys(v.residual_px);
      require(v.status === 'camera only' && v.source === photos.views[k].source &&
        v.registration.length >= 6 && v.count === marks.length - v.registration.length &&
        marks.every((p) => Object.hasOwn(photos.views[k].points, p)), 'Camera record ' + k);
    }
    if (i) require(same(report.mesh_mm, result[0].mesh_mm), 'Development and check geometry differ');
    result.push(report);
  }
  return result;
}

async function records() {
  const out = {};
  for (const key of recordFiles) {
    const row = await json(join(here, key + '.json'));
    const { errors } = checkRecord(row);
    require(!errors.length, key + ' ' + errors.join(' / '));
    out[key] = row;
  }
  return out;
}

async function template(data) {
  const bundle = await build({
    entryPoints: [join(here, 'viewer.js')], bundle: true, platform: 'browser',
    format: 'iife', target: 'es2022', charset: 'utf8', write: false, minify: true, legalComments: 'inline',
  });
  const code = bundle.outputFiles[0].text + '\n' + await text(join(here, 'review.js'));
  const css = await text(join(here, 'review.css')) + '\n' + await text(join(here, 'viewer.css'));
  require(!/<\/script/i.test(code) && !/<\/style/i.test(css), 'Unsafe inline terminator');
  const drawing = (await readFile(join(here, 'camaro.svg'))).toString('base64');
  const notice = await text(join(root, 'NOTICE'));
  const license = await text(join(root, 'LICENSE'));
  const three = await text(new URL('../LICENSE', import.meta.resolve('three')));
  const notices = [notice, license, 'Three.js', three].map(escape).join('\n\n');
  const html = (await text(join(here, 'review.html')))
    .replace('<link rel="stylesheet" href="review.css">', () => '<style>' + css + '</style>')
    .replace('src="camaro.svg"', () => 'src="data:image/svg+xml;base64,' + drawing + '"')
    .replace(/<div class="source-only">[\s\S]*?<\/div>/g, '')
    .replace('<!-- embedded study -->', () => '<script type="application/json" id="study">' +
      scriptJSON(data) + '</script>\n<template id="notice"><pre>' + notices + '</pre></template>\n')
    .replace('<script src="review.js"></script>', () => '<script>' + code + '</script>');
  require(!html.includes('source-only') && html.includes('id="study"') &&
    !html.includes('src="review.js"') && html.includes('data:image/svg+xml;base64,'), 'Template mismatch');
  return html;
}

// One bounded base64 element per block. No lossy geometry codec or downsampling.
// The checksum covers the file before compression. The reader checks it again.
async function resource(write, path, asset) {
  const hash = createHash('sha256');
  let length = 0;
  async function* checkedChunks() {
    for await (const chunk of createReadStream(path)) {
      hash.update(chunk);
      length += chunk.length;
      yield chunk;
    }
  }
  const source = Readable.from(checkedChunks(), { objectMode: false });
  const stream = asset.gzip ? source.pipe(createGzip({ level: 6 })) : source;
  if (stream !== source) source.on('error', (e) => stream.destroy(e));
  const batch = [];
  let size = 0;
  async function flush() {
    const coded = Buffer.concat(batch).toString('base64');
    await write('<script type="application/octet-stream" data-file="' + asset.key + '">' + coded + '</script>\n');
    size = 0;
    batch.length = 0;
  }
  for await (const chunk of stream) {
    batch.push(chunk);
    size += chunk.length;
    if (size >= 512 * 1024) await flush();
  }
  if (size) await flush();
  require(length === asset.bytes && hash.digest('hex') === asset.sha256, 'Asset changed ' + asset.key);
}

async function assemble(review, native, development, holdout, engine, out, references) {
  const car = await readVehicle(review);
  const motor = await readEngine(engine);
  const photos = await json(join(here, 'photos.json'));
  const reports = await readReports([development, holdout], car, photos);
  const data = { car, motor, photos, reports, records: await records(), references: [], assets: [] };
  const paths = [];
  async function add(key, path, name, digest, gzip = true) {
    require(!data.assets.some((p) => p.key === key), 'Duplicate model resource ' + key);
    const bytes = (await stat(path)).size;
    data.assets.push({ key, file: name, bytes, sha256: digest, gzip });
    paths.push(path);
  }
  await add('car', join(review, car.file), car.file, car.sha256);
  await add('engine', join(engine, motor.file), motor.file, motor.sha256);
  await add('step', join(engine, engineFile + '.step'), engineFile + '.step', motor.step);
  for (const r of car.sections) {
    const path = join(native, r.section, 'study.npz');
    await add('native-' + r.section, path, 'Camaro-2002-Z28-' + r.section + '-estimated.npz', r.nativeSha256, false);
  }
  for (const input of references) {
    const spec = await readReference(input);
    data.references.push(spec);
    const name = 'F-body-' + spec.key + '-estimated';
    await add(spec.key, join(input.dir, spec.file), name + '.glb', spec.sha256);
    await add('native-' + spec.key, join(input.dir, 'study.npz'), name + '.npz', spec.nativeSha256, false);
    for (const [file, sum] of Object.entries(spec.originals)) {
      await add(spec.key + '-' + file, join(input.cad, file), name + '-' + file, sum);
    }
  }
  const html = await template(data);
  const split = html.lastIndexOf('<script>');
  require(split > 0 && out.endsWith('.html'), 'Use a new HTML destination');
  await mkdir(dirname(out), { recursive: true });
  const f = await open(out, 'wx');
  const hash = createHash('sha256');
  async function write(value) {
    const b = Buffer.from(value);
    hash.update(b);
    for (let offset = 0; offset < b.length;) {
      const { bytesWritten } = await f.write(b, offset, b.length - offset);
      require(bytesWritten > 0, 'Incomplete write');
      offset += bytesWritten;
    }
  }
  try {
    await write(html.slice(0, split));
    for (const [i, asset] of data.assets.entries()) await resource(write, paths[i], asset);
    await write(html.slice(split));
  } finally {
    await f.close();
  }
  console.log(data.assets.length, 'lossless files, HTML SHA-256', hash.digest('hex'));
}

if (process.argv.length < 8 || process.argv.length % 2 !== 0)
  throw Error('Supply joined review folder, sections root, development JSON, check JSON, LS1 folder and new HTML path, then optional --part folder [--cad folder] pairs');
const references = [];
for (let i = 8; i < process.argv.length; i += 2) {
  const path = resolve(process.argv[i + 1]);
  if (process.argv[i] === '--part') references.push({ dir: path });
  else if (process.argv[i] === '--cad' && references.length && !references.at(-1).cad) references.at(-1).cad = path;
  else throw Error('Use --part folder [--cad folder] for each reference');
}
await assemble(...process.argv.slice(2, 8).map((arg) => resolve(arg)), references);
