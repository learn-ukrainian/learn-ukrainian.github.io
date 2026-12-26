// @vitest-environment node
// Guards the hidden history section: a draft that leaks into the catalogue, lessons
// out of the order of time, and a page whose text moved away from the approved page.
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import type { AstroComponentFactory } from 'astro/runtime/server/index.js';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import HistoryLessonComponent from '../../src/trail-post/history/HistoryLesson.astro';
import { filesFor, loadPublished } from '../../src/trail-post/history/catalog';
import { parsePage } from '../../src/trail-post/history/convert';
import { firstDifference } from '../../src/trail-post/history/proof';
import { lessonFrom, page } from '../helpers/history-lesson';

const HistoryLesson = HistoryLessonComponent as AstroComponentFactory;
const lesson = { ...lessonFrom(page), slug: 'wall', href: '/hist/wall/' };
const announced = {
  published: true,
  whats_new: { published: '2026-12-23T00:00:00Z', en_title: 'Wall', uk: 'Стіна', en: 'Wall' },
};

describe('catalogue of history lessons', () => {
  let folder = '';
  beforeEach(() => {
    folder = mkdtempSync(join(tmpdir(), 'history-lessons-'));
  });
  afterEach(() => rmSync(folder, { recursive: true }));
  const save = (slug: string, data: object) => {
    mkdirSync(join(folder, slug));
    writeFileSync(join(folder, slug, 'lesson.json'), JSON.stringify(data));
  };

  it('keeps an unpublished lesson out of the section and its links', () => {
    save('draft', { ...lesson, year: 1100 });
    save('later', { ...lesson, ...announced, year: 1240 });
    save('early', { ...lesson, ...announced, year: -3900 });
    const lessons = loadPublished(folder);
    expect(lessons.map(({ slug }) => slug)).toEqual(['early', 'later']);
    expect(lessons.map(({ next }) => next?.href)).toEqual(['/hist/later/', undefined]);
  });

  it('keeps the address of the eras free', () => {
    save('era', { ...lesson, ...announced });
    expect(() => loadPublished(folder)).toThrow(/Invalid lesson slug: era/);
  });

  it('refuses to publish a lesson without its announcement', () => {
    save('wall', { ...lesson, published: true });
    expect(() => loadPublished(folder)).toThrow(/announcement/);
  });
});

describe('page of a history lesson', () => {
  it.each([
    [1500, 'front.webp 760w, front@2x.webp 1500w'],
    [1920, 'front.webp 760w, front@2x.webp 1600w'],
    [600, null],
  ] as const)(
    'avoids forcing a large or duplicate cover on a 2x phone (original %i px)',
    async (width, candidates) => {
      const cover = { file: 'front', width, height: 900, alt: 'Photo' };
      const container = await AstroContainer.create();
      const html = await container.renderToString(HistoryLesson, {
        props: { lesson: { ...lesson, cover } },
      });
      const image = parsePage(html).querySelector('.front img');
      expect(image?.getAttribute('src')).toBe('front.webp');
      expect(image?.getAttribute('srcset')).toBe(candidates);
      // At 2x, the phone slot fits in 760 pixels and the desktop slot needs the larger file.
      expect(image?.getAttribute('sizes')).toBe(
        candidates ? '(max-width: 760px) 360px, 486px' : null,
      );
    },
  );

  it('reads exactly like the approved page', async () => {
    const container = await AstroContainer.create();
    const html = await container.renderToString(HistoryLesson, { props: { lesson } });
    expect(firstDifference(page, html)).toBeUndefined();
    for (const file of filesFor(lesson)) expect(html).toContain(file);
    // A wide screen shows the headings of the first row only, so that row has both.
    const first = html.slice(html.indexOf('>1018<'), html.indexOf('>1019<'));
    for (const head of ['Тут', 'У світі']) expect(first).toContain('>' + head + '</b>');
    // The comparison itself must see a changed stress mark and a moved sentence.
    expect(firstDifference(page, html.replace('на́пис', 'напис'))).toBeDefined();
    const moved = page.replace('слова на стіні', 'на стіні слова');
    expect(moved).not.toBe(page);
    expect(firstDifference(moved, html)).toBeDefined();
  });
});
