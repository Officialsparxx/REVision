import {info,el,small,div,button,title,links,dialog,length,list,note,details} from './ui.mjs';
import {dimNames,renderDimensions} from './vehicles.mjs';
import {sectionNames,sectionSize,measurementFor} from './measurements.mjs';
import {elevationModel,stationPlot,studyElevation,underbodyPlot} from './coach/elevation.mjs';

const signed=v=>v==null?'—':(v>0?'+':'')+length(v,1);
export function table(head,rows){
  const row=(values,tag)=>el('tr','',...values.map(x=>el(tag,'',x)));
  return el('table','measureGrid',el('thead','',row(head,'th')),
     el('tbody','',...rows.map(cells=>row(cells,'td'))));
}
export function measureButton(car,v,opt,ref,study=null) {
  const body=opt?.body||v.body;
  const m=measurementFor(car,v,body);
  if(!m||!ref)return null;
  function show(){
    const d=ref.dims,base=elevationModel(study?null:opt,renderDimensions(ref),m);
    const model=study?studyElevation(base,study):base;
    const {fit,checks,frame}=model;
    const section=Object.entries(sectionNames).map(([k,label])=>[
      k+' · '+label,m.cm[k]?length(10*m.cm[k],0):'—',
      checks[k]?length(checks[k],1):'—']);
    const dims=Object.entries(sectionSize).map(([key,k])=>[
      dimNames[k],m.cm[key]?length(10*m.cm[key],0):'—',d[k]?length(d[k],2):'—']);
    const where=car.year+' · '+car.make+' '+car.model+' · '+v.trim+' · '+body;
    const how=study?'The study divides the 6 mm rounding difference equally between both ends. F and G use the centerline bumper covers. The selected reference below does not change the mesh.':d.frontOverhang?
      'The selected table locates the front axle directly. The survey is shown for comparison.':
      fit?.usable?
      'The selected length minus the wheelbase leaves '+signed(fit.residual)+' relative to F + G. The diagram splits this difference equally between both ends.':
      'The source and selected dimensions do not support combining these overhangs. The dimension guide keeps the axes separate.';
    const active=frame?.baseSweep?.map((v,i)=>v?['A','B'][i]:'').filter(Boolean).join(' and ');
    const naming=study?'Accuracy · Estimated · Low confidence. Schematic from the '+study.status.toLowerCase()+'. The table uses assembled mesh coordinates.':
      frame?'Accuracy · Rough placeholder · Low confidence. The outline shows estimated center sections and side windows.':'Accuracy · Diagram · Moderate confidence in table values. The outline shows length and height only.';
    dialog(study?'Body measurements · '+study.status:frame?'Body measurements · Placeholder':'Body measurements · Diagram',
      div('stack',title(where,3),small('Transport Canada · CVS 2026.1 · '+car.year+' record '+m.row+
        (m.compiled?' · compiled '+m.compiled:' · compilation year unavailable')),small(m.series)),
      div('datum',stationPlot(model),small(naming+' Brown guides show the Canadian overhangs and glass bases.')),
      ...(m.note?[note(m.note,true)]:[]),
      table(['Section','CVS',frame?'Model':'Mesh'],section),
      study?div('stack',
        !m.note?note('The Canadian row groups several sedans. Its GTD label does not establish an exact US GTP match.',true):null,
        small('A is unresolved. Extending both profiles meets at '+length(checks.frontExtension,1)+' from the nose, ahead of the visible glass. The top of the modeled dark band is at '+length(checks.frontBand,1)+'.'),
        small('B uses the top of the rear dark band. Measuring to the outer seal instead gives '+length(checks.rearSeal,1)+'. Both edges are estimates.'),
        small('C and D share the tallest clear opening, '+length(checks.station,1)+' behind the front axle. E spans the outer edges of the estimated roof joint moldings.')):
        small(frame?'C and D are sampled at the same station in the largest unobstructed vertical glass opening. E depends on the roof seam or rail definition and remains a reference.':'The existing Riviera study has no automatic section check.'),
      m.glassCaution?small(m.glassCaution):small('The roof width E is distinct from the widest point on the body.'),
      div('datum',title('Axle placement',3),small(how),fit?list([
         ['CVS length minus F, G and wheelbase',signed(fit.native)],
         ['Selected length minus F, G and wheelbase',signed(fit.residual)],
         d.frontOverhang&&['Selected front overhang',length(d.frontOverhang,1)],
         d.frontOverhang&&['Remaining rear overhang',length(d.length-d.frontOverhang-d.wheelbase,1)],
         fit.usable&&['Derived front overhang',length(fit.adjustedFront,1)],
         fit.usable&&['Derived rear overhang',length(fit.adjustedRear,1)]
      ]):null,small('We flag discrepancies over 30 mm for review. This is a display rule. It does not specify a fit tolerance.')),
      active?small('The model uses '+active+' to place the center of the glass at its lower edge. Agreement there is a design constraint.'):small(study?.assembly?'The grouped sedan measurements informed the glass and roof study. They are not independent validation.':'Glass locations remain independent of this reference.'),
      title('Selected source comparison',3),
      table(['Dimensions','CVS','Selected'],dims),
      small(ref.label+'. The Canadian records are in whole centimetres. Dashes indicate missing data or an unmeasured feature.'),
      details('Weight and measurement notes',
        list([['Curb mass',m.curbKg?m.curbKg+' kg':'Unknown'],['Front / rear weight',m.weight?m.weight+' %':'Unknown']]),
        small('Weight and distribution refer to the Canadian vehicle grouping. Never use them as measured loads on a specific car. A compilation year may carry across several model years.')),
      links([info.fleet.sources.cvdata,info.fleet.sources.cvguide,info.fleet.sources[ref.source]]));
  }
  return button('Body measurements',show,'minor','ruler');
}

