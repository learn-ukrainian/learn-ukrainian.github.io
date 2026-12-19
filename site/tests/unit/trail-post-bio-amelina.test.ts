// @vitest-environment node
import { createHash } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import sharp from 'sharp';
import { expect, test } from 'vitest';
import original from '../../src/data/bio/entries/viktoriia-amelina/entry.json';
import people from '../../src/data/bio/people.json';
import series from '../../src/data/bio/series.json';
import PersonPage, { getStaticPaths } from '../../src/pages/bio/[person].astro';
import { getStaticPaths as markdownPaths } from '../../src/pages/bio/[person].md';
import { getStaticPaths as imagePaths } from '../../src/pages/bio/[person]/[image]';
import { GET as getLlms } from '../../src/pages/llms.txt';
import { catalog, imagesFor } from '../../src/trail-post/bio/catalog';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const slug = 'viktoriia-amelina';
const story = storySchema.parse(original);
const paragraphs = story.chapters.flatMap((chapter) => chapter.paragraphs);
const digest = (value: unknown) => createHash('sha256').update(JSON.stringify(value)).digest('hex');

test('Amelina keeps person 192 and its reading order without leaking draft text, routes or images', async () => {
  expect(original.published).toBe(false);
  expect(original.person).toBe(192);
  expect(people).toContainEqual({ n: 192, name: 'Вікторія Амеліна' });
  expect(story.title).toBe('Вікторія Амеліна');
  const reserved = [10, 41, 55, 76, 121, 165, 192];
  expect(series.order.filter((id) => reserved.includes(id))).toEqual(reserved);
  expect(catalog().entries.some((entry) => entry.person === 192 || entry.slug === slug)).toBe(
    false,
  );
  for (const paths of [getStaticPaths(), markdownPaths(), imagePaths()]) {
    expect(paths.map((path) => path.params.person)).not.toContain(slug);
  }
  const index = await getLlms({} as Parameters<typeof getLlms>[0]);
  expect(await index.text()).not.toContain(slug);
  // CI supplies dist. Route assertions also run in a clean source checkout.
  if (existsSync('dist')) {
    expect(readFileSync('dist/llms.txt', 'utf8')).not.toContain(slug);
    expect(existsSync(`dist/bio/${slug}.md`)).toBe(false);
    expect(existsSync(`dist/bio/${slug}`)).toBe(false);
  }
});

test('Amelina chapter boundaries, verse, prose and quoted evidence cannot drift from the approved text', () => {
  validateReferences(story);
  expect(story.era).toBe('ochre');
  expect(story.chapters.map((chapter) => chapter.paragraphs.length)).toEqual([
    9, 20, 22, 30, 20, 15,
  ]);
  expect(paragraphs).toHaveLength(116);
  expect(paragraphs.filter((p) => p.verse).map((p) => p.n)).toEqual([57]);
  // JSON array of the approved paragraphs, retaining line breaks in the four-line poem.
  const prose = paragraphs.map((p) =>
    p.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''),
  );
  expect(digest(prose)).toBe('67503c1d0c5e8a659979b2881e087f1270770007152ea496f6b47c9c78c31195');
  expect(digest(paragraphs.map((p) => p.evidence))).toBe(
    'c55ce390dd4aaa344afad758ad6a36688b548262dee32d88623bc8b3d38b9a4c',
  );
  expect(prose[20]).toContain('Його батьки були полонізованими євреями.');
  expect(paragraphs[20].evidence).toContain('«були полонізованими євреями»');
  expect(story.glossary).toHaveLength(17);
  expect(digest(story.glossary)).toBe(
    '97bd307216ef662d6b410d6699d434d87485b8ee9cbb3d4dd5af621f277de208',
  );
  expect(story.stops).toHaveLength(43);
  expect(digest(story.stops)).toBe(
    'c6fa571a7c2ef13e773f378e8963eaffa388f474f07c06015b336a0c65b6f3cf',
  );
});

