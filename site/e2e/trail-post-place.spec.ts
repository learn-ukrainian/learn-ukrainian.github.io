import { spawn, type ChildProcess } from 'node:child_process';
import { mkdirSync, readFileSync } from 'node:fs';
import { createServer } from 'node:net';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { TRAIL_POST_A1_STORAGE_KEY } from '../src/trail-post/place/store';
import { TRAIL_POST_STRINGS } from '../src/trail-post/strings';
import { expect, test } from './support/hardened-browser.mjs';

const SITE_ROOT = resolve(fileURLToPath(new URL('..', import.meta.url)));
const PREVIEW_SITE_DIR = process.env.TRAIL_POST_PREVIEW_SITE_DIR
  ? resolve(process.env.TRAIL_POST_PREVIEW_SITE_DIR)
  : SITE_ROOT;
const EXTERNAL_PREVIEW_URL = process.env.TRAIL_POST_PREVIEW_URL?.replace(/\/+$/, '') || '';
const SCREENSHOT_DIR = process.env.TRAIL_POST_SCREENSHOT_DIR
  ? resolve(process.env.TRAIL_POST_SCREENSHOT_DIR)
  : '';

function hasBuiltPreview(siteDir: string): boolean {
  try {
    const raw = readFileSync(join(siteDir, 'dist-trail-post', 'trail-post-preview.json'), 'utf8');
    const parsed = JSON.parse(raw) as { mode?: unknown };
    return parsed?.mode === 'preview';
  } catch {
    return false;
  }
}

const HAS_PREVIEW = Boolean(EXTERNAL_PREVIEW_URL) || hasBuiltPreview(PREVIEW_SITE_DIR);

async function getFreeLoopbackPort(): Promise<number> {
  return new Promise((resolvePort, rejectPort) => {
    const probe = createServer();
    probe.once('error', rejectPort);
    probe.listen(0, '127.0.0.1', () => {
      const addr = probe.address();
      if (!addr || typeof addr === 'string') {
        probe.close();
        rejectPort(new Error('Unable to allocate loopback port for preview:trail-post.'));
        return;
      }
      const { port } = addr;
      probe.close(() => resolvePort(port));
    });
  });
}

async function startAstroPreviewServer(
  siteDir: string,
): Promise<{ child: ChildProcess; baseUrl: string }> {
  const port = await getFreeLoopbackPort();
  const baseUrl = `http://127.0.0.1:${port}`;
  const child = spawn('npm', ['run', 'preview:trail-post', '--', '--port', String(port)], {
    cwd: siteDir,
    stdio: ['ignore', 'pipe', 'pipe'],
  });

  await new Promise<void>((resolveReady, rejectReady) => {
    let logs = '';
    const deadline = setTimeout(() => {
      cleanup();
      child.kill('SIGTERM');
      rejectReady(new Error(`preview:trail-post did not start within 20s:\n${logs}`));
    }, 20_000);

    const onChunk = (chunk: Buffer) => {
      logs += chunk.toString('utf8');
      if (logs.includes(`127.0.0.1:${port}`) || logs.includes(`localhost:${port}`)) {
        cleanup();
        resolveReady();
      }
    };
    const onExit = (code: number | null) => {
      cleanup();
      rejectReady(new Error(`preview:trail-post exited early (${code}):\n${logs}`));
    };
    const onError = (err: Error) => {
      cleanup();
      rejectReady(err);
    };
    const cleanup = () => {
      clearTimeout(deadline);
      child.stdout?.off('data', onChunk);
      child.stderr?.off('data', onChunk);
      child.off('exit', onExit);
      child.off('error', onError);
    };

    child.stdout?.on('data', onChunk);
    child.stderr?.on('data', onChunk);
    child.once('exit', onExit);
    child.once('error', onError);
  });

  return { child, baseUrl };
}

