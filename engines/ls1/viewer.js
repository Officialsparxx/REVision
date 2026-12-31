import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { drawing } from './drawing.js';
import { makeGauge } from './gauge.js';
import { directions, displayPart, frame } from './viewspace.js';

const $ = (id) => document.getElementById(id);
const ui = JSON.parse($('data').textContent);
$('data').remove();
const records = ui.refs;
const keys = Object.keys(ui.geometry);
const groups = {
  all: { label: 'Full assembly', groups: [], ref: 'core' },
  casting: { label: 'Block & liners', groups: ['block', 'liners'], ref: 'block' },
  caps: { label: 'Main caps', groups: ['caps'], ref: 'block' },
  bell: { label: 'Bellhousing', groups: ['housing'], ref: 'housing' },
  mounts: { label: 'Engine mounts', groups: ['lh', 'rh'], ref: 'mount' },
  sump: { label: 'Oil pan', groups: ['pan', 'baffle', 'union'], ref: 'sump' },
};
const refNames = {
  core: 'Core geometry',
  block: 'Block casting',
  housing: 'T56 housing',
  mount: 'Engine mounts',
  sump: 'Oil pan',
};
const state = {
  mode: 'studio',
  focus: 'all',
  record: 'core',
  sheet: 0,
  zoom: 1,
  hidden: new Set(),
  spread: 0,
};
const groupOf = (key) => Object.keys(groups).find((k) => groups[k].groups.includes(ui.geometry[key].group));
const groupKeys = (group) => (group === 'all' ? keys : keys.filter((k) => groupOf(k) === group));
const selection = () => (groups[state.focus] ? groupKeys(state.focus) : [state.focus]);
const selectedGroup = () => (groups[state.focus] ? state.focus : groupOf(state.focus));
const engine = { meshes: new Map(), ready: false };
const sceneVisible = () => state.mode === 'studio' || state.mode === 'measure';
const stage = document.querySelector('.stage');
const aside = document.querySelector('aside');
const number = (n) => n.toLocaleString('en-US');
const length = (n) => n.toFixed(1);
const element = (tag, text, cls = '') => {
  const el = document.createElement(tag);
  el.textContent = text;
  if (cls) el.className = cls;
  return el;
};

function dimensions(list) {
  $('dims').replaceChildren(
    ...Object.entries(list).flatMap(([label, value]) => [element('dt', label), element('dd', value)])
  );
}

function labelControl(parent, label, suffix, pressed, handle) {
  const button = element('button', '');
  button.append(element('span', label), element('small', suffix));
  button.setAttribute('aria-pressed', String(pressed));
  button.onclick = handle;
  parent.append(button);
  return button;
}

function metrics() {
  const mode = state.mode;
  if (mode === 'studio') {
    const rows = selection().map((k) => ui.geometry[k]);
    const min = [0, 1, 2].map((i) => Math.min(...rows.map((r) => r.box[i])));
    const extents = min.map((v, i) => Math.max(...rows.map((r) => r.box[i + 3])) - v);
    $('selected').textContent = groups[state.focus]?.label ?? rows[0].name;
    $('metricTitle').textContent = 'Model envelope · mm';
    dimensions({
      'Length · Y': length(extents[1]),
      'Width · X': length(extents[0]),
      'Height · Z': length(extents[2]),
    });
    $('note').textContent =
      'Bounds of this selection in the assembled engine frame. Dimensions include estimated surfaces.';
  } else if (mode === 'cuts') {
    const cut = ui.sections[state.sheet];
    $('metricTitle').textContent = 'Planar cut · mm';
    $('selected').textContent = cut.title;
    dimensions({
      'Solids cut': Object.keys(cut.pieces).length,
      'Cut area': number(Math.round(cut.totalMM2)) + ' mm²',
      'Trace setting': cut.chordMM + ' mm',
    });
    $('note').textContent = cut.note + ' Each color identifies a group. The CAD downloads remain whole.';
  } else {
    const record = records[state.record];
    $('metricTitle').textContent = 'Reference application';
    $('selected').textContent = refNames[state.record];
    dimensions({
      'Year and market': '2002 · US',
      Engine: 'LS1 · VIN G',
      Gearbox: 'T56 · MM6',
      References: record.evidence.length,
    });
    $('note').textContent = record.limitations;
  }
}

