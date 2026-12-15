import { AxeBuilder } from '@axe-core/playwright';
import {
  closeSync,
  constants as fsConstants,
  existsSync,
  fstatSync,
  mkdirSync,
  openSync,
  readdirSync,
  readFileSync,
} from 'node:fs';
import { createServer, type Server } from 'node:http';
import { extname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { A1_UNITS } from '../src/data/a1-v1-modules';
import { expect, test } from './support/hardened-browser.mjs';

const SITE_ROOT = resolve(fileURLToPath(new URL('..', import.meta.url)));
const DEFAULT_PREVIEW_DIR = join(SITE_ROOT, 'dist-trail-post');
const PREVIEW_DIR = process.env.TRAIL_POST_PREVIEW_DIR
  ? resolve(process.env.TRAIL_POST_PREVIEW_DIR)
  : DEFAULT_PREVIEW_DIR;
const SCREENSHOT_DIR = process.env.TRAIL_POST_SCREENSHOT_DIR
  ? resolve(process.env.TRAIL_POST_SCREENSHOT_DIR)
  : '';

const HAS_PREVIEW_BUILD = existsSync(join(PREVIEW_DIR, 'trail-post-preview.json'));
const EXPECTED_LESSONS = A1_UNITS.flatMap((group) => group.items);

const MIME_TYPES: Record<string, string> = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.json': 'application/json; charset=utf-8',
  '.woff2': 'font/woff2',
  '.woff': 'font/woff',
  '.png': 'image/png',
  '.txt': 'text/plain; charset=utf-8',
  '.xml': 'application/xml; charset=utf-8',
};

const OPEN_READ_FLAGS = fsConstants.O_RDONLY | (fsConstants.O_NONBLOCK ?? 0);

interface StaticPreviewRoute {
  readonly filePath: string;
  readonly mime: string;
}

function collectStaticPreviewRoutes(rootDir: string): ReadonlyMap<string, StaticPreviewRoute> {
  const routes = new Map<string, StaticPreviewRoute>();
  const stack: Array<{ dir: string; prefix: string }> = [{ dir: rootDir, prefix: '' }];

  while (stack.length > 0) {
    const current = stack.pop()!;
    for (const entry of readdirSync(current.dir, { withFileTypes: true })) {
      const fullPath = join(current.dir, entry.name);
      const relPosix = current.prefix ? `${current.prefix}/${entry.name}` : entry.name;
      if (entry.isDirectory()) {
        stack.push({ dir: fullPath, prefix: relPosix });
      } else if (entry.isFile()) {
        const record: StaticPreviewRoute = {
          filePath: fullPath,
          mime: MIME_TYPES[extname(entry.name).toLowerCase()] || 'application/octet-stream',
        };
        routes.set(`/${relPosix}`, record);
        if (relPosix === 'index.html') {
          routes.set('/', record);
        } else if (relPosix.endsWith('/index.html')) {
          const dirRoute = `/${relPosix.slice(0, -'index.html'.length)}`;
          routes.set(dirRoute, record);
          routes.set(dirRoute.slice(0, -1), record);
        }
      }
    }
  }

  return routes;
}

async function startStaticPreviewServer(rootDir: string): Promise<{ server: Server; baseUrl: string }> {
  const resolvedRoot = resolve(rootDir);
  const routes = collectStaticPreviewRoutes(resolvedRoot);
  const server = createServer((req, res) => {
    let urlPath: string;
    try {
      urlPath = decodeURIComponent((req.url || '/').split('?')[0]);
    } catch {
      res.writeHead(400);
      res.end('Bad request');
      return;
    }

    const route = routes.get(urlPath);
    if (!route) {
      res.writeHead(404);
      res.end('Not found');
      return;
    }

    let body: Buffer;
    let fd: number | undefined;
    try {
      fd = openSync(route.filePath, OPEN_READ_FLAGS);
      if (!fstatSync(fd).isFile()) {
        res.writeHead(404);
        res.end('Not found');
        return;
      }
      body = readFileSync(fd);
    } catch {
      res.writeHead(404);
      res.end('Not found');
      return;
    } finally {
      if (fd !== undefined) {
        closeSync(fd);
      }
    }

    res.writeHead(200, { 'content-type': route.mime });
    res.end(body);
  });

  await new Promise<void>((resolveListen, rejectListen) => {
    server.once('error', rejectListen);
    server.listen(0, '127.0.0.1', () => resolveListen());
  });
  const addr = server.address();
  if (!addr || typeof addr === 'string') {
    throw new Error('Failed to bind ephemeral preview server port.');
  }
  return { server, baseUrl: `http://127.0.0.1:${addr.port}` };
}