async function stopAstroPreviewServer(child: ChildProcess | null): Promise<void> {
  if (!child || child.exitCode !== null) return;
  child.kill('SIGTERM');
  await new Promise<void>((resolveExit) => {
    const forceTimer = setTimeout(() => {
      child.kill('SIGKILL');
      resolveExit();
    }, 3_000);
    child.once('exit', () => {
      clearTimeout(forceTimer);
      resolveExit();
    });
  });
}

async function maybeShot(page: import('@playwright/test').Page, filename: string): Promise<void> {
  if (!SCREENSHOT_DIR) return;
  mkdirSync(SCREENSHOT_DIR, { recursive: true });
  await page.screenshot({ path: join(SCREENSHOT_DIR, filename), fullPage: false });
}

if (!EXTERNAL_PREVIEW_URL) {
  test('public off-mode build keeps /a1-v1/ and lesson 1 free of Trail Post saved-place controls and storage writes (defect class: off_build_leaks_trail_post_place)', async ({
    page,
  }) => {
    await page.goto('/a1-v1/');
    await expect(page.locator('[data-trail-post-slot]')).toHaveCount(0);
    expect(
      await page.evaluate((key) => window.localStorage.getItem(key), TRAIL_POST_A1_STORAGE_KEY),
    ).toBeNull();

    await page.goto('/a1-v1/sounds-letters-and-hello/');
    await expect(page.locator('[data-trail-post-slot]')).toHaveCount(0);
    expect(
      await page.evaluate((key) => window.localStorage.getItem(key), TRAIL_POST_A1_STORAGE_KEY),
    ).toBeNull();
  });
}

