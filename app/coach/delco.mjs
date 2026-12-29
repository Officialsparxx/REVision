// Silent faceplate demonstration. See the 1997 Buick manual, pp. 3-10 to 3-15 and 3-18.
import {poseCabinPart} from './cabin-pose.mjs';
// Illustrative channel memories, not reception data. FM uses tenths of MHz,
// AM uses kHz. Keep these integers to avoid floating-point display drift.
const presets = {
  FM1: [891, 927, 971, 995, 1033, 1067],
  FM2: [881, 911, 949, 987, 1025, 1079],
  AM: [560, 780, 890, 1000, 1200, 1520],
};
// A second bank demonstrates temporary AUTO SET without overwriting memories.
const automatic={
  FM1: [883,905,929,953,965,981],
  FM2: [989,1003,1017,1039,1051,1075],
  AM: [590,690,810,970,1210,1510],
};
const bands = Object.keys(presets);
const mediaKeys=['volume','ejectDisc','ejectTape','source','autoSet','wheelVol'];
const mediaLegends=['tapeIn','inside','discIn','side','play','track','rand','autoSet','sideA','sideB','nr'];
export const hasMediaControls=(receiver)=>receiver?.layout==='up0-3';
export const hasToneControl=(receiver)=>receiver?.layout==='up0-2'||hasMediaControls(receiver);
const defaultStation = { FM1: 971, FM2: 1025, AM: 780 };
const keys = [
  'power',
  'band',
  'seek',
  'tune',
  'hrs',
  'min',
  'recall',
  ...presets.AM.map((_, i) => 'preset' + (i + 1)),
];
const toneOrder = ['manual','class','pop','rock','jazz','talk','cw'];
export const knobNames = ['bass','treb','fade','bal'];
const panelKeys = ['scan', 'tone', ...knobNames];
const wheelKeys = ['wheelSeek','wheelScan'];
export const shapes = ['abcdef', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgecd', 'abc', 'abcdefg', 'abcdfg'];
const elements = ['manual', 'bandFM', 'bandAM', 'band1', 'band2'];
for (let cell = 0; cell < 4; cell++) for (const letter of 'abcdefg') elements.push(cell + letter);

export function validateReceiver(stock, meshes, wheel) {
  const receiver = stock.cabinRadio;
  if (!receiver) {
    if (stock.entries.some((row) => row.radioSegment)) throw Error('Missing Delco display layout.');
    return;
  }
  const media=hasMediaControls(receiver);
  const extended=hasToneControl(receiver);
  if(media&&(!Number.isFinite(receiver.wheelVol)||!Array.isArray(receiver.volumeCentreMM)||
      receiver.volumeCentreMM.length!==3||!receiver.volumeCentreMM.every(Number.isFinite)))
    throw Error('Invalid volume control datum.');
  if ((!extended && receiver.layout !== 'up0-1') || !Number.isFinite(receiver.rockerCentreMM))
    throw Error('Unknown Delco control layout.');
  if (extended && (!wheelKeys.every((k)=>Number.isFinite(receiver[k])) ||
      !Array.isArray(receiver.knobOffsetMM) || receiver.knobOffsetMM.length!==3 ||
      !receiver.knobOffsetMM.every(Number.isFinite) || Math.hypot(...receiver.knobOffsetMM)>12 ||
      Math.hypot(...receiver.knobOffsetMM)<1))
    throw Error('Invalid Delco knob travel or wheel control.');
  const allowed = extended ? [...keys,...panelKeys,...wheelKeys,...(media?mediaKeys:[])] : keys;
  const controls = new Set(allowed);
  const segments = new Set(extended ? [...elements, ...toneOrder.slice(1), 'scan',...(media?mediaLegends:[])] : elements);
  const rows = meshes ? [...meshes,...(wheel??[])].map((mesh)=>mesh.userData) : stock.entries;
  for (const row of rows) {
    const { radioSegment, cabinControl } = row;
    if (!radioSegment && !cabinControl) continue;
    const group = wheelKeys.includes(cabinControl)||cabinControl==='wheelVol' ? 'wheel' : 'radio';
    if (!meshes && row.group !== 'all|cabin.'+group+'|inside') throw Error('Misplaced Delco control.');
    if (cabinControl) {
      if (!allowed.includes(cabinControl) || radioSegment) throw Error('Unknown Delco control.');
      controls.delete(cabinControl);
    } else if (!segments.delete(radioSegment)) throw Error('Invalid or duplicate Delco segment.');
  }
  if (controls.size || segments.size) throw Error('Incomplete Delco controls or segments.');
}

export function cabinReading(cfg) {
  if (cfg.cabinLit === false || cfg.radioOff) return 'off';
  if(cfg.radio?.source==='tape'||cfg.radio?.source==='cd')return cfg.radio.source;
  return cfg.radioMode === 'fm' || cfg.radioMode === 'am'
    ? cfg.radio?.band === 'AM'
      ? 'am'
      : 'fm'
    : 'clock';
}

export function sampleReading(cfg) {
  const { band = 'FM1', hours = 10, minutes = 34, stations = defaultStation } = cfg.radio ?? {};
  const clock = hours + ':' + String(minutes).padStart(2, '0');
  const frequency = band === 'AM' ? String(stations[band]) : (stations[band] / 10).toFixed(1);
  const units = band === 'AM' ? 'kHz' : 'MHz';
  const mode = cabinReading(cfg);
  const radio = cfg.radio;
  const track=radio?.track??1;
  const seconds=radio?.seconds??0;
  const elapsed=Math.floor(seconds/60)+':'+String(seconds%60).padStart(2,'0');
  const shown=mode==='clock'||mode==='tape'?clock:mode==='cd'?(radio.elapsed?elapsed:String(track)):mode==='off'?'':frequency;
  const tone=radio?.tone??'manual';
  return { band, frequency, units, clock, mode, shown, tone: tone==='cw'?'C & W':tone.toUpperCase(),
    scanning: mode!=='off' && !!radio?.scan, extended: knobNames.filter((k)=>radio?.knobs?.[k]),
    loadedTape:!!radio?.tape,loadedDisc:!!radio?.disc,track,elapsed,showElapsed:!!radio?.elapsed,
    side:radio?.sideB?'B':'A',nr:radio?.nr!==false,random:!!radio?.random,transport:radio?.transport??'',
    selection:radio?.selection??1,volume:radio?.volume??1,autoSet:!!radio?.automatic?.[band.slice(0,2)] };
}

export function receiverControl(mesh, point, receiver) {
  const key = mesh?.userData.cabinControl;
  if (!key) return null;
  if(key==='volume')return 'power';
  if (wheelKeys.includes(key)||key==='wheelVol') {
    if (!Number.isFinite(receiver?.[key]) || !Number.isFinite(point?.y)) return null;
    const up = point.y*1000 >= receiver[key];
    if(key==='wheelVol')return up?'volUp':'volDown';
    if (key==='wheelScan') return up ? 'scan' : 'band';
    return up ? 'seekUp' : 'seekDown';
  }
  if (key === 'seek' || key === 'tune') {
    if (!receiver || !Number.isFinite(point?.y)) return null;
    // The car is in Y-up metres here. The switch centre is stored in native mm.
    return key + (1000 * point.y >= receiver.rockerCentreMM ? 'Up' : 'Down');
  }
  return key;
}

// Only example stations are in the scan bank. Changes last until reset or a car switch.
function selectPreset(radio, index) {
  const {band}=radio;
  if(radio.automatic?.[band.slice(0,2)]){
    radio.stations[band]=automatic[band][index];
    radio.tone='manual';
    return;
  }
  const saved=radio.memory?.[band]?.[index];
  radio.stations[band]=saved?.station??presets[band][index];
  radio.tone=saved?.tone??'manual';
}

// There is no audio, clock or running transport. These controls inspect
// sample readings. Track order and the seek increment are illustrative.
const program=[1,2,3,4,5,6,7,8,9,10,11,12];
const shuffled=[1,10,4,8,3,12,5,11,9,2,7,6];
function cassetteKey(radio,key) {
  if(key===1||key===2) {
    radio.selection=Math.max(1,(radio.selection??1)+(key===1?-1:1));
    delete radio.transport;
  }else if(key===3||key===4){
    const move=key===3?'Rewind':'Fast forward';
    radio.transport=radio.transport===move?'':move;
  }else if(key===5){
    radio.sideB=!radio.sideB;
    radio.selection=1;
    delete radio.transport;
  }else if(key===6)radio.nr=radio.nr===false;
  else return false;
  return true;
}

function discKey(radio,key) {
  if(key===1||key===2) {
    const order=radio.random?shuffled:program;
    const current=order.indexOf(radio.track??1);
    // After eight seconds PREV first returns to the start of this track.
    if(key===2||(radio.seconds??0)<=8)
      radio.track=order[(current+order.length+(key===2?1:-1))%order.length];
    radio.seconds=0;
    radio.elapsed=false;
  } else if(key===3||key===4) {
    radio.seconds=Math.min(5999,Math.max(0,(radio.seconds??0)+(key===3?-10:10)));
    radio.elapsed=true;
  }else if(key===6)radio.random=!radio.random;
  else return false;
  delete radio.recallTrack;
  return true;
}

function mediaAction(cfg,radio,action) {
  const {source}=radio;
  if(action==='volUp'||action==='volDown'){
    radio.volume=Math.min(20,Math.max(0,(radio.volume??1)+(action==='volUp'?1:-1)));
    return true;
  }
  if(action==='photo') {
    Object.assign(radio,{band:'FM1',hours:10,minutes:34,tone:'manual',tape:true,volume:1});
    delete radio.source;
    delete radio.disc;
    delete radio.automatic;
    delete radio.knobs;
    cfg.radioMode='clock';
  }else if(action==='loadTape'){
    if(radio.tape)return false;
    Object.assign(radio,{tape:true,source:'tape',sideB:false,nr:true,selection:1});
  }else if(action==='loadDisc'){
    if(radio.disc)return false;
    Object.assign(radio,{disc:true,source:'cd',track:1,seconds:0,elapsed:false,random:false});
  }else if(action==='ejectTape'||action==='ejectDisc'){
    const tape=action==='ejectTape';
    if(!(tape?radio.tape:radio.disc))return false;
    if(tape) {
      for(const key of ['tape','sideB','selection','nr'])delete radio[key];
    }else{
      for(const key of ['disc','track','seconds','elapsed','random'])delete radio[key];
    }
    if(source===(tape?'tape':'cd'))delete radio.source;
  }else if(action==='source'){
    if(!radio.tape&&!radio.disc)return false;
    radio.source=radio.tape&&(source!=='tape'||!radio.disc)?'tape':'cd';
  }else if(action==='autoSet'&&!source){
    const band=radio.band.slice(0,2);
    radio.automatic??={};
    radio.automatic[band]=!radio.automatic[band];
    selectPreset(radio,0);
    cfg.radioMode=band==='AM'?'am':'fm';
  }else if(source) {
    if(action==='band'){
      delete radio.source;
      cfg.radioMode=radio.band==='AM'?'am':'fm';
    }else if(action==='recall'&&source==='cd'){
      radio.elapsed=!!radio.recallTrack;
      radio.recallTrack=!radio.recallTrack;
      return true;
    }else{
      const key=action==='seekUp'?2:action==='seekDown'?1:
        /^preset[1-6]$/.test(action)?Number(action.at(-1)):null;
      return source==='tape'?cassetteKey(radio,key):discKey(radio,key);
    }
  }else return false;
  delete radio.scan;
  delete radio.transport;
  delete radio.recallTrack;
  return true;
}

export function changeReading(cfg, action) {
  if (action === 'reset') {
    delete cfg.radio;
    delete cfg.radioMode;
    delete cfg.radioOff;
    cfg.cabinLit = true;
    return true;
  }
  const mode = cabinReading(cfg);
  if (action === 'power') {
    if(cfg.radio) delete cfg.radio.scan;
    cfg.radioOff = mode !== 'off';
    cfg.cabinLit = true;
    return true;
  }
  if (mode === 'off') return false;
  const radio = cfg.radio ?? { band: 'FM1', stations: { ...defaultStation }, hours: 10, minutes: 34 };
  if(action!=='tone'&&!knobNames.includes(action)){
    if(mediaAction(cfg,radio,action)) {
      cfg.radio=radio;
      return true;
    }
    if(radio.source)return false;
  }
  if(action==='scanNext' && !radio.scan) return false;
  if(action==='scan' || action==='scanNext'){
    if(action==='scan' && radio.scan){
      delete radio.scan;
      return true;
    }
    radio.scan=(radio.scan??0)%6+1;
    selectPreset(radio,radio.scan-1);
    cfg.radio=radio;
    cfg.radioMode=radio.band==='AM'?'am':'fm';
    return true;
  }
  if (action==='tone'||knobNames.includes(action)) {
    if(action==='tone') radio.tone=toneOrder[(toneOrder.indexOf(radio.tone??'manual')+1)%toneOrder.length];
    else {
      radio.knobs??={};
      radio.knobs[action]=!radio.knobs[action];
      if (action==='bass'||action==='treb') radio.tone='manual';
    }
    cfg.radio=radio;
    return true;
  }
  if(/^store[1-6]$/.test(action)){
    delete radio.scan;
    const {band}=radio;
    if(radio.automatic?.[band.slice(0,2)])return false;
    radio.memory??={};
    radio.memory[band]??={};
    radio.memory[band][Number(action.at(-1))-1]={station:radio.stations[band],tone:radio.tone??'manual'};
    cfg.radio=radio;
    return true;
  }
  if (action === 'recall') {
    delete radio.scan;
    cfg.radioMode = mode === 'clock' ? (radio.band === 'AM' ? 'am' : 'fm') : 'clock';
    return true;
  }
  if (action === 'hrs' || action === 'min') {
    if (action === 'hrs') radio.hours = (radio.hours % 12) + 1;
    else radio.minutes = (radio.minutes + 1) % 60;
    cfg.radioMode = 'clock';
  } else {
    const { band, stations } = radio;
    const up = action.endsWith('Up');
    const station = stations[band];
    if (action === 'band') radio.band = bands[(bands.indexOf(band) + 1) % bands.length];
    else if (/^preset[1-6]$/.test(action)) selectPreset(radio, Number(action.at(-1)) - 1);
    else if (action === 'tuneUp' || action === 'tuneDown') {
      const [lo, hi, step] = band === 'AM' ? [540, 1700, 10] : [881, 1079, 2];
      const next = station + (up ? step : -step);
      stations[band] = next > hi ? lo : next < lo ? hi : next;
    } else if (action === 'seekUp' || action === 'seekDown') {
      // Each sample bank supplies six illustrative stations. No signal scan.
      const list = (radio.automatic?.[band.slice(0,2)]?automatic:presets)[band];
      stations[band] = up
        ? (list.find((n) => n > station) ?? list[0])
        : (list.findLast((n) => n < station) ?? list.at(-1));
    } else return false;
    cfg.radioMode = radio.band === 'AM' ? 'am' : 'fm';
  }
  delete radio.scan;
  cfg.radio = radio;
  return true;
}

function poseKnob(geometry,open,offsetMM) {
  poseCabinPart(geometry,open ? 'extended' : null, {offsetMM});
}

function turnVolume(geometry,reading,receiver){
  poseCabinPart(geometry,reading===1 ? null : reading, {
    pivotMM:receiver.volumeCentreMM,
    axis:receiver.knobOffsetMM,
    angle:(1-reading)*Math.PI/15,
  });
}

export function applyReceiver(meshes, materials, cfg, receiver) {
  const { mode, band, shown, loadedTape,loadedDisc,showElapsed,side,nr,random,autoSet,volume } = sampleReading(cfg);
  const digits = shown.replace(/[.:]/, '').padStart(4, ' ');
  const lit = new Set();
  if (mode !== 'off') {
    lit.add(cfg.radio?.tone??'manual');
    if(cfg.radio?.scan)lit.add('scan');
    if(loadedTape)lit.add('tapeIn');
    if(loadedTape && mode!=='tape')lit.add('inside');
    if(loadedDisc)lit.add('discIn');
    if(mode==='tape'){
      lit.add('side');
      lit.add('side'+side);
      if(nr)lit.add('nr');
    }else if(mode==='cd'){
      lit.add('play');
      if(!showElapsed)lit.add('track');
      if(random)lit.add('rand');
    }else{
      if(autoSet)lit.add('autoSet');
      lit.add('band' + band.slice(0, 2));
      if (band !== 'AM') lit.add('band' + band[2]);
    }
    for (const [cell, digit] of [...digits].entries()) {
      for (const letter of shapes[digit] ?? '') lit.add(cell + letter);
    }
  }
  for (const mesh of meshes) {
    const key = mesh.userData.radioSegment;
    if (!key) {
      const id=mesh.userData.cabinControl;
      if(hasMediaControls(receiver)&&id==='volume') turnVolume(mesh.geometry,volume,receiver);
      if(hasToneControl(receiver)&&knobNames.includes(id))
        poseKnob(mesh.geometry,!!cfg.radio?.knobs?.[id],receiver.knobOffsetMM);
      continue;
    }
    const color = /^[0-3]/.test(key) ? 'ip_phosphor' : 'ip_amberText';
    const finish = materials.get(lit.has(key) ? color : 'ip_ghost');
    if (!finish) throw Error('Missing Delco display finish.');
    mesh.material = finish;
  }
}
