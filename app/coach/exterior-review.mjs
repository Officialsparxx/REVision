// One static native exterior, opened only by a dedicated local review build.
// File and GLB origins are the front hub midpoint. Only the studio and the
// photo projection use the centered road frame.
import { Box3, Vector3 } from 'three';
import { paintOptions } from '../library.mjs';
import { exportSurfaces } from './detail-export.mjs';
import { assessment, exportRating, unrated } from '../accuracy.mjs';

export function reviewConfig() {
  return { paint: 0, hidden: new Set(), spread: 0, isolated: null };
}

export function reviewAccuracy(table, cfg, assembled = false) {
  const record = table.assessment;
  if (!record) return unrated;
  const layers = Object.keys(table.layers);
  const visible = layers.filter((id) => assembled || !cfg.hidden.has(id));
  if (!visible.length) return unrated;
  const layer = visible.length === 1 ? visible[0] : null;
  const selection = visible.length < layers.length;
  const suffix = table.cabinViews ? ' layers' : ' exterior layers';
  const scope = selection ? visible.length + ' of ' + layers.length + suffix : record.scope;
  return assessment(
    selection ? 'Estimated' : record.accuracy,
    record.confidence,
    layer ? table.layers[layer] : scope,
    layer ? table.layerNotes?.[layer] || record.basis : record.basis,
    layer
      ? 'The shown shape and placement are estimates. Physical fit and clearances remain unverified.'
      : record.limits,
    [table.reference.source, ...table.sources.map(([, key]) => key)]
  );
}

export function finishes(table) {
  if (table.swatches) return table.swatches;
  return [[...table.paint, ...table.palette['review.pearl'].slice(0, 3)], ...paintOptions];
}

export function reviewFrame(table) {
  const {
    nominalMM: d,
    derivedMM: { frontOverhang: front },
    estimatedMM: { hubHeight: radius, capFace },
  } = table;
  return {
    d,
    l: d.length,
    w: d.width / 2,
    front,
    rear: front + d.wheelbase,
    radius,
    cap: [capFace, capFace],
  };
}

export function isolateReview(cfg, table, part) {
  if (part !== 'all' && !Object.hasOwn(table.layers, part)) throw Error('Unknown exterior layer.');
  cfg.isolated = part === 'all' ? null : part;
  cfg.spread = 0;
  cfg.hidden.clear();
  if (cfg.isolated) for (const key of Object.keys(table.layers)) if (key !== part) cfg.hidden.add(key);
}

// Select by component ownership before applying visibility. Assembled photo
// comparisons and isolated exports must never include a sibling's parts.
function selectedGroups(groups, table, lib = null) {
  const rows = new Map();
  let count = 0, faces = 0;
  for (const row of table.entries) {
    const key = table.equipment?.[row.slot];
    if (table.equipment && key !== row.choice && !Object.hasOwn(row.finishes || {}, key)) continue;
    if (!rows.has(row.group)) rows.set(row.group, []);
    rows.get(row.group).push(row.finishes?.[key] || row.mat);
    count++;
    faces += row.t;
  }
  const result = [];
  for (const group of groups) {
    if (group.userData.zone !== 'review' || !rows.has(group.name)) continue;
    const finishes = rows.get(group.name);
    if (group.children.length !== finishes.length) throw Error('Incomplete exterior component.');
    if (lib && table.equipment)
      group.children.forEach((mesh, i) => {
        mesh.material = lib.material(finishes[i]);
      });
    rows.delete(group.name);
    result.push(group);
  }
  if (rows.size || !count || (table.equipment && (table.selectedRows !== count || table.selectedFaces !== faces)))
    throw Error('The selected exterior did not load completely.');
  return result;
}

export function reviewModel(lib, cfg, table) {
  const frame = reviewFrame(table);
  const center = new Vector3(0, frame.radius, frame.l / 2 - frame.front);
  const options = finishes(table);
  const all = [...lib.families.values()].filter((g) => g.userData.zone === 'review');
  if (all.reduce((n, g) => n + g.children.length, 0) !== table.entries.length)
    throw Error('The exterior study did not load completely.');
  const groups = selectedGroups(all, table, lib);
  for (const group of all) group.visible = false;
  const position = (assembled) => {
    const spread = assembled ? 0 : cfg.spread / 100;
    lib.setPaint(cfg.paint, options, ['review.pearl']);
    lib.floor.visible = !spread && (assembled || !cfg.hidden.size);
    for (const group of groups) {
      const { motion: name, piece } = group.userData;
      group.visible = assembled || !cfg.hidden.has(piece);
      const [x, y, z] = table.separation[piece];
      group.position
        .set(name.endsWith('.R') ? -x : x, y, z)
        .multiplyScalar(spread)
        .add(center)
        .multiplyScalar(0.001);
    }
  };
  return {
    poses: table.cabinViews,
    reviewLabel: table.studyLabel,
    assembled: () => position(true),
    assess: (assembled) => reviewAccuracy(table, cfg, assembled),
    update: () => position(false),
    lock: () => (cfg.spread ? (table.cabinViews ? 'Reassemble the car to measure.' : 'Reassemble the exterior to measure.') : ''),
    caption: () =>
      [
        table.studyLabel || 'Exterior study',
        cfg.isolated
          ? table.layers[cfg.isolated]
          : cfg.hidden.size
            ? cfg.hidden.size + ' hidden layer(s)'
            : '',
        cfg.spread ? 'Separated ' + cfg.spread + '%' : '',
      ]
        .filter(Boolean)
        .join(' / '),
    focusBounds(view) {
      const layer = view === 'hoodDetail' ? 'hood' : view === 'trunkDetail' ? 'deck' : null;
      if (!layer || cfg.spread || cfg.hidden.has(layer)) return null;
      const box = new Box3();
      for (const g of groups) if (g.userData.piece === layer) box.expandByObject(g);
      return box.isEmpty() ? null : box.expandByScalar(0.14);
    },
  };
}

export function exportReview(groups, cfg, table) {
  const rating = reviewAccuracy(table, cfg);
  return exportSurfaces(
    table.equipment ? selectedGroups(groups, table) : groups,
    ({ zone, motion, piece }) =>
      zone === 'review' && !cfg.hidden.has(piece)
        ? { name: motion, layer: table.layers[piece], extras: { part: motion } }
        : null,
    {
      title: table.vehicle + ' · ' + (table.studyLabel || 'Exterior study'),
      revision: table.revision,
      assessment: { ...exportRating(rating), basis: rating.basis },
      origin: table.origin,
      scope: table.scope,
      limitations: table.limitations,
      evidence: table.evidence,
      nominalMM: table.nominalMM,
      ...(table.equipment ? { application: table.target, equipment: table.equipment,
          configuration: table.configuration, layerNotes: table.layerNotes } : {}),
    }
  );
}
