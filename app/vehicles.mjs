// A vehicle draft carries facts and their origin. No file paths or executable content.
export const FORMAT = 'revision-vehicle/1';
export const identity = {
  make: 'Make',
  model: 'Model',
  year: 'Year',
  market: 'Market',
  trim: 'Trim or package',
  body: 'Body',
  engine: 'Engine',
  transmission: 'Transmission',
};
export const dimNames = {
  length: 'Length',
  width: 'Body width',
  height: 'Height',
  wheelbase: 'Wheelbase',
  frontTrack: 'Front track',
  rearTrack: 'Rear track',
  frontOverhang: 'Front overhang',
};
export const kinds = ['documented', 'measured', 'estimated', 'unknown'];
const known = (obj, keys) =>
  obj && typeof obj === 'object' && !Array.isArray(obj) && Object.keys(obj).every((k) => keys.includes(k));
const text = (s, n = 96) =>
  typeof s === 'string' && s.trim().length > 0 && s.length <= n && !/[\u0000-\u001f\u007f]/.test(s);
export function validateVehicle(record) {
  if (
    !known(record, ['format', 'vehicle', 'dimensions', 'basis', 'source', 'notes', 'units']) ||
    record.format !== FORMAT ||
    record.units !== 'mm'
  )
    throw Error('Choose a REVision vehicle file with millimetre coordinates.');
  const { vehicle, dimensions: dim, basis, source, notes } = record;
  if (
    !known(vehicle, Object.keys(identity)) ||
    !Number.isInteger(vehicle.year) ||
    vehicle.year < 1800 ||
    vehicle.year > 2150
  )
    throw Error('Enter a four-digit model year between 1800 and 2150.');
  for (const key in identity)
    if (key !== 'year' && !text(vehicle[key]))
      throw Error('Check ' + identity[key] + '. Enter “unknown” if needed.');
  if (!known(dim, Object.keys(dimNames)) || !known(basis, Object.keys(dimNames)))
    throw Error('Check the list of vehicle dimensions.');
  for (const key of Object.keys(dimNames)) {
    const value = dim[key];
    if (value === undefined) {
      if (basis[key] !== undefined && basis[key] !== 'unknown')
        throw Error(dimNames[key] + ' has a source type but no value.');
      continue;
    }
    if (
      !Number.isFinite(value) ||
      value > (key === 'length' || key === 'wheelbase' ? 50000 : 15000) ||
      value <= 0
    )
      throw Error(dimNames[key] + ' must be a positive length in mm. Leave unconfirmed dimensions blank.');
    if (!kinds.includes(basis[key]) || basis[key] === 'unknown')
      throw Error('Identify the evidence for ' + dimNames[key].toLowerCase() + '.');
  }
  if (dim.length && dim.wheelbase && dim.wheelbase + (dim.frontOverhang || 0) >= dim.length)
    throw Error('Wheelbase and known front overhang must leave room for the rear overhang.');
  if (dim.length && dim.frontOverhang >= dim.length)
    throw Error('The front overhang is longer than the car.');
  if (typeof source !== 'string' || source.length > 2400 || (Object.keys(dim).length && !source.trim()))
    throw Error('Add a dimension source, measurement description or basis for the estimate.');
  if (typeof notes !== 'string' || notes.length > 2400) throw Error('Notes are limited to 2,400 characters.');
  return record;
}
export function asCar(record) {
  const { vehicle: v, dimensions } = validateVehicle(record);
  return {
    year: v.year,
    make: v.make,
    model: v.model,
    dimensions,
    origin: v.market + ' · local draft',
    refs: [],
    record,
    variants: [
      {
        trim: v.trim,
        body: v.body,
        engine: v.engine,
        transmission: v.transmission,
        power: 'Personal project',
        note: record.notes,
      },
    ],
  };
}
// A vehicle can carry its reviewed visual model without a bundled Swap Bench.
export function hasAssembly(car, variant) {
  return (
    car.variants.includes(variant) &&
    !car.record &&
    ((car.year === 1997 &&
      car.make === 'Buick' &&
      car.model === 'Riviera' &&
      variant.trim === 'Supercharged' &&
      variant.engine === 'L67' &&
      variant.asset === 'riviera') ||
      (car.year === 1997 &&
        car.make === 'Pontiac' &&
        car.model === 'Grand Prix' &&
        variant.trim === 'GTP' &&
        variant.engine === 'L67' &&
        variant.asset === 'w97'))
  );
}
export function applicable(car, variant) {
  return hasAssembly(car, variant) && variant.host === (variant.asset === 'riviera' ? 'riv' : 'gp97');
}
export function canShowDimensions(d) {
  return !!(d.length || d.width || d.height || d.wheelbase || d.frontTrack || d.rearTrack);
}
export function datumLayout(d) {
  // Front axle is Y=0 when known. Never infer a front overhang by symmetry.
  const shapes = [];
  const add = (key, start, end, side = 0) => shapes.push({ key, start, end, side, value: d[key] });
  const placed = d.frontOverhang && d.wheelbase;
  const body = d.length && d.width;
  const beyond =
    (Math.max(d.width || 0, d.frontTrack || 0, d.rearTrack || 0, d.length * 0.23 || 0) + 1) * 0.12;
  const f = placed ? -d.frontOverhang : 0;
  const offset =
    body && !placed && (d.wheelbase || d.frontTrack || d.rearTrack)
      ? d.width / 2 + Math.max(d.frontTrack || 0, d.rearTrack || 0, beyond) / 2 + 2 * beyond
      : 0;
  if (d.length) add('length', [-(d.width || 0) / 2, f, 0], [-(d.width || 0) / 2, f + d.length, 0]);
  if (d.width) add('width', [-d.width / 2, f, 0], [d.width / 2, f, 0]);
  if (d.height) add('height', [-(d.width || 0) / 2, f, 0], [-(d.width || 0) / 2, f, d.height]);
  if (d.wheelbase) add('wheelbase', [offset, 0, 0], [offset, d.wheelbase, 0], 1);
  if (d.frontTrack)
    add('frontTrack', [offset - d.frontTrack / 2, 0, 0], [offset + d.frontTrack / 2, 0, 0], 1);
  if (d.rearTrack) {
    const x = offset + (d.wheelbase ? 0 : (d.frontTrack || 0) / 2 + d.rearTrack / 2 + 2 * beyond);
    add(
      'rearTrack',
      [x - d.rearTrack / 2, d.wheelbase || 0, 0],
      [x + d.rearTrack / 2, d.wheelbase || 0, 0],
      1
    );
  }
  if (placed) add('frontOverhang', [0, f, 0], [0, 0, 0], 1);
  return { shapes, body, front: f, offset, placed: !!placed };
}

