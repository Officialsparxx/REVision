// One embedded cabin in the stock frame. Lettering travels with its part.
// Cameras below use the author's millimetres, +X left, +Y aft, +Z up.
import {
  BufferAttribute,
  DataTexture,
  LinearFilter,
  LinearMipmapLinearFilter,
  RepeatWrapping,
  SRGBColorSpace,
} from 'three';
import { cabinReading, validateReceiver, hasMediaControls, sampleReading } from './delco.mjs';
import { validateClimate } from './comfort.mjs';
import { validateStorage, storageLabels } from './console-storage.mjs';
import { leathersFor } from './riviera-colors.mjs';
export { bucketLeathers } from './riviera-colors.mjs';
export { cabinReading };
export const cabinRevision = 'riviera-1997-1';
export const cabinParts = {
  dash: 'Instrument panel',
  cluster: 'Gauges and switches',
  bezel: 'Wood surround',
  radio: 'Delco CD and cassette',
  climate: 'Dual ComforTemp',
  wheel: 'Steering wheel and column',
  console: 'Console and shifter',
  pedals: 'Pedals',
  bucketL: 'Driver seat',
  bucketR: 'Passenger seat',
  bench: 'Rear bench and armrest',
  belts: 'Front belts',
  rearBelts: 'Rear belts',
  doorL: 'Driver door trim',
  doorR: 'Passenger door trim',
  quarter: 'Rear quarter trim',
  shelf: 'Parcel shelf and speakers',
  overhead: 'Header, pillars and mirror',
  floor: 'Carpet and sills',
};

export const deckParts={flap:'Cassette door',cartridge:'Visible cassette edge'};

// The earlier electrically distinct radio occupies the same inspection frame.
// It replaces exactly three visual groups and never establishes interchange.
export const cdRevision = 'cd-only-1';
export const cdParts = {
  bezel: 'Molded surround',
  radio: 'Delco AM/FM and CD',
  climate: 'Electronic climate control',
};

export const tapeRevision = 'cassette-remote-1';
export const tapeParts = {
  radio: 'Delco AM/FM and cassette',
  media: 'Console CD player',
};
export const storageInsert = 'Four CD storage doors';
export const hasTape = (cfg) => cfg.cabin95 === 'tape';
export const stockConsole = (cfg) => (cfg.cabinSlots?.console?.mode ?? 'stock') === 'stock';

export function supportsCD95(stock, car, variant) {
  return (
    stock?.cabin === cabinRevision &&
    stock.cabin1995 === cdRevision &&
    !car.record &&
    car.origin === 'US' &&
    car.year === 1995 &&
    car.make === 'Buick' &&
    car.model === 'Riviera' &&
    variant.body === 'Coupe' &&
    variant.trim === 'Supercharged'
  );
}

export function supportsTape95(stock, car, variant) {
  return supportsCD95(stock, car, variant) && stock.cabin1995Tape === tapeRevision;
}

export function cabinPart(motion) {
  if (motion.startsWith('cabin95t.')) return motion.slice(9);
  if (motion.startsWith('cabin95.')) return motion.slice(8);
  return motion.startsWith('cabin.') ? motion.slice(6) : null;
}

export function validateCabin(stock, decoded) {
  validateStorage(stock, decoded);
  const groups = new Set(
    stock.entries.map((e) => e.group).filter((g) => g.endsWith('|inside') || g.includes('|cabin'))
  );
  if (stock.cabin == null && stock.cabin1995 == null && stock.cabin1995Tape == null && !stock.cabinRadio && !stock.cabinClimate &&
      ![...groups].some((g) => g.includes('|cabin')))
    return;
  if (stock.cabin !== cabinRevision) throw Error('Unknown Riviera cabin revision.');
  function requireParts(prefix, parts) {
    for (const [key, name] of Object.entries(parts)) {
      const group = 'all|' + prefix + '.' + key + '|inside';
      if (!groups.delete(group) || (decoded && !decoded.get(group)?.children.length))
        throw Error('Missing cabin part · ' + name);
    }
  }
  requireParts('cabin', cabinParts);
  if(hasMediaControls(stock.cabinRadio))requireParts('cabin',deckParts);
  if (stock.cabin1995 != null) {
    if (stock.cabin1995 !== cdRevision) throw Error('Unknown 1995 center stack revision.');
    requireParts('cabin95', cdParts);
  }
  if (stock.cabin1995Tape != null) {
    if (stock.cabin1995Tape !== tapeRevision || stock.cabin1995 !== cdRevision)
      throw Error('Unknown 1995 cassette or missing shared center stack.');
    requireParts('cabin', {media:storageInsert});
    requireParts('cabin95t', tapeParts);
  }
  if (groups.size) throw Error('Unexpected or duplicate interior assembly.');
  const wheel=decoded?.get('all|cabin.wheel|inside')?.children;
  validateReceiver(stock, decoded?.get('all|cabin.radio|inside')?.children, wheel);
  validateClimate(stock, decoded?.get('all|cabin.climate|inside')?.children, wheel,
    decoded?.get('all|cabin.doorR|inside')?.children);
}

