import { cadSource, newLayer } from './layout-core.mjs';
export function applies(key, hub) {
  const h = hub.application;
  return (
    key[8] === 'catalog' &&
    key[0] === String(h.year) &&
    key[1] === h.make &&
    key[2] === h.model &&
    key[7] === h.market
  );
}
const previousNote =
  'Bolt circle from 513121 listings. Nut is a partial replacement envelope. Axial location, phase and wheel seating are illustrative.';
export function wheelNote(hub) {
  return (
    '513121 front reference covers ' +
    hub.studCount +
    ' × ' +
    hub.pitchCircle +
    ' mm. Nut, axial location, phase and wheel seating are illustrative.'
  );
}
export function wheelScope(layer, key, hub) {
  if (!applies(key, hub) || layer?.source.id !== hub.part) return '';
  if (matches(layer, key, hub))
    return 'Projected catalog circles only. Cone position and seating depth remain unknown.';
  return (
    'Custom placement. The 513121 reference only covers ' +
    hub.studCount +
    ' × ' +
    hub.pitchCircle +
    ' mm. This layout differs from it.'
  );
}
export function guardNote(layer, key, hub) {
  // Migrate only the original automatic note. Never rewrite a contributor's wording.
  if (applies(key, hub) && layer.source.id === hub.part && layer.note === previousNote)
    return { ...layer, note: wheelNote(hub) };
  return layer;
}
export function wheelLayer(catalog, hub) {
  const part = catalog.find((p) => p.id === hub.part);
  if (!part) throw Error('The reference wheel nut is absent from this hardware library.');
  return {
    ...newLayer(cadSource(part), 'Front wheel nuts'),
    count: hub.studCount,
    pcd: hub.pitchCircle,
    note: wheelNote(hub),
  };
}
export function matches(layer, key, hub) {
  return (
    applies(key, hub) &&
    layer?.source.kind === 'catalog' &&
    layer.source.id === hub.part &&
    layer.count === hub.studCount &&
    layer.pcd === hub.pitchCircle
  );
}
