// @vitest-environment node
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import type { AstroComponentFactory } from 'astro/runtime/server/index.js';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import Way from '../../src/trail-post/a1/Way.astro';
import { numbersOf, openLine, openState, readCourse } from '../../src/trail-post/a1/course';
import { initReturn, LAST_LESSON_KEY } from '../../src/trail-post/a1/last-lesson';
import { ABLE } from '../../src/trail-post/a1/words';
import TrailPostShell from '../../src/trail-post/shell/TrailPostShell.astro';

const plans = resolve(__dirname, '../../../plans/a1-course');
const tsv = readFileSync(resolve(plans, 'lessons.tsv'), 'utf8');
const outline = readFileSync(resolve(plans, 'outline.md'), 'utf8');
const course = (...open: number[]) => readCourse(tsv, outline, open);
const Page = Way as AstroComponentFactory;
const Shell = TrailPostShell as AstroComponentFactory;

let window: Window;
beforeEach(() => {
  window = new Window({ url: 'https://example.org/' });
  vi.stubGlobal('window', window);
});
afterEach(async () => {
  vi.unstubAllGlobals();
  await window.happyDOM.abort();
});

async function show(...open: number[]) {
  const container = await AstroContainer.create();
  const html = await container.renderToString(Page, {
    props: { units: course(...open) },
  });
  window.document.write(html);
  return window.document as unknown as Document;
}
const visible = (document: Document, selector: string) =>
  [...document.querySelectorAll<HTMLElement>(selector)].filter(
    (element) => !element.closest('[hidden]'),
  );
const words = (element?: { textContent: string | null }) =>
  element?.textContent?.replace(/\s+/g, ' ').trim();

test('every row of the table is in its unit, and a unit without a goal stops the build (defect class: course_and_outline_drift)', () => {
  const rows = tsv
    .trim()
    .split('\n')
    .slice(1)
    .map((line) => line.split('\t'));
  expect(
    course().flatMap((unit) => unit.lessons.map((lesson) => `${lesson.number} ${unit.number}`)),
  ).toEqual(rows.map(([lesson, unit]) => `${lesson} ${unit}`));
  for (const { goal } of course()) expect(goal).toMatch(/^[A-Z][^.]+\.$/);
  expect(() => readCourse(tsv, outline.replace('## Unit 4.', '## Part 4.'), [])).toThrow(
    /no goal for unit 4/,
  );
});

test('a lesson opens by its file alone (defect class: open_lesson_without_page_or_closed_lesson_with_link)', () => {
  const files = [
    '../../data/a1/lessons/lesson-10/lesson.ts',
    '../../data/a1/lessons/lesson-02/lesson.ts',
  ];
  expect(numbersOf([...files, '../../data/a1/lessons/drafts/lesson.ts'])).toEqual([2, 10]);
  const open = course(2, 10)
    .flatMap((unit) => unit.lessons)
    .filter((lesson) => lesson.href);
  expect(open.map((lesson) => lesson.href)).toEqual([
    '/a1/lesson-02/',
    '/a1/lesson-10/',
  ]);
});

test('the page says exactly which lessons are open (defect class: false_promise_of_open_lessons)', () => {
  expect(openLine(course())).toMatch(/first lesson will open soon/);
  expect(openLine(course(1))).toMatch(/^Lesson 1 is open\./);
  expect(openLine(course(1, 2, 3))).toMatch(/^Lessons 1 to 3 are open\./);
  expect(openLine(course(1, 2, 5))).toMatch(/^3 lessons are open\./);
});

test('each thing one can do shows a sentence of its lesson (defect class: empty_or_untaught_example)', () => {
  const lessons = new Map(
    course()
      .flatMap((unit) => unit.lessons)
      .map((lesson) => [lesson.number, lesson]),
  );
  for (const { lesson, can } of ABLE)
    expect(lessons.get(lesson)?.example, can).toMatch(/[а-яіїєґ]/i);
});

test('a unit counts its open lessons (defect class: whole_unit_promised_for_one_lesson)', () => {
  const [first, second] = course(...Array.from({ length: 9 }, (_, index) => index + 1), 10);
  expect([openState(first), openState(second)]).toEqual(['open', '1 of 8 open']);
  expect(openState(course()[0])).toBe('not open yet');
});

test('each unit shows how much of it is open (defect class: whole_unit_promised_for_one_lesson)', async () => {
  const document = await show(1);
  expect(words(document.querySelector('#unit-1 .years em')!)).toBe('1 of 9 open');
  expect(words(document.querySelector('#unit-2 small')!)).toBe('Unit 2: 8 lessons, not open yet');
});

test('only a unit without an open lesson is folded, and it still says what it is (defect class: open_lesson_hidden_in_fold)', async () => {
  const document = await show(1, 12);
  const folded = [...document.querySelectorAll('details.coming')];
  expect(folded.map((unit) => unit.id)).toEqual(
    course(1, 12)
      .filter((unit) => openState(unit) === 'not open yet')
      .map((unit) => `unit-${unit.number}`),
  );
  expect(document.querySelector('details.coming a[data-lesson]')).toBeNull();
  for (const [index, unit] of folded.entries())
    expect(words(unit.querySelector('summary')!)).toContain(course()[index + 2].goal);
});

