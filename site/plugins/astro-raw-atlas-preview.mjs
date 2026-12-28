import { createRequire } from 'node:module';
import { performance } from 'node:perf_hooks';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { mergeConfig, preview } from 'vite';
import { BuildTimeAstroVersionProvider } from '../node_modules/astro/dist/cli/infra/build-time-astro-version-provider.js';
import { piccoloreTextStyler } from '../node_modules/astro/dist/cli/infra/piccolore-text-styler.js';
import { resolveConfig } from '../node_modules/astro/dist/core/config/config.js';
import * as msg from '../node_modules/astro/dist/core/messages/runtime.js';
import { getResolvedHostForHttpServer } from '../node_modules/astro/dist/core/preview/util.js';
import { vitePluginAstroPreview } from '../node_modules/astro/dist/core/preview/vite-plugin-astro-preview.js';
import { rawAtlasShardTransport } from './raw-atlas-shard-transport.mjs';

const require = createRequire(import.meta.url);
// Compared all six imported modules between 7.4.7 and 7.4.10; used exports remain.
// Three are byte-identical. BuildTimeAstroVersionProvider stays export class;
// version is "7.4.10" ?? "". config.js and messages/runtime.js keep the same
// exports; their diffs are import specifiers and that embedded version string.
// Compared again between 7.4.10 and 7.4.12: config.js, piccolore-text-styler.js and
// preview/util.js are byte-identical; the version provider and messages/runtime.js
// differ only in the embedded version string; vite-plugin-astro-preview.js keeps its
// export and now answers malformed percent-encoding with 400 and turns an encoded
// slash (%2F) in an .html lookup into a 404 instead of an error.
// Compared again between 7.4.12 and 7.4.13 (npm tarballs): config.js,
// piccolore-text-styler.js, preview/util.js and vite-plugin-astro-preview.js are
// byte-identical, as is static-preview-server.js, whose setup this adapter copies;
// the version provider and messages/runtime.js differ only in the embedded version string.
// The same comparison between 7.4.13 and 7.4.14 found only embedded version changes.
// Compared again between 7.4.14 and 7.5.1 (npm tarballs): config.js,
// piccolore-text-styler.js, preview/util.js, vite-plugin-astro-preview.js and
// static-preview-server.js are byte-identical; build-time-astro-version-provider.js
// differs only in the embedded version string; messages/runtime.js updates that
// version string and drops the /g flag from STACK_LINE_REGEXP and
// IRRELEVANT_STACK_REGEXP inside formatErrorStackTrace.
// From 7.5.1 to 7.5.2 (npm tarballs), only the embedded versions in the
// provider and messages/runtime.js changed. The other four imports and
// static-preview-server.js are byte-identical.
const supportedAstroVersions = new Set(['7.2.9', '7.3.1', '7.3.2', '7.3.3', '7.3.5', '7.3.8', '7.4.2', '7.4.4', '7.4.7', '7.4.10', '7.4.12', '7.4.13', '7.4.14', '7.5.1', '7.5.2']);
const { version: installedAstroVersion } = require('../node_modules/astro/package.json');

if (!supportedAstroVersions.has(installedAstroVersion)) {
  throw new Error(
    `[raw-atlas-preview] Unsupported Astro ${installedAstroVersion}; this adapter is validated only for Astro ${Array.from(supportedAstroVersions).join(', ')}.`,
  );
}

/**
 * Astro's static preview server intentionally omits user Vite plugins. This
 * adapter copies its setup, inserts only the raw Atlas transport after Astro's
 * guard plugin, and leaves all non-shard routing to Astro's own static plugin.
 */
export default async function startPreview({
  host,
  outDir,
  port,
  base,
  headers,
  allowedHosts,
  open,
  root,
  logger,
}) {
  const startServerTime = performance.now();
  const outputDir = fileURLToPath(outDir);
  const rootDir = fileURLToPath(root);
  const { astroConfig } = await resolveConfig({ root: rootDir }, 'preview');
  const settings = {
    config: {
      ...astroConfig,
      base,
      outDir,
      root,
      server: {
        ...astroConfig.server,
        allowedHosts,
        headers,
        host,
        open,
        port,
      },
    },
  };
  const astroPreviewConfig = {
    appType: 'mpa',
    base,
    build: { outDir: outputDir },
    configFile: false,
    plugins: [
      vitePluginAstroPreview(settings),
      rawAtlasShardTransport(resolve(outputDir, 'atlas'), base),
    ],
    preview: { headers, host, open, port },
    root: rootDir,
  };
  const userViteConfig = { ...(astroConfig.vite ?? {}) };
  delete userViteConfig.plugins;
  const mergedViteConfig = mergeConfig(userViteConfig, astroPreviewConfig);
  if (typeof allowedHosts === 'boolean' || (Array.isArray(allowedHosts) && allowedHosts.length > 0)) {
    mergedViteConfig.preview ??= {};
    mergedViteConfig.preview.allowedHosts = allowedHosts;
  }

  let previewServer;
  try {
    previewServer = await preview(mergedViteConfig);
  } catch (error) {
    if (error instanceof Error) logger.error(error.stack || error.message);
    throw error;
  }
  previewServer.bindCLIShortcuts({
    customShortcuts: [
      { key: 'r', description: '' },
      { key: 'u', description: '' },
      { key: 'c', description: '' },
      { key: 's', description: '' },
    ],
  });
  logger.info(
    msg.serverStart({
      startupTime: performance.now() - startServerTime,
      resolvedUrls: previewServer.resolvedUrls ?? { local: [], network: [] },
      host,
      base,
      astroVersionProvider: new BuildTimeAstroVersionProvider(),
      textStyler: piccoloreTextStyler,
    }),
  );
  const address = previewServer.httpServer.address();
  const actualPort = address && typeof address === 'object' ? address.port : port;

  return {
    closed: () =>
      new Promise((resolve, reject) => {
        previewServer.httpServer.addListener('close', resolve);
        previewServer.httpServer.addListener('error', reject);
      }),
    host: getResolvedHostForHttpServer(host),
    port: actualPort,
    server: previewServer.httpServer,
    stop: () => previewServer.close(),
  };
}
