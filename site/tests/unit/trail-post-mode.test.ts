// @vitest-environment node

import { execFileSync } from 'node:child_process';
import {
  chmodSync,
  existsSync,
  mkdtempSync,
  mkdirSync,
  readFileSync,
  rmSync,
  symlinkSync,
  writeFileSync,
} from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { afterEach, describe, expect, test } from 'vitest';
import {
  TRAIL_POST_MARKER_FILENAME,
  TRAIL_POST_NOTICE_ATTR,
  TRAIL_POST_NOTICE_TEXT,
  TRAIL_POST_PREVIEW_CACHE_DIR,
  TRAIL_POST_PREVIEW_OUT_DIR,
  TRAIL_POST_PREVIEW_VITE_CACHE_DIR,
  TrailPostModeError,
  assertNoTrailPostPreviewArtifact,
  assertPagesBuildIsolated,
  isTrailPostPreview,
  resolveTrailPostMode,
} from '../../src/lib/trail-post-mode.mjs';
import {
  TRAIL_POST_REPLACE_DIR,
  assertPreviewReadyToServe,
  cleanTrailPostPreviewOutDir,
  discoverTrailPostReplacements,
  finalizeTrailPostPreviewBuild,
} from '../../plugins/trail-post-preview.mjs';

const SITE_ROOT = resolve(__dirname, '../..');
const ASTRO_CONFIG_URL = pathToFileURL(join(SITE_ROOT, 'astro.config.mjs')).href;
const ASTRO_BIN = join(SITE_ROOT, 'node_modules/.bin/astro');
const tempDirs: string[] = [];

function makeTempDir(prefix: string): string {
  const dir = mkdtempSync(join(tmpdir(), prefix));
  tempDirs.push(dir);
  return dir;
}

afterEach(() => {
  while (tempDirs.length > 0) {
    const dir = tempDirs.pop();
    if (dir) rmSync(dir, { recursive: true, force: true });
  }
});

