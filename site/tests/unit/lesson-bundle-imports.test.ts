// @vitest-environment node
import { readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { build } from 'esbuild';
import { expect, test } from 'vitest';

const site = resolve(__dirname, '../..');
const ENGINE = 'src/lib/lexicon/srs.ts';

/** Every component that a published lesson puts on its page: the A1 templates and the lesson files. */
function lessonComponents(): string[] {
  const templates = ['LessonExercise', 'LessonBlock'].map((name) => `src/trail-post/lesson/${name}.astro`);
  const lessons = readdirSync(resolve(site, 'src/content'), { recursive: true, encoding: 'utf8' })
    .filter((path) => path.endsWith('.mdx'))
    .map((path) => `src/content/${path}`);
  const names = [...templates, ...lessons].flatMap((path) =>
    [...readFileSync(resolve(site, path), 'utf8').matchAll(/^import (?!type\b).* from ['"](?:@site\/src|\.\.\/\.\.)\/components\/(\w+)['"]/gm)].map((match) => match[1]),
  );
  return [...new Set(names)].sort();
}

/** The site's own files that the browser gets with a component. Type imports are gone by then. */
async function filesOf(component: string): Promise<string[]> {
  const { metafile } = await build({
    absWorkingDir: site,
    entryPoints: [`src/components/${component}`],
    bundle: true,
    write: false,
    metafile: true,
    format: 'esm',
    outdir: 'unused',
    packages: 'external',
    loader: { '.css': 'empty' },
    logLevel: 'silent',
  });
  return Object.keys(metafile.inputs);
}

test('defect class: a lesson exercise brings the whole practice engine for one small helper', async () => {
  expect(await filesOf('LexiconPractice')).toContain(ENGINE); // the check does see the engine
  const components = lessonComponents();
  expect(components).toEqual(expect.arrayContaining(['StressWords', 'Quiz', 'Unjumble']));
  const files = await Promise.all(components.map(filesOf));
  expect(components.filter((_, index) => files[index].includes(ENGINE))).toEqual([]);
}, 60_000);
