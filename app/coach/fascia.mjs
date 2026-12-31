import {along,clamp,ellipse,mix,offset,rect,rounded,samplePath,sides,step} from './surfaces.mjs';

import {placePlate,frontHolder} from './plate.mjs';

// Project trim onto the same curved fascia as the painted skin. Contours are
// described in face half-widths and master heights. Stand-offs are illustrative.
function onFace(kit,f,i,group) {
 const map=(p,d=0)=>f.detail(i,p[0],p[1],d);
 const part=m=>kit.shape(group,m);
 const line=(m,points,r=2,depth=4,closed=false)=>{
    part(m).tube(samplePath(points,points.length<9?3:1,closed).map(p=>map(p,depth)),r,closed,6);
 };
 function scale(points,t,center){
   return points.map(p=>along(center,p,t));
 }
 function centerOf(points){
   return [0,1].map(k=>points.reduce((a,p)=>a+p[k],0)/points.length);
 }
 function panel(m,loop,depth=4,crown=0){
   const points=loop.flatMap((p,j)=>{
       const q=loop[(j+1)%loop.length];
       const n=Math.max(1,Math.ceil(Math.hypot((q[0]-p[0])*f.w,p[1]-q[1])/35));
       return Array.from({length:n},(_,k)=>along(p,q,k/n));
    });
   const center=centerOf(loop);
   const rows=Math.max(3,Math.ceil(Math.max(...loop.map(p=>Math.abs(p[0]-center[0])))*32));
   const pt=(k,t)=>map(along(center,points[k],t),depth+crown*(1-t*t));
   const surf=part(m);
   surf.fill(points.map((_,k)=>pt(k,1/rows)),map(center,depth+crown));
   surf.grid(points.length,rows-1,(u,v,k)=>pt(k,mix(1/rows,1,v)),true,!!i);
 }
 function lip(m,loop,r=3,d=5){line(m,loop,r,d,true)}
 function trim(m,loop,d=5){
   panel(m,loop,d);lip('seal',loop,3.3,d);
 }
 // Clip grille ribs to convex openings. Re-sample each span so it follows the
 // changing bumper angle at the outside rather than passing behind the skin.
 function ribs(m,loop,axis,spacing,r,depth,skew=0){
   const coord=p=>p[axis]+skew*p[1-axis];
   const range=loop.map(coord),lo=Math.min(...range),hi=Math.max(...range);
   for(let x=lo+spacing;x<hi-1e-6;x+=spacing){
     const cut=[];
     loop.forEach((p,j)=>{
       const q=loop[(j+1)%loop.length],a=coord(p),b=coord(q);
       if((a<=x&&x<b)||(b<=x&&x<a))cut.push(along(p,q,(x-a)/(b-a)));
     });
     if(cut.length===2)line(m,step(4,t=>along(cut[0],cut[1],t)),r,depth);
   }
 }
 function inlet(loop,pattern='mesh',surround='paint',size=6,depth=4){
    panel('shadow',loop,depth);
    const inner=scale(loop,.925,centerOf(loop));
    if(pattern==='mesh'){
      ribs('satin',inner,0,.026,1.9,depth+1.6,.001);
      ribs('satin',inner,0,.026,1.9,depth+1.6,-.001);
    }
    if(pattern==='flutes')ribs('polish',inner,0,.018,3,depth+3);
    if(pattern==='bar')ribs('satin',inner,1,23,2.6,depth+2);
    if(pattern==='cells'){
      ribs('satin',inner,0,.026,2,depth+2);
      ribs('satin',inner,1,19,2,depth+2);
    }
    lip('seal',loop,size+2,depth+3);lip(surround,loop,size,depth+6);
 }
 function projector(x,z,rx,rz,d=12){
    const loop=ellipse(x,z,rx,rz,24);
    panel('brake',loop,d,3.8);
    lip('bright',loop,3,d+2);
    panel('reflector',ellipse(x,z,rx*.84,rz*.83,24),d+4,3);
    panel('lit',ellipse(x,z,rx*.27,rz*.31,20),d+8,2);
 }
 function lamp(loop,optics,amber,flutes=false){
   panel('reflector',loop,6,3.8);lip('seal',loop,6.6,7);lip('polish',loop,2.4,12);
   for(const p of optics)projector(...p);
   if(flutes)ribs('alloy',scale(loop,.95,centerOf(loop)),0,.013,1.25,14);
   if(amber){panel('amber',amber,18,3);lip('polish',amber,2.2,19)}
   panel('lens',loop,21,3.7);
 }
 function fog(x,z,rx,rz){
    const loop=ellipse(x,z,rx,rz);
    inlet(loop,'none','paint',5);
    projector(x,z,rx*.8,rz*.79);
    panel('lens',loop,20,3);
 }
 function arrow(z,h,d=9){
   const p=rounded([[0,z-h*.62],[-h/3100,z+h*.44],[0,z+h*.36],[h/3100,z+h*.44]],.065);
   panel('red',p,d,4);
   lip('polish',p,2.8,d+2);
   panel('bright',ellipse(0,z+h*.18,.005,4,12),d+6);
 }
 function plate(z,w=.203,h=92,depth=5){
   const ring=rect(0,z,w,h,.164);
   trim('satin',ring,depth);
   lip('paint',ring,7.2,depth+3.5);
   // A fixed-size template is added after the skin has been normalized.
   kit.afterEnvelope?.(transform=>placePlate(kit,f,z,depth,transform));
 }
 return {map,part,scale,panel,line,lip,trim,ribs,inlet,projector,lamp,fog,arrow,plate};
}

