// @vitest-environment node
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import type { AstroComponentFactory } from 'astro/runtime/server/index.js';
import { expect, test, vi } from 'vitest';
import PageVersion from '../../src/trail-post/PageVersion.astro';
import TrailPostShell from '../../src/trail-post/shell/TrailPostShell.astro';

const planted = vi.hoisted(() => new Map<string, string>());
vi.mock('node:fs', async (load) => {
  const fs = await load<typeof import('node:fs')>();
  const readFileSync = (file: string, ...rest: []) => planted.get(file) ?? fs.readFileSync(file, ...rest);
  return { ...fs, readFileSync, default: { ...fs, readFileSync } };
});

async function render(path: string) {
  const container = await AstroContainer.create();
  return container.renderToString(TrailPostShell as AstroComponentFactory, {
    request: new Request('https://example.org' + path),
    props: { section: { name: 'History', href: '/hist/' }, title: 'Test' },
  });
}

test('a public lesson without a record fails the build with its page name', async () => {
  await expect(render('/hist/missing-lesson/')).rejects.toThrow('hist/missing-lesson');
});

test('the edition stays outside the teacher reading and off navigation pages', async () => {
  const html = await render('/hist/baturyn-1708/');
  expect(html.split('</main>')[1]).toContain('data-page-version');
  expect(html.split('</main>')[0]).not.toContain('data-page-version');
  for (const path of ['/hist/', '/hist/era/early/', '/bio/', '/whats-new/']) {
    expect(await render(path)).not.toContain('data-page-version');
  }
});

const proof = { head: 'b'.repeat(40), sha256: 'c'.repeat(64), inputs_sha256: 'd'.repeat(64) };
const edition = (n: number, version: string, more = {}) => ({
  version, date: '2026-12-27', change: 'A test edition.', sha256: String(n).repeat(64), ...more,
});
const former = (n: number, version: string, more = {}) => edition(n, version, { state: 'former', ...more });

async function footer(page: string, selected: object, kept: object[] = []) {
  planted.set(`page-versions/${page}/index.json`, JSON.stringify({ schema: 'page-versions.v1', page, selected, kept }));
  const container = await AstroContainer.create();
  const html = await container.renderToString(PageVersion as AstroComponentFactory, { props: { page } });
  return /(?:Version|Версія) (.+?) ·/.exec(html)?.[1];
}

test.each([
  ['a first edition', 'a1/lesson-98', edition(1, '0.9'), [], '1.0'],
  ['a first edition beside a text that was never public', 'a1/lesson-98', edition(1, '0.9'), [edition(2, '0.9', { state: 'waiting' })], '1.0'],
  ['a first edition that came back', 'a1/lesson-98', edition(1, '0.9'), [former(2, '1.1', { proof })], '1.0'],
  ['a first edition with its own proof', 'a1/lesson-98', edition(1, '1.0', { proof }), [], '1.0'],
  ['a correction', 'a1/lesson-98', edition(2, '1.1', { proof }), [former(1, '1.0')], '1.1'],
  ['a draft', 'a1/lesson-98', edition(2, 'draft of 1.1'), [former(1, '1.0')], 'draft of 1.1'],
  ['a second unproved text', 'a1/lesson-98', edition(2, '0.9'), [former(1, '0.9')], '0.9'],
  ['an unproved text from before the first proof', 'a1/lesson-98', edition(1, '0.9'), [former(2, '1.0', { proof })], '0.9'],
  ['a life with open steps', 'bio/test-life', edition(1, '0.9'), [], '0.9'],
  ['a history lesson with open steps', 'hist/test-lesson', edition(1, '0.9'), [], '0.9'],
])('the footer never claims more or less than the publisher accepted: %s', async (_, page, selected, kept, shown) => {
  expect(await footer(page, selected, kept)).toBe(shown);
});

test.each([
  ['a lesson', 'a1/lesson-98', edition(1, '1.0'), []],
  ['a correction of a lesson', 'a1/lesson-98', edition(2, '1.1'), [former(1, '1.0')]],
  ['a former correction of a lesson', 'a1/lesson-98', edition(3, '1.2', { proof }), [former(2, '1.1')]],
  ['a waiting edition of a lesson', 'a1/lesson-98', edition(2, '0.9'), [edition(1, '1.0', { state: 'waiting' })]],
  ['a former edition of a life', 'bio/test-life', edition(2, '1.1', { proof }), [former(1, '1.0')]],
])('a number without its proof stops the build: %s', async (_, page, selected, kept) => {
  await expect(footer(page, selected, kept)).rejects.toThrow(page);
});
