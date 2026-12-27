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

test('a moved poster cannot leave its old letter in the matching key', () => {
  const posters = before(1, block => 'pictures' in block);
  if (!('pictures' in posters)) throw new Error('No posters before exercise 1');
  const shown: Record<string, RegExp> = {
    'метро́': /letter М/, 'рестора́н': /plate/, 'чолові́к': /Andrii/, 'жі́нка': /Olena/, 'Украї́на': /flag/, 'мо́ре': /boat/,
  };
  const pairs = activity(1, 'match').pairs;
  expect(pairs.map(pair => pair.left).sort()).toEqual(Object.keys(shown).sort());
  for (const { left, right } of pairs) expect(posters.pictures.find(poster => poster.caption === `Poster ${right}`)?.alt).toMatch(shown[left]);
});

test('the two identical questions cannot swap places and give the friend the polite form', () => {
  const scenes = before(3, block => 'table' in block);
  if (!('table' in scenes)) throw new Error('No scenes before exercise 3');
  const { items } = activity(3, 'fill-in');
  expect(scenes.table).toHaveLength(items.length);
  const wanted = [[/agreed to be informal/, 'тебе́'], [/never seen/, 'вас'], [/Nina says who she is/, 'Мене́'], [/who the man/, 'Його́']] as const;
  wanted.forEach(([scene, answer], i) => {
    expect(scenes.table[i][1]).toMatch(scene);
    expect(items[i].answer).toBe(answer);
  });
  expect(items[0].sentence).toBe(items[1].sentence);
});

test('a wrong pronoun gets its own reason first and then the reason for the right one', () => {
  const item = activity(3, 'fill-in').items[3];
  const { container } = render(<FillIn items={[item]} englishOnly />);
  fireEvent.click(screen.getByRole('button', { name: 'Мене́' }));
  expect(container.textContent).toMatch(/The answer is: Його́.*Here Olena is giving the man’s name\..*Olena is telling Nina his name\./);
});

test('the arrow on a badge points to the line the key names, on both layouts', () => {
  const surnames = ['Коваленко', 'Мельник'];
  const questions = activity(5, 'quiz').questions!;
  const layouts = new Set<string>();
  for (const { image, options } of questions) {
    const [, top, bottom, row] = /^Badge with (\S+) above (\S+)\. The arrow points to the (top|bottom) line\.$/.exec(image!.alt)!;
    layouts.add(`${top} ${row}`);
    const marked = row === 'top' ? top : bottom;
    expect(options.find(option => option.correct)?.text).toBe(surnames.includes(marked) ? 'прі́звище' : 'ім’я́');
    const arrow = Number(/M2 (\d+)H22/.exec(decodeURIComponent(image!.src))![1]);
    const [first, second] = [...decodeURIComponent(image!.src).matchAll(/<text x="125" y="(\d+)"/g)].map(match => Number(match[1]) + 8);
    expect(Math.abs(arrow - (row === 'top' ? first : second))).toBeLessThan(Math.abs(arrow - (row === 'top' ? second : first)));
  }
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

test('a computer-made voice reads whole sentences, never a loose word', () => {
  const lines = Object.values(recordings).filter(({ voice }) => voice.startsWith('computer-'));
  expect(lines.length).toBeGreaterThan(0);
  for (const { uk } of lines) expect(uk).toMatch(/^\p{Lu}.*[.?!]$/u);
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

test('a matching exercise cannot promise a sound for a line that stands in print', () => {
  const matches = tasks.flatMap(task => task.kind === 'match' ? [task] : []);
  expect(matches).toHaveLength(2);
  const silent = matches.map(task => task.pairs.filter(pair => !task.sounds[pair.left]).map(pair => pair.left));
  expect(silent).toEqual([[], ['Її́ зва́ти Оле́на.']]);
  for (const [i, task] of matches.entries()) if (silent[i].length) expect(task.instruction).not.toMatch(/hear|listen/i);
});
