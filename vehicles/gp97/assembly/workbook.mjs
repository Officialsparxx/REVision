// This file runs inline in the local section inspector. Only one cut is decoded at a time.
const $ = (id) => document.getElementById(id);
const make = (tag, label) => {
  const el = document.createElement(tag);
  if (label !== undefined) el.textContent = label;
  return el;
};
const study = JSON.parse($('index').textContent);
const { parts, cuts, drawing, camera, rows } = study;
const components = new Map(parts.map((p, i) => [p.key, { ...p, optional: i >= study.visible }]));
const axes = {
  X: 'Longitudinal',
  Y: 'Cross section',
  Z: 'Horizontal',
  L: 'Left spindle',
  R: 'Right spindle',
};
const labels = {
  X: 'Front ←   ·   Z up',
  Y: 'Driver side →   ·   Z up',
  Z: 'Front ←   ·   Driver side ↓',
  L: 'Outboard →   ·   Local up ↑',
  R: 'Outboard →   ·   Local up ↑',
};
const presets = [
  ['Center', 'X', 0],
  ['Driver', 'X', 379],
  ['Roof', 'Y', 1630],
  ['Front hub', 'L', 0],
  ['Engine', 'Y', -235],
  ['Cabin', 'Y', 1225],
  ['Floor', 'Z', -64],
  ['Rear axle', 'Y', 2807],
];
const schemes = [
  ['Body', '#ebebe5'],
  ['Glass', '#70d4e9'],
  ['Cabin', '#e4bc80'],
  ['Powertrain', '#ff886d'],
  ['Chassis', '#88c8ac'],
  ['Wheels', '#aec0da'],
  ['Lines', '#d1afe7'],
  ['Optional', '#adacaa'],
];
function system(p) {
  if (p.optional) return 7;
  if (p.key.startsWith('wheels.')) return 5;
  if (/^(windshield|backlight|glass\.)/.test(p.key)) return 1;
  if (/Headliner|Seats|Door trim|Cockpit|Luggage/.test(p.layer)) return 2;
  if (/Hoses|reservoir|Battery|Reservoirs|Fuel tank|Exhaust/.test(p.layer)) return 6;
  if (/^(power\.)/.test(p.key) || /Air cleaner|Radiator/.test(p.layer)) return 3;
  if (/hubs|suspension|Floor|Frames|Half-shafts/.test(p.layer)) return 4;
  return 0;
}
const diagram = $('drawing'),
  ctx = diagram.getContext('2d', { alpha: false });
const dark = '#121c21',
  accent = '#ff9671',
  cream = '#fff5d5';
let inches = false,
  index = -1,
  key = '',
  only = false,
  ruler = false,
  request = 0,
  focus = null;
let curves = [],
  picks = [],
  hidden = new Set(),
  hover = null,
  frame = 0,
  raw = null;
let width = 1,
  height = 1,
  scale = 1,
  cx = 0,
  cy = 0,
  fitScale = 1;
const unit = () => (inches ? 'in' : 'mm');
const ratio = () => (inches ? 25.4 : 1);
const number = (value, digits = 1) => {
  const s = (value / ratio()).toFixed(digits + (inches ? 1 : 0));
  return Number(s) === 0 ? s.replace('-', '') : s;
};
const withUnit = (v, d) => number(v, d) + ' ' + unit();
const whole = (n) => n.toLocaleString('en-US');
const at = (u, v) => [width / 2 + (u - cx) * scale, height / 2 - (v - cy) * scale];
const model = (x, y) => [cx + (x - width / 2) / scale, cy - (y - height / 2) / scale];
const held = (id, on) => $(id).setAttribute('aria-pressed', String(on));

