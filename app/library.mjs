// Materials and packing match the original millimetre vehicle studies.
// File axes are already encoded in Three's frame by the geometry exporter.
import * as T from 'three';
import { geometryRowBytes, nativeSurface, readNative } from './native-geometry.mjs';
import { applyCabinFinish, cabinSurface, cabinTextures, hasTape, validateCabin } from './coach/riviera-cabin.mjs';
import { applyReceiver, knobNames } from './coach/delco.mjs';
import { applyClimate } from './coach/comfort.mjs';
import { applyStorage } from './coach/console-storage.mjs';
const V = (...args) => new T.Vector3(...args);
export const paintOptions = [
  ['Silver', '#b4c0cb', [0.425, 0.477, 0.546], 0.704, 0.265],
  ['Green', '#275257', [0.029, 0.105, 0.106], 0.63, 0.241],
  ['Red', '#992133', [0.337, 0.015, 0.035], 0.54, 0.235],
  ['Sapphire', '#162d53', [0.012, 0.027, 0.075], 0.64, 0.218],
  ['White', '#e5e0d7', [0.787, 0.756, 0.679], 0.23, 0.31],
];

export function makeLibrary(renderer, scene) {
  let floor;
  function studio() {
    // Broad overhead daylight, dark horizon and narrow studio cards produce
    // moving highlights on the sheet metal and polished grille as the car turns.
    const w = 768,
      h = 384,
      tex = new Float32Array(w * h * 4);
    const band = (x, lo, hi, width) => Math.max(0, Math.min(1, (x - lo) / width, (hi - x) / width));
    for (let j = 0; j < h; j++) {
      const a = (j / h - 0.5) * Math.PI,
        y = Math.sin(a),
        r = Math.cos(a);
      for (let i = 0; i < w; i++) {
        const az = (i / w - 0.5) * Math.PI * 2,
          x = Math.cos(az) * r,
          z = Math.sin(az) * r;
        const edge = y + 0.08 * z - 0.08 * x;
        let l = y < 0 ? 0.16 + 0.22 * -y : 0.32 + 0.67 * y;
        l *= 1 - 0.93 * band(edge, -0.185, 0.14, 0.05);
        l += 2.5 * band(y, 0.225, 0.384, 0.025) * band(Math.abs(x), 0.36, 1.09, 0.07);
        l += 0.9 * band(edge, 0.12, 0.17, 0.012);
        if (y > 0.02) {
          const xx = x / y,
            zz = z / y;
          l += 5.55 * band(xx, -0.77, -0.32, 0.054) * band(zz, -2.6, 1.6, 0.125);
          l += 2.15 * band(xx, 0.48, 1.21, 0.075) * band(zz, -0.6, 3.0, 0.075);
          l += 1.35 * band(zz, -1.65, -1.35, 0.06) * band(xx, -2.96, 2.64, 0.055);
          l += 0.97 * band(zz, 1.94, 2.66, 0.089) * band(xx, -1.3, 0.84, 0.063);
        }
        l += 2.6 * band(x + 0.04 * y, 0.964, 1.084, 0.015) * band(y, 0.072, 0.414, 0.02);
        const at = (j * w + i) * 4;
        tex[at] = l * (0.93 + 0.09 * z);
        tex[at + 1] = l;
        tex[at + 2] = l * (1.065 - 0.067 * z);
        tex[at + 3] = 1;
      }
    }
    const image = new T.DataTexture(tex, w, h, T.RGBAFormat, T.FloatType);
    image.mapping = T.EquirectangularReflectionMapping;
    image.needsUpdate = true;
    const pm = new T.PMREMGenerator(renderer);
    const sceneMap = pm.fromEquirectangular(image);
    scene.environment = sceneMap.texture;
    scene.environmentIntensity = 0.805;
    pm.dispose();
    image.dispose();
    function area(pos, power, color) {
      const a = new T.DirectionalLight(color, power);
      a.position.copy(V(...pos));
      scene.add(a);
    }
    area([-3, 6, 4], 1.5, 0xfff4e6);
    area([5, 3, -2], 1.03, 0xe6efff);
    scene.add(new T.HemisphereLight(0xe9f1ff, 0xe8e3e0, 0.34));
    const w2 = 384,
      h2 = 768,
      mask = new Uint8Array(w2 * h2 * 4);
    for (let j = 0; j < h2; j++)
      for (let i = 0; i < w2; i++) {
        const x = Math.abs((i / w2 - 0.5) * 5),
          y = Math.abs((j / h2 - 0.5) * 9);
        const soft = Math.exp(-1.1 * ((x / 1.025) ** 3 + (y / 2.69) ** 5));
        const close = Math.exp(-1.3 * ((x / 0.92) ** 7 + (y / 2.19) ** 10));
        const tyre = Math.exp(-1.75 * (((x - 0.794) / 0.185) ** 2 + ((y - 1.445) / 0.254) ** 2));
        const a = Math.min(0.92, 0.47 * soft + 0.32 * close + 0.61 * tyre);
        mask[(j * w2 + i) * 4 + 3] = Math.round(a * 255);
      }
    const map = new T.DataTexture(mask, w2, h2, T.RGBAFormat);
    map.needsUpdate = true;
    map.magFilter = T.LinearFilter;
    map.minFilter = T.LinearFilter;
    floor = new T.Mesh(
      new T.PlaneGeometry(5, 9),
      new T.MeshBasicMaterial({ map, transparent: true, opacity: 1, depthWrite: false, toneMapped: false })
    );
    floor.rotation.x = -Math.PI * 0.5;
    floor.position.y = -0.001;
    floor.renderOrder = -10;
    scene.add(floor);
  }

  studio();
  floor.visible = false;
  return {...makeAssetStore(scene),floor};
}

