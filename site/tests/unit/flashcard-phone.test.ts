/**
 * Defect class (#14675): a flashcard face cuts off or spills its text, because the card
 * has a fixed size or a long word is wider than the card. Real Chrome lays out the
 * longest card texts of all A1 and A2 pages with the shared lesson styles.
 */
import { readFileSync, readdirSync } from 'node:fs';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import type { Browser, Page } from '@playwright/test';
import FlashcardDeck from '@site/src/components/FlashcardDeck';
import { launchHardenedChromium } from '../../e2e/support/hardened-browser.mjs';

type Card = { front: string; back: string; subtitle?: string };

const PAGE_PADDING = 48; // left and right of the deck on a lesson page
const css = readFileSync('src/styles/lesson.css', 'utf8');

const pageCards: Card[] = ['a1-v1', 'a2'].flatMap((level) => {
  const dir = `src/content/docs/${level}`;
  return readdirSync(dir).filter((file) => file.endsWith('.mdx')).flatMap((file) =>
    [...readFileSync(`${dir}/${file}`, 'utf8').matchAll(/<FlashcardDeck [^\n]*?JSON\.parse\(`(.*?)`\)/g)]
      // The JSON sits in a JavaScript template literal: undo its escapes first.
      .flatMap(([, literal]) => JSON.parse(literal.replace(/\\([\\`$])/g, '$1')) as Card[]));
});
const longestWord = (text: string) => Math.max(...text.split(/\s+/).map((word) => word.length));
const longest = (size: (card: Card) => number) => [...pageCards].sort((a, b) => size(b) - size(a)).slice(0, 50);
const wideWord = 'щ'.repeat(40); // wider than a whole row on a phone
const cards = [...new Set([
  // Longer than any card today: the card must grow in height, not only in width.
  { front: 'слово '.repeat(40), back: 'word '.repeat(40), subtitle: 'пояснення '.repeat(10) },
  { front: wideWord, back: wideWord },
  ...longest((card) => longestWord(card.front)),
  ...longest((card) => longestWord(card.back)),
  ...longest((card) => card.front.length),
  ...longest((card) => card.back.length),
])];

let browser: Browser;
let page: Page;

beforeAll(async () => {
  browser = await launchHardenedChromium();
  page = await browser.newPage();
  const deck = renderToStaticMarkup(createElement(FlashcardDeck, { cards }));
  await page.setContent(`<!doctype html><html lang="en"><style>*{box-sizing:border-box}
    body{margin:0 ${PAGE_PADDING / 2}px;font:16px/1.7 'Noto Sans',sans-serif}${css}
    /* measure the back face unmirrored */ .flashcard-back{transform:none!important}</style>${deck}`);
}, 30_000);

afterAll(async () => {
  await browser?.close();
});

describe('flashcards on a phone', () => {
  it('finds the cards of the lesson pages', () => {
    expect(pageCards.length).toBeGreaterThan(3000);
  });

  it.each([320, 360, 390, 1440])('no face cuts off, spills or splits a word at %ipx', async (width) => {
    await page.setViewportSize({ width, height: 800 });
    const faults = await page.evaluate((wideWord) => {
      const found: string[] = [];
      const range = document.createRange();
      const deck = document.querySelector('.flashcards')!.getBoundingClientRect();
      for (const face of document.querySelectorAll('.flashcard-front, .flashcard-back')) {
        const box = face.getBoundingClientRect();
        // A face that grows with its text can still leave the deck, and with it the screen.
        if (box.left < deck.left - 1 || box.right > deck.right + 1) found.push(`wider than the deck: ${face.textContent}`);
        for (const span of face.querySelectorAll('span')) {
          const node = span.firstChild!;
          for (const word of node.textContent!.matchAll(/[\p{L}\u0301'’ʼ]+/gu)) {
            range.setStart(node, word.index);
            range.setEnd(node, word.index + word[0].length);
            const lines = [...range.getClientRects()].filter((rect) => rect.width);
            if (lines.some((r) => r.left < box.left || r.right > box.right || r.top < box.top || r.bottom > box.bottom)) {
              found.push(`outside: ${word[0]}`);
            }
            // Chrome under test has no hyphenation dictionary, so any break is one without a hyphen.
            // Only a word that no row can hold may be split.
            if (word[0] !== wideWord && lines.some((r) => r.top - lines[0].top > lines[0].height / 2)) found.push(`split: ${word[0]}`);
          }
        }
      }
      return found;
    }, wideWord);
    expect(faults).toEqual([]);
  });

  it('lets the browser hyphenate Ukrainian words only', async () => {
    const hyphens = await page.evaluate(() => ['front', 'back'].map((side) =>
      getComputedStyle(document.querySelector(`.flashcard-${side} .flashcard-word`)!).hyphens));
    expect(hyphens).toEqual(['auto', 'manual']);
  });
});
