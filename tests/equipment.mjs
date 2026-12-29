import assert from 'node:assert/strict';
import {readFile,readdir} from 'node:fs/promises';
import {Vector3,Raycaster,Box3} from 'three';
import {exteriorOptions,buildExterior} from '../app/coach/build.mjs';
import {bodyTransform} from '../app/coach/surfaces.mjs';
import {choicesFor} from '../app/coach/view.mjs';
import {renderDimensions} from '../app/vehicles.mjs';
import {studyName} from '../app/coach/export.mjs';

const url=path=>new URL('../packs/'+path,import.meta.url);
const load=async f=>JSON.parse(await readFile(url(f),'utf8'));
const fleet=await load('gm-3800.json');
const profiles={};
for(const name of await readdir(url('profiles'))){
 if(name.endsWith('.json'))profiles[name.slice(0,-5)]=await load('profiles/'+name);
}
const seen=new Set();
let checks=0,configurations=0;
for(const car of fleet.cars){
 for(const variant of car.variants){
  for(const opt of exteriorOptions(car,variant,profiles)){
    const {spec}=opt;
    if(!spec.popups&&!spec.softTop)continue;
    const key=JSON.stringify([opt.id,opt.sources.map(s=>s.dims),opt.features]);
    if(seen.has(key))continue;
    seen.add(key);
    const closedName=studyName(car,variant,opt);
    assert.equal('softTop' in choicesFor(opt),!!spec.softTop);
    if(spec.softTop){
      const openName=studyName(car,variant,opt,{hidden:new Set(['sideGlass','softTop'])});
      assert.notEqual(openName,closedName);
      assert.match(openName,/-open-placeholder$/);
    }
    if(!spec.popups)continue;
    const raised={...opt,features:{...opt.features,raised:true}};
    assert.notEqual(studyName(car,variant,raised),closedName);
    const [lo,hi,,rise]=spec.popups;
    for(const ref of opt.sources){
      const d=renderDimensions(ref);
      const up=buildExterior(raised,d), down=buildExterior(opt,d);
      try{
        const part=state=>new Box3().setFromObject(state.groups.get('frontLights'));
        assert(part(up).max.z>part(down).max.z,'The housing must rise above the closed lid.');
        const f=up.frame,{ratio}=bodyTransform(f,up.margins);
        const z=f.lid(0,(lo+hi)/2,0)[2]-f.radius;
        // Sample the upper, middle and lower thirds. Every ray should hit
        // the lens or its fluting before hitting a bumper or the hood.
        for(const s of [-1,1])for(const v of [.245,.435,.625]){
           const x=f.lid(0,s*(lo+.45*(hi-lo)),0)[0]*ratio;
           const ray=new Raycaster(new Vector3(x,-d.length,z+v*rise),new Vector3(0,1,0));
           const first=ray.intersectObject(up.root,true)[0]?.object;
           assert(first?.parent===up.groups.get('frontLights')&&[up.palette.reflector,up.palette.polish].includes(first.material),
             car.year+' '+car.model+' '+opt.body+' '+ref.label+' hidden lamp '+s+' at '+v);
           const closed=ray.intersectObject(down.root,true)[0]?.object;
           assert(!closed||closed.parent!==down.groups.get('frontLights')||closed.material!==down.palette.reflector);
           checks++;
        }
        configurations++;
      }finally{up.dispose();down.dispose()}
    }
  }
 }
}
assert(configurations>=4);
console.log(configurations+' equipment configurations and '+checks+' lamp sightlines checked.');
