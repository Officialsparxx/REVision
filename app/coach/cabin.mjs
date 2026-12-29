import {clamp,mix,step,sides,offset,ellipse,rect} from './surfaces.mjs';

import {mirrorMount} from './sightlines.mjs';

// Window bands are bounded by the beltline and roof, with independent
// fore/aft rake at the posts. The coupe is not a sedan with a seam removed.
export function greenhouse(kit,f){
 const {spec,dz,mm,roof,roofOutside,cabins,top,shoulder,cabinSide}=f;
 const shape=kit.shape;
 const paint=shape('cabin','paint'),rubber=shape('glass','seal'),panes=shape('glass','glass');
 const convertible=!!spec.softTop;
 const fabric=convertible?shape('softTop','rubber'):paint;
 const edgeSeal=convertible?shape('softTop','seal'):rubber;
 const movable=convertible?shape('sideGlass','glass'):panes;
 const sash=convertible?shape('sideGlass','seal'):rubber;
 const bright=shape('glass',spec.chrome?'bright':'black');
 function topStrip(ya,yb){
   fabric.grid(40,26,(u,v)=>roof(u*2-1,mix(ya,yb,v)));
 }
 const [a,b,c,d]=cabins;
 topStrip(b,c);
 if(convertible){
    // The fixed windshield header, belt trim and tonneau stay attached
    // when the two removable groups are hidden.
    const arch=step(44,t=>roof(2*t-1,b));
    paint.tube(arch,13);
    rubber.tube(arch.map(p=>offset(p,0,4,-16)),9);
    for(const t of [.28,.76]){
        const y=mix(b,c,t);
        edgeSeal.tube(step(40,t=>offset(roof(2*t-1,y),0,0,1)),2.2);
    }
    for(const sign of sides)edgeSeal.tube(step(32,t=>offset(roof(sign*.855,mix(b,c,t)),0,0,1.2)),2.3);
 }
 const line=(y,q)=>offset(roof(q,y),0,0,1.6);
 for(const i of [0,1]){
   const {shadowLine}=f;
   const soft=i&&convertible;
   const [loEdge,hiEdge]=soft?(spec.rearGlassEdge??[.708,.693]):(spec.glassEdge??[.889,.946]);
   const border=soft?edgeSeal:rubber;
   const lower=soft?.133:shadowLine,upper=soft?.86:.955;
   const middle=soft?shape('softTop','glass'):panes;
   const edge=v=>mix(loEdge,hiEdge,v)-.06*Math.abs(v-.57)**6;
   const point=(q,t)=>f.glassPoint(i,q,t);
   function glass(u,t){
     const q=mix(-edge(t),edge(t),u);
     return point(q,t);
   }
   for(const sign of sides){
     const upright=soft?fabric:paint;
     upright.grid(soft?14:6,30,(u,v)=>point(sign*mix(edge(v),1,u),v),false,(sign===1)===!!i);
     border.tube(step(43,v=>offset(glass(sign<0?0:1,v),0,0,1.8)),soft?4:8.1);
     if(!soft)bright.tube(step(43,v=>offset(point(sign*(edge(v)+.012),v),0,0,2)),3.2);
   }
   for(const [lo,hi,mat] of [[0,lower,soft?fabric:border],[lower,upper,middle],[upper,1,soft?fabric:border]]){
     mat.grid(42,20,(u,v)=>glass(u,mix(lo,hi,v)),false,!!i);
   }
   for(const v of [lower,upper])border.tube(step(44,u=>offset(glass(u,v),0,0,1)),3.7);
   if(i){
      const defrost=shape(soft?'softTop':'glass','satin');
      for(let j=0;j<11;j++){
         const v=soft?.19+j*.06:.125+j*.075;
         defrost.tube(step(27,u=>offset(glass(.012+.976*u,v),0,0,.8)),.78);
      }
   }else{
      const wipers=shape('glass','seal');
      for(const side of sides){
       const p=side<0?.245:.66;
       const wiper=step(24,t=>offset(glass(p+.36*(t-.43),.1+.046*t),0,-4,5));
       wipers.tube(wiper,6);
       wipers.tube([offset(glass(p-.126,.016),0,-7,7),offset(wiper[12],0,-4,7)],5);
      }
   }
 }
 for(const s of sides){
   const {windows,sideGlass}=f;
   const sidePoint=(y,v,margin=0)=>cabinSide(s,y,sideGlass(y,v),margin);
   // On wraparound quarter glass, curve the lower edge up into the C-post.
   // Both the opening and its surround use the identical beltline height.
   // Painted borders meet the roof and the tops of the doors.
   for(const high of [false,true]){
     const edgeSkin=high&&convertible?fabric:paint;
     const first=high&&convertible?b:a;
     if(high&&convertible)paint.grid(30,3,(u,v)=>{
       const y=mix(a,b,u);return cabinSide(s,y,mix(roofOutside(y).topZ,sidePoint(y,1)[2],v));
     },false,s===1);
     edgeSkin.grid(100,3,(u,v)=>{
       const y=mix(first,d,u),ztop=roofOutside(y).topZ;
       const z=mix(high?ztop:shoulder(y),sidePoint(y,high?1:0)[2],v);
       return cabinSide(s,y,z);
     },false,(s===1)===high);
   }
   // A, B and C posts fill the space between adjacent window surfaces.
   for(let j=0;j<=windows.length;j++){
     const bound=j===0||j===windows.length;
     const post=j===windows.length?fabric:bound?paint:shape('glass',spec.postFinish||'black');
     post.grid(10,18,(u,v)=>{
       const begin=j===0?a:windows[j-1].to(v),end=j===windows.length?d:windows[j].from(v);
       return sidePoint(mix(begin,end,u),v,0);
     },false,s<0);
   }
   if(spec.sailLite){
     const [base,header,end,corner]=spec.sailLite;
     const panel=(u,t)=>sidePoint(mm(mix(mix(base,header,t),mix(end,corner,t),u)),.12+.84*t,4);
     panes.grid(21,18,panel,false,s<0);
     for(const edge of [0,1]){
       rubber.tube(step(24,t=>panel(edge,t)),6.5);
       rubber.tube(step(22,u=>panel(u,edge)),5.5);
     }
   }
   if(spec.postHandle){
      const z=f.belt(mm(spec.postHandle))+139;
      const map=([x,h],lift=13)=>cabinSide(s,mm(spec.postHandle)+x+h*.109,z+h,lift);
      const outline=rect(0,0,24,115,.165).map(p=>map(p));
      shape('trim','seal').fill(outline);
      shape('trim','black').tube(outline,4,true);
      shape('trim','alloy').tube([map([9,-88],18),map([9,95],18)],5.4);
   }
   for(const [i,{from,to}] of windows.entries()){
      function screen(u,v,lift=0){
        return sidePoint(mix(from(v),to(v),u),v,lift);
      }
      const splitAt=v=>!i&&spec.vent?clamp((mm(mix(...spec.vent,v))-from(v))/(to(v)-from(v)),.02,.94):0;
      if(!i&&spec.vent){
        panes.grid(14,15,(u,v)=>screen(u*splitAt(v),v),false,s<0);
        rubber.tube(step(20,v=>screen(splitAt(v),v,2)),8.2);
        rubber.tube(step(17,u=>screen(u*splitAt(1),1,2)),6);
      }
      movable.grid(36,15,(u,v)=>screen(mix(splitAt(v),1,u),v),false,s<0);
      for(const v of [0,1]){
        const seal=v?sash:rubber;
        seal.tube(step(40,t=>screen(t,v,1.2)),8);
        if(!v||!convertible)bright.tube(step(40,t=>offset(screen(t,v,6),0,0,v?4:-5)),spec.chrome?5:2.4);
      }
      for(const u of [0,1]){
        const outside=(!i&&!u)||(i===windows.length-1&&u);
        const path=step(15,t=>screen(u,t,2));
        const seal=u?sash:rubber;
        seal.tube(path,outside?8.5:6.5);
        if(outside&&spec.chrome)bright.tube(step(18,t=>screen(u,t,10)),4.1);
      }
      if(i===windows.length-1&&spec.division){
        sash.tube(step(12,t=>screen(spec.division,t,2.8)),7.4);
      }
      if(i===0){
        const mt=shape('mirrors',spec.blackMirrors?'black':'paint'),ms=shape('mirrors','seal');
        const {y:swing,seat,center:v0}=mirrorMount(f,s);
        ms.solid([seat,offset(seat,0,130,0),sidePoint(swing+113,.56,1)],
          [offset(seat,s*11),offset(seat,s*13,130),offset(sidePoint(swing+113,.56),s*11)]);
        ms.tube([offset(seat,s*3,58,16),offset(v0,-82*s,14,-40),offset(v0,-51*s,0,-24)],24);
        const loop=(depth,scale)=>ellipse(0,0,105*scale,60*scale,32).map(([x,z])=>offset(v0,s*x,depth-.16*x,z+.085*x));
        const aa=loop(-89,.18),bb=loop(-63,.69),cc=loop(-6,1),ee=loop(37,.987);
        mt.fill(aa);mt.join(aa,bb);mt.join(bb,cc);mt.join(cc,ee);ms.fill(ee);
        ms.tube(ee,4,true);
        shape('mirrors','polish').fill(loop(40,.89));
      }
   }
   paint.tube(step(84,t=>line(mix(a,convertible?b:d,t),s)),6.9);
   if(convertible){
     edgeSeal.tube(step(50,t=>line(mix(b,d,t),s)),5.1);
     rubber.tube(step(43,t=>sidePoint(mix(a,d,t),0,3)),8);
   }
 }
 const inside=shape('interior','cabin'),seat=shape('interior','seat');
 const z0=dz(700);
 const sideSupport=f.w*.79;
 inside.solid(rect(0,(a+d)/2,sideSupport,(d-a)/2,.12).map(([x,y])=>[x,y,z0-235]),
    rect(0,(a+d)/2,sideSupport,(d-a)/2,.12).map(([x,y])=>[x,y,z0]));
 inside.ellipsoid([0,a+190,dz(830)],[sideSupport+20,274,93],34,12);
 if(convertible){
   const y0=mm(spec.tonneau??(spec.windows.at(-1)[1]+5));
   const cover=(u,v)=>{
      const y=mix(y0,d,v),z=shoulder(y),q=2*u-1;
      return [q*f.edge(y,z),y,z+5+Math.sin(Math.PI*v)*(1-q*q)*15];
   };
   paint.grid(38,15,cover);
   rubber.tube(step(32,t=>cover(t,0)),9);
   paint.grid(24,2,(u,v)=>offset(cover(u,0),0,0,-v*256));
   paint.ellipsoid([0,d-19,top(d)+21],[142,69,27],22,8);
 }else inside.ellipsoid([0,d-125,dz(848)],[sideSupport+16,238,62],38,9);
 for(const s of sides){
    const x=s*f.w*.421,y=mm(spec.seat||505);
    seat.ellipsoid([x,y,dz(835)],[238,104,294],23,15);
    seat.ellipsoid([x,y+35,dz(1154)],[142,78,85],21,10);
    if(convertible){
      inside.ellipsoid([s*f.w*.81,(a+d)/2,dz(572)],[94,(d-a)*.505,244],24,16);
      seat.ellipsoid([x,y-157,dz(676)],[248,224,65],22,11);
    }
    if(spec.twoSeat)continue;
    seat.ellipsoid([x,d-417,dz(892)],[258,109,210],21,12);
    seat.ellipsoid([x,d-396,dz(1094)],[128,70,60],19,10);
 }
 const ring=ellipse(0,0,173,166).map(([x,z])=>[x+f.w*.415,a+424-z*.23,z+dz(875)]);
 inside.tube(ring,18,true,9);
 inside.ellipsoid([f.w*.415,a+424,dz(875)],[103,59,79]);
 for(const s of sides)inside.tube([[f.w*.415,a+419,dz(870)],[f.w*.415+s*159,a+421,dz(895)]],19);
 const rearLamp=shape('glass','red');
 const lightY=convertible?d+39:d-125;
 const lightZ=convertible?top(d)+20:top(d-125)-48;
 rearLamp.tube([[-120,lightY,lightZ],[120,lightY,lightZ]],10);
}
