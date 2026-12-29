import { engines, systems, selectPower } from './assembly.mjs';
import { transmissionInfo, transmissionLabel, transmissionFilters, drivelineLinks } from './driveline.mjs';

export const initialStudy = (engine = 'L67') => ({
  engine,
  bay: false,
  cover: false,
  pulley: '38',
  system: 'all',
  part: '',
  focus: 'context',
  spread: 0,
  labels: true,
});
export function changeEngine(state, engine) {
  if (!Object.hasOwn(engines, engine)) throw Error('Unknown Series II selection.');
  if (state.engine !== engine) {
    state.engine = engine;
    state.pulley = '38';
    state.part = '';
    state.focus = 'context';
  }
}

// Follow explicit endpoint ownership and shared junctions, never proximity or
// guessed electrical pinouts. Omit off-engine connections on the bare engine.
export function adjacent(power, id) {
  const { routes, ports } = power.meta;
  const joins = new Set(routes[id]?.ends || []);
  const result = new Set();
  for (const key of joins) result.add(ports[key].part);
  for (const other of power.ids) {
    if (routes[other]?.ends.some((k) => ports[k].part === id || joins.has(k))) result.add(other);
  }
  for (const [a, b] of drivelineLinks(power)) {
    if (a === id) result.add(b);
    if (b === id) result.add(a);
  }
  result.delete(id);
  return [...result].filter((k) => power.ids.has(k));
}

export function inspect(meta, state) {
  const power = selectPower(meta, state.engine, {
    host: state.bay,
    transmission: state.bay,
    cover: state.cover,
    pulley: state.pulley,
  });
  return inspectPower(power, state);
}

export function inspectPower(power, state) {
  const { ids } = power,
    { components, routes } = power.meta;
  const filters = [
    ['all', 'All systems', () => true],
    ...(power.filters || []),
    ...Object.entries(systems).map(([key, name]) =>
      key === 'gearbox'
        ? [key, transmissionLabel(power) || name, (id) => components[id].use === 'transmission']
        : [key, name, (id) => components[id].system === key]
    ),
    ...transmissionFilters(power),
    ['runs', 'All routed lines', (id) => !!routes[id]],
    ['harness', 'Electrical runs', (id) => ['signal', 'loom', 'lead'].includes(routes[id]?.role)],
    ['fluids', 'Hoses and tubes', (id) => ['hose', 'tube'].includes(routes[id]?.role)],
    ['steeringLines', 'Power steering', (id) => components[id].layer === 'steeringLines'],
  ];
  const bySystem = new Map();
  for (const [key, label, filter] of filters) {
    const matches = [...ids].filter(filter);
    if (matches.length) bySystem.set(key, { label, ids: matches });
  }
  if (!bySystem.has(state.system)) state.system = 'all';
  const { ids: pool, label } = bySystem.get(state.system);
  if (!pool.includes(state.part)) {
    state.part = '';
    state.focus = 'context';
  }
  const neighbors = state.part ? adjacent(power, state.part) : [];
  if (!neighbors.length && state.focus === 'linked') state.focus = 'solo';
  const visible = new Set(
    state.focus === 'solo' ? [state.part] : state.focus === 'linked' ? [state.part, ...neighbors] : pool
  );
  const routesShown = [...visible].filter((id) => routes[id]).length;
  return { power, bySystem, visible, neighbors, label, pool, routesShown };
}

export function findParts(meta, pool, input = '') {
  const tokens = input.toLowerCase().trim().split(/\s+/);
  const matches = pool.filter((id) => {
    const p = meta.components[id],
      run = meta.routes[id];
    const text = [
      p.name,
      id,
      systems[p.system],
      ...(p.use === 'transmission' ? [meta.transmissions?.[p.engine]?.rpo, p.housing, ...(p.cad || [])] : []),
      run?.role,
      ...(run?.ends || []).map((k) => meta.ports[k].name),
      p.summary,
      ...p.refs.map((k) => meta.sources[k].label),
    ]
      .join(' ')
      .toLowerCase();
    return tokens.every((token) => text.includes(token));
  });
  return matches.sort((a, b) =>
    meta.components[a].name.localeCompare(meta.components[b].name, 'en', { numeric: true })
  );
}

// An inspectable reference set, with the evidence about each claim kept beside it.
export function referenceFile(power, visible) {
  const { meta, engine, pulley, host } = power;
  const components = {},
    ports = {},
    routes = {},
    sources = {};
  for (const id of visible) {
    if (!power.ids.has(id)) throw Error('Part outside the selected assembly.');
    const p = (components[id] = meta.components[id]);
    for (const k of p.refs) sources[k] = meta.sources[k];
    if (meta.routes[id]) {
      const r = (routes[id] = meta.routes[id]);
      for (const key of r.ends) ports[key] = meta.ports[key];
    }
  }
  const drive = transmissionInfo(power);
  const relations = drivelineLinks(power).filter(([a, b]) => components[a] || components[b]);
  if (drive?.source) sources[drive.source] = meta.sources[drive.source];
  return {
    format: 'revision-series-reference/1',
    ...(drive ? { transmission: drive, relatedParts: relations } : {}),
    model: meta.packId,
    engine,
    host: host ? '1997 Buick Riviera' : 'Engine only',
    pulley: engine === 'L67' ? meta.checks.pulley[pulley].inches : null,
    frame: meta.referenceFrame,
    origin: meta.origin,
    axes: 'Millimetres, X left, Y aft, Z up. Assembled.',
    limits:
      'Estimated surfaces, ports and bends. Route lengths exclude any unmodeled continuation. Owners may be outside this selection. Display offsets are for separation only.',
    components,
    ports,
    routes,
    sources,
  };
}
