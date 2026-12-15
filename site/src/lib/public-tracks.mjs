import { existsSync, readdirSync } from 'node:fs';
import { join } from 'node:path';

/**
 * Single source of truth for which curriculum tracks are public on the site.
 *
 * Home page, navigation menus, landing/lesson routes, site search, sitemap and
 * hidden-track redirects all derive from PUBLIC_TRACK_IDS. Bringing a hidden
 * track back on the public site requires adding its id to PUBLIC_TRACK_IDS.
 */

/** @typedef {'core' | 'seminar'} TrackFamily */

/**
 * Every known curriculum track id in display order, paired with its family.
 * @type {readonly { readonly id: string; readonly family: TrackFamily }[]}
 */
export const TRACK_DEFINITIONS = Object.freeze([
  Object.freeze({ id: 'a1', family: 'core' }),
  Object.freeze({ id: 'a1-v1', family: 'core' }),
  Object.freeze({ id: 'a2', family: 'core' }),
  Object.freeze({ id: 'b1', family: 'core' }),
  Object.freeze({ id: 'b2', family: 'core' }),
  Object.freeze({ id: 'c1', family: 'core' }),
  Object.freeze({ id: 'c2', family: 'core' }),
  Object.freeze({ id: 'b2-pro', family: 'core' }),
  Object.freeze({ id: 'c1-pro', family: 'core' }),
  Object.freeze({ id: 'folk', family: 'seminar' }),
  Object.freeze({ id: 'hist', family: 'seminar' }),
  Object.freeze({ id: 'bio', family: 'seminar' }),
  Object.freeze({ id: 'istorio', family: 'seminar' }),
  Object.freeze({ id: 'lit', family: 'seminar' }),
  Object.freeze({ id: 'lit-essay', family: 'seminar' }),
  Object.freeze({ id: 'lit-hist-fic', family: 'seminar' }),
  Object.freeze({ id: 'lit-fantastika', family: 'seminar' }),
  Object.freeze({ id: 'lit-war', family: 'seminar' }),
  Object.freeze({ id: 'lit-humor', family: 'seminar' }),
  Object.freeze({ id: 'lit-youth', family: 'seminar' }),
  Object.freeze({ id: 'lit-drama', family: 'seminar' }),
  Object.freeze({ id: 'oes', family: 'seminar' }),
  Object.freeze({ id: 'ruth', family: 'seminar' }),
]);

/** @type {ReadonlyMap<string, TrackFamily>} */
const TRACK_FAMILY_BY_ID = new Map(TRACK_DEFINITIONS.map((track) => [track.id, track.family]));

/** @type {readonly string[]} */
export const ALL_TRACK_IDS = Object.freeze(TRACK_DEFINITIONS.map((track) => track.id));

/**
 * The one list of public tracks shown on the site.
 * @type {readonly string[]}
 */
export const PUBLIC_TRACK_IDS = Object.freeze([
  'a1',
  'a1-v1',
  'a2',
  'b1',
  'b2',
  'folk',
  'hist',
  'bio',
]);

for (const id of PUBLIC_TRACK_IDS) {
  if (!TRACK_FAMILY_BY_ID.has(id)) {
    throw new Error(`PUBLIC_TRACK_IDS contains unknown track id "${id}"`);
  }
}

/** @type {ReadonlySet<string>} */
export const PUBLIC_TRACK_SET = new Set(PUBLIC_TRACK_IDS);

/**
 * @param {TrackFamily} family
 * @param {readonly string[]} [publicIds]
 * @returns {string[]}
 */
export function getPublicTrackIdsByFamily(family, publicIds = PUBLIC_TRACK_IDS) {
  const publicSet = new Set(publicIds);
  return TRACK_DEFINITIONS
    .filter((track) => track.family === family && publicSet.has(track.id))
    .map((track) => track.id);
}

/** @type {readonly string[]} */
export const PUBLIC_CORE_TRACK_IDS = Object.freeze(getPublicTrackIdsByFamily('core'));

/** @type {readonly string[]} */
export const PUBLIC_SEMINAR_TRACK_IDS = Object.freeze(getPublicTrackIdsByFamily('seminar'));

/**
 * @param {readonly string[]} [publicIds]
 * @returns {string[]}
 */
export function getHiddenTrackIds(publicIds = PUBLIC_TRACK_IDS) {
  const publicSet = new Set(publicIds);
  return ALL_TRACK_IDS.filter((id) => !publicSet.has(id));
}

/** @type {readonly string[]} */
export const HIDDEN_TRACK_IDS = Object.freeze(getHiddenTrackIds());

/** @type {ReadonlySet<string>} */
export const HIDDEN_TRACK_SET = new Set(HIDDEN_TRACK_IDS);

/**
 * @param {string} id
 * @param {ReadonlySet<string> | readonly string[]} [publicIds]
 * @returns {boolean}
 */
export function isPublicTrack(id, publicIds = PUBLIC_TRACK_SET) {
  return publicIds instanceof Set ? publicIds.has(id) : publicIds.includes(id);
}

/**
 * @param {string} id
 * @returns {TrackFamily | undefined}
 */
export function getTrackFamily(id) {
  return TRACK_FAMILY_BY_ID.get(id);
}

/**
 * Extract the leading path segment from a URL or pathname.
 * @param {string} pageOrPath
 * @returns {string}
 */
function leadingPathSegment(pageOrPath) {
  const pathname = pageOrPath.startsWith('http://') || pageOrPath.startsWith('https://')
    ? new URL(pageOrPath).pathname
    : pageOrPath.split(/[?#]/, 1)[0];
  return pathname.replace(/^\/+/, '').split('/', 1)[0];
}

/**
 * Return true when a URL or pathname belongs to any hidden track (landing or lesson).
 * @param {string} pageOrPath
 * @param {ReadonlySet<string> | readonly string[]} [hiddenIds]
 * @returns {boolean}
 */
export function isHiddenTrackPath(pageOrPath, hiddenIds = HIDDEN_TRACK_SET) {
  const segment = leadingPathSegment(pageOrPath);
  if (!segment) return false;
  return hiddenIds instanceof Set ? hiddenIds.has(segment) : hiddenIds.includes(segment);
}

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
