// Offline worksheet. Charts are a separate product of the checked section data.
const $ = (id) => document.getElementById(id);
const { chart, table, report, rolling } = JSON.parse($('data').textContent);
const { extents, alternatives } = report;
const { stations } = chart;
const photo = report.photo.profile;
const base = extents.parts;
const lookup = new Map([...base, ...alternatives].map((p) => [p.key, p]));
const selected = () => lookup.get($('part').value);
const survey = report.measurements.survey;
const focusY = stations.findIndex((s) => s.station === survey.station);
let station = focusY,
  inches = false,
  zoom = false;
const unit = () => (inches ? 'in' : 'mm');
const fmt = (v, d = 1) => (Number(v.toFixed(d)) || 0).toLocaleString('en-US', { maximumFractionDigits: d });
const val = (v) => (inches ? fmt(v / 25.4, 3) : fmt(v));
const rulerValue = (v) => (inches ? fmt(v / 25.4, 4) : fmt(v, 3));
const length = (v) => val(v) + ' ' + unit();
const signed = (v, fn = fmt) => (v > 0 && Number(fn(v)) !== 0 ? '+' : '') + fn(v);
const num = (v) => fmt(v, 0);
const color = {
  grid: '#30393f',
  axis: '#59666f',
  ink: '#dce4e9',
  stroke: '#9aaeb8',
  orange: '#ff805d',
  cyan: '#77cfd4',
};
const svgNS = 'http://www.w3.org/2000/svg';
function draw(node, tag, properties, caption) {
  const elem = document.createElementNS(svgNS, tag);
  for (const [key, value] of Object.entries(properties)) elem.setAttribute(key, value);
  if (caption != null) elem.textContent = caption;
  node.append(elem);
  return elem;
}
const line = (s, x1, y1, x2, y2, stroke = color.grid, extra = {}) =>
  draw(s, 'line', { x1, x2, y1, y2, stroke, ...extra });
const label = (s, x, y, str, anchor = 'middle') => draw(s, 'text', { x, y, 'text-anchor': anchor }, str);
const path = (s, d, stroke, fill = 'none', width = 1.4) =>
  draw(s, 'path', { d, stroke, fill, 'stroke-width': width, 'stroke-linejoin': 'round' });
function rows(id, data) {
  const body = $(id).tBodies[0];
  body.replaceChildren();
  for (const cells of data) {
    const row = body.insertRow();
    for (const text of cells) row.insertCell().textContent = text;
  }
}
function point(event, svg) {
  const p = svg.createSVGPoint();
  p.x = event.clientX;
  p.y = event.clientY;
  return p.matrixTransform(svg.getScreenCTM().inverse());
}
function choosePart(key, atCurrentSection = false) {
  setPicks();
  $('part').value = key;
  const p = selected();
  if (!p) zoom = false;
  else if (!atCurrentSection || !stations[station].traces[key]) {
    const named = { mirror: 876, roofJoint: 2120, doorEmblem: 720, highStop: 2980, insideMirror: 1040 };
    const mid = named[key.split('.')[0]] ?? (p.min[1] + p.max[1]) / 2;
    const cuts = stations.filter((c) => c.traces[key]);
    const best = cuts.reduce((a, b) => (Math.abs(a.station - mid) <= Math.abs(b.station - mid) ? a : b));
    station = stations.indexOf(best);
  }
  update();
}
function move(index) {
  setPicks();
  station = Math.min(stations.length - 1, Math.max(0, index));
  if (!stations[station].traces[$('part').value]) zoom = false;
  update();
}
function displayParts() {
  const p = selected();
  if (!p || base.includes(p)) return base;
  if (p.key.startsWith('wiper.service.')) {
    return [
      ...base.filter((x) => !x.key.startsWith('wiper.')),
      ...alternatives.filter((x) => x.key.startsWith('wiper.')),
    ];
  }
  return [...base, p];
}
function tint(p) {
  if (p.key === selected()?.key) return color.orange;
  if (['windshield', 'backlight', 'insideMirror'].includes(p.key) || p.key.startsWith('glass.'))
    return color.cyan;
  return [
    'Roof and quarters',
    'Doors and fenders',
    'Front fascia',
    'Hood and cowl',
    'Trunk and spoiler',
    'Rear fascia',
  ].includes(p.layer)
    ? color.ink
    : color.stroke;
}
const sx = (y) => 43 + y * 0.153,
  sz = (z) => 250 - z * 0.153;
