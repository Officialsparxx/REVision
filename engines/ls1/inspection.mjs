/** Small CPU-only inspection of the actual decoded GLB, using a depth buffer.
 * This rasterizer only accepts the checked assembly emitted by the LS1 exporter.
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { crc32, deflateSync } from 'node:zlib';
import { join } from 'node:path';
import { Vector3 } from 'three';

const folder = process.argv[2];
if (!folder) throw Error('Supply the verified LS1 study folder');
const src = readFileSync(join(folder, 'LS1-F-body-study.glb'));
const info = JSON.parse(readFileSync(join(folder, 'glb-readback.json'), 'utf8'));
if (createHash('sha256').update(src).digest('hex') !== info.sha256) throw Error('Input changed.');
const l = src.readUInt32LE(12);
const gl = JSON.parse(src.toString('utf8', 20, 20 + l));
const rating = gl.asset.extras.assessment;
if (
  gl.nodes.length !== 26 ||
  gl.nodes.length !== Object.keys(info.parts).length ||
  rating?.accuracy !== 'Estimated' ||
  rating.confidence !== 'Low'
)
  throw Error('Unexpected LS1 assembly or assessment');
const binary = 28 + l;
function arr(id) {
  const row = gl.accessors[id],
    v = gl.bufferViews[row.bufferView];
  const Type = row.componentType === 5125 ? Uint32Array : Float32Array;
  return new Type(src.buffer, src.byteOffset + binary + v.byteOffset, v.byteLength / 4);
}
const vector = (...args) => new Vector3(...args);
const unit = (...args) => vector(...args).normalize();
function transform(m, src, pos) {
  const out = new Float32Array(src.length);
  for (let i = 0; i < src.length; i += 3) {
    const x = src[i],
      y = src[i + 1],
      z = src[i + 2];
    for (let j = 0; j < 3; j++) out[i + j] = m[j] * x + m[j + 4] * y + m[j + 8] * z + (pos ? m[j + 12] : 0);
  }
  return out;
}
const objects = gl.nodes.flatMap((node) =>
  gl.meshes[node.mesh].primitives.map((p) => ({
    pos: transform(node.matrix, arr(p.attributes.POSITION), true),
    nor: transform(node.matrix, arr(p.attributes.NORMAL), false),
    index: arr(p.indices),
    material: p.material,
    group: node.extras.group,
    id: node.name,
  }))
);
const style = gl.materials.map((m) => ({
  rgb: m.pbrMetallicRoughness.baseColorFactor,
  metal: m.pbrMetallicRoughness.metallicFactor,
  rough: m.pbrMetallicRoughness.roughnessFactor,
}));

function rotate(input, u, v, n) {
  const res = new Float32Array(input.length);
  for (let i = 0; i < input.length; i += 3) {
    const x = input[i],
      y = input[i + 1],
      z = input[i + 2];
    res[i] = u.x * x + u.y * y + u.z * z;
    res[i + 1] = v.x * x + v.y * y + v.z * z;
    res[i + 2] = n.x * x + n.y * y + n.z * z;
  }
  return res;
}

// Project onto a right-handed orthographic frame. The largest depth is nearest.
function raster(rows, w, h, axis, pad, depthOnly = false) {
  const n = unit(...axis);
  const u = vector(0, 1, 0).cross(n).normalize();
  const v = n.clone().cross(u);
  const view = rows.map((item) => ({
    vert: rotate(item.pos, u, v, n),
    norm: depthOnly ? null : rotate(item.nor, u, v, n),
    indices: item.index,
    mat: item.material,
  }));
  let lo = Infinity,
    hi = -Infinity,
    bottom = Infinity,
    top = -Infinity;
  for (const { vert: p } of view)
    for (let i = 0; i < p.length; i += 3) {
      lo = Math.min(lo, p[i]);
      hi = Math.max(hi, p[i]);
      bottom = Math.min(bottom, p[i + 1]);
      top = Math.max(top, p[i + 1]);
    }
  const scale = Math.min(w / (hi - lo), h / (top - bottom)) * pad;
  const ox = (w - scale * (lo + hi)) * 0.5,
    oy = (h + scale * (bottom + top)) * 0.5;
  const depth = new Float32Array(w * h).fill(-Infinity);
  const normal = depthOnly ? null : new Float32Array(w * h * 3);
  const surface = depthOnly ? null : new Uint8Array(w * h);
  for (const { vert: p, norm: f, indices: ind, mat } of view) {
    for (let i = 0; i < p.length; i += 3) {
      p[i] = ox + p[i] * scale - 0.5;
      p[i + 1] = oy - p[i + 1] * scale - 0.5;
    }
    for (let k = 0; k < ind.length; k += 3) {
      const a = ind[k] * 3,
        b = ind[k + 1] * 3,
        c = ind[k + 2] * 3;
      const ax = p[a],
        ay = p[a + 1],
        az = p[a + 2],
        bx = p[b],
        by = p[b + 1],
        cx = p[c],
        cy = p[c + 1];
      const dx = bx - ax,
        dy = by - ay,
        tx = cx - ax,
        ty = cy - ay;
      const det = dx * ty - dy * tx;
      if (det >= -1e-10) continue;
      const x0 = Math.max(0, Math.ceil(Math.min(ax, bx, cx))),
        x1 = Math.min(w - 1, Math.floor(Math.max(ax, bx, cx)));
      const y0 = Math.max(0, Math.ceil(Math.min(ay, by, cy))),
        y1 = Math.min(h - 1, Math.floor(Math.max(ay, by, cy)));
      if (x1 < x0 || y1 < y0) continue;
      const dz = p[b + 2] - az,
        tz = p[c + 2] - az;
      const bu = ty / det,
        bv = -tx / det,
        cu = -dy / det,
        cv = dx / det;
      for (let y = y0; y <= y1; y++) {
        let r = (x0 - ax) * bu + (y - ay) * bv,
          s = (x0 - ax) * cu + (y - ay) * cv,
          t = y * w + x0;
        for (let x = x0; x <= x1; x++, r += bu, s += cu, t++) {
          if (r < -1e-7 || s < -1e-7 || r + s > 1.0000001) continue;
          const z = az + dz * r + tz * s;
          if (z <= depth[t]) continue;
          depth[t] = z;
          if (depthOnly) continue;
          surface[t] = mat;
          const q = 1 - r - s;
          normal[3 * t] = q * f[a] + r * f[b] + s * f[c];
          normal[3 * t + 1] = q * f[a + 1] + r * f[b + 1] + s * f[c + 1];
          normal[3 * t + 2] = q * f[a + 2] + r * f[b + 2] + s * f[c + 2];
        }
      }
    }
  }
  return { w, h, u, v, n, scale, ox, oy, depth, normal, surface };
}

const width = 1560,
  height = 1080,
  rgba = Buffer.alloc(width * height * 3, 0);
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
function pixel(x, y, r, g, b) {
  const i = (y * width + x) * 3;
  rgba[i] = clamp(r, 0, 255);
  rgba[i + 1] = clamp(g, 0, 255);
  rgba[i + 2] = clamp(b, 0, 255);
}
function rect(x, y, w, h, r, g, b) {
  for (let i = 0; i < h; i++) for (let j = 0; j < w; j++) pixel(x + j, y + i, r, g, b);
}
function field(x, y, w, h, dark = 0) {
  for (let j = 0; j < h; j++)
    for (let i = 0; i < w; i++) {
      const a = (i / w - 0.52) * 1.6,
        b = (j / h - 0.38) * 1.65;
      const v = 19 + 34 * Math.exp(-1.7 * (a * a + b * b)) - dark;
      pixel(i + x, y + j, v * 0.91, v * 1.01, v * 1.11 + 1);
    }
}
function render(name, objects, x0, y0, W, H, dir, padding = 0.97) {
  const k = 2,
    w = W * k,
    h = H * k;
  const f = raster(objects, w, h, dir, padding);
  const { u, v, n, scale, depth, normal, surface } = f;
  const sun = unit(-0.49, 0.74, 0.47);
  const world = u.clone().multiplyScalar(sun.x).addScaledVector(v, sun.y).addScaledVector(n, sun.z);
  const res = w > 1450 ? 1416 : 864;
  const light = raster(objects, res, res, world.toArray(), 0.975, true);
  const shadowBasis = [light.u, light.v, light.n].map((a) => [a.dot(u), a.dot(v), a.dot(n)]);
  const [l, m, zs] = shadowBasis;
  const steps = [
    [-2, 0],
    [0, -2],
    [0, 2],
    [2, 0],
    [-1, -1],
    [1, -1],
    [-1, 1],
    [1, 1],
    [0, 0],
  ];
  const angles = Array.from({ length: 24 }, (_, i) => {
    const angle = 2.3999632 * i,
      t = (i + 0.5) / 24;
    const rad = Math.max(1.5, scale * 0.031 * t * t + 1.5);
    return [Math.round(Math.cos(angle) * rad), Math.round(Math.sin(angle) * rad)];
  });
  const lit = new Float32Array(3 * w * h);
  let covered = 0;
  for (let y = 0, i = 0; y < h; y++)
    for (let x = 0; x < w; x++, i++) {
      const p = 3 * i,
        z = depth[i];
      if (z === -Infinity) continue;
      covered++;
      const a = (x + 0.5 - f.ox) / scale,
        b = (f.oy - y - 0.5) / scale;
      const mat = style[surface[i]];
      let nx = normal[p],
        ny = normal[p + 1],
        nz = normal[p + 2];
      const norm = 1 / Math.sqrt(nx * nx + ny * ny + nz * nz + 1e-9);
      nx *= norm;
      ny *= norm;
      nz *= norm;
      const ldot = clamp(nx * sun.x + ny * sun.y + nz * sun.z);
      const side = clamp(0.84 * nx + 0.27 * ny - 0.47 * nz);
      const fill = clamp(0.54 * nx - 0.38 * ny + 0.75 * nz);
      let litFraction = 0;
      if (ldot > 0) {
        const sx = Math.floor((l[0] * a + l[1] * b + l[2] * z) * light.scale + light.ox);
        const sy = Math.floor(light.oy - (m[0] * a + m[1] * b + m[2] * z) * light.scale);
        const sz = zs[0] * a + zs[1] * b + zs[2] * z;
        const bias = 0.00025 + Math.min(9, 2.7 / ldot) / light.scale;
        for (let q = 0; q < steps.length; q++) {
          if (light.depth[(sy + steps[q][1]) * res + sx + steps[q][0]] <= sz + bias) litFraction++;
        }
        litFraction /= steps.length;
      }
      let occ = 0;
      for (let j = 0; j < angles.length; j++) {
        const dx = angles[j][0],
          dy = angles[j][1];
        if (x + dx < 0 || x + dx >= w || y + dy < 0 || y + dy >= h) continue;
        const dz = (depth[i + dy * w + dx] - z) * scale;
        if (!Number.isFinite(dz)) continue;
        const len2 = dx * dx + dy * dy + dz * dz;
        const weight = 1 / (1 + len2 / (0.042 * 0.042 * scale * scale));
        occ += Math.max(0, (nx * dx - ny * dy + nz * dz) / Math.sqrt(len2) - 0.045) * weight;
      }
      const ao = clamp(1 - (2.75 * occ) / angles.length, 0.22, 1);
      const rx = nx * nz * 2,
        ry = ny * nz * 2,
        rz = 2 * nz * nz - 1;
      const rough = mat.rough,
        metal = mat.metal;
      const large = Math.max(0, -0.5 * rx + 0.629 * ry + 0.59 * rz);
      const slim = Math.max(0, 0.74 * rx + 0.33 * ry - 0.586 * rz);
      const spec =
        Math.pow(large, 5 + 30 * (1 - rough)) * (0.4 + 0.6 * litFraction) +
        0.84 * Math.pow(slim, 6 + 35 * (1 - rough));
      const sheen = 0.3 * Math.pow(1 - clamp(nz), 3) + 0.065 * clamp(ry + 0.3);
      const paintNoise = ((Math.imul(x + 423, y + 1777) * 48271) % 127) / 127 - 0.5;
      for (let j = 0; j < 3; j++) {
        const tint = j - 1;
        const kd = 0.37 + 0.18 * ny + 0.22 * fill + 0.31 * side;
        const diffusion = kd * (1 + 0.08 * tint) + 1.22 * ldot * litFraction * (1 - 0.06 * tint);
        const coat = (0.045 + metal * 0.35) * (spec * (1.8 - rough) + sheen);
        const radiance = (mat.rgb[j] * diffusion + coat) * ao * (1 + 0.048 * rough * paintNoise);
        const toned = radiance < 0.63 ? radiance : 1 - 0.37 / (1 + (radiance - 0.63) / 0.37);
        lit[p + j] = 255 * Math.sqrt(Math.max(0, toned));
      }
    }
  if (covered < w * h * 0.04) throw Error('Poor framing of ' + name);
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const o = 3 * ((y + y0) * width + x + x0),
        a = 2 * y * w + 2 * x;
      for (let j = 0; j < 3; j++) {
        let sum = 0;
        for (let s = 0; s < 4; s++) {
          const i = a + (s >> 1) * w + (s & 1);
          sum += depth[i] === -Infinity ? rgba[o + j] : lit[3 * i + j];
        }
        rgba[o + j] = Math.round(sum * 0.25);
      }
    }
  console.log(name, Math.round((covered * 100) / (w * h)) + '% coverage');
}

const glyph = {
  A: '0e11111f111111',
  B: '1e11111e11111e',
  C: '0f10101010100f',
  D: '1e11111111111e',
  E: '1f10101e10101f',
  F: '1f10101e101010',
  G: '0f10101311110f',
  H: '1111111f111111',
  I: '0e04040404040e',
  J: '0101010101110e',
  K: '11121418141211',
  L: '1010101010101f',
  M: '111b1515111111',
  N: '11191915131311',
  O: '0e11111111110e',
  P: '1e11111e101010',
  Q: '0e11111115120d',
  R: '1e11111e141211',
  S: '0f10100e01011e',
  T: '1f040404040404',
  U: '1111111111110e',
  V: '11111111110a04',
  W: '1111111515150a',
  X: '11110a040a1111',
  Y: '11110a04040404',
  Z: '1f01020408101f',
  ' ': '00000000000000',
  '/': '01010204081010',
  '.': '00000000000c0c',
  0: '0e11131519110e',
  1: '040c040404040e',
  2: '0e11010204081f',
  3: '1e01010e01011e',
  4: '02060a121f0202',
  5: '1f10101e01011e',
  6: '0e10101e11110e',
  7: '1f010204080808',
  8: '0e11110e11110e',
  9: '0e11110f01010e',
};
const accent = [255, 139, 93],
  ink = [232, 237, 241],
  low = [182, 194, 203];
function type(x, y, s, size = 2, color = ink) {
  for (const ch of s) {
    const g = glyph[ch];
    if (!g) throw Error('Unsupported ' + ch);
    for (let i = 0; i < 7; i++)
      for (let j = 0; j < 5; j++)
        if (parseInt(g.slice(i * 2, i * 2 + 2), 16) & (1 << (4 - j)))
          rect(x + j * size, y + i * size, size, size, ...color);
    x += size * 6 + 1;
  }
}

const mainWidth = 1150,
  panelWidth = width - mainWidth,
  panelHeight = height / 4;
field(0, 0, mainWidth, height);
const group = (...names) => objects.filter((o) => names.includes(o.group));
render('Assembly', objects, 18, 74, mainWidth - 36, height - 136, [1.36, 0.99, 1.12], 0.968);
const panels = [
  ['T56 HOUSING', group('housing'), [-0.56, 0.43, -1.45]],
  ['MAIN CAPS', group('block', 'liners', 'caps'), [1.32, -1.88, -0.75]],
  ['LH MOUNT', group('lh'), [1.19, -0.23, 0.93]],
  ['OIL PAN', group('pan', 'baffle', 'union'), [1.36, 1.37, 1.01]],
];
rect(mainWidth - 1, 0, 1, height, 71, 81, 89);
panels.forEach(([name, rows, dir], i) => {
  const top = i * panelHeight;
  field(mainWidth, top, panelWidth, panelHeight, 3);
  if (i) rect(mainWidth, top, panelWidth, 1, 71, 81, 89);
  render(name, rows, mainWidth + 16, top + 9, panelWidth - 32, panelHeight - 52, dir, 0.952);
  type(mainWidth + 25, top + panelHeight - 31, '0' + (i + 1), 2, accent);
  type(mainWidth + 71, top + panelHeight - 31, name, 2, ink);
});
rect(35, 28, 6, 32, ...accent);
type(58, 30, 'LS1', 4, ink);
type(164, 38, '5.7 L  /  2002 CAMARO Z28  /  MM6', 2, low);
type(35, height - 46, 'ESTIMATED  /  LOW CONFIDENCE  /  FIT UNVERIFIED', 2, accent);
type(mainWidth - 199, height - 46, '26 CAD SOLIDS', 2, low);

function u32(value) {
  const b = Buffer.alloc(4);
  b.writeUInt32BE(value);
  return b;
}
function chunk(kind, data) {
  const block = Buffer.concat([Buffer.from(kind), data]);
  return Buffer.concat([u32(data.length), block, u32(crc32(block))]);
}
const bytes = Buffer.alloc(height * (width * 3 + 1));
for (let i = 0; i < height; i++)
  rgba.copy(bytes, i * (width * 3 + 1) + 1, 3 * width * i, 3 * width * (i + 1));
const header = Buffer.concat([u32(width), u32(height), Buffer.from([8, 2, 0, 0, 0])]);
const png = Buffer.concat([
  Buffer.from('89504e470d0a1a0a', 'hex'),
  chunk('IHDR', header),
  chunk('IDAT', deflateSync(bytes)),
  chunk('IEND', Buffer.alloc(0)),
]);
writeFileSync(join(folder, 'LS1-inspection.png'), png, { flag: 'wx' });
writeFileSync(
  join(folder, 'inspection.json'),
  JSON.stringify(
    {
      mesh: info.sha256,
      sha256: createHash('sha256').update(png).digest('hex'),
      width,
      height,
      assessment: rating,
      warning: gl.asset.extras.notice,
    },
    null,
    2
  ) + '\n',
  { flag: 'wx' }
);
