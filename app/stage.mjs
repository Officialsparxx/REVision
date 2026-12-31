import * as T from 'three';
import { placeLabels } from './labels.mjs';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { makeLibrary } from './library.mjs';
import { readGrandPrix } from './coach/grand-prix.mjs';
import { captureLogo, themeColor as color } from './appearance.mjs';
import { createOrientation } from './orientation.mjs';
import { summary, unrated, viewAccuracy } from './accuracy.mjs';
import { displayAccuracy } from './accuracy-panel.mjs';
import {
  $,
  div,
  info,
  inflate,
  length,
  nextFrame,
  populate,
  pressed,
  small,
  title,
  txt,
  download,
  explain,
} from './ui.mjs';

import { validateSeries } from './engines/assembly.mjs';

export const vec = (...args) => new T.Vector3(...args);
export { xyz } from './coordinates.mjs';
const directions = {
  quarter: ['Front quarter', 0.74, 0.27, 1],
  interior: ['Perspective', 0, 0, -1],
  instruments: ['Gauges', 0, 0, -1],
  front: ['Front', 0, 0, 1],
  side: ['Side', 1, 0, 0],
  other: ['Opposite side', -1, 0, 0],
  aft: ['Rear quarter', 0.72, 0.29, -1],
  hoodDetail: ['Hood detail', 0.28, 0.77, 1],
  trunkDetail: ['Trunk detail', -0.24, 0.86, -1],
  rear: ['Rear', 0, 0, -1],
  above: ['Top', 0, 1, 0.0001],
  below: ['Underside', 0, -1, 0.0001],
  axon: ['Isometric', 1, 0.78, 1],
  detail: ['Oblique', 1, 0.42, 1.38],
  service: ['Drive end', -0.72, 0.83, 1],
};
export const carViews = ['quarter', 'front', 'side', 'other', 'aft', 'rear', 'above', 'below'];
export const bodyViews = [...carViews, 'hoodDetail', 'trunkDetail'];
export const interiorViews = ['interior', ...carViews];
export const partViews = ['detail', 'above', 'front', 'side', 'other', 'rear', 'below', 'axon'];
const viewDir = (key) => vec(...(active?.poses?.[key] ? directions.interior : directions[key]).slice(1)).normalize();
const unitY = vec(0, 1, 0);
let active,
  library,
  renderer,
  scene,
  camera,
  controls,
  token = 0,
  pending = false,
  width = 0,
  height = 0;
const host = $('surface'),
  ruler = $('ruler'),
  feedback = $('feedback'),
  resources = new Map();
let measuring = false,
  manualFraming = false,
  measureBar,
  markers = [],
  readings = [],
  lost = false;
const helpers = new T.Group();
const orient = createOrientation($('orientation'));

// Only construction marks opt in. Paint and imported materials stay untouched.
export function guideMaterial(token, Material = T.LineBasicMaterial) {
  const material = new Material({ color: color(token), toneMapped: false });
  material.userData.guideColor = token;
  return material;
}
export function refreshGuides() {
  if (active?.id !== 'diagram' && active?.id !== 'layout') return;
  active.root.traverse(({ material }) => {
    const token = material?.userData?.guideColor;
    if (token) material.color.set(color(token));
  });
  draw();
}

