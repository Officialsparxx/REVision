// Save the exact Blob returned by the offline Garage action. No scene, URL
// requests or WebGL. A missing or altered byte must prevent a download.
import assert from 'node:assert/strict';
import { resolveObjectURL } from 'node:buffer';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const [input, directory, report] = process.argv.slice(2);
const page = readFileSync(input);
const blocks = new Map();
let saved;
function element(tag) {
  return {
    tag,
    children: [],
    isConnected: true,
    style: { setProperty() {} },
    dataset: {},
    classList: { add() {} },
    get valueAsNumber() {
      return Number(this.value);
    },
    showModal() {
      this.open = true;
    },
    append(...nodes) {
      this.children.push(...nodes);
    },
    replaceChildren(...nodes) {
      this.children = nodes;
    },
    setAttribute(k, v) {
      this[k] = v;
    },
    removeAttribute(k) {
      delete this[k];
    },
    addEventListener(k, f) {
      this[k] = f;
    },
    click() {
      assert.equal(tag, 'a');
      saved = { blob: resolveObjectURL(this.href), filename: this.download };
    },
    remove() {},
  };
}
function getElementById(id) {
  if (!blocks.has(id)) {
    if (id !== 'content' && !id.startsWith('data-')) {
      blocks.set(id, element('div'));
      return blocks.get(id);
    }
    const marker = 'id="' + id + '">';
    const pos = page.indexOf(marker);
    assert(pos >= 0, 'Missing ' + id);
    const start = pos + marker.length,
      end = page.indexOf('</script>', start);
    assert(end > start);
    blocks.set(id, { textContent: page.toString('utf8', start, end) });
  }
  return blocks.get(id);
}
globalThis.document = {
  getElementById,
  createElement: element,
  createElementNS: (_, tag) => element(tag),
  body: element('body'),
  documentElement: element('html'),
};
globalThis.window = { addEventListener() {} };
globalThis.Image = class {};
const { info } = await import('../../../app/ui.mjs');
const { vehicleDownload, grandPrixZip } = await import('../../../app/model-downloads.mjs');
const gp = info.geometry.gp97;
const descriptor = info.modelDownloads[gp.packId];
assert(!descriptor.url);
const eligible = [];
for (const car of info.fleet.cars)
  for (const variant of car.variants)
    for (const [body, id] of Object.entries(variant.modelDownloads || {}))
      if (id === gp.packId) eligible.push([car, variant, body]);
assert.equal(eligible.length, 1);
const [[car, v, body]] = eligible;
assert.deepEqual(
  [car.origin, car.year, car.make, car.model, v.trim, body],
  ['US', 1997, 'Pontiac', 'Grand Prix', 'GTP', 'Sedan']
);
assert.equal(vehicleDownload(car, v, 'Coupe', null, false), null);
assert.equal(vehicleDownload(car, { ...v }, body, null, true), null);
const [action, caption] = vehicleDownload(car, v, body, null, true).children;
assert(caption.children[0].includes('Included in this viewer'));
assert.equal(action.children.at(-1), 'Download full sized version');
const later = globalThis.setTimeout;
globalThis.setTimeout = (...args) => later(...args).unref();
try {
  const request = action.click();
  assert.equal(action.disabled, true);
  await request;
} finally {
  globalThis.setTimeout = later;
}
assert.equal(action.disabled, false);
assert.equal(saved.blob.type, 'application/zip');
assert.equal(
  saved.filename,
  gp.schema === 2 ? 'Grand-Prix-1997-GTP-Assembly-Native.zip' : 'Grand-Prix-1997-GTP-Sedan-Native.zip'
);
const bytes = Buffer.from(await saved.blob.arrayBuffer());
assert.equal(bytes.length, descriptor.bytes);
const hash = createHash('sha256').update(bytes).digest('hex');
assert.equal(hash, descriptor.sha256);
const end = blocks.get('data-zip-gp97End');
end.textContent = (end.textContent.startsWith('A') ? 'B' : 'A') + end.textContent.slice(1);
await assert.rejects(grandPrixZip(descriptor), /file check/);
await assert.rejects(grandPrixZip({ ...descriptor }), /unavailable/);
if (directory && directory !== '-') writeFileSync(join(directory, saved.filename), bytes, { flag: 'wx' });
console.log('Grand Prix ZIP verified through Garage', saved.filename, bytes.length, hash);

