// From site/ run node src/data/a1/lessons/lesson-01/try/build.mjs OUTPUT.html
// Keep the trial out of the public route and out of the production page registry.
import { readFile, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { build } from 'vite';
import { clips } from './clips.ts';

const out = process.argv[2];
if (!out) throw new Error('Supply the destination HTML file');
const sounds = {};
for (const path of new Set(Object.values(clips))) {
  const bytes = await readFile('public' + path);
  sounds[path] = 'data:audio/mpeg;base64,' + bytes.toString('base64');
}

const [{ output }] = await build({
  configFile: false,
  publicDir: false,
  define: { __OFFLINE_AUDIO__: JSON.stringify(sounds), 'process.env.NODE_ENV': '"production"' },
  build: {
    write: false,
    lib: { entry: fileURLToPath(new URL('./main.tsx', import.meta.url)), formats: ['iife'], name: 'LessonOne' },
  },
});
let script = output.find(asset => asset.type === 'chunk').code;
// The shared scene register asks Vite to emit its prints separately. Embed only this lesson’s pairs.
for (const asset of output) {
  if (asset.type !== 'asset' || !/^(ram-and-schoolbooks|bird-whistles|reader-and-cat)-(day|night)\.svg$/.test(asset.fileName)) continue;
  script = script.replaceAll('/' + asset.fileName, 'data:image/svg+xml;base64,' + Buffer.from(asset.source).toString('base64'));
}
const css = output.find(asset => asset.fileName.endsWith('.css')).source;
const html = `<!doctype html>
<html lang="en" data-trail-post data-trail-post-route="a1-course" data-chrome-locale="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; media-src data:; font-src data:">
<title>1. Ukrainian letters on the streets of Kyiv</title>
<style>${css}</style>
</head>
<body><div id="lesson"></div><script>${script.replace(/<\/script/gi, '<\\/script')}</script></body></html>`;
if (Buffer.byteLength(html) > 14_000_000) throw new Error('Offline lesson exceeds 14 MB');
await writeFile(out, html);
console.log(`Offline lesson · ${Buffer.byteLength(html)} bytes`);
