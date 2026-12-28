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
  author: [{ firstname_ukr: 'Вигаданий', lastname_ukr: 'Дослідник', firstname: 'Made-up', lastname: 'Researcher' }],
  interpretative_edition: '<p>прикладъ рабоу своемоу Ма[рк]ови</p>',
  transcription: null,
  translation_ukr: `<p>${translation}</p>`,
  translation_eng: `<p>Made-up English text ${id}.</p>`,
  language: null,
  inscription_iiif_url: 'https://img.dh.gu.se/test/',
  korniienko_image: [
    { url: 'https://data.dh.gu.se/test.svg', year: 2018, type_of_image: 'Drawing', type_of_license: 'CC BY-NC' },
  ],
  ...more,
});
const answers: Record<string, unknown[]> = {
  Марк: [record(1, 'Вигаданий приклад {про} Марка.'), record(2, 'Вигаданий приклад: рабу своєму Маркови.')],
  Олен: [
    record(3, 'Вигаданий приклад про Олену.', {
      korniienko_image: [{ url: 'https://data.dh.gu.se/closed.svg', year: 2018, type_of_image: 'Drawing', type_of_license: 'closed' }],
    }),
  ],
  Йоан: [record(4, 'Вигаданий приклад для Йоанна.')],
  Богдан: [record(5, 'Приклад для Богдана.'), record(6, 'Богдан.')],
  Іван: [record(9, 'Приклад про Івана.', { translation_eng: '' }), record(10, 'Приклад для Івана.')],
  Роман: [record(7, 'Приклад для Романа.'), record(8, 'Приклад із Романою.')],
};
const image = '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="400"><path d="M50 200h800" stroke="#fff"/></svg>';

async function portal(page: Page, answer: 'up' | 'down' = 'up') {
  const seen = { asked: [] as string[], images: [] as string[], most: 0 };
  let open = 0;
  await page.route('https://saintsophia.dh.gu.se/**', async (route) => {
    const query = new URL(route.request().url()).searchParams.get('q') ?? '';
    seen.asked.push(query);
    seen.most = Math.max(seen.most, ++open);
    await new Promise((resolve) => setTimeout(resolve, 20));
    open -= 1;
    await route.fulfill({
      status: answer === 'up' ? 200 : 503,
      headers: { 'access-control-allow-origin': '*' },
      json: answer === 'up' ? { results: answers[query.normalize('NFC')] ?? [] } : {},
    });
  });
  await page.route(/^https:\/\/(img|data)\.dh\.gu\.se\//, (route) => {
    seen.images.push(route.request().url());
    return route.fulfill({ contentType: 'image/svg+xml', body: image });
  });
  return seen;
}

async function type(page: Page, name: string) {
  await page.getByLabel('Ваше ім’я').fill(name);
  await page.getByRole('button', { name: 'Знайти' }).click();
}

for (const width of [1440, 390]) {
  for (const theme of ['light', 'dark'] as const) {
    test(`defect class: the names page is unusable at ${width}px in the ${theme} theme`, async ({ page }) => {
      const errors: string[] = [];
      page.on('console', (message) => { if (message.type() === 'error') errors.push(message.text()); });
      page.on('pageerror', (error) => errors.push(String(error)));
      await page.setViewportSize({ width, height: 844 });
      await portal(page);
      await page.goto(`/sophia-names/?theme=${theme}`);
      await type(page, 'Марко');
      await expect(page.locator('#found h2')).toHaveText('Марко: 2 написи');
      await expect(page.locator('.pair')).toHaveText('Маркови → Маркові');
      await expect(page.locator('#translation mark')).toHaveText('Маркови');
      await expect(page.locator('#translation')).toBeInViewport();
      await expect(page.locator('#photo img')).toBeVisible();
      await expect(page.locator('main')).not.toContainText('English text');
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
      const small = await page.locator('main button:visible, main input:visible').evaluateAll((targets) =>
        targets.filter((target) => target.getBoundingClientRect().height < 44).map((target) => target.textContent),
      );
      expect(small).toEqual([]);
      const { violations } = await new AxeBuilder({ page }).analyze();
      expect(violations.map(({ id, nodes }) => [id, nodes.map(({ target }) => target)])).toEqual([]);
      expect(errors).toEqual([]);
    });
  }
}

