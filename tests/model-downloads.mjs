// Run the real download code without a GPU, a network request or a mesh decode.
// Optionally pass a native HTML build and the reviewed ZIP for byte comparison.
import assert from 'node:assert/strict';
import { resolveObjectURL } from 'node:buffer';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { pairId } from '../app/engines/assembly.mjs';
import { grandPrixId, grandPrixAssemblyId } from '../app/coach/availability.mjs';

const [pagePath, zipPath] = process.argv.slice(2);
const hash = (data) => createHash('sha256').update(data).digest('hex');
const parts = ['zip-stock', 'stock', 'zip-series', 'series', 'zip-end'];
const elements = new Map();
let saved;

// A minimal document for the inspector controls. Capture the same Blob URL
// and filename that a browser receives on the final anchor click.
function element(tag) {
  return {
    tag,
    children: [],
    append(...nodes) {
      this.children.push(...nodes);
    },
    replaceChildren(...nodes) {
      this.children = nodes;
    },
    setAttribute(key, value) {
      this[key] = value;
    },
    removeAttribute(key) {
      delete this[key];
    },
    addEventListener(event, handler) {
      this[event] = handler;
    },
    click() {
      assert.equal(tag, 'a');
      saved = { blob: resolveObjectURL(this.href), name: this.download };
    },
    remove() {},
  };
}
globalThis.document = {
  createElement: element,
  createElementNS: (_, tag) => element(tag),
  getElementById: (id) => elements.get(id),
  body: element('body'),
};
if (pagePath) {
  assert.ok(zipPath, 'Supply the expected model ZIP with the HTML file');
  const page = readFileSync(pagePath);
  for (const id of ['content', ...parts.map((key) => 'data-' + key)]) {
    const marker = 'id="' + id + '">';
    const pos = page.indexOf(marker);
    assert.notEqual(pos, -1, 'Missing ' + id);
    const start = pos + marker.length;
    const end = page.indexOf('</script>', start);
    assert.ok(end > start);
    elements.set(id, { textContent: page.toString('utf8', start, end) });
  }
} else {
  const fleet = JSON.parse(readFileSync(new URL('../packs/gm-3800.json', import.meta.url)));
  const native = { packId: pairId, entries: [{}], nativeSurfaces: { rows: 1 } };
  const bytes = Buffer.from(parts.join(''));
  const item = { label: 'Stock', filename: 'test.zip', bytes: bytes.length, sha256: hash(bytes) };
  const content = { fleet, geometry: { stock: native, series: native }, modelDownloads: { [pairId]: item } };
  elements.set('content', { textContent: JSON.stringify(content) });
  for (const key of parts) elements.set('data-' + key, { textContent: Buffer.from(key).toString('base64') });
}
const { info } = await import('../app/ui.mjs');
const { vehicleDownload, engineDownload, grandPrixZip, stockZip } =
  await import('../app/model-downloads.mjs');
const car = info.fleet.cars.find((c) => c.year === 1997 && c.model === 'Riviera');
const [first, second] = car.variants;
const item = info.modelDownloads[pairId];
const panel = (c, v, body = 'Coupe', detail = null, showing = true) =>
  vehicleDownload(c, v, body, detail, showing);
const [action, caption] = panel(car, first).children;
assert.equal(action.children.at(-1), 'Download full sized version');
assert.ok(caption.children[0].includes(item.label));
assert.equal(panel(car, second).children[1].children[0], caption.children[0]);
assert.equal(engineDownload().children[1].children[0], caption.children[0]);
assert.equal(panel(car, first, 'Sedan').children[0].disabled, true);
assert.equal(panel({ ...car, record: {} }, first), null);
assert.equal(panel(car, { ...first }), null);
const other = info.fleet.cars.find((c) => c.model === 'Grand Prix');
assert.equal(panel(other, other.variants[0], 'Coupe', null, false), null);
assert.equal(panel(other, other.variants[0]).children[0].disabled, true);
const shared = info.fleet.cars.find((c) => c.year === 1995 && c.model === 'Riviera');
const detail = { shared: true, variant: first, body: 'Coupe' };
assert.match(panel(shared, shared.variants[0], 'Coupe', detail).children[1].children[0], /Shared reference/);
assert.equal(panel(shared, shared.variants[0], 'Coupe', detail, false), null);
assert.equal(saved, undefined);

