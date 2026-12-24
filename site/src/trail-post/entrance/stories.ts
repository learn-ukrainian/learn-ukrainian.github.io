// The published lives as the entrance and the pages of the eras show them.
import { pluralizeUk } from '../../lib/i18n/plural';
import { catalog, readPicture } from '../bio/catalog';
import { eras, type Era } from './eras';

export interface Story {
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
}

export function placesByFrequency(names: string[]): string[] {
  const count = new Map<string, number>();
  for (const name of names.flatMap((value) => value.split(' · ')))
    count.set(name, (count.get(name) ?? 0) + 1);
  return [...count].sort((a, b) => b[1] - a[1]).map(([name]) => name);
}

/** Every published story, in the order the editors gave them. */
export function loadStories(): Story[] {
  return catalog().lives.map(({ entry, years, from, to, stage }) => ({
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
  }));
}

export const mainPlaces = (story: Story) => story.places.slice(0, 2);
export const otherPlaces = (story: Story) => story.places.slice(2);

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

export const counted = (n: number) =>
  n + ' ' + pluralizeUk(n, ['життєпис', 'життєписи', 'життєписів']);

export const pictureOf = (story: Story) => readPicture(story.slug, story.picture + '.webp');
export const thumbHref = (story: Story) => '/hist/era/thumb/' + story.slug + '.webp';
