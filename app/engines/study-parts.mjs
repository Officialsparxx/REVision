import { Matrix4, Quaternion, Vector3 } from 'three';
import { xyz } from '../coordinates.mjs';
import { selectPower } from './assembly.mjs';
import {
  choices,
  checkBuild,
  buildFile,
  throttleNames,
  stackNames,
  railNames,
  combinations,
  initialBuild,
  coverAvailable,
  comparisonLibrary,
} from './combinations.mjs';

const starParts = ['starThrottle', 'starCam', 'starBracket', 'starSensors', 'starLeads', 'lq4Boot', 'lq4'];
const etcParts = ['etc', 'etcDrive', 'gpDuct', 'gpMeter'];
const gen5Parts = ['gen5', 'nose5', 'm90Rotors', 'bypass5', 'vent5', 'tree5', 'purge5', 'boost5', 'seal5'];
const gen3Parts = ['m90', 'snout', 'm90Rotors', 'bypass', 'pcvL67', 'solenoid', 'boostSource'];
const six = (prefix) => Array.from({ length: 6 }, (_, i) => prefix + (i + 1));
const names = {
  gen3: 'Gen III M90',
  gen5: 'Gen V M90',
  na2: 'Composite upper',
  na3: 'Aluminum upper',
};
const v = (a) => new Vector3(...a);
const offset = (a, b, axis, depth) => v(a).sub(v(b)).addScaledVector(v(axis), depth).toArray();
const up = (mm) => [0, 0, mm];
const sceneAxis = (axis) => xyz(...axis).normalize();

// Use the same U, V and axial directions as the casting workplane. The original
// cable throttle on the L36 has a slightly different angle from the L67.
function frame(axis) {
  const w = sceneAxis(axis),
    up = Math.abs(w.y) > 0.98 ? new Vector3(0, 0, -1) : new Vector3(0, 1, 0);
  const u = up.cross(w).normalize();
  return new Matrix4().makeBasis(u, new Vector3().crossVectors(w, u), w);
}
function placement(mm, aim) {
  const translation = xyz(...mm);
  if (!aim) return { translation: translation.toArray() };
  const rotation = new Quaternion().setFromRotationMatrix(
    frame(aim.to).multiply(frame(aim.from).transpose())
  );
  const p = xyz(...aim.origin);
  translation.add(p).sub(p.clone().applyQuaternion(rotation));
  return { translation: translation.toArray(), rotation: rotation.toArray() };
}
function airSelection(study, config, spec, place, rise) {
  const { air } = spec,
    { originsMM: o, axis, thicknessMM: t, cableBackMM, na2Axis } = study.inlet;
  const mouth = o[air],
    shift = offset(mouth, o.gen5, axis, 0);
  if (config.throttle === 'etc') {
    place(etcParts, shift, rise);
    return etcParts;
  }
  if (config.throttle === 'northstar') {
    const plate = air === 'gen3' ? 'star3' : 'star5';
    place([plate], null, rise);
    place(starParts, offset(mouth, o.gen5, axis, t[plate] - t.star5), rise);
    return [plate, ...starParts];
  }
  const original = air === 'na2' || air === 'gen3';
  const na = air === 'na2' || air === 'na3';
  const origin = na ? o.na2 : o.gen3;
  const parts = na ? ['throttleL36', 'meterL36'] : ['throttleL67', 'meterL67'];
  if (original) place(parts, null, rise);
  else {
    place(['cable5'], shift, rise);
    place(
      parts,
      offset(mouth, origin, axis, t.cable5 + cableBackMM),
      rise,
      na ? { origin, from: na2Axis, to: axis } : null
    );
    parts.push('cable5');
  }
  return parts;
}
function driveSelection(study, config, place, rise) {
  const modular = config.pulley !== 'press';
  const wheel = study.drive.wheels[modular ? config.pulley : '380'];
  const { length, wrap, path } = wheel.paths[Math.round(rise * 100)];
  const rim = modular ? [wheel.part, 'mpsHub', 'mpsScrews'] : ['pulley38'];
  place(rim, null, rise);
  place([path]);
  return { inches: wheel.inches, outerMM: wheel.outerMM, path, length, wrap, modular, rim };
}

