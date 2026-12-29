import assert from 'node:assert/strict';
import {readFileSync,readdirSync} from 'node:fs';
import {evaluatePhoto,compareSide,referenceCase,median,roles,alignPreset} from '../app/coach/side-checks.mjs';
import {buildExterior} from '../app/coach/build.mjs';
import {renderDimensions} from '../app/vehicles.mjs';
import {keys,sightlines} from '../app/coach/sightlines.mjs';
const path=name=>new URL('../packs/'+name,import.meta.url);
const json=name=>JSON.parse(readFileSync(path(name),'utf8'));
const records=json('side-checks.json'),fleet=json('gm-3800.json');
const profiles=Object.fromEntries(readdirSync(path('profiles')).filter(n=>n.endsWith('.json')).map(n=>[n.slice(0,-5),json('profiles/'+n)]));
const pack={fleet,profiles};
const angles=new Map(),seen=new Set(),counts=new Map(),cases=new Map();
let total=0;
const held=[];
const near=(a,b,t=1e-6)=>assert(Math.abs(a-b)<t,a+' vs '+b);
for(const r of records){
  const test=referenceCase(pack,r);
  const {option,ref,car}=test;
  assert(Object.hasOwn(roles,r.role));
  assert(r.limits&&r.width===800&&r.height>=100);
  assert.match(r.photo,/^[^\\/<>:?#]+\.(jpeg|jpg|png|webp)$/i);
  const id=r.source+' '+r.photo;
  assert(!seen.has(id),id);seen.add(id);
  const prior=cases.get(r.source);
  // Views of one car that contributed to shaping must not become holdouts.
  if(prior)assert.equal(r.role==='holdout',prior==='holdout',id);
  cases.set(r.source,r.role);
  assert(fleet.sources[r.source]&&car.refs.includes(r.source)&&option.spec.refs.includes(r.source),id);
  assert.equal(ref.unit,r.unit);
  assert.equal(option.id,r.profile);
  const points=[...r.points,...Object.values(r.marks)];
  for(const point of points){
     assert(point.length===2&&point.every(Number.isFinite));
     assert(point[0]>0&&point[0]<r.width&&point[1]>0&&point[1]<r.height,id);
  }
  assert(Object.keys(r.marks).length>=3);
  const {fit,frame,rows,span,variants,transform,margins,anchors:placed}=compareSide(test,r);
  assert(variants.length>0&&variants.length<=6);
  const front=fit.project(fit.front),rear=fit.project(fit.rear);
  const anchors=sightlines(frame,fit.side);
  if(!counts.has(option.id)){
    const assembled=buildExterior(option,renderDimensions(ref));
    try{
      assert.deepEqual(margins,assembled.margins);
      near(transform.station(-margins.front),0);
      near(transform.station(frame.l+margins.rear),frame.l);
      near(transform.station(frame.front),frame.front);
      near(transform.station(frame.rear),frame.rear);
      near((frame.w+margins.halfWidth)*transform.ratio,frame.w);
      for(const [k,[x,y,z]] of Object.entries(anchors)){
        near(placed[k][0],x*transform.ratio);
        near(placed[k][1],transform.station(y));
        near(placed[k][2],z);
      }
    }finally{assembled.dispose();}
  }
  for(const [i,p] of [front,rear].entries())p.forEach((x,j)=>near(x,r.points[i][j]));
  assert.equal(rows.length,Object.keys(r.marks).length);
  for(const {key,along,normal,predicted:[x,y],expected:[u,v],percent,sensitivity} of rows){
    assert(Object.hasOwn(keys,key)&&Object.hasOwn(anchors,key));
    assert(sensitivity>=0&&Number.isFinite(sensitivity));
    near(Math.hypot(x-u,y-v),Math.hypot(along,normal));
    near(along*100/span,percent);
    if(r.role==='holdout')held.push(Math.abs(percent));
    total++;
  }
  // Pixel coordinate rescaling must not alter the wheel-normalized result.
  const doubled={...r,width:r.width*2,height:r.height*2,points:alignPreset(r,r.width*2,r.height*2),marks:Object.fromEntries(Object.entries(r.marks).map(([k,v])=>[k,v.map(x=>x*2)]))};
  const larger=evaluatePhoto(option,ref,doubled);
  rows.forEach((row,i)=>near(row.along/span,larger.rows[i].along/larger.span));
  assert.equal(alignPreset(r,800,r.height*.75),null);
  counts.set(option.id,(counts.get(option.id)||0)+1);
  angles.set(r.role,(angles.get(r.role)||0)+1);
}
assert.deepEqual([...angles.keys()].sort(),Object.keys(roles).sort());
assert(Object.keys(profiles).length===counts.size);
for(const id of ['bn00','bn88'])assert.equal(profiles[id].fuel[2],1);
assert.throws(()=>referenceCase(pack,{...records[0],unit:'unavailable'}));
assert.throws(()=>referenceCase(pack,{...records[0],make:'unrelated'}));
assert.equal(median([4,2,1,8]),3);
assert.equal(median([2,0,5]),2);
assert.throws(()=>median([]));
console.log(counts.size+' profiles, '+records.length+' views, '+cases.size+' listings, '+total+' landmarks');
console.log(angles.get('holdout')+' reserved views, '+held.length+' points. Median absolute along-hub shift '+median(held).toFixed(3)+'%, largest '+Math.max(...held).toFixed(3)+'%. Image positions only.');
