import { Group } from 'three';
import { hardwareAccuracy } from './accuracy.mjs';
import { cadMesh } from './mesh.mjs';
import { downloadLabel } from './model-downloads.mjs';
import {
  $,
  info,
  button,
  div,
  label,
  select,
  details,
  list,
  txt,
  small,
  section,
  title,
  links,
  note,
  row,
  unique,
  segment,
  status,
  number,
  length,
  download,
  inflate,
  jsonFile,
  dialog,
  explain,
  preservePanel,
} from './ui.mjs';
import * as stage from './stage.mjs';

const { hardware, cad } = info;
const kinds = [
  ['screw', 'Hex head screw'],
  ['nut', 'Hex nut'],
  ['washer', 'Flat washer'],
  ['wheelNut', 'Wheel nut · 611-964.1'],
  ['wheelStud', 'Wheel stud · 610-254'],
];
let current = hardware.parts.find((p) => p.id === 'hex-M8x30') || hardware.parts[0],
  mode = 'single';
const names = {
  length: 'Under head',
  head: 'Head height',
  flats: 'Across flats',
  bore: 'Plain bore',
  height: 'Height',
  root: 'Under-head radius',
  outside: 'Outside diameter',
  knurl: 'Knurl envelope',
  headDiameter: 'Head diameter',
  landHeight: 'Land height',
  endDiameter: 'End diameter',
  endBevel: 'End bevel',
  headThickness: 'Head thickness',
  shoulderHeight: 'Transition height',
  endRelief: 'Tip relief',
  seatEndDiameter: 'Seat end diameter',
  bearingDiameter: 'Bearing diameter',
  chamferDeg: 'Chamfer angle',
  topChamferDeg: 'Hex chamfer',
  bevelDeg: 'Bevel angle',
};
function mesh(part, buffer, color) {
  const solid = cadMesh(part, buffer, color);
  solid.scale.setScalar(0.001);
  solid.rotation.x = -Math.PI / 2;
  return solid;
}
function partBy(kind, d, l) {
  const rows = hardware.parts.filter((p) => p.kind === kind);
  const size = rows.filter((p) => p.diameter === d);
  if (!size.length) return rows[0];
  if (!l) return size.find((p) => p.length === 30) || size[0];
  return size.reduce((best, p) => (Math.abs(p.length - l) < Math.abs(best.length - l) ? p : best));
}
function stackFor(screw) {
  const washer = partBy('washer', screw.diameter),
    nut = partBy('nut', screw.diameter);
  if (
    screw.kind !== 'screw' ||
    nut.thread !== screw.thread ||
    washer.diameter !== screw.diameter ||
    washer.height + nut.height > screw.length
  )
    return null;
  return { washer, nut };
}
function assembly(p, buffer) {
  const root = new Group(),
    single = mode === 'single',
    stack = stackFor(p);
  const body = mesh(p, buffer, 0xc3ced5);
  root.add(body);
  const tags = [];
  if (stack && !single) {
    const w = mesh(stack.washer, buffer, 0x88bcb7),
      n = mesh(stack.nut, buffer, 0x93aabd);
    const gap = mode === 'explode' ? p.diameter * 1.15 : 0;
    // All placements are ephemeral. No placement is written into the component STEP file.
    w.position.y = -(gap ? p.length + gap + stack.washer.height : stack.washer.height) * 0.001;
    n.position.y = w.position.y - (gap + stack.nut.height) * 0.001;
    if (gap) tags.push([w.position.clone(), 'Washer'], [n.position.clone(), 'Nut']);
    root.add(w, n);
  }
  return {
    root,
    assess: () => hardwareAccuracy(p, cad[p.id], mode),
    dispose: () => stage.disposeObject(root),
    lock: () => (mode === 'explode' ? 'Use Part or Stack to measure.' : ''),
    labels: () => tags.map(([pnt, t]) => [pnt.clone().add(stage.xyz(1.85 * p.diameter, 0, 0)), t]),
  };
}
function actual(p) {
  const rows = [];
  if (p.thread) rows.push(['Metric thread', p.thread]);
  for (const key of [
    'length',
    'flats',
    'head',
    'headDiameter',
    'height',
    'outside',
    'bore',
    'root',
    'knurl',
  ]) {
    if (p[key] == null || (p.kind === 'wheelStud' && key === 'head')) continue;
    const label =
      key === 'outside' && p.kind === 'wheelNut'
        ? 'Interpreted bulge'
        : key === 'height' && p.kind === 'washer'
          ? 'Thickness'
          : names[key];
    rows.push([label, length(p[key], 4)]);
  }
  if (p.seatIncluded) rows.push(['Included cone', p.seatIncluded + '°']);
  if (p.kind === 'wheelStud') rows.push(['Derived shoulder', length(p.shoulder, 3)]);
  return rows;
}
function inspection(p) {
  const test = cad[p.id];
  const ranges = Object.entries(p.limits);
  const assumptions = Object.entries(p.estimates);
  const rows = [
    list([
      ['STEP solids', test.solids],
      ['B-rep check', test.valid ? 'Passed' : 'Open'],
      ['Volume', number(test.volumeMm3, 2) + ' mm³'],
      ['Vertical hex faces', test.verticalFlats],
    ]),
    small(
      'The exported file is checked against the design recipe. Its numerical error limit of 0.0001 mm does not describe a manufactured tolerance.'
    ),
  ];
  if (ranges.length)
    rows.push(
      title('Selected catalog limits', 3),
      list(ranges.map(([key, [lo, hi]]) => [names[key], length(lo, 3) + ' – ' + length(hi, 3)]))
    );
  if (assumptions.length)
    rows.push(
      title('Assumed features', 3),
      list(
        assumptions.map(([key, val]) => [
          names[key] || key,
          key.endsWith('Deg') ? number(val) + '°' : length(val, 3),
        ])
      )
    );
  if (p.kind === 'wheelStud')
    rows.push(
      note(
        '0.31 in shoulder plus 1.33 in thread gives 41.656 mm. The listing also gives 41.5 mm overall under the head. The model holds the total and derives the shoulder. The knurl references differ by 0.03 mm. Press fit is unresolved.',
        true
      )
    );
  if (p.kind === 'wheelNut')
    rows.push(
      note(
        'The cone angle is listed. Seat contact, installed depth and engagement are unknown. The width is interpreted as the outside bulge.',
        true
      )
    );
  rows.push(
    small(
      'Local Z is the part axis. Opposing wrench faces are normal to X. Dimensions in the STEP file are always millimetres.'
    ),
    button('Save inspection record', () =>
      jsonFile(p.id + '-record.json', { part: p, test, sources: p.sources.map((id) => hardware.sources[id]) })
    )
  );
  return details('Limits, assumptions & file checks', ...rows);
}
async function saveSTEP(p) {
  try {
    const data = await inflate('step-' + p.id);
    if (globalThis.crypto?.subtle) {
      const hash = [...new Uint8Array(await crypto.subtle.digest('SHA-256', data))]
        .map((n) => n.toString(16).padStart(2, '0'))
        .join('');
      if (hash !== p.sha256) throw Error('This STEP does not match the inspection record.');
    }
    download(p.id + '.step', data, 'model/step');
  } catch (err) {
    explain(err);
  }
}
function noteList() {
  dialog(
    'Vehicle callouts awaiting evidence',
    txt(
      'A nominal thread and length identify a search candidate. Head, seat and strength still matter. These callouts do not automatically insert any library part.'
    ),
    ...hardware.notes.map((n) =>
      div(
        'panel stack',
        title(n.label, 3),
        small(n.application),
        list([
          ['Thread', 'M' + n.diameter + ' × ' + n.pitch],
          ['Length', length(n.length)],
        ]),
        note(n.unknown, true),
        links([hardware.sources[n.source], ...(n.source === 'gpMount' ? [hardware.sources.gpBolt] : [])])
      )
    )
  );
}
export function startHardware(id) {
  if (id) {
    current = hardware.parts.find((p) => p.id === id) || current;
    mode = 'single';
  }
  const p = current,
    stack = stackFor(p);
  if (!stack) mode = 'single';
  const options = hardware.parts.filter((q) => q.kind === p.kind);
  $('eyebrow').textContent = 'Parts library    /    ' + p.family;
  $('subject').textContent = p.title;
  $('subtitle').textContent = (p.thread || 'M' + p.diameter + ' nominal') + '  ·  ' + p.status;
  $('legend').textContent = '';
  function choose(next, style = mode) {
    current = next;
    mode = style;
    preservePanel($('inspector'), () => startHardware());
  }
  const type = label(
    'Type',
    select('Type', kinds, p.kind, (v) => choose(partBy(v, p.diameter, p.length), 'single'))
  );
  const size = label(
    'Size',
    select(
      'Size',
      unique(options.map((q) => q.diameter)).map((d) => [d, 'M' + d]),
      p.diameter,
      (v) => choose(partBy(p.kind, Number(v), p.length))
    )
  );
  const sizes = options.filter((q) => q.diameter === p.diameter);
  const depth = label(
    'Length',
    select(
      'Length',
      sizes.map((q) => [q.id, length(q.length)]),
      p.id,
      (v) => choose(sizes.find((q) => q.id === v))
    )
  );
  const catalog = section(
    div('spread', title('Hardware', 2, 'hex'), status(hardware.parts.length + ' solids')),
    type,
    options.length === 1
      ? null
      : div(p.kind === 'screw' ? 'grid2' : 'stack', size, p.kind === 'screw' ? depth : null),
    button(downloadLabel, () => saveSTEP(p), 'primary', 'download'),
    small('STEP · One solid in millimetres. The part keeps its local coordinates in every view.')
  );
  const spec = section(
    div('spread', title('Dimensions', 3, 'ruler'), status('CAD · checked')),
    list(actual(p)),
    note(p.limitations, !!p.part),
    inspection(p),
    details('Sources & drawings', links(p.sources.map((id) => hardware.sources[id])))
  );
  $('dock').replaceChildren();
  if (stack) {
    $('dock').append(
      segment(
        'Hardware view',
        [
          ['single', 'Part', 'cube'],
          ['stack', 'Stack', 'layers'],
          ['explode', 'Exploded', 'split'],
        ],
        mode,
        (m) => choose(p, m),
        true
      )
    );
    if (mode !== 'single')
      catalog.append(
        note(
          'Illustrative stack only. No joint or clamp load is modeled. Measure only in the assembled view.'
        ),
        row(
          button('Washer STEP', () => saveSTEP(stack.washer), 'inline', 'download'),
          button('Nut STEP', () => saveSTEP(stack.nut), 'inline', 'download')
        )
      );
  } else
    $('dock').append(button('View matching size', () => choose(partBy('screw', p.diameter, 30)), 'minor'));
  if (p.part)
    $('dock').replaceChildren(
      button(
        p.kind === 'wheelNut' ? 'View wheel stud' : 'View wheel nut',
        () => choose(partBy(p.kind === 'wheelNut' ? 'wheelStud' : 'wheelNut', 12)),
        'minor'
      )
    );
  $('inspector').replaceChildren(
    catalog,
    spec,
    section(
      title('Using the library', 3),
      txt(
        'Threads are smooth major-diameter envelopes. Pitch is metadata. A plain bore cannot establish thread fit or tap size.'
      ),
      p.diameter === 12
        ? note(
            'M12 × 1.75 regular hardware and M12 × 1.5 wheel hardware are distinct. Match the pitch and the seat.',
            true
          )
        : null,
      button('View GM callouts', noteList, 'minor', 'info')
    )
  );
  stage.show('part-' + p.kind, ['hardware'], (_lib, bytes) => assembly(p, bytes), stage.partViews);
}
