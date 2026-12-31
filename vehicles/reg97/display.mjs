// Independent assembled GLB for comparison with Garage's visible-part export.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { gunzipSync } from 'node:zlib';
import { nativeSurface, readNative } from '../../app/native-geometry.mjs';

const stem = join(process.argv[2], 'Regal-GS-1997-Study');
const { rows, palette, nativeSurfaces, ...info } = JSON.parse(readFileSync(stem + '.json'));
assert.ok(!existsSync(stem + '.glb'), 'Keep earlier study files intact');
assert.equal(info.units, 'mm');
assert.equal(nativeSurfaces.rows, rows.length);
assert.equal(
  nativeSurfaces.vertices,
  rows.reduce((n, row) => n + row.n, 0)
);
assert.equal(
  nativeSurfaces.polygons,
  rows.reduce((n, row) => n + row.t / (row.corners - 2), 0)
);
const compressed = readFileSync(stem + '.gz');
assert.equal(createHash('sha256').update(compressed).digest('hex'), info.geometrySha256);
const source = gunzipSync(compressed);
const bytes = source.buffer.slice(source.byteOffset, source.byteOffset + source.byteLength);
const bufferViews = [],
  accessors = [],
  blocks = [],
  materials = [],
  parts = new Map();
let offset = 0,
  size = 0,
  error = 0,
  triangles = 0;
function accessor(a, position = false) {
  const index = a instanceof Uint32Array;
  const spec = {
    bufferView: bufferViews.length,
    type: index ? 'SCALAR' : 'VEC3',
    componentType: index ? 5125 : 5126,
    count: a.length / (index ? 1 : 3),
  };
  if (position) {
    spec.min = [Infinity, Infinity, Infinity];
    spec.max = [-Infinity, -Infinity, -Infinity];
    for (let i = 0; i < a.length; i++) {
      spec.min[i % 3] = Math.min(spec.min[i % 3], a[i]);
      spec.max[i % 3] = Math.max(spec.max[i % 3], a[i]);
    }
  }
  blocks.push(Buffer.from(a.buffer, a.byteOffset, a.byteLength));
  bufferViews.push({ buffer: 0, byteOffset: size, byteLength: a.byteLength, target: index ? 34963 : 34962 });
  size += a.byteLength;
  return accessors.push(spec) - 1;
}
function linear(c) {
  const x = parseInt(c, 16) / 255;
  return x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4;
}
for (const [name, [hex, metallicFactor, roughnessFactor]] of Object.entries(palette)) {
  const clear = Object.hasOwn(info.opacity, name);
  const baseColorFactor = [...hex.match(/../g).map(linear), info.opacity[name] ?? 1];
  materials.push({
    name,
    doubleSided: true,
    alphaMode: clear ? 'BLEND' : 'OPAQUE',
    pbrMetallicRoughness: { baseColorFactor, metallicFactor, roughnessFactor },
  });
}
for (const row of rows) {
  assert.equal(row.encoding, 'native-f64-v1');
  const { points, faces, ao, end } = readNative(bytes, offset, row);
  offset = end;
  assert.deepEqual(
    [points, faces, ao].map((a) => createHash('sha256').update(a).digest('hex')),
    row.sha256,
    row.part
  );
  const { normals, triangles: indices } = nativeSurface(points, faces, row.corners, true);
  triangles += indices.length / 3;
  const p = new Float32Array(points.length);
  for (let i = 0; i < p.length; i++) {
    p[i] = points[i] / 1000;
    error = Math.max(error, Math.abs(1000 * p[i] - points[i]));
  }
  const material = materials.findIndex((m) => m.name === row.material);
  assert.ok(material >= 0);
  if (!parts.has(row.part)) parts.set(row.part, { name: row.part, primitives: [] });
  parts.get(row.part).primitives.push({
    material,
    attributes: { POSITION: accessor(p, true), NORMAL: accessor(normals) },
    indices: accessor(indices),
  });
}
assert.equal(offset, bytes.byteLength);
assert.ok(error < 0.00013);
const meshes = [...parts.values()],
  nodes = meshes.map(({ name }, mesh) => ({ name, mesh }));
const doc = {
  asset: { version: '2.0', generator: 'REVision · Regal GS study', extras: { assessment: info.assessment } },
  extras: { ...info, units: 'm', maxAxisConversionErrorMM: error },
  scene: 0,
  scenes: [{ name: info.vehicle + ' · Exterior visual study', nodes: nodes.map((n) => n.mesh) }],
  meshes,
  nodes,
  materials,
  bufferViews,
  accessors,
  buffers: [{ byteLength: size }],
};
const json = Buffer.from(JSON.stringify(doc)),
  length = (json.length + 3) & ~3;
const head = Buffer.alloc(28 + length, 32);
head.write('glTF');
head.writeUInt32LE(2, 4);
head.writeUInt32LE(head.length + size, 8);
head.writeUInt32LE(length, 12);
head.write('JSON', 16);
json.copy(head, 20);
head.writeUInt32LE(size, 20 + length);
head.write('BIN\0', 24 + length);
const glb = Buffer.concat([head, ...blocks]);
writeFileSync(stem + '.glb', glb, { flag: 'wx' });
console.log({ ...nativeSurfaces, parts: parts.size, triangles, maxAxisConversionErrorMM: error });
