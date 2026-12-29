import {compareLabel,lookupCodes,labelRows} from '../app/factory-labels.mjs';
import assert from 'node:assert/strict';
import {readFileSync as read,readdirSync as ls} from 'node:fs';
import {vehicleIndex,filterVehicles,snapshot,compareVehicles,comparisonCsv,defaultComparison} from '../app/fleet.mjs';
import {projectionPair} from '../app/coach/elevation.mjs';
import {brakeStudy} from '../app/coach/build.mjs';
import {asCar,FORMAT} from '../app/vehicles.mjs';
import {indexRecords,search,vehicleAndHardwareReferences} from '../app/search.mjs';
import {webAddress} from '../app/records.mjs';

const packs=new URL('../packs/',import.meta.url);
const dir=new URL('profiles/',packs);
const profiles=Object.fromEntries(ls(dir).filter(f=>f.endsWith('.json')).map(f=>[f.slice(0,-5),JSON.parse(read(new URL(f,dir)))]));
const fleet=JSON.parse(read(new URL('gm-3800.json',packs)));
const project=asCar({
 format:FORMAT,units:'mm',dimensions:{length:5100,width:1800,height:1500,wheelbase:2700},
 basis:{length:'estimated',width:'estimated',height:'estimated',wheelbase:'estimated'},
 vehicle:{year:1997,make:'Buick',model:'Riviera',trim:'=example',market:'US',body:'Coupe',engine:'unknown',transmission:'unknown'},
 source:'test only',notes:''
});
const rows=vehicleIndex([...fleet.cars,project],profiles,fleet.units),query=q=>filterVehicles(rows,q);
const select=q=>{
 const result=query(q);
 assert.equal(result.length,1,q);
 return snapshot(result[0]);
};
assert.equal(new Set(rows.map(r=>r.title)).size,rows.length);
assert.deepEqual(query('92 LeSabre').map(r=>r.variant.trim),['Custom','Limited']);
assert.deepEqual(query('’92 Le Sabre'),query('1992 LeSabre'));
assert.deepEqual(query('la crosse'),query('Allure'));
const tTypes=query('1988 T Type');
assert(tTypes.every(r=>r.car.year===1988&&r.variant.trim==='T-Type'));
for(const model of ['Electra','LeSabre','Riviera'])assert(tTypes.some(r=>r.car.model===model));
assert.equal(select('89 Electra Ultra').opt.wheel.code,'205/70R15');
assert.equal(select('88 LeSabre T-Type').car.model,'LeSabre');
assert.equal(select('88 Riviera T Type').car.model,'Riviera');
assert.deepEqual(query('99 GP GTP').map(r=>r.body),['Coupe','Sedan']);
assert.deepEqual(query('04 GP GT').map(r=>r.variant.trim),['GT1','GT2']);
assert.equal(select('05 GP GT').variant.trim,'GT');
assert.equal(select('03 SE').car.model,'Bonneville');
assert.equal(select('1999 SSE').variant.trim,'SSE');
assert.equal(select('01 Regal GS').variant.engine,'L67');
assert.equal(select('92 lesabre limited').variant.engine,'L27');
assert.deepEqual(query('7BMB').map(v=>v.car.model),['Park Avenue','Riviera']);
assert.deepEqual(query('1997 w body'),query('1997 W-Body'));
assert(query('1997 W body').every(v=>v.car.code==='W'));
assert(query('24210251').some(v=>v.car.model==='Regal'));
assert.equal(query('1992 impala').length,0);
assert.equal(query('1997 LeSabre L67').length,0);
const a=select('97 Riviera Supercharged'),b=select('92 lesabre limited'),c=select('91 Bonneville LE');
const local=select('example'),delta=(x,y,key)=>compareVehicles(x,y).dims.find(r=>r.key===key)?.delta;
assert.equal(delta(a,b,'wheelbase'),-76.2);
assert.equal(delta(a,b,'width'),-2.54);
assert.equal(delta(b,snapshot(b,1),'rearTrack'),-5.16);
assert.deepEqual(compareVehicles(a,select('97 Park Avenue ultra')).services,['89059825']);
assert.deepEqual(compareVehicles(a,select('97 Regal GS')).services,[]);
assert.equal(compareVehicles(b,c).brakes[1][1].diameter,225);
assert.equal(compareVehicles({...b,opt:brakeStudy(b.opt,1)},c).brakes[0][1].diameter,277.9);
assert.equal(compareVehicles(b,c).brakes[0][1].diameter,277.8);
assert(!defaultComparison(a,rows).car.record);
assert.throws(()=>snapshot(a,1000));
assert(c.model.dimensions.rearTrack>0);
assert.deepEqual(c.model.missingTracks,['rearTrack']);
assert.equal(c.ref.dims.rearTrack,undefined);
assert.equal(delta(b,c,'rearTrack'),null);
assert(comparisonCsv(b,c).includes('rearTrack,1534.16,,\r\n'));
assert(!comparisonCsv(c,c).includes('rearTrack'));
assert.equal(local.model.frame,null);
assert(!comparisonCsv(local,a).includes('example'));
assert.equal(projectionPair([local.model,a.model]),null);
assert(projectionPair([local.model,a.model],'plan','nose'));
assert.throws(()=>projectionPair([a.model,b.model],'plan','roof'));
for(const row of rows.filter(r=>r.opt)){
 for(const i of row.refs.keys()){
   const m=snapshot(row,i).model;
   assert(m.frame&&Number.isFinite(m.front));
   for(const view of ['side','plan'])for(const datum of ['nose','front','rear']){
     const pair=projectionPair([a.model,m],view,datum);
     assert(Number.isFinite(pair.scale)&&pair.scale>0);
     for(const [j,v] of [a.model,m].entries()){
       const offset=datum==='nose'?0:v.front+(datum==='rear'?v.dimensions.wheelbase:0);
       assert(Math.abs(pair.centers[j]+pair.scale*offset-pair.datum)<1e-6);
       assert(pair.centers[j]>=21.999&&pair.centers[j]+v.dimensions.length*pair.scale<=538.001);
     }
   }
 }
}
const records=vehicleAndHardwareReferences({fleet,hardware:{parts:[]}}),index=indexRecords(records);
for(const r of records){
 assert(r.name&&r.value&&r.status&&r.locator&&webAddress(r.url),JSON.stringify(r));
 assert(!/NaN|undefined|null/.test(r.value),r.name);
 for(const [title,url] of r.related||[])assert(title&&webAddress(url));
}
const find=(q,group)=>search(index,q,group);
assert.equal(find('1992 lesabre BR5576','brakes')[0].num,'BR5576');
assert(find('18018860','brakes').some(r=>r.num==='18060234'&&r.area==='LeSabre'));
assert(find('1992 LeSabre body landmarks','vehicles')[0].value.includes('146 cm'));
const droptop=find('1990 Reatta convertible body landmarks','vehicles')[0];
assert.match(droptop.value,/Wheelbase 250 cm.*Curb mass 1619 kg/);
assert.match(droptop.note,/no glass or overhang/);
assert(!droptop.value.includes('Front overhang'));
assert(find('7BMB','gearboxes').some(r=>r.num==='89059825'));
assert.equal(find('1999 Grand Prix ride','vehicles').length,1);
assert(find('2009 Allure','vehicles').every(r=>r.area==='LaCrosse'));
console.log(rows.length-1,'built-in choices, comparisons, partial records and',records.length,'searchable sources checked.');

