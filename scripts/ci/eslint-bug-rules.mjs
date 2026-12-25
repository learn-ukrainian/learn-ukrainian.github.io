// The repository's ESLint setup, limited to rules that would have caught a real defect here.
// Old sites are counted in eslint-suppressions.json; ESLint fails on a new site and on a stale count.
import base from '../../eslint.config.mjs';

const RULES = {
    // #6785: the practice page computed a "today" ring on every render and never showed it.
    '@typescript-eslint/no-unused-vars': [
        'error',
        { argsIgnorePattern: '^_', varsIgnorePattern: '^_', caughtErrors: 'none' },
    ],
};

const parsersAndPlugins = base
    .map((entry) => Object.fromEntries(Object.entries(entry).filter(([key]) => key !== 'rules')))
    .filter((entry) => Object.keys(entry).length > 0);

export default [
    { ignores: ['**/node_modules/', '**/dist/', '**/.astro/', 'site/public/'] },
    ...parsersAndPlugins,
    // Directives for rules that do not run here are not stale.
    { linterOptions: { reportUnusedDisableDirectives: 'off' }, rules: RULES },
];
