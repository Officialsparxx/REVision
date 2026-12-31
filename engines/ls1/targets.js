/** Datum targets use the same projection as the two measurement labels.
 * The image is never ray-cast for a dimension. Selected IDs are sufficient.
 */
export function pickTargets(points, choose, redraw, root = document) {
  const el = (id) => root.getElementById(id);
  const select = el('pointGroup');
  const layer = el('pointTargets');
  const controls = [el('pickA'), el('pickB')];
  const groups = new Map();
  let active = 0;
  let targets = [];
  for (const p of points) {
    if (!groups.has(p.group)) {
      groups.set(p.group, []);
      select.append(new Option(p.group, p.group));
    }
    groups.get(p.group).push(p);
  }
  function setEnd(index) {
    active = index;
    controls.forEach((button, i) => button.setAttribute('aria-pressed', String(i === active)));
    layer.dataset.end = index ? 'B' : 'A';
  }
  controls.forEach((btn, i) => (btn.onclick = () => setEnd(i)));
  setEnd(0);
  function change() {
    layer.replaceChildren();
    const list = groups.get(select.value) || [];
    el('activeEnd').hidden = el('pointHelp').hidden = !list.length;
    targets = list.map((p) => {
      const button = root.createElement('button');
      button.title = p.title + ' · ' + p.status;
      button.setAttribute('aria-label', button.title);
      button.dataset.datum = p.id;
      button.onclick = () => {
        choose(active, p.id);
        setEnd(1 - active);
        redraw();
      };
      layer.append(button);
      return { p, button };
    });
    redraw();
  }
  select.onchange = change;
  return {
    visible(yes) {
      layer.hidden = el('pointPicker').hidden = !yes;
    },
    reset() {
      setEnd(0);
      select.value = '';
      change();
    },
    draw(project, pair) {
      for (const { p, button } of targets) {
        const [x, y, inside] = project(p);
        button.hidden = !inside;
        button.style.transform = 'translate(' + x + 'px,' + y + 'px) translate(-50%,-50%)';
        button.classList.toggle('selected', pair.includes(p));
      }
    },
  };
}
