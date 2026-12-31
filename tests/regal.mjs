// Reopen the exported GLB independently, then project actual surface landmarks.
// Usage: node tests/regal.mjs build/Regal-GS
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { cameraFit } from '../app/coach/camera.mjs';
import { compareSide, referenceCase } from '../app/coach/side-checks.mjs';

const file = join(process.argv[2], 'Regal-GS-1997-Study');
const raw = readFileSync(file + '.glb');
const size = raw.readUInt32LE(12);
const doc = JSON.parse(raw.subarray(20, 20 + size));
const binary = 28 + size;
assert.equal(raw.toString('ascii', 0, 4), 'glTF');
assert.equal(raw.readUInt32LE(4), 2);
assert.equal(raw.readUInt32LE(8), raw.length);
assert.equal(doc.buffers[0].byteLength, raw.length - binary);
assert.equal(doc.extras.units, 'm');
assert.match(doc.extras.application, /L67/);
assert.match(doc.extras.scope, /estimated/);
const revised = ['reg97-gs-study-2', 'reg97-gs-study-2.1'].includes(doc.extras.revision);
if (revised) {
  assert.equal(doc.extras.assessment.confidence, 'Low');
  assert.equal(doc.extras.assessment.accuracy, 'Visual study');
  assert.deepEqual(doc.asset.extras.assessment, doc.extras.assessment);
} else assert.equal(doc.extras.revision, 'reg97-gs-study-1');
assert.deepEqual(
  doc.scenes[0].nodes,
  doc.nodes.map((_, i) => i)
);
const v = (index) => {
  const a = doc.accessors[index],
    b = doc.bufferViews[a.bufferView];
  const Type = a.componentType === 5126 ? Float32Array : Uint32Array;
  return new Type(raw.buffer, raw.byteOffset + binary + b.byteOffset, b.byteLength / 4);
};
let triangles = 0;
const names = new Map();
const box = () => ({ low: [Infinity, Infinity, Infinity], high: [-Infinity, -Infinity, -Infinity] });
const expand = (b, p) => {
  for (let i = 0; i < 3; i++) {
    b.low[i] = Math.min(b.low[i], p[i]);
    b.high[i] = Math.max(b.high[i], p[i]);
  }
};
const overall = box();
for (const [i, mesh] of doc.meshes.entries()) {
  assert.deepEqual(doc.nodes[i], { name: mesh.name, mesh: i });
  assert.ok(!names.has(mesh.name));
  names.set(mesh.name, mesh);
  for (const prim of mesh.primitives) {
    const p = v(prim.attributes.POSITION),
      n = v(prim.attributes.NORMAL),
      t = v(prim.indices);
    assert.equal(n.length, p.length);
    triangles += t.length / 3;
    for (let k = 0; k < n.length; k += 3) {
      const unit = n[k] ** 2 + n[k + 1] ** 2 + n[k + 2] ** 2;
      assert.ok(Math.abs(unit - 1) < 1e-5, mesh.name);
      if (!mesh.name.startsWith('mirror')) expand(overall, [1000 * p[k], -1000 * p[k + 2], 1000 * p[k + 1]]);
    }
    for (let j = 0; j < t.length; j += 3) {
      const a = 3 * t[j],
        b = 3 * t[j + 1],
        c = 3 * t[j + 2];
      const x = p[b] - p[a],
        y = p[b + 1] - p[a + 1],
        z = p[b + 2] - p[a + 2];
      const u = p[c] - p[a],
        w = p[c + 1] - p[a + 1],
        r = p[c + 2] - p[a + 2];
      assert.ok(
        Number.isFinite(x + y + z + u + w + r) && (y * r !== z * w || z * u !== x * r || x * w !== y * u),
        mesh.name
      );
    }
  }
}
function points(name, finish) {
  const a = [];
  for (const row of names.get(name).primitives) {
    if (finish && doc.materials[row.material].name !== finish) continue;
    const p = v(row.attributes.POSITION);
    for (let i = 0; i < p.length; i += 3) a.push([1000 * p[i], -1000 * p[i + 2], 1000 * p[i + 1]]);
  }
  assert.ok(a.length, name);
  return a;
}
const center = (pts) => {
  const b = box();
  for (const p of pts) expand(b, p);
  return b.low.map((value, i) => (value + b.high[i]) / 2);
};
const near = (p, q, eps = 0.001) => assert.ok(Math.abs(p - q) < eps, p + ' vs ' + q);
const envelope = overall.high.map((x, i) => x - overall.low[i]);
for (const [k, d] of [72.7, 196.2, 56.6].entries()) near(envelope[k], 25.4 * d, 0.25);
near(overall.low[2], -330);
for (const [axle, y, track] of [
  ['front', 0, 62],
  ['rear', 109, 61.3],
]) {
  for (const side of ['L', 'R']) {
    const tire = center(points(axle + 'Tire.' + side, 'rubber'));
    near(tire[0], (side === 'L' ? 1 : -1) * track * 12.7);
    near(tire[1], y * 25.4);
    near(center(points(axle + 'Alloy.' + side))[2], 0);
  }
}
assert.ok(points('fuel').every((p) => p[0] > 0));
assert.ok(points('tips').every((p) => p[0] < 0));
assert.ok(!names.has('fuel.R'));
const marks = {
  mirror: center(points('mirrorCap.L', 'pearl')),
  frontPull: center(points('frontPull.L', 'pearl')),
  rearPull: center(points('rearPull.L', 'pearl')),
  fuel: center(points('fuel', 'pearl')),
};
function edge(name, material, height, last) {
  const band = points(name + '.L', material).filter(([, , z]) => Math.abs(z - height) < 5);
  return band.reduce((a, b) => ((last ? b[1] > a[1] : b[1] < a[1]) ? b : a));
}
marks.frontDoor = edge('frontDoor', 'pearl', 0.46 * 56.6 * 25.4 - 330, false);
marks.rearDoor = edge('rearDoor', 'pearl', 0.57 * 56.6 * 25.4 - 330, true);
marks.post = center([edge('frontGlass', 'solar', 665, true), edge('rearGlass', 'solar', 665, false)]);
marks.quarter = points('fixedGlass.L', 'solar').reduce((a, b) => (a[1] > b[1] ? a : b));
console.log('Export', { parts: names.size, triangles, envelopeMM: envelope }, 'Landmarks', marks);
const frame = {
  w: 72.7 * 12.7,
  front: 0,
  rear: 109 * 25.4,
  radius: 0,
  cap: [100, 100],
  d: { frontTrack: 62 * 25.4, rearTrack: 61.3 * 25.4 },
};
const pack = (f) => JSON.parse(readFileSync(new URL('../packs/' + f + '.json', import.meta.url)));
const catalog = { fleet: pack('gm-3800'), profiles: { reg97: pack('profiles/reg97') } };
const photos = pack('side-checks').filter((p) => p.profile === 'reg97');
assert.equal(photos.filter((p) => p.role === 'holdout').length, 2);
const checked = [];
for (const photo of photos) {
  const { project, side } = cameraFit(frame, photo);
  const [[u, v], [a, b]] = photo.points,
    dx = a - u,
    dy = b - v;
  const baseline = compareSide(referenceCase(catalog, photo), photo);
  const result = {};
  for (const [name, [i, j]] of Object.entries(photo.marks)) {
    const [x, y, z] = marks[name];
    const [m, n] = project([x * side, y, z]);
    const along = (100 * ((m - i) * dx + (n - j) * dy)) / (dx * dx + dy * dy);
    const normal = (100 * ((n - j) * dx - (m - i) * dy)) / (dx * dx + dy * dy);
    assert.ok(Number.isFinite(along + normal));
    const original = baseline.rows.find((r) => r.key === name).percent;
    if (photo.role === 'holdout') checked.push({ name, original, along, normal });
    result[name] = [original, along, normal].map((k) => +k.toFixed(2));
  }
  console.log(
    photo.year,
    photo.role,
    side > 0 ? 'left' : 'right',
    '% hub span [placeholder along, study along, study normal]',
    result
  );
}
// These are image-space regression limits for this revision, not physical tolerances.
assert.equal(checked.length, 15);
for (const key of ['original', 'along', 'normal']) {
  const offsets = checked.map((row) => Math.abs(row[key]));
  console.log(
    key,
    'mean absolute %',
    offsets.reduce((a, b) => a + b) / offsets.length,
    'maximum',
    Math.max(...offsets)
  );
}
assert.ok(checked.every((r) => Math.abs(r.along) < 1 && Math.abs(r.normal) < 2.5));
assert.ok(checked.filter((r) => r.name === 'quarter').every((r) => Math.abs(r.along) < 0.3));

