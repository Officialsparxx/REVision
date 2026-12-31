/** Standalone section sheet, all line geometry in the section's millimetre frame. */
const palette = {
  block: '#b9c6c7',
  liners: '#70cfca',
  caps: '#9babb9',
  housing: '#c5c7c8',
  lh: '#bf916b',
  rh: '#bf916b',
  pan: '#d0c0aa',
  baffle: '#ff9d68',
  union: '#f6c979',
};
const datum = '#83decc',
  estimate = '#ffac7d',
  ink = '#11171d',
  muted = '#b8c1cd';
const text = (x, y, string, size = 9, color = muted, extra = '') =>
  '<text x="' +
  x +
  '" y="' +
  y +
  '" font-size="' +
  size +
  '" fill="' +
  color +
  '" ' +
  extra +
  '>' +
  string +
  '</text>';

function line(x1, y1, x2, y2, color, dash = '') {
  return (
    '<path d="M' +
    x1 +
    ' ' +
    y1 +
    'L' +
    x2 +
    ' ' +
    y2 +
    '" stroke="' +
    color +
    '" stroke-width=".72" stroke-dasharray="' +
    (dash || 'none') +
    '"/>'
  );
}
function cross(x, y, r, color = datum) {
  return line(x - r, y, x + r, y, color) + line(x, y - r, x, y + r, color);
}

// General dimension in section coordinates. Its axis follows the two datums.
function dim(p, q, offset, label, estimated = true) {
  const length = Math.hypot(q[0] - p[0], q[1] - p[1]);
  const angle = (Math.atan2(q[1] - p[1], q[0] - p[0]) * 180) / Math.PI;
  const color = estimated ? estimate : datum;
  const labelWidth = label.length * 6.5 + 11;
  const above = length < labelWidth + 20;
  const ty = above ? offset - 11 : offset;
  let s = '<g transform="translate(' + p.join(' ') + ') rotate(' + angle + ')">';
  for (const end of [0, length]) {
    s += line(end, 0, end, offset + Math.sign(offset) * 4, color);
    s += line(end - 2.4, offset + 3, end + 2.4, offset - 3, color);
  }
  s += line(0, offset, length, offset, color);
  s +=
    '<rect x="' +
    (length - labelWidth) / 2 +
    '" y="' +
    (ty - 7.3) +
    '" width="' +
    labelWidth +
    '" height="14.6" rx="2" fill="' +
    ink +
    '"/>';
  s += text(length / 2, ty + 3.3, label, 10.5, color);
  return s + '</g>';
}

function annotations(id, d) {
  const [a, b, c] = d.faces;
  const center = (x, y, r) => cross(x, y, r);
  const row = (pts) => pts.map(([x, y]) => cross(x, y, 8, estimate)).join('');
  const marks = (pts) =>
    pts
      .map(
        ([x, y]) =>
          '<circle cx="' +
          x +
          '" cy="' +
          y +
          '" r="9" stroke="' +
          estimate +
          '" stroke-width="1" fill="none"/>'
      )
      .join('');
  const deg = (n, places = 1) => n.toFixed(places);
  if (id === 'longitudinal') {
    return [
      [-160, -322, 797, 632],
      line(a - 25, 0, c + 20, 0, datum, '13 3 2 3') +
        line(a - 25, -d.cam, b + 14, -d.cam, datum, '12 3 2 3') +
        line(a - 30, -d.rail, b + 13, -d.rail, estimate, '13 5') +
        dim([a, -213], [b, -213], -62, deg(b - a, 0) + ' block', false) +
        dim([b, -213], [c, -213], -62, deg(c - b) + ' shell') +
        dim([d.sump, -d.floor], [b, -d.floor], 29, deg(b - d.sump) + ' sump') +
        dim([b, -d.rail], [b, -d.floor], -30, deg(d.rail - d.floor) + ' deep') +
        dim([a, -d.cam], [a, 0], 49, deg(d.cam) + ' axis', false),
    ];
  }

  if (id === 'deck') {
    const xs = [0, 1, 2, 3].map((i) => d.stagger + d.pitch * i);
    const [first, second, third, last] = xs;
    const r = d.bore / 2;
    return [
      [-114, -176, 605, 398],
      line(first - r - 22, 0, last + r + 22, 0, datum, '11 3 2 3') +
        xs.map((x) => center(x, 0, 8)).join('') +
        dim([first, -4], [second, -4], -99, deg(d.pitch, 2) + ' pitch', false) +
        dim([third - r, -4], [third + r, -4], -99, 'Ø ' + deg(d.bore, 2), false) +
        dim([first, 0], [last, 0], 146, deg(3 * d.pitch, 2) + ' centers', false),
    ];
  }
  if (id === 'cylinder' || id === 'bearing') {
    const p = d.deck / Math.SQRT2,
      r = d.bore / (2 * Math.SQRT2);
    const axes = line(-254, 0, 254, 0, datum, '12 3 2 3') + line(0, 95, 0, -240, datum, '12 3 2 3');
    const rail = line(-142, -d.rail, 262, -d.rail, estimate, '13 4');
    const here =
      id === 'bearing'
        ? dim([-d.main / 2, 0], [d.main / 2, 0], 93, 'Ø ' + deg(d.main, 2), false)
        : line(0, 0, p + 38, -p - 38, datum, '11 3 2 3') +
          dim([p - r, -p - r], [p + r, -p + r], -39, 'Ø ' + deg(d.bore, 2), false);
    return [
      [-298, -307, 596, 583],
      axes + rail + here + dim([232, 0], [232, -d.rail], -35, deg(-d.rail, 0) + ' rail', false),
    ];
  }

  if (id === 'bell') {
    const [right, left] = d.dowels;
    return [
      [-304, -309, 600, 583],
      row(d.front) +
        marks(d.dowels) +
        center(0, 0, 12) +
        dim(left, right, -5, deg(right[0] - left[0]) + ' dowel span') +
        dim(d.front[7], d.front[6], 45, deg(d.front[6][0] - d.front[7][0], 0) + ' pan ears'),
    ];
  }
  if (id === 'gearbox') {
    const a = d.gear[2],
      b = d.gear[3];
    return [
      [-212, -209, 422, 459],
      row(d.gear) +
        marks(d.pins) +
        center(0, 0, 11) +
        dim(a, b, 0, deg(Math.hypot(b[0] - a[0], b[1] - a[1])) + ' bolt centers'),
    ];
  }
  if (id === 'rail') {
    const front = d.bolts.slice(-4)[0][0];
    const [u, v] = d.blank;
    return [
      [-155, -263, 668, 523],
      row(d.bolts) +
        marks(d.ports) +
        line(u, v, u - 22, v + 35, estimate) +
        text(u - 27, v + 45, 'Blank', 10, estimate) +
        dim([front, -94], [b, -94], -113, deg(b - front) + ' front row to rear') +
        dim(d.bolts[0], d.bolts[4], 50, deg(d.bolts[4][1] - d.bolts[0][1], 0) + ' rows'),
    ];
  }
  if (id === 'pad') {
    const [p, q, r] = d.pad;
    return [
      [8, -265, 234, 236],
      row(d.pad) + dim(r, p, -29, deg(p[0] - r[0], 0) + ' mm') + dim(p, q, -32, deg(q[1] - p[1], 0) + ' mm'),
    ];
  }
  if (id === 'eye') {
    const [u, v] = d.eye;
    return [
      [29, -282, 236, 281],
      cross(u, v, 10, estimate) +
        line(u + 5, v + 4, u + 43, v + 27, estimate) +
        line(u + 43, v + 27, u + 106, v + 27, estimate) +
        text(u + 75, v + 22, 'Ø ' + deg(d.id), 10, estimate) +
        dim([d.base[0], v], [u, v], -75, deg(u - d.base[0], 0) + ' offset'),
    ];
  }
  if (id !== 'filter') throw Error('Unknown section ' + id);
  const [x, , z] = d.filter;
  const [small, large] = d.threads;
  return [
    [-196, 5, 436, 282],
    line(-161, -d.rail, 198, -d.rail, datum, '10 3') +
      line(x, -d.rail - 12, x, -z + 48, estimate, '11 2 2 2') +
      line(x - small / 2, -z - 6, x - 62, -z + 11, estimate) +
      text(x - 89, -z + 15, 'M' + small, 10, estimate) +
      line(x - large / 2, -z + 15, x - 7, -z + 57, datum) +
      text(x, -z + 68, 'M' + large, 10, datum) +
      dim([171, -d.rail], [171, -z], -41, deg(d.rail - z, 0) + ' pad'),
  ];
}

