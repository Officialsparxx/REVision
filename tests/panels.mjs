import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { gunzipSync } from 'node:zlib';
import { Group, Vector3 } from 'three';
import { availableMotion, poseBody } from '../app/coach/detail-motion.mjs';
import { closeBody, isolateBody } from '../app/coach/detail-parts.mjs';
import { makeAssetStore } from '../app/library.mjs';
import { selectPower, validateSeries } from '../app/engines/assembly.mjs';

// Generic mechanism for the source-only tests. Pass a model directory to
// repeat every assertion against the actual packed groups, without a GPU.
const directory = process.argv[2];
const store = makeAssetStore();
function load(key) {
  const meta = JSON.parse(readFileSync(join(directory, key + '.json')));
  const bytes = gunzipSync(readFileSync(join(directory, key + '.gz')));
  store.read(meta, bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength));
  return meta;
}
const stock = directory
  ? load('stock')
  : {
      hood: { pivot: [0, -20, 10], base: [12, -30, 10], top: [10, -40, 8], range: 1 },
      deck: {
        long: [10, 18, 4],
        short: [10, 12, 4],
        top: [10, 30, 2],
        base: [12, 17, 3],
        samples: Array.from({ length: 101 }, (_, i) => [
          i / 120,
          0,
          i / 5,
          -i / 10,
          -i / 200,
          -i / 140,
          i / 10,
        ]),
      },
    };
