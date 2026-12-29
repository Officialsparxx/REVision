import {
  button,
  check,
  div,
  el,
  explain,
  fileButton,
  input,
  jsonFile,
  label,
  small,
  title,
  download,
  slider,
  list,
  length,
  select,
  copyBox,
  dialog,
} from '../ui.mjs';
import { newDraft, guide, validateDraft, editDraft } from './paths.mjs';
import { buildCandidate, exportCandidate } from './route-shape.mjs';

// Keep only small, private dimension drafts until the page closes. No storage
// scan, upload or changes to library metadata. Explicit JSON files travel.
const saved = new Map();
const idFor = (state) => [state.engine, state.part].join('/');
export function closeRoute(state) {
  state.design?.candidate.dispose();
  delete state.design;
}

function promptFor(engine, id, route, data) {
  return [
    'Review my attached REVision route file for ' + engine + ' / ' + id + '. Return an edited JSON file.',
    'Keep the format, model, engine, frame, id and entire source section exactly as supplied.',
    'This is an estimated outer envelope. Keep physical fit, heat, wear and minimum bend radii unresolved.',
    'Only edit odMM (outside diameter in mm) and changes. Preserve the reference unless I request a change.',
    'Each changes entry has an integer index into source.curve and a deltaMM array [X,Y,Z] in mm.',
    'X is positive toward vehicle left, Y toward the rear and Z upward. The sample index starts at zero.',
    'Use at most 64 distinct indices. Each offset is within ±500 mm. The viewer interpolates offsets between handles.',
    'Use only these sample indices (' + route.allowed.join(', ') + ').',
    'The current draft uses ' +
      data.changes.length +
      ' handle(s). Preserve changes outside the requested region.',
  ].join('\n');
}

