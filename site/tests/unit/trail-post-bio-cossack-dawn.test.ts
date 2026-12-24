// @vitest-environment node
import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import sharp from 'sharp';
import { afterAll, describe, expect, test } from 'vitest';
import people from '../../src/data/bio/people.json';
import series from '../../src/data/bio/series.json';
import PersonPage, { getStaticPaths } from '../../src/pages/bio/[person].astro';
import { getStaticPaths as imagePaths } from '../../src/pages/bio/[person]/[image]';
import { getStaticPaths as markdownPaths } from '../../src/pages/bio/[person].md';
import { renderBiographyMarkdown } from '../../src/trail-post/bio/markdown';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

let window = new Window();
afterAll(() => window.happyDOM.abort());

describe.each([
  ['ostafii-dashkevych', 'Остафій Дашкевич', 108],
  ['dmytro-vyshnevetskyi', 'Дмитро Вишневецький', 92],
  ['kostiantyn-vasyl-ostrozkyi', 'Костянтин-Василь Острозький', 85],
  ['kryshtof-kosynskyi', 'Криштоф Косинський', 97],
])('the life at /bio/%s/', (slug, name, length) => {
  const root = join('src/data/bio/entries', slug);
  const raw = JSON.parse(readFileSync(join(root, 'entry.json'), 'utf8'));
  const story = storySchema.parse(raw);
  const paragraphs = story.chapters.flatMap((c) => c.paragraphs);
  const draft = readFileSync(join('../plans/bio-drafts', slug, 'draft.md'), 'utf8');
  const notes = new Map([...draft.matchAll(/^\[\^(\d+)\]: (.+)$/gm)].map(([, n, s]) => [n, s]));
  // A draft writes a source link as [name](address) and ends a line of a song with a backslash.
  const linkless = (note: string) => note.replace(/\[([^\]]+)\]\(https?:[^)\s]+\)/g, '$1');
  const prose = draft.replace(/\\$/gm, '');

  test('cannot drop out of the series, page, export or image routes', () => {
    expect(raw.published).toBe(true);
    expect(people.find((p) => p.n === raw.person)?.name).toBe(name);
    expect(series.order).toContain(raw.person);
    for (const paths of [getStaticPaths(), markdownPaths(), imagePaths()]) {
      expect(paths.map((p) => p.params.person)).toContain(slug);
    }
  });

  test('cannot drift from the checked draft or lose a source note', async () => {
    validateReferences(story);
    const container = await AstroContainer.create();
    const html = await container.renderToString(PersonPage, { props: { story } });
    window.happyDOM.abort();
    window = new Window();
    const doc = window.document;
    doc.write(html);
    const markdown = renderBiographyMarkdown(story, slug);
    const shown = doc.querySelectorAll('article .par');
    expect(paragraphs).toHaveLength(length);
    expect(notes.size).toBe(length);
    expect(shown).toHaveLength(length);
    for (const [i, paragraph] of paragraphs.entries()) {
      const n = String(i + 1);
      const text = paragraph.text.map((p) => (typeof p === 'string' ? p : p.label)).join('');
      expect(String(paragraph.n)).toBe(n);
      expect(prose).toContain(text + '[^' + n + ']');
      expect(shown[i].querySelector('p')?.textContent).toBe(text.replaceAll('\n', ''));
      expect(shown[i].querySelector('.fn')?.getAttribute('href')).toBe('#e' + n);
      const note = doc.querySelector('#e' + n + ' span')?.textContent ?? '';
      expect(note).toBe(n + '. ' + linkless(notes.get(n)!));
      if (!text.includes('\n')) expect(markdown).toContain(text + ' [' + n + ']');
    }
    // A note that points to another note must not lead nowhere.
    for (const link of doc.querySelectorAll('a[href^="#e"]')) {
      expect(doc.querySelector(link.getAttribute('href')!), link.outerHTML).not.toBeNull();
    }
    const prompts = doc.querySelectorAll('#practice section');
    expect(prompts.length).toBeGreaterThan(0);
    for (const prompt of prompts) {
      const question = prompt.querySelector('.coda')?.textContent ?? '';
      expect(question).toMatch(/\?$/);
      expect(draft).toContain(question);
      expect(markdown).toContain(question);
    }
  });

  test('stops, years and dictionary words cannot lead to the wrong place in the story', () => {
    const words = paragraphs.flatMap((p) =>
      p.text.flatMap((part) => (typeof part === 'string' ? [] : [part.word])),
    );
    expect(new Set(words)).toEqual(new Set(story.glossary.map((_, i) => i)));
    for (const stop of story.stops) {
      if (stop.pin < 0) continue;
      const map = window.document.createElement('div');
      map.innerHTML = story.maps[stop.map];
      expect(map.querySelector('[data-place="' + stop.pin + '"] text')?.textContent).toBe(
        stop.town,
      );
    }
    for (const event of story.years) {
      const chapter = story.chapters.find((c) => c.paragraphs.some((p) => p.n === event.paragraph));
      expect(event.link).toBe(chapter?.title + ' ↗');
    }
  });

  test('no illustration can lose its credit, free licence or a correctly sized WebP file', async () => {
    const files = ['entry.json'];
    for (const picture of [story.opening, ...story.pictures]) {
      // One picture comes from an article of the Ostroh Academy, all others from Commons.
      expect(picture.credit).toMatch(
        /commons\.wikimedia\.org\/wiki\/File:|heritage\.oa\.edu\.ua\/assets\/files\//,
      );
      expect(picture.credit).toMatch(
        /creativecommons\.org\/(licenses\/by(-sa)?\/[234]\.[05]|publicdomain\/(mark|zero)\/1\.0)\//,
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
});
