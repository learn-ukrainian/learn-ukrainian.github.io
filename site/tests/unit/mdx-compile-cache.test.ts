// @vitest-environment node
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, readdirSync, realpathSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { unified } from '@astrojs/markdown-remark';
import { afterEach, beforeEach, expect, it } from 'vitest';
import { CACHE_INPUTS, withMdxCache } from '../../plugins/mdx-compile-cache.mjs';

const site = resolve(__dirname, '../..');
const plugin = pathToFileURL(join(site, 'plugins/mdx-compile-cache.mjs')).href;
const shared = { syntaxHighlight: false as const };
const mdx = { optimize: false, srcDir: new URL('file:///site/src/'), sourcemap: false };

let root: string;
let cacheDir: string;
let input: string;
let compiles: number;

beforeEach(() => {
  root = mkdtempSync(join(tmpdir(), 'mdx-compile-cache-'));
  cacheDir = join(root, 'cache');
  input = join(root, 'plugin-data.json');
  writeFileSync(input, '{"version": 1}');
  compiles = 0;
});
afterEach(() => rmSync(root, { recursive: true, force: true }));

/** Compile lessons as one build does, counting what reaches the real compiler. */
async function build(lessons: [string, string][], { options = mdx, dir = cacheDir, frontmatter = {}, collection = 'docs' } = {}) {
  const real = unified();
  const counted = {
    ...real,
    async createMdxRenderer(...args: Parameters<typeof real.createMdxRenderer>) {
      const renderer = await real.createMdxRenderer(...args);
      return {
        process(...lesson: Parameters<typeof renderer.process>) {
          compiles += 1;
          return renderer.process(...lesson);
        },
      };
    },
  };
  const renderer = await withMdxCache(counted, dir, [pathToFileURL(input)]).createMdxRenderer(shared, options);
  const metadata = { name: collection, type: 'build-time' as const, loader: { name: 'glob' }, descriptors: {} };
  compiles = 0;
  return Promise.all(lessons.map(([path, text]) => renderer.process(text, path, frontmatter, { collection: metadata })));
}

const one: [string, string] = ['/site/src/content/docs/a1/one.mdx', '# Перший\n\nСлово.'];
const two: [string, string] = ['/site/src/content/docs/a1/two.mdx', '# Другий'];

it('compiles only the lesson that changed (defect: every build compiles all lessons)', async () => {
  const first = await build([one, two]);
  expect(compiles).toBe(2);
  expect(await build([one, two])).toEqual(first);
  expect(compiles).toBe(0);

  const [changed, kept] = await build([[one[0], '# Змінений'], two]);
  expect(compiles).toBe(1);
  expect(changed.code).toContain('Змінений');
  expect(kept).toEqual(first[1]);

  // A deleted lesson leaves an entry behind that no build asks for.
  expect(await build([two])).toEqual([first[1]]);
  expect(compiles).toBe(0);
});

it('compiles again when anything else that decides the result changes (defect: stale lesson)', async () => {
  await build([one]);
  await build([['/site/src/pages/one.mdx', one[1]]]);
  expect(compiles, 'path').toBe(1);
  await build([one], { frontmatter: { title: 'Нова' } });
  expect(compiles, 'frontmatter').toBe(1);
  await build([one], { collection: 'readings' });
  expect(compiles, 'collection').toBe(1);
  await build([one], { options: { ...mdx, optimize: true } });
  expect(compiles, 'compiler option').toBe(1);
  await build([one], { options: { ...mdx, srcDir: new URL('file:///other/src/') } });
  expect(compiles, 'source directory').toBe(1);
  writeFileSync(input, '{"version": 2}');
  await build([one]);
  expect(compiles, 'plugin, data file or installed version').toBe(1);
});

it('does not keep a lesson whose options have no exact key (defect: two options share one key)', async () => {
  const options = { ...mdx, transform: () => 'closure' };
  await build([one], { options });
  await build([one], { options });
  expect(compiles).toBe(1);
});

it('compiles and repairs a damaged entry (defect: broken page or failed build)', async () => {
  const [good] = await build([one]);
  const [name] = readdirSync(cacheDir);
  const entry = readFileSync(join(cacheDir, name), 'utf8');
  for (const damaged of ['', entry.slice(0, -20), entry.replace('Перший', 'Першии')]) {
    writeFileSync(join(cacheDir, name), damaged);
    expect(await build([one])).toEqual([good]);
    expect(compiles).toBe(1);
    expect(readFileSync(join(cacheDir, name), 'utf8')).toBe(entry);
  }
});

