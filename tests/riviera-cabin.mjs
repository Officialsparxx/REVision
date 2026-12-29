import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { gunzipSync } from 'node:zlib';
import { BufferGeometry, Float32BufferAttribute, MeshStandardMaterial } from 'three';
import {applyStorage, selectStorage, storageAction, storageChoices} from '../app/coach/console-storage.mjs';
import { adjustClimate, climateReading, climateControl, validateClimate } from '../app/coach/comfort.mjs';
import { makeAssetStore } from '../app/library.mjs';
import { geometryRowBytes } from '../app/native-geometry.mjs';
import { bodyFile, exportBody } from '../app/coach/detail-export.mjs';
import { poseBody } from '../app/coach/detail-motion.mjs';
import { changeReading, receiverControl, sampleReading, validateReceiver } from '../app/coach/delco.mjs';
import { isolateBody, showBody } from '../app/coach/detail-parts.mjs';
import {
  applyCabinFinish,
  cabinCaption,
  cabinPart,
  cdParts,
  cdRevision,
  supportsCD95,
  supportsTape95,
  chooseStack,
  interiorViews,
  tapeParts,
  tapeRevision,
  cabinOptions,
  cabinParts,
  cabinReading,
  cabinRevision,
  cabinSelection,
  cabinTextures,
  cabinViews,
  recallReading,
  validateCabin,
} from '../app/coach/riviera-cabin.mjs';

const ids = Object.keys(cabinParts);
const keys = ids.map((id) => 'all|cabin.' + id + '|inside');
const entries = keys.map((group) => ({ group }));
const named = { cabin: cabinRevision, entries };
const cdKeys = Object.keys(cdParts).map((id) => 'all|cabin95.' + id + '|inside');
const cdExample = {
  ...named,
  cabin1995: cdRevision,
  entries: [...entries, ...cdKeys.map((group) => ({ group }))],
};
const tapeKeys = ['all|cabin.media|inside','all|cabin95t.radio|inside','all|cabin95t.media|inside'];
const tapeExample = {
  ...cdExample, cabin1995Tape:tapeRevision,
  entries:[...cdExample.entries,...tapeKeys.map(group=>({group}))],
};
const earlyCar = { year: 1995, make: 'Buick', model: 'Riviera', origin: 'US' };
const earlyVariant = { body: 'Coupe', trim: 'Supercharged' };
const legacy = { group: 'all|body|inside' };
const cfg = { style: 'stock', paint: 3, hidden: new Set(), spoiler: true };
validateCabin({ entries: [legacy] });
validateCabin(named);
validateCabin(cdExample);
validateCabin(tapeExample);
assert.throws(()=>validateCabin({...tapeExample,cabin1995Tape:'future'}), /1995/);
assert.throws(()=>validateCabin({...tapeExample,cabin1995Tape:undefined}), /Unexpected/);
assert.throws(()=>validateCabin({...named,cabin1995Tape:tapeRevision}), /missing shared/);
for (const key of tapeKeys)
  assert.throws(()=>validateCabin({...tapeExample, entries:tapeExample.entries.filter(e=>e.group!==key)}), /Missing cabin/);
assert.throws(() => validateCabin({ ...cdExample, cabin1995: 'unknown' }), /1995/);
assert.throws(() => validateCabin({ ...cdExample, cabin1995: undefined }), /Unexpected/);
assert.throws(() => validateCabin({ ...named, cabin1995: cdRevision }), /Missing cabin/);
assert.throws(
  () => validateCabin({ ...cdExample, entries: cdExample.entries.slice(0, -1) }),
  /Missing cabin/
);
assert.throws(
  () =>
    validateCabin({ ...cdExample, entries: [...cdExample.entries, { group: 'all|cabin95.console|inside' }] }),
  /Unexpected/
);
assert(supportsCD95(cdExample, earlyCar, earlyVariant));
assert(supportsTape95(tapeExample, earlyCar, earlyVariant));
assert(!supportsTape95(cdExample, earlyCar, earlyVariant));
assert(!supportsTape95(tapeExample, {...earlyCar,year:1997}, earlyVariant));
assert(!supportsTape95(tapeExample, earlyCar, {...earlyVariant,trim:'Base'}));
assert(!supportsCD95(named, earlyCar, earlyVariant));
for (const patch of [
  { year: 1996 },
  { record: {} },
  { make: 'Oldsmobile' },
  { origin: 'CA' },
  { model: 'Park Avenue' },
])
  assert(!supportsCD95(cdExample, { ...earlyCar, ...patch }, earlyVariant));
for (const patch of [{ trim: 'Base' }, { body: 'Sedan' }])
  assert(!supportsCD95(cdExample, earlyCar, { ...earlyVariant, ...patch }));
