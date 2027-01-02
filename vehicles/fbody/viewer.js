// Only included by viewer.mjs after checking the package inputs.
import { photoChecks } from './photo-review.js';
import { studio } from './studio.js';

function save(blob, name) {
  const link = document.createElement('a');
  link.download = name;
  link.href = URL.createObjectURL(blob);
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 60000);
}

async function readAsset(asset) {
  const blocks = [...document.querySelectorAll('script[data-file]')].filter((e) => e.dataset.file === asset.key);
  if (!blocks.length) throw Error('Missing data for ' + asset.file);
  let position = 0;
  let decoded = new ReadableStream({
    pull(controller) {
      if (position === blocks.length) return controller.close();
      const part = atob(blocks[position++].textContent);
      const u = new Uint8Array(part.length);
      for (let i = 0; i < part.length; ++i) u[i] = part.charCodeAt(i);
      controller.enqueue(u);
    },
  });
  if (asset.gzip) decoded = decoded.pipeThrough(new DecompressionStream('gzip'));
  const array = new Uint8Array(asset.bytes);
  let offset = 0;
  const reader = decoded.getReader();
  try {
    while (offset < array.length) {
      const { done, value } = await reader.read();
      if (done) throw Error('Early end of ' + asset.file);
      array.set(value, offset);
      offset += value.length;
    }
    if (!(await reader.read()).done) throw Error('Unexpected end data in ' + asset.file);
  } finally {
    reader.releaseLock();
  }
  const bytes = await crypto.subtle.digest('SHA-256', array);
  const digest = Array.from(new Uint8Array(bytes), (b) => b.toString(16).padStart(2, '0')).join('');
  if (digest !== asset.sha256) throw Error('Checksum mismatch for ' + asset.file);
  return array.buffer;
}

function resources({ $, data, create, asset, alertUser }) {
  const page = $('files');
  page.append(create('h1', 'Original study files'),
    create('p', 'The Camaro, LS1 and off-car references have independent origins. Downloads retain their original coordinates and topology. A hidden section, camera position or measurement never changes the files.'),
    create('p', 'The car GLB uses float32 metres. Each NPZ retains its own float64 millimetre positions, normals and original indices. Cabin and floor patches also retain their authored faces and labels. The casting study has a separate STEP file.', 'note'));
  const status = create('p', '');
  status.setAttribute('role', 'status');
  const downloads = create('div', undefined, 'downloads');
  const buttons = [];
  for (const item of data.assets) {
    const button = create('button', 'Save');
    buttons.push(button);
    const description = create('div');
    description.append(create('b', item.file), create('small', 'SHA-256  ' + item.sha256, 'digest'));
    downloads.append(description, create('span', (item.bytes / 1048576).toFixed(1) + ' MiB'), button);
    button.setAttribute('aria-label', 'Save ' + item.file);
    button.onclick = async () => {
      try {
        for (const b of buttons) b.disabled = true;
        status.textContent = 'Checking ' + item.file;
        const bytes = await asset(item.key);
        save(new Blob([bytes], { type: 'application/octet-stream' }), item.file);
        status.textContent = 'Verified ' + item.file + ' and requested save.';
      } catch (error) {
        status.textContent = 'No file saved.';
        alertUser(error.message);
      } finally {
        for (const b of buttons) b.disabled = false;
      }
    };
  }
  const metadata = create('div', undefined, 'toolbar');
  for (const [title, value, name] of [
    ['Vehicle record', data.car, 'manifest'],
    ['Uninstalled references', { engine: data.motor, parts: data.references }, 'references'],
    ['Evidence', data.records, 'evidence'],
    ['Camera reports', { observations: data.photos, reports: data.reports }, 'cameras'],
  ]) {
    const button = create('button', title);
    button.onclick = () => save(new Blob([JSON.stringify(value, null, 2) + '\n'], { type: 'application/json' }),
      'Camaro-2002-Z28-study-' + name + '.json');
    metadata.append(button);
  }
  const notices = create('details');
  notices.append(create('summary', 'Software and third-party notices'), $('notice').content.cloneNode(true));
  page.append(metadata, status, downloads, notices);
}

window.openCamaroReview = function openCamaroReview(api) {
  let busy = false;
  async function asset(key) {
    if (busy) throw Error('Finish the current file check first.');
    const item = api.data.assets.find((r) => r.key === key);
    if (!item) throw Error('Missing resource ' + key);
    api.alertUser();
    busy = true;
    try {
      return await readAsset(item);
    } finally {
      busy = false;
    }
  }
  const context = { ...api, asset };
  resources(context);
  const model = studio(context);
  const photos = photoChecks(context);
  for (const button of document.querySelectorAll('[data-page]')) button.hidden = false;
  return {
    onPage(id) { model.activate(id === 'model'); },
    onUnits() { photos.dimensions(); model.dimensions(); },
  };
};
