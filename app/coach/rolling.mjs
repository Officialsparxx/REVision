import {clamp,ellipse,mix,rounded,sides,turns} from './surfaces.mjs';

// A size code gives an unloaded, nominal diameter. It cannot give a loaded
// radius, real section width on a particular rim or installed hub-face offset.
export function tireSize(code) {
 const match=/^(\d{3})\/(\d{2})R(\d{2})$/.exec(code);
 if(!match)throw Error('Expected a metric tire designation such as 225/60R16.');
 const [section,aspect,inches]=match.slice(1).map(Number);
 if(section<125||section>425||aspect<20||aspect>90||inches<10||inches>28)throw Error('Implausible tire designation.');
 const sidewall=section*aspect/100,bead=inches*25.4;
 return {code,section,sidewall,bead,diameter:bead+2*sidewall,radius:bead/2+sidewall};
}

export function wheelLocations(d,f,r){
 return [d.frontTrack,d.rearTrack].flatMap((track,i)=>sides.map(s=>({
    s, index:i, center:[s*track/2,f+i*d.wheelbase,r],
    group:(i?'rear':'front')+(s===1?'Left':'Right')
 })));
}

import {makeBrake} from './brakes.mjs';
export {braking} from './brakes.mjs';

export function rolling(kit,frame,options) {
 const {tire,axes}=frame;
 const {radius:R,bead,section}=tire;
 const half=section*.5,lip=bead*.5+9;
 const {spokes,twist=0,split=false,pcd,cover=false}=options;
 for(const axis of axes){
   const {s,index,center:[x,y,z],group}=axis;
   const mat=id=>kit.shape(group,id);
   const pos=(shift,rad,a)=>[x+s*shift,y+rad*Math.cos(a),z+rad*Math.sin(a)];
   function lathe(name,curve,n=60){
     mat(name).grid(n,curve.length-1,(a,b,i,j)=>pos(...curve[j],a*Math.PI*2),true,s<0);
   }
   function disk(name,shift,rad,n=44){
     mat(name).fill(turns(n,a=>pos(shift,rad,a)),[x+s*shift,y,z]);
   }
   const face=half*.77;
   const shoulder=[[.85*half,R-18],[.74*half,R-4.4],[.62*half,R-.9],[.52*half,R-.2],[0,R]];
   const side=[[face-7,lip-13],[face+3,lip+4],[.91*half,lip+18],[.993*half,lip+.43*(R-lip)],
     [half,lip+.56*(R-lip)],[.974*half,R-37],[.925*half,R-25],...shoulder];
   const inner=side.slice(0,-1).reverse().map(([a,r])=>[-a,r]);
   if(options.whitewall){
     // Replace a strip of the sidewall. Adding a raised sleeve to the
     // outer face displaces the bounding-box center away from the track.
     const sample=t=>side[3].map((v,j)=>mix(v,side[4][j],t));
     const band=[sample(.11),sample(.84)];
     lathe('rubber',[...side.slice(0,4),band[0]],72);
     lathe('lit',band,72);
     lathe('rubber',[band[1],...side.slice(4),...inner],72);
   }else lathe('rubber',[...side,...inner],72);
   for(const f of [-.52,-.183,.183,.52]){
     const dx=half*f;
     lathe('shadow',[[dx-2.9,R+.1],[dx+2.9,R+.1]],60);
   }
   // Leave the central tread exposed between the circumferential channels.
   // Thin shoulder sipes are visual only. None change the nominal support radius.
   for(let i=0;i<54;i++){
     for(const sign of sides){
       const a=(i+sign*.18)*Math.PI*2/54;
       mat('liner').grid(1,3,(u,v)=>pos(sign*mix(half*.53,half*.85,v),
          R+.08-17.9*v**2.9,a+sign*v*.045+.007*u));
     }
   }
   lathe('shadow',[[half*.97,lip+20],[half*.99,lip+23]],64);
   lathe('satin',[[-face,lip-12],[-face+12,lip-21],[face-8,lip-21],[face+1,lip-13]],64);
   lathe('alloy',[[face-3,lip-2],[face+1,lip+1],[face+4,lip+1],[face+6,lip-4],[face+5,lip-9],
                   [face-8,lip-14],[face-18,lip-18]],72);
   lathe('bright',[[face+5,lip-3],[face+6.1,lip-4],[face+5.8,lip-6]],72);
   disk('shadow',-face+2,lip-14);
   const known=options.brakes?.[index?'rear':'front'];
   if(known)makeBrake(kit,index?'rearBrakes':'frontBrakes',frame,axis,options);
   else{
     const r=clamp((index?.68:.74)*lip,104,166);
     disk('brake',face-51,r);
     lathe('brake',[[face-65,r],[face-51,r]]);
     lathe('satin',[[face-50.5,.91*r],[face-50.5,.925*r]]);
     mat('satin').ellipsoid([x+s*(face-33),y+(index?1:-1)*r*.92,z+15],[23,33,68],14,8);
   }
   if(options.eDisc){
     // Machined convex face with a ring of short ventilation slots.
     const deck=face-3,span=2*Math.PI/spokes;
     const ring=ellipse(0,0,lip-9,lip-9,120);
     const slots=turns(spokes,t=>rounded([[-.43,.77],[.43,.77],[.419,.906],[-.419,.906]],.162,5)
       .map(([a,r])=>[r*lip*Math.cos(t+a*span),r*lip*Math.sin(t+a*span)]));
     const bolts=turns(5,t=>ellipse(pcd*.5*Math.cos(t),pcd*.5*Math.sin(t),17,17,18));
     mat('alloy').plane(ring,[...slots,...bolts],(a,b)=>[x+s*deck,y+a,z+b],s<0);
     for(const hole of [...slots,...bolts]){
        const wall=hole.map(([a,b])=>[x+s*deck,y+a,z+b]);
        mat('satin').join(wall,wall.map(([a,b,c])=>[a-s*17,b,c]));
     }
     lathe('bright',[[deck,lip*.779],[deck+6,lip*.751],[deck+13,lip*.519],[deck+14,lip*.424],[deck+9,lip*.397],[deck,lip*.389]],90);
     lathe('polish',[[deck-1,lip*.939],[deck+1,lip*.934],[deck+2,lip*.911]],90);
     for(const angle of turns(5,t=>t)){
        const corner=turns(6,a=>[pcd*.5*Math.cos(angle)+11*Math.sin(a),pcd*.5*Math.sin(angle)+11*Math.cos(a)]);
        mat('satin').solid(...[-16,-2].map(h=>corner.map(([a,b])=>[x+s*(deck+h),y+a,z+b])));
     }
     disk('satin',deck+1,23);disk('bright',deck+2,20);
     continue;
   }
   if(options.reatta){
     const late=spokes===7;
     const deck=face+2;
     const rad=lip*.906;
     const path=(theta,coords)=>coords.map(([du,dv])=>{
       const u=du*lip,v=dv*lip;
       return [Math.cos(theta)*v-Math.sin(theta)*u,Math.sin(theta)*v+Math.cos(theta)*u];
     });
     const ring=ellipse(0,0,rad,rad,88);
     const holes=turns(spokes,a=>path(a,late?
       ellipse(0,.694,.222,.135,32):rounded([[-.24,.766],[0,.834],[.24,.766],[.115,.453],[-.11,.453]],.28,5)));
     mat('alloy').plane(ring,holes,(u,v)=>[x+s*deck,y+u,z+v],s<0);
     lathe('bright',[[deck,rad],[deck+2,lip*.92],[deck,lip*.975]],72);
     for(const h of holes){
        const rim=h.map(([u,v])=>[x+s*deck,y+u,z+v]);
        mat('satin').join(rim,rim.map(([x,y,z])=>[x-s*17,y,z]));
        mat('bright').tube(rim,2.9,true,6);
     }
     const cap=late?.417:.504;
     lathe('alloy',[[deck,lip*cap],[deck+7,lip*(cap-.023)],[deck+8,lip*.235]]);
     mat('satin').tube(turns(43,t=>pos(deck+2,lip*cap,t)),1.8,true,5);
     disk('satin',deck+9,lip*.226);
     disk('bright',deck+10,lip*.188);
     disk('black',deck+11,lip*.165);
     disk('amber',deck+12,lip*.122);
     if(!late)for(const t of turns(5,a=>a)){
        mat('bright').tube([pos(deck+1,lip*.515,t+.454),pos(deck+1,lip*.868,t+.359)],2,false,5);
     }
     continue;
   }
   if(options.tType){
     // The LeSabre T-Type has triangular windows and a dark round center.
     disk('shadow',face-19,lip-16);
     lathe('alloy',[[face+3,lip-9],[face+7,lip-17],[face+10,lip*.796],[face+11,lip*.402],[face+1,lip*.387]]);
     for(const angle of turns(5,t=>t)){
       const opening=rounded([[-.333,.56],[.333,.56],[.24,.72],[0,.834],[-.24,.72]],.194);
       const path=opening.map(([dq,u])=>pos(face+13,lip*u,angle+dq));
       mat('shadow').fill(path,pos(face+13,.692*lip,angle));
       mat('bright').tube(path,2,true,6);
     }
     disk('black',face+13,lip*.475);
     lathe('polish',[[face+9,lip*.484],[face+13,lip*.469]]);
     for(const t of turns(5,t=>t))mat('bright').ellipsoid(pos(face+14,pcd/2,t),[3,5,5],8,4);
     continue;
   }
   if(options.aero){
     // Period Pontiac 16-inch directional wheel face. Five covered blades,
     // triple relief slots and a plain center cap. Interior clearances unknown.
     const finish=options.colorKeyed?'paint':'alloy';
     disk('shadow',face-26,lip-18);
     const span=2*Math.PI/5;
     for(let k=0;k<5;k++){
       const a=span*k;
       const blade=(u,v,add=0)=>{
         const rad=mix(.395*lip,lip-12,u);
         const twist=.44*u-.22;
         return pos(face+2-13*u+7*Math.sin(Math.PI*v)+add,rad,
              a+twist+(v-.5)*span*(.99-.31*u**.61));
       };
       mat(finish).grid(16,12,(u,v)=>blade(u,v));
       for(const edge of [0,1]){
         mat('satin').grid(17,1,(u,v)=>blade(u,edge,-16*v));
       }
       for(let j=0;j<3;j++){
         const v=.29+.148*j;
         mat('satin').grid(14,3,(a,b)=>blade(mix(.17+.10*j,.937,a),v+(b-.5)*.054*Math.sin(Math.PI*a)**.45,1.2));
       }
     }
     disk(finish,face+10,lip*.456);
     lathe(finish,[[face-22,lip*.467],[face+7,lip*.467],[face+11,lip*.45]]);
     mat('satin').tube(turns(48,t=>pos(face+11,lip*.444,t)),2,true,6);
     continue;
   }
   if(options.wire){
     disk('shadow',face-37,lip-14);
     lathe('polish',[[face-7,lip-22],[face+7,lip-17],[face+8,lip-12],[face-1,lip-8]],72);
     for(const ring of [lip-37,lip-44,96]){
       lathe('polish',[[face-11,ring-4],[face-3,ring],[face-11,ring+4]],72);
     }
     for(let k=0;k<34;k++){
       for(const sign of sides){
          const angle=k*Math.PI*2/34;
          const points=[pos(face-4,lip-17,angle+.047*sign),pos(face+1,114,angle+.204*sign),pos(face-7,75,angle+.344*sign)];
          mat('bright').tube(points,2.45,false,5);
          mat('alloy').tube([pos(face-17,lip-23,angle-.094*sign),pos(face-21,93,angle+.333*sign)],2.2,false,5);
       }
     }
     disk('alloy',face-6,82);
     lathe('polish',[[face-8,87],[face+1,78],[face+4,61],[face+6,51]]);
     disk('bright',face+3,54);disk('black',face+5,34);disk('brake',face+6,27);
     disk('alloy',face+7,12);
     continue;
   }
   if(cover){
     disk('alloy',face-12,lip-15);
     lathe('bright',[[face-9,lip-18],[face-12,lip-13]]);
   }
   const count=spokes*(split?2:1);
   const color=options.chrome?'polish':'alloy';
   const base=pcd*.5+21;
   for(let j=0;j<count;j++){
     const phase=Math.PI/2+j*Math.PI*2/count+(split&&j%2?.22:0);
     const spacing=Math.PI*2/count;
     if(cover){
       const v=ellipse(0,lip*.75,.23*lip*spacing,lip*.145,18).map(([dx,r])=>pos(face-10,r,phase+spacing*.5+dx/r));
       mat('shadow').fill(v);
     }
     function sectionAt(t,back,w){
       const r=mix(base-16,lip-14,t);
       const theta=phase+twist*(t-.5)+w*.5*spacing*(mix(spokes===3?.41:.58,spokes===3?.185:.235,t)+.10*Math.cos(t*2*Math.PI));
       const q=mix(face-9,face-3,t)+Math.sin(t*Math.PI)*9;
       return pos(q-back-3*w*w,r,theta);
     }
     const blade=mat(color);
     blade.grid(5,6,(u,v)=>sectionAt(v,0,2*u-1));
     blade.grid(2,6,(u,v)=>sectionAt(v,15,2*u-1),false,true);
     for(const s of sides)blade.grid(1,6,(u,v)=>sectionAt(v,15*u,s));
   }
   disk(color,face-10,base);
   lathe(color,[[face-34,base-5],[face-12,base+1],[face-9.5,base]]);
   if(options.fullCap){
      disk('alloy',face+2,97);
      lathe('polish',[[face-7,102],[face+2,96],[face+7,75],[face+8,43]],56);
      disk('bright',face+7,46);disk('brake',face+9,26);disk('bright',face+10,13);continue;
   }
   const cap=spokes===3?31:35;
   disk('satin',face-8,cap+1);
   disk('alloy',face-5,cap-2);
   lathe('polish',[[face-11,cap],[face-5,cap-1]],32);
   disk('black',face-4,cap*.65,24);
   if(options.make==='Pontiac'){
     const mark=rounded([[0,-15],[9,9],[0,7],[-9,9]],.04);
     mat('red').fill(mark.map(([dy,dz])=>[x+s*(face-3),y+dy,z+dz]));
   }else{
     mat('bright').tube(turns(24,a=>pos(face-2,cap*.42,a)),1.5,true,5);
   }
   for(let i=0;i<5;i++){
     const a=Math.PI/2+Math.PI*2*i/5,cy=y+pcd/2*Math.cos(a),cz=z+pcd/2*Math.sin(a);
     const ring=(n,r,dx)=>turns(n,t=>[x+s*(face+dx),cy+Math.cos(t)*r,cz+Math.sin(t)*r]);
     mat('shadow').fill(ring(18,14.6,-7.3));
     mat('polish').solid(ring(6,19/Math.sqrt(3),-6.9),ring(6,19/Math.sqrt(3),2.5));
     mat('alloy').fill(ring(6,9.8,2.8));
   }
 }
}