// Parts absent from a preset are hidden for inspection and excluded from its
// GLB. Views without a parts list keep the full interior in place.
const view = (label, eye, target, width, height, parts) => ({ label, eye, target, width, height, parts });
const part = (id, eye, target, w, h) => view(cabinParts[id], eye, target, w, h, [id]);
const consoleViews = {
  ashtray: view('Ashtray and lighter',[78,-297,817],[0,-610,598],238,146,['console']),
  trays: view('Four CD storage doors',[94,-335,733],[0,-568,548],183,105,['console']),
  cups: view('Cupholders and cover',[223,-389,802],[0,-500,501],258,176,['console']),
  bin: view('Front storage armrest',[-456,-424,858],[0,-31,645],599,571,['console']),
  coin: view('Coin holder and latch',[296,-223,957],[0,-16,534],441,326,['console']),
  rearVent: view('Rear console outlet',[94,486,699],[0,219,488],212,156,['console']),
};

export const cabinViews = {
  cockpit: view('Full interior · dashboard', [32, 140, 1120], [39, -631, 794], 1560, 730),
  driver: view('From the driver seat', [378, 22, 1124], [298, -602, 860], 980, 530),
  stack: view('Radio and climate controls', [28, -243, 974], [0, -682, 844], 259, 230, [
    'radio',
    'bezel',
    'climate',
  ]),
  radio: part('radio', [13, -351, 912], [0, -684, 815], 207, 124),
  climate: part('climate', [8, -345, 994], [0, -701, 899], 207, 78),
  cluster: part('cluster', [383, -178, 991], [383, -692, 855], 635, 214),
  speedometer: view('Speedometer and gear display', [248,-487,915], [254,-717,857], 159, 149, ['dash','cluster']),
  tachometer: view('Tachometer and trip display', [502,-491,913], [518,-713,857], 159, 149, ['dash','cluster']),
  auxiliary: view('Fuel and temperature gauges', [381,-503,942], [386,-726,887], 151, 80, ['dash','cluster']),
  lights: view('Headlamps and Twilight Sentinel', [609, -450, 841], [621, -663, 787], 132, 91, [
    'cluster',
    'dash',
  ]),
  wheel: part('wheel', [402, 73, 1020], [382, -405, 880], 485, 441),
  stalk: view('Cruise, signals and wipers', [611, -420, 904], [526, -533, 822], 155, 92, ['wheel']),
  ignition: view('Ignition switch', [164, -428, 860], [281, -547, 800], 118, 99, ['wheel']),
  end: view('Driver end vent and fuse cover', [1281, -670, 802], [747, -743, 684], 424, 301, ['dash']),
  dash: view('Dash with instruments', [26, 556, 1223], [0, -702, 793], 1700, 580, [
    'dash',
    'cluster',
    'bezel',
    'radio',
    'climate',
  ]),
  console: part('console', [1023, 302, 1340], [0, -260, 463], 1340, 817),
  shifter: view('Shifter, cupholders and CD storage', [-114, 72, 959], [0, -373, 535], 440, 427, ['console']),
  ...consoleViews,
  grip: view('Leather selector and release',[-95,-187,711],[-12,-436,588],202,177,['console']),
  park: view('Gear indicator and gate',[49,-231,1030],[-1,-382,547],302,369,['console']),
  storage: view('Glove box and script', [-365, -188, 817], [-437, -682, 759], 610, 398, ['dash']),
  seats: view('Front buckets', [790, -1850, 1180], [0, 76, 682], 1760, 1200, ['bucketL', 'bucketR']),
  headrest: view('Driver headrest', [368, -155, 1090], [368, 282, 1045], 342, 212, ['bucketL']),
  entry: view('Through the driver door', [1631,-397,988],[315,6,686],1800,1350,
    Object.keys(cabinParts).filter((key)=>key!=='doorL')),
  cushion: view('Seat cushion and stitching',[987,-710,829],[359,-96,426],790,555,['bucketL','bucketR','floor','belts','console']),
  seatBack: view('Seat back and map pocket',[65,1027,1044],[369,299,777],803,924,
    ['bucketL','bucketR','belts','floor','console','doorL','doorR','quarter','overhead']),
  guide: view('Shoulder belt guide',[1086,-293,1098],[557,301,1022],385,266,['bucketL','belts']),
  adjustment: view('Power seat and sill', [1064, -163, 496], [700, -96, 323], 425, 183, [
    'bucketL',
    'floor',
    'belts',
  ]),
  bucketL: part('bucketL', [1124, -945, 938], [373, 57, 686], 831, 1054),
  bucketR: part('bucketR', [-1124, -945, 938], [-373, 57, 686], 831, 1054),
  rear: view('Rear seating', [345, -665, 1113], [0, 884, 703], 1910, 1190, [
    'bench',
    'rearBelts',
    'quarter',
    'shelf',
    'floor',
  ]),
  bench: part('bench', [471, -624, 1067], [0, 860, 701], 1560, 1020),
  armrest: view('Rear armrest and lap belt',[555,104,813],[68,808,554],809,511,['bench','floor','rearBelts','quarter']),
  doorL: part('doorL', [-709, -524, 862], [723, -208, 642], 1650, 841),
  latch: view('Inside handle and lock',[347,-305,691],[705,-483,574],317,219,['doorL']),
  speaker: view('Concert Sound II grille', [111, -365, 551], [701, -611, 459], 544, 314, ['doorL']),
  controls: view('Window, mirror and memory controls', [320, -359, 1115], [688, -405, 677], 357, 236, [
    'doorL',
  ]),
  doorR: part('doorR', [709, -524, 862], [-723, -208, 642], 1650, 841),
  passenger: view('Passenger comfort dial', [-346, -392, 902], [-730, -553, 786], 229, 188, ['doorR']),
  overhead: view('Mirror, visors and lamps', [67, 131, 806], [0, -335, 1221], 1050, 526, ['overhead']),
  mirror: view('Compass mirror and map lights', [35, 21, 1038], [0, -415, 1222], 482, 285, ['overhead']),
  floor: view('Carpet and pedals', [1167, 1554, 2002], [0, 9, 380], 2710, 2390, ['floor', 'pedals']),
  shelf: part('shelf', [451, 447, 1771], [0, 1457, 959], 1783, 838),
  belts: view('Front and rear belts', [567, -1405, 1384], [0, 551, 759], 2050, 1397, ['belts', 'rearBelts']),
  quarter: part('quarter', [451, -705, 1327], [0, 872, 697], 1942, 1025),
  pedals: part('pedals', [554, -197, 532], [370, -819, 383], 551, 330),
  bezel: part('bezel', [69, -300, 938], [0, -695, 844], 249, 224),
};

