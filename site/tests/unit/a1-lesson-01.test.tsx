import { readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test } from 'vitest';
import ClipPlayer from '@site/src/components/ClipPlayer';
import Handwriting from '@site/src/components/Handwriting';
import { layoutHandwriting } from '@site/src/components/handwriting';
import { MarkTheWordsActivity } from '@site/src/components/MarkTheWords';
import Quiz, { QuizQuestion } from '@site/src/components/Quiz';
import TypeWords, { typingReply } from '@site/src/components/TypeWords';
import Unjumble, { UnjumbleQuestion } from '@site/src/components/Unjumble';
import * as lesson from '@site/src/data/a1/lessons/lesson-01/lesson';

const { clips, ear, exercises, handwriting, keyboard, letters, reading, words } = lesson;
const source = (path: string) => readFileSync(resolve(__dirname, '../../src', path), 'utf8');
const page = source('pages/preview/a1-lesson-01.astro');

const strings = (value: unknown): string[] =>
  typeof value === 'string' ? [value] : value && typeof value === 'object' ? Object.values(value).flatMap(strings) : [];
const untaught = (value: unknown, step = 3) => {
  const taught = new Set<string>(letters.filter((letter) => letter.step <= step).map((letter) => letter.lower));
  return strings(value).filter((text) => [...text.toLowerCase()].some((char) => /\p{Script=Cyrillic}/u.test(char) && !taught.has(char)));
};
const questions = [
  ...exercises.listen, ...exercises.readTwo, ...exercises.readAll, ...exercises.pictures, ...exercises.check, ...exercises.longListen,
];
const builds = [...exercises.buildWords, ...exercises.buildSentences, ...exercises.moreWords];
const plain = (text: string) => text.replace(/\u0301/g, '').toLowerCase();

beforeEach(() => { document.documentElement.dataset.chromeLocale = 'en'; });
afterEach(cleanup);