test('Amelina map stops, footnotes, word cards and exercises resolve to the right reader targets', async () => {
  const container = await AstroContainer.create();
  const html = await container.renderToString(PersonPage, { props: { story } });
  const window = new Window();
  try {
    const doc = window.document;
    doc.write(html);
    expect(doc.querySelectorAll('.geo')).toHaveLength(5);
    expect(doc.querySelectorAll('[data-place] title')).toHaveLength(14);
    expect(doc.querySelector('[data-place="10"] title')?.textContent).toBe(
      'Донецьк · Олена Стяжкіна',
    );
    expect(doc.querySelector('#geog')?.textContent).toContain('Олена Стяжкіна');
    for (const stop of story.stops) {
      // Negative pins show a region without suggesting an exact location.
      if (stop.pin >= 0) expect(story.maps[stop.map]).toContain(`data-place="${stop.pin}"`);
    }
    expect(doc.querySelectorAll('.par .fn')).toHaveLength(116);
    expect(doc.querySelectorAll('#ev1 .inside > p')).toHaveLength(116);
    expect(doc.querySelectorAll('#ev0 li')).toHaveLength(19);
    expect(doc.querySelectorAll('#ev0 li a[href^="https://"]')).toHaveLength(19);
    for (const note of doc.querySelectorAll('#ev1 .inside > p, #ev2 li, #open li')) {
      expect(note.textContent).not.toMatch(/(?:[А-ЯІЇЄҐ], |у рядку )\d{2,}/u);
      for (const link of note.querySelectorAll('a[href^="#ref"]')) {
        const target = doc.querySelector(link.getAttribute('href')!);
        expect(target?.querySelector('strong')?.textContent).toBe(link.textContent);
      }
    }
    for (const n of [85, 86, 87]) {
      const citation = doc.getElementById('e' + n)!;
      expect(citation.textContent).toContain('Перестрибуючи з потягу на потяг');
      expect(citation.querySelector('a[href="#ref3"]')?.textContent).toBe('В');
    }
    expect(doc.querySelectorAll('#years .dates li')).toHaveLength(12);
    expect(doc.querySelectorAll('#family li')).toHaveLength(9);
    const words = Array.from(doc.querySelectorAll('.par .word'), (button) =>
      Number(button.getAttribute('data-word')),
    );
    expect(new Set(words)).toEqual(new Set(story.glossary.keys()));
    expect(doc.querySelectorAll('#practice section')).toHaveLength(3);
    expect(doc.querySelectorAll('#practice [data-pick] .card')).toHaveLength(9);
    expect(doc.querySelector('#practice [data-reveal]')?.getAttribute('aria-controls')).toBe(
      'reading',
    );
    expect(doc.querySelector('#practice [data-choices]')?.getAttribute('data-choices')).toBe('end');
    for (const link of doc.querySelectorAll('.story a[href^="#"], .story [aria-controls]')) {
      const id = link.getAttribute('aria-controls') ?? link.getAttribute('href')!.slice(1);
      expect(doc.getElementById(id), id).not.toBeNull();
    }
  } finally {
    await window.happyDOM.abort();
  }
});

test('Amelina photographs retain both WebP sizes, authors, years and licences', async () => {
  const files = imagesFor({ ...story, person: 192, slug, published: true });
  const pictures = [story.opening, ...story.pictures];
  const expected = [
    ['amelina', 300, 450, 'Osabadash · 2015', 'CC BY-SA 4.0'],
    ['lviv', 720, 472, 'George Chernilevsky · 2015', 'Public Domain'],
    ['niu', 380, 285, 'ApprentiDiderot · 2019', 'CC BY-SA 4.0'],
    ['vakulenko', 380, 569, 'Марія Лисицька-Бескорса · 2020', 'CC BY-SA 4.0'],
  ] as const;
  expect(files).toHaveLength(8);
  for (const [i, [file, width, height, author, licence]] of expected.entries()) {
    const picture = pictures[i];
    expect(picture).toMatchObject({ file, width, height });
    for (const text of [picture.credit, picture.caption]) {
      expect(text).toContain('https://commons.wikimedia.org/wiki/File:');
      expect(text).toContain(author);
      expect(text).toContain(licence);
    }
    for (const scale of [1, 2]) {
      const path = join('src/data/bio/entries', slug, files[2 * i + scale - 1]);
      expect(await sharp(path).metadata()).toMatchObject({
        format: 'webp',
        width: width * scale,
        height: height * scale,
      });
    }
  }
});
