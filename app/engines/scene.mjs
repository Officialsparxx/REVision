import * as T from 'three';
import { xyz } from '../coordinates.mjs';
import { engineAccuracy, exportRating } from '../accuracy.mjs';
import { exportSurfaces } from '../coach/detail-export.mjs';
import { partInfo } from './assembly.mjs';
import { transmissionInfo } from './driveline.mjs';
import { railCaption, railMarkers } from './rail-check.mjs';

export const cameraViews = ['service', 'axon', 'front', 'side', 'other', 'above', 'aft', 'rear', 'below'];

export function exportEngine(groups, inspection) {
  const { power, visible } = inspection;
  const { engine, meta, host, pulley } = power;
  const title = '1997 Riviera · ' + engine + (host ? ' bay study' : ' engine study');
  return exportSurfaces(
    groups,
    ({ zone, piece }) => {
      if (!zone.startsWith('s2.') || !visible.has(piece)) return null;
      return partInfo(power, piece);
    },
    {
      title,
      assessment: exportRating(engineAccuracy(inspection)),
      referenceEngine: engine,
      assembly: meta.packId,
      ...(power.transmission ? { referenceTransmission: transmissionInfo(power) } : {}),
      origin: meta.origin,
      ...(engine === 'L67' ? { pulleyStudyInches: meta.checks.pulley[pulley].inches } : {}),
      scope:
        'Open surfaces. Positions and bends are estimates. Physical fit and electrical pinouts are unverified.',
    }
  );
}

// The whole-engine bounding box has large empty corners at oblique angles.
// Bound each source mesh in the actual camera plane. The last two projected
// ranges are reusable while the separation slider changes only translations.
export function projectedEngine(groups, candidate = () => null) {
  const cache = new WeakMap();
  function ranges(geometry, x, y) {
    const old = cache.get(geometry);
    if (old?.x.equals(x) && old.y.equals(y)) return old;
    const pos = geometry.getAttribute('position').array;
    let left = Infinity,
      right = -Infinity,
      top = -Infinity,
      bottom = Infinity;
    for (let i = 0; i < pos.length; i += 3) {
      const px = pos[i],
        py = pos[i + 1],
        pz = pos[i + 2];
      const u = px * x.x + py * x.y + pz * x.z,
        v = px * y.x + py * y.y + pz * y.z;
      left = Math.min(left, u);
      right = Math.max(right, u);
      top = Math.max(top, v);
      bottom = Math.min(bottom, v);
    }
    const entry = { x: x.clone(), y: y.clone(), left, right, top, bottom };
    cache.set(geometry, entry);
    return entry;
  }
  return (x, y) => {
    let left = Infinity,
      right = -Infinity,
      top = -Infinity,
      bottom = Infinity;
    const extra = candidate();
    const all = extra ? [...groups.values()].concat(extra) : groups.values();
    for (const group of all) {
      if (!group.visible) continue;
      const dx = group.position.dot(x),
        dy = group.position.dot(y);
      // Project the source in its own axes when a conversion changes clocking.
      const inverse = group.quaternion && group.quaternion.w !== 1 ? group.quaternion.clone().invert() : null;
      const localX = inverse ? x.clone().applyQuaternion(inverse) : x;
      const localY = inverse ? y.clone().applyQuaternion(inverse) : y;
      for (const mesh of group.children) {
        if (!mesh.visible || !mesh.isMesh) continue;
        const p = ranges(mesh.geometry, localX, localY);
        left = Math.min(left, p.left + dx);
        right = Math.max(right, p.right + dx);
        bottom = Math.min(bottom, p.bottom + dy);
        top = Math.max(top, p.top + dy);
      }
    }
    return Number.isFinite(left) ? { left, right, top, bottom } : null;
  };
}

function placeEnginePart(group, power, piece, spread) {
  const pose = power.poses?.[piece];
  group.position.copy(xyz(...power.meta.components[piece].offset)).multiplyScalar(spread / 100);
  group.quaternion.identity();
  if (pose) {
    group.position.add(new T.Vector3(...pose.translation));
    if (pose.rotation) group.quaternion.fromArray(pose.rotation);
  }
  return group;
}

