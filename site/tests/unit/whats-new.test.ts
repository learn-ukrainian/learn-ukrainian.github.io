// @vitest-environment node
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import sharp from 'sharp';
import { test, expect, vi } from 'vitest';
import original from '../../src/data/bio/entries/danylo-romanovych/entry.json';
import notices from '../../src/data/whats-new.json';
import * as catalog from '../../src/trail-post/bio/catalog';
import { units } from '../../src/trail-post/a1/course';
import { loadPublished as loadHistory } from '../../src/trail-post/history/catalog';
import { loadNews } from '../../src/trail-post/news';
import { GET, renderAtom } from '../../src/pages/whats-new/atom.xml';
import {
  GET as portrait,
  getStaticPaths,
} from '../../src/pages/whats-new/portrait/[...story].webp';

const { loadPublished } = catalog;
const noLessons = { a1: [], history: [] };
const note = original.whats_new;
const collection = notices.find((item) => item.id === 'collection-bio')!;

test('news portraits keep the upper part of a tall opening and never enlarge a small source', async () => {
  const paths = getStaticPaths();
  expect(paths.map(({ params }) => params.story).sort()).toEqual(
    loadNews()
      .filter((item) => item.opening)
      .map((item) => item.id)
      .sort(),
  );
  // A 400×1000 opening leaves 500 pixels outside the frame. The first row
  // should come from y=120 (24% of the excess), inside the red band.
  const tall = await sharp({
    create: { width: 400, height: 1000, channels: 3, background: 'blue' },
  })
    .composite([
      {
        input: { create: { width: 400, height: 40, channels: 3, background: 'red' } },
        top: 100,
        left: 0,
      },
    ])
    .webp()
    .toBuffer();
  const small = await sharp({
    create: { width: 160, height: 200, channels: 3, background: 'green' },
  })
    .webp()
    .toBuffer();
  const read = vi
    .spyOn(catalog, 'readPicture')
    .mockReturnValueOnce(tall)
    .mockReturnValueOnce(small);
  try {
    const render = async () => {
      const response = await portrait(paths[0]);
      return sharp(await response.arrayBuffer());
    };
    const framed = await render();
    expect(await framed.metadata()).toMatchObject({ format: 'webp', width: 240, height: 300 });
    const [red, , blue] = await framed.raw().toBuffer();
    expect(red).toBeGreaterThan(blue);
    const thumbnail = await render();
    expect(await thumbnail.metadata()).toMatchObject({ width: 160, height: 200 });
  } finally {
    read.mockRestore();
  }
});

test('publishing a draft requires both translations and reports the broken slug and field at catalog build', () => {
  const root = mkdtempSync(join(tmpdir(), 'news-'));
  const save = (published: boolean, whats_new: unknown) =>
    writeFileSync(
      join(root, 'future', 'entry.json'),
      JSON.stringify({ ...original, person: 999, published, whats_new }),
    );
  const read = () => loadPublished(root, { order: [999] });
  try {
    mkdirSync(join(root, 'future'));
    save(false, note);
    expect(loadNews(read(), [], noLessons)).toEqual([]);
    save(true, undefined);
    expect(read).toThrow(/future:.*whats_new/s);
    for (const field of ['uk', 'en', 'en_title']) {
      for (const invalid of [undefined, ' \t ', 'bad\u0000xml']) {
        save(true, { ...note, [field]: invalid });
        expect(read).toThrow(new RegExp('future:.*whats_new[.]' + field, 's'));
      }
    }
    save(true, note);
    expect(loadNews(read(), [], noLessons)).toMatchObject([
      { id: 'bio-999', href: '/bio/future/', ...note },
    ]);
  } finally {
    rmSync(root, { recursive: true });
  }
});

test('feed order uses publication instants, collection precedence and stable IDs without reordering the reader', () => {
  const stories = loadPublished();
  const order = stories.map((s) => s.person);
  const items = loadNews(stories);
  expect(stories.map((s) => s.person)).toEqual(order);
  expect(
    items
      .filter((i) => i.kind === 'biography')
      .map((i) => i.id)
      .sort(),
  ).toEqual(order.map((n) => 'bio-' + n).sort());
  expect(
    items
      .filter((i) => ['bio-76', 'bio-165', 'collection-bio', 'bio-10'].includes(i.id))
      .map((i) => i.id),
  ).toEqual(['bio-76', 'bio-165', 'collection-bio', 'bio-10']);

  const section = {
    ...collection,
    id: 'course-z',
    kind: 'section',
    href: '/a2/',
    published: '2026-12-18T16:48:52+02:00',
  };
  const correction = {
    ...section,
    href: undefined,
    id: 'change',
    person: 10,
    kind: 'correction',
    updated: '2026-12-20T01:00:00Z',
  };
  const sorted = loadNews(
    stories.filter((s) => s.person === 10),
    [section, correction, collection],
    noLessons,
  );
  expect(sorted.map((i) => i.id)).toEqual(['collection-bio', 'bio-10', 'change', 'course-z']);
  expect(sorted[2].href).toBe('/bio/danylo-romanovych/');
  expect(renderAtom(sorted)).toContain('<updated>2026-12-20T01:00:00.000Z</updated>');
});

