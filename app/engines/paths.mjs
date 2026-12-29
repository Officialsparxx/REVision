// A route draft is always relative to the exact sampled stock curve. Pin the
// terminal pairs and the two samples around every branch so a change in one
// span cannot drag a connector or an adjacent harness away from its owner.
export const routeFormat = 'revision-series-route/1';
const finite = (x, min, max) => Number.isFinite(x) && x >= min && x <= max;
const distance = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
const same = (a, b) => Array.isArray(a) && a.length === b.length && b.every((v, i) => a[i] === v);
const exact = (obj, keys) =>
  obj &&
  typeof obj === 'object' &&
  !Array.isArray(obj) &&
  Object.keys(obj).length === keys.length &&
  keys.every((k) => Object.hasOwn(obj, k));
export const totalMM = (curve) => curve.reduce((sum, p, i) => (i ? sum + distance(p, curve[i - 1]) : 0), 0);

export function guide(meta, id) {
  if (!Object.hasOwn(meta.routes, id)) throw Error('Choose a modeled run.');
  const run = meta.routes[id];
  const { curve } = run,
    n = curve.length;
  const arc = [0];
  for (let i = 1; i < n; i++) arc.push(arc[i - 1] + distance(curve[i - 1], curve[i]));
  const fixed = new Set([0, 1, n - 2, n - 1]);
  for (const point of Object.values(meta.ports)) {
    if (point.part !== id) continue;
    let nearest = 0;
    for (let i = 1; i < n; i++)
      if (distance(curve[i], point.xyz) < distance(curve[nearest], point.xyz)) nearest = i;
    for (let i = Math.max(0, nearest - 2); i <= Math.min(n - 1, nearest + 2); i++) fixed.add(i);
  }
  const allowed = curve.map((_, i) => i).filter((i) => !fixed.has(i));
  return { id, run, curve, arc, fixed, allowed };
}

export function newDraft(scope, engine, route) {
  const { packId: model, referenceFrame: frame } = scope;
  const { run } = route;
  if (!route.allowed.length) throw Error('This short run has no free handles.');
  return {
    format: routeFormat,
    model,
    frame,
    engine,
    id: route.id,
    source: { odMM: run.odMM, ends: [...run.ends], curve: run.curve.map((p) => [...p]) },
    odMM: run.odMM,
    changes: [],
  };
}

export function validateDraft(data, meta, engine, guide) {
  const { run, id, allowed, curve } = guide;
  if (
    !exact(data, ['format', 'model', 'frame', 'engine', 'id', 'source', 'odMM', 'changes']) ||
    data.format !== routeFormat ||
    data.model !== meta.packId ||
    data.frame !== meta.referenceFrame ||
    data.engine !== engine ||
    data.id !== id ||
    !['both', engine].includes(meta.components[id].engine)
  )
    throw Error('Choose a route file from this engine and part.');
  const src = data.source;
  if (
    !exact(src, ['odMM', 'ends', 'curve']) ||
    src.odMM !== run.odMM ||
    !same(src.ends, run.ends) ||
    !Array.isArray(src.curve) ||
    src.curve.length !== curve.length ||
    !curve.every((p, i) => same(src.curve[i], p))
  )
    throw Error('This file uses a different reference curve. The current run was kept.');
  if (!finite(data.odMM, 0.5, 180) || !Array.isArray(data.changes) || data.changes.length > 64)
    throw Error('Enter an outside diameter from 0.5 to 180 mm and at most 64 control points.');
  const used = new Set();
  for (const entry of data.changes) {
    if (
      !exact(entry, ['index', 'deltaMM']) ||
      !allowed.includes(entry.index) ||
      used.has(entry.index) ||
      !Array.isArray(entry.deltaMM) ||
      entry.deltaMM.length !== 3 ||
      !entry.deltaMM.every((d) => finite(d, -500, 500))
    )
      throw Error(
        'Keep endpoints and junctions fixed. Use unique free samples with XYZ offsets within ±500 mm.'
      );
    used.add(entry.index);
  }
  deform(guide, data.changes);
  return data;
}

// Use original arc distance for interpolation. Zero slope at each handle
// preserves the original tangent of the reference on either side of a pin.
export function deform(route, changes) {
  const { curve, arc, fixed } = route;
  const offsets = new Map([...fixed].map((i) => [i, [0, 0, 0]]));
  for (const { index, deltaMM } of changes) offsets.set(index, deltaMM);
  const controls = [...offsets.keys()].sort((a, b) => a - b);
  let segment = 1;
  const result = curve.map((p, i) => {
    if (fixed.has(i)) return [...p];
    if (offsets.has(i)) return p.map((x, j) => x + offsets.get(i)[j]);
    while (i > controls[segment]) segment++;
    const a = controls[segment - 1],
      b = controls[segment];
    const t = (arc[i] - arc[a]) / (arc[b] - arc[a]),
      s = t * t * (3 - 2 * t);
    return p.map((x, j) => x + (1 - s) * offsets.get(a)[j] + s * offsets.get(b)[j]);
  });
  for (let i = 1; i < result.length; i++) {
    if (!(distance(result[i - 1], result[i]) > 0.001)) throw Error('Two points coincide. Reduce the offset.');
  }
  return result;
}

export function editDraft(source, index, deltaMM, odMM) {
  const changes = source.changes.filter((c) => c.index !== index);
  if (deltaMM.some((x) => x !== 0)) changes.push({ index, deltaMM });
  changes.sort((a, b) => a.index - b.index);
  return { ...source, odMM, changes };
}
