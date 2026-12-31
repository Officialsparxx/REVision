import assert from 'node:assert/strict';
import { nativeSubset } from './native-subset.mjs';
import { BufferAttribute, BufferGeometry, Group, Mesh, Vector3 } from 'three';
import { makeAssetStore } from '../app/library.mjs';
import { poseBody } from '../app/coach/detail-motion.mjs';
import { closeBody, isolateBody } from '../app/coach/detail-parts.mjs';
import { exportBody } from '../app/coach/detail-export.mjs';
import { supportsDoors } from '../app/coach/riviera-doors.mjs';
import { cabinAssembly, supportsWheel } from '../app/coach/riviera-wheel.mjs';
import { localSlot } from '../app/coach/cabin-slots.mjs';

const doors = 'all|body|doors',
  glass = 'all|body|glassSide',
  mirrors = 'all|body|mirrors';
const housing = 'stock.signals|body|shell',
  signals = 'custom.signals|body|other';
const left = 'all|cabin.doorL|inside',
  right = 'all|cabin.doorR|inside',
  wheel = 'all|cabin.wheel|inside';
const car = { year: 1997, make: 'Buick', model: 'Riviera' };
const variant = { trim: 'Supercharged' };
const store = makeAssetStore();
const { families } = store;
const [directory, cut] = process.argv.slice(2);

// Stream only the relevant rows through the viewer decoder. Use temporary
// family keys for the three isolated cabin parts, since this test fixture
// does not include a whole radio, climate stack or named interior.
async function subset(folder, id, names) {
  const { meta, entries, data } = await nativeSubset(folder, id, (row) => names.includes(row.group));
  const aliasFor = (name) => name.replace('|cabin.', '|sample.').replace('|inside', '|sample');
  const rows = entries.map((row) => ({ ...row, group: aliasFor(row.group) }));
  store.read({ entries: rows, bytes: data.byteLength, palette: meta.palette }, data);
  for (const name of names) {
    const alias = aliasFor(name);
    const group = families.get(alias);
    assert(group, name);
    if (alias === name) continue;
    families.delete(alias);
    group.name = name;
    group.userData.motion = name.split('|')[1];
    group.userData.piece = 'inside';
    families.set(name, group);
  }
  return meta;
}

function synthetic(name) {
  const [zone, motion, piece] = name.split('|');
  const group = new Group();
  group.name = name;
  group.userData = { zone, motion, piece };
  const geo = new BufferGeometry();
  // Both drop windows followed by both fixed quarter windows.
  const p = new Float32Array(name === glass ? 33044 * 3 : 18);
  const indices = [];
  for (const [i, x, z] of [
    [0, 1, 0],
    [3, -1, 0],
    ...(name === glass
      ? [
          [20276, 1, -1],
          [20279, -1, -1],
        ]
      : []),
  ]) {
    p.set([x, 0, z, x, 1, z, x, 1, z + 0.2], i * 3);
    indices.push(i, i + 1, i + 2);
  }
  geo.setAttribute('position', new BufferAttribute(p, 3));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  const mesh = new Mesh(geo);
  mesh.name = name === glass ? 'solar' : 'paint';
  group.add(mesh);
  families.set(name, group);
}

const stock = directory
  ? await subset(directory, 'stock', [doors, mirrors, housing, glass, left, right, wheel])
  : {};
