import {
  button,
  check,
  details,
  div,
  download,
  explain,
  info,
  label,
  length,
  links,
  list,
  note,
  row,
  dialog,
  el,
  jsonFile,
  number,
  section,
  select,
  slider,
  small,
  title,
  units,
} from './ui.mjs';
import { exportGrandPrix, gpExtents, gpWheels, reassembleGrandPrix } from './coach/grand-prix.mjs';
import { compareGrandPrixPhoto, gpBrochure } from './coach/grand-prix-photo.mjs';
import { gpStudies, photoStudy } from './coach/grand-prix-systems.mjs';
import { sv } from './coach/elevation.mjs';
import { measureButton, table as grid } from './measure-dialog.mjs';
import { photoButton, photoPanel } from './photo-dialog.mjs';
import { update, grandPrixStudy } from './stage.mjs';

const pixels = (v) => (v > 0 ? '+' : '') + number(v, 1) + ' px';

function profilePlot({ rows }) {
  const svg = sv('svg', {
    class: 'sideDrawing',
    role: 'img',
    viewBox: '0 0 560 180',
    'aria-label': 'Photographed upper outline, model and signed vertical error at 31 positions',
  });
  const x = (r) => 20 + (r.x - 100) * 0.346,
    y = (z) => 12 + (z - 330) * 0.346;
  const scale = 28 / Math.max(10, ...rows.map((r) => Math.abs(r.delta)));
  const axis = 139;
  svg.append(
    sv('polyline', {
      points: rows.map((r) => x(r) + ',' + y(r.model)).join(' '),
      stroke: 'var(--plot-a)',
      fill: 'none',
      'stroke-width': 2,
    }),
    sv('line', { x1: 10, x2: 550, y1: axis, y2: axis, stroke: 'var(--sub)', 'stroke-dasharray': '4 4' })
  );
  for (const r of rows) {
    svg.append(
      sv('circle', {
        cx: x(r),
        cy: y(r.photo),
        r: 2.5,
        stroke: 'var(--plot-b)',
        fill: 'var(--panel)',
        'stroke-width': 1.6,
      }),
      sv('line', {
        x1: x(r),
        x2: x(r),
        y1: axis,
        y2: axis + r.delta * scale,
        stroke: 'var(--plot-a)',
        'stroke-width': 5,
      })
    );
  }
  const marker = sv('line', {
    y1: 6,
    y2: 175,
    stroke: 'var(--ink)',
    'stroke-width': 1.3,
    'stroke-dasharray': '3 3',
  });
  svg.append(marker);
  const readout = el('p', 'markCaption');
  readout.setAttribute('aria-live', 'polite');
  const worst = rows.reduce((a, b) => (Math.abs(a.delta) > Math.abs(b.delta) ? a : b));
  function inspect(index) {
    const r = rows[index];
    marker.setAttribute('x1', x(r));
    marker.setAttribute('x2', x(r));
    readout.textContent =
      'Column ' + r.x + ' · Photo ' + r.photo + ' · Model ' + number(r.model, 1) + ' · ' + pixels(r.delta);
  }
  inspect(rows.indexOf(worst));
  return div(
    'checkView',
    svg,
    div('checkLegend', el('span', 'measuredKey', 'Photo marks'), el('span', 'modelKey', 'Mesh profile')),
    readout,
    slider('Photograph column', rows.indexOf(worst), rows.length - 1, inspect),
    small(
      'Move from nose to tail. The bars magnify vertical differences. A downward bar puts the model below the photographed edge.'
    )
  );
}