const cdViews = {
  stack: { ...cabinViews.stack, label: 'CD radio and climate controls' },
  radio: part('radio', [13, -351, 905], [0, -697, 813], 208, 108),
  climate: part('climate', [8, -345, 990], [0, -726, 891], 207, 78),
  bezel: { ...cabinViews.bezel },
};
for (const [id, label] of Object.entries(cdParts)) cdViews[id].label = label;
const alternateViews = { ...cabinViews, ...cdViews };
const tapeViews = {
  ...alternateViews,
  stack: {...cdViews.stack, label:'Cassette radio and climate controls'},
  radio: {...cdViews.radio, label:tapeParts.radio},
  shifter: {...cabinViews.shifter, label:'Shifter, cupholders and CD player'},
  media: view(tapeParts.media, [-38,-304,795],[0,-574,558],186,62,['media']),
  split: view('Cassette stack and console CD', [204,24,1025],[0,-674,729],360,454,
    ['radio','bezel','climate','media']),
};

// Selection is also queried per group during a redraw. Build the three
// sets of cameras once, including the cases without console equipment.
const consoleOnly = new Set([...Object.keys(consoleViews),'media','split','park']);
const withoutConsole = new Map([cabinViews,alternateViews,tapeViews].map(views => [views,{
  ...Object.fromEntries(Object.entries(views).filter(([id]) => !consoleOnly.has(id))),
  shifter: {...views.shifter, label: 'Floor shifter area'},
}]));

