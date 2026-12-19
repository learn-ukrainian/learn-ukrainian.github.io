// @vitest-environment node
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import sharp from 'sharp';
import { afterAll, expect, test } from 'vitest';
import PersonPage, { getStaticPaths } from '../../src/pages/bio/[person].astro';
import { catalog, imagesFor } from '../../src/trail-post/bio/catalog';
import { section } from '../../src/trail-post/bio/section';
import people from '../../src/data/bio/people.json';
import series from '../../src/data/bio/series.json';
import danyloOriginal from '../../src/data/bio/entries/danylo-romanovych/entry.json';
import stusOriginal from '../../src/data/bio/entries/vasyl-stus/entry.json';
import original from '../../src/data/bio/entries/ivan-franko/entry.json';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const root = 'src/data/bio/entries/ivan-franko';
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

test('unpublished Ivan Franko biography stays hidden from public catalog and static routes while reserving person 76 in series order (defect class: unpublished_franko_leaks_into_public_catalog_or_series_drift)', () => {
  expect(original.published).toBe(false);
  expect(original.person).toBe(76);
  expect(series.order).toContain(76);
  expect(people).toContainEqual({ n: 76, name: 'Іван Франко' });

  const { entries } = catalog();
  expect(
    entries.find((entry) => entry.person === 76 || entry.slug === 'ivan-franko'),
  ).toBeUndefined();
  expect(getStaticPaths().map((route) => route.params.person)).not.toContain('ivan-franko');
  expect(entries.map((entry) => entry.slug)).toEqual(['danylo-romanovych', 'vasyl-stus']);
});

test('Ivan Franko prose, verse blocks, fact-check repairs, glossary, map stops and evidence references match the approved text (defect class: franko_story_prose_or_references_drift)', () => {
  validateReferences(story);
  const paragraphs = story.chapters.flatMap((chapter) => chapter.paragraphs);
  const prose = paragraphs.map((paragraph) =>
    paragraph.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''),
  );
  // SHA-256 of JSON.stringify of all 152 approved story paragraphs (with \n line breaks on the 2 verse blocks).
  expect(createHash('sha256').update(JSON.stringify(prose)).digest('hex')).toBe(
    '8d275909d2e40560d58ab73df19eeb0487bccae99880f5e56b2e8d4c7bfb4f41',
  );
  expect(story.chapters).toHaveLength(7);
  expect(paragraphs).toHaveLength(152);
  expect(paragraphs.filter((paragraph) => paragraph.verse).map((paragraph) => paragraph.n)).toEqual(
    [12, 117],
  );
  expect(story.era).toBe('indigo');
  expect(story.glossary).toHaveLength(17);
  expect(story.glossary.find((entry) => entry.word === 'паліту́рник')).toEqual({
    word: 'паліту́рник',
    meaning: 'Майстер, який оправляє книжки.',
    source: 'ВЕСУМ · УМІФ · СУМ-20',
  });
  expect(story.stops).toHaveLength(55);
  const reachablePins = new Set(story.stops.map((stop) => stop.pin).filter((pin) => pin >= 0));
  expect(reachablePins.size).toBe(17);
  for (const stop of story.stops) {
    if (stop.pin >= 0) expect(story.maps[stop.map]).toContain(`data-place="${stop.pin}"`);
  }
  expect(story.years).toHaveLength(21);
  expect(story.years.at(-1)?.date).toBe('1917–1922');
  expect(story.years.at(-1)?.paragraph).toBeUndefined();
  expect(story.years.at(-1)?.link).toBeUndefined();
  expect(story.family.list).toHaveLength(8);
  expect(story.witness).toHaveLength(10);
  expect(story.sources).toHaveLength(5);
  expect(story.afterword?.id).toBe('homecoming');
  expect(story.afterword?.body).toHaveLength(4);
  expect(story.sentenceNote).toHaveLength(2);

  // Pin all seven final fact-check repairs (c0c81-franko-p5-check).
  const fullProse = prose.join('\n');
  expect(fullProse).toContain('Ольгу в Харкові вчили французькою і російською.');
  expect(fullProse).not.toContain('французькою й російською');
  expect(story.years.find((row) => row.date === '1876')?.event).toBe(
    'Драгоманов емігрує до Женеви, де засновує вільну українську друкарню.',
  );
  expect(fullProse).toContain(
    'Сповідатися в отця Василя Давидяка відмовився. У своєму домі 28 травня 1916 року й помер.',
  );
  expect(fullProse).toContain('«Накладом Ольги Франко».\nУгоду підписала Ольга, гроші дав книгар.');
  expect(fullProse).toContain(
    'поліція перехопила його листа до Франкового товариша Михайла Павлика.',
  );
  expect(fullProse).toContain(
    'У листі Драгоманов пропонував, щоб Франко поїхав на Закарпаття записувати пісні й розпитувати людей, як вони господарюють.',
  );
  expect(fullProse).toContain('Заарештували Франка, Михайла Павлика, цілу редакцію «Друга».');
  expect(fullProse).toContain('У жовтні Іван писав Ольжиній приятельці Олені Пчілці');
  expect(story.family.list!.join('\n')).not.toContain('Михайлина');
});

