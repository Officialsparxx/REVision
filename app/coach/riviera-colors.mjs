// US bucket-seat upholstery. The 1996 chart names the colors without
// numeric trim codes. Digital swatches are estimates, not dye formulas.
export const bucketLeathers = [
  ['174', 'Light Gray', '#b7babd'],
  ['304', 'Adriatic Blue', '#455d79'],
  ['374', 'Jadestone', '#68877e'],
  ['514', 'Bordeaux Red', '#843946'],
  ['564', 'Taupe', '#ae9780'],
];
const early = [
  ['124', 'Graphite', '#666970'],
  bucketLeathers[1],
  bucketLeathers[2],
  ['554', 'Platinum Beige', '#c4b099'],
  ['794', 'Dark Ruby Red', '#702936'],
];
const second = [
  ['gray96', 'Gray', '#a2a3a5'],
  ['blue96', 'Blue', '#465d79'],
  ['jade96', 'Jadestone', '#68877e'],
  ['taupe96', 'Taupe', '#ae9780'],
  ['ruby96', 'Dark Ruby Red', '#702936'],
];
const late = [
  bucketLeathers[0],
  ['274', 'Medium Blue', '#546c8e'],
  ['424', 'Light Autumn Green', '#879583'],
  ...bucketLeathers.slice(3),
];
// The general chart and photos use different names for gray. Avoid
// assigning a trim code to the special edition without a build record.
const arrow = [['arrowGray', 'Silver Arrow gray', '#a5a6a7'], ...late];

export function leathersFor(cfg) {
  if (cfg.silverArrow) return arrow;
  switch (cfg.finishYear) {
    case 1995:
      return early;
    case 1996:
      return second;
    case 1998:
    case 1999:
      return late;
    default:
      return bucketLeathers;
  }
}

export function isSilverArrow(car, variant) {
  return (
    !car.record &&
    car.origin === 'US' &&
    car.make === 'Buick' &&
    car.model === 'Riviera' &&
    car.year === 1999 &&
    car.variants.includes(variant) &&
    variant.trim === 'Silver Arrow' &&
    variant.body === 'Coupe' &&
    variant.engine === 'L67' &&
    variant.exterior?.bodies?.Coupe === 'rv95'
  );
}
