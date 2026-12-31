import { webAddress } from './records.mjs';
import { modelResource } from './installed-model.mjs';

export const $ = (id) => document.getElementById(id);
export const info = JSON.parse($('content').textContent);
export const nextFrame = () => new Promise((resolve) => requestAnimationFrame(resolve));
const NS = 'http://www.w3.org/2000/svg';

// Use text nodes for everything supplied by a contributor, including file names.
export function el(tag, cls, ...children) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  node.append(...children.filter((v) => v !== undefined && v !== null && v !== false));
  return node;
}
export const div = (cls, ...kids) => el('div', cls, ...kids);
export const section = (...kids) => el('section', '', ...kids);
export const txt = (s, cls) => el('p', cls, s);
export const small = (s) => txt(s, 'small');
export const label = (name, ctrl) => el('label', 'field', name, ctrl);
export const status = (s, pending = false) => el('span', 'status' + (pending ? ' pending' : ''), s);
export const note = (s, warn = false) => div(warn ? 'tagCaution' : 'tagInfo', s);
export const unique = (a) => [...new Set(a)];
export const title = (s, level = 2, icon) => el('h' + level, '', icon ? ico(icon) : null, s);
export const row = (...kids) => div('row', ...kids);
export function ico(key) {
  const svg = document.createElementNS(NS, 'svg'),
    use = document.createElementNS(NS, 'use');
  svg.setAttribute('aria-hidden', 'true');
  use.setAttribute('href', '#' + key + 'Icon');
  svg.append(use);
  return svg;
}
export function button(name, action, cls = 'minor', icon) {
  const b = el('button', cls, icon ? ico(icon) : null, name);
  b.type = 'button';
  b.addEventListener('click', action);
  return b;
}
export const pressed = (b, on) => b.setAttribute('aria-pressed', String(!!on));
export function segment(name, choices, selected, change, display = false) {
  const group = div('seg' + (display ? ' display' : ''));
  group.setAttribute('role', 'group');
  group.setAttribute('aria-label', name);
  for (const [id, caption, icon] of choices) {
    const b = button(
      caption,
      () => {
        for (const sibling of group.children) pressed(sibling, sibling === b);
        change(id);
      },
      '',
      icon
    );
    pressed(b, id === selected);
    group.append(b);
  }
  return group;
}
export function populate(select, options, value) {
  select.replaceChildren(
    ...options.map((item) => {
      const [v, text] = Array.isArray(item) ? item : [item, item];
      const o = el('option', '', String(text));
      o.value = String(v);
      return o;
    })
  );
  select.value = String(value);
  if (select.selectedIndex < 0 && options.length) select.selectedIndex = 0;
  return select;
}
export function select(name, options, value, change) {
  const s = populate(el('select'), options, value);
  s.setAttribute('aria-label', name);
  if (change) s.onchange = () => change(s.value);
  return s;
}
export function input(value = '', placeholder = '', type = 'text', maxLength = 2400) {
  const f = el(type === 'textarea' ? 'textarea' : 'input');
  if (type !== 'textarea') f.type = type;
  f.value = value ?? '';
  f.placeholder = placeholder;
  f.maxLength = maxLength;
  f.autocomplete = 'off';
  if (type === 'number') f.step = 'any';
  return f;
}
export function check(caption, checked, change) {
  const box = el('input');
  box.type = 'checkbox';
  box.checked = !!checked;
  box.onchange = () => change(box.checked);
  return el('label', 'check', box, caption);
}
export function slider(name, value, max, onInput, min = 0, step = 1) {
  const range = input(value, '', 'range');
  range.setAttribute('aria-label', name);
  range.min = min;
  range.max = max;
  range.step = step;
  range.value = value;
  const progress = () =>
    range.style.setProperty('--progress', ((range.valueAsNumber - min) / (max - min)) * 100 + '%');
  progress();
  range.oninput = () => {
    progress();
    onInput(range.valueAsNumber);
  };
  return range;
}
export function sliderRow(name, value, action) {
  const readout = el('span', 'small', value + '%');
  const range = slider(name, value, 100, (v) => {
    readout.textContent = v + '%';
    range.setAttribute('aria-valuetext', readout.textContent);
    action(v);
  });
  range.setAttribute('aria-valuetext', readout.textContent);
  return div('rangeField', div('spread', el('span', '', name), readout), range);
}
export function details(name, ...kids) {
  return el('details', '', el('summary', '', name), div('advanced', ...kids));
}
export function list(rows) {
  return el(
    'dl',
    'pairList',
    ...rows
      .filter((r) => r && r[1] != null)
      .map(([name, value]) => div('', el('dt', '', name), el('dd', '', value)))
  );
}
function externalLink(url) {
  if (!webAddress(url)) return null;
  const a = el('a');
  a.target = '_blank';
  a.rel = 'noopener noreferrer';
  a.href = url;
  return a;
}
export function supportMenu() {
  const choices = [];
  for (const { label, account, url } of info.support) {
    const link = externalLink(url);
    if (!link) continue;
    link.append(el('span', 'row', el('strong', '', label), el('span', 'small', account)), '↗');
    choices.push(link);
  }
  if (!choices.length) return null;
  const menu = details(
    el('span', 'row', ico('heart'), 'Support ' + info.brand.name),
    txt('If ' + info.brand.name + ' helped you plan a build, you can leave an optional tip.'),
    div('supportOptions', ...choices),
    small('Each option opens in a new tab. Check the recipient before paying.')
  );
  menu.className = 'support';
  return menu;
}
export function links(values) {
  return div(
    'stack sources',
    ...values.map((item) => {
      const [name, url, where] = Array.isArray(item) ? item : [item.title, item.url, item.locator];
      const a = externalLink(url);
      if (!a) return small(name);
      a.append(name, ' ↗');
      return div('', a, where ? small(where) : null);
    })
  );
}
export function dialog(name, ...content) {
  $('dialogTitle').textContent = name;
  $('dialogContent').replaceChildren(...content);
  if (!$('dialog').open) $('dialog').showModal();
  $('dialog').scrollTop = 0;
}
export function explain(err) {
  const message = err instanceof Error ? err.message : String(err);
  dialog('Could not complete that action', note(message, true), button('Go back', closeDialog));
}
export function closeDialog() {
  $('dialog').close();
}
export const number = (v, digits = 3) =>
  Number(v.toFixed(digits)).toLocaleString('en-US', { maximumFractionDigits: digits });
