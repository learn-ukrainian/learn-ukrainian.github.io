import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { z } from 'astro/zod';
import notices from '../data/whats-new.json';
import { CHROME_STRINGS as chrome } from '../lib/i18n/chrome';
import { isPublicTrack } from '../lib/public-tracks';
import { loadPublished } from './bio/catalog';
import { loadPublished as loadHistory } from './history/catalog';
import type { Lesson } from './lesson/lesson';
import { publication, text } from './publication';

// A public page outside the tracks that an announcement may link to.
const PAGES = ['/sophia-names/'];

// Only track entrances and these pages can be linked literally. Resolve individual lives through
// the published catalog so drafts and retired slugs cannot slip into the feed.
const notice = publication.safeExtend({
  id: z.string().regex(/^(?!bio-)[a-z][a-z0-9]*(?:-[a-z0-9]+)*$/),
  kind: z.enum(['collection', 'section', 'correction']),
  uk_title: text,
  href: z
    .string()
    .regex(/^\/[a-z0-9-]+\/$/)
    .optional(),
  person: z.int().positive().optional(),
});

type Life = ReturnType<typeof loadPublished>[number];
type News = z.infer<typeof publication> & {
  id: string;
  kind: 'a1' | 'history' | 'biography' | z.infer<typeof notice>['kind'];
  href: string;
  uk_title: string;
  era: Life['era'];
  opening?: Life['opening'];
};

type A1Lesson = Pick<Lesson, 'number' | 'title' | 'description' | 'sounds'>;
const modules = import.meta.glob<{ lesson: A1Lesson }>(
  '../data/a1/lessons/lesson-[0-9]*/lesson.ts',
  {
    eager: true,
  },
);

// Pages deploy steps 52091290794, 52099217229 (3 and 4 together), 52102089940,
// 52106899131 and 52114111445. Lesson 1 keeps the original course opening instant and Atom ID.
const launches: Record<number, string> = {
  1: '2026-12-25T02:45:00Z',
  2: '2026-12-27T10:02:01Z',
  3: '2026-12-27T11:11:28Z',
  4: '2026-12-27T11:11:28Z',
  5: '2026-12-27T11:36:35Z',
  6: '2026-12-27T12:20:09Z',
  7: '2026-12-27T13:20:30Z',
};

function firstPublication(root: string, page: string) {
  const edition = z.object({ version: z.string(), date: z.iso.date() });
  const { selected, kept } = z
    .object({
      page: z.literal(page),
      selected: edition,
      kept: z.array(edition.extend({ state: z.enum(['former', 'waiting']) })),
    })
    .parse(JSON.parse(readFileSync(join(root, page, 'index.json'), 'utf8')));
  // 0.9 is already public. A revision or a waiting candidate must never date the launch.
  const dates = [selected, ...kept.filter((row) => row.state === 'former')]
    .filter(({ version }) => version === '0.9' || version === '1.0')
    .map(({ date }) => date)
    .sort();
  if (!dates.length) throw new Error(page + ': missing first published edition');
  return dates[0] + 'T00:00:00Z';
}

function a1News(lessons: A1Lesson[], versions: string): News[] {
  if (!lessons.length || !isPublicTrack('a1')) return [];
  // The A1 entrance's examples are the course's approved Ukrainian lines. Reviews
  // have no example in the table, so use a complete line recorded for the lesson.
  const [header, ...rows] = readFileSync('../plans/a1-course/lessons.tsv', 'utf8')
    .trim()
    .split(/\r?\n/)
    .map((line) => line.split('\t'));
  const lessonColumn = header.indexOf('lesson');
  const exampleColumn = header.indexOf('example');
  const examples = new Map(rows.map((row) => [Number(row[lessonColumn]), row[exampleColumn]]));
  const sentences = new Intl.Segmenter('en', { granularity: 'sentence' });
  return lessons.map(({ number, title, description, sounds }) => {
    const id = 'lesson-' + String(z.int().positive().parse(number)).padStart(2, '0');
    const page = 'a1/' + id;
    const uk =
      examples.get(number) || Object.values(sounds).find(({ text }) => /[.!?]$/.test(text))?.text;
    return {
      ...publication.parse({
        published: launches[number] ?? firstPublication(versions, page),
        en_title: chrome.en['label.lesson'] + ' ' + number + ' · ' + text.parse(title),
        en: sentences.segment(description).containing(0)?.segment,
        uk,
      }),
      id: number === 1 ? 'course-a1-open' : 'a1-' + id,
      href: '/' + page + '/',
      kind: 'a1',
      era: 'pine',
      uk_title: chrome.uk['label.lesson'] + ' ' + number,
    };
  });
}

export function loadNews(
  stories = loadPublished(),
  extras: unknown = notices,
  {
    a1,
    history,
    versions = 'page-versions',
  }: {
    a1: A1Lesson[];
    history: ReturnType<typeof loadHistory>;
    versions?: string;
  } = { a1: Object.values(modules).map(({ lesson }) => lesson), history: loadHistory() },
): News[] {
  const people = new Map(stories.map((story) => [story.person, '/bio/' + story.slug + '/']));
  const news: News[] = stories.map((story) => ({
    ...story.whats_new,
    id: 'bio-' + story.person,
    kind: 'biography',
    href: people.get(story.person)!,
    uk_title: story.title,
    opening: story.opening,
    // Keep the Stus announcement quiet without changing the reader's period colour.
    era: story.person === 165 ? 'quiet' : story.era,
  }));

  news.push(...a1News(a1, versions));
  if (isPublicTrack('hist')) {
    for (const { slug, href, title, era, whats_new } of history) {
      news.push({ ...whats_new!, id: 'hist-' + slug, kind: 'history', href, uk_title: title, era });
    }
  }

  for (const { person, href, ...item } of z.array(notice).parse(extras)) {
    if (person !== undefined) {
      const target = people.get(person);
      if (item.kind !== 'correction' || href || !target) {
        throw new Error(item.id + ': expected a correction to one published person');
      }
      news.push({ ...item, href: target, era: 'quiet' });
    } else {
      if (
        !href ||
        href === '/a1-v1/' ||
        !(PAGES.includes(href) || isPublicTrack(href.slice(1, -1))) ||
        (href === '/bio/' && item.kind === 'section')
      ) {
        throw new Error(item.id + ': expected a public track entrance or page');
      }
      news.push({ ...item, href, era: item.kind === 'correction' ? 'quiet' : 'pine' });
    }
  }

  const ids = new Set<string>();
  for (const { id } of news) {
    if (ids.has(id)) throw new Error('Duplicate announcement: ' + id);
    ids.add(id);
  }
  const lives = news.filter((item) => item.kind === 'biography');
  if (lives.length !== people.size || [...people.keys()].some((n) => !ids.has('bio-' + n))) {
    throw new Error('Expected exactly one announcement per published biography');
  }
  return news.sort(
    (a, b) =>
      Date.parse(b.published) - Date.parse(a.published) ||
      Number(b.kind === 'collection') - Number(a.kind === 'collection') ||
      (a.kind === 'a1' && b.kind === 'a1'
        ? b.id.localeCompare(a.id, 'en', { numeric: true })
        : a.id.localeCompare(b.id, 'en')),
  );
}
