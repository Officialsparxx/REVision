// Engine-only visual comparisons. Nothing here authorizes a host installation.
import { donorChoices } from './family.mjs';
import { systems, validateSeries } from './assembly.mjs';
import { railIndex } from './rail-check.mjs';

export const combinations = {
  l67: {
    title: 'L67 · Gen III',
    base: 'L67',
    air: 'gen3',
    controls: 'cable',
    note: 'Series II supercharged reference. Retains the original lower intake, Gen III blower and return fuel system.',
  },
  'l67-v': {
    title: 'L67 · Gen V swap',
    base: 'L67',
    air: 'gen5',
    controls: 'cable',
    note: 'Keeps the L67 long block, heads and return fuel system. Changes the blower, lower intake, bypass, PCV and inlet hardware.',
  },
  l32: {
    title: 'L32 · donor engine',
    base: 'L32',
    air: 'gen5',
    controls: 'etc',
    note: 'Series III engine with Gen V induction, electronic throttle, returnless fuel and separate MAP and BARO sensors. Donor-specific internals and installation still need verification.',
  },
  'l32-cable': {
    title: 'L32 · Series II controls',
    base: 'L32',
    air: 'gen5',
    controls: 'cable',
    note: 'L32 long block with a proposed cable throttle and Series II return fuel conversion. Pedal, PCM, harness, sensors and calibration require a separate conversion.',
  },
  l36: {
    title: 'L36 · naturally aspirated',
    base: 'L36',
    air: 'na2',
    controls: 'cable',
    note: 'Series II naturally aspirated reference with composite upper plenum and lower-intake injector seats.',
  },
  'l36-alloy': {
    title: 'L36 · L26 upper',
    base: 'L36',
    air: 'na3',
    controls: 'cable',
    note: 'Keeps the L36 lower intake and cable controls. Stages the aluminum L26 plenum, PCV and an adapter. Check the EGR passage, MAP and vent plumbing.',
  },
  'l36-iii': {
    title: 'L36 · Gen III top swap',
    base: 'L36',
    air: 'gen3',
    controls: 'cable',
    note: 'Keeps the naturally aspirated L36 short block. Changes the head and injector layout, lower intake, fuel, supercharger and drive to the L67 study.',
  },
  'l36-v': {
    title: 'L36 · Gen V top swap',
    base: 'L36',
    air: 'gen5',
    controls: 'cable',
    note: 'Keeps the L36 short block. Shows supercharged heads and injector seats, L32 lower intake and blower, return fuel and a separate blower belt.',
  },
  l26: {
    title: 'L26 · naturally aspirated',
    base: 'L26',
    air: 'na3',
    controls: 'etc',
    note: 'Series III aluminum upper intake, electronic throttle, separate air meter and naturally aspirated returnless rail.',
  },
  'l26-v': {
    title: 'L26 · Gen V top swap',
    base: 'L26',
    air: 'gen5',
    controls: 'etc',
    note: 'Keeps the L26 short block. Changes the heads, injection, induction, drive and pressure sensors to a supercharged layout. The selected year identifies the base engine only.',
  },
};
export const throttleNames = {
  cable: 'Series II cable',
  northstar: 'Northstar · 75 mm + LQ4',
  etc: 'Series III electronic',
};
export const stackNames = {
  direct: 'Direct mount',
  quarter: '¼ in · Phenolic',
  insulator: '1 in · Phenolic',
  short: '1 in · Short Stack',
  full: '2.25 in · Full Stack',
};
export const railNames = {
  standard: 'Factory layout',
  lift: 'Injector spacers · 1 in study',
  logs: 'Billet logs',
};
export const sizes = [
  '380',
  '360',
  '350',
  '340',
  '330',
  '325',
  '320',
  '310',
  '300',
  '290',
  '280',
  '270',
  '260',
  '255',
];
const heights = { direct: 0, quarter: 6.35, insulator: 25.4, short: 25.4, full: 57.15 };
const lifts = [...new Set(Object.values(heights))];

