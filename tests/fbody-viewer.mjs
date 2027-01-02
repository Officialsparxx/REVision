/** CPU-only. No WebGL, canvas, page navigation or render. */
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { createInterface } from 'node:readline';
import { gunzipSync } from 'node:zlib';
import { checkRecord } from '../app/records.mjs';
import { decodeHeader, reopen } from '../vehicles/fbody/readback.mjs';

const digest = (bytes) => createHash('sha256').update(bytes).digest('hex');
const json = async (path) => JSON.parse(await readFile(path, 'utf8'));

async function inspect(bytes, spec) {
  assert.equal(digest(bytes), spec.sha256);
  const arr = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  const { document: doc } = decodeHeader(arr);
  const { objects } = await reopen(arr, spec);
  assert.equal(doc.meshes.length, spec.meshes);
  if (spec.kind === 'engine') {
    assert.equal(objects.length, 26);
    assert.equal(spec.meshes, 13);
    assert.equal(spec.sceneTriangles, 510502);
  } else if (spec.kind === 'part') {
    assert.equal(objects.length, spec.meshes);
    assert.equal(doc.asset.extras.hostTransform, null);
    assert.ok(objects.every((p) => p.section === spec.key && p.object.matrixWorld.elements.every(
      (x, i) => x === Number(i % 5 === 0))));
    const shifted = { ...spec, frame: 'Vehicle frame' };
    await assert.rejects(reopen(arr, shifted), /reference, frame or installation/);
  } else {
    assert.deepEqual(doc.asset.extras.sections, spec.sections);
    const wheels = objects.filter((r) => r.section === 'wheel');
    assert.equal(wheels.length, spec.sections.find((r) => r.section === 'wheel').meshes * 4);
    const centers = new Map();
    for (const r of wheels) {
      const [, corner] = r.label.split('.');
      const p = r.object.parent.position;
      centers.set(corner, [p.x * 1000, -p.z * 1000 || 0, p.y * 1000]);
    }
    assert.deepEqual(Object.fromEntries(centers), {
      frontL: [771, 0, 0],
      frontR: [-771, 0, 0],
      rearL: [770, 2566, 0],
      rearR: [-770, 2566, 0],
    });
    assert.equal(objects.length, spec.sections.reduce((n, k) => n + k.meshes * k.instances, 0));
  }
  console.log(spec.kind, 'reopened', objects.length, 'parts and', spec.sceneTriangles, 'triangles');
}

async function packageCheck(path) {
  // Read one file at a time so a native archive and a full vehicle do not
  // need to remain in memory together. Require every block in author order.
  const input = createInterface({ input: createReadStream(path), crlfDelay: Infinity });
  let data, pending;
  let count = 0;
  let blocks = [];
  const tags = new Set();
  const drawing = await readFile(new URL('../vehicles/fbody/camaro.svg', import.meta.url));
  async function finish() {
    if (!pending) return;
    const meta = data.assets[count++];
    assert.equal(meta.key, pending);
    const encoded = Buffer.concat(blocks);
    blocks = [];
    const raw = meta.gzip ? gunzipSync(encoded) : encoded;
    assert.equal(raw.length, meta.bytes);
    assert.equal(digest(raw), meta.sha256);
    const part = data.references.find((r) => r.key === pending);
    const owner = data.references.find((r) => pending.startsWith(r.key + '-') &&
      Object.hasOwn(r.originals, pending.slice(r.key.length + 1)));
    if (part) await inspect(raw, part);
    else if (owner) {
      const file = pending.slice(owner.key.length + 1);
      assert.equal(meta.sha256, owner.originals[file]);
      if (file.endsWith('.step')) assert.equal(raw.subarray(0, 12).toString('ascii'), 'ISO-10303-21');
      if (file.endsWith('.json')) assert.equal(meta.sha256, digest(raw));
    } else if (pending === 'car') await inspect(raw, data.car);
    else if (pending === 'engine') await inspect(raw, data.motor);
    else if (pending === 'step') {
      assert.equal(data.motor.step, meta.sha256);
      assert.equal(raw.subarray(0, 12).toString('ascii'), 'ISO-10303-21');
    } else {
      const native = [...data.car.sections, ...data.references].find((r) => 'native-' + r.section === pending);
      assert.equal(meta.sha256, native.nativeSha256);
      assert.equal(raw.readUInt32LE(0), 0x04034b50);
    }
    pending = undefined;
  }

  for await (const row of input) {
    const line = row.trim();
    if (line.startsWith('<script type="application/octet-stream"')) {
      const start = line.indexOf('">', line.indexOf('data-file='));
      const key = line.slice(line.indexOf('data-file="') + 11, start);
      assert.ok(start > 0 && line.endsWith('</script>'));
      if (pending && pending !== key) await finish();
      pending = key;
      blocks.push(Buffer.from(line.slice(start + 2, -9), 'base64'));
      continue;
    }
    if (line.startsWith('<script type="application/json" id="study">')) {
      assert.equal(data, undefined);
      data = JSON.parse(line.slice(line.indexOf('>') + 1, -9));
      for (const rec of Object.values(data.records)) assert.deepEqual(checkRecord(rec).errors, []);
      assert.equal(data.reports.length, 2);
      assert.deepEqual(data.reports[0].inputs, data.reports[1].inputs);
      assert.equal(data.assets.length, data.car.sections.length + 3 +
        data.references.reduce((n, r) => n + 2 + Object.keys(r.originals).length, 0));
      assert.equal(data.assets.length, new Set(data.assets.map((a) => a.key)).size);
    }
    if (line.includes('src="data:image/svg+xml;base64,')) {
      const coded = line.split('src="data:image/svg+xml;base64,')[1].split('"')[0];
      assert.deepEqual(Buffer.from(coded, 'base64'), drawing);
      tags.add('drawing');
    }
    if (line.includes('SPDX-License-Identifier: GPL-3.0-or-later')) tags.add('notice');
    if (line.includes('The MIT License') || line.includes('MIT License')) tags.add('Three');
    if (line.includes('openCamaroReview')) tags.add('reader');
    if (line === '</html>') tags.add('end');
    assert.ok(!line.includes('<script src=') && !line.includes('<link rel="stylesheet"'));
  }
  await finish();
  assert.equal(count, data.assets.length);
  assert.deepEqual(tags, new Set(['drawing', 'notice', 'Three', 'reader', 'end']));
  console.log('Read all', count, 'files back from the standalone page');
}

const [, , task, target] = process.argv;
if (task === 'packed') {
  await packageCheck(target);
} else if (task === 'car') {
  const spec = await json(join(target, 'review.json'));
  await inspect(await readFile(join(target, spec.file)), { kind: 'car', ...spec });
} else if (task === 'part') {
  const spec = await json(join(target, 'reference.json'));
  assert.equal(spec.kind, 'part');
  assert.equal(digest(await readFile(join(target, 'study.npz'))), spec.nativeSha256);
  await inspect(await readFile(join(target, spec.file)), spec);
} else if (task === 'engine') {
  const meta = await json(join(target, 'glb-checks.json'));
  await inspect(await readFile(join(target, 'LS1-F-body-study.glb')), {
    kind: 'engine',
    sha256: meta.sha256,
    sceneTriangles: meta.assembledTriangles,
    meshes: Object.keys(meta.masters).length,
  });
} else {
  throw Error('Specify car REVIEW_DIR, engine LS1_DIR, part DIR or packed OFFLINE_HTML');
}
