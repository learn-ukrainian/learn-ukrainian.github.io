import { test, expect } from './support/hardened-browser.mjs';

const origin = 'https://learn-ukrainian.github.io';
const path = '/whats-new/';
const feed = path + 'atom.xml';

test.describe('3x phone', () => {
  test.use({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3 });
  test('news images stay within 480 pixels and offscreen portraits load lazily', async ({
    page,
  }) => {
    await page.goto(path);
    const portraits = page.locator('article img:not(.book)');
    const eager = await portraits.evaluateAll((images) =>
      images
        .filter(
          (img) =>
            img.getBoundingClientRect().top >= innerHeight &&
            img.getAttribute('loading') !== 'lazy',
        )
        .map((img) => img.getAttribute('src')),
    );
    const oversized = await page.evaluate(async () => {
      const failures = [];
      for (const img of document.images) {
        img.scrollIntoView({ block: 'center' });
        await img.decode();
        // A density descriptor scales naturalWidth down. Check the actual bitmap in that case.
        const bitmap = img.srcset ? await createImageBitmap(img) : undefined;
        const width = bitmap?.width ?? img.naturalWidth;
        bitmap?.close();
        if (width > 480) failures.push([img.currentSrc, width]);
      }
      return failures;
    });
    expect.soft(oversized).toEqual([]);
    expect(eager).toEqual([]);
  });
});

test('Atom discovery and each bilingual announcement agree with the served XML and lead to published pages', async ({
  page,
  request,
}) => {
  await page.goto(path);
  await expect(
    page.locator('head link[rel=alternate][type="application/atom+xml"]'),
  ).toHaveAttribute('href', feed);
  const response = await request.get(feed);
  expect(response.ok()).toBe(true);
  // Astro preview serves static .xml as text/xml. The endpoint media type is checked separately.
  expect(response.headers()['content-type']).toBe('text/xml');
  const result = await page.evaluate(
    (xml) => {
      const doc = new DOMParser().parseFromString(xml, 'application/xml');
      const entries = Array.from(
        doc.getElementsByTagNameNS('http://www.w3.org/2005/Atom', 'entry'),
      );
      return {
        namespace: doc.documentElement.namespaceURI,
        id: doc.querySelector('feed > id')?.textContent,
        updated: doc.querySelector('feed > updated')?.textContent,
        entries: entries.map((entry) => ({
          id: entry.querySelector('id')?.textContent,
          href: entry.querySelector('link[rel=alternate]')?.getAttribute('href'),
          hreflang: entry.querySelector('link[rel=alternate]')?.getAttribute('hreflang'),
          title: entry.querySelector('title')?.textContent,
          published: entry.querySelector('published')?.textContent,
          updated: entry.querySelector('updated')?.textContent,
          notes: Array.from(entry.querySelectorAll('summary[type=xhtml] > div > p'), (p) => [
            p.namespaceURI,
            p.getAttribute('xml:lang'),
            p.textContent,
          ]),
        })),
      };
    },
    await response.text(),
  );
  expect(result.namespace).toBe('http://www.w3.org/2005/Atom');
  expect(result.id).toBe(origin + feed);
  expect(Date.parse(result.updated!)).toBe(
    Math.max(...result.entries.map((e) => Date.parse(e.updated!))),
  );
  // Read the whole bilingual list in one browser round trip as the archive grows.
  const rows = await page.locator('ol > li > article').evaluateAll((articles) =>
    articles.map((article) => ({
      id: article.id,
      parts: ['uk', 'en'].map((lang) => {
        const part = article.querySelector('div[lang=' + lang + ']')!;
        const title = part.querySelector<HTMLAnchorElement>('h2 a')!;
        return {
          lang,
          href: title.getAttribute('href'),
          hreflang: title.hreflang,
          title: title.innerText.replace(/\s*→$/, ''),
          date: part.querySelector('time')!.dateTime,
          anchor: part.querySelector('a:has(time)')!.getAttribute('href'),
          note: part.querySelector('p')!.textContent,
        };
      }),
    })),
  );
  expect(rows).toHaveLength(result.entries.length);
  for (const [index, item] of result.entries.entries()) {
    const { id, parts } = rows[index];
    expect(item.id).toBe(origin + path + '#' + id);
    const target = new URL(item.href!).pathname;
    const language = target.startsWith('/a1/lesson-') ? 'en' : 'uk';
    expect(item.hreflang).toBe(language);
    for (const [i, part] of parts.entries()) {
      expect(part.hreflang).toBe(language);
      expect(origin + part.href).toBe(item.href);
      expect(part.date).toBe(item.published);
      expect(part.anchor).toBe('#' + id);
      expect(item.notes[i]).toEqual(['http://www.w3.org/1999/xhtml', part.lang, part.note]);
    }
    expect(item.title).toBe(parts.map((part) => part.title).join(' / '));
    expect((await request.get(target, { maxRedirects: 0 })).status()).toBe(200);
  }
});