const earlyCfg = { ...cfg, cabin95: true, isolated: 'inside', cabinView: 'radio' };
assert.equal(cabinCaption(earlyCfg, true), '1995 · Delco AM/FM and CD');
assert.equal(cabinCaption({ ...earlyCfg, cabinView: 'seats' }, true), '1997 cabin · Front buckets');
assert.match(cabinCaption({ ...earlyCfg, cabinView: 'cockpit' }, true), /1997 cabin · 1995 CD stack/);
assert.equal(cabinOptions(cabinViews.bezel, earlyCfg).trim, true);
assert.equal(cabinOptions(cabinViews.bezel).trim, false);
assert(!bodyFile(earlyCar, earlyVariant, { ...earlyCfg, cabinView: 'seats' }, true).includes('1995-CD'));
assert(bodyFile(earlyCar, earlyVariant, earlyCfg, true).includes('1995-CD'));
const tapeCfg={...earlyCfg, cabin95:'tape',cabinView:'media'};
assert.equal(cabinCaption(tapeCfg,true),'1995 · Console CD player');
assert.equal(cabinSelection(tapeCfg).label,tapeParts.media);
assert(bodyFile(earlyCar,earlyVariant,tapeCfg,true).includes('1995-Tape'));
assert(!bodyFile(earlyCar,earlyVariant,{...tapeCfg,cabinView:'bench'},true).includes('1995-Tape'));
for (const [id,expected] of [
  ['media',['cabin95t.media']],
  ['split',['cabin95t.radio','cabin95t.media','cabin95.climate','cabin95.bezel']],
  ['shifter',['cabin.console','cabin95t.media']],
  ['stack',['cabin95t.radio','cabin95.climate','cabin95.bezel']],
]) {
  tapeCfg.cabinView=id;
  const shown=tapeExample.entries.map(({group})=>group.split('|')[1]).filter(motion=>
    showBody({zone:'all',motion,piece:'inside'},tapeCfg,true));
  assert.deepEqual(new Set(shown),new Set(expected));
}
tapeCfg.cabinView='media';
chooseStack(tapeCfg,true);
assert.equal(tapeCfg.cabinView,'stack');
assert.equal(tapeCfg.cabin95,true);
chooseStack(tapeCfg,false);
assert(!tapeCfg.cabin95);
assert.throws(()=>cabinSelection({...tapeCfg,cabinView:'split'}), /Unknown/);
for (const group of cdExample.entries) {
  const [zone, motion, piece] = group.group.split('|');
  const part = cabinPart(motion);
  assert.equal(showBody({ zone, motion, piece }, earlyCfg, true), motion === 'cabin95.radio');
  assert.equal(showBody({ zone, motion, piece }, cfg, false), motion === 'cabin.' + part);
}
assert.throws(() => validateCabin({ entries }), /revision/);
assert.throws(() => validateCabin({ ...named, cabin: 'unknown' }), /revision/);
assert.throws(() => validateCabin({ ...named, entries: [...entries, legacy] }), /duplicate/);
assert.throws(
  () => validateCabin({ ...named, entries: [...entries, { group: 'all|cabin.radio|shell' }] }),
  /Unexpected/
);
assert.throws(() => validateCabin({ ...named, entries: entries.slice(1) }), /Missing cabin/);
assert.throws(() => validateCabin(named, new Map()), /Missing cabin/);
assert.throws(() => cabinSelection({ isolated: 'inside', cabinView: 'constructor' }), /Unknown/);
assert.equal(cabinSelection({ isolated: null, cabinView: 'radio' }), null);
assert.deepEqual(cabinOptions(cabinViews.radio), { trim: false, displays: true });
assert.deepEqual(cabinOptions(cabinViews.seats), { trim: true, displays: false });
const recall = { userData: { cabinControl: 'recall' } };
assert.equal(cabinReading({}), 'clock');
assert.equal(recallReading(recall, {}), 'fm');
assert.equal(recallReading(recall, { radioMode: 'fm' }), 'clock');
assert.equal(recallReading(recall, { cabinLit: false }), null);
assert.equal(recallReading(undefined, {}), null);
assert.equal(recallReading({ userData: {} }, {}), null);

function checkRadio() {
  const config = {};
  function press(key, reading) {
    assert.equal(changeReading(config, key), true);
    assert.equal(sampleReading(config).shown, reading);
  }
  assert.equal(sampleReading(config).shown, '10:34');
  assert.equal(changeReading(config, 'missing'), false);
  press('recall', '97.1');
  press('tuneUp', '97.3');
  press('seekDown', '97.1');
  press('preset6', '106.7');
  press('seekUp', '89.1');
  press('band', '102.5');
  press('preset1', '88.1');
  press('tuneDown', '107.9');
  press('tuneUp', '88.1');
  press('band', '780');
  press('tuneUp', '790');
  assert.equal(cabinReading(config), 'am');
  press('recall', '10:34');
  press('hrs', '11:34');
  press('hrs', '12:34');
  press('hrs', '1:34');
  for (let i = 35; i <= 60; i++) press('min', '1:' + String(i % 60).padStart(2, '0'));
  press('recall', '790');
  for (let i = 0; i < 25; i++) press('tuneDown', String(780 - i * 10));
  press('tuneDown', '1700');
  press('tuneUp', '540');
  press('power', '');
  assert.equal(changeReading(config, 'band'), false);
  press('power', '540');
  press('band', '89.1');
  press('reset', '10:34');
  const rocker = { userData: { cabinControl: 'tune' } };
  assert.equal(receiverControl(rocker, { y: 0.91 }, { rockerCentreMM: 840 }), 'tuneUp');
  assert.equal(receiverControl(rocker, { y: 0.73 }, { rockerCentreMM: 840 }), 'tuneDown');
  assert.equal(receiverControl(rocker, null, { rockerCentreMM: 840 }), null);
  assert.throws(() => validateReceiver({ entries: [{ radioSegment: '2c' }] }), /Missing Delco/);
  assert.throws(
    () => validateReceiver({ cabinRadio: { layout: 'up0-1', rockerCentreMM: 840 }, entries: [] }),
    /Incomplete/
  );
}
checkRadio();

function checkMedia(){
  const state={};
  const push=(id)=>{assert.equal(changeReading(state,id),true,id);return sampleReading(state);};
  assert(!changeReading(state,'ejectDisc'));
  assert(!changeReading(state,'source'));
  assert.equal(push('photo').shown,'10:34');
  assert.equal(sampleReading(state).loadedTape,true);
  assert.equal(sampleReading(state).mode,'clock');
  assert.equal(push('source').mode,'tape');
  assert.equal(push('preset5').side,'B');
  assert.equal(push('preset6').nr,false);
  assert.equal(push('seekUp').selection,2);
  assert.equal(push('preset1').selection,1);
  assert.equal(push('preset4').transport,'Fast forward');
  assert.equal(push('preset4').transport,'');
  assert.equal(push('preset3').transport,'Rewind');
  assert.equal(push('band').band,'FM1');
  assert.equal(push('loadDisc').mode,'cd');
  assert.equal(push('band').mode,'fm');
  assert.equal(push('source').mode,'tape');
  assert.equal(push('source').mode,'cd');
  assert(!changeReading(state,'store2'));
  assert(!changeReading(state,'preset5'));
  assert.equal(push('preset2').track,2);
  assert.equal(push('preset4').shown,'0:10');
  assert.equal(push('preset1').track,2);
  assert.equal(push('preset1').track,1);
  assert.equal(push('recall').shown,'1');
  assert.equal(push('recall').shown,'0:00');
  assert.equal(push('preset6').random,true);
  assert.equal(push('seekUp').shown,'10');
  assert.equal(push('power').mode,'off');
  assert.equal(push('power').shown,'10');
  assert.equal(push('ejectTape').mode,'cd');
  assert.equal(sampleReading(state).loadedTape,false);
  assert.equal(push('ejectDisc').mode,'fm');
  assert(!changeReading(state,'source'));
  push('reset');
  push('tone');
  push('tuneUp');
  push('store1');
  assert.equal(push('autoSet').shown,'88.3');
  assert(!changeReading(state,'store1'));
  assert.equal(push('band').autoSet,true);
  assert.equal(push('preset6').shown,'107.5');
  assert.equal(push('band').autoSet,false);
  assert.equal(push('band').autoSet,true);
  const saved=push('autoSet');
  assert.equal(saved.shown,'97.3');
  assert.equal(saved.tone,'CLASS');
  assert.equal(push('volDown').volume,0);
  for(let i=0;i<25;i++)push('volUp');
  assert.equal(sampleReading(state).volume,20);
  assert.equal(push('reset').volume,1);
  assert.equal(receiverControl({userData:{cabinControl:'volume'}}),'power');
  assert.equal(receiverControl({userData:{cabinControl:'wheelVol'}},{y:.925},{wheelVol:894}),'volUp');
  assert.equal(receiverControl({userData:{cabinControl:'wheelVol'}},{y:.862},{wheelVol:894}),'volDown');
}