describe('LU_TRAIL_POST build-mode switch (TP-00)', () => {
  test('resolves unset, empty, off, and preview and fails closed on any other value (defect class: trail_post_mode_invalid_value_accepted)', () => {
    expect(resolveTrailPostMode({})).toBe('off');
    expect(resolveTrailPostMode({ LU_TRAIL_POST: undefined })).toBe('off');
    expect(resolveTrailPostMode({ LU_TRAIL_POST: '' })).toBe('off');
    expect(resolveTrailPostMode({ LU_TRAIL_POST: 'off' })).toBe('off');
    expect(isTrailPostPreview({ LU_TRAIL_POST: 'off' })).toBe(false);

    expect(resolveTrailPostMode({ LU_TRAIL_POST: 'preview' })).toBe('preview');
    expect(isTrailPostPreview({ LU_TRAIL_POST: 'preview' })).toBe(true);

    for (const invalid of ['release', 'on', '1', 'true', 'OFF', 'Preview', ' preview ', '   ', null, 1]) {
      expect(
        () => resolveTrailPostMode({ LU_TRAIL_POST: invalid }),
        `expected invalid value ${JSON.stringify(invalid)} to fail closed`,
      ).toThrow(TrailPostModeError);
    }
  });

  test('rejects simultaneous previews before certified cards can conflict with noindex and the missing sitemap', () => {
    expect(() => resolveTrailPostMode({ LU_TRAIL_POST: 'preview', ATLAS_WORD_CARD_PREVIEW: '1' }))
      .toThrow(TrailPostModeError);
    expect(resolveTrailPostMode({ LU_TRAIL_POST: 'preview', ATLAS_WORD_CARD_PREVIEW: '0' })).toBe('preview');
    expect(resolveTrailPostMode({ ATLAS_WORD_CARD_PREVIEW: '1' })).toBe('off');
  });

  test('astro.config.mjs in off mode loads zero Trail Post modules, keeps analytics and sitemap, and stays side-effect-free for the MDX compiler (defect class: trail_post_off_config_leaks_preview_modules_or_breaks_mdx_import)', () => {
    const configSource = readFileSync(join(SITE_ROOT, 'astro.config.mjs'), 'utf8');
    // No static top-level import from src/trail-post/ or plugins/trail-post-preview.mjs.
    expect(configSource).not.toMatch(/^\s*import\s+[^\n]*trail-post\/|^\s*import\s+[^\n]*trail-post-preview/m);

    const probe = `
      const { default: config } = await import(${JSON.stringify(ASTRO_CONFIG_URL)});
      const { markdownConfigDefaults } = await import('@astrojs/internal-helpers/markdown');
      const renderer = await config.markdown.processor.createMdxRenderer(
        { ...markdownConfigDefaults, ...config.markdown },
        { optimize: false, srcDir: new URL('./src/', ${JSON.stringify(ASTRO_CONFIG_URL)}), sourcemap: false },
      );
      const rendered = await renderer.process('Hello **world**', process.cwd() + '/src/content/docs/__tp00_probe__.mdx', {});
      console.log(JSON.stringify({
        outDir: config.outDir ?? null,
        cacheDir: config.cacheDir ?? null,
        viteCacheDir: config.vite?.cacheDir ?? null,
        integrations: (config.integrations ?? []).map((i) => i?.name ?? null),
        mdxCompiled: typeof rendered?.code === 'string' && rendered.code.length > 0,
      }));
    `;

    for (const modeEnv of [{}, { LU_TRAIL_POST: '' }, { LU_TRAIL_POST: 'off' }]) {
      const env = { ...process.env, ...modeEnv };
      if (!('LU_TRAIL_POST' in modeEnv)) delete env.LU_TRAIL_POST;
      const stdout = execFileSync(process.execPath, ['--input-type=module', '-e', probe], {
        cwd: SITE_ROOT,
        env,
        timeout: 9_000,
        encoding: 'utf8',
      });
      const summary = JSON.parse(stdout.trim());
      expect(summary.outDir).toBeNull();
      expect(summary.cacheDir).toBeNull();
      expect(summary.viteCacheDir).toBeNull();
      expect(summary.integrations).toContain('goatcounter-analytics');
      expect(summary.integrations).toContain('@astrojs/sitemap');
      expect(summary.integrations).not.toContain('trail-post-preview');
      expect(summary.mdxCompiled).toBe(true);
    }
  }, 30_000);

  test('astro.config.mjs in preview mode isolates outDir/caches, drops analytics and sitemap, and fails closed on unknown values (defect class: trail_post_preview_config_missing_isolation_or_analytics_suppression)', () => {
    const probe = `
      const { default: config } = await import(${JSON.stringify(ASTRO_CONFIG_URL)});
      console.log(JSON.stringify({
        outDir: config.outDir ?? null,
        cacheDir: config.cacheDir ?? null,
        viteCacheDir: config.vite?.cacheDir ?? null,
        integrations: (config.integrations ?? []).map((i) => i?.name ?? null),
      }));
    `;

    const stdout = execFileSync(process.execPath, ['--input-type=module', '-e', probe], {
      cwd: SITE_ROOT,
      env: { ...process.env, LU_TRAIL_POST: 'preview', ATLAS_WORD_CARD_PREVIEW: '0' },
      timeout: 14_000,
      encoding: 'utf8',
    });
    const summary = JSON.parse(stdout.trim());
    expect(summary.outDir).toBe(`./${TRAIL_POST_PREVIEW_OUT_DIR}`);
    expect(summary.cacheDir).toBe(`./${TRAIL_POST_PREVIEW_CACHE_DIR}`);
    expect(summary.viteCacheDir).toBe(TRAIL_POST_PREVIEW_VITE_CACHE_DIR);
    expect(summary.integrations).toContain('trail-post-preview');
    expect(summary.integrations).not.toContain('goatcounter-analytics');
    expect(summary.integrations).not.toContain('@astrojs/sitemap');

    expect(() =>
      execFileSync(process.execPath, ['--input-type=module', '-e', probe], {
        cwd: SITE_ROOT,
        env: { ...process.env, LU_TRAIL_POST: 'release' },
        timeout: 14_000,
        encoding: 'utf8',
        stdio: 'pipe',
      }),
    ).toThrow(/Invalid LU_TRAIL_POST value "release"/);
  }, 30_000);

  test('mirror directory discovers existing replacements and fails closed on missing originals, symlinks, or self-mirrors (defect class: trail_post_mirror_missing_original_or_symlink_accepted)', () => {
    const realMap = discoverTrailPostReplacements(SITE_ROOT);
    expect(realMap.get(resolve(SITE_ROOT, 'src/layouts/CourseLayout.astro'))).toBe(
      resolve(SITE_ROOT, `${TRAIL_POST_REPLACE_DIR}/layouts/CourseLayout.astro`),
    );

    // Missing original must stop preview discovery with a clear message.
    const missingOriginalFixture = makeTempDir('lu-tp00-missing-');
    mkdirSync(join(missingOriginalFixture, TRAIL_POST_REPLACE_DIR, 'layouts'), { recursive: true });
    writeFileSync(join(missingOriginalFixture, TRAIL_POST_REPLACE_DIR, 'layouts/Ghost.astro'), '<p>ghost</p>');
    expect(() => discoverTrailPostReplacements(missingOriginalFixture)).toThrow(
      /has no existing original at "src\/layouts\/Ghost\.astro"/,
    );

    // Symlink inside replace/ must be refused.
    const symlinkFixture = makeTempDir('lu-tp00-symlink-');
    mkdirSync(join(symlinkFixture, 'src/layouts'), { recursive: true });
    mkdirSync(join(symlinkFixture, TRAIL_POST_REPLACE_DIR, 'layouts'), { recursive: true });
    writeFileSync(join(symlinkFixture, 'src/layouts/Real.astro'), '<p>real</p>');
    symlinkSync(
      join(symlinkFixture, 'src/layouts/Real.astro'),
      join(symlinkFixture, TRAIL_POST_REPLACE_DIR, 'layouts/Real.astro'),
    );
    expect(() => discoverTrailPostReplacements(symlinkFixture)).toThrow(/must not be a symlink/);

    // Mirror targeting src/trail-post/... itself must be refused.
    const selfMirrorFixture = makeTempDir('lu-tp00-self-');
    mkdirSync(join(selfMirrorFixture, 'src/trail-post'), { recursive: true });
    mkdirSync(join(selfMirrorFixture, TRAIL_POST_REPLACE_DIR, 'trail-post'), { recursive: true });
    writeFileSync(join(selfMirrorFixture, 'src/trail-post/strings.ts'), 'export const x = 1;');
    writeFileSync(join(selfMirrorFixture, TRAIL_POST_REPLACE_DIR, 'trail-post/strings.ts'), 'export const x = 2;');
    expect(() => discoverTrailPostReplacements(selfMirrorFixture)).toThrow(/outside src\/trail-post/);
  });

  test('isolated Astro + MDX preview build replaces mirrored layout, static/dynamic pages, extensionless modules, and MDX starlight-compat components with scoped styles while leaving off mode untouched (defect class: trail_post_preview_mirror_mdx_pages_or_css_broken)', () => {
    const fixture = makeTempDir('lu-tp00-astro-');
    symlinkSync(join(SITE_ROOT, 'node_modules'), join(fixture, 'node_modules'), 'dir');
    mkdirSync(join(fixture, 'src/layouts'), { recursive: true });
    mkdirSync(join(fixture, 'src/lib'), { recursive: true });
    mkdirSync(join(fixture, 'src/pages'), { recursive: true });
    mkdirSync(join(fixture, 'src/starlight-compat'), { recursive: true });
    mkdirSync(join(fixture, TRAIL_POST_REPLACE_DIR, 'layouts'), { recursive: true });
    mkdirSync(join(fixture, TRAIL_POST_REPLACE_DIR, 'lib'), { recursive: true });
    mkdirSync(join(fixture, TRAIL_POST_REPLACE_DIR, 'pages'), { recursive: true });
    mkdirSync(join(fixture, TRAIL_POST_REPLACE_DIR, 'starlight-compat'), { recursive: true });
    mkdirSync(join(fixture, 'public'), { recursive: true });

    writeFileSync(join(fixture, 'public/count.js'), '/* analytics */');
    writeFileSync(join(fixture, 'public/robots.txt'), 'User-agent: *\nAllow: /\n');

    // Original helper (imported without extension) + mirrored replacement
    writeFileSync(join(fixture, 'src/lib/label.ts'), `export const SITE_LABEL = 'Original Label';\n`);
    writeFileSync(
      join(fixture, TRAIL_POST_REPLACE_DIR, 'lib/label.ts'),
      `export const SITE_LABEL = 'Trail Post Label';\n`,
    );

    // Original starlight-compat Tabs/TabItem + mirrored replacements used inside MDX
    writeFileSync(
      join(fixture, 'src/starlight-compat/index.ts'),
      `export { default as Tabs } from './Tabs.astro';\nexport { default as TabItem } from './TabItem.astro';\n`,
    );
    writeFileSync(
      join(fixture, 'src/starlight-compat/Tabs.astro'),
      `<div class="orig-tabs"><slot /></div>\n<style>.orig-tabs { border: 1px solid gray; }</style>\n`,
    );
    writeFileSync(
      join(fixture, 'src/starlight-compat/TabItem.astro'),
      `---\nconst { label } = Astro.props;\n---\n<section class="orig-tab-item" data-tab={label}><slot /></section>\n`,
    );
    writeFileSync(
      join(fixture, TRAIL_POST_REPLACE_DIR, 'starlight-compat/Tabs.astro'),
      `<div class="tp-tabs" data-tp-tabs="1"><slot /></div>\n<style>.tp-tabs { border: 2px solid green; }</style>\n`,
    );
    writeFileSync(
      join(fixture, TRAIL_POST_REPLACE_DIR, 'starlight-compat/TabItem.astro'),
      `---\nconst { label } = Astro.props;\n---\n<section class="tp-tab-item" data-tp-tab={label}><slot /></section>\n<style>.tp-tab-item { padding: 4px; }</style>\n`,
    );

    // Original layout + mirrored layout wrapping original
    writeFileSync(
      join(fixture, 'src/layouts/Base.astro'),
      `---
import { SITE_LABEL } from '../lib/label';
const { title } = Astro.props;
---
<html><head><title>{title}</title><slot name="head" /></head><body><header>{SITE_LABEL}</header><main><slot /></main></body></html>
<style>.orig-layout { color: blue; }</style>
`,
    );
    writeFileSync(
      join(fixture, TRAIL_POST_REPLACE_DIR, 'layouts/Base.astro'),
      `---
import Base from '../../../layouts/Base.astro';
const props = Astro.props;
---
<Base {...props}>
  <Fragment slot="head"><meta name="robots" content="noindex, nofollow" /><slot name="head" /></Fragment>
  <div class="tp-notice" ${TRAIL_POST_NOTICE_ATTR}="notice">${TRAIL_POST_NOTICE_TEXT}</div>
  <slot />
</Base>
<style>.tp-notice { color: crimson; }</style>
`,
    );

    // Original static page + mirrored static page
    writeFileSync(
      join(fixture, 'src/pages/index.astro'),
      `---
import Base from '../layouts/Base.astro';
---
<Base title="Orig Home"><p class="orig-page">Original home</p></Base>
<style>.orig-page { font-weight: 700; }</style>
`,
    );
    writeFileSync(
      join(fixture, TRAIL_POST_REPLACE_DIR, 'pages/index.astro'),
      `---
import Base from '../../../layouts/Base.astro';
---
<Base title="TP Home"><p class="tp-page">Trail Post home</p></Base>
<style>.tp-page { font-style: italic; }</style>
`,
    );

    // Unreplaced MDX page importing Tabs/TabItem via @astrojs/starlight/components
    writeFileSync(
      join(fixture, 'src/pages/lesson.mdx'),
      `---
title: Lesson MDX
---
import Base from '../layouts/Base.astro';
import { Tabs, TabItem } from '@astrojs/starlight/components';

<Base title="Lesson MDX">
  <Tabs>
    <TabItem label="Lesson">Hello MDX</TabItem>
  </Tabs>
</Base>
`,
    );

    // Bare non-layout HTML page to test noindex injection
    writeFileSync(
      join(fixture, 'src/pages/plain.astro'),
      `<html><head><title>Plain</title></head><body><p>No layout</p></body></html>\n`,
    );

    // Dynamic page + mirrored dynamic page
    writeFileSync(
      join(fixture, 'src/pages/[slug].astro'),
      `---
import Base from '../layouts/Base.astro';
export function getStaticPaths() { return [{ params: { slug: 'orig-dyn' } }]; }
---
<Base title="Orig Dyn"><p>Original dynamic</p></Base>
`,
    );
    writeFileSync(
      join(fixture, TRAIL_POST_REPLACE_DIR, 'pages/[slug].astro'),
      `---
import Base from '../../../layouts/Base.astro';
export function getStaticPaths() { return [{ params: { slug: 'tp-dyn' } }]; }
---
<Base title="TP Dyn"><p class="tp-dyn">Trail Post dynamic</p></Base>
<style>.tp-dyn { text-decoration: underline; }</style>
`,
    );

    const modeModuleUrl = pathToFileURL(join(SITE_ROOT, 'src/lib/trail-post-mode.mjs')).href;
    const pluginModuleUrl = pathToFileURL(join(SITE_ROOT, 'plugins/trail-post-preview.mjs')).href;
    const astroConfigModuleUrl = pathToFileURL(join(SITE_ROOT, 'node_modules/astro/dist/config/index.js')).href;
    const mdxModuleUrl = pathToFileURL(join(SITE_ROOT, 'node_modules/@astrojs/mdx/dist/index.js')).href;

    writeFileSync(
      join(fixture, 'astro.config.mjs'),
      `import { fileURLToPath } from 'node:url';
import { defineConfig } from ${JSON.stringify(astroConfigModuleUrl)};
import mdx from ${JSON.stringify(mdxModuleUrl)};
import { getTrailPostPreviewPaths, resolveTrailPostMode } from ${JSON.stringify(modeModuleUrl)};

const root = fileURLToPath(new URL('.', import.meta.url));
const isPreview = resolveTrailPostMode() === 'preview';
const paths = isPreview ? getTrailPostPreviewPaths(root) : null;
let resolvedOutDir = paths?.outDirAbs ?? '';

export default defineConfig({
  redirects: { '/old': '/lesson/' },
  ...(paths ? { outDir: paths.outDir, cacheDir: paths.cacheDir } : {}),
  vite: {
    ...(paths ? { cacheDir: paths.viteCacheDir } : {}),
    resolve: {
      alias: {
        '@astrojs/starlight/components': fileURLToPath(new URL('./src/starlight-compat/index.ts', import.meta.url)),
      },
    },
  },
  integrations: [
    mdx(),
    ...(isPreview
      ? [
          {
            name: 'trail-post-preview',
            hooks: {
              'astro:config:setup': async ({ command, updateConfig }) => {
                const { createTrailPostVitePlugin } = await import(${JSON.stringify(pluginModuleUrl)});
                if (command === 'build') {
                  updateConfig({ vite: { plugins: [createTrailPostVitePlugin({ siteRoot: root })] } });
                }
              },
              'astro:config:done': ({ config }) => {
                resolvedOutDir = fileURLToPath(config.outDir);
              },
              'astro:build:start': async () => {
                const { cleanTrailPostPreviewOutDir } = await import(${JSON.stringify(pluginModuleUrl)});
                cleanTrailPostPreviewOutDir({ siteRoot: root, outDir: resolvedOutDir });
              },
              'astro:build:done': async ({ dir }) => {
                const { finalizeTrailPostPreviewBuild } = await import(${JSON.stringify(pluginModuleUrl)});
                finalizeTrailPostPreviewBuild({
                  siteRoot: root,
                  outDir: fileURLToPath(dir),
                  env: { GITHUB_SHA: '0123456789abcdef0123456789abcdef01234567' },
                });
              },
            },
          },
        ]
      : []),
  ],
});
`,
    );

    // Seed a stale file in dist-trail-post/ to prove preview builds start from a clean directory.
    mkdirSync(join(fixture, TRAIL_POST_PREVIEW_OUT_DIR), { recursive: true });
    writeFileSync(join(fixture, TRAIL_POST_PREVIEW_OUT_DIR, 'stale.txt'), 'leftover');

    // 1. Build in `off` mode.
    execFileSync(ASTRO_BIN, ['build'], {
      cwd: fixture,
      env: { ...process.env, LU_TRAIL_POST: 'off' },
      timeout: 29_000,
      stdio: 'pipe',
    });

    const offIndex = readFileSync(join(fixture, 'dist/index.html'), 'utf8');
    expect(offIndex).toContain('Orig Home');
    expect(offIndex).toContain('Original Label');
    expect(offIndex).toContain('orig-page');
    expect(offIndex).not.toContain('tp-notice');
    expect(offIndex).not.toContain('tp-page');
    expect(offIndex).not.toContain(TRAIL_POST_NOTICE_TEXT);
    const offLesson = readFileSync(join(fixture, 'dist/lesson/index.html'), 'utf8');
    expect(offLesson).toContain('orig-tabs');
    expect(offLesson).not.toContain('tp-tabs');
    expect(existsSync(join(fixture, 'dist/orig-dyn/index.html'))).toBe(true);
    expect(existsSync(join(fixture, 'dist/tp-dyn/index.html'))).toBe(false);
    expect(existsSync(join(fixture, 'dist', TRAIL_POST_MARKER_FILENAME))).toBe(false);
    expect(existsSync(join(fixture, 'dist/count.js'))).toBe(true);

    // 2. Build in `preview` mode.
    execFileSync(ASTRO_BIN, ['build'], {
      cwd: fixture,
      env: { ...process.env, LU_TRAIL_POST: 'preview', ATLAS_WORD_CARD_PREVIEW: '0' },
      timeout: 29_000,
      stdio: 'pipe',
    });

    const previewOut = join(fixture, TRAIL_POST_PREVIEW_OUT_DIR);
    expect(existsSync(join(previewOut, 'stale.txt'))).toBe(false);
    expect(existsSync(join(previewOut, 'count.js'))).toBe(false);
    expect(readFileSync(join(previewOut, 'robots.txt'), 'utf8')).toBe('User-agent: *\nDisallow: /\n');

    const marker = JSON.parse(readFileSync(join(previewOut, TRAIL_POST_MARKER_FILENAME), 'utf8'));
    expect(marker).toEqual({ mode: 'preview', commit: '0123456789abcdef0123456789abcdef01234567' });

    const previewIndex = readFileSync(join(previewOut, 'index.html'), 'utf8');
    expect(previewIndex).toContain('TP Home');
    expect(previewIndex).toContain('Trail Post Label');
    expect(previewIndex).toContain('tp-page');
    expect(previewIndex).toContain('tp-notice');
    expect(previewIndex).toContain(TRAIL_POST_NOTICE_TEXT);
    expect(previewIndex).toContain('name="robots" content="noindex, nofollow"');
    expect(previewIndex).not.toContain('orig-page');
    expect(previewIndex).not.toContain('data-goatcounter');

    // MDX page uses mirrored Tabs.astro and TabItem.astro with their scoped CSS!
    const previewLesson = readFileSync(join(previewOut, 'lesson/index.html'), 'utf8');
    expect(previewLesson).toContain(TRAIL_POST_NOTICE_TEXT);
    expect(previewLesson).toContain('data-tp-tabs="1"');
    expect(previewLesson).toContain('data-tp-tab="Lesson"');
    expect(previewLesson).toContain('tp-tabs');
    expect(previewLesson).toContain('tp-tab-item');
    expect(previewLesson).not.toContain('orig-tabs');
    expect(previewLesson).toContain('name="robots" content="noindex, nofollow"');

    // Dynamic page uses mirrored [slug].astro with getStaticPaths and scoped CSS!
    const previewDyn = readFileSync(join(previewOut, 'tp-dyn/index.html'), 'utf8');
    expect(previewDyn).toContain('TP Dyn');
    expect(previewDyn).toContain('tp-dyn');
    expect(previewDyn).toContain('text-decoration:underline');
    expect(previewDyn).toContain('name="robots" content="noindex, nofollow"');
    expect(existsSync(join(previewOut, 'orig-dyn/index.html'))).toBe(false);

    // Redirect stub and non-layout pages must also carry noindex.
    const redirectStub = readFileSync(join(previewOut, 'old/index.html'), 'utf8');
    expect(redirectStub).toMatch(/<meta\s+name="robots"\s+content="[^"]*\bnoindex\b[^"]*"/i);
    const plainPage = readFileSync(join(previewOut, 'plain/index.html'), 'utf8');
    expect(plainPage).toContain('<meta name="robots" content="noindex, nofollow">');
  }, 60_000);

  test('Pages isolation guards refuse injected preview mode, leftover preview dirs, preview markers, and preview notices (defect class: pages_upload_allows_preview_leakage)', () => {
    const siteDir = makeTempDir('lu-tp00-guard-');
    const distDir = join(siteDir, 'dist');
    mkdirSync(distDir, { recursive: true });
    writeFileSync(join(distDir, 'index.html'), '<!doctype html><title>Public</title>');

    // Clean state passes.
    expect(() => assertPagesBuildIsolated(siteDir, { LU_TRAIL_POST: 'off' })).not.toThrow();
    expect(assertNoTrailPostPreviewArtifact({ siteRoot: siteDir, distDir: './dist', env: { LU_TRAIL_POST: 'off' } })).toEqual({
      filesScanned: 1,
      htmlScanned: 1,
    });

    // Injected preview or missing pin is refused.
    for (const badEnv of [{ LU_TRAIL_POST: 'preview' }, {}, { LU_TRAIL_POST: '' }, { LU_TRAIL_POST: 'release' }]) {
      expect(() => assertPagesBuildIsolated(siteDir, badEnv)).toThrow(TrailPostModeError);
      expect(() => assertNoTrailPostPreviewArtifact({ siteRoot: siteDir, distDir: './dist', env: badEnv })).toThrow(
        TrailPostModeError,
      );
    }

    // Leftover preview output directory (and broken symlink) is refused.
    const previewOut = join(siteDir, TRAIL_POST_PREVIEW_OUT_DIR);
    mkdirSync(previewOut);
    expect(() => assertPagesBuildIsolated(siteDir, { LU_TRAIL_POST: 'off' })).toThrow(/Leftover Trail Post/);
    expect(() =>
      assertNoTrailPostPreviewArtifact({ siteRoot: siteDir, distDir: './dist', env: { LU_TRAIL_POST: 'off' } }),
    ).toThrow(/Leftover Trail Post/);
    rmSync(previewOut, { recursive: true, force: true });

    symlinkSync(join(siteDir, 'nonexistent-target'), previewOut);
    expect(() => assertPagesBuildIsolated(siteDir, { LU_TRAIL_POST: 'off' })).toThrow(/Leftover Trail Post/);
    rmSync(previewOut, { force: true });

    // Leftover preview cache directory is refused.
    const previewCache = join(siteDir, TRAIL_POST_PREVIEW_CACHE_DIR);
    mkdirSync(previewCache);
    expect(() => assertPagesBuildIsolated(siteDir, { LU_TRAIL_POST: 'off' })).toThrow(/Leftover Trail Post/);
    rmSync(previewCache, { recursive: true, force: true });

    // Preview marker file in dist/ (root or nested) is refused.
    const markerInDist = join(distDir, TRAIL_POST_MARKER_FILENAME);
    writeFileSync(markerInDist, '{"mode":"preview","commit":"abc"}\n');
    expect(() =>
      assertNoTrailPostPreviewArtifact({ siteRoot: siteDir, distDir: './dist', env: { LU_TRAIL_POST: 'off' } }),
    ).toThrow(/preview marker/);
    rmSync(markerInDist);

    // Preview notice attribute or visible text in any HTML file is refused.
    writeFileSync(join(distDir, 'leaked-attr.html'), `<div ${TRAIL_POST_NOTICE_ATTR}="notice">hi</div>`);
    expect(() =>
      assertNoTrailPostPreviewArtifact({ siteRoot: siteDir, distDir: './dist', env: { LU_TRAIL_POST: 'off' } }),
    ).toThrow(/preview marker attribute/);
    rmSync(join(distDir, 'leaked-attr.html'));

    writeFileSync(join(distDir, 'leaked-text.html'), `<p>${TRAIL_POST_NOTICE_TEXT}</p>`);
    expect(() =>
      assertNoTrailPostPreviewArtifact({ siteRoot: siteDir, distDir: './dist', env: { LU_TRAIL_POST: 'off' } }),
    ).toThrow(/preview notice/);
    rmSync(join(distDir, 'leaked-text.html'));

    // Preview helpers refuse operating on production dist/.
    expect(() => cleanTrailPostPreviewOutDir({ siteRoot: siteDir, outDir: './dist' })).toThrow(TrailPostModeError);
    expect(() => finalizeTrailPostPreviewBuild({ siteRoot: siteDir, outDir: './dist' })).toThrow(TrailPostModeError);

    // Preview server readiness fails closed until marker exists with mode=preview.
    expect(() => assertPreviewReadyToServe({ siteRoot: siteDir, outDir: `./${TRAIL_POST_PREVIEW_OUT_DIR}` })).toThrow(
      /build:trail-post/,
    );
    mkdirSync(previewOut, { recursive: true });
    writeFileSync(join(previewOut, TRAIL_POST_MARKER_FILENAME), '{"mode":"off","commit":"abc"}\n');
    expect(() => assertPreviewReadyToServe({ siteRoot: siteDir, outDir: `./${TRAIL_POST_PREVIEW_OUT_DIR}` })).toThrow(
      /mode "preview"/,
    );
    writeFileSync(join(previewOut, TRAIL_POST_MARKER_FILENAME), '{"mode":"preview","commit":"abc"}\n');
    expect(() =>
      assertPreviewReadyToServe({ siteRoot: siteDir, outDir: `./${TRAIL_POST_PREVIEW_OUT_DIR}` }),
    ).not.toThrow();
  });

  test('single-handle file checks refuse unreadable entries and non-regular files without TOCTOU races (defect class: trail_post_toctou_unreadable_or_non_regular_file)', () => {
    const siteDir = makeTempDir('lu-tp00-toctou-');
    const distDir = join(siteDir, 'dist');
    mkdirSync(distDir, { recursive: true });
    writeFileSync(join(distDir, 'index.html'), '<!doctype html><title>Public</title>');

    // 1. Broken symlink (unreadable entry) is refused.
    const brokenLink = join(distDir, 'broken.html');
    symlinkSync(join(distDir, 'does-not-exist.html'), brokenLink);
    expect(() =>
      assertNoTrailPostPreviewArtifact({ siteRoot: siteDir, distDir: './dist', env: { LU_TRAIL_POST: 'off' } }),
    ).toThrow(/unreadable entry broken\.html/);
    rmSync(brokenLink, { force: true });

    // 2. Unreadable regular file (chmod 000) is refused (when not running as root).
    if (typeof process.getuid === 'function' && process.getuid() !== 0) {
      const secretHtml = join(distDir, 'locked.html');
      writeFileSync(secretHtml, '<!doctype html><title>Locked</title>');
      chmodSync(secretHtml, 0o000);
      try {
        expect(() =>
          assertNoTrailPostPreviewArtifact({ siteRoot: siteDir, distDir: './dist', env: { LU_TRAIL_POST: 'off' } }),
        ).toThrow(/unreadable entry locked\.html/);
      } finally {
        chmodSync(secretHtml, 0o600);
        rmSync(secretHtml, { force: true });
      }
    }

    // 3. Non-regular file (FIFO) in dist/ is refused without blocking, and handle is closed.
    const fifoPath = join(distDir, 'pipe.html');
    execFileSync('mkfifo', [fifoPath], { timeout: 2_000 });
    expect(() =>
      assertNoTrailPostPreviewArtifact({ siteRoot: siteDir, distDir: './dist', env: { LU_TRAIL_POST: 'off' } }),
    ).toThrow(/entry pipe\.html is not a regular file/);
    rmSync(fifoPath, { force: true });

    // 4. Directory symlink cycle still terminates safely and scans regular files once.
    const subDir = join(distDir, 'sub');
    mkdirSync(subDir, { recursive: true });
    writeFileSync(join(subDir, 'page.html'), '<!doctype html><title>Sub</title>');
    symlinkSync(distDir, join(subDir, 'loop'));
    expect(
      assertNoTrailPostPreviewArtifact({ siteRoot: siteDir, distDir: './dist', env: { LU_TRAIL_POST: 'off' } }),
    ).toEqual({
      filesScanned: 2,
      htmlScanned: 2,
    });
    rmSync(subDir, { recursive: true, force: true });

    // 5. Preview marker as directory or FIFO is refused as non-regular file; unreadable marker is refused.
    const previewOut = join(siteDir, TRAIL_POST_PREVIEW_OUT_DIR);
    mkdirSync(previewOut, { recursive: true });
    const markerPath = join(previewOut, TRAIL_POST_MARKER_FILENAME);
    mkdirSync(markerPath);
    expect(() =>
      assertPreviewReadyToServe({ siteRoot: siteDir, outDir: `./${TRAIL_POST_PREVIEW_OUT_DIR}` }),
    ).toThrow(/is not a regular file/);
    rmSync(markerPath, { recursive: true, force: true });

    execFileSync('mkfifo', [markerPath], { timeout: 2_000 });
    expect(() =>
      assertPreviewReadyToServe({ siteRoot: siteDir, outDir: `./${TRAIL_POST_PREVIEW_OUT_DIR}` }),
    ).toThrow(/is not a regular file/);
    rmSync(markerPath, { force: true });

    if (typeof process.getuid === 'function' && process.getuid() !== 0) {
      writeFileSync(markerPath, '{"mode":"preview","commit":"abc"}\n');
      chmodSync(markerPath, 0o000);
      try {
        expect(() =>
          assertPreviewReadyToServe({ siteRoot: siteDir, outDir: `./${TRAIL_POST_PREVIEW_OUT_DIR}` }),
        ).toThrow(/is unreadable/);
      } finally {
        chmodSync(markerPath, 0o600);
        rmSync(markerPath, { force: true });
      }
    }

    // 6. finalizeTrailPostPreviewBuild updates UTF-8 HTML through a single handle and refuses a FIFO HTML entry.
    const utf8Html = join(previewOut, 'uk.html');
    writeFileSync(utf8Html, '<!doctype html><html><head><title>Привіт</title></head><body>Урок</body></html>', 'utf8');
    const summary = finalizeTrailPostPreviewBuild({
      siteRoot: siteDir,
      outDir: `./${TRAIL_POST_PREVIEW_OUT_DIR}`,
      env: { GITHUB_SHA: '0123456789abcdef0123456789abcdef01234567' },
    });
    expect(summary.htmlChecked).toBe(1);
    expect(summary.htmlUpdated).toBe(1);
    const updated = readFileSync(utf8Html, 'utf8');
    expect(updated).toContain('<meta name="robots" content="noindex, nofollow">');
    expect(updated).toContain('Привіт');
    expect(updated).toContain('Урок');

    const badHtmlFifo = join(previewOut, 'fifo.html');
    execFileSync('mkfifo', [badHtmlFifo], { timeout: 2_000 });
    expect(() =>
      finalizeTrailPostPreviewBuild({
        siteRoot: siteDir,
        outDir: `./${TRAIL_POST_PREVIEW_OUT_DIR}`,
        env: { GITHUB_SHA: '0123456789abcdef0123456789abcdef01234567' },
      }),
    ).toThrow(/is not a regular file/);
    rmSync(badHtmlFifo, { force: true });
  });
});
