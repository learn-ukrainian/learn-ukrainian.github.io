import '@testing-library/jest-dom/vitest';
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';
import { MarkTheWordsActivity } from '@site/src/components/MarkTheWords';
import FillIn from '@site/src/components/FillIn';
import { layoutHandwriting } from '@site/src/components/letterStrokes';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-08/lesson';
import { parseProse, type LessonExercise } from '@site/src/trail-post/lesson/lesson';
import { Breaks, JoinClub, Labels, MatchCards, MatchPhotos, MissingWord, ReadJoins, Signs, Sizes, Stress } from '@site/src/data/a1/lessons/lesson-08/Exercises';
import { WordList } from '@site/src/data/a1/lessons/lesson-08/WordList';
import words from '@site/src/data/a1/lessons/lesson-08/words.json';
import { paths, vocabulary } from '@site/src/data/a1/lessons/lesson-08/sounds';
import { Speech } from '@site/src/trail-post/lesson/Speech';

afterEach(cleanup);

const blocks = lesson.parts.flatMap(part => part.blocks);
const tasks = blocks.flatMap(block => 'exercise' in block ? [block.exercise] : []);
function activity<K extends LessonExercise['kind']>(number: number, kind: K) {
  const task = tasks[number - 1];
  if (task?.kind !== kind) throw new Error(`Exercise ${number} must be ${kind}`);
  return task as Extract<LessonExercise, { kind: K }>;
}

test('caption marking rejects a sentence initial and accepts the name, with word feedback and the right replay', () => {
  const rows = activity(5, 'find').rows;
  const answers = ['Марі́я', 'Ки́їв', 'Андрі́й', 'Украї́на'];
  expect(rows).toHaveLength(answers.length);
  rows.forEach((row, i) => {
    const { container, unmount } = render(<MarkTheWordsActivity {...row} />);
    fireEvent.click(screen.getByRole('button', { name: row.text.split(' ')[0] }));
    fireEvent.click(screen.getByRole('button', { name: 'Check Answer' }));
    expect(container.textContent).toContain('incorrect');
    fireEvent.click(screen.getByRole('button', { name: 'Try Again' }));
    fireEvent.click(screen.getByRole('button', { name: answers[i] }));
    fireEvent.click(screen.getByRole('button', { name: 'Check Answer' }));
    expect(container.textContent).toContain('all the correct words');
    expect(container.querySelector('[data-say]')?.textContent).toContain(row.text);
    unmount();
  });
});

test('one spelling gap per recording, with both unstressed positions tested independently and the full name phrase preserved', () => {
  const items = activity(7, 'fill-in').items!;
  expect(items.map(item => item.sentence.indexOf('___'))).toEqual([1, 1, 6]);
  expect(items.map(item => item.sentence.replace('___', item.answer))).toEqual(['Мене́ зва́ти …', 'вели́кий', 'вели́кий']);
  for (const item of items) {
    expect(item.sound?.text).toBe(item.sentence.replace('___', item.answer));
    expect(item.options?.filter(option => option === item.answer)).toHaveLength(1);
  }
  expect(items[1].sound?.url).toBe(items[2].sound?.url);
});

test('the card cannot ask for an untaught trace or put the free copy before the model', () => {
  const trace = activity(4, 'handwriting');
  const previous = blocks[blocks.findIndex(block => 'exercise' in block && block.exercise === trace) - 1];
  if (!('guide' in previous)) throw new Error('No guide next to the writing exercise');
  const { letters, words } = previous.guide;
  expect(trace.guided).toBe(true);
  expect(trace.lines).toEqual([...letters.map(l => l.capital + ' ' + l.small), ...words]);
  expect(trace.copy).toBe('Марія');
  expect(words).toContain(trace.copy);
  expect(trace.sounds.map(s => s.text.replaceAll('́', ''))).toEqual(words);
  for (const word of words) expect(layoutHandwriting(word).strokes.length).toBeGreaterThanOrEqual([...word].length);
});

test('a right answer cannot replay another word, or only a part of its sentence or phrase, or credit two answers', () => {
  for (const number of [1, 3, 8, 9, 10]) {
    const questions = activity(number, 'quiz').questions!;
    for (const question of questions) {
      const winners = question.options.filter(o => o.correct);
      expect(winners).toHaveLength(1);
      const line = /___/.test(question.question) ? question.question.replace(/([.!?]) .*$/, '$1') : '___';
      expect(question.sounds?.[0].text).toBe(line.replace('___', winners[0].text));
      expect(question.optionWhy?.filter(Boolean)).toHaveLength(question.options.length);
      expect(new Set(question.options.map(o => o.text)).size).toBe(question.options.length);
    }
  }
  const wall = activity(8, 'quiz').questions!;
  expect(wall.map(q => q.sounds?.[0].text)).toEqual(['мій кіт', 'моя́ ма́ма', 'моє́ мі́сто', 'мої́ дру́зі', 'мо́ре', 'Ки́їв — столи́ця.']);
  expect(wall[5].options.find(o => o.correct)?.text).toBe('Ки́їв — столи́ця.');
  expect(wall.every(q => q.image?.src && q.image.alt)).toBe(true);
});

