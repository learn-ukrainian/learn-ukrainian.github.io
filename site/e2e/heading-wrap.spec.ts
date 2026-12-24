import { readFileSync, readdirSync } from 'node:fs';
import { expect, test } from './support/hardened-browser.mjs';

const entries = 'src/data/bio/entries';
const lives = readdirSync(entries).filter(
  (slug) => JSON.parse(readFileSync(`${entries}/${slug}/entry.json`, 'utf8')).published,
);
const pages = [
  '/bio/',
  '/hist/era/kingdom/',
  ...lives.map((slug) => `/bio/${slug}/`),
  '/whats-new/',
];
// The A1 redesign is only served by the Trail Post preview build.
const preview = process.env.TRAIL_POST_PREVIEW_URL?.replace(/\/+$/, '');
if (preview || process.env.LU_TRAIL_POST === 'preview') {
  pages.push(`${preview ?? ''}/a1-v1/`, `${preview ?? ''}/a1-v1/sounds-letters-and-hello/`);
}

async function measureHeadings() {
  await document.fonts.ready;
  const titles = document.querySelectorAll<HTMLElement>(
    'h1,h2,h3,[role=heading],.brand,.tp-logo,.way .story a,.rail b,.finder li a,main ul li a[href^="/bio/"],' +
      '.tp-hero-hint,.tp-hero-first,.tp-lesson-titles,.tp-lesson-subtitle,.admonition-title',
  );
  const words = new Intl.Segmenter(document.documentElement.lang, { granularity: 'word' });
  const range = document.createRange();
  const splits = [];
  for (const title of titles) {
    const walker = document.createTreeWalker(title, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      for (const { index, segment, isWordLike } of words.segment(node.textContent ?? '')) {
        if (!isWordLike) continue;
        range.setStart(node, index);
        range.setEnd(node, index + segment.length);
        // Fallback fonts can give one word multiple fragments on the same line.
        const boxes = Array.from(range.getClientRects()).filter((box) => box.width);
        if (boxes.some((box) => box.top - boxes[0].top > boxes[0].height / 2)) {
          splits.push({ title: title.innerText, word: segment });
        }
      }
    }
  }
  return { splits, overflow: document.documentElement.scrollWidth - innerWidth };
}

// Notes headings come from each life's afterword HTML, so a narrow column can meet
// a long word that no live page carries yet (#13931: Stus's chapter subheadings).
test('notes subheading sized in rem splits a long word mid-word at 390px with larger text', async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 900 });
  const session = await page.context().newCDPSession(page);
  await page.goto(`/bio/${lives[0]}/`);
  await expect(page.locator('html[data-trail-post] .notes')).toBeAttached();
  await session.send('Page.setFontSizes', { fontSizes: { standard: 24 } });
  await page.evaluate(() => {
    document.documentElement.style.setProperty('--tp-serif', '"Noto Sans", serif');
    const notes = document.querySelector('.notes')!;
    const heading = Object.assign(document.createElement('h3'), {
      textContent: 'Двоє першокласників',
    });
    const afterword = notes.querySelector(':scope > h2');
    if (afterword) afterword.after(heading);
    else notes.prepend(heading);
  });
  expect(await page.evaluate(measureHeadings)).toEqual({ splits: [], overflow: 0 });
});

for (const locale of ['uk', 'en']) {
  test.describe(locale, () => {
    test.use({ locale });
    for (const width of [390, 1440]) {
      test(`mid-word heading wrap at ${width}px`, async ({ page }) => {
        await page.setViewportSize({ width, height: 900 });
        const session = await page.context().newCDPSession(page);
        for (const url of pages) {
          await page.goto(url);
          await expect(page.locator('html[data-trail-post] h1').first()).toBeVisible();
          const tabs = page.locator('.tp-reader [role=tablist] [role=tab]');
          const count = await tabs.count();
          for (const size of [16, 24]) {
            // Chrome's large default text and the bundled fallback reproduce the
            // split even on machines with narrower system serif fonts.
            await session.send('Page.setFontSizes', { fontSizes: { standard: size } });
            if (size === 24) {
              await page.evaluate(() =>
                document.documentElement.style.setProperty('--tp-serif', '"Noto Sans", serif'),
              );
            }
            for (let i = 0; i < Math.max(1, count); i++) {
              if (count) await tabs.nth(i).click();
              expect
                .soft(await page.evaluate(measureHeadings), `${url} font ${size} tab ${i}`)
                .toEqual({
                  splits: [],
                  overflow: 0,
                });
            }
          }
        }
      });
    }
  });
}
