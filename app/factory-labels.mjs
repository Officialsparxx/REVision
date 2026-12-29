// SPID and tire placards describe a particular build. Never promote a label to a
// VIN match, a default component or a transmission tag for a whole model year.
const distinct=values=>[...new Set(values.filter(Boolean))];

export function labelRows(fleet,observation){
  const rows=observation.codes.map(code=>{
    const entry=fleet.labelCodes[code];
    if(!entry)throw Error('Unknown factory code in observation.');
    return {code,...entry};
  });
  if(observation.main)rows.push({kind:'Tire placard',value:observation.main});
  if(observation.spare)rows.push({kind:'Spare placard',value:observation.spare});
  return rows;
}

export function compareLabel(fleet,observation,v,opt){
  const body=opt?.body||v.body;
  const same=observation.trim===v.trim&&body===observation.body;
  const wheel=opt?.wheel||v.exterior?.wheel;
  const units=(v.units||[]).map(k=>fleet.units[k]);
  const ratio=distinct(units.map(u=>u.effective?.toFixed(2)));
  const selected={
    'Engine':v.engine,
    'Transmission':v.transmission,
    'Final drive':ratio.join(' / '),
    'Tire code':wheel?.code,
    'Tire placard':wheel?.code,
  };
  const rows=labelRows(fleet,observation).map(entry=>{
     const value=selected[entry.kind];
     return {...entry,selected:value||null,
       differs:!!value&&value!==entry.value,
       ambiguous:entry.kind==='Final drive'&&ratio.length>1};
  });
  return {same,rows,body};
}

export const galleryLabel=obs=>(obs.gallery.length===1?'Photo ':'Photos ')+obs.gallery.join(' & ');

// Interpret a short list of complete option codes only. Do not split a VIN,
// long identifier or unknown word into fragments or retain user input.
export function lookupCodes(text,fleet){
  const codes=distinct(text.slice(0,300).toUpperCase().split(/[\s,;|/]+/).filter(token=>/^[A-Z0-9]{3}$/.test(token)));
  return codes.map(code=>{
     if(!Object.hasOwn(fleet.labelCodes,code))return {code};
     const examples=fleet.cars.flatMap(car=>(car.factoryLabels||[])
       .filter(obs=>obs.codes.includes(code))
       .map(obs=>[car.year,car.model,obs.trim,obs.body].join(' ')));
     return {code,...fleet.labelCodes[code],examples};
  });
}
