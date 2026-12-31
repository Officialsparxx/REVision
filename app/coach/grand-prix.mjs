// Original sections and removable details share a single front-hub frame.
// Exploded offsets below are in display millimetres and never enter a file.
import { Box3, Color, Group } from 'three';
import { assessment, exportRating } from '../accuracy.mjs';
import { xyz } from '../coordinates.mjs';
import { makeAssetStore } from '../library.mjs';
import { allNative } from '../native-geometry.mjs';
import { grandPrixId, grandPrixAssemblyId } from './availability.mjs';
import { assemblyLayout, donorZeroArea, gpStudies, inStudy, systems } from './grand-prix-systems.mjs';
import { exportSurfaces } from './detail-export.mjs';

// US Pontiac brochure, PDF p. 16. Exclude the three SE-only codes. RGB and
// material response are illustrative. No colorimetry survives a brochure scan.
export const gpPaint = [
  ['16 · Bright White', '#efece7', 0.13, 0.31],
  ['35 · Dark Teal Metallic', '#175254', 0.6, 0.245],
  ['41 · Black', '#18191b', 0.12, 0.223],
  ['53 · Medium Red Metallic', '#992133', 0.54, 0.235],
  ['81 · Bright Red', '#d41f29', 0.13, 0.232],
  ['89 · Medium Purple Metallic', '#50375e', 0.55, 0.246],
].map(([name, hex, metal, rough]) => [name, hex, new Color(hex).toArray(), metal, rough]);

export const gpWheels = {
  polished: 'QD1 + V2C · polished',
  silver: 'QD1 + 15P · silver',
  white: 'QD1 + 16P · white',
};

export const gpLayers = {
  shell: 'Roof and quarters',
  nose: 'Front fascia',
  hood: 'Hood and cowl',
  sides: 'Doors and fenders',
  tail: 'Rear fascia',
  deck: 'Trunk and spoiler',
  glass: 'Glass and seals',
  rearview: 'Inside mirror · reference',
  defog: 'Heater grid · schematic',
  lights: 'Exterior lamps',
  trim: 'Mirrors and trim',
  badging: 'Badges and lettering',
  wipers: 'Wipers',
  wheels: 'Alloy wheels',
  covers: 'Wheel nut covers',
  tires: 'Tires',
  brakes: 'Rotor studies',
  calipers: 'Caliper outlines · estimated',
  liners: 'Wheel housings',
  backing: 'Visual backings',
};

