// Test-only Astro project with the entrance at its full future size. Nothing
// under src/pages imports this module, and its output goes to a temporary directory.
import { execFileSync } from 'node:child_process';
import {
  cpSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  symlinkSync,
  writeFileSync,
} from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import sharp from 'sharp';

const LINE = 'Пробний рядок: тут стоятиме одне речення з самої розповіді, приблизно такої довжини.';
const json = (path) => JSON.parse(readFileSync(path, 'utf8'));
const save = (path, value) => writeFileSync(path, JSON.stringify(value));
/** The places of the finished lives, one list for each, so the test lives carry as many. */
const LISTS = readdirSync('src/data/bio/entries').map((slug) => [
  ...new Set(json(join('src/data/bio/entries', slug, 'entry.json')).stops.map(({ town }) => town)),
]);
const towns = (i) => {
  const list = LISTS[i % LISTS.length];
  const first = Math.floor(i / LISTS.length) % list.length;
  return [...list.slice(first), ...list.slice(0, first)];
};
const news = { published: '2026-01-01T00:00:00Z', en_title: 'Test', uk: LINE, en: 'Test line.' };
/** Keep `wanted` of the rows, spread evenly. */
const spread = (rows, wanted) =>
  Array.from({ length: wanted }, (_, i) => rows[Math.floor((i * rows.length) / wanted)]);

/** The root of the built project; its pages are in dist/. */
export async function buildEntrance(lives = 410) {
  const root = mkdtempSync(join(tmpdir(), 'trail-post-entrance-'));
  symlinkSync(resolve('node_modules'), join(root, 'node_modules'), 'dir');
  for (const path of [
    'pages/bio/index.astro',
    'pages/hist/era',
    'data/bio/retired.mjs',
    'data/history/eras.json',
    'data/arc-a1.json',
    'trail-post',
    'lib/a1-entry.ts',
    'lib/public-tracks.ts',
    'lib/public-tracks.mjs',
    'lib/public-tracks-core.mjs',
    'lib/public-tracks-core.d.mts',
    'lib/i18n',
  ])
    cpSync(join('src', path), join(root, 'src', path), { recursive: true });
  const bio = join(root, 'src/data/bio');
  mkdirSync(join(bio, 'entries'), { recursive: true });

  const portrait = await sharp({
    create: { width: 168, height: 210, channels: 3, background: '#b9a988' },
  })
    .webp()
    .toBuffer();
  const picture = {
    file: 'plate',
    width: 168,
    height: 210,
    alt: 'Test',
    caption: 'Test',
    credit: 'Test',
  };

  const { dates } = json('src/data/bio/timeline.json');
  const names = new Map(json('src/data/bio/people.json').map(({ n, name }) => [n, name]));
  // Living people stay out of a test set.
  const people = dates.map(({ n, years }) => ({
    n,
    name: years.startsWith('нар.') ? 'Ім’я Пробне (' + n + ')' : names.get(n),
  }));
  for (let n = 1000; people.length < 410; n++) {
    people.push({ n, name: 'Ім’я Пробне (' + n + ')' });
    dates.push({ ...dates[(n * 13) % 395], n });
  }
  const chosen = spread(people, lives);
  save(join(bio, 'people.json'), people);
  save(join(bio, 'timeline.json'), { dates });
  save(join(bio, 'series.json'), { order: chosen.map(({ n }) => n) });
  chosen.forEach(({ n, name }, i) => {
    const folder = join(bio, 'entries', 'test-' + n);
    mkdirSync(folder);
    writeFileSync(join(folder, 'plate.webp'), portrait);
    save(join(folder, 'entry.json'), {
      published: true,
      person: n,
      whats_new: news,
      title: name,
      role: 'Test',
      period: 'Test',
      era: 'ochre',
      duration: 'Test',
      opening: picture,
      chapters: [
        {
          number: 'I',
          title: 'Test',
          paragraphs: towns(i).map((_, at) => ({ n: at + 1, text: ['Test'], evidence: 'Test' })),
        },
      ],
      stops: towns(i).map((town, at) => ({
        paragraph: at + 1,
        pin: at,
        town,
        date: 'Test',
        map: 0,
        approx: false,
      })),
      maps: [
        '<svg>' +
          towns(i)
            .map((_, at) => `<g data-place="${at}"/>`)
            .join('') +
          '</svg>',
      ],
      glossary: [{ word: 'Test', meaning: 'Test', source: 'Test' }],
      years: [{ date: '1', event: 'Test' }],
      family: { list: ['Test'] },
      world: ['Test'],
      witness: ['Test'],
      unknown: 'Test',
      sourceIntro: 'Test',
      sources: [
        { id: 'ev1', title: 'Test', body: [] },
        { id: 'credit', title: 'Test', body: [] },
      ],
      pictures: [picture],
      visit: ['Test'],
      media: ['Test'],
      sentence: ['Test'],
      attribution: 'Test',
    });
  });

  execFileSync(resolve('node_modules/.bin/astro'), ['build'], { cwd: root, encoding: 'utf8' });
  return root;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  console.log(join(await buildEntrance(Number(process.argv[2] ?? 410)), 'dist'));
}
