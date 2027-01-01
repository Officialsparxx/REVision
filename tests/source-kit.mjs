// What ships must be complete. tools/release.py lists the guides in the app kits and
// tools/community-files.txt the files in the source kit.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { posix } from 'node:path';

const root = new URL('../', import.meta.url);
const exists = (name) => existsSync(new URL(name, root));
const read = (name) => readFileSync(new URL(name, root), 'utf8');
const links = (name) =>
  [...read(name).matchAll(/\]\((?!<?(?:https?|mailto):)([^)\s]+)\)/g)]
    .map(([, link]) => link.split('#')[0])
    .filter(Boolean)
    .map((link) => posix.join(posix.dirname(name), link));

const kit = read('tools/community-files.txt').split(/\r?\n/).filter(Boolean);
const files = exists('.git')
  ? execFileSync('git', ['ls-files', '-z'], { cwd: root, encoding: 'utf8' }).split('\0')
  : kit;
// The links in this template lead to files that are generated next to its copy.
const template = 'vehicles/gp97/assembly/guide.md';
const guides = files.filter((name) => name.endsWith('.md') && name !== template && exists(name));
const broken = guides.flatMap((name) =>
  links(name)
    .filter((link) => !exists(link))
    .map((link) => name + ' → ' + link)
);
assert.deepEqual(broken, [], 'Links must lead to files in the repository');

const list = read('tools/release.py').match(/for name in \[([^\]]+)\]:/);
assert.ok(list, 'Cannot find the list of packaged guides in tools/release.py');
const shipped = [...list[1].matchAll(/"([^"]+)"/g)].map(([, name]) => name);
const missing = shipped
  .filter((name) => name.endsWith('.md'))
  .flatMap((name) =>
    links(name)
      .filter((link) => !shipped.includes(link) && !link.startsWith('hardware/'))
      .map((link) => name + ' → ' + link)
  );
assert.deepEqual(missing, [], 'Use a full web address for guides outside the app kits');

const manifest = JSON.parse(read('package.json'));
const lock = JSON.parse(read('package-lock.json'));
assert.equal(manifest.license, 'GPL-3.0-or-later');
assert.equal(lock.packages[''].license, manifest.license);
assert.ok(read('NOTICE').includes('SPDX-License-Identifier: ' + manifest.license));
for (const name of ['LICENSE', 'NOTICE']) {
  assert.ok(kit.includes(name) && shipped.includes(name), 'Missing software notice in kit: ' + name);
}

const suites = manifest.scripts.test.match(/tests\/[\w-]+\.mjs/g);
assert.deepEqual(
  suites.filter((name) => !kit.includes(name)),
  [],
  'The source kit needs every suite of npm test'
);
assert.deepEqual(
  kit.filter((name) => !exists(name)),
  [],
  'The source kit lists files that do not exist'
);
console.log(
  guides.length,
  'guides,',
  shipped.length,
  'packaged files and',
  kit.length,
  'source files agree.'
);
