/** Exact model datums from the same inspection planes as the STEP. */
import { Vector3 } from 'three';
import { pickTargets } from './targets.js';

const presets = [
  ['Bore pitch', 'deck1', 'deck3'],
  ['Deck height', 'origin', 'deck1'],
  ['Crank to cam', 'origin', 'cam'],
  ['Crank to pan rail', 'origin', 'rail'],
  ['Block length', 'front', 'rear'],
  ['Housing depth', 'rear', 'gear'],
  ['Housing dowels', 'dowel1', 'dowel2'],
  ['Lower pan ears', 'ear1', 'ear2'],
  ['Mount hole pitch', 'LHfrontupper', 'LHrearupper'],
  ['Mount hole rows', 'LHfrontlower', 'LHfrontupper'],
  ['Mount sleeve span', 'LHeye', 'RHeye'],
  ['Oil pan bolt rows', 'rail1', 'rail5'],
  ['Oil transfer spacing', 'transfer1', 'transfer2'],
  ['Front cover holes', 'rail11', 'rail12'],
  ['Rear cover holes', 'rail13', 'rail14'],
  ['Gearbox locating holes', 'pilot1', 'pilot2'],
];

export function difference(a, b) {
  const delta = b.positionMM.map((v, i) => v - a.positionMM[i]);
  return {
    delta,
    length: Math.hypot(...delta),
    precision: [a, b].some((p) => p.status === 'estimated') ? 1 : 2,
  };
}

export function coordinates(points) {
  const rows = [
    [
      'LS1 study',
      'Group',
      'Point',
      'Status',
      'X mm',
      'Y mm',
      'Z mm',
      'Axis X',
      'Axis Y',
      'Axis Z',
      'Record',
      'Scope',
    ],
  ];
  for (const p of points) {
    rows.push([
      p.id,
      p.group,
      p.title,
      p.status,
      ...p.positionMM,
      ...p.axis,
      p.record,
      'Estimated assembly. Low confidence. Stock and swap fit unverified.',
    ]);
  }
  const cell = (x) =>
    typeof x === 'number' ? String(Number(x.toFixed(8))) : '"' + x.replaceAll('"', '""') + '"';
  return rows.map((r) => r.map(cell).join(',')).join('\r\n') + '\r\n';
}

function markerLayer(svg) {
  const append = (tag, attr, label = '') => {
    const node = document.createElementNS(svg.namespaceURI, tag);
    for (const [name, value] of Object.entries(attr)) node.setAttribute(name, value);
    node.textContent = label;
    svg.append(node);
    return node;
  };
  const guide = append('line', { stroke: '#10151a', 'stroke-width': 4 });
  const line = append('line', { stroke: '#f4f5f7', 'stroke-width': 1.6, 'stroke-dasharray': '6 3' });
  const marks = ['A', 'B'].map((label, i) => {
    const color = i ? '#ff9f73' : '#8ae8d8';
    const tail = append('line', { stroke: color, 'stroke-width': 1.5 });
    const dot = append('circle', { r: 4, stroke: '#14161a', 'stroke-width': 1.5, fill: color });
    const back = append('circle', { r: 11, stroke: '#16191e', 'stroke-width': 1.3, fill: color });
    const text = append(
      'text',
      { 'text-anchor': 'middle', 'font-size': 12, 'font-weight': 700, fill: '#16191e' },
      label
    );
    return { tail, dot, back, text };
  });
  const move = (node, x, y, prefix = '', suffix = '') => {
    node.setAttribute(prefix + 'x' + suffix, x);
    node.setAttribute(prefix + 'y' + suffix, y);
  };
  return (pair, camera, targets) => {
    const w = svg.clientWidth,
      h = svg.clientHeight;
    const screen = ({ positionMM: [x, y, z] }) => {
      const p = new Vector3(x / 1000, z / 1000, -y / 1000).project(camera);
      return [
        ((1 + p.x) * w) / 2,
        ((1 - p.y) * h) / 2,
        Math.max(Math.abs(p.x), Math.abs(p.y), Math.abs(p.z)) <= 1,
      ];
    };
    targets.draw(screen, pair);
    pair.forEach((point, i) => {
      const [u, v] = screen(point);
      const { tail, dot, back, text } = marks[i];
      const tx = u + (i ? 19 : -19),
        ty = v + (i ? 19 : -19);
      move(guide, u, v, '', i + 1);
      move(line, u, v, '', i + 1);
      move(tail, u, v, '', 1);
      move(tail, tx, ty, '', 2);
      move(dot, u, v, 'c');
      move(back, tx, ty, 'c');
      move(text, tx, ty + 4);
    });
  };
}

export function makeGauge(points, save, draw) {
  const $ = (id) => document.getElementById(id);
  const byId = new Map(points.map((p) => [p.id, p]));
  const controls = [$('from'), $('to')];
  const pair = () => controls.map((el) => byId.get(el.value));
  const plot = markerLayer($('markers'));
  const targets = pickTargets(
    points,
    (index, id) => {
      controls[index].value = id;
      controls[index].onchange();
    },
    draw
  );

  function refresh() {
    const [a, b] = pair();
    const { delta, length, precision } = difference(a, b);
    const fmt = (n) => Number(n.toFixed(precision)).toFixed(precision);
    for (const name of ['from', 'to']) {
      const { status } = byId.get($(name).value);
      $(name + 'Status').textContent = status;
      $(name + 'Status').className = status;
    }
    $('distance').textContent = fmt(length) + ' mm';
    $('coords').replaceChildren();
    ['X', 'Y', 'Z'].forEach((axis, i) => {
      const r = $('coords').insertRow();
      const th = document.createElement('th');
      th.scope = 'row';
      th.textContent = axis;
      r.append(th);
      for (const v of [a.positionMM[i], b.positionMM[i], delta[i]]) r.insertCell().textContent = fmt(v);
    });
    draw();
  }
  function setPreset(index) {
    const [, from, to] = presets[index];
    $('from').value = from;
    $('to').value = to;
    $('preset').value = String(index);
    refresh();
  }

  for (const control of controls) {
    const groups = new Map();
    for (const p of points) {
      if (!groups.has(p.group)) {
        const opt = document.createElement('optgroup');
        opt.label = p.group;
        groups.set(p.group, opt);
        control.append(opt);
      }
      groups.get(p.group).append(new Option(p.title, p.id));
    }
    control.onchange = () => {
      $('preset').value = '';
      refresh();
    };
  }
  const custom = new Option('Custom points', '');
  custom.disabled = true;
  $('preset').append(custom);
  presets.forEach(([name], i) => $('preset').append(new Option(name, String(i))));
  $('preset').onchange = () => setPreset(Number($('preset').value));
  $('coordinates').onclick = () =>
    save(
      'LS1-study-points.csv',
      new Blob(['\uFEFF', coordinates(points)], { type: 'text/csv;charset=utf-8' })
    );
  setPreset(0);
  return {
    reset() {
      targets.reset();
      setPreset(0);
    },
    project(camera) {
      plot(pair(), camera, targets);
    },
    visible: targets.visible,
    record: () => pair()[1].record,
  };
}
