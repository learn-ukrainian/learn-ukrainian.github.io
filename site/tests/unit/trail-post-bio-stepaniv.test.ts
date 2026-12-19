// @vitest-environment node
import { createHash } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import sharp from 'sharp';
import { expect, test } from 'vitest';
import original from '../../src/data/bio/entries/olena-stepaniv/entry.json';
import people from '../../src/data/bio/people.json';
import PersonPage, { getStaticPaths } from '../../src/pages/bio/[person].astro';
import { getStaticPaths as markdownPaths } from '../../src/pages/bio/[person].md';
import { GET as getLlmsTxt } from '../../src/pages/llms.txt';
import { catalog, imagesFor } from '../../src/trail-post/bio/catalog';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const slug = 'olena-stepaniv';
const story = storySchema.parse(original);
const digest = (data: unknown) => createHash('sha256').update(JSON.stringify(data)).digest('hex');

test('Stepaniv cannot lose her roster number or leak into published pages, Markdown or llms.txt (defect class: stepaniv_draft_leak)', async () => {
  expect(original).toMatchObject({
    published: false,
    person: 121,
    title: 'Олена Степанів',
    era: 'quiet',
  });
  expect(people).toContainEqual({ n: 121, name: original.title });
  expect(catalog().entries.some((entry) => entry.person === 121 || entry.slug === slug)).toBe(
    false,
  );
  expect(getStaticPaths().map((route) => route.params.person)).not.toContain(slug);
  expect(markdownPaths().map((route) => route.params.person)).not.toContain(slug);
  const response = await getLlmsTxt({} as Parameters<typeof getLlmsTxt>[0]);
  expect(response.status).toBe(200);
  const index = await response.text();
  expect(index).not.toContain(slug);
  expect(index).not.toContain(story.title);
  // CI builds before Vitest. A source-only run still checks both routes and the live index above.
  if (existsSync('dist')) {
    expect(readFileSync('dist/llms.txt', 'utf8')).toBe(index);
    expect(existsSync(`dist/bio/${slug}.md`)).toBe(false);
    expect(existsSync(`dist/bio/${slug}`)).toBe(false);
  }
});

test('Stepaniv retains the approved prose, chapter breaks and glossary definitions (defect class: stepaniv_text_or_glossary_drift)', () => {
  validateReferences(story);
  expect(story.chapters.map((c) => c.paragraphs.length)).toEqual([
    8, 25, 19, 23, 44, 35, 31, 8, 32, 46, 25,
  ]);
  const paragraphs = story.chapters.flatMap((c) => c.paragraphs);
  const prose = paragraphs.map((p) =>
    p.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''),
  );
  expect(prose).toHaveLength(296);
  expect(digest(prose)).toBe('a7954726d7197fddd739521308f5f4ae8f74fc9a94ee249d80d75e97bf94d9b8');
  expect(story.glossary).toHaveLength(18);
  expect(digest(story.glossary)).toBe(
    '54b5b3f45e3740643dc76be6e5ec92fff8bc503a1a60cd1f2b07212ee69f989e',
  );
  expect(story.years).toHaveLength(15);
  expect(story.family.list).toHaveLength(8);
  expect(story.world).toHaveLength(5);
  expect(story.witness).toHaveLength(12);
  expect(story.sources.map((source) => source.id)).toEqual([
    'ev0',
    'ev1',
    'ev3',
    'ev8',
    'glossary',
    'credit',
  ]);
  expect(JSON.stringify(original)).not.toMatch(
    /\b(?:verify|query|check|search)_[a-z_]+\b|\b[\w-]+\.txt\b/,
  );
});

test('Stepaniv’s dated stops select the correct drawing and leave uncertain locations unpinned (defect class: stepaniv_wrong_map_or_pin)', () => {
  expect(story.maps).toHaveLength(2);
  expect(story.stops).toHaveLength(54);
  expect(digest(story.stops)).toBe(
    '85adebb433eb7b9bfd4196d76845e3fd03fe2e921f97fc40c05d5e9168165749',
  );
  for (const stop of story.stops) {
    if (stop.pin < 0) expect(stop.approx).toBe(true);
    else expect(story.maps[stop.map]).toContain(`data-place="${stop.pin}"`);
  }
});

test('Each Stepaniv footnote opens its own evidence and exercise controls have targets (defect class: stepaniv_broken_reader_references)', async () => {
  const container = await AstroContainer.create();
  const html = await container.renderToString(PersonPage, { props: { story } });
  const window = new Window();
  try {
    const doc = window.document;
    doc.write(html);
    const notes = doc.querySelectorAll('.par .fn');
    expect(notes).toHaveLength(296);
    for (const [i, note] of notes.entries()) {
      expect(note.getAttribute('data-e')).toBe(String(i + 1));
      expect(doc.querySelector(`#ev1 #e${i + 1} .back`)?.getAttribute('href')).toBe(`#a${i + 1}`);
    }
    expect(doc.querySelectorAll('#practice section')).toHaveLength(3);
    expect(doc.querySelectorAll('#practice [data-reveal]')).toHaveLength(1);
    expect(doc.querySelector('#practice [data-choices]')?.getAttribute('data-choices')).toBe('end');
    for (const button of doc.querySelectorAll('#practice button')) {
      const target = button.getAttribute('aria-controls') ?? button.getAttribute('data-for');
      expect(doc.getElementById(target!)).toBeTruthy();
    }
  } finally {
    await window.happyDOM.abort();
  }
});

test('Stepaniv photographs keep both WebP sizes and their credits (defect class: stepaniv_image_pair_or_credit_loss)', async () => {
  const photos = [story.opening, ...story.pictures];
  expect(photos.map((p) => [p.file, p.width, p.height])).toEqual([
    ['olena', 450, 674],
    ['rada', 338, 195],
    ['lychakiv', 512, 355],
  ]);
  const files = imagesFor({ ...story, slug, person: original.person, published: true });
  expect(files).toHaveLength(6);
  for (const [i, photo] of photos.entries()) {
    expect(photo.credit).toContain('commons.wikimedia.org/wiki/File:');
    expect(photo.credit).toMatch(
      [
        /1915.*Фотограф невідомий.*Public Domain/,
        /1912.*Фотограф невідомий.*Public Domain/,
        /2008.*Dmytro Petishkin.*CC BY 4\.0/,
      ][i],
    );
    for (const scale of [1, 2]) {
      const file = files[2 * i + scale - 1];
      const meta = await sharp(join('src/data/bio/entries', slug, file)).metadata();
      expect(meta).toMatchObject({
        format: 'webp',
        width: photo.width * scale,
        height: photo.height * scale,
      });
    }
  }
});
