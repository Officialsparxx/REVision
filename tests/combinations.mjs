// The catalog and build rules are public. Optional local paths also test the
// actual matched parts, projection and serialized assembled coordinates.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { gunzipSync } from 'node:zlib';
import { Group, Quaternion, Vector3 } from 'three';
import { makeAssetStore } from '../app/library.mjs';
import { installedEngine, selectPower } from '../app/engines/assembly.mjs';
import { families, familyIndex, familyKey, donorChoices, donorRecord } from '../app/engines/family.mjs';
import {
  buildFile,
  buildPair,
  checkBuild,
  choices,
  combinations,
  comparisonLibrary,
  coverAvailable,
  initialBuild,
  readBuild,
  readPair,
  sizes,
} from '../app/engines/combinations.mjs';
import { initialStudy, inspectPower, findParts } from '../app/engines/inspection.mjs';
import { engineFrame, engineScene, projectedEngine } from '../app/engines/scene.mjs';
import { modelChanges, prepareComparison, selectBuild } from '../app/engines/study-parts.mjs';
import { buildGLB, buildReference } from '../app/engines/study-export.mjs';

const json = (p) => JSON.parse(readFileSync(p));
const cars = json(new URL('../packs/gm-3800.json', import.meta.url)).cars;
const index = familyIndex(cars);
assert.deepEqual([...index.keys()], Object.keys(families));
assert.deepEqual(
  [...index.values()].map((v) => v.length),
  [44, 43, 10, 88, 40, 23, 6]
);
const finalRivieras = index.get('L67').filter(({ car }) => car.year === 1999 && car.model === 'Riviera');
assert.deepEqual(finalRivieras.map(({ variant }) => variant.trim).sort(), ['Silver Arrow', 'Supercharged']);
for (const { car, variant } of finalRivieras) {
  assert.equal(installedEngine(car, variant), null);
  assert.equal(donorRecord(car, variant), null);
}
assert.ok(index.get('earlyL67').every(({ car }) => car.year <= 1995));
assert.ok(index.get('L67').every(({ car }) => car.year >= 1996));
const donors = donorChoices(cars);
assert.deepEqual(
  donors.filter((d) => d.engine === 'L32').map((d) => d.id),
  ['2004-GTP', '2004-GTP-Comp-G', '2005-GTP', '2005-GTP-Comp-G', '2006-GT', '2007-GT']
);
assert.deepEqual(
  donors.filter((d) => d.engine === 'L26').map((d) => d.id),
  ['2004-GT1', '2004-GT2', '2005-Base', '2005-GT', '2006-Base', '2007-Base', '2008-Base']
);
const { car, variant } = index.get('L32')[0];
assert.equal(familyKey({ ...car, origin: 'CA' }, variant), null);
assert.equal(familyKey({ ...car, record: {} }, variant), null);
assert.equal(familyKey(car, { ...variant }), null);
assert.equal(donorRecord({ ...car, year: 2008 }, variant), null);
assert.equal(donorRecord({ ...car, code: 'G' }, variant), null);
for (const v of [
  { ...variant, body: 'Coupe' },
  { ...variant, trim: 'GT' },
  { ...variant, transmission: '4T65-E' },
])
  assert.equal(donorRecord({ ...car, variants: [v] }, v), null);
for (const { car, variant } of [...index.get('L26'), ...index.get('L32')])
  assert.equal(installedEngine(car, variant), null);

const example = {
  donors,
  study: { packId: 'sample', geometrySha256: 'f'.repeat(64), seriesTableSha256: 'e'.repeat(64) },
};
const start = initialBuild(example);
assert.equal(start.build, 'l67-v');
assert.equal(sizes.length, 14);
assert.equal(new Set(sizes).size, sizes.length);
for (const invalid of [
  null,
  {},
  [],
  { ...start, extra: 1 },
  { ...start, throttle: null },
  { ...start, build: 'constructor' },
  { ...start, donor: '2007-GT' },
  { ...start, throttle: 'etc' },
  { ...start, rail: 'lift' },
  { ...start, pulley: '275' },
  { ...start, stack: 'cut' },
  { ...start, cover: true },
  { ...start, cover: 1 },
  { ...initialBuild(example, 'l36'), pulley: 'press' },
  { ...initialBuild(example, 'l26'), stack: 'full' },
  { ...initialBuild(example, 'l32'), donor: '2008-Base' },
  { ...initialBuild(example, 'l32'), donor: '' },
  { ...initialBuild(example, 'l32'), throttle: 'northstar' },
  { ...initialBuild(example, 'l32-cable'), throttle: 'etc' },
])
  assert.throws(() => checkBuild(example, invalid));
