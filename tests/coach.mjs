import assert from 'node:assert/strict';
import {readdir,readFile} from 'node:fs/promises';
import * as T from 'three';
import {buildExterior,exteriorOptions,parts} from '../app/coach/build.mjs';
import {choicesFor} from '../app/coach/view.mjs';
import {tireSize} from '../app/coach/rolling.mjs';
import {measurementFor,diagramDimensions,placement} from '../app/measurements.mjs';
import {renderDimensions} from '../app/vehicles.mjs';
import {makeFrame} from '../app/coach/frame.mjs';
import {sightlines} from '../app/coach/sightlines.mjs';
import {plate,plateOutline} from '../app/coach/plate.mjs';
import {profile} from '../app/coach/surfaces.mjs';

const asset=path=>new URL('../packs/'+path,import.meta.url);
const json=async f=>JSON.parse(await readFile(asset(f),'utf8'));
const fleet=await json('gm-3800.json');
const keys=(await readdir(asset('profiles'))).filter(k=>k.endsWith('.json')).sort();
const profiles={};
for(const f of keys)profiles[f.slice(0,-5)]=await json('profiles/'+f);
const seen=new Set(),geometries=new Set(),used=new Set();
const near=(a,b,t=.01,name='')=>assert(Math.abs(a-b)<=t,name+'  '+a+' vs '+b);
let forms=0,sets=0,draws=0,maxFaces=0;
const select=(model,year)=>fleet.cars.find(c=>c.model===model&&c.year===year);
function checkPlate(built,d,label){
 const blank=built.groups.get('plate').children.find(m=>m.material===built.palette.black);
 const p=blank.geometry.getAttribute('position');
 const {edge,slots}=plateOutline();
 const vertex=i=>new T.Vector3().fromBufferAttribute(p,i);
 const axis=vertex(0).sub(vertex(edge.length+4*slots[0].length));
 near(axis.length(),plate.thickness,.001,label+' sheet');
 const n=axis.normalize();
 const v=new T.Vector3(1,0,0).cross(n);
 const uRange=loop=>Math.max(...loop)-Math.min(...loop);
 const row=(i,size)=>Array.from({length:size},(_,j)=>vertex(i+j));
 const outside=row(0,edge.length);
 const center=new T.Box3().setFromPoints(outside).getCenter(new T.Vector3());
 near(uRange(outside.map(a=>a.x)),304.8,.001,label+' width');
 near(uRange(outside.map(a=>a.dot(v))),152.4,.001,label+' height');
 for(let k=0;k<4;k++){
    const ring=row(edge.length+slots[0].length*k,slots[0].length);
    const mid=new T.Box3().setFromPoints(ring).getCenter(new T.Vector3()).sub(center);
    near(Math.abs(mid.x),88.9,.001,label+' horizontal');
    near(Math.abs(mid.dot(v)),60.325,.001,label+' vertical');
    near(uRange(ring.map(a=>a.x)),12.7,.001,label+' slot width');
    near(uRange(ring.map(a=>a.dot(v))),7.112,.001,label+' slot height');
    assert(!new T.Raycaster(center.clone().add(mid).addScaledVector(n,20),n.clone().negate()).intersectObject(blank).length);
 }
 const surrounding=['tail','body','rearLights','plate','trim'].map(key=>built.groups.get(key));
 for(const x of [-149,0,149])for(const z of [-68,0,68]){
    const ray=new T.Raycaster(new T.Vector3(x,d.length,center.z+z),new T.Vector3(0,-1,0));
    const hit=ray.intersectObjects(surrounding,true)[0];
    assert(hit?.object===blank,label+' plate hidden '+x+' '+z+' by '+hit?.object.name);
 }
}
const checkedPlate=new Set();
for(const c of fleet.cars){
  for(const v of c.variants){
   const options=exteriorOptions(c,v,profiles);
   if(!v.exterior){assert(!options.length);continue;}
   assert(options.length);
   for(const opt of options){
     const {id,spec,body,wheel,features}=opt;
     const label=[c.year,c.model,v.trim,body].join(' ');
     assert(v.body.toLowerCase().includes(body.toLowerCase()),label);
     const name=label.toLowerCase();
     assert(!seen.has(name));seen.add(name);
     assert(spec.refs.length&&spec.basis&&wheel.refs.length);
     for(const source of [...spec.refs,...wheel.refs]){
      assert(fleet.sources[source]&&c.refs.includes(source),label+' '+source);
     }
     assert(Number.isInteger(wheel.spokes)&&wheel.spokes>0);
     assert(Number.isFinite(wheel.pcd)&&wheel.pcd>0);
     used.add(id);
     forms++;
     for(const s of opt.sources){
       sets++;
       assert(!s.body||s.body===body,label+' wrong body dimensions');
       const d=renderDimensions(s);
       const f=makeFrame(spec,d,wheel,opt.measurement);
       const {axes,openings,dz,mm}=f;
       near(axes[1].center[0]-axes[0].center[0],d.frontTrack);
       near(axes[3].center[0]-axes[2].center[0],d.rearTrack);
       near(axes[3].center[1]-axes[1].center[1],d.wheelbase);
       near(f.top(mm(spec.crown.find(p=>p[1]===spec.height)[0])),d.height);
       // Start, end and inter-pane bounds also matter at the curved
       // trailing tip. A folded window can hide in the exterior silhouette.
       for(let j=0;j<=100;j++){
         const t=j/100;
         let last=f.start;
         for(const {from,to} of f.windows){
           assert(from(t)>=last&&to(t)>from(t)&&to(t)<=f.end,label+' folded side glazing at '+t);
           last=to(t);
         }
       }
       for(const h of openings){
         near(f.archZ(h,h.u),h.center+h.v);
         for(let j=0;j<=30;j++){
            const y=h.u+(j/15-1)*h.r;
            assert(f.archZ(h,y)<f.shoulder(y),label+' wheel opening above fender');
            const z=f.archZ(h,y);
            near(f.side(1,y,z)[0],-f.side(-1,y,z)[0]);
         }
       }
       for(const y of [f.start,f.end])near(f.top(y),f.shoulder(y),.1,label+' cowl/deck seam');
       for(const [i,y] of f.limits.entries()){
         for(const side of [-1,1]){
           const a=f.face(i,side,1),b=f.lid(i,side,0);
           near(Math.hypot(...a.map((x,k)=>x-b[k])),0,.01,label+' lid edge');
           assert(f.shoulder(y)>dz(spec.bumperLine[i]));
         }
       }
       for(const i of [0,1]){
         for(let j=-10;j<=10;j++){
           const rim=f.lid(i,j/10,1),edge=f.glassPoint(i,j/10,0);
           for(const k of [0,1,2])near(rim[k],edge[k],.01,label+' glass perimeter');
         }
         if(f.baseSweep[i]){
           const y=f.glassPoint(i,0,f.shadowLine)[1];
           near(i?d.length-y:y,opt.measurement.cm[i?'B':'A']*10,.01,label+' axial glass base');
         }
       }
       const diagram=diagramDimensions(d,opt.measurement);
       if(d.frontOverhang){
          near(f.front,d.frontOverhang);
          assert(!f.fit?.usable);
          assert.deepEqual(diagram,d);
       }else if(f.fit?.usable){
          near(diagram.frontOverhang,f.front);
          near(d.length-f.rear,f.fit.adjustedRear);
          near(f.front-f.fit.front,d.length-f.rear-f.fit.rear);
       }else assert.deepEqual(diagram,d);
       // Build the meshes, not just the data records. Identical year-to-year
       // inputs generate the same buffers, so exercise each combination once.
       const fingerprint=JSON.stringify([id,d,features,f.front,f.baseSweep,wheel.code,wheel.spokes,{...wheel,refs:undefined}]);
       if(geometries.has(fingerprint))continue;
       geometries.add(fingerprint);
       const built=buildExterior(opt,d);
       try{
         assert.deepEqual([...built.groups.keys()].sort(),Object.keys(choicesFor(opt)).sort(),label+' layer list');
         const holder=built.groups.get('frontHolder');
         assert.equal(!!holder,c.model==='Riviera',label+' front holder');
         if(holder){
           const panel=holder.children.find(m=>m.material===built.palette.black);
           const span=new T.Box3().setFromObject(panel);
           near(span.max.x-span.min.x,plate.width,.001,label+' front blank width');
           near(span.max.z-span.min.z,plate.height,.001,label+' front blank height');
           near(span.max.x+span.min.x,0,.001,label+' front blank center');
           assert(span.max.y<-f.front+100,label+' front projection');
           assert.deepEqual(parts.frontHolder[1],parts.nose[1]);
           const front=[holder,...['nose','frontLights','trim','body'].map(key=>built.groups.get(key))];
           for(const x of [-135,0,135])for(const dz of [-46,0,46]){
             const z=(span.min.z+span.max.z)/2+dz;
             const ray=new T.Raycaster(new T.Vector3(x,-d.length,z),new T.Vector3(0,1,0));
             const first=ray.intersectObjects(front,true)[0];
             assert(first?.object===panel,label+' front blank obscured at '+x+', '+dz+' by '+first?.object.name);
           }
         }
         const plateKey=JSON.stringify([id,features,d.length,d.width,d.height]);
         if(!checkedPlate.has(plateKey)){
            checkPlate(built,d,label);
            checkedPlate.add(plateKey);
         }
         let faces=0;
         const bbox=new T.Box3();
         for(const key of ['body','hood','deck','nose','tail','cabin','trim','glass','frontLights','rearLights','mirrors','interior','liner','plate',
           ...(spec.softTop?['softTop','sideGlass']:[])] ){
            assert(built.groups.has(key),label+' missing '+key);
            if(!['interior','liner','mirrors'].includes(key))bbox.expandByObject(built.groups.get(key));
         }
         // An outside ray must see the ribbed molding before it sees the
         // bumper skin. A reversed offset is invisible in a size-only check.
         if(spec.molding){
           for(const [i,key] of ['nose','tail'].entries()){
             const [z,,drop]=spec.moldingFace[i],sign=i?1:-1;
             const ray=new T.Raycaster(new T.Vector3(8,sign*d.length,dz(z-drop)-f.radius),new T.Vector3(0,-sign,0));
             const hits=ray.intersectObject(built.groups.get(key),true);
             const band=features.keyed||features.update&&features.limited?'paint':'black';
             assert.equal(hits[0]?.object.material,built.palette[band],label+' '+key+' molding inside skin');
             assert(hits.some(h=>h.distance>hits[0].distance+4&&h.object.material===built.palette.paint));
           }
         }
         if(spec.softTop){
            const fabric=new T.Box3().setFromObject(built.groups.get('softTop'));
            near(fabric.max.z+f.radius,d.height,1,label+' convertible raised roof');
         }
         near(bbox.max.z+f.radius,d.height,8,label+' roof');
         near(bbox.max.y-bbox.min.y,d.length,.01,label+' bumper extremities');
         near(bbox.min.y,-f.front,.01,label+' estimated front station');
         near(bbox.max.x-bbox.min.x,d.width,.1,label+' width excluding mirrors');
         for(const a of axes){
            const g=built.groups.get(a.group);
            const bounds=new T.Box3().setFromObject(g);
            near((bounds.max.y+bounds.min.y)/2,a.center[1]-f.front,.4,label+' wheel location');
            near(bounds.max.z,f.radius,.6,label+' tire radius');
            near(bounds.min.z,-f.radius,.6,label+' contact plane');
            near(bounds.max.x-bounds.min.x,f.tire.section,.01,label+' nominal section');
            near((bounds.max.x+bounds.min.x)/2,a.center[0],.01,label+' wheel center from mesh');
         }
         for(const [id,g] of built.groups){
           assert(parts[id]&&g.children.length);
           for(const mesh of g.children){
             const geo=mesh.geometry;
             const p=geo.getAttribute('position');
             assert(p.count>2&&geo.index.count%3===0);
             for(const n of geo.index.array)if(n<0||n>=p.count)assert.fail(label+' invalid mesh index');
             if(!p.array.every(Number.isFinite)||!geo.getAttribute('normal').array.every(Number.isFinite))assert.fail(label+' nonfinite mesh');
             faces+=geo.index.count/3;
           }
         }
         assert(faces>50000);
         maxFaces=Math.max(maxFaces,faces);
         draws++;
       }finally{built.dispose()}
     }
   }
  }
}
assert.deepEqual([...used].sort(),Object.keys(profiles).sort());
// Preserve the E coupe side-view relationship from the photo fits. These
// thresholds catch profile drift and do not describe manufacturing limits.
function eSide(year){
 const car=select('Riviera',year);
 const [opt]=exteriorOptions(car,car.variants.at(-1),profiles);
 const f=makeFrame(opt.spec,renderDimensions(opt.sources[0]),opt.wheel,opt.measurement);
 return Object.fromEntries(Object.entries(sightlines(f,1)).map(([k,p])=>[k,p[1]-f.front]));
}
const shortE=eSide(1988),longE=eSide(1990);
for(const key of ['mirror','frontDoor','post','frontPull','rearDoor']){
 near(shortE[key],longE[key],10,'E coupe relative '+key);
}
assert(shortE.quarter-longE.quarter>130);
const ninetyTwo=select('LeSabre',1992);
const lsMeasurement=measurementFor(ninetyTwo,ninetyTwo.variants[0],'Sedan');
assert.equal(lsMeasurement.cm.F,114);
assert.equal(lsMeasurement.cm.TWF,undefined);
assert.equal(placement({length:5080,wheelbase:2814.32},lsMeasurement).adjustedFront,1137.84);
assert(!placement({length:5170,wheelbase:2814},lsMeasurement).usable);
assert(!measurementFor(ninetyTwo,ninetyTwo.variants[0],'Coupe'));
assert(!measurementFor({...ninetyTwo,record:{}},ninetyTwo.variants[0],'Sedan'));
const gp=select('Grand Prix',2002);
const list=exteriorOptions(gp,gp.variants[0],profiles);
assert.deepEqual(list.map(o=>o.body),['Sedan','Coupe']);
near(list[1].sources[0].dims.length-list[0].sources[0].dims.length,25.4);
assert(!exteriorOptions({...gp,record:{}},gp.variants[0],profiles).length);
assert(!exteriorOptions(gp,select('Grand Prix',1999).variants[0],profiles).length);
assert.throws(()=>exteriorOptions(gp,gp.variants[0],{}));
assert.throws(()=>profile([[1,2],[1,3]]));
near(tireSize('225/60R16').diameter,676.4);
near(tireSize('205/70R15').diameter,668);
for(const input of ['225/60','225/70r16','225/0R16','999/90R99','R19'])assert.throws(()=>tireSize(input));
console.log(forms+' body selections, '+sets+' applicable reference combinations, '+draws+' distinct exterior builds, '+maxFaces+' triangles max.');
