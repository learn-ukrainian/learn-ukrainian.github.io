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
  const published = readdirSync('src/data/bio/entries').filter(
    (slug) => JSON.parse(read(join('src/data/bio/entries', slug, 'entry.json'))).published === true,
  );
  await expect(page.locator('.finder li')).toHaveCount(published.length);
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
        const scene = page.locator('.entrance-top .scene img:visible');
        const shown = () => scene.evaluate((img: HTMLImageElement) => img.currentSrc);
        await expect.poll(shown).toMatch(theme === 'dark' ? /songbook-night\./ : /songbook\./);
        await page.locator('.site-menu summary').click();
        await expect(page.locator('.site-menu a[href="/bio/"]')).toBeVisible();
        await page.keyboard.press('Escape');
        await page.locator('#theme').click();
        await expect.poll(shown).toMatch(theme === 'dark' ? /songbook\./ : /songbook-night\./);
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
    await page.locator('.start').click();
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

  test('the entrance finds a published life and never names an unfinished one (defect class: unfinished_life_promised)', async ({
    page,
  }) => {
    await page.goto('/bio/');
    await expect(page.locator('.finder li')).toHaveCount(3);
    await expect(page.locator('main')).not.toContainText('Future reader');
    await page.locator('#find').fill('Test reader');
    await page.locator('.finder li:visible a').click();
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
              const cover = await image.evaluate((img) => !!img.closest('.front'));
              await expect(image).toHaveAttribute('loading', cover ? 'eager' : 'lazy');
              if (cover) await expect(image).toHaveAttribute('fetchpriority', 'high');
              await expect(image).toHaveAttribute('srcset', /\.webp 1x, .+@2x\.webp 2x/);
              await image.scrollIntoViewIfNeeded();
              await image.evaluate((img: HTMLImageElement) => img.decode());
              expect(
                await image.evaluate((img: HTMLImageElement) => {
                  const original = Number(img.getAttribute('width'));
                  const small = !!img.closest('.front') && innerWidth <= 760 && original > 360;
                  const expected = small ? '/covers' + location.pathname.slice(0, -1) + '.webp' : new URL(img.src).pathname;
                  return new URL(img.currentSrc).pathname === expected && img.naturalWidth === (small ? 360 : original);
                }),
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

test('glossary word buttons never orphan adjacent opening or closing punctuation onto another line at 390px (defect class: bio_orphaned_punctuation_around_glossary_word)', async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 900 });
  const entries = publishedEntries();
  expect(entries.length).toBeGreaterThan(0);

  let checkedBounds = 0;
  let checkedOpeningBounds = 0;
  for (const entry of entries) {
    await page.goto(`/bio/${entry.slug}/`);
    await page.evaluate(() => document.fonts.ready);

    const result = await page.evaluate(() => {
      const violations: string[] = [];
      let openingBoundCount = 0;
      const bounds = [...document.querySelectorAll<HTMLElement>('.word-bound')];
      for (const bound of bounds) {
        const button = bound.querySelector<HTMLElement>('button.word');
        if (!button) continue;
        const openNode = button.previousSibling;
        const hasOpen =
          openNode?.nodeType === Node.TEXT_NODE && Boolean(openNode.textContent?.length);
        const punctNode = button.nextSibling;
        const hasPunct =
          punctNode?.nodeType === Node.TEXT_NODE && Boolean(punctNode.textContent?.length);
        if (!hasOpen && !hasPunct) {
          violations.push(`missing adjacent punctuation text node in "${bound.textContent}"`);
          continue;
        }
        const btnRange = document.createRange();
        btnRange.selectNodeContents(button);
        const btnRects = [...btnRange.getClientRects()].filter((r) => r.width > 0 && r.height > 0);
        if (!btnRects.length) continue;

        if (hasOpen && openNode) {
          openingBoundCount++;
          const openRange = document.createRange();
          openRange.selectNodeContents(openNode);
          const openRects = [...openRange.getClientRects()].filter(
            (r) => r.width > 0 && r.height > 0,
          );
          if (openRects.length) {
            const firstBtn = btnRects[0];
            const lastOpen = openRects[openRects.length - 1];
            if (Math.abs(lastOpen.top - firstBtn.top) > firstBtn.height * 0.5) {
              violations.push(
                `orphaned opening punctuation "${openNode.textContent}" before "${button.textContent}" (open top=${lastOpen.top.toFixed(1)}, btn top=${firstBtn.top.toFixed(1)})`,
              );
            }
          }
        }
        if (hasPunct && punctNode) {
          const punctRange = document.createRange();
          punctRange.selectNodeContents(punctNode);
          const punctRects = [...punctRange.getClientRects()].filter(
            (r) => r.width > 0 && r.height > 0,
          );
          if (punctRects.length) {
            const lastBtn = btnRects[btnRects.length - 1];
            const firstPunct = punctRects[0];
            if (Math.abs(firstPunct.top - lastBtn.top) > lastBtn.height * 0.5) {
              violations.push(
                `orphaned trailing punctuation "${punctNode.textContent}" after "${button.textContent}" (btn top=${lastBtn.top.toFixed(1)}, punct top=${firstPunct.top.toFixed(1)})`,
              );
            }
          }
        }
      }
      // Guard against any bare button.word adjacent to opening or closing punctuation outside .word-bound.
      const bareViolations: string[] = [];
      for (const button of document.querySelectorAll<HTMLElement>('button.word')) {
        const inBound = Boolean(button.parentElement?.classList.contains('word-bound'));
        const prev = inBound ? button.parentElement!.previousSibling : button.previousSibling;
        if (prev?.nodeType === Node.TEXT_NODE && /[«(\[„“]+$/.test(prev.textContent ?? '')) {
          bareViolations.push(
            `unwrapped opening punctuation before "${button.textContent}": "${(prev.textContent ?? '').slice(-10)}"`,
          );
        }
        const next = inBound ? button.parentElement!.nextSibling : button.nextSibling;
        if (next?.nodeType === Node.TEXT_NODE && /^[,.;:!?…»)\]]/.test(next.textContent ?? '')) {
          bareViolations.push(
            `unwrapped trailing punctuation after "${button.textContent}": "${(next.textContent ?? '').slice(0, 10)}"`,
          );
        }
      }
      return {
        boundCount: bounds.length,
        openingBoundCount,
        violations,
        bareViolations,
        scrollWidth: document.documentElement.scrollWidth,
      };
    });

    checkedBounds += result.boundCount;
    checkedOpeningBounds += result.openingBoundCount;
    expect(result.violations, `${entry.slug} orphaned punctuation`).toEqual([]);
    expect(result.bareViolations, `${entry.slug} unwrapped punctuation`).toEqual([]);
    expect(result.scrollWidth, `${entry.slug} 390px horizontal overflow`).toBe(390);
  }
  expect(checkedBounds).toBeGreaterThan(50);
  expect(checkedOpeningBounds).toBeGreaterThanOrEqual(3);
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

test('«Після розповіді» cards, tabs, and nav never clip or overlap at 390x844 and show expandability affordance (defect class: bio_practice_cards_tabs_clip_overlap_or_missing_affordance)', async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  for (const slug of [
    'danylo-romanovych',
    'hryhorii-skovoroda',
    'viktoriia-amelina',
    'vasyl-stus',
    'ivan-sirko',
  ]) {
    await page.goto(`/bio/${slug}/`);
    await page.evaluate(() => document.fonts.ready);
    await page.locator('#practice > summary').click();
    await expect(page.locator('#practice')).toHaveAttribute('open', '');

    // Verify nav links stack uniformly on 390px (bold title above subtitle).
    const navIssues = await page.evaluate(() => {
      const issues: string[] = [];
      for (const link of document.querySelectorAll<HTMLElement>('#practice nav a')) {
        const b = link.querySelector('b')?.getBoundingClientRect();
        const span = link.querySelector('span')?.getBoundingClientRect();
        if (b && span && span.top < b.bottom - 1) {
          issues.push(`nav link subtitle not stacked below title: "${link.textContent?.trim()}"`);
        }
      }
      return issues;
    });
    expect(navIssues, `${slug} #practice nav stacking`).toEqual([]);

    // Click through visible tab groups and card pickers, checking card affordance and zero clipping/overlap.
    const tabGroups = page.locator('#practice [data-tabs]');
    for (let g = 0; g < (await tabGroups.count()); g++) {
      const tabs = tabGroups.nth(g).locator('[role=tab]');
      for (let t = 0; t < (await tabs.count()); t++) {
        await tabs.nth(t).click();
        const picks = tabGroups.nth(g).locator('[data-pick]:visible');
        for (let pk = 0; pk < (await picks.count()); pk++) {
          const cards = picks.nth(pk).locator('.card:visible');
          for (let c = 0; c < (await cards.count()); c++) {
            await cards.nth(c).click();
          }
        }
      }
    }

    const pickGroups = page.locator('#practice [data-pick]:visible');
    for (let g = 0; g < (await pickGroups.count()); g++) {
      const cards = pickGroups.nth(g).locator('.card:visible');
      for (let c = 0; c < (await cards.count()); c++) {
        await cards.nth(c).click();
        const issues = await pickGroups.nth(g).evaluate((el) => {
          const out: string[] = [];
          const sheet = el.closest('.sheet')?.getBoundingClientRect();
          const cells = [...el.querySelectorAll<HTMLElement>(':scope > .cell')];
          for (let i = 0; i < cells.length; i++) {
            const cr = cells[i].getBoundingClientRect();
            const btn = cells[i].querySelector<HTMLElement>('.card');
            if (btn) {
              if (btn.scrollHeight > btn.clientHeight + 2) {
                out.push(`card ${i} clipped vertically`);
              }
              const cue = getComputedStyle(btn, '::after').content;
              if (!cue || cue === 'none' || cue === '""') {
                out.push(`card ${i} missing expandability cue`);
              }
            }
            if (sheet && cr.bottom > sheet.bottom + 1) {
              out.push(`cell ${i} exceeds sheet bottom`);
            }
            if (i > 0) {
              const prev = cells[i - 1].getBoundingClientRect();
              if (cr.top < prev.bottom - 1) {
                out.push(`cell ${i} overlaps cell ${i - 1}`);
              }
            }
          }
          return out;
        });
        expect(issues, `${slug} pick group ${g} card ${c}`).toEqual([]);
      }
    }
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
      `${slug} 390px overflow with #practice open`,
    ).toBe(390);
  }
});