const recipe = buildFile(example, start);
const pair = { A: start, B: initialBuild(example, 'l32', '2007-GT') };
const both = buildPair(example, pair);
assert.deepEqual(readPair(example, JSON.parse(JSON.stringify(both))), pair);
for (const invalid of [
  null,
  recipe,
  { ...both, format: 'revision-3800-pair/2' },
  { ...both, extra: 1 },
  { ...both, A: null },
  { ...both, B: { ...both.B, series: 'stale' } },
  { ...both, B: { ...both.B, choice: { ...pair.B, donor: '2008-Base' } } },
])
  assert.throws(() => readPair(example, invalid));
assert.throws(() => readBuild(example, both));
for (const invalid of [
  null,
  {},
  { ...recipe, other: '1' },
  { ...recipe, format: 'x' },
  { ...recipe, model: 'x' },
  { ...recipe, series: 'x' },
  { ...recipe, geometry: 'x' },
  { ...recipe, choice: { ...start, build: '__proto__' } },
])
  assert.throws(() => readBuild(example, invalid));

function* matrix(library) {
  for (const build of Object.keys(combinations)) {
    for (const stack of choices(library, build).stacks) {
      const { donors, throttles, pulleys, rails } = choices(library, build, stack);
      for (const donor of donors.length ? donors.map((d) => d.id) : [''])
        for (const throttle of throttles)
          for (const pulley of pulleys)
            for (const rail of rails) {
              const c = { build, donor, throttle, pulley, stack, rail, cover: false };
              yield c;
              if (coverAvailable(c)) yield { ...c, cover: true };
            }
    }
  }
}
let count = 0;
for (const config of matrix(example)) {
  assert.deepEqual(readBuild(example, buildFile(example, config)), config);
  const selected = { A: config, B: pair.B };
  assert.deepEqual(readPair(example, buildPair(example, selected)), selected);
  count++;
}
assert.equal(count, 5964);
console.log('3800 family gates, Grand Prix trims and', count, 'build file round trips passed.');

