import { DoubleSide, MeshStandardMaterial } from 'three';
import { themeColor as color } from '../appearance.mjs';
import {
  $,
  button,
  check,
  details,
  dialog,
  div,
  download,
  el,
  explain,
  info,
  label,
  select,
  small,
} from '../ui.mjs';
import { projectPair, visibleAssembly } from '../stage.mjs';
import { initialStudy, inspectPower } from './inspection.mjs';
import { engineFrame, projectedEngine } from './scene.mjs';
import { modelChanges } from './study-parts.mjs';
import { railCaption, railMarkers } from './rail-check.mjs';

const w = 1240,
  h = 850,
  top = 174,
  foot = 154;
const sans = '"Segoe UI",system-ui,sans-serif';
function panel(image, slot, view, angle, spread, highlighted, review) {
  const { comparison: s } = view.power;
  const pulley = s.drive ? s.drive.inches + ' in ' + (s.drive.modular ? 'modular' : 'press-fit') : '';
  const option = [s.throttle, pulley, s.stack].filter(Boolean).join('   /   ');
  const fuel = [s.fuel, s.cover ? 'Cover shown' : '', spread ? 'Separated ' + spread + '%' : '']
    .filter(Boolean)
    .join('   /   ');
  const canvas = el('canvas');
  canvas.width = w;
  canvas.height = top + h + foot;
  canvas.setAttribute('role', 'img');
  canvas.setAttribute(
    'aria-label',
    [slot, s.title, s.donor, view.label, angle, option, fuel, review, 'Visual concept, fit unverified']
      .filter(Boolean)
      .join('. ')
  );
  const ctx = canvas.getContext('2d');
  const bg = ctx.createRadialGradient(w / 2, top + h * 0.53, 0, w / 2, top + h * 0.53, w * 0.59);
  bg.addColorStop(0, color('stage-light'));
  bg.addColorStop(1, color('stage-rim'));
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, w, canvas.height);
  ctx.drawImage(image, 0, top);
  const line = (value, y, size, ink, weight = 600, font = sans) => {
    ctx.fillStyle = color(ink);
    ctx.font = weight + ' ' + size + 'px ' + font;
    ctx.fillText(value, 48, y, w - 96);
  };
  line(
    info.brand.name +
      '   /   3800   /   BUILD ' +
      slot +
      '   /   ' +
      view.label.toUpperCase() +
      (highlighted ? '   /   CHANGES HIGHLIGHTED' : ''),
    53,
    27,
    'accent',
    700,
    'Consolas, monospace'
  );
  line(s.title, 116, 54, 'ink', 700);
  line([s.donor || 'Series II reference', s.upper, angle].join('   /   '), 163, 30, 'sub');
  line(option, top + h + 38, 33, 'ink');
  line(fuel, top + h + 82, 29, 'sub');
  line(
    review
      ? 'CONCEPT   /   FIT UNVERIFIED   /   ' + review.toUpperCase()
      : 'VISUAL CONCEPT   /   ESTIMATED GEOMETRY   /   FIT UNVERIFIED',
    top + h + 128,
    25,
    'accent',
    700,
    'Consolas, monospace'
  );
  return canvas;
}

function partList(views, { onlyA, onlyB, moved, shared }) {
  const signature = (heading, ids, view) =>
    ids.length
      ? div(
          '',
          el('strong', '', heading + ' · ' + ids.length),
          small(ids.map((id) => view.power.meta.components[id].name).join(' · '))
        )
      : null;
  return details(
    'Model changes · ' + (onlyA.length + onlyB.length + moved.length),
    signature('Only in A', onlyA, views[0]),
    signature('Only in B', onlyB, views[1]),
    signature('Different position or rotation', moved, views[0]),
    small(
      shared.length +
        ' shared model parts have the same pose. Shared references may represent different production parts. Missing geometry can also reflect a modeling limit.'
    )
  );
}

