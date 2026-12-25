import { AxeBuilder } from '@axe-core/playwright';
import type { Request } from '@playwright/test';
import { expect, test } from './support/hardened-browser.mjs';
import type { Page } from '@playwright/test';
import { axeViolations } from './support/axe';

// The accepted public denominator. These are real routes, never fixture replacements.
const entries = [
  ['кричачи', 'bare'], ['найактивніше', 'bare'], ['самолікуватися', 'bare'],
  ['абак', 'thin'], ['абака', 'thin'], ['аби-то', 'thin'],
  ['абажур', 'thin'], ['абат', 'thin'],
  ['а', 'rich'], ['вода', 'rich'], ['книга', 'rich'],
  ['виникати', 'heteronym'],
] as const;

const withheldDescriptions = new Map([
  ['абажур', 'Дашок різної форми і з різного матеріалу'],
  ['абат', 'Глава католицького чоловічого монастиря'],
]);

// Thin entries that already carry meaning, morphology, and English hide the
// generic "This entry is being enriched." paragraph while keeping the
// collapsed "Layers awaiting sources" disclosure.
const completeCoreThin = new Set(['абак', 'аби-то']);

/** What axe calls serious or critical on the page as it is now. */
async function seriousFaults(page: Page) {
  // Cards and tabs fade when the theme or the tab changes; halfway their colours belong to neither state.
  // Ending one fade can start the next one in the elements inside, so this repeats until none is left.
  await expect.poll(() => page.evaluate(() => {
    const fades = document.getAnimations().filter((animation) => animation instanceof CSSTransition);
    for (const fade of fades) fade.finish();
    return fades.length;
  })).toBe(0);
  return (await axeViolations(page, new AxeBuilder({ page }))).filter(({ impact }) => ['serious', 'critical'].includes(impact ?? ''));
}

/** Collects script errors and failed files from now on; the 404 of a word drawn in the browser is no failure. */
function collectFailures(page: Page, route: string): string[] {
  const failures: string[] = [];
  page.on('pageerror', (error) => failures.push(`script error: ${error.message}`));
  page.on('response', (response) => {
    if (response.status() < 400) return;
    const request = response.request();
    const shellDocument = response.status() === 404 && request.isNavigationRequest() &&
      request.frame() === page.mainFrame() && new URL(response.url()).pathname === route;
    if (!shellDocument) failures.push(`${response.status()} ${response.url()}`);
  });
  return failures;
}

/** Presses one of the two switches in the header, as a reader does; on a phone they may sit in a menu. */
async function press(page: Page, button: '#lu-locale-toggle' | '#lu-theme-toggle') {
  await page.locator(button).first().evaluate((element: HTMLElement) => element.click());
}