if (report) {
  const audit = JSON.parse(readFileSync(report));
  assert.equal(audit.revision, gp.revision);
  const { grandPrixStudy } = await import('../../../app/stage.mjs');
  const { compareGrandPrixPhoto } = await import('../../../app/coach/grand-prix-photo.mjs');
  const { gpOptions } = await import('../../../app/coach/grand-prix.mjs');
  const { grandPrixControls } = await import('../../../app/grand-prix-controls.mjs');
  const { exteriorOptions } = await import('../../../app/coach/build.mjs');
  // Exercise the real rejection path. A failed promise must not remain cached.
  const expected = gp.geometrySha256;
  gp.geometrySha256 = '0'.repeat(64);
  await assert.rejects(grandPrixStudy(), /does not match/);
  gp.geometrySha256 = expected;
  const model = await grandPrixStudy();
  assert.equal(model, await grandPrixStudy());
  const cfg = gpOptions(gp);
  model.finish(cfg);
  const check = compareGrandPrixPhoto(model.families.values(), gp);
  assert.deepEqual(check, audit.photo.profile);
  const option = exteriorOptions(car, v, info.profiles).find((o) => o.body === 'Sedan');
  const { panel } = grandPrixControls({
    car,
    variant: v,
    option,
    ref: option.sources[0],
    assembly: {},
    cfg,
    inspect: true,
    rerender: () => {},
  });
  function nodes(n) {
    return [n, ...(n.children || []).flatMap(nodes)];
  }
  const click = (caption) =>
    nodes(panel)
      .find((n) => n.tag === 'button' && n.children.includes(caption))
      .click();
  if (cfg.expanded) {
    const { gpExtents, grandPrixView } = await import('../../../app/coach/grand-prix.mjs');
    const buttons = [
      'Cabin',
      'Dashboard',
      'Engine bay',
      'Powertrain',
      'Underbody',
      'Front hubs',
      'Wheel faces',
      'Roof and glass',
    ];
    for (const label of buttons) {
      await click(label);
      const chosen = cfg.only.slice(6);
      const view = grandPrixView(model, cfg);
      view.update();
      assert.equal(gpExtents(gp, cfg).triangles, audit.presets[chosen].triangles);
      assert.equal(!!view.instruments, ['Cabin', 'Dashboard'].includes(label));
      await click(label);
      assert.equal(cfg.only, '');
      view.update();
    }
  }
  await click('Compare with the 1997 brochure');
  assert.equal(getElementById('dialogTitle').textContent, '1997 GTP sedan · Photo check');
  const dialog = nodes(getElementById('dialogContent'));
  assert.equal(dialog.filter((n) => n.tag === 'circle').length, 61);
  for (const slider of dialog.filter((n) => n.type === 'range')) {
    slider.value = slider.max;
    slider.oninput();
  }
  assert(dialog.some((n) => n.textContent?.includes('Column 1600')));
  assert(dialog.some((n) => n.textContent?.includes('Column 1275')));
  saved = null;
  globalThis.setTimeout = (...args) => later(...args).unref();
  try {
    await click('Save measurements · JSON');
    assert.equal(saved.blob.type, 'application/json');
    assert.deepEqual(JSON.parse(await saved.blob.text()), audit.extents);
    saved = null;
    await click('Export visible parts · GLB');
  } finally {
    globalThis.setTimeout = later;
  }
  assert.equal(saved.blob.type, 'model/gltf-binary');
  const glb = await saved.blob.arrayBuffer();
  assert.equal(createHash('sha256').update(new Uint8Array(glb)).digest('hex'), audit.glb.sha256);
  console.log('Offline HTML inputs reproduce the exact GLB and image-space checks without WebGL.');
}
