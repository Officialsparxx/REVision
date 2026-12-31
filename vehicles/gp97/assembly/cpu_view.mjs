// Orthographic inspection of one verified export. Only screen-space data
// are sampled. No mesh conversion, simplification or model writes.
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { strict as assert } from 'node:assert';

const [input, report] = process.argv.slice(2);
const hash = 'a6a21b76959ef222782411c7e62b0595289678c27ba27cda4c231e3b305d5fc4';
const data = readFileSync(input);
assert.equal(JSON.parse(readFileSync(report, 'utf8')).glb.sha256, hash);
assert.equal(createHash('sha256').update(data).digest('hex'), hash);
const length = data.readUInt32LE(12);
const gltf = JSON.parse(data.toString('utf8', 20, 20 + length));
const start = data.byteOffset + length + 28;

function values(i) {
  const a = gltf.accessors[i];
  const v = gltf.bufferViews[a.bufferView];
  assert.equal(v.buffer, 0);
  assert(!v.byteStride && !a.sparse);
  const Type = { 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }[a.componentType];
  const size = { VEC3: 3, SCALAR: 1 }[a.type];
  return new Type(data.buffer, start + (v.byteOffset ?? 0) + (a.byteOffset ?? 0), a.count * size);
}

const items = [];
let triangles = 0;
let largest = 0;
for (const group of gltf.nodes) {
  assert(!group.translation && !group.scale && !group.rotation && !group.matrix);
  for (const child of group.children ?? []) {
    const instance = gltf.nodes[child];
    const name = instance.extras.key.split('|').at(-1);
    for (const p of gltf.meshes[instance.mesh].primitives) {
      assert((p.mode ?? 4) === 4);
      const points = values(p.attributes.POSITION);
      const normals = values(p.attributes.NORMAL);
      const faces = values(p.indices);
      assert.equal(points.length, normals.length);
      const mat = gltf.materials[p.material];
      items.push({
        name,
        group: group.name,
        mat: p.material,
        points,
        normals,
        faces,
        glass: mat.alphaMode === 'BLEND',
      });
      triangles += faces.length / 3;
      largest = Math.max(largest, points.length);
    }
  }
}
assert.equal(items.length, 1547);
assert.equal(triangles, 10899739);

const normalize = (a) => a.map((v) => v / Math.hypot(...a));
const cross = ([a, b, c], [d, e, f]) => [b * f - c * e, c * d - a * f, a * e - b * d];
const clamp = (a) => Math.min(1, Math.max(0, a));
const samples = 2;
const pointsOnScreen = new Float64Array(largest);

function basis(view) {
  const look = normalize(view.from);
  const right = normalize(cross(view.up ?? [0, 1, 0], look));
  const up = cross(look, right);
  const scale = (samples * view.width) / view.span;
  const w = samples * view.width;
  const h = samples * view.height;
  return { ...view, w, h, right, look, up, scale };
}

// Each pass stores the nearest fragment and its original interpolated
// normal. Glazing is a separate nearest-layer approximation for legibility.
function surface({ w, h }) {
  const size = w * h;
  const depth = new Float32Array(size).fill(-Infinity);
  return {
    depth,
    id: new Uint8Array(size),
    x: new Float32Array(size),
    y: new Float32Array(size),
    z: new Float32Array(size),
  };
}

function project({ points, normals, faces, mat }, image, view) {
  const { w, h, center, scale, right, up, look } = view;
  const screen = pointsOnScreen;
  const limit = view.near ?? Infinity;
  for (let i = 0; i < points.length; i += 3) {
    const x = points[i] - center[0];
    const y = points[i + 1] - center[1];
    const z = points[i + 2] - center[2];
    screen[i] = 0.5 * w - 0.5 + scale * (x * right[0] + y * right[1] + z * right[2]);
    screen[i + 1] = 0.5 * h - 0.5 - scale * (x * up[0] + y * up[1] + z * up[2]);
    screen[i + 2] = x * look[0] + y * look[1] + z * look[2];
  }
  for (let t = 0; t < faces.length; t += 3) {
    const i = 3 * faces[t],
      j = 3 * faces[t + 1],
      k = 3 * faces[t + 2];
    const x0 = screen[i],
      y0 = screen[i + 1],
      z0 = screen[i + 2];
    const x1 = screen[j],
      y1 = screen[j + 1],
      z1 = screen[j + 2];
    const x2 = screen[k],
      y2 = screen[k + 1],
      z2 = screen[k + 2];
    if (z0 > limit && z1 > limit && z2 > limit) continue;
    const xmin = Math.max(0, Math.ceil(Math.min(x0, x1, x2)));
    const xmax = Math.min(w - 1, Math.floor(Math.max(x0, x1, x2)));
    const ymin = Math.max(0, Math.ceil(Math.min(y0, y1, y2)));
    const ymax = Math.min(h - 1, Math.floor(Math.max(y0, y1, y2)));
    if (xmin > xmax || ymin > ymax) continue;
    const a = x1 - x0,
      b = y1 - y0,
      c = x2 - x0,
      d = y2 - y0;
    const area = a * d - b * c;
    if (Math.abs(area) < 1e-12) continue;
    const du = d / area,
      dv = -b / area;
    for (let y = ymin; y <= ymax; y++) {
      let u = ((xmin - x0) * d - (y - y0) * c) / area;
      let v = ((y - y0) * a - (xmin - x0) * b) / area;
      let pixel = y * w + xmin;
      for (let x = xmin; x <= xmax; x++, pixel++, u += du, v += dv) {
        const l = 1 - u - v;
        if (u < -1e-9 || v < -1e-9 || l < -1e-9) continue;
        const z = l * z0 + u * z1 + v * z2;
        if (z <= image.depth[pixel] || z > limit) continue;
        image.depth[pixel] = z;
        image.id[pixel] = mat;
        image.x[pixel] = normals[i] * l + normals[j] * u + normals[k] * v;
        image.y[pixel] = normals[i + 1] * l + normals[j + 1] * u + normals[k + 1] * v;
        image.z[pixel] = normals[i + 2] * l + normals[j + 2] * u + normals[k + 2] * v;
      }
    }
  }
}