/** Every check of one word page in one width, language and theme; the page is already open in them. */
async function checkWord(page: Page, [slug, tier]: (typeof entries)[number], width: number, locale: 'en' | 'uk', theme: 'light' | 'dark') {
  const html = page.locator('html');
  const article = page.locator('[data-word-atlas]');
  const atlasButton = article.locator('a.atlas-button');
  await expect(html).toHaveAttribute('data-chrome-locale', locale);
  await expect(html).toHaveAttribute('data-theme', theme);
  await expect(article).toBeVisible();
  await expect(page.locator('[data-word-atlas-state]')).toHaveCount(0);
  if (tier === 'heteronym') {
    await expect(article.locator('h1')).toHaveCount(await article.getByRole('tab').count());
  } else {
    await expect(article.locator('h1')).toHaveCount(1);
  }
  await expect(article.locator('h1:visible')).toHaveCount(1);
  const note = article.locator('.atlas-enrichment-note');
  const withheld = withheldDescriptions.get(slug);
  if (withheld) {
    await expect(article.locator('.word-pos')).not.toContainText(withheld);
    await expect(article.getByText('курсова фраза / chunk', { exact: true })).toHaveCount(0);
  }
  if (tier === 'rich') {
    await expect(note).toHaveCount(0);
    if (slug === 'вода' || slug === 'книга') {
      await expect(article.locator('.def-source .src-pill').filter({ hasText: /^(СУМ-20|ВТС)$/ }).first()).toBeVisible();
    }
  } else if (tier !== 'heteronym') {
    await expect(note).toHaveAttribute('data-atlas-tier', tier);
    if (completeCoreThin.has(slug)) {
      await expect(note.locator('p')).toHaveCount(0);
    } else {
      await expect(note.locator(`p [data-loc="${locale}"]`)).toBeVisible();
      await expect(note.locator(`p [data-loc="${locale === 'en' ? 'uk' : 'en'}"]`)).toBeHidden();
    }
    await expect(note.locator('[aria-live], [role="status"]')).toHaveCount(0);
    await expect(article.locator('.atlas-overview-card.pending')).toHaveCount(0);
    const details = note.locator('details.marked-forms.atlas-source-waiting');
    await expect(details).toHaveCount(1);
    await expect(details).not.toHaveAttribute('open', '');
    await expect(details.locator('ul')).toBeHidden();
    await expect(details.locator(`summary [data-loc="${locale}"]`)).toHaveText(
      locale === 'en' ? 'Layers awaiting sources' : 'Розділи, що очікують на джерела');
    await details.locator('summary').focus();
    await page.keyboard.press('Enter');
    await expect(details).toHaveAttribute('open', '');
    const gaps = details.locator(`li [data-loc="${locale}"]`);
    expect(await gaps.count()).toBeGreaterThan(0);
    for (const gap of await gaps.allTextContents()) {
      expect(gap).not.toMatch(/^(Course|Style|External materials|Курс|Стилістика|Зовнішні(?: матеріали)?)$/);
    }
    await page.keyboard.press('Enter');
    await expect(details).not.toHaveAttribute('open', '');
    await expect(details.locator('ul')).toBeHidden();
    // Space also toggles the native disclosure without moving focus.
    await page.keyboard.press('Space');
    await expect(details).toHaveAttribute('open', '');
    await expect(details.locator('ul')).toBeVisible();
    await page.keyboard.press('Space');
    await expect(details).not.toHaveAttribute('open', '');
  }
  if (tier === 'heteronym') {
    const tabs = article.getByRole('tab');
    expect(await tabs.count()).toBeGreaterThan(1);
    const assertSelectedTab = async (index: number) => {
      const selected = tabs.nth(index);
      await expect(selected).toHaveAttribute('aria-selected', 'true');
      await expect(selected).toHaveAttribute('tabindex', '0');
      await expect(selected).toBeFocused();
      const panelId = await selected.getAttribute('aria-controls');
      expect(panelId).toBeTruthy();
      const panel = article.locator(`#${panelId}`);
      await expect(panel).toBeVisible();
      await expect(panel.locator('h1')).toHaveCount(1);
      await expect(article.locator('h1:visible')).toHaveCount(1);
      await expect(panel.locator('[data-testid="atlas-practice-cta"], [data-testid="atlas-practice-cta-unavailable"]')).toHaveCount(1);
      await expect(article.locator('[role="tabpanel"]:visible')).toHaveCount(1);
      await selected.evaluate(async (tab) => {
        await Promise.all(tab.getAnimations().map((animation) => animation.finished));
      });
      // Measure actual rendered text/background, including the smaller hint.
      const contrast = await selected.evaluate((tab) => {
        const channels = (color: string) => color.match(/[\d.]+/g)!.map(Number);
        const luminance = (rgb: number[]) => {
          const linear = rgb.map((v) => {
            const s = v / 255;
            return s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
          });
          return linear[0] * 0.2126 + linear[1] * 0.7152 + linear[2] * 0.0722;
        };
        const background = getComputedStyle(tab).backgroundColor;
        return Array.from(tab.querySelectorAll('strong, span')).map((node) => {
          const foreground = getComputedStyle(node).color;
          const fg = channels(foreground);
          const bg = channels(background).slice(0, 3);
          const alpha = fg[3] ?? 1;
          const rendered = fg.slice(0, 3).map((v, i) => v * alpha + bg[i] * (1 - alpha));
          const values = [luminance(rendered), luminance(bg)].sort((a, b) => b - a);
          return { foreground, background, ratio: (values[0] + 0.05) / (values[1] + 0.05) };
        });
      });
      expect(contrast.length).toBeGreaterThan(0);
      for (const text of contrast) expect(text.ratio, JSON.stringify(text)).toBeGreaterThanOrEqual(4.5);
      expect(await seriousFaults(page)).toEqual([]);
    };
    await tabs.first().focus();
    await assertSelectedTab(0);
    await page.keyboard.press('ArrowRight');
    await assertSelectedTab(1);
    await page.keyboard.press('Home');
    await assertSelectedTab(0);
    await page.keyboard.press('End');
    await assertSelectedTab(await tabs.count() - 1);
    await page.keyboard.press('ArrowRight');
    await assertSelectedTab(0);
  }
  await expect(atlasButton).toHaveCSS('text-decoration-line', 'none');
  await expect(atlasButton).toHaveAttribute('href', '/lexicon/');
  await atlasButton.focus();
  await expect(atlasButton).toBeFocused();
  const inTextLinks = article.locator('.atlas-section p a').filter({ visible: true });
  for (const link of await inTextLinks.all()) {
    await expect(link).toHaveCSS('text-decoration-line', 'underline');
  }
  const practiceCtas = article.locator('[data-testid="atlas-practice-cta"], [data-testid="atlas-practice-cta-unavailable"]');
  await expect(practiceCtas).toHaveCount(tier === 'heteronym' ? await article.getByRole('tab').count() : 1);
  await expect(practiceCtas.filter({ visible: true })).toHaveCount(1);
  const emptySections = await article.locator('section.atlas-section').evaluateAll((sections) =>
    sections.filter((section) => {
      if (!section.querySelector('h2')) return false;
      const copy = section.cloneNode(true) as Element;
      copy.querySelector('h2')?.remove();
      return !copy.textContent?.trim();
    }).map((section) => section.querySelector('h2')?.textContent));
  expect(emptySections).toEqual([]);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(1);
  // CI keeps no files of a test, so the picture is for a local run.
  if (!process.env.CI) await page.screenshot({ path: test.info().outputPath(`${width}-${locale}-${theme}.png`), fullPage: true });
  expect(await seriousFaults(page)).toEqual([]);
}

