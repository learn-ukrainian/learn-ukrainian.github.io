import { expect, test } from 'vitest';
import { typingReply } from '@site/src/components/TypeWords';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-13/lesson';

const exercises = lesson.parts.flatMap(part => part.blocks.flatMap(block => 'exercise' in block ? [block.exercise] : []));
const numerals = ['нуль', 'один', 'два', 'три', 'чотири', "п'ять", 'шість', 'сім', 'вісім', "дев'ять", 'десять'];
const bare = (text: string) => text.replaceAll('\u0301', '').toLowerCase();
const spoken = (url: string) => {
  const key = url.split('/').pop()!.replace('.mp3', '') as keyof typeof recordings;
  return bare(recordings[key].uk);
};
const quiz = (n: number) => {
  const task = exercises[n - 1];
  if (task.kind !== 'quiz') throw new Error(`Exercise ${n} needs a quiz`);
  return task.questions!;
};

test('a swapped audio host or a missing number cannot pass the listening quiz', () => {
  const values = quiz(2).map(item => {
    const n = numerals.indexOf(spoken(item.host!.url!));
    expect(item.options.filter(option => option.correct).map(option => option.text)).toEqual([String(n)]);
    expect(item.sounds![0].url).toBe(item.host!.url);
    return n;
  });
  expect(values.sort((a, b) => a - b)).toEqual(numerals.map((_, i) => i));
});

test('dictation can be typed on the supplied keys and rejects digits and missing apostrophes', () => {
  const task = exercises[4];
  if (task.kind !== 'type') throw new Error('Missing dictation');
  const keys = new Set(task.rows.flat());
  expect(task.items.map(item => numerals.indexOf(spoken(item.sound!.url)))).toEqual([8, 2, 0, 9, 4, 1, 10, 7, 3, 5, 6]);
  for (const { answers, sound } of task.items) {
    const word = spoken(sound!.url);
    expect([...word].every(letter => keys.has(letter))).toBe(true);
    expect(typingReply(word, answers)).toBe('');
    expect(typingReply(String(numerals.indexOf(word)), answers)).not.toBe('');
    if (word.includes("'")) expect(typingReply(word.replace("'", ''), answers)).not.toBe('');
  }
});

test('the count follows occupied squares, including empty and full trays', () => {
  const counts = quiz(3).map(item => {
    const { src, alt } = item.image!;
    const slots = alt.match(/contact|empty/g)!;
    expect(slots).toHaveLength(10);
    const count = slots.filter(slot => slot === 'contact').length;
    const drawing = new DOMParser().parseFromString(decodeURIComponent(src.split(',')[1]), 'image/svg+xml');
    expect(drawing.querySelectorAll('circle')).toHaveLength(count);
    expect(item.options.filter(o => o.correct).map(o => bare(o.text))).toEqual([numerals[count]]);
    expect(spoken(item.sounds![0].url)).toBe(numerals[count]);
    return count;
  });
  expect(new Set(counts).size).toBe(5);
  expect(counts).toEqual(expect.arrayContaining([0, 10]));
});

test('a transposition is corrected at the first mismatch and replays the caller’s digit', () => {
  const pairs = quiz(6).map(item => {
    const pair = item.question.match(/\d+/g)!;
    expect(pair).toHaveLength(2);
    const [screen, caller] = pair;
    const i = [...screen].findIndex((digit, j) => caller[j] !== digit);
    const right = ['First', 'Second', 'Third', 'Fourth'][i] ?? 'They match';
    expect(item.options.filter(option => option.correct).map(option => option.text)).toEqual([right]);
    expect(spoken(item.sounds![0].url)).toBe(i < 0 ? 'так' : numerals[Number(caller[i])]);
    return pair;
  });
  expect(pairs).toEqual([['7031', '7021'], ['7021', '7021'], ['5804', '5804'], ['5084', '5804']]);
});

test('each ordered turn plays its whole line and the correction reverses the read-back error', () => {
  const task = exercises[7];
  if (task.kind !== 'order') throw new Error('Missing conversation');
  const lines = task.correct_order.map(index => {
    const line = task.items[index];
    expect(spoken(task.sounds![line])).toBe(bare(line));
    return bare(line);
  });
  expect(lines[0]).toMatch(/номер телефону\?$/);
  const digits = (line: string) => line.split(/[^а-яіїєґ']+/).filter(w => numerals.includes(w));
  const given = digits(lines[1]), heard = digits(lines[2]);
  expect(given).toHaveLength(4);
  expect(heard).toHaveLength(4);
  const changed = heard.filter((word, i) => word !== given[i]);
  expect(changed).toHaveLength(1);
  expect(digits(lines[3])).toEqual([...changed, ...given.filter((word, i) => word !== heard[i])]);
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