function initialize() {
  if (renderer) return;
  const canvas = document.createElement('canvas');
  // Native assemblies can exceed 20 million visible triangles. Request the
  // faster adapter when available without changing the selected geometry.
  const powerPreference = info.geometry.stock?.nativeSurfaces || info.geometry.review?.nativeSurfaces ? 'high-performance' : 'low-power';
  const options = { alpha: true, antialias: true, powerPreference };
  const context = canvas.getContext('webgl2', options);
  if (!context)
    throw Error('3D needs WebGL 2. The catalog, evidence tools and STEP downloads still work without it.');
  scene = new T.Scene();
  renderer = new T.WebGLRenderer({ canvas, context, ...options });
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.969;
  camera = new T.OrthographicCamera(-1, 1, 1, -1, 0.0001, 100);
  camera.position.set(3, 2, 4);
  controls = new OrbitControls(camera, canvas);
  controls.minZoom = 0.05;
  controls.maxZoom = 240;
  controls.zoomToCursor = true;
  controls.rotateSpeed = 0.74;
  controls.screenSpacePanning = true;
  controls.addEventListener('change', draw);
  controls.addEventListener('start', () => { manualFraming = true; });
  host.append(canvas);
  library = makeLibrary(renderer, scene);
  scene.add(helpers);
  canvas.addEventListener('webglcontextlost', (e) => {
    e.preventDefault();
    lost = true;
    displayAccuracy(null);
    say('3D graphics were interrupted. Reload the file if they do not return.');
  });
  canvas.addEventListener('webglcontextrestored', () => {
    lost = false;
    if (active) displayAccuracy(currentAccuracy());
    say('');
    draw();
  });
  installPicking(canvas);
  new ResizeObserver(resize).observe(host);
}
function say(s) {
  feedback.textContent = s;
  feedback.hidden = !s;
}
function resize() {
  if (!renderer || !host.clientWidth || !host.clientHeight) return;
  const w = host.clientWidth,
    h = host.clientHeight;
  if (w === width && h === height) return;
  width = w;
  height = h;
  renderer.setPixelRatio(Math.min(1.8, devicePixelRatio || 1, Math.sqrt(2.7e6 / (w * h))));
  renderer.setSize(w, h, false);
  if (active) fit();
}
function closeUp() {
  return camera.isPerspectiveCamera || camera.zoom > 1.05 || ['hoodDetail', 'trunkDetail'].includes($('view').value);
}
function draw() {
  if (!renderer || pending || !active || lost) return;
  pending = true;
  requestAnimationFrame(() => {
    pending = false;
    if (!active || lost || !host.clientWidth) return;
    $('display').toggleAttribute('data-closeup', closeUp());
    renderer.render(scene, camera);
    orient(camera);
    arrangeTags();
    $('scale').textContent = camera.isPerspectiveCamera ? 'Perspective' :
      '100 px ≈ ' + length(((camera.right - camera.left) * 1e5) / (width * camera.zoom), 2);
  });
}
function release() {
  measure(false);
  if (active?.root) scene.remove(active.root);
  active?.dispose?.();
  active = null;
  displayAccuracy(null);
  $('saveView').disabled = true;
  if (library) {
    library.floor.visible = false;
    for (const g of library.families.values()) g.visible = false;
  }
  $('overlay').replaceChildren();
  markers = [];
  readings = [];
  $('scale').textContent = '';
  delete $('display').dataset.mode;
  $('display').removeAttribute('data-closeup');
  $('empty').hidden = true;
  host.hidden = true;
  $('tools').hidden = true;
  $('loading').hidden = true;
}
export function suspend() {
  ++token;
  release();
}
export function placeholder(...kids) {
  suspend();
  $('empty').hidden = false;
  $('empty').replaceChildren(...kids);
}
async function resource(key) {
  if (!resources.has(key)) {
    const gp = key === 'gp97' ? info.geometry.gp97 : null;
    const task = inflate(key, key === 'gp97' ? (gp?.geometrySha256 ?? '') : null).then((bytes) => {
      if (key === 'gp97')
        return inflate('gp97Normals', gp?.normalSha256 ?? '').then((normals) =>
          readGrandPrix(gp, bytes, normals)
        );
      if (key === 'hardware') {
        if (bytes.byteLength !== info.hardware.bytes) throw Error('Hardware preview length is inconsistent.');
        return bytes;
      }
      library.read(info.geometry[key], bytes);
      return true;
    });
    resources.set(key, task);
    task.catch(() => resources.delete(key));
  }
  return resources.get(key);
}
// Ignore late completions when the vehicle, size or workspace has changed.
export async function show(id, files, build, viewSet = carViews, preferred = viewSet[0]) {
  const previous = active?.id === id ? $('view').value : null,
    serial = ++token;
  release();
  $('loading').hidden = false;
  try {
    await nextFrame();
    if (token !== serial) return;
    initialize();
    if (files.includes('stock') || files.includes('series')) validateSeries(info.geometry);
    const buffers = await Promise.all(files.map(resource));
    if (token !== serial) return;
    // A slower vehicle read may have attached families while a different page was shown.
    for (const group of library.families.values()) group.visible = false;
    const result = build(library, ...buffers);
    active = { ...result, id, viewSet };
    $('display').dataset.mode = id;
    $('saveView').disabled = false;
    if (active.root) scene.add(active.root);
    host.hidden = false;
    $('tools').hidden = false;
    $('loading').hidden = true;
    populate(
      $('view'),
      viewSet.map((k) => [k, active.poses?.[k]?.label || directions[k][0]]),
      active.startView || (active.interior || !viewSet.includes(previous) ? preferred : previous)
    );
    resize();
    update(true);
    fit(viewDir($('view').value));
  } catch (err) {
    if (token !== serial) return;
    const msg = err?.message || 'Could not display this part.';
    placeholder(title('3D preview unavailable'), txt(msg), small('No dimensions have been changed.'));
    console.warn('Preview unavailable', msg);
  }
}
export function showing(id) {
  return active?.id === id && !lost;
}
export function currentAccuracy(assembled = false) {
  if (!active || lost) return unrated;
  return active.assess?.(assembled) ?? viewAccuracy(active.id);
}
export function update(resetMeasure = false, refit = false) {
  if (!active) return;
  if (resetMeasure) measure(false);
  active.update?.();
  displayAccuracy(lost ? null : currentAccuracy());
  const blocked = active.lock?.() || '';
  if (blocked && measuring) measure(false);
  ruler.disabled = !!blocked;
  ruler.title = blocked || 'Measure two points on the visible mesh';
  labels();
  if (refit) fit();
  else draw();
}
// Follow a growing assembly while in fit mode, but leave the user's own
// close-up of a hinge, strut or engine bay undisturbed during a slider drag.
export function updatePose() {
  update(true, !manualFraming);
}
export function refreshUnits() {
  if (active) {
    labels();
    draw();
  }
}
function fittingBounds() {
  const ext = new T.Box3();
  const include = (obj) => {
    if (!obj.visible || obj.userData.omitBounds) return;
    if (obj.geometry) {
      if (!obj.geometry.boundingBox) obj.geometry.computeBoundingBox();
      ext.union(obj.geometry.boundingBox.clone().applyMatrix4(obj.matrixWorld));
    }
    for (const child of obj.children) include(child);
  };
  scene.updateMatrixWorld(true);
  if (active.root) include(active.root);
  for (const f of library.families.values()) include(f);
  return ext;
}
// The camera toolbar moves above the dock when a narrow viewport can't
// fit it beside the title. Keep both the model and its labels clear of it.
function margins() {
  const rect = $('display').getBoundingClientRect();
  const tools = $('tools').getBoundingClientRect();
  const zoom = $('zoom').getBoundingClientRect();
  const atBottom = zoom.height < zoom.width;
  const titleEnd = $('hero').getBoundingClientRect().bottom;
  const dockStart = $('dock').getBoundingClientRect().top;
  return {
    rail: atBottom ? 0 : rect.right - zoom.left + 12,
    top: Math.min(height * 0.32, (atBottom ? titleEnd : Math.max(titleEnd, tools.bottom)) - rect.top + 14),
    bottom: Math.min(height * 0.32, Math.max(47, rect.bottom - (atBottom ? tools.top : dockStart) + 11)),
  };
}
// Frame a plane at the target in the unobstructed part of the viewport. A
// single orthographic pixel scale would be misleading inside the vehicle.
function fitInterior(pose) {
  const { top, bottom, rail } = margins();
  const usableWidth = Math.max(45, width - rail - 0.06 * width);
  const usableHeight = Math.max(45, (height - top - bottom) * 0.96);
  const point = ([x,y,z]) => vec(x, z, -y).multiplyScalar(0.001);
  const eye = point(pose.eye);
  controls.target.copy(point(pose.target));
  const distance = eye.distanceTo(controls.target);
  const span = Math.max(pose.width / usableWidth, pose.height / usableHeight) * 0.001 * height;
  const fov = T.MathUtils.radToDeg(2 * Math.atan(span / (2 * distance)));
  camera = new T.PerspectiveCamera(fov, width / height, 0.001, 30);
  camera.setViewOffset(width, height, rail / 2, (bottom - top) / 2, width, height);
  controls.object = camera;
  controls.minDistance = 0.025;
  controls.maxDistance = 10;
  camera.position.copy(eye);
  camera.lookAt(controls.target);
  controls.update();
  if (!measuring) say('');
  draw();
}
function fit(dir) {
  if (!active || !width || !height) return;
  manualFraming = false;
  const pose = active.poses?.[$('view').value];
  if (pose) return fitInterior(pose);
  if (active.interior && $('view').value === 'interior') return fitInterior(active.interior);
  if (active.instruments && $('view').value === 'instruments') return fitInterior(active.instruments);
  if (camera.isPerspectiveCamera) {
    const eye = camera.position;
    camera = new T.OrthographicCamera();
    camera.position.copy(eye);
    controls.object = camera;
    controls.minDistance = 0;
    controls.maxDistance = Infinity;
  }
  const bounds = active.focusBounds?.($('view').value) || fittingBounds();
  if (bounds.isEmpty()) {
    $('saveView').disabled = true;
    say('No parts are visible. Turn on a layer to see the model.');
    draw();
    return;
  }
  $('saveView').disabled = false;
  const d = dir || camera.position.clone().sub(controls.target).normalize();
  const right = unitY.clone().cross(d).normalize(),
    up = d.clone().cross(right).normalize();
  const sz = bounds.getSize(vec()),
    center = bounds.getCenter(vec());
  const span = (v) => Math.abs(v.x) * sz.x + Math.abs(v.y) * sz.y + Math.abs(v.z) * sz.z;
  const frame = active.projectedBounds?.(right, up);
  const across = frame ? frame.right - frame.left : span(right);
  const vertical = frame ? frame.top - frame.bottom : span(up);
  if (frame) {
    center.addScaledVector(right, (frame.left + frame.right) / 2 - center.dot(right));
    center.addScaledVector(up, (frame.top + frame.bottom) / 2 - center.dot(up));
  }
  const { top, bottom, rail } = margins();
  const sideMargin = width * 0.04;
  const usableWidth = width - sideMargin - Math.max(sideMargin, rail);
  const ratio = Math.max(
    across / Math.max(45, usableWidth),
    vertical / Math.max(45, (height - top - bottom) * 0.94),
    1e-8
  );
  const away = Math.max(0.1, sz.length() * 2.5);
  camera.left = (-ratio * width) / 2;
  camera.right = -camera.left;
  camera.top = (ratio * height) / 2;
  camera.bottom = -camera.top;
  camera.near = Math.max(0.000002, away / 15000);
  camera.far = away * 8 + 5;
  camera.zoom = 1;
  camera.updateProjectionMatrix();
  // Shift only wide views that would otherwise run under the zoom controls.
  const shift = Math.max(0, across / 2 - (width / 2 - rail) * ratio);
  controls.target
    .copy(center)
    .addScaledVector(up, ((top - bottom) * ratio) / 2)
    .addScaledVector(right, shift);
  camera.position.copy(controls.target).addScaledVector(d, away);
  camera.lookAt(controls.target);
  controls.update();
  if (!measuring) say('');
  draw();
}
function zoom(gain) {
  if (!active) return;
  manualFraming = true;
  camera.zoom = T.MathUtils.clamp(camera.zoom * gain, controls.minZoom, controls.maxZoom);
  camera.updateProjectionMatrix();
  draw();
}
function tag(point, text) {
  const node = div(text ? 'tag' : 'mark', text || '');
  const leader = text ? div('leader') : null;
  if (leader) $('overlay').prepend(leader);
  $('overlay').append(node);
  markers.push({ point, node, leader });
}
function labels() {
  $('overlay').replaceChildren();
  markers = [];
  if (!active) return;
  if (!measuring) for (const [p, t] of active.labels?.() || []) tag(p, t);
  for (const p of readings) tag(p);
  if (readings.length === 2) {
    tag(
      readings[0].clone().lerp(readings[1], 0.5),
      '≈ ' + length(readings[0].distanceTo(readings[1]) * 1000)
    );
    const delta = readings[1].clone().sub(readings[0]);
    say(
      'Mesh estimate · ΔX ' +
        length(delta.x * 1000) +
        ' · ΔY ' +
        length(-delta.z * 1000) +
        ' · ΔZ ' +
        length(delta.y * 1000) +
        ' · Tap to restart'
    );
  }
}
function measure(on) {
  measuring = on;
  host.dataset.measure = String(on);
  pressed(ruler, on);
  readings = [];
  if (measureBar) {
    helpers.remove(measureBar);
    measureBar.geometry.dispose();
    measureBar.material.dispose();
    measureBar = null;
  }
  labels();
  say(on ? 'Pick a point on the visible surface. Drag to orbit. Esc exits.' : '');
  draw();
}
function installPicking(canvas) {
  const ray = new T.Raycaster(),
    start = new Map();
  let single = true;
  canvas.addEventListener('pointerdown', (e) => {
    start.set(e.pointerId, [e.clientX, e.clientY]);
    single = start.size === 1 && e.button === 0;
  });
  canvas.addEventListener('pointercancel', (e) => start.delete(e.pointerId));
  canvas.addEventListener('pointerup', (e) => {
    const p = start.get(e.pointerId);
    start.delete(e.pointerId);
    if ((!measuring && !active?.pick) || !active || !p || !single || Math.hypot(p[0] - e.clientX, p[1] - e.clientY) > 4) return;
    const b = canvas.getBoundingClientRect();
    ray.setFromCamera(
      { x: ((e.clientX - b.left) * 2) / b.width - 1, y: 1 - ((e.clientY - b.top) * 2) / b.height },
      camera
    );
    const targets = [];
    scene.traverseVisible((n) => {
      if (n.isMesh && n !== library.floor && !n.userData.unpickable) targets.push(n);
    });
    const hit = ray.intersectObjects(targets, false)[0];
    if (!measuring) {
      active.pick(hit?.object, hit?.point);
      return;
    }
    if (!hit) {
      say('Choose a visible solid surface.');
      return;
    }
    if (readings.length === 2) measure(true);
    readings.push(hit.point.clone());
    if (readings.length === 1)
      say('Pick the second point. This is straight-line distance, not a fit tolerance.');
    else {
      measureBar = new T.Line(
        new T.BufferGeometry().setFromPoints(readings),
        new T.LineBasicMaterial({ color: '#ed692d', depthTest: false, toneMapped: false })
      );
      measureBar.renderOrder = 100;
      helpers.add(measureBar);
    }
    labels();
    draw();
  });
}
$('view').onchange = () => fit(viewDir($('view').value));
$('refit').onclick = () => fit();
$('zoomIn').onclick = () => zoom(1.3);
$('zoomOut').onclick = () => zoom(1 / 1.3);
ruler.onclick = () => measure(!measuring);
window.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && measuring && !$('dialog').open) measure(false);
});
host.addEventListener('keydown', (e) => {
  if (e.key === '+' || e.key === '=') zoom(1.25);
  if (e.key === '-') zoom(0.8);
  if (e.key.toLowerCase() === 'f') fit();
});
export function disposeObject(group) {
  group.traverse((n) => {
    n.geometry?.dispose();
    n.material?.dispose();
  });
}

