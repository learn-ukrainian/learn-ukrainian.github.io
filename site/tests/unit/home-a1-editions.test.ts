// @vitest-environment node

import { afterAll, beforeAll, describe, expect, test } from 'vitest';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window, type Document, type Element } from 'happy-dom';
import Home from '../../src/pages/index.astro';
import CourseLayout from '../../src/layouts/CourseLayout.astro';
import { CHROME_STRINGS } from '../../src/lib/i18n/chrome';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';
import yaml from 'js-yaml';
import { levelEntryHref } from '../../src/lib/a1-entry';

const editions = ['/a1/', '/a1-v1/'];

function expectedA1LessonCounts(): { open: number; total: number } {
  const lessonsDir = fileURLToPath(new URL('../../src/data/a1/lessons', import.meta.url));
  const open = existsSync(lessonsDir)
    ? readdirSync(lessonsDir).filter((name) => /^lesson-\d+$/.test(name) && existsSync(join(lessonsDir, name, 'lesson.ts'))).length
    : 0;
  const tsv = readFileSync(new URL('../../../plans/a1-course/lessons.tsv', import.meta.url), 'utf8').trim().split(/\r?\n/);
  return { open, total: Math.max(0, tsv.length - 1) };
}

const windows: Window[] = [];

function parse(html: string) {
  const window = new Window();
  windows.push(window);
  window.document.write(html);
  return window.document;
}

afterAll(async () => {
  await Promise.all(windows.map((window) => window.happyDOM.abort()));
});

function requireBothEditions(root: Document | Element): void {
  for (const href of editions) {
    expect(root.querySelector(`a[href="${href}"]`), href).not.toBeNull();
  }
}

