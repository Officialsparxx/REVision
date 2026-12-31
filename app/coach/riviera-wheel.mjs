import { Box3, BufferAttribute, BufferGeometry, Group, Mesh } from 'three';
import { pairId } from '../engines/assembly.mjs';
import { cabinRevision } from './riviera-cabin.mjs';
import { cabinSlots, slotMode } from './cabin-slots.mjs';

const wheelKey = 'all|cabin.wheel|inside';
// Original cabin 5 transfer. Two material batches cross the boundary
// between the wheel and the column. Never reuse these offsets on older packs.
const jacket = 13562;
const joints = 6040;
const rim = 5304;
export function supportsWheel(stock) {
  if (stock?.packId !== pairId || stock.cabin !== cabinRevision) return false;
  const rows = stock.entries.filter((r) => r.group === wheelKey);
  return (
    rows.length === 51 &&
    rows.every((r) => r.encoding === 'native-f32-v1') &&
    rows[0].mat === 'trim_leather' &&
    rows[0].n === jacket + 384 &&
    rows[1].mat === 'trim_welt' &&
    rows[1].n === joints + 3 * 384 &&
    rows[4].mat === 'trim_insert' &&
    rows[4].n === 480 &&
    rows[22].mat === 'ip_ivory' &&
    rows[23].cabinControl === 'wheelSeek'
  );
}

function tail(mesh, first) {
  const source = mesh.geometry;
  const geometry = new BufferGeometry();
  for (const [name, a] of Object.entries(source.attributes)) {
    const values = a.array.subarray(first * a.itemSize);
    geometry.setAttribute(name, new BufferAttribute(values, a.itemSize, a.normalized));
  }
  const faces = source.index.array;
  const kept = [];
  for (let i = 0; i < faces.length; i += 3) {
    const a = faces[i] - first,
      b = faces[i + 1] - first,
      c = faces[i + 2] - first;
    if (Math.max(a, b, c) < 0) continue;
    if (Math.min(a, b, c) < 0) throw Error('Column partition crosses a wheel triangle.');
    kept.push(a, b, c);
  }
  if (!kept.length) throw Error('Missing column patch.');
  geometry.setIndex(kept);
  geometry.userData.sourceEncoding = source.userData.sourceEncoding;
  return new Mesh(geometry, mesh.material);
}

const columns = new WeakMap();
function columnFor(wheel) {
  if (columns.has(wheel)) return columns.get(wheel);
  const parts = wheel.children;
  const leather = parts[0].geometry;
  leather.userData.rimBounds = new Box3().setFromArray(
    leather.attributes.position.array.subarray(0, 3 * rim)
  );
  const column = new Group();
  column.name = 'all|cabin.column|inside';
  // Keep the wheel's selection key so existing cockpit, stalk, ignition,
  // isolation and layer filters all apply equally to the retained column.
  column.userData = { ...wheel.userData, cabinColumn: true };
  column.add(tail(parts[0], jacket), tail(parts[1], joints));
  for (const mesh of parts.slice(4, 23)) column.add(mesh.clone());
  columns.set(wheel, column);
  return column;
}

export function cabinAssembly(families, cfg) {
  const column =
    cfg.separateWheel && slotMode(cfg, 'wheel') !== 'stock' ? columnFor(families.get(wheelKey)) : null;
  const slots = cabinSlots(families, cfg);
  if (!column) return slots;
  slots.families.set(column.name, column);
  // Only the local STL root owns disposable meshes. The column continues
  // to use the library's materials and original vertex buffers.
  const root = new Group().add(slots.root, column);
  return {
    ...slots,
    root,
    dispose() {
      // The cached column must not retain its former parent and private siblings.
      root.remove(column);
      slots.dispose();
    },
  };
}
