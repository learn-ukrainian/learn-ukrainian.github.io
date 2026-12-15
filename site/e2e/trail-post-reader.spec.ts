/**
 * Browser E2E tests for the Trail Post A1 lesson reader.
 *
 * - In standard CI (`LU_TRAIL_POST=off`, `TRAIL_POST_PREVIEW_URL` unset), verifies
 *   that the public build stays completely isolated from Trail Post preview markup.
 * - When `TRAIL_POST_PREVIEW_URL` points to a running `preview:trail-post` server,
 *   verifies lesson 1 (`sounds-letters-and-hello`) in full, lessons 34 & 35 buttons,
 *   keyboard-only WAI-ARIA tabs, all hash link types + Back/Forward + no scroll hijack,
 *   scripts-off readability, responsive 320/768/1280px day & night legibility, real
 *   exercise wrong -> retry -> right flow, and unchanged `/practice/` & `/lexicon/`.
 */

import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import type { Page } from '@playwright/test';
import { expect, test } from './support/hardened-browser.mjs';

const PREVIEW_URL = process.env.TRAIL_POST_PREVIEW_URL?.replace(/\/+$/, '') || '';
const SHOT_DIR = process.env.TRAIL_POST_SCREENSHOT_DIR || '';

const L1 = '/a1-v1/sounds-letters-and-hello/';
const L34 = '/a1-v1/where-from/';
const L35 = '/a1-v1/checkpoint-places/';

async function maybeShot(page: Page, filename: string, fullPage = false) {
  if (!SHOT_DIR) return;
  mkdirSync(SHOT_DIR, { recursive: true });
  await page.screenshot({ path: join(SHOT_DIR, filename), fullPage });
}

