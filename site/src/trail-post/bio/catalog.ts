import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { z } from 'astro/zod';
import { retired } from '../../data/bio/retired.mjs';
import { publication, text } from '../publication';
import { eras } from '../entrance/eras';
import { storySchema, validateReferences } from '../shell/story';

const root = join(process.cwd(), 'src/data/bio');
const entry = storySchema.extend({
  published: z.literal(true),
  person: z.int().positive(),
  title: text,
  whats_new: publication,
});
type Biography = z.infer<typeof entry> & { slug: string };
const read = (file: string): unknown => JSON.parse(readFileSync(file, 'utf8'));

const personId = z.int().positive();
const seriesSchema = z.object({
  order: z.array(personId),
  passages: z
    .array(
      z.object({
        from: personId,
        to: personId,
        body: z.array(z.string().min(1)).nonempty(),
      }),
    )
    .default([]),
});

export function loadPublished(
  directory = join(root, 'entries'),
  series = read(join(root, 'series.json')),
) {
  const { order, passages } = seriesSchema.parse(series);
  const listed = new Set(order);
  if (listed.size !== order.length) throw new Error('Duplicate person in biography series');
  const published = new Map<number, Biography>();
  for (const slug of readdirSync(directory).sort()) {
    const data = read(join(directory, slug, 'entry.json'));
    if (z.object({ published: z.boolean() }).parse(data).published !== true) continue;
    if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug) || retired.includes(slug)) {
      throw new Error('Invalid or retired biography slug: ' + slug);
    }
    const result = entry.safeParse(data);
    if (!result.success) throw new Error(slug + ': ' + z.prettifyError(result.error));
    const story = result.data;
    validateReferences(story);
    if (!listed.has(story.person)) {
      throw new Error(
        'Published biography ' + slug + ' (' + story.person + ') missing from series.json',
      );
    }
    if (published.has(story.person)) throw new Error('Duplicate person');
    published.set(story.person, { ...story, slug });
  }
  const entries = order.flatMap((id) => published.get(id) ?? []);
  return entries.map((story, i) => {
    const after = entries[i + 1];
    const next = after && {
      title: after.title,
      href: '/bio/' + after.slug + '/',
      body: passages.find((p) => p.from === story.person && p.to === after.person)?.body,
    };
    return { ...story, next };
  });
}

export function imagesFor(story: Omit<Biography, 'whats_new'>) {
  return [story.opening, ...story.pictures].flatMap(({ file }) => [
    file + '.webp',
    file + '@2x.webp',
  ]);
}

export function readPicture(slug: string, filename: string) {
  return readFileSync(join(root, 'entries', slug, filename));
}

const scheduleSchema = z.strictObject({
  dates: z.array(
    z.strictObject({
      n: personId,
      years: z.string().trim().min(1),
      stage: z.string().min(1),
      source: z.url({ protocol: /^https$/ }),
      checked: z.literal(true),
    }),
  ),
});

/**
 * First and last year of a label such as "бл. 1201–1264", "?–972" or "нар. 1930". Where the
 * label has a question mark, the dates that the life itself gives show when the person was active.
 */
export function yearsOf(label: string, dates: string[] = []): { from: number; to: number } {
  const years = (label.match(/\d{3,4}/g) ?? []).map(Number);
  // The only century-only interval starts in 1601. Keep the label approximate.
  if (!years.length && label.includes('1-й пол. XVII ст.')) return { from: 1601, to: 1650 };
  if (!years.length) throw new Error('No year in: ' + label);
  const [from, to] = [Math.min(...years), Math.max(...years)];
  const active = dates
    .flatMap((date) => date.match(/\d{3,4}/g) ?? [])
    .map(Number)
    .filter((year) => Math.abs(year - to) < 100);
  if (label.startsWith('?')) return { from: Math.min(from, ...active), to };
  if (label.endsWith('?')) return { from, to: Math.max(to, ...active) };
  return { from, to: label.startsWith('нар.') ? new Date().getFullYear() : to };
}

/** Every person has checked years and a place in time before a life is published. */
export function placeInTime<T extends Pick<Biography, 'person'> & Partial<Biography>>(
  people: { n: number; name: string }[],
  schedule: unknown,
  entries: T[],
) {
  const { dates } = scheduleSchema.parse(schedule);
  const byId = new Map(dates.map((row) => [row.n, row]));
  if (
    byId.size !== dates.length ||
    byId.size !== people.length ||
    new Set(people.map((person) => person.n)).size !== people.length ||
    people.some((person) => !byId.has(person.n))
  ) {
    throw new Error('Timeline must cover each person exactly once');
  }
  const stages = new Set(eras.flatMap((era) => era.stages.map((stage) => stage.id)));
  for (const { n, stage, years } of dates) {
    if (!stages.has(stage)) throw new Error('Unknown stage of person ' + n + ': ' + stage);
    yearsOf(years);
  }
  return entries.map((entry) => {
    const row = byId.get(entry.person);
    if (!row) throw new Error('Unlisted person');
    return {
      entry,
      years: row.years,
      stage: row.stage,
      ...yearsOf(
        row.years,
        entry.years?.map(({ date }) => date),
      ),
    };
  });
}

/** The published lives in series order, and the same lives with their years and stage. */
export function catalog() {
  const entries = loadPublished();
  const people = z
    .array(z.object({ n: personId, name: z.string().min(1) }))
    .parse(read(join(root, 'people.json')));
  return { entries, lives: placeInTime(people, read(join(root, 'timeline.json')), entries) };
}
