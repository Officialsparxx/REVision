import { button, details, div, pressed, segment, small } from './ui.mjs';
import { cabinOptions, recallReading } from './coach/riviera-cabin.mjs';
import { slotMode } from './coach/cabin-slots.mjs';
import { changeReading, receiverControl, sampleReading, knobNames,hasToneControl,hasMediaControls } from './coach/delco.mjs';
import { adjustClimate, climateControl, climateReading,hasAirControls } from './coach/comfort.mjs';

import { storageLabels, storageChoices, storageAction, selectStorage } from './coach/console-storage.mjs';

function readout(){
  const live=small('');
  live.setAttribute('role','status');
  return live;
}

function storageButtons(cfg, draw){
  const live=readout();
  const buttons=new Map();
  function key(id,label){
    const buttonEl=button(label,()=>choose(id),'minor');
    buttons.set(id,buttonEl);
    return buttonEl;
  }
  function refresh(){
    live.textContent=storageLabels[cfg.consolePose]??'Armrest and ashtray closed · Cupholders open';
    for(const [id,buttonEl] of buttons) pressed(buttonEl,id===(cfg.consolePose??'rest'));
  }
  function choose(id){
    if(id && selectStorage(cfg,id)){
      refresh();
      draw(true);
    }
  }
  const trays=storageChoices(cfg).filter(id=>id.startsWith('tray'));
  const panel=details('Console storage',live,
    div('grid2',key('lid','Armrest'),key('cups','Cup cover'),key('ash','Ashtray'),key('rest','Reset console')),
    trays.length?div('grid2',...trays.map(id=>key(id,'CD tray '+id.at(-1)))):null,
    small('Select an item again to return it. Opening positions are estimates for inspection.'));
  panel.open=['bin','coin','cups','ashtray','trays'].includes(cfg.cabinView);
  refresh();
  return {
    panel,
    hint:small('Press the lid, release, or a cover in the model. Console storage also offers keyboard controls.'),
    pick:(mesh)=>choose(storageAction(mesh)),
  };
}

function radioButtons(run,receiver) {
  const live=readout();
  const extended=hasToneControl(receiver);
  const media=hasMediaControls(receiver);
  const buttons = new Map();
  function key(id, label, accessible) {
    const grouped = id.startsWith('preset') || ['hrs','min','recall','reset','scan','tone','store','autoSet',...knobNames].includes(id);
    const b = button(label, () => run(id), grouped ? '' : 'minor');
    if (accessible) b.setAttribute('aria-label', accessible);
    buttons.set(id,b);
    return b;
  }
  const presets = div(
    'seg',
    ...Array.from({ length: 6 }, (_, i) => key('preset' + (i + 1), String(i + 1), 'Preset ' + (i + 1)))
  );
  presets.setAttribute('role', 'group');
  const scan=key('scan','P SCAN');
  const store=key('store','Store');
  const autoSet=media?key('autoSet','Auto set'):null;
  const knobs=knobNames.map((id)=>key(id,id.toUpperCase()));
  const panel = details(
    'Radio controls',
    live,
    div(
      'grid2',
      key('power', 'Power'),
      key('band', 'AM-FM'),
      media?key('volDown','Volume −','Volume down'):null,
      media?key('volUp','Volume +','Volume up'):null,
      key('tuneDown', 'Tune −', 'Tune down'),
      key('tuneUp', 'Tune +', 'Tune up'),
      key('seekDown', 'Seek −', 'Seek down'),
      key('seekUp', 'Seek +', 'Seek up')
    ),
    presets,
    extended?div('seg',scan,key('tone','Tone'),store,autoSet):null,
    extended?div('seg',...knobs):null,
    div('seg',key('hrs','HRS','Advance hour'),key('min','MIN','Advance minute'),key('recall','Recall'),key('reset','Reset')),
    extended?small('Press a small knob to extend it. Store and a number save the station and tone here. P SCAN cycles the presets.'+(media?' Auto set uses a second bank until you switch it off.':'')):null,
    small('Push VOLUME for power. SEEK uses six examples per band. Silent preview.')
  );
  return {
    panel,
    update: (r, arming, saved) => {
      const {band,frequency,units,clock,mode,tone,scanning,extended:pulled,autoSet:automatic}=r;
      const on = mode !== 'off';
      const playing = mode==='tape'||mode==='cd';
      live.textContent = on
        ? playing?mediaStatus(r):band + ' · ' + frequency + ' ' + units + ' · Clock ' + clock
        : 'Radio display off';
      if (extended && on) {
        live.textContent+=' · '+tone+(scanning?' · Scanning':'')+(arming?' · Choose a preset':saved?' · Saved to '+saved:'');
        if(media)live.textContent+=' · Volume '+r.volume+(automatic&&!playing?' · AUTO SET':'');
      }
      presets.setAttribute('aria-label',playing?'Media transport keys':'Example station presets');
      pressed(scan,scanning);
      pressed(store,arming);
      if(autoSet)pressed(autoSet,automatic);
      knobs.forEach((b,i)=>pressed(b,pulled.includes(knobNames[i])));
      for (const [id,b] of buttons){
        b.disabled = !['reset','power'].includes(id)&&(!on ||
          (playing&&['scan','store','autoSet','tuneUp','tuneDown','hrs','min'].includes(id))||
          (mode==='tape'&&id==='recall')||(mode==='cd'&&id==='preset5')||
          (automatic&&id==='store')||(id==='volDown'&&r.volume===0)||(id==='volUp'&&r.volume===20));
      }
    },
  };
}