function checkMatrix(library) {
  const union = new Set(),
    paths = new Set();
  for (const config of matrix(library)) {
    const { build, donor, throttle, stack, pulley, rail, cover } = config;
    const { spec, sc } = choices(library, build, stack);
    const { ids, meta, comparison, poses, refs, host, transmission, engine, review } = selectBuild(
      library,
      config
    );
    if (library.railReview) {
      assert.ok(review && [...review.parts].every((id) => ids.has(id)));
      assert.ok(
        review.crossings.every(({ rail, casting }) => review.parts.has(rail) && review.parts.has(casting))
      );
      assert.equal(comparison.railReview, review.evidence);
    }
    assert.ok(!host && !transmission && engine === spec.base);
    const naBase = ['L36', 'L26'].includes(engine);
    assert.deepEqual(
      comparison.service,
      naBase
        ? { piston: '19299371', rod: '12593374', source: 'rodNA' }
        : { piston: '12539085', rod: '12593375', source: 'rodSC' }
    );
    const etc = throttle === 'etc',
      star = throttle === 'northstar',
      v = spec.air === 'gen5';
    assert.equal(ids.has('pistonsL36'), naBase);
    assert.equal(ids.has('pistonsL67'), !naBase);
    assert.equal(ids.has('seatsL67'), sc);
    assert.equal(ids.has('lower5'), v);
    assert.equal(ids.has('gen5'), v);
    assert.equal(ids.has('m90'), spec.air === 'gen3');
    assert.equal(ids.has('upper26'), spec.air === 'na3');
    assert.equal(ids.has('castPan'), !!donor && !donor.startsWith('2004-'));
    assert.equal(ids.has('oil'), !ids.has('castPan'));
    assert.equal(ids.has((donor ? 'shield' : 'cover') + engine), cover);
    for (const k of ['etc', 'etcDrive', 'gpDuct', 'gpMeter']) assert.equal(ids.has(k), etc);
    for (const k of ['starThrottle', 'starCam', 'starSensors', 'lq4', 'lq4Boot'])
      assert.equal(ids.has(k), star);
    assert.equal(ids.has('star5'), star && v);
    assert.equal(ids.has('star3'), star && !v);
    assert.equal(ids.has('cable5'), throttle === 'cable' && (v || spec.air === 'na3'));
    assert.equal(ids.has('fprL67'), !etc && sc);
    assert.equal(ids.has('pressure32'), etc && sc);
    assert.equal(ids.has('returnless32'), etc && sc && rail !== 'logs');
    assert.equal(ids.has('returnless26'), etc && !sc);
    assert.equal(ids.has('billet'), rail === 'logs');
    assert.equal(ids.has('logPlug'), rail === 'logs' && etc);
    assert.equal(ids.has('liftKit'), rail === 'lift');
    assert.equal([...ids].filter((k) => /^inj(ector)?L\d\d[1-6]$/.test(k)).length, 6);
    assert.equal([...ids].filter((k) => /^path\d+|^belt\d+$/.test(k)).length, sc ? 1 : 0);
    assert.equal(ids.has('pulley38'), pulley === 'press');
    assert.equal(ids.has('mpsHub'), sc && pulley !== 'press');
    assert.ok(refs.every((k) => meta.sources[k]?.url));
    if (sc) {
      const { drive, riseMM } = comparison;
      paths.add(drive.path);
      assert.ok(ids.has(drive.path));
      assert.ok(drive.rim.every((k) => ids.has(k)));
      assert.equal(drive.inches, pulley === 'press' ? 3.8 : Number(pulley) / 100);
      assert.ok(Math.abs(drive.outerMM - drive.inches * 25.4) < 1e-6);
      for (const id of [v ? 'gen5' : 'm90', v ? 'nose5' : 'snout', ...drive.rim])
        assert.equal(poses[id]?.translation[1] || 0, riseMM / 1000);
      assert.equal(poses[v ? 'lower5' : 'lowerL67'], undefined);
      assert.equal(
        comparison.warnings.some((t) => t.includes('snout machining')),
        drive.inches < 2.8
      );
      assert.equal(
        comparison.warnings.some((t) => t.includes('2.25 in core')),
        rail === 'logs' && stack === 'full'
      );
    } else assert.equal(comparison.drive, null);
    for (const id of ids) {
      union.add(id);
      assert.equal(meta.components[id].use, 'engine');
      if (donor && library.series.components[id]) assert.equal(meta.components[id].scope, 'proxy');
    }
  }
  assert.equal(paths.size, 56);
  assert.deepEqual(
    Object.keys(library.study.components).filter((k) => !union.has(k)),
    []
  );
}

async function header(blob) {
  const size = new DataView(await blob.slice(0, 20).arrayBuffer()).getUint32(12, true);
  return JSON.parse(await blob.slice(20, 20 + size).text());
}

