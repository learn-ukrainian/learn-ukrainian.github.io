// @vitest-environment node
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import sharp from 'sharp';
import { expect, test } from 'vitest';
import original from '../../src/data/bio/entries/olha-team2/entry.json';
import PersonPage, { getStaticPaths } from '../../src/pages/bio/[person].astro';
import { getStaticPaths as markdownPaths } from '../../src/pages/bio/[person].md';
import { GET as llms } from '../../src/pages/llms.txt';
import { catalog, imagesFor } from '../../src/trail-post/bio/catalog';
import { renderBiographyMarkdown } from '../../src/trail-post/bio/markdown';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const slug = 'olha-team2';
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
    'dbf4c524512177dc18717a2e8ed3bded509c69944f9f915958b56d997f83ede4',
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
    'сватання, човен, лазню й бенкет додала легенда',
    'Про те, як Київ урятувався, розповідали легенду.',
    'Це сватання — така сама легенда, як і перше.',
    'Далі літопис розповідає легенду про птахів.',
  ]) {
    expect(text).toContain(signal);
  }
  expect(story.visit.join('')).toContain('Легенда каже, що тут купалася княгиня.');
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
    expect(doc.querySelectorAll('#practice button, #practice .answer')).toHaveLength(0);
    const md = renderBiographyMarkdown(story, slug);
    for (const question of doc.querySelectorAll('#practice .ask')) {
      expect(md).toContain(question.textContent);
    }
    for (const author of ['Claude Opus 5.6', 'GPT-6.3 Astra']) {
      expect(doc.querySelector('#credit')?.textContent).toContain(author);
      expect(md).toContain(author);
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
    ['Monument_to_Olga_of_Kyiv.jpg', 'Xsandriel (2025)', 'CC BY-SA 4.0'],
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

test('the quotation on the last card disagrees with the chronicle in the story', () => {
  expect(prose[64]).toBe('— ' + story.sentence.join(''));
  expect(prose[60]).toBe('— Перехитрила ти мене єси, Ольго.');
  expect(prose[78]).toContain('дбаєш [про неї]');
});

test('readers lose help with archaic dialogue or see disputed map dates as certain', () => {
  for (const [n, label, headword] of [
    [61, 'єси', 'єси́'],
    [83, 'Погребши', 'погребти́'],
  ] as const) {
    const link = paragraphs[n - 1].text.find(
      (part) => typeof part !== 'string' && part.label === label,
    );
    if (!link || typeof link === 'string') throw new Error('Missing glossary link for ' + label);
    expect(story.glossary[link.word].word).toBe(headword);
  }
  for (const n of [1, 14, 17, 21, 30, 34]) {
    expect(story.stops.find((stop) => stop.paragraph === n)?.date).toMatch(/^За літописом, /);
  }
});
