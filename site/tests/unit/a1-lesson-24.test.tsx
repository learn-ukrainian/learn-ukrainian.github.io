import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
import { QuizQuestion } from '@site/src/components/Quiz';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-24/lesson';

const blocks = lesson.parts.flatMap(part => part.blocks);
const tasks = blocks.flatMap(block => 'exercise' in block ? [block.exercise] : []);
const quizzes = tasks.filter(task => task.kind === 'quiz');
const matches = tasks.filter(task => task.kind === 'match');
const [family, forms, whose, captions] = quizzes;
const bare = (text: string) => text.replaceAll('\u0301', '').replaceAll('\u00a0', ' ');
const right = (options: { text: string; correct: boolean }[]) => options.filter(o => o.correct).map(o => bare(o.text));
const said = (url: string) => bare(recordings[url.split('/').pop()!.replace('.mp3', '') as keyof typeof recordings].uk);

// Written out by hand, so a slip in the lesson's own lists shows here.
const endings: Record<string, string> = { Я: 'ю', Ти: 'єш', Він: 'є', Вона: 'є', Ми: 'ємо', Ви: 'єте', Вони: 'ють' };
const oneSubject: Record<string, string> = { Тато: 'Він', Марко: 'Він', Діти: 'Вони' };

/** Who may be named by the line under a picture: the bubble decides, never the question alone. */
function pronoun(alt: string) {
  const asks = alt.includes('It holds a question mark');
  const inside = alt.includes('The speech bubble is Olena’s, inside the photo');
  if (alt.includes('A ring marks Marko and Sofiia')) return asks ? 'Ви' : 'Вони';
  if (alt.includes('Olena, Marko and Sofiia are reading one book')) return inside ? 'Ми' : asks ? 'Ви' : 'Вони';
  if (alt.includes('Olena is reading a book alone')) return inside ? 'Я' : asks ? 'Ти' : 'Вона';
  return asks ? 'Ви' : 'Він';
}
afterEach(cleanup);

test('a verb ending that belongs to another person teaches a wrong form', () => {
  let found = 0;
  for (const { uk } of Object.values(recordings)) for (const part of bare(uk).split(/[.?!,]\s*/)) {
    const [, subject, ending] = part.match(/(?:^|а |Ні, )(я|Я|Ти|Він|Вона|Ми|Ви|Вони|Тато|Марко|діти)(?: зараз)? (?:чита|слуха|дума|малю|гуля)([а-яєїі]+)/) ?? [];
    if (!subject) continue;
    const person = subject === 'я' ? 'Я' : subject === 'діти' ? 'Вони' : oneSubject[subject] ?? subject;
    expect(ending, part).toBe(endings[person]);
    found += 1;
  }
  expect(found).toBeGreaterThanOrEqual(19);
  expect(['q-dad', 'here-you', 'q-they'].map(key => bare(recordings[key as keyof typeof recordings].uk)))
    .toEqual(['Що робить тато?', 'А тут що ви робите?', 'Що вони роблять?']);
});

test('a bubble in the wrong place makes the only right form false', () => {
  expect(forms.questions).toHaveLength(6);
  for (const q of forms.questions!) {
    const person = pronoun(q.image!.alt);
    expect(bare(q.question), q.image!.alt).toMatch(new RegExp(`${person} ___[.?]$`));
    expect(right(q.options)).toEqual([`чита${endings[person]}`]);
  }
  for (const q of [...whose.questions!, ...captions.questions!]) {
    const person = pronoun(q.image!.alt);
    expect(right(q.options)).toHaveLength(1);
    expect(right(q.options)[0].split(' ')[0], q.image!.alt).toBe(person);
  }
});

test('a second line that also fits the picture leaves a caption without one answer', () => {
  for (const q of [...whose.questions!, ...captions.questions!]) {
    const person = pronoun(q.image!.alt);
    const listeners = q.image!.alt.includes('A ring marks');
    // «Ні, я слухаю» is about the speaker, who listens in none of these pictures.
    const fits = q.options.map(o => bare(o.text)).filter(text =>
      text.startsWith(`${person} `) && text.includes('слуха') === listeners);
    expect(fits).toEqual(right(q.options));
    expect(new Set(q.options.map(o => o.text)).size).toBe(q.options.length);
  }
});

