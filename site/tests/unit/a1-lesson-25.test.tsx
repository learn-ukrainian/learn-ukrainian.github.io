import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
import { QuizQuestion } from '@site/src/components/Quiz';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-25/lesson';

const blocks = lesson.parts.flatMap(part => part.blocks);
const tasks = blocks.flatMap(block => 'exercise' in block ? [block.exercise] : []);
const quizzes = tasks.filter(task => task.kind === 'quiz');
const [answers, calls, couple, envelopes] = quizzes;
const bare = (text: string) => text.replaceAll('\u0301', '').replaceAll('\u00a0', ' ');
const right = (options: { text: string; correct: boolean }[]) => options.filter(o => o.correct).map(o => bare(o.text));
const recording = (url: string) => recordings[url.split('/').pop()!.replace('.mp3', '') as keyof typeof recordings];
const said = (url: string) => bare(recording(url).uk);

// Written out by hand, so a slip in the lesson's own lists shows here.
const vocative: Record<string, string> = { Олена: 'Олено', Мама: 'Мамо', Тато: 'Тату', Ніна: 'Ніно', Оксана: 'Оксано', Тарас: 'Тарасе' };
afterEach(cleanup);

test('a plain name in a call, or a call in a line about somebody, teaches the wrong form', () => {
  let called = 0;
  let named = 0;
  for (const { uk } of Object.values(recordings)) for (const part of bare(uk).split(/(?<=[.?!])\s+/)) {
    for (const [plain, call] of Object.entries(vocative)) {
      const isCall = new RegExp(`(^${call},|, (пане |пані )?${call}!|^пан[еі] ${call},)`, 'i').test(part);
      if (new RegExp(`(^|[ ,])${call}(?=[ ,.!?]|$)`, 'i').test(part)) { expect(isCall, part).toBe(true); called += 1; }
      if (new RegExp(`(^|[ ,])${plain}(?=[ ,.!?]|$)`, 'i').test(part)) { expect(part, part).not.toMatch(new RegExp(`(^${plain},|, ${plain}!)`)); named += 1; }
    }
    expect(part).not.toMatch(/пан [А-ЯІЇЄ][а-яіїє]+[ео][!,]|пане Тарас[!,.]|пан Тарасе/);
  }
  expect(called).toBeGreaterThanOrEqual(20);
  expect(named).toBeGreaterThanOrEqual(6);
});

test('a line in the wrong group marks a good answer wrong', () => {
  const sort = tasks.find(task => task.kind === 'sort')!;
  const groups = sort.groups as Record<string, { text: string; why: string }[]>;
  expect(groups['Calling the person'].map(o => bare(o.text).split(/[ ,]/)[0]).sort()).toEqual(['Мамо', 'Олено', 'Тату']);
  expect(groups['Talking about the person'].map(o => bare(o.text).split(/[ ,]/)[0]).sort()).toEqual(['Мама', 'Олена', 'Тато']);
});

test('a call to somebody else in the gap is a second good answer or a wrong key', () => {
  const wanted: [RegExp, string][] = [[/Nina sees her friend/, 'Олено'], [/her father/, 'Тату'], [/Mariia is still/, 'Мамо']];
  expect(calls.questions).toHaveLength(3);
  for (const [i, q] of calls.questions!.entries()) {
    expect(q.question).toMatch(wanted[i][0]);
    expect(right(q.options)).toEqual([wanted[i][1]]);
    // The plain form is heard in real calls too, so it is never offered as a mistake.
    for (const o of q.options) expect(Object.keys(vocative)).not.toContain(bare(o.text));
  }
});

test('an introduction where a greeting is asked for teaches the wrong moment', () => {
  expect(couple.questions).toHaveLength(4);
  for (const q of couple.questions!) {
    const person = q.question.match(/who (Taras|Oksana) is|hello to (Taras|Oksana)/)!;
    const [plain, title] = (person[1] ?? person[2]) === 'Taras' ? ['Тарас', 'пан'] : ['Оксана', 'пані'];
    const wanted = person[1] ? new RegExp(`^Це .* ${title} ${plain}\\.$`) : new RegExp(`^(Добрий день|Добридень), ${title === 'пан' ? 'пане' : 'пані'} ${vocative[plain]}!$`);
    expect(q.options.map(o => bare(o.text)).filter(text => wanted.test(text)), q.question).toEqual(right(q.options));
    expect(right(q.options)).toHaveLength(1);
  }
});

