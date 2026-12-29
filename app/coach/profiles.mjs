import {hasAssembly,dimensionOptions} from '../vehicles.mjs';

// Profiles contain design controls, never vehicle applications. A derivative
// imports only the fields it names. New fields in the parent cannot silently
// confer a different roof, another package or a trusted assembly on a child.
const localKeys=new Set(['name','basis','refs','reuse','detailFrom','__proto__','prototype','constructor']);
export function profileFor(profiles,id){
  if(!Object.hasOwn(profiles,id))throw Error('No body profile for '+id);
  const spec=profiles[id];
  if(!spec.reuse)return spec;
  const {from,fields,reason}=spec.reuse;
  if(!Object.hasOwn(profiles,from)||profiles[from].reuse||!Array.isArray(fields)||!fields.length||!reason?.trim()){
    throw Error('Use one named base profile and explain the shared controls for '+id+'.');
  }
  const parent=profiles[from],out={...spec};
  for(const key of fields){
    if(typeof key!=='string'||localKeys.has(key)||!Object.hasOwn(parent,key)||Object.hasOwn(out,key)){
      throw Error('Invalid shared control '+id+'.'+key);
    }
    out[key]=parent[key];
  }
  return out;
}

export function profileUses(fleet,id){
  const group=[];
  for(const car of fleet){
    if(car.record)continue;
    for(const variant of car.variants){
      for(const [body,part] of Object.entries(variant.exterior?.bodies||{})){
        if(part===id)group.push({car,variant,body});
      }
    }
  }
  return group.sort((a,b)=>a.car.year-b.car.year||a.variant.trim.localeCompare(b.variant.trim,'en'));
}

export function yearRanges(years){
  const ranges=[];
  for(const y of [...new Set(years)].sort((a,b)=>a-b)){
    const end=ranges.at(-1);
    if(end&&end[1]===y-1)end[1]=y;
    else ranges.push([y,y]);
  }
  return ranges.map(([a,b])=>a===b?String(a):a+'–'+b).join(', ');
}

// A detailed visual can be shared without assigning its host, powertrain,
// evidence or swap controls. No inference from name or platform alone.
const envelope=['length','width','height','wheelbase','frontTrack','rearTrack'];
export function detailedBody(fleet,car,variant,option){
  if(!option||car.record||!car.variants.includes(variant)||!fleet.includes(car))return null;
  const {id,body,spec}=option;
  const rule=spec.detailFrom;
  if(!rule||car.make!==rule.make||car.model!==rule.model||body!==rule.body||
    variant.exterior?.bodies?.[body]!==id||!rule.years.includes(car.year))return null;
  const canonical=profileUses(fleet,id).find(r=>r.car.make===rule.make&&r.car.model===rule.model&&
    r.car.year===rule.year&&r.variant.trim===rule.trim&&r.body===body&&
    r.variant.asset==='riviera'&&hasAssembly(r.car,r.variant));
  if(!canonical)return null;
  const selected=variant.exterior.wheel,base=canonical.variant.exterior.wheel;
  if(selected.code!==base.code||selected.pcd!==base.pcd)return null;
  const primary=(c,v)=>dimensionOptions(c,v).find(d=>!d.body||d.body===body)?.dims;
  const a=primary(canonical.car,canonical.variant),b=primary(car,variant);
  if(!envelope.every(k=>Number.isFinite(a?.[k])&&a[k]===b?.[k]))return null;
  return {...canonical,shared:canonical.variant!==variant||canonical.car!==car};
}
