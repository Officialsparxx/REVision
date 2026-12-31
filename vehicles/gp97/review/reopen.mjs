// Import the finished export independently of REVision or its native surface decoder.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { Box3, Matrix4 } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';

const [file, reportFile] = process.argv.slice(2);
const { glb, extents, revision } = JSON.parse(readFileSync(reportFile));
const bytes = readFileSync(file);
assert.equal(bytes.byteLength, glb.bytes);
assert.equal(createHash('sha256').update(bytes).digest('hex'), glb.sha256);
const { scene, asset } = await new GLTFLoader().parseAsync(
  bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength),
  ''
);
assert.equal(asset.version, '2.0');
assert.equal(asset.extras.units, 'metre');
assert.equal(asset.extras.revision, revision);
assert.equal(asset.extras.pose, 'Assembled');
const todo = new Map(extents.parts.map((p) => ['gp97|body|' + p.key, p]));
const materials = new Set();
const identity = new Matrix4();
let batches = 0,
  vertices = 0,
  triangles = 0;
scene.updateMatrixWorld(true);
assert.equal(scene.children.length, new Set(extents.parts.map((p) => p.layer)).size);
for (const layer of scene.children) {
  for (const part of layer.children) {
    const { key, status, nativeBoundsMM } = part.userData;
    const record = todo.get(key);
    assert(record, key);
    todo.delete(key);
    assert.equal(record.status, status);
    assert.equal(record.layer, layer.userData.name);
    assert.deepEqual(nativeBoundsMM, [...record.min, ...record.max]);
    const box = new Box3().setFromObject(part, true);
    const bounds = [box.min.x, -box.max.z, box.min.y, box.max.x, -box.min.z, box.max.y];
    assert.deepEqual(
      bounds,
      nativeBoundsMM.map((v) => Math.fround(0.001 * v))
    );
    let n = 0,
      t = 0;
    part.traverse((o) => {
      assert(o.matrixWorld.equals(identity));
      if (!o.isMesh) return;
      const { index, attributes } = o.geometry;
      assert.equal(index.count % 3, 0);
      assert.equal(attributes.position.count, attributes.normal.count);
      assert(o.material.name && !o.material.map);
      if (key.includes('.covers.')) assert.equal(o.material.name, 'capBlack');
      if (key.includes('.brakes.')) assert.equal(o.material.name, 'cast');
      materials.add(o.material.name);
      batches++;
      n += attributes.position.count;
      t += index.count / 3;
    });
    assert.equal(record.vertices, n);
    assert.equal(record.triangles, t);
    vertices += n;
    triangles += t;
  }
}
assert.equal(todo.size, 0);
assert.equal(extents.parts.length, glb.parts);
assert.equal(batches, glb.batches);
assert.equal(vertices, glb.vertices);
assert.equal(triangles, glb.triangles);
assert(materials.has('QD1 + V2C · polished') && materials.has('paint'));
console.log(
  'GLTFLoader verified',
  glb.parts,
  'parts,',
  materials.size,
  'materials,',
  batches,
  'primitives,',
  vertices,
  'vertices,',
  triangles,
  'triangles.'
);
