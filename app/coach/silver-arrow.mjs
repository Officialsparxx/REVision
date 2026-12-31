import { Group } from 'three';
import { modelKit, profile, rect, samplePath } from './surfaces.mjs';
import { slotMode } from './cabin-slots.mjs';
import { groupKey } from './riviera-trim.mjs';

// US 1999 Silver Arrow. Buick documents the placement and wording of the
// emblems, embroidery and numbered plaque. These are original, simplified
// strokes, with no invented serial. See docs/riviera-cabin.md for sources.
const letters = {
  S: [
    6,
    [
      [6, 7],
      [5, 8],
      [1.4, 8],
      [0, 6.8],
      [0, 5.4],
      [1, 4.5],
      [5, 3.5],
      [6, 2.5],
      [6, 1.2],
      [4.7, 0],
      [1, 0],
      [0, 1],
    ],
  ],
  I: [
    0,
    [
      [0, 0],
      [0, 8],
    ],
  ],
  L: [
    5,
    [
      [0, 8],
      [0, 0],
      [5, 0],
    ],
  ],
  V: [
    6,
    [
      [0, 8],
      [3, 0],
      [6, 8],
    ],
  ],
  E: [
    5,
    [
      [5, 8],
      [0, 8],
      [0, 0],
      [5, 0],
    ],
    [
      [0, 4],
      [4.4, 4],
    ],
  ],
  R: [
    6,
    [
      [0, 0],
      [0, 8],
      [4.7, 8],
      [6, 6.8],
      [6, 5.4],
      [4.7, 4.1],
      [0, 4.1],
    ],
    [
      [2.8, 4.1],
      [6, 0],
    ],
  ],
  A: [
    6,
    [
      [0, 0],
      [3, 8],
      [6, 0],
    ],
    [
      [1.1, 2.9],
      [4.9, 2.9],
    ],
  ],
  O: [
    6,
    [
      [1.5, 0],
      [0.4, 0.8],
      [0, 2],
      [0, 6],
      [0.4, 7.2],
      [1.5, 8],
      [4.5, 8],
      [5.6, 7.2],
      [6, 6],
      [6, 2],
      [5.6, 0.8],
      [4.5, 0],
      [1.5, 0],
    ],
  ],
  W: [
    9,
    [
      [0, 8],
      [2.2, 0],
      [4.5, 6.4],
      [6.8, 0],
      [9, 8],
    ],
  ],
};

function emblem(shape, project, scale) {
  const text = [...'SILVER ARROW'];
  const advance = (c) => (c === ' ' ? 4 : letters[c][0] + 2.4);
  let start = -text.reduce((n, c) => n + advance(c), 0) / 2 + 0.5;
  const point = (x, y) => project(x * scale, y * scale);
  for (const c of text) {
    if (c !== ' ') {
      const [, ...paths] = letters[c];
      for (const path of paths) {
        const points = path.map(([x, y]) => point(start + x + 0.18 * y, y - 2));
        shape.tube(points, 0.54 * scale, c === 'O', 8);
      }
    }
    start += advance(c);
  }
  shape.tube(
    samplePath(
      [
        [-50, -5.4],
        [42, -5.4],
      ],
      36
    ).map(([x, y]) => point(x, y)),
    0.45 * scale,
    false,
    8
  );
  shape.plane(
    [
      [39, -7.5],
      [51, -5.4],
      [39, -3.3],
      [41, -5.4],
    ],
    [],
    point,
    false
  );
}

// Local contours sampled from the 1997 reconstruction, in vehicle mm.
// These offsets describe the display mesh only. No production dimensions
// or mounting coordinates were available. Reverse the reading axis on the
// passenger quarter so both emblems read from the outside.
const quarterHeight = profile([
  [-16, 941.83],
  [-8, 941.21],
  [0, 940.51],
  [8, 939.71],
  [16, 938.83],
]);
const quarterLength = profile([
  [-84, -0.42],
  [-42, -0.22],
  [0, 0],
  [42, 0.13],
  [84, 0.21],
]);
const headHeight = profile([
  [-15, 284.93],
  [-7.5, 283.25],
  [0, 281.97],
  [7.5, 280.82],
  [15, 279.94],
]);
const headWidth = profile([
  [0, 0],
  [16, 0.07],
  [32, 0.14],
  [48, 0.56],
  [64, 1.56],
]);