test('defect class: the portal is asked before a visitor types, twice for one name, or many times at once', async ({ page }) => {
  const seen = await portal(page);
  await page.goto('/sophia-names/#' + encodeURIComponent('Йоан'));
  await expect(page.getByLabel('Ваше ім’я')).toHaveValue('Йоан');
  await page.mouse.wheel(0, 3000);
  await page.waitForTimeout(300);
  expect([seen.asked, seen.images]).toEqual([[], []]);

  await page.getByLabel('Ваше ім’я').press('Enter');
  await expect(page.locator('#found h2')).toHaveText('Йоан: 1 напис');
  // The portal stores Й in one sign or in two, so the page asks for both, one after the other.
  expect(seen.asked).toEqual(['Йоан', 'Йоан'.normalize('NFD')]);
  expect(seen.most).toBe(1);

  await type(page, 'Марко');
  await expect(page.locator('#found h2')).toHaveText('Марко: 2 написи');
  await page.goBack();
  await expect(page.locator('#found h2')).toHaveText('Йоан: 1 напис');
  await page.reload();
  await expect(page.locator('#found h2')).toHaveText('Йоан: 1 напис');
  await type(page, 'Марко');
  await expect(page.locator('#found h2')).toHaveText('Марко: 2 написи');
  expect(seen.asked).toHaveLength(3);
});

test('defect class: a missing name, a doubtful name, another form or foreign letters get a false answer', async ({ page }) => {
  const seen = await portal(page);
  await page.goto('/sophia-names/');
  await type(page, 'Зенон');
  await expect(page.locator('#missing h2')).toHaveText('Ми не знайшли імені «Зенон»');
  await expect(page.locator('#unclear')).toBeHidden();
  await type(page, 'Богдана');
  await expect(page.locator('#missing h2')).toHaveText('Ми не знайшли імені «Богдана»');
  await expect(page.locator('#unclear')).toBeVisible();
  await type(page, 'Романа');
  await expect(page.locator('#found h2')).toHaveText('Романа: 1 напис');
  await expect(page.locator('#left-out')).toBeVisible();
  await type(page, 'Іоанн');
  await expect(page.locator('#others').getByRole('button', { name: 'Йоан' })).toBeVisible();
  await page.locator('#others').getByRole('button', { name: 'Йоан' }).click();
  await expect(page.locator('#translation')).toHaveText('Вигаданий приклад для Йоанна.');
  const before = seen.asked.length;
  for (const typed of ['Kimberly', 'О', '???']) {
    await type(page, typed);
    await expect(page.locator('#letters')).toBeVisible();
  }
  expect(seen.asked).toHaveLength(before);
});

test('defect class: a late answer replaces the name the visitor asked for last', async ({ page }) => {
  await portal(page);
  let release = () => {};
  const held = new Promise<void>((resolve) => { release = resolve; });
  await page.route(/[?&]q=%D0%9C%D0%B0%D1%80%D0%BA$/, async (route) => { await held; await route.fallback().catch(() => {}); });
  await page.goto('/sophia-names/');
  await type(page, 'Марко');
  await expect(page.locator('#wait')).toBeVisible();
  await page.getByRole('button', { name: 'Олена' }).click();
  await expect(page.locator('#found h2')).toHaveText('Олена: 1 напис');
  release();
  await page.waitForTimeout(300);
  await expect(page.locator('#found h2')).toHaveText('Олена: 1 напис');
});

