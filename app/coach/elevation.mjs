import {makeFrame,sectionCheck} from './frame.mjs';
import {step,mix} from './surfaces.mjs';
import {placement} from '../measurements.mjs';

export function elevationModel(opt,dimensions,measurement=opt?.measurement) {
  const frame=opt?makeFrame(opt.spec,dimensions,opt.wheel,measurement):null;
  const fit=placement(dimensions,measurement);
  const checks=frame?sectionCheck(frame):{};
  const front=frame?.front??dimensions.frontOverhang??fit?.adjustedFront;
  return {frame,dimensions,measurement,fit,checks,front};
}

export function sv(tag,props,content){
  const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const [k,v] of Object.entries(props))node.setAttribute(k,v);
  if(content)node.textContent=content;
  return node;
}
// Center sections and the near side in orthographic projection. The roof
// returns, lamps and molding thickness are omitted. No raster car is stored.
function contour(svg,frame,x,z,scale,color,filled){
  const f=frame;
  const pt=([,p,q])=>x(p)+','+z(q);
  const stroke=(points,width=1.8,fill='none')=>svg.append(sv('polyline',{
      points:points.map(pt).join(' '),fill,stroke:color,'stroke-width':width,
      'stroke-linecap':'round','stroke-linejoin':'round'}));
  const arc=(i,t)=>f.face(i,0,t);
  const [a,b,c,d]=f.cabins;
  const outline=[
     ...step(36,t=>arc(0,t)),...step(37,t=>f.lid(0,0,t)),
     ...step(30,t=>f.glassPoint(0,0,t)),...step(29,t=>f.roof(0,mix(b,c,t))),
     ...step(30,t=>f.glassPoint(1,0,1-t)),...step(37,t=>f.lid(1,0,1-t)),
     ...step(36,t=>arc(1,1-t)),...step(60,t=>{const y=mix(f.limits[1],f.limits[0],t);return [0,y,f.sill(y)];}),
     arc(0,0)
  ];
  stroke(outline,2,filled?'var(--tint)':'none');
  for(const {from,to} of f.windows){
    const edge=(y,t)=>[0,y,f.sideGlass(y,t)];
    stroke([...step(20,t=>edge(mix(from(0),to(0),t),0)),...step(17,t=>edge(to(t),t)),
      ...step(20,t=>edge(mix(to(1),from(1),t),1)),...step(17,t=>edge(from(1-t),1-t))],
      1.32,filled?'var(--field)':'none');
  }
  stroke(step(50,t=>{const y=mix(a,d,t);return [0,y,f.shoulder(y)]}),1.1);
  for(const k of [f.front,f.rear]){
    for(const radius of [f.radius,f.tire.bead*.5,24])svg.append(sv('circle',{cx:x(k),cy:z(f.radius),r:scale*radius,stroke:color,'stroke-width':1.7,fill:filled?'var(--panel)':'none'}));
  }
}
function canvas(text,height){
  return sv('svg',{viewBox:'0 0 560 '+height,role:'img','aria-label':text,class:'sideDrawing'});
}
function line(svg,x0,y0,x1,y1,color,dash='none',w=1.5){
  svg.append(sv('line',{x1:x0,y1:y0,x2:x1,y2:y1,stroke:color,'stroke-width':w,'stroke-dasharray':dash}));
}
function span(svg,x0,x1,y,txt,color){
  line(svg,x0,y,x1,y,color);
  for(const p of [x0,x1])line(svg,p,y-4,p,y+4,color);
  svg.append(sv('text',{x:(x0+x1)/2,y:y-5,fill:color,'text-anchor':'middle'},txt));
}
// A schematic from section crossings of the authored shell. Never rescale
// its proportions to match a different, rounded catalog dimension table.
function studyContour(svg,study,x,z,scale,ink,filled){
  study.diagram.forEach((ring,i)=>svg.append(sv('polygon',{
    points:ring.map(([y,h])=>x(y)+','+z(h)).join(' '),stroke:ink,
    fill:!filled?'none':i===0?'var(--tint)':i<4?'var(--field)':'var(--panel)',
    'stroke-width':i===0?1.8:1.3,'stroke-linejoin':'round',
  })));
  const f=study.camera;
  for(const center of [f.front,f.rear]){
    for(const radius of [203.2,24])svg.append(sv('circle',{
      cx:x(center),cy:z(f.radius),r:radius*scale,stroke:ink,'stroke-width':1.25,fill:'none',
    }));
  }
}