// [layer, inspection name, X, Y, Z, paired]. Positive X is the car's left.
const definitions = {
  quarterRoof: ['shell', 'Roof and rear quarters', 0, 0, 0],
  rocker: ['sides', 'Rocker', 270, 0, -200, true],
  doorFront: ['sides', 'Front door', 475, -80, 20, true],
  doorRear: ['sides', 'Rear door', 475, 85, 20, true],
  fender: ['sides', 'Front fender', 315, -275, 260, true],
  hood: ['hood', 'Hood', 0, -150, 550],
  cowl: ['hood', 'Cowl cover', 0, 0, 230],
  fasciaFront: ['nose', 'Front bumper cover', 0, -570, 0],
  grille: ['nose', 'Grille', 60, -860, 50, true],
  intake: ['nose', 'Lower intake', 0, -860, -100],
  decklid: ['deck', 'Trunk lid', 0, 155, 400],
  spoiler: ['deck', 'Rear spoiler', 0, 225, 670],
  fasciaRear: ['tail', 'Rear bumper cover', 0, 560, 0],
  valance: ['tail', 'Lower valance', 0, 720, -150],
  exhaust: ['tail', 'Exhaust outlets', 0, 375, -300],
  fuelDoor: ['trim', 'Fuel door · left', 295, 150, 200],
  mirror: ['trim', 'Door mirror', 785, -100, 175, true],
  roofJoint: ['trim', 'Roof joint molding', 120, 0, 385, true],
  windshield: ['glass', 'Windshield', 0, -260, 650],
  insideMirror: ['rearview', 'Manual inside mirror · estimate', 0, -260, 650],
  backlight: ['glass', 'Rear glass', 0, 180, 710],
  heater: ['defog', 'Rear heater grid · schematic', 0, 180, 710],
  'glass.front': ['glass', 'Front side glass', 525, -95, 425, true],
  'glass.rear': ['glass', 'Rear side glass', 525, 90, 425, true],
  'glass.quarter': ['glass', 'Fixed quarter glass', 520, 230, 425, true],
  headlamp: ['lights', 'Headlamp and corner light', 265, -630, 200, true],
  fogLamp: ['lights', 'Fog lamp', 240, -760, -160, true],
  taillamp: ['lights', 'Tail lamp', 285, 535, 185, true],
  highStop: ['lights', 'Center stop lamp · estimated', 0, 185, 305],
  noseEmblem: ['badging', 'Front crest', 0, -960, 155],
  doorEmblem: ['badging', 'GTP nameplate', 685, -85, 20, true],
  deckScript: ['badging', 'Trunk lettering', 0, 375, 415],
  frontScript: ['badging', 'Front cover lettering', 0, -945, 0],
  valanceScript: ['badging', 'Rear valance lettering', 0, 905, -150],
  'wiper.manual': ['wipers', 'Wiper · manual 20 in', 75, -250, 350, true],
  'wiper.service': ['wipers', 'Wiper · service 22 in', 75, -250, 350, true],
  wheelhouse: ['liners', 'Wheel housings', 90, 0, -100, true],
  innerTrim: ['backing', 'Cabin backing · placeholder', 0, 0, -325],
  backing: ['backing', 'Lower backing · placeholder', 0, 0, -575],
};
for (const [axle, y] of [
  ['front', -150],
  ['rear', 150],
]) {
  const name = axle === 'front' ? 'Front' : 'Rear';
  definitions['wheels.' + axle + '.brakes'] = ['brakes', name + ' rotor study', 345, y, -110, true];
  definitions['wheels.' + axle + '.caliper'] = ['calipers', name + ' caliper · schematic', 505, y, 130, true];
  definitions['wheels.' + axle + '.wheel'] = ['wheels', name + ' wheel', 790, y, -125, true];
  definitions['wheels.' + axle + '.covers'] = ['covers', name + ' wheel nut covers', 955, y, -125, true];
  definitions['wheels.' + axle + '.tire'] = ['tires', name + ' tire', 1220, y, -125, true];
}

export const gpParts = new Map();
for (const [key, [layer, label, x, y, z, paired]] of Object.entries(definitions)) {
  for (const sign of paired ? [1, -1] : [0]) {
    const suffix = sign === 1 ? '.L' : sign === -1 ? '.R' : '';
    const name = label + (sign === 1 ? ' · left' : sign === -1 ? ' · right' : '');
    const blade = layer === 'wipers' ? key.split('.')[1] : null;
    gpParts.set(key + suffix, { layer, name, offset: xyz(x * (sign || 1), y, z), blade });
  }
}

const optional = ['rearview', 'defog'];
const comparison = ['backing', 'liners', 'wireGuide'];
const defaults = (expanded) => new Set(expanded ? [...optional, ...comparison] : optional);
export function gpOptions(table) {
  const cfg =
    table?.packId === grandPrixAssemblyId
      ? systems(table, new Map(gpParts), gpLayers)
      : { parts: gpParts, layers: gpLayers, expanded: false };
  return {
    ...cfg,
    paint: 4,
    spread: 0,
    hidden: defaults(cfg.expanded),
    only: '',
    blade: 'manual',
    wheel: 'polished',
  };
}

export function reassembleGrandPrix(cfg) {
  cfg.only = '';
  cfg.hidden = defaults(cfg.expanded);
  cfg.spread = 0;
}

export function gpVisible(piece, cfg, assembled = false) {
  const part = (cfg.parts || gpParts).get(piece);
  if (!part || (part.blade && part.blade !== cfg.blade)) return false;
  if (assembled) {
    if (cfg.expanded && comparison.includes(part.layer)) return false;
    return !optional.includes(part.layer) || !cfg.hidden.has(part.layer);
  }
  if (cfg.expanded && cfg.only.startsWith('study.')) return inStudy(piece, part, cfg.only.slice(6));
  if (cfg.only) return piece === cfg.only || 'layer.' + part.layer === cfg.only;
  return !cfg.hidden.has(part.layer);
}

