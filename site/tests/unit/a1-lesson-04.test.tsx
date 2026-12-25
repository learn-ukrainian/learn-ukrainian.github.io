import { readdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { TrueFalseQuestion } from '../../../packages/activity-kit/src/components/TrueFalse';
import FillIn from '@site/src/components/FillIn';
import HandwritingGuide from '@site/src/components/HandwritingGuide';
import { layoutHandwriting } from '@site/src/components/letterStrokes';
import OddOneOut from '@site/src/components/OddOneOut';
import { QuizQuestion } from '@site/src/components/Quiz';
import TypeWords from '@site/src/components/TypeWords';
import { UnjumbleQuestion } from '@site/src/components/Unjumble';
import WatchAndRepeat from '@site/src/components/WatchAndRepeat';
import { exercises, keyboard, lesson, own, recordings } from '@site/src/data/a1/lessons/lesson-04/lesson';
import { parseProse } from '@site/src/trail-post/lesson/lesson';

/**
 * What scripts/a1_course/check.py cannot see in the built page of lesson 4: what happens after a click and the shape of
 * the handwriting. That check covers the words, the stress, the credits and the answer keys; site/e2e/a1-lessons.spec.ts
 * hears the recordings of the page.
 */
const play = vi.hoisted(() => vi.fn((_clip: { url: string }) => ({ ok: true, token: 1 })));
vi.mock('@site/src/lib/audio/clip-playback', async (original) => ({
  ...(await original<object>()),
  getPageClipPlayer: () => ({ play, stop: () => {}, stopToken: () => {}, pause: () => {}, subscribe: () => () => {} }),
}));

const played = () => play.mock.calls.map(([clip]) => clip.url);
const strings = (value: unknown): string[] =>
  typeof value === 'string' ? [value] : value && typeof value === 'object' ? Object.values(value).flatMap(strings) : [];
const blocks = lesson.parts.flatMap((part) => part.blocks);
const prose = [lesson.cover.lead, ...lesson.cover.text, ...blocks.flatMap((block) =>
  ('p' in block ? [block.p] : 'table' in block ? block.table.flat() : 'pictures' in block ? block.pictures.map(({ caption }) => caption!) : []))];
const numbers = (d: string) => d.match(/-?[\d.]+/g)!.map(Number);
const hook = (container: HTMLElement, name: string) => container.querySelector<HTMLElement>(`[data-activity="${name}"]`)!;

// OddOneOut follows the language of the site only on a page of the course.
beforeEach(() => { window.history.replaceState(null, '', '/a1/lesson-04/'); document.documentElement.dataset.chromeLocale = 'en'; play.mockClear(); });
afterEach(cleanup);

describe('A1 lesson 4: recordings', () => {
  test('defect class: a recording is missing, unused, or comes from a voice that nobody credits', () => {
    const files = readdirSync(resolve(__dirname, '../../public/audio/a1/lesson-04')).sort();
    expect(Object.keys(own).map((key) => `${key}.mp3`).sort()).toEqual(files);
    const used = new Set([...strings(blocks), ...prose.flatMap((text) => parseProse(text, lesson.sounds)).flatMap(strings)].filter((text) => text.startsWith('/audio/')));
    for (const key of Object.keys(recordings)) expect(used, key).toContain(`/audio/a1/lesson-0${key in own ? 4 : 1}/${key}.mp3`);
    const names = { anna: 'Anna Ohoiko', halia: 'Halia Raptova', zhenia: 'Zhenia Muzyka', svitlana: 'Svitlana Churak', tohaomg: 'Tohaomg' };
    for (const { voice } of Object.values(recordings)) expect(lesson.credits.text.join(' ')).toContain(names[voice]);
  });

  test('defect class: a mark in the text, a table or a caption is shown raw', () => {
    expect(prose.length).toBeGreaterThan(60);
    for (const text of [...prose, ...lesson.credits.text]) {
      for (const token of parseProse(text, lesson.sounds)) if (token.type === 'text') expect(token.text).not.toMatch(/[{}*[\]]/);
    }
  });
});

test('defect class: the exercise with the videos shows the address of a recording', () => {
  for (const item of exercises.watch) {
    const { container } = render(<WatchAndRepeat onClickOnly isUkrainian={false} items={[item]} />);
    expect(container.textContent).toContain(item.word);
    expect(container.textContent).not.toContain('/audio/');
    cleanup();
  }
});

const questions = (['riceOrLynx', 'whichOne', 'onTheStreet', 'check'] as const)
  .flatMap((name) => exercises[name].map((item, index) => [`${name} ${index + 1}`, item] as const));

describe('A1 lesson 4: every exercise can be solved', () => {
  test.each(questions)('defect class: a choice is graded wrong, gives no reason or stays silent, %s', (_name, item) => {
    expect(item.options.filter(({ correct }) => correct)).toHaveLength(1);
    item.options.forEach((option, index) => {
      const { container, unmount } = render(
        <QuizQuestion question={item.question} options={item.options.map(({ text }) => text)} correctIndex={item.options.findIndex(({ correct }) => correct)}
          optionWhy={item.optionWhy} optionMedia={item.option_media} host={item.host} sounds={item.sounds} />,
      );
      play.mockClear();
      fireEvent.click(within(hook(container, 'quiz-options')).getAllByRole('button').find((button) => button.textContent === option.text)!);
      expect(hook(container, 'quiz-feedback')).toHaveAttribute('data-correct', String(option.correct));
      expect(hook(container, 'quiz-feedback')).toHaveTextContent(item.optionWhy[index]);
      expect(played()).toEqual([item.sounds[0].url]);
      unmount();
    });
  });

  test('defect class: the word without the letter is called wrong, or a word of the row has no recording', () => {
    const { container } = render(<OddOneOut items={exercises.missing} />);
    const task = blocks.flatMap((block) => ('exercise' in block && block.exercise.kind === 'odd-one-out' ? [block.exercise] : []))[0];
    for (const { words, correct, explanation } of exercises.missing) {
      for (const word of words) expect(task.sounds.map(({ text }) => text)).toContain(word);
      fireEvent.click(within(hook(container, 'odd-one-out-options')).getByRole('button', { name: words[correct] }));
      expect(hook(container, 'odd-one-out-feedback')).toHaveAttribute('data-correct', 'true');
      expect(hook(container, 'odd-one-out-feedback')).toHaveTextContent(explanation);
      fireEvent.click(screen.getByRole('button', { name: /^(Next|Result)/ }));
    }
    expect(container).toHaveTextContent('6/6');
  });

  test.each(exercises.isItTrue)('defect class: a true sentence is called false, $statement', ({ statement, isTrue, explanation }) => {
    const { container } = render(<TrueFalseQuestion statement={statement} isTrue={isTrue} explanation={explanation} isUkrainian={false} />);
    fireEvent.click(screen.getByRole('button', { name: isTrue ? /True/ : /False/ }));
    expect(hook(container, 'tf-feedback')).toHaveAttribute('data-correct', 'true');
    expect(hook(container, 'tf-feedback')).toHaveTextContent(explanation);
  });

  test.each(exercises.softOrNot)('defect class: ь is refused after a soft consonant or accepted after a hard one, $sentence', (item) => {
    const { container } = render(<FillIn englishOnly items={[item]} />);
    fireEvent.click(within(hook(container, 'fillin-chips')).getByRole('button', { name: item.answer }));
    expect(hook(container, 'fillin-feedback')).toHaveAttribute('data-correct', 'true');
    expect(played()).toEqual([item.sound!.url]);
  });

  test.each(exercises.sentences)('defect class: a tile is split or lost, so the sentence cannot be built, $answer', ({ words, answer, hint, explanation }) => {
    const { container } = render(<UnjumbleQuestion words={words} answer={answer} hint={hint} explanation={explanation} isUkrainian={false} />);
    const bare = (text: string) => text.toLowerCase().replace(/[.,?]/g, '');
    for (const word of answer.split(' ')) {
      fireEvent.click(within(hook(container, 'word-bank')).getAllByRole('button').find(({ textContent }) => bare(textContent!) === bare(word))!);
    }
    fireEvent.click(screen.getByRole('button', { name: /^Check/ }));
    expect(hook(container, 'feedback')).toHaveAttribute('data-correct', 'true');
  });

  test('defect class: the page keyboard cannot type an answer, or a row of keys is too wide for a phone', () => {
    expect(Math.max(...keyboard.map((row) => row.length))).toBeLessThanOrEqual(6);
    render(<TypeWords items={exercises.type} rows={keyboard} />);
    const press = (name: string) => fireEvent.click(screen.getByRole('button', { name }));
    exercises.type.forEach((item, index) => {
      for (const letter of item.answers[0]) press(letter);
      play.mockClear();
      press('Check');
      expect(screen.getByRole('status')).toHaveTextContent('Right!');
      expect(played()).toEqual([item.sound!.url]);
      if (index < exercises.type.length - 1) press('Next');
    });
  });
});

describe('A1 lesson 4: handwriting', () => {
  const pairs = exercises.writeGuide.letters.map(({ before, small, next }) => (before ? before + small : small + next));

  test('defect class: a joined word has a gap between two letters', () => {
    expect(pairs).toEqual(['га', 'зи', 'бр', 'йо', 'ля', 'нь']);
    for (const text of ['хліб', 'друг', 'магазин', 'добрий', 'день', ...pairs]) {
      let ends: number[][] = [];
      [...text].forEach((_, index) => {
        const before = layoutHandwriting(text.slice(0, index)).strokes.length;
        const letter = layoutHandwriting(text.slice(0, index + 1)).strokes.slice(before);
        const [x, y] = numbers(letter[0].d);
        if (index) expect(Math.min(...ends.map(([endX, endY]) => Math.hypot(endX - x - letter[0].x, endY - y))), `${text}, letter ${index + 1}`).toBeLessThan(1);
        ends = letter.map((stroke) => [numbers(stroke.d).at(-2)! + stroke.x, numbers(stroke.d).at(-1)!]);
      });
    }
  });

  test('defect class: small б is no taller than о, or the stem of ь is as tall as that of в', () => {
    const top = (letter: string) => Math.min(...layoutHandwriting(letter).strokes.flatMap(({ d }) => d.match(/[MC][^MCV]+/g)!.flatMap((part) => numbers(part).filter((_, index) => index % 2))));
    expect(top('б')).toBeLessThan(12);
    expect(top('ь')).toBe(36);
  });

  test('defect class: ь is taught a capital that no Ukrainian word has, or a letter is practised that nobody teaches', () => {
    render(<HandwritingGuide {...exercises.writeGuide} />);
    for (const letter of exercises.write.lines.slice(0, 6).flatMap((line) => line.split(' '))) {
      expect(screen.getByRole('img', { name: `${letter === letter.toLowerCase() ? 'small' : 'capital'} ${letter} in handwriting` })).toBeInTheDocument();
    }
    expect(screen.queryByRole('img', { name: 'capital Ь in handwriting' })).toBeNull();
    for (const [first, second] of pairs) expect(screen.getByRole('img', { name: `${first} joined to ${second}` })).toBeInTheDocument();
  });

  test('defect class: a stroke or the number of an arrow is cut by the edge of its drawing', () => {
    const { container } = render(<HandwritingGuide {...exercises.writeGuide} />);
    const drawings = [...container.querySelectorAll('svg[role="img"]')];
    expect(drawings).toHaveLength(6 * 4 - 1 + exercises.writeGuide.words.length);
    for (const drawing of drawings) {
      const [left, top, width, height] = drawing.getAttribute('viewBox')!.split(' ').map(Number);
      const name = drawing.getAttribute('aria-label')!;
      const heights = [...drawing.querySelectorAll('g > path[class*="stroke"]')].flatMap((path) =>
        path.getAttribute('d')!.match(/[MLCV][^MLCVHh]+/g)!.flatMap((command) => numbers(command).filter((_, index) => command[0] === 'V' || index % 2)));
      expect(Math.max(...heights), name).toBeLessThan(top + height);
      expect(Math.min(...heights), name).toBeGreaterThan(top);
      for (const number of [...drawing.querySelectorAll('text')].filter(({ textContent }) => /^\d$/.test(textContent!))) {
        const [x, y] = ['x', 'y'].map((key) => Number(number.getAttribute(key)));
        expect(Math.min(x - 3 - left, left + width - x - 3, y - 7 - top, top + height - y), `${name}, ${number.textContent}`).toBeGreaterThanOrEqual(3);
      }
    }
  });
});
