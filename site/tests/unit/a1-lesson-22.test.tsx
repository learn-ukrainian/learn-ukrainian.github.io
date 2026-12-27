import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
import { QuizQuestion } from '@site/src/components/Quiz';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-22/lesson';

const blocks = lesson.parts.flatMap(part => part.blocks);
const tasks = blocks.flatMap(block => 'exercise' in block ? [block.exercise] : []);
const quizzes = tasks.filter(task => task.kind === 'quiz');
const matches = tasks.filter(task => task.kind === 'match');
const bare = (text: string) => text.replaceAll('\u0301', '');
const right = (options: { text: string; correct: boolean }[]) => options.filter(o => o.correct).map(o => bare(o.text));
const said = (url: string) => bare(recordings[url.split('/').pop()!.replace('.mp3', '') as keyof typeof recordings].uk);
const drawing = (src: string) => decodeURIComponent(src);
const [ringed, endings, byHand, byEar, who] = quizzes;
// Written out by hand, so a slip in the lesson's own table shows here.
const spoken: Record<number, string> = {
  11: 'одинадцять', 12: 'дванадцять', 13: 'тринадцять', 14: 'чотирнадцять', 15: "п'ятнадцять", 16: 'шістнадцять',
  17: 'сімнадцять', 18: 'вісімнадцять', 19: "дев'ятнадцять", 30: 'тридцять',
};
afterEach(cleanup);

test('an age matched to another person than the card marks a right answer wrong', () => {
  const ages: Record<string, number> = { Marko: 11, Anna: 12, Denys: 15, Olena: 18 };
  expect(matches[0].pairs).toHaveLength(4);
  for (const { left, right: name } of matches[0].pairs) expect(bare(left)).toBe(spoken[ages[name]]);
  const cards = blocks.flatMap(block => 'scene' in block && 'svg' in block.scene ? [block.scene.svg] : [])
    .find(svg => svg.includes('Denys'))!;
  const shown = cards.replace(/<[^>]*>/g, ' ').trim().split(/\s+/);
  for (const [name, age] of Object.entries(ages)) {
    expect(shown.filter(word => word === name || word === String(age))).toHaveLength(2);
    expect(Math.abs(shown.indexOf(name) - shown.indexOf(String(age)))).toBe(1);
  }
});

test('an adjective that disagrees with its noun teaches the wrong ending', () => {
  const last: Record<string, string> = { він: 'й', вона: 'а', борода: 'а', волосся: 'е', воно: 'е', вхід: 'й', очі: 'і' };
  const adjective = /^(?:не )?(?:також )?((?:висок|чорн|коротк|довг|темн|світл|маленьк)(?:ий|а|е|і))$/;
  let found = 0;
  for (const { uk } of Object.values(recordings)) for (const sentence of bare(uk).toLowerCase().split(/[.?!]\s*/)) {
    const [, noun, rest] = sentence.match(/^(?:його |її )?(він|вона|борода|волосся|воно|вхід|очі) (.+)$/) ?? [];
    if (!noun) continue;
    const form = rest.match(adjective)?.[1];
    expect(form, sentence).toBeDefined();
    expect(form!.at(-1), sentence).toBe(last[noun]);
    found += 1;
  }
  expect(found).toBeGreaterThanOrEqual(18);
  expect(endings.questions!.map(q => bare(q.question).replace('___', right(q.options)[0]))).toEqual([
    'Він високий.', 'Вона висока.', 'Його волосся чорне.', 'Його борода довга.']);
});

test('options with different stems let the learner choose by meaning and skip the ending', () => {
  for (const q of endings.questions!) {
    const stems = new Set(q.options.map(o => bare(o.text).replace(/(ий|а|е)$/, '')));
    expect(stems.size).toBe(1);
    expect(new Set(q.options.map(o => o.text)).size).toBe(q.options.length);
  }
});

test('a number beside the play button, or a recording of another number, spoils the listening task', () => {
  expect(byEar.questions!.map(q => +right(q.options)[0]).sort()).toEqual([13, 14, 16, 17, 19, 30]);
  for (const q of byEar.questions!) {
    expect(said(q.host!.url!)).toBe(spoken[+right(q.options)[0]]);
    expect(`${q.question} ${q.host!.label}`.replace(/Recording \d$/, '')).not.toMatch(/\d|[а-яіїєґ]/i);
    expect(q.image).toBeUndefined();
    q.options.forEach((o, i) => expect(bare(q.optionWhy![i])).toBe(`${o.text} is ${spoken[+o.text]}.`));
  }
});

