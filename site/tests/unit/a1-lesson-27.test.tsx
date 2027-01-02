import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
import { QuizQuestion } from '@site/src/components/Quiz';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-27/lesson';

const blocks = lesson.parts.flatMap(part => part.blocks);
const tasks = blocks.flatMap(block => 'exercise' in block ? [block.exercise] : []);
const quizzes = tasks.filter(task => task.kind === 'quiz');
const [scene, orders, captions, slips] = quizzes;
const bare = (text: string) => text.replaceAll('\u0301', '').replaceAll('\u00a0', ' ');
const right = (options: { text: string; correct: boolean }[]) => options.filter(o => o.correct).map(o => bare(o.text));
const recording = (url: string) => recordings[url.split('/').pop()!.replace('.mp3', '') as keyof typeof recordings];
const said = (url: string) => bare(recording(url).uk);
const talks = blocks.flatMap(block => 'table' in block && block.table.every(row => row.length === 3) ? [block.table] : []);
const spoken = (cell: string) => recordings[cell.slice(1, -1) as keyof typeof recordings];
afterEach(cleanup);

test('a dictionary form after з, без or in an order teaches the wrong form', () => {
  // Written out by hand, so a slip in the lesson's own lists shows here.
  let phrases = 0;
  for (const { uk } of Object.values(recordings)) for (const [, word, noun] of bare(uk).matchAll(/(?<![а-яіїєґ'])(з|без) ([а-яіїєґ']+)/gi)) {
    expect({ з: ['молоком', 'цукром'], без: ['молока', 'цукру'] }[word.toLowerCase() as 'з' | 'без'], uk).toContain(noun);
    phrases += 1;
  }
  expect(phrases).toBeGreaterThanOrEqual(20);
  for (const { uk } of Object.values(recordings)) if (/будь ласка/.test(bare(uk)) && !/^Ось/.test(uk)) expect(bare(uk)).not.toMatch(/(^|[ ,])(кава|вода)(?=[ ,.!?]|$)/i);
});

test('вода́ with its dictionary stress in an order, or a wrong stress on во́ду, is heard and learned', () => {
  const text = JSON.stringify(lesson.parts) + JSON.stringify(recordings);
  expect(text.match(/во\u0301ду/gi)!.length).toBeGreaterThanOrEqual(5);
  expect(text).not.toMatch(/воду(?!\p{L})|воду\u0301/iu);
});

test('an ending that does not agree with the drink marks a good answer wrong', () => {
  const gender: Record<string, string> = { чай: 'й', компот: 'й', сік: 'й', борщ: 'й', кава: 'а', вода: 'а', молоко: 'е', какао: 'е', пиво: 'е', вино: 'е' };
  const { groups } = tasks.find(task => task.kind === 'sort')!;
  const items = Object.entries(groups).flatMap(([form, words]) => (words as { text: string }[]).map(({ text }) => [bare(text), bare(form).slice(-1)]));
  expect(items).toHaveLength(9);
  for (const [word, ending] of items) expect(ending, word).toBe(gender[word]);
  let lines = 0;
  for (const { uk } of Object.values(recordings)) {
    const pair = /^(\S+) (?:дуже )?((?:гаряч|холодн|смачн)\S+?)[.!]$/.exec(bare(uk));
    if (pair) { expect(pair[2].slice(-1), uk).toBe(gender[pair[1].toLowerCase()]); lines += 1; }
  }
  expect(lines).toBeGreaterThanOrEqual(11);
});

test('a picture that shows other milk or sugar than the key sends the learner to the wrong form', () => {
  const clue: Record<string, RegExp> = { молоком: /coffee beside a small milk jug/, цукру: /tea\. .*crossed out/, молока: /coffee\. The small milk jug .*crossed out/, цукром: /tea beside two sugar cubes/, воду: /glass of water/ };
  expect(orders.questions!.map(q => right(q.options)[0])).toEqual(Object.keys(clue));
  for (const q of orders.questions!) expect(q.image!.alt).toMatch(clue[right(q.options)[0]]);
  const state: [RegExp, RegExp][] = [[/steam/, /гаряч|смачний/], [/ice/, /холодна/]];
  for (const q of captions.questions!) for (const [picture, line] of state) if (picture.test(q.image!.alt)) expect(right(q.options)[0]).toMatch(line);
});

test('an order card whose model names another drink teaches the wrong order', () => {
  const wanted = ['Каву з молоком, без цукру, будь ласка.', 'Воду, будь ласка.', 'Чай без цукру, будь ласка.'];
  const tray = [/light brown coffee\.$/, /glass of water\.$/, /glass of tea\.$/];
  const card = [/coffee, a milk jug and two sugar cubes that are crossed out/, /a glass of water/, /tea and two sugar cubes that are crossed out/];
  expect(slips.questions).toHaveLength(3);
  for (const [i, q] of slips.questions!.entries()) {
    expect(said(q.sounds![0].url)).toBe(wanted[i]);
    expect(q.image!.alt).toMatch(card[i]);
    expect((q.option_media![q.options.findIndex(o => o.correct)] as { alt: string }).alt).toMatch(tray[i]);
    // Before the learner speaks, only the greeting can be heard, and no Ukrainian order can be read.
    expect(said(q.host!.url!)).toBe('Добрий день!');
    expect(q.question + q.options.map(o => o.text).join() + q.image!.alt).not.toMatch(/\p{Script=Cyrillic}/u);
  }
});

