import { hasAssembly } from '../vehicles.mjs';
import { detailedBody } from './profiles.mjs';

// The library and Garage must agree on the best supported geometry. A swap
// host is not, by itself, evidence that a complete vehicle is available.
export function availability(fleet, car, variant, option) {
  const detail = detailedBody(fleet, car, variant, option);
  const cradle = variant.asset === 'w97' && hasAssembly(car, variant);
  const placeholder = !!option && !detail;
  const label = detail
    ? detail.shared
      ? '1997 exterior reference'
      : 'Detailed reconstruction'
    : cradle
      ? 'Front cradle study'
      : 'Dimensions only';
  return { detail, cradle, placeholder, label };
}

// A placeholder can only be requested explicitly for this selection. A new
// selection, a missing rig or a failed load must never trigger one implicitly.
export function garageMode({ detail, cradle, placeholder }, request) {
  if (request === 'dimensions') return 'dimensions';
  if (detail) return request === 'study' ? 'study' : 'model';
  if (request === 'placeholder' && placeholder) return 'placeholder';
  return cradle ? 'frame' : 'dimensions';
}
