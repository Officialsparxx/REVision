import { button, details, div, ico, label, pressed, select, small } from './ui.mjs';
import { paintOptions } from './library.mjs';
import { finishInfo, listedLeathers, paintChoices, resetColors, trimsFor } from './coach/finishes.mjs';

// The two menus include the earlier samples. The swatches below them show
// only coded colors so a sample can never appear as a brochure selection.
function picker(year, title, choices, read, choose) {
  const menu = select(title, choices, read(), choose);
  const swatches = div('swatches finishSwatches');
  swatches.setAttribute('role', 'group');
  swatches.setAttribute('aria-label', year + ' Riviera · ' + title);
  const buttons = new Map();
  for (const [id, name, css] of choices) {
    if (!css) continue;
    const swatch = button('', () => choose(id), '');
    swatch.style.backgroundColor = css;
    swatch.title = name;
    swatch.setAttribute('aria-label', name);
    swatch.append(ico('check'));
    buttons.set(id, swatch);
    swatches.append(swatch);
  }
  return {
    field: label(title, menu),
    swatches,
    refresh() {
      const value = read();
      menu.value = String(value);
      for (const [id, swatch] of buttons) pressed(swatch, id === value);
    },
  };
}

export function finishControls(cfg, draw, hasCabin) {
  const year = cfg.finishYear ?? 1997;
  const exterior = paintChoices(paintOptions, cfg).map(([name, css], index) =>
    index < paintOptions.length ? [index, name + ' · Studio'] : [index, name, css]
  );
  const paint = picker(
    year,
    'Exterior paint',
    exterior,
    () => cfg.paint ?? 3,
    (id) => {
      cfg.paint = Number(id);
      update();
    }
  );
  const trim =
    hasCabin &&
    picker(
      year,
      'Interior finish',
      trimsFor(cfg),
      () => cfg.cabinTrim ?? 'gray',
      (id) => {
        if (id === 'gray') delete cfg.cabinTrim;
        else cfg.cabinTrim = id;
        update();
      }
    );
  const feedback = small('');
  feedback.setAttribute('role', 'status');
  const panel = details(
    hasCabin ? 'Paint and interior' : 'Exterior paint',
    small(year + ' US Riviera · Approximate colors.'),
    paint.field,
    paint.swatches,
    trim && trim.field,
    trim && trim.swatches,
    hasCabin && feedback,
    button(
      'Reset finishes',
      () => {
        resetColors(cfg);
        update();
      },
      'inline',
      'reset'
    )
  );
  function update() {
    panel.refresh();
    draw();
  }
  panel.refresh = () => {
    paint.refresh();
    if (!trim) return;
    trim.refresh();
    const choices = listedLeathers(cfg.paint, cfg);
    const pairing = finishInfo(cfg)?.pairing;
    if (cfg.silverArrow)
      feedback.textContent =
        pairing === 'Silver Arrow reference colors'
          ? 'Silver Arrow reference colors · Sterling Silver Metallic with gray leather.'
          : 'Custom colors. Reset finishes restores the Silver Arrow combination.';
    else if (year !== 1997)
      feedback.textContent = 'Year-specific paint and leather samples. Individual pairings are unverified.';
    else if (!choices)
      feedback.textContent = 'Choose a paint code to see the leather colors listed by Buick.';
    else if (pairing === '1997 brochure pairing')
      feedback.textContent = 'Buick listed this pairing for the 1997 Riviera.';
    else {
      const prefix = pairing === 'Custom pairing' ? 'Custom pairing. ' : '';
      const names = choices.map(([, name]) => name);
      feedback.textContent = prefix + 'Buick listed ' + new Intl.ListFormat('en').format(names) + '.';
    }
  };
  panel.refresh();
  return panel;
}
