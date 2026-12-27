import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
import { QuizQuestion } from '@site/src/components/Quiz';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-23/lesson';

const blocks = lesson.parts.flatMap(part => part.blocks);
const tasks = blocks.flatMap(block => 'exercise' in block ? [block.exercise] : []);
const quizzes = tasks.filter(task => task.kind === 'quiz');
const [captions, notes] = tasks.filter(task => task.kind === 'match');
const [strength, gaps, byHand, who] = quizzes;
const bare = (text: string) => text.replaceAll('\u0301', '');
const right = (options: { text: string; correct: boolean }[]) => options.filter(o => o.correct).map(o => bare(o.text));
const said = (url: string) => bare(recordings[url.split('/').pop()!.replace('.mp3', '') as keyof typeof recordings].uk);
// Written out by hand, so a slip in the lesson's own table shows here.
const means: Record<string, string> = {
  довгий: 'long', чорний: 'black', високий: 'high', світлий: 'light', короткий: 'short', низький: 'low', темний: 'dark',
  'активний кіт': 'an active cat', 'лінивий кіт': 'a lazy cat', 'Він добра людина.': 'He’s a kind person.', 'спокійний характер': 'a calm character', 'Вона цікава людина.': 'She’s an interesting person.',
  люди: 'people', веселий: 'cheerful', розумний: 'clever', спокійний: 'calm', серйозна: 'serious', весела: 'cheerful', добра: 'kind',
};
afterEach(cleanup);

test('a caption or a note matched to another meaning marks a right answer wrong', () => {
  expect(captions.pairs).toHaveLength(7);
  for (const { left, right: seen } of captions.pairs) expect(seen.split(',')[0], left).toBe(means[bare(left)]);
  expect(notes.pairs).toHaveLength(5);
  for (const { left, right: english } of notes.pairs) expect(english, left).toBe(means[bare(left)]);
});

test('an adjective that disagrees with its noun teaches the wrong ending', () => {
  const last: Record<string, string> = { він: 'й', вона: 'а', людина: 'а', люди: 'і', кіт: 'й', університет: 'й', день: 'й', характер: 'й' };
  const stem = '((?:весел|сумн|розумн|спокійн|серйозн|цікав|молод|стар|добр|лінив|активн|велик|гарн|красив)(?:ий|а|і|е))';
  let found = 0;
  for (const { uk } of Object.values(recordings)) for (const sentence of bare(uk).toLowerCase().split(/[.?!]\s*/)) {
    const next = sentence.match(new RegExp(`${stem} (${Object.keys(last).join('|')})$`));
    const [form, noun] = next ? [next[1], next[2]] : [sentence.match(new RegExp(`^(?:він|вона) (?:дуже )?${stem}`))?.[1], sentence.split(' ')[0]];
    if (!form) continue;
    expect(form.at(-1), sentence).toBe(last[noun]);
    found += 1;
  }
  expect(found).toBeGreaterThanOrEqual(22);
});

test('“very” after its adjective, or away from it, breaks the rule the lesson gives', () => {
  for (const { uk } of Object.values(recordings)) if (/дуже ./i.test(bare(uk))) expect(bare(uk)).toMatch(/дуже (приємно|рад|добр|спок|розум|цікав)/i);
  for (const q of strength.questions!) for (const o of q.options) if (/дуже/.test(bare(o.text))) expect(bare(o.text)).toMatch(/^(Він|Вона) дуже \S+(ий|а)\.$/);
});

test('a line stronger or weaker than the request is accepted as the exact one', () => {
  expect(strength.questions!.map(q => right(q.options))).toEqual([['Вона дуже добра.'], ['Він спокійний.'], ['Він дуже розумний.']]);
  for (const q of strength.questions!) expect(/very/.test(q.question)).toBe(/дуже/.test(right(q.options)[0]));
});

test('a mood in the pile for age teaches a wrong meaning', () => {
  const { groups } = tasks.find(task => task.kind === 'sort')!;
  expect(Object.fromEntries(Object.entries(groups).map(([name, entries]) => [name, (entries as { text: string }[]).map(e => bare(e.text)).sort()]))).toEqual({
    Mood: ['Він веселий.', 'Він сумний.'], Age: ['Він молодий.', 'Він старий.'],
  });
});