test('extras cannot launch a life twice, link a draft or private track, collide or claim invalid dates', () => {
  const lives = loadPublished();
  for (const invalid of [
    { id: 'bio-999' },
    { kind: 'biography' },
    { href: '/bio/ivan-franko/' },
    { href: '/c2/' },
    { href: '/a1-v1/' },
    { href: 'https://example.org/' },
    { href: '/a2/../' },
    { kind: 'correction', person: 999, href: undefined },
    { kind: 'correction', person: 10 },
    { published: '2026-12-18T12:00:00' },
    { published: '2026-02-30T00:00:00Z' },
    { updated: '2026-12-18T14:48:51Z' },
    { uk_title: ' ' },
  ])
    expect(() => loadNews(lives, [{ ...collection, ...invalid }])).toThrow();
  expect(() => loadNews(lives, [collection, collection])).toThrow(/Duplicate/);
});

test('Atom prevents XML injection into either title or XHTML summary and declares its media type', () => {
  const special = '<x> & "quotes" ]]>';
  const atom = renderAtom(
    loadNews(
      [],
      [{ ...collection, uk_title: special, en_title: special, uk: special, en: special }],
    ),
  );
  expect(atom.match(/&lt;x&gt; &amp; "quotes" \]\]&gt;/g)).toHaveLength(4);
  expect(GET().headers.get('Content-Type')).toBe('application/atom+xml; charset=utf-8');
});

test('a newly opened A1 lesson reaches Atom once and keeps its first date across edits and waiting versions', () => {
  const versions = mkdtempSync(join(tmpdir(), 'news-versions-'));
  const page = 'a1/lesson-08';
  const lesson = {
    number: 8,
    title: 'An invented lesson',
    description: 'Write your name. Read it aloud.',
    sounds: {},
  };
  const read = () => loadNews([], [], { a1: [lesson], history: [], versions });
  const first = { version: '1.0', date: '2026-12-20' };
  const save = (selected: typeof first, kept: object[]) =>
    writeFileSync(join(versions, page, 'index.json'), JSON.stringify({ page, selected, kept }));
  try {
    mkdirSync(join(versions, page), { recursive: true });
    save(first, []);
    const items = read();
    expect(items).toMatchObject([
      {
        href: '/a1/lesson-08/',
        published: '2026-12-20T00:00:00Z',
        en_title: expect.stringContaining(lesson.title),
        en: 'Write your name.',
        uk: expect.stringMatching(/\p{Script=Cyrillic}/u),
      },
    ]);
    expect(renderAtom(items)).toContain('/a1/lesson-08/');
    save({ version: '1.1', date: '2026-12-22' }, [
      { ...first, state: 'former' },
      { version: '1.0', date: '2026-12-18', state: 'waiting' },
    ]);
    expect(read()).toEqual(items);
    save(first, [{ version: '0.9', date: '2026-12-19', state: 'former' }]);
    expect(read()[0].published).toBe('2026-12-19T00:00:00Z');
    save({ version: '1.1', date: '2026-12-22' }, [{ ...first, state: 'waiting' }]);
    expect(read).toThrow(/missing first published edition/);
  } finally {
    rmSync(versions, { recursive: true });
  }
});

test('the public news and Atom include each open lesson once, without drafts, old A1 or lost collections', () => {
  const items = loadNews();
  const atom = renderAtom(items);
  const links = items.map((item) => item.href);
  const lessons = [
    ...units.flatMap((unit) => unit.lessons.flatMap(({ href }) => (href ? [href] : []))),
    ...loadHistory().map(({ href }) => href),
  ];
  expect(links.filter((href) => /^\/(?:a1|hist)\/.+/.test(href)).sort()).toEqual(lessons.sort());
  for (const href of lessons) expect(atom.split(href + '"')).toHaveLength(2);
  expect(atom).not.toContain('/a1-v1/');
  expect(
    items
      .filter((item) => item.kind === 'collection')
      .map((item) => item.id)
      .sort(),
  ).toEqual(
    notices
      .filter((item) => item.kind === 'collection')
      .map((item) => item.id)
      .sort(),
  );
});
