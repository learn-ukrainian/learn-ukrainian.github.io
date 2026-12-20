// @vitest-environment node
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import sharp from 'sharp';
import { afterAll, expect, test } from 'vitest';
import PersonPage, { getStaticPaths } from '../../src/pages/bio/[person].astro';
import { catalog, imagesFor } from '../../src/trail-post/bio/catalog';
import people from '../../src/data/bio/people.json';
import series from '../../src/data/bio/series.json';
import original from '../../src/data/bio/entries/vasyl-stus/entry.json';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const root = 'src/data/bio/entries/vasyl-stus';
const story = storySchema.parse(original);
const windows: Window[] = [];

function parseHtml(html: string) {
  const window = new Window();
  windows.push(window);
  window.document.write(html);
  return window.document;
}

afterAll(async () => {
  await Promise.all(windows.map((window) => window.happyDOM.abort()));
});

test('published Vasyl Stus biography stays in the catalog at person 165 with route /bio/vasyl-stus/ (defect class: stus_missing_from_published_catalog_or_route_drift)', () => {
  expect(original.published).toBe(true);
  expect(original.person).toBe(165);
  expect(series.order).toContain(165);
  expect(people).toContainEqual({ n: 165, name: 'Василь Стус' });

  const { entries } = catalog();
  const stus = entries.find((entry) => entry.person === 165);
  expect(stus).toBeDefined();
  expect(stus).toMatchObject({
    person: 165,
    slug: 'vasyl-stus',
    title: 'Василь Стус',
  });
  expect('/bio/' + stus!.slug + '/').toBe('/bio/vasyl-stus/');
  expect(getStaticPaths().map((route) => route.params.person)).toContain('vasyl-stus');
});

test('Danylo closing link names the next published biography in series order with no stray pair passage (defect class: closing_link_targets_wrong_or_unpublished_biography)', async () => {
  // Independent oracle from raw entry files and series.json (not derived from getStaticPaths).
  const publishedOnDisk = new Map<number, { slug: string; title: string; person: number }>();
  for (const slug of readdirSync('src/data/bio/entries').sort()) {
    const data = JSON.parse(
      readFileSync(join('src/data/bio/entries', slug, 'entry.json'), 'utf8'),
    ) as { published: boolean; person: number; title: string };
    if (!data.published) continue;
    expect(
      series.order,
      `published entry ${slug} (${data.person}) missing from series.json`,
    ).toContain(data.person);
    publishedOnDisk.set(data.person, { slug, title: data.title, person: data.person });
  }
  const orderedPublished = series.order.flatMap((id) => {
    const entry = publishedOnDisk.get(id);
    return entry ? [entry] : [];
  });
  const danyloOrderIndex = orderedPublished.findIndex(
    (entry) => entry.slug === 'danylo-romanovych',
  );
  expect(danyloOrderIndex).toBeGreaterThan(-1);
  const expectedNext = orderedPublished[danyloOrderIndex + 1];
  expect(expectedNext).toBeDefined();
  const expectedHref = '/bio/' + expectedNext.slug + '/';
  const expectedLabel = 'Далі — ' + expectedNext.title;
  const expectedPassage = series.passages.find(
    (passage) => passage.from === 10 && passage.to === expectedNext.person,
  );

  const routes = getStaticPaths();
  const danyloRoute = routes.find((route) => route.params.person === 'danylo-romanovych');
  expect(danyloRoute).toBeDefined();

  const container = await AstroContainer.create();
  const danyloHtml = await container.renderToString(PersonPage as any, {
    props: danyloRoute!.props,
  });
  const doc = parseHtml(danyloHtml);

  const closingLink = doc.querySelector('.notes > h2#next a');
  expect(closingLink?.textContent?.trim()).toBe(expectedLabel);
  expect(closingLink?.getAttribute('href')).toBe(expectedHref);
  // Traverse following sibling <p> elements directly (happy-dom's `~` combinator only returns the first sibling).
  const nextParagraphs: string[] = [];
  for (
    let el = doc.querySelector('.notes > h2#next')?.nextElementSibling;
    el;
    el = el.nextElementSibling
  ) {
    if (el.tagName === 'P') nextParagraphs.push(el.textContent?.trim() ?? '');
  }
  expect(nextParagraphs).toHaveLength(expectedPassage ? expectedPassage.body.length : 0);

  const contentsLinks = [...doc.querySelectorAll('#index a[href^="/bio/"]')];
  expect(contentsLinks).toHaveLength(1);
  expect(contentsLinks[0].textContent?.trim()).toBe(expectedLabel);
  expect(contentsLinks[0].getAttribute('href')).toBe(expectedHref);
});

test('Vasyl Stus story prose, verse structure, evidence links and glossary indices cannot drift from the approved text', () => {
  validateReferences(story);
  const paragraphs = story.chapters.flatMap((chapter) => chapter.paragraphs);
  const prose = paragraphs.map((paragraph) =>
    paragraph.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''),
  );
  // SHA-256 of JSON.stringify of all 118 approved story paragraphs (with \n line breaks on the 4 verse blocks).
  expect(createHash('sha256').update(JSON.stringify(prose)).digest('hex')).toBe(
    'df42a35ad915ac6c6fa977325cd5f317cfa2d41af787cabc7ce46c54bb87177c',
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