// Export the actual camera and visible objects, including provisional state.
// Never read the rest of the document or infer input from a screen capture.
async function exportView() {
  if (!active || !width || !height || lost) return;
  const base = document.createElement('canvas'),
    ratio = Math.min(3, 2360 / width, 1960 / height, Math.sqrt(3900000 / (width * height)));
  const w = Math.max(1, Math.floor(width * ratio)),
    h = Math.max(1, Math.floor(height * ratio));
  const size = Math.max(13, Math.min(28, w / 64)),
    pad = Math.max(23, Math.floor(w * 0.036));
  base.width = w;
  base.height = h;
  const ctx = base.getContext('2d');
  const gradient = ctx.createRadialGradient(w / 2, h * 0.55, 0, w / 2, h * 0.55, Math.max(w, h) * 0.68);
  gradient.addColorStop(0, color('stage-light'));
  gradient.addColorStop(1, color('stage-rim'));
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, w, h);
  const before = renderer.getPixelRatio();
  try {
    renderer.setPixelRatio(ratio);
    renderer.render(scene, camera);
    ctx.drawImage(renderer.domElement, 0, 0, w, h);
  } finally {
    renderer.setPixelRatio(before);
    renderer.render(scene, camera);
  }
  function text(s, x, y, font, color, align = 'left', widthLimit = w - 2 * pad) {
    ctx.fillStyle = color;
    ctx.font = font;
    ctx.textAlign = align;
    ctx.textBaseline = 'middle';
    ctx.fillText(s, x, y, widthLimit);
  }
  const sans = '"Segoe UI",system-ui,sans-serif',
    fixed = 'Consolas,monospace';
  const subject = $('subject').textContent,
    sub = $('subtitle').textContent;
  const choices = [...$('dock').querySelectorAll('button[aria-pressed="true"]')].map(
    (b) => b.title || b.textContent
  );
  const extra = active.caption?.() || '';
  const line = [...choices, extra].filter(Boolean).join('   /   ');
  const banner = Math.min(h * 0.2, size * 5.8);
  const top = pad * 0.67;
  const titleSize = Math.min(banner * 0.38, size * 2.0);
  if (closeUp()) {
    const edge = top + size * (line ? 6 : 4.8);
    const fade = ctx.createLinearGradient(0, edge, 0, edge + size * 2.25);
    fade.addColorStop(0, color('stage-rim'));
    fade.addColorStop(1, 'transparent');
    ctx.save();
    ctx.globalAlpha = 0.92;
    ctx.fillStyle = fade;
    ctx.fillRect(0, 0, w, edge + size * 2.25);
    ctx.restore();
  }
  ctx.fillStyle = color('accent');
  ctx.fillRect(pad, top, Math.round(w * 0.031), Math.max(2, size * 0.16));
  text(
    info.brand.name + '     /     ' + $('eyebrow').textContent.toUpperCase(),
    pad,
    top + size,
    'bold ' + size * 0.78 + 'px ' + fixed,
    color('accent')
  );
  text(subject, pad, top + size * 2.62, 'bold ' + titleSize + 'px ' + sans, color('ink'));
  text(sub, pad, top + size * 4.17, '500 ' + size * 0.92 + 'px ' + sans, color('sub'));
  if (line) text(line, pad, top + size * 5.45, '600 ' + size * 0.84 + 'px ' + sans, color('accent'));
  for (const { node, point, position } of markers) {
    if (node.hidden) continue;
    const pos = point.clone().project(camera);
    const x = position ? (position[0] * w) / width : (w * (pos.x + 1)) / 2,
      y = position ? (position[1] * h) / height : (h * (1 - pos.y)) / 2;
    if (position) {
      ctx.strokeStyle = color('sub');
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo((w * (pos.x + 1)) / 2, (h * (1 - pos.y)) / 2);
      ctx.lineTo(x, y);
      ctx.stroke();
    }
    if (node.classList.contains('mark')) {
      ctx.fillStyle = '#db5f27';
      ctx.strokeStyle = 'white';
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.arc(x, y, size * 0.32, 0, 2 * Math.PI);
      ctx.fill();
      ctx.stroke();
      continue;
    }
    const label = node.textContent,
      font = '600 ' + size * 0.9 + 'px ' + fixed;
    ctx.font = font;
    const sw = ctx.measureText(label).width + size * 1.2;
    const cx = Math.max(sw / 2 + 4, Math.min(w - sw / 2 - 4, x));
    ctx.fillStyle = color('panel');
    ctx.beginPath();
    ctx.roundRect(cx - sw / 2, y - size * 0.87, sw, 1.74 * size, size * 0.31);
    ctx.fill();
    text(label, cx, y, font, color('ink'), 'center');
  }
  const footer = Math.round(Math.min(h * 0.115, size * 3.45));
  ctx.fillStyle = color('panel');
  ctx.fillRect(0, h - footer, w, footer);
  const logoHeight = Math.min(footer * 0.52, w * 0.03);
  if (captureLogo.complete && captureLogo.naturalWidth)
    ctx.drawImage(captureLogo, pad, h - (footer + logoHeight) / 2, logoHeight * 5.08, logoHeight);
  const remark =
    active.id === 'review' ? (active.reviewLabel || 'Exterior study') + ' · Estimated surfaces. No verified fit or clearance.' :
    active.id === 'diagram'
      ? 'Reference dimensions only. Layout offsets are illustrative.'
      : active.id === 'exterior'
        ? 'Placeholder geometry · Approximate shapes and part positions. Do not use for fit.'
        : active.id === 'gp97'
          ? active.lock?.()
            ? info.geometry.gp97.status + ' · Exploded view. Parts are displaced.'
            : info.geometry.gp97.status + ' · Estimated surfaces. Fit remains unverified.'
        : active.id === 'layout'
          ? active.lock?.()
            ? 'Exploded display · Positions are shifted. Do not use them for fit.'
            : 'Local origins · Mating surfaces and installed positions remain unverified.'
          : active.id.startsWith('part-')
            ? 'STEP reference · Simplified threads and edge details. Verify the mating surfaces.'
            : active.lock?.()
              ? 'Display position only · Do not measure or infer installed clearance.'
              : 'Reconstruction · Mesh readings are approximate. Physical fit remains unverified.';
  text(
    summary(currentAccuracy()),
    pad + w * 0.18,
    h - footer * 0.68,
    '600 ' + size * 0.83 + 'px ' + sans,
    color('accent'),
    'left',
    w * 0.58
  );
  text(
    remark,
    pad + w * 0.18,
    h - footer * 0.32,
    '500 ' + size * 0.82 + 'px ' + sans,
    color('ink'),
    'left',
    w * 0.58
  );
  text(
    info.brand.build,
    w - pad,
    h - footer * 0.5,
    '600 ' + size * 0.79 + 'px ' + fixed,
    color('accent'),
    'right',
    w * 0.167
  );
  const safe = (s) =>
    s
      .toLowerCase()
      .replace(/[^a-z0-9_-]+/gi, '-')
      .replace(/^-|-$/g, '')
      .slice(0, 64);
  const filename =
    [
      'REVision',
      safe(subject),
      safe(line),
      active.id === 'diagram' ? 'diagram' : active.id === 'exterior' ? 'placeholder' : '',
    ]
      .filter(Boolean)
      .join('-') + '.png';
  const blob = await new Promise((r) => base.toBlob(r, 'image/png'));
  if (!blob) throw Error('Image export was interrupted. Please try again.');
  download(filename, blob, 'image/png');
}
$('saveView').onclick = () => exportView().catch(explain);

