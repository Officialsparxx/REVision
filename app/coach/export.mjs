import {Scene, BufferGeometry, BufferAttribute, Vector3, Matrix4} from 'three';
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js';
import {renderDimensions} from '../vehicles.mjs';
import {buildExterior,parts} from './build.mjs';
import {braking} from './rolling.mjs';
import {plateSource} from './plate.mjs';
import {paintStudy} from './view.mjs';
import {exportRating,placeholderAccuracy} from '../accuracy.mjs';

// A collapsed row at the end of a tapered patch may leave a zero-area face
// and unreferenced points. Keep separate vertices at intentional creases.
function triangles(geo){
 const pos=geo.getAttribute('position'),index=geo.index.array;
 const remap=new Uint32Array(pos.count);
 const points=[],indices=[];
 const p=new Vector3(),u=new Vector3(),v=new Vector3();
 function vertex(old){
   if(!remap[old]){
     points.push(pos.getX(old),pos.getY(old),pos.getZ(old));
     remap[old]=points.length/3;
   }
   return remap[old]-1;
 }
 for(let i=0;i<index.length;i+=3){
   const a=index[i],b=index[i+1],c=index[i+2];
   p.fromBufferAttribute(pos,a);
   u.fromBufferAttribute(pos,b).sub(p);
   v.fromBufferAttribute(pos,c).sub(p);
   if(u.cross(v).lengthSq()<1e-12)continue;
   indices.push(vertex(a),vertex(b),vertex(c));
 }
 if(!points.length)return null;
 const next=new BufferGeometry();
 next.setAttribute('position',new BufferAttribute(new Float32Array(points),3));
 next.setIndex(indices);
 next.computeVertexNormals();
 const normals=next.getAttribute('normal');
 for(let i=0;i<normals.count;i++){
   p.fromBufferAttribute(normals,i);
   if(p.lengthSq()<1e-12)normals.setXYZ(i,0,0,1);
 }
 // No viewer offset or scaling remains on the objects. Blender's Y-up glTF
 // conversion will recover +X left, +Y rearward, +Z up in metres.
 const toGltf=new Matrix4().set(.001,0,0,0, 0,0,.001,0, 0,-.001,0,0, 0,0,0,1);
 return next.applyMatrix4(toGltf);
}

export function studyName(car,variant,option,cfg){
 const extras=[];
 if(option.spec.softTop){
    if(cfg?.hidden.has('softTop'))extras.push(cfg.hidden.has('sideGlass')?'open':'top-down');
    else if(cfg?.hidden.has('sideGlass'))extras.push('glass-down');
 }
 if(option.spec.popups&&option.features.raised)extras.push('raised-lamps');
 return [car.year,car.make,car.model,variant.trim,option.body,...extras,'placeholder'].join(' ').replace(/[^a-z0-9]+/gi,'-');
}

export async function exportStudy(car,variant,option,ref,cfg,sources={}) {
 if(car.record||!car.variants.includes(variant)||variant.exterior?.bodies?.[option.body]!==option.id||
    !option.sources.includes(ref))throw Error('Select a built-in exterior and one of its own references.');
 const dims=renderDimensions(ref);
 const {root,groups,palette,frame,dispose}=buildExterior(option,dims);
 try{
   paintStudy(palette,cfg.paint);
   const scene=new Scene();
   const name=studyName(car,variant,option,cfg);
   scene.name=root.name=name;
   const present=[];
   for(const [key,group] of groups){
     group.visible=!cfg.hidden.has(key);
     if(!group.visible)continue;
     for(const mesh of [...group.children]){
       const src=mesh.geometry;
       const target=triangles(src);
       if(target)mesh.geometry=target;
       else group.remove(mesh);
       src.dispose();
     }
     if(!group.children.length)continue;
     group.name=parts[key][0];
     group.userData={layer:key,geometry:'placeholder'};
     const axis=frame.axes.find(a=>a.group===key);
     if(axis){
       group.userData.nominalCenterMM=[axis.center[0],0,frame.front-axis.center[1]];
       group.userData.datum='glTF axes, X left, Y up, Z forward. Loaded tire radius and offset unknown.';
     }
     present.push(key);
   }
   if(!present.length)throw Error('Turn on at least one layer before exporting.');
   const gear={};
   for(const axle of ['front','rear']){
     const data=option.wheel.brakes?.[axle],brake=braking(data,axle);
     if(!brake)continue;
     const key=axle+(brake.drum?'DrumBore':'Rotor');
     gear[key+'MM']=brake.diameter;
     if(brake.thickness)gear[key+'ThicknessMM']=brake.thickness;
     gear[key+'Source']=sources[brake.source]?.[1]||brake.source;
     if(brake.part)gear[key+'Part']=brake.part;
     for(const field of ['maximumThickness','outside','inside','centerBore','height','depth','boltCircle','boltDiameter']){
        if(brake[field])gear[key+field[0].toUpperCase()+field.slice(1)+'MM']=brake[field];
     }
     if(brake.holes)gear[key+'HoleCount']=brake.holes;
     if(data.label)gear[key+'Selection']=data.label;
     if(data.note)gear[key+'Note']=data.note;
   }
   root.userData={
      assessment:exportRating(placeholderAccuracy),
      ...gear,
      ...(present.includes('plate')?{plateSource:plateSource[1],plateReference:'TxDMV passenger template. Estimated placement and support. No bracket fit claim.'}:{}),
      ...(present.includes('frontHolder')?{frontHolder:'Generic placeholder holder with nominal blank. Bracket and location estimated.',frontBlankSource:plateSource[1]}:{}),
      ...(option.spec.popups?{headlamps:option.features.raised?'raised':'closed'}:{}),
      ...(option.spec.softTop?{softTop:cfg.hidden.has('softTop')?'hidden':'up',doorGlass:cfg.hidden.has('sideGlass')?'hidden':'up',heightReference:'Top raised'}:{}),
      application:[car.year,car.make,car.model,variant.trim,option.body].join(' '),
      quality:'placeholder',scope:'Placeholder exterior. Open surfaces for design study only. No mounting or clearance claim.',
      source:ref.source,
      reference:ref.label,
      referenceUrl:sources[ref.source]?.[1]||'',
      shapeReferences:option.spec.refs.map(k=>sources[k]?.[1]||k).join(' | '),
      profile:option.id,
      tire:option.wheel.code,
      brakePlacement:'Hub offset and mounting locations are provisional. Hole patterns only appear where a component pitch circle is supplied.',
      brakeEvidence:option.wheel.brakeNote||'',
      basis:option.spec.basis,
      stations:option.measurement?.series||'Approximate',
      origin:'Front axle midpoint, at nominal unloaded wheel center height',
      unit:'metre',
      wheelbaseMM:dims.wheelbase,
      lengthMM:dims.length,widthMM:dims.width,heightMM:dims.height,
      frontTrackStudyMM:dims.frontTrack,rearTrackStudyMM:dims.rearTrack,
      trackEvidence:'See provisionalTrack for missing primary values. Effective offsets and hub faces are unverified.',
      frontOverhangEstimateMM:frame.front,
      provisionalTrack:Object.keys(ref.illustration?.values||{}).join(', '),
      layers:present.join(', ')
   };
   scene.add(root);
   return await new GLTFExporter().parseAsync(scene,{binary:true,onlyVisible:true});
 }finally{dispose()}
}
