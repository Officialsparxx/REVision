// The original 250 rows and the two front hubs have authored normals.
// All other surfaces retain their original triangles or quads.
import { xyz } from '../coordinates.mjs';
import { grandPrixAssemblyId } from './availability.mjs';

const original = '2e22300aba8de63116d239ebbaa94da9c0258df85e7359b07462c8951c676aad';
const master = 'd9a9d48ec83fa945aa90fa92e96f6f08171865cf6e193f8c83444867f84bc16b';
const masterIndex = '7f519e79ac73f2aaeffe2d3a9428e370bd7799f7fc1939350a73b305118bd353';
const sourceRows = 250;
const authored = 262;

const engine = [
  'longBlock',
  'internals',
  'induction',
  'accessories',
  'ignition',
  'electrical',
  'manifolds',
  'mn7',
];
const cabin = ['cockpit', 'seats', 'doorCards', 'lining'];
const chassis = ['frames', 'shafts', 'frontSusp', 'rearSusp', 'hubs'];
const bay = ['cover', ...engine, 'air', 'bayPower', 'service', 'cooling', 'plumbing'];

export const gpStudies = {
  cabin: ['Cabin', cabin],
  dash: ['Dashboard and controls', ['cockpit']],
  bay: ['Engine bay', bay],
  engine: ['L67 and 4T65-E HD · cover off', engine],
  under: [
    'Underbody',
    ['structure', ...chassis, 'pipes', 'fuel', 'brakes', 'calipers', 'plumbing', ...engine],
  ],
  front: ['Front hubs and rotors', ['hubs', 'brakes']],
  corners: ['Front wheels and hubs', ['hubs', 'brakes', 'calipers', 'wheels', 'covers']],
  glass: ['Glass and roof', ['shell', 'glass', 'rearview', 'defog']],
};

export function inStudy(key, part, choice) {
  const layers = gpStudies[choice]?.[1];
  if (!layers?.includes(part.layer)) return false;
  if (choice === 'front' || choice === 'corners')
    return key.startsWith('hub.') || key.startsWith('wheels.front.');
  if (choice === 'glass') return part.layer !== 'shell' || key === 'quarterRoof';
  return true;
}

const layers = [
  ...new Set([...bay, ...chassis, ...cabin, 'wireGuide', 'structure', 'fuel', 'pipes', 'boot']),
];
const expected = {
  'hub.flange.L': 'hubs',
  'hub.flange.R': 'hubs',
  'hub.carrier.L': 'hubs',
  'hub.carrier.R': 'hubs',
  'hub.stud.L': 'hubs',
  'hub.stud.R': 'hubs',
  'hub.nut.L': 'hubs',
  'hub.nut.R': 'hubs',
  'hub.bolt.L': 'hubs',
  'hub.bolt.R': 'hubs',
  'hub.rearStud.L': 'rearSusp',
  'hub.rearStud.R': 'rearSusp',
  'power.m90': 'induction',
  'power.coverL67': 'cover',
  'power.block': 'longBlock',
  'power.pulley38': 'accessories',
  'power.belt38': 'accessories',
  'power.mainCase': 'mn7',
  'power.extensionL67': 'mn7',
  'power.chainL67': 'mn7',
  'power.frontLoomL67': 'wireGuide',
  'power.rearLoomL67': 'wireGuide',
  'cardRear.L': 'doorCards',
  'cardRear.R': 'doorCards',
  bucketL: 'seats',
  bucketR: 'seats',
  rearSeat: 'seats',
  headliner: 'lining',
  gauges: 'cockpit',
  hud: 'cockpit',
  pan: 'structure',
  tank: 'fuel',
  subframe: 'frames',
  'axle.L': 'shafts',
  'axle.R': 'shafts',
  downpipe: 'pipes',
  radiator: 'cooling',
};
const vector = (v, limit) =>
  Array.isArray(v) && v.length === 3 && v.every((n) => Number.isFinite(n) && Math.abs(n) <= limit);
function check(ok) {
  if (!ok)
    throw Error('Missing or mismatched 1997 GTP assembly. Restore all files from a single native package.');
}

