import {
  $,
  info,
  button,
  check,
  copyBox,
  dialog,
  div,
  el,
  fileButton,
  input,
  jsonFile,
  label,
  links,
  list,
  note,
  number,
  select,
  small,
  status,
  supportMenu,
  title,
  txt,
  details,
} from './ui.mjs';
import { VERSION, STATUS, UNIT, asMM, checkRecord } from './records.mjs';
import { context } from './garage.mjs';

const nameOf = (v) => [v.year, v.make, v.model, v.trim].join(' · ');
const promptFor = (v) =>
  info.prompt.replace(
    '[year / market / make / model / trim / engine / transmission]',
    [v.year, v.market, v.make, v.model, v.trim, v.engine, v.transmission].join(' / ')
  );
const notes = (messages, warn) => messages.map((m) => note(m, warn));
function dimensionRow(d) {
  const mm = asMM(d);
  const display =
    d.value === null
      ? 'Unknown'
      : number(d.value, 6) +
        ' ' +
        d.unit +
        (mm !== null && d.unit !== 'mm' ? '   (' + number(mm, 6) + ' mm)' : '');
  return div(
    'datum',
    div(
      'spread',
      el('strong', '', d.feature),
      status(d.status, ['estimated', 'unknown', 'derived'].includes(d.status))
    ),
    div('value', display),
    small(d.note),
    small(
      [
        d.sources.length ? 'Evidence ' + d.sources.join(', ') : 'No identified source',
        d.critical ? 'Fit-critical' : 'Context',
      ].join(' · ')
    ),
    d.tolerance ? small('Limits ' + d.tolerance.join(' to ') + ' ' + d.unit) : null,
    d.uncertainty != null ? small('Reported uncertainty ' + d.uncertainty + ' ' + d.unit) : null
  );
}
export function inspect(record, fromForm = false) {
  const { errors, cautions } = checkRecord(record);
  if (errors.length) {
    dialog(
      'Check the evidence record',
      ...notes(errors.slice(0, 12), true),
      small(
        'Validation checks the format and connections between fields. It cannot verify the underlying fact.'
      )
    );
    return;
  }
  const { vehicle: v, part: p } = record;
  const save = button(
    'Save evidence file',
    () => jsonFile('REVision-evidence-' + v.year + '.json', record),
    'primary',
    'download'
  );
  const fields = [
    div('spread', status('Format passed'), status('Review pending', true)),
    title(p.name, 3),
    small(nameOf(v) + ' · ' + v.market + ' · ' + v.engine + ' · ' + v.transmission),
    txt(record.scope),
    list([
      ['Part', p.manufacturer + ' · ' + p.number],
      ['Side', p.side],
      ['Revision', p.revision],
      ['Method', record.method],
      ['Purpose', record.purpose],
      ['Credit', record.credit.public ? record.credit.handle : 'Anonymous'],
    ]),
    title('Datums and limits', 3),
    txt(record.datum),
    txt(record.limitations),
  ];
  if (cautions.length) fields.push(...notes(cautions.slice(0, 10), true));
  if (record.dimensions.length) fields.push(title('Dimensions', 3), ...record.dimensions.map(dimensionRow));
  if (record.evidence.length)
    fields.push(
      title('Sources', 3),
      ...record.evidence.map((r) =>
        div('datum', small(r.id + ' · ' + r.type), txt(r.locator), r.url ? links([[r.url, r.url]]) : null)
      )
    );
  if (record.checks.length)
    fields.push(
      title('Checks', 3),
      ...record.checks.map((c) =>
        div(
          'datum',
          div('spread', el('strong', '', c.name), status(c.outcome, c.outcome !== 'pass')),
          txt(c.note)
        )
      )
    );
  fields.push(
    small(
      'Files stay here. Review names, links, identifiers and notes before sharing. A format check does not approve geometry or grant publication rights.'
    ),
    save
  );
  dialog(fromForm ? 'Review your observation' : 'Evidence review', ...fields);
}
function openFile() {
  return fileButton('Open evidence file', '.json,application/json', 512000, async (file) => {
    let data;
    try {
      data = JSON.parse(await file.text());
    } catch {
      throw Error('This file does not contain readable JSON.');
    }
    inspect(data);
  });
}
const sourceLabels = [
  ['none', 'Source still needed'],
  ['field', 'My measurement'],
  ['manual', 'Service manual'],
  ['manufacturer', 'Manufacturer'],
  ['catalog', 'Part catalog'],
  ['photo', 'Reference photo'],
  ['diagram', 'Technical drawing'],
  ['report', 'Build report'],
];
const drafts = new Map();
function makeDraft(v) {
  const id = JSON.stringify(v);
  if (drafts.has(id)) return drafts.get(id);
  const form = el('form', 'stack');
  const part = input('', 'e.g. 4T80-E oil pan'),
    partId = input('', 'If known'),
    manufacturer = input('', 'If known'),
    side = input('', 'Left, right or both'),
    edition = input('', 'Revision or donor year'),
    scope = input('', 'Describe a correction or one observation.', 'textarea');
  part.required = scope.required = true;
  const url = input('', 'https://…', 'url', 2048),
    locator = input('', 'Page, figure, photo angle or measurement method', 'textarea');
  const visual = input('', 'Optional link to a photo or technical drawing', 'url', 2048);
  const datum = input('', 'Which two points or surfaces?', 'textarea'),
    limit = input('', 'What still needs checking?', 'textarea');
  const feature = input('', 'e.g. width across flats'),
    value = input('', 'Leave blank if unknown', 'number');
  const kind = select('Source type', sourceLabels, 'none', onSource);
  const state = select(
    'Evidence for this value',
    STATUS.map((s) => [s, s[0].toUpperCase() + s.slice(1)]),
    'unknown',
    setValue
  );
  const unit = select('Unit', UNIT, 'mm'),
    uncertainty = input('', 'Optional', 'number');
  const critical = check('This dimension affects fit', false, () => {});
  const consent = check('Include a public credit handle', false, (yes) => {
    handle.disabled = !yes;
    if (!yes) handle.value = '';
  });
  const handle = input('', 'Public handle only', 'text', 80);
  handle.disabled = true;
  const method = input('', 'How was the value established? Which tools or calculation?', 'textarea');
  function onSource() {
    const source = kind.value;
    url.disabled = source === 'none' || source === 'field';
    locator.disabled = source === 'none';
    locator.required = source !== 'none';
    if (source === 'field')
      locator.placeholder = 'Instrument, contact points and reading method. Exclude personal details.';
    else locator.placeholder = 'Page, table, figure, photo angle or locator beginning with private:ID';
  }
  function setValue() {
    value.disabled = state.value === 'unknown';
    value.required = !value.disabled;
    uncertainty.disabled = state.value !== 'measured';
    if (value.disabled) value.value = '';
    if (uncertainty.disabled) uncertainty.value = '';
  }
  onSource();
  setValue();
  const errors = div('stack');
  errors.hidden = true;
  errors.setAttribute('role', 'alert');
  const preview = button('Review & save', () => {}, 'primary', 'arrow');
  preview.type = 'submit';
  form.append(
    div('spread', title('One part at a time'), status('Local draft')),
    txt(
      'Use this form to report something useful, even if a measurement is missing. Nothing is sent automatically.'
    ),
    div('grid2', label('Part name', part), label('Part number', partId)),
    label('What did you notice?', scope),
    details(
      'More part details',
      div('grid2', label('Manufacturer', manufacturer), label('Side', side)),
      label('Revision', edition)
    ),
    div('splitLine'),
    title('Evidence', 3),
    label('Source type', kind),
    label('Source URL', url),
    label('Locator or method', locator),
    label('Additional photo or drawing URL', visual),
    small(
      'Use a public HTTPS reference or describe your own measurement. Keep personal scans, plates and private file paths out of the draft.'
    ),
    details(
      'Add a dimension',
      label('Feature', feature),
      label('Evidence for this value', state),
      div('grid3', label('Value', value), label('Unit', unit), label('Uncertainty ±', uncertainty)),
      critical,
      label('Measurement datums', datum),
      label('Method or calculation', method),
      small(
        'An image supports a visual observation. A documented number needs a catalog, drawing, manufacturer or manual. Measurements need a field record.'
      )
    ),
    label('Limitations', limit),
    consent,
    handle,
    errors,
    preview,
    small('Anonymous credit is the default. Drafts clear when you close or reload this app.')
  );
  form.onsubmit = (event) => {
    event.preventDefault();
    const evidence = [],
      dimensions = [];
    const str = (e) => e.value.trim(),
      maybe = (e) => str(e) || 'unknown';
    if (kind.value !== 'none') {
      evidence.push({
        id: 'ref1',
        type: kind.value,
        url: url.disabled ? '' : str(url),
        locator: str(locator),
      });
    }
    if (str(visual))
      evidence.push({
        id: 'visual',
        type: 'photo',
        url: str(visual),
        locator: 'Supplemental visual reference',
      });
    if (str(feature) || !value.disabled || critical.firstElementChild.checked) {
      const entry = {
        id: 'dim1',
        feature: str(feature),
        status: state.value,
        value: value.disabled ? null : value.valueAsNumber,
        unit: unit.value,
        note: str(method) || str(locator) || 'Still unknown',
        critical: critical.firstElementChild.checked,
        sources: evidence.map((r) => r.id),
      };
      if (str(uncertainty)) entry.uncertainty = uncertainty.valueAsNumber;
      dimensions.push(entry);
    }
    const record = {
      schema: VERSION,
      vehicle: v,
      part: {
        name: str(part),
        number: maybe(partId),
        revision: maybe(edition),
        manufacturer: maybe(manufacturer),
        side: maybe(side),
      },
      method: 'note',
      purpose: 'observation',
      scope: str(scope),
      datum: str(datum) || 'Unspecified. Observation only.',
      limitations: str(limit) || 'Not checked against the vehicle.',
      credit: { public: !handle.disabled, handle: handle.disabled ? '' : str(handle) },
      evidence,
      dimensions,
      checks: [],
    };
    const report = checkRecord(record);
    if (dimensions.length && state.value === 'measured' && !str(datum))
      report.errors.push('Identify the two measurement datums.');
    if (['derived', 'estimated'].includes(state.value) && !str(method))
      report.errors.push('Describe your calculation or estimate.');
    errors.hidden = !report.errors.length;
    errors.replaceChildren(...notes(report.errors, true));
    if (errors.hidden) inspect(record, true);
    else errors.scrollIntoView({ block: 'nearest' });
  };
  drafts.set(id, form);
  return form;
}
export function contribute(go) {
  const v = context();
  const intro = div(
    'intro stack',
    div('eyebrow', 'Contribute    /    Evidence'),
    el('h1', '', 'Improve a part'),
    txt(
      'Pick a specific correction, explain where the evidence comes from and leave unknowns open. One sourced dimension is useful.'
    ),
    div(
      'panel stack',
      div('eyebrow', 'Selected vehicle'),
      title(nameOf(v), 3),
      small(v.engine + ' · ' + v.transmission + ' · ' + v.market),
      button('Change vehicle', () => go('garage'), 'inline', 'car')
    )
  );
  const guide = div(
    'panel stack',
    title('Modeling rules'),
    ...[
      [
        '01',
        'Match the actual part',
        'Include its year, trim, side and revision. Look for dimensions and a drawing or photo before modeling.',
      ],
      [
        '02',
        'Constrain what has to fit',
        'Use editable CAD for hardware, holes, mounting faces, seats and clearances. Sculpt freeform surfaces and prototypes.',
      ],
      [
        '03',
        'Keep the evidence visible',
        'Separate documented values, measurements, calculations, estimates and unknowns. A photo alone cannot set a tolerance.',
      ],
      [
        '04',
        'Check the original first',
        'Check stock dimensions and exported geometry. Record failed checks. An intersection in a model is a finding to investigate.',
      ],
    ].map(([n, h, p]) => div('step', el('span', 'eyebrow', n), div('', title(h, 3), txt(p)))),
    button(
      'View full modeling guide',
      () => dialog('Modeling and evidence', el('pre', 'document', info.guide)),
      'minor'
    )
  );
  function showPrompt() {
    dialog(
      'Start with an assistant',
      txt('The vehicle information is filled in. Replace the remaining brackets before using this prompt.'),
      copyBox(promptFor(v), 'REVision-modeling-prompt.txt')
    );
  }
  const tools = div(
    'panel stack',
    title('Contributor tools'),
    button('Get starter prompt', showPrompt, 'primary', 'edit'),
    button('Review a wheel nut example', () => inspect(info.example)),
    openFile(),
    small(
      'The same checks run in this app and in the command-line tool. No Git account or AI subscription is required.'
    ),
    supportMenu()
  );
  $('community').replaceChildren(
    div('communityWrap', div('stack sideHelp', intro, tools, guide), div('panel', makeDraft(v)))
  );
}
