// @vitest-environment node
/**
 * Guards against reintroducing `/readings/` links into Trail Post navigation or
 * the biography index header while `/readings/` is being replaced by the Trail Post
 * anthology (#14078), and against misplacing the `/bio/` menu item once `/readings/`
 * is absent.
 *
 * Defect classes covered:
 * - trail_post_menu_reintroduces_retired_readings_or_misplaces_bio
 * - trail_post_rendered_pages_link_to_retired_readings_or_drop_bio_menu_position
 */

import { afterAll, describe, expect, test } from 'vitest';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import BioIndex from '../../src/pages/bio/index.astro';
import BioPerson from '../../src/pages/bio/[person].astro';
import TrailPostA1Frame from '../../src/trail-post/frame/TrailPostA1Frame.astro';
import {
  buildTrailPostFooterLinks,
  buildTrailPostHeaderLinks,
  buildTrailPostMenuDestinations,
} from '../../src/trail-post/frame/route-scope';
import { loadPublished } from '../../src/trail-post/bio/catalog';
import { CHROME_STRINGS } from '../../src/lib/i18n/chrome';

const windows: Window[] = [];

function parseHtml(html: string) {
  const window = new Window();
  windows.push(window);
  window.document.write(html);
  return window.document;
}

function isReadingsHref(href: string): boolean {
  const pathname = href.startsWith('http://') || href.startsWith('https://')
    ? new URL(href).pathname
    : href.split(/[?#]/, 1)[0];
  return pathname === '/readings' || pathname.startsWith('/readings/');
}

function expectSectionsBetweenLexiconAndSearch(hrefs: string[], surface: string) {
  const lexiconIdx = hrefs.indexOf('/lexicon/');
  const histIdx = hrefs.indexOf('/hist/');
  const bioIdx = hrefs.indexOf('/bio/');
  const searchIdx = hrefs.indexOf('/search/');
  expect(lexiconIdx, `${surface} missing /lexicon/`).toBeGreaterThanOrEqual(0);
  expect(histIdx, `${surface} missing /hist/`).toBe(lexiconIdx + 1);
  expect(bioIdx, `${surface} missing /bio/`).toBe(histIdx + 1);
  expect(searchIdx, `${surface} missing /search/ right after /bio/`).toBe(bioIdx + 1);
}

afterAll(async () => {
  await Promise.all(windows.map((window) => window.happyDOM.abort()));
});

describe('Trail Post navigation omits retired /readings/ links (#14078)', () => {
  test('route-scope omits /readings/ and places /hist/ and /bio/ between /lexicon/ and /search/ (defect class: trail_post_menu_reintroduces_retired_readings_or_misplaces_bio)', () => {
    const bioStoryMenu = buildTrailPostMenuDestinations('/bio/danylo-romanovych/');
    const bioStoryHrefs = bioStoryMenu.map((item) => item.href);

    expect(bioStoryHrefs.filter(isReadingsHref)).toEqual([]);
    expectSectionsBetweenLexiconAndSearch(bioStoryHrefs, 'buildTrailPostMenuDestinations(/bio/danylo-romanovych/)');

    const bioItem = bioStoryMenu.find((item) => item.href === '/bio/');
    expect(bioItem).toMatchObject({
      href: '/bio/',
      uk: CHROME_STRINGS.uk['level.bio.name'],
      en: CHROME_STRINGS.en['level.bio.name'],
      active: true,
    });

    const a1Menu = buildTrailPostMenuDestinations('/a1-v1/');
    expect(a1Menu.find((item) => item.href === '/bio/')?.active).toBe(false);

    expect(buildTrailPostHeaderLinks('/a1-v1/').map((item) => item.href).filter(isReadingsHref)).toEqual([]);
    expect(buildTrailPostFooterLinks('/bio/').map((item) => item.href).filter(isReadingsHref)).toEqual([]);
  });

  test('rendered /bio/, /bio/<person>/, and TrailPostA1Frame omit /readings/ everywhere and keep Біографії in place (defect class: trail_post_rendered_pages_link_to_retired_readings_or_drop_bio_menu_position)', async () => {
    const container = await AstroContainer.create();
    const danylo = loadPublished().find((story) => story.slug === 'danylo-romanovych');
    expect(danylo, 'expected published danylo-romanovych biography').toBeDefined();

    const bioIndexDoc = parseHtml(
      await container.renderToString(BioIndex as any, {
        request: new Request('https://example.org/bio/'),
      }),
    );
    const bioIndexHrefs = [...bioIndexDoc.querySelectorAll('a[href]')].map((a) => a.getAttribute('href') ?? '');
    expect(bioIndexHrefs.filter(isReadingsHref), '/bio/ linked to /readings/').toEqual([]);
    const headerToolsHrefs = [...bioIndexDoc.querySelectorAll('header.mast .tools > a[href]')].map(
      (a) => a.getAttribute('href') ?? '',
    );
    expect(headerToolsHrefs).toContain('/search/');
    expect(headerToolsHrefs.filter(isReadingsHref)).toEqual([]);

    const bioIndexMenuLinks = [...bioIndexDoc.querySelectorAll('.site-menu nav a[href]')];
    expectSectionsBetweenLexiconAndSearch(
      bioIndexMenuLinks.map((a) => a.getAttribute('href') ?? ''),
      '/bio/ .site-menu',
    );
    const bioIndexMenuBio = bioIndexMenuLinks.find((a) => a.getAttribute('href') === '/bio/');
    expect(bioIndexMenuBio?.textContent?.trim()).toBe(CHROME_STRINGS.uk['level.bio.name']);
    expect(bioIndexMenuBio?.getAttribute('aria-current')).toBe('page');

    const danyloDoc = parseHtml(
      await container.renderToString(BioPerson as any, {
        props: { story: danylo },
        request: new Request('https://example.org/bio/danylo-romanovych/'),
      }),
    );
    const danyloHrefs = [...danyloDoc.querySelectorAll('a[href]')].map((a) => a.getAttribute('href') ?? '');
    expect(danyloHrefs.filter(isReadingsHref), '/bio/danylo-romanovych/ linked to /readings/').toEqual([]);
    const danyloMenuLinks = [...danyloDoc.querySelectorAll('.site-menu nav a[href]')];
    expectSectionsBetweenLexiconAndSearch(
      danyloMenuLinks.map((a) => a.getAttribute('href') ?? ''),
      '/bio/danylo-romanovych/ .site-menu',
    );
    expect(
      danyloMenuLinks.find((a) => a.getAttribute('href') === '/bio/')?.getAttribute('aria-current'),
    ).toBe('page');

    const a1FrameDoc = parseHtml(
      await container.renderToString(TrailPostA1Frame as any, {
        props: { title: 'A1', currentPath: '/a1-v1/' },
        request: new Request('https://example.org/a1-v1/'),
      }),
    );
    const a1FrameHrefs = [...a1FrameDoc.querySelectorAll('a[href]')].map((a) => a.getAttribute('href') ?? '');
    expect(a1FrameHrefs.filter(isReadingsHref), 'TrailPostA1Frame linked to /readings/').toEqual([]);
    expectSectionsBetweenLexiconAndSearch(
      [...a1FrameDoc.querySelectorAll('.tp-menu-panel a[href]')].map((a) => a.getAttribute('href') ?? ''),
      'TrailPostA1Frame .tp-menu-panel',
    );
  });
});
