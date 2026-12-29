// Transport Canada CVS uses whole centimetres. Keep the native observations
// intact and derive display coordinates separately from each selected table.
export const sectionNames = {
  A:'Windshield base from nose',
  B:'Rear glass base from tail',
  C:'Maximum side glass height',
  D:'Glass base to sill',
  E:'Roof rail spacing or top width',
  F:'Front overhang',
  G:'Rear overhang',
};
export const sectionSize = {
  OL: 'length', OW:'width', OH:'height', WB:'wheelbase', TWF:'frontTrack', TWR:'rearTrack'
};
export function measurementFor(car,variant,body) {
  if(car.record || !car.variants.includes(variant))return null;
  return car.measurements?.find(item=>item.body===body && item.trims.includes(variant.trim)) || null;
}
// Four terms at centimetre resolution can accumulate 20 mm of rounding.
// Allow one extra source increment for cross-table comparisons. This is a
// review threshold for this illustration, never a manufacturing tolerance.
export const closureLimit=30;
export function placement(d,measurement) {
  const values=measurement?.cm;
  if(!values?.F||!values?.G||!d.length||!d.wheelbase)return null;
  const front=values.F*10,rear=values.G*10;
  const residual=d.length-d.wheelbase-front-rear;
  const native=values.OL&&values.WB?(values.OL-values.WB)*10-front-rear:null;
  // A source that directly locates the axle takes priority over both adjustments.
  const usable=d.frontOverhang==null&&!measurement.viewOnly&&native!==null&&Math.abs(native)<=closureLimit&&
      Math.abs(residual)<=closureLimit&&front+residual/2>0&&rear+residual/2>0;
  return {front,rear,native,residual,usable,
    // Equal weighting minimizes the sum of squared adjustments at the two
    // ends, while preserving the selected wheelbase and overall length.
    adjustedFront:usable?front+residual/2:null,adjustedRear:usable?rear+residual/2:null};
}
export function diagramDimensions(d,measurement) {
  const p=placement(d,measurement);
  return p?.usable && !d.frontOverhang ? {...d,frontOverhang:p.adjustedFront} : d;
}