const leads=records.filter(r=>r.group==='components');
const partKeys=new Set();
for(const row of leads){
   assert(/^\d{5,10}$/.test(row.num),row.num);
   assert(row.kind&&row.role&&row.note);
   const key=[row.name,row.side,row.num,row.fit,row.role,row.kind].join('|');
   assert(!partKeys.has(key),'Duplicate '+key);
   partKeys.add(key);
}
assert(find('1991 Reatta M8x1.25x50','components').some(r=>r.num==='25555386'&&r.value.includes('20.5 mm')));
assert(!find('1990 Reatta M8x1.25x50','components').length);
assert(find('1991 Reatta 3531037','components').length);


const seenCodes=new Set();
for(const car of fleet.cars){
 for(const obs of car.factoryLabels||[]){
    const entry=rows.find(r=>r.car===car&&r.variant.trim===obs.trim&&r.body===obs.body);
    assert(entry,obs.example);
    const label=compareLabel(fleet,obs,entry.variant,entry.opt);
    assert(label.same);
    assert(obs.gallery.length&&obs.gallery.every(n=>Number.isInteger(n)&&n>0));
    assert(car.refs.includes(obs.source)&&obs.refs.every(k=>car.refs.includes(k)));
    assert(new Set(obs.codes).size===obs.codes.length);
    for(const code of obs.codes){
      seenCodes.add(code);
      assert(obs.refs.includes(fleet.labelCodes[code].source));
    }
    const size=labelRows(fleet,obs).find(r=>r.kind==='Tire code')?.value;
    if(size&&obs.main)assert.equal(size,obs.main);
    assert(!label.rows.some(r=>r.differs),obs.example+' · review discrepancy');
 }
}
assert.deepEqual(seenCodes,new Set(Object.keys(fleet.labelCodes)));
assert(find('2004 FR9 KB7','labels').some(r=>r.value.includes('3.29')));
assert(find('1992 Riviera 3635378','components')[0].fit.includes('PH6'));
assert(find('1992 Riviera FW2','labels').some(r=>r.value.includes('3.06')));
const builds=query('04 GP GTP');
const reg=builds.find(r=>r.variant.trim==='GTP'),comp=builds.find(r=>r.variant.trim.includes('Comp'));
const label=comp.car.factoryLabels[0];
const compare=r=>compareLabel(fleet,label,r.variant,r.opt);
assert(!compare(reg).same&&compare(comp).same);
const axle=compare(reg).rows.find(r=>r.code==='FR9');
assert.equal(axle.selected,'2.93');
assert(axle.differs&&axle.value==='3.29');
assert(query('04 GP KB7').length===1&&query('04 GP KB7')[0].variant===comp.variant);
const example=select('92 Riviera Base');
assert(!compareLabel(fleet,example.car.factoryLabels[0],example.variant,example.opt).rows.find(r=>r.code==='FW2').selected);
const codes=lookupCodes(' FR2 Fr2,KB7 ! 000 123L67FR2 long-input ME9',fleet);
assert.deepEqual(codes.map(r=>r.code),['FR2','KB7','000','ME9']);
assert(codes[0].examples.includes('2003 Bonneville SSEi Sedan')&&!codes[3].value);
assert.throws(()=>labelRows(fleet,{codes:['???']}));
console.log(seenCodes.size,'GM codes and',records.filter(r=>r.group==='labels').length,'factory label examples checked.');
