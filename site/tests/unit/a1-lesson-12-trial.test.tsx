import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, test } from 'vitest';
import { lesson } from '../../../plans/a1-next/trials/astra/a1-12';
import { typingReply } from '../../src/components/TypeWords';
import { parseProse } from '../../src/trail-post/lesson/lesson';

const blocks = lesson.parts.flatMap(part => part.blocks);
const scripts = blocks.flatMap(block => 'table' in block && block.conversation ? [block] : []);
const writing = blocks.flatMap(block => 'exercise' in block && block.exercise.kind === 'type' ? [block.exercise] : []);

describe('First A1 review', () => {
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
