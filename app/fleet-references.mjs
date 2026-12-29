import {galleryLabel,labelRows} from './factory-labels.mjs';
import {unitIndex} from './transmissions.mjs';
import {sectionNames,sectionSize} from './measurements.mjs';
import {dimNames} from './vehicles.mjs';
import {braking} from './coach/brakes.mjs';

const join = values=>values.filter(Boolean).join(' · ');
const mm = value=>Number(value.toFixed(3))+' mm';

function brakeDetails(p){
  return join([
     (p.drum?'Bore ':'Disc ')+mm(p.diameter),
     p.drum&&p.outside&&'Casting OD '+mm(p.outside),
     p.thickness&&'Thickness '+mm(p.thickness),
     p.maximumThickness&&'Maximum thickness '+mm(p.maximumThickness),
     p.height&&'Height '+mm(p.height),
     p.centerBore&&'Center bore '+mm(p.centerBore),
     p.holes&&p.holes+' × '+mm(p.boltDiameter),
     p.boltCircle&&'Pitch circle '+mm(p.boltCircle),
  ]);
}
function brakes(car,write){
 for(const num of car.rotorLeads||[]){
   const record=write.rotors[num];
   write.add(record.source,{
    group:'brakes',status:'catalog',num,kind:'GM rotor listing',
    name:write.carName+' · '+record.axle+' rotor',
    value:record.replaces.length?'Replaces '+record.replaces.join(', '):'Model-year listing',
    note:'Verify options and build date. This listing alone does not identify the dimensioned replacement.',
   });
 }
 const data=new Map();
 for(const v of car.variants){
   const w=v.exterior?.wheel;
   if(!w?.brakes)continue;
   for(const axle of ['front','rear']){
     const all=[w.brakes[axle],...(w[axle+'Comparisons']||[])];
     for(const [i,entry] of all.entries()){
       const p=braking(entry,axle);
       if(!p)continue;
       const key=JSON.stringify([axle,p,i>0,w.brakeNote]);
       if(!data.has(key))data.set(key,{axle,p,alternative:i>0,trims:new Set(),note:w.brakeNote});
       data.get(key).trims.add(v.trim);
     }
   }
 }
 for(const {axle,p,alternative,trims,note} of data.values()){
   write.add(p.source,{
    group:'brakes',status:alternative?'variant':'alternate',num:p.part,
    kind:p.part?'Replacement example':'Published brake dimensions',
    related:car.variants.filter(v=>trims.has(v.trim)).flatMap(v=>v.exterior.wheel.refs).filter((id,i,refs)=>!id.startsWith('dim')&&i===refs.indexOf(id)).map(id=>write.sources[id]),
    name:write.carName+' · '+axle+(p.drum?' drum':' rotor')+(alternative?' · alternative':''),
    role:[...trims].join(' / '), value:brakeDetails(p),
    note:join([note,p.part&&'Replacement dimensions only. Verify the original brake package and installed position.']),
   });
 }
}
function landmarks(car,write){
  const sizeLabels=Object.entries(sectionSize).map(([k,name])=>[k,dimNames[name]]);
  for(const record of car.measurements||[]){
    const {cm}=record;
    write.add('cvdata',{
       group:'vehicles',status:record.viewOnly?'conflict':'alternate',
       related:[write.sources.cvguide],kind:'Transport Canada CVS',name:write.carName+' · '+record.body+' · body landmarks',
       role:record.trims.join(' / '),
       value:join([
          ...[...sizeLabels,...Object.entries(sectionNames)].map(([k,v])=>cm[k]&&v+' '+cm[k]+' cm'),
          record.curbKg&&'Curb mass '+record.curbKg+' kg',
          record.weight&&'Front / rear '+record.weight+' %',
       ]),
       note:join([record.series,'Row '+record.row,record.compiled&&'Compiled '+record.compiled,record.note,
         record.viewOnly?'View only. These measurements conflict with the selected body.':'Whole centimetres. The compilation year can differ from the model year.']),
    });
  }
  const ride=car.rideHeight;
  if(!ride)return;
  const range=([v,w])=>w==null?mm(v):v+' to '+mm(w);
  write.add(ride.source,{
     group:'vehicles',status:'alternate',kind:'Service references',
     name:write.carName+' · ride height',
     role:ride.application,
     value:join([
       ...(ride.stations||[]).map(([k,offset,...limits],i)=>k+' at '+mm(offset)+(i?' ahead of rear axle':' behind front axle')+' · '+range(limits)),
       ride.z&&'Z '+range(ride.z),ride.d&&'D '+range(ride.d),
       ...Object.entries(ride.tires||{}).map(([k,[z,d]])=>k+' · Z '+mm(z)+' / D '+mm(d)),
     ]),
     note:join([ride.note,'Check the reference points in the service drawing. These dimensions do not specify fender clearance.']),
  });
}
function gearboxReferences(fleet,add){
 if(!fleet.units)return;
 for(const {unit:u,title,service,model,applications} of unitIndex(fleet)){
   const base={group:'gearboxes',name:title,area:model||'Unassigned',kind:u.transmission,
      role:applications.length?applications.map(a=>a.variant.trim).join(' / '):'No trim assignment'};
   const charts=u.refs.filter(id=>!Object.values(u.catalog||{}).includes(id));
   const original=charts[0];
   const related=[...charts.slice(1),...(service?[u.catalog[model]]:[])].map(id=>fleet.sources[id]);
   if(original)add(original,{...base,related,status:u.scope?'open':'alternate',
     value:join([u.transmission,u.rpo,u.axle,u.effective&&'Effective '+u.effective.toFixed(2),
       u.sprockets?.join(' / '),u.converter&&'Converter '+u.converter,
        u.reluctor&&'VSS '+u.reluctor+' teeth',u.stall&&'Chart stall '+u.stall+' rpm',u.srta&&'SRTA '+u.srta]),
     note:join([u.note,'Check the year and application in the transmission comparison before using a tag.']),
   });
   if(service)add(u.catalog[model],{...base,status:'catalog',num:service,
      value:join(['Service assembly '+service,u.transmission,u.engine]),note:'Compare the listed tags, vehicle and revisions in the catalog. A shared number alone cannot establish interchange.'});
 }
}
function componentReferences(car,write){
  for(const group of car.partGroups||[]){
     for(const p of group.parts){
        write.add(group.source,{
           group:'components',status:p.status||'catalog',
           name:write.carName+' · '+p.name,kind:group.area,role:group.scope,
           num:p.number,side:p.side,fit:p.fit,qty:p.qty,
           value:p.size||p.description||'GM '+p.number+' · '+p.name,
           note:join([p.note,'Confirm codes, side and supersessions. A catalog entry does not locate the mounting points or establish fit.']),
        });
     }
  }
}
export function fleetRecords(fleet){
 const rows=[];
 function add(source,fields){
    const [locator,url]=fleet.sources[source];
    rows.push({...fields,source,locator,url});
 }
 for(const car of fleet.cars){
    const write={
      carName:[car.year,car.make,car.model].join(' '),rotors:fleet.rotors,sources:fleet.sources,
      add:(key,row)=>add(key,{...row,area:car.model,aliases:car.aliases}),
    };
    brakes(car,write);
    landmarks(car,write);
    componentReferences(car,write);
    for(const obs of car.factoryLabels||[]){
      write.add(obs.source,{
        group:'labels',status:'observation',name:write.carName+' · '+obs.example,
        kind:'Factory label · '+galleryLabel(obs),role:obs.trim+' · '+obs.body,
        value:join(labelRows(fleet,obs).map(r=>[r.code,r.kind,r.value].filter(Boolean).join(' '))),
        related:obs.refs.map(id=>write.sources[id]),
        note:join([obs.note,'One photographed build. A label alone cannot identify the current parts or confirm interchange.']),
      });
    }
 }
 gearboxReferences(fleet,add);
 return rows;
}
