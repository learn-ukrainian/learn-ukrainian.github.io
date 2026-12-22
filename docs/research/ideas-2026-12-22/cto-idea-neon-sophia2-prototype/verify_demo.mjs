#!/usr/bin/env node
/**
 * Automated browser verification for the combined «Стіни Софії» prototype.
 * Checks desktop (1440x900) and phone (390x844), light & dark themes,
 * online live portal queries, curated voice fetch, century/language explorer,
 * and offline / portal-unavailable fallback behavior.
 *
 * Writes optional screenshots only to VERIFY_OUT_DIR (never inside the git repo).
 */
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const require = createRequire(import.meta.url);
const { chromium } = require('playwright');

const htmlPath = path.resolve(path.dirname(new URL(import.meta.url).pathname), 'index.html');
const fileUrl = pathToFileURL(htmlPath).href;
const outDir = process.env.VERIFY_OUT_DIR || '';
if (outDir) fs.mkdirSync(outDir, { recursive: true });

const results = [];
const assert = (cond, msg) => {
  if (!cond) throw new Error(`FAIL: ${msg}`);
  results.push(`PASS: ${msg}`);
};

const browserCandidates = [
  process.env.PLAYWRIGHT_CHROME_PATH,
  '/home/ops/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
].filter(Boolean);
const executablePath = browserCandidates.find((p) => fs.existsSync(p));
const browser = await chromium.launch({ headless: true, ...(executablePath ? { executablePath } : {}) });

try {
  // 1. Desktop (1440x900) live API check across all 3 tabs + dark theme + simulated outage
  const desktop = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const deskErrors = [];
  desktop.on('pageerror', (err) => deskErrors.push(err.message));

  await desktop.goto(fileUrl, { waitUntil: 'domcontentloaded' });
  await desktop.waitForSelector('#name-found:not([hidden]) .inscription-card', { timeout: 20000 });
  const heading = await desktop.textContent('#name-heading');
  assert(heading && heading.includes('Марко'), `Desktop live name search loaded Марко (${heading})`);

  const dativeText = await desktop.textContent('#name-card-mount');
  assert(dativeText.includes('Маркові') && dativeText.includes('Написи Святої Софії'), 'Desktop card shows dative bridge & prominent portal link');

  const deskOverflow = await desktop.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
  assert(!deskOverflow, 'Desktop 1440px has zero horizontal overflow');

  if (outDir) await desktop.screenshot({ path: path.join(outDir, 'desktop-name-light.png'), fullPage: false });

  // Check Tab 2: Curated Voices (integer ID 88 live fetch)
  await desktop.click('#tab-voices');
  await desktop.waitForSelector('#voice-card-mount .inscription-card', { timeout: 20000 });
  const voiceText = await desktop.textContent('#voice-card-mount');
  assert(voiceText.includes('Написи Святої Софії') && voiceText.length > 80, 'Desktop Tab 2 fetched live curated voice #88');
  if (outDir) await desktop.screenshot({ path: path.join(outDir, 'desktop-voices.png'), fullPage: false });

  // Check Tab 3: Century, Language & Genre Explorer (live search)
  await desktop.click('#tab-explore');
  await desktop.waitForSelector('#explore-list .mini-card', { timeout: 20000 });
  const exploreSummary = await desktop.textContent('#explore-summary');
  assert(exploreSummary && /Знайдено на порталі:\s*\d+/.test(exploreSummary), `Desktop Tab 3 loaded live explorer (${exploreSummary})`);
  if (outDir) await desktop.screenshot({ path: path.join(outDir, 'desktop-explore.png'), fullPage: false });

  // Check dark theme + simulated portal outage
  await desktop.click('#theme-toggle');
  await desktop.click('#tab-name');
  await desktop.click('#sim-offline');
  await desktop.waitForSelector('#name-down:not([hidden])', { timeout: 5000 });
  const downText = await desktop.textContent('#name-down');
  assert(downText.includes('зараз не відповідає'), 'Simulated portal outage displays clear unavailable message');
  const ulifRows = await desktop.locator('#ulif-table-body tr').count();
  assert(ulifRows === 11, `Offline ULIF grammar table renders all ${ulifRows} rows`);
  if (outDir) await desktop.screenshot({ path: path.join(outDir, 'desktop-offline-dark.png'), fullPage: false });
  assert(deskErrors.length === 0, `Desktop zero page errors (got ${deskErrors.length})`);
  await desktop.close();

  // 2. Phone (390x844) live + real network-abort offline verification + tap target sizes
  const phone = await browser.newPage({ viewport: { width: 390, height: 844 } });
  const phoneErrors = [];
  phone.on('pageerror', (err) => phoneErrors.push(err.message));

  await phone.goto(fileUrl, { waitUntil: 'domcontentloaded' });
  await phone.waitForSelector('#name-found:not([hidden]) .inscription-card', { timeout: 20000 });

  const phoneMetrics = await phone.evaluate(() => {
    const overflow = document.documentElement.scrollWidth > window.innerWidth;
    const interactive = [...document.querySelectorAll('button, input, a.btn-primary, a.btn-secondary, a.atlas-pill')].filter((el) => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0;
    });
    const tooSmall = interactive
      .filter((el) => el.getBoundingClientRect().height < 43.5)
      .map((el) => `${el.tagName}:${(el.textContent || '').trim().slice(0, 20)}=${Math.round(el.getBoundingClientRect().height)}px`);
    return { overflow, checkedCount: interactive.length, tooSmall };
  });
  assert(!phoneMetrics.overflow, 'Phone 390px has zero horizontal overflow');
  assert(phoneMetrics.tooSmall.length === 0, `Phone 390px tap targets >=44px (checked ${phoneMetrics.checkedCount}, small: ${phoneMetrics.tooSmall.join(', ')})`);
  if (outDir) await phone.screenshot({ path: path.join(outDir, 'phone-name-light.png'), fullPage: false });

  // Test true offline network block via Playwright route abort
  await phone.route('https://saintsophia.dh.gu.se/**', (route) => route.abort());
  await phone.fill('#name-input', 'Олена');
  await phone.click('#name-form button[type="submit"]');
  await phone.waitForSelector('#name-down:not([hidden])', { timeout: 10000 });
  const phoneDown = await phone.textContent('#name-down');
  assert(phoneDown.includes('не відповідає'), 'Phone true network abort triggers clear portal-down state');
  if (outDir) await phone.screenshot({ path: path.join(outDir, 'phone-offline.png'), fullPage: false });

  assert(phoneErrors.length === 0, `Phone zero page errors (got ${phoneErrors.length})`);
  await phone.close();

  console.log(results.join('\n'));
  console.log(`\nALL ${results.length} CHECKS PASSED.`);
} finally {
  await browser.close();
}
