import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { AxeBuilder } from '@axe-core/playwright';
import type { Page } from '@playwright/test';
import { expect, test } from './support/hardened-browser.mjs';

// A made-up record: the portal's texts and images must not be stored in this repository.
const record = {
  title: '0000',
  interpretative_edition: '<p>прикладъ рабоу своемоу Ма[рк]ови</p>',
  transcription: null,
  translation_ukr: '<p>Вигаданий переклад для перевірки.</p>',
  translation_eng: '<p>A made-up translation for the test.</p>',
  language: null,
  inscription_iiif_url: 'https://img.dh.gu.se/test/',
  korniienko_image: [{ url: 'https://data.dh.gu.se/test.svg', type_of_image: 'Drawing' }],
};
const image = '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="400"><path d="M50 200h800" stroke="#fff"/></svg>';

async function portal(page: Page, answer: 'up' | 'down' = 'up') {
  await page.route('https://saintsophia.dh.gu.se/**', (route) =>
    route.fulfill({
      status: answer === 'up' ? 200 : 503,
      headers: { 'access-control-allow-origin': '*' },
      json: answer === 'up' ? record : {},
    }),
  );
  await page.route(/^https:\/\/(img|data)\.dh\.gu\.se\//, (route) =>
    route.fulfill({ contentType: 'image/svg+xml', body: image }),
  );
}

for (const width of [1440, 390]) {
  for (const theme of ['light', 'dark'] as const) {
    test(`defect class: the names page is unusable at ${width}px in the ${theme} theme`, async ({ page }) => {
      await page.setViewportSize({ width, height: 844 });
      await portal(page);
      await page.goto(`/sophia-names/?theme=${theme}`);
      await expect(page.locator('#translation')).toHaveText('Вигаданий переклад для перевірки.');
      await expect(page.locator('.pair')).toHaveText('Маркови → Маркові');
      await expect(page.locator('#drawing img')).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
      const small = await page.locator('main button:visible, main input:visible').evaluateAll((targets) =>
        targets.filter((target) => target.getBoundingClientRect().height < 44).map((target) => target.textContent),
      );
      expect(small).toEqual([]);
      const { violations } = await new AxeBuilder({ page }).analyze();
      expect(violations.map(({ id, nodes }) => [id, nodes.map(({ target }) => target)])).toEqual([]);
    });
  }
}

test('defect class: a typed name, a missing name or a shared link leads nowhere', async ({ page }) => {
  await portal(page);
  await page.goto('/sophia-names/#Olena');
  await expect(page.locator('#found h2')).toHaveText('Olena → Олена: 1 напис');
  await page.getByLabel(/Ваше ім’я/).fill('Зенон');
  await page.getByRole('button', { name: 'Знайти' }).click();
  await expect(page.locator('#missing h2')).toHaveText('Ми не знайшли імені «Зенон»');
  await page.locator('#near').getByRole('button', { name: 'Захар' }).click();
  await expect(page.locator('#found h2')).toContainText('Захар: ');
  await page.getByRole('button', { name: 'Наступний напис' }).click();
  await expect(page.locator('#position')).toHaveText(/^2 \/ /);
});

test('defect class: the page keeps visitors away from the portal that made the inscriptions public', async ({ page }) => {
  const record = page.locator('#record');
  await portal(page);
  await page.goto('/sophia-names/');
  await expect(page.locator('h1 ~ .credit a').first()).toHaveAttribute('href', 'https://saintsophia.dh.gu.se/');
  await expect(record).toHaveAttribute('href', 'https://saintsophia.dh.gu.se/inscriptions/id/1926');
  await page.getByRole('button', { name: 'Наступний напис' }).click();
  await expect(page.locator('#position')).toHaveText(/^2 \/ /);
  await expect(record).not.toHaveAttribute('href', /\/1926$/);
  await portal(page, 'down');
  await page.goto('/sophia-names/#Борис');
  await expect(page.locator('#down')).toBeVisible();
  await expect(record).toBeVisible();
});

test('defect class: a portal outage leaves the visitor without a message or a way back', async ({ page }) => {
  await portal(page, 'down');
  await page.goto('/sophia-names/');
  await expect(page.locator('#down')).toContainText('Портал написів Софії зараз не відповідає.');
  await expect(page.locator('#when')).toHaveText('1175–1315');
  await page.unroute('https://saintsophia.dh.gu.se/**');
  await portal(page);
  await page.getByRole('button', { name: /Спробувати ще раз/ }).click();
  await expect(page.locator('#translation')).toBeVisible();
});

test('defect class: a slow portal looks like a broken page', async ({ page }) => {
  await page.clock.install();
  await page.route('https://saintsophia.dh.gu.se/**', () => {});
  await page.goto('/sophia-names/');
  await page.clock.fastForward(5_000);
  await expect(page.locator('#slow')).toBeVisible();
  await page.clock.fastForward(20_000);
  await expect(page.locator('#down')).toBeVisible();
});

test('defect class: the hidden page is linked from another page or the sitemap', () => {
  const linked = readdirSync('dist', { recursive: true, encoding: 'utf8' })
    .filter((file) => /\.(html|xml|txt)$/.test(file) && !file.startsWith(join('sophia-names', 'index')))
    .filter((file) => readFileSync(join('dist', file), 'utf8').includes('/sophia-names/'));
  expect(linked).toEqual([]);
});