test('a line spoken before the choice, or another line after it, gives a wrong answer sound', () => {
  for (const quiz of quizzes) for (const q of quiz.questions!) {
    const heard = q.host !== undefined;
    const { container, unmount } = render(<QuizQuestion {...q} options={q.options.map(o => o.text)}
      correctIndex={q.options.findIndex(o => o.correct)} isUkrainian={false} />);
    expect(container.querySelectorAll('[data-say]').length).toBe(0);
    fireEvent.click(screen.getByText(q.options.find(o => o.correct)!.text));
    expect(container.querySelector('[data-activity="quiz-feedback"]')?.getAttribute('data-correct')).toBe('true');
    unmount();
    if (heard) continue;
    const whole = quiz === forms ? bare(q.question).replace(/^.*[.,] (?=\S+ ___)/, '').replace('___', right(q.options)[0]) : right(q.options)[0];
    expect(q.sounds!.map(({ url }) => said(url))).toEqual([whole]);
  }
});

test('an age printed beside its recording, or the wrong recording, spoils the listening questions', () => {
  const ages: Record<string, [string, string]> = { Bohdan: ['50', "п'ятдесят"], Maksym: ['20', 'двадцять'] };
  const heard = family.questions!.filter(q => q.host);
  expect(heard).toHaveLength(2);
  for (const q of heard) {
    const [age, word] = ages[q.question.match(/How old is (\w+)/)![1]];
    expect(right(q.options)).toEqual([age]);
    expect(said(q.host!.url!)).toBe(word);
    expect(`${q.question} ${q.host!.label}`).not.toMatch(/\d|[а-яіїєґ]/i);
  }
});

test('an order that differs from the printed conversation marks the right answer wrong', () => {
  const order = tasks.find(task => task.kind === 'order')!;
  const conversation = lesson.parts.find(part => part.id === 'main-text')!.blocks.flatMap(block => 'table' in block ? block.table : []);
  const spoken = conversation.map(([, key]) => bare(recordings[key.slice(1, -1) as keyof typeof recordings].uk));
  expect(order.correct_order!.map(i => bare(order.items![i] as string))).toEqual(spoken.slice(0, 4));
  expect(order.correct_order).not.toEqual([0, 1, 2, 3]);
});

test('a verb matched to another moment teaches a wrong meaning', () => {
  const clue: Record<string, RegExp> = {
    робити: /Mariia wonders/, думати: /Denys can’t decide/, малювати: /Marko has a pencil/, гуляти: /in the park/,
    повторити: /say that again/, запитати: /ask a question/, сказати: /tell me/, казати: /Go ahead/, читати: /Please read/, слухати: /Please listen/,
  };
  const pairs = matches.flatMap(task => task.pairs!);
  expect(pairs.map(({ left }) => bare(left)).sort()).toEqual(Object.keys(clue).sort());
  for (const { left, right: moment } of pairs) for (const [verb, words] of Object.entries(clue)) expect(words.test(moment)).toBe(verb === bare(left));
});

test('a letter missing from a scrambled word makes it impossible to spell', () => {
  const { items } = tasks.find(task => task.kind === 'anagram')!;
  for (const item of items as { scrambled: string; answer: string; hint: string; sound?: { url: string } }[]) {
    const letters = item.scrambled.split(' ');
    expect([...letters].sort()).toEqual([...item.answer].sort());
    expect(letters.join('')).not.toBe(item.answer);
    if (item.sound) expect(said(item.sound.url)).toBe(item.answer);
  }
});

test('a reply about another person breaks the closing conversation', () => {
  const { exchanges } = tasks.find(task => task.kind === 'talk')!;
  const lines = (exchanges as { speaker: string; text: string; audioUrl: string }[]).map(({ speaker, text, audioUrl }) => {
    expect(said(audioUrl)).toBe(bare(text));
    return `${speaker}: ${bare(text)}`;
  });
  expect(lines).toEqual(['Nina: Що робить тато?', 'Olena: Тато читає.', 'Nina: Що вони роблять?', 'Olena: Вони слухають.', 'Nina: Ти читаєш?', 'Olena: Ні, я слухаю.']);
});

test('a word without its reader, or with the wrong one, gives a false credit', () => {
  const readers: Record<string, string> = { anna: 'Anna Ohoiko', halia: 'Halia Raptova', 'computer-Leda': 'Leda' };
  const words = Object.values(recordings).filter(({ uk }) => !uk.includes(' '));
  const credits = lesson.credits!.text.map(text => ({ text, named: [...text.matchAll(/\[([а-яіїєґ'\u0301]+)\]|\*\*([а-яіїєґ'\u0301]+)\*\*/gi)].map(m => m[1] ?? m[2]) }));
  for (const { uk, voice } of words) {
    const naming = credits.filter(({ named }) => named.includes(uk));
    expect(naming, uk).toHaveLength(1);
    expect(naming[0].text, uk).toContain(readers[voice]);
  }
  expect(credits.flatMap(({ named }) => named).sort()).toEqual(words.map(({ uk }) => uk).sort());
});
