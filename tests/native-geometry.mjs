import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { gunzipSync } from 'node:zlib';
import { Vector3 } from 'three';
import { makeAssetStore } from '../app/library.mjs';
import { poseBody } from '../app/coach/detail-motion.mjs';
import { allNative, geometryRowBytes, nativeSurface, readNative } from '../app/native-geometry.mjs';
import { exportSurfaces } from '../app/coach/detail-export.mjs';
import { assemblyOrder } from '../app/coach/detail-parts.mjs';

// Encoded independently by tools/native_geometry.py. Exercise negative
// deltas, sign changes, negative zero, partial padding and sub-grid detail.
const floats =
  'r1EAAAAAQr0AAAAASjUAgIAAPAMAwL8AAAAAAAAAAAAAAAAAAACAAACAgIA/AADAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEAAAACAAAAAwAAAAMAAAADAAAAAwAAAP3///9lZmdoaWoAAA==';
const doubles =
  'ABvlAJ1iAfIMAFOsABzkAMc48AH+PwD/AAAAAAAAAAAAAAAAAAAAAAAAAAAAwACAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAEAAAACAAAAZWZnAA==';
const payload = Uint8Array.from(
  Buffer.concat([Buffer.from(floats, 'base64'), Buffer.from(doubles, 'base64')])
).buffer;
const base = { group: 'all|body|shell', mat: 'paint' };
const zones = ['all', 'stock.rolling', 'custom.nose', 's2.both', 's2.L67'];
const [body, wheel, kit, engine, cover] = zones.map((zone) => ({ userData: { zone } }));
for (const groups of [
  [engine, cover, kit, body, wheel],
  [body, wheel, engine, cover, kit],
  [kit, body, wheel, engine, cover],
])
  assert.deepEqual(
    assemblyOrder(groups.values()).map((g) => g.userData.zone),
    zones
  );
const quad = { ...base, encoding: 'native-f32-v1', corners: 4, n: 6, t: 4 };
const tri = { ...base, encoding: 'native-f64-v1', corners: 3, n: 3, t: 1 };
const first = readNative(payload, 0, quad),
  second = readNative(payload, first.end, tri);
assert.equal(geometryRowBytes({ n: 3, t: 1 }), 52);
assert.equal(allNative({ entries: [quad, tri], nativeSurfaces: { rows: 2 } }), true);
assert.equal(allNative({ entries: [quad, base], nativeSurfaces: { rows: 1 } }), false);
assert.equal(allNative(undefined), false);
assert.throws(() => geometryRowBytes({ ...quad, encoding: undefined }), /encoding/);
assert.throws(() => geometryRowBytes({ ...tri, shading: 'unsupported' }), /shading/);
assert.equal(first.end, 112);
assert.equal(second.end, payload.byteLength);
assert.deepEqual(
  first.points,
  Float32Array.of(0.012345, -0, 0, 1, 0, 0, 1, 1, 0, 0, 1, 0, -1, 1, 0, -1, 0, 0)
);
assert.deepEqual(first.faces, Uint32Array.of(0, 1, 2, 3, 3, 4, 5, 0));
assert.deepEqual(first.ao, Uint8Array.of(101, 102, 103, 104, 105, 106));
assert.deepEqual(second.points, Float64Array.of(1 + 2 ** -36, -2, 0, 1.111111, -2, 0, 1, 2, 0));
assert.deepEqual(second.faces, Uint32Array.of(0, 1, 2));
assert.deepEqual(second.ao, Uint8Array.of(101, 102, 103));
for (const corner of [false, true]) {
  const { triangles, normals } = nativeSurface(first.points, first.faces, 4, corner);
  assert.deepEqual([...triangles], [0, 1, 2, 0, 2, 3, 3, 4, 5, 3, 5, 0]);
  for (let i = 0; i < 6; i++) assert.equal(normals[3 * i + 2], 1);
}
for (const override of [{ n: 0 }, { t: -2 }, { n: 3.3 }, { corners: 2 }, { encoding: 'future' }, { t: 3 }])
  assert.throws(() => geometryRowBytes({ ...quad, ...override }));
assert.throws(() => readNative(payload.slice(0, 111), 0, quad), /buffer/);
const broken = payload.slice(0);
new Uint32Array(broken, 72, 1)[0] = 6;
assert.throws(() => readNative(broken, 0, quad), /index/);
const nan = payload.slice(0);
for (const offset of [0, 6, 12, 18]) new Uint8Array(nan)[offset] = 255;
assert.throws(() => readNative(nan, 0, quad), /coordinate/);