const mirror=(s,path,r=.22)=>rounded(path.map(([x,z])=>[s*x,z]),r);
const sweep=(s,x0,x1,z,rise=0)=>step(22,t=>[s*mix(x0,x1,t),z+rise*t]);
function outlets(kit,f,halfWidth,z,radius,paired=false,both=true,rectangular=false){
 const back=kit.shape('exhaust','shadow'),ring=kit.shape('exhaust','polish');
 const neck=kit.shape('exhaust','satin');
 for(const s of both?sides:[-1]){
   // Visible portion only. The short return rises into the underfloor
   // shadow and follows the outlet when the assembly is separated.
   const xc=f.w*halfWidth*s,stop=f.rear+401;
   const center=[xc,stop,Math.max(z+56,252)];
   for(const p of paired?sides:[0]){
     const q=halfWidth*s+p*(radius+6)/f.w;
     const x=f.w*q;
     const y=Math.min(f.l-20,f.face(1,q,.036)[1]+37);
     const oval=ellipse(0,0,radius,paired?radius:radius*.715,32);
     const edge=rectangular?rounded([[-radius,-38],[radius,-38],[radius,38],[-radius,38]],.376,7):oval;
     const end=edge.map(([dx,dz])=>[x+dx,y+dz*.19,z+dz]);
     const mid=end.map(p=>offset(p,0,-98,3));
     ring.join(end,mid);
     const throat=ellipse(0,0,26,26,32).map(([dx,dz])=>[x+.91*dx,y-166,z+14+dz]);
     neck.join(mid,throat);
     const curve=step(20,t=>{
       const k=t*t*(3-2*t);
       return [mix(x,xc,k),mix(y-166,stop,t),mix(z+14,center[2],Math.sqrt(t))];
     });
     neck.tube(curve,24.5,false,16);
     ring.tube(end,3.3,true);
     back.fill(end.map(p=>offset(p,0,-6)));
   }
 }
}
function gpEarly(kit,f,options){
 const front=onFace(kit,f,0,'frontLights'),nose=onFace(kit,f,0,'nose');
 const rear=onFace(kit,f,1,'rearLights'),tail=onFace(kit,f,1,'tail');
 const base=options.type==='se',low=options.earlySE;
 const grille=low?nose:front;
 for(const s of sides){
   const eye=mirror(s,[[.443,503],[.458,581],[.486,609],[.735,641],[.932,677],[.999,679],[.998,590],[.952,551],[.743,520],[.528,501]],.273);
   const signal=mirror(s,[[.932,659],[.998,671],[.995,591],[.973,573],[.946,574]],.19);
   front.lamp(eye,[[s*.589,563,.107,44],[s*.766,582,.068,43]],signal,true);
   front.line('brake',[[.836*s,651],[.842*s,540]],2.9,22);
   const port=low?mirror(s,[[.039,467],[.329,459],[.296,351],[.053,348]],.32):
     mirror(s,[[.042,595],[.366,598],[.341,515],[.249,482],[.044,480]],.291);
   grille.inlet(port,'mesh','paint',6.2);
   const strip=low?.354:.216;
   for(const z of [432,402]){
     nose.line('paint',sweep(s,strip,1,z,7),7.1,5.3);
     nose.line('seal',sweep(s,strip,1,z-8,7),1.55,5.6);
   }
   if(!low){
     nose.inlet(mirror(s,[[.021,169],[.016,251],[.286,247],[.622,253],[.682,192],[.349,170]],.219),'bar','paint',4.6,5);
     nose.line('satin',sweep(s,.016,.668,171,19),5,8);
   }
   const well=mirror(s,[[.74,254],[.756,338],[.862,363],[.928,341],[.923,272],[.884,202],[.812,194]],.393);
   nose.inlet(well,'none','paint',5);
   nose.projector(s*.838,286,.065,60,10);
   nose.panel('lens',ellipse(s*.838,286,.061,56),18,3);
   const lamp=mirror(s,[[.405,689],[.434,766],[.563,875],[.746,898],[.913,877],[.985,832],[.998,722],[.961,690],[.484,684]],.275);
   rear.trim('seal',lamp,5);
   const lens=mirror(s,[[.429,704],[.462,765],[.564,852],[.69,877],[.864,873],[.972,820],[.982,735],[.957,701]],.295);
   rear.lip('ruby',lens,4,13);
   rear.panel('red',lens,12,4.5);
   rear.ribs('ruby',lens,1,30,5.1,17);
   rear.panel('reflector',mirror(s,[[.515,790],[.581,845],[.618,841],[.591,764],[.513,761]],.15),20);
   for(const z of [513,484])tail.line('paint',sweep(s,.425,1,z,13),7,6.7);
   tail.line('seal',sweep(s,.421,1,473,12),1.9,6);
 }
 front.arrow(552,82,12);
 if(low)nose.inlet(rect(0,260,.625,45,.22),'bar','paint',4.4);
 else nose.panel('paint',rect(0,355,.197,79,.126),7,3);
 rear.panel('seal',ellipse(0,770,.021,17),9);
 rear.line('polish',sweep(1,-.176,.176,698),3.5,7);
 tail.plate(434,.216,101);
 tail.panel('liner',rounded([[-.771,234],[-.665,300],[.665,300],[.771,234],[.709,215],[-.709,215]],.21),6);
 outlets(kit,f,.573,206,72,false,!base);
}
function gpLate(kit,f,options){
 const front=onFace(kit,f,0,'frontLights'),nose=onFace(kit,f,0,'nose');
 const rear=onFace(kit,f,1,'rearLights'),tail=onFace(kit,f,1,'tail');
 for(const s of sides){
    const eye=mirror(s,[[.444,547],[.456,581],[.535,659],[.726,727],[.885,782],[.961,780],[.993,709],[.998,652],[.983,608],[.769,571],[.519,543]],.292);
    const side=mirror(s,[[.951,756],[.989,727],[.994,652],[.977,624],[.955,644]],.29);
    front.lamp(eye,[[s*.585,611,.096,46],[s*.792,660,.087,64]],side);
    front.line('brake',[[.676*s,705],[.704*s,563]],3.2,21);
    front.line('seal',sweep(s,.735,.931,732,48),5.1,16);
    front.inlet(mirror(s,[[.033,627],[.31,630],[.238,517],[.168,484],[.032,470]],.201),'mesh','paint',7.2);
    const bowl=mirror(s,[[.773,327],[.823,394],[.938,459],[.962,406],[.947,296],[.897,255],[.813,264]],.376);
    nose.inlet(bowl,'none','paint',5.7);
    nose.projector(s*.855,351,.069,57,12);
    nose.panel('lens',ellipse(s*.855,351,.071,59),20,3);
    nose.line('stripe',sweep(s,.415,.739,439,9),2.6,6);
    const mask=mirror(s,[[.639,731],[.704,859],[.796,1034],[.892,1039],[.967,986],[.999,907],[.997,757],[.913,741]],.224);
    rear.trim('ruby',mask,8);
    for(const [cx,z,rx,rz] of [[.862,922,.104,49],[.837,810,.146,53]]){
       const ring=ellipse(s*cx,z,rx,rz);
       rear.panel('red',ring,13,5);rear.lip('ruby',ring,3,15);
       rear.panel('ruby',ellipse(s*cx,z,rx*.93,rz*.78),19,4);
       rear.panel('red',ellipse(s*cx,z+2,rx*.66,rz*.62),23,3);
    }
    rear.panel('red',mirror(s,[[.743,861],[.75,874],[.98,882],[.973,862]],.21),17);
    rear.line('seal',[[.79*s,1041],[.695*s,847],[.577*s,656],[.517*s,603],[.46*s,597],[0,597]],2.9,4);
 }
 const opening=rounded([[-.783,229],[-.614,312],[0,294],[.614,312],[.783,229],[.393,205],[0,200],[-.393,205]],.208);
 nose.inlet(opening,'bar','paint',5.5);
 nose.panel('liner',rounded([[-.061,289],[.061,289],[.049,243],[0,221],[-.049,243]],.23),11,3);
 front.arrow(579,76,14);
 rear.panel('paint',rounded([[-.35,884],[.35,884],[.237,644],[-.237,644]],.21),5);
 rear.plate(762,.202,87,9);
 rear.trim('black',rect(0,896,.382,42,.46),12);
 rear.panel('brake',rect(0,895,.36,24,.46),17);
 for(const s of sides){
    rear.panel('reflector',rect(s*.173,894,.046,19,.34),20,1);
    rear.ribs('alloy',rect(s*.173,894,.045,18,.34),0,.008,1.4,22);
 }
 rear.panel('red',rect(0,1029,.152,14,.31),10);
 rear.panel('seal',ellipse(.408,678,.018,17),8);
 const valance=rounded([[-.944,325],[-.917,394],[-.687,406],[-.421,388],[0,373],[.421,388],[.687,406],[.917,394],[.944,325],[.858,294],[.632,293],[0,261],[-.632,293],[-.858,294]],.23);
 tail.panel('liner',valance,6.7);
 for(const s of options.dual?sides:[-1]){
    const recess=rect(s*.65,312,.138,45,.426);
    tail.panel('shadow',recess,9);tail.lip('liner',recess,3.2,12);
 }
 outlets(kit,f,.624,273,43,true,options.dual);
}
function triShield(face,x,z,scale=1,d=16){
 const badge=ellipse(x,z,.048*scale,42*scale,36);
 face.panel('black',badge,d,2);
 face.lip('polish',badge,3.6*scale,d+3);
 for(const s of [-1,0,1]){
   const dx=x+s*scale*.019,dy=z+s*scale*6;
   const p=rounded([[-.009,15],[.009,15],[.008,-4],[0,-16],[-.008,-4]].map(([u,v])=>[dx+u*scale,dy+v*scale]),.22);
   face.panel(['red','alloy','satin'][s+1],p,d+4,1);
   face.lip('polish',p,1.75*scale,d+5);
   face.line('bright',[[dx-.006*scale,dy+10*scale],[dx+.006*scale,dy-6*scale]],1.55*scale,d+6);
 }
}
function regalEarly(kit,f,options){
 const light=onFace(kit,f,0,'frontLights'),nose=onFace(kit,f,0,'nose');
 const rear=onFace(kit,f,1,'rearLights'),tail=onFace(kit,f,1,'tail');
 const coupe=!!f.spec.postHandle,gs=options.sport;
 const surround=gs?'paint':'bright';
 const old=options.first;
 const lip=coupe?686:700;
 light.inlet(rounded([[-.527,lip],[.527,lip],[.511,532],[-.511,532]],.133),old?'flutes':'bar',surround,7);
 if(!old)light.line(surround,[[0,538],[0,lip]],4,14);
 if(old)triShield(light,0,613,.8);
 else light.line('polish',[[.311,569],[.39,569]],3.3,16);
 for(const s of sides){
    const eye=mirror(s,[[.535,548],[.533,lip-9],[.93,lip-11],[.992,lip-36],[.996,548]],.138);
    const corner=mirror(s,[[.875,550],[.865,lip-15],[.971,lip-38],[.995,550]],.15);
    light.lamp(eye,[[s*.624,613,.07,49],[s*.783,612,.082,51]],coupe?corner:null,true);
    light.line('seal',[[.866*s,lip-18],[.88*s,547]],2.8,20);
    if(!coupe)light.line('bright',[[.556*s,581],[.966*s,581]],4,19);
    nose.trim(gs&&coupe?'lit':'amber',rect(s*.679,404,.127,43,.207),9);
    nose.line('polish',sweep(s,.216,.999,485,5),4,6);
    nose.line('seal',sweep(s,.235,.999,497,5),4.4,5);
    nose.line('seal',[[.232*s,308],[.232*s,516]],11,9);
    const mask=coupe?mirror(s,[[.202,679],[.202,847],[.981,843],[.99,672]],.123):
       mirror(s,[[.216,683],[.21,827],[.904,819],[.997,778],[.992,671]],.183);
    rear.trim('ruby',mask,7);
    const upper=coupe?mirror(s,[[.252,785],[.252,832],[.949,825],[.951,784]],.12):
      mirror(s,[[.266,759],[.266,815],[.916,801],[.984,756]],.175);
    rear.panel('red',upper,12,3);
    rear.panel('red',rect(.595*s,706,.344,coupe?22:16,.18),13,2);
    if(coupe)rear.panel('reflector',rect(s*.596,751,.342,16,.198),13,4);
    else tail.trim('reflector',rect(s*.632,432,.136,42,.18),13);
    tail.line('seal',[[.246*s,304],[.246*s,coupe?563:584]],12,8);
    tail.line('polish',sweep(s,.267,.998,coupe?543:563),4,10);
    tail.line('seal',sweep(s,.267,.998,coupe?531:551),6,8);
    const x=f.limits[0],z=f.dz(436);
    kit.shape('nose','amber').tube(step(11,t=>f.side(s,x+88+t*144,z,5)),10);
 }
 nose.inlet(rect(0,254,.481,34,.164),'bar','satin',3);
 rear.plate(760,.206,91,9);
 triShield(rear,0,882,.39,11);
 outlets(kit,f,.594,192,35,false,false);
}
function regalLate(kit,f,options){
 const front=onFace(kit,f,0,'frontLights'),nose=onFace(kit,f,0,'nose');
 const rear=onFace(kit,f,1,'rearLights'),tail=onFace(kit,f,1,'tail');
 const oval=rounded([[-.434,682],[-.264,702],[0,706],[.264,702],[.434,682],[.411,601],[.342,558],[0,544],[-.342,558],[-.411,601]],.269);
 front.inlet(oval,'bar',options.sport?'paint':'bright',9.5);
 const bar=options.sport?'brake':'polish';
 for(const [z,end] of [[586,.36],[624,.389],[661,.398]])front.line(bar,sweep(1,-end,end,z),4,11);
 front.line(bar,[[0,687],[0,559]],4,12);
 triShield(front,0,629,1.004,19);
 const lampBand=rounded([[-.973,865],[-.757,881],[0,884],[.757,881],[.973,865],[.997,753],[.945,705],[.599,678],[0,668],[-.599,678],[-.945,705],[-.997,753]],.184);
 rear.trim('ruby',lampBand,5);
 rear.panel('red',lampBand,9,6);
 for(const s of sides){
    const eye=mirror(s,[[.461,608],[.483,702],[.778,721],[.962,735],[.993,705],[.995,646],[.935,609],[.504,598]],.175);
    const corner=mirror(s,[[.477,616],[.491,677],[.523,691],[.543,682],[.538,612]],.26);
    const lower=mirror(s,[[.459,603],[.594,595],[.943,606],[.973,627],[.963,583],[.845,562],[.517,547],[.46,558]],.23);
    front.trim('seal',lower,8);
    front.panel('brake',front.scale(lower,.903,[.641*s,575]),11,3);
    for(const q of [.546,.922])front.panel('alloy',ellipse(s*q,q<.6?568:590,.024,15),14,2);
    front.lamp(eye,[[s*.64,657,.088,47],[s*.811,661,.079,45]],corner,true);
    front.line('polish',[[.537*s,700],[.544*s,606]],2.65,22);
    nose.line('paint',sweep(s,.379,.999,476,8),18,10);
    nose.line('stripe',sweep(s,.378,.999,456,9),2.4,10);
    if(options.sport){
      const fog=mirror(s,[[.526,274],[.542,347],[.842,348],[.827,298]],.227);
      nose.trim('brake',fog,7);
      nose.panel('reflector',fog,10,3);
      nose.lip('polish',fog,4,12);
      nose.ribs('alloy',fog,0,.018,1.3,15);
    }
    const lens=mirror(s,[[.24,695],[.262,848],[.715,853],[.965,837],[.981,778],[.938,722],[.703,707]],.179);
    rear.panel('ruby',lens,15,2);
    rear.panel('red',lens,17,6);
    rear.line('ruby',sweep(s,.254,.93,693,29),3.6,23);
    rear.line('ruby',sweep(s,.26,.94,864,-14),3.2,22);
    rear.line('seal',[[.762*s,958],[.725*s,883],[.676*s,756],[.624*s,684],[.622*s,651]],4.4,26);
    for(const z of [726,743,760,777,794])rear.line('lit',sweep(s,.278,.377,z,2),5.7,24);
    tail.line('paint',sweep(s,.299,.999,525,9),16,10);
    tail.line('stripe',sweep(s,.299,.999,501,8),2.6,8);
 }
 nose.inlet(rect(0,303,.494,43,.248),'bar','satin',5,7);
 tail.trim('shadow',rounded([[-.246,677],[.246,677],[.281,598],[-.281,598]],.233),9);
 rear.plate(736,.236,93,24);
 rear.panel('seal',ellipse(0,917,.026,24),7);
 triShield(rear,0,917,.361,13);
 outlets(kit,f,.608,186,31,options.sport,false);
}
function leSabreEarly(kit,f,options){
 const revised=!!options.update;
 const light=onFace(kit,f,0,'frontLights'),nose=onFace(kit,f,0,'nose');
 const rear=onFace(kit,f,1,'rearLights');
 const grille=rounded(revised?
   [[-.378,705],[-.252,736],[0,739],[.252,736],[.378,705],[.341,556],[.24,516],[-.24,516],[-.341,556]]:
   [[-.523,696],[-.388,711],[0,716],[.388,711],[.523,696],[.49,538],[.403,503],[-.403,503],[-.49,538]],.335);
 light.inlet(grille,'flutes','bright',8,8);
 triShield(light,0,revised?623:610,revised?1.18:1.26,22);
 for(const s of sides){
   const upper=revised?mirror(s,[[.391,578],[.403,708],[.701,745],[.892,738],[.983,691],[.998,589],[.906,565],[.464,561]],.31):
   mirror(s,[[.54,585],[.54,704],[.824,711],[.97,698],[.992,672],[.995,603],[.931,586]],.17);
   const optical=revised?[[s*.545,641,.101,57],[s*.772,654,.102,54]]:[[s*.622,644,.069,46],[s*.78,644,.082,45]];
   light.lamp(upper,optical,null,true);
   light.line('seal',[[s*.889,697],[s*.883,586]],3,22);
   const turn=mirror(s,revised?[[.615,321],[.733,386],[.99,388],[.966,322]]:
      [[.521,525],[.54,578],[.99,578],[.991,522]],.175);
   const g=revised?nose:light;
   g.trim('lit',turn,9);
   const amber=mirror(s,revised?[[.825,331],[.854,379],[.985,375],[.96,328]]:
       [[.924,528],[.922,572],[.987,572],[.987,525]],.145);
   if(!revised){
      g.panel('amber',mirror(s,[[.532,531],[.544,573],[.874,573],[.873,527]],.13),10.6,1.2);
      g.line('seal',[[.881*s,582],[.882*s,524]],3,15);
   }
   g.panel('amber',amber,15,2.8);
   g.ribs('alloy',turn,0,.017,1.35,12);
   if(!revised){
      const guard=rect(s*.278,411,.03,79,.253);
      nose.trim('rubber',guard,16);nose.lip('seal',guard,5.6,18);
      nose.line('satin',[[s*.278,347],[s*.278,473]],8.4,22);
   }
   if(revised){
     const lens=mirror(s,[[.209,674],[.267,851],[.797,861],[.945,835],[.996,734],[.959,664]],.258);
     rear.trim('ruby',lens,9);
     rear.panel('red',lens,12,3.7);
     for(const q of [.432,.624,.824]){
        rear.panel('ruby',rect(s*q,752,.09,58,.45),16,3);
        rear.panel('red',rect(s*q,752,.081,48,.34),19,2);
     }
     rear.line('seal',[[s*.708,850],[s*.738,680],[s*.733,573]],3.2,22);
     rear.line('bright',sweep(s,.221,.96,672,1),3.6,16);
     for(const z of [703,736,769,802]){
        rear.line('ruby',sweep(s,.255,.975,z),2.35,24);
        rear.line('reflector',sweep(s,.234,.353,z),10.6,24);
     }
     continue;
   }
   const lens=mirror(s,[[.193,629],[.194,794],[.658,791],[.903,783],[.968,759],[.99,706],[.987,636],[.875,626],[.372,626]],.193);
   rear.trim('seal',lens,8);
   rear.panel('ruby',lens,11,2.5);
   rear.panel('red',rect(s*.428,709,.233,69,.223),15,3.6);
   const end=mirror(s,[[.69,644],[.692,775],[.909,764],[.962,733],[.976,653],[.884,638]],.18);
   rear.panel('red',end,15,3);
   for(const q of [.419,.57,.812])rear.panel('ruby',rect(s*q,711,.063,33,.42),18,3.6);
   rear.line('seal',[[s*.678,798],[s*.676,683],[s*.678,518]],3.2,22);
   rear.line('black',[[s*.673,790],[s*.673,631]],8,22);
   rear.line('bright',sweep(s,.193,.976,615,3),3.7,15);
   rear.line('bright',sweep(s,0,.926,805,-6),5.1,14);
   for(const z of [677,708,739]){
      rear.line('ruby',sweep(s,.202,.658,z),3.4,22);
      rear.line('ruby',sweep(s,.703,.961,z),2,22);
      rear.panel('reflector',rect(s*.263,z,.064,12,.12),23,1.7);
      rear.ribs('alloy',rect(s*.263,z,.063,11,.12),0,.011,1.1,25);
   }
 }
 if(!revised){
   const opening=mirror(1,[[-.471,308],[.471,308],[.451,249],[.397,235],[-.397,235],[-.451,249]],.22);
   nose.inlet(opening,'none','paint',5.1,11);
   nose.line('satin',sweep(1,-.449,.449,278),2.3,14);
   nose.line('paint',sweep(1,-.565,.565,230),6.1,5);
 }
 rear.plate(revised?764:710,revised?.232:.189,revised?92:87,12);
 const lock=revised?616:561;
 rear.panel('black',ellipse(0,lock,.025,21),8);
 rear.panel('polish',ellipse(0,lock,.018,16),11,2);
 rear.line('seal',[[0,lock-8],[0,lock+8]],2,15);
}
function leSabreLate(kit,f,options){
 const nose=onFace(kit,f,0,'nose'),light=onFace(kit,f,0,'frontLights');
 const tail=onFace(kit,f,1,'tail'),rear=onFace(kit,f,1,'rearLights');
 const opening=rounded([[-.505,646],[-.462,701],[-.296,724],[0,731],[.296,724],[.462,701],[.505,646],[.497,584],[.413,540],[.224,522],[0,516],[-.224,522],[-.413,540],[-.497,584]],.398);
 light.inlet(opening,'flutes',options.celebration?'satin':'bright',9,9);
 triShield(light,0,625,1.15,24);
 const molding=options.celebration?'paint':'polish';
 const plate=rect(0,365,.192,95,.217);
 nose.trim('paint',plate,6);
 nose.lip('paint',plate,7,11);
 for(const s of sides){
   const lamp=mirror(s,[[.555,602],[.56,714],[.682,736],[.88,744],[.965,719],[.999,660],[.988,609],[.832,587],[.57,568]],.332);
   const turn=mirror(s,[[.872,602],[.893,716],[.981,672],[.996,613]],.238);
   light.lamp(lamp,[[s*.657,651,.083,56],[s*.796,665,.081,56]],turn,true);
   light.line('polish',sweep(s,.581,.968,579,16),4,16);
   const corner=mirror(s,[[.784,414],[.852,449],[.998,459],[.972,381],[.838,369]],.396);
   nose.trim('reflector',corner,9);
   nose.panel('amber',mirror(s,[[.856,393],[.87,434],[.987,444],[.973,394],[.919,381]],.38),14,3);
   nose.lip('bright',corner,3.8,16);
   const vent=mirror(s,[[.203,305],[.614,304],[.68,277],[.644,247],[.199,250]],.338);
   nose.inlet(vent,'bar','paint',5.5);
   nose.line(molding,sweep(s,.189,1,461,17),4.1,8);
   nose.line('paint',sweep(s,.717,1,532,10),13,9);
   const lens=mirror(s,[[.228,727],[.223,922],[.686,923],[.915,913],[.986,878],[.999,803],[.98,738],[.712,723]],.235);
   rear.trim('ruby',lens,10);
   rear.panel('red',lens,16,3.4);
   for(const z of [740,768,819,873,891])rear.line('ruby',sweep(s,.361,.959,z),3.1,20);
   const reverse=rect(s*.29,825,.058,88,.22);
   rear.trim('reflector',reverse,19);
   rear.ribs('alloy',reverse,1,11,1.4,21);
   rear.line('seal',[[s*.772,925],[s*.709,815],[s*.642,722],[s*.578,666],[s*.479,655],[0,656]],3.4,22);
   rear.line('bright',sweep(s,.02,.209,935,1),3.3,17);
   tail.line('paint',sweep(s,.777,1,605,7),15,10);
   tail.line(molding,sweep(s,.02,1,540,-10),3.9,8);
 }
 rear.plate(828,.219,92,17);
 rear.line('polish',sweep(1,-.558,.558,707),3.1,13);
}
// Close each molding on the same line, depth and width as the side strip.
function wrapBand(shell,i,s,h,z,stop,thickness,shade,relief,fade=true){
  const ridge=(u,t)=>{
    const q=mix(stop,1,1-(1-u)**1.85);
    const strength=fade?Math.sqrt(clamp(u*14)):1;
    const high=mix(h,z,u)+t*thickness*strength;
    const d=2+(1-.76*t*t)*strength*relief;
    const out=shell.map([s*q,high],d);
    const q0=clamp((q-.963)/.037)**2;
    // The relief vector at the end of the return has no axial component.
    out[0]+=s*d*q0*(1-.78*q);
    out[1]+=(i?-1:1)*d*q0*(1-.6*q*q);
    return out;
  };
  shell.part(shade).grid(46,7,(u,v)=>ridge(u,2*v-1),false,(s<0)!==!!i);
  shell.part('stripe').tube(step(49,u=>ridge(u,-.88)),1.1);
}
function bonnevilleEarly(kit,f,features){
 const {revised,sport,ribs}=features;
 const head=onFace(kit,f,0,'frontLights'),nose=onFace(kit,f,0,'nose');
 const rear=onFace(kit,f,1,'rearLights'),tail=onFace(kit,f,1,'tail');
 if(!revised){
    const scoop=rounded([[-.415,635],[-.384,573],[-.344,550],[.344,550],[.384,573],[.415,635]],.32);
    head.inlet(scoop,'bar','paint',9,11);
    head.panel('shadow',ellipse(0,592,.063,48),21,2);
    head.lip('bright',ellipse(0,592,.062,47),4,24);
    head.arrow(593,78,28);
 }else head.arrow(686,59,16);
 const levels=ribs.line;
 for(const s of sides){
    if(revised){
       const port=mirror(s,[[.02,567],[.045,692],[.238,704],[.432,683],[.4,618],[.242,579]],.227);
       head.inlet(port,'mesh','paint',9,6);
    }
    const lens=mirror(s,revised?
      [[.43,567],[.47,689],[.664,728],[.815,742],[.965,718],[.996,654],[.993,573],[.756,554]]:
      [[.426,539],[.496,627],[.739,678],[.912,692],[.975,677],[.998,602],[.988,549],[.687,531]],.279);
    const indicator=mirror(s,revised?
       [[.815,579],[.848,728],[.951,708],[.997,637],[.986,579]]:
       [[.846,553],[.893,607],[.995,629],[.984,565]],.218);
    const cy=revised?645:609;
    head.lamp(lens,[[s*.597,cy,.084,48],[s*.765,cy+17,.082,55]],indicator,true);
    head.line('seal',[[s*.829,cy-60],[s*.851,cy+69]],3.3,23);
    const cz=revised?393:367,center=s*(sport?.401:.679);
    const fog=ellipse(center,cz,sport?.089:.068,sport?76:58);
    nose.inlet(fog,'none','paint',11,9);
    nose.projector(center,cz,sport?.07:.055,sport?59:46,18);
    nose.panel('lens',fog,27,3);
    for(const i of [0,1]){
       const root=i?levels[3]:levels[0];
       const shell=i?tail:nose;
       if(ribs.strip)wrapBand(shell,i,s,root-8,root,0,11,ribs.strip,6,false);
       for(let n=0;n<ribs.bands;n++){
         const h=root-(ribs.strip?n+1:n)*ribs.space;
         wrapBand(shell,i,s,h-10,h,i?.262:(sport?.536:.077),ribs.space*.45,'paint',ribs.depth);
       }
    }
    const wrap=mirror(s,revised?[[.288,618],[.372,754],[.659,826],[.894,839],[.978,787],[.998,681],[.962,614],[.531,609]]:
          [[.279,564],[.307,662],[.379,700],[.641,752],[.856,781],[.955,760],[.996,708],[.992,632],[.936,581],[.812,570]],.236);
    rear.trim('shadow',wrap,9);
    const shade=rear.scale(wrap,.963,[s*.679,revised?712:668]);
    rear.panel(revised?'red':'ruby',shade,13,2);
    rear.ribs('seal',shade,1,revised?19:17,3.3,18);
    const reverse=mirror(s,revised?[[.315,622],[.33,677],[.603,685],[.612,625]]:
       [[.308,582],[.324,625],[.591,629],[.596,584]],.154);
    rear.panel('reflector',reverse,21,2);
    rear.ribs('satin',reverse,0,.015,1,24);
    if(!revised)rear.line('seal',sweep(s,.31,.979,636,1),6,24);
    if(revised)rear.panel('amber',mirror(s,[[.643,622],[.646,681],[.934,685],[.967,641],[.915,621]],.268),22,2);
    rear.line('seal',revised?[[s*.761,888],[s*.711,798],[s*.651,687],[s*.616,590]]:
      [[s*.754,863],[s*.71,778],[s*.66,676],[s*.633,567]],4,25);
    if(sport){
      if(revised){
         tail.panel('ruby',rect(s*.637,418,.134,17,.453),14,3);
      }else{
         const marker=rect(s*.392,413,.064,37,.08);
         tail.panel('ruby',marker,13,1);
         tail.ribs('paint',marker,1,27,5,18);
      }
    }
 }
 const lower=mirror(1,sport?[[0,237],[-.599,246],[-.535,268],[-.282,279],[.282,279],[.535,268],[.599,246]]:
      [[0,301],[-.534,301],[-.47,402],[.47,402],[.534,301]],.185);
 nose.inlet(lower,'bar','paint',6,6);
 if(sport)nose.line('paint',sweep(1,-.92,.92,227),10,5);
 tail.plate(revised?414:377,revised?.226:.217,95,14);
 rear.panel('black',ellipse(0,revised?729:673,.019,17,18),13,2);
 rear.line('seal',sweep(1,-.62,.62,revised?592:554),3.2,9);
 if(sport){
   for(const s of sides)tail.inlet(rect(s*.659,revised?272:239,.124,50,.406),'none','paint',6,11);
   outlets(kit,f,.638,revised?252:211,revised?62:89,false,true,!revised);
 }else outlets(kit,f,.542,201,31,false,false);
}