// Quantization can collapse narrow faces. Older assets also contain
// duplicate triangles, including reversed copies which Blender drops.
// Work on the exact packed grid and retain the first winding. Use a linked
// list per smallest vertex so this stays linear in storage even on large parts.
export function cleanSurface(p,tri){
  const count=p.length/3;
  const first=new Int32Array(count).fill(-1),next=new Int32Array(tri.length/3);
  const Index=count<=65535?Uint16Array:Uint32Array;
  const kept=new Index(tri.length);
  let used=0;
  outer: for(let i=0;i<tri.length;i+=3){
    const a=tri[i],b=tri[i+1],c=tri[i+2];
    const x=3*a,y=3*b,z=3*c;
    const ux=p[y]-p[x],uy=p[y+1]-p[x+1],uz=p[y+2]-p[x+2];
    const vx=p[z]-p[x],vy=p[z+1]-p[x+1],vz=p[z+2]-p[x+2];
    if(uy*vz===uz*vy&&uz*vx===ux*vz&&ux*vy===uy*vx)continue;
    const low=Math.min(a,b,c),high=Math.max(a,b,c),sum=a+b+c;
    for(let at=first[low];at>=0;at=next[at]){
      const j=3*at;
      if(kept[j]+kept[j+1]+kept[j+2]===sum&&Math.max(kept[j],kept[j+1],kept[j+2])===high)continue outer;
    }
    next[used]=first[low];first[low]=used;
    const k=3*used++;
    kept[k]=a;kept[k+1]=b;kept[k+2]=c;
  }
  return kept.subarray(0,used*3);
}