const store = makeAssetStore();
store.read(
  { bytes: payload.byteLength, entries: [quad, tri], palette: { paint: [[0.3, 0.5, 0.7], 0.4, 0.5] } },
  payload
);
const [a, b] = store.families.get(base.group).children;
assert.equal(a.geometry.attributes.position.array[0], Math.fround(first.points[0] * 0.001));
assert.deepEqual(a.geometry.attributes.visibility.array, first.ao);
assert.deepEqual(b.geometry.index.array, Uint16Array.of(0, 1, 2));
const glb = exportSurfaces(store.families.values(), () => ({ layer: 'Body', name: 'Shell' }), {
  title: 'Native surface test',
});
const bytes = Buffer.from(await glb.arrayBuffer());
const json = JSON.parse(bytes.subarray(20, 20 + bytes.readUInt32LE(12)));
assert.equal(json.asset.extras.triangles, 5);
assert.deepEqual(
  json.meshes[0].primitives.map((p) => p.extras.sourceEncoding),
  [quad.encoding, tri.encoding]
);
assert.deepEqual(readNative(payload, 0, quad), first);
// Three unequal offsets make it possible to distinguish interpolation
// between consecutive samples from blending every pose with the closed one.
const track =
  'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAHoAhgB6AIYAegCGAEQAuwBEALsARAC7AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAB6AIYAegCGAHoAAABEALsARAC7AEQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAHoAAAAAAAAAAAAAAEMAAAABAAAAAAAAAAEAAAACAAAAAwAAANzc3Nw=';
const moving = Uint8Array.from(Buffer.from(track, 'base64')).buffer;
const cable = { ...quad, group: 'all|01Y|other', n: 4, t: 2, positionFrames: 3 };
assert.equal(geometryRowBytes(cable), moving.byteLength);
assert.throws(() => geometryRowBytes({ ...cable, positionFrames: 0 }));
const animated = makeAssetStore();
animated.read(
  { entries: [cable], bytes: moving.byteLength, palette: { paint: [[0.2, 0.3, 0.4], 0.1, 0.5] } },
  moving
);
const lead = animated.families.get(cable.group);
const sleeve = lead.children[0];
const panel = { hood: { base: [0, 0, 0], top: [1, 1, 1], pivot: [0, 0, 0], range: 1 } };
const state = { hidden: new Set(), style: 'stock', trunk: 0, spread: 0 };
const exportLead = () =>
  exportSurfaces([lead], () => ({ layer: 'Hood', name: 'Sleeve' }), { title: 'Hood' }).arrayBuffer();
const rest = await exportLead();
for (const [hood, z] of [
  [0, 0],
  [25, 0.125],
  [50, 0.25],
  [75, 0.625],
  [100, 1],
  [0, 0],
]) {
  poseBody([lead], panel, { ...state, hood }, false);
  assert.equal(sleeve.getVertexPosition(0, new Vector3()).z, z);
  assert.deepEqual(await exportLead(), rest);
}
poseBody([lead], panel, { ...state, hood: 50, spread: 70 }, false);
assert.equal(lead.visible, false);
console.log('Native coordinates, polygon order, shading, rejected rows and GLB verified.');

// Optional check against private, independently generated source hashes.
// No model, personal design, project path or manifest is included in the test.
function checkSource(geometry, proofs, key) {
  const table = JSON.parse(readFileSync(join(geometry, key + '.json')));
  const proof = JSON.parse(readFileSync(join(proofs, key + '-proof.json')));
  const data = gunzipSync(readFileSync(join(geometry, key + '.gz')));
  const buffer = data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength);
  assert.equal(table.entries.length, proof.length);
  const digest = (array) => createHash('sha256').update(array).digest('hex');
  let offset = 0,
    vertices = 0,
    polygons = 0,
    maxError = 0;
  for (const [i, row] of table.entries.entries()) {
    const { points, faces, ao, end } = readNative(buffer, offset, row);
    const record = proof[i];
    for (const [name, array] of Object.entries({ points, faces, ao }))
      assert.equal(digest(array), record[name], key + ' ' + row.group + ' ' + i + ' ' + name);
    vertices += row.n;
    polygons += faces.length / row.corners;
    for (let j = 0; j < points.length; j++) {
      const error = Math.abs(points[j] - Math.fround(points[j] * 0.001) * 1000);
      maxError = Math.max(maxError, error);
    }
    offset = end;
  }
  assert.equal(offset, buffer.byteLength);
  assert.equal(vertices, table.vertices);
  assert.deepEqual(table.nativeSurfaces, { schema: 1, rows: proof.length, vertices, polygons });
  console.log(key, { rows: proof.length, vertices, polygons, maxDisplayAxisErrorMM: maxError });
}
if (process.argv[2]) {
  assert(process.argv[3], 'Provide the geometry folder and the source hash folder.');
  for (const key of ['stock', 'series']) checkSource(process.argv[2], process.argv[3], key);
}
