import { BufferGeometry, Float32BufferAttribute, Group, Points, PointsMaterial } from 'three';

// Review data is optional. It describes one set of sampled open surfaces, not
// a geometric tolerance, penetration depth or physical compatibility verdict.
function requireReview(ok) {
  if (!ok) throw Error('Rail surface check does not match the selected 3800 model.');
}
const triple = (v) => Array.isArray(v) && v.length === 3 && v.every(Number.isFinite);
const signature = (keys, get) => JSON.stringify(keys.map((key) => [key, ...get(key)]));

// Match by actual parts and assembled poses. A rail can be raised independently
// of the case. A change in controls alone can leave both surfaces unchanged.
export function railIndex(study, series) {
  if (!Object.hasOwn(study, 'railReview')) return null;
  const review = study.railReview;
  requireReview(
    review?.schema === 1 &&
      review.series === study.seriesTableSha256 &&
      review.geometry === study.geometrySha256 &&
      typeof review.method === 'string' &&
      review.method &&
      typeof review.scope === 'string' &&
      review.scope &&
      Array.isArray(review.cases) &&
      review.cases.length
  );
  const rows = new Map(),
    members = new Set();
  for (const { offsets, checked, crossings } of review.cases) {
    const keys = Object.keys(offsets).sort();
    requireReview(
      keys.length >= 2 &&
        Number.isSafeInteger(checked) &&
        checked > 0 &&
        Array.isArray(crossings) &&
        crossings.length <= checked
    );
    for (const key of keys) {
      const part = study.components[key] ?? series.components[key];
      requireReview(part?.use === 'engine' && triple(offsets[key]));
      members.add(key);
    }
    const pairs = new Set();
    for (const { rail, casting, sites, upper } of crossings) {
      const pair = rail + '/' + casting;
      requireReview(
        rail !== casting &&
          keys.includes(rail) &&
          keys.includes(casting) &&
          !pairs.has(pair) &&
          typeof upper === 'boolean' &&
          Array.isArray(sites) &&
          sites.length &&
          sites.every((s) => triple(s) && s.every((x) => Number.isInteger(x) && Math.abs(x) < 32768))
      );
      pairs.add(pair);
    }
    const key = signature(keys, (k) => offsets[k]);
    requireReview(!rows.has(key));
    rows.set(key, {
      parts: new Set(keys),
      crossings,
      evidence: {
        scope: review.scope,
        method: review.method,
        checkedPairs: checked,
        crossings: crossings.map(({ rail, casting, upper }) => ({ rail, casting, upper })),
      },
    });
  }
  const keys = [...members].sort();
  return (ids, poses) => {
    const selected = keys.filter((k) => ids.has(k));
    const key = signature(selected, (k) => {
      requireReview(!poses[k]?.rotation);
      return poses[k]?.translation || [0, 0, 0];
    });
    const row = rows.get(key);
    requireReview(row);
    return row;
  };
}

export function railCaption(check, separated) {
  if (!check.crossings.length) return 'No crossings sampled · clearance unknown';
  return separated
    ? 'Reassemble to see sampled crossings'
    : 'Cyan dots mark crossings, including hidden ones';
}

// Display only. The marks never join the part library, picker, ruler or GLB.
// A dark outline keeps the dots visible on the castings in either theme.
export function railMarkers(check, visible) {
  const coords = [];
  for (const { rail, casting, sites } of check.crossings) {
    if (!visible.has(rail) || !visible.has(casting)) continue;
    for (const [x, y, z] of sites) coords.push(x / 10000, z / 10000, -y / 10000);
  }
  if (!coords.length) return null;
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute(coords, 3));
  const group = new Group();
  group.userData.omitBounds = true;
  for (const [color, size] of [
    [0x053442, 7],
    [0x33edff, 4],
  ]) {
    const material = new PointsMaterial({
      color,
      size,
      sizeAttenuation: false,
      depthTest: false,
      depthWrite: false,
      toneMapped: false,
      transparent: true,
    });
    const dots = new Points(geometry, material);
    dots.userData.unpickable = true;
    dots.renderOrder = 60 + group.children.length;
    group.add(dots);
  }
  return {
    group,
    dispose() {
      geometry.dispose();
      for (const child of group.children) child.material.dispose();
    },
  };
}
