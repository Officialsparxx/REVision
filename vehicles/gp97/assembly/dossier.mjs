const input = document.getElementById('filter');
const selection = document.getElementById('visibility');
const families = [...document.querySelectorAll('.family')].map((group) => {
  const label = group.querySelector('summary').firstChild.nodeValue;
  const entries = [...group.querySelectorAll('li')].map((row) => ({
    row,
    state: row.querySelector('em') ? 'optional' : 'active',
    terms: (label + ' ' + row.textContent).toLocaleLowerCase('en-US'),
  }));
  return { group, entries, count: group.querySelector('summary span') };
});
function filter() {
  const query = input.value.toLocaleLowerCase('en-US').trim().split(/\s+/).filter(Boolean);
  let total = 0;
  for (const { group, entries, count } of families) {
    let shown = 0;
    for (const { row, terms, state } of entries) {
      row.hidden =
        (selection.value !== 'all' && selection.value !== state) ||
        !query.every((token) => terms.includes(token));
      if (!row.hidden) shown++;
    }
    total += shown;
    group.hidden = shown === 0;
    group.open = shown > 0 && (query.length > 0 || selection.value === 'optional');
    count.textContent = shown;
  }
  document.getElementById('none').hidden = total !== 0;
  document.getElementById('count').textContent = total + (total === 1 ? ' part' : ' parts');
}
document.getElementById('clear').onclick = () => {
  input.value = '';
  selection.value = 'all';
  filter();
  input.focus();
};
input.addEventListener('input', filter);
input.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') document.getElementById('clear').click();
});
selection.addEventListener('change', filter);
if (input.value || selection.value !== 'all') filter();

function openSeams() {
  if (location.hash === '#seams') document.getElementById('seams').open = true;
}
window.addEventListener('hashchange', openSeams);
openSeams();
