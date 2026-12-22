// @vitest-environment node
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import sharp from 'sharp';
import { expect, test } from 'vitest';
import original from '../../src/data/bio/entries/olha-v1/entry.json';
import PersonPage, { getStaticPaths } from '../../src/pages/bio/[person].astro';
import { getStaticPaths as markdownPaths } from '../../src/pages/bio/[person].md';
import { GET as llms } from '../../src/pages/llms.txt';
import { catalog, imagesFor } from '../../src/trail-post/bio/catalog';
import { renderBiographyMarkdown } from '../../src/trail-post/bio/markdown';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const slug = 'olha-v1';
const story = storySchema.parse(original);
const paragraphs = story.chapters.flatMap((c) => c.paragraphs);
const prose = paragraphs.map((p) =>
  p.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''),
);

test('an unapproved life leaks into a route, a listing or llms.txt', async () => {
  expect(original.published).toBe(false);
  expect(original.person).toBe(1);
  expect(catalog().entries.some((entry) => entry.slug === slug)).toBe(false);
  expect(getStaticPaths().map((route) => route.params.person)).not.toContain(slug);
  expect(markdownPaths().map((route) => route.params.person)).not.toContain(slug);
  const index = await (await llms({} as Parameters<typeof llms>[0])).text();
  expect(index).not.toContain('/bio/' + slug);
});

test('the checked story drifts, or its Markdown loses a paragraph or a note', () => {
  validateReferences(story);
  expect(createHash('sha256').update(JSON.stringify(prose)).digest('hex')).toBe(
    'f19d6b7441e03e45a81f9fe23971ca7a30274c5de6c0aa098ca0bf87883620ab',
  );
  const md = renderBiographyMarkdown(story, slug);
  expect(md).toContain('# Ольга');
  paragraphs.forEach(({ n }, i) => {
    expect(n).toBe(i + 1);
    expect(md).toContain(prose[i] + ' [' + n + ']');
    expect(md).toContain('**' + n + '. ');
  });
  expect(md).toContain('«Переклюкала мя еси, Ольга»');
});

test('chronicle speech or a legend is presented as established fact', () => {
  for (const [i, p] of paragraphs.entries()) {
    if (prose[i].startsWith('— ')) expect(p.evidence, 'абзац ' + p.n).toContain('† Літопис');
  }
  const text = prose.join('\n');
  for (const signal of [
    'Розповідають, що до Києва припливли свати.',
    'сватання, човен, лазню й бенкет додала легенда',
    'Про те, як Київ урятувався, розповідали легенду.',
    'Це сватання — така сама легенда, як і перше.',
    'Птахів там не знайдеш, спалених старійшин теж.',
  ]) {
    expect(text).toContain(signal);
  }
  expect(story.visit.join('')).toContain('Легенда каже, що тут купалася княгиня.');
});

test('a quotation keeps an old spelling although the page says it was modernised', () => {
  const page = JSON.stringify(original);
  expect(page).toContain('осучаснено правопис і закінчення, слова авторів збережено');
  const old =
    /Київі|(?:щен|тан|чін)нє|иньш|ріжн|леґенд|льоґ|фіґур|візантий|була ся|мусіл|жадним|(?:цареви|послови|чести|Повісти|анали)(?![а-яіїєґ])/;
  expect(page.match(old)?.[0]).toBeUndefined();
});

test('HTML points readers at a missing note, or a closing story loses its open question', async () => {
  const container = await AstroContainer.create();
  const html = await container.renderToString(PersonPage as any, { props: { story } });
  const window = new Window();
  try {
    const doc = window.document;
    doc.write(html);
    expect(doc.querySelector('h1')?.textContent).toBe('Ольга');
    expect(doc.querySelectorAll('.par .fn')).toHaveLength(paragraphs.length);
    for (const { n, evidence } of paragraphs) {
      expect(doc.querySelector('#a' + n + ' .fn')?.getAttribute('href')).toBe('#e' + n);
      expect(doc.querySelector('#ev1 #e' + n + ' span')?.innerHTML).toBe(evidence);
    }
    const words = Array.from(doc.querySelectorAll('article .word'), (el) =>
      Number(el.getAttribute('data-word')),
    );
    expect(words.sort((a, b) => a - b)).toEqual([...story.glossary.keys()]);
    const stops = doc.querySelectorAll('#practice section');
    expect(stops).toHaveLength(3);
    for (const stop of stops) {
      expect(stop.querySelector('.ask')?.textContent).toMatch(/\?$/);
      expect(stop.querySelector('details.src')?.textContent).toContain('Звідки ці слова');
    }
    for (const button of doc.querySelectorAll('#practice [aria-controls], #practice [data-for]')) {
      const id = button.getAttribute('aria-controls') ?? button.getAttribute('data-for');
      expect(doc.querySelectorAll('#' + id), id!).toHaveLength(1);
    }
    for (const link of doc.querySelectorAll('main a[href^="#"]')) {
      const href = link.getAttribute('href')!;
      expect(doc.querySelectorAll(href), href).toHaveLength(1);
    }
  } finally {
    await window.happyDOM.abort();
  }
});

test('a picture loses its author, licence or double-density file', async () => {
  const files = imagesFor({ ...story, slug, published: true, person: 1 });
  const pictures = [story.opening, ...story.pictures];
  expect(files).toHaveLength(2 * pictures.length);
  const credits = [
    ['Невідомий автор, XV століття', 'суспільне надбання'],
    ['Невідомий автор, XV століття', 'суспільне надбання'],
    ['Рукопис XII століття', 'CC BY-SA 4.0'],
    ['Микола Голяка (2014)', 'CC BY-SA 4.0'],
  ];
  for (const [i, picture] of pictures.entries()) {
    expect(picture.credit).toContain('https://commons.wikimedia.org/wiki/File:');
    for (const part of credits[i]) expect(picture.credit).toContain(part);
    for (const scale of [1, 2]) {
      const file = join('src/data/bio/entries', slug, files[2 * i + scale - 1]);
      expect(await sharp(file).metadata()).toMatchObject({
        format: 'webp',
        width: picture.width * scale,
        height: picture.height * scale,
      });
    }
  }
});
