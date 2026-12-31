import {availability} from './coach/availability.mjs';
import {groupModels,matchingPackages,modelIndex} from './model-library.mjs';
import {localModels,packageControl,packageSize} from './model-downloads.mjs';
import {$,button,small,div,el,select,segment,slider,input,download,note,dialog,links,details,label,closeDialog,info,length,units,number,title,row} from './ui.mjs';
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
   change(shown,result);
 }
 field.oninput=filter;
 return {controls,field,filter};
}
function baseline(row,option,index){
 const seeded=option?{...row,opt:option}:row;
 return snapshot(seeded,index<row.refs.length?index:0);
}
export function fleetButtons(fleet, car, variant, opt, reference, open) {
  const launch = (view) => {
    const rows = vehicleIndex(fleet, info.profiles, info.fleet.units);
    const first = findRow(rows, { car, variant, body: opt?.body || variant.body });
    const active = first?.refs.length ? baseline(first, opt, reference) : null;
    function visit(item) {
      closeDialog();
      open(item);
    }
    if (view === 'compare' && active) compareDialog(rows, active, visit);
    else browse(rows, active, visit, view === 'compare' ? 'all' : view);
  };
  return [
    button('Find a car', () => launch('all'), 'inline', 'search'),
    button('Compare cars', () => launch('compare'), 'minor', 'compare'),
    button('Model library', () => launch('downloads'), 'inline libraryLink', 'download'),
  ];
}

const outlineRating = 'Outline accuracy · Schematic · Low confidence.';

