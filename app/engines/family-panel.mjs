import { button, closeDialog, dialog, div, info, label, links, note, select, small, title } from '../ui.mjs';
import { families, familyIndex, familyKey, donorRecord } from './family.mjs';

function guide(cars, selection, pick) {
  const index = familyIndex(cars);
  const content = div('stack');
  function change(id) {
    const entries = index.get(id);
    const { title: heading, years, detail } = families[id];
    const records = entries.map(({ car, variant }, i) => [
      i,
      [car.year, car.make, car.model, variant.trim].join(' '),
    ]);
    const application = select('3800 application', records, 0);
    const early = ['LN3', 'L27', 'earlyL67'].includes(id);
    content.replaceChildren(
      title(heading, 3),
      small(detail + ' · ' + years.join('–') + ' in this US catalog'),
      early
        ? note('Catalog only. No engine geometry is assigned to this generation.')
        : small(
            'Check the actual year, trim and service revision. A shared engine code does not establish an installed model.'
          ),
      label('Vehicle and trim', application),
      button(
        'Show vehicle record',
        () => {
          const { car, variant } = entries[Number(application.value)];
          closeDialog();
          pick(car, variant);
        },
        'minor',
        'car'
      )
    );
  }
  change(selection);
  dialog(
    '3800 families',
    small('Browse the US vehicle records by engine family. These counts cover this library.'),
    label(
      'Engine family',
      select(
        '3800 family',
        [...index]
          .filter(([, entries]) => entries.length)
          .map(([id, entries]) => [id, families[id].title + ' · ' + entries.length + ' trims']),
        selection,
        change
      )
    ),
    content,
    links([
      [
        '3800 engine families',
        'https://www.gmtuners.com/gminfo.htm',
        'Engine specifications and generation differences',
      ],
    ])
  );
}

export function familyPanel(cars, car, variant, pick, jump) {
  const id = familyKey(car, variant);
  if (!id) return null;
  const gp = donorRecord(car, variant);
  const study = info.geometry.study && (gp || id === 'L67' || id === 'L36');
  return div(
    'engineFamily',
    div(
      'spread',
      small(families[id].title),
      button('3800 guide', () => guide(cars, id, pick), 'inline', 'book')
    ),
    study
      ? button(
          gp ? 'Study ' + id + ' donor parts' : 'Compare 3800 builds',
          () =>
            jump('engine', { build: gp ? id.toLowerCase() : id === 'L67' ? 'l67-v' : 'l36', donor: gp?.id }),
          'minor',
          'cube'
        )
      : null
  );
}
