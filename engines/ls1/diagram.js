'use strict';

const el = (id) => document.getElementById(id);
const files = JSON.parse(el('source').textContent);
const source = Uint8Array.from(atob(files['LS1-reference.json']), (c) => c.charCodeAt(0));
const data = JSON.parse(new TextDecoder().decode(source));
function attachDownload(link, name) {
  if (!Object.hasOwn(files, name)) throw Error('Missing reference file ' + name);
  link.download = name;
  link.href = 'data:application/octet-stream;base64,' + files[name];
}
for (const link of document.querySelectorAll('a[download]')) {
  attachDownload(link, link.getAttribute('href'));
}
const d = data.dimensions;
const svg = el('drawing');
const rad = Math.PI / 180;
const fmt = (n, digits = 2) => Number(n.toFixed(digits)).toString();
const pos = (p) =>
  p
    .slice(0, 2)
    .map((n) => fmt(n, 3))
    .join(',');
const selected = (button, state) => button.setAttribute('aria-pressed', String(state));
const text = (tag, content) => {
  const node = document.createElement(tag);
  node.textContent = content;
  return node;
};

let view, focus, yaw, elevation;
function setView(mode) {
  view = mode;
  [yaw, elevation] = { oblique: [32, 45], top: [0, 90], pair: [0, 0] }[view];
  update();
}

function firing(n) {
  focus = data.cylinders[n - 1];
  el('angle').value = focus.fireDeg;
  update();
}

function pose(c, degrees) {
  const phi = (degrees - c.fireDeg) * rad;
  const [x, , z] = c.normal;
  const a = (d.stroke / 2) * Math.cos(phi);
  const b = (d.stroke / 2) * Math.sin(phi);
  const distance = a + Math.sqrt(d.rod ** 2 - b ** 2);
  const center = [0, c.station, 0];
  const journal = [x * a + z * b, c.station, z * a - x * b];
  const pin = [x * distance, c.station, z * distance];
  return { center, journal, pin, travel: d.rod + d.stroke / 2 - distance };
}

// Orthographic screen basis. Depth increases toward the viewer. The CAD frame never moves.
function camera(rows) {
  const ca = Math.cos(yaw * rad),
    sa = Math.sin(yaw * rad);
  const cb = Math.cos(elevation * rad),
    sb = Math.sin(elevation * rad);
  function rotate([x, y, z]) {
    const away = y * ca - x * sa;
    return [x * ca + y * sa, -away * sb - z * cb, -away * cb + z * sb];
  }
  // Bound every projected disk and the full crank orbit, independent of crank angle.
  const bounds = rows.flatMap((c) => {
    const n = rotate(c.normal);
    const extents = n.map((u) => (d.bore / 2) * Math.sqrt(Math.max(0, 1 - u * u)));
    const center = rotate([0, c.station, 0]);
    const list = [[center, [76, 76]]];
    for (const p of [c.strokeBase, c.deckCenter]) list.push([rotate(p), extents]);
    return list;
  });
  const low = [0, 1].map((i) => Math.min(...bounds.map(([p, r]) => p[i] - r[i])));
  const high = [0, 1].map((i) => Math.max(...bounds.map(([p, r]) => p[i] + r[i])));
  const s = Math.min(640 / (high[0] - low[0]), 390 / (high[1] - low[1]));
  function project(point) {
    const [x, y, depth] = rotate(point);
    return [360 + (x - (high[0] + low[0]) / 2) * s, 232 + (y - (high[1] + low[1]) / 2) * s, depth];
  }
  return { rotate, project, s };
}

const amber = '#ffb661',
  teal = '#72e4c9',
  blue = '#92c8fb';
function line(p, q, color, w = 1, dash = '') {
  return (
    '<path d="M' +
    pos(p) +
    ' L' +
    pos(q) +
    '" fill="none" stroke="' +
    color +
    '" stroke-width="' +
    w +
    '" stroke-linecap="round" stroke-dasharray="' +
    dash +
    '"/>'
  );
}

function ellipse(p, normal, r, color, fill, w) {
  // A circle projects to an ellipse with minor radius r times the normal's depth component.
  const angle = Math.atan2(normal[1], normal[0]) / rad + 90;
  const radius = r * Math.abs(normal[2]);
  if (radius < 0.01)
    return (
      '<g transform="translate(' +
      pos(p) +
      ') rotate(' +
      angle +
      ')">' +
      line([-r, 0], [r, 0], color, w) +
      '</g>'
    );
  return (
    '<ellipse transform="translate(' +
    pos(p) +
    ') rotate(' +
    angle +
    ')" rx="' +
    r +
    '" ry="' +
    radius +
    '" stroke="' +
    color +
    '" fill="' +
    fill +
    '" stroke-width="' +
    w +
    '"/>'
  );
}

