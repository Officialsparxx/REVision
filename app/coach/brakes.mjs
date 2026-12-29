import catalog from '../../packs/brakes.json' with {type:'json'};
import {ellipse,turns,mix} from './surfaces.mjs';

// Each source retains its native units. The working diameter of a drum is
// measured on the inside. Do not substitute casting OD or a wear limit.
function valid(n,lo,hi,subject){
 if(!Number.isFinite(n)||n<lo||n>hi)throw Error('Invalid '+subject+'.');
 return n;
}
export function braking(entry,axle){
 if(!entry)return;
 const sku=entry.part;
 if(sku&&!Object.hasOwn(catalog,sku))throw Error('Brake part missing from the library.');
 const p=sku?catalog[sku]:entry;
 if(p.axle&&axle&&p.axle!==axle)throw Error('Brake part listed on the other axle.');
 const drum=p.type==='drum',vented=p.type==='vented';
 if(!['vented','disc','drum'].includes(p.type)||!p.source)throw Error('Invalid brake reference.');
 const scale=sku?1:{in:25.4,mm:1}[p.unit];
 const diameter=valid(sku?(drum?p.inside:p.outside):p.diameter*scale,160,530,'diameter');
 const thickness=p.thickness===undefined?null:valid(p.thickness*scale,5,65,'rotor thickness');
 const max=p.maximumThickness===undefined?null:valid(p.maximumThickness*scale,5,65,'maximum thickness');
 if(drum&&(thickness||max))throw Error('Drums do not have a rotor thickness.');
 const core={diameter,thickness,maximumThickness:max,drum,vented,source:p.source};
 if(!sku)return core;
 const {outside,inside,centerBore,height,depth,boltCircle,boltDiameter,holes}=p;
 valid(height,thickness??10,180,'component height');
 // A rotor's friction-ring ID may be missing even when its mounting
 // pattern is fully specified. Keep the source field absent in that case.
 if(drum||inside!==undefined)valid(inside,90,outside-1,'inside diameter');
 valid(outside,160,530,'outside diameter');
 valid(centerBore,30,(inside??outside)-1,'center bore');
 valid(boltDiameter,7,38,'stud opening');
 if(!Number.isInteger(holes)||holes<3||holes>12)throw Error('Invalid opening count.');
 if(boltCircle)valid(boltCircle,centerBore+boltDiameter,(inside??outside)-boltDiameter,'brake pitch circle');
 if(depth)valid(depth,2,height,'drum depth');
 return {...core,part:sku,outside,inside,centerBore,height,depth,holes,boltDiameter,boltCircle};
}
export function brakeLabel(entry){
 if(entry.label)return entry.label;
 const p=braking(entry);
 if(!p)return '';
 const nominal=p.part?p.diameter+' mm':entry.diameter+' '+entry.unit;
 return nominal+' · '+(p.part||'Published');
}
// All local X distances reference the outboard face of the hat. A documented
// pattern belongs to the selected component. A wheel PCD never fills a gap.
export function brakeSection(p){
 const r=p.diameter/2;
 const bore=(p.centerBore??70)/2;
 const outside=p.outside?p.outside/2:p.drum?r+14:r;
 const holePattern=p.boltCircle?turns(p.holes,t=>[Math.cos(t+Math.PI/2)*p.boltCircle/2,Math.sin(t+Math.PI/2)*p.boltCircle/2]):[];
 if(p.drum){
    const height=p.height??67,web=p.depth?height-p.depth:7;
    return {r,bore,outside,height,web,neck:.81*r,holePattern};
 }
 // Only the outside diameter is constrained on diameter-only records.
 // Wall gauge, vane count and undimensioned transitions remain estimates.
 const width=p.thickness??(p.vented?24:10);
 const height=p.height??width+22;
 const estimatedNeck=Math.max(Math.min(158,p.diameter*.59),(p.boltCircle??0)+(p.boltDiameter??0)+11,2*bore+13);
 const neck=(p.inside??estimatedNeck)/2;
 if(neck>=r)throw Error('No space left for the friction ring.');
 const web=Math.min(7,.54*(height-width));
 return {r,bore,outside,height,web,neck,holePattern,width};
}
export function makeBrake(kit,group,frame,axis,options){
 const {index,center:[x,y,z],s}=axis;
 const {section,bead}=frame.tire;
 const axle=index?'rear':'front';
 const p=braking(options.brakes?.[axle],axle);
 if(!p)return;
 const {r,bore,outside,height,web,neck,holePattern,width}=brakeSection(p);
 if(outside>=bead/2)throw Error('Check brake and rim diameters.');
 // The study has no measured hub-face offset. The local X=0 mounting
 // surface is provisional in the car, independent of component height.
 const origin=x+s*section*.196;
 const point=(a,u,v)=>[origin+s*a,y+u,z+v];
 const pos=(a,rad,t)=>point(a,rad*Math.cos(t),rad*Math.sin(t));
 const mat=key=>kit.shape(group,key);
 function ring(key,rows,n=72){
   for(let j=1;j<rows.length;j++){
      mat(key).grid(n,1,(t,v)=>pos(...rows[j-1+v],t*Math.PI*2),true,s<0);
   }
 }
 const plate=mat('satin'),disc=ellipse(0,0,neck,neck,72);
 const apertures=[ellipse(0,0,bore,bore,72),...holePattern.map(([u,v])=>ellipse(u,v,p.boltDiameter/2,p.boltDiameter/2,24))];
 for(const a of [0,-web])plate.plane(disc,apertures,(u,v)=>point(a,u,v),(a===0)===(s<0));
 for(const loop of apertures){
    plate.grid(loop.length,1,(_u,t,k)=>point(-web*t,...loop[k]),true,s<0);
 }
 if(p.drum){
    const lip=outside-3;
    ring('brake',[[0,neck],[-web,lip],[-web-7,lip],[-web-11,outside],[-height+5,outside],
      [-height,lip],[-height,r],[-web-5,r],[-web,neck]]);
    for(const k of [16,30,44]){
      const d=-web-k;
      ring('satin',[[d+3,outside-1],[d+1,outside],[d-2,outside],[d-4,outside-1]]);
    }
    return;
 }
 const first=-height,last=first+width;
 ring('satin',[[0,neck],[last,neck],[first,neck],[first,neck-6],[-web,neck-6],[-web,neck]]);
 const band=(inboard,outboard)=>ring('brake',[[inboard,neck],[inboard,r],[outboard,r],[outboard,neck]]);
 if(p.vented){
   const a=first+width*.32,b=last-width*.32;
   band(first,a);band(b,last);
   ring('shadow',[[a,r-10],[b,r-10]]);
   for(const t of turns(36,t=>t)){
     mat('satin').grid(2,1,(u,v)=>pos(mix(a,b,v),mix(r-11,r-1,u),t));
   }
 }else band(first,last);
 // A separate visual locator. Bore size does not determine caliper shape.
 mat('satin').ellipsoid([origin+s*(first+last)/2,y+(index?1:-1)*r*.911,z+11],[width/2+15,24,59],16,8);
}
