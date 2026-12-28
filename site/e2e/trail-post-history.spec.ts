// The history section: hidden in the public build until a lesson is published, and
// readable on a phone, on a desk, in the dark and by keyboard in a test build.
import { createHash } from 'node:crypto';
import { mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { AxeBuilder } from '@axe-core/playwright';
import { axeViolations } from './support/axe';
import { expect, test } from './support/hardened-browser.mjs';
import { buildFixture } from '../src/trail-post/history/build-fixture.ts';
import type { LessonData } from '../src/trail-post/history/lesson.ts';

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
  const blocks = JSON.parse(text).sections.flatMap(
    (part: LessonData['sections'][0]) => part.blocks,
  );
  const stops = blocks.flatMap((block: { stops?: { mark: string; name: string }[] }) =>
    (block.stops ?? []).map(({ mark, name }) => [mark, name]),
  );
  // Some stories move over their map step by step.
  return {
    slug,
    steps: text.includes('"at": {'),
    stops: Object.fromEntries(stops) as Record<string, string>,
  };
});

/** Traces of the unpublished lessons of `folder` in a built site. */
function findLeaks(dist: string, folder: string) {
  const drafts = readdirSync(folder).flatMap((slug) => {
    const { published, title, period, whats_new } = JSON.parse(
      read(join(folder, slug, 'lesson.json')),
    );
    // A title can be an ordinary phrase that a biography uses too. It counts when it stands alone.
    const lines = [period, whats_new?.uk, `>${title}<`, `"${title}"`].filter(Boolean) as string[];
    return published ? [] : [{ slug, lines }];
  });
  const files = new Set(
    drafts.flatMap(({ slug }) =>
      readdirSync(join(folder, slug))
        .filter((name) => /\.(?:webp|woff2)$/.test(name))
        .map((name) => hash(join(folder, slug, name))),
    ),
  );
  const leaks: string[] = [];
  for (const file of readdirSync(dist, { recursive: true, encoding: 'utf8' })) {
    if (/\.(?:webp|woff2)$/.test(file) && files.has(hash(join(dist, file)))) leaks.push(file);
    const text = /\.(?:html|css|svg|m?js|xml|json|md|txt)$/.test(file)
      ? decode(read(join(dist, file)))
      : '';
    // An address of the old course may wait for its lesson. Until then it leads to the entrance.
    if (/^<!doctype html><title>Redirecting to: \/hist\/<\/title>/i.test(text)) continue;
    for (const { slug, lines } of drafts)
      if (
        file.startsWith(`hist/${slug}/`) ||
        file === `hist/era/thumb/event/${slug}.webp` ||
        text.includes(`/hist/${slug}/`) ||
        lines.some((line) => text.includes(line))
      )
        leaks.push(file + ': ' + slug);
  }
  return leaks;
}

test('an old address of the history course leads to the section (defect class: retired_address_lost_or_misdirected)', async ({
  page,
}) => {
  await page.goto('/hist/chornobyl/');
  await expect(page).toHaveURL(/\/hist\/$/);
  await expect(page.locator('main h1')).toHaveText('Історія України');
});