export function interiorViews(cfg,stock) {
  const views=hasTape(cfg) ? tapeViews : cfg.cabin95 ? alternateViews : cabinViews;
  if (!stockConsole(cfg)) return withoutConsole.get(views);
  // Earlier packs have a fixed insert. The remote player replaces the four
  // storage doors, with its own face and camera.
  if (stock && !stock.cabinStorage)
    return Object.fromEntries(Object.entries(views).filter(([id])=>!Object.hasOwn(consoleViews,id)));
  if (hasTape(cfg))return Object.fromEntries(Object.entries(views).filter(([id])=>id!=='trays'));
  return views;
}

export function chooseStack(cfg, choice) {
  delete cfg.consolePose;
  if (choice) cfg.cabin95=choice;
  else delete cfg.cabin95;
  if (cfg.cabinView && !Object.hasOwn(interiorViews(cfg),cfg.cabinView)) cfg.cabinView='stack';
}

export function cabinSelection(cfg) {
  if (cfg.isolated !== 'inside' || !cfg.cabinView) return null;
  const views = interiorViews(cfg);
  if (!Object.hasOwn(views, cfg.cabinView)) throw Error('Unknown interior view.');
  return views[cfg.cabinView];
}

export function consolePosition(cfg) {
  if (!stockConsole(cfg) || !cfg.consolePose || cfg.hidden?.has('inside'))return null;
  const selection=cabinSelection(cfg);
  if (selection?.parts && !selection.parts.includes('console'))return null;
  return {id:cfg.consolePose,label:storageLabels[cfg.consolePose],travel:'Illustrative pose only'};
}

export function cabinCaption(cfg,shared){
  const pose=consolePosition(cfg);
  return [referenceCaption(cfg,shared),pose?.label && pose.label+' (illustrative)'].filter(Boolean).join(' · ');
}

function referenceCaption(cfg, shared) {
  const view = cabinSelection(cfg);
  const option = hasTape(cfg) ? (stockConsole(cfg) ? '1995 cassette and console CD' : '1995 cassette') : '1995 CD stack';
  if (!view)
    return [shared ? '1997 reference exterior' : '', cfg.cabin95 ? option : '']
      .filter(Boolean)
      .join(' · ');
  if (!cfg.cabin95) return '1997 cabin · ' + view.label;
  const prefix = Object.hasOwn(cdViews, cfg.cabinView) || ['media','split'].includes(cfg.cabinView)
    ? '1995'
    : !view.parts || view.parts.includes('radio') || (hasTape(cfg) && view.parts.includes('console'))
      ? '1997 cabin · ' + option
      : '1997 cabin';
  return prefix + ' · ' + view.label;
}

export function cabinVisible(motion, cfg) {
  let key = cabinPart(motion);
  if (key === 'media' && !stockConsole(cfg)) return false;
  if(key && Object.hasOwn(deckParts,key)){
    if(motion!=='cabin.'+key||cfg.cabin95||Boolean(cfg.radio?.tape)!==(key==='cartridge'))return false;
    key='radio';
  }else if (key) {
    const family = hasTape(cfg) && Object.hasOwn(tapeParts,key) ? 'cabin95t' :
      cfg.cabin95 && Object.hasOwn(cdParts,key) ? 'cabin95' : 'cabin';
    if (motion !== family + '.' + key) return false;
  }
  const selected = cabinSelection(cfg);
  return !selected?.parts || selected.parts.includes(key) ||
      key==='media' && selected.parts.includes('console');
}

export function recallReading(mesh, cfg) {
  if (mesh?.userData.cabinControl !== 'recall' || cabinReading(cfg) === 'off') return null;
  return cabinReading(cfg) === 'clock' ? (cfg.radio?.band === 'AM' ? 'am' : 'fm') : 'clock';
}

// Retain the photographed burgundy sample separately. The second value shades
// each trim surface relative to a selected leather in linear color space.
const trimSurfaces = {
  trim_seat: [0x8b4649, 1],
  trim_hide: [0x803e42, 0.87],
  trim_leather: [0x723339, 0.68],
  trim_insert: [0x602c32, 0.52],
  trim_welt: [0x5a262e, 0.46],
  trim_carpet: [0x53212f, 0.32],
  trim_thread: [0xb86863, 1.42],
  trim_padtop: [0x48212a, 0.24],
  trim_belt: [0x803d47, 0.78],
  trim_seam: [0x361b1f, 0.17],
  trim_lining: [0x733a42, 0.92],
  trim_pillar: [0x6a2e33, 0.72],
};
const displays = ['ip_phosphor', 'ip_amberText', 'ip_warmText', 'ip_clockOnly', 'ip_frequencyOnly'];

