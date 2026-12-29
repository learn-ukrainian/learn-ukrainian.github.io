// @vitest-environment node
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import type { AstroComponentFactory } from 'astro/runtime/server/index.js';
import { Window } from 'happy-dom';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import CourseLayout from '../../src/layouts/CourseLayout.astro';
import TrailPostA1Frame from '../../src/trail-post/frame/TrailPostA1Frame.astro';
import TrailPostShell from '../../src/trail-post/shell/TrailPostShell.astro';
import { CHROME_STRINGS } from '../../src/lib/i18n/chrome';

type Layout = [string, AstroComponentFactory, Record<string, unknown>];
const layouts: Layout[] = [
  ['course', CourseLayout as AstroComponentFactory, { title: 'Lesson' }],
  ['A1', TrailPostA1Frame as AstroComponentFactory, { title: 'Lesson', isCourse: true }],
  ['story', TrailPostShell as AstroComponentFactory, { title: 'Story', section: { name: 'Story', href: '/bio/' } }],
];

let win: Window;
const load = vi.fn<(url: string) => Promise<unknown>>();

beforeEach(() => {
  vi.useFakeTimers();
  win = new Window({ url: 'https://example.test/' });
  load.mockReset();
  load.mockRejectedValue(new TypeError('failed import'));
});
afterEach(() => {
  win.happyDOM.abort();
  vi.useRealTimers();
});

async function render(layout: Layout = layouts[0]) {
  const container = await AstroContainer.create();
  const page = win.document;
  page.documentElement.innerHTML = await container.renderToString(layout[1], { props: layout[2] });
  const script = page.head.querySelector('script[data-activity-retry]');
  page.body.innerHTML = '<main></main>';
  // Use the actual inline script, substituting only the browser's module loader.
  if (script) new Function('window', 'document', 'load', script.textContent!.replace('import(', 'load('))(win, page, load);
  class Island extends win.HTMLElement {
    importWithRetry(url: string) { return load(url); }
  }
  win.customElements.define('astro-island', Island);
  await Promise.resolve();
  return () => {
    const island = page.createElement('astro-island') as Island;
    island.setAttribute('ssr', '');
    island.setAttribute('component-url', '/_astro/Quiz.js');
    page.querySelector('main')!.append(island);
    return island;
  };
}

test.each(layouts)('%s layout loses a failed import when the browser reconnects', async (...layout) => {
  const add = await render(layout);
  const island = add();
  load.mockRejectedValueOnce(new TypeError()).mockResolvedValueOnce('loaded');
  const result = island.importWithRetry('/_astro/Quiz.js');
  await Promise.resolve();
  win.dispatchEvent(new win.Event('online'));
  await expect(result).resolves.toBe('loaded');
  expect(load).toHaveBeenCalledTimes(2);
  expect(load.mock.calls[1][0]).not.toBe(load.mock.calls[0][0]);
  island.removeAttribute('ssr');
  island.dispatchEvent(new win.Event('astro:hydrate'));
  await vi.runAllTimersAsync();
  expect(win.document.querySelector('[role=status]')).toBeNull();
});

test('a permanently missing module stops retrying and announces one localized reload action', async () => {
  const add = await render();
  const first = add();
  const second = add();
  first.setAttribute('props', JSON.stringify({ isUkrainian: [0, true] }));
  const imports = [first, second].map(island => island.importWithRetry('/_astro/Quiz.js').catch(() => {
    island.dispatchEvent(new win.Event('astro:hydration-error', { bubbles: true }));
  }));
  await vi.runAllTimersAsync();
  await Promise.all(imports);
  const count = load.mock.calls.length;
  expect(count).toBeGreaterThan(2);
  expect(count).toBeLessThanOrEqual(10);
  win.dispatchEvent(new win.Event('online'));
  expect(load).toHaveBeenCalledTimes(count);
  expect(win.document.querySelectorAll('[role=status]')).toHaveLength(1);
  const button = win.document.querySelector('button')!;
  expect(button.textContent).toBe(CHROME_STRINGS.uk['practice.retry']);
  expect(button.closest('[lang]')?.getAttribute('lang')).toBe('uk');
  expect(win.document.querySelectorAll('button')).toHaveLength(1);
});

test('a stalled import must not announce a confirmed failure or start an unseen exercise', async () => {
  const add = await render();
  const visible = add();
  visible.setAttribute('client', 'visible');
  const stalled = add();
  load.mockReturnValueOnce(new Promise(() => {}));
  void stalled.importWithRetry('/_astro/Quiz.js');
  await vi.runAllTimersAsync();
  expect(win.document.querySelectorAll('[role=status]')).toHaveLength(1);
  expect(win.document.querySelector('[role=status]')!.textContent).toBe(CHROME_STRINGS.en['practice.loading']);
  expect(load).toHaveBeenCalledTimes(1);
  stalled.removeAttribute('ssr');
  stalled.dispatchEvent(new win.Event('astro:hydrate'));
  expect(win.document.querySelector('[role=status]')).toBeNull();
});

test('offline retries must preserve an attempt for the next reconnect', async () => {
  const add = await render();
  const island = add();
  vi.spyOn(win.navigator, 'onLine', 'get').mockReturnValue(false);
  const result = island.importWithRetry('/_astro/Quiz.js').catch(() => null);
  await vi.runAllTimersAsync();
  expect(load).toHaveBeenCalledTimes(1);
  load.mockResolvedValue('loaded');
  vi.spyOn(win.navigator, 'onLine', 'get').mockReturnValue(true);
  win.dispatchEvent(new win.Event('online'));
  await expect(result).resolves.toBe('loaded');
  island.dispatchEvent(new win.Event('astro:hydrate'));
  expect(win.document.querySelector('[role=status]')).toBeNull();
});

test('a late rejection must replace the loading message without a second live region', async () => {
  const add = await render();
  const island = add();
  const online = vi.spyOn(win.navigator, 'onLine', 'get').mockReturnValue(false);
  const result = island.importWithRetry('/_astro/Quiz.js').catch(() => {
    island.dispatchEvent(new win.Event('astro:hydration-error', { bubbles: true }));
  });
  await vi.runAllTimersAsync();
  const status = win.document.querySelector('[role=status]')!;
  expect(status.textContent).toBe(CHROME_STRINGS.en['practice.loading']);
  online.mockReturnValue(true);
  win.dispatchEvent(new win.Event('online'));
  await vi.runAllTimersAsync();
  await result;
  expect(win.document.querySelectorAll('[role=status]')).toHaveLength(1);
  expect(status.textContent).toBe('Couldn’t load.');
});

test('a removed exercise must not restart alongside a surviving failure or duplicate the practice fallback', async () => {
  const add = await render();
  const removed = add();
  const live = add();
  const practice = add();
  const mount = win.document.createElement('div');
  practice.before(mount);
  mount.append(practice);
  mount.setAttribute('data-lexicon-practice-island', '');
  const imports = [removed, live, practice].map(island => island.importWithRetry('/_astro/Quiz.js').then(() => {
    island.removeAttribute('ssr');
    island.dispatchEvent(new win.Event('astro:hydrate'));
  }, () => {
    island.dispatchEvent(new win.Event('astro:hydration-error', { bubbles: true }));
  }));
  await Promise.resolve();
  removed.remove();
  load.mockResolvedValue('loaded');
  win.dispatchEvent(new win.Event('online'));
  await vi.runAllTimersAsync();
  await Promise.all(imports);
  expect(load).toHaveBeenCalledTimes(4);
  expect(win.document.querySelector('[role=status]')).toBeNull();
});
