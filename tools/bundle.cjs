// Only audited application code is bundled. No code is loaded from user projects.
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const engine = require('esbuild');
if (engine.version !== '0.28.2') throw Error('Unexpected esbuild version');
engine.buildSync({
  absWorkingDir: root,
  entryPoints: ['app/main.mjs'],
  bundle: true,
  minify: true,
  charset: 'utf8',
  legalComments: 'inline',
  target: 'es2022',
  platform: 'browser',
  format: 'iife',
  outfile: process.argv[2],
  nodePaths: [process.env.NODE_PATH || path.join(root, 'node_modules')],
});
