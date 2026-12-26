/**
 * The Markdown processor of the site, with an optional cache of compiled MDX lessons.
 *
 * A production build compiles every lesson, though few merges change one. With
 * LU_MDX_CACHE_DIR set, a lesson whose inputs are unchanged takes its compiled result
 * from that directory. Without it nothing is read or written; deploy-pages.yml leaves
 * it unset, so the public site is always compiled in full.
 *
 * It wraps `createMdxRenderer`, the hook Astro gives Markdown processors for `.mdx`.
 * When something cannot be part of the key, the lesson is compiled, never guessed.
 */
import { createHash, randomUUID } from 'node:crypto';
import { mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { unified } from '@astrojs/markdown-remark';
import remarkDirective from 'remark-directive';
import remarkGfm from 'remark-gfm';
import remarkAdmonitions from './remark-admonitions.mjs';
import vocabEtymologyLinker from './vocab-etymology-link.mjs';

const remarkPlugins = [remarkDirective, remarkAdmonitions, remarkGfm, vocabEtymologyLinker];

/**
 * Every file besides the lesson that decides its compiled result, from site/. The unit test
 * compiles a lesson in a process that may read nothing else. npm's own lockfile inside
 * node_modules lists the packages that are really installed.
 */
export const CACHE_INPUTS = [
  'node_modules/.package-lock.json',
  'plugins/mdx-compile-cache.mjs',
  'plugins/remark-admonitions.mjs',
  'plugins/vocab-etymology-link.mjs',
  'src/data/etymology-lemma-index.mjs',
  'src/data/etymology-manifest.json',
  'src/data/vesum-vocab-lemmas.json',
];

let compiled = 0;
let reused = 0;

/** @param {string | Buffer} data */
const sha256 = (data) => createHash('sha256').update(data).digest('hex');

/**
 * JSON of a value, or an error if JSON would lose part of it (a function, a Map, a RegExp).
 * The plugins above are the exception: CACHE_INPUTS covers their code.
 * @param {unknown} value
 */
function exactJson(value) {
  return JSON.stringify(value, (_key, part) => {
    if (typeof part === 'function' && remarkPlugins.includes(part)) return `plugin ${remarkPlugins.indexOf(part)}`;
    const plain = part === null || typeof part !== 'object' || Array.isArray(part) ||
      [Object.prototype, null].includes(Object.getPrototypeOf(part));
    if (typeof part === 'function' || !plain) throw new TypeError('a value has no exact JSON form');
    return part;
  });
}

/** The stored result, or undefined if the entry is missing or damaged. @param {string} path */
function readEntry(path) {
  try {
    const entry = readFileSync(path, 'utf8');
    const body = entry.slice(65);
    return entry.startsWith(`${sha256(body)}\n`) ? JSON.parse(body) : undefined;
  } catch {
    return undefined;
  }
}

/** Another build may write the same entry: rename makes each one appear whole. @param {string} path @param {string} body */
function writeEntry(path, body) {
  const unfinished = `${path}.${randomUUID()}`;
  writeFileSync(unfinished, `${sha256(body)}\n${body}`);
  renameSync(unfinished, path);
}

/**
 * @param {ReturnType<typeof unified>} processor
 * @param {string} cacheDir
 * @param {URL[]} inputs
 */
export function withMdxCache(processor, cacheDir, inputs = CACHE_INPUTS.map((path) => new URL(`../${path}`, import.meta.url))) {
  return {
    ...processor,
    /** @param {Parameters<NonNullable<typeof processor.createMdxRenderer>>} options */
    async createMdxRenderer(...options) {
      const renderer = await processor.createMdxRenderer(...options);
      /** @type {string} */
      let base;
      try {
        base = exactJson([
          process.version,
          process.env.ASTRO_PERFORMANCE_BENCHMARK ?? null, // Astro leaves plugins out when it is set
          inputs.map((input) => sha256(readFileSync(input))),
          processor.options,
          options,
        ]);
        mkdirSync(cacheDir, { recursive: true });
      } catch (error) {
        console.warn(`[mdx-cache] not used: ${error}`);
        return renderer;
      }
      return {
        /** @param {Parameters<typeof renderer.process>} lesson */
        async process(...lesson) {
          let path;
          try {
            path = join(cacheDir, sha256(base + exactJson(lesson)));
          } catch {
            // No exact key: compile without the cache.
          }
          const stored = path && readEntry(path);
          if (stored) {
            reused += 1;
            return stored;
          }
          compiled += 1;
          const result = await renderer.process(...lesson);
          try {
            if (path) writeEntry(path, exactJson(result));
          } catch (error) {
            console.warn(`[mdx-cache] result not kept: ${error}`);
          }
          return result;
        },
      };
    },
  };
}

/** `markdown.processor` of astro.config.mjs. */
export function siteMarkdown(cacheDir = process.env.LU_MDX_CACHE_DIR) {
  const processor = unified({ remarkPlugins });
  if (!cacheDir) return processor;
  process.once('exit', () => console.error(`[mdx-cache] ${compiled} lessons compiled, ${reused} reused`));
  return withMdxCache(processor, cacheDir);
}
