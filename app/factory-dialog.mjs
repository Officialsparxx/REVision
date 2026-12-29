import {info,small,div,button,title,links,dialog,note,details,label,input,unique} from './ui.mjs';
import {table} from './measure-dialog.mjs';
import {compareLabel,lookupCodes,galleryLabel} from './factory-labels.mjs';

export function codeButton(){
  if(!info.fleet.labelCodes)return null;
  return button('Look up GM codes',()=>{
    const field=input('','L67 MN7 FR2','text',300);
    field.spellcheck=false;
    const results=div('stack');
    results.setAttribute('aria-live','polite');
    field.addEventListener('input',()=>{
      const rows=lookupCodes(field.value,info.fleet);
      const sources=unique(rows.map(r=>r.source).filter(Boolean));
      results.replaceChildren();
      if(!rows.length){
        if(field.value.trim())results.append(small('Separate three-character codes with spaces or commas.'));
        return;
      }
      results.append(table(['Code','In this collection','Example vehicles'],rows.map(r=>[
        r.code,r.value?r.kind+' · '+r.value:'No entry',r.examples?.join(' · ')||'—'])));
      if(sources.length)results.append(links(sources.map(k=>info.fleet.sources[k])));
    });
    dialog('GM option codes',
      note('Enter three-character RPO codes from a service parts label. Skip the VIN. Input stays in this window and is discarded when closed.'),
      label('Option codes',field),
      small(Object.keys(info.fleet.labelCodes).length+' codes transcribed from examples in this pack. Definitions can change with the year or application. Check the original build and the source for each code.'),
      results);
    field.closest('dialog').addEventListener('close',()=>{
      field.value='';
      results.replaceChildren();
    },{once:true});
    field.focus();
  },'minor');
}

function observationBlock(car,v,opt,obs){
 const fleet=info.fleet;
 const {same,rows,body}=compareLabel(fleet,obs,v,opt);
 const build=obs.trim+' · '+obs.body;
 const source=fleet.sources[obs.source];
 const values=rows.map(r=>{
    let value=r.selected||'—';
    if(r.differs||r.ambiguous)value=div('stack',value,small(r.ambiguous?'Several chart values':'Different'));
    return [(r.code?r.code+' · ':'')+r.kind,r.value,value];
 });
 return div('stack',
    title(obs.example,3),
    small(build+' · '+galleryLabel(obs)+' in listing order'),
    same?small('Same trim and body group. Options on the photographed example can differ.'):
        note('Different configuration. You selected '+v.trim+' · '+body+'. This label belongs to '+build+'.',true),
    table(['Field','On this car','Your selection'],values),
    small(obs.note),
    links([[galleryLabel(obs)+' · '+source[0],source[1]]]),
    obs.refs.length?details('Decode and catalog sources',links(obs.refs.map(k=>fleet.sources[k]))):null);
}

export function factoryButton(car,v,opt){
 if(!car.factoryLabels?.length)return null;
 return button('Compare factory labels',()=>{
   const blocks=car.factoryLabels.map(obs=>observationBlock(car,v,opt,obs));
   dialog('Factory labels',
     title([car.year,car.make,car.model,'·',v.trim].join(' '),3),
     small('Codes are decoded from a service parts label. Placard sizes come directly from a tire label. A dash means there is no comparable value in this study.'),
     ...blocks,
     note('A label identifies equipment for one build. The comparison uses the selected trim, reference tires and any assigned transmission charts. It does not prove what is installed today.'),
     codeButton());
 },'minor','layers');
}
