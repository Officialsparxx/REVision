// Manual, pp. 3-2 to 3-9. Keep readings steady for inspection and export.
// The outside temperature and the AUTO fan and outlet values are examples.
import {shapes} from './delco.mjs';

const controls=['auto','fan','temp','wheelTemp'];
const keys=['off','front','rear','vent','recirc'];
const outlets=['floor','mid','windshield'];
export const directions=['Floor','Floor and mid','Mid','Windshield and floor'];
const bars=Array.from({length:7},(_,i)=>'fan'+(i+1));
const zone=Array.from({length:11},(_,i)=>'zone'+i);
export const hasAirControls=(layout)=>layout?.layout==='comfort-2';
const vector=(v)=>Array.isArray(v)&&v.length===3&&v.every(Number.isFinite);

export function validateClimate(stock,meshes,wheel,door){
  const layout=stock.cabinClimate;
  if(!layout) {
    if(stock.entries.some((row)=>row.climateSegment||row.climateControl))
      throw Error('Missing ComforTemp layout.');
    return;
  }
  const extended=hasAirControls(layout);
  if((!extended&&layout.layout!=='comfort-1')||![layout.rockerCentreMM,layout.wheelTemp].every(Number.isFinite))
    throw Error('Unknown ComforTemp layout.');
  if(extended&&(!vector(layout.passengerCentreMM)||!vector(layout.passengerRight)||
    Math.abs(Math.hypot(...layout.passengerRight)-1)>.00001))throw Error('Invalid passenger dial reference.');
  const extra=extended?[...keys,...outlets,...zone,'blower']:[];
  const segments=new Set(['ext','auto',...bars,...extra]);
  for(let cell=0;cell<2;cell++)for(const letter of 'abcdefg')segments.add(cell+letter);
  const allowed=extended?[...controls,...keys,'air','passenger']:controls;
  const missing=new Set(allowed);
  const rows=meshes?[...meshes,...(wheel??[]),...(door??[])].map((mesh)=>mesh.userData):stock.entries;
  for(const row of rows){
    const {climateControl,climateSegment}=row;
    if(!climateControl&&!climateSegment)continue;
    const group=climateControl==='wheelTemp'?'wheel':climateControl==='passenger'||zone.includes(climateSegment)?'doorR':'climate';
    if(!meshes&&row.group!=='all|cabin.'+group+'|inside')throw Error('Misplaced ComforTemp control.');
    if(row.cabinControl||row.radioSegment)throw Error('Conflicting ComforTemp tag.');
    if(climateControl){
      if(!allowed.includes(climateControl)||climateSegment)throw Error('Unknown ComforTemp control.');
      missing.delete(climateControl);
    }else if(!segments.delete(climateSegment))throw Error('Invalid or duplicate ComforTemp segment.');
  }
  if(missing.size||segments.size)throw Error('Incomplete ComforTemp controls or segments.');
}

export function climateControl(mesh,point,layout){
  if(!layout)return null;
  const key=mesh?.userData.climateControl;
  const label=mesh?.userData.climateSegment;
  if(key==='auto'||keys.includes(key))return key;
  if(label==='auto'||keys.includes(label))return label;
  if(!key||!Number.isFinite(point?.y))return null;
  if(key==='passenger'){
    if(!hasAirControls(layout)||![point.x,point.z].every(Number.isFinite))return null;
    const local=[point.x,point.y,point.z].reduce((s,x,i)=>s+(1000*x-layout.passengerCentreMM[i])*layout.passengerRight[i],0);
    return local<0?'cooler':'warmer';
  }
  const centre=key==='wheelTemp'?layout.wheelTemp:layout.rockerCentreMM;
  return key+(point.y*1000>=centre?'Up':'Down');
}

