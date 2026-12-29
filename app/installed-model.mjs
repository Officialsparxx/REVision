// This origin exists only inside the Windows app. The native host owns the
// pinned URL, the cache directory, and the atomic download. No remote page or
// imported vehicle can provide a URL, file name or path to the host.
import { installedEngine, pairId, validateSeries } from './engines/assembly.mjs';
import { allNative } from './native-geometry.mjs';

export async function modelResource(name, method = 'GET') {
  const response = await fetch('/model/' + name, {
    method,
    cache: 'no-store',
    credentials: 'omit',
    redirect: 'error',
    headers: { 'X-REVision': '1' },
  });
  if (!response.ok) {
    const message = {
      404: 'The matching stock ZIP is missing. Place the file beside REVision.exe and try again.',
      409: 'An installation is already running.',
      422: 'The file failed verification. Use the matching original stock package.',
      502: 'The download was interrupted. Check your connection and try again.',
      507: 'REVision could not save the model. Check free space and folder access.',
    }[response.status];
    throw Error(message || 'Could not read the local REVision model library.');
  }
  return response;
}

export function attachModel(info, stock, series) {
  if (info.desktopModel !== pairId || info.geometry.stock || info.geometry.series)
    throw Error('This model cannot replace an existing assembly.');
  if (!allNative(stock) || !allNative(series)) throw Error('This package needs original-resolution surfaces.');
  validateSeries({ stock, series });
  const car = info.fleet.cars.find(
    (c) => !c.record && c.origin === 'US' && c.make === 'Buick' && c.model === 'Riviera' && c.year === 1997
  );
  const primary = car?.variants.find((v) => installedEngine(car, v) === 'L67');
  const base = car?.variants.find((v) => installedEngine(car, v) === 'L36');
  if ([primary, base].some((v) => v?.modelDownloads?.Coupe !== pairId))
    throw Error('The vehicle catalog does not match this installation.');
  // Change the existing catalog objects only after checking the complete pair.
  // Other years still go through the shared-body rules. Never grant a swap host.
  Object.assign(info.geometry, { stock, series });
  primary.asset = 'riviera';
  primary.note = 'Original-resolution stock reconstruction. Attachment geometry remains unverified.';
  base.note = 'The L36 installation uses the shared 1997 reference body.';
}

export function modelLibrary(info, read = modelResource) {
  const state = { busy: false, error: '', ready: false };
  async function load(install) {
    if (state.busy || state.ready || info.desktopModel !== pairId) return false;
    state.busy = true;
    state.error = '';
    try {
      const result = install ? await read('install', 'POST') : await read('status');
      const status = await result.text();
      if (status === 'missing' && !install) return false;
      if (status !== 'ready') throw Error('The saved model needs repair. Install the checked file again.');
      const stock = await (await read('stock.json')).json();
      const series = await (await read('series.json')).json();
      attachModel(info, stock, series);
      state.ready = true;
      return true;
    } catch (err) {
      state.error = err.message || 'Could not open this package.';
      return false;
    } finally {
      state.busy = false;
    }
  }
  return { state, restore: () => load(false), install: () => load(true) };
}