// Check relative CAD axes and mating planes in the assembled frame, independently
// of the renderer. This tests internal model consistency, never physical fit.
function matchedDatums(library) {
  const { study } = library;
  const center = (id) => study.components[id].cad[0];
  const solid = (id) => study.solids[center(id).id];
  const pattern = (id) => solid(id).axesAndRadiiMM.map(([x, y]) => [x, y]);
  function position(power, id) {
    const pose = power.poses[id];
    assert.ok(!pose?.rotation);
    const [x, z, ny] = pose?.translation || [0, 0, 0];
    return new Vector3(...center(id).originMM).addScaledVector(new Vector3(x, -ny, z), 1000);
  }
  const coincide = (a, b) => assert.ok(a.distanceTo(b) < 1e-6, 'Model datum mismatch in mm');
  const axis = new Vector3(...study.inlet.axis);
  for (const id of ['star3', 'star5']) {
    assert.deepEqual(pattern(id).slice(-3), pattern('starThrottle').slice(-3));
    assert.equal(solid(id).axesAndRadiiMM[0][2], 37.5);
    assert.deepEqual(center(id).axes, center('starThrottle').axes);
    assert.deepEqual(solid(id).facesMM, [0, study.inlet.thicknessMM[id]]);
  }
  assert.deepEqual(pattern('star5').slice(1, 5), pattern('etc').slice(1));
  assert.deepEqual(pattern('cable5').slice(1, 5), pattern('etc').slice(1));
  for (const code of sizes) {
    const rim = 'wheel' + code;
    assert.deepEqual(center(rim).axes, center('mpsHub').axes);
    assert.deepEqual(center(rim).originMM, study.drive.axisMM);
    assert.deepEqual(pattern(rim).slice(-5), pattern('mpsHub').slice(-5));
    assert.ok(Math.abs(solid(rim).axesAndRadiiMM[0][2] * 2 - study.drive.wheels[code].outerMM) < 1e-6);
  }
  for (const build of ['l67', 'l67-v', 'l32', 'l36-alloy', 'l26']) {
    for (const stack of choices(library, build).stacks) {
      const opts = choices(library, build, stack);
      for (const throttle of opts.throttles) {
        const config = { ...initialBuild(library, build), throttle, stack };
        if (opts.sc) config.pulley = '325';
        const power = selectBuild(library, config);
        const { riseMM } = power.comparison;
        const air = opts.spec.air;
        const mouth = new Vector3(...study.inlet.originsMM[air]).add(new Vector3(0, 0, riseMM));
        for (const id of ['star3', 'star5', 'cable5', 'etc']) {
          if (!power.ids.has(id)) continue;
          const origin = position(power, id);
          coincide(origin, mouth);
          if (throttle === 'northstar')
            coincide(origin.addScaledVector(axis, solid(id).facesMM[1]), position(power, 'starThrottle'));
        }
        if (!opts.sc) continue;
        coincide(position(power, 'mpsHub'), position(power, 'wheel325'));
        if (air === 'gen5' && stack !== 'direct') {
          const id = stack + '5';
          assert.deepEqual(pattern(id), pattern('lower5'));
          assert.deepEqual(center(id).axes, center('lower5').axes);
          const top = position(power, 'lower5').add(new Vector3(0, 0, solid('lower5').facesMM[1]));
          coincide(top, position(power, id));
          assert.equal(solid(id).facesMM[1], riseMM);
        }
      }
    }
  }
}