test('a caption that fits two heads, or none, leaves the reader without one answer', () => {
  const fits: Record<string, RegExp> = { довге: /below the shoulders/, коротке: /cropped/, світле: /fair/, темне: /dark/ };
  expect(byHand.questions!.map(q => right(q.options)[0])).toEqual(['C', 'B', 'A', 'C']);
  for (const q of byHand.questions!) {
    const word = q.image!.alt.match(/волосся ([а-яі]+)\./)![1];
    const heads = [...q.image!.alt.matchAll(/([ABC]) has ([^.]+)\./g)].filter(([, , look]) => fits[word].test(look));
    expect(heads.map(([, letter]) => letter)).toEqual(right(q.options));
    // The page says the caption aloud only after the choice, and it says the same words.
    expect(said(q.sounds![0].url).toLowerCase()).toBe(`волосся ${word}.`);
  }
});

test('a ring round the wrong person makes the only right line false', () => {
  const x = (q: (typeof ringed.questions & {})[number]) => +drawing(q.image!.src).match(/<circle cx="(\d+)"[^>]*fill="none"[^>]*stroke="#fff84d"/)![1];
  const [father, brother, wife] = ringed.questions!;
  expect(right(father.options)).toEqual(['Його волосся чорне.']);
  expect(right(brother.options)).toEqual(['Очі світлі.']);
  expect(right(wife.options)).toEqual(['Вона висока.']);
  // Andrii stands on the left and Bohdan on the right in both pictures.
  expect(x(brother)).toBeLessThan(x(father));
  expect(brother.image!.alt).toMatch(/on the left has cropped dark hair and light eyes.*ring marks the man on the left/);
  expect(father.image!.alt).toMatch(/on the right has black hair.*ring marks the man on the right/);
});

test('a line spoken before the choice, or a reply other than the right line, gives a wrong answer sound', () => {
  for (const quiz of [ringed, endings, byHand, who]) for (const q of quiz.questions!) {
    const options = q.options.map(o => o.text);
    const { container, unmount } = render(<QuizQuestion {...q} options={options}
      correctIndex={q.options.findIndex(o => o.correct)} isUkrainian={false} />);
    expect(container.querySelector('[data-say]')).toBeNull();
    fireEvent.click(screen.getByText(q.options.find(o => o.correct)!.text));
    expect(container.querySelector('[data-activity="quiz-feedback"]')?.getAttribute('data-correct')).toBe('true');
    const reply = bare([...container.querySelectorAll('[data-say]')].map(button => button.textContent!.replace('▶', '').trim()).join(' '));
    if (quiz !== byHand) expect(reply).toContain(quiz === who ? bare(q.question) : right(q.options)[0]);
    unmount();
  }
});

test('a description that fits two of the three men has no single answer', () => {
  // Facts of the drawings: Bohdan, Andrii, Ostap.
  const men: Record<string, string[]> = {
    'Olena’s father': ['Він високий.', 'Його волосся чорне.'],
    'Olena’s brother': ['Він високий.', 'Його волосся коротке.', 'Очі світлі.'],
    'Olena’s grandfather': ['Його борода довга.'],
  };
  for (const q of who.questions!) {
    const lines = bare(q.question).match(/[^.]+\./g)!.map(line => line.trim());
    expect(Object.keys(men).filter(man => lines.every(line => men[man].includes(line)))).toEqual(right(q.options));
  }
});

test('an adjective in the wrong pile teaches a wrong meaning', () => {
  const { groups } = tasks.find(task => task.kind === 'sort')!;
  expect(Object.fromEntries(Object.entries(groups).map(([name, entries]) => [name, (entries as { text: string }[]).map(e => bare(e.text)).sort()]))).toEqual({
    Height: ['високий', 'низький'], Length: ['довгий', 'короткий'], Shade: ['світлий', 'темний', 'чорний'],
  });
});
