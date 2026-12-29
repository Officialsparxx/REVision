import {
  $,
  el,
  ico,
  info,
  div,
  section,
  button,
  segment,
  label,
  select,
  small,
  sliderRow,
  check,
  details,
  links,
  list,
  length,
  download,
  jsonFile,
  explain,
  preservePanel,
  note,
  title,
  txt,
} from '../ui.mjs';
import * as stage from '../stage.mjs';
import { engineDownload } from '../model-downloads.mjs';
import { engines, systems, validateSeries } from './assembly.mjs';
import { transmissionInfo, transmissionLabel } from './driveline.mjs';
import { initialStudy, changeEngine, inspect, referenceFile } from './inspection.mjs';
import { enginePicker } from './picker.mjs';
import { engineScene, exportEngine, cameraViews } from './scene.mjs';
import { closeRoute, routeEditor } from './path-editor.mjs';
import { comparisonStudio } from './comparison-studio.mjs';

const state = initialStudy();
let meta, view, comparison;
const names = {
  lead: 'Lead',
  loom: 'Harness',
  hose: 'Hose',
  signal: 'Electrical branch',
  tube: 'Tube',
  cable: 'Cable',
};
const evidence = { diagram: 'Service diagram', estimate: 'Estimated', schematic: 'Schematic' };
const purpose = { host: 'Riviera installation', engine: 'Engine', transmission: 'Transmission' };
const showPart = (id) => meta.components[id].name;

function repaint(refit = true) {
  preservePanel($('inspector'), render);
  if (stage.showing('series')) stage.update(true, refit);
}
function choose(id, fromMesh = false) {
  if (!id && (!state.part || state.focus !== 'context') && fromMesh) return;
  if (id && !view.power.ids.has(id)) return;
  if (id && !view.pool.includes(id)) state.system = 'all';
  if (state.part === id && fromMesh) return;
  const refit = state.focus !== 'context';
  state.part = id;
  if (!id) state.focus = 'context';
  repaint(refit);
  if (fromMesh && id && !$('inspector').hidden && $('inspector').clientHeight > 0) {
    const panel = $('inspector'),
      record = panel.querySelector('.engineRecord');
    if (
      record &&
      panel.scrollHeight > panel.clientHeight &&
      record.getBoundingClientRect().top > panel.getBoundingClientRect().bottom - 100
    )
      panel.scrollTop += record.getBoundingClientRect().top - panel.getBoundingClientRect().top - 88;
  }
}

function runDetails(r) {
  return div(
    'stack',
    list([
      ['Connection basis', evidence[r.evidence]],
      ['Model diameter', length(r.odMM, 1)],
      ['Modeled path', '≈ ' + length(Math.round(r.lengthMM), 0)],
    ]),
    ...r.ends.map((k, i) => {
      const port = meta.ports[k],
        owner = port.part;
      return div(
        'enginePort',
        el('b', '', i ? 'B' : 'A'),
        div(
          '',
          el('strong', '', port.name),
          !owner
            ? small('Model ends here')
            : view.power.ids.has(owner)
              ? button(showPart(owner), () => choose(owner), 'inline')
              : small('Beyond this selection · ' + showPart(owner))
        )
      );
    }),
    state.spread
      ? small('Reassemble to see endpoint labels.')
      : check('Mark both ends', state.labels, (value) => {
          state.labels = value;
          stage.update();
        }),
    small('Bends and endpoint positions are estimates. Do not use the path as a cut length.')
  );
}

function record() {
  const id = state.part;
  if (!id) return small('Select a surface to see the part, its connections and the sources behind it.');
  const p = meta.components[id],
    run = meta.routes[id];
  const focus = [
    ['context', 'In context'],
    ['solo', 'Isolate'],
  ];
  if (view.neighbors.length) focus.push(['linked', 'Connected']);
  const card = div(
    'engineRecord',
    div(
      'spread',
      div(
        'eyebrow',
        (p.use === 'transmission' ? transmissionLabel(view.power) : systems[p.system]) +
          ' / ' +
          (names[run?.role] || purpose[p.use])
      ),
      button('Clear', () => choose(''), 'inline')
    ),
    title(p.name, 3),
    segment('Part view', focus, state.focus, (id) => {
      state.focus = id;
      repaint();
    }),
    run ? routeEditor(meta, state, repaint, () => stage.updatePose()) : null,
    txt(p.summary, 'small'),
    run ? runDetails(run) : null,
    view.neighbors.length
      ? details(
          'Connections · ' + view.neighbors.length,
          small(
            'Related components and runs. These links do not specify mechanical fit or electrical pinouts.'
          ),
          ...view.neighbors.map((k) => button(showPart(k), () => choose(k), 'inline'))
        )
      : null,
    details(
      'Sources · ' + p.refs.length,
      links(
        p.refs.map((k) => {
          const source = meta.sources[k];
          return [source.label, source.url, source.kind + ' · ' + source.host];
        })
      )
    )
  );
  return card;
}

