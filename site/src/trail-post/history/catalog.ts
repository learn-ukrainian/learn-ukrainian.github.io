import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { z } from 'astro/zod';
import { blocksOf, lessonSchema, picturesOf, rowsOf, validateLesson } from './lesson.ts';
import type { LessonData } from './lesson.ts';

const root = join(process.cwd(), 'src/data/history/lessons');

/** The text between the tags. A tag that is never closed goes too, up to the end. */
export const withoutTags = (html: string) => html.split(/<[^>]*>?/).join('');

// The lives are read at about this pace: Danylo's 2,951 words are announced as 18 minutes.
const WORDS_PER_MINUTE = 165;
export function readingMinutes(lesson: Pick<LessonData, 'sections'>) {
  const words = blocksOf(lesson)
    .flatMap(rowsOf)
    .flatMap((row) => row.body)
    .flatMap((part) => (part.type === 'text' ? withoutTags(part.html).split(/\s+/) : []));
  return Math.max(1, Math.round(words.length / WORDS_PER_MINUTE));
}

export function loadLesson(slug: string, directory = root) {
  // The pages of the eras live at /hist/era/.
  if (!/^(?!era$)[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug))
    throw new Error('Invalid lesson slug: ' + slug);
  const data = JSON.parse(readFileSync(join(directory, slug, 'lesson.json'), 'utf8'));
  const result = lessonSchema.safeParse(data);
  if (!result.success) throw new Error(slug + ': ' + z.prettifyError(result.error));
  validateLesson(result.data);
  return { ...result.data, slug, href: '/hist/' + slug + '/' };
}

/** Published lessons in the order of time. A lesson that is not published is not even parsed. */
export function loadPublished(directory = root) {
  if (!existsSync(directory)) return [];
  const lessons = readdirSync(directory)
    .sort()
    .filter((slug) => {
      const data: unknown = JSON.parse(readFileSync(join(directory, slug, 'lesson.json'), 'utf8'));
      return z.object({ published: z.boolean() }).parse(data).published;
    })
    .map((slug) => loadLesson(slug, directory))
    .sort((a, b) => a.year - b.year);
  return lessons.map((lesson, i) => ({ ...lesson, next: lessons[i + 1] }));
}
export type Lesson = ReturnType<typeof loadLesson> & { next?: { title: string; href: string } };

export const LETTERS = 'letters.woff2';
export function filesFor(lesson: LessonData) {
  const pictures = new Set(picturesOf(lesson).map(({ file }) => file));
  return [
    ...[...pictures].flatMap((file) => [file + '.webp', file + '@2x.webp']),
    ...(lesson.letters ? [LETTERS] : []),
  ];
}
export const readLessonFile = (slug: string, file: string) => readFileSync(join(root, slug, file));
