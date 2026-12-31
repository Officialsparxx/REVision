// Rectilinear photo model. Coordinates match makeFrame() in millimetres.
// The signs assume a camera above the road with positive yaw toward the nose.
// The focal angle and the two tilts are hypotheses, never a scale certificate.
export class CameraFitError extends Error {}
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const minus=(a,b)=>a.map((x,i)=>x-b[i]);
const plus=(a,b,k=1)=>a.map((x,i)=>x+k*b[i]);
const rad=angle=>angle*Math.PI/180;
const limit=(n,lo,hi)=>{
 if(!Number.isFinite(n)||n<lo||n>hi)throw new CameraFitError('Check the camera angles and image size.');
};

// The full Riviera scene is centered between axles. This is a projection
// coordinate offset only. It does not assign equal physical overhangs.
// Tire center planes and cap-face offsets are taken from the authored mesh.
export function rivieraFrame(style){
 const wide=style==='wide',l=5262.88;
 return {l,w:wide?1030:952.5,front:l/2-1445.26,rear:l/2+1445.26,radius:318,
   d:{frontTrack:wide?1637.5:1587.5,rearTrack:wide?1610.04:1590.04},
   cap:wide?[69.65,84.62]:[101.15,101.18],
 };
}
export function anchorPoints(frame,side,stand){
 if(![1,-1].includes(side))throw new CameraFitError('Choose a side.');
 // An aligned wheel may move its cap in all three axes. These are left-side
 // points in the same nose and ground frame. An explicit stand takes priority.
 if(stand===undefined&&frame.capCenters!==undefined){
   const points=frame.capCenters;
   if(!Array.isArray(points)||points.length!==2||
     !points.every(p=>Array.isArray(p)&&p.length===3&&p.every(Number.isFinite)&&p[0]>0))
     throw new CameraFitError('Check installed wheel centers.');
   return points.map(([x,y,z])=>[side*x,y,z]);
 }
 if(stand===undefined)stand=frame.cap||frame.tire.section*.385+8;
 const offsets=Array.isArray(stand)?stand:[stand,stand];
 if(offsets.length!==2)throw new CameraFitError('Check wheel center offsets.');
 for(const offset of offsets)limit(offset,0,260);
 const {frontTrack,rearTrack}=frame.d;
 return [[side*(frontTrack/2+offsets[0]),frame.front,frame.radius],
         [side*(rearTrack/2+offsets[1]),frame.rear,frame.radius]];
}
export function cameraFit(frame,{width,height,points,hfov=42,yaw=0,pitch=5,stand}){
 limit(width,32,60000);limit(height,32,60000);
 limit(yaw,-60,60);limit(pitch,-38,55);limit(hfov,4,114);
 if(points?.length!==2||!points.every(p=>p.length===2&&p.every(Number.isFinite)))throw new CameraFitError('Mark both wheel centers.');
 const [[u,v],[r,s]]=points;
 if(Math.abs(r-u)<.12*width||Math.abs(s-v)>.65*Math.abs(r-u))throw new CameraFitError('Use a side photo with both hubs clearly separated.');
 const side=r>u?1:-1;
 const [front,rear]=anchorPoints(frame,side,stand);
 const focal=width*.5/Math.tan(rad(hfov)*.5);
 const coords=([a,b])=>[(a-width/2)/focal,(height/2-b)/focal,1];
 const a=coords(points[0]),b=coords(points[1]);
 const cy=Math.cos(rad(yaw)),sy=Math.sin(rad(yaw)),cp=Math.cos(rad(pitch)),sp=Math.sin(rad(pitch));
 const forward=[-side*cp*cy,cp*sy,-sp],right0=[sy,side*cy,0],up0=[-side*cy*sp,sy*sp,cp];
 const chord=minus(rear,front),depthChange=dot(forward,chord);
 // If F and R are the hub rays and t the unknown front depth, the
 // difference between hubs in camera space is t (R-F) + depthChange R.
 // Its length is known. Choose the more distant positive solution.
 const ray=minus(b,a);
 const A=dot(ray,ray),B=dot(ray,b)*depthChange,C=depthChange**2*dot(b,b)-dot(chord,chord);
 const disc=B*B-A*C;
 if(!(disc>0))throw new CameraFitError('Those angles cannot explain these wheel centers.');
 const depth=(Math.sqrt(disc)-B)/A;
 if(Math.min(depth,depth+depthChange)<300)throw new CameraFitError('Try a smaller view angle or a more direct side view.');
 const projected=minus(b.map(x=>x*(depth+depthChange)),a.map(x=>x*depth));
 const phi=Math.atan2(projected[1],projected[0])-Math.atan2(dot(up0,chord),dot(right0,chord));
 const co=Math.cos(phi),si=Math.sin(phi);
 const right=right0.map((x,i)=>x*co-up0[i]*si),up=up0.map((x,i)=>x*co+right0[i]*si);
 const origin=front.map((x,i)=>x-depth*(right[i]*a[0]+up[i]*a[1]+forward[i]));
 if(!origin.every(Number.isFinite)||side*origin[0]<=frame.w)throw new CameraFitError('Move closer to a broadside view or reduce the field of view.');
 const project=point=>{
   const p=minus(point,origin);
   const d=dot(forward,p);
   if(!(d>1))throw new CameraFitError('The model crosses the camera plane. Reduce the field of view.');
   return [width/2+focal*dot(right,p)/d,height/2-focal*dot(up,p)/d];
 };
 const vfov=2*Math.atan(height/(2*focal))*180/Math.PI;
 const roll=Math.atan2(si,co)*180/Math.PI;
 return {width,height,front,rear,side,focal,vfov,forward,right,up,origin,depth,roll,project};
}

// The viewport uses a y-up scene in metres. Its origin is the middle of
// the body at road level. Points in the model frame start at the nose.
export function scenePose(frame,fit){
 const axis=([x,y,z])=>[x,z,-y];
 return {
   eye:axis(plus(fit.origin,[0,-frame.l/2,0])).map(c=>c*.001),
   up:axis(fit.up),direction:axis(fit.forward),aspect:fit.width/fit.height,vfov:fit.vfov,
 };
}
