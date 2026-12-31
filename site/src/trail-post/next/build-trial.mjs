// From site/ run node src/trail-post/next/build-trial.mjs <scratch-directory>.
// Like the earlier trial builder, bundle in memory. There is no Astro route.
import { build } from 'esbuild';
import { mkdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs';
import { resolve } from 'node:path';

if (!process.argv[2]) throw Error('Supply an output directory outside site/.');
const output = resolve(process.argv[2]);
const site = resolve(import.meta.dirname, '../../..');
if (output === site || output.startsWith(site + '/'))
  throw Error('Keep this preview outside site/.');
const data = resolve(site, 'src/data/a1/next/lesson-01');
const read = (file) => readFileSync(resolve(data, file), 'utf8');
const files = {};
const missing = [];
for (const row of read('sound/recordings.tsv').trim().split(/\r?\n/).slice(1)) {
  const [line, spoken, id, , source] = row.split('\t');
  if (files[id] || id.startsWith('video-')) continue;
  const path = resolve(data, 'sound', id + '.mp3');
  if (!existsSync(path)) {
    if (!id.startsWith('l1-') && !id.startsWith('conversation-'))
      throw Error('Missing recording ' + id);
    missing.push([line, spoken, id, source].join('\t'));
    continue;
  }
  const bytes = readFileSync(path);
  if (!bytes.length) throw Error('Empty recording ' + id);
  files[id] = 'data:audio/mpeg;base64,' + bytes.toString('base64');
}

const { outputFiles } = await build({
  absWorkingDir: site,
  write: false,
  outfile: 'lesson.js',
  bundle: true,
  minify: true,
  jsx: 'automatic',
  legalComments: 'inline',
  loader: { '.md': 'text', '.tsv': 'text', '.svg': 'dataurl' },
  define: { 'process.env.NODE_ENV': '"production"' },
  stdin: {
    resolveDir: import.meta.dirname,
    loader: 'tsx',
    contents: `
    import {createRoot} from 'react-dom/client';
    import {Lesson} from './Lesson';
    import './lesson.css';
    createRoot(document.querySelector('#lesson')).render(<Lesson files={${JSON.stringify(files)}}/>);
  `,
  },
});
const bundle = (ext) => outputFiles.find((file) => file.path.endsWith(ext)).text;
const html = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Learn Ukrainian · Lesson 1</title>
<style>${bundle('.css')}</style></head>
<body><div id="lesson"></div><script>${bundle('.js').replaceAll(/<\/script/gi, '<\\/script')}</script></body></html>`;
mkdirSync(output, { recursive: true });
writeFileSync(resolve(output, 'lesson-01.html'), html);
writeFileSync(resolve(output, 'missing.txt'), missing.map((row) => row + '\n').join(''));
console.log(`${Object.keys(files).length} clips embedded. ${missing.length} missing cues.`);
