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
import { exercises, keyboard, lesson, recordings } from '@site/src/data/a1/lessons/lesson-04/lesson';
import { parseProse, soundsForEveryText } from '@site/src/trail-post/lesson/lesson';
import { soundsForBlock } from '@site/src/trail-post/lesson/texts';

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
  test('defect class: a local recording is unlisted, unused, joined from pieces or uncredited', () => {
    const files = readdirSync(resolve(__dirname, '../../public/audio/a1/lesson-04')).sort();
    const aloud = soundsForEveryText(lesson);
    expect(aloud).toBeTruthy();
    const used = new Set([
      ...strings(blocks),
      ...prose.flatMap((text) => parseProse(text, lesson.sounds, aloud || undefined)).flatMap(strings),
      ...blocks.flatMap((block) => 'exercise' in block ? soundsForBlock(block, aloud || []).map(({ url }) => url) : []),
    ]);
    for (const file of files) {
      expect(recordings, file).toHaveProperty([file.replace(/\.mp3$/, ''), 'source']);
      expect(used, file).toContain(`/audio/a1/lesson-04/${file}`);
    }
    for (const recording of Object.values(recordings)) expect(recording).not.toHaveProperty('parts');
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
    const names = { anna: 'Anna Ohoiko' };
    for (const { voice } of Object.values(recordings)) {
      const readers = voice.startsWith('computer-') ? voice.split(' and ').map((part) => part.replace('computer-', '')) : [names[voice as keyof typeof names]];
      for (const reader of readers) expect(lesson.credits.text.join(' ')).toContain(reader);
    }
  });

  test('defect class: Mariia, Andrii or the shop assistant changes voice, or a whole conversation is credited to other voices', () => {
    const voices: Record<string, string> = { Mariia: 'computer-Achernar', Andrii: 'computer-Puck', 'Shop assistant': 'computer-Leda' };
    const talks = blocks.flatMap((block) => 'table' in block && block.conversation ? [block] : []);
    expect(talks).toHaveLength(2);
    for (const { table, conversation } of talks) {
      const said = table.map(([speaker, line]) => {
        const { voice } = recordings[line.slice(1, -1) as keyof typeof recordings];
        expect(voice, line).toBe(voices[speaker]);
        return voice;
      });
      const whole = conversation!.url.split('/').at(-1)!.replace('.mp3', '') as keyof typeof recordings;
      expect(recordings[whole].voice).toBe([...new Set(said)].join(' and '));
    }
  });

  test('defect class: the shop table and practice disagree about who greets first or which take they play', () => {
    const shop = lesson.parts.find(({ id }) => id === 'shop')!;
    const table = shop.blocks.find((block) => 'table' in block)!;
    const practice = shop.blocks.find((block) => 'exercise' in block && block.exercise.kind === 'talk');
    if (!practice || !('exercise' in practice) || practice.exercise.kind !== 'talk') throw new Error('Shop practice is missing');

    expect(table.table[0][0]).toBe('Shop assistant');
    expect(practice.exercise.exchanges?.[0].speaker).toBe('Shop assistant');
    expect(table.conversation?.url).toMatch(/\/conversation-lesson-04-shop\.mp3$/);
    expect(practice.exercise.conversation).toEqual(table.conversation);
    expect(table.table.map((row) => {
      const line = parseProse(row[1], lesson.sounds)[0];
      return line.type === 'sound' ? line.sound : undefined;
    })).toEqual(practice.exercise.exchanges?.map(({ audioUrl, text }) => ({ url: audioUrl, text })));
  });

  test('defect class: a whole conversation can be played before each of its lines had its own button and its meaning', () => {
    const talks = blocks.flatMap((block, at) => ('table' in block && block.conversation ? [{ block, at }] : []));
    expect(talks).toHaveLength(2);
    const aloud = soundsForEveryText(lesson) || undefined;
    for (const { block, at } of talks) {
      const before = blocks.slice(0, at).flatMap((earlier) => ('p' in earlier ? [parseProse(earlier.p, lesson.sounds, aloud)] : []));
      for (const row of block.table) {
        const line = parseProse(row[1], lesson.sounds)[0];
        if (line.type !== 'sound') throw new Error(`${row[1]} is no recording`);
        const places = before.flatMap((tokens) => tokens.flatMap((token, index) => (
          token.type === 'sound' && token.sound.url === line.sound.url ? [tokens[index + 1]] : [])));
        expect(places, line.sound.text).not.toHaveLength(0);
        const known = [recordings['dobryi-den'], recordings['do-pobachennia']].some(({ uk }) => uk === line.sound.text);
        const explained = places.some((next) => next?.type === 'text' && /^\s(?:means )?“[^”]+[.?!]”/.test(next.text));
        expect(known || explained, `${line.sound.text} has no meaning beside it`).toBe(true);
      }
      const exercise = blocks.findIndex((other) => 'exercise' in other && other.exercise.kind === 'talk' && other.exercise.conversation === block.conversation);
      if (exercise >= 0) expect(exercise).toBeGreaterThan(at);
    }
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
        const lines = passage.blocks.flatMap((block) => 'p' in block ? parseProse(block.p, lesson.sounds, soundsForEveryText(lesson) || undefined) : []);
        expect(lines).toContainEqual(expect.objectContaining({ type: 'sound', sound: item.sounds[0] }));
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
