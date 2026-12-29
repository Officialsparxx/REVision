import {
  $,
  button,
  check,
  details,
  div,
  download,
  el,
  explain,
  fileButton,
  ico,
  info,
  jsonFile,
  label,
  length,
  links,
  list,
  note,
  preservePanel,
  section,
  segment,
  select,
  sliderRow,
  small,
  title,
  txt,
} from '../ui.mjs';
import * as stage from '../stage.mjs';
import {
  buildPair,
  choices,
  combinations,
  coverAvailable,
  initialBuild,
  railNames,
  readBuild,
  readPair,
  stackNames,
  throttleNames,
} from './combinations.mjs';
import { inspectPower, initialStudy } from './inspection.mjs';
import { enginePicker } from './picker.mjs';
import { cameraViews, engineScene } from './scene.mjs';
import { selectBuild, prepareComparison } from './study-parts.mjs';
import { buildGLB, buildReference } from './study-export.mjs';
import { pairedView } from './paired-view.mjs';
import { railCaption } from './rail-check.mjs';

const names = (keys, labels) => keys.map((id) => [id, labels[id]]);
const pulleyName = (code) =>
  code === 'press' ? '3.8 in · Press-fit reference' : Number(code) / 100 + ' in · Modular';
const sourceLinks = (meta, refs) =>
  links(
    refs.map((k) => {
      const s = meta.sources[k];
      return [s.label, s.url, s.locator || s.kind + ' · ' + s.host];
    })
  );
const focusOptions = [
  ['context', 'In context'],
  ['solo', 'Isolate'],
];
const scopeLabels = {
  proxy: 'Reference proxy',
  concept: 'Concept',
  route: 'Reference route',
  estimate: 'Estimated',
};
function partRecord({ power, neighbors }, state, choose, repaint) {
  const p = power.meta.components[state.part];
  if (!p) return small('Select a part in the model to isolate it and see its references.');
  return div(
    'engineRecord',
    div(
      'spread',
      div('eyebrow', scopeLabels[p.scope] || 'Reference'),
      button('Clear', () => choose(''), 'inline')
    ),
    title(p.name, 3),
    segment(
      'Part view',
      neighbors.length ? [...focusOptions, ['linked', 'Connected']] : focusOptions,
      state.focus,
      (id) => {
        state.focus = id;
        repaint();
      }
    ),
    txt(p.summary, 'small'),
    p.evidence
      ? div(
          'studyMeasures',
          ...p.evidence.map((e) =>
            div(
              '',
              div('spread', el('strong', '', e.feature), el('b', '', String(e.value) + ' ' + e.unit)),
              small(e.status + ' · ' + e.note)
            )
          )
        )
      : null,
    p.cad
      ? small(
          'Checked concept solid · ' +
            [...new Set(p.cad.map((c) => c.id))].join(', ') +
            '. Mounting dimensions remain estimates.'
        )
      : null,
    details('Part sources · ' + p.refs.length, sourceLinks(power.meta, p.refs))
  );
}
function comparisonRows(summary) {
  const { drive, stack, donor, throttle, base, upper, fuel } = summary;
  return [
    ['Short block', base],
    ['Application', donor || 'Series II reference'],
    ['Induction', upper],
    ['Throttle', throttle],
    ['Pressure sensors', summary.sensors],
    ['Fuel', fuel],
    ['Injectors', summary.injectors],
    ['Injector seats', summary.injectorLocation],
    ['Oil pan', summary.pan],
    ['Pulley', drive ? drive.inches + ' in ' + (drive.modular ? 'modular' : 'press-fit') : '—'],
    ['Stack', stack || '—'],
    ['Cover', summary.cover ? 'Shown' : 'Removed'],
  ];
}
function difference(a, b) {
  const rows = comparisonRows(a),
    other = comparisonRows(b);
  const changed = rows.filter(([, v], i) => v !== other[i][1]);
  return details(
    'Compare A and B · ' + changed.length + (changed.length === 1 ? ' difference' : ' differences'),
    changed.length
      ? div(
          'studyDifferences',
          ...rows.flatMap(([label, value], i) =>
            value === other[i][1]
              ? []
              : [div('', el('strong', '', label), small('A   ' + value), small('B   ' + other[i][1]))]
          )
        )
      : small('Both slots have the same setup. Change either slot to compare.'),
    small(
      'The comparison uses the same camera. Switch A and B to check differences from your current angle.'
    ),
    a.base !== b.base && a.service.rod === b.service.rod
      ? small(
          'Both service catalogs list piston ' +
            a.service.piston +
            ' and rod ' +
            a.service.rod +
            '. A shared replacement can cover several production revisions. The internal views use the Series II reference.'
        )
      : null
  );
}
function comparisonFacts(power) {
  const { drive, donor, riseMM } = power.comparison;
  const early = power.config.donor.startsWith('2004-');
  return details(
    'Evidence and limits',
    list([
      ['Base', power.comparison.base],
      ['Application', donor || 'Series II reference'],
      ['Controls', power.comparison.throttle],
      ['Fuel', power.comparison.fuel],
      ['Injectors', power.comparison.injectors],
      ['Injector seats', power.comparison.injectorLocation],
      ['Service piston', power.comparison.service.piston],
      ['Service rod', power.comparison.service.rod],
      ['Pan study', power.comparison.pan],
      donor && power.config.throttle === 'etc' && ['Throttle listing', early ? '12582615' : '19420718'],
      drive && ['Nominal diameter', length(drive.outerMM, 2)],
      drive && ['Stack rise', length(riseMM, 2)],
      drive && ['Belt path', '≈ ' + length(Math.round(drive.length), 0)],
      drive && ['Blower wrap', '≈ ' + drive.wrap.toFixed(1) + '°'],
    ]),
    drive
      ? small(
          'Reference pulleys use fixed guide and tensioner positions. No belt number, boost or safe operating range is implied.'
        )
      : null,
    small(
      'Standalone surface study. The original 1997 Riviera geometry supplies context. Vehicle mounts, plumbing, wiring, fuel pressure, fasteners and operating clearances require separate checks.'
    ),
    donor
      ? small(
          'Piston and rod service references overlap the Series II listings. Check original production revisions, oil pan, seals and throttle connector on the actual engine.'
        )
      : null,
    sourceLinks(power.meta, power.refs)
  );
}