function strokeVolume(c, cam, color) {
  const r = (d.bore / 2) * cam.s;
  const n = cam.rotate(c.normal);
  const top = cam.project(c.deckCenter),
    base = cam.project(c.strokeBase);
  const angle = Math.atan2(n[1], n[0]);
  const edge = (p, k) => [p[0] - k * Math.sin(angle), p[1] + k * Math.cos(angle)];
  const width = c === focus ? 2.6 : 1.5;
  let result =
    '<polygon fill="' +
    color +
    '" opacity=".09" points="' +
    [edge(top, r), edge(top, -r), edge(base, -r), edge(base, r)].map(pos).join(' ') +
    '"/>';
  result += ellipse(base, n, r, color + 'aa', color + '11', 1.3);
  for (const sign of [-1, 1]) {
    result += line(edge(base, sign * r), edge(top, sign * r), color, width);
  }
  return result + ellipse(top, n, r, color, color + '27', width);
}

function label(p, msg, color, size = 14) {
  return (
    '<text x="' +
    p[0] +
    '" y="' +
    p[1] +
    '" text-anchor="middle" dominant-baseline="central" ' +
    'font-family="Consolas,monospace" font-weight="bold" font-size="' +
    size +
    '" fill="' +
    color +
    '">' +
    msg +
    '</text>'
  );
}

function diagram(degrees) {
  const rows = data.cylinders.filter(
    (c) => view !== 'pair' || Math.ceil(c.number / 2) === Math.ceil(focus.number / 2)
  );
  const cam = camera(rows);
  const { project, rotate, s } = cam;
  const end = rotate([0, 1, 0]);
  const ordered = rows.slice().sort((a, b) => project(a.deckCenter)[2] - project(b.deckCenter)[2]);
  let diagram =
    '<defs><pattern id="dots" width="19" height="19" patternUnits="userSpaceOnUse">' +
    '<circle cx="3" cy="3" r=".8" fill="#98bab638"/></pattern></defs>' +
    '<rect width="720" height="470" fill="url(#dots)"/>';
  const front = project([0, rows[0].station, 0]);
  const rear = project([0, rows.at(-1).station, 0]);
  const colorOf = (c) => (c === focus ? amber : c.bank === 'Left' ? teal : blue);
  diagram += line(front, rear, '#8caeaa', 2.2, '9 5');
  for (const c of ordered) {
    const { center, pin, journal } = pose(c, degrees);
    const color = colorOf(c);
    diagram += line(project(center), project(c.deckCenter), color + '77', 1, '5 5');
    diagram += strokeVolume(c, cam, color);
    if (c === focus) diagram += ellipse(project(center), end, (d.stroke * s) / 2, '#ddbc8c88', 'none', 1);
    diagram += line(project(center), project(journal), '#c1d4cd', 2);
    diagram += line(project(journal), project(pin), '#102729', 6);
    diagram += line(project(journal), project(pin), color, c === focus ? 4 : 2.4);
    diagram += ellipse(project(journal), end, (s * d.journal) / 2, color, '#132c2ec9', 1.7);
    diagram += ellipse(project(pin), end, (s * d.wrist) / 2, color, '#132c2ec9', 1.7);
  }
  for (const c of ordered) {
    const p = project(c.deckCenter);
    diagram += '<circle cx="' + p[0] + '" cy="' + p[1] + '" r="14" fill="' + colorOf(c) + '"/>';
    diagram += label(p, c.number, '#0f2928', 19);
  }
  if (view !== 'pair') {
    diagram += label([front[0], front[1] + 27], 'FRONT', '#e2eeeb', 15);
  } else {
    diagram += label([360, 82], '90°', '#d8edeb', 19);
  }
  const legend = view === 'pair' ? 'FRONT VIEW · PAIR ' + Math.ceil(focus.number / 2) : 'ORTHOGRAPHIC';
  diagram += label([105, 21], legend, '#c0d5d0', 15);
  diagram += line([615, 446], [615 + 50 * s, 446], '#d1e9e5', 2);
  for (const x of [615, 615 + 50 * s]) diagram += line([x, 442], [x, 450], '#d1e9e5', 2);
  diagram += label([615 + 25 * s, 428], '50 mm', '#d1e9e5');
  diagram += label([90, 445], 'RIGHT · EVEN', blue, 16) + label([240, 445], 'LEFT · ODD', teal, 16);
  svg.innerHTML = diagram;
}

