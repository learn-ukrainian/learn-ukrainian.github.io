import type { Page } from '@playwright/test';
import { expect, test } from './support/hardened-browser.mjs';

// A computed family alone cannot detect fallback for just the vowel and acute.
async function checkFace(page: Page, selector: string, weight: string, face: string, stressed = true) {
  const word = page.locator(selector).first();
  await expect(word).toBeVisible();
  if (stressed) await expect(word).toContainText(/\u0301/);
  else await expect(word).toHaveText(/^[\p{Script=Cyrillic}]+$/u);
  await expect(word).toHaveCSS('font-weight', weight);
  await word.evaluate(async (element) => {
    element.getBoundingClientRect();
    await document.fonts.ready;
  });

  const session = await page.context().newCDPSession(page);
  try {
    await session.send('DOM.enable');
    await session.send('CSS.enable');
    const { root } = await session.send('DOM.getDocument');
    const { nodeId } = await session.send('DOM.querySelector', { nodeId: root.nodeId, selector });
    const { fonts } = await session.send('CSS.getPlatformFontsForNode', { nodeId });
    console.log(selector, await word.textContent(), weight, fonts);
    expect(fonts).toMatchObject([{ familyName: 'Noto Sans', postScriptName: face, isCustomFont: true }]);
    expect(fonts[0].glyphCount).toBeGreaterThan(0);
  } finally {
    await session.detach();
  }
  const box = await word.boundingBox();
  expect(box!.x).toBeGreaterThanOrEqual(0);
  expect(box!.x + box!.width).toBeLessThanOrEqual(page.viewportSize()!.width + 1);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(page.viewportSize()!.width);
}

for (const width of [390, 1280]) {
  test.describe(`Ukrainian stress at ${width}px`, () => {
    test.use({ viewport: { width, height: 844 } });

    test('Atlas stress and the adjacent plain part of speech use one webfont at 400', async ({ page }) => {
      await page.goto('/lexicon/замок/');
      await checkFace(page, '.word-hero .word-stress', '400', 'NotoSans-Regular');
      await checkFace(page, '.word-hero .word-pos', '400', 'NotoSans-Italic', false);
    });

    test('practice feedback keeps the acute in the bold webfont', async ({ page }) => {
      await page.goto('/practice/');
      await page.locator('button[data-mode="stress"]').click();
      await page.locator('.stress-vowel').first().click();
      await checkFace(page, '[data-testid="practice-stress-feedback"] [lang="uk"]', '800', 'NotoSans-Bold');
    });

    test('archived lesson keeps combining stress in the loaded course face', async ({ page }) => {
      await page.goto('/a1-v1/stress-and-melody/');
      await checkFace(page, 'main strong', '700', 'NotoSans-Bold');
    });
  });
}
