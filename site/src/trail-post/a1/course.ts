/**
 * The A1 course as its entrance shows it: units, lessons, and which lessons are open.
 *
 * Units and titles come from plans/a1-course (lessons.tsv and outline.md). A lesson is open as soon as its
 * folder data/a1/lessons/lesson-NN has a lesson.ts, the same rule that gives it a page.
 */
import table from '../../../../plans/a1-course/lessons.tsv?raw';
import outline from '../../../../plans/a1-course/outline.md?raw';
import type { SceneId } from '../art/scenes';

export interface CourseLesson {
  number: number;
  title: string;
  review: boolean;
  /** A sentence from the lesson, in Ukrainian. Reviews have none. */
  example: string;
  /** Only an open lesson has an address. */
  href?: string;
}
export interface Unit {
  number: number;
  title: string;
  /** What the learner can do after it. */
  goal: string;
  scene: SceneId;
  lessons: CourseLesson[];
}

/** The drawing of each unit. */
const SCENES: Record<number, SceneId> = {
  1: 'bird-whistles',
  2: 'meeting-at-the-fence',
  3: 'family-photo',
  4: 'borshch',
  5: 'windowsill',
  6: 'morning-clock',
  7: 'paper-cutting',
  8: 'birds-under-umbrella',
  9: 'tram',
  10: 'train-on-the-bridge',
  11: 'tailor',
  12: 'pharmacy-bottle',
  13: 'winter-letter',
  14: 'letter-and-paper-boat',
};

export const lessonHref = (number: number) =>
  `/preview/a1-lesson-${String(number).padStart(2, '0')}/`;

/** Lesson numbers from the paths of the lesson files. */
export const numbersOf = (paths: string[]) =>
  paths
    .flatMap((path) => /\/lesson-(\d+)\/lesson\.ts$/.exec(path)?.slice(1).map(Number) ?? [])
    .sort((a, b) => a - b);

const typographic = (text: string) => text.replaceAll("'", '’');

export function readCourse(tsv: string, plan: string, open: number[]): Unit[] {
  const goals = new Map(
    // The first sentence under a unit's heading is its goal; what follows is for the writers.
    [...plan.matchAll(/^## Unit (\d+)\. .+\n+(.+?[.!?])(?=\s|$)/gm)].map(([, unit, goal]) => [
      Number(unit),
      goal,
    ]),
  );
  const [head, ...rows] = tsv
    .trim()
    .split(/\r?\n/)
    .map((line) => line.split('\t'));
  const units: Unit[] = [];
  for (const row of rows) {
    const cell = (name: string) => row[head.indexOf(name)] ?? '';
    const number = Number(cell('unit'));
    if (units.at(-1)?.number !== number) {
      const goal = goals.get(number);
      if (!goal) throw new Error(`outline.md gives no goal for unit ${number} of lessons.tsv`);
      if (!SCENES[number]) throw new Error(`course.ts gives no drawing for unit ${number}`);
      units.push({
        number,
        title: typographic(cell('unit_title')),
        goal,
        scene: SCENES[number],
        lessons: [],
      });
    }
    const lesson = Number(cell('lesson'));
    units.at(-1)!.lessons.push({
      number: lesson,
      title: typographic(cell('title')),
      review: cell('kind') === 'review',
      example: cell('example'),
      href: open.includes(lesson) ? lessonHref(lesson) : undefined,
    });
  }
  return units;
}

const files = Object.keys(import.meta.glob('../../data/a1/lessons/*/lesson.ts'));
export const units = readCourse(table, outline, numbersOf(files));

/** What is open in a unit, in a word or two. */
export function openState({ lessons }: Unit): string {
  const open = lessons.filter((lesson) => lesson.href).length;
  if (!open) return 'not open yet';
  return open === lessons.length ? 'open' : `${open} of ${lessons.length} open`;
}

/** One plain sentence about what is open today. */
export function openLine(all: Unit[]): string {
  const lessons = all.flatMap((unit) => unit.lessons);
  const open = lessons.filter((lesson) => lesson.href).map((lesson) => lesson.number);
  if (!open.length) return 'The course is being written. The first lesson will open soon.';
  if (open.length === lessons.length) return 'All lessons are open.';
  const which =
    open.length === 1
      ? `Lesson ${open[0]} is open`
      : open.at(-1)! - open[0] === open.length - 1
        ? `Lessons ${open[0]} to ${open.at(-1)} are open`
        : `${open.length} lessons are open`;
  return `${which}. The course is still being written, and the next lessons open as they are finished.`;
}