test('defect class: the Back button leaves a later name on the screen', async ({ page }) => {
  await portal(page);
  await page.goto('/sophia-names/');
  await page.evaluate(() => { location.hash = 'main'; });
  await type(page, 'Марко');
  await expect(page.locator('#found h2')).toHaveText('Марко: 2 написи');
  await page.evaluate(() => { location.hash = 'main'; });
  await expect(page.locator('#found h2')).toHaveText('Марко: 2 написи');
  await type(page, 'Олена');
  await expect(page.locator('#found h2')).toHaveText('Олена: 1 напис');
  await page.goBack();
  await expect(page.locator('#found h2')).toHaveText('Марко: 2 написи');
  await page.goBack();
  await page.goBack();
  await expect(page.locator('#found')).toBeHidden();
  await expect(page.getByLabel('Ваше ім’я')).toHaveValue('');
});

test('defect class: an answer is lost and asked for again when the browser has no room', async ({ page }) => {
  await page.addInitScript(() => { Storage.prototype.setItem = () => { throw new Error('full'); }; });
  const seen = await portal(page);
  await page.goto('/sophia-names/');
  for (const name of ['Марко', 'Олена', 'Марко']) await type(page, name);
  await type(page, 'Олена');
  await expect(page.locator('#found h2')).toHaveText('Олена: 1 напис');
  await type(page, 'Марко');
  await expect(page.locator('#found h2')).toHaveText('Марко: 2 написи');
  const before = seen.asked.length;
  await page.goBack();
  await expect(page.locator('#found h2')).toHaveText('Олена: 1 напис');
  expect(seen.asked).toHaveLength(before);
  await type(page, 'Роман');
  await expect(page.locator('#found h2')).toHaveText('Роман: 1 напис');
  await page.reload();
  await expect(page.locator('#found h2')).toHaveText('Роман: 1 напис');
  // A repeated name, the skip link, and Back each make or open another entry in the tab's history.
  await type(page, 'Олена');
  await page.reload();
  await expect(page.locator('#found h2')).toHaveText('Олена: 1 напис');
  await page.evaluate(() => { location.hash = 'main'; });
  await page.reload();
  await expect(page.locator('#found h2')).toHaveText('Олена: 1 напис');
  await page.goBack();
  await page.goBack();
  await expect(page.locator('#found h2')).toHaveText('Роман: 1 напис');
  await page.reload();
  await type(page, 'Марко');
  await expect(page.locator('#found h2')).toHaveText('Марко: 2 написи');
  expect(seen.asked).toHaveLength(before + 1);
});

test('defect class: a stopped request turns a remembered answer or a message into a false outage', async ({ page }) => {
  await portal(page);
  await page.route(/[?&]q=%D0%9C%D0%B0%D1%80%D0%BA$/, () => {});
  await page.goto('/sophia-names/');
  await page.getByRole('button', { name: 'Олена' }).click();
  await expect(page.locator('#found h2')).toHaveText('Олена: 1 напис');
  await type(page, 'Марко');
  await expect(page.locator('#wait')).toBeVisible();
  await page.getByRole('button', { name: 'Олена' }).click();
  await page.waitForTimeout(100);
  await expect(page.locator('#found h2')).toHaveText('Олена: 1 напис');
  await type(page, 'Марко');
  await expect(page.locator('#wait')).toBeVisible();
  await type(page, 'Kimberly');
  await page.waitForTimeout(100);
  await expect(page.locator('#letters')).toBeVisible();
});

test('defect class: an inscription stands without its record, its author or its licence', async ({ page }) => {
  const seen = await portal(page);
  const link = page.locator('#record');
  await page.goto('/sophia-names/');
  await type(page, 'Марко');
  await expect(link).toHaveAttribute('href', 'https://saintsophia.dh.gu.se/inscriptions/id/2');
  await expect(page.locator('#drawing figcaption')).toHaveText('Прорис: В’ячеслав Корнієнко, 2018, CC BY-NC');
  await expect(page.locator('#who')).toHaveText('Вигаданий Дослідник');
  await expect(page.locator('#braces')).toBeHidden();
  await page.getByRole('button', { name: 'Наступний напис' }).click();
  await expect(page.locator('#position')).toHaveText('2 / 2');
  await expect(link).toHaveAttribute('href', 'https://saintsophia.dh.gu.se/inscriptions/id/1');
  await expect(page.locator('#braces')).toBeVisible();
  // A drawing under another licence is not shown.
  await type(page, 'Олена');
  await expect(page.locator('#photo img')).toBeVisible();
  await expect(page.locator('#drawing')).toBeHidden();
  expect(seen.images.join()).not.toContain('closed');
});