function safe(value) {
  return value.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
}

export function drawing(cut, geometry) {
  const [bounds, notes] = annotations(cut.id, cut.references);
  const [x, y, w, h] = bounds;
  const origin = (a, b) => 'x="' + a + '" y="' + b + '"';
  const paths = [];
  for (const [key, shape] of Object.entries(cut.pieces)) {
    const label = geometry[key].name;
    const color = palette[geometry[key].group];
    paths.push(
      '<path fill="' +
        color +
        '" stroke="' +
        ink +
        '" stroke-width=".42" d="' +
        shape.path +
        '"><title>' +
        safe(label) +
        '</title></path>'
    );
  }
  const size = Math.min(10, w / 55);
  const title = text(x + 5, y + 12, 'LS1 / ' + cut.title.toUpperCase(), size, muted, 'text-anchor="start"');
  const unit = text(x + w - 5, y + 12, 'STUDY · mm', size, muted, 'text-anchor="end"');
  const bottom = y + h - 10;
  const caption = text(
    x + 5,
    bottom - 18,
    safe(cut.note),
    Math.min(9, w / (cut.note.length * 0.62 + 2)),
    muted,
    'text-anchor="start"'
  );
  const keys =
    text(x + 5, bottom, 'Reference', size, datum, 'text-anchor="start"') +
    text(x + w * 0.25, bottom, 'Estimated · Low confidence', size, estimate, 'text-anchor="start"') +
    text(x + w - 5, bottom, 'Fit unverified', size, muted, 'text-anchor="end"');

  const svg =
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="' +
    bounds.join(' ') +
    '" width="' +
    Math.round(w * 3) +
    '" height="' +
    Math.round(h * 3) +
    '" role="img">' +
    '<title>' +
    safe(cut.title) +
    ' · LS1 assembly study</title><desc>' +
    safe(cut.note) +
    ' Millimetres. Estimated geometry.</desc>' +
    '<rect ' +
    origin(x, y) +
    ' width="' +
    w +
    '" height="' +
    h +
    '" fill="#151a20"/>' +
    '<g fill-rule="evenodd" stroke-linejoin="round">' +
    paths.join('') +
    '</g>' +
    '<g text-anchor="middle" font-family="Consolas,monospace" fill="none">' +
    title +
    unit +
    line(x + 5, y + 21, x + w - 5, y + 21, '#475058') +
    notes +
    line(x + 5, bottom - 33, x + w - 5, bottom - 33, '#475058') +
    caption +
    keys +
    '</g></svg>';
  return { svg };
}
