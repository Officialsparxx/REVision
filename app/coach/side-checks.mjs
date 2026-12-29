import {renderDimensions} from '../vehicles.mjs';
import {exteriorOptions,studyFrame} from './build.mjs';
import {cameraFit,CameraFitError} from './camera.mjs';
import {keys,sightlines} from './sightlines.mjs';

export const roles={
  tuning:'Used for shaping',
  'cross-check':'Additional view',
  holdout:'Held out of shaping',
};

export function referenceCase({fleet,profiles},record){
 const {make,model,year,trim,body,table,unit,profile}=record;
 const car=fleet.cars.find(c=>c.make===make&&c.model===model&&c.year===year);
 const variant=car?.variants.find(v=>v.trim===trim);
 if(!variant)throw Error('Missing application for '+record.photo);
 const option=exteriorOptions(car,variant,profiles).find(o=>o.body===body&&o.id===profile);
 const matches=option?.sources.filter(s=>s.source===table&&s.unit===unit);
 if(matches?.length!==1)throw Error('Ambiguous dimension source for '+record.photo);
 const ref=matches[0];
 return {car,variant,option,ref,index:option.sources.indexOf(ref)};
}
export function median(values){
 const sorted=values.slice().sort((a,b)=>a-b);
 if(sorted.length===0)throw Error('Missing measurements.');
 const m=Math.floor(sorted.length/2);
 return sorted.length%2?sorted[m]:(sorted[m-1]+sorted[m])/2;
}

export function evaluatePhoto(opt,ref,record){
 const {frame,transform,margins}=studyFrame(opt,renderDimensions(ref));
 const {points,width,height,yaw,pitch,hfov}=record;
 const fit=cameraFit(frame,{points,width,height,yaw,pitch,hfov});
 const anchors=Object.fromEntries(Object.entries(sightlines(frame,fit.side)).map(([k,p])=>[k,transform.point(p)]));
 const dx=points[1][0]-points[0][0],dy=points[1][1]-points[0][1];
 const span=Math.hypot(dx,dy);
 const rows=Object.entries(record.marks).map(([key,xy])=>{
    if(!keys[key]||!anchors[key])throw Error('Unknown landmark '+key);
    const predicted=fit.project(anchors[key]);
    // Report signed residuals along the image chord, scaled to its length.
    // A horizontal error in an image cannot establish an error in millimetres.
    const u=predicted[0]-xy[0],v=predicted[1]-xy[1];
    return {key,expected:xy,predicted,along:(dx*u+dy*v)/span,normal:(dx*v-dy*u)/span};
 });
 return {rows,span,fit,frame,transform,margins,anchors};
}

// The perturbations vary one assumption at a time, holding the two hub
// centers fixed in the image. No probability distribution is implied.
export const trials=[['hfov',10],['yaw',3],['pitch',3]];
export function compareSide({option,ref},record){
 const result=evaluatePhoto(option,ref,record);
 const {span,frame,rows}=result;
 const [[x,y],[u,v]]=record.points;
 const {anchors}=result;
 const variants=[];
 for(const [key,n] of trials)for(const sign of [-1,1]){
   const value=record[key]+sign*n;
   if(key==='hfov'&&value<4)continue;
   try{
      const trial=cameraFit(frame,{...record,[key]:value});
      const diff=rows.map(row=>{
        const [m,k]=trial.project(anchors[row.key]);
        const [a,b]=row.predicted;
        return ((m-a)*(u-x)+(k-b)*(v-y))/span;
      });
      variants.push({key,value,diff});
   }catch(err){
     // Extreme camera angles can put the camera inside the body.
     if(!(err instanceof CameraFitError))throw err;
   }
 }
 const values=rows.map((r,i)=>({
    ...r,percent:r.along*100/span,
    sensitivity:variants.length?Math.max(...variants.map(t=>Math.abs(t.diff[i])))*100/span:null,
 }));
 return {...result,rows:values,variants,median:median(values.map(r=>Math.abs(r.percent)))};
}

export function alignPreset(record,width,height){
 const scale=width/record.width;
 if(!(Number.isFinite(scale)&&scale>0&&Number.isFinite(height)&&Math.abs(height-scale*record.height)<Math.max(1.5,height*.002)))return null;
 return record.points.map(([x,y])=>[x*scale,y*height/record.height]);
}