function checkPassenger(){
  const state={};
  function push(id){
    assert(adjustClimate(state,id),id);
    return climateReading(state);
  }
  assert.equal(push('warmer').passenger,5);
  assert.equal(push('warmer').passenger,5);
  for(let i=0;i<12;i++)push('cooler');
  assert.equal(climateReading(state).passenger,-5);
  assert.equal(push('airUp').air,'Floor');
  assert.equal(push('airUp').air,'Floor and mid');
  assert.equal(push('airUp').air,'Mid');
  assert.equal(push('airUp').air,'Windshield and floor');
  assert.equal(push('airUp').air,'Floor');
  assert(push('vent').vent);
  assert(!adjustClimate(state,'recirc'));
  push('vent');
  assert(push('recirc').recirc);
  assert.equal(push('front').recirc,false);
  assert(!adjustClimate(state,'recirc'));
  assert.equal(push('airDown').air,'Floor');
  push('front');
  assert.equal(push('airUp').air,'Windshield and floor');
  assert.equal(push('off').passenger,null);
  assert.equal(climateReading(state).off,false);
  assert(push('off').off);
  assert.equal(climateReading(state).fan,0);
  assert.equal(climateReading(state).shown,'34');
  assert(push('rear').rear);
  assert(push('auto').auto);
  assert.equal(push('warmer').passenger,1);
  const knob={userData:{climateControl:'passenger'}};
  const meta={layout:'comfort-2',passengerCentreMM:[-730,755,527],passengerRight:[0,0,-1]};
  assert.equal(climateControl(knob,{x:-.73,y:.755,z:.549},meta),'cooler');
  assert.equal(climateControl(knob,{x:-.73,y:.755,z:.51},meta),'warmer');
  assert.equal(climateControl(knob,{y:.756},meta),null);
}

checkMedia();
checkPassenger();

function checkFaceControls(){
  const config={};
  const press=(id)=>assert(changeReading(config,id),id);
  for(const tone of ['CLASS','POP','ROCK','JAZZ','TALK','C & W','MANUAL']){
    press('tone');
    assert.equal(sampleReading(config).tone,tone);
  }
  press('tuneUp');
  press('tone');
  press('store3');
  press('preset6');
  assert.equal(sampleReading(config).tone,'MANUAL');
  press('preset3');
  assert.equal(sampleReading(config).shown,'97.3');
  assert.equal(sampleReading(config).tone,'CLASS');
  press('scan');
  assert.equal(sampleReading(config).scanning,true);
  for(const value of ['92.7','97.3','99.5','103.3','106.7','89.1']){
    press('scanNext');
    assert.equal(sampleReading(config).shown,value);
  }
  press('scan');
  assert(!changeReading(config,'scanNext'));
  press('band');
  press('preset3');
  assert.equal(sampleReading(config).shown,'94.9');
  for (const id of ['bass','treb','fade','bal']){
    press(id);
    assert.deepEqual(sampleReading(config).extended,[id]);
    press(id);
    assert.deepEqual(sampleReading(config).extended,[]);
  }
  press('scan');
  press('power');
  assert(!sampleReading(config).scanning);
  press('power');
  assert(!changeReading(config,'scanNext'));
  press('reset');
  press('preset3');
  assert.equal(sampleReading(config).shown,'97.1');
  const control=(id,y)=>receiverControl({userData:{cabinControl:id}},{y},{wheelSeek:875,wheelScan:840});
  assert.equal(control('wheelSeek',.882),'seekUp');
  assert.equal(control('wheelSeek',.861),'seekDown');
  assert.equal(control('wheelScan',.852),'scan');
  assert.equal(control('wheelScan',.831),'band');
  assert.throws(()=>validateReceiver({cabinRadio:{layout:'up0-2',rockerCentreMM:840,knobOffsetMM:[0,0,NaN]}}),/travel/);
}

function checkComfort(){
  const config={};
  const press=(id)=>assert(adjustClimate(config,id),id);
  assert.equal(climateReading(config).shown,'34');
  press('wheelTempUp');
  assert.equal(climateReading(config).shown,'75');
  press('wheelTempUp');
  assert.equal(climateReading(config).shown,'76');
  for (let i=0;i<40;i++)press('tempDown');
  assert.equal(climateReading(config).temperature,60);
  for (let i=0;i<40;i++)press('tempUp');
  assert.equal(climateReading(config).temperature,90);
  press('fanUp');
  assert.equal(climateReading(config).fan,4);
  assert(!climateReading(config).auto);
  for(let i=0;i<9;i++)press('fanUp');
  assert.equal(climateReading(config).fan,7);
  for(let i=0;i<9;i++)press('fanDown');
  assert.equal(climateReading(config).fan,1);
  press('auto');
  assert.equal(climateReading(config).shown,'34');
  assert(climateReading(config).auto);
  press('showSetting');
  assert.equal(climateReading(config).shown,'90');
  config.cabinLit=false;
  assert(!adjustClimate(config,'tempDown'));
  assert.equal(climateReading(config).shown,'');
  const up=(key,y)=>climateControl({userData:{climateControl:key}},{y},{wheelTemp:845,rockerCentreMM:900});
  assert.equal(up('fan',.894),'fanDown');
  assert.equal(up('temp',.915),'tempUp');
  assert.equal(up('wheelTemp',.852),'wheelTempUp');
  assert.throws(()=>validateClimate({entries:[{climateSegment:'auto'}]}),/Missing/);
  assert.throws(()=>validateClimate({entries:[],cabinClimate:{layout:'comfort-1',rockerCentreMM:1,wheelTemp:1}}),/Incomplete/);
}
checkFaceControls();
checkComfort();

