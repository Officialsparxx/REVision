// Run against one local, original-resolution pack. No renderer, network or GPU.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync as read, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { gunzipSync } from 'node:zlib';
import { PerspectiveCamera, Vector3 } from 'three';
import { photoChecks } from './camera-check.mjs';
import { inspectGLB } from './glb-check.mjs';
import { makeAssetStore } from '../../../app/library.mjs';
import { readNative } from '../../../app/native-geometry.mjs';
import { cameraFit, scenePose, anchorPoints } from '../../../app/coach/camera.mjs';
import {
  readGrandPrix,
  grandPrixView,
  exportGrandPrix,
  gpExtents,
  gpLayers,
  gpOptions,
  gpParts,
  gpVisible,
  gpPaint,
} from '../../../app/coach/grand-prix.mjs';

const [directory, cradle, output, report] = process.argv.slice(2);
assert(
  directory,
  'Expected a local pack directory, optional chassis directory or "-" and optional new GLB file'
);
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
const near = (a, b, tol = 1e-6) => assert(Math.abs(a - b) < tol, a + ' differs from ' + b);
function verifyHash(data, expected) {
  for (const key of ['p', 'n', 't', 'ao']) assert.equal(sha(data[key]), expected[key], key + ' digest');
}

// Recombine both sides in the original authored order and undo the exact
// signed axis permutation. Compare against the arrays before the pack split.
function recover(rows, group) {
  const count = rows.reduce((s, r) => s + r.ao.length, 0);
  const length = rows.reduce((s, r) => s + r.t.length, 0);
  const p = new Float64Array(3 * count),
    n = new Float64Array(3 * count);
  const t = new Uint32Array(length),
    ao = new Uint8Array(count);
  function copyPoint(target, i, source, j) {
    target[i * 3] = source[j * 3];
    target[i * 3 + 1] = -source[j * 3 + 2];
    target[i * 3 + 2] = source[j * 3 + 1];
  }
  const map = new Map();
  for (const row of rows) {
    const id = group.vertexRuns && row.id.endsWith('.R') ? -1 : 1;
    assert(!map.has(id));
    map.set(id, { ...row, source: new Uint32Array(row.ao.length), vertices: 0, indices: 0 });
  }
  let point = 0,
    index = 0;
  for (const run of group.vertexRuns || [count]) {
    const row = map.get(Math.sign(run));
    for (let k = 0; k < Math.abs(run); k++) {
      const j = row.vertices++;
      row.source[j] = point;
      copyPoint(p, point, row.p, j);
      copyPoint(n, point, row.n, j);
      ao[point++] = row.ao[j];
    }
  }
  for (const run of group.faceRuns || [length / 3]) {
    const row = map.get(Math.sign(run));
    for (let k = 0; k < 3 * Math.abs(run); k++) t[index++] = row.source[row.t[row.indices++]];
  }
  assert.equal(point, count);
  assert.equal(index, length);
  for (const row of map.values()) {
    assert.equal(row.vertices, row.ao.length);
    assert.equal(row.indices, row.t.length);
  }
  verifyHash({ p, n, t, ao }, group);
}

