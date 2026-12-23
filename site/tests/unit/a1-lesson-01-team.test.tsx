import '@testing-library/jest-dom/vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test } from 'vitest';
import ClipPlayer from '@site/src/components/ClipPlayer';
import Handwriting from '@site/src/components/Handwriting';
import { layoutHandwriting } from '@site/src/components/handwriting';
import { MarkTheWordsActivity } from '@site/src/components/MarkTheWords';
import { QuizQuestion } from '@site/src/components/Quiz';
import TypeWords, { typingReply } from '@site/src/components/TypeWords';
import { UnjumbleQuestion } from '@site/src/components/Unjumble';
import * as lesson from '@site/src/data/a1/lessons/lesson-01-team/lesson';

const { clips, ear, exercises, handwriting, keyboard, letters, reading, words } = lesson;
const source = (path: string) => readFileSync(resolve(__dirname, '../../src', path), 'utf8');
const page = source('pages/preview/a1-lesson-01-team.astro');

const strings = (value: unknown): string[] =>
  typeof value === 'string' ? [value] : value && typeof value === 'object' ? Object.values(value).flatMap(strings) : [];
const untaught = (value: unknown, step = 3) => {
  const taught = new Set<string>(letters.filter((letter) => letter.step <= step).map((letter) => letter.lower));
  return strings(value).filter((text) => [...text.toLowerCase()].some((char) => /\p{Script=Cyrillic}/u.test(char) && !taught.has(char)));
};
const questions = [
  ...exercises.listen, ...exercises.readTwo, ...exercises.readAll, ...exercises.pictures, ...exercises.check, ...exercises.listenAgain,
];
const builds = [...exercises.buildWords, ...exercises.buildSentences, ...exercises.moreWords];
const plain = (text: string) => text.replace(/\u0301/g, '').toLowerCase();

beforeEach(() => { document.documentElement.dataset.chromeLocale = 'en'; });
afterEach(cleanup);

