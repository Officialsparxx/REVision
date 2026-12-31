import {paintOptions} from '../library.mjs';
import {buildExterior,parts} from './build.mjs';

export function choicesFor(opt){
 return Object.fromEntries(Object.entries(parts)
   .filter(([key])=>{
    if(key==='frontHolder')return ['rivieraE','rivieraCoupe'].includes(opt.spec.style);
    if(key==='softTop'||key==='sideGlass')return !!opt.spec.softTop;
    if(key==='frontBrakes')return !!opt.wheel.brakes?.front;
    if(key==='rearBrakes')return !!opt.wheel.brakes?.rear;
    return key==='exhaust'?!!opt.spec.outlets&&opt.features.exhaust!==false:key!=='spoiler'||opt.spec.spoiler&&opt.features.spoiler!==false;
  })
   .map(([key,[name]])=>[key,name]));
}
export function paintStudy(palette,index){
 const [,,rgb,metal,rough]=paintOptions[index];
 palette.paint.color.setRGB(...rgb);
 palette.paint.metalness=metal;
 palette.paint.roughness=rough;
 palette.tone.color.setRGB(...rgb).multiplyScalar(.58);
}
export function modelView(lib,opt,d,cfg){
 const {root,groups,palette,frame,dispose}=buildExterior(opt,d);
 root.scale.setScalar(.001);
 root.rotation.x=-Math.PI/2;
 root.position.set(0,frame.radius*.001,(d.length/2-frame.front)*.001);
 function update(){
    const gap=cfg.spread*.01;
    paintStudy(palette,cfg.paint);
    lib.floor.visible=!gap;
    for(const [id,group] of groups){
       group.visible=!cfg.hidden.has(id);
       const delta=parts[id][1];
       group.position.set(...delta).multiplyScalar(gap);
    }
 }
 return {root,dispose,update,
   // The title and dock already supply tire size, paint and assembly mode.
   caption:()=>[cfg.spread?cfg.spread+'%':'',cfg.hidden.size?'Selected layers':''].filter(Boolean).join(' · '),
   lock:()=>cfg.spread?'Reassemble the body to take a mesh reading.':''
 };
}