// Do not keep the Node process open for the browser's deferred URL cleanup.
const later = globalThis.setTimeout;
globalThis.setTimeout = (...args) => later(...args).unref();
try {
  const saving = action.click();
  assert.equal(action.disabled, true);
  await saving;
} finally {
  globalThis.setTimeout = later;
}
assert.equal(action.disabled, false);
assert.equal(saved.name, item.filename);
assert.equal(saved.blob.type, 'application/zip');
const raw = Buffer.from(await saved.blob.arrayBuffer());
assert.equal(raw.length, item.bytes);
assert.equal(hash(raw), item.sha256);
if (pagePath) {
  assert.equal(saved.name, 'Riviera-1997-Full.zip');
  assert.ok(raw.equals(readFileSync(zipPath)), 'Downloaded bytes changed');
  assert.ok(
    caption.children[0].includes(Number((raw.length / 1e6).toFixed(2)).toLocaleString('en-US') + ' MB')
  );
  console.log('Exact ZIP', raw.length, hash(raw));
} else {
  await assert.rejects(stockZip({ ...item, bytes: raw.length + 1 }), /incomplete/);
  elements.set('data-stock', { textContent: Buffer.from('other').toString('base64') });
  await assert.rejects(stockZip(item), /file check/);
  delete info.geometry.series.nativeSurfaces;
  await assert.rejects(stockZip(item), /original-resolution/);
}

// The two optional sedan packages use separate geometry and normal streams.
// They cannot be interchanged with one another or with the stock ZIP.
if (!pagePath) {
  const pontiac = info.fleet.cars.find(
    (c) => c.year === 1997 && c.origin === 'US' && c.model === 'Grand Prix'
  );
  const gtp = pontiac.variants.find((v) => v.trim === 'GTP');
  const keys = ['zip-gp97', 'gp97', 'zip-gp97Normals', 'gp97Normals', 'zip-gp97End'];
  const payload = Buffer.from(keys.join(''));
  for (const packId of [grandPrixId, grandPrixAssemblyId]) {
    for (const key of keys) elements.set('data-' + key, { textContent: Buffer.from(key).toString('base64') });
    const file = { label: 'GTP', filename: packId + '.zip', bytes: payload.length, sha256: hash(payload) };
    info.geometry.gp97 = { packId, entries: [{}], nativeSurfaces: { rows: 1 } };
    info.modelDownloads[packId] = file;
    gtp.modelDownloads = { Sedan: packId };
    assert.equal(panel(pontiac, gtp, 'Coupe', null, false), null);
    await assert.rejects(grandPrixZip(item), /unavailable/);
    await assert.rejects(grandPrixZip({ ...file }), /unavailable/);
    globalThis.setTimeout = (...args) => later(...args).unref();
    try {
      await panel(pontiac, gtp, 'Sedan').children[0].click();
    } finally {
      globalThis.setTimeout = later;
    }
    assert.equal(saved.name, file.filename);
    assert.deepEqual(Buffer.from(await saved.blob.arrayBuffer()), payload);
    elements.set('data-gp97Normals', { textContent: Buffer.from('gp97normals').toString('base64') });
    await assert.rejects(grandPrixZip(file), /file check/);
  }
}

delete info.modelDownloads[pairId];
assert.equal(panel(car, first).children[0].disabled, true);
assert.equal(engineDownload().children[0].disabled, true);
const url = 'https://github.com/example/models/releases/download/v1/stock.zip';
info.modelDownloads[pairId] = { label: 'Reviewed stock', bytes: 10000, sha256: 'b'.repeat(64), url };
const [link, hosted] = panel(car, first, 'Coupe', null, false).children;
assert.equal(link.tag, 'a');
assert.equal(link.href, url);
assert.equal(link.rel, 'noopener noreferrer');
assert.equal(link.children.at(-1), 'Download full sized version');
assert.match(hosted.children[0], /GitHub/);
console.log('Vehicle, engine, shared reference, unavailable and versioned download controls passed.');