function plaque(kit) {
  const face = (u, v, d) => [-555 - u, -636.25 + 0.055 * u + d, 702 + v];
  const rim = kit.shape('plaque', 'polish');
  const border = rect(0, 0, 60, 14, 0.08);
  const inner = rect(0, 0, 58.4, 12.4, 0.07);
  rim.join(
    border.map(([u, v]) => face(u, v, -4.5)),
    border.map(([u, v]) => face(u, v, 0))
  );
  rim.plane(border, [inner], (u, v) => face(u, v, 0), false);
  kit.shape('plaque', 'black').plane(inner, [], (u, v) => face(u, v, 0), false);
  emblem(kit.shape('plaque', 'bright'), (u, v) => face(u, v, 0.55), 0.96);
}

const wheelSurfaces = [
  ['cap', 'alloy', 10752],
  ['cap', 'brightAl', 1800],
  ['other', 'alloy', 70272],
];
const corners = ['FL', 'FR', 'RL', 'RR'];
export function supportsArrow(stock) {
  const has = (group, mat, n) =>
    stock?.entries?.some(
      (r) => r.group === group && r.mat === mat && r.n === n && r.encoding === 'native-f32-v1'
    );
  return (
    has('all|body|quarters', 'paint', 94773) &&
    ['bucketL', 'bucketR'].every((id) => has(groupKey(id), 'trim_seat', 15826)) &&
    corners.every((corner) =>
      wheelSurfaces.every(([piece, mat, n]) => has('stock.rolling|' + corner + '|' + piece, mat, n))
    )
  );
}

function chromeWheels(families) {
  const originals = [];
  const finishes = new Map();
  for (const corner of corners)
    for (const [piece, mat, n] of wheelSurfaces) {
      const group = families.get('stock.rolling|' + corner + '|' + piece);
      const mesh = group.children.find((m) => m.name === mat && m.geometry.attributes.position.count === n);
      const original = mesh.material;
      originals.push([mesh, original]);
      if (!finishes.has(original)) {
        const finish = original.clone();
        finish.onBeforeCompile = original.onBeforeCompile;
        finish.name = 'Silver Arrow · chrome wheel finish estimate';
        finish.color.setRGB(0.74, 0.79, 0.83);
        finish.metalness = 0.96;
        finish.roughness = 0.18;
        finishes.set(original, finish);
      }
      mesh.material = finishes.get(original);
    }
  return () => {
    for (const [mesh, original] of originals) mesh.material = original;
    for (const finish of finishes.values()) finish.dispose();
  };
}

export function silverArrow(stock, cfg) {
  const kit = modelKit();
  const labels = { plaque: ['cabin.dash', 'inside', 'Glove box plaque · unnumbered'] };
  plaque(kit);
  for (const [side, key] of [
    [1, 'L'],
    [-1, 'R'],
  ]) {
    const name = side > 0 ? 'Left' : 'Right';
    labels['quarter' + key] = ['body', 'quarters', name + ' quarter emblem'];
    emblem(
      kit.shape('quarter' + key, 'polish'),
      (u, v) => [side * (quarterHeight(v) + quarterLength(side * u) + 1.05), 670 + side * u, 725 + v],
      1.53
    );
    if (slotMode(cfg, 'bucket' + key) !== 'stock') continue;
    labels['head' + key] = ['cabin.bucket' + key, 'inside', name + ' front headrest embroidery'];
    emblem(
      kit.shape('head' + key, 'cabin'),
      (u, v) => [side * 368 + u, headHeight(v) + headWidth(Math.abs(u)) - 0.55, 1045 + v],
      1.12
    );
  }
  const { groups, palette } = kit.finish([0, 0, 0]);
  palette.cabin.name = 'Silver Arrow · thread estimate';
  const families = new Map(stock);
  const root = new Group();
  for (const [id, group] of groups) {
    const [motion, piece, editionMark] = labels[id];
    group.name = 'edition.silverArrow.' + id;
    group.userData = { zone: 'all', motion, piece, editionMark };
    for (const mesh of group.children) mesh.geometry.rotateX(-Math.PI / 2).scale(0.001, 0.001, 0.001);
    families.set(group.name, group);
    root.add(group);
  }
  const restoreWheels = chromeWheels(stock);
  return {
    families,
    root,
    dispose() {
      restoreWheels();
      root.traverse((object) => object.geometry?.dispose());
      kit.discard();
    },
  };
}
