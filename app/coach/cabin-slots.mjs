import {
  Box3,
  BufferAttribute,
  BufferGeometry,
  DoubleSide,
  Euler,
  Group,
  MathUtils,
  Mesh,
  MeshStandardMaterial,
  Quaternion,
  Vector3,
} from 'three';
import { xyz } from '../coordinates.mjs';
import { applyGrainUV, cabinParts, cabinVisible } from './riviera-cabin.mjs';
import { restBounds } from './cabin-pose.mjs';
import { groupKey, parentPart, separateTrim } from './riviera-trim.mjs';
import { swingFromAssembly } from './riviera-doors.mjs';

// Belts remain independent. A matched split wheel keeps its column separately.
const originalSlots = ['wheel', 'bucketL', 'bucketR', 'bench', 'bezel'];
export const slotIds = [...originalSlots, 'console', 'shifter', 'insertL', 'insertR', 'dashTrim'];
export const availableSlots = (cfg) => (cfg.separateTrim ? slotIds : originalSlots);
const names = {
  console: 'Center console',
  shifter: 'Floor shifter',
  insertL: 'Driver door insert',
  insertR: 'Passenger door insert',
  dashTrim: 'Dashboard trim',
  bezel: 'Center stack surround',
};
const motionFor = (cfg, id) => (id === 'bezel' && cfg.cabin95 ? 'cabin95.bezel' : 'cabin.' + parentPart(id));
export const slotVisible = (cfg, id) => !cfg.hidden.has('inside') && cabinVisible(motionFor(cfg, id), cfg);
export const slotView = (id) =>
  ({
    bucketL: 'seats',
    bucketR: 'seats',
    bench: 'rear',
    shifter: 'grip',
    insertL: 'doorL',
    insertR: 'doorR',
    dashTrim: 'dash',
    bezel: 'stack',
  })[id] ?? id;
export const slotMode = (cfg, id) => cfg.cabinSlots?.[id]?.mode ?? 'stock';
export const separateFascia = (cfg) =>
  cfg.separateTrim &&
  slotMode(cfg, 'dashTrim') === 'stock' &&
  (cfg.surfaces?.fascia?.type ?? 'stock') !== 'stock';
export const changedSlots = (cfg) =>
  slotIds.map((id) => ({ id, mode: slotMode(cfg, id) })).filter(({ mode }) => mode !== 'stock');
export const slotName = (cfg, id) =>
  id === 'wheel' && cfg.separateWheel ? 'Steering wheel' : (names[id] ?? cabinParts[id]);

export function selectedSlots(cfg) {
  return changedSlots(cfg).filter(({ id }) => slotVisible(cfg, id));
}

export function localSlot(source, align) {
  return {
    mode: 'local',
    source,
    align,
    position: [0, 0, 0],
    rotation: [0, 0, 0],
    color: '#58616c',
  };
}

// Preserve the STL vertices and winding, including coincident vertices on
// separate facets. Both the viewer and the indexed GLB use this same copy.
function localMesh({ points }) {
  const positions = new Float32Array(points.length);
  for (let i = 0; i < points.length; i += 3) {
    positions[i] = points[i] * 0.001;
    positions[i + 1] = points[i + 2] * 0.001;
    positions[i + 2] = -points[i + 1] * 0.001;
  }
  const count = positions.length / 3;
  const index = count > 65535 ? new Uint32Array(count) : new Uint16Array(count);
  for (let i = 0; i < count; i++) index[i] = i;
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(positions, 3));
  geometry.setIndex(new BufferAttribute(index, 1));
  geometry.computeVertexNormals();
  geometry.computeBoundingBox();
  const material = new MeshStandardMaterial({ side: DoubleSide, roughness: 0.63 });
  material.name = 'Local STL finish';
  return new Mesh(geometry, material);
}

// The stock vertices are already in the assembled car frame. Ignore display
// transforms, visibility and camera presets when taking the reference center.
function stockCenter(meshes) {
  const bounds = new Box3();
  for (const { geometry } of meshes) bounds.union(restBounds(geometry));
  return bounds.getCenter(new Vector3());
}

function placement(group, target, slot) {
  const mesh = localMesh(slot.source);
  group.add(mesh);
  const origin = mesh.geometry.boundingBox.getCenter(new Vector3());
  group.userData.slotUnit = slot.source.unit;
  function update(cfg) {
    // As in Parts layout, use fixed X, Y, Z rotations then translate.
    // Convert the quaternion's axis from vehicle XYZ to viewer X, Z, −Y.
    const q = new Quaternion().setFromEuler(new Euler(...slot.rotation.map(MathUtils.degToRad), 'ZYX'));
    group.quaternion.set(q.x, q.z, -q.y, q.w);
    group.position.copy(xyz(...slot.position));
    if (slot.align === 'center')
      group.position.add(target).sub(origin.clone().applyQuaternion(group.quaternion));
    group.userData.slotAlign = slot.align;
    group.userData.slotPose = {
      translation: group.position.toArray(),
      rotation: group.quaternion.toArray(),
    };
    // Store only the assembled placement. The door pose is display-only.
    if (group.userData.motion === 'cabin.doorL') swingFromAssembly(group, 1, cfg.doorL);
    if (group.userData.motion === 'cabin.doorR') swingFromAssembly(group, -1, cfg.doorR);
    mesh.material.color.set(slot.color);
  }
  return { mesh, update };
}

// The stage owns this temporary root and detaches it on release. Its children
// stand in for matching stock keys only in the active viewer's assembly map.
export function cabinSlots(stock, cfg) {
  const changes = changedSlots(cfg);
  const fascia = separateFascia(cfg);
  if (!changes.length && !fascia) return {};
  const root = new Group();
  const families = new Map(stock);
  if (changes.some(({ id }) => !availableSlots(cfg).includes(id)))
    throw Error('This cabin cannot separate the requested trim.');
  const trim = separateTrim(families, changes, fascia ? ['dashTrim'] : []);
  if (fascia) {
    // The cut creates a temporary geometry for this band. Match the
    // neighboring center veneer without touching the original hide UVs.
    for (const mesh of families.get(groupKey('dashTrim')).children)
      if (mesh.name === 'trim_insert') applyGrainUV(mesh.geometry, true);
  }
  for (const group of trim.split) root.add(group);
  const placements = [];
  for (const { id, mode } of changes) {
    const key = id === 'bezel' && cfg.cabin95 ? 'all|cabin95.bezel|inside' : groupKey(id);
    const original = families.get(key);
    if (!original?.children.length) throw Error('Missing stock cabin group · ' + id);
    const group = new Group();
    group.name = key;
    group.userData = { ...original.userData, cabinSlot: id, slotMode: mode };
    if (mode === 'local') {
      // The fixed column and stalk must not pull the center toward the dash.
      const split = id === 'wheel' && cfg.separateWheel;
      const first = original.children[0];
      const rim = split && first.geometry.userData.rimBounds;
      const target = rim ? rim.getCenter(new Vector3()) : stockCenter(split ? [first] : original.children);
      placements.push(placement(group, target, cfg.cabinSlots[id]));
    } else if (mode !== 'empty') throw Error('Unknown cabin part option.');
    families.set(key, group);
    root.add(group);
  }
  function update(pose = cfg) {
    trim.update();
    for (const part of placements) part.update(pose);
  }
  update();
  return {
    root,
    families,
    update,
    dispose() {
      trim.dispose();
      for (const { mesh } of placements) {
        mesh.geometry.dispose();
        mesh.material.dispose();
      }
    },
  };
}