const defaults=()=>({temperature:75,fan:4,auto:true,setting:false,air:0,passenger:4});
export function climateReading(cfg) {
  const set={...defaults(),...cfg.climate};
  const {temperature,fan,auto,setting,passenger,air,front,off,rear,vent,recirc}=set;
  return {temperature,fan:off?0:fan,auto,setting,unit:'°F',outside:34,passenger,
    air:front?'Windshield':directions[air], front:!!front,off:!!off,
    rear:!!rear,vent:!!vent,recirc:!!recirc,
    shown:cfg.cabinLit===false?'':String(setting?temperature:34)};
}

function changeAir(set,step){
  if(set.front){
    set.front=false;
    set.air=step>0?3:0;
  }else if(!set.airHeld){
    // Under automatic control, the first press recalls the current outlet.
    set.airHeld=true;
  }else set.air=(set.air+directions.length+step)%directions.length;
  set.airHeld=true;
  set.auto=false;
  set.setting=true;
}

export function adjustClimate(cfg,action){
  if (cfg.cabinLit===false) return false;
  const set={...defaults(),...cfg.climate};
  const step=action.endsWith('Up')?1:-1;
  if(action==='rear')set.rear=!set.rear;
  else if (action==='auto'){
    Object.assign(set,{auto:true,setting:false,fan:4,front:false,off:false,air:0,airHeld:false,fanHeld:false});
  }else if(action==='off'){
    // With passenger comfort in use, the first OFF cancels that zone.
    if(set.passenger!==null)set.passenger=null;
    else Object.assign(set,{off:true,auto:false,setting:false,air:0,front:false,vent:false,recirc:false});
  }else if(set.off)return false;
  else if(action==='showOutside')set.setting=false;
  else if(action==='showSetting')set.setting=true;
  else if(action==='cooler'||action==='warmer'){
    set.passenger=Math.max(-5,Math.min(5,(set.passenger??0)+(action==='warmer'?1:-1)));
  }else if(action==='vent'){
    set.vent=!set.vent;
    if(set.vent)set.recirc=false;
  }else if(action==='recirc'){
    if(set.vent||set.front)return false;
    set.recirc=!set.recirc;
  }else if(action==='front'){
    Object.assign(set,{front:true,auto:false,recirc:false,setting:true});
  }else if(action==='airUp'||action==='airDown')changeAir(set,step);
  else if(/^(wheelTemp|temp)(Up|Down)$/.test(action)) {
    if(set.setting||!action.startsWith('wheel'))
      set.temperature=Math.min(90,Math.max(60,set.temperature+step));
    set.setting=true;
  }else if(action==='fanUp'||action==='fanDown'){
    // Pressing FAN under AUTO first holds the current blower setting.
    if(set.fanHeld)set.fan=Math.min(bars.length,Math.max(1,set.fan+step));
    set.fanHeld=true;
    set.auto=false;
  }else return false;
  cfg.climate=set;
  return true;
}

export function applyClimate(meshes,materials,cfg) {
  const reading=climateReading(cfg);
  const {shown,fan,setting,auto,passenger,air}=reading;
  const active=new Map();
  if(shown){
    if(!setting)active.set('ext','ip_phosphor');
    if(auto)active.set('auto','ip_phosphor');
    if(fan)active.set('blower','ip_phosphor');
    for(const key of keys)if(reading[key])active.set(key,'ip_phosphor');
    if(setting)for(const id of outlets)if(air.toLowerCase().includes(id))active.set(id,'ip_phosphor');
    for(const key of bars.slice(0,fan))active.set(key,'ip_phosphor');
    for(const [i,digit] of [...shown].entries())
      for(const ch of shapes[digit])active.set(i+ch,'ip_phosphor');
    if(passenger!==null){
      active.set('zone5','ip_amberText');
      for(let i=1;i<=Math.abs(passenger);i++){
        const id=5+Math.sign(passenger)*i;
        active.set(zone[id],passenger>0?'ip_warmText':'ip_phosphor');
      }
    }
  }
  for(const mesh of meshes){
    const finish=materials.get(active.get(mesh.userData.climateSegment)??'ip_ghost');
    if(!finish)throw Error('Missing ComforTemp finish.');
    mesh.material=finish;
  }
}