export function studyElevation(model,study){
  const {camera:f,inspection:q}=study;
  return {...model,frame:null,study,front:f.front,
    dimensions:{...model.dimensions,length:f.l,height:q.height,wheelbase:f.rear-f.front},
    checks:{...q,y:q.station+f.front,high:q.base+q.C}};
}

export function stationPlot(model){
  const {dimensions:d,measurement,front,frame,checks}=model;
  if(!d.length||!d.height||!measurement)return null;
  const scale=Math.min(516/d.length,156/d.height);
  const x=y=>22+scale*y,z=h=>200-h*scale;
  const axis='var(--sub)',ink='var(--plot-a)',source='var(--plot-b)';
  const svg=canvas('A and B locate the glazing. F and G run from the bumpers to the axles.',239);
  line(svg,12,200,548,200,axis);
  if(frame)contour(svg,frame,x,z,scale,ink,true);
  else if(model.study)studyContour(svg,model.study,x,z,scale,ink,true);
  else svg.append(sv('rect',{x:x(0),y:z(d.height),width:d.length*scale,height:d.height*scale,
    stroke:axis,'stroke-width':1.5,fill:'var(--pale)','stroke-dasharray':'6 3'}));
  const {A,B,F,G}=measurement.cm;
  for(const [v,y,label] of [[A,0,'A'],[B,d.length,'B']]){
    if(!v)continue;
    const p=y?d.length-v*10:v*10;
    span(svg,x(y),x(p),26,label,source);
    line(svg,x(p),26,x(p),z(d.height*.54),source,'3 4');
  }
  if(checks.C&&checks.D){
    const p=x(checks.y),mid=z(checks.base);
    for(const [k,end] of [['C',z(checks.high)],['D',z(checks.base-checks.D)]]){
      line(svg,p,mid,p,end,ink);
      for(const h of [end,mid])line(svg,p-4,h,p+4,h,ink);
      svg.append(sv('text',{x:p+6,y:(end+mid)/2+6,fill:ink},k));
    }
  }
  for(const a of [0,d.length]){
    line(svg,x(a),26,x(a),227,axis,'3 5',1);
  }
  if(front!=null&&d.wheelbase){
    for(const p of [front,model.study?.camera.rear??front+d.wheelbase])line(svg,x(p),z(frame?.radius??model.study?.camera.radius??0),x(p),227,ink,'3 4',1.2);
  }
  for(const [v,y,label] of [[F,0,'F'],[G,d.length,'G']]){
    if(!v)continue;
    const p=y?d.length-v*10:v*10;
    span(svg,x(y),x(p),227,label,source);
    line(svg,x(p),227,x(p),197,source,'3 4');
  }
  return svg;
}

// The ground marks are plotted independently of the rocker mesh. No value
// here changes wheel center height or the roof, sill, arch or suspension.
export function underbodyPlot(model,stations){
 const {frame:f,dimensions:d}=model;
 if(!f||!stations)return null;
 const svg=canvas('Longitudinal positions of the service height checks, shown from the ground.',242);
 const scale=Math.min(516/d.length,163/d.height);
 const x=y=>22+scale*y,z=h=>193-scale*h;
 const ink='var(--plot-a)',accent='var(--plot-b)',guide='var(--sub)';
 contour(svg,f,x,z,scale,ink,false);
 line(svg,14,z(0),546,z(0),guide);
 for(const [index,[name,offset,lo,hi=lo]] of stations.entries()){
    const axle=index?f.rear:f.front;
    const station=axle+(index?-offset:offset);
    const u=x(station),v=z((lo+hi)/2);
    line(svg,x(axle),z(f.radius),x(axle),223,guide,'3 3',1);
    line(svg,u,v,u,223,accent,'4 3');
    line(svg,u,v,u,z(0),accent,'none',3);
    line(svg,u-6,z(lo),u+6,z(lo),accent);
    line(svg,u-6,z(hi),u+6,z(hi),accent);
    svg.append(sv('text',{x:u,y:v-12,fill:accent,'text-anchor':'middle'},name));
    span(svg,x(axle),u,223,String(offset),accent);
 }
 return svg;
}

