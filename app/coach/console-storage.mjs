import {poseCabinPart} from './cabin-pose.mjs';

// One static inspection at a time. The reference supplies no intermediate
// hinge path or spring travel. All axes here are in the Y-up viewer frame.
const controls = {
  lid: 'lid', release: 'lid', cups: 'cups', shutter: 'ash', drawer: 'ash',
  tray1: 'tray1', tray2: 'tray2', tray3: 'tray3', tray4: 'tray4',
};
export const storageLabels={
  lid:'Armrest open', cups:'Cupholder cover closed', ash:'Ashtray open',
  tray1:'CD tray 1 open',tray2:'CD tray 2 open',tray3:'CD tray 3 open',tray4:'CD tray 4 open',
};

export function storageChoices(cfg){
  if ((cfg.cabinSlots?.console?.mode ?? 'stock') !== 'stock') return [];
  return Object.keys(storageLabels).filter(id=> cfg.cabin95!=='tape'||!id.startsWith('tray'));
}

export function selectStorage(cfg, action) {
  if (!action) return false;
  if (action==='rest' || action===cfg.consolePose) delete cfg.consolePose;
  else if(storageChoices(cfg).includes(action)) cfg.consolePose=action;
  else return false;
  return true;
}

export function storageAction(mesh){
  const id=mesh?.userData?.storageControl;
  return Object.hasOwn(controls,id) ? controls[id]:null;
}

export function validateStorage(stock, decoded){
  const meta=stock.cabinStorage;
  const rows=stock.entries.filter(entry=>entry.storageControl!=null);
  if (meta == null && rows.length===0) return;
  if (meta?.layout!=='floor-1' || !meta.poses || Array.isArray(meta.poses) ||
      Object.keys(meta.poses).length!==Object.keys(controls).length-1)
    throw Error('Unknown or incomplete floor console.');
  const vector=(p)=>Array.isArray(p)&&p.length===3&&p.every(v=>Number.isFinite(v)&&Math.abs(v)<3000);
  const groups = new Map();
  for(const [tag,action] of Object.entries(controls)){
    const expected=stock.cabin1995Tape&&tag.startsWith('tray')?'media':'console';
    groups.set(tag,'all|cabin.'+expected+'|inside');
    if (tag==='release')continue;
    const data=meta.poses[tag];
    if(data?.action!==action ||!vector(data.pivotMM)||!vector(data.offsetMM)||
        !Number.isFinite(data.angleDeg)||Math.abs(data.angleDeg)>180||
        data.angleDeg===0&&data.offsetMM.every(v=>v===0))
      throw Error('Invalid inspection pose for '+tag+'.');
  }
  const tags=new Set();
  for(const {storageControl:tag,group} of rows){
    if (!groups.has(tag) || groups.get(tag)!==group)throw Error('Unexpected floor-console control.');
    tags.add(tag);
  }
  if (tags.size!==groups.size)throw Error('Incomplete floor-console controls.');
  if(decoded){
    for(const [tag,group] of groups){
      const found=decoded.get(group)?.children.filter(m=>m.userData.storageControl===tag).length;
      if (!found || found!==rows.filter(entry=>entry.storageControl===tag).length)
        throw Error('Missing floor-console geometry for '+tag+'.');
    }
  }
}

export function applyStorage(meshes,cfg,meta){
  if(cfg.consolePose!=null&&!storageChoices(cfg).includes(cfg.consolePose))
    throw Error('Unavailable console inspection.');
  for(const mesh of meshes){
    const tag=mesh.userData.storageControl;
    const pose=meta.poses[tag];
    if(!pose)continue;
    const chosen=pose.action===cfg.consolePose ? pose.action : null;
    poseCabinPart(mesh.geometry,chosen,{
      pivotMM:pose.pivotMM,offsetMM:pose.offsetMM,axis:[1,0,0],angle:pose.angleDeg*Math.PI/180,
    });
  }
}
