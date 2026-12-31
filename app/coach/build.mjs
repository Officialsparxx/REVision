import {profileFor} from './profiles.mjs';
import * as T from 'three';
import {modelKit,bodyTransform} from './surfaces.mjs';
import {makeFrame} from './frame.mjs';
import {panels} from './panels.mjs';
import {greenhouse} from './cabin.mjs';
import {fascia} from './fascia.mjs';
import {rolling} from './rolling.mjs';
import {measurementFor} from '../measurements.mjs';
import {dimensionOptions} from '../vehicles.mjs';

export const parts={
 body:['Body sides',[0,0,0]], hood:['Hood',[0,-205,615]], deck:['Deck lid',[0,360,530]],
 plate:['Rear plate template',[0,996,470]],
 frontHolder:['Front plate holder · estimate',[0,-840,0]],
 nose:['Front bumper',[0,-840,0]], tail:['Rear bumper',[0,840,0]],
 frontLights:['Grille and lamps',[0,-570,215]], rearLights:['Rear lamps',[0,635,184]],
 trim:['Side trim and seams',[0,0,131]], liner:['Liners and floor',[0,0,-462]],
 cabin:['Roof and pillars',[0,0,710]], glass:['Glass and seals',[0,0,371]],
 softTop:['Soft top and rear window',[0,255,1100]],sideGlass:['Door glass',[0,0,471]],
 mirrors:['Mirrors',[0,-138,226]], interior:['Cabin volume',[0,0,25]],
 exhaust:['Exhaust outlets',[0,352,-261]], spoiler:['Spoiler',[0,497,755]],
 frontBrakes:['Front brakes',[0,0,0]],rearBrakes:['Rear brakes',[0,0,0]],
 frontLeft:['Left front',[545,0,0]],frontRight:['Right front',[-545,0,0]],
 rearLeft:['Left rear',[545,0,0]],rearRight:['Right rear',[-545,0,0]]
};
export function exteriorOptions(car,variant,profiles){
 if(car.record||!car.variants.includes(variant)||!variant.exterior)return [];
 const {bodies,wheel,features={}}=variant.exterior;
 const records=dimensionOptions(car,variant);
 return Object.entries(bodies).map(([body,id])=>{
    const spec=profileFor(profiles,id);
    const sources=records.filter(s=>!s.body||s.body===body);
    if(!sources.length)throw Error('No applicable dimension set for '+body);
    return {id,spec,body,sources,measurement:measurementFor(car,variant,body),wheel:{make:car.make,...wheel},features};
 });
}
function bodyShell({spec,wheel,features,measurement},d){
 const kit=modelKit();
 const f=makeFrame(features.spoiler===false?{...spec,spoiler:null}:spec,d,wheel,measurement);
 panels(kit,f,features);
 greenhouse(kit,f);
 fascia(kit,f,features);
 return {kit,f};
}

// Compute the same complete body bounds as the mesh without producing GPU
// buffers or wheel geometry. Only the frame and its small transform escape.
export function studyFrame(option,d){
 const {kit,f}=bodyShell(option,d);
 try{
   const margins=kit.measureEnvelope(f);
   return {frame:f,margins,transform:bodyTransform(f,margins)};
 }finally{kit.discard();}
}
export function buildExterior(option,d){
 const {spec,wheel}=option;
 const {kit,f}=bodyShell(option,d);
 const margins=kit.setEnvelope(f);
 rolling(kit,f,wheel);
 const {groups,palette}=kit.finish([0,f.front,f.radius]);
 const root=new T.Group();
 root.name=spec.name;
 for(const [id,g] of groups){
   if(!parts[id])throw Error('Unknown part '+id);
   root.add(g);
 }
 function dispose(){
   root.traverse(m=>m.geometry?.dispose());
   for(const material of Object.values(palette))material.dispose();
 }
 return {root,groups,palette,frame:f,margins,dispose};
}

export function brakeChoices(option,axle){
 const wheel=option?.wheel,base=wheel?.brakes?.[axle];
 return base?[base,...(wheel[axle+'Comparisons']||[])]:[];
}
export function brakeStudy(option,front=0,rear=0){
 if(!front&&!rear)return option;
 const brakes={...option.wheel.brakes};
 for(const [axle,index] of Object.entries({front,rear})){
    if(!index)continue;
    const pick=brakeChoices(option,axle)[index];
    if(!pick)throw Error('Select a brake option for this body.');
    brakes[axle]=pick;
 }
 return {...option,wheel:{...option.wheel,brakes}};
}
