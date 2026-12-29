// Shared by the offline editor and the read-only command-line checker.
export const VERSION = 'chassis-atlas-evidence/1';
export const STATUS = ['documented', 'measured', 'derived', 'estimated', 'unknown'];
export const SOURCE = [
  'manufacturer',
  'manual',
  'diagram',
  'photo',
  'field',
  'report',
  'catalog',
  'calculation',
];
export const PURPOSE = ['observation', 'styling', 'clearance', 'interface'];
export const METHOD = ['note', 'sculpt', 'parametric', 'hybrid'];
export const UNIT = ['mm', 'in', 'cm', 'm', 'deg', 'count'];
export const VISUAL = ['diagram', 'photo'];
const LENGTHS = new Map([
  ['mm', 1],
  ['in', 25.4],
  ['cm', 10],
  ['m', 1000],
]);
export function asMM(row) {
  return typeof row.value === 'number' && LENGTHS.has(row.unit)
    ? Math.round(row.value * LENGTHS.get(row.unit) * 1e7) / 1e7
    : null;
}
export function webAddress(value) {
  if (typeof value !== 'string' || value.trim() !== value || value.length > 2048) return false;
  try {
    const u = new URL(value);
    return u.protocol === 'https:' && !!u.hostname && !u.username && !u.password;
  } catch {
    return false;
  }
}
const nameOK = (v) => typeof v === 'string' && /^[a-zA-Z][a-zA-Z0-9_-]{0,63}$/.test(v);
const record = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const filled = (v) => typeof v === 'string' && !!v.trim() && v.length <= 2400;
const keys = (v, list) => Object.keys(v).every((k) => list.split(' ').includes(k));