// The second 1997 GS informed r2. These are repeatable image comparisons,
// including the sensitivity to focal angle. They are not a blind test.
const evidence = (file) =>
  JSON.parse(readFileSync(new URL('../vehicles/reg97/' + file + '.json', import.meta.url)));
const { source, camera, views } = evidence('side-checks');
assert.ok(evidence('evidence').evidence.some((e) => e.id === source && e.type === 'photo'));
assert.deepEqual(
  views.map((r) => r.view),
  [4, 10]
);
if (revised) {
  // Keep the edge of the underlying pane and the visible black ceramic border distinct.
  marks.ceramic = points('fixedGlass.frit.L', 'gap').reduce((a, b) => (a[2] < b[2] ? a : b));
  assert.ok(marks.ceramic[1] < marks.quarter[1]);
}
const strip = (part, y, radius) => points(part + '.L').filter((p) => Math.abs(p[1] - y) < radius);
const shapes = {
  frontArch: [points('frontWing.hem.L'), 'top'],
  rearArch: [points('quarter.hem.L'), 'top'],
  crown: [points('roof.L'), 'top'],
  deck: [points('deck.edge.L'), 'rearHeight'],
  nose: [points('nose.L'), 'front'],
  tail: [points('tail.L'), 'rear'],
  tip: [points('headlamp.L'), 'rear'],
  rearLight: [points('tailLamp.L'), 'front'],
  sill: [strip('frontDoor.lower', 1485, 85), 'bottom'],
  belt: [strip('windowSill', 1500, 30), 'height'],
  trim: [strip('frontDoorStrip', 1400, 10), 'height'],
  divider: [points('divider.L'), 'middle'],
  cowl: [points('windscreen.L').filter((p) => p[0] > 650), 'bottom'],
};
function projectedEdge(pts, mode, project, side, [x, y]) {
  let left = Infinity,
    right = -Infinity,
    top = Infinity,
    bottom = -Infinity,
    rearHeight;
  for (const p of pts) {
    const [a, b] = project(p);
    if (a * side > right) rearHeight = b;
    left = Math.min(left, a * side);
    right = Math.max(right, a * side);
    top = Math.min(top, b);
    bottom = Math.max(bottom, b);
  }
  return {
    front: left - side * x,
    rear: right - side * x,
    middle: (right + left) / 2 - side * x,
    rearHeight: rearHeight - y,
    top: top - y,
    bottom: bottom - y,
    height: (bottom + top) / 2 - y,
  }[mode];
}
const absMean = (values) => values.reduce((sum, x) => sum + Math.abs(x), 0) / values.length;
const two = (x) => +x.toFixed(2);
// Use the transparent surfaces for a second reading. An internal housing
// return can extend beyond the visible lens in the side projection.
const lenses = {
  tip: points(revised ? 'headlamp.cover.L' : 'headlamp.L', 'lens'),
  rearLight: points('tailLamp.L', 'rubyLens'),
};
for (const hfov of [camera.hfov, ...camera.testHfov]) {
  const lamps = [];
  const covers = [];
  for (const photo of views) {
    const fitted = cameraFit(frame, { ...photo, ...camera, hfov });
    const { side } = fitted;
    const project = ([x, y, z]) => fitted.project([side * x, y, z]);
    const [[x0, y0], [x1, y1]] = photo.points;
    const dx = x1 - x0,
      dy = y1 - y0,
      span = Math.hypot(dx, dy);
    const coords = {};
    for (const [key, [x, y]] of Object.entries(photo.marks)) {
      if (!revised && key === 'ceramic') continue;
      const [a, b] = project(marks[key]);
      const along = (100 * ((a - x) * dx + (b - y) * dy)) / span ** 2;
      const normal = (side * 100 * ((b - y) * dx - (a - x) * dy)) / span ** 2;
      coords[key] = [two(along), two(normal)];
      assert.ok(Number.isFinite(along + normal));
      if (revised) assert.ok(Math.max(Math.abs(along), Math.abs(normal)) < 1.6, key);
    }
    const offsets = {};
    for (const [key, [pts, mode]] of Object.entries(shapes)) {
      const value = (100 * projectedEdge(pts, mode, project, side, photo.shape[key])) / span;
      assert.ok(Number.isFinite(value));
      offsets[key] = two(value);
      if (key === 'tip' || key === 'rearLight') {
        lamps.push(value);
        const lens = (100 * projectedEdge(lenses[key], mode, project, side, photo.shape[key])) / span;
        assert.ok(Number.isFinite(lens));
        covers.push(lens);
        offsets[key + 'Lens'] = two(lens);
      }
    }
    console.log('1997 GS photo', photo.view, 'FOV', hfov, '% hub span', coords, offsets);
  }
  assert.equal(lamps.length, 4);
  assert.equal(covers.length, 4);
  console.log('Lamp ends, horizontal mean absolute % of hub span at', hfov, 'degrees', absMean(lamps));
  console.log('Lenses only, horizontal mean absolute % of hub span at', hfov, 'degrees', absMean(covers));
  if (revised)
    assert.ok(
      lamps.every((v) => Math.abs(v) < 0.8),
      'Lamp outline changed'
    );
}
