// Independent author-array checks, app readback, isolation and GLB. CPU only.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync as read, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { gunzipSync } from 'node:zlib';
import { PerspectiveCamera, Vector3 } from 'three';
import { xyz } from '../../../app/coordinates.mjs';
import { inspectGLB } from '../review/glb-check.mjs';
import { compareGrandPrixPhoto } from '../../../app/coach/grand-prix-photo.mjs';
import { readNative } from '../../../app/native-geometry.mjs';
import { gpStudies, photoStudy } from '../../../app/coach/grand-prix-systems.mjs';
import { anchorPoints } from '../../../app/coach/camera.mjs';
import {
  readGrandPrix,
  grandPrixView,
  exportGrandPrix,
  gpExtents,
  gpOptions,
  gpVisible,
  reassembleGrandPrix,
} from '../../../app/coach/grand-prix.mjs';

const [directory, output, report] = process.argv.slice(2);
assert(directory, 'Provide an assembly folder, optional new GLB or "-" and optional report.');
const sha = (array) => createHash('sha256').update(array).digest('hex');
const table = JSON.parse(read(join(directory, 'gp97.json')));
const proof = JSON.parse(read(join(directory, 'proof.json')));
assert.equal(proof.revision, table.revision);
function decompress(file, hash) {
  const blob = read(file);
  if (hash) assert.equal(sha(blob), hash);
  const data = gunzipSync(blob);
  return data.byteOffset === 0 && data.byteLength === data.buffer.byteLength
    ? data.buffer
    : data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength);
}
const geometry = decompress(join(directory, 'gp97.gz'), table.geometrySha256);
const normalBuffer = decompress(join(directory, 'gp97Normals.gz'), table.normalSha256);
const normals = new Float64Array(normalBuffer);
assert.equal(geometry.byteLength, table.bytes);
assert.equal(normalBuffer.byteLength, table.normalBytes);

assert.equal(table.tableSha256, proof.tableSha256);
assert.equal(table.schema, 2);
assert.equal(table.entries.length, proof.rows.length);

function author(buffer) {
  const out = new Float64Array(buffer.length);
  for (let i = 0; i < out.length; i += 3) {
    out[i] = buffer[i];
    out[i + 1] = -buffer[i + 2];
    out[i + 2] = buffer[i + 1];
  }
  return out;
}

// Recover the exact diagonal order and reject even one missing non-flat half.
function indices(p, faces, size, index) {
  let k = 0,
    flat = 0;
  function triangle(a, b, c) {
    const i = a * 3,
      j = b * 3,
      l = c * 3;
    const u = p[j] - p[i],
      v = p[j + 1] - p[i + 1],
      w = p[j + 2] - p[i + 2];
    const x = p[l] - p[i],
      y = p[l + 1] - p[i + 1],
      z = p[l + 2] - p[i + 2];
    if (u * y === v * x && w * x === u * z && v * z === w * y) {
      flat++;
      return;
    }
    if (a !== index[k++] || b !== index[k++] || c !== index[k++]) throw Error('Unexpected surface order');
  }
  for (let j = 0; j < faces.length; j += size) {
    triangle(faces[j], faces[j + 1], faces[j + 2]);
    if (size === 4) triangle(faces[j], faces[j + 2], faces[j + 3]);
  }
  assert.equal(k, index.length);
  return flat;
}

// The tip is a very small ring. A complete ring must surround the exact anchor
// on each of the four installed wheels. Compare original float64 positions.
function checkCap(rows) {
  const frame = photoStudy(table).camera;
  const maxError = [];
  for (const side of [1, -1]) {
    const anchors = anchorPoints(frame, side);
    for (const [i, [x, y, z]] of anchors.entries()) {
      const key = 'gp97|body|wheels.' + ['front', 'rear'][i] + '.wheel.' + (side === 1 ? 'L' : 'R');
      const center = [x, z - frame.radius, frame.front - y];
      const points = [];
      for (const p of rows.get(key)) {
        for (let j = 0; j < p.length; j += 3) {
          const v = [p[j] - center[0], p[j + 1] - center[1], p[j + 2] - center[2]];
          if (Math.hypot(...v) < 0.15) points.push(v);
        }
      }
      assert(points.length >= 48, 'Missing cap ring ' + key);
      for (const v of points) assert(Math.abs(Math.hypot(...v) - 0.1) < 1e-8);
      for (const a of [0, 1, 2]) {
        const coords = points.map((p) => p[a]);
        maxError.push(Math.abs(Math.min(...coords) + Math.max(...coords)) / 2);
      }
    }
  }
  assert(Math.max(...maxError) < 1e-8);
  console.log('Four cap anchors, max native axis difference (mm)', Math.max(...maxError));
}

