// @vitest-environment node
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import { expect, test, vi } from 'vitest';
import Home from '../../src/trail-post/home-b/Home.astro';

const feed = vi.hoisted(() => ({
  lessons: [{ number: 1, title: 'First', href: '/a1/lesson-01/' }],
  releases: ['2026-03-01T00:00:00Z', '2026-02-01T00:00:00Z'],
}));
vi.mock('../../src/trail-post/a1/course', () => ({
  units: [
    {
      scene: 'bird-whistles',
      get lessons() {
        return [...feed.lessons, { number: 3, title: 'Closed' }];
      },
    },
  ],
}));

// Series order and historical chronology are independent of release order.
function stories() {
  return feed.releases.map((published, i) => ({
    slug: 'story-' + i,
    title: 'Story ' + i,
    href: '/hist/story-' + i + '/',
    whats_new: { published, en_title: 'Story ' + i },
    opening: { file: 'portrait' },
    cover: { file: 'landscape' },
  }));
}
vi.mock('../../src/trail-post/bio/catalog', () => ({ loadPublished: stories }));
vi.mock('../../src/trail-post/history/catalog', () => ({ loadPublished: stories }));

test('publishing replaces stale previews without growing the page or linking a closed lesson', async () => {
  const renderer = await AstroContainer.create();
  const window = new Window();
  async function links() {
    const html = await renderer.renderToString(Home);
    const doc = new window.DOMParser().parseFromString(html, 'text/html');
    return Array.from(doc.querySelectorAll('main a'), (a) => a.getAttribute('href'));
  }
  try {
    const before = await links();
    feed.lessons.push({ number: 2, title: 'Next', href: '/a1/lesson-02/' });
    feed.releases.push('2026-04-01T00:00:00+02:00', '2025-12-01T00:00:00Z');
    const after = await links();
    expect(before).toHaveLength(after.length);
    expect(after.filter((url) => url?.startsWith('/a1/lesson-'))).toEqual([
      '/a1/lesson-01/',
      '/a1/lesson-02/',
    ]);
    for (const prefix of ['/bio/', '/hist/']) {
      const rows = (urls: typeof before) =>
        urls.filter((url) => url?.startsWith(prefix + 'story-'));
      expect(rows(before)).toEqual([prefix + 'story-0/', prefix + 'story-1/']);
      expect(rows(after)).toEqual([prefix + 'story-2/', prefix + 'story-0/']);
    }
  } finally {
    await window.happyDOM.abort();
  }
});
