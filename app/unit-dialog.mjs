import {info,small,div,button,title,links,dialog,note,details,label,select,input,populate,jsonFile} from './ui.mjs';
import {unitIndex,assigned,chartGroups,findUnits,relatedUnits,unitRows,unitSummary} from './transmissions.mjs';
import {table} from './measure-dialog.mjs';

let index;
export function transmissionButton(car,variant){
  if(car.record||!info.fleet.units)return null;
  return button(variant.units?'Compare transmissions':'Look up a transmission',()=>show(car,variant),'minor');
}
function show(car,variant){
  index??=unitIndex(info.fleet);
  const base=index.filter(g=>assigned(g,car,variant));
  const families=chartGroups(index,car,variant);
  const suggestions=base.length?base:families;
  const titleFor=[car.year,car.make,car.model,variant.trim].join(' ');
  let chosen=suggestions[0];
  const first=select('First record',[],null,k=>{chosen=entries.get(k);change()});
  const sameFamily=()=>suggestions.includes(chosen)&&suggestions.find(g=>g!==chosen);
  const pane=div('stack'),result=div('stack');
  const options=items=>items.map(g=>[g.key,g.title]);
  const filter=input('', 'Try 7BMB, 89059825 or 2002 Regal','search',90);
  filter.setAttribute('aria-label','Filter transmission records');
  const second=select('Catalog entry',[],null,()=>render());
  const count=small('');
  count.setAttribute('role','status');
  const entries=new Map(index.map(g=>[g.key,g]));
  function change(){
    const items=chosen?relatedUnits(index,chosen):index;
    const found=findUnits(items,filter.value);
    const preferred=chosen?.unit.scope?sameFamily():null;
    const best=preferred&&found.includes(preferred)?preferred:found[0];
    populate(second,options(found),best?.key);
    second.disabled=!found.length;
    if(!chosen&&!filter.value.trim())second.selectedIndex=-1;
    count.textContent=found.length?found.length+' catalog '+(found.length===1?'entry':'entries')+
        (chosen?.service?' · shared service numbers first':''):'No matching entry. Try just the code or model.';
    render();
  }
  function render(){
    const other=entries.get(second.value);
    const selected=[chosen,other].filter(Boolean);
    const lookup=chosen&&other;
    result.replaceChildren();
    if(!selected.length)return;
    if(chosen&&!suggestions.includes(chosen))result.append(note('The first record is a separate catalog selection outside the suggested records for this trim.',true));
    if(lookup)result.append(note(unitSummary(chosen,other),!!chosen.service&&chosen.service===other.service&&chosen.unit.effective!==other.unit.effective));
    const rows=unitRows(selected);
    const grid=table(lookup?['Detail','Selected','Comparison']:['Detail',chosen?'Selected':'Catalog'],rows);
    grid.classList.add('unitGrid');
    for(const tr of grid.querySelectorAll('tbody tr')){
      if(tr.cells[0].textContent==='Effective ratio'||tr.cells[0].textContent==='Catalog service part')tr.classList.add('keyLine');
    }
    result.append(grid,
      small('A dash means unconfirmed. The service and ATRA numbers come from separate listings. No supersession is assumed unless explicitly documented.'),
      small('The effective ratio equals the differential ratio × driven teeth ÷ drive teeth. Printed values may be rounded. Long and standard shaft labels do not specify length.'));
    if(selected.some(g=>g.unit.stall))result.append(small('Stall speeds are chart values. Actual stall depends on engine torque and the conditions of the test. VSS means vehicle speed sensor.'));
    const seen=new Set();
    for(const g of selected){
      const u=g.unit;
      const hints=[];
      if(u.note&&!seen.has(u.note)){hints.push(note(u.note,true));seen.add(u.note)}
      if(u.supersession&&g.service)hints.push(small('The catalog cross-reference lists '+g.service+' as replacing '+u.srta+'.'));
      const applications=g.applications.map(a=>a.variant.trim);
      const primary=u.catalog?.[g.model];
      const refs=new Set([primary,u.supersession,...u.refs].filter(Boolean));
      result.append(div('stack',title(g.title,3),
        applications.length?small('Included trims · '+applications.join(' / ')):null,
        ...hints,
        details('View application sources',links([...refs].map(k=>info.fleet.sources[k])))));
    }
    result.append(button('Save transmission comparison',()=>{
      const records=selected.map(g=>({
        vehicle:g.vehicle, scope:g.unit.scope?'Body group only':'Vehicle reference', trims:g.applications.map(a=>a.variant.trim),details:Object.fromEntries(unitRows([g])),
        sourceNote:g.unit.note, sources:g.unit.refs.map(k=>info.fleet.sources[k])
      }));
      jsonFile('REVision-'+selected.map(g=>g.unit.year+'-'+g.unit.tags[0]).join('-')+'.json',{
        purpose:'Reference only. No installation or interchange verified.',records
      });
    },'minor'));
  }
  const list=[...suggestions,...index.filter(g=>!suggestions.includes(g))];
  populate(first,[['','Browse one record'],...options(list)],chosen?.key||'');
  if(!base.length){
    pane.append(note(families.length?'No tag is confirmed for this trim. The first '+(families.length===1?'entry is a body-group reference.':families.length+' entries are body-group references.'):'No tag is confirmed for this trim. Both lists browse the full catalog.',true));
  }
  pane.append(label('First record',first));
  filter.addEventListener('input',change);
  pane.append(label('Find a code, vehicle or service number',filter),label('Catalog entry',second),count);
  change();
  dialog('Transmission references',title(titleFor,3),
    small('Use the ID on the transmission and the vehicle option label together. Check mounts, axles, converter, wiring and controls independently.'),
    pane,result);
}
