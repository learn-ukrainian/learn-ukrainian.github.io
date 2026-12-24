// @vitest-environment node
import { existsSync, readFileSync } from 'node:fs';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import { afterAll, expect, test } from 'vitest';
import LivesPage from '../../src/pages/bio/index.astro';
import * as history from '../../src/pages/hist/[...index].astro';
import data from '../../src/data/history/eras.json';
import { eras, parseEras, stageOf } from '../../src/trail-post/entrance/eras';
import { lessonSchema } from '../../src/trail-post/history/lesson';
import { begin, counted, offered } from '../../src/trail-post/entrance/sections';
import {
  byLetter,
  loadStories,
  pick,
  placesByFrequency,
  sharedPlaces,
  yearsOf,
  type Story,
} from '../../src/trail-post/entrance/stories';

const { default: HistoryPage, getStaticPaths } = history as unknown as {
  default: typeof LivesPage;
  getStaticPaths: () => unknown[];
};
const window = new Window();
afterAll(() => window.happyDOM.abort());

const story = (over: Partial<Story>): Story => ({
  kind: 'life',
  slug: 'test',
  href: '/bio/test/',
  title: 'Test',
  years: '1900',
  from: 1900,
  to: 1950,
  stage: 'twenties',
  places: [],
  line: 'Test',
  ...over,
});

test('eras keep their order, and only an era without war or terror carries an ornament (defect class: ornament_on_mourning_page_or_shuffled_eras)', () => {
  expect(eras.filter((era) => era.quiet).map((era) => era.id)).toEqual([
    'revolution',
    'terror-and-war',
    'resistance',
    'dignity',
  ]);
  const change = (edit: (copy: Record<string, unknown>[]) => void) => {
    const copy = structuredClone(data) as Record<string, unknown>[];
    edit(copy);
    return () => parseEras(copy);
  };
  expect(change(() => {})).not.toThrow();
  expect(change((all) => (all[8].mark = 'oak'))).toThrow(/quiet or has a mark/);
  expect(change((all) => delete all[0].mark)).toThrow(/quiet or has a mark/);
  expect(change((all) => all.reverse())).toThrow(/follow each other/);
  expect(change((all) => (all[1].id = all[0].id))).toThrow(/Duplicate era/);
});

test('every era has its own drawing for day and night (defect class: missing_or_repeated_era_scene)', () => {
  const drawings = eras.flatMap((_, i) =>
    ['day', 'night'].map((time) => {
      const file = 'src/trail-post/art/scenes/ERA.' + (i + 1) + '-' + time + '.svg';
      expect(existsSync(file), file).toBe(true);
      return readFileSync(file, 'utf8');
    }),
  );
  expect(new Set(drawings).size).toBe(24);
});

test('a year leads to its era, also at a border and before our era (defect class: lesson_filed_in_wrong_era)', () => {
  const eraOf = (year: number) =>
    eras.find((era) => era.stages.some(({ id }) => id === stageOf(year)))!.id;
  expect(eraOf(-15000)).toBe('before-rus');
  expect(eraOf(1240)).toBe('kingdom');
  expect(eraOf(1933)).toBe('terror-and-war');
  expect(eraOf(2022)).toBe('dignity');
  for (const { from, id } of eras.flatMap((era) => era.stages)) {
    if (from > -10000) expect(stageOf(from), id).toBe(id);
  }
});

test.each([
  [1240, 1240, '1240'],
  [1054, 1300, '1054–1300'],
  [-3800, -3800, '3800 до н. е.'],
  [-80, -40, '80–40 до н. е.'],
  [-50, 200, '50 до н. е. – 200'],
])('the years %i to %i read %s (defect class: wrong_years_in_list)', (from, to, text) =>
  expect(yearsOf(from, to)).toBe(text),
);

test('a lesson whose time is a span names its last year (defect class: last_year_of_a_lesson_not_found)', () => {
  const lesson = JSON.parse(
    readFileSync('src/data/history/lessons/sofia-walls/lesson.json', 'utf8'),
  );
  const fits = (over: object) => lessonSchema.safeParse({ ...lesson, ...over }).success;
  expect(fits({})).toBe(true);
  for (const when of ['XI–XIII століття', 'XI ст.', '1054–1300', 'між 1054 і 1300 роками', '1300'])
    expect(fits({ when, until: undefined }), when).toBe(false);
  expect(fits({ when: '1054', until: undefined })).toBe(true);
  expect(fits({ when: '1 054 рік', until: undefined })).toBe(true);
  expect(fits({ year: -3800, when: 'близько 3800 року до н. е.', until: undefined })).toBe(true);
  expect(fits({ year: -3800, when: '3800', until: undefined })).toBe(false);
  expect(fits({ year: 1, until: 0 })).toBe(false);
  expect(fits({ year: 2013, until: 2014, when: '21 листопада 2013 — 22 лютого 2014' })).toBe(true);
  expect(fits({ year: 2012, until: 2014, when: '2013–2014' })).toBe(false);
  expect(fits({ year: 2013, until: 2014, when: '2013–2014 до н. е.' })).toBe(false);
  expect(fits({ year: 1514, until: 1515, when: '5–8 вересня 1514' })).toBe(true);
  expect(fits({ year: -80, until: -40, when: '80–40 до н. е.' })).toBe(true);
  expect(fits({ year: -80, until: -40, when: '80–40' })).toBe(false);
  expect(fits({ year: -80, until: -40, when: '80–30 до н. е.' })).toBe(false);
  expect(fits({ until: lesson.year })).toBe(false);
});

