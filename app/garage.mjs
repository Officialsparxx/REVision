import {factoryButton} from './factory-dialog.mjs';
import { diagramAccuracy } from './accuracy.mjs';
import {
  $,
  info,
  ico,
  button,
  div,
  el,
  label,
  select,
  details,
  list,
  txt,
  small,
  section,
  title,
  links,
  note,
  row,
  check,
  sliderRow,
  unique,
  segment,
  status,
  length,
  preservePanel,
  number,
  dialog,
  explain,
  download,
  pressed,
} from './ui.mjs';
import { applicable, dimNames, renderDimensions, canShowDimensions, dimensionOptions, deltaRows } from './vehicles.mjs';
import { newVehicle, vehicleDraft, saveVehicle } from './draft.mjs';
import {plate,plateSource} from './coach/plate.mjs';
import { openBench } from './bench.mjs';
import {availableLayers,closeBody,cutReference,isolateBody,reconcileBody} from './coach/detail-parts.mjs';
import {configureBody,bodyResources,bodyStyles} from './engines/assembly.mjs';
import {transmissionLabel} from './engines/driveline.mjs';
import {availableMotion} from './coach/detail-motion.mjs';
import { supportsDoors } from './coach/riviera-doors.mjs';
import { supportsWheel } from './coach/riviera-wheel.mjs';
import { supportsTrim } from './coach/riviera-trim.mjs';
import { cabinSlotControls } from './cabin-slot-controls.mjs';
import { finishControls } from './finish-controls.mjs';
import { upholsteryControls } from './upholstery-controls.mjs';
import { selectFinishes } from './coach/finishes.mjs';
import { isSilverArrow } from './coach/riviera-colors.mjs';
import { supportsArrow } from './coach/silver-arrow.mjs';
import {cabinRevision,cabinSelection,chooseStack,hasTape,interiorViews,stockConsole,supportsCD95,supportsTape95} from './coach/riviera-cabin.mjs';
import {cabinControls} from './cabin-controls.mjs';
import {selectStorage} from './coach/console-storage.mjs';
import {changeReading,hasMediaControls} from './coach/delco.mjs';
import {availability, garageMode, reviewTarget} from './coach/availability.mjs';
import {exportReview, finishes, isolateReview, reviewConfig, reviewFrame, reviewModel} from './coach/exterior-review.mjs';
import {grandPrixView, gpOptions, gpPaint, reassembleGrandPrix} from './coach/grand-prix.mjs';
import {grandPrixControls} from './grand-prix-controls.mjs';
import {profileUses,yearRanges} from './coach/profiles.mjs';
import { body, frame, frameLayers, dimensions, grandPrix, riviera } from './models.mjs';
import { allNative } from './native-geometry.mjs';
import { vehicleDownload } from './model-downloads.mjs';
import { paintOptions } from './library.mjs';
import { carryLayout } from './layout.mjs';
import {tireSize} from './coach/rolling.mjs';
import {braking,brakeLabel} from './coach/brakes.mjs';
import { exteriorOptions, brakeChoices, brakeStudy } from './coach/build.mjs';
import { modelView, choicesFor } from './coach/view.mjs';
import {exportBody,bodyFile} from './coach/detail-export.mjs';
import {exportStudy,studyName} from './coach/export.mjs';
import {transmissionButton} from './unit-dialog.mjs';
import {checksButton} from './check-dialog.mjs';
import {photoButton} from './photo-dialog.mjs';
import {fleetButtons} from './fleet-dialog.mjs';
import {familyPanel} from './engines/family-panel.mjs';
import {measureButton,rideButton,rotorReferences} from './measure-dialog.mjs';
import {measurementFor,diagramDimensions} from './measurements.mjs';
import * as stage from './stage.mjs';

const fleet = [...info.fleet.cars];
// Each optional 1995 comparison link opens only its documented application
// in a build that carries that stack. Ordinary links preserve the default car.
const link = new URLSearchParams(location.hash.slice(1));
let initialCabin = link.get('cabin');
const reference95 = link.get('reference') === '1995-Tape' ? 'tape' : link.get('reference') === '1995-CD';
const validView = Object.hasOwn(interiorViews({cabin95:reference95},info.geometry.stock), initialCabin);
const supportsReference = reference95 === 'tape' ? supportsTape95 : supportsCD95;
const initialCar = reference95 && validView && fleet.find(c => c.variants.some(v => supportsReference(info.geometry.stock,c,v)));
const reviewStart = reviewTarget(fleet, info.geometry.review);
const startGP = info.geometry.gp97 && (!info.geometry.stock || link.has('grand-prix')) &&
  fleet.find(c=>c.variants.some(v=>v.exteriorStudy===info.geometry.gp97.packId));
let car = initialCar || startGP || reviewStart?.car || fleet[0],
  variant = initialCar ? car.variants.find(v => supportsReference(info.geometry.stock,car,v))
    : startGP ? car.variants.find(v=>v.exteriorStudy) : reviewStart?.variant || car.variants[0],
  reviewState = reviewConfig(),
  mode = 'model',
  form = !initialCar && startGP ? 'Sedan' : '',
  gp = gpOptions(info.geometry.gp97),
  coach = {paint:2,spread:0,hidden:new Set()},
  reference = 0,
  tx = 'original',
  jump;
