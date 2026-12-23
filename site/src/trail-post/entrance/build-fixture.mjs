// Test-only Astro project with the two entrances at their full future size. Nothing
// under src/pages imports this module, and its output goes to a temporary directory.
import { execFileSync } from 'node:child_process';
import { cpSync, mkdirSync, mkdtempSync, readFileSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import sharp from 'sharp';

const TOWNS =
  'Київ Львів Харків Галич Чернігів Полтава Одеса Батурин Чигирин Острог Луцьк Холм Канів Дрогобич Чернівці Бахчисарай Ужгород Прага Відень Париж'.split(
    ' ',
  );
const TITLES = [
  'Битва під Оршею',
  'Скільки хат на один вечір?',
  'Стіни Софії Київської',
  'Гонець чекає під Конотопом',
  'Помаранчева революція',
  'Падіння Києва',
  'Хрещення Русі: Київ і Корсунь',
  'Революція на граніті',
];
// Lessons of each era in the proportions of the history plan, 140 in all.
const LESSONS = [8, 9, 7, 10, 11, 10, 12, 12, 17, 18, 12, 14];
const LINE = 'Пробний рядок: тут стоятиме одне речення з самої розповіді, приблизно такої довжини.';
const json = (path) => JSON.parse(readFileSync(path, 'utf8'));
const save = (path, value) => writeFileSync(path, JSON.stringify(value));
const towns = (i) => [TOWNS[(i * 7) % 20], TOWNS[(i * 11 + 3) % 20], TOWNS[(i * 3 + 5) % 20]];
const news = { published: '2026-01-01T00:00:00Z', en_title: 'Test', uk: LINE, en: 'Test line.' };
/** Keep `wanted` of the rows, spread evenly. */
const spread = (rows, wanted) =>
  Array.from({ length: wanted }, (_, i) => rows[Math.floor((i * rows.length) / wanted)]);

/** The root of the built project; its pages are in dist/. */
export async function buildEntrances({ lives = 410, events = 140 } = {}) {
  const root = mkdtempSync(join(tmpdir(), 'trail-post-entrances-'));
  symlinkSync(resolve('node_modules'), join(root, 'node_modules'), 'dir');
  for (const path of [
    'pages/bio/index.astro',
    'pages/hist/index.astro',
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
  const lessons = join(root, 'src/data/history/lessons');
  mkdirSync(join(bio, 'entries'), { recursive: true });
  mkdirSync(lessons);

  const plate = (width, height) =>
    sharp({ create: { width, height, channels: 3, background: '#b9a988' } })
      .webp()
      .toBuffer();
  const [portrait, landscape] = [await plate(168, 210), await plate(360, 240)];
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
          paragraphs: [1, 2, 3].map((n) => ({ n, text: ['Test'], evidence: 'Test' })),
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
      maps: ['<svg><g data-place="0"/><g data-place="1"/><g data-place="2"/></svg>'],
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

  const years = json('src/data/history/eras.json').flatMap(({ stages }, e) =>
    Array.from({ length: LESSONS[e] }, (_, i) => {
      const stage = stages[i % stages.length];
      return stage.from + Math.floor(i / stages.length);
    }),
  );
  spread(years, events).forEach((year, i) => {
    const folder = join(lessons, 'test-' + i);
    mkdirSync(folder);
    writeFileSync(join(folder, 'plate.webp'), landscape);
    save(join(folder, 'lesson.json'), {
      published: true,
      whats_new: news,
      year,
      title: TITLES[i % TITLES.length] + ' · проба ' + (i + 1),
      period: year < 0 ? -year + ' рік до н. е.' : year + ' рік',
      cover: { ...picture, width: 360, height: 240 },
      sections: [{ blocks: [{ type: 'map', stops: towns(i).map((name) => ({ name })) }] }],
    });
  });
  execFileSync(resolve('node_modules/.bin/astro'), ['build'], { cwd: root, encoding: 'utf8' });
  return root;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [lives, events] = process.argv.slice(2).map(Number);
  console.log(join(await buildEntrances({ lives, events }), 'dist'));
}
