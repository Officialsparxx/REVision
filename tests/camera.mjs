import assert from 'node:assert/strict';
import {PerspectiveCamera,Vector3} from 'three';
import {cameraFit,scenePose,anchorPoints} from '../app/coach/camera.mjs';
const frame={d:{frontTrack:1578,rearTrack:1540},front:1010,rear:3840,w:950,l:5110,tire:{section:225},radius:336};
const width=1996,height=1330;
const close=(a,b)=>assert(Math.abs(a-b)<1e-7,a+' != '+b);
const pixel=(cam,p)=>{
 const [x,y,z]=p;
 const v=new Vector3(x,z,frame.l/2-y).multiplyScalar(.001).project(cam);
 return [(1+v.x)*width/2,(1-v.y)*height/2];
};
let count=0;
for(const side of [-1,1])for(const pitch of [-3,0,8,18])for(const yaw of [-32,-4,0,28])for(const hfov of [32,55,72]){
  // Independently generate wheel observations from a known camera pose.
  const angle=d=>d*Math.PI/180;
  const vfov=2*Math.atan(height/width*Math.tan(angle(hfov)/2))*180/Math.PI;
  const make=()=>new PerspectiveCamera(vfov,width/height,.005,400);
  const cam=make();
  const target=new Vector3(.09,.65,-.1),p=angle(pitch),t=angle(yaw);
  cam.position.copy(target).add(new Vector3(side*Math.cos(p)*Math.cos(t),Math.sin(p),Math.cos(p)*Math.sin(t)).multiplyScalar(6.5));
  cam.lookAt(target);cam.rotateZ(.034);cam.updateMatrixWorld();
  const anchors=anchorPoints(frame,side);
  const points=anchors.map(pt=>pixel(cam,pt));
  const fit=cameraFit(frame,{points,pitch,yaw,hfov,width,height});
  assert.equal(fit.side,side);
  const {direction,eye,up,aspect,vfov:v}=scenePose(frame,fit);
  close(aspect,width/height);close(v,vfov);
  const trial=make();
  trial.position.set(...eye);trial.up.set(...up);
  trial.lookAt(trial.position.clone().add(new Vector3(...direction)));
  trial.updateMatrixWorld();
  close(trial.position.distanceTo(cam.position),0);
  for(const q of [...anchors,[0,0,524],[-890,5040,822],[713,2280,1355]]){
     const expected=pixel(cam,q),actual=fit.project(q),rendered=pixel(trial,q);
     actual.forEach((u,i)=>close(u,expected[i]));rendered.forEach((u,i)=>close(u,expected[i]));
  }
  count++;
}
for(const points of [[],[[1,2],[Infinity,1]],[[333,400],[333,404]],[[1,2],[800,2000]]]){
  assert.throws(()=>cameraFit(frame,{points,width,height}));
}
assert.throws(()=>cameraFit(frame,{width,height,points:[[100,300],[1250,355]],yaw:89}));
console.log(count,'synthetic photo poses recovered from left and right views with pitch, yaw, roll and unequal tracks.');