test('defect class: a portal outage leaves the visitor without a message, a link or a way back', async ({ page }) => {
  await portal(page, 'down');
  await page.goto('/sophia-names/');
  await type(page, 'Марко');
  await expect(page.locator('#down')).toContainText('Портал зараз не відповідає');
  await expect(page.locator('#down a')).toHaveAttribute('href', 'https://saintsophia.dh.gu.se/');
  await expect(page.locator('#found')).toBeHidden();
  await page.unroute('https://saintsophia.dh.gu.se/**');
  await portal(page);
  await page.getByRole('button', { name: 'Спробувати ще раз' }).click();
  await expect(page.locator('#translation')).toBeVisible();
});

test('defect class: a slow portal looks like a broken page', async ({ page }) => {
  await page.clock.install();
  await page.route('https://saintsophia.dh.gu.se/**', () => {});
  await page.goto('/sophia-names/');
  await type(page, 'Марко');
  await page.clock.fastForward(5_000);
  await expect(page.locator('#slow a')).toBeVisible();
  await page.clock.fastForward(20_000);
  await expect(page.locator('#down')).toBeVisible();
});

test('defect class: a name in Latin letters is not understood in the Ukrainian view, or the change is silent', async ({ page }) => {
  await portal(page);
  await page.goto('/sophia-names/');
  await type(page, 'Mark');
  await expect(page.locator('#pair')).toHaveText('«Mark» українською: Марко');
  await expect(page.locator('#found h2')).toHaveText('Марко: 2 написи');
  await page.reload();
  await expect(page.locator('#pair')).toHaveText('«Mark» українською: Марко');
  await expect(page.locator('#found h2')).toHaveText('Марко: 2 написи');
  await type(page, 'Олена');
  await expect(page.locator('#found h2')).toHaveText('Олена: 1 напис');
  await expect(page.locator('#pair')).toBeHidden();
});

test('defect class: without room in the browser a reload loses the line that says which name John is', async ({ page }) => {
  await page.addInitScript(() => { Storage.prototype.setItem = () => { throw new Error('full'); }; });
  await portal(page);
  let release = () => {};
  const held = new Promise<void>((resolve) => { release = resolve; });
  await page.route('https://saintsophia.dh.gu.se/**', async (route) => { await held; await route.fallback(); });
  await page.goto('/sophia-names/en/');
  await page.locator('.entrance').getByRole('button', { name: 'John' }).click();
  await expect(page.locator('#wait')).toBeVisible();
  // The skip link, before the portal answers.
  await page.evaluate(() => { location.hash = 'main'; });
  release();
  await expect(page.locator('#found h2')).toHaveText('Іван (Ivan): 2 inscriptions');
  await page.reload();
  await expect(page.locator('#found h2')).toHaveText('Іван (Ivan): 2 inscriptions');
  await expect(page.locator('#pair')).toHaveText('John is Іван (Ivan) in Ukrainian.');
});