function concerns({ sc, spec }, config, rise, drive, donor) {
  const notes = [];
  if (drive?.inches < 2.8)
    notes.push('ZZP specifies snout machining below 2.8 in. The model leaves the snout unchanged.');
  if (rise && config.rail === 'standard')
    notes.push(
      'The factory rail stays at its original height. Check interference, injector seating and line reach.'
    );
  if (config.stack === 'full' && config.rail === 'logs')
    notes.push('The fuel-log listing names a 2 in core. Compatibility with this 2.25 in core is unresolved.');
  if (config.rail === 'lift')
    notes.push('Rail lift is estimated. Check stand height, cups, seal engagement and fasteners.');
  if (config.throttle === 'northstar') {
    if (spec.air === 'gen3')
      notes.push(
        'ZZP lists a 75 mm plate and a 72 mm Gen III inlet. The housing is an exterior reference. The port transition is unmodeled.'
      );
    notes.push('Cable actuation only. Verify the MAF, adapters, wiring and calibration.');
  }
  if (sc && ['L36', 'L26'].includes(spec.base))
    notes.push(
      'The naturally aspirated short block remains. Its pistons and compression differ from the factory supercharged engine.'
    );
  if (spec.air === 'gen5' && spec.controls === 'cable')
    notes.push(
      'Check the lower intake, gasket revision, bypass, PCV, vacuum, alternator and cable clearances.'
    );
  if (rise)
    notes.push(
      'Check hood clearance and belt take-up. Increased blower height also moves the inlet and pulley.'
    );
  if (donor)
    notes.push(
      'Series II geometry provides visual context for the donor. Verify the long block, pan, mounts and accessories on the actual engine.'
    );
  return notes;
}

// Replacement listings overlap. Neither an RPO nor a common service number
// identifies the materials or exact production revision in the selected car.
function serviceParts(base) {
  return ['L36', 'L26'].includes(base)
    ? { piston: '19299371', rod: '12593374', source: 'rodNA' }
    : { piston: '12539085', rod: '12593375', source: 'rodSC' };
}

function evidence({ spec, sc }, config, donor, drive) {
  const refs = new Set(['gpStudy', 'gm-assembly_cylinder_block', serviceParts(spec.base).source]);
  if (sc) refs.add('pressPulley');
  if (donor)
    for (const k of [
      'gp04',
      'gp05',
      'gp07',
      'gpViews',
      'gpPan',
      'gp04Block',
      'gp05Block',
      'gp07Block',
      'gm-assembly_cylinder_block',
      'gpVin',
      'gpLast',
    ])
      refs.add(k);
  if (sc && ['L36', 'L26'].includes(spec.base)) refs.add('topSwap');
  if (spec.controls === 'etc') {
    refs.add('gpFuel');
    refs.add(sc ? 'bosch201' : 'delphi427');
    if (!sc) refs.add('delphiKit');
  }
  if (spec.air === 'gen5') for (const k of ['gen5Swap', 'gp07', 'gpLIM']) refs.add(k);
  if (config.throttle === 'northstar') for (const k of ['starPlate', 'starTB', 'starKit']) refs.add(k);
  if (spec.controls === 'cable' && ['gen5', 'na3'].includes(spec.air)) refs.add('gen5Plate');
  if (drive?.modular) for (const k of ['mps', 'mpsScrews', 'snoutTool']) refs.add(k);
  if (config.stack !== 'direct')
    refs.add({ short: 'shortCore', full: 'fullCore' }[config.stack] || 'insulator');
  if (config.rail === 'lift') refs.add('liftKit');
  if (config.rail === 'logs' || donor) refs.add('fuelLogs');
  return [...refs];
}

