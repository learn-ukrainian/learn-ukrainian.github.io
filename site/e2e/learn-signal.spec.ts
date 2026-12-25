// What the visit counter really gets from a reader in a browser. No request leaves the host:
// the test browser refuses the counter's address, and the tests read what the page tried to send.
import { AxeBuilder } from '@axe-core/playwright';
import type { Page } from '@playwright/test';
import { axeViolations } from './support/axe';
import { expect, test } from './support/hardened-browser.mjs';

const LIFE = '/bio/roksolana/';
const LESSON = '/hist/kyiv-1240/';
const COUNTER = 'learn-ukrainian.goatcounter.com';

/** Everything the page tries to tell the counter. Visits from this host count only here. */
async function listen(page: Page) {
  const sent: Record<string, string>[] = [];
  page.on('request', (request) => {
    const url = new URL(request.url());
    if (url.hostname === COUNTER) sent.push(Object.fromEntries(url.searchParams));
  });
  await page.addInitScript(() => {
    (window as { goatcounter?: object }).goatcounter = { allow_local: true };
  });
  return { sent, paths: () => sent.map(({ p }) => p) };
}

/** Go down the story in steps of half a screen, `seconds` on each. */
async function readStory(page: Page, seconds: number) {
  await page.evaluate(() => document.fonts.ready);
  const steps = await page.evaluate(() => {
    const parts = [...document.querySelectorAll('.chapter, .l-part')];
    const after = parts.findIndex((part) => part.querySelector('.l-map, .l-dates'));
    const end = (after > 0 ? parts[after - 1] : parts.at(-1)!).getBoundingClientRect().bottom;
    return Math.ceil(end / (innerHeight / 2));
  });
  for (let step = 0; step <= steps; step++) {
    await page.evaluate((y) => scrollTo({ top: (y * innerHeight) / 2, behavior: 'instant' }), step);
    await page.clock.runFor(seconds * 1000);
  }
}

for (const path of [LIFE, LESSON]) {
  test(`${path} read on a phone tells the counter half and end, and nothing about the reader`, async ({
    page,
  }) => {
    const { sent, paths } = await listen(page);
    await page.clock.install();
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(path + '?theme=dark');
    await expect.poll(paths).toEqual([path]);
    await readStory(page, 20);
    const name = path.slice(0, -1);
    await expect.poll(paths).toEqual([path, 'half:' + name, 'end:' + name]);
    for (const event of sent.slice(1))
      expect(Object.keys(event).sort()).toEqual(['b', 'e', 'p', 'rnd', 's']);
  });

  test(`${path} scrolled through in a hurry is a visit and no more`, async ({ page }) => {
    const { paths } = await listen(page);
    await page.clock.install();
    await page.goto(path);
    await expect.poll(paths).toEqual([path]);
    await readStory(page, 1);
    await page.clock.runFor(600_000);
    expect(paths()).toEqual([path]);
  });
}

test('finished exercises and the way to another page are told once each', async ({ page }) => {
  const { paths } = await listen(page);
  await page.goto(LIFE);
  await expect.poll(paths).toEqual([LIFE]);
  await page.locator('#practice > summary').click();
  const picks = page.locator('#practice [data-pick]');
  const count = await picks.count();
  expect(count).toBeGreaterThan(1);
  for (let i = 0; i < count; i++) {
    expect(paths()).toEqual([LIFE]);
    // A task may wait behind a tab.
    const panel = await picks.nth(i).evaluate((pick) => pick.closest('[role=tabpanel]')?.id);
    if (panel) await page.locator(`[role=tab][aria-controls="${panel}"]`).click();
    await picks.nth(i).locator('.card').first().click();
  }
  await expect.poll(paths).toEqual([LIFE, 'exercises:/bio/roksolana']);
  await page.locator('.site-footer a[href="/privacy/"]').click();
  await expect(page).toHaveURL('/privacy/');
  await expect
    .poll(paths)
    .toEqual([LIFE, 'exercises:/bio/roksolana', 'next:/bio/roksolana', '/privacy/']);
});

test('a searched word never reaches the counter', async ({ page }) => {
  const { sent } = await listen(page);
  await page.goto('/search/?q=taiemne');
  await expect.poll(() => sent.length).toBe(1);
  await page.evaluate((href) => location.assign(href), LIFE);
  await expect.poll(() => sent.length).toBe(2);
  expect(sent.map(({ p }) => p)).toEqual(['/search/', LIFE]);
  expect(JSON.stringify(sent)).not.toContain('taiemne');
});

for (const wish of ['doNotTrack', 'globalPrivacyControl']) {
  test(`a browser with ${wish} is not counted at all`, async ({ page }) => {
    const { sent } = await listen(page);
    const asked: string[] = [];
    page.on('request', (request) => asked.push(new URL(request.url()).pathname));
    await page.addInitScript((name) => {
      Object.defineProperty(navigator, name, { value: name === 'doNotTrack' ? '1' : true });
    }, wish);
    await page.goto(LIFE, { waitUntil: 'networkidle' });
    await page.locator('.site-footer a[href="/privacy/"]').click();
    await expect(page).toHaveURL('/privacy/');
    expect(asked).not.toContain('/count.js');
    expect(sent).toEqual([]);
  });
}

test('our own visits on this host are not counted, and a blocked counter breaks nothing', async ({
  page,
}) => {
  const errors: string[] = [];
  const sent: string[] = [];
  page.on('pageerror', (error) => errors.push(error.message));
  page.on('request', (request) => {
    if (new URL(request.url()).hostname === COUNTER) sent.push(request.url());
  });
  const loaded = page.waitForResponse('**/count.js');
  await page.goto(LIFE);
  await loaded;
  await page.locator('#theme').click();

  await page.route('**/count.js', (route) => route.abort());
  await page.clock.install();
  await page.goto(LIFE);
  await readStory(page, 20);
  await page.locator('#nextCh, #prev').first().click();
  await page.locator('.site-footer a[href="/privacy/"]').click();
  await expect(page).toHaveURL('/privacy/');
  expect(sent).toEqual([]);
  expect(errors).toEqual([]);
});

test('a reader can switch the counter off and on, and the box shows which it is', async ({
  page,
}) => {
  const { paths } = await listen(page);
  const box = page.locator('#off');
  await page.goto('/privacy/');
  await expect.poll(paths).toEqual(['/privacy/']);
  await expect(box).not.toBeChecked();
  await box.check();
  await page.goto(LIFE, { waitUntil: 'networkidle' });
  await page.goto('/privacy/', { waitUntil: 'networkidle' });
  await expect(box).toBeChecked();
  expect(paths()).toEqual(['/privacy/']);
  await box.uncheck();
  await page.goto(LIFE);
  await expect.poll(paths).toEqual(['/privacy/', LIFE]);
});

test('a browser that keeps nothing does not show the counter as switched off', async ({ page }) => {
  await page.addInitScript(() => {
    Storage.prototype.setItem = () => {
      throw new DOMException('full', 'QuotaExceededError');
    };
  });
  await page.goto('/privacy/');
  await page.locator('#off').click();
  await expect(page.locator('#off')).not.toBeChecked();
  await expect(page.locator('#off')).toBeDisabled();
});

for (const theme of ['light', 'dark']) {
  test(`the privacy page is readable on a phone, ${theme}`, async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/privacy/?theme=' + theme);
    await expect(page.locator('h1')).toHaveText('Що ми рахуємо');
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(
      true,
    );
    expect(await axeViolations(page, new AxeBuilder({ page }))).toEqual([]);
  });
}
