import {
  Curve,
  Group,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  SphereGeometry,
  TubeGeometry,
  Vector3,
} from 'three';
import { xyz } from '../coordinates.mjs';
import { exportRating, routeAccuracy } from '../accuracy.mjs';
import { exportSurfaces } from '../coach/detail-export.mjs';
import { deform, totalMM } from './paths.mjs';

// One ring per original sample keeps every frozen location exact. A second
// interpolation through the points would change the original centerline.
class RouteCurve extends Curve {
  constructor(points) {
    super();
    this.points = points.map((p) => xyz(...p));
    this.last = points.length - 1;
  }
  getPointAt(t, out = new Vector3()) {
    return out.copy(this.points[Math.round(t * this.last)]);
  }
  getTangentAt(t, out = new Vector3()) {
    const i = Math.round(t * this.last);
    const a = this.points[Math.max(0, i - 1)],
      b = this.points[Math.min(i + 1, this.last)];
    if (a.distanceToSquared(b) < 1e-14) throw Error('The path doubles back on itself. Move the bend.');
    return out.subVectors(b, a).normalize();
  }
}

export function buildCandidate(route, data) {
  const curve = deform(route, data.changes);
  const geometry = new TubeGeometry(new RouteCurve(curve), curve.length - 1, data.odMM * 0.0005, 32, false);
  const material = new MeshStandardMaterial({
    color: 0x00c9d9,
    roughness: 0.38,
    metalness: 0.14,
    emissive: 0x007780,
    emissiveIntensity: 0.33,
    polygonOffset: true,
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -1,
  });
  const skin = new Mesh(geometry, material);
  material.name = 'Local path study';
  skin.name = 'Outer envelope';
  skin.userData.unpickable = true;
  const group = new Group();
  group.name = 'local.route.' + data.id;
  group.add(skin);
  const marker = new Mesh(
    new SphereGeometry(Math.max(0.005, data.odMM * 0.00079), 20, 16),
    new MeshBasicMaterial({
      color: 0xffffc7,
      depthTest: false,
      toneMapped: false,
      transparent: true,
      opacity: 0.97,
    })
  );
  marker.renderOrder = 50;
  marker.userData.unpickable = true;
  marker.userData.omitBounds = true;
  return {
    group,
    marker,
    curve,
    data,
    length: totalMM(curve),
    dispose() {
      group.removeFromParent();
      marker.removeFromParent();
      for (const mesh of [skin, marker]) {
        mesh.geometry.dispose();
        mesh.material.dispose();
      }
    },
  };
}

export function exportCandidate(candidate) {
  const { group, data, length } = candidate;
  return exportSurfaces(
    [group],
    () => ({
      layer: 'Private route study',
      name: data.id + ' · OD envelope',
      extras: {
        part: data.id,
        odMM: data.odMM,
        centerlineMM: length,
        ends: data.source.ends,
        changes: data.changes,
      },
    }),
    {
      title: data.engine + ' · Local path study',
      assessment: exportRating(routeAccuracy),
      assembly: data.model,
      origin: 'Pavement at axle midpoint',
      scope: 'Unverified open outer envelope. No fittings, clips, bore or bend validation. Local experiment.',
    }
  );
}