function windowPlot(glass) {
  const svg = sv('svg', {
    class: 'sideDrawing',
    role: 'img',
    viewBox: '0 0 540 208',
    'aria-label': 'Left windows. Photograph marks and projected top and bottom edges of each model pane.',
  });
  const names = { front: 'Front', rear: 'Rear', quarter: 'Fixed' };
  const x = (r) => 20 + (r.x - 875) * 1.25,
    y = (z) => 10 + (z - 365) * 1.25;
  for (const { rows } of glass) {
    for (const edge of ['Top', 'Base']) {
      svg.append(
        sv('polyline', {
          points: rows.map((r) => x(r) + ',' + y(r['model' + edge])).join(' '),
          stroke: 'var(--plot-a)',
          fill: 'none',
          'stroke-width': 2,
        })
      );
      for (const r of rows)
        svg.append(
          sv('circle', {
            cx: x(r),
            cy: y(r['photo' + edge]),
            r: 3.5,
            stroke: 'var(--plot-b)',
            fill: 'var(--panel)',
            'stroke-width': 1.8,
          })
        );
    }
  }
  const all = glass.flatMap((g) => g.rows);
  const marker = sv('line', {
    y1: 6,
    y2: 203,
    stroke: 'var(--ink)',
    'stroke-width': 1.3,
    'stroke-dasharray': '3 3',
  });
  svg.append(marker);
  const readout = el('p', 'markCaption');
  readout.setAttribute('aria-live', 'polite');
  function inspect(index) {
    const r = all[index];
    marker.setAttribute('x1', x(r));
    marker.setAttribute('x2', x(r));
    readout.textContent =
      'Column ' +
      r.x +
      ' · Top ' +
      pixels(r.topDelta) +
      ' · Base ' +
      pixels(r.baseDelta) +
      ' · Height ' +
      pixels(r.spanDelta);
  }
  inspect(0);
  return details(
    'Check 15 side glass sections',
    div(
      'checkView',
      svg,
      div('checkLegend', el('span', 'measuredKey', 'Photo marks'), el('span', 'modelKey', 'Glass edges')),
      readout,
      slider('Window column', 0, all.length - 1, inspect)
    ),
    grid(
      ['Pane', 'Top', 'Base', 'Height'],
      glass.map((g) => [names[g.pane], pixels(g.top), pixels(g.base), pixels(g.span)])
    ),
    small(
      'These are mean differences in pixels. Negative edges sit higher in the model. Positive height means a taller opening. The fixed pane has only two readings. Seals, reflections and the camera all affect this check.'
    )
  );
}

function studyAction(caption, run, icon) {
  const action = button(
    caption,
    async () => {
      action.disabled = true;
      action.setAttribute('aria-busy', 'true');
      try {
        const model = await grandPrixStudy();
        if (action.isConnected) run(model);
      } catch (err) {
        if (action.isConnected) explain(err);
      } finally {
        action.disabled = false;
        action.removeAttribute('aria-busy');
      }
    },
    'minor',
    icon
  );
  return action;
}

