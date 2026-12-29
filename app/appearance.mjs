import { $, button, div, download, el, ico, pressed } from './ui.mjs';

const themes = [
  ['ignition', 'Ignition', 'Graphite & orange'],
  ['midnight', 'Midnight', 'Navy & cyan'],
  ['studio', 'Studio', 'White & cobalt'],
  ['heritage', 'Heritage', 'Ivory & racing green'],
];
const preference = 'revision.theme';
const root = document.documentElement;
export const themeColor = (name) =>
  getComputedStyle(root)
    .getPropertyValue('--' + name)
    .trim();

// Resolve the two theme colors to plain SVG attributes so the logo is also
// portable to vector editors without CSS custom property support.
function artwork(emblemOnly) {
  const svg = document.querySelector('#brand .logo').cloneNode(true);
  if (emblemOnly) {
    svg.setAttribute('viewBox', '45 8 80 80');
    svg.replaceChildren(svg.querySelector('#revDial'));
  }
  for (const name of ['ink', 'accent']) {
    const value = themeColor(name);
    for (const attr of ['fill', 'stroke']) {
      for (const shape of svg.querySelectorAll(`[${attr}^="var(--${name},"]`))
        shape.setAttribute(attr, value);
    }
  }
  return new XMLSerializer().serializeToString(svg);
}

const svgUrl = (text) => 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(text);
export const captureLogo = new Image();

export function saveLogo() {
  download('REVision-' + root.dataset.theme + '.svg', artwork(false), 'image/svg+xml');
}

export function brandLockup() {
  const mark = ico('brand');
  mark.setAttribute('viewBox', document.querySelector('#brand .logo').getAttribute('viewBox'));
  mark.classList.add('logo');
  return mark;
}

export function setupThemes(onChange) {
  const toggle = $('theme');
  const menu = $('themeMenu');
  const choices = themes.map(([id, name, description]) => {
    const item = button('', () => {
      apply(id);
      close();
      try {
        localStorage.setItem(preference, id);
      } catch {
        // Local files can still switch themes for this session.
      }
    });
    item.dataset.choice = id;
    const preview = div('themeSample');
    preview.dataset.theme = id;
    item.replaceChildren(preview, div('', el('strong', '', name), el('span', '', description)), ico('check'));
    return item;
  });
  menu.replaceChildren(div('eyebrow', 'Appearance'), ...choices);

  function apply(id) {
    root.dataset.theme = id;
    for (const item of choices) pressed(item, item.dataset.choice === id);
    $('favicon').href = svgUrl(artwork(true));
    captureLogo.src = svgUrl(artwork(false));
    onChange();
  }
  function close(restoreFocus = true) {
    menu.hidden = true;
    toggle.setAttribute('aria-expanded', 'false');
    if (restoreFocus) toggle.focus({ preventScroll: true });
  }
  toggle.onclick = () => {
    if (!menu.hidden) return close();
    menu.hidden = false;
    toggle.setAttribute('aria-expanded', 'true');
    menu.querySelector('[aria-pressed="true"]').focus({ preventScroll: true });
  };
  toggle.parentElement.addEventListener('keydown', (event) => {
    if (menu.hidden) return;
    if (event.key === 'Escape') {
      event.stopPropagation();
      close();
    } else if (event.key === 'ArrowUp' || event.key === 'ArrowDown') {
      event.preventDefault();
      const i = choices.indexOf(document.activeElement) + (event.key === 'ArrowUp' ? -1 : 1);
      choices[(i + choices.length) % choices.length].focus();
    }
  });
  function outside(event) {
    if (!menu.hidden && !toggle.parentElement.contains(event.target)) close(false);
  }
  document.addEventListener('pointerdown', outside);
  document.addEventListener('focusin', outside);
  let saved;
  try {
    saved = localStorage.getItem(preference);
  } catch {
    // The default is also used when browser storage is unavailable.
  }
  apply(themes.some(([id]) => id === saved) ? saved : themes[0][0]);
}