function native(study) {
  const offsets = new Map();
  const bounds = {};
  let pos = 0,
    normal = 0,
    number = 0,
    vertices = 0,
    triangles = 0,
    peak = 0;
  for (const group of proof.groups) {
    const pieces = [];
    assert.equal(number, group.first);
    for (let j = 0; j < group.count; j++) {
      const row = table.entries[number];
      assert.equal(row.mat, group.mat);
      assert.equal(row.section, group.section);
      const { points: p, faces: t, ao, end } = readNative(geometry, pos, row);
      const box = (bounds[row.group.split('|')[2]] ??= [
        Infinity,
        Infinity,
        Infinity,
        -Infinity,
        -Infinity,
        -Infinity,
      ]);
      for (let i = 0; i < p.length; i += 3) {
        box[0] = Math.min(box[0], p[i]);
        box[1] = Math.min(box[1], -p[i + 2]);
        box[2] = Math.min(box[2], p[i + 1]);
        box[3] = Math.max(box[3], p[i]);
        box[4] = Math.max(box[4], -p[i + 2]);
        box[5] = Math.max(box[5], p[i + 1]);
      }
      const n = normals.subarray(normal, normal + 3 * row.n);
      verifyHash({ p, t, n, ao }, proof.rows[number]);
      pos = end;
      normal += n.length;
      vertices += row.n;
      triangles += row.t;
      pieces.push({ id: row.group, p, n, t, ao });
      const current = offsets.get(row.group) || 0;
      const mesh = study.families.get(row.group).children[current];
      offsets.set(row.group, current + 1);
      assert.equal(mesh.name, row.mat);
      const g = mesh.geometry;
      assert.equal(sha(new Uint32Array(g.index.array)), sha(t));
      assert.equal(sha(g.attributes.visibility.array), sha(ao));
      assert.equal(sha(g.attributes.normal.array), sha(new Float32Array(n)));
      const actual = g.attributes.position.array;
      assert.equal(actual.length, p.length);
      for (let i = 0; i < p.length; i++) {
        if (actual[i] !== Math.fround(p[i] * 0.001)) throw Error('Position conversion changed ' + row.group);
        peak = Math.max(peak, Math.abs(actual[i] * 1000 - p[i]));
      }
      number++;
    }
    recover(pieces, group);
  }
  assert.equal(pos, geometry.byteLength);
  assert.equal(normal, normals.length);
  assert.equal(number, proof.rows.length);
  assert.deepEqual(JSON.parse(JSON.stringify(bounds)), table.partBounds);
  assert.deepEqual(table.nativeSurfaces, { schema: 1, rows: number, vertices, polygons: triangles });
  for (const [id, g] of study.families) assert.equal(offsets.get(id), g.children.length);
  assert(peak < 0.00012);
  return { rows: number, originalGroups: proof.groups.length, vertices, triangles, maxAxisErrorMM: peak };
}

function checkCameras(study, view) {
  const f = table.camera;
  for (const side of [1, -1]) {
    const points =
      side === 1
        ? [
            [565, 720],
            [1403, 709],
          ]
        : [
            [1375, 740],
            [515, 726],
          ];
    const fit = cameraFit(f, { width: 1660, height: 992, points, hfov: 21, yaw: 21, pitch: 6 });
    const pose = scenePose(f, fit);
    const camera = new PerspectiveCamera(pose.vfov, pose.aspect, 0.03, 300);
    camera.position.set(...pose.eye);
    camera.up.set(...pose.up);
    camera.lookAt(camera.position.clone().add(new Vector3(...pose.direction)));
    camera.updateMatrixWorld();
    for (const [i, [x, y, z]] of anchorPoints(f, side).entries()) {
      const q = new Vector3(x * 0.001, (z - f.radius) * 0.001, (f.front - y) * 0.001)
        .add(study.root.position)
        .project(camera);
      near(((q.x + 1) * fit.width) / 2, points[i][0]);
      near(((1 - q.y) * fit.height) / 2, points[i][1]);
      const axle = i ? 'rear' : 'front';
      const key = 'gp97|body|wheels.' + axle + '.wheel.' + (side > 0 ? 'L' : 'R');
      const face = study.families.get(key).children.find((m) => m.name === 'alloy');
      const coords = face.geometry.attributes.position.array;
      let nearest = Infinity;
      for (let v = 0; v < coords.length; v += 3) {
        nearest = Math.min(
          nearest,
          Math.hypot(coords[v] * 1000 - x, coords[v + 1] * 1000, coords[v + 2] * 1000 + y - f.front)
        );
      }
      // The cap pole is a ring of radius 0.1, never an invented center vertex.
      near(nearest, 0.1, 0.001);
    }
  }
  assert(view.focusBounds('hoodDetail').min.z > 0);
  assert(view.focusBounds('trunkDetail').max.z < 0);
  assert.equal(view.focusBounds('side'), null);
}