test('the check for leaks finds every trace of a draft and lets its old address wait (defect class: leak_check_misses_draft_or_blocks_retired_address)', () => {
  const root = mkdtempSync(join(tmpdir(), 'history-leaks-'));
  const write = (file: string, text: string) => {
    mkdirSync(dirname(join(root, file)), { recursive: true });
    writeFileSync(join(root, file), text);
  };
  const draft = {
    published: false,
    title: 'Сьогодні',
    period: 'Час чернетки',
    whats_new: { uk: 'Рядок\u00a0& «чернетка»' },
  };
  const other = { published: true, title: 'Чорнобиль', period: '1986' };
  try {
    write('lessons/chornobyl/lesson.json', JSON.stringify(draft));
    write('lessons/chornobyl/wall.webp', 'picture');
    write('lessons/chornobyl-1986/lesson.json', JSON.stringify(other));
    // The real page of a waiting address, a published lesson whose name starts the same way, and
    // a sentence that holds the title as an ordinary word.
    const stub = 'hist/chornobyl/index.html';
    write('clean/' + stub, read(join('dist', stub)));
    write('clean/hist/chornobyl-1986/index.html', '<a href="/hist/chornobyl-1986/">1986</a>');
    write('clean/bio/index.html', '<p>Сьогодні тут музей.</p>');
    expect(findLeaks(join(root, 'clean'), join(root, 'lessons'))).toEqual([]);

    const traces = {
      [stub]: '<p>Сторінка</p>',
      'hist/era/thumb/event/chornobyl.webp': 'small picture',
      'copy.webp': 'picture',
      'sitemap-0.xml': '<loc>https://example.org/hist/chornobyl/</loc>',
      'hist/index.html': '<p>Рядок&nbsp;&#x26; «чернетка»</p>',
      'hist/era/dignity/index.html': '<small>Час чернетки</small>',
      'search/index.html': '<b>Сьогодні</b>',
    };
    for (const [file, text] of Object.entries(traces)) write('leaked/' + file, text);
    const found = findLeaks(join(root, 'leaked'), join(root, 'lessons'));
    expect(found.map((leak) => leak.split(': ')[0]).sort()).toEqual(Object.keys(traces).sort());
  } finally {
    rmSync(root, { recursive: true });
  }
});

