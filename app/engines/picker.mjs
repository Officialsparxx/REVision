import { input, div, small, button, label, select } from '../ui.mjs';
import { findParts } from './inspection.mjs';

export function enginePicker(view, state, choose, repaint) {
  const { meta, comparison } = view.power;
  const showPart = (id) => meta.components[id].name;
  const search = input('', 'Search names, numbers and connections', 'search', 90);
  search.setAttribute('aria-label', 'Find engine part');
  const matches = div('engineMatches');
  search.oninput = () => {
    matches.replaceChildren();
    if (!search.value.trim()) return;
    const ids = findParts(meta, [...view.power.ids], search.value);
    matches.append(
      small(
        ids.length
          ? ids.length + ' matches in this assembly'
          : comparison
            ? 'No matches in this build.'
            : 'No matches. Check the bay or cover option.'
      )
    );
    for (const id of ids.slice(0, 6)) matches.append(button(showPart(id), () => choose(id), 'inline'));
  };
  search.onkeydown = (e) => {
    if (e.key === 'Enter') matches.querySelector('button')?.click();
    if (e.key === 'Escape') {
      search.value = '';
      matches.replaceChildren();
    }
  };
  const options = findParts(meta, view.pool).map((id) => [id, showPart(id)]);
  return div(
    'stack',
    label(
      'System',
      select(
        'Engine system',
        [...view.bySystem].map(([id, v]) => [id, v.label + ' · ' + v.ids.length]),
        state.system,
        (id) => {
          Object.assign(state, { system: id, part: '', focus: 'context' });
          repaint();
        }
      )
    ),
    search,
    matches,
    label(
      'Inspect part',
      select('Inspect engine part', [['', 'Pick in 3D or choose a part'], ...options], state.part, choose)
    )
  );
}
