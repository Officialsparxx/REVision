import { button, details, div, el, fileButton, input, label, note, row, select, small } from './ui.mjs';
import { materialNames, surfaceZones } from './coach/upholstery.mjs';
import { separateFascia, slotMode } from './coach/cabin-slots.mjs';

// Read dimensions before decoding. Keep local images small and allow only
// raster inputs. Convert the first frame to an opaque tile without metadata.
export function tileDimensions(bytes) {
  const view = new DataView(bytes);
  let w = 0,
    h = 0;
  if (
    view.byteLength >= 33 &&
    view.getUint32(0) === 0x89504e47 &&
    view.getUint32(4) === 0x0d0a1a0a &&
    view.getUint32(8) === 13 &&
    view.getUint32(12) === 0x49484452
  ) {
    w = view.getUint32(16);
    h = view.getUint32(20);
  } else if (view.byteLength >= 4 && view.getUint16(0) === 0xffd8) {
    let at = 2;
    while (at + 4 <= view.byteLength && view.getUint8(at++) === 0xff) {
      while (at < view.byteLength && view.getUint8(at) === 0xff) at++;
      if (at + 3 > view.byteLength) break;
      const marker = view.getUint8(at++);
      if (marker === 0xda || marker === 0xd9) break;
      const n = view.getUint16(at);
      if (n < 2 || at + n > view.byteLength) break;
      if ([0xc0, 0xc1, 0xc2].includes(marker) && n >= 8) {
        h = view.getUint16(at + 3);
        w = view.getUint16(at + 5);
        break;
      }
      at += n;
    }
  }
  if (!w || !h) throw Error('Choose a valid PNG or JPEG texture.');
  if (Math.max(w, h) > 2048) throw Error('Use a texture up to 2048 pixels on each side.');
  return [w, h];
}

function surface(w, h) {
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  return canvas.getContext('2d', { alpha: false, willReadFrequently: true });
}

function pixels(ctx, png) {
  const { width, height } = ctx.canvas;
  const rgba = new Uint8Array(ctx.getImageData(0, 0, width, height).data.buffer);
  return { width, height, rgba, png };
}

async function localTexture(file) {
  const [w, h] = tileDimensions(await file.arrayBuffer());
  const bitmap = await createImageBitmap(file);
  try {
    const { width, height } = bitmap;
    if (width * height !== w * h || Math.max(width, height) > 2048)
      throw Error('Unexpected texture dimensions.');
    const ctx = surface(width, height);
    ctx.fillStyle = '#fff';
    ctx.fillRect(0, 0, width, height);
    ctx.drawImage(bitmap, 0, 0);
    const png = await new Promise((resolve) => ctx.canvas.toBlob(resolve, 'image/png'));
    if (!png) throw Error('Unable to prepare the local texture.');
    // Show the un-tinted source at its aspect ratio, even when the
    // selected part is hidden. Retain no filename, object URL or DOM node.
    const scale = 96 / Math.max(width, height);
    const mini = surface(Math.max(1, Math.round(width * scale)), Math.max(1, Math.round(height * scale)));
    mini.drawImage(ctx.canvas, 0, 0, mini.canvas.width, mini.canvas.height);
    return {
      ...pixels(ctx, new Uint8Array(await png.arrayBuffer())),
      preview: mini.canvas.toDataURL('image/png'),
    };
  } finally {
    bitmap.close();
  }
}

// A small, seamless, original twill sample for custom cloth. Use the same
// pixels and orientation for the viewer and the embedded GLB texture.
let weave;
function cloth() {
  if (weave) return weave;
  const ctx = surface(128, 128);
  const data = ctx.createImageData(128, 128);
  for (let y = 0; y < 128; y++)
    for (let x = 0; x < 128; x++) {
      const warp = (Math.floor(x / 4) + Math.floor(y / 4)) % 4 < 2;
      const value = [178, 238, 252, 212][(warp ? x : y) % 4] - (warp ? 0 : 19);
      data.data.set([value, value, value, 255], 4 * (x + 128 * y));
    }
  ctx.putImageData(data, 0, 0);
  const url = ctx.canvas.toDataURL('image/png');
  weave = pixels(
    ctx,
    Uint8Array.from(atob(url.split(',')[1]), (c) => c.charCodeAt(0))
  );
  return weave;
}

