import {placement} from '../measurements.mjs';
import {clamp,mix,profile,wave,smooth} from './surfaces.mjs';
import {tireSize,wheelLocations} from './rolling.mjs';

// Unstated axial and height controls describe a visual reconstruction, not a
// mechanical datum. X/Y/Z positions for wheels always come from the selected
// dimension record and tire designation, never the illustrated wheel centers.
export function makeFrame(spec,d,rolling,measurement=null){
 const tire=tireSize(rolling.code);
 const l=d.length,w=d.width/2,h=d.height;
 const mm=v=>v*l/1000;
 const dz=v=>v*h/spec.height;
 const fit=placement(d,measurement);
 const front=d.frontOverhang??fit?.adjustedFront??spec.overhang, rear=front+d.wheelbase;
 const radius=tire.radius;
 const axes=wheelLocations(d,front,radius);
 const track=[front,rear];
 const limits=[mm(spec.wrap[0]),mm(spec.wrap[1])];
 const cabins=spec.glass.map(mm);
 const start=cabins[0],end=cabins.at(-1);
 const functionOf=(rows,index,scale)=>profile(rows.map(r=>[mm(r[0]),scale(r[index])]));
 const shoulder=functionOf(spec.stations,1,dz);
 const width=functionOf(spec.stations,2,n=>n*w);
 const sill=functionOf(spec.stations,3,dz);
 const top=functionOf(spec.crown,1,dz);
 const belt=functionOf(spec.belt,1,dz);
 const lowerInset=profile(spec.section||[[0,1],[.075,.51],[.22,.11],[.47,0],[.68,.105],[.88,.32],[.96,.52],[1,.77]]);
 const upperMargin=spec.tuck??92;
 const openings=track.map((u,i)=>({
   u,r:radius+spec.arch[i][0],v:radius+spec.arch[i][1],center:radius+(spec.rake||0)*i,
   flare:spec.flare??0,n:spec.archPower?.[i]??2,
 }));
 const archZ=(hole,y)=>hole.center+hole.v*Math.max(0,1-Math.abs((y-hole.u)/hole.r)**hole.n)**(1/hole.n);
 // Outer skin, including the rolled shoulder and the break over the rocker.
 function edge(y,z){
   const v=clamp((shoulder(y)-z)/(shoulder(y)-sill(y)));
   const margin=mix(upperMargin*.48,upperMargin,clamp(Math.min(y-limits[0],limits[1]-y)/(l*.18)));
   const rel=clamp(1-Math.max(start-y,y-end,0)/(l*.08));
   let x=width(y)-lowerInset(v)*margin;
   x+=rel*((spec.rib||0)*wave(v,.797,.022)-2.2*wave(v,.821,.017));
   for(const {u,r,v:height,center,flare,n} of openings){
     const f=(Math.abs((y-u)/r)**n+(Math.max(0,z-center)/height)**n)**(1/n);
     x+=flare*wave(f,1.04,.125);
   }
   return Math.min(w,x);
 }
 const side=(s,y,z,stand=0)=>[s*(edge(y,z)+stand),y,z];
 // A flat leading edge under a pop-up lamp can rise sharply near a
 // fender. Use the same leading curve on both sides of the hood seam.
 const shoulderBlend=(i,q)=>Math.abs(q)**(spec.edgePower?.[i]??2);
 const faceZ=(i,q)=>mix(top(i?l:0),shoulder(limits[i]),shoulderBlend(i,q));
 const faceSill=(i,q)=>sill(limits[i])+spec.lower[i]*(1-q*q);
 const chin=spec.chin.map(rows=>profile(rows));
 // Recess the painted skin, trim and optics together. A compact support
 // keeps these visual controls off the wrap, sill and hood/deck edges.
 // Pocket centers and widths use fractions of face half-width. Vertical
 // offsets, half-heights, depths and slopes are in master millimetres.
 function recess(i,k,z,t){
   const pockets=spec.pockets?.[i];
   if(!pockets?.length)return 0;
   let depth=0;
   for(const [q,h,r,v,d,rise=0] of pockets){
     const du=(k-q)/r,dv=(z/dz(1)-h-rise*(k-q))/v;
     const m=du**4+dv**4;
     if(m<1)depth+=d*smooth(1-m);
   }
   return depth*smooth((1-k)*16)*smooth(t*13)*smooth((1-t)*13);
 }
 // The face wraps back to meet the side at its own station. Lamps and grille
 // follow the same surface; they are not planar images projected onto a box.
 function face(i,q,t,relief=0) {
   const k=Math.abs(q),u=limits[i],z=mix(faceSill(i,q),faceZ(i,q),t);
   const front=i===0,sgn=front?1:-1;
   const a=chin[i](t);
   const wrap=1-Math.max(0,1-k**(spec.corner?.[i]||2))**.56;
   const x=q*edge(u,z);
   const y=mix((front?0:l)+sgn*a,u,wrap)+sgn*recess(i,k,z,t);
   return [x+relief*q*.78,y-sgn*relief*(1-.6*k*k),z];
 }
 // UV in fraction of face half-width and vertical millimetres of the master.
 function detail(i,q,z,relief=0){
   const v=(dz(z)-faceSill(i,q))/(faceZ(i,q)-faceSill(i,q));
   return face(i,q,v,relief);
 }
 // A and B run to the glass opening at the CENTER of each window.
 // The corners land on a separate sill line. Put the same sweep into
 // the hood and rear deck to avoid a step at the base of the seals.
 const shadowLine=.061;
 const baseSweep=[0,1].map(i=>{
   const m=measurement?.cm;
   if(measurement?.viewOnly||!m?.[i?'B':'A'])return 0;
   const target=i?l-10*m.B:10*m.A;
   const natural=mix(i?end:start,i?cabins[2]:cabins[1],shadowLine)+(i?1:-1)*42*Math.sin(shadowLine*Math.PI);
   const sweep=(target-natural)/(1-smooth(shadowLine));
   // An excessive shift can fold the glazing back through the roof.
   const span=i?end-cabins[2]:cabins[1]-start;
   return Math.abs(sweep)<=Math.min(.33*span,.055*l)?sweep:0;
 });
 function windowBase(i,q,t){
   return baseSweep[i]*(1-q*q)*(1-smooth(t));
 }
 function glassPoint(i,q,t){
   const y0=i?end:start,y1=i?cabins[2]:cabins[1],s=i?1:-1;
   const y=mix(y0,y1,t)-q*q*s*Math.sin(t*Math.PI)*23;
   const p=roof(q,y),bulge=(1-q*q)*Math.sin(t*Math.PI);
   p[1]+=s*42*bulge+windowBase(i,q,t);
   p[2]+=11*bulge;
   return p;
 }
 function lid(i,q,t){
   const a=Math.abs(q),v=mix(limits[i],i?end:start,t),p=face(i,q,1);
   const y=mix(p[1],i?end:start,t)+windowBase(i,q,1-t);
   const x=q*edge(v,shoulder(v));
   const z0=top(mix(i?l:0,i?end:start,t));
   const z=mix(z0,shoulder(v),mix(shoulderBlend(i,q),a*a,smooth(t/.47)));
   const effects=i?spec.deckShape:spec.hoodShape;
   let bump=0;
   for(const [location,scale,depth] of effects||[])bump+=depth*wave(a,location,scale);
   // A shallow hood valley ends at the seam. A steeper outer shoulder
   // picks up the light on the fender side. The seam follows both surfaces.
   if(!i&&spec.crease){
     const [span,depth]=spec.crease;
     const at=mix(...spec.hoodSides,t);
     const delta=(a-at)/span;
     const rise=Math.max(0,1-Math.abs(delta-.91)*.75);
     bump+=depth*(1.25-.68*t)*(rise**1.45-.53*wave(delta,-.02,.65));
   }
   return [x,y,z+bump*Math.sin(Math.PI*t)];
 }
 const roofOutside=y=>{
   // Height at the painted outside corner of the roof.
   const cap=top(y),base=shoulder(y);
   const delta=Math.max(0,cap-base);
   const lift=Math.min(delta*.82,spec.roofDrop);
   const topZ=cap-lift;
   const x=edge(y,base)-(topZ-base)*spec.rakeIn;
   return {cap,base,topZ,x,w0:edge(y,base)};
 };
 // Side glass and trim use the same transverse map as the cabin shell.
 function cabinSide(s,y,z,stand=0){
   const {topZ,base,x,w0}=roofOutside(y);
   const t=clamp((z-base)/Math.max(.001,topZ-base));
   return [s*(mix(w0,x,t)+6*Math.sin(Math.PI*t)+stand),y,z];
 }
 function sideGlass(y,t){
    const {base,topZ}=roofOutside(y);
    const bend=clamp((y-mm(spec.windows.at(-1)[1]-125))/mm(125));
    const lo=clamp(belt(y)+3+(spec.glassRise??45)*bend*bend,base,topZ);
    const hi=clamp(topZ-spec.header,lo,topZ);
    return mix(lo,hi,t);
 }
 const windows=spec.windows.map(([u,v,du,dv],index)=>{
    const first=index===0,last=index===spec.windows.length-1;
    const from=t=>mm(u+du*t)+(first?23*(1-t)**8:0);
    // A thick sail panel can wrap around a rounded glass tip. Explicit
    // intermediate stations let that tip sit above the belt line.
    const curve=last&&spec.quarterEdge?profile([[0,v],...spec.quarterEdge,[1,v+dv]]):null;
    const to=t=>curve?mm(curve(t)):mm(v+dv*t)-(last?spec.cPostCurve*(1-2*Math.sqrt(t*(1-t))):0);
    return {from,to,last};
 });
 function roof(q,y){
   const {cap,topZ,x}=roofOutside(y);
   const f=Math.abs(q);
   return [q*x,y,mix(cap,topZ,.29*f*f+.71*f**8)];
 }
 if(front<=limits[0]+openings[0].r||rear+openings[1].r>=limits[1]||rear>=l||end<=start)throw Error('Body stations conflict with the wheel positions.');
 return {spec,d,l,w,h,windows,sideGlass,fit,shadowLine,baseSweep,glassPoint,mm,dz,tire,axes,radius,front,rear,limits,cabins,start,end,shoulder,width,sill,top,belt,openings,archZ,side,edge,faceZ,faceSill,face,detail,lid,roofOutside,cabinSide,roof};
}

// Sample only vertical sections that pass through one opening from top
// to bottom. D must be evaluated at the same longitudinal station as C.
export function sectionCheck(f){
 let tallest=null;
 for(const {from,to} of f.windows){
   const a=Math.max(from(0),from(1)),b=Math.min(to(0),to(1));
   if(b<=a)continue;
   for(let i=0;i<=128;i++){
     const y=mix(a,b,i/128),base=f.sideGlass(y,0),high=f.sideGlass(y,1);
     if(!tallest||high-base>tallest.C)tallest={C:high-base,D:base-f.sill(y),y,base,high};
   }
 }
 return {A:f.glassPoint(0,0,f.shadowLine)[1],B:f.l-f.glassPoint(1,0,f.shadowLine)[1],
   ...tallest,F:f.front,G:f.l-f.rear};
}