describe('A1 lesson 1: what the learner reads and hears', () => {
  test('defect class: a string for reading uses a letter that is not taught yet', () => {
    const { ear: listening, ...forReading } = lesson;
    expect(letters.map((letter) => letter.lower).sort()).toEqual([...'амтоук'].sort());
    expect(untaught(listening).length).toBeGreaterThan(0); // the check does see other letters
    expect(untaught(forReading)).toEqual([]);
    expect(untaught([reading.mum, handwriting.one, exercises.find[0]], 1)).toEqual([]);
    expect(untaught([reading.dad, reading.first, handwriting.two, exercises.find[1], exercises.readTwo, exercises.buildWords], 2)).toEqual([]);
    // The page and the drawings hold no Ukrainian of their own, so nothing escapes the check above.
    expect(page + source('data/a1/lessons/lesson-01/pictures.ts')).not.toMatch(/\p{Script=Cyrillic}/u);
  });

  test('defect class: untaught words are shown without a visible listening mark', () => {
    const body = page.slice(page.indexOf('<article'));
    const uses = [...body.matchAll(/\bear\.(talk|phrases)/g)];
    expect(uses.length).toBeGreaterThanOrEqual(5);
    for (const { index } of uses) {
      expect(body.slice(0, index).split('\n').slice(-4).join('\n'), body.slice(index, index + 40)).toContain('👂');
    }
  });

  test('defect class: the header or a video still shows letters that are not taught yet', () => {
    expect(page.slice(page.indexOf('<header>'), page.indexOf('</header>'))).not.toMatch(/lang="uk"|letters\.map|upper|lower/);
    expect(page).not.toMatch(/YouTubeVideo|img\.youtube/); // the thumbnails and slides carry untaught words
  });

  test('defect class: a line of the talk is played with the voice of the other friend, or is taken from a publisher', () => {
    expect(ear.talk.map(({ text }) => text)).toEqual([ear.phrases[0].uk, ear.phrases[1].uk, ear.phrases[2].uk]);
    for (const { speaker, audioEpisode } of ear.talk) expect(audioEpisode).toMatch(new RegExp(`^${speaker} `));
    // No line of the podcast talk that the first version showed.
    expect(strings(lesson).map(plain).filter((text) => /чудово|рада тебе|я теж|а у тебе/.test(text))).toEqual([]);
  });

  test('defect class: the name of the voice beside a question gives the answer away', () => {
    expect(page).toMatch(/\[data-activity='listening-host'\]\) \[class\*='clipCredit'\] \{ display: none; \}/);
  });

  test('defect class: a picture clue is taught as the meaning of here or there', () => {
    expect(strings(exercises).filter((text) => /(тут|там) is (for )?(next|far)/.test(text))).toEqual([]);
  });

  test('defect class: a word is met once and never comes back', () => {
    const used = strings([exercises, reading.places, reading.neighbour, handwriting]).map(plain);
    for (const { uk } of words) {
      const returns = used.filter((text) => text.split(/[^а-я]+/u).includes(plain(uk))).length;
      expect(returns, uk).toBeGreaterThanOrEqual(3);
    }
  });

  test('defect class: a sound needs another host, is missing, is joined from pieces or has no licence credit', () => {
    const files = readdirSync(resolve(__dirname, '../../public/audio/a1/lesson-01')).sort();
    expect(Object.values(clips).map(({ audioUrl }) => audioUrl.split('/').pop()).sort()).toEqual(files);
    for (const [name, clip] of Object.entries(clips)) {
      expect(clip.audioUrl, name).toMatch(/^\/audio\/a1\/lesson-01\/[a-z-]+\.mp3$/);
      expect(clip, name).not.toHaveProperty('audioStart'); // a clip is always one whole recording
      expect(clip.sourceUrl, name).toMatch(/^https:\/\/commons\.wikimedia\.org\/wiki\/File:Uk-/);
      expect(clip.sourceEpisode, name).toContain('CC BY 3.0 US');
      const { getByRole, unmount } = render(<ClipPlayer {...clip} label={name} isUkrainian={false} />);
      expect(getByRole('button', { name: `Play clip: ${name}` })).toBeEnabled();
      unmount();
    }
    expect(words.every(({ clip }) => clip)).toBe(true);
    const links = strings(lesson).filter((text) => /^https?:/.test(text)).map((text) => new URL(text).hostname);
    expect([...new Set(links)].sort()).toEqual(['commons.wikimedia.org', 'creativecommons.org']);
    expect(page + source('data/a1/lessons/lesson-01/lesson.ts')).not.toMatch(/buzzsprout|rocketcdn/);
  });

  test('defect class: the preview is indexed, or its minutes leave the planned 40 to 60', () => {
    expect(page).toContain('<meta slot="head" name="robots" content="noindex, nofollow" />');
    const times = [...page.matchAll(/'[^']+', (\d+)\]/g)].map((match) => Number(match[1]));
    expect(times).toHaveLength(9);
    const total = times.reduce((sum, time) => sum + time, 0);
    expect(total).toBeGreaterThanOrEqual(40);
    expect(total).toBeLessThanOrEqual(60);
  });
});

