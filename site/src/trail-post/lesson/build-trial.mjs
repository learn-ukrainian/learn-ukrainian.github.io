/**
 * Build one lesson in isolation. From site/, run
 * node src/trail-post/lesson/build-trial.mjs 01 <empty-output-directory>
 * The same HTML serves the course checker and opens offline, without a web server.
 */
import { build } from 'esbuild';
import { mkdirSync, readFileSync, writeFileSync, existsSync, copyFileSync, cpSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [number, output] = process.argv.slice(2);
if (!/^\d{2}$/.test(number) || !output) throw new Error('Supply a two-digit lesson number and a scratch directory.');
const folder = resolve(import.meta.dirname, '../../../');
const name = 'lesson-' + number;
const dist = resolve(output);
const page = resolve(dist, 'a1', name);
const data = resolve(folder, 'src/data/a1/lessons', name);
if (dist.startsWith(folder + '/public') || dist === resolve(folder, 'dist')) throw new Error('Use a separate scratch build.');
mkdirSync(page, { recursive: true });

const settings = {
  bundle: true, minify: true, jsx: 'automatic', legalComments: 'inline',
  define: { 'process.env.NODE_ENV': '"production"' },
  loader: { '.svg': 'dataurl', '.tsv': 'text' },
  absWorkingDir: folder,
};
const entry = contents => ({ contents: "import Trial from './Trial';\n" + contents, resolveDir: data, loader: 'tsx' });
const server = resolve(dist, 'render.cjs');
await build({
  ...settings, platform: 'node', outfile: server,
  stdin: entry(`
    import { renderToString } from 'react-dom/server';
    export { paths, readings } from './sounds';
    export const render = (files, sources) => renderToString(<Trial files={files} sources={sources} />);
  `),
});
const { render, paths, readings } = (await import(pathToFileURL(server))).default;
// The course checker also checks historical rows for this lesson's audio directory.
const recordings = resolve(folder, 'public/audio/a1', name);
if (existsSync(recordings)) cpSync(recordings, resolve(dist, 'audio/a1', name), { recursive: true });
const audio = {};
const missing = [];
for (const [id, url] of Object.entries(paths)) {
  const src = resolve(folder, 'public' + url);
  if (!existsSync(src)) {
    missing.push(url);
    continue;
  }
  const bytes = readFileSync(src);
  if (!bytes.length) throw new Error('Empty recording ' + url);
  audio[id] = 'data:audio/mpeg;base64,' + bytes.toString('base64');
  const file = resolve(dist, '.' + url);
  mkdirSync(dirname(file), { recursive: true });
  copyFileSync(src, file);
}
const alternatives = Object.entries(readings).filter(([id, other]) => !audio[id] && audio[other]);
const sources = { ...paths };
for (const [id, other] of alternatives) sources[id] = paths[other];
const { outputFiles } = await build({
  ...settings, write: false, outfile: resolve(dist, 'trial.js'),
  stdin: entry(`
    import { hydrateRoot } from 'react-dom/client';
    const files = ${JSON.stringify(audio)};
    for (const [id, other] of ${JSON.stringify(alternatives)}) files[id] = files[other];
    const sources = ${JSON.stringify(sources)};
    hydrateRoot(document.getElementById('lesson'), <Trial files={files} sources={sources} />);
  `),
});
const content = suffix => outputFiles.find(file => file.path.endsWith(suffix)).text;
const files = { ...audio };
for (const [id, other] of alternatives) files[id] = files[other];
const html = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Learn Ukrainian · A1 · Lesson ${Number(number)}</title>
<style>body{margin:0}${content('.css')}</style></head>
<body><div id="lesson">${render(files, sources)}</div><script>${content('.js').replaceAll(/<\/script/gi, '<\\/script')}</script></body></html>`;
writeFileSync(resolve(page, 'index.html'), html);
writeFileSync(resolve(dist, 'index.html'), `<a href="./a1/${name}/">Lesson ${Number(number)}</a>`);
writeFileSync(resolve(dist, 'missing.txt'), missing.join('\n') + '\n');
console.log(`${name} built. Embedded ${Object.keys(audio).length} recordings. Missing ${missing.length} (see missing.txt).`);