function tree() {
  const parent = $('tree');
  parent.replaceChildren();
  if (state.mode === 'measure') return;
  if (state.mode === 'studio') {
    for (const [key, group] of Object.entries(groups)) {
      const list = groupKeys(key);
      const visible = list.filter((n) => !state.hidden.has(n)).length;
      const row = labelControl(
        parent,
        group.label,
        visible === list.length ? String(visible) : visible + ' / ' + list.length,
        selectedGroup() === key,
        () => choose(key)
      );
      row.classList.toggle('gone', visible === 0);
    }
  } else if (state.mode === 'cuts') {
    ui.sections.forEach((cut, i) => {
      labelControl(parent, cut.title, String(i + 1).padStart(2, '0'), state.sheet === i, () => {
        state.sheet = i;
        present();
        onMobile();
      });
    });
  } else {
    for (const [key, label] of Object.entries(refNames)) {
      labelControl(parent, label, String(records[key].dimensions.length), key === state.record, () => {
        state.record = key;
        present();
      });
    }
  }
  metrics();
}

function onMobile() {
  if (matchMedia('(max-width:800px)').matches) stage.scrollIntoView({ block: 'start' });
}

function choose(key) {
  state.focus = key;
  const revealed = selection().some((k) => state.hidden.has(k));
  for (const name of selection()) state.hidden.delete(name);
  $('part').value = groups[key] ? '' : key;
  if (key === 'all') state.hidden.clear();
  sync();
  if (revealed) fit();
}

function isolate() {
  if (state.focus === 'all') return;
  const chosen = new Set(selection());
  state.hidden = new Set(keys.filter((k) => !chosen.has(k)));
  sync();
  fit();
  onMobile();
}

function hide() {
  const removed = new Set([...state.hidden, ...selection()]);
  if (removed.size === keys.length) return;
  state.hidden = removed;
  state.focus = 'all';
  $('part').value = '';
  sync();
}

function reset() {
  if (state.mode === 'measure') {
    gauge.reset();
    $('camera').value = 'iso';
    fit('iso');
    return;
  }
  if (state.mode === 'cuts') {
    state.zoom = 1;
    drawSection();
    return;
  }
  if (state.mode === 'refs') {
    state.record = 'core';
    present();
    return;
  }
  state.spread = 0;
  $('spread').value = '0';
  $('camera').value = 'iso';
  choose('all');
  fit('iso');
}

function evidence() {
  const rec = records[state.record];
  $('recordName').textContent = rec.part.name;
  $('recordScope').textContent = [
    rec.part.number === 'unknown' ? '' : 'Part ' + rec.part.number + '.',
    rec.part.revision,
    rec.scope,
  ]
    .filter(Boolean)
    .join(' ');
  $('readings').replaceChildren();
  for (const dim of rec.dimensions) {
    const row = element('div', '', 'reading');
    const value = dim.value == null ? 'Unknown' : dim.value + (dim.unit === 'count' ? '' : ' ' + dim.unit);
    row.append(element('strong', dim.feature), element('span', value, 'number'));
    const list = element('div', '', 'sources');
    for (const id of dim.sources) {
      const a = element('a', id);
      a.href = '#source-' + id;
      a.addEventListener('click', (e) => {
        e.preventDefault();
        $('source-' + id).scrollIntoView({ block: 'center' });
        $('source-' + id)
          .querySelector('a')
          ?.focus({ preventScroll: true });
      });
      list.append(a);
    }
    row.append(list, element('span', dim.status, 'tag ' + dim.status));
    const limits = dim.tolerance ? ' Limits ' + dim.tolerance.join('–') + ' ' + dim.unit + '.' : '';
    row.append(element('p', dim.note + limits));
    $('readings').append(row);
  }
  $('links').replaceChildren();
  for (const source of rec.evidence) {
    const li = element('li', '');
    li.id = 'source-' + source.id;
    if (source.url) {
      const a = element('a', source.id + ' ↗');
      a.href = source.url;
      a.target = '_blank';
      a.rel = 'noreferrer noopener';
      li.append(a, ' · ');
    }
    li.append(source.locator);
    $('links').append(li);
  }
  $('evidence').scrollTop = 0;
}