function markReferences(library, ids, spec, donor, config) {
  const { meta, series } = library;
  const parts = { ...meta.components };
  const earlyPiston = spec.base === 'L26' ? 'pistonsL36' : 'pistonsL67';
  for (const id of ids) {
    const p = series.components[id];
    if (!p) continue;
    let note = '';
    if (donor)
      note =
        'Series II context only. The selected donor’s revision, placement and clearances are unverified.';
    if (donor && id === earlyPiston) {
      const { piston, rod } = serviceParts(spec.base);
      note =
        'Cross-listed service piston ' +
        piston +
        ' and rod ' +
        rod +
        '. Series II reference geometry. ' +
        (spec.base === 'L32'
          ? 'The Series III SC technical summary describes powder-metal rods. Confirm the actual rod, cap and revision.'
          : 'Confirm the actual rod material, cap and production revision.');
    }
    if (spec.air === 'gen5' && id === 'm90Rotors')
      note = 'Gen III rotor proxy. Gen V lobe form, timing, coating and clearances unresolved.';
    if ((spec.air === 'gen5' || config.build === 'l36-iii') && id === 'seatsL67')
      note =
        'Supercharged head seats, referenced to the Series II geometry. Verify the actual head castings.';
    if (donor && id === 'oil')
      note = 'Series II stamped sump proxy for the early layout. Check the actual pan, seal and sender.';
    if (note)
      parts[id] = {
        ...p,
        scope: 'proxy',
        summary: note + ' ' + p.summary,
        refs: [
          ...new Set([
            ...p.refs,
            ...(donor && id === earlyPiston
              ? [
                  'gp04Block',
                  'gp05Block',
                  'gp07Block',
                  'gpPan',
                  'gm-assembly_cylinder_block',
                  serviceParts(spec.base).source,
                ]
              : []),
          ]),
        ],
      };
  }
  return { ...meta, components: parts };
}

