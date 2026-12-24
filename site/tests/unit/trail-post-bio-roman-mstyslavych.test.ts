// @vitest-environment node
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import sharp from 'sharp';
import { afterAll, expect, test } from 'vitest';
import raw from '../../src/data/bio/entries/roman-mstyslavych/entry.json';
import people from '../../src/data/bio/people.json';
import series from '../../src/data/bio/series.json';
import PersonPage, { getStaticPaths } from '../../src/pages/bio/[person].astro';
import { getStaticPaths as imagePaths } from '../../src/pages/bio/[person]/[image]';
import { getStaticPaths as markdownPaths } from '../../src/pages/bio/[person].md';
import { renderBiographyMarkdown } from '../../src/trail-post/bio/markdown';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const slug = 'roman-mstyslavych';
const story = storySchema.parse(raw);
const markdown = renderBiographyMarkdown(story, slug);
const draft = readFileSync('../plans/bio-drafts/roman-mstyslavych/draft.md', 'utf8');
const passages = [...draft.matchAll(/^(.+)\[\^(\d+)\]$/gm)];
const notes = new Map([...draft.matchAll(/^\[\^(\d+)\]: (.+)$/gm)].map(([, n, s]) => [n, s]));
const paragraphs = story.chapters.flatMap((c) => c.paragraphs);
const window = new Window();
afterAll(() => window.happyDOM.abort());

test('unpublished Roman Mstyslavych cannot leak through the series, page, export or image routes', () => {
  expect(raw.published).toBe(false);
  expect(people.find((p) => p.n === raw.person)?.name).toContain('Роман Мстиславич');
  expect(series.order).not.toContain(raw.person);
  for (const paths of [getStaticPaths(), markdownPaths(), imagePaths()]) {
    expect(paths.map((p) => p.params.person)).not.toContain(slug);
  }
});

test('the page and Markdown keep the checked draft and pair every paragraph with its own note', async () => {
  validateReferences(story);
  // A source code left unexpanded, or a Latin letter posing as a Ukrainian word, reaches the reader.
  for (const text of [JSON.stringify({ ...raw, maps: [] }).replace(/<[^>]*>/g, ''), draft]) {
    expect(text).not.toMatch(/\{[A-Z]+\d*:\d+\}/);
    expect(text).not.toMatch(/[а-яіїєґ][,;]? [aceiopxy] [а-яіїєґ]/);
  }
  const container = await AstroContainer.create();
  const html = await container.renderToString(PersonPage, { props: { story } });
  const doc = window.document;
  doc.write(html);
  const shown = doc.querySelectorAll('article .par');
  expect(passages).toHaveLength(paragraphs.length);
  expect(notes.size).toBe(paragraphs.length);
  expect(shown).toHaveLength(paragraphs.length);
  for (const [i, [, text, n]] of passages.entries()) {
    expect(Number(n)).toBe(i + 1);
    expect(shown[i].querySelector('p')?.textContent).toBe(text);
    expect(shown[i].querySelector('.fn')?.getAttribute('href')).toBe('#e' + n);
    expect(doc.querySelector('#e' + n + ' span')?.textContent).toBe(n + '. ' + notes.get(n));
    expect(markdown).toContain(text + ' [' + n + ']');
  }
  const prompts = doc.querySelectorAll('#practice section');
  expect(prompts).toHaveLength(4);
  for (const prompt of prompts) {
    const question = prompt.querySelector('.coda')?.textContent ?? '';
    expect(question).toMatch(/\?$/);
    expect(draft).toContain(question);
    expect(markdown).toContain(question);
    // Every quotation a reader compares is listed with its source.
    const sources = [...prompt.querySelectorAll('.src q')].map((q) => q.textContent);
    for (const card of prompt.querySelectorAll('.say')) {
      expect(sources).toContain(card.textContent?.replace(/^«|»$/g, ''));
    }
  }
});

test('stops, years, cross-references and dictionary words lead to the right place in the story', () => {
  const words = paragraphs.flatMap((p) =>
    p.text.flatMap((part) => (typeof part === 'string' ? [] : [part.word])),
  );
  expect(new Set(words)).toEqual(new Set(story.glossary.map((_, i) => i)));
  for (const stop of story.stops) {
    if (stop.pin < 0) continue;
    const map = window.document.createElement('div');
    map.innerHTML = story.maps[stop.map];
    expect(map.querySelector('[data-place="' + stop.pin + '"] text')?.textContent).toBe(stop.town);
  }
  for (const event of story.years) {
    const chapter = story.chapters.find((c) => c.paragraphs.some((p) => p.n === event.paragraph));
    expect(event.link).toBe(chapter?.title + ' ↗');
  }
});

test('each illustration keeps its credit, free licence and two correctly sized WebP files', async () => {
  const root = join('src/data/bio/entries', slug);
  const files = ['entry.json'];
  for (const picture of [story.opening, ...story.pictures]) {
    expect(picture.credit).toContain('commons.wikimedia.org/wiki/File:');
    expect(picture.credit).toMatch(
      /creativecommons\.org\/(licenses\/(by-sa\/[34]\.0|by\/[34]\.0)|publicdomain\/mark\/1\.0)\//,
    );
    for (const scale of [1, 2]) {
      const file = picture.file + (scale === 2 ? '@2x' : '') + '.webp';
      files.push(file);
      expect(await sharp(join(root, file)).metadata()).toMatchObject({
        format: 'webp',
        width: scale * picture.width,
        height: scale * picture.height,
      });
    }
  }
  expect(readdirSync(root).sort()).toEqual(files.sort());
});