// Sample the two independent, unposed meshes along the wheel axis in the
// common hub frame. Account for the cradle's storage pivot only. A visible
// overlap is an observation about these references, never a physical fit test.
function spanAt(mesh, side, hubX, cradleFrame) {
  const { index, attributes } = mesh.geometry;
  const p = attributes.position.array;
  const vertices = [];
  for (let j = 0; j < p.length; j += 3) {
    vertices.push([
      side * p[j] * 1000 - hubX,
      -p[j + 2] * 1000 + (cradleFrame ? 1458.292 : 0),
      p[j + 1] * 1000 - (cradleFrame ? 325.4266 : 0),
    ]);
  }
  const t = index.array;
  return (y, z) => {
    const hits = [];
    for (let k = 0; k < t.length; k += 3) {
      const a = vertices[t[k]],
        b = vertices[t[k + 1]],
        c = vertices[t[k + 2]];
      if (a[0] < 0) continue;
      const dy = b[1] - a[1],
        dz = b[2] - a[2],
        ey = c[1] - a[1],
        ez = c[2] - a[2];
      const det = dy * ez - dz * ey;
      if (Math.abs(det) < 1e-10) continue;
      const u = ((y - a[1]) * ez - (z - a[2]) * ey) / det;
      const v = (dy * (z - a[2]) - dz * (y - a[1])) / det;
      if (u >= -1e-9 && v >= -1e-9 && u + v <= 1 + 1e-9)
        hits.push(a[0] + (b[0] - a[0]) * u + (c[0] - a[0]) * v);
    }
    hits.sort((a, b) => a - b);
    const unique = hits.filter((v, i) => !i || v - hits[i - 1] > 1e-6);
    assert.equal(unique.length, 2, 'Expected two distinct axial crossings at ' + y + ', ' + z);
    return unique;
  };
}

