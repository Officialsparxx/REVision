import {sv} from './elevation.mjs';
import {step,mix,curve3} from './surfaces.mjs';

// This is an annotated section drawing. It samples the very same control
// curves as the exterior. No photo, texture or stored image is required.
export function sidePlot({fit,frame:f,rows,transform}){
 const {side:s,project}=fit;
 const tracks=[];
 function trace(points,level='outline',closed=false){
   // Wheels are placed after the trim correction in the assembled mesh.
   const coordinates=level==='wheel'?points:points.map(transform.point);
   tracks.push({points:coordinates.map(project),level,closed});
 }
 const [a,b,c,d]=f.cabins;
 const roof=q=>[
    ...step(28,t=>f.face(0,q,t)),...step(35,t=>f.lid(0,q,t)),
    ...step(30,t=>f.glassPoint(0,q,t)),...step(34,t=>f.roof(q,mix(b,c,t))),
    ...step(32,t=>f.glassPoint(1,q,1-t)),...step(35,t=>f.lid(1,q,1-t)),
    ...step(28,t=>f.face(1,q,1-t)),
 ];
 trace(roof(0),'center');
 trace(roof(s));
 for(const i of [0,1]){
   for(const h of [0,1])trace(step(22,t=>f.face(i,t*s,h)),'center');
   const [x,y,z]=i?fit.rear:fit.front;
   for(const r of [f.radius,f.tire.bead/2])trace(step(60,t=>[x,y+r*Math.cos(2*Math.PI*t),z+r*Math.sin(2*Math.PI*t)]),'wheel',true);
 }
 const opening=f.openings;
 const belt=y=>f.side(s,y,f.sill(y));
 let current=f.limits[0];
 const rocker=[];
 for(const hole of opening){
   const start=hole.u-hole.r;
   rocker.push(...step(31,t=>belt(mix(current,start,t))));
   rocker.push(...step(64,t=>{
      const y=mix(start,hole.u+hole.r,t);
      return f.side(s,y,f.archZ(hole,y),4);
   }));
   current=hole.u+hole.r;
 }
 rocker.push(...step(31,t=>belt(mix(current,f.limits[1],t))));
 trace(rocker);
 for(const door of f.spec.doors){
   trace(curve3(door.map(([p,z])=>[0,f.mm(p),f.dz(z)]),95).map(([,y,z])=>f.side(s,y,z,3)),'seam');
 }
 const pane=(y,t)=>f.cabinSide(s,y,f.sideGlass(y,t),3);
 for(const {from,to} of f.windows){
   trace([...step(33,t=>pane(mix(from(0),to(0),t),0)),...step(26,t=>pane(to(t),t)),
     ...step(33,t=>pane(mix(to(1),from(1),t),1)),...step(26,t=>pane(from(1-t),1-t))],'pane',true);
 }
 trace(step(46,t=>{const y=mix(a,d,t);return f.side(s,y,f.shoulder(y));}),'seam');

 const all=tracks.flatMap(t=>t.points).concat(rows.flatMap(r=>[r.expected,r.predicted]));
 const extents=j=>{
   const values=all.map(p=>p[j]);return [Math.min(...values),Math.max(...values)];
 };
 const [left,right]=extents(0),[top,bottom]=extents(1);
 const scale=(right-left+38)/800;
 const svg=sv('svg',{class:'sideChecksPlot',role:'img','aria-label':'Projected body sections and photographed landmarks. The table lists the differences along the wheel centers.',
   viewBox:[left-19,top-18,right-left+38,bottom-top+36].join(' ')});
 for(const t of tracks){
   svg.append(sv(t.closed?'polygon':'polyline',{class:t.level,points:t.points.map(pair=>pair.join(',')).join(' ')}));
 }
 for(const pt of [fit.front,fit.rear]){
   const [cx,cy]=project(pt);
   svg.append(sv('circle',{cx,cy,r:scale*4,class:'hub'}));
 }
 const flags=rows.map(({predicted:[x,y],expected:[cx,cy]})=>{
    const g=sv('g',{class:'flag'});
    const r=scale*5;
    g.append(sv('circle',{cx,cy,r:10*scale,class:'focus'}),
      sv('line',{x1:cx,x2:x,y1:cy,y2:y,class:'delta'}),
      sv('circle',{cx,cy,r,class:'photoMark'}),
      sv('path',{d:'M'+(x-r)+' '+y+'h'+2*r+'M'+x+' '+(y-r)+'v'+2*r,class:'projectedMark'}));
    svg.append(g);
    return g;
 });
 const highlight=index=>flags.forEach((flag,i)=>flag.classList.toggle('active',i===index));
 return {svg,highlight};
}
