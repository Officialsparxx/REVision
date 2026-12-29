// Native surfaces retain the authored millimetres and polygon order.
// Older triangular rows use a 0.1 mm grid and stored normals.
const formats = new Map([
  ['native-f32-v1', 4],
  ['native-f64-v1', 8],
]);

export function geometryRowBytes({ n, t, encoding, corners, shading = 'face', positionFrames = 1 }) {
  if (![n, t, positionFrames].every((x) => Number.isSafeInteger(x) && x > 0))
    throw Error('Invalid geometry counts.');
  const visibility = 4 * Math.ceil(n / 4);
  if (encoding === undefined && corners === undefined && positionFrames === 1)
    return 12 * (n + t) + visibility;
  if (!formats.has(encoding)) throw Error('Unknown geometry encoding.');
  if (corners !== 3 && corners !== 4) throw Error('Unknown polygon size.');
  if (corners === 4 && t % 2) throw Error('Incomplete quad.');
  if (shading !== 'face' && shading !== 'corner') throw Error('Unknown surface shading.');
  return 3 * n * formats.get(encoding) * positionFrames + (corners === 4 ? 8 : 12) * t + visibility;
}

export function allNative(table) {
  return !!table?.nativeSurfaces && table.nativeSurfaces.rows === table.entries.length;
}

export function readNative(buffer, start, row) {
  const end = start + geometryRowBytes(row);
  if (!formats.has(row.encoding) || end > buffer.byteLength) throw Error('Invalid surface buffer.');
  const { n, t, corners, positionFrames = 1 } = row;
  const Float = formats.get(row.encoding) === 4 ? Float32Array : Float64Array;
  const count = n * positionFrames;
  const points = new Float(3 * count);
  const bytes = new Uint8Array(buffer, start, points.byteLength);
  const bits = new Uint32Array(points.buffer);
  // Add bit-pattern deltas modulo 2^32. Floating-point subtraction would
  // lose low bits, particularly when a surface crosses the origin.
  const stride = bits.length / count;
  for (let word = 0; word < stride; word++) {
    let value = 0;
    for (let i = word * 4 * count, j = word; j < bits.length; i++, j += stride) {
      const delta =
        bytes[i] | (bytes[i + count] << 8) | (bytes[i + 2 * count] << 16) | (bytes[i + 3 * count] << 24);
      bits[j] = value = (value + delta) >>> 0;
    }
  }
  for (let i = 0; i < points.length; i++) {
    if (!Number.isFinite(points[i])) throw Error('Invalid surface coordinate.');
  }
  const faces = new Uint32Array(buffer, start + bytes.byteLength, (corners === 4 ? 2 : 3) * t).slice();
  for (let i = 0; i < faces.length; i++) {
    if (i >= corners) faces[i] += faces[i - corners];
    if (faces[i] >= n) throw Error('Invalid surface index.');
  }
  const ao = new Uint8Array(buffer, start + bytes.byteLength + faces.byteLength, n);
  return { points, faces, ao, end };
}

// The studio splits across the first diagonal. Compute a single normal
// from both diagonals and weight each corner by its angle before splitting,
// so highlights on curved panels do not follow the triangulation.
export function nativeSurface(points, faces, corners, cornerNormals = false) {
  const normals = new Float32Array(points.length);
  const triangles = corners === 4 ? new Uint32Array((faces.length / 4) * 6) : faces;
  let j = 0;
  for (let i = 0; i < faces.length; i += corners) {
    let x, y, z, length;
    if (corners === 4) {
      const a = faces[i],
        b = faces[i + 1],
        c = faces[i + 2],
        d = faces[i + 3];
      triangles[j++] = a;
      triangles[j++] = b;
      triangles[j++] = c;
      triangles[j++] = a;
      triangles[j++] = c;
      triangles[j++] = d;
      const dx = points[3 * c] - points[3 * a],
        dy = points[3 * c + 1] - points[3 * a + 1],
        dz = points[3 * c + 2] - points[3 * a + 2];
      const ex = points[3 * d] - points[3 * b],
        ey = points[3 * d + 1] - points[3 * b + 1],
        ez = points[3 * d + 2] - points[3 * b + 2];
      x = dy * ez - dz * ey;
      y = dz * ex - dx * ez;
      z = dx * ey - dy * ex;
      length = Math.sqrt(x * x + y * y + z * z);
      if (!cornerNormals && length < 1e-9) continue;
    }
    for (let corner = 0; corner < corners; corner++) {
      const p = 3 * faces[i + corner];
      const u = 3 * faces[i + ((corner + 1) % corners)];
      const v = 3 * faces[i + ((corner + corners - 1) % corners)];
      const ux = points[u] - points[p],
        uy = points[u + 1] - points[p + 1],
        uz = points[u + 2] - points[p + 2];
      const vx = points[v] - points[p],
        vy = points[v + 1] - points[p + 1],
        vz = points[v + 2] - points[p + 2];
      if (corners === 3 || cornerNormals) {
        x = uy * vz - uz * vy;
        y = uz * vx - ux * vz;
        z = ux * vy - uy * vx;
        length = Math.sqrt(x * x + y * y + z * z);
        if (length < 1e-15) continue;
      }
      const divisor = Math.sqrt((ux * ux + uy * uy + uz * uz) * (vx * vx + vy * vy + vz * vz));
      if (!divisor) continue;
      const cosine = (ux * vx + uy * vy + uz * vz) / divisor;
      const weight = Math.acos(Math.max(-1, Math.min(1, cosine))) / length;
      normals[p] += x * weight;
      normals[p + 1] += y * weight;
      normals[p + 2] += z * weight;
    }
  }
  for (let i = 0; i < normals.length; i += 3) {
    const length = Math.sqrt(normals[i] ** 2 + normals[i + 1] ** 2 + normals[i + 2] ** 2);
    if (length < 1e-9) {
      normals[i] = normals[i + 2] = 0;
      normals[i + 1] = 1;
    } else {
      normals[i] /= length;
      normals[i + 1] /= length;
      normals[i + 2] /= length;
    }
  }
  return { normals, triangles };
}
