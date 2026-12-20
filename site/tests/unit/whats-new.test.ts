// @vitest-environment node
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test, expect } from 'vitest';
import original from '../../src/data/bio/entries/danylo-romanovych/entry.json';
import notices from '../../src/data/whats-new.json';
import { loadPublished } from '../../src/trail-post/bio/catalog';
import { loadNews } from '../../src/trail-post/news';
import { GET, renderAtom } from '../../src/pages/whats-new/atom.xml';

const note = original.whats_new;
const collection = notices.find((item) => item.id === 'collection-bio')!;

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
    expect(loadNews(read(), [])).toEqual([]);
    save(true, undefined);
    expect(read).toThrow(/future:.*whats_new/s);
    for (const field of ['uk', 'en', 'en_title']) {
      for (const invalid of [undefined, ' \t ', 'bad\u0000xml']) {
        save(true, { ...note, [field]: invalid });
        expect(read).toThrow(new RegExp('future:.*whats_new[.]' + field, 's'));
      }
    }
    save(true, note);
    expect(loadNews(read(), [])).toMatchObject([{ id: 'bio-999', href: '/bio/future/', ...note }]);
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
