// One installed coordinate frame. Only the supported host can request the
// vehicle-specific runs. Other cars can open a separate reference study.
import { checkDriveline, transmissionLabel } from './driveline.mjs';

export const pairId = 'riviera-1997-series-ii-r1';
export const cutId = 'riviera-1997-cut-r1';
export const engines = { L67: 'Supercharged', L36: 'Naturally aspirated' };
export const systems = {
  induction: 'Intake and air metering',
  drive: 'Belts and accessories',
  fuel: 'Fuel',
  ignition: 'Ignition',
  controls: 'Wiring and sensors',
  vacuum: 'Vacuum and EVAP',
  cooling: 'Cooling and heater',
  exhaust: 'Exhaust and EGR',
  longblock: 'Block and heads',
  inside: 'Internal parts',
  gearbox: 'Transaxle',
  vehicle: 'Vehicle connections',
};

export const engineLayers = {
  engine: 'Engine assembly',
  cover: 'Engine cover',
  transmission: 'Transaxle',
  axles: 'Front CV axles',
  mounts: 'Powertrain mounts',
  intakeHost: 'Air intake',
  vacuumHost: 'Vehicle vacuum',
  fuelHoses: 'Fuel hoses',
  radiatorHoses: 'Coolant hoses',
  heater: 'Heater lines',
  stack: 'Radiator stack',
  coolFans: 'Cooling fans',
  atPlumbing: 'Transmission cooling',
  baySystems: 'Other bay hardware',
  wiringHost: 'Vehicle wiring',
  steeringLines: 'Power steering lines',
};

const triple = (v) => Array.isArray(v) && v.length === 3 && v.every(Number.isFinite);
const coincide = (a, b) => triple(a) && triple(b) && a.every((x, i) => Math.abs(x - b[i]) < 0.002);

function checkRoutes({ components, ports, routes }) {
  for (const [id, point] of Object.entries(ports)) {
    if (
      !triple(point.xyz) ||
      !point.name ||
      !['connection', 'junction', 'boundary'].includes(point.kind) ||
      (point.kind === 'boundary' ? point.part : !Object.hasOwn(components, point.part))
    )
      throw Error('Unknown connection at ' + id);
  }
  for (const [id, r] of Object.entries(routes)) {
    if (
      components[id]?.scope !== 'route' ||
      r.ends?.length !== 2 ||
      r.ends[0] === r.ends[1] ||
      !Number.isFinite(r.lengthMM) ||
      r.lengthMM <= 0 ||
      !Number.isFinite(r.odMM) ||
      r.odMM <= 0
    )
      throw Error('Invalid run at ' + id);
    for (const path of [r.nodes, r.curve]) {
      if (
        !Array.isArray(path) ||
        path.length < 2 ||
        !path.every(triple) ||
        !coincide(ports[r.ends[0]]?.xyz, path[0]) ||
        !coincide(ports[r.ends[1]]?.xyz, path.at(-1))
      )
        throw Error('Disconnected run at ' + id);
    }
  }
}

