import { exportSurfaces } from '../coach/detail-export.mjs';
import { partInfo } from './assembly.mjs';
import { conceptAccuracy, exportRating } from '../accuracy.mjs';

const limits =
  'Standalone visual concept. Series II reference surfaces and estimated interfaces. No vehicle installation, machining, belt selection, operating limits or physical fit verified.';

function selected(power, id) {
  if (!power.comparison || !power.ids.has(id)) throw Error('Part outside the chosen 3800 build.');
  return power.meta.components[id];
}

export function buildGLB(groups, { power, visible }) {
  const seen = new Set();
  const glb = exportSurfaces(
    groups,
    ({ zone, piece }) => {
      if (!zone.startsWith('s2.') || !visible.has(piece)) return null;
      const rec = selected(power, piece);
      if (seen.has(piece)) throw Error('Duplicated 3800 part · ' + piece);
      seen.add(piece);
      const p = partInfo(power, piece);
      p.pose = power.poses[piece];
      p.extras.installation = 'Standalone concept';
      p.extras.referenceOnly = rec.scope === 'proxy';
      p.extras.evidence = rec.evidence;
      if (rec.scope === 'proxy') p.name += ' · proxy';
      return p;
    },
    {
      title: '3800 concept · ' + power.comparison.title,
      assessment: exportRating(conceptAccuracy),
      scope: limits,
      comparison: power.comparison,
      build: power.recipe,
      references: power.refs.map((k) => power.meta.sources[k].url),
      origin: power.meta.origin,
      assembly: power.meta.packId,
    }
  );
  if (seen.size !== visible.size) throw Error('The visible 3800 selection is incomplete.');
  return glb;
}

// Positions are kept in the same master frame as the associated parts.
// Include only selected parts and their evidence, never local paths.
export function buildReference(library, { power, visible }) {
  const { meta } = power;
  const components = {},
    sources = {},
    ports = {},
    routes = {},
    solids = {},
    poses = {};
  const sourceKeys = new Set(power.refs);
  for (const id of visible) {
    const p = (components[id] = selected(power, id));
    for (const k of p.refs) sourceKeys.add(k);
    if (power.poses[id]) poses[id] = power.poses[id];
    for (const item of p.cad || []) solids[item.id] = library.study.solids[item.id];
    if (meta.routes[id]) {
      routes[id] = meta.routes[id];
      for (const k of routes[id].ends) ports[k] = meta.ports[k];
    }
  }
  for (const k of sourceKeys) sources[k] = meta.sources[k];
  return {
    format: 'revision-3800-reference/1',
    scope: limits,
    build: power.recipe,
    comparison: power.comparison,
    referenceFrame: meta.referenceFrame,
    origin: meta.origin,
    axes: 'Source coordinates in mm, X left, Y aft, Z up. CAD axes are local basis vectors in the master frame. Component offsets specify exploded display only.',
    assembly:
      'Use [X,Z,-Y] / 1000 for glTF metres, rotate by the optional XYZW quaternion and then add translation. Omitted poses mean identity.',
    evidence:
      'Nominals and estimates are separate. Unlisted tolerances, measurement uncertainty and model errors are unknown. Solid axes, radii and faces describe the concepts only.',
    poses,
    components,
    solids,
    ports,
    routes,
    sources,
  };
}