test('a few stories of a large era come from its whole length (defect class: preview_shows_only_the_first_stage)', () => {
  const era = eras.find(({ id }) => id === 'terror-and-war')!;
  const crowd = era.stages.flatMap(({ id }, s) =>
    Array.from({ length: 40 }, (_, i) =>
      story({ stage: id, slug: id + i, from: 1900 + s * 20 + (i % 20) }),
    ),
  );
  const chosen = pick(crowd, era, 6);
  expect(chosen).toHaveLength(6);
  expect(new Set(chosen.map(({ stage }) => stage)).size).toBe(Math.min(6, era.stages.length));
  expect(chosen.map(({ from }) => from)).toEqual(chosen.map(({ from }) => from).sort());
  expect(pick(crowd.slice(0, 2), era, 6)).toHaveLength(2);
});

test('names are filed as readers look for them (defect class: name_under_wrong_letter)', () => {
  const groups = byLetter([
    story({ title: 'Ярослав Мудрий', from: 978 }),
    story({ title: 'Василь Стус', from: 1938 }),
    story({ title: 'Іван Франко', from: 1856 }),
    story({ title: 'Ісмаїл Ґаспринський', from: 1851 }),
    story({ title: 'Борис Грінченко', from: 1863 }),
  ]);
  expect(groups.map(({ label }) => label)).toEqual(['Г', 'Ґ', 'С', 'Ф', 'Я']);
});

test('place buttons name only main places that several stories share (defect class: place_button_without_choice)', () => {
  expect(placesByFrequency(['Київ', 'Львів · Відень', 'Львів'])).toEqual([
    'Львів',
    'Київ',
    'Відень',
  ]);
  const stories = [['Київ', 'Львів'], ['Львів'], ['Прага']].map((places) => story({ places }));
  expect(sharedPlaces(stories, 6)).toEqual(['Львів']);
});

test('each section opens with the chosen stories in their order, and only with published ones (defect class: first_story_named_wrongly_or_unpublished)', () => {
  for (const { slug } of begin.life)
    expect(existsSync('src/data/bio/entries/' + slug + '/entry.json'), slug).toBe(true);
  for (const { slug } of begin.event)
    expect(existsSync('src/data/history/lessons/' + slug + '/lesson.json'), slug).toBe(true);
  const slugs = (published: string[]) =>
    offered(
      published.map((slug) => story({ kind: 'event', slug })),
      'event',
    ).map(({ slug }) => slug);
  expect(slugs(['other', 'sofia-walls', 'trypillia'])).toEqual(['trypillia', 'sofia-walls']);
  expect(slugs(['other', 'sofia-walls'])).toEqual(['sofia-walls']);
  expect(slugs(['other', 'another'])).toEqual(['other']);
  expect(slugs([])).toEqual([]);
});

test('the entrances link every published story once in the list and nothing else (defect class: unfinished_or_missing_story_on_entrance)', async () => {
  const container = await AstroContainer.create();
  const stories = loadStories();
  for (const [kind, Page] of [
    ['life', LivesPage],
    ['event', HistoryPage],
  ] as const) {
    window.document.documentElement.innerHTML = await container.renderToString(Page);
    const { document } = window;
    const links = (selector: string) =>
      [...document.querySelectorAll(selector)].map((a) => a.getAttribute('href')!);
    const own = stories.filter((s) => s.kind === kind).map((s) => s.href);
    expect(links('main .start')).toEqual(
      kind === 'life' ? ['/bio/danylo-romanovych/'] : ['/hist/trypillia/', '/hist/sofia-walls/'],
    );
    expect(links('.finder li a').sort()).toEqual(own.sort());
    expect(document.querySelectorAll('section.era')).toHaveLength(12);
    for (const era of eras) {
      const here = stories.filter((s) => era.stages.some(({ id }) => id === s.stage));
      const page = '/hist/era/' + era.id + '/';
      const hrefs = (own: boolean) =>
        here.filter((s) => (s.kind === kind) === own).map((s) => s.href);
      const [mine, others] = [hrefs(true), hrefs(false)];
      const shown = links(`#${era.id} .story a`);
      const beside = links(`#${era.id} .beside a`);
      expect(links(`#${era.id} h2 a`)).toEqual(here.length ? [page] : []);
      expect(shown, era.id).toHaveLength(Math.min(mine.length, 6));
      expect(new Set(shown).size, era.id).toBe(shown.length);
      expect(mine).toEqual(expect.arrayContaining(shown));
      expect(links(`#${era.id} .all`)).toEqual(mine.length > 6 ? [page] : []);
      const all = document.querySelector(`#${era.id} .all`);
      if (all) expect(all.textContent, era.id).toContain(counted(mine.length, kind));
      expect(beside, era.id).toHaveLength(Math.min(others.length, 4));
      expect(new Set(beside).size, era.id).toBe(beside.length);
      expect(others).toEqual(expect.arrayContaining(beside.slice(0, 3)));
      expect(beside.slice(3)).toEqual(others.length > 3 ? [page] : []);
    }
    const known = new Set(stories.map((s) => s.href));
    const used = new Set(
      stories.map(
        (s) =>
          '/hist/era/' + eras.find((era) => era.stages.some((x) => x.id === s.stage))!.id + '/',
      ),
    );
    for (const href of links(
      'main .story a, main .beside a, main .all, main .era h2 a, main .start',
    ))
      expect(known.has(href) || used.has(href), href).toBe(true);
  }
});

test('history has no page before its first lesson is published (defect class: empty_section_promises_stories)', () => {
  expect(getStaticPaths()).toHaveLength(loadStories().some((s) => s.kind === 'event') ? 1 : 0);
});
