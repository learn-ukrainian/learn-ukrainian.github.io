// @vitest-environment node
/**
 * No page is public before every statement was compared with its source.
 * Steps for whoever sees this fail: docs/bio-epic/source-check.md.
 * The check cannot judge truth. It catches a page, or a sentence, that nobody compared.
 */
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import {
  addCheck,
  loadPage,
  loadRecord,
  order,
  problems,
  publicPages,
  readerText,
} from '../../scripts/source-check.mjs';

const waiting: string[] = JSON.parse(
  readFileSync(new URL('../../src/data/source-checks/waiting.json', import.meta.url), 'utf8'),
);

describe('public pages', () => {
  const pages = publicPages();
  it('finds the lives and the lessons', () => {
    expect(pages).toContain('bio/danylo-romanovych');
    expect(pages).toContain('hist/orsha-1514');
  });
  it.each(pages.filter((name) => !waiting.includes(name)))('%s was compared', (name) => {
    expect(problems(name, loadPage(name), loadRecord(name)).join('\n')).toBe('');
  });
  it('lets a page wait for its record only while it is public and has none', () => {
    expect(waiting.filter((name) => !pages.includes(name) || loadRecord(name))).toEqual([]);
    // The 35 pages from before the check. A new page must never be added here.
    expect(waiting.length).toBeLessThanOrEqual(35);
  });
});

const page = {
  published: false,
  chapters: [
    {
      number: 'I',
      title: 'Поводи',
      paragraphs: [
        {
          n: 1,
          text: ['Прибув ', { word: 0, label: 'гонець' }, ' від царевича. Це було 1528 р. восени.'],
          evidence:
            '<strong>1. <a href="https://example.org/a#1">Лист короля, с. 190</a>.</strong>',
        },
      ],
    },
  ],
  years: [{ paragraph: 1, date: '1528', event: 'Гонець у Черкасах.', link: 'Поводи ↗' }],
  maps: ['<svg viewBox="0 0 9 9"><path d="M1,1"/><text x="1">Черкаси</text></svg>'],
  pictures: [{ file: 'karta', width: 640, height: 320, alt: 'Карта', caption: 'Мапа 1549 року' }],
};
const changed = (from: string, to: string) => {
  const text = JSON.stringify(page);
  expect(text).toContain(from);
  return JSON.parse(text.replace(from, to));
};
const sol = 'GPT-6.2 Sol (OpenAI)';
const neon = 'Gemini 4 Neon (Google)';
const opus = 'Claude Opus 5.6 (Anthropic)';
const ok = { verdict: 'ok', source: 'Лист короля, с. 190', words: 'поводы коня своего' };
const all = (verdicts: Record<string, object> = {}) =>
  readerText(page).map(({ id }) => ({ id, ...(verdicts[id] ?? ok) }));
const check = (record: object | undefined, checker: string, more = {}) =>
  addCheck(record, { page, answers: all(), checker, wrote: [opus], date: '2026-12-24', ...more });
const compared = check(check(undefined, sol), neon);

describe('the record', () => {
  it('opens a page that two companies compared, and no other', () => {
    expect(problems('bio/x', page, undefined)).toHaveLength(1);
    expect(problems('bio/x', page, check(undefined, sol)).join()).toContain('two models');
    expect(problems('bio/x', page, compared)).toEqual([]);
  });

  it.each([
    ['восени', 'навесні', 'Це було 1528 р. навесні.'],
    ['с. 190', 'с. 191', 'Лист короля, с. 191'],
    ['example.org/a', 'example.org/b', 'example.org/b'],
    ['"date":"1528"', '"date":"1529"', '1529: Гонець у Черкасах.'],
    ['>Черкаси<', '>Канів<', 'Канів'],
  ])('asks again for the one sentence with %s → %s', (from, to, text) => {
    const [found, ...others] = problems('bio/x', changed(from, to), compared);
    expect(others).toEqual([]);
    expect(found).toContain('1 sentence(s)');
    expect(found).toContain(text);
  });

  it.each([
    ['"width":640', '"width":320'],
    ['M1,1', 'M2,2'],
    ['гонець', 'гоне\u0301ць'],
    ['"n":1', '"n":2'],
    ['<strong>1. ', '<strong>2. '],
  ])('asks for nothing after %s → %s', (from, to) => {
    expect(problems('bio/x', changed(from, to), compared)).toEqual([]);
  });

  it('keeps a page closed until a named fault is corrected or answered', () => {
    const { id } = readerText(page).find(({ text }) => text.includes('восени'))!;
    const fault = { ...ok, verdict: 'wrong', why: 'У листі зима' };
    const open = check(compared, sol, { answers: all({ [id]: fault }) });
    expect(problems('bio/x', page, open).join()).toContain('not settled');
    const kept = check(open, sol, { answers: [], keep: { [id]: 'У листі осінь' } });
    expect(problems('bio/x', page, kept)).toEqual([]);

    const corrected = changed('восени', 'взимку');
    const again = readerText(corrected).find(({ text }) => text.includes('взимку'))!;
    const closed = check(open, sol, { page: corrected, answers: [{ ...ok, id: again.id }] });
    expect(problems('bio/x', corrected, closed)).toEqual([]);
    expect(closed.checks[2].faults[0].settled).toBe('corrected');
    // Bringing the faulty sentence back opens the fault again.
    expect(problems('bio/x', page, closed)).not.toEqual([]);
  });

  it('refuses an answer from the writer, without the words of the source, or for another text', () => {
    expect(() => check(undefined, opus)).toThrow('wrote this text');
    const { id } = readerText(page)[0];
    const answer = (more: object) => () => check(undefined, sol, { answers: [{ id, ...more }] });
    expect(answer({ verdict: 'ok', source: 'Лист короля' })).toThrow('exact words');
    expect(answer({ ...ok, id: '00000000' })).toThrow('no such sentence');
  });

  it('orders only the sentences that nobody compared', () => {
    const text = order('bio/x', changed('восени', 'навесні'), compared, 'RULES');
    expect(text.match(/^- \[[0-9a-f]{8}\] .*$/gm)).toEqual([expect.stringContaining('навесні')]);
    expect(text).toContain('Прибув гонець від царевича.');
  });
});