// A hemisphere sample in screen space. Reject silhouettes and distant
// layers so the surrounding floor cannot swallow the fine mechanical detail.
const taps = Array.from({ length: 24 }, (_, i) => {
  const r = 2 + 92 * ((i + 0.5) / 24) ** 2,
    phi = i * 2.399963;
  return [Math.round(r * Math.cos(phi)), Math.round(r * Math.sin(phi))];
});

function occlusion(depth, pixel, u, v, nx, ny, nz, { w, h, scale }) {
  let sum = 0;
  for (let j = 0; j < taps.length; ++j) {
    const dx = taps[j][0],
      dy = taps[j][1];
    if (u + dx < 0 || u + dx >= w || v + dy < 0 || v + dy >= h) continue;
    const dz = (depth[pixel + dx + dy * w] - depth[pixel]) * scale;
    if (Math.abs(dz) > 120) continue;
    const distance = Math.sqrt(dx * dx + dy * dy + dz * dz);
    const cosine = (dx * nx - dy * ny + dz * nz) / distance;
    if (cosine > 0.08) sum += (cosine - 0.08) / (1 + 0.00062 * distance * distance);
  }
  return Math.exp(-sum * 0.153);
}

// Studio lights are fixed to each camera. Material colors come from the
// installed GLB. The coating and room are illustrative, not measured.
const mats = gltf.materials.map(({ name, pbrMetallicRoughness: p }) => ({
  rgba: p.baseColorFactor,
  metallic: p.metallicFactor ?? 1,
  rough: p.roughnessFactor ?? 1,
  coating: name === 'paint' || name === 'solar' || name === 'gloss',
}));

function shade(result, surface, index, view, x, y, transparent) {
  const { right, up, look } = view;
  const a = surface.x[index],
    b = surface.y[index],
    c = surface.z[index];
  const toward = a * look[0] + b * look[1] + c * look[2];
  const inv = (toward >= 0 ? 1 : -1) / (Math.sqrt(a * a + b * b + c * c) || 1);
  const nx = inv * (a * right[0] + b * right[1] + c * right[2]);
  const ny = inv * (a * up[0] + b * up[1] + c * up[2]);
  const nz = inv * toward;
  const { rgba, rough, metallic, coating } = mats[surface.id[index]];
  const ao = transparent ? 1 : occlusion(surface.depth, index, x, y, nx, ny, nz, view);
  const key = Math.max(0, -0.54 * nx + 0.67 * ny + 0.51 * nz);
  const rim = Math.max(0, 0.85 * nx + 0.45 * ny - 0.29 * nz);
  const diffuse = (0.32 + 0.2 * ny + 0.2 * nz + key * 0.78 + 0.62 * rim) * (1 - 0.55 * metallic);
  const fresnel = 0.065 + 0.935 * (1 - nz) ** 4;
  const rx = 2 * nz * nx,
    ry = 2 * nz * ny,
    rz = 2 * nz * nz - 1;
  const blur = coating ? 0.16 : rough;
  const stripe = Math.max(0, 1 - Math.abs(ry + 0.11 * rx - 0.68) / (0.12 + 0.5 * blur));
  const side = Math.max(0, 1 - Math.abs(rx - 0.91) / (0.05 + 0.3 * blur));
  const gleam = Math.max(0, -0.54 * rx + 0.67 * ry + 0.51 * rz) ** (5 + 84 * (1 - blur) ** 2);
  const environment =
    0.16 + 0.32 * clamp(ry + 0.24) + (1.2 * stripe + 0.65 * side + 2.6 * gleam) * (1 - 0.68 * blur);
  const reflected = environment * (metallic * 0.68 + fresnel * (coating ? 1 : 0.66) * (1 - 0.66 * blur));
  const mix = transparent ? clamp(rgba[3] + fresnel * 0.29) : 1;
  for (let channel = 0; channel < 3; channel++) {
    const base = rgba[channel];
    const lit =
      ao * (diffuse * base + reflected * (1 - metallic + metallic * base) * (0.92 + 0.065 * channel));
    result[channel] += mix * (lit - result[channel]);
  }
}

