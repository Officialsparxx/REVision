import assert from 'node:assert/strict';
import { Box3, BoxGeometry, Group, Mesh, MeshStandardMaterial, Raycaster, Vector3 } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { xyz } from '../app/coordinates.mjs';
import { makeAssetStore } from '../app/library.mjs';
import { nativeSubset } from './native-subset.mjs';
import { availableSlots, cabinSlots, localSlot, slotView } from '../app/coach/cabin-slots.mjs';
import { poseCabinPart, restBounds } from '../app/coach/cabin-pose.mjs';
import { consolePosition, interiorViews } from '../app/coach/riviera-cabin.mjs';
import { storageChoices } from '../app/coach/console-storage.mjs';
import { separateTrim, groupKey, supportsTrim } from '../app/coach/riviera-trim.mjs';
import { silverArrow, supportsArrow } from '../app/coach/silver-arrow.mjs';
import { surfaceLayers } from '../app/coach/upholstery.mjs';
import { poseBody } from '../app/coach/detail-motion.mjs';
import { isolateBody } from '../app/coach/detail-parts.mjs';
import { exportBody } from '../app/coach/detail-export.mjs';

const cfg = { style: 'stock', spread: 0, hidden: new Set(), groups: ['quarters'], separateTrim: true };
const slot = () =>
  localSlot({ unit: 'mm', points: new Float32Array([0, 0, 0, 10, 0, 0, 0, 5, 0]) }, 'center');
const save = (groups, view) =>
  exportBody(
    groups,
    { year: view.finishYear ?? 1997, make: 'Buick', model: 'Riviera' },
    { trim: view.silverArrow ? 'Silver Arrow' : 'Supercharged' },
    view,
    !!view.silverArrow
  );
const header = async (file) => {
  const n = new DataView(await file.slice(12, 16).arrayBuffer()).getUint32(0, true);
  return JSON.parse(await file.slice(20, 20 + n).text());
};
const json = (groups, view = cfg) => header(save(groups, view));

// No browser or graphics context is needed to re-open the untextured
// exterior groups. Compare the loaded geometry with the exporter report.
async function reopen(groups, view) {
  const file = save(groups, view);
  const doc = await header(file);
  const { scene } = await new GLTFLoader().parseAsync(await file.arrayBuffer(), '');
  const bounds = new Box3().setFromObject(scene);
  let triangles = 0;
  scene.traverse((mesh) => {
    if (mesh.isMesh) triangles += mesh.geometry.index.count / 3;
  });
  assert.equal(triangles, doc.asset.extras.triangles);
  assert(!bounds.isEmpty());
  return { doc, bounds };
}

assert(!supportsTrim({}));
assert(!supportsArrow({}));
assert.deepEqual(availableSlots({}), ['wheel', 'bucketL', 'bucketR', 'bench', 'bezel']);
assert.equal(availableSlots(cfg).length, 10);
for (const id of availableSlots(cfg)) assert(Object.hasOwn(interiorViews(cfg), slotView(id)), id);
assert.throws(() => cabinSlots(new Map(), { cabinSlots: { shifter: slot() } }), /cannot separate/);
const open = { ...cfg, cabin95: 'tape', consolePose: 'lid', cabinSlots: { console: { mode: 'empty' } } };
assert.deepEqual(storageChoices(open), []);
assert.equal(consolePosition(open), null);
for (const view of ['media', 'split', 'bin', 'cups', 'trays']) assert(!interiorViews(open)[view]);
assert(interiorViews(open).grip && interiorViews(open).console);

const testGeometry = new BoxGeometry();
const before = restBounds(testGeometry).clone();
poseCabinPart(testGeometry, 'lid', { offsetMM: [0, 1000, 0] });
assert(!before.equals(testGeometry.boundingBox));
assert(before.equals(restBounds(testGeometry)));
poseCabinPart(testGeometry, null);
assert(before.equals(testGeometry.boundingBox));