export function selected() {
  return {car,variant,body:bodyOptions().option?.body||variant.body};
}
export function context() {
  const v = car.record?.vehicle;
  return {
    year: car.year,
    make: car.make,
    model: car.model,
    market: v?.market || car.origin.split(' · ')[0],
    trim:Object.keys(variant.exterior?.bodies||{}).length>1?variant.trim+' · '+selected().body:variant.trim,
    engine: variant.engine,
    transmission: variant.transmission,
  };
}
function rerender() {
  preservePanel($('inspector'), startGarage);
}
export function refreshModel(installed, visible) {
  if (installed && availability(fleet, car, variant, bodyOptions().option).detail) {
    mode = 'model';
    body.style = 'stock';
  }
  if (visible) rerender();
}
function pick(c,v=c.variants[0],choice) {
  const keepDetails=mode==='study';
  const previousDetail = availability(fleet, car, variant, bodyOptions().option).detail;
  const sameModel = c.make===car.make&&c.model===car.model;
  const arrow = isSilverArrow(c,v);
  if(!sameModel) form='';
  gp=gpOptions(info.geometry.gp97);
  coach={paint:arrow?0:sameModel?coach.paint:c.make==='Pontiac'?2:3,spread:0,hidden:new Set()};
  reviewState = reviewConfig();
  car = c;
  variant = v;
  body.doorL = body.doorR = 0;
  delete body.cabinSlots;
  delete body.cabinSlotId;
  delete body.surfaces;
  delete body.surfaceZone;
  delete body.frontPlate;
  body.hidden.delete('plate');
  if (!supportsCD95(info.geometry.stock,car,variant)) chooseStack(body,false);
  delete body.consolePose;
  if(choice)form=choice.body;
  const {detail,review}=availability(fleet,car,variant,bodyOptions().option,info.geometry.review);
  if (detail && (arrow || !previousDetail)) body.style = 'stock';
  configureBody(body,info.geometry,car,variant,detail);
  if(detail){
    if(!previousDetail){
      delete body.cabinTrim;
      delete body.cabinLit;
      delete body.radioMode;
      delete body.radio;
      delete body.radioOff;
      delete body.climate;
    }
    if(!previousDetail || (!keepDetails && body.isolated))isolateBody(body,detail.shared,'all');
    else reconcileBody(body,detail.shared);
  }
  mode=(detail||review)&&keepDetails?'study':choice?.placeholder?'placeholder':'model';
  reference=choice?.index??0;
  tx = 'original';
  rerender();
}
function add(c, edit = false) {
  if (edit && car.record) {
    carryLayout(car, c);
    fleet.splice(fleet.indexOf(car), 1, c);
  } else fleet.push(c);
  pick(c);
  $('inspector').scrollTop = 0;
}
function bodyOptions(){
  const choices=exteriorOptions(car,variant,info.profiles);
  const base=brakeStudy(choices.find(item=>item.body===form)||choices[0],coach.front,coach.rear);
  const option=base?.spec.popups&&coach.raised?{...base,features:{...base.features,raised:true}}:base;
  return {choices,option,group:option?.sources || dimensionOptions(car,variant)};
}
function pickers(choices,option,downloadControl) {
  const [browse,compare,library]=fleetButtons(fleet,car,variant,option,reference,item=>pick(item.car,item.variant,item));
  const makes = unique(fleet.map((c) => c.make)).sort();
  const group = fleet.filter((c) => c.make === car.make),
    models = unique(group.map((c) => c.model)).sort();
  const family = group.filter((c) => c.model === car.model);
  const years = unique(family.map((c) => c.year)).sort((a, b) => a - b);
  const trims = family.filter((c) => c.year === car.year).flatMap((c) => c.variants.map((v) => ({ c, v })));
  function closest(sub) {
    const candidates=sub.filter(c=>c.model===sub[0].model);
    const c=candidates.reduce((a,b)=>Math.abs(b.year-car.year)<Math.abs(a.year-car.year)?b:a);
    pick(
      c,
      c.variants.find((v) => isSilverArrow(c,v)) ?? c.variants.find((v) => v.trim === variant.trim)
    );
  }
  return section(
    div(
      'spread',
      title('Vehicle', 2, 'car'),
      div('fleetLinks',button('Add or open', () => newVehicle(add), 'inline', 'plus'))
    ),
    div('grid2 libraryActions',browse,library),
    div(
      'grid2',
      label(
        'Make',
        select('Make', makes, car.make, (m) => closest(fleet.filter((c) => c.make === m)))
      ),
      label(
        'Model',
        select('Model', models, car.model, (m) => closest(group.filter((c) => c.model === m)))
      ),
      label(
        'Year',
        select('Year', years, car.year, (y) => closest(family.filter((c) => c.year === Number(y))))
      ),
      label(
        'Trim',
        select(
          'Trim',
          trims.map(({ c, v }, i) => [
            i,
            v.trim + (c.record ? ' · project ' + (fleet.indexOf(c) - info.fleet.cars.length + 1) : ''),
          ]),
          trims.findIndex((t) => t.v === variant),
          (i) => pick(trims[i].c, trims[i].v)
        )
      )
    ),
    choices.length>1?segment('Body style', choices.map(t=>[t.body,t.body]),option.body,(id)=>{
       form=id;
       mode='model';
       gp=gpOptions(info.geometry.gp97);
       coach.spread=0;
       coach.front=coach.rear=0;
       coach.hidden.delete('softTop');coach.hidden.delete('sideGlass');
       reference=0;
       rerender();
    }):null,
    car.record
      ? row(
          button('Edit', () => vehicleDraft(car.record, (c) => add(c, true)), 'minor'),
          button('Save project', () => saveVehicle(car), 'primary', 'download')
        )
      : null,
    div('grid2 vehicleActions',button('Parts layout', () => jump('layout'), 'minor', 'layers'),compare),
    downloadControl,
    familyPanel(fleet,car,variant,pick,jump)
  );
}
function layers(active, map) {
  const flags = Object.entries(map).map(([id, label]) =>
    check(label, !active.hidden.has(id), (on) => {
      if(active===body){body.isolated=null;delete body.cabinView;}
      if(active===reviewState)reviewState.isolated=null;
      if (on) active.hidden.delete(id);
      else active.hidden.add(id);
      // Keep the presets and the wheel / brake action in sync with manual selections.
      if((active===body||active===reviewState)&&mode==='study')rerender();
      else if(active===coach && ['softTop','sideGlass','frontLeft','frontRight','rearLeft','rearRight'].includes(id))rerender();
      else stage.update(true);
    })
  );
  return div(
    'advanced',
    div('grid2', ...flags),
    button(
      'Show all layers',
      () => {
        if(active===body){body.isolated=null;delete body.cabinView;}
        if(active===reviewState)reviewState.isolated=null;
        active.hidden.clear();
        rerender();
      },
      'inline',
      'layers'
    )
  );
}
function paint(config=body, choices=paintOptions, change) {
  const group = div(choices === gpPaint ? 'swatches gpFinishes' : 'swatches');
  group.setAttribute('role', 'group');
  group.setAttribute('aria-label', 'Body color');
  choices.forEach(([name, color], i) => {
    const b = button(
      '',
      () => {
        config.paint = i;
        for (const sib of group.children) pressed(sib, b === sib);
        change?.();
        stage.update();
      },
      ''
    );
    b.style.backgroundColor = color;
    b.append(ico('check'));
    b.title = name;
    b.setAttribute('aria-label', name);
    pressed(b, config.paint === i);
    group.append(b);
  });
  return group;
}
function runningGear({wheel},review){
  const tire=tireSize(wheel.code);
  const sources=new Set(wheel.refs);
  const lines=[
    ['Nominal section',length(tire.section,1)],
    ['Unloaded diameter',length(tire.diameter,1)],
    ['Rim seat',length(tire.bead,1)],
    ['Lug circle','5 × '+length(wheel.pcd,1)]
  ];
  for(const [key,name] of [['front','Front'],['rear','Rear']]){
    const datum=wheel.brakes?.[key],ref=braking(datum);
    if(!ref)continue;
    sources.add(ref.source);
    lines.push([name+' '+(ref.drum?'drum bore':ref.vented?'vented disc':'disc'),length(ref.diameter)]);
    if(ref.thickness)lines.push([name+' thickness',length(ref.thickness,2)]);
    if(ref.maximumThickness)lines.push([name+' maximum',length(ref.maximumThickness,2)]);
    if(ref.part)lines.push([name+' example',ref.part]);
  }
  if(wheel.turning){
    const {source,diameterFt,lockTurns}=wheel.turning;
    sources.add(source);
    lines.push(['Turning circle',diameterFt+' ft · diameter'],['Lock to lock',lockTurns+' turns']);
  }
  return details('Wheels and brakes',list(lines),
   small('One representative tire option. The diameter comes from the size code. Actual tire shape, wheel offset and clearance require separate checks.'),
   review?small(review.wheelNote||'The visible wheel has nine openings and a dark backing. The brake references below are separate catalog examples.') :
   small(wheel.brakes?'Hide a wheel to see its brake. Only listed brake dimensions constrain the shape. Calipers, castings and mounting depths are illustrative.':'Hardware shown behind the wheels is illustrative. Brake dimensions have not been assigned.'),
   wheel.note?small(wheel.note):null,
   wheel.brakeNote?small(wheel.brakeNote):null,
   links([...sources].map(k=>info.fleet.sources[k])));
}
function information(group,option,review) {
  const v = variant,
    ref = group[reference] || group[0],
    d = ref?.dims || {};
  const choices = Object.entries(dimNames)
    .filter(([k]) => d[k])
    .map(([key, name]) => [
      name,
      length(d[key], key === 'wheelbase' ? 2 : 1) + (car.record ? ' · ' + car.record.basis[key] : ''),
    ]);
  return section(
    div(
      'spread',
      title('Vehicle record', 3, 'book'),
      status(car.code ? car.code + ' body' : 'Local project', !!car.record)
    ),
    list([
      ['Body', option?.body||v.body],
      ['Tire study',option?.wheel.code],
      ['Engine', v.engine],
      ['Transmission', v.transmission],
      ['Catalog codes', v.ident],
    ]),
    v.note ? small(v.note) : null,
    option?runningGear(option,review):null,
    option?rotorReferences(car):null,
    rideButton(car,option,ref),
    transmissionButton(car,v),
    factoryButton(car,v,option),
    car.partGroups?.length ? button('GM parts leads',()=>jump('references',{
       group:'components',query:[car.year,car.make,car.model].join(' ')
    }),'minor','layers'):null,
    mode!=='dimensions'&&applicable(car,v)&&!option?measureButton(car,v,option,ref):null,
    choices.length
      ? details(
          'Reference dimensions',
          list(choices),
          small(ref?.label || car.origin),
          ref?.source ? links([info.fleet.sources[ref.source]]) : null,
          small(
            'Factory measurements apply to the original application. Modifications and the visual reconstruction can differ.'
          )
        )
      : null,
    car.refs.length
      ? details(
          'Sources & application',
          small(car.origin),
          links(car.refs.map((id) => info.fleet.sources[id]))
        )
      : null,
    car.record?.source ? details('Your evidence', txt(car.record.source)) : null,
    button('Contribute a correction', () => jump('contribute'), 'inline', 'edit')
  );
}
function benchControls() {
  const launch = (study) => openBench(variant.host, tx, study, startGarage);
  const s = select(
    'Transmission study',
    [
      ['original', '4T65-E HD · stock'],
      ['revised', '4T80-E · swap study'],
    ],
    tx,
    (id) => {
      tx = id;
    }
  );
  return section(
    div('spread', title('Swap Bench', 3), status('Research', true)),
    label('Transmission study', s),
    button('Open assembly', () => launch('install'), 'primary', 'arrow'),
    button('Exploded view', () => launch('explode'), 'minor', 'layers'),
    details(
      'Advanced studies',
      div(
        'grid2',
        ...[
          ['case', 'Case'],
          ['mount', 'Mounts'],
          ['drain', 'Service'],
          ['catalog', 'Compare'],
        ].map(([key, name]) => button(name, () => launch(key)))
      ),
      small(
        'The transmission changes inside Swap Bench. The exterior view and vehicle record retain their own configuration.'
      )
    ),
    small(
      variant.host === 'riv'
        ? 'Placement and mount geometry are provisional. There is no verified bolt-in result.'
        : 'The stock side-cover gap is unresolved. Compare the frame variants before interpreting the swap.'
    )
  );
}
// Both controls edit the same display-only separation. Sliding must also
// update the dock selection used in saved view captions.
function assemblyControls(config, preset, label, name) {
  const toggle = segment(
    label,
    [
      ['assembled', 'Assembled', 'cube'],
      ['exploded', 'Exploded', 'split'],
    ],
    config.spread ? 'exploded' : 'assembled',
    (mode) => {
      config.spread = mode === 'exploded' ? preset : 0;
      rerender();
    },
    true
  );
  const [assembled, exploded] = toggle.children;
  const amount = sliderRow(name, config.spread, (value) => {
    config.spread = value;
    pressed(assembled, !value);
    pressed(exploded, value);
    stage.update(true, true);
  });
  return { toggle, amount };
}
function exterior(detail, assembly, interior, finishes) {
  const showBody = !!detail,
    cfg = showBody ? body : frame;
  const hasCabin = showBody && info.geometry.stock.cabin === cabinRevision;
  const inside = hasCabin && cabinSelection(body);
  const cap = inside ? 'Interior' : showBody ? (mode==='study'?'Body study':'Exterior') : 'Front cradle study';
  const controls = [];
  if (showBody && !inside && body.style === 'stock' && allNative(info.geometry.stock))
    controls.push(small('Original-resolution Riviera body · 1997 reference'));
  if (showBody && body.silverArrow) controls.push(small(body.arrowDetails
    ? 'Silver Arrow · Estimated quarter emblems, unnumbered dash plaque, embroidery and chrome finish. Inspect Driver headrest or Glove box and script below. The roof and wheels retain their 1997 shapes.'
    : 'Silver Arrow · Color preview only. This model lacks the matched surfaces for the edition details.'));
  const reset = button(
    'Reassemble',
    () => {
      if (showBody) {
        closeBody(body);
        if (stage.showing('riviera')) {
          stage.updatePose();
          preservePanel($('inspector'), () => startGarage(undefined, true));
          return;
        }
      } else frame.spread = 0;
      rerender();
    },
    'inline', 'reset'
  );
  function chooseView(id) {
    isolateBody(body, detail.shared, id === 'all' ? 'all' : 'inside');
    if (id !== 'all') {
      body.cabinView = id;
      mode = 'study';
    }
    rerender();
  }
  if (hasCabin) {
    if (supportsCD95(info.geometry.stock,car,variant)) {
      const stacks = [['reference','1997 · CD and cassette'], ['early','1995 · CD only']];
      if (supportsTape95(info.geometry.stock,car,variant)) stacks.push(['tape',stockConsole(body) ? '1995 · Cassette and console CD' : '1995 · Cassette']);
      const stack = hasTape(body) ? 'tape' : body.cabin95 ? 'early' : 'reference';
      controls.push(label('Center stack', select('Center stack', stacks, stack, id => {
        chooseStack(body, id === 'tape' ? 'tape' : id === 'early');
        rerender();
      })));
      if (body.cabin95) controls.push(small('1995 radio and climate controls in the 1997 reference cabin.' +
        (hasTape(body) ? (stockConsole(body) ? ' The CD player sits in the console.' : ' Restore the stock console to see the CD player.') : '')));
    }
    const options = [['all', inside ? 'Return to complete car' : 'Choose a view'],
      ...Object.entries(interiorViews(body,info.geometry.stock)).map(([key, view]) => [key, view.label])];
    controls.push(label('Explore interior', select('Explore interior', options, inside ? body.cabinView : 'all', chooseView)));
    if (inside) {
      controls.push(small(body.cabin95 ? 'Estimated surfaces and colors. The 1995 display shows a fixed example.' :
        '1997 US reference · Leather buckets and floor shift. Estimated surfaces and colors. Display readings are examples.'));
      if (interior.hint) controls.push(interior.hint);
      if (interior.panel) controls.push(interior.panel);
    }
  }
  if (showBody && !inside) {
    const motion = availableMotion(info.geometry.stock);
    const adjust = (key, name) => sliderRow(name, body[key], (value) => {
      body[key] = value;
      stage.updatePose();
    });
    const doors = supportsDoors(info.geometry.stock);
    if (motion.hood || motion.trunk || doors) {
      controls.push(div('panelMotion',
        motion.hood ? adjust('hood', 'Open hood') : null,
        motion.trunk ? adjust('trunk', 'Open trunk') : null,
        doors ? adjust('doorL', 'Open left door') : null,
        doors ? adjust('doorR', 'Open right door') : null
      ));
      if (doors) controls.push(small('Door opening is illustrative. Full travel shows 70°. Hinge positions and clearance are unverified.'));
    }
    controls.push(adjust('spread', 'Separate exterior parts'));
  } else if (!showBody) controls.push(assembly.amount);
  if (showBody) controls.push(finishes);
  if (hasCabin && body.separateTrim) controls.push(upholsteryControls(body, stage.update, rerender));
  if (hasCabin) controls.push(cabinSlotControls(body, rerender, stage.update, chooseView));
  if (showBody && mode === 'study') controls.push(partPicker(detail));
  if (showBody && !inside && body.style === 'stock' && body.frontPlate !== undefined) {
    controls.push(check('Front display plate', body.frontPlate, on => {
      body.frontPlate = on;
      body.hidden.delete('plate');
      reconcileBody(body, detail.shared);
      rerender();
    }));
  }
  if (showBody && !inside && body.style === 'cut') controls.push(links([cutReference]));
  if (showBody && !inside && body.style !== 'stock' && info.geometry.mod)
    controls.push(
      check('Deck lip', body.spoiler, (v) => {
        body.spoiler = v;
        if(!v)body.hidden.delete('lip');
        reconcileBody(body,detail.shared);
        rerender();
      })
    );
  controls.push(details(el('span','summaryName',ico('eye'),'Visible layers'), layers(cfg, showBody ? availableLayers(body,detail.shared) : frameLayers)));
  if(showBody&&mode==='study')controls.push(detailedExport(detail),photoButton(car,variant,bodyOptions().option,null,body.style));
  if(body.power && showBody && !inside){
    controls.push(button('Inspect '+body.power.engine+' engine',()=>jump('engine',body.power.engine),'minor','cube'));
    if(body.power.meta.transmissions)controls.push(note(body.power.engine+' with '+transmissionLabel(body.power)+'. The transmission and front axles are separate study layers. Mounting and travel are unverified.'));
    else if(body.power.engine==='L36')controls.push(note('L36 engine and 1997 reference exterior. The standard 4T65-E is not modeled.'));
  }else if(detail?.shared)controls.push(note('Shared 1997 shell, cabin and styling. Engine and transmission geometry are omitted. Check the selected year’s equipment separately.'));
  if(!showBody)controls.push(small('Reconstructed frame and steering only. Stock side-cover clearance is unresolved.'));
  const panel = section(div('spread', title(cap, 3, 'layers'), inside ? button('Complete car', () => {
    isolateBody(body,detail.shared,'all');
    rerender();
  }, 'inline', 'reset') : reset), ...controls);
  if (showBody) panel.classList.add('bodyControls');
  return panel;
}
function layerPicker(cfg,names,choose) {
 const items=Object.entries(names);
 const visible=items.filter(([id])=>!cfg.hidden.has(id));
 const value=visible.length===items.length?'all':visible.length===1?visible[0][0]:'selection';
 const options=[['all','Complete assembly'],...items];
 if(value==='selection')options.push(['selection',visible.length+' visible groups']);
 return label('Isolate part',select('Isolate part',options,value,id=>{
   if(id==='selection')return;
   choose(id);
   rerender();
 }));
}
function partPicker(detail) {
 return layerPicker(body,availableLayers(body,detail.shared),id=>{
   isolateBody(body,detail.shared,id);
   if(id==='inside'&&info.geometry.stock.cabin===cabinRevision)body.cabinView='cockpit';
 });
}
function reviewControls(table,option,assembly) {
 const cfg=reviewState;
 const reset=button('Reassemble',()=>{cfg.spread=0;rerender();},'inline','reset');
 const save=button('Export visible parts · GLB',()=>{
   try{
     const blob=exportReview(stage.visibleAssembly('review'),cfg,table);
     const study=table.cabinViews?'visual-study':'exterior-study';
     const name=['REVision',car.year,car.make,car.model,variant.trim,study,cfg.isolated].filter(Boolean).join('-');
     download(name+'.glb',blob,'model/gltf-binary');
   }catch(error){explain(error);}
 });
 const studying=mode==='study';
 const panel=section(
   div('spread',title(studying?'Body study':table.cabinViews?'Body and cabin':'Exterior',3,'layers'),reset),
   table.cabinViews?small('Estimated surfaces and cabin positions. No powertrain or verified fit. Choose a cabin view to look inside.'):
     small('Stock appearance study · Estimated surfaces. Cabin and powertrain omitted. Fit remains unverified.'),
   table.equipment?small(table.configuration+'.'):null,
   assembly.amount,
   studying?layerPicker(cfg,table.layers,id=>isolateReview(cfg,table,id)):null,
   details(el('span','summaryName',ico('eye'),'Visible layers'),layers(cfg,table.layers)),
   studying?details(el('span','summaryName',ico('download'),'Use in Blender'),save,
     small('Visible surfaces in assembled positions, in metres. The origin is midway between the front hubs.')):null,
   studying?photoButton(car,variant,option,null,null,{camera:reviewFrame(table),status:'Exterior study'}):null,
   details('Model and sources',table.equipment?null:small(table.configuration+'.'),small(table.reference.note),
     list(Object.entries(table.nominalMM).map(([k,v])=>[dimNames[k],length(v,2)])),
     small('Wheel offset is unknown. Loaded height and seams are estimates. Changing the diagram leaves the model unchanged.'),
     links([info.fleet.sources[table.reference.source],...table.sources.map(([label,key])=>[label,info.fleet.sources[key][1]])]))
 );
 panel.classList.add('bodyControls');
 return panel;
}
function profileInfo(opt,detail,sedan,review){
 if(!opt)return null;
 const uses=profileUses(fleet,opt.id);
 const years=yearRanges(uses.map(row=>row.car.year));
 const base=opt.spec.reuse;
 return details(uses.length>1?'Shared body · '+years:'Body profile · '+years,
   small(opt.spec.name+' · '+uses.length+' selection'+(uses.length===1?'':'s')),
   sedan?small('Only the US 1997 GTP sedan uses this ' + info.geometry.gp97.status.toLowerCase() + '. The shared profile below describes schematic views.'):
   review?small((review.sharedNote || 'The study applies only to this year and trim.') + ' The shared profile below is a separate proportion guide.'):
   opt.spec.diagramOnly?small('Only the dimension diagram is available for this selection.'):
   detail?small('The detailed 1997 Riviera retains its original project coordinates. Year-specific tables are kept separately.'):
     small('Only an emergency placeholder is available for the exterior. Its panels and part positions are estimates.'),
   base?small('Shares controls with '+info.profiles[base.from].name+'. '+base.reason):null,
   list([...new Set(uses.map(item=>item.car.year))].map(y=>[y,uses.filter(r=>r.car.year===y).map(r=>r.variant.trim).join(' / ')])),
   small('Sharing a body does not confirm interchange of parts, mounts or powertrains.'));
}
function noModel() {
  stage.placeholder(
    div('eyebrow', 'Catalog record'),
    title('No 3D assembly yet'),
    txt('This selection has its own record. It does not use the geometry of another model year.'),
    row(
      button('Add evidence', () => jump('contribute'), 'primary', 'edit'),
      car.make === 'Pontiac'
        ? button('See 1997 GTP', () =>
            pick(fleet.find((c) => !c.record && c.model === 'Grand Prix' && c.year === 1997))
          )
        : null
    )
  );
}
function detailedExport(detail){
 const save=button('Export visible parts · GLB',()=>{
   try{
     const blob=exportBody(stage.visibleAssembly('riviera'),car,variant,body,detail.shared);
     download(bodyFile(car,variant,body,detail.shared),blob,'model/gltf-binary');
   }catch(err){explain(err);}
 });
 return details(el('span','summaryName',ico('download'),'Use in Blender'),save,
  small('Visible parts use the same surfaces as the viewer, in assembled positions. Metres, origin on the ground midway between axles. These are open surfaces with estimated interfaces.'),
  body.cabinSlots || body.surfaces ? small('Visible local parts, placements and materials are included. The stock model ZIP stays unchanged.') : null,
  detail.shared?small(body.power?'1997 reference exterior with L36. '+(transmissionLabel(body.power)||'Transmission omitted.'):'The file references the 1997 exterior and excludes the powertrain.'):null);
}
function studyExport(opt,ref){
 const save=button('Export visible parts · GLB',async()=>{
   const name=studyName(car,variant,opt,coach);
   save.disabled=true;
   save.textContent='Preparing parts…';
   try{
     const bytes=await exportStudy(car,variant,opt,ref,coach,info.fleet.sources);
     download('REVision-'+name+'.glb',bytes,'model/gltf-binary');
   }catch(err){
     explain(err);
   }finally{
     save.disabled=false;
     save.textContent='Export visible parts · GLB';
   }
 });
 return details(el('span','summaryName',ico('download'),'Use in Blender'),save,
   small('Placeholder surfaces in assembled positions, in metres. The origin is between the front hubs. Open meshes are for styling, not printing or test fitting.'));
}
function brakePicker(option) {
 const options=exteriorOptions(car,variant,info.profiles);
 const base=options.find(item=>item.body===form)||options[0];
 if(!base?.wheel.brakes)return null;
 function axleOptions(axle){
   const choices=brakeChoices(base,axle);
   if(!choices.length)return null;
   const index=coach[axle]||0;
   const current=choices[index],p=braking(current,axle);
   const name=axle==='front'?'Front':'Rear';
   const title=name+' brake study';
   const wheels=[axle+'Left',axle+'Right'];
   const visible=wheels.some(k=>!coach.hidden.has(k));
   const toggle=()=>{for(const key of wheels){
        if(visible)coach.hidden.add(key);
        else coach.hidden.delete(key);
      }
      coach.hidden.delete(axle+'Brakes');
      rerender();
   };
   const picker=choices.length>1?label(title,select(title,
     choices.map((item,i)=>[i,brakeLabel(item)]),index,k=>{coach[axle]=Number(k);rerender();})):
      small(name+' · '+brakeLabel(current));
   const values=[[p.drum?'Drum bore':'Disc diameter',length(p.diameter,2)]];
   if(p.drum&&p.outside)values.push(['Casting OD',length(p.outside,2)]);
   if(p.thickness)values.push(['New thickness',length(p.thickness,2)]);
   else if(!p.drum)values.push(['Drawn thickness','Estimated']);
   if(p.maximumThickness)values.push(['Published maximum',length(p.maximumThickness,2)]);
   if(p.part){
     values.push(['Height',length(p.height,2)],['Center bore',length(p.centerBore,2)],['Mounting holes',p.holes+' × Ø '+length(p.boltDiameter,2)]);
     if(p.depth)values.push(['Depth',length(p.depth,2)]);
     values.push(['Part bolt circle',p.boltCircle?length(p.boltCircle,1):'Unverified · holes omitted']);
   }
   return div('stack',picker,current.note?small(current.note):null,
     button(visible?'Reveal '+axle+' brakes':'Show '+axle+' wheels',toggle,'inline'),
     details(name+' brake dimensions',list(values),
       small(p.part?'Replacement example. The axle, mounting offset and undimensioned sections are provisional.':'The published measurements constrain only the listed features.'),
       links([info.fleet.sources[p.source]])));
 }
 return details(el('span','summaryName',ico('brake'),'Brake options'),axleOptions('front'),axleOptions('rear'),
   option.wheel.brakeNote?small(option.wheel.brakeNote):null,
   small('Select each axle independently for comparison. These combinations have no fit or braking validation.'));
}
function studyControls(opt,group,ref,assembly){
 const onZero=()=>{coach.spread=0;rerender()};
 const glassDown=coach.hidden.has('sideGlass');
 const roofDown=coach.hidden.has('softTop');
 const preset=glassDown!==roofDown?null:roofDown?'down':'up';
 const refs=unique([...opt.spec.refs,...opt.wheel.refs]);
 return section(
   div('spread',title('Emergency placeholder',3,'layers'),status('Estimate',true)),
   small('This rough body is for proportion checks only. Panel shapes and part positions are unverified.'),
   opt.spec.popups?segment('Headlamps',[['closed','Closed'],['raised','Raised']],opt.features.raised?'raised':'closed',id=>{
      coach.raised=id==='raised';rerender();
   }):null,
   opt.spec.softTop?div('stack',segment('Roof',[['up','Top up'],['down','Open']],preset,id=>{
      for(const key of ['softTop','sideGlass']){
         if(id==='down')coach.hidden.add(key);
         else coach.hidden.delete(key);
      }
      rerender();
   }),small('Height is quoted with the top up. Open view hides the fabric and door glass. The folding mechanism is unmodeled.')):null,
   div('separation', assembly.amount, button('Reassemble',onZero,'inline','reset')),
   ref.illustration?note('The selected table omits track widths. The 3D wheels use provisional spacing. See dimensions and sources.',true):null,
   brakePicker(opt),
   details(el('span','summaryName',ico('eye'),'Visible layers'),layers(coach,choicesFor(opt))),
   studyExport(opt,ref),
   photoButton(car,variant,opt,ref),
   checksButton(car,variant,opt,ref,({car:c,variant:v,option,index})=>pick(c,v,{placeholder:true,body:option.body,index})),
   measureButton(car,variant,opt,ref),
   details('Dimensions and sources',profilePicker(group,ref)),
   details('How it was built',
     list([['Tire example',opt.wheel.code],['Bolt circle study','5 × '+length(opt.wheel.pcd)],[ref.dims.frontOverhang?'Front overhang':'Est. front overhang',length(diagramDimensions(ref.dims,opt.measurement).frontOverhang??opt.spec.overhang,1)]]),
     small(opt.spec.basis),links(refs.map(id=>info.fleet.sources[id])),
     details(Object.hasOwn(choicesFor(opt),'frontHolder') ? 'Front and rear plate templates' : 'Rear plate template',
       list([['Plate',[plate.width,plate.height].map(mm=>length(mm,1)).join(' × ')],['Slot centers',[plate.horizontal,plate.vertical].map(mm=>length(mm,2)).join(' × ')]]),
       small('Generic passenger blank from the Texas specification. The seat, corner rounding and angle are estimated. Attachment points on the car are unknown.'),links([plateSource])),
     small('Representative wheel and trim. Tire diameter uses the unloaded size code. Suspension, offset, brakes, panel gaps and mounting points are unverified.')),
   small('The selected dimensions place the axles and scale the body. The panels are estimates. Do not use mesh readings for fit.')
 );
}
export function startGarage(go,retainDetailedView=false) {
  if (typeof go === 'function') jump = go;
  const dock = $('dock'),
    supported = applicable(car, variant);
  const {option,choices,group} = bodyOptions(),
    ref = group[reference] || group[0];
  const d = ref?.dims || {},
    diagram = canShowDimensions(d);
  const models = availability(fleet,car,variant,option,info.geometry.review);
  const { detail, cradle, grandPrix: sedan, review, placeholder } = models;
  selectFinishes(body,car,variant);
  configureBody(body,info.geometry,car,variant,detail);
  if (initialCabin) {
    if (detail && info.geometry.stock.cabin === cabinRevision && validView && (!reference95 || initialCar)) {
      if (initialCar) chooseStack(body,reference95);
      isolateBody(body,detail.shared,'inside');
      body.cabinView = initialCabin;
      if (info.geometry.stock.cabinStorage && cabinSelection(body)?.parts?.includes('console'))
        selectStorage(body,link.get('example'));
      if (!reference95 && hasMediaControls(info.geometry.stock.cabinRadio)) {
        const example = link.get('example');
        if (example === 'loaded') changeReading(body,'photo');
        if (example === 'extended') for (const key of ['bass','treb','fade','bal']) changeReading(body,key);
      }
      mode = 'study';
    }
    initialCabin = null;
  }
  mode = garageMode(models, mode);
  const useBody = mode === 'placeholder';
  const useStudy = !!(detail || cradle || sedan || review) && mode !== 'dimensions' && !useBody;
  const level = useBody ? 'Emergency placeholder' : mode === 'frame' ? 'Front cradle study' : useStudy ? models.label
    : diagram ? 'Dimensions only' : 'Catalog only';
  $('eyebrow').replaceChildren(
    car.record ? 'Personal project' : info.geometry.stock || info.geometry.gp97 ? info.brand.library : info.brand.library + ' Core',
    el('span', 'level', ' / ' + level)
  );
  $('subject').replaceChildren(el('span', 'year', car.year + ' '), car.make + ' ' + car.model);
  $('subtitle').textContent = [variant.trim, variant.engine, variant.power, variant.transmission]
    .filter((s) => s && s !== 'unknown')
    .join('   ·   ');
  $('legend').textContent = '';
  if(detail?.shared&&useStudy)$('subtitle').textContent=body.power
    ? variant.trim+' · L36 · 1997 exterior · '+(transmissionLabel(body.power)||'Transmission omitted')
    : variant.trim+' · Shared 1997 exterior · Powertrain omitted';
  if(useBody)$('subtitle').textContent = [variant.trim,option.body,variant.engine,option.wheel.code].join('   ·   ');
  if(sedan && useStudy && mode!=='frame')$('subtitle').textContent='GTP · B4S · US sedan · ' + (gp.expanded ? 'Assembly study' : 'Exterior only');
  if (!useBody && !useStudy && ref?.source)
    $('subtitle').textContent = variant.trim + '   ·   ' + ref.label + '   ·   Reference diagram';
  dock.replaceChildren();
  const downloadControl = vehicleDownload(car, variant, option?.body || variant.body, detail, useStudy || useBody);
  const panel = [pickers(choices, option, downloadControl)];
  if (detail || cradle || sedan || review) {
    const modes = segment(
      'Display mode',
      [
        ...(detail || sedan || review ? [['model', 'Car', 'cube'], ['study', 'Body study']] : []),
        ...(cradle ? [['frame', 'Front frame', 'cube']] : []),
        ...(diagram ? [['dimensions', 'Dimensions', 'ruler']] : []),
      ],
      mode,
      (v) => {
        const restore=v==='model'&&(review?reviewState.isolated:detail&&body.isolated);
        if(restore&&review)isolateReview(reviewState,review,'all');
        else if(restore)isolateBody(body,detail.shared,'all');
        if(sedan && v==='model')reassembleGrandPrix(gp);
        const keep=!restore&&!!(detail||review)&&mode!=='dimensions'&&v!=='dimensions'&&stage.showing(review?'review':'riviera');
        mode = v;
        preservePanel($('inspector'),()=>startGarage(undefined,keep));
      }
    );
    if(supported)modes.append(button('Swap Bench', () => openBench(variant.host, tx, 'install', startGarage), 'launch'));
    panel.push(section(modes));
  }
  if (placeholder && diagram && !useStudy) {
    const coreRiviera = !info.geometry.stock && option.spec.detailFrom;
    const message = coreRiviera
      ? info.desktopModel
        ? downloadControl
          ? 'Install the stock package above to explore the car, cabin and powertrain.'
          : 'Install the 1997 Riviera in Garage to use its exterior as a reference for supported years.'
        : 'The detailed Riviera is available in REVision for Windows and the offline stock viewer.'
      : 'No detailed exterior is available for this selection. The emergency model estimates the body shape.';
    panel.push(section(
      useBody ? null : small(message),
      button(useBody ? 'Return to dimensions' : 'Show emergency placeholder', () => {
        mode = useBody ? 'dimensions' : 'placeholder';
        rerender();
      }, 'minor', useBody ? 'ruler' : 'cube')
    ));
  }
  if(useBody){
     const assembly = assemblyControls(coach, 82, 'Assembly', 'Separate exterior parts');
     panel.push(studyControls(option,group,ref,assembly));
     dock.append(assembly.toggle, paint(coach));
     stage.show('exterior',[],lib=>modelView(lib,option,renderDimensions(ref),coach));
  }else if (useStudy && sedan && mode !== 'frame') {
    const assembly=assemblyControls(gp,75,'Assembly',gp.expanded?'Separate components':'Separate exterior parts');
    const inspect=mode==='study';
    const controls=grandPrixControls({cfg:gp,car,variant,option,ref,assembly,inspect,rerender});
    panel.push(controls.panel);
    dock.append(assembly.toggle, paint(gp,gpPaint));
    const cockpit=gp.only==='study.dash'||gp.only==='study.cabin';
    const initial=({under:'below',bay:'above',glass:'side',front:'quarter',corners:'quarter'})[gp.only.slice(6)];
    stage.show('gp97',['gp97'],(lib,study)=>({
      ...grandPrixView(study,gp,lib.floor),pick:controls.pick,
      startView:gp.only.startsWith('study.')?initial:null,
    }),cockpit?['interior','instruments',...stage.carViews]:stage.bodyViews);
    if(supported)panel.push(benchControls());
  }else if (useStudy && review) {
    const assembly = assemblyControls(reviewState, 82, 'Assembly', review.cabinViews?'Separate parts':'Separate exterior parts');
    panel.push(reviewControls(review,option,assembly));
    const colors = paint(reviewState, finishes(review));
    if (review.swatches) colors.classList.add('reviewFinishes');
    dock.append(assembly.toggle, colors);
    const views=review.cabinViews&&!reviewState.isolated?[...stage.bodyViews,...Object.keys(review.cabinViews)]:stage.bodyViews;
    if(!retainDetailedView)stage.show('review',['review'],lib=>reviewModel(lib,reviewState,review),views);
  }else if (useStudy) {
    const assembly = detail ? null : assemblyControls(frame, 85, 'Cradle view', 'Separate systems');
    const inside = detail && cabinSelection(body);
    body.separateWheel = !!detail && supportsWheel(info.geometry.stock);
    body.separateTrim = !!detail && supportsTrim(info.geometry.stock);
    body.arrowDetails = body.silverArrow && body.separateTrim && supportsArrow(info.geometry.stock);
    const samples = detail && !inside && paint(body, paintOptions, () => finishes.refresh());
    const finishes = detail && finishControls(body, () => {
      if (samples) Array.from(samples.children).forEach((b, i) => pressed(b, body.paint === i));
      for (const b of dock.querySelectorAll('[data-trim]')) pressed(b, (body.cabinTrim ?? 'gray') === b.dataset.trim);
      stage.update();
    }, info.geometry.stock.cabin === cabinRevision);
    const interior = inside ? cabinControls(body, inside, dock, info.geometry.stock, stage.update, finishes.refresh) : {};
    panel.push(exterior(detail, assembly, interior, finishes));
    if (detail) {
      const pick = interior.pick;
      const styles = bodyStyles(body, info.geometry);
      if (!inside && styles.length > 1) dock.append(
        segment(
          'Body style',
          styles,
          body.style,
          (v) => {
            body.style = v;
            reconcileBody(body,detail.shared);
            rerender();
          },
          true
        )
      );
      if (samples) dock.append(samples);
      if(!retainDetailedView || inside)stage.show('riviera',bodyResources(body),lib=>({ ...riviera(lib,detail.shared,car), pick }),
        inside?stage.interiorViews:stage.bodyViews);
    } else {
      dock.append(assembly.toggle);
      stage.show('grand-prix', ['chassis'], grandPrix, stage.carViews, 'quarter');
      if(option)panel.push(section(measureButton(car,variant,option,ref,sedan?info.geometry.gp97:null)));
    }
    if(supported)panel.push(benchControls());
  } else if (diagram) {
    const plot=diagramDimensions(d,measurementFor(car,variant,option?.body||variant.body));
    panel.push(
      section(
        title('Dimension guide', 3, 'ruler'),
        measureButton(car,variant,detail||review?null:option,ref,sedan?info.geometry.gp97:null),
        profilePicker(group, ref),
        note(
          plot!==d?'The front overhang is derived from the two Canadian overhangs and the selected wheelbase and length. The remaining lines use the selected table.':
          'Lines show entered or published dimensions. ' +
            (d.frontOverhang && d.wheelbase
              ? 'Axles are positioned from the front overhang.'
              : 'The body and axle diagram have no assumed front overhang. Display spacing has no physical meaning.')
        ),
        small('A diagram does not establish sheet metal, suspension travel or fit.')
      )
    );
    const report = diagramAccuracy(ref, plot !== d);
    stage.show('diagram', [], () => ({ ...dimensions(plot), assess: () => report }), ['axon', 'above', 'side', 'front', 'quarter']);
  } else noModel();
  if (supported && !useStudy) panel.push(benchControls());
  if (!useStudy && !useBody && !diagram)
    panel.push(
      section(status('Catalog only', true), txt('No vehicle geometry is assigned to this configuration.'))
    );
  if(option)panel.push(section(profileInfo(option,detail,sedan,review)));
  panel.push(information(group,option,review));
  if (supported && detail)
    panel.push(
      section(
        title('Related hardware', 3),
        small('Aftermarket examples. Verify identity and seat geometry independently.'),
        row(
          button('Wheel nut', () => jump('hardware', 'wheel-nut-611-964-1'), 'minor'),
          button('Wheel stud', () => jump('hardware', 'wheel-stud-610-254'), 'minor')
        )
      )
    );
  $('inspector').replaceChildren(...panel);
}

