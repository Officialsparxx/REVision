import {
  button,
  closeDialog,
  dialog,
  div,
  download,
  el,
  explain,
  fileButton,
  input,
  jsonFile,
  label,
  note,
  number,
  segment,
  small,
  title,
} from './ui.mjs';
import { newLayer } from './layout-core.mjs';
import { plateFormat, validatePlate } from './plate-design.mjs';
import { plateGeometry, plateStl } from './plate-mesh.mjs';

function drawing(part, cuts) {
  const svg = (tag, attributes) => {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    return node;
  };
  const { width, depth, shape } = part;
  const w = width / 2,
    d = depth / 2,
    pad = Math.max(w, d) * 0.18;
  const plan = svg('svg', {
    viewBox: [-w - pad, -d - pad, width + 2 * pad, depth + 2 * pad].join(' '),
    role: 'img',
    'aria-label': 'Plate viewed from above, +X right, +Y up',
  });
  const contour =
    shape === 'round' ? svg('circle', { r: w }) : svg('rect', { x: -w, y: -d, width, height: depth });
  contour.setAttribute('fill', 'var(--tint)');
  plan.append(contour);
  if (part.holes) plan.append(svg('circle', { r: part.pcd / 2, class: 'guide' }));
  for (const { x, y, diameter } of cuts) {
    plan.append(svg('circle', { cx: x, cy: -y, r: diameter / 2, fill: 'var(--panel)' }));
  }
  plan.append(svg('path', { d: `M${-w - pad},0H${w + pad}M0,${-d - pad}V${d + pad}`, class: 'guide' }));
  return plan;
}

export function plateSummary(part) {
  const outline =
    part.shape === 'round'
      ? 'Ø ' + number(part.width, 5)
      : number(part.width, 5) + ' × ' + number(part.depth, 5);
  return [
    outline + ' × ' + number(part.thickness, 5) + ' mm',
    part.bore ? 'Bore Ø ' + number(part.bore, 5) : '',
    part.holes ? part.holes + ' × Ø ' + number(part.holeDiameter, 5) + ' on Ø ' + number(part.pcd, 5) : '',
  ]
    .filter(Boolean)
    .join(' · ');
}

export function editPlate(accept, current = null, initial = current?.source) {
  let shape = initial?.shape || 'round';
  const numeric = (value) => input(value ?? '', '', 'number');
  const width = numeric(initial?.width),
    depth = numeric(initial?.depth);
  const thickness = numeric(initial?.thickness),
    bore = numeric(initial?.bore || '');
  const holes = numeric(initial?.holes ?? 0),
    pcd = numeric(initial?.pcd || '');
  const diameter = numeric(initial?.holeDiameter || ''),
    phase = numeric(initial?.phase ?? 0);
  const name = input(current?.label || '', 'Optional name', 'text', 64);
  const wLabel = label('Diameter', width),
    dLabel = label('Depth', depth);
  for (const f of [width, depth, thickness, holes, pcd, diameter, phase]) f.required = true;
  holes.min = 0;
  holes.max = 32;
  holes.step = 1;
  const pattern = div(
    'grid3',
    label('Hole Ø', diameter),
    label('Pitch circle Ø', pcd),
    label('Start angle °', phase)
  );
  const preview = div('platePreview');
  const feedback = div('small');
  feedback.setAttribute('aria-live', 'polite');
  const error = note('', true);
  error.hidden = true;
  error.setAttribute('role', 'alert');
  const form = el('form', 'stack');
  const read = () => ({
    kind: 'plate',
    format: plateFormat,
    units: 'mm',
    shape,
    width: width.valueAsNumber,
    depth: shape === 'round' ? width.valueAsNumber : depth.valueAsNumber,
    thickness: thickness.valueAsNumber,
    bore: bore.value === '' ? 0 : bore.valueAsNumber,
    holes: holes.valueAsNumber,
    pcd: pattern.hidden ? 0 : pcd.valueAsNumber,
    holeDiameter: pattern.hidden ? 0 : diameter.valueAsNumber,
    phase: pattern.hidden ? 0 : phase.valueAsNumber,
  });
  function refresh() {
    error.hidden = true;
    dLabel.hidden = depth.disabled = shape === 'round';
    wLabel.firstChild.textContent = shape === 'round' ? 'Outside Ø' : 'Width';
    pattern.hidden = !(holes.valueAsNumber > 0);
    for (const field of [diameter, pcd, phase]) field.disabled = pattern.hidden;
    const part = read();
    try {
      const { cuts, volume } = validatePlate(part);
      preview.replaceChildren(drawing(part, cuts));
      feedback.textContent = 'Plan view · ' + number(volume, 3) + ' mm³ nominal volume';
    } catch (e) {
      preview.replaceChildren(small('Enter dimensions for a scaled plan view.'));
      feedback.textContent =
        width.value && thickness.value && (depth.disabled || depth.value) ? e.message : '';
    }
  }
  const submit = button(current ? 'Apply design' : 'Add to layout', () => {}, 'primary', 'plus');
  submit.type = 'submit';
  const open = fileButton(
    'Open part JSON',
    '.json,application/json',
    12000,
    async (file) => {
      if (!open.isConnected) return;
      const source = JSON.parse(await file.text());
      validatePlate(source);
      if (open.isConnected) editPlate(accept, null, source);
    },
    'inline'
  );
  form.oninput = refresh;
  form.onsubmit = (event) => {
    event.preventDefault();
    try {
      const source = read();
      // Confirm this outline can be drawn before adding it to the undo stack.
      plateGeometry(source).dispose();
      const label = name.value.trim() || (shape === 'round' ? 'Round plate' : 'Rectangular plate');
      accept(current ? { ...current, label, source } : newLayer(source, label));
      closeDialog();
    } catch (e) {
      error.textContent = e.message;
      error.hidden = false;
    }
  };
  form.append(
    div('spread', title('Plate · mm', 3), current ? null : open),
    segment(
      'Plate shape',
      [
        ['round', 'Round'],
        ['rectangle', 'Rectangular'],
      ],
      shape,
      (id) => {
        shape = id;
        refresh();
      }
    ),
    div(
      'plateFields',
      div('stack', preview, feedback),
      div(
        'stack',
        div(
          'grid2',
          wLabel,
          dLabel,
          label('Thickness', thickness),
          label('Center bore Ø', bore),
          label('Pattern holes', holes)
        ),
        pattern,
        label('Layer name', name)
      )
    ),
    small(
      'Origin at the center of the lower face. Thickness extends along +Z. Holes go through the plate. Angles start at +X and turn toward +Y.'
    ),
    small(
      'Local design only. Save the part or layout before closing. Dimensions and fit are your own to verify.'
    ),
    error,
    div('grid2 plateActions', button('Cancel', closeDialog), submit)
  );
  dialog(current ? 'Edit part design' : 'Create a part', form);
  refresh();
}

export function plateTools(layer, update) {
  const part = layer.source;
  const stem = 'REVision-' + part.shape + '-plate';
  const stl = button(
    'Export STL',
    () => {
      try {
        download(stem + '-mm.stl', plateStl(part), 'model/stl');
      } catch (e) {
        explain(e);
      }
    },
    'minor',
    'download'
  );
  return div(
    'stack',
    small(plateSummary(part)),
    button('Edit design', () => editPlate(update, layer), 'minor', 'edit'),
    div(
      'grid2',
      button('Save part JSON', () => jsonFile(stem + '.json', part)),
      stl
    ),
    small(
      'The part JSON saves only the editable shape. The STL is a mesh in millimetres. Both exclude placement and notes.'
    )
  );
}