function browse(rows, active, visit, view) {
  const container = div('fleetTiles');
  const guide = small('');
  const cards = new Map();
  let library = modelIndex(info, rows, localModels.state);
  const model = (item) => library.models.get(item);
  const quality = (item) => model(item).label;
  const hasStudy = (item) => model(item).local || !!model(item).pack;
  function drawing(item) {
    if (!cards.has(item)) cards.set(item, item.refs.length ? thumbnail(sideModel(snapshot(item))) : null);
    return cards.get(item)?.cloneNode(true) || div('tileProject', item.car.record ? 'Project' : 'Catalog');
  }
  function packageCard(pack) {
    const first = pack.rows[0];
    const sameCar = pack.rows.every((item) => item.car === first.car && item.body === first.body);
    const status = el('span', 'libraryStatus', pack.status);
    status.setAttribute('role', 'status');
    if (pack.rows.every((item) => model(item).local)) status.classList.add('isReady');
    const stock = pack.stock && sameCar;
    const style = stock ? 'Stock ' + first.body.toLowerCase() : sameCar ? first.body : null;
    const head = div(
      'libraryHeader',
      div('libraryArt', drawing(first), small('Schematic outline')),
      div(
        'libraryHeading',
        status,
        title(stock ? vehicleTitle(first) : pack.item.label, 3),
        small([style, packageSize(pack.item.bytes) + ' ZIP'].filter(Boolean).join(' · '))
      )
    );
    const choices = pack.rows.map((item) => {
      const caption = [
        sameCar ? null : vehicleTitle(item),
        item.variant.trim,
        sameCar ? null : item.body,
        item.variant.engine,
      ]
        .filter(Boolean)
        .join(' · ');
      const local = model(item).local;
      const action = button(
        local ? 'Open car' : 'View details',
        () => (local ? visit(item) : choose(pack.rows, item)),
        'inline'
      );
      action.setAttribute('aria-label', action.textContent + ' · ' + item.title);
      return div('libraryTrim', el('span', '', caption), action);
    });
    const contents = div('libraryTrims', ...choices);
    const box = el('article', 'libraryPackage', head, contents);
    box.setAttribute('aria-label', pack.item.label);
    box.dataset.package = pack.id;
    if (!pack.desktop && !pack.item.url)
      box.append(small('Open a trim above to use it offline. The button below saves a separate ZIP.'));
    if (pack.desktop && localModels.state.ready)
      box.append(small('Available offline for this Windows account.'));
    else box.append(packageControl(pack.id));
    if (pack.desktop || !pack.item.url) {
      const file = el(
        'details',
        'libraryFile',
        el('summary', '', 'File details'),
        small(pack.item.filename + ' · ' + number(pack.item.bytes, 0) + ' bytes'),
        el('code', '', 'SHA-256 ' + pack.item.sha256)
      );
      if (pack.desktop)
        file.append(
          small(
            localModels.state.ready
              ? 'Stored under %LOCALAPPDATA%\\REVision\\Models. Moving the app keeps this installation.'
              : 'For an offline install, leave the ZIP beside REVision.exe without extracting it.'
          )
        );
      box.append(file);
    }
    return box;
  }
  function display(items, resultText) {
    if (view === 'downloads') {
      const packs = matchingPackages(library.packages, items);
      const count = packs.length;
      resultText.textContent = count
        ? count +
          ' model package' +
          (count === 1 ? '' : 's') +
          ' · ' +
          packageSize(packs.reduce((n, p) => n + p.item.bytes, 0)) +
          ' total'
        : library.packages.size
          ? 'No packages match this search. Try All vehicles for dimensions.'
          : 'No model packages in this edition.';
      guide.hidden = true;
      container.className = 'libraryPackages';
      showPage(packs, packageCard, 6);
      return;
    }
    container.className = 'fleetTiles';
    guide.hidden = false;
    guide.textContent =
      view === 'studies'
        ? 'Includes downloadable models, shared references, local and component studies. ' + outlineRating
        : outlineRating + ' Choose a year and trim to check model availability.';
    showPage(
      groupModels(items, library.models, active),
      ({ rows: block, preferred: representative, years: badge, caption, coverage }) => {
        const card = button('', () => choose(block, representative), 'carTile');
        const name = representative.car.make + ' ' + representative.car.model;
        card.setAttribute('aria-label', name + ' ' + badge + ' ' + representative.body);
        card.setAttribute('aria-description', caption + ' · ' + coverage);
        if (hasStudy(representative)) card.classList.add('hasStudy');
        card.replaceChildren(
          div('tileYears', el('span', '', badge), el('span', '', representative.body)),
          drawing(representative),
          el('strong', '', name),
          el('span', 'small', caption),
          el('span', 'tileScope', coverage)
        );
        return card;
      },
      18
    );
  }
  const more = el('button', 'minor');
  more.type = 'button';
  function showPage(items, draw, step) {
    let offset = 0;
    container.replaceChildren();
    function appendPage() {
      const chunk = items.slice(offset, offset + step).map(draw);
      container.append(...chunk);
      if (offset && chunk.length) {
        const first = chunk[0];
        (first.matches('button') ? first : first.querySelector('button'))?.focus();
      }
      offset += chunk.length;
      more.hidden = offset >= items.length;
      more.textContent = 'Show more · ' + (items.length - offset) + ' remaining';
    }
    more.onclick = appendPage;
    appendPage();
  }
  const search = searchField(
    rows,
    display,
    (item) => view === 'all' || (view === 'downloads' ? !!model(item).pack : hasStudy(item))
  );
  const filter = segment(
    'Model availability',
    [
      ['all', 'All vehicles'],
      ['studies', '3D studies'],
      ['downloads', 'Downloads'],
    ],
    view,
    (id) => {
      view = id;
      search.filter();
    }
  );
  const list = div('fleetWide libraryView stack', filter, search.controls, guide, container, more);
  let refresh;
  function show() {
    refresh = search.filter;
    dialog('Model library', list);
    search.filter();
    const focus = view === 'downloads' ? filter.querySelector('[aria-pressed="true"]') : search.field;
    focus.focus({ preventScroll: true });
  }
  function choose(block, preferred) {
    const panel = div('stack librarySelection');
    const index = select(
      'Year and trim',
      block.map((item, i) => [i, item.title]),
      block.indexOf(preferred),
      () => paint()
    );
    function paint() {
      const item = block[Number(index.value)],
        d = item.refs.length ? snapshot(item) : item;
      const dim = d.ref?.dims;
      const { pack, local } = model(item);
      const actions = [
        button(!local && pack && dim ? 'Open dimensions' : 'Open car', () => visit(d), 'primary'),
      ];
      if (active && d.ref)
        actions.push(button('Compare with current', () => compareDialog(rows, active, visit, d), 'minor'));
      const heading = item.variant.transmission;
      const view = d.ref && thumbnail(sideModel(d));
      panel.replaceChildren(
        div(
          'datum',
          view || null,
          view ? small(outlineRating) : null,
          title(vehicleTitle(item), 3),
          small(quality(item) + ' · ' + variantLine(item)),
          small(heading + (dim?.wheelbase ? ' · ' + length(dim.wheelbase, 1) + ' wheelbase' : ''))
        ),
        item.car.aliases?.length ? small('Related market name · ' + item.car.aliases.join(', ')) : '',
        ...(pack ? [packageControl(pack.id)] : []),
        row(...actions)
      );
    }
    refresh = paint;
    paint();
    dialog(
      'Vehicle selection',
      button('Back to results', show, 'inline'),
      label('Year and trim', index),
      panel
    );
  }
  search.field.onkeydown = (e) => {
    if (e.key === 'Enter' && view !== 'downloads' && container.childElementCount === 1)
      container.firstElementChild.click();
  };
  show();
  // A pending install can finish while browsing, after Back, or after close.
  // Recompute from the accepted catalog, without selecting a different vehicle.
  function changed(event) {
    if (!$('dialog').open || !$('dialogContent').querySelector('.libraryView, .librarySelection')) return;
    const searchActive = document.activeElement === search.field;
    library = modelIndex(info, rows, localModels.state);
    refresh();
    if (searchActive) return;
    const packageCard = [...container.children].find((node) => node.dataset.package === info.desktopModel);
    const target = event.detail ? '.libraryTrim button' : '.modelDownload button';
    if (list.isConnected) packageCard?.querySelector(target)?.focus({ preventScroll: true });
    else
      $('dialogContent')
        .querySelector(event.detail ? '.librarySelection .row button' : '.modelDownload button')
        ?.focus();
  }
  window.addEventListener('revision-model-change', changed);
  $('dialog').addEventListener('close', () => window.removeEventListener('revision-model-change', changed), {
    once: true,
  });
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