export function projectionPair(models,mode='side',anchor='front'){
 if(!['side','plan'].includes(mode)||!['front','rear','nose'].includes(anchor))throw Error('Unknown comparison view.');
 const size=mode==='side'?'height':'width';
 const spans=models.map(m=>{
   const d=m.dimensions;
   if(!d?.length||!d[size])return null;
   const datum=anchor==='front'?m.front:anchor==='rear'?(m.front!=null&&d.wheelbase?m.front+d.wheelbase:null):0;
   return datum==null?null:{datum,lo:-datum,hi:d.length-datum,extent:d[size]};
 });
 if(spans.some(s=>!s))return null;
 const lo=Math.min(...spans.map(p=>p.lo)),hi=Math.max(...spans.map(p=>p.hi));
 const scale=Math.min(516/(hi-lo),mode==='side'?155/Math.max(...spans.map(p=>p.extent)):192/Math.max(...spans.map(p=>p.extent)));
 const datum=280-(hi+lo)*scale/2;
 return {scale,datum,centers:spans.map(p=>datum-scale*p.datum)};
}
export function comparisonPlot(models,mode,anchor,opacity=.5){
 const plot=projectionPair(models,mode,anchor);
 if(!plot)return null;
 const plan=mode==='plan';
 const svg=canvas(plan?'Body width boxes, axles and track centers at one scale':'Estimated profiles on a common ground line and scale',plan?228:193);
 const {scale,datum,centers}=plot;
 const axis='var(--sub)';
 const z=t=>plan?114-t*scale:175-t*scale;
 line(svg,14,z(0),546,z(0),axis,plan?'3 6':'none',1);
 line(svg,datum,8,datum,plan?220:185,axis,'4 5',1.2);
 for(const [j,m] of models.entries()){
    const color=j?'var(--plot-b)':'var(--plot-a)';
    const x=y=>centers[j]+scale*y;
    const amount=j?opacity:1-opacity;
    const g=sv('g',{opacity:Math.min(1,amount*1.9)});
    svg.append(g);
    const d=m.dimensions;
    if(!plan&&m.study)studyContour(g,m.study,x,z,scale,color,false);
    else if(!plan&&m.frame)contour(g,m.frame,x,z,scale,color,false);
    else{
      const box={x:x(0),y:z(plan?d.width/2:d.height),width:scale*d.length,height:scale*(plan?d.width:d.height),stroke:color,'stroke-width':1.8,fill:'none',rx:3};
      if(!plan||j)box['stroke-dasharray']='6 4';
      g.append(sv('rect',box));
      if(plan&&m.front!=null&&d.wheelbase)for(const [i,track] of [d.frontTrack,d.rearTrack].entries()){
        if(!track||models[j].missingTracks?.includes(i?'rearTrack':'frontTrack'))continue;
        const station=x(m.front+i*d.wheelbase);
        line(g,station,z(-track/2),station,z(track/2),color,j?'5 4':'none',1.4);
        for(const s of [-1,1]){
           const y=z(s*track/2);
           if(j)g.append(sv('circle',{cx:station,cy:y,r:5.2,stroke:color,fill:'none','stroke-width':1.7}));
           else g.append(sv('rect',{x:station-2.6,y:y-2.6,width:5.2,height:5.2,stroke:'none',fill:color}));
        }
      }
    }
 }
 return svg;
}
export function thumbnail(model){
 const {dimensions:d,frame:f}=model,svg=canvas('Side profile',205);
 if(!d.length||!d.height)return null;
 const scale=Math.min(518/d.length,169/d.height);
 const x=y=>280+(y-d.length/2)*scale,z=h=>187-h*scale;
 if(model.study)studyContour(svg,model.study,x,z,scale,'var(--ink)',true);
 else if(f)contour(svg,f,x,z,scale,'var(--ink)',true);
 else svg.append(sv('rect',{x:x(0),y:z(d.height),width:scale*d.length,height:scale*d.height,stroke:'var(--sub)','stroke-width':2,fill:'none','stroke-dasharray':'10 6'}));
 return svg;
}