test('the public build does not name, link or list an unpublished lesson (defect class: draft_lesson_leaks)', () => {
  expect(findLeaks('dist', LESSONS)).toEqual([]);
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
          // One call for all pictures: a call for each took almost a third of this test.
          const broken = await page.locator('main img[src]').evaluateAll(async (images) => {
            const failed: string[] = [];
            for (const image of images as HTMLImageElement[]) {
              // A hidden picture may never load, so waiting for it would only use up the time of the test.
              if (!image.checkVisibility({ visibilityProperty: true })) {
                failed.push(image.src + ' is hidden');
                continue;
              }
              // Chrome's own call, as in Playwright: the page must be scanned at the same place.
              (image as unknown as { scrollIntoViewIfNeeded(): void }).scrollIntoViewIfNeeded();
              await image.decode().catch(() => failed.push(image.src + ' cannot be read'));
            }
            return failed;
          });
          expect(broken, path).toEqual([]);
          // Defect class: credit_glued_to_caption. The credit follows the last sentence without a space.
          const glued = await page
            .locator('main figcaption small')
            .evaluateAll(
              (credits) =>
                credits.filter((credit) => getComputedStyle(credit).display !== 'block').length,
            );
          expect(glued, path).toBe(0);
          expect(await page.evaluate(() => document.documentElement.scrollWidth), path).toBe(width);
          expect(
            (await axeViolations(page, new AxeBuilder({ page })))
              .filter(({ impact }) => impact === 'serious' || impact === 'critical')
              .map(({ id, nodes }) => path + id + ': ' + nodes[0].target),
          ).toEqual([]);
        }
        expect(errors).toEqual([]);
      });

  // A lesson and a life share one bar; the course pages have their own.
  for (const width of [320, 360, 390])
    test(`the top bar keeps its words whole and its buttons apart at ${width} (defect class: top_bar_breaks_word_or_shrinks_button)`, async ({
      page,
    }) => {
      await page.setViewportSize({ width, height: 700 });
      for (const path of [`/hist/${lessons[0].slug}/`, '/bio/bohdan-khmelnytskyi/', '/a2/']) {
        await page.goto(path);
        await page.evaluate(() => document.fonts.ready);
        const { buttons, faults } = await page.getByRole('banner').evaluate((bar) => {
          const faults: string[] = [];
          const name = (el: Element) => el.id || el.localName;
          const seen = (el: Element) =>
            el.checkVisibility() && !el.closest('nav') && el.getBoundingClientRect().width > 1;
          const texts = document.createTreeWalker(bar, NodeFilter.SHOW_TEXT);
          while (texts.nextNode()) {
            const text = texts.currentNode as Text;
            if (!seen(text.parentElement!)) continue;
            for (const word of text.data.matchAll(/\p{L}+/gu)) {
              const range = document.createRange();
              range.setStart(text, word.index);
              range.setEnd(text, word.index + word[0].length);
              if (range.getClientRects().length > 1) faults.push('broken: ' + word[0]);
            }
          }
          for (const el of bar.querySelectorAll('*'))
            if (
              seen(el) &&
              getComputedStyle(el).overflowX !== 'visible' &&
              el.scrollWidth > el.clientWidth
            )
              faults.push('cut: ' + el.textContent!.trim());
          const controls = [...bar.querySelectorAll('a, button, summary')].filter(seen);
          const buttons = controls.filter((el) => !el.matches('a'));
          for (const el of buttons)
            if (el.getBoundingClientRect().height < 44) faults.push('low: ' + name(el));
          controls.forEach((el, i) => {
            const a = el.getBoundingClientRect();
            if (a.left < 0 || a.right > innerWidth) faults.push('outside: ' + name(el));
            for (const other of controls.slice(i + 1)) {
              const b = other.getBoundingClientRect();
              if (a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom)
                faults.push('overlap: ' + name(el) + ' and ' + name(other));
            }
          });
          return { buttons: buttons.length, faults };
        });
        expect(buttons, path).toBe(3);
        expect(faults, path).toEqual([]);
      }
    });

  test('a reader without a mouse opens a word, a stop, a picture and the contents', async ({
    page,
  }) => {
    await page.goto('/hist/');
    await page.locator('a.start').first().press('Enter');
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

  for (const [width, font] of [
    [390, 16],
    [390, 32],
    [1280, 16],
  ])
    test(`the map button names only the place of the text at the reading line and hides no line at ${width} with letters of ${font} (defect class: map_button_names_no_stop_or_stays_or_covers_text)`, async ({
      page,
    }) => {
      test.setTimeout(30_000 + lessons.length * 15_000);
      await page.setViewportSize({ width, height: 700 });
      const session = await page.context().newCDPSession(page);
      await session.send('Page.setFontSizes', { fontSizes: { standard: font } });
      for (const { slug, steps, stops } of lessons) {
        await page.goto('/hist/' + slug + '/');
        const { labels, faults } = await page.evaluate(async (stops) => {
          const root = document.documentElement;
          // A phone without Arial shows Noto Sans, which is wider.
          root.style.setProperty('--tp-sans', "'Noto Sans'");
          await document.fonts.load("700 16px 'Noto Sans'", 'На карті');
          await document.fonts.ready;
          const here = document.getElementById('here')!;
          const dock = here.parentElement!;
          const map = document.querySelector('.l-map')!;
          const names = new Set(Object.values(stops).map((name) => 'На карті: ' + name));
          const line = parseFloat(getComputedStyle(root).scrollPaddingTop) + 1;
          const box = (el: Element) => el.getBoundingClientRect();
          const nav = box(document.querySelector('header')!).bottom;
          // The smallest blocks of the lesson: a row, a heading, a map, a list.
          const blocks = [
            ...document.querySelectorAll<HTMLElement>(
              '.lesson > :not(.l-part), .l-part > :not(.l-beside, .l-aside), .l-aside > h3, .l-row',
            ),
          ];
          const unseen = new Set<{ top: number; bottom: number; text: string }>();
          const texts = document.createTreeWalker(
            document.querySelector('.lesson')!,
            NodeFilter.SHOW_TEXT,
          );
          while (texts.nextNode()) {
            const { data, parentElement } = texts.currentNode as Text;
            if (!data.trim() || parentElement!.closest('svg') || !parentElement!.checkVisibility())
              continue;
            const range = document.createRange();
            range.selectNodeContents(texts.currentNode);
            for (const { top, bottom } of range.getClientRects())
              unseen.add({ top: top + scrollY, bottom: bottom + scrollY, text: data.trim() });
          }
          // The button can change where a block begins. Every screen between is read too.
          const places = blocks.flatMap((block) => {
            const top = box(block).top + scrollY - line;
            const steps = Math.ceil(box(block).height / 300);
            return [top - 2, ...Array.from({ length: steps }, (_, i) => top + 2 + i * 300)];
          });
          // The page answers a scroll in its next frame. Here that frame comes at once, so that
          // thousands of places take seconds. The other tests wait for the real frames.
          window.requestAnimationFrame = (draw) => {
            queueMicrotask(() => draw(0));
            return 0;
          };
          const labels = new Set<string>();
          const faults = new Set<string>();
          for (const place of places) {
            scrollTo(0, place);
            dispatchEvent(new Event('scroll'));
            await Promise.resolve();
            const label = here.hidden ? '' : here.textContent!;
            const read = blocks.filter((el) => box(el).top <= line && box(el).bottom > line);
            const own = read.map(({ dataset: { at } }) => (at ? 'На карті: ' + stops[at] : ''));
            const about = label + ' over: ' + read.map((el) => el.textContent!.trim().slice(0, 40));
            if (label) {
              labels.add(label);
              if (!names.has(label)) faults.add('not on the map: ' + label);
              if (own.length && !own.includes(label))
                faults.add('not the place of the text: ' + about);
              if ((here.ariaLabel ?? label) !== label) faults.add('spoken: ' + here.ariaLabel);
              if (here.scrollWidth > here.clientWidth) faults.add('cut: ' + label);
              // Text beside the button means that the button hides the rest of that line.
              const { top, height } = box(here);
              for (let x = 1; x < innerWidth; x += 4)
                if (document.elementFromPoint(x, top + height / 2)?.closest('.lesson'))
                  faults.add('line beside: ' + label);
            } else if (own.length && own.every(Boolean) && box(map).top >= innerHeight)
              faults.add('missing: ' + own + about);
            const end = dock.checkVisibility() ? box(dock).top : innerHeight;
            for (const text of unseen)
              if (text.top - scrollY >= nav && text.bottom - scrollY <= end) unseen.delete(text);
          }
          for (const { text } of unseen) faults.add('never seen whole: ' + text);
          return { labels: [...labels], faults: [...faults] };
        }, stops);
        expect(faults, slug).toEqual([]);
        expect(labels.length > 0, slug).toBe(steps);
      }
    });

  test('the bar of the map buttons hides neither a focused link nor the end of the page (defect class: map_bar_hides_focus_or_footer)', async ({
    page,
  }) => {
    await page.setViewportSize({ width: 320, height: 700 });
    await page.goto('/hist/trypillia/');
    // A stop that leads to a row with a place: a chapter heading has none, so its bar is lower.
    await page.locator('.l-stops a[href^="#p"]').last().press('Enter');
    await expect(page.locator('#back')).toBeVisible();
    await expect(page.locator('#here')).toBeVisible();
    const hidden = (selector: string) =>
      page.locator(selector).evaluateAll((links) =>
        links
          .filter((link) => {
            const { left, top, height } = link.getClientRects()[0];
            const above = document.elementFromPoint(left + 2, top + height / 2);
            return !link.contains(above);
          })
          .map((link) => link.textContent),
      );
    for (let i = 0; i < 12; i++) {
      await page.keyboard.press('Tab');
      expect(await hidden('.lesson a:focus')).toEqual([]);
    }
    await page.evaluate(() => scrollTo(0, document.documentElement.scrollHeight));
    await expect(page.locator('#back')).toBeVisible();
    expect(await hidden('.site-footer a')).toEqual([]);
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