describe('A1 lesson 1 team: what the learner reads and hears', () => {
  test('defect class: a string for reading uses a letter that is not taught yet', () => {
    const { ear: listening, ...forReading } = lesson;
    expect(letters.map((letter) => letter.lower).sort()).toEqual([...'амтоук'].sort());
    expect(untaught(listening).length).toBeGreaterThan(0); // the check does see other letters
    expect(untaught(forReading)).toEqual([]);
    expect(untaught([ear.talk, exercises.listen], 0)).toEqual([]);
    expect(untaught([words[0], reading.mum, handwriting.one, exercises.find[0]], 1)).toEqual([]);
    expect(untaught([words[1], words[3], reading.dad, reading.handwrittenT, reading.first, handwriting.two, exercises.find[1], exercises.readTwo, exercises.buildWords], 2)).toEqual([]);
    // The page and the drawings hold no Ukrainian of their own, so nothing escapes the check above.
    expect(page + source('data/a1/lessons/lesson-01-team/pictures.ts')).not.toMatch(/\p{Script=Cyrillic}/u);
  });

  test('defect class: a listening phrase is shown without its listening mark', () => {
    const opening = page.slice(page.indexOf('<section id="hello">'), page.indexOf('</section>'));
    const dictionary = page.slice(page.indexOf('<section id="words">'), page.indexOf('<section id="check">'));
    expect(page.slice(page.indexOf('<header>'), page.indexOf('</header>'))).not.toMatch(/letters|\{upper\}|\{lower\}/);
    expect(opening).toMatch(/<div data-ear>\s*<p[^>]*>👂 By ear[^]*?exchanges=\{ear\.talk\}[^]*?<\/div>/);
    expect(opening).toContain('ear.phrases.map(({ en, slow })');
    expect(opening).not.toMatch(/\buk\b/);
    expect(dictionary).toMatch(/<h3>👂 By ear[^<]*<\/h3>\s*<ul [^>]*data-ear>[^]*?ear\.phrases\.map[^]*?text=\{uk\}[^]*?<span>\{en\}<\/span>[^]*?<\/ul>/);
    expect(page.match(/\bear\.phrases\b/g)).toHaveLength(2);
  });

  test('defect class: a word is met once and never comes back', () => {
    const used = strings([exercises, reading.places, reading.neighbour, handwriting]).map(plain);
    for (const { uk } of words) {
      const returns = used.filter((text) => text.split(/[^а-я]+/u).includes(plain(uk))).length;
      expect(returns, uk).toBeGreaterThanOrEqual(3);
    }
  });

  test('defect class: a play button without a usable recording', () => {
    const sounds = letters.flatMap(({ lower, clip }) => (clip ? [[`sound ${lower}`, clip] as const] : []));
    expect(sounds.map(([name]) => name)).toEqual(['sound а', 'sound о', 'sound у']);
    for (const [name, clip] of [...Object.entries(clips), ...sounds]) {
      if (/^(friend|sound )/.test(name)) {
        expect(clip.audioUrl, name).toMatch(/\/(friend-(hi|fine)|halia-[aou])\.mp3$/);
        expect(clip.sourceUrl, name).toMatch(/^https:\/\/commons\.wikimedia\.org\/wiki\/File:Uk-.+\.ogg$/);
      } else {
        expect(new URL(clip.audioUrl).hostname, name).toBe('e786f826.delivery.rocketcdn.me');
        expect(clip.sourceUrl, name).toMatch(/^https:\/\/www\.ukrainianlessons\.com\/[a-z0-9-]+\/$/);
      }
      const { getByRole, unmount } = render(<ClipPlayer {...clip} label={name} isUkrainian={false} />);
      expect(getByRole('button', { name: `Play clip: ${name}` })).toBeEnabled();
      unmount();
    }
    expect(words.filter((word) => !word.clip).map((word) => word.uk)).toEqual(['мак']);
    expect(ear.talk.map(({ text }) => text)).toEqual(['Hi!', 'Hi!', 'How are you?', 'Fine.']);
    for (const clip of [clips.hi, clips.howAreYou, clips.fine, ...ear.phrases.map(({ slow }) => slow)]) {
      expect(clip.audioStart!).toBeLessThan(clip.audioEnd!);
    }
  });

  test('defect class: the same voice plays both friends or a reply replays the greeting', () => {
    expect(ear.talk.map(({ speaker, audioUrl }) => [speaker, audioUrl.split('/').pop()])).toEqual([
      ['You', '1-pryvit.mp3'], ['Friend', 'friend-hi.mp3'],
      ['You', '5-yak-spravy.mp3'], ['Friend', 'friend-fine.mp3'],
    ]);
  });

  test('defect class: a letter plays the video of a different letter, or the video is hidden or uncredited', () => {
    const registry = readFileSync(resolve(__dirname, '../../../docs/resources/primary-letter-videos.yaml'), 'utf8');
    for (const { upper, video } of letters) {
      expect(registry.match(new RegExp(`^  ${upper}:\\n(?:    .*\\n)*?    url: (\\S+)`, 'mu'))?.[1], upper).toBe(`https://www.youtube.com/watch?v=${video}`);
    }
    expect(page.slice(0, page.indexOf('<details'))).toMatch(/<YouTubeVideo client:load id=\{video\} label=\{`Anna Ohoiko[^]*?>Anna Ohoiko on YouTube<\/a>/);
  });

  test('defect class: a case has no print strokes before joined writing and independent copying', () => {
    const steps = [handwriting.one, handwriting.two, handwriting.three];
    expect(steps.flatMap(({ print }) => print)).toEqual(letters.map(({ upper, lower }) => `${upper} ${lower}`));
    for (const { print, joined, copy } of steps) {
      const { unmount } = render(<Handwriting print lines={print} />);
      for (const pair of print) {
        const pad = screen.getByRole('img', { name: `Printed letters to trace: ${pair}` });
        expect(within(pad).getAllByText('1')).toHaveLength(2);
      }
      unmount();
      expect(joined).toContain(copy);
    }
    expect(page).toMatch(/print lines=\{pads\.print\}[^]*?lines=\{pads\.joined\} copy=\{pads\.copy\}/);
  });

  test('defect class: a drawing becomes a fixed distance rule for here and there', () => {
    const feedback = exercises.check[2].optionWhy;
    expect(feedback).toContainEqual(expect.stringContaining('тут means here, in this place'));
    expect(feedback).toContainEqual(expect.stringContaining('там means there, in that place'));
    expect(page).toContain('In these sentences about where someone is now');
  });

  test('defect class: the question and the statement differ in more than the mark, or a sentence is glued from two recordings', () => {
    const [statement, question] = reading.pitch.map(({ text }) => text);
    expect([statement, question]).toEqual(['Ма́ма тут.', 'Ма́ма тут?']);
    expect(page).toMatch(/reading\.pitch\.map[^]*?Try both/);
    expect(strings(reading).filter((text) => /\.mp3/.test(text))).toEqual([]);
  });

  test('defect class: a bare place word seems to answer a caption prompt', () => {
    expect(page).toMatch(/items=\{exercises\.aboutYou\}[^>]*instruction="[^"]*two-word sentence/);
    for (const item of exercises.aboutYou) {
      expect(item.prompt).toContain('Type a sentence');
      expect(item.answers.every((answer) => answer.split(' ').length === 2)).toBe(true);
    }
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

describe('A1 lesson 1 team: every exercise takes the right answer and explains a wrong one', () => {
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
      expect(container.querySelector('[data-activity="explanation"]')).toHaveTextContent(item.explanation);
      unmount();
      return result;
    };
    const sentence = item.answer.includes(' ');
    const right = sentence ? item.answer.split(' ') : [...item.answer.replace(/\u0301/g, '')];
    expect(solve(right)).toBe('true');
    expect(solve([right[right.length - 1], ...right.slice(0, -1)])).toBe('false');
  });

  test.each([...exercises.find, exercises.moreMarks])('defect class: hunt does not have the promised matches, $text', ({ text, correctWords }) => {
    const unit = text === exercises.moreMarks.text ? 'words' : 'letters';
    const { container } = render(<MarkTheWordsActivity unit={unit} text={text} correctWords={correctWords} />);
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

  test('defect class: punctuation inside a word passes or a sentence ending fails', () => {
    expect(typingReply('м.а?!ма', exercises.type[0].answers)).toContain('mark inside');
    for (const end of ['', '.', '?', '!']) {
      expect(typingReply(`мама тут${end}`, exercises.aboutYou[0].answers)).toBe('');
    }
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
    for (const [index, item] of exercises.aboutYou.entries()) {
      expect(typingReply(index ? 'там' : 'тут', item.answers)).toContain('whole sentence');
      for (const subject of ['мама', 'тато', 'мак']) {
        expect(typingReply(`${subject} ${index ? 'там' : 'тут'}`, item.answers)).toBe('');
        expect(typingReply(`${subject} ${index ? 'тут' : 'там'}`, item.answers)).not.toBe('');
      }
    }
    expect(typingReply('Мама тут.', ['мама тут', 'мама там'])).toBe('');
    expect(typingReply('мама там', ['мама тут', 'мама там'])).toBe('');
    expect(typingReply('мамо', ['мама'])).toBe('Not yet. Look at letter 4.');
    expect(typingReply('татотам', ['тато там'])).toContain('space');
    expect(typingReply('тато ту', ['тато там'])).toBe('Not yet. Look at letter 6.');
    expect(typingReply('мам', ['мама'])).toContain('missing');
    expect(typingReply('мамаа', ['мама'])).toContain('extra');
    expect(typingReply('mama', ['мама'])).toContain('English letters');
  });

  test('defect class: a gap before a round letter breaks a family word', () => {
    for (const word of ['мама', 'тато']) {
      const { strokes } = layoutHandwriting(word);
      for (const index of [1, 3]) {
        const previous = strokes[index - 1];
        const end = previous.d.match(/-?\d+/g)!.slice(-2).map(Number);
        const start = strokes[index].d.match(/-?\d+/g)!.slice(0, 2).map(Number);
        expect([previous.x + end[0], end[1]]).toEqual([strokes[index].x + start[0], start[1]]);
      }
    }
  });

  test('defect class: a blank copy line reveals the model before Compare', () => {
    const { joined, copy } = handwriting.one;
    render(<Handwriting lines={joined} copy={copy} />);
    const pad = screen.getByRole('img', { name: `Empty line for ${copy}` });
    expect(pad.querySelector('g path')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: `Compare with ${copy}` }));
    expect(pad.querySelector('g path')).not.toBeNull();
  });

  test('defect class: tracing leaves no ink', () => {
    for (const text of ['мама', 'тато', 'тут', 'там', 'так', 'мак']) {
      expect(layoutHandwriting(text).strokes.length).toBeGreaterThanOrEqual(text.length);
    }
    expect(() => layoutHandwriting('привіт')).toThrow('No handwriting');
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