export function cabinOptions(selection, cfg = {}) {
  const ids = selection.parts ?? Object.keys(cabinParts);
  return {
    trim:
      (!!cfg.cabin95 && ids.includes('bezel')) ||
      ids.some((key) => !['radio', 'bezel', 'climate', 'cluster', 'pedals'].includes(key)),
    displays: ids.some((key) => ['radio', 'climate', 'cluster', 'overhead', 'doorR'].includes(key)),
  };
}

// Restrict changes to this cabin, including when the model or another kit
// shares finishes such as rubber, glass and paint with the stock exterior.
export function applyCabinFinish(materials, palette, cfg) {
  const leather = leathersFor(cfg).find(([code]) => code === cfg.cabinTrim);
  for (const [name, [burgundy, shade]] of Object.entries(trimSurfaces)) {
    const m = materials.get(name);
    if (!m) continue;
    if (leather) m.color.set(leather[2]).multiplyScalar(shade);
    else if (cfg.cabinTrim === 'burgundy') m.color.setHex(burgundy);
    else m.color.setRGB(...palette[name][0]);
  }
  for (const key of displays) {
    const m = materials.get(key);
    if (!m) continue;
    const mode = cabinReading(cfg);
    const on =
      key === 'ip_frequencyOnly'
        ? mode === 'fm'
        : key === 'ip_clockOnly'
          ? sampleReading(cfg).shown.includes(':')
          : cfg.cabinLit !== false;
    const tint = ['ip_amberText', 'ip_warmText'].includes(key) ? key : 'ip_phosphor';
    m.color.setRGB(...palette[on ? tint : 'ip_ghost'][0]);
    m.emissive.setRGB(...palette[tint][0]);
    m.emissiveIntensity = on ? 0.87 : 0;
  }
}

// Only the named stock revision carries these original, periodic samples.
// Decode synchronously so first paint, captures and export always agree.
export function cabinTextures(meta) {
  const result = {};
  for (const [key, size] of [
    ['wood', 256],
    ['leather', 128],
  ]) {
    const data = meta.cabinFinishes?.[key];
    if (data?.size !== size) throw Error('Missing cabin finish · ' + key);
    const rgb = atob(data.pixels);
    const png = Uint8Array.from(atob(data.png), (c) => c.charCodeAt(0));
    if (rgb.length !== size * size * 3 || png.length < 24 || png[0] !== 137 || png[1] !== 80)
      throw Error('Invalid cabin finish · ' + key);
    const rgba = new Uint8Array(size * size * 4);
    for (let i = 0, j = 0; i < rgb.length; i += 3, j += 4) {
      rgba[j] = rgb.charCodeAt(i);
      rgba[j + 1] = rgb.charCodeAt(i + 1);
      rgba[j + 2] = rgb.charCodeAt(i + 2);
      rgba[j + 3] = 255;
    }
    const map = new DataTexture(rgba, size, size);
    map.name = key;
    map.userData.cabinPNG = png;
    map.wrapS = map.wrapT = RepeatWrapping;
    if (key === 'wood') map.colorSpace = SRGBColorSpace;
    map.generateMipmaps = true;
    map.magFilter = LinearFilter;
    map.minFilter = LinearMipmapLinearFilter;
    map.needsUpdate = true;
    result[key] = map;
  }
  return result;
}

export function cabinSurface(geo, m, textures) {
  const wood = m.name === 'ip_burl';
  if (!wood && !['trim_seat', 'trim_leather', 'trim_padtop', 'trim_hide', 'trim_insert'].includes(m.name))
    return;
  if (wood && !m.map) {
    m.map = textures.wood;
    m.color.multiplyScalar(1.26);
  }
  if (!wood) m.normalMap = textures.leather;
  applyGrainUV(geo, wood);
}

export function applyGrainUV(geo, wood) {
  const pos = geo.attributes.position;
  const uv = new Float32Array(pos.count * 2);
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i),
      y = pos.getY(i),
      z = pos.getZ(i);
    // Object coordinates keep the grain continuous across independent
    // parts of each inlay. The console lies flat and the stack is inclined.
    uv[i * 2] = wood ? x * 6.25 : (x + 0.17 * y - 0.81 * z) * 25;
    uv[i * 2 + 1] = wood ? (y > 0.7 ? y + 0.258 * z : z) * 6.25 : (-0.4 * x + 1.09 * y + 0.55 * z) * 25;
  }
  geo.setAttribute('uv', new BufferAttribute(uv, 2));
}
