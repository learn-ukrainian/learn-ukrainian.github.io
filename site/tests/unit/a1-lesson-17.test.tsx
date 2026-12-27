import { readFileSync } from 'node:fs';
import { expect, test } from 'vitest';
import { typingReply } from '@site/src/components/TypeWords';
import { lesson } from '@site/src/data/a1/lessons/lesson-17/lesson';
import { parseProse } from '@site/src/trail-post/lesson/lesson';

const exceptions = new Set(
  readFileSync('../plans/a1-course/lessons/lesson-17/voices.tsv', 'utf8').split('\n')
    .map(line => line.split('\t'))
    .filter(([, , speaker, reason]) => speaker === 'no recording' && reason)
    .map(([, text]) => text),
);
const exercises = lesson.parts.flatMap(p => p.blocks.flatMap(b => 'exercise' in b ? [b.exercise] : []));
const bare = (text: string) => text.replaceAll('\u0301', '').toLowerCase();

test('the order exercise does not reverse the request and its answer or play the wrong turn', () => {
  const order = exercises.find(e => e.kind === 'order')!;
  const talk = lesson.parts.find(p => p.id === 'main-text')!.blocks.find(b => 'table' in b)!;
  const turns = talk.table.slice(0, 4).map(([, line]) => {
    const [token] = parseProse(line, lesson.sounds);
    if (token.type === 'uk' && exceptions.has(token.text)) return { text: token.text, url: undefined };
    if (token.type !== 'sound') throw new Error('The turn needs a full recording');
    expect(exceptions.has(token.sound.text)).toBe(false);
    return token.sound;
  });
  expect(order.correct_order.map(i => ({ text: order.items[i], url: order.sounds?.[order.items[i]] }))).toEqual(turns);
});

test('the classroom quiz never plays an unverified line or omits a recorded reply', () => {
  const requests = exercises.filter(e => e.kind === 'quiz')[2];
  for (const { options, sounds } of requests.questions!) {
    const right = options.find(o => o.correct)!.text;
    if (exceptions.has(right)) {
      expect(sounds).toEqual([]);
    } else {
      expect(sounds?.map(item => item.text)).toEqual([right]);
      expect(sounds![0].url).toBeTruthy();
    }
  }
});

test('dictation never asks for an unavailable key or rejects the number on its recording', () => {
  const dictation = exercises.find(e => e.kind === 'type')!;
  const keys = new Set(dictation.rows.flat());
  const words = dictation.items.map(item => bare(item.sound!.text));
  expect(new Set(words).size).toBe(11);
  dictation.items.forEach(({ answers }, i) => {
    for (const letter of words[i]) expect(keys.has(letter), letter).toBe(true);
    expect(typingReply(words[i], answers)).toBe('');
    expect(typingReply(words[(i + 1) % words.length], answers)).not.toBe('');
  });
});

test('an incorrect slip accepts the replacement digit, never the misprint or a false confirmation', () => {
  const digits = ['нуль', 'один', 'два', 'три', 'чотири', "п'ять", 'шість', 'сім', 'вісім', "дев'ять"];
  const dictation = exercises.find(e => e.kind === 'type')!;
  const target = dictation.items.slice(0, 4).map(item => digits.indexOf(bare(item.sound!.text))).join('');
  const slips = exercises.filter(e => e.kind === 'quiz')[1];
  expect(target).toBe('7021');
  const differences = slips.questions!.map(({ question, options, sounds }) => {
    const number = question.match(/\d{4}/)![0];
    const changed = [...number].flatMap((d, i) => d === target[i] ? [] : [i]);
    expect(changed.length).toBeLessThanOrEqual(1);
    const expected = changed.length ? digits[Number(target[changed[0]])] : 'так';
    expect(options.filter(o => o.correct).map(o => bare(o.text))).toEqual([expected]);
    expect(bare(sounds![0].text)).toBe(expected);
    return changed[0];
  });
  expect(differences.filter(i => i === undefined)).toHaveLength(2);
  expect(new Set(differences).size).toBe(3);
});