function profilePicker(group, ref) {
  if (!ref?.source) return null;
  const sources = links([info.fleet.sources[ref.source]]);
  const alternative = group.length > 1;
  function compare() {
    const base = ref;
    const pairs = Object.entries(base.values).map(([k, v]) => [dimNames[k], number(v) + ' ' + base.unit]);
    const comparisons = group
      .filter((item) => item !== base)
      .map((alt) => {
        const rows = deltaRows(base.dims, alt.dims).map(([key, delta]) => [
          dimNames[key],
          (delta > 0 ? '+' : '') + length(delta, 2),
        ]);
        return div(
          'datum',
          title(alt.label, 3),
          list(rows),
          small(alt.note),
          links([info.fleet.sources[alt.source]])
        );
      });
    dialog(
      'Compare published dimensions',
      small([car.year, car.make, car.model, variant.trim].join(' · ')),
      title('Reference · ' + base.label, 3),
      list(pairs),
      links([info.fleet.sources[base.source]]),
      note(
        'Differences below show each alternate minus the selected source. Rounding, market, equipment and measuring points may all contribute. Conversions preserve the source precision limits.'
      ),
      ...comparisons
    );
  }
  return div(
    'stack',
    alternative
      ? label(
          'Dimension set',
          select(
            'Dimension set',
            group.map((t, i) => [i, t.label]),
            reference,
            (v) => {
              reference = Number(v);
              rerender();
            }
          )
        )
      : null,
    list(Object.entries(ref.values).map(([k, v]) => [dimNames[k], number(v) + ' ' + ref.unit])),
    small(ref.note),
    sources,
    ref.illustration?div('datum',title('Drawing only',3),
        list(Object.entries(ref.illustration.values).map(([k,v])=>[dimNames[k],number(v)+' '+ref.illustration.unit])),
        small(ref.illustration.note),links([info.fleet.sources[ref.illustration.source]])):null,
    alternative ? button('Compare sources', compare, 'minor', 'layers') : null
  );
}
