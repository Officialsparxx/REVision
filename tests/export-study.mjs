import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {exteriorOptions, parts} from '../app/coach/build.mjs';
import {exportStudy} from '../app/coach/export.mjs';
import {braking} from '../app/coach/rolling.mjs';
// The binary, texture-free path in the Three.js exporter needs just this
// FileReader operation when the regression suite runs outside a browser.
if(!globalThis.FileReader)globalThis.FileReader=class {
 readAsArrayBuffer(blob){
   blob.arrayBuffer().then(bytes=>{this.result=bytes;this.onloadend?.()});
 }
};

const json=async file=>JSON.parse(await readFile(new URL('../packs/'+file+'.json',import.meta.url),'utf8'));
const fleet=await json('gm-3800');
const car=fleet.cars.find(c=>c.model==='Bonneville'&&c.year===1991);
const variant=car.variants.find(v=>v.trim==='SSE');
const spec=await json('profiles/bn88');
const opt=exteriorOptions(car,variant,{bn88:spec})[0];
const ref=opt.sources[0];
const {brakes}=opt.wheel;
const near=(n,target)=>assert(Math.abs(n-target)<1e-4,n+' vs '+target);
near(braking(brakes.front).diameter,256.54);
near(braking(brakes.rear).diameter,226.06);
assert(braking(brakes.rear).drum);
assert.throws(()=>braking({...brakes.rear,thickness:22}));
assert.throws(()=>braking({...brakes.front,unit:'ft'}));

async function convert(explode,hidden=[]){
 const buf=await exportStudy(car,variant,opt,ref,{paint:0,spread:explode,hidden:new Set(hidden)},fleet.sources);
 const v=new DataView(buf);
 assert.equal(v.getUint32(0,true),0x46546c67);
 assert.equal(v.getUint32(4,true),2);
 assert.equal(v.getUint32(8,true),buf.byteLength);
 assert.equal(v.getUint32(16,true),0x4e4f534a);
 const doc=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,20,v.getUint32(12,true))));
 const nodes=doc.nodes;
 const root=nodes.find(n=>n.extras?.wheelbaseMM);
 assert.equal(root.extras.provisionalTrack,'rearTrack');
 assert.equal(root.extras.assessment.confidence,'Low');
 assert.equal(root.extras.assessment.accuracy,'Rough');
 assert.equal(root.extras.referenceUrl,fleet.sources[ref.source][1]);
 assert.equal(root.extras.unit,'metre');
 assert(!doc.images&&!doc.textures&&!doc.buffers[0].uri);
 for(const node of nodes)assert(!node.matrix&&!node.translation&&!node.scale&&!node.rotation);
 const groups=new Map(nodes.filter(n=>n.extras?.layer).map(n=>[n.extras.layer,n]));
 const center=key=>{
   const bounds=groups.get(key).children.flatMap(i=>doc.meshes[nodes[i].mesh].primitives.map(p=>doc.accessors[p.attributes.POSITION]));
   return [0,1,2].map(axis=>(Math.min(...bounds.map(b=>b.min[axis]))+Math.max(...bounds.map(b=>b.max[axis])))/2);
 };
 for(const [key,{extras}] of groups){
   if(!extras.nominalCenterMM)continue;
   const track=root.extras[key.startsWith('front')?'frontTrackStudyMM':'rearTrackStudyMM'];
   near(Math.abs(extras.nominalCenterMM[0])*2,track);
   center(key).forEach((v,i)=>near(v,extras.nominalCenterMM[i]/1000));
 }
 return {groups,center};
}
const full=await convert(0);
const [x,y,z]=full.center('frontLeft');
near(x,60.3*.0254/2);near(y,0);near(z,0);
near(full.center('rearLeft')[2],-110.8*.0254);
const separated=await convert(100,['hood','frontRight','frontBrakes']);
assert(!separated.groups.has('hood')&&!separated.groups.has('frontRight')&&!separated.groups.has('frontBrakes'));
assert(separated.groups.has('rearBrakes'));
for(const [key] of separated.groups)assert.deepEqual(separated.center(key),full.center(key));
await assert.rejects(convert(0,[...full.groups.keys()]),/one layer/);
await assert.rejects(exportStudy({...car,record:{}},variant,opt,ref,{}),/built-in/);
await assert.rejects(exportStudy(car,variant,opt,{},{}),/built-in/);
const riviera = {};
for(const id of ['rv88','rv89','rv95'])riviera[id]=await json('profiles/'+id);
for(const year of [1988,1992,1999]){
 const donor=fleet.cars.find(c=>c.year===year&&c.model==='Riviera');
 const trim=donor.variants[0];
 const [choice]=exteriorOptions(donor,trim,riviera);
 const hidden=new Set(Object.keys(parts).filter(k=>k!=='frontHolder'));
 const data=await exportStudy(donor,trim,choice,choice.sources[0],{paint:0,spread:95,hidden},fleet.sources);
 const size=new DataView(data).getUint32(12,true);
 const {nodes}=JSON.parse(new TextDecoder().decode(new Uint8Array(data,20,size)));
 const carrier=nodes.find(n=>n.extras?.layer==='frontHolder');
 assert.equal(carrier.extras.geometry,'placeholder');
 const detail=nodes.find(n=>n.extras?.wheelbaseMM).extras;
 assert.match(detail.frontHolder,/estimated/);
 assert.match(detail.frontBlankSource,/txdmv/);
 assert(!detail.plateSource);
}
console.log('GLB layer selection, source, scale, axes, zero exploded offsets and distinct brake diameters passed.');