const modes = ['studio', 'measure', 'cuts', 'refs'];
const gauge = makeGauge(ui.points, saveBlob, draw);
function present() {
  const { mode } = state;
  const measuring = mode === 'measure',
    studio = mode === 'studio',
    cuts = mode === 'cuts',
    refs = mode === 'refs';
  stage.dataset.mode = mode;
  for (const id of modes) $(id).setAttribute('aria-pressed', String(id === mode));
  document.querySelector('.heading').hidden = !sceneVisible();
  $('caption').innerHTML = measuring ? 'Datums <em>mm</em>' : 'LS1 <em>5.7 L</em>';
  $('subtitle').textContent = measuring
    ? 'Assembled coordinates · Fit unverified'
    : 'Block, mounts, rear sump & T56 housing';
  $('surface').hidden = !sceneVisible();
  $('viewTools').hidden = !sceneVisible() || !!$('surface').dataset.unavailable;
  $('controls').hidden = !studio;
  $('gauge').hidden = !measuring;
  $('tree').hidden = measuring;
  $('metrics').hidden = measuring;
  $('markers').hidden = !measuring || !engine.ready;
  gauge.visible(!$('markers').hidden);
  $('notice').hidden = !sceneVisible() || engine.ready;
  for (const id of ['paper', 'sectionOptions', 'sectionTitle']) $(id).hidden = !cuts;
  $('evidence').hidden = !refs;
  $('lower').hidden = refs;
  $('sectionLabel').textContent = {
    studio: 'Assembly',
    measure: 'Measure',
    cuts: 'Cut planes',
    refs: 'Records',
  }[mode];
  $('frame').textContent = sceneVisible() ? 'X left · Y aft · Z up' : 'Millimetres · CAD study';
  $('guide').textContent = measuring
    ? 'Point markers show through parts'
    : studio
      ? 'Drag to orbit · Scroll to zoom · Click a part'
      : 'Drag to pan · Scroll to zoom';
  $('guide').hidden = !!(sceneVisible() && $('surface').dataset.unavailable);
  if (refs) evidence();
  if (cuts) {
    state.zoom = 1;
    drawSection();
  }
  if (sceneVisible()) {
    sync();
    if (engine.ready) resize();
  } else tree();
  aside.scrollTop = 0;
}

for (const id of modes)
  $(id).onclick = () => {
    if (id === 'refs' && state.mode === 'studio') state.record = groups[selectedGroup()].ref;
    if (id === 'refs' && state.mode === 'measure') state.record = gauge.record();
    state.mode = id;
    present();
  };
$('showPaper').onclick = () => $('cuts').click();
$('reset').onclick = reset;
$('alone').onclick = isolate;
$('hide').onclick = hide;
$('showAll').onclick = () => {
  choose('all');
  fit();
};
$('spread').oninput = () => {
  state.spread = Number($('spread').value);
  sync();
  fit();
};
$('center').onclick = () => fit();
$('camera').onchange = () => fit($('camera').value);
$('part').append(new Option('Choose a part…', ''));
for (const k of keys) $('part').append(new Option(ui.geometry[k].name, k));
$('part').onchange = () => choose($('part').value || 'all');

async function bytes(file) {
  const packed = Uint8Array.from(atob(file.encoded), (c) => c.charCodeAt(0));
  const stream = new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip'));
  const data = await new Response(stream).arrayBuffer();
  if (data.byteLength !== file.length) throw Error('Unexpected download length');
  if (crypto.subtle) {
    const hash = await crypto.subtle.digest('SHA-256', data);
    const actual = Array.from(new Uint8Array(hash), (n) => n.toString(16).padStart(2, '0')).join('');
    if (actual !== file.sha) throw Error('File integrity check failed');
  }
  return data;
}

function saveBlob(file, blob) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.download = file;
  a.href = url;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}

