import {curve3,along,clamp} from './surfaces.mjs';

export const keys={
 mirror:'Mirror housing', frontDoor:'Door leading edge', post:'Center pillar at belt',
 frontPull:'Front handle', rearPull:'Rear handle', rearDoor:'Door trailing edge',
 quarter:'Rear glass tip', fuel:'Fuel door',
};

export function mirrorMount(frame,side){
 const y=frame.mm(frame.spec.mirror);
 const seat=frame.cabinSide(side,y,frame.sideGlass(y,0),2);
 const center=[side*(frame.w+39),y+38,seat[2]+(frame.spec.mirrorRise??64)];
 return {seat,center,y};
}
// Station marks follow the visible surface. They are styling landmarks,
// independent of the click positions used to align the two wheel centers.
export function sightlines(frame,side){
 const {spec,windows,sideGlass,cabinSide,mm,dz}=frame;
 const anchors={mirror:mirrorMount(frame,side).center};
 const place=([p,z],relief=5)=>frame.side(side,mm(p),dz(z),relief);
 for(const [i,pos] of spec.handles.entries())anchors[i?'rearPull':'frontPull']=place(pos);
 if(spec.fuel?.[2]===side)anchors.fuel=place(spec.fuel);
 if(spec.doors.length){
   const path=curve3(spec.doors[0].map(([p,h])=>[0,mm(p),dz(h)]),95);
   const at=(height,reverse)=>{
      const run=reverse?path.slice().reverse():path;
      for(let i=1;i<run.length;i++){
         const a=run[i-1],b=run[i],h=height*frame.h;
         if((a[2]-h)*(b[2]-h)>0||b[2]===a[2])continue;
         const [,y]=along(a,b,clamp((h-a[2])/(b[2]-a[2])));
         return frame.side(side,y,h,3);
      }
   };
   anchors.frontDoor=at(.46,false);
   anchors.rearDoor=at(.57,true);
 }
 if(windows.length>1){
   const y=(windows[0].to(0)+windows[1].from(0))/2;
   anchors.post=cabinSide(side,y,sideGlass(y,0),3);
 }
 const window=windows.at(-1);
 if(window){
   let y=-Infinity,t=0;
   for(let i=0;i<=200;i++)if(window.to(i/200)>y){t=i/200;y=window.to(t);}
   anchors.quarter=cabinSide(side,y,sideGlass(y,t),3);
 }
 return anchors;
}
