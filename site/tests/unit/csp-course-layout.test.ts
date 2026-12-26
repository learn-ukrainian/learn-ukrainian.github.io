// @vitest-environment node
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window, type HTMLDetailsElement } from 'happy-dom';
import { describe, expect, test } from 'vitest';
import CourseLayout from '../../src/layouts/CourseLayout.astro';

const EXPECTED_MEDIA_SRC =
  "media-src 'self' https://www.buzzsprout.com https://audio.buzzsprout.com https://storage.buzzsprout.com https://e786f826.delivery.rocketcdn.me";

function extractCspDirective(cspContent: string, directive: string): string {
  const part = cspContent
    .split(';')
    .map((segment) => segment.trim())
    .find((segment) => segment.startsWith(`${directive} `));
  if (!part) {
    throw new Error(`Missing CSP directive: ${directive}`);
  }
  return part;
}

describe('CourseLayout CSP & Clickjacking Hardening', () => {
  const layoutPath = resolve(__dirname, '../../src/layouts/CourseLayout.astro');
  const layoutSource = readFileSync(layoutPath, 'utf8');
  const trailPostFramePath = resolve(
    __dirname,
    '../../src/trail-post/frame/TrailPostA1Frame.astro',
  );
  const trailPostFrameSource = readFileSync(trailPostFramePath, 'utf8');

  test('enforces Content-Security-Policy meta tag with required directives', () => {
    expect(layoutSource).toContain('http-equiv="Content-Security-Policy"');

    // Extract CSP content
    const cspMatch = layoutSource.match(/http-equiv="Content-Security-Policy"\s+content="([^"]+)"/);
    expect(cspMatch).not.toBeNull();
    const cspContent = cspMatch![1];

    // Verify key boundaries
    expect(cspContent).toContain("default-src 'self'");
    expect(cspContent).toContain("object-src 'none'");
    expect(cspContent).toContain("base-uri 'self'");

    // Script sources (must permit GoatCounter, Google Identity, and Astro inline hydration)
    expect(cspContent).toContain("script-src 'self' 'unsafe-inline' https://accounts.google.com/gsi/client");

    // Style sources
    expect(cspContent).toContain("style-src 'self' 'unsafe-inline'");

    // Image sources (must include self, data, GoatCounter, and YouTube thumbnails)
    expect(cspContent).toContain("img-src 'self' data: https://learn-ukrainian.goatcounter.com https://img.youtube.com");

    // Font sources
    expect(cspContent).toContain("font-src 'self' data:");

    // Frame sources for Google Identity popup/iframe and YouTube video embeds
    expect(cspContent).toContain("frame-src https://accounts.google.com https://www.youtube.com https://www.youtube-nocookie.com");

    // Connect sources (GoatCounter, Google APIs for Drive AppData sync)
    expect(cspContent).toContain("connect-src 'self' https://learn-ukrainian.goatcounter.com https://accounts.google.com https://www.googleapis.com");

    // Media sources: self plus the named recording and redirect hosts (AC-02)
    expect(extractCspDirective(cspContent, 'media-src')).toBe(EXPECTED_MEDIA_SRC);
  });

  test('defect class: csp_media_src_wildcard_or_frame_drift admits the pinned recording hosts in both layouts (AC-02)', () => {
    for (const [label, source] of [
      ['CourseLayout.astro', layoutSource],
      ['TrailPostA1Frame.astro', trailPostFrameSource],
    ] as const) {
      const cspMatch = source.match(/http-equiv="Content-Security-Policy"\s+content="([^"]+)"/);
      expect(cspMatch, label).not.toBeNull();
      const mediaSrc = extractCspDirective(cspMatch![1], 'media-src');
      expect(mediaSrc, label).toBe(EXPECTED_MEDIA_SRC);
      const tokens = mediaSrc.split(/\s+/).slice(1);
      expect(tokens, label).toEqual([
        "'self'",
        'https://www.buzzsprout.com',
        'https://audio.buzzsprout.com',
        'https://storage.buzzsprout.com',
        'https://e786f826.delivery.rocketcdn.me',
      ]);
      for (const token of tokens) {
        expect(token, `${label}: wildcard media-src forbidden`).not.toContain('*');
        expect(token, `${label}: bare scheme media-src forbidden`).not.toMatch(/^https?:$/);
      }
    }
  });

  test('defect class: preview_page_leaked_into_sitemap excludes /preview/ from Astro sitemap filter (AC-05)', () => {
    const astroConfigSource = readFileSync(resolve(__dirname, '../../astro.config.mjs'), 'utf8');
    expect(astroConfigSource).toContain("pathname !== '/preview'");
    expect(astroConfigSource).toContain("!pathname.startsWith('/preview/')");
  });

  test('enforces strict-origin-when-cross-origin referrer policy', () => {
    expect(layoutSource).toContain('<meta name="referrer" content="strict-origin-when-cross-origin" />');
  });

  test('renders visibly by default and hides the page only when framed', () => {
    // No static rule hides the body: script-disabled top-level readers must see the page.
    expect(layoutSource).not.toContain('<style id="lu-anti-clickjack"');
    expect(layoutSource).not.toContain('<noscript');

    const script = layoutSource.match(/<script is:inline>\s*(if \(window\.top !== window\.self\)[\s\S]*?)<\/script>/);
    expect(script).not.toBeNull();

    const run = (framed: boolean, navigationDenied = false) => {
      const appended: Array<{ id: string; textContent: string }> = [];
      const self = {} as { self: unknown; top: unknown; location: unknown };
      self.self = self;
      const top = {} as { location: unknown };
      Object.defineProperty(top, 'location', {
        set(value) {
          if (navigationDenied) throw new Error('SecurityError');
          navigated.push(value);
        },
      });
      const navigated: unknown[] = [];
      self.top = framed ? top : self;
      self.location = { href: 'https://learn-ukrainian.github.io/a1/' };
      const document = {
        createElement: () => ({ id: '', textContent: '' }),
        head: { appendChild: (node: { id: string; textContent: string }) => appended.push(node) },
      };
      new Function('window', 'document', script![1])(self, document);
      return { appended, navigated };
    };

    const topLevel = run(false);
    expect(topLevel.appended).toHaveLength(0);
    expect(topLevel.navigated).toHaveLength(0);

    const framed = run(true);
    expect(framed.appended).toHaveLength(1);
    expect(framed.appended[0].id).toBe('lu-anti-clickjack');
    expect(framed.appended[0].textContent).toContain('display: none !important');
    expect(framed.navigated).toEqual(['https://learn-ukrainian.github.io/a1/']);

    // Navigation denied (sandboxed frame): the page stays hidden and nothing throws.
    const denied = run(true, true);
    expect(denied.appended).toHaveLength(1);
  });

  test.each([
    [390, false],
    [899, false],
    [900, true],
    [1366, true],
  ])('defect class: lesson_list_painted_before_it_closes at %i px the list is open=%s before its body arrives', async (width, open) => {
    const container = await AstroContainer.create();
    const html = await container.renderToString(CourseLayout, {
      props: {
        title: 'Lesson',
        sidebar: {
          backHref: '/a2/', backLabel: 'A2', positionLabel: '1 / 1', progressDone: 1, progressTotal: 1,
          links: [{ href: '/a2/lesson/', label: 'Lesson', num: '1', active: true }],
        },
      },
    });
    // All the browser has when it can first paint the list: the page up to the list's body.
    const start = html.indexOf('<details class="lu-sidebar"');
    const end = html.indexOf('<div class="lu-sidebar-body"');
    expect(start).toBeGreaterThan(-1);
    expect(end).toBeGreaterThan(start);
    const page = new Window().document;
    page.body.innerHTML = html.slice(start, end);
    const matchMedia = (query: string) => ({ matches: width <= Number(query.match(/max-width: (\d+)px/)![1]) });
    for (const script of page.querySelectorAll('script')) {
      new Function('window', 'document', script.textContent!)({ matchMedia }, page);
    }
    expect((page.querySelector('.lu-sidebar') as HTMLDetailsElement).open).toBe(open);
  });
});
