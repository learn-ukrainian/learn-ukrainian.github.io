// @vitest-environment node
import { existsSync, readFileSync } from 'node:fs';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import { afterAll, expect, test } from 'vitest';
import LivesPage from '../../src/pages/bio/index.astro';
import * as history from '../../src/pages/hist/[...index].astro';
import data from '../../src/data/history/eras.json';
import { eras, parseEras, stageOf } from '../../src/trail-post/entrance/eras';
import { begin } from '../../src/trail-post/entrance/sections';
import {
  byLetter,
  lastYear,
  loadStories,
  nameToday,
  pick,
  placesByFrequency,
  sharedPlaces,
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
  [1990, '1990', 1990],
  [2013, '2013–2014', 2014],
  [1054, 'XI–XIII століття', 1300],
  [1914, 'XIX–XX століття', 2000],
  [-3800, 'близько 3800 року до н. е.', -3800],
  [-700, 'VII–IV століття до н. е.', -301],
  [-50, '50 рік до н. е. – II століття', 200],
  [-13000, '15 000 років тому', -13000],
  [2013, '21 листопада 2013 — 22 лютого 2014 року', 2014],
  [80, '80–90', 90],
  [-1400000, '1 400 000 років до н. е.', -1400000],
  [-80, '80–40 роки до н. е.', -40],
  [-44, '15 березня 44 року до н. е.', -44],
  [-4000, 'XL століття до н. е.', -3901],
  [-4000, 'IV–III тисячоліття до н. е.', -2001],
])(
  'the lesson of %i, «%s», lasts until %i (defect class: last_year_of_a_lesson_not_found)',
  (year, when, last) => expect(lastYear(year, when)).toBe(last),
);

test('a place is also found by its name today (defect class: place_not_found_by_its_name_today)', () => {
  expect(nameToday('на річці Ірпені, тепер Білогородка')).toEqual(['Білогородка']);
  expect(nameToday('тепер Кам’янець-Подільський')).toEqual(['Кам’янець-Подільський']);
  expect(nameToday('тепер Біла Церква на річці Росі')).toEqual(['Біла Церква']);
  expect(nameToday('на Дніпрі')).toEqual([]);
  expect(nameToday()).toEqual([]);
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

test('each section opens with a story that is there (defect class: first_story_named_wrongly)', () => {
  expect(existsSync('src/data/bio/entries/' + begin.life + '/entry.json')).toBe(true);
  expect(existsSync('src/data/history/lessons/' + begin.event + '/lesson.json')).toBe(true);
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
      expect(new Set(shown).size, era.id).toBe(Math.min(mine.length, 6));
      expect(mine).toEqual(expect.arrayContaining(shown));
      expect(links(`#${era.id} .all`)).toEqual(mine.length > 6 ? [page] : []);
      expect(new Set(beside.slice(0, 3)).size, era.id).toBe(Math.min(others.length, 3));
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