function cradleDatums(path, study) {
  const store = makeAssetStore();
  const file = join(path, 'chassis.gz');
  const index = read(join(path, 'chassis.json'));
  store.read(JSON.parse(index), decompress(file));
  const hub = store.families.get('w02|fixed|hub');
  const maxError = { hubCenterMM: 0, studCircleMM: 0 };
  const front = proof.measurements.runningGear.front;
  const sides = {};
  for (const side of [-1, 1]) {
    const suffix = side > 0 ? 'L' : 'R';
    // Remove the storage pivot from the existing 0.1 mm representation.
    function points(name) {
      const a = hub.children.find((m) => m.name === name).geometry.attributes.position.array;
      const v = [];
      for (let i = 0; i < a.length; i += 3)
        if (side * a[i] > 0)
          v.push([side * a[i] * 1000, -a[i + 2] * 1000 + 1458.292, a[i + 1] * 1000 - 325.4266]);
      return v;
    }
    const min = (rows, k) => Math.min(...rows.map((v) => v[k]));
    const max = (rows, k) => Math.max(...rows.map((v) => v[k]));
    const center = (rows, k) => (min(rows, k) + max(rows, k)) / 2;
    const datum = points('wDatum');
    const hubX = table.camera.d.frontTrack / 2;
    const distance = Math.hypot(center(datum, 0) - hubX, center(datum, 1), center(datum, 2));
    maxError.hubCenterMM = Math.max(maxError.hubCenterMM, distance);
    assert(distance < 0.05);
    const pivot = points('wPivot');
    near(max(pivot, 0) - hubX, table.runningGear.estimatedOffset, 0.05);
    const rotor = study.families
      .get('gp97|body|wheels.front.brakes.' + suffix)
      .children.find((m) => m.name === 'cast');
    const flangeLine = spanAt(
      hub.children.find((m) => m.name === 'wPivot'),
      side,
      hubX,
      true
    );
    const discLine = spanAt(rotor, side, hubX, false);
    const samples = [];
    // Stay clear of the pilot and bolt apertures and avoid the mesh seams.
    for (const radius of [42, 47, 68])
      for (let i = 0; i < 12; i++) {
        const angle = ((i + 0.23) * Math.PI) / 6;
        const y = radius * Math.sin(angle),
          z = radius * Math.cos(angle);
        const flange = flangeLine(y, z),
          web = discLine(y, z);
        const overlap = Math.max(0, Math.min(flange[1], web[1]) - Math.max(flange[0], web[0]));
        near(overlap, 7, 0.05);
        samples.push({ radius, y, z, flange, web, overlap });
      }
    // These are reference cylinders. A nominal diameter does not define the stack.
    const studs = points('steelBolt').filter(([x]) => x > hubX + 44);
    const occupied = new Set();
    const hardware = [];
    for (let j = 0; j < 5; j++) {
      const angle = (j * 2 * Math.PI) / 5;
      const cluster = studs.filter(
        ([, y, z]) => Math.hypot(y - 57.5 * Math.sin(angle), z - 57.5 * Math.cos(angle)) < 7
      );
      assert(cluster.length > 0);
      for (const v of cluster) occupied.add(v);
      const circle = 2 * Math.hypot(center(cluster, 1), center(cluster, 2));
      near(circle, 115, 0.1);
      maxError.studCircleMM = Math.max(maxError.studCircleMM, Math.abs(circle - 115));
      const y = center(cluster, 1),
        z = center(cluster, 2);
      const separation = Math.min(...front.rotor.imported.holes.map(([u, v]) => Math.hypot(u - y, v - z)));
      near(separation, 1.5, 0.06);
      const tip = max(cluster, 0) - hubX;
      const covers = table.partBounds['wheels.front.covers.' + suffix];
      const coverEnd = side * (side > 0 ? covers[3] : covers[0]) - hubX;
      near(coverEnd, 88, 1e-6);
      hardware.push({ y, z, separation, tip, coverEnd });
    }
    assert.equal(occupied.size, studs.length);
    sides[suffix] = { samples, hardware };
  }
  return {
    ...maxError,
    chassisSha256: sha(read(file)),
    indexSha256: sha(index),
    sides,
    units: 'mm',
    axes: 'X outboard from wheel center plane, Y aft and Z up from hub center.',
    scope:
      'Unposed float32 mesh samples. Cradle reference on a 0.1 mm grid. The estimated web overlaps the reference flange. Keep separate. No fit conclusion.',
  };
}

