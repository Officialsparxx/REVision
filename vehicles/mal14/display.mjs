// The same native store, selected groups and GLB writer as the live Garage.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gunzipSync } from 'node:zlib';
import { makeAssetStore } from '../../app/library.mjs';
import { readNative } from '../../app/native-geometry.mjs';
import { availability, reviewTarget } from '../../app/coach/availability.mjs';
import { exportReview, reviewModel, reviewConfig } from '../../app/coach/exterior-review.mjs';

export const digest = (data) => createHash('sha256').update(data).digest('hex');

export function decode(table, bytes) {
  assert.equal(table.geometrySha256, digest(bytes));
  const data = gunzipSync(bytes);
  assert.equal(data.byteLength, table.bytes);
  const buffer =
    data.byteOffset || data.buffer.byteLength !== data.byteLength
      ? data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength)
      : data.buffer;
  const lib = makeAssetStore();
  lib.floor = {};
  lib.read(table, buffer);
  const counters = new Map();
  let offset = 0;
  for (const row of table.entries) {
    const native = readNative(buffer, offset, row);
    assert.equal(row.encoding, 'native-f64-v1');
    assert.equal(digest(native.points), row.pointsSha256);
    assert.equal(digest(native.faces), row.polygonsSha256);
    offset = native.end;
    const i = counters.get(row.group) || 0;
    const mesh = lib.families.get(row.group).children[i];
    counters.set(row.group, i + 1);
    const p = mesh.geometry.getAttribute('position').array;
    assert.equal(p.length, native.points.length);
    for (let j = 0; j < p.length; j++) {
      if (p[j] !== Math.fround(native.points[j] * 0.001))
        throw Error('Garage changed the scale of ' + row.group);
    }
    const ix = mesh.geometry.getIndex().array;
    assert.equal(ix.length, row.t * 3, row.group);
    const pattern = row.corners === 4 ? [0, 1, 2, 0, 2, 3] : [0, 1, 2];
    let k = 0;
    for (let j = 0; j < native.faces.length; j += row.corners) {
      for (const at of pattern)
        if (ix[k++] !== native.faces[j + at]) throw Error('Topology changed at ' + row.group);
    }
  }
  assert.equal(buffer.byteLength, offset);
  return lib;
}

export function openNative(path) {
  const { localCatalog: catalog, ...table } = JSON.parse(
    readFileSync(join(path, 'Malibu-2014.json'), 'utf8')
  );
  const lib = decode(table, readFileSync(join(path, 'Malibu-2014.gz')));
  assert.equal(reviewTarget([catalog.car], table).variant.trim, catalog.car.variants[0].trim);
  return { catalog, table, lib };
}

export function selection(table, car, profile, variant, lib) {
  const option = {
    body: variant.body,
    id: variant.exterior.bodies[variant.body],
    spec: profile,
    wheel: variant.exterior.wheel,
  };
  const { review, placeholder } = availability([car], car, variant, option, table);
  assert.ok(review && !placeholder);
  const cfg = reviewConfig();
  const model = reviewModel(lib, cfg, review);
  model.update();
  return { review, cfg, model };
}

async function display(path) {
  const {
    catalog: { car, profile },
    table,
    lib,
  } = openNative(path);
  const dir = join(path, 'GLB');
  mkdirSync(dir);
  for (const variant of car.variants) {
    const { review, cfg } = selection(table, car, profile, variant, lib);
    const data = Buffer.from(await exportReview(lib.families.values(), cfg, review).arrayBuffer());
    const filename = 'Malibu-2014-' + review.code + '-Visual-Study.glb';
    writeFileSync(join(dir, filename), data, { flag: 'wx' });
    console.log(filename, review.selectedFaces, 'triangles', data.byteLength, 'bytes');
  }
}

if (process.argv[1] && fileURLToPath(import.meta.url) === resolve(process.argv[1]))
  await display(resolve(process.argv[2]));
