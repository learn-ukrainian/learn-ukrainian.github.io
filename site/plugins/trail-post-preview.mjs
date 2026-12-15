// @ts-check
/**
 * Astro / Vite helpers for isolated `LU_TRAIL_POST=preview` builds (TP-00).
 *
 * Loaded dynamically from `astro.config.mjs` ONLY in `preview` mode.
 *
 * Mirror-directory replacement mechanics (verified against Astro 7 + @astrojs/mdx):
 * - Any file at `site/src/trail-post/replace/<path>` stands in for the existing
 *   `site/src/<path>` in preview builds only. A mirrored file whose original
 *   `site/src/<path>` does not exist fails the build closed with a clear message.
 * - Layouts, components (including `.astro` components imported inside MDX via
 *   `@astrojs/starlight/components`), and regular modules outside `src/pages/`
 *   are redirected in Vite's `resolveId` hook (`enforce: 'pre'`). A replacement
 *   file importing the original path it replaced is allowed through without recursion.
 * - Page routes (`src/pages/**`) keep their original module ID so Astro's
 *   route-component -> CSS asset graph stays intact; Vite's `load` hook replaces
 *   the page's source with a minimal Astro wrapper delegating to the mirrored
 *   counterpart (preserving `getStaticPaths`, `prerender`, `Astro.props`, and all
 *   scoped styles of the replacement page).
 */
import { execFileSync } from 'node:child_process';
import {
  closeSync,
  constants as fsConstants,
  fstatSync,
  ftruncateSync,
  lstatSync,
  mkdirSync,
  openSync,
  readFileSync,
  readdirSync,
  rmSync,
  writeFileSync,
  writeSync,
} from 'node:fs';
import { dirname, isAbsolute, join, relative, resolve, sep } from 'node:path';
import {
  TRAIL_POST_MARKER_FILENAME,
  TrailPostModeError,
} from '../src/lib/trail-post-mode.mjs';

export const TRAIL_POST_REPLACE_DIR = 'src/trail-post/replace';

const EXTENSION_CANDIDATES = Object.freeze(['.ts', '.tsx', '.js', '.jsx', '.mjs', '.mts', '.astro']);

const ROBOTS_NOINDEX_RE =
  /<meta\b[^>]*\bname\s*=\s*["']robots["'][^>]*\bcontent\s*=\s*["'][^"']*\bnoindex\b[^"']*["'][^>]*>|<meta\b[^>]*\bcontent\s*=\s*["'][^"']*\bnoindex\b[^"']*["'][^>]*\bname\s*=\s*["']robots["'][^>]*>/i;

const NOINDEX_META_TAG = '<meta name="robots" content="noindex, nofollow">';
const PREVIEW_ROBOTS_TXT = 'User-agent: *\nDisallow: /\n';

/**
 * @param {string} baseDir
 * @param {string} candidatePath
 */
function isInsideDir(baseDir, candidatePath) {
  const rel = relative(baseDir, candidatePath);
  return rel !== '' && !rel.startsWith('..') && !isAbsolute(rel);
}

/**
 * Walk `site/src/trail-post/replace/` and map each mirrored file to the existing
 * file under `site/src/` that it replaces.
 *
 * Fails closed if:
 * - any symlink appears under `src/trail-post/replace/`,
 * - a mirrored path targets `src/trail-post/...` itself, or
 * - the original file `site/src/<path>` does not exist as a regular file.
 *
 * @param {string} siteRoot
 * @returns {Map<string, string>} Map of absolute original path -> absolute mirror path
 */
