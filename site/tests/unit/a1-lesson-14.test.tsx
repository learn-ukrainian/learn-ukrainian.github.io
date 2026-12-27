import { expect, test } from 'vitest';
import { lesson } from '@site/src/data/a1/lessons/lesson-14/lesson';
import { parseProse } from '@site/src/trail-post/lesson/lesson';

const exercises = lesson.parts.flatMap(part => part.blocks.flatMap(block => 'exercise' in block ? [block.exercise] : []));
const bare = (text: string) => text.replaceAll('́', '').toLowerCase();

test('a photo must accept the total of both rows, including the empty classroom', () => {
  const count = exercises[0];
  if (count.kind !== 'quiz' || !count.questions?.length) throw new Error('No photo quiz');
  const numbers = ['нуль', 'один', 'два', 'три', 'чотири', "п'ять", 'шість', 'сім', 'вісім', "дев'ять", 'десять'];
  const seen: number[] = [];
  for (const { image, options } of count.questions) {
    const rows = image!.alt.match(/\d+/g) ?? [];
    const total = rows.reduce((sum, value) => sum + Number(value), 0);
    expect(options.filter(o => o.correct).map(o => bare(o.text))).toEqual([numbers[total]]);
    seen.push(total);
  }
  expect(seen.sort((a, b) => a - b)).toEqual([0, 4, 5, 6, 7, 8, 9, 10]);
});

test('a visitor cannot be given a different title from the one on the numbered badge', () => {
  const badges = lesson.parts.find(part => part.id === 'writing')!.blocks.flatMap(block =>
    'table' in block ? block.table.map(([, title]) => parseProse(title, lesson.sounds)[0]) : []);
  const task = exercises.find(exercise => exercise.kind === 'fill-in')!;
  expect(task.items).toHaveLength(4);
  expect(task.items.map(item => item.answer)).toEqual(badges.map(token => token.type === 'sound' && token.sound.text));
  for (const item of task.items) expect(item.sound?.text).toBe(item.sentence.replace('___', item.answer));
});

test('the recognition-only driver form cannot become a spoken or spelling target', () => {
  const targets = exercises.flatMap((exercise): string[] => {
    switch (exercise.kind) {
      case 'anagram': return exercise.items!.map(item => item.answer);
      case 'fill-in': return exercise.items.map(item => item.answer);
      case 'quiz': return exercise.questions!.flatMap(item => item.options.filter(o => o.correct).map(o => o.text));
      default: return [];
    }
  }).map(bare);
  expect(targets).toContain('водій');
  expect(targets.join(' ')).not.toContain('водійка');
  const driver = exercises.flatMap(exercise => exercise.kind === 'match' ? exercise.pairs : [])
    .filter(pair => bare(pair.left).includes('водій'));
  expect(driver.map(pair => pair.left)).toEqual(['воді́й · водійка']);
});
