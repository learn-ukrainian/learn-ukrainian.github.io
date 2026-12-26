// @vitest-environment node
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import type { AstroComponentFactory } from 'astro/runtime/server/index.js';
import { expect, test } from 'vitest';
import TrailPostShell from '../../src/trail-post/shell/TrailPostShell.astro';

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