/** Opens the page of a word; without a finished file of its own the browser draws it. */
async function openWord(page: Page, slug: string, waitForLinks: boolean) {
  const response = await page.goto(`/lexicon/${encodeURIComponent(slug)}/`);
  expect(response, `actual reference unavailable: ${slug}`).not.toBeNull();
  expect([200, 404]).toContain(response!.status());
  if (response!.status() === 200) {
    expect(await response!.text()).toMatch(/\bdata-word-atlas(?:[=\s>])/);
    return;
  }
  const host = page.locator('[data-atlas-client-article]');
  await expect(host).toBeVisible();
  // The links between words come with the catalogue; without it the checks of links would see none.
  if (waitForLinks) await expect(host).toHaveAttribute('data-atlas-link-catalog', 'ready', { timeout: 30_000 });
}

// Defect class: a word opens in another language or theme than the reader stored, or its link back ignores Enter.
// Opening is another path than switching on an open page. The word with two meanings has this in its own tests below.
test.describe('direct entry', () => {
  for (const tier of ['bare', 'thin', 'rich']) {
    const slug = entries.find((entry) => entry[1] === tier)![0];
    test(`${slug} ${tier} opens in the stored language and theme, and Enter leads back`, async ({ page }) => {
      test.setTimeout(120_000);
      const html = page.locator('html');
      const route = `/lexicon/${encodeURIComponent(slug)}/`;
      const failures = collectFailures(page, route);
      await page.goto('/lexicon/');
      for (const width of [1280, 390]) {
        for (const locale of ['en', 'uk']) {
          for (const theme of ['light', 'dark']) await test.step(`${width}px ${locale} ${theme}`, async () => {
            await page.setViewportSize({ width, height: width === 390 ? 844 : 800 });
            await page.evaluate(({ locale, theme }) => {
              localStorage.setItem('lu-chrome-locale', locale);
              localStorage.setItem('lu-theme', theme);
            }, { locale, theme });
            await page.goto(route);
            const article = page.locator('[data-word-atlas]');
            const back = article.locator('a.atlas-button');
            await expect(back).toBeVisible();
            await expect(article.locator('h1:visible')).toHaveCount(1);
            if (tier !== 'rich') {
              const note = article.locator('.atlas-enrichment-note');
              if (completeCoreThin.has(slug)) {
                await expect(note.locator('p')).toHaveCount(0);
                await expect(note.locator(`details.atlas-source-waiting summary [data-loc="${locale}"]`)).toBeVisible();
                await expect(note.locator(`details.atlas-source-waiting summary [data-loc="${locale === 'en' ? 'uk' : 'en'}"]`)).toBeHidden();
              } else {
                await expect(note.locator(`p [data-loc="${locale}"]`)).toBeVisible();
                await expect(note.locator(`p [data-loc="${locale === 'en' ? 'uk' : 'en'}"]`)).toBeHidden();
              }
              await expect(note.locator('details.atlas-source-waiting')).not.toHaveAttribute('open', '');
            }
            expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(1);
            await expect(html).toHaveAttribute('data-chrome-locale', locale);
            await expect(html).toHaveAttribute('data-theme', theme);
            await back.focus();
            await page.keyboard.press('Enter');
            await expect(page).toHaveURL(/\/lexicon\/$/);
            expect(failures).toEqual([]);
          });
        }
      }
    });
  }
});