function validBounds(table, catalog) {
  const parts = table?.partBounds;
  if (!parts || Object.keys(parts).length !== catalog.size) return false;
  for (const key of catalog.keys()) {
    const b = parts[key];
    if (
      !Array.isArray(b) ||
      b.length !== 6 ||
      !b.every(Number.isFinite) ||
      [0, 1, 2].some((i) => b[i] > b[i + 3]) ||
      [0, 1, 2].filter((i) => b[i] < b[i + 3]).length < 2 ||
      (key.endsWith('.L') && b[0] <= 0) ||
      (key.endsWith('.R') && b[3] >= 0)
    )
      return false;
  }
  return true;
}

const layerNotes = {
  backing: 'Visual placeholder',
  liners: 'Visual placeholder',
  defog: 'Schematic heater grid. Trace count and layout unknown.',
  rearview: 'Manual inside mirror. Service length from 13524917. Shape and pose estimated.',
  calipers: 'Schematic envelope',
  brakes: 'Rotor study with service dimensions and replacement estimates',
  wheels: 'Wheel face study. Offset and spoke depths estimated.',
  covers:
    'GM 10028614. Black, 29 mm deep. Replacement 19 mm hex. Profile and placement estimated. No thread or nut.',
  tires: 'Nominal section and aspect ratio. Sidewall, lettering and deflection estimated.',
  badging: 'Lettering, sizes and locations estimated.',
  wipers: 'Documented blade length. Parked position and arm geometry estimated.',
};
function partStatus(part, key) {
  if (part.note) return part.note;
  if (key === 'mirror.L') return 'Driver side. Flat glass sized from Burco 2668. Housing and pose estimated.';
  if (key === 'mirror.R')
    return 'Passenger side. Convex glass sized from Burco 3573. Radius, housing and pose estimated.';
  if (key.startsWith('taillamp.'))
    return 'Red and clear rear lamp. Reflector shapes and lens colors estimated.';
  return layerNotes[part.layer] || 'Visual exterior study. Shape and placement estimated.';
}

function gpSelection(cfg) {
  if (cfg.only.startsWith('study.')) return gpStudies[cfg.only.slice(6)]?.[0];
  if (cfg.only.startsWith('layer.')) return cfg.layers[cfg.only.slice(6)];
  return cfg.parts.get(cfg.only)?.name;
}

// A photo projection restores the whole car. GLBs keep the selection but
// remove display offsets. Neither inherits the Riviera's axle checks.
export function gpAccuracy(cfg, whole = false, display = false) {
  const selection = !whole && cfg.only;
  const part = selection && cfg.parts.get(selection);
  const layer = part?.layer || (selection && selection.startsWith('layer.') && selection.slice(6));
  const scope =
    (selection && gpSelection(cfg)) || (cfg.expanded ? 'GTP sedan assembly' : 'GTP sedan exterior');
  const shifted = display && !whole && cfg.spread;
  if (shifted)
    return assessment(
      'Display only',
      'Low',
      scope + ' · separated',
      'Components have temporary offsets for inspection.',
      'Reassemble before comparing positions or measuring.'
    );
  const placeholder = layer === 'liners' || layer === 'backing';
  const schematic = ['wireGuide', 'calipers', 'defog', 'plumbing'].includes(layer);
  const basis = part
    ? partStatus(part, selection)
    : layerNotes[layer] ||
      (selection === 'study.glass'
        ? 'Grouped Canadian sedan dimensions and reference photographs guided the glazing and roof.'
        : selection === 'study.front' || selection === 'study.corners'
          ? 'Service dimensions constrain the front rotors. The installed plane and wheel offset remain estimates.'
          : cfg.expanded
            ? 'The US sedan study combines reference dimensions, estimated surfaces and schematic routes.'
            : 'The US sedan exterior uses published dimensions and photo comparisons. Some hidden surfaces are placeholders.');
  return assessment(
    placeholder ? 'Rough' : schematic ? 'Schematic' : 'Estimated',
    'Low',
    scope,
    basis,
    placeholder
      ? 'Visual placeholder only. It does not establish the internal shape or clearance.'
      : 'Dimensions of the complete car cannot establish local shape, mounting positions or physical fit.',
    ['gp', 'gp1997book']
  );
}