function selections(study, cfg, view, floor) {
  for (const side of ['L', 'R']) {
    const finishes = (lamp) =>
      study.families.get('gp97|body|' + lamp + '.' + side).children.map((m) => m.material.name);
    const front = finishes('headlamp'),
      rear = finishes('taillamp');
    assert(['carmine', 'markerRed'].every((k) => rear.includes(k) && !front.includes(k)));
    assert(['citrine', 'signal'].every((k) => front.includes(k) && !rear.includes(k)));
    assert.deepEqual(table.palette.carmine, table.palette.candy);
    assert.deepEqual(table.palette.markerRed, table.palette.lampred);
  }
  const values = () => [...study.families.values()];
  const visible = () => values().filter((g) => g.visible);
  const paint = values()
    .flatMap((g) => g.children)
    .find((m) => m.name === 'paint').material;
  const wheel = study.families.get('gp97|body|wheels.front.wheel.L').children.find((m) => m.name === 'alloy');
  const stockColor = wheel.material.color.toArray();
  for (const [id, entry] of gpPaint.entries()) {
    cfg.paint = id;
    view.update();
    assert.deepEqual(paint.color.toArray(), entry[2]);
    assert.deepEqual(wheel.material.color.toArray(), stockColor);
  }
  for (const layer of Object.keys(gpLayers)) {
    cfg.only = 'layer.' + layer;
    view.update();
    assert(visible().length > 0 && visible().every((g) => gpParts.get(g.userData.piece).layer === layer));
  }
  for (const [id, part] of gpParts) {
    cfg.only = id;
    cfg.blade = part.blade || 'manual';
    view.update();
    assert.deepEqual(
      visible().map((g) => g.userData.piece),
      [id]
    );
    const b = gpExtents(table, cfg);
    assert.equal(b.parts.length, 1);
    assert.equal(b.parts[0].name, part.name);
    assert.deepEqual(b.min.concat(b.max), table.partBounds[id]);
    assert.equal(
      b.triangles,
      visible()[0].children.reduce((s, m) => s + m.geometry.index.count / 3, 0)
    );
    assert.equal(
      b.vertices,
      visible()[0].children.reduce((s, m) => s + m.geometry.attributes.position.count, 0)
    );
    if (part.layer === 'brakes') {
      near(b.span[0], id.includes('front') ? 52 : 50.5);
      for (const diameter of b.span.slice(1)) near(diameter, 278, 0.06);
    }
    if (part.layer === 'covers') {
      near(b.span[0], 29);
      assert.equal(b.triangles, 5 * proof.measurements.runningGear.front.wheelNutCover.triangles);
    }
    assert(!floor.visible);
  }
  cfg.only = 'doorFront.L';
  cfg.spread = 88;
  cfg.wheel = 'silver';
  cfg.blade = 'service';
  view.update();
  const selected = visible()[0],
    at = selected.position.clone();
  assert(at.x > 0 && view.lock());
  assert.equal(view.focusBounds('hoodDetail'), null);
  assert.equal(wheel.material.name, 'QD1 + 15P · silver');
  assert.deepEqual(wheel.material.color.toArray(), table.palette.alloy[0]);
  view.assembled();
  assert(visible().length === 72 && visible().every((g) => g.position.length() === 0));
  assert(!visible().some((g) => g.name.includes('wiper.manual')));
  view.update();
  assert(visible().length === 1 && visible()[0].position.equals(at) && visible()[0] === selected);
  Object.assign(cfg, gpOptions());
  cfg.hidden.add('tires');
  view.update();
  const onCar = [...gpParts]
    .filter(([, part]) => !['tires', 'rearview', 'defog'].includes(part.layer) && part.blade !== 'service')
    .map(([key]) => key);
  assert(!floor.visible);
  assert.deepEqual(new Set(visible().map((g) => g.userData.piece)), new Set(onCar));
  cfg.hidden.clear();
  view.update();
  assert(floor.visible && visible().length === 74 && !view.lock());
  assert.deepEqual(wheel.material.color.toArray(), stockColor);
  Object.assign(cfg, gpOptions());
  view.update();
}

async function inspectExport(study, cfg, view) {
  const save = () => exportGrandPrix(study.families.values(), cfg, table).arrayBuffer();
  cfg.only = 'wheels.front.brakes.L';
  cfg.spread = 75;
  view.update();
  const exploded = inspectGLB(await save(), study, cfg);
  const measured = gpExtents(table, cfg);
  assert.equal(exploded.triangles, proof.measurements.runningGear.front.rotor.triangles);
  cfg.spread = 0;
  view.update();
  assert.deepEqual(measured, gpExtents(table, cfg));
  assert.equal(exploded.sha256, inspectGLB(await save(), study, cfg).sha256);
  cfg.only = 'layer.wipers';
  cfg.blade = 'service';
  view.update();
  assert.equal(inspectGLB(await save(), study, cfg).parts, 2);
  cfg.only = 'layer.wheels';
  cfg.wheel = 'white';
  view.update();
  assert.equal(inspectGLB(await save(), study, cfg).parts, 4);
  cfg.only = 'layer.covers';
  view.update();
  const covers = inspectGLB(await save(), study, cfg);
  assert.equal(covers.parts, 4);
  assert.equal(covers.triangles, proof.measurements.runningGear.front.wheelNutCover.triangles * 20);
  cfg.only = 'heater';
  view.update();
  assert.equal(inspectGLB(await save(), study, cfg).parts, 1);
  cfg.only = 'insideMirror';
  view.update();
  assert.equal(inspectGLB(await save(), study, cfg).parts, 1);
  cfg.only = '';
  cfg.hidden = new Set(Object.keys(gpLayers));
  view.update();
  assert.equal(gpExtents(table, cfg), null);
  assert.throws(save, /Show at least one part/);
  Object.assign(cfg, gpOptions());
  view.update();
  const buffer = await save();
  const summary = inspectGLB(buffer, study, cfg);
  assert.equal(summary.parts, 72);
  assert.equal(
    summary.triangles,
    table.entries.filter((r) => gpVisible(r.group.split('|')[2], cfg)).reduce((s, r) => s + r.t, 0)
  );
  if (output && output !== '-') writeFileSync(output, new Uint8Array(buffer), { flag: 'wx' });
  return summary;
}

