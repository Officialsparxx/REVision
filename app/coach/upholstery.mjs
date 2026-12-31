import { DataTexture, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping, SRGBColorSpace } from 'three';

export const surfaceZones = {
  seats: 'Seat upholstery',
  inserts: 'Door inserts',
  inlays: 'Console and dash inlays',
  fascia: 'Dashboard fascia',
};
export const materialNames = {
  stock: 'Stock',
  leather: 'Dyed leather',
  cloth: 'Woven cloth',
  vinyl: 'Smooth vinyl',
  wood: 'Tinted woodgrain',
  satin: 'Satin finish',
  metal: 'Satin metal',
  tile: 'Local texture',
};

// Limit substitutions to the leather seating surfaces, gathered door
// inserts and wood veneers. The same materials occur on other parts.
function zoneFor(group, mesh) {
  const { motion, cabinSlot } = group.userData;
  if (cabinSlot) return null;
  if (group.userData.cabinModule === 'dashTrim' && mesh.name === 'trim_insert') return 'fascia';
  if (
    ['cabin.bucketL', 'cabin.bucketR', 'cabin.bench'].includes(motion) &&
    ['trim_hide', 'trim_seat'].includes(mesh.name)
  )
    return 'seats';
  if (
    ['cabin.doorL', 'cabin.doorR'].includes(motion) &&
    mesh.name === 'trim_hide' &&
    mesh.geometry.attributes.position.count === 2808
  )
    return 'inserts';
  if (['cabin.console', 'cabin.bezel'].includes(motion) && mesh.name === 'ip_burl') return 'inlays';
  return null;
}

function texture(image, label) {
  const map = new DataTexture(image.rgba, image.width, image.height);
  map.name = label;
  map.userData.cabinPNG = image.png;
  map.wrapS = map.wrapT = RepeatWrapping;
  map.colorSpace = SRGBColorSpace;
  map.magFilter = LinearFilter;
  map.minFilter = LinearMipmapLinearFilter;
  map.generateMipmaps = true;
  map.needsUpdate = true;
  return map;
}

const roughness = {
  leather: 0.42,
  cloth: 0.92,
  vinyl: 0.26,
  wood: 0.24,
  satin: 0.48,
  metal: 0.31,
  tile: 0.65,
};

function currentLayer(zone, targets, choice, veneer) {
  const { type } = choice;
  const label = surfaceZones[zone] + ' · ' + materialNames[type];
  const map = type === 'cloth' || type === 'tile' ? texture(choice.image, label) : null;
  const finishes = new Map();
  for (const [mesh, original] of targets) {
    if (!finishes.has(original)) {
      const finish = original.clone();
      // Preserve the host's baked visibility shader when cloning a material.
      finish.onBeforeCompile = original.onBeforeCompile;
      finish.name = label;
      finish.userData.customSurface = { zone, type, evidence: 'Custom visual preview' };
      finish.map = type === 'wood' ? (original.map ?? veneer) : map;
      finish.normalMap = type === 'leather' ? original.normalMap : null;
      finish.metalness = type === 'metal' ? 0.84 : 0.02;
      finish.roughness = roughness[type];
      finishes.set(original, finish);
    }
    mesh.material = finishes.get(original);
  }
  return {
    choice,
    update() {
      for (const [original, finish] of finishes) {
        finish.color.set(choice.color);
        if (original.name === 'trim_hide' && zone === 'seats') finish.color.multiplyScalar(0.87);
      }
    },
    dispose() {
      for (const [mesh, original] of targets) mesh.material = original;
      for (const finish of finishes.values()) finish.dispose();
      map?.dispose();
    },
  };
}

// The selection owns every cloned material and private tile. Library materials
// and original UVs remain available when switching back to the stock finish.
export function surfaceLayers(families, stock = families) {
  const targets = Object.fromEntries(Object.keys(surfaceZones).map((key) => [key, []]));
  const veneer = stock.get('all|cabin.bezel|inside')?.children.find((m) => m.name === 'ip_burl')
    ?.material.map;
  for (const group of families.values()) {
    if (group.userData.piece !== 'inside') continue;
    for (const mesh of group.children) {
      const zone = zoneFor(group, mesh);
      if (zone) targets[zone].push([mesh, mesh.material, group]);
    }
  }
  const active = new Map();
  return {
    update(cfg) {
      for (const [zone, meshes] of Object.entries(targets)) {
        const choice = cfg.surfaces?.[zone];
        if (choice !== active.get(zone)?.choice) {
          active.get(zone)?.dispose();
          active.delete(zone);
          if (choice && choice.type !== 'stock' && meshes.length)
            active.set(zone, currentLayer(zone, meshes, choice, veneer));
        }
        active.get(zone)?.update();
      }
    },
    caption() {
      return Array.from(active, ([zone, { choice }]) =>
        targets[zone].some(([, , group]) => group.visible)
          ? surfaceZones[zone] + ' · ' + materialNames[choice.type]
          : ''
      );
    },
    dispose() {
      for (const layer of active.values()) layer.dispose();
      active.clear();
    },
  };
}