export function systems(table, parts, baseLayers) {
  const a = table?.assembly;
  const aim = a?.alignment;
  check(
    table?.packId === grandPrixAssemblyId &&
      table.schema === 2 &&
      table.status === 'Visual assembly study' &&
      a?.schema === 1 &&
      a.parent === original &&
      a.authoredRows === authored &&
      aim?.reference === '1997-SC-16' &&
      aim.frontCasterDeg === 3.02 &&
      aim.steeringDeg === 0 &&
      aim.thrustDeg === 0 &&
      Array.isArray(aim.camberDeg) &&
      aim.camberDeg.length === 2 &&
      aim.camberDeg[0] === -0.94 &&
      aim.camberDeg[1] === -1 &&
      Array.isArray(aim.totalToeDeg) &&
      aim.totalToeDeg.length === 2 &&
      aim.totalToeDeg.every((value) => value === 0.1) &&
      a.series?.sha256 === master &&
      a.series.tableSha256 === masterIndex &&
      vector(a.series.translationMM, 2000) &&
      a.parts &&
      a.layers &&
      Object.keys(a.parts).length === 235 &&
      Object.keys(a.layers).length === layers.length &&
      layers.every(
        (k) => typeof a.layers[k] === 'string' && a.layers[k].length && !Object.hasOwn(baseLayers, k)
      )
  );
  for (const [key, layer] of Object.entries(expected)) check(a.parts[key]?.layer === layer);
  const [x, y, z] = a.series.translationMM;
  check(Math.abs(x) <= 180 && y >= 1200 && y <= 1700 && z >= -495 && z <= -205);
  for (const [key, part] of Object.entries(a.parts)) {
    check(
      /^[a-zA-Z][a-zA-Z0-9.]*$/.test(key) &&
        !parts.has(key) &&
        !/^power\.(?:converter|pulley(?:28|34)|belt(?:28|34))$/.test(key)
    );
    check(
      layers.includes(part.layer) &&
        vector(part.offset, 2500) &&
        typeof part.name === 'string' &&
        part.name.length &&
        typeof part.note === 'string' &&
        part.note.length &&
        Array.isArray(part.sources) &&
        part.sources.length
    );
    parts.set(key, { ...part, offset: xyz(...part.offset), blade: null });
  }
  return { parts, layers: { ...baseLayers, ...a.layers }, expanded: true };
}

// A repeated point in a donor quad can give a zero-area half on the
// standard first diagonal. Match the verified source batches only.
export function donorZeroArea(row) {
  if (row.corners !== 4) return 0;
  if (row.group === 'gp97|body|power.m90Rotors' && row.n === 8832 && row.t === 16512) {
    if (row.mat === 's2plate') return 34;
    if (row.mat === 's2shadow') return 37;
  }
  if (row.group === 'gp97|body|power.timing' && row.mat === 's2plate' && row.n === 1136 && row.t === 1968)
    return 2;
  return 0;
}

export function assemblyLayout(table, base) {
  let vertices = 0,
    polygons = 0,
    authoredFloats = 0;
  const unique = new Set();
  for (const [i, row] of table.entries.entries()) {
    const key = row.group.split('|')[2];
    check(row.group === 'gp97|body|' + key && row.encoding === 'native-f64-v1' && !row.positionFrames);
    check(row.corners === 3 || (i >= authored && row.corners === 4 && row.t % 2 === 0));
    if (i < sourceRows) check(base.has(key));
    else {
      const section = key.startsWith('power.') ? 'series' : key.startsWith('hub.') ? 'hub' : 'studio';
      const id = [row.group, row.mat, row.corners].join('|');
      check(!unique.has(id) && row.section === section && (section === 'hub') === i < authored);
      check(Object.hasOwn(table.assembly.parts, key));
      unique.add(id);
    }
    if (i < authored) authoredFloats += row.n * 3;
    vertices += row.n;
    polygons += row.t / (row.corners - 2);
  }
  check(
    authoredFloats * 8 === table.normalBytes &&
      vertices === table.nativeSurfaces.vertices &&
      polygons === table.nativeSurfaces.polygons
  );
  const [x, y, z] = table.assembly.series.translationMM;
  return {
    authoredRows: authored,
    place(row, rest) {
      if (row.section !== 'series') return;
      for (let j = 0; j < rest.length; j += 3) {
        rest[j] += x;
        rest[j + 1] += z;
        rest[j + 2] -= y;
      }
      return donorZeroArea(row);
    },
  };
}

/** Use the installed cap faces for owner photos. The brochure comparison retains
 * its frozen registration so both bodies are projected from the same camera. */
export function photoStudy(study) {
  if (!study.assembly) return study;
  const {
    camera,
    assembly: { alignment },
  } = study;
  // This assembly revision raises the wheel center 9 mm along the spindle.
  // Match the axial transform in pose.rotation, applied to the cap tip.
  const capCenters = ['front', 'rear'].map((axle, i) => {
    const camber = (alignment.camberDeg[i] * Math.PI) / 180;
    const yaw = (-alignment.totalToeDeg[i] * Math.PI) / 360;
    const depth = camera.cap[i] + 9;
    const horizontal = depth * Math.cos(camber);
    return [
      camera.d[axle + 'Track'] / 2 + horizontal * Math.cos(yaw),
      camera[axle] + horizontal * Math.sin(yaw),
      camera.radius - depth * Math.sin(camber),
    ];
  });
  return { ...study, camera: { ...camera, capCenters } };
}