function bonnevilleLate(kit,f,{sport,smoothSill,ribs}){
 const head=onFace(kit,f,0,'frontLights'),nose=onFace(kit,f,0,'nose');
 const rear=onFace(kit,f,1,'rearLights'),tail=onFace(kit,f,1,'tail');
 const levels=ribs.line;
 const split=mirror(1,[[0,725],[-.637,725],[-.563,804],[-.422,813],[.422,813],[.563,804],[.637,725]],.06);
 rear.panel('ruby',split,9,3);
 rear.ribs('red',split,1,12,2.4,14);
 rear.lip('seal',split,4.7,11);
 rear.arrow(769,93,17);
 head.arrow(594,104,16);
 for(const s of sides){
    const port=mirror(s,smoothSill?[[.027,669],[.435,686],[.354,544],[.281,531],[.04,516]]:[[.018,641],[.437,655],[.368,527],[.302,516],[.026,502]],.309);
    head.inlet(port,'mesh',smoothSill?'satin':'paint',7,7);
    const eye=mirror(s,[[.471,584],[.518,690],[.831,726],[.968,714],[.996,670],[.996,606],[.708,568],[.486,563]],.239);
    const signal=mirror(s,[[.813,591],[.829,704],[.955,701],[.994,671],[.984,616]],.201);
    head.lamp(eye,[[s*.588,625,.082,52],[s*.727,639,.071,47]],signal);
    head.line('seal',[[s*.813,583],[s*.831,717]],3,23);
    head.panel('lit',ellipse(s*.886,663,.03,20,18),24,3);
    head.line('seal',[[s*.009,697],[s*.232,700],[s*.502,718],[s*.613,739],[s*.816,779]],3.1,5);
    if(sport&&!smoothSill){
        nose.fog(.496*s,301,.108,95);
        for(let n=0;n<ribs.bands;n++){
          const z=levels[0]-n*ribs.space;
          wrapBand(nose,0,s,421-n*60,z,.594,ribs.space*.45,'paint',ribs.depth);
        }
    } else {
        const inlet=mirror(s,[[.212,285],[.234,367],[.56,390],[.814,391],[.891,322],[.858,292]],.275);
        nose.inlet(inlet,smoothSill?'mesh':'none','paint',7,7);
        if(!smoothSill)nose.line('paint',sweep(s,.226,.665,324,16),8.6,16);
        nose.fog(s*.755,344,.083,smoothSill?46:59);
    }
    const wrap=mirror(s,[[.47,812],[.67,913],[.819,916],[.97,885],[.996,834],[.993,724],[.923,687],[.6,677]],.27);
    rear.trim('seal',wrap,8);
    const field=rear.scale(wrap,.961,[s*.805,803]);
    rear.panel('red',field,13,3);
    rear.ribs('ruby',field,1,21,3.6,16);
    const top=mirror(s,[[.541,812],[.686,905],[.82,907],[.956,878],[.984,845],[.941,824],[.682,805]],.31);
    rear.panel('reflector',top,18,2);
    rear.panel('amber',mirror(s,[[.731,827],[.769,881],[.935,877],[.971,858],[.963,844]],.33),22);
    rear.ribs('polish',top,1,18,2.1,24);
    rear.line('seal',[[s*.738,985],[s*.713,926],[s*.68,867],[s*.578,721],[s*.543,638]],4,27);
    if(!smoothSill){
       for(let n=0;n<ribs.bands;n++){
          const z=levels[3]-n*ribs.space;
          wrapBand(tail,1,s,z-58,z,.445,ribs.space*.45,'paint',ribs.depth);
          if(!sport)wrapBand(nose,0,s,levels[0]-n*ribs.space-17,levels[0]-n*ribs.space,.912,ribs.space*.45,'paint',ribs.depth);
       }
    }
    if(sport)tail.inlet(rect(s*.673,319,.133,47,.68),'none','paint',7,7);
 }
 rear.line('seal',sweep(1,-.544,.544,638),3,8);
 nose.lip('seal',mirror(1,[[-.23,474],[.23,474],[.256,444],[.21,276],[-.21,276],[-.256,444]],.224),2,5);
 tail.plate(453,.242,107,13);
 tail.line('stripe',[[-.436,563],[-.337,369],[-.268,351],[.268,351],[.337,369],[.436,563]],2.5,6);
 outlets(kit,f,sport?.673:.561,sport?285:214,sport?73:34,false,sport);
}
// Steel-faced bumper bars have a flat bright face, a separate rub strip,
// and a chrome return into the fender. All offsets are visual estimates.
function squareBar(kit,f,i,{center,half,guard,bright}){
 const group=i?'tail':'nose',shell=onFace(kit,f,i,group);
 const z=center+10,finish=bright?'polish':'black';
 function top(u,v){
   const q=Math.sin((u-.5)*Math.PI);
   const p=f.detail(i,q,center+v*half);
   return offset(p,q*5,(i?1:-1)*(1-q*q)*(5+4*(1-Math.abs(v)**5)));
 }
 shell.part(finish).grid(98,10,(u,v)=>top(u,2*v-1),false,!!i);
 shell.part('seal').grid(98,5,(u,v)=>{
    const p=top(u,mix(.04,.447,v));
    const q=Math.sin((u-.5)*Math.PI);
    return offset(p,q*6,(i?1:-1)*(1-q*q)*6);
 },false,!!i);
 for(const s of sides){
   const h=f.openings[i],y0=f.limits[i],y1=h.u+(i?1:-1)*(h.r+17);
   function rail(u,t,a){
     const d=1-clamp((u-.885)/.115);
     return f.side(s,mix(y0,y1,u),f.dz(center+t*half*(.64+.36*d)),d*a);
   }
   const panel=(key,depth,t0,t1)=>shell.part(key).grid(22,9,(u,v)=>rail(u,mix(t0,t1,v),depth),false,(s<0)!==!!i);
   panel(finish,5,-1,1);
   panel('seal',11,.04,.447);
   const marker=(u,v)=>rail(i?mix(.31,.69,u):mix(.28,.593,u),mix(.046,.405,v),14);
   shell.part(i?'red':'amber').grid(12,2,marker,false,(s<0)!==!!i);
   if(guard){
     const g=s*guard;
     const guardLoop=rect(g,z,.031,half+11,.22);
     const wall=shell.part('black');
     wall.join(guardLoop.map(p=>shell.map(p,9)),guardLoop.map(p=>shell.map(p,32)));
     shell.panel('black',guardLoop,32,4);
   }
 }
}
function leSabreSquare(kit,f,{tType,update}){
 const head=onFace(kit,f,0,'frontLights'),nose=onFace(kit,f,0,'nose');
 const rear=onFace(kit,f,1,'rearLights');
 const finish=tType?'black':'polish';
 const grille=mirror(1,[[-.508,719],[.508,719],[.499,553],[-.499,553]],.079);
 head.inlet(grille,update?'none':'cells',finish,6,6);
 if(update){
   head.ribs('polish',grille,0,.024,2.7,12,.00062);
   head.ribs('bright',grille,0,.024,1.25,14,-.00062);
 }
 head.panel('satin',ellipse(0,746,.021,16,18),11);
 head.lip('polish',ellipse(0,746,.021,16,18),2.7,14);
 if(!tType){
   const center=f.lid(0,0,.054);
   kit.shape('hood','polish').tube([center,offset(center,0,0,32)],2.6);
   kit.shape('hood','polish').tube(ellipse(0,47,18,18,28).map(([a,z])=>offset(center,a,0,z)),3,true);
 }
 squareBar(kit,f,0,{center:392,half:69,guard:tType?0:.277,bright:!tType});
 squareBar(kit,f,1,{center:449,half:76,guard:.562,bright:!tType});
 if(tType){
   const dam=kit.shape('nose','black');
   const skirt=(q,t)=>{
     const k=Math.abs(q);
     const top=nose.map([q,314],5);
     const base=nose.map([q,249],8);
     base[1]-=(1-k*k)*(20+8*k);
     base[2]=f.dz(158+17*k*k);
     return offset(along(base,top,t),0,8*Math.sin(t*Math.PI)*(1-k*k));
   };
   dam.grid(94,11,(u,v)=>skirt(Math.sin((u-.5)*Math.PI),v));
   dam.tube(step(92,u=>skirt(Math.sin((u-.5)*Math.PI),0)),7.5);
   for(const s of sides){
     const a=f.openings[0],end=a.u-a.r-19;
     const edge=(t,u)=>{
       const h=skirt(s,u),y=mix(h[1],end,t);
       const height=mix(h[2],f.sill(y)+u*111,t**1.9);
       const side=f.side(s,y,height,4+2*Math.sin(Math.PI*u));
       return along([h[0],y,height],side,clamp(t*3));
     };
     dam.grid(26,11,edge,false,s<0);
     dam.tube(step(32,u=>edge(u,0)),7);
   }
 }
 nose.inlet(rect(0,tType?234:260,.359,tType?36:30,.18),'bar',tType?'black':'paint',4,tType?38:15);
 for(const s of sides){
   const q=mirror(s,[[.509,553],[.517,720],[.946,729],[.979,714],[.985,559]],.094);
   head.lamp(q,[[s*.641,634,.085,54],[s*.821,636,.081,54]],null,true);
   head.line('satin',[[s*.742,562],[s*.742,713]],3,15);
   head.line('seal',[[s*.52,542],[s*.867,542],[s*.992,549]],6,8);
   const turn=rect(.692*s,395,.193,37,.161);
   nose.lamp(turn,[[.695*s,395,.093,22]],rect(.841*s,396,.03,23,.1),true);
   const taillight=mirror(s,[[.215,556],[.215,750],[.998,754],[.998,556]],.077);
   rear.trim('satin',taillight,7);
   rear.panel('ruby',rear.scale(taillight,.976,[s*.607,651]),12,3);
   if(!update){
     rear.panel('amber',rect(s*.914,654,.08,85,.085),17);
     rear.panel('reflector',rect(s*.329,646,.058,59,.075),16);
     for(const z of [609,684])rear.line('black',sweep(s,.22,.993,z),7.2,19);
     rear.ribs('red',rect(s*.64,729,.244,13,.01),0,.031,2,16);
   }else{
     rear.panel('reflector',rect(s*.617,599,.344,17,.085),17);
     rear.line('polish',sweep(s,.221,.991,570),4,19);
     rear.ribs('red',rect(s*.619,691,.368,43,.094),0,.027,2,17);
   }
 }
 rear.plate(650,.227,102,9);
 const crest=ellipse(0,833,.028,25,22);
 rear.trim('black',crest,10);rear.lip('polish',crest,3,16);
 outlets(kit,f,.579,211,31,false,false);
}

