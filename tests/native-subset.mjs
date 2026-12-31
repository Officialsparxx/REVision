import assert from 'node:assert/strict';
import { createReadStream, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { createGunzip } from 'node:zlib';
import { geometryRowBytes } from '../app/native-geometry.mjs';

// Read selected rows in the original order. No full-vehicle buffer, CAD,
// browser or renderer is needed to test an installed component.
export async function nativeSubset(folder, id, include) {
  const meta = JSON.parse(readFileSync(join(folder, id + '.json')));
  const entries = [];
  const ranges = [];
  let offset = 0,
    bytes = 0;
  for (const row of meta.entries) {
    const size = geometryRowBytes(row);
    if (include(row)) {
      entries.push(row);
      ranges.push({ start: offset, end: offset + size, dest: bytes });
      bytes += size;
    }
    offset += size;
  }
  assert.equal(offset, meta.bytes);
  const data = new ArrayBuffer(bytes);
  const buffer = Buffer.from(data);
  let next = 0;
  offset = 0;
  for await (const block of createReadStream(join(folder, id + '.gz')).pipe(
    createGunzip({ chunkSize: 262144 })
  )) {
    const limit = offset + block.length;
    while (next < ranges.length && ranges[next].start < limit) {
      const { start, end, dest } = ranges[next];
      const a = Math.max(start, offset);
      block.copy(buffer, dest + a - start, a - offset, Math.min(end, limit) - offset);
      if (end > limit) break;
      next++;
    }
    offset = limit;
  }
  assert.equal(offset, meta.bytes);
  assert.equal(next, ranges.length);
  return { meta, entries, data };
}
