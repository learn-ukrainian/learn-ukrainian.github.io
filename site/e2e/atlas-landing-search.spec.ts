import { writeFile } from 'node:fs/promises';
import { expect, test } from './support/hardened-browser.mjs';

const lookup = '/lexicon/landing-search.json';
const cases = [
  ['ВОДА!', 'вода', 'вода'],
  ['антигістамінні препарати, антигістаміни', 'антигістамінні препарати, антигістаміни', 'антигістамінні-препарати-антигістаміни'],
  ['khlib', 'хліб', 'хліб'],
  ['sontse', 'сонце', 'сонце'],
  ['apple', 'яблуко', 'яблуко'],
  ['month', 'місяць', 'місяць'],
] as const;

for (const width of [390, 1280]) {
  test.describe(`Atlas landing at ${width}px`, () => {
    test.use({ viewport: { width, height: 844 }, hasTouch: true });

    for (const [i, [query, title, slug]] of cases.entries()) {
      test(`guards against dead or misrouted ${slug} links by ${i % 2 ? 'keyboard' : 'touch'}`, async ({ page }, info) => {
        const errors: string[] = [];
        const network: string[] = [];
        page.on('pageerror', error => errors.push(error.message));
        page.on('response', response => {
          const path = new URL(response.url()).pathname;
          if (response.request().isNavigationRequest() || path === lookup || response.status() >= 400) {
            network.push(`${response.status()} ${decodeURIComponent(path)}`);
          }
        });
        const input = page.locator('#atlas-query');
        await page.goto('/lexicon/');
        await expect(input).toBeInViewport({ ratio: 1 });
        await expect(input).toHaveAccessibleName(/Search|Пошук/);
        const box = (await input.boundingBox())!;
        expect(box.y + box.height).toBeLessThan((await page.locator('.lexicon-letter-grid').boundingBox())!.y);
        if (!i) await page.screenshot({ path: info.outputPath('landing.png') });
        await input.fill(query);
        const result = page.locator('#atlas-results a').first();
        const path = `/lexicon/${encodeURIComponent(slug)}/`;
        await expect(result).toHaveAttribute('href', path);
        if (!i) await page.screenshot({ path: info.outputPath('results.png') });
        const navigation = page.waitForResponse(r => r.request().isNavigationRequest() && new URL(r.url()).pathname === path);
        if (i % 2 === 0) await result.tap();
        else {
          if (i === 3) await input.press('ArrowDown');
          await page.keyboard.press('Enter');
        }
        const status = (await navigation).status();
        expect([200, 404]).toContain(status);
        await expect(page).toHaveURL(url => url.pathname === path);
        if (status === 404) await expect(page.locator('[data-atlas-client-article]')).toBeVisible();
        const article = page.locator('[data-word-atlas]');
        await expect(article.locator('h1:visible')).toContainText(title);
        await expect(article.locator('.content-area:visible').first()).toContainText(/\S/);
        await expect(page.locator('[data-word-atlas-state]')).toHaveCount(0);
        if (!i) await page.screenshot({ path: info.outputPath('article.png') });
        await writeFile(info.outputPath('network.json'), JSON.stringify({ width, network, errors }));
        expect(errors).toEqual([]);
      });
    }

    test('browse stays lazy and a failed lookup recovers with only the latest query', async ({ page }, info) => {
      const requests: string[] = [];
      const errors: string[] = [];
      page.on('pageerror', error => errors.push(error.message));
      page.on('request', request => {
        const path = new URL(request.url()).pathname;
        if (path.includes('/lexicon/') && path.includes('search')) requests.push(path);
      });
      await page.goto('/lexicon/');
      const input = page.locator('#atlas-query');
      const label = await page.locator('label[for=atlas-query]').innerText();
      await page.locator('#lu-locale-toggle').click();
      await expect(input).toHaveAccessibleName(label.trim() === 'Search' ? 'Пошук' : 'Search');
      await input.fill('   ');
      await page.getByRole('link', { name: 'О', exact: true }).click();
      await expect(page).toHaveURL(url => url.searchParams.get('letter') === 'О');
      await expect(page.locator('.atlas-index-item').first()).toBeVisible();
      expect(requests).toEqual([]);
      await page.goto('/lexicon/');
      let release!: () => void;
      const gate = new Promise<void>(resolve => { release = resolve; });
      await page.route('**' + lookup, async route => {
        if (requests.length === 1) return route.fulfill({ status: 503 });
        await gate;
        await route.fallback();
      });
      await input.fill('khlib');
      await expect(page.locator('#atlas-error')).toBeVisible();
      await page.locator('#atlas-error button').click();
      await expect(page.locator('#atlas-loading')).toBeVisible();
      await input.fill('apple');
      await input.fill('sontse');
      release();
      await expect(page.locator('#atlas-results a').first()).toContainText('сонце');
      await input.fill('zzzzzzzzzzzzzz');
      await expect(page.locator('#atlas-empty')).toBeVisible();
      await expect(page.locator('#atlas-results li')).toHaveCount(0);
      await input.fill('вода');
      await expect(page.locator('#atlas-results a').first()).toContainText('вода');
      await input.clear();
      await expect(page.locator('#atlas-results li')).toHaveCount(0);
      await expect(page.locator('#atlas-empty')).toBeHidden();
      await writeFile(info.outputPath('retry.json'), JSON.stringify({ width, requests, errors }));
      expect(requests).toEqual([lookup, lookup]);
      expect(errors).toEqual([]);
    });
  });
}
