// One shape for a life and a history lesson, so both sections share one entrance.
import { catalog, readPicture as lifePicture } from '../bio/catalog';
import { loadPublished as loadLessons, readLessonFile } from '../history/catalog';
import { blocksOf } from '../history/lesson';
import { eras, stageOf, type Era } from './eras';

export type Kind = 'life' | 'event';
export interface Story {
  kind: Kind;
  slug: string;
  href: string;
  title: string;
  /** The years as the reader sees them. */
  years: string;
  /** First and last year, for the order and for a search by year. */
  from: number;
  to: number;
  stage: string;
  /** Places of the story, the main ones first. */
  places: string[];
  /** One sentence from the announcement of the story. */
  line: string;
  picture?: string;
  pictureWidth?: number;
}

export function placesByFrequency(names: string[]): string[] {
  const count = new Map<string, number>();
  for (const name of names.flatMap((value) => value.split(' · ')))
    count.set(name, (count.get(name) ?? 0) + 1);
  return [...count].sort((a, b) => b[1] - a[1]).map(([name]) => name);
}

/** The years in numbers: «1240», «1054–1300», «80–40 до н. е.». */
export function yearsOf(from: number, to: number): string {
  const before = ' до н. е.';
  const first = Math.abs(from) + (from < 0 && (to > 0 || to === from) ? before : '');
  if (to === from) return first;
  return first + (from < 0 && to > 0 ? ' – ' : '–') + Math.abs(to) + (to < 0 ? before : '');
}

/** Every published story, in the order the editors gave them. */
export function loadStories(): Story[] {
  const lives = catalog().lives.map(({ entry, years, from, to, stage }) => ({
    kind: 'life' as const,
    slug: entry.slug,
    href: '/bio/' + entry.slug + '/',
    title: entry.title,
    years,
    from,
    to,
    stage,
    // Places on the map come first, then those that have no pin, such as a country.
    places: [
      ...new Set(
        [true, false].flatMap((onMap) =>
          placesByFrequency(
            entry.stops.filter((stop) => stop.pin >= 0 === onMap).map((stop) => stop.town),
          ),
        ),
      ),
    ],
    line: entry.whats_new.uk,
    picture: entry.opening.file,
    pictureWidth: entry.opening.width,
  }));
  const events = loadLessons().map((lesson) => ({
    kind: 'event' as const,
    slug: lesson.slug,
    href: lesson.href,
    title: lesson.title,
    // `period` can name later times too, such as that of the researchers. A list needs one time.
    years: lesson.when ?? yearsOf(lesson.year, lesson.until ?? lesson.year),
    from: lesson.year,
    to: lesson.until ?? lesson.year,
    stage: stageOf(lesson.year),
    places: [
      ...new Set([
        ...(lesson.place ?? []),
        ...blocksOf(lesson).flatMap((block) =>
          block.type === 'map'
            ? block.stops.map(({ name, place }) =>
                // «Кафа (тепер Феодосія)»: a reader may look for either name.
                place?.includes('тепер ') ? name + ' (' + place + ')' : name,
              )
            : [],
        ),
      ]),
    ],
    // lesson.ts refuses a published lesson without its announcement.
    line: lesson.whats_new!.uk,
    picture: lesson.cover?.file,
    pictureWidth: lesson.cover?.width,
  }));
  return [...lives, ...events];
}

export const mainPlaces = (story: Story) => story.places.slice(0, story.kind === 'life' ? 2 : 1);
export const otherPlaces = (story: Story) => story.places.slice(mainPlaces(story).length);

export const inTime = (stories: Story[]) =>
  stories.toSorted((a, b) => a.from - b.from || a.to - b.to);

export const ofEra = (stories: Story[], era: Era) =>
  stories.filter((story) => eraOf(story) === era);

export const eraOf = (story: Story) =>
  eras.find((era) => era.stages.some(({ id }) => id === story.stage))!;

export const hasStories = (stories: Story[]) =>
  eras.filter((era) => ofEra(stories, era).length > 0);

/** A few stories that show the whole era: one from each stage in turn, in the editors' order. */
export function pick(stories: Story[], era: Era, limit: number): Story[] {
  const queues = era.stages.map((stage) => stories.filter((story) => story.stage === stage.id));
  const chosen: Story[] = [];
  for (let i = 0; chosen.length < Math.min(limit, stories.length); i++)
    for (const queue of queues) if (queue[i] && chosen.length < limit) chosen.push(queue[i]);
  return inTime(chosen);
}

/** The main places that the most stories share. */
export function sharedPlaces(stories: Story[], limit: number): string[] {
  const count = new Map<string, number>();
  for (const place of stories.flatMap((story) => mainPlaces(story)))
    count.set(place, (count.get(place) ?? 0) + 1);
  return [...count]
    .filter(([, n]) => n > 1)
    .sort((a, b) => b[1] - a[1])
    .slice(0, limit)
    .map(([name]) => name);
}

/** The word a name is filed under. Rulers of Rus are known by their first name. */
export function filedUnder({ title, from }: Pick<Story, 'title' | 'from'>): string {
  const words = title.replace(/\s*\(.*\)$/, '').split(' ');
  return from < 1400 ? words[0] : words[words.length - 1];
}

export interface Group {
  label: string;
  stories: Story[];
}
export function byLetter(stories: Story[]): Group[] {
  const order = new Intl.Collator('uk');
  const sorted = stories.toSorted(
    (a, b) => order.compare(filedUnder(a), filedUnder(b)) || order.compare(a.title, b.title),
  );
  const groups: Group[] = [];
  for (const story of sorted) {
    const label = filedUnder(story)[0].toLocaleUpperCase('uk');
    if (groups.at(-1)?.label !== label) groups.push({ label, stories: [] });
    groups.at(-1)!.stories.push(story);
  }
  return groups;
}
export const byEra = (stories: Story[]): Group[] =>
  eras
    .map((era) => ({ label: era.name, stories: inTime(ofEra(stories, era)) }))
    .filter((group) => group.stories.length > 0);

export const pictureOf = (story: Story) =>
  (story.kind === 'life' ? lifePicture : readLessonFile)(story.slug, story.picture + '.webp');
/** A life and a lesson may share a slug. */
export const thumbName = ({ kind, slug }: Story) => (kind === 'event' ? 'event/' : '') + slug;
export const thumbHref = (story: Story) => '/hist/era/thumb/' + thumbName(story) + '.webp';