test('a gap filled with another word than its cue makes a false line', () => {
  expect(gaps.questions!.map(q => bare(q.question).replaceAll('**', '').replace('___', right(q.options)[0]))).toEqual([
    'Andrii, clever. Він дуже розумний.', 'Mariia, kind. Вона дуже добра.', 'Bohdan, calm. Він дуже спокійний.']);
  for (const q of gaps.questions!) expect(bare(q.question).replaceAll('**', '').replace('___', right(q.options)[0])).toContain(said(q.sounds![0].url));
});

test('a handwritten comment with another right meaning teaches the learner to misread it', () => {
  const lines = ['вона весела', 'вона серйозна', 'добра людина'];
  expect(byHand.questions!.map(q => right(q.options))).toEqual([['she’s cheerful'], ['she’s serious'], ['a kind person']]);
  byHand.questions!.forEach((q, i) => {
    expect(q.image!.alt).toContain(lines[i]);
    expect(said(q.sounds![0].url).toLowerCase().replace('.', '')).toBe(lines[i]);
  });
});

test('a line spoken before the choice, or another line after it, gives a wrong answer sound', () => {
  for (const quiz of quizzes) for (const q of quiz.questions!) {
    const { container, unmount } = render(<QuizQuestion {...q} options={q.options.map(o => o.text)}
      correctIndex={q.options.findIndex(o => o.correct)} isUkrainian={false} />);
    expect(container.querySelector('[data-say]')).toBeNull();
    fireEvent.click(screen.getByText(q.options.find(o => o.correct)!.text));
    expect(container.querySelector('[data-activity="quiz-feedback"]')?.getAttribute('data-correct')).toBe('true');
    const reply = bare([...container.querySelectorAll('[data-say]')].map(button => button.textContent!.replace('▶', '').trim()).join(' '));
    expect(reply).not.toBe('');
    if (quiz !== byHand) expect(reply).toContain(quiz === who ? bare(q.question) : right(q.options)[0]);
    unmount();
  }
});

test('letters that cannot build the word, or a recording of another word, spoil the word puzzle', () => {
  const { items } = tasks.find(task => task.kind === 'anagram')!;
  expect(items.map(item => item.answer)).toEqual(['люди', 'веселий', 'розумний', 'спокійний']);
  for (const item of items) {
    expect(item.scrambled.split(' ').sort().join('')).toBe([...item.answer].sort().join(''));
    expect(item.scrambled.replaceAll(' ', '')).not.toBe(item.answer);
    expect(item.hint).toBe(means[item.answer]);
    expect(said(item.sound!.url)).toBe(item.answer);
  }
});

test('a description that fits two of the three people has no single answer', () => {
  // What Olena says about each of them earlier in the lesson.
  const words: Record<string, string[]> = { Mariia: ['Вона весела й дуже добра.'], Bohdan: ['Він дуже спокійний.'], Denys: ['Він серйозний.'] };
  expect(who.questions).toHaveLength(3);
  for (const q of who.questions!) {
    expect(Object.keys(words).filter(name => words[name].includes(bare(q.question)))).toEqual(right(q.options));
    expect(q.options.map(o => o.text).sort()).toEqual(['Bohdan', 'Denys', 'Mariia']);
  }
});

test('a reply about another person in the spoken exercise introduces the wrong one', () => {
  const { exchanges } = tasks.find(task => task.kind === 'talk')!;
  expect(exchanges.map(turn => `${turn.speaker}: ${bare(turn.text)}`)).toEqual([
    'Nina: А твоя мама? Яка вона?', 'Olena: Вона весела й дуже добра.', 'Nina: А твій тато? Який він?', 'Olena: Він дуже спокійний.',
    'Nina: А Денис? Який він?', 'Olena: Він серйозний.']);
  for (const turn of exchanges) expect(said(turn.audioUrl!)).toBe(bare(turn.text));
});
