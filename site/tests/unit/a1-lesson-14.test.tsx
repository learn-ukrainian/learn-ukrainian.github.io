import { expect, test } from 'vitest';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-14/lesson';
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

test('a right answer that is or completes a Ukrainian sentence plays that whole sentence', () => {
  const plain = (text: string) => text.replaceAll('\u0301', '').replace(/[.]$/, '');
  let checked = 0;
  for (const block of lesson.parts.flatMap(part => part.blocks)) {
    if (!('exercise' in block) || block.exercise.kind !== 'quiz') continue;
    for (const { question, options, sounds } of block.exercise.questions!) {
      const right = options.find(option => option.correct)!.text;
      const [gap] = /(?:[\p{Script=Cyrillic}\u0301,]+ )*___(?: [\p{Script=Cyrillic}\u0301]+)*[?]?/u.exec(question) ?? [];
      const whole = gap ? gap.replace('___', right) : right;
      if (!/^\p{Script=Cyrillic}.* /u.test(whole)) continue;
      expect(plain(sounds![0].text)).toBe(plain(whole));
      checked += 1;
    }
  }
  expect(checked).toBeGreaterThan(0);
});

test('in a conversation nobody changes the voice and two people never share one', () => {
  let conversations = 0;
  for (const block of lesson.parts.flatMap(part => part.blocks)) {
    if (!('table' in block)) continue;
    const voices = new Map<string, Set<string>>();
    let speaker = '';
    for (const [name, line] of block.table) {
      speaker = name || speaker;
      if (!/^(Nina|Olena|Andrii|Mariia|Woman|Friend|Visitor)$/.test(speaker)) continue;
      for (const [, key] of line.matchAll(/\{([\w-]+)\}/g)) {
        voices.set(speaker, (voices.get(speaker) ?? new Set()).add(recordings[key as keyof typeof recordings].voice));
      }
    }
    if (voices.size > 1) conversations += 1;
    const all = [...voices.values()].flatMap(set => [...set]);
    expect(all).toHaveLength(voices.size);
    expect(new Set(all).size).toBe(voices.size);
    for (const name of ['Andrii', 'Friend']) if (voices.has(name)) expect([...voices.get(name)!]).toEqual(['computer-Puck']);
  }
  expect(conversations).toBeGreaterThan(0);
});
