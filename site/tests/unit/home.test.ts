// @vitest-environment node
import { afterAll, afterEach, expect, test, vi } from 'vitest';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import { PUBLIC_TRACK_IDS } from '../../src/lib/public-tracks';
import * as course from '../../src/trail-post/a1/course';
import * as lives from '../../src/trail-post/bio/catalog';
import * as events from '../../src/trail-post/history/catalog';
import { newest, yearsInEnglish } from '../../src/trail-post/home/data';

const COURSE = '../../src/trail-post/a1/course';
const LIVES = '../../src/trail-post/bio/catalog';
const EVENTS = '../../src/trail-post/history/catalog';
const windows: Window[] = [];

async function render() {
  vi.resetModules();
  const { default: Home } = await import('../../src/pages/index.astro');
  const window = new Window();
  windows.push(window);
  window.document.write(await (await AstroContainer.create()).renderToString(Home as any));
  return window.document;
}
type Page = Awaited<ReturnType<typeof render>>;
const hrefs = (page: Page, selector: string) =>
  [...page.querySelectorAll(selector)].map((link) => link.getAttribute('href'));

afterEach(() => {
  for (const path of [COURSE, LIVES, EVENTS]) vi.doUnmock(path);
});
afterAll(async () => {
  await Promise.all(windows.map((window) => window.happyDOM.abort()));
});

test('a newly opened lesson takes the first window and the oldest one leaves (defect class: home_names_lessons_by_hand)', async () => {
  const open = course.units.flatMap(({ lessons }) => lessons).filter(({ href }) => href);
  const last = open.at(-1)!;
  expect(hrefs(await render(), '.windows a')).toEqual(open.slice(-3).reverse().map(({ href }) => href));

  // The day before the last lesson opened.
  const units = course.units.map((unit) => ({
    ...unit,
    lessons: unit.lessons.map((lesson) => (lesson === last ? { ...lesson, href: undefined } : lesson)),
  }));
  vi.doMock(COURSE, () => ({ ...course, units }));
  const before = await render();
  expect(hrefs(before, '.windows a')).toEqual(open.slice(-4, -1).reverse().map(({ href }) => href));
  expect(hrefs(before, 'a')).not.toContain(last.href);
});

test('a newly published life and event appear on the line of time and are counted (defect class: home_misses_new_story_or_grows_with_the_list)', async () => {
  const later = '2099-01-01T00:00:00Z';
  const { entries, lives: placed } = lives.catalog();
  const lessons = events.loadPublished();
  const age = (story: (typeof entries)[number]) => ({
    ...story,
    whats_new: { ...story.whats_new, published: '2000-01-01T00:00:00Z' },
  });
  const [life, ...otherLives] = entries.map(age);
  const [event, ...otherEvents] = lessons;
  const publish = (stories: typeof entries, history: typeof lessons) => {
    vi.doMock(LIVES, () => ({
      ...lives,
      loadPublished: () => stories,
      catalog: () => ({
        entries: stories,
        lives: placed.flatMap((row) => {
          const entry = stories.find(({ person }) => person === row.entry.person);
          return entry ? [{ ...row, entry }] : [];
        }),
      }),
    }));
    vi.doMock(EVENTS, () => ({ ...events, loadPublished: () => history }));
  };

  publish(otherLives, otherEvents);
  const before = await render();
  expect(hrefs(before, 'a')).not.toContain(`/bio/${life.slug}/`);
  expect(hrefs(before, 'a')).not.toContain(event.href);

  // Last in their lists, so that only the day of publication can bring them forward.
  publish(
    [...otherLives, { ...life, whats_new: { ...life.whats_new, published: later } }],
    [...otherEvents, { ...event, whats_new: { ...event.whats_new!, published: later } }],
  );
  const after = await render();
  const line = hrefs(after, '.line a');
  expect(line).toContain(`/bio/${life.slug}/`);
  expect(line).toContain(event.href);
  expect(line).toHaveLength(hrefs(before, '.line a').length);
  expect(after.querySelector('.doors a.all[href="/bio/"]')!.textContent).toContain(`${entries.length} `);
  expect(after.querySelector('.doors a.all[href="/hist/"]')!.textContent).toContain(`${lessons.length} `);
  // The news does not repeat a life that the line shows.
  expect(hrefs(after, '.fresh a').filter((href) => line.includes(href))).toEqual([]);
});

test('the page keeps the search engine tag and a way to every public track (defect class: home_redesign_drops_verification_or_link)', async () => {
  const page = await render();
  expect(page.querySelector('head meta[name="google-site-verification"]')?.getAttribute('content')).toBe(
    '6k4x4JikPHSL3eiMTEwmg3ZB6lOTKvwTYMdACIenZpU',
  );
  const all = hrefs(page, 'main a, header a');
  for (const id of PUBLIC_TRACK_IDS) expect(all).toContain(`/${id}/`);
  for (const href of ['/practice/', '/lexicon/', '/search/', '/whats-new/', '/words-of-the-day/'])
    expect(all).toContain(href);
});

test('of two stories that came out together the later in history is newer (defect class: order_of_ties_depends_on_file_names)', () => {
  const at = (from: number, published: string) => ({ kind: 'event' as const, from, published });
  const old = at(2014, '2026-01-01T00:00:00Z');
  const early = at(988, '2026-02-01T00:00:00Z');
  const late = at(1775, '2026-02-01T00:00:00+00:00');
  expect(newest([old, early, late], 'event', 2)).toEqual([late, early]);
  expect(newest([old, early, late], 'life')).toEqual([]);
});

test.each([
  ['1851 або 1855–1920', 1851, 1920, '1851 or 1855–1920'],
  ['близько 3800 року до н. е.', -3800, -3800, 'about 3800 BC'],
  ['нар. 1930', 1930, 2026, 'born 1930'],
  ['XI–XIII століття', 1054, 1300, '1054–1300'],
])('the English page shows «%s» without Ukrainian words (defect class: mixed_language_dates)', (years, from, to, en) => {
  expect(yearsInEnglish({ years, from, to })).toBe(en);
});
