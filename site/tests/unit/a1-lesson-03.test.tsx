import { readdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import DivideWords from '@site/src/components/DivideWords';
import HandwritingGuide from '@site/src/components/HandwritingGuide';
import { layoutHandwriting } from '@site/src/components/letterStrokes';
import { QuizQuestion } from '@site/src/components/Quiz';
import TypeWords from '@site/src/components/TypeWords';
import { AnimalChoice, Choose, Countdown, DrinkNote, Match, Note, NumberOrder } from '@site/src/data/a1/lessons/lesson-03/Exercises';
import { l, paths, scenes, vocabulary, w } from '@site/src/data/a1/lessons/lesson-03/sounds';
import Trial from '@site/src/data/a1/lessons/lesson-03/Trial';
import { Speech } from '@site/src/trail-post/lesson/Speech';
import { exercises, keyboard, lesson, own, recordings } from '@site/src/data/a1/lessons/lesson-03/lesson';
import { parseProse } from '@site/src/trail-post/lesson/lesson';

/**
 * What scripts/a1_course/check.py cannot see in the built page of lesson 3: what happens after a click, the lesson of
 * each letter by hand, and what a picture shows. That check covers the words, the stress, the credits and the answer keys.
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
const prose = [lesson.cover.lead, ...lesson.cover.text, ...blocks.flatMap((block) => ('p' in block ? [block.p] : 'table' in block ? block.table.flat() : []))];

beforeEach(() => { document.documentElement.dataset.chromeLocale = 'en'; play.mockClear(); });
afterEach(cleanup);

describe('A1 lesson 3: recordings', () => {
  test('defect class: a recording is missing, unused, or a phrase is joined from a voice that nobody credits', () => {
    const files = readdirSync(resolve(__dirname, '../../public/audio/a1/lesson-03')).sort();
    expect(Object.keys(own).map((key) => `${key}.mp3`).sort()).toEqual(files);
    const used = new Set([...strings(blocks), ...prose.flatMap((text) => parseProse(text, lesson.sounds)).flatMap(strings)].filter((text) => text.startsWith('/audio/')));
    for (const [key, { parts = [] }] of Object.entries(recordings)) {
      expect(used, key).toContain(`/audio/a1/lesson-0${key in own ? 3 : 1}/${key}.mp3`);
      for (const part of parts) expect(Object.keys(recordings), key).toContain(part);
    }
    const names = { anna: 'Anna Ohoiko', halia: 'Halia Raptova', zhenia: 'Zhenia Muzyka', tohaomg: 'Tohaomg' };
    for (const { voice } of Object.values(recordings)) expect(lesson.credits.text.join(' ')).toContain(names[voice]);
  });

  test('defect class: a mark in the text or in a table is shown raw', () => {
    expect(prose.length).toBeGreaterThan(60);
    for (const text of [...prose, ...lesson.credits.text]) {
      for (const token of parseProse(text, lesson.sounds)) if (token.type === 'text') expect(token.text).not.toMatch(/[{}*[\]]/);
    }
  });
});

const questions = (['read', 'replies', 'howMany', 'situations', 'check'] as const)
  .flatMap((name) => exercises[name].map((item, index) => [`${name} ${index + 1}`, item] as const));

describe('A1 lesson 3: every exercise can be solved', () => {
  test.each(questions)('defect class: a choice is graded wrong, gives no reason or stays silent, %s', (_name, item) => {
    expect(item.options.filter(({ correct }) => correct)).toHaveLength(1);
    item.options.forEach((option, index) => {
      const { container, unmount } = render(
        <QuizQuestion question={item.question} options={item.options.map(({ text }) => text)} correctIndex={item.options.findIndex(({ correct }) => correct)}
          optionWhy={item.optionWhy} optionMedia={item.option_media} host={item.host} sounds={item.sounds} />,
      );
      play.mockClear();
      const bank = within(container.querySelector('[data-activity="quiz-options"]') as HTMLElement);
      fireEvent.click(bank.getAllByRole('button').find((button) => button.textContent === option.text)!);
      const feedback = container.querySelector('[data-activity="quiz-feedback"]')!;
      expect(feedback).toHaveAttribute('data-correct', String(option.correct));
      expect(feedback).toHaveTextContent(item.optionWhy[index]);
      expect(played()).toEqual([item.sounds[0].url]);
      unmount();
    });
  });

  test('defect class: a picture shows another number of things than its name says', () => {
    const pictures = exercises.howMany.flatMap(({ option_media: media }) => media!).flatMap((item) => (item.kind === 'image' ? [item] : []));
    expect(pictures).toHaveLength(15);
    for (const { src, alt } of pictures) {
      const drawn = decodeURIComponent(src).match(/<g transform="translate/g)!.length;
      expect(['one', 'two', 'three'][drawn - 1], alt).toBe(alt.split(' ')[0]);
    }
  });

  test.each(exercises.divide)('defect class: the right division is called wrong or stays silent, $word', (item) => {
    const { container } = render(<DivideWords isUkrainian={false} items={[item]} />);
    const parts = item.answer.split('·').map((part) => part.replace(/\u0301/g, ''));
    parts.slice(0, -1).forEach((_, index) => fireEvent.click(container.querySelector(`[data-split-index="${parts.slice(0, index + 1).join('').length}"]`)!));
    fireEvent.click(screen.getByRole('button', { name: 'Check' }));
    expect(container).toHaveTextContent('✅ Correct!');
    expect(container).toHaveTextContent(item.explanation);
    expect(played()).toEqual([item.sound.url]);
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

describe('A1 lesson 3: handwriting', () => {
  // a1-lesson-01.test.tsx holds the shapes of these letters: every join, and the edges of every drawing.
  test('defect class: a letter has no lesson before its practice', () => {
    render(<HandwritingGuide {...exercises.writeGuide} />);
    const letters = exercises.write.lines.slice(0, 6).flatMap((line) => line.split(' '));
    expect(letters).toHaveLength(12);
    for (const letter of letters) {
      expect(screen.getByRole('img', { name: `${letter === letter.toLowerCase() ? 'small' : 'capital'} ${letter} in handwriting` })).toBeInTheDocument();
    }
  });
});

test('the handwritten greeting and question keep their punctuation as separate pen strokes', () => {
  for (const word of ['Привіт', 'Ти тут']) {
    const bare = layoutHandwriting(word);
    const question = layoutHandwriting(word + '?');
    const greeting = layoutHandwriting(word + '!');
    for (const line of [question, greeting]) {
      expect(line.strokes.slice(0, -2)).toEqual(bare.strokes);
      expect(line.strokes.at(-1)?.d).toMatch(/h\.1$/);
      expect(line.width).toBeGreaterThan(bare.width);
    }
    expect(question.strokes.at(-2)?.d).not.toEqual(greeting.strokes.at(-2)?.d);
  }
});

describe('A1 lesson 3 spoken trial', () => {
  const listen = vi.fn();
  beforeEach(() => {
    listen.mockClear();
    vi.stubGlobal('Audio', class {
      constructor(private readonly url: string) {}
      play = async () => { listen(this.url); };
      pause = vi.fn();
      removeAttribute = vi.fn();
      load = vi.fn();
    });
  });
  afterEach(() => vi.unstubAllGlobals());

  test('the repeat command plays the single request and the menu leads to the open word list', () => {
    const { container } = render(<Trial files={paths} sources={paths} />);
    const repeat = container.querySelector('button[data-say="/audio/a1/lesson-01/povtorit.mp3"]')!;
    expect(repeat).toHaveTextContent('Повторі́ть.');
    fireEvent.click(repeat);
    expect(listen).toHaveBeenCalledWith('/audio/a1/lesson-01/povtorit.mp3');
    const links = Array.from(container.querySelectorAll<HTMLOptionElement>('nav option:enabled'));
    for (const [i, link] of links.entries()) {
      const heading = document.getElementById(link.value)!.querySelector('h1,h2')!;
      expect(heading.textContent).toMatch(new RegExp('^' + (i + 1) + '\\. '));
      expect(link.textContent).toMatch(new RegExp('^' + (i + 1) + '\\. '));
    }
    const list = document.getElementById('words')!;
    expect(list).toBeVisible();
    expect(list.querySelectorAll('li button')).toHaveLength(36);
    fireEvent.click(within(list).getByText('Як тебе́ зва́ти?'));
    expect(listen).toHaveBeenLastCalledWith('/audio/a1/lesson-03/yak-tebe-zvaty.mp3');
  });

  test('the cat and whale can be identified by ear without seeing a transcript or submitting on play', () => {
    const { container } = render(<Speech files={paths} sources={paths} words={vocabulary}>
      <AnimalChoice number={1} clip={w.kyt} />
    </Speech>);
    fireEvent.click(screen.getByRole('button', { name: /Play the prompt/ }));
    expect(listen).toHaveBeenCalledWith(paths.kyt);
    expect(container.innerHTML).not.toMatch(/\p{Script=Cyrillic}|\.mp3/u);
    expect(screen.queryByRole('status')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Cat' }));
    expect(screen.getByRole('status')).toHaveTextContent('Try again');
    expect(screen.getByRole('status')).not.toHaveTextContent(w.kyt.uk);
    expect(container.innerHTML).not.toContain('data-result="right"');
    fireEvent.click(screen.getByRole('button', { name: 'Show the answer' }));
    expect(screen.getByRole('status')).toHaveTextContent(w.kyt.uk);
    fireEvent.click(screen.getByRole('button', { name: 'Whale' }));
    expect(screen.getByRole('status')).toHaveTextContent('Correct');
  });

  test('number tiles cannot be reused and resetting a wrong countdown allows a spoken correction', () => {
    render(<Speech files={paths} words={vocabulary}><NumberOrder reverse /></Speech>);
    const press = (name: string) => fireEvent.click(screen.getByRole('button', { name }));
    press(w.dva.uk);
    expect(screen.getByRole('button', { name: w.dva.uk })).toBeDisabled();
    press(w.try.uk);
    press(w.odyn.uk);
    expect(screen.getByRole('status')).toHaveTextContent('Try again');
    expect(screen.getByRole('status')).not.toHaveTextContent('→');
    press('Reset');
    expect(screen.queryByRole('status')).toBeNull();
    for (const clip of [w.try,w.dva,w.odyn]) press(clip.uk);
    const feedback = screen.getByRole('status');
    expect(feedback).toHaveTextContent('Correct');
    fireEvent.click(within(feedback).getByRole('button', { name: /^Play / }));
    expect(listen).toHaveBeenCalledWith(paths.reverse);
  });

  test('a mismatched reply stays available and all five pairs must be solved before the whole dialogue plays', () => {
    render(<Speech files={paths} words={vocabulary}><Match /></Speech>);
    const buttons = screen.getAllByRole('button');
    fireEvent.click(buttons[0]);
    fireEvent.click(buttons[1]);
    expect(screen.getByRole('status')).toHaveTextContent('Try again');
    expect(buttons[1]).toBeEnabled();
    for (const [i,answer] of [2,0,4,1,3].entries()) {
      expect(screen.queryByRole('button', { name: /Play the conversation/ })).toBeNull();
      fireEvent.click(buttons[2*i]);
      fireEvent.click(buttons[2*answer+1]);
      expect(buttons[2*i]).toBeDisabled();
      expect(buttons[2*answer+1]).toBeDisabled();
    }
    fireEvent.click(screen.getByRole('button', { name: /Play the conversation/ }));
    expect(listen).toHaveBeenCalledWith(paths[scenes.match.take.id]);
  });

  test('asking about a portrait precedes the choice, and only the answer reveals its spoken question', () => {
    const { container } = render(<Speech files={paths} words={vocabulary}>
      <Choose rows={[[l.khtoTse, [l.tseOlena,l.tseRoman], 0]]} askFirst />
    </Speech>);
    expect(container.textContent).not.toContain(l.tseRoman.uk);
    fireEvent.click(screen.getByRole('button', { name: /asked/ }));
    expect(container.textContent).not.toContain(l.khtoTse.uk);
    fireEvent.click(screen.getByRole('button', { name: l.tseRoman.uk }));
    expect(screen.getByRole('status')).toHaveTextContent('Try again');
    expect(container.textContent).not.toContain(l.khtoTse.uk);
    fireEvent.click(screen.getByRole('button', { name: 'Show the answer' }));
    fireEvent.click(screen.getByRole('button', { name: 'Play ' + l.khtoTse.uk }));
    expect(listen).toHaveBeenCalledWith(paths[l.khtoTse.id]);
  });

  test('the camera choice waits for both number rows, accepts only the countdown and clears on reset', () => {
    render(<Speech files={paths} words={vocabulary}><Countdown /></Speech>);
    const [rise,fall] = screen.getAllByRole('group');
    const order = (row: HTMLElement, clips: typeof w.try[]) => {
      for (const clip of clips) fireEvent.click(within(row).getByRole('button', { name: clip.uk }));
    };
    order(rise, [w.odyn,w.dva,w.try]);
    expect(screen.queryByRole('button', { name: 'Photograph with row 1' })).toBeNull();
    order(fall, [w.try,w.dva,w.odyn]);
    fireEvent.click(screen.getByRole('button', { name: 'Photograph with row 1' }));
    expect(screen.getByText('Try again')).toBeVisible();
    fireEvent.click(screen.getByRole('button', { name: 'Photograph with row 2' }));
    expect(screen.getByText('✓ Correct 📷')).toBeVisible();
    fireEvent.click(within(fall).getByRole('button', { name: 'Reset' }));
    expect(screen.queryByText('✓ Correct 📷')).toBeNull();
  });

  test('the drink note stays handwritten and silent until a picture is chosen', () => {
    const { container } = render(<Speech files={paths} sources={paths} words={vocabulary}><DrinkNote /></Speech>);
    expect(container.innerHTML).not.toContain(l.drinks.uk);
    expect(container.querySelector('[data-say]')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: /Water nearby/ }));
    expect(screen.getByRole('status')).toHaveTextContent('Try again');
    expect(container).not.toHaveTextContent(l.drinks.uk);
    fireEvent.click(screen.getByRole('button', { name: 'Show the answer' }));
    expect(container).toHaveTextContent(l.drinks.uk);
    fireEvent.click(screen.getByRole('button', { name: /Coffee nearby/ }));
    expect(screen.getByRole('status')).toHaveTextContent('Correct');
    fireEvent.click(screen.getByRole('button', { name: 'Play ' + l.drinks.uk }));
    expect(listen).toHaveBeenCalledWith(paths[l.drinks.id]);
  });

  test('the handwritten note has neither a transcript nor a reading until every question has been attempted', () => {
    const { container } = render(<Speech files={paths} sources={paths} words={vocabulary}><Note /></Speech>);
    const questions = screen.getAllByRole('group');
    expect(questions).toHaveLength(4);
    expect(container.querySelector('[data-say]')).toBeNull();
    for (const question of questions) {
      expect(container.innerHTML).not.toContain(l.noteParents.uk);
      fireEvent.click(within(question).getAllByRole('button')[0]);
      const reveal = within(question).queryByRole('button', { name: 'Show the answer' });
      if (reveal) {
        expect(container.innerHTML).not.toContain(l.noteParents.uk);
        fireEvent.click(reveal);
      }
    }
    expect(container).toHaveTextContent(l.noteParents.uk);
    fireEvent.click(screen.getAllByRole('button', { name: 'Play the recording' })[1]);
    expect(listen).toHaveBeenCalledWith(paths[l.noteParents.id]);
  });
});
