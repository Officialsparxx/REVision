/** Camera-only checks of the saved native mesh. No photographs shipped or fetched. */
const ns = 'http://www.w3.org/2000/svg';
function mark(parent, tag, options = {}) {
  const n = document.createElementNS(ns, tag);
  for (const [k, v] of Object.entries(options)) n.setAttribute(k, String(v));
  parent.append(n);
  return n;
}

export function photoChecks({ $, data, create, link, length }) {
  const page = $('photos');
  const { photos, reports } = data;
  const visual = create('section', undefined, 'visual');
  const top = create('div', undefined, 'bar');
  const views = create('select');
  views.setAttribute('aria-label', 'Camera and split');
  const scores = new Map();
  for (const report of reports) {
    const group = create('optgroup');
    group.label = report.stage === 'check views' ? 'Reserved checks' : 'Development';
    for (const [id, v] of Object.entries(report.views)) {
      group.append(new Option(v.source + ' / ' + id, id));
      scores.set(id, v);
    }
    views.append(group);
  }
  const outline = create('div', undefined, 'targets');
  const graphic = mark(outline, 'svg', { role: 'img', 'aria-label': 'Image readings and mesh projections in pixels' });
  const info = create('div', undefined, 'legend');
  info.append(create('span', '○  Photo reading', 'observed'), create('span', '+  Mesh projection', 'predicted'),
    create('span', '◇  Registration', 'registered'));
  const sidebar = create('aside');
  const summary = create('div');
  const select = create('select');
  select.setAttribute('aria-label', 'Landmark, ordered by largest errors');
  const detail = create('div');
  const links = create('p');
  const origins = create('p');
  const label = create('label', 'Optional local photo');
  const load = create('input');
  load.type = 'file';
  load.accept = 'image/jpeg,image/png,image/webp';
  label.htmlFor = load.id = 'photoFile';
  const clear = create('button', 'Clear image');
  const photoStatus = create('p');
  photoStatus.setAttribute('role', 'status');
  const facts = create('div', undefined, 'records');
  const comparison = create('div', undefined, 'table');
  facts.append(create('h2', 'Exterior envelope'), create('p', reports[0].limits), comparison,
    create('p', 'Camera checks compare projected features in pixels. A visual match does not establish a physical tolerance. Registration marks position the camera and are excluded from these scores. A minus prefix denotes the far side.', 'note'));
  top.append(views, links);
  visual.append(top, outline, info);
  sidebar.append(summary, select, detail, origins, label, load, photoStatus, clear);
  const grid = create('div', undefined, 'workspace');
  grid.append(visual, sidebar);
  page.append(grid, facts);

  function dimensions() {
    const table = create('table');
    const head = table.createTHead().insertRow();
    for (const key of ['Axis', 'Nominal', 'Model', 'Difference']) head.append(create('th', key));
    const body = table.createTBody();
    const report = reports[0];
    for (const [k, nominal] of Object.entries(report.nominal_mm)) {
      const tr = body.insertRow();
      tr.append(create('td', k), create('td', length(nominal)), create('td', length(report.envelope_mm[k], 2)),
        create('td', length(report.difference_mm[k], 2)));
    }
    comparison.replaceChildren(table, create('p', 'Estimated widest span of mirror cases ' +
      length(report.mirror_span_mm, 1) + '.'));
    if (select.value) inspect();
  }

  let currentURL = '', revision = 0;
  function release() {
    ++revision;
    if (currentURL) URL.revokeObjectURL(currentURL);
    currentURL = '';
    load.value = '';
    clear.disabled = true;
    photoStatus.textContent = 'Use the exact crop at ' + photos.views[views.value].size.join(' × ') + ' px. The file stays local.';
  }
  function inspect() {
    const id = views.value;
    const view = photos.views[id];
    const score = scores.get(id);
    const [width, height] = view.size;
    const registered = new Set(score.registration);
    graphic.setAttribute('viewBox', '0 0 ' + width + ' ' + height);
    graphic.replaceChildren();
    if (currentURL) mark(graphic, 'image', { href: currentURL, width, height });
    const active = select.value;
    const entries = Object.entries(score.residual_px).sort(([a], [b]) => Number(a === active) - Number(b === active));
    for (const [key, [dx, dy]] of entries) {
      const [x, y] = view.points[key];
      const u = x + dx;
      const v = y + dy;
      const camera = registered.has(key);
      const focus = key === active;
      const g = mark(graphic, 'g', { opacity: focus ? 1 : 0.73, class: 'reading' });
      mark(g, 'title').textContent = key;
      if (focus) mark(g, 'circle', { cx: x, cy: y, r: 9, stroke: '#fff', fill: '#152b35aa' });
      mark(g, 'line', { x1: x, y1: y, x2: u, y2: v, stroke: focus ? 'white' : '#bbd6df' });
      if (camera) {
        mark(g, 'path', { d: 'M' + x + ' ' + (y - 3) + 'l3 3 -3 3 -3 -3Z', stroke: '#eccb56', fill: '#162e39' });
      } else {
        mark(g, 'circle', { cx: x, cy: y, r: 2.6, fill: '#0e4854', stroke: '#6eecf4' });
      }
      mark(g, 'path', { d: 'M' + (u - 3) + ' ' + v + 'h6M' + u + ' ' + (v - 3) + 'v6',
        stroke: '#ff8954', 'stroke-width': 1.55 });
      mark(g, 'circle', { cx: x, cy: y, r: 5, fill: 'transparent' });
      g.onclick = () => { select.value = key; inspect(); };
    }
    const [x, y] = view.points[active];
    const [dx, dy] = score.residual_px[active];
    const [a, b, c] = reports[0].mesh_mm[active.replace(/^-/, '')];
    const sign = view.side * (active.startsWith('-') ? -1 : 1);
    detail.replaceChildren(create('p', registered.has(active) ? 'Camera registration' : 'Comparison point'),
      create('p', 'u ' + x + '  v ' + y + ' px · Δu ' + dx + '  Δv ' + dy + ' px', 'mono'),
      create('p', 'Model point · X ' + length(a * sign) + '  Y ' + length(b) + '  Z ' + length(c)));
  }
  function change() {
    release();
    const view = photos.views[views.value];
    const score = scores.get(views.value);
    const source = photos.sources[score.source];
    const group = photos.checkSources.includes(score.source) ? 'Reserved view' : 'Development view';
    const role = new Set(score.registration);
    const e = Object.entries(score.residual_px).map(([key, r]) => [key, Math.hypot(...r)]);
    e.sort(([a, x], [b, y]) => Number(role.has(a)) - Number(role.has(b)) || y - x);
    select.replaceChildren(...e.map(([key, d]) =>
      new Option(key + (role.has(key) ? ' · camera' : '') + ' · ' + d.toFixed(1) + ' px', key)));
    links.replaceChildren(link('Photo', view.url), ' · ', link('Listing', source.listing));
    summary.replaceChildren(create('h1', group), create('p', score.count + ' points · ' + score.median_px +
      ' px median · ' + score.p90_px + ' px at the 90th percentile'));
    origins.textContent = source.scope + (score.omitted.length ? ' Omitted marks include ' + score.omitted.join(', ') + '.' : '');
    inspect();
  }
  clear.onclick = () => { release(); inspect(); };
  load.onchange = async () => {
    const local = load.files[0];
    if (!local) return;
    release();
    inspect();
    const token = revision;
    const [w, h] = photos.views[views.value].size;
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(local.type)) {
      photoStatus.textContent = 'Select a JPEG, PNG or WebP image.';
      return;
    }
    const url = URL.createObjectURL(local);
    const image = new Image();
    image.src = url;
    try {
      await image.decode();
      if (token !== revision) return;
      if (image.naturalWidth !== w || image.naturalHeight !== h)
        throw Error('Wrong crop size. Expected ' + w + ' × ' + h + ' pixels.');
      currentURL = url;
      clear.disabled = false;
      photoStatus.textContent = 'Image size matches. Check the crop and orientation visually.';
      inspect();
    } catch (error) {
      if (token === revision) photoStatus.textContent = error.message;
    } finally {
      if (url !== currentURL) URL.revokeObjectURL(url);
    }
  };
  views.onchange = change;
  select.onchange = inspect;
  dimensions();
  change();
  return { dimensions };
}
