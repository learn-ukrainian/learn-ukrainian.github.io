import { z } from 'astro/zod';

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
const paragraph = z.object({ n: z.int().positive(), text: passages, evidence: text });
const blocks = z.array(text).nonempty();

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
  years: z.array(z.object({ paragraph: index, date: text, event: text, link: text })).nonempty(),
  family: z.object({ before: relatives, beside: relatives, after: relatives }),
  world: blocks,
  witness: blocks,
  unknown: text,
  sourceIntro: text,
  sources: z.array(z.object({ id: text, title: text, body: z.array(text) })).nonempty(),
  pictures: z.array(picture),
  visit: blocks,
  media: blocks,
  sentence: passages,
  attribution: text,
  exercises: blocks,
});

export type Story = z.infer<typeof storySchema> & {
  next?: { title: string; href: string; body?: string[] };
};
export type Period = {
  label: string;
  tone: z.infer<typeof tone>;
  rows: { name: string; years: string; source: string; href?: string }[];
};

export function validateReferences(story: Story) {
  const paragraphs = story.chapters.flatMap((c) => c.paragraphs);
  const numbers = paragraphs.map((p) => p.n);
  if (new Set(numbers).size !== numbers.length) throw new Error('Duplicate paragraph');
  for (const part of [...paragraphs.flatMap((p) => p.text), ...story.sentence]) {
    if (typeof part !== 'string' && !story.glossary[part.word]) throw new Error('Missing word');
  }
  for (const event of [...story.stops, ...story.years]) {
    if (!numbers.includes(event.paragraph)) throw new Error('Missing story target');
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
}