if (cut) await subset(cut, 'cut', [signals]);
if (!directory) for (const name of [doors, mirrors, housing, glass, left, right, signals]) synthetic(name);
assert.equal(supportsDoors(stock), !!directory);
assert.equal(supportsWheel(stock), !!directory);
assert(!supportsDoors({ ...stock, entries: [] }));
assert(!supportsWheel({ ...stock, entries: [] }));
const groups = [...families.values()];
const cfg = { style: 'stock', hidden: new Set(), spread: 0, groups: ['doors', 'glassSide', 'mirrors'] };
const update = () => poseBody(groups, stock, cfg, false);
const save = async () => Buffer.from(await exportBody(groups, car, variant, cfg, false).arrayBuffer());
const json = (glb) => JSON.parse(glb.toString('utf8', 20, 20 + glb.readUInt32LE(12)));
const display = (id) => families.get(id).children.at(-1);
const near = (a, b) => assert(a.distanceTo(b) < 1e-10);
const fixed = (node) => {
  assert.deepEqual(node.quaternion.toArray(), [0, 0, 0, 1]);
  assert.equal(node.position.lengthSq(), 0);
};
update();
const original = new Map(groups.map((g) => [g, g.children.slice()]));
const closed = await save();
for (let i = 0; i <= 100; i++) {
  cfg.doorL = i;
  cfg.doorR = 100 - i;
  update();
  for (const [id, side, percent] of [
    [left, 1, i],
    [right, -1, 100 - i],
  ]) {
    const trim = families.get(id);
    const pivot = new Vector3(side * 0.925, 0.572, 0.905);
    near(pivot.clone().applyQuaternion(trim.quaternion).add(trim.position), pivot);
    assert(Math.abs(trim.rotation.y + (side * percent * 0.7 * Math.PI) / 180) < 1e-10);
    if (!percent) fixed(trim);
    else assert(new Vector3(side, 0, -0.45).applyQuaternion(trim.quaternion).add(trim.position).x * side > 1);
    for (const name of [doors, mirrors, housing, glass]) {
      const [frame, driver, passenger] = display(name).children;
      fixed(frame);
      const part = side > 0 ? driver : passenger;
      near(part.position, trim.position);
      assert(part.quaternion.equals(trim.quaternion));
    }
  }
}
for (const name of [doors, mirrors, housing, glass]) {
  const [frame, driver, passenger] = display(name).children;
  for (const mesh of original.get(families.get(name))) {
    if (mesh.visible) {
      assert(name === glass && ['frit', 'lower', 'seam', 'shadow'].includes(mesh.name));
      continue;
    }
    const lists = [frame, driver, passenger].map(
      (g) => g.children.find((m) => m.name === mesh.name)?.geometry
    );
    assert(lists[1].boundingBox.min.x > 0 && lists[2].boundingBox.max.x < 0);
    if (mesh.name === 'solar') {
      assert(lists[0].index.array.every((i) => i >= 20276));
      assert(lists[1].index.array.every((i) => i < 20276));
      assert(lists[2].index.array.every((i) => i < 20276));
    }
    const originalIndices = mesh.geometry.index.array;
    const cursor = [0, 0, 0];
    for (let i = 0; i < originalIndices.length; i += 3) {
      const owner = lists.findIndex((g, k) => g && g.index.array[cursor[k]] === originalIndices[i]);
      assert(owner >= 0);
      for (let j = 0; j < 3; j++)
        assert.equal(lists[owner].index.array[cursor[owner]++], originalIndices[i + j]);
    }
    assert.equal(
      lists.reduce((n, g) => n + (g?.index.count ?? 0), 0),
      originalIndices.length
    );
  }
}
cfg.doorL = 37;
cfg.spread = 80;
update();
assert((await save()).equals(closed));
if (families.has(signals)) {
  for (const style of ['cut', 'wide']) {
    cfg.style = style;
    update();
    assert(!families.get(housing).visible && families.get(signals).visible);
    near(display(signals).children[1].position, families.get(left).position);
  }
  cfg.style = 'stock';
}
isolateBody(cfg, false, 'doors');
assert(!cfg.doorL && !cfg.doorR);
cfg.doorR = 75;
update();
assert.deepEqual(
  groups.filter((g) => g.visible),
  [families.get(doors)]
);
closeBody(cfg);
cfg.hidden.clear();
cfg.isolated = null;
update();
for (const [group, meshes] of original) {
  assert.equal(group.children.length, meshes.length);
  meshes.forEach((mesh, i) => assert(mesh.visible && group.children[i] === mesh));
  if (group.visible) fixed(group);
}
assert((await save()).equals(closed));

if (directory) {
  cfg.separateWheel = true;
  cfg.cabinSlots = {
    wheel: localSlot({ unit: 'mm', points: new Float32Array([0, 0, 0, 10, 0, 0, 0, 10, 0]) }, 'center'),
  };
  isolateBody(cfg, false, 'inside');
  cfg.cabinView = 'wheel';
  const active = cabinAssembly(families, cfg);
  poseBody(active.families.values(), stock, cfg, false);
  active.update();
  const column = active.families.get('all|cabin.column|inside');
  const originalWheel = families.get(wheel);
  assert(column.visible && column.children.length === 21);
  for (const [i, first] of [
    [0, 13562],
    [1, 6040],
  ]) {
    const before = originalWheel.children[i].geometry;
    const after = column.children[i].geometry;
    assert.deepEqual(after.attributes.position.array, before.attributes.position.array.subarray(3 * first));
    assert.deepEqual(
      [...after.index.array].map((k) => k + first),
      [...before.index.array].filter((k) => k >= first)
    );
  }
  const snapshot = json(
    Buffer.from(await exportBody(active.families.values(), car, variant, cfg, false).arrayBuffer())
  );
  assert.equal(snapshot.meshes.length, 2);
  assert(snapshot.meshes.some((m) => m.name.includes('column')));
  assert(snapshot.meshes.some((m) => m.name.includes('local STL')));
  assert(!column.children.some((m) => m.userData.cabinControl));
  active.dispose();
  assert.equal(column.parent, null);
}
console.log(
  'Riviera door partitions, 101 poses, isolation and assembled GLB passed.',
  directory ? 'Native door and steering groups.' : 'Synthetic groups.'
);