function floorShade(u, v, view) {
  const { w, h, center, look, right, up, scale } = view;
  let value = 0.82 + (0.08 * v) / h - 0.17 * (u / w - 0.5) ** 2;
  if (view.name !== 'body') return value;
  const a = (u + 0.5 - w * 0.5) / scale,
    b = (h * 0.5 - v - 0.5) / scale;
  const t = (-0.3308 - center[1] - b * up[1]) / look[1];
  const x = center[0] + a * right[0] + b * up[0] + t * look[0];
  const z = center[2] + a * right[2] + b * up[2] + t * look[2];
  // Grounding only. No test uses the shadow, colors or pixel positions.
  const body = Math.exp(-(x ** 4 / 0.72 + (z + 1.4) ** 6 / 108));
  const dx = Math.abs(x) - 0.777,
    dz = Math.min(Math.abs(z), Math.abs(z + 2.807));
  return value * (1 - 0.52 * body) * (1 - 0.87 * Math.exp(-30 * dx * dx - 22 * dz * dz));
}

function frame(view) {
  const { w, h, width, height } = view;
  const opaque = surface(view);
  const glass = surface(view);
  let serial = 0,
    count = 0;
  for (const entry of items) {
    if (!view.include(entry)) continue;
    project(entry, entry.glass ? glass : opaque, view);
    serial++;
    count += entry.faces.length / 3;
  }
  assert(serial > 0);
  const rgb = new Float32Array(width * height * 3);
  const pixel = [0, 0, 0];
  let covered = 0,
    border = 0;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const i = x + y * w;
      const target = 3 * (Math.floor(y / samples) * width + Math.floor(x / samples));
      const bg = floorShade(x, y, view);
      pixel[0] = bg;
      pixel[1] = bg * 1.01;
      pixel[2] = bg * 1.015;
      if (opaque.depth[i] !== -Infinity) {
        shade(pixel, opaque, i, view, x, y, false);
        covered++;
        if (!x || !y || x === w - 1 || y === h - 1) border++;
      }
      if (glass.depth[i] > opaque.depth[i]) shade(pixel, glass, i, view, x, y, true);
      for (let c = 0; c < 3; ++c) rgb[target + c] += pixel[c] / (samples * samples);
    }
  }
  console.error(
    view.name,
    serial,
    count,
    'triangles',
    (covered / (w * h)).toFixed(3),
    'coverage',
    border,
    'border'
  );
  assert(covered > w * h * 0.04);
  const raw = Buffer.alloc(rgb.length);
  for (let i = 0; i < rgb.length; i++) {
    const v = rgb[i];
    const lum = v > 0.68 ? 0.68 + 0.32 * (1 - Math.exp((0.68 - v) / 0.32)) : v;
    raw[i] = Math.round(255 * clamp(lum <= 0.0031308 ? 12.92 * lum : 1.055 * lum ** (1 / 2.4) - 0.055));
  }
  return raw;
}

// The inspection sheet has four selective views and two whole-car views.
// Local cameras only. The source poses and assembly coordinates never change.
const inside = new Set(['Cockpit and controls', 'Door trim', 'Seats and belts']);
const corner = new Set(['knuckle.front.L', 'control.L', 'rack', 'axle.L', 'strut.front.L']);
const setups = {
  body: { center: [0, 0.305, -1.402], from: [0.85, 0.241, 0.506], span: 5.55, include: () => true },
  cabin: {
    center: [0, 0.365, -0.8],
    from: [-0.09, 0.32, -1],
    span: 1.735,
    near: 0.64,
    include: (e) =>
      e.group === 'Cockpit and controls' || e.name.startsWith('cardFront.') || e.name === 'carpet',
  },
  bay: {
    center: [0, 0.32, 0.202],
    from: [0.025, 0.938, 0.358],
    span: 1.965,
    include: (e) => e.name !== 'hood' && e.name !== 'power.coverL67',
  },
  seats: {
    center: [0, 0.36, -1.479],
    from: [0.891, 0.46, -0.122],
    span: 2.827,
    include: (e) =>
      (inside.has(e.group) && !/^card.*\.L$/.test(e.name)) || e.name === 'carpet' || e.name === 'shelf',
  },
  hub: {
    center: [0.696, 0.041, -0.006],
    from: [0.831, 0.279, -0.481],
    span: 0.709,
    include: (e) => corner.has(e.name) || (e.group.startsWith('Front hubs') && e.name.endsWith('.L')),
  },
  floor: { center: [0, 0, -1.405], from: [0, -1, 0], up: [1, 0, 0], span: 5.347, include: () => true },
};

for (const [name, width, height] of JSON.parse(process.argv[4])) {
  const row = frame(basis({ name, width, height, ...setups[name] }));
  await new Promise((resolve, reject) => {
    process.stdout.write(row, (err) => (err ? reject(err) : resolve()));
  });
}