function bonnevilleSquare(kit,f,{sport,ribs,singleBar}){
 const head=onFace(kit,f,0,'frontLights'),nose=onFace(kit,f,0,'nose');
 const rear=onFace(kit,f,1,'rearLights'),tail=onFace(kit,f,1,'tail');
 const row=mirror(1,[[-.937,613],[-.966,651],[-.977,693],[-.909,765],[.893,765],[.976,725],[.973,668],[.936,611]],.314);
 rear.trim('black',row,7);
 for(const s of sides){
   const eye=mirror(s,[[.411,521],[.428,641],[.764,655],[.908,632],[.99,575],[.991,526],[.698,514]],.12);
   const amber=mirror(s,[[.767,523],[.777,643],[.923,619],[.987,578],[.99,529]],.175);
   head.lamp(eye,[[s*.531,578,.079,44],[s*.677,581,.062,41]],amber,true);
   head.line('seal',[[s*.766,518],[s*.771,647]],3,23);
   const kidney=mirror(s,[[.022,526],[.051,645],[.417,644],[.399,518]],.127);
   if(sport&&!singleBar){
     head.inlet(kidney,'cells','paint',7,9);
   }else{
     head.inlet(kidney,'bar','polish',5,8);
     head.line('bright',sweep(s,.044,.415,587),5.5,15);
   }
   const lens=mirror(s,[[.229,611],[.227,761],[.857,761],[.935,749],[.976,706],[.963,646],[.914,619]],.207);
   rear.panel('ruby',lens,13,4);
   rear.ribs('red',lens,1,16,2,19);
   rear.line('black',sweep(s,.231,.972,683),4,22);
   rear.panel('amber',mirror(s,[[.823,731],[.869,749],[.934,735],[.973,704],[.966,678],[.833,677]],.227),21);
   rear.panel('reflector',rect(s*.277,652,.044,22,.171),20,2);
   for(const [i,shell] of [nose,tail].entries()){
     const level=ribs.line[i?3:0];
     wrapBand(shell,i,s,level-4,level,0,11,'black',7,false);
     if(!sport)shell.line('bright',sweep(s,0,1,level+11,4),2.5,10);
   }
   if(sport){
     nose.inlet(mirror(s,[[.143,242],[.166,345],[.775,349],[.933,315],[.94,272],[.866,242]],.089),'bar','paint',6,6);
     nose.lamp(rect(s*.516,293,.094,28,.18),[[s*.516,293,.068,20]],null,true);
   }else nose.lamp(rect(s*.681,393,.104,26,.156),[[s*.718,394,.058,19]],null,true);
 }
 head.arrow(595,89,23);
 rear.plate(683,.226,86,17);
 nose.line('stripe',sweep(1,-.96,.96,471),2,5);
 if(sport)nose.line('paint',sweep(1,-.855,.855,224),11,6);
 else nose.inlet(rect(0,289,.571,40,.095),'bar','paint',5);
 outlets(kit,f,.604,210,30,sport,false);
}

