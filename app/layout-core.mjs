import { limitMm, maxTriangles, scales } from './stl.mjs';
import { validatePlate } from './plate-design.mjs';

export const layoutFormat = 'revision-parts/1';
const designFormat = 'revision-parts/2';
export const maxLayers = 20;
export const maxCopies = 32;
export const maxVisibleFaces = 1_200_000;
const vec = () => [0, 0, 0];
const text = (v, n) =>
  typeof v === 'string' && v.length <= n && !/[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]/u.test(v);
const bounded = (x, limit) => Number.isFinite(x) && Math.abs(x) <= limit;
function assert(flag, reason) {
  if (!flag) throw Error(reason);
}
function exact(obj, keys, name) {
  assert(
    obj &&
      typeof obj === 'object' &&
      !Array.isArray(obj) &&
      Object.keys(obj).length === keys.length &&
      keys.every((k) => Object.hasOwn(obj, k)),
    'Unexpected ' + name + ' fields. Use a REVision parts layout JSON.'
  );
}
function triple(v, n) {
  return Array.isArray(v) && v.length === 3 && [0, 1, 2].every((i) => bounded(v[i], n));
}
export function vehicleKey(car,variant,body=variant.body){
  if(body!==variant.body&&!Object.hasOwn(variant.exterior?.bodies||{},body))throw Error('Body style does not belong to this trim.');
  return [
    String(car.year),
    car.make,
    car.model,
    variant.trim,
    body,
    variant.engine,
    variant.transmission,
    car.record?.vehicle.market || car.origin,
    car.record ? 'local' : 'catalog',
  ];
}
// Old projects used a combined label, e.g. "Coupe or sedan". Require
// the original key to match in full before offering a one-time copy.
export function isSharedLayout(record,car,variant,body){
 if(car.record||!variant.exterior||Object.keys(variant.exterior.bodies).length<2||!Object.hasOwn(variant.exterior.bodies,body))return false;
 const old=vehicleKey(car,variant);
 return body!==variant.body&&Array.isArray(record?.vehicle)&&record.vehicle.length===old.length&&old.every((v,i)=>record.vehicle[i]===v);
}
export function project(key, layers = []) {
  const format = layers.some(layer => layer.source?.kind === 'plate') ? designFormat : layoutFormat;
  return { format, units: 'mm', vehicle: key, layers };
}
export function newLayer(source, label) {
  return {
    source,
    label,
    position: vec(),
    rotation: vec(),
    count: 1,
    pcd: 0,
    angle: 90,
    visible: true,
    note: '',
  };
}
export const meshKey = (source) => source.hash + ':' + source.unit;
export const cadSource = (part) => ({ kind: 'catalog', id: part.id, hash: part.sha256 });
export const localSource = ({ hash, unit, triangles }) => ({ kind: 'stl', hash, unit, triangles });