function comparison(car, variant, option, ref, study) {
  return studyAction('Compare with the 1997 brochure', (model) => {
    const result = compareGrandPrixPhoto(model.families.values(), study);
    const source = info.fleet.sources[gpBrochure.source];
    dialog(
      '1997 GTP sedan · Photo check',
      div(
        'checkBody',
        small(study.status + ' · ' + gpBrochure.photo),
        profilePlot(result),
        div(
          'checkSummary',
          div(
            '',
            el('b', '', number(result.medianAbsolute, 1) + ' px'),
            small('Median absolute height difference')
          ),
          div('', el('b', '', number(result.maxAbsolute, 1) + ' px'), small('Largest height difference'))
        ),
        small(
          'The camera uses the two hubs and rim diameters. The body outline, windows and bumper ends were kept out of that alignment. All readings use the assembled exterior.'
        ),
        result.outlines &&
          small(
            'The brochure keeps the original wheel registration for comparison with the earlier body. These marks helped shape the glass and roof. Use a separate photo for an independent check.'
          ),
        windowPlot(result.glass),
        details(
          'Windshield and rear glass edges',
          grid(
            ['Border', 'Rows', 'Mean', 'Largest'],
            [...result.borders, ...(result.outlines || [])].map((b, i) => [
              (b.pane === 'windshield' ? 'Front' : 'Rear') +
                (i < result.borders.length ? ' seal' : ' outline'),
              String(b.rows.length),
              number(b.meanAbsolute, 1) + ' px',
              number(b.maxAbsolute, 1) + ' px',
            ])
          ),
          small(
            'Absolute horizontal distances from the photographed dark edge at fixed image rows. A shallow curve magnifies differences. Reflections and the fold make the edge uncertain.'
          ),
          result.outlines &&
            small(
              'The seal tracks the rubber alone. The outline includes the entire pane, its dark band and seal. Curved glass can project beyond the rubber in this view.'
            )
        ),
        title('How camera angle changes the bumper readings', 3),
        grid(
          ['Yaw', 'Nose', 'Tail'],
          result.sensitivity.map((v) => [number(v.yaw, 2) + '°', pixels(v.noseDelta), pixels(v.tailDelta)])
        ),
        small(
          'The middle row is the reference. Positive means farther right on the page. Moving the camera by 2° either way holds the hub marks fixed.'
        ),
        note(
          'The ad spans a page fold. The lens, cropping and retouching are unknown. Image differences cannot establish errors in millimetres.',
          true
        ),
        row(
          button(
            'Align a local copy',
            () => photoPanel(car, variant, option, ref, gpBrochure, null, study),
            'minor'
          ),
          button(
            'Save check data',
            () => jsonFile('REVision-1997-GTP-sedan-photo-check.json', result),
            'minor',
            'download'
          )
        ),
        links([source])
      )
    );
  });
}

function studyViews(cfg, rerender) {
  const choices = [
    ['cabin', 'Cabin'],
    ['dash', 'Dashboard'],
    ['bay', 'Engine bay'],
    ['engine', 'Powertrain'],
    ['under', 'Underbody'],
    ['front', 'Front hubs'],
    ['corners', 'Wheel faces'],
    ['glass', 'Roof and glass'],
  ];
  return div(
    'grid2',
    ...choices.map(([key, name]) => {
      const id = 'study.' + key;
      const control = button(name, () => {
        cfg.only = cfg.only === id ? '' : id;
        cfg.spread = 0;
        rerender();
      });
      control.setAttribute('aria-pressed', String(cfg.only === id));
      control.title = gpStudies[key][0];
      return control;
    })
  );
}

function isolate(cfg, rerender) {
  const choices = [
    ['', cfg.expanded ? 'Assembled car' : 'Entire exterior'],
    ...(cfg.expanded ? Object.entries(gpStudies).map(([key, [name]]) => ['study.' + key, name]) : []),
    ...Object.entries(cfg.layers).map(([key, name]) => ['layer.' + key, 'Layer · ' + name]),
    ...[...cfg.parts]
      .filter(([, p]) => !p.blade || p.blade === cfg.blade)
      .map(([key, p]) => [key, p.name])
      .sort((a, b) => a[1].localeCompare(b[1], 'en')),
  ];
  function show(key) {
    cfg.only = key;
    cfg.spread = 0;
    rerender();
  }
  return {
    field: label('Isolate a part', select('Isolate a part', choices, cfg.only, show)),
    pick: (mesh) => {
      const key = mesh?.parent?.userData?.piece;
      if (cfg.parts.has(key)) show(cfg.only === key ? '' : key);
    },
  };
}