for (const theme of ['light', 'dark'] as const) {
  test(`defect class: on a phone the film’s address needs more than one step to an inscription in English (${theme})`, async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await portal(page);
    await page.goto(`/sophia-names/en/?theme=${theme}`);
    const john = page.locator('.entrance').getByRole('button', { name: 'John' });
    await expect(john).toBeInViewport({ ratio: 1 });
    await john.click();
    await expect(page.locator('#pair')).toHaveText('John is Іван (Ivan) in Ukrainian.');
    await expect(page.locator('#found h2')).toHaveText('Іван (Ivan): 2 inscriptions');
    // The inscription with an English translation comes first, though the other one is older.
    await expect(page.locator('#english')).toHaveText('Made-up English text 10.');
    for (const id of ['#pair', '#english']) await expect(page.locator(id)).toBeInViewport({ ratio: 1 });
    await expect(page.locator('#by-ai')).toBeVisible();
    await expect(page.locator('#translation mark')).toHaveText('Івана');
    await expect(page.locator('#who')).toHaveText('Made-up Researcher');
    await expect(page.locator('#drawing figcaption')).toHaveText('Drawing: Viacheslav Korniienko, 2018, CC BY-NC');
    await expect(page.locator('#photo img')).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    const { violations } = await new AxeBuilder({ page }).analyze();
    expect(violations.map(({ id, nodes }) => [id, nodes.map(({ target }) => target)])).toEqual([]);
    await page.getByRole('button', { name: 'Next inscription' }).click();
    await expect(page.locator('#no-english')).toBeVisible();
    for (const id of ['#english', '#by-ai']) await expect(page.locator(id)).toBeHidden();
  });
}

test('defect class: a name that is not on the walls is a dead end in the English view', async ({ page }) => {
  const seen = await portal(page);
  await page.goto('/sophia-names/en/');
  const find = async (name: string) => {
    await page.getByLabel('Your name').fill(name);
    await page.getByRole('button', { name: 'Find' }).click();
  };
  await find('Kimberly');
  await expect(page.locator('#letters')).toBeVisible();
  expect(seen.asked).toEqual([]);
  await page.locator('#letters').getByRole('button', { name: 'John' }).click();
  await expect(page.locator('#found h2')).toHaveText('Іван (Ivan): 2 inscriptions');
  await find('Betty');
  await expect(page.locator('#missing h2')).toHaveText('We did not find the name Єлизавета (Yelyzaveta)');
  await page.locator('#missing').getByRole('button', { name: 'John' }).click();
  await expect(page.locator('#found h2')).toHaveText('Іван (Ivan): 2 inscriptions');
});

test('defect class: with the portal away the English view offers nothing, or forgets the name', async ({ page }) => {
  await portal(page, 'down');
  await page.goto('/sophia-names/en/');
  await page.locator('.entrance').getByRole('button', { name: 'John' }).click();
  await expect(page.locator('#down')).toContainText('The portal is not answering right now');
  await expect(page.locator('#down a[href="/hist/sofia-walls/"]')).toBeVisible();
  await page.unroute('https://saintsophia.dh.gu.se/**');
  await portal(page);
  await page.getByRole('button', { name: 'Try again' }).click();
  await expect(page.locator('#pair')).toHaveText('John is Іван (Ivan) in Ukrainian.');
  await expect(page.locator('#english')).toBeVisible();
});

test('defect class: an answer that a tab kept before the page had English texts breaks the English view, or is lost to the Ukrainian one', async ({ page }) => {
  const seen = await portal(page);
  await page.goto('/sophia-names/');
  await type(page, 'Марко');
  await expect(page.locator('#found h2')).toHaveText('Марко: 2 написи');
  await page.evaluate(() => {
    const key = 'sophia-names:Марко';
    const answer = JSON.parse(sessionStorage.getItem(key)!);
    for (const one of answer.found) delete one.english;
    sessionStorage.setItem(key, JSON.stringify(answer));
  });
  const before = seen.asked.length;
  await page.reload();
  await expect(page.locator('#found h2')).toHaveText('Марко: 2 написи');
  expect(seen.asked).toHaveLength(before);
  await page.goto('/sophia-names/en/');
  await page.getByLabel('Your name').fill('Mark');
  await page.getByLabel('Your name').press('Enter');
  await expect(page.locator('#english')).toHaveText('Made-up English text 2.');
});