function drivelineDetails() {
  const t = transmissionInfo(view.power);
  if (!t?.rpo) return null;
  const right = meta.components['cvRight' + state.engine],
    left = meta.components.cvLeft;
  const source = meta.sources[t.source];
  function inspectSet(key) {
    Object.assign(state, { system: key, part: '', focus: 'context' });
    repaint();
  }
  return details(
    transmissionLabel(view.power) + ' · Driveline',
    list([
      ['Drive / driven teeth', t.teeth.join(' / ')],
      ['Housing', t.extension],
      ['Output speed wheel', t.speedTeeth + ' teeth'],
      ['Left, compressed', length(left.compressedMM, 0)],
      ['Right, compressed', length(right.compressedMM, 0)],
      ['Inboard splines, L / R', left.splines + ' / ' + right.splines],
      ['Wheel splines, L / R', left.wheelSplines + ' / ' + right.wheelSplines],
    ]),
    small(
      'Axle lengths are supplier references. The displayed extension and joint angles are estimates. No plunge, steering or suspension travel has been validated.'
    ),
    ...['gearcase', 'outputs', 'rotary', 'shaft', 'atControls', 'atCooling'].map((key) =>
      button(view.bySystem.get(key).label, () => inspectSet(key), 'inline')
    ),
    links([[source.label, source.url, source.kind + ' · ' + source.host]])
  );
}

function evidencePanel() {
  const { ignition, steering, rotating, upperL36, pulley } = meta.checks;
  const rotatingPart = rotating[state.engine],
    drive = pulley[state.pulley];
  return details(
    'Dimensions and evidence',
    small(
      'The service and part references support selected shapes, numbers and connections. Mounts and operating clearances remain unverified.'
    ),
    list([
      ['Firing order', ignition.sparkOrder.join('–')],
      ['Coil pairs', ignition.pairs.map((pair) => pair.join('/')).join(' · ')],
      ['Piston pin study', length(rotatingPart.pinDia, 2)],
      ['Pin to crown', length(rotatingPart.pinCenterToCrown, 2)],
      state.engine === 'L36'
        ? ['Upper intake reference', length(upperL36.nominal, 1)]
        : ['Pulley diameter', length(drive.outerMM, 2)],
      state.engine === 'L67' && ['Belt path study', '≈ ' + length(Math.round(drive.length), 0)],
    ]),
    small(
      'Piston references vary by application. A modeled belt path does not determine a replacement size.'
    ),
    ...(state.bay
      ? [
          title('Steering line lengths', 3),
          ...Object.entries(steering).map(([key, v]) =>
            div(
              'stack',
              small(v.supplier + ' ' + v.number + ' · ' + key),
              list([
                ['Listed', length(v.listedMM, 0)],
                ['Modeled', '≈ ' + length(Math.round(v.modeledMM), 0)],
              ])
            )
          ),
          small('Used to shape the paths. These lengths are not independent checks of the bends.'),
        ]
      : [])
  );
}
function downloads() {
  const { power, visible } = view;
  const { engine, pulley, host } = power;
  const file = [
    'REVision',
    engine,
    host ? 'Riviera' : 'Engine',
    engine === 'L67' ? 'p' + pulley : '',
    state.focus === 'context' ? state.system : state.part,
    state.focus === 'linked' ? 'connected' : '',
  ]
    .filter(Boolean)
    .join('-');
  return details(
    'Use in Blender or CAD',
    small(
      'Visible parts use assembled coordinates even when separated. The GLB contains editable meshes. Centers and references are available separately in millimetres.'
    ),
    button(
      state.design ? 'Download reference GLB' : 'Download visible GLB',
      () => {
        try {
          download(file + '.glb', exportEngine(stage.visibleAssembly('series'), view), 'model/gltf-binary');
        } catch (err) {
          explain(err);
        }
      },
      'minor',
      'download'
    ),
    button(
      'Save sources and paths',
      () => jsonFile(file + '-reference.json', referenceFile(power, visible)),
      'minor',
      'book'
    )
  );
}

