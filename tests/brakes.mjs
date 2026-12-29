import assert from 'node:assert/strict';
import {readFile,readdir} from 'node:fs/promises';
import * as T from 'three';
import {brakeLabel,braking,brakeSection,makeBrake} from '../app/coach/brakes.mjs';
import {brakeChoices,brakeStudy,exteriorOptions} from '../app/coach/build.mjs';
import {modelKit} from '../app/coach/surfaces.mjs';
import {tireSize} from '../app/coach/rolling.mjs';

const json=async f=>JSON.parse(await readFile(new URL('../packs/'+f+'.json',import.meta.url)));
const fleet=await json('gm-3800'),library=await json('brakes'),profiles={};
for(const file of await readdir(new URL('../packs/profiles/',import.meta.url))){
 if(file.endsWith('.json'))profiles[file.slice(0,-5)]=await json('profiles/'+file.slice(0,-5));
}
const near=(a,b,t=.002)=>assert.ok(Math.abs(a-b)<t,a+' vs '+b);
let references=0;
const parts=new Set();
for(const car of fleet.cars)for(const variant of car.variants){
 for(const opt of exteriorOptions(car,variant,profiles)){
   const front=brakeChoices(opt,'front'),rear=brakeChoices(opt,'rear');
   for(const axle of ['front','rear']){
     const choices=axle==='front'?front:rear;
     assert.equal(new Set(choices.map(brakeLabel)).size,choices.length);
     for(const [index,entry] of choices.entries()){
       const value=braking(entry,axle);
       assert(fleet.sources[value.source]&&opt.wheel.refs.includes(value.source)&&car.refs.includes(value.source));
       assert((value.outside??value.diameter)<tireSize(opt.wheel.code).bead);
       if(value.part)parts.add(value.part);
       const current=brakeStudy(opt,axle==='front'?index:0,axle==='rear'?index:0);
       assert.equal(current.wheel.brakes[axle],entry);
       references++;
     }
   }
   if(front.length&&rear.length){
     const both=brakeStudy(opt,front.length-1,rear.length-1);
     assert.equal(both.wheel.brakes.front,front.at(-1));
     assert.equal(both.wheel.brakes.rear,rear.at(-1));
     assert.equal(opt.wheel.brakes.front,front[0]);
     assert.equal(opt.wheel.brakes.rear,rear[0]);
   }
 }
}
assert.deepEqual([...parts].sort(),Object.keys(library).sort());
let checks=0;
for(const [part,item] of Object.entries(library)){
 const axle=item.axle;
 const p=braking({part},axle),section=brakeSection(p);
 assert.throws(()=>braking({part},axle==='front'?'rear':'front'));
 near(p.diameter,p.drum?item.inside:item.outside);
 near(p.height,item.height);
 for(const s of [-1,1]){
    const kit=modelKit(),wheel=225;
    const shift=wheel*.196;
    const axis={index:axle==='front'?0:1,center:[-s*shift,0,0],s};
    makeBrake(kit,'test',{tire:{section:wheel,bead:431.8}},axis,{brakes:{[axle]:{part}}});
    const {groups,palette}=kit.finish([0,0,0]);
    const group=groups.get('test');
    try{
      const trace=(y,z)=>new T.Raycaster(new T.Vector3(s*100,y,z),new T.Vector3(-s,0,0))
        .intersectObject(group,true).map(hit=>s*hit.point.x);
      const plane=trace(0,p.centerBore/2+3);
      near(Math.max(...plane),0);
      near(Math.min(...plane),-section.web);
      assert.equal(trace(0,0).length,0);
      assert.equal(trace(0,p.centerBore/2-.4).length,0);
      const friction=group.children.find(m=>m.material===palette.brake);
      const b=friction.geometry.boundingBox;
      near(b.max.y-b.min.y,item.outside);
      near(b.max.z-b.min.z,item.outside);
      near(s>0?b.min.x:-b.max.x,-p.height);
      if(p.drum){
        const inside=new T.Raycaster(new T.Vector3(-s*(p.height-14),0,0),new T.Vector3(0,1,0));
        near(inside.intersectObject(friction)[0].point.y,p.inside/2);
      }else near(b.max.x-b.min.x,item.thickness);
      assert.equal(section.holePattern.length,item.boltCircle?item.holes:0);
      for(const [u,v] of section.holePattern){
        near(2*Math.hypot(u,v),item.boltCircle);
        assert.equal(trace(u,v).length,0);
        assert.equal(trace(u+item.boltDiameter/2-.1,v).length,0);
        assert(trace(u+item.boltDiameter/2+.2,v).length>=2);
      }
      checks++;
    }finally{
      for(const m of group.children)m.geometry.dispose();
      for(const m of Object.values(palette))m.dispose();
    }
 }
}
const find=(name,year)=>fleet.cars.find(c=>c.model===name&&c.year===year).variants[0].exterior.wheel.brakes;
const lesabre=find('LeSabre',1992);
near(braking(lesabre.rear).diameter,225);
near(braking(lesabre.rear).outside,276);
near(braking(lesabre.front).diameter,277.8);
const riv=find('Riviera',1997);
near(braking(riv.front).diameter,299.72);
near(braking(riv.front).maximumThickness,32.004);
assert.equal(braking(riv.front).thickness,null);
assert.throws(()=>braking({part:'__proto__'}));
assert.throws(()=>braking({part:'missing'}));
assert.throws(()=>brakeStudy({wheel:{}},1));
console.log(parts.size+' replacement parts, '+references+' choices, '+checks+' mirror and section inspections passed.');
