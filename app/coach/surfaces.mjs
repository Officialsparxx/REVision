// Section controls use millimetres in X (left), Y (aft from the nose), Z (up).
// Buffer coordinates are converted to the documented front-axle datum when assembled.
import * as T from 'three';

export const mix=(a,b,t)=>a+(b-a)*t;
export const clamp=(x,lo=0,hi=1)=>Math.max(lo,Math.min(hi,x));
export const smooth=x=>clamp(x)**2*(3-2*clamp(x));
export const wave=(x,center,width)=>Math.exp(-(((x-center)/width)**2));
export const along=(a,b,t)=>a.map((v,i)=>mix(v,b[i],t));
export const offset=(p,x=0,y=0,z=0)=>[p[0]+x,p[1]+y,p[2]+z];
export const step=(n,f)=>Array.from({length:n+1},(_,i)=>f(i/n));
export const turns=(n,f)=>Array.from({length:n},(_,i)=>f(Math.PI*2*i/n));
export const sides=[-1,1];

// Shape-preserving cubic interpolation. Opposing slopes have a zero tangent.
// This keeps the extrema at the tabulated stations, including the roof crown.
export function profile(rows){
 const n=rows.length;
 if(n<2)throw Error('A profile needs two stations.');
 const x=rows.map(r=>r[0]), y=rows.map(r=>r[1]);
 const h=x.slice(1).map((u,i)=>u-x[i]);
 if(h.some(v=>!(v>0)))throw Error('Stations must increase along the body.');
 const slope=h.map((v,i)=>(y[i+1]-y[i])/v);
 const m=x.map((_,i)=>{
  if(!i||i===n-1)return slope[i?i-1:0];
  const a=slope[i-1],b=slope[i];
  if(a*b<=0)return 0;
  const w=2*h[i]+h[i-1],v=h[i]+2*h[i-1];
  return (w+v)/(w/a+v/b);
 });
 return u=>{
  if(u<=x[0])return y[0];
  let i=0;
  while(i<n-1&&u>x[i+1])i++;
  if(i>=n-1)return y[n-1];
  const t=(u-x[i])/h[i];
  return mix(y[i],y[i+1],t*t*(3-2*t))+h[i]*t*(1-t)*((1-t)*m[i]-t*m[i+1]);
 };
}
export function rounded(points,ratio=.19,steps=3){
 const out=[],n=points.length;
 points.forEach((p,i)=>{
  const a=along(p,points[(i+n-1)%n],ratio),b=along(p,points[(i+1)%n],ratio);
  out.push(...step(steps,t=>along(along(a,p,t),along(p,b,t),t)));
 });
 return out;
}
export const ellipse=(x,y,w,h,n=36)=>turns(n,a=>[x+w*Math.cos(a),y+h*Math.sin(a)]);
export const rect=(x,y,w,h,ratio=.21)=>rounded([[x-w,y-h],[x+w,y-h],[x+w,y+h],[x-w,y+h]],ratio,4);
export function samplePath(points,segments=5,closed=false){
 const result=[];
 for(let i=0;i<points.length-(closed?0:1);i++){
   const a=points[i],b=points[(i+1)%points.length];
   for(let k=0;k<segments;k++)result.push(along(a,b,k/segments));
 }
 if(!closed)result.push(points.at(-1));
 return result;
}
export function curve3(points,n=32){
 return new T.CatmullRomCurve3(points.map(p=>new T.Vector3(...p)),false,'centripetal').getPoints(n).map(v=>v.toArray());
}
export function materials(){
 const create=(hex,metalness=.16,roughness=.4,params={})=>new T.MeshStandardMaterial({color:hex,metalness,roughness,side:T.DoubleSide,...params});
 const mats={
  paint:create(0x943d48,.6,.265),tone:create(0x55585f,.48,.34),
  seal:create(0x11181e,.05,.64),shadow:create(0x0c1116,.03,.73),liner:create(0x1f2427,.12,.71),
  satin:create(0x38424e,.52,.38),alloy:create(0xb9c2cb,.75,.285),polish:create(0xc6ced6,.91,.18),
  bright:create(0xe3e8eb,.86,.22),brake:create(0x71797f,.78,.54),
  black:create(0x19232c,.44,.24),rubber:create(0x212529,.04,.82),
  tinted:create(0x0e1d29,.52,.18),glass:create(0x233d4b,.32,.14,{transparent:true,opacity:.62,depthWrite:false}),
  cabin:create(0x393e43,.05,.92),seat:create(0x666462,.09,.73),
  reflector:create(0xc1ccd6,.63,.21),lens:create(0xbad9e3,.37,.14,{transparent:true,opacity:.27,depthWrite:false}),
  lit:create(0xf5f9fb,.15,.23),red:create(0x9a0b1a,.34,.245),ruby:create(0x490915,.4,.24),
  amber:create(0xe27e20,.42,.29),stripe:create(0x333136,.38,.34)
 };
 for(const [key,mat] of Object.entries(mats))mat.name=key;
 return mats;
}
// Shared by the assembled mesh and the control points used for image checks.
export function bodyTransform(frame,{front,rear,halfWidth}){
  const {w,l,limits:[a,b]}=frame;
  const ratio=w/(w+halfWidth);
  const station=y=>{
    if(y<a)return y+front*smooth((a-y)/(a+front));
    if(y>b)return y-rear*smooth((y-b)/(l+rear-b));
    return y;
  };
  const point=([x,y,z])=>[x*ratio,station(y),z];
  return {ratio,station,point};
}
export function modelKit(){
 const batches=new Map();
 const fixed=[];
 const palette=materials();
 // Batch by removable part and material. None of the exploded offsets are baked into vertices.
 function shape(group,material){
  if(!Object.hasOwn(palette,material))throw Error('Missing exterior material '+material);
  const key=group+'/'+material;
  if(!batches.has(key))batches.set(key,{group,material,coords:[],indices:[]});
  const {coords,indices}=batches.get(key);
  const face=(a,b,c,d)=>indices.push(a,b,d,b,c,d);
  // A single planar web can have more than one through-hole. Triangulate
  // in its local plane, then place that same section on either side.
  function plane(loop,holes,project,reverse){
    const segment=path=>path.map(([u,v])=>new T.Vector2(u,v));
    const base=coords.length/3;
    const faces=T.ShapeUtils.triangulateShape(segment(loop),holes.map(segment));
    for(const p of [loop,...holes])for(const [u,v] of p)coords.push(...project(u,v));
    for(const [i,j,k] of faces)indices.push(base+i,base+(reverse?k:j),base+(reverse?j:k));
  }
  function grid(n,m,f,wrap=false,reverse=false){
    const base=coords.length/3,cols=n+(wrap?0:1);
    if(n<1||m<1)throw Error('Invalid surface size');
    for(let j=0;j<=m;j++){
     for(let i=0;i<cols;i++){
      const pt=f(i/n,j/m,i,j);
      coords.push(pt[0],pt[1],pt[2]);
      if(i>=n||j>=m)continue;
      const a=base+j*cols+i,b=base+j*cols+(i+1)%cols;
      if(reverse)face(b,a,a+cols,b+cols);
      else face(a,b,b+cols,a+cols);
     }
    }
  }
  function fill(loop,center){
    const b=coords.length/3;
    coords.push(...(center||loop[0].map((_,k)=>loop.reduce((s,p)=>s+p[k],0)/loop.length)));
    for(let i=0;i<loop.length;i++){
      coords.push(...loop[i]);indices.push(b,b+i+1,b+(i+1)%loop.length+1);
    }
  }
  function join(a,b){
    if(a.length!==b.length)throw Error('Section vertex counts differ');
    grid(a.length,1,(_,t,k)=>t?b[k]:a[k],true);
  }
  function solid(a,b){
    join(a,b);fill([...a].reverse());fill(b);
  }
  function tube(points,radius=2,closed=false,n=7){
    const pts=[];
    for(const a of points){
      const p=new T.Vector3(...a);
      if(!pts.length||pts.at(-1).distanceToSquared(p)>1e-8)pts.push(p);
    }
    if(closed&&pts.length>1&&pts.at(-1).distanceToSquared(pts[0])<1e-8)pts.pop();
    if(pts.length<2)return;
    const count=pts.length;
    let a;
    const rim=pts.map((p,i)=>{
      const before=pts[closed?(i+count-1)%count:Math.max(i-1,0)];
      const after=pts[closed?(i+1)%count:Math.min(i+1,count-1)];
      const tangent=after.clone().sub(before).normalize();
      if(!a||Math.abs(a.dot(tangent))>.98)a=Math.abs(tangent.z)<.86?new T.Vector3(0,0,1):new T.Vector3(0,1,0);
      const b=tangent.clone().cross(a).normalize();
      a=b.clone().cross(tangent).normalize();
      return turns(n,r=>p.clone().addScaledVector(a,radius*Math.cos(r)).addScaledVector(b,radius*Math.sin(r)).toArray());
    });
    grid(n,count-(closed?0:1),(u,v,i,j)=>rim[j%count][i],true);
  }
  function ellipsoid(center,r,n=22,m=11){
    grid(n,m,(a,b)=>{
      const t=a*Math.PI*2,p=(b-.5)*Math.PI;
      return [center[0]+r[0]*Math.cos(t)*Math.cos(p),center[1]+r[1]*Math.sin(t)*Math.cos(p),center[2]+r[2]*Math.sin(p)];
    },true);
  }
  return {grid,plane,join,fill,solid,tube,ellipsoid};
 }
 // Apply the published overall limits to the complete exterior, including
 // trim. Keep the wheel openings in their original longitudinal locations.
 // This is construction from constraints, not an independent accuracy test.
 function measureEnvelope(f){
   const {l,w}=f;
   let half=0,lo=Infinity,hi=-Infinity;
   for(const {group,coords} of batches.values()){
     if(['mirrors','interior','liner'].includes(group))continue;
     for(let i=0;i<coords.length;i+=3){
       half=Math.max(half,Math.abs(coords[i]));
       lo=Math.min(lo,coords[i+1]);
       hi=Math.max(hi,coords[i+1]);
     }
   }
   if(!Number.isFinite(half+lo+hi)||Math.max(Math.abs(half-w),Math.abs(lo),Math.abs(hi-l))>55){
     throw Error('Exterior control stations fall outside the chosen body envelope.');
   }
   return {front:-lo,rear:hi-l,halfWidth:half-w};
 }
 function setEnvelope(f){
   const margins=measureEnvelope(f);
   const {ratio,station}=bodyTransform(f,margins);
   for(const {coords} of batches.values()){
     for(let i=0;i<coords.length;i+=3){
       coords[i]*=ratio;
       coords[i+1]=station(coords[i+1]);
     }
   }
   for(const apply of fixed)apply({ratio,station});
   return margins;
 }
 function finish(origin){
   const groups=new Map();
   for(const {group,material,coords,indices} of batches.values()){
     if(!indices.length)continue;
     if(!coords.every(Number.isFinite))throw Error('Unresolved coordinates in '+group+'/'+material);
     if(!groups.has(group)){
       const node=new T.Group();node.name=group;groups.set(group,node);
     }
     for(let i=0;i<coords.length;i+=3){
       coords[i+1]-=origin[1];coords[i+2]-=origin[2];
     }
     const geo=new T.BufferGeometry();
     geo.setAttribute('position',new T.Float32BufferAttribute(coords,3));
     geo.setIndex(indices);
     geo.computeVertexNormals();geo.computeBoundingBox();
     const mesh=new T.Mesh(geo,palette[material]);
     mesh.name=group+' · '+material;
     if(material==='glass'||material==='lens')mesh.renderOrder=3;
     groups.get(group).add(mesh);
   }
   batches.clear();
   return {groups,palette};
 }
 function discard(){
   batches.clear();
   for(const material of Object.values(palette))material.dispose();
 }
 return {shape,finish,setEnvelope,measureEnvelope,discard,afterEnvelope:fn=>fixed.push(fn)};
}