assert.throws(
  () =>
    readGrandPrix({ ...table, application: { ...table.application, body: 'Coupe' } }, geometry, normalBuffer),
  /mismatched/
);
assert.throws(() => readGrandPrix({ ...table, partBounds: {} }, geometry, normalBuffer), /mismatched/);
const falseHood = table.partBounds.hood.slice();
// A small enough change to disappear on the 32-bit display must still fail.
falseHood[3] += 1e-7;
assert.throws(
  () =>
    readGrandPrix({ ...table, partBounds: { ...table.partBounds, hood: falseHood } }, geometry, normalBuffer),
  /Native measurements/
);
assert.throws(
  () => gpExtents({ ...table, partBounds: { ...table.partBounds, hood: [2, 0, 0, 1, 1, 1] } }, gpOptions()),
  /invalid/
);
assert.throws(
  () => readGrandPrix({ ...table, entries: table.entries.slice(1) }, geometry, normalBuffer),
  /mismatched/
);
assert.throws(() => readGrandPrix(table, geometry, new ArrayBuffer(8)), /mismatched/);
assert.throws(() => readGrandPrix(table, new ArrayBuffer(8), normalBuffer), /size/);
const first = normals[0];
normals[0] = NaN;
assert.throws(() => readGrandPrix(table, geometry, normalBuffer), /normal/);
normals[0] = first;
const study = readGrandPrix(table, geometry, normalBuffer);
const floor = { visible: false },
  cfg = gpOptions(),
  view = grandPrixView(study, cfg, floor);
view.update();
assert(study.families.size === gpParts.size);
const decoded = native(study);
console.log('Verified native', decoded);
checkCameras(study, view);
selections(study, cfg, view, floor);
const datums = cradle && cradle !== '-' ? cradleDatums(cradle, study) : null;
if (datums)
  console.log(
    'Cradle reference deviations',
    datums.hubCenterMM,
    datums.studCircleMM,
    datums.sides.L.samples[0],
    datums.sides.L.hardware[0]
  );
const photo = photoChecks(study, view, cfg, proof);
console.log('Rim-only registration', photo.reference);
const glb = await inspectExport(study, cfg, view);
console.log('Verified assembled GLB', glb);
const extents = gpExtents(table, gpOptions());
for (const [index, key] of ['withMirrors', 'length', 'height'].entries())
  near(extents.span[index], table.inspection[key], 0.1);
const alternatives = [...gpParts.keys()]
  .filter((k) => !gpVisible(k, gpOptions()))
  .map(
    (key) =>
      gpExtents(table, { ...gpOptions(), only: key, blade: gpParts.get(key).blade || 'manual' }).parts[0]
  );
if (report)
  writeFileSync(
    report,
    JSON.stringify(
      {
        revision: table.revision,
        decoded,
        datums,
        photo,
        glb,
        extents,
        alternatives,
        inspection: table.inspection,
        measurements: proof.measurements,
      },
      null,
      2
    ) + '\n',
    { flag: 'wx' }
  );