function railReport(power) {
  const { crossings, evidence } = power.review;
  const name = (id) => power.meta.components[id].name;
  return div(
    'stack',
    note(
      crossings.length
        ? 'Cyan dots mark sampled crossings, including points behind visible surfaces. Separation or isolation hides the marks.'
        : 'No crossing was sampled on these selected surfaces. Clearance is unknown.'
    ),
    ...crossings.map(({ rail, casting }) => small(name(rail) + ' × ' + name(casting))),
    small(evidence.scope),
    details('How this was checked', small(evidence.method))
  );
}

function startPair(library, request) {
  if (request.build === 'pair' || request.pair != null) {
    if (request.build !== 'pair' || request.donor || !request.pair || request.pair.length > 8192)
      throw Error('Invalid 3800 comparison link.');
    return readPair(library, JSON.parse(request.pair));
  }
  const first = initialBuild(library, request.build, request.donor);
  const second = { l32: 'l67-v', l36: 'l36-v', l26: 'l26-v', l67: 'l67-v' }[first.build] || 'l32';
  return { A: first, B: initialBuild(library, second, second === 'l26-v' ? first.donor : '') };
}

export function comparisonStudio(request, back) {
  const library = prepareComparison(info.geometry, info.fleet.cars);
  let slots = startPair(library, request);
  const state = initialStudy();
  let active = 'A',
    view,
    powers,
    undo;
  function repaint(refit = true) {
    preservePanel($('inspector'), render);
    if (stage.showing('combinations')) stage.update(true, refit);
  }
  function resetPart() {
    state.part = '';
    state.focus = 'context';
  }
  function choose(id, mesh = false) {
    if (id && !view.power.ids.has(id)) return;
    if (mesh && ((!id && state.focus !== 'context') || id === state.part)) return;
    if (id && !view.pool.includes(id)) state.system = 'all';
    const refit = state.focus !== 'context';
    state.part = id;
    if (!id) resetPart();
    repaint(refit);
    if (id && mesh) {
      const card = $('inspector').querySelector('.engineRecord');
      if (card)
        $('inspector').scrollTop +=
          card.getBoundingClientRect().top - $('inspector').getBoundingClientRect().top - 76;
    }
  }
  function switchSlot(next) {
    if (next === active) return;
    active = next;
    repaint(!view.peer);
  }
  function change(next, reset = false) {
    selectBuild(library, next);
    slots[active] = next;
    if (undo?.pair || undo?.slot === active) undo = null;
    if (reset) {
      resetPart();
      state.system = 'all';
      state.spread = 0;
    }
    repaint();
  }
  function replacePair(pair, slot = 'A', restoring = false) {
    selectBuild(library, pair.A);
    selectBuild(library, pair.B);
    undo = restoring ? null : { pair: slots, active };
    slots = pair;
    active = slot;
    resetPart();
    state.system = 'all';
    state.spread = 0;
    repaint();
  }
  function edit(key, value) {
    const next = { ...slots[active], [key]: value };
    if (key === 'build') {
      const donor = choices(library, value).donors.some((d) => d.id === next.donor) ? next.donor : '';
      change(initialBuild(library, value, donor), true);
      return;
    }
    if (key === 'stack' && !choices(library, next.build, value).rails.includes(next.rail))
      next.rail = 'standard';
    if (!coverAvailable(next)) next.cover = false;
    change(next);
  }
  function optionsPanel() {
    const c = slots[active];
    const { throttles, pulleys, stacks, sc, rails, donors } = choices(library, c.build, c.stack);
    const other = active === 'A' ? 'B' : 'A';
    const field = (name, key, options) =>
      label(
        name,
        select(name, options, c[key], (v) => edit(key, v))
      );
    const { warnings, notes, drive, riseMM } = view.power.comparison;
    const summary = drive
      ? [
          ['Pulley', length(drive.outerMM, 2)],
          ['Rise', length(riseMM, 2)],
          ['Belt path', '≈ ' + length(Math.round(drive.length), 0)],
        ]
      : null;
    return section(
      div('spread', title('3800 builds', 2), button('Series II study', back, 'inline')),
      segment(
        'Build slot',
        ['A', 'B'].map((id) => [id, id + ' · ' + combinations[slots[id].build].title.split(' · ')[0]]),
        active,
        switchSlot
      ),
      div(
        'spread',
        button('Side by side', () => pairedView([powers.A, powers.B], state), 'inline', 'layers'),
        undo?.slot === other
          ? button(
              'Undo copy to ' + other,
              () => {
                slots[other] = undo.before;
                undo = null;
                repaint();
              },
              'inline'
            )
          : button(
              'Copy ' + active + ' to ' + other,
              () => {
                undo = { slot: other, before: slots[other] };
                slots[other] = { ...c };
                repaint(false);
              },
              'inline'
            )
      ),
      div(
        'studyPreset',
        field(
          'Engine combination',
          'build',
          Object.entries(combinations).map(([id, s]) => [id, s.title])
        ),
        small('Choosing a preset resets the options in ' + active + '.')
      ),
      donors.length
        ? field(
            'US Grand Prix · base application',
            'donor',
            donors.map((d) => [d.id, d.title])
          )
        : null,
      small(notes),
      throttles.length > 1 ? field('Throttle and meter', 'throttle', names(throttles, throttleNames)) : null,
      sc
        ? field(
            'Pulley',
            'pulley',
            pulleys.map((k) => [k, pulleyName(k)])
          )
        : null,
      sc ? field('Blower stack', 'stack', names(stacks, stackNames)) : null,
      sc ? field('Fuel rail', 'rail', names(rails, railNames)) : null,
      coverAvailable(c) ? check('Engine cover · reference', c.cover, (v) => edit('cover', v)) : null,
      summary
        ? div('studyReadouts', ...summary.map(([k, v]) => div('', small(k), el('strong', '', v))))
        : null,
      warnings.length
        ? div('studyWarnings', ...warnings.map((w, i) => (i === 0 ? note(w, true) : small(w))))
        : null,
      view.power.review && state.system !== 'railCheck'
        ? button(
            'Rail surface check',
            () => {
              state.system = 'railCheck';
              state.spread = 0;
              resetPart();
              repaint();
            },
            'inline',
            'eye'
          )
        : null,
      difference(powers.A.comparison, powers.B.comparison)
    );
  }
  function downloads() {
    const { config, recipe } = view.power;
    const file = [
      'REVision',
      '3800-concept',
      config.build,
      config.donor,
      config.throttle,
      config.pulley,
      config.stack,
      config.rail,
      config.cover ? 'covered' : '',
    ]
      .filter(Boolean)
      .join('-');
    const selection = state.focus === 'context' ? state.system : state.part;
    const save = () => {
      try {
        download(
          file + '-' + selection + '.glb',
          buildGLB(stage.visibleAssembly('combinations'), view),
          'model/gltf-binary'
        );
      } catch (err) {
        explain(err);
      }
    };
    function open(caption, apply) {
      const target = fileButton(caption, '.json', 8192, async (f) => {
        const data = JSON.parse(await f.text());
        if (!target.isConnected || !stage.showing('combinations'))
          throw Error('Reopen the intended build slot first.');
        apply(data);
      });
      return target;
    }
    return section(
      title('Your builds', 3, 'layers'),
      div(
        'grid2',
        button('Save build', () => jsonFile(file + '.json', recipe), 'minor', 'download'),
        open('Open build', (data) => change(readBuild(library, data), true)),
        button(
          'Save pair',
          () =>
            jsonFile(
              'REVision-3800-' + slots.A.build + '-and-' + slots.B.build + '.json',
              buildPair(library, slots)
            ),
          'minor',
          'download'
        ),
        open('Open pair', (data) => replacePair(readPair(library, data)))
      ),
      undo?.pair
        ? button('Restore previous pair', () => replacePair(undo.pair, undo.active, true), 'inline')
        : null,
      small(
        'Open build changes the active slot. Open pair replaces both A and B. Files contain choices and model revisions.'
      ),
      details(
        'Export visible parts',
        small(
          'GLB preserves the selected parts and stack height in assembled coordinates. Display separation is excluded.'
        ),
        button('Download concept GLB', save, 'minor', 'download'),
        button(
          'Save evidence and datums',
          () => jsonFile(file + '-' + selection + '-evidence.json', buildReference(library, view)),
          'minor',
          'book'
        )
      ),
      comparisonFacts(view.power),
      note(
        'For visual comparison only. All placements are estimates. Check the physical parts before using these dimensions.'
      )
    );
  }
  function dock() {
    const sc = view.power.comparison.drive;
    const modes = [
      ['all', 'Engine'],
      ['top', 'Top end'],
      ['inlet', 'Inlet'],
    ];
    if (sc) modes.push(['belt', 'Drive']);
    $('dock').replaceChildren(
      segment(
        'Study view',
        modes,
        state.part && state.focus !== 'context' ? '' : state.system,
        (id) => {
          state.system = id;
          resetPart();
          repaint();
        },
        true
      ),
      button(
        state.spread ? 'Assemble' : 'Explode',
        () => {
          state.spread = state.spread ? 0 : 70;
          repaint();
        },
        'minor',
        state.spread ? 'reset' : 'split'
      )
    );
  }
  function render() {
    powers = { A: selectBuild(library, slots.A), B: selectBuild(library, slots.B) };
    const power = powers[active];
    view = inspectPower(power, state);
    const otherState = { ...state };
    const peer = inspectPower(powers[active === 'A' ? 'B' : 'A'], otherState);
    if (state.system === otherState.system && state.focus === otherState.focus) view.peer = peer;
    const s = power.comparison;
    $('eyebrow').replaceChildren(
      '3800 / BUILD ' + active,
      el('span', 'level', ' / Visual concept · fit unverified')
    );
    $('subject').replaceChildren(s.title);
    $('subtitle').textContent = state.part
      ? power.meta.components[state.part].name
      : [s.donor, s.throttle, s.drive ? s.drive.inches + ' in' : null, view.visible.size + ' parts']
          .filter(Boolean)
          .join(' · ');
    const checkCaption = (spread) => {
      if (state.system === 'railCheck' && !state.part)
        $('subtitle').textContent = [s.donor, railCaption(power.review, spread)].filter(Boolean).join(' · ');
    };
    $('legend').textContent = '';
    checkCaption(state.spread);
    dock();
    $('inspector').replaceChildren(
      optionsPanel(),
      section(
        div('spread', title('Inspect', 3, 'eye'), small(view.visible.size + ' parts visible')),
        enginePicker(view, state, choose, repaint),
        state.system === 'railCheck' ? railReport(power) : null,
        partRecord(view, state, choose, repaint),
        sliderRow('Separate parts', state.spread, (v) => {
          const toggle = Boolean(state.spread) !== Boolean(v);
          state.spread = v;
          checkCaption(v);
          if (toggle)
            $('dock').lastElementChild.replaceChildren(
              ico(v ? 'reset' : 'split'),
              v ? 'Assemble' : 'Explode'
            );
          stage.updatePose();
        })
      ),
      downloads()
    );
  }
  return () => {
    render();
    stage.show(
      'combinations',
      ['series', 'study'],
      (lib) =>
        engineScene(
          lib,
          state,
          () => view,
          (id) => choose(id, true)
        ),
      cameraViews
    );
  };
}
