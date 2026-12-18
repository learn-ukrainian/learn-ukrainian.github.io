// @vitest-environment node
import { createHash } from 'node:crypto';
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import sharp from 'sharp';
import { expect, test } from 'vitest';
import { catalog, imagesFor, loadPublished } from '../../src/trail-post/bio/catalog';
import people from '../../src/data/bio/people.json';
import series from '../../src/data/bio/series.json';
import original from '../../src/data/bio/entries/vasyl-stus/entry.json';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const root = 'src/data/bio/entries/vasyl-stus';
const story = storySchema.parse(original);

test('unpublished Vasyl Stus draft stays hidden from the public biography catalog and preserves series order when enabled', () => {
  expect(original.published).toBe(false);
  expect(original.person).toBe(165);
  expect(series.order).toContain(165);
  expect(people).toContainEqual({ n: 165, name: 'Василь Стус' });
  expect(catalog().entries.some((entry) => entry.person === 165)).toBe(false);

  const temp = mkdtempSync(join(tmpdir(), 'bio-stus-series-'));
  try {
    cpSync('src/data/bio/entries/danylo-romanovych', join(temp, 'danylo-romanovych'), {
      recursive: true,
    });
    cpSync(root, join(temp, 'vasyl-stus'), { recursive: true });
    for (const slug of ['danylo-romanovych', 'vasyl-stus']) {
      const file = join(temp, slug, 'entry.json');
      const data = JSON.parse(readFileSync(file, 'utf8'));
      writeFileSync(file, JSON.stringify({ ...data, published: true }));
    }
    const entries = loadPublished(temp);
    expect(entries.map((entry) => [entry.person, entry.slug])).toEqual([
      [10, 'danylo-romanovych'],
      [165, 'vasyl-stus'],
    ]);
    expect(entries[0].next).toEqual({
      title: 'Василь Стус',
      href: '/bio/vasyl-stus/',
      body: undefined,
    });
    expect(entries[1].next).toBeUndefined();
  } finally {
    rmSync(temp, { recursive: true });
  }
});

test('Vasyl Stus story prose, verse structure, evidence links and glossary indices cannot drift from the approved text', () => {
  validateReferences(story);
  const paragraphs = story.chapters.flatMap((chapter) => chapter.paragraphs);
  const prose = paragraphs.map((paragraph) =>
    paragraph.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''),
  );
  // SHA-256 of JSON.stringify of all 118 approved story paragraphs (with \n line breaks on the 4 verse blocks).
  expect(createHash('sha256').update(JSON.stringify(prose)).digest('hex')).toBe(
    '708e92752c796c6cd40ab2d179ded15e5407a2b46198bc22faf3d3ad963e12d2',
  );
  expect(story.chapters).toHaveLength(11);
  expect(paragraphs).toHaveLength(118);
  expect(paragraphs.filter((paragraph) => paragraph.verse).map((paragraph) => paragraph.n)).toEqual(
    [26, 40, 47, 58],
  );
  expect(story.glossary).toHaveLength(12);
  expect(story.glossary.find((entry) => entry.word === 'вахта')).toEqual({
    word: 'вахта',
    meaning: 'Прохідна табору.',
    source: 'Ярослав Гомза, «Спогади»',
  });
  expect(story.stops).toHaveLength(38);
  expect(story.years).toHaveLength(17);
  expect(story.years.at(-1)?.date).toBe('1990');
  expect(story.years.at(-1)?.paragraph).toBeUndefined();
  expect(story.years.at(-1)?.link).toBeUndefined();
  expect(story.family.list).toHaveLength(7);
  expect(story.world).toBeUndefined();
  expect(story.media).toBeUndefined();
  expect(story.reading).toHaveLength(1);
  expect(story.witness).toHaveLength(6);
  expect(story.sources).toHaveLength(11);
  expect(story.era).toBe('madder');
});

test('optional reader schema guards reject dangling evidenceRefs, dual evidence modes and half-linked year rows', () => {
  const firstParagraph = story.chapters[0].paragraphs[0];
  expect(() =>
    storySchema.parse({
      ...original,
      chapters: [
        {
          ...original.chapters[0],
          paragraphs: [
            { ...firstParagraph, evidence: 'Duplicate inline note' },
            ...original.chapters[0].paragraphs.slice(1),
          ],
        },
        ...original.chapters.slice(1),
      ],
    }),
  ).toThrow(/evidence or evidenceRefs/);

  expect(() =>
    storySchema.parse({
      ...original,
      chapters: [
        {
          ...original.chapters[0],
          paragraphs: [
            { n: firstParagraph.n, text: firstParagraph.text },
            ...original.chapters[0].paragraphs.slice(1),
          ],
        },
        ...original.chapters.slice(1),
      ],
    }),
  ).toThrow(/evidence or evidenceRefs/);

  expect(() =>
    validateReferences({
      ...story,
      chapters: [
        {
          ...story.chapters[0],
          paragraphs: [
            { ...firstParagraph, evidenceRefs: ['9999'] },
            ...story.chapters[0].paragraphs.slice(1),
          ],
        },
        ...story.chapters.slice(1),
      ],
    }),
  ).toThrow(/Missing evidence target/);

  expect(() =>
    storySchema.parse({
      ...original,
      years: [{ date: '1990', event: 'Rehabilitation', paragraph: 1 }],
    }),
  ).toThrow(/Year link and paragraph/);

  expect(() =>
    storySchema.parse({
      ...original,
      years: [{ date: '1990', event: 'Rehabilitation', link: 'Orphan link' }],
    }),
  ).toThrow(/Year link and paragraph/);

  expect(() => storySchema.parse({ ...original, family: {} })).toThrow(/tree rows or a list/);

  expect(() => validateReferences({ ...story, glossary: [] })).toThrow(/Missing word/);
  expect(() => validateReferences({ ...story, stops: story.stops.slice(1) })).toThrow(
    /Invalid map sequence/,
  );
});

test('Vasyl Stus photographs retain both display densities and licences with no oversized originals', async () => {
  const files = imagesFor({ ...story, slug: 'vasyl-stus', published: true, person: 165 });
  expect(files).toHaveLength(8);
  for (const [i, picture] of [story.opening, ...story.pictures].entries()) {
    expect(picture.credit).toMatch(/Creative Commons Attribution-Share Alike (?:3\.0|4\.0)/);
    for (const scale of [1, 2]) {
      const file = files[2 * i + scale - 1];
      const meta = await sharp(join(root, file)).metadata();
      expect(meta.format).toBe('webp');
      expect(meta.width).toBe(scale * picture.width);
      // Allow 1px rounding on @2x height from odd-source-height downscaling (kino@2x is 1480x987 for 740x493).
      expect(Math.abs((meta.height ?? 0) - scale * picture.height)).toBeLessThanOrEqual(
        scale === 2 ? 1 : 0,
      );
    }
  }
});
