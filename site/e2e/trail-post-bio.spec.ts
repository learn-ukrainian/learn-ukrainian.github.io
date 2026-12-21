import { createHash } from 'node:crypto';
import { mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import type { Page } from '@playwright/test';
import { expect, test } from './support/hardened-browser.mjs';
import { buildFixture } from '../src/trail-post/bio/build-fixture.mjs';
import { retired } from '../src/data/bio/retired.mjs';

const read = (file: string) => readFileSync(file, 'utf8');
const hash = (file: string) => createHash('sha256').update(readFileSync(file)).digest('hex');
const sizes = [390, 1280];
const themes = ['light', 'dark'] as const;

async function checkPage(page: Page, theme: string) {
  await expect(page.locator('html[data-trail-post]')).toHaveAttribute('data-theme', theme);
  await expect(page.locator('body')).toHaveCSS(
    'background-color',
    theme === 'dark' ? 'rgb(16, 35, 43)' : 'rgb(250, 245, 232)',
  );
  expect(
    await page.evaluate(async () => {
      await document.fonts.ready;
      return document.documentElement.scrollWidth <= innerWidth;
    }),
  ).toBe(true);
  await expect(
    page.locator('script[src^="http"],link[href*="fonts.google"],img[src^="data:"]'),
  ).toHaveCount(0);
}

test('retired pages redirect without inbound links, sitemap entries or inline search records', async ({
  page,
}) => {
  const sitemap = readdirSync('dist')
    .filter((name) => /^sitemap.*\.xml$/.test(name))
    .map((name) => read(join('dist', name)))
    .join('');
  expect(sitemap).toContain('/bio/</loc>');
  await page.goto('/search/');
  const search = JSON.parse((await page.locator('[data-search-items]').textContent()) ?? 'null');
  expect(search).toContainEqual(expect.objectContaining({ href: '/bio/' }));
  const html = readdirSync('dist', { recursive: true, encoding: 'utf8' })
    .filter((file) => file.endsWith('.html'))
    .map((file) => read(join('dist', file)));
  const inbound = html.flatMap((content) =>
    [...content.matchAll(/href=["'](\/bio\/[^"'?#]*)/g)].map((m) => m[1]),
  );
  for (const slug of retired) {
    const path = '/bio/' + slug;
    expect(sitemap).not.toContain(path);
    expect(JSON.stringify(search)).not.toContain(path);
    expect(inbound).not.toContain(path + '/');
    expect(inbound).not.toContain(path);
    await page.goto(path + '/');
    await expect(page).toHaveURL(/\/bio\/$/);
    await expect(page.locator('main h1')).toHaveText('Життєписи');
  }
});

const escapeRegExp = (value: string) => value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

function matchesDraftSignal(text: string, signal: string) {
  if (signal.includes('/')) return text.includes(signal);
  return new RegExp(`(?<!\\p{L})${escapeRegExp(signal)}(?!\\p{L})`, 'u').test(text);
}

function findDraftLeaks(distDir: string, signals: string[], drafts: Set<string>) {
  const leaks: string[] = [];
  for (const file of readdirSync(distDir, { recursive: true, encoding: 'utf8' })) {
    const path = join(distDir, file);
    if (/\.webp$/i.test(file) && drafts.has(hash(path))) leaks.push(file);
    if (!/\.(?:html|css|m?js|xml|svg|json)$/i.test(file)) continue;
    const source = read(path);
    for (const signal of signals) {
      if (file.includes(signal) || matchesDraftSignal(source, signal))
        leaks.push(file + ' contains ' + signal);
    }
  }
  return leaks;
}

test('draft leak detector catches bio/<slug> paths, URLs, whole-word chapter titles and image hashes while allowing non-bio tracks with the same slug or longer words (defect class: draft_leak_detector_misses_bio_leak_or_blocks_other_tracks)', () => {
  const temp = mkdtempSync(join(tmpdir(), 'bio-leak-check-'));
  try {
    const slug = 'hryhorii-skovoroda';
    const chapterTitle = 'У трьох словах';
    const shortTitle = 'Перевіз';
    const signals = ['bio/' + slug, chapterTitle, shortTitle];
    const draftImg = join(temp, 'draft.webp');
    writeFileSync(draftImg, 'draft-webp-bytes');
    const draftHashes = new Set([hash(draftImg)]);

    // Legitimate non-bio track referencing the same person slug or a longer word starting with a draft title must not trip the detector.
    const cleanDist = join(temp, 'clean');
    mkdirSync(join(cleanDist, 'hist'), { recursive: true });
    mkdirSync(join(cleanDist, 'b2'), { recursive: true });
    writeFileSync(
      join(cleanDist, 'hist/index.html'),
      '<a href="/hist/hryhorii-skovoroda/">Сковорода</a>',
    );
    writeFileSync(join(cleanDist, 'b2/index.html'), '<p>Перевізник фіксує стан посилки.</p>');
    expect(findDraftLeaks(cleanDist, signals, draftHashes)).toEqual([]);

    // Real bio draft leaks (path, URL, chapter title, image hash) must fail.
    const leakedDist = join(temp, 'leaked');
    mkdirSync(join(leakedDist, 'bio', slug), { recursive: true });
    writeFileSync(join(leakedDist, 'bio', slug, 'index.html'), '<p>stub</p>');
    writeFileSync(
      join(leakedDist, 'sitemap-0.xml'),
      '<loc>https://example.org/bio/hryhorii-skovoroda/</loc>',
    );
    writeFileSync(join(leakedDist, 'index.html'), `<p>${chapterTitle}</p><h2>${shortTitle}</h2>`);
    writeFileSync(join(leakedDist, 'bio', 'copy.webp'), 'draft-webp-bytes');

    const leaks = findDraftLeaks(leakedDist, signals, draftHashes);
    expect(leaks).toContain(`bio/${slug}/index.html contains bio/${slug}`);
    expect(leaks).toContain(`sitemap-0.xml contains bio/${slug}`);
    expect(leaks).toContain(`index.html contains ${chapterTitle}`);
    expect(leaks).toContain(`index.html contains ${shortTitle}`);
    expect(leaks).toContain('bio/copy.webp');
  } finally {
    rmSync(temp, { recursive: true, force: true });
  }
});

test('public output cannot leak draft story text, fixture assets or unchecked timeline data', async ({
  page,
}) => {
  const directory = 'src/data/bio/entries';
  const drafts = new Set<string>();
  const signals = ['bio/fixture/', 'Future reader'];
  for (const slug of readdirSync(directory)) {
    const folder = join(directory, slug);
    const entry = JSON.parse(read(join(folder, 'entry.json')));
    if (entry.published === true) continue;
    signals.push('bio/' + slug, entry.chapters[0].title);
    for (const name of readdirSync(folder).filter((file) => file.endsWith('.webp'))) {
      drafts.add(hash(join(folder, name)));
    }
  }
  const leaks = findDraftLeaks('dist', signals, drafts);
  expect(leaks).toEqual([]);
  await page.goto('/bio/');
  const html = await page.content();
  expect(html).not.toMatch(/data-trail-post-preview|Private preview|noindex/);
  const timeline = JSON.parse(read('src/data/bio/timeline.json'));
  await expect(page.locator('.periods li')).toHaveCount(
    timeline.published ? timeline.dates.length : 0,
  );
  await page.goto('/search/');
  const index = (await page.locator('[data-search-items]').textContent()) ?? '';
  for (const signal of signals) expect(matchesDraftSignal(index, signal), signal).toBe(false);
});

// The design stacks the map through tablet size. On wide screens the map
// takes the extra space while the story keeps its reading measure.
for (const [width, coverInset, readerInset, notesInset, proseWidth] of [
  [390, 20, 20, 20, 350],
  [768, 20, 44, 20, 680],
  [1024, 20, 56, 137, 500.56],
  [1440, 56, 56, 56, 650],
  [1920, 56, 56, 56, 650],
  [2560, 56, 56, 56, 650],
]) {
  test(`biography layout container narrower than the design at ${width}px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    await page.goto('/bio/danylo-romanovych/');
    await page.evaluate(() => document.fonts.ready);
    const box = (selector: string) =>
      page.locator(selector).evaluate((el) => {
        const { left, right, width } = el.getBoundingClientRect();
        return { left, right, width };
      });
    for (const [selector, inset] of [
      ['.cover', 0],
      ['.bar', coverInset],
      ['.title', coverInset],
      ['.reader', readerInset],
      ['#years', notesInset],
      ['#sources', notesInset],
    ] as const) {
      const { left, right } = await box(selector);
      expect.soft(left, selector).toBeCloseTo(inset);
      expect.soft(right, selector).toBeCloseTo(width - inset);
    }
    const prose = await box('#a1 p');
    expect(prose.left).toBeCloseTo(readerInset);
    expect(prose.width).toBeCloseTo(proseWidth, 1);
    expect((await box('#map')).right).toBeCloseTo(width - readerInset);
    const portraitSlot = Math.min(486, (await box('.front')).width);
    expect.soft((await box('.plate')).width).toBeCloseTo(portraitSlot);
    await page.locator('#sources > summary').click();
    await page.locator('#ev2 > summary').click();
    expect.soft((await box('#ev2 table')).width).toBeLessThanOrEqual(750);
    const oversized = await page
      .locator('.relics img')
      .evaluateAll((images: HTMLImageElement[]) =>
        images.filter((img) => img.width > Number(img.getAttribute('width'))).map((img) => img.src),
      );
    expect(oversized).toEqual([]);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
  });
}

test('Danylo’s HTML and Markdown cite public sources without leaking record IDs or workflow notes', async ({
  page,
}) => {
  await page.goto('/bio/danylo-romanovych/');
  // Include the closed source and exercise panels a reader can expand.
  const htmlText = await page.locator('main').textContent();
  const markdown = read('dist/bio/danylo-romanovych.md');
  for (const text of [htmlText, markdown]) {
    expect(text).toContain('Махновець, с. 372–373');
    expect(text).toContain('Звідки ці слова');
    expect(text).not.toMatch(/[a-f0-9]{8}_c|[\w-]+_s(?:\d{4}|…)|yak-my-hovorymo_p\d+/);
    expect(text).not.toMatch(/[ЛКГХВДІЩ] 0\d{3}|Номер у бібліотеці/);
    expect(text).not.toMatch(/verify_words|query_ulif_records|check_russian_shadow|query_pravopys/);
    expect(text).not.toContain('Остаточна редакція ще не мала незалежної перевірки');
  }
});

for (const width of sizes)
  for (const theme of themes) {
    test(
      'public section keeps readable theme, artwork and navigation at ' + width + ' ' + theme,
      async ({ page }) => {
        await page.setViewportSize({ width, height: 850 });
        await page.goto('/bio/?theme=' + theme);
        await checkPage(page, theme);
        const scene = page.locator('.scene');
        await expect(scene).toHaveAttribute(
          'src',
          theme === 'dark' ? /songbook-night\./ : /songbook\./,
        );
        await expect(page.locator('.guide .band')).toHaveCount(3);
        await page.locator('.site-menu summary').click();
        await expect(page.locator('.site-menu a[href="/bio/"]')).toBeVisible();
        await page.keyboard.press('Escape');
        await page.locator('#theme').click();
        await expect(scene).toHaveAttribute(
          'src',
          theme === 'dark' ? /songbook\./ : /songbook-night\./,
        );
        await page.reload();
        await checkPage(page, theme === 'dark' ? 'light' : 'dark');
      },
    );

    test(
      'published Vasyl Stus biography renders all paragraphs without overflow or dead links at ' +
        width +
        ' ' +
        theme +
        ' (defect class: published_stus_layout_overflow_missing_paragraphs_or_dead_link)',
      async ({ page }) => {
        const entry = JSON.parse(read('src/data/bio/entries/vasyl-stus/entry.json')) as {
          title: string;
          chapters: { paragraphs: unknown[] }[];
        };
        const expectedParagraphs = entry.chapters.flatMap((c) => c.paragraphs).length;
        const errors: string[] = [];
        page.on('pageerror', (error) => errors.push(error.message));

        await page.setViewportSize({ width, height: 850 });
        await page.goto('/bio/vasyl-stus/?theme=' + theme);
        await checkPage(page, theme);
        await expect(page.locator('h1')).toHaveText(entry.title);
        await expect(page.locator('.par')).toHaveCount(expectedParagraphs);

        const images = page.locator('main img');
        await expect(images).toHaveCount(4);
        for (const image of await images.all()) {
          await image.scrollIntoViewIfNeeded();
          await image.evaluate((img: HTMLImageElement) => img.decode());
          expect(
            await image.evaluate(
              (img: HTMLImageElement) => img.naturalWidth === Number(img.getAttribute('width')),
            ),
          ).toBe(true);
        }

        const deadHashes = await page.evaluate(() => {
          const missing: string[] = [];
          for (const a of document.querySelectorAll<HTMLAnchorElement>('a[href^="#"]')) {
            const id = a.getAttribute('href')!.slice(1);
            if (id && !document.getElementById(id)) missing.push('#' + id);
          }
          return [...new Set(missing)];
        });
        expect(deadHashes).toEqual([]);

        const internalHrefs = await page.evaluate(() => [
          ...new Set(
            [...document.querySelectorAll<HTMLAnchorElement>('a[href^="/"]')]
              .map((a) => a.getAttribute('href')!)
              .filter(Boolean),
          ),
        ]);
        expect(internalHrefs).toContain('/bio/');
        for (const href of internalHrefs) {
          const response = await page.request.get(href);
          expect(response.status(), `dead internal link ${href}`).toBeLessThan(400);
        }
        expect(errors).toEqual([]);
      },
    );

    test(
      'main page biographies block is visible with working links and no overflow at ' +
        width +
        ' ' +
        theme +
        ' (defect class: home_biographies_block_overflow_hidden_or_dead_link)',
      async ({ page }) => {
        const published = readdirSync('src/data/bio/entries')
          .sort()
          .map((slug) => ({
            slug,
            ...(JSON.parse(read(join('src/data/bio/entries', slug, 'entry.json'))) as {
              published: boolean;
              title: string;
            }),
          }))
          .filter((entry) => entry.published);
        const errors: string[] = [];
        page.on('pageerror', (error) => errors.push(error.message));

        await page.setViewportSize({ width, height: 850 });
        await page.goto('/?theme=' + theme);
        await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
        expect(
          await page.evaluate(async () => {
            await document.fonts.ready;
            return document.documentElement.scrollWidth <= innerWidth;
          }),
        ).toBe(true);

        const block = page.locator('.home-biographies');
        await expect(block).toBeVisible();
        const landing = block.locator('a[href="/bio/"]');
        await expect(landing).toBeVisible();
        expect((await page.request.get('/bio/')).status()).toBeLessThan(400);

        const cards = block.locator('.home-bio-card');
        await expect(cards).toHaveCount(published.length);
        for (const entry of published) {
          const href = '/bio/' + entry.slug + '/';
          const card = block.locator(`a.home-bio-card[href="${href}"]`);
          await expect(card).toBeVisible();
          await expect(card.locator('h3')).toHaveText(entry.title);
          expect((await page.request.get(href)).status(), `dead link ${href}`).toBeLessThan(400);
        }
        expect(errors).toEqual([]);
      },
    );
  }

test.describe('isolated static rendering of the same routes with published records', () => {
  test.describe.configure({ mode: 'default' });
  let root: string;
  // Do not write to the certified dist, even temporarily. Only files actually built
  // by Astro in the isolated project are served, on the same allowed test origin.
  const files = new Map<string, string>();
  test.beforeAll(() => {
    test.setTimeout(120_000);
    root = buildFixture();
    const dist = join(root, 'dist');
    for (const file of readdirSync(dist, { recursive: true, encoding: 'utf8' })) {
      if (/\.(?:html|css|js|webp|svg|woff2?)$/.test(file)) {
        files.set('/' + file.replace(/index\.html$/, ''), join(dist, file));
      }
    }
  });
  test.afterAll(() => {
    if (root) rmSync(root, { recursive: true });
  });
  test.beforeEach(async ({ page, baseURL }) => {
    await page.route(
      (url) => url.origin === baseURL && files.has(url.pathname),
      (route) => route.fulfill({ path: files.get(new URL(route.request().url()).pathname)! }),
    );
  });

  test('contents and closing links follow the published series without carrying a passage forward', async ({
    page,
  }) => {
    await page.goto('/bio/');
    await page.locator('.read').click();
    await expect(page).toHaveURL(/\/bio\/danylo-romanovych\/$/);
    for (const [slug, title, paragraphs] of [
      ['middle', 'Григорій Сковорода', 3],
      ['fixture', 'Test reader', 0],
    ] as const) {
      const href = '/bio/' + slug + '/';
      const link = page.locator('.notes > h2#next a');
      await expect(link).toHaveText('Далі — ' + title);
      await expect(link).toHaveAttribute('href', href);
      await expect(page.locator('.notes > #next ~ p')).toHaveCount(paragraphs);
      await page.locator('#contents').click();
      const contents = page.locator('#index a[href^="/bio/"]');
      await expect(contents).toHaveText('Далі — ' + title);
      await expect(contents).toHaveAttribute('href', href);
      if (paragraphs) await contents.click();
      else {
        await page.keyboard.press('Escape');
        await link.click();
      }
      await expect(page.locator('h1')).toHaveText(title);
    }
    await expect(
      page.locator('#next, #index a[href^="/bio/"], #index a[href="#next"]'),
    ).toHaveCount(0);
  });

  test('periods retain unlinked people, sources and working finished links', async ({ page }) => {
    await page.goto('/bio/');
    await expect(page.locator('.periods section')).toHaveCount(2);
    await expect(page.locator('.periods li')).toHaveCount(4);
    await expect(page.locator('.periods li a[href^="https:"]')).toHaveCount(4);
    await expect(page.locator('.periods li div a')).toHaveCount(3);
    await page.locator('.periods input').fill('Future');
    await expect(page.locator('.periods li:visible')).toHaveCount(1);
    await expect(page.locator('.periods li:visible div a')).toHaveCount(0);
    await page.locator('.periods input').fill('Test reader');
    await page.locator('.periods li:visible div a').click();
    await expect(page.locator('h1')).toHaveText('Test reader');
  });

  for (const width of sizes)
    for (const theme of themes)
      for (const slug of ['danylo-romanovych', 'fixture']) {
        test(
          'changing story data does not break map tracking, dictionary, bookmarks or exercises at ' +
            width +
            ' ' +
            theme +
            ' ' +
            slug,
          async ({ page }) => {
            const first = slug !== 'fixture';
            const errors: string[] = [];
            page.on('pageerror', (error) => errors.push(error.message));
            await page.setViewportSize({ width, height: 850 });
            await page.goto('/bio/' + slug + '/?theme=' + theme);
            await checkPage(page, theme);
            await expect(page.locator('h1')).toHaveText(first ? 'Данило Романович' : 'Test reader');
            await expect(page.locator('.chapter')).toHaveCount(first ? 9 : 2);
            await expect(page.locator('.par')).toHaveCount(first ? 88 : 2);
            await expect(page.locator('.dates li')).toHaveCount(first ? 12 : 1);
            await expect(page.locator('.tree a')).toHaveCount(first ? 8 : 2);
            for (const part of [
              '.front',
              '#atlas',
              '#world',
              '#witness',
              '#sources',
              '#media',
              '#now',
              '.sentence',
              '#practice',
            ]) {
              await expect(page.locator(part)).toHaveCount(1);
            }
            await expect(page.locator('#next')).toHaveCount(first ? 1 : 0);
            await expect(page.locator('details[open]')).toHaveCount(0);
            const images = page.locator('main img');
            await expect(images).toHaveCount(first ? 4 : 2);
            for (const image of await images.all()) {
              await expect(image).toHaveAttribute('loading', 'lazy');
              await expect(image).toHaveAttribute('srcset', /\.webp 1x, .+@2x\.webp 2x/);
              await image.scrollIntoViewIfNeeded();
              await image.evaluate((img: HTMLImageElement) => img.decode());
              expect(
                await image.evaluate(
                  (img: HTMLImageElement) => img.naturalWidth === Number(img.getAttribute('width')),
                ),
              ).toBe(true);
            }
            await page.locator('#remember').check();
            await page.locator('.word').first().click();
            await expect(page.locator('#dictionary b')).toHaveText(first ? 'княги́ня' : 'Test term');
            await expect(page.locator('#dictionary p')).toHaveText(
              first ? 'Дружина князя.' : 'Test meaning',
            );
            await page.keyboard.press('Escape');
            await page.locator('.fn').first().click();
            await expect(page.locator('#proof .excerpt')).toContainText(
              first ? 'Літопис (Махновець, с. 372–373)' : 'Evidence 7',
            );
            await page.keyboard.press('Escape');
            await page.locator('#years > summary').click();
            await page.locator('.dates a').first().click();
            await expect(page).toHaveURL(first ? /#a2$/ : /#a23$/);
            await page.evaluate(
              (id) => {
                location.hash = id;
              },
              first ? 'a41' : 'a7',
            );
            await expect(page.locator('#town')).toHaveText(first ? 'Волга' : 'A');
            if (width === 390) await page.locator('.maphead').click();
            await expect(page.locator('[data-map]:visible .active')).toHaveAttribute(
              'data-place',
              first ? '31' : '42',
            );
            await expect(page.locator('#resume')).toHaveAttribute('href', first ? '#ch5' : '#ch1');
            if (width === 390) await page.locator('.maphead').click();
            await page.locator('#contents').click();
            await page.locator('#index a[href="#practice"]').click();
            await expect(page.locator('#practice')).toHaveAttribute('open', '');
            if (first) {
              await page.locator('#practice .card').first().click();
              await expect(page.locator('#a-n0')).toBeVisible();
              await page.locator('#t-b').click();
              await expect(page.locator('#p-b')).toBeVisible();
              await page.locator('#more').click();
              await expect(page.locator('#vasylko')).toBeVisible();
              await page.locator('#lean button').last().click();
              await expect(page.locator('#end')).toBeVisible();
            } else {
              await page.locator('[data-reveal]').click();
              await expect(page.locator('#extra')).toBeVisible();
            }
            await checkPage(page, theme);
            expect(errors).toEqual([]);
          },
        );
      }
});

const publishedEntries = () =>
  readdirSync('src/data/bio/entries')
    .sort()
    .map((slug) => ({
      slug,
      ...(JSON.parse(read(join('src/data/bio/entries', slug, 'entry.json'))) as {
        published: boolean;
        title: string;
        afterword?: { id: string };
        world?: string[];
        media?: string[];
        reading?: string[];
        exercises?: string[];
        chapters: { paragraphs: { n: number; verse?: boolean }[] }[];
      }),
    }))
    .filter((entry) => entry.published);

for (const width of [390, 1440]) {
  test(`post-story section order, #index order, and #next separator hold at ${width}px (defect class: bio_post_story_order_or_next_separator_regression)`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 900 });
    for (const slug of ['danylo-romanovych', 'ivan-sirko', 'vasyl-stus', 'viktoriia-amelina']) {
      await page.goto(`/bio/${slug}/`);
      await page.evaluate(() => document.fonts.ready);

      const layout = await page.evaluate(() => {
        const order = [
          '#years',
          '#family',
          '#world',
          '#witness',
          '#open',
          '#now',
          '#media',
          '#reading',
          '.sentence',
          '#practice',
          '#next',
          '#sources',
        ];
        const present = order
          .map((sel) => ({ sel, el: document.querySelector<HTMLElement>(sel) }))
          .filter((item): item is { sel: string; el: HTMLElement } => Boolean(item.el));
        const outOfOrder: string[] = [];
        for (let i = 1; i < present.length; i++) {
          const prev = present[i - 1];
          const curr = present[i];
          if (!(prev.el.compareDocumentPosition(curr.el) & Node.DOCUMENT_POSITION_FOLLOWING)) {
            outOfOrder.push(`${prev.sel} not before ${curr.sel}`);
          }
        }

        const indexLinks = [...document.querySelectorAll<HTMLAnchorElement>('#index .links a')]
          .map((a) => a.getAttribute('href') ?? '')
          .filter((href) => !href.startsWith('#ch'));
        const practiceIdx = indexLinks.indexOf('#practice');
        const nextIdx = indexLinks.findIndex((href) => href.startsWith('/bio/'));
        const sourcesIdx = indexLinks.indexOf('#sources');

        const practice = document.getElementById('practice');
        const next = document.getElementById('next');
        const sources = document.getElementById('sources');
        const nextStyle = next ? getComputedStyle(next) : null;
        const practiceRect = practice?.getBoundingClientRect();
        const nextRect = next?.getBoundingClientRect();
        const sourcesRect = sources?.getBoundingClientRect();
        const prevBeforeSourcesRect = sources?.previousElementSibling?.getBoundingClientRect();

        return {
          outOfOrder,
          practiceIdx,
          nextIdx,
          sourcesIdx,
          sourcesIsLast: sourcesIdx === indexLinks.length - 1,
          hasNext: Boolean(next),
          practiceToNextGap: practiceRect && nextRect ? nextRect.top - practiceRect.bottom : null,
          nextBorderTopWidth: nextStyle ? parseFloat(nextStyle.borderTopWidth) : null,
          nextPaddingTop: nextStyle ? parseFloat(nextStyle.paddingTop) : null,
          beforeSourcesGap:
            prevBeforeSourcesRect && sourcesRect
              ? sourcesRect.top - prevBeforeSourcesRect.bottom
              : null,
        };
      });

      expect(layout.outOfOrder, slug).toEqual([]);
      expect(layout.practiceIdx, `${slug} #practice in #index`).toBeGreaterThan(-1);
      expect(layout.sourcesIsLast, `${slug} #sources last in #index`).toBe(true);
      if (layout.hasNext) {
        expect(layout.nextIdx, `${slug} #next after #practice in #index`).toBeGreaterThan(
          layout.practiceIdx,
        );
        expect(layout.sourcesIdx, `${slug} #sources after #next in #index`).toBeGreaterThan(
          layout.nextIdx,
        );
        expect(
          layout.nextBorderTopWidth,
          `${slug} #next top rule at ${width}px`,
        ).toBeGreaterThanOrEqual(1);
        expect(
          layout.practiceToNextGap,
          `${slug} breathing room between closed #practice and #next at ${width}px`,
        ).toBeGreaterThanOrEqual(32);
        expect(
          layout.nextPaddingTop,
          `${slug} #next top padding at ${width}px`,
        ).toBeGreaterThanOrEqual(20);
        expect(
          layout.beforeSourcesGap,
          `${slug} separation above #sources at ${width}px`,
        ).toBeGreaterThanOrEqual(24);
      } else {
        expect(
          layout.beforeSourcesGap,
          `${slug} separation between #practice and #sources at ${width}px`,
        ).toBeGreaterThanOrEqual(24);
      }
    }

    // Verify separation also holds when #practice is expanded on a biography with #next.
    await page.goto('/bio/ivan-sirko/');
    await page.evaluate(() => document.fonts.ready);
    await page.locator('#practice > summary').click();
    await expect(page.locator('#practice')).toHaveAttribute('open', '');
    const openGap = await page.evaluate(() => {
      const p = document.getElementById('practice')!.getBoundingClientRect();
      const n = document.getElementById('next')!.getBoundingClientRect();
      return n.top - p.bottom;
    });
    expect(openGap, `open #practice to #next gap at ${width}px`).toBeGreaterThanOrEqual(32);
  });
}

test('glossary word buttons never orphan immediately following closing punctuation onto a new line at 390px (defect class: bio_orphaned_punctuation_after_glossary_word)', async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 900 });
  const entries = publishedEntries();
  expect(entries.length).toBeGreaterThan(0);

  let checkedBounds = 0;
  for (const entry of entries) {
    await page.goto(`/bio/${entry.slug}/`);
    await page.evaluate(() => document.fonts.ready);

    const result = await page.evaluate(() => {
      const violations: string[] = [];
      const bounds = [...document.querySelectorAll<HTMLElement>('.word-bound')];
      for (const bound of bounds) {
        const button = bound.querySelector<HTMLElement>('button.word');
        if (!button) continue;
        const punctNode = button.nextSibling;
        if (!punctNode || punctNode.nodeType !== Node.TEXT_NODE || !punctNode.textContent) {
          violations.push(`missing trailing punctuation text node in "${bound.textContent}"`);
          continue;
        }
        const btnRange = document.createRange();
        btnRange.selectNodeContents(button);
        const btnRects = [...btnRange.getClientRects()].filter((r) => r.width > 0 && r.height > 0);
        const punctRange = document.createRange();
        punctRange.selectNodeContents(punctNode);
        const punctRects = [...punctRange.getClientRects()].filter(
          (r) => r.width > 0 && r.height > 0,
        );
        if (!btnRects.length || !punctRects.length) continue;
        const lastBtn = btnRects[btnRects.length - 1];
        const firstPunct = punctRects[0];
        if (Math.abs(firstPunct.top - lastBtn.top) > lastBtn.height * 0.5) {
          violations.push(
            `orphaned punctuation "${punctNode.textContent}" after "${button.textContent}" (btn top=${lastBtn.top.toFixed(1)}, punct top=${firstPunct.top.toFixed(1)})`,
          );
        }
      }
      // Also guard against any bare button.word directly followed by closing punctuation in text.
      const bareViolations: string[] = [];
      for (const button of document.querySelectorAll<HTMLElement>('button.word')) {
        if (button.parentElement?.classList.contains('word-bound')) continue;
        const next = button.nextSibling;
        if (next?.nodeType === Node.TEXT_NODE && /^[,.;:!?…»)\]]/.test(next.textContent ?? '')) {
          bareViolations.push(
            `unwrapped punctuation after "${button.textContent}": "${(next.textContent ?? '').slice(0, 10)}"`,
          );
        }
      }
      return {
        boundCount: bounds.length,
        violations,
        bareViolations,
        scrollWidth: document.documentElement.scrollWidth,
      };
    });

    checkedBounds += result.boundCount;
    expect(result.violations, `${entry.slug} orphaned punctuation`).toEqual([]);
    expect(result.bareViolations, `${entry.slug} unwrapped punctuation`).toEqual([]);
    expect(result.scrollWidth, `${entry.slug} 390px horizontal overflow`).toBe(390);
  }
  expect(checkedBounds).toBeGreaterThan(50);
});