function visibility(cfg, rerender, refresh) {
  if (cfg.only) return null;
  const boxes = Object.entries(cfg.layers).map(([id, name]) =>
    check(name, !cfg.hidden.has(id), (on) => {
      if (on) cfg.hidden.delete(id);
      else cfg.hidden.add(id);
      refresh();
      update(true, true);
    })
  );
  return details(
    'Visible layers',
    cfg.expanded &&
      small(
        'The backings and simple wheel housings are the earlier exterior placeholders. The comparison harness belongs to another application.'
      ),
    div('grid2', ...boxes),
    small('The optional heater grid illustrates heated rear glass. Its trace count and layout are unknown.'),
    small(
      'The manual inside mirror uses a replacement part length. Its mount is estimated. The electrochromic alternative is omitted.'
    ),
    button(
      cfg.expanded ? 'Show assembly layers' : 'Show all layers',
      () => {
        cfg.hidden.clear();
        if (cfg.expanded) for (const k of ['backing', 'liners', 'wireGuide']) cfg.hidden.add(k);
        rerender();
      },
      'inline',
      'layers'
    )
  );
}

function partMeasurements(cfg, table) {
  const result = div('advanced');
  const panel = details(
    'Assembled dimensions',
    result,
    small(
      'Spans follow the car axes from the midpoint between the front hubs. Readings use the visible parts in their assembled positions, even when separated on screen.'
    ),
    small(
      'These are model bounds. Surface lengths, openings, manufacturing tolerances and fit require separate checks.'
    )
  );
  function refresh() {
    const data = gpExtents(table, cfg);
    if (!data) {
      result.replaceChildren(small('Show a layer to measure it.'));
      return;
    }
    const value = (mm) => (units() === 'in' ? number(mm / 25.4, 3) : number(mm, 1));
    const single = data.parts.length === 1 ? data.parts[0] : null;
    result.replaceChildren(
      small(
        (single ? single.name : data.parts.length + ' visible parts') +
          ' · ' +
          number(data.triangles, 0) +
          ' triangles'
      ),
      grid(
        [units(), 'Min', 'Max', 'Span'],
        data.axes.map((axis, i) => [axis, value(data.min[i]), value(data.max[i]), value(data.span[i])])
      ),
      small(single ? single.status : 'Includes the full width of all selected parts, including any mirrors.'),
      button(
        'Save measurements · JSON',
        () => jsonFile('REVision-1997-GTP-sedan-' + (cfg.only || 'visible') + '-mm.json', data),
        'minor',
        'download'
      )
    );
  }
  refresh();
  return { panel, refresh };
}

function exportPanel(cfg, table) {
  const save = studyAction(
    'Export visible parts · GLB',
    (model) => {
      model.finish(cfg);
      const file = exportGrandPrix(model.families.values(), cfg, table);
      const parts = [
        'REVision',
        '1997-Grand-Prix-GTP-sedan',
        cfg.expanded ? 'visual-assembly-study' : 'visual-exterior-study',
        cfg.blade === 'service' ? '22in' : '20in',
        cfg.wheel,
        cfg.only,
      ];
      download(parts.filter(Boolean).join('-') + '.glb', file, 'model/gltf-binary');
    },
    'download'
  );
  return details(
    'Use in Blender',
    save,
    small(
      'Assembled positions in metres, origin midway between the front hubs. GLB uses 32-bit coordinates. The native study keeps 64-bit millimetres. Open surfaces cannot establish fit.'
    )
  );
}

