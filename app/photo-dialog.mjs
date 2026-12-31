import {$,button,dialog,div,el,number,row,slider,small,details,segment} from './ui.mjs';
import {makeFrame} from './coach/frame.mjs';
import {cameraFit,scenePose,rivieraFrame} from './coach/camera.mjs';
import {currentAccuracy,projectExterior} from './stage.mjs';
import {summary} from './accuracy.mjs';
import {alignPreset} from './coach/side-checks.mjs';
import {renderDimensions} from './vehicles.mjs';

function control(name,model,key,low,high,step,unit,redraw,restorers){
 const readout=el('output');
 const update=()=>{readout.textContent=number(model[key],1)+unit;};
 const original=model[key];
 const input=slider(name,model[key],high,n=>{model[key]=n;update();redraw();},low,step);
 if(restorers)restorers.push(()=>{model[key]=original;input.value=String(original);update();});
 update();
 return div('angleControl',el('label','',div('spread',name,readout),input));
}

export function photoPanel(car,variant,option,ref,preset=null,style=null,study=null){
 const f=study?study.camera:style?rivieraFrame(style):makeFrame(option.spec,renderDimensions(ref),option.wheel,option.measurement);
 const controls={hfov:preset?.hfov??42,pitch:preset?.pitch??5,yaw:preset?.yaw??0,opacity:50};
 const file=el('input');
 file.type='file';file.accept='image/jpeg,image/png,image/webp';
 const choose=button('Choose photo',()=>file.click(),'primary');
 const canvas=el('canvas','photoCanvas');
 canvas.setAttribute('aria-label','Side photo. Mark the front then rear hub on the visible side.');
 const start=div('photoStart',el('strong','','Use a side view with both wheels visible'),
   small('Choose a local JPEG, PNG or WebP file. The photo stays in this dialog and is discarded when you close it.'));
 const pane=div('photoPane',start,canvas);
 const text=el('p','photoLine'),detail=small(''),readout=small('');
 text.setAttribute('role','status');
 const picture=el('canvas'),model=el('canvas');
 const points=[];
 let prompt='',closed=false,drag=null,mode='blend',request=0,token=0,dirty=true,fit=null,markers=true;
 const identity=[car.year,car.make,car.model,'·',variant.trim,'·',option.body,'·',study?study.status:style?'1997 reference · '+style:'Placeholder'].join(' ');
 const stage=div('photoFrame',small(identity),small(summary(currentAccuracy(true))),pane,text);
 function reset(){
   prompt='';drag=null;points.length=0;fit=null;dirty=true;
   markerSwitch(true);
   draw();
 }
 const clear=button('Reset points',reset);
 const mark=button('Hide points',()=>markerSwitch(!markers),'inline');
 function markerSwitch(state){
    markers=state;
    mark.textContent=state?'Hide points':'Show points';
    redraw(false);
 }
 function redraw(update=true){
    if(closed)return;
    dirty=dirty||update;
    if(!request)request=requestAnimationFrame(draw);
 }
 const label=['F','R'];
 function draw(){
    if(request)cancelAnimationFrame(request);
    request=0;
    const ready=points.length===2;
    // The prompt must survive a resize of the newly loaded canvas.
    clear.disabled=!points.length;mark.disabled=!points.length;
    tools.hidden=!ready;
    if(canvas.hidden)return;
    const {width,height}=canvas,ctx=canvas.getContext('2d');
    const unit=width/(canvas.clientWidth||770);
    ctx.clearRect(0,0,width,height);
    ctx.drawImage(picture,0,0);
    if(ready){
      if(dirty){
        fit=null;
        try{
          const next=cameraFit(f,{width,height,points,...controls});
          projectExterior(scenePose(f,next),model);
          fit=next;
          dirty=false;
        }catch(e){
          text.textContent=e.message;
          readout.textContent='';detail.textContent='';
        }
      }
      if(fit){
        ctx.save();
        const opacity=controls.opacity/100;
        if(mode==='blend')ctx.globalAlpha=opacity;
        else{
           ctx.beginPath();ctx.rect(0,0,width*opacity,height);ctx.clip();
        }
        ctx.drawImage(model,0,0);
        ctx.restore();
        if(mode==='wipe'&&opacity>0&&opacity<1){
          ctx.fillStyle='#fff';ctx.fillRect(opacity*width-unit,0,2*unit,height);
        }
        text.textContent=markers?'Drag F or R to adjust a wheel center. Compare the roof and both bumpers.':'Move the slider to compare the model with the photo.';
        const eye=fit.origin;
        readout.textContent='Estimated camera height '+number(eye[2]/1000,2)+' m · Roll '+number(fit.roll,1)+'°';
        detail.textContent=eye[2]<0||eye[2]>3000||Math.abs(fit.roll)>12?
          'Unusual camera position. Check the hub points, lens angle and slope.':
          'The two hubs set the position. Check other features independently.';
      }
    }else{
       text.textContent=points.length?'Now mark the rear wheel center on the same side.':prompt||'Mark the center of the front wheel first.';
    }
    if(markers)for(const [i,[x,y]] of points.entries()){
      ctx.save();ctx.translate(x,y);ctx.scale(unit,unit);
      ctx.beginPath();ctx.arc(0,0,12,0,Math.PI*2);
      ctx.moveTo(-6,0);ctx.lineTo(6,0);ctx.moveTo(0,-6);ctx.lineTo(0,6);
      ctx.lineWidth=3.6;ctx.strokeStyle='#092832';ctx.stroke();
      ctx.strokeStyle=i?'#ffbe66':'#59ffde';ctx.lineWidth=1.6;ctx.stroke();
      ctx.fillStyle='#0d2429';ctx.fillRect(-9,-36,18,18);
      ctx.font='bold 12px sans-serif';ctx.fillStyle='#fff';ctx.textAlign='center';ctx.fillText(label[i],0,-22);
      ctx.restore();
    }
 }
 const restorers=[];
 const mixControl=control('Model',controls,'opacity',0,100,1,'%',()=>redraw(false));
 const tools=div('photoTools',segment('Comparison method',[['blend','Blend'],['wipe','Wipe']],mode,key=>{mode=key;redraw(false);}),
   mixControl,
   control('Horizontal field of view',controls,'hfov',8,98,.5,'°',redraw,restorers),
   control('View toward front',controls,'yaw',-46,46,.25,'°',redraw,restorers),
   control('Downward tilt',controls,'pitch',-16,36,.25,'°',redraw,restorers),
   readout,detail);
 const help=details('Camera assumptions',
   small('Start close to a full side view. A long lens and distance reduce perspective. Increase field of view for a closer camera. Use positive yaw if you can see the grille and negative yaw for the tail. Increase tilt if the camera points down.'),
   small('This is a centered pinhole projection. A cropped picture, wide-angle distortion, wheel offset, vehicle stance and unknown lens settings can move the outline. Two wheel centers cannot resolve those factors. The overlay never changes the model or certifies fit.'),
   small('The overlay shows the entire assembled exterior. Current layers and exploded positions are restored in the garage.'));
 const apply=button('Apply reference points',()=>{
   if(!preset||canvas.hidden)return;
   const anchors=alignPreset(preset,canvas.width,canvas.height);
   if(!anchors){text.textContent='This aspect ratio differs from the reference. Mark the hubs on your own image.';return;}
   points.splice(0,2,...anchors);
   for(const restore of restorers)restore();
   markerSwitch(true);redraw();
 });
 apply.hidden=true;
 const reference=preset?div('stack',small('To reuse the alignment, choose this exact uncropped photo.'),el('code','fileHint',preset.photo),apply):null;
 const aside=div('photoAside',row(choose,clear,mark),reference,tools,help);
 const panel=div('photoPanel',stage,aside);
 canvas.hidden=true;tools.hidden=true;clear.disabled=true;mark.disabled=true;
 const coordinate=event=>{
    const r=canvas.getBoundingClientRect();
    return [canvas.width*Math.min(1,Math.max(0,(event.clientX-r.left)/r.width)),
            canvas.height*Math.min(1,Math.max(0,(event.clientY-r.top)/r.height))];
 };
 canvas.onpointerdown=e=>{
   if(!e.isPrimary||e.button!==0)return;
   const p=coordinate(e);
   let id=points.findIndex(([x,y])=>Math.hypot(p[0]-x,p[1]-y)<22*canvas.width/canvas.clientWidth);
   if(id===-1){
     if(points.length>=2)return;
     id=points.length;
   }
   canvas.setPointerCapture(e.pointerId);
   drag=id;points[id]=p;markerSwitch(true);redraw();
 };
 canvas.onpointermove=e=>{
   if(drag===null||!e.isPrimary)return;
   points[drag]=coordinate(e);redraw();
 };
 canvas.onlostpointercapture=()=>{drag=null;};
 canvas.onpointerup=canvas.onpointercancel=()=>{drag=null;};
 const resize=new ResizeObserver(()=>redraw(false));
 resize.observe(canvas);
 file.onchange=async()=>{
    const chosen=file.files?.[0];
    if(!chosen)return;
    const id=++token;
    let bitmap;
    try{
       if(!['image/jpeg','image/png','image/webp'].includes(chosen.type)||chosen.size>32*1024*1024)throw Error('Choose a JPEG, PNG or WebP image up to 32 MB.');
       text.textContent='Reading the local photo…';
       bitmap=await createImageBitmap(chosen);
       if(id!==token)return;
       const {width,height}=bitmap;
       if(Math.min(width,height)<150||Math.max(width,height)>12*Math.min(width,height))throw Error('Choose a photo with the car clearly in frame.');
       const scale=Math.min(1,2400/Math.max(width,height),Math.sqrt(3600000/(width*height)));
       for(const sheet of [picture,model,canvas]){
          sheet.width=Math.round(width*scale);sheet.height=Math.round(height*scale);
       }
       const ctx=picture.getContext('2d');
       ctx.drawImage(bitmap,0,0,picture.width,picture.height);
       choose.textContent='Change photo';
       start.hidden=true;canvas.hidden=false;
       reset();
       if(preset){
         apply.hidden=false;
         if(chosen.name===preset.photo)apply.click();
         else {
           prompt='Mark the hubs or apply points if this is the same uncropped photo.';
           redraw(false);
         }
       }
    }catch(error){
       if(id===token)text.textContent=error instanceof DOMException?'Could not read this photo. Try a JPEG.':error.message;
    }finally{bitmap?.close();file.value='';}
 };
 dialog('Check against a photo',panel);
 $('dialog').addEventListener('close',()=>{
   closed=true;token++;resize.disconnect();if(request)cancelAnimationFrame(request);
   for(const sheet of [picture,model,canvas])sheet.width=sheet.height=1;
   panel.remove();
 },{once:true});
}

export function photoButton(car,variant,option,ref,style=null,study=null){
  return button('Check against a photo',()=>photoPanel(car,variant,option,ref,null,style,study),'minor');
}