const wheelbase = table.camera.rear - table.camera.front;
function profile() {
  const s = $('profile');
  s.replaceChildren();
  for (let y = 0; y <= 5000; y += 250)
    line(s, sx(y), 23, sx(y), sz(0), y % 1000 ? color.grid : color.axis, { 'stroke-opacity': 0.58 });
  for (let z = 0; z <= 1400; z += 200) line(s, 32, sz(z), 817, sz(z), z === 0 ? color.axis : color.grid);
  const [body, ...others] = table.diagram;
  const outline = (ring) => 'M' + ring.map(([y, z]) => sx(y) + ',' + sz(z)).join('L') + 'Z';
  path(s, outline(body), color.ink, '#263139', 1.85);
  function contours(key, stroke, fill = 'none', width = 1, center = table.camera.front) {
    for (const points of chart.panelLines[key]) {
      const d = 'M' + points.map(([y, z]) => sx(y + center) + ',' + sz(table.camera.radius + z)).join('L');
      path(s, d, selected()?.key === key ? color.orange : stroke, fill, width);
    }
  }
  for (const key of ['rocker.L', 'fender.L', 'doorFront.L', 'doorRear.L', 'fuelDoor'])
    contours(key, '#8596a1');
  contours('cladding', '#677983');
  contours('moulding', '#798b97', '#344650', 0.9);
  contours('handles', '#99aab5', '#172127');
  contours('headlamp.L', '#bfd5dd', '#49636e');
  contours('taillamp.L', '#f2947f', '#793c36');
  contours('spoiler', color.ink, '#334650');
  for (const ring of others.slice(0, 3)) path(s, outline(ring), color.cyan, '#17373f');
  contours('mirror.L', '#bbccd5', '#385361');
  for (const [i, ring] of others.slice(3).entries()) {
    path(s, outline(ring), color.stroke, '#121619');
    const y = i ? table.camera.rear : table.camera.front;
    const cx = sx(y),
      cy = sz(table.camera.radius);
    for (const r of [218, 203.2])
      draw(s, 'circle', {
        cx,
        cy,
        r: r * 0.153,
        stroke: r === 218 ? color.stroke : color.ink,
        fill: r === 218 ? '#182126' : '#475b65',
      });
    contours('openings', color.stroke, '#182126', 0.9, y);
    contours('lugs', '#bdcdd7', '#182126', 0.7, y);
    line(s, cx, cy - 65, cx, 287, color.axis, { 'stroke-dasharray': '4 3' });
    line(s, cx - 9, cy, cx + 9, cy, color.ink);
    line(s, cx, cy - 9, cx, cy + 9, color.ink);
  }
  const a = sx(table.camera.front),
    b = sx(table.camera.rear);
  line(s, a, 282, b, 282, color.axis);
  for (const x of [a, b]) line(s, x - 5, 287, x + 5, 277, color.ink);
  label(s, (a + b) / 2, 303, 'Wheelbase ' + length(wheelbase));
  const p = selected();
  if (p) {
    const x = sx(p.min[1] + table.camera.front),
      y = sz(p.max[2] + table.camera.radius);
    draw(s, 'rect', {
      x,
      y,
      width: Math.max(0.9, p.span[1] * 0.153),
      height: Math.max(0.9, p.span[2] * 0.153),
      fill: color.orange,
      'fill-opacity': 0.12,
      stroke: color.orange,
      'stroke-dasharray': '5 4',
      'stroke-width': 1.3,
    });
  }
  const x = sx(stations[station].station + table.camera.front);
  line(s, x, 28, x, 264, color.orange, { 'stroke-width': 2 });
  path(s, 'M' + (x - 6) + ',18h12l-6,9Z', color.orange, color.orange);
  path(s, 'M' + (x - 6) + ',274h12l-6,-9Z', color.orange, color.orange);
}
// Keep the original plane segments, source entry and triangle with every pick.
const decoded = new WeakMap();
function sectionData(trace) {
  if (!decoded.has(trace)) {
    function bytes(input) {
      const raw = atob(input);
      return new DataView(Uint8Array.from(raw, (s) => s.charCodeAt(0)).buffer);
    }
    const p = bytes(trace.points),
      e = bytes(trace.edges);
    const xy = Array.from({ length: p.byteLength / 16 }, (_, k) => [
      p.getFloat64(16 * k, true),
      p.getFloat64(16 * k + 8, true),
    ]);
    const edges = [];
    let pathData = '';
    for (let k = 0; k < e.byteLength; k += 16) {
      const a = xy[e.getUint32(k, true)],
        b = xy[e.getUint32(k + 4, true)];
      const row = e.getUint32(k + 8, true),
        face = e.getUint32(k + 12, true);
      edges.push({ a, b, row, face });
      // This string is only for the SVG. Picking never reads it back.
      pathData += 'M' + a[0] + ',' + -a[1] + 'L' + b[0] + ',' + -b[1];
    }
    decoded.set(trace, { edges, pathData });
  }
  return decoded.get(trace);
}
let measuring = false;
let picks = [];
let comparison = null;
function setPicks(points = [], check = null) {
  picks = points;
  comparison = check;
}
function available() {
  const cut = stations[station],
    p = selected();
  if (p && cut.traces[p.key] && $('snap').checked) return [p];
  return displayParts().filter((part) => cut.traces[part.key]);
}
function mark(part, edge, t) {
  const { a, b, row, face } = edge;
  const at = (i) => (t === 1 ? b[i] : a[i] + t * (b[i] - a[i]));
  return {
    key: part.key,
    part: part.name,
    material: chart.materials[row],
    row,
    face,
    xyz: [at(0), stations[station].station, at(1)],
  };
}
function extentPoints(axis, parts, material) {
  let lo = Infinity,
    hi = -Infinity;
  const pts = [];
  for (const part of parts) {
    for (const edge of sectionData(stations[station].traces[part.key]).edges) {
      if (material && chart.materials[edge.row] !== material) continue;
      for (let t = 0; t <= 1; t++) {
        const v = (t ? edge.b : edge.a)[axis];
        if (v < lo) {
          lo = v;
          pts[0] = mark(part, edge, t);
        }
        if (v > hi) {
          hi = v;
          pts[1] = mark(part, edge, t);
        }
      }
    }
  }
  if (pts.length !== 2) throw Error('Check the measurement plane and surface.');
  return pts;
}
function extremes(axis) {
  setPicks(extentPoints(axis, available()));
  readRuler();
}
function traceMeasurement(id) {
  const roof = id === 'E';
  const y = roof ? survey.roofStation : survey.station;
  station = stations.findIndex((c) => c.station === y);
  const glass = lookup.get('glass.front.L');
  let points;
  if (roof) {
    points = extentPoints(0, [lookup.get('roofJoint.R'), lookup.get('roofJoint.L')], 'seal');
  } else {
    const pane = extentPoints(1, [glass], 'solar');
    points = id === 'C' ? pane : [extentPoints(1, [lookup.get('rocker.L')], 'paint')[0], pane[0]];
  }
  const axis = roof ? 0 : 2;
  const span = points[1].xyz[axis] - points[0].xyz[axis];
  if (Math.abs(span - survey.model[id]) > 1e-7)
    throw Error('Section endpoints disagree with the body survey.');
  const reference = survey.reference[id];
  setPicks(points, {
    id,
    axis: roof ? 'X' : 'Z',
    span,
    reference,
    difference: span - reference,
    source: 'CVS row 490, grouped sedan',
  });
  $('part').value = id === 'C' ? glass.key : '';
  $('snap').checked = true;
  measuring = true;
  zoom = id === 'C';
  update();
  $('crossTitle').scrollIntoView({ block: 'start' });
}
function closest(x, z, limit) {
  let pick = null;
  let min = limit * limit;
  for (const part of available()) {
    for (const edge of sectionData(stations[station].traces[part.key]).edges) {
      const { a, b } = edge;
      const dx = b[0] - a[0],
        dz = b[1] - a[1];
      const t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz)));
      const d2 = (a[0] + t * dx - x) ** 2 + (a[1] + t * dz - z) ** 2;
      if (d2 < min) {
        min = d2;
        pick = mark(part, edge, t);
      }
    }
  }
  return pick;
}
function reading() {
  const [a, b] = picks;
  const delta = b.xyz.map((v, i) => v - a.xyz[i]);
  return {
    application: table.application,
    revision: extents.revision,
    tableSha256: extents.tableSha256,
    units: 'mm',
    origin: extents.origin,
    axes: extents.axes,
    station: stations[station].label,
    method:
      'Straight line between two points on the assembled triangle sections. Rows and faces are zero-based.',
    status: extents.status,
    comparison,
    points: picks,
    delta,
    distance: Math.hypot(...delta),
  };
}
function readRuler() {
  const s = $('cross'),
    group = s.querySelector('.points');
  group?.remove();
  $('ruler').setAttribute('aria-pressed', String(measuring));
  $('reading').hidden = !measuring;
  s.classList.toggle('active', measuring);
  if (!measuring) return;
  const p = selected();
  $('restrict').hidden = !p || !stations[station].traces[p.key];
  const complete = picks.length === 2;
  $('referenceReadout').hidden = !comparison;
  if (comparison) {
    const { id, axis, span, reference, difference } = comparison;
    $('referenceReadout').textContent =
      id +
      ' · Δ' +
      axis +
      ' ' +
      rulerValue(span) +
      ' ' +
      unit() +
      '   /   CVS ' +
      length(reference) +
      '   /   Difference ' +
      signed(difference, rulerValue) +
      ' ' +
      unit();
  }
  $('record').disabled = !complete;
  $('clear').disabled = !picks.length;
  const layer = draw(s, 'g', { class: 'points' });
  const px = 1 / s.getScreenCTM().a;
  $('pixelSize').textContent =
    'One screen pixel spans about ' +
    rulerValue(px) +
    ' ' +
    unit() +
    '. Use the extremes for repeatable spans.';
  if (complete) {
    const { delta, distance } = reading();
    const [a, b] = picks.map((p) => p.xyz);
    line(layer, a[0], -a[2], b[0], -b[2], color.cyan, { 'stroke-width': 2, 'stroke-dasharray': '5 3' });
    $('result').textContent =
      'Distance ' +
      rulerValue(distance) +
      ' ' +
      unit() +
      '   ·   ΔX ' +
      signed(delta[0], rulerValue) +
      '   ·   ΔZ ' +
      signed(delta[2], rulerValue) +
      ' ' +
      unit();
  } else $('result').textContent = picks.length ? 'Choose point B' : 'Choose point A';
  for (const [index, id] of ['A', 'B'].entries()) {
    const pick = picks[index];
    const out = $('point' + id);
    out.hidden = !pick;
    if (!pick) continue;
    const [x, y, z] = pick.xyz;
    out.textContent =
      id +
      ' · ' +
      pick.part +
      ' · ' +
      pick.material +
      '   /   X ' +
      rulerValue(x) +
      '   Y ' +
      rulerValue(y) +
      '   Z ' +
      rulerValue(z) +
      ' ' +
      unit();
    draw(layer, 'circle', {
      cx: x,
      cy: -z,
      r: 4.5 * px,
      stroke: '#101316',
      fill: color.cyan,
      'stroke-width': 1.5,
    });
    const box = s.viewBox.baseVal;
    const tx = x > box.x + box.width - 24 * px ? -12 : 12;
    const ty = -z < box.y + 22 * px ? 19 : -7;
    label(layer, x + tx * px, -z + ty * px, id).style.fontSize = 14 * px + 'px';
  }
}
function takePoint(event) {
  if (!measuring) return;
  const s = $('cross');
  const q = point(event, s);
  const pick = closest(q.x, -q.y, 16 / s.getScreenCTM().a);
  if (!pick) {
    $('cutHint').textContent = 'No line nearby. Click closer to a section line or zoom to the selected part.';
    return;
  }
  if (picks.length === 2) setPicks();
  picks.push(pick);
  rulerHint();
  readRuler();
}
function rulerHint() {
  const p = selected();
  const only = p && $('snap').checked && stations[station].traces[p.key];
  $('cutHint').textContent =
    (only ? 'Snapping to the selected part. ' : 'Snapping to all visible lines. ') +
    (picks.length === 2
      ? 'Select another point to start over.'
      : 'Pick point ' + (picks.length ? 'B' : 'A') + ' on the section.');
}
function rulerSetup() {
  for (const key of ['C', 'D', 'E']) $('trace' + key).onclick = () => traceMeasurement(key);
  $('ruler').onclick = () => {
    measuring = !measuring;
    setPicks();
    cross();
  };
  $('cross').addEventListener('click', takePoint);
  $('snap').onchange = () => {
    setPicks();
    readRuler();
    rulerHint();
  };
  $('clear').onclick = () => {
    setPicks();
    readRuler();
    rulerHint();
  };
  $('vertical').onclick = () => {
    extremes(1);
    rulerHint();
  };
  $('lateral').onclick = () => {
    extremes(0);
    rulerHint();
  };
  $('record').onclick = () =>
    saveFile('1997-GTP-section-' + stations[station].station + '-mm.json', reading());
  new ResizeObserver(() => {
    if (measuring) readRuler();
  }).observe($('cross'));
}
function saveFile(name, record) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(record, null, 2) + '\n'], { type: 'application/json' })
  );
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}
function cross() {
  const s = $('cross'),
    cut = stations[station],
    p = selected();
  const visible = displayParts().filter((item) => cut.traces[item.key]);
  const onPlane = !!(p && cut.traces[p.key]);
  s.replaceChildren();
  let x = -1175,
    y = -1185,
    w = 2350,
    h = 1660;
  if (zoom && onPlane) {
    const { min, max } = cut.traces[p.key];
    const lo = min[0],
      hi = max[0],
      top = -max[1],
      bottom = -min[1];
    h = Math.max(35, bottom - top, (hi - lo) / 1.41) * 1.24;
    w = 1.41 * h;
    x = (lo + hi - w) / 2;
    y = (top + bottom - h) / 2;
  }
  s.setAttribute('viewBox', [x, y, w, h].join(' '));
  const tick = h < 150 ? 10 : h < 600 ? 50 : h < 1100 ? 100 : 250;
  for (let v = Math.ceil(x / tick) * tick; v < x + w; v += tick)
    line(s, v, y, v, y + h, v === 0 ? color.axis : color.grid);
  for (let v = Math.ceil(y / tick) * tick; v < y + h; v += tick)
    line(s, x, v, x + w, v, v === 0 ? color.axis : color.grid);
  if (!zoom) {
    line(s, x, table.camera.radius, x + w, table.camera.radius, color.axis, { 'stroke-dasharray': '6 4' });
    const positions = [
      [-1110, 'R', 'start'],
      [1110, 'L', 'end'],
    ];
    for (const [u, name, anchor] of positions) label(s, u, 441, name, anchor).style.fontSize = '72px';
  }
  for (const entry of visible.sort((a, b) => Number(a === p) - Number(b === p))) {
    const d = sectionData(cut.traces[entry.key]).pathData;
    const group = draw(s, 'g', {
      'data-part': entry.key,
      stroke: tint(entry),
      fill: 'none',
      opacity: onPlane && p !== entry ? 0.34 : 1,
    });
    draw(group, 'title', {}, entry.name);
    draw(group, 'path', {
      d,
      'stroke-width': entry === p ? 2.2 : 1.45,
      'stroke-linejoin': 'round',
      'stroke-dasharray': entry.status === 'Visual placeholder' ? '4 4' : 'none',
    });
    draw(group, 'path', {
      d,
      stroke: 'transparent',
      fill: 'none',
      'stroke-width': 7,
      'pointer-events': 'stroke',
    });
    group.addEventListener('click', () => {
      if (!measuring) choosePart(entry === p ? '' : entry.key, true);
    });
  }
  $('zoom').disabled = !onPlane;
  $('zoom').setAttribute('aria-pressed', String(zoom));
  $('zoom').textContent = zoom ? 'Full section' : 'Zoom to part';
  $('cutRead').textContent = 'Y ' + signed(cut.station, val) + ' ' + unit();
  $('cutCount').textContent = visible.length + ' parts · grid ' + length(tick);
  $('cutHint').textContent = !p
    ? 'Select a line to inspect its part. Dashed lines mark visual placeholders.'
    : onPlane
      ? 'Orange marks the selected section. The side diagram shows its assembled bounds.'
      : 'The selected part has no trace at this station.';
  $('return').hidden = !p || onPlane;
  readRuler();
  if (measuring) rulerHint();
}
function measures() {
  const part = selected();
  const q = part || extents;
  $('partLabel').textContent = part ? part.name : 'Assembled exterior';
  $('status').textContent = part
    ? (!base.includes(part) ? 'Optional layer. ' : '') + part.status
    : 'The full span includes both door mirrors. These bounds describe model vertices and can include empty space.';
  $('quantity').textContent =
    (part ? part.layer : base.length + ' parts') +
    ' · ' +
    num(q.vertices) +
    ' vertices · ' +
    num(q.triangles) +
    ' triangles';
  $('bounds').caption.textContent = 'Assembled coordinates in ' + unit() + ' from the front hub midpoint';
  rows(
    'bounds',
    extents.axes.map((axis, i) => [axis, val(q.min[i]), val(q.max[i]), val(q.span[i])])
  );
}
function comparisons() {
  const m = table.inspection;
  const compare = ([title, ref, value]) => [
    title,
    val(ref),
    value == null ? '—' : val(value),
    value == null ? 'Open' : signed(value - ref, val),
  ];
  $('unitHint').textContent = 'Model minus reference · ' + unit();
  const [front, rear] = ['front', 'rear'].map((k) => rolling[k + 'L'].center[0] - rolling[k + 'R'].center[0]);
  rows(
    'scale',
    [
      ['Length', 4991, m.length],
      ['Body width', 1845, m.width],
      ['Height', 1390, m.height],
      ['Wheelbase', 2807, rolling.rearL.center[1] - rolling.frontL.center[1]],
      ['Front track', 1568, front],
      ['Rear track', 1552, rear],
    ].map(compare)
  );
  rows(
    'glass',
    [
      ['A · Hood projection', 1270, null],
      ['B · Backlight base', 740, m.B],
      ['C · Clear height', 380, m.C],
      ['D · Sill to glass', 750, m.D],
      ['E · Outer rails', 1200, m.E],
    ].map(compare)
  );
  $('glassNote').textContent =
    'The hood extension misses the visible windshield. B uses the top edge of the rear dark band. The outer seal gives ' +
    length(m.rearSeal) +
    ' from the tail. C and D share station Y ' +
    length(m.station) +
    '.';
}