test('all six spoken clues match the correct printed sign or message', () => {
  const task = activity(11, 'sort');
  const tiles = Object.values(task.groups).flat().map(entry => typeof entry === 'string' ? entry : entry.text);
  expect(tiles).toHaveLength(6);
  const expected = {
    'вхід': 'Марі́я', 'ви́хід': 'Андрі́й', 'туале́т': 'та́то',
    'відчи́нено': 'магази́н', 'зачи́нено': 'кафе́', 'Добра́ніч!': 'дру́зі',
  };
  for (const [sign, clue] of Object.entries(expected)) {
    expect(task.groups[sign]).toMatchObject([{ text: clue }]);
  }
  for (const tile of tiles) {
    const clip = Object.values(lesson.sounds).find(s => s.text === tile);
    expect(clip).toBeDefined();
    expect(task.sounds?.[tile]).toBe(clip!.url);
  }
});

test('a gap at the end of the question cannot offer a word with a sentence capital, even on a wrong choice', () => {
  const opening = activity(9, 'quiz').questions![0];
  expect(opening.question).toMatch(/^А це ___\?/);
  for (const option of opening.options) expect(option.text).toMatch(/^\p{Ll}/u);
  expect(opening.sounds?.[0].text).toBe('А це хто?');
});

test('the dictionary keeps each form of my with its own model noun', () => {
  const entries = lesson.parts.at(-1)!.blocks.flatMap(block => 'list' in block ? block.list : []);
  for (const pair of ['мій кіт', 'моя́ ма́ма', 'моє́ мі́сто', 'мої́ дру́зі']) {
    const entry = entries.find(item => item.text === pair.split(' ')[0]);
    expect(entry?.en).toContain(pair);
  }
});

test('neighbouring spelling questions cannot disclose the other vowel in the prompt or the replay', () => {
  const { container } = render(<FillIn items={activity(7, 'fill-in').items} englishOnly />);
  const rows = container.querySelectorAll<HTMLElement>('[data-activity="fillin-question"]');
  for (const [i, visible, answer, replay] of [[1, 'ли́к•й', 'е', 'вели́к•й'], [2, 'в•ли́к', 'и', 'в•ли́кий']] as const) {
    const row = rows[i];
    expect(row.textContent).toContain(visible);
    const buttons = row.querySelectorAll<HTMLButtonElement>('[data-activity="fillin-chips"] button');
    fireEvent.click([...buttons].find(button => button.textContent === answer)!);
    expect(row.querySelector('[data-activity="answer-sound"]')?.textContent).toContain(replay);
    expect(row.textContent).not.toContain('вели́кий');
    expect(row.querySelector('[data-correct="true"]')).toBeTruthy();
  }
});

test('ordinary spelling items leave the entire prompt and replay visible without a mask', () => {
  const item = activity(7, 'fill-in').items[0];
  const { container } = render(<FillIn items={[item]} englishOnly />);
  expect(container.textContent).toContain('не́ зва́ти');
  fireEvent.click(screen.getByRole('button', { name: item.answer }));
  expect(container.querySelector('[data-activity="answer-sound"]')?.textContent).toContain('Мене́ зва́ти …');
});

test('the learner, Andrii or Mariia cannot change voice, speak a silent line or play a line from the other conversation', () => {
  const talks = blocks.flatMap(block => 'table' in block && block.conversation ? [{ ...block, conversation: block.conversation }] : []);
  const files = talks.map(({ table, conversation }) => {
    const lines = table.filter(([who]) => who).map(([who, line]) => {
      const tokens = parseProse(line, lesson.sounds, Object.values(lesson.sounds));
      expect(tokens).toHaveLength(1);
      const [token] = tokens;
      if (token.type !== 'sound') throw new Error(`${line} is silent`);
      const key = /([^/]+)\.mp3$/.exec(token.sound.url)![1] as keyof typeof recordings;
      expect(recordings[key].voice).toBe({ You: 'computer-Puck', Andrii: 'computer-Puck', Mariia: 'computer-Leda' }[who]);
      return { key, text: token.sound.text };
    });
    expect(conversation.text).toBe(lines.map(({ text }) => text).join(' '));
    return lines.map(({ key }) => key);
  });
  expect(files).toEqual([
    ['khto-tse', 'tse-moia-mama', 'a-tse', 'tse-mii-tato', 'a-de-ty', 'os-ya-mii-kit'],
    ['yak-pysaty-misto', 'os-tak'],
    ['second-who', 'second-mama', 'second-where', 'second-me'],
  ]);
});

