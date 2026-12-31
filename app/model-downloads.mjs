import { binary, button, div, download, el, explain, ico, info, number, small } from './ui.mjs';
import { allNative } from './native-geometry.mjs';
import { pairId } from './engines/assembly.mjs';
import { assignedPackage, desktopPackage } from './model-library.mjs';
import { modelLibrary } from './installed-model.mjs';
import { grandPrixPack } from './coach/availability.mjs';

export const downloadLabel = 'Download full sized version';
export const localModels = modelLibrary(info);

let descriptionId = 0;
function describe(action, caption) {
  // The inspector, library and engine workspace can share a package.
  caption.id = 'modelDownloadDescription-' + ++descriptionId;
  action.setAttribute('aria-describedby', caption.id);
}

export function packageSize(bytes) {
  if (bytes >= 1e9) return number(bytes / 1e9, 2) + ' GB';
  if (bytes < 1000) return number(bytes, 0) + ' B';
  return bytes < 1e6 ? number(bytes / 1e3, 2) + ' KB' : number(bytes / 1e6, 2) + ' MB';
}

function installControl(item, reference) {
  const { state } = localModels;
  const caption = small(
    (reference ? 'Shared reference only · ' : '') + item.label + ' · ' + packageSize(item.bytes)
  );
  if (state.ready) {
    return div('modelDownload', el('span', 'installedModel', ico('check'), 'Installed on this PC'), caption);
  }
  const action = button(
    item.url ? downloadLabel : 'Install from stock ZIP',
    async () => {
      action.disabled = true;
      action.setAttribute('aria-busy', 'true');
      action.textContent = item.url ? 'Downloading and verifying…' : 'Checking stock ZIP…';
      const installed = await localModels.install();
      window.dispatchEvent(new CustomEvent('revision-model-change', { detail: installed }));
    },
    'primary',
    'download'
  );
  if (state.busy) {
    action.disabled = true;
    action.textContent = 'Installing…';
  }
  describe(action, caption);
  const hint = small(
    state.error ||
      (item.url
        ? 'Optional 3D download. Install once for offline use.'
        : 'Place ' + item.filename + ' beside REVision.exe to install it offline.')
  );
  hint.setAttribute('role', state.error ? 'alert' : 'status');
  return div('modelDownload', action, caption, hint);
}

// Read only the stock resources from the original HTML. Nothing from the
// rendered scene, a personal layout or the currently visible layers is saved.
export async function stockZip(item) {
  const { stock, series } = info.geometry;
  if (stock?.packId !== pairId || series?.packId !== pairId || !allNative(stock) || !allNative(series))
    throw Error('This edition needs the matching original-resolution stock and engine data.');
  return checkedZip(item, ['zip-stock', 'stock', 'zip-series', 'series', 'zip-end'], 'stock');
}

export async function grandPrixZip(item) {
  const table = info.geometry.gp97;
  if (
    !grandPrixPack(table?.packId) ||
    !allNative(table) ||
    item !== info.modelDownloads?.[table.packId] ||
    item?.url
  )
    throw Error('The original-resolution Grand Prix study is unavailable.');
  return checkedZip(
    item,
    ['zip-gp97', 'gp97', 'zip-gp97Normals', 'gp97Normals', 'zip-gp97End'],
    'Grand Prix'
  );
}

async function checkedZip(item, keys, name) {
  const data = new Blob(keys.map(binary), { type: 'application/zip' });
  if (data.size !== item.bytes) throw Error('The embedded ' + name + ' package is incomplete.');
  if (!globalThis.crypto?.subtle)
    throw Error('Open the offline app in a recent browser to verify the ' + name + ' package.');
  const digest = await crypto.subtle.digest('SHA-256', await data.arrayBuffer());
  const hash = [...new Uint8Array(digest)].map((n) => n.toString(16).padStart(2, '0')).join('');
  if (hash !== item.sha256)
    throw Error('The ' + name + ' package failed its file check. Reopen a clean copy.');
  return data;
}

export function packageControl(id, reference = false) {
  const item = id && Object.hasOwn(info.modelDownloads || {}, id) ? info.modelDownloads[id] : null;
  let action;
  if (!item) {
    action = el('button', 'minor', ico('download'), downloadLabel);
    action.type = 'button';
    action.disabled = true;
    return div('modelDownload', action, small('No full-size package is available for this selection.'));
  }
  if (desktopPackage(info, id)) return installControl(item, reference);
  if (item.url) {
    // A normal user-initiated navigation works with the offline connect-src
    // policy and lets the browser stream even very large release assets.
    action = el('a', 'minor', ico('download'), downloadLabel);
    action.href = item.url;
    action.target = '_blank';
    action.rel = 'noopener noreferrer';
  } else {
    action = button(
      downloadLabel,
      async () => {
        action.disabled = true;
        action.setAttribute('aria-busy', 'true');
        action.textContent = 'Checking file…';
        try {
          const key = info.geometry.gp97?.packId;
          const load = grandPrixPack(key) && item === info.modelDownloads?.[key] ? grandPrixZip : stockZip;
          download(item.filename, await load(item), 'application/zip');
        } catch (err) {
          explain(err);
        } finally {
          action.disabled = false;
          action.removeAttribute('aria-busy');
          action.replaceChildren(ico('download'), downloadLabel);
        }
      },
      'minor',
      'download'
    );
  }
  const caption = small(
    (reference ? 'Shared reference only · ' : '') +
      item.label +
      ' · ZIP · ' +
      packageSize(item.bytes) +
      (item.url ? ' · GitHub' : ' · Included in this viewer')
  );
  describe(action, caption);
  const box = div('modelDownload', action, caption);
  if (item.url) {
    const hash = el(
      'details',
      '',
      el('summary', '', 'File checksum'),
      el('code', '', 'SHA-256 ' + item.sha256)
    );
    const hint =
      id === pairId
        ? 'Saves a ZIP. Use REVision for Windows to install the model.'
        : 'Saves a ZIP through your browser. This version cannot install it.';
    box.append(small(hint), hash);
  }
  return box;
}

export function vehicleDownload(car, variant, body, detail, showingModel) {
  if (car.record || !info.fleet.cars.includes(car) || !car.variants.includes(variant)) return null;
  const id = assignedPackage(info, car, variant, body);
  if (id) return packageControl(id);
  // Only the existing, validated shared-body rule can supply a reference.
  if (showingModel && detail?.shared && !variant.modelDownloads?.[body]) {
    const shared = detail.variant.modelDownloads?.[detail.body];
    if (shared && Object.hasOwn(info.modelDownloads || {}, shared)) return packageControl(shared, true);
  }
  return showingModel ? packageControl(null) : null;
}

export function engineDownload() {
  return packageControl(info.geometry.series.packId);
}
