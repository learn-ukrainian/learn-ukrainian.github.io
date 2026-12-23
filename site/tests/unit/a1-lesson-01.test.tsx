import { readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import Anagram from '@site/src/components/Anagram';
import CountSyllables from '@site/src/components/CountSyllables';
import FillIn from '@site/src/components/FillIn';
import GroupSort from '@site/src/components/GroupSort';
import Handwriting from '@site/src/components/Handwriting';
import { handwritingImage, layoutHandwriting } from '@site/src/components/letterStrokes';
import ImageToLetter from '@site/src/components/ImageToLetter';
import LetterGrid from '@site/src/components/LetterGrid';
import { MarkTheWordsActivity } from '@site/src/components/MarkTheWords';
import MatchUp from '@site/src/components/MatchUp';
import Order from '@site/src/components/Order';
import Quiz, { QuizQuestion } from '@site/src/components/Quiz';
import StressWords from '@site/src/components/StressWords';
import TypeWords, { typingReply } from '@site/src/components/TypeWords';
import WatchAndRepeat from '@site/src/components/WatchAndRepeat';
import * as lesson from '@site/src/data/a1/lessons/lesson-01/lesson';

const play = vi.hoisted(() => vi.fn((_clip: { url: string }) => ({ ok: true, token: 1 })));
vi.mock('@site/src/lib/audio/clip-playback', async (original) => ({
  ...(await original<object>()),
  getPageClipPlayer: () => ({ play, stop: () => {}, stopToken: () => {}, pause: () => {}, subscribe: () => () => {} }),
}));

const { alphabet, exercises, keyboard, recordings, vowels } = lesson;
const source = (path: string) => readFileSync(resolve(__dirname, '../../src', path), 'utf8');
const page = source('pages/preview/a1-lesson-01.astro');
const body = page.slice(page.indexOf('<CourseLayout'), page.indexOf('</CourseLayout>'));
const strings = (value: unknown): string[] =>
  typeof value === 'string' ? [value] : value && typeof value === 'object' ? Object.values(value).flatMap(strings) : [];
const plain = (text: string) => text.replace(/\u0301/g, '').toLowerCase();
const played = () => play.mock.calls.map(([clip]) => clip.url.split('/').pop());

/** What a learner can read: the text, headings, labels and directions of the page, and every string of the lesson data. */
const learnerText = [
  ...body.replace(/\{[^{}]*\}/g, ' ').split(/<[^>]*>/), ...[...body.matchAll(/(?:instruction|title|description|alt|aria-label)="([^"]*)"/g)].map((match) => match[1]),
  ...[...page.matchAll(/\['[a-z]+', '([^']+)'\]/g)].map((match) => match[1]),
  ...strings(lesson).filter((text) => !/^(https?:|data:|\/audio\/)/.test(text)),
].map((text) => text.replace(/\s+/g, ' ').trim()).filter(Boolean);

const PRODUCTION_NOTE = /\b\d+ minutes?\b|marks a recording|not counted|\bthis page\b|\bdraft\b|\bpreview\b|\bTODO\b|\bPR #?\d|#\d{3,}|\bcto-|\ba1l\d/i;
const PRONUNCIATION = /sounds? like the (?!А\b|\s)|sounds? like (an? |English|in )|as in (the )?English|\bas in “|close to the|\b(rolled|throat|vibration|lips|tongue|loch|hiss|breathy|softer than)\b/i;

beforeEach(() => { document.documentElement.dataset.chromeLocale = 'en'; play.mockClear(); });
afterEach(cleanup);

describe('A1 lesson 1: what the learner reads', () => {
  test('defect class: a production note stands in front of the learner', () => {
    for (const note of ['About 55 minutes.', '▶ marks a recording', 'They are not counted in the 55 minutes', 'on this page', 'first draft', 'cto-opus56-a1l1page']) {
      expect(note).toMatch(PRODUCTION_NOTE); // the check does see each known note
    }
    expect(learnerText.length).toBeGreaterThan(300);
    expect(learnerText.filter((text) => PRODUCTION_NOTE.test(text))).toEqual([]);
  });

  test('defect class: the lesson describes how to pronounce a letter', () => {
    for (const note of ['It sounds like the a in father', 'Sounds like English v', 'as in the English word', 'close to the i in bit', 'a rolled r', 'the ch in loch']) {
      expect(note).toMatch(PRONUNCIATION);
    }
    expect(learnerText.filter((text) => PRONUNCIATION.test(text))).toEqual([]);
  });

  test('defect class: the text gives the reader orders outside an exercise', () => {
    // An exercise runs from its h4 heading to the next heading or the end of the section.
    const text = body.slice(0, body.indexOf('<footer')).replace(/<h4>[\s\S]*?(?=<h[2-4]|<\/section>)/g, '').replace(/\{[^{}]*\}/g, ' X ').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ');
    const order = /(?:^|[.!?:] )(Listen|Watch|Read|Look|Tap|Click|Press|Play|Choose|Repeat|Say|Try|Notice|Remember|Compare|Find|Write|Trace|Learn|Don’t|Let’s)\b/;
    expect('It is short. Listen to it.').toMatch(order);
    expect(text.length).toBeGreaterThan(2500);
    expect(text.match(order)).toBeNull();
  });

  test('defect class: a Ukrainian word has no recording', () => {
    // The page and the drawings hold no Ukrainian of their own, so every word is in the lesson data.
    expect(page).not.toMatch(/\p{Script=Cyrillic}/u);
    const heard = new Set(Object.values(recordings).flatMap(({ uk }) => plain(uk).match(/[\p{Script=Cyrillic}’]+/gu)!));
    const { find: _rows, build, gaps, check, ...rest } = exercises;
    const shown = [...strings({ ...lesson, exercises: rest, credits: null, keyboard: null }), ...strings(build.map(({ scrambled: _tiles, ...item }) => item)),
      ...strings(gaps.map(({ sentence: _gap, ...item }) => item)), ...strings(check).map((text) => text.replace(/\*\*с_р\*\*/, ''))].filter((text) => !text.startsWith('data:'));
    const words = [...new Set(shown.flatMap((text) => plain(text).match(/[\p{Script=Cyrillic}’]{2,}/gu) ?? []))];
    expect(words.length).toBeGreaterThan(50);
    expect(words.filter((word) => !heard.has(word) && word !== 'та')).toEqual([]); // “ТА” is the start of a sign in one hint
  });

  test('defect class: a recording is missing, unused, from another host or without a source', () => {
    const files = readdirSync(resolve(__dirname, '../../public/audio/a1/lesson-01')).sort();
    expect(Object.keys(recordings).map((key) => `${key}.mp3`).sort()).toEqual(files);
    const used = new Set(strings([lesson.text, lesson.phrase, lesson.words, vowels, alphabet, exercises]).filter((text) => text.startsWith('/audio/')));
    expect(files.filter((file) => !used.has(`/audio/a1/lesson-01/${file}`))).toEqual([]);
    for (const [key, { source: from, voice }] of Object.entries(recordings)) {
      expect(from, key).toMatch(voice === 'anna' ? /^https:\/\/www\.ukrainianlessons\.com\/[a-z-]+\/$/ : /^https:\/\/commons\.wikimedia\.org\/wiki\/File:.+\.(ogg|wav)$/);
    }
    for (const voice of new Set(Object.values(recordings).map((item) => item.voice)).values()) {
      expect(voice === 'anna' ? body.includes('Anna Ohoiko') : body.includes(`'${voice}'`), voice).toBe(true);
    }
  });

  test('defect class: a stress mark is missing or doubled in a word of two or more syllables', () => {
    for (const { uk } of Object.values(recordings)) {
      for (const word of uk.match(/[\p{Script=Cyrillic}\u0301’]+/gu)!) {
        const syllables = (word.match(/[аеєиіїоуюя]/gi) ?? []).length;
        expect((word.match(/\u0301/g) ?? []).length, word).toBe(syllables > 1 ? 1 : 0);
      }
    }
  });

  test('defect class: the page is indexed, or an exercise follows the site language', () => {
    expect(page).toContain('<meta slot="head" name="robots" content="noindex, nofollow" />');
    const tags = [...body.matchAll(/<(Quiz|FillIn|MatchUp|GroupSort|ImageToLetter|WatchAndRepeat|CountSyllables|Anagram|Order|DialogueBox)\b[^>]*?\/>/g)];
    expect(tags.length).toBe(15);
    for (const [tag, name] of tags) expect(tag).toContain(/Quiz|FillIn|MatchUp|GroupSort/.test(name) ? ' englishOnly ' : 'isUkrainian={false}');
  });
});

describe('A1 lesson 1: the alphabet', () => {
  test('defect class: a letter is missing, or its card lacks the word, the sound, the handwriting or its own video', () => {
    expect(alphabet.map(({ lower }) => lower).join('')).toBe('абвгґдеєжзиіїйклмнопрстуфхцчшщьюя');
    expect(new Set(alphabet.map(({ video }) => video)).size).toBe(33);
    for (const { upper, lower, key_word, sound, handwriting, video } of alphabet) {
      expect(upper.toLowerCase()).toBe(lower);
      expect(plain(key_word), upper).toContain(lower);
      expect(Object.keys(recordings).some((key) => sound.endsWith(`/${key}.mp3`)), upper).toBe(true);
      expect(handwriting).toMatch(/^data:image\/svg\+xml,/);
      expect(video).toMatch(/^[\w-]{11}$/);
    }
    expect(alphabet.filter(({ sound_type }) => sound_type === 'vowel')).toHaveLength(10);
  });

  test('defect class: a video loads before a click, leaves the page or uses the tracking address', () => {
    const { container } = render(<><LetterGrid letters={alphabet} /><WatchAndRepeat onClickOnly items={exercises.watchVowels} isUkrainian={false} /></>);
    expect(container.querySelectorAll('iframe, a, img[src^="http"]')).toHaveLength(0);
    const buttons = screen.getAllByRole('button', { name: /^Play the video: the letter/ });
    expect(buttons).toHaveLength(34); // 33 cards and the first vowel of the exercise
    fireEvent.click(buttons[0]);
    expect(container.querySelector('iframe')).toHaveAttribute('src', `https://www.youtube-nocookie.com/embed/${alphabet[0].video}?rel=0&autoplay=1`);
    fireEvent.click(screen.getByRole('button', { name: /^Close the video/ }));
    expect(container.querySelectorAll('iframe')).toHaveLength(0);
  });
});

const choices: [string, { question: string; options: { text: string; correct: boolean }[]; optionWhy: string[] }][] =
  (['signs', 'handWords', 'firstVowel', 'pictures', 'situations', 'check'] as const).flatMap((name) => exercises[name].map((item, index) => [`${name} ${index + 1}`, item] as [string, typeof item]));

describe('A1 lesson 1: every exercise can be solved, explains a mistake and plays the answer', () => {
  test.each(choices)('defect class: wrong key, no reason or no sound, %s', (_name, raw) => {
    const item = raw as (typeof exercises.check)[number];
    const correctIndex = item.options.findIndex((option) => option.correct);
    expect(item.options.filter((option) => option.correct)).toHaveLength(1);
    item.options.forEach((option, index) => {
      const { container, unmount } = render(
        <QuizQuestion question={item.question} options={item.options.map(({ text }) => text)} correctIndex={correctIndex} optionWhy={item.optionWhy}
          optionMedia={item.option_media} image={item.image} host={item.host} sounds={item.sounds} />,
      );
      const bank = within(container.querySelector('[data-activity="quiz-options"]') as HTMLElement);
      play.mockClear();
      fireEvent.click(bank.getAllByRole('button').find((button) => button.textContent === option.text)!);
      const feedback = container.querySelector('[data-activity="quiz-feedback"]')!;
      expect(feedback).toHaveAttribute('data-correct', String(option.correct));
      expect(feedback.querySelector('[data-activity="quiz-option-why"]')).toHaveTextContent(item.optionWhy[index]);
      expect(played()).toEqual([item.sounds[0].url.split('/').pop()]);
      unmount();
    });
  });

  test('defect class: with a Ukrainian site the directions, help or feedback turn Ukrainian', () => {
    document.documentElement.dataset.chromeLocale = 'uk';
    const item = { ...exercises.signs[0], optionWhy: ['one', 'two', 'three'], sounds: [], image: undefined };
    const cyrillic = (root: Element) => /\p{Script=Cyrillic}/u.test(root.outerHTML);
    const site = render(<Quiz questions={[item]} />);
    expect(cyrillic(site.container)).toBe(true); // the check does see a Ukrainian control
    site.unmount();
    const { container } = render(<>
      <Quiz englishOnly questions={[item]} />
      <FillIn englishOnly items={[{ sentence: 'c___t', answer: 'a', options: ['a', 'o'], mode: 'orthography' }]} />
      <GroupSort englishOnly groups={{ One: ['a'], Two: ['b'] }} />
      <MatchUp englishOnly pairs={[{ left: 'a', right: 'b' }, { left: 'c', right: 'd' }]} />
    </>);
    screen.getAllByRole('button', { name: 'Activity help' }).forEach((help) => fireEvent.click(help));
    fireEvent.click(screen.getByRole('button', { name: 'a taxi' }));
    fireEvent.click(screen.getAllByRole('button', { name: 'o' })[0]);
    expect(cyrillic(container)).toBe(false);
  });

  test.each(exercises.find)('defect class: a row does not have the three promised letters, $instruction', ({ text, correctWords, sound }) => {
    const { container } = render(<MarkTheWordsActivity text={text} correctWords={correctWords} sound={sound} unit="letters" />);
    const marks = screen.getAllByRole('button').filter((mark) => mark.getAttribute('aria-pressed') !== null);
    const right = marks.filter((mark) => correctWords.includes(mark.textContent!));
    expect(right).toHaveLength(3);
    fireEvent.click(marks.find((mark) => !right.includes(mark))!);
    fireEvent.click(screen.getByRole('button', { name: 'Check Answer' }));
    expect(container).toHaveTextContent('1 incorrect');
    fireEvent.click(screen.getByRole('button', { name: 'Try Again' }));
    right.forEach((mark) => fireEvent.click(mark));
    play.mockClear();
    fireEvent.click(screen.getByRole('button', { name: 'Check Answer' }));
    expect(container).toHaveTextContent('You found all the correct letters');
    expect(played()).toEqual([sound.url.split('/').pop()]);
  });

  test('defect class: handwriting, a gap, syllables or the strong vowel has a wrong key or stays silent', () => {
    for (const item of exercises.handLetters) {
      expect([item.answer, ...item.distractors]).toHaveLength(new Set([item.answer, ...item.distractors]).size);
      const { container, unmount } = render(<ImageToLetter items={[item]} isUkrainian={false} />);
      expect(screen.getByRole('img', { name: item.alt })).toHaveAttribute('src', handwritingImage(item.answer));
      play.mockClear();
      fireEvent.click(screen.getByRole('button', { name: item.distractors[0] }));
      expect(container).toHaveTextContent(item.optionWhy[1]);
      expect(played()).toEqual([item.sound.url.split('/').pop()]);
      unmount();
    }
    for (const item of exercises.gaps) {
      expect(plain(item.sound!.text)).toBe(item.sentence.replace('___', item.answer));
      const { unmount } = render(<FillIn englishOnly items={[item]} />);
      play.mockClear();
      fireEvent.click(screen.getByRole('button', { name: item.answer }));
      expect(played()).toEqual([item.sound!.url.split('/').pop()]);
      unmount();
    }
    for (const { word, correct, ...item } of exercises.syllables) {
      expect(plain(word).match(/[аеєиіїоуюя]/g)).toHaveLength(correct);
      const { unmount } = render(<CountSyllables items={[{ word, correct, ...item }]} maxCount={4} isUkrainian={false} />);
      play.mockClear();
      fireEvent.click(screen.getByRole('button', { name: String(correct) }));
      expect(played()).toEqual([item.sound.url.split('/').pop()]);
      unmount();
    }
    for (const sound of exercises.strong) {
      const { container, unmount } = render(<StressWords sounds={[sound]} />);
      const letters = [...sound.text];
      const strong = letters.indexOf('\u0301') - 1;
      expect(container).not.toHaveTextContent(sound.text); // the answer must not stand there before
      play.mockClear();
      fireEvent.click(container.querySelector(`button[data-position="${strong}"]`)!);
      const feedback = container.querySelector('[data-activity="stress-feedback"]');
      expect(feedback).toHaveAttribute('data-correct', 'true');
      expect(feedback).toHaveTextContent(sound.text);
      expect(played()).toEqual([sound.url.split('/').pop()]);
      unmount();
    }
  });

  test.each(exercises.build)('defect class: the tiles cannot build the word, $answer', (item) => {
    expect(item.scrambled.split(' ').sort()).toEqual([...plain(item.answer)].sort());
    const { container } = render(<Anagram items={[item]} isUkrainian={false} />);
    for (const letter of plain(item.answer)) {
      fireEvent.click(screen.getAllByRole('button').filter((tile) => tile.textContent === letter && !tile.closest('[data-activity="answer-zone"]')).at(-1)!);
    }
    play.mockClear();
    fireEvent.click(screen.getByRole('button', { name: 'Check Answer' }));
    expect(container).toHaveTextContent(/Correct|Well done/);
    expect(played()).toEqual([item.sound.url.split('/').pop()]);
  });

  test('defect class: a phrase, a line of the talk or a word of the sorting exercise is silent when tapped', () => {
    const { phrases, order, sort } = exercises;
    expect(Object.keys(phrases.sounds)).toEqual(phrases.pairs.map(({ left }) => left));
    expect(Object.keys(sort.sounds).sort()).toEqual(Object.values(sort.groups).flat().map(({ text }) => text).sort());
    expect(order.correct_order.map((index) => order.items[index])).toEqual(
      (['dobryi-den', 'yak-vas-zvaty', 'mene-zvaty', 'duzhe-pryiemno'] as const).map((key) => recordings[key].uk));
    const { container } = render(<>
      <MatchUp englishOnly pairs={phrases.pairs} sounds={phrases.sounds} /><Order {...order} isUkrainian={false} /><GroupSort englishOnly {...sort} />
    </>);
    const press = (text: string) => fireEvent.click(within(container).getAllByRole('button').filter((button) => button.textContent === text).at(-1)!);
    fireEvent.click(container.querySelector('[data-activity="match-left-tile"]')!);
    press(order.items[0]);
    press('ка́ва');
    expect(played()).toEqual(['pryvit.mp3', 'mene-zvaty.mp3', 'kava.mp3']);
    order.correct_order.slice(0, 3).filter((index) => index !== 0).forEach((index) => press(order.items[index]));
    press(order.items[2]);
    play.mockClear();
    fireEvent.click(screen.getByRole('button', { name: 'Check' }));
    expect(container.querySelectorAll('[data-activity="order-feedback"] button[data-say]')).toHaveLength(4);
    expect(played()).toEqual(['dobryi-den.mp3']);
  });

  test('defect class: the page keyboard cannot type an answer, or a wrong answer passes', () => {
    render(<TypeWords items={exercises.type} rows={keyboard} />);
    const press = (name: string) => fireEvent.click(screen.getByRole('button', { name }));
    exercises.type.forEach((item, index) => {
      expect(item.answers).toEqual([plain(item.sound!.text)]);
      press('м');
      press('м');
      press('Check');
      expect(screen.getByRole('status')).toHaveTextContent(/Look at letter|extra/);
      press('Delete');
      press('Delete');
      for (const char of item.answers[0]) press(char);
      play.mockClear();
      press('Check');
      expect(screen.getByRole('status')).toHaveTextContent('Right!');
      expect(played()).toEqual([item.sound!.url.split('/').pop()]);
      if (index < exercises.type.length - 1) press('Next');
    });
    press('Start again');
    expect(screen.getByRole('textbox', { name: 'Word 1' })).toHaveValue('');
  });

  test('defect class: typing help names the wrong place, or takes a mark for a letter', () => {
    expect(typingReply('Мама тут.', ['мама тут', 'мама там'])).toBe('');
    expect(typingReply('мамо', ['мама'])).toBe('Not yet. Look at letter 4.');
    expect(typingReply('татотам', ['тато там'])).toContain('space');
    expect(typingReply('мам', ['мама'])).toContain('missing');
    expect(typingReply('мамаа', ['мама'])).toContain('extra');
    expect(typingReply('mama', ['мама'])).toContain('English letters');
    for (const typed of ['м.а?!ма', 'ма,ма', '.мама', 'тато. там']) expect(typingReply(typed, ['мама', 'тато там']), typed).toContain('mark inside');
    for (const end of ['?', ' ?', '?.', '?!']) expect(typingReply(`мама${end}`, ['мама']), end).toContain('here you are telling');
    expect(typingReply('мама тут?', ['мама тут?'])).toBe('');
    expect(typingReply('мама тут', ['мама тут?'])).toContain('end with a question mark');
    expect(typingReply('тут', ['мама тут'])).toBe('That word is right. Now type the whole sentence.');
  });
});

describe('A1 lesson 1: handwriting', () => {
  test('defect class: a letter has no joined form, or a joined word has a gap between two letters', () => {
    const numbers = (d: string) => d.match(/-?[\d.]+/g)!.map(Number);
    for (const { upper, lower } of alphabet) expect(() => layoutHandwriting(`${upper} ${lower}`)).not.toThrow();
    for (const text of ['мама', 'тато', 'тут', 'так']) {
      let ends: number[][] = [];
      [...text].forEach((_, index) => {
        const before = layoutHandwriting(text.slice(0, index)).strokes.length;
        const letter = layoutHandwriting(text.slice(0, index + 1)).strokes.slice(before);
        const [startX, startY] = numbers(letter[0].d);
        if (index) expect(Math.min(...ends.map(([x, y]) => Math.hypot(x - startX - letter[0].x, y - startY))), `${text}, letter ${index + 1}`).toBeLessThan(1);
        ends = letter.map(({ d, x }) => [numbers(d).at(-2)! + x, numbers(d).at(-1)!]);
      });
    }
    expect(() => layoutHandwriting('ы')).toThrow('No handwriting');
  });

  test('defect class: tracing leaves no ink, or the copy cannot be compared', () => {
    render(<Handwriting lines={exercises.write.letters} copy={exercises.write.copy} />);
    const pad = screen.getByRole('img', { name: 'Joined handwriting to trace: мама' });
    const clear = screen.getByRole('button', { name: 'Clear мама' });
    expect(clear).toBeDisabled();
    fireEvent.pointerDown(pad, { pointerId: 1, isPrimary: true, button: 0, clientX: 5, clientY: 5 });
    fireEvent.pointerMove(pad, { pointerId: 1, clientX: 20, clientY: 9 });
    expect(pad.lastElementChild!.children).toHaveLength(1);
    fireEvent.click(clear);
    expect(pad.lastElementChild!.children).toHaveLength(0);
    const line = screen.getByRole('img', { name: 'Empty line for так' });
    const drawn = line.querySelectorAll('path').length;
    fireEvent.click(screen.getByRole('button', { name: 'Compare with так' }));
    expect(line.querySelectorAll('path').length).toBeGreaterThan(drawn);
  });
});
