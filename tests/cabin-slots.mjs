import assert from 'node:assert/strict';
import { Box3, BoxGeometry, Group, Mesh, Vector3 } from 'three';
import { cabinSlots, changedSlots, localSlot, slotIds, slotMode } from '../app/coach/cabin-slots.mjs';
import { exportBody } from '../app/coach/detail-export.mjs';
import { poseBody } from '../app/coach/detail-motion.mjs';
import { decodeStl } from '../app/stl.mjs';

const key = (id) => 'all|cabin.' + id + '|inside';
const stock = new Map();
for (const id of [...slotIds, 'belts', 'rearBelts']) {
  const group = new Group();
  group.name = key(id);
  group.userData = { zone: 'all', motion: 'cabin.' + id, piece: 'inside' };
  group.add(new Mesh(new BoxGeometry().translate(2, 3, 4)));
  if (id === 'wheel') group.add(new Mesh(new BoxGeometry().translate(4, 3, 4)));
  group.position.set(11, 12, 13);
  stock.set(key(id), group);
}
const cfg = { style: 'stock', spread: 0, hidden: new Set() };
assert.deepEqual(cabinSlots(stock, cfg), {});
assert.deepEqual(changedSlots(cfg), []);
assert.equal(slotMode(cfg, 'wheel'), 'stock');

const file = new TextEncoder().encode(`solid private-source
facet normal 0 -1 0
outer loop
vertex 1 3 2
vertex 2 3 2
vertex 1 3 4
endloop
endfacet
endsolid private-source`);
const source = { ...decodeStl(file.buffer, 'm'), unit: 'm', name: 'private-source.stl' };
const points = source.points.slice();
const driver = localSlot(source, 'center');
cfg.cabinSlots = {
  wheel: localSlot(source, 'center'),
  bucketL: driver,
  bucketR: { mode: 'empty' },
  bench: { mode: 'stock' },
};
assert.throws(() => cabinSlots(new Map(), cfg), /Missing stock/);
assert.deepEqual(changedSlots(cfg), [
  { id: 'wheel', mode: 'local' },
  { id: 'bucketL', mode: 'local' },
  { id: 'bucketR', mode: 'empty' },
]);
const center = new Vector3(1.5, 3, -3);
const world = (g, point) => point.clone().applyQuaternion(g.quaternion).add(g.position);
const near = (a, b) => assert(a.distanceTo(b) < 1e-8, a.toArray() + ' vs ' + b.toArray());
const whole = cabinSlots(stock, cfg);
near(world(whole.families.get(key('wheel')), center), new Vector3(3, 3, 4));
whole.dispose();

cfg.separateWheel = true;
stock.get(key('wheel')).children[0].geometry.userData.rimBounds = new Box3(
  new Vector3(1.5, 2.7, 3.5),
  new Vector3(2.5, 3.5, 4.5)
);
const view = cabinSlots(stock, cfg);
assert.deepEqual([...view.families.keys()], [...stock.keys()]);
assert.equal(view.root.children.length, 3);
assert.equal(view.families.get(key('bucketR')).children.length, 0);
for (const id of ['bench', 'belts', 'rearBelts'])
  assert.equal(view.families.get(key(id)), stock.get(key(id)));
const seat = view.families.get(key('bucketL'));
const mesh = seat.children[0];
assert.deepEqual([...mesh.geometry.index.array], [0, 1, 2]);
assert.deepEqual([...mesh.geometry.attributes.position.array], [1, 2, -3, 2, 2, -3, 1, 4, -3]);
near(world(view.families.get(key('wheel')), center), new Vector3(2, 3.1, 4));
driver.position = [40, 70, 110];
driver.rotation = [90, 90, 90];
driver.color = '#bf8050';
cfg.spread = 80;
poseBody(view.families.values(), {}, cfg, false);
view.update();
near(world(seat, center), new Vector3(2.04, 3.11, 3.93));
assert.equal(mesh.material.color.getHexString(), 'bf8050');
driver.align = 'origin';
cfg.spread = 0;
cfg.isolated = 'inside';
cfg.cabinView = 'bucketL';
poseBody(view.families.values(), {}, cfg, false);
view.update();
assert(seat.visible);
assert(!view.families.get(key('wheel')).visible);
near(world(seat, new Vector3(1, 2, -3)), new Vector3(2.04, -0.89, -3.07));

// A display-only transform must never get into the saved assembly.
seat.position.set(12, 34, 56);
seat.quaternion.identity();
const save = () =>
  exportBody(
    view.families.values(),
    { year: 1997, make: 'Buick', model: 'Riviera' },
    { trim: 'Supercharged' },
    cfg,
    false
  );
const glb = Buffer.from(await save().arrayBuffer());
const doc = JSON.parse(glb.toString('utf8', 20, 20 + glb.readUInt32LE(12)));
assert.equal(doc.asset.extras.triangles, 1);
assert(!JSON.stringify(doc).includes('private-source'));
const node = doc.nodes.find((n) => n.mesh === 0);
assert.deepEqual(node.translation, seat.userData.slotPose.translation);
assert.deepEqual(node.rotation, seat.userData.slotPose.rotation);
assert.match(JSON.stringify(node), /local|private/i);
cfg.cabinView = 'bucketR';
assert.throws(save, /Show at least/);
cfg.cabinView = 'bucketL';
cfg.hidden.add('inside');
assert.throws(save, /Show at least/);

let disposed = 0;
mesh.geometry.addEventListener('dispose', () => disposed++);
mesh.material.addEventListener('dispose', () => disposed++);
stock
  .get(key('bucketL'))
  .children[0].geometry.addEventListener('dispose', () => assert.fail('Stock disposal'));
view.dispose();
assert.equal(disposed, 2);
assert.deepEqual(stock.get(key('bucketL')).position.toArray(), [11, 12, 13]);
assert.deepEqual(source.points, points);
delete cfg.cabinSlots;
assert.deepEqual(cabinSlots(stock, cfg), {});
console.log('Cabin slot selection, alignment, local STL placement, isolated GLB and stock restoration OK.');