// Also used in offline geometry validation and Blender export. The same
// decoder and material settings are used whether or not a GPU is present.
export function makeAssetStore(scene=null){
  const materials = new Map(),
    families = new Map(),
    settings = { palette: {} };
  function family(key) {
    if (!families.has(key)) {
      const [zone, motion, piece] = key.split('|');
      const node = new T.Group();
      node.name = key;
      node.visible = false;
      node.userData = { zone, motion, piece };
      scene?.add(node);
      families.set(key, node);
    }
    return families.get(key);
  }
  const opacity = {
    solar: 0.57,
    clear: 0.28,
    outerlens: 0.2,
    lenscut: 0.22,
    prism: 0.26,
    polish: 0.88,
    facet: 0.52,
    candy: 0.48,
    citrine: 0.58,
    carmine: 0.45,
    ice: 0.41,
    bulbGlass: 0.31,
    tint: 0.48,
    smoke: 0.38,
    dialglass: 0.18,
    gpLens: 0.17,
  };
  function material(key) {
    if (materials.has(key)) return materials.get(key);
    if (key === 'impact') {
      const m = new T.MeshBasicMaterial({
        color: '#ff4b20',
        side: T.DoubleSide,
        transparent: true,
        toneMapped: false,
        depthTest: true,
        depthWrite: false,
        polygonOffset: true,
        polygonOffsetFactor: -2.5,
        polygonOffsetUnits: -140,
        opacity: 0.91,
      });
      m.forceSinglePass = true;
      materials.set(key, m);
      return m;
    }
    let [color, metalness, roughness] = settings.palette[key];
    const a = key.startsWith('review.') ? settings.palette[key][3] : opacity[key] ?? 1;
    if (key === 'solar') {
      color = [0.012, 0.031, 0.042];
      roughness = 0.178;
      metalness = 0.3;
    }
    if (key === 'tire') color = [0.021, 0.024, 0.027];
    if (key === 'chrome') roughness = 0.183;
    if (key === 'signal' || key === 'amberprism' || key === 'ridged' || key === 'citrine')
      color = [0.74, 0.146, 0.004];
    if (key === 'louver') {
      color = [0.03, 0.038, 0.041];
      metalness = 0.56;
    }
    const params = {
      color: new T.Color(...color),
      metalness,
      roughness: Math.max(roughness, 0.115),
      side: T.DoubleSide,
      opacity: a,
      transparent: a !== 1,
      depthWrite: a === 1,
    };
    let m;
    if (key === 'paint' || key === 'review.pearl')
      m = new T.MeshPhysicalMaterial({ ...params, clearcoat: 0.51, clearcoatRoughness: 0.16 });
    else if (key === 'liner')
      m = new T.MeshLambertMaterial({ color: new T.Color(0.009, 0.012, 0.015), side: T.DoubleSide });
    else m = new T.MeshStandardMaterial(params);
    if (key === 'ip_phosphor' || key === 'ip_clockOnly' || key === 'ip_amberText' || key === 'ip_ivory') {
      m.emissive.copy(m.color);
      m.emissiveIntensity = key === 'ip_ivory' ? 0.16 : 0.87;
    }
    m.name = key;
    m.forceSinglePass = true;
    // Local occlusion darkens recesses and contact areas, including specular
    // contributions in the engine bay. Do not let it alter glass transparency.
    m.onBeforeCompile = (shader) => {
      shader.vertexShader =
        'attribute float visibility;\nvarying float vLight;\n' +
        shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvLight=visibility;');
      shader.fragmentShader =
        'varying float vLight;\n' +
        shader.fragmentShader.replace(
          '#include <opaque_fragment>',
          'outgoingLight*=0.115+0.885*min(1.0,vLight*1.04);\n#include <opaque_fragment>'
        );
    };
    materials.set(key, m);
    return m;
  }
  function decodeGrid(i, meta, buffer) {
    const positions = new Float32Array(meta.n * 3),
      normals = new Float32Array(meta.n * 3);
    const p = new Int16Array(buffer, i, meta.n * 3);
    i += p.byteLength;
    const n = new Int16Array(buffer, i, meta.n * 3);
    i += n.byteLength;
    const tri = new Uint32Array(buffer, i, meta.t * 3);
    i += tri.byteLength;
    const ao = new Uint8Array(buffer, i, meta.n);
    i += Math.ceil(meta.n / 4) * 4;
    for (let a = 0; a < 3; a++) {
      let v = 0,
        N = 0;
      for (let j = a; j < p.length; j += 3) {
        v = ((v + p[j]) << 16) >> 16;
        N += n[j];
        p[j]=v;
        positions[j] = v * 0.0001;
        normals[j] = N / 2047;
      }
      let ix = 0;
      for (let j = a; j < tri.length; j += 3) {
        ix = (ix + tri[j]) >>> 0;
        if (ix >= meta.n) throw Error('Preview index error');
        tri[j] = ix;
      }
    }
    return { positions, normals, index: cleanSurface(p,tri), ao, end: i };
  }
  function metres(points) {
    const positions = points instanceof Float32Array ? points : new Float32Array(points.length);
    for (let k = 0; k < points.length; k++) positions[k] = points[k] * 0.001;
    return positions;
  }
  function decodeOriginal(i, meta, buffer, authored, place) {
    const { points, faces, ao, end } = readNative(buffer, i, meta);
    const frameSize = 3 * meta.n;
    const rest = points.subarray(0, frameSize);
    // This is an installation datum applied to a freshly decoded row.
    // Never use the scene transform, camera position or exploded pose.
    const zeroArea = place?.(meta, rest) ?? 0;
    const corner = meta.shading === 'corner';
    // Independent section boundaries have matching authored normals. Recomputing
    // them from half a neighborhood would leave a lighting seam at every cut.
    const { normals, triangles } = authored
      ? { normals: new Float32Array(authored), triangles: faces }
      : nativeSurface(rest, faces, meta.corners, corner);
    const index = cleanSurface(rest, triangles);
    if (authored && index.length !== faces.length) throw Error('Incomplete authored surface.');
    if (place && index.length + 3 * zeroArea !== triangles.length) throw Error('Incomplete assembly surface.');
    let poses;
    if (meta.positionFrames > 1) {
      if (meta.group !== 'all|01Y|other') throw Error('Unknown surface animation.');
      poses = { position: [], normal: [] };
      for (let offset = frameSize; offset < points.length; offset += frameSize) {
        const frame = points.subarray(offset, offset + frameSize);
        const surface = nativeSurface(frame, faces, meta.corners, corner);
        poses.position.push(new T.BufferAttribute(metres(frame), 3));
        poses.normal.push(new T.BufferAttribute(surface.normals, 3));
      }
    }
    // Measure in native units before conversion. Retain only six extrema per
    // row for original-resolution assets with separately authored normals.
    const sourceBounds = authored || place ? new T.Box3().setFromArray(rest) : null;
    return { positions: metres(rest), normals, index, ao, end, poses, sourceBounds };
  }
  function decode(i, meta, buffer, authored, place) {
    if (i + geometryRowBytes(meta) > buffer.byteLength) throw Error('Truncated geometry row.');
    const { positions, normals, index, ao, end, poses, sourceBounds } =
      meta.encoding === undefined ? decodeGrid(i, meta, buffer) : decodeOriginal(i, meta, buffer, authored, place);
    if(!index.length)return end;
    const geo = new T.BufferGeometry();
    if (poses) geo.morphAttributes = poses;
    if (meta.encoding) geo.userData.sourceEncoding = meta.encoding;
    if (sourceBounds) geo.userData.sourceBounds = sourceBounds;
    geo.setAttribute('position', new T.BufferAttribute(positions, 3));
    geo.setAttribute('normal', new T.BufferAttribute(normals, 3));
    geo.setAttribute('visibility', new T.BufferAttribute(ao.slice(), 1, true));
    geo.setIndex(new T.BufferAttribute(index, 1));
    const m = material(meta.mat);
    if (/\|cabin(?:95t?)?\./.test(meta.group)) cabinSurface(geo,m,settings.cabin);
    const mesh = new T.Mesh(geo, m);
    mesh.name = meta.mat;
    if (meta.storageControl) mesh.userData.storageControl = meta.storageControl;
    if (['all|cabin.radio|inside', 'all|cabin.climate|inside', 'all|cabin.wheel|inside','all|cabin.doorR|inside'].includes(meta.group)) {
      if (meta.cabinControl) mesh.userData.cabinControl = meta.cabinControl;
      if (meta.radioSegment) mesh.userData.radioSegment = meta.radioSegment;
      if (meta.climateControl) mesh.userData.climateControl = meta.climateControl;
      if (meta.climateSegment) mesh.userData.climateSegment = meta.climateSegment;
    }
    if (m.transparent)
      mesh.renderOrder = { solar: 9, outerlens: 11, candy: 9, citrine: 9, carmine: 9 }[meta.mat] || 3;
    if (meta.mat === 'impact') mesh.renderOrder = 27;
    family(meta.group).add(mesh);
    return end;
  }
  return {
    families,
    material,
    read(meta, buffer, authoredNormals = null, layout = null) {
      validateCabin(meta);
      if (meta.bytes !== buffer.byteLength) throw Error('Unexpected size of geometry buffer.');
      if (meta.cabin) settings.cabin=cabinTextures(meta);
      Object.assign(settings.palette, meta.palette);
      let offset = 0, normalOffset = 0;
      const prefix = layout ? layout.authoredRows : meta.entries.length;
      if (layout && (!authoredNormals || typeof layout.place !== 'function' ||
          !Number.isSafeInteger(prefix) || prefix < 1 || prefix > meta.entries.length ||
          meta.entries.some(row => !row.encoding || row.positionFrames)))
        throw Error('Invalid static assembly layout.');
      if (authoredNormals) {
        const count = meta.entries.slice(0, prefix).reduce((sum, row) => sum + row.n, 0);
        if (!(authoredNormals instanceof Float64Array) ||
            authoredNormals.length !== 3 * count ||
            (!layout && count !== meta.nativeSurfaces?.vertices) ||
            meta.entries.slice(0, prefix).some(row => !row.encoding || row.corners !== 3 || row.positionFrames))
          throw Error('Invalid authored normal layout.');
        for (let i = 0; i < authoredNormals.length; i += 3) {
          const x = authoredNormals[i], y = authoredNormals[i+1], z = authoredNormals[i+2];
          if (!(Math.abs(x*x + y*y + z*z - 1) < 0.005)) throw Error('Invalid authored normal.');
        }
      }
      for (const [i, row] of meta.entries.entries()) {
        const end = i < prefix ? normalOffset + 3 * row.n : normalOffset;
        const authored = i < prefix ? authoredNormals?.subarray(normalOffset, end) : null;
        offset = decode(offset, row, buffer, authored, layout?.place);
        normalOffset = end;
      }
      if (authoredNormals && normalOffset !== authoredNormals.length) throw Error('Inconsistent normal count.');
      if (offset !== meta.bytes) throw Error('Geometry table does not match the file.');
      if (meta.cabin) {
        validateCabin(meta, families);
        if (meta.cabinStorage) {
          settings.storage = meta.cabinStorage;
          settings.consoleParts = ['console', 'media'].flatMap(key =>
            families.get('all|cabin.' + key + '|inside')?.children.filter(m => m.userData.storageControl) ?? []
          );
        }
        if(meta.cabinRadio){
          settings.receiver=meta.cabinRadio;
          settings.radio=families.get('all|cabin.radio|inside').children.filter(m=>
            m.userData.radioSegment || m.userData.cabinControl==='volume' || knobNames.includes(m.userData.cabinControl));
        }
        if(meta.cabinClimate)
          settings.climate=['climate','doorR'].flatMap(key=>families.get('all|cabin.'+key+'|inside').children.filter(m=>m.userData.climateSegment));
      }
    },
    setCabin(cfg) {
      if (cfg.cabin95 && !families.has('all|cabin95.radio|inside')) throw Error('Missing 1995 center stack.');
      if (hasTape(cfg) && !families.has('all|cabin95t.media|inside')) throw Error('Missing 1995 console player.');
      applyCabinFinish(materials, settings.palette, cfg);
      if (settings.radio) applyReceiver(settings.radio, materials, cfg, settings.receiver);
      if (settings.climate) applyClimate(settings.climate, materials, cfg);
      if (settings.storage) applyStorage(settings.consoleParts, cfg, settings.storage);
      else if (cfg.consolePose) throw Error('No console inspection data in this model.');
    },
    setPaint(index, options = paintOptions, keys = ['paint', 'satin']) {
      const [, , rgb, metal, rough] = options[index];
      for (const key of keys) {
        const m = materials.get(key);
        if (m) {
          m.color.setRGB(...rgb);
          m.metalness = metal;
          m.roughness = rough;
        }
      }
    },
  };
}
