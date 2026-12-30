import { describe, expect, it } from 'vitest';
import { letterImage } from '../../src/components/letterStrokes';
import { numberExercises, parseProse, soundsForEveryText } from '../../src/trail-post/lesson/lesson';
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
    expect(editor.map(q => q.sounds![0].text)).toEqual(['Як вас зва́ти?', 'Дя́кую! Ось журна́л.']);
    for (const q of editor) expect(q.host?.url).toBe(q.sounds![0].url);
    for (const q of opening.questions!) {
      expect(q.options.map(o => o.text).join(' ')).not.toMatch(/[а-яіїєґ]/i);
    }
    expect(choices(11)).toEqual([
      ['Повторі́ть, будь ла́ска.', 'До́брий день! Повторі́ть, будь ла́ска.'], ['Марі́я', 'Мене́ зва́ти Марі́я.'], ['Ки́єві', 'Я живу́ в Ки́єві.'], ['Ду́же дя́кую!', 'Ду́же дя́кую! До поба́чення!'],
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
        expect(row.sound?.text).toBe('Ки́єві');
        expect(row.sound?.url).toMatch(/lesson-05\/kyievi\.mp3$/);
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

  it('gives the editor’s greeting and leaves one card for each of the four lines after it', () => {
    const task = exercises[9];
    if (task.kind !== 'order') throw new Error('Missing conversation');
    const cards = task.correct_order.map(index => task.items[index]);
    expect(cards).toEqual(['До́брий день!', 'Мене́ зва́ти Іри́на. Як вас зва́ти?', 'Мене́ зва́ти Марі́я.', 'Ду́же приє́мно!']);
    const blocks = lesson.parts.find(part => part.id === 'main-text')!.blocks;
    const before = blocks[blocks.findIndex(block => 'exercise' in block && block.exercise === task) - 1];
    if (!('table' in before)) throw new Error('Missing first line');
    expect(before.table.map(([speaker]) => speaker)).toEqual(['Editor']);
    const given = parseProse(before.table[0][1], lesson.sounds).flatMap(token => token.type === 'sound' ? [token.sound.url] : []);
    const files = [...given, ...cards.map(card => task.sounds![card])];
    const said = files.map(file => recordings[file.split('/').at(-1)!.replace('.mp3', '') as keyof typeof recordings]);
    expect(said.map(({ voice }) => voice)).toEqual(['Gacrux', 'Achernar', 'Gacrux', 'Achernar', 'Gacrux'].map(name => 'computer-' + name));
    expect(said.map(({ uk }) => uk)).toEqual(['До́брий день!', ...cards]);
    expect(new Set(files).size).toBe(5);
    expect(task.conversation).toEqual({
      url: '/audio/a1/lesson-05/conversation-lesson-05-iryna.mp3', text: said.map(({ uk }) => uk).join(' '),
    });
  });

  it('gives each line at the table one recording in the voice of its speaker, then plays the whole scene last', () => {
    const voices: Record<string, string> = { Editor: 'computer-Gacrux', Mariia: 'computer-Achernar' };
    const tables = lesson.parts.find(part => part.id === 'main-text')!.blocks.filter(block => 'table' in block).slice(0, 3);
    const spoken = tables.flatMap(block => block.table).map(([speaker, line]) => {
      const tokens = parseProse(line, lesson.sounds, soundsForEveryText(lesson));
      if (tokens.length !== 1 || tokens[0].type !== 'sound') throw new Error(`“${line}” is not one recording`);
      const { text, url } = tokens[0].sound;
      expect(recordings[url.split('/').at(-1)!.replace('.mp3', '') as keyof typeof recordings].voice).toBe(voices[speaker]);
      return [speaker, text, url];
    });
    expect(spoken.map(([speaker, text]) => [speaker, text])).toEqual([
      ['Editor', 'До́брий день! Як вас зва́ти?'], ['Mariia', 'До́брий день! Повторі́ть, будь ла́ска.'],
      ['Editor', 'Як вас зва́ти?'], ['Mariia', 'Мене́ зва́ти Марі́я.'],
      ['Editor', 'Де ви живете́?'], ['Mariia', 'Я живу́ в Ки́єві.'],
      ['Editor', 'Дя́кую! Ось журна́л.'], ['Mariia', 'Ду́же дя́кую! До поба́чення!'],
      ['Editor', 'До поба́чення!'],
    ]);
    expect(new Set(spoken.map(([, , url]) => url)).size).toBe(9);
    expect(lesson.linesFirst).toBe(true);
    expect(tables.map(block => block.conversation)).toEqual([undefined, undefined, {
      url: '/audio/a1/lesson-05/conversation-lesson-05-magazine.mp3', text: spoken.map(([, text]) => text).join(' '),
    }]);
  });

  it('plays the short form у beside its own spelling, never beside в', () => {
    const rows = lesson.parts.find(part => part.id === 'words')!.blocks.flatMap(block => 'table' in block ? block.table : []);
    const [entry] = rows.find(([, meaning]) => meaning === 'in')!;
    const parts = parseProse(entry, lesson.sounds, soundsForEveryText(lesson));
    expect(parts.flatMap(part => part.type === 'uk' ? [part.text] : [])).toEqual(['в']);
    expect(parts.flatMap(part => part.type === 'sound' ? [part.sound] : [])).toEqual([
      { text: 'у', url: '/audio/a1/lesson-05/vowel-u.mp3' },
    ]);
  });
});
