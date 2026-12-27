import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
import FillIn from '@site/src/components/FillIn';
import GroupSort from '@site/src/components/GroupSort';
import Order from '@site/src/components/Order';
import { chromeFacingBilingual } from '@site/src/lib/i18n/useChromeLocale';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-12/lesson';
import type { LessonBlock, LessonExercise } from '@site/src/trail-post/lesson/lesson';

afterEach(cleanup);

const blocks = lesson.parts.flatMap((part) => part.blocks);
const tasks = blocks.flatMap((block) => ('exercise' in block ? [block.exercise] : []));
function activity<K extends LessonExercise['kind']>(number: number, kind: K) {
  const task = tasks[number - 1];
  if (task?.kind !== kind) throw new Error(`Exercise ${number} must be ${kind}`);
  return task as Extract<LessonExercise, { kind: K }>;
}
const heardAt = (url: string | undefined) => Object.values(lesson.sounds).find((sound) => sound.url === url)?.text;

test('no instruction is cut off: the exercises show only what follows a dash after Ukrainian words', () => {
  for (const task of tasks) expect(chromeFacingBilingual(task.instruction, 'en')).toBe(task.instruction);
});

test('a country card cannot be paired with the answer of another country, or play another country’s name', () => {
  const task = activity(1, 'match');
  expect(Object.fromEntries(task.pairs!.map(({ left, right }) => [left, right]))).toEqual({
    'Кана́да': 'з Кана́ди', 'По́льща': 'з По́льщі', 'Украї́на': 'з Украї́ни',
    'Аме́рика': 'з Аме́рики', 'А́нглія': 'з А́нглії', 'Фра́нція': 'з Фра́нції',
  });
  for (const { left } of task.pairs!) expect(heardAt(task.sounds[left])).toBe(left);
});

test('sorting accepts each word in its own group only: a person is not a language, a country is not a person', () => {
  const task = activity(2, 'sort');
  const placed = Object.entries(task.groups).flatMap(([group, entries]) =>
    entries.map((entry) => [typeof entry === 'string' ? entry : entry.text, group]));
  expect(Object.fromEntries(placed)).toEqual({
    'Украї́на': 'a place', 'Кана́да': 'a place', 'украї́нець': 'a person', 'украї́нка': 'a person',
    'украї́нська': 'a language', 'англі́йська': 'a language',
  });
  render(<GroupSort {...task} englishOnly />);
  for (const [word] of placed) {
    expect(heardAt(task.sounds?.[word])).toBe(word);
    expect(screen.getByRole('button', { name: new RegExp(word) })).toBeTruthy();
  }
});

test('the two versions of a caption differ in one capital, and only the country keeps it', () => {
  const questions = activity(3, 'quiz').questions!;
  expect(questions).toHaveLength(4);
  for (const { options } of questions) {
    const [right, wrong] = [options.find((o) => o.correct)!.text, options.find((o) => !o.correct)!.text];
    expect(wrong).not.toBe(right);
    expect(wrong.toLowerCase()).toBe(right.toLowerCase());
    // After the first word a capital belongs to a place name alone.
    const inside = right.split(' ').slice(1).filter((word) => /^\p{Lu}/u.test(word));
    expect(inside).toEqual(right.includes('Украї́ни') ? ['Украї́ни.'] : []);
  }
});

test('a completed caption is the line that plays, so the voice cannot belong to the wrong person', () => {
  const items = activity(5, 'fill-in').items!;
  expect(items.map(({ sentence, answer }) => sentence.replace('___', answer))).toEqual([
    'Я з Кана́ди. Моя́ рі́дна мо́ва — англі́йська.',
    'Моя́ рі́дна мо́ва — украї́нська.',
    'Я украї́нка.',
    'Я вивча́ю украї́нську мо́ву.',
  ]);
  for (const { sentence, answer, sound, options, optionWhy } of items) {
    expect(sound?.text).toBe(sentence.replace('___', answer));
    expect(heardAt(sound?.url)).toBe(sound?.text);
    expect(optionWhy).toHaveLength(options!.length);
  }
  const { container } = render(<FillIn items={items} englishOnly />);
  const rows = [...container.querySelectorAll<HTMLElement>('[data-activity="fillin-question"]')];
  expect(rows).toHaveLength(4);
  // A person’s word in a line about a language is marked wrong, with the reason for that word.
  fireEvent.click(within(rows[0]).getByRole('button', { name: /украї́нка/ }));
  expect(rows[0].textContent).toContain('That word is for a person.');
});

test('the restored conversation is the one the learner read, and another order is refused', () => {
  const task = activity(8, 'order');
  const conversation = blocks.flatMap((block: LessonBlock) => ('table' in block ? block.table : []))
    .flatMap((row) => /^\{([\w-]+)\}$/.exec(row[1])?.[1] ?? [])
    .map((key) => lesson.sounds[key].text);
  const right = task.correct_order.map((index) => task.items[index]);
  expect(conversation.filter((text) => right.includes(text)).slice(0, 4)).toEqual(right);
  const { container } = render(<Order {...task} isUkrainian={false} />);
  const tap = (text: string) => fireEvent.click([...container.querySelectorAll('button')].find((b) => b.textContent?.includes(text))!);
  [...right].reverse().forEach(tap);
  fireEvent.click(screen.getByRole('button', { name: 'Check' }));
  expect(container.textContent).toContain('✗');
  cleanup();
  const again = render(<Order {...task} isUkrainian={false} />);
  for (const text of right) fireEvent.click([...again.container.querySelectorAll('button')].find((b) => b.textContent?.includes(text))!);
  fireEvent.click(screen.getByRole('button', { name: 'Check' }));
  expect(again.container.textContent).toContain('✓');
});

test('no computer voice says a single word or a line with a stressed и', () => {
  const made = Object.values(recordings).filter(({ source }) => source.startsWith('https://huggingface.co/'));
  expect(made.length).toBeGreaterThan(0);
  for (const { uk } of made) {
    expect(uk).toMatch(/\p{L}.* .*\p{L}/u);
    expect(uk).not.toContain('и́');
  }
});

test('Andrii’s lines stay in print: no woman’s voice speaks for him', () => {
  const his = ['Я украї́нець.', 'Моя́ рі́дна мо́ва — украї́нська.'];
  const rows = lesson.parts.find(({ id }) => id === 'caption')!.blocks.flatMap((block) => ('table' in block ? block.table : []));
  for (const text of his) expect(rows.map((row) => row[1])).toContain(`**${text}**`);
});

test('the credits name what the page plays: no unused recording and no joined line under a single source', () => {
  const page = JSON.stringify([lesson.cover, lesson.parts]);
  const played = Object.entries(lesson.sounds).filter(([key, { url }]) => page.includes(`{${key}}`) || page.includes(url)).map(([, { url }]) => url);
  expect(Object.keys(recordings).filter((key) => !played.includes(lesson.sounds[key]!.url))).toEqual([]);
  for (const key of ['olena-reply', 'nina-caption'] as const)
    expect(lesson.credits.text.join(' ')).not.toContain(recordings[key].uk.replace(/\.$/, ''));
});
