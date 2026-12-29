import * as T from 'three';
import { disposeObject, guideMaterial, xyz } from './stage.mjs';
import { info, length } from './ui.mjs';
import { cadMesh } from './mesh.mjs';
import { plateGeometry } from './plate-mesh.mjs';
import { locate, meshKey, patternOrigins } from './layout-core.mjs';
import { matches } from './wheel.mjs';

const { hardware, hub } = info;
function geometry(layer, buffer, files, selected) {
  const src = layer.source;
  if (src.kind === 'catalog') {
    const part = hardware.parts.find((p) => p.id === src.id);
    return cadMesh(part, buffer, selected ? 0xb6cada : 0xa0aaa9);
  }
  if (src.kind === 'plate') {
    return new T.Mesh(plateGeometry(src),
      new T.MeshStandardMaterial({color: selected ? 0xd39960 : 0x879caf, metalness:0.62, roughness:0.35}));
  }
  const record = files.get(meshKey(src));
  if (!record) return null;
  const shape = new T.BufferGeometry();
  shape.setAttribute('position', new T.BufferAttribute(record.points, 3));
  shape.computeVertexNormals();
  return new T.Mesh(
    shape,
    new T.MeshStandardMaterial({
      color: selected ? 0x248b80 : 0x6e7f91,
      roughness: 0.49,
      metalness: 0.32,
      side: T.DoubleSide,
    })
  );
}
const point = (r, a) => new T.Vector3(r * Math.cos(a), r * Math.sin(a), 0);
function ring(radius, color) {
  const vertices = Array.from({ length: 192 }, (_, i) => point(radius, (i * Math.PI) / 96));
  return new T.LineLoop(new T.BufferGeometry().setFromPoints(vertices), guideMaterial(color));
}
function guides(layer, wheel) {
  const group = new T.Group(),
    lines = [];
  const r = layer.pcd / 2;
  const segment = (a, b) => lines.push(new T.Vector3(...a), new T.Vector3(...b));
  const cross = (x, y, s) => {
    segment([x - s, y, 0], [x + s, y, 0]);
    segment([x, y - s, 0], [x, y + s, 0]);
  };
  cross(0, 0, r * 0.083);
  group.add(ring(r, 'plot-a'));
  for (const [x, y] of patternOrigins(layer)) {
    segment([x * 0.16, y * 0.16, 0], [x * 1.07, y * 1.07, 0]);
    cross(x, y, r * 0.079);
  }
  if (wheel) {
    group.add(ring(hub.flange / 2, 'sub'), ring(hub.wheelPilot / 2, 'plot-b'));
  }
  group.add(new T.LineSegments(new T.BufferGeometry().setFromPoints(lines), guideMaterial('sub')));
  return group;
}
export function layoutView(state, buffer) {
  const { data, files, selected } = state;
  const root = new T.Group(),
    items = [],
    labels = [];
  const draft = data.layers[selected];
  const wheel = matches(draft, data.vehicle, hub);
  const lift = new T.Group(),
    construction = new T.Group();
  let boundary = null;
  root.rotation.x = -Math.PI / 2;
  root.scale.setScalar(0.001);
  root.add(lift, construction);
  let offset = 0;
  for (let i = 0; i < data.layers.length; i++) {
    const item = data.layers[i];
    if (!item.visible || (state.isolated && i !== selected)) continue;
    const obj = geometry(item, buffer, files, i === selected);
    if (!obj) continue;
    const frame = new T.Group();
    // Three's intrinsic ZYX gives the same matrix as fixed X, then Y, then Z.
    frame.rotation.set(...item.rotation.map(T.MathUtils.degToRad), 'ZYX');
    frame.position.set(...item.position);
    lift.add(frame);
    const origins = patternOrigins(item);
    const copies = origins.map((_, j) => (j ? obj.clone() : obj));
    for (const c of copies) frame.add(c);
    obj.geometry.computeBoundingBox();
    const size = obj.geometry.boundingBox.getSize(new T.Vector3()).length();
    items.push({ frame, copies, origins, offset, base: item.position });
    offset += Math.max(size, item.pcd * 0.45) * 1.2;
    if (i === selected && item.count > 1) {
      const guide = guides(item, wheel);
      guide.rotation.copy(frame.rotation);
      guide.position.copy(frame.position);
      construction.add(guide);
      const r = wheel ? hub.flange / 2 : item.pcd / 2 + size / 2;
      boundary = { point: xyz(...item.position), radius: r / 1000 };
      const tag = (r, a, s) => labels.push([xyz(...locate(item, point(r, a).toArray())), s]);
      tag(item.pcd / 2, Math.PI / 4, item.count + ' × ' + length(item.pcd, 3));
      if (wheel) {
        tag(hub.wheelPilot / 2, Math.PI * 1.1, 'Pilot Ø ' + length(hub.wheelPilot, 3));
        tag(hub.flange / 2, Math.PI * 0.745, 'Flange Ø ' + length(hub.flange, 3));
      }
    }
  }
  function update() {
    const fraction = state.spread / 100;
    construction.visible = state.guides && !fraction;
    for (const { frame, copies, origins, offset, base } of items) {
      frame.position.z = base[2] + fraction * offset;
      for (let j = 0; j < copies.length; j++)
        copies[j].position.set(...origins[j]).multiplyScalar(1 + 0.55 * fraction);
    }
  }
  return {
    root,
    update,
    boundary: () => (construction.visible ? boundary : null),
    dispose: () => disposeObject(root),
    labels: () => (construction.visible ? labels : []),
    lock: () => (state.spread ? 'Reassemble the layout to measure.' : ''),
    caption: () => (state.spread ? 'Display separation ' + state.spread + '%' : 'Relative placement only'),
  };
}
