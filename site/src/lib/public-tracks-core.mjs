/**
 * Browser-safe core of the single source of truth for which curriculum tracks
 * are public on the site.
 *
 * Kept free of Node built-ins (`node:fs`, `node:path`) so browser bundles such
 * as the Word Atlas client shell can filter course usage against
 * `PUBLIC_TRACK_IDS` without duplicating the track list. Server-only redirect
 * generation lives in `./public-tracks.mjs`.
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
    ? new globalThis.URL(pageOrPath).pathname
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
