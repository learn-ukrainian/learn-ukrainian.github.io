import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { AxeBuilder } from '@axe-core/playwright';
import type { Page } from '@playwright/test';
import { expect, test } from './support/hardened-browser.mjs';

// Made-up records: the portal's texts and images must not be stored in this repository.
const record = (id: number, translation: string, more = {}) => ({
  id,
  title: `000${id}`,
  min_year: 1100 + id,
  max_year: 1200,
  panel: { title: '000-00' },
  genre: [{ text: 'Prayer' }],
  interpretative_edition: '<p>прикладъ рабоу своемоу Ма[рк]ови</p>',
  transcription: null,
  translation_ukr: `<p>${translation}</p>`,
  translation_eng: '<p>A made-up translation for Mark.</p>',
  language: null,
  inscription_iiif_url: 'https://img.dh.gu.se/test/',
  korniienko_image: [{ url: 'https://data.dh.gu.se/test.svg', type_of_image: 'Drawing' }],
  ...more,
});
const answers: Record<string, unknown[]> = {
  Марк: [record(1, 'Вигаданий приклад про Марка.'), record(2, 'Вигаданий приклад: рабу своєму Маркови.')],
  Mark: [record(2, 'Вигаданий приклад: рабу своєму Маркови.')],
  Олен: [record(3, 'Вигаданий приклад про Олену.')],
};
const image = '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="400"><path d="M50 200h800" stroke="#fff"/></svg>';

async function portal(page: Page, answer: 'up' | 'down' = 'up') {
  const asked: string[] = [];
  await page.route('https://saintsophia.dh.gu.se/**', (route) => {
    const query = new URL(route.request().url()).searchParams.get('q') ?? '';
    asked.push(query);
    return route.fulfill({
      status: answer === 'up' ? 200 : 503,
      headers: { 'access-control-allow-origin': '*' },
      json: answer === 'up' ? { results: answers[query] ?? [] } : {},
    });
  });
  await page.route(/^https:\/\/(img|data)\.dh\.gu\.se\//, (route) =>
    route.fulfill({ contentType: 'image/svg+xml', body: image }),
  );
  return asked;
}

for (const width of [1440, 390]) {
  for (const theme of ['light', 'dark'] as const) {
    test(`defect class: the names page is unusable at ${width}px in the ${theme} theme`, async ({ page }) => {
      await page.setViewportSize({ width, height: 844 });
      await portal(page);
      await page.goto(`/sophia-names/?theme=${theme}`);
      await expect(page.locator('#found h2')).toHaveText('Марко: 2 написи');
      await expect(page.locator('.pair')).toHaveText('Маркови → Маркові');
      await expect(page.locator('#drawing img')).toBeVisible();
      await page.locator('.women').scrollIntoViewIfNeeded();
      await expect(page.locator('.women li').first()).toContainText('Вигаданий приклад про Олену.');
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
  const asked = await portal(page);
  await page.goto('/sophia-names/#Mark');
  await expect(page.locator('#found h2')).toHaveText('Mark: 1 напис');
  await page.getByLabel(/Ваше ім’я/).fill('Зенон');
  await page.getByRole('button', { name: 'Знайти' }).click();
  await expect(page.locator('#missing h2')).toHaveText('Ми не знайшли імені «Зенон»');
  await page.getByRole('button', { name: 'Олена' }).first().click();
  await expect(page.locator('#translation')).toHaveText('Вигаданий приклад про Олену.');
  expect(asked.slice(0, 3)).toEqual(['Mark', 'Зенон', 'Олен']);
  await page.getByLabel(/Ваше ім’я/).fill('О');
  await page.getByRole('button', { name: 'Знайти' }).click();
  await expect(page.locator('#missing h2')).toHaveText('Ми не знайшли імені «О»');
  expect(asked).not.toContain('О');
});

test('defect class: a late answer replaces the name the visitor asked for last', async ({ page }) => {
  await portal(page);
  let release = () => {};
  const held = new Promise<void>((resolve) => { release = resolve; });
  await page.route(/[?&]q=%D0%9C%D0%B0%D1%80%D0%BA$/, async (route) => { await held; await route.fallback().catch(() => {}); });
  await page.goto('/sophia-names/');
  await expect(page.locator('#wait')).toBeVisible();
  await page.getByRole('button', { name: 'Олена' }).first().click();
  await expect(page.locator('#found h2')).toHaveText('Олена: 1 напис');
  release();
  await page.waitForTimeout(300);
  await expect(page.locator('#found h2')).toHaveText('Олена: 1 напис');
});

test('defect class: the page keeps visitors away from the portal that made the inscriptions public', async ({ page }) => {
  const link = page.locator('#record');
  await portal(page);
  await page.goto('/sophia-names/');
  await expect(page.locator('h1 ~ .credit a').first()).toHaveAttribute('href', 'https://saintsophia.dh.gu.se/');
  await expect(link).toHaveAttribute('href', 'https://saintsophia.dh.gu.se/inscriptions/id/2');
  await page.getByRole('button', { name: 'Наступний напис' }).click();
  await expect(page.locator('#position')).toHaveText('2 / 2');
  await expect(link).toHaveAttribute('href', 'https://saintsophia.dh.gu.se/inscriptions/id/1');
});

test('defect class: a portal outage leaves the visitor without a message or a way back', async ({ page }) => {
  await portal(page, 'down');
  await page.goto('/sophia-names/');
  await expect(page.locator('#down')).toContainText('Портал написів Софії зараз не відповідає');
  await expect(page.locator('#found')).toBeHidden();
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
