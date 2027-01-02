/** User-initiated WebGL inspection. Selection, clipping and markers are display-only. */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { directions, frame } from '../../engines/ls1/viewspace.js';
import { reopen } from './readback.mjs';

const axes = {
  X: new THREE.Vector3(1, 0, 0),
  Y: new THREE.Vector3(0, 0, -1),
  Z: new THREE.Vector3(0, 1, 0),
};
const cabin = new Set(['seating', 'controls', 'stack', 'dashboard', 'console', 'doors', 'overhead', 'interior', 'luggage']);
const finish = (id) => id.replace(/([a-z])([A-Z])/g, '$1 $2').replaceAll('.', ' · ');
const mm = (p) => [p.x * 1000, -p.z * 1000, p.y * 1000];
const clear = (root) => {
  if (!root) return;
  const geometries = new Set();
  const materials = new Set();
  root.traverse((part) => {
    if (!part.isMesh) return;
    geometries.add(part.geometry);
    materials.add(part.material);
  });
  for (const g of geometries) g.dispose();
  for (const m of materials) m.dispose();
  root.removeFromParent();
};

function initialize(canvas, render) {
  const context = canvas.getContext('webgl2', { antialias: true, alpha: true });
  if (!context) throw Error('This view requires WebGL 2. The original files remain available.');
  const renderer = new THREE.WebGLRenderer({ canvas, context, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.002, 35);
  const controls = new OrbitControls(camera, canvas);
  controls.minZoom = 0.12;
  controls.maxZoom = 450;
  controls.addEventListener('change', render);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const room = new RoomEnvironment();
  const lighting = pmrem.fromScene(room, 0.045);
  scene.environment = lighting.texture;
  scene.environmentIntensity = 0.83;
  room.dispose();
  pmrem.dispose();
  const key = new THREE.DirectionalLight(0xffecd9, 2.13);
  const edge = new THREE.DirectionalLight(0xe1efff, 1.57);
  key.position.set(3.6, 5, 4);
  edge.position.set(-2, 3, -6);
  scene.add(key, edge, new THREE.HemisphereLight(0xf4faff, 0xc4b7ad, 0.98));
  return { scene, camera, renderer, controls, lighting };
}

export function studio({ $, data, create, asset, page, number, length, units, alertUser }) {
  const element = $('model');
  const visual = create('div', undefined, 'visual');
  const bar = create('div', undefined, 'bar');
  const selector = create('select');
  selector.setAttribute('aria-label', 'Independent model');
  selector.add(new Option('Camaro · body frame', 'car'));
  selector.add(new Option('LS1 · crank frame', 'engine'));
  const studies = new Map([['car', data.car], ['engine', data.motor]]);
  for (const ref of data.references) {
    studies.set(ref.key, ref);
    selector.add(new Option(ref.title, ref.key));
  }
  const start = create('button', 'Load 3D', 'primary');
  const close = create('button', 'Unload');
  const viewport = create('div', undefined, 'viewport');
  const canvas = create('canvas');
  canvas.setAttribute('aria-label', 'Estimated model, drag to orbit and use the wheel to zoom');
  const status = create('p', 'Choose an assembly and select Load 3D. The car and engine have separate origins.', 'cover');
  status.setAttribute('role', 'status');
  const badge = create('span', 'Estimated · no verified fit', 'warning');
  const mode = create('span', '', 'pose');
  const pins = ['A', 'B'].map((key) => create('span', key, 'pin'));
  const caption = create('div', undefined, 'caption');
  const totals = create('span');
  const ref = create('button', 'Files');
  ref.onclick = () => page('files');
  caption.append(totals, ref);
  viewport.append(canvas, ...pins, badge, mode, status);
  bar.append(selector, start, close);
  visual.append(bar, viewport, caption);
  const sidebar = create('aside');
  const settings = create('fieldset');
  const note = create('p', 'Drag to orbit. Right drag pans. The wheel zooms. Reframe after changing the visible parts.');
  const limits = create('p', undefined, 'note');
  const group = create('select');
  const part = create('select');
  const direction = create('select');
  const records = { iso: 'Front three-quarter', front: 'Front', left: 'Left', rear: 'Rear',
    right: 'Right', top: 'Top', bottom: 'Underside', aft: 'Rear three-quarter' };
  for (const [key, title] of Object.entries(records)) direction.add(new Option(title, key));
  const reset = create('button', 'Reframe');
  const reverse = create('button', 'Reverse');
  const cut = create('select');
  for (const a of ['Off', 'X', 'Y', 'Z']) cut.add(new Option(a, a));
  const station = create('input');
  station.type = 'range';
  station.step = '0.25';
  station.setAttribute('aria-label', 'Section station');
  const cutValue = create('output');
  const probe = create('button', 'Pick points');
  const erase = create('button', 'Clear');
  const reading = create('div', undefined, 'mono');
  const selection = create('p');
  function field(label, input, id) {
    const link = create('label', label);
    link.htmlFor = input.id = id;
    settings.append(link, input);
  }
  function together(...items) {
    const row = create('div', undefined, 'toolbar');
    row.append(...items);
    settings.append(row);
  }
  field('Group', group, 'group');
  field('Isolate part', part, 'part');
  field('Direction', direction, 'direction');
  together(reset);
  field('Cut along axis', cut, 'cut');
  together(station, cutValue, reverse);
  settings.append(create('h2', 'Model distance'));
  together(probe, erase);
  settings.append(reading, selection);
  sidebar.append(create('h1', 'Inspect geometry'), note, settings, limits);
  element.append(visual, sidebar);
  let graphics, model, spec, plane, pending, down;
  let active = false, measuring = false, reversed = false;
  const picks = [];

  function render() {
    if (!active || pending || !model || !graphics) return;
    pending = requestAnimationFrame(() => {
      pending = undefined;
      if (!active || !model || !graphics) return;
      const { camera, scene, renderer } = graphics;
      renderer.render(scene, camera);
      for (const [i, pin] of pins.entries()) {
        const p = picks[i]?.point;
        pin.hidden = !p || (plane && plane.distanceToPoint(p) < 0);
        if (pin.hidden) continue;
        const screen = p.clone().project(camera);
        pin.style.left = (screen.x + 1) * 50 + '%';
        pin.style.top = (1 - screen.y) * 50 + '%';
      }
    });
  }

  function dimensions() {
    const text = plane ? cut.value + (reversed ? ' ≤ ' : ' ≥ ') + length(Number(station.value), 2) : '';
    cutValue.textContent = text;
    mode.textContent = model ? (spec.kind === 'car' ? 'Body frame' : spec.kind === 'engine' ? 'Engine frame' : 'Part frame') + (text ? ' · ' + text : '') : '';
    reading.replaceChildren();
    for (const [index, item] of picks.entries()) {
      const values = mm(item.point).map((v) => length(v, 2));
      reading.append(create('div', (index ? 'B ' : 'A ') + values.join(' / ')), create('small', finish(item.name)));
    }
    if (picks.length === 2) {
      const d = picks[1].point.clone().sub(picks[0].point);
      reading.append(create('h2', length(d.length() * 1000, 2)),
        create('div', 'Δ ' + mm(d).map((v) => length(v, 2)).join(' / ')));
    }
    if (measuring) reading.append(create('small', 'Pick ' + (picks.length === 1 ? 'B' : 'A') +
      ' on a visible triangle. X / Y / Z in ' + units() + '. Markers can show through panels.'));
    probe.setAttribute('aria-pressed', String(measuring));
    erase.disabled = !picks.length;
    if (model) render();
  }

  function clip(updateRange) {
    if (!model) return;
    const a = axes[cut.value];
    plane = undefined;
    if (a) {
      if (updateRange) {
        const box = new THREE.Box3();
        for (const { object } of model.objects) if (object.visible) box.expandByObject(object);
        const bounds = [box.min.dot(a), box.max.dot(a)].sort((x, y) => x - y);
        station.min = Math.floor(bounds[0] * 1000);
        station.max = Math.ceil(bounds[1] * 1000);
        station.value = Math.round((bounds[1] + bounds[0]) * 500);
      }
      plane = new THREE.Plane(a.clone(), -Number(station.value) / 1000);
      if (reversed) plane.negate();
    }
    station.disabled = reverse.disabled = !plane;
    graphics.renderer.clippingPlanes = plane ? [plane] : [];
    dimensions();
  }

  function reframe() {
    if (!graphics || !model || !active) return;
    const width = viewport.clientWidth;
    const height = viewport.clientHeight;
    if (width < 2 || height < 2) return;
    const { camera, controls, renderer } = graphics;
    renderer.setSize(width, height, false);
    const v = direction.value === 'aft' ? [-1, 0.51, -1.35] :
      direction.value === 'iso' ? [1.13, 0.46, 1.6] : directions[direction.value];
    const dir = new THREE.Vector3(...v).normalize();
    const center = frame(camera, model.objects, dir, width, height);
    // Retain the LS1 viewer's projected bounds. Center the framing vertically
    // and ensure the longer body cannot pass behind the camera while orbiting.
    const half = (camera.top - camera.bottom) / 2;
    camera.top = half;
    camera.bottom = -half;
    camera.position.copy(center).addScaledVector(dir, 8);
    controls.target.copy(center);
    camera.updateProjectionMatrix();
    controls.update();
    render();
  }

  function included(entry) {
    if (group.value === 'all') return true;
    if (group.value === 'cabin') return cabin.has(entry.section);
    if (group.value === 'outer') return !cabin.has(entry.section) && entry.section !== 'underbody';
    return entry.section === group.value;
  }

  function show(updateList) {
    if (!model) return;
    const includedParts = model.objects.filter(included);
    if (updateList) {
      part.replaceChildren(new Option('All visible', 'all'));
      for (const { label, index } of includedParts) part.add(new Option(finish(label), String(index)));
    }
    let count = 0;
    for (const e of model.objects) {
      e.object.visible = included(e) && (part.value === 'all' || part.value === String(e.index));
      if (e.object.visible) count += e.triangles;
    }
    const section = spec.sections?.find((r) => r.section === group.value);
    totals.textContent = number(count, 0) + ' visible triangles · original placements';
    limits.textContent = section?.scope || (spec.kind === 'part' ? spec.frame + ' ' + spec.scope : spec.kind === 'car' ?
      'Vehicle frame. Nominal free tires, estimated body and cabin. Off-car studies remain separate.' :
      'Crank frame. Block, sump, clutch housing and unloaded mounts. No host installation.');
    picks.length = 0;
    clip(true);
    reframe();
  }

  function showMessage(message) {
    status.textContent = message;
    status.hidden = false;
    canvas.hidden = true;
    for (const p of pins) p.hidden = true;
  }
  function unload() {
    if (pending) cancelAnimationFrame(pending);
    pending = down = undefined;
    clear(model?.scene);
    if (graphics) {
      graphics.controls.dispose();
      graphics.lighting.dispose();
      graphics.renderer.dispose();
    }
    graphics = model = spec = plane = undefined;
    group.replaceChildren();
    part.replaceChildren();
    picks.length = 0;
    measuring = reversed = false;
    selection.textContent = '';
    settings.disabled = close.disabled = true;
    start.disabled = false;
    start.textContent = 'Load 3D';
    totals.textContent = '';
    limits.textContent = 'Estimated geometry. Load only for 3D inspection. Downloads and measurements use no exploded offsets.';
    showMessage('Select Load 3D to open ' + selector.selectedOptions[0].text + '.');
    dimensions();
  }

  async function open() {
    unload();
    selector.disabled = start.disabled = true;
    const next = studies.get(selector.value);
    showMessage('Checking ' + next.file + ' and loading original geometry…');
    try {
      const result = await reopen(await asset(next.key ?? next.kind), next);
      model = result;
      graphics = initialize(canvas, render);
      graphics.scene.add(model.scene);
      spec = next;
      group.add(new Option('Complete study', 'all'));
      group.disabled = next.kind !== 'car';
      const local = { front: '−Y', rear: '+Y', left: '+X', right: '−X', top: '+Z', bottom: '−Z',
        iso: 'Three-quarter A', aft: 'Three-quarter B' };
      for (const option of direction.options) {
        option.text = (next.kind === 'part' ? local : records)[option.value];
      }
      station.step = next.kind === 'part' ? '0.01' : '0.25';
      if (next.kind === 'car') {
        group.add(new Option('Exterior', 'outer'));
        group.add(new Option('Cabin', 'cabin'));
        for (const section of next.sections) group.add(new Option(finish(section.section), section.section));
      }
      cut.value = 'Off';
      direction.value = 'iso';
      status.hidden = true;
      canvas.hidden = false;
      settings.disabled = close.disabled = false;
      start.textContent = 'Loaded';
      show(true);
    } catch (error) {
      unload();
      showMessage('3D unavailable. ' + error.message);
      alertUser(error.message);
    } finally {
      selector.disabled = false;
    }
  }

  const ray = new THREE.Raycaster();
  canvas.onpointerdown = (event) => { down = [event.clientX, event.clientY]; };
  canvas.onclick = (event) => {
    if (!down || !model || Math.hypot(event.clientX - down[0], event.clientY - down[1]) > 4) return;
    const rect = canvas.getBoundingClientRect();
    const cursor = new THREE.Vector2(2 * (event.clientX - rect.x) / rect.width - 1,
      1 - 2 * (event.clientY - rect.y) / rect.height);
    ray.setFromCamera(cursor, graphics.camera);
    const visible = model.objects.filter((p) => p.object.visible);
    const hit = ray.intersectObjects(visible.map((p) => p.object), true)
      .find((item) => !plane || plane.distanceToPoint(item.point) >= 0);
    if (!hit) {
      selection.textContent = 'No visible triangle here.';
      return;
    }
    const entry = visible.find(({ object }) => object === hit.object || object === hit.object.parent);
    if (!entry) return;
    selection.textContent = finish(entry.label) + ' · ' + number(entry.triangles, 0) + ' triangles';
    if (measuring) {
      if (picks.length === 2) picks.length = 0;
      picks.push({ point: hit.point.clone(), name: entry.label });
      dimensions();
    }
  };
  canvas.addEventListener('webglcontextlost', (event) => {
    event.preventDefault();
    unload();
    showMessage('The graphics context was lost. The original geometry is still available in Files.');
  });
  start.onclick = open;
  close.onclick = selector.onchange = unload;
  direction.onchange = reset.onclick = reframe;
  group.onchange = () => { selection.textContent = ''; show(true); };
  part.onchange = () => { selection.textContent = ''; show(false); };
  cut.onchange = () => { reversed = false; clip(true); };
  station.oninput = () => clip(false);
  reverse.onclick = () => { reversed = !reversed; clip(false); };
  probe.onclick = () => { measuring = !measuring; dimensions(); };
  erase.onclick = () => { picks.length = 0; dimensions(); };
  new ResizeObserver(reframe).observe(viewport);
  unload();
  return {
    activate(enabled) { active = enabled; if (enabled) reframe(); },
    dimensions,
  };
}
