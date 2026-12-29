import {mix,clamp,sides,step,offset,ellipse,rect,curve3,along} from './surfaces.mjs';

export function panels(kit,f,features={}){
 const {spec,mm,dz,limits,sill,side,shoulder,openings,archZ,face,lid}=f;
 const part=kit.shape;
 const cladding=spec.cladding;
 const finish=features.cladding||'paint';
 function accent(y,cap){
   if(!cladding)return 0;
   const side=dz(mix(cladding[0],cladding[1],clamp((y-f.front)/(f.rear-f.front))));
   if(cap===undefined)return side;
   const inset=clamp(1-Math.abs(y-limits[cap])/151);
   return mix(side,dz(cladding[2+cap]),inset*inset*(3-2*inset));
 }
 // Carry the ribbed strip round each corner with the same cross-section
 // and endpoint normal on both surfaces. Only the center of the nose dips.
 const finishStrip=features.keyed||features.update&&features.limited?'paint':'black';
 function molding(group,count,point,reverse){
   for(const [lo,hi,mat] of [[-1,-.68,'polish'],[-.68,-.34,'brake'],[-.34,.67,finishStrip],[.67,1,'polish']]){
      part(group,mat).grid(count,4,(u,v)=>point(u,mix(lo,hi,v)),false,reverse);
   }
   for(const h of [-.31,.192,.638]){
      part(group,h<0?'satin':'polish').tube(step(count,t=>point(t,h,1.2)),h<0?3.1:1.9);
   }
 }
 const [a,b]=openings;
 const slots=[[limits[0],a.u-a.r],[a.u+a.r,b.u-b.r],[b.u+b.r,limits[1]]];
 const names=['nose','body','tail'];
 function cutEdge(k,y,z,delta=0){return side(k,y,z,delta)}
 for(const s of sides){
   // Split at the precise endpoints of both wheel arches. Sampling by angle
   // keeps a vertical return at each end without distorting nearby stations.
   for(const [i,hole]  of openings.entries()){
     const arc=u=>Math.sign(u)*Math.abs(u)**(2/hole.n);
     const yAt=t=>hole.u-hole.r*arc(Math.cos(Math.PI*t));
     const outer=(y,z,margin=0)=>cutEdge(s,y,z,margin);
     const lip=t=>outer(yAt(t),archZ(hole,yAt(t)),1);
     part('body','paint').grid(54,10,(u,v)=>{
       const y=yAt(u);
       return side(s,y,mix(archZ(hole,y),shoulder(y),v));
     },false,s<0);
     const corners=[hole.u-hole.r,hole.u+hole.r];
     const rim=[outer(corners[0],sill(corners[0])),...step(54,lip),outer(corners[1],sill(corners[1]))];
     const inner=rim.map(p=>offset(p,-s*15));
     const deep=rim.map(p=>offset(p,-s*325));
     // Leave the open bottom between the front and rear edges of the arch.
     const bridge=(material,a,b)=>material.grid(a.length-1,1,(_,v,k)=>v?b[k]:a[k]);
     bridge(part('body','paint'),rim,inner);
     bridge(part('liner','shadow'),inner,deep);
     part('liner','shadow').fill(deep,[s*(f.w-320),hole.u,f.radius]);
     part('body',spec.archChrome?'polish':'paint').tube(rim,spec.archChrome?6:3,false,6);
     if(spec.wheelBead){
       const bead=step(49,t=>{
         const a=t*Math.PI;
         return side(s,hole.u-(hole.r+13)*arc(Math.cos(a)),hole.center+(hole.v+13)*arc(Math.sin(a)),1.5);
       });
       part('body',spec.wheelBead).tube(bead,3);
     }
     // Both sides use the exact same hard points. This is an opening study only.
     if(i===0&&spec.fenderMark){
       const y=hole.u+hole.r+57,z=dz(spec.fenderMark);
       part('trim','polish').tube([side(s,y-17,z,2),side(s,y+17,z,2)],4);
     }
   }
   for(const [index,[u0,u1]] of slots.entries()){
     const group=names[index];
     const front=index===0;
     const zLine=dz(spec.bumperLine[front?0:1]);
     for(const high of index===1?[false]:[false,true]){
       part(high?'body':group,'paint').grid(index===1?58:22,index===1?47:26,(u,v)=>{
         const y=mix(u0,u1,u);
         const z=index===1?mix(sill(y),shoulder(y),v):high?mix(zLine,shoulder(y),v):mix(sill(y),zLine,v);
         return side(s,y,z);
       },false,s<0);
     }
     part(group,'liner').grid(24,1,(u,v)=>{
       const y=mix(u0,u1,u);
       return offset(side(s,y,sill(y)),s*mix(0,-320,v),0,30*v);
     });
     if(cladding){
       const hem=(u,v)=>{
         const y=mix(u0,u1,u);
         const z=mix(sill(y),accent(y,index===1?undefined:index/2),v);
         return side(s,y,z,2.35);
       };
       part(group,finish).grid(49,15,hem,false,s<0);
       part(group,spec.strip||'polish').tube(step(49,t=>hem(t,1)),4);
     }
     if(spec.rockerHeight && index===1){
       const hem=(u,v)=>{
         const y=mix(u0,u1,u);
         return side(s,y,mix(sill(y),dz(spec.rockerHeight),v),3.5);
       };
       part(group,'liner').grid(53,6,hem,false,s<0);
       part('trim','polish').tube(step(54,u=>hem(u,1)),2.2);
     }
     const [a0,a1]=spec.bandEnds||[.016,.983];
     const begin=mix(u0,u1,a0),end=mix(u0,u1,a1);
     if(index===1){
       const rail=step(45,u=>{const y=mix(begin,end,u);return side(s,y,sill(y)+14,cladding?4:1)});
       part('trim',spec.sillTrim||(cladding?finish:'paint')).tube(rail,10);
     }
     if(spec.molding){
       const [hf,hr,wide]=spec.molding;
       const height=(u,t,stand=0)=>{
         const y=mix(u0,u1,u);
         const z=dz(mix(hf,hr,clamp((y-limits[0])/(limits[1]-limits[0])))+t*wide);
         return side(s,y,z,stand+3+7*(1-t*t));
       };
       molding(group,40,height,s<0);
       if(index===2){
         part('tail','red').tube(step(18,u=>height(.24+u*.46,.24,3)),10.7);
       }
     }
     if(features.ribs){
       const {line:levels,bands,space,strip,vents,depth=10}=features.ribs;
       const z0=levels[index],z1=levels[index+1];
       const flank=(u,h,stand=0)=>{
          const y=mix(u0,u1,u);
          return side(s,y,dz(mix(z0,z1,u)+h),stand);
       };
       function spear(group,material,h,half,relief,margin){
          const path=(u,t)=>{
             const k=clamp(Math.min(index===0?1:u,index===2?1:1-u)*12);
             const fade=Math.sqrt(1-(1-k)**2);
             return flank(mix(index===0?0:margin,index===2?1:1-margin,u),h+t*half*fade,
                2+relief*(1-.76*t*t)*fade);
          };
          part(group,material).grid(58,7,(u,v)=>path(u,v*2-1),false,s<0);
          part(group,'stripe').tube(step(62,u=>path(u,-.88)),1.1);
       }
       if(strip)spear(group,strip,0,11,6,.021);
       for(let n=0;n<bands;n++)spear(group,'paint',-(strip?n+1:n)*space,space*.45,depth,.024);
       if(index===2){
          part('tail','ruby').tube(step(25,t=>flank(.108+.49*t,0,10)),10.8);
       }
       if(vents&&index===1){
         for(let n=0;n<vents;n++){
           const p=rect(.026,-n*space,.018,7,.19);
           part('trim','shadow').fill(p.map(([u,h])=>flank(u,h,depth+4)));
         }
       }
       if(features.skirt){
          const cover=part(group,'paint');
          const skirt=(u,v)=>{
             const y=mix(u0,u1,u);
             const d=clamp(Math.min(index===0?1:u,index===2?1:1-u)*16);
             const drop=spec.skirtDrop??0;
              return side(s,y,sill(y)+v*67-drop*d*(1-v),d*(4+12*Math.sin(v*Math.PI)));
          };
          cover.grid(40,11,skirt,false,s<0);
       }
     }
     if(spec.sideBand&&index===1){
       const [h0,h1,thick,width]=spec.sideBand;
       const material=spec.bandFinish||'paint';
       const path=(u,v,base)=>{
         const y=mix(begin,end,u),p=clamp(Math.min(u,1-u)*22);
         const z=dz(mix(h0,h1,u))+v*width*(.12+.88*Math.sqrt(p));
         return side(s,y,z,base+(2+thick*Math.cos(v*1.45))*p);
       };
       part('trim',material).grid(52,7,(u,v)=>path(u,2*v-1,0));
       part('trim','seal').tube(step(52,u=>path(u,-1,-1)),1.7);
       if(spec.bandChrome)part('trim','polish').tube(step(52,u=>path(u,.32,1.8)),spec.bandLip??2.7);
     }
     if(spec.sideRidge){
       const [lo,hi,span,rise]=spec.sideRidge;
       const rib=(u,t)=>{
          const y=mix(u0,u1,u),r=clamp((y-u0)/(u1-u0)*10)*clamp((u1-y)/(u1-u0)*10);
          const z=mix(dz(lo),dz(hi),clamp((y-a.u)/(b.u-a.u)))+t*span;
          return side(s,y,z,r*(.9+rise*Math.sin((t+1)*Math.PI/2)));
       };
       part(group,cladding?finish:'paint').grid(41,9,(u,v)=>rib(u,2*v-1));
       part(group,'stripe').tube(step(41,t=>rib(t,-.54)),1.55);
     }
     if(index!==1){
       const y0=front?u0:u1,y1=front?u1:u0;
       const z0=dz(spec.bumperLine[front?0:1]);
       const endAt=front?a:b;
       const z1=z0-6;
       const seam=step(28,u=>{
         const z=mix(z0,z1,u);
         const hit=endAt.u+(front?-1:1)*endAt.r*Math.max(0,1-clamp((z1-endAt.center)/endAt.v)**endAt.n)**(1/endAt.n);
         const y=mix(y0,z1>endAt.center?hit:y1,u);
         return side(s,y,z,1.6);
       });
       part('body','seal').tube(seam,2.35);
       if(spec.wrapBars){
         for(const z of spec.wrapBars[front?0:1]){
          const path=step(29,t=>{
             const u=mix(y0,y1,t);
             return side(s,u,dz(z+8*t),(.75+6*Math.sqrt(clamp(1-t**5))));
          });
          part(group,'paint').tube(path,6.1);
          part(group,'stripe').tube(path.map(p=>offset(p,0,0,-7)),1.6);
         }
       }
     }
   }
   const doorCut=(points)=>{
     const ps=points.map(([q,z])=>[0,mm(q),dz(z)]);
     return curve3(ps,95).map(([,y,z])=>{
       const rise=spec.sideBand?dz(mix(spec.sideBand[0],spec.sideBand[1],clamp((y-a.u-a.r)/(b.u-b.r-a.u-a.r)))):0;
       const ridge=rise?Math.max(0,Math.cos(clamp(Math.abs(z-rise)/spec.sideBand[3])*1.56))*spec.sideBand[2]:0;
       return side(s,y,Math.min(z,shoulder(y)),(cladding&&z<=accent(y)+3?4.1:2.2)+ridge);
     });
   };
   for(const path of spec.doors){
     let segment=[];
     for(const p of doorCut(path)){
       const removed=openings.some(h=>Math.abs(p[1]-h.u)<h.r&&p[2]<archZ(h,p[1]));
       if(!removed)segment.push(p);
       else if(segment.length){part('trim','seal').tube(segment,2.8);segment=[]}
     }
     if(segment.length)part('trim','seal').tube(segment,2.8);
   }
   for(const [pos,height] of spec.handles){
     const y=mm(pos),z=dz(height);
     const path=(ys,zs,delta)=>side(s,y+ys,z+zs,delta);
     if(spec.squareHandles){
       const rim=rect(0,0,69,26,.13).map(([a,b])=>path(a,b,4));
       part('trim','seal').fill(rim);
       part('trim',spec.handleFinish||'polish').tube(rim,3,true);
       part('trim',spec.handleFinish||'bright').fill(rect(0,7,64,14,.12).map(([a,b])=>path(a,b,9)));
       if(spec.doorLock){
          part('trim','black').ellipsoid(path(55,-66,1),[5,15,15],18,9);
          part('trim','polish').ellipsoid(path(55,-66,5),[4,11,11],18,9);
       }
       if(spec.handleFinish==='paint'){
         part('trim','paint').fill(rect(0,-14,64,8,.12).map(([a,b])=>path(a,b,8)));
         part('trim','satin').ellipsoid(path(51,-10,10),[3,7,7],10,6);
       }
       continue;
     }
     if(spec.slimHandles){
        const bent=step(13,u=>path(mix(-96,90,u),4+7*(u-.5)**2,8+14*Math.sin(Math.PI*u)));
        part('trim','seal').fill(ellipse(26,0,59,25,28).map(([a,b])=>path(a,b,3)));
        part('trim',spec.handleFinish||'polish').tube(bent,11.5,false,8);
        part('trim','black').ellipsoid(path(92,-37,5),[6,12,12],12,6);continue;
     }
     const surround=ellipse(0,0,91,29,36).map(([a,b])=>path(a,b,2.85));
     part('trim','seal').fill(surround,path(0,0,5));
     part('trim',spec.bandChrome?'bright':'paint').tube(surround,3,true);
     part('trim',spec.handleFinish||'paint').ellipsoid(path(0,7,9),[12,85,13],24,8);
     part('trim','polish').ellipsoid(path(61,2,18),[3.8,7,7],12,6);
   }
   if(s===(spec.fuel[2]||1)){
     const [u,z]=spec.fuel;
     const path=(spec.roundFuel?ellipse(0,0,78,78):rect(0,0,78,72,.42)).map(([a,b])=>side(s,mm(u)+a,dz(z)+b,1.8));
     part('trim','seal').tube(path,2.45,true);
   }
 }
 for(const i of [0,1]){
    const name=i?'tail':'nose',cap=i?'deck':'hood';
    const s=i?1:-1;
    const seam=dz(spec.bumperLine[i]);
    const detailed=spec.pockets?.[i]?.length>0;
    const blend=q=>clamp((seam-f.faceSill(i,q))/(f.faceZ(i,q)-f.faceSill(i,q)),.1,.98);
    for(const high of [false,true]){
      part(high?'body':name,'paint').grid(detailed?158:102,detailed?(high?21:30):(high?11:19),(u,v)=>{
        const q=Math.sin(Math.PI*(u-.5)),t=blend(q);
        return face(i,q,high?mix(t,1,v):t*v);
      },false,!!i);
    }
    part(name,'seal').tube(step(100,t=>{const q=2*t-1;return face(i,q,blend(q),1.1)}),2);
    part(name,'liner').grid(72,1,(u,v)=>{
      const q=2*u-1,p=face(i,q,0);
      return [p[0]*(1-.11*v),mix(p[1],limits[i]-s*150,v),p[2]+v*18];
    });
    if(cladding){
       const lip=(u,v)=>{
          const q=Math.sin(Math.PI*(u-.5));
          const z=mix(f.faceSill(i,q)+1,dz(cladding[2+i]),v);
          return face(i,q,(z-f.faceSill(i,q))/(f.faceZ(i,q)-f.faceSill(i,q)),2.5);
       };
       part(name,finish).grid(102,18,lip,false,!!i);
       part(name,spec.strip||'polish').tube(step(100,t=>lip(t,1)),3.85);
    }
    if(spec.molding){
       const [center,r,drop]=spec.moldingFace[i];
       const strip=(u,t,stand=0)=>{
          const q=Math.sin(Math.PI*(u-.5)),k=Math.abs(q);
          const dip=clamp((k-.47)/.145);
          const base=center-drop*(1-dip*dip*(3-2*dip));
          const blend=clamp((k-.78)/.22)**2;
          const z=mix(base+r*t,spec.molding[i]+spec.molding[2]*t,blend);
          const p=f.detail(i,q,z);
          const depth=stand+3+7*(1-t*t);
          return offset(p,q*depth,s*depth*Math.sqrt(1-q*q));
       };
       molding(name,108,strip,!!i);
    }
    const shoulderT=i?spec.deckSides:spec.hoodSides;
    const boundary=t=>mix(shoulderT[0],shoulderT[1],t);
    part(cap,'paint').grid(76,32,(u,v)=>lid(i,(2*u-1)*boundary(v),v),false,!!i);
    for(const k of sides){
      part('body','paint').grid(16,32,(u,v)=>lid(i,k*mix(boundary(v),1,u),v),false,(k===1)===!!i);
      part('trim','seal').tube(step(39,v=>offset(lid(i,k*boundary(v),v),0,0,1.3)),2.7);
    }
    part(cap,'seal').tube(step(60,t=>offset(lid(i,(t*2-1)*boundary(0),0),0,-s*.9,1)),2.55);
    part('trim','seal').tube(step(64,t=>offset(lid(i,t*2-1,1),0,0,1.65)),2.75);
    if(i&&spec.spoiler){
      const [y0,y1,z,half]=spec.spoiler;
      const halfSpan=f.w*half;
      const foil=(q,t)=>{
         const shape=1-.03*Math.cos(2*Math.PI*t)-.03*Math.abs(2*t-1);
         const x=halfSpan*q*shape;
         const y=mm(mix(y0,y1,t))-q*q*(36+72*t);
         const peak=dz(z)+8*t+7*Math.sin(Math.PI*t)-13*q*q;
         const outer=f.top(y)-9;
         const turn=clamp((Math.abs(q)-.67)/.33);
         const height=mix(peak,outer+8*t,turn*turn*(3-2*turn));
         return [x,y,height];
      };
      const skirt=(q,t)=>offset(foil(q,t),0,0,-(10+23*Math.sin(t*Math.PI)+15*t*(1-t)));
      const skin=part('spoiler','paint');
      for(const fn of [foil,skirt])skin.grid(36,8,(u,v)=>fn(2*u-1,v),false,fn===skirt);
      for(const edge of [0,1]){
        skin.grid(36,1,(u,v)=>along(foil(2*u-1,edge),skirt(2*u-1,edge),v));
        const q=2*edge-1;
        skin.grid(9,1,(u,v)=>along(foil(q,u),skirt(q,u),v));
        // Taper the low outer supports into the painted lip.
        const buttress=(v,u)=>{
          const c=q*mix(.63,.98,u),p=skirt(c,mix(.09,.93,v));
          return offset(p,0,0,4);
        };
        const stand=(v,u)=>{const p=buttress(v,u);return [p[0],p[1],f.top(p[1])-29]};
        for(const k of [0,1]){
           skin.grid(10,2,(u,v)=>along(stand(u,k),buttress(u,k),v));
           skin.grid(10,2,(u,v)=>along(stand(k,u),buttress(k,u),v));
        }
      }
    }
 }
 const under=part('liner','liner');
 const floor=(u,v)=>[u*(f.w-338),mix(a.u-468,b.u+442,v),Math.min(sill(f.front),sill(f.rear))+16];
 const bounds=[[-1,0],[1,0],[1,1],[-1,1]].map(([u,v])=>floor(u,v));
 under.solid(bounds,bounds.map(p=>offset(p,0,0,85)));
}