const materials = new Map(
  ['trim_leather', 'ip_phosphor', 'ip_clockOnly', 'ip_frequencyOnly', 'paint'].map((name) => [
    name,
    new MeshStandardMaterial(),
  ])
);
const palette = {
  trim_leather: [[0.23, 0.24, 0.25]],
  ip_phosphor: [[0.2, 0.76, 0.42]],
  ip_ghost: [[0.02, 0.03, 0.04]],
};
applyCabinFinish(materials, palette, { cabinTrim: 'burgundy', cabinLit: false });
assert.equal(materials.get('trim_leather').color.getHex(), 0x723339);
assert.equal(materials.get('ip_phosphor').emissiveIntensity, 0);
assert.deepEqual(materials.get('ip_phosphor').color.toArray(), palette.ip_ghost[0]);
assert.equal(materials.get('paint').color.getHex(), 0xffffff);
applyCabinFinish(materials, palette, {});
assert.deepEqual(materials.get('trim_leather').color.toArray(), palette.trim_leather[0]);
assert.deepEqual(materials.get('ip_phosphor').color.toArray(), palette.ip_phosphor[0]);
for (const [mode, lit, clock, frequency] of [
  ['clock', true, true, false],
  ['fm', true, false, true],
  ['fm', false, false, false],
  ['clock', false, false, false],
  ['clock', true, true, false],
]) {
  applyCabinFinish(materials, palette, { radioMode: mode, cabinLit: lit });
  for (const [key, active] of [
    ['ip_clockOnly', clock],
    ['ip_frequencyOnly', frequency],
    ['ip_phosphor', lit],
  ]) {
    const m = materials.get(key);
    assert.equal(m.emissiveIntensity > 0, active);
    assert.deepEqual(m.color.toArray(), palette[active ? 'ip_phosphor' : 'ip_ghost'][0]);
  }
}
assert.throws(() => cabinTextures({}), /Missing cabin finish/);
assert.throws(
  () => cabinTextures({ cabinFinishes: { wood: { size: 256, pixels: '', png: '' } } }),
  /Invalid cabin finish/
);

for (const style of ['stock', 'cut', 'wide'])
  for (const shared of [false, true]) {
    cfg.style = style;
    isolateBody(cfg, shared, 'inside');
    for (const [id, view] of Object.entries(cabinViews)) {
      cfg.cabinView = id;
      assert.equal(cabinSelection(cfg), view);
      assert(view.eye.concat(view.target).every(Number.isFinite) && view.width > 0 && view.height > 0);
      const parts = ids.filter((id) =>
        showBody({ zone: 'all', motion: 'cabin.' + id, piece: 'inside' }, cfg, shared)
      );
      assert.deepEqual(new Set(parts), new Set(view.parts ?? ids));
      assert(!showBody({ zone: 'all', motion: 'body', piece: 'shell' }, cfg, shared));
    }
    isolateBody(cfg, shared, 'all');
    assert(!cfg.cabinView);
    assert(showBody({ zone: 'all', motion: 'body', piece: 'inside' }, cfg, shared));
  }
console.log(
  'Cabin revisions, finish isolation and ' +
    Object.keys(cabinViews).length +
    ' views on six body configurations OK.'
);

// Use synthetic positions so the source-only checks exercise both layouts
// without distributing the reference assembly.
function exerciseStorage() {
  const state = {style:'stock', paint:3, hidden:new Set(),spoiler:true};
  const tags = ['lid','cups','shutter','drawer','tray1','tray2','tray3','tray4'];
  const poses = Object.fromEntries(tags.map(tag=>[tag,{
    action:['shutter','drawer'].includes(tag)?'ash':tag,
    pivotMM:[50,100,200], offsetMM:[100,200,-100],angleDeg:90
  }]));
  const sample = {
    ...named,
    cabinStorage:{layout:'floor-1',poses},
    entries:[...named.entries,...[...tags,'release'].map(storageControl=>({group:'all|cabin.console|inside',storageControl}))]
  };
  validateCabin(sample);
  const earlier={...sample,...tapeExample,entries:[...tapeExample.entries,...sample.entries.filter(e=>e.storageControl).map(e=>e.storageControl.startsWith('tray')?{...e,group:'all|cabin.media|inside'}:e)]};
  validateCabin(earlier);
  assert.throws(()=>validateCabin({...sample,cabinStorage:null}),/console/);
  assert.throws(()=>validateCabin({...sample,entries:sample.entries.slice(0,-1)}),/console/);
  assert.throws(()=>validateCabin({...sample,cabinStorage:{...sample.cabinStorage,layout:'future'}}),/console/);
  assert.throws(()=>validateCabin({...sample,cabinStorage:{...sample.cabinStorage,poses:{...poses,drawer:{...poses.drawer,pivotMM:[1,2,NaN]}}}}),/pose/);
  assert.throws(()=>validateCabin({...earlier,entries:[...earlier.entries,{group:'all|cabin95t.media|inside',storageControl:'tray1'}]}),/console/);
  assert(!interiorViews(state,named).trays);
  assert(interiorViews(state,sample).trays);
  assert(!selectStorage(state,'unknown'));
  assert(!selectStorage(state,undefined));
  assert(!state.consolePose);
  assert(selectStorage(state,'tray1'));
  chooseStack(state,'tape');
  assert(!state.consolePose);
  assert(!interiorViews(state,earlier).trays);
  assert(!selectStorage(state,'tray1'));
  assert(!selectStorage(state,'constructor'));
  assert(storageChoices(state).includes('lid'));
  const geo = new BufferGeometry();
  geo.setAttribute('position',new Float32BufferAttribute([.05,.15,.2],3));
  geo.setAttribute('normal',new Float32BufferAttribute([0,1,0],3));
  const lid={geometry:geo,userData:{storageControl:'lid'}};
  const {position,normal}=geo.attributes;
  const saved=position.array.slice();
  assert.equal(storageAction(lid),'lid');
  assert.equal(storageAction({userData:{storageControl:'release'}}),'lid');
  assert.equal(storageAction(null),null);
  for(let i=0;i<25;i++){
    selectStorage(state,'lid');
    applyStorage([lid],state,sample.cabinStorage);
    assert(Math.abs(position.getX(0)-.15)<1e-6);
    assert(Math.abs(position.getY(0)-.30)<1e-6);
    assert(Math.abs(position.getZ(0)-.15)<1e-6);
    assert(Math.abs(normal.getZ(0)-1)<1e-6);
    assert(Math.abs(geo.boundingBox.min.y-.30)<1e-6);
    selectStorage(state,'lid');
    applyStorage([lid],state,sample.cabinStorage);
    assert.deepEqual(position.array,saved);
    assert.deepEqual([...normal.array],[0,1,0]);
  }
}
exerciseStorage();

// Optionally read real packs. No staged data or application-specific digests
// are required by the source-only tests.
const [folder, baseline] = process.argv.slice(2);
function load(path, name = 'stock') {
  const meta = JSON.parse(readFileSync(join(path, name + '.json')));
  const bytes = gunzipSync(readFileSync(join(path, name + '.gz')));
  assert.equal(bytes.length, meta.bytes);
  return { meta, bytes };
}

