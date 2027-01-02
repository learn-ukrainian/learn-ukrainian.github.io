/**
 * What the front page shows today. Everything here follows from the published lessons, lives and
 * history lessons, so a new one appears by itself and an old one makes room.
 */
import { units, type CourseLesson, type Unit } from '../a1/course';
import { catalog } from '../bio/catalog';
import {
  eraOf,
  loadStories,
  thumbHref,
  yearsOf,
  type Kind,
  type Story,
} from '../entrance/stories';
import { loadPublished as loadEvents } from '../history/catalog';
import type { Lesson } from '../lesson/lesson';
import { loadNews } from '../news';

/** A few pictures of each kind. The page never grows with the site. */
const LESSONS = 3;
const STORIES = 2;
const NEWS = 3;

export type OpenLesson = CourseLesson & { href: string };
export interface Shown extends Story {
  published: string;
  en: { title: string; line: string; years: string };
  /** War, terror, famine and occupation: the picture stands without an arch. */
  quiet: boolean;
  image: { small: string; large: string };
  credit: string;
}

export const openLessons = (course: Unit[]) =>
  course.flatMap((unit) => unit.lessons).filter((lesson): lesson is OpenLesson => !!lesson.href);

/** The newest stories of one kind. Of two that came out together, the later in history comes first. */
export const newest = <T extends { kind: Kind; published: string; from: number }>(
  stories: T[],
  kind: Kind,
  count = STORIES,
): T[] =>
  stories
    .filter((story) => story.kind === kind)
    .sort((a, b) => Date.parse(b.published) - Date.parse(a.published) || b.from - a.from)
    .slice(0, count);

const YEARS_EN: [RegExp, string][] = [
  [/ до н\. е\./g, ' BC'],
  [/(?:бл\.|близько) ?/g, 'about '],
  [/нар\. ?/g, 'born '],
  [/ або /g, ' or '],
  [/ року/g, ''],
];
/** The years in English. Words that this list does not know give way to the numbers alone. */
export function yearsInEnglish({ years, from, to }: Pick<Story, 'years' | 'from' | 'to'>): string {
  const text = YEARS_EN.reduce((label, [uk, en]) => label.replace(uk, en), years);
  return /\p{Script=Cyrillic}/u.test(text) ? yearsOf(from, to).replace(/ до н\. е\./g, ' BC') : text;
}

function loadShown(): Shown[] {
  const lives = catalog().entries.map(({ slug, whats_new, opening }) => ({
    key: 'life/' + slug,
    whats_new,
    credit: opening.credit,
  }));
  const events = loadEvents().map(({ slug, whats_new, cover }) => ({
    key: 'event/' + slug,
    // lesson.ts refuses a published lesson without its announcement.
    whats_new: whats_new!,
    credit: cover?.caption ?? '',
  }));
  const more = new Map([...lives, ...events].map((entry) => [entry.key, entry]));
  return loadStories().map((story) => {
    const { whats_new, credit } = more.get(story.kind + '/' + story.slug)!;
    return {
      ...story,
      published: whats_new.published,
      en: { title: whats_new.en_title, line: whats_new.en, years: yearsInEnglish(story) },
      quiet: Boolean(eraOf(story).quiet),
      image: { small: thumbHref(story), large: story.href + story.picture + '.webp' },
      credit,
    };
  });
}

const files = import.meta.glob<{ lesson: Lesson }>('../../data/a1/lessons/*/lesson.ts');

export async function loadHome() {
  const all = units.flatMap((unit) => unit.lessons);
  const open = openLessons(units);
  const latest = await Promise.all(
    open
      .slice(-LESSONS)
      .reverse()
      .map(async (lesson) => {
        const folder = `/lesson-${String(lesson.number).padStart(2, '0')}/`;
        const file = Object.keys(files).find((path) => path.includes(folder));
        if (!file) throw new Error(`Lesson ${lesson.number} is open but has no lesson.ts`);
        const { cover, subtitle } = (await files[file]()).lesson;
        return { ...lesson, scene: cover.scene, subtitle };
      }),
  );

  const stories = loadShown();
  const count = (kind: Kind) => stories.filter((story) => story.kind === kind).length;
  // On one line of time, lives and events together.
  const line = [...newest(stories, 'life'), ...newest(stories, 'event')].sort(
    (a, b) => a.from - b.from,
  );
  const beside = new Set(line.map((story) => story.href));

  return {
    first: all[0],
    open,
    total: all.length,
    latest,
    line,
    counts: { life: count('life'), event: count('event') },
    // A life that already stands on the line is not announced a second time.
    news: loadNews()
      .filter((item) => !beside.has(item.href))
      .slice(0, NEWS),
  };
}
