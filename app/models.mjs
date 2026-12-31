import * as T from 'three';
import { info, length } from './ui.mjs';
import { disposeObject, guideMaterial, xyz } from './stage.mjs';
import { datumLayout, dimNames } from './vehicles.mjs';

import { availableLayers } from './coach/detail-parts.mjs';
import { poseBody } from './coach/detail-motion.mjs';
import { cabinCaption, cabinSelection } from './coach/riviera-cabin.mjs';
import { cabinAssembly } from './coach/riviera-wheel.mjs';
import { selectedSlots, slotName } from './coach/cabin-slots.mjs';
import { surfaceLayers } from './coach/upholstery.mjs';
import { silverArrow } from './coach/silver-arrow.mjs';
import { paintOptions } from './library.mjs';
import { finishInfo, paintChoices } from './coach/finishes.mjs';
import { allNative } from './native-geometry.mjs';
import { bodyAccuracy, rivieraScale } from './accuracy.mjs';
export const frameLayers = {
  cradle: 'Cradle',
  perch: 'Mount seats',
  insulators: 'Insulators',
  footprints: 'Mount outlines',
  hydHard: 'Rack housing',
  boot: 'Rack boots',
  link: 'Tie rods',
  lines: 'Hard lines',
  feed: 'Hose guides',
  bar: 'Stabilizer bar',
  hub: 'Hub references',
};
export const body = { style: 'stock', paint: 3, finishYear: 1997, hood: 0, trunk: 0, doorL: 0, doorR: 0, spread: 0, hidden: new Set(), spoiler: true };
export const frame = { spread: 0, hidden: new Set() };
function resetPose(g) {
  g.position.set(0, 0, 0);
  g.quaternion.identity();
}
export function riviera(lib, shared = false, car) {
  const scale = rivieraScale(lib.families, car);
  const rivieraPaint = paintChoices(paintOptions, body);
  const slots = cabinAssembly(lib.families, body);
  const base = slots.families ?? lib.families;
  const marks = body.arrowDetails ? silverArrow(base, body) : null;
  const families = marks?.families ?? base;
  if (slots.root && marks) slots.root.add(marks.root);
  const surfaces = surfaceLayers(families, lib.families);
  function update(cfg = body) {
    lib.setPaint(cfg.paint, rivieraPaint);
    if (info.geometry.stock.cabin) lib.setCabin(cfg);
    surfaces.update(cfg);
    lib.floor.visible = !cfg.spread && !cabinSelection(cfg);
    poseBody(families.values(), info.geometry.stock, cfg, shared);
    slots.update?.(cfg);
  }
  return {
    ...slots,
    root: slots.root ?? marks?.root,
    families,
    dispose() {
      surfaces.dispose();
      marks?.dispose();
      slots.dispose?.();
    },
    shared,
    assess(assembled) {
      const cfg = assembled ? { ...body, hidden: new Set(), isolated: null } : body;
      const localParts = selectedSlots(cfg).some(({ mode }) => mode === 'local');
      return bodyAccuracy(cfg, shared, availableLayers(cfg, shared), scale, localParts);
    },
    interior: cabinSelection(body),
    // Focus on the installed opening. Its position stays fixed while the
    // panel moves, and the same geometry is used in Car and Body study.
    focusBounds(view) {
      const panel = view === 'hoodDetail' ? 'hood' : view === 'trunkDetail' ? 'deck' : null;
      if (!panel || body.spread || body.isolated) return null;
      const bounds = new T.Box3();
      for (const group of lib.families.values()) {
        if (!group.visible || group.userData.motion !== panel) continue;
        for (const mesh of group.children) {
          if (!mesh.geometry.boundingBox) mesh.geometry.computeBoundingBox();
          bounds.union(mesh.geometry.boundingBox);
        }
      }
      if (bounds.isEmpty()) return null;
      const span = bounds.getSize(new T.Vector3());
      return bounds.expandByScalar(span.x * 0.09);
    },
    assembled: () => update({ ...body, isolated: null, hidden: new Set(), spread: 0, hood: 0, trunk: 0, doorL: 0, doorR: 0 }),
    update,
    caption: () =>
      [
        body.style === 'stock' && allNative(info.geometry.stock) ? 'Original-resolution body' : '',
        body.style === 'stock' && body.frontPlate && !body.hidden.has('plate') ? 'Front display plate' : '',
        cabinCaption(body,shared),
        body.silverArrow ? '1999 Silver Arrow · appearance preview' : '',
        body.hood ? 'Hood ' + body.hood + '%' : '',
        body.trunk ? 'Trunk ' + body.trunk + '%' : '',
        body.doorL ? 'Left door ' + body.doorL + '% (illustrative)' : '',
        body.doorR ? 'Right door ' + body.doorR + '% (illustrative)' : '',
        body.paint >= paintOptions.length ? finishInfo(body).paint + ' (estimate)' : '',
        finishInfo(body)?.trim ? finishInfo(body).trim + ' (estimate)' : '',
        ...surfaces.caption(),
        ...selectedSlots(body).map(({ id, mode }) =>
          slotName(body, id) + (mode === 'local' ? ' · local STL' : ' · removed')),
        body.spread ? 'Separated ' + body.spread + '%' : '',
        body.isolated ? availableLayers(body, shared)[body.isolated] : body.hidden.size ? body.hidden.size + ' hidden layer(s)' : '',
      ]
        .filter(Boolean)
        .join('   /   '),
    lock: () => {
      if (body.spread) return 'Return to the assembled view to measure.';
      const open = [body.hood && 'hood', body.trunk && 'trunk', (body.doorL || body.doorR) && 'doors'].filter(Boolean);
      return open.length ? 'Close the ' + open.join(' and ') + ' to measure at design coordinates.' : '';
    },
  };
}
export function grandPrix(lib) {
  const offsets = {
    cradle: -0.28,
    bar: -0.09,
    perch: 0.13,
    insulators: 0.18,
    footprints: 0.24,
    hub: 0.02,
    hydHard: 0.45,
    boot: 0.45,
    link: 0.45,
    feed: 0.53,
    lines: 0.53,
  };
  return {
    update() {
      for (const g of lib.families.values()) {
        const { zone, piece } = g.userData;
        g.visible = zone === 'w02' && Object.hasOwn(frameLayers, piece) && !frame.hidden.has(piece);
        if (!g.visible) continue;
        resetPose(g);
        g.position.copy(xyz(0, 1458.292, -325.4266));
        g.position.y += (frame.spread * (offsets[piece] || 0)) / 100;
      }
    },
    caption: () => (frame.hidden.size ? frame.hidden.size + ' hidden layer(s)' : ''),
    lock: () => (frame.spread ? 'Reassemble the frame to measure.' : ''),
  };
}
export function dimensions(d) {
  const root = new T.Group(),
    data = datumLayout(d),
    tags = [];
  function edge(a, b, color) {
    const geo = new T.BufferGeometry().setFromPoints([xyz(...a), xyz(...b)]);
    root.add(new T.Line(geo, guideMaterial(color)));
  }
  if (data.body) {
    const a = -d.width / 2,
      b = -a,
      f = data.front,
      r = f + d.length,
      h = d.height || 0;
    const pts = [
      [a, f, 0],
      [b, f, 0],
      [b, r, 0],
      [a, r, 0],
    ];
    for (let i = 0; i < 4; i++) {
      const v = pts[i],
        w = pts[(i + 1) % 4],
        top = [v[0], v[1], h];
      edge(v, w, 'sub');
      if (h) {
        edge(v, top, 'sub');
        edge(top, [w[0], w[1], h], 'sub');
      }
    }
  }
  const size = Math.max(...Object.values(d)) * 0.0034;
  for (const { key, start, end, value, side } of data.shapes) {
    const color = side ? 'plot-a' : 'accent';
    edge(start, end, color);
    for (const p of [start, end]) {
      const m = new T.Mesh(
        new T.SphereGeometry(size * 0.001, 12, 8),
        guideMaterial(color, T.MeshBasicMaterial)
      );
      m.position.copy(xyz(...p));
      root.add(m);
    }
    tags.push([xyz(...start).lerp(xyz(...end), 0.5), key, value]);
  }
  return {
    root,
    dispose: () => disposeObject(root),
    lock: () => 'Individual dimensions only. Offsets between diagrams have no physical meaning.',
    labels: () => tags.map(([p, key, value]) => [p, dimNames[key] + ' ' + length(value, 1)]),
  };
}