const toMM = { mm: 1, cm: 10, in: 25.4 };
export function dimensionOptions(car, variant) {
  if (car.record) {
    return [{ label: 'Local project', values: car.dimensions, unit: 'mm', dims: car.dimensions }];
  }
  return (car.dimensionSets || [])
    .filter((t) => !t.trims || t.trims.includes(variant.trim))
    .map((t) => {
      const dims = {};
      if (!Object.hasOwn(toMM, t.unit)) throw Error('Unknown specification unit.');
      for (const [key, v] of Object.entries(t.values)) {
        if (!Object.hasOwn(dimNames, key) || !Number.isFinite(v) || v <= 0)
          throw Error('Invalid specification.');
        dims[key] = Math.round(v * toMM[t.unit] * 1e6) / 1e6;
      }
      return { ...t, dims };
    });
}
// A drawing-only track never becomes a published dimension. Return a
// separate object so diagrams, contributions and comparisons see only the
// selected primary table. Only missing tracks may be supplemented.
export function renderDimensions(set){
  const {dims,illustration}=set;
  if(!illustration)return dims;
  const data={...dims};
  const {unit,values}=illustration;
  if(!Object.hasOwn(toMM,unit)||!illustration.source)throw Error('Missing track reference.');
  for(const [k,v] of Object.entries(values)){
     if(!['frontTrack','rearTrack'].includes(k)||k in data||!(v>0)||!Number.isFinite(v))throw Error('Invalid supplemental track.');
     data[k]=Math.round(v*toMM[unit]*1e6)/1e6;
  }
  return data;
}
export function deltaRows(d1, d2) {
  return Object.keys(dimNames)
    .filter((k) => d1[k] != null && d2[k] != null)
    .map((k) => [k, Math.round((d2[k] - d1[k]) * 1e5) / 1e5]);
}