function uprightBadge(kit,f){
 const p=f.lid(0,0,.061),metal=kit.shape('hood','polish');
 const at=(a,b)=>offset(p,a,.22*b,b);
 metal.ellipsoid(at(0,2),[16,29,6],16,6);
 metal.tube([at(0,2),at(0,18)],4);
 metal.tube(ellipse(0,42,27,25,36).map(([a,b])=>at(a,b)),2.6,true);
 for(const s of [-1,0,1]){
   const dx=s*12,dz=s*5;
   const path=[[-5,53],[5,53],[5,36],[0,31],[-5,36]].map(([a,b])=>at(dx+a,dz+b));
   metal.tube(path,1.6,true);
   kit.shape('hood',['red','alloy','satin'][s+1]).fill(path);
 }
}
function flankTrim(kit,f,i,z,rise,color){
 const part=kit.shape(i?'tail':'nose',color);
 for(const s of sides){
   const h=f.openings[i],p0=f.limits[i],p1=h.u+(i?1:-1)*(h.r+17);
   part.tube(step(30,t=>f.side(s,mix(p0,p1,t),f.dz(z+rise*t),5)),7.2);
 }
}
function avenueClassic(kit,f,{ultra,update,facelift}){
 const nose=onFace(kit,f,0,'nose'),head=onFace(kit,f,0,'frontLights');
 const rear=onFace(kit,f,1,'rearLights');
 uprightBadge(kit,f);
 const late=update&&ultra||facelift;
 const bright=!(ultra&&update);
 const grille=mirror(1,[[-.522,698],[-.405,716],[0,724],[.405,716],[.522,698],[.508,552],[.46,482],[.35,466],[-.35,466],[-.46,482],[-.508,552]],.248);
 head.inlet(grille,'none','bright',9,13);
 head.ribs('polish',head.scale(grille,.95,[0,590]),0,late?.032:.02,late?4:2.5,17);
 head.line('polish',[[0,469],[0,720]],3.4,21);
 // A drop below the grille center carries the chrome face under the surround.
 const strip=(q,t,depth)=>{
   const k=Math.abs(q),drop=44*(1-clamp((k-.437)/.112));
   return f.detail(0,q,435+80*t-drop,depth);
 };
 const band=(finish,low,high,d)=>nose.part(finish).grid(118,8,(u,v)=>strip(Math.sin(Math.PI*(u-.5)),mix(low,high,v),d));
 band(bright?'polish':'paint',-1,1,5);
 band(bright?'rubber':'black',.05,.55,11);
 for(const s of sides){
   const lamp=mirror(s,[[.525,699],[.747,704],[.968,687],[.999,654],[.997,577],[.536,574]],.157);
   head.lamp(lamp,[[s*.602,639,.066,48],[s*.758,643,.074,46]],null,true);
   head.trim('lit',mirror(s,[[.535,568],[.998,572],[.99,531],[.531,529]],.12),9);
   head.panel('amber',rect(s*.92,549,.064,16,.3),16);
   head.line('seal',[[s*.861,696],[s*.866,530]],3.5,24);
   const q=s*.264;
   const path=rect(q,398,.027,88,.09);
   nose.part('seal').join(path.map(p=>nose.map(p,8)),path.map(p=>nose.map(p,29)));
   nose.trim('rubber',path,30);
   nose.lip('polish',path,4.8,31);
   const lens=mirror(s,[[.202,577],[.202,788],[.811,794],[.963,777],[.989,696],[.984,585]],.18);
   rear.trim('ruby',lens,8);
   rear.lip('polish',lens,5.2,13);
   rear.panel('red',rear.scale(lens,.918,[.578*s,682]),13,4);
   const z=686;
   rear.line(update?'ruby':'polish',sweep(s,.229,.941,z,2),update?11:8,20);
   const reverse=update?rect(s*.273,738,.04,36,.1):rect(s*.26,z,.044,91,.1);
   rear.trim('lit',reverse,22);
   if(update)rear.panel('lit',rect(s*.273,635,.04,35,.13),24);
   // The rear side marker is above the chrome band on the quarter.
   const y0=f.limits[1]-151;
   kit.shape('rearLights','red').tube(step(15,t=>f.side(s,y0+t*123,f.dz(595),5)),14.5);
 }
 for(const s of sides){
   const end=f.openings[0];
   const close=(t,z,depth)=>{
     const arch=end.u-end.r*(1-clamp((f.dz(z)-end.center)/end.v)**end.n)**(1/end.n);
     const y=mix(f.limits[0],arch-12,t);
     return f.side(s,y,f.dz(z),depth);
   };
   const panel=(material,lo,hi,d)=>nose.part(material).grid(30,11,(a,b)=>close(a,mix(lo,hi,b),d),false,s<0);
   panel(bright?'polish':'paint',355,515,5);
   panel('rubber',439,479,11);
   panel('polish',491,510,8);
 }
 nose.inlet(rect(0,293,.481,33,.3),'bar','paint',4.2);
 rear.plate(681,.204,103,9);
 squareBar(kit,f,1,{center:455,half:78,bright});
}
function avenueModern(kit,f,{ports,finalYear,ultra}){
 const head=onFace(kit,f,0,'frontLights'),nose=onFace(kit,f,0,'nose');
 const rear=onFace(kit,f,1,'rearLights'),tail=onFace(kit,f,1,'tail');
 const grille=mirror(1,[[-.48,550],[-.528,649],[-.5,676],[-.366,698],[0,709],[.366,698],[.5,676],[.528,649],[.48,550],[.378,522],[-.378,522]],.306);
 head.inlet(grille,'none','polish',9,7);
 head.ribs(ports?'bright':'satin',head.scale(grille,.94,[0,616]),0,ports?.041:.019,ports?6:2.1,14);
 if(ports)triShield(head,0,612,.96,24);
 else uprightBadge(kit,f);
 for(const s of sides){
   const lens=mirror(s,[[.537,551],[.539,641],[.583,684],[.824,700],[.958,686],[.996,644],[.996,545],[.914,539]],.304);
   head.lamp(lens,[[s*.647,611,.087,55],[s*.821,618,.079,53]],null,false);
   head.line('seal',[[s*.908,697],[s*.936,546]],2.9,20);
   head.ribs('alloy',rect(s*.961,615,.031,59,.32),0,.007,1.6,17);
   nose.line('polish',sweep(s,.542,.995,506,3),11,11);
   const blinker=mirror(s,[[.677,376],[.746,417],[.984,427],[.98,366],[.739,358]],.37);
   nose.trim('amber',blinker,8);
   nose.line('reflector',sweep(s,.705,.979,389,5),3.3,14);
   const lamp=mirror(s,[[.22,652],[.23,821],[.681,842],[.915,831],[.993,775],[.979,645],[.897,634],[.324,634]],.268);
   rear.trim('ruby',lamp,9);
   rear.lip('polish',lamp,4,13);
   rear.panel('red',rear.scale(lamp,.92,[s*.568,736]),13,3.8);
   for(const zz of [690,780])rear.panel('reflector',rect(s*(finalYear?.375:.302),zz,finalYear?.09:.055,29,.59),18,2);
   rear.line(finalYear?'bright':'ruby',sweep(s,.25,.947,732,4),12.1,20);
   rear.line('seal',[[s*.74,856],[s*.756,770],[s*.805,607]],3.7,21);
   tail.line('polish',sweep(s,.69,.99,568,6),10.7,12);
   const h=f.openings[1];
   tail.part('red').tube(step(18,t=>f.side(s,mix(h.u+h.r+146,f.limits[1]-19,t),f.dz(441),5)),13.5);
   if(ports){
     for(let k=0;k<3;k++){
       const y=f.front+135+k*134,z=f.dz(826+3*k);
       const ring=ellipse(0,0,49,21,32).map(([a,b])=>f.side(s,y+a,z+b,4));
       const plate=kit.shape('trim','polish');
       plate.tube(ring,5.3,true,8);
       kit.shape('trim','shadow').fill(ring,f.side(s,y,z,2));
       plate.tube(step(18,t=>f.side(s,y-38+76*t,z-12.5-3*Math.sin(Math.PI*t),6)),1.9);
     }
   }
 }
 flankTrim(kit,f,0,508,1,'polish');
 flankTrim(kit,f,1,574,-11,'polish');
 nose.inlet(rect(0,277,.538,23,.54),'bar','paint',6);
 rear.plate(734,.221,101,10);
 if(finalYear)triShield(rear,0,885,.685,12);
 if(ports&&ultra)outlets(kit,f,.575,219,44);
}

