import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fireEvent, render, within } from '@testing-library/react';
import { describe, expect, test, vi } from 'vitest';
import { lesson } from '../../../plans/a1-next/trials/astra/a1-12';
import { courseLesson } from '../../../plans/a1-next/trials/astra/frame';
import Quiz from '../../src/components/Quiz';
import { typingReply } from '../../src/components/TypeWords';
import { parseProse } from '../../src/trail-post/lesson/lesson';
import { soundsForBlock } from '../../src/trail-post/lesson/texts';

const play = vi.hoisted(() => vi.fn((clip: { url: string }) => ({ ok: Boolean(clip.url), token: 1 })));
vi.mock('@site/src/lib/audio/clip-playback', async (original) => ({
  ...(await original<object>()),
  getPageClipPlayer: () => ({ play }),
}));

const blocks = lesson.parts.flatMap(part => part.blocks);
const scripts = blocks.flatMap(block => 'table' in block && block.conversation ? [block] : []);
const writing = blocks.flatMap(block => 'exercise' in block && block.exercise.kind === 'type' ? [block.exercise] : []);

describe('Private lesson frame', () => {
  const { number, title, description, cover, sounds, credits } = lesson;
  const word = { ...sounds.kasa, en: 'ticket office' };
  const tasks = lesson.parts.flatMap(p => p.blocks).filter(b => 'exercise' in b);
  const draft: Parameters<typeof courseLesson>[0] = {
    mode: 'a1', number, title, description, sounds, credits,
    subtitle: lesson.subtitle!, cover: { ...cover, lead: '{kasa}', text: ['A ticket or a coffee?'] },
    wordList: [word], listen: [tasks[0]], read: [tasks[1]], practise: [tasks[2]],
    write: [tasks[3]], yourTurn: [tasks[4]], onceMore: [tasks[5]],
  };

  test('changing the language keeps all seven links and the same playable closing list', () => {
    const a1 = courseLesson(draft);
    const uk = courseLesson({ ...draft, mode: 'uk' });
    expect(uk.ukrainianOnly).toBe(true);
    expect(a1.ukrainianOnly).toBeUndefined();
    expect(a1.parts.map(p => p.id)).toEqual(['listen', 'read', 'practise', 'write', 'your-turn', 'once-more', 'word-list']);
    expect(uk.parts.map(p => p.id)).toEqual(a1.parts.map(p => p.id));
    expect(uk.parts.map(p => p.title)).toEqual(a1.parts.map(p => p.title.split(' · ')[0]));
    expect(uk.parts.at(-1)?.blocks).toEqual([{ list: [word] }]);
    expect(a1.parts.slice(0, -1).flatMap(p => p.blocks)).toEqual(tasks.slice(0, 6));
  });

  test('a silent cover, a silent closing entry or a prose-only return cannot pass as a complete lesson', () => {
    expect(() => courseLesson({ ...draft, cover: { ...draft.cover, lead: 'A cat.' } })).toThrow(/opening/);
    expect(() => courseLesson({ ...draft, wordList: [{ ...word, url: '' }] })).toThrow(/play button/);
    expect(() => courseLesson({ ...draft, onceMore: [{ p: 'Try again.' }] })).toThrow(/Once more/);
    expect(() => courseLesson({ ...draft, read: [{ heading: word.text }, ...draft.read] })).toThrow(/stress marks/);
  });
});

