import { existsSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import {
  PUBLIC_TRACK_IDS,
  getHiddenTrackIds,
} from './public-tracks-core.mjs';

export {
  ALL_TRACK_IDS,
  HIDDEN_TRACK_IDS,
  HIDDEN_TRACK_SET,
  PUBLIC_CORE_TRACK_IDS,
  PUBLIC_SEMINAR_TRACK_IDS,
  PUBLIC_TRACK_IDS,
  PUBLIC_TRACK_SET,
  TRACK_DEFINITIONS,
  getHiddenTrackIds,
  getPublicTrackIdsByFamily,
  getTrackFamily,
  isHiddenTrackPath,
  isPublicTrack,
} from './public-tracks-core.mjs';

/**
 * Single source of truth for which curriculum tracks are public on the site.
 *
 * Home page, navigation menus, landing/lesson routes, site search, sitemap and
 * hidden-track redirects all derive from PUBLIC_TRACK_IDS (re-exported from
 * `./public-tracks-core.mjs`). Bringing a hidden track back on the public site
 * requires adding its id to PUBLIC_TRACK_IDS.
 */

/**
 * Collect normalized route slugs under `dir` (without leading slash or `.mdx?` / `/index`).
 * @param {string} dir
 * @param {string} prefix
 * @returns {string[]}
 */
function collectDocRoutes(dir, prefix) {
  /** @type {string[]} */
  const routes = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const fullPath = join(dir, entry.name);
    if (entry.isDirectory()) {
      routes.push(...collectDocRoutes(fullPath, `${prefix}/${entry.name}`));
    } else if (/\.mdx?$/.test(entry.name)) {
      const normalized = `${prefix}/${entry.name}`.replace(/\.mdx?$/, '').replace(/\/index$/, '');
      routes.push(normalized);
    }
  }
  return routes;
}

/**
 * Build Astro `redirects` entries sending every hidden track landing (and any
 * lesson pages present under `docsRoot/<track>/`) to `/`.
 *
 * @param {string} [docsRoot]
 * @param {readonly string[]} [publicIds]
 * @returns {Record<string, string>}
 */
export function buildHiddenTrackRedirects(docsRoot, publicIds = PUBLIC_TRACK_IDS) {
  /** @type {Record<string, string>} */
  const redirects = {};
  const hiddenIds = getHiddenTrackIds(publicIds);
  for (const id of hiddenIds) {
    redirects[`/${id}`] = '/';
    if (!docsRoot) continue;
    const trackDir = join(docsRoot, id);
    if (!existsSync(trackDir)) continue;
    for (const route of collectDocRoutes(trackDir, id).sort()) {
      if (route !== id) {
        redirects[`/${route}`] = '/';
      }
    }
  }
  return redirects;
}