function mediaStatus(r){
  if(r.mode==='off')return 'Radio display off';
  if(r.mode==='cd')return 'CD · Track '+r.track+' · '+r.elapsed+(r.random?' · RAND':'');
  if(r.mode==='tape')return 'Tape · Side '+r.side+' · Selection '+r.selection+(r.nr?' · NR':'')+(r.transport?' · '+r.transport:'');
  return r.band+' · '+r.shown;
}

function mediaButtons(run){
  const live=readout();
  const key=(id,label)=>button(label,()=>run(id));
  const loadTape=key('loadTape','Load tape');
  const ejectTape=key('ejectTape','Eject tape');
  const loadDisc=key('loadDisc','Load CD');
  const ejectDisc=key('ejectDisc','Eject CD');
  const source=key('source','Source');
  const band=key('band','Return to radio');
  const photo=key('photo','Photo example · FM1 with tape');
  const transport=Array.from({length:6},(_,i)=>key('preset'+(i+1),String(i+1)));
  const recall=key('recall','Track / elapsed');
  const row=div('grid2',...transport);
  const panel=details('Tape and CD',live,photo,
    div('grid2',loadTape,loadDisc,ejectTape,ejectDisc,source,band),row,recall,
    small('Load either or both. SOURCE selects tape first, then CD. The two EJECT keys match the slots. Track order, time and selections are silent examples.'));
  return {panel,update(r){
    const tape=r.mode==='tape',disc=r.mode==='cd',off=r.mode==='off';
    live.textContent=mediaStatus(r)+' · '+([r.loadedTape?'Tape in':'',r.loadedDisc?'CD in':''].filter(Boolean).join(' · ')||'Empty');
    loadTape.disabled=off||r.loadedTape;
    ejectTape.disabled=off||!r.loadedTape;
    loadDisc.disabled=off||r.loadedDisc;
    ejectDisc.disabled=off||!r.loadedDisc;
    photo.disabled=off;
    source.disabled=off||(!r.loadedTape&&!r.loadedDisc);
    band.disabled=!tape&&!disc;
    row.hidden=!tape&&!disc;
    recall.hidden=!disc;
    const labels=tape?['Prev','Next','Rewind','Fast forward','Side','Noise reduction']:['Prev','Next','−10 s','+10 s','','Random'];
    transport.forEach((b,i)=>{
      b.hidden=!labels[i];
      b.textContent=(i+1)+' · '+labels[i];
      b.removeAttribute('aria-pressed');
      if(i===5)pressed(b,tape?r.nr:r.random);
      if(tape&&[2,3].includes(i))pressed(b,r.transport===labels[i]);
    });
  }};
}

