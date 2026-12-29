import globals from 'globals';
const rules = {
  'no-undef': 'error',
  'no-unreachable': 'error',
  'no-dupe-keys': 'error',
  'no-constant-condition': 'error',
  'no-unused-vars': ['error', { args: 'after-used', argsIgnorePattern: '^_' }],
  'no-eval': 'error',
  'no-new-func': 'error',
  'no-implied-eval': 'error',
  'no-unsafe-finally': 'error',
  'no-prototype-builtins': 'error',
  'no-fallthrough': 'error',
  'no-self-assign': 'error',
  'no-async-promise-executor': 'error',
};
export default [
  { files: ['app/**/*.mjs'], languageOptions: { globals: globals.browser }, rules },
  { files: ['tools/**/*.{mjs,cjs}', 'tests/**/*.mjs'], languageOptions: { globals: globals.node }, rules },
];