describe('First A1 review', () => {
  test('each correct door plays and offers a replay of just the sign the learner chose', () => {
    const signs = blocks.flatMap(block => 'exercise' in block && block.exercise.kind === 'quiz'
      ? block.exercise.questions?.filter(q => q.image && q.options.every(o => o.text === 'A' || o.text === 'B')) ?? []
      : []);
    const destinations = [lesson.sounds.kasa, lesson.sounds.metro, lesson.sounds.hotel];
    expect(signs).toHaveLength(destinations.length);
    for (const [i, question] of signs.entries()) {
      const { text, url } = destinations[i];
      const chosen = question.options.find(o => o.correct)!.text;
      const exercise = { kind: 'quiz' as const, name: '', questions: [question] };
      const aloud = soundsForBlock({ exercise }, Object.values(lesson.sounds));
      const view = render(<Quiz englishOnly questions={[question]} aloud={aloud} />);
      try {
        expect(view.getByRole('img').getAttribute('alt')).toMatch(
          new RegExp(`Door ${chosen} [^.]*${text.replaceAll('\u0301', '').toUpperCase()}\\.`),
        );
        play.mockClear();
        fireEvent.click(view.getByRole('button', { name: chosen }));
        expect(play.mock.calls.map(([clip]) => clip.url)).toEqual([url]);
        const replay = within(view.getByRole('status')).getByRole('button');
        fireEvent.click(replay);
        expect(play.mock.calls.at(-1)?.[0].url).toBe(url);
      } finally {
        view.unmount();
      }
    }
  });

  test('both calls can be heard in full before either transcript appears', () => {
    const before = blocks.slice(0, blocks.indexOf(scripts[0]));
    const recordings = before.flatMap(block => 'exercise' in block && block.exercise.kind === 'quiz'
      ? block.exercise.questions?.flatMap(({ host }) => host?.kind === 'audio' ? [host.url] : []) ?? []
      : []);
    const calls = new Set(scripts.map(script => script.conversation!.url));
    expect(calls.size).toBe(2);
    for (const url of calls) expect(recordings).toContain(url);
  });

  test('playing the alternating turns in order gives exactly the exchange heard on the first attempt', () => {
    expect(scripts.length).toBeGreaterThan(0);
    for (const { table, conversation } of scripts) {
      const turns = table.map(([speaker, cue, meaning]) => {
        const [token] = parseProse(cue, lesson.sounds);
        if (token.type !== 'sound') throw new Error(`No audio for ${cue}`);
        expect(meaning.trim()).not.toBe('');
        return { speaker, ...token.sound };
      });
      expect(turns.length).toBeGreaterThanOrEqual(4);
      expect(turns.length).toBeLessThanOrEqual(6);
      expect(new Set(turns.map(turn => turn.speaker)).size).toBe(2);
      for (let i = 1; i < turns.length; i++) expect(turns[i].speaker).not.toBe(turns[i - 1].speaker);
      expect(new Set(turns.map(turn => turn.url)).size).toBe(turns.length);
      expect(turns.map(turn => turn.text).join(' ')).toBe(conversation!.text);
    }
  });

  test('the audio attached to each line matches the registered take and speaker for that call', () => {
    const dir = resolve(__dirname, '../../../plans/a1-next/trials/astra');
    const [header, ...lines] = readFileSync(resolve(dir, 'a1-12-recordings.tsv'), 'utf8').trim().split('\n');
    const columns = header.split('\t');
    const takes = new Map(lines.map(line => {
      const row = line.split('\t');
      const field = (name: string) => row[columns.indexOf(name)];
      return [field('file'), { text: field('text'), voice: field('voice'), hash: field('sha256'), source: field('raw_sha256') }];
    }));
    const registered = (sound: { text: string; url: string }) => {
      const file = sound.url.split('?')[0].split('/').pop()!;
      const take = takes.get(file);
      if (!take) throw new Error(`Unregistered clip: ${file}`);
      expect(take.text).toBe(sound.text);
      expect(createHash('sha256').update(readFileSync(resolve(dir, 'a1-12', file))).digest('hex')).toBe(take.hash);
      return take;
    };
    for (const { table, conversation } of scripts) {
      const call = registered(conversation!);
      const voices = new Map<string, string>();
      for (const [speaker, cue] of table) {
        const [turn] = parseProse(cue, lesson.sounds);
        if (turn.type !== 'sound') throw new Error(`No audio for ${cue}`);
        const take = registered(turn.sound);
        expect(take.source).toBe(call.source);
        if (!voices.has(speaker)) voices.set(speaker, take.voice);
        expect(take.voice).toBe(voices.get(speaker));
      }
      expect(new Set(voices.values()).size).toBe(2);
    }
  });

  test('learners can submit both dictation and independent messages with just the on-screen keys', () => {
    const messages = writing.flatMap(task => task.items).filter(item => item.answers[0].includes(' '));
    expect(messages.some(item => item.sound)).toBe(true);
    expect(messages.some(item => !item.sound)).toBe(true);
    for (const { items, rows } of writing) {
      const keys = new Set([...rows.flat(), ' ']);
      for (const item of items) {
        const target = item.sound?.text ?? item.answers[0];
        const letters = target.toLowerCase().replaceAll('\u0301', '').replace(/\.$/, '');
        const typed = [...letters].filter(letter => keys.has(letter)).join('');
        expect(typingReply(typed, item.answers), target).toBe('');
      }
    }
  });
});