test('every unit has its own drawing, and the page names the object behind it (defect class: drawing_without_credit)', async () => {
  const document = await show(1);
  const scenes = course().map((unit) => unit.scene);
  expect(new Set(scenes).size).toBe(scenes.length);
  const credits = [...document.querySelectorAll<HTMLAnchorElement>('.credits li')].map(words);
  for (const { number } of course())
    expect(credits.filter((line) => line?.startsWith(`Unit ${number}:`))).not.toEqual([]);
});

test('links lead only to open lessons, public /a1/ is indexable, and /a1-v1/ stays reachable (defect class: dead_link_or_hidden_public_entrance)', async () => {
  const container = await AstroContainer.create();
  const publicHtml = await container.renderToString(Page, {
    props: { units: course(1, 2) },
    request: new Request('https://example.org/a1/'),
  });
  window.document.write(publicHtml);
  const document = window.document as unknown as Document;
  const links = [
    ...document.querySelectorAll<HTMLAnchorElement>('main a[href^="/a1/lesson-"]'),
  ];
  expect(new Set(links.map((link) => link.getAttribute('href')))).toEqual(
    new Set(['/a1/lesson-01/', '/a1/lesson-02/']),
  );
  expect(document.querySelectorAll('.lessons li')).toHaveLength(
    course().flatMap((unit) => unit.lessons).length,
  );
  expect(document.querySelector('meta[name=robots]')).toBeNull();
  expect(document.querySelector('main a[href="/a1-v1/"]')).not.toBeNull();
  expect(document.documentElement.lang).toBe('en');

  const previewHtml = await container.renderToString(Page, {
    props: { units: course(1) },
    request: new Request('https://example.org/preview/a1-entrance-way/'),
  });
  expect(previewHtml).toContain('<meta name="robots" content="noindex, nofollow">');
});

test('before the first lesson exists there is no start link (defect class: start_leads_nowhere)', async () => {
  const document = await show();
  expect(document.querySelector('a.start')).toBeNull();
  expect(() => initReturn(document)).not.toThrow();
});

test('a returning learner gets the last lesson and can forget it (defect class: lost_or_wrong_place)', async () => {
  window.localStorage.setItem(LAST_LESSON_KEY, '2');
  const document = await show(1, 2);
  initReturn(document);
  const [start, ...more] = visible(document, 'a.start');
  expect(more).toEqual([]);
  expect(start.getAttribute('href')).toContain('/a1/lesson-02/');
  expect(words(start)).toContain('Lesson 2. This is…');

  visible(document, '[data-forget]')[0].click();
  expect(window.localStorage.getItem(LAST_LESSON_KEY)).toBeNull();
  expect(words(visible(document, 'a.start')[0])).toContain('Lesson 1. Hello!');
});

test('Back from a lesson shows that lesson (defect class: stale_place_after_back)', async () => {
  const document = await show(1, 2);
  initReturn(document);
  visible(document, '.lessons a[data-lesson="2"]')[0].click();
  // The browser restores the page as it was left and fires only this event.
  window.dispatchEvent(new window.Event('pageshow'));
  expect(words(visible(document, 'a.start')[0])).toContain('Lesson 2. This is…');

  visible(document, '[data-first]')[0].click();
  window.dispatchEvent(new window.Event('pageshow'));
  expect(words(visible(document, 'a.start')[0])).toContain('Lesson 1. Hello!');
});

test('a later lesson that opens first can be found again (defect class: way_back_needs_lesson_1)', async () => {
  window.localStorage.setItem(LAST_LESSON_KEY, '2');
  const document = await show(2);
  initReturn(document);
  expect(words(visible(document, 'a.start')[0])).toContain('Lesson 2. This is…');
  expect(document.querySelector('[data-first]')).toBeNull();
});

test.each(['3', '1e1'])(
  'a saved %s that is not an open lesson greets as new (defect class: link_to_closed_lesson)',
  async (saved) => {
    window.localStorage.setItem(LAST_LESSON_KEY, saved);
    const document = await show(1, 2, 10);
    initReturn(document);
    expect(words(visible(document, 'a.start')[0])).toContain('Begin here');
  },
);

test('blocked storage neither stops the page nor the click (defect class: storage_error_breaks_page)', async () => {
  const document = await show(1);
  Object.defineProperty(window, 'localStorage', {
    get() {
      throw new Error('blocked');
    },
  });
  expect(() => initReturn(document)).not.toThrow();
  expect(() => visible(document, 'a[data-lesson]')[0].click()).not.toThrow();
});

test('the frame stays Ukrainian unless a page asks for English (defect class: language_of_lives_and_history_changed)', async () => {
  const container = await AstroContainer.create();
  const props = { title: 'Test', section: { href: '/bio/', name: 'Test' } };
  const uk = await container.renderToString(Shell, { props });
  expect(uk).toMatch(/<html lang="uk"[\s\S]*<nav aria-label="Меню">/);
  const en = await container.renderToString(Shell, { props: { ...props, lang: 'en' } });
  expect(en).toMatch(/<html lang="en"[\s\S]*<nav aria-label="Menu">/);
  window.document.write(en);
  for (const script of window.document.querySelectorAll('script')) script.remove();
  expect(window.document.documentElement.outerHTML).not.toMatch(/[а-яіїєґ]/i);
});