// Share buffers, materials and assembly transforms. The second build never
// joins the pickable scene or the set used for measurement and GLB export.
export function engineFrame(groups, { power, visible }, spread, render = false) {
  const frame = [];
  for (const original of groups) {
    const { zone, piece } = original.userData;
    if (!zone.startsWith('s2.') || !visible.has(piece)) continue;
    const group = render
      ? original.clone()
      : {
          position: new T.Vector3(),
          quaternion: new T.Quaternion(),
          children: original.children,
        };
    group.visible = true;
    frame.push(placeEnginePart(group, power, piece, spread));
  }
  if (frame.length !== visible.size) throw Error('Missing part in comparison view.');
  return frame;
}

export function engineScene(library, state, current, selectPart) {
  // Overlay only the selected part. Reuse source buffers without tinting a
  // shared material or changing the mass of assembled geometry in the GLB.
  const root = new T.Group();
  root.userData.omitBounds = true;
  const tint = (color, depthTest, opacity) =>
    new T.MeshBasicMaterial({
      color,
      depthTest,
      depthWrite: false,
      toneMapped: false,
      opacity,
      transparent: true,
      polygonOffset: true,
      polygonOffsetFactor: -2,
      polygonOffsetUnits: -2,
    });
  const highlight = tint(0xfa9c3c, true, 0.37),
    trace = tint(0xff912e, false, 0.84);
  let markers;
  library.floor.visible = false;
  function update() {
    const { power, visible } = current();
    root.clear();
    markers?.dispose();
    markers =
      state.system === 'railCheck' && !state.spread && power.review
        ? railMarkers(power.review, visible)
        : null;
    if (markers) root.add(markers.group);
    const draft = state.design;
    root.userData.omitBounds = !draft;
    const { routes } = power.meta;
    for (const g of library.families.values()) {
      const { zone, piece } = g.userData;
      g.visible = zone.startsWith('s2.') && visible.has(piece);
      if (!g.visible) continue;
      placeEnginePart(g, power, piece, state.spread);
      if (piece !== state.part) continue;
      if (draft) {
        const { candidate, index } = draft;
        g.visible = draft.reference;
        candidate.group.position.copy(g.position);
        candidate.marker.position.copy(xyz(...candidate.curve[index])).add(g.position);
        root.add(candidate.group, candidate.marker);
        continue;
      }
      if (visible.size === 1) continue;
      const material = routes[piece] ? trace : highlight;
      for (const item of g.children) {
        const mark = new T.Mesh(item.geometry, material);
        mark.position.copy(g.position);
        mark.quaternion.copy(g.quaternion);
        mark.userData.unpickable = true;
        mark.renderOrder = 20;
        root.add(mark);
      }
    }
  }
  return {
    root,
    update,
    assess: () => engineAccuracy(current(), state.design),
    projectedBounds: projectedEngine(library.families, () => {
      const peer = current().peer;
      return peer
        ? engineFrame(library.families.values(), peer, state.spread)
        : state.design?.candidate.group;
    }),
    caption() {
      const { power, visible, label } = current();
      const name = power.meta.components[state.part]?.name || label;
      return [
        state.design ? name + ' · Local route' : name,
        visible.size + ' parts',
        state.spread ? 'Separated ' + state.spread + '%' : '',
        state.system === 'railCheck' && state.focus === 'context' && power.review
          ? railCaption(power.review, state.spread)
          : '',
        power.comparison ? 'Visual concept · unverified' : state.bay ? 'Riviera bay' : 'Engine only',
      ]
        .filter(Boolean)
        .join(' / ');
    },
    pick(mesh) {
      if (!state.design) selectPart(mesh?.parent?.userData?.piece || '');
    },
    labels() {
      const { meta } = current().power;
      const line = meta.routes[state.part];
      if (!state.labels || !line || state.spread) return [];
      return line.ends.map((key, i) => {
        const p = meta.ports[key];
        return [xyz(...p.xyz), (i ? 'B' : 'A') + ' · ' + p.name];
      });
    },
    lock: () =>
      state.design
        ? 'Close the local route to measure the reference.'
        : state.spread
          ? 'Reassemble the engine before measuring.'
          : '',
    dispose() {
      if (current().power.poses) {
        for (const g of library.families.values()) {
          if (!g.userData.zone.startsWith('s2.')) continue;
          g.position.set(0, 0, 0);
          g.quaternion.identity();
        }
      }
      root.clear();
      markers?.dispose();
      trace.dispose();
      highlight.dispose();
    },
  };
}