test('public off-mode build keeps /a1-v1/ free of Trail Post preview root and notice (defect class: public_off_build_leaks_trail_post_preview)', async ({
  page,
}) => {
  await page.goto('/a1-v1/');
  const hasTrailPostRoot = await page.evaluate(() =>
    document.documentElement.hasAttribute('data-trail-post'),
  );
  expect(hasTrailPostRoot).toBe(false);
  await expect(page.locator('[data-trail-post-preview]')).toHaveCount(0);
});

if (HAS_PREVIEW_BUILD) {
  test.describe('Trail Post A1 private preview', () => {
    let server: Server;
    let previewBaseUrl = '';

    test.beforeAll(async () => {
      const started = await startStaticPreviewServer(PREVIEW_DIR);
      server = started.server;
      previewBaseUrl = started.baseUrl;
      if (SCREENSHOT_DIR) {
        mkdirSync(SCREENSHOT_DIR, { recursive: true });
      }
    });

    test.afterAll(async () => {
      await new Promise<void>((resolveClose) => server.close(() => resolveClose()));
    });

    test('renders all 8 groups, ornaments, 55 links matching a1-v1-modules.ts, start CTA, and extension slots (defect class: trail_post_a1_home_missing_lessons_or_slots)', async ({
      page,
    }) => {
      await page.setViewportSize({ width: 1280, height: 900 });
      await page.goto(`${previewBaseUrl}/a1-v1/`);

      await expect(page.locator('html')).toHaveAttribute('data-trail-post', '');
      await expect(page.locator('html')).toHaveAttribute('lang', 'uk');
      await expect(page.locator('h1')).toHaveCount(1);

      const startHref = await page.locator('[data-tp-start-action]').getAttribute('href');
      expect(startHref).toBe(`/a1-v1/${EXPECTED_LESSONS[0].slug}/`);

      // Empty documented extension slot on home.
      const homeSlot = page.locator('#tp-home-resume-slot[data-trail-post-slot="home-resume"]');
      await expect(homeSlot).toHaveCount(1);
      expect(await homeSlot.evaluate((el) => el.innerHTML)).toBe('');

      // 8 groups with exact ornaments hidden from assistive technology.
      const groups = await page.locator('[data-tp-group]').evaluateAll((els) =>
        els.map((el) => ({
          code: el.getAttribute('data-tp-group'),
          ornament: el.querySelector('[data-ornament]')?.getAttribute('data-ornament'),
          ornamentAriaHidden: el.querySelector('[data-ornament]')?.getAttribute('aria-hidden'),
        })),
      );
      expect(groups).toEqual([
        { code: 'A1.1', ornament: 'lozenge', ornamentAriaHidden: 'true' },
        { code: 'A1.2', ornament: 'ram', ornamentAriaHidden: 'true' },
        { code: 'A1.3', ornament: 'grid', ornamentAriaHidden: 'true' },
        { code: 'A1.4', ornament: 'wind', ornamentAriaHidden: 'true' },
        { code: 'A1.5', ornament: 'paper', ornamentAriaHidden: 'true' },
        { code: 'A1.6', ornament: 'tulips', ornamentAriaHidden: 'true' },
        { code: 'A1.7', ornament: 'ridge', ornamentAriaHidden: 'true' },
        { code: 'A1.8', ornament: 'oak', ornamentAriaHidden: 'true' },
      ]);

      // All 55 lesson links counted and verified against A1_UNITS.
      const links = await page.locator('[data-tp-lesson-num]').evaluateAll((els) =>
        els.map((el) => ({
          num: Number(el.getAttribute('data-tp-lesson-num')),
          href: el.getAttribute('href'),
          uk: el.querySelector('.tp-lesson-uk')?.textContent?.trim(),
          en: el.querySelector('.tp-lesson-en')?.textContent?.trim(),
        })),
      );
      expect(links).toHaveLength(EXPECTED_LESSONS.length);
      expect(links).toHaveLength(55);
      for (let i = 0; i < EXPECTED_LESSONS.length; i += 1) {
        expect(links[i]).toEqual({
          num: EXPECTED_LESSONS[i].num,
          href: `/a1-v1/${EXPECTED_LESSONS[i].slug}/`,
          uk: EXPECTED_LESSONS[i].title,
          en: EXPECTED_LESSONS[i].titleEn,
        });
      }

      // Click Start and verify lesson 1 opens in the Trail Post A1 lesson frame with the saved-place slot mounted.
      await page.locator('[data-tp-start-action]').click();
      await expect(page).toHaveURL(`${previewBaseUrl}/a1-v1/${EXPECTED_LESSONS[0].slug}/`);
      await expect(page.locator('html')).toHaveAttribute('data-trail-post-route', 'a1-lesson');
      const lessonSlot = page.locator(
        '#tp-lesson-saved-place-slot[data-trail-post-slot="lesson-saved-place"]',
      );
      await expect(lessonSlot).toHaveCount(1);
      await expect(lessonSlot.locator('[data-tp-place-action="stop"]')).toBeVisible();

      if (SCREENSHOT_DIR) {
        await page.screenshot({
          path: join(SCREENSHOT_DIR, 'a1-lesson1-light-1280.png'),
          fullPage: false,
        });
      }
    });

    test('loads only one river-bend asset per theme, follows system preference, and persists lu-theme (defect class: trail_post_scene_loads_both_themes_or_breaks_lu_theme)', async ({
      browser,
    }) => {
      // 1. OS Light mode: only bend-day fetched; toggling loads bend-night and persists lu-theme.
      const lightCtx = await browser.newContext({
        viewport: { width: 1280, height: 900 },
        colorScheme: 'light',
      });
      const lightPage = await lightCtx.newPage();
      const lightSceneRequests: string[] = [];
      lightPage.on('request', (req) => {
        const url = req.url();
        if (url.includes('bend-day') || url.includes('bend-night')) {
          lightSceneRequests.push(url);
        }
      });

      await lightPage.goto(`${previewBaseUrl}/a1-v1/`);
      await expect(lightPage.locator('html')).toHaveAttribute('data-theme', 'light');
      expect(lightSceneRequests.some((u) => u.includes('bend-day'))).toBe(true);
      expect(lightSceneRequests.some((u) => u.includes('bend-night'))).toBe(false);

      // Toggle to Night: persists lu-theme='dark', keeps focus on toggle, loads bend-night.
      const toggle = lightPage.locator('#lu-theme-toggle');
      await toggle.focus();
      await toggle.click();
      await expect(lightPage.locator('html')).toHaveAttribute('data-theme', 'dark');
      expect(await lightPage.evaluate(() => window.localStorage.getItem('lu-theme'))).toBe('dark');
      expect(await lightPage.evaluate(() => document.activeElement?.id)).toBe('lu-theme-toggle');
      await expect
        .poll(() => lightSceneRequests.some((u) => u.includes('bend-night')))
        .toBe(true);

      // Reload keeps dark via lu-theme.
      await lightPage.reload();
      await expect(lightPage.locator('html')).toHaveAttribute('data-theme', 'dark');
      await lightCtx.close();

      // 2. Fresh OS Dark mode: follows system and loads ONLY bend-night.
      const darkCtx = await browser.newContext({
        viewport: { width: 1280, height: 900 },
        colorScheme: 'dark',
      });
      const darkPage = await darkCtx.newPage();
      const darkSceneRequests: string[] = [];
      darkPage.on('request', (req) => {
        const url = req.url();
        if (url.includes('bend-day') || url.includes('bend-night')) {
          darkSceneRequests.push(url);
        }
      });
      await darkPage.goto(`${previewBaseUrl}/a1-v1/`);
      await expect(darkPage.locator('html')).toHaveAttribute('data-theme', 'dark');
      expect(darkSceneRequests.some((u) => u.includes('bend-night'))).toBe(true);
      expect(darkSceneRequests.some((u) => u.includes('bend-day'))).toBe(false);
      await darkCtx.close();

      // 3. Returning learner with saved lu-theme='dark' on a light-mode OS (uncached):
      // only bend-night is fetched; bend-day is never requested (F4).
      const mismatchCtx = await browser.newContext({
        viewport: { width: 1280, height: 900 },
        colorScheme: 'light',
      });
      await mismatchCtx.addInitScript(() => {
        window.localStorage.setItem('lu-theme', 'dark');
      });
      const mismatchPage = await mismatchCtx.newPage();
      const mismatchRequests: string[] = [];
      mismatchPage.on('request', (req) => {
        const url = req.url();
        if (url.includes('bend-day') || url.includes('bend-night')) {
          mismatchRequests.push(url);
        }
      });
      await mismatchPage.goto(`${previewBaseUrl}/a1-v1/`);
      await expect(mismatchPage.locator('html')).toHaveAttribute('data-theme', 'dark');
      expect(mismatchRequests.some((u) => u.includes('bend-night'))).toBe(true);
      expect(mismatchRequests.some((u) => u.includes('bend-day'))).toBe(false);
      await mismatchCtx.close();
    });

    for (const width of [320, 768, 1280] as const) {
      for (const theme of ['light', 'dark'] as const) {
        test(`responsive layout, palette, 44px targets, and axe AA at ${width}px [${theme}] (defect class: trail_post_overflow_target_size_or_contrast_regression)`, async ({
          browser,
        }) => {
          const ctx = await browser.newContext({
            viewport: { width, height: 900 },
            colorScheme: theme,
          });
          const page = await ctx.newPage();
          await page.goto(`${previewBaseUrl}/a1-v1/`);
          await expect(page.locator('html')).toHaveAttribute('data-theme', theme);

          const metrics = await page.evaluate(() => {
            const bodyStyle = getComputedStyle(document.body);
            const startBtn = document.querySelector('[data-tp-start-action]');
            const startRect = startBtn?.getBoundingClientRect();
            const controls = [
              ...document.querySelectorAll(
                'header a, header button, header summary, [data-tp-start-action], [data-tp-lesson-num]',
              ),
            ];
            const undersized = controls
              .map((el) => {
                const r = el.getBoundingClientRect();
                return { tag: el.tagName, text: el.textContent?.trim().slice(0, 30), w: r.width, h: r.height };
              })
              .filter((r) => r.w > 0 && r.h > 0 && (r.h < 44 || r.w < 44));
            return {
              scrollWidth: document.documentElement.scrollWidth,
              clientWidth: document.documentElement.clientWidth,
              bg: bodyStyle.backgroundColor,
              color: bodyStyle.color,
              startHeight: startRect?.height ?? 0,
              undersized,
            };
          });

          expect(metrics.scrollWidth, `horizontal overflow at ${width}px ${theme}`).toBeLessThanOrEqual(
            metrics.clientWidth,
          );
          expect(metrics.bg).toBe(theme === 'light' ? 'rgb(250, 245, 232)' : 'rgb(16, 35, 43)');
          expect(metrics.color).toBe(theme === 'light' ? 'rgb(18, 59, 53)' : 'rgb(255, 242, 214)');
          expect(metrics.startHeight).toBeGreaterThanOrEqual(48);
          expect(metrics.undersized, `undersized controls: ${JSON.stringify(metrics.undersized)}`).toEqual([]);

          const axeResults = await new AxeBuilder({ page }).analyze();
          const serious = axeResults.violations.filter((v) =>
            ['serious', 'critical'].includes(v.impact ?? ''),
          );
          expect(
            serious,
            `axe violations at ${width}px ${theme}: ${JSON.stringify(serious.map((v) => ({ id: v.id, impact: v.impact, nodes: v.nodes.length })))}`,
          ).toEqual([]);

          if (SCREENSHOT_DIR) {
            await page.screenshot({
              path: join(SCREENSHOT_DIR, `a1-home-${theme}-${width}.png`),
              fullPage: width === 1280,
            });
          }
          await ctx.close();
        });
      }
    }

    test('works with scripts disabled in both palettes and reaches every lesson (defect class: trail_post_noscript_unreadable_or_unreachable)', async ({
      browser,
    }) => {
      for (const theme of ['light', 'dark'] as const) {
        const ctx = await browser.newContext({
          viewport: { width: 320, height: 800 },
          colorScheme: theme,
          javaScriptEnabled: false,
        });
        const page = await ctx.newPage();
        await page.goto(`${previewBaseUrl}/a1-v1/`);

        const check = await page.evaluate(() => ({
          scrollWidth: document.documentElement.scrollWidth,
          clientWidth: document.documentElement.clientWidth,
          bg: getComputedStyle(document.body).backgroundColor,
          lessonCount: document.querySelectorAll('[data-tp-lesson-num]').length,
          startHref: document.querySelector('[data-tp-start-action]')?.getAttribute('href'),
        }));

        expect(check.scrollWidth).toBeLessThanOrEqual(check.clientWidth);
        expect(check.bg).toBe(theme === 'light' ? 'rgb(250, 245, 232)' : 'rgb(16, 35, 43)');
        expect(check.lessonCount).toBe(55);
        expect(check.startHref).toBe(`/a1-v1/${EXPECTED_LESSONS[0].slug}/`);

        // Native disclosure menu opens with scripts off and stays wholly within the 320px viewport.
        await page.locator('[data-tp-menu] summary').click();
        await expect(page.locator('[data-tp-menu]')).toHaveAttribute('open', '');
        const panelBounds = await page.locator('.tp-menu-panel').evaluate((el) => {
          const r = el.getBoundingClientRect();
          return { left: r.left, right: r.right, viewportW: window.innerWidth };
        });
        expect(panelBounds.left).toBeGreaterThanOrEqual(0);
        expect(panelBounds.right).toBeLessThanOrEqual(panelBounds.viewportW);

        if (SCREENSHOT_DIR && theme === 'light') {
          await page.screenshot({
            path: join(SCREENSHOT_DIR, 'a1-home-noscript-320.png'),
            fullPage: false,
          });
        }

        // Lesson page with scripts off must keep dark accent token contrast and stay readable (F3).
        await page.goto(`${previewBaseUrl}/a1-v1/${EXPECTED_LESSONS[0].slug}/`);
        const lessonNoscript = await page.evaluate(() => ({
          hasLuContent: document.querySelector('.tp-lesson-body.lu-content') !== null,
          nextLinkColor: document.querySelector('.lesson-next-prev a')
            ? getComputedStyle(document.querySelector('.lesson-next-prev a')!).color
            : null,
          bg: getComputedStyle(document.body).backgroundColor,
        }));
        expect(lessonNoscript.hasLuContent).toBe(true);
        expect(lessonNoscript.bg).toBe(theme === 'light' ? 'rgb(250, 245, 232)' : 'rgb(16, 35, 43)');
        if (theme === 'dark') {
          expect(lessonNoscript.nextLinkColor).toBe('rgb(255, 184, 134)');
        }
        await ctx.close();
      }
    });

    test('preserves paired Ukrainian-first/English-below chrome through lesson 34, switches to Ukrainian-only at lesson 35, removes old blue companion border, and keeps .lu-content healthy (defect class: trail_post_lesson_frame_breaks_english_chrome_or_lu_content)', async ({
      browser,
    }) => {
      const ctx = await browser.newContext({
        viewport: { width: 320, height: 900 },
        locale: 'en-US',
        colorScheme: 'light',
      });
      const page = await ctx.newPage();

      // Lesson 1: paired UI cue, Ukrainian exercise headings with paired English cues below, Ukrainian above English on .lu-i18n, Trail Post border.
      await page.goto(`${previewBaseUrl}/a1-v1/${EXPECTED_LESSONS[0].slug}/`);
      await expect(page.locator('html')).toHaveAttribute('data-tp-ui-cue', 'paired');
      await expect(page.locator('html')).toHaveAttribute('lang', 'en');
      await expect(page.locator('html')).toHaveAttribute('data-chrome-locale', 'en');

      const l1Companion = await page.locator('.lesson-companion').evaluate((el) => {
        const uk = el.querySelector('h2 [data-loc="uk"]')?.getBoundingClientRect();
        const en = el.querySelector('h2 [data-loc="en"]')?.getBoundingClientRect();
        return {
          borderLeftColor: getComputedStyle(el).borderLeftColor,
          ukVisible: !!uk && uk.height > 0,
          enVisible: !!en && en.height > 0,
          ukAboveEn: !!uk && !!en && uk.top < en.top,
        };
      });
      expect(l1Companion.borderLeftColor).toBe('rgb(161, 52, 28)');
      expect(l1Companion.ukVisible).toBe(true);
      expect(l1Companion.enVisible).toBe(true);
      expect(l1Companion.ukAboveEn).toBe(true);

      // Lesson 1 exercise controls show Ukrainian with paired English cue below.
      const lessonCheckBtn = page
        .locator('#tab-panel-0 .tp-exercise-slot button', { hasText: 'Перевірити' })
        .first();
      await expect(lessonCheckBtn).toBeVisible();
      await expect(lessonCheckBtn).toHaveAttribute('data-tp-en-cue', 'Check');

      // Open the Activities/Workbook tab and confirm Ukrainian tab label with English below
      // and Ukrainian exercise headings & help controls render.
      const workbookTab = page.locator('[role="tab"]').nth(2);
      await expect(workbookTab).toContainText('Вправи');
      await expect(workbookTab.locator('small[lang="en"]')).toHaveText('Exercises');
      await workbookTab.click();
      const activePanel = page.locator('[role="tabpanel"]:not([hidden])');
      await expect(
        activePanel.getByRole('button', { name: 'Як працює ця вправа?' }).first(),
      ).toBeVisible();
      await expect(activePanel.getByText('Тест').first()).toBeVisible();

      // .lu-content wrapper is present so course.css table styles and scroll-region focus apply (F2).
      const lessonMetrics = await page.evaluate(() => ({
        hasLuContent: document.querySelector('.tp-lesson-body.lu-content') !== null,
        tableCount: document.querySelectorAll('.lu-content table').length,
        scrollWidth: document.documentElement.scrollWidth,
        clientWidth: document.documentElement.clientWidth,
      }));
      expect(lessonMetrics.hasLuContent).toBe(true);
      expect(lessonMetrics.tableCount).toBeGreaterThan(0);
      expect(lessonMetrics.scrollWidth).toBeLessThanOrEqual(lessonMetrics.clientWidth);

      const axeResults = await new AxeBuilder({ page }).analyze();
      const serious = axeResults.violations.filter((v) =>
        ['serious', 'critical'].includes(v.impact ?? ''),
      );
      expect(
        serious,
        `axe violations on A1 lesson 1 at 320px: ${JSON.stringify(serious.map((v) => ({ id: v.id, impact: v.impact, nodes: v.nodes.length })))}`,
      ).toEqual([]);

      // Boundary check — Lesson 34 (last paired lesson): both Ukrainian and English visible, Ukrainian above English.
      const lesson34 = EXPECTED_LESSONS[33];
      expect(lesson34.num).toBe(34);
      await page.goto(`${previewBaseUrl}/a1-v1/${lesson34.slug}/`);
      await expect(page.locator('html')).toHaveAttribute('data-tp-ui-cue', 'paired');
      const l34Check = await page.evaluate(() => {
        const compUk = document.querySelector('.lesson-companion h2 [data-loc="uk"]')?.getBoundingClientRect();
        const compEn = document.querySelector('.lesson-companion h2 [data-loc="en"]')?.getBoundingClientRect();
        const navUk = document.querySelector('.lesson-next-prev a [data-loc="uk"]')?.getBoundingClientRect();
        const navEn = document.querySelector('.lesson-next-prev a [data-loc="en"]')?.getBoundingClientRect();
        const frameEn = document.querySelector('header .tp-bi-en')?.getBoundingClientRect();
        return {
          compPaired: !!compUk && !!compEn && compUk.height > 0 && compEn.height > 0 && compUk.top < compEn.top,
          navPaired: !!navUk && !!navEn && navUk.height > 0 && navEn.height > 0 && navUk.top < navEn.top,
          frameEnVisible: !!frameEn && frameEn.height > 0,
        };
      });
      expect(l34Check).toEqual({ compPaired: true, navPaired: true, frameEnVisible: true });

      // Boundary check — Lesson 35 (first Ukrainian-only lesson, a1-m35-54): Ukrainian shown, English hidden.
      const lesson35 = EXPECTED_LESSONS[34];
      expect(lesson35.num).toBe(35);
      await page.goto(`${previewBaseUrl}/a1-v1/${lesson35.slug}/`);
      await expect(page.locator('html')).toHaveAttribute('data-tp-ui-cue', 'uk');
      await expect(page.locator('html')).toHaveAttribute('data-chrome-locale', 'uk');
      await expect(page.locator('.lesson-companion h2 [data-loc="uk"]')).toBeVisible();
      await expect(page.locator('.lesson-companion h2 [data-loc="en"]')).toBeHidden();
      await expect(page.locator('.lesson-next-prev a [data-loc="uk"]').first()).toBeVisible();
      await expect(page.locator('.lesson-next-prev a [data-loc="en"]').first()).toBeHidden();
      await expect(page.locator('header .tp-bi-en').first()).toBeHidden();

      await ctx.close();
    });

    test('supports keyboard-only navigation including skip link, menu Escape focus return, theme toggle, and visible focus (defect class: trail_post_keyboard_focus_or_escape_broken)', async ({
      page,
    }) => {
      await page.setViewportSize({ width: 1280, height: 900 });
      await page.goto(`${previewBaseUrl}/a1-v1/`);

      // First Tab hits skip link with visible focus outline.
      await page.keyboard.press('Tab');
      const skipFocused = await page.evaluate(() => {
        const el = document.activeElement as HTMLElement | null;
        return {
          isSkip: el?.classList.contains('tp-skip-link') ?? false,
          outlineStyle: el ? getComputedStyle(el).outlineStyle : '',
          outlineWidth: el ? getComputedStyle(el).outlineWidth : '',
        };
      });
      expect(skipFocused.isSkip).toBe(true);
      expect(skipFocused.outlineStyle).toBe('solid');
      expect(skipFocused.outlineWidth).toBe('3px');

      // Tab to disclosure menu summary, open with Enter, close with Escape and confirm focus returns.
      const summary = page.locator('[data-tp-menu] summary');
      await summary.focus();
      await page.keyboard.press('Enter');
      await expect(page.locator('[data-tp-menu]')).toHaveAttribute('open', '');
      await page.keyboard.press('Tab');
      await page.keyboard.press('Escape');
      await expect(page.locator('[data-tp-menu]')).not.toHaveAttribute('open', '');
      expect(
        await page.evaluate(() =>
          document.activeElement?.matches('[data-tp-menu] summary') ?? false,
        ),
      ).toBe(true);

      // Keyboard activate theme toggle.
      const toggle = page.locator('#lu-theme-toggle');
      await toggle.focus();
      await page.keyboard.press('Enter');
      await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
    });

    test('leaves pages outside A1 unchanged in preview mode (defect class: trail_post_preview_alters_non_a1_pages)', async ({
      page,
    }) => {
      for (const path of ['/', '/a2/']) {
        await page.goto(`${previewBaseUrl}${path}`);
        const hasTrailPost = await page.evaluate(() =>
          document.documentElement.hasAttribute('data-trail-post'),
        );
        expect(hasTrailPost, `non-A1 route ${path} must not mount Trail Post frame`).toBe(false);
        await expect(page.locator('[data-trail-post-preview="notice"]')).toHaveCount(1);
      }
    });
  });
}
