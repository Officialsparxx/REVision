// Original readings on the full spread, in image pixels. No photo is included.
// Only the two hubs and four rim diameters constrain the camera. The body
// contour was reserved to check the reconstruction built from the 1998 views.
import { cameraFit } from './camera.mjs';

export const gpBrochure = {
  source: 'gp1997book',
  photo: '1997 US brochure · full page 4 scan · 1660 × 992',
  width: 1660,
  height: 992,
  points: [
    [557.5, 727],
    [1403.5, 709],
  ],
  rimDiameters: [143, 158, 125, 148],
  hfov: 13.5,
  yaw: 29.25,
  pitch: 0.25,
};

const first = 100,
  step = 50;
const top = [
  576, 551, 534, 521, 511, 504, 498, 499, 476, 445, 418, 394, 373, 363, 358, 353, 351, 350, 351, 354, 359,
  366, 375, 394, 416, 438, 462, 474, 477, 482, 505,
];

// Image-right boundary of the dark outer edge on each of two panes.
// Sampling along image rows avoids confusing the rear pane with the door glass.
const seals = [
  [
    'windshield',
    379,
    1,
    [851, 856, 860, 863, 866, 868, 868, 869, 869, 869, 868, 867, 867, 865, 863, 861, 860, 859, 857],
  ],
  [
    'backlight',
    385,
    5,
    [1228, 1241, 1254, 1267, 1278, 1289, 1300, 1310, 1321, 1333, 1345, 1355, 1366, 1376, 1387, 1397],
  ],
];

function sealProfile() {
  return new Map(
    seals.map(([pane, first, step, values]) => [
      pane,
      { first, step, rows: values.map((photo, i) => ({ y: first + i * step, photo, model: -Infinity })) },
    ])
  );
}

function sampleSeal(profile, x, y, u, v) {
  const { first, step, rows } = profile;
  const lo = Math.max(0, Math.ceil((Math.min(y, v) - first) / step));
  const hi = Math.min(rows.length - 1, Math.floor((Math.max(y, v) - first) / step));
  for (let j = lo; j <= hi; j++) {
    const hit = y === v ? Math.max(x, u) : x + ((u - x) * (rows[j].y - y)) / (v - y);
    rows[j].model = Math.max(rows[j].model, hit);
  }
}

function sealSummary(records) {
  return Array.from(records, ([pane, { rows }]) => {
    for (const row of rows) {
      if (!Number.isFinite(row.model)) throw Error('Review the ' + pane + ' seal at row ' + row.y + '.');
      row.delta = row.model - row.photo;
    }
    const furthest = rows.reduce((a, b) => (Math.abs(a.delta) > Math.abs(b.delta) ? a : b));
    const mean = rows.reduce((s, r) => s + Math.abs(r.delta), 0) / rows.length;
    const extreme = (key) => Math.max(...rows.map((r) => r[key]));
    return {
      pane,
      rows,
      meanAbsolute: mean,
      maxAbsolute: Math.abs(furthest.delta),
      maxRow: furthest.y,
      rightmostDelta: extreme('model') - extreme('photo'),
    };
  });
}

// Clear glass between the dark seals. Avoid the page fold, mirror, pillars
// and the low-contrast end of the fixed pane. The 2D marks are approximate.
const openings = [
  [
    'front',
    [
      [875, 409, 514],
      [900, 398, 513],
      [925, 390, 512],
      [950, 386, 512],
      [975, 383, 511],
      [1000, 382, 510],
      [1015, 381, 509],
    ],
  ],
  [
    'rear',
    [
      [1075, 381, 505],
      [1100, 382, 504],
      [1125, 384, 503],
      [1150, 387, 501],
      [1175, 392, 499],
      [1200, 399, 497],
    ],
  ],
  [
    'quarter',
    [
      [1250, 419, 490],
      [1275, 432, 485],
    ],
  ],
];

function glassCheck(groups, fit, frame) {
  const mean = (rows, key) => rows.reduce((s, r) => s + r[key], 0) / rows.length;
  return openings.map(([pane, marks]) => {
    const group = groups.find((g) => g.userData.piece === 'glass.' + pane + '.L');
    const rows = marks.map(([x, photoTop, photoBase]) => ({
      x,
      photoTop,
      photoBase,
      modelTop: Infinity,
      modelBase: -Infinity,
    }));
    for (const mesh of group?.children || []) {
      if (mesh.name !== 'solar') continue;
      const a = mesh.geometry.attributes.position.array,
        t = mesh.geometry.index.array;
      const points = [];
      for (let i = 0; i < a.length; i += 3)
        points.push(
          fit.project([1000 * a[i], frame.front - 1000 * a[i + 2], frame.radius + 1000 * a[i + 1]])
        );
      for (let i = 0; i < t.length; i += 3)
        for (let k = 0; k < 3; k++) {
          const [x, y] = points[t[i + k]],
            [u, v] = points[t[i + ((k + 1) % 3)]];
          for (const r of rows) {
            if ((x - r.x) * (u - r.x) > 0) continue;
            const h = x === u ? Math.min(y, v) : y + ((v - y) * (r.x - x)) / (u - x);
            r.modelTop = Math.min(r.modelTop, h);
            r.modelBase = Math.max(r.modelBase, x === u ? Math.max(y, v) : h);
          }
        }
    }
    for (const r of rows) {
      if (!(r.modelBase > r.modelTop)) throw Error('Review the ' + pane + ' glass at column ' + r.x + '.');
      r.topDelta = r.modelTop - r.photoTop;
      r.baseDelta = r.modelBase - r.photoBase;
      r.spanDelta = r.baseDelta - r.topDelta;
    }
    return {
      pane,
      rows,
      top: mean(rows, 'topDelta'),
      base: mean(rows, 'baseDelta'),
      span: mean(rows, 'spanDelta'),
    };
  });
}

