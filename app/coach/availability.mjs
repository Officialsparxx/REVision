import { dimensionOptions, hasAssembly } from '../vehicles.mjs';
import { detailedBody } from './profiles.mjs';

export const grandPrixId = 'gp97-gtp-sedan-exterior-v1';
export const grandPrixAssemblyId = 'gp97-gtp-sedan-assembly-v1';
export const grandPrixPack = (id) => id === grandPrixId || id === grandPrixAssemblyId;

// Only an explicit local build sets exteriorStudy. The same drawing is used
// for several years and trims, and the cradle also appears on the coupe.
function grandPrixSedan(fleet, car, variant, option) {
  if (
    !grandPrixPack(variant.exteriorStudy) ||
    !fleet.includes(car) ||
    !car.variants.includes(variant) ||
    car.record ||
    car.origin !== 'US' ||
    car.code !== 'W' ||
    car.year !== 1997 ||
    car.make !== 'Pontiac' ||
    car.model !== 'Grand Prix' ||
    variant.trim !== 'GTP' ||
    variant.engine !== 'L67' ||
    variant.transmission !== '4T65-E HD' ||
    option?.body !== 'Sedan' ||
    option.id !== 'gp97' ||
    variant.exterior?.bodies?.Sedan !== option.id ||
    ![variant.exterior.features, option.features].every(
      (f) => f?.spoiler === true && f.type === 'gt' && f.earlySE === false
    )
  )
    return false;
  const wheels = [variant.exterior.wheel, option.wheel];
  const disc = (b, type, thickness) =>
    b?.source === 'G97Disc' &&
    b.unit === 'mm' &&
    b.type === type &&
    b.diameter === 278 &&
    b.thickness === thickness;
  if (
    !wheels.every(
      (w) =>
        w?.code === '225/60R16' &&
        w.pcd === 115 &&
        w.spokes === 5 &&
        w.cover === false &&
        disc(w.brakes?.front, 'vented', 32.2) &&
        disc(w.brakes?.rear, 'disc', 11)
    )
  )
    return false;
  const primary = dimensionOptions(car, variant).filter(
    (r) => r.source === 'gp' && r.unit === 'cm' && (!r.body || r.body === option.body)
  );
  if (primary.length !== 1) return false;
  const d = primary[0].dims;
  return (
    d?.length === 4991 &&
    d.width === 1845 &&
    d.height === 1390 &&
    d.wheelbase === 2807 &&
    d.frontTrack === 1568 &&
    d.rearTrack === 1552
  );
}

// A local exterior review names one catalog application. Even cars with the
// same profile and tire need their own review before a study can be shared.
export function reviewTarget(fleet, table) {
  if (!table?.target) return null;
  const t = table.target;
  const matches = [];
  for (const car of fleet) {
    if (
      car.record ||
      car.make !== t.make ||
      car.model !== t.model ||
      car.year !== t.year ||
      car.origin !== t.origin
    )
      continue;
    for (const variant of car.variants) {
      if (
        variant.trim === t.trim &&
        variant.engine === t.engine &&
        variant.transmission === t.transmission &&
        variant.body === t.body &&
        variant.exterior?.bodies?.[t.body] === t.profile &&
        variant.exterior?.wheel?.code === t.tire
      )
        matches.push({ car, variant });
    }
  }
  if (matches.length !== 1) return null;
  const match = matches[0];
  return match.variant.asset || match.variant.exteriorStudy ? null : match;
}

// The library and Garage must agree on the best supported geometry. A swap
// host is not, by itself, evidence that a complete vehicle is available.
export function availability(fleet, car, variant, option, table = null) {
  const detail = detailedBody(fleet, car, variant, option);
  const cradle = variant.asset === 'w97' && hasAssembly(car, variant);
  const grandPrix = grandPrixSedan(fleet, car, variant, option);
  if (
    table?.target &&
    !grandPrix &&
    !detail &&
    !cradle &&
    option?.id === table.target.profile &&
    option.body === table.target.body
  ) {
    const target = reviewTarget(fleet, table);
    if (target?.car === car && target.variant === variant)
      return { detail, grandPrix, cradle, review: table, placeholder: false, label: 'Exterior study' };
  }
  const placeholder = !!option && !detail && !grandPrix;
  const label = grandPrix
    ? variant.exteriorStudy === grandPrixAssemblyId
      ? 'Visual assembly study'
      : 'Visual exterior study'
    : detail
      ? detail.shared
        ? '1997 exterior reference'
        : 'Detailed reconstruction'
      : cradle
        ? 'Front cradle study'
        : 'Dimensions only';
  return { detail, grandPrix, cradle, placeholder, label };
}

// A placeholder can only be requested explicitly for this selection. A new
// selection, a missing rig or a failed load must never trigger one implicitly.
export function garageMode({ detail, grandPrix, review, cradle, placeholder }, request) {
  if (request === 'dimensions') return 'dimensions';
  if (request === 'frame' && cradle) return 'frame';
  if (detail || grandPrix || review) return request === 'study' ? 'study' : 'model';
  if (request === 'placeholder' && placeholder) return 'placeholder';
  return cradle ? 'frame' : 'dimensions';
}
