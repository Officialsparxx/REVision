import {dimensionOptions,renderDimensions,dimNames} from './vehicles.mjs';
import {exteriorOptions} from './coach/build.mjs';
import {elevationModel} from './coach/elevation.mjs';
import {braking} from './coach/brakes.mjs';

const fold=x=>String(x??'').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]/g,'');
const unique=a=>[...new Set(a.filter(Boolean))];
const field=(units,key)=>unique(units.flatMap(t=>t[key]??[]));
function entry(car,variant,opt,units,profiles,project){
 const body=opt?.body||variant.body;
 const refs=opt?.sources||dimensionOptions(car,variant);
 const title=[car.year,car.make,car.model,'·',variant.trim,'·',body].join(' ')+(project?' · project '+project:'');
 const ids=variant.units?.map(k=>units[k]).filter(Boolean)||[];
 // Include an assembly number only if the listing names this model.
 const service=field(ids.filter(t=>t.catalog?.[car.model]),'service');
 const terms=[car.make,car.model,...(car.aliases||[]),variant.trim,body,variant.engine,variant.transmission,
  variant.power,variant.ident,car.code&&car.code+' body',...service,...field(ids,'rpo'),...field(ids,'tags'),...field(ids,'srta'),...field(ids,'axle')];
 if(!car.record&&['LN3','L27','L36','L67','L26','L32'].includes(variant.engine))terms.push('3800');
 for(const example of car.factoryLabels||[]){
   if(example.body===body&&example.trim===variant.trim)terms.push(...example.codes);
 }
 if(car.model==='Grand Prix')terms.push('GP');
 if(opt)terms.push(opt.wheel.code,profiles[opt.id].name);
 return {car,variant,body,title,refs,opt,service,tags:field(ids,'tags'),search:terms.filter(Boolean).map(fold)};
}
export function vehicleIndex(fleet,profiles,units){
 let local=0;
 return fleet.flatMap(car=>{
   const project=car.record?++local:0;
   return car.variants.flatMap(v=>{
     const options=exteriorOptions(car,v,profiles);
     return (options.length?options:[null]).map(o=>entry(car,v,o,units,profiles,project));
   });
 }).sort((a,b)=>a.car.make.localeCompare(b.car.make,'en')||a.car.model.localeCompare(b.car.model,'en')||
    a.car.year-b.car.year||a.body.localeCompare(b.body,'en')||a.variant.trim.localeCompare(b.variant.trim,'en'));
}

// Short trim names would also match words like Sedan, CXL and SSEi.
const codes=new Set(['cx','cxl','gt','gt1','gt2','gtp','gs','le','ls','se','sle','sse','ssei']);
export function filterVehicles(items,raw){
 const terms=raw.trim().replace(/\ble\s+sabre\b/gi,'LeSabre').replace(/\bla\s+crosse\b/gi,'LaCrosse').replace(/\b([a-z])\s+body\b/gi,'$1body').replace(/\bT\s+type\b/gi,'Ttype').split(/\s+/).map(fold).filter(Boolean);
 return items.filter(({car,search,variant})=>terms.every(t=>{
   if(codes.has(t)){
     const words=variant.trim.toLowerCase().split(/[^a-z0-9]+/);
     return words.includes(t)||(t==='gt'&&words.some(w=>w==='gt1'||w==='gt2'));
   }
   if(/^[a-z]body$/.test(t))return !!car.code&&t===fold(car.code)+'body';
   if(/^\d{2}$/.test(t))return String(car.year).endsWith(t);
   if(/^(19|20)\d{2}$/.test(t))return String(car.year)===t;
   return search.some(value=>value.includes(t));
 }));
}
export function snapshot(row,index=0){
 const ref=row.refs[index];
 if(!ref)throw Error('Choose a reference for this vehicle.');
 const model=elevationModel(row.opt,renderDimensions(ref));
 model.missingTracks=Object.keys(ref.illustration?.values||{});
 return {...row,index,ref,model};
}
const common=(a,b)=>a.filter(k=>b.includes(k));
export function compareVehicles(a,b){
 const dims=Object.entries(dimNames).map(([key,name])=>{
   const left=a.ref.dims[key],right=b.ref.dims[key];
   if(left==null&&right==null)return null;
   return {key,name,left,right,delta:left!=null&&right!=null?Math.round((right-left)*1e6)/1e6:null};
 }).filter(Boolean);
 const brakes=['front','rear'].map(axle=>[axle,braking(a.opt?.wheel.brakes?.[axle],axle),braking(b.opt?.wheel.brakes?.[axle],axle)]);
 return {dims,brakes,services:common(a.service,b.service),tags:common(a.tags,b.tags)};
}
export function comparisonCsv(a,b){
 // Only controlled field names and numeric cells. No untrusted project text.
 const data=compareVehicles(a,b);
 const fmt=v=>v==null?'':String(v);
 return ['measurement,A_mm,B_mm,B_minus_A_mm',...data.dims.map(r=>[r.key,r.left,r.right,r.delta].map(fmt).join(','))].join('\r\n')+'\r\n';
}
export function defaultComparison(a,items){
 const pairs=items.filter(b=>b.car.model!==a.car.model&&!b.car.record);
 const score=b=>Math.abs(b.car.year-a.car.year)*5+Number(a.car.code!==b.car.code)*3+
  Number(a.variant.engine!==b.variant.engine)*2+Number(a.body!==b.body);
 return pairs.sort((u,v)=>score(u)-score(v))[0]||items.find(b=>b!==a);
}