const isVector = (v) => Array.isArray(v) && v.length === 3 && v.every(Number.isFinite);
const isUnit = (v) => isVector(v) && Math.abs(Math.hypot(...v) - 1) < 1e-6;
const near = (v, t) => Number.isFinite(v) && Math.abs(v - t) < 1e-6;
function isBasis(axes) {
  if (!Array.isArray(axes) || axes.length !== 3 || !axes.every(isUnit)) return false;
  const [[a, b, c], [d, e, f], [g, h, i]] = axes;
  return near(a * (e * i - f * h) + b * (f * g - d * i) + c * (d * h - e * g), 1);
}
const validKey = (k) => /^[a-zA-Z][a-zA-Z0-9]*$/.test(k) && !Object.hasOwn(Object.prototype, k);
function requireStudy(ok, where) {
  if (!ok) throw Error('Check the local 3800 comparison pack · ' + where + '.');
}
function checkDrive(study, series) {
  const { wheels, riseMM, axisMM } = study.drive;
  requireStudy(isVector(axisMM) && Object.keys(wheels).length === sizes.length, 'drive choices');
  for (const [id, lift] of Object.entries(heights)) requireStudy(near(riseMM[id], lift), id);
  const paths = new Set();
  for (const code of sizes) {
    const wheel = wheels[code];
    requireStudy(
      wheel?.part === 'wheel' + code &&
        near(wheel.inches, Number(code) / 100) &&
        near(wheel.outerMM, wheel.inches * 25.4) &&
        study.components[wheel.part]?.system === 'drive',
      code
    );
    for (const lift of lifts) {
      const path = wheel.paths[Math.round(100 * lift)];
      const old = lift === 0 && ['380', '340', '280'].includes(code) ? code.slice(0, 2) : '';
      const expected = old ? 'belt' + old : 'path' + code + 'h' + Math.round(100 * lift);
      requireStudy(
        path?.path === expected &&
          !paths.has(path.path) &&
          (old ? series : study).components[expected]?.system === 'drive' &&
          Number.isFinite(path.length) &&
          path.length > 0 &&
          Number.isFinite(path.wrap) &&
          path.wrap > 0 &&
          path.wrap < 360,
        expected
      );
      if (old) {
        const ref = series.checks.pulley[old];
        requireStudy(near(ref.length, path.length) && near(ref.wrap, path.wrap), 'reference drive ' + code);
      }
      paths.add(path.path);
    }
  }
}
function checkComponents(study, series) {
  const groups = new Set(),
    sources = { ...series.sources, ...study.sources };
  for (const [k, src] of Object.entries(study.sources))
    requireStudy(
      validKey(k) &&
        !Object.hasOwn(series.sources, k) &&
        src.label &&
        src.kind &&
        src.locator &&
        /^https:\/\//.test(src.url),
      'source ' + k
    );
  let bytes = 0,
    faces = 0,
    vertices = 0;
  for (const { group, mat, n, t } of study.entries) {
    requireStudy(
      Number.isSafeInteger(n) &&
        n > 0 &&
        Number.isSafeInteger(t) &&
        t > 0 &&
        Object.hasOwn(study.palette, mat) &&
        !Object.hasOwn(series.palette, mat),
      'surface ' + group
    );
    groups.add(group);
    bytes += 12 * (n + t) + 4 * Math.ceil(n / 4);
    faces += t;
    vertices += n;
  }
  requireStudy(
    bytes === study.bytes &&
      vertices === study.vertices &&
      faces === study.faces &&
      groups.size === Object.keys(study.components).length,
    'surface index'
  );
  for (const [id, p] of Object.entries(study.components)) {
    requireStudy(
      validKey(id) &&
        !Object.hasOwn(series.components, id) &&
        groups.has('s2.study|engine|' + id) &&
        p.engine === 'study' &&
        p.use === 'engine' &&
        p.layer === 'engine' &&
        p.scope === 'concept' &&
        Object.hasOwn(systems, p.system) &&
        p.name &&
        p.summary &&
        isVector(p.offset) &&
        Array.isArray(p.refs) &&
        p.refs.length &&
        p.refs.every((k) => Object.hasOwn(sources, k)),
      id
    );
    for (const e of p.evidence || [])
      requireStudy(
        p.refs.includes(e.source) &&
          Number.isFinite(e.value) &&
          ['documented', 'estimated', 'derived', 'measured'].includes(e.status) &&
          e.feature &&
          e.unit &&
          e.note,
        id
      );
    for (const c of p.cad || []) {
      const solid = study.solids[c.id];
      requireStudy(
        solid?.units === 'mm' &&
          isVector(c.originMM) &&
          isBasis(c.axes) &&
          solid.facesMM?.length === 2 &&
          solid.facesMM.every(Number.isFinite) &&
          solid.facesMM[0] < solid.facesMM[1] &&
          solid.axesAndRadiiMM?.length &&
          solid.axesAndRadiiMM.every((axis) => isVector(axis) && axis[2] > 0),
        'CAD ' + id
      );
    }
  }
}
export function comparisonLibrary(geometry, cars) {
  validateSeries(geometry);
  const { series, study } = geometry;
  requireStudy(
    study?.schema === 1 &&
      study.packId === '3800-combinations-r1' &&
      study.basePack === series?.packId &&
      study.referenceFrame === series.referenceFrame &&
      study.seriesSha256 === series.geometrySha256 &&
      [study.geometrySha256, study.seriesTableSha256, study.seriesSha256].every((s) =>
        /^[a-f0-9]{64}$/.test(s)
      ),
    'matched engine'
  );
  checkComponents(study, series);
  checkDrive(study, series);
  const { inlet } = study;
  requireStudy(
    isUnit(inlet.axis) &&
      isUnit(inlet.na2Axis) &&
      ['gen3', 'gen5', 'na3', 'na2'].every((k) => isVector(inlet.originsMM[k])) &&
      ['star3', 'star5', 'cable5'].every(
        (k) => Number.isFinite(inlet.thicknessMM[k]) && inlet.thicknessMM[k] > 0
      ) &&
      Number.isFinite(inlet.cableBackMM) &&
      isVector(study.regulatorMM?.socket) &&
      isVector(study.regulatorMM?.original),
    'inlet datums'
  );
  const donors = donorChoices(cars);
  requireStudy(
    donors.length && donors.length === new Set(donors.map((d) => d.id)).size,
    'Grand Prix applications'
  );
  return {
    series,
    study,
    donors,
    railReview: railIndex(study, series),
    meta: {
      ...series,
      packId: study.packId,
      components: { ...series.components, ...study.components },
      sources: { ...series.sources, ...study.sources },
    },
  };
}