function arrangeTags() {
  if (!markers.length) return;
  const movable = [];
  for (const item of markers) {
    const p = item.point.clone().project(camera);
    const x = (width * (p.x + 1)) / 2,
      y = (height * (1 - p.y)) / 2;
    const hide = Math.abs(p.x) > 1 || Math.abs(p.y) > 1 || Math.abs(p.z) > 1;
    item.node.hidden = hide;
    if (item.leader) item.leader.hidden = true;
    if (hide) continue;
    if (!item.leader) {
      item.node.style.left = x + 'px';
      item.node.style.top = y + 'px';
      continue;
    }
    movable.push({ item, x, y });
  }
  const { top, bottom, rail } = margins();
  for (const a of movable) {
    a.w = a.item.node.offsetWidth;
    a.h = a.item.node.offsetHeight;
  }
  const boundary = measuring ? null : active?.boundary?.();
  let avoid;
  if (boundary) {
    const center = boundary.point.clone().project(camera);
    avoid = {
      x: (width * (1 + center.x)) / 2,
      y: (height * (1 - center.y)) / 2,
      r: (boundary.radius * width * camera.zoom) / (camera.right - camera.left),
    };
  }
  for (const { item, x, y, cx, cy } of placeLabels(movable, width - rail, height, top, bottom, avoid)) {
    item.node.style.left = cx + 'px';
    item.node.style.top = cy + 'px';
    item.position = [cx, cy];
    const n = Math.hypot(cx - x, cy - y);
    if (n < 8) continue;
    const style = item.leader.style;
    item.leader.hidden = false;
    style.left = x + 'px';
    style.top = y + 'px';
    style.width = n + 'px';
    style.transform = 'rotate(' + Math.atan2(cy - y, cx - x) + 'rad)';
  }
}

