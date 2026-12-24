// @vitest-environment node
import { existsSync, readFileSync } from 'node:fs';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import { afterAll, expect, test } from 'vitest';
import Entrance from '../../src/pages/bio/index.astro';
import data from '../../src/data/history/eras.json';
import { eraHref, eras, parseEras } from '../../src/trail-post/entrance/eras';
import {
  byLetter,
  counted,
  hasStories,
  loadStories,
  ofEra,
  pick,
  placesByFrequency,
  sharedPlaces,
  type Story,
} from '../../src/trail-post/entrance/stories';

const window = new Window();
afterAll(() => window.happyDOM.abort());

const story = (over: Partial<Story>): Story => ({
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

test('the entrance links every published life once in the list and nothing else (defect class: unfinished_or_missing_story_on_entrance)', async () => {
  const stories = loadStories();
  const html = await (await AstroContainer.create()).renderToString(Entrance);
  window.document.documentElement.innerHTML = html;
  const { document } = window;
  const links = (selector: string) =>
    [...document.querySelectorAll(selector)].map((a) => a.getAttribute('href')!);
  const lives = stories.map(({ href }) => href);
  expect(links('.finder li a').sort()).toEqual(lives.toSorted());
  expect(document.querySelectorAll('section.era')).toHaveLength(12);
  const known = new Set([...lives, ...hasStories(stories).map(eraHref)]);
  const used = links('main .story a, main .all, main .era h2 a, main .start');
  expect(used.filter((href) => !known.has(href))).toEqual([]);
  // An era shows all its lives, or six of them and a link that counts them all.
  for (const era of eras) {
    const mine = ofEra(stories, era).map(({ href }) => href);
    const shown = links('#' + era.id + ' .story a');
    expect(new Set(shown).size, era.id).toBe(Math.min(6, mine.length));
    expect(
      shown.filter((href) => !mine.includes(href)),
      era.id,
    ).toEqual([]);
    expect(links('#' + era.id + ' h2 a'), era.id).toEqual(mine.length ? [eraHref(era)] : []);
    const all = [...document.querySelectorAll('#' + era.id + ' .all')];
    expect(
      all.map((a) => [a.getAttribute('href'), a.textContent!.includes(counted(mine.length))]),
      era.id,
    ).toEqual(mine.length > 6 ? [[eraHref(era), true]] : []);
  }
});
