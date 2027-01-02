// Classic script so the checked-in drawing works from disk without a local server.
// A separately assembled inspection pack can add the checked 3D and camera views.
(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  const create = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  const link = (title, url) => {
    const a = create('a', title);
    if (typeof url !== 'string' || !url.startsWith('https://')) return create('span', title);
    try {
      const parsed = new URL(url);
      if (parsed.username || parsed.password || parsed.protocol !== 'https:') throw Error();
      a.href = parsed.href;
    } catch {
      return create('span', title);
    }
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
    return a;
  };
  function alertUser(reason = '') {
    $('alert').hidden = !reason;
    $('alert').textContent = String(reason);
  }
  let inches = false;
  const number = (v, places) => Number(v.toFixed(places)).toLocaleString('en-US', { maximumFractionDigits: places });
  const dim = (mm, places = 1) => number(mm / (inches ? 25.4 : 1), places + (inches ? 2 : 0));
  const units = () => (inches ? 'in' : 'mm');
  const length = (v, places) => dim(v, places) + ' ' + units();

  const notes = {
    base: $('basis').textContent,
    overall: 'The 2002 kit gives the total length. The drawing locates the axles using the earlier front and rear overhangs.',
    height: 'Published coupe height. The road is drawn 305 mm below the hub. The actual loaded hub height is unknown.',
    front: 'Taken from the 1999 L104 dimension. Position on the 2002 car remains provisional.',
    rear: 'Taken from the 1999 L105 dimension. The two overhangs agree with the total length in this drawing.',
    free: 'Calculated from P245/50ZR16. The 3D tire retains its full diameter. This diagram clips the lower outline at the illustrative road.',
    custom: 'Two projected points on an estimated drawing. The ruler ignores transverse depth. No real-world measurement or fit conclusion.',
  };
  let marks, next = 0, zoom = 1;

  function choose(which) {
    next = which;
    $('endA').setAttribute('aria-pressed', String(next === 0));
    $('endB').setAttribute('aria-pressed', String(next === 1));
  }
  function draw() {
    const [[a, b], [c, d]] = marks;
    const route = 'M' + a + ' ' + -b + ' L' + c + ' ' + -d;
    for (const key of ['measure', 'ink']) $(key).setAttribute('d', route);
    for (const [key, y, z] of [['A', a, b], ['B', c, d]]) {
      $('pin' + key).setAttribute('transform', 'translate(' + y + ' ' + -z + ') scale(' + 1 / zoom + ')');
      $('loc' + key).textContent = 'Y ' + dim(y) + '  Z ' + dim(z);
    }
    $('distance').textContent = length(Math.hypot(a - c, b - d));
    $('delta').textContent = 'ΔY ' + dim(c - a) + '   ΔZ ' + dim(d - b) + ' ' + units();
    $('basis').textContent = notes[$('span').value];
  }
  function preset() {
    const points = $('span').selectedOptions[0].dataset.points;
    if (!points) return;
    const [a, b, c, d] = points.split(' ').map(Number);
    marks = [[a, b], [c, d]];
    choose(0);
    draw();
  }
  function rescale(scale) {
    const port = $('scroll');
    // Keep the same location on the paper in the center when zooming.
    const x = (port.scrollLeft + port.clientWidth / 2) / port.scrollWidth;
    const y = (port.scrollTop + port.clientHeight / 2) / port.scrollHeight;
    zoom = Math.max(1, Math.min(8, scale));
    $('drawing').style.width = zoom * 100 + '%';
    port.scrollLeft = x * port.scrollWidth - port.clientWidth / 2;
    port.scrollTop = y * port.scrollHeight - port.clientHeight / 2;
    $('minus').disabled = zoom === 1;
    $('plus').disabled = zoom === 8;
    draw();
  }
  function locate(event) {
    const w = $('markers').getScreenCTM();
    const { x, y } = new DOMPoint(event.clientX, event.clientY).matrixTransform(w.inverse());
    return [Math.round(x), Math.round(-y)];
  }
  $('span').onchange = preset;
  $('endA').onclick = () => choose(0);
  $('endB').onclick = () => choose(1);
  $('markers').onpointermove = (event) => {
    const [y, z] = locate(event);
    $('coordinates').textContent = 'Y ' + dim(y) + '   Z ' + dim(z) + ' ' + units();
  };
  $('markers').onpointerleave = () => { $('coordinates').textContent = '+Y aft · +Z up'; };
  $('markers').onclick = (event) => {
    marks[next] = locate(event);
    $('span').value = 'custom';
    choose(1 - next);
    draw();
  };
  $('plus').onclick = () => rescale(zoom * 2);
  $('minus').onclick = () => rescale(zoom / 2);
  $('fit').onclick = () => rescale(1);
  $('clear').onclick = () => {
    $('span').value = 'base';
    preset();
    rescale(1);
  };
  const noSheet = () => {
    $('drawingStatus').textContent = 'Drawing missing. Restore camaro.svg.';
    $('markers').hidden = true;
    $('markers').style.display = 'none';
  };
  $('elevation').onerror = noSheet;
  if ($('elevation').complete && !$('elevation').naturalWidth) noSheet();
  preset();
  rescale(1);

  const conversion = new Map([['mm', 1], ['cm', 10], ['m', 1000], ['in', 25.4]]);
  let refresh = () => {};
  function evidence(records, local = false) {
    const root = $('records');
    const list = create('select');
    list.setAttribute('aria-label', 'Evidence record');
    for (const [key, row] of Object.entries(records)) list.add(new Option(row.part.name, key));
    const filter = create('input');
    filter.type = 'search';
    filter.placeholder = 'Find a dimension or status';
    filter.setAttribute('aria-label', filter.placeholder);
    const toolbar = create('div', undefined, 'toolbar');
    const panel = create('div');
    const foot = create('div');
    toolbar.append(list, filter);
    root.replaceChildren(toolbar, panel, foot);
    if (local) toolbar.before(create('p', 'Locally selected record. Check the vehicle and revision before use.', 'note'));

    function dimensions() {
      const row = records[list.value];
      const body = create('tbody');
      const table = create('table');
      const header = table.createTHead().insertRow();
      for (const title of ['Feature', 'As recorded', 'Display', 'Status', 'Evidence and limits'])
        header.append(create('th', title));
      const refs = new Map(row.evidence.map((a) => [a.id, a]));
      const query = filter.value.toLowerCase().trim();
      for (const d of row.dimensions) {
        if (!JSON.stringify(d).toLowerCase().includes(query)) continue;
        const line = body.insertRow();
        const source = d.value === null ? '—' : d.value + ' ' + d.unit;
        const display = d.value !== null && conversion.has(d.unit) ? length(d.value * conversion.get(d.unit), 3) : '—';
        const feature = create('td', d.feature);
        if (d.critical) feature.append(create('small', 'Critical'));
        const note = create('td', d.note);
        if (d.tolerance) note.append(create('small', 'Tolerance ' + d.tolerance.join(' to ') + ' ' + d.unit));
        if (d.uncertainty != null) note.append(create('small', 'Uncertainty ' + d.uncertainty + ' ' + d.unit));
        for (const id of d.sources) {
          const a = refs.get(id);
          if (!a) continue;
          const detail = create('details');
          detail.append(create('summary', id + ' · ' + a.type), link(a.locator, a.url));
          note.append(detail);
        }
        line.append(feature, create('td', source, 'value'), create('td', display, 'value'),
          create('td', d.status, d.status), note);
      }
      table.append(body);
      const region = create('div', undefined, 'table');
      region.tabIndex = 0;
      region.append(table);
      const v = row.vehicle;
      const app = [v.market, v.year, v.make, v.model, v.trim, v.engine, v.transmission].join(' · ');
      panel.replaceChildren(create('h2', row.part.number), create('p', app), create('p', row.part.revision),
        create('p', row.scope), create('p', row.datum, 'mono'),
        body.childElementCount ? region : create('p', 'No dimensions match this search.'));
    }
    function update() {
      const row = records[list.value];
      const details = create('details');
      details.append(create('summary', 'Checks and open questions'));
      for (const check of row.checks) {
        details.append(create('h3', check.name + ' · ' + check.outcome), create('p', check.note));
      }
      const sources = create('details');
      sources.append(create('summary', 'All sources for this record'));
      for (const a of row.evidence) {
        const line = create('p');
        line.append(create('strong', a.id + ' · ' + a.type + '  '), link(a.locator, a.url));
        sources.append(line);
      }
      foot.replaceChildren(create('p', row.limitations, 'note'), details, sources);
      dimensions();
    }
    list.onchange = () => { filter.value = ''; update(); };
    filter.oninput = dimensions;
    update();
    refresh = dimensions;
    return (key) => {
      if (!Object.hasOwn(records, key)) return;
      list.value = key;
      list.onchange();
    };
  }
  if ($('evidenceFile')) $('evidenceFile').onchange = async (event) => {
    const file = event.target.files[0];
    if (!file) return;
    try {
      if (file.size > 1000000) throw Error('Select a single evidence record under 1 MB.');
      const record = JSON.parse(await file.text());
      if (record.schema !== 'chassis-atlas-evidence/1' || !record.part ||
          !Array.isArray(record.dimensions) || !Array.isArray(record.evidence) || !Array.isArray(record.checks))
        throw Error('Choose a Chassis Atlas evidence record, such as camaro.json.');
      evidence({ local: record }, true);
      alertUser();
    } catch (error) {
      refresh = () => {};
      $('records').replaceChildren();
      alertUser('Cannot inspect this file. ' + error.message);
    }
  };

  const tabs = [...document.querySelectorAll('[data-page]')];
  const conversions = [...document.querySelectorAll('[data-unit]')];
  let pack;
  function page(id) {
    for (const button of tabs) {
      const active = id === button.dataset.page;
      button.setAttribute('aria-pressed', String(active));
      $(button.dataset.page).hidden = !active;
    }
    pack?.onPage(id);
  }
  for (const button of tabs) button.onclick = () => page(button.dataset.page);
  for (const button of conversions) button.onclick = () => {
    inches = button.dataset.unit === 'in';
    for (const choice of conversions) choice.setAttribute('aria-pressed', String(button === choice));
    for (const item of document.querySelectorAll('[data-mm]')) item.textContent = length(Number(item.dataset.mm), 2);
    $('coordinates').textContent = '+Y aft · +Z up';
    draw();
    refresh();
    pack?.onUnits();
  };
  if ($('study')) {
    try {
      const data = JSON.parse($('study').textContent);
      const select = evidence(data.records);
      pack = window.openCamaroReview({ $, create, link, alertUser, page, select, data, number, length, units });
    } catch (error) {
      alertUser('Cannot initialize the embedded review. ' + error.message);
    }
  }
})();
