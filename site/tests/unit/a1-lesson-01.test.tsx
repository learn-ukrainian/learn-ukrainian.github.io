import { createHash } from 'node:crypto';
import { readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import Anagram from '@site/src/components/Anagram';
import CountSyllables from '@site/src/components/CountSyllables';
import DialogueBox from '@site/src/components/DialogueBox';
import FillIn from '@site/src/components/FillIn';
import GroupSort from '@site/src/components/GroupSort';
import Handwriting from '@site/src/components/Handwriting';
import HandwritingGuide from '@site/src/components/HandwritingGuide';
import { LETTER_DRAWINGS, letterGuides } from '@site/src/components/letterGuides';
import { handwritingImage, layoutHandwriting, letterImage, strokeStart, strokeTimes } from '@site/src/components/letterStrokes';
import ImageToLetter from '@site/src/components/ImageToLetter';
import LetterGrid from '@site/src/components/LetterGrid';
import { MarkTheWordsActivity } from '@site/src/components/MarkTheWords';
import MatchUpAloud from '@site/src/components/MatchUpAloud';
import Order from '@site/src/components/Order';
import Quiz, { QuizQuestion } from '@site/src/components/Quiz';
import StressWords from '@site/src/components/StressWords';
import TypeWords, { typingReply } from '@site/src/components/TypeWords';
import WatchAndRepeat from '@site/src/components/WatchAndRepeat';
import * as data from '@site/src/data/a1/lessons/lesson-01/lesson';
import Trial, { Greetings, Stress } from '@site/src/data/a1/lessons/lesson-01/Trial';
import { WordList } from '@site/src/data/a1/lessons/lesson-01/WordList';
import { LessonEnd } from '@site/src/trail-post/lesson/Progress';
import { units } from '@site/src/trail-post/a1/course';
import { MyWords } from '@site/src/trail-post/lesson/MyWords';
import wordList from '@site/src/data/a1/lessons/lesson-01/words-1.json';
import { numberExercises, parseProse, type LessonBlock } from '@site/src/trail-post/lesson/lesson';
import { initTrail } from '@site/src/trail-post/lesson/trail';
import { Conversation, Line, Speaking, Speech, Timed, Turn } from '@site/src/trail-post/lesson/Speech';
import { BuildWord, CoverWords, Question, SetWithKey } from '@site/src/trail-post/lesson/Practice';
import { Alphabet, BlankPad, Card, Joined, Trace, Writing } from '@site/src/trail-post/lesson/LetterPractice';
import { learner, letters, lines, martaAsk, mates, meeting, oleh, paths, reading, vocabulary, words, yours } from '@site/src/data/a1/lessons/lesson-01/sounds';

const play = vi.hoisted(() => vi.fn((clip: { url: string }) => ({ ok: Boolean(clip.url), token: 1 })));
vi.mock('@site/src/lib/audio/clip-playback', async (original) => ({
  ...(await original<object>()),
  getPageClipPlayer: () => ({ play, stop: () => {}, stopToken: () => {}, pause: () => {}, subscribe: () => () => {} }),
}));

const { alphabet, exercises, forOtherLessons, keyboard, lesson, recordings } = data;
const source = (path: string) => readFileSync(resolve(__dirname, '../../src', path), 'utf8');
const template = ['LessonPage', 'LessonBlock', 'LessonExercise', 'Prose', 'Scene'].map((name) => source(`trail-post/lesson/${name}.astro`)).join('\n');
const strings = (value: unknown): string[] =>
  typeof value === 'string' ? [value] : value && typeof value === 'object' ? Object.values(value).flatMap(strings) : [];
/** A drawing counts with the words that stand in it, such as the signs of the street. */
const drawn = (text: string) => (/^<\w/.test(text) ? text.replace(/<[^>]*>/g, ' ') : text);
const plain = (text: string) => text.replace(/\u0301/g, '').toLowerCase();
const played = () => play.mock.calls.map(([clip]) => clip.url.split('/').pop());
const blocks = lesson.parts.flatMap((part) => part.blocks);
const prose = [lesson.cover.lead, ...lesson.cover.text, ...blocks.flatMap((block) => ('p' in block ? [block.p] : []))];

/** What a learner can read: every string of the lesson data and the few words of the page itself. */
const learnerText = [
  ...template.replace(/^---[\s\S]*?^---/gm, '').split(/<[^>]*>|\{[^{}]*\}/),
  ...strings(data).filter((text) => !/^(https?:|data:|\/)/.test(text)).map(drawn),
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
    const outside = (block: LessonBlock) => ('exercise' in block ? [] : 'p' in block ? [block.p] : 'heading' in block ? [block.heading] : 'pictures' in block ? block.pictures.map(({ caption = '' }) => caption) : []);
    const text = [...lesson.cover.text, ...blocks.flatMap(outside)].join(' ').replace(/\{[^{}]*\}/g, ' X ').replace(/\s+/g, ' ');
    const order = /(?:^|[.!?:] )(Listen|Watch|Read|Look|Tap|Click|Press|Play|Choose|Repeat|Say|Try|Notice|Remember|Compare|Find|Write|Trace|Learn|Don’t|Let’s)\b/;
    expect('It is short. Listen to it.').toMatch(order);
    expect(text.length).toBeGreaterThan(2500);
    expect(text.match(order)).toBeNull();
  });

  test('defect class: a Ukrainian word has no recording', () => {
    // The template holds no Ukrainian of its own, so every word is in the lesson data.
    expect(template).not.toMatch(/\p{Script=Cyrillic}/u);
    const heard = new Set(Object.values(recordings).flatMap(({ uk }) => plain(uk).match(/[\p{Script=Cyrillic}’]+/gu)!));
    // Exclude letter grids, tiles and incomplete words, but keep the surrounding prompts and feedback.
    const except = (item: object, ...keys: string[]) =>
      Object.fromEntries(Object.entries(item).filter(([key]) => !keys.includes(key)));
    const rest = except(exercises, 'find', 'build', 'gaps', 'check');
    const shown = [
      ...strings({ ...data, exercises: rest, keyboard: null, lesson: blocks.filter((block) => !('exercise' in block)) }),
      ...strings(lesson.cover),
      ...strings(exercises.build.map(item => except(item, 'scrambled'))),
      ...strings(exercises.gaps.map(item => except(item, 'sentence'))),
      ...strings(exercises.check).map((text) => text.replace(/\*\*с_р\*\*/, '')),
    ].filter((text) => !text.startsWith('data:')).map(drawn);
    const words = [...new Set(shown.flatMap((text) => plain(text).match(/[\p{Script=Cyrillic}’]{2,}/gu) ?? []))];
    expect(words.length).toBeGreaterThan(50);
    expect(words.filter((word) => !heard.has(word))).toEqual([]);
    expect(lesson.everyWordAloud).toBe(true);
    const aloud = Object.values(lesson.sounds);
    const buttons = prose.flatMap((text) => parseProse(text, lesson.sounds, aloud))
      .flatMap((token) => token.type === 'sound' ? [token.sound.url] : []);
    expect(buttons).toContain('/audio/a1/lesson-01/vas.mp3');
    expect(buttons).toContain('/audio/a1/lesson-01/metro-word.mp3');
    expect(alphabet.find(({ upper }) => upper === 'Є')?.sound).toBe('/audio/a1/lesson-01/yevro-word.mp3');
  });

  test('defect class: Anna loses a line, the learner gets a recording, or the role-play sequences its clips', () => {
    const turns = exercises.talk.map(({ speaker, text, audioUrl }) => {
      if (speaker === 'Anna') {
        expect(audioUrl).toBeDefined();
        const key = audioUrl!.split('/').at(-1)!.replace('.mp3', '') as data.Key;
        expect(recordings[key].uk).toBe(text);
        expect(recordings[key].voice).toBe('anna');
      } else {
        expect(audioUrl).toBeUndefined();
      }
      return [speaker, text];
    });
    expect(turns).toEqual([
      ['Anna', 'До́брий день! Мене́ зва́ти А́нна.'], ['You', recordings['dobryi-den'].uk],
      ['Anna', recordings['yak-vas-zvaty'].uk], ['You', recordings['mene-zvaty'].uk],
      ['Anna', recordings['duzhe-pryiemno'].uk], ['You', recordings['duzhe-pryiemno'].uk],
    ]);
    const talk = blocks.flatMap((block) => 'exercise' in block && block.exercise.kind === 'talk' ? [block.exercise] : []);
    expect(talk).toHaveLength(1);
    render(<DialogueBox {...talk[0]} isUkrainian={false} />);
    const buttons = screen.getAllByRole('button');
    expect(buttons.map((button) => button.getAttribute('aria-label'))).toEqual(
      [0, 2, 4].map((index) => `Play line ${index + 1}: Anna — ${exercises.talk[index].text}`),
    );
    expect(played()).toEqual([]);
    buttons.forEach((button) => fireEvent.click(button));
    expect(played()).toEqual(['anna-hello.mp3', 'yak-vas-zvaty.mp3', 'duzhe-pryiemno.mp3']);
  });

  test('defect class: a recording is missing, unused, from another host or without a source', () => {
    for (const reply of [exercises.situations[2], exercises.check[4]]) {
      expect(reply.sounds[0].url).toBe('/audio/a1/lesson-01/reply-name.mp3');
    }
    expect(exercises.check[4].host?.url).toBe('/audio/a1/lesson-01/reply-question.mp3');
    const files = readdirSync(resolve(__dirname, '../../public/audio/a1/lesson-01')).sort();
    const sounds = Object.values(lesson.sounds);
    const text = [...prose, ...blocks.flatMap((block) => 'table' in block ? block.table.flat() : [])];
    const used = new Set([...strings(blocks), ...text.flatMap((line) => parseProse(line, lesson.sounds, sounds)).flatMap(strings)]
      .filter((value) => value.startsWith('/audio/')));
    expect(used).toEqual(new Set(Object.values(lesson.sounds).map(({ url }) => url).concat(
      exercises.order.conversation.url, '/audio/a1/lesson-01/conversation-lesson-01-reply.mp3',
    )));
    // Files that other lessons still play stay in the folder, and this page must not play them.
    const kept = Object.keys(forOtherLessons).map((key) => `${key}.mp3`);
    const own = [...used].map((url) => url.split('/').pop()!);
    expect(own.filter((file) => kept.includes(file))).toEqual([]);
    // Keep the published edition's sound set intact. Each additional file must have
    // both a trial reference and a record in the lesson's register.
    const trial = Object.entries(paths).filter(([, url]) => url.startsWith('/audio/a1/lesson-01/') &&
      !own.includes(url.split('/').pop()!) && !kept.includes(url.split('/').pop()!));
    const directory = resolve(__dirname, '../../../plans/a1-course/lessons/lesson-01');
    const voices = readFileSync(resolve(directory, 'voices.tsv'), 'utf8').trimEnd().split('\n').map(line => line.split('\t'));
    const takes = readFileSync(resolve(directory, 'recordings.tsv'), 'utf8').trimEnd().split('\n').map(line => line.split('\t'));
    for (const [id, url] of trial) {
      const row = voices.find(([key]) => key === id);
      expect(row, id).toBeDefined();
      if (row?.[2] === 'Anna Ohoiko') {
        expect(row[3], id).toMatch(/^https:\/\/www\.ukrainianlessons\.com\/[a-z0-9-]+\/$/);
      } else if (row?.[3]?.startsWith('https://commons.wikimedia.org/wiki/File:')) {
        expect(row[2], id).toBeTruthy();
        expect(row[6], id).toMatch(/^https:\/\/creativecommons\.org\/licenses\/by/);
      } else {
        expect(row?.[2], id).toMatch(/^computer-/);
        const data = readFileSync(resolve(__dirname, '../../public' + url));
        expect(takes.find(([file]) => file === url.slice(1))?.[1], id).toBe(createHash('sha256').update(data).digest('hex'));
      }
    }
    expect([...own, ...kept, ...trial.map(([, url]) => url.split('/').pop()!)].sort()).toEqual(files);
    // The learner hears only Anna Ohoiko and the two computer voices. Other people read in the files kept for other lessons.
    const heard = Object.entries(recordings).filter(([key]) => !(key in forOtherLessons));
    expect([...new Set(heard.flatMap(([, { voice }]) => voice.split(' and ')))].sort()).toEqual(['anna', 'computer-Leda', 'computer-Puck']);
    for (const [key, { source: from, voice }] of Object.entries(recordings)) {
      if (voice.startsWith('computer-')) {
        expect(from).toBe('https://ai.google.dev/gemini-api/docs/speech-generation');
        continue;
      }
      expect(from, key).toMatch(voice === 'anna' ? /^https:\/\/www\.ukrainianlessons\.com\/[a-z0-9-]+\/$/ : /^https:\/\/commons\.wikimedia\.org\/wiki\/File:.+\.(ogg|wav)$/);
    }
    const credits = lesson.credits.text.join(' ');
    const names = { 'computer-Puck': 'Puck', 'computer-Leda': 'Leda', anna: 'Anna Ohoiko' };
    for (const [, { voice, source: from }] of heard) {
      for (const one of voice.split(' and ')) expect(credits, one).toContain(names[one as keyof typeof names]);
      expect(credits, from).toContain(from);
    }
    expect(credits).not.toMatch(/Raptova|Muzyka|Churak|Tohaomg|Andriana|UnconcernedCape|Lingua Libre|Shtooka/);
    // A photo needs its author and a link to its page; the drawings are our own.
    const photos = blocks.flatMap((block) => ('pictures' in block ? block.pictures : [])).filter(({ src }) => !src.startsWith('data:'));
    expect(photos).toHaveLength(1);
    for (const { caption } of photos) expect(caption).toMatch(/\[Photo: .+\]\(https:\/\/commons\.wikimedia\.org\/wiki\/File:/);
  });

  test('defect class: a print has no night, says nothing to a screen reader or hides the object it follows', () => {
    const prints = blocks.flatMap((block) => ('scene' in block && 'day' in block.scene ? [block.scene] : []));
    const museumRecords = ['2977', '1121', '3275']; // the ram, the whistle and the shirt, in the order of the page
    expect(prints).toHaveLength(museumRecords.length);
    for (const [index, { day, night }] of prints.entries()) {
      expect(night.src).toBe(day.src.replace('-day', '-night'));
      expect(night.alt).not.toBe(day.alt);
      expect(Math.min(day.alt.length, night.alt.length)).toBeGreaterThan(40);
      expect(lesson.credits.text.join(' ')).toContain(`(https://honchar.org.ua/collections/detail/${museumRecords[index]})`);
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

  test('defect class: a preview page is indexed, a public course page is hidden, or an exercise follows the site language', () => {
    expect(source('trail-post/lesson/LessonPage.astro')).toMatch(/<TrailPostA1Frame [^>]*isCourse/);
    expect(source('trail-post/frame/TrailPostA1Frame.astro')).toContain(
      "{(!isCourse || canonicalPath.startsWith('/preview/')) && <meta name=\"robots\" content=\"noindex, nofollow\" />}",
    );
    const tags = [...source('trail-post/lesson/LessonExercise.astro').matchAll(/<(Quiz|FillIn|GroupSort|ImageToLetter|WatchAndRepeat|CountSyllables|DivideWords|Anagram|Order|DialogueBox|TrueFalseQuestion|UnjumbleQuestion)\b[^>]*?\/>/g)];
    expect(tags.length).toBe(12);
    for (const [tag, name] of tags) expect(tag).toContain(/Quiz|FillIn|GroupSort/.test(name) ? ' englishOnly ' : 'isUkrainian={false}');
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
    expect(container).not.toHaveTextContent('Repeat!'); // looks like a button and does nothing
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
      <MatchUpAloud sounds={{}} pairs={[{ left: 'a', right: 'b' }, { left: 'c', right: 'd' }]} />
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
      ['До́брий день!', 'До́брий день! Мене́ зва́ти Оле́на. Як вас зва́ти?', 'Мене́ зва́ти Іва́н.', 'Ду́же приє́мно!']);
    const { container, unmount } = render(<>
      <MatchUpAloud pairs={phrases.pairs} sounds={phrases.sounds} /><Order {...order} isUkrainian={false} /><GroupSort englishOnly {...sort} />
    </>);
    const press = (text: string) => fireEvent.click(within(container).getAllByRole('button').filter((button) => button.textContent === text).at(-1)!);
    fireEvent.click(container.querySelector('[data-activity="match-left-tile"]')!);
    press(order.items[0]);
    press('ка́ва');
    expect(played()).toEqual(['pryvit.mp3', 'strangers-ivan-name.mp3', 'kava-anna.mp3']);
    order.correct_order.slice(0, 3).filter((index) => index !== 0).forEach((index) => press(order.items[index]));
    press(order.items[2]);
    play.mockClear();
    fireEvent.click(screen.getByRole('button', { name: 'Check' }));
    expect(container.querySelectorAll('[data-activity="order-feedback"] button[data-say]')).toHaveLength(4);
    expect(played()).toEqual(['strangers-ivan-hello.mp3']);
    expect(screen.queryByRole('button', { name: 'Play the conversation' })).toBeNull();
    unmount();
    render(<Order {...order} isUkrainian={false} />);
    const sequence = order.correct_order.map((index) => order.items[index]);
    expect(sequence.map((text) => order.sounds[text].split('/').pop())).toEqual([
      'strangers-ivan-hello.mp3', 'strangers-you-introduce.mp3', 'strangers-ivan-name.mp3', 'strangers-you-pleased.mp3',
    ]);
    expect(order.conversation.text).toBe(sequence.join(' '));
    for (const text of sequence) fireEvent.click(screen.getByRole('button', { name: text }));
    fireEvent.click(screen.getByRole('button', { name: 'Check' }));
    fireEvent.click(screen.getByRole('button', { name: 'Play the conversation' }));
    expect(played().at(-1)).toBe('conversation-lesson-01-strangers.mp3');
  });

  test('defect class: exercise 16 comes before its lines, or the lines beside it already show the order', () => {
    const at = blocks.findIndex((block) => 'exercise' in block && block.exercise.kind === 'order');
    const lines = blocks[at - 1];
    if (!('table' in lines)) throw new Error('no table before the exercise');
    const { order } = exercises;
    const right = order.correct_order.map((index) => order.items[index]);
    const shown = lines.table.map(([speaker, line, en]) => {
      const recording = recordings[line.slice(1, -1) as data.Key];
      expect(recording.voice).toBe(speaker === 'You' ? 'computer-Leda' : 'computer-Puck');
      expect(en).toBe(recording.en);
      return recording.uk;
    });
    expect([...shown].sort()).toEqual([...right].sort());
    expect(shown).not.toEqual(right);
    expect(lesson.linesFirst).toBe(true);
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
    const joins = exercises.writeGuide.letters.map(({ small, next }) => small + next);
    expect(joins).toHaveLength(6);
    for (const text of ['мама', 'тато', 'тут', 'так', ...joins]) {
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

  test('defect class: a taught letter, small or capital, does not reach the next one, whichever two a later lesson writes together', () => {
    /** Where the parts of a stroke meet: its start, its end and each point between two curves. */
    const points = (d: string, left: number) => {
      let [x, y] = [0, 0];
      return [...d.matchAll(/([MLCVHh])([^MLCVHh]+)/g)].map(([, command, rest]) => {
        const values = rest.match(/-?[\d.]+/g)!.map(Number);
        if (command === 'V') y = values[0];
        else if (command === 'H') x = values[0];
        else if (command === 'h') x += values[0];
        else [x, y] = values.slice(-2);
        return [x + left, y];
      });
    };
    const taught = Object.keys(LETTER_DRAWINGS);
    expect(taught).toEqual(expect.arrayContaining([...'АМТОУКІЛЦНСЕПРИВХДГЗБЙЯЬ']));
    const small = taught.map((capital) => capital.toLowerCase());
    for (const one of [...taught.filter((letter) => letter !== 'Ь'), ...small]) { // no word begins with ь
      const count = layoutHandwriting(one).strokes.length;
      // After о, в and ь the letters that are not redrawn yet count too: ш began at the writing line and left a gap.
      for (const two of /[овь]/.test(one) ? alphabet.map(({ lower }) => lower) : small) {
        const { strokes } = layoutHandwriting(one + two);
        const [x, y] = points(strokes[count].d, strokes[count].x)[0];
        const gaps = strokes.slice(0, count).flatMap(({ d, x: left }) => points(d, left)).map(([px, py]) => Math.hypot(px - x, py - y));
        expect(Math.min(...gaps), one + two).toBeLessThan(1);
        // о, в and ь are joined to л, м, я and ґ from the writing line; from the side, о would look like а.
        if (/[овь]/.test(one)) expect(y, one + two).toBe(/[лмяґ]/.test(two) ? 60 : 42);
        if (one === 'о' && /[лмя]/.test(two)) {
          const oval = Math.max(...strokes.slice(0, count).flatMap(({ d, x: left }) => points(d, left)).map(([px]) => px));
          expect(strokes[count].x, `the hook of ${two} touches о`).toBeGreaterThan(oval + 3);
        }
      }
    }
  });

  test('defect class: capital Б is drawn with the rounded part before the bar on the top line', () => {
    const ends = layoutHandwriting('Б').strokes.map(({ d }) => strokeStart(d)[1] < 30 && /H42$/.test(d) ? 'bar' : strokeStart(d)[1] > 30 ? 'round' : 'stem');
    expect(ends).toEqual(['stem', 'bar', 'round']);
    const arrows = LETTER_DRAWINGS.Б.capital!.map(([d]) => strokeStart(d)[0]);
    expect(arrows.indexOf(Math.max(...arrows)), 'the arrow on the right is the third').toBe(2);
  });

  test('defect class: в or ь closes its oval before an upper join or stays open at the end of a word, or the pen writes the top of an oval twice', () => {
    const first = (text: string) => layoutHandwriting(text).strokes[0].d;
    for (const one of 'вь') {
      for (const two of ['', '.', ' а', 'л', 'м', 'я', 'ґ']) expect(first(one + two), one + two).toMatch(/ 10 (42|50)$/); // back on the stem
      for (const { lower: two } of alphabet.filter(({ lower }) => !'лмяґ'.includes(lower))) expect(first(one + two), one + two).toMatch(/ 16 43 C[^C]* 26 42$/);
    }
    // Lesson 1 is finished and keeps its joins; after о, в and capitals without a stroke to the right the pen is lifted.
    for (const one of [...'овьбБВГДЗІОРУ']) for (const two of [...'адосб']) {
      const alone = layoutHandwriting(two).strokes.map(({ d }) => d);
      const joined = layoutHandwriting(one + two).strokes.map(({ d }) => d);
      expect(joined.slice(-alone.length), one + two).toEqual(alone);
      expect(joined, one + two).toHaveLength(layoutHandwriting(one).strokes.length + 1 + alone.length);
    }
  });

  test('defect class: a letter touches the one before it above the middle line, as в touched Р, or a capital after a capital loses its own start', () => {
    /** Points along the part of a stroke above the middle line, as the reader sees it, with the slant. */
    const upper = ({ d, x: left }: { d: string; x: number }) => {
      let [x, y] = [0, 0];
      return [...d.matchAll(/([MLCVHh])([^MLCVHh]+)/g)].flatMap(([, command, rest]) => {
        const values = rest.match(/-?[\d.]+/g)!.map(Number);
        const start = [x, y];
        const path = command === 'V' ? [x, values[0]] : command === 'H' ? [values[0], y] : command === 'h' ? [x + values[0], y] : values;
        [x, y] = path.slice(-2);
        if (command === 'M') return [];
        const [a, b] = path.length === 6 ? [path.slice(0, 2), path.slice(2, 4)] : [start, [x, y]];
        return Array.from({ length: 21 }, (_, step) => step / 20)
          .map((t) => [0, 1].map((n) => (1 - t) ** 3 * start[n] + 3 * (1 - t) ** 2 * t * a[n] + 3 * (1 - t) * t * t * b[n] + t ** 3 * [x, y][n]))
          .filter(([, height]) => height <= 36).map(([px, height]) => [px + left - Math.tan((25 * Math.PI) / 180) * height, height]);
      });
    };
    const taught = Object.keys(LETTER_DRAWINGS);
    for (const one of taught.filter((letter) => letter !== 'Ь')) { // no word begins with ь
      const count = layoutHandwriting(one).strokes.length;
      for (const two of taught) {
        const small = layoutHandwriting(one + two.toLowerCase()).strokes;
        const alone = layoutHandwriting(two.toLowerCase()).strokes; // without the stroke that leads to it
        const first = small.slice(0, count).flatMap(upper);
        const second = alone.flatMap(({ d }) => upper({ d, x: small.at(-1)!.x }));
        const gaps = first.flatMap(([x, y]) => second.map(([px, py]) => Math.hypot(px - x, py - y)));
        expect(Math.min(...gaps), one + two.toLowerCase()).toBeGreaterThan(4.5); // the line is 2.8 wide
        expect(layoutHandwriting(one + two).strokes.slice(count).map(({ d }) => d), one + two).toEqual(layoutHandwriting(two).strokes.map(({ d }) => d));
      }
    }
  });

  test.each([
    { letters: 'ПРИВХД', words: ['хто', 'він', 'вода', 'привіт'], figures: 6 * 4 + 4 },
    { letters: 'ГЗБЙЯЬ', words: ['хліб', 'магазин', 'добрий'], figures: 6 * 4 - 1 + 3 }, // ь has no capital
  ])('defect class: the guide of a letter is cut by the edge of its drawing, or capital Р closes on its stem, $letters', ({ letters, words, figures }) => {
    const numbers = (d: string) => d.match(/-?[\d.]+/g)!.map(Number);
    const { container } = render(<HandwritingGuide letters={letterGuides(...letters)} words={words} />);
    const drawings = [...container.querySelectorAll('svg[role="img"]')];
    expect(drawings).toHaveLength(figures);
    for (const drawing of drawings) {
      const label = drawing.getAttribute('aria-label')!;
      const [left, top, width, height] = drawing.getAttribute('viewBox')!.split(' ').map(Number);
      for (const number of [...drawing.querySelectorAll('text')].filter(({ textContent }) => /^\d$/.test(textContent!))) {
        const [x, y] = ['x', 'y'].map((name) => Number(number.getAttribute(name)));
        expect(Math.min(x - 3 - left, left + width - x - 3, y - 7 - top, top + height - y), `${label}, ${number.textContent}`).toBeGreaterThanOrEqual(3);
      }
      // V has one height, H and h have none, and in the others every second number is one; a curve stays within its points.
      const heights = [...drawing.querySelectorAll('g > path[class*="stroke"]')].flatMap((path) =>
        path.getAttribute('d')!.match(/[MLCV][^MLCVHh]+/g)!.flatMap((command) => numbers(command).filter((_, index) => command[0] === 'V' || index % 2)));
      expect(Math.max(...heights), label).toBeLessThan(top + height);
    }
    const [stem, round] = layoutHandwriting('Р').strokes.map(({ d }) => numbers(d));
    expect(round.at(-2)! - stem[0]).toBeGreaterThan(5);
    expect(round.at(-1)).toBeLessThan(36);
  });

  test('defect class: a letter redrawn for a later lesson changes the approved pictures of lesson 1, or that lesson shows the former drawing', () => {
    const digest = createHash('sha256').update(alphabet.map(({ handwriting }) => handwriting).join('\n')).digest('hex');
    expect(digest, 'keep the former drawing in FORMER_GLYPHS').toBe('caff43e949b684eb86600085706dbc20039f3fab2f7cd693f14a4d4dc9589a3f');
    // The guide and the practice of lesson 1 draw with the shared letters and joins.
    const { letters, words } = exercises.writeGuide;
    const drawn = [...letters.flatMap(({ capital, small, next }) => [capital, small, small + next]), ...words, ...exercises.write.letters, exercises.write.copy];
    const shown = [drawn.map((text) => layoutHandwriting(text)), letters.map(({ capital }) => LETTER_DRAWINGS[capital]), exercises.handLetters.map(({ emoji }) => emoji), exercises.handWords.map(({ image }) => image)];
    expect(createHash('sha256').update(JSON.stringify(shown)).digest('hex'), 'lesson 1 is finished: its guide and practice stay as they are').toBe('5225261b6fef8c96f5b02505932f210a5fd850c8119ccc0f81fece45b3bcb1ad');
    expect(letterImage('Н н')).not.toBe(handwritingImage('Н н'));
    const lessons = resolve(__dirname, '../../src/data/a1/lessons');
    const former = readdirSync(lessons, { recursive: true, encoding: 'utf8' }).filter((file) => file.endsWith('.ts') && readFileSync(resolve(lessons, file), 'utf8').includes('handwritingImage'));
    expect(former, 'a new lesson uses letterImage').toEqual(['lesson-01/lesson.ts']);
  });

  test('defect class: a letter is practised that nobody taught, or the teaching part and the practice do not lead to each other', () => {
    const { container } = render(<><HandwritingGuide {...exercises.writeGuide} /><Handwriting guided lines={exercises.write.letters} copy={exercises.write.copy} /></>);
    const practised = exercises.write.letters.filter((line) => line.includes(' ')).flatMap((line) => line.split(' '));
    expect(practised).toHaveLength(12);
    for (const [index, letter] of practised.entries()) {
      expect(screen.getByRole('img', { name: `${index % 2 ? 'small' : 'capital'} ${letter} in handwriting` })).toBeInTheDocument();
    }
    for (const [name, place] of [['On to the handwriting practice', 'handwriting'], ['How the letters are written', 'handwriting-guide']]) {
      const goal = container.querySelector(screen.getByRole('link', { name }).getAttribute('href')!);
      expect(goal, name).toHaveAttribute('data-activity', place);
    }
    expect(() => letterGuides('А', '?')).toThrow('“?”');
  });

  test('defect class: the drawing does not write itself, its strokes overlap in time, or the pen is too fast to follow', () => {
    const { container } = render(<HandwritingGuide {...exercises.writeGuide} />);
    const pens = () => [...container.querySelectorAll<SVGCircleElement>('circle')].filter(({ style }) => style.offsetPath || style.getPropertyValue('offset-path'));
    expect(pens()).toHaveLength(0); // nothing moves before the click
    fireEvent.click(screen.getByRole('button', { name: 'Watch: capital К in handwriting' }));
    const drawing = screen.getByRole('img', { name: 'capital К in handwriting' });
    const times = [...drawing.querySelectorAll<SVGGElement>('g[style*="--delay"]')].map(({ style }) => ['--delay', '--time'].map((name) => parseFloat(style.getPropertyValue(name))));
    expect(times).toHaveLength(2);
    expect(times[0][0]).toBe(0);
    expect(times[1][0]).toBeGreaterThan(times[0][0] + times[0][1]);
    for (const [, seconds] of times) expect(seconds).toBeGreaterThan(1.5);
  });

  test('defect class: a start dot lies hidden under a later stroke, or a number is cut by the edge of its drawing', () => {
    const { container } = render(<HandwritingGuide {...exercises.writeGuide} />);
    const strokes = [...screen.getByRole('img', { name: 'capital Т in handwriting' }).querySelectorAll('path[pathLength], circle')];
    expect(strokes.map(({ tagName }) => tagName)).toEqual([...Array(4).fill('path'), ...Array(4).fill('circle')]);
    const numbers = [...container.querySelectorAll('svg text')].filter(({ textContent }) => /^\d$/.test(textContent!));
    expect(numbers.length).toBeGreaterThan(30);
    for (const number of numbers) {
      const [left, top, width, height] = number.closest('svg')!.getAttribute('viewBox')!.split(' ').map(Number);
      const [x, y] = ['x', 'y'].map((name) => Number(number.getAttribute(name)));
      const place = `${number.closest('svg')!.getAttribute('aria-label')}, ${number.textContent}`;
      expect(Math.min(x - 3 - left, left + width - x - 3, y - 7 - top, top + height - y), place).toBeGreaterThanOrEqual(3);
    }
  });

  test('defect class: a stroke of straight lines counts as no length, so the pen races through it', () => {
    expect(strokeTimes([{ d: 'M0 0 L0 32 L0 64', x: 0 }])[0].seconds).toBe(2);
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

describe('A1 lesson page: one template for every lesson', () => {
  test('defect class: a kind of exercise or block is allowed in the data but the page shows nothing for it', () => {
    const types = source('trail-post/lesson/lesson.ts');
    const kinds = [...types.matchAll(/\| Task<'([a-z-]+)'/g)].map((match) => match[1]);
    expect(kinds).toHaveLength(17);
    for (const kind of kinds) expect(source('trail-post/lesson/LessonExercise.astro')).toContain(`task.kind === '${kind}' && <`);
    const fields = [...types.slice(types.indexOf('export type LessonBlock'), types.indexOf('export interface LessonPart')).matchAll(/^ {2}\| \{ (\w+)/gm)].map((match) => match[1]);
    expect(fields).toHaveLength(14);
    for (const field of fields) expect(source('trail-post/lesson/LessonBlock.astro')).toContain(`{'${field}' in block && <`);
  });

  test('defect class: the page is written for lesson 1 only', () => {
    const page = source('pages/a1/lesson-[number].astro');
    expect(page).toContain("import.meta.glob<{ lesson: Lesson }>('../../data/a1/lessons/*/lesson.ts'");
    expect(page + template).not.toMatch(/lessons\/lesson-\d|recordings|Lesson 1\b/);
  });

  test('defect class: a link of the trail leads nowhere, or the exercises are misnumbered', () => {
    const ids = lesson.parts.map(({ id }) => id);
    expect(new Set(ids).size).toBe(ids.length);
    const tasks = blocks.filter((block) => 'exercise' in block);
    expect(tasks.map((block) => numberExercises(lesson).get(block))).toEqual(Array.from({ length: 19 }, (_, index) => index + 1));
  });

  test('defect class: a mark in the text is shown raw, or a word names a recording that does not exist', () => {
    const sound = { url: '/audio/kit.mp3', text: 'кіт' };
    expect(parseProse('So {kit}, **і** or *m*: [a (b)](https://example.org/A_(b).jpg).', { kit: sound })).toEqual([
      { type: 'text', text: 'So ' }, { type: 'sound', sound }, { type: 'text', text: ', ' }, { type: 'uk', text: 'і' }, { type: 'text', text: ' or ' },
      { type: 'em', text: 'm' }, { type: 'text', text: ': ' }, { type: 'link', text: 'a (b)', href: 'https://example.org/A_(b).jpg' }, { type: 'text', text: '.' },
    ]);
    expect(() => parseProse('{dog}', { kit: sound })).toThrow('{dog}');
    for (const text of [...prose, ...lesson.credits.text]) {
      for (const token of parseProse(text, lesson.sounds)) if (token.type === 'text') expect(token.text).not.toMatch(/[{}*[\]]/);
    }
  });

  test('defect class: the trail marks the wrong part, or its list cannot be closed', () => {
    const { container } = render(<>
      <nav data-trail><button type="button" aria-expanded="false"><b /><span /></button><ol><li><a href="#one">One</a></li><li><a href="#two">Two</a></li></ol></nav>
      <section id="one" /><section id="two" />
    </>);
    const top = (id: string, value: number) => vi.spyOn(document.getElementById(id)!, 'getBoundingClientRect').mockReturnValue({ top: value } as DOMRect);
    top('one', 10);
    top('two', 5000);
    vi.spyOn(document.documentElement, 'scrollHeight', 'get').mockReturnValue(9000);
    initTrail(container);
    const button = screen.getByRole('button');
    const here = () => container.querySelector('a[aria-current="location"]')?.textContent;
    expect([here(), button.textContent]).toEqual(['One', 'One1 / 2']);
    top('one', -4000);
    top('two', 20);
    fireEvent.scroll(window);
    expect([here(), button.textContent]).toEqual(['Two', 'Two2 / 2']);
    fireEvent.click(button);
    expect(button).toHaveAttribute('aria-expanded', 'true');
    fireEvent.keyDown(screen.getByRole('link', { name: 'One' }), { key: 'Escape' });
    expect(button).toHaveAttribute('aria-expanded', 'false');
    expect(button).toHaveFocus();
    fireEvent.click(button);
    fireEvent.click(document.body);
    expect(button).toHaveAttribute('aria-expanded', 'false');
    vi.restoreAllMocks();
  });
});

describe('Spoken lesson 1', () => {
  class Take {
    constructor(public url: string) { takes.push(this); }
    set src(url: string) { this.url = url; }
    currentTime = 0;
    onplaying?: () => void;
    ontimeupdate?: () => void;
    onended?: () => void;
    pause = vi.fn();
    removeAttribute = vi.fn();
    load = vi.fn();
    play = async () => { this.onplaying?.(); };
  }
  let takes: Take[];
  beforeEach(() => {
    takes = [];
    vi.stubGlobal('Audio', Take);
  });
  afterEach(() => vi.unstubAllGlobals());

  test('the eye prompt and its answer replay the single word and distinguish the two identical vowels', () => {
    const { container } = render(<Speech files={paths} words={vocabulary}><Stress /></Speech>);
    const first = within(container.querySelector('fieldset')!);
    const one = first.getByRole('button', { name: 'о₁' });
    const two = first.getByRole('button', { name: 'о₂' });
    expect(first.queryByText('eye')).toBeNull();
    fireEvent.click(first.getByRole('button', { name: /Play the prompt/ }));
    expect(takes.at(-1)!.url).toBe('/audio/a1/lesson-01/oko.mp3');
    fireEvent.click(two);
    expect(first.getByRole('status')).toHaveTextContent('Try again');
    expect(first.queryByText('eye')).toBeNull();
    fireEvent.click(two);
    const answer = within(first.getByRole('status'));
    expect(answer.getByText('Try again')).toBeVisible();
    expect(answer.getByText(/о₁/)).toHaveTextContent('eye');
    fireEvent.click(answer.getByRole('button', { name: 'о́ко' }));
    expect(takes).toHaveLength(2);
    expect(takes[1].url).toBe(takes[0].url);
    fireEvent.click(one);
    expect(first.getByRole('status')).toHaveTextContent('Correct');
  });

  test('both opening controls play Anna’s greeting and leave the learner a silent turn', () => {
    const { container } = render(<Speech files={paths} words={vocabulary}><Greetings /></Speech>);
    const greeting = container.querySelector<HTMLElement>('.speak-pause')!;
    for (const name of ['Play ' + words.hi.uk, words.hi.uk]) {
      fireEvent.click(within(greeting).getByRole('button', { name }));
      expect(takes.at(-1)!.url).toBe(data.say('pryvit').url);
      expect(greeting.querySelector('[data-ready=true]')).toBeNull();
      act(() => takes.at(-1)!.onended!());
      expect(greeting.querySelector('[data-ready=true]')).toBeVisible();
    }
    fireEvent.click(screen.getAllByRole('button', { name: 'Show a sample answer' })[0]);
    fireEvent.click(screen.getAllByRole('button', { name: 'Play ' + words.hi.uk })[1]);
    expect(takes.map(take => take.url)).toEqual(Array(3).fill(data.say('pryvit').url));
  });

  test('the same cast voices each role in prompts, choices, samples and dialogues', () => {
    const { container } = render(<Trial files={paths} />);
    const names = container.querySelector<HTMLElement>('#names')!;
    const speak = container.querySelector<HTMLElement>('#speak')!;
    const rows = readFileSync(resolve(__dirname, '../../../plans/a1-course/lessons/lesson-01/voices.tsv'), 'utf8');
    const voices = new Map(rows.trim().split('\n').map(row => {
      const [id, , voice] = row.split('\t');
      return [paths[id], voice] as const;
    }));
    const play = (group: HTMLElement, name: RegExp) => {
      const start = takes.length;
      for (const button of within(group).getAllByRole('button', { name })) fireEvent.click(button);
      return takes.slice(start).map(take => voices.get(take.url));
    };
    const marta = 'computer-Achernar', oleh = 'computer-Puck', you = 'computer-Leda';
    expect(play(names, /^(Play the prompt|Reply [12])$/)).toEqual([
      marta, oleh, oleh, marta, oleh, oleh, marta, oleh, oleh, oleh,
    ]);
    expect(play(names, /^Play sample answer/)).toEqual([you, you]);
    expect(play(speak, /^Play the prompt$/)).toEqual([oleh, oleh, oleh, 'Anna Ohoiko']);
    expect(play(speak, /^Play sample answer/)).toEqual([you, you, you, 'Anna Ohoiko']);
    fireEvent.click(within(names).getByText(/Play the conversation/));
    expect(takes.at(-1)!.url).toBe(paths[meeting.take.id]);
  });

  test('a first miss leaves the spoken key and explanations hidden, including after a retry', () => {
    const { container } = render(<Speech files={paths} words={vocabulary}>
      <SetWithKey count={1} model={<Line clip={lines.matched} />}>
        <Question number={1} heard={martaAsk} options={[words.mom, words.dad]} answer={1}
          reply={oleh} explanation={lines.nameOleh.en} />
      </SetWithKey>
    </Speech>);
    const wrong = () => fireEvent.click(screen.getByRole('button', { name: 'Choose reply 1' }));
    wrong();
    expect(screen.getByRole('status')).toHaveTextContent('Try again');
    expect(container.querySelector('[data-result=right]')).toBeNull();
    expect(screen.queryByText(lines.matched.en)).toBeNull();
    expect(screen.queryByText(lines.nameOleh.en)).toBeNull();
    expect(screen.getByRole('button', { name: 'Play the prompt' })).toBeVisible();
    wrong();
    expect(screen.getByText(lines.matched.en)).toBeVisible();
    expect(screen.getByText(lines.nameOleh.en)).toBeVisible();
    fireEvent.click(screen.getByRole('button', { name: /Try again/ }));
    wrong();
    expect(screen.queryByText(lines.matched.en)).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Show the answer' }));
    expect(screen.getByText(lines.matched.en)).toBeVisible();
  });

  test('a correct choice stays correct after another tap until the learner selects Retry', () => {
    render(<Speech files={paths} words={vocabulary}>
      <Question number={1} options={[words.mom.uk, words.dad.uk]} answer={1} />
    </Speech>);
    const wrong = screen.getByRole('button', { name: words.mom.uk });
    const right = screen.getByRole('button', { name: words.dad.uk });
    fireEvent.click(right);
    fireEvent.click(wrong);
    expect(screen.getByRole('status')).toHaveTextContent('Correct');
    expect(right).toHaveAttribute('aria-pressed', 'true');
    fireEvent.click(screen.getByRole('button', { name: /Retry/ }));
    fireEvent.click(wrong);
    expect(screen.getByRole('status')).toHaveTextContent('Try again');
  });

  test('undoing a miss preserves the first incorrect tile attempt and the second opens the key', () => {
    const { container } = render(<Speech files={paths} words={vocabulary}>
      <SetWithKey count={1} model={<Line clip={lines.matched} />}>
        <BuildWord number={1} prompt="Mom" tiles="амма" answer={words.mom} />
      </SetWithKey>
    </Speech>);
    const tiles = screen.getAllByRole('button', { name: /^[ам]$/u });
    for (const tile of tiles) fireEvent.click(tile);
    expect(container).toHaveTextContent('Try again');
    expect(container).not.toHaveTextContent(words.mom.uk);
    expect(screen.queryByText(lines.matched.en)).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Undo' }));
    fireEvent.click(tiles[3]);
    expect(container).toHaveTextContent(words.mom.uk);
    expect(screen.getByText(lines.matched.en)).toBeVisible();
    fireEvent.click(screen.getByRole('button', { name: 'Reset' }));
    expect(screen.queryByText(lines.matched.en)).toBeNull();
    for (const tile of tiles) fireEvent.click(tile);
    fireEvent.click(screen.getByRole('button', { name: 'Show the answer' }));
    expect(screen.getByText(lines.matched.en)).toBeVisible();
  });

  test('menu numbers, printed part headings and the counter agree at each scroll position', () => {
    const { container } = render(<Trial files={paths} />);
    const menu = screen.getByRole('combobox', { name: 'Jump to' }) as HTMLSelectElement;
    const entries = Array.from(menu.options).filter(option => option.value);
    const parts = entries.map(option => container.querySelector<HTMLElement>('#' + option.value)!);
    let at = 0;
    for (const [i, part] of parts.entries()) {
      vi.spyOn(part, 'getBoundingClientRect').mockImplementation(() => new DOMRect(0, (i - at) * 500, 300, 500));
    }
    for (const [i, option] of entries.entries()) {
      at = i;
      fireEvent.scroll(window);
      expect(option.textContent).toMatch(new RegExp('^' + (i + 1) + '[.] '));
      expect(parts[i].querySelector('h1,h2')!.textContent).toMatch(new RegExp('^' + (i + 1) + '[.] '));
      expect(screen.getByText('Part ' + (i + 1) + ' of ' + entries.length)).toBeVisible();
    }
    vi.restoreAllMocks();
  });

  test('the sound and meaning cue appears just once by the first playable word', () => {
    const { container } = render(<Trial files={paths} />);
    const cue = screen.getByText('Tap for sound and meaning.');
    expect(container.querySelector('header')).toContainElement(cue);
  });

  test('covering one set hides only its words, keeps later controls usable and stops playback', () => {
    render(<Speech files={paths} words={vocabulary}>
      <CoverWords cover="Cover first" uncover="Uncover first"><Line clip={words.mom} /></CoverWords>
      <CoverWords cover="Cover second" uncover="Uncover second"><Line clip={words.dad} /></CoverWords>
      <Line clip={words.here} />
    </Speech>);
    const first = screen.getByRole('button', { name: words.mom.uk });
    fireEvent.click(first);
    fireEvent.click(screen.getByRole('button', { name: 'Cover first' }));
    expect(takes[0].pause).toHaveBeenCalledOnce();
    expect(first).not.toBeVisible();
    expect(screen.queryByRole('button', { name: words.mom.uk })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: words.dad.uk }));
    expect(takes.at(-1)!.url).toBe(paths.tato);
    fireEvent.click(screen.getByRole('button', { name: 'Cover second' }));
    fireEvent.click(screen.getByRole('button', { name: 'Uncover first' }));
    expect(first).toBeVisible();
    expect(screen.queryByRole('button', { name: words.dad.uk })).toBeNull();
    expect(screen.getByRole('button', { name: words.here.uk })).toBeVisible();
  });

  test('borrowed Commons recordings identify the same speaker and file as the source lesson and credit the licence', () => {
    const rows = readFileSync(resolve(__dirname, '../../../plans/a1-course/lessons/lesson-01/voices.tsv'), 'utf8');
    const [header, ...cast] = rows.trimEnd().split('\n').map(line => line.split('\t'));
    for (const [id, { voice, source }] of Object.entries(forOtherLessons)) {
      if (!source.startsWith('https://commons.wikimedia.org/')) continue;
      const row = cast.find(([file]) => file === id)!;
      expect(row[header.indexOf('speaker')], id).toBe(voice);
      expect(decodeURI(row[header.indexOf('original')]), id).toBe(source);
      const lingualibre = source.endsWith('.wav');
      expect(row[header.indexOf('licence')], id).toBe('https://creativecommons.org/licenses/' + (lingualibre ? 'by-sa/4.0/' : 'by/3.0/us/'));
      const speakers: Record<string, string> = { zhenia: 'Zhenia Muzyka', halia: 'Halia Raptova', tohaomg: 'Tohaomg' };
      expect(row[header.indexOf('credit')], id).toContain(speakers[voice]);
    }
  });

  test('the next lesson link uses the course title for the requested number', () => {
    const tenth = units.flatMap(unit => unit.lessons).find(item => item.number === 10)!;
    render(<LessonEnd message="End of lesson 9." nextLesson={10} />);
    const link = screen.getByRole('link');
    expect(link).toHaveAccessibleName('Lesson 10 — ' + tenth.title + ' →');
    expect(link).toHaveAttribute('href', 'https://learn-ukrainian.github.io/a1/lesson-10/');
  });

  test('the lesson finishes with a labelled credits panel and a link to the next course page', () => {
    const { container } = render(<Trial files={paths} />);
    const footer = within(container.querySelector('footer')!);
    expect(footer.getByText(/Credits/)).toBeVisible();
    expect(footer.getByText('End of lesson 1.')).toBeVisible();
    const next = footer.getByRole('link', { name: 'Lesson 2 — ' + units[0].lessons[1].title + ' →' });
    expect(next).toHaveAttribute('href', 'https://learn-ukrainian.github.io/a1/lesson-02/');
  });

  test('the greeting key follows both situations and replays the answers in order after both attempts', () => {
    const { container } = render(<Speech files={paths} words={vocabulary}><Greetings /></Speech>);
    const questions = container.querySelectorAll('fieldset');
    const choose = (i: number) => fireEvent.click(within(questions[i]).getByRole('button', { name: 'Choose ' + words.hello.uk }));
    choose(0);
    expect(within(questions[0]).getByRole('status')).toHaveTextContent('Correct');
    expect(screen.queryByText(/A polite greeting for a stranger/)).toBeNull();
    choose(1);
    expect(within(questions[1]).getByRole('status')).toHaveTextContent('Try again');
    expect(screen.queryByText(/A polite greeting for a stranger/)).toBeNull();
    fireEvent.click(within(questions[1]).getByRole('button', { name: 'Show the answer' }));
    const key = screen.getByText(/A polite greeting for a stranger/).closest('ol')!;
    expect(questions[1].compareDocumentPosition(key) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    const answers = within(key).getAllByRole('listitem');
    for (const [i, clip] of [words.hello, words.hi].entries()) {
      fireEvent.click(within(answers[i]).getByRole('button', { name: 'Play ' + clip.uk }));
      expect(takes.at(-1)!.url).toBe(paths[clip.id]);
    }
    fireEvent.click(within(questions[1]).getByRole('button', { name: /Try again/ }));
    expect(key).not.toBeInTheDocument();
  });

  test('a word gloss keeps the meaning of the whole line available', () => {
    render(<Speech files={paths} words={vocabulary}><Line clip={lines.pleased} help="repeat" /></Speech>);
    fireEvent.click(screen.getByRole('button', { name: 'Play ' + lines.pleased.uk }));
    fireEvent.click(screen.getByRole('button', { name: 'приє́мно!' }));
    expect(screen.getByText(words.nice.en)).toBeVisible();
    expect(screen.getByText(lines.pleased.en)).toBeVisible();
  });

  test('a complete exchange hands over to the learner only after the last voice', () => {
    render(<Speech files={paths} words={vocabulary}><Conversation {...mates} pause /></Speech>);
    expect(screen.queryByText('Your turn')).toBeNull();
    fireEvent.click(screen.getByText(/Play the conversation/));
    expect(screen.queryByText('Your turn')).toBeNull();
    act(() => takes[0].onended?.());
    expect(screen.getByText('Your turn')).toBeVisible();
  });

  test('vowel previews play without choosing and the revealed isolated answer replays separately', () => {
    render(<Speech files={paths} words={vocabulary}>
      <Question number={1} heard={reading(words.u)} options={['а', 'о', 'у']} answer={2}
        previews={[words.a, words.o, words.u]} example={words.here} />
    </Speech>);
    fireEvent.click(screen.getByRole('button', { name: 'Preview ' + words.o.uk }));
    expect(takes[0].url).toBe(paths['anna-o']);
    expect(screen.queryByRole('status')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: words.a.uk }));
    expect(screen.getByRole('status')).not.toHaveTextContent(words.here.en);
    fireEvent.click(screen.getByRole('button', { name: 'Show the answer' }));
    const answer = within(screen.getByRole('status'));
    fireEvent.click(answer.getByRole('button', { name: words.u.uk }));
    expect(takes.at(-1)!.url).toBe(paths['anna-u']);
    fireEvent.click(answer.getByRole('button', { name: words.here.uk }));
    expect(takes.at(-1)!.url).toBe(paths.tut);
  });

  test('a learner can stop the whole conversation, clear its portrait and start again', () => {
    const { container } = render(<Speech files={paths} words={vocabulary}><Conversation {...mates} /></Speech>);
    fireEvent.click(screen.getByText(/Play the conversation/));
    fireEvent.click(screen.getByRole('button', { name: /Stop/ }));
    expect(takes[0].pause).toHaveBeenCalledOnce();
    expect(takes[0].removeAttribute).toHaveBeenCalledWith('src');
    expect(takes[0].load).toHaveBeenCalledOnce();
    expect(container.querySelector('[data-speaking=true]')).toBeNull();
    fireEvent.click(screen.getByText(/Play the conversation/));
    expect(takes.map(take => take.url)).toEqual([paths[mates.take.id], paths[mates.take.id]]);
  });

  test('choosing a spoken reply and retrying restores the hidden question and withdraws the group answer', () => {
    const { container } = render(<Speech files={paths} words={vocabulary}>
      <SetWithKey count={1} model={<Line clip={lines.matched} />}>
        <Question number={1} heard={martaAsk} options={[meeting.lines[1].line, meeting.lines[3].line]} answer={1} reply={oleh} />
      </SetWithKey>
    </Speech>);
    fireEvent.click(screen.getByRole('button', { name: 'Reply 1' }));
    expect(screen.queryByRole('status')).toBeNull();
    const choose = screen.getByRole('button', { name: 'Choose reply 1' });
    expect(choose).toHaveTextContent('Choose');
    fireEvent.click(choose);
    expect(screen.queryByText(lines.matched.en)).toBeNull();
    fireEvent.click(choose);
    expect(screen.getByText(lines.matched.en)).toBeVisible();
    fireEvent.click(screen.getByRole('button', { name: /Try again/ }));
    expect(screen.queryByRole('status')).toBeNull();
    expect(container.innerHTML).not.toMatch(/\p{Script=Cyrillic}/u);
    fireEvent.click(screen.getByRole('button', { name: 'Choose reply 2' }));
    expect(screen.getByRole('status')).toHaveTextContent('Correct');
  });

  test('a learner can hear just the missing side of each exchange without revealing the script', () => {
    const { container } = render(<Speech files={paths} words={vocabulary}>
      <Speaking prompts={[yours.lines[0], yours.lines[2]]} learner={learner} gaps={['…', '…']}
        examples={[yours.lines[1].line, yours.lines[3].line]} />
    </Speech>);
    fireEvent.click(screen.getByRole('button', { name: 'Play sample answer 2' }));
    expect(takes[0].url).toBe(paths[yours.lines[3].line.id]);
    expect(container.textContent).not.toContain(yours.lines[3].line.uk);
  });

  test('tapping a vowel in the unmarked word selects that occurrence of the vowel', () => {
    const prompt = words.mom.uk.replaceAll('\u0301', '');
    render(<Speech files={paths} words={vocabulary}>
      <Question number={1} prompt={prompt} solution={words.mom} pattern="● ○" heard={reading(words.mom)}
        options={['а₁', 'а₂']} answer={0} />
    </Speech>);
    const vowels = screen.getAllByRole('button', { name: /^а[₁₂]$/u });
    expect(vowels[0].parentElement).toHaveTextContent(prompt);
    fireEvent.click(vowels[1]);
    expect(screen.getByRole('status')).toHaveTextContent('Try again');
    fireEvent.click(vowels[0]);
    expect(screen.getByRole('status')).toHaveTextContent('Correct');
  });

  test('capital highlighting distinguishes a capital from the same letter later in the word', () => {
    const { container } = render(<Joined text={lines.momHere.uk} highlightCapitals />);
    const strokes = [...container.querySelectorAll('svg g > g > path')];
    const capital = layoutHandwriting(lines.momHere.uk[0]).strokes.length;
    expect(strokes.length).toBeGreaterThan(capital);
    const colour = strokes[0].getAttribute('stroke');
    expect(strokes.slice(0, capital).every(stroke => stroke.getAttribute('stroke') === colour)).toBe(true);
    expect(strokes.slice(capital).every(stroke => stroke.getAttribute('stroke') !== colour)).toBe(true);
  });

  test('an intentionally silent word shows its meaning without a control and an unknown recording still fails', () => {
    const [group] = wordList.groups;
    const [item] = group.items;
    const review = (line: string) => <Speech files={paths} words={vocabulary}>
      <MyWords list={{ ...wordList, groups: [{ ...group, items: [{ ...item, line, picture: '' }] }] }} recordings={[]} />
    </Speech>;
    render(review(''));
    expect(screen.getByText(item.uk)).toBeVisible();
    expect(screen.getByText(item.en)).toBeVisible();
    expect(screen.queryByRole('button')).toBeNull();
    expect(() => render(review(item.line))).toThrow(/Missing word list recording/);
  });

  test.each(["'", '’', 'ʼ', ':', '-'])('the %s mark interrupts joins and remains visible when tracing', mark => {
    const letter = words.a.uk;
    const text = letter + mark + letter;
    const { container } = render(<><Joined text={text} /><Trace lines={[text]} /></>);
    expect(container.querySelector('circle')).toBeNull();
    const strokes = layoutHandwriting(text).strokes;
    const single = layoutHandwriting(letter).strokes;
    expect(strokes.length).toBeGreaterThan(2 * single.length);
    expect(strokes.slice(-single.length).map(s => s.d)).toEqual(single.map(s => s.d));
    fireEvent.click(screen.getByRole('button', { name: 'Watch ' + text }));
    expect(container.querySelectorAll('path[pathLength]')).toHaveLength(strokes.length);
  });

  test('the blank dictation pad accepts and clears ink without giving a model or transcript', () => {
    const { container } = render(<BlankPad />);
    const line = screen.getByRole('img');
    expect(container.innerHTML).not.toMatch(/\p{Script=Cyrillic}/u);
    expect(screen.getAllByRole('button')).toHaveLength(1);
    const clear = screen.getByRole('button', { name: 'Clear' });
    const count = line.querySelectorAll('path').length;
    expect(clear).toBeDisabled();
    fireEvent.pointerDown(line, { pointerId: 3, isPrimary: true, button: 0, clientX: 4, clientY: 6 });
    fireEvent.pointerMove(line, { pointerId: 3, clientX: 12, clientY: 9 });
    expect(line.querySelectorAll('path')).toHaveLength(count + 1);
    fireEvent.click(clear);
    expect(line.querySelectorAll('path')).toHaveLength(count);
  });

  test('shared handwriting offers just the small soft sign for practice', () => {
    const sign = letters.find(letter => letter.upper === 'Ь')!;
    const pair = sign.word.uk.slice(-2);
    const { container } = render(<Writing upper={sign.upper} pair={pair} words={[sign.word.uk]} />);
    expect(container.textContent).not.toContain(sign.upper);
    expect(screen.getAllByRole('img')).toHaveLength(1);
    expect(screen.getByRole('img')).toHaveAccessibleName('Joined handwriting to trace: ' + sign.lower);
  });

  test('shared handwriting leaves punctuation separate from the letter joins', () => {
    for (const mark of ['!', '?', '—']) {
      const term = words.mom.uk;
      const { container, unmount } = render(<Joined text={term + mark} />);
      const drawing = screen.getByRole('img');
      const strokes = layoutHandwriting(term.replaceAll('\u0301', '')).strokes.length;
      expect(drawing.querySelectorAll('g > g > path').length).toBeGreaterThan(strokes);
      expect(container.querySelectorAll('circle')).toHaveLength(3);
      unmount();
    }
  });

  test.each(['І', 'Ї'])('the dots in %s survive removing stress in specimens, animation and copy overlays', upper => {
    const letter = letters.find(item => item.upper === upper)!.lower;
    const accented = letter + '\u0301';
    const plain = layoutHandwriting(letter).strokes;
    const dots = plain.slice(upper === 'Ї' ? -2 : -1);
    expect(dots.every(dot => strokeStart(dot.d)[1] < 36)).toBe(true);
    expect(letterImage(accented)).toEqual(letterImage(letter));
    const { container } = render(<>
      <Joined text={accented} /><Joined text={accented} quiz />
      <Handwriting lines={[accented]} copy={accented} />
    </>);
    expect(container.innerHTML).not.toContain('\u0301');
    fireEvent.click(screen.getByRole('button', { name: 'Watch ' + letter + ' being written' }));
    fireEvent.click(screen.getByRole('button', { name: 'Compare with ' + letter }));
    for (const drawing of screen.getAllByRole('img')) {
      const strokes = drawing.querySelectorAll('path[transform], g > g > path');
      expect([...strokes].map(path => path.getAttribute('d'))).toEqual(plain.map(stroke => stroke.d));
    }
  });

  test('shared handwriting can trace a stressed question without losing any letters or punctuation', () => {
    const text = lines.askMom.uk.replaceAll('\u0301', '');
    render(<Trace lines={[lines.askMom.uk]} />);
    fireEvent.click(screen.getByRole('button', { name: 'Watch ' + text }));
    const pad = screen.getByRole('img', { name: 'Joined handwriting to trace: ' + text });
    expect(pad.querySelectorAll('path[pathLength]')).toHaveLength(layoutHandwriting(text).strokes.length);
    expect(layoutHandwriting(lines.askMom.uk)).toEqual(layoutHandwriting(text));
  });

  test('a handwritten answer uses the unaccented spelling and still plays the original word', () => {
    const { container } = render(<Speech files={paths} words={vocabulary}>
      <Question number={1} options={['1', '2']} answer={1} handwritten={<Joined quiz text={words.mom.uk} />} solution={words.mom} />
    </Speech>);
    fireEvent.click(screen.getByRole('button', { name: '2' }));
    expect(container.innerHTML).not.toContain('\u0301');
    fireEvent.click(screen.getByRole('button', { name: words.mom.uk.replaceAll('\u0301', '') }));
    expect(takes.at(-1)!.url).toBe(paths.mama);
  });

  test('shared picture clues can wait for playback to reveal their meaning', () => {
    const letter = letters.find(item => item.upper === 'А')!;
    render(<Speech files={paths} words={vocabulary}><Card letter={letter} hideMeaning /></Speech>);
    expect(screen.queryByText(letter.word.en)).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: letter.word.uk }));
    expect(screen.getByText(letter.word.en)).toBeVisible();
    expect(takes.at(-1)!.url).toBe(paths.mama);
  });

  test('all ten repeat instructions play the same one-word request, including the review card', () => {
    const { container } = render(<Trial files={paths} />);
    const cues = Array.from(container.querySelectorAll<HTMLButtonElement>('button'))
      .filter(button => button.textContent.includes('Повторі́ть.'));
    expect(cues).toHaveLength(10);
    for (const cue of cues) fireEvent.click(cue);
    expect(takes.map(take => take.url)).toEqual(Array(10).fill('/audio/a1/lesson-01/povtorit.mp3'));
  });

  test('the opening and word list play the existing syllable term with its meaning', () => {
    render(<Speech files={paths} words={vocabulary}><Greetings /><WordList /></Speech>);
    const word = recordings.sklad;
    const prompt = screen.getByRole('button', { name: word.uk });
    fireEvent.click(prompt);
    expect(prompt.closest('p')).toHaveTextContent(word.en);
    const review = screen.getByRole('button', { name: word.uk + ' ' + word.en });
    fireEvent.click(review);
    expect(takes.map(take => take.url)).toEqual(Array(2).fill(data.say('sklad').url));
  });

  test('the word list shows meanings immediately and plays the assigned line, including questions and words in context', () => {
    render(<Speech files={paths} words={vocabulary}><WordList /></Speech>);
    const recordings = [
      'pryvit', 'dobryi-den', 'yak-vas-zvaty', 'mene-zvaty', 'marta-back', 'duzhe-pryiemno',
      'mama', 'tato', 'tut', 'tak', 'mama-tut', 'mama-tut-q', 'tak-mama-tut',
      'sklad', 'tato-tam', 'mak', 'kakao', 'oko-kakao', 'kava-anna', 'family-3', 'read-3',
      'yak', 'vas-natural', 'mene', 'zvaty', 'marta-back', 'slukhaite', 'povtorit', 'chytaite', 'pyshit',
    ];
    const entries = wordList.groups.flatMap(group => group.items);
    const buttons = screen.getAllByRole('button');
    expect(buttons).toHaveLength(entries.length);
    buttons.forEach((button, i) => {
      const entry = entries[i];
      expect(button).toBeVisible();
      expect(button).toHaveTextContent(entry.uk);
      expect(button).toHaveTextContent(entry.en);
      fireEvent.click(button);
    });
    expect(takes.map(take => take.url)).toEqual(recordings.map(id => paths[id]));
    expect(screen.getAllByRole('link').map(link => decodeURIComponent(link.getAttribute('href')!)))
      .toContain('https://learn-ukrainian.github.io/lexicon/мама/');
  });

  test('a name question plays its whole phrase and each word separately without losing meaning', () => {
    render(<Speech files={paths} words={vocabulary}><Line clip={lines.askName} help="repeat" /></Speech>);
    expect(screen.queryByText(lines.askName.en)).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Play Як вас зва́ти?' }));
    expect(screen.getByText(lines.askName.en)).toBeVisible();
    fireEvent.click(screen.getByRole('button', { name: 'вас' }));
    expect(screen.getByText('you')).toBeVisible();
    expect(takes.map(take => take.url)).toEqual([paths['yak-vas-zvaty'], paths['vas-natural']]);
    expect(takes[0].pause).toHaveBeenCalledOnce();
  });

  test('hearing the prompt or a reply cannot reveal transcripts or commit an answer', () => {
    const { container } = render(<Speech files={paths} words={vocabulary}>
      <Question number={1} heard={martaAsk} options={[meeting.lines[1].line, meeting.lines[3].line]} answer={1} reply={oleh} />
    </Speech>);
    for (const button of screen.getAllByRole('button', { name: /^(Play the prompt|Reply [12])$/ })) fireEvent.click(button);
    expect(takes.map(take => take.url)).toEqual([paths['marta-ask'], paths['meet-2'], paths['meet-4']]);
    expect(container.innerHTML).not.toMatch(/\p{Script=Cyrillic}|What's your name|My name is/u);
    fireEvent.click(screen.getByRole('button', { name: 'Choose reply 1' }));
    expect(screen.getByRole('status')).toHaveTextContent('Try again');
    expect(container.innerHTML).not.toMatch(/\p{Script=Cyrillic}/u);
    fireEvent.click(screen.getByRole('button', { name: 'Show the answer' }));
    expect(screen.getByText(lines.askName.en)).toBeVisible();
    expect(screen.getByRole('status')).toHaveTextContent('Мене́ зва́ти Оле́г.');
    fireEvent.click(screen.getByRole('button', { name: 'Choose Мене́ зва́ти Оле́г.' }));
    expect(screen.getByRole('status')).toHaveTextContent('Correct');
  });

  test('a second conversation waits half a second and follows the second recording’s own clock', () => {
    vi.useFakeTimers();
    try {
      const { container } = render(<Speech files={paths} sources={paths} words={vocabulary}>
        <Conversation {...mates} followedBy={meeting} />
      </Speech>);
      const active = () => container.querySelector('[data-speaking=true]');
      const play = screen.getByText(/Play the conversation/);
      fireEvent.click(play);
      expect(active()).toHaveTextContent(mates.lines[0].speaker.label.uk);
      act(() => takes[0].onended?.());
      expect(active()).toBeNull();
      act(() => vi.advanceTimersByTime(499));
      expect(takes[0].url).toBe(paths[mates.take.id]);
      act(() => vi.advanceTimersByTime(1));
      expect(takes[0].url).toBe(paths[meeting.take.id]);
      expect(active()).toHaveTextContent(meeting.lines[0].speaker.label.uk);
      act(() => { takes[0].currentTime = meeting.lines[1].start; takes[0].ontimeupdate?.(); });
      expect(active()).toHaveTextContent(meeting.lines[1].speaker.label.uk);
      act(() => takes[0].onended?.());
      expect(active()).toBeNull();
      expect(play).toHaveAttribute('aria-pressed', 'false');
      fireEvent.click(play);
      act(() => takes[1].onended?.());
      fireEvent.click(screen.getByText(/Stop the conversation/));
      act(() => vi.runOnlyPendingTimers());
      expect(takes[1].url).toBe(paths[mates.take.id]);
      expect(active()).toBeNull();
    } finally { vi.useRealTimers(); }
  });

  test('the paired conversation cannot start when its second recording is missing', () => {
    render(<Speech files={{ ...paths, [meeting.take.id]: '' }} words={vocabulary}>
      <Conversation {...mates} followedBy={meeting} />
    </Speech>);
    expect(screen.getByText(/Play the conversation/)).toBeDisabled();
  });

  test('whole-take playback follows the current speaker and ignores a replaced clip ending', () => {
    const timed = mates.lines.map((line, i) => ({ ...line, start: i * 1.5 }));
    const { container } = render(<Speech files={paths} words={vocabulary}>
      <Conversation take={mates.take} lines={timed} />
      <Speaking prompts={[yours.lines[0]]} gaps={['…']} learner={learner} />
    </Speech>);
    fireEvent.click(screen.getByText(/Play the conversation/));
    expect(takes.map(take => take.url)).toEqual([paths[mates.take.id]]);
    const active = () => container.querySelectorAll('[data-speaking=true]');
    expect(active()).toHaveLength(1);
    expect(active()[0]).toHaveTextContent(mates.lines[0].speaker.label.uk);
    act(() => { takes[0].currentTime = 1.6; takes[0].ontimeupdate?.(); });
    expect(active()[0]).toHaveTextContent(oleh.label.uk);
    fireEvent.click(screen.getByRole('button', { name: 'Play the prompt' }));
    act(() => takes[0].onended?.());
    expect(active()).toHaveLength(1);
    expect(container.querySelector('[data-ready=true]')).toBeNull();
    act(() => takes[1].onended?.());
    expect(active()).toHaveLength(0);
    expect(container.querySelector('[data-ready=true]')).toHaveTextContent(learner.label.uk);
  });

  test('the microphone passes to the learner only after the current speaker has finished', () => {
    const { container } = render(<Speech files={paths} words={vocabulary}>
      <Speaking prompts={[yours.lines[0], yours.lines[2]]} learner={learner} gaps={['…', '…']} learnerFirst />
    </Speech>);
    const lit = () => container.querySelectorAll('[data-ready=true]');
    const prompts = screen.getAllByRole('button', { name: 'Play the prompt' });
    expect(lit()).toHaveLength(1);
    for (const prompt of prompts) {
      fireEvent.click(prompt);
      expect(lit()).toHaveLength(0);
      act(() => takes.at(-1)!.onended?.());
      expect(lit()).toHaveLength(1);
      expect(prompt.closest('.speak-pause')).toContainElement(lit()[0]);
    }
  });

  test('the course checker can identify visible recordings without exposing the hidden reply paths', () => {
    const { container } = render(<Speech files={paths} sources={paths} words={vocabulary}>
      <Question number={1} heard={martaAsk} options={[meeting.lines[1].line, meeting.lines[3].line]} answer={1} reply={oleh} />
    </Speech>);
    expect(container.querySelector('[data-say]')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Choose reply 2' }));
    expect(screen.getByRole('button', { name: 'Play Як вас зва́ти?' })).toHaveAttribute('data-say', '/audio/a1/lesson-01/marta-ask.mp3');
    expect(screen.getByRole('button', { name: 'вас' })).toHaveAttribute('data-say', '/audio/a1/lesson-01/vas-natural.mp3');
  });

  test('a repeated letter can only be used as often as it was supplied, and the set waits for both attempts', () => {
    const { container } = render(<Speech files={paths} words={vocabulary}>
      <SetWithKey count={2} model={<Line clip={lines.matched} />}>
        <BuildWord number={1} prompt="Mom" tiles="амма" answer={words.mom} />
        <Question number={2} options={[lines.momHere, lines.dadHere]} answer={1} />
      </SetWithKey>
    </Speech>);
    const slots = screen.getAllByRole('group');
    const tiles = within(slots[0]).getAllByRole('button', { name: /^[ам]$/u });
    expect(container.querySelector('.listen')).toBeNull();
    fireEvent.click(tiles[0]);
    expect(tiles[0]).toBeDisabled();
    expect(tiles[3]).toBeEnabled();
    for (const tile of tiles.slice(1)) fireEvent.click(tile);
    expect(slots[0]).toHaveTextContent('Try again');
    fireEvent.click(screen.getByText('Reset'));
    for (const index of [1, 0, 2, 3]) fireEvent.click(tiles[index]);
    expect(slots[0]).toHaveTextContent('Correct');
    expect(screen.queryByText(lines.matched.en)).toBeNull();
    fireEvent.click(within(slots[1]).getByText(lines.dadHere.uk));
    expect(screen.getByText(lines.matched.en)).toBeVisible();
  });

  test('building a word from letters keeps the punctuation of the spoken answer out of the tiles', () => {
    const { container } = render(<Speech files={paths} words={vocabulary}>
      <BuildWord number={1} prompt="Yes" tiles="кта" answer={{ ...words.yes, uk: 'Так!' }} />
    </Speech>);
    const tiles = screen.getAllByRole('button', { name: /^[так]$/u });
    for (const index of [1, 2, 0]) fireEvent.click(tiles[index]);
    expect(container.querySelector('.feedback')).toHaveTextContent('Correct');
    fireEvent.click(screen.getByRole('button', { name: 'Так!' }));
    expect(takes[0].url).toBe(paths.tak);
  });

  test('a timed reading highlights only its current part and conceals the handwritten prompt', () => {
    const { container } = render(<Speech files={paths} words={vocabulary}>
      <Timed clip={lines.parents} parts={[
        { start: 0, content: <Joined quiz text={words.mom.uk} /> },
        { start: 1, content: <Joined quiz text={words.dad.uk} /> },
      ]} />
    </Speech>);
    expect(container.innerHTML).not.toMatch(/ма́ма|та́то/iu);
    fireEvent.click(screen.getByRole('button'));
    const parts = screen.getAllByRole('img');
    expect(container.querySelector('[aria-current=true]')).toContainElement(parts[0]);
    act(() => { takes[0].currentTime = 1.01; takes[0].ontimeupdate?.(); });
    expect(container.querySelector('[aria-current=true]')).toContainElement(parts[1]);
    act(() => takes[0].onended?.());
    expect(container.querySelector('[aria-current=true]')).toBeNull();
    expect(takes.map(take => take.url)).toEqual([paths[lines.parents.id]]);
  });

  test('the syllable practice lights each clip in order and leaves a new recording in control during a gap', () => {
    vi.useFakeTimers();
    try {
      const { container } = render(<Speech files={paths} words={vocabulary}>
        <Turn exchange={reading(lines.blendMom)} />
        <Line clip={words.dad} />
      </Speech>);
      const start = screen.getByRole('button', { name: 'Play ма　ма　ма́ма' });
      fireEvent.click(start);
      const pieces = container.querySelectorAll('.turn .phrase button');
      const playedParts: string[] = [];
      for (const piece of pieces) {
        expect(piece, "part " + playedParts.length).toHaveAttribute('aria-current', 'true');
        playedParts.push(takes.at(-1)!.url);
        act(() => takes.at(-1)!.onended?.());
        expect(container.querySelector('[aria-current=true]')).toBeNull();
        act(() => vi.runOnlyPendingTimers());
      }
      expect(playedParts).toEqual([paths.ma, paths.ma, paths.mama]);
      fireEvent.click(start);
      act(() => takes.at(-1)!.onended?.());
      fireEvent.click(screen.getByRole('button', { name: words.dad.uk }));
      act(() => vi.runOnlyPendingTimers());
      expect(takes.at(-1)!.url).toBe(paths.tato);
      expect(container.querySelector('[aria-current=true]')).toBeNull();
    } finally {
      vi.useRealTimers();
    }
  });

  test('only narrator labels disappear while assistive text, playback, meanings and other roles remain', () => {
    const { speaker, line } = reading(words.mom);
    for (const uk of ['Ди́ктор', '🎙️ ДИКТОР:', 'диктор:', '🔊']) {
      const row = render(<Speech files={paths} words={vocabulary}>
        <Turn exchange={{ speaker: { ...speaker, label: { ...speaker.label, uk } }, line }} first />
      </Speech>);
      expect(row.container.textContent).not.toContain(uk);
      expect(screen.getByText('Narrator')).toHaveClass('visually-hidden');
      expect(screen.getByText(line.en)).toBeVisible();
      fireEvent.click(screen.getByRole('button', { name: 'Play ма́ма' }));
      expect(takes.at(-1)!.url).toBe(paths.mama);
      row.unmount();
    }
    render(<Speech files={paths} words={vocabulary}><Turn exchange={mates.lines[0]} first /></Speech>);
    fireEvent.click(screen.getByRole('button', { name: /Друг/ }));
    expect(takes.at(-1)!.url).toBe(paths.druh);
    expect(screen.getByText(/friend/)).toBeVisible();
  });

  test('a configured vowel video loads only its requested interval on demand and stops for word playback', () => {
    const letter = letters.find(item => item.upper === 'А')!;
    const { container } = render(<Speech files={paths} words={vocabulary}>
      <Card letter={{ ...letter, segment: { start: 12, end: 15 } }} />
    </Speech>);
    expect(container.querySelector('iframe')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Play the vowel' }));
    const frame = container.querySelector('iframe')!;
    const url = new URL(frame.src);
    expect(url.pathname).toBe('/embed/' + letter.video);
    expect(url.searchParams.get('start')).toBe('12');
    expect(url.searchParams.get('end')).toBe('15');
    fireEvent.click(screen.getByRole('button', { name: letter.word.uk }));
    expect(container.querySelector('iframe')).toBeNull();
    expect(takes.at(-1)!.url).toBe(paths.mama);
  });

  test.each([
    ['А', words.a, lines.aYes, 'anna-a'],
    ['О', words.o, lines.oDad, 'anna-o'],
    ['У', words.u, lines.uHere, 'anna-u'],
  ] as const)('the %s card, hidden question and drill all play the same isolated vowel by Anna Ohoiko', (upper, vowel, drill, file) => {
    render(<Speech files={paths} words={vocabulary}>
      <Card letter={letters.find(letter => letter.upper === upper)!} />
      <Question number={1} heard={reading(vowel)} options={['а', 'о', 'у']} answer={'аоу'.indexOf(vowel.uk)} />
      <Turn exchange={reading(drill)} />
    </Speech>);
    fireEvent.click(screen.getByRole('button', { name: 'Play ' + vowel.uk }));
    fireEvent.click(screen.getByRole('button', { name: 'Narrator. Play the prompt' }));
    fireEvent.click(screen.getByRole('button', { name: 'Play ' + drill.uk }));
    expect(takes.map(take => take.url)).toEqual(Array(3).fill('/audio/a1/lesson-01/' + file + '.mp3'));
  });

  test('the optional soft-sign card plays a word containing the softened consonant and the handwritten prompt hides its spelling', () => {
    const { container } = render(<Speech files={paths} words={vocabulary}>
      <Alphabet letters={letters} /><Joined text={words.mom.uk} quiz />
    </Speech>);
    expect(container.innerHTML).not.toContain(words.mom.uk);
    fireEvent.click(screen.getByText('Ь ь'));
    fireEvent.click(screen.getByRole('button', { name: 'день' }));
    expect(takes.map(take => take.url)).toEqual([paths.den]);
    expect(screen.getByText('day')).toBeVisible();
    expect(screen.getByRole('link')).toHaveAttribute('href', 'https://www.youtube.com/watch?v=cJlal8XKBxo');
  });
});
