import assert from 'node:assert/strict';
import * as T from 'three';
import {cleanSurface,makeAssetStore} from '../app/library.mjs';
import {bodyFile,exportBody} from '../app/coach/detail-export.mjs';
import {anchorPoints,rivieraFrame,cameraFit,scenePose} from '../app/coach/camera.mjs';
const raw=new ArrayBuffer(120);
const xyz=new Int16Array(raw,0,12);
xyz.set([0,0,0,1000,0,0,-1000,1000,0,1000,0,0]);
new Int16Array(raw,24,12).set([0,0,2046,0,0,0,0,0,0,0,0,0]);
// Two surfaces, one reversed duplicate, one collapsed surface, one duplicate.
new Uint32Array(raw,48,15).set([0,1,2,1,2,0,1,-2,-2,-2,-1,0,1,3,2]);
new Uint8Array(raw,108,4).fill(246);
const meta={entries:[{group:'all|hood|grille',mat:'chrome',n:4,t:5}],palette:{chrome:[[.2,.23,.24],.88,.23]},bytes:112};
const s=makeAssetStore();
s.read(meta,raw.slice(0,112));
const g=s.families.get('all|hood|grille');
g.position.set(1,3,2);
g.rotation.set(1,2,3);
g.updateMatrixWorld();
const data=g.children[0].geometry;
assert.deepEqual([...data.index.array],[0,1,2,1,3,2]);
assert.deepEqual([...cleanSurface([0,0,0,1,1,1,2,2,2,1,2,3],[0,1,2,1,2,3,3,2,1,1,1,3])],[1,2,3]);
const car={year:1997,make:'Buick',model:'Riviera'},variant={trim:'Supercharged'};
const cfg={style:'stock',paint:3,hood:50,spread:100,spoiler:true,hidden:new Set()};
const out=exportBody(s.families.values(),car,variant,cfg,false);
assert.equal(out.type,'model/gltf-binary');
const file=Buffer.from(await out.arrayBuffer());
assert.equal(file.readUInt32LE(0),0x46546c67);
assert.equal(file.readUInt32LE(8),file.length);
const e=20+file.readUInt32LE(12),json=JSON.parse(file.toString('utf8',20,e));
assert.equal(file.readUInt32LE(e+4),0x004e4942);
assert.equal(json.asset.extras.triangles,2);
assert.equal(json.asset.extras.assessment.confidence,'Moderate');
assert.deepEqual(json.asset.extras.layers,['Grille']);
const p=json.meshes[0].primitives[0];
function view(i){
 const m=json.bufferViews[json.accessors[i].bufferView];
 return file.subarray(e+8+m.byteOffset,e+8+m.byteOffset+m.byteLength);
}
assert.deepEqual(view(p.attributes.POSITION),Buffer.from(data.attributes.position.array.buffer));
assert.equal(view(p.attributes.NORMAL).readFloatLE(8),1);
assert(data.attributes.normal.array[2]<1);
assert(json.nodes.every(node=>!node.matrix&&!node.translation));
assert(bodyFile(car,variant,cfg,false).includes('detailed'));
assert(bodyFile({...car,year:1995},variant,cfg,true).includes('1997-reference'));
cfg.hidden.add('grille');
assert.throws(()=>exportBody(s.families.values(),car,variant,cfg,false),/Show at least/);

for(const style of ['stock','cut','wide'])for(const side of [1,-1]){
 const f=rivieraFrame(style);
 const [a,b]=anchorPoints(f,side);
 const points=side===1?[[320,540],[975,555]]:[[975,555],[320,540]];
 const fit=cameraFit(f,{width:1260,height:780,points,hfov:43,pitch:6,yaw:9});
 const pose=scenePose(f,fit);
 const camera=new T.PerspectiveCamera(pose.vfov,pose.aspect,.03,300);
 camera.position.set(...pose.eye);camera.up.set(...pose.up);
 camera.lookAt(camera.position.clone().add(new T.Vector3(...pose.direction)));camera.updateMatrixWorld();
 for(const [i,[x,,z]] of [a,b].entries()){
   const q=new T.Vector3(x*.001,z*.001,(i?-1:1)*1.44526).project(camera);
   assert(Math.abs(points[i][0]-(q.x+1)*630)<.001);
   assert(Math.abs(points[i][1]-(1-q.y)*390)<.001);
 }
}
console.log('Assembled GLB, mesh cleanup and six full-resolution camera registrations OK.');