for (const [width, height] of [
  [390, 844],
  [1280, 900],
] as const) {
  test(`timeline diamonds, media records, headings, family tree, paragraph spacing, and sources render cleanly at ${width}x${height} (defect class: bio_shared_template_geometry_or_hierarchy_regression)`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height });

    // 1. Timeline diamonds clearance + media records + family tree + chronology table + #sources heading on Danylo, Sirko, Stepaniv.
    for (const slug of ['danylo-romanovych', 'ivan-sirko', 'olena-stepaniv']) {
      await page.goto(`/bio/${slug}/`);
      await page.evaluate(async () => {
        await document.fonts.ready;
        document
          .querySelectorAll('main details')
          .forEach((d) => ((d as HTMLDetailsElement).open = true));
      });

      const report = await page.evaluate((vw) => {
        const issues: string[] = [];

        // Timeline diamonds must have positive left clearance inside #years .inside (never sliced on left edge).
        const inside = document.querySelector<HTMLElement>('#years .inside');
        const datesItems = [...document.querySelectorAll<HTMLElement>('#years .dates li')];
        if (inside && datesItems.length) {
          const insideLeft = inside.getBoundingClientRect().left;
          for (const li of datesItems) {
            const liRect = li.getBoundingClientRect();
            const cs = getComputedStyle(li, '::before');
            const beforeLeft = parseFloat(cs.left);
            const size = parseFloat(cs.width) || 10;
            // Rotated 45deg square extends (sqrt(2) - 1) / 2 * size (~2.1px) beyond its unrotated left edge.
            const diamondLeft = liRect.left + beforeLeft - (Math.SQRT2 - 1) * 0.5 * size;
            if (diamondLeft < insideLeft + 4) {
              issues.push(
                `timeline diamond too close to left edge: diamondLeft=${diamondLeft.toFixed(1)}, insideLeft=${insideLeft.toFixed(1)}`,
              );
              break;
            }
          }
        }

        // #media heading must match #witness/#now section heading styling (serif, non-italic, bold, same font-size).
        const media = document.getElementById('media');
        const now = document.getElementById('now');
        const witness = document.getElementById('witness');
        if (now && witness) {
          const nowCs = getComputedStyle(now);
          const witCs = getComputedStyle(witness);
          if (nowCs.fontSize !== witCs.fontSize || nowCs.fontFamily !== witCs.fontFamily) {
            issues.push(`#now style mismatch vs #witness: ${nowCs.fontSize} vs ${witCs.fontSize}`);
          }
          const relics = now.nextElementSibling;
          if (relics) {
            const gap = relics.getBoundingClientRect().top - now.getBoundingClientRect().bottom;
            if (gap < 18) issues.push(`#now too close to .relics: gap=${gap.toFixed(1)}`);
          }
        }
        if (media && witness) {
          const mediaCs = getComputedStyle(media);
          const witCs = getComputedStyle(witness);
          if (mediaCs.fontStyle !== 'normal') issues.push(`#media italic: ${mediaCs.fontStyle}`);
          if (mediaCs.fontSize !== witCs.fontSize) {
            issues.push(`#media fontSize ${mediaCs.fontSize} !== #witness ${witCs.fontSize}`);
          }
          if (parseFloat(mediaCs.marginTop) < 32) {
            issues.push(`#media marginTop too small: ${mediaCs.marginTop}`);
          }
        }

        // .record cards must keep right padding >= 8px and never clip their trailing arrow.
        for (const rec of document.querySelectorAll<HTMLElement>('.record')) {
          const cs = getComputedStyle(rec);
          const rr = rec.getBoundingClientRect();
          if (parseFloat(cs.paddingRight) < 8) {
            issues.push(`.record paddingRight < 8px (${cs.paddingRight})`);
          }
          if (rec.scrollWidth > rec.clientWidth + 1 || rr.right > vw) {
            issues.push(
              `.record clipped/overflowing: scrollW=${rec.scrollWidth}, clientW=${rec.clientWidth}, right=${rr.right}`,
            );
          }
        }

        // Family tree: distinguish main figure and separate spouse connector from children row.
        const tree = document.querySelector<HTMLElement>('#family .tree');
        if (tree) {
          const selfNode = tree.querySelector<HTMLElement>('[data-self="true"]');
          const regularNode = tree.querySelector<HTMLElement>('[data-gen="after"] a');
          if (!selfNode) issues.push('family tree missing [data-self="true"] main figure');
          else if (regularNode) {
            const selfBg = getComputedStyle(selfNode).backgroundColor;
            const regBg = getComputedStyle(regularNode).backgroundColor;
            if (selfBg === regBg)
              issues.push('family tree main figure not visually distinct from regular node');
          }
          const spouseLink = tree.querySelector<HTMLElement>(
            '[data-relation="spouse"] .spouse-link',
          );
          if (!spouseLink || spouseLink.getBoundingClientRect().width < 6) {
            issues.push('family tree missing visible spouse connector');
          }
        }

        // No duplicate consecutive «Джерела» -> «Джерела» summary headings inside #sources.
        const outerSrc = document.querySelector('#sources > summary')?.textContent?.trim();
        const firstSrc = document
          .querySelector('#sources > .inside > details > summary')
          ?.textContent?.trim();
        if (outerSrc && firstSrc && outerSrc === firstSrc) {
          issues.push(`duplicate #sources summary: "${outerSrc}" -> "${firstSrc}"`);
        }

        // Chronology table on 390px: no awkward 1-char mid-word break in first column (e.g. «Найімовірніш / е, 1253»).
        if (vw === 390) {
          for (const td of document.querySelectorAll<HTMLElement>('#ev2 table td:first-child')) {
            const text = td.textContent?.trim() ?? '';
            if (text.includes('Найімовірніше')) {
              const range = document.createRange();
              const node = td.firstChild;
              if (node && node.nodeType === Node.TEXT_NODE) {
                const wordEnd =
                  (node.textContent ?? '').indexOf('Найімовірніше') + 'Найімовірніше'.length;
                const wordStart = (node.textContent ?? '').indexOf('Найімовірніше');
                range.setStart(node, wordStart);
                range.setEnd(node, wordEnd);
                const rects = [...range.getClientRects()].filter(
                  (r) => r.width > 0 && r.height > 0,
                );
                if (rects.length > 1) {
                  issues.push(
                    `mid-word break in #ev2 table cell "${text}" (${rects.length} line boxes)`,
                  );
                }
              }
            }
          }
        }

        return { issues, scrollWidth: document.documentElement.scrollWidth };
      }, width);

      expect(report.issues, `${slug} at ${width}px`).toEqual([]);
      expect(report.scrollWidth, `${slug} scrollWidth at ${width}px with folds open`).toBe(width);
    }

    // 2. Uniform chapter/post-story paragraph spacing + styled verse blocks on Skovoroda and Stus.
    for (const slug of ['hryhorii-skovoroda', 'vasyl-stus']) {
      await page.goto(`/bio/${slug}/`);
      await page.evaluate(async () => {
        await document.fonts.ready;
        document
          .querySelectorAll('main details')
          .forEach((d) => ((d as HTMLDetailsElement).open = true));
      });

      const spacingReport = await page.evaluate(() => {
        const issues: string[] = [];
        for (const ch of document.querySelectorAll<HTMLElement>('.chapter')) {
          const pars = [...ch.querySelectorAll<HTMLElement>('.par')];
          for (let i = 1; i < pars.length; i++) {
            const prev = pars[i - 1];
            const curr = pars[i];
            if (prev.classList.contains('verse') || curr.classList.contains('verse')) continue;
            const gap = curr.getBoundingClientRect().top - prev.getBoundingClientRect().bottom;
            if (Math.abs(gap - 19.2) > 2) {
              issues.push(
                `${ch.id} uneven gap between ${prev.id} and ${curr.id}: ${gap.toFixed(1)}px`,
              );
              break;
            }
          }
        }
        // Check verse blocks have visible left border and left padding.
        for (const verseP of document.querySelectorAll<HTMLElement>('.par.verse p')) {
          const cs = getComputedStyle(verseP);
          if (parseFloat(cs.borderLeftWidth) < 2 || parseFloat(cs.paddingLeft) < 10) {
            issues.push(
              `unstyled verse block: borderLeft=${cs.borderLeftWidth}, paddingLeft=${cs.paddingLeft}`,
            );
          }
        }
        return { issues, scrollWidth: document.documentElement.scrollWidth };
      });

      expect(spacingReport.issues, `${slug} spacing/verse at ${width}px`).toEqual([]);
      expect(spacingReport.scrollWidth, `${slug} scrollWidth at ${width}px`).toBe(width);
    }

    // 3. Balanced 2-column desktop photo gallery on mixed portrait/landscape biographies.
    if (width === 1280) {
      for (const slug of ['viktoriia-amelina', 'vasyl-stus', 'ivan-franko']) {
        await page.goto(`/bio/${slug}/`);
        await page.evaluate(async () => {
          await document.fonts.ready;
          for (const img of document.querySelectorAll<HTMLImageElement>('.relics img')) {
            img.loading = 'eager';
            await img.decode().catch(() => {});
          }
        });
        const galleryReport = await page.evaluate(() => {
          const imgs = [...document.querySelectorAll<HTMLImageElement>('.relics figure img')];
          const paired = imgs.filter((img) => {
            const fig = img.closest('figure')!;
            return fig.getBoundingClientRect().width < 500;
          });
          if (paired.length < 2) return { diff: 0, upscaled: [], cropped: [] };
          const heights = paired.map((img) => img.getBoundingClientRect().height);
          const diff = Math.max(...heights) - Math.min(...heights);
          const upscaled = paired
            .filter(
              (img) => img.getBoundingClientRect().width > Number(img.getAttribute('width')) + 1,
            )
            .map((img) => img.src);
          const cropped = paired
            .filter((img) => {
              const rect = img.getBoundingClientRect();
              const renderedRatio = rect.width / rect.height;
              const naturalRatio = img.naturalWidth / img.naturalHeight;
              return Math.abs(renderedRatio - naturalRatio) > 0.03;
            })
            .map((img) => img.src);
          return { diff, upscaled, cropped };
        });
        expect(galleryReport.upscaled, `${slug} upscaled .relics images`).toEqual([]);
        expect(galleryReport.cropped, `${slug} cropped mixed-pair .relics images`).toEqual([]);
        expect(
          galleryReport.diff,
          `${slug} paired .relics image height imbalance at 1280px`,
        ).toBeLessThanOrEqual(45);
      }
    }
  });
}