function native(study) {
  const wheels = new Map();
  const children = new Map();
  let pos = 0,
    axis = 0,
    vertices = 0,
    polygons = 0,
    triangles = 0,
    flat = 0,
    peak = 0;
  const [left, aft, up] = table.assembly.series.translationMM;
  for (const [i, row] of table.entries.entries()) {
    const { points: p, faces, ao, end } = readNative(geometry, pos, row);
    if (row.group.includes('.wheel.')) {
      if (!wheels.has(row.group)) wheels.set(row.group, []);
      wheels.get(row.group).push(p);
    }
    const saved = proof.rows[i],
      hashes = saved.digests;
    const piece = study.families.get(row.group);
    const j = children.get(piece) || 0;
    const mesh = piece.children[j];
    children.set(piece, j + 1);
    const { attributes, index } = mesh.geometry;
    assert.equal(row.mat, mesh.name);
    assert.equal(sha(author(p)), hashes.xyz);
    assert.equal(sha(faces), hashes.faces);
    assert.equal(sha(ao), hashes.light);
    assert.equal(sha(attributes.visibility.array), hashes.light);
    const normal = attributes.normal.array;
    assert.equal(normal.length, p.length);
    if (i < table.assembly.authoredRows) {
      const n = normals.subarray(axis, axis + p.length);
      assert.equal(sha(author(n)), hashes.normals);
      assert.equal(sha(new Float32Array(n)), sha(normal));
      axis += p.length;
    } else {
      assert(!Object.hasOwn(hashes, 'normals'));
      for (let a = 0; a < normal.length; a += 3) {
        const length2 = normal[a] ** 2 + normal[a + 1] ** 2 + normal[a + 2] ** 2;
        if (!(Math.abs(length2 - 1) < 2e-6)) throw Error('Bad smooth normal ' + row.group + ' ' + a);
      }
    }
    if (row.section === 'series') {
      for (let a = 0; a < p.length; a += 3) {
        p[a] += left;
        p[a + 1] += up;
        p[a + 2] -= aft;
      }
    }
    const displayed = attributes.position.array;
    assert.equal(displayed.length, p.length);
    const box = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity];
    for (let a = 0; a < p.length; a++) {
      if (displayed[a] !== Math.fround(p[a] * 0.001)) throw Error('Display shift ' + row.group);
      const d = a % 3,
        b = d === 0 ? 0 : 3 - d,
        value = d === 2 ? -p[a] : p[a];
      box[b] = Math.min(box[b], value);
      box[b + 3] = Math.max(box[b + 3], value);
      peak = Math.max(peak, Math.abs(displayed[a] * 1000 - p[a]));
    }
    assert.deepEqual(JSON.parse(JSON.stringify(box)), saved.bounds);
    const omitted = indices(p, faces, row.corners, index.array);
    assert.equal(omitted, saved.check.flat);
    assert.equal(omitted, saved.check.collapsedInGLB);
    assert.equal(index.count / 3 + omitted, row.t);
    flat += omitted;
    pos = end;
    vertices += row.n;
    polygons += faces.length / row.corners;
    triangles += index.count / 3;
  }
  for (const group of study.families.values()) assert.equal(children.get(group), group.children.length);
  checkCap(wheels);
  assert.equal(flat, 73);
  assert.equal(axis, normals.length);
  assert.equal(pos, geometry.byteLength);
  const rows = table.entries.length;
  assert.deepEqual(table.nativeSurfaces, { schema: 1, rows, vertices, polygons });
  assert(peak < 0.00024);
  return { rows, vertices, polygons, triangles, zeroAreaHalves: flat, maxAxisErrorMM: peak };
}

