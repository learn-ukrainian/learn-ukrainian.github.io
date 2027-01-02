import { expect, test } from 'vitest';
import { typingReply } from '@site/src/components/TypeWords';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-28/lesson';
import type { LessonExercise } from '@site/src/trail-post/lesson/lesson';

function exercise<K extends LessonExercise['kind']>(number: number, kind: K) {
  const block = lesson.parts.flatMap(p => p.blocks).filter(b => 'exercise' in b)[number - 1];
  if (block?.exercise.kind !== kind) throw new Error(`Expected ${kind} at ${number}`);
  return block.exercise as Extract<LessonExercise, { kind: K }>;
}

test('a quiz never plays a clue early or a loose word instead of the completed answer', () => {
  for (const n of [3, 4, 5, 6]) {
    const questions = exercise(n, 'quiz').questions!;
    expect(questions).toHaveLength(n === 5 ? 5 : 4);
    for (const q of questions) {
      expect(q.host).toBeUndefined();
      const right = q.options.filter(o => o.correct);
      expect(right).toHaveLength(1);
      const word = right[0].text;
      const gap = q.question.split('**')[1];
      const sentence = n === 3 ? word : gap.replaceAll('___', word);
      const [heard] = q.sounds!;
      expect(heard.text.replaceAll(',', '')).toEqual(sentence.replaceAll(',', ''));
      expect(Object.values(lesson.sounds).find(s => s.url === heard.url)?.text).toBe(heard.text);
      expect(q.optionWhy?.filter(why => why.trim())).toHaveLength(q.options.length);
    }
  }
});

test('a join cannot be solved from a comma or offer a second plausible contrast', () => {
  const questions = exercise(5, 'quiz').questions!;
  for (const q of questions) {
    const [clue, gap] = q.question.split('**');
    expect(clue.trim()).toMatch(/[a-z]/i);
    expect(gap).toContain(' ___ ');
    expect(gap).not.toContain(',');
    expect(q.options.map(o => o.text).sort()).toEqual(['але́', 'і'].sort());
  }
  expect(questions.map(q => q.options.find(o => o.correct)?.text)).toEqual(['і', 'але́', 'і', 'і', 'але́']);
  expect(questions.filter(q => q.sounds?.[0].text.includes(', і '))).toHaveLength(1);
});

test('the baker keeps her voice across both exchanges and never shares it with her partner', () => {
  const voices: Record<string, string> = { Mariia: 'Leda', Nina: 'Zephyr', Bohdan: 'Puck', You: 'Puck' };
  const tables = lesson.parts.find(p => p.id === 'main-text')!.blocks.flatMap(b => 'table' in b ? b.table : []);
  const turns = tables.map(([name, ref]) => ({ name, clip: lesson.sounds[ref.slice(1, -1)] }));
  const chat = exercise(7, 'talk').exchanges!;
  expect(chat.map(row => row.speaker)).toEqual(['Nina', 'You', 'Nina', 'You', 'Nina', 'You']);
  for (const row of chat) turns.push({ name: row.speaker, clip: { text: row.text, url: row.audioUrl! } });
  for (const { name, clip } of turns) {
    const entry = Object.entries(recordings).find(([key]) => lesson.sounds[key].url === clip.url)?.[1];
    expect(entry?.uk).toEqual(clip.text);
    expect(entry?.voice).toBe('computer-' + voices[name]);
  }
});

test('dictation can be entered on the lesson keyboard and rejects a different recorded word', () => {
  const { items, rows } = exercise(8, 'type');
  const keys = new Set(rows.flat());
  const words = items.map(i => i.sound!.text.replaceAll('\u0301', ''));
  expect(new Set(words)).toEqual(new Set(['торт', 'шоколад', 'цукерка', 'морозиво', 'але']));
  for (const [i, item] of items.entries()) {
    expect([...words[i]].every(c => keys.has(c))).toBe(true);
    for (const word of words) expect(typingReply(word, item.answers) === '').toBe(word === words[i]);
  }
});
