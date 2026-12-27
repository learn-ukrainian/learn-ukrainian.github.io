import { readdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import DivideWords from '@site/src/components/DivideWords';
import HandwritingGuide from '@site/src/components/HandwritingGuide';
import { layoutHandwriting } from '@site/src/components/letterStrokes';
import { QuizQuestion } from '@site/src/components/Quiz';
import TypeWords from '@site/src/components/TypeWords';
import { exercises, keyboard, lesson, own, recordings } from '@site/src/data/a1/lessons/lesson-03/lesson';
import { parseProse } from '@site/src/trail-post/lesson/lesson';

/**
 * What scripts/a1_course/check.py cannot see in the built page of lesson 3: what happens after a click, the shape of the
 * handwriting, and what a picture shows. That check covers the words, the stress, the credits and the answer keys.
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
const numbers = (d: string) => d.match(/-?[\d.]+/g)!.map(Number);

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
  test('defect class: a joined word has a gap between two letters', () => {
    const joins = exercises.writeGuide.letters.map(({ small, next }) => small + next);
    expect(joins).toEqual(['пр', 'ри', 'ив', 'ві', 'хт', 'де']);
    for (const text of ['хто', 'він', 'вода', 'привіт', ...joins]) {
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

  test('defect class: the round stroke of capital Р closes on its stem or falls below the middle line', () => {
    const [stem, round] = layoutHandwriting('Р').strokes.map(({ d }) => numbers(d));
    const [x, y] = round.slice(-2);
    expect(x - stem[0]).toBeGreaterThan(5);
    expect(y).toBeLessThan(36);
  });

  test('defect class: a letter has no lesson before its practice, or a number of an arrow is cut by the edge of its drawing', () => {
    const { container } = render(<HandwritingGuide {...exercises.writeGuide} />);
    for (const letter of exercises.write.lines.slice(0, 6).flatMap((line) => line.split(' '))) {
      expect(screen.getByRole('img', { name: `${letter === letter.toLowerCase() ? 'small' : 'capital'} ${letter} in handwriting` })).toBeInTheDocument();
    }
    const arrows = [...container.querySelectorAll('svg text')].filter(({ textContent }) => /^\d$/.test(textContent!));
    expect(arrows.length).toBeGreaterThan(30);
    for (const number of arrows) {
      const [left, top, width, height] = number.closest('svg')!.getAttribute('viewBox')!.split(' ').map(Number);
      const [x, y] = ['x', 'y'].map((name) => Number(number.getAttribute(name)));
      expect(Math.min(x - 3 - left, left + width - x - 3, y - 7 - top, top + height - y), `${number.closest('svg')!.getAttribute('aria-label')}, ${number.textContent}`).toBeGreaterThanOrEqual(3);
    }
  });

  test('defect class: a stroke is cut by the bottom of its drawing, as the tail of р was in the join of п and р', () => {
    const { container } = render(<HandwritingGuide {...exercises.writeGuide} />);
    const drawings = [...container.querySelectorAll('svg[role="img"]')];
    expect(drawings).toHaveLength(6 * 4 + exercises.writeGuide.words.length);
    for (const drawing of drawings) {
      const [, top, , height] = drawing.getAttribute('viewBox')!.split(' ').map(Number);
      // V has one height, H and h have none, and in the others every second number is one; a curve stays within its points.
      const heights = [...drawing.querySelectorAll('g > path[class*="stroke"]')].flatMap((path) => {
        const d = path.getAttribute('d')!;
        expect(d).toMatch(/^M[MLCVHh\d\s.,-]+$/);
        return d.match(/[MLCV][^MLCVHh]+/g)!.flatMap((command) => numbers(command).filter((_, index) => command[0] === 'V' || index % 2));
      });
      expect(Math.max(...heights), drawing.getAttribute('aria-label')!).toBeLessThan(top + height);
    }
  });
});
