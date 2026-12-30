import { z } from 'astro/zod';
import { escapeHtml } from '../reader/tabs-model';

const text = z.string().trim().min(1);
const index = z.int().nonnegative();
export const tone = z.enum(['ochre', 'pine', 'indigo', 'madder', 'quiet']);

// Editorial fragments (citations, transcriptions, exercises and map drawings)
// are versioned with the story. Ordinary prose and labels are plain text.
const passages = z.array(z.union([z.string(), z.object({ word: index, label: text })])).nonempty();
const picture = z.object({
  file: z.string().regex(/^[a-z0-9-]+$/),
  width: z.int().positive(),
  height: z.int().positive(),
  alt: z.string(),
  caption: text,
  credit: text,
});
const relatives = z.array(z.object({ name: text, note: z.string() }));
const blocks = z.array(text).nonempty();
const family = z
  .object({
    before: relatives.default([]),
    beside: relatives.default([]),
    after: relatives.default([]),
    list: blocks.optional(),
    heading: text.optional(),
  })
  .refine((f) => f.heading === undefined || f.list !== undefined, {
    message: 'A family heading requires a list',
    path: ['heading'],
  })
  .refine((f) => Boolean(f.list) !== f.before.length + f.beside.length + f.after.length > 0, {
    message: 'Family needs either tree rows or a list',
  });
const paragraph = z
  .object({
    n: z.int().positive(),
    text: passages,
    verse: z.literal(true).optional(),
    evidence: text.optional(),
    evidenceRefs: z.array(text).nonempty().optional(),
  })
  .refine((p) => Boolean(p.evidence) !== Boolean(p.evidenceRefs), {
    message: 'Paragraph needs either evidence or evidenceRefs',
  });
const year = z
  .object({
    paragraph: index.optional(),
    date: text,
    event: text,
    link: text.optional(),
  })
  .refine((y) => (y.paragraph === undefined) === (y.link === undefined), {
    message: 'Year link and paragraph must appear together',
  });

export const storySchema = z.object({
  title: text,
  role: text,
  period: text,
  era: tone,
  duration: text,
  opening: picture,
  chapters: z
    .array(
      z.object({
        number: text,
        title: text,
        paragraphs: z.array(paragraph).nonempty(),
      }),
    )
    .nonempty(),
  maps: blocks,
  stops: z
    .array(
      z.object({
        paragraph: index,
        pin: z.int(),
        town: text,
        date: text,
        map: index,
        approx: z.boolean(),
        layer: text.optional(),
      }),
    )
    .nonempty(),
  glossary: z.array(z.object({ word: text, meaning: text, source: text })).nonempty(),
  years: z.array(year).nonempty(),
  family,
  afterword: z
    .object({
      id: z.string().regex(/^[a-z][a-z0-9-]*$/),
      title: text,
      body: blocks,
    })
    .optional(),
  world: blocks.optional(),
  witness: blocks,
  unknown: text,
  sourceIntro: text,
  sources: z.array(z.object({ id: text, title: text, body: z.array(text) })).nonempty(),
  pictures: z.array(picture),
  visit: blocks,
  media: blocks.optional(),
  reading: blocks.optional(),
  sentence: passages,
  attribution: text,
  sentenceNote: blocks.optional(),
  exercises: blocks.optional(),
});

export type Story = z.infer<typeof storySchema> & {
  next?: { title: string; href: string; body?: string[] };
};

const listHeading = 'Рідні й близькі';

export function familyHeading(family: Story['family']) {
  return family.heading ?? (family.list ? listHeading : 'Рідні');
}

// Sources name the list in a title, a jump link, or a subheading with a quoted cross-reference.
export function storySources({ family, sources }: Story) {
  const { heading } = family;
  if (!heading) return sources;
  const label = escapeHtml(heading);
  return sources.map((source) => ({
    ...source,
    title: source.title === listHeading ? heading : source.title,
    body: source.body.map((block) =>
      block
        .replaceAll(`<h4>${listHeading}</h4>`, () => `<h4>${label}</h4>`)
        .replaceAll(`«${listHeading}»`, () => `«${label}»`)
        .replace(/<a href="#family">[^<]*<\/a>/g, () => `<a href="#family">${label}</a>`),
    ),
  }));
}

export function validateReferences(story: Story) {
  const paragraphs = story.chapters.flatMap((c) => c.paragraphs);
  const numbers = paragraphs.map((p) => p.n);
  if (new Set(numbers).size !== numbers.length) throw new Error('Duplicate paragraph');
  for (const part of [...paragraphs.flatMap((p) => p.text), ...story.sentence]) {
    if (typeof part !== 'string' && !story.glossary[part.word]) throw new Error('Missing word');
  }
  for (const event of story.stops) {
    if (!numbers.includes(event.paragraph)) throw new Error('Missing story target');
  }
  for (const event of story.years) {
    if (event.paragraph !== undefined && !numbers.includes(event.paragraph))
      throw new Error('Missing story target');
  }
  const evidenceIds = new Set<string>();
  for (const source of story.sources) {
    for (const block of source.body) {
      for (const match of block.matchAll(/\bid="e([^"]+)"/g)) evidenceIds.add(match[1]);
    }
  }
  for (const p of paragraphs) {
    for (const ref of p.evidenceRefs ?? []) {
      if (!evidenceIds.has(ref)) throw new Error('Missing evidence target: ' + ref);
    }
  }
  let previous = -1;
  for (const stop of story.stops) {
    const position = numbers.indexOf(stop.paragraph);
    if (!story.maps[stop.map] || position <= previous || (previous === -1 && position !== 0)) {
      throw new Error('Invalid map sequence');
    }
    previous = position;
  }
  for (const id of ['ev1', 'credit']) {
    if (!story.sources.some((source) => source.id === id))
      throw new Error('Missing evidence or credits');
  }
  const reservedIds = new Set([
    'years',
    'family',
    'world',
    'witness',
    'open',
    'sources',
    'now',
    'media',
    'reading',
    'next',
    'practice',
    'index',
    'dictionary',
    'proof',
  ]);
  if (story.afterword && reservedIds.has(story.afterword.id)) {
    throw new Error('Reserved afterword id: ' + story.afterword.id);
  }
}
