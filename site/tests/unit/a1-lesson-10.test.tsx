import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
import FillIn from '@site/src/components/FillIn';
import TypeWords from '@site/src/components/TypeWords';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-10/lesson';
import { parseProse, type LessonBlock, type LessonExercise } from '@site/src/trail-post/lesson/lesson';

afterEach(cleanup);

const blocks = lesson.parts.flatMap(part => part.blocks);
const tasks = blocks.flatMap(block => 'exercise' in block ? [block.exercise] : []);
function activity<K extends LessonExercise['kind']>(number: number, kind: K) {
  const task = tasks[number - 1];
  if (task?.kind !== kind) throw new Error(`Exercise ${number} must be ${kind}`);
  return task as Extract<LessonExercise, { kind: K }>;
}
const before = (number: number, wanted: (block: LessonBlock) => boolean) =>
  blocks.slice(0, blocks.findIndex(block => 'exercise' in block && block.exercise === tasks[number - 1])).filter(wanted).at(-1)!;
const said = (cell: string) => parseProse(cell, lesson.sounds).flatMap(token => token.type === 'sound' ? [token.sound.text] : []).join(' ');

test('matching a desk line replays the right turn and distinguishes a first name from a surname', () => {
  const { pairs, sounds } = activity(1, 'match');
  const meanings = [
    [/Як вас зва́ти/, /asks for a name/],
    [/Мене́ зва́ти О́льга/, /gives her first name/],
    [/^А прі́звище/, /asks for a surname/],
    [/^Ме́льник[.]$/, /gives her surname/],
    [/приє́мно/, /pleased to meet/],
  ] as const;
  expect(pairs).toHaveLength(meanings.length);
  for (const [words, meaning] of meanings) {
    const pair = pairs.find(({ left }) => words.test(left))!;
    expect(pair?.right).toMatch(meaning);
    const key = sounds![pair.left].split('/').pop()!.replace('.mp3', '');
    expect(recordings[key].uk).toBe(pair.left);
  }
});

test('each of the five lines asks for the word that its situation needs, and plays that whole line', () => {
  const scenes = before(3, block => 'table' in block);
  if (!('table' in scenes)) throw new Error('No scenes before exercise 3');
  const { items } = activity(3, 'fill-in');
  expect(scenes.table).toHaveLength(items.length);
  const wanted = [
    [/informal/, 'тебе́'], [/politely/, 'вас'], [/Olha introduces herself/, 'Мене́'],
    [/man in the photo/, 'Його́'], [/woman in the photo/, 'Її́'],
  ] as const;
  expect(items).toHaveLength(wanted.length);
  wanted.forEach(([scene, answer], i) => {
    expect(scenes.table[i][1]).toMatch(scene);
    expect(items[i].answer).toBe(answer);
    expect(items[i].sentence.replace('___', answer)).toBe(items[i].sound?.text);
  });
});

test('a wrong pronoun gets its own reason first and then the reason for the right one', () => {
  const item = activity(3, 'fill-in').items[3];
  const { container } = render(<FillIn items={[item]} englishOnly />);
  fireEvent.click(screen.getByRole('button', { name: 'Мене́' }));
  const feedback = container.textContent!;
  expect(feedback).toContain('The answer is: Його́');
  const wrong = item.optionWhy![item.options!.indexOf('Мене́')];
  const right = item.optionWhy![item.options!.indexOf('Його́')];
  expect(wrong).toMatch(/own name/);
  expect(right).toMatch(/Nazar/);
  expect(feedback).toContain(wrong);
  expect(feedback.indexOf(right)).toBeGreaterThan(feedback.indexOf(wrong));
});

test('the arrow on a badge points to the line the key names, on both layouts', () => {
  const firstNames = new Set<string>();
  const questions = activity(5, 'quiz').questions!;
  const layouts = new Set<string>();
  for (const { image, options } of questions) {
    const [, top, bottom, row] = /^Badge with (\S+) above (\S+)\. The arrow points to the (top|bottom) line\.$/.exec(image!.alt)!;
    expect([top, bottom]).toContain('Мельник');
    firstNames.add(top === 'Мельник' ? bottom : top);
    layouts.add(`${top} ${row}`);
    const marked = row === 'top' ? top : bottom;
    expect(options.find(option => option.correct)?.text).toBe(marked === 'Мельник' ? 'прі́звище' : 'ім’я́');
    const arrow = Number(/M2 (\d+)H22/.exec(decodeURIComponent(image!.src))![1]);
    const [first, second] = [...decodeURIComponent(image!.src).matchAll(/<text x="125" y="(\d+)"/g)].map(match => Number(match[1]) + 8);
    expect(Math.abs(arrow - (row === 'top' ? first : second))).toBeLessThan(Math.abs(arrow - (row === 'top' ? second : first)));
  }
  expect(firstNames).toEqual(new Set(['Ольга', 'Назар']));
  expect(layouts.size).toBe(4);
});

