import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {unitIndex,assigned,chartGroups,findUnits,relatedUnits,unitRows,compareUnits,derivedRatio,unitSummary} from '../app/transmissions.mjs';

const fleet=JSON.parse(await readFile(new URL('../packs/gm-3800.json',import.meta.url),'utf8'));
const records=unitIndex(fleet);
const ids=new Set(records.map(g=>g.key));
assert.equal(ids.size,records.length);
assert.deepEqual(new Set(records.map(g=>g.id)),new Set(Object.keys(fleet.units)));
const services=new Map();
for(const g of records){
 const u=g.unit;
 assert(!u.scope===!!g.applications.length);
 assert(u.tags.length>0);
 assert(u.refs.length&&u.refs.every(x=>fleet.sources[x]));
 assert(g.service===null||fleet.sources[u.catalog[g.model]]);
 for(const n of [u.service,u.srta])if(n)assert.match(n,/^\d{8}$/);
 if(g.service){
   const key=services.get(g.service);
   if(key&&key.effective!==u.effective){
     assert(key.reviewGearing&&u.reviewGearing&&key.note&&u.note,'Unreviewed gearing conflict for '+g.service);
   }
   services.set(g.service,u);
 }
 if(u.supersession)assert(u.srta&&u.service&&u.refs.includes(u.supersession));
 for(const tag of u.tags){
   if(u.transmission==='440-T4'||u.transmission==='4T60'){
     assert(u.scope&&u.year>=1988&&u.year<1991);
     assert.match(tag,/^[A-Z]{2}H$/);
     assert.match(u.converter,/^[A-Z][A-Z][49]B$/);
     assert.equal(u.reluctor,undefined);
   }else{
     assert.match(tag,/^[0-9][A-Z][A-Z0-9][WB]$/);
     assert.equal(Number(tag[0]),u.year%10);
   }
   if(u.scope)assert(u.platforms.length&&u.platforms.every(p=>/^[A-Z]$/.test(p)));
   if(u.transmission==='4T60-E')assert([30,31].includes(u.reluctor));
   if(u.year<1997)assert(u.stall>0);
   assert(findUnits(records,tag.toLowerCase()).includes(g));
 }
 if(u.sprockets){
    const ratio=derivedRatio(u);
    assert(Math.abs(ratio-u.effective)<.0051,g.id+' '+ratio);
 }else assert.equal(derivedRatio(u),null);
 if(u.axle)assert.equal(u.effective,{FR2:2.93,FR9:3.29,F83:3.05,FQ3:2.86}[u.axle]);
 for(const {car,variant} of g.applications){
    assert(assigned(g,car,variant));
    assert.equal(car.model,g.model);
    assert(u.tags.every(t=>variant.ident.includes(t)));
    assert(u.refs.every(k=>car.refs.includes(k)));
    assert(unitRows([g]).every(row=>row.length===2&&row[1]!=='—'));
 }
 assert.equal(assigned(g,{record:{}},{}),false);
}
const browse=(m,y)=>{
 const car=fleet.cars.find(c=>c.model===m&&c.year===y);
 return chartGroups(records,car,car.variants[0]).flatMap(g=>g.unit.tags).sort();
};
assert.deepEqual(browse('Riviera',1988),['BRH','BYH']);
assert.deepEqual(browse('Reatta',1990),['BPH','BWH','WNH','WPH']);
assert.deepEqual(browse('Riviera',1993),['3YRW']);
assert.deepEqual(browse('Riviera',1991),[]);
assert.deepEqual(browse('LeSabre',1991),[]);
assert.equal(findUnits(records,'BHH').length,2);
assert.equal(findUnits(records,'1989 BHH 440t4')[0].unit.stall,1895);
assert.equal(findUnits(records,'1990 WMH hydraulic')[0].unit.stall,1420);
assert.equal(findUnits(records,'5YDW')[0].unit.reluctor,31);
assert.equal(findUnits(records,'6YLW')[0].unit.reluctor,30);
assert.equal(findUnits(records,'5PMW')[0].unit.exportOnly,true);
const pick=(model,tag)=>records.find(g=>g.model===model&&g.unit.tags.includes(tag));
const riv=pick('Riviera','7FBB'),park=pick('Park Avenue','7BMB'),w=pick('Grand Prix','7HKB');
assert.equal(relatedUnits(records,riv)[0],park);
assert.equal(riv.service,'89059825');
const oldReg=pick('Regal','6HBW'),newReg=pick('Regal','7HBW');
assert(compareUnits(oldReg,newReg).service);
assert(!compareUnits(oldReg,newReg).gearing);
assert(unitSummary(oldReg,newReg).includes('different gearing'));
assert.equal(w.service,'89059827');
assert.equal(w.unit.srta,'24210251');
assert(w.unit.supersession);
assert(compareUnits(riv,park).service);
assert(compareUnits(riv,w).gearing);
assert(!compareUnits(riv,w).service);
assert(!compareUnits(riv,w).converter);
assert(unitSummary(riv,park).includes(riv.service));
assert(!relatedUnits(records,riv).includes(riv));
assert(findUnits(records,'1997 7bmb  BUICK').length===2);
assert.equal(findUnits(records,'2C2W')[0].applications.length,0);
assert.equal(findUnits(records,'ZZZZ').length,0);
assert.equal(pick('Grand Prix','5CGB').unit.effective,2.93);
assert.equal(pick('Grand Prix','5CBB').unit.effective,3.29);
assert(!pick('Grand Prix','5CGB').applications.some(x=>x.variant.trim.includes('Comp G')));
assert.equal(pick('LeSabre','2PAB').unit.internalSwitch,true);
assert(!pick('Bonneville','1FCB'));
assert(!compareUnits(pick('Grand Prix','1XAB'),pick('Grand Prix','2XAB')).service);
assert.equal(pick('Grand Prix','4LBB').unit.engine,'L26');
assert.equal(pick('Regal','4LBB').unit.engine,'L36');
assert.equal(pick('Grand Prix','8LBB').service,'17804441');
console.log(records.length+' application and family records, '+services.size+' distinct service part numbers.');
