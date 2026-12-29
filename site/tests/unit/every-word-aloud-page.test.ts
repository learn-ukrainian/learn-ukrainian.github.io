// @vitest-environment node
import { execFileSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import type { Page } from '@playwright/test';
import { Window } from 'happy-dom';
import { afterAll, beforeAll, expect, test } from 'vitest';
import { launchHardenedChromium } from '../../e2e/support/hardened-browser.mjs';
import { createGhPages404Server } from '../../scripts/serve-gh-pages-404.mjs';

const site = resolve(__dirname, '../..');

/** A lesson of our own, so the published ones stay as they are. It is built once with the switch and once without. */
const LESSON = `
import { letterGuides } from '../components/letterGuides';
const words = ['сік', 'сир', 'суп', 'кіт', 'дім', 'Це сік?', 'Приві́т! Як спра́ви?', 'Мене́ зва́ти …'];
const sound = (text) => ({ text, url: '/audio/word-' + words.indexOf(text) + '.mp3' });
const image = { src: 'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 4 3"/>', alt: 'a glass' };
const options = [{ text: 'сік', correct: true }, { text: 'сир', correct: false }, { text: 'борщ', correct: false }];
export const lesson = {
  number: 3, title: 'Сік', description: 'A lesson for a test', sounds: Object.fromEntries(words.map((text) => [text, sound(text)])),
  cover: { scene: { svg: '', width: 4, height: 3, alt: 'nothing' }, lead: 'Кіт', text: ['A cat is **кіт**.'] },
  parts: [{ id: 'food', title: 'Суп', blocks: [
    { p: 'One line with **сік**, **сир**, **суп**, **кіт** and **дім** is still a line, and **Це сік.** is no question. In italics *кіт*.' },
    { heading: 'Сир' },
    { letters: ['С', 'К'] },
    { pictures: [{ ...image, caption: 'This is **сир**.' }] },
    { conversation: { text: 'Приві́т! Як спра́ви? Це сік?', url: '/audio/whole.mp3' }, table: [['Olena', '**Приві́т! Як спра́ви?**', 'Hi! How are you?'], ['Nina', '**Це сік?**', 'Is this juice?']] },
    { exercise: { kind: 'quiz', name: 'Дім', instruction: 'Look at the word суп first.', questions: [
      { question: 'Which one is it, or is it суп?', options, optionWhy: ['Yes, сік.', 'No, сир is cheese.', 'No.'] },
    ] } },
    { exercise: { kind: 'true-false', name: 'Кіт', instruction: 'True or false?', items: [
      { statement: 'Це сік?', isTrue: true, explanation: 'It is сік.', image, sound: sound('сік') },
    ] } },
    { exercise: { kind: 'true-false', name: 'Дім', instruction: 'True or false?', items: ['Це сік?', 'Це дім.'].map((statement, at) => (
      { statement, isTrue: !at, image, sound: sound('сік') }
    )) } },
    { exercise: { kind: 'quiz', name: 'Кіт', questions: [{ question: 'How does she finish **Мене́ зва́ти …**?', options }] } },
    { guide: { letters: letterGuides('К').map((guide) => ({ ...guide, joinText: 'In кіт, the letters join.' })), words: ['кіт'] } },
  ] }],
  credits: { title: 'Сік', text: ['сік'] },
};
`;

let root: string;
let app: ReturnType<typeof createGhPages404Server>;
let browser: Awaited<ReturnType<typeof launchHardenedChromium>>;
let address: string;

beforeAll(async () => {
  // Inside the site: Astro misreads the address of a linked file that shares no folder with the root. .astro is never committed.
  mkdirSync(join(site, '.astro'), { recursive: true });
  root = mkdtempSync(join(site, '.astro/every-word-aloud-'));
  mkdirSync(join(root, 'src/pages'), { recursive: true });
  for (const name of ['node_modules', 'page-versions']) symlinkSync(join(site, name), join(root, name), 'dir');
  for (const name of readdirSync(join(site, 'src'))) if (name !== 'pages') symlinkSync(join(site, 'src', name), join(root, 'src', name));
  writeFileSync(join(root, 'astro.config.mjs'), "import react from '@astrojs/react';\nexport default { integrations: [react()], cacheDir: './cache' };\n");
  writeFileSync(join(root, 'src/pages/_lesson.ts'), LESSON);
  for (const [name, change] of [['on', ', everyWordAloud: true'], ['off', '']]) writeFileSync(join(root, `src/pages/${name}.astro`), `---
import LessonPage from '../trail-post/lesson/LessonPage.astro';
import { lesson } from './_lesson';
---
<LessonPage lesson={{ ...lesson${change} }} path="/a1/lesson-03/" />
`);
  execFileSync(join(site, 'node_modules/.bin/astro'), ['build'], { cwd: root, stdio: 'pipe' });
  writeFileSync(join(root, 'dist/404.html'), 'Not found');
  app = createGhPages404Server({ root: join(root, 'dist'), host: '127.0.0.1', port: 0 });
  await app.listen();
  const local = app.server.address();
  if (!local || typeof local === 'string') throw new Error('Missing local preview port');
  address = `http://127.0.0.1:${local.port}`;
  browser = await launchHardenedChromium();
}, 90_000);

afterAll(async () => {
  await browser?.close();
  await app?.close();
  if (root) rmSync(root, { recursive: true });
});

async function open(path: string): Promise<Page> {
  const page = await browser.newPage({ viewport: { width: 360, height: 800 }, reducedMotion: 'reduce' });
  await page.addInitScript(() => {
    const heard: string[] = ((window as any).heard = []);
    HTMLMediaElement.prototype.play = function () { heard.push(new URL(this.src).pathname); return Promise.resolve(); };
  });
  await page.goto(address + path);
  for (const island of await page.locator('main astro-island').all()) await island.scrollIntoViewIfNeeded();
  await page.waitForFunction(() => !document.querySelector('main astro-island[ssr]'));
  return page;
}
/** What has played, once something has. */
const heard = async (page: Page): Promise<string[]> => (await page.waitForFunction(() => (window as any).heard.length && (window as any).heard)).jsonValue();
const words = (page: Page, where: string) => page.locator(`${where} button[data-say]`).evaluateAll((all) => all.map((item) => item.textContent || item.getAttribute('aria-label')));

test('defect class: a page without the switch changes', async () => {
  const parser = new Window();
  try {
    const doc = new parser.DOMParser().parseFromString(
      readFileSync(join(root, 'dist/off/index.html'), 'utf8'),
      'text/html',
    );
    for (const style of doc.querySelectorAll('style')) style.remove();
    const html = doc.documentElement.outerHTML;
    expect(html).toContain('data-exercise="2"');
    expect(html.match(/data-(?:inline|waiting|every-word-aloud|aloud-)|&quot;aloud&quot;/)).toBeNull();
  } finally {
    await parser.happyDOM.abort();
  }
});

test('defect class: a place stays silent, or a title, a letter or a statement gets the button of another text', async () => {
  const page = await open('/on/');
  try {
    expect(await words(page, '.cover')).toEqual(['Кіт', 'кіт']);
    expect(await words(page, 'section > p')).toEqual(['сік', 'сир', 'суп', 'кіт', 'дім', 'кіт']);
    expect(await words(page, 'figcaption')).toEqual(['сир']);
    expect(await words(page, 'astro-island[component-url*="HandwritingGuide"] p')).toEqual(['кіт']);
    expect(await words(page, 'table')).toEqual(['Приві́т! Як спра́ви?', 'Це сік?']);
    for (const silent of ['h1', 'h2', 'h3', '.letters', '.credits', '.trail']) expect(await words(page, silent), silent).toEqual([]);
    const button = page.locator('section > p button[data-say]').first();
    await button.focus();
    await page.keyboard.press('Enter');
    expect(await heard(page)).toEqual(['/audio/word-0.mp3']);
  } finally {
    await page.close();
  }
}, 30_000);

test('defect class: a choice is heard before the answer, moves when its button comes, or is chosen by listening', async () => {
  const page = await open('/on/');
  try {
    const quiz = page.locator('[data-exercise="1"]');
    const choices = quiz.locator('[data-activity="quiz-options"]');
    expect(await words(page, '[data-exercise="1"]')).toEqual(['суп', 'суп']);
    const places = () => choices.locator('button:not([data-say])').evaluateAll((all) => all.map((item) => {
      const { x, y, width, height } = item.getBoundingClientRect();
      const top = item.closest('[data-activity="quiz-options"]')!.getBoundingClientRect().y;
      return [item.textContent, x, y - top, width, height];
    }));
    const before = await places();
    await choices.getByRole('button', { name: 'сир', exact: true }).click();
    await choices.getByRole('button', { name: 'Play сік' }).click();
    expect(await places()).toEqual(before);
    expect(await heard(page)).toEqual(['/audio/word-0.mp3']);
    expect((await words(page, '[data-activity="quiz-options"]')).sort()).toEqual(['Play сир', 'Play сік'].sort());
    expect(await page.locator('button button').count()).toBe(0);
    await quiz.getByText(/Incorrect/).waitFor();
  } finally {
    await page.close();
  }
}, 30_000);

test('defect class: the page keeps back a recording that a text needs, or a statement tells by its button that it is true', async () => {
  const page = await open('/on/');
  try {
    expect(await words(page, '[data-exercise="2"]')).toEqual(['Це сік?']);
    expect(await words(page, '[data-exercise="3"]')).toEqual([]);
    await page.locator('[data-exercise="3"]').getByRole('button', { name: 'False', exact: true }).first().click();
    await page.locator('[data-exercise="3"]').getByRole('button', { name: 'Це сік?' }).waitFor();
    expect(await words(page, '[data-exercise="4"]')).toEqual(['Мене́ зва́ти …']);
  } finally {
    await page.close();
  }
}, 30_000);

test('defect class: the button of a whole conversation starts it again instead of stopping it, or plays on beside a line', async () => {
  const page = await open('/on/');
  try {
    const whole = page.getByRole('button', { name: 'Play the conversation' });
    const pressed = () => whole.getAttribute('aria-pressed');
    await whole.click();
    expect([await pressed(), await heard(page)]).toEqual(['true', ['/audio/whole.mp3']]);
    await whole.click();
    expect([await pressed(), await heard(page)]).toEqual(['false', ['/audio/whole.mp3']]);
    await whole.click();
    await page.locator('table button[data-say]').first().click();
    expect([await pressed(), (await heard(page)).at(-1)]).toEqual(['false', '/audio/word-6.mp3']);
  } finally {
    await page.close();
  }
}, 30_000);

test('defect class: at 360 px something runs over the edge, a word pushes the lines apart, or a guide makes its button large', async () => {
  const page = await open('/on/');
  try {
    await page.locator('[data-exercise="2"]').getByRole('button', { name: 'True', exact: true }).click();
    await page.locator('[data-exercise="2"] .aloud button').waitFor();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(360);
    const { height, line } = await page.locator('section > p').first().evaluate((item) => {
      const range = document.createRange();
      range.selectNodeContents(item);
      const lines = new Set([...item.childNodes].filter((node) => node.nodeType === Node.TEXT_NODE).flatMap((node) => {
        range.selectNodeContents(node);
        return [...range.getClientRects()].map(({ bottom }) => Math.round(bottom));
      }));
      const [first, second] = [...lines].sort((a, b) => a - b);
      return { height: second - first, line: parseFloat(getComputedStyle(item).lineHeight) };
    });
    expect(height).toBeLessThan(line * 1.2);
    const tall = (where: string) => page.locator(`${where} button[data-say]`).first().evaluate((item) => item.getBoundingClientRect().height);
    expect(await tall('[data-activity="handwriting-guide"]')).toBe(await tall('section > p'));
  } finally {
    await page.close();
  }
}, 30_000);