// Read the installed vertex arrays directly. Mesh visibility, display offsets
// and camera framing cannot affect this numerical check.
function scan(groups, frame, yaw, full, includePanes = false) {
  const fit = cameraFit(frame, { ...gpBrochure, yaw });
  const seals = sealProfile();
  // With curved glass, the outer photo contour can come from an interior
  // surface point. Record the rubber strip and complete pane separately.
  const outlines = includePanes ? sealProfile() : null;
  const profile = new Float64Array(top.length).fill(Infinity);
  let nose = Infinity,
    tail = -Infinity;
  const { origin, right, up, forward, focal, width, height } = fit;
  function edge(x, y, u, v) {
    const lo = Math.ceil((Math.min(x, u) - first) / step);
    const hi = Math.floor((Math.max(x, u) - first) / step);
    for (let k = Math.max(0, lo); k <= Math.min(hi, profile.length - 1); k++) {
      const q = x === u ? Math.min(y, v) : y + ((v - y) * (first + k * step - x)) / (u - x);
      if (q < profile[k]) profile[k] = q;
    }
  }
  for (const group of groups) {
    const { piece, zone } = group.userData;
    if (zone !== 'gp97' || /^(backing|innerTrim|wheel|heater|insideMirror|wiper\.)/.test(piece)) continue;
    const front = piece === 'fasciaFront',
      rear = piece === 'fasciaRear';
    if (!full && !front && !rear) continue;
    for (const mesh of group.children) {
      const seal = mesh.name === 'seal' && seals.get(piece);
      const outline = outlines?.get(piece);
      const positions = mesh.geometry.attributes.position.array;
      const indices = mesh.geometry.index.array;
      const u = new Float64Array(positions.length / 3),
        v = new Float64Array(u.length);
      for (let i = 0, j = 0; i < positions.length; i += 3, j++) {
        const x = 1000 * positions[i] - origin[0],
          y = frame.front - 1000 * positions[i + 2] - origin[1],
          z = frame.radius + 1000 * positions[i + 1] - origin[2];
        const depth = forward[0] * x + forward[1] * y + forward[2] * z;
        if (!(depth > 1)) throw Error('The study is outside this camera.');
        u[j] = width / 2 + (focal * (right[0] * x + right[1] * y + right[2] * z)) / depth;
        v[j] = height / 2 - (focal * (up[0] * x + up[1] * y + up[2] * z)) / depth;
        if (front) nose = Math.min(nose, u[j]);
        if (rear) tail = Math.max(tail, u[j]);
      }
      if (!full) continue;
      for (let i = 0; i < indices.length; i += 3) {
        const a = indices[i],
          b = indices[i + 1],
          c = indices[i + 2];
        edge(u[a], v[a], u[b], v[b]);
        edge(u[b], v[b], u[c], v[c]);
        edge(u[c], v[c], u[a], v[a]);
        if (seal) {
          sampleSeal(seal, u[a], v[a], u[b], v[b]);
          sampleSeal(seal, u[b], v[b], u[c], v[c]);
          sampleSeal(seal, u[c], v[c], u[a], v[a]);
        }
        if (outline) {
          sampleSeal(outline, u[a], v[a], u[b], v[b]);
          sampleSeal(outline, u[b], v[b], u[c], v[c]);
          sampleSeal(outline, u[c], v[c], u[a], v[a]);
        }
      }
    }
  }
  if (!Number.isFinite(nose + tail) || (full && !profile.every(Number.isFinite)))
    throw Error('The complete exterior is required.');
  return {
    yaw,
    roll: fit.roll,
    nose,
    tail,
    profile,
    glass: full ? glassCheck(groups, fit, frame) : null,
    borders: full ? sealSummary(seals) : null,
    outlines: outlines && sealSummary(outlines),
  };
}

export function compareGrandPrixPhoto(families, table) {
  // The rim-based silhouette check compares exterior surfaces only. Inner
  // parts have no corresponding points in this exterior reference.
  const groups = [...families].filter((g) => !Object.hasOwn(table.assembly?.parts || {}, g.userData.piece)),
    angle = gpBrochure.yaw;
  const base = scan(groups, table.camera, angle, true, !!table.assembly);
  const rows = top.map((photo, i) => ({
    x: first + step * i,
    photo,
    model: base.profile[i],
    delta: base.profile[i] - photo,
  }));
  const errors = rows.map((r) => Math.abs(r.delta)).sort((a, b) => a - b);
  const sensitivity = [angle - 2, angle, angle + 2].map((yaw) => {
    const { nose, tail, roll } = yaw === angle ? base : scan(groups, table.camera, yaw, false);
    return { yaw, roll, nose, tail, noseDelta: nose - 49, tailDelta: tail - 1646 };
  });
  return {
    status: (table.status || 'Visual exterior study') + '. Image-space comparison only.',
    revision: table.revision,
    application: table.application,
    reference: gpBrochure,
    method:
      'Upper silhouette at fixed image columns. Positive means below the photograph. Bumper and glass border differences are positive toward image right. Hub marks held fixed for yaw changes.',
    measuredNose: 49,
    measuredTail: 1646,
    medianAbsolute: errors[Math.floor(errors.length / 2)],
    maxAbsolute: errors.at(-1),
    roofDelta: Math.min(...base.profile) - Math.min(...top),
    sensitivity,
    rows,
    glass: base.glass,
    borders: base.borders,
    ...(base.outlines
      ? {
          outlines: base.outlines,
          usage:
            'Fitting reference. Borders sample the seal. Outlines include the pane and dark band as well.',
        }
      : {}),
  };
}