export function checkRecord(value) {
  const errors = [],
    cautions = [];
  const fail = (m) => errors.push(m),
    note = (m) => cautions.push(m);
  const done = () => ({ errors, cautions });
  if (!record(value) || value.schema !== VERSION) {
    fail('Choose a REVision evidence record (Chassis Atlas schema, version 1).');
    return done();
  }
  const { vehicle: v, part, purpose, method, evidence, dimensions, checks, credit } = value;
  if (
    !keys(
      value,
      'schema vehicle part purpose method datum scope evidence dimensions checks credit limitations'
    )
  )
    fail('Remove unsupported top-level fields.');
  if (
    !record(v) ||
    !keys(v, 'year make model market trim engine transmission') ||
    !Number.isInteger(v.year) ||
    v.year < 1800 ||
    v.year > 2150 ||
    !['make', 'model', 'trim', 'market', 'engine', 'transmission'].every((k) => filled(v[k]))
  )
    fail(
      'Identify year, make, model, market, trim, engine and transmission. Use “unknown” for missing details.'
    );
  if (
    !record(part) ||
    !keys(part, 'name number manufacturer revision side') ||
    !['name', 'number', 'manufacturer', 'side', 'revision'].every((k) => filled(part[k]))
  )
    fail('Identify the part, side, manufacturer, number and revision.');
  if (!PURPOSE.includes(purpose) || !METHOD.includes(method))
    fail('Choose a purpose and construction method.');
  if (!filled(value.scope) || !filled(value.limitations) || !filled(value.datum))
    fail('Describe scope, datums and limitations.');
  if (
    !record(credit) ||
    !keys(credit, 'handle public') ||
    typeof credit.public !== 'boolean' ||
    typeof credit.handle !== 'string' ||
    (credit.public ? !filled(credit.handle) || credit.handle.length > 80 : credit.handle !== '')
  )
    fail('Enter a public handle or leave it empty for anonymous credit.');
  const critical = ['interface', 'clearance'].includes(purpose);
  if (critical && !['parametric', 'hybrid'].includes(method))
    fail('A dimensional claim needs constrained geometry. Submit a note or styling study otherwise.');
  if (
    !Array.isArray(evidence) ||
    !Array.isArray(dimensions) ||
    !Array.isArray(checks) ||
    evidence.length > 100 ||
    dimensions.length > 300 ||
    checks.length > 100
  ) {
    fail('Use arrays with up to 100 sources, 300 dimensions and 100 checks.');
    return done();
  }
  const refs = new Map(),
    seen = new Set();
  for (const a of evidence) {
    if (
      !record(a) ||
      !keys(a, 'id type url locator') ||
      !SOURCE.includes(a.type) ||
      !nameOK(a.id) ||
      refs.has(a.id) ||
      !filled(a.locator)
    ) {
      fail('Each source needs a unique ID, type and locator.');
      continue;
    }
    if (a.url !== '' && !webAddress(a.url))
      fail(a.id + ' needs a safe HTTPS source address or a private evidence ID.');
    if (!a.url && !['field', 'calculation'].includes(a.type) && !/^private:[a-z0-9_-]+\b/i.test(a.locator))
      fail(a.id + ' needs a URL or a locator beginning with private:ID.');
    refs.set(a.id, a.type);
  }
  if (![...refs.values()].some((x) => VISUAL.includes(x))) {
    if (purpose === 'observation') note('Needs an image or technical illustration before modeling.');
    else fail('Add a part photo or technical drawing. A private evidence ID is enough for a local draft.');
  }
  for (const d of dimensions) {
    if (
      !record(d) ||
      !keys(d, 'id feature value unit status sources note critical tolerance uncertainty') ||
      !nameOK(d.id) ||
      seen.has(d.id) ||
      !filled(d.feature) ||
      !UNIT.includes(d.unit) ||
      typeof d.critical !== 'boolean' ||
      !STATUS.includes(d.status) ||
      !Array.isArray(d.sources) ||
      d.sources.length > 100 ||
      !d.sources.every((k) => refs.has(k)) ||
      !filled(d.note)
    ) {
      fail('Check each dimension ID, feature, status, unit, note and evidence link.');
      continue;
    }
    seen.add(d.id);
    if (d.status === 'unknown') {
      if (d.value !== null || 'tolerance' in d || 'uncertainty' in d)
        fail(d.id + ' is unknown. Leave its value blank, without limits.');
    } else {
      if (
        !Number.isFinite(d.value) ||
        Math.abs(d.value) > 1e8 ||
        (d.unit === 'count' && (!Number.isInteger(d.value) || d.value < 0))
      )
        fail(d.id + ' needs a finite value in the stated unit.');
      if (!d.sources.length) fail(d.id + ' needs a source, including the basis for an estimate.');
    }
    if (
      'tolerance' in d &&
      (!Array.isArray(d.tolerance) ||
        d.tolerance.length !== 2 ||
        !d.tolerance.every(Number.isFinite) ||
        d.value < d.tolerance[0] ||
        d.value > d.tolerance[1])
    )
      fail(d.id + ' has inconsistent limits.');
    if ('uncertainty' in d && (!Number.isFinite(d.uncertainty) || d.uncertainty < 0))
      fail(d.id + ' has invalid measurement uncertainty.');
    if (
      d.status === 'documented' &&
      !d.sources.some((k) => ['manufacturer', 'manual', 'diagram', 'catalog'].includes(refs.get(k)))
    )
      fail(d.id + ' needs an explicit dimension source. A photo alone is not a specification.');
    if (d.status === 'measured' && !d.sources.some((k) => refs.get(k) === 'field'))
      fail(d.id + ' needs a field measurement record.');
    if (d.critical && ['unknown', 'estimated', 'derived'].includes(d.status))
      note(d.feature + ' needs additional review before using it for fit.');
  }
  if (
    critical &&
    !dimensions.some(
      (d) => record(d) && d.critical && ['documented', 'measured', 'derived'].includes(d.status)
    )
  )
    fail('Supply a supported critical dimension, or submit an observation.');
  if (!checks.length) (critical ? fail : note)('Add a stock comparison, export check or unresolved test.');
  for (const c of checks) {
    if (
      !record(c) ||
      !keys(c, 'name outcome note') ||
      !filled(c.name) ||
      !filled(c.note) ||
      !['pass', 'fail', 'unresolved'].includes(c.outcome)
    )
      fail('Each check needs a name, result and note.');
    else if (c.outcome !== 'pass') note(c.name + ' remains open.');
  }
  return done();
}
