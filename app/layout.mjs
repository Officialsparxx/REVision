import {
  $,
  info,
  div,
  button,
  small,
  txt,
  note,
  title,
  section,
  segment,
  check,
  status,
  select,
  label,
  details,
  length,
  number,
  list,
  sliderRow,
  dialog,
  closeDialog,
  fileButton,
  download,
  jsonFile,
  explain,
  preservePanel,
} from './ui.mjs';
import { project, vehicleKey, isSharedLayout, validateLayout, originsCsv, meshKey, chords } from './layout-core.mjs';
import { guardNote, matches, applies, wheelLayer, wheelScope } from './wheel.mjs';
import { layoutView } from './layout-view.mjs';
import { editPlate, plateTools } from './plate-editor.mjs';
import { addHardware, editLayer, importMesh, wheelEvidence } from './layout-dialogs.mjs';
import * as stage from './stage.mjs';

const sessions = new WeakMap();
const { hardware, hub } = info;
function fresh(key) {
  return project(key, applies(key, hub) ? [wheelLayer(hardware.parts, hub)] : []);
}
function stateFor(car,variant,body){
  if(!sessions.has(variant))sessions.set(variant,new Map());
  const byBody=sessions.get(variant);
  if(!byBody.has(body)){
    const key=vehicleKey(car,variant,body);
    byBody.set(body,{
      key,
      data: fresh(key),
      files: new Map(),
      past: [],
      selected: 0,
      isolated: false,
      guides: true,
      spread: 0,
    });
  }
  return byBody.get(body);
}
export function carryLayout(previous, car) {
  // Editing a personal vehicle creates a replacement record. Preserve its draft layout.
  const s = sessions.get(previous.variants[0])?.get(previous.variants[0].body);
  if (!s) return;
  const key = vehicleKey(car, car.variants[0]);
  sessions.set(car.variants[0],new Map([[key[4],{...s,key,data:project(key,s.data.layers),past:[]}]]));
}
const available = (s, item) => item.source.kind !== 'stl' || s.files.has(meshKey(item.source));
function retainUsed(s) {
  // Retain the most recent removed meshes for undo without keeping unlimited files in memory.
  const live = new Set();
  let budget = 1_200_000;
  for (const { layers } of [s.data, ...s.past.map((p) => p.data).reverse()]) {
    for (const { source } of layers) {
      if (source.kind !== 'stl') continue;
      const id = meshKey(source),
        file = s.files.get(id);
      if (!file || live.has(id) || file.triangles > budget) continue;
      live.add(id);
      budget -= file.triangles;
    }
  }
  for (const k of s.files.keys()) if (!live.has(k)) s.files.delete(k);
}
function ensureMatchingFiles(data, files) {
  for (const { source } of data.layers) {
    if (source.kind !== 'stl') continue;
    const file = files.get(meshKey(source));
    if (file && file.triangles !== source.triangles)
      throw Error('The stated STL triangle count does not match the file.');
  }
}
function patternSummary(layer) {
  const c = chords(layer);
  if (!c) return small('One part. Choose Edit layer to create a circular pattern.');
  return div(
    'stack',
    list([
      ['Bolt circle', layer.count + ' × ' + length(layer.pcd, 3)],
      ['Angular spacing', number(c.step) + '°'],
      ['Adjacent centers', length(c.adjacent, 3)],
      layer.count > 3 ? ['Farthest centers', length(c.farthest, 3)] : null,
    ]),
    layer.count % 2 === 1 ? small('With an odd part count, no two centers are diametrically opposite.') : null
  );
}
function pose(layer) {
  return details(
    'Position & orientation',
    list([
      ['Origin XYZ', layer.position.map((v) => number(v, 5)).join(', ') + ' mm'],
      ['Rotation XYZ', layer.rotation.map((v) => number(v, 5)).join(', ') + '°'],
      layer.count > 1 ? ['First center', number(layer.angle) + '° from +X'] : null,
      ...(layer.source.kind === 'plate'
        ? [['Source', 'Local plate design · mm']]
        : [['Source', layer.source.kind === 'stl' ? 'Local STL · ' + layer.source.unit : layer.source.id],
           ['SHA-256', layer.source.hash.slice(0, 16) + '…']]),
    ]),
    layer.note ? small(layer.note) : null,
    small(
      'The project has its own origin. Saved coordinates refer to part origins in the assembled state. They do not locate a part on the vehicle.'
    )
  );
}
export function startLayout(car,variant,jump,body=variant.body){
  const s = stateFor(car,variant,body),
    panel = $('inspector'),
    dock = $('dock');
  function render() {
    preservePanel(panel, () => startLayout(car,variant,jump,body));
  }
  function choose(i) {
    s.selected = i;
    render();
  }
  function change(layers, index, file, isolate = false) {
    const data = validateLayout(project(s.key, layers), s.key, hardware.parts);
    data.layers = layers.map((l) => guardNote(l, s.key, hub));
    const cache = new Map(s.files);
    if (file) cache.set(meshKey(file), file);
    ensureMatchingFiles(data, cache);
    s.past.push({ data: s.data, index: s.selected, isolated: s.isolated });
    if (s.past.length > 20) s.past.shift();
    s.files = cache;
    s.isolated = isolate;
    s.data = data;
    s.spread = 0;
    retainUsed(s);
    choose(Math.max(0, Math.min(index, layers.length - 1)));
    if (file || layers.length !== s.past.at(-1).data.layers.length) $('viewer').scrollTop = 0;
  }
  function undo() {
    const prev = s.past.pop();
    if (!prev) return;
    s.data = prev.data;
    s.isolated = prev.isolated;
    s.spread = 0;
    retainUsed(s);
    choose(prev.index);
  }
  const { layers } = s.data,
    index = s.selected,
    draft = layers[index];
  const hasWheel = applies(s.key, hub),
    matched = matches(draft, s.key, hub);
  const scope = wheelScope(draft, s.key, hub);
  const examples =
    hasWheel &&
    layers.length === 1 &&
    matched &&
    draft.position.every((v) => !v) &&
    draft.rotation.every((v) => !v);
  const missing = layers.filter((p) => !available(s, p));
  if (!draft?.visible || layers.length < 2 || !available(s, draft)) s.isolated = false;
  const visible = layers.filter((p, i) => p.visible && available(s, p) && (!s.isolated || i === index));
  const instances = visible.reduce((total, p) => total + p.count, 0);
  const add = (p, file) => change([...layers, p], layers.length, file, examples && p.source.kind === 'plate');
  const update = (p) =>
    change(
      layers.map((l, i) => (i === index ? p : l)),
      index, undefined, s.isolated
    );
  const duplicate = button('Duplicate', () => {
    try {
      add({ ...draft, label: draft.label.slice(0, 58) + ' copy' });
    } catch (e) {
      explain(e);
    }
  });
  const undoBtn = button('Undo', undo, 'inline');
  undoBtn.disabled = !s.past.length;
  const hardwareBtn = () => button('Add hardware', () => addHardware(add), 'minor', 'plus');
  const stlBtn = () => button('Import STL', () => importMesh((file, p) => add(p, file)));
  function reattach(file) {
    const cache = new Map(s.files);
    cache.set(meshKey(file), file);
    ensureMatchingFiles(s.data, cache);
    s.files = cache;
    render();
  }
  const stem =
    'REVision-' +
    [car.year, car.make, car.model, variant.trim, body, 'layout']
      .join('-')
      .replace(/[^a-z0-9-]+/gi, '-')
      .slice(0, 90);
  const opener = fileButton('Open layout', '.json,application/json', 150000, async (file) => {
    let record;
    try {
      record = JSON.parse(await file.text());
    } catch {
      throw Error('Choose a valid layout JSON file.');
    }
    if (!opener.isConnected) return;
    if(isSharedLayout(record,car,variant,body)){
      validateLayout(record,vehicleKey(car,variant),hardware.parts);
      dialog('Choose the body style',
        txt('This older layout covers more than one body style. The selected car is the '+body.toLowerCase()+'. Check the donor before reusing dimensions.'),
        small('Opening a copy replaces the current '+body.toLowerCase()+' layout in this session. The original file is unchanged.'),
        button('Use with this '+body.toLowerCase(),()=>{
          if(!opener.isConnected)return;
          try{change(record.layers,0);closeDialog();}catch(error){explain(error);}
        },'primary'),button('Cancel',closeDialog));
      return;
    }
    validateLayout(record, s.key, hardware.parts);
    change(record.layers, 0);
  });
  const saver = button('Save layout', () => jsonFile(stem + '.json', s.data), 'primary', 'download');
  const csv = button('Export origins CSV', () =>
    download(stem + '-origins-mm.csv', originsCsv(s.data), 'text/csv')
  );
  csv.disabled = !layers.length;
  const reset = button(
    hasWheel ? 'Restore wheel example' : 'Clear layers',
    () => {
      dialog(
        'Replace current layout?',
        txt(
          'Save the current layout first if you want to keep it. Restoring a removed STL layer requires its original file.'
        ),
        button(
          hasWheel ? 'Use wheel example' : 'Clear layout',
          () => {
            change(fresh(s.key).layers, 0);
            closeDialog();
          },
          'primary'
        ),
        button('Cancel', closeDialog)
      );
    },
    'inline'
  );
  const head = section(
    div(
      'spread',
      button('← Back to vehicle', () => jump('garage'), 'inline'),
      undoBtn
    ),
    div('spread', title('Parts layout'), status(instances + ' visible')),
    button('Create a part', () => editPlate(add), 'primary', 'plus'),
    div('grid2', hardwareBtn(), stlBtn()),
    small('Private to this session. Save your work locally before closing.'),
    layers.length
      ? label(
          'Active layer',
          select(
            'Active layer',
            layers.map((p, i) => [
              i,
              i + 1 + ' · ' + p.label + (!available(s, p) ? ' · missing' : !p.visible ? ' · hidden' : ''),
            ]),
            index,
            (v) => choose(Number(v))
          )
        )
      : null,
    layers.length > 1 && draft.visible && available(s, draft)
      ? segment('Layer view', [['all','Visible layers'],['solo','Isolate layer']], s.isolated?'solo':'all', v=>{
          s.isolated = v === 'solo';
          s.spread = 0;
          render();
        })
      : null,
    missing.length
      ? note(
          (missing.length === 1 ? 'One layer needs' : 'There are ' + missing.length + ' layers that need') +
            ' a local STL. Select a missing layer to reattach its file.',
          true
        )
      : null
  );
  const blocks = [head];
  if (draft) {
    const file = draft.source.kind === 'stl' && s.files.get(meshKey(draft.source));
    blocks.push(
      section(
        div(
          'spread',
          title('Placement', 3),
          check('Visible', draft.visible, (v) => update({ ...draft, visible: v }))
        ),
        !available(s, draft)
          ? button('Reattach STL', () => importMesh(reattach, draft.source), 'primary')
          : file
            ? small(
                'STL · ' +
                  file.max.map((v, k) => number(v - file.min[k], 4)).join(' × ') +
                  ' mm · ' +
                  number(file.triangles) +
                  ' triangles'
              )
            : null,
        draft.source.kind === 'plate' ? plateTools(draft, update) : null,
        patternSummary(draft),
        button('Edit layer', () => editLayer(draft, update), 'primary', 'edit'),
        scope ? button('Hub dimensions & sources', wheelEvidence, 'inline') : null,
        scope ? (matched ? small(scope) : note(scope, true)) : null,
        pose(draft),
        div(
          'grid2',
          duplicate,
          button('Remove', () =>
            change(
              layers.filter((_, i) => i !== index),
              index
            )
          )
        )
      )
    );
  }
  if (instances > 1)
    blocks.push(
      section(
        sliderRow('Separate parts', s.spread, (v) => {
          s.spread = v;
          stage.updatePose();
        }),
        button(
          'Reassemble',
          () => {
            s.spread = 0;
            render();
          },
          'inline'
        ),
        small('Display spacing is temporary. The ruler and guides return when reassembled.')
      )
    );
  blocks.push(
    section(
      title('Local files', 3),
      div('grid2', saver, opener),
      csv,
      small(
        'Layout JSON includes editable designs, part references, positions and notes. Keep original STL files for reattachment. The CSV includes all assembled origins, even hidden layers.'
      ),
      note(
        'This is a local coordinate study. A part is not mounted on the car. Measure the mating geometry before relying on a placement.'
      ),
      reset
    )
  );
  panel.replaceChildren(...blocks);
  const guide = draft?.count > 1 && draft.visible && available(s, draft);
  dock.replaceChildren();
  if (guide)
    dock.append(
      segment(
        'Construction lines',
        [
          ['on', 'Guides'],
          ['off', 'Parts only'],
        ],
        s.guides ? 'on' : 'off',
        (v) => {
          s.guides = v === 'on';
          stage.update(true, true);
        },
        true
      )
    );
  $('eyebrow').textContent = car.year + '   /   ' + car.make + ' ' + car.model + '   /   Parts layout';
  $('subject').textContent = examples ? 'Front wheel pattern' : draft?.label || 'New layout';
  $('subtitle').textContent = examples
    ? '513121 hub   ·   611-964.1 nut   ·   Projected dimensions'
    : variant.trim + '   ·   '+body+(s.isolated?'   ·   Isolated layer':'   ·   Relative placement')+'   ·   Independent of the vehicle model';
  $('legend').textContent = '';
  if (visible.length)
    stage.show(
      'layout',
      ['hardware'],
      (_, buffer) => layoutView(s, buffer),
      stage.partViews,
      guide ? 'above' : 'detail'
    );
  else
    stage.placeholder(
      div('eyebrow', 'Independent coordinate system'),
      title(
        missing.length ? 'Attach your mesh' : layers.length ? 'All layers hidden' : 'Start a parts layout'
      ),
      txt(
        missing.length
          ? 'The original mesh stays on your device. Select a missing layer and choose its file.'
          : layers.length
            ? 'Check Visible in the selected layer.'
            : 'Create a part, add hardware or import your own STL. Define other parts relative to the origin.'
      )
    );
}
