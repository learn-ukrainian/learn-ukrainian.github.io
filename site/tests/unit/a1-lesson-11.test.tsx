import { existsSync, readdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
import Quiz from '@site/src/components/Quiz';
import { exercises, lesson, recordings } from '@site/src/data/a1/lessons/lesson-11/lesson';
import { cities, twoPins } from '@site/src/data/a1/lessons/lesson-11/scenes';
import type { LessonExercise } from '@site/src/trail-post/lesson/lesson';

afterEach(cleanup);

const blocks = lesson.parts.flatMap((part) => part.blocks);
const tasks = blocks.flatMap((block) => ('exercise' in block ? [block.exercise] : []));
function only<K extends LessonExercise['kind']>(kind: K) {
  const found = tasks.filter((task) => task.kind === kind);
  if (found.length !== 1) throw new Error(`Expected one exercise of the kind ${kind}, found ${found.length}`);
  return found[0] as Extract<LessonExercise, { kind: K }>;
}
const bare = (text: string) => text.replaceAll('\u0301', '');
const right = (question: { options: { text: string; correct: boolean }[] }) =>
  question.options.filter((option) => option.correct).map((option) => bare(option.text));

test('a flag never gets the answer about home, and a round pin never the answer about origin', () => {
  const answers = exercises.pins.map((question) => {
    const asked = /arrow points to the (flag|round)/.exec(question.image!.alt)![1];
    const [flag] = /flag pin (?:stands in (\w+)|and a round pin both stand in (\w+))/.exec(question.image!.alt)!.slice(1).filter(Boolean);
    return [asked, flag, ...right(question)];
  });
  expect(answers).toEqual([
    ['flag', 'Canada', 'Я з Канади.'], ['round', 'Canada', 'Я живу в Києві.'],
    ['flag', 'Ukraine', 'Я з України.'], ['flag', 'Ukraine', 'Я з України.'],
  ]);
});

test('no label from the map is accepted as the answer after “from”', () => {
  for (const { left, right: phrase, why } of exercises.places) {
    expect(phrase).toMatch(/^з /);
    expect(phrase.slice(2)).not.toBe(left);
    expect(why).toContain(left);
    expect(why).toContain(phrase);
  }
  const labels = Object.values(recordings).map(({ uk }) => uk);
  for (const { answer, options, sentence, sound } of exercises.gaps) {
    expect(sentence.replace('___', answer)).toBe(sound.text);
    // One wrong choice is always the unchanged label: that is the mistake this exercise is about.
    expect(options[1]).not.toBe(answer);
    expect(labels).toContain(options[1]);
    expect(new Set(options).size).toBe(3);
  }
});

test('the reply to “where from” takes із after теж and зі before Львова, and з before a vowel', () => {
  const lines = Object.values(recordings).map(({ uk }) => bare(uk)).join(' ');
  expect(lines).toMatch(/теж із Німеччини/);
  expect(lines).toMatch(/зі Львова/);
  expect(lines).toMatch(/з Англії/);
  expect(lines).not.toMatch(/теж з |(?<![а-яіїєґ])(?:з|із) Львова|із Англії/);
});

test('a country that must be heard is played before the choice, by one speaker, and never named in the question', () => {
  const speakers = new Set<string>();
  for (const { host, options, question, sounds } of exercises.heard) {
    const answer = options.find((option) => option.correct)!.text;
    expect(host?.url).toBe(sounds[0].url);
    expect(sounds[0].text).toBe(answer);
    expect(question).not.toMatch(/Canada|Poland|England|France|[А-Яа-яіїєґ]/);
    for (const { text } of options) speakers.add(Object.values(recordings).find(({ uk }) => uk === text)!.voice);
  }
  expect(exercises.heard.map((question) => right(question)[0]).sort()).toEqual(['Англія', 'Канада', 'Польща', 'Франція']);
  expect([...speakers]).toEqual(['tohaomg']);
});

test('a friend is asked with ти, a stranger with ви and a place with its own question', () => {
  expect(exercises.desk.map((question) => right(question)[0])).toEqual(['Звідки ти?', 'Звідки ви?', 'Як називається це місто?']);
});

test('the restored conversation is the one in the main text, and the learner’s part is Nina’s', () => {
  const printed = lesson.parts.find((part) => part.id === 'main-text')!.blocks
    .flatMap((block) => ('table' in block ? block.table : [])).map(([, key]) => lesson.sounds[key.slice(1, -1)].text);
  const { correct_order, items, sounds } = only('order');
  expect(correct_order.map((index) => items[index])).toEqual(printed);
  expect(items).not.toEqual(printed);
  expect(Object.keys(sounds!).sort()).toEqual([...items].sort());
  const { exchanges } = only('talk');
  expect(exchanges!.map(({ text }) => text)).toEqual(printed);
  expect(exchanges!.map(({ speaker }) => speaker)).toEqual(['Olena', 'Nina', 'Olena', 'Nina']);
});

test('the map does not give away the name that Nina asks for', () => {
  expect(cities.svg).not.toContain('Львів');
  expect(cities.alt).not.toMatch(/Lviv/);
  expect(cities.svg).toContain('Київ');
  for (const name of ['Канада', 'Україна', 'Київ']) expect(twoPins.svg).toContain(name);
});

test('a scrambled word keeps exactly its own letters and is not already in order', () => {
  for (const { answer, scrambled, sound } of only('anagram').items!) {
    expect(scrambled.split(' ').sort()).toEqual([...answer].sort());
    expect(scrambled.replaceAll(' ', '')).not.toBe(answer);
    expect(bare(sound!.text)).toBe(answer);
  }
});

test('every recording of the lesson has its file, and no file is left without a word', () => {
  const folder = resolve(__dirname, '../../public/audio/a1');
  for (const { url } of Object.values(lesson.sounds)) expect(existsSync(resolve(folder, url.replace('/audio/a1/', ''))), url).toBe(true);
  const used = Object.values(lesson.sounds).map(({ url }) => url).filter((url) => url.includes('/lesson-11/')).map((url) => url.split('/').at(-1));
  expect(readdirSync(resolve(folder, 'lesson-11')).sort()).toEqual([...used].sort());
});

test('a computer voice reads only whole sentences, never a loose word', () => {
  const made = Object.values(recordings).filter(({ voice }) => voice.startsWith('computer-'));
  expect(made.length).toBeGreaterThan(0);
  for (const { uk } of made) expect(uk).toMatch(/^\p{Lu}.*[.?!]$/u);
});

test('a wrong pin line is refused with its own reason, and the right one is accepted', () => {
  const [question] = exercises.pins;
  const { container } = render(<Quiz questions={[question]} englishOnly />);
  fireEvent.click(screen.getByRole('button', { name: /Украї́ни/ }));
  expect(container.textContent).toContain(question.optionWhy[2]);
  expect(container.textContent).not.toContain('Correct!');
  cleanup();
  const second = render(<Quiz questions={[question]} englishOnly />);
  fireEvent.click(screen.getByRole('button', { name: /Кана́ди/ }));
  expect(second.container.textContent).toContain(question.optionWhy[0]);
});

test('a right answer that is or completes a Ukrainian sentence plays that whole sentence', () => {
  const plain = (text: string) => text.replaceAll('\u0301', '').replace(/[.]$/, '');
  let checked = 0;
  for (const block of lesson.parts.flatMap((part) => part.blocks)) {
    if (!('exercise' in block) || block.exercise.kind !== 'quiz') continue;
    for (const { question, options, sounds } of block.exercise.questions!) {
      const right = options.find((option) => option.correct)!.text;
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
  for (const block of lesson.parts.flatMap((part) => part.blocks)) {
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
    const all = [...voices.values()].flatMap((set) => [...set]);
    expect(all).toHaveLength(voices.size);
    expect(new Set(all).size).toBe(voices.size);
    for (const name of ['Andrii', 'Friend']) if (voices.has(name)) expect([...voices.get(name)!]).toEqual(['computer-Puck']);
  }
  expect(conversations).toBeGreaterThan(0);
});

test('a right pair of country and answer plays the whole line of that answer', () => {
  const task = tasks.find((one) => one.kind === 'match' && 'whole' in one) as Extract<LessonExercise, { kind: 'match' }>;
  for (const { right } of task.pairs) {
    const played = Object.values(lesson.sounds).find(({ url }) => url === task.whole![right]);
    expect(played?.text).toBe(`Я ${right}.`);
  }
});