describe('A1 lesson 1: directions, help and feedback for a beginner', () => {
  const cyrillic = (root: Element) => [root.textContent!, ...[...root.querySelectorAll('[aria-label], [title], [placeholder]')]
    .flatMap((node) => ['aria-label', 'title', 'placeholder'].map((name) => node.getAttribute(name) ?? ''))]
    .filter((text) => /\p{Script=Cyrillic}/u.test(text));

  test('defect class: with a Ukrainian site the quiz directions, help or feedback turn Ukrainian', () => {
    document.documentElement.dataset.chromeLocale = 'uk';
    const item = exercises.listen[0]; // all its own text is English, so any Cyrillic is a control
    const site = render(<Quiz questions={[item]} instruction="Listen and choose." />);
    expect(cyrillic(site.container)).not.toEqual([]); // the check does see a Ukrainian control
    site.unmount();
    for (const { text } of item.options) {
      const { container, unmount } = render(<Quiz englishOnly questions={[item]} instruction="Listen and choose." />);
      fireEvent.click(screen.getByRole('button', { name: 'Activity help' }));
      expect(container).toHaveTextContent('Select the correct answer');
      expect(cyrillic(container)).toEqual([]);
      fireEvent.click(screen.getByRole('button', { name: text }));
      expect(container.querySelector('[data-activity="quiz-feedback"]')).not.toBeNull();
      expect(cyrillic(container)).toEqual([]);
      unmount();
    }
  });

  test('defect class: with a Ukrainian site the building exercise turns Ukrainian', () => {
    document.documentElement.dataset.chromeLocale = 'uk';
    const item = { words: 'here. / is / Mum', answer: 'Mum is here.', hint: 'a stand-in without Ukrainian' };
    const { container } = render(<Unjumble englishOnly items={[item]} instruction="Build the sentence." />);
    const tiles = () => within(container.querySelector('[data-activity="word-bank"]') as HTMLElement).getAllByRole('button');
    for (const part of ['is', 'Mum', 'here.']) fireEvent.click(tiles().find((tile) => tile.textContent === part)!);
    fireEvent.click(screen.getByRole('button', { name: 'Check Answer' }));
    expect(container.querySelector('[data-activity="feedback"]')).toHaveAttribute('data-correct', 'false');
    expect(cyrillic(container)).toEqual([]);
  });

  test('defect class: an activity on the page is left to follow the site language', () => {
    const tags = [...page.matchAll(/<(Quiz|Unjumble|ClipPlayer|DialogueBox)\b[^\n]*?\/>/g)];
    expect(tags.length).toBe([...page.matchAll(/<(Quiz|Unjumble|ClipPlayer|DialogueBox)\b/g)].length);
    for (const [tag, name] of tags) expect(tag).toContain(name === 'Quiz' || name === 'Unjumble' ? ' englishOnly ' : 'isUkrainian={false}');
  });
});