export function grandPrixControls({ cfg, car, variant, option, ref, assembly, inspect, rerender }) {
  const study = info.geometry.gp97;
  const measured = study.inspection;
  const parts = inspect ? isolate(cfg, rerender) : {};
  const bounds = partMeasurements(cfg, study);
  const reset = button(
    'Reassemble',
    () => {
      reassembleGrandPrix(cfg);
      rerender();
    },
    'inline',
    'reset'
  );
  const equipment = details(
    'Wheels, brakes and wipers',
    label(
      'Wheel finish',
      select('Wheel finish', Object.entries(gpWheels), cfg.wheel, (id) => {
        cfg.wheel = id;
        update();
      })
    ),
    small(
      'The US brochure shows polished wheels on the red GTP. Paint and wheel combinations are illustrative.'
    ),
    small(
      'Five-spoke 16 × 6.5 in wheel with P225/60R16 and a 5 × 115 mm bolt circle. The +52 mm offset, tire deflection and spoke depths are estimates.'
    ),
    small(
      'Each wheel has five black GM 10028614 covers. Depth is 29 mm. The 19 mm hex follows Dorman 611-605. Position and barrel shape are estimates. Threads and nuts are omitted.'
    ),
    list([
      ['Front rotor · vented', length(278, 0) + ' × ' + length(32.2, 1)],
      ['Rear rotor · solid', length(278, 0) + ' × ' + length(11, 1)],
    ]),
    small(
      'Service diameter and new thickness. Rotor height, bore and hole layout use replacement references. One catalog lists the rear holes on 118 mm, another on 115 mm. The calipers are schematic. Fit remains unverified.'
    ),
    cfg.expanded &&
      small(
        'The front hubs use a 513121 reference and five M12 × 1.5 studs per side. The stud circle is 115 mm. Rotor hole centers lie on 118 mm. Knuckle clocking and pilot depths are unverified.'
      ),
    info.geometry.chassis &&
      small(
        'The separate front frame uses a provisional hub. Its flange and the estimated rotor web overlap by about 7 mm in a common frame. The mounting surfaces are unresolved.'
      ),
    label(
      'Wiper blades',
      select(
        'Wiper blades',
        [
          ['manual', '20 in · owner’s manual'],
          ['service', '22 in · service catalog'],
        ],
        cfg.blade,
        (id) => {
          if (cfg.parts.get(cfg.only)?.blade)
            cfg.only = cfg.only.replace('.' + cfg.blade + '.', '.' + id + '.');
          cfg.blade = id;
          rerender();
        }
      )
    ),
    small('Two documented lengths. The installed pair, arm geometry and park positions remain unverified.')
  );
  const record = details(
    'Mesh dimensions and evidence',
    list([
      ['Length', length(measured.length, 1)],
      ['Body width', length(measured.width, 1)],
      ['With mirrors', length(measured.withMirrors, 1)],
      ['Height', length(measured.height, 1)],
    ]),
    small(
      'Measured on the model. The 1997 manual lists a body width of 1,845 mm. The drawing used for the shell is 1 mm wider. Paint codes come from the US brochure. The colors and finishes are illustrative.'
    ),
    small(
      cfg.expanded
        ? 'The glass study uses sedan references. The body openings, cabin, suspension and drivetrain positions are estimates. Grouped survey dimensions informed the trial.'
        : 'The roof joints, badges, lettering, lamp interiors and wiper details are estimates. Dark backings stand in for the unmodeled cabin and underside.'
    ),
    links(
      ['gp1997book', 'gp', 'gp98Guide', 'gpRim1997', 'G97Disc', 'cvdata', 'cvguide'].map(
        (k) => info.fleet.sources[k]
      )
    ),
    links([
      [
        'Front rotor reference',
        'https://www.r1concepts.com/product-details/1997-Pontiac-Grand-Prix-Geospec-Rotors-Ceramic-Series/2030411',
        'R1 Concepts WDWH1-52004',
      ],
      [
        'Rear rotor reference',
        'https://www.r1concepts.com/product-details/1997-Pontiac-Grand-Prix-Geospec-Rotors-Ceramic-Series/2030408',
        'R1 Concepts WDWH1-52003',
      ],
      [
        'Alternate rear rotor',
        'https://www.aydtr.com/Uploads/media/NewtoRange/Light_Commercial/2022/06/ayd-newtorangejune-discs-2022.pdf#page=7',
        'AYD 10-50653 · alternative opening circle',
      ],
      [
        'GM roof molding 22743310',
        'https://parts.chevrolet.com/product/gm-genuine-parts-roof-panel-joint-finish-molding-22743310',
        'Service width only. Position follows the 1997 plan view.',
      ],
      [
        '1997 wiper catalog',
        'https://www.gmpartsgiant.com/parts-list/1997-pontiac-grand_prix/windshield_wiper_mirrors_instrument_panel_console_doors/wiper_system_windshield.html',
        'Service insert 22155433. The manual lists a different blade length.',
      ],
      [
        '1997 wheel catalog',
        'https://www.gmpartsgiant.com/parts-list/1997-pontiac-grand_prix/brakes_rear_axle_propeller_shaft_wheels_tires/wheels_wheel_covers.html',
        'QD1 finish codes, valve and black wheel nut cover 10028614.',
      ],
      [
        'Dorman 611-605',
        'https://www.dormanproducts.com/p-16028-611-605.aspx',
        'Replacement cover with 19 mm hex and 29 mm depth.',
      ],
      [
        '1997 rear lighting',
        'https://www.gmpartsgiant.com/parts-list/1997-pontiac-grand_prix/starter_generator_ignition_electrical_lamps/lamps_rear.html',
        'High mount stop lamp 5978326. Tail lamps 5978571 and 5978572. Outline and depth estimated.',
      ],
      [
        'Rear marker lenses',
        'https://www.autopartsprime.com/p/1997-pontiac-grand-prix-tail-light',
        'TYC replacement lenses are red and clear on both sides.',
      ],
      [
        '1997 outside mirrors',
        'https://www.buick.com/ownercenter/content/dam/gmownercenter/gmna/dynamic/manuals/1997/pontiac/grand_prix/1997_pontiac_grand_prix_owners.pdf#page=128',
        'The manual identifies a convex passenger mirror. Its radius and adjustment are estimates.',
      ],
      [
        'Left and right mirror glass',
        'https://www.thewrenchmonkey.ca/auto-parts/pontiac/grand-prix/1997/door-mirror-glass',
        'Burco 2668 and 3573 replacement dimensions. The original glass sizes remain unverified.',
      ],
      [
        'Inside mirror 13524917',
        'https://parts.chevrolet.com/product/gm-genuine-parts-inside-rearview-mirror-13524917',
        'Replacement length of 257.25 mm. Original dimensions unverified.',
      ],
    ])
  );
  const panel = section(
    div('spread', title(inspect ? 'Body study' : cfg.expanded ? 'Assembly' : 'Exterior', 3, 'layers'), reset),
    small('1997 GTP sedan · Original-resolution surfaces'),
    note(
      cfg.expanded
        ? 'Visual assembly study. Cabin, L67 installation, chassis and line routes include schematic geometry. Fit and clearances remain unverified.'
        : 'Visual exterior study. Glass positions and roof width remain open. No interior, powertrain or verified mounting geometry.'
    ),
    cfg.expanded && inspect ? studyViews(cfg, rerender) : null,
    parts.field,
    cfg.expanded && ['study.dash', 'study.cabin'].includes(cfg.only)
      ? small(
          'Choose Gauges for a closer look through the steering wheel. Both perspective views are inspection positions.'
        )
      : null,
    cfg.expanded && cfg.parts.get(cfg.only)?.note ? small(cfg.parts.get(cfg.only).note) : null,
    small(
      inspect
        ? 'Select a surface to isolate it. Select it again to return to the assembly.'
        : 'Body study lets you isolate parts, compare a photo or export a GLB.'
    ),
    assembly.amount,
    visibility(cfg, rerender, bounds.refresh),
    bounds.panel,
    equipment,
    row(
      measureButton(car, variant, option, ref, study),
      inspect ? photoButton(car, variant, option, ref, null, photoStudy(study)) : null
    ),
    inspect && cfg.expanded
      ? small(
          'For your own photo, mark the center of each wheel cap. This uses the revised cap depth, camber and toe.'
        )
      : null,
    inspect ? comparison(car, variant, option, ref, study) : null,
    inspect ? exportPanel(cfg, study) : null,
    record
  );
  panel.classList.add('bodyControls');
  return { panel, pick: parts.pick };
}
