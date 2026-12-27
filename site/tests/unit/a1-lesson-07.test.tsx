import { expect, test } from 'vitest';
import { lesson } from '@site/src/data/a1/lessons/lesson-07/lesson';
import type { LessonExercise } from '@site/src/trail-post/lesson/lesson';

function exercise<K extends LessonExercise['kind']>(number: number, kind: K) {
  const task = lesson.parts.flatMap(part => part.blocks.flatMap(block => 'exercise' in block ? [block.exercise] : []))[number - 1];
  if (task?.kind !== kind) throw new Error(`Expected ${kind} at exercise ${number}`);
  return task as Extract<LessonExercise, { kind: K }>;
}

const correct = (options: { text: string; correct: boolean }[]) =>
  options.filter(option => option.correct).map(option => option.text);

test('a swapped door picture cannot send the learner through the exit or contradict the accessible labels', () => {
  const paths = new Set<string>();
  for (const item of exercise(3, 'quiz').questions!) {
    const svg = decodeURIComponent(item.image!.src.split(',')[1]);
    const labels = Array.from(new DOMParser().parseFromString(svg, 'image/svg+xml').querySelectorAll('text'), el => el.textContent);
    expect(item.image!.alt.match(/ВИХІД|ВХІД/g)).toEqual(labels);
    const target = item.question.includes('takes you in') ? 'ВХІД' : 'ВИХІД';
    const side = labels.indexOf(target);
    expect(correct(item.options)).toEqual([['Left', 'Right'][side]]);
    paths.add(`${target}-${side}`);
  }
  expect(paths.size).toBe(4);
});

test('moving the speaker around the corner reverses both location answers and their spoken hints', () => {
  const items = exercise(4, 'fill-in').items!;
  const sources = ['тут', 'там', 'там', 'тут'];
  expect(items.map(item => item.answer)).toEqual(sources);
  expect(items.map(item => Object.values(lesson.sounds).find(s => s.url === item.sound?.url)?.text)).toEqual(sources);
});

test('equivalent smoking notices have the same meaning and never compete as answers or enter dictation', () => {
  const items = exercise(7, 'quiz').questions!.filter(q => /КУРИТИ|ПАЛИТИ/.test(q.question));
  expect(new Set(items.map(item => item.question)).size).toBe(2);
  for (const item of items) expect(correct(item.options)).toEqual(['No smoking']);
  for (const block of lesson.parts.flatMap(p => p.blocks)) {
    if (!('exercise' in block)) continue;
    const task = block.exercise;
    if (task.kind === 'quiz') {
      for (const item of task.questions!) {
        expect(item.options.filter(o => /курити|палити/i.test(o.text.replaceAll('́', ''))).length).toBeLessThan(2);
      }
    }
    if (task.kind === 'type') expect(task.items.flatMap(item => item.answers).join(' ').replaceAll('́', '')).not.toMatch(/курити|палити/i);
  }
});

test('the opening signs agree in both directions, from sign to action and from action to sign', () => {
  const items = exercise(5, 'quiz').questions!;
  expect(items.map(q => correct(q.options))).toEqual([['No'], ['Yes'], ['ВІДЧИНЕНО'], ['ЗАЧИНЕНО']]);
  expect(items[0].question).toContain('ЗАЧИНЕНО');
  expect(items[1].question).toContain('ВІДЧИНЕНО');
});