// Index the native millimetre samples, including every material on the part.
// Neither the display transform nor the GLB conversion enters these readings.
export function gpExtents(table, cfg) {
  const catalog = cfg.parts || gpParts;
  if (!validBounds(table, catalog)) throw Error('Missing or invalid native measurements for the Grand Prix.');
  const axes = [0, 1, 2];
  const box = (min, max) => ({ min, max, span: axes.map((i) => max[i] - min[i]) });
  const selected = new Map();
  for (const [key, part] of catalog) {
    if (!gpVisible(key, cfg)) continue;
    const b = table.partBounds[key];
    selected.set(key, {
      key,
      name: part.name,
      layer: (cfg.layers || gpLayers)[part.layer],
      status: partStatus(part, key),
      ...(part.sources ? { sources: part.sources } : {}),
      ...box(b.slice(0, 3), b.slice(3)),
      vertices: 0,
      triangles: 0,
    });
  }
  if (!selected.size) return null;
  let vertices = 0,
    triangles = 0;
  for (const row of table.entries) {
    const part = selected.get(row.group.split('|')[2]);
    if (!part) continue;
    part.vertices += row.n;
    // Count the same non-degenerate triangles as the view and GLB. The
    // native index still includes every corner of every donor polygon.
    const count = row.t - (cfg.expanded ? donorZeroArea(row) : 0);
    part.triangles += count;
    vertices += row.n;
    triangles += count;
  }
  const parts = [...selected.values()];
  if (parts.some((p) => !p.triangles || !p.vertices)) throw Error('Incomplete Grand Prix geometry index.');
  const min = axes.map((i) => Math.min(...parts.map((p) => p.min[i])));
  const max = axes.map((i) => Math.max(...parts.map((p) => p.max[i])));
  return {
    application: table.application,
    study: table.packId,
    revision: table.revision,
    tableSha256: table.tableSha256,
    units: 'mm',
    pose: 'Assembled',
    origin: 'Midway between front hubs',
    axes: ['X left', 'Y aft', 'Z up'],
    method: 'Axis-aligned extents of original surface vertices. Holes and empty regions are not measured.',
    status:
      (cfg.expanded ? 'Visual assembly study' : 'Visual exterior study') +
      '. Model readings only. Physical accuracy, fit and tolerances unknown.',
    ...box(min, max),
    vertices,
    triangles,
    parts,
  };
}

