// @vitest-environment node
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import sharp from 'sharp';
import { afterAll, expect, test } from 'vitest';
import raw from '../../src/data/bio/entries/olha-v2/entry.json';
import people from '../../src/data/bio/people.json';
import series from '../../src/data/bio/series.json';
import PersonPage, { getStaticPaths } from '../../src/pages/bio/[person].astro';
import { getStaticPaths as imagePaths } from '../../src/pages/bio/[person]/[image]';
import { getStaticPaths as markdownPaths } from '../../src/pages/bio/[person].md';
import { renderBiographyMarkdown } from '../../src/trail-post/bio/markdown';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const slug = 'olha-v2';
const story = storySchema.parse(raw);
const markdown = renderBiographyMarkdown(story, slug);
const draft = readFileSync('../plans/bio-drafts/olha2-b/draft.md', 'utf8');
const passages = [...draft.matchAll(/^(.+)\[\^(\d+)\]$/gm)];
const notes = new Map([...draft.matchAll(/^\[\^(\d+)\]: (.+)$/gm)].map(([, n, s]) => [n, s]));
const window = new Window();
afterAll(() => window.happyDOM.abort());

test('unpublished Olha cannot leak through the series, page, export or image routes', () => {
  expect(raw.published).toBe(false);
  expect(people.find((p) => p.n === raw.person)?.name).toBe('Ольга');
  expect(series.order).not.toContain(raw.person);
  for (const paths of [getStaticPaths(), markdownPaths(), imagePaths()]) {
    expect(paths.map((p) => p.params.person)).not.toContain(slug);
  }
});

test('the reader and Markdown keep passage notes and independent world event citations attached', async () => {
  validateReferences(story);
  const container = await AstroContainer.create();
  const html = await container.renderToString(PersonPage, { props: { story } });
  const doc = window.document;
  doc.write(html);
  expect(passages).toHaveLength(46);
  expect(notes.size).toBe(46);
  const paragraphs = doc.querySelectorAll('article .par');
  expect(paragraphs).toHaveLength(43);
  const prompts = doc.querySelectorAll('#practice section');
  expect(prompts).toHaveLength(3);
  expect(doc.querySelector('#practice :is(input,button,select)')).toBeNull();
  const plain = markdown.replace(/\[([^\]]+)\]\(https?:[^)]+\)/g, '$1').replace(/\s+/g, ' ');
  for (const [i, [, text, n]] of passages.entries()) {
    expect(Number(n)).toBe(i + 1);
    const note = notes.get(n)!;
    if (i < 43) {
      const par = paragraphs[i];
      expect(par.querySelector('p')?.textContent).toBe(text);
      expect(par.querySelector('.fn')?.getAttribute('href')).toBe('#e' + n);
      expect(doc.querySelector('#e' + n + ' span')?.textContent).toBe(n + '. ' + note);
      expect(markdown).toContain(text + ' [' + n + ']');
    } else {
      const section = prompts[i - 43];
      const question = section.querySelector('.coda')?.textContent;
      expect(question).toMatch(/\?$/);
      expect(section.querySelector('.sheet')?.textContent + ' ' + question).toBe(text);
      expect(section.querySelector('#e' + n + ' p')?.textContent).toBe(n + '. ' + note);
      expect(plain).toContain(text);
    }
    expect(plain).toContain(note);
  }

  const events = doc.querySelectorAll('#world li');
  const exported = markdown.split('## Тим часом у світі')[1].split('\n## ')[0];
  const context = [...draft.matchAll(/^- (\*\*(\d{3})\.\*\* .+\]\((https:\/\/[^)]+)\)\.)$/gm)];
  expect(context.map(([, , year]) => year)).toEqual(['960', '962', '966']);
  expect(events).toHaveLength(context.length);
  for (const [i, [, line, , url]] of context.entries()) {
    expect(events[i].textContent).toBe(
      line.replaceAll('**', '').replace(/\[([^\]]+)\]\([^)]+\)/, '$1'),
    );
    expect(events[i].querySelector('a')?.getAttribute('href')).toBe(url);
    expect(exported).toContain(line);
  }
});

test('map stops and timeline target the story and all ten dictionary entries can be opened', () => {
  const words = new Set(
    story.chapters.flatMap((c) =>
      c.paragraphs.flatMap((p) =>
        p.text.flatMap((part) => (typeof part === 'string' ? [] : [part.word])),
      ),
    ),
  );
  expect(words).toEqual(new Set(story.glossary.map((_, i) => i)));
  expect(story.glossary.map((g) => g.word)).toEqual([
    'три́зна',
    'дружи́на',
    'дани́на',
    'обло́га',
    'трут',
    'стрі́ха',
    'пого́ст',
    'по́чет',
    'вузде́чка',
    'че́лядь',
  ]);
  for (const stop of story.stops) {
    const map = window.document.createElement('div');
    map.innerHTML = story.maps[stop.map];
    expect(map.querySelector('[data-place="' + stop.pin + '"] text')?.textContent).toBe(stop.town);
  }
  for (const event of story.years) {
    const chapter = story.chapters.find((c) => c.paragraphs.some((p) => p.n === event.paragraph));
    expect(event.link).toBe(chapter?.title + ' ↗');
  }
});

test('each illustration retains its credit, free licence and two correctly sized WebP files', async () => {
  const root = join('src/data/bio/entries', slug);
  const files = ['entry.json'];
  for (const picture of [story.opening, ...story.pictures]) {
    expect(picture.credit).toContain('commons.wikimedia.org/wiki/File:');
    expect(picture.credit).toMatch(/creativecommons\.org\/licenses\/by-sa\/[34]\.0\//);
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