// The offline lesson is exercised alongside the current published edition.
test('all 44 photo-club questions reject a distractor and accept the author’s key on retry', () => {
  const keys = [
    [1, 0, 0, 1, 0, 0], [0, 1, 1, 0, 0, 1], [1, 0, 1, 0], [1, 1, 1, 1, 0, 0],
    [1, 1, 0, 1], [0, 1, 0, 1, 0], [0, 0, 0], [1, 0, 0, 1, 0, 1], [3, 2, 1, 0],
  ].flat();
  render(<Speech files={{}} words={vocabulary}>
    <Labels /><MissingWord /><Sizes /><Stress /><ReadJoins /><Breaks /><Signs /><MatchCards files={{}} /><MatchPhotos />
  </Speech>);
  const questions = screen.getAllByRole('group');
  expect(questions).toHaveLength(keys.length);
  questions.forEach((question, i) => {
    const buttons = within(question).getAllByRole('button', { pressed: false }).filter(el => !el.hasAttribute('aria-label'));
    fireEvent.click(buttons[(keys[i] + 1) % buttons.length]);
    expect(within(question).getByRole('status')).toHaveTextContent('Try again');
    fireEvent.click(buttons[keys[i]]);
    expect(within(question).getByRole('status')).toHaveTextContent('Correct');
  });
});

test('the stress prompt conceals the accent and meaning until a vowel is chosen', () => {
  render(<Speech files={paths} words={vocabulary}><Stress /></Speech>);
  const question = screen.getAllByRole('group')[2];
  expect(question.textContent).not.toContain('\u0301');
  expect(question.textContent).not.toContain('big');
  const choices = within(question).getAllByRole('button', { name: 'и' });
  fireEvent.click(choices[1]);
  expect(within(question).getByRole('status')).toHaveTextContent('Try again');
  expect(question.textContent).toContain('вели́кий');
  expect(question.textContent).toContain('big');
  fireEvent.click(choices[0]);
  expect(within(question).getByRole('status')).toHaveTextContent('Correct');
});

function controlPlayback() {
  let finish: () => void;
  vi.stubGlobal('Audio', class {
    play() {
      finish = () => this.onended();
      return Promise.resolve();
    }
    onended!: () => void;
    pause() {}
  });
  return () => act(() => finish());
}

afterEach(() => vi.unstubAllGlobals());

test('the exhibition transcripts wait for six choices and both complete readings', () => {
  const end = controlPlayback();
  render(<Speech files={paths} words={vocabulary}><MatchCards files={paths} /></Speech>);
  const buttons = screen.getAllByRole('button', { name: '1' });
  for (const button of buttons) {
    expect(screen.queryByRole('button', { name: /Play card/ })).toBeNull();
    fireEvent.click(button);
  }
  const listen = screen.getAllByRole('button', { name: /Play card/ });
  expect(listen).toHaveLength(2);
  for (const button of listen) {
    fireEvent.click(button);
    expect(screen.queryByRole('button', { name: 'Show the printed cards' })).toBeNull();
    end();
  }
  fireEvent.click(screen.getByRole('button', { name: 'Show the printed cards' }));
  expect(screen.getByText('· Mariia', { exact: false })).toBeVisible();
  expect(screen.getByText('· Roman', { exact: false })).toBeVisible();
});

test('Roman waits for the learner after each take and the model waits for all four replies', () => {
  const end = controlPlayback();
  render(<Speech files={paths} words={vocabulary}><JoinClub files={paths}>Model</JoinClub></Speech>);
  const lines = ['Приві́т!', 'Мене́ зва́ти Рома́н. А як тебе́ зва́ти?', 'Ду́же приє́мно!', 'Ім’я́ і мі́сто.'];
  lines.forEach((line, i) => {
    expect(screen.queryByText('Show a sample answer')).toBeNull();
    expect(screen.getAllByRole('button', { name: /^Play / })).toHaveLength(1);
    const next = screen.getByRole('button', { name: i === 3 ? 'Finish conversation' : 'Next turn' });
    fireEvent.click(screen.getByRole('button', { name: 'Play ' + line }));
    expect(next).toBeDisabled();
    end();
    expect(next).toBeEnabled();
    fireEvent.click(next);
  });
  fireEvent.click(screen.getByText('Show a sample answer'));
  expect(screen.getByText('Model')).toBeVisible();
});

test('each word-list entry keeps its meaning and only entries with readings offer playback', () => {
  render(<Speech files={paths} words={vocabulary}><WordList /></Speech>);
  const entries = words.groups.flatMap(group => group.items);
  const items = screen.getAllByRole('listitem');
  expect(items).toHaveLength(entries.length);
  items.forEach((li, index) => {
    const entry = entries[index];
    expect(li.textContent).toContain(entry.en);
    const button = within(li).queryByRole('button');
    if (entry.line) expect(button).toBeEnabled();
    else expect(button).toBeNull();
  });
});
