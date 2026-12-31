import {availability} from './coach/availability.mjs';
import {button,small,div,el,select,segment,slider,input,download,note,dialog,links,details,label,closeDialog,info,length,units,number,title,row} from './ui.mjs';
import {vehicleIndex,filterVehicles,snapshot,compareVehicles,comparisonCsv,defaultComparison} from './fleet.mjs';
import {comparisonPlot,studyElevation,thumbnail} from './coach/elevation.mjs';
import {table} from './measure-dialog.mjs';

const vehicleTitle=(v)=>[v.car.year,v.car.make,v.car.model].join(' ');
const variantLine=v=>[v.variant.trim,v.body,v.variant.engine].join(' · ');
const refLink=o=>info.fleet.sources[o.ref.source];
const csvBase=o=>o.car.record?'project':[o.car.year,o.car.model,o.variant.trim,o.body].join('-').replace(/[^A-Za-z0-9]+/g,'-');
const state={};
function sideModel(item){
 const {car,variant,opt,model}=item;
 if(info.geometry.gp97 && availability(info.fleet.cars,car,variant,opt).grandPrix)
   return studyElevation(model,info.geometry.gp97);
 return model;
}
function findRow(rows,item){
 return rows.find(e=>e.car===item?.car&&e.variant===item.variant&&e.body===item.body);
}
function searchField(values,change,include=()=>true){
 const field=input('','Year, model, trim, engine or tag','search',125);
 field.setAttribute('aria-label','Search vehicles');
 const result=div('small');
 result.setAttribute('aria-live','polite');
 const controls=div('stack',field,result);
 function filter(){
   const shown=filterVehicles(values.filter(include),field.value);
   result.textContent=shown.length?shown.length+' matching configuration'+(shown.length===1?'':'s'):'No cars match yet. Try a model or two-digit year.';
   change(shown);
 }
 field.oninput=filter;
 return {controls,field,filter};
}
function baseline(row,option,index){
 const seeded=option?{...row,opt:option}:row;
 return snapshot(seeded,index<row.refs.length?index:0);
}
export function fleetButtons(fleet,car,variant,opt,reference,open){
 const launch=compare=>{
    const rows=vehicleIndex(fleet,info.profiles,info.fleet.units);
    const first=findRow(rows,{car,variant,body:opt?.body||variant.body});
    const active=first?.refs.length?baseline(first,opt,reference):null;
    function visit(item){
       closeDialog();
       open(item);
    }
    if(compare&&active)compareDialog(rows,active,visit);
    else browse(rows,active,visit);
 };
 return [button('Find a car',()=>launch(false),'inline','search'),button('Compare cars',()=>launch(true),'minor','compare')];
}