for (const file of ui.resources) {
  const btn = element('button', file.type === 'step' ? 'STEP · CAD solids' : 'GLB · 3D model');
  btn.append(element('small', (file.length / 1e6).toFixed(1) + ' MB'));
  btn.dataset.export = file.type;
  btn.onclick = async () => {
    try {
      btn.disabled = true;
      $('downloadStatus').textContent = 'Unpacking ' + file.file;
      saveBlob(file.file, new Blob([await bytes(file)], { type: 'application/octet-stream' }));
      $('downloadStatus').textContent = 'Prepared ' + file.file;
    } catch (e) {
      $('downloadStatus').textContent = e.message;
    } finally {
      btn.disabled = false;
    }
  };
  $('files').append(btn);
}

if (ui.inspection) {
  const openSheet = () => {
    if (!$('inspection').hasAttribute('src')) {
      const src = 'data:image/png;base64,' + ui.inspection.encoded;
      $('inspection').src = src;
      $('imageFile').href = src;
    }
    $('print').showModal();
  };
  $('viewPrint').hidden = false;
  $('showImage').onclick = $('viewPrint').onclick = openSheet;
}
$('save').onclick = () => $('exports').showModal();
$('about').onclick = () => $('information').showModal();
const totals = ui.summary;
const rating = totals.assessment;
$('rating').textContent = rating.accuracy + ' · ' + rating.confidence + ' confidence';
$('detail').textContent = totals.solids + ' parts · ' + number(totals.triangles) + ' triangles';
for (const text of [
  'Accuracy · ' +
    rating.accuracy +
    ' / Confidence · ' +
    rating.confidence +
    ' — ' +
    rating.scope +
    '. ' +
    rating.limits,
  'This US coupe study uses nominal dimensions and photo estimates. The service pan has a separate baffle and filter union.',
  totals.solids +
    ' solids from ' +
    totals.designs +
    ' designs. The STEP reader checked ' +
    totals.bores +
    ' cylindrical features. The largest mesh to CAD bounds difference was ' +
    totals.transfer.toFixed(3) +
    ' mm.',
  totals.pairs +
    ' part pairs screened in each model. The ' +
    totals.checked +
    ' candidate pairs showed no positive common volume above the numerical threshold.',
  number(totals.floor) +
    ' vertical probes checked the central pan floor and shallow transition in both the native and imported solids. These samples do not establish wall thickness or oil retention.',
  'Open paths at ' +
    totals.joints +
    ' joint locations. Sample rings partially cross edges or bearing reliefs at ' +
    totals.partial +
    ' positions. No physical seating, oil sealing, thread engagement or hardware fit has been established.',
  'The full mechanism, covers, fittings, cradle and transmission are outside this model. Verify dimensions and revisions on the actual donor.',
])
  $('results').append(element('p', text));

function draw() {
  if (!engine.ready || !sceneVisible()) return;
  engine.renderer.render(engine.scene, engine.camera);
  if (state.mode === 'measure') gauge.project(engine.camera);
}

function sync() {
  const chosen = new Set(selection());
  $('alone').disabled = state.focus === 'all';
  $('hide').disabled = !keys.some((k) => !state.hidden.has(k) && !chosen.has(k));
  $('spreadOut').value = state.spread === 0 ? 'Off' : state.spread + '%';
  $('displayNote').hidden = !state.spread;
  for (const [key, part] of engine.meshes) {
    const measuring = state.mode === 'measure';
    displayPart(part, key, ui.geometry[key].group, state.hidden.has(key), state.spread, measuring);
    const highlight = !measuring && state.focus !== 'all' && chosen.has(key);
    for (const material of part.materials) {
      material.emissive.setHex(highlight ? 0xff682b : 0);
      material.emissiveIntensity = highlight ? 0.24 : 0;
    }
  }
  tree();
  draw();
}

function fit(view) {
  if (!engine.ready || !sceneVisible()) return;
  const { camera, orbit, renderer } = engine;
  const width = $('surface').clientWidth,
    height = $('surface').clientHeight;
  if (!width || !height) return;
  const dir = view ? new THREE.Vector3(...directions[view]) : camera.position.clone().sub(orbit.target);
  orbit.target.copy(frame(camera, engine.meshes, dir, width, height));
  orbit.update();
  renderer.setSize(width, height, false);
  draw();
}