describe('A1 lesson 1: every exercise takes the right answer and explains a wrong one', () => {
  test.each(questions.map((item, index) => [`${index + 1}. ${item.question}`, item] as const))('defect class: wrong key or no reason, question %s', (_name, item) => {
    const correctIndex = item.options.findIndex((option) => option.correct);
    expect(item.options.filter((option) => option.correct)).toHaveLength(1);
    item.options.forEach((option, index) => {
      const { container, unmount } = render(
        <QuizQuestion question={item.question} options={item.options.map(({ text }) => text)} correctIndex={correctIndex} optionWhy={item.optionWhy} optionMedia={item.option_media} image={item.image} />,
      );
      const choices = within(container.querySelector('[data-activity="quiz-options"]') as HTMLElement).getAllByRole('button').filter((button) => !button.getAttribute('aria-label'));
      const label = item.option_media ? `Clip ${index + 1}` : option.text;
      fireEvent.click(choices.find((button) => button.textContent === label)!);
      const feedback = container.querySelector('[data-activity="quiz-feedback"]')!;
      const reason = feedback.querySelector('[data-activity="quiz-option-why"]')!.textContent!;
      // Clip choices are renumbered after mixing, so there the shown reason tells which clip it was.
      if (item.option_media) expect(item.optionWhy).toContain(reason);
      else expect(reason).toBe(item.optionWhy[index]);
      expect(feedback).toHaveAttribute('data-correct', String(reason === item.optionWhy[correctIndex]));
      unmount();
    });
  });

  test.each(builds)('defect class: tiles cannot build the answer, $answer', (item) => {
    const solve = (parts: string[]) => {
      const { container, unmount } = render(<UnjumbleQuestion {...item} />);
      for (const part of parts) {
        const bank = container.querySelector('[data-activity="word-bank"]') as HTMLElement;
        fireEvent.click(within(bank).getAllByRole('button').find((tile) => tile.textContent === part)!);
      }
      fireEvent.click(screen.getByRole('button', { name: 'Check Answer' }));
      const result = container.querySelector('[data-activity="feedback"]')!.getAttribute('data-correct');
      unmount();
      return result;
    };
    const sentence = item.answer.includes(' ');
    const right = sentence ? item.answer.split(' ') : [...item.answer.replace(/\u0301/g, '')];
    expect(solve(right)).toBe('true');
    expect(solve([right[right.length - 1], ...right.slice(0, -1)])).toBe('false');
  });

  test.each([...exercises.find, exercises.moreMarks])('defect class: hunt does not have the promised matches, or calls letters words, $text', ({ text, correctWords }) => {
    const letterHunt = correctWords.length === 2;
    const unit = letterHunt ? 'letters' : 'words';
    const { container } = render(<MarkTheWordsActivity text={text} correctWords={correctWords} unit={letterHunt ? 'letters' : undefined} />);
    const marks = screen.getAllByRole('button').filter((mark) => mark.getAttribute('aria-pressed') !== null);
    const right = marks.filter((mark) => correctWords.includes(mark.textContent!));
    expect(right).toHaveLength(3);
    fireEvent.click(marks.find((mark) => !right.includes(mark))!);
    fireEvent.click(screen.getByRole('button', { name: 'Check Answer' }));
    expect(container).toHaveTextContent('1 incorrect');
    expect(container).toHaveTextContent(`Correct ${unit}: ${correctWords.join(', ')}`);
    fireEvent.click(screen.getByRole('button', { name: 'Try Again' }));
    right.forEach((mark) => fireEvent.click(mark));
    fireEvent.click(screen.getByRole('button', { name: 'Check Answer' }));
    expect(container).toHaveTextContent(`You found all the correct ${unit}`);
  });

  test('defect class: the page keyboard cannot type an answer, or a wrong answer passes', () => {
    render(<TypeWords items={exercises.type} rows={keyboard} />);
    const press = (name: string) => fireEvent.click(screen.getByRole('button', { name }));
    exercises.type.forEach((item, index) => {
      press('м');
      press('м');
      press('Check');
      expect(screen.getByRole('status')).toHaveTextContent(/Look at letter|extra/);
      press('Delete');
      press('Delete');
      for (const char of item.answers[0]) press(char === ' ' ? 'Space' : char);
      press('Check');
      expect(screen.getByRole('status')).toHaveTextContent('Right!');
      if (index < exercises.type.length - 1) press('Next');
    });
    press('Start again');
    expect(screen.getByRole('textbox', { name: 'mum' })).toHaveValue('');
  });

  test('defect class: typing help names the wrong place', () => {
    expect(typingReply('Мама тут.', ['мама тут', 'мама там'])).toBe('');
    expect(typingReply('мама там', ['мама тут', 'мама там'])).toBe('');
    expect(typingReply('мамо', ['мама'])).toBe('Not yet. Look at letter 4.');
    expect(typingReply('татотам', ['тато там'])).toContain('space');
    expect(typingReply('тато ту', ['тато там'])).toBe('Not yet. Look at letter 6.');
    expect(typingReply('мам', ['мама'])).toContain('missing');
    expect(typingReply('мамаа', ['мама'])).toContain('extra');
    expect(typingReply('mama', ['мама'])).toContain('English letters');
  });

  test('defect class: a mark inside a word passes, or a full stop at the end fails', () => {
    for (const typed of ['м.а?!ма', 'ма,ма', '.мама', 'тато. там']) expect(typingReply(typed, ['мама', 'тато там']), typed).toContain('mark inside');
    for (const typed of ['мама', 'Мама.', 'мама ', 'Тато там.', 'тато там!']) expect(typingReply(typed, ['мама', 'тато там']), typed).toBe('');
  });

  test('defect class: a question mark passes where the learner tells something', () => {
    for (const { answers } of [...exercises.type, ...exercises.aboutYou]) {
      for (const answer of answers) {
        for (const end of ['', '.', ' .']) expect(typingReply(answer + end, answers), answer + end).toBe('');
        for (const end of ['?', ' ?', '?.', '?!']) expect(typingReply(answer + end, answers), answer + end).toContain('here you are telling');
      }
    }
    expect(typingReply('мама тут?', ['мама тут?'])).toBe('');
    expect(typingReply('мама тут', ['мама тут?'])).toContain('end with a question mark');
    render(<TypeWords items={[exercises.type.at(-1)!]} rows={keyboard} />);
    fireEvent.change(screen.getByRole('textbox'), { target: { value: 'Тато там?' } });
    fireEvent.click(screen.getByRole('button', { name: 'Check' }));
    expect(screen.getByRole('status')).toHaveTextContent('here you are telling');
    expect(screen.getByRole('status')).not.toHaveTextContent('Right!');
  });

  test('defect class: a right one-word answer is called a spelling mistake', () => {
    for (const { answers } of exercises.aboutYou) {
      for (const typed of ['тут', 'Там.']) expect(typingReply(typed, answers)).toBe('That word is right. Now type the whole sentence.');
    }
    expect(page).toContain('Type a full sentence for each one');
  });

  test('defect class: a joined word has a gap between two letters', () => {
    const numbers = (d: string) => d.match(/-?[\d.]+/g)!.map(Number);
    for (const text of ['мама', 'тато', 'тут', 'там', 'так', 'мак', 'Мама', 'Тато', 'Мак']) {
      let ends: number[][] = [];
      [...text].forEach((_, index) => {
        const before = layoutHandwriting(text.slice(0, index)).strokes.length;
        const letter = layoutHandwriting(text.slice(0, index + 1)).strokes.slice(before);
        const [startX, startY] = numbers(letter[0].d);
        if (index) {
          const gap = Math.min(...ends.map(([x, y]) => Math.hypot(x - startX - letter[0].x, y - startY)));
          expect(gap, `${text}, letter ${index + 1}`).toBeLessThan(1);
        }
        ends = letter.map(({ d, x }) => [numbers(d).at(-2)! + x, numbers(d).at(-1)!]);
      });
    }
    // The bowls of а and о have to touch the joining line, not start beside it.
    for (const letter of 'ао') expect(layoutHandwriting(letter).strokes[0].d).toMatch(/^M0 53 /);
    expect(() => layoutHandwriting('привіт')).toThrow('No handwriting');
  });

  test('defect class: a letter is joined before its print is shown, or a word is only traced', () => {
    for (const { upper, lower } of letters) {
      const { strokes } = layoutHandwriting(`${upper} ${lower}`, true);
      expect(strokes.map(({ number }) => number!.text).filter((text) => text === '1')).toHaveLength(2);
    }
    expect(page.indexOf('lines={pads.print}')).toBeGreaterThan(0);
    expect(page.indexOf('lines={pads.print}')).toBeLessThan(page.indexOf('lines={pads.joined}'));
    const steps = [handwriting.one, handwriting.two, handwriting.three];
    expect(steps.flatMap(({ print }) => print)).toEqual(letters.map(({ upper, lower }) => `${upper} ${lower}`));
    render(<Handwriting lines={handwriting.one.joined} copy={handwriting.one.copy} />);
    const line = screen.getByRole('img', { name: 'Empty line for мама' });
    const drawn = line.querySelectorAll('path').length;
    fireEvent.click(screen.getByRole('button', { name: 'Compare with мама' }));
    expect(line.querySelectorAll('path').length).toBeGreaterThan(drawn);
  });

  test('defect class: tracing leaves no ink', () => {
    render(<Handwriting lines={['мама']} />);
    const pad = screen.getByRole('img', { name: 'Joined handwriting to trace: мама' });
    const clear = screen.getByRole('button', { name: 'Clear мама' });
    expect(clear).toBeDisabled();
    fireEvent.pointerDown(pad, { pointerId: 1, isPrimary: true, button: 0, clientX: 5, clientY: 5 });
    fireEvent.pointerMove(pad, { pointerId: 1, clientX: 20, clientY: 9 });
    expect(pad.lastElementChild!.children).toHaveLength(1);
    fireEvent.click(clear);
    expect(pad.lastElementChild!.children).toHaveLength(0);
  });
});