export function discoverTrailPostReplacements(siteRoot) {
  const root = resolve(siteRoot);
  const srcRoot = resolve(root, 'src');
  const trailPostRoot = resolve(srcRoot, 'trail-post');
  const replaceRoot = resolve(root, TRAIL_POST_REPLACE_DIR);
  /** @type {Map<string, string>} */
  const replacements = new Map();

  /** @type {import('node:fs').Stats} */
  let rootStat;
  try {
    rootStat = lstatSync(replaceRoot);
  } catch (error) {
    if (error && typeof error === 'object' && 'code' in error && error.code === 'ENOENT') {
      return replacements;
    }
    throw error;
  }
  if (rootStat.isSymbolicLink() || !rootStat.isDirectory()) {
    throw new TrailPostModeError(
      `Trail Post mirror directory ${TRAIL_POST_REPLACE_DIR} must be a real directory.`,
    );
  }

  /** @type {Array<{ dir: string, relPrefix: string }>} */
  const stack = [{ dir: replaceRoot, relPrefix: '' }];
  while (stack.length > 0) {
    const current = /** @type {{ dir: string, relPrefix: string }} */ (stack.pop());
    const entries = readdirSync(current.dir, { withFileTypes: true }).sort((a, b) =>
      a.name.localeCompare(b.name),
    );
    for (const entry of entries) {
      const fullPath = join(current.dir, entry.name);
      const relPosix = current.relPrefix ? `${current.relPrefix}/${entry.name}` : entry.name;
      const stat = lstatSync(fullPath);

      if (stat.isSymbolicLink()) {
        throw new TrailPostModeError(
          `Trail Post mirror entry must not be a symlink: ${TRAIL_POST_REPLACE_DIR}/${relPosix}`,
        );
      }
      if (stat.isDirectory()) {
        stack.push({ dir: fullPath, relPrefix: relPosix });
        continue;
      }
      if (!stat.isFile()) {
        throw new TrailPostModeError(
          `Trail Post mirror entry must be a regular file: ${TRAIL_POST_REPLACE_DIR}/${relPosix}`,
        );
      }

      const originalAbs = resolve(srcRoot, relPosix);
      if (
        !isInsideDir(srcRoot, originalAbs) ||
        originalAbs === trailPostRoot ||
        isInsideDir(trailPostRoot, originalAbs)
      ) {
        throw new TrailPostModeError(
          `Trail Post mirror target must map to src/ outside src/trail-post/: ${TRAIL_POST_REPLACE_DIR}/${relPosix}`,
        );
      }
      /** @type {import('node:fs').Stats | null} */
      let originalStat = null;
      try {
        originalStat = lstatSync(originalAbs);
      } catch (error) {
        if (!(error && typeof error === 'object' && 'code' in error && error.code === 'ENOENT')) {
          throw error;
        }
      }
      if (!originalStat || !originalStat.isFile()) {
        throw new TrailPostModeError(
          `Trail Post mirror file "${TRAIL_POST_REPLACE_DIR}/${relPosix}" has no existing original at "src/${relPosix}".`,
        );
      }

      replacements.set(originalAbs, fullPath);
    }
  }

  return replacements;
}

/**
 * Resolve an absolute path (possibly without file extension) against `replacementMap`.
 *
 * @param {string} candidate
 * @param {Map<string, string>} replacementMap
 * @returns {string | null}
 */
function matchReplacementKey(candidate, replacementMap) {
  if (replacementMap.has(candidate)) return candidate;
  for (const ext of EXTENSION_CANDIDATES) {
    const withExt = `${candidate}${ext}`;
    if (replacementMap.has(withExt)) return withExt;
  }
  for (const ext of EXTENSION_CANDIDATES) {
    const indexCandidate = join(candidate, `index${ext}`);
    if (replacementMap.has(indexCandidate)) return indexCandidate;
  }
  return null;
}

/**
 * Build a minimal Astro page wrapper that delegates to `targetAbs` while keeping
 * the original `src/pages/...` Vite module ID so Astro's route->CSS graph matches.
 *
 * @param {string} targetAbs
 */