function drawFrames(frames, angle, highlight, changes, reviews) {
  const paint = highlight
    ? new MeshStandardMaterial({ color: color('accent'), side: DoubleSide, roughness: 0.53, metalness: 0.24 })
    : null;
  const marks = [];
  try {
    const bounds = projectedEngine(frames.flat());
    for (const [i, { power, visible }] of reviews.entries()) {
      const dots = railMarkers(power.review, visible);
      if (dots) {
        frames[i].push(dots.group);
        marks.push(dots);
      }
    }
    if (paint) {
      const marked = new Set([...changes.onlyA, ...changes.onlyB, ...changes.moved]);
      for (const group of frames.flat()) {
        if (!marked.has(group.userData.piece)) continue;
        for (const mesh of group.children) if (mesh.isMesh) mesh.material = paint;
      }
    }
    return projectPair('combinations', frames, bounds, angle, w, h);
  } finally {
    for (const dots of marks) dots.dispose();
    paint?.dispose();
  }
}

async function save(panels) {
  const sheet = el('canvas');
  sheet.width = 2 * w + 4;
  sheet.height = panels[0].height;
  const ctx = sheet.getContext('2d');
  ctx.fillStyle = color('edge');
  ctx.fillRect(0, 0, sheet.width, sheet.height);
  panels.forEach((canvas, i) => ctx.drawImage(canvas, (w + 4) * i, 0));
  const png = await new Promise((resolve) => sheet.toBlob(resolve, 'image/png'));
  if (!png) throw Error('Could not render the comparison image.');
  download('REVision-3800-A-B-concepts.png', png, 'image/png');
}

// Both panels use the intersection of available system filters. A part missing
// from one build must not silently expand that panel to the complete engine.
export function pairedView(powers, state) {
  const [a, b] = powers.map((power) => inspectPower(power, initialStudy()));
  const systems = [...a.bySystem].filter(([key]) => b.bySystem.has(key)).map(([key, v]) => [key, v.label]);
  const angles = [['', 'Current angle'], ...[...$('view').options].map((o) => [o.value, o.textContent])];
  const selected = systems.some(([id]) => id === state.system) ? state.system : 'all';
  const images = div('pairedImages');
  const system = select('Compare system', systems, selected, refresh);
  const angle = select('Compare angle', angles, '', refresh);
  const report = div('studyDifferences');
  let panels,
    highlight = false;
  function refresh() {
    try {
      const groups = [...visibleAssembly('combinations')];
      const views = powers.map((power) => inspectPower(power, { ...initialStudy(), system: system.value }));
      const frames = views.map((view) => engineFrame(groups, view, state.spread, true));
      const changes = modelChanges(...views);
      const review = system.value === 'railCheck';
      const captions = views.map(({ power }) => (review ? railCaption(power.review, state.spread) : ''));
      const canvases = drawFrames(
        frames,
        angle.value,
        highlight,
        changes,
        review && !state.spread ? views : []
      );
      const name = angle.selectedOptions[0].textContent;
      panels = canvases.map((canvas, i) =>
        panel(canvas, i ? 'B' : 'A', views[i], name, state.spread, highlight, captions[i])
      );
      const open = report.querySelector('details')?.open;
      const rows = partList(views, changes);
      rows.open = !!open;
      report.replaceChildren(
        ...(review
          ? [
              small('A · ' + captions[0] + '. B · ' + captions[1] + '.'),
              small(views[0].power.review.evidence.scope),
            ]
          : []),
        rows
      );
      images.replaceChildren(
        ...panels.map((canvas, i) => {
          const { title, donor, throttle, fuel, stack, drive } = views[i].power.comparison;
          const diameter = drive ? drive.inches + ' in ' + (drive.modular ? 'modular' : 'press-fit') : '';
          return el(
            'figure',
            'pairedPanel',
            canvas,
            el(
              'figcaption',
              '',
              el('strong', '', (i ? 'B' : 'A') + ' · ' + title),
              small([donor, throttle, diameter, stack, fuel].filter(Boolean).join(' / '))
            )
          );
        })
      );
      return true;
    } catch (err) {
      explain(err);
      return false;
    }
  }
  if (!refresh()) return;
  dialog(
    '3800 · Side by side',
    div(
      'pairedControls',
      label('System', system),
      label('Angle', angle),
      check('Highlight changes', highlight, (value) => {
        highlight = value;
        refresh();
      }),
      button('Save comparison', () => save(panels).catch(explain), 'minor', 'download')
    ),
    images,
    report,
    small(
      'Both builds use the same scale and angle. The models include estimated geometry and reference parts. Physical fit is unverified.'
    )
  );
}
