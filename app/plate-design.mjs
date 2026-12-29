// Local design dimensions, never inferred from the selected vehicle or hub.
// The lower face is on Z=0, centered on XY. Positive angles run from +X to +Y.
export const plateFormat = 'revision-plate/1';
const keys = [
  'format',
  'kind',
  'units',
  'shape',
  'width',
  'depth',
  'thickness',
  'bore',
  'holes',
  'pcd',
  'holeDiameter',
  'phase',
];
const positive = (mm) => Number.isFinite(mm) && mm >= 0.01 && mm <= 10000;
const radians = (a) => (a * Math.PI) / 180;

export function holesOf(part) {
  const cuts = part.bore ? [{ x: 0, y: 0, diameter: part.bore }] : [];
  for (let i = 0; i < part.holes; i++) {
    const a = radians(part.phase + (360 * i) / part.holes);
    cuts.push({
      x: (part.pcd * Math.cos(a)) / 2,
      y: (part.pcd * Math.sin(a)) / 2,
      diameter: part.holeDiameter,
    });
  }
  return cuts;
}

// Limit the chord error on circular display edges. Multiples of four include
// the coordinate extrema. These are rendering limits, not part tolerances.
export function segments(diameter) {
  return Math.max(96, 4 * Math.ceil(Math.PI / (4 * Math.acos(1 - 0.01 / diameter))));
}

export function validatePlate(part) {
  if (
    !part ||
    Object.keys(part).length !== keys.length ||
    !keys.every((k) => Object.hasOwn(part, k)) ||
    part.format !== plateFormat ||
    part.kind !== 'plate' ||
    part.units !== 'mm' ||
    !['round', 'rectangle'].includes(part.shape)
  ) {
    throw Error('Choose a REVision plate design JSON in millimetres.');
  }
  const { shape, width, depth, thickness, bore, holes, pcd, holeDiameter, phase } = part;
  const round = shape === 'round';
  if (
    ![width, depth, thickness].every(positive) ||
    (round && depth !== width) ||
    (bore !== 0 && !positive(bore))
  ) {
    throw Error('Use dimensions from 0.01 to 10,000 mm. Leave the center bore blank for a solid center.');
  }
  if (!Number.isInteger(holes) || holes < 0 || holes > 32) throw Error('Choose 0 to 32 pattern holes.');
  if (
    holes
      ? !positive(pcd) || !positive(holeDiameter) || !Number.isFinite(phase) || Math.abs(phase) > 360
      : pcd !== 0 || holeDiameter !== 0 || phase !== 0
  ) {
    throw Error('Check the hole diameter, pitch circle and starting angle. Use zeroes without a pattern.');
  }
  const cuts = holesOf(part);
  // Keep tessellated cuts distinct even when the outside edge is a chord.
  for (const [i, hole] of cuts.entries()) {
    const { x, y, diameter } = hole;
    const edge = round
      ? width / 2 - Math.hypot(x, y)
      : Math.min(width / 2 - Math.abs(x), depth / 2 - Math.abs(y));
    if (edge - diameter / 2 < 0.01) throw Error('Keep each hole at least 0.01 mm inside the outer edge.');
    for (let j = 0; j < i; j++) {
      const other = cuts[j];
      if (Math.hypot(x - other.x, y - other.y) - (diameter + other.diameter) / 2 < 0.01) {
        throw Error('Keep at least 0.01 mm between cut edges, including the center bore.');
      }
    }
  }
  const area = round ? Math.PI * (width / 2) ** 2 : width * depth;
  const remaining = cuts.reduce((a, cut) => a - Math.PI * (cut.diameter / 2) ** 2, area);
  const n = cuts.reduce((count, cut) => count + segments(cut.diameter), round ? segments(width) : 4);
  // Both caps and one quad per edge for each closed contour.
  return { cuts, volume: remaining * thickness, triangles: 4 * (n + cuts.length - 1) };
}
