// The card with a real line by a Ukrainian writer, on its hidden test page.
import { AxeBuilder } from '@axe-core/playwright';
import { axeViolations } from './support/axe';
import { expect, test } from './support/hardened-browser.mjs';

const path = '/preview/first-lines/';

for (const width of [390, 1440])
  for (const theme of ['light', 'dark'])
    test(`the cards fit and can be read at ${width}px ${theme} (defect class: card_overflow_or_low_contrast)`, async ({
      page,
    }) => {
      await page.setViewportSize({ width, height: 900 });
      await page.goto(`${path}?theme=${theme}`);
      await expect(page.locator('.first-line').first()).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
      expect(await axeViolations(page, new AxeBuilder({ page }).include('.first-lines'))).toEqual(
        [],
      );
    });

test('without JavaScript, the keyboard opens the scene and turns on the stress marks (defect class: card_needs_script_or_mouse)', async ({
  browser,
}) => {
  // Its own context: the launcher reads a page of Chrome with a script, so the whole test cannot run without one.
  const context = await browser.newContext({ javaScriptEnabled: false });
  const page = await context.newPage();
  await page.goto(path);
  const card = page.locator('[data-first-line="de-vona"]');
  const plain = card.locator('.plain');
  const marked = card.locator('.marked');
  await expect(plain).toHaveText('Де вона — там і я.');
  await expect(marked).toBeHidden();
  await card.locator('summary').focus();
  await page.keyboard.press('Enter');
  await expect(card.locator('details p')).toBeVisible();
  await page.keyboard.press('Tab');
  await page.keyboard.press('Space');
  await expect(marked).toHaveText('Де вона\u0301 — там і я.');
  await expect(plain).toBeHidden();
  await context.close();
});
