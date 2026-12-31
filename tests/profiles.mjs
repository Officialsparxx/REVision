import assert from 'node:assert/strict';
import {readFile,readdir} from 'node:fs/promises';
import {applicable} from '../app/vehicles.mjs';
import {configureBody} from '../app/engines/assembly.mjs';
import {availability, garageMode} from '../app/coach/availability.mjs';
import {exteriorOptions} from '../app/coach/build.mjs';
import {profileFor,profileUses,detailedBody,yearRanges} from '../app/coach/profiles.mjs';
import {availableLayers,showBody,detailLayer,isolateBody,reconcileBody} from '../app/coach/detail-parts.mjs';

const load=async name=>JSON.parse(await readFile(new URL('../packs/'+name,import.meta.url),'utf8'));
const {cars}=await load('gm-3800.json');
const profiles={};
for(const filename of await readdir(new URL('../packs/profiles/',import.meta.url))){
 if(filename.endsWith('.json'))profiles[filename.slice(0,-5)]=await load('profiles/'+filename);
}
for(const [id,p] of Object.entries(profiles)){
 const result=profileFor(profiles,id);
 assert.equal(result.name,p.name);
 if(!p.reuse)continue;
 for(const key of p.reuse.fields){
   assert(!Object.hasOwn(p,key));
   assert.equal(result[key],profiles[p.reuse.from][key]);
 }
 assert(!Object.hasOwn(result,'detailFrom'));
}
const sample={a:{name:'A',arch:[2,3],detailFrom:{}},b:{name:'B',reuse:{from:'a',fields:['arch'],reason:'Test'}}};
assert.deepEqual(profileFor(sample,'b').arch,[2,3]);
for(const fields of [['detailFrom'],['name'],['arch','arch'],[],['__proto__'],['missing']]){
 assert.throws(()=>profileFor({...sample,b:{reuse:{...sample.b.reuse,fields}}},'b'));
}
assert.throws(()=>profileFor({...sample,c:{reuse:{...sample.b.reuse,from:'b'}}},'c'));
assert.throws(()=>profileFor({...sample,b:{arch:1,reuse:sample.b.reuse}},'b'));
assert.throws(()=>profileFor({...sample,a:sample.b},'a'));
assert.equal(yearRanges([1993,1991,1998,1992,1991]),'1991–1993, 1998');

const uses=profileUses(cars,'rv95');
assert.equal(uses.length,9);
assert.equal(yearRanges(uses.map(({car})=>car.year)),'1995–1999');
const match=(records,c,v)=>detailedBody(records,c,v,exteriorOptions(c,v,profiles)[0]);
let masters=0;
for(const {car,variant} of uses){
 const hit=match(cars,car,variant);
 assert.equal(hit?.car.year,1997);
 assert.equal(hit?.variant.engine,'L67');
 assert.equal(hit.shared,!applicable(car,variant));
 const cfg={style:'stock',hidden:new Set()};
 const geo={stock:{frontPlate:'riviera-script-1'}};
 const plate={zone:'stock.nose',piece:'plate',motion:'body'};
 configureBody(cfg,geo,car,variant,hit);
 assert.equal(cfg.frontPlate,true);
 assert(showBody(plate,cfg,hit.shared));
 cfg.frontPlate=false;
 configureBody(cfg,geo,car,variant,hit);
 assert(!showBody(plate,cfg,hit.shared));
 configureBody(cfg,geo,car,variant,null);
 assert.equal(cfg.frontPlate,undefined);
 configureBody(cfg,geo,car,variant,hit);
 assert(showBody(plate,cfg,hit.shared));
 if(!hit.shared)masters++;
}
assert.equal(masters,1);
for(const c of cars)for(const v of c.variants){
 for(const opt of exteriorOptions(c,v,profiles)){
   assert.equal(!!detailedBody(cars,c,v,opt),opt.id==='rv95');
 }
}
for(const edit of [
 (c)=>{c.record={};},
 (c)=>{c.year=2000;},
 (c)=>{c.make='Pontiac';},
 (c,v)=>{v.exterior.wheel.code='235/50R16';},
 (c,v)=>{v.exterior.wheel.pcd=120;},
 (c)=>{c.dimensionSets[0].values.frontTrack+=1;},
]){
 const c=structuredClone(uses[0].car),v=c.variants[0];
 edit(c,v);
 assert(!match([...cars,c],c,v));
}
const core=structuredClone(cars);
for(const c of core)for(const v of c.variants){
 delete v.host; delete v.asset;
}
for(const {car,variant} of profileUses(core,'rv95'))assert(!match(core,car,variant));

const community=structuredClone(cars);
for(const car of community)for(const v of car.variants)delete v.host;
for(const fleet of [cars,community,core]){
  const counts={model:0,frame:0,dimensions:0};
  for(const car of fleet)for(const v of car.variants){
    if(fleet!==cars)assert(!applicable(car,v));
    for(const opt of exteriorOptions(car,v,profiles)){
      const models=availability(fleet,car,v,opt);
      const mode=garageMode(models,'model');
      counts[mode]++;
      assert.equal(garageMode(models,'dimensions'),'dimensions');
      assert.equal(garageMode(models,'placeholder'),models.detail?'model':'placeholder');
      if(models.detail)assert.equal(garageMode(models,'study'),'study');
      if(models.cradle)assert.equal(mode,'frame');
    }
  }
  assert.equal(counts.model,fleet===core?0:9);
  assert.equal(counts.frame,fleet===core?0:2);
  assert(counts.dimensions>200);
}
assert.equal(garageMode({detail:null,placeholder:false},'placeholder'),'dimensions');
const cfg={style:'stock',hidden:new Set(),spread:20,hood:60,trunk:50,spoiler:true};
const group=(zone,piece,motion='body')=>({zone,piece,motion});
const grille=group('all','grille','hood'),engine=group('all','engine'),bumper=group('stock.nose','frontskin');
assert.equal(detailLayer('stock.nose','grille','hood'),'grille');
assert.equal(detailLayer('frontbar','other','body'),'frontbar');
assert.equal(detailLayer('all','other','01SL'),'hood');
assert(showBody(engine,cfg));
assert(!showBody(engine,cfg,true));
assert(!showBody(group('all','cover'),cfg,true));
assert(showBody(bumper,cfg));
isolateBody(cfg,false,'grille');
assert(!showBody(bumper,cfg));
assert(showBody(grille,cfg));
assert.equal(cfg.hood+cfg.trunk+cfg.spread,0);
isolateBody(cfg,false,'engine');
reconcileBody(cfg,true);
assert.equal(cfg.hidden.size,0);
assert.throws(()=>isolateBody(cfg,true,'engine'));
cfg.style='wide';
assert(!showBody(bumper,cfg));
assert(!availableLayers(cfg,false).frontbar);
assert(showBody(group('kit.P','W4'),cfg));
isolateBody(cfg,false,'lip');
cfg.spoiler=false;
reconcileBody(cfg,false);
assert(showBody(grille,cfg));
console.log('One 1997 master, nine Riviera applications, explicit profile inheritance, isolation and host separation OK.');