export function buildPageProxyAstroSource(targetAbs) {
  const targetSource = readFileSync(targetAbs, 'utf8');
  const frontmatterMatch = targetSource.match(/^---\r?\n([\s\S]*?)\r?\n---/);
  const frontmatter = frontmatterMatch ? frontmatterMatch[1] : '';
  const exportsGetStaticPaths =
    /\bexport\s+(?:async\s+)?function\s+getStaticPaths\b|\bexport\s+(?:const|let|var)\s+getStaticPaths\b|\bexport\s*\{[^}]*\bgetStaticPaths\b[^}]*\}/.test(
      frontmatter,
    );
  const exportsPrerender =
    /\bexport\s+(?:const|let|var)\s+prerender\b|\bexport\s*\{[^}]*\bprerender\b[^}]*\}/.test(frontmatter);

  const spec = JSON.stringify(targetAbs);
  const lines = ['---', `import Replacement from ${spec};`];
  if (exportsGetStaticPaths) {
    lines.push(`export { getStaticPaths } from ${spec};`);
  }
  if (exportsPrerender) {
    lines.push(`export { prerender } from ${spec};`);
  }
  lines.push('---', '<Replacement {...Astro.props} />', '');
  return lines.join('\n');
}

/**
 * Vite plugin that redirects files mirrored under `site/src/trail-post/replace/`
 * during `preview` builds and dev sessions.
 *
 * @param {{ siteRoot: string, replacements?: Map<string, string> }} options
 * @returns {import('vite').Plugin}
 */
export function createTrailPostVitePlugin({ siteRoot, replacements }) {
  const root = resolve(siteRoot);
  const pagesDirPrefix = resolve(root, 'src', 'pages') + sep;
  const starlightCompatEntry = resolve(root, 'src', 'starlight-compat', 'index.ts');
  const replacementMap = replacements ?? discoverTrailPostReplacements(root);

  return {
    name: 'trail-post-preview-replacements',
    enforce: 'pre',
    resolveId(source, importer) {
      if (!source || source.startsWith('\0')) return null;

      const hashIdx = source.indexOf('#');
      const withoutHash = hashIdx === -1 ? source : source.slice(0, hashIdx);
      const hash = hashIdx === -1 ? '' : source.slice(hashIdx);
      const queryIdx = withoutHash.indexOf('?');
      const pathPart = queryIdx === -1 ? withoutHash : withoutHash.slice(0, queryIdx);
      const query = queryIdx === -1 ? '' : withoutHash.slice(queryIdx);

      // Leave Astro virtual sub-modules (?astro&type=style/script) untouched.
      if (query.includes('astro&')) return null;

      /** @type {string | null} */
      let candidate = null;
      if (pathPart === '@astrojs/starlight/components') {
        candidate = starlightCompatEntry;
      } else if (pathPart.startsWith('@site/')) {
        candidate = resolve(root, pathPart.slice('@site/'.length));
      } else if (pathPart.startsWith('/')) {
        const absDirect = resolve(pathPart);
        const absFromRoot = resolve(root, pathPart.slice(1));
        candidate = matchReplacementKey(absDirect, replacementMap) ? absDirect : absFromRoot;
      } else if (importer && pathPart.startsWith('.')) {
        const impClean = importer.split('?')[0].split('#')[0];
        if (impClean.startsWith('\0')) return null;
        candidate = resolve(dirname(impClean), pathPart);
      } else {
        return null;
      }

      const matchedOriginal = matchReplacementKey(candidate, replacementMap);
      if (!matchedOriginal) return null;

      // Page routes stay under their original ID and delegate in load() so Astro
      // keeps attaching scoped CSS chunks to the route manifest.
      if (matchedOriginal.startsWith(pagesDirPrefix)) return null;

      const target = /** @type {string} */ (replacementMap.get(matchedOriginal));

      // Allow a replacement module to import the original module it wraps without recursion.
      const impClean = importer ? resolve(importer.split('?')[0].split('#')[0]) : null;
      if (impClean === target) return null;

      return `${target}${query}${hash}`;
    },
    load(id) {
      if (!id || id.startsWith('\0') || id.includes('?') || id.includes('#')) return null;
      const abs = resolve(id);
      if (!abs.startsWith(pagesDirPrefix)) return null;

      const target = replacementMap.get(abs);
      if (!target) return null;

      if (abs.endsWith('.astro')) {
        return {
          code: buildPageProxyAstroSource(target),
          map: null,
        };
      }
      const spec = JSON.stringify(target);
      return {
        code: `export * from ${spec};\n`,
        map: null,
      };
    },
  };
}