function resize() {
  if (engine.ready && sceneVisible()) fit();
}

function pick(e) {
  if (state.mode !== 'studio') return;
  const rect = engine.renderer.domElement.getBoundingClientRect();
  const ndc = new THREE.Vector2(
    ((e.clientX - rect.left) * 2) / rect.width - 1,
    1 - ((e.clientY - rect.top) * 2) / rect.height
  );
  const ray = new THREE.Raycaster();
  ray.setFromCamera(ndc, engine.camera);
  const candidates = [];
  for (const [id, row] of engine.meshes) {
    if (!state.hidden.has(id)) candidates.push(row.object);
  }
  const hit = ray.intersectObjects(candidates, true)[0];
  if (!hit) return;
  let obj = hit.object;
  while (obj && !ui.geometry[obj.userData.id]) obj = obj.parent;
  if (obj) choose(obj.userData.id);
}

function sceneModel(root) {
  for (const key of keys) {
    const object = root.children.find((o) => o.userData.id === key);
    if (!object) throw Error('Missing part ' + key);
    const materials = [];
    object.traverse((o) => {
      if (!o.isMesh) return;
      o.material = o.material.clone();
      materials.push(o.material);
      o.castShadow = o.receiveShadow = true;
    });
    engine.meshes.set(key, { object, materials, base: object.position.clone() });
  }
  if (root.children.length !== keys.length) throw Error('Unexpected assembly structure');
  sync();
}

function cannotShow(title, detail) {
  engine.ready = false;
  $('notice').hidden = !sceneVisible();
  $('markers').hidden = true;
  gauge.visible(!$('markers').hidden);
  $('noticeTitle').textContent = title;
  $('noticeDetail').textContent = detail + ' The cut drawings and downloads remain available.';
  $('showPaper').hidden = false;
  $('showImage').hidden = !ui.inspection;
  $('viewTools').hidden = true;
  $('surface').dataset.unavailable = 'true';
  if (sceneVisible()) $('guide').hidden = true;
  $('notice').querySelector('.loading').hidden = true;
}

function setupGL(canvas, context, model) {
  const renderer = new THREE.WebGLRenderer({ canvas, context, alpha: true, antialias: true });
  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.01, 16);
  camera.position.set(1.8, 1.4, 2.3);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  const pmrem = new THREE.PMREMGenerator(renderer);
  const studio = new RoomEnvironment();
  scene.environment = pmrem.fromScene(studio, 0.045).texture;
  scene.environmentIntensity = 0.84;
  studio.dispose();
  pmrem.dispose();
  const fill = new THREE.HemisphereLight(0xf4f8ff, 0xb2a79c, 0.93);
  const key = new THREE.DirectionalLight(0xfff1dc, 2.55);
  const rim = new THREE.DirectionalLight(0xd7e6ff, 1.78);
  key.position.set(1.2, 2.8, 1.7);
  key.target.position.set(0, 0, -0.23);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  key.shadow.bias = -0.00018;
  key.shadow.normalBias = 0.00068;
  Object.assign(key.shadow.camera, { left: -1, right: 1, top: 1, bottom: -1, near: 1, far: 6 });
  key.shadow.camera.updateProjectionMatrix();
  rim.position.set(-1.3, 0.75, -2);
  scene.add(model, fill, key, key.target, rim);
  const orbit = new OrbitControls(camera, canvas);
  orbit.minZoom = 0.32;
  orbit.maxZoom = 25;
  orbit.enableDamping = false;
  orbit.addEventListener('change', draw);
  Object.assign(engine, { renderer, scene, camera, orbit, ready: true });
  $('surface').replaceChildren(canvas);
  canvas.setAttribute('aria-label', 'Orbit assembly and select a part');
  canvas.tabIndex = 0;
  let down;
  canvas.addEventListener('pointerdown', (e) => {
    down = e.button ? null : [e.clientX, e.clientY];
  });
  canvas.addEventListener('pointerup', (e) => {
    if (down && Math.hypot(e.clientX - down[0], e.clientY - down[1]) < 4) pick(e);
    down = null;
  });
  canvas.addEventListener('webglcontextlost', () => {
    cannotShow('Graphics context lost', 'Reopen the viewer to retry.');
  });
  $('notice').hidden = true;
  $('markers').hidden = state.mode !== 'measure';
  gauge.visible(!$('markers').hidden);
  fit($('camera').value);
  new ResizeObserver(resize).observe($('surface'));
}