// Validate the decoded plane before making it available for drawing or picking.
// Consecutive station changes never display the result of a stale request.
const loaders = new Map();
window.readPlane = (i, data) => loaders.get(i)?.resolve(data);
function packet(i) {
  if (loaders.has(i)) return loaders.get(i).promise;
  let resolve, reject;
  const promise = new Promise((yes, no) => {
    resolve = yes;
    reject = no;
  });
  loaders.set(i, { promise, resolve });
  const tag = make('script');
  tag.src = 'Sections/' + i + '.js';
  const done = () => {
    reject(Error('Missing plane ' + i));
    loaders.delete(i);
    tag.remove();
  };
  tag.onload = done;
  tag.onerror = done;
  document.head.append(tag);
  return promise;
}
async function unpack(i) {
  const bytes = Uint8Array.from(atob(await packet(i)), (x) => x.charCodeAt(0));
  const input = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  const data = await new Response(input).arrayBuffer();
  const hex = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', data)), (x) =>
    x.toString(16).padStart(2, '0')
  ).join('');
  if (hex !== cuts[i].digest || data.byteLength !== cuts[i].count * 36)
    throw Error('Section integrity check failed');
  return new DataView(data);
}

function bounds(series) {
  let l = Infinity,
    b = Infinity,
    r = -Infinity,
    t = -Infinity;
  for (const { box } of series) {
    l = Math.min(l, box[0]);
    b = Math.min(b, box[1]);
    r = Math.max(r, box[2]);
    t = Math.max(t, box[3]);
  }
  return Number.isFinite(l) ? [l, b, r, t] : null;
}

function decode(data, cut) {
  return Object.entries(cut.traces).map(([name, spans]) => {
    const path = new Path2D();
    let l = Infinity,
      b = Infinity,
      r = -Infinity,
      t = -Infinity;
    for (const [, start, count] of spans) {
      for (let k = start; k < start + count; k++) {
        const pos = k * 36;
        const a = data.getFloat64(pos, true),
          v = data.getFloat64(pos + 8, true);
        const c = data.getFloat64(pos + 16, true),
          w = data.getFloat64(pos + 24, true);
        path.moveTo(a, v);
        path.lineTo(c, w);
        l = Math.min(l, a, c);
        b = Math.min(b, v, w);
        r = Math.max(r, a, c);
        t = Math.max(t, v, w);
      }
    }
    const part = components.get(name);
    return { key: name, part, path, box: [l, b, r, t], spans, system: system(part) };
  });
}

function visible() {
  return curves.filter((c) => {
    if (c.key === key) return true;
    if (only || c.part.optional || hidden.has(c.system)) return false;
    return !(key.startsWith('wiper.service.') && c.key.startsWith('wiper.manual.'));
  });
}
function fit(box) {
  if (!box) return;
  const [l, b, r, t] = box;
  fitScale = Math.min((width - 38) / Math.max(3, r - l), (height - 105) / Math.max(3, t - b)) * 0.95;
  scale = fitScale;
  cx = (l + r) / 2;
  cy = (b + t) / 2 - 7 / scale;
  invalidate();
}

