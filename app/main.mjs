import {
  $,
  el,
  ico,
  button,
  info,
  links,
  supportMenu,
  dialog,
  closeDialog,
  div,
  small,
  title,
  txt,
  note,
  pressed,
  changeUnits,
  preservePanel,
} from './ui.mjs';
import { startHardware } from './hardware.mjs';
import { startGarage, selected, refreshModel } from './garage.mjs';
import { localModels } from './model-downloads.mjs';
import { startLayout } from './layout.mjs';
import { startEngine } from './engines/studio.mjs';
import { refreshGuides, suspend } from './stage.mjs';
import { openReferences } from './references.mjs';
import { contribute } from './contribute.mjs';
import { closeBench } from './bench.mjs';
import { brandLockup, saveLogo, setupThemes } from './appearance.mjs';

const { brand } = info;
let current = 'garage';
function parts() {
  const { car, variant, body } = selected();
  startLayout(car, variant, switchTo, body);
}
function switchTo(page, id) {
  if (page === 'engine' ? !info.geometry.series : !['garage', 'hardware', 'contribute', 'references', 'layout'].includes(page)) return;
  closeBench();
  const commit = page === 'contribute',
    library = page === 'references';
  const changed = page !== current;
  $('viewer').hidden = commit || library;
  $('community').hidden = !commit;
  $('references').hidden = !library;
  $('units').hidden = commit || library;
  $('saveView').hidden = commit || library;
  for (const b of $('nav').children) pressed(b, b.dataset.page === (page === 'layout' ? 'garage' : page));
  if (changed) {
    expandViewer(false);
    $('viewer').scrollTop = 0;
    $('inspector').scrollTop = 0;
    $('community').scrollTop = 0;
  }
  current = page;
  if (library) {
    suspend();
    openReferences(switchTo, id);
  } else if (commit) {
    suspend();
    contribute(switchTo);
  } else if (page === 'hardware') startHardware(id);
  else if (page === 'layout') parts();
  else if (page === 'engine') startEngine(id);
  else startGarage(switchTo);
}
$('brand').onclick = () => switchTo('garage');
setupThemes(refreshGuides);
function expandViewer(expanded) {
  $('viewer').classList.toggle('expanded', expanded);
  $('inspector').hidden = expanded;
  const button = $('expand');
  pressed(button, expanded);
  button.title = expanded ? 'Restore settings panel' : 'Expand viewport';
  button.setAttribute('aria-label', button.title);
  button.querySelector('use').setAttribute('href', expanded ? '#collapseIcon' : '#expandIcon');
}
$('expand').onclick = () => expandViewer(!$('inspector').hidden);
$('viewer').addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && $('inspector').hidden && $('surface').dataset.measure !== 'true')
    expandViewer(false);
});
$('closeDialog').onclick = closeDialog;
function addEngineTab() {
  if (!info.geometry.series || $('nav').querySelector('[data-page="engine"]')) return;
  const tab = el('button', '', ico('cube'), 'Engine');
  tab.type = 'button';
  tab.dataset.page = 'engine';
  pressed(tab, current === 'engine');
  tab.onclick = () => switchTo('engine');
  $('nav').firstElementChild.after(tab);
  $('nav').classList.add('withEngine');
}
addEngineTab();
for (const b of $('nav').children) b.onclick = () => switchTo(b.dataset.page);
$('about').onclick = () => {
  const count = info.fleet.cars.reduce((n, c) => n + c.variants.length, 0);
  const studies = info.fleet.cars.flatMap((c) => c.variants).filter((v) => v.asset || v.exteriorStudy).length +
    (info.geometry.review?.applications?.length ?? Number(!!info.geometry.review));
  let edition = studies ? 'Community preview' : 'Core preview';
  if (info.geometry.review) edition = (info.geometry.stock ? 'Stock' : 'Core') +
    (info.geometry.review.cabinViews ? ' · Local body and cabin study' : ' · Local exterior study');
  else if (info.desktopModel) edition = 'Windows preview';
  else if (info.geometry.mod) edition = 'Full private study';
  else if (info.geometry.cut) edition = 'Stock and Cut study';
  else if (info.geometry.series) edition = 'Stock preview';
  if (info.geometry.gp97) edition = info.geometry.stock ? 'Private with Grand Prix study' : 'Local Grand Prix study';
  dialog(
    brand.name + '   /   ' + brand.build,
    brandLockup(),
    button('Save logo as SVG', saveLogo, 'minor', 'download'),
    div('eyebrow', edition),
    div('stack', small('Project path · ' + brand.maintainer + '/' + brand.projectSlug), supportMenu()),
    title(brand.tagline),
    txt(
      info.desktopModel
        ? 'The catalog and installed models work offline. Use Download full sized version in Garage to install a model from GitHub or a matching ZIP beside REVision.exe.'
        : 'Explore the included vehicles or enter specifications for a personal build. This file works offline. External links and hosted downloads need an internet connection.'
    ),
    txt(
      count +
        ' catalog configurations · ' +
        studies +
        ' assembly studies · ' +
        info.hardware.parts.length +
        ' downloadable STEP solids'
    ),
    title('Questions and discussion', 3),
    links([['REVision and WRAITH Facebook group', 'https://www.facebook.com/groups/1829332021622691']]),
    title('Reading the model', 3),
    txt(
      info.desktopModel
        ? localModels.state.ready
          ? 'The stock Riviera is installed. Garage uses the matching engine for each 1997 trim. Other supported years share the exterior only.'
          : 'Choose the 1997 Buick Riviera to install the detailed body, cabin and both 3800 engine options.'
        : info.geometry.gp97
          ? info.geometry.gp97.assembly
            ? 'Choose the US 1997 Grand Prix GTP sedan. Body study isolates the cockpit, hubs, L67 engine bay and underbody. The assembly includes estimated surfaces and schematic routes.'
            : 'Select Pontiac, Grand Prix, 1997, GTP and Sedan for the visual exterior study. Body study isolates individual parts and exports assembled surfaces. The cabin, underbody and mounting geometry remain unresolved.'
          : studies
            ? 'Garage opens the detailed 1997 Riviera, a shared 1997 exterior for supported Rivieras, or the preliminary 1997 Grand Prix GTP cradle where applicable. Try Open hood and Open trunk on the Riviera. Reassemble returns both panels and separated parts to their original positions.'
            : 'Core opens dimension diagrams. Use REVision for Windows to install the detailed Riviera.'
    ),
    small(
      'For cars without a detailed exterior, choose Show emergency placeholder in Dimensions to see an estimated body. Changing vehicles clears that choice.'
    ),
    note(
      'The ruler measures between two visible mesh points. Unknown geometry, hidden layers, incomplete parts and model error can change a result. Hardware and vehicle fit require separate checks.',
      true
    ),
    title('Working locally', 3),
    ...(info.desktopModel
      ? [small('Installed packages stay in %LOCALAPPDATA%\\REVision\\Models for your Windows account.')]
      : []),
    small(
      'Use Add or open for other vehicles. In Parts layout you can import STL files and arrange hardware. Save projects, layouts and evidence separately before closing. Nothing is uploaded, merged or published by this app.'
    ),
    small(
      'Keyboard controls in the 3D view include + and − for zoom and F to fit. Esc exits the ruler. Change display units in the header.'
    ),
    button('Software credits', () => dialog('Software credits', el('pre', 'document', info.license)))
  );
};
$('units').onclick = (event) => {
  const choice = event.target.closest('button');
  if (!choice || choice.getAttribute('aria-pressed') === 'true') return;
  changeUnits(choice.dataset.unit);
  if (!$('bench').hidden) return;
  preservePanel($('inspector'), () =>
    current === 'hardware' ? startHardware() : current === 'layout' ? parts() : current === 'engine' ? startEngine() : startGarage()
  );
};
async function start() {
  if (info.desktopModel) {
    window.addEventListener('revision-model-change', ({ detail }) => {
      addEngineTab();
      refreshModel(detail, current === 'garage' && $('bench').hidden);
    });
    $('loading').textContent = 'Checking installed models…';
    await localModels.restore();
    $('loading').textContent = 'Preparing 3D model…';
    addEngineTab();
    if (current !== 'garage') return;
  }
  const engineLink = new URLSearchParams(location.hash.slice(1));
  if (info.geometry.study && engineLink.has('3800'))
    switchTo('engine', {
      build: engineLink.get('3800'),
      donor: engineLink.get('donor'),
      pair: engineLink.get('pair'),
    });
  else switchTo('garage');
}
start();
