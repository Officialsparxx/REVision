import { button, details, div, fileButton, input, label, list, note, number, select, small } from './ui.mjs';
import { decodeStl, limitMm, maxBytes } from './stl.mjs';
import { interiorViews } from './coach/riviera-cabin.mjs';
import {
  availableSlots,
  changedSlots,
  localSlot,
  slotMode,
  slotName,
  slotView,
  slotVisible,
} from './coach/cabin-slots.mjs';

const axes = ['X', 'Y', 'Z'];
const modeLabels = { stock: 'Stock', local: 'Local STL', empty: 'Empty' };
const alignment = [
  ['center', 'Match bounds centers · estimated'],
  ['origin', 'Keep STL origin in car coordinates'],
];
const unitsByCode = { mm: 'Millimetres', in: 'Inches', m: 'Metres' };
const summary = ({ format, triangles, unit }) =>
  [
    format + ' STL',
    number(triangles) + (triangles === 1 ? ' triangle' : ' triangles'),
    unitsByCode[unit],
  ].join(' · ');

// A staged file belongs only to the editor that picked it. Changing the
// vehicle, part or file invalidates the preview before it can alter the car.
function importer(panel, replacing, install) {
  const preview = div('stack');
  const units = select('Cabin STL units', Object.entries(unitsByCode), 'mm');
  const clear = () => preview.replaceChildren();
  units.onchange = clear;
  const pick = fileButton('Choose STL file', '.stl,model/stl', maxBytes, async (file) => {
    const waiting = small('Reading local mesh…');
    preview.replaceChildren(waiting);
    const active = () => panel.open && waiting.isConnected;
    try {
      const bytes = await file.arrayBuffer();
      if (!active()) return;
      const unit = units.value;
      const source = { ...decodeStl(bytes, unit), unit };
      const align = select('Initial alignment', alignment, 'center');
      const apply = button(
        replacing ? 'Replace local STL' : 'Use local STL',
        () => {
          if (panel.open && apply.isConnected) install(localSlot(source, align.value));
        },
        'primary'
      );
      preview.replaceChildren(
        small(summary(source)),
        list(axes.map((name, i) => [name + ' extent', number(source.max[i] - source.min[i], 5) + ' mm'])),
        small('Check a known dimension. Matching centers moves the mesh without resizing it.'),
        label('Initial alignment', align),
        div('grid2', apply, button('Cancel', clear))
      );
    } catch (error) {
      if (active()) preview.replaceChildren(note(error.message, true));
    }
  });
  pick.addEventListener('click', clear, { capture: true });
  panel.ontoggle = () => {
    if (!panel.open) clear();
  };
  return div(
    'stack',
    small('One binary or text STL, up to 16 MB and 200,000 triangles. Select its export units first.'),
    div('grid2', label('STL units', units), pick),
    preview
  );
}

function placement(slot, draw, refresh) {
  const changed = () => draw(true);
  function fields(values, title, limit) {
    return div(
      'grid3',
      ...axes.map((axis, i) => {
        const field = input(values[i], '', 'number');
        field.required = true;
        field.min = -limit;
        field.max = limit;
        field.oninput = () => {
          if (field.validity.valid) {
            values[i] = field.valueAsNumber;
            changed();
          }
        };
        field.onblur = () => {
          field.value = values[i];
        };
        return label(title + ' ' + axis, field);
      })
    );
  }
  const color = input(slot.color, '', 'color');
  color.oninput = () => {
    slot.color = color.value;
    changed();
  };
  return div(
    'stack',
    small(summary(slot.source)),
    label(
      'Alignment',
      select('Cabin part alignment', alignment, slot.align, (align) => {
        slot.align = align;
        changed();
      })
    ),
    small('Offsets in mm · +X left, +Y rearward, +Z up. Rotate in degrees about fixed X, Y, then Z.'),
    fields(slot.position, 'Move', limitMm),
    fields(slot.rotation, 'Turn', 360),
    div(
      'grid2',
      label('Part color', color),
      button('Reset offsets', () => {
        slot.position.fill(0);
        slot.rotation.fill(0);
        changed();
        refresh();
      })
    )
  );
}

