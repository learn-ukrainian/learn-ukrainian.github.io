import { describe, expect, it } from 'vitest';
import { letterImage } from '../../src/components/letterStrokes';
import { numberExercises, parseProse } from '../../src/trail-post/lesson/lesson';
import { lesson, recordings } from '../../src/data/a1/lessons/lesson-05/lesson';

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
    const heard = sounds![0].text;
    expect(` ${heard.replace(/[.!?]/g, '')} `).toContain(` ${correct[0].text.replace(/[.!?]/g, '')} `);
    return [correct[0].text, heard];
  });
};

describe('At the magazine table', () => {
  it('keeps the request, question and thanks distinct when the learner changes roles', () => {
    const opening = exercises[0];
    if (opening.kind !== 'quiz') throw new Error('Missing opening scene');
    const [request, ...editor] = opening.questions!;
    expect(request.question).toContain('Повторі́ть, будь ла́ска.');
    expect(request.host).toBeUndefined();
    expect(request.sounds![0].text).toBe('Повторі́ть, будь ла́ска.');
    expect(editor.map(q => q.sounds![0].text)).toEqual(['Як вас зва́ти?', 'Дя́кую!']);
    for (const q of editor) expect(q.host?.url).toBe(q.sounds![0].url);
    for (const q of opening.questions!) {
      expect(q.options.map(o => o.text).join(' ')).not.toMatch(/[а-яіїєґ]/i);
    }
    expect(choices(11)).toEqual([
      ['Повторі́ть, будь ла́ска.', 'Повторі́ть, будь ла́ска.'], ['Марі́я', 'Мене́ зва́ти Марі́я.'], ['Ки́єві', 'Я живу́ в Ки́єві.'], ['Ду́же дя́кую!', 'Ду́же дя́кую!'],
    ]);
    expect(choices(12).map(([answer]) => answer)).toEqual(['дру́зі', 'журна́л', 'шко́ла', 'село́']);
  });

  it('keeps the label and the city in the sentence in the right gaps, even when both choices are offered', () => {
    const map = exercises[6];
    if (map.kind !== 'fill-in') throw new Error('Missing map practice');
    expect(map.items!.map(item => [item.answer, item.sound?.text])).toEqual([['Ки́їв', 'Ки́їв'], ['Ки́єві', 'Я живу́ в Ки́єві.']]);
    for (const item of map.items!) {
      expect(item.sound?.text).toBe(item.sentence.replace('___', item.answer));
      expect(item.options).toContain('Ки́їв');
      expect(item.options).toContain('Ки́єві');
      expect(item.optionWhy?.length).toBe(item.options?.length);
    }
  });

  it('keeps capitals on every letter card and never plays the map label for the city ending', () => {
    const find = exercises[2], pen = exercises[4];
    if (find.kind !== 'find' || pen.kind !== 'picture-to-letter') throw new Error('Missing letter practice');
    for (const letter of 'юєїчшж') {
      const row = find.rows.find(r => r.correctWords.includes(letter))!;
      expect(row, letter).toBeDefined();
      const letters = row.text.split(' ');
      expect(letters.filter(ch => ch === letter)).toHaveLength(1);
      if (letter === 'є') {
        expect(letters.join('')).toBe('Києві');
        expect(row.sound).toBeUndefined();
      } else expect(letters.join('')).toBe(row.sound!.text.replaceAll('́', '').replace('!', ''));
      const hand = pen.items!.find(item => item.answer === letter)!;
      expect(hand.emoji).toBe(letterImage(letter));
      expect(hand.sound).toEqual(row.sound);
    }
  });

  it('pairs each shuffled label with the correct numbered picture and letters', () => {
    const build = exercises[3];
    if (build.kind !== 'anagram') throw new Error('Missing picture labels');
    const gallery = lesson.parts.flatMap(part => part.blocks).find(block => 'pictures' in block);
    if (!gallery || !('pictures' in gallery)) throw new Error('Missing picture labels');
    expect(build.items!.map(item => item.hint)).toEqual(gallery.pictures.map(picture => picture.caption));
    for (const item of build.items!) {
      expect(item.scrambled.split(' ').sort()).toEqual([...bare(item.answer)].sort());
      expect(item.sound?.text).toBe(item.answer);
    }
  });

  it('plays the name exchange in conversational order without repeating the interrupted question', () => {
    const task = exercises[9];
    if (task.kind !== 'order') throw new Error('Missing conversation');
    const lines = task.correct_order.map(index => task.items[index]);
    expect(lines).toEqual(['До́брий день!', 'Як вас зва́ти?', 'Мене́ зва́ти Марі́я.', 'До поба́чення!']);
    for (const line of lines) expect(Object.values(lesson.sounds).filter(s => s.text === line).map(s => s.url)).toContain(task.sounds?.[line]);
  });

  it('cannot leave a line of the conversation silent, or give the editor and Mariia the same voice', () => {
    const voices: Record<string, string> = { Editor: 'computer-Zephyr', Mariia: 'computer-Leda' };
    const rows = lesson.parts.find(part => part.id === 'main-text')!.blocks.flatMap(block => 'table' in block ? block.table : []);
    expect(rows).toHaveLength(8);
    for (const [speaker, line] of rows) {
      const tokens = parseProse(line, lesson.sounds).filter(token => token.type !== 'text' || token.text.trim());
      expect(tokens.length).toBeGreaterThan(0);
      for (const token of tokens) {
        if (token.type !== 'sound') throw new Error(`Nobody says “${line}”`);
        const key = token.sound.url.split('/').at(-1)!.replace('.mp3', '') as keyof typeof recordings;
        expect(recordings[key].voice).toBe(voices[speaker]);
      }
    }
  });

  it('plays the short form у beside its own spelling, never beside в', () => {
    const rows = lesson.parts.find(part => part.id === 'words')!.blocks.flatMap(block => 'table' in block ? block.table : []);
    const [entry] = rows.find(([, meaning]) => meaning === 'in')!;
    const parts = parseProse(entry, lesson.sounds);
    expect(parts.flatMap(part => part.type === 'uk' ? [part.text] : [])).toEqual(['в']);
    expect(parts.flatMap(part => part.type === 'sound' ? [part.sound] : [])).toEqual([
      { text: 'у', url: '/audio/a1/lesson-01/vowel-u.mp3' },
    ]);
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