// The entire profile and the car stay fixed when a different endpoint is
// selected. Only the distance marker changes. Read the original YZ samples.
let edgeCode = 'B',
  edgeIndex = 0;

function edgePlot() {
  const data = chart.surrounds[edgeCode];
  const front = edgeCode === 'A';
  const svg = $('edgePlot');
  const mark = data.marks[edgeIndex];
  const { min, max } = data.trace;
  const scale = Math.min(580 / (max[0] - min[0]), 180 / (max[1] - min[1]));
  const x = (y) => 320 + scale * (y - (min[0] + max[0]) / 2);
  const h = (z) => 144 - scale * (z - (min[1] + max[1]) / 2);
  const pos = (p) => x(p[0]) + ',' + h(p[1]);
  const ref = x(data.referenceY);
  const pin = x(mark.xyz[1]);
  svg.replaceChildren();
  for (let i = Math.ceil(min[0] / 20); i * 20 <= max[0]; i++) line(svg, x(i * 20), 39, x(i * 20), 251);
  for (let i = Math.ceil(min[1] / 20); i * 20 <= max[1]; i++) line(svg, 18, h(i * 20), 622, h(i * 20));
  line(svg, ref, 30, ref, 252, color.ink, { 'stroke-dasharray': '5 5', 'stroke-width': 1.5 });
  const tones = {
    solar: color.cyan,
    gloss: color.orange,
    seal: '#c5affb',
    trim: '#c5affb',
    paint: color.ink,
  };
  for (const { a, b, row } of sectionData(data.trace).edges) {
    const name = chart.materials[row];
    path(svg, 'M' + pos(a) + 'L' + pos(b), tones[name] || color.stroke, 'none', name === 'liner' ? 1 : 2.5);
  }
  if (front) {
    const { intersection, crownEnd, hoodLine, glassLine } = survey.projections[1];
    for (const [[m, b], y, shade] of [
      [hoodLine, crownEnd, color.ink],
      [glassLine, data.marks[4].xyz[1], color.cyan],
    ]) {
      line(svg, x(y), h(m * y + b), x(intersection), h(m * intersection + b), shade, {
        'stroke-width': 1.5,
        'stroke-dasharray': '3 3',
      });
    }
    draw(svg, 'circle', {
      cx: x(intersection),
      cy: h(hoodLine[0] * intersection + hoodLine[1]),
      r: 3.5,
      fill: color.ink,
    });
  }
  line(svg, ref, 32, pin, 32, color.orange, { 'stroke-width': 1.5 });
  for (const v of [ref, pin]) line(svg, v - 4, 37, v + 4, 27, color.orange);
  line(svg, pin, 32, pin, h(mark.xyz[2]), color.orange);
  const caption = 'Δ ' + signed(mark.minusReference, val) + ' ' + unit();
  label(svg, (pin + ref) / 2, 19, caption);
  for (const [i, entry] of data.marks.entries()) {
    if (i !== edgeIndex)
      draw(svg, 'circle', {
        cx: x(entry.xyz[1]),
        cy: h(entry.xyz[2]),
        r: 4.1,
        fill: '#191e22',
        stroke: color.ink,
      });
  }
  draw(svg, 'circle', {
    cx: pin,
    cy: h(mark.xyz[2]),
    r: 6,
    fill: color.orange,
    stroke: '#101316',
    'stroke-width': 2,
  });
  label(svg, 18, 280, '← Front', 'start');
  label(svg, 320, 280, 'Grid ' + length(20));
  label(svg, 622, 280, 'Rear →', 'end');
  svg.onclick = (event) => {
    const p = point(event, svg);
    const distance = data.marks.map(({ xyz }) => Math.hypot(p.x - x(xyz[1]), p.y - h(xyz[2])));
    edgeIndex = distance.indexOf(Math.min(...distance));
    edgePlot();
  };
  $('edgeRead').textContent =
    mark.label +
    ' · Y ' +
    length(mark.xyz[1]) +
    ' · Z ' +
    length(mark.xyz[2]) +
    ' · Row ' +
    mark.row +
    ' / face ' +
    mark.face;
  for (const [i, b] of Array.from($('edgePoints').querySelectorAll('button')).entries())
    b.setAttribute('aria-pressed', String(i === edgeIndex));
}

