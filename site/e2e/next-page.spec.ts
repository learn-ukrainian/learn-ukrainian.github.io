import { expect, test } from './support/hardened-browser.mjs';

for (const width of [390, 1280]) {
  test(`lesson links open the top in both directions by keyboard and click at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 844 });
    await page.goto('/a1/lesson-01/');
    const main = page.getByRole('main');
    const forward = main.locator('a[rel="next"]');
    const back = main.locator('a[rel="prev"]');
    await expect(back).toHaveCount(0);
    await expect(forward).toHaveCount(2);
    await expect(forward.first()).toHaveAttribute('href', '/a1/lesson-02/');
    await forward.last().focus();
    await expect(forward.last()).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(page).toHaveURL('/a1/lesson-02/');
    await expect(main.getByRole('heading', { level: 1 })).toBeInViewport();
    expect(await page.evaluate(() => scrollY)).toBe(0);
    await expect(back).toHaveCount(2);
    await expect(back.first()).toHaveAttribute('href', '/a1/lesson-01/');
    await back.last().click();
    await expect(page).toHaveURL('/a1/lesson-01/');
    await expect(main.getByRole('heading', { level: 1 })).toBeInViewport();
    expect(await page.evaluate(() => scrollY)).toBe(0);
  });
}

for (const path of ['/bio/danylo-romanovych/', '/hist/khreshchennia-988/']) {
  test(`opening the following story from ${path} gives a keyboard route back to the same place`, async ({ page }) => {
    await page.goto(path);
    const main = page.getByRole('main');
    const onward = main.locator('a[rel="next"]');
    const target = await page.locator('#index a[href^="/"]').getAttribute('href');
    await expect(onward).toHaveCount(2);
    await expect(onward.first()).toHaveAttribute('href', target!);
    await onward.last().click();
    await expect(page).toHaveURL(target!);
    const back = main.locator('a[rel="prev"]');
    await expect(back).toHaveCount(2);
    await expect(back.last()).toHaveAttribute('href', path);
    await back.first().press('Enter');
    await expect(page).toHaveURL(path);
    await expect(main.getByRole('heading', { level: 1 })).toBeInViewport();
  });
}