for (const width of [390, 1440]) {
  test(`paragraph numbers including verse .fn never clip, wrap digits, or overflow at ${width}px (defect class: bio_fn_paragraph_number_clipping_or_overflow)`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 900 });
    const slugs = [
      'ivan-sirko',
      'ivan-franko',
      'vasyl-stus',
      'viktoriia-amelina',
      'olena-stepaniv',
    ];

    for (const slug of slugs) {
      await page.goto(`/bio/${slug}/`);
      await page.evaluate(() => document.fonts.ready);

      const report = await page.evaluate((vw) => {
        const issues: string[] = [];
        const fns = [...document.querySelectorAll<HTMLElement>('.par .fn')];
        for (const fn of fns) {
          const rect = fn.getBoundingClientRect();
          const parId = fn.closest('.par')?.id ?? '?';
          if (rect.left < 0 || rect.right > vw) {
            issues.push(
              `${parId} .fn out of viewport: left=${rect.left.toFixed(1)}, right=${rect.right.toFixed(1)}, vw=${vw}`,
            );
          }
          if (fn.scrollWidth > fn.clientWidth + 0.5) {
            issues.push(
              `${parId} .fn clipped: scrollWidth=${fn.scrollWidth} > clientWidth=${fn.clientWidth}`,
            );
          }
          const range = document.createRange();
          range.selectNodeContents(fn);
          const textRects = [...range.getClientRects()].filter((r) => r.width > 0 && r.height > 0);
          if (textRects.length !== 1) {
            issues.push(
              `${parId} .fn wrapped onto ${textRects.length} lines ("${fn.textContent}")`,
            );
          }
          const par = fn.closest<HTMLElement>('.par');
          if (par?.classList.contains('verse')) {
            const spans = par.querySelectorAll<HTMLElement>('p > span');
            for (const span of spans) {
              const sRange = document.createRange();
              sRange.selectNodeContents(span);
              for (const tr of sRange.getClientRects()) {
                if (tr.width <= 0 || tr.height <= 0) continue;
                const overlapX = Math.min(tr.right, rect.right) - Math.max(tr.left, rect.left);
                const overlapY = Math.min(tr.bottom, rect.bottom) - Math.max(tr.top, rect.top);
                if (overlapX > 0.5 && overlapY > 0.5) {
                  issues.push(
                    `${parId} verse text overlaps .fn (overlapX=${overlapX.toFixed(1)}, overlapY=${overlapY.toFixed(1)})`,
                  );
                }
              }
            }
          }
        }
        return {
          fnCount: fns.length,
          issues,
          scrollWidth: document.documentElement.scrollWidth,
        };
      }, width);

      expect(report.fnCount, slug).toBeGreaterThan(0);
      expect(report.issues, `${slug} .fn issues at ${width}px`).toEqual([]);
      expect(report.scrollWidth, `${slug} scrollWidth at ${width}px`).toBe(width);
    }
  });
}