function fields(target, pairs) {
  const root = el(target);
  root.replaceChildren();
  for (const [key, val] of pairs) {
    const row = document.createElement('div');
    row.append(text('dt', key), text('dd', val));
    root.append(row);
  }
}

function update() {
  const degrees = Number(el('angle').value);
  diagram(degrees);
  el('degrees').value = degrees + '°';
  el('cylinder').textContent = 'Cylinder ' + focus.number;
  el('side').textContent = focus.bank + ' bank';
  el('now').textContent =
    degrees % 90 === 0 ? 'Firing · ' + data.firingOrder[(degrees / 90) % 8] : 'Between events';
  const state = pose(focus, degrees);
  fields('station', [
    ['Station from #1', (focus.bank === 'Right' ? '≈ ' + fmt(focus.station, 1) : fmt(focus.station)) + ' mm'],
    ['Pin travel from TDC', fmt(state.travel) + ' mm'],
    ['Firing angle', focus.fireDeg + '°'],
  ]);
  for (const button of el('order').children) selected(button, +button.textContent === focus.number);
  for (const button of el('views').children) selected(button, button.dataset.view === view);
}

function reset() {
  focus = data.cylinders[0];
  el('angle').value = 0;
  setView('oblique');
}

for (const n of data.firingOrder) {
  const button = text('button', n);
  button.setAttribute('aria-label', 'Cylinder ' + n + ' at firing TDC');
  button.onclick = () => firing(n);
  el('order').append(button);
}
for (const b of el('views').children) b.onclick = () => setView(b.dataset.view);
el('angle').oninput = update;
el('reset').onclick = reset;
let drag;
svg.onpointerdown = (event) => {
  if (event.button !== 0) return;
  svg.setPointerCapture(event.pointerId);
  drag = { x: event.clientX, start: yaw };
};
svg.onlostpointercapture = () => {
  drag = null;
};
svg.onpointermove = (event) => {
  if (!drag || !svg.hasPointerCapture(event.pointerId)) return;
  if (view === 'pair') elevation = 36;
  view = 'orbit';
  yaw = drag.start + ((event.clientX - drag.x) * 240) / svg.clientWidth;
  update();
};

// Evidence comes from the local, plain-data records. It is never executed as markup.
function link(title, url) {
  const a = text('a', title);
  if (new URL(url).protocol !== 'https:') throw Error('Expected an HTTPS evidence source');
  a.href = url;
  a.target = '_blank';
  a.rel = 'noopener noreferrer';
  return a;
}

function sources(entries) {
  const list = document.createElement('ol');
  for (const [key, ref] of entries) {
    const item = document.createElement('li');
    item.append(link(key, ref.url), ' · ' + ref.locator);
    list.append(item);
  }
  return list;
}

function dimensionTable(target, record) {
  const table = document.createElement('table');
  const head = table.createTHead().insertRow();
  for (const title of ['Dimension', 'Source units', 'Evidence', 'Limits and scope'])
    head.append(text('th', title));
  const refs = new Map(record.evidence.map((ref) => [ref.id, ref]));
  const body = table.createTBody();
  for (const row of record.dimensions) {
    const tr = body.insertRow();
    tr.insertCell().textContent = row.feature;
    tr.insertCell().textContent =
      row.value === null ? 'Unknown' : String(row.value) + (row.unit === 'count' ? '' : ' ' + row.unit);
    const links = tr.insertCell();
    links.append(row.status, document.createElement('br'));
    for (const id of row.sources) links.append(link(id, refs.get(id).url));
    const limits = row.tolerance ? row.tolerance.join('–') + ' ' + row.unit + '. ' : '';
    tr.insertCell().textContent = limits + row.note;
  }
  const wrap = document.createElement('div');
  wrap.className = 'scroll';
  wrap.append(table);
  target.replaceChildren(
    text('p', record.datum),
    wrap,
    text('p', record.limitations),
    text('h3', 'Reference material'),
    sources(refs)
  );
}