it('builds without a usable directory or input file (defect: the cache fails a build)', async () => {
  const [good] = await build([one]);
  expect(await build([one], { dir: input })).toEqual([good]);
  rmSync(input);
  expect(await build([one])).toEqual([good]);
  expect(compiles).toBe(1);
});

it('lists every file the compiler reads (defect: a changed plugin or data file gives a stale lesson)', () => {
  const lesson = ':::tip\nПорада.\n:::\n\n<TabItem label="Словник">\n\n| Слово | English |\n| --- | --- |\n| вода | water |\n\n</TabItem>';
  const probe = `
    import { siteMarkdown } from ${JSON.stringify(plugin)};
    const renderer = await siteMarkdown('').createMdxRenderer({}, { optimize: false });
    const { code } = await renderer.process(${JSON.stringify(lesson)}, '/lesson.mdx', {});
    if (!code.includes('admonition-tip') || !code.includes('vocab-etymology-link')) throw new Error(code);
  `;
  const compileReading = (paths: string[]) => execFileSync(
    process.execPath,
    ['--permission', ...paths.map((path) => `--allow-fs-read=${path}`), '--input-type=module', '--eval', probe],
    { cwd: site, stdio: 'pipe' },
  );
  const inputs = CACHE_INPUTS.map((path) => join(site, path));
  // A worktree may link node_modules from another place.
  const packages = [join(site, 'node_modules'), realpathSync(join(site, 'node_modules'))];
  compileReading([...packages, ...inputs]);
  // The limit really holds: without the dictionary data the same lesson cannot compile.
  expect(() => compileReading([...packages, ...inputs.filter((path) => !path.includes('manifest'))])).toThrow(/ERR_ACCESS_DENIED/);
});

it('gives Astro the same page from the cache (defect: an Astro update stops using the hook or adds to its result; the report spoils the output of a caller)', () => {
  mkdirSync(join(root, 'src/pages'), { recursive: true });
  symlinkSync(join(site, 'node_modules'), join(root, 'node_modules'), 'dir');
  writeFileSync(join(root, 'src/Island.jsx'), 'export default function Island({ children }) { return <b>{children}</b>; }');
  writeFileSync(join(root, 'src/pages/index.mdx'), [
    '---', 'title: Урок', '---', "import Island from '../Island.jsx';", '',
    '# {frontmatter.title}', '', '<Island client:load>Слово</Island>', '', '<Island client:only="react" />',
  ].join('\n'));
  writeFileSync(join(root, 'astro.config.mjs'), `
    import mdx from '@astrojs/mdx';
    import react from '@astrojs/react';
    import { siteMarkdown } from ${JSON.stringify(plugin)};
    export default { integrations: [mdx(), react()], markdown: { processor: siteMarkdown() } };
  `);
  const page = (dir: string) => {
    const { status, stderr } = spawnSync(join(site, 'node_modules/.bin/astro'), ['build'], {
      cwd: root, encoding: 'utf8', env: { ...process.env, LU_MDX_CACHE_DIR: dir, ASTRO_TELEMETRY_DISABLED: '1' },
    });
    expect(status, stderr).toBe(0);
    // On stderr: mdx_render_gate.py reads JSON from stdout.
    return { html: readFileSync(join(root, 'dist/index.html'), 'utf8'), report: stderr.match(/\[mdx-cache\] .*/)?.[0] };
  };
  const plain = page('');
  expect(plain.html).toContain('astro-island');
  expect(plain.report).toBeUndefined();
  expect(page(cacheDir)).toEqual({ html: plain.html, report: '[mdx-cache] 1 lessons compiled, 0 reused' });
  expect(page(cacheDir)).toEqual({ html: plain.html, report: '[mdx-cache] 0 lessons compiled, 1 reused' });
}, 60_000);

it('keeps the cache out of the public deploy and renews it with every input (defect: stale public page, cold cache)', () => {
  const workflow = (name: string) => readFileSync(join(site, '../.github/workflows', name), 'utf8');
  expect(workflow('deploy-pages.yml')).not.toContain('LU_MDX_CACHE_DIR');
  for (const path of CACHE_INPUTS) {
    // The lockfile inside node_modules is what npm ci makes of the tracked one.
    expect(workflow('ci.yml')).toContain(`'site/${path.replace('node_modules/.', '')}'`);
  }
});