test('a line spoken before the choice, or another line after it, gives a wrong answer sound', () => {
  for (const quiz of quizzes) for (const q of quiz.questions!) {
    const { container, unmount } = render(<QuizQuestion {...q} host={undefined} options={q.options.map(o => o.text)}
      correctIndex={q.options.findIndex(o => o.correct)} isUkrainian={false} />);
    expect(container.querySelectorAll('[data-say]').length).toBe(0);
    fireEvent.click(screen.getByText(q.options.find(o => o.correct)!.text));
    expect(container.querySelector('[data-activity="quiz-feedback"]')?.getAttribute('data-correct')).toBe('true');
    unmount();
    expect(q.optionWhy).toHaveLength(q.options.length);
    if (quiz === slips) continue; // the test above compares these with the cards
    const line = quiz === orders ? bare(q.question).replaceAll('**', '').replace('___', right(q.options)[0]) : right(q.options)[0];
    expect(q.sounds!.map(({ url }) => said(url))).toEqual([line]);
  }
});

test('an answer that differs from the conversation marks a careful reader wrong', () => {
  const main = lesson.parts.find(part => part.id === 'main-text')!.blocks.flatMap(block => 'table' in block ? block.table : []);
  const lines = main.map(([who, cell]) => `${who}: ${bare(spoken(cell).uk)}`);
  expect(lines).toHaveLength(10);
  expect(lines).toEqual(expect.arrayContaining(['Nina: З молоком, будь ласка.', 'Nina: Ні, дякую. Без цукру.', 'Barista: Ні, це компот. Він холодний і дуже смачний.', 'Barista: Ось, будь ласка. Кава дуже гаряча!']));
  expect(scene.questions!.map(q => right(q.options)[0])).toEqual(['Кава з молоком.', 'Без цукру.', 'Це компот.', 'Кава дуже гаряча!']);
});

test('two people with one voice sound like one person in a conversation', () => {
  const { exchanges } = tasks.find(task => task.kind === 'talk')!;
  const counter = (exchanges as { speaker: string; text: string; audioUrl: string }[]).map(({ speaker, text, audioUrl }) => {
    expect(said(audioUrl)).toBe(bare(text));
    return [speaker, recording(audioUrl).voice];
  });
  expect(talks.length).toBeGreaterThanOrEqual(8);
  for (const rows of [...talks.map(rows => rows.map(([who, cell]) => [who, spoken(cell).voice])), counter]) {
    const voices = new Map(rows as [string, string][]);
    expect(new Set(voices.values()).size, [...voices.keys()].join()).toBe(voices.size);
    for (const [who, voice] of rows) expect(voices.get(who), who).toBe(voice);
  }
});

test('one Ukrainian line with two English versions looks like two different lines', () => {
  const english = new Map<string, string>();
  for (const { uk, en } of Object.values(recordings)) {
    expect(english.get(uk) ?? en, uk).toBe(en);
    english.set(uk, en);
  }
});

test('a small word matched to another meaning is learned wrongly', () => {
  const meaning: Record<string, string> = { ось: 'here is', 'Сюди!': 'over here', 'Швидко!': 'quickly', 'Тихо!': 'quiet', вдома: 'at home', тільки: 'only' };
  const { pairs } = tasks.find(task => task.kind === 'match')!;
  expect(Object.fromEntries(pairs!.map(({ left, right: gloss }) => [bare(left), gloss]))).toEqual(meaning);
});

test('a letter missing from the keyboard or from a scrambled word makes the word impossible to spell', () => {
  const type = tasks.find(task => task.kind === 'type')!;
  const letters = new Set(type.rows.flat());
  for (const { answers, sound, prompt } of type.items) {
    expect([...answers[0]].filter(letter => !letters.has(letter)), answers[0]).toEqual([]);
    expect(said(sound!.url)).toBe(answers[0]);
    expect(prompt).not.toMatch(/\p{Script=Cyrillic}/u);
  }
  const { items } = tasks.find(task => task.kind === 'anagram')!;
  expect(items).toHaveLength(3);
  for (const item of items as { scrambled: string; answer: string; sound: { url: string } }[]) {
    const tiles = item.scrambled.split(' ');
    expect([...tiles].sort()).toEqual([...item.answer].sort());
    expect(tiles.join('')).not.toBe(item.answer);
    expect(said(item.sound.url)).toBe(item.answer);
  }
});