function edgePanel() {
  const data = chart.surrounds[edgeCode];
  const front = edgeCode === 'A';
  $('edgeTitle').textContent = front ? 'Hood and windshield' : 'Rear glass and trunk lid';
  $('edgeA').setAttribute('aria-pressed', String(front));
  $('edgeB').setAttribute('aria-pressed', String(!front));
  $('edgeCaption').textContent =
    'From the ' + (front ? 'front' : 'rear') + ' bumper · CVS ' + edgeCode + ' = ' + length(data.reference);
  const body = $('edgePoints').tBodies[0];
  body.replaceChildren();
  for (const [i, mark] of data.marks.entries()) {
    const row = body.insertRow();
    const button = document.createElement('button');
    button.textContent = mark.label;
    button.onclick = () => {
      edgeIndex = i;
      edgePlot();
    };
    row.insertCell().append(button);
    row.insertCell().textContent = val(mark.fromBumper);
    row.insertCell().textContent = signed(mark.minusReference, val);
  }
  $('edgeExplanation').textContent = front
    ? 'The dashed extensions intersect at the white dot, ' +
      length(survey.projections[1].aheadOfGlass) +
      ' ahead of the modeled glass. The actual base under the cowl is unknown. A stays open.'
    : 'The Canadian guide puts B at the top of the lower dark band. On this model that point lies ' +
      length(data.marks[0].minusReference) +
      ' ahead of the dashed survey line.';
  $('edgeNote').textContent = front
    ? 'Each row shows a possible visual landmark. None establishes where the extended hood line meets real glass.'
    : 'The lid crest is ' +
      length(Math.abs(data.marks[5].minusReference)) +
      ' from the survey station. This close match is on the trunk lid. The glass discrepancy remains open.';
  const source = chart.surrounds.compilations;
  $('compilations').textContent =
    'The 1998–2003 GT/GTP sedan rows repeat all seven 1997 measurements. Each lists 1997 as its compilation year. Count these as one source. Annual rows from 1997 through 2003 are ' +
    source.map((v) => v.row).join(', ') +
    '.';
  edgePlot();
}