// A shared material must remain stock on the glove box. The mapped seat
// gets one metadata-free texture and restores its original on disposal.
const materials = new Map();
const shared = new MeshStandardMaterial();
shared.name = 'trim_seat';
for (const id of ['bucketL', 'dash']) {
  const group = new Group();
  group.name = groupKey(id);
  group.userData = { zone: 'all', motion: 'cabin.' + id, piece: 'inside' };
  const mesh = new Mesh(new BoxGeometry(), shared);
  mesh.name = shared.name;
  group.add(mesh);
  materials.set(id, group);
}
const layers = surfaceLayers(materials);
const seat = materials.get('bucketL').children[0];
const image = {
  name: 'private-filename.png',
  width: 1,
  height: 1,
  rgba: new Uint8Array([255, 255, 255, 255]),
  png: Buffer.from(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a1FcAAAAASUVORK5CYII=',
    'base64'
  ),
};
const seats = { type: 'tile', image, color: '#b24328' };
layers.update({ surfaces: { seats } });
assert.equal(materials.get('dash').children[0].material, shared);
assert.notEqual(seat.material, shared);
const map = seat.material.map;
assert.equal(map.userData.cabinPNG, image.png);
const doc = await json(materials.values());
assert.equal(doc.images.length, 1);
assert.equal(doc.images[0].mimeType, 'image/png');
assert.equal(doc.bufferViews[doc.images[0].bufferView].byteLength, image.png.length);
assert.equal(doc.materials[0].pbrMetallicRoughness.baseColorTexture.index, 0);
assert(Object.hasOwn(doc.meshes[0].primitives[0].attributes, 'TEXCOORD_0'));
assert(!JSON.stringify(doc).includes('private-filename'));
assert.equal(doc.asset.extras.customSurfaces.length, 1);
let disposed = 0;
map.addEventListener('dispose', () => disposed++);
seats.color = '#114477';
layers.update({ surfaces: { seats } });
assert.equal(seat.material.map, map);
assert.equal(seat.material.color.getHexString(), '114477');
layers.update({ surfaces: { seats: { type: 'vinyl', color: '#c4b099' } } });
assert.equal(disposed, 1);
assert.equal(seat.material.normalMap, null);
assert.equal(seat.material.map, null);
layers.update({});
assert.equal(seat.material, shared);
layers.dispose();
console.log(
  'Riviera swap availability, storage isolation, material scope, embedded texture and restoration passed.'
);

const count = (group) => group.children.reduce((n, m) => n + m.geometry.index.count, 0);
const near = (a, b) => assert(a.distanceTo(b) < 1e-8, a.toArray() + ' vs ' + b.toArray());
const folder = process.argv[2];
if (folder) await checkNative(folder);

