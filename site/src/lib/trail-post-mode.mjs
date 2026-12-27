// @ts-check
/**
 * Single source of truth for the `LU_TRAIL_POST` build-mode switch (TP-00).
 *
 * Allowed values:
 * - unset, empty string (`""`), or `"off"` -> current public site (`"off"`).
 * - `"preview"` -> isolated private preview build of the Trail Post redesign.
 * - any other value -> fails closed with `TrailPostModeError`.
 *
 * Importing this module has no side effects.
 */
import { closeSync, constants as fsConstants, fstatSync, lstatSync, openSync, readFileSync, readdirSync } from 'node:fs';
import { join, resolve } from 'node:path';

export const TRAIL_POST_ENV = 'LU_TRAIL_POST';
export const TRAIL_POST_MODES = Object.freeze(/** @type {const} */ (['off', 'preview']));
export const TRAIL_POST_PREVIEW_OUT_DIR = 'dist-trail-post';
export const TRAIL_POST_PREVIEW_CACHE_DIR = '.astro-trail-post';
export const TRAIL_POST_PREVIEW_VITE_CACHE_DIR = 'node_modules/.vite-trail-post';
export const TRAIL_POST_MARKER_FILENAME = 'trail-post-preview.json';
export const TRAIL_POST_NOTICE_ATTR = 'data-trail-post-preview';
export const TRAIL_POST_NOTICE_TEXT = 'Private preview';

export class TrailPostModeError extends Error {
  /** @param {string} message */
  constructor(message) {
    super(message);
    this.name = 'TrailPostModeError';
  }
}

/**
 * Resolve `LU_TRAIL_POST` from `env` (default `process.env`).
 * Unset, empty, or `"off"` resolves to `"off"`. `"preview"` resolves to `"preview"`.
 * Any other value (including whitespace, different casing, or `"release"`) throws.
 *
 * @param {Record<string, unknown>} [env]
 * @returns {'off' | 'preview'}
 */
export function resolveTrailPostMode(env = process.env) {
  const raw = env[TRAIL_POST_ENV];
  if (raw === undefined || raw === '' || raw === 'off') {
    return 'off';
  }
  if (raw === 'preview') {
    // Certified cards require sitemap entries and indexable pages. This preview forbids both.
    if (env.ATLAS_WORD_CARD_PREVIEW === '1') {
      throw new TrailPostModeError('LU_TRAIL_POST=preview cannot be combined with ATLAS_WORD_CARD_PREVIEW=1.');
    }
    return 'preview';
  }
  throw new TrailPostModeError(
    `Invalid ${TRAIL_POST_ENV} value ${JSON.stringify(raw)}; expected unset, empty, "off", or "preview".`,
  );
}

/**
 * @param {Record<string, unknown>} [env]
 * @returns {boolean}
 */
export function isTrailPostPreview(env = process.env) {
  return resolveTrailPostMode(env) === 'preview';
}

/**
 * Isolated output and cache paths used only when `LU_TRAIL_POST=preview`.
 *
 * @param {string} siteRoot
 */
export function getTrailPostPreviewPaths(siteRoot) {
  const root = resolve(siteRoot);
  return {
    outDir: `./${TRAIL_POST_PREVIEW_OUT_DIR}`,
    cacheDir: `./${TRAIL_POST_PREVIEW_CACHE_DIR}`,
    viteCacheDir: TRAIL_POST_PREVIEW_VITE_CACHE_DIR,
    outDirAbs: resolve(root, TRAIL_POST_PREVIEW_OUT_DIR),
    cacheDirAbs: resolve(root, TRAIL_POST_PREVIEW_CACHE_DIR),
    viteCacheDirAbs: resolve(root, TRAIL_POST_PREVIEW_VITE_CACHE_DIR),
    markerFilename: TRAIL_POST_MARKER_FILENAME,
  };
}

/** @param {string} targetPath */
function pathExistsNoFollow(targetPath) {
  try {
    lstatSync(targetPath);
    return true;
  } catch (error) {
    if (error && typeof error === 'object' && 'code' in error && error.code === 'ENOENT') {
      return false;
    }
    throw error;
  }
}

/**
 * Fail-closed guard for GitHub Pages builds (`deploy-pages.yml`).
 * Requires `LU_TRAIL_POST` to be explicitly pinned to `"off"` and refuses any
 * leftover preview output or cache directory under `siteRoot`.
 *
 * @param {string} siteRoot
 * @param {Record<string, unknown>} [env]
 */
