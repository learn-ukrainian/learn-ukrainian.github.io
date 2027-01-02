import { readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import Anagram from '@site/src/components/Anagram';
import FillIn from '@site/src/components/FillIn';
import GroupSort from '@site/src/components/GroupSort';
import Handwriting from '@site/src/components/Handwriting';
import HandwritingGuide from '@site/src/components/HandwritingGuide';
import LetterGrid from '@site/src/components/LetterGrid';
import { layoutHandwriting } from '@site/src/components/letterStrokes';
import { MarkTheWordsActivity } from '@site/src/components/MarkTheWords';
import MatchUpAloud from '@site/src/components/MatchUpAloud';
import { QuizQuestion } from '@site/src/components/Quiz';
import StressWords from '@site/src/components/StressWords';
import TypeWords from '@site/src/components/TypeWords';
import { alphabet as firstAlphabet, exercises as firstExercises } from '@site/src/data/a1/lessons/lesson-01/lesson';
import * as data from '@site/src/data/a1/lessons/lesson-02/lesson';
import { numberExercises, parseProse, soundsForEveryText, type ProseToken } from '@site/src/trail-post/lesson/lesson';
import { silentTexts, soundsForBlock } from '@site/src/trail-post/lesson/texts';

const play = vi.hoisted(() => vi.fn<(clip: { url: string }) => { ok: boolean; token: number }>(() => ({ ok: true, token: 1 })));
vi.mock('@site/src/lib/audio/clip-playback', async (original) => ({
  ...(await original<object>()),
  getPageClipPlayer: () => ({ play, stop: () => {}, stopToken: () => {}, pause: () => {}, subscribe: () => () => {} }),
}));

const { alphabet, exercises, keyboard, lesson, own, recordings, words } = data;
const plain = (text: string) => text.replace(/\u0301/g, '').toLowerCase();
const strings = (value: unknown): string[] =>
  typeof value === 'string' ? [value] : value && typeof value === 'object' ? Object.values(value).flatMap(strings) : [];
const played = () => play.mock.calls.map(([clip]) => clip.url.split('/').pop());
const file = (url: string) => url.split('/').pop();
const blocks = lesson.parts.flatMap((part) => part.blocks);
const cells = blocks.flatMap((block) => ('table' in block ? block.table.flat() : []));
const prose = [lesson.cover.lead, ...lesson.cover.text, ...blocks.flatMap((block) => ('p' in block ? [block.p] : 'pictures' in block ? block.pictures.flatMap(({ caption }) => caption ?? []) : [])), ...cells];
const buttons = prose.flatMap((text) => parseProse(text, lesson.sounds, soundsForEveryText(lesson))).filter((token): token is Extract<ProseToken, { type: 'sound' }> => token.type === 'sound');

beforeEach(() => { document.documentElement.dataset.chromeLocale = 'en'; play.mockClear(); });
afterEach(cleanup);

describe('A1 lesson 2: words and voices', () => {
  test('defect class: a printed phrase has no whole recording or the page leaves it silent', () => {
    expect(silentTexts(lesson)).toEqual([]);
    const example = buttons.find(({ sound }) => sound.text === 'Ма́ма тут');
    expect(example?.sound.url).toBe('/audio/a1/lesson-02/mum-here-whole.mp3');
  });

  test('defect class: the replay skips a turn or plays another conversation', () => {
    // A picture may stand between two tables of one conversation. Then the replay belongs to the last table.
    let before: string[][] = [];
    const scenes = blocks.flatMap((block) => {
      if ('table' in block && !block.head && block.table[0][1].startsWith('{')) {
        const rows = [...before, ...block.table];
        before = block.conversation ? [] : rows;
        return block.conversation ? [{ whole: block.conversation, lines: rows.map(([, line]) => lesson.sounds[line.slice(1, -1)]) }] : [];
      }
      if ('exercise' in block && block.exercise.kind === 'talk') {
        return [{ whole: block.exercise.conversation, lines: (block.exercise.exchanges ?? []).map(({ audioUrl, text }) => ({ url: audioUrl, text })) }];
      }
      return [];
    });
    expect(before).toEqual([]);
    expect(scenes).toHaveLength(8);
    const used = new Set<string>();
    for (const { whole, lines } of scenes) {
      expect(whole?.text).toBe(lines.map(({ text }) => text).join(' '));
      expect(whole?.url).toMatch(/lesson-02\/conversation-lesson-02-[\w-]+\.mp3$/);
      for (const { url } of [whole!, ...lines]) {
        expect(url).toBeDefined();
        expect(used.has(url!), url).toBe(false);
        used.add(url!);
      }
    }
  });

  test('defect class: a Ukrainian word has no recording', () => {
    const heard = new Set(Object.values(recordings).flatMap(({ uk }) => plain(uk).match(/[\p{Script=Cyrillic}’]+/gu) ?? []));
    // The rows of letters, the tiles and the words with a gap are not words yet.
    const shown = strings({
      ...lesson,
      parts: lesson.parts.map(({ blocks: all }) => all.filter((block) => !('exercise' in block))),
      exercises: {
        ...exercises, find: undefined,
        gaps: exercises.gaps.map(item => ({ ...item, sentence: undefined })),
        build: exercises.build.map(item => ({ ...item, scrambled: undefined })),
      },
    });
    const found = [...new Set(shown.filter((text) => !/^(data:|https?:|\/)/.test(text)).flatMap((text) => plain(text).match(/[\p{Script=Cyrillic}’]{2,}/gu) ?? []))];
    expect(found.length).toBeGreaterThan(20);
    expect(found.filter((word) => !heard.has(word))).toEqual([]);
  });

  test('defect class: a button in a sentence plays another word than it shows', () => {
    expect(buttons.length).toBeGreaterThan(20);
    // The automatic button keeps the capital and the punctuation of the printed example.
    const line = (text: string) => plain(text).replace(/[.!]$/, '');
    for (const { sound } of buttons) expect(line(recordings[file(sound.url)!.replace('.mp3', '') as data.Key].uk), sound.url).toBe(line(sound.text));
  });

  test('defect class: a line of a conversation is said in the voice of another person, or has no English beside it', () => {
    const rows = blocks.flatMap((block) => ('table' in block && !block.head ? block.table : [])).filter(([, said]) => said.startsWith('{'));
    expect(rows.length).toBeGreaterThan(10);
    const cast: Record<string, string> = { Olena: 'Autonoe', Nina: 'Gacrux', Dad: 'Puck', Someone: 'Achernar', You: 'Gacrux' };
    for (const [speaker, said, english] of rows) {
      const recording = recordings[said.slice(1, -1) as data.Key];
      expect(recording.voice, said).toBe(`computer-${cast[speaker]}`);
      if (english !== undefined) expect(english).toContain(recording.en);
    }
  });

  test('the English story repeats the cat conversation with its speakers in order', () => {
    const evening = lesson.parts.find(({ id }) => id === 'main-text')!.blocks;
    const talk = evening.find((block) => 'table' in block && block.conversation);
    if (!talk || !('table' in talk)) throw new Error('The evening has no conversation');

    const quiz = evening.findIndex((block) => 'exercise' in block);
    expect(quiz).toBeGreaterThan(evening.indexOf(talk));
    const translations = evening.slice(quiz + 1).flatMap((block) => 'table' in block ? block.table : []);
    expect(translations).toEqual(talk.table.map(([speaker, , english]) => [speaker, english]));
  });

  test('defect class: two speakers say the two words that an exercise asks to tell apart by ear', () => {
    expect(recordings.ni.voice).toBe(recordings.ne.voice);
    expect(exercises.gaps.map(({ sound }) => sound!.url)).toEqual(expect.arrayContaining(['ni', 'ne'].map((key) => `/audio/a1/lesson-02/${key}.mp3`)));
  });

  test('defect class: the credits name another exercise than the one that plays the city recording', () => {
    const [[, number]] = [...numberExercises(lesson)].filter(([block]) => 'exercise' in block && block.exercise.name === 'Around the city');
    expect(lesson.credits.text.join(' ')).toContain(`The five lines in exercise ${number} are`);
  });

  test('defect class: a recording is missing, never played, or without the credit its licence asks for', () => {
    const files = readdirSync(resolve(__dirname, '../../public/audio/a1/lesson-02')).sort();
    const takes = Object.keys(recordings).filter((key) => key.startsWith('conversation-'));
    expect([...Object.keys(own), ...takes].map((key) => `${key}.mp3`).sort()).toEqual(files);
    const automatic = blocks.flatMap((block) => 'exercise' in block ? soundsForBlock(block, soundsForEveryText(lesson)!) : []);
    const used = new Set([...strings(blocks), ...buttons.map(({ sound }) => sound.url), ...automatic.map(({ url }) => url)]);
    expect(files.filter((name) => !used.has(`/audio/a1/lesson-02/${name}`))).toEqual([]);
    const names = { anna: 'Anna Ohoiko', podorozhi: 'Alla Nedashkivska and Olena Sivachenko', computer: 'computer-made voice' };
    for (const { voice: speaker, source } of Object.values(recordings)) {
      const voice = speaker.split('-')[0] as keyof typeof names;
      const credit = lesson.credits.text.find((text) => text.includes(names[voice]));
      expect(credit, voice).toBeDefined();
      if (voice !== 'anna') {
        expect(credit, source).toContain(`(${encodeURI(source)})`);
        if (voice === 'computer') {
          expect(source).toBe('https://ai.google.dev/gemini-api/docs/speech-generation');
          for (const name of speaker.split(' and ')) expect(credit, speaker).toContain(name.slice('computer-'.length));
        } else {
          expect(credit, source).toContain('licenses/by-nc-nd/4.0/');
        }
      }
    }
  });

  test('defect class: a new word is missing from the word list, or stands there without its stress or its meaning', () => {
    const table = readFileSync(resolve(__dirname, '../../../plans/a1-course/words.tsv'), 'utf8').trim().split('\n').map((row) => row.split('\t'));
    const listed = [...words.use, ...words.recognise];
    const text = listed.map((word) => plain(word.text).replace('!', '').replace('дякую', 'дякувати'));
    const fresh = table.filter(([number]) => number === '2').map(([, word]) => word);
    expect(fresh.length).toBeGreaterThan(8);
    expect(fresh.filter((word) => !text.includes(word))).toEqual([]);
    for (const { text: word, en } of listed) {
      expect(en, word).not.toBe('');
      const vowels = (plain(word).match(/[аеиіоуюя]/g) ?? []).length;
      if (vowels > 1) expect(word).toMatch(/\u0301/);
    }
  });
});

describe('A1 lesson 2: the six letters', () => {
  test('defect class: a card has the word, the sound or the video of another letter', () => {
    expect(alphabet.map(({ lower }) => lower).join('')).toBe('ніесцл');
    for (const { upper, lower, key_word, sound, video, handwriting } of alphabet) {
      expect(plain(key_word)).toContain(lower);
      expect(recordings[file(sound)!.replace('.mp3', '') as data.Key].uk, upper).toBe(key_word);
      expect(video, upper).toBe(firstAlphabet.find((card) => card.upper === upper)!.video);
      expect(handwriting).toMatch(/^data:image\/svg\+xml,/);
    }
    const { container } = render(<LetterGrid letters={alphabet} />);
    expect(container.querySelectorAll('iframe')).toHaveLength(0); // a video loads only after the click
    screen.getAllByRole('button', { name: /^Play the video: the letter/ }).forEach((button) => fireEvent.click(button));
    expect(container.querySelector('iframe')!.getAttribute('src')).toMatch(/^https:\/\/www\.youtube-nocookie\.com\/embed\//);
  });

  test('defect class: a letter is practised before it is taught, or its form is not the one that is taught', () => {
    const practised = exercises.write.lines.filter((line) => line.includes(' ')).map((line) => line[0]);
    expect(exercises.writeGuide.letters.map(({ capital }) => capital)).toEqual(practised);
    const taught = new Set([...exercises.writeGuide.letters, ...firstExercises.writeGuide.letters].map(({ small }) => small));
    const written = [...exercises.writeGuide.words, ...exercises.write.lines].flatMap((line) => [...line.toLowerCase().replace(/ /g, '')]);
    expect(written.filter((letter) => !taught.has(letter))).toEqual([]);
    const part = lesson.parts.find(({ id }) => id === 'by-hand')!.blocks;
    const guide = part.findIndex((block) => 'guide' in block);
    const practice = part[guide + 1];
    expect('exercise' in practice && practice.exercise.kind).toBe('handwriting');
    render(<><HandwritingGuide {...exercises.writeGuide} /><Handwriting guided lines={exercises.write.lines} copy={exercises.write.copy} /></>);
    for (const letter of practised) expect(screen.getByRole('button', { name: `Watch: capital ${letter} in handwriting` })).toBeInTheDocument();
  });

  test('defect class: capital Н loses its loop or small н its level bar halfway up', () => {
    const numbers = (d: string) => d.match(/-?[\d.]+/g)!.map(Number);
    const [stem, bar, last] = layoutHandwriting('н').strokes.map(({ d }) => numbers(d));
    expect(Math.abs(bar[1] - (stem[1] + stem.at(-1)!) / 2)).toBeLessThan(1); // halfway between the middle and the writing line
    expect(last[1]).toBe(stem[1]);
    const [first, second] = layoutHandwriting('Н').strokes;
    expect(first.d).toBe(layoutHandwriting('І').strokes[0].d); // “The first stroke is the same as capital І”
    const points = numbers(second.d);
    const xs = points.filter((_, index) => index % 2 === 0);
    const top = xs.indexOf(Math.max(...xs.slice(0, 5)));
    expect(Math.min(...xs.slice(top))).toBeLessThan(xs[top]); // it sweeps to the right, then turns back over the top
  });

  test('defect class: a joined word of the lesson has a gap between two letters', () => {
    const numbers = (d: string) => d.match(/-?[\d.]+/g)!.map(Number);
    const joins = exercises.writeGuide.letters.map(({ small, next }) => small + next);
    for (const text of [...joins, 'сік', 'кіт', 'це', 'село', 'Ніна', 'кіно', 'літо', 'ціна', 'Олена']) {
      let ends: number[][] = [];
      [...text].forEach((_, index) => {
        const before = layoutHandwriting(text.slice(0, index)).strokes.length;
        const letter = layoutHandwriting(text.slice(0, index + 1)).strokes.slice(before);
        const [startX, startY] = numbers(letter[0].d);
        // Capital О stands alone; every other letter runs into the next one.
        if (index && text[index - 1] !== 'О') expect(Math.min(...ends.map(([x, y]) => Math.hypot(x - startX - letter[0].x, y - startY))), `${text}, letter ${index + 1}`).toBeLessThan(1);
        ends = letter.map(({ d, x }) => [numbers(d).at(-2)! + x, numbers(d).at(-1)!]);
      });
    }
  });

  test('defect class: a number of an arrow is cut by the edge of its drawing or covers another number', () => {
    const { container } = render(<HandwritingGuide {...exercises.writeGuide} />);
    const drawings = [...container.querySelectorAll('svg')].map((svg) => [svg, [...svg.querySelectorAll('text')].filter(({ textContent }) => /^\d$/.test(textContent!))] as const).filter(([, all]) => all.length);
    expect(drawings).toHaveLength(12);
    for (const [svg, all] of drawings) {
      const [left, top, width, height] = svg.getAttribute('viewBox')!.split(' ').map(Number);
      const places = all.map((number) => ['x', 'y'].map((name) => Number(number.getAttribute(name))));
      places.forEach(([x, y], index) => {
        const name = `${svg.getAttribute('aria-label')}, ${index + 1}`;
        expect(Math.min(x - 3 - left, left + width - x - 3, y - 7 - top, top + height - y), name).toBeGreaterThanOrEqual(3);
        for (const [otherX, otherY] of places.slice(0, index)) expect(Math.hypot(x - otherX, y - otherY), name).toBeGreaterThan(8);
      });
    }
  });

  test('defect class: a mistake in a capital is set beside the small letter, or ✗ and ✓ touch the ink, are cut off or stand nearer to the other form', () => {
    const { container } = render(<HandwritingGuide {...exercises.writeGuide} />);
    const paths = (group: Element) => [...group.querySelectorAll('path')].map((path) => path.getAttribute('d')!);
    const highest = (d: string) => Math.min(...[...d.matchAll(/([MCV])([^A-Za-z]*)/g)].flatMap(([, command, values]) => values.trim().split(/ +/).map(Number).filter((_, index) => command === 'V' || index % 2)));
    const capital = screen.getByRole('img', { name: 'І: a usual mistake, then the right form' });
    const [dotted, right] = capital.querySelectorAll('g > g');
    expect(paths(right)).toEqual(layoutHandwriting('І').strokes.map(({ d }) => d)); // capital І, without a dot
    expect(paths(dotted)).toHaveLength(2); // the same capital with its wrong dot
    const drawings = [...container.querySelectorAll('svg[aria-label$="a usual mistake, then the right form"]')];
    expect(drawings).toHaveLength(6);
    for (const svg of drawings) {
      const name = svg.getAttribute('aria-label')!;
      const top = Number(svg.getAttribute('viewBox')!.split(' ')[1]);
      const ink = Math.min(...paths(svg.querySelector('g')!).map(highest)) - 1.5; // half the width of the pen
      const marks = [...svg.querySelectorAll('text')].map((mark) => Number(mark.getAttribute('y')));
      expect(marks, name).toHaveLength(2);
      for (const y of marks) {
        expect(ink - y, name).toBeGreaterThanOrEqual(3);
        expect(y - 11 - top, name).toBeGreaterThanOrEqual(3);
      }
    }
    // The wrong dot, after the slant of 25 degrees, belongs to ✗.
    const [, dotX, dotY] = /^M([\d.]+) (-?[\d.]+)/.exec(paths(dotted)[1])!.map(Number);
    const at = 30 + dotX - dotY * Math.tan((25 * Math.PI) / 180);
    const [no, yes] = [...capital.querySelectorAll('text')].map((mark) => Math.abs(Number(mark.getAttribute('x')) - at));
    expect(no * 2).toBeLessThan(yes);
  });
});

test('defect class: the loop of ц is so long that the right form looks like the mistake, у', () => {
  const below = (letter: string) => Math.max(...layoutHandwriting(letter).strokes.flatMap(({ d }) =>
    [...d.matchAll(/([MCV])([^A-Za-z]*)/g)].flatMap(([, command, values]) => values.trim().split(/ +/).map(Number).filter((_, index) => command === 'V' || index % 2)))) - 60;
  const smallLetter = 24; // from the writing line, 60, up to the middle line, 36
  expect(below('ц') / smallLetter).toBeCloseTo(1 / 2, 1);
  expect(below('Ц') / smallLetter).toBeCloseTo(2 / 3, 1);
  expect(below('у')).toBeGreaterThan(2 * below('ц'));
});

const quizzes = Object.entries({ read: exercises.read, pictures: exercises.pictures, niOrNe: exercises.niOrNe, evening: exercises.evening, city: exercises.city, situations: exercises.situations, check: exercises.check })
  .flatMap(([name, items]) => items.map((item, index) => [`${name} ${index + 1}`, item] as const));

describe('A1 lesson 2: every exercise can be solved, explains a mistake and plays the answer', () => {
  test('defect class: an exercise is lost or out of its order', () => {
    expect([...numberExercises(lesson).keys()].map((block) => 'exercise' in block && block.exercise.kind)).toEqual([
      'match', 'find', 'quiz', 'anagram', 'stress', 'sort', 'fill-in', 'quiz', 'quiz', 'quiz', 'quiz', 'quiz', 'talk', 'handwriting', 'type', 'quiz',
    ]);
  });

  test.each(quizzes)('defect class: wrong key, no reason or no sound, %s', (_name, item) => {
    const correctIndex = item.options.findIndex((option) => option.correct);
    expect(item.options.filter((option) => option.correct)).toHaveLength(1);
    item.options.forEach((option, index) => {
      const { container, unmount } = render(
        <QuizQuestion question={item.question} options={item.options.map(({ text }) => text)} correctIndex={correctIndex} optionWhy={item.optionWhy}
          image={item.image} host={item.host} optionMedia={item.option_media} sounds={item.sounds} />,
      );
      const bank = within(container.querySelector('[data-activity="quiz-options"]') as HTMLElement);
      play.mockClear();
      fireEvent.click(bank.getAllByRole('button').find((button) => button.textContent === option.text)!);
      const feedback = container.querySelector('[data-activity="quiz-feedback"]')!;
      expect(feedback).toHaveAttribute('data-correct', String(option.correct));
      expect(feedback.querySelector('[data-activity="quiz-option-why"]')).toHaveTextContent(item.optionWhy[index]);
      expect(played()).toEqual([file(item.sounds[0].url)]);
      unmount();
    });
  });

  test('defect class: an answer with a letter that is not taught yet cannot be heard before the choice', () => {
    const taught = new Set([...exercises.writeGuide.letters, ...firstExercises.writeGuide.letters].map(({ small }) => small));
    const byEar = quizzes.filter(([, { options }]) => options.some(({ text }) => [...plain(text).matchAll(/\p{Script=Cyrillic}/gu)].some(([letter]) => !taught.has(letter))));
    expect(byEar.length).toBeGreaterThan(0);
    const line = (text: string) => plain(text).replace(/[.!]$/, ''); // «Ні.» plays «ні»
    for (const [name, { question, options, option_media }] of byEar) {
      const { unmount } = render(<QuizQuestion question={question} options={options.map(({ text }) => text)} correctIndex={0} optionMedia={option_media} />);
      options.forEach(({ text }, index) => {
        const media = option_media?.[index];
        const said = media ? recordings[file(media.src)!.replace('.mp3', '') as data.Key].uk : 'no recording';
        expect(line(said), `${name}: ${text}`).toBe(line(text));
      });
      expect(screen.getAllByRole('button').length, name).toBeGreaterThanOrEqual(2 * options.length); // a player and a choice each
      unmount();
    }
  });

  test('a picture or negative answer plays only one word or a different sentence', () => {
    for (const q of [...exercises.pictures, exercises.check[2]]) {
      expect(q.sounds[0].text).toBe(q.options.find(o => o.correct)!.text);
    }
    for (const q of exercises.niOrNe) {
      const answer = q.options.find(o => o.correct)!.text;
      expect(q.sounds[0].text).toBe(q.question.split('**')[1].replace('…', answer));
    }
  });

  test('the short juice example plays three turns from the practice dialogue in order and keeps each voice', () => {
    const story = lesson.parts.find(({ id }) => id === 'thank-you')!.blocks.flatMap((block) => ('p' in block ? [block.p] : []))[0];
    const read = [...story.matchAll(/\{([\w-]+)\}/g)].map(([, key]) => key);
    const practice = exercises.talk.map(({ audioUrl }) => file(audioUrl)!.replace('.mp3', ''));
    expect(read).toHaveLength(3);
    expect(practice.filter((key) => read.includes(key))).toEqual(read);
    for (const { speaker, text, audioUrl } of exercises.talk) {
      const { voice, uk } = recordings[file(audioUrl)!.replace('.mp3', '') as data.Key];
      expect(voice, text).toBe(speaker === 'Olena' ? 'computer-Autonoe' : 'computer-Gacrux');
      expect(uk).toBe(text);
    }
    expect(exercises.talk.filter(({ speaker }) => speaker === 'You')).toHaveLength(3); // “your three lines”
  });

  test('every juice dialogue clip has its own player before the whole take', () => {
    const thankYou = lesson.parts.find(({ id }) => id === 'thank-you')!.blocks;
    const practice = thankYou.findIndex((block) => 'exercise' in block && block.exercise.kind === 'talk');
    expect(practice).toBeGreaterThan(0);
    const preceding = new Set(thankYou.slice(0, practice).flatMap((block) => {
      if ('row' in block) return block.row.map(({ url }) => url);
      if ('p' in block) return parseProse(block.p, lesson.sounds).flatMap((token) => token.type === 'sound' ? [token.sound.url] : []);
      return [];
    }));
    for (const { audioUrl, text } of exercises.talk) expect(preceding.has(audioUrl), text).toBe(true);
  });

  test('defect class: a beginner meets a third meaning of будь ласка', () => {
    expect(strings({ lesson, exercises, words, own }).filter((text) => /\bhere you (are|go)\b/i.test(text))).toEqual([]);
  });

  test('defect class: a key says another word than the recording, or a hard consonant is sorted as soft', () => {
    for (const item of exercises.read) expect(item.host!.url).toBe(item.sounds[0].url);
    for (const { options, sounds } of exercises.read) expect(options.find(({ correct }) => correct)!.text).toBe(sounds[0].text);
    for (const { sentence, answer, sound, explanation } of exercises.gaps) {
      expect(plain(sound!.text)).toBe(plain(sentence).replace('___', answer));
      expect(explanation).toContain(answer === 'і' ? 'soft' : 'hard');
    }
    for (const [group, entries] of Object.entries(exercises.sort.groups)) {
      for (const { text, why } of entries) {
        const next = /[бвгґджзйклмнпрстфхцчшщ](.)/.exec(plain(text))![1];
        expect(next, text).toBe(group === 'Soft' ? 'і' : 'е');
        expect(why, text).toContain(group.toLowerCase());
      }
    }
  });

  test('defect class: a place whose letters are not taught yet is written in the answer of the city exercise', () => {
    for (const { sounds, host } of exercises.city) {
      expect(host!.url).toBe('/audio/a1/lesson-02/podorozhi.mp3');
      expect(plain(sounds[0].text)).not.toMatch(/[рбпвд]/);
    }
  });

  test.each(exercises.find)('defect class: a row does not have the three promised letters, $instruction', ({ text, correctWords, sound }) => {
    render(<MarkTheWordsActivity text={text} correctWords={correctWords} sound={sound} unit="letters" />);
    const right = screen.getAllByRole('button').filter((mark) => mark.getAttribute('aria-pressed') !== null && correctWords.includes(mark.textContent!));
    expect(right.length).toBe(text.split(' ').filter((letter) => correctWords.includes(letter)).length);
    expect(right).toHaveLength(3);
    right.forEach((mark) => fireEvent.click(mark));
    fireEvent.click(screen.getByRole('button', { name: 'Check Answer' }));
    expect(played()).toEqual([file(sound.url)]);
  });

  test('defect class: a word stays silent when it is matched, sorted, built, stressed or completed', () => {
    const { container, unmount } = render(<><MatchUpAloud {...exercises.known} /><GroupSort englishOnly {...exercises.sort} /></>);
    fireEvent.click(container.querySelector('[data-activity="match-left-tile"]')!);
    fireEvent.click(within(container).getAllByRole('button').find((button) => button.textContent === 'ціна́')!);
    expect(played()).toHaveLength(2);
    expect(played()).toContain('tsina.mp3');
    expect(Object.keys(exercises.known.sounds)).toEqual(exercises.known.pairs.map(({ left }) => left));
    expect(Object.keys(exercises.sort.sounds).sort()).toEqual(Object.values(exercises.sort.groups).flat().map(({ text }) => text).sort());
    unmount();
    for (const item of exercises.build) {
      expect(item.scrambled.split(' ').sort()).toEqual([...plain(item.answer)].sort());
      const view = render(<Anagram items={[item]} isUkrainian={false} />);
      for (const letter of plain(item.answer)) fireEvent.click(screen.getAllByRole('button').find((tile) => tile.textContent === letter && !tile.closest('[data-activity="answer-zone"]'))!);
      play.mockClear();
      fireEvent.click(screen.getByRole('button', { name: 'Check Answer' }));
      expect(view.container).toHaveTextContent(/Correct|Well done/);
      expect(played()).toEqual([file(item.sound.url)]);
      view.unmount();
    }
    for (const sound of exercises.strong) {
      const view = render(<StressWords sounds={[sound]} />);
      expect(view.container).not.toHaveTextContent(sound.text);
      fireEvent.click(view.container.querySelector(`button[data-position="${[...sound.text].indexOf('\u0301') - 1}"]`)!);
      expect(view.container.querySelector('[data-activity="stress-feedback"]')).toHaveAttribute('data-correct', 'true');
      view.unmount();
    }
    for (const item of exercises.gaps) {
      const view = render(<FillIn englishOnly items={[item]} />);
      play.mockClear();
      fireEvent.click(screen.getByRole('button', { name: item.answer }));
      expect(played()).toEqual([file(item.sound!.url)]);
      view.unmount();
    }
  });

  test('defect class: the page keyboard cannot type an answer', () => {
    render(<TypeWords items={exercises.type} rows={keyboard} />);
    exercises.type.forEach((item, index) => {
      expect(item.answers).toEqual([plain(item.sound!.text)]);
      for (const char of item.answers[0]) fireEvent.click(screen.getByRole('button', { name: char }));
      fireEvent.click(screen.getByRole('button', { name: 'Check' }));
      expect(screen.getByRole('status')).toHaveTextContent('Right!');
      if (index < exercises.type.length - 1) fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    });
  });
});

test('defect class: a picture gives the answer away before the learner has met the line that says it', () => {
  const place = (part: (block: (typeof blocks)[number]) => boolean) => blocks.findIndex(part);
  const shows = (what: RegExp) => place((block) => 'pictures' in block && block.pictures.some(({ alt }) => what.test(alt)));
  const says = (key: data.Key) => place((block) => 'table' in block && block.table.some(([, line]) => line === `{${key}}`));
  for (const [key, picture] of [
    ['poppy-olena-village', /windmill/], ['poppy-olena-poppy', /red poppy/], ['back-door-olena-dad', /brushing a boot/], ['cat-olena-window', /asleep/],
  ] as const) {
    expect(says(key), key).toBeGreaterThan(-1);
    expect(shows(picture), key).toBeGreaterThan(says(key));
  }
});