function verifyPreserved(candidate, old) {
  const rows = ({ meta, bytes }, exclude) => {
    let offset = 0;
    const kept = [];
    for (const row of meta.entries) {
      const start = offset;
      offset += geometryRowBytes(row);
      if (!exclude(row)) kept.push([row, bytes.subarray(start, offset)]);
    }
    assert.equal(offset, meta.bytes);
    return kept;
  };
  const exterior = rows(candidate, (r) => r.group.endsWith('|inside'));
  const prior = rows(
    old,
    (r) => r.group.endsWith('|inside') || (r.mat === 'lining' && r.group === 'all|body|shell')
  );
  assert.equal(exterior.length, prior.length);
  for (const [i, [row, data]] of prior.entries()) {
    assert.deepEqual(exterior[i][0], row);
    assert(data.equals(exterior[i][1]), 'Changed geometry in ' + row.group);
    assert.deepEqual(candidate.meta.palette[row.mat], old.meta.palette[row.mat]);
  }
  for (const key of ['hood', 'deck', 'requires']) assert.deepEqual(candidate.meta[key], old.meta[key]);
  console.log(
    prior.length +
      ' non-interior geometry rows, materials, poses and dependencies match the specified baseline.'
  );
}

function decode(store, pack) {
  const { meta, bytes } = pack;
  store.read(meta, bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength));
}

function expectedParts(meta,view,early=false) {
  const parts=[...(view?.parts??ids)];
  if(meta.cabin1995Tape&&parts.includes('console'))parts.push('media');
  if(!early&&meta.cabinRadio.layout==='up0-3'&&parts.includes('radio'))parts.push('flap');
  return parts;
}