test('additive afterword and sentenceNote slots render in StoryReader for Franko while leaving Danylo and Stus unchanged and rejecting invalid shapes (defect class: additive_afterword_or_sentence_note_regression_or_collision)', async () => {
  const container = await AstroContainer.create();
  const frankoHtml = await container.renderToString(PersonPage as any, {
    props: { story, section },
  });
  const doc = parseHtml(frankoHtml);

  const notes = doc.querySelector('.notes');
  const homecomingHeading = notes?.querySelector('h2#homecoming');
  const yearsFold = notes?.querySelector('details#years');
  expect(homecomingHeading?.textContent?.trim()).toBe('Хто повернувся додому');
  expect(yearsFold).toBeTruthy();
  expect(
    homecomingHeading!.compareDocumentPosition(yearsFold!) & 4, // DOCUMENT_POSITION_FOLLOWING
  ).toBe(4);
  expect(doc.querySelector('#index a[href="#homecoming"]')?.textContent?.trim()).toBe(
    'Хто повернувся додому',
  );
  expect(notes?.querySelector('a[href="#updates"]')).toBeTruthy();
  expect(doc.querySelector('#sources details#updates')).toBeTruthy();

  const sentencePs = [...doc.querySelectorAll('.sentence > p')].map((p) => p.textContent?.trim());
  expect(sentencePs).toEqual([
    'Іван Франко, «У кузні».',
    'Із цього невеликого оповідання можна почати читати Франка.',
    'А тоді взятися за «Украдене щастя». Хоча б для того, щоб довідатися, що відповів Микола.',
  ]);

  // Every internal hash link in the rendered page must resolve to an existing element ID.
  const deadLinks: string[] = [];
  for (const anchor of doc.querySelectorAll('a[href^="#"]')) {
    const href = anchor.getAttribute('href')!;
    if (href === '#') continue;
    if (!doc.getElementById(href.slice(1))) deadLinks.push(href);
  }
  expect(deadLinks).toEqual([]);

  // Existing biographies without afterword or sentenceNote keep their exact single-attribution sentence and no afterword.
  for (const existing of [danyloOriginal, stusOriginal]) {
    const parsed = storySchema.parse(existing);
    const rendered = await container.renderToString(PersonPage as any, {
      props: { story: parsed, section },
    });
    const existingDoc = parseHtml(rendered);
    expect(existingDoc.querySelector('#homecoming')).toBeNull();
    expect(existingDoc.querySelectorAll('.sentence > p')).toHaveLength(1);
  }

  // Negative guards for afterword and sentenceNote schemas and reserved DOM IDs.
  expect(() =>
    validateReferences({
      ...story,
      afterword: { id: 'years', title: 'Collision', body: ['<p>Body</p>'] },
    }),
  ).toThrow(/Reserved afterword id/);
  expect(() =>
    storySchema.parse({
      ...original,
      afterword: { id: 'Bad ID', title: 'Invalid', body: ['<p>Body</p>'] },
    }),
  ).toThrow();
  expect(() =>
    storySchema.parse({
      ...original,
      afterword: { id: 'homecoming', title: 'Empty', body: [] },
    }),
  ).toThrow();
  expect(() =>
    storySchema.parse({
      ...original,
      sentenceNote: [],
    }),
  ).toThrow();
});

test('Ivan Franko photographs retain both display densities, dimensions and Wikimedia Commons licences (defect class: franko_image_density_dimension_or_licence_drift)', async () => {
  const files = imagesFor({ ...story, slug: 'ivan-franko', published: true, person: 76 });
  expect(files).toHaveLength(6);
  expect(story.opening.credit).toMatch(/Public Domain Mark 1\.0/);
  expect(story.pictures[0].credit).toMatch(/CC BY-SA 3\.0/);
  expect(story.pictures[1].credit).toMatch(/CC BY-SA 4\.0/);

  for (const [i, picture] of [story.opening, ...story.pictures].entries()) {
    for (const scale of [1, 2]) {
      const file = files[2 * i + scale - 1];
      const meta = await sharp(join(root, file)).metadata();
      expect(meta.format).toBe('webp');
      expect(meta.width).toBe(scale * picture.width);
      // Allow 1px rounding on @2x height from odd-source-height downscaling (home@2x is 1500x1125 for 750x563).
      expect(Math.abs((meta.height ?? 0) - scale * picture.height)).toBeLessThanOrEqual(
        scale === 2 ? 1 : 0,
      );
    }
  }
});