// Defect class: in one width, language or theme a word page is unreadable, too wide or in the wrong language, its
// tabs or notes ignore the keyboard, or it fails to load something.
test.describe('thin entry', () => {
  // One page load per word: loading takes far longer than all checks (#13671). The reader's own switches lead through
  // the eight combinations of width, language and theme.
  for (const entry of entries.filter(([, tier]) => tier !== 'heteronym')) {
    const [slug, tier] = entry;
    test(`${slug} ${tier} stays readable, complete and in the chosen language when width, language or theme changes`, async ({ page }) => {
      test.setTimeout(120_000);
      const failures = collectFailures(page, `/lexicon/${encodeURIComponent(slug)}/`);
      await page.addInitScript(() => {
        localStorage.setItem('lu-chrome-locale', localStorage.getItem('lu-chrome-locale') ?? 'en');
        localStorage.setItem('lu-theme', localStorage.getItem('lu-theme') ?? 'light');
      });
      await openWord(page, slug, true);
      let shown = { locale: 'en', theme: 'light' };
      for (const width of [1280, 390]) {
        for (const locale of ['en', 'uk'] as const) {
          for (const theme of ['light', 'dark'] as const) await test.step(`${width}px ${locale} ${theme}`, async () => {
            await page.setViewportSize({ width, height: width === 390 ? 844 : 800 });
            if (shown.locale !== locale) await press(page, '#lu-locale-toggle');
            if (shown.theme !== theme) await press(page, '#lu-theme-toggle');
            shown = { locale, theme };
            await checkWord(page, entry, width, locale, theme);
          });
        }
      }
      await page.locator('[data-word-atlas] a.atlas-button').focus();
      await page.keyboard.press('Enter');
      await expect(page).toHaveURL(/\/lexicon\/$/);
      // The last choice is kept for the next page.
      await expect(page.locator('html')).toHaveAttribute('data-chrome-locale', shown.locale);
      await expect(page.locator('html')).toHaveAttribute('data-theme', shown.theme);
      expect(failures).toEqual([]);
    });
  }

  // The word with two meanings is opened anew each time: its tabs also depend on how the page starts, and a reader
  // may use them while the links are still on their way.
  for (const entry of entries.filter(([, tier]) => tier === 'heteronym')) {
    const [slug, tier] = entry;
    for (const width of [1280, 390]) {
      for (const locale of ['en', 'uk'] as const) {
        for (const theme of ['light', 'dark'] as const) {
          test(`${slug} ${tier} ${width}px ${locale} ${theme}`, async ({ page }) => {
            const failures = collectFailures(page, `/lexicon/${encodeURIComponent(slug)}/`);
            await page.setViewportSize({ width, height: width === 390 ? 844 : 800 });
            await page.addInitScript(({ locale, theme }) => {
              localStorage.setItem('lu-chrome-locale', locale);
              localStorage.setItem('lu-theme', theme);
            }, { locale, theme });
            await openWord(page, slug, false);
            await checkWord(page, entry, width, locale, theme);
            await page.locator('[data-word-atlas] a.atlas-button').focus();
            await page.keyboard.press('Enter');
            await expect(page).toHaveURL(/\/lexicon\/$/);
            expect(failures).toEqual([]);
          });
        }
      }
    }
  }
});

