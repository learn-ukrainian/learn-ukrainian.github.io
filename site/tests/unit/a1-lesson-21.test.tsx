import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
import { QuizQuestion } from '@site/src/components/Quiz';
import TypeWords from '@site/src/components/TypeWords';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-21/lesson';

const blocks = lesson.parts.flatMap(part => part.blocks);
const tasks = blocks.flatMap(block => 'exercise' in block ? [block.exercise] : []);
const quizzes = tasks.filter(task => task.kind === 'quiz');
const typed = tasks.filter(task => task.kind === 'type');
const bare = (text: string) => text.replaceAll('\u0301', '');
const right = (options: { text: string; correct: boolean }[]) => options.filter(o => o.correct).map(o => o.text);
// Written out by hand, so a slip in the lesson's own counting shows here.
const spoken: Record<number, string> = {
  1: 'один', 2: 'два', 3: 'три', 11: 'одинадцять', 12: 'дванадцять', 13: 'тринадцять', 14: 'чотирнадцять',
  15: "п'ятнадцять", 16: 'шістнадцять', 17: 'сімнадцять', 18: 'вісімнадцять', 19: "дев'ятнадцять", 20: 'двадцять',
  21: 'двадцять один', 22: 'двадцять два', 24: 'двадцять чотири', 25: "двадцять п'ять", 28: 'двадцять вісім',
  29: "двадцять дев'ять", 30: 'тридцять', 31: 'тридцять один', 40: 'сорок', 42: 'сорок два', 46: 'сорок шість',
  27: 'двадцять сім', 50: "п'ятдесят",
};
const said = (url: string) => bare(recordings[url.split('/').pop()!.replace('.mp3', '') as keyof typeof recordings].uk);
afterEach(cleanup);

test('a listening item keyed to another number than its recording marks a right answer wrong', () => {
  const [byEar, , ] = quizzes;
  const whole = quizzes[1];
  expect(byEar.questions!.map(q => +right(q.options)[0])).toEqual([20, 11, 13, 12, 30, 12]);
  for (const q of byEar.questions!) expect(said(q.host!.url!)).toBe(spoken[+right(q.options)[0]]);
  for (const q of whole.questions!) {
    expect(right(q.options).map(bare)).toEqual([said(q.host!.url!)]);
    // The unit is the same in all three, so only the ten decides.
    expect(new Set(q.options.map(o => o.text.split(' ')[1])).size).toBe(1);
    expect(new Set(q.options.map(o => o.text.split(' ')[0])).size).toBe(3);
  }
});

test('a figure or a number word beside the play button gives the answer away before the learner chooses', () => {
  for (const q of [...quizzes[0].questions!, ...quizzes[1].questions!]) {
    const shown = `${q.question} ${q.host!.label}`;
    expect(shown.replace(/^.*recording \d$/, '')).not.toMatch(/\d/);
    expect(shown).not.toMatch(/[а-яіїєґ]/i);
    expect(q.image).toBeUndefined();
  }
  for (const task of typed) for (const { prompt } of task.items) expect(prompt).toMatch(/^Word \d$/);
});

test('a wrong year form teaches 11 like 21 or 12 like 22', () => {
  const { groups, sounds } = tasks.find(task => task.kind === 'sort')!;
  const piles = Object.fromEntries(Object.entries(groups).map(([form, entries]) =>
    [bare(form), entries.map(entry => +(entry as { text: string }).text).sort((a, b) => a - b)]));
  expect(piles).toEqual({ рік: [21, 31], роки: [22, 24, 42], років: [11, 12, 13, 14] });
  for (const entry of Object.values(groups).flat() as { text: string; why: string }[]) {
    expect(said(sounds![entry.text])).toBe(spoken[+entry.text]);
    expect(bare(entry.why)).toContain(spoken[+entry.text]);
  }
  const notes = quizzes[2].questions!;
  expect(notes.map(q => bare(q.question.replace('___', right(q.options)[0])))).toEqual([
    'Мені двадцять один рік.', 'Мені двадцять два роки.', "Мені двадцять п'ять років."]);
});

test('every full age on the page keeps the year form of its last word', () => {
  const form = (text: string) => {
    const last = text.split(' ').at(-1)!;
    return last === 'один' ? 'рік' : ['два', 'три', 'чотири'].includes(last) ? 'роки' : 'років';
  };
  const all = bare(Object.values(recordings).map(({ uk }) => uk).join('\n') + JSON.stringify(blocks));
  const found = [...all.matchAll(/(?:мені|йому|їй) ([а-яіїє' ]+) (рік|роки|років)[.?]/gi)].filter(([, number]) => !/скільки/i.test(number));
  expect(found.length).toBeGreaterThanOrEqual(9);
  for (const [, number, year] of found) expect(year).toBe(form(number));
});

test('the year is silent until the choice, and then only a part of the answer is heard', () => {
  for (const q of quizzes[2].questions!) {
    const options = q.options.map(o => o.text);
    const { container, unmount } = render(<QuizQuestion {...q} options={options}
      correctIndex={q.options.findIndex(o => o.correct)} isUkrainian={false} />);
    expect(container.querySelector('[data-say]')).toBeNull();
    fireEvent.click(screen.getByText(right(q.options)[0]));
    expect(container.querySelector('[data-activity="quiz-feedback"]')?.getAttribute('data-correct')).toBe('true');
    // The first recording plays at once. It says the whole line with the right word in the gap.
    expect(said(container.querySelector('[data-say]')!.getAttribute('data-say')!)).toBe(
      bare(q.question.replace('___', right(q.options)[0])));
    unmount();
  }
});

test('all thirteen numbers are dictated once and can be typed with the keys on the page', () => {
  expect(typed.flatMap(task => task.items.map(item => item.answers[0])).sort()).toEqual(
    [11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 30, 40, 50].map(n => spoken[n]).sort());
  for (const task of typed) {
    const keys = new Set(task.rows.flat());
    for (const { answers, sound } of task.items) {
      expect([...answers[0]].filter(letter => !keys.has(letter))).toEqual([]);
      expect(said(sound!.url)).toBe(answers[0]);
    }
  }
  render(<TypeWords {...typed[1]} items={typed[1].items.slice(2, 3)} />);
  const press = (key: string) => fireEvent.click(screen.getByRole('button', { name: key }));
  for (const letter of 'пятдесят') press(letter);
  press('Check');
  expect(screen.getByRole('status').getAttribute('data-correct')).toBe('false');
});