const guidance = {
  shifter:
    'The stem, grip and release change together. The gate, indicator and sliding cover belong to the console.',
  console:
    'Includes storage, armrest, gear gate and console CD equipment. Choose Floor shifter separately if your model includes the lever.',
  dashTrim:
    'The wide instrument surround and its script change together. The glove box, gauges, vents and center stack stay in place.',
  bezel: 'Replaces the surround for the selected center stack. Radio and climate controls stay in place.',
  insertL:
    'Replaces just the gathered upholstery. The driver controls, armrest and speaker stay on the door.',
  insertR:
    'Replaces just the gathered upholstery. The passenger controls, armrest and speaker stay on the door.',
};

export function cabinSlotControls(cfg, rerender, draw, view) {
  const editor = div('stack');
  const slotIds = availableSlots(cfg);
  const options = slotIds.map((id) => [id, slotName(cfg, id) + ' · ' + modeLabels[slotMode(cfg, id)]]);
  const initial =
    [cfg.cabinSlotId, cfg.cabinView, slotIds.find((id) => slotView(id) === cfg.cabinView)].find((id) =>
      slotIds.includes(id)
    ) ?? 'wheel';
  const part = select('Cabin part', options, initial, (id) => {
    cfg.cabinSlotId = id;
    refresh();
  });
  const panel = details(
    'Cabin parts',
    label('Cabin part', part),
    editor,
    small(
      'Local files stay on this device. Visible imports appear in captures and visible-parts GLBs. Changing vehicle selection or reloading clears your edits.'
    )
  );
  function refresh() {
    const id = part.value;
    const slot = cfg.cabinSlots?.[id];
    const set = (next) => {
      cfg.cabinSlotId = id;
      cfg.cabinSlots ??= {};
      if (next) cfg.cabinSlots[id] = next;
      else delete cfg.cabinSlots[id];
      if (id === 'console') {
        delete cfg.consolePose;
        if (cfg.cabinView && !Object.hasOwn(interiorViews(cfg), cfg.cabinView)) cfg.cabinView = 'console';
      }
      rerender();
    };
    const modes = Object.entries(modeLabels).filter(([key]) => key !== 'local' || slot?.source);
    const controls = [
      label(
        'Show',
        select('Show cabin part', modes, slotMode(cfg, id), (mode) => set({ ...slot, mode }))
      ),
      small(
        id === 'wheel'
          ? cfg.separateWheel
            ? 'The wheel and its switches change together. The stock column, stalk and ignition stay in place.'
            : 'This model groups the wheel, switches, column, stalk and ignition together.'
          : (guidance[id] ?? 'Belts stay in place. Seat mounts and restraint clearances are unverified.')
      ),
    ];
    if (view)
      controls.push(
        button(
          'View this part',
          () => {
            cfg.cabinSlotId = id;
            view(slotView(id));
          },
          'minor',
          'eye'
        )
      );
    if (!slotVisible(cfg, id))
      controls.push(note('This view hides the selected part. Choose it in Explore interior to see changes.'));
    else if (slot?.mode === 'empty')
      controls.push(small('This assembly is hidden, including in its own close-up.'));
    if (slot?.mode === 'local') controls.push(placement(slot, draw, refresh));
    if (slot?.source) controls.push(button('Remove STL and restore stock', () => set(null)));
    controls.push(importer(panel, !!slot?.source, set));
    if (changedSlots(cfg).length)
      controls.push(
        button('Show all stock cabin parts', () => {
          for (const item of Object.values(cfg.cabinSlots)) item.mode = 'stock';
          rerender();
        })
      );
    editor.replaceChildren(...controls);
  }
  refresh();
  return panel;
}