function fitView() {
  const local = cuts[index]?.axis;
  const filter = visible();
  if (only && key) fit(bounds(filter));
  else if (focus) fit(focus);
  else if (local === 'L' || local === 'R') {
    const station = cuts[index].distance;
    if (station === 2) fit([-120, -126, -10, -25]);
    else if (station === 153) fit([-140, -68, -30, 23]);
    else fit([-150, -165, 130, 165]);
  }
  else fit(bounds(filter));
}
function invalidate() {
  if (!frame) frame = requestAnimationFrame(draw);
}
function spacing() {
  const n = 80 / (scale * ratio());
  const factor = 10 ** Math.floor(Math.log10(n));
  const round = [1, 2, 5, 10].find((v) => v * factor >= n);
  return (round || 10) * factor * ratio();
}
function grid() {
  const step = spacing();
  const [l, t] = model(0, 0),
    [r, b] = model(width, height);
  ctx.fillStyle = dark;
  ctx.fillRect(0, 0, width, height);
  ctx.lineWidth = 1;
  for (const thick of [false, true]) {
    ctx.beginPath();
    ctx.strokeStyle = thick ? '#243239' : '#19272e';
    for (const side of [0, 1]) {
      const s = thick ? step : step / 4;
      const start = Math.ceil((side ? b : l) / s);
      const stop = Math.floor((side ? t : r) / s);
      for (let j = start; j <= stop; j++) {
        const p = Math.round(at(j * s, j * s)[side]) + 0.5;
        if (side) {
          ctx.moveTo(0, p);
          ctx.lineTo(width, p);
        } else {
          ctx.moveTo(p, 0);
          ctx.lineTo(p, height);
        }
      }
    }
    ctx.stroke();
  }
  const amount = step / ratio();
  $('scale').style.setProperty('--length', step * scale + 'px');
  $('scale').textContent = Number(amount.toPrecision(4)) + ' ' + unit();
}
function crosshair(p, color) {
  ctx.strokeStyle = color;
  ctx.lineWidth = 1.4;
  ctx.beginPath();
  ctx.arc(p[0], p[1], 5, 0, Math.PI * 2);
  ctx.moveTo(p[0] - 8, p[1]);
  ctx.lineTo(p[0] + 8, p[1]);
  ctx.moveTo(p[0], p[1] - 8);
  ctx.lineTo(p[0], p[1] + 8);
  ctx.stroke();
}
function draw() {
  frame = 0;
  const d = devicePixelRatio || 1;
  ctx.setTransform(d, 0, 0, d, 0, 0);
  grid();
  const highlighted = (c) => c.key === key || picks.some((p) => p.part === c.key);
  const paths = visible().sort((a, b) => Number(highlighted(a)) - Number(highlighted(b)));
  ctx.save();
  ctx.translate(width / 2 - cx * scale, height / 2 + cy * scale);
  ctx.scale(scale, -scale);
  for (const c of paths) {
    const hit = highlighted(c);
    ctx.globalAlpha = (!key && !picks.length) || hit ? 1 : 0.4;
    ctx.strokeStyle = hit ? cream : schemes[c.system][1];
    ctx.lineWidth = (hit ? 2.1 : 1.22) / scale;
    ctx.stroke(c.path);
  }
  ctx.restore();
  if (picks.length === 2) {
    ctx.strokeStyle = cream;
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(...at(...picks[0].point));
    const [ax, ay] = at(...picks[0].point),
      [bx, by] = at(...picks[1].point);
    ctx.lineTo(bx, by);
    ctx.stroke();
    const text = withUnit(distance(), 2);
    ctx.font = 'bold 13px Consolas, monospace';
    const size = ctx.measureText(text).width + 18;
    const left = Math.max(
      4,
      Math.min(width - size - 4, (ax + bx - size) / 2 + (Math.abs(ax - bx) < 30 ? 74 : 0))
    );
    const top = Math.max(6, Math.min(height - 40, (ay + by) / 2 - 36));
    ctx.fillStyle = cream;
    ctx.fillRect(left, top, size, 24);
    ctx.fillStyle = dark;
    ctx.fillText(text, left + 9, top + 16);
  }
  for (const pick of picks) crosshair(at(...pick.point), cream);
  if (hover) crosshair(at(...hover.point), accent);
}

function zoom(k, x = width / 2, y = height / 2) {
  const [a, b] = model(x, y);
  scale = Math.min(Math.max(1250, fitScale * 18), Math.max(fitScale * 0.21, scale * k));
  const [u, v] = model(x, y);
  cx += a - u;
  cy += b - v;
  hover = null;
  $('hint').hidden = true;
  invalidate();
}
function xyz(point) {
  const cut = cuts[index];
  return cut.origin.map((x, i) => x + point[0] * cut.right[i] + point[1] * cut.up[i]);
}
function coords(point) {
  return (
    xyz(point)
      .map((v, i) => 'XYZ'[i] + ' ' + number(v, 1))
      .join('  ') +
    ' ' +
    unit()
  );
}