export function routeEditor(meta, state, repaint, redraw) {
  const key = idFor(state);
  if (!state.design) {
    return button(
      saved.has(key) ? 'Resume local route' : 'Try another route',
      () => {
        try {
          const route = guide(meta, state.part);
          const data = saved.get(key) ?? newDraft(meta, state.engine, route);
          const index = data.changes[0]?.index ?? route.allowed[Math.floor(route.allowed.length / 2)];
          const candidate = buildCandidate(route, data);
          state.design = { key, route, data, index, candidate, reference: true };
          state.spread = 0;
          repaint();
        } catch (err) {
          explain(err);
        }
      },
      'minor',
      'edit'
    );
  }
  const draft = state.design,
    { route } = draft;
  const filename = 'REVision-' + state.engine + '-' + state.part + '-route';
  const box = div('privateRoute');
  const selectHandle = () => {
    const d = draft.data.changes.find((c) => c.index === draft.index);
    const position = route.allowed.indexOf(draft.index);
    const index = el('strong', '');
    const warn = el('p', 'small');
    warn.setAttribute('role', 'status');
    const delta = [0, 1, 2].map((i) => {
      const value = input(d?.deltaMM[i] ?? 0, '', 'number');
      value.min = '-500';
      value.max = '500';
      value.step = 'any';
      value.setAttribute('aria-label', 'Delta ' + ['X', 'Y', 'Z'][i] + ' mm');
      return value;
    });
    const diameter = input(draft.data.odMM, '', 'number');
    diameter.min = '0.5';
    diameter.max = '180';
    diameter.step = 'any';
    diameter.setAttribute('aria-label', 'Outer diameter mm');
    const metrics = div('stack');
    function readout() {
      const size = draft.candidate.length;
      const distance = route.arc[draft.index];
      index.textContent =
        'Sample ' + draft.index + ' · ' + Math.round((100 * distance) / route.arc.at(-1)) + '%';
      const deltaLength = Math.round((size - route.arc.at(-1)) * 10) / 10;
      metrics.replaceChildren(
        list([
          ['Edited length', '≈ ' + length(size, 1)],
          ['Change', (deltaLength > 0 ? '+' : '') + length(deltaLength, 1)],
          ['Moved handles', String(draft.data.changes.length)],
        ])
      );
    }
    function install(next, refresh = true) {
      validateDraft(next, meta, state.engine, route);
      const candidate = buildCandidate(route, next);
      draft.candidate.dispose();
      draft.data = next;
      draft.candidate = candidate;
      saved.set(key, next);
      if (refresh) selectHandle();
      else readout();
      redraw();
    }
    function preview() {
      try {
        const xyz = delta.map((f) => f.valueAsNumber);
        const next = editDraft(draft.data, draft.index, xyz, diameter.valueAsNumber);
        install(next, false);
        warn.textContent = '';
      } catch (e) {
        warn.textContent = e.message + ' Showing the last valid entry.';
      }
    }
    for (const f of [...delta, diameter]) f.onchange = preview;
    const handle = slider('Route handle', position, route.allowed.length - 1, (j) => {
      draft.index = route.allowed[j];
      const xyz = draft.data.changes.find((c) => c.index === draft.index)?.deltaMM;
      for (let i = 0; i < 3; i++) delta[i].value = xyz?.[i] ?? 0;
      warn.textContent = '';
      diameter.value = draft.data.odMM;
      readout();
      redraw();
    });
    const edited = draft.data.changes.map((c) => [
      c.index,
      'Sample ' + c.index + ' · ' + c.deltaMM.join(', ') + ' mm',
    ]);
    readout();
    box.replaceChildren(
      div(
        'spread',
        title('Local route', 3),
        button(
          'Close',
          () => {
            closeRoute(state);
            repaint();
          },
          'inline'
        )
      ),
      small(
        'Cyan shows your outside diameter. The light dot marks a handle. Endpoints and junctions stay fixed.'
      ),
      check('Show stock path', draft.reference, (on) => {
        draft.reference = on;
        redraw();
      }),
      div(
        'rangeField',
        div(
          'spread',
          index,
          button(
            'Undo point',
            () => {
              install(editDraft(draft.data, draft.index, [0, 0, 0], draft.data.odMM));
            },
            'inline'
          )
        ),
        handle
      ),
      ...(edited.length
        ? [
            select('Moved handles', [['', 'Jump to an edit'], ...edited], '', (s) => {
              if (s !== '') {
                draft.index = Number(s);
                selectHandle();
                redraw();
              }
            }),
          ]
        : []),
      div('routeXYZ', ...delta.map((f, i) => label(['ΔX · left', 'ΔY · rear', 'ΔZ · up'][i], f))),
      small('Offsets in millimetres from the original sample. Press Enter or leave a field to apply.'),
      label('Outside diameter · mm', diameter),
      warn,
      metrics,
      small('Outer surface only. No clips or fittings. Check bend radius and conflicts separately.'),
      div(
        'grid2',
        button('Save route', () => jsonFile(filename + '.json', draft.data), 'minor', 'save'),
        fileButton('Open route', '.json', 256000, async (file) => {
          const data = JSON.parse(await file.text());
          if (state.design !== draft || draft.key !== idFor(state))
            throw Error('Return to the same run to open this file.');
          validateDraft(data, meta, state.engine, route);
          const old = draft.index;
          draft.index = data.changes[0]?.index ?? old;
          try {
            install(data);
          } catch (e) {
            draft.index = old;
            throw e;
          }
        })
      ),
      button(
        'Export route GLB',
        () => {
          try {
            download(filename + '.glb', exportCandidate(draft.candidate), 'model/gltf-binary');
          } catch (e) {
            explain(e);
          }
        },
        'minor',
        'download'
      ),
      button(
        'Instructions for an assistant',
        () =>
          dialog(
            'Edit a route with an assistant',
            small('Save the route JSON first. Share a copy only if you choose to.'),
            copyBox(promptFor(state.engine, state.part, route, draft.data), filename + '-guide.txt')
          ),
        'inline',
        'book'
      ),
      small(
        'This draft stays in this tab. Save it before closing or refreshing. The car and reference exports stay unchanged.'
      )
    );
    for (const field of [...delta, diameter])
      field.onkeydown = (e) => {
        if (e.key === 'Enter') field.blur();
      };
  };
  selectHandle();
  return box;
}
