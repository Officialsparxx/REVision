// The rating describes a particular view, never the amount of mesh detail.
// The same short labels travel with captures and the assembled exports.
export function assessment(accuracy, confidence, scope, basis, limits, sources = [], checks = []) {
  return { accuracy, confidence, scope, basis, limits, sources, checks };
}

export const unrated = assessment(
  'Unknown',
  'Unrated',
  'No accuracy assessment',
  'This view has no applicable measurement record.',
  'Check the source and dimensions before relying on this geometry.'
);

export const placeholderAccuracy = assessment(
  'Rough',
  'Low',
  'Emergency placeholder',
  'The selected dimensions and vehicle profile guide the proportions. Panel shapes and component positions are estimated.',
  'Use this shape for orientation only. A dimension in the source table does not verify the surrounding surface or fit.'
);
export const conceptAccuracy = assessment(
  'Concept',
  'Low',
  'Powertrain comparison',
  'The model combines reference parts and estimated placements to compare alternatives.',
  'Mounts, belt alignment, clearances and compatibility remain unverified.'
);

const views = {
  exterior: placeholderAccuracy,
  'grand-prix': assessment(
    'Estimated',
    'Low',
    'Grand Prix front cradle',
    'This provisional study covers the front cradle, steering and nearby reference points.',
    'The rest of the vehicle is absent. Mount positions and installed clearances need physical checks.'
  ),
  combinations: conceptAccuracy,
  layout: assessment(
    'Local',
    'Unrated',
    'Local parts layout',
    'The layout uses your origins, offsets and selected parts.',
    'Individual part checks do not validate assembly positions, mating surfaces or clearance.'
  ),
  bench: assessment(
    'Estimated',
    'Low',
    'Swap Bench',
    'This study compares reference geometry and estimated installation positions.',
    'Treat gaps and intersections as observations about the model. Physical fit is unresolved.'
  ),
};
export function viewAccuracy(id) {
  return Object.hasOwn(views, id) ? views[id] : unrated;
}
export function summary({ accuracy, confidence }) {
  return 'Accuracy · ' + accuracy + '    /    Confidence · ' + confidence;
}
export function exportRating({ accuracy, confidence, scope, limits }) {
  return { accuracy, confidence, scope, limits };
}

export function diagramAccuracy(ref, derived) {
  const published = !!ref?.source;
  return assessment(
    'Diagram',
    published ? 'Moderate' : 'Unrated',
    'Dimension lines only',
    published
      ? 'The lines use the selected table, ' + ref.label + '. Check its units and measuring points.'
      : 'The lines use dimensions entered in this local project. Their source has not been checked.',
    (derived ? 'Front overhang is derived from a separate survey. ' : '') +
      'Spacing between unconnected guides is illustrative. There is no body surface to verify.',
    published ? [ref.source] : []
  );
}

export function hardwareAccuracy(part, cad, mode) {
  if (mode !== 'single')
    return assessment(
      'Illustrative',
      'Low',
      'Fastener stack',
      'Nominal sizes guide the arrangement. The washer and nut use illustrative positions.',
      'Thread engagement, clamping and the mating parts have not been checked.'
    );
  if (
    cad?.valid !== true ||
    cad.solids !== 1 ||
    !Number.isFinite(cad.maxErrorMm) ||
    cad.maxErrorMm < 0 ||
    cad.maxErrorMm > 0.0001
  )
    return unrated;
  if (part.kind === 'wheelNut' || part.kind === 'wheelStud')
    return assessment(
      'Partial',
      'Low',
      'Wheel hardware reference',
      'Selected catalog dimensions constrain the solid. The exported STEP matches the design recipe.',
      part.kind === 'wheelNut'
        ? 'The seat and outer profile include assumptions. Wheel seating and torque remain unverified.'
        : 'Published shoulder and knurl values conflict. Press fit is unresolved.'
    );
  if (!['screw', 'nut', 'washer'].includes(part.kind)) return unrated;
  return assessment(
    'CAD envelope',
    'High',
    'Nominal dimensions only',
    'The STEP solid passed reimport and the checked dimensions match the design recipe within 0.0001 mm.',
    'This numerical check covers the CAD envelope. The displayed mesh simplifies details. Manufacturing tolerances and physical fit need separate checks.'
  );
}

export const routeAccuracy = assessment(
  'Local',
  'Unrated',
  'Edited route',
  'This route uses local control points. The original reference may also be visible.',
  'Bend radius, connections and clearance need independent checks.'
);
export function engineAccuracy({ power, visible }, design = false) {
  if (design) return routeAccuracy;
  if (power.comparison) return conceptAccuracy;
  const routed = visible.size && [...visible].every((id) => power.meta.routes?.[id]);
  return assessment(
    'Estimated',
    'Low',
    routed ? 'Hose or wiring route' : 'Series II components',
    routed
      ? 'The displayed path connects reference endpoints using estimated bends.'
      : 'Part references and selected dimensions guide the reconstruction. Component surfaces and installed positions are estimated.',
    'Check physical parts before using these positions for mounts, routing or clearance.'
  );
}