function rivieraCoupe(kit,f){
 kit.afterEnvelope?.(placement=>frontHolder(kit,f,371,placement));
 const nose=onFace(kit,f,0,'nose'),head=onFace(kit,f,0,'frontLights');
 const rear=onFace(kit,f,1,'rearLights'),tail=onFace(kit,f,1,'tail');
 const mouth=mirror(1,[[-.538,581],[-.478,617],[-.323,632],[0,634],[.323,632],[.478,617],[.538,581],[.522,545],[.397,506],[.179,492],[0,490],[-.179,492],[-.397,506],[-.522,545]],.377);
 head.inlet(mouth,'none','bright',8,12);
 head.ribs('satin',head.scale(mouth,.943,[0,561]),0,.021,1.65,16);
 function crest(face,z,r,d) {
    face.lip('polish',ellipse(0,z,.067*r,31*r,40),2.8*r,d);
    for(const path of [[[0,-25],[-7,24]], [[-45,17],[-19,25],[17,24],[33,14],[29,4],[7,-1],[-35,0]],[[8,-1],[30,-19],[56,-21]]]){
      face.line('polish',path.map(([x,y])=>[x/f.w*r,z+y*r]),2.8*r,d+1);
    }
 }
 crest(head,560,1,22);
 const rearFace=mirror(1,[[0,782],[.634,772],[.851,748],[.918,707],[.895,652],[.725,611],[0,596],[-.725,611],[-.895,652],[-.918,707],[-.851,748],[-.634,772]],.353);
 rear.trim('ruby',rearFace,10);
 rear.panel('red',rear.scale(rearFace,.964,[0,689]),14,4);
 rear.lip('polish',rearFace,6.5,18);
 crest(rear,818,.73,11);
 for(const s of sides){
   const lamp=mirror(s,[[.58,539],[.574,623],[.643,662],[.764,669],[.886,653],[.979,607],[.998,555],[.929,531],[.693,525]],.32);
   head.lamp(lamp,[[s*.664,594,.073,54],[s*.809,594,.066,48]],null,true);
   head.line('seal',[[s*.858,657],[s*.876,542]],3,25);
   const ledge=mirror(s,[[.495,489],[.515,521],[.584,530],[.968,528],[.988,488]],.23);
   nose.panel('paint',ledge,9,4);
   nose.line('seal',sweep(s,.532,.991,518,6),2.4,15);
   const highlight=mirror(s,[[.515,468],[.566,495],[.873,503],[.98,500],[.989,464],[.902,454],[.596,449]],.409);
   nose.trim('paint',highlight,12);
   nose.line('bright',sweep(s,.576,.983,473,10),4.1,18);
   const amber=mirror(s,[[.653,343],[.71,403],[.963,416],[.993,386],[.974,343],[.767,325]],.344);
   nose.trim('seal',amber,8);
   nose.panel('amber',nose.scale(amber,.931,[s*.832,368]),12,4);
   nose.ribs('alloy',amber,0,.021,1.15,16);
   nose.panel('lit',rect(s*.715,365,.028,23,.41),17);
   const turn=mirror(s,[[.986,344],[.974,345],[.977,399],[.993,399]],.25);
   nose.panel('amber',turn,16);
   const y0=f.limits[0],y1=f.front-f.openings[0].r-74;
   const bar=(y,z,stand)=>f.side(s,y,f.dz(z),stand);
   nose.part('paint').tube(step(26,t=>bar(mix(y0,y1,t),483+10*t,2)),12);
   nose.part('bright').tube(step(26,t=>bar(mix(y0,y1,t),483+10*t,13)),3);
   const wrap=ellipse(0,0,125,27,39).map(([y,z])=>bar(y0+111+y,377+z,4));
   nose.part('amber').fill(wrap,bar(y0+108,377,8));nose.part('seal').tube(wrap,2,true);
   for(const q of [.452,.617,.763]){
     const h=693-12*q;
     rear.panel('ruby',ellipse(s*q,h,.064,57,28),18,2);
     rear.panel('red',ellipse(s*q,h,.051,42,24),21,3);
   }
   rear.panel('reflector',ellipse(s*.344,688,.05,45,24),21,4);
   rear.lip('seal',ellipse(s*.344,688,.05,45,24),3,22);
   const y2=f.limits[1]+23,y3=f.rear+f.openings[1].r+112;
   tail.part('paint').tube(step(27,t=>bar(mix(y2,y3,t),538+7*t,3)),15.5);
   tail.part('red').tube(step(24,t=>bar(mix(y2-54,y3+16,t),449+6*t,4)),14.7);
   tail.line('bright',sweep(s,.712,.999,533,4),3.8,8);
 }
 rear.plate(640,.242,97,24);
 rear.lip('polish',rect(0,640,.241,98,.175),5,36);
 nose.inlet(rect(0,232,.471,31,.43),'bar','paint',4);
 outlets(kit,f,.585,207,48);
}
function lucerne(kit,f){
 const nose=onFace(kit,f,0,'nose'),head=onFace(kit,f,0,'frontLights');
 const rear=onFace(kit,f,1,'rearLights'),tail=onFace(kit,f,1,'tail');
 const slot=mirror(1,[[-.445,696],[-.356,733],[0,742],[.356,733],[.445,696],[.419,584],[.345,532],[.186,509],[-.186,509],[-.345,532],[-.419,584]],.327);
 head.inlet(slot,'flutes','bright',11,10);
 triShield(head,0,639,1.07,23);
 for(const s of sides){
    const light=mirror(s,[[.48,538],[.505,651],[.628,715],[.806,759],[.952,779],[.994,744],[.981,630],[.913,565],[.727,538]],.253);
    const marker=mirror(s,[[.848,642],[.862,699],[.972,734],[.942,658],[.906,639]],.371);
    head.lamp(light,[[s*.61,612,.08,56],[s*.784,636,.083,70]],marker);
    head.line('bright',sweep(s,.512,.927,559,22),3.5,24);
    nose.line('seal',sweep(s,.493,.995,527,25),2.2,5);
    const strip=mirror(s,[[.587,249],[.638,335],[.842,352],[.957,278],[.916,244]],.32);
    nose.panel('paint',strip,4,2);
    nose.ribs('stripe',strip,1,22,3,9);
    const lens=mirror(s,[[.48,726],[.511,839],[.573,884],[.899,898],[.991,879],[.993,739],[.937,705],[.641,701]],.275);
    rear.trim('ruby',lens,6);rear.panel('red',rear.scale(lens,.96,[s*.768,798]),12,5);
    for(const q of [.697,.869]){
       rear.panel('ruby',ellipse(s*q,799,.071,63,32),16,2);
       rear.panel('red',ellipse(s*q,799,.058,51,31),20,4);
    }
    rear.panel('reflector',rect(s*.57,801,.044,36,.41),20);
    rear.ribs('satin',rect(s*.57,801,.043,33,.39),1,13,1.6,23);
    rear.line('seal',[[s*.819,912],[s*.801,839],[s*.786,712],[s*.733,682]],3,25);
    const y=f.limits[1],r=kit.shape('rearLights','red');
    r.grid(22,7,(u,v)=>f.side(s,y-148*(1-v)*u,f.dz(720+164*v),3.1),false,s>0);
    const t=kit.shape('trim','polish');
    for(let k=0;k<3;k++){
       const yc=f.front+204+92*k,zc=f.dz(859+5*k);
       const ring=rect(0,0,39,17,.194).map(([a,b])=>f.side(s,yc+a-b*.42,zc+b,5));
       t.tube(ring,4.3,true);
       kit.shape('trim','shadow').fill(ring,f.side(s,yc,zc,4));
       t.tube(step(10,u=>f.side(s,yc-37+57*u,zc-9,6)),2.6);
    }
 }
 triShield(rear,0,794,1.24);
 rear.lip('seal',rect(0,806,.756,167,.239),2.4,3);
 tail.plate(428,.218,95,8);
 const opening=rect(0,300,.575,67,.319);
 nose.inlet(opening,'none','paint',5);
 nose.ribs('paint',opening,1,29,7,10);
}
function lacrosse(kit,f,{facelift}){
 const head=onFace(kit,f,0,'frontLights'),front=onFace(kit,f,0,'nose');
 const lamp=onFace(kit,f,1,'rearLights'),tail=onFace(kit,f,1,'tail');
 // The inboard circular optic is a separate lamp on both front ends.
 const outline=facelift?
  [[-.482,653],[-.365,704],[0,722],[.365,704],[.482,653],[.433,532],[.312,505],[0,486],[-.312,505],[-.433,532]]:
  [[-.417,620],[-.339,674],[0,711],[.339,674],[.417,620],[.38,573],[.179,548],[-.179,548],[-.38,573]];
 const grille=rounded(outline,.36);
 head.panel('shadow',grille,8);
 head.ribs(facelift?'polish':'satin',head.scale(grille,.932,[0,602]),0,facelift?.031:.014,facelift?5.3:2,13,facelift?.00017:0);
 head.lip('seal',grille,facelift?15:8,8);
 head.lip('bright',grille,facelift?12:6,13);
 triShield(head,0,facelift?605:625,1.07,25);
 const gap=rect(0,329,facelift?.56:.617,facelift?63:52,.366);
 front.inlet(gap,'bar','paint',5);
 for(const s of sides){
   const inner=facelift?.574:.523;
   head.lamp(ellipse(s*inner,622,.083,70,36),[[s*inner,623,.069,59]]);
   const scale=facelift?.041:0;
   const lens=mirror(s,[[.625+scale,595],[.661+scale,679],[.782,721],[.926,743],[.988,717],[.968,655],[.882,573],[.702+scale,554]],.357);
   const amber=mirror(s,[[.87,698],[.954,720],[.945,673],[.895,615]],.25);
   head.lamp(lens,[[s*(.735+scale),640,.092,74]],amber);
   front.line('seal',sweep(s,facelift?.477:.371,.986,526,36),3,5);
   const rib=sweep(s,.551,1,503,35);
   front.line('paint',rib,22,7);
   front.line('bright',rib,6.4,27);
   const marker=mirror(s,[[.67,356],[.729,401],[.917,417],[.97,374],[.886,347]],.43);
   head.panel('amber',marker,6,4);
   head.lip('seal',marker,4.3,6);
   head.ribs('lit',head.scale(marker,.8,[s*.812,381]),0,.029,2.4,11);
   head.panel('lens',marker,12,4);
   if(facelift)head.fog(s*.461,333,.047,38);
   const triangle=mirror(s,[[.566,1002],[.751,983],[.901,921],[.998,854],[.976,780],[.864,749],[.492,734]],.261);
   lamp.trim('ruby',triangle,6);
   lamp.panel('red',lamp.scale(triangle,.956,[s*.707,861]),12,3);
   for(const [q,z,r,h] of [[.635,803,.072,54],[.799,835,.073,57],[.647,938,.058,42]]){
     lamp.lip('ruby',ellipse(s*q,z,r,h,32),4.1,17);
     lamp.panel('red',ellipse(s*q,z,r*.84,h*.85,29),19,3);
   }
   const reverse=mirror(s,[[.535,887],[.752,881],[.678,853],[.519,857]],.24);
   lamp.panel('reflector',reverse,17);
   lamp.ribs('lit',reverse,0,.014,1.3,19);
   tail.line('seal',[[s*.577,1010],[s*.537,887],[s*.481,722],[s*.435,620],[s*.344,603],[0,596]],3.5,10);
   tail.line('paint',sweep(s,.506,.997,603,21),19,8);
   tail.line('bright',sweep(s,.506,.997,608,19),6,26);
 }
 triShield(lamp,0,849,1.12,11);
 tail.plate(467,.218,92,11);
}
// The closed housing follows the hood grid. The raised study preserves the
// back seam. The hidden pivots and motor stroke have no measurement here.
function popUpLights(kit,f,raised){
 const [lo,hi,depth,lift]=f.spec.popups;
 const skin=kit.shape('frontLights','paint'),box=kit.shape('frontLights','seal');
 const chrome=kit.shape('frontLights','polish'),lens=kit.shape('frontLights','reflector');
 for(const s of sides){
   const roof=(u,v)=>{
     const q=mix(lo,hi-.012*v,u)*s;
     const p=f.lid(0,q,0);
     const t=depth*v/(f.start-p[1]);
     const rise=raised?(1-v)*lift*(1-.323*u):0;
     return offset(f.lid(0,q,t),0,rise*.186,3.1+rise);
   };
   skin.grid(19,10,roof,false,s<0);
   for(const h of [0,1]){
      box.tube(step(20,t=>roof(h,t)),3.2);
      box.tube(step(20,t=>roof(t,h)),3.2);
      if(raised)box.grid(10,4,(u,v)=>offset(roof(h,u),0,-(1-u)*22*v,-(1-u)*lift*v*(1-.323*h)),false,(s===1)===!!h);
   }
   if(!raised)continue;
   const seat=(u,v)=>offset(roof(u,0),0,-24*v,-lift*(1-.323*u)*v);
   box.grid(18,6,seat,false,s>0);
   const floor=f.lid(0,(lo+hi)/2,0)[2];
   const center=floor+.435*lift;
   const window=(u,v,stand=0)=>{
      const p=seat(u,.54);
      return [p[0],p[1]-stand,center+v];
   };
   const contour=rect(.45,0,.328,55,.36);
   const rectLens=(m,k,d)=>{
      const p=contour.map(([u,z])=>window(mix(.45,u,k),z*k,d));
      m.fill(p,window(.45,0,d+2));m.tube(p,4,true,6);
   };
   rectLens(chrome,1,11);rectLens(lens,.936,15);
   for(let j=0;j<19;j++){
      const u=.191+j*.029;
      chrome.tube([window(u,-49,17),window(u,49,17)],1.3,false,5);
   }
   lens.ellipsoid(window(.45,0,17),[33,4.6,19],18,9);
 }
}

