import { readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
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
import Trial, { Counter, Guess, Juice, LastPicture, PictureMatch, Sounds } from '@site/src/data/a1/lessons/lesson-02/Trial';
import list from '@site/src/data/a1/lessons/lesson-02/words-2.json';
import { paths, vocabulary } from '@site/src/data/a1/lessons/lesson-02/sounds';
import { Speech } from '@site/src/trail-post/lesson/Speech';
import { numberExercises, parseProse, type ProseToken } from '@site/src/trail-post/lesson/lesson';

const play = vi.hoisted(() => vi.fn((_clip: { url: string }) => ({ ok: true, token: 1 })));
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
const prose = [lesson.cover.lead, ...lesson.cover.text, ...blocks.flatMap((block) => ('p' in block ? [block.p] : [])), ...cells];
const buttons = prose.flatMap((text) => parseProse(text, lesson.sounds)).filter((token): token is Extract<ProseToken, { type: 'sound' }> => token.type === 'sound');

beforeEach(() => { document.documentElement.dataset.chromeLocale = 'en'; play.mockClear(); });
afterEach(cleanup);

describe('A1 lesson 2: words and voices', () => {
  test('defect class: a Ukrainian word has no recording', () => {
    const heard = new Set(Object.values(recordings).flatMap(({ uk }) => plain(uk).match(/[\p{Script=Cyrillic}’]+/gu) ?? []));
    // The rows of letters, the tiles and the words with a gap are not words yet.
    const { find: _rows, gaps, build, ...rest } = exercises;
    const shown = [...strings({ ...lesson, parts: lesson.parts.map(({ blocks: all }) => all.filter((block) => !('exercise' in block))) }), ...strings(rest),
      ...gaps.flatMap(({ sentence: _gap, ...item }) => strings(item)), ...build.flatMap(({ scrambled: _tiles, ...item }) => strings(item))];
    const found = [...new Set(shown.filter((text) => !/^(data:|https?:|\/)/.test(text)).flatMap((text) => plain(text).match(/[\p{Script=Cyrillic}’]{2,}/gu) ?? []))];
    expect(found.length).toBeGreaterThan(20);
    expect(found.filter((word) => !heard.has(word))).toEqual([]);
  });

  test('defect class: a button in a sentence plays another word than it shows', () => {
    expect(buttons.length).toBeGreaterThan(20);
    for (const { sound } of buttons) expect(recordings[file(sound.url)!.replace('.mp3', '') as data.Key].uk, sound.url).toBe(sound.text);
  });

  test('defect class: a line of a conversation is said in the voice of another person, or has no English beside it', () => {
    const rows = blocks.flatMap((block) => ('table' in block && !block.head ? block.table : [])).filter(([, said]) => said.startsWith('{'));
    expect(rows.length).toBeGreaterThan(10);
    for (const [speaker, said, english] of rows) {
      const recording = recordings[said.slice(1, -1) as data.Key];
      expect(recording.voice, said).toBe(`computer-${speaker.toLowerCase()}`);
      if (english !== undefined) expect(english).toBe(recording.en);
    }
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
    expect(Object.keys(own).map((key) => `${key}.mp3`).sort()).toEqual(files);
    const used = new Set([...strings(blocks), ...buttons.map(({ sound }) => sound.url)]);
    expect(files.filter((name) => !used.has(`/audio/a1/lesson-02/${name}`))).toEqual([]);
    const names = { anna: 'Anna Ohoiko', halia: 'Halia Raptova', zhenia: 'Zhenia Muzyka', podorozhi: 'Alla Nedashkivska and Olena Sivachenko', computer: 'computer-made voice' };
    const licences = { halia: 'licenses/by/3.0/us/', zhenia: 'licenses/by/3.0/us/', podorozhi: 'licenses/by-nc-nd/4.0/', computer: 'publicdomain/zero/1.0/' };
    for (const { voice: speaker, source } of Object.values(recordings)) {
      const voice = speaker.split('-')[0] as keyof typeof names;
      const credit = lesson.credits.text.find((text) => text.includes(names[voice]));
      expect(credit, voice).toBeDefined();
      if (voice !== 'anna') {
        expect(credit, source).toContain(`(${encodeURI(source)})`);
        expect(credit, source).toContain(licences[voice]);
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
          optionMedia={item.option_media} image={item.image} host={item.host} sounds={item.sounds} />,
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

test('defect class: at night the picture on the wall loses the red flowers the text speaks of', () => {
  const [wall] = blocks.flatMap((block) => ('scene' in block && 'night' in block.scene ? [block.scene] : []));
  expect(wall.day.alt).toContain('poppies');
  expect(wall.night.alt).toContain('poppies');
  expect(wall.night.src).toBe(wall.day.src);
});

describe('Spoken lesson 2', () => {
  afterEach(() => vi.unstubAllGlobals());

  test('the review plays each word in its intended context and preserves human recordings outside dialogue', () => {
    const { container } = render(<Trial files={paths} sources={paths} />);
    const review = container.querySelector<HTMLElement>('#words')!;
    expect(review).not.toBeNull();
    const entries = within(review).getAllByRole('button');
    const items = list.groups.flatMap(group => group.items);
    expect(entries).toHaveLength(items.length);
    items.forEach((item, index) => {
      expect(entries[index]).toHaveTextContent(item.uk);
      expect(entries[index]).toHaveTextContent(item.en);
      expect(entries[index]).toHaveAttribute('data-say');
      if (item.picture) expect(entries[index].querySelector('svg')).not.toBeNull();
    });
    const filesFor = (uk: string) => entries.filter((_, i) => items[i].uk === uk).map(button => button.getAttribute('data-say'));
    expect(filesFor('тут')).toEqual(['/audio/a1/lesson-01/mama-tut.mp3']);
    expect(filesFor('там')).toEqual(['/audio/a1/lesson-01/tato-tam.mp3']);
    expect(filesFor('Дя́кую!')).toEqual(['/audio/a1/lesson-02/diakuiu.mp3']);
    expect(new Set(filesFor('Будь ла́ска!'))).toEqual(new Set(['/audio/a1/lesson-02/you-are-welcome.mp3']));
    expect(container.querySelector('#thanks .dialogue .face')).toHaveAttribute('data-say', '/audio/a1/lesson-02/thanks-1.mp3');
  });

  test('covering the memory words leaves their instructions, writing pad and model available', () => {
    const { container } = render(<Trial files={paths} />);
    const part = within(container.querySelector<HTMLElement>('#cat')!);
    const hide = part.getByRole('button', { name: 'Hide words' });
    const target = document.getElementById(hide.getAttribute('aria-controls')!)!;
    expect(target).toHaveTextContent('кіт');
    fireEvent.click(hide);
    expect(target).not.toBeVisible();
    expect(part.getByText(/Cover the words/)).toBeVisible();
    fireEvent.click(part.getByRole('button', { name: /Write$/ }));
    fireEvent.click(part.getByRole('button', { name: 'Show a sample answer' }));
    expect(part.getByRole('img', { name: 'Joins in кіт' })).toBeVisible();
    fireEvent.click(part.getByRole('button', { name: 'Show words' }));
    expect(target).toBeVisible();
  });

  test('the café prompts keep both transcripts hidden and pass the next turn to the correct side of the counter', () => {
    const takes: { url: string; onended?: () => void }[] = [];
    vi.stubGlobal('Audio', class {
      constructor(public url: string) { takes.push(this); }
      play = async () => {};
      pause = vi.fn();
      removeAttribute = vi.fn();
      load = vi.fn();
    });
    for (const customer of [true, false]) {
      const { container, unmount } = render(<Speech files={paths} sources={paths} words={vocabulary}>
        <Counter customer={customer} />
      </Speech>);
      const prompts = screen.getAllByRole('button', { name: 'Play the prompt' });
      const pauses = () => [...container.querySelectorAll('[data-ready]')].map(node => node.getAttribute('data-ready'));
      expect(pauses()).toEqual([String(customer), 'false']);
      for (const [i, prompt] of prompts.entries()) {
        fireEvent.click(prompt);
        const turn = takes.at(-1)!;
        const id = (customer ? 'customer-' : 'serve-') + (2 * i + (customer ? 2 : 1));
        expect(turn.url).toBe(`/audio/a1/lesson-02/${id}.mp3`);
        expect(prompt).not.toHaveAttribute('data-say');
        expect(container.innerHTML).not.toMatch(/сік|Дя́кую|ла́ска|this (?:is )?juice|Thank you/iu);
        act(() => turn.onended?.());
        expect(pauses()).toEqual(customer ? ['false', String(i === 0)] : [String(i === 0), String(i === 1)]);
      }
      fireEvent.click(screen.getByRole('button', { name: 'Show a sample answer' }));
      expect(container).toHaveTextContent('Це сік?');
      expect(container).toHaveTextContent('You’re welcome!');
      fireEvent.click(screen.getByRole('button', { name: /Play the conversation/ }));
      expect(takes.at(-1)?.url).toMatch(customer ? /-customer\.mp3$/ : /-serve\.mp3$/);
      unmount();
    }
  });

  test('the listening quiz plays the hidden word and keeps its meaning hidden through the first miss', () => {
    const heard: { url: string; onended?: () => void }[] = [];
    vi.stubGlobal('Audio', class {
      constructor(public url: string) { heard.push(this); }
      play = async () => {};
      pause = vi.fn();
      removeAttribute = vi.fn();
      load = vi.fn();
    });
    render(<Speech files={paths} sources={paths} words={vocabulary}><Juice /></Speech>);
    const prompts = screen.getAllByRole('button', { name: 'Narrator. Play the prompt' });
    const answers = [1, 1, 1, 1];
    const meanings = ['no', 'juice', 'not', 'cat'];
    expect(prompts).toHaveLength(answers.length);
    prompts.forEach((prompt, i) => {
      const exercise = prompt.closest('fieldset')!;
      fireEvent.click(prompt);
      act(() => heard.at(-1)?.onended?.());
      expect(exercise.querySelector('[data-say], [role=status], small')).toBeNull();
      const choices = within(exercise).getAllByRole('button').filter(button => button !== prompt);
      fireEvent.click(choices[1 - answers[i]]);
      const feedback = within(exercise).getByRole('status');
      expect(feedback).toHaveTextContent('Try again');
      expect(within(exercise).queryAllByText(meanings[i])).toHaveLength(0);
      fireEvent.click(choices[answers[i]]);
      expect(within(exercise).getByRole('status')).toHaveTextContent('Correct');
      expect(within(exercise).getAllByText(meanings[i])[0]).toBeVisible();
    });
    expect(heard.map(take => file(take.url))).toEqual(['ni.mp3', 'sik.mp3', 'ne.mp3', 'kit.mp3']);
  });

  test('each picture correction accepts a retry and the dialogue waits for all three pairs', () => {
    render(<Speech files={paths} words={vocabulary}><PictureMatch /></Speech>);
    const pairs = screen.getAllByRole('group');
    const model = () => screen.queryByRole('button', { name: /Play the conversation/ });
    expect(pairs).toHaveLength(3);
    for (const [i, answer] of [0, 1, 0].entries()) {
      const pair = within(pairs[i]);
      const choices = pair.getAllByRole('button');
      const correct = choices[answer].textContent!;
      expect(model()).toBeNull();
      expect(pair.queryByRole('status')).toBeNull();
      fireEvent.click(choices[1 - answer]);
      expect(pair.getByRole('status')).toHaveTextContent('Try again');
      expect(pair.getByRole('status')).not.toHaveTextContent(correct);
      fireEvent.click(choices[answer]);
      expect(pair.getByRole('status')).toHaveTextContent('Correct');
      expect(pair.getByRole('status')).toHaveTextContent(correct);
      fireEvent.click(choices[1 - answer]);
      expect(pair.getByRole('status')).toHaveTextContent('Correct');
    }
    expect(model()).toBeEnabled();
    expect(screen.getAllByRole('status').filter(node => node.textContent?.includes('Correct'))).toHaveLength(3);
  });

  test('the cat behind the glass stays hidden until the third question ends, including when a prompt is interrupted', () => {
    const takes: { onended?: () => void }[] = [];
    vi.stubGlobal('Audio', class {
      constructor() { takes.push(this); }
      onended?: () => void;
      play = async () => {};
      pause = vi.fn();
      removeAttribute = vi.fn();
      load = vi.fn();
    });
    const { container } = render(<Speech files={paths} words={vocabulary}><Guess /></Speech>);
    const prompts = screen.getAllByRole('button', { name: 'Play the prompt' });
    const cat = () => screen.queryByRole('img', { name: /cat/i });
    fireEvent.click(prompts[2]);
    fireEvent.click(prompts[0]);
    act(() => takes[0].onended?.());
    expect(cat()).toBeNull();
    act(() => takes[1].onended?.());
    fireEvent.click(prompts[2]);
    expect(cat()).toBeNull();
    act(() => takes[2].onended?.());
    expect(cat()).toBeVisible();
    expect(container.querySelectorAll('[data-ready=true]')).toHaveLength(1);
    expect(container.querySelectorAll('[data-ready]')[2]).toHaveAttribute('data-ready', 'true');
  });

  test('only an attempt at the last consonant pair can reveal its pictures, spelling and meanings', () => {
    const { container } = render(<Speech files={paths} words={vocabulary}><Sounds /></Speech>);
    const pairs = screen.getAllByRole('group');
    const choose = (index: number) => fireEvent.click(within(pairs[index]).getByRole('button', { name: '②' }));
    for (const index of [0, 1, 2]) choose(index);
    expect(container.innerHTML).not.toMatch(/люк|лук|hatch|bow/iu);
    choose(3);
    expect(within(pairs[3]).getByRole('status')).toHaveTextContent('Try again');
    expect(container.innerHTML).not.toMatch(/люк|лук|hatch|bow/iu);
    choose(3);
    expect(screen.getByRole('img', { name: 'Hatch' })).toBeVisible();
    expect(screen.getByRole('img', { name: 'Bow' })).toBeVisible();
    expect(container).toHaveTextContent('люк');
    expect(container).toHaveTextContent('лук');
  });

  test('the fifth speaking task highlights both subjects and passes the turn to the learner without a fifth question', () => {
    const { container } = render(<Speech files={paths} words={vocabulary}><LastPicture /></Speech>);
    const prompts = screen.getAllByRole('button', { name: 'Play the prompt' });
    expect(prompts).toHaveLength(4);
    expect(screen.getByRole('img', { name: /ears/ })).toBeVisible();
    const final = screen.getByRole('button', { name: /^5\./ });
    fireEvent.click(final);
    expect(final).toHaveAttribute('aria-pressed', 'true');
    const photo = screen.getByRole('img', { name: /peeks out/ });
    expect(photo).toHaveTextContent('а');
    expect(container.querySelectorAll('[data-ready=true]')).toHaveLength(1);
    expect(container.querySelectorAll('[data-ready]')[4]).toHaveAttribute('data-ready', 'true');
  });
});