// Measure the original position buffers, ignoring all live group transforms.
// X is left, Z is forward, and the position attribute is in metres.
function tireCenter(families, corner) {
  const group = families.get('stock.rolling|' + corner + '|other');
  const tire = group?.children.find((mesh) => mesh.material?.name === 'tire');
  const p = tire?.geometry?.getAttribute('position');
  if (!p?.count) return null;
  let left = -Infinity,
    right = Infinity,
    front = -Infinity,
    back = Infinity;
  for (let i = 0; i < p.count; ++i) {
    const x = p.getX(i),
      z = p.getZ(i);
    left = Math.max(left, x);
    right = Math.min(right, x);
    front = Math.max(front, z);
    back = Math.min(back, z);
  }
  if (!(left > right && front > back) || ![left, right, front, back].every(Number.isFinite)) return null;
  return { x: (left + right) * 500, z: (front + back) * 500 };
}

// Keep the original published precision. Two sides of the wheelbase must
// both agree. Compare only the 1997 Riviera's own inch tables.
export function rivieraScale(families, car) {
  if (
    car?.year !== 1997 ||
    car.make !== 'Buick' ||
    car.model !== 'Riviera' ||
    car.origin !== 'US' ||
    car.record
  )
    return null;
  const tables = ['rp', 'rv97sales'].map(
    (source) => car.dimensionSets?.find((t) => t.source === source && t.unit === 'in')?.values
  );
  const corners = ['FL', 'FR', 'RL', 'RR'].map((k) => tireCenter(families, k));
  if (tables.some((t) => !t) || corners.some((c) => !c)) return null;
  const [fl, fr, rl, rr] = corners,
    [manual, sales] = tables;
  const checks = [
    ['Wheelbase', 'wheelbase', fl.z - rl.z, fr.z - rr.z],
    ['Front track', 'frontTrack', fl.x - fr.x],
    ['Rear track', 'rearTrack', rl.x - rr.x],
  ].map(([name, key, ...lengths]) => {
    const model = lengths.map((mm) => (mm / 25.4).toFixed(1));
    const reference = manual[key];
    if (!Number.isFinite(reference) || reference !== sales[key]) return null;
    const match = model.every((n) => Number(n) === reference);
    return {
      name,
      match,
      reading: [...new Set(model)].join(' / ') + ' in',
      target: reference.toFixed(1) + ' in',
    };
  });
  if (checks.includes(null)) return null;
  return { checks, heights: [manual.height, sales.height], matched: checks.every((c) => c.match) };
}

const surfaces = new Set([
  'nose',
  'tail',
  'grille',
  'lenses',
  'hood',
  'lid',
  'shell',
  'trim',
  'rolling',
  'fenders',
  'doors',
  'quarters',
  'mirrors',
  'glass',
  'glassSide',
  'rearLamp',
  'fuelDoor',
]);
export function bodyAccuracy(cfg, shared, layers, scale, localParts = false) {
  if (cfg.style !== 'stock')
    return assessment(
      'Concept',
      'Low',
      'Modified body',
      'This design changes the stock exterior. Stock dimensions apply only to the unchanged reference.',
      'The added surfaces and their attachment points remain unverified.'
    );
  const visible = Object.keys(layers).filter((id) => !cfg.hidden.has(id));
  if (!visible.length) return unrated;
  if (localParts && visible.length === 1 && visible[0] === 'inside')
    return assessment(
      'Local',
      'Unrated',
      'Cabin with local parts',
      'This view includes parts from your own files. The stock parts around them follow photographs.',
      'Size, placement, attachment, clearance and function of the local parts are unverified.'
    );
  if (localParts) {
    const result = bodyAccuracy(cfg, shared, layers, scale);
    return { ...result, limits: result.limits + ' Local cabin parts have no rating.' };
  }
  if (visible.length === 1 && visible[0] === 'inside')
    return assessment(
      'Visual study',
      'Low',
      'Cabin and controls',
      'Photographs guide the appearance and layout. Control readings are illustrative.',
      'Physical dimensions, equipment differences and mounting points need direct checks.'
    );
  if (!visible.some((id) => surfaces.has(id)))
    return assessment(
      'Estimated',
      'Low',
      visible.length === 1 ? layers[visible[0]] : 'Internal assemblies',
      'This selection uses reconstructed parts and estimated positions.',
      'Exterior dimensions do not verify hidden features, mounting points or clearance.'
    );
  if (shared && !scale)
    return assessment(
      'Reference',
      'Low',
      'Shared 1997 Riviera exterior',
      'The selected application shares the reference dimensions. The displayed body comes from the 1997 Supercharged study.',
      'Year and trim details, equipment and mounting points require separate checks.'
    );
  const part = visible.length === 1;
  const result = assessment(
    'Estimated',
    'Moderate',
    part ? layers[visible[0]] : '1997 Riviera exterior',
    (shared ? 'The Base uses the 1997 Supercharged exterior as a reference. ' : '') +
      'Published dimensions and photographs guide the exterior proportions. The panel contours are visual estimates.',
    'Panel error has not been measured across the body. Confidence is low for hidden parts, mounting points and clearance.',
    ['rp', 'rv97sales', 'rv97rear']
  );
  if (!scale || !visible.includes('rolling') || part) return result;
  result.checks = scale.checks;
  result.heights = scale.heights;
  if (scale.matched) result.accuracy = 'Scale checked';
  else {
    result.accuracy = 'Mismatch';
    result.confidence = 'Low';
    result.basis =
      'At least one dimension in the loaded geometry differs from the published value. Check the model revision.';
  }
  return result;
}
