// A tag can be reused across engines. Service records apply only to the
// vehicle lines linked to them. Keep generic chart entries unassigned.
export function unitIndex(fleet) {
  const groups=new Map();
  const obtain=(id,unit,model)=>{
    const key=id+'/'+(model||'');
    if(!groups.has(key))groups.set(key,{
      key,id,unit,model,applications:[],service:unit.catalog?.[model]?unit.service:null,
    });
    return groups.get(key);
  };
  for(const [id,unit] of Object.entries(fleet.units)){
    if(unit.scope)obtain(id,unit,null);
  }
  for(const car of fleet.cars){
    for(const variant of car.variants){
      for(const id of variant.units||[]){
        const unit=fleet.units[id];
        if(!unit||unit.scope||unit.engine!==variant.engine||car.year!==unit.year||
          !variant.transmission.startsWith(unit.transmission))throw Error('Mismatched transmission reference '+id);
        const group=obtain(id,unit,car.model);
        group.applications.push({car,variant});
      }
    }
  }
  return [...groups.values()].map(group=>{
    const {unit,model,applications,service}=group;
    const car=applications[0]?.car;
    const detail=unit.tags.join(' / ');
    const vehicle=car?[car.make,model].join(' '):unit.scope;
    const title=[unit.year,vehicle,unit.engine,detail].filter(Boolean).join(' · ');
    const terms=[title,unit.transmission,unit.rpo,unit.axle,unit.converter,unit.srta,service,
      unit.effective?.toFixed(2),unit.stall,unit.reluctor,unit.platforms?.map(k=>k+' body').join(' '),
      unit.transmission==='4T60'||unit.transmission==='440-T4'?'440-t4 440t4 4t60 hydraulic':'',
      car?.code?car.code+' body':'',...applications.map(a=>a.variant.trim)];
    return {...group,title,vehicle,tags:detail,text:terms.filter(Boolean).join(' ').toLowerCase()};
  }).sort((a,b)=>a.unit.year-b.unit.year||a.title.localeCompare(b.title,'en'));
}
export const assigned=(group,car,variant)=>group.applications.some(a=>a.car===car&&a.variant===variant);

// A series-level record can be a starting point for research, but never
// gives the selected car a tag, a catalog part, or a fit recommendation.
export function chartGroups(rows,car,variant){
 return rows.filter(({unit:u})=>u.scope&&!u.exportOnly&&u.year===car.year&&
   u.platforms.includes(car.code)&&variant.transmission.split(' ')[0]===u.transmission&&
   (!u.aspiration||(['L67','L32'].includes(variant.engine)&&u.aspiration==='SC')));
}

export function findUnits(groups,query) {
  const terms=query.toLowerCase().split(/\s+/).filter(Boolean);
  return groups.filter(g=>terms.every(term=>g.text.includes(term)));
}
const common=(a,b)=>a!=null&&a===b;
export function compareUnits(a,b) {
  const u=a.unit,v=b.unit;
  return {
    service:common(a.service,b.service),
    srta:common(u.srta,v.srta),
    tag:u.tags.some(k=>v.tags.includes(k)),
    gearing:common(u.effective,v.effective),
    converter:common(u.converter,v.converter),
    transmission:common(u.transmission,v.transmission),
  };
}
export function relatedUnits(rows,first) {
  const score=g=>{
    const q=compareUnits(first,g),a=first.unit,b=g.unit;
    return 80*q.service+60*q.srta+30*q.tag+10*q.transmission+
       8*(a.year===b.year)+4*common(a.engine,b.engine)+q.gearing+q.converter-
       Math.min(10,Math.abs(a.year-b.year))*.35;
  };
  return rows.filter(g=>g!==first).sort((a,b)=>score(b)-score(a));
}
export const derivedRatio=u=>u.sprockets&&u.differential?
 u.differential*u.sprockets[1]/u.sprockets[0]:null;

export function unitSummary(a,b) {
  const common=compareUnits(a,b);
  if(a.unit.scope||b.unit.scope)return 'This comparison includes a group without a trim assignment.';
  if(common.service&&!common.gearing)return 'Service number '+a.service+' appears on both records with different gearing. Check the original unit and the replacement history.';
  if(common.service)return 'The two parts listings share service assembly '+a.service+'.';
  if(common.srta)return 'ATRA lists the same service number. Check the individual vehicle listings and design revisions.';
  if(common.tag)return 'An ID code overlaps. Check the model year, engine and options before drawing conclusions.';
  if(common.gearing)return 'These units have the same effective ratio. The records establish no shared assembly number.';
  return 'These references differ in effective gearing. Check converter, controls and application details separately.';
}
export function unitRows(groups) {
  const fmt=n=>n?.toFixed(2);
  const yesNo=v=>typeof v==='boolean'?(v?'Yes':'No'):undefined;
  const entries=[
    ['Vehicle',g=>g.vehicle],
    ['Year',g=>g.unit.year],
    ['Engine',g=>g.unit.engine],
    ['Transmission',g=>g.unit.transmission],
    ['Model code',g=>g.tags],
    ['Option code',g=>g.unit.rpo],
    ['Axle option',g=>g.unit.axle],
    ['Gear pitch',g=>g.unit.pitch],
    ['Design',g=>g.unit.design===1?'First':g.unit.design===2?'Second':null],
    ['TAPshift',g=>yesNo(g.unit.tap)],
    ['Differential',g=>fmt(g.unit.differential)],
    ['Drive / driven',g=>g.unit.sprockets?.join(' / ')],
    ['Effective ratio',g=>fmt(g.unit.effective)],
    ['Converter ID',g=>g.unit.converter],
    ['Chart stall speed',g=>g.unit.stall&&g.unit.stall+' rpm'],
    ['VSS reluctor',g=>g.unit.reluctor&&g.unit.reluctor+' teeth'],
    ['Converter diameter',g=>g.unit.diameter&&g.unit.diameter+' mm'],
    ['Internal mode switch',g=>yesNo(g.unit.internalSwitch)],
    ['Output shaft',g=>g.unit.output],
    ['Cover bolts',g=>g.unit.coverBolts],
    ['ATRA · SRTA',g=>g.unit.srta],
    ['Catalog service part',g=>g.service]
  ];
  return entries.map(([name,read])=>[name,...groups.map(g=>read(g)??'—')])
    .filter(([, ...values])=>values.some(x=>x!=='—'));
}