function checkInstruments(study, pose) {
  const eye = xyz(...pose.eye);
  const target = xyz(...pose.target);
  assert(
    eye
      .clone()
      .sub(study.root.position)
      .distanceTo(xyz(379, 1200, 690)) < 1e-12
  );
  const distance = eye.distanceTo(target);
  const span = pose.height * 0.001;
  const camera = new PerspectiveCamera(
    (360 / Math.PI) * Math.atan(span / (2 * distance)),
    pose.width / pose.height,
    0.001,
    30
  );
  camera.position.copy(eye);
  camera.lookAt(target);
  camera.updateMatrixWorld();
  const gauges = study.families.get('gp97|body|gauges');
  const v = new Vector3();
  for (const mesh of gauges.children) {
    const attr = mesh.geometry.attributes.position;
    for (let i = 0; i < attr.count; i++) {
      v.fromBufferAttribute(attr, i).add(study.root.position).project(camera);
      if (!(Math.max(Math.abs(v.x), Math.abs(v.y), Math.abs(v.z)) < 1))
        throw Error('Instrument view clips the cluster');
    }
  }
}

function selections(study, cfg, floor) {
  const preview = () => {
    const view = grandPrixView(study, cfg, floor);
    view.update();
    return view;
  };
  const selected = () =>
    Array.from(study.families.values())
      .filter((g) => g.visible)
      .map((g) => g.userData.piece);
  const original = preview();
  const installed = selected();
  assert(floor.visible);
  assert.equal(installed.length, gpExtents(table, cfg).parts.length);
  const hidden = [...cfg.parts.keys()].filter((key) => !installed.includes(key));
  for (const part of [
    'backing',
    'innerTrim',
    'heater',
    'insideMirror',
    'wheelhouse.L',
    'wheelhouse.R',
    'power.frontLoomL67',
    'power.rearLoomL67',
  ])
    assert(hidden.includes(part), part);
  assert.equal(study.families.size, cfg.parts.size);
  for (const [key, part] of cfg.parts) {
    cfg.only = key;
    cfg.blade = part.blade || 'manual';
    const view = preview();
    assert.deepEqual(selected(), [key]);
    assert(!floor.visible && view.caption().includes(part.name));
    const result = gpExtents(table, cfg);
    assert.equal(result.parts.length, 1);
    const meshes = study.families.get('gp97|body|' + key).children;
    assert.equal(
      result.triangles,
      meshes.reduce((a, m) => a + m.geometry.index.count / 3, 0)
    );
    assert.equal(
      result.vertices,
      meshes.reduce((a, m) => a + m.geometry.attributes.position.count, 0)
    );
    assert.deepEqual([...result.min, ...result.max], table.partBounds[key]);
  }
  cfg.blade = 'manual';
  for (const key of Object.keys(cfg.layers)) {
    cfg.only = 'layer.' + key;
    preview();
    const expected = [...cfg.parts].filter(([, p]) => p.layer === key && (!p.blade || p.blade === cfg.blade));
    assert(expected.length);
    assert.deepEqual(new Set(selected()), new Set(expected.map(([k]) => k)));
  }
  const must = {
    cabin: ['cardRear.L', 'headliner', 'rearSeat', 'gauges'],
    dash: ['hud', 'gauges'],
    engine: ['power.block', 'power.mainCase', 'power.m90'],
    bay: ['power.coverL67', 'power.block', 'power.mainCase'],
    under: ['pan', 'tank', 'subframe', 'axle.R', 'hub.rearStud.L'],
    glass: ['quarterRoof', 'heater'],
    front: ['hub.flange.L', 'hub.stud.R', 'wheels.front.brakes.R'],
    corners: ['hub.flange.R', 'wheels.front.covers.L', 'wheels.front.wheel.R'],
  };
  const presets = {};
  for (const key of Object.keys(gpStudies)) {
    cfg.only = 'study.' + key;
    cfg.spread = 62;
    const view = preview();
    const list = selected();
    assert.equal(!!view.interior, ['cabin', 'dash'].includes(key));
    assert.equal(!!view.instruments, !!view.interior);
    if (view.instruments) checkInstruments(study, view.instruments);
    assert(
      view.lock() && !floor.visible && view.caption().includes(gpStudies[key][0]),
      key + ' ' + view.caption()
    );
    assert(list.length && must[key].every((p) => list.includes(p)), key);
    assert(!list.includes('backing') && !list.includes('power.frontLoomL67'));
    if (key === 'front' || key === 'corners') assert(!list.some((k) => k.toLowerCase().includes('rear')));
    if (key === 'engine') assert(!list.includes('power.coverL67'));
    const stats = gpExtents(table, cfg);
    assert.equal(list.length, stats.parts.length);
    view.assembled();
    assert.deepEqual(selected(), installed);
    for (const g of study.families.values()) assert.equal(g.position.lengthSq(), 0);
    view.update();
    assert.deepEqual(selected(), list);
    assert.deepEqual(gpExtents(table, cfg), stats);
    presets[key] = { parts: list.length, vertices: stats.vertices, triangles: stats.triangles };
  }
  reassembleGrandPrix(cfg);
  original.update();
  assert.deepEqual(selected(), installed);
  assert(!original.lock() && floor.visible);
  return { presets, hidden };
}

