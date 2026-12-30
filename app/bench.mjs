import { $, el, textAsset, explain } from './ui.mjs';
import { suspend } from './stage.mjs';
import { benchAccuracy } from './accuracy-panel.mjs';

let ticket = 0,
  back;
const topBar = document.querySelector('.top');
export function closeBench() {
  ++ticket;
  $('benchBody').replaceChildren();
  $('bench').hidden = true;
  $('viewer').hidden = false;
  topBar.hidden = false;
  $('saveView').hidden = false;
  $('units').hidden = false;
  $('benchFull').textContent = 'Expand';
}
export async function openBench(host, transmission, study, returnToGarage) {
  if (
    !['riv', 'gp97'].includes(host) ||
    !['original', 'revised'].includes(transmission) ||
    !['install', 'explode', 'case', 'mount', 'drain', 'catalog'].includes(study)
  )
    return;
  const serial = ++ticket;
  back = returnToGarage;
  $('benchName').textContent = '3800   /   Powertrain studies';
  benchAccuracy();
  $('bench').hidden = false;
  $('viewer').hidden = true;
  $('saveView').hidden = true;
  $('units').hidden = true;
  suspend();
  const mount = $('benchBody');
  mount.replaceChildren(el('p', 'wait', 'Preparing the assembly…'));
  try {
    const html = await textAsset('bench');
    if (ticket !== serial) return;
    // Only allowlisted launch values enter the fixed, packaged document.
    const tag = '<html lang="en" data-edition="portable">';
    if (!html.includes(tag)) throw Error('Incompatible bench module.');
    const query = new URLSearchParams({ vehicle: host, tx: transmission, study })
      .toString()
      .replaceAll('&', '&amp;');
    const frame = el('iframe');
    frame.title = 'Powertrain and clearance studies';
    frame.setAttribute(
      'sandbox',
      'allow-scripts allow-popups allow-popups-to-escape-sandbox allow-downloads'
    );
    frame.srcdoc = html.replace(tag, tag.slice(0, -1) + ' data-launch="' + query + '">');
    mount.replaceChildren(frame);
  } catch (err) {
    if (ticket !== serial) return;
    closeBench();
    back();
    explain(err);
  }
}
$('return').onclick = () => {
  closeBench();
  back?.();
};
$('benchFull').onclick = () => {
  topBar.hidden = !topBar.hidden;
  $('benchFull').textContent = topBar.hidden ? 'Restore' : 'Expand';
};