describe('public A1 edition entry points', () => {
  let home: ReturnType<typeof parse>;

  beforeAll(async () => {
    const container = await AstroContainer.create();
    home = parse(await container.renderToString(Home as any));
  });

  test('home actions start the new A1 course and keep the previous edition one click away', () => {
    const actions = home.querySelector('.home-actions')!;
    requireBothEditions(actions);
    expect(actions.querySelector('.home-primary')?.getAttribute('href')).toBe('/a1/');
    expect(actions.querySelector('a[href="/a1-v1/"]')?.textContent).toContain('Open previous A1');
    expect(home.querySelector('.home-intro')?.textContent).not.toMatch(/archive|архів/);
    expect(home.textContent).not.toContain('in preparation');
  });

  test('Available Now has adjacent, distinctly labelled edition cards in both locales', () => {
    const cards = home.querySelector('.lu-card-grid')!;
    requireBothEditions(cards);
    const current = cards.querySelector('a[href="/a1/"]')!;
    const previous = cards.querySelector('a[href="/a1-v1/"]')!;
    expect(cards.firstElementChild).toBe(current);
    expect(current.nextElementSibling).toBe(previous);
    for (const locale of ['en', 'uk'] as const) {
      expect(current.querySelector(`h3 [data-loc="${locale}"]`)?.textContent)
        .toBe(CHROME_STRINGS[locale]['home.track.a1New']);
      expect(previous.querySelector(`h3 [data-loc="${locale}"]`)?.textContent)
        .toBe(CHROME_STRINGS[locale]['home.track.a1Previous']);
    }
    expect(current.textContent).toContain('Lesson 1');
    expect(previous.textContent).toContain('55');
  });

  test('course ladder links both editions with new A1 first and complete previous course (defect class: homepage_course_ladder_order_or_missing_edition)', () => {
    const ladder = home.querySelector('.track-column')!;
    requireBothEditions(ladder);
    expect(ladder.querySelector('a')?.getAttribute('href')).toBe('/a1/');
    expect(ladder.querySelector('a[href="/a1-v1/"]')?.textContent).toContain('55');
  });

  test('course map shows live open-lesson count for A1, manifest-derived module counts on other core rows, and seminar availability without counts (defect class: homepage_promises_unopened_lessons)', () => {
    // The manifest, not the generated JSON, is the oracle for core ladder counts: a stale stats file must fail here.
    const manifest = yaml.load(
      readFileSync(new URL('../../../curriculum/l2-uk-en/curriculum.yaml', import.meta.url), 'utf8'),
    ) as { levels: Record<string, { modules?: string[] }> };
    const { open, total } = expectedA1LessonCounts();
    const columns = [...home.querySelectorAll('.track-inventory-grid .track-column')];
    expect(columns).toHaveLength(2);
    const coreRows = [...columns[0].querySelectorAll('a.track-link')];
    for (const row of coreRows) {
      const id = row.getAttribute('href')!.replaceAll('/', '');
      const meta = row.querySelector('.track-meta')!.textContent!.trim();
      if (id === 'a1') {
        expect(meta, id).toContain(`${open} of ${total} lessons open`);
      } else {
        expect(meta, id).toMatch(new RegExp(`^${manifest.levels[id].modules!.length}\\s`));
      }
    }
    const seminarRows = new Map(
      [...columns[1].querySelectorAll('a.track-link')].map((row) => [
        row.getAttribute('href')!.replaceAll('/', ''),
        row.querySelector('.track-meta')!,
      ]),
    );
    // #13931 / #13928: only History and Biographies appear in the seminar map; Folk is hidden.
    expect(seminarRows.has('folk')).toBe(false);
    for (const id of ['hist', 'bio']) {
      const metaEl = seminarRows.get(id);
      expect(metaEl, id).toBeDefined();
      const status = 'status.available';
      expect(metaEl!.querySelector('[data-loc="en"]')?.textContent).toBe(CHROME_STRINGS.en[status]);
      expect(metaEl!.querySelector('[data-loc="uk"]')?.textContent).toBe(CHROME_STRINGS.uk[status]);
      expect(metaEl!.textContent, id).not.toMatch(/\d|modules|модулів|Preview|Анонс/i);
    }
  });

  test.each(editions)('desktop and mobile header retain both editions on %s', async (currentPath) => {
    const container = await AstroContainer.create();
    const page = parse(await container.renderToString(CourseLayout as any, {
      props: { title: 'Course', currentPath },
    }));
    // #8730: responsive navigation must not hide the only preference controls.
    const controls = page.querySelector('.lu-header-controls')!;
    expect(controls.closest('.lu-header-inner')).not.toBeNull();
    expect(controls.closest('nav, details')).toBeNull();
    expect([...controls.querySelectorAll('button')].map((button) => [
      button.id, button.getAttribute('type'), button.getAttribute('aria-label'),
    ])).toEqual([
      ['lu-theme-toggle', 'button', 'Toggle dark and light theme'],
      ['lu-locale-toggle', 'button', 'УКР — Switch interface language (English / Ukrainian)'],
    ]);
    expect(page.querySelectorAll('#lu-theme-toggle')).toHaveLength(1);
    expect(page.querySelectorAll('#lu-locale-toggle')).toHaveLength(1);
    expect(controls.previousElementSibling?.getAttribute('aria-label')).toBe('Primary');
    expect(controls.nextElementSibling?.className).toBe('lu-mobile-menu');
    for (const label of ['Primary', 'Mobile primary']) {
      const nav = page.querySelector(`header nav[aria-label="${label}"]`)!;
      requireBothEditions(nav);
      expect(nav.querySelectorAll('a[aria-current="page"]')).toHaveLength(1);
      expect(nav.querySelector('a[aria-current="page"]')?.getAttribute('href')).toBe(currentPath);
      for (const locale of ['en', 'uk'] as const) {
        expect(nav.querySelector(`a[href="/a1/"] [data-loc="${locale}"]`)?.textContent)
          .toBe(CHROME_STRINGS[locale]['nav.a1']);
        expect(nav.querySelector(`a[href="/a1-v1/"] [data-loc="${locale}"]`)?.textContent)
          .toBe(CHROME_STRINGS[locale]['nav.a1Previous']);
      }
    }
    expect(page.querySelector('footer a[href="/a1/"]')).not.toBeNull();
  });

  test('English and Ukrainian cover the same chrome keys', () => {
    expect(Object.keys(CHROME_STRINGS.uk).sort()).toEqual(Object.keys(CHROME_STRINGS.en).sort());
  });

  test('levelEntryHref routes A1 to /a1/ and other levels to their own root (defect class: level_entry_routes_a1_to_previous_edition)', () => {
    expect(levelEntryHref('A1')).toBe('/a1/');
    expect(levelEntryHref('B2')).toBe('/b2/');
  });
});