function edgeSetup() {
  function show(code, reveal) {
    edgeCode = code;
    edgeIndex = 0;
    edgePanel();
    if (reveal) {
      $('surrounds').open = true;
      $('edge' + code).focus({ preventScroll: true });
      $('surrounds').scrollIntoView({ block: 'start' });
    }
  }
  for (const code of ['A', 'B']) {
    $('trace' + code).onclick = () => show(code, true);
    $('edge' + code).onclick = () => show(code, false);
  }
  $('saveEdges').onclick = () => {
    const { A, B, compilations, units } = chart.surrounds;
    const section = ({ trace, ...data }) => ({
      ...data,
      segmentsYZ: sectionData(trace).edges.map(({ a, b, row, face }) => ({
        a,
        b,
        row,
        face,
        material: chart.materials[row],
      })),
    });
    saveFile('1997-GTP-centerline-mm.json', {
      application: table.application,
      revision: report.revision,
      tableSha256: extents.tableSha256,
      units,
      origin:
        'Front hub midpoint. X left, Y aft, Z up. Cut at X = 0. Zero-based native row and face indices.',
      status:
        'Visual exterior study. A is unresolved. Only the top of the lower dark band measures B. Other landmarks show endpoint sensitivity.',
      compilations,
      A: { ...section(A), projections: survey.projections },
      B: section(B),
    });
  };
}

