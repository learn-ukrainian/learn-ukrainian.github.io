// The entrance with 410 lives, built outside the site.
import { readdirSync, rmSync } from 'node:fs';
import { join } from 'node:path';
import { AxeBuilder } from '@axe-core/playwright';
import type { Page } from '@playwright/test';
import { expect, test } from './support/hardened-browser.mjs';
import { buildEntrance } from '../src/trail-post/entrance/build-fixture.mjs';

test.describe.configure({ mode: 'default' });

let root: string;
const files = new Map<string, string>();
test.beforeAll(async () => {
  test.setTimeout(120_000);
  root = await buildEntrance();
  const dist = join(root, 'dist');
  for (const file of readdirSync(dist, { recursive: true, encoding: 'utf8' }))
    if (/\.(?:html|css|js|webp|svg|woff2?)$/.test(file))
      files.set('/' + file.replace(/index\.html$/, ''), join(dist, file));
});
test.afterAll(() => {
  if (root) rmSync(root, { recursive: true });
});

/** Serve the test build and count the bytes a page asks for, fonts aside. */
async function serve(page: Page, baseURL: string | undefined) {
  const seen = { bytes: 0 };
  await page.route(
    (url) => url.origin === baseURL && files.has(url.pathname),
    (route) => route.fulfill({ path: files.get(new URL(route.request().url()).pathname)! }),
  );
  page.on('response', async (response) => {
    if (!/\.woff2?$/.test(response.url()))
      seen.bytes += (await response.body().catch(() => Buffer.alloc(0))).length;
  });
  return seen;
}

for (const width of [390, 1440])
  for (const theme of ['light', 'dark'] as const)
    test(`hundreds of stories stay readable and light at ${width}px ${theme} (defect class: entrance_overflow_heavy_first_view_or_flat_list)`, async ({
      page,
      baseURL,
    }) => {
      const seen = await serve(page, baseURL);
      await page.setViewportSize({ width, height: 900 });
      await page.goto('/bio/?theme=' + theme, { waitUntil: 'networkidle' });
      expect.soft(seen.bytes).toBeLessThan(300 * 1024);
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
      await expect(page.locator('section.era')).toHaveCount(12);
      await expect(page.locator('.finder li')).toHaveCount(410);
      for (const era of await page.locator('section.era').all())
        expect(await era.locator('.story:visible').count()).toBeLessThanOrEqual(6);
      await expect(page.locator('.era .scene img:visible')).toHaveCount(12);
      const hidden = theme === 'dark' ? '.scene .day' : '.scene .night';
      await expect(page.locator(hidden + ':visible')).toHaveCount(0);
      const { violations } = await new AxeBuilder({ page }).analyze();
      expect(
        violations.filter(({ impact }) => impact === 'serious' || impact === 'critical'),
      ).toEqual([]);
    });

test('a reader finds a story by name, place and year (defect class: story_not_found)', async ({
  page,
  baseURL,
}) => {
  await serve(page, baseURL);
  await page.goto('/bio/');
  const field = page.getByRole('searchbox');
  const rows = page.locator('.finder li:visible');
  await field.fill('скоровода');
  await expect(page.getByRole('status')).toHaveText('Нічого не знайдено.');
  await expect(rows).toHaveCount(0);
  await field.fill('сковорода');
  await expect(rows).toHaveCount(1);
  await expect(rows).toContainText('Григорій Сковорода');
  await field.fill('Гетьманщина Сковорода');
  await expect(rows).toHaveCount(1);
  await field.fill('Галич');
  const inTown = await rows.count();
  expect(inTown).toBeGreaterThan(1);
  await expect(page.getByRole('status')).toHaveText('Знайдено: ' + inTown);
  await field.fill('Галич 1240');
  expect(await rows.count()).toBeGreaterThan(0);
  expect(await rows.count()).toBeLessThan(inTown);
  for (const row of await rows.all()) {
    expect(Number(await row.getAttribute('data-from'))).toBeLessThanOrEqual(1240);
    expect(Number(await row.getAttribute('data-to'))).toBeGreaterThanOrEqual(1240);
  }
  const place = page.locator('.places button').first();
  await place.click();
  await expect(field).toHaveValue((await place.textContent())!);
  expect(await rows.count()).toBeGreaterThan(1);
});

test('the largest era shows all its people, stage by stage (defect class: story_lost_on_era_page)', async ({
  page,
  baseURL,
}) => {
  await serve(page, baseURL);
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto('/bio/');
  const era = page.locator('#resistance');
  const promised = Number((await era.locator('.all').textContent())!.match(/\d+/)![0]);
  await era.locator('.all').click();
  await expect(page).toHaveURL(/\/hist\/era\/resistance\/$/);
  await expect(page.locator('.stage .story')).toHaveCount(promised);
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  await page.locator('.onward a[rel=next]').click();
  await expect(page).toHaveURL(/\/hist\/era\/independence\/$/);
});

test.describe('without JavaScript', () => {
  test.use({ javaScriptEnabled: false });
  test('the plain list opens and links every life with its places (defect class: list_needs_script)', async ({
    page,
    baseURL,
  }) => {
    await serve(page, baseURL);
    await page.goto('/bio/');
    await expect(page.getByRole('searchbox')).toBeHidden();
    await page.locator('.finder summary').click();
    const links = page.locator('.finder li a:visible');
    const hrefs = await links.evaluateAll((all) => all.map((a) => a.getAttribute('href')));
    const lives = readdirSync(join(root, 'src/data/bio/entries'));
    expect(hrefs.sort()).toEqual(lives.map((slug) => '/bio/' + slug + '/').sort());
    await expect(page.locator('.finder li').filter({ hasText: 'Галич' })).not.toHaveCount(0);
  });
});
