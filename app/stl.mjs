// Read vertices only. The browser never follows paths or executes input.
// A layout remembers the original digest and units, never the STL itself.
export const maxBytes = 16_000_000;
export const maxTriangles = 200_000;
export const scales = Object.freeze({ mm: 1, in: 25.4, m: 1000 });
export const limitMm = 100_000;

function requireCount(n) {
  if (!Number.isInteger(n) || n < 1 || n > maxTriangles)
    throw Error('Choose a mesh with 1 to 200,000 complete triangles.');
}
function decodeBinary(buffer, count) {
  requireCount(count);
  const data = new DataView(buffer);
  const points = new Float32Array(count * 9);
  for (let face = 0; face < count; face++) {
    const offset = 84 + face * 50 + 12;
    for (let k = 0; k < 9; k++) points[9 * face + k] = data.getFloat32(offset + k * 4, true);
  }
  return points;
}
const numeric = /^[+-]?(?:(?:\d+\.?\d*)|(?:\.\d+))(?:e[+-]?\d+)?$/i;
function triple(words, n) {
  const a = words.slice(n);
  if (a.length !== 3 || !a.every((s) => numeric.test(s) && Number.isFinite(Number(s))))
    throw Error('Each STL vertex or normal needs three finite numbers.');
  return a.map(Number);
}
function decodeAscii(buffer) {
  let raw;
  try {
    raw = new TextDecoder('utf-8', { fatal: true }).decode(buffer);
  } catch {
    throw Error('STL binary length is inconsistent or text is unreadable.');
  }
  if (!/^\s*solid(?:[ \t\r\n]|$)/i.test(raw) || raw.includes('\0'))
    throw Error('Select a binary STL with its original byte count, or a single ASCII solid.');
  // 90 characters per facet is a conservative capacity estimate. Check
  // the actual count as we go to handle maximally compact text.
  const points = new Float32Array(9 * Math.min(maxTriangles, Math.ceil(raw.length / 60)));
  const steps = ['facet normal', 'outer loop', 'vertex', 'vertex', 'vertex', 'endloop', 'endfacet'];
  let used = 0,
    step = -1,
    ended = false,
    lineNo = 0;
  for (const m of raw.matchAll(/[^\r\n]+/g)) {
    lineNo++;
    if (m[0].length > 4096) throw Error('Unusually long STL input line.');
    const line = m[0].trim().toLowerCase();
    if (!line) continue;
    if (ended) throw Error('Import one solid per file. Extra data after endsolid.');
    if (step < 0) {
      step = 0;
      continue;
    }
    if (step === 0 && /^endsolid(?:\s|$)/.test(line)) {
      ended = true;
      continue;
    }
    const words = line.split(/\s+/),
      key = steps[step];
    if (key === 'vertex' && words[0] === key) {
      if (used + 3 > points.length) throw Error('Too many vertices in STL.');
      points.set(triple(words, 1), used);
      used += 3;
    } else if (key === 'facet normal' && words[0] === 'facet' && words[1] === 'normal') {
      triple(words, 2);
    } else if (words.join(' ') !== key) throw Error('Expected ' + key + ' near STL line ' + lineNo + '.');
    step = (step + 1) % steps.length;
  }
  requireCount(used / 9);
  if (step !== 0 || !ended) throw Error('The STL ended before the solid was complete.');
  return points.slice(0, used);
}
function checkTriangle(a, k) {
  const x = a[k + 3] - a[k],
    y = a[k + 4] - a[k + 1],
    z = a[k + 5] - a[k + 2];
  const u = a[k + 6] - a[k],
    v = a[k + 7] - a[k + 1],
    w = a[k + 8] - a[k + 2];
  if (y * w === z * v && z * u === x * w && x * v === y * u)
    throw Error(
      'STL facet ' + (1 + k / 9) + ' has zero area. Inspect or repair the source mesh before importing it.'
    );
}
export function decodeStl(buffer, unit) {
  if (!(buffer instanceof ArrayBuffer) || !buffer.byteLength || buffer.byteLength > maxBytes)
    throw Error('Select a nonempty STL no larger than 16 MB.');
  if (!Object.hasOwn(scales, unit)) throw Error('Choose the source length unit.');
  const n = buffer.byteLength >= 84 ? new DataView(buffer).getUint32(80, true) : 0;
  const isBinary = buffer.byteLength === 84 + n * 50;
  const points = isBinary ? decodeBinary(buffer, n) : decodeAscii(buffer);
  const min = [Infinity, Infinity, Infinity],
    max = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < points.length; i++) {
    const axis = i % 3;
    points[i] *= scales[unit];
    const x = points[i];
    if (!Number.isFinite(x) || Math.abs(x) > limitMm)
      throw Error('STL coordinates must be finite and within 100 m of their origin. Check source units.');
    min[axis] = Math.min(min[axis], x);
    max[axis] = Math.max(max[axis], x);
  }
  for (let k = 0; k < points.length; k += 9) checkTriangle(points, k);
  return { points, min, max, triangles: points.length / 9, format: isBinary ? 'Binary' : 'ASCII' };
}
export async function readStl(buffer, unit) {
  const decoded = decodeStl(buffer, unit);
  if (!globalThis.crypto?.subtle)
    throw Error(
      'This browser cannot verify the file identity here. Use a current browser on the local HTML file or a secure origin.'
    );
  const digest = await globalThis.crypto.subtle.digest('SHA-256', buffer);
  const hash = Array.from(new Uint8Array(digest), (v) => v.toString(16).padStart(2, '0')).join('');
  return { ...decoded, hash, unit };
}