if (!PREVIEW_URL) {
  test('defect class: preview reader leaking into public off-mode build', async ({ page, request }) => {
    const markerRes = await request.get('/trail-post-preview.json');
    expect(markerRes.status()).toBe(404);

    await page.goto(L1);
    await expect(page.locator('.tp-reader')).toHaveCount(0);
    await expect(page.locator('[data-trail-post-preview]')).toHaveCount(0);
    await expect(page.locator('.lu-tabs')).toHaveCount(1);
  });
} else {
  test.describe('Trail Post A1 lesson reader (private preview)', () => {
    test('defect class: broken WAI-ARIA keyboard tablist and focus restoration on lesson 1', async ({ page }) => {
      await page.setViewportSize({ width: 1280, height: 900 });
      await page.goto(`${PREVIEW_URL}${L1}`);

      const reader = page.locator('.tp-reader[data-tp-reader="a1"]');
      await expect(reader).toHaveAttribute('data-tp-ui-cue', 'paired');
      await expect(reader).toHaveAttribute('data-tp-lesson-order', '1');

      const tabs = reader.locator('[role="tablist"] [role="tab"]');
      await expect(tabs).toHaveCount(4);

      // Exactly one tab stop in the tablist, ARIA controls/labelledby wired.
      await expect(tabs.nth(0)).toHaveAttribute('tabindex', '0');
      await expect(tabs.nth(1)).toHaveAttribute('tabindex', '-1');
      await expect(tabs.nth(2)).toHaveAttribute('tabindex', '-1');
      await expect(tabs.nth(3)).toHaveAttribute('tabindex', '-1');

      for (let i = 0; i < 4; i += 1) {
        const panelId = `tab-panel-${i}`;
        const tabId = `${panelId}-tab`;
        await expect(tabs.nth(i)).toHaveAttribute('id', tabId);
        await expect(tabs.nth(i)).toHaveAttribute('aria-controls', panelId);
        await expect(page.locator(`#${panelId}`)).toHaveAttribute('aria-labelledby', tabId);
      }

      // Bilingual labels through lesson 34: Ukrainian with English below.
      await expect(tabs.nth(0)).toContainText('Урок');
      await expect(tabs.nth(0).locator('small[lang="en"]')).toHaveText('Lesson');
      await expect(tabs.nth(1)).toContainText('Словник');
      await expect(tabs.nth(1).locator('small[lang="en"]')).toHaveText('Vocabulary');
      await expect(tabs.nth(2)).toContainText('Вправи');
      await expect(tabs.nth(2).locator('small[lang="en"]')).toHaveText('Exercises');
      await expect(tabs.nth(3)).toContainText('Ресурси');
      await expect(tabs.nth(3).locator('small[lang="en"]')).toHaveText('Resources');

      // Keyboard-only flow: ArrowRight moves focus without opening (manual activation).
      await tabs.nth(0).focus();
      await page.keyboard.press('ArrowRight');
      await expect(tabs.nth(1)).toBeFocused();
      await expect(tabs.nth(0)).toHaveAttribute('aria-selected', 'true');
      await expect(page.locator('#tab-panel-0')).toBeVisible();
      await expect(page.locator('#tab-panel-1')).toBeHidden();

      // Leaving tablist via Tab restores tab stop to selected tab (tab 0).
      await page.keyboard.press('Tab');
      await expect(tabs.nth(0)).toHaveAttribute('tabindex', '0');
      await expect(tabs.nth(1)).toHaveAttribute('tabindex', '-1');

      // Shift+Tab re-enters on the selected tab (tab 0).
      await page.keyboard.press('Shift+Tab');
      await expect(tabs.nth(0)).toBeFocused();

      // ArrowLeft wraps to tab 3, Home -> 0, End -> 3, Enter opens tab 3 and keeps focus.
      await page.keyboard.press('ArrowLeft');
      await expect(tabs.nth(3)).toBeFocused();
      await page.keyboard.press('Home');
      await expect(tabs.nth(0)).toBeFocused();
      await page.keyboard.press('End');
      await expect(tabs.nth(3)).toBeFocused();
      await page.keyboard.press('Enter');
      await expect(tabs.nth(3)).toHaveAttribute('aria-selected', 'true');
      await expect(tabs.nth(3)).toBeFocused();
      await expect(page.locator('#tab-panel-3')).toBeVisible();

      // ArrowLeft -> tab 2, Space opens Activities and keeps focus.
      await page.keyboard.press('ArrowLeft');
      await page.keyboard.press('Space');
      await expect(tabs.nth(2)).toHaveAttribute('aria-selected', 'true');
      await expect(tabs.nth(2)).toBeFocused();
      await expect(page.locator('#tab-panel-2')).toBeVisible();
    });

    test('defect class: broken deep links, Ukrainian tab hashes, Back/Forward, or post-interaction scroll hijack', async ({
      page,
    }) => {
      await page.setViewportSize({ width: 1280, height: 900 });

      const cases: Array<[string, number]> = [
        ['#lesson', 0],
        ['#vocabulary', 1],
        ['#activities', 2],
        ['#resources', 3],
        ['#урок', 0],
        ['#словник', 1],
        ['#вправи', 2],
        ['#зошит', 2],
        ['#ресурси', 3],
        ['#tab-panel-0', 0],
        ['#tab-panel-1', 1],
        ['#tab-panel-2', 2],
        ['#tab-panel-3', 3],
        ['#unknown-hash-segment', 0],
      ];

      for (const [hash, expectedIdx] of cases) {
        await page.goto(`${PREVIEW_URL}${L1}${hash}`);
        const expectedTab = page.locator(`#tab-panel-${expectedIdx}-tab`);
        await expect(expectedTab, `hash ${hash}`).toHaveAttribute('aria-selected', 'true');
        await expect(page.locator(`#tab-panel-${expectedIdx}`), `panel for ${hash}`).toBeVisible();
      }

      // Hidden heading inside Activities tab opens Activities and keeps descendant hash.
      await page.goto(`${PREVIEW_URL}${L1}#pronunciation-traps`);
      await expect(page.locator('#tab-panel-2-tab')).toHaveAttribute('aria-selected', 'true');
      await expect(page.locator('#pronunciation-traps')).toBeVisible();
      expect(new URL(page.url()).hash).toBe('#pronunciation-traps');

      // Back and Forward between tabs work.
      await page.goto(`${PREVIEW_URL}${L1}#lesson`);
      await page.locator('#tab-panel-1-tab').click();
      await expect(page.locator('#tab-panel-1-tab')).toHaveAttribute('aria-selected', 'true');
      await page.locator('#tab-panel-2-tab').click();
      await expect(page.locator('#tab-panel-2-tab')).toHaveAttribute('aria-selected', 'true');

      await page.goBack();
      await expect(page.locator('#tab-panel-1-tab')).toHaveAttribute('aria-selected', 'true');
      await page.goForward();
      await expect(page.locator('#tab-panel-2-tab')).toHaveAttribute('aria-selected', 'true');

      // Nothing scrolls the page back after the learner has started using it, even
      // while late-mounting exercises hydrate and change page height.
      await page.addInitScript(() => {
        const w = window as unknown as { __tpScrollCalls?: number };
        w.__tpScrollCalls = 0;
        const origScrollIntoView = Element.prototype.scrollIntoView;
        Element.prototype.scrollIntoView = function (...args: Parameters<Element['scrollIntoView']>) {
          w.__tpScrollCalls = (w.__tpScrollCalls ?? 0) + 1;
          return origScrollIntoView.apply(this, args);
        };
        const origScrollTo = window.scrollTo.bind(window);
        window.scrollTo = ((...args: unknown[]) => {
          w.__tpScrollCalls = (w.__tpScrollCalls ?? 0) + 1;
          return (origScrollTo as (...a: unknown[]) => void)(...args);
        }) as typeof window.scrollTo;
      });
      await page.goto(`${PREVIEW_URL}${L1}#sound-first-letter-second`);
      await expect(page.locator('#sound-first-letter-second')).toBeVisible();

      // Simulate learner interaction and move down the lesson.
      await page.evaluate(() => {
        window.dispatchEvent(new Event('pointerdown'));
        window.scrollBy({ top: 800, behavior: 'instant' });
      });
      const beforeHydration = await page.evaluate(() => ({
        scrollY: window.scrollY,
        calls: (window as unknown as { __tpScrollCalls?: number }).__tpScrollCalls ?? 0,
      }));
      expect(beforeHydration.scrollY).toBeGreaterThan(200);

      // Wait for exercises in the lesson tab to finish hydrating.
      await expect(page.locator('#tab-panel-0 [data-activity="true-false"]')).toBeVisible();
      const afterHydration = await page.evaluate(() => ({
        scrollY: window.scrollY,
        calls: (window as unknown as { __tpScrollCalls?: number }).__tpScrollCalls ?? 0,
      }));
      expect(afterHydration.calls).toBe(beforeHydration.calls);
      expect(afterHydration.scrollY).toBeGreaterThan(200);
    });

    test('defect class: scripts-off page losing tab names, contents list, prev/next, or exercise notice', async ({
      browser,
    }) => {
      const ctx = await browser.newContext({ javaScriptEnabled: false });
      const page = await ctx.newPage();
      await page.setViewportSize({ width: 1280, height: 900 });

      // Lesson 1 (bilingual)
      await page.goto(`${PREVIEW_URL}${L1}`);
      const tocLinks = page.locator('.tp-noscript-toc a');
      await expect(tocLinks).toHaveCount(4);
      await expect(tocLinks.nth(0)).toContainText('Урок');
      await expect(tocLinks.nth(0)).toContainText('Lesson');
      await expect(tocLinks.nth(2)).toContainText('Вправи');
      await expect(tocLinks.nth(2)).toContainText('Exercises');

      // All four parts are visible one after another under their names.
      for (let i = 0; i < 4; i += 1) {
        await expect(page.locator(`#tab-panel-${i}`)).toBeVisible();
        await expect(page.locator(`#tab-panel-${i} > .tp-panel-heading`)).toBeVisible();
      }

      // Vocabulary is readable without scripts, and exercises show reviewed notice.
      await expect(page.locator('[data-tp-noscript-vocab]')).toContainText('звук');
      const noticesL1 = page.locator('[data-tp-noscript-exercise]');
      expect(await noticesL1.count()).toBeGreaterThan(0);
      await expect(noticesL1.first()).toContainText('Для цієї вправи потрібен JavaScript.');
      await expect(noticesL1.first()).toContainText('This exercise needs JavaScript.');

      // Prev/next works without scripts.
      const nextHref = await page.locator('.lesson-next-prev a').first().getAttribute('href');
      expect(nextHref).toBe('/a1-v1/reading-ukrainian/');
      await maybeShot(page, 'lesson1-noscript-1280.png', false);

      // Lesson 35 (Ukrainian only)
      await page.goto(`${PREVIEW_URL}${L35}`);
      const noticesL35 = page.locator('[data-tp-noscript-exercise]');
      expect(await noticesL35.count()).toBeGreaterThan(0);
      await expect(noticesL35.first()).toContainText('Для цієї вправи потрібен JavaScript.');
      await expect(noticesL35.first()).not.toContainText('This exercise needs JavaScript.');
      await expect(page.locator('.tp-noscript-toc a').nth(0)).not.toContainText('Lesson');

      await ctx.close();
    });

    test('defect class: lesson 34 vs 35 button language boundary or site locale switch leakage', async ({
      page,
    }) => {
      await page.setViewportSize({ width: 1280, height: 900 });

      // Seed localStorage to 'en' to verify A1 lessons ignore the site language switch.
      await page.addInitScript(() => {
        window.localStorage.setItem('lu-chrome-locale', 'en');
      });

      // Lesson 34: bilingual (Ukrainian + English below).
      await page.goto(`${PREVIEW_URL}${L34}`);
      await expect(page.locator('.tp-reader')).toHaveAttribute('data-tp-ui-cue', 'paired');
      await expect(page.locator('#tab-panel-0-tab small[lang="en"]')).toHaveText('Lesson');
      const fillInCheck34 = page.locator('.tp-exercise-slot button', { hasText: 'Перевірити' }).first();
      await expect(fillInCheck34).toBeVisible();
      await expect(fillInCheck34).toHaveAttribute('data-tp-en-cue', 'Check');
      await maybeShot(page, 'lesson34-paired-tabs-1280.png', false);
      await fillInCheck34.scrollIntoViewIfNeeded();
      await maybeShot(page, 'lesson34-paired-buttons-1280.png', false);

      // Clicking the site locale toggle must NOT switch lesson 34 controls to English-only.
      const toggle34 = page.locator('#lu-locale-toggle');
      if (await toggle34.count()) {
        await toggle34.click();
        await expect(fillInCheck34).toHaveText('Перевірити');
        await expect(fillInCheck34).toHaveAttribute('data-tp-en-cue', 'Check');
      }

      // Lesson 35: Ukrainian only (no English cues on tabs or buttons), while English
      // lesson instructions remain intact.
      await page.goto(`${PREVIEW_URL}${L35}`);
      await expect(page.locator('.tp-reader')).toHaveAttribute('data-tp-ui-cue', 'uk');
      await expect(page.locator('#tab-panel-0-tab small[lang="en"]')).toHaveCount(0);
      await expect(page.locator('#tab-panel-0-tab')).toHaveText('Урок');
      await expect(page.locator('#tab-panel-2-tab')).toHaveText('Вправи');

      const fillInCheck35 = page.locator('.tp-exercise-slot button', { hasText: 'Перевірити' }).first();
      await expect(fillInCheck35).toBeVisible();
      expect(await fillInCheck35.getAttribute('data-tp-en-cue')).toBeNull();
      // English instruction inside the lesson stays intact.
      await expect(page.locator('.tp-reader')).toContainText('Choose the');
      await maybeShot(page, 'lesson35-uk-only-tabs-1280.png', false);
      await fillInCheck35.scrollIntoViewIfNeeded();
      await maybeShot(page, 'lesson35-uk-only-buttons-1280.png', false);
    });

    test('defect class: broken exercise wrong -> retry -> right flow on lesson 1', async ({ page }) => {
      await page.setViewportSize({ width: 1280, height: 900 });
      await page.goto(`${PREVIEW_URL}${L1}`);

      // Locate the FillIn exercise in Lesson tab ("First conversations").
      const fillIn = page.locator('[data-tp-exercise-type="fill-in"]').first();
      await fillIn.scrollIntoViewIfNeeded();

      const selects = fillIn.locator('select');
      const count = await selects.count();
      expect(count).toBe(6);

      // Select a deliberately wrong answer for blank 0 and valid answers for the rest.
      const wrongChoices = ['Молоко́', 'До́бре', 'зва́ти', 'зва́ти', 'поба́чення', 'до́бре'];
      for (let i = 0; i < count; i += 1) {
        await selects.nth(i).selectOption(wrongChoices[i]);
      }

      const checkBtn = fillIn.locator('button', { hasText: 'Перевірити' });
      await expect(checkBtn).toHaveAttribute('data-tp-en-cue', 'Check');
      await checkBtn.click();

      // Wrong answer reveals correction hint & Try Again button.
      await expect(fillIn).toContainText('Правильно: Приві́т');
      const retryBtn = fillIn.locator('button', { hasText: 'Спробувати знову' });
      await expect(retryBtn).toBeVisible();
      await expect(retryBtn).toHaveAttribute('data-tp-en-cue', 'Try again');
      await maybeShot(page, 'lesson1-exercise-wrong.png', false);

      // Retry unlocks the blanks and lets the learner answer right.
      await retryBtn.click();
      const rightChoices = ['Приві́т', 'До́бре', 'зва́ти', 'зва́ти', 'поба́чення', 'до́бре'];
      for (let i = 0; i < count; i += 1) {
        await selects.nth(i).selectOption(rightChoices[i]);
      }
      await fillIn.locator('button', { hasText: 'Перевірити' }).click();
      await expect(fillIn).not.toContainText('Правильно: Приві́т');
      await maybeShot(page, 'lesson1-exercise-right.png', false);
    });

    test('defect class: horizontal overflow, broken dark palette, or missing stable addresses across 320/768/1280px', async ({
      page,
    }) => {
      const widths = [320, 768, 1280] as const;
      const themes = ['light', 'dark'] as const;

      for (const theme of themes) {
        for (const width of widths) {
          await page.setViewportSize({ width, height: 900 });
          await page.goto(`${PREVIEW_URL}${L1}?theme=${theme}`);
          await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
          await expect(page.locator('.tp-reader.is-ready')).toBeVisible();

          // No page-wide horizontal overflow.
          const overflow = await page.evaluate(
            () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
          );
          expect(overflow, `overflow at ${width}px ${theme}`).toBeLessThanOrEqual(1);

          // Combining acute stress marks remain intact in rendered lesson prose.
          const bodyText = await page.locator('#tab-panel-0').innerText();
          expect(bodyText).toContain('Приві\u0301т');

          // Stable addresses present on tabs, headings, and exercises.
          await expect(page.locator('[data-tp-anchor="tab:lesson"]')).toHaveCount(1);
          await expect(page.locator('[data-tp-anchor="heading:sound-first-letter-second"]')).toHaveCount(1);
          await expect(page.locator('[data-tp-anchor="exercise:lesson:1"]')).toHaveCount(1);

          await maybeShot(page, `lesson1-${theme}-${width}.png`, false);
        }
      }

      // Also capture Vocabulary, Activities (dark), and Resources at 1280px & 320px.
      await page.setViewportSize({ width: 1280, height: 900 });
      await page.goto(`${PREVIEW_URL}${L1}?theme=light#vocabulary`);
      await expect(page.locator('#tab-panel-1')).toBeVisible();
      await maybeShot(page, 'lesson1-vocab-light-1280.png', false);

      await page.goto(`${PREVIEW_URL}${L1}?theme=dark#activities`);
      await expect(page.locator('#tab-panel-2')).toBeVisible();
      await maybeShot(page, 'lesson1-activities-dark-1280.png', false);

      await page.goto(`${PREVIEW_URL}${L1}?theme=light#resources`);
      await expect(page.locator('#tab-panel-3')).toBeVisible();
      await maybeShot(page, 'lesson1-resources-light-1280.png', false);
    });

    test('defect class: Trail Post useChromeLocale breaking utility toggle on /practice/ and /lexicon/', async ({
      page,
    }) => {
      await page.setViewportSize({ width: 1280, height: 900 });
      await page.addInitScript(() => {
        window.localStorage.setItem('lu-chrome-locale', 'en');
      });

      for (const route of ['/practice/', '/lexicon/']) {
        await page.goto(`${PREVIEW_URL}${route}`);
        await expect(page.locator('[data-tp-reader="a1"]')).toHaveCount(0);
        await expect(page.locator('html')).toHaveAttribute('data-chrome-locale', 'en');
        const toggle = page.locator('#lu-locale-toggle');
        await expect(toggle).toBeVisible();
        await toggle.click();
        await expect(page.locator('html')).toHaveAttribute('data-chrome-locale', 'uk');
        await toggle.click();
        await expect(page.locator('html')).toHaveAttribute('data-chrome-locale', 'en');
      }
    });
  });
}