test('an envelope that shows another name than its key sends it to the wrong person', () => {
  const name: Record<string, string> = { Olena: 'Олено', Taras: 'Тарасе', Oksana: 'Оксано', Bohdan: 'Тату' };
  expect(envelopes.questions!.map(q => right(q.options)[0]).sort()).toEqual(Object.keys(name).sort());
  for (const q of envelopes.questions!) {
    const inside = Object.entries(name).filter(([, call]) => bare(q.image!.alt).includes(call)).map(([person]) => person);
    expect(inside, q.image!.alt).toEqual(right(q.options));
    expect(bare(q.image!.alt).replace(/\s+/g, ' ')).toContain(said(q.sounds![0].url));
  }
});

test('a line spoken before the choice, or another line after it, gives a wrong answer sound', () => {
  for (const quiz of quizzes) for (const q of quiz.questions!) {
    const { container, unmount } = render(<QuizQuestion {...q} options={q.options.map(o => o.text)}
      correctIndex={q.options.findIndex(o => o.correct)} isUkrainian={false} />);
    expect(container.querySelectorAll('[data-say]').length).toBe(0);
    fireEvent.click(screen.getByText(q.options.find(o => o.correct)!.text));
    expect(container.querySelector('[data-activity="quiz-feedback"]')?.getAttribute('data-correct')).toBe('true');
    unmount();
    if (quiz === envelopes) continue; // the test above compares these with the handwriting
    const line = quiz === calls ? bare(q.question).match(/\*\*(.+)\*\*/)![1].replace('___', right(q.options)[0]) : right(q.options)[0];
    expect(q.sounds!.map(({ url }) => said(url))).toEqual([line]);
  }
  expect(answers.questions!.map(q => right(q.options)[0])).toEqual(['Вони слухають.', 'Ми гуляємо разом.', 'Він зараз думає.']);
});

test('two people with one voice sound like one person in a conversation', () => {
  const tables = blocks.flatMap(block => 'table' in block && !('head' in block) ? [block.table] : []);
  const talks = tables.filter(rows => rows.every(row => row.length === 3));
  expect(talks.length).toBeGreaterThanOrEqual(7);
  for (const rows of talks) {
    const voices = new Map(rows.map(([who, key]) => [who, recordings[key.slice(1, -1) as keyof typeof recordings].voice]));
    expect(new Set(voices.values()).size, rows.map(([who]) => who).join()).toBe(voices.size);
  }
});

test('an order that differs from the printed conversation marks the right answer wrong', () => {
  const order = tasks.find(task => task.kind === 'order')!;
  const conversation = lesson.parts.find(part => part.id === 'main-text')!.blocks.flatMap(block => 'table' in block ? block.table : []);
  const spoken = conversation.map(([, key]) => bare(recordings[key.slice(1, -1) as keyof typeof recordings].uk));
  expect(order.correct_order!.map(i => bare(order.items![i] as string))).toEqual(spoken.slice(0, 4));
  expect(order.correct_order).not.toEqual([0, 1, 2, 3]);
});

test('a short word matched to another moment teaches a wrong meaning', () => {
  const clue: Record<string, RegExp> = {
    'тут': /already in the right place/, 'там': /far end of the street/, 'Сюди!': /wave somebody over/,
    'ось': /hold up the photo/, 'Швидко!': /three seconds left/, 'Тихо!': /children are singing/,
  };
  const { pairs } = tasks.find(task => task.kind === 'match')!;
  expect(pairs!.map(({ left }) => bare(left)).sort()).toEqual(Object.keys(clue).sort());
  for (const { left, right: moment } of pairs!) for (const [word, words] of Object.entries(clue)) expect(words.test(moment), moment).toBe(word === bare(left));
});

test('a letter missing from a scrambled word makes it impossible to spell', () => {
  const { items } = tasks.find(task => task.kind === 'anagram')!;
  expect(items).toHaveLength(4);
  for (const item of items as { scrambled: string; answer: string; sound: { url: string } }[]) {
    const letters = item.scrambled.split(' ');
    expect([...letters].sort()).toEqual([...item.answer].sort());
    expect(letters.join('')).not.toBe(item.answer);
    expect(said(item.sound.url)).toBe(item.answer);
  }
});

test('a last round without the calls leaves out what the title promises', () => {
  const { exchanges } = tasks.find(task => task.kind === 'talk')!;
  const lines = (exchanges as { speaker: string; text: string; audioUrl: string }[]).map(({ speaker, text, audioUrl }) => {
    expect(said(audioUrl)).toBe(bare(text));
    return `${speaker}: ${bare(text)}`;
  });
  expect(lines).toEqual(['Olena: Тату, ти де?', 'Bohdan: Я тут!', 'Olena: Тату, сюди! Швидко!', 'Bohdan: Зараз! Олено, а ти де?', 'Olena: Я тут!']);
});
