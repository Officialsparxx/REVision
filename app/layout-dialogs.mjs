import {
  $,
  el,
  info,
  button,
  dialog,
  closeDialog,
  div,
  small,
  title,
  txt,
  note,
  number,
  label,
  select,
  input,
  fileButton,
  links,
  list,
  explain,
} from './ui.mjs';
import { newLayer, cadSource, localSource, chords, maxCopies } from './layout-core.mjs';
import { maxBytes, readStl } from './stl.mjs';
import { plateSummary } from './plate-editor.mjs';

const { parts } = info.hardware;
const hub = info.hub;
const axes = ['X', 'Y', 'Z'];
function reference(part) {
  if (part.kind === 'wheelNut' || part.kind === 'wheelStud') return part.family + ' · ' + part.thread;
  if (part.kind === 'washer') return 'Washer · M' + part.diameter;
  if (part.kind === 'nut') return 'Hex nut · ' + part.thread;
  return 'Hex screw · M' + part.diameter + ' × ' + part.length + ' mm';
}
function datum(part) {
  switch (part?.kind) {
    case 'plate':
      return 'The center of the lower face is at the origin. Thickness extends along +Z.';
    case 'screw':
    case 'wheelStud':
      return 'The head seats at Z = 0. The shaft points toward −Z.';
    case 'wheelNut':
      return 'The small end of the cone starts at Z = 0. The real wheel seating depth is unknown.';
    case 'nut':
    case 'washer':
      return 'The lower face starts at Z = 0. The part extends toward +Z.';
    default:
      return 'Coordinates use the original STL origin, even when the model is off center.';
  }
}
export function wheelEvidence() {
  const pair = hub.alternatives;
  dialog(
    'Front hub reference',
    title(hub.description, 3),
    txt(
      'The five studs locate the wheel. The three flange bolt holes in the hub listings describe another interface. Their positions do not follow from the wheel pattern.'
    ),
    list([
      ['Stud count', hub.studCount],
      ['Bolt circle', hub.pitchCircle + ' mm'],
      ['Wheel pilot', hub.wheelPilot + ' mm'],
      ['Brake pilot', hub.brakePilot + ' mm'],
      ['Flange diameter', hub.flange + ' mm'],
    ]),
    note(
      'Circles show catalog diameters projected into a common plane. The outer ring does not trace the flange outline. The wheel pilot is not a specification for machining a wheel bore.'
    ),
    title('Unresolved dimensions', 3),
    list(
      pair.flatMap((r) => [
        [r.source + ' hub pilot', r.hubPilot + ' mm'],
        [r.source + ' offset', r.offset + ' mm'],
      ])
    ),
    small(
      'These replacement listings disagree. Check manufacturer drawings and the actual assembly before choosing a value. No hole diameters, press fits, stud protrusion or nut seat depth are assumed.'
    ),
    title('Check the sources', 3),
    links(hub.sources)
  );
}
export function editLayer(layer, accept, adding = false) {
  const form = el('form', 'stack'),
    catalog = layer.source.kind === 'catalog';
  let part = catalog ? parts.find((p) => p.id === layer.source.id) : null;
  const name = input(layer.label, 'Layer name', 'text', 64),
    memo = input(layer.note, 'Source, datum and remaining questions', 'text', 500);
  const description = div('stack');
  function describe() {
    description.replaceChildren(small(datum(part || layer.source)), ...(part ? [small(part.limitations)] : []));
  }
  describe();
  const choice =
    catalog && adding
      ? label(
          'Hardware',
          select(
            'Hardware',
            parts.map((p) => [p.id, reference(p)]),
            part.id,
            (id) => {
              const old = reference(part);
              part = parts.find((p) => p.id === id);
              if (!name.value.trim() || name.value === old) name.value = reference(part);
              describe();
            }
          )
        )
      : small(
          part
            ? reference(part)
            : layer.source.kind === 'plate' ? plateSummary(layer.source)
            : 'Local STL · ' + layer.source.unit + ' · ' + number(layer.source.triangles) + ' triangles'
        );
  const f = (v) => {
    const n = input(v, '', 'number');
    n.required = true;
    return n;
  };
  const position = layer.position.map(f),
    rotation = layer.rotation.map(f),
    count = f(layer.count),
    pcd = f(layer.pcd),
    angle = f(layer.angle);
  count.min = 1;
  count.max = maxCopies;
  count.step = 1;
  const feedback = small('');
  function pattern() {
    const n = count.valueAsNumber,
      d = pcd.valueAsNumber;
    pcd.disabled = angle.disabled = !(n > 1);
    feedback.textContent = 'One origin at the coordinates above.';
    if (n > 1) {
      feedback.textContent =
        'Enter the full bolt circle diameter. It is measured through the pattern center.';
      if (Number.isInteger(n) && n <= maxCopies && d > 0) {
        const c = chords({ count: n, pcd: d });
        feedback.textContent =
          number(c.step) + '° per part · ' + number(c.adjacent) + ' mm between adjacent origins.';
      }
    }
  }
  count.oninput = pcd.oninput = pattern;
  pattern();
  const problem = note('', true);
  problem.hidden = true;
  problem.setAttribute('role', 'alert');
  const submit = button(adding ? 'Add layer' : 'Apply changes', () => {}, 'primary');
  submit.type = 'submit';
  form.onsubmit = (e) => {
    e.preventDefault();
    try {
      const n = count.valueAsNumber;
      const proposed = {
        ...layer,
        source: part ? cadSource(part) : layer.source,
        label: name.value.trim(),
        note: memo.value.trim(),
        position: position.map((v) => v.valueAsNumber),
        rotation: rotation.map((v) => v.valueAsNumber),
        count: n,
        pcd: n === 1 ? 0 : pcd.valueAsNumber,
        angle: n === 1 ? 90 : angle.valueAsNumber,
      };
      accept(proposed);
      closeDialog();
    } catch (err) {
      problem.hidden = false;
      problem.textContent = err.message;
      problem.scrollIntoView({ block: 'nearest' });
    }
  };
  form.append(
    choice,
    label('Layer name', name),
    description,
    title('Position · mm', 3),
    div('grid3', ...position.map((v, i) => label(axes[i] + ' (mm)', v))),
    title('Rotation · degrees', 3),
    div('grid3', ...rotation.map((v, i) => label('Rotate ' + axes[i] + ' (°)', v))),
    small('Apply fixed X, then Y, then Z rotation about the pattern center. Translate last.'),
    title('Circular pattern', 3),
    div('grid3', label('Copies', count), label('Circle Ø (mm)', pcd), label('Start (°)', angle)),
    feedback,
    small(
      'Start from +X and count counterclockwise toward +Y in the local XY plane. Part orientations stay parallel.'
    ),
    label('Evidence or assumptions', memo),
    problem,
    submit
  );
  dialog(adding ? 'Add a part' : 'Edit layer', form);
}
export function addHardware(accept) {
  const part = parts.find((p) => p.id === 'hex-M8x30') || parts[0];
  editLayer(newLayer(cadSource(part), reference(part)), accept, true);
}
export function importMesh(accept, expected = null) {
  const units = select(
    'STL source units',
    [
      ['mm', 'Millimetres'],
      ['in', 'Inches'],
      ['m', 'Metres'],
    ],
    expected?.unit || 'mm'
  );
  units.disabled = !!expected;
  const waiting = small(''),
    guard = button('Cancel', closeDialog);
  const pick = fileButton(
    'Choose STL file',
    '.stl,model/stl',
    maxBytes,
    async (file) => {
      const active = () => guard.isConnected && $('dialog').open;
      pick.disabled = true;
      units.disabled = true;
      waiting.textContent = 'Checking the mesh…';
      try {
        const result = await readStl(await file.arrayBuffer(), units.value);
        if (!active()) return;
        if (expected && (expected.hash !== result.hash || expected.triangles !== result.triangles))
          throw Error(
            'The file does not match the saved STL. Choose the unchanged original or add a separate layer.'
          );
        const add = button(
          expected ? 'Attach verified file' : 'Place mesh',
          () => {
            if (expected) {
              try {
                accept(result);
                closeDialog();
              } catch (error) {
                explain(error);
              }
            } else editLayer(newLayer(localSource(result), 'Local mesh'), (p) => accept(result, p), true);
          },
          'primary'
        );
        dialog(
          'Check the scale',
          txt(
            result.format +
              ' STL · ' +
              number(result.triangles) +
              ' triangles · interpreted as ' +
              result.unit
          ),
          list(axes.map((name, i) => [name + ' extent', number(result.max[i] - result.min[i], 5) + ' mm'])),
          small(
            'Origin preserved. Check a known dimension before using this as a reference. The importer does not establish solid validity or mechanical fit.'
          ),
          add,
          button('Change file', () => importMesh(accept, expected))
        );
      } catch (e) {
        if (active()) throw e;
      } finally {
        pick.disabled = false;
        units.disabled = !!expected;
        waiting.textContent = '';
      }
    },
    'primary'
  );
  dialog(
    expected ? 'Reattach local mesh' : 'Import an STL',
    txt(
      'STL files do not declare units. Select the export unit before choosing your file. The original axes and coordinates are preserved.'
    ),
    label('STL source units', units),
    expected
      ? small('Match SHA-256 ' + expected.hash.slice(0, 12) + '… exactly.')
      : note(
          'The layout stores a file fingerprint and its placement. Keep the original file to reopen the layout. No name, path or mesh data is saved.'
        ),
    small('One binary or ASCII solid, up to 16 MB and 200,000 triangles. Your file stays on this device.'),
    pick,
    waiting,
    guard
  );
}