function onLine(c, row, k, f) {
  const [finish, corners] = rows[row],
    pos = k * 36;
  const point = [0, 8].map((j) => {
    const a = raw.getFloat64(pos + j, true);
    return a + (raw.getFloat64(pos + j + 16, true) - a) * f;
  });
  const triangle = raw.getUint32(pos + 32, true);
  return {
    part: c.key,
    optional: c.part.optional,
    evidence: c.part.status,
    finish,
    row,
    polygon: Math.floor(triangle / (corners - 2)),
    half: corners === 4 ? triangle % 2 : 0,
    point,
    vehicleMM: xyz(point),
    segment: k,
    fraction: f,
  };
}
function examplePoint([k, f]) {
  for (const c of curves) {
    const span = c.spans.find(([, first, count]) => k >= first && k < first + count);
    if (span) return identify(onLine(c, span[0], k, f), visible());
  }
  throw Error('Unmatched reference');
}
function closest(c, u, v, best) {
  let hit = null;
  const [l, b, r, t] = c.box;
  if (Math.max(0, l - u, u - r) ** 2 + Math.max(0, b - v, v - t) ** 2 > best) return null;
  for (const [row, start, count] of c.spans) {
    for (let k = start; k < start + count; k++) {
      const pos = k * 36;
      const a = raw.getFloat64(pos, true),
        d = raw.getFloat64(pos + 8, true);
      const h = raw.getFloat64(pos + 16, true) - a,
        j = raw.getFloat64(pos + 24, true) - d;
      const length = h * h + j * j;
      if (!length) continue;
      const f = Math.max(0, Math.min(1, ((u - a) * h + (v - d) * j) / length));
      const s = a + f * h,
        q = d + f * j;
      const distance = (s - u) ** 2 + (q - v) ** 2;
      if (distance > best) continue;
      best = distance;
      hit = { row, k, f, distance };
    }
  }
  return hit;
}
// Floating-point noise at a common face can make a rotor win a pick intended
// for the hub. Report all coincident visible parts without moving either mesh.
function identify(point, view, preferred = '') {
  const hits = new Map([[point.part, point]]);
  for (const c of view) {
    if (c.key === point.part) continue;
    const hit = closest(c, ...point.point, 1e-16); // squared millimetres
    if (hit) hits.set(c.key, onLine(c, hit.row, hit.k, hit.f));
  }
  const chosen = hits.get(preferred) || point;
  hits.delete(chosen.part);
  return { ...chosen, coincidentParts: [...hits.keys()], coincidentSources: [...hits.values()] };
}
function nearest(x, y, radius = 11) {
  const [u, v] = model(x, y);
  const view = visible();
  let best = (radius / scale) ** 2,
    answer = null;
  for (const c of view) {
    const hit = closest(c, u, v, best);
    if (!hit || (hit.distance === best && answer && c.key !== key)) continue;
    best = hit.distance;
    answer = onLine(c, hit.row, hit.k, hit.f);
  }
  const preferred = key || (picks.length === 1 ? picks[0].part : '');
  return answer && identify(answer, view, preferred);
}
function shared(p) {
  const others = p.coincidentParts.map((k) => components.get(k).name);
  return others.length ? ' · Also on ' + others.join(', ') : '';
}