export function rideButton(car,opt,ref){
 const spec=car.rideHeight;
 if(car.record||!opt||!spec||!ref)return null;
 return button('Ride height references',()=>{
    const tire=opt.wheel.code;
    const dims=renderDimensions(ref),model=elevationModel(opt,dims);
    const tirePair=spec.tires?.[tire];
    const z=tirePair?[tirePair[0]]:spec.z,d=tirePair?[tirePair[1]]:spec.d;
    const fmt=([a,b])=>b==null?length(a,2):length(a,2)+' – '+length(b,2);
    const h=spec.stations;
    const w=spec.datum==='w';
    const front=w?'Rear bushing bolt center relative to the ball joint low point.':'Control arm reference relative to the ball joint housing.';
    const rear=w?'Use the prescribed offset from the brake hose bracket and the trailing arm to knuckle bolt.':'Outboard control arm bolt center relative to the bearing face on the arm.';
    dialog('Ride height references',
      div('stack',title(car.year+' '+car.make+' '+car.model+' · '+opt.body,3),small('Manual application · '+spec.application),small(spec.note)),
      h?div('datum',underbodyPlot(model,h),small('Accuracy · Diagram · Moderate confidence in table values. Distances below the axles are in mm. Marks show longitudinal stations. The height of each check is measured from the ground.')):null,
      h?table(['Check','Location','Height'],h.map(([label,distance,...limits],i)=>[
        label,length(distance,1)+(i?' forward of rear axle':' behind front axle'),fmt(limits)])):null,
      z&&d?div('stack',title('Suspension measurements',3),
        tirePair?small('Row selected by tire example · '+tire):null,
        table(['Point','Value or range','Preferred'],[['Z · front',fmt(z),z[2]?length(z[2]):'—'],['D · rear',fmt(d),d[2]?length(d[2]):'—']]),
        spec.datum==='table'?small('Confirm the reference points for this suspension in the service diagrams.'):list([['Z',front],['D',rear]])):null,
      note('These are service references. The model has nominal unloaded tires. It does not establish loaded wheel height, ground clearance or an installed suspension position.'),
      links([info.fleet.sources[spec.source]]));
 },'minor','ruler');
}

export function rotorReferences(car){
 if(!car.rotorLeads?.length||car.record)return null;
 const rows=car.rotorLeads.map(code=>[code,info.fleet.rotors[code]]);
 return details('GM rotor numbers',small('Model-year listings only. Confirm axle, package, build date and supersessions separately. These numbers do not identify the 3D replacement examples.'),
    ...rows.map(([number,r])=>div('stack',title((r.axle==='front'?'Front':'Rear')+' · '+number,3),
      r.replaces.length?small('Listed replacements for '+r.replaces.join(', ')):null,
      links([info.fleet.sources[r.source]]))));
}
