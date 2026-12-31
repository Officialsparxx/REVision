// Registration test using only the two hub centers, projected rim diameters
// and an approximate upright camera. No body landmark enters the search.
import assert from 'node:assert/strict';
import { cameraFit } from '../../../app/coach/camera.mjs';
import { gpBrochure, compareGrandPrixPhoto } from '../../../app/coach/grand-prix-photo.mjs';

function rim(study, axle) {
  const f = study.table.camera;
  const row = study.families
    .get('gp97|body|wheels.' + axle + '.wheel.L')
    .children.find((m) => m.name === 'alloy');
  const p = row.geometry.attributes.position.array;
  const lip = [];
  for (let j = 0; j < p.length; j += 3) {
    const x = 1000 * p[j],
      y = f.front - 1000 * p[j + 2],
      z = 1000 * p[j + 1];
    if (
      Math.abs(x - f.d[axle + 'Track'] / 2 - 85.55) < 0.001 &&
      Math.abs(Math.hypot(y - f[axle], z) - 218) < 0.001
    )
      lip.push([x, y, f.radius + z]);
  }
  // Original 144 segments with one duplicate vertex on the seam.
  assert.equal(lip.length, 145);
  return lip;
}

function diameters(rings, fit) {
  const out = [];
  for (const ring of rings) {
    let x0 = Infinity,
      x1 = -Infinity,
      y0 = Infinity,
      y1 = -Infinity;
    for (const position of ring) {
      const [x, y] = fit.project(position);
      x0 = Math.min(x0, x);
      x1 = Math.max(x1, x);
      y0 = Math.min(y0, y);
      y1 = Math.max(y1, y);
    }
    out.push(x1 - x0, y1 - y0);
  }
  return out;
}

function registration(study, expected) {
  const rings = ['front', 'rear'].map((axle) => rim(study, axle));
  let best = { score: Infinity };
  // 0.25 degree roll regularizer. The scan boundaries are the assumed frame.
  // This grid describes one plausible alignment. No lens metadata is available.
  for (let hfov = 8; hfov <= 27; hfov += 0.5)
    for (let yaw = 21; yaw <= 36; yaw += 0.25)
      for (let pitch = -1; pitch <= 1.5; pitch += 0.25) {
        const fit = cameraFit(study.table.camera, { ...gpBrochure, hfov, yaw, pitch });
        const sizes = diameters(rings, fit);
        const score = sizes.reduce(
          (s, v, k) => s + (v - gpBrochure.rimDiameters[k]) ** 2,
          (fit.roll / 0.25) ** 2
        );
        if (score < best.score) best = { score, sizes, hfov, yaw, pitch, roll: fit.roll };
      }
  for (const k of ['hfov', 'yaw', 'pitch']) assert.equal(best[k], gpBrochure[k], k);
  const f = study.table.camera;
  const solution = cameraFit(f, gpBrochure);
  const eye = [solution.origin[0], solution.origin[1] - f.front, solution.origin[2] - f.radius];
  assert(Math.abs(solution.focal - expected.focal) < 1e-6);
  for (const [key, values] of Object.entries({
    eye,
    right: solution.right,
    up: solution.up,
    forward: solution.forward,
  })) {
    values.forEach((v, k) => assert(Math.abs(v - expected[key][k]) < 1e-6));
  }
  return best;
}

export function photoChecks(study, view, cfg, proof) {
  const reference = registration(study, proof.measurements.doorEmblem.cameraUS97);
  const compare = () => compareGrandPrixPhoto(study.families.values(), study.table);
  const profile = compare();
  assert.equal(profile.rows.length, 31);
  assert.deepEqual(
    profile.borders.map((b) => b.rows.length),
    [19, 16]
  );
  const [windshield, backlight] = profile.borders;
  assert(Math.abs(windshield.rightmostDelta) < 1 && windshield.maxRow === 379);
  assert(windshield.maxAbsolute > 12 && windshield.maxAbsolute < 14 && backlight.maxAbsolute < 6);
  assert.deepEqual(
    profile.glass.map((g) => g.rows.length),
    [7, 6, 2]
  );
  // Regression of this particular surface and alignment, not a physical tolerance.
  assert(profile.medianAbsolute < 3.5 && profile.maxAbsolute < 9.6);
  assert(profile.sensitivity[0].noseDelta > 0 && profile.sensitivity[2].noseDelta < -40);
  for (const g of profile.glass) {
    assert(Math.abs(g.span - g.base + g.top) < 1e-9);
    assert(g.rows.every((r) => r.photoTop < r.photoBase && r.modelTop < r.modelBase));
  }
  const initial = { ...cfg };
  Object.assign(cfg, { only: 'doorRear.R', spread: 85, blade: 'service', hidden: new Set() });
  view.update();
  assert.deepEqual(compare(), profile);
  Object.assign(cfg, initial);
  view.update();
  return { reference, profile };
}
