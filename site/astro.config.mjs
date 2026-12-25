// @ts-check
import { mkdirSync, readFileSync, realpathSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { fileURLToPath, URL } from 'node:url';
import { unified } from '@astrojs/markdown-remark';
import { defineConfig } from 'astro/config';
import mdx from '@astrojs/mdx';
import react from '@astrojs/react';
import sitemap from '@astrojs/sitemap';
import { retired as retiredBiographies } from './src/data/bio/retired.mjs';
import { retired as retiredHistory } from './src/data/history/retired.mjs';
import remarkDirective from 'remark-directive';
import remarkGfm from 'remark-gfm';
import {
  atlasArtifactSelectionPlugin,
  installSelectedBrowseShards,
} from './src/lib/lexicon/atlas-artifact-selection.mjs';
import {
  buildHiddenTrackRedirects,
  isHiddenTrackPath,
} from './src/lib/public-tracks.mjs';
import {
  getTrailPostPreviewPaths,
  resolveTrailPostMode,
} from './src/lib/trail-post-mode.mjs';
import remarkAdmonitions from './plugins/remark-admonitions.mjs';
import { rawAtlasShardTransport } from './plugins/raw-atlas-shard-transport.mjs';
import vocabEtymologyLinker from './plugins/vocab-etymology-link.mjs';

const remarkPlugins = [remarkDirective, remarkAdmonitions, remarkGfm, vocabEtymologyLinker];
const markdownProcessor = unified({ remarkPlugins });
const starlightRoot = fileURLToPath(new URL('.', import.meta.url));
const starlightNodeModules = realpathSync(fileURLToPath(new URL('./node_modules', import.meta.url)));


// Re-homed routes and hidden curriculum tracks. The practice surface moved from the Word
// Atlas (`/lexicon/`) to Words of the Day (its real home), and hidden tracks redirect back
// to `/` from the single list in `src/lib/public-tracks.mjs` unless they have a
// dedicated notice. Astro emits a meta-refresh stub at each old path for the
// static build (GitHub Pages has no real 301), and we keep redirect sources out
// of the sitemap.
const docsRoot = fileURLToPath(new URL('./src/content/docs', import.meta.url));
/** @type {{ folk: string[]; readings: string[] }} */
const legacyFolkRedirects = JSON.parse(
  readFileSync(new URL('./src/data/folk-legacy-redirects.json', import.meta.url), 'utf8'),
);
const folkNotice = '/folk-stories/';
const hiddenTrackRedirects = buildHiddenTrackRedirects(docsRoot);
if (Object.hasOwn(hiddenTrackRedirects, '/folk')) {
  hiddenTrackRedirects['/folk'] = folkNotice;
}
const redirects = {
  ...Object.fromEntries(retiredBiographies.map((slug) => [`/bio/${slug}`, '/bio/'])),
  ...Object.fromEntries(retiredHistory.map((slug) => [`/hist/${slug}`, '/hist/'])),
  ...Object.fromEntries(legacyFolkRedirects.readings.map((slug) => [`/readings/${slug}`, '/readings/'])),
  '/lexicon/practice': '/practice/',
  '/words-of-the-day/practice': '/practice/',
  '/preview/a1-entrance-way': '/a1/',
  '/preview/a1-lesson-01': '/a1/lesson-01/',
  '/lexicon/проєк': '/lexicon/проєкт/',
  '/lexicon/%D0%BF%D1%80%D0%BE%D1%94%D0%BA': '/lexicon/проєкт/',
  ...hiddenTrackRedirects,
  ...Object.fromEntries(legacyFolkRedirects.folk.map((slug) => [`/folk/${slug}`, folkNotice])),
};

/** @param {string} page */
const isRedirectSource = (page) => {
  const pathname = page.startsWith('http') ? new URL(page).pathname : page;
  return Object.keys(redirects).some(
    (src) => pathname === src || pathname === `${src}/`,
  );
};

/** @type {import('astro').AstroAdapter} */
const rawAtlasPreviewAdapter = {
  name: 'raw-atlas-preview',
  previewEntrypoint: fileURLToPath(new URL('./plugins/astro-raw-atlas-preview.mjs', import.meta.url)),
  supportedAstroFeatures: {
    hybridOutput: { message: 'Static preview only', support: 'unsupported', suppress: 'all' },
    serverOutput: { message: 'Static preview only', support: 'unsupported', suppress: 'all' },
    sharpImageService: { message: 'Static preview only', support: 'unsupported', suppress: 'all' },
    staticOutput: 'stable',
  },
  entrypointResolution: 'auto',
};
let isPreviewCommand = false;
const trailPostMode = resolveTrailPostMode();
const isTrailPostPreview = trailPostMode === 'preview';
const trailPostPreviewPaths = isTrailPostPreview ? getTrailPostPreviewPaths(starlightRoot) : null;
let trailPostResolvedOutDir = trailPostPreviewPaths?.outDirAbs ?? '';

/** @type {import('astro').AstroIntegration} */
const goatcounterAnalyticsIntegration = {
  // GoatCounter — privacy-friendly analytics (no cookies, no PII). Injected on
  // every page from astro.config so coverage does not depend on any single layout.
  // Site code is hardcoded (always active in the production build — no env var that
  // can silently be unset in CI), and the loader is self-hosted at /count.js
  // (public/count.js) to avoid a third-party CDN dependency.
  // A browser that asks not to be tracked is not counted.
  name: 'goatcounter-analytics',
  hooks: {
    'astro:config:setup': ({ injectScript }) => {
      injectScript(
        'page',
        "if (navigator.doNotTrack!=='1'&&!navigator.globalPrivacyControl&&" +
          "!document.querySelector('script[data-goatcounter]')) {" +
          "var s=document.createElement('script');" +
          "s.async=true;s.src='/count.js';" +
          "s.setAttribute('data-goatcounter','https://learn-ukrainian.goatcounter.com/count');" +
          'document.head.appendChild(s);}',
      );
    },
  },
};

/** @type {import('astro').AstroIntegration} */
const trailPostPreviewIntegration = {
  // Loaded dynamically in preview mode only so `off` imports zero Trail Post modules or CSS.
  name: 'trail-post-preview',
  hooks: {
    'astro:config:setup': async ({ command, updateConfig }) => {
      const { assertPreviewReadyToServe, createTrailPostVitePlugin } = await import(
        './plugins/trail-post-preview.mjs'
      );
      if (command === 'preview' && trailPostPreviewPaths) {
        assertPreviewReadyToServe({
          siteRoot: starlightRoot,
          outDir: trailPostPreviewPaths.outDirAbs,
        });
      }
      if (command === 'build' || command === 'dev') {
        updateConfig({
          vite: {
            plugins: [
              createTrailPostVitePlugin({
                siteRoot: starlightRoot,
              }),
            ],
          },
        });
      }
    },
    'astro:config:done': ({ config }) => {
      trailPostResolvedOutDir = fileURLToPath(config.outDir);
    },
    'astro:build:start': async () => {
      const { cleanTrailPostPreviewOutDir } = await import('./plugins/trail-post-preview.mjs');
      cleanTrailPostPreviewOutDir({
        siteRoot: starlightRoot,
        outDir: trailPostResolvedOutDir,
      });
    },
    'astro:build:done': async ({ dir }) => {
      const { finalizeTrailPostPreviewBuild } = await import('./plugins/trail-post-preview.mjs');
      finalizeTrailPostPreviewBuild({
        siteRoot: starlightRoot,
        outDir: fileURLToPath(dir),
      });
    },
  },
};

// https://astro.build/config
export default defineConfig({
  site: 'https://learn-ukrainian.github.io',
  trailingSlash: 'always',
  redirects,
  ...(trailPostPreviewPaths
    ? {
        outDir: trailPostPreviewPaths.outDir,
        cacheDir: trailPostPreviewPaths.cacheDir,
      }
    : {}),

  compressHTML: true,

  markdown: {
    processor: markdownProcessor,
  },

  // Prevent duplicate React instances (SSR + client hydration)
  vite: {
    ...(trailPostPreviewPaths ? { cacheDir: trailPostPreviewPaths.viteCacheDir } : {}),
    // Pinned builds (ATLAS_SEARCH_RUNTIME_TREE) read the ignored .atlas-pinned/ set (#12527).
    plugins: [rawAtlasShardTransport(), atlasArtifactSelectionPlugin({ siteRoot: starlightRoot })],
    server: {
      fs: {
        allow: [starlightRoot, starlightNodeModules],
      },
    },
    resolve: {
      alias: {
        '@site': starlightRoot,
        '@astrojs/starlight/components': fileURLToPath(new URL('./src/starlight-compat/index.ts', import.meta.url)),
      },
      dedupe: ['react', 'react-dom'],
    },
    optimizeDeps: {
      include: ['react', 'react-dom', 'react/jsx-runtime', 'react/jsx-dev-runtime'],
    },
  },

  integrations: [
    {
      // public/ carries the committed browse shards into dist/; a pinned build ships its own (#12527).
      name: 'atlas-pinned-browse-shards',
      hooks: {
        'astro:build:done': ({ dir }) => {
          installSelectedBrowseShards(fileURLToPath(dir), starlightRoot);
        },
      },
    },
    {
      name: 'raw-atlas-preview-adapter',
      hooks: {
        'astro:config:setup': ({ command }) => {
          isPreviewCommand = command === 'preview';
        },
        'astro:config:done': ({ setAdapter }) => {
          if (isPreviewCommand) setAdapter(rawAtlasPreviewAdapter);
        },
      },
    },
    ...(isTrailPostPreview ? [trailPostPreviewIntegration] : [goatcounterAnalyticsIntegration]),
    // Provide a minimal fallback pronunciation manifest when local WAVs are not generated (#8378).
    // Avoids tracked stub files colliding with scripts/audio/generate_pronunciation.py.
    {
      name: 'pronunciation-fallback-manifest',
      hooks: {
        'astro:config:setup': () => {
          const manifestPath = fileURLToPath(new URL('./public/audio/pronunciation/manifest.json', import.meta.url));
          try {
            mkdirSync(dirname(manifestPath), { recursive: true });
            writeFileSync(
              manifestPath,
              JSON.stringify({ schemaVersion: 1, entries: {} }, null, 2) + '\n',
              { flag: 'wx' },
            );
          } catch (err) {
            // @ts-ignore
            if (err?.code !== 'EEXIST') throw err;
          }
        },
      },
    },
    mdx(),
    react(),
    ...(isTrailPostPreview
      ? []
      : [
          sitemap({
            filter: (page) => {
              const { pathname } = new URL(page);
              return (
                !pathname.startsWith('/lexicon-v2/') &&
                pathname !== '/lexicon-review' &&
                !pathname.startsWith('/lexicon-review/') &&
                pathname !== '/preview' &&
                !pathname.startsWith('/preview/') &&
                !isRedirectSource(page) &&
                !isHiddenTrackPath(pathname)
              );
            },
          }),
        ]),
    {
      name: 'atlas-word-card-publication-config',
      hooks: {
        // The standalone MDX compiler imports this config directly in Node.
        // The publication integration only needs to load when Astro runs its hooks.
        'astro:config:setup': async ({ updateConfig }) => {
          const { wordCardPublication } = await import('./src/lib/lexicon/word-card-build-proof.ts');
          updateConfig({ integrations: [wordCardPublication()] });
        },
      },
    },
  ],
});
