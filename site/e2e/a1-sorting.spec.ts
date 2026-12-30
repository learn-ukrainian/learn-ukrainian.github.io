import type { Locator } from '@playwright/test';
import { openLesson } from './support/a1-lesson';
import { expect, test } from './support/hardened-browser.mjs';

/** Where the exercise begins on the screen. */
const top = (exercise: Locator) => exercise.locator('h3').evaluate((title) => title.getBoundingClientRect().top);

/** The element has the focus, stands on the screen and nothing covers it. */
async function hasVisibleFocus(target: Locator) {
  await expect(target).toBeFocused();
  expect(await target.evaluate((item) => {
    const { left, right, top, bottom } = item.getBoundingClientRect();
    return top >= 0 && bottom <= innerHeight && item.contains(document.elementFromPoint((left + right) / 2, (top + bottom) / 2));
  }), 'the focused element is on the screen').toBe(true);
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