async function checkNative(directory) {
  const include = ({ group }) =>
    group.includes('|cabin') ||
    group === 'all|body|quarters' ||
    group.startsWith('stock.rolling|') ||
    group.endsWith('|plate');
  const { meta, entries, data } = await nativeSubset(directory, 'stock', include);
  assert(supportsTrim(meta));
  assert(supportsArrow(meta));
  assert(!supportsTrim({ ...meta, entries: entries.filter((row) => row.mat !== 'ip_shiftHide') }));
  assert(!supportsArrow({ ...meta, entries: entries.filter((row) => row.group !== 'stock.rolling|RR|cap') }));
  const store = makeAssetStore();
  store.read({ ...meta, entries, bytes: data.byteLength }, data);
  const stock = store.families;
  const stockGroup = (id) => stock.get(groupKey(id));
  store.setCabin(cfg);
  const reference = new Map(
    [...stock.values()].flatMap((g) => g.children.map((m) => [m, [m.geometry, m.material]]))
  );
  const pairs = [
    ['console', 'shifter'],
    ['doorL', 'insertL'],
    ['doorR', 'insertR'],
    ['dash', 'dashTrim'],
  ];
  const halves = new Map(stock);
  const split = separateTrim(
    halves,
    pairs.map(([, id]) => ({ id }))
  );
  assert.equal(split.split.length, 4);
  for (const [id, part] of pairs) {
    const full = stockGroup(id);
    const fixed = halves.get(groupKey(id));
    const outer = halves.get(groupKey(part));
    assert.equal(count(fixed) + count(outer), count(full));
    for (const m of [...fixed.children, ...outer.children]) {
      const attrs = m.geometry.attributes;
      const owner = full.children.find(
        (source) =>
          source.geometry.attributes.position.array.buffer === attrs.position.array.buffer &&
          source.geometry.attributes.position.array.byteOffset <= attrs.position.array.byteOffset &&
          source.geometry.attributes.position.array.byteOffset +
            source.geometry.attributes.position.array.byteLength >=
            attrs.position.array.byteOffset + attrs.position.array.byteLength
      );
      assert(owner);
      assert.equal(m.material, owner.material);
      assert.deepEqual(Object.keys(attrs), Object.keys(owner.geometry.attributes));
      for (const [key, a] of Object.entries(attrs)) {
        assert.equal(a.array.buffer, owner.geometry.attributes[key].array.buffer);
        assert.equal(a.count, attrs.position.count);
      }
    }
    assert(count(fixed) > 0 && count(outer) > 0);
  }
  assert(halves.get(groupKey('shifter')).children.some((m) => m.name === 'ip_shiftLace'));
  assert(!halves.get(groupKey('console')).children.some((m) => m.name === 'ip_shiftHide'));
  assert(halves.get(groupKey('console')).children.some((m) => m.userData.storageControl === 'lid'));
  const segments = stockGroup('doorR').children.filter((m) => m.userData.climateSegment);
  assert(segments.length);
  store.setCabin({ ...cfg, cabinLit: false });
  split.update();
  const changed = halves.get(groupKey('doorR')).children.filter((m) => m.userData.climateSegment);
  assert.equal(changed.length, segments.length);
  for (const [i, m] of changed.entries()) assert.equal(m.material, segments[i].material);
  store.setCabin(cfg);
  split.dispose();

  // Custom inserts follow the same parent transform as the armrest.
  // The GLB by contrast always receives their assembled placements.
  const changes = { insertL: slot(), insertR: slot(), dashTrim: slot(), bezel: slot(), shifter: slot() };
  changes.insertR.position = [1, -4, 11];
  changes.insertL.rotation = [15, -5, 8];
  const edited = { ...cfg, cabinSlots: changes };
  const parts = cabinSlots(stock, edited);
  const group = (id) => parts.families.get(groupKey(id));
  const saved = structuredClone(group('insertL').userData.slotPose);
  for (const [doorL, doorR] of [
    [0, 0],
    [35, 0],
    [0, 60],
    [72, 21],
    [100, 100],
    [0, 0],
  ]) {
    const pose = { ...edited, doorL, doorR };
    poseBody(parts.families.values(), meta, pose, true);
    parts.update(pose);
    for (const side of ['L', 'R']) {
      const insert = group('insert' + side);
      const door = group('door' + side);
      const { translation, rotation } = insert.userData.slotPose;
      near(insert.position, new Vector3(...translation).applyQuaternion(door.quaternion).add(door.position));
      const q = door.quaternion.clone().fromArray(rotation).premultiply(door.quaternion);
      assert(insert.quaternion.equals(q));
      assert(
        !door.children.some((m) => m.name === 'trim_hide' && m.geometry.attributes.position.count === 2808)
      );
    }
  }
  assert.deepEqual(group('insertL').userData.slotPose, saved);
  const left = { ...edited, isolated: 'inside', cabinView: 'doorL', doorL: 65 };
  poseBody(parts.families.values(), meta, left, true);
  parts.update(left);
  const file = await json(parts.families.values(), left);
  const local = file.nodes.find((n) => n.extras?.part === 'insertL');
  assert.deepEqual(local.translation, saved.translation);
  assert.deepEqual(local.rotation, saved.rotation);
  assert.deepEqual(file.asset.extras.cabinChanges, [{ id: 'insertL', mode: 'local' }]);
  assert(!file.nodes.some((n) => n.extras?.part === 'insertR'));
  assert(!file.nodes.some((n) => n.extras?.part === 'dashTrim'));
  parts.dispose();

  const early = { ...cfg, cabin95: 'tape', cabinSlots: { console: slot(), bezel: slot() } };
  const shifterAlone = () => cabinSlots(stock, early);
  const a = shifterAlone();
  const rest = a.families.get(groupKey('console')).userData.slotPose;
  a.dispose();
  store.setCabin({ ...cfg, consolePose: 'lid' });
  const b = shifterAlone();
  assert.deepEqual(b.families.get(groupKey('console')).userData.slotPose, rest);
  store.setCabin(early);
  poseBody(b.families.values(), meta, early, true);
  b.update();
  assert(b.families.get(groupKey('shifter')).visible);
  assert(!b.families.get(groupKey('media')).visible);
  assert(!b.families.get('all|cabin95t.media|inside').visible);
  assert(!b.families.get(groupKey('bezel')).visible);
  assert.equal(b.families.get('all|cabin95.bezel|inside').userData.slotMode, 'local');
  b.dispose();
  store.setCabin(cfg);

  checkMaterials(stock);
  await checkFascia(stock);
  await checkEdition(stock, meta);
  for (const [m, [geometry, material]] of reference) {
    assert.equal(m.geometry, geometry);
    assert.equal(m.material, material);
  }
  console.log(
    'Native console, selector, both door inserts, fascia, early bezel, finishes and Silver Arrow passed.'
  );
}

