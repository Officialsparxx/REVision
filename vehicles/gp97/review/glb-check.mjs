// Byte-level check shared by the two local GP97 review packs.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { gpExtents, gpVisible } from '../../../app/coach/grand-prix.mjs';

const sha = (array) => createHash('sha256').update(array).digest('hex');

export function inspectGLB(buffer, study, cfg) {
  const { table } = study;
  const u = new Uint32Array(buffer, 0, 5);
  assert.deepEqual([...u.subarray(0, 3)], [0x46546c67, 2, buffer.byteLength]);
  assert.equal(u[4], 0x4e4f534a);
  const doc = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, 20, u[3])));
  const start = 28 + u[3];
  assert.deepEqual([...new Uint32Array(buffer, start - 8, 2)], [buffer.byteLength - start, 0x004e4942]);
  const extras = doc.asset.extras;
  assert.equal(extras.units, 'metre');
  assert.equal(extras.pose, 'Assembled');
  assert.equal(extras.wheelbaseMM, 2807);
  assert.deepEqual(extras.application, table.application);
  assert(extras.status.includes(table.status));
  if (cfg.expanded) {
    assert.deepEqual(extras.sourceFrame, table.assembly.series);
    assert.equal(extras.parent, table.assembly.parent);
    assert(extras.precision.includes('Zero-area'));
  }
  assert.equal(extras.revision, table.revision);
  assert(extras.wipers.startsWith(cfg.blade === 'manual' ? '20' : '22'));
  const groups = [...study.families.values()].filter((g) => gpVisible(g.userData.piece, cfg));
  const readings = gpExtents(table, cfg);
  assert.equal(doc.meshes.length, groups.length);
  function values(id) {
    const a = doc.accessors[id],
      v = doc.bufferViews[a.bufferView];
    const T = { 5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array }[a.componentType];
    assert.equal(v.byteOffset % 4, 0);
    assert.equal(a.count * (a.type === 'SCALAR' ? 1 : 3) * T.BYTES_PER_ELEMENT, v.byteLength);
    return new T(buffer, start + v.byteOffset, v.byteLength / T.BYTES_PER_ELEMENT);
  }
  let triangles = 0,
    vertices = 0,
    batches = 0,
    collapsed = 0;
  for (const [i, g] of groups.entries()) {
    const node = doc.nodes.find((n) => n.mesh === i),
      primitives = doc.meshes[i].primitives;
    assert(node && !node.translation && !node.matrix && !node.rotation && !node.scale);
    assert.equal(node.extras.key, g.name);
    assert.deepEqual(node.extras.nativeBoundsMM, table.partBounds[g.userData.piece]);
    assert.equal(node.extras.status, readings.parts.find((p) => p.key === g.userData.piece).status);
    if (cfg.parts.get(g.userData.piece).sources)
      assert.deepEqual(node.extras.sources, cfg.parts.get(g.userData.piece).sources);
    assert.equal(primitives.length, g.children.length);
    for (const [k, prim] of primitives.entries()) {
      const m = g.children[k];
      const p = values(prim.attributes.POSITION),
        t = values(prim.indices),
        n = values(prim.attributes.NORMAL);
      assert.equal(prim.extras.sourceEncoding, 'native-f64-v1');
      assert.equal(doc.materials[prim.material].name, m.material.name);
      assert.equal(sha(p), sha(m.geometry.attributes.position.array));
      assert.equal(sha(t), sha(m.geometry.index.array));
      const source = m.geometry.attributes.normal.array;
      for (let j = 0; j < n.length; j += 3) {
        const x = source[j],
          y = source[j + 1],
          z = source[j + 2];
        const h = Math.sqrt(x * x + y * y + z * z);
        if (n[j] !== Math.fround(x / h) || n[j + 1] !== Math.fround(y / h) || n[j + 2] !== Math.fround(z / h))
          throw Error('GLB normal mismatch');
      }
      for (let j = 0; j < t.length; j += 3) {
        const a = 3 * t[j],
          b = 3 * t[j + 1],
          c = 3 * t[j + 2];
        const x = p[b] - p[a],
          y = p[b + 1] - p[a + 1],
          z = p[b + 2] - p[a + 2];
        const l = p[c] - p[a],
          r = p[c + 1] - p[a + 1],
          s = p[c + 2] - p[a + 2];
        if (x * r === l * y && y * s === r * z && z * l === s * x) collapsed++;
      }
      triangles += t.length / 3;
      vertices += p.length / 3;
      batches++;
    }
  }
  assert.equal(triangles, extras.triangles);
  assert.equal(triangles, readings.triangles);
  assert.equal(vertices, readings.vertices);
  assert.equal(collapsed, 0);
  return {
    parts: groups.length,
    batches,
    vertices,
    triangles,
    collapsed,
    bytes: buffer.byteLength,
    sha256: sha(new Uint8Array(buffer)),
  };
}
