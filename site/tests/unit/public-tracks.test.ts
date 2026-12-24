// @vitest-environment node

import { mkdtempSync, mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { afterAll, describe, expect, test, vi } from 'vitest';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import Home from '../../src/pages/index.astro';
import CourseLayout from '../../src/layouts/CourseLayout.astro';
import { CHROME_STRINGS } from '../../src/lib/i18n/chrome';
import astroConfig from '../../astro.config.mjs';
import {
  ALL_TRACK_IDS,
  HIDDEN_TRACK_IDS,
  PUBLIC_TRACK_IDS,
  buildHiddenTrackRedirects,
  getHiddenTrackIds,
  getPublicTrackIdsByFamily,
  isHiddenTrackPath,
} from '../../src/lib/public-tracks';

// Fixture-own A1 publication state so live arc changes cannot make this suite drift.
vi.mock('../../src/data/arc-a1.json', async () => ({
  default: (await import('../fixtures/arc-a1/unpublished.json')).default,
}));

const windows: Window[] = [];

function parseHtml(html: string) {
  const window = new Window();
  windows.push(window);
  window.document.write(html);
  return window.document;
}

afterAll(async () => {
  await Promise.all(windows.map((window) => window.happyDOM.abort()));
});

describe('public track visibility (#13937)', () => {
  test('home page links only public tracks and exposes no hidden or planned-seminar track (defect class: hidden_track_leaked_on_home_page)', async () => {
    const container = await AstroContainer.create();
    const doc = parseHtml(await container.renderToString(Home as any));
    const hrefs = [...doc.querySelectorAll('a[href]')].map((a) => a.getAttribute('href') ?? '');

    for (const hidden of HIDDEN_TRACK_IDS) {
      const leaking = hrefs.filter((href) => isHiddenTrackPath(href, [hidden]));
      expect(leaking, `home page leaked link to hidden track ${hidden}`).toEqual([]);
    }

    for (const id of PUBLIC_TRACK_IDS) {
      expect(hrefs, `home page missing public track /${id}/`).toContain(`/${id}/`);
    }
    for (const surface of ['/practice/', '/lexicon/']) {
      expect(hrefs, `home page missing public surface ${surface}`).toContain(surface);
    }
    expect(hrefs, 'home page must not link retired /readings/ surface').not.toContain('/readings/');

    // No unlinked planned track rows or hidden-track mentions on the home page.
    const mapItems = [...doc.querySelectorAll('.track-inventory-grid li')];
    expect(mapItems.length).toBeGreaterThan(0);
    for (const li of mapItems) {
      expect(li.querySelector('a.track-link')).not.toBeNull();
    }
    const visibleText = doc.body.textContent ?? '';
    expect(visibleText).not.toMatch(/\b(C1|C2|ISTORIO|LIT-ESSAY|LIT-DRAMA|OES|RUTH|B2-PRO|C1-PRO)\b/);
    expect(visibleText).not.toMatch(/Planned seminar|Запланований семінар/i);

    // #13931 / #13928: only History and Biographies appear in the seminar map; Folk is hidden.
    expect(doc.querySelector('.track-inventory-grid a.track-link[href="/folk/"]')).toBeNull();
    for (const seminarId of ['hist', 'bio']) {
      const row = doc.querySelector(`.track-inventory-grid a.track-link[href="/${seminarId}/"]`);
      expect(row, `home page missing seminar link /${seminarId}/`).not.toBeNull();
      const meta = row!.querySelector('.track-meta');
      expect(meta, `seminar /${seminarId}/ missing .track-meta`).not.toBeNull();
      const status = 'status.available';
      expect(meta!.querySelector('[data-loc="en"]')?.textContent).toBe(CHROME_STRINGS.en[status]);
      expect(meta!.querySelector('[data-loc="uk"]')?.textContent).toBe(CHROME_STRINGS.uk[status]);
      expect(meta!.textContent, `seminar /${seminarId}/ must not display module count or Preview`).not.toMatch(
        /\d|modules|модулів|Preview|Анонс/i,
      );
    }
  });

  test('desktop, mobile and footer menus link no hidden track (defect class: hidden_track_linked_in_navigation_menus)', async () => {
    const container = await AstroContainer.create();
    const doc = parseHtml(
      await container.renderToString(CourseLayout as any, {
        props: { title: 'Course', currentPath: '/' },
      }),
    );

    for (const selector of [
      'header nav[aria-label="Primary"]',
      'header nav[aria-label="Mobile primary"]',
      'footer.lu-footer',
    ]) {
      const containerEl = doc.querySelector(selector);
      expect(containerEl, selector).not.toBeNull();
      const hrefs = [...containerEl!.querySelectorAll('a[href]')].map((a) => a.getAttribute('href') ?? '');
      const hiddenHrefs = hrefs.filter((href) => isHiddenTrackPath(href));
      expect(hiddenHrefs, `${selector} leaked hidden track links`).toEqual([]);
      expect(hrefs, `${selector} must not link retired /readings/ surface`).not.toContain('/readings/');
    }
  });

  test('astro.config.mjs wires hidden-track redirects and single-list restoration reverses them (defect class: hidden_track_missing_redirect_or_single_list_drift)', () => {
    // Partition check: every known track is either public or hidden, never both.
    expect(new Set([...PUBLIC_TRACK_IDS, ...HIDDEN_TRACK_IDS]).size).toBe(ALL_TRACK_IDS.length);
    for (const id of PUBLIC_TRACK_IDS) {
      expect(HIDDEN_TRACK_IDS).not.toContain(id);
    }

    // Hidden tracks get a redirect. Folk has a notice for readers following old links.
    const configRedirects = (astroConfig.redirects ?? {}) as Record<string, string>;
    for (const id of HIDDEN_TRACK_IDS) {
      const destination = id === 'folk' ? '/folk-stories/' : '/';
      expect(configRedirects[`/${id}`], `wrong redirect for /${id}`).toBe(destination);
    }
    for (const id of PUBLIC_TRACK_IDS) {
      expect(configRedirects[`/${id}`], `astro.config.mjs must not redirect public track /${id}`).toBeUndefined();
    }

    const fixtureRoot = mkdtempSync(join(tmpdir(), 'lu-public-tracks-'));
    try {
      mkdirSync(join(fixtureRoot, 'c1'), { recursive: true });
      writeFileSync(join(fixtureRoot, 'c1', 'index.mdx'), '---\ntitle: C1\n---\n');
      writeFileSync(join(fixtureRoot, 'c1', 'lesson-one.mdx'), '---\ntitle: L1\n---\n');
      mkdirSync(join(fixtureRoot, 'lit-drama'), { recursive: true });
      writeFileSync(join(fixtureRoot, 'lit-drama', 'index.mdx'), '---\ntitle: Drama\n---\n');

      const redirects = buildHiddenTrackRedirects(fixtureRoot);
      for (const id of HIDDEN_TRACK_IDS) {
        expect(redirects[`/${id}`], `missing redirect for /${id}`).toBe('/');
        expect(isHiddenTrackPath(`https://learn-ukrainian.github.io/${id}/`)).toBe(true);
      }
      expect(redirects['/c1/lesson-one']).toBe('/');
      expect(isHiddenTrackPath('https://learn-ukrainian.github.io/c1/lesson-one/')).toBe(true);

      for (const id of PUBLIC_TRACK_IDS) {
        expect(redirects[`/${id}`], `public track /${id} must not redirect`).toBeUndefined();
        expect(isHiddenTrackPath(`https://learn-ukrainian.github.io/${id}/`)).toBe(false);
      }

      // Single-list restoration: adding 'c1' to the list removes its redirects and un-hides it.
      const withC1 = [...PUBLIC_TRACK_IDS, 'c1'];
      expect(getPublicTrackIdsByFamily('core', withC1)).toContain('c1');
      expect(getHiddenTrackIds(withC1)).not.toContain('c1');
      const restoredRedirects = buildHiddenTrackRedirects(fixtureRoot, withC1);
      expect(restoredRedirects['/c1']).toBeUndefined();
      expect(restoredRedirects['/c1/lesson-one']).toBeUndefined();
    } finally {
      rmSync(fixtureRoot, { recursive: true, force: true });
    }
  });

  test('dynamic route generator and search index omit hidden track landings and lessons (defect class: hidden_track_emitted_in_routes_or_search_index)', async () => {
    vi.resetModules();
    vi.doMock('astro:content', () => ({
      getCollection: async (name: string) => {
        if (name === 'readings') return [];
        return [
          { id: 'a1-v1/index.mdx', data: { title: 'A1' } },
          { id: 'a2/index.mdx', data: { title: 'A2' } },
          { id: 'hist/index.mdx', data: { title: 'Hist' } },
          { id: 'folk/index.mdx', data: { title: 'Folk' } },
          { id: 'folk/sample-lesson.mdx', data: { title: 'Sample Folk Lesson' } },
          { id: 'c1/index.mdx', data: { title: 'C1' } },
          { id: 'c1/academic-style.mdx', data: { title: 'Academic Style' } },
          { id: 'istorio/index.mdx', data: { title: 'Istorio' } },
          { id: 'lit-drama/index.mdx', data: { title: 'Lit Drama' } },
        ];
      },
      render: async () => ({ Content: undefined }),
    }));

    try {
      const slugRoute = (await import('../../src/pages/[...slug].astro')) as unknown as {
        default: Parameters<AstroContainer['renderToString']>[0];
        getStaticPaths: () => Promise<Array<{ params: { slug: string } }>>;
      };
      const paths = await slugRoute.getStaticPaths();
      const slugs = paths.map((entry) => entry.params.slug);

      for (const hidden of HIDDEN_TRACK_IDS) {
        expect(slugs.filter((slug: string) => isHiddenTrackPath(`/${slug}/`, [hidden]))).toEqual([]);
      }
      expect(slugs).toContain('a2');
      // File routes serve the history section, as they do the biographies.
      expect(slugs).not.toContain('hist');
      expect(slugs).not.toContain('folk');
      expect(slugs).not.toContain('folk/sample-lesson');

      const container = await AstroContainer.create();
      const html = await container.renderToString(slugRoute.default as any, {
        props: { kind: 'search' },
        request: new Request('https://example.org/search/'),
      });
      const doc = parseHtml(html);
      const rawJson = doc.querySelector('[data-search-items]')?.textContent ?? '[]';
      const items = JSON.parse(rawJson) as Array<{ href: string; track: string }>;
      const hiddenSearchItems = items.filter((item) => isHiddenTrackPath(item.href));
      expect(hiddenSearchItems).toEqual([]);
      expect(items.some((item) => item.href === '/hist/')).toBe(true);
      expect(items.some((item) => item.href === '/folk/')).toBe(false);
    } finally {
      vi.doUnmock('astro:content');
      vi.resetModules();
    }
  });
});