function render() {
  view = inspect(meta, state);
  if (state.design && (state.design.data.engine !== state.engine || state.design.data.id !== state.part))
    closeRoute(state);
  const { engine, cover, bay, pulley, part, spread } = state;
  const drive = meta.checks.pulley[pulley];
  $('eyebrow').replaceChildren('1997 BUICK RIVIERA', el('span', 'level', ' / Series II study'));
  $('subject').replaceChildren(el('span', 'year', '3800 '), engine);
  $('subtitle').textContent = part
    ? showPart(part) +
      (state.design
        ? ' · Local route'
        : meta.routes[part] && view.visible.size > 1
          ? ' · Trace through surfaces'
          : '')
    : [
        engines[engine],
        view.label,
        view.visible.size + ' parts',
        engine === 'L67' && pulley !== '38' ? drive.inches + ' in study' : '',
      ]
        .filter(Boolean)
        .join(' · ');
  $('legend').textContent = '';
  $('dock').replaceChildren(
    segment(
      'Assembly scope',
      [
        ['bare', 'Engine'],
        ['bay', 'Riviera bay'],
      ],
      bay ? 'bay' : 'bare',
      (id) => {
        state.bay = id === 'bay';
        repaint();
      },
      true
    ),
    button(
      spread ? 'Reassemble' : 'Explode',
      () => {
        state.spread = state.spread ? 0 : 80;
        repaint();
      },
      'minor',
      spread ? 'reset' : 'split'
    )
  );
  const controls = section(
    div(
      'spread',
      title('Assembly', 3, 'cube'),
      button(
        'Reset',
        () => {
          closeRoute(state);
          Object.assign(state, initialStudy(engine));
          repaint();
        },
        'inline',
        'reset'
      )
    ),
    info.geometry.study
      ? button(
          'Compare 3800 builds',
          () => startEngine({ build: engine === 'L67' ? 'l67-v' : 'l36' }),
          'minor',
          'cube'
        )
      : null,
    segment(
      'Engine version',
      [
        ['L67', 'L67 · SC'],
        ['L36', 'L36 · NA'],
      ],
      engine,
      (id) => {
        changeEngine(state, id);
        repaint();
      }
    ),
    engineDownload(),
    engine === 'L67'
      ? label(
          'Supercharger drive',
          select(
            'Supercharger drive',
            [
              ['38', '3.8 in · Stock reference'],
              ['34', '3.4 in · Modular study'],
              ['28', '2.8 in · Modular study'],
            ],
            pulley,
            (value) => {
              state.pulley = value;
              repaint(false);
            }
          )
        )
      : null,
    engine === 'L67' && pulley !== '38'
      ? small('Comparison only. Belt tension, fueling and boost limits have not been evaluated.')
      : null,
    check('Engine cover', cover, (show) => {
      state.cover = show;
      repaint();
    }),
    sliderRow('Separate parts', spread, (v) => {
      const toggled = Boolean(v) !== Boolean(state.spread);
      state.spread = v;
      stage.updatePose();
      if (!toggled) return;
      const action = $('dock').lastElementChild;
      action.replaceChildren(ico(v ? 'reset' : 'split'), v ? 'Reassemble' : 'Explode');
      const card = $('inspector').querySelector('.engineRecord');
      if (card && meta.routes[state.part]) card.replaceWith(record());
    }),
    bay
      ? small(
          view.power.transmission
            ? transmissionLabel(view.power) + ' and vehicle runs. Body and chassis are in Garage.'
            : 'Includes vehicle runs. Standard 4T65-E omitted.'
        )
      : null
  );
  const panel = section(
    div('spread', title('Inspect', 3, 'eye'), el('span', 'small', view.routesShown + ' runs shown')),
    drivelineDetails(),
    enginePicker(view, state, choose, repaint),
    record()
  );
  $('inspector').replaceChildren(
    controls,
    panel,
    section(
      downloads(),
      evidencePanel(),
      note('Estimated installation. Inspect each part’s references before using its geometry.')
    )
  );
}
export function startEngine(id) {
  meta = info.geometry.series;
  const requestedStudy = id ? typeof id === 'object' : !!comparison;
  try {
    if (id && typeof id === 'object') {
      closeRoute(state);
      comparison = null;
      comparison = comparisonStudio(id, () => {
        comparison = null;
        startEngine();
      });
    } else if (id) comparison = null;
    if (comparison) return comparison();
    validateSeries(info.geometry);
    if (id) {
      closeRoute(state);
      Object.assign(state, initialStudy(id));
    }
    render();
    stage.show(
      'series',
      ['series'],
      (lib) =>
        engineScene(
          lib,
          state,
          () => view,
          (part) => choose(part, true)
        ),
      cameraViews
    );
  } catch (err) {
    const reason = requestedStudy ? '3800 comparison unavailable' : 'Series II unavailable';
    $('subject').textContent = reason;
    for (const k of ['eyebrow', 'subtitle', 'legend']) $(k).replaceChildren();
    $('inspector').replaceChildren(
      section(
        title('Engine unavailable', 3),
        requestedStudy ? button('Series II study', () => startEngine(state.engine), 'minor') : null
      )
    );
    $('dock').replaceChildren();
    stage.placeholder(title(reason), small(err.message));
  }
}