let inches = false;
export const units = () => (inches ? 'in' : 'mm');
export function length(mm, digits = 2) {
  return mm == null
    ? 'Unknown'
    : number(inches ? mm / 25.4 : mm, inches ? Math.max(3, digits) : digits) + ' ' + units();
}
export function changeUnits(unit) {
  inches = unit === 'in';
  for (const item of $('units').children) pressed(item, item.dataset.unit === units());
}
export function download(name, data, type = 'application/octet-stream') {
  const anchor = el('a'),
    url = URL.createObjectURL(new Blob([data], { type }));
  anchor.href = url;
  anchor.download = name;
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}
export function jsonFile(name, data) {
  download(name, JSON.stringify(data, null, 2) + '\n', 'application/json');
}
export function fileButton(caption, accept, limit, handle, cls = 'minor') {
  const file = el('input');
  file.type = 'file';
  file.accept = accept;
  file.onchange = async () => {
    if (!file.files?.length) return;
    const picked = file.files[0];
    file.value = '';
    try {
      if (!picked.size || picked.size > limit)
        throw Error('Select a nonempty file no larger than ' + number(limit / 1e6) + ' MB.');
      await handle(picked);
    } catch (e) {
      explain(e);
    }
  };
  return button(caption, () => file.click(), cls);
}
export function binary(key) {
  const item = $('data-' + key);
  if (!item) throw Error('This edition does not include ' + key + '.');
  const encoded = item.textContent.trim();
  if (typeof Uint8Array.fromBase64 === 'function') return Uint8Array.fromBase64(encoded);
  const s = atob(encoded),
    raw = new Uint8Array(s.length);
  for (let i = 0; i < raw.length; i++) raw[i] = s.charCodeAt(i);
  return raw;
}
export async function inflate(key, expectedSha256 = null) {
  if (typeof DecompressionStream === 'undefined')
    throw Error('Open this file in a recent browser with gzip decompression support.');
  const installed = info.desktopModel && (key === 'stock' || key === 'series');
  const payload = installed ? null : binary(key);
  if (expectedSha256 !== null) {
    if (!payload || !globalThis.crypto?.subtle)
      throw Error('Open the local HTML in a recent browser to verify the embedded model.');
    const digest = await crypto.subtle.digest('SHA-256', payload);
    const hash = [...new Uint8Array(digest)].map((v) => v.toString(16).padStart(2, '0')).join('');
    if (hash !== expectedSha256)
      throw Error('The embedded ' + key + ' file does not match its model. Reopen a complete copy.');
  }
  const stream = installed ? (await modelResource(key + '.gz')).body : new Blob([payload]).stream();
  return new Response(stream.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}
export async function textAsset(key) {
  return new TextDecoder().decode(await inflate(key));
}
export function copyBox(content, saveAs) {
  const area = input(content, '', 'textarea', 200000);
  area.className = 'readbox';
  area.readOnly = true;
  area.setAttribute('aria-label', 'Text to copy');
  const copy = button(
    'Copy text',
    async () => {
      area.select();
      try {
        await navigator.clipboard.writeText(area.value);
        copy.textContent = 'Copied';
      } catch {
        copy.textContent = 'Selected · press Ctrl+C';
      }
    },
    'primary'
  );
  return div(
    'stack',
    area,
    row(
      copy,
      button('Save text', () => download(saveAs, content, 'text/plain'), 'minor', 'download')
    )
  );
}
export function preservePanel(panel, fn) {
  const y = panel.scrollTop;
  const focused = panel.contains(document.activeElement)
    ? document.activeElement.getAttribute('aria-label')
    : null;
  const open = new Set([...panel.querySelectorAll('details[open]>summary')].map((n) => n.textContent));
  fn();
  for (const d of panel.querySelectorAll('details')) d.open = open.has(d.firstElementChild.textContent);
  if (focused)
    [...panel.querySelectorAll('[aria-label]')]
      .find((n) => n.getAttribute('aria-label') === focused)
      ?.focus({ preventScroll: true });
  panel.scrollTop = y;
}