assert.deepEqual(availableMotion(stock), { hood: true, trunk: true });
assert.deepEqual(availableMotion({}), { hood: false, trunk: false });
assert(!availableMotion({ ...stock, deck: { ...stock.deck, samples: [] } }).trunk);
const mods = !directory || existsSync(join(directory, 'mod.json'));
if (directory && mods) load('mod');
const series = stock.requires?.includes('series') ? load('series') : null;
validateSeries({ stock, series });
if (!directory) {
  for (const motion of [
    'body',
    'hood',
    'deck',
    'longarm',
    'shortarm',
    'pop',
    'cable',
    '01TL',
    '01TR',
    '01SL',
    '01SR',
    '17JL',
    '17JR',
    '17KL',
    '17KR',
    'lip',
    'grille',
  ]) {
    const node = new Group();
    node.userData = {
      zone: motion === 'lip' ? 'add.lip' : 'all',
      motion: motion === 'lip' ? 'deck' : motion === 'grille' ? 'hood' : motion,
      piece:
        motion === 'lip' ? 'spoiler' : motion === 'grille' ? 'grille' : motion === 'hood' ? 'hood' : 'other',
    };
    store.families.set(motion, node);
  }
}
const groups = [...store.families.values()];
const near = (a, b) => assert(a.distanceTo(b) < 1e-10, a.toArray() + ' vs ' + b.toArray());
const point = ([x, y, z], side = 1) => new Vector3(side * x, z, -y).multiplyScalar(0.001);
const move = (node, p) => p.clone().applyQuaternion(node.quaternion).add(node.position);
const group = (motion) => groups.find((n) => n.visible && n.userData.motion === motion);
function checkStruts(rig, fixed, mobile, panel) {
  for (const [s, sign] of [
    ['L', 1],
    ['R', -1],
  ]) {
    const a = point(rig.base, sign),
      b = point(rig.top, sign),
      end = move(panel, b);
    const lower = group(fixed + s),
      upper = group(mobile + s);
    near(move(lower, a), a);
    near(move(upper, b), end);
    near(move(lower, b).sub(a).normalize(), end.clone().sub(a).normalize());
    near(move(upper, a).sub(end).normalize(), a.clone().sub(end).normalize());
  }
}
for (const style of mods ? ['stock', 'cut', 'wide'] : ['stock'])
  for (const engine of series ? ['L67', 'L36', null] : ['L67', null]) {
    const shared = engine !== 'L67';
    const cfg = { style, hidden: new Set(), spoiler: true, spread: 0, hood: 0, trunk: 0 };
    if (series && engine)
      cfg.power = selectPower(series, engine, { host: true, transmission: true, cover: true });
    const update = () => poseBody(groups, stock, cfg, shared);
    update();
    const visible = () => groups.filter((g) => g.visible);
    const original = visible();
    assert(original.length > 0);
    if (stock.frontPlate) {
      const plate = groups.find(g=>g.userData.piece==='plate');
      assert(plate && !plate.visible);
      cfg.frontPlate=true;
      update();
      assert.equal(plate.visible,style==='stock');
      if(style==='stock'){
        isolateBody(cfg,shared,'plate');
        update();
        assert.deepEqual(visible(),[plate]);
        isolateBody(cfg,shared,'all');
      }
      cfg.frontPlate=false;
      update();
      assert.deepEqual(visible(),original);
    }
    if (series) {
      const packed = original.filter((g) => g.userData.zone.startsWith('s2.'));
      assert.deepEqual(new Set(packed.map((g) => g.userData.piece)), cfg.power?.ids ?? new Set());
      assert.equal(
        original.some((g) => g.userData.piece === 'engine'),
        false
      );
    } else if (directory)
      assert.equal(
        original.some((g) => g.userData.piece === 'engine'),
        !shared
      );
    for (let i = 0; i <= 100; i++) {
      cfg.trunk = i;
      cfg.hood = 100 - i;
      update();
      const lid = group('deck'),
        hood = group('hood');
      const [angle, x, y, z, long, short, pop] = stock.deck.samples[i];
      near(lid.position, point([x, y, z]));
      near(group('pop').position, point([0, 0, pop]));
      near(move(hood, point(stock.hood.pivot)), point(stock.hood.pivot));
      for (const [node, expected] of [
        [lid, angle],
        [hood, (-stock.hood.range * cfg.hood) / 100],
        [group('longarm'), long],
        [group('shortarm'), short],
      ]) {
        assert(Math.abs(node.rotation.x - expected) < 1e-10);
      }
      for (const key of ['long', 'short']) {
        const pin = point(stock.deck[key]);
        near(move(group(key + 'arm'), pin), pin);
      }
      checkStruts(stock.deck, '17K', '17J', lid);
      checkStruts(stock.hood, '01T', '01S', hood);
      if (stock.entries?.some(row=>row.group==='all|01Y|other')) {
        const mesh=group('01Y').children[0];
        const weights=mesh.morphTargetInfluences;
        assert.equal(weights.length,22);
        const t=cfg.hood*22/100;
        const samples=[mesh.geometry.attributes.position,...mesh.geometry.morphAttributes.position];
        const prior=Math.floor(t),next=Math.ceil(t);
        for (const index of [0,665,1329]){
          const p=new Vector3().fromBufferAttribute(samples[prior],index);
          const q=new Vector3().fromBufferAttribute(samples[next],index);
          near(mesh.getVertexPosition(index,new Vector3()),p.lerp(q,t-prior));
        }
      }
      assert.equal(!!group('cable'), !i);
      for (const node of visible()) {
        const { motion } = node.userData;
        if (!['hood', 'deck'].includes(motion)) continue;
        const base = motion === 'hood' ? hood : lid;
        near(node.position, base.position);
        assert(node.quaternion.equals(base.quaternion));
      }
      assert.equal(
        visible().some((g) => g.userData.zone === 'add.lip'),
        style !== 'stock'
      );
    }
    cfg.hood = 100;
    cfg.spread = 100;
    update();
    assert(!group('01Y'));
    closeBody(cfg);
    update();
    assert.deepEqual(visible(), original);
    for (const node of visible()) {
      assert.equal(node.position.lengthSq(), 0);
      assert.deepEqual(node.quaternion.toArray(), [0, 0, 0, 1]);
    }
    isolateBody(cfg, shared, 'lid');
    cfg.trunk = 67;
    update();
    assert(group('longarm') && group('17JR') && group('deck') && !group('hood') && !group('cable'));
    cfg.trunk = 0;
    update();
    assert(group('cable'));
  }
console.log(
  'All 101 panel settings, both strut pairs, linkage pivots, layers and exact reassembly passed.',
  directory ? 'Packed assets.' : 'Synthetic mechanism.'
);
