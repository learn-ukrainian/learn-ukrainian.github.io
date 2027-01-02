import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test } from 'vitest';
import { QuizQuestion } from '@site/src/components/Quiz';
import TypeWords from '@site/src/components/TypeWords';
import { lesson, recordings } from '@site/src/data/a1/lessons/lesson-18/lesson';
import { cue } from '@site/src/data/a1/lessons/lesson-18/pictures';

const tasks = lesson.parts.flatMap(part => part.blocks.flatMap(block => 'exercise' in block ? [block.exercise] : []));
const quizzes = tasks.filter(task => task.kind === 'quiz');
afterEach(cleanup);

test('the speaker swap and the number of people circled must agree with the chosen relative', () => {
  const turns = quizzes[2].questions!;
  const expected = [
    [cue('Olena', ['Andrii']), 'брат'],
    [cue('Andrii', ['Olena']), 'сестра́'],
    [cue('Andrii', ['Sofiia'], true), 'дити́на'],
    [cue('Mariia', ['Andrii', 'Olena', 'Marko']), 'ді́ти'],
  ] as const;
  expect(turns).toHaveLength(expected.length);
  turns.forEach(({ image, options, sounds }, i) => {
    const [picture, noun] = expected[i];
    expect(image).toEqual(picture);
    expect(options.filter(o => o.correct).map(o => o.text)).toEqual([noun]);
    expect(sounds?.[0].text).toBe(noun);
  });
});

test('each gap keeps the answer silent until a choice, then gives the form selected by the noun', () => {
  const forms = ['мій', 'моя́', 'моє́', 'мої́'];
  for (const [i, item] of quizzes[1].questions!.entries()) {
    const options = item.options.map(o => o.text);
    const { container, unmount } = render(<QuizQuestion {...item} options={options}
      correctIndex={item.options.findIndex(o => o.correct)} isUkrainian={false} />);
    expect(container.querySelector('[data-say]')).toBeNull();
    fireEvent.click(screen.getByText(forms[i]));
    expect(container.querySelector('[data-activity="quiz-feedback"]')?.getAttribute('data-correct')).toBe('true');
    const reply = [...container.querySelectorAll('[data-say]')].map(button => button.textContent).join(' ');
    expect(reply.replaceAll('▶', '').replace(/\s/g, '')).toContain(forms[i]);
    unmount();
  }
});

test('dictation can be completed on screen with the apostrophe and rejects a missing apostrophe', () => {
  const task = tasks.find(item => item.kind === 'type')!;
  render(<TypeWords {...task} />);
  const press = (key: string) => fireEvent.click(screen.getByRole('button', { name: key, exact: true }));
  for (const letter of 'сімя') press(letter);
  press('Check');
  expect(screen.getByRole('status').getAttribute('data-correct')).toBe('false');
  press('Delete');
  press("'");
  press('я');
  press('Check');
  expect(screen.getByRole('status').getAttribute('data-correct')).toBe('true');
  for (const { sound } of task.items) {
    const key = sound!.url.split('/').pop()!.split('.')[0] as keyof typeof recordings;
    expect(recordings[key].voice).toBe('anna');
  }
});