function rulerReadout() {
  const pair = picks.length === 2;
  $('measure').hidden = !ruler;
  $('picked').hidden = ruler;
  if (!pair) $('sample').value = '';
  const sample = study.examples[$('sample').value];
  $('note').textContent =
    sample?.note || 'Snap to visible geometry. All readings use installed model coordinates.';
  held('ruler', ruler);
  diagram.classList.toggle('measuring', ruler);
  $('anchors').replaceChildren(
    ...picks.map((p, i) =>
      make('p', 'AB'[i] + ' · ' + components.get(p.part).name + ' · ' + coords(p.point) + shared(p))
    )
  );
  $('value').textContent = pair
    ? withUnit(distance(), 2)
    : picks.length
      ? 'Pick the other edge'
      : 'Pick an edge to start';
  $('undo').disabled = !picks.length;
  $('save').disabled = !pair;
}
function distance() {
  return Math.hypot(...picks[0].vehicleMM.map((x, i) => x - picks[1].vehicleMM[i]));
}
function measuring(mode) {
  ruler = mode;
  picks = [];
  rulerReadout();
  invalidate();
}
function save() {
  if (picks.length !== 2) return;
  const { axis, distance: offset, title, origin, right, up, digest } = cuts[index];
  const record = {
    application: '1997 US Pontiac Grand Prix GTP sedan',
    status: 'Estimated model geometry. Physical fit unverified.',
    revision: study.revision,
    tableSha256: study.tableSha256,
    coordinates: 'Native installed millimetres, front axle origin, X left, Y aft, Z up',
    method: 'Two snapped points in one section. Row, polygon and first-diagonal half are zero-based.',
    plane: { axis, offset, title, origin, right, up, digest },
    example: study.examples[$('sample').value]?.label,
    note: $('note').textContent,
    section: index + 1,
    view: {
      selected: key || null,
      isolated: only,
      visibleParts: visible().map((c) => c.key),
    },
    points: picks,
    distanceMM: distance(),
  };
  const blob = new Blob([JSON.stringify(record, null, 2) + '\n'], { type: 'application/json' });
  const link = make('a');
  link.href = URL.createObjectURL(blob);
  link.download = 'GTP-1997-section-' + (index + 1) + '-mm.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

function shape(type, attrs) {
  const el = document.createElementNS('http://www.w3.org/2000/svg', type);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
  $('profile').append(el);
}
function locate() {
  const { axis, distance } = cuts[index],
    hot = '#bd3920';
  $('profile').replaceChildren();
  const body = drawing.map((r) => 'M' + r.map(([y, z]) => y + ',' + (1450 - z)).join('L') + 'Z').join(' ');
  shape('path', { d: body, fill: '#d2d7cf', stroke: '#4e605c', 'fill-rule': 'evenodd', 'stroke-width': 22 });
  for (const x of [camera.front, camera.rear]) {
    for (const [r, fill] of [
      [329, '#354442'],
      [211, '#f0efe8'],
      [159, '#afbab6'],
      [50, '#44514f'],
    ])
      shape('circle', { cx: x, cy: 1450 - camera.radius, r, fill });
  }
  if (axis === 'X') {
    // Lateral positions are measured along the front track, not the side profile.
    shape('path', { d: 'M1410 1500H3570', fill: 'none', stroke: '#758784', 'stroke-width': 20 });
    const x = 2490 + distance;
    shape('path', { d: 'M' + x + ' 1320l-90 100h180Z', fill: hot });
    shape('circle', { cx: x, cy: 1500, r: 52, fill: hot });
  } else if (axis === 'Y' || axis === 'Z') {
    const y = 1450 - (distance + camera.radius),
      x = distance + camera.front;
    shape('path', {
      d: axis === 'Y' ? 'M' + x + ' 0V1520' : 'M-100 ' + y + 'H5140',
      stroke: hot,
      'stroke-width': 34,
    });
  } else
    shape('circle', {
      cx: camera.front + distance,
      cy: 1450 - camera.radius - (distance === 2 ? -91 : distance === 153 ? -6 : 0),
      r: distance === 0 ? 378 : 112,
      stroke: hot,
      fill: 'none',
      'stroke-width': 48,
    });
  $('track').replaceChildren();
  for (const [i, c] of cuts.entries()) {
    if (c.axis !== axis) continue;
    const btn = make('button');
    btn.title = c.title + ' · ' + withUnit(c.distance);
    btn.setAttribute('aria-label', btn.title);
    btn.setAttribute('aria-pressed', String(i === index));
    btn.onclick = () => go(i);
    $('track').append(btn);
  }
}

function detail() {
  const part = components.get(key);
  $('part').value = key;
  $('solo').disabled = $('focus').disabled = !part;
  held('solo', only);
  $('group').textContent = part ? (part.optional ? 'Optional · ' : '') + part.layer : 'Assembled model';
  $('item').textContent = part?.name || '1997 GTP sedan';
  $('scope').textContent =
    part?.status || 'Select a line to identify a component. The ruler snaps to visible section lines.';
  const span = part?.span || study.extents;
  $('size').replaceChildren(
    ...span.map((v, i) => {
      const cell = make('span');
      cell.append(
        make('small', ['Width', 'Length', 'Height'][i] + ' · ' + unit()),
        document.createTextNode(number(v))
      );
      return cell;
    })
  );
  $('limits').textContent = part
    ? 'Full part · ' + whole(part.vertices) + ' vertices · ' + whole(part.triangles) + ' triangles'
    : whole(study.visible) + ' parts assembled · ' + whole(parts.length - study.visible) + ' optional';
  const list = visible();
  const zone = cuts[index];
  $('summary').textContent =
    whole(list.length) +
    ' visible in this cut · ' +
    whole(Object.keys(zone.traces).length) +
    ' intersected · ' +
    whole(cuts.length) +
    ' available cuts · ' +
    whole(study.native.vertices) +
    ' native vertices across all options';
  $('legend').replaceChildren();
  for (const [i, [name, color]] of schemes.entries()) {
    if (!curves.some((c) => c.system === i && (!c.part.optional || c.key === key))) continue;
    const btn = make('button', name);
    btn.setAttribute('aria-pressed', String(!hidden.has(i)));
    btn.style.setProperty('--color', color);
    btn.disabled = only || i === 7;
    btn.onclick = () => {
      if (hidden.has(i)) hidden.delete(i);
      else {
        hidden.add(i);
        if (part && system(part) === i) key = '';
      }
      picks = [];
      rulerReadout();
      detail();
      invalidate();
    };
    $('legend').append(btn);
  }
}
function headings() {
  const c = cuts[index];
  $('title').textContent = c.title;
  $('axis').textContent =
    axes[c.axis] +
    '  /  ' +
    (c.axis === 'L' || c.axis === 'R'
      ? c.distance === 0
        ? 'Pilot axis'
        : withUnit(c.distance, 1) + ' aft'
      : c.axis + ' ' + withUnit(c.distance, 2));
  $('bearing').textContent = labels[c.axis];
  $('station').replaceChildren();
  for (const [axis, name] of Object.entries(axes)) {
    const group = make('optgroup');
    group.label = name;
    cuts.forEach((p, i) => {
      if (p.axis !== axis) return;
      const option = make('option', i + 1 + ' · ' + p.title);
      option.value = String(i);
      group.append(option);
    });
    $('station').append(group);
  }
  $('station').value = String(index);
  [...$('presets').children].forEach((btn, i) => {
    const [, code, value] = presets[i];
    btn.setAttribute('aria-pressed', String(c.axis === code && c.distance === value));
  });
  locate();
  detail();
  rulerReadout();
}

async function go(i, selection = '', box = null, fitSelection = false, example = null) {
  if (i < 0 || i >= cuts.length) throw Error('Unknown section');
  const id = ++request;
  const cached = i === index ? raw : null;
  index = i;
  const cut = cuts[index];
  raw = null;
  curves = [];
  drag = null;
  hover = null;
  only = false;
  hidden.clear();
  key = selection;
  focus = box;
  $('hint').hidden = true;
  measuring(false);
  headings();
  $('message').textContent = 'Checking section…';
  $('message').hidden = false;
  try {
    const result = cached || (await unpack(i));
    if (id !== request) return;
    const paths = decode(result, cut);
    raw = result;
    curves = paths;
    detail();
    fitView();
    if (fitSelection) fit(bounds(curves.filter((c) => c.key === key)));
    if (example) {
      ruler = true;
      picks = example.points.map(examplePoint);
      if (Math.abs(distance() - example.lengthMM) > 1e-7) throw Error('Reading does not match this plane');
      $('sample').value = String(study.examples.indexOf(example));
      rulerReadout();
      invalidate();
    }
    $('message').hidden = true;
  } catch (e) {
    if (id !== request) return;
    // Never leave old geometry or an exportable measurement under the new heading.
    raw = null;
    curves = [];
    key = '';
    hover = null;
    measuring(false);
    detail();
    $('message').hidden = false;
    $('message').textContent =
      'Cannot verify this section. Restore the matching Sections folder and press Reset.';
    console.error(e);
  }
}
function named(code, station, selection = '', box = null) {
  const i = cuts.findIndex((c) => c.axis === code && c.distance === station);
  return go(i, selection, box);
}

function choose(name, fromDrawing = false) {
  if (!name) {
    go(index);
    return;
  }
  let destination = index;
  if (index < 0 || !Object.hasOwn(cuts[index].traces, name)) {
    // Prefer a central cut with many samples over a grazing silhouette.
    let best = -1;
    for (const [j, c] of cuts.entries()) {
      const weight = c.traces[name]?.reduce((a, r) => a + r[2], 0) || 0;
      if (weight > best) {
        best = weight;
        destination = j;
      }
    }
  }
  if (!raw || destination !== index) return go(destination, name, null, true);
  key = name;
  hidden.delete(system(components.get(key)));
  picks = [];
  hover = null;
  $('hint').hidden = true;
  detail();
  rulerReadout();
  if (!fromDrawing) fit(bounds(curves.filter((c) => c.key === key)));
  invalidate();
}
function hint(point, event) {
  const node = $('hint');
  node.hidden = !point;
  if (!point) return;
  node.textContent = components.get(point.part).name + ' · ' + point.finish + shared(point);
  node.style.left = Math.max(4, Math.min(width - node.offsetWidth - 6, event.offsetX + 14)) + 'px';
  node.style.top = Math.max(3, event.offsetY - node.offsetHeight - 18) + 'px';
}
let drag = null;
diagram.addEventListener('pointerdown', (e) => {
  if (e.button !== 0 || !raw || drag) return;
  diagram.setPointerCapture(e.pointerId);
  drag = { id: e.pointerId, x: e.clientX, y: e.clientY, cx, cy, moved: false };
  hint(null);
});
diagram.addEventListener('pointermove', (e) => {
  if (!raw) return;
  if (drag) {
    if (e.pointerId !== drag.id) return;
    const dx = e.clientX - drag.x,
      dy = e.clientY - drag.y;
    if (Math.hypot(dx, dy) > 3) drag.moved = true;
    if (drag.moved) {
      cx = drag.cx - dx / scale;
      cy = drag.cy + dy / scale;
      hover = null;
    }
  } else {
    hover = nearest(e.offsetX, e.offsetY);
    hint(hover, e);
  }
  $('position').textContent = coords(hover?.point || model(e.offsetX, e.offsetY));
  invalidate();
});
diagram.addEventListener('pointerleave', () => {
  hover = null;
  hint(null);
  $('position').textContent = 'Drag to pan · Scroll to zoom';
  invalidate();
});
diagram.addEventListener('pointerup', (e) => {
  if (!drag || e.pointerId !== drag.id) return;
  const { moved } = drag;
  drag = null;
  if (moved) return;
  const p = nearest(e.offsetX, e.offsetY, e.pointerType === 'touch' ? 20 : 11);
  if (!p) return;
  if (ruler) {
    if (picks.length >= 2) picks = [];
    picks.push(p);
    rulerReadout();
    invalidate();
  } else choose(p.part, true);
});
diagram.addEventListener('lostpointercapture', () => {
  drag = null;
});
diagram.addEventListener(
  'wheel',
  (e) => {
    e.preventDefault();
    zoom(
      Math.exp(-Math.max(-350, Math.min(350, e.deltaY * (e.deltaMode ? 16 : 1))) * 0.0016),
      e.offsetX,
      e.offsetY
    );
  },
  { passive: false }
);
diagram.addEventListener('keydown', (e) => {
  const action = {
    '+': () => zoom(1.5),
    '=': () => zoom(1.5),
    '-': () => zoom(1 / 1.5),
    f: fitView,
    m: () => measuring(!ruler),
    escape: () => measuring(false),
    arrowleft: () => {
      cx -= 44 / scale;
    },
    arrowright: () => {
      cx += 44 / scale;
    },
    arrowup: () => {
      cy += 44 / scale;
    },
    arrowdown: () => {
      cy -= 44 / scale;
    },
  }[e.key.toLowerCase()];
  if (action) {
    e.preventDefault();
    action();
    invalidate();
  }
});

function switchUnits(useInches) {
  inches = useInches;
  held('metric', !inches);
  held('imperial', inches);
  headings();
  invalidate();
}
function resize() {
  const pending = width === 1;
  const d = devicePixelRatio || 1;
  const before = width,
    oldHeight = height;
  width = Math.max(1, diagram.clientWidth);
  height = Math.max(1, diagram.clientHeight);
  diagram.width = Math.ceil(width * d);
  diagram.height = Math.ceil(height * d);
  if ((pending || before !== width || height !== oldHeight) && curves.length) fitView();
  invalidate();
}
$('previous').onclick = () => go((index + cuts.length - 1) % cuts.length);
$('next').onclick = () => go((index + 1) % cuts.length);
$('metric').onclick = () => switchUnits(false);
$('imperial').onclick = () => switchUnits(true);
$('fit').onclick = fitView;
$('redo').onclick = () => go(index);
$('ruler').onclick = () => measuring(!ruler);
$('save').onclick = save;
$('undo').onclick = () => measuring(true);
$('more').onclick = () => zoom(1.6);
$('less').onclick = () => zoom(1 / 1.6);

$('station').onchange = (e) => go(Number(e.target.value));
$('part').onchange = (e) => {
  measuring(false);
  choose(e.target.value);
};
for (const [i, sample] of study.examples.entries()) {
  const opt = make('option', sample.label);
  opt.value = String(i);
  $('sample').append(opt);
}
$('sample').onchange = (e) => {
  const sample = study.examples[e.target.value];
  if (!sample) {
    measuring(false);
    return;
  }
  go(sample.cut, '', sample.box, false, sample);
};
$('focus').onclick = () => fit(bounds(curves.filter((c) => c.key === key)));
$('solo').onclick = () => {
  only = !only;
  focus = null;
  measuring(false);
  detail();
  fitView();
};
$('clear').onclick = () => go(index);
function jump(axis, station, name = '', box = null) {
  named(axis, station, name, box);
  $('paper').scrollIntoView({ block: 'center' });
}
$('left').onclick = () => jump('L', 0);
$('right').onclick = () => jump('R', 0);
$('glass').onclick = () => jump('Y', 1040, 'windshield', [-797, 536, 797, 1096]);
$('lip').onclick = () => jump('X', -267.645, 'power.shaftSealL67', [-36, -55, 36, 13]);
for (const [label, code, station] of presets) {
  const btn = make('button', label);
  btn.onclick = () => named(code, station);
  $('presets').append(btn);
}
for (const layer of study.layers) {
  const group = make('optgroup');
  group.label = layer;
  for (const p of parts.filter((p) => p.layer === layer).sort((a, b) => a.name.localeCompare(b.name))) {
    const opt = make('option', p.name + (components.get(p.key).optional ? ' · optional' : ''));
    opt.value = p.key;
    group.append(opt);
  }
  $('part').append(group);
}
const all = make('option', 'Assembled car');
all.value = '';
$('part').prepend(all);

function row(body, values) {
  const tr = make('tr');
  for (const v of values) tr.append(make('td', v));
  body.append(tr);
}
for (const [field, label] of [
  ['borders', 'seal'],
  ['outlines', 'outline'],
]) {
  for (const info of study.profile[field]) {
    const px = (v) => v.toFixed(2) + ' px';
    row($('photo').tBodies[0], [
      (info.pane === 'windshield' ? 'Front ' : 'Rear ') + label,
      info.rows.length,
      px(info.meanAbsolute),
      px(info.maxAbsolute),
    ]);
  }
}
const setup = study.alignment;
row($('setup'), ['Front camber', setup.camberDeg[0].toFixed(2) + '°']);
row($('setup'), ['Total toe in', setup.totalToeDeg[0].toFixed(2) + '°']);
row($('setup'), ['Caster', setup.frontCasterDeg.toFixed(2) + '°']);
row($('setup'), ['Wheel bolt pattern', '5 × 115 mm']);
$('revision').textContent = 'REVision  /  1997 GTP  /  ' + study.revision.slice(0, 12);
resize();
new ResizeObserver(resize).observe($('paper'));
// Review links use one-based numbers, matching the visible section selector.
function openStudy() {
  const link = new URLSearchParams(location.hash.slice(1));
  const reading = Number(link.get('reading'));
  const section = Number(link.get('section'));
  const part = link.get('part');
  const example = Number.isInteger(reading) && study.examples[reading - 1];
  if (example) return go(example.cut, '', example.box, false, example);
  if (Number.isInteger(section) && cuts[section - 1]) return go(section - 1);
  if (components.has(part)) return choose(part);
  return named('X', 0);
}
window.addEventListener('hashchange', openStudy);
openStudy();
