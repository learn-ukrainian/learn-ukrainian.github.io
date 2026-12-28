import { readdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import DivideWords from '@site/src/components/DivideWords';
import HandwritingGuide from '@site/src/components/HandwritingGuide';
import { QuizQuestion } from '@site/src/components/Quiz';
import { withRecordings } from '@site/src/components/Spoken';
import TypeWords from '@site/src/components/TypeWords';
import { exercises, keyboard, lesson, own, recordings } from '@site/src/data/a1/lessons/lesson-03/lesson';
import { parseProse, soundsForEveryText } from '@site/src/trail-post/lesson/lesson';
import { soundsForBlock } from '@site/src/trail-post/lesson/texts';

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
const aloud = soundsForEveryText(lesson) || [];
const RecordedQuestion = withRecordings(QuizQuestion);
const audio = '/audio/a1/lesson-03/';

beforeEach(() => { document.documentElement.dataset.chromeLocale = 'en'; play.mockClear(); });
afterEach(cleanup);

describe('A1 lesson 3: recordings', () => {
  test('defect class: a recording is missing, unused, joined from pieces or uncredited', () => {
    const files = readdirSync(resolve(__dirname, '../../public/audio/a1/lesson-03')).sort();
    const used = new Set([
      ...strings(blocks),
      ...prose.flatMap((text) => parseProse(text, lesson.sounds, aloud)).flatMap(strings),
      ...blocks.flatMap((block) => 'exercise' in block || 'guide' in block ? soundsForBlock(block, aloud).map(({ url }) => url) : []),
    ].filter((text) => text.startsWith('/audio/')));
    const local = [...used].filter((url) => url.startsWith(audio)).map((url) => url.slice(audio.length)).sort();
    for (const [key, recording] of Object.entries(own)) {
      expect(recording, key).not.toHaveProperty('parts');
      expect(used, key).toContain(`${audio}${key}.mp3`);
    }
    const names = { anna: 'Anna Ohoiko', halia: 'Halia Raptova', zhenia: 'Zhenia Muzyka', tohaomg: 'Tohaomg', 'computer-Leda': 'Leda', 'computer-Gacrux': 'Gacrux', 'computer-Puck': 'Puck', 'computer-Sulafat': 'Sulafat' };
    for (const { voice } of Object.values(own)) expect(lesson.credits.text.join(' ')).toContain(names[voice]);
    expect(used).toContain('/audio/a1/lesson-01/metro-word.mp3');
    expect(used).toContain('/audio/a1/lesson-02/ne.mp3');
    expect(local).toEqual(files);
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
const dialogueQuestions: Record<string, [take: string, prompt: string, reply: string]> = {
  'replies 1': ['next-ivan', 'next-khto-tse', 'next-tse-ivan'],
  'replies 2': ['next-vira', 'a-de-vira', 'vona-tam'],
  'replies 3': ['next-pavlo', 'tse-pavlo-question', 'ni-tse-ne-pavlo'],
  'replies 4': ['next-de-ivan', 'a-de-ivan', 'vin-tut'],
  'replies 5': ['next-oksana', 'tse-oksana', 'next-a-tse-khto'],
  'situations 5': ['your-name', 'friend-asks-name', 'you-give-name'],
  'check 4': ['where-dmytro', 'check-a-de-dmytro', 'check-vin-tut'],
  'check 5': ['your-name', 'friend-asks-name', 'you-give-name'],
};

describe('A1 lesson 3: every exercise can be solved', () => {
  test('defect class: the learner never asks who or where in the photo, or a speaker changes voice or speaks twice in a row', () => {
    const voices = new Map<string, string>();
    for (const { speaker, text, audioUrl } of exercises.talk) {
      const key = audioUrl.split('/').pop()!.replace(/\.mp3$/, '') as keyof typeof recordings;
      const take = recordings[key];
      expect(take.uk).toBe(text);
      if (voices.has(speaker)) expect(take.voice).toBe(voices.get(speaker));
      voices.set(speaker, take.voice);
    }
    expect(new Set(voices.values()).size).toBe(2);
    exercises.talk.slice(1).forEach(({ speaker }, index) => expect(speaker, `line ${index + 2}`).not.toBe(exercises.talk[index].speaker));
    expect(voices.get('Vira')).toBe('computer-Sulafat');
    expect(voices.get('You')).toBe('computer-Puck');
    const mine = exercises.talk.filter(({ speaker }) => speaker === 'You').map(({ text }) => text);
    expect(mine).toContain(recordings['khto-tse'].uk);
    expect(mine).toContain(recordings['a-de-dmytro'].uk);
  });

  test.each(questions)('defect class: a choice is graded wrong, gives no reason or plays an incomplete answer, %s', (name, item) => {
    const dialogue = dialogueQuestions[name];
    expect(item.options.filter(({ correct }) => correct)).toHaveLength(1);
    item.options.forEach((option, index) => {
      const { container, unmount } = render(
        <RecordedQuestion aloud={aloud} question={item.question} options={item.options.map(({ text }) => text)} correctIndex={item.options.findIndex(({ correct }) => correct)}
          optionWhy={item.optionWhy} optionMedia={item.option_media} host={item.host} sounds={item.sounds} />,
      );
      const prompt = item.question.match(/\*\*([^*]+[?.])\*\*/)?.[1];
      if (dialogue) {
        const [take, promptFile] = dialogue;
        const whole = `${audio}conversation-lesson-03-${take}.mp3`;
        expect(container.querySelector(`[data-say="${whole}"]`)).toBeNull();
        const promptButton = prompt
          ? within(container).getByRole('button', { name: prompt })
          : within(container.querySelector('[data-activity="listening-host"]') as HTMLElement).getByRole('button', { name: /^Play clip:/ });
        play.mockClear();
        fireEvent.click(promptButton);
        expect(played()).toEqual([`${audio}${promptFile}.mp3`]);
      }
      item.option_media?.forEach((media, i) => {
        if (media.kind === 'audio') expect(media.text).toBe(item.options[i].text);
      });
      play.mockClear();
      const bank = within(container.querySelector('[data-activity="quiz-options"]') as HTMLElement);
      fireEvent.click(bank.getAllByRole('button').find((button) => button.textContent === option.text)!);
      const feedback = container.querySelector('[data-activity="quiz-feedback"]')!;
      expect(feedback).toHaveAttribute('data-correct', String(option.correct));
      expect(feedback).toHaveTextContent(item.optionWhy[index]);
      const right = item.options.find(({ correct }) => correct)!.text;
      if (dialogue) {
        const [take, , reply] = dialogue;
        expect(played()).toEqual([`${audio}conversation-lesson-03-${take}.mp3`]);
        const replyButton = feedback.querySelector(`[data-say="${audio}${reply}.mp3"]`);
        expect(replyButton).toHaveTextContent(right);
        play.mockClear();
        fireEvent.click(replyButton!);
        expect(played()).toEqual([`${audio}${reply}.mp3`]);
      } else if (/\p{Script=Cyrillic}.* \p{Script=Cyrillic}/u.test(right)) {
        expect(item.sounds[0].text).toBe(right);
        expect(Object.values(lesson.sounds)).toContainEqual({ text: right, url: played()[0] });
      }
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
    const guide = blocks.findIndex((block) => 'guide' in block);
    const recognition = blocks.findIndex((block) => 'exercise' in block && block.exercise.kind === 'picture-to-letter');
    expect(guide).toBeGreaterThanOrEqual(0);
    expect(recognition).toBeGreaterThan(guide);
    render(<HandwritingGuide {...exercises.writeGuide} />);
    const letters = exercises.write.lines.slice(0, 6).flatMap((line) => line.split(' '));
    expect(letters).toHaveLength(12);
    for (const letter of letters) {
      expect(screen.getByRole('img', { name: `${letter === letter.toLowerCase() ? 'small' : 'capital'} ${letter} in handwriting` })).toBeInTheDocument();
    }
  });
});
