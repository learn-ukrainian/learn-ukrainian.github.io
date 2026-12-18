// @vitest-environment node
import { createHash } from 'node:crypto';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import sharp from 'sharp';
import { expect, test } from 'vitest';
import { buildTimeline, catalog, imagesFor, loadPublished } from '../../src/trail-post/bio/catalog';
import { retired } from '../../src/data/bio/retired.mjs';
import people from '../../src/data/bio/people.json';
import schedule from '../../src/data/bio/timeline.json';
import original from '../../src/data/bio/entries/danylo-romanovych/entry.json';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const root = 'src/data/bio/entries/danylo-romanovych';
const story = storySchema.parse(original);

test('public theme cannot drift from the A1 day, night or no-script palette', () => {
  function tokens(path: string) {
    const source = readFileSync('src/trail-post/' + path, 'utf8');
    return Array.from(source.matchAll(/\[data-trail-post\][^{]*\{([^}]+)\}/g))
      .slice(0, 3)
      .map(([, body]) =>
        Object.fromEntries(
          [...body.matchAll(/(--(?:lu|tp)-[\w-]+):\s*([^;]+);/g)]
            .filter(([, key]) => !key.startsWith('--tp-a1-'))
            .map(([, key, value]) => [key, value]),
        ),
      );
  }
  const shell = tokens('shell/tokens.css');
  const a1 = tokens('frame/trail-post-a1.css');
  expect(shell).toHaveLength(3);
  expect(shell[0]['--tp-serif']).toContain('Georgia');
  expect(shell[1]['--lu-bg']).not.toEqual(shell[0]['--lu-bg']);
  expect(shell[0]).toEqual(a1[0]);
  expect(shell[1]).toEqual(a1[1]);
  expect(shell[2]).toEqual(shell[1]);
  expect(a1[2]).toMatchObject(shell[2]);
});

test('missing, string-valued or retired publication flags cannot create person or image routes', () => {
  const temp = mkdtempSync(join(tmpdir(), 'bio-flags-'));
  try {
    const record = (slug: string, published: unknown) => {
      mkdirSync(join(temp, slug), { recursive: true });
      writeFileSync(join(temp, slug, 'entry.json'), JSON.stringify({ ...original, published }));
    };
    record('entry', false);
    expect(loadPublished(temp)).toEqual([]);
    for (const invalid of ['true', 1, undefined]) {
      record('entry', invalid);
      expect(() => loadPublished(temp)).toThrow(/published/);
    }
    record('entry', true);
    expect(loadPublished(temp).map((e) => e.slug)).toEqual(['entry']);
    record(retired[0], true);
    expect(() => loadPublished(temp)).toThrow(/retired/);
  } finally {
    rmSync(temp, { recursive: true });
  }
});

test('biography text, source links and dictionary indices survive conversion of the approved story', () => {
  validateReferences(story);
  const paragraphs = story.chapters.flatMap((c) => c.paragraphs);
  const prose = paragraphs.map((p) =>
    p.text.map((t) => (typeof t === 'string' ? t : t.label)).join(''),
  );
  // SHA-256 of JSON.stringify([...document.querySelectorAll('.par p')].map(p => p.textContent)) in v3.
  expect(createHash('sha256').update(JSON.stringify(prose)).digest('hex')).toBe(
    'cb71a8a2e7724e131bb99c3ffbd559a5971caea1901856c5fa87ca3dc3b87f96',
  );
  expect(paragraphs).toHaveLength(68);
  expect(story.glossary).toHaveLength(21);
  expect(() => validateReferences({ ...story, glossary: [] })).toThrow(/Missing word/);
  expect(() =>
    validateReferences({ ...story, years: [{ ...story.years[0], paragraph: 999 }] }),
  ).toThrow(/story target/);
  expect(() => validateReferences({ ...story, stops: story.stops.slice(1) })).toThrow(
    /map sequence/,
  );
});

test('photographs retain both display densities and their licence with no oversized originals', async () => {
  const files = imagesFor({ ...story, slug: 'test', published: true, person: 10 });
  expect(files).toHaveLength(8);
  for (const [i, picture] of [story.opening, ...story.pictures].entries()) {
    expect(picture.credit).toMatch(/Public domain|CC BY-SA 4.0/);
    for (const scale of [1, 2]) {
      const file = files[2 * i + scale - 1];
      expect(await sharp(join(root, file)).metadata()).toMatchObject({
        format: 'webp',
        width: scale * picture.width,
        height: scale * picture.height,
      });
    }
  }
});

test('catalog names exclude Latin transcriptions even outside the timeline', () => {
  expect(people.filter(({ name }) => /\p{Script=Latin}/u.test(name))).toEqual([]);
});

test('the checked timeline keeps every person and source exactly once in chronological order', () => {
  const groups = buildTimeline(people, { ...schedule, published: true }, []);
  expect(groups).toHaveLength(6);
  expect(groups.flatMap(({ rows }) => rows)).toHaveLength(395);
  const names = new Map(people.map(({ n, name }) => [n, name]));
  for (const { label, rows } of groups) {
    const expected = schedule.dates
      .filter(({ period }) => period === label)
      .map(({ n, years, source }) => {
        // Use the earliest full year, ignoring ordinal numbers in qualifiers.
        const candidates = years
          .split(/\D+/)
          .map(Number)
          .filter((year) => year >= 100);
        const start = n === 27 ? 1601 : Math.min(...candidates);
        expect(Number.isFinite(start)).toBe(true);
        return { name: names.get(n), years, source, start };
      })
      .sort((a, b) => a.start - b.start);
    expect(rows).toEqual(expected.map(({ name, years, source }) => ({ name, years, source })));
  }
});

test('unverified dates, partial lists and duplicate IDs cannot reach the people timeline', () => {
  const entries = [
    { person: 10, slug: 'one' },
    { person: 417, slug: 'last' },
  ];
  const dates = people
    .map(({ n }) => ({
      n,
      years: 'fixture ' + (1000 + n),
      source: 'https://example.org/' + n,
      checked: true,
      period: n < 100 ? 'A' : 'B',
      tone: n < 100 ? 'pine' : 'indigo',
    }))
    .reverse();
  const timeline = (input: unknown[]) =>
    buildTimeline(people, { published: true, dates: input }, entries);
  expect(people).toHaveLength(395);
  expect(buildTimeline(people, { published: false, dates }, entries)).toEqual([]);
  expect(catalog().periods.length > 0).toBe(schedule.published);
  expect(() => timeline(dates.slice(1))).toThrow(/exactly once/);
  expect(() => timeline([dates[1], ...dates.slice(1)])).toThrow(/exactly once/);
  for (const invalid of [{ checked: false }, { years: '' }, { source: 'no source' }]) {
    expect(() => timeline([{ ...dates[0], ...invalid }, ...dates.slice(1)])).toThrow();
  }
  const groups = timeline(dates);
  expect(groups.map((g) => g.tone)).toEqual(['pine', 'indigo']);
  const rows = groups.flatMap((g) => g.rows);
  expect(rows.map((r) => [r.name, r.years, r.source])).toEqual(
    people.map(({ n, name }) => [name, 'fixture ' + (1000 + n), 'https://example.org/' + n]),
  );
  expect(rows.flatMap((r) => (r.href ? [r.href] : []))).toEqual(['/bio/one/', '/bio/last/']);
});
