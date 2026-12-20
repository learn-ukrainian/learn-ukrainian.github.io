import { readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { z } from 'astro/zod';
import { retired } from '../../data/bio/retired.mjs';
import { publication, text } from '../publication';
import { storySchema, tone, validateReferences, type Period } from '../shell/story';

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

const dates = z.array(
  z.object({
    n: z.int().positive(),
    years: z.string().trim().min(1),
    source: z.url({ protocol: /^https$/ }),
    checked: z.literal(true),
    period: z.string().trim().min(1),
    tone,
  }),
);

function firstYear(years: string) {
  const year = years.match(/\d{3,4}/);
  if (year) return Number(year[0]);
  // The only century-only interval starts in 1601. Keep the label approximate.
  if (years.includes('1-й пол. XVII ст.')) return 1601;
  return Infinity;
}

export function buildTimeline(
  people: { n: number; name: string }[],
  schedule: unknown,
  entries: Pick<Biography, 'person' | 'slug'>[],
): Period[] {
  const { published } = z.object({ published: z.boolean() }).parse(schedule);
  if (!published) return [];
  const checked = z.object({ dates }).parse(schedule).dates;
  const byId = new Map(checked.map((row) => [row.n, row]));
  if (
    byId.size !== checked.length ||
    byId.size !== people.length ||
    new Set(people.map((person) => person.n)).size !== people.length
  ) {
    throw new Error('Timeline must cover each person exactly once');
  }
  const links = new Map(entries.map(({ person, slug }) => [person, '/bio/' + slug + '/']));
  const periods = new Map<string, Period>();
  for (const { n, name } of people) {
    const date = byId.get(n);
    if (!date) throw new Error('Missing checked dates for ' + n);
    const group = periods.get(date.period) ?? { label: date.period, tone: date.tone, rows: [] };
    if (group.tone !== date.tone) throw new Error('Conflicting period colours');
    group.rows.push({ name, years: date.years, source: date.source, href: links.get(n) });
    periods.set(date.period, group);
  }
  for (const { rows } of periods.values()) {
    rows.sort((a, b) => firstYear(a.years) - firstYear(b.years));
  }
  return [...periods.values()];
}

export function catalog() {
  const entries = loadPublished();
  const people = z
    .array(z.object({ n: z.int().positive(), name: z.string().min(1) }))
    .parse(read(join(root, 'people.json')));
  if (entries.some((e) => !people.some((p) => p.n === e.person)))
    throw new Error('Unlisted person');
  return { entries, periods: buildTimeline(people, read(join(root, 'timeline.json')), entries) };
}