function climateButtons(run,layout){
  const extended=hasAirControls(layout);
  const live=readout();
  const buttons=new Map();
  const key=(name,id)=>{
    const b=button(name,()=>run(id));
    buttons.set(id,b);
    return b;
  };
  const auto=key('AUTO','auto');
  const outside=key('EXT','showOutside');
  const panel=details('Climate controls',live,
    div('grid2',key('Temp −','tempDown'),key('Temp +','tempUp'),key('Fan −','fanDown'),key('Fan +','fanUp'),auto,outside),
    extended?div('grid2',key('Air flow ↓','airDown'),key('Air flow ↑','airUp'),key('Vent','vent'),key('Recirc','recirc'),key('Front','front'),key('Rear','rear'),key('Set point','showSetting'),key('Climate off','off')):null,
    extended?small('Passenger comfort'):null,
    extended?div('grid2',key('Cooler','cooler'),key('Warmer','warmer')):null,
    small('TEMP holds the setting. EXT shows the outside reading. The first FAN or AIR FLOW press recalls its automatic value.'+(extended?' OFF cancels passenger comfort first. Select AUTO to restart.':'')+' Display preview only.'));
  return {panel,update(r){
    const {shown,temperature,fan,auto:automatic,setting,outside:ext,passenger,off}=r;
    const delta=passenger===null?'off':(passenger>0?'+':'')+passenger+' °F';
    live.textContent=shown?'Set '+temperature+' °F · Outside '+ext+' °F · Fan '+fan+(automatic?' · Auto':''):'Display off';
    if(shown&&extended)live.textContent+=' · '+(off?'Off':r.air)+' · Passenger '+delta+
       ['vent','recirc','front','rear'].filter(k=>r[k]).map(k=>' · '+k.toUpperCase()).join('');
    for(const [id,b] of buttons){
      b.disabled=!shown||(off&&!['auto','rear'].includes(id))||(id==='recirc'&&(r.vent||r.front));
      if(['vent','recirc','front','rear','off'].includes(id))pressed(b,r[id]&&!!shown);
    }
    pressed(auto,automatic&&!!shown);
    pressed(outside,!setting&&!!shown);
  }};
}

const scanTimers=new WeakMap();
function stopTimer(cfg){
  clearTimeout(scanTimers.get(cfg));
  scanTimers.delete(cfg);
}

