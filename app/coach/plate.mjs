import {clamp,rect,sides,step} from './surfaces.mjs';

// Nominal dimensions for a reference blank. A published plate standard is
// useful for scale, but it says nothing about a particular vehicle bracket.
export const plateSource=['TxDMV · General issue passenger plate, PDF pp. 4–5',
 'https://www.txdmv.gov/sites/default/files/body-files/License_Plate_Specifications.pdf#page=4'];
const inch=25.4;
export const plate=Object.freeze({
 width:12*inch,height:6*inch,thickness:.027*inch,
 horizontal:7*inch,vertical:4.75*inch,slotWidth:.5*inch,slotHeight:.28*inch,
});
export function plateOutline(){
 const {width,height,horizontal,vertical,slotWidth,slotHeight}=plate;
 // The source gives the footprint of each slot. The round ends and
 // corner relief on this example are modeling choices.
 const slots=[];
 const radius=slotHeight/2,travel=(slotWidth-slotHeight)/2;
 for(const side of sides)for(const row of sides){
    const x=side*horizontal/2,z=row*vertical/2;
    const loop=sides.flatMap(s=>step(12,t=>{
       const angle=(t-.5)*Math.PI;
       return [x+s*(travel+radius*Math.cos(angle)),z+s*radius*Math.sin(angle)];
    }));
    slots.push(loop);
 }
 return {edge:rect(0,0,width/2,height/2,.04),slots};
}

// Opt-in exterior placeholders only. The E and G bumpers have different
// carriers. Use a generic rim and the reference blank against each estimated
// contour, without scaling the nominal blank or altering the body envelope.
export function frontHolder(kit,f,z,{ratio,station}){
 const center=f.dz(z);
 const skin=(x,h)=>{
   const at=z+h/f.dz(1);
   const q=x/(ratio*f.detail(0,1,at)[0]);
   return station(f.detail(0,q,at)[1]);
 };
 const hw=plate.width/2,hh=plate.height/2;
 const outer=rect(0,0,hw+8,hh+8,.052);
 const recess=rect(0,0,hw+1.5,hh+1.5,.045);
 const front=Math.min(...step(22,t=>skin(0,(t-.5)*2*(hh+8))))-20;
 const project=d=>(x,h)=>[x,front+d,center+h];
 const rim=kit.shape('frontHolder','satin');
 rim.plane(outer,[recess],project(0),false);
 rim.join(outer.map(([x,h])=>[x,skin(x,h)+2,center+h]),outer.map(([x,h])=>project(0)(x,h)));
 rim.join(recess.map(([x,h])=>project(0)(x,h)),recess.map(([x,h])=>project(3)(x,h)));
 rim.plane(recess,[],project(3),false);
 const blank=kit.shape('frontHolder','black');
 const {edge,slots}=plateOutline();
 const out=project(3-plate.thickness),back=project(3);
 blank.plane(edge,slots,out,false);
 for(const loop of [edge,...slots]){
   const boundary=loop===edge?loop:[...loop].reverse();
   blank.join(boundary.map(([x,h])=>back(x,h)),boundary.map(([x,h])=>out(x,h)));
 }
}

// Approximate the slope of the seat, then translate the whole blank
// outwards. The mounting pose is deliberately independent of slot spacing.
export function placePlate(kit,f,z,depth,{ratio,station}){
 const center=f.dz(z);
 const surface=(x,h)=>{
   const at=z+h/f.dz(1);
   const q=x/(ratio*f.detail(1,1,at,depth)[0]);
   return station(f.detail(1,q,at,depth)[1]);
 };
 const rows=step(28,v=>plate.height*(v-.5));
 const slope=clamp(rows.reduce((a,h)=>a+h*surface(0,h),0)/rows.reduce((a,h)=>a+h*h,0),-.275,.275);
 const c=1/Math.hypot(1,slope),s=c*slope;
 const position=3+Math.max(...rows.map(h=>Math.max(...step(12,t=>surface(t*plate.width/2,h*c)-s*h))));
 const project=d=>(x,h)=>[x,position+s*h+c*d,center+c*h-s*d];
 const {edge,slots}=plateOutline();
 const metal=kit.shape('plate','black');
 const out=project(plate.thickness),back=project(0);
 metal.plane(edge,slots,out,true);
 metal.plane(edge,slots,back,false);
 for(const loop of [edge,...slots]){
    const inside=loop===edge?loop:[...loop].reverse();
    metal.join(inside.map(([x,h])=>out(x,h)),inside.map(([x,h])=>back(x,h)));
 }
 const skirt=kit.shape('plate','satin');
 skirt.join(edge.map(([x,h])=>back(x,h)),
    edge.map(([x,h])=>[x,surface(x,h*c)-3,center+c*h]));
}
