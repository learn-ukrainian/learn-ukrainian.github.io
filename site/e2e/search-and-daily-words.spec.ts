import type { Page } from '@playwright/test';
import { expect, test } from './support/hardened-browser.mjs';

/**
 * #12984 — the outside QA run's four findings, re-checked at desktop and phone width.
 * Defect classes: site search misses Word Atlas articles, a Words of the Day level
 * chip stays unselected when its level is empty, Search is unreachable from the
 * site chrome, and stale search copy (retired Etymology page, test-lane Folk label).
 */
const VIEWPORTS = [
  { name: 'desktop 1366', viewport: { width: 1366, height: 900 }, phone: false },
  { name: 'phone 390', viewport: { width: 390, height: 844 }, phone: true },
];

async function expectSearchLinkInChrome(page: Page, phone: boolean) {
  const banner = page.getByRole('banner');
  if (phone) await banner.locator('details.lu-mobile-menu > summary').click();
  const header = banner.getByRole('link', { name: /^(Search|Пошук)$/ });
  await expect(header).toHaveAttribute('href', '/search/');
  await expect(header).toBeInViewport({ ratio: 1 });
  const footerLink = page.locator('footer.lu-footer a[href="/search/"]');
  await footerLink.scrollIntoViewIfNeeded();
  await expect(footerLink).toBeVisible();
}

/** No course link may sit outside the primary nav's visible box, nor the wordmark be truncated. */
async function clippedHeaderParts(page: Page): Promise<string[]> {
  return page.evaluate(() => {
    const clipped: string[] = [];
    const wordmark = document.querySelector('.lu-logo > span:last-child');
    if (wordmark && wordmark.scrollWidth > wordmark.clientWidth) clipped.push('wordmark');
    const nav = document.querySelector('nav[aria-label="Primary"]');
    if (!nav || nav.getBoundingClientRect().width === 0) return clipped;
    const right = nav.getBoundingClientRect().right + 0.5;
    for (const a of nav.querySelectorAll('a[href^="/"]')) {
      if (a.getBoundingClientRect().right > right) clipped.push(a.getAttribute('href') ?? '');
    }
    return clipped;
  });
}

for (const { name, viewport, phone } of VIEWPORTS) {
  test.describe(name, () => {
    test.use({ viewport });

    for (const locale of ['en', 'uk'] as const) {
      test(`Search is linked from the site chrome (${locale})`, async ({ page }) => {
        await page.addInitScript((loc) => window.localStorage.setItem('lu-chrome-locale', loc), locale);
        await page.goto('/b1/');
        expect(await clippedHeaderParts(page)).toEqual([]);
        await expectSearchLinkInChrome(page, phone);
      });
    }

    test('search page filters course pages and navigates to Word Atlas A–Z without requesting search data', async ({ page }) => {
      const removedRequests: string[] = [];
      page.on('request', (req) => {
        if (/\/lexicon\/search(-index|-aliases|-shards)?(\/|\.json)/.test(req.url())) {
          removedRequests.push(req.url());
        }
      });
      await page.goto('/search/?q=gender');
      await expect(page.locator('[data-search-results] a').first()).toBeVisible();
      await expect(page.locator('[data-search-empty]')).toBeHidden();

      const letterLink = page.locator('[data-search-atlas-browse] a.search-atlas-letter', { hasText: 'О' }).first();
      await expect(letterLink).toBeVisible();
      await letterLink.click();
      await page.waitForURL((url) => url.pathname === '/lexicon/browse/' && url.searchParams.get('letter') === 'О');
      await expect(page.locator('.atlas-index-link').first()).toBeVisible();
      await page.locator('[data-index-search]').fill('офіс');
      await expect(page.locator('.atlas-index-link', { hasText: 'офіс' })).toBeVisible();
      expect(removedRequests).toEqual([]);
    });

    test('the empty state names no retired page, hidden Folk is absent, and History carries its track name', async ({ page }) => {
      await page.goto('/search/?q=xyzzyqqqnotaword');
      const empty = page.locator('[data-search-empty]');
      await expect(empty).toBeVisible();
      await expect(empty).not.toContainText(/etymolog/i);
      await page.goto('/search/');
      await expect(page.locator('[data-search-results] a[href="/folk/"]')).toHaveCount(0);
      const hist = page.locator('[data-search-results] a[href="/hist/"]');
      await expect(hist).toContainText('Історія України');
      await expect(page.locator('[data-search-results]')).not.toContainText(/test track/i);
    });

    test('every level chip shows as selected when clicked, including an empty level', async ({ page }) => {
      await page.goto('/words-of-the-day/');
      const chips = page.locator('[data-daily-level]');
      await expect(chips).toHaveCount(6);
      await expect(page.locator('[data-daily-words]')).toHaveAttribute('data-daily-ready', 'true');
      for (const level of ['C1', 'C2', 'A2']) {
        await page.locator(`[data-daily-level="${level}"]`).click();
        await expect(page.locator(`[data-daily-level="${level}"]`)).toHaveAttribute('aria-pressed', 'true');
        await expect(page.locator('[data-daily-level][aria-pressed="true"]')).toHaveCount(1);
      }
    });
  });
}

test('the longest words of the day stay on a 320-pixel screen, also with text twice as large (defect class: daily_card_wider_than_phone)', async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 800 });
  await page.route('**/lexicon/daily-pool.json', async (route) => {
    const response = await route.fetch();
    const pool = (await response.json()) as { lemma: string; cefr?: string }[];
    pool.sort((a, b) => b.lemma.length - a.lemma.length);
    await route.fulfill({
      response,
      json: pool.slice(0, 8).map((word) => ({ ...word, cefr: 'A1' })),
    });
  });
  await page.goto('/words-of-the-day/');
  const cards = page.locator('.lexicon-daily-card');
  await expect(cards).toHaveCount(8);
  for (const size of ['100%', '200%']) {
    await page.evaluate((value) => (document.documentElement.style.fontSize = value), size);
    const outside = await cards.evaluateAll((all) =>
      all.flatMap((card) =>
        [card, ...card.querySelectorAll('.lexicon-daily-face')]
          .filter((el) => {
            const { left, right } = el.getBoundingClientRect();
            return left < 0 || right > innerWidth || el.scrollWidth > el.clientWidth;
          })
          .map(() => card.querySelector('.lexicon-daily-lemma')!.textContent),
      ),
    );
    expect(outside, size).toEqual([]);
  }
});

test('reading a letter to its end keeps the focused word and shows every word once (defect class: list_rebuilt_while_scrolling)', async ({ page }) => {
  await page.goto('/lexicon/browse/?letter=А');
  const links = page.locator('.atlas-index-link');
  await expect(links).toHaveCount(150);
  const published: { s: string }[] = await (await page.request.get(`/lexicon/browse/${encodeURIComponent('А')}.json`)).json();
  const focused = links.nth(140);
  await focused.evaluate((link: HTMLElement) => link.focus({ preventScroll: true }));

  for (let shown = 150; shown < published.length; shown += 150) {
    await page.locator('[data-index-sentinel]').evaluate((end) => end.scrollIntoView({ block: 'end', behavior: 'instant' }));
    await expect(links).toHaveCount(Math.min(shown + 150, published.length));
    // Two frames: the page must see the end of the list leave the screen before it comes back.
    await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
  }

  expect(await links.evaluateAll((all) => all.map((link) => link.id))).toEqual(published.map((row) => `word-${row.s}`));
  await expect(focused).toBeFocused();
});
