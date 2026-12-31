// @vitest-environment node
/**
 * No page is public before every statement was compared with its source.
 * Steps for whoever sees this fail: docs/bio-epic/source-check.md.
 * The check cannot judge truth. It catches a page, or a sentence, that nobody compared.
 */
import { execFileSync } from 'node:child_process';
import { cpSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { describe, expect, it } from 'vitest';
import {
  addCheck,
  loadPage,
  loadRecord,
  modelName,
  order,
  problems,
  publicPages,
  readerText,
  uncompared,
  waits,
} from '../../scripts/source-check.mjs';

describe('public pages', () => {
  const pages = publicPages();
  it('finds the lives and the lessons', () => {
    expect(pages).toContain('bio/danylo-romanovych');
    expect(pages).toContain('hist/orsha-1514');
  });
  it.each(pages)('%s was compared, or waits for its record from before the check', (name) => {
    const [page, record] = [loadPage(name), loadRecord(name)];
    if (!waits(name, page, record)) expect(problems(name, page, record).join('\n')).toBe('');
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
        {
          n: 2,
          text: ['Хан чекав на лівому березі річки три дні.'],
          evidence: '<strong>2. <a href="https://example.org/b">Черкас, с. 57</a>.</strong>',
        },
        { n: 3, text: ['Відповіді він не дочекався.'], evidenceRefs: ['4'] },
      ],
    },
  ],
  sources: [
    { id: 'ev1', title: 'Примітки', body: ['<p id="e4"><strong>4. Хроніка.</strong></p>'] },
    {
      id: 'ev2',
      title: 'Джерела',
      body: ['<p><strong>961.</strong> Лев Диякон. Він писав про князя.</p>'],
    },
  ],
  stops: [
    { paragraph: 1, pin: 0, town: 'Канів', date: '1527', map: 0, approx: false },
    { paragraph: 2, pin: 1, town: 'Черкаси', date: '1531', map: 0, approx: false },
  ],
  views: [
    { name: 'all', label: 'Уся карта', box: [0, 0, 9, 9] },
    { name: 'north', label: 'Північ', box: [0, 0, 3, 3] },
    { name: 'sea', box: [0, 6, 3, 3] },
  ],
  years: [
    { paragraph: 1, date: '1528', event: 'Гонець у Черкасах.', link: 'Поводи ↗' },
    { paragraph: 2, date: '1549', event: 'Мапа готова.', link: 'Мапа ↗' },
  ],
  table: { head: ['Просили', 'Дістали'], rows: [['Мир', 'Війну']] },
  maps: ['<svg viewBox="0 0 9 9"><path d="M1,1"/><text x="1">Черкаси</text></svg>'],
  pictures: [
    { file: 'karta', width: 640, height: 320, alt: 'Карта', caption: 'Мапа 1549 року' },
    { file: 'zamok', width: 640, height: 320, alt: 'Замок', caption: 'Черкаський замок' },
  ],
};
const changed = (from: string, to: string) => {
  const text = JSON.stringify(page);
  expect(text).toContain(from);
  return JSON.parse(text.replace(from, to));
};
const sol = 'gpt-6-2-sol';
const neon = 'gemini-4-neon';
const opus = 'claude-opus-5-6';
const ok = { verdict: 'ok', source: 'Лист короля, с. 190', words: 'поводы коня своего' };
const all = (verdicts: Record<string, object> = {}) =>
  readerText(page).map(({ id }) => ({ ...(verdicts[id] ?? ok), id }));
const check = (record: object | undefined, checker: string, more = {}) =>
  addCheck(record ?? { page: 'bio/x' }, {
    page,
    answers: all(),
    checker,
    wrote: [opus],
    date: '2026-12-24',
    ...more,
  });
const compared = check(check(undefined, sol), neon);

describe('the text of a page', () => {
  // A reader that glues two cells together, or loses an address, asks the checker about other words.
  it('keeps touching elements apart, ends a line at a block and shows outside addresses', () => {
    const body =
      '<p><span>Рік</span><b>1240</b> <a href="#p1">тут</a><br>Менше &lt;b&gt; за 5</p>' +
      '<p><a class="x" href="https://example.org/a?b=1&amp;c=2"><em>Лист</em> короля</a></p>';
    expect(readerText({ body }).map(({ text }) => text)).toEqual([
      'Рік 1240 тут',
      'Менше <b> за 5',
      'Лист короля ⟨https://example.org/a?b=1&c=2⟩',
    ]);
  });
});

describe('the record', () => {
  it('opens a page that two companies compared, and no other', () => {
    expect(problems('bio/x', page, undefined)).toHaveLength(1);
    // Only a page from before the check may be public without a record.
    expect(waits('bio/x', page, undefined)).toBe(false);
    const old = { ...page, whats_new: { published: '2026-12-24T06:00:00Z' } };
    expect([waits('bio/x', old, undefined), waits('bio/x', old, compared)]).toEqual([true, false]);
    const early = { ...compared, sentences: { chapters: '8e5e5bd1; 0eb8224a 64d9e99f' } };
    expect([waits('bio/x', old, early), waits('bio/x', page, early)]).toEqual([true, false]);
    // The early record of another page is no reason to wait: it has to be refused.
    expect(waits('bio/y', old, early)).toBe(false);
    const late = { ...page, whats_new: { published: '2026-12-24T16:00:01Z' } };
    expect(waits('bio/x', late, undefined)).toBe(false);
    expect(problems('bio/x', page, check(undefined, sol)).join()).toContain('two models');
    expect(problems('bio/x', page, compared)).toEqual([]);
  });

  // The sentence after the changed one, and what stands beside the passage (here the title of the
  // chapter, the note and the stop of the journey), are asked again with it.
  it.each([
    ['восени', 'навесні', 'Це було 1528 р. навесні.', 4],
    ['с. 190', 'с. 191', 'Лист короля, с. 191', 1],
    ['example.org/a', 'example.org/b', 'example.org/b', 1],
    ['>Черкаси<', '>Канів<', 'Канів', 1],
    ['Поводи ↗', 'Черкаси ↗', 'Черкаси', 1],
    ['Поводи ↗', 'Мапа ↗', 'years 1 link: Мапа', 1],
    ['961.', '962.', '962. Лев Диякон', 3],
    ['"Просили","Дістали"', '"Дістали","Просили"', 'table head', 1],
    ['Уся карта', 'Крим', 'Крим', 1],
    ['"approx":false', '"approx":true', 'Місце приблизне', 1],
    ['"evidenceRefs":["4"]', '"evidenceRefs":["5"]', 'примітки: 5', 1],
  ])('asks again for %s → %s and not for the page', (from, to, text, count) => {
    const [found, ...others] = problems('bio/x', changed(from, to), compared);
    expect(others).toEqual([]);
    expect(found).toContain(`${count} sentence(s)`);
    expect(found).toContain(text);
  });

  it.each([
    ['"width":640', '"width":320'],
    ['M1,1', 'M2,2'],
    ['гонець', 'гоне\u0301ць'],
    ['<strong>1. ', '<strong>7. '],
    ['<strong>2. <a', '<strong>8.</strong> <strong><a'],
    ['"box":[0,0', '"box":[1,1'],
    // A view without a label has no button.
    ['"name":"sea"', '"name":"west"'],
  ])('asks for nothing after %s → %s', (from, to) => {
    expect(problems('bio/x', changed(from, to), compared)).toEqual([]);
  });

  it('asks for nothing when notes and paragraphs only get other numbers', () => {
    const text = JSON.stringify(page).replace('"evidenceRefs":["4"]', '"evidenceRefs":["5"]');
    const moved = JSON.parse(text.replace('id=\\"e4\\"><strong>4.', 'id=\\"e5\\"><strong>5.'));
    expect(JSON.stringify(moved)).toContain('<strong>5. Хроніка');
    moved.chapters[0].paragraphs[0].n = moved.stops[0].paragraph = 7;
    expect(problems('bio/x', moved, compared)).toEqual([]);
  });

  it('asks for the note and the label again when their passage says something new', () => {
    const [found] = problems('bio/x', changed('"date":"1528"', '"date":"1529"'), compared);
    expect(found).toContain('years 1 event: 1529: Гонець у Черкасах.');
    expect(found).toContain('years 1 link: Поводи');
    expect(found).toContain('2 sentence(s)');
  });

  // Two texts change places. All that now stands beside something else is asked again, in full, and
  // answering it is enough.
  const swap = (path: (page: any) => [any, any, string[]]) => {
    const moved = structuredClone(page) as any;
    const [one, two, names] = path(moved);
    for (const name of names) [one[name], two[name]] = [two[name], one[name]];
    return moved;
  };
  it.each([
    ['two notes', (p: any) => [...p.chapters[0].paragraphs.slice(0, 2), ['evidence']], 2],
    ['two links of the timeline', (p: any) => [...p.years, ['link']], 2],
    ['two buttons of a map', (p: any) => [...p.views.slice(0, 2), ['label']], 2],
    ['two captions', (p: any) => [...p.pictures, ['caption']], 2],
    ['two pictures', (p: any) => [...p.pictures, ['file']], 4],
    ['two stops of the journey', (p: any) => [...p.stops, ['paragraph']], 2],
    ['two titles', (p: any) => [...p.sources, ['title']], 2],
  ])('asks again for %s that changed places', (_, path, count) => {
    const moved = swap(path as any);
    const answers = (text: string) =>
      [...text.matchAll(/^- \[([0-9a-f]+)\]/gm)].map(([, id]) => ({ ...ok, id }));
    const asked = answers(order('bio/x', moved, compared, 'RULES'));
    expect(asked).toHaveLength(count);
    const again = check(compared, sol, { page: moved, answers: asked });
    expect(problems('bio/x', moved, again)).toEqual([]);
    // The same when the first answers are recorded after the exchange.
    const late = check(undefined, sol, { page: moved, checkedPage: page });
    expect(answers(order('bio/x', moved, late, 'RULES'))).toEqual(asked);
  });

  it('asks for a paragraph whose sentences changed places, and not for a paragraph that moved', () => {
    const turned = changed('Це було 1528 р. восени.', 'Це було 1528 р. восени. Хан мовчав.');
    const answers = readerText(turned).map(({ id }) => ({ ...ok, id }));
    const both = check(check(undefined, sol, { page: turned, answers }), neon, {
      page: turned,
      answers,
    });
    const text = JSON.stringify(turned).replace(
      'Це було 1528 р. восени. Хан мовчав.',
      'Хан мовчав. Це було 1528 р. восени.',
    );
    expect(problems('bio/x', JSON.parse(text), both).join()).toContain('5 sentence(s)');
    const [one, two, three] = turned.chapters[0].paragraphs;
    turned.chapters[0].paragraphs = [two, one, three];
    expect(order('bio/x', turned, both, 'RULES').match(/^- \[.*$/gm)).toEqual([
      expect.stringContaining('(chapters 1) Поводи'),
    ]);
  });

  it('asks for a second copy of a paragraph with its note, and only for the copy', () => {
    const more = structuredClone(page) as any;
    const [first] = more.chapters[0].paragraphs;
    const count = readerText(more).length;
    more.chapters[0].paragraphs.push({ ...first, n: 9 });
    // And for the title, which now stands over more.
    const copied = readerText(more).length - count + 1;
    expect(copied).toBeGreaterThan(2);
    const late = check(undefined, sol, { page: more, checkedPage: page });
    for (const record of [compared, late])
      expect(order('bio/x', more, record, 'RULES').match(/^- \[/gm)).toHaveLength(copied);
    const answers = readerText(more).map(({ id }) => ({ ...ok, id }));
    expect(problems('bio/x', more, check(compared, sol, { page: more, answers }))).toEqual([]);
  });

  it('takes one answer for equal words in an equal setting, and one for each other setting', () => {
    const more = structuredClone(page) as any;
    const paragraphs = more.chapters[0].paragraphs;
    // «Хан мовчав.» twice after the same words, once after others.
    for (const [n, start] of ['Минув день.', 'Минув день.', 'Минула доба.'].entries())
      paragraphs.push({ n: 7 + n, text: [start + ' Хан мовчав.'] });
    const silent = readerText(more).filter(({ text }) => text === 'Хан мовчав.');
    expect(silent).toHaveLength(3);
    const others = readerText(more).filter(({ id }) => id !== silent[0].id);
    const answers = (lines: { id: string }[]) => lines.map(({ id }) => ({ ...ok, id }));
    const old = { ...more, whats_new: { published: '2026-12-24T06:00:00Z' } };
    const first = check(undefined, neon, { page: old, checkedPage: page });
    const half = check(first, sol, { page: old, checkedPage: more, answers: answers(others) });
    expect(order('bio/x', more, half, 'RULES').match(/^- \[.*Хан мовчав/gm)).toHaveLength(2);
    const closed = check(half, sol, {
      page: old,
      checkedPage: more,
      answers: answers([silent[0]]),
    });
    expect(order('bio/x', more, closed, 'RULES')).not.toMatch(/^- \[/m);
  });

  it('does not keep a title when its list of sources becomes a copy of another', () => {
    // The lists have works in common, so each looks like the other.
    const both = structuredClone(page) as any;
    const [a, b, c] = ['Літопис руський.', 'Хроніка Литви.', 'Лист хана.'].map(
      (w) => `<p>${w}</p>`,
    );
    both.sources[0].body.push(a, b);
    both.sources[1].body = [b, c, a];
    const answers = readerText(both).map(({ id }) => ({ ...ok, id }));
    const record = check(undefined, sol, { page: both, answers });
    const before = structuredClone(both);
    both.sources[1].body = both.sources[0].body;
    const late = check(undefined, sol, { page: both, checkedPage: before, answers });
    for (const known of [record, late])
      expect(order('bio/x', both, known, 'RULES')).toMatch(/^- \[.+\] \(sources 2 title\)/m);
  });

  it('does not let a title that nobody read take the place of one that was read', () => {
    // Both lists of sources name one work, so each looks a little like the other.
    const both = structuredClone(page) as any;
    for (const { body } of both.sources) body.push('<p>Літопис руський.</p>');
    const answers = readerText(both).map(({ id }) => ({ ...ok, id }));
    const [one, two] = both.sources;
    const first = check(undefined, sol, { page: both, answers });
    two.title = 'Нова назва';
    const waiting = check(first, sol, { page: both, answers: [] });
    [one.title, two.title] = [two.title, one.title];
    const text = order('bio/x', both, waiting, 'RULES');
    expect(text).toMatch(/^- \[\w+\] \(sources 1 title\) Нова назва$/m);
    expect(text).toMatch(/^- \[\w+\] \(sources 2 title\) Примітки$/m);
  });

  it('asks only for the title when one of two equal rows of a table is taken out', () => {
    const table = structuredClone(page) as any;
    const row = (year: string, work: string) =>
      `<tr><td>${year}</td></tr><tr><td>${work}</td></tr>`;
    const rows = [row('1531', 'Хроніка, с. 2'), row('1532', 'Лист'), row('1531', 'Мапа')];
    table.sources[1].body = [rows.join('')];
    const answers = readerText(table).map(({ id }) => ({ ...ok, id }));
    const record = check(undefined, sol, { page: table, answers });
    table.sources[1].body = [rows.slice(0, 2).join('')];
    expect(order('bio/x', table, record, 'RULES').match(/^- \[.*$/gm)).toEqual([
      expect.stringContaining('Джерела'),
    ]);
  });

  it('takes the answer for a sentence that moved', () => {
    const moved = changed('Поводи ↗', 'Мапа ↗');
    const { id } = readerText(moved).find(({ text }) => text === 'Мапа')!;
    expect(order('bio/x', moved, compared, 'RULES').match(/^- \[/gm)).toHaveLength(1);
    const again = check(compared, sol, { page: moved, answers: [{ ...ok, id }] });
    expect(problems('bio/x', moved, again)).toEqual([]);
  });

  it('takes a whole reading in two parts, and refuses to record one part alone', () => {
    // A checker of a page with 2,000 sentences may stop early.
    const [one, two] = [all().slice(0, 5), all().slice(5)];
    const first = check(undefined, neon);
    expect(() => check(first, sol, { answers: one })).toThrow(`${two.length} sentences have no`);
    const rest = order('bio/x', page, undefined, 'RULES', one).matchAll(/^- \[(\w+)\]/gm);
    expect([...rest].map(([, id]) => id)).toEqual(two.map(({ id }) => id));
    expect(problems('bio/x', page, check(first, sol, { answers: [...one, ...two] }))).toEqual([]);
  });

  // A lesson: a box with a row of words and a row that holds only the notes, as the converter writes it.
  const box = (words: string, note: string, file: string) => ({
    title: 'Для допитливих',
    rows: [
      { type: 'row', body: [{ html: `<p>${words}</p>` }], notes: [] },
      { type: 'row', body: [], notes: [{ n: 1, html: `<p>${note}</p>` }] },
      {
        type: 'row',
        body: [{ type: 'pictures', items: [{ file, alt: 'Портрет' }] }],
        notes: [{ n: 2, html: '<p>Вікісховище.</p>' }],
      },
    ],
  });
  const lesson = {
    sections: [
      { title: 'Аварія', blocks: [box('Реактор вибухнув уночі.', 'Довідка КДБ.', 'reaktor')] },
      { title: 'Місто', blocks: [box('Мешканців вивезли.', 'Станція про місто.', 'misto')] },
    ],
  };
  const asked = (edit: (lesson: any) => void) => {
    const now = structuredClone(lesson) as any;
    edit(now);
    const answers = readerText(lesson).map(({ id }) => ({ ...ok, id }));
    const record = check(undefined, sol, { page: lesson, answers });
    return order('hist/x', now, record, 'RULES').match(/^- \[.*$/gm) ?? [];
  };
  it('asks for a note in a row without words when the box around it says something else', () => {
    const notes = (now: any, i: number) => now.sections[i].blocks[0].rows[1];
    const edited = asked((now) => {
      now.sections[0].blocks[0].rows[0].body[0].html = '<p>Реактор вибухнув удень.</p>';
    });
    expect(edited.join()).toContain('Довідка КДБ.');
    expect(edited.join()).not.toContain('Станція про місто.');
    const swapped = asked((now) => {
      const [one, two] = [notes(now, 0), notes(now, 1)];
      [one.notes, two.notes] = [two.notes, one.notes];
    });
    expect(swapped).toHaveLength(2);
  });
  it('asks for the note of a picture when the picture is another one', () => {
    const edited = asked((now) => {
      now.sections[0].blocks[0].rows[2].body[0].items[0].file = 'inshyi';
    });
    expect(edited.join()).toContain('Вікісховище.');
    expect(edited.join()).toContain('Портрет');
  });

  it('does not count readings of two different texts as two readings of the page', () => {
    const later = changed('восени', 'взимку');
    const answers = readerText(later).map(({ id }) => ({ ...ok, id }));
    const mixed = check(check(undefined, sol, { page: later, checkedPage: page }), neon, {
      page: later,
      answers,
    });
    expect(problems('bio/x', later, mixed).join()).toContain('the same text');
  });

  // Two readers of nothing, or of another page, opened a page that nobody had compared.
  // The other page differs in one title, so most of its sentences stand on this page too.
  const other = changed('Поводи', 'Приводи');
  const foreign = [sol, neon].reduce<object | undefined>(
    (record, checker) =>
      check(record, checker, {
        page: other,
        answers: readerText(other).map(({ id }) => ({ ...ok, id })),
      }),
    { page: 'bio/y' },
  ) as any;
  it.each([
    ['0 of 0 sentences', compared.checks.map((one: object) => ({ ...one, read: 0, of: 0 }))],
    ['another page', foreign.checks],
    [
      'another page under the numbers of this one',
      foreign.checks.map((one: object, i: number) => ({
        ...one,
        read: compared.checks[i].read,
        of: compared.checks[i].of,
        text: compared.checks[i].text,
      })),
    ],
    ['a text without its sentences', compared.checks.map(({ ids: _, ...one }: any) => one)],
  ])('does not count readings of %s', (_, checks) => {
    expect(problems('bio/x', page, compared)).toEqual([]);
    expect(problems('bio/x', page, { ...compared, checks }).join()).toContain('two models');
  });

  it('asks two models again when a correction rewrote most of the page', () => {
    const rewrite = (old: object) =>
      JSON.parse(JSON.stringify(old).replaceAll(/[а-яіїєґ]{4,}/g, (word) => word + 'х'));
    const kruty = 'hist/kruty-1918';
    for (const [name, old, record] of [
      ['bio/x', page, compared],
      [kruty, loadPage(kruty), loadRecord(kruty)],
    ] as const) {
      const now = rewrite(old);
      const open = [...order(name, now, record, 'RULES').matchAll(/^- \[(\w+)\]/gm)];
      const answers = open.map(([, id]) => ({ ...ok, id }));
      let after;
      try {
        after = check(record, sol, { page: now, answers });
      } catch (error) {
        expect(String(error)).toContain('needs a whole reading');
        continue;
      }
      expect(problems(name, now, after).join()).toContain('two models');
    }
  });

  it('refuses the whole record of another page', () => {
    expect(problems('bio/y', page, compared).join()).toContain('the record of bio/x');
  });

  it('asks for a sentence that was added to the list although no check holds it', () => {
    const later = changed('восени', 'навесні');
    const { id } = readerText(later).find(({ text }) => text.includes('навесні'))!;
    const sentences = { ...compared.sentences, more: id };
    expect(problems('bio/x', later, { ...compared, sentences }).join()).toContain(`[${id}]`);
  });

  it('keeps the old readings of a public page through a correction, and no others', () => {
    const name = 'hist/kruty-1918';
    const [now, record] = [loadPage(name), loadRecord(name)];
    const fixed = JSON.parse(JSON.stringify(now));
    fixed.title += ' знову';
    const again = [...order(name, fixed, record, 'RULES').matchAll(/^- \[(\w+)\]/gm)];
    expect(again.length).toBeGreaterThan(0);
    const answers = again.map(([, id]) => ({ ...ok, id }));
    expect(problems(name, fixed, check(record, sol, { page: fixed, answers }))).toEqual([]);
    for (const checks of [
      loadRecord('hist/pereiaslav-1654').checks,
      record.checks.map((one: object) => ({ ...one, read: 0, of: 0 })),
    ])
      expect(problems(name, now, { ...record, checks }).join()).toContain('two models');
  });

  it('knows one model by all its names, and the time of publication in any zone', () => {
    expect(['Claude Opus 5.6', 'claude-opus-5-6'].map(modelName)).toEqual([opus, opus]);
    const names = ['Gemini 4 Neon', 'gemini-4-neon-high', 'gemini-4-neon-high-b'];
    expect(names.map(modelName)).toEqual([neon, neon, neon]);
    expect(() => modelName('Opus')).toThrow('Unknown model');
    expect(() => modelName('gemini-4-neon-b')).toThrow('Unknown model');
    const once = check(undefined, sol);
    const at = (published: string) =>
      problems('bio/x', { ...page, whats_new: { published } }, once).length;
    // The words of this announcement are not on the page: only the number of readers differs.
    expect(at('2026-12-24T18:00:00+02:00')).toBe(0);
    expect(at('2026-12-24T15:30:00-01:00')).toBe(1);
  });

  it('settles each fault on its own', () => {
    const { id } = readerText(page)[0];
    const named = (verdict: string) => ({
      answers: all({ [id]: { ...ok, verdict, why: verdict } }),
    });
    const both = check(check(undefined, sol, named('reference')), neon, named('wrong'));
    const one = check(both, sol, { answers: [], keep: { ['1.1']: 'сторінка правильна' } });
    expect(problems('bio/x', page, one).join()).toContain('fault 2.1 is not settled');
    expect(() => check(both, sol, { answers: [], keep: { [id]: 'усе гаразд' } })).toThrow(
      'No open',
    );
    const two = check(one, sol, { answers: [], keep: { ['2.1']: 'лист каже це' } });
    expect(problems('bio/x', page, two)).toEqual([]);
  });

  it('keeps a page closed until a named fault is corrected or answered', () => {
    const { id } = readerText(page).find(({ text }) => text.includes('восени'))!;
    const fault = { ...ok, verdict: 'wrong', why: 'У листі зима' };
    const open = check(compared, sol, { answers: all({ [id]: fault }) });
    expect(problems('bio/x', page, open).join()).toContain('not settled');
    const kept = check(open, sol, { answers: [], keep: { ['3.1']: 'У листі осінь' } });
    expect(problems('bio/x', page, kept)).toEqual([]);

    const corrected = changed('восени', 'взимку');
    const again = [...order('bio/x', corrected, open, 'RULES').matchAll(/^- \[(\w+)\]/gm)];
    const answers = again.map(([, one]) => ({ ...ok, id: one }));
    const closed = check(open, sol, { page: corrected, answers });
    expect(problems('bio/x', corrected, closed)).toEqual([]);
    expect(closed.checks[2].faults[0].settled).toBe('corrected');
    // Bringing the faulty sentence back opens the fault again.
    expect(problems('bio/x', page, closed).join()).toContain('fault 3.1 is not settled');
  });

  it('refuses an answer from the writer, without the words of the source, or for another text', () => {
    expect(() => check(undefined, opus)).toThrow('wrote this text');
    expect(() => check(undefined, '')).toThrow('--checker');
    const { id } = readerText(page)[0];
    const answer = (more: object) => () => check(undefined, sol, { answers: [{ id, ...more }] });
    expect(answer({ verdict: 'ok', source: 'Лист короля' })).toThrow('exact words');
    expect(answer({ ...ok, id: '00000000' })).toThrow('no such sentence');
    const twice = (verdict: string) => () =>
      check(undefined, sol, { answers: [...all(), { ...ok, id, verdict, why: 'x' }] });
    expect(twice('ok')).not.toThrow();
    const both = check(undefined, sol, {
      answers: [
        ...all(),
        { ...ok, id, verdict: 'reference', why: 'сторінка' },
        { ...ok, id, verdict: 'reference', why: 'автор' },
      ],
    });
    // One sentence in two places can have two faults of one kind. Each is settled on its own.
    expect(both.checks[0].faults).toHaveLength(2);
    const one = check(both, sol, { answers: [], keep: { '1.2': 'автор правильний' } });
    expect(problems('bio/x', page, one).join()).toContain('fault 1.1 is not settled');
  });

  it('orders only the sentences that nobody compared', () => {
    const text = order('bio/x', changed('восени', 'навесні'), compared, 'RULES');
    expect(text.match(/^- \[[0-9a-f]+\] .*$/gm)?.map((line) => line.slice(13))).toEqual([
      '(chapters 1) Поводи',
      '(chapters 1 1) Це було 1528 р. навесні.',
      '(chapters 1 1) Лист короля, с. 190 ⟨https://example.org/a#1⟩.',
      '(stops 1) 1527 · Канів',
    ]);
    expect(text).toContain('Прибув гонець від царевича.');
  });
});

const withIsolatedScript = async (
  setup: (root: string) => void,
  run: (mod: any, root: string) => void | Promise<void>,
) => {
  const root = mkdtempSync(join(tmpdir(), 'source-check-'));
  try {
    const scriptDir = join(root, 'site/scripts');
    mkdirSync(scriptDir, { recursive: true });
    const srcScript = resolve(
      dirname(fileURLToPath(import.meta.url)),
      '../../scripts/source-check.mjs',
    );
    const copyScript = join(scriptDir, 'source-check.mjs');
    cpSync(srcScript, copyScript);
    setup(root);
    const mod = await import(pathToFileURL(copyScript).href);
    await run(mod, root);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
};

describe('link repairs', () => {
  const receipt = (
    repairs: Array<{ links: Array<{ old: string; new: string }> }>,
    overrides: Record<string, unknown> = {},
  ) => ({
    schema: 'link-repairs.v1',
    page: 'bio/x',
    repairs,
    ...overrides,
  });

  // Defect class: a repaired outside link forces a new comparison even when listed in the page receipt.
  it('accepts a changed outside address listed in the page receipt, including neighbours and titles', () => {
    const repaired = changed('https://example.org/a#1', 'https://example.org/a-repaired');
    const links = receipt([
      { links: [{ old: 'https://example.org/a#1', new: 'https://example.org/a-repaired' }] },
    ]);
    expect(uncompared(repaired, compared, links)).toEqual([]);
    expect(problems('bio/x', repaired, compared, links)).toEqual([]);
    expect(order('bio/x', repaired, compared, 'RULES', [], links)).not.toMatch(/^- \[/m);
    // addCheck still writes only what a checker actually answered.
    const untouched = check(compared, sol, { page: repaired, answers: [] });
    expect(uncompared(repaired, untouched)).toHaveLength(1);

    // A link in a passage with a following sentence and section title beside it also passes.
    const withSourceLink = structuredClone(page) as any;
    withSourceLink.sources[1].body = [
      '<p><strong>961.</strong> <a href="https://example.org/old">Лев Диякон</a>. Він писав про князя.</p>',
    ];
    const answers = readerText(withSourceLink).map(({ id }) => ({ ...ok, id }));
    const record = check(check(undefined, sol, { page: withSourceLink, answers }), neon, {
      page: withSourceLink,
      answers,
    });
    const fixedSource = JSON.parse(
      JSON.stringify(withSourceLink).replace('https://example.org/old', 'https://example.org/new'),
    );
    const sourceLinks = receipt([
      { links: [{ old: 'https://example.org/old', new: 'https://example.org/new' }] },
    ]);
    expect(uncompared(fixedSource, record, sourceLinks)).toEqual([]);
    expect(problems('bio/x', fixedSource, record, sourceLinks)).toEqual([]);
    expect(order('bio/x', fixedSource, record, 'RULES', [], sourceLinks)).not.toMatch(/^- \[/m);
  });

  // Defect class: a link-repair receipt masks an extra word change or a visible-text edit.
  it('fails when one more word or visible link text changes alongside a listed link repair', () => {
    const edited = JSON.parse(
      JSON.stringify(page)
        .replace('https://example.org/a#1', 'https://example.org/a-repaired')
        .replace('с. 190', 'с. 191'),
    );
    const links = receipt([
      { links: [{ old: 'https://example.org/a#1', new: 'https://example.org/a-repaired' }] },
    ]);
    expect(uncompared(edited, compared, links)).toHaveLength(1);
    expect(problems('bio/x', edited, compared, links).join('\n')).toContain('1 sentence(s)');
    expect(order('bio/x', edited, compared, 'RULES', [], links)).toMatch(/^- \[\w+\]/m);

    // Only the href attribute of an outside link is reverted, never visible words matching the URL.
    const visibleUrl = structuredClone(page) as any;
    visibleUrl.chapters[0].paragraphs[0].evidence =
      '<strong>1. <a href="https://example.org/old">https://example.org/old</a>.</strong>';
    const answers = readerText(visibleUrl).map(({ id }) => ({ ...ok, id }));
    const record = check(check(undefined, sol, { page: visibleUrl, answers }), neon, {
      page: visibleUrl,
      answers,
    });
    const bothChanged = JSON.parse(
      JSON.stringify(visibleUrl).replaceAll('https://example.org/old', 'https://example.org/new'),
    );
    const urlLinks = receipt([
      { links: [{ old: 'https://example.org/old', new: 'https://example.org/new' }] },
    ]);
    expect(uncompared(bothChanged, record, urlLinks)).toHaveLength(1);
    expect(problems('bio/x', bothChanged, record, urlLinks).join('\n')).toContain('1 sentence(s)');
  });

  // Defect class: an unlisted outside address or reversed link passes under an unrelated receipt.
  it('fails when the changed outside address is not listed in the receipt', () => {
    const unlisted = changed('https://example.org/a#1', 'https://example.org/other');
    const links = receipt([
      { links: [{ old: 'https://example.org/a#1', new: 'https://example.org/a-repaired' }] },
    ]);
    expect(uncompared(unlisted, compared, links)).toHaveLength(1);
    expect(problems('bio/x', unlisted, compared, links).join('\n')).toContain('1 sentence(s)');
    expect(order('bio/x', unlisted, compared, 'RULES', [], links)).toMatch(/^- \[\w+\]/m);

    // Reversing a listed repair (new -> old) is never accepted.
    const reversed = changed('https://example.org/b', 'https://example.org/a#1');
    const forwardLinks = receipt([
      { links: [{ old: 'https://example.org/a#1', new: 'https://example.org/b' }] },
    ]);
    expect(uncompared(reversed, compared, forwardLinks)).toHaveLength(1);
    expect(problems('bio/x', reversed, compared, forwardLinks).join('\n')).toContain('1 sentence(s)');
  });

  // Defect class: a receipt for another page, another schema, or unreadable input grants a pass or hides its error.
  it('refuses a receipt for another page, another schema, or unreadable input with one plain line', () => {
    const repaired = changed('https://example.org/a#1', 'https://example.org/a-repaired');
    const pair = [{ links: [{ old: 'https://example.org/a#1', new: 'https://example.org/a-repaired' }] }];

    const cases: Array<[string, unknown, string]> = [
      ['another page', receipt(pair, { page: 'bio/y' }), 'bio/x: link-repair receipt is for bio/y'],
      ['another schema', receipt(pair, { schema: 'link-repairs.v2' }), 'schema'],
      ['unreadable error', new Error('Unexpected token'), 'unreadable'],
      ['malformed repairs', receipt(pair, { repairs: 'bad' }), 'unreadable'],
    ];
    for (const [, badReceipt, expectedText] of cases) {
      expect(uncompared(repaired, compared, badReceipt as any)).toHaveLength(1);
      expect(order('bio/x', repaired, compared, 'RULES', [], badReceipt as any)).toMatch(/^- \[\w+\]/m);
      const found = problems('bio/x', repaired, compared, badReceipt as any);
      expect(found.length).toBeGreaterThanOrEqual(2);
      expect(found[0]).toContain(expectedText);
      expect(found[0]).not.toContain('\n');
    }
  });

  // Defect class: chained link repairs (old -> middle -> new) fail to trace back to the compared address.
  it('accepts a chained link repair across multiple receipt entries', () => {
    const chained = changed('https://example.org/a#1', 'https://example.org/final');
    const links = receipt([
      { links: [{ old: 'https://example.org/a#1', new: 'https://example.org/middle' }] },
      { links: [{ old: 'https://example.org/middle', new: 'https://example.org/final' }] },
    ]);
    expect(uncompared(chained, compared, links)).toEqual([]);
    expect(problems('bio/x', chained, compared, links)).toEqual([]);
    expect(order('bio/x', chained, compared, 'RULES', [], links)).not.toMatch(/^- \[/m);

    // Changing one word alongside a chained repair still fails.
    const tampered = JSON.parse(JSON.stringify(chained).replace('с. 190', 'с. 191'));
    expect(uncompared(tampered, compared, links)).toHaveLength(1);
  });

  // Defect class: reverting all occurrences of new->old breaks a sentence that already had the new address before.
  it('keeps a sentence that already had the new address before the repair compared', () => {
    // Paragraph 1 originally had https://example.org/a#1; paragraph 2 already had https://example.org/b.
    const merged = changed('https://example.org/a#1', 'https://example.org/b');
    const links = receipt([
      { links: [{ old: 'https://example.org/a#1', new: 'https://example.org/b' }] },
    ]);
    expect(uncompared(merged, compared, links)).toEqual([]);
    expect(problems('bio/x', merged, compared, links)).toEqual([]);
    expect(order('bio/x', merged, compared, 'RULES', [], links)).not.toMatch(/^- \[/m);

    // Adding an extra uncompared copy of paragraph 2 still fails count accounting.
    const duplicated = structuredClone(merged) as any;
    duplicated.chapters[0].paragraphs.push({
      ...duplicated.chapters[0].paragraphs[1],
      n: 9,
    });
    expect(uncompared(duplicated, compared, links).length).toBeGreaterThan(0);
  });

  // Defect class: receipt-position — overlapping (A->B, B->C) or one-to-many (A->B, A->C) receipts pass swapped/split links.
  it('refuses overlapping (A->B, B->C then swapped to C, B), swap/circle, and split (A, A -> B, C) receipts', () => {
    // Reviewer example 1: original has A and B; receipt lists A->B and B->C; page is later swapped to C, B.
    const swappedToCB = changed('https://example.org/a#1', 'https://example.org/c');
    const overlapLinks = receipt([
      {
        links: [
          { old: 'https://example.org/a#1', new: 'https://example.org/b' },
          { old: 'https://example.org/b', new: 'https://example.org/c' },
        ],
      },
    ]);
    expect(uncompared(swappedToCB, compared, overlapLinks)).toHaveLength(1);
    const overlapProblems = problems('bio/x', swappedToCB, compared, overlapLinks);
    expect(overlapProblems.length).toBeGreaterThanOrEqual(2);
    expect(overlapProblems[0]).toContain('new comparison');
    expect(overlapProblems[0]).not.toContain('\n');

    // A swap/circle (A->B, B->A) also gets no credit.
    const swappedAB = JSON.parse(
      JSON.stringify(page)
        .replace('https://example.org/a#1', 'https://example.org/tmp')
        .replace('https://example.org/b', 'https://example.org/a#1')
        .replace('https://example.org/tmp', 'https://example.org/b'),
    );
    const swapLinks = receipt([
      {
        links: [
          { old: 'https://example.org/a#1', new: 'https://example.org/b' },
          { old: 'https://example.org/b', new: 'https://example.org/a#1' },
        ],
      },
    ]);
    expect(uncompared(swappedAB, compared, swapLinks)).toHaveLength(2);
    expect(problems('bio/x', swappedAB, compared, swapLinks)[0]).toContain('new comparison');

    // Reviewer example 2: two sentences with A replaced by B and C (one old to two new) must stay open.
    const bothA = changed('https://example.org/b', 'https://example.org/a#1');
    const bothAAnswers = readerText(bothA).map(({ id }) => ({ ...ok, id }));
    const bothARecord = check(check(undefined, sol, { page: bothA, answers: bothAAnswers }), neon, {
      page: bothA,
      answers: bothAAnswers,
    });
    const splitBC = structuredClone(bothA) as any;
    splitBC.chapters[0].paragraphs[0].evidence = splitBC.chapters[0].paragraphs[0].evidence.replace(
      'https://example.org/a#1',
      'https://example.org/b',
    );
    splitBC.chapters[0].paragraphs[1].evidence = splitBC.chapters[0].paragraphs[1].evidence.replace(
      'https://example.org/a#1',
      'https://example.org/c',
    );
    const splitLinks = receipt([
      {
        links: [
          { old: 'https://example.org/a#1', new: 'https://example.org/b' },
          { old: 'https://example.org/a#1', new: 'https://example.org/c' },
        ],
      },
    ]);
    expect(uncompared(splitBC, bothARecord, splitLinks)).toHaveLength(2);
    const splitProblems = problems('bio/x', splitBC, bothARecord, splitLinks);
    expect(splitProblems.length).toBeGreaterThanOrEqual(2);
    expect(splitProblems[0]).toContain('new comparison');
    expect(splitProblems[0]).not.toContain('\n');
  });

  // Defect class: merged-links — two old addresses merged into one new address are credited instead of asking for a new comparison.
  it('gives no credit when two old addresses map to one new address and says why in one plain line', () => {
    const mergedBoth = JSON.parse(
      JSON.stringify(page)
        .replace('https://example.org/a#1', 'https://example.org/c')
        .replace('https://example.org/b', 'https://example.org/c'),
    );
    const links = receipt([
      {
        links: [
          { old: 'https://example.org/a#1', new: 'https://example.org/c' },
          { old: 'https://example.org/b', new: 'https://example.org/c' },
        ],
      },
    ]);
    expect(uncompared(mergedBoth, compared, links)).toHaveLength(2);
    expect(order('bio/x', mergedBoth, compared, 'RULES', [], links).match(/^- \[/gm)).toHaveLength(2);
    const found = problems('bio/x', mergedBoth, compared, links);
    expect(found.length).toBeGreaterThanOrEqual(2);
    expect(found[0]).toContain('new comparison');
    expect(found[0]).not.toContain('\n');
    expect(found.join('\n')).toContain('2 sentence(s)');
  });

  // Defect class: record-refresh — addCheck drops a repaired sentence's compared id when recording a later answer.
  it('keeps a repaired sentence recognised after addCheck records a later answer', () => {
    const repairedAndEdited = JSON.parse(
      JSON.stringify(page)
        .replace('https://example.org/a#1', 'https://example.org/a-repaired')
        .replace('три дні', 'чотири дні'),
    );
    const links = receipt([
      { links: [{ old: 'https://example.org/a#1', new: 'https://example.org/a-repaired' }] },
    ]);
    const askedText = order('bio/x', repairedAndEdited, compared, 'RULES', [], links);
    expect(askedText).not.toContain('a-repaired');
    const asked = [...askedText.matchAll(/^- \[([0-9a-f]+)\]/gm)].map(([, id]) => ({ ...ok, id }));
    expect(asked.length).toBeGreaterThan(0);

    const refreshed = addCheck(compared, {
      page: repairedAndEdited,
      answers: asked,
      checker: sol,
      wrote: [opus],
      date: '2026-12-25',
      repairs: links,
    });
    expect(uncompared(repairedAndEdited, refreshed, links)).toEqual([]);
    expect(problems('bio/x', repairedAndEdited, refreshed, links)).toEqual([]);
    // Without the receipt the repaired sentence still is not credited as newly answered.
    expect(uncompared(repairedAndEdited, refreshed, undefined)).toHaveLength(1);
  });

  // Defect class: publication-readers — callers that omit the repairs argument miss the page's receipt on disk.
  it('loads the page receipt from the same tree when callers omit repairs', async () => {
    const repaired = changed('https://example.org/a#1', 'https://example.org/a-repaired');
    const links = receipt([
      { links: [{ old: 'https://example.org/a#1', new: 'https://example.org/a-repaired' }] },
    ]);
    await withIsolatedScript(
      (root) => {
        mkdirSync(join(root, 'site/src/data/bio/entries/x'), { recursive: true });
        writeFileSync(join(root, 'site/src/data/bio/entries/x/entry.json'), JSON.stringify(repaired));
        mkdirSync(join(root, 'plans/link-repairs/bio'), { recursive: true });
        writeFileSync(join(root, 'plans/link-repairs/bio/x.json'), JSON.stringify(links));
      },
      (mod) => {
        const loaded = mod.loadPage('bio/x');
        expect(mod.problems('bio/x', loaded, compared)).toEqual([]);
        expect(mod.uncompared(loaded, compared)).toEqual([]);
        expect(mod.order('bio/x', loaded, compared, 'RULES')).not.toMatch(/^- \[/m);
        const refreshed = mod.addCheck(compared, {
          page: loaded,
          answers: [],
          checker: sol,
          wrote: [opus],
          date: '2026-12-25',
        });
        expect(mod.problems('bio/x', loaded, refreshed)).toEqual([]);
        expect(mod.uncompared(loaded, refreshed, undefined)).toHaveLength(1);
      },
    );
  });

  // Defect class: historical-receipt-selection — automatic receipt loading uses the checkout receipt for a historical loadPage() result or an unknown-origin page.
  it('uses the receipt from the commit loadPage read and gives no credit to unknown-origin pages', async () => {
    const pageB = changed('https://example.org/a#1', 'https://example.org/b');
    const links = receipt([
      { links: [{ old: 'https://example.org/a#1', new: 'https://example.org/b' }] },
    ]);
    let olderSha = '';
    let headSha = '';
    await withIsolatedScript(
      (root) => {
        const git = (...args: string[]) =>
          execFileSync(
            'git',
            ['-c', 'user.name=test', '-c', 'user.email=test@example.invalid', ...args],
            { cwd: root, encoding: 'utf8' },
          ).trim();
        git('init', '-q');
        mkdirSync(join(root, 'site/src/data/bio/entries/x'), { recursive: true });
        mkdirSync(join(root, 'site/src/data/source-checks/bio'), { recursive: true });
        mkdirSync(join(root, 'plans/link-repairs/bio'), { recursive: true });

        // Commit 1: older page links to B without a receipt.
        writeFileSync(join(root, 'site/src/data/bio/entries/x/entry.json'), JSON.stringify(pageB));
        git('add', '.');
        git('commit', '-m', 'older page with B');
        olderSha = git('rev-parse', 'HEAD');

        // Commit 2: later edition links to A and is compared.
        writeFileSync(join(root, 'site/src/data/bio/entries/x/entry.json'), JSON.stringify(page));
        writeFileSync(join(root, 'site/src/data/source-checks/bio/x.json'), JSON.stringify(compared));
        git('add', '.');
        git('commit', '-m', 'compared page with A');

        // Commit 3 (checkout): repairs A to B with a receipt.
        writeFileSync(join(root, 'site/src/data/bio/entries/x/entry.json'), JSON.stringify(pageB));
        writeFileSync(join(root, 'plans/link-repairs/bio/x.json'), JSON.stringify(links));
        git('add', '.');
        git('commit', '-m', 'repair A to B with receipt');
        headSha = git('rev-parse', 'HEAD');
      },
      (mod) => {
        const record = mod.loadRecord('bio/x');
        const older = mod.loadPage('bio/x', olderSha);
        const checkout = mod.loadPage('bio/x');
        const atHead = mod.loadPage('bio/x', headSha);
        const checkoutReceipt = mod.loadRepairs('bio/x');

        // Older page has no receipt in its commit; automatic loading must leave its sentence open.
        expect(mod.uncompared(older, record)).toHaveLength(1);
        expect(mod.problems('bio/x', older, record).join('\n')).toContain('1 sentence(s)');
        expect(mod.order('bio/x', older, record, 'RULES')).toMatch(/^- \[\w+\]/m);
        const refreshedOlder = mod.addCheck(record, {
          page: older,
          answers: [],
          checker: sol,
          wrote: [opus],
          date: '2026-12-25',
        });
        expect(mod.uncompared(older, refreshedOlder)).toHaveLength(1);

        // Checkout and head commit both have the receipt and clear.
        expect(mod.uncompared(checkout, record)).toEqual([]);
        expect(mod.problems('bio/x', checkout, record)).toEqual([]);
        expect(mod.order('bio/x', checkout, record, 'RULES')).not.toMatch(/^- \[/m);
        expect(mod.uncompared(atHead, record)).toEqual([]);

        // An explicit caller-supplied receipt always wins.
        expect(mod.uncompared(older, record, checkoutReceipt)).toEqual([]);
        expect(mod.problems('bio/x', older, record, checkoutReceipt)).toEqual([]);
        expect(mod.order('bio/x', older, record, 'RULES', [], checkoutReceipt)).not.toMatch(/^- \[/m);
        expect(mod.uncompared(checkout, record, undefined)).toHaveLength(1);

        // A page object of unknown origin gets no automatic credit.
        const unknown = structuredClone(checkout);
        expect(mod.uncompared(unknown, record)).toHaveLength(1);
        expect(mod.problems('bio/x', unknown, record).join('\n')).toContain('1 sentence(s)');
        expect(mod.order('bio/x', unknown, record, 'RULES')).toMatch(/^- \[\w+\]/m);
        expect(mod.problems('bio/x', unknown, record, checkoutReceipt)).toEqual([]);
      },
    );
  });

  // Defect class: mixed-address-reversal — a sentence compared with both A and B stays open when A is repaired to B, without touching other sentences, and closes on addCheck.
  it('keeps a mixed A+B -> B+B sentence open without touching other sentences and closes it on addCheck', () => {
    const mixed = structuredClone(page) as any;
    mixed.chapters[0].paragraphs[0].evidence =
      '<strong>1. <a href="https://example.org/a#1">Лист короля, с. 190</a> (<a href="https://example.org/b">архів</a>).</strong>';
    mixed.sources[1].body = [
      '<p><strong>961.</strong> <a href="https://example.org/a#1">Лев Диякон</a>. Він писав про князя.</p>',
    ];
    const mixedAnswers = readerText(mixed).map(({ id }) => ({ ...ok, id }));
    const mixedRecord = check(check(undefined, sol, { page: mixed, answers: mixedAnswers }), neon, {
      page: mixed,
      answers: mixedAnswers,
    });
    const repairedMixed = JSON.parse(
      JSON.stringify(mixed).replaceAll('https://example.org/a#1', 'https://example.org/b'),
    );
    const links = receipt([
      { links: [{ old: 'https://example.org/a#1', new: 'https://example.org/b' }] },
    ]);

    const open = uncompared(repairedMixed, mixedRecord, links);
    expect(open).toHaveLength(1);
    expect(open[0].text).toContain('Лист короля, с. 190');
    const found = problems('bio/x', repairedMixed, mixedRecord, links);
    expect(found).toHaveLength(1);
    expect(found[0]).toContain('1 sentence(s)');
    const askedText = order('bio/x', repairedMixed, mixedRecord, 'RULES', [], links);
    const asked = [...askedText.matchAll(/^- \[([0-9a-f]+)\]/gm)].map(([, id]) => id);
    expect(asked).toEqual([open[0].id]);

    const closed = addCheck(mixedRecord, {
      page: repairedMixed,
      answers: [{ ...ok, id: asked[0] }],
      checker: sol,
      wrote: [opus],
      date: '2026-12-25',
      repairs: links,
    });
    expect(uncompared(repairedMixed, closed, links)).toEqual([]);
    expect(problems('bio/x', repairedMixed, closed, links)).toEqual([]);
    expect(order('bio/x', repairedMixed, closed, 'RULES', [], links)).not.toMatch(/^- \[/m);
  });

  // Defect class: receipt-utf8 — invalid UTF-8 bytes in a receipt file or git blob are silently decoded instead of rejected.
  it('treats invalid UTF-8 bytes in a receipt as unreadable from both disk and git', async () => {
    const repaired = changed('https://example.org/a#1', 'https://example.org/a-repaired');
    const badUtf8 = Buffer.concat([
      Buffer.from(
        '{"schema":"link-repairs.v1","page":"bio/x","repairs":[{"links":[{"old":"https://example.org/a#1","new":"https://example.org/a-repaired","reason":"bad ',
        'utf8',
      ),
      Buffer.from([0xff, 0xfe]),
      Buffer.from(' bytes"}]}]}', 'utf8'),
    ]);
    await withIsolatedScript(
      (root) => {
        mkdirSync(join(root, 'site/src/data/bio/entries/x'), { recursive: true });
        writeFileSync(join(root, 'site/src/data/bio/entries/x/entry.json'), JSON.stringify(repaired));
        mkdirSync(join(root, 'plans/link-repairs/bio'), { recursive: true });
        writeFileSync(join(root, 'plans/link-repairs/bio/x.json'), badUtf8);
        execFileSync('git', ['init'], { cwd: root, stdio: 'ignore' });
        execFileSync('git', ['add', 'plans/link-repairs/bio/x.json'], { cwd: root, stdio: 'ignore' });
        execFileSync(
          'git',
          ['-c', 'user.name=test', '-c', 'user.email=test@example.invalid', 'commit', '-m', 'bad utf8'],
          { cwd: root, stdio: 'ignore' },
        );
      },
      (mod) => {
        const fromDisk = mod.loadRepairs('bio/x');
        const fromGit = mod.loadRepairs('bio/x', 'HEAD');
        expect(fromDisk).toBeInstanceOf(Error);
        expect(fromGit).toBeInstanceOf(Error);
        const loaded = mod.loadPage('bio/x');
        const found = mod.problems('bio/x', loaded, compared);
        expect(found.length).toBeGreaterThanOrEqual(2);
        expect(found[0]).toContain('unreadable');
        expect(found[0]).not.toContain('\n');
        expect(found.join('\n')).toContain('1 sentence(s)');
      },
    );
  });
});

describe('text repairs', () => {
  const run = { task: 'compare-x', sha256: 'e'.repeat(64) };
  type Pair = [string, string];
  const item = ([old, to]: Pair) => ({
    old,
    new: to,
    point: 'Лист каже інше',
    reading: run,
    ...(to && { authority: 'Лист короля, с. 190', comparison: run }),
  });
  const entry = (pairs: Pair[], step = 0, more: Record<string, unknown> = {}) => ({
    date: '2026-12-26',
    before_sha256: `${step}`.repeat(64),
    after_sha256: `${step + 1}`.repeat(64),
    sentences: pairs.map(item),
    ...more,
  });
  const texts = (pairs: Pair[], overrides: Record<string, unknown> = {}) => [
    undefined,
    { schema: 'text-repairs.v1', page: 'bio/x', repairs: [entry(pairs)], ...overrides },
  ];
  /** The record of a page that two companies compared. */
  const recordOf = (one: object) => {
    const answers = readerText(one).map(({ id }) => ({ ...ok, id }));
    const more = { page: one, answers };
    return check(check(undefined, sol, more), neon, more);
  };
  const edited = (one: object, from: string, to: string) => {
    const text = JSON.stringify(one);
    expect(text).toContain(from);
    return JSON.parse(text.replace(from, to));
  };
  /** The page with one chapter of these paragraphs. */
  const chapter = (...paragraphs: string[]) => ({
    ...page,
    chapters: [
      { number: 'I', title: 'Поводи', paragraphs: paragraphs.map((text, i) => ({ n: i + 1, text: [text] })) },
    ],
  });
  const [old, now] = ['Це було 1528 р. восени.', 'Це було 1528 р. навесні.'];
  const repaired = () => changed('восени', 'навесні');

  // Defect class: the record stays unchanged, so a repaired sentence, the one after it, its note and its title stay open.
  it.each([
    ['one sentence', 'восени', 'навесні', old, now],
    ['a sentence that becomes two', 'восени.', 'навесні. Хан приїхав сам.', old, `${now} Хан приїхав сам.`],
    ['a sentence before another', 'Прибув ', 'Приїхав ', 'Прибув гонець від царевича.', 'Приїхав гонець від царевича.'],
    ['a note with its number and address', 'с. 190</a>', 'с. 19</a>', '1. Лист короля, с. 190.', '1. Лист короля, с. 19.'],
    ['a stop of the journey', 'Канів', 'Львів', '1527 · Канів', '1527 · Львів'],
    ['a sentence taken out', ' Це було 1528 р. восени.', '', old, ''],
  ] as const)('counts the comparison that the receipt names for %s', (_, from, to, was, is) => {
    const page = changed(from, to);
    expect(uncompared(page, compared, [undefined, undefined])).not.toEqual([]);
    expect(uncompared(page, compared, texts([[was, is]]))).toEqual([]);
    expect(problems('bio/x', page, compared, texts([[was, is]]))).toEqual([]);
  });

  // Defect class: words on both sides of an unchanged link are repaired, and the place of the link is lost.
  it('counts a repair on both sides of a link', () => {
    const before = structuredClone(page) as any;
    before.sources[0].body = [
      '<p id="e4">4. Це було <a href="https://example.org/c">у 1528</a> р. восени.</p>',
    ];
    const after = edited(edited(before, 'Це було <a', 'Це сталось <a'), '</a> р. восени', '</a> р. навесні');
    const receipt = texts([['4. Це було у 1528 р. восени.', '4. Це сталось у 1528 р. навесні.']]);
    expect(problems('bio/x', after, recordOf(before), receipt)).toEqual([]);
  });

  // Defect class: a repair is taken back also in an unchanged passage that holds its new words, and the title is asked again.
  it('leaves an unchanged paragraph alone that holds the new words inside a longer sentence', () => {
    const before = chapter('Він приїхав.', 'Хан сказав: Він прибув.');
    const after = edited(before, 'Він приїхав.', 'Він прибув.');
    const receipt = texts([['Він приїхав.', 'Він прибув.']]);
    expect(problems('bio/x', after, recordOf(before), receipt)).toEqual([]);
    // Also when they are a whole sentence there, before or after the repaired one.
    const three = chapter('Хан чекав. Він прибув.', 'Він приїхав.', 'Гонець спав. Він прибув.');
    const again = edited(three, 'Він приїхав.', 'Він прибув.');
    expect(problems('bio/x', again, recordOf(three), receipt)).toEqual([]);
  });

  // Defect class: a stop whose date has a point of its own gets another town back.
  it('takes back the town of a stop with two parts in its date', () => {
    const before = edited(page, '"date":"1527"', '"date":"Полон · 1527"');
    const approx = edited(before, '"approx":false', '"approx":true');
    const receipt = (more: string) => texts([[`Полон · 1527 · Канів${more}`, `Полон · 1527 · Львів${more}`]]);
    expect(problems('bio/x', edited(before, 'Канів', 'Львів'), recordOf(before), receipt(''))).toEqual([]);
    const label = receipt(' · Місце приблизне');
    expect(problems('bio/x', edited(approx, 'Канів', 'Львів'), recordOf(approx), label)).toEqual([]);
  });

  // Defect class: a deleted first sentence is put into every paragraph, because each of them begins after nothing.
  it('puts a deleted sentence only into the paragraph where it stood', () => {
    const before = chapter('Хан чекав. Гонець мовчав.', 'Минула доба. Хан поїхав. Усі спали.');
    const after = edited(before, 'Минула доба. ', '');
    expect(problems('bio/x', after, recordOf(before), texts([['Минула доба.', '']]))).toEqual([]);
    const both = edited(after, 'Хан поїхав. ', '');
    const receipt = texts([
      ['Хан поїхав.', ''],
      ['Минула доба.', ''],
    ]);
    expect(problems('bio/x', both, recordOf(before), receipt)).toEqual([]);
  });

  // Defect class: with a receipt for one sentence, another changed sentence of the page or the passage passes too.
  it.each([
    ['Хан чекав', 'Хан довго чекав', 'Хан довго чекав'],
    ['Прибув ', 'Приїхав ', 'Приїхав гонець'],
  ])('asks for a sentence that the receipt does not list: %s', (from, to, text) => {
    const more = JSON.parse(JSON.stringify(repaired()).replace(from, to));
    const [found, ...others] = problems('bio/x', more, compared, texts([[old, now]]));
    expect(others).toEqual([]);
    expect(found).toContain(text);
  });

  // Defect class: the words of a listed sentence are changed somewhere else, and that unlisted change passes.
  it.each([
    [
      'inside a longer sentence',
      chapter('Хан сказав: Він приїхав.'),
      ['Він приїхав.', 'Він прибув.'],
      ['Він приїхав.', 'Він прибув.'],
      'Хан сказав: Він прибув.',
    ],
    [
      'after an abbreviation, where no sentence begins',
      chapter('Літопис, упоряд. Він приїхав.'),
      ['Він приїхав.', 'Він прибув.'],
      ['Він приїхав.', 'Він прибув.'],
      'Він прибув.',
    ],
    [
      'in the text, for a note with its number',
      chapter('Він згадав Лист короля, с. 190.'),
      ['с. 190.', 'с. 19.'],
      ['1. Лист короля, с. 190.', '1. Лист короля, с. 19.'],
      'Він згадав Лист короля, с. 19.',
    ],
    [
      'in a second place',
      chapter('Він приїхав.', 'Хан чекав. Він приїхав.'),
      ['Він приїхав."', 'Він прибув."'],
      ['Він приїхав.', 'Він прибув.'],
      'Він прибув.',
    ],
    [
      'in a heading',
      chapter('Хан чекав.'),
      ['"Поводи"', '"Привід"'],
      ['Поводи', 'Привід'],
      'Привід',
    ],
  ] as const)('asks for the words of the receipt %s', (_, before, [from, to], pair, text) => {
    const after = edited(before, from, to);
    const found = problems('bio/x', after, recordOf(before), texts([[...pair]]));
    expect(found.join('\n')).toContain(text);
  });

  // Defect class: a receipt that does not describe this page gives credit for the part that fits.
  it.each([
    ['changed', ['Хан утік.', 'Хан зник.']],
    ['deleted', ['Хан утік.', '']],
  ] as const)('gives no credit when a sentence that it lists as %s never stood there', (_, pair) => {
    const found = problems('bio/x', repaired(), compared, texts([[old, now], [...pair]]));
    expect(found.join('\n')).toContain(now);
  });

  // Defect class: a sentence that stood twice is deleted once, and the receipt cannot say where.
  it('asks again when a deleted sentence still stands somewhere else', () => {
    const before = chapter('Хан чекав. Він приїхав.', 'Гонець спав. Він приїхав.');
    const after = edited(before, 'Хан чекав. Він приїхав.', 'Хан чекав.');
    expect(problems('bio/x', after, recordOf(before), texts([['Він приїхав.', '']]))).not.toEqual([]);
  });

  // Defect class: a receipt that the publisher's parse_text_repairs refuses gives credit here.
  const twelve = Array.from({ length: 12 }, (_, i): Pair => [`Хан ${i} чекав.`, `Хан ${i} спав.`]);
  const without = (name: string) => ({ repairs: [{ ...entry([[old, now]]), [name]: undefined }] });
  const listed = (more: object) => ({ repairs: [entry([], 0, { sentences: [{ ...item([old, now]), ...more }] })] });
  it.each([
    ['another page', { page: 'bio/y' }, 'is for bio/y'],
    ['another schema', { schema: 'link-repairs.v1' }, 'needs the schema'],
    ['a further field', { note: 'x' }, 'unknown fields'],
    ['no entry', { repairs: [] }, 'no entry'],
    ['no sentence', { repairs: [entry([])] }, 'entry 1'],
    ['12 sentences', { repairs: [entry([[old, now], ...twelve])] }, 'entry 1'],
    ['a sentence listed twice', { repairs: [entry([[old, now], [old, 'Інше.']])] }, 'entry 1'],
    ['no date', without('date'), 'entry 1'],
    ['an impossible date', { repairs: [entry([[old, now]], 0, { date: '2026-02-30' })] }, 'entry 1'],
    ['a future date', { repairs: [entry([[old, now]], 0, { date: '9999-01-01' })] }, 'entry 1'],
    ['no digest before', without('before_sha256'), 'entry 1'],
    ['no digest after', without('after_sha256'), 'entry 1'],
    ['equal digests', { repairs: [entry([[old, now]], 0, { after_sha256: '0'.repeat(64) })] }, 'entry 1'],
    ['a broken chain', { repairs: [entry([[old, now]]), entry([['Він.', 'Хан.']], 2)] }, 'entry 2'],
    [
      'dates out of order',
      { repairs: [entry([[old, now]]), entry([['Він.', 'Хан.']], 1, { date: '2026-12-25' })] },
      'entry 2',
    ],
    ['no comparison', listed({ comparison: undefined }), 'entry 1'],
    ['a bad task', listed({ comparison: { ...run, task: 'bad task with spaces' } }), 'entry 1'],
    ['a bad digest of a run', listed({ comparison: { ...run, sha256: 'not-a-sha' } }), 'entry 1'],
    ['no reading', listed({ reading: undefined }), 'entry 1'],
    ['no point', listed({ point: undefined }), 'entry 1'],
    ['no authority', listed({ authority: ' ' }), 'entry 1'],
    ['a sentence that stays', listed({ old: now }), 'entry 1'],
    ['a sign for the direction of writing', listed({ new: `\u202e${now}` }), 'entry 1'],
    ['two old sentences in one', listed({ old: `Він прибув. ${old}` }), 'entry 1'],
    ['four new sentences for one', listed({ new: `${now} Раз. Два. Три.` }), 'entry 1'],
  ])('gives no credit to a receipt with %s', (_, overrides, reason) => {
    const receipt = JSON.parse(JSON.stringify(texts([[old, now]], overrides)[1]));
    const found = problems('bio/x', repaired(), compared, [undefined, receipt]);
    expect(found[0]).toContain(reason);
    expect(found[1]).toContain('sentence(s) are new, changed or moved');
  });

  // Defect class: a lesson takes the receipt that is only for lives.
  it('gives no credit to the receipt of a lesson', () => {
    const receipt = texts([[old, now]], { page: 'hist/x' });
    const found = problems('hist/x', repaired(), { ...compared, page: 'hist/x' }, receipt);
    expect(found[0]).toContain('only for a life');
  });

  // Defect class: a second repair, or a link repair between two, breaks the way back to the compared sentence.
  it('follows repairs of the same sentence and a link repair between them', () => {
    const last = 'Це було 1528 р. влітку.';
    const receipt = (step: number) =>
      texts([], { repairs: [entry([[old, now]]), entry([[now, last]], step)] })[1];
    const after = changed('восени', 'влітку');
    expect(problems('bio/x', after, compared, [undefined, receipt(1)])).toEqual([]);
    const links = {
      schema: 'link-repairs.v1',
      page: 'bio/x',
      repairs: [
        {
          before_sha256: '1'.repeat(64),
          after_sha256: '2'.repeat(64),
          links: [{ old: 'https://example.org/b', new: 'https://example.org/c' }],
        },
      ],
    };
    const moved = edited(after, 'https://example.org/b', 'https://example.org/c');
    expect(problems('bio/x', moved, compared, [links, receipt(2)])).toEqual([]);
  });

  // Defect class: callers that omit the receipts miss the one on disk, or take one that the publisher would not read.
  it('reads the receipt from the disk only for a page in before-check.json, and refuses a field that stands twice', async () => {
    const receipt = JSON.stringify(texts([[old, now]])[1]);
    const write = (root: string, file: string, text: string) => {
      mkdirSync(dirname(join(root, file)), { recursive: true });
      writeFileSync(join(root, file), text);
    };
    await withIsolatedScript(
      (root) => {
        write(root, 'site/src/data/bio/entries/x/entry.json', JSON.stringify(repaired()));
        write(root, 'plans/text-repairs/bio/x.json', receipt);
      },
      (mod, root) => {
        const found = () => mod.problems('bio/x', mod.loadPage('bio/x'), compared).join('\n');
        const waiting = 'plans/teacher-reads/before-check.json';
        expect(found()).toContain('sentence(s) are new');
        write(root, waiting, '{"bio/y": "x"}');
        expect(found()).toContain('sentence(s) are new');
        write(root, waiting, '{"bio/x": "x"}');
        expect(found()).toBe('');
        write(root, 'plans/text-repairs/bio/x.json', receipt.replace('{', '{"page":"bio/y",'));
        expect(found()).toContain('a field stands twice');
      },
    );
  });
});
