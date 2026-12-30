import type { Locator } from '@playwright/test';
import { openLesson } from './support/a1-lesson';
import { expect, test } from './support/hardened-browser.mjs';

/** Where the exercise begins on the screen. */
const top = (exercise: Locator) => exercise.locator('h3').evaluate((title) => title.getBoundingClientRect().top);

/** The element has the focus, stands on the screen and nothing covers any part of it. */
async function hasVisibleFocus(target: Locator) {
  await expect(target).toBeFocused();
  expect(await target.evaluate((item) => {
    const { left, right, top, bottom } = item.getBoundingClientRect();
    const x = (left + right) / 2;
    return top >= 0 && bottom <= innerHeight
      && [top + 2, (top + bottom) / 2, bottom - 2].every((y) => item.contains(document.elementFromPoint(x, y)));
  }), 'the whole focused element is free of every bar on the screen').toBe(true);
}

for (const lesson of ['01', '03']) {
  test(`the sorting exercise of lesson ${lesson} stays in place on a phone (defect class: focus_scrolls_the_exercise_away)`, async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await openLesson(page, `/a1/lesson-${lesson}/`);
    const exercise = page.locator('.exercise:has([data-activity="group-sort"])').first();
    const words = exercise.locator('[data-activity="group-sort-pool"] [data-focus-id]');
    const check = exercise.locator('[data-focus-id="group-sort-check"]');
    const retry = exercise.locator('[data-focus-id="group-sort-retry"]');
    const first = await words.first().getAttribute('data-focus-id');
    const inPlace = async (press: Locator, focused: Locator, step: string) => {
      const before = await top(exercise);
      await press.click();
      await hasVisibleFocus(focused);
      expect(Math.abs((await top(exercise)) - before), `the exercise moves after ${step}`).toBeLessThanOrEqual(8);
    };
    /** Everything goes into the last group: the wrong words get their reasons, which make the exercise much longer. */
    const sortAll = async () => {
      const choice = exercise.locator('[data-activity="group-sort-choice"]').last();
      for (let left = await words.count(); left > 1; left -= 1) {
        await words.first().click();
        await choice.click();
        await expect(words).toHaveCount(left - 1);
      }
      await words.first().click();
      await inPlace(choice, check, 'the last word');
    };

    await exercise.evaluate((item) => scrollTo(0, item.getBoundingClientRect().top + scrollY - 70));
    await sortAll();
    await inPlace(check, retry, '“Check”');
    await inPlace(retry, exercise.locator(`[data-focus-id="${first}"]`), '“Try again”');

    // A learner who has read down to the last reason gets the first word back on the screen.
    await sortAll();
    await check.click();
    await exercise.evaluate((item) => item.scrollIntoView({ block: 'end' }));
    await retry.click();
    await hasVisibleFocus(exercise.locator(`[data-focus-id="${first}"]`));
  });
}

for (const [width, height] of [[320, 568], [390, 844], [1440, 900]] as const) {
  test(`the focused sorting word clears both sticky bars at ${width} px (defect class: focused_word_covered_by_sticky_bar)`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await openLesson(page, '/a1/lesson-01/');
    const exercise = page.locator('.exercise:has([data-activity="group-sort"])').first();
    const words = exercise.locator('[data-activity="group-sort-pool"] [data-focus-id]');
    const choice = exercise.locator('[data-activity="group-sort-choice"]').last();
    for (let left = await words.count(); left > 0; left -= 1) {
      await words.first().click();
      await choice.click();
      await expect(words).toHaveCount(left - 1);
    }
    await exercise.locator('[data-focus-id="group-sort-check"]').click();
    await expect(exercise.locator('[data-activity="group-sort-feedback"]')).toBeVisible();

    // Move forward through the checked words with Tab: every focused word must stay clear of the sticky bottom bar.
    await exercise.evaluate((item) => scrollTo(0, item.getBoundingClientRect().top + scrollY));
    await exercise.locator('[class*="helpButton"]').focus();
    const bucketTiles = exercise.locator('[data-activity="group-sort-buckets"] [data-focus-id]');
    const total = await bucketTiles.count();
    let seen = 0;
    for (let step = 0; step < total * 4 && seen < total; step += 1) {
      await page.keyboard.press('Tab');
      const focusId = await page.evaluate(() => document.activeElement?.closest('[data-activity="group-sort-buckets"]')?.contains(document.activeElement)
        ? document.activeElement.getAttribute('data-focus-id') : null);
      if (!focusId) continue;
      seen += 1;
      await hasVisibleFocus(exercise.locator(`[data-focus-id="${focusId}"]`));
    }
    expect(seen).toBe(total);

    // Move backward with Shift+Tab when an earlier word sits behind the sticky top bar: focus must scroll it into the clear.
    if (width <= 1080) {
      const firstTile = bucketTiles.first();
      await firstTile.evaluate((item) => scrollBy(0, item.getBoundingClientRect().top - 15));
      await bucketTiles.nth(1).focus();
      for (let step = 0; step < 6; step += 1) {
        await page.keyboard.press('Shift+Tab');
        if (await firstTile.evaluate((item) => item === document.activeElement)) break;
      }
      await hasVisibleFocus(firstTile);

      // Other exercise types at 320 px: Shift+Tab back to a control behind the sticky trail bar must uncover it too.
      const quiz = page.locator('.exercise:has([data-activity="quiz-question"])').first();
      const firstOption = quiz.locator('[data-activity="quiz-options"] button').first();
      const secondOption = quiz.locator('[data-activity="quiz-options"] button').nth(1);
      await firstOption.evaluate((item) => scrollBy(0, item.getBoundingClientRect().top - 15));
      await secondOption.focus();
      await page.keyboard.press('Shift+Tab');
      await hasVisibleFocus(firstOption);
    }
  });
}