export function selectBuild(library, choice) {
  const config = checkBuild(library, choice);
  const { study, series, meta } = library;
  const options = choices(library, config.build, config.stack);
  const { spec, sc } = options;
  const donor = options.donors.find((d) => d.id === config.donor) || null;
  const { base, air, controls } = spec;
  const gen5 = air === 'gen5',
    returnless = controls === 'etc';
  const reference = sc ? 'L67' : 'L36';
  const short = ['L26', 'L36'].includes(base) ? 'L36' : 'L67';
  const rise = study.drive.riseMM[config.stack];
  const ids = new Set(),
    poses = {};
  function place(keys, delta = null, along = 0, aim = null) {
    const [x, y, z] = delta || up(0);
    for (const id of keys) {
      if (meta.components[id]?.use !== 'engine' || (meta.components[id].layer === 'cover' && !config.cover))
        throw Error('Missing engine component · ' + id + '.');
      ids.add(id);
      if (x || y || z + along || aim) poses[id] = placement([x, y, z + along], aim);
    }
  }
  const unchanged =
    (config.build === 'l67' || config.build === 'l36') &&
    config.throttle === 'cable' &&
    !rise &&
    config.rail === 'standard';
  if (unchanged) {
    // Retain the entire legacy assembly, including its verified connection graph.
    place([...selectPower(series, reference).ids].filter((k) => !series.components[k].only));
  } else {
    // Deliberate positive list. No inherited vehicle plumbing, drive-by-cable
    // harnesses, mounts or transmission are allowed into a donor comparison.
    place([
      'block',
      'gaskets',
      'heads',
      'filter',
      'pump',
      'timingCover',
      'timing',
      'valves',
      'crank',
      'filler',
      'rockerFront' + reference,
      'rockerRear' + reference,
      'journal' + reference,
      'pistons' + short,
      'alternator',
      'ac',
      'ps',
      'baseArms',
      'accessoryBelt',
      'accessoryPulleys',
      'starter',
      'waterOutlet',
      'exhaustFront',
      'exhaustRear',
      'crossover',
      'shield',
      'aftOutlet',
      'oxygen',
      'icm',
      'coil1',
      'coil2',
      'coil3',
      'boots',
      'sparkPlugs',
      'guideFront',
      'wire1',
      'wire3',
      'wire5',
      'guide' + reference,
      ...[2, 4, 6].map((i) => 'wire' + reference + i),
      'cmp',
      'ckp',
      'indicator',
      'heaterBoss',
    ]);
    place(donor?.year >= 2005 ? ['castPan'] : ['oil']);
    if (sc) {
      place(['blowerArms', 'scIdlers', 'seatsL67', gen5 ? 'lower5' : 'lowerL67']);
      place(gen5 ? gen5Parts : gen3Parts, null, rise);
      if (!returnless) place(['mapL67']);
      if (rise) place([config.stack + (gen5 ? '5' : '3')]);
    } else {
      place(['singleHub', 'seatsL36', 'lowerL36', 'upper26', 'pcv26', 'map26']);
    }
    if (returnless) {
      if (sc) place(['pressure32']);
      place(six(sc ? 'injL32' : 'injL26'));
    } else place(six('injector' + reference));
    const railLift = config.rail === 'lift' ? rise : 0;
    if (railLift) place(['liftKit']);
    if (config.rail === 'logs') {
      place(['billet', 'logTee', rise >= 25.4 ? 'logLower' : 'logUpper']);
      if (returnless) place(['logPlug']);
      else {
        const { original, socket } = study.regulatorMM;
        place(['logSocket'], null, rise);
        place(['logReturn' + Math.round(rise * 100)]);
        place(['fprL67'], v(socket).sub(v(original)).toArray(), rise, {
          origin: original,
          from: [-1, 0, 0],
          to: [0, 0, 1],
        });
      }
    } else {
      place([returnless ? (sc ? 'returnless32' : 'returnless26') : 'fuelRail' + reference], null, railLift);
      if (!returnless) place(['fpr' + reference], null, railLift);
    }
  }
  const inlet = airSelection(study, config, spec, place, rise);
  if (config.cover) place([(donor ? 'shield' : 'cover') + base]);
  const drive = sc ? driveSelection(study, config, place, rise) : null;
  const refs = evidence(options, config, donor, drive);
  for (const key of refs) if (!meta.sources[key]?.url) throw Error('Missing 3800 source · ' + key + '.');
  const warnings = concerns(options, config, rise, drive, donor);
  const review = library.railReview?.(ids, poses);
  if (review?.crossings.some((c) => c.upper))
    warnings.push(
      'Model surfaces cross near the upper fuel crossover. The original L67 study also has crossings. Clearance remains unresolved.'
    );
  const fuel = (returnless ? 'Returnless' : 'Return') + ' · ' + railNames[config.rail];
  const summary = {
    title: spec.title,
    base,
    donor: donor?.title || null,
    upper: names[air],
    pan: donor ? (donor.year >= 2005 ? 'Cast concept' : 'Stamped proxy') : 'Series II reference',
    service: serviceParts(base),
    injectors: returnless
      ? sc
        ? 'L32 · Bosch 12574393'
        : 'L26 · Delphi 12573427'
      : reference + ' reference',
    injectorLocation: sc ? 'Cylinder heads' : 'Lower intake',
    sensors: returnless && sc ? 'MAP and BARO' : 'MAP reference',
    throttle: throttleNames[config.throttle],
    fuel,
    stack: sc ? stackNames[config.stack] : null,
    riseMM: rise,
    drive,
    notes: spec.note,
    warnings,
    ...(review ? { railReview: review.evidence } : {}),
    cover: config.cover,
  };
  const boostSet = new Set([
    ...(gen5 ? gen5Parts : gen3Parts),
    gen5 ? 'lower5' : 'lowerL67',
    ...inlet,
    ...(drive?.rim || []),
    ...['quarter', 'insulator', 'short', 'full'].flatMap((k) => [k + '3', k + '5']),
  ]);
  const driveSet = new Set([
    'scIdlers',
    'blowerArms',
    gen5 ? 'nose5' : 'snout',
    ...(drive?.rim || []),
    drive?.path,
  ]);
  const filters = [
    [
      'top',
      'Top end',
      (id) => boostSet.has(id) || ['induction', 'fuel', 'vacuum'].includes(meta.components[id].system),
    ],
    ['inlet', 'Throttle and meter', (id) => inlet.includes(id)],
    ['adapter', 'Throttle adapter', (id) => ['star3', 'star5', 'cable5'].includes(id)],
    ...(review ? [['railCheck', 'Rail surface check', (id) => review.parts.has(id)]] : []),
    ['injectors', 'Six injectors', (id) => /^inj(ector)?L\d\d[1-6]$/.test(id)],
    ['pistonSet', 'Pistons and rods', (id) => id === 'pistons' + short],
    ...(sc
      ? [
          ['blower', 'Blower and lower intake', (id) => boostSet.has(id) && !inlet.includes(id)],
          ['core', 'Spacer or intercooler', (id) => id === config.stack + (gen5 ? '5' : '3')],
          ['belt', 'Blower drive', (id) => driveSet.has(id)],
          ['pulley', 'Pulley assembly', (id) => drive.rim.includes(id)],
        ]
      : []),
  ];
  const power = {
    meta: markReferences(library, ids, spec, donor, config),
    engine: base,
    host: false,
    transmission: false,
    cover: config.cover,
    ids,
    poses,
    filters,
    review,
    comparison: summary,
    refs,
    config,
    recipe: buildFile(library, config),
  };
  for (const id of ids)
    for (const port of meta.routes[id]?.ends || []) {
      const owner = meta.ports[port].part;
      if (owner && (!ids.has(owner) || poses[owner])) throw Error('Unresolved connection on ' + id + '.');
    }
  return power;
}