// Reuse the existing WebGL context and geometry. Copy only the rendered
// vehicle to the photo dialog. The local photograph stays in a 2D canvas.
export function visibleAssembly(id) {
  if (!showing(id)) throw Error('Wait for the selected assembly to finish loading.');
  return (active.families || library.families).values();
}

// The Grand Prix is a self-contained store. A user-requested geometry check
// or GLB save can share the same decode even on a system without WebGL.
export function grandPrixStudy() {
  return resource('gp97');
}

// Capture independent views with the same renderer and studio lighting.
// Frames own only temporary nodes. Their materials and buffers stay in the library.
export function projectPair(id, frames, bounds, angle, w, h) {
  if (!showing(id) || lost) throw Error('Open the 3D study before comparing builds.');
  const direction = angle ? viewDir(angle) : camera.position.clone().sub(controls.target).normalize();
  const right = unitY.clone().cross(direction).normalize();
  const up = direction.clone().cross(right).normalize();
  const frame = bounds(right, up);
  if (!frame) throw Error('No parts to compare.');
  const scale = 1.09 * Math.max((frame.right - frame.left) / w, (frame.top - frame.bottom) / h);
  const center = right.multiplyScalar((frame.left + frame.right) / 2)
    .addScaledVector(up, (frame.top + frame.bottom) / 2);
  const lens = new T.OrthographicCamera(-w/2*scale, w/2*scale, h/2*scale, -h/2*scale, 0.001, 40);
  lens.position.copy(center).addScaledVector(direction, 20);
  lens.lookAt(center);
  const size = renderer.getSize(new T.Vector2()), ratio = renderer.getPixelRatio();
  const studio = new T.Scene();
  studio.environment = scene.environment;
  studio.environmentIntensity = scene.environmentIntensity;
  for (const obj of scene.children) if (obj.isLight) studio.add(obj.clone());
  try {
    renderer.setDrawingBufferSize(w, h, 1);
    return frames.map((parts) => {
      studio.add(...parts);
      renderer.render(studio, lens);
      const canvas = document.createElement('canvas');
      canvas.width = w;
      canvas.height = h;
      canvas.getContext('2d').drawImage(renderer.domElement, 0, 0);
      studio.remove(...parts);
      return canvas;
    });
  } finally {
    renderer.setDrawingBufferSize(size.x, size.y, ratio);
    renderer.render(scene, camera);
  }
}

export function projectExterior(pose, target) {
  const detailed = showing('riviera') || showing('gp97') || showing('review');
  if (!detailed && (!active?.root || active.id !== 'exterior' || lost))
    throw Error('Reopen the 3D body before aligning a photo.');
  const lens = new T.PerspectiveCamera(pose.vfov, pose.aspect, 0.03, 300);
  lens.position.set(...pose.eye);
  lens.up.set(...pose.up);
  lens.lookAt(lens.position.clone().add(vec(...pose.direction)));
  const helpersVisible = helpers.visible;
  try {
    helpers.visible = false;
    if (detailed) active.assembled();
    library.floor.visible = false;
    if (!detailed)
      for (const group of active.root.children) {
        group.position.set(0, 0, 0);
        group.visible = true;
      }
    renderer.render(scene, lens);
    const ctx = target.getContext('2d');
    ctx.clearRect(0, 0, target.width, target.height);
    ctx.drawImage(renderer.domElement, 0, 0, target.width, target.height);
  } finally {
    helpers.visible = helpersVisible;
    active.update();
    renderer.render(scene, camera);
  }
}
