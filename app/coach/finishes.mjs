import { Color } from 'three';
import { paintOptions } from '../library.mjs';
import { bucketLeathers, isSilverArrow, leathersFor } from './riviera-colors.mjs';

// US 1997 Riviera, Buick's Color Compatibility table and the Riviera Owners
// Association bucket-seat codes. The digital finishes are visual estimates.
const all = bucketLeathers.map(([code]) => code);
const colors = [
  ['16', 'Bright White', '#f2f1ec', 0.12, 0.27, all],
  ['78', 'Bright White Diamond Tri-Coat', '#e8dfca', 0.4, 0.23, all],
  ['17', 'Silvermist Metallic', '#b6bcbe', 0.7, 0.26, all],
  ['50', 'Sandstone Beige Metallic', '#bfaa8b', 0.56, 0.26, all],
  ['47', 'Medium Autumn Green Metallic', '#526756', 0.59, 0.25, ['174', '564']],
  ['34', 'Light Jadestone Metallic', '#9db7ad', 0.6, 0.27, ['174', '374']],
  ['43', 'Majestic Teal Pearl', '#14565a', 0.48, 0.23, ['174', '374', '564']],
  ['36', 'Light Adriatic Blue Metallic', '#8da8bd', 0.62, 0.26, ['304', '174']],
  ['30', 'Adriatic Blue Pearl', '#1e385e', 0.48, 0.23, ['304', '174', '564']],
  ['51', 'Bordeaux Red Pearl', '#692030', 0.47, 0.24, ['174', '564', '514']],
  ['53', 'Santa Fe Red Pearl', '#a52e3e', 0.46, 0.23, ['174', '564']],
  ['41', 'Black', '#16171b', 0.1, 0.22, all],
];
// Reuse estimates for the same named paint. Use the year's label where
// finish terminology changed. Only 1997 has a verified full pairing table.
const otherPaints = [
  ['03', 'Platinum Gray Metallic', '#858688'],
  ['12', 'Sterling Silver Metallic', '#c9cbd0', 0.78, 0.21],
  ['14', 'Light Windsor Gray Metallic', '#9c9b9a'],
  ['18', 'Dark Jadestone Metallic', '#365453'],
  ['27', 'Twilight Blue Metallic', '#63758a'],
  ['28', 'Midnight Blue Pearl', '#182a49'],
  ['38', 'Emerald Green Pearl', '#174a3c'],
  ['60', 'Gold Firemist', '#c5ac82'],
  ['61', 'Slate Green Pearl', '#4a5c55'],
  ['72', 'Ruby Red Metallic', '#792333'],
  ['76', 'Dark Bronze Mist Metallic', '#705548'],
  ['77', 'Dark Cherry Metallic', '#512433'],
  ['83', 'Platinum Beige Metallic', '#c3b59e'],
  ['89', 'Dark Platinum Beige Metallic', '#8e7b6b'],
  ['91', 'Smokey Amethyst Metallic', '#75667b'],
];
const paintByCode = new Map([...colors, ...otherPaints].map((row) => [row[0], row]));
function options(rows) {
  return rows.map(([code, name, css, metal = 0.6, rough = 0.26, trims]) => ({
    option: [code + ' · ' + name, css, new Color(css).toArray(), metal, rough],
    trims,
  }));
}
function chart(codes, labels = {}) {
  return options(
    codes.split(' ').map((code) => {
      const [, name, css, metal, rough] = paintByCode.get(code);
      return [code, labels[code] ?? name, css, metal, rough];
    })
  );
}
const metallicWhite = { 78: 'Bright White Diamond Metallic' };
const years = {
  1995: chart('16 14 18 30 34 36 41 72 77 83 89 91', { 30: 'Adriatic Blue Metallic' }),
  1996: chart('16 03 30 34 36 41 43 47 50 72 77 78', {
    ...metallicWhite,
    30: 'Adriatic Blue Metallic',
    43: 'Majestic Teal Metallic',
  }),
  1997: options(colors),
  1998: chart('16 17 78 50 83 43 28 27 41 51 53 38 61', { ...metallicWhite, 17: 'Silver Mist Metallic' }),
  // The late availability listed for 55 is after the end of production.
  1999: chart('16 28 38 41 51 53 60 76 78 83', metallicWhite),
};
const edition = [...chart('12'), ...years[1999]];
const paletteFor = (cfg) => (cfg.silverArrow ? edition : (years[cfg.finishYear] ?? years[1997]));

export function paintChoices(defaultOptions, cfg = {}) {
  return defaultOptions.concat(paletteFor(cfg).map(({ option }) => option));
}

export function trimsFor(cfg) {
  return [
    ['gray', 'Gray sample'],
    ['burgundy', 'Burgundy sample'],
    ...leathersFor(cfg).map(([code, name, css]) => [
      code,
      /^\d+$/.test(code) ? code + ' · ' + name : name,
      css,
    ]),
  ];
}
export const trimChoices = trimsFor({});

export function listedLeathers(paint, cfg = {}) {
  const color = paletteFor(cfg)[paint - paintOptions.length];
  return color?.trims && bucketLeathers.filter(([code]) => color.trims.includes(code));
}

export function resetColors(cfg) {
  if (!cfg.finishYear || cfg.finishYear === 1997) {
    cfg.paint = 3;
    delete cfg.cabinTrim;
  } else {
    cfg.paint = paintOptions.length;
    cfg.cabinTrim = leathersFor(cfg)[0][0];
  }
}

export function selectFinishes(cfg, car, variant) {
  const arrow = isSilverArrow(car, variant);
  const year =
    !car.record &&
    car.make === 'Buick' &&
    car.model === 'Riviera' &&
    car.origin === 'US' &&
    variant.exterior?.bodies?.Coupe === 'rv95'
      ? car.year
      : undefined;
  const reset = cfg.finishYear !== year || !!cfg.silverArrow !== arrow;
  cfg.finishYear = year;
  cfg.silverArrow = arrow;
  if (reset) resetColors(cfg);
}

export function finishInfo(cfg) {
  const index = cfg.paint ?? 3;
  const trim = cfg.cabinTrim === 'gray' ? undefined : cfg.cabinTrim;
  if (index === 3 && !trim && !cfg.silverArrow) return null;

  const paint = paletteFor(cfg)[index - paintOptions.length];
  const leather = leathersFor(cfg).some(([code]) => code === trim);
  const year = cfg.finishYear ?? 1997;
  let pairing = 'Viewer sample';
  if (cfg.silverArrow)
    pairing =
      index === paintOptions.length && trim === 'arrowGray'
        ? 'Silver Arrow reference colors'
        : 'Custom Silver Arrow colors';
  else if (paint && leather)
    pairing = !paint.trims
      ? year + ' colors · pairing unverified'
      : paint.trims.includes(trim)
        ? '1997 brochure pairing'
        : 'Custom pairing';
  else if (paint) pairing = year + ' paint preview';
  else if (leather) pairing = year + ' leather preview';
  return {
    paint: paint ? paint.option[0] : paintOptions[index][0],
    trim: trimsFor(cfg).find(([id]) => id === trim)?.[1] ?? '',
    pairing,
  };
}