function checkMaterials(stock) {
  const changes = surfaceLayers(stock);
  const layer = (id, name) => stock.get(groupKey(id)).children.filter((m) => m.name === name);
  const wood = layer('bezel', 'ip_burl')[0].material.map;
  const settings = {
    seats: { type: 'cloth', image, color: '#882222' },
    inserts: { type: 'leather', color: '#145688' },
    inlays: { type: 'metal', color: '#777777' },
  };
  changes.update({ surfaces: settings });
  const check = (id, name, type) => {
    const found = layer(id, name).filter((m) => m.material.userData.customSurface?.type === type);
    assert(found.length, id + ' ' + name + ' ' + type);
    for (const m of found) assert.equal(m.geometry.attributes.uv.count, m.geometry.attributes.position.count);
    return found[0].material;
  };
  for (const id of ['bucketL', 'bucketR', 'bench']) assert(check(id, 'trim_seat', 'cloth').map);
  for (const id of ['doorL', 'doorR']) assert(check(id, 'trim_hide', 'leather').normalMap);
  for (const id of ['console', 'bezel']) assert(!check(id, 'ip_burl', 'metal').map);
  for (const id of ['dash', 'wheel', 'floor', 'belts'])
    assert(!stock.get(groupKey(id)).children.some((m) => m.material.userData.customSurface));
  settings.inlays = { type: 'wood', color: '#552e11' };
  changes.update({ surfaces: settings });
  assert.equal(check('bezel', 'ip_burl', 'wood').map, wood);
  changes.dispose();
}

async function checkFascia(stock) {
  const fascia = { type: 'wood', color: '#bb7755' };
  const view = { ...cfg, surfaces: { fascia }, isolated: 'inside', cabinView: 'storage' };
  const source = stock.get(groupKey('dash')).children[6].geometry;
  const originalUV = source.attributes.uv;
  const trim = cabinSlots(stock, view);
  const surfaces = surfaceLayers(trim.families, stock);
  surfaces.update(view);
  assert.equal(trim.root.children.length, 2);
  const band = trim.families.get(groupKey('dashTrim'));
  const cells = band.children.filter((m) => m.material.userData.customSurface);
  assert.equal(cells.length, 1);
  assert.equal(cells[0].geometry.attributes.position.count, 67125);
  assert.equal(cells[0].material.map.name, 'wood');
  assert.equal(cells[0].material.normalMap, null);
  assert(cells[0].geometry.attributes.uv.array.buffer !== originalUV.array.buffer);
  assert(!trim.families.get(groupKey('dash')).children.some((m) => m.material.userData.customSurface));
  const result = await json(trim.families.values(), view);
  assert.equal(result.asset.extras.customSurfaces.length, 1);
  assert(result.images.some((i) => i.name === 'wood'));
  assert(!result.asset.extras.cabinChanges);
  surfaces.dispose();
  trim.dispose();
  assert.equal(source.attributes.uv, originalUV);
  assert.deepEqual(cabinSlots(stock, cfg), {});
}