for (const javaScriptEnabled of [true, false]) {
  test.describe('JavaScript ' + javaScriptEnabled, () => {
    test.use({ javaScriptEnabled });
    test('both languages remain visible, side by side or stacked, without clipping or broken portraits', async ({
      page,
    }) => {
      await page.goto(path + '#bio-165');
      await expect(page.locator('html')).toHaveAttribute('lang', 'uk');
      await expect(page.locator('h1 [lang=en]')).toContainText('What’s new');
      await expect(page.locator('h1 [lang=uk]')).toContainText('Що нового');
      await expect(page.locator('article:target')).toHaveAttribute('data-era', 'quiet');
      for (const id of ['bio-76', 'bio-165', 'collection-bio', 'bio-10']) {
        await expect(page.locator('#' + id + ' p')).toHaveCount(2);
      }
      for (const width of [320, 390, 760, 761, 1280]) {
        await page.setViewportSize({ width, height: 800 });
        const errors = await page.evaluate(async () => {
          await document.fonts.ready;
          const errors = [];
          if (document.documentElement.scrollWidth > innerWidth) errors.push('overflow');
          for (const article of document.querySelectorAll('article')) {
            const [uk, en] = Array.from(article.querySelectorAll('p'), (p) =>
              p.getBoundingClientRect(),
            );
            if (
              !uk.height ||
              !en.height ||
              (innerWidth > 760 ? uk.right > en.left : uk.bottom > en.top)
            )
              errors.push(article.id);
            for (const img of article.querySelectorAll('img')) {
              if (img.offsetWidth && img.loading === 'lazy' && !img.complete) {
                img.scrollIntoView({ block: 'center' });
                await img.decode();
              }
              if (img.offsetWidth && !img.naturalWidth) errors.push(img.src);
            }
          }
          return errors;
        });
        expect(errors, String(width)).toEqual([]);
      }
      await page.setViewportSize({ width: 320, height: 800 });
      await page.evaluate(() => {
        document.documentElement.style.fontSize = '200%';
      });
      const brand = await page.locator('.brand').boundingBox();
      expect(brand!.y).toBeGreaterThanOrEqual(0);
      expect(brand!.y + brand!.height).toBeLessThanOrEqual(
        (await page.locator('.mast').boundingBox())!.height,
      );
    });
  });
}

test('the existing course locale changes navigation only and the phone menu retains keyboard and feed access', async ({
  page,
}) => {
  await page.goto('/');
  const home = page.locator('.home-intro a[href="/whats-new/"]');
  await expect(home).toHaveText('What’s new', { useInnerText: true });
  await page.evaluate(() => localStorage.setItem('lu-chrome-locale', 'uk'));
  await page.reload();
  await expect(home).toHaveText('Що нового', { useInnerText: true });
  await expect(page.locator('footer a[href="/whats-new/"]')).toHaveText('Що нового', {
    useInnerText: true,
  });
  await page.goto('/bio/');
  await page.locator('.foot a[href="/whats-new/"]').click();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.locator('#theme').click();
  await expect(page.locator('.book.night')).toBeVisible();
  const summary = page.locator('.site-menu summary');
  await summary.press('Enter');
  await expect(page.locator('.site-menu a[href="/whats-new/atom.xml"]')).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(summary).toBeFocused();
  await expect(page.locator('footer a[href="/whats-new/"]')).toHaveCount(1);
  await expect(page.locator('footer a[href="/whats-new/atom.xml"]')).toBeVisible();
});

test('the December A1 batch shares a day on the page without losing individual bilingual links', async ({
  page,
}) => {
  await page.goto(path);
  const batch = page.locator('ol > li').filter({ has: page.locator('a[href="/a1/lesson-02/"]') });
  for (const width of [390, 1280]) {
    await page.setViewportSize({ width, height: 844 });
    for (const number of [2, 3, 4, 5, 6, 7]) {
      const href = '/a1/lesson-0' + number + '/';
      const row = batch.locator('article').filter({ has: page.locator('a[href="' + href + '"]') });
      for (const lang of ['uk', 'en']) {
        const part = row.locator('div[lang=' + lang + ']');
        await expect(part.locator('h2 a')).toHaveAttribute('href', href);
        await expect(part.locator('p')).toBeVisible();
        await expect(part.locator('time')).toHaveAttribute('datetime', /^2026-12-27T/);
      }
    }
  }
});
