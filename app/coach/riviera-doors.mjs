import { Box3, BufferAttribute, BufferGeometry, Group, Mesh, Quaternion, Sphere, Vector3 } from 'three';
import { xyz } from '../coordinates.mjs';
import { pairId } from '../engines/assembly.mjs';
import { cabinRevision } from './riviera-cabin.mjs';

// The native 1997 pack batches both sides by material. These half-open
// vertex intervals are complete authored patches in the side glazing rows.
// Leave the quarter light, B post, upper reveal and roof seals on the car.
const glazing = {
  solar: [33044, [0, 20276]], // drop glass
  dark: [1768, [0, 368]], // sail reveal
  seal: [12964, [0, 1200], [7864, 11164]], // sail and front belt seal
  chrome: [10660, [6580, 9220]], // front belt brightwork
};
const glass = 'all|body|glassSide';
const paired = new Set([
  'all|body|doors',
  'all|body|mirrors',
  'stock.signals|body|shell', // outer mirror housing
  'custom.signals|body|other',
]);

export function supportsDoors(stock) {
  if (stock?.packId !== pairId || stock.cabin !== cabinRevision) return false;
  const rows = stock.entries.filter((row) => row.encoding === 'native-f32-v1');
  return (
    [
      'all|body|doors',
      'all|body|mirrors',
      'stock.signals|body|shell',
      'all|cabin.doorL|inside',
      'all|cabin.doorR|inside',
    ].every((name) => rows.some((r) => r.group === name)) &&
    Object.entries(glazing).every(([mat, [n]]) => {
      const matches = rows.filter((row) => row.group === glass && row.mat === mat);
      return matches.length === 1 && matches[0].n === n;
    })
  );
}

// Illustrative sweep from the original outer-skin study. Neither the axis
// nor the end stop is a measurement of the production hinge.
const up = new Vector3(0, 1, 0);
export function swingFromAssembly(node, side, percent) {
  if (!percent) return;
  const pivot = xyz(side * 925, -905, 572);
  const rotation = new Quaternion().setFromAxisAngle(up, (-side * ((70 * Math.PI) / 180) * percent) / 100);
  node.position.sub(pivot).applyQuaternion(rotation).add(pivot);
  node.quaternion.premultiply(rotation);
}
function swivel(node, side, percent) {
  node.position.set(0, 0, 0);
  node.quaternion.identity();
  swingFromAssembly(node, side, percent);
}

// Reuse position, normal and shading buffers. Only the three index lists
// are new. Fit the camera to referenced points, never to the opposite side.
function partition(mesh, parts, intervals) {
  const { attributes, index } = mesh.geometry;
  const points = attributes.position;
  const owner = new Uint8Array(points.count);
  const bounds = parts.map(() => new Box3());
  const point = new Vector3();
  for (let i = 0; i < points.count; i++) {
    const moving = !intervals || intervals.some(([lo, hi]) => i >= lo && i < hi);
    owner[i] = moving ? (points.getX(i) > 0 ? 1 : 2) : 0;
  }
  const indices = parts.map(() => []);
  for (let i = 0; i < index.count; i += 3) {
    const a = index.array[i],
      b = index.array[i + 1],
      c = index.array[i + 2];
    const id = owner[a];
    if (owner[b] !== id || owner[c] !== id) throw Error('Door partition crosses a triangle.');
    indices[id].push(a, b, c);
    bounds[id].expandByPoint(point.fromBufferAttribute(points, a));
    bounds[id].expandByPoint(point.fromBufferAttribute(points, b));
    bounds[id].expandByPoint(point.fromBufferAttribute(points, c));
  }
  for (const [id, list] of indices.entries()) {
    if (!list.length) continue;
    const geometry = new BufferGeometry();
    for (const [name, attr] of Object.entries(attributes)) geometry.setAttribute(name, attr);
    geometry.setIndex(new BufferAttribute(new index.array.constructor(list), 1));
    geometry.boundingBox = bounds[id];
    geometry.boundingSphere = bounds[id].getBoundingSphere(new Sphere());
    const piece = new Mesh(geometry, mesh.material);
    piece.name = mesh.name;
    piece.renderOrder = mesh.renderOrder;
    parts[id].add(piece);
  }
}

// Cache only for the lifetime of the decoded family. A nested display group
// leaves the original direct mesh children intact for assembled GLB export.
const displays = new WeakMap();
function split(group) {
  const fixed = new Group(),
    left = new Group(),
    right = new Group();
  const originals = [];
  for (const mesh of group.children) {
    const row = group.name === glass ? glazing[mesh.name] : null;
    if (group.name === glass && !row) continue;
    if (row && mesh.geometry.attributes.position.count !== row[0]) throw Error('Unexpected side glazing.');
    partition(mesh, [fixed, left, right], row?.slice(1));
    originals.push(mesh);
  }
  const display = new Group().add(fixed, left, right);
  const result = { display, originals, left, right };
  displays.set(group, result);
  return result;
}

export function poseDoors(group, cfg) {
  const { doorL = 0, doorR = 0 } = cfg;
  if (group.userData.motion === 'cabin.doorL') return swivel(group, 1, doorL);
  if (group.userData.motion === 'cabin.doorR') return swivel(group, -1, doorR);
  if (!paired.has(group.name) && group.name !== glass) return;
  const cached = displays.get(group);
  if (!doorL && !doorR) {
    if (cached?.display.parent) {
      group.remove(cached.display);
      for (const mesh of cached.originals) mesh.visible = true;
    }
    return;
  }
  const { display, originals, left, right } = cached ?? split(group);
  if (!display.parent) {
    for (const mesh of originals) mesh.visible = false;
    group.add(display);
  }
  swivel(left, 1, doorL);
  swivel(right, -1, doorR);
}
