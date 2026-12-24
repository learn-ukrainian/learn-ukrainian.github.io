// The history section: hidden in the public build until a lesson is published, and
// readable on a phone, on a desk, in the dark and by keyboard in a test build.
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync, rmSync } from 'node:fs';
import { join } from 'node:path';
import { AxeBuilder } from '@axe-core/playwright';
import { expect, test } from './support/hardened-browser.mjs';
import { buildFixture } from '../src/trail-post/history/build-fixture.ts';

const LESSONS = 'src/data/history/lessons';
const read = (file: string) => readFileSync(file, 'utf8');
const hash = (file: string) => createHash('sha256').update(readFileSync(file)).digest('hex');
const decode = (text: string) =>
  text
    .replace(/&#x([\da-f]+);/gi, (_, code) => String.fromCodePoint(parseInt(code, 16)))
    .replace(/&#(\d+);/g, (_, code) => String.fromCodePoint(Number(code)))
    .replaceAll('&nbsp;', '\u00a0')
    .replaceAll('&amp;', '&');
const lessons = readdirSync(LESSONS).map((slug) => {
  const text = read(join(LESSONS, slug, 'lesson.json'));
  const { published, period } = JSON.parse(text) as { published: boolean; period: string };
  // Some stories move over their map step by step.
  return { slug, published, period, steps: text.includes('"at": {') };
});

test('an old address of the history course leads to the section', async ({ page }) => {
  await page.goto('/hist/chornobyl/');
  await expect(page).toHaveURL(/\/hist\/$/);
  await expect(page.locator('main h1')).toHaveText('Історія України');
});

test('the public build does not name, link or list an unpublished lesson', () => {
  const drafts = lessons.filter(({ published }) => !published);
  const files = new Set(
    drafts.flatMap(({ slug }) =>
      readdirSync(join(LESSONS, slug))
        .filter((name) => /\.(?:webp|woff2)$/.test(name))
        .map((name) => hash(join(LESSONS, slug, name))),
    ),
  );
  const leaks: string[] = [];
  for (const file of readdirSync('dist', { recursive: true, encoding: 'utf8' })) {
    if (/\.(?:webp|woff2)$/.test(file) && files.has(hash(join('dist', file)))) leaks.push(file);
    if (drafts.some(({ slug }) => file.startsWith('hist/' + slug))) leaks.push(file);
    if (!/\.(?:html|css|svg|m?js|xml|json|md|txt)$/.test(file)) continue;
    const text = decode(read(join('dist', file)));
    // Every list and page of a lesson shows its period line. A title can be an ordinary
    // phrase that a biography uses too.
    for (const { slug, period } of drafts)
      if (text.includes('/hist/' + slug) || text.includes(period)) leaks.push(file + ': ' + slug);
  }
  expect(leaks).toEqual([]);
});

test.describe('test build with every lesson published', () => {
  test.describe.configure({ mode: 'default' });
  let root: string;
  const files = new Map<string, string>();
  test.beforeAll(() => {
    test.setTimeout(120_000);
    root = buildFixture();
    const dist = join(root, 'dist');
    for (const file of readdirSync(dist, { recursive: true, encoding: 'utf8' }))
      if (/\.(?:html|css|js|webp|svg|woff2?)$/.test(file))
        files.set('/' + file.replace(/index\.html$/, ''), join(dist, file));
  });
  test.afterAll(() => {
    if (root) rmSync(root, { recursive: true });
  });
  test.beforeEach(async ({ page, baseURL }) => {
    await page.emulateMedia({ reducedMotion: 'reduce' });
    await page.route(
      (url) => url.origin === baseURL && files.has(url.pathname),
      (route) => route.fulfill({ path: files.get(new URL(route.request().url()).pathname)! }),
    );
  });

  for (const width of [390, 1440])
    for (const theme of ['light', 'dark'] as const)
      test(`every page fits, loads and is accessible at ${width} ${theme}`, async ({ page }) => {
        test.setTimeout(30_000 + lessons.length * 20_000);
        const errors: string[] = [];
        page.on('pageerror', (error) => errors.push(error.message));
        await page.setViewportSize({ width, height: 850 });
        for (const path of ['', ...lessons.map(({ slug }) => slug + '/')]) {
          await page.goto('/hist/' + path + '?theme=' + theme);
          await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
          await page.evaluate(() => {
            for (const fold of document.querySelectorAll('details')) fold.open = true;
          });
          for (const image of await page.locator('main img[src]').all()) {
            await image.scrollIntoViewIfNeeded();
            await image.evaluate((img: HTMLImageElement) => img.decode());
          }
          expect(await page.evaluate(() => document.documentElement.scrollWidth), path).toBe(width);
          const { violations } = await new AxeBuilder({ page }).analyze();
          expect(
            violations
              .filter(({ impact }) => impact === 'serious' || impact === 'critical')
              .map(({ id, nodes }) => path + id + ': ' + nodes[0].target),
          ).toEqual([]);
        }
        expect(errors).toEqual([]);
      });

  test('a reader without a mouse opens a word, a stop, a picture and the contents', async ({
    page,
  }) => {
    await page.goto('/hist/');
    await page.locator('a.start').press('Enter');
    await expect(page).toHaveURL(/\/hist\/[a-z0-9-]+\/$/);

    const word = page.locator('.lesson a.word').first();
    await word.press('Enter');
    await expect(page.locator('#dictionary p')).not.toBeEmpty();
    await page.keyboard.press('Escape');
    await expect(word).toBeFocused();

    const map = page.locator('.l-map').first();
    await map.locator('.stop[tabindex]').first().press('Enter');
    await map.locator('.l-card a.l-go').press('Enter');
    await expect(page.locator('#back')).toBeVisible();
    await page.locator('#back').press('Enter');
    await expect(map).toBeFocused();

    await page.locator('.l-photo').first().press('Enter');
    const picture = page.locator('#zoom img');
    await expect(picture).toBeVisible();
    const before = (await picture.boundingBox())!.width;
    await page.keyboard.press('Tab');
    await page.keyboard.press('Enter');
    await expect(page.locator('#zoom .l-closer')).toHaveAttribute('aria-pressed', 'true');
    expect((await picture.boundingBox())!.width).toBeGreaterThan(before);
    await page.keyboard.press('Escape');

    await page.locator('#contents').press('Enter');
    const link = page.locator('#index a[href^="#"]').nth(2);
    const target = (await link.getAttribute('href'))!;
    await link.press('Enter');
    await expect(page.locator(target)).toBeFocused();
  });

  for (const { slug } of lessons.filter(({ steps }) => steps))
    test(`the story of ${slug} leads to its place on the map by keyboard`, async ({ page }) => {
      await page.goto('/hist/' + slug + '/');
      await page
        .locator('[data-at]')
        .first()
        .evaluate((step) => step.scrollIntoView());
      await expect(page.locator('#here')).toBeVisible();
      await page.locator('#here').press('Enter');
      const map = page.locator('.l-map:focus');
      await expect(map).toHaveCount(1);
      // The card repeats the place from the list, each line once.
      const lines = await map.locator('li.on small').allTextContents();
      expect(await map.locator('.l-card small').allTextContents()).toEqual(lines);
    });
});
