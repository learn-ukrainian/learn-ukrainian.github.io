import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
import { QuizQuestion } from '@site/src/components/Quiz';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-29/lesson';

const blocks = lesson.parts.flatMap(part => part.blocks);
const tasks = blocks.flatMap(block => 'exercise' in block ? [block.exercise] : []);
const quizzes = tasks.filter(task => task.kind === 'quiz');
const [report, eating, drinking, forms, cards] = quizzes;
const bare = (text: string) => text.replaceAll('\u0301', '');
const right = (options: { text: string; correct: boolean }[]) => options.filter(o => o.correct).map(o => bare(o.text));
const recording = (url: string) => recordings[url.split('/').pop()!.replace('.mp3', '') as keyof typeof recordings];
const said = (url: string) => bare(recording(url).uk);
const lines = Object.values(recordings).filter(({ voice }) => voice.startsWith('computer')).flatMap(({ uk }) => bare(uk).split(/(?<=[.?!])\s+|(?<=[а-яіїєґ]), (?=а )/));

// Written out by hand, so a slip in the lesson's own lists shows here.
const verbs: Record<string, [eat: string, drink: string]> = {
  я: ['їм', "п'ю"], ти: ['їси', "п'єш"], він: ['їсть', "п'є"], вона: ['їсть', "п'є"], ми: ['їмо', "п'ємо"], ви: ['їсте', "п'єте"], вони: ['їдять', "п'ють"],
  Марко: ['їсть', "п'є"], Олена: ['їсть', "п'є"], Кіт: ['їсть', "п'є"], Діти: ['їдять', "п'ють"],
};
const changes: Record<string, string> = { риба: 'рибу', каша: 'кашу', картопля: 'картоплю', курка: 'курку', вода: 'воду', кава: 'каву' };
const stays = ['салат', 'суп', 'рис', 'молоко', 'морозиво', 'чай', 'сік', 'компот', 'какао', 'борщ', 'макарони', 'вареники'];
afterEach(cleanup);

test('a verb form beside the wrong person teaches the wrong ending', () => {
  let seen = 0;
  for (const text of lines) for (const [person, both] of Object.entries(verbs)) {
    const found = text.match(new RegExp(`(?:^|А )${person} (?:що |не )?(ї[мсд][а-яіїє]*|п'[а-яіїє]+)`, 'i'));
    if (found) { expect(both, text).toContain(found[1]); seen += 1; }
  }
  expect(seen).toBeGreaterThanOrEqual(45);
});