export function validateSeries({ stock, series }) {
  const external = stock?.requires;
  if (!external?.length && !series && stock?.packId !== pairId) return;
  if (
    stock?.packId !== pairId ||
    !Array.isArray(external) ||
    external.length !== 1 ||
    external[0] !== 'series' ||
    series?.packId !== pairId ||
    series.schema !== 1 ||
    series.referenceFrame !== 'riviera-1997-xyz-mm'
  )
    throw Error('Restore the matching 1997 body and Series II engine.');
  if (stock.entries.some((e) => /\|(engine|cover)$/.test(e.group)))
    throw Error('Conflicting engine assemblies.');
  const { components, routes, sources } = series;
  const groups = new Set(series.entries.map((e) => e.group));
  const parts = Object.entries(components);
  if (!parts.length || groups.size !== parts.length) throw Error('Incomplete Series II geometry.');
  for (const [id, p] of parts) {
    if (
      !groups.has(['s2.' + p.engine, p.use, id].join('|')) ||
      !['both', 'L67', 'L36'].includes(p.engine) ||
      !['engine', 'host', 'transmission'].includes(p.use) ||
      (p.use === 'transmission' && !series.transmissions && p.engine !== 'L67') ||
      (p.only && (p.engine !== 'L67' || !/^pulley(38|34|28)$/.test(p.only))) ||
      !Object.hasOwn(systems, p.system) ||
      !Object.hasOwn(engineLayers, p.layer) ||
      !triple(p.offset) ||
      !p.summary ||
      !p.name ||
      (p.scope === 'route') !== Object.hasOwn(routes, id) ||
      !Array.isArray(p.refs) ||
      !p.refs.length ||
      p.refs.some((k) => !/^https:\/\//.test(sources[k]?.url))
    )
      throw Error('Review the component record for ' + id);
  }
  checkDriveline(stock, series);
  checkRoutes(series);
  for (const engine of Object.keys(engines)) {
    for (const pulley of engine === 'L67' ? ['38', '34', '28'] : ['38']) {
      const { ids } = selectPower(series, engine, { pulley, host: true, transmission: true, cover: true });
      for (const id of ids) {
        for (const k of routes[id]?.ends || []) {
          const owner = series.ports[k].part;
          if (owner && !ids.has(owner)) throw Error('Wrong engine for ' + id + ' at ' + k);
        }
      }
    }
  }
}

export function selectPower(
  meta,
  engine,
  { pulley = '38', host = false, transmission = false, cover = false } = {}
) {
  if (!Object.hasOwn(engines, engine)) throw Error('Select a Series II engine.');
  if (!['38', '34', '28'].includes(pulley) || (engine === 'L36' && pulley !== '38'))
    throw Error('Unknown pulley selection.');
  const withDrive = !!transmission && (meta.transmissions ? !!meta.transmissions[engine] : engine === 'L67');
  const ids = new Set();
  for (const [id, p] of Object.entries(meta.components)) {
    if (p.engine !== 'both' && p.engine !== engine) continue;
    if (p.only && p.only !== 'pulley' + pulley) continue;
    if (p.use !== 'engine' && !(p.use === 'host' && host) && !(p.use === 'transmission' && withDrive))
      continue;
    if (p.layer === 'cover' && !cover) continue;
    ids.add(id);
  }
  return { meta, engine, pulley, host, transmission: withDrive, cover, ids };
}

export function installedEngine(car, variant) {
  if (
    car?.record ||
    car?.year !== 1997 ||
    car.make !== 'Buick' ||
    car.model !== 'Riviera' ||
    car.origin !== 'US' ||
    !car.variants?.includes(variant) ||
    variant.body !== 'Coupe'
  )
    return null;
  if (variant.engine === 'L67' && variant.trim === 'Supercharged' && variant.transmission === '4T65-E HD')
    return 'L67';
  if (variant.engine === 'L36' && variant.trim === 'Base' && variant.transmission === '4T65-E') return 'L36';
  return null;
}

export function configureBody(cfg, geometry, car, variant, detail) {
  const meta = geometry.series;
  const engine = detail && installedEngine(car, variant);
  cfg.groups = detail && geometry.stock?.groups;
  // The carrier belongs to the stock nose. A shared body can use it even
  // when the selected application has no installed engine. Keep an opt-out
  // on redraw. The vehicle picker clears it for a new selection.
  const riviera =
    detail &&
    car?.make === 'Buick' &&
    car.model === 'Riviera' &&
    !car.record &&
    car.origin === 'US' &&
    car.year >= 1995 &&
    car.year <= 1999 &&
    car.variants?.includes(variant) &&
    variant.body === 'Coupe' &&
    variant.exterior?.bodies?.Coupe === 'rv95';
  if (riviera && geometry.stock?.frontPlate === 'riviera-script-1') cfg.frontPlate ??= true;
  else delete cfg.frontPlate;
  // A standalone Cut package has no dependency on the combined local kits.
  const { cut } = geometry;
  if (
    cut &&
    (geometry.mod || cut.packId !== cutId || cut.basePackId !== pairId || geometry.stock?.packId !== pairId)
  )
    throw Error('Use the separate Cut study with its matching 1997 stock package.');
  cfg.cutStudy = Boolean(cut && engine);
  if (cut && (!cfg.cutStudy || cfg.style === 'wide')) cfg.style = 'stock';
  cfg.power =
    engine && meta?.components
      ? selectPower(meta, engine, { host: true, transmission: true, cover: true })
      : null;
}

export function bodyResources(cfg) {
  const kit = cfg.style === 'stock' ? [] : [cfg.cutStudy ? 'cut' : 'mod'];
  return ['stock', ...kit, ...(cfg.power ? ['series'] : [])];
}

export function bodyStyles(cfg, geometry) {
  const styles = [['stock', 'Stock']];
  if (geometry.mod || cfg.cutStudy) styles.push(['cut', 'Cut']);
  if (geometry.mod) styles.push(['wide', 'GT Wide']);
  return styles;
}

export function partInfo(power, id, layer) {
  const { components, routes, ports, sources } = power.meta;
  const p = components[id],
    r = routes[id];
  const extras = {
    part: id,
    engine: p.engine,
    system: p.system,
    installation: p.use,
    scope: p.scope,
    note: p.summary,
    references: p.refs.map((k) => sources[k].url),
  };
  if (r)
    extras.run = {
      role: r.role,
      connectionEvidence: r.evidence,
      centerlineMM: r.lengthMM,
      modeledODMM: r.odMM,
      ends: r.ends.map((k) => ports[k].name),
      geometry: 'Estimated. Do not use for cut lengths.',
    };
  if (p.use === 'transmission' && power.meta.transmissions) {
    extras.application = power.meta.transmissions[power.engine].rpo;
    if (p.cad) extras.cadReferences = p.cad;
    if (p.proxy) extras.proxy = true;
  }
  const system = p.system === 'gearbox' ? transmissionLabel(power) : systems[p.system];
  return { layer: layer || system, name: p.name, extras };
}
