import { expect, test } from 'vitest';
import { typingReply } from '@site/src/components/TypeWords';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-26/lesson';
import type { LessonExercise } from '@site/src/trail-post/lesson/lesson';

function exercise<K extends LessonExercise['kind']>(number: number, kind: K) {
  const block = lesson.parts.flatMap(p => p.blocks).filter(b => 'exercise' in b)[number - 1];
  if (block?.exercise.kind !== kind) throw new Error(`Expected ${kind} at ${number}`);
  return block.exercise as Extract<LessonExercise, { kind: K }>;
}

test('a gap cannot play its solution early or play only the missing word after a choice', () => {
  for (const number of [2, 3, 8]) {
    const questions = exercise(number, 'quiz').questions!;
    for (const question of questions) {
      expect(question.host).toBeUndefined();
      const right = question.options.filter(o => o.correct);
      expect(right).toHaveLength(1);
      const gap = question.question.split('**')[1];
      expect(gap).toContain('___');
      const completed = gap.replace('___', right[0].text);
      expect(question.sounds?.map(item => item.text)).toEqual([completed]);
      expect(question.optionWhy?.length).toBe(question.options.length);
    }
  }
});

test('each spoken print number selects its own digits even if two neighbouring recordings are swapped', () => {
  const prints = exercise(4, 'quiz').questions!;
  const numbers = ['одина́дцять', 'двана́дцять', 'трина́дцять', 'чотирна́дцять', "п'ятна́дцять",
    'шістна́дцять', 'сімна́дцять', 'вісімна́дцять', "дев'ятна́дцять"];
  const heard = prints.map(item => {
    const clip = Object.values(lesson.sounds).find(s => s.url === item.host?.url)!;
    expect(item.sounds?.[0]).toEqual(clip);
    expect(item.options.filter(o => o.correct).map(o => Number(o.text))).toEqual([11 + numbers.indexOf(clip.text)]);
    return clip.text;
  });
  expect(heard.sort()).toEqual(numbers.sort());
});

test('dictation is possible with the visible keys and rejects a missing apostrophe or a different ten', () => {
  const { items, rows } = exercise(5, 'type');
  const keys = new Set(rows.flat());
  const words = items.map(item => item.sound!.text.replaceAll('́', ''));
  expect(new Set(words)).toEqual(new Set(['двадцять', 'тридцять', 'сорок', "п'ятдесят"]));
  for (const { answers, sound } of items) {
    for (const word of words) {
      expect([...word].every(letter => keys.has(letter))).toBe(true);
      expect(typingReply(word, answers) === '').toBe(word === sound!.text.replaceAll('́', ''));
    }
    expect(typingReply('пятдесят', answers)).not.toBe('');
  }
});

test('the reading keeps the two voices distinct and withholds its translation and labelled photo until after speaking', () => {
  const part = (id: string) => lesson.parts.findIndex(p => p.id === id);
  expect(part('key')).toBeGreaterThan(part('show'));
  const tables = (id: string) => lesson.parts[part(id)].blocks.flatMap(b => 'table' in b ? b.table : []);
  const turns = tables('main-text');
  expect(turns).toHaveLength(8);
  expect(turns).toEqual(tables('key').map(row => row.slice(0, 2)));
  for (const [speaker, ref] of turns) {
    const clip = recordings[ref.slice(1, -1) as keyof typeof recordings];
    expect(clip.voice).toBe(speaker === 'Nina' ? 'computer-Zephyr' : 'computer-Leda');
  }
  const photos = (id: string) => lesson.parts[part(id)].blocks.flatMap(b => 'scene' in b && 'svg' in b.scene ? [b.scene.svg] : []);
  expect(photos('show')).toEqual(photos('timer'));
  expect(new Set(photos('show')).size).toBe(2);
  expect(photos('show').join('')).not.toContain('<text');
  expect(photos('key')[0]).toBe(photos('show')[1]);
  expect(photos('key')[1]).toContain('Sofiia');
});
