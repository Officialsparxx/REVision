/** Exercise the real GLB and the viewer's camera code without creating a renderer. */
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { Box3, Matrix4, OrthographicCamera, Raycaster, Vector2, Vector3 } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { directions, displayPart, frame } from '../engines/ls1/viewspace.js';

const root = process.argv[2];
if (!root) throw Error('Supply an LS1 study folder containing the checked GLB and section datums');
const glb = await readFile(join(root, 'LS1-F-body-study.glb'));
const { scene } = await new GLTFLoader().parseAsync(
  glb.buffer.slice(glb.byteOffset, glb.byteOffset + glb.byteLength),
  ''
);
const { parts } = JSON.parse(await readFile(join(root, 'step-checks.json'), 'utf8'));
const { points } = JSON.parse(await readFile(join(root, 'sections.json'), 'utf8'));
const meshes = new Map(
  scene.children.map((object) => [object.userData.id, { object, base: object.position.clone() }])
);
assert.equal(meshes.size, Object.keys(parts).length);
const camera = new OrthographicCamera(-1, 1, 1, -1, 0.01, 16);
const hideAllBut = (key) => (id) => id !== key;
const none = () => false;
let cases = 0;

function pose(hidden = none, spread = 0, measuring = false) {
  for (const [id, row] of meshes) {
    const group = parts[id].group;
    assert.equal(row.object.userData.group, group);
    displayPart(row, id, group, hidden(id), spread, measuring);
    assert.equal(row.object.visible, measuring || !hidden(id));
    const shift = row.object.position.distanceTo(row.base);
    if (measuring || spread === 0 || group === 'block') assert.equal(shift, 0);
    else assert(shift > 0 && shift < 0.55, id);
  }
}

// Use actual GLB positions and the final world-to-clip transform as the
// oracle. The viewer computes its limits in a different frame.
function check(view, width, height, measure = false) {
  const target = frame(camera, meshes, new Vector3(...directions[view]), width, height);
  assert(Math.abs(target.distanceTo(camera.position) - 3) < 1e-8);
  const box = new Box3(),
    p = new Vector3();
  const vp = new Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
  scene.traverseVisible((object) => {
    if (!object.isMesh) return;
    const mvp = new Matrix4().multiplyMatrices(vp, object.matrixWorld);
    const a = object.geometry.attributes.position;
    for (let i = 0; i < a.count; i++) box.expandByPoint(p.fromBufferAttribute(a, i).applyMatrix4(mvp));
  });
  assert(!box.isEmpty());
  assert(box.min.z > -1 && box.max.z < 1, 'depth clipping');
  const left = ((box.min.x + 1) * width) / 2,
    right = ((1 - box.max.x) * width) / 2;
  const above = ((1 - box.max.y) * height) / 2,
    below = ((1 + box.min.y) * height) / 2;
  assert(Math.abs(left - right) < 1e-4, 'framing drift');
  assert(
    left >= width * 0.044 && above >= Math.min(height * 0.298, 123) && below >= Math.min(height * 0.129, 51),
    'clipped at ' + view
  );
  assert(Math.max(1 - (left + right) / width, 1 - (above + below) / height) > 0.55, 'poor use of space');
  if (measure) {
    for (const point of points) {
      const [x, y, z] = point.positionMM;
      p.set(x, z, -y).multiplyScalar(0.001).project(camera);
      assert(Math.abs(p.x) < 1 && Math.abs(p.y) < 1 && Math.abs(p.z) < 1, point.id);
    }
  }
  cases++;
}

for (const view of Object.keys(directions)) {
  for (const [w, h] of [
    [1024, 778],
    [320, 420],
  ]) {
    pose();
    check(view, w, h);
    pose(none, 100);
    check(view, w, h);
    pose(hideAllBut('lh-rubber'), 74, true);
    check(view, w, h, true);
  }
}

for (const id of meshes.keys()) {
  pose(hideAllBut(id), 83);
  check('iso', 880, 652);
  const row = meshes.get(id);
  const ray = new Raycaster();
  // The center of an annular part may be empty. Pick a reproducible nearby ray.
  let hit = false;
  for (const dx of [0, 0.08, -0.24, 0.33, -0.46]) {
    for (const dy of [0, 0.1, -0.2, 0.3, -0.4, 0.5, -0.55]) {
      ray.setFromCamera(new Vector2(dx, dy), camera);
      const intersection = ray.intersectObject(row.object, true)[0];
      if (!intersection) continue;
      let obj = intersection.object;
      while (obj && !obj.userData.id) obj = obj.parent;
      assert.equal(obj?.userData.id, id);
      hit = true;
      break;
    }
    if (hit) break;
  }
  assert(hit, 'pick failed on ' + id);
}
pose();
check('iso', 1024, 778);
console.log(
  'Checked',
  cases,
  'camera frames,',
  meshes.size,
  'part picks and',
  points.length,
  'marker placements. No graphics context.'
);