let windshield = true;
function glassWidth(key, main, x, h) {
  const { axisYZ, profiles } = chart.glazing[key];
  const cut = profiles[$('paneSection').valueAsNumber];
  const [y, z] = cut.origin;
  line(
    main,
    x(y) - axisYZ[0] * 18,
    h(z) + axisYZ[1] * 18,
    x(y) + axisYZ[0] * 18,
    h(z) - axisYZ[1] * 18,
    color.ink,
    { 'stroke-width': 2 }
  );
  const svg = $('paneWidth');
  svg.replaceChildren();
  const xPos = (v) => 320 + v * 0.36,
    zPos = (v) => 48 - v * 0.36;
  for (let i = -800; i <= 800; i += 100)
    line(svg, xPos(i), 16, xPos(i), 113, i === 0 ? color.axis : color.grid);
  for (const z of [-100, 0]) line(svg, 21, zPos(z), 619, zPos(z), color.grid);
  const { edges } = sectionData(cut.trace);
  const pathByTone = { solar: '', gloss: '' };
  let low = edges[0].a,
    high = edges[0].a;
  const pos = (p) => xPos(p[0]) + ',' + zPos(p[1]);
  for (const { a, b, row } of edges) {
    for (const p of [a, b]) {
      if (p[0] < low[0]) low = p;
      if (p[0] > high[0]) high = p;
    }
    pathByTone[chart.materials[row]] += 'M' + pos(a) + 'L' + pos(b);
  }
  line(svg, xPos(low[0]), zPos(low[1]), xPos(high[0]), zPos(high[1]), color.ink, {
    'stroke-dasharray': '5 4',
  });
  path(svg, pathByTone.solar, color.cyan, 'none', 2.6);
  path(svg, pathByTone.gloss, color.orange, 'none', 4);
  label(svg, 320, 144, 'Chord ' + length(cut.chord) + '  /  Arc ' + length(cut.width));
  const caption =
    num(cut.fraction * 100) + '% from front · ' + length(cut.fraction * survey.glazing[key].bandedArc);
  $('paneLocation').textContent = caption;
  $('paneSection').setAttribute('aria-valuetext', caption);
  $('paneArc').textContent =
    'At this section the exposed surface is ' +
    length(cut.width - cut.chord) +
    ' longer than the dashed chord. The change in depth across the glass is ' +
    length(cut.rise) +
    '.';
  return cut;
}
function centerGlass() {
  const key = windshield ? 'windshield' : 'backlight';
  const pane = survey.glazing[key];
  const svg = $('panePlot');
  const station = windshield ? survey.nose + survey.reference.A : survey.tail - survey.reference.B;
  const data = pane.centerYZ,
    first = data[0][0];
  const start = windshield ? 100 : 2030;
  const x = (y) => 29 + 0.485 * (y - start),
    h = (z) => 260 - 0.485 * (z - 580);
  const xy = ([y, z]) => x(y) + ',' + h(z);
  svg.replaceChildren();
  for (let z = 600; z <= 1100; z += 100) line(svg, 16, h(z), 618, h(z), color.grid);
  for (let y = Math.ceil(start / 100) * 100; y < start + 1200; y += 100)
    line(svg, x(y), 8, x(y), 265, color.grid);
  line(svg, x(station), 11, x(station), 258, color.ink, { 'stroke-dasharray': '5 5', 'stroke-width': 1.5 });
  const clear = data.filter(([y]) => y >= pane.clearEnds[0][0] && y <= pane.clearEnds[1][0]);
  const bands = [
    data.filter(([y]) => y <= pane.clearEnds[0][0]),
    data.filter(([y]) => y >= pane.clearEnds[1][0]),
  ];
  path(svg, bands.map((band) => 'M' + band.map(xy).join('L')).join(''), color.orange, 'none', 5);
  path(svg, 'M' + clear.map(xy).join('L'), color.cyan, 'none', 3);
  if (windshield) {
    const { hoodLine, glassLine, crownEnd, intersection, aheadOfGlass } = survey.projections[1];
    function run([m, b], a, c, stroke, dashed = false) {
      line(svg, x(a), h(m * a + b), x(c), h(m * c + b), stroke, {
        'stroke-width': 2,
        'stroke-dasharray': dashed ? '3 3' : 'none',
      });
    }
    run(hoodLine, crownEnd - 60, crownEnd, color.ink);
    run(hoodLine, crownEnd, intersection, color.ink, true);
    run(glassLine, intersection, first, color.cyan, true);
    draw(svg, 'circle', {
      cx: x(intersection),
      cy: h(hoodLine[0] * intersection + hoodLine[1]),
      r: 4,
      fill: color.ink,
    });
    $('projection').textContent =
      'The last ' +
      length(60) +
      ' of the hood and the first glass band meet only when extended. The white dot falls ' +
      length(aheadOfGlass) +
      ' ahead of the glass. The dashed station is the Canadian A reference.';
  } else {
    $('projection').textContent =
      'The upper edge of the lower dark band is ' +
      length(survey.difference.B) +
      ' ahead of the Canadian B station. Using the outer seal changes the difference to ' +
      signed(survey.backlight.outerSeal - survey.reference.B, val) +
      ' ' +
      unit() +
      '.';
  }
  label(svg, 16, 295, '← Front', 'start');
  label(svg, 618, 295, 'Rear →', 'end');
  label(svg, 317, 295, 'Grid ' + length(100));
  $('frontPane').setAttribute('aria-pressed', String(windshield));
  $('rearPane').setAttribute('aria-pressed', String(!windshield));
  $('readingUnits').textContent = unit();
  const cut = glassWidth(key, svg, x, h);
  rows('paneData', [
    ['Clear center arc', val(pane.clearArc)],
    ['Arc including dark bands', val(pane.bandedArc)],
    ['Straight chord with bands', val(pane.bandedChord)],
    ['Maximum lateral span', val(pane.transverseSpan)],
    ['Selected width · straight', val(cut.chord)],
    ['Selected width · curved', val(cut.width)],
    ['NAGS replacement', pane.catalogMM.map(val).join(' × ')],
    [
      'Industria de Cristal Templado',
      (windshield ? [37.4, 53.7] : [36.8, 55]).map((v) => val(v * 25.4)).join(' × '),
    ],
  ]);
  $('partNumbers').textContent =
    pane.catalogParts.join(' / ') +
    ' · Catalog sizes are read as inches. The 1999 NAGS catalog covers the 1997 sedan. A later edition repeats those sizes for related years. ' +
    (windshield
      ? 'The other catalog lists a different windshield size for the same part numbers.'
      : 'Both catalogs agree on this rear glass size.');
}
function hubSection() {
  if (!report.datums?.sides) return;
  $('hubPanel').hidden = false;
  const series = report.datums.sides[$('hubSide').value];
  const input = $('sample');
  input.max = series.samples.length - 1;
  const sample = series.samples[input.valueAsNumber];
  const { flange, web, overlap, radius, y, z } = sample;
  const svg = $('stack');
  svg.replaceChildren();
  const x = (v) => 44 + (v - 35) * 30;
  for (let tick = 35; tick <= 53; tick++) {
    const major = (tick - 35) % 5 === 0 || tick === 52;
    line(svg, x(tick), 18, x(tick), 148, major ? color.axis : color.grid);
    if (major) label(svg, x(tick), 169, val(tick));
  }
  const start = Math.max(flange[0], web[0]);
  draw(svg, 'rect', {
    x: x(start),
    y: 16,
    width: overlap * 30,
    height: 129,
    fill: color.orange,
    opacity: 0.16,
  });
  for (const [span, top, tone] of [
    [flange, 43, color.cyan],
    [web, 108, color.orange],
  ]) {
    const [a, b] = span;
    draw(svg, 'rect', { x: x(a), y: top - 11, width: x(b) - x(a), height: 22, rx: 2, fill: tone });
    label(svg, (x(a) + x(b)) / 2, top + 5, val(a) + ' – ' + val(b)).style.fill = '#10181c';
  }
  label(svg, x(start + overlap / 2), 82, length(overlap) + ' overlap').style.fill = color.ink;
  label(svg, 320, 200, 'Outboard from wheel center plane (' + unit() + ') →');
  $('overlap').textContent = length(overlap);
  $('tested').textContent =
    series.samples.filter((s) => s.overlap > 0).length + ' / ' + series.samples.length;
  const mean = series.hardware.reduce((sum, s) => sum + s.separation, 0) / series.hardware.length;
  $('centering').textContent =
    'At this wheel, the five reference stud axes differ from the nearest rotor hole axes by an average of ' +
    length(mean) +
    '. The study uses a 115 mm wheel circle and a 118 mm replacement rotor circle.';
  $('sampleRead').textContent = 'Radius ' + length(radius) + ' · Y ' + length(y) + ' · Z ' + length(z);
  input.setAttribute('aria-valuetext', $('sampleRead').textContent);
}
function planPlot() {
  const { plan } = chart;
  const svg = $('plan');
  svg.replaceChildren();
  const item = plan.rows[$('planRow').valueAsNumber];
  const scale = 0.17,
    x = (v) => 30 + (v - 1050) * scale,
    y = (v) => 158 - v * scale;
  for (let i = 1250; i <= 4500; i += 250) line(svg, x(i), 35, x(i), 159, color.grid);
  for (let i = 0; i <= 600; i += 100) line(svg, 24, y(i), 620, y(i), i === 0 ? color.axis : color.grid);
  for (const [k, edge] of plan.edges.entries()) {
    label(svg, x(plan.rows[0].hits[k].drawing), 23, edge);
    for (const [source, tone] of [
      ['drawing', color.cyan],
      ['model', color.orange],
    ]) {
      const d = plan.rows.map((row) => x(row.hits[k][source]) + ',' + y(row.x));
      path(svg, 'M' + d.join('L'), tone, 'none', 2);
    }
  }
  line(svg, 26, y(item.x), 620, y(item.x), color.ink, { 'stroke-dasharray': '4 4' });
  for (const hit of item.hits) {
    for (const [position, fill] of [
      [hit.drawing, color.cyan],
      [hit.model, color.orange],
    ])
      draw(svg, 'circle', { cx: x(position), cy: y(item.x), r: 4, fill });
  }
  label(svg, 24, 189, '← Front', 'start');
  label(svg, 620, 189, 'Rear →', 'end');
  label(svg, 322, 189, 'Vehicle centerline');
  label(svg, 322, 227, 'Grid ' + length(250) + ' × ' + length(100));
  const at = 'Row ' + item.row + ' · ' + length(item.x) + ' from center';
  $('planRead').textContent = at;
  $('planRow').setAttribute('aria-valuetext', at);
  const value = (v) => (inches ? fmt(v / 25.4, 1) : num(v));
  rows(
    'planTable',
    item.hits.map((hit, k) => [plan.edges[k], value(hit.drawing), value(hit.model), signed(hit.delta, value)])
  );
  $('planNote').textContent =
    'Distances in ' +
    unit() +
    ' from the nominal nose. Positive means the model edge is farther aft. One pixel represents about ' +
    length(plan.millimetersPerPixel[0]) +
    ' along the car. The illustration was scaled to the published length and width.';
}
function update() {
  $('index').textContent = String(station + 1).padStart(2, '0') + ' / ' + stations.length;
  $('position').value = station;
  $('position').setAttribute('aria-valuetext', stations[station].label);
  $('plane').selectedIndex = station;
  $('prev').disabled = station === 0;
  $('next').disabled = station === stations.length - 1;
  $('mm').setAttribute('aria-pressed', String(!inches));
  $('inch').setAttribute('aria-pressed', String(inches));
  profile();
  cross();
  measures();
  comparisons();
  edgePanel();
  centerGlass();
  hubSection();
  planPlot();
}
function photoPlot() {
  const svg = $('plot'),
    plot = photo.rows;
  const x = (k) => 22 + k * 24.5,
    y = (v) => 18 + (v - 337) * 0.63;
  const curve = (key) => 'M' + plot.map((r, k) => [x(k), y(r[key])].join(',')).join('L');
  for (let v = 0; v <= 30; v += 3) line(svg, x(v), 16, x(v), 258, color.grid);
  path(svg, curve('model'), color.orange, 'none', 2);
  line(svg, 10, 210, 770, 210, color.axis, { 'stroke-dasharray': '4 4' });
  for (const [k, row] of plot.entries()) {
    draw(svg, 'circle', { cx: x(k), cy: y(row.photo), r: 4, fill: color.cyan, stroke: '#17333c' });
    line(svg, x(k), 210, x(k), 210 + 4.3 * row.delta, row.delta > 0 ? color.orange : color.cyan, {
      'stroke-width': 5,
    });
  }
  const mark = line(svg, 0, 5, 0, 258, color.ink, { 'stroke-dasharray': '4 4' });
  const read = (k) => {
    const r = plot[k];
    mark.setAttribute('x1', x(k));
    mark.setAttribute('x2', x(k));
    $('column').value = k;
    $('column').setAttribute('aria-valuetext', 'Image column ' + r.x);
    $('pixelRead').textContent =
      'Column ' +
      r.x +
      ' · Photo ' +
      r.photo +
      ' · Model ' +
      fmt(r.model) +
      ' · Δ ' +
      signed(r.delta) +
      ' px';
  };
  $('column').oninput = (e) => read(e.target.valueAsNumber);
  svg.onclick = (e) => read(Math.max(0, Math.min(30, Math.round((point(e, svg).x - 22) / 24.5))));
  read(plot.findIndex((r) => Math.abs(r.delta) === photo.maxAbsolute));
  $('median').textContent = fmt(photo.medianAbsolute) + ' px';
  $('max').textContent = fmt(photo.maxAbsolute) + ' px';
  rows(
    'edgeTest',
    photo.borders.map((b) => [
      b.pane === 'windshield' ? 'Front' : 'Rear',
      b.rows.length,
      fmt(b.meanAbsolute) + ' px',
      fmt(b.maxAbsolute) + ' px',
    ])
  );
  const [lo, mid, hi] = photo.sensitivity;
  $('yaw').textContent =
    'At ' +
    fmt(mid.yaw, 2) +
    '° yaw the nose is ' +
    fmt(Math.abs(mid.noseDelta)) +
    ' px left of the photo. A 2° change either way shifts the difference from ' +
    signed(lo.noseDelta) +
    ' to ' +
    signed(hi.noseDelta) +
    ' px.';
  rows(
    'panes',
    photo.glass.map((r) => [
      { front: 'Front', rear: 'Rear', quarter: 'Fixed' }[r.pane] + ' · ' + r.rows.length,
      ...[r.top, r.base, r.span].map((n) => signed(n) + ' px'),
    ])
  );
}
function init() {
  $('part').add(new Option('Entire exterior', ''));
  const groups = new Map();
  for (const p of lookup.values()) {
    const label = base.includes(p) ? p.layer : 'Optional references';
    if (!groups.has(label)) {
      const group = document.createElement('optgroup');
      group.label = label;
      groups.set(label, group);
      $('part').append(group);
    }
    groups.get(label).append(new Option(p.name, p.key));
  }
  for (const [i, s] of stations.entries()) $('plane').add(new Option(s.label, i));
  $('position').max = stations.length - 1;
  $('part').onchange = (e) => choosePart(e.target.value);
  $('hubSide').onchange = hubSection;
  $('sample').oninput = hubSection;
  $('paneSection').oninput = centerGlass;
  $('planRow').oninput = planPlot;
  $('savePlan').onclick = () =>
    saveFile('1997-GTP-overhead-mm.json', {
      revision: report.revision,
      tableSha256: report.extents.tableSha256,
      origin:
        'Triangle coordinates from the hub midpoint. +X left, +Y aft, +Z up. Nominal nose at Y = -1087 mm.',
      ...chart.plan,
    });
  $('plane').onchange = (e) => move(e.target.selectedIndex);
  $('position').oninput = (e) => move(e.target.valueAsNumber);
  $('prev').onclick = () => move(station - 1);
  $('next').onclick = () => move(station + 1);
  $('return').onclick = () => choosePart($('part').value);
  $('profile').onclick = (e) => {
    const target = (point(e, $('profile')).x - 43) / 0.153 - table.camera.front;
    const closest = stations.reduce((a, b) =>
      Math.abs(a.station - target) <= Math.abs(b.station - target) ? a : b
    );
    move(stations.indexOf(closest));
  };
  $('reset').onclick = () => {
    measuring = false;
    zoom = false;
    station = focusY;
    $('snap').checked = true;
    choosePart('');
  };
  $('zoom').onclick = () => {
    zoom = !zoom;
    cross();
  };
  $('mm').onclick = () => {
    inches = false;
    update();
  };
  $('inch').onclick = () => {
    inches = true;
    update();
  };
  $('frontPane').onclick = () => {
    windshield = true;
    centerGlass();
  };
  $('rearPane').onclick = () => {
    windshield = false;
    centerGlass();
  };
  $('save').onclick = () => {
    const p = selected();
    const choice = p
      ? {
          ...extents,
          min: p.min,
          max: p.max,
          span: p.span,
          vertices: p.vertices,
          triangles: p.triangles,
          parts: [p],
        }
      : extents;
    saveFile('1997-GTP-' + (p?.key || 'exterior') + '-mm.json', choice);
  };
  $('native').textContent =
    'The native ZIP stores ' +
    num(report.decoded.triangles) +
    ' triangles including alternatives, in 64-bit millimetres. The default GLB uses 32-bit metres.';
  $('revision').textContent = 'Study revision ' + report.revision.slice(0, 12);
  rulerSetup();
  edgeSetup();
  update();
  photoPlot();
}
init();