async function checkEdition(stock, meta) {
  const view = {
    ...cfg,
    silverArrow: true,
    finishYear: 1999,
    cabinTrim: 'arrowGray',
    paint: 5,
    frontPlate: true,
  };
  const edition = silverArrow(stock, view);
  assert.equal(edition.root.children.length, 5);
  assert(!stock.has('edition.silverArrow.headL'));
  for (const corner of ['FL', 'FR', 'RL', 'RR']) {
    const wheel = stock.get('stock.rolling|' + corner + '|other');
    assert.equal(wheel.children.find((m) => m.name === 'alloy').material.metalness, 0.96);
    assert(!wheel.children.some((m) => m.name === 'castAl' && m.material.name.includes('Silver Arrow')));
  }
  // Sample the display surfaces against the native donor. Positive depth
  // here is a visual separation check only, in the reconstruction.
  for (const mark of edition.root.children) {
    const head = mark.name.includes('.head');
    const side = mark.name.endsWith('L') ? 1 : -1;
    const plaque = mark.name.endsWith('.plaque');
    const source = plaque
      ? stock.get(groupKey('dash')).children[1]
      : head
        ? stock.get(groupKey(side > 0 ? 'bucketL' : 'bucketR')).children[3]
        : stock.get('all|body|quarters').children[0];
    const inward = (head ? xyz(0, 1, 0) : plaque ? xyz(0, -1, 0) : xyz(-side, 0, 0)).normalize();
    const mesh =
      mark.children.find((m) => m.material.name !== 'polish' && m.material.name !== 'black') ??
      mark.children[0];
    const points = mesh.geometry.attributes.position;
    const box = new Box3().setFromBufferAttribute(points);
    assert(box.getSize(new Vector3()).length() < 0.18);
    for (let i = 0; i < points.count; i += Math.ceil(points.count / 10)) {
      const p = new Vector3().fromBufferAttribute(points, i);
      const hit = new Raycaster(p.clone().addScaledVector(inward, -0.05), inward).intersectObject(
        source,
        false
      )[0];
      assert(hit, mark.name);
      const gap = (hit.distance - 0.05) * 1000;
      assert(gap > -0.18 && gap < 6, mark.name + ' gap ' + gap);
    }
  }
  isolateBody(view, true, 'plate');
  poseBody(edition.families.values(), meta, view, true);
  const mounted = await reopen(edition.families.values(), view);
  assert(mounted.doc.asset.extras.frontPlate);
  view.spread = 82;
  poseBody(edition.families.values(), meta, view, true);
  const spread = await reopen(edition.families.values(), view);
  assert(mounted.bounds.equals(spread.bounds));
  isolateBody(view, true, 'quarters');
  poseBody(edition.families.values(), meta, view, true);
  assert.equal(edition.root.children.filter((g) => g.visible).length, 2);
  const { doc: quarters } = await reopen(edition.families.values(), view);
  assert.match(quarters.asset.extras.edition, /1999 Silver Arrow/);
  assert.equal(quarters.nodes.filter((n) => n.extras?.editionMark).length, 2);
  isolateBody(view, true, 'inside');
  view.cabinView = 'headrest';
  poseBody(edition.families.values(), meta, view, true);
  assert.deepEqual(
    edition.root.children.filter((g) => g.visible).map((g) => g.userData.editionMark),
    ['Left front headrest embroidery']
  );
  view.cabinView = 'storage';
  const dash = await json(edition.families.values(), view);
  assert.deepEqual(
    dash.nodes.filter((n) => n.extras?.editionMark).map((n) => n.extras.editionMark),
    ['Glove box plaque · unnumbered']
  );
  edition.dispose();
  const replacement = silverArrow(stock, {
    ...view,
    cabinSlots: { bucketL: slot(), bucketR: { mode: 'empty' } },
  });
  assert.equal(replacement.root.children.length, 3);
  assert(!replacement.families.has('edition.silverArrow.headL'));
  replacement.dispose();
}
