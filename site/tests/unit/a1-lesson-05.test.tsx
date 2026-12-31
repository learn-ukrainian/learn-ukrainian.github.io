import { cleanup, fireEvent, render } from "@testing-library/react";
import Trial from "../../src/data/a1/lessons/lesson-05/Trial";
import { paths } from "../../src/data/a1/lessons/lesson-05/sounds";
import { describe, expect, it, afterEach } from 'vitest';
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

describe('The photo club', () => {
  afterEach(cleanup);

  function lessonPage() {
    return render(<Trial files={paths} sources={paths} />).container;
  }

  it('conceals the tram conversation until an answer, then gives the requested name and both voices', () => {
    const section = lessonPage().querySelector('#names')!;
    const question = section.querySelector('fieldset')!;
    const buttons = question.querySelectorAll('button.choice');
    expect(section.textContent).not.toContain('Мене́ зва́ти Рома́н.');
    expect(question.textContent).not.toContain('Roman');
    fireEvent.click(buttons[0]);
    expect(question.querySelector('[role=status]')?.textContent).toContain('Try again');
    expect(question.querySelector('[role=status]')?.textContent).toContain('Рома́н');
    expect(section.querySelectorAll('.dialogue .turn')).toHaveLength(5);
    expect(section.querySelector('.dialogue .turn .face')?.getAttribute('data-say')).toMatch(/tram-1\.mp3$/);
    fireEvent.click(buttons[1]);
    expect(question.querySelector('[role=status]')?.textContent).toContain('Correct');
  });

  it('keeps Olena’s introduction before the repeated name and the farewell in a separate take', () => {
    const exercise = lessonPage().querySelector('#ch .order')!;
    const choices = exercise.querySelectorAll('.choice');
    const choose = (indices: number[]) => indices.forEach(n => fireEvent.click(choices[n - 1]));
    choose([3,6,1,5,2]);
    expect(exercise.querySelector('.dialogue')).toBeNull();
    choose([4]);
    expect(exercise.querySelector('[role=status]')?.textContent).toContain('Try again');
    fireEvent.click([...exercise.querySelectorAll('button')].find(button => button.textContent === 'Reset')!);
    choose([3,5,1,6,2,4]);
    expect(exercise.querySelector('[role=status]')?.textContent).toContain('Correct');
    expect(exercise.querySelectorAll('.dialogue .turn')).toHaveLength(5);
    expect(exercise.querySelector('[data-say$="andrii-bye.mp3"]')).toBeTruthy();
  });

  it('marks the correct occurrence of a repeated vowel and keeps the stress hidden until selection', () => {
    const tasks = lessonPage().querySelectorAll('#stress fieldset');
    for (const [index, correct, wrong] of [[0,2,3], [2,0,1]]) {
      const exercise = tasks[index];
      const vowels = exercise.querySelectorAll('.choice');
      expect(exercise.textContent).not.toContain('\u0301');
      expect(vowels[correct].textContent).toBe(vowels[wrong].textContent);
      fireEvent.click(vowels[wrong]);
      expect(exercise.querySelector('[role=status]')?.textContent).toContain('Try again');
      expect(exercise.textContent).toContain('\u0301');
      fireEvent.click(vowels[correct]);
      expect(exercise.querySelector('[role=status]')?.textContent).toContain('Correct');
    }
  });

  it('reveals just the attempted dictation line and keeps the next handwritten answer secret', () => {
    const tasks = lessonPage().querySelectorAll('#notebook .dictation > div');
    const answer = tasks[2].querySelector('button[aria-expanded]')!;
    expect(tasks[2].textContent).not.toContain('чолові́к');
    fireEvent.click(answer);
    expect(tasks[2].querySelector('.joined svg')).toBeTruthy();
    expect(tasks[2].textContent).toContain('чолові́к');
    expect(tasks[3].querySelector('.joined')).toBeNull();
    expect(tasks[3].textContent).not.toContain('Украї́на');
  });

  it('offers all five host prompts without exposing the learner’s model answers', () => {
    const section = lessonPage().querySelector('#meeting .introduction')!;
    const prompts = [...section.querySelectorAll('button[aria-label="Play the prompt"]')];
    expect(prompts).toHaveLength(5);
    expect(prompts.every(button => !button.hasAttribute('data-say'))).toBe(true);
    expect(section.textContent).not.toContain('Я живу́');
  });

  it('offers the place phrase for в and leaves й readable without a dead play control', () => {
    const entries = [...lessonPage().querySelectorAll('#words li')];
    const find = (uk: string) => entries.find(item => item.querySelector('[lang=uk]')?.textContent === uk)!;
    expect(find('в').querySelector('button')?.getAttribute('data-say')).toMatch(/in-odesa\.mp3$/);
    expect(find('й').querySelector('button')).toBeNull();
    expect(find('й').textContent).toContain('and');
  });
});