/**
 * Guard that `outDir` is an isolated directory under `siteRoot` and never `site/dist`.
 *
 * @param {string} siteRoot
 * @param {string} outDir
 */
function assertIsolatedPreviewOutDir(siteRoot, outDir) {
  const root = resolve(siteRoot);
  const target = resolve(root, outDir);
  const prodDist = resolve(root, 'dist');
  if (target === prodDist || target === root || !isInsideDir(root, target)) {
    throw new TrailPostModeError(
      `Trail Post preview output directory must be an isolated subdirectory under ${root}, not ${target}.`,
    );
  }
  return target;
}

/**
 * Empty the preview output directory before a preview build starts so no stale
 * output survives across runs.
 *
 * @param {{ siteRoot: string, outDir: string }} options
 */
export function cleanTrailPostPreviewOutDir({ siteRoot, outDir }) {
  const target = assertIsolatedPreviewOutDir(siteRoot, outDir);
  rmSync(target, { recursive: true, force: true });
  mkdirSync(target, { recursive: true });
  return target;
}

/**
 * Resolve the current source commit SHA for the preview marker file.
 *
 * @param {string} siteRoot
 * @param {Record<string, unknown>} [env]
 * @returns {string}
 */
export function resolveSourceCommit(siteRoot, env = process.env) {
  try {
    const sha = execFileSync('git', ['rev-parse', 'HEAD'], {
      cwd: resolve(siteRoot),
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim();
    if (sha) return sha;
  } catch {
    // Fall back to GITHUB_SHA or "unknown" when .git metadata is unavailable.
  }
  const envSha = typeof env.GITHUB_SHA === 'string' ? env.GITHUB_SHA.trim() : '';
  return envSha || 'unknown';
}

/**
 * Guarantee an HTML document carries a `noindex` robots meta tag.
 *
 * @param {string} html
 * @returns {{ html: string, modified: boolean }}
 */
export function ensureNoindexMeta(html) {
  if (ROBOTS_NOINDEX_RE.test(html)) {
    return { html, modified: false };
  }
  if (/<head\b[^>]*>/i.test(html)) {
    return {
      html: html.replace(/<head\b[^>]*>/i, (match) => `${match}${NOINDEX_META_TAG}`),
      modified: true,
    };
  }
  if (/<\/head>/i.test(html)) {
    return {
      html: html.replace(/<\/head>/i, `${NOINDEX_META_TAG}$&`),
      modified: true,
    };
  }
  return {
    html: `${NOINDEX_META_TAG}${html}`,
    modified: true,
  };
}

/**
 * Post-process an isolated preview build output:
 * - Remove `count.js` so no analytics script is shipped.
 * - Replace `robots.txt` with `Disallow: /`.
 * - Ensure every emitted `.html` file (including redirect stubs) carries `noindex`.
 * - Write the root `trail-post-preview.json` marker naming the mode and source commit.
 *
 * @param {{ siteRoot: string, outDir: string, env?: Record<string, unknown> }} options
 */
export function finalizeTrailPostPreviewBuild({ siteRoot, outDir, env = process.env }) {
  const target = assertIsolatedPreviewOutDir(siteRoot, outDir);

  rmSync(join(target, 'count.js'), { force: true });
  writeFileSync(join(target, 'robots.txt'), PREVIEW_ROBOTS_TXT, 'utf8');

  let htmlChecked = 0;
  let htmlUpdated = 0;
  const openHtmlFlags =
    fsConstants.O_RDWR |
    (fsConstants.O_NOFOLLOW ?? 0) |
    (fsConstants.O_NONBLOCK ?? 0);
  /** @type {string[]} */
  const stack = [target];
  while (stack.length > 0) {
    const dir = /** @type {string} */ (stack.pop());
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
      const fullPath = join(dir, entry.name);
      if (entry.isDirectory()) {
        stack.push(fullPath);
      } else if (!entry.isSymbolicLink() && /\.(?:html|htm)$/i.test(entry.name)) {
        /** @type {number} */
        let fd;
        try {
          fd = openSync(fullPath, openHtmlFlags);
        } catch (error) {
          throw new TrailPostModeError(
            `Trail Post preview HTML file ${fullPath} is unreadable: ${error instanceof Error ? error.message : String(error)}`,
          );
        }
        try {
          const stat = fstatSync(fd);
          if (!stat.isFile()) {
            throw new TrailPostModeError(
              `Trail Post preview HTML entry ${fullPath} is not a regular file.`,
            );
          }
          htmlChecked += 1;
          const original = readFileSync(fd, 'utf8');
          const { html, modified } = ensureNoindexMeta(original);
          if (modified) {
            const payload = Buffer.from(html, 'utf8');
            ftruncateSync(fd, 0);
            let offset = 0;
            while (offset < payload.length) {
              offset += writeSync(fd, payload, offset, payload.length - offset, offset);
            }
            htmlUpdated += 1;
          }
        } finally {
          closeSync(fd);
        }
      }
    }
  }

  const commit = resolveSourceCommit(siteRoot, env);
  const markerPath = join(target, TRAIL_POST_MARKER_FILENAME);
  writeFileSync(
    markerPath,
    `${JSON.stringify({ mode: 'preview', commit }, null, 2)}\n`,
    'utf8',
  );

  return { commit, markerPath, htmlChecked, htmlUpdated };
}

/**
 * Fail closed before starting `astro preview` if the isolated preview output
 * has not been built yet or is missing a valid preview marker.
 *
 * @param {{ siteRoot: string, outDir: string }} options
 */
export function assertPreviewReadyToServe({ siteRoot, outDir }) {
  const target = assertIsolatedPreviewOutDir(siteRoot, outDir);
  const markerPath = join(target, TRAIL_POST_MARKER_FILENAME);
  const openReadFlags = fsConstants.O_RDONLY | (fsConstants.O_NONBLOCK ?? 0);
  /** @type {number} */
  let fd;
  try {
    fd = openSync(markerPath, openReadFlags);
  } catch (error) {
    if (error && typeof error === 'object' && 'code' in error && error.code === 'ENOENT') {
      throw new TrailPostModeError(
        `Trail Post preview output is missing ${TRAIL_POST_MARKER_FILENAME} in ${target}; run "npm run build:trail-post" first.`,
      );
    }
    throw new TrailPostModeError(
      `Trail Post preview marker ${markerPath} is unreadable: ${error instanceof Error ? error.message : String(error)}`,
    );
  }

  /** @type {string} */
  let rawMarker;
  try {
    const markerStat = fstatSync(fd);
    if (!markerStat.isFile()) {
      throw new TrailPostModeError(
        `Trail Post preview marker ${markerPath} is not a regular file.`,
      );
    }
    rawMarker = readFileSync(fd, 'utf8');
  } finally {
    closeSync(fd);
  }

  /** @type {unknown} */
  let parsed;
  try {
    parsed = JSON.parse(rawMarker);
  } catch (error) {
    throw new TrailPostModeError(
      `Trail Post preview marker ${markerPath} is not valid JSON: ${error instanceof Error ? error.message : String(error)}`,
    );
  }
  if (!parsed || typeof parsed !== 'object' || /** @type {{ mode?: unknown }} */ (parsed).mode !== 'preview') {
    throw new TrailPostModeError(
      `Trail Post preview marker ${markerPath} does not declare mode "preview".`,
    );
  }
}
