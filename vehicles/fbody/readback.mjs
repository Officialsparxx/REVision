/** Byte and scene checks shared by the offline inspection page and CPU-only tests. */
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

function require(ok, message) {
  if (!ok) throw Error(message);
}

export function decodeHeader(bytes) {
  const view = new DataView(bytes);
  const u = (offset) => view.getUint32(offset, true);
  require(u(0) === 0x46546c67 && u(4) === 2 && u(8) === bytes.byteLength, 'Unexpected GLB framing');
  const size = u(12);
  require(u(16) === 0x4e4f534a && size % 4 === 0, 'Expected a single aligned GLB header');
  const document = JSON.parse(new TextDecoder().decode(new Uint8Array(bytes, 20, size)));
  const start = size + 28;
  require(u(start - 4) === 0x004e4942 && u(start - 8) === bytes.byteLength - start, 'GLB binary length');
  require(document.buffers.length === 1 && !document.buffers[0].uri &&
    document.buffers[0].byteLength === bytes.byteLength - start, 'Require an embedded model');
  require(!document.images?.length && !document.extensionsRequired?.length, 'Unexpected external assets');
  return { document, start };
}

function equalTyped(source, target, key) {
  require(source.constructor === target.constructor && source.length === target.length, key + ' layout changed');
  for (let i = 0; i < source.length; ++i) {
    if (source[i] !== target[i]) throw Error(key + ' data changed at ' + i);
  }
}

export async function reopen(bytes, spec) {
  const { document: doc, start } = decodeHeader(bytes);
  const body = spec.kind === 'car';
  const engine = spec.kind === 'engine';
  require(body || engine || spec.kind === 'part', 'Unknown study kind');
  if (spec.kind === 'part') {
    const meta = doc.asset.extras;
    require(meta.hostTransform === null && !meta.placements && meta.assessment === spec.scope &&
      meta.frame === spec.frame && (meta.group ?? meta.comparison?.axle + 'Brake') === spec.key,
      'Unexpected reference, frame or installation');
    require(doc.meshes.length === spec.meshes && spec.instances === 1, 'Reference triangle set changed');
  }
  if (body) {
    const meta = doc.asset.extras;
    require(meta.vehicle.year === 2002 && meta.vehicle.model === 'Camaro' &&
      meta.vehicle.transmission === 'MM6 T56' && meta.assessment.confidence === 'Low', 'Application changed');
    for (const key of ['frontDisc', 'rearDisc', 'engine'])
      require(meta[key].hostTransform === null, key + ' has no installation survey');
  }
  const gltf = await new GLTFLoader().parseAsync(bytes, '');
  const objects = [];
  const used = new Set();
  const geometries = new Map();
  const scene = gltf.scene;
  scene.updateMatrixWorld(true);

  function array(i) {
    const a = doc.accessors[i];
    const v = doc.bufferViews[a.bufferView];
    const T = { 5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array }[a.componentType];
    const count = a.count * (a.type === 'SCALAR' ? 1 : 3);
    require(T && !a.sparse && !a.normalized && !v.byteStride && v.buffer === 0, 'Unexpected accessor');
    const offset = (v.byteOffset || 0) + (a.byteOffset || 0);
    require((a.byteOffset || 0) + count * T.BYTES_PER_ELEMENT <= v.byteLength, 'Accessor outside buffer view');
    return new T(bytes, start + offset, count);
  }

  function visit(node, index, section) {
    const source = doc.nodes[index];
    require(source && !used.has(index), 'Duplicate or missing node');
    used.add(index);
    if (!engine) {
      if (!body) require(!source.translation && !source.rotation, 'Unexpected part placement');
      require(!source.matrix && !source.scale, 'Unexpected model matrix');
      require(node.position.toArray().every((n, i) => n === (source.translation?.[i] ?? 0)), 'Shifted vehicle node');
      require(node.quaternion.toArray().every((n, i) => n === (source.rotation?.[i] ?? Number(i === 3))),
        'Rotated vehicle node');
    }
    if (source.mesh !== undefined) {
      const primitives = doc.meshes[source.mesh].primitives;
      const members = primitives.length === 1 ? [node] : node.children;
      require(members.length === primitives.length && !source.children?.length, 'Unexpected assembly hierarchy');
      if (engine) {
        require(source.matrix?.length === 16 && source.extras?.status === 'estimated',
          'Missing casting placement or status');
        require(source.matrix.every((v, i) => Math.abs(v - node.matrix.elements[i]) < 1e-9), 'Casting pose changed');
      }
      const previous = geometries.get(source.mesh);
      let triangles = 0;
      for (const [j, p] of primitives.entries()) {
        const { geometry } = members[j];
        require(members[j].isMesh && p.indices !== undefined && (p.mode ?? 4) === 4, 'Expected indexed triangles');
        if (previous) {
          require(geometry === previous[j], 'Shared geometry was duplicated');
        } else {
          equalTyped(array(p.attributes.POSITION), geometry.attributes.position.array, 'Position');
          equalTyped(array(p.attributes.NORMAL), geometry.attributes.normal.array, 'Normal');
          equalTyped(array(p.indices), geometry.index.array, 'Index');
        }
        triangles += geometry.index.count / 3;
      }
      if (!previous) geometries.set(source.mesh, members.map((m) => m.geometry));
      const label = source.extras?.label ?? source.name ?? doc.meshes[source.mesh].name;
      objects.push({ object: node, index, label, section, triangles });
      return;
    }
    const children = source.children ?? [];
    require(children.length === node.children.length, 'Hierarchy changed');
    children.forEach((i, j) => visit(node.children[j], i, section));
  }
  const roots = doc.scenes[doc.scene ?? 0].nodes;
  require(scene.children.length === roots.length, 'Missing scene root');
  for (const [j, index] of roots.entries()) {
    const group = body ? doc.nodes[index].name : engine ? 'engine' : spec.key;
    if (body) require(group === spec.sections[j].section, 'Mismatched body section');
    const first = objects.length;
    visit(scene.children[j], index, group);
    if (body) {
      const r = spec.sections[j];
      require(objects.slice(first).reduce((n, o) => n + o.triangles, 0) === r.triangles * r.instances,
        'Triangle count changed in ' + group);
    }
  }
  require(used.size === doc.nodes.length && geometries.size === doc.meshes.length, 'Orphan scene data');
  require(objects.reduce((n, p) => n + p.triangles, 0) === spec.sceneTriangles, 'Incorrect instance count');
  return { objects, scene };
}
