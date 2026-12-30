import { $, details, dialog, div, el, info, links, list, note, small, txt } from './ui.mjs';
import { summary, viewAccuracy } from './accuracy.mjs';

function scaleReport({ checks, heights }) {
  if (!checks.length) return null;
  const passed = checks.every((c) => c.match);
  const rows = checks.map((c) => [
    c.name,
    c.match ? c.reading + ' · matches' : c.reading + ' vs ' + c.target,
  ]);
  return div(
    'datum',
    el('strong', '', passed ? 'High confidence in axle spacing' : 'Axle spacing differs'),
    list(rows),
    small(
      'REVision checks both sides of the assembled model using the centers of the four tire bounds. The manual and brochure give these dimensions to 0.1 in.'
    ),
    heights?.every(Number.isFinite) && heights[0] !== heights[1]
      ? small(
          'Height remains unresolved. The manual gives ' +
            heights[0] +
            ' in and the brochure gives ' +
            heights[1] +
            ' in.'
        )
      : null
  );
}

function openAccuracy(report) {
  const sources = report.sources.map((key) => info.fleet.sources[key]).filter(Boolean);
  dialog(
    'Model accuracy and confidence',
    div('datum', el('strong', '', report.scope), el('span', 'value', summary(report))),
    txt(report.basis),
    ...(report.checks.length ? [scaleReport(report)] : []),
    note(report.limits, true),
    ...(sources.length ? [details('Sources', links(sources))] : []),
    details(
      'How to read the ratings',
      txt(
        'Accuracy describes what was modeled and checked. Confidence describes the evidence for the stated scope.'
      ),
      list([
        ['High', 'Specified values match a direct check.'],
        ['Moderate', 'References support the general form or values.'],
        ['Low', 'Important features rely on estimates.'],
        ['Unrated', 'There is no applicable check.'],
      ]),
      small(
        'A match at published precision does not establish a manufacturing tolerance. No rating certifies physical fit.'
      )
    )
  );
}

// Avoid replacing the focused control or repeating announcements during a drag.
export function displayAccuracy(report, control = $('accuracy')) {
  control.hidden = !report;
  if (!report) {
    control.onclick = null;
    control.replaceChildren();
    control.removeAttribute('aria-label');
    control.removeAttribute('title');
    return;
  }
  const text = summary(report) + ' · ' + report.scope;
  control.onclick = () => openAccuracy(report);
  if (control.title === text) return;
  control.title = text;
  control.setAttribute('aria-label', text + '. View evidence and limits');
  control.replaceChildren(
    el('span', '', 'Accuracy ', el('b', '', report.accuracy)),
    el('span', '', 'Confidence ', el('b', '', report.confidence)),
    el('span', 'accuracyInfo', 'i')
  );
}
export function benchAccuracy() {
  displayAccuracy(viewAccuracy('bench'), $('benchAccuracy'));
}
