// Export only the authored, indexed surfaces. Display translations, exploded
// offsets and hood or trunk motion affect the group, never the source vertex arrays.
// Stream typed-array views into a Blob instead of encoding a second scene.
import {assemblyOrder,availableLayers,cutReference,detailLayer,showBody} from './detail-parts.mjs';
import {partInfo} from '../engines/assembly.mjs';
import {transmissionInfo,transmissionLabel} from '../engines/driveline.mjs';
import {cabinPart,cabinParts,deckParts,cabinSelection,cabinReading,cdParts,hasTape,tapeParts,storageInsert,consolePosition,stockConsole} from './riviera-cabin.mjs';
import {sampleReading} from './delco.mjs';
import {climateReading} from './comfort.mjs';
import {bodyAccuracy,exportRating,rivieraScale} from '../accuracy.mjs';
import { finishInfo } from './finishes.mjs';
import { selectedSlots, slotName } from './cabin-slots.mjs';

function normalized(normals) {
 const out=new Float32Array(normals.length);
 for(let i=0;i<out.length;i+=3){
   const x=normals[i],y=normals[i+1],z=normals[i+2];
   const size=Math.sqrt(x*x+y*y+z*z);
   if(!Number.isFinite(size))throw Error('Invalid normal in part.');
   if(size>1e-12){
     out[i]=x/size;out[i+1]=y/size;out[i+2]=z/size;
   }else out[i+1]=1;
 }
 return out;
}
function bounds(p){
 const min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];
 for(let i=0;i<p.length;i++){
   const k=i%3;
   min[k]=Math.min(min[k],p[i]);max[k]=Math.max(max[k],p[i]);
 }
 if(!min.concat(max).every(Number.isFinite))throw Error('Invalid position in part.');
 return {min,max};
}
function indices(a,n){
 if(!(a instanceof Uint16Array||a instanceof Uint32Array)||!a.length||a.length%3)throw Error('A selected surface has no triangle index.');
 let removed=0;
 for(let i=0;i<a.length;i+=3){
   const x=a[i],y=a[i+1],z=a[i+2];
   if(Math.max(x,y,z)>=n)throw Error('Selected surface has an invalid index.');
   if(x===y||y===z||z===x)removed+=3;
 }
 const ArrayType=n<=65535?Uint16Array:Uint32Array;
 if(!removed)return a instanceof ArrayType?a:new ArrayType(a);
 const result=new ArrayType(a.length-removed);
 let offset=0;
 for(let i=0;i<a.length;i+=3){
   const x=a[i],y=a[i+1],z=a[i+2];
   if(x!==y&&y!==z&&z!==x){result[offset++]=x;result[offset++]=y;result[offset++]=z;}
 }
 return result;
}
function material(m) {
 const clamp=v=>Math.max(0,Math.min(1,v));
 const pbrMetallicRoughness={
   baseColorFactor:[m.color.r,m.color.g,m.color.b,m.opacity??1].map(clamp),
   metallicFactor:clamp(m.metalness??0),roughnessFactor:clamp(m.roughness??.68),
 };
 const light=m.emissive?.toArray().map(v=>clamp(v*m.emissiveIntensity));
 return {name:m.name||'Finish',pbrMetallicRoughness,doubleSided:true,...(m.transparent?{alphaMode:'BLEND'}:{}),
   ...(light?.some(Boolean)?{emissiveFactor:light}:{})};
}
function pack(doc,bytes,parts){
 doc.buffers=[{byteLength:bytes}];
 const json=new TextEncoder().encode(JSON.stringify(doc));
 const padding=new Uint8Array((4-json.length%4)%4).fill(32);
 const header=new Uint32Array([0x46546c67,2,28+json.length+padding.length+bytes,json.length+padding.length,0x4e4f534a]);
 const bin=new Uint32Array([bytes,0x004e4942]);
 return new Blob([header,json,padding,bin,...parts],{type:'model/gltf-binary'});
}
export function exportSurfaces(groups,select,extras){
 if(new Uint8Array(new Uint32Array([1]).buffer)[0]!==1)throw Error('This export needs a little-endian system.');
 const doc={
  asset:{version:'2.0',generator:'REVision',extras:{
    units:'metre',axes:'+X driver side (LHD), +Y up, +Z toward front',
    pose:'Assembled',...extras,
  }},
  scene:0,scenes:[{name:extras.title,nodes:[]}],nodes:[],meshes:[],materials:[],accessors:[],bufferViews:[],
 };
 const layers=new Map(),finishes=new Map(),textures=new Map(),parts=[];
 let bytes=0,triangles=0;
 function buffer(array,target){
  const id=doc.bufferViews.push({buffer:0,byteOffset:bytes,byteLength:array.byteLength,...(target?{target}:{})})-1;
  parts.push(array);bytes+=array.byteLength;
  if(bytes%4){parts.push(new Uint8Array(4-bytes%4));bytes+=4-bytes%4;}
  return id;
 }
 function accessor(array,type,limit={}){
  const stride={VEC3:3,VEC2:2,SCALAR:1}[type];
  const bufferView=buffer(array,stride===1?34963:34962);
  const componentType=stride!==1?5126:array instanceof Uint32Array?5125:5123;
  return doc.accessors.push({bufferView,type,componentType,count:array.length/stride,...limit})-1;
 }
 function image(map){
  if(!textures.has(map)){
   doc.images??=[];doc.textures??=[];
   const source=doc.images.push({name:map.name,mimeType:'image/png',bufferView:buffer(map.userData.cabinPNG)})-1;
   textures.set(map,doc.textures.push({source})-1);
  }
  return {index:textures.get(map)};
 }
 for(const g of groups){
  const part=select(g.userData,g);
  if(!part)continue;
  const {layer,name}=part;
  const primitives=[];
  for(const mesh of g.children){
    if(!mesh.isMesh)continue;
    const geom=mesh.geometry,finish=mesh.material;
    const p=geom.getAttribute('position')?.array,n=geom.getAttribute('normal')?.array;
    if(!(p instanceof Float32Array)||!p.length||p.length%3||n?.length!==p.length)throw Error('Unsupported surface on '+name+'.');
    const index=indices(geom.getIndex()?.array,p.length/3);
    if(!index.length)continue;
    if(!finishes.has(finish)){
      const entry=material(finish);
      if(finish.userData?.customSurface) entry.extras={...finish.userData.customSurface};
      if(finish.map?.userData.cabinPNG)entry.pbrMetallicRoughness.baseColorTexture=image(finish.map);
      if(finish.normalMap?.userData.cabinPNG)entry.normalTexture=image(finish.normalMap);
      finishes.set(finish,doc.materials.push(entry)-1);
    }
    const attributes={POSITION:accessor(p,'VEC3',bounds(p)),NORMAL:accessor(normalized(n),'VEC3')};
    const uv=geom.getAttribute('uv');
    if(uv && (finish.map?.userData.cabinPNG||finish.normalMap?.userData.cabinPNG)){
      if(uv.itemSize!==2||uv.count*3!==p.length)throw Error('Invalid texture coordinates on '+name+'.');
      attributes.TEXCOORD_0=accessor(uv.array,'VEC2');
    }
    primitives.push({
      attributes,
      indices:accessor(index,'SCALAR'),material:finishes.get(finish),
      ...(geom.userData.sourceEncoding ? {extras:{sourceEncoding:geom.userData.sourceEncoding}} : {}),
    });
    triangles+=index.length/3;
  }
  if(!primitives.length)continue;
  if(!layers.has(layer)){
     const group={name:layer,children:[]};
     layers.set(layer,group);
     doc.scenes[0].nodes.push(doc.nodes.push(group)-1);
  }
  const mesh=doc.meshes.push({name,primitives})-1;
  const node={name,mesh,extras:{key:g.name,...part.extras}};
  // A selection can place a reusable master. Never read the display transform.
  if(part.pose){
    node.translation=part.pose.translation;
    if(part.pose.rotation)node.rotation=part.pose.rotation;
  }
  layers.get(layer).children.push(doc.nodes.push(node)-1);
 }
 if(!triangles)throw Error('Show at least one part before exporting.');
 const overrides = doc.materials.filter(m=>m.extras?.zone).map(m=>m.name);
 if(overrides.length)doc.asset.extras.customSurfaces=[...new Set(overrides)];
 Object.assign(doc.asset.extras,{layers:[...layers.keys()],triangles});
 return pack(doc,bytes,parts);
}
function includesEarlyStack(cfg){
 if(!cfg.cabin95 || cfg.hidden.has('inside'))return false;
 const parts=cabinSelection(cfg)?.parts;
 return !parts || parts.some(key=>Object.hasOwn(cdParts,key) || (hasTape(cfg) && stockConsole(cfg) && ['media','console'].includes(key)));
}
export function bodyFile(car,variant,cfg,shared){
 const parts=['REVision',car.year,car.make,car.model,variant.trim,shared?'1997-reference':'detailed',cfg.style,cfg.isolated||''];
 if(cabinSelection(cfg))parts.push(cfg.cabinView);
 if(consolePosition(cfg))parts.push(cfg.consolePose);
 if(cfg.style==='stock' && cfg.frontPlate && !cfg.hidden.has('plate'))parts.push('front-plate');
 if(includesEarlyStack(cfg))parts.push(hasTape(cfg)?'1995-Tape':'1995-CD');
 if(selectedSlots(cfg).length)parts.push('custom-cabin');
 if(cfg.power)parts.push(cfg.power.engine);
 return parts.filter(Boolean).join('-').replace(/[^a-zA-Z0-9_-]+/g,'-')+'.glb';
}
export function exportBody(groups,car,variant,cfg,shared){
 const title=[car.year,car.make,car.model,variant.trim,cfg.style].join(' ');
 const layers=availableLayers(cfg,shared);
 const early=includesEarlyStack(cfg);
 const consolePose=consolePosition(cfg);
 const tape=hasTape(cfg);
 const onlyEarly=early && cabinSelection(cfg)?.parts?.every(key=>Object.hasOwn(cdParts,key)||key==='media');
 const option=tape?(stockConsole(cfg)?'cassette and console CD':'cassette'):'CD only';
 const drive=transmissionInfo(cfg.power);
 const cabinChanges=selectedSlots(cfg);
 const finishes=finishInfo(cfg);
 const application=cfg.power ? (drive?cfg.power.engine+' with '+transmissionLabel(cfg.power)+' study. ':'L36 reference engine. Transmission omitted. ')
   : shared?'Reference body and cabin. Powertrain omitted. ':'';
 const ordered=assemblyOrder(groups);
 const scale=rivieraScale(new Map(ordered.map(g=>[g.name,g])),car);
 return exportSurfaces(ordered,({zone,motion,piece,cabinSlot,slotMode,slotUnit,slotAlign,slotPose,cabinColumn,cabinModule,editionMark})=>{
    if(!showBody({zone,motion,piece},cfg,shared))return null;
    const layer=layers[detailLayer(zone,piece,motion,cfg)];
    if(zone.startsWith('s2.'))return partInfo(cfg.power,piece,layer);
    const key=piece==='inside'&&cabinPart(motion);
    if(editionMark)return {layer,name:'Silver Arrow · '+editionMark,extras:{
      editionMark,reference:'1999 Buick Riviera Silver Arrow',evidence:'Illustrative lettering and placement on the 1997 reference.'}};
    if(cabinColumn) return {layer,name:'Steering column, stalk and ignition',
      extras:{part:'column',reference:'1997 US Riviera · stock column',evidence:'Estimated interfaces.'}};
    if(cabinSlot){
      if(slotMode==='empty')return null;
      const label=slotName(cfg,cabinSlot);
      return {layer,name:label+' · local STL',pose:slotPose,extras:{
        part:cabinSlot,source:'Local STL',sourceUnit:slotUnit,alignment:slotAlign,
        evidence:'User placement. Attachment, clearance and function unverified.'}};
    }
    if(cabinModule && cabinModule!==key)return {layer,name:slotName(cfg,cabinModule),extras:{
      part:cabinModule,reference:'1997 US Riviera · retained stock part',evidence:'Estimated interfaces.'}};
    if(key&&(motion.startsWith('cabin95.')||motion.startsWith('cabin95t.'))){
       const lit=cfg.cabinLit!==false;
       const name=tape && tapeParts[key] || cdParts[key];
       return {layer,name,extras:{part:key,reference:'1995 US Riviera Supercharged · '+(tape?option:'CD-only option'),
         ...(key==='radio'?{display:lit?'clock':'off',sample:{shown:lit?(tape?'11:32':'10:18'):''}}:{}),
         ...(key==='media'?{display:'off',sample:{shown:''}}:{}),
         evidence:'Estimated 1995 face in the 1997 frame. Mounting and interchange unverified.'}};
    }
    if(key)return {layer,name:key==='media'?storageInsert:cabinModule==='console'?'Center console':(cabinParts[key]??deckParts[key]),extras:{part:key,reference:'1997 US Riviera · floor shift',
      ...(key==='radio'?{display:cabinReading(cfg),sample:sampleReading(cfg)}:{}),
      ...((key==='console'||key==='media')&&consolePose?{consolePose}:{}),
      ...((key==='climate'||key==='doorR')&&cfg.climate?{sample:climateReading(cfg)}:{}),
      evidence:'Visual estimate. Illustrative readings. Dimensions and mounting unverified.'}};
    return {layer,name:[layer,zone,motion,piece].join(' · ')};
 },{
    title,style:cfg.style,shared,geometrySource:onlyEarly?'1995 Buick Riviera Supercharged · '+(tape?option:'CD option'):
      cfg.power?'1997 Buick Riviera · '+cfg.power.engine:'1997 Buick Riviera Supercharged',
    ...(cfg.power?{assembly:cfg.power.meta.packId,referenceEngine:cfg.power.engine}:{}),
    ...(drive?{referenceTransmission:drive}:{}),
    ...(early?{stackReference:'1995 US Riviera Supercharged · '+option+', in 1997 reference coordinates'}:{}),
    ...(consolePose?{consolePose}:{}),
    ...(cabinChanges.length?{cabinChanges}:{}),
    ...(finishes?{finishes:{...finishes,appearance:'Estimated screen colors'}}:{}),
    ...(cfg.silverArrow?{edition:'1999 Silver Arrow appearance preview. The 1997 reference retains its roof and wheel geometry.'}:{}),
    ...(cfg.style==='stock' && cfg.frontPlate && !cfg.hidden.has('plate')?{frontPlate:'Riviera display plate and carrier'}:{}),
    ...(cfg.style==='cut'?{designReference:cutReference}:{}),
    assessment:exportRating(bodyAccuracy(cfg,shared,layers,scale,cabinChanges.some(c=>c.mode==='local'))),
    quality:cabinChanges.length?'Detailed reference with custom interior':'Detailed reconstruction',origin:'Ground, midway between the axle centers',
    wheelbaseMM:2890.52,frontHubHeightMM:318,rearHubHeightMM:318,
    scope:application+'Open surfaces. Attachment coordinates and physical fit are unverified.',
 });
}
