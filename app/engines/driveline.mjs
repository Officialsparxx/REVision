// Application checks for the US 1997 Riviera pair. A shared case does not imply
// interchangeable output hardware. Other hosts need their own selection rules.
const factory = {
  L36: { label: '4T65-E', rpo: 'MN3', housing: '8651908', splines: 34, teeth: [35, 35] },
  L67: { label: '4T65-E HD', rpo: 'MN7', housing: '24205593', splines: 39, teeth: [37, 33] },
};

export function transmissionInfo(power) {
  if (!power?.transmission) return null;
  if (power.meta.transmissions) return power.meta.transmissions[power.engine];
  return power.engine === 'L67' ? { label: factory.L67.label } : null;
}

export function transmissionLabel(power) {
  const drive = transmissionInfo(power);
  return drive && [drive.label, drive.rpo].filter(Boolean).join(' · ');
}

function samePair(a, b) {
  return Array.isArray(a) && a.length === 2 && a.every((n, i) => n === b[i]);
}

const common = [
  'mainCase',
  'bell',
  'bellFasteners',
  'extensionBolts',
  'caseBrace',
  'caseRing',
  'leftStub',
  'cvLeft',
  'sideCover',
  'transPan',
  'flexplate',
  'converter',
  'mainSocket',
  'rangeSwitch',
  'lever',
  'shiftRod',
  'cableClip',
  'floorCable',
  'coolerBracket',
  'coolerBolts',
];
const specific = [
  'chain',
  'extension',
  'shaftSeal',
  'extensionSeat',
  'thrust',
  'reluctor',
  'carrier',
  'speedFix',
  'cvRight',
];

export function checkDriveline(stock, series) {
  const { components, transmissions } = series;
  if (!Object.hasOwn(series, 'transmissions')) return;
  if (
    !transmissions ||
    Object.keys(transmissions).length !== 2 ||
    stock.groups?.includes('axles') ||
    stock.entries.some((e) => e.group.endsWith('|axles')) ||
    components.hdCase
  )
    throw Error('Restore the body paired with the separate driveline.');
  function matches(id, engine) {
    const p = components[id];
    return p?.use === 'transmission' && p.engine === engine && !p.only;
  }
  const left = components.cvLeft;
  if (
    !common.every((id) => matches(id, 'both')) ||
    left.layer !== 'axles' ||
    left.side !== 'left' ||
    left.joint !== 'female' ||
    left.splines !== 34 ||
    left.wheelSplines !== 33 ||
    components.leftStub.splines !== left.splines
  )
    throw Error('Check the shared case and driver-side axle.');
  for (const [key, spec] of Object.entries(factory)) {
    const drive = transmissions[key];
    const right = components['cvRight' + key];
    const sensor = key === 'L67' ? 'speedSensor' : 'speedSensorL36';
    if (
      !drive ||
      drive.label !== spec.label ||
      drive.rpo !== spec.rpo ||
      drive.extension !== spec.housing ||
      drive.passengerSplines !== spec.splines ||
      !samePair(drive.teeth, spec.teeth) ||
      drive.speedTeeth !== 30 ||
      !Number.isFinite(drive.passengerCompressedMM) ||
      drive.passengerCompressedMM <= 0 ||
      !/^https:\/\//.test(series.sources[drive.source]?.url) ||
      !specific.every((stem) => matches(stem + key, key)) ||
      !matches(sensor, key) ||
      components['extension' + key].housing !== drive.extension ||
      components['reluctor' + key].toothCount !== drive.speedTeeth ||
      !samePair(components['chain' + key].toothPair, drive.teeth) ||
      right.layer !== 'axles' ||
      right.side !== 'right' ||
      right.joint !== 'male' ||
      right.splines !== drive.passengerSplines ||
      right.wheelSplines !== 33 ||
      right.compressedMM !== drive.passengerCompressedMM
    )
      throw Error('Check the ' + key + ' transmission, drive chain and passenger-side axle.');
  }
}

// These are inspection sets, not instructions for assembly or interchange.
const controlIds = new Set([
  'mainSocket',
  'rangeSwitch',
  'pnpLoom',
  'pnpC1',
  'pnpC2',
  'c100Lead',
  'lever',
  'cableClip',
  'shiftRod',
  'floorCable',
]);
export function transmissionFilters(power) {
  const drive = transmissionInfo(power);
  if (!drive?.rpo) return [];
  const { components } = power.meta,
    e = power.engine;
  const sensor = e === 'L67' ? 'speedSensor' : 'speedSensorL36';
  const end = new Set([
    'extensionBolts',
    'caseBrace',
    'caseRing',
    sensor,
    'earBolts',
    'earPads',
    ...specific.filter((key) => !['cvRight', 'chain'].includes(key)).map((k) => k + e),
  ]);
  const rotary = new Set([
    'flexplate',
    'converter',
    'chain' + e,
    'carrier' + e,
    'reluctor' + e,
    'thrust' + e,
  ]);
  return [
    [
      'gearcase',
      'Case and covers',
      (id) => components[id].layer === 'transmission' && !components[id].internal,
    ],
    ['outputs', 'Passenger-side housing', (id) => end.has(id)],
    ['rotary', 'Converter and drive chain', (id) => rotary.has(id)],
    ['shaft', 'Front CV axles', (id) => components[id].layer === 'axles' || id === 'leftStub'],
    ['atControls', 'Shift controls and case plug', (id) => controlIds.has(id)],
    ['atCooling', 'Transmission cooler lines', (id) => components[id].layer === 'atPlumbing'],
  ];
}

// One-hop inspection relationships only. Some are functional (e.g. a sensor
// reading the reluctor). They do not assert contact or a dimensioned fit.
export function drivelineLinks(power) {
  if (!transmissionInfo(power)?.rpo) return [];
  const e = power.engine,
    sensor = e === 'L67' ? 'speedSensor' : 'speedSensorL36';
  const ext = 'extension' + e;
  const pairs = [];
  const group = (a, ...related) => {
    for (const b of related) if (power.ids.has(a) && power.ids.has(b)) pairs.push([a, b]);
  };
  group(
    'mainCase',
    'bell',
    'sideCover',
    'transPan',
    'caseRing',
    ext,
    'extensionBolts',
    'mainSocket',
    'coolerPipes',
    'supports'
  );
  group('bell', 'bellFasteners', 'shield24227516', 'shield24233038', 'converter', 'block');
  group('converter', 'flexplate', 'chain' + e);
  group('leftStub', 'cvLeft');
  group(
    ext,
    'caseRing',
    'extensionBolts',
    'shaftSeal' + e,
    'caseBrace',
    'extensionSeat' + e,
    'speedFix' + e,
    sensor,
    'thrust' + e
  );
  group('caseBrace', 'extensionBolts', 'earBolts', 'earPads');
  group('earBolts', 'earPads');
  group('cvRight' + e, 'shaftSeal' + e, 'extensionSeat' + e, 'carrier' + e);
  group('carrier' + e, 'thrust' + e, 'reluctor' + e);
  group(sensor, 'speedFix' + e, 'reluctor' + e);
  group('lever', 'rangeSwitch', 'shiftRod');
  group('sideCover', 'rangeSwitch', 'cableClip');
  group('cableClip', 'floorCable');
  group('coolerBracket', 'coolerBolts', 'feedATTube', 'returnATTube');
  return pairs;
}