test('the ordered lines rebuild the first four turns of the conversation at the desk', () => {
  const table = lesson.parts.find(part => part.id === 'main-text')!.blocks.find(block => 'table' in block)!;
  if (!('table' in table)) throw new Error('No conversation');
  const { items, correct_order } = activity(7, 'order');
  expect(correct_order.map(index => items[index])).toEqual(table.table.slice(0, 4).map(row => said(row[1])));
});

test('each word by ear can be typed on the keyboard shown', () => {
  const task = activity(8, 'type');
  for (const item of task.items) {
    const { container, unmount } = render(<TypeWords items={[item]} rows={task.rows} />);
    for (const letter of item.answers[0]) fireEvent.click(screen.getByRole('button', { name: letter }));
    expect(container.querySelector('input')?.value ?? container.textContent).toContain(item.answers[0]);
    unmount();
  }
});

test('a goodbye that fits everyone cannot be marked wrong for a friend', () => {
  const task = activity(4, 'sort');
  const goodbyes = task.groups.Leaving.map(item => typeof item === 'string' ? item : item.text);
  const toFriend = activity(9, 'quiz').questions![0].options;
  expect(goodbyes).toContain('До поба́чення!');
  expect(toFriend.filter(option => goodbyes.includes(option.text)).map(option => option.correct)).toEqual([true]);
});

test('a computer-made voice reads no loose word without a reason in voices.tsv', () => {
  const reasons = readFileSync(resolve(__dirname, '../../../plans/a1-course/lessons/lesson-10/voices.tsv'), 'utf8').split('\n').map(row => row.split('\t')[0]);
  const loose = Object.entries(recordings).filter(([, { uk, voice }]) => voice.startsWith('computer-') && !/\s|[.?!]$/.test(uk)).map(([key]) => key);
  expect(loose.length).toBeGreaterThan(0);
  for (const key of loose) expect(reasons).toContain(key);
});

/** The rows of a table in which somebody speaks, each with the one recording that its button plays. */
const turns = (table: string[][]) => table.flatMap(([speaker, cell]) => {
  const spoken = /^\{([\w-]+)\}$/.exec(cell);
  return spoken ? [{ speaker, ...recordings[spoken[1]] }] : [];
});
const tables = blocks.flatMap(block => 'table' in block ? [block] : []);

test('in the whole lesson nobody changes the voice, and two people of one conversation never share one', () => {
  const cast: Record<string, RegExp> = { Olha: /^computer-voice_h5mqoljvmpq9$/, Nazar: /^computer-Achird$/, Partner: /^anna$/, You: /^computer-Puck$/ };
  const talks = tables.map(({ table }) => turns(table)).filter(talk => talk.length);
  expect(new Set(talks.flat().map(turn => turn.speaker))).toEqual(new Set(Object.keys(cast)));
  for (const [name, allowed] of Object.entries(cast)) {
    const voices = talks.flat().filter(turn => turn.speaker === name).map(turn => turn.voice);
    expect(new Set(voices).size).toBe(1);
    expect(voices[0]).toMatch(allowed);
  }
  for (const talk of talks) {
    expect(new Set(talk.map(({ voice }) => voice)).size).toBe(new Set(talk.map(({ speaker }) => speaker)).size);
  }
});

test('the button of a conversation cannot promise other lines or voices than its table shows', () => {
  const played = tables.filter(({ conversation }) => conversation);
  expect(lesson.linesFirst).toBe(true);
  expect(played).toHaveLength(1);
  expect(turns(played[0].table).map(turn => turn.speaker)).toEqual(['Nazar', 'Olha', 'Nazar', 'Olha', 'Nazar', 'Olha']);
  for (const { conversation, table } of played) {
    const talk = turns(table);
    expect(talk).toHaveLength(table.length);
    expect(conversation!.text).toBe(talk.map(({ uk }) => uk).join(' '));
    const take = recordings[/([\w-]+)\.mp3$/.exec(conversation!.url)![1]];
    expect(take.uk).toBe(conversation!.text);
    expect(take.voice).toBe([...new Set(talk.map(({ voice }) => voice))].join(' and '));
  }
});

test('in the exercise on the five lines Nazar asks in his own voice, not in that of the partner', () => {
  const heard = activity(3, 'fill-in').items.map(({ sound }) => recordings[/([\w-]+)\.mp3$/.exec(sound!.url)![1]].voice);
  const [partner, nazar] = heard;
  const own = (name: string) => tables.flatMap(({ table }) => turns(table)).find(({ speaker }) => speaker === name)!.voice;
  expect([partner, nazar]).toEqual([own('Partner'), own('Nazar')]);
});

test('a tile to tap cannot stay silent', () => {
  const matches = tasks.flatMap(task => task.kind === 'match' ? [task] : []);
  expect(matches).toHaveLength(2);
  for (const { pairs, sounds } of matches) expect(pairs.filter(({ left }) => !sounds?.[left])).toEqual([]);
});