if (HAS_PREVIEW) {
  test.describe('Trail Post A1 saved place end-to-end (preview build)', () => {
    let previewChild: ChildProcess | null = null;
    let previewBaseUrl = EXTERNAL_PREVIEW_URL;

    test.beforeAll(async () => {
      if (!previewBaseUrl) {
        const started = await startAstroPreviewServer(PREVIEW_SITE_DIR);
        previewChild = started.child;
        previewBaseUrl = started.baseUrl;
      }
    });

    test.afterAll(async () => {
      await stopAstroPreviewServer(previewChild);
    });

    for (const profile of [
      { name: 'phone', width: 390, height: 844 },
      { name: 'desktop', width: 1280, height: 900 },
    ] as const) {
      test(`full journey at ${profile.name} (${profile.width}px): Start, notice before save, tab 3 exercise, close, reopen, Continue with focus, normal link stays put (defect class: resume_journey_broken_at_viewport)`, async ({
        browser,
      }) => {
        const context = await browser.newContext({
          viewport: { width: profile.width, height: profile.height },
        });
        const pageErrors: string[] = [];
        const externalRequests: string[] = [];

        const attachGuards = (p: import('@playwright/test').Page) => {
          p.on('pageerror', (err) => pageErrors.push(err.message));
          p.on('request', (req) => {
            const url = req.url();
            if (!url.startsWith(previewBaseUrl) && !url.startsWith('data:') && !url.startsWith('blob:')) {
              externalRequests.push(url);
            }
          });
        };

        try {
          const page = await context.newPage();
          attachGuards(page);

          // 1. Fresh home -> Start visible, no Continue, nothing stored.
          await page.goto(`${previewBaseUrl}/a1-v1/`);
          await expect(page.locator('[data-tp-start-action]')).toBeVisible();
          await expect(page.locator('[data-tp-continue-action]')).toHaveCount(0);
          expect(
            await page.evaluate((key) => window.localStorage.getItem(key), TRAIL_POST_A1_STORAGE_KEY),
          ).toBeNull();

          // 2. Click Start -> Lesson 1; scrolling saves nothing; shared-computer notice visible.
          await page.locator('[data-tp-start-action]').click();
          await page.waitForURL(/\/a1-v1\/sounds-letters-and-hello\/$/);
          await page.evaluate(() => window.scrollTo(0, 400));
          expect(
            await page.evaluate((key) => window.localStorage.getItem(key), TRAIL_POST_A1_STORAGE_KEY),
          ).toBeNull();

          const placeBar = page.locator('[data-trail-post-slot="lesson-saved-place"] .tp-place-bar');
          await page.evaluate(() => window.scrollTo(0, 0));
          await expect(placeBar).toBeVisible();
          await expect(placeBar).toContainText(TRAIL_POST_STRINGS.saveNotice.uk);
          await expect(placeBar).toContainText(TRAIL_POST_STRINGS.saveNotice.en);
          await maybeShot(page, `place-${profile.name}-1-notice-before-save.png`);

          // 3. Open third tab (Activities / Вправи) and interact with an exercise once hydrated.
          const thirdTab = page.locator('.tp-reader [role="tab"]').nth(2);
          await thirdTab.click();
          await expect(thirdTab).toHaveAttribute('aria-selected', 'true');

          const targetSlot = page.locator('#tab-panel-2 .tp-exercise-slot[data-tp-anchor]').first();
          await expect(targetSlot).toBeVisible();
          const expectedAnchor = await targetSlot.getAttribute('data-tp-anchor');
          const expectedSlotId = await targetSlot.getAttribute('id');
          expect(expectedAnchor).toMatch(/^exercise:activities:\d+$/);

          // Wait for client:only React island inside the exercise slot to hydrate a real interactive button.
          const interactiveControl = targetSlot.locator('button').first();
          await expect(interactiveControl).toBeVisible();
          await interactiveControl.click();

          // Verify saved record contains only allowed metadata (no answer/score).
          const savedRaw = await page.evaluate(
            (key) => window.localStorage.getItem(key),
            TRAIL_POST_A1_STORAGE_KEY,
          );
          expect(savedRaw).not.toBeNull();
          const saved = JSON.parse(savedRaw!);
          expect(Object.keys(saved).sort()).toEqual([
            'anchor',
            'course',
            'enabled',
            'lesson',
            'tab',
            'updatedAt',
            'version',
          ]);
          expect(saved.version).toBe(1);
          expect(saved.course).toBe('a1-v1');
          expect(saved.enabled).toBe(true);
          expect(saved.lesson).toBe('sounds-letters-and-hello');
          expect(saved.tab).toBe('activities');
          expect(saved.anchor).toBe(expectedAnchor);
          await maybeShot(page, `place-${profile.name}-2-tab3-exercise-saved.png`);

          // 4. Close the page, reopen in a fresh page on A1 home -> Continue names Lesson 1.
          await page.close();
          const reopened = await context.newPage();
          attachGuards(reopened);

          await reopened.goto(`${previewBaseUrl}/a1-v1/`);
          const continueBtn = reopened.locator('[data-tp-continue-action]');
          await expect(continueBtn).toBeVisible();
          const homeSlot = reopened.locator('#tp-home-resume-slot');
          await expect(homeSlot).toContainText('01');
          await expect(homeSlot).toContainText(TRAIL_POST_STRINGS.continueFromStopped.uk);
          const overflowHome = await reopened.evaluate(
            () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
          );
          expect(overflowHome).toBe(false);
          await maybeShot(reopened, `place-${profile.name}-3-home-continue.png`);

          // 5. Click Continue -> returns to Lesson 1, tab 3, saved exercise, with keyboard focus there.
          await continueBtn.click();
          await reopened.waitForURL(/\/a1-v1\/sounds-letters-and-hello\//);
          await expect(reopened.locator('.tp-reader [role="tab"]').nth(2)).toHaveAttribute(
            'aria-selected',
            'true',
          );
          const resumedSlot = reopened.locator(`#${expectedSlotId}`);
          await expect(resumedSlot).toBeVisible();
          await expect(resumedSlot.locator('button').first()).toBeVisible();
          await expect
            .poll(async () =>
              reopened.evaluate((id) => {
                const el = document.getElementById(id);
                const active = document.activeElement;
                return Boolean(el && active && (active === el || el.contains(active)));
              }, expectedSlotId!),
            )
            .toBe(true);

          const overflowLesson = await reopened.evaluate(
            () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
          );
          expect(overflowLesson).toBe(false);
          await maybeShot(reopened, `place-${profile.name}-4-resumed-focus.png`);

          // 6. Normal link to Lesson 1 always opens tab 0 (never warps to saved tab 3).
          await reopened.goto(`${previewBaseUrl}/a1-v1/sounds-letters-and-hello/`);
          await expect(reopened.locator('.tp-reader [role="tab"]').nth(0)).toHaveAttribute(
            'aria-selected',
            'true',
          );

          expect(pageErrors).toEqual([]);
          expect(externalRequests).toEqual([]);
        } finally {
          await context.close();
        }
      });
    }

    test('switch off, confirmed clear preserving unrelated storage keys byte for byte, and missing-place degradation (defect class: switch_off_clear_or_degradation_broken)', async ({
      browser,
    }) => {
      const context = await browser.newContext({ viewport: { width: 1280, height: 900 } });
      const pageErrors: string[] = [];
      try {
        const page = await context.newPage();
        page.on('pageerror', (err) => pageErrors.push(err.message));

        await page.goto(`${previewBaseUrl}/a1-v1/sounds-letters-and-hello/`);

        // Seed unrelated storage keys (practice results, word cards, theme, language).
        const unrelatedKeys: Record<string, string> = {
          'lu-theme': 'dark',
          'lu-chrome-locale': 'en',
          'lu-lexicon-srs': '{"cards":{"42":{"due":1790000000,"reps":3}}}',
          'lu-lexicon-practice-streak': '{"count":5,"lastDate":"2026-12-15"}',
          'lu-practice-session': '{"deck":"a1","index":2}',
          skipgc: 't',
        };
        await page.evaluate((entries) => {
          for (const [k, v] of Object.entries(entries)) {
            window.localStorage.setItem(k, v);
          }
        }, unrelatedKeys);

        // Save a place on tab 3.
        await page.locator('.tp-reader [role="tab"]').nth(2).click();
        expect(
          await page.evaluate((key) => window.localStorage.getItem(key), TRAIL_POST_A1_STORAGE_KEY),
        ).not.toBeNull();

        // Switch off -> stops saving immediately and stays off after reload.
        await page.locator('[data-tp-place-action="stop"]').click();
        await expect(page.locator('[data-tp-place-status="no-save"]')).toBeVisible();
        await page.locator('.tp-reader [role="tab"]').nth(3).click();
        const afterStopTab = await page.evaluate(
          (key) => JSON.parse(window.localStorage.getItem(key)!),
          TRAIL_POST_A1_STORAGE_KEY,
        );
        expect(afterStopTab.enabled).toBe(false);
        expect(afterStopTab.tab).toBe('activities');

        await page.reload();
        await expect(page.locator('[data-tp-place-status="no-save"]')).toBeVisible();
        await maybeShot(page, 'place-desktop-5-switched-off.png');

        // Confirm clears the position while keeping the explicit opt-out.
        await page.locator('[data-tp-place-action="clear-open"]').click();
        await expect(page.locator('[data-tp-place-confirm="open"]')).toBeVisible();
        await page.locator('[data-tp-place-action="clear-cancel"]').click();
        expect(
          await page.evaluate((key) => window.localStorage.getItem(key), TRAIL_POST_A1_STORAGE_KEY),
        ).not.toBeNull();

        await page.locator('[data-tp-place-action="clear-open"]').click();
        await page.locator('[data-tp-place-action="clear-confirm"]').click();
        await page.reload();
        await expect(page.locator('[data-tp-place-status="no-save"]')).toBeVisible();
        await page.locator('.tp-reader [role="tab"]').nth(1).click();
        expect(await page.evaluate(
          (key) => JSON.parse(window.localStorage.getItem(key)!),
          TRAIL_POST_A1_STORAGE_KEY,
        )).toMatchObject({ enabled: false, lesson: null, tab: null, anchor: null });

        // Every unrelated key stays byte-for-byte identical.
        const remaining = await page.evaluate((keys) => {
          const out: Record<string, string | null> = {};
          for (const k of keys) out[k] = window.localStorage.getItem(k);
          return out;
        }, Object.keys(unrelatedKeys));
        expect(remaining).toEqual(unrelatedKeys);

        // Home returns to Start (no Continue button).
        await page.goto(`${previewBaseUrl}/a1-v1/`);
        await expect(page.locator('[data-tp-continue-action]')).toHaveCount(0);
        await expect(page.locator('[data-tp-start-action]')).toBeVisible();
        await maybeShot(page, 'place-desktop-6-cleared-home-start.png');

        // Missing-place degradations:
        // (a) Missing anchor -> saved tab + notice
        await page.evaluate((key) => {
          window.localStorage.setItem(
            key,
            JSON.stringify({
              version: 1,
              course: 'a1-v1',
              enabled: true,
              lesson: 'sounds-letters-and-hello',
              tab: 'activities',
              anchor: 'exercise:activities:999',
              updatedAt: '2026-12-15T16:30:00.000Z',
            }),
          );
        }, TRAIL_POST_A1_STORAGE_KEY);
        await page.goto(`${previewBaseUrl}/a1-v1/sounds-letters-and-hello/?tp-resume=1#tp-ex-activities-999`);
        await expect(page.locator('.tp-reader [role="tab"]').nth(2)).toHaveAttribute('aria-selected', 'true');
        await expect(page.locator('[data-tp-place-missing-notice="true"]')).toBeVisible();

        // (b) Missing tab -> start of lesson (tab 0) + notice
        await page.evaluate((key) => {
          window.localStorage.setItem(
            key,
            JSON.stringify({
              version: 1,
              course: 'a1-v1',
              enabled: true,
              lesson: 'sounds-letters-and-hello',
              tab: 'nonexistent-tab',
              anchor: null,
              updatedAt: '2026-12-15T16:30:00.000Z',
            }),
          );
        }, TRAIL_POST_A1_STORAGE_KEY);
        await page.goto(`${previewBaseUrl}/a1-v1/sounds-letters-and-hello/?tp-resume=1#nonexistent-tab`);
        await expect(page.locator('.tp-reader [role="tab"]').nth(0)).toHaveAttribute('aria-selected', 'true');
        await expect(page.locator('[data-tp-place-missing-notice="true"]')).toBeVisible();

        // (c) Missing lesson -> A1 home stays on Start and says so
        await page.evaluate((key) => {
          window.localStorage.setItem(
            key,
            JSON.stringify({
              version: 1,
              course: 'a1-v1',
              enabled: true,
              lesson: 'removed-lesson-slug',
              tab: 'lesson',
              anchor: null,
              updatedAt: '2026-12-15T16:30:00.000Z',
            }),
          );
        }, TRAIL_POST_A1_STORAGE_KEY);
        await page.goto(`${previewBaseUrl}/a1-v1/`);
        await expect(page.locator('[data-tp-continue-action]')).toHaveCount(0);
        await expect(page.locator('#tp-home-resume-slot')).toContainText(
          TRAIL_POST_STRINGS.savedPlaceMissing.uk,
        );

        expect(pageErrors).toEqual([]);
      } finally {
        await context.close();
      }
    });

    test('refused storage, damaged record, and two open tabs never break the lesson or resurrect cleared data (defect class: edge_storage_conditions_break_or_resurrect)', async ({
      browser,
    }) => {
      // 1. Refused browser storage
      const refusedCtx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
      await refusedCtx.addInitScript(() => {
        const deny = () => {
          throw new DOMException('Storage blocked', 'SecurityError');
        };
        Storage.prototype.getItem = deny;
        Storage.prototype.setItem = deny;
        Storage.prototype.removeItem = deny;
      });
      const refusedErrors: string[] = [];
      try {
        const p = await refusedCtx.newPage();
        p.on('pageerror', (err) => refusedErrors.push(err.message));

        await p.goto(`${previewBaseUrl}/a1-v1/`);
        await expect(p.locator('[data-tp-start-action]')).toBeVisible();
        await expect(p.locator('#tp-home-resume-slot')).toContainText(TRAIL_POST_STRINGS.noSave.uk);

        await p.goto(`${previewBaseUrl}/a1-v1/sounds-letters-and-hello/`);
        await expect(p.locator('[data-tp-place-status="no-save"]')).toBeVisible();
        await p.locator('.tp-reader [role="tab"]').nth(2).click();
        await expect(p.locator('.tp-reader [role="tab"]').nth(2)).toHaveAttribute('aria-selected', 'true');
        await expect(p.locator('[data-tp-place-status="no-save"]')).toBeVisible();
        await maybeShot(p, 'place-desktop-7-refused-storage.png');
        expect(refusedErrors).toEqual([]);
      } finally {
        await refusedCtx.close();
      }

      // 2. Damaged record
      const corruptCtx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
      const corruptErrors: string[] = [];
      try {
        const p = await corruptCtx.newPage();
        p.on('pageerror', (err) => corruptErrors.push(err.message));

        await p.goto(`${previewBaseUrl}/a1-v1/`);
        await p.evaluate((key) => {
          window.localStorage.setItem(key, '{not-valid-json');
        }, TRAIL_POST_A1_STORAGE_KEY);
        await p.reload();
        await expect(p.locator('[data-tp-continue-action]')).toHaveCount(0);
        await expect(p.locator('#tp-home-resume-slot')).toContainText(TRAIL_POST_STRINGS.noSave.uk);

        await p.goto(`${previewBaseUrl}/a1-v1/sounds-letters-and-hello/`);
        await expect(p.locator('[data-tp-place-status="no-save"]')).toBeVisible();
        await p.locator('.tp-reader [role="tab"]').nth(1).click();
        await expect(p.locator('.tp-reader [role="tab"]').nth(1)).toHaveAttribute('aria-selected', 'true');
        await expect(p.locator('[data-tp-place-status="no-save"]')).toBeVisible();
        await maybeShot(p, 'place-desktop-8-damaged-record.png');
        expect(corruptErrors).toEqual([]);
      } finally {
        await corruptCtx.close();
      }

      // 3. Two open tabs: clearing in Tab B halts Tab A and cleared data never comes back.
      const twoTabCtx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
      const twoTabErrors: string[] = [];
      try {
        const tabA = await twoTabCtx.newPage();
        const tabB = await twoTabCtx.newPage();
        tabA.on('pageerror', (err) => twoTabErrors.push(err.message));
        tabB.on('pageerror', (err) => twoTabErrors.push(err.message));

        await tabA.goto(`${previewBaseUrl}/a1-v1/sounds-letters-and-hello/`);
        await tabB.goto(`${previewBaseUrl}/a1-v1/sounds-letters-and-hello/`);

        // Save in Tab A.
        await tabA.locator('.tp-reader [role="tab"]').nth(2).click();
        await expect(tabB.locator('[data-tp-place-action="clear-open"]')).toBeVisible();

        // Clear in Tab B.
        await tabB.locator('[data-tp-place-action="clear-open"]').click();
        await tabB.locator('[data-tp-place-action="clear-confirm"]').click();
        expect(
          await tabB.evaluate((key) => window.localStorage.getItem(key), TRAIL_POST_A1_STORAGE_KEY),
        ).toBeNull();

        // Tab A reacts immediately via storage event and does NOT resurrect cleared data on new clicks.
        await expect(tabA.locator('[data-tp-place-status="no-save"]')).toBeVisible();
        await tabA.locator('.tp-reader [role="tab"]').nth(3).click();
        expect(
          await tabA.evaluate((key) => window.localStorage.getItem(key), TRAIL_POST_A1_STORAGE_KEY),
        ).toBeNull();
        await maybeShot(tabA, 'place-desktop-9-two-tabs-cleared.png');
        expect(twoTabErrors).toEqual([]);
      } finally {
        await twoTabCtx.close();
      }
    });
  });
}