async function packed(base, study) {
  const store = makeAssetStore();
  store.floor = new Group();
  const geometry = { stock: json(join(base, 'stock.json')) };
  for (const [key, dir] of [
    ['series', base],
    ['study', study],
  ]) {
    const table = (geometry[key] = json(join(dir, key + '.json')));
    const data = gunzipSync(readFileSync(join(dir, key + '.gz')));
    store.read(table, data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength));
  }
  const library = prepareComparison(geometry, cars);
  for (const build of ['l67', 'l36'])
    for (const cover of [false, true]) {
      const config = { ...initialBuild(library, build), cover };
      const power = selectBuild(library, config);
      assert.deepEqual(power.ids, selectPower(library.series, power.engine, { cover }).ids);
      assert.deepEqual(power.poses, {});
    }
  for (const mutate of [
    (t) => (t.schema = 7),
    (t) => (t.geometrySha256 = ''),
    (t) => (t.seriesSha256 = '0'.repeat(64)),
    (t) => (t.referenceFrame = 'wrong'),
    (t) => t.entries[0].t++,
    (t) => (t.components.gen5.scope = 'stock'),
    (t) => t.components.gen5.refs.push('unknown'),
    (t) => t.drive.wheels['280'].paths[0].length++,
    (t) => (t.drive.wheels['320'].paths[635].path = 'path310h635'),
    (t) => (t.inlet.axis = [1, 1, 1]),
    (t) => (t.components.star5.cad[0].axes[1] = t.components.star5.cad[0].axes[0]),
    (t) => (t.solids.wheel380.axesAndRadiiMM[0][2] = -1),
  ]) {
    const copy = structuredClone(geometry.study);
    mutate(copy);
    assert.throws(() => comparisonLibrary({ ...geometry, study: copy }, cars));
  }
  const missing = structuredClone(geometry.study);
  delete missing.components.star5;
  missing.entries = missing.entries.filter((e) => {
    if (!e.group.endsWith('|star5')) return true;
    missing.faces -= e.t;
    missing.vertices -= e.n;
    missing.bytes -= 12 * (e.n + e.t) + 4 * Math.ceil(e.n / 4);
    return false;
  });
  assert.throws(() => prepareComparison({ ...geometry, study: missing }, cars), /star5/);
  if (geometry.study.railReview) {
    for (const mutate of [
      (r) => (r.series = '0'.repeat(64)),
      (r) => (r.geometry = ''),
      (r) => r.cases.push(r.cases[0]),
      (r) => (r.cases[0].offsets.m90[2] += 0.003),
      (r) => (r.cases[0].crossings[0].sites[0][1] = Infinity),
      (r) => (r.cases[0].crossings[0].rail = 'other'),
    ]) {
      const study = structuredClone(geometry.study);
      mutate(study.railReview);
      assert.throws(() => prepareComparison({ ...geometry, study }, cars), /Rail surface check/);
    }
    const old = structuredClone(geometry.study);
    delete old.railReview;
    assert.equal(prepareComparison({ ...geometry, study: old }, cars).railReview, null);
  }
  checkMatrix(library);
  matchedDatums(library);
  const groups = [...store.families.values()];
  const assembled = (config) => inspectPower(selectBuild(library, config), initialStudy());
  const gt = initialBuild(library, 'l32', '2006-GT');
  const original = assembled(gt);
  const later = assembled({ ...gt, donor: '2007-GT' });
  const same = modelChanges(original, later);
  assert.deepEqual(same, { onlyA: [], onlyB: [], moved: [], shared: [...original.visible] });
  const raised = assembled({ ...gt, stack: 'short' });
  assert.equal(original.bySystem.has('core'), false);
  assert.equal(original.bySystem.has('adapter'), false);
  assert.deepEqual(raised.bySystem.get('core').ids, ['short5']);
  for (const [build, throttle, plate] of [
    ['l67-v', 'cable', 'cable5'],
    ['l36-alloy', 'cable', 'cable5'],
    ['l67-v', 'northstar', 'star5'],
    ['l67', 'northstar', 'star3'],
  ]) {
    const view = assembled({ ...initialBuild(library, build), throttle });
    assert.deepEqual(view.bySystem.get('adapter').ids, [plate]);
  }
  const delta = modelChanges(original, raised);
  assert.ok(delta.shared.includes('lower5') && delta.shared.includes('returnless32'));
  for (const id of ['gen5', 'etc', 'nose5']) assert.ok(delta.moved.includes(id));
  assert.ok(delta.onlyA.length && delta.onlyB.length);
  assert.deepEqual(modelChanges(raised, original).onlyA, delta.onlyB);
  assert.throws(() => engineFrame([], raised, 0), /Missing part/);
  for (const [build, options, system] of [
    ...(library.railReview
      ? [
          ['l32', { stack: 'short' }, 'railCheck'],
          ['l36', {}, 'railCheck'],
        ]
      : []),
    ['l67-v', { throttle: 'northstar', stack: 'short', rail: 'logs', pulley: '325' }, 'top'],
    ['l36-alloy', {}, 'inlet'],
    ['l32', { donor: '2007-GT', pulley: '255', stack: 'full' }, 'belt'],
    ['l26', { cover: true }, 'all'],
    ['l67', { pulley: '380' }, 'pulley'],
  ]) {
    const power = selectBuild(library, { ...initialBuild(library, build), ...options });
    const state = { ...initialStudy(), system };
    const view = inspectPower(power, state);
    if (system === 'railCheck') {
      assert.deepEqual(view.visible, power.review.parts);
      assert.equal(power.review.crossings.length === 0, build === 'l36');
    }
    if (build === 'l67-v') {
      assert.ok(findParts(power.meta, view.pool, 'Northstar').includes('star5'));
      assert.ok(power.poses.fprL67.rotation);
    }
    if (build === 'l36-alloy') assert.ok(power.poses.throttleL36.rotation);
    const scene = engineScene(
      store,
      state,
      () => view,
      () => {}
    );
    scene.update();
    assert.match(scene.caption(), /unverified/);
    if (system === 'railCheck') {
      const dots = scene.root.children.flatMap((g) => g.children).filter((p) => p.isPoints);
      assert.equal(dots.length, build === 'l36' ? 0 : 2);
      assert.ok(dots.every((p) => p.userData.unpickable && p.geometry.attributes.position.count > 0));
    }
    assert.deepEqual(new Set(groups.filter((g) => g.visible).map((g) => g.userData.piece)), view.visible);
    const ref = JSON.parse(JSON.stringify(buildReference(library, view)));
    assert.deepEqual(new Set(Object.keys(ref.components)), view.visible);
    assert.ok(Object.values(ref.sources).every((s) => s?.url));
    assert.doesNotMatch(JSON.stringify(ref), /file:\/\/|[A-Z]:\\|\/Users\/|\.local\//i);
    const raw = buildGLB(groups, view),
      doc = await header(raw);
    assert.equal(doc.asset.extras.units, 'metre');
    assert.deepEqual(doc.asset.extras.build.choice, power.config);
    const nodes = doc.nodes.filter((n) => n.mesh !== undefined);
    assert.equal(nodes.length, view.visible.size);
    for (const g of groups.filter((g) => g.visible)) {
      const id = g.userData.piece;
      const node = nodes.find((n) => n.extras.part === id);
      assert.deepEqual(node.translation, ref.poses[id]?.translation);
      assert.deepEqual(node.rotation, ref.poses[id]?.rotation);
      assert.ok(g.position.distanceTo(new Vector3(...(node.translation || []))) < 1e-9);
      assert.ok(g.quaternion.angleTo(new Quaternion(...(node.rotation || []))) < 1e-6);
    }
    const frame = scene.projectedBounds(new Vector3(1, 0, 0), new Vector3(0, 1, 0));
    assert.ok(frame.left < frame.right && frame.bottom < frame.top);
    const clones = engineFrame(groups, view, 0, true);
    assert.deepEqual(projectedEngine(clones)(new Vector3(1, 0, 0), new Vector3(0, 1, 0)), frame);
    for (const copy of clones) {
      const source = groups.find((g) => g.userData.piece === copy.userData.piece);
      assert.notEqual(copy, source);
      assert.notEqual(copy.children[0], source.children[0]);
      assert.equal(copy.children[0].geometry, source.children[0].geometry);
      assert.ok(copy.position.equals(source.position) && copy.quaternion.equals(source.quaternion));
    }
    state.spread = 87;
    scene.update();
    assert.ok(scene.lock());
    assert.ok(scene.root.children.every((g) => !g.children.some((p) => p.isPoints)));
    assert.deepEqual(
      projectedEngine(engineFrame(groups, view, 0))(new Vector3(1, 0, 0), new Vector3(0, 1, 0)),
      frame
    );
    assert.equal(
      Buffer.compare(
        Buffer.from(await raw.arrayBuffer()),
        Buffer.from(await buildGLB(groups, view).arrayBuffer())
      ),
      0
    );
    assert.throws(() =>
      buildGLB(
        groups.filter((g) => !g.visible),
        view
      )
    );
    assert.throws(() => buildReference(library, { power, visible: new Set(['missing']) }));
    scene.dispose();
    assert.ok(groups.every((g) => g.position.length() === 0 && g.quaternion.w === 1));
  }
  console.log(
    'Matched stock baselines, 56 paths, all combinations, display poses, datums and GLB exports passed.'
  );
}
if (process.argv[2]) await packed(process.argv[2], process.argv[3]);