// Defect class: a word page downloads the dictionary to resolve a few links (#14387).
test.describe('download limit', () => {
  for (const [slug] of entries) {
    test(`${slug} stays under 1.5 MB and 60 requests`, async ({ page }) => {
      const requests: Request[] = [];
      page.on('request', (request) => requests.push(request));
      await page.setViewportSize({ width: 390, height: 844 });
      await page.goto(`/lexicon/${encodeURIComponent(slug)}/`);
      await expect(page.locator('[data-word-atlas]')).toBeVisible();
      await expect(page.locator('[data-atlas-link-catalog="loading"], [data-atlas-link-catalog="unavailable"]')).toHaveCount(0);
      await page.waitForLoadState('networkidle');
      expect(requests.length, 'requests').toBeLessThan(60);
      // A failed request has no size, so it must not pass as zero bytes.
      expect(requests.filter((request) => request.failure()).map((request) => request.url()), 'failed requests').toEqual([]);
      // Bytes as transferred, not as decoded.
      const sizes = await Promise.all(requests.map(async (request) => (await request.sizes()).responseBodySize));
      const largest = requests.map((request, i) => `${sizes[i]} ${decodeURIComponent(request.url())}`)
        .sort((a, b) => parseInt(b) - parseInt(a)).slice(0, 5).join('\n');
      expect(sizes.reduce((sum, size) => sum + size, 0), largest).toBeLessThan(1_500_000);
    });
  }
});

test.describe('stress reading isolation', () => {
  for (const width of [390, 1280]) {
    test(`switching readings keeps each meaning and its own forms at ${width}px`, async ({ page }) => {
      await page.setViewportSize({ width, height: width === 390 ? 844 : 800 });
      for (const [slug, readings, legacyCells, printedCells] of [
        ['замок', [['за́мок', 'будівля'], ['замо́к', 'пристрій для замикання тощо']], 14, [14, 14]],
        ['виникати', [['ви́никати', 'позаглядати всюди'], ['виника́ти', "поставати, з'являтися"]], 0, [19, 27]],
      ] as const) {
        await page.goto(`/lexicon/${encodeURIComponent(slug)}/`);
        const article = page.locator('[data-word-atlas]');
        const tabs = article.getByRole('tab');
        await expect(tabs).toHaveCount(2);
        for (const [index, [head, meaning]] of readings.entries()) {
          await tabs.nth(index).click();
          const panel = article.getByRole('tabpanel');
          await expect(panel).toHaveCount(1);
          await expect(panel.locator('h1')).toContainText(head);
          await expect(panel.locator('.def-text p')).toContainText(meaning);
          await expect(panel).not.toContainText(readings[1 - index][1]);
          await expect(panel.locator('.def-source')).toContainText('Коротко');
          await expect(panel.locator('.def-source .src-pill')).toHaveAttribute('href', 'https://lcorp.ulif.org.ua/dictua');
          // Older releases bundle curated paradigms. The projected card
          // identifies a new article whose entire printed table is required.
          const projected = await panel.locator('.def-card.ulif-short').count() === 1;
          const cells = projected ? printedCells[index] : legacyCells;
          await expect(panel.locator('.paradigm-table td.form')).toHaveCount(cells);
          if (cells) {
            await expect(panel.locator('.paradigm-table td.form').first()).toHaveText(head);
            if (projected) {
              await expect(panel.locator('section:has(.paradigm-table) .atlas-muted a'))
                .toHaveAttribute('href', 'https://lcorp.ulif.org.ua/dictua');
              await expect(panel).not.toContainText('VESUM');
            } else {
              await expect(panel).toContainText('14 форм');
            }
          } else {
            await expect(panel.locator('.paradigm-table')).toHaveCount(0);
          }
          await expect(panel.locator('.soviet-colonization-box')).toHaveCount(0);
        }
      }
    });
  }
});
