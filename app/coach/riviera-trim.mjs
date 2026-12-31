import { BufferAttribute, BufferGeometry, Group } from 'three';
import { pairId } from '../engines/assembly.mjs';
import { cabinRevision } from './riviera-cabin.mjs';

// Original patch boundaries from the matched native transfer. Row indices
// are local to each group. A missing interval means the entire row belongs
// to the removable part. The gate, sliding cover and indicator stay in the
// console. The long welt around each door card stays with the panel.
const selector = {
  1: ['ip_keyedge', 2024, 1224, 1272],
  7: ['ip_blackout', 1258, 1018, 1066],
  16: ['ip_rimDark', 3490, 0, 1650],
  17: ['ip_keyedge', 4184, 0, 408],
  18: ['ip_shiftHide', 36225],
  19: ['ip_shiftHide', 193],
  20: ['ip_blackout', 424, 0, 120],
  21: ['ip_pianoBlack', 120],
  22: ['ip_pianoBlack', 48],
  23: ['ip_shiftLace', 3528],
};
const insert = { 3: ['trim_hide', 2808] };
// Wide instrument fascia, passenger seam and the script attached to it.
// The end caps, glove box, vents, gauges and center bezel are separate.
const instrumentTrim = {
  2: ['dark', 18526, 13534, 16534],
  4: ['trim_welt', 1360, 0, 640],
  6: ['trim_insert', 78497, 0, 67125],
  8: ['ip_rimDark', 122, 74, 122],
  13: ['chrome', 3000],
  17: ['ip_rimDark', 120],
  18: ['chrome', 141],
};
const partitions = [
  ['console', 'shifter', 76, selector],
  ['doorL', 'insertL', 38, insert],
  ['doorR', 'insertR', 62, insert],
  ['dash', 'dashTrim', 30, instrumentTrim],
];
export const groupKey = (id) => 'all|cabin.' + id + '|inside';
export const parentPart = (id) => partitions.find(([, child]) => child === id)?.[0] ?? id;

export function supportsTrim(stock) {
  if (stock?.packId !== pairId || stock.cabin !== cabinRevision) return false;
  return partitions.every(([parent, , count, layout]) => {
    const rows = stock.entries.filter((r) => r.group === groupKey(parent));
    return (
      rows.length === count &&
      rows.every((r) => r.encoding === 'native-f32-v1') &&
      Object.entries(layout).every(([i, [name, n]]) => rows[i].mat === name && rows[i].n === n)
    );
  });
}

// Slice the original attributes, including grain coordinates, normals and
// ambient visibility. Rebase only complete triangles from this interval.
function portion(mesh, first, end) {
  const source = mesh.geometry;
  const geometry = new BufferGeometry();
  for (const [name, a] of Object.entries(source.attributes)) {
    const values = a.array.subarray(first * a.itemSize, end * a.itemSize);
    geometry.setAttribute(name, new BufferAttribute(values, a.itemSize, a.normalized));
  }
  const faces = source.index.array;
  const kept = [];
  const inSlice = (n) => n >= first && n < end;
  for (let i = 0; i < faces.length; i += 3) {
    const a = faces[i],
      b = faces[i + 1],
      c = faces[i + 2];
    if (inSlice(a) !== inSlice(b) || inSlice(a) !== inSlice(c))
      throw Error('Cabin boundary crosses a triangle.');
    if (inSlice(a)) kept.push(a - first, b - first, c - first);
  }
  if (!kept.length) throw Error('Empty cabin patch.');
  geometry.setIndex(kept);
  geometry.userData.sourceEncoding = source.userData.sourceEncoding;
  const piece = mesh.clone();
  piece.geometry = geometry;
  return piece;
}

// Split only the affected stock groups. Untouched meshes share their
// geometry with the source so opening storage still uses the original poses.
export function separateTrim(families, changes, retain = []) {
  const split = [];
  const transient = [];
  const indicators = [];
  const changed = new Set(changes.map(({ id }) => id));
  for (const [parent, child, count, layout] of partitions) {
    if (!changed.has(parent) && !changed.has(child) && !retain.includes(child)) continue;
    const source = families.get(groupKey(parent));
    if (source?.children.length !== count) throw Error('Unexpected cabin group · ' + parent);
    const groups = [parent, child].map((id) => {
      const group = new Group();
      group.name = groupKey(id);
      group.userData = { ...source.userData, cabinModule: id };
      families.set(group.name, group);
      if (!changed.has(id)) split.push(group);
      return group;
    });
    const [fixed, removable] = groups;
    for (const [i, mesh] of source.children.entries()) {
      if (!layout[i]) {
        const copy = mesh.clone();
        fixed.add(copy);
        // The passenger climate readout switches materials at runtime.
        if (mesh.userData.climateSegment) indicators.push([mesh, copy]);
        continue;
      }
      const [name, n, start = 0, end = n] = layout[i];
      if (mesh.name !== name || mesh.geometry.attributes.position.count !== n)
        throw Error('Unexpected cabin row · ' + parent + ' ' + i);
      if (start === 0 && end === n) {
        removable.add(mesh.clone());
        continue;
      }
      for (const [group, a, b] of [
        [fixed, 0, start],
        [removable, start, end],
        [fixed, end, n],
      ]) {
        if (a === b) continue;
        const part = portion(mesh, a, b);
        transient.push(part.geometry);
        group.add(part);
      }
    }
  }
  return {
    split,
    update() {
      for (const [source, clone] of indicators) clone.material = source.material;
    },
    dispose() {
      for (const geometry of transient) geometry.dispose();
    },
  };
}