export function choices(library, build, stack = 'direct') {
  if (!Object.hasOwn(combinations, build)) throw Error('Unknown 3800 combination.');
  const spec = combinations[build],
    sc = spec.air.startsWith('gen');
  const donors = library.donors.filter((d) => d.engine === spec.base);
  return {
    spec,
    sc,
    donors,
    throttles: spec.controls === 'etc' ? ['etc'] : sc ? ['cable', 'northstar'] : ['cable'],
    pulleys: sc ? ['press', ...sizes] : ['none'],
    stacks: sc ? Object.keys(stackNames) : ['direct'],
    rails: sc
      ? ['standard', ...(['short', 'insulator'].includes(stack) ? ['lift'] : []), 'logs']
      : ['standard'],
  };
}
export function initialBuild(library, build = 'l67-v', donor = '') {
  const { donors, throttles, pulleys } = choices(library, build);
  return checkBuild(library, {
    build,
    donor: donor || donors[0]?.id || '',
    throttle: throttles[0],
    pulley: pulleys[0],
    stack: 'direct',
    rail: 'standard',
    cover: false,
  });
}

export function coverAvailable(c) {
  return (
    ['l67', 'l36', 'l32', 'l26'].includes(c.build) &&
    c.throttle !== 'northstar' &&
    c.stack === 'direct' &&
    c.rail === 'standard' &&
    ['press', 'none'].includes(c.pulley)
  );
}

export function checkBuild(library, config) {
  if (
    !config ||
    Object.keys(config).sort().join() !== 'build,cover,donor,pulley,rail,stack,throttle' ||
    !Object.entries(config).every(([k, v]) => typeof v === (k === 'cover' ? 'boolean' : 'string'))
  )
    throw Error('Invalid 3800 build fields.');
  const { build, donor, throttle, pulley, stack, rail, cover } = config;
  const options = choices(library, build, stack);
  const expected = ['L26', 'L32'].includes(options.spec.base);
  if (
    (cover && !coverAvailable(config)) ||
    (expected ? !options.donors.some((d) => d.id === donor) : donor !== '') ||
    !options.throttles.includes(throttle) ||
    !options.stacks.includes(stack) ||
    !options.pulleys.includes(pulley) ||
    !options.rails.includes(rail)
  )
    throw Error('The year, throttle, drive or fuel selection does not belong to this 3800 build.');
  return { build, donor, throttle, pulley, stack, rail, cover };
}

export function buildFile(library, config) {
  return {
    format: 'revision-3800-build/1',
    model: library.study.packId,
    geometry: library.study.geometrySha256,
    series: library.study.seriesTableSha256,
    choice: checkBuild(library, config),
  };
}

export function readBuild(library, data) {
  if (
    data?.format !== 'revision-3800-build/1' ||
    data.model !== library.study.packId ||
    data.geometry !== library.study.geometrySha256 ||
    data.series !== library.study.seriesTableSha256 ||
    Object.keys(data).sort().join() !== 'choice,format,geometry,model,series'
  )
    throw Error('Select a 3800 build saved with this version of the study.');
  return checkBuild(library, data.choice);
}

// Each side keeps the same revision checks as a single file. Validate both
// before replacing either slot so an invalid donor cannot leave a mixed pair.
export function buildPair(library, { A, B }) {
  return { format: 'revision-3800-pair/1', A: buildFile(library, A), B: buildFile(library, B) };
}

export function readPair(library, data) {
  if (data?.format !== 'revision-3800-pair/1' || Object.keys(data).sort().join() !== 'A,B,format')
    throw Error('Select a saved 3800 comparison pair.');
  return { A: readBuild(library, data.A), B: readBuild(library, data.B) };
}