function browse(rows,active,visit){
 const container=div('fleetTiles');
 const cards=new Map();
 const models=new Map(rows.map(item=>[item,availability(info.fleet.cars,item.car,item.variant,item.opt,info.geometry.review)]));
 function priority(item){
   const {detail,grandPrix,cradle,review}=models.get(item);
   if(grandPrix)return 0;
   if(detail)return detail.shared?1:0;
   return cradle||review?2:3;
 }
 function quality(item){
   const {label,placeholder,cradle,review}=models.get(item);
   if(review)return item.car.year+' '+item.variant.trim+' · '+label;
   return placeholder&&!cradle?'Dimensions · Optional placeholder':label;
 }
 let studiesOnly=false;
 function display(items){
   const groups=new Map();
   for(const item of items){
     const key=item.opt?.id||item.car;
     if(!groups.has(key))groups.set(key,[]);
     groups.get(key).push(item);
   }
   const result=[];
   const best=block=>block.reduce((a,b)=>priority(a)<=priority(b)?a:b);
   const ordered=[...groups.values()].sort((a,b)=>priority(best(a))-priority(best(b)));
   for(const block of ordered){
      const preferred=findRow(block,active);
      const representative=preferred&&priority(preferred)<=priority(best(block))?preferred:best(block);
      const first=block[0].car.year,last=block.at(-1).car.year;
      const n=block.length;
      const card=button('',()=>choose(block,representative),'carTile');
      const badge=first===last?String(first):first+'–'+(Math.floor(first/100)===Math.floor(last/100)?String(last).slice(-2):last);
      const model=representative.car.make+' '+representative.car.model;
      card.setAttribute('aria-label',model+' '+badge+' '+representative.body);
      // Other years share this profile. Identify the one sedan study on the
      // group card without assigning its geometry to every listed choice.
      const caption=models.get(representative).grandPrix
        ? '1997 GTP sedan · '+quality(representative)
        : quality(representative);
      card.setAttribute('aria-description',caption);
      if(priority(representative)<3)card.classList.add('hasStudy');
      if(!cards.has(representative))cards.set(representative,thumbnail(sideModel(snapshot(representative))));
      const thumb=cards.get(representative);
      card.replaceChildren(div('tileYears',el('span','',badge),el('span','',representative.body)),
         thumb?thumb.cloneNode(true):div('tileProject','Project'),
         el('strong','',model),el('span','small',caption+' · '+(n===1?representative.variant.trim:n+' choices')));
      result.push(card);
   }
   container.replaceChildren(...result);
 }
 const search=searchField(rows,display,item=>!studiesOnly||priority(item)<3);
 const filter=rows.some(item=>priority(item)<3)?segment('Model availability',
    [['all','All vehicles'],['studies','3D studies']], 'all', id=>{
      studiesOnly=id==='studies';
      search.filter();
    }):null;
 function show(){
   dialog('Find a car',div('fleetWide stack',filter,search.controls,
     small('Outline accuracy · Schematic · Low confidence. Open a vehicle to see the evidence for its model or dimensions.'),container));
   search.filter();
   search.field.focus({preventScroll:true});
 }
 function choose(block,preferred){
    const panel=div('stack');
    const index=select('Year and trim',block.map((item,i)=>[i,item.title]),block.indexOf(preferred),()=>paint());
    function paint(){
      const item=block[Number(index.value)],d=snapshot(item),dim=d.ref.dims;
      const heading=item.variant.transmission;
      const view=thumbnail(sideModel(d));
      panel.replaceChildren(div('datum',view||small('Personal project'),view?small('Outline accuracy · Schematic · Low confidence'):null,title(vehicleTitle(item),3),small(quality(item)+' · '+variantLine(item)),
        small(heading+(dim.wheelbase?' · '+length(dim.wheelbase,1)+' wheelbase':''))),
        item.car.aliases?.length?small('Related market name · '+item.car.aliases.join(', ')):'',
        row(button('Open car',()=>visit(d),'primary'),
        ...(active?[button('Compare with current',()=>compareDialog(rows,active,visit,d),'minor')]:[])));
    }
    paint();
    dialog('Vehicle selection',button('Back to results',show,'inline'),label('Year and trim',index),panel);
 }
 search.field.onkeydown=e=>{
    if(e.key==='Enter'&&container.childElementCount===1)container.firstElementChild.click();
 };
 show();
}

