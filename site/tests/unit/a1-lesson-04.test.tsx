import { readdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import Handwriting from '@site/src/components/Handwriting';
import HandwritingGuide from '@site/src/components/HandwritingGuide';
import { layoutHandwriting } from '@site/src/components/letterStrokes';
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

beforeEach(() => { play.mockClear(); });
afterEach(cleanup);

describe('A1 lesson 4: recordings', () => {
  test('defect class: a recording is missing, unused, joined from pieces or uncredited', () => {
    const files = readdirSync(resolve(__dirname, '../../public/audio/a1/lesson-04')).sort();
    expect(Object.keys(own).map((key) => `${key}.mp3`).sort()).toEqual(files);
    const used = new Set([...strings(blocks), ...prose.flatMap((text) => parseProse(text, lesson.sounds)).flatMap(strings)].filter((text) => text.startsWith('/audio/')));
    for (const [key, recording] of Object.entries(recordings)) {
      expect(recording, key).not.toHaveProperty('parts');
      expect(used, key).toContain(`/audio/a1/lesson-0${key in own ? 4 : 1}/${key}.mp3`);
    }
    for (const { statement, sound, pictureWord, isTrue, image } of exercises.isItTrue) {
      const words = statement.replace(/\.$/, '').split(' ');
      expect(words.includes(pictureWord ?? sound.text) !== words.includes('не'), statement).toBe(isTrue);
      if (isTrue) {
        expect(sound.text).toBe(statement);
      } else {
        const pictured = image.alt.includes('ГОТЕЛЬ') ? recordings.hotel : image.alt.includes('pigeon') ? recordings.holub : recordings.muzei;
        expect(sound.text, image.alt).toBe(pictured.uk);
      }
      expect(Object.values(lesson.sounds)).toContainEqual(sound);
    }
    const names = { anna: 'Anna Ohoiko', halia: 'Halia Raptova', zhenia: 'Zhenia Muzyka', tohaomg: 'Tohaomg', 'computer-Leda': 'Leda', 'computer-Puck': 'Puck' };
    for (const { voice } of Object.values(recordings)) expect(lesson.credits.text.join(' ')).toContain(names[voice]);
  });

  test('defect class: a rejected take still plays, or its line disappears from print', () => {
    const lines = prose.flatMap((text) => parseProse(text, lesson.sounds));
    const printed = lines.flatMap((token) => token.type === 'text' ? [token.text] : []).join(' ');
    expect(printed).toContain('Приві́т! Як спра́ви?');
    expect(printed).toContain('Де Андрі́й?');
    expect(lines).not.toContainEqual(expect.objectContaining({ type: 'sound', sound: expect.objectContaining({ text: 'Приві́т! Як спра́ви?' }) }));
    expect(lines).not.toContainEqual(expect.objectContaining({ type: 'sound', sound: expect.objectContaining({ text: 'Де Андрі́й?' }) }));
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

const questions = (['missing', 'forestOrElk', 'whichOne', 'onTheStreet', 'passage', 'check'] as const)
  .flatMap((name) => exercises[name].map((item, index) => [`${name} ${index + 1}`, item] as const));

describe('A1 lesson 4: every exercise can be solved', () => {
  test.each(questions)('defect class: a choice is graded wrong, gives no reason or plays an incomplete answer, %s', (_name, item) => {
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
      const right = item.options.find(({ correct }) => correct)!.text;
      if (/\p{Script=Cyrillic}.* \p{Script=Cyrillic}/u.test(right)) {
        expect(item.sounds[0].text).toBe(right);
        expect(Object.values(lesson.sounds)).toContainEqual({ text: right, url: played()[0] });
      }
      if (exercises.passage.includes(item)) {
        const passage = lesson.parts.find(({ id }) => id === 'names')!;
        const lines = passage.blocks.flatMap((block) => 'p' in block ? parseProse(block.p, lesson.sounds) : []);
        expect(lines).toContainEqual({ type: 'sound', sound: item.sounds[0] });
        expect(item.sounds[0].text).toMatch(/\s/);
      }
      unmount();
    });
  });

  test('defect class: the key of exercise 1 names a word that has the letter, or a second word of the row lacks it', () => {
    for (const { question, options } of exercises.missing) {
      const letter = question.match(/\*\*(.)\*\*/)![1];
      for (const { text, correct } of options) expect(!text.toLowerCase().includes(letter), `${letter}: ${text}`).toBe(correct);
    }
  });

  test.each(exercises.sentences)('defect class: a tile is split or loses its punctuation, so the sentence cannot be built, $answer', (item) => {
    const { container } = render(<UnjumbleQuestion {...item} isUkrainian={false} />);
    for (const word of item.answer.split(' ')) {
      fireEvent.click(within(hook(container, 'word-bank')).getAllByRole('button').find(({ textContent }) => textContent === word)!);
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

  test('defect class: a stroke or the number of an arrow is cut by the edge of its drawing or of the practice field', () => {
    const { container } = render(<><HandwritingGuide {...exercises.writeGuide} /><Handwriting guided lines={exercises.write.lines} copy={exercises.write.copy} /></>);
    const drawings = [...container.querySelectorAll('svg[role="img"]')];
    const fields = exercises.write.lines.length + 1; // the last one is empty, for the copy
    expect(drawings).toHaveLength(6 * 4 - 1 + exercises.writeGuide.words.length + fields);
    const pen = 2; // half the width of a stroke, and a little air
    for (const drawing of drawings) {
      const [left, top, width, height] = drawing.getAttribute('viewBox')!.split(' ').map(Number);
      const name = drawing.getAttribute('aria-label')!;
      for (const path of drawing.querySelectorAll('g[transform^="skewX"] path')) {
        const shift = Number((path.getAttribute('transform') ?? path.parentElement!.getAttribute('transform'))!.match(/translate\(([-\d.]+)/)![1]);
        let last = [0, 0];
        for (const command of path.getAttribute('d')!.match(/[MLCVH][^MLCVHh]+/g)!) {
          const values = numbers(command);
          last = command[0] === 'V' ? [last[0], values[0]] : command[0] === 'H' ? [values[0], last[1]] : values.slice(-2);
          const x = shift + last[0] - last[1] * Math.tan((25 * Math.PI) / 180);
          expect(Math.min(x - left, left + width - x, last[1] - top, top + height - last[1]), `${name}, ${path.getAttribute('d')}`).toBeGreaterThanOrEqual(pen);
        }
      }
      for (const number of [...drawing.querySelectorAll('text')].filter(({ textContent }) => /^\d$/.test(textContent!))) {
        const [x, y] = ['x', 'y'].map((key) => Number(number.getAttribute(key)));
        expect(Math.min(x - 3 - left, left + width - x - 3, y - 7 - top, top + height - y), `${name}, ${number.textContent}`).toBeGreaterThanOrEqual(3);
      }
    }
  });
});
