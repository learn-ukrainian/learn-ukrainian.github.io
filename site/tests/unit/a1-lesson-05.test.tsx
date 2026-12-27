import { describe, expect, it } from 'vitest';
import { letterImage } from '../../src/components/letterStrokes';
import { numberExercises, parseProse } from '../../src/trail-post/lesson/lesson';
import { lesson } from '../../src/data/a1/lessons/lesson-05/lesson';

const exercises = [...numberExercises(lesson).keys()].flatMap(block => 'exercise' in block ? [block.exercise] : []);
const bare = (text: string) => text.replaceAll('́', '').toLowerCase();
const choices = (n: number) => {
  const task = exercises[n - 1];
  if (task.kind !== 'quiz') throw new Error('Expected a choice of replies');
  return task.questions!.map(({ options, optionWhy, sounds }) => {
    expect(optionWhy).toHaveLength(options.length);
    expect(new Set(optionWhy).size).toBe(options.length);
    const correct = options.filter(option => option.correct);
    expect(correct).toHaveLength(1);
    expect(sounds?.[0].text).toBe(correct[0].text);
    return correct[0].text;
  });
};

describe('At the magazine table', () => {
  it('keeps the request, question and thanks distinct when the learner changes roles', () => {
    const opening = exercises[0];
    if (opening.kind !== 'quiz') throw new Error('Missing opening scene');
    expect(opening.questions!.map(q => q.sounds![0].text)).toEqual(['Повторі́ть, будь ла́ска.', 'Як вас зва́ти?', 'Дя́кую!']);
    for (const q of opening.questions!) {
      expect(q.host?.url).toBe(q.sounds![0].url);
      expect(q.options.map(o => o.text).join(' ')).not.toMatch(/[а-яіїєґ]/i);
    }
    expect(choices(11)).toEqual(['Повторі́ть, будь ла́ска.', 'Марі́я', 'Ки́єві', 'Ду́же дя́кую!']);
    expect(choices(12)).toEqual(['дру́зі', 'журна́л', 'шко́ла', 'село́']);
  });

  it('keeps the label and the city in the sentence in the right gaps, even when both choices are offered', () => {
    const map = exercises[6];
    if (map.kind !== 'fill-in') throw new Error('Missing map practice');
    expect(map.items!.map(item => item.answer)).toEqual(['Ки́їв', 'Ки́єві']);
    for (const item of map.items!) {
      expect(item.sentence.replace('___', item.answer)).toBe(item.sound?.text);
      expect(item.options).toContain('Ки́їв');
      expect(item.options).toContain('Ки́єві');
      expect(item.optionWhy?.length).toBe(item.options?.length);
    }
  });

  it('lets a reader find every letter in the same word that plays and recognise it in handwriting', () => {
    const find = exercises[2], pen = exercises[4];
    if (find.kind !== 'find' || pen.kind !== 'picture-to-letter') throw new Error('Missing letter practice');
    for (const letter of 'юєїчшж') {
      const row = find.rows.find(r => r.correctWords.includes(letter))!;
      expect(row, letter).toBeDefined();
      const letters = row.text.split(' ');
      expect(letters.filter(ch => ch === letter)).toHaveLength(1);
      expect(letters.join('')).toBe(bare(row.sound!.text).replace('!', ''));
      const hand = pen.items!.find(item => item.answer === letter)!;
      expect(hand.emoji).toBe(letterImage(letter));
      expect(hand.sound).toEqual(row.sound);
    }
  });

  it('offers exactly the letters needed to rebuild each illustrated label', () => {
    const build = exercises[3];
    if (build.kind !== 'anagram') throw new Error('Missing picture labels');
    for (const item of build.items!) {
      expect(item.scrambled.split(' ').sort()).toEqual([...bare(item.answer)].sort());
      expect(item.sound?.text).toBe(item.answer);
    }
  });

  it('plays the name exchange in conversational order without repeating the interrupted question', () => {
    const task = exercises[9];
    if (task.kind !== 'order') throw new Error('Missing conversation');
    const lines = task.correct_order.map(index => task.items[index]);
    expect(lines).toEqual(['До́брий день!', 'Як вас зва́ти?', 'Мене́ зва́ти …', 'До поба́чення!']);
    for (const line of lines) expect(task.sounds?.[line]).toBe(Object.values(lesson.sounds).find(s => s.text === line)!.url);
  });

  it('gives both speakers their own reason for saying thanks before the farewell', () => {
    const blocks = lesson.parts.find(part => part.id === 'main-text')!.blocks;
    const turns = blocks.flatMap(block => 'table' in block ? block.table : []);
    const spoken = turns.map(([speaker, line]) => [speaker, parseProse(line, lesson.sounds)
      .flatMap(token => token.type === 'sound' ? [token.sound.text] : []).join(' ')]);
    expect(spoken.slice(-3)).toEqual([
      ['Editor', 'Дя́кую!'], ['Mariia', 'Ду́же дя́кую!'], ['Editor', 'Будь ла́ска. До поба́чення!'],
    ]);
  });
});