const descriptions = {
  seats:
    'Stock front buckets and rear bench. Cloth and vinyl are custom material previews on the leather seat shapes.',
  inserts:
    'Gathered panels on the two stock door cards. Switches, speaker grilles and armrests keep their original finishes.',
  inlays:
    'Woodgrain on the shift surround and 1997 center bezel. The early molded bezel keeps its own finish.',
  fascia:
    'Custom finish for the broad instrument panel band. The script, gauges, vents and glove box stay original.',
};
const components = {
  seats: ['bucketL', 'bucketR', 'bench'],
  inserts: ['insertL', 'insertR'],
  inlays: ['console', 'bezel'],
  fascia: ['dashTrim'],
};

export function upholsteryControls(cfg, draw, rerender) {
  const editor = div('stack');
  const target = select('Material area', Object.entries(surfaceZones), cfg.surfaceZone ?? 'seats', (id) => {
    cfg.surfaceZone = id;
    refresh();
  });
  const panel = details(
    'Upholstery and inlays',
    label('Apply to', target),
    editor,
    small(
      'Textures repeat on stock surfaces only. Visible custom finishes are embedded in GLBs. Changing vehicle or reloading clears these edits.'
    )
  );
  function refresh() {
    const zone = target.value;
    const record = cfg.surfaces?.[zone];
    const status = div('stack');
    const types =
      zone === 'inlays' || zone === 'fascia'
        ? ['stock', 'wood', 'satin', 'metal']
        : ['stock', 'leather', 'cloth', 'vinyl'];
    if (record?.local) types.push('tile');
    function set(type, local = record?.local) {
      const wasSplit = separateFascia(cfg);
      cfg.surfaces ??= {};
      const color = type === 'tile' || type === 'wood' ? '#ffffff' : (record?.color ?? '#8c8178');
      cfg.surfaces[zone] = {
        type,
        color,
        local,
        image: type === 'cloth' ? cloth() : type === 'tile' ? local : null,
      };
      if (wasSplit !== separateFascia(cfg)) return rerender();
      refresh();
      draw();
    }
    const menu = select(
      'Surface material',
      types.map((id) => [id, materialNames[id]]),
      record?.type ?? 'stock',
      (type) => set(type)
    );
    const controls = [small(descriptions[zone]), label('Material', menu)];
    if (components[zone].every((id) => slotMode(cfg, id) !== 'stock' || (id === 'bezel' && cfg.cabin95)))
      controls.push(
        note('No original surfaces remain in this area. Restore a stock part to see these changes.')
      );
    if (record && record.type !== 'stock') {
      const dye = input(record.color, '', 'color');
      dye.oninput = () => {
        record.color = dye.value;
        draw();
      };
      controls.push(label(record.type === 'tile' ? 'Texture tint' : 'Material color', dye));
    }
    const upload = fileButton(
      record?.local ? 'Replace texture' : 'Choose texture',
      '.png,.jpg,.jpeg,image/png,image/jpeg',
      4000000,
      async (file) => {
        const waiting = small('Reading texture…');
        status.replaceChildren(waiting);
        const active = () => waiting.isConnected && panel.open;
        try {
          const tile = await localTexture(file);
          if (active()) set('tile', tile);
        } catch (err) {
          if (active()) status.replaceChildren(note(err.message, true));
        }
      }
    );
    controls.push(
      upload,
      small('PNG or JPEG · 4 MB · up to 2048 × 2048 px. Transparent areas appear white.'),
      status
    );
    if (record?.local) {
      const { width, height, preview } = record.local;
      const sample = el('img', 'textureSample');
      sample.src = preview;
      sample.alt = 'Local texture before tint';
      controls.push(
        row(sample, small('Local texture · ' + width + ' × ' + height + ' px')),
        button('Remove texture', () => set(record.type === 'tile' ? 'stock' : record.type, null), 'inline')
      );
    }
    if (cfg.surfaces)
      controls.push(
        button(
          'Reset all materials',
          () => {
            const wasSplit = separateFascia(cfg);
            delete cfg.surfaces;
            if (wasSplit) return rerender();
            refresh();
            draw();
          },
          'inline',
          'reset'
        )
      );
    editor.replaceChildren(...controls);
  }
  refresh();
  return panel;
}