// Under-car photographs establish the bend direction and relative order.
// There are no measured stubs or interfaces. The example muffler stops
// before the inlet and the hangers, which would require separate datums.
function reattaExhaust(kit,f,late){
  const metal=kit.shape('exhaust','satin'),tips=kit.shape('exhaust','black');
  const voids=kit.shape('exhaust','shadow');
  const y=f.l-(late?376:350),z=286;
  const width=late?307:284;
  const slice=x=>rect(y,z,113,75,.415).map(([a,b])=>[x,a,b]);
  metal.solid(slice(-width),slice(width));
  for(const s of sides)metal.tube(slice(s*width),5,true);
  metal.tube(step(19,t=>[-width+10-150*t,y+35*Math.sin(t)-38,z+50*t]),late?31:29,false,20);
  for(const s of sides){
     const x=485+s*37,offsetY=y-s*37;
     const height=late?255:241;
     const bend=step(19,t=>{
        const a=t*Math.PI/2;
        return [width-15+(x-width+15)*Math.sin(a),offsetY+132*(1-Math.cos(a)),z-7+8*Math.sin(a)];
     });
     const radius=late?30:29;
     const stop=f.l-(late?102:83);
     const tip=ellipse(0,0,radius,radius,26);
     tips.tube(bend,radius,false,26);
     const loop=(cy,cz,tilt)=>tip.map(([dx,dz])=>[x+dx,cy+tilt*dz,cz+dz]);
     const edge=loop(stop,height,late?.54:.21);
     tips.join(loop(bend.at(-1)[1],z+1,0),edge);
     tips.tube(edge,2.2,true);
     voids.fill(edge.map(p=>offset(p,0,-4)));
  }
}
function reatta(kit,f,{raised,keyed}){
 const light=onFace(kit,f,0,'frontLights'),nose=onFace(kit,f,0,'nose');
 const rear=onFace(kit,f,1,'rearLights'),tail=onFace(kit,f,1,'tail');
 popUpLights(kit,f,raised);
 const duct=rounded([[-.468,385],[.468,385],[.447,249],[-.447,249]],.166);
 nose.inlet(duct,'none','seal',3.2);
 nose.ribs('brake',duct,0,.033,3,9);
 const badge=f.lid(0,0,.07);
 const medallion=light.part('bright');
 medallion.ellipsoid(offset(badge,0,0,4),[31,34,4],28,7);
 light.part('black').ellipsoid(offset(badge,0,0,7),[23,26,3],28,7);
 medallion.tube([offset(badge,-10,-19,9),offset(badge,-3,18,10),offset(badge,13,12,11),offset(badge,-3,4,11),offset(badge,14,-15,11)],2.1);
 const band=rounded([[-.992,804],[-.846,822],[.846,822],[.992,804],[.992,693],[.786,697],[-.786,697],[-.992,693]],.126);
 rear.trim('seal',band,6);
 rear.panel('ruby',rear.scale(band,.985,[0,757]),10,1);
 rear.ribs('seal',band,1,13,2.4,14);
 rear.plate(622,.19,83,16);
 for(const s of sides){
    const mark=mirror(s,[[.485,504],[.486,575],[.954,585],[.998,571],[.9999,516],[.952,501]],.118);
    light.trim('seal',mark,5);
    light.panel('reflector',light.scale(mark,.961,[s*.74,540]),9,3);
    light.ribs('alloy',mark,0,.011,1.1,13);
    light.panel('amber',mirror(s,[[.929,512],[.929,574],[.995,566],[.997,518]],.14),15,1);
    light.panel('lens',mark,18,2);
    const low=rect(s*.689,319,.091,46,.336);
    nose.trim('seal',low,8);
    nose.panel('reflector',nose.scale(low,.92,[.689*s,319]),12,2);
    nose.ribs('polish',low,0,.016,1.2,16);
    const wing=mirror(s,[[.275,648],[.278,696],[.985,696],[.946,659],[.818,651]],.141);
    rear.trim('red',wing,9);
    rear.ribs('ruby',wing,1,11,2,13);
    rear.trim('reflector',rect(s*.235,622,.043,74,.131),16);
    rear.ribs('satin',rect(s*.235,622,.04,73,.125),1,14,1.2,20);
    const pad=rect(s*.265,423,.031,96,.17);
    tail.trim(keyed?'paint':'rubber',pad,17);
    tail.lip('satin',pad,4,20);
 }
 rear.panel('seal',ellipse(-.5,608,.021,19),10);
 rear.panel('polish',ellipse(-.5,608,.014,12),12);
 // Read from the rear with +X to the driver's side.
 const letters=[
    [[0,0],[0,1],[.72,1],[1,.8],[.72,.52],[0,.52],[.72,.52],[1,.25],[.72,0],[0,0]],
    [[0,1],[0,.29],[.24,0],[.76,0],[1,.29],[1,1]],
    [[.5,0],[.5,1]],
    [[1,.84],[.8,1],[.21,1],[0,.76],[0,.24],[.21,0],[.78,0],[1,.17]],
    [[0,0],[0,1],[0,.44],[1,1],[.239,.57],[1,0]]
 ];
 for(const [j,points] of letters.entries()){
    rear.line('alloy',points.map(([x,z])=>[(2-j)*.103-(x-.5)*.048,734+z*36]),4,20);
 }
 reattaExhaust(kit,f,keyed);
}