function comparisonTables(a,b){
 const {dims,brakes,services,tags}=compareVehicles(a,b);
 const val=(n,sign=false)=>n==null?'—':(sign&&n>0?'+':'')+number(units()==='in'?n/25.4:n,units()==='in'?3:2);
 const grid=table([units(),'A','B','B − A'],dims.map(d=>[d.name,val(d.left),val(d.right),val(d.delta,true)]));
 grid.classList.add('compareNumbers');
 const components=[
   ['Engine',a.variant.engine,b.variant.engine],
   ['Gearbox',a.variant.transmission,b.variant.transmission],
   ['Tire example',a.opt?.wheel.code||'—',b.opt?.wheel.code||'—'],
   ['Service numbers',a.service.join(' / ')||'—',b.service.join(' / ')||'—'],
   ['Tags',a.tags.join(' / ')||'—',b.tags.join(' / ')||'—']
 ];
 const brake=p=>p?(p.drum?'Drum bore ':'Disc ')+length(p.diameter,2)+(p.part?' · '+p.part:''):'—';
 for(const [axle,left,right] of brakes)if(left||right)components.push([axle==='front'?'Front brake':'Rear brake',brake(left),brake(right)]);
 const same=services.length?'Shared catalog service number · '+services.join(', '):tags.length?'Common transmission code · '+tags.join(', '):'No confirmed shared service number in these records.';
 return div('stack',grid,
    small('Differences use the two source tables. Blank tracks stay unknown. A positive value means B is larger.'),
    details('Powertrain, wheels and brakes',table(['Component','A','B'],components),
       note(same+' Confirm the engine, build date, options, interfaces and controller. Shared identifiers alone cannot establish interchange.'),
       small('A uses the current brake selections. B uses its defaults.')),
    details('Dimension sources',small('A · '+a.ref.label),small(a.ref.note||''),small('B · '+b.ref.label),small(b.ref.note||''),
       links([refLink(a),refLink(b)].filter(Boolean))));
}
function compareDialog(rows,a,visit,initial){
 const pool=rows.filter(o=>o.refs.length);
 let b=findRow(pool,initial)||findRow(pool,state.previous)||defaultComparison(a,pool);
 if(!initial&&b===findRow(pool,a))b=defaultComparison(a,pool);
 let bIndex=0,view='side',datum='front',opacity=50;
 const choice=div('stack'),viewBox=div('comparisonFrame'),controls=div('stack'),data=div('stack');
 const demo=div('stack',viewBox,controls);
 const legend=div('comparisonLegend');
 function draw(){
   const pair=snapshot(b,bIndex);
   const models=view==='side'?[sideModel(a),sideModel(pair)]:[a.model,pair.model];
   const plot=comparisonPlot(models,view,datum,opacity/100);
   const hint=models.some(m=>m.study)?'The 1997 GTP sedan outline uses the local study. Other profiles are schematic. The table compares published figures.':
     view==='side'?'Equal-scale placeholder outlines on a common ground line. The detailed meshes are not being measured here.':'Equal scale · body width boxes and track centers. Unpublished tracks are omitted.';
   const rating=view==='side'?'Outline accuracy · Schematic · Low confidence. ':
     'Accuracy · Diagram · '+(a.car.record||pair.car.record?'Confidence unrated':'Moderate confidence in table values')+'. ';
   viewBox.replaceChildren(plot||note('These records lack a required measurement. Try aligning at the nose or select another table.'),small((plot?rating:'')+hint));
 }
 function configure(){
   const pair=snapshot(b,bIndex);
   state.previous=b;
   const name=(entry,s)=>div('compareName',el('span','',s),div('',el('strong','',vehicleTitle(entry)),small(variantLine(entry))));
   legend.replaceChildren(name(a,'A'),name(pair,'B'));
   const opacityBar=slider('Comparison blend',opacity,100,n=>{opacity=n;draw();});
   controls.replaceChildren(
      div('compareTools',segment('Projection',[['side','Profile'],['plan','Tracks']],view,id=>{view=id;draw();}),
        select('Align profiles',[['front','Front axle'],['rear','Rear axle'],['nose','Nose']],datum,id=>{datum=id;draw();})),
      div('blendControl',el('strong','','A'),opacityBar,el('strong','','B')));
   data.replaceChildren(row(button('Open B',()=>visit(pair),'primary'),
      button('Save dimensions CSV',()=>download('REVision-'+csvBase(a)+'-vs-'+csvBase(b)+'.csv',comparisonCsv(a,pair),'text/csv'),'minor','download')),
      comparisonTables(a,pair));
   draw();
 }
 const source=div('stack');
 function reset(){
   bIndex=0;
   source.replaceChildren();
   if(b.refs.length>1)source.append(select('B dimension source',b.refs.map((r,i)=>[i,'B · '+r.label]),0,i=>{bIndex=Number(i);configure();}));
   configure();
 }
 function update(items){
   choice.replaceChildren();
   for(const c of [demo,data,source,legend])c.hidden=!items.length;
   if(!items.length)return;
   if(!items.includes(b))b=items[0];
   choice.append(select('Comparison car',items.map((item,i)=>[i,item.title]),items.indexOf(b),i=>{b=items[Number(i)];reset();}));
   reset();
 }
 const search=searchField(pool,update);
 dialog('Compare cars',div('fleetWide stack',search.controls,choice,source,legend,demo,data));
 search.filter();
 search.field.focus({preventScroll:true});
}