export function assertPagesBuildIsolated(siteRoot, env = process.env) {
  const raw = env[TRAIL_POST_ENV];
  if (raw !== 'off') {
    throw new TrailPostModeError(
      `${TRAIL_POST_ENV} must be explicitly pinned to "off" for GitHub Pages builds (got ${JSON.stringify(raw)}).`,
    );
  }
  const paths = getTrailPostPreviewPaths(siteRoot);
  for (const [label, dirPath] of [
    ['preview output directory', paths.outDirAbs],
    ['preview cache directory', paths.cacheDirAbs],
  ]) {
    if (pathExistsNoFollow(dirPath)) {
      throw new TrailPostModeError(
        `Leftover Trail Post ${label} (${dirPath}) must not exist during a GitHub Pages build.`,
      );
    }
  }
}

/**
 * Fail-closed pre-upload audit for `deploy-pages.yml`.
 * Refuses to upload if `LU_TRAIL_POST` is not `"off"`, if a leftover preview
 * directory exists, or if `distDir` carries the preview marker file or preview notice.
 *
 * Follows directory symlinks (with inode cycle protection) because
 * `actions/upload-pages-artifact` archives with `tar --dereference`.
 *
 * @param {{ siteRoot: string, distDir: string, env?: Record<string, unknown> }} options
 * @returns {{ filesScanned: number, htmlScanned: number }}
 */
export function assertNoTrailPostPreviewArtifact({ siteRoot, distDir, env = process.env }) {
  assertPagesBuildIsolated(siteRoot, env);

  const distPath = resolve(siteRoot, distDir);
  /** @type {import('node:fs').Stats} */
  let distStat;
  try {
    distStat = lstatSync(distPath);
  } catch (error) {
    if (error && typeof error === 'object' && 'code' in error && error.code === 'ENOENT') {
      throw new TrailPostModeError(`Pages artifact directory does not exist: ${distPath}`);
    }
    throw error;
  }
  if (distStat.isSymbolicLink() || !distStat.isDirectory()) {
    throw new TrailPostModeError(`Pages artifact directory is not a real directory: ${distPath}`);
  }

  const openReadFlags = fsConstants.O_RDONLY | (fsConstants.O_NONBLOCK ?? 0);

  /** @type {Set<string>} */
  const visitedDirs = new Set();
  /** @type {Array<{ dir: string, relPrefix: string, key: string }>} */
  const pending = [{ dir: distPath, relPrefix: '', key: `${distStat.dev}:${distStat.ino}` }];
  let filesScanned = 0;
  let htmlScanned = 0;

  while (pending.length > 0) {
    const current = /** @type {{ dir: string, relPrefix: string, key: string }} */ (pending.pop());
    if (visitedDirs.has(current.key)) continue;
    visitedDirs.add(current.key);

    for (const entry of readdirSync(current.dir, { withFileTypes: true })) {
      const rel = current.relPrefix ? `${current.relPrefix}/${entry.name}` : entry.name;
      const fullPath = join(current.dir, entry.name);

      if (entry.name === TRAIL_POST_MARKER_FILENAME) {
        throw new TrailPostModeError(
          `Refused Pages artifact: Trail Post preview marker found at ${rel}`,
        );
      }

      /** @type {number} */
      let fd;
      try {
        fd = openSync(fullPath, openReadFlags);
      } catch (error) {
        throw new TrailPostModeError(
          `Refused Pages artifact: unreadable entry ${rel} (${error instanceof Error ? error.message : String(error)})`,
        );
      }

      try {
        /** @type {import('node:fs').Stats} */
        let entryStat;
        try {
          entryStat = fstatSync(fd);
        } catch (error) {
          throw new TrailPostModeError(
            `Refused Pages artifact: unreadable entry ${rel} (${error instanceof Error ? error.message : String(error)})`,
          );
        }

        if (entryStat.isDirectory()) {
          pending.push({ dir: fullPath, relPrefix: rel, key: `${entryStat.dev}:${entryStat.ino}` });
          continue;
        }

        if (!entryStat.isFile()) {
          throw new TrailPostModeError(
            `Refused Pages artifact: entry ${rel} is not a regular file.`,
          );
        }

        filesScanned += 1;
        const lower = entry.name.toLowerCase();
        if (lower.endsWith('.html') || lower.endsWith('.htm')) {
          htmlScanned += 1;
          let html;
          try {
            html = readFileSync(fd, 'utf8');
          } catch (error) {
            throw new TrailPostModeError(
              `Refused Pages artifact: unreadable entry ${rel} (${error instanceof Error ? error.message : String(error)})`,
            );
          }
          if (html.includes(TRAIL_POST_NOTICE_ATTR)) {
            throw new TrailPostModeError(
              `Refused Pages artifact: Trail Post preview marker attribute (${TRAIL_POST_NOTICE_ATTR}) found in ${rel}`,
            );
          }
          if (html.includes(TRAIL_POST_NOTICE_TEXT)) {
            throw new TrailPostModeError(
              `Refused Pages artifact: Trail Post preview notice ("${TRAIL_POST_NOTICE_TEXT}") found in ${rel}`,
            );
          }
        }
      } finally {
        closeSync(fd);
      }
    }
  }

  return { filesScanned, htmlScanned };
}