for (const [width, height] of [
  [390, 844],
  [1280, 900],
] as const) {
  test(`FamilyTree children descent stem originates from the self-to-spouse marriage bar at ${width}x${height} (defect class: bio_family_tree_descent_misaligned_from_marriage)`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height });

    for (const slug of ['danylo-romanovych', 'ivan-sirko'] as const) {
      await page.goto(`/bio/${slug}/`);
      await page.evaluate(async () => {
        await document.fonts.ready;
        const family = document.getElementById('family') as HTMLDetailsElement | null;
        if (family) family.open = true;
      });

      const geom = await page.evaluate((currentSlug) => {
        const tree = document.querySelector<HTMLElement>('#family .tree');
        if (!tree) return { ok: false as const, error: 'missing #family .tree' };
        const beside = tree.querySelector<HTMLElement>('[data-gen="beside"]');
        const after = tree.querySelector<HTMLElement>('[data-gen="after"]');
        const children = tree.querySelector<HTMLElement>('.branch-children');
        const selfNode = tree.querySelector<HTMLElement>('.node-self');
        const spouseLink = tree.querySelector<HTMLElement>('[data-relation="spouse"] .spouse-link');
        const spouseNode = tree.querySelector<HTMLElement>('[data-relation="spouse"] .node-spouse');
        const stem = tree.querySelector<HTMLElement>('[data-relation="spouse"] .descent-stem');
        if (!beside || !after || !children || !selfNode || !spouseLink || !spouseNode || !stem) {
          return { ok: false as const, error: 'missing required family tree elements' };
        }
        const besideRect = beside.getBoundingClientRect();
        const afterRect = after.getBoundingClientRect();
        const childrenRect = children.getBoundingClientRect();
        const selfRect = selfNode.getBoundingClientRect();
        const spouseLinkRect = spouseLink.getBoundingClientRect();
        const spouseRect = spouseNode.getBoundingClientRect();
        const stemRect = stem.getBoundingClientRect();

        const stemCenterX = (stemRect.left + stemRect.right) / 2;
        const spouseLinkCenterX = (spouseLinkRect.left + spouseLinkRect.right) / 2;
        const childrenCenterX = (childrenRect.left + childrenRect.right) / 2;

        const bridgeCs = getComputedStyle(beside, '::after');
        const bridgeLeft = besideRect.left + parseFloat(bridgeCs.left);
        const bridgeRight = besideRect.right - parseFloat(bridgeCs.right);

        const prevSibling = selfNode.previousElementSibling as HTMLElement | null;
        const prevSiblingRect = prevSibling ? prevSibling.getBoundingClientRect() : null;

        return {
          ok: true as const,
          error: null,
          slug: currentSlug,
          stemWidth: stemRect.width,
          stemHeight: stemRect.height,
          stemTop: stemRect.top,
          stemBottom: stemRect.bottom,
          stemCenterX,
          spouseLinkCenterX,
          spouseLinkTop: spouseLinkRect.top,
          spouseLinkBottom: spouseLinkRect.bottom,
          selfLeft: selfRect.left,
          selfRight: selfRect.right,
          spouseLeft: spouseRect.left,
          afterTop: afterRect.top,
          childrenCenterX,
          bridgeLeft,
          bridgeRight,
          prevSiblingRight: prevSiblingRect ? prevSiblingRect.right : null,
        };
      }, slug);

      expect(geom.error, `${slug} at ${width}px`).toBeNull();
      if (!geom.ok) continue;

      expect(geom.stemWidth, `${slug} stem width`).toBeGreaterThanOrEqual(1.5);
      expect(geom.stemHeight, `${slug} stem height`).toBeGreaterThanOrEqual(16);
      // Stem originates horizontally at the center of .spouse-link (between self and spouse).
      expect(
        Math.abs(geom.stemCenterX - geom.spouseLinkCenterX),
        `${slug} stem x aligned with .spouse-link center`,
      ).toBeLessThanOrEqual(2);
      expect(
        geom.stemCenterX,
        `${slug} stem x must be to the right of self card`,
      ).toBeGreaterThanOrEqual(geom.selfRight - 1);
      expect(
        geom.stemCenterX,
        `${slug} stem x must be to the left of spouse card`,
      ).toBeLessThanOrEqual(geom.spouseLeft + 1);
      // On Danylo (multi-kin), ensure stem is NOT in the gap between Сестра and Данило.
      if (geom.prevSiblingRight !== null) {
        expect(
          geom.stemCenterX,
          `${slug} stem must not hang between previous sibling and self`,
        ).toBeGreaterThan(geom.selfLeft + 10);
      }
      // Stem starts at the marriage bar vertical midpoint and connects down to .gen-after top rail.
      const marriageMidY = (geom.spouseLinkTop + geom.spouseLinkBottom) / 2;
      expect(
        Math.abs(geom.stemTop - marriageMidY),
        `${slug} stem starts at marriage bar`,
      ).toBeLessThanOrEqual(6);
      expect(
        Math.abs(geom.stemBottom - geom.afterTop),
        `${slug} stem meets .gen-after rail`,
      ).toBeLessThanOrEqual(4);
      // Horizontal bridge connects children rail center and marriage stem cleanly.
      const expectedMinX = Math.min(geom.childrenCenterX, geom.stemCenterX);
      const expectedMaxX = Math.max(geom.childrenCenterX, geom.stemCenterX);
      expect(
        geom.bridgeLeft,
        `${slug} bridge left covers stem-to-children span`,
      ).toBeLessThanOrEqual(expectedMinX + 2);
      expect(
        geom.bridgeRight,
        `${slug} bridge right covers stem-to-children span`,
      ).toBeGreaterThanOrEqual(expectedMaxX - 2);
    }
  });
}

