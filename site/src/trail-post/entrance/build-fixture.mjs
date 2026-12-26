// Test-only Astro project with the two entrances at their full future size. Nothing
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
export async function buildEntrances({ lives = 410, events = 140 } = {}) {
  const root = mkdtempSync(join(tmpdir(), 'trail-post-entrances-'));
  symlinkSync(resolve('node_modules'), join(root, 'node_modules'), 'dir');
  for (const path of [
    'pages/bio/index.astro',
    'pages/hist/[...index].astro',
    'pages/hist/era',
    'data/bio/retired.mjs',
    'data/history/eras.json',
    'data/arc-a1.json',
    'trail-post',
    'lib/a1-entry.ts',
    'lib/activity-retry.ts',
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

  const years = json('src/data/history/eras.json').flatMap(({ stages }, e) =>
    Array.from({ length: LESSONS[e] }, (_, i) => {
      const stage = stages[i % stages.length];
      return stage.from + Math.floor(i / stages.length);
    }),
  );
  // The ways to give a date: one year, a span, centuries that do not show the years, or no `when`.
  const ROMAN = ['IX', 'X', 'XI', 'XII', 'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX'];
  const times = [
    () => ({}),
    (year) => ({ when: year < 0 ? 'близько ' + -year + ' року до н. е.' : String(year) }),
    (year) => ({
      when: Math.abs(year) + '–' + Math.abs(year + 2) + (year < 0 ? ' до н. е.' : ''),
      until: year + 2,
    }),
    (year) =>
      year < 0
        ? { until: year + 100 }
        : { when: (ROMAN[Math.ceil(year / 100) - 9] ?? 'XXI') + ' століття', until: year + 90 },
  ];
  spread(years, events).forEach((year, i) => {
    const folder = join(lessons, 'test-' + i);
    mkdirSync(folder);
    writeFileSync(join(folder, 'plate.webp'), landscape);
    save(join(folder, 'lesson.json'), {
      published: true,
      approved: { page: 'draft.html', sha256: '0'.repeat(64) },
      whats_new: news,
      year,
      era: 'pine',
      title: TITLES[i % TITLES.length] + ' · проба ' + (i + 1),
      period: 'Проба, ' + Math.abs(year) + ' рік · Дослідники, 2019 рік',
      ...times[i % 4](year),
      cover: { ...picture, width: 360, height: 240 },
      sections: [
        {
          id: 's1',
          blocks: [
            {
              type: 'map',
              drawings: [
                '<svg viewBox="0 0 9 9"><g data-stop="1"/><g data-stop="2"/><g data-stop="3"/></svg>',
              ],
              stops: towns(i)
                .slice(0, 3)
                .map((name, at) => ({
                  mark: String(at + 1),
                  name,
                  place: 'біля Старого, тепер Нове Місто',
                })),
            },
          ],
        },
      ],
    });
  });
  execFileSync(resolve('node_modules/.bin/astro'), ['build'], { cwd: root, encoding: 'utf8' });
  return root;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [lives, events] = process.argv.slice(2).map(Number);
  console.log(join(await buildEntrances({ lives, events }), 'dist'));
}
