import { availability } from './coach/availability.mjs';
import { yearRanges } from './coach/profiles.mjs';
import { installedEngine, pairId } from './engines/assembly.mjs';

// A search hit or an imported project must never grant a download. Only
// assignments from the bundled fleet can reference the build's package list.
export function assignedPackage(info, car, variant, body) {
  if (car.record || !info.fleet.cars.includes(car) || !car.variants.includes(variant)) return null;
  const assignments = variant.modelDownloads;
  if (!assignments || !Object.hasOwn(assignments, body)) return null;
  const id = assignments[body];
  return id && Object.hasOwn(info.modelDownloads || {}, id) ? id : null;
}

export function desktopPackage(info, id) {
  return id === pairId && info.desktopModel === id;
}

function packageStatus(info, id, item, state) {
  if (!desktopPackage(info, id)) {
    if (!item.url) return 'Included offline';
    if (id === pairId && info.geometry.stock?.packId === id && info.geometry.series?.packId === id)
      return 'Available offline';
    return 'Download ZIP';
  }
  if (state.ready) return 'Installed on this PC';
  if (state.busy) return 'Installing…';
  if (state.error) return 'Check installation';
  return item.url ? 'Available to install' : 'Install from ZIP';
}

// Index metadata only. In particular, browsing does not touch model bytes,
// start a download, construct a scene or activate a shared vehicle assembly.
export function modelIndex(info, rows, state = {}) {
  const models = new Map();
  const packages = new Map();
  for (const row of rows) {
    const { car, variant, opt, body } = row;
    const study = availability(info.fleet.cars, car, variant, opt, info.geometry.review);
    const id = assignedPackage(info, car, variant, body);
    if (id && !packages.has(id)) {
      const item = info.modelDownloads[id];
      const status = packageStatus(info, id, item, state);
      packages.set(id, {
        id,
        item,
        status,
        desktop: desktopPackage(info, id),
        stock: id === pairId,
        rows: [],
      });
    }
    const pack = packages.get(id);
    if (pack) pack.rows.push(row);
    const { detail, grandPrix, cradle, review, placeholder } = study;
    const stock = detail && info.geometry.series?.packId === pairId && installedEngine(car, variant);
    const reference = detail?.shared && !stock;
    const local = !!(detail || grandPrix || cradle || review);
    let label = study.label;
    if (stock) label = 'Stock reconstruction';
    else if (!grandPrix && cradle) label = 'Front cradle only';
    else if (!local && !row.refs.length) label = 'Catalog record';
    else if (placeholder && !pack) label = 'Dimensions · Optional placeholder';
    if (pack && !local) label = pack.status;
    // Sort whole studies and downloadable models ahead of references,
    // component studies and ultimately the rest of the dimensional catalog.
    const priority = reference ? 1 : detail || grandPrix || pack ? 0 : cradle || review ? 2 : 3;
    models.set(row, { ...study, local, pack, priority, label });
  }
  return { models, packages };
}

// Search the exact applications of each package. A trim filter narrows the
// matches without hiding the other applications included in the same ZIP.
export function matchingPackages(packages, rows) {
  const matches = new Set(rows);
  return [...packages.values()].filter((pack) => pack.rows.some((row) => matches.has(row)));
}

function scope(rows, matches) {
  const years = new Set(matches.map((r) => r.car.year));
  const trims = new Set(matches.map((r) => r.variant.trim));
  const selected = new Set(matches);
  const limited = rows.filter((r) => years.has(r.car.year) && !selected.has(r));
  const trimLabel = limited.some((r) => trims.has(r.variant.trim)) ? 'Selected trims' : [...trims].join(', ');
  return [rows.some((r) => !years.has(r.car.year)) ? yearRanges(years) : '', limited.length ? trimLabel : '']
    .filter(Boolean)
    .join(' ');
}

function coverage(rows, models, pack) {
  if (rows.length === 1) return rows[0].variant.trim;
  if (!pack) return rows.length + ' choices';
  const other = rows.filter((r) => models.get(r).pack !== pack);
  const total = rows.length - other.length;
  const count = total + (total === 1 ? ' trim' : ' trims');
  if (!other.length) return count;
  const shared = other.every((r) => models.get(r).detail?.shared && !models.get(r).pack);
  const kind = shared ? 'reference' : 'other choice';
  return count + ' · ' + other.length + ' ' + kind + (other.length === 1 ? '' : 's');
}

// One profile can span more model years than a package supports. Qualify the
// status with the actual year/trim subset, including on unfiltered tiles.
export function groupModels(items, models, active) {
  const groups = new Map();
  for (const row of items) {
    const { car, body, opt } = row;
    const key = car.record ? car : JSON.stringify([car.origin, car.make, car.model, body, opt?.id]);
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(row);
  }
  const priority = (row) => models.get(row).priority;
  return [...groups.values()]
    .map((rows) => {
      const best = rows.reduce((a, b) => (priority(a) <= priority(b) ? a : b));
      const current = rows.find(
        (r) => r.car === active?.car && r.variant === active.variant && r.body === active.body
      );
      const preferred = current && priority(current) === priority(best) ? current : best;
      const { pack, label, grandPrix } = models.get(preferred);
      const matches = rows.filter((r) =>
        pack ? models.get(r).pack === pack : models.get(r).label === label
      );
      const caption = [scope(rows, matches), grandPrix && pack && label, pack?.status || label]
        .filter(Boolean)
        .join(' · ');
      return {
        rows,
        preferred,
        caption,
        coverage: coverage(rows, models, pack),
        years: yearRanges(rows.map((r) => r.car.year)),
      };
    })
    .sort((a, b) => priority(a.preferred) - priority(b.preferred));
}