async function verifyAsset() {
  const store = makeAssetStore();
  const pack = load(folder);
  assert.equal(pack.meta.cabin, cabinRevision);
  if (baseline) verifyPreserved(pack, load(baseline));
  decode(store, pack);
  const mods = existsSync(join(folder, 'mod.json'));
  if (mods) decode(store, load(folder, 'mod'));
  const groups = [...store.families.values()];
  const switches = store.families
    .get('all|cabin.radio|inside')
    .children.filter((mesh) => recallReading(mesh, {}));
  assert.deepEqual(
    new Set(switches.map((mesh) => mesh.name)),
    new Set(['ip_softkey', 'ip_ivory', 'ip_blackout'])
  );
  assert.deepEqual(
    new Set(groups.filter((g) => g.userData.piece === 'inside').map((g) => g.name)),
    new Set([...keys,...(pack.meta.cabinRadio.layout==='up0-3'?['all|cabin.flap|inside','all|cabin.cartridge|inside']:[]),...(pack.meta.cabin1995 ? cdKeys : []),...(pack.meta.cabin1995Tape ? tapeKeys : [])])
  );
  if (!pack.meta.cabin1995) assert.throws(() => store.setCabin(earlyCfg), /Missing 1995/);
  if (!pack.meta.cabin1995Tape) assert.throws(()=>store.setCabin({...earlyCfg,cabin95:'tape'}),/Missing 1995/);
  for (const style of mods ? ['stock', 'cut', 'wide'] : ['stock'])
    for (const shared of [false, true]) {
      cfg.style = style;
      for (const id of Object.keys(cabinViews)) {
        isolateBody(cfg, shared, 'inside');
        cfg.cabinView = id;
        poseBody(groups, pack.meta, cfg, shared);
        const included = groups.filter((g) => g.visible);
        assert.deepEqual(
          new Set(included.map((g) => g.userData.motion.slice(6))),
          new Set(expectedParts(pack.meta,cabinViews[id]))
        );
        assert(
          included.every(
            (g) => g.userData.piece === 'inside' && g.position.lengthSq() === 0 && g.quaternion.w === 1
          )
        );
      }
      isolateBody(cfg, shared, 'all');
      poseBody(groups, pack.meta, cfg, shared);
      assert(keys.every((k) => store.families.get(k).visible));
    }
  if (['up0-2','up0-3'].includes(pack.meta.cabinRadio.layout)) await checkKnobs(store,groups,pack);
  if (pack.meta.cabinRadio.layout==='up0-3')await verifyMediaPoses(store,groups,pack);
  if (pack.meta.cabinStorage) await verifyConsole(store,groups,pack);
  if (pack.meta.cabin1995) await checkComparison(store, groups, pack, mods);
  if (pack.meta.cabin1995Tape) await checkComparison(store, groups, pack, mods,true);
  cfg.style = 'stock';
  isolateBody(cfg, false, 'inside');
  const car = { year: 1997, make: 'Buick', model: 'Riviera' },
    variant = { trim: 'Supercharged' };
  for (const [id, mode] of [
    ['radio', 'fm'],
    ['radio', 'off'],
    ['radio', 'am'],
    ['stack', 'clock'],
    ['cockpit', 'clock'],
  ]) {
    changeReading(cfg, 'reset');
    cfg.cabinView = id;
    cfg.radioMode = mode;
    cfg.cabinLit = mode !== 'off';
    if (mode === 'am') {
      changeReading(cfg, 'band');
      changeReading(cfg, 'band');
      changeReading(cfg, 'tuneUp');
    }
    store.setCabin(cfg);
    const expected = expectedParts(pack.meta,cabinViews[id]);
    assert(bodyFile(car, variant, cfg, false).endsWith('-' + id + '.glb'));
    const glb = Buffer.from(await exportBody(groups, car, variant, cfg, false).arrayBuffer());
    const end = 20 + glb.readUInt32LE(12);
    const doc = JSON.parse(glb.toString('utf8', 20, end));
    assert.equal(glb.readUInt32LE(8), glb.length);
    assert.equal(doc.asset.extras.units, 'metre');
    assert(doc.nodes.every((n) => !n.matrix && !n.translation && !n.rotation && !n.scale));
    const parts = doc.nodes.filter((n) => n.mesh != null);
    assert.equal(parts.find((n) => n.extras.part === 'radio').extras.display, mode);
    assert.deepEqual(new Set(parts.map((n) => n.extras.part)), new Set(expected));
    const lit = (name) => (doc.materials.find((m) => m.name === name)?.emissiveFactor?.[1] ?? 0) > 0.5;
    assert.equal(lit('ip_phosphor'), mode !== 'off');
    assert.equal(lit('ip_clockOnly'), mode === 'clock');
    assert.equal(lit('ip_frequencyOnly'), mode === 'fm');
    const radio = parts.find((n) => n.extras.part === 'radio');
    const values = {
      am: ['', 'abc', 'abcdfg', 'abcdef'],
      fm: ['', 'abcdfg', 'abc', 'bc'],
      clock: ['bc', 'abcdef', 'abcdg', 'bcfg'],
      off: ['', '', '', ''],
    };
    const active = {
      am: ['bandAM', 'manual'],
      fm: ['bandFM', 'band1', 'manual'],
      clock: ['bandFM', 'band1', 'manual'],
      off: [],
    }[mode];
    const symbols = store.families.get(radio.extras.key).children;
    assert.equal(symbols.filter((m) => m.userData.radioSegment).length, {'up0-1':33,'up0-2':40,'up0-3':51}[pack.meta.cabinRadio.layout]);
    assert.equal(radio.extras.sample.shown, { am: '790', fm: '97.1', clock: '10:34', off: '' }[mode]);
    for (const [i, mesh] of symbols.entries()) {
      const key = mesh.userData.radioSegment;
      if (!key) continue;
      const digit = values[mode][key[0]];
      const color =
        digit === undefined
          ? active.includes(key)
            ? 'ip_amberText'
            : 'ip_ghost'
          : digit.includes(key[1])
            ? 'ip_phosphor'
            : 'ip_ghost';
      const mat = doc.materials[doc.meshes[radio.mesh].primitives[i].material];
      assert.equal(mat.name, color, mode + ' ' + key);
      assert.equal(!!mat.emissiveFactor, color !== 'ip_ghost');
    }
    const expectedMaps = { radio: [], stack: ['wood'], cockpit: ['wood', 'leather'] }[id];
    assert.deepEqual(new Set((doc.images ?? []).map((m) => m.name)), new Set(expectedMaps));
    for (const image of doc.images ?? []) {
      assert.equal(image.mimeType, 'image/png');
      const map = doc.bufferViews[image.bufferView];
      const start = end + 8 + map.byteOffset;
      assert.deepEqual(
        glb.subarray(start, start + map.byteLength),
        Buffer.from(pack.meta.cabinFinishes[image.name].png, 'base64')
      );
    }
    for (const node of parts) {
      const group = store.families.get(node.extras.key);
      const prim = doc.meshes[node.mesh].primitives;
      assert.equal(prim.length, group.children.length);
      for (const [i, p] of prim.entries()) {
        const pos = doc.accessors[p.attributes.POSITION];
        const finish = doc.materials[p.material];
        if (finish.pbrMetallicRoughness.baseColorTexture || finish.normalTexture) {
          const uv = doc.accessors[p.attributes.TEXCOORD_0];
          assert.equal(uv.type, 'VEC2');
          assert.equal(uv.count, pos.count);
        }
        const region = doc.bufferViews[pos.bufferView];
        const start = end + 8 + region.byteOffset;
        const v = group.children[i].geometry.attributes.position.array;
        assert(
          glb
            .subarray(start, start + region.byteLength)
            .equals(Buffer.from(v.buffer, v.byteOffset, v.byteLength))
        );
        if (id === 'radio')
          assert(pos.min[1] > 0.75 && pos.max[1] < 0.89 && pos.min[2] > 0.59 && pos.max[2] < 0.78);
      }
    }
    console.log(id, doc.asset.extras.triangles, 'triangles in original assembled coordinates.');
  }
}
async function checkComparison(store, groups, pack, mods,tape=false) {
  const state = { style: 'stock', paint: 3, hidden: new Set(), spoiler: true, cabin95: tape?'tape':true };
  const views=interiorViews(state);
  const expectedKey = (key) =>
    'all|' + (tape && ['radio','media'].includes(key)?'cabin95t.':Object.hasOwn(cdParts, key) ? 'cabin95.' : 'cabin.') + key + '|inside';
  for (const style of mods ? ['stock', 'cut', 'wide'] : ['stock']) {
    state.style = style;
    for (const [id, view] of Object.entries(views)) {
      isolateBody(state, true, 'inside');
      state.cabinView = id;
      poseBody(groups, pack.meta, state, true);
      const shown = groups.filter((g) => g.visible);
      assert.deepEqual(new Set(shown.map((g) => g.name)), new Set(expectedParts(pack.meta,view,true).map(expectedKey)));
      assert(shown.every((g) => g.position.lengthSq() === 0 && g.quaternion.w === 1));
    }
    isolateBody(state, true, 'all');
    poseBody(groups, pack.meta, state, true);
    const all = groups.filter((g) => g.visible && g.userData.piece === 'inside');
    assert.deepEqual(new Set(all.map((g) => g.name)), new Set(expectedParts(pack.meta,undefined,true).map(expectedKey)));
  }
  state.style = 'stock';
  isolateBody(state, true, 'inside');
  for (const [id, lit] of [
    ['radio', true],
    ['radio', false],
    ['stack', true],
    ['cockpit', true],
    ...(tape?[['split',true],['media',true],['shifter',true]]:[]),
  ]) {
    state.cabinView = id;
    state.cabinLit = lit;
    store.setCabin(state);
    const glb = Buffer.from(await exportBody(groups, earlyCar, earlyVariant, state, true).arrayBuffer());
    const end = 20 + glb.readUInt32LE(12);
    const doc = JSON.parse(glb.toString('utf8', 20, end));
    assert.match(doc.asset.extras.stackReference, /1995 US/);
    assert.match(doc.asset.extras.geometrySource, ['cockpit','shifter'].includes(id)?/1997/:/1995/);
    assert.match(doc.asset.extras.stackReference,tape?/cassette and console CD/:/CD only/);
    const parts = doc.nodes.filter((n) => n.mesh != null);
    assert.deepEqual(
      new Set(parts.map((n) => n.extras.key)),
      new Set(expectedParts(pack.meta,views[id],true).map(expectedKey))
    );
    assert.equal(parts.length,expectedParts(pack.meta,views[id],true).length);
    const radio = parts.find((n) => n.extras.part === 'radio');
    if (radio){
      assert.equal(radio.extras.sample.shown, lit ? tape?'11:32':'10:18' : '');
      assert.equal(radio.name, tape?tapeParts.radio:cdParts.radio);
      assert.equal(!!doc.materials.find((m) => m.name === 'ip_phosphor')?.emissiveFactor, lit);
    }
    const media=parts.find(n=>n.extras.part==='media');
    if (media && tape){
      assert.equal(media.name,tapeParts.media);
      assert.equal(media.extras.display,'off');
    }
    if (id === 'stack')
      assert.deepEqual(
        doc.images.map((im) => im.name),
        ['leather']
      );
    for (const node of parts) {
      const group = store.families.get(node.extras.key);
      assert.match(node.extras.reference, Object.hasOwn(cdParts, node.extras.part) || tape && node===media ? /1995 US/ : /1997 US/);
      const primitives = doc.meshes[node.mesh].primitives;
      assert.equal(primitives.length, group.children.length);
      for (const [i, p] of primitives.entries()) {
        const pos = doc.accessors[p.attributes.POSITION];
        const view = doc.bufferViews[pos.bufferView];
        const start = end + 8 + view.byteOffset;
        const v = group.children[i].geometry.attributes.position.array;
        assert(
          glb
            .subarray(start, start + view.byteLength)
            .equals(Buffer.from(v.buffer, v.byteOffset, v.byteLength))
        );
      }
    }
  }
  console.log('1995 '+(tape?'cassette and console CD':'CD-only')+' comparison, separate lighting, mutually exclusive stack parts and coordinates OK.');
}
async function checkKnobs(store,groups,pack){
  const data=pack.meta;
  const state={style:'stock',paint:3,hidden:new Set(),spoiler:true};
  isolateBody(state,false,'inside');
  state.cabinView='stack';
  const radio=store.families.get('all|cabin.radio|inside').children;
  const climate=store.families.get('all|cabin.climate|inside').children;
  const rest=radio.map((m)=>m.geometry.attributes.position.array.slice());
  const moving=['bass','treb','fade','bal'];
  for (const key of moving)changeReading(state,key);
  changeReading(state,'tone');
  adjustClimate(state,'tempUp');
  adjustClimate(state,'fanDown');
  adjustClimate(state,'fanDown');
  store.setCabin(state);
  const extended=data.cabinClimate.layout==='comfort-2';
  assert.equal(climate.filter(m=>m.userData.climateSegment).length,extended?32:23);
  const visible=climate.filter(m=>m.material.name==='ip_phosphor').map(m=>m.userData.climateSegment).filter(Boolean).sort();
  assert.deepEqual(visible,['0a','0b','0c','1a','1c','1d','1e','1f','1g',...(extended?['blower']:[]),'fan1','fan2','fan3',...(extended?['floor']:[])]);
  const file=await exportBody(groups,{year:1997,make:'Buick',model:'Riviera'},earlyVariant,state,false).arrayBuffer();
  const glb=Buffer.from(file),end=20+glb.readUInt32LE(12);
  const doc=JSON.parse(glb.toString('utf8',20,end));
  const node=doc.nodes.find(n=>n.extras?.part==='radio');
  assert.deepEqual(node.extras.sample.extended,moving);
  assert.equal(node.extras.sample.tone,'CLASS');
  assert.equal(doc.nodes.find(n=>n.extras?.part==='climate').extras.sample.shown,'76');
  for (const [i,m] of radio.entries()){
    const a=m.geometry.attributes.position.array;
    const displaced=moving.includes(m.userData.cabinControl);
    if(m.userData.radioSegment==='class')assert.equal(m.material.name,'ip_amberText');
    const p=doc.meshes[node.mesh].primitives[i],v=doc.bufferViews[doc.accessors[p.attributes.POSITION].bufferView];
    const offset=end+8+v.byteOffset;
    assert(glb.subarray(offset,offset+v.byteLength).equals(Buffer.from(a.buffer,a.byteOffset,a.byteLength)));
    for(let j=0;j<a.length;j++){
      const delta=displaced?data.cabinRadio.knobOffsetMM[j%3]/1000:0;
      assert(Math.abs(a[j]-rest[i][j]-delta)<1e-7);
    }
  }
  changeReading(state,'reset');
  store.setCabin(state);
  radio.forEach((m,i)=>assert.deepEqual(m.geometry.attributes.position.array,rest[i]));
  console.log('Independent audio controls, reversible knob positions, climate segments and exported poses OK.');
}
async function verifyConsole(store,groups,pack){
  const state={style:'stock',paint:3,hidden:new Set(),spoiler:true};
  const car={...earlyCar,year:1997};
  const parts=['console',...(pack.meta.cabin1995Tape?['media']:[])];
  const visible=parts.map(key=>store.families.get('all|cabin.'+key+'|inside'));
  const samples=visible.flatMap(group=>group.children.map(mesh=>({
    group,mesh,key:mesh.userData.storageControl,
    home:mesh.geometry.attributes.position.array.slice(),normal:mesh.geometry.attributes.normal.array.slice()
  })));
  isolateBody(state,false,'inside');
  state.cabinView='console';
  const update=()=>{
    store.setCabin(state);
    poseBody(groups,pack.meta,state,false);
  };
  update();
  for(const action of storageChoices(state)){
    assert(selectStorage(state,action));
    update();
    assert.match(cabinCaption(state,false),/illustrative/);
    assert(bodyFile(car,earlyVariant,state,false).endsWith('-'+action+'.glb'));
    const glb=Buffer.from(await exportBody(groups,car,earlyVariant,state,false).arrayBuffer());
    const end=20+glb.readUInt32LE(12);
    const doc=JSON.parse(glb.toString('utf8',20,end));
    assert.equal(doc.asset.extras.consolePose.id,action);
    assert.deepEqual(new Set(doc.nodes.filter(n=>n.mesh!=null).map(n=>n.extras.part)),new Set(parts));
    const moved=new Set();
    for(const {group,mesh,key,home,normal} of samples){
      const p=mesh.geometry.attributes.position.array;
      const n=mesh.geometry.attributes.normal.array;
      const pose=pack.meta.cabinStorage.poses[key];
      if(pose?.action!==action){
        assert.deepEqual(p,home);
        assert.deepEqual(n,normal);
        continue;
      }
      moved.add(key);
      assert.equal(storageAction(mesh),action);
      const node=doc.nodes.find(item=>item.extras?.part===cabinPart(group.userData.motion));
      assert.equal(node.extras.consolePose.id,action);
      const part=doc.meshes[node.mesh].primitives[group.children.indexOf(mesh)];
      const view=doc.bufferViews[doc.accessors[part.attributes.POSITION].bufferView];
      const at=end+8+view.byteOffset;
      assert(glb.subarray(at,at+view.byteLength).equals(Buffer.from(p.buffer,p.byteOffset,p.byteLength)));
      // Check each position against the independent Y-up scalar formula.
      const [dx,dy,dz]=pose.offsetMM.map(f=>f/1000);
      const py=pose.pivotMM[1]/1000,pz=pose.pivotMM[2]/1000;
      const angle=pose.angleDeg*Math.PI/180,co=Math.cos(angle),si=Math.sin(angle);
      for(let i=0;i<p.length;i+=3){
        const y=home[i+1]-py,z=home[i+2]-pz;
        assert(Math.abs(p[i]-home[i]-dx)<1.e-6);
        assert(Math.abs(p[i+1]-py-dy-co*y+si*z)<1.e-6);
        assert(Math.abs(p[i+2]-pz-dz-si*y-co*z)<1.e-6);
      }
    }
    assert.deepEqual(moved,new Set(action==='ash'?['shutter','drawer']:[action]));
  }
  state.cabinView='radio';
  assert(!cabinCaption(state,false).includes('illustrative'));
  assert(!bodyFile(car,earlyVariant,state,false).includes('tray4'));
  if(pack.meta.cabin1995Tape){
    chooseStack(state,'tape');
    assert(!selectStorage(state,'tray3'));
    state.cabinView='console';
    store.setCabin(state);
    poseBody(groups,pack.meta,state,true);
    assert(!visible[1].visible && store.families.get('all|cabin95t.media|inside').visible);
    assert.throws(()=>store.setCabin({...state,consolePose:'tray3'}),/Unavailable console/);
    chooseStack(state,false);
  }
  selectStorage(state,'rest');
  update();
  for(const {mesh,home,normal} of samples){
    assert.deepEqual(mesh.geometry.attributes.position.array,home);
    assert.deepEqual(mesh.geometry.attributes.normal.array,normal);
  }
  console.log('Console inspection states, alignment, 1995 scope, return to rest and seven GLB poses OK.');
}