export function readGrandPrix(table, bytes, normalBytes) {
  const { expanded, parts } = gpOptions(table);
  const car = table?.application;
  const f = table?.camera;
  const gear = table?.runningGear;
  const keys = new Set(table?.entries?.map((row) => row.group));
  if (
    (!expanded &&
      (table?.packId !== grandPrixId ||
        table.schema !== 1 ||
        table.status !== 'Visual exterior study' ||
        table.assembly !== undefined)) ||
    car?.year !== 1997 ||
    car.origin !== 'US' ||
    car.make !== 'Pontiac' ||
    car.model !== 'Grand Prix' ||
    car.body !== 'Sedan' ||
    car.trim !== 'GTP' ||
    car.engine !== 'L67' ||
    car.option !== 'B4S' ||
    car.transmission !== '4T65-E HD' ||
    car.drive !== 'FWD' ||
    car.wheel !== 'QD1' ||
    car.tire !== '225/60R16' ||
    car.code !== 'W' ||
    table.referenceFrame !== 'gp97-front-hubs-left-aft-up-mm' ||
    f?.front !== 1087 ||
    f.rear !== 3894 ||
    f.radius !== 330.8 ||
    f.l !== 4991 ||
    f.w !== 923 ||
    f.d?.frontTrack !== 1568 ||
    f.d.rearTrack !== 1552 ||
    f.cap?.[0] !== 63.6 ||
    f.cap[1] !== 63.6 ||
    gear?.rotorDiameter !== 278 ||
    gear.frontThickness !== 32.2 ||
    gear.rearThickness !== 11 ||
    gear.wheelCircle !== 115 ||
    gear.replacementCircle !== 118 ||
    gear.estimatedOffset !== 52 ||
    gear.calipers !== 'Schematic' ||
    gear.wheelNutCover?.part !== '10028614' ||
    gear.wheelNutCover.depth !== 29 ||
    gear.wheelNutCover.replacementHex !== 19 ||
    gear.wheelNutCover.position !== 'Estimated' ||
    !Number.isFinite(table.inspection?.length) ||
    table.diagram?.length !== 6 ||
    !allNative(table) ||
    (!expanded && table.entries.some((row) => row.encoding !== 'native-f64-v1' || row.corners !== 3)) ||
    table.normalBytes !== normalBytes?.byteLength ||
    keys.size !== parts.size ||
    !validBounds(table, parts) ||
    [...parts.keys()].some((piece) => !keys.has('gp97|body|' + piece))
  ) {
    throw Error('Missing or mismatched 1997 GTP sedan study. Restore the complete local pack.');
  }
  // Dedicated material cache. The Riviera, hardware and cradle keep their own palettes.
  const store = makeAssetStore();
  const layout = expanded ? assemblyLayout(table, gpParts) : null;
  store.read(table, bytes, new Float64Array(normalBytes), layout);
  const root = new Group();
  root.name = 'US 1997 Grand Prix GTP sedan · ' + table.status.toLowerCase();
  root.position.copy(xyz(0, f.front - f.l / 2, f.radius));
  let wheel;
  for (const group of store.families.values()) {
    const key = group.userData.piece;
    const box = new Box3();
    for (const mesh of group.children) box.union(mesh.geometry.userData.sourceBounds);
    // File XYZ is left/up/forward. Measurements are left/aft/up in the
    // hub frame. Negating the forward axis also exchanges the extrema.
    const { min, max } = box;
    const actual = [min.x, -max.z, min.y, max.x, -min.z, max.y];
    if (actual.some((value, i) => value !== table.partBounds[key][i]))
      throw Error('Native measurements disagree with the ' + parts.get(key).name + ' geometry.');
    root.add(group);
    if (parts.get(key).layer !== 'wheels') continue;
    for (const mesh of group.children) {
      if (mesh.material.name !== 'alloy') continue;
      if (!wheel) {
        const source = mesh.material;
        wheel = source.clone();
        wheel.onBeforeCompile = source.onBeforeCompile;
      }
      mesh.material = wheel;
    }
  }
  if (!wheel) throw Error('Missing QD1 wheel surfaces.');
  function finish(cfg) {
    store.setPaint(cfg.paint, gpPaint);
    wheel.name = gpWheels[cfg.wheel];
    if (!wheel.name) throw Error('Unknown QD1 wheel finish');
    const [rgb, metal, rough] =
      cfg.wheel === 'white'
        ? [[0.87, 0.86, 0.82], 0.17, 0.27]
        : cfg.wheel === 'polished'
          ? table.palette.chrome
          : table.palette.alloy;
    wheel.color.setRGB(...rgb);
    wheel.metalness = metal;
    wheel.roughness = rough;
  }
  return { root, families: store.families, finish, table };
}

