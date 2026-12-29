import { readFile, stat } from 'node:fs/promises';
import { checkRecord } from '../app/records.mjs';
if (process.argv.length < 3) {
  console.error('Usage: node tools/check.mjs <evidence.json> ...');
  process.exitCode = 2;
}
for (const file of process.argv.slice(2)) {
  try {
    const info = await stat(file);
    if (!info.isFile() || info.size > 512000) throw Error('Expected one JSON document up to 500 KiB');
    const input = JSON.parse((await readFile(file, 'utf8')).replace(/^\uFEFF/, ''));
    const report = checkRecord(input);
    if (report.errors.length) process.exitCode = 1;
    console.log(file, report.errors.length ? 'NEEDS CHANGES' : 'READY FOR MANUAL REVIEW');
    for (const msg of report.errors) console.log('Error •', msg);
    for (const msg of report.cautions) console.log('Review •', msg);
  } catch (err) {
    console.error(file, err.message);
    process.exitCode = 1;
  }
}
