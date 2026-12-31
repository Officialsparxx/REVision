// Fine geometry is packed once in vehicle coordinates. The same filter drives
// the studio, isolated parts, stock photo comparisons and assembled exports.
import {cabinVisible} from './riviera-cabin.mjs';
import {engineLayers} from '../engines/assembly.mjs';
import {transmissionLabel} from '../engines/driveline.mjs';
export const cutReference = {
 title: 'sqrivi · Riviera Performance bumper project',
 url: 'https://rivperformance.editboard.com/t5729-write-up-front-rear-bumper-modification',
 locator: 'Independent visual reconstruction. Supports, clearances and impact performance are unverified.',
};
const stockGroups={
 fenders:'Front fenders',doors:'Doors and handles',quarters:'Rear quarters',mirrors:'Mirrors',
 glass:'Fixed glazing',glassSide:'Side glazing',wiper:'Wiper assembly',fuelDoor:'Fuel door',
 rearLamp:'Rear lighting',rearWiring:'Rear harness',plateRear:'Plate recess',trunk:'Trunk interior',
 sparebox:'Spare wheel well',tubs:'Wheel housings',tank:'Fuel tank',rails:'Body rails',
 upper:'Upper tie and air shields',carrier:'Lamp and latch carrier',latch:'Hood latch',horns:'Horns',
 frontMounts:'Front fascia mounts',rearMounts:'Rear fascia mounts',
 subframe:'Front cradle',rearframe:'Rear cradle',suspFront:'Front suspension',suspRear:'Rear suspension',
 steering:'Steering rack',axles:'CV joint study',levelRear:'Rear leveling',
 brakeFront:'Front brakes',brakeRear:'Rear brakes',nuts:'Wheel nuts',
};
export const bodyLayers={
 nose:'Front bumper',tail:'Rear bumper',grille:'Grille',lenses:'Headlights',
 hood:'Hood',rolling:'Wheels',liner:'Wheel liners',inside:'Interior',lid:'Trunk lid',
 trim:'Side trim',frontbar:'Front impact bar',rearbar:'Rear impact bar',outlets:'Exhaust tips',
 shell:'Body shell',other:'Other assemblies',cover:'L67 cover',engine:'Powertrain',
 arches:'Fender flares',lip:'Deck lip',
};
export function detailLayer(zone,piece,motion,cfg){
 if(zone.startsWith('s2.'))return cfg?.power?.meta.components[piece]?.layer;
 if(piece==='plate')return 'plate';
 if(cfg?.groups && Object.hasOwn(stockGroups,piece))return piece;
 if(piece==='grille')return 'grille';
 if(zone==='frontbar'||zone==='rearbar')return zone;
 if(piece==='outlets')return 'outlets';
 if(zone.endsWith('.nose')||['frontskin','W4','W6','inlet','tabs'].includes(piece))return 'nose';
 if(zone.endsWith('.tail')||['rearskin','W5','marker'].includes(piece))return 'tail';
 if(zone.endsWith('.rolling')||zone.startsWith('wheel.'))return 'rolling';
 if(zone.startsWith('trim.')||['W7','W3'].includes(piece))return 'trim';
 if(zone==='originalLiner'||piece==='W9')return 'liner';
 if(['W1','W2'].includes(piece))return 'arches';
 if(zone==='add.lip')return 'lip';
 if(['deck','longarm','shortarm','pop','cable'].includes(motion)||/^17[JK][LR]$/.test(motion))return 'lid';
 if(motion.startsWith('01'))return 'hood';
 return Object.hasOwn(bodyLayers,piece)?piece:'other';
}
export function isolateBody(cfg,shared,id){
 const keys=Object.keys(availableLayers(cfg,shared));
 if(id!=='all'&&!keys.includes(id))throw Error('This assembly has no '+id+' layer.');
 cfg.hidden.clear();
 if(id!=='all')for(const key of keys)if(key!==id)cfg.hidden.add(key);
 cfg.isolated=id==='all'?null:id;
 if(id!=='inside')delete cfg.cabinView;
 closeBody(cfg);
}
export function closeBody(cfg){
 cfg.spread=cfg.hood=cfg.trunk=cfg.doorL=cfg.doorR=0;
}
export function reconcileBody(cfg,shared){
 if(cfg.isolated){
   const id=Object.hasOwn(availableLayers(cfg,shared),cfg.isolated)?cfg.isolated:'all';
   isolateBody(cfg,shared,id);
 }else if(!Object.keys(availableLayers(cfg,shared)).some(id=>!cfg.hidden.has(id)))cfg.hidden.clear();
}
function inStyle(z,p,style){
 const wide=style==='wide',stock=style==='stock';
 if(z==='all')return true;
 if(z==='originalLiner'||z.startsWith('trim.'))return !wide;
 if(z==='frontbar'||z==='rearbar')return stock;
 if(z==='stock.rolling')return !wide;
 if(z.startsWith('stock.'))return stock;
 if(z==='custom.rolling')return wide;
 if(z==='custom.nose')return !stock&&(!wide||p==='tabs');
 if(z==='custom.tail')return !stock&&(!wide||p==='marker');
 if(z==='custom.clean'||z==='custom.signals'||z==='add.lip')return !stock;
 return wide&&['kit.P','common','wheel.V25'].includes(z);
}
// Independent downloads can finish in either order. Keep the author's
// internal ordering for each pack, with the base body first in every GLB.
export function assemblyOrder(groups){
 const stock=[],kits=[],powertrain=[];
 for(const group of groups){
   const {zone,piece}=group.userData;
   if(zone.startsWith('s2.'))powertrain.push(group);
   else if(inStyle(zone,piece,'stock'))stock.push(group);
   else kits.push(group);
 }
 return [...stock,...kits,...powertrain];
}
export function showBody({zone,piece,motion},cfg,shared=false){
 if(zone.startsWith('s2.')){
   if(!cfg.power?.ids.has(piece))return false;
   const part=cfg.power.meta.components[piece];
   return zone==='s2.'+part.engine && motion===part.use && !cfg.hidden.has(part.layer);
 }
 if(!inStyle(zone,piece,cfg.style))return false;
 if(piece==='plate'&&!cfg.frontPlate)return false;
 if((cfg.power||shared)&&(piece==='engine'||piece==='cover'))return false;
 if(piece==='inside'&&!cabinVisible(motion,cfg))return false;
 if(zone==='add.lip'&&(!cfg.spoiler||cfg.cutStudy))return false;
 return !cfg.hidden.has(detailLayer(zone,piece,motion,cfg));
}
export function availableLayers(cfg,shared){
 const omitted=new Set(shared?['cover','engine']:[]);
 if(cfg.style!=='stock'){omitted.add('frontbar');omitted.add('rearbar');}
 if(cfg.style!=='wide')omitted.add('arches');
 if(cfg.style==='stock'||!cfg.spoiler||cfg.cutStudy)omitted.add('lip');
 const layers=Object.fromEntries(Object.entries(bodyLayers).filter(([key])=>!omitted.has(key)));
 if(cfg.style==='stock'&&cfg.frontPlate)layers.plate='Front display plate and carrier';
 if(cfg.power){
   const present=new Set([...cfg.power.ids].map(id=>cfg.power.meta.components[id].layer));
   for(const [key,name] of Object.entries(engineLayers))if(present.has(key))layers[key]=key==='transmission'?transmissionLabel(cfg.power):name;
 }
 if(cfg.groups)for(const [key,name] of Object.entries(stockGroups))if(cfg.groups.includes(key))layers[key]=name;
 return layers;
}
