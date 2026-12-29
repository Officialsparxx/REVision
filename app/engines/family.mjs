// Catalog scope, never a fitment or geometry lookup. RPO L67 spans two generations.
export const families = {
  LN3: { title: 'LN3 · 3800', years: [1988, 1991], detail: 'Early naturally aspirated engine' },
  L27: { title: 'L27 · Series I', years: [1991, 1995], detail: 'Naturally aspirated' },
  earlyL67: {
    title: 'L67 · Series I',
    years: [1992, 1995],
    detail: 'Eaton M62 · check early or late version',
  },
  L36: { title: 'L36 · Series II', years: [1995, 2005], detail: 'Naturally aspirated · composite upper' },
  L67: { title: 'L67 · Series II', years: [1996, 2005], detail: 'Eaton M90 · Gen III' },
  L26: { title: 'L26 · Series III', years: [2004, 2009], detail: 'Naturally aspirated · aluminum upper' },
  L32: { title: 'L32 · Series III', years: [2004, 2007], detail: 'Eaton M90 · Gen V' },
};

export function familyKey(car, variant) {
  if (car?.record || car?.origin !== 'US' || !Number.isInteger(car.year) || !car.variants?.includes(variant))
    return null;
  const id = variant.engine === 'L67' && car.year < 1996 ? 'earlyL67' : variant.engine;
  if (!Object.hasOwn(families, id)) return null;
  const [start, end] = families[id].years;
  return car.year >= start && car.year <= end ? id : null;
}

// Explicit US W-body cross-check. The GT badge changes engines in 2006.
const gtps = { GTP: 'L32', 'GTP · Comp G': 'L32' };
const grandPrix = {
  2004: { GT1: 'L26', GT2: 'L26', ...gtps },
  2005: { Base: 'L26', GT: 'L26', ...gtps },
  2006: { Base: 'L26', GT: 'L32' },
  2007: { Base: 'L26', GT: 'L32' },
  2008: { Base: 'L26' },
};
export function donorRecord(car, variant) {
  const key = familyKey(car, variant);
  if (
    !key ||
    car.make !== 'Pontiac' ||
    car.model !== 'Grand Prix' ||
    car.code !== 'W' ||
    variant.body !== 'Sedan' ||
    grandPrix[car.year]?.[variant.trim] !== key ||
    variant.transmission !== (key === 'L32' ? '4T65-E HD' : '4T65-E')
  )
    return null;
  return {
    id: car.year + '-' + variant.trim.replaceAll(' · ', '-').replaceAll(' ', '-'),
    year: car.year,
    engine: key,
    trim: variant.trim,
    title: car.year + ' Grand Prix ' + variant.trim,
  };
}
export function donorChoices(cars) {
  return cars.flatMap((car) => car.variants.map((variant) => donorRecord(car, variant))).filter(Boolean);
}

export function familyIndex(cars) {
  const groups = new Map(Object.keys(families).map((k) => [k, []]));
  for (const car of cars) {
    for (const variant of car.variants) {
      const key = familyKey(car, variant);
      if (key) groups.get(key).push({ car, variant });
    }
  }
  return groups;
}