// Route mouse, touch and keyboard operations through the same controls.
// Keep presentation changes independent of the camera and vehicle placement.
export function cabinControls(cfg, selection, dock, stock, draw, refreshFinishes) {
  const options = cabinOptions(selection, cfg);
  if (options.trim) {
    const samples = [['gray', 'Gray'], ['burgundy', 'Burgundy']];
    const group = segment('Interior samples', samples, cfg.cabinTrim ?? 'gray', (id) => {
      if (id === 'gray') delete cfg.cabinTrim;
      else cfg.cabinTrim = id;
      refreshFinishes?.();
      draw();
    }, true);
    samples.forEach(([id], i) => { group.children[i].dataset.trim = id; });
    dock.append(group);
  }
  stopTimer(cfg);
  const showsPart=(key)=>!selection.parts||selection.parts.includes(key);
  const wheel = slotMode(cfg, 'wheel') === 'stock' && !cfg.cabin95 &&
    (cfg.cabinView === 'wheel' || (showsPart('wheel') && showsPart('radio'))) &&
    hasToneControl(stock.cabinRadio);
  if((cfg.cabin95 || !showsPart('radio') && !wheel) && cfg.radio)delete cfg.radio.scan;
  const storage=showsPart('console') && stock.cabinStorage && slotMode(cfg,'console') === 'stock' ? storageButtons(cfg,draw):null;
  if (!options.displays && !wheel) return storage??{};
  const radio = !cfg.cabin95 && (showsPart('radio')||wheel);
  const climate=!cfg.cabin95 && stock.cabinClimate && (showsPart('climate')||wheel||hasAirControls(stock.cabinClimate)&&showsPart('doorR'));
  const comfort=climate?climateButtons(adjust,stock.cabinClimate):null;
  const receiver = radio && stock.cabinRadio;
  const choices = radio
    ? [
        ['clock', 'Clock'],
        ['frequency', 'FM'],
      ]
    : [['on', 'Lit']];
  choices.push(['off', 'Off']);
  const controls = receiver ? radioButtons(run,receiver) : null;
  const media=hasMediaControls(receiver)?mediaButtons(run):null;
  let arming=false;
  const displays = segment(
    'Sample displays',
    choices,
    null,
    (id) => {
      cfg.cabinLit = id !== 'off';
      if (cfg.radio)delete cfg.radio.scan;
      arming=false;
      if (radio && cfg.cabinLit) {
        cfg.radioOff = false;
        if(cfg.radio){delete cfg.radio.source;delete cfg.radio.transport;}
        cfg.radioMode = id === 'frequency' ? (cfg.radio?.band === 'AM' ? 'am' : 'fm') : 'clock';
      }
      refresh();
      draw();
    },
    true
  );
  dock.append(displays);
  function refresh(saved) {
    const reading = sampleReading(cfg);
    if (radio) displays.children[1].textContent = reading.band === 'AM' ? 'AM' : 'FM';
    const selected = radio
      ? ['am', 'fm'].includes(reading.mode)
        ? 'frequency'
        : reading.mode
      : cfg.cabinLit === false
        ? 'off'
        : 'on';
    choices.forEach(([id], i) => pressed(displays.children[i], id === selected));
    controls?.update(reading, arming, saved);
    media?.update(reading);
    comfort?.update(climateReading(cfg));
    stopTimer(cfg);
    if(controls&&reading.scanning) {
      scanTimers.set(cfg,setTimeout(()=>{
        if (controls.panel.isConnected && !cfg.cabin95) run('scanNext');
        else {
          if(cfg.radio)delete cfg.radio.scan;
          scanTimers.delete(cfg);
        }
      },3000));
    }
  }
  function run(action) {
    if(!action)return;
    if(action==='store'){
      arming=!arming;
      if(cfg.radio)delete cfg.radio.scan;
      refresh();
      draw();
      return;
    }
    const saved=arming&&/^preset[1-6]$/.test(action)?action.at(-1):null;
    if (changeReading(cfg,saved?'store'+saved:action)) {
      arming=false;
      refresh(saved);
      draw();
    }
  }
  function adjust(action) {
    if(action&&adjustClimate(cfg,action)) {
      comfort.update(climateReading(cfg));
      draw();
    }
  }
  refresh();
  if (receiver||comfort){
    const panels=[controls?.panel,media?.panel,comfort?.panel,storage?.panel].filter(Boolean);
    const hint=wheel && !showsPart('radio')?
      'Use '+(media?'VOL, ':'')+'SEEK, SCAN, AM FM and TEMP on the wheel. Open the controls to see the readings.':
      media?'Press the 3D buttons or open Tape and CD for the photographed example. Silent preview.':
      comfort&&hasAirControls(stock.cabinClimate)&&showsPart('doorR')?'Press the left or right half of the passenger dial. The bars show the difference from the main setting.':
      receiver?'Try RECALL, TUNE or the preset keys on the radio. Silent preview with example stations.':
      'Try the TEMP and FAN rockers or AUTO on the panel.';
    return {
      panel:panels.length===1?panels[0]:div('stack',...panels),
      hint:small(hint),
      pick:(mesh,point)=>{
        storage?.pick(mesh);
        if(receiver)run(receiverControl(mesh,point,receiver));
        if(comfort)adjust(climateControl(mesh,point,stock.cabinClimate));
      },
    };
  }
  if(!radio)return storage??{};
  // The earlier staged pack only tagged RECALL. The original stock pack
  // has no tags or named cabin and never enters this inspection mode.
  if (stock.entries.some((e) => e.cabinControl === 'recall'))
    return {
      hint: small('Press RECALL on the lit radio to switch between the clock and FM. No audio playback.'),
      pick: (mesh) => {
        if (recallReading(mesh, cfg)) run('recall');
      },
    };
  return {};
}