test('a dictionary form after a verb of eating, or the accusative as subject, teaches the wrong case', () => {
  let objects = 0;
  for (const text of lines) {
    const parts = text.split(/(?<=[а-яіїєА-ЯІЇЄ'])\s+(?=(?:їм|їси|їсть|їмо|їсте|їдять|п'ю|п'єш|п'є|п'ємо|п'єте|п'ють|люблю|любиш|любить|люблять)(?=[\s.?!]))/);
    for (const [i, part] of parts.entries()) for (const [plain, object] of Object.entries(changes)) {
      const has = (word: string) => new RegExp(`(^|[\\s,])${word}(?=[\\s,.!?]|$)`, 'i').test(part);
      if (i > 0) { expect(has(plain), text).toBe(false); objects += Number(has(object)); }
      else if (!/^Каву, будь ласка/.test(text)) expect(has(object), text).toBe(false);
    }
  }
  expect(objects).toBeGreaterThanOrEqual(25);
});

test('a word in the wrong group marks a good answer wrong', () => {
  const groups = tasks.find(task => task.kind === 'sort')!.groups as Record<string, { text: string }[]>;
  const words = (name: string) => groups[name].map(o => bare(o.text));
  expect(words('It changes').sort()).toEqual(['вода', 'картопля', 'каша', 'курка', 'риба']);
  expect(words('It stays the same')).toHaveLength(5);
  for (const word of words('It stays the same')) expect(stays).toContain(word);
});

test('a second form that fits the person leaves the learner with two right answers', () => {
  for (const [quiz, column] of [[eating, 0], [drinking, 1]] as const) {
    expect(quiz.questions).toHaveLength(6);
    for (const q of quiz.questions!) {
      const person = bare(q.question).match(/\*\*(\S+) ___/)![1];
      const wanted = (verbs[person] ?? verbs[person.toLowerCase()])[column];
      expect(q.options.map(o => bare(o.text)).filter(text => text === wanted), q.question).toEqual(right(q.options));
      expect(q.options).toHaveLength(3);
    }
  }
});

test('an accusative for the subject, or a dictionary form for the food being eaten, is a wrong key', () => {
  expect(forms.questions).toHaveLength(6);
  for (const q of forms.questions!) {
    const eaten = /(їм|їмо|п'є) ___/.test(bare(q.question));
    const [plain, object] = Object.entries(changes).find(([word]) => q.options.some(o => bare(o.text).toLowerCase() === word))!;
    expect(q.options.map(o => bare(o.text).toLowerCase()).sort()).toEqual([plain, object].sort());
    expect(right(q.options)[0].toLowerCase(), q.question).toBe(eaten ? object : plain);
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
    const gap = bare(q.question).match(/\*\*(.*___.*)\*\*/);
    expect(q.sounds!.map(({ url }) => said(url))).toEqual([gap ? gap[1].replace('___', right(q.options)[0]) : right(q.options)[0]]);
  }
});

test('an answer that the call does not give sends the learner to the wrong plate', () => {
  expect(report.questions!.map(q => right(q.options)[0])).toEqual(['Марко їсть кашу.', "Олена п'є воду.", 'Кіт їсть рибу.', 'Каша дуже смачна!']);
  const call = lesson.parts.find(part => part.id === 'main-text')!.blocks.flatMap(block => 'table' in block ? block.table : []);
  const spoken = call.map(([, key]) => bare(recordings[key.slice(1, -1) as keyof typeof recordings].uk)).join(' ');
  for (const words of ['Марко їсть кашу', "Олена їсть салат і п'є воду", 'А кіт? Кіт? Він їсть рибу!', 'Каша смачна? Дуже смачна!']) expect(spoken).toContain(words);
});

test('a card that shows another meal than its key marks the right line wrong', () => {
  const shown: Record<string, RegExp> = { рибу: /fish/, воду: /water/, суп: /soup/, чай: /tea/, курку: /chicken/, рис: /rice/, сік: /juice/, кашу: /porridge/, каву: /coffee/, салат: /salad/ };
  expect(cards.questions).toHaveLength(3);
  for (const q of cards.questions!) for (const { text, correct } of q.options) {
    const things = bare(text).replace('.', '').split(' ').filter(word => word in shown);
    expect(things.length).toBeGreaterThanOrEqual(2);
    expect(things.every(word => shown[word].test(q.image!.alt)), text).toBe(correct);
  }
});

test('two people with one voice sound like one person on the phone', () => {
  const talks = blocks.flatMap(block => 'table' in block && !('head' in block) ? [block.table] : []).filter(rows => rows.every(row => row.length === 3));
  expect(talks).toHaveLength(2);
  for (const rows of talks) {
    const voices = new Map(rows.map(([who, key]) => [who, recordings[key.slice(1, -1) as keyof typeof recordings].voice]));
    expect(new Set(voices.values()).size).toBe(voices.size);
  }
});

test('a relative matched to the wrong photo teaches a wrong meaning', () => {
  const family: Record<string, string> = {
    'батьки': 'Bohdan and Mariia together, for Olena', 'сестра': 'Olena, for Marko', 'батько': 'Bohdan, for Olena and Marko',
    'дідусь': 'Ostap, for Olena', 'донька': 'Anna, for Petro and Olha', 'тітка': 'Olha, for Olena',
  };
  const { pairs } = tasks.find(task => task.kind === 'match')!;
  expect(Object.fromEntries(pairs!.map(({ left, right: photo }) => [bare(left), photo]))).toEqual(family);
});

test('a letter missing from a scrambled word makes it impossible to spell', () => {
  const { items } = tasks.find(task => task.kind === 'anagram')!;
  expect((items as { answer: string }[]).map(({ answer }) => answer)).toEqual(['картопля', 'вареник', 'курка']);
  for (const item of items as { scrambled: string; answer: string; sound: { url: string } }[]) {
    const letters = item.scrambled.split(' ');
    expect([...letters].sort()).toEqual([...item.answer].sort());
    expect(letters.join('')).not.toBe(item.answer);
    expect(said(item.sound.url)).toBe(item.answer);
  }
});

test('a familiar form to Hanna, or a polite one from her, teaches the wrong register', () => {
  const { exchanges } = tasks.find(task => task.kind === 'talk')!;
  expect(exchanges).toHaveLength(8);
  for (const { speaker, text, audioUrl } of exchanges as { speaker: string; text: string; audioUrl: string }[]) {
    expect(said(audioUrl)).toBe(bare(text));
    expect(` ${bare(text).toLowerCase()} `).not.toMatch(speaker === 'Hanna' ? /[\s](ви|їсте|п'єте|любите)[\s?.]/ : /[\s](ти|їси|п'єш|любиш)[\s?.]/);
  }
});
