// @vitest-environment node
import { expect, test } from 'vitest';
import { readCourse } from '../../src/trail-post/a1/course';
import { lessonNeighbours } from '../../src/trail-post/next-page';

test('publishing a lesson between units replaces both neighbours without linking closed lessons or wrapping', () => {
  const table = [
    'unit\tlesson\ttitle',
    '1\t1\tFirst',
    '1\t2\tNew',
    '2\t3\tHeld',
    '2\t4\tLast',
    '2\t5\tPlanned',
  ].join('\n');
  const outline = '## Unit 1. Start\nBegin.\n## Unit 2. Continue\nRead.';
  const first = '/a1/lesson-01/';
  const last = '/a1/lesson-04/';
  const before = readCourse(table, outline, [1, 4]);
  expect(lessonNeighbours(before, first).next?.href).toBe(last);
  expect(lessonNeighbours(before, last).previous?.href).toBe(first);

  const after = readCourse(table, outline, [1, 2, 4]);
  const added = { href: '/a1/lesson-02/', number: 2, title: 'New' };
  expect(lessonNeighbours(after, first)).toMatchObject({ previous: undefined, next: added });
  expect(lessonNeighbours(after, last)).toMatchObject({ previous: added, next: undefined });
  expect(lessonNeighbours(after, added.href)).toMatchObject({
    previous: { href: first },
    next: { href: last },
  });
  expect(() => lessonNeighbours(after, '/a1-v1/lesson-02/')).toThrow();
});