async function openModel() {
  try {
    const data = await bytes(ui.resources.find((f) => f.type === 'glb'));
    const { scene } = await new GLTFLoader().parseAsync(data, '');
    sceneModel(scene);
    $('surface').dataset.parts = String(engine.meshes.size);
    const canvas = document.createElement('canvas');
    const context = canvas.getContext('webgl2', { antialias: true, alpha: true });
    if (!context) {
      cannotShow('3D view unavailable', 'This browser does not have a WebGL 2 context.');
      return;
    }
    setupGL(canvas, context, scene);
  } catch (error) {
    cannotShow('Could not open the model', error.message);
  }
}

let sheet, drag, currentSvg;
const sheetFrame = () => {
  if (!sheet) return;
  const { cx, cy, w, h } = sheet;
  const [dx, dy] = sheet.delta;
  const halfWidth = w / state.zoom / 2,
    halfHeight = h / state.zoom / 2;
  sheet.svg.setAttribute(
    'viewBox',
    [cx + dx - halfWidth, cy + dy - halfHeight, 2 * halfWidth, 2 * halfHeight].join(' ')
  );
};

function drawSection() {
  const cut = ui.sections[state.sheet];
  const result = drawing(cut, ui.geometry);
  currentSvg = result.svg;
  const svg = new DOMParser().parseFromString(currentSvg, 'image/svg+xml').documentElement;
  if (svg.localName !== 'svg') throw Error('Invalid vector drawing');
  $('paper').replaceChildren(svg);
  const { x, y, width, height } = svg.viewBox.baseVal;
  sheet = { svg, cx: x + width / 2, cy: y + height / 2, w: width, h: height, delta: [0, 0] };
  $('sectionTitle').replaceChildren(
    element('b', 'S' + String(state.sheet + 1).padStart(2, '0')),
    element('strong', cut.title)
  );
  sheetFrame();
}
function zoom(multiplier) {
  state.zoom = Math.max(1, Math.min(15, state.zoom * multiplier));
  if (state.zoom === 1) sheet.delta = [0, 0];
  sheetFrame();
}
$('plus').onclick = () => zoom(1.35);
$('minus').onclick = () => zoom(1 / 1.35);
$('paper').addEventListener(
  'wheel',
  (e) => {
    e.preventDefault();
    zoom(e.deltaY < 0 ? 1.16 : 1 / 1.16);
  },
  { passive: false }
);

$('paper').onpointerdown = (e) => {
  $('paper').setPointerCapture(e.pointerId);
  drag = [e.clientX, e.clientY];
};
$('paper').onpointermove = (e) => {
  if (!drag) return;
  const scale = sheet.svg.getScreenCTM().a;
  sheet.delta[0] += (drag[0] - e.clientX) / scale;
  sheet.delta[1] += (drag[1] - e.clientY) / scale;
  drag = [e.clientX, e.clientY];
  sheetFrame();
};
$('paper').onpointerup = $('paper').onpointercancel = () => {
  drag = null;
};
$('tracing').onclick = () =>
  saveBlob(
    'LS1-study-' + ui.sections[state.sheet].id + '.svg',
    new Blob([currentSvg], { type: 'image/svg+xml' })
  );

document.addEventListener('keydown', (e) => {
  if (
    e.ctrlKey ||
    e.altKey ||
    e.metaKey ||
    document.querySelector('dialog[open]') ||
    ['SELECT', 'INPUT', 'BUTTON'].includes(e.target.tagName) ||
    state.mode !== 'studio'
  )
    return;
  const action = { f: () => fit(), r: reset, i: isolate, h: hide }[e.key.toLowerCase()];
  action?.();
});
present();
openModel();
