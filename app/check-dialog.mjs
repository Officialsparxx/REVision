import {info,button,dialog,div,el,small,number,title,links,list,note,label,select,details,pressed,download} from './ui.mjs';
import {referenceCase,roles,compareSide} from './coach/side-checks.mjs';
import {keys} from './coach/sightlines.mjs';
import {sidePlot} from './coach/side-plot.mjs';
import {table} from './measure-dialog.mjs';
import {photoPanel} from './photo-dialog.mjs';

function percent(p,signed=false){
 if(p==null)return '—';
 if(Math.abs(p)<.01)return '<0.01%';
 return (signed&&p>0?'+':'')+number(p,2)+'%';
}
function vehicleName(record){
 return [record.year,record.make,record.model,record.trim,'·',record.body].join(' ');
}
function identifier(r,i){
 const side=r.points[0][0]<r.points[1][0]?'Left':'Right';
 const view={tuning:'Shaping','cross-check':'Comparison',holdout:'Held out'};
 return [i+1,r.year,side,view[r.role]].join(' · ');
}
function panel(record,current,choose){
 const item=referenceCase(info,record);
 const {car,variant,option,ref}=item;
 const same=current.variant===variant&&current.option.body===option.body&&current.ref.unit===ref.unit&&current.ref.source===ref.source;
 const tested=compareSide(item,record);
 const {rows,span,variants,fit}=tested;
 const {svg,highlight}=sidePlot(tested);
 const mark=el('p','markCaption');
 mark.setAttribute('aria-live','polite');
 const names=rows.map(({key},i)=>button(keys[key],()=>inspect(i),'inline'));
 const worst=rows.reduce((a,b)=>Math.abs(b.percent)>Math.abs(a.percent)?b:a);
 function inspect(i){
   for(const [j,b] of names.entries())pressed(b,i===j);
   highlight(i);
   const {key,along}=rows[i];
   const distance=Math.abs(along);
   const shift=distance<.1?'within 0.1 px':number(distance,1)+' px toward the '+(along<0?'front':'rear');
   mark.textContent=keys[key]+' · Model projection '+shift+' along the hub line';
 }
 inspect(rows.indexOf(worst));
 const view=div('checkView',small('Accuracy · Rough placeholder · Low confidence'),svg,
   div('checkLegend',el('span','measuredKey','Photo mark'),el('span','modelKey','Model point'),el('span','axisKey','Hub anchor')),
   mark);
 const grid=table(['Select a landmark','Along car','Camera shift'],rows.map((r,i)=>[
   names[i],percent(r.percent,true),percent(r.sensitivity)
 ]));
 grid.classList.add('checkGrid');
 const status=same?'Matches your selection.':'Shared body shape. Your selection is '+vehicleName({...current.car,trim:current.variant.trim,body:current.option.body})+'.';
 const recordLabel=small(roles[record.role]+' · '+status);
 const titleRow=div('stack',title(vehicleName(record),3),recordLabel);
 const source=info.fleet.sources[record.source];
 const action=button(same?'Use this alignment on a local photo':'Switch car and align its emergency placeholder',()=>{
    if(!same)choose(item);
    photoPanel(car,variant,option,ref,record);
 },'minor');
 const sourceLabel=el('code','fileHint',record.photo);
 const what=record.role==='holdout'?'These marks were reserved when shaping this profile. They still rely on a camera fitted to that photo.':
   record.role==='tuning'?'This view helped set the shape. A small difference here is expected.':
   'This is a supporting comparison. It may show another angle of a car used for shaping.';
 const file=button('Save check data',()=>{
    const payload={record,calculation:'Signed displacement in normalized image pixels along the front to rear hub line. Percentages use that line as the denominator. No physical fit inference.',span,rows,variants,trimAllowanceMm:tested.margins};
    const id=[record.year,record.make,record.model,record.profile,record.source,fit.side===1?'left':'right',Math.round(record.points[0][0])].join('-').replace(/[^a-zA-Z0-9-]+/g,'-');
    download('REVision-'+id+'.json',JSON.stringify(payload,null,2)+'\n','application/json');
 },'inline');
 return div('checkBody',titleRow,view,
   div('checkSummary',
    div('',el('b','',percent(tested.median)),small('Median absolute difference')),
    div('',el('b','',percent(Math.abs(worst.percent))),small('Largest · '+keys[worst.key]))),
   small('Both percentages use the photographed wheel spacing. A positive difference is toward the rear. A negative one is toward the front.'),
   grid,
   small('Camera shift shows how far the projection moves when the field of view changes by 10° or either camera angle changes by 3°, one at a time. It is the largest shift across '+variants.length+' usable trials.'),
   note('Side alignment only. These numbers cannot establish surface depth, fastener positions or part fit.'),
   div('stack',title('Photo reference',3),small(what),small(record.limits),links([source]),sourceLabel,action),
   details('How the comparison works',
      small('The drawing shows projected body sections and the estimated wheel circles. The original photo stays with the source. Marks are recorded in its image coordinates.'),
      small('The two wheel centers anchor a pinhole camera. The lens and angles are estimates. Cropping, distortion and wheel offset can affect the result. Multiple views may share one car.'),
      list([['Wheel spacing',number(span,1)+' px at '+record.width+' px width'],['Field of view',number(record.hfov,1)+'°'],['Yaw toward nose',number(record.yaw,1)+'°'],['Downward tilt',number(record.pitch,1)+'°'],['Dimension set',ref.label],['Tire example',option.wheel.code]]),
      small('The table compares individual points along the line from the front hub to the rear hub. Door edges are sampled at approximate heights. The angle changes are examples with no probability attached.'),
      ref.illustration?small('This dimension set uses provisional track widths.'):null,
      links([info.fleet.sources[record.table]]),file));
}

export function checksButton(car,variant,option,ref,choose){
 const records=info.checks.filter(c=>c.profile===option.id);
 if(!records.length)return null;
 return button('Side reference checks · '+records.length,()=>{
    const current={car,variant,option,ref};
    const rank=r=>Number(r.year===car.year)*4+Number(r.trim===variant.trim)*2+Number(r.role==='tuning');
    const best=records.reduce((a,b)=>rank(b)>rank(a)?b:a);
    const target=div('checkTarget');
    const update=i=>target.replaceChildren(panel(records[i],current,choose));
    const options=records.map((r,i)=>[i,identifier(r,i)]);
    const selector=select('Reference view',options,records.indexOf(best),update);
    update(records.indexOf(best));
    dialog('Side reference checks',div('checksPanel',label('Reference view',selector),target));
 },'minor');
}