function ovalR(loop,centerX,centerZ,rx,rz){
 const at=([u,v])=>[centerX+rx*u,centerZ+rz*v];
 loop(ellipse(centerX,centerZ,rx,rz,32),true);
 loop([[-.21,-.93],[-.21,.93],[-.21,.78],[.137,.766],[.292,.572],[.298,.261],[.163,.04],[-.21,.014],[.02,.012],[.162,-.524],[.327,-.93]].map(at),false);
 loop([[-.918,0],[.918,0]].map(at),false);
}
function rivieraE(kit,f,{short,update,tType}){
 kit.afterEnvelope?.(placement=>frontHolder(kit,f,short?358:373,placement));
 const head=onFace(kit,f,0,'frontLights'),nose=onFace(kit,f,0,'nose');
 const rear=onFace(kit,f,1,'rearLights'),tail=onFace(kit,f,1,'tail');
 const grilleWidth=short?.411:.384;
 const low=short?451:480;
 const grille=mirror(1,[[-grilleWidth,692],[-.267,703],[.267,703],[grilleWidth,692],
      [grilleWidth,low+8],[.256,low],[-.256,low],[-grilleWidth,low+8]],.148);
 head.inlet(grille,'none','polish',10,15);
 head.ribs('bright',grille,0,short?.022:.021,2.3,23);
 if(update){
    for(let n=-3;n<=3;n++)head.line('polish',[[n*.105,low+5],[n*.105,694]],6.4,25);
 }else head.ribs('satin',grille,1,64,1.2,19);
 const pivot=f.lid(0,0,.07);
 const bright=kit.shape('hood','polish');
 bright.ellipsoid(offset(pivot,0,0,4),[17,24,5],18,7);
 bright.tube([pivot,offset(pivot,0,2,27)],3);
 ovalR((path,closed)=>bright.tube(path.map(([x,h])=>offset(pivot,x,.174*h,h)),1.7,closed),0,42,34,16);
 const outline=short?rect(0,648,.949,95,.084):rect(0,640,.75,102,.075);
 if(!short)rear.trim('seal',outline,7);
 rear.plate(short?637:640,.206,94,18);
 rear.trim('polish',rect(0,812,.031,29,.22),10);
 rear.panel('satin',rect(0,812,.021,21,.23),15);
 rear.panel('bright',ellipse(0,813,.012,10),20);
 for(const s of sides){
    const left=grilleWidth+.017;
    const edge=short?.891:.868;
    const eye=mirror(s,[[left,512],[left,641],[edge-.015,666],[edge,533],[.735,517]],.084);
    head.lamp(eye,[[s*.538,579,.093,42],[s*.754,594,.096,43]],null,true);
    head.line('bright',[[s*.65,517],[s*.654,650]],2.7,17);
    const x0=short?.268:.208,x1=short?.888:.741;
    const z=short?650:642;
    const lamp=mirror(s,[[x0,z-80],[x0,z+79],[x1,z+74],[x1,z-62],[x1-.049,z-80]],.12);
    rear.trim('seal',lamp,10);
    const red=rear.scale(lamp,.941,[s*(x0+x1)/2,z]);
    rear.panel('ruby',red,16,5);
    rear.ribs('red',red,1,12,1.2,21);
    rear.lip('polish',lamp,3.3,14);
    ovalR((path,closed)=>rear.line('bright',path,2.1,26,closed),s*(short?.562:.479),z,.063,24);
    // The 1988 rubber bumper inserts are much deeper than the later chrome strips.
    for(const i of [0,1]){
       const shell=i?tail:nose;
       const color=i?'red':'amber';
       const zone=i?'tail':'nose';
       const u=f.limits[i],hole=f.openings[i];
       const v=hole.u+(i?1:-1)*(hole.r+21);
       const h=short?(i?429:389):(i?465:424);
       const half=short?48:26;
       const from=i?(short?.25:.002):(short?.518:.005);
       function band(x,y,stand){
          return f.detail(i,s*mix(from,1,x),h+y*half,stand);
       }
       shell.part('polish').grid(47,8,(a,b)=>band(a,2*b-1,7),false,(s===1)!==!!i);
       shell.part(short?'satin':'black').grid(47,6,(a,b)=>band(a,short?1.55*b-.795:.523*b-.851,12),false,(s===1)!==!!i);
       const rearEdge=short?.852:1;
       const flank=(a,b,extra)=>f.side(s,mix(u,v,a*rearEdge),f.dz(h+half*b),extra);
       kit.shape(zone,'polish').grid(20,6,(a,b)=>flank(a,2*b-1,5));
       kit.shape(zone,short?'satin':'black').grid(18,4,(a,b)=>flank(a,short?1.55*b-.795:.523*b-.851,8));
       const tint=(i||!short)?color:'reflector';
       const marker=(a,b)=>flank(mix(short?.075:.298,short?.823:.814,a),short?.98*b-.47:(b*.88-1.935),11);
       kit.shape(zone,tint).grid(18,6,marker);
       if(!i){
          const optic=(a,b)=>marker(.748+.25*a,b);
          kit.shape(zone,'amber').grid(9,6,(a,b)=>offset(optic(a,b),s*2,0,0));
       }
    }
    const blinkX=s*(short?.663:.61);
    const blink=rect(blinkX,short?389:381,short?.17:.14,short?23:27,.176);
    nose.trim('seal',blink,14);
    nose.panel(short?'amber':'reflector',nose.scale(blink,.93,[blinkX,short?389:381]),19,2);
    nose.ribs('polish',blink,0,.017,1.2,22);
    const reverse=rect(s*(short?.588:.545),short?435:393,short?.127:.133,short?21:26,.162);
    tail.trim('satin',reverse,15);
    tail.panel('reflector',reverse,19,1);
    tail.ribs('lit',reverse,0,.017,.9,22);
    for(const i of short?[0]:[0,1]){
       const y=i?357:359;
       const shield=rect(s*(i?.271:.252),y,.029,i?59:83,.181);
       const shell=i?tail:nose;
       shell.part('black').join(shield.map(v=>shell.map(v,4)),shield.map(v=>shell.map(v,31)));
       shell.panel('black',shield,31,4);
       shell.lip('rubber',shield,4.2,32);
    }
    const yc=f.mm(short?751:694),zc=f.belt(yc)+93;
    const badge=kit.shape('cabin','bright');
    const locate=([a,b])=>f.cabinSide(s,yc+s*a,zc+b,6);
    kit.shape('cabin','satin').fill(ellipse(0,0,49,21,28).map(locate));
    ovalR((path,closed)=>badge.tube(path.map(p=>offset(locate(p),s*2,0,0)),1.95,closed),0,0,47,18);
    if(tType){
       const pos=(t,h)=>f.side(s,f.mm(118)+s*t,f.dz(538)+h,5);
       const flare=kit.shape('trim','red');
       flare.tube([pos(-17,13),pos(17,13)],4);
       flare.tube([pos(0,14),pos(0,-13)],4);
    }
 }
 // The long coupe photos show a transverse muffler, with a short,
 // downturned outlet on the driver side. These are visual envelopes.
 if(!short){
    const metal=kit.shape('exhaust','satin'),shield=kit.shape('exhaust','alloy');
    const y=f.l-472,depth=122,h=299;
    const section=x=>rounded([[y-depth,h+60],[y+depth,h+60],[y+depth-14,h-25],[y+depth-65,h-71],[y-depth+43,h-71],[y-depth,h-17]],.243,7).map(([a,b])=>[x,a,b]);
    metal.solid(section(-337),section(337));
    for(const s of sides)metal.tube(section(s*337),5,true);
    const guard=rect(0,y,448,165,.29);
    shield.solid(...[371,375].map(z=>guard.map(([x,t])=>[x,t,z])));
    const pipe=step(24,t=>[335+76*Math.sin(t*Math.PI/2),y+62*(1-Math.cos(t*Math.PI/2)),h+11*t]);
    metal.tube(pipe,29,false,22);
    metal.tube([[-330,y-28,h],[-434,y-31,h+11],[-447,y-115,h+34]],29,false,22);
 }
 downpipe(kit,short?472:411,f.l-(short?120:92),short?215:213,short?26:29);
}
function downpipe(kit,x,y,z,radius=27){
 const tube=kit.shape('exhaust','satin');
 const run=step(31,t=>[x,y-318+318*t,z+96-32*t-64*t**5]);
 tube.tube(run,radius,false,24);
 const end=ellipse(0,0,radius,radius,24).map(([dx,dz])=>[x+dx,y+dz*.738,z+dz*.675]);
 tube.tube(end,2.1,true);
 kit.shape('exhaust','shadow').fill(end.map(p=>offset(p,0,-5,4)));
}

function electra(kit,f,{park,ultra,tType,update}){
 const head=onFace(kit,f,0,'frontLights'),nose=onFace(kit,f,0,'nose');
 const rear=onFace(kit,f,1,'rearLights');
 const bright=tType?'black':'polish';
 const grille=mirror(1,[[-.443,729],[.443,729],[.448,539],[-.448,539]],.033);
 head.inlet(grille,'none',bright,7,11);
 head.ribs(tType?'satin':'bright',grille,0,update?.0168:.0193,update?2.8:2.05,18);
 head.line('brake',[[-.443,594],[0,594],[.443,594]],1.3,21);
 triShield(head,0,636,1.13,24);
 triShield(rear,0,850,.905,18);
 if(!tType){
    const base=f.lid(0,0,.102);
    const metal=kit.shape('hood','polish');
    metal.ellipsoid(offset(base,0,0,6),[15,22,6]);
    metal.tube([base,offset(base,0,0,37)],3);
    const crest=rect(0,51,17,17,.085).map(([a,h])=>offset(base,a,.09*h,h));
    metal.tube(crest,2.9,true);
    metal.tube([offset(base,-16,5,67),offset(base,16,3,35)],3.5);
 }
 squareBar(kit,f,0,{center:417,half:74,guard:0,bright:!tType});
 squareBar(kit,f,1,{center:457,half:77,guard:.615,bright:!tType});
 nose.inlet(rect(0,310,.439,23,.17),'none','paint',6,6);
 rear.plate(670,.201,89,19);
 for(const s of sides){
   const lamp=mirror(s,[[.457,566],[.459,713],[.871,718],[.889,697],[.897,577]],.059);
   head.lamp(lamp,[[s*.554,635,.081,44],[s*.763,639,.091,46]],null,true);
   head.line('polish',[[s*.654,567],[s*.654,713]],3,21);
   head.lip(bright,lamp,4.5,21);
   const corner=mirror(s,[[.899,579],[.889,711],[.994,718],[.998,592]],.117);
   head.panel('reflector',corner,12,3);
   head.ribs('bright',corner,0,.009,1.4,17);
   head.lip(bright,corner,3.5,17);
   const beacon=rect(s*.677,388,.208,34,.173);
   nose.trim('seal',beacon,16);
   const light=nose.scale(beacon,.96,[s*.677,388]);
   nose.panel(tType?'amber':'reflector',light,21,2);
   nose.ribs('polish',light,0,.014,1.6,25);
   const lens=mirror(s,[[.204,620],[.205,744],[.854,744],[.956,731],[.949,632],[.853,615]],.076);
   rear.trim('seal',lens,13);
   const inside=rear.scale(lens,.975,[s*.604,674]);
   rear.panel('ruby',inside,21,3);
   rear.ribs('red',inside,1,13,1.05,24);
   rear.lip('polish',lens,4,18);
   if(!update){
      const reverse=rect(s*.257,680,.05,56,.096);
      rear.panel('reflector',reverse,26,2);
      rear.ribs('bright',reverse,0,.013,1.2,29);
   }else{
      const reverse=rect(s*.244,680,.036,55,.074);
      rear.panel('reflector',reverse,26,2);
      rear.ribs('bright',reverse,0,.008,1.1,29);
   }
   rear.line('polish',sweep(s,.207,.954,680,1),4.4,31);
   const a=f.openings[0],b=f.openings[1];
   const from=a.u+a.r+20,to=b.u-b.r-16;
   const panel=(u,v,d=2)=>{
      const y=mix(from,to,u);
      const h=f.dz(mix(371,492,v)+5*u);
      return f.side(s,y,h,d+2.8*Math.sin(v*Math.PI));
   };
   kit.shape('trim',ultra?'alloy':tType?'black':'polish').grid(58,7,(u,v)=>panel(u,v),false,s<0);
   for(const v of [0,1])kit.shape('trim',bright).tube(step(47,u=>panel(u,v,3)),3.2);
   if(park){
      const center=(f.windows[0].to(0)+f.windows[1].from(0))/2;
      const lamp=(height,width,depth)=>rect(0,0,width,height,.1).map(([u,v])=>{
         const y=center+u+.111*v;
         return f.cabinSide(s,y,f.sideGlass(y,0)+91+v,depth);
      });
      const frame=lamp(56,18,8);
      kit.shape('cabin','polish').tube(frame,3,true);
      kit.shape('cabin','lit').fill(lamp(52,14,8));
   }
 }
 downpipe(kit,-f.w*.689,f.l-164,279);
}
const styles={gpEarly,gpLate,regalEarly,regalLate,leSabreEarly,leSabreLate,bonnevilleEarly,bonnevilleLate,leSabreSquare,bonnevilleSquare,avenueClassic,avenueModern,rivieraCoupe,lucerne,lacrosse,reatta,rivieraE,electra};
export function fascia(kit,f,options){
 const style=styles[f.spec.style];
 if(!style)throw Error('Unknown exterior family.');
 style(kit,f,options);
}