async function verifyMediaPoses(store,groups,pack){
  const state={style:'stock',paint:3,hidden:new Set(),spoiler:true};
  isolateBody(state,false,'inside');
  state.cabinView='radio';
  const families=store.families;
  const part=(key)=>families.get('all|cabin.'+key+'|inside');
  const wheel=part('radio').children.filter(m=>m.userData.cabinControl==='volume');
  const rest=wheel.map(m=>({p:m.geometry.attributes.position.array.slice(),n:m.geometry.attributes.normal.array.slice()}));
  assert(wheel.some(m=>m.name==='ip_ivory'));
  const symbols=part('radio').children.filter(m=>m.userData.radioSegment);
  const legends=()=>symbols.filter(m=>m.material.name==='ip_amberText').map(m=>m.userData.radioSegment).sort();
  function update(action){
    if(action)assert(changeReading(state,action));
    store.setCabin(state);
    poseBody(groups,pack.meta,state,false);
    assert.equal(part('flap').visible,!state.radio?.tape);
    assert.equal(part('cartridge').visible,!!state.radio?.tape);
  }
  update('photo');
  assert.deepEqual(legends(),['band1','bandFM','inside','manual','tapeIn']);
  update('volUp');
  const ax=pack.meta.cabinRadio.knobOffsetMM;
  const centre=pack.meta.cabinRadio.volumeCentreMM;
  for(const [i,m] of wheel.entries()){
    const coords=m.geometry.attributes.position.array;
    assert.notDeepEqual(coords,rest[i].p);
    // Every point keeps its distance to the axis and its axial coordinate.
    for(let j=0;j<coords.length;j+=3){
      const relative=(src)=>centre.map((x,k)=>src[j+k]*1000-x);
      const before=relative(rest[i].p),after=relative(coords);
      assert(Math.abs(Math.hypot(...after)-Math.hypot(...before))<.0002);
      assert(Math.abs(ax.reduce((s,v,k)=>s+v*(after[k]-before[k]),0))<.001);
    }
  }
  update('volDown');
  wheel.forEach((m,i)=>{
    assert.deepEqual(m.geometry.attributes.position.array,rest[i].p);
    assert.deepEqual(m.geometry.attributes.normal.array,rest[i].n);
  });
  update('source');
  assert.deepEqual(legends(),['manual','nr','side','sideA','tapeIn']);
  update('preset5');
  assert(legends().includes('sideB'));
  update('loadDisc');
  update('preset6');
  assert.deepEqual(legends(),['discIn','inside','manual','play','rand','tapeIn','track']);
  update('preset4');
  assert(!legends().includes('track'));
  update('volUp');
  const file=await exportBody(groups,{year:1997,make:'Buick',model:'Riviera'},earlyVariant,state,false).arrayBuffer();
  const glb=Buffer.from(file),end=20+glb.readUInt32LE(12);
  const doc=JSON.parse(glb.toString('utf8',20,end));
  const parts=doc.nodes.filter(n=>n.mesh!=null);
  assert.deepEqual(new Set(parts.map(n=>n.extras.part)),new Set(['radio','cartridge']));
  const node=parts.find(n=>n.extras.part==='radio');
  assert.equal(node.extras.sample.shown,'0:10');
  assert.equal(node.extras.sample.loadedTape,true);
  assert.equal(node.extras.sample.volume,2);
  for(const [i,m] of part('radio').children.entries()){
    if(m.userData.cabinControl!=='volume')continue;
    const prim=doc.meshes[node.mesh].primitives[i];
    for(const [key,id] of [['position','POSITION'],['normal','NORMAL']]){
      const a=m.geometry.attributes[key].array;
      const region=doc.bufferViews[doc.accessors[prim.attributes[id]].bufferView];
      const start=end+8+region.byteOffset;
      const bytes=glb.subarray(start,start+region.byteLength);
      if(key==='position')assert(bytes.equals(Buffer.from(a.buffer,a.byteOffset,a.byteLength)));
      else{
        // The file contains unit normals. Compare directions independently
        // of the source's quantization and the exporter's normalization.
        const exported=new Float32Array(bytes.buffer,bytes.byteOffset,bytes.byteLength/4);
        for(let j=0;j<a.length;j+=3){
          const size=Math.hypot(a[j],a[j+1],a[j+2]);
          const dot=a[j]*exported[j]+a[j+1]*exported[j+1]+a[j+2]*exported[j+2];
          assert(Math.abs(Math.hypot(exported[j],exported[j+1],exported[j+2])-1)<1e-6);
          assert(Math.abs(size-dot)<1e-6);
        }
      }
    }
  }
  update('power');
  assert.deepEqual(legends(),[]);
  update('reset');
  const zones=part('doorR').children.filter(m=>m.userData.climateSegment);
  assert.equal(zones.length,11);
  const lit=()=>zones.filter(m=>m.material.name!=='ip_ghost').map(m=>m.userData.climateSegment).sort();
  assert.deepEqual(lit(),['zone5','zone6','zone7','zone8','zone9']);
  for(let i=0;i<6;i++)assert(adjustClimate(state,'cooler'));
  update();
  assert.deepEqual(lit(),['zone3','zone4','zone5']);
  assert(adjustClimate(state,'off'));
  update();
  assert.deepEqual(lit(),[]);
  update('loadTape');
  for(const choice of [true,'tape']){
    if(choice===true?!pack.meta.cabin1995:!pack.meta.cabin1995Tape)continue;
    chooseStack(state,choice);
    poseBody(groups,pack.meta,state,true);
    assert(!part('cartridge').visible&&!part('flap').visible);
  }
  chooseStack(state,false);
  delete state.climate;
  update('reset');
  console.log('Cassette, CD and passenger controls, rotary pose, visibility and GLB OK.');
}

if (folder) await verifyAsset();