test('low-specificity .inside prose rules preserve .kind, .ask, .coda, .old, .people, and .src ul spacing (defect class: bio_inside_prose_margin_clobbers_practice_components)', async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  for (const slug of [
    'danylo-romanovych',
    'hryhorii-skovoroda',
    'ivan-franko',
    'vasyl-stus',
    'viktoriia-amelina',
  ] as const) {
    await page.goto(`/bio/${slug}/`);
    await page.evaluate(async () => {
      await document.fonts.ready;
      document
        .querySelectorAll('main details')
        .forEach((d) => ((d as HTMLDetailsElement).open = true));
    });

    const report = await page.evaluate(() => {
      const issues: string[] = [];
      const kinds = [...document.querySelectorAll<HTMLElement>('#practice .inside .kind')];
      for (const el of kinds) {
        const cs = getComputedStyle(el);
        if (parseFloat(cs.marginBottom) !== 0 || parseFloat(cs.marginTop) !== 0) {
          issues.push(`.kind margin clobbered: top=${cs.marginTop}, bottom=${cs.marginBottom}`);
        }
      }
      for (const el of document.querySelectorAll<HTMLElement>('#practice .inside .ask')) {
        const cs = getComputedStyle(el);
        if (parseFloat(cs.marginTop) < 18 || parseFloat(cs.marginBottom) > 16) {
          issues.push(`.ask margin clobbered: top=${cs.marginTop}, bottom=${cs.marginBottom}`);
        }
      }
      for (const el of document.querySelectorAll<HTMLElement>('#practice .inside .coda')) {
        const cs = getComputedStyle(el);
        if (parseFloat(cs.marginTop) < 20) {
          issues.push(`.coda marginTop clobbered: ${cs.marginTop}`);
        }
      }
      for (const el of document.querySelectorAll<HTMLElement>('#practice .inside .old')) {
        const cs = getComputedStyle(el);
        if (parseFloat(cs.marginBottom) < 20) {
          issues.push(`.old marginBottom clobbered: ${cs.marginBottom}`);
        }
      }
      for (const el of document.querySelectorAll<HTMLElement>('#practice .inside .src ul')) {
        const cs = getComputedStyle(el);
        if (parseFloat(cs.paddingLeft) !== 0 || parseFloat(cs.marginBottom) !== 0) {
          issues.push(
            `.src ul spacing clobbered: paddingLeft=${cs.paddingLeft}, marginBottom=${cs.marginBottom}`,
          );
        }
      }
      for (const el of document.querySelectorAll<HTMLElement>('#family .inside ul.people')) {
        const cs = getComputedStyle(el);
        if (parseFloat(cs.paddingLeft) !== 0) {
          issues.push(`.people paddingLeft clobbered: ${cs.paddingLeft}`);
        }
      }
      // Plain prose paragraphs inside #open .inside or #sources .inside still get 1.1rem spacing (and 0 on last-child).
      const plainPs = [
        ...document.querySelectorAll<HTMLElement>('#open .inside > p, #sources .inside > p'),
      ];
      for (const p of plainPs) {
        const cs = getComputedStyle(p);
        const isLast = p.matches(':last-child');
        if (isLast && parseFloat(cs.marginBottom) !== 0) {
          issues.push(`last plain .inside > p marginBottom=${cs.marginBottom}`);
        } else if (!isLast && parseFloat(cs.marginBottom) < 15) {
          issues.push(`non-last plain .inside > p marginBottom=${cs.marginBottom}`);
        }
      }
      return { kindCount: kinds.length, plainPCount: plainPs.length, issues };
    });

    expect(report.kindCount, `${slug} has .kind headers`).toBeGreaterThan(0);
    expect(report.plainPCount, `${slug} has plain .inside > p`).toBeGreaterThan(0);
    expect(report.issues, `${slug} .inside specificity regressions`).toEqual([]);
  }
});