function checkLayer(layer, index, catalog) {
  const name = 'Layer ' + (index + 1);
  exact(layer, ['source', 'label', 'position', 'rotation', 'count', 'pcd', 'angle', 'visible', 'note'], name);
  const { source, label, position, rotation, count, pcd, angle, visible, note } = layer;
  assert(
    text(label, 64) && label.trim() && text(note, 500),
    name + ' needs a label up to 64 characters and a note up to 500 characters.'
  );
  assert(triple(position, limitMm), name + ' positions must be finite millimetres within ±100,000.');
  assert(triple(rotation, 360) && bounded(angle, 360), 'Use degrees between −360 and 360.');
  assert(typeof visible === 'boolean', name + ' visibility is invalid.');
  assert(
    Number.isInteger(count) && count >= 1 && count <= maxCopies,
    'Use 1 to ' + maxCopies + ' identical parts per layer.'
  );
  assert(
    bounded(pcd, limitMm) && (count === 1 ? pcd === 0 : pcd >= 0.001),
    'One part uses no circle. For a pattern enter a diameter from 0.001 to 100,000 mm.'
  );
  if (source?.kind === 'catalog') {
    exact(source, ['kind', 'id', 'hash'], 'hardware reference');
    const part = catalog.find((p) => p.id === source.id);
    assert(
      part && part.sha256 === source.hash,
      name + ' uses a missing or changed CAD file. Inspect its revision before reusing this layout.'
    );
    return part.mesh.triangles;
  }
  if (source?.kind === 'plate') return validatePlate(source).triangles;
  exact(source, ['kind', 'hash', 'unit', 'triangles'], 'mesh reference');
  assert(
    source.kind === 'stl' &&
      typeof source.hash === 'string' &&
      /^[0-9a-f]{64}$/.test(source.hash) &&
      typeof source.unit === 'string' &&
      Object.hasOwn(scales, source.unit) &&
      Number.isInteger(source.triangles) &&
      source.triangles > 0 &&
      source.triangles <= maxTriangles,
    name + ' has an invalid STL reference.'
  );
  return source.triangles;
}
export function validateLayout(data, key, catalog) {
  exact(data, ['format', 'units', 'vehicle', 'layers'], 'layout');
  assert([layoutFormat, designFormat].includes(data.format) && data.units === 'mm',
    'Use a REVision parts layout in millimetres.');
  assert(
    Array.isArray(data.vehicle) &&
      data.vehicle.length === key.length &&
      key.every((v, i) => data.vehicle[i] === v),
    'This layout belongs to a different vehicle or configuration. Select the matching vehicle first.'
  );
  assert(
    Array.isArray(data.layers) && data.layers.length <= maxLayers,
    'Use up to ' + maxLayers + ' layers per study.'
  );
  let total = 0,
    copies = 0;
  const counts = new Map();
  for (let i = 0; i < data.layers.length; i++) {
    const layer = data.layers[i];
    total += checkLayer(layer, i, catalog) * layer.count;
    assert(layer.source.kind !== 'plate' || data.format === designFormat,
      'Editable designs require a revision-parts/2 layout.');
    copies += layer.count;
    if (layer.source.kind === 'stl') {
      const { hash, triangles } = layer.source;
      assert(
        !counts.has(hash) || counts.get(hash) === triangles,
        'The same STL has conflicting triangle counts.'
      );
      counts.set(hash, triangles);
    }
  }
  assert(
    total <= maxVisibleFaces && copies <= 160,
    'This layout exceeds 1.2 million triangles or 160 parts. Reduce the pattern size or simplify your local mesh.'
  );
  return data;
}
const rad = (x) => (Math.PI * x) / 180;
export function patternOrigins({ count, angle, pcd }) {
  if (count === 1) return [vec()];
  return Array.from({ length: count }, (_, i) => {
    const a = rad(angle + (i * 360) / count);
    return [pcd * 0.5 * Math.cos(a), pcd * 0.5 * Math.sin(a), 0];
  });
}
export function chords({ count, pcd }) {
  if (count === 1) return null;
  return {
    step: 360 / count,
    radius: pcd / 2,
    adjacent: pcd * Math.sin(Math.PI / count),
    farthest: pcd * Math.sin((Math.PI * Math.floor(count / 2)) / count),
  };
}
// The same right-handed transform governs the viewport and coordinate export.
// Positions are in the local project frame, never inferred from track or wheelbase.
export function locate(layer, point) {
  const [x, y, z] = layer.rotation.map(rad);
  const [i, j, k] = point;
  const j1 = j * Math.cos(x) - k * Math.sin(x),
    k1 = j * Math.sin(x) + k * Math.cos(x);
  const i2 = i * Math.cos(y) + k1 * Math.sin(y),
    k2 = k1 * Math.cos(y) - i * Math.sin(y);
  return [
    i2 * Math.cos(z) - j1 * Math.sin(z) + layer.position[0],
    i2 * Math.sin(z) + j1 * Math.cos(z) + layer.position[1],
    k2 + layer.position[2],
  ];
}
const field = (n) => String(Number(n.toFixed(8)));
export function originsCsv(data) {
  // No user-entered text, file names or formulas in spreadsheet output.
  const rows = [
    'layer,copy,source,visible,origin_x_mm,origin_y_mm,origin_z_mm,rx_deg,ry_deg,rz_deg,pcd_mm,count,phase_deg',
  ];
  data.layers.forEach((layer, i) => {
    const src = layer.source.kind === 'catalog' ? layer.source.id :
      layer.source.kind === 'plate' ? 'private-plate' : 'private-stl';
    patternOrigins(layer).forEach((p, j) => {
      rows.push(
        [
          i + 1,
          j + 1,
          src,
          Number(layer.visible),
          ...locate(layer, p).map(field),
          ...layer.rotation.map(field),
          field(layer.pcd),
          layer.count,
          field(layer.angle),
        ].join(',')
      );
    });
  });
  return rows.join('\r\n') + '\r\n';
}
