import {fleetRecords} from './fleet-references.mjs';

// Match identifiers and dimensions without treating a shared number as a fit claim.
export const flags = {
  listed: 'Listed',
  observation:'Example only',
  variant: 'Variant',
  open: 'Unresolved',
  proxy: 'Proxy',
  derived: 'Derived',
  conflict: 'Conflict',
  alternate: 'Reference',
  catalog: 'Catalog lead',
  swap: 'Study source',
  hardware: 'CAD reference',
};
const folded = (s) =>
  String(s || '')
    .normalize('NFKC')
    .toLowerCase()
    .replace(/×/g, 'x')
    .replace(/[\u2010-\u2015]/g, '-');
const compact = (s) => folded(s).replace(/[^a-z0-9.]+/g, '');
export function indexRecords(records) {
  return records.map((d) => {
    const name = d.name || d.title;
    const text = [
      d.num,
      name,
      d.kind,
      d.area,
      d.size,
      d.value,
      d.locator,
      d.role,
      d.fit,
      d.note,
      d.side,
      d.source,
      d.ref,
      d.group,
      d.aliases?.join(' '),
    ]
      .filter(Boolean)
      .join(' ');
    return {
      item: d,
      all: folded(text),
      normalized: compact(text),
      number: compact(d.num),
      heading: folded(name),
    };
  });
}
export function search(records, query, group = '', area = '', status = '') {
  const q = folded(query).trim(),
    id = compact(q);
  const tokens = q
    .split(/\s+/)
    .map((s) => [s, compact(s)])
    .filter(([raw]) => raw);
  const rows = [];
  for (const r of records) {
    const item = r.item;
    if ((group && item.group !== group) || (area && item.area !== area) || (status && item.status !== status))
      continue;
    if (
      !tokens.every(
        ([raw, small]) => r.all.includes(raw) || (small.length > 1 && r.normalized.includes(small))
      )
    )
      continue;
    const score =
      id && r.number === id
        ? 9
        : q && r.heading.startsWith(q)
          ? 7
          : q && r.heading.includes(q)
            ? 5
            : item.group === 'facts'
              ? 3
              : item.group === 'hardware'
                ? 2
                : item.group === 'catalog'
                  ? 1
                  : 0;
    rows.push({ item, score });
  }
  return rows.sort((a, b) => b.score - a.score).map((r) => r.item);
}
export function candidate(item, parts) {
  const direct = parts.find((p) => p.id === item.partID || (p.part && p.part === item.num));
  if (direct) return { part: direct, direct: true };
  if (!/\b(bolts?|screws?)\b/i.test(item.name || item.title || '')) return null;
  const label = folded(item.size || item.value).replace(/\s+/g, '');
  const match = /^m(\d+(?:\.\d+)?)x(\d*\.?\d+)x(\d+(?:\.\d+)?)(?:mm)?(?:$|[·,;(])/.exec(label);
  if (!match) return null;
  const [d, p, l] = match.slice(1).map(Number);
  const part = parts.find((r) => r.kind === 'screw' && r.diameter === d && r.pitch === p && r.length === l);
  return part ? { part, direct: false } : null;
}
export function makeLines(item, groupLabel) {
  return [
    groupLabel,
    item.area,
    item.num ? 'Part number ' + item.num : null,
    item.name || item.title,
    item.role,
    item.size || item.value,
    item.locator || item.kind,
    flags[item.status] || 'Source lead',
    item.note,
    item.url,
    item.partUrl,
    ...(item.related||[]).map(([name,url])=>name+' · '+url),
  ]
    .filter(Boolean)
    .join('\n');
}
export function vehicleAndHardwareReferences(info) {
  const result = [];
  for (const car of info.fleet.cars)
    for (const set of car.dimensionSets || []) {
      const [title, url] = info.fleet.sources[set.source];
      const vehicle = [car.year, car.make, car.model, ...(set.trims || [])].join(' ');
      const text = Object.entries(set.values)
        .map(([k, v]) => k.replace(/([A-Z])/g, ' $1').toLowerCase() + ' ' + v + ' ' + set.unit)
        .join(' · ');
      result.push({
        group: 'vehicles',
        area: car.model,
        aliases: car.aliases,
        source: set.source,
        name: vehicle + ' · ' + set.label,
        value: text,
        locator: title,
        url,
        note: set.note,
        status: 'alternate',
      });
    }
  result.push(...fleetRecords(info.fleet));
  const hub = info.hub;
  for (const record of hub?.alternatives || []) {
    const [locator, url, description] = hub.sources.find(([title]) =>
      title.includes(record.source + ' 513121')
    );
    result.push({
      group: 'vehicles',
      area: 'Riviera',
      source: record.source,
      num: '513121',
      kind: 'Front wheel hub',
      name: hub.description + ' · ' + record.source,
      locator,
      url,
      role: '1997 Buick Riviera front wheel hub',
      value:
        hub.studCount +
        ' × ' +
        hub.pitchCircle +
        ' mm · Wheel pilot ' +
        hub.wheelPilot +
        ' mm · Brake pilot ' +
        hub.brakePilot +
        ' mm · Flange ' +
        hub.flange +
        ' mm · Hub pilot ' +
        record.hubPilot +
        ' mm · Offset ' +
        record.offset +
        ' mm',
      note:
        description +
        ' The hub pilot and flange offset differ between listings. Use the front wheel example in Parts layout to compare dimensions.',
      status: 'conflict',
    });
  }
  for (const part of info.hardware.parts) {
    const links = part.sources.map((id) => info.hardware.sources[id]);
    result.push({
      group: 'hardware',
      area: 'Hardware',
      source: part.id,
      name: part.title,
      num: part.part || part.id,
      value: [
        part.thread,
        part.flats ? 'Hex ' + part.flats + ' mm' : null,
        part.length ? 'Length ' + part.length + ' mm' : null,
        part.outside ? 'OD ' + Number(part.outside.toFixed(4)) + ' mm' : null,
      ]
        .filter(Boolean)
        .join(' · '),
      locator: links[0].title,
      url: links[0].url,
      kind: part.family,
      note: part.limitations,
      partID: part.id,
      status: 'hardware',
    });
  }
  return result;
}