async function interchange(study, cfg, floor) {
  const save = () => exportGrandPrix(study.families.values(), cfg, table).arrayBuffer();
  for (const key of ['study.front', 'study.dash', 'power.m90Rotors', 'tank', 'axle.L', 'layer.wipers']) {
    cfg.only = key;
    cfg.spread = 80;
    cfg.blade = 'service';
    const view = grandPrixView(study, cfg, floor);
    view.update();
    const exploded = inspectGLB(await save(), study, cfg);
    cfg.spread = 0;
    view.update();
    assert.deepEqual(inspectGLB(await save(), study, cfg), exploded, key);
  }
  cfg.only = '';
  cfg.hidden = new Set(Object.keys(cfg.layers));
  assert.equal(gpExtents(table, cfg), null);
  assert.throws(save, /Show at least one part/);
  Object.assign(cfg, gpOptions(table));
  grandPrixView(study, cfg, floor).update();
  const buffer = await save();
  const result = inspectGLB(buffer, study, cfg);
  assert.equal(result.parts, [...cfg.parts.keys()].filter((k) => gpVisible(k, cfg)).length);
  if (output && output !== '-') writeFileSync(output, new Uint8Array(buffer), { flag: 'wx' });
  return result;
}

assert.throws(() =>
  readGrandPrix({ ...table, application: { ...table.application, body: 'Coupe' } }, geometry, normalBuffer)
);
const layout = table.assembly;
for (const change of [
  { authoredRows: 261 },
  { parent: '0'.repeat(64) },
  { series: { ...layout.series, translationMM: [0, 0, 0] } },
  { alignment: { ...layout.alignment, frontCasterDeg: 0 } },
]) {
  const corrupt = { ...table, assembly: { ...layout, ...change } };
  assert.throws(() => readGrandPrix(corrupt, geometry, normalBuffer));
}
assert.throws(() => readGrandPrix(table, geometry, new ArrayBuffer(8)));
assert.throws(() => readGrandPrix(table, new ArrayBuffer(8), normalBuffer));
const study = readGrandPrix(table, geometry, normalBuffer);
const cfg = gpOptions(table),
  floor = { visible: false };
const decoded = native(study);
console.log('Native', decoded);
const { presets, hidden } = selections(study, cfg, floor);
const glb = await interchange(study, cfg, floor);
const extents = gpExtents(table, cfg);
const alternatives = hidden.map(
  (key) => gpExtents(table, { ...cfg, only: key, blade: cfg.parts.get(key).blade || 'manual' }).parts[0]
);
const profile = compareGrandPrixPhoto(study.families.values(), table);
assert.equal(profile.rows.length, 31);
let maxResidualPx = 0;
for (const [i, pane] of profile.borders.entries()) {
  for (const [j, row] of pane.rows.entries()) {
    assert(row.model <= profile.outlines[i].rows[j].model);
  }
}
for (const pane of [...profile.glass, ...profile.outlines]) {
  const samples = proof.alignment.photo[pane.pane].pixels;
  assert.equal(pane.rows.length, samples.length);
  for (const [i, row] of pane.rows.entries()) {
    const screen = row.delta === undefined ? [row.topDelta, row.baseDelta] : [row.delta];
    assert.equal(screen.length, samples[i].length);
    for (const [j, delta] of screen.entries())
      maxResidualPx = Math.max(maxResidualPx, Math.abs(delta - samples[i][j]));
  }
}
console.log('App vs native glass traces (px)', maxResidualPx);
assert(maxResidualPx < 0.005);
const result = {
  revision: table.revision,
  tableSha256: table.tableSha256,
  decoded,
  presets,
  glb,
  extents,
  alternatives,
  photo: { profile, maxResidualPx },
};
console.log('Assembled GLB', glb);
if (report) writeFileSync(report, JSON.stringify(result, null, 2) + '\n', { flag: 'wx' });