// Exercise the independent branches once, before offering any choices. The
// drive validator already checks each wheel and every belt path numerically.
export function prepareComparison(geometry, cars) {
  const library = comparisonLibrary(geometry, cars);
  const seen = new Set();
  function check(config) {
    for (const id of selectBuild(library, config).ids) seen.add(id);
  }
  for (const build of Object.keys(combinations)) {
    const base = initialBuild(library, build);
    const { donors, throttles, stacks, sc } = choices(library, build);
    check(base);
    if (coverAvailable(base)) check({ ...base, cover: true });
    for (const { id } of donors) check({ ...base, donor: id });
    for (const throttle of throttles) check({ ...base, throttle });
    if (!sc) continue;
    for (const stack of stacks) {
      for (const rail of choices(library, build, stack).rails) check({ ...base, stack, rail, pulley: '380' });
    }
  }
  for (const wheel of Object.values(library.study.drive.wheels)) {
    seen.add(wheel.part);
    for (const path of Object.values(wheel.paths)) seen.add(path.path);
  }
  for (const id of Object.keys(library.study.components))
    if (!seen.has(id)) throw Error('Unassigned 3800 component · ' + id + '.');
  return library;
}

// Compare authored parts and assembled poses. Shared geometry can be a
// reference on either side. Display separation has no bearing on this test.
export function modelChanges(a, b) {
  const onlyA = [...a.visible].filter((id) => !b.visible.has(id));
  const onlyB = [...b.visible].filter((id) => !a.visible.has(id));
  const moved = [],
    shared = [];
  const transform = (pose) => [...(pose?.translation ?? [0, 0, 0]), ...(pose?.rotation ?? [0, 0, 0, 1])];
  for (const id of a.visible) {
    if (!b.visible.has(id)) continue;
    const left = transform(a.power.poses[id]),
      right = transform(b.power.poses[id]);
    const target = left.some((v, i) => Math.abs(v - right[i]) > 1e-9) ? moved : shared;
    target.push(id);
  }
  return { onlyA, onlyB, moved, shared };
}