function part() {
  const id = el('part').value;
  const { record, mm } = data.independentParts[id];
  const { outside, inside, thickness } = mm;
  const scale = 260 / outside,
    inner = (inside * scale) / 2;
  const val = (n) => fmt(n, 3);
  // Equal scale on both orthographic elevations. The axial thickness has no exaggeration.
  const rim = (radius) =>
    '<circle cx="216" cy="177" r="' + radius + '" fill="none" stroke="' + teal + '" stroke-width="1.8"/>';
  el('ring').innerHTML =
    '<circle cx="216" cy="177" r="' +
    (130 + inner) / 2 +
    '" fill="none" stroke="#386b66" stroke-width="' +
    (130 - inner) +
    '"/>' +
    rim(130) +
    rim(inner) +
    line([58, 177], [376, 177], '#bbd5ce', 1, '12 6 3 6') +
    line([216, 26], [216, 330], '#bbd5ce', 1, '12 6 3 6') +
    '<rect x="508" y="47" width="' +
    thickness * scale +
    '" height="260" fill="#386b66" stroke="' +
    teal +
    '" stroke-width="1.8"/>' +
    line([508, 177 - inner], [508 + thickness * scale, 177 - inner], teal, 1, '3 3') +
    line([508, 177 + inner], [508 + thickness * scale, 177 + inner], teal, 1, '3 3') +
    label([216, 153], 'ID  ' + val(inside), amber, 20) +
    label([216, 352], 'OD  ' + val(outside) + ' mm', '#eef6f1', 18) +
    label([508, 352], 'THICKNESS  ' + val(thickness) + ' mm', '#eef6f1', 18);
  const download = text('a', 'Save STEP envelope ↓');
  attachDownload(download, 'LS1-' + id + '-envelope.step');
  download.className = 'download';
  el('partInfo').replaceChildren(
    text('small', record.vehicle.year + ' · Camaro Z28 · MM6'),
    text('h2', record.part.name),
    text('p', record.part.revision),
    text('p', record.scope),
    download
  );
  dimensionTable(el('partTable'), record);
}

const stock = data.stock;
function chooseYear() {
  const row = stock.applications[el('car').value];
  const year = +el('year').value;
  const transmissions = row.transmissions.join(' or ');
  const title = [year, row.make, row.model, row.trim, row.body].join(' ');
  el('choice').replaceChildren(
    text('h3', title),
    text('p', 'LS1 · ' + row.generation + ' · ' + transmissions),
    text('p', row.notes)
  );
  const entries = row.sources.filter((k) => !/^gm\d{4}$/.test(k) || k === 'gm' + year);
  el('carRefs').replaceChildren(sources(entries.map((k) => [k, stock.sources[k]])));
}
function chooseCar() {
  const [first, last] = stock.applications[el('car').value].years;
  el('year').replaceChildren();
  for (let year = last; year >= first; year--) el('year').add(new Option(year, year));
  chooseYear();
}
stock.applications.forEach((row, index) => {
  el('car').add(new Option([row.model, row.trim, row.body].join(' '), index));
  const tr = el('allCars').insertRow();
  const range = [...new Set(row.years)].join('–');
  for (const cell of [
    range,
    row.make + ' ' + row.model,
    row.trim + ' ' + row.body,
    row.transmissions.join(' / '),
  ]) {
    tr.insertCell().textContent = cell;
  }
});
el('car').onchange = chooseCar;
el('year').onchange = chooseYear;
chooseCar();

for (const [key, { record }] of Object.entries(data.independentParts)) {
  const name = record.part.number === 'unknown' ? record.vehicle.year : record.part.number;
  el('part').add(new Option(record.part.name + ' · ' + name, key));
}
el('part').onchange = part;
part();
dimensionTable(el('coreTable'), data.record);
dimensionTable(el('interfaceTable'), data.interfaces);
for (const [name, value] of [
  ['Bore · mm', d.bore],
  ['Stroke · mm', d.stroke],
  ['Sweep · cc', Math.round(data.displacementCC)],
]) {
  const item = document.createElement('div');
  item.append(text('small', name), text('strong', value));
  el('stats').append(item);
}
fields('geometry', [
  ['Included angle', d.included + '°'],
  ['Bore pitch', fmt(d.pitch) + ' mm'],
  ['Right bank aft', '≈ ' + fmt(d.stagger, 1) + ' mm'],
  ['Crank to deck', fmt(d.deck, 3) + ' mm'],
  ['Rod centers', fmt(d.rod, 3) + ' mm'],
]);
const tabs = document.querySelectorAll('nav button');
for (const button of tabs) {
  button.onclick = () => {
    for (const other of tabs) {
      selected(other, other === button);
      el(other.dataset.page).hidden = other !== button;
    }
  };
}
reset();