export function grandPrixView(study, cfg, floor) {
  const { root, families, finish, table } = study;
  const { parts, layers, expanded } = cfg;
  if (expanded !== (table?.packId === grandPrixAssemblyId))
    throw Error('Mismatched Grand Prix study controls.');
  function position(assembled) {
    if (floor) floor.visible = !assembled && !cfg.spread && !cfg.only && !cfg.hidden.has('tires');
    finish(cfg);
    for (const g of families.values()) {
      const { piece } = g.userData;
      g.visible = gpVisible(piece, cfg, assembled);
      g.position.copy(parts.get(piece).offset).multiplyScalar(assembled ? 0 : cfg.spread / 100);
    }
  }
  const dashboard = cfg.only === 'study.dash' || cfg.only === 'study.cabin';
  const installed = (x, y, z) => [x, y + table.camera.front - table.camera.l / 2, z + table.camera.radius];
  return {
    root,
    families,
    assess: (assembled) => gpAccuracy(cfg, assembled, true),
    interior: dashboard
      ? {
          eye: installed(379, 1340, 745),
          target: installed(178, 717, 450),
          width: 1120,
          height: 744,
        }
      : null,
    // Closer inspection pose only. No change to the column or dash datums.
    instruments: dashboard
      ? {
          eye: installed(379, 1200, 690),
          target: installed(379, 755, 569),
          width: 576,
          height: 266,
        }
      : null,
    focusBounds(view) {
      const key = view === 'hoodDetail' ? 'hood' : view === 'trunkDetail' ? 'decklid' : null;
      if (!key || cfg.spread || cfg.only) return null;
      const panel = families.get('gp97|body|' + key);
      if (!panel?.visible) return null;
      panel.updateWorldMatrix(true, true);
      const bounds = new Box3().setFromObject(panel);
      return bounds.isEmpty() ? null : bounds.expandByScalar((bounds.max.x - bounds.min.x) * 0.09);
    },
    update: () => position(false),
    assembled: () => position(true),
    lock: () =>
      cfg.spread
        ? expanded
          ? 'Reassemble the car before measuring.'
          : 'Reassemble the exterior before measuring.'
        : '',
    caption: () =>
      [
        expanded ? 'Visual assembly study' : 'Visual exterior study',
        gpSelection(cfg),
        !expanded || !cfg.only
          ? cfg.blade === 'service'
            ? '22 in service blades'
            : '20 in manual blades'
          : '',
        !expanded || !cfg.only ? gpWheels[cfg.wheel] : '',
        gpPaint[cfg.paint][0],
        ...optional.filter((key) => !cfg.only && !cfg.hidden.has(key)).map((key) => layers[key]),
        expanded && !cfg.only && comparison.some((key) => !cfg.hidden.has(key))
          ? 'Includes comparison geometry'
          : '',
        !cfg.only &&
        [...cfg.hidden].some((key) => !optional.includes(key) && !(expanded && comparison.includes(key)))
          ? 'Some layers hidden'
          : '',
      ]
        .filter(Boolean)
        .join(' · '),
  };
}

export function exportGrandPrix(groups, cfg, table) {
  return exportSurfaces(
    groups,
    ({ zone, piece }) => {
      if (zone !== 'gp97' || !gpVisible(piece, cfg)) return null;
      const part = cfg.parts.get(piece);
      return {
        name: part.name,
        layer: cfg.layers[part.layer],
        extras: {
          status: partStatus(part, piece),
          nativeBoundsMM: table.partBounds[piece],
          ...(part.sources ? { sources: part.sources } : {}),
        },
      };
    },
    {
      title: '1997 Pontiac Grand Prix GTP sedan · ' + (table.status || 'Visual exterior study'),
      assessment: exportRating(gpAccuracy(cfg)),
      application: table.application,
      study: table.packId,
      revision: table.revision,
      source: table.source,
      origin: 'Midway between front hubs. Road plane Y = -0.3308 m (estimated).',
      status:
        (table.status || 'Visual exterior study') +
        '. Open surfaces. Fit and manufacturing dimensions unverified.',
      precision: cfg.expanded
        ? 'Float64 mm positions converted to float32 metres. Each quad splits on its first diagonal. Zero-area halves in the source engine are skipped.'
        : 'Float64 mm native positions converted to float32 metres. Original triangles.',
      ...(cfg.expanded
        ? {
            sourceFrame: table.assembly.series,
            parent: table.assembly.parent,
            installation:
              'Shared engine placement applied before export. Host routes and clearances unverified.',
          }
        : {}),
      nativeBoundsMM: 'Original min X Y Z then max X Y Z in mm. X left, Y aft, Z up about the front axle.',
      runningGearMM: table.runningGear,
      brakes:
        'Replacement opening circle differs from wheel circle. Caliper positions and casting details are estimates.',
      wheelbaseMM: table.camera.rear - table.camera.front,
      paint: gpPaint[cfg.paint][0] + ' · illustrative',
      wipers: cfg.blade === 'service' ? '22 in service alternative' : '20 in owner manual',
      finish: gpWheels[cfg.wheel] + ' · illustrative',
      omitted: cfg.expanded
        ? 'Torque converter, wheel nuts, thread form and verified mounting or operating clearances.'
        : 'Interior, engine bay, underbody, suspension and mounting interfaces.',
    }
  );
}
