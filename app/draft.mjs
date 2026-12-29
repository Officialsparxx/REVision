import { FORMAT, identity, dimNames, kinds, validateVehicle, asCar } from './vehicles.mjs';
import {
  div,
  el,
  txt,
  small,
  label,
  button,
  dialog,
  closeDialog,
  fileButton,
  jsonFile,
  input,
  select,
  title,
  note,
} from './ui.mjs';

const section = (caption, ...kids) => div('stack fieldGroup', title(caption, 3), ...kids);
export function vehicleDraft(existing, accept) {
  const values = existing?.vehicle || {},
    d = existing?.dimensions || {},
    basis = existing?.basis || {};
  const fields = {},
    dims = {},
    certainty = {};
  const form = el('form', 'stack');
  const identityInputs = Object.entries(identity).map(([k, name]) => {
    fields[k] = input(
      values[k] ?? '',
      k === 'year' ? '1997' : k === 'make' || k === 'model' ? 'Required' : 'Unknown',
      k === 'year' ? 'number' : 'text',
      96
    );
    if (['make', 'model', 'year'].includes(k)) fields[k].required = true;
    return label(name, fields[k]);
  });
  const source = input(
    existing?.source || '',
    'Manual and page, link, or measurement method. Identify the source of each dimension.',
    'textarea'
  );
  const notes = input(
    existing?.notes || '',
    'Optional notes, remaining uncertainties or next steps',
    'textarea'
  );
  let inInches = false;
  const unit = select(
    'Input length unit',
    [
      ['mm', 'Millimetres'],
      ['in', 'Inches'],
    ],
    'mm',
    (v) => {
      const next = v === 'in';
      if (next === inInches) return;
      for (const field of Object.values(dims)) {
        if (field.value !== '')
          field.value = Number((field.valueAsNumber * (next ? 1 / 25.4 : 25.4)).toFixed(8));
      }
      inInches = next;
    }
  );
  const dimensionInputs = Object.entries(dimNames).map(([k, name]) => {
    dims[k] = input(d[k] ?? '', 'Unknown', 'number');
    dims[k].min = '0.0001';
    certainty[k] = select(
      name + ' evidence',
      kinds.map((t) => [t, t[0].toUpperCase() + t.slice(1)]),
      basis[k] || 'unknown'
    );
    return div('grid2', label(name, dims[k]), label('Evidence', certainty[k]));
  });
  const errors = note('', true);
  errors.hidden = true;
  errors.setAttribute('role', 'alert');
  const save = button('Use this vehicle', () => {}, 'primary');
  save.type = 'submit';
  form.onsubmit = (e) => {
    e.preventDefault();
    try {
      const vehicle = {};
      for (const [k, field] of Object.entries(fields)) {
        vehicle[k] = k === 'year' ? field.valueAsNumber : field.value.trim() || 'unknown';
      }
      const dimensions = {},
        evidence = {};
      for (const [k, f] of Object.entries(dims)) {
        if (!f.value) continue;
        dimensions[k] = Number((f.valueAsNumber * (inInches ? 25.4 : 1)).toFixed(6));
        evidence[k] = certainty[k].value;
      }
      const data = validateVehicle({
        format: FORMAT,
        vehicle,
        dimensions,
        basis: evidence,
        source: source.value.trim(),
        notes: notes.value.trim(),
        units: 'mm',
      });
      accept(asCar(data));
      closeDialog();
    } catch (err) {
      errors.hidden = false;
      errors.textContent = err.message;
      errors.scrollIntoView({ block: 'nearest' });
    }
  };
  form.append(
    txt(
      'Start with the year, make and model. Add the dimensions you know and leave the other fields blank. The project stays on this device.'
    ),
    div('grid2', ...identityInputs),
    section(
      'Dimensions',
      label('Input length unit', unit),
      ...dimensionInputs,
      small(
        'Track is measured between wheel center planes. Front overhang runs from the frontmost point to the front axle. Without that datum, body and axle diagrams stay separate.'
      )
    ),
    label('Sources and method', source),
    label('Notes', notes),
    errors,
    save,
    small('The active project stays in memory. Use Save project to keep a copy after the app closes.')
  );
  dialog(existing ? 'Edit vehicle' : 'Add any vehicle', form);
}
export function loadVehicle(accept) {
  return fileButton('Open project', '.json,application/json', 100000, async (file) => {
    let parsed;
    try {
      parsed = JSON.parse(await file.text());
    } catch {
      throw Error('Choose a valid vehicle JSON file.');
    }
    const car = asCar(parsed);
    accept(car);
    closeDialog();
  });
}
export function saveVehicle(car) {
  const safe = (car.year + '-' + car.make + '-' + car.model).replace(/[^a-z0-9-]+/gi, '-').slice(0, 80);
  jsonFile('REVision-' + safe + '.json', car.record);
}
export function newVehicle(add) {
  dialog(
    'Your garage',
    txt(
      'Explore the included vehicles or start a local project for any make. You can add a new vehicle without a 3D model.'
    ),
    button('Create a vehicle', () => vehicleDraft(null, add), 'primary', 'plus'),
    loadVehicle(add),
    note(
      'Vehicle projects store the entered specifications and references. They are separate from measured or reconstructed 3D geometry.'
    )
  );
}
