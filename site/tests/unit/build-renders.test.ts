/**
 * Quality gate: verify all content pages render without errors.
 *
 * Catches:
 * - UnknownContentCollectionError (bad frontmatter)
 * - Component import failures
 * - MDX rendering errors (malformed JSX, missing props)
 * - React SSR crashes (undefined props, missing data)
 *
 * Runs `astro build` and checks:
 * 1. Exit code 0 (no fatal errors)
 * 2. No "[ERROR]" lines in output
 * 3. All expected pages generated
 *
 * When FRONTEND_BUILD_RECORD is set (the Frontend CI job, #9718), the checks run
 * against that job's single recorded build instead of rebuilding. The record is
 * verified first and any mismatch fails every test; it never falls back to a build.
 */

import { beforeAll, describe, it, expect } from 'vitest';
import { execSync } from 'child_process';
import { readdirSync, existsSync, readFileSync } from 'fs';
import { join } from 'path';
import { launchHardenedChromium } from '../../e2e/support/hardened-browser.mjs';
import { createGhPages404Server } from '../../scripts/serve-gh-pages-404.mjs';
import { verifyBuildRecord } from '../helpers/ci-build-artifact';

const STARLIGHT_DIR = join(__dirname, '..', '..');
const BUILD_RECORD = process.env.FRONTEND_BUILD_RECORD;
const RAW_ADMONITION_RE = /:::(info|tip|caution|note|danger|warning)/g;

/** Archive pages whose exercise payloads once exposed notes meant for lesson authors. */
const A1_ACTIVITY_PAGES = [
  'a1-finale',
  'around-the-city',
  'at-the-cafe',
  'checkpoint-communication',
  'checkpoint-food-shopping',
  'checkpoint-my-world',
  'checkpoint-places',
  'checkpoint-time-nature',
  'colors',
  'emergencies',
  'euphony',
  'food-and-drink',
  'health',
  'hey-friend',
  'holidays',
  'i-eat-i-drink',
  'i-want-i-can',
  'linking-ideas',
  'many-things',
  'my-city',
  'my-family',
  'my-morning',
  'my-plans',
  'my-story',
  'people-around-me',
  'please-do-this',
  'questions',
  'shopping',
  'this-and-that',
  'transport',
  'weather',
  'what-happened',
  'what-is-it-like',
  'when-and-where',
  'where-from',
  'where-is-it',
  'where-to',
].map((slug) => `a1-v1/${slug}`);

/** Preserve the prose guard on the pages from the earlier prose correction. */
const LEARNER_PROSE_PAGES = [
  'a1-v1/a1-finale',
  'a1-v1/at-the-cafe',
  'a1-v1/health',
  'a1-v1/hey-friend',
  'a1-v1/linking-ideas',
  'a1-v1/my-morning',
  'a1-v1/please-do-this',
  'a1-v1/what-is-it-like',
  'a1-v1/when-and-where',
  'a1-v1/where-from',
  'a1-v1/where-is-it',
  'b1/society-and-media',
];

const LEARNER_COPY_PAGES = [...new Set([...LEARNER_PROSE_PAGES, ...A1_ACTIVITY_PAGES])];

/** Wording that speaks to the lesson author or reports the build, never to the learner. */
const AUTHOR_PROSE_RES = [
  /\bVERIFY\b/,
  /\bthe learner('s)?\b/i,
  /\b(A1|beginner|active) production\b/i,
  /\bA1 (boundary|integration module)\b/i,
  /\brecognition[- ]only\b/i,
  /\b(behind|from|uses) the plan\b|\bplan (scene|reference)\b|\bplan-(backed|cited)\b/i,
  /\bsource[- ](index|registry)\b|Локальне джерело/i,
  /\bdecoloni[sz]ed (language|grammar) habit\b/i,
  /\bdo not (explain|describe|teach)\b[^.]*\b(Russian|(an)?other language)\b/i,
  /\b(?:production target|recognition repair|learner-safe|A1-safe)\b/i,
  /\bA1[-‑ ]фраз/i,
  /\bdecide whether (?:each|the) (?:statement|sentence) (?:fits|matches) (?:this|the) (?:A1 )?(?:lesson|module)\b/i,
  /\b(?:the active (?:A1 )?target|the planned smooth pattern)\b/i,
];

function parsePage(html: string): Document {
  // Parse with the HTML parser and drop asset loaders via DOM APIs.
  const doc = new DOMParser().parseFromString(html, 'text/html');
  doc.querySelectorAll('script, link').forEach((node) => node.remove());
  return doc;
}

/** Text a reader sees: no comments, scripts, styles or attributes. */
function visibleText(doc: Document): string {
  doc.querySelectorAll('script, style, template').forEach((node) => node.remove());
  const parts: string[] = [];
  const walker = doc.createTreeWalker(doc.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const text = walker.currentNode.nodeValue?.trim();
    if (text) parts.push(text);
  }
  return parts.join(' ').replace(/\s+/g, ' ');
}

function propStrings(value: unknown): string[] {
  if (typeof value === 'string') return [value];
  if (Array.isArray(value)) return value.flatMap(propStrings);
  if (value !== null && typeof value === 'object') return Object.values(value).flatMap(propStrings);
  return [];
}

function activityText(doc: Document): string[] {
  // Astro serializes client-only props as tagged JSON values. String leaves are
  // already decoded by the HTML and JSON parsers, including inline feedback.
  return Array.from(doc.querySelectorAll('.lu-tab-panel astro-island[props]')).flatMap((island) => {
    const props = JSON.parse(island.getAttribute('props')!);
    if (!['instruction', 'items', 'questions', 'pairs', 'groups'].some((key) => key in props)) return [];
    return propStrings(props);
  });
}

function authorPhrases(text: string): string[] {
  return AUTHOR_PROSE_RES.flatMap((re) => text.match(re)?.[0] ?? []);
}

function authorProseIn(html: string): string[] {
  const doc = parsePage(html);
  return [visibleText(doc), ...activityText(doc)].flatMap(authorPhrases);
}

function collectHtmlFiles(dir: string): string[] {
  if (!existsSync(dir)) return [];

  const files: string[] = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) {
      files.push(...collectHtmlFiles(path));
    } else if (entry.name.endsWith('.html')) {
      files.push(path);
    }
  }
  return files;
}

describe('Astro build renders all pages', () => {
  let buildOutput: string;
  let buildExitCode: number;

  if (BUILD_RECORD !== undefined) {
    beforeAll(() => {
      const build = verifyBuildRecord(BUILD_RECORD);
      buildOutput = build.log;
      buildExitCode = build.record.exitCode as number;
    }, 300000);
  }

  // Run build once for all tests.
  //
  // IMPORTANT: the third arg to `it()` is the test timeout. vitest
  // defaults to 5000ms, which is far shorter than an Astro build.
  // Without an explicit override the test hits vitest's SIGTERM before
  // `execSync` even returns, so the timeout inside execSync never gets
  // a chance to fire. Match the external timeout to keep the outer
  // bound consistent.
  //
  // Normal lesson builds stay fast for author iteration, while ATLAS_STATIC_ROUTES=1
  // generates static Word Atlas pages. Standalone ESUM routes were retired (#7059).
  it('astro build succeeds with zero errors', () => {
    if (BUILD_RECORD === undefined) {
      try {
        buildOutput = execSync('npm run build 2>&1', {
          cwd: STARLIGHT_DIR,
          env: { ...process.env, ATLAS_MANIFEST_ALLOW_STALE_POINTER: '1' },
          timeout: 360000,
          encoding: 'utf-8',
          maxBuffer: 50 * 1024 * 1024, // 50MB: full build output for 31k pages exceeds default 1MB
        });
        buildExitCode = 0;
      } catch (e: any) {
        buildOutput = e.stdout || e.message;
        buildExitCode = e.status || 1;
      }
    }

    // Must exit 0
    expect(buildExitCode).toBe(0);

    // No [ERROR] lines
    const errorLines = buildOutput
      .split('\n')
      .filter(line => line.includes('[ERROR]'));
    expect(errorLines).toEqual([]);
  }, 420000);

  it('generates expected page count', () => {
    const distDir = join(STARLIGHT_DIR, 'dist');
    if (!existsSync(distDir)) return; // skip if build didn't run

    // Count HTML files recursively
    function countHtml(dir: string): number {
      let count = 0;
      for (const entry of readdirSync(dir, { withFileTypes: true })) {
        if (entry.isDirectory()) {
          count += countHtml(join(dir, entry.name));
        } else if (entry.name.endsWith('.html')) {
          count++;
        }
      }
      return count;
    }

    const pageCount = countHtml(distDir);
    // Should have at least homepage + 404 + a1 module + level indexes
    expect(pageCount).toBeGreaterThanOrEqual(10);
  });

  it('no pages have rendering errors in output', () => {
    if (!buildOutput) return;

    // Check for common error patterns
    const errorPatterns = [
      /Caught error rendering/,
      /Cannot read properties of undefined/,
      /UnknownContentCollectionError/,
      /is not a function/,
      /Module not found/,
    ];

    for (const pattern of errorPatterns) {
      const matches = buildOutput.match(pattern);
      expect(matches, `Build output contains: ${pattern}`).toBeNull();
    }
  });

  it('renders Starlight tabs for lesson pages instead of raw tab markers', () => {
    // /a1/<module>/ is an arc module page (no tabs); only lessons are tabbed.
    // Prefer the first fresh lesson page (dist/a1/<module>/<n>/index.html);
    // until fresh lessons are built, the tabbed a1-v1 `weather` lesson is the
    // fixed fallback. Never skip: a build with no tabbed page is a failure.
    const a1Dir = join(STARLIGHT_DIR, 'dist', 'a1');
    const freshLesson = collectHtmlFiles(a1Dir)
      .filter((file) => /[\\/]a1[\\/][^\\/]+[\\/]\d+[\\/]index\.html$/.test(file))
      .sort()[0];
    const lessonPage = freshLesson ?? join(STARLIGHT_DIR, 'dist', 'a1-v1', 'weather', 'index.html');

    expect(existsSync(lessonPage), `no tabbed lesson page found: ${lessonPage}`).toBe(true);
    const html = readFileSync(lessonPage, 'utf-8');

    expect(html).not.toContain('starlight-tab-item');
    expect(html).toContain('role="tablist"');
    expect((html.match(/class="lu-tab-panel"/g) || []).length).toBeGreaterThan(0);
  });

  it('renders /a1/weather/ as an arc module page without raw tab markers', () => {
    const weatherPage = join(STARLIGHT_DIR, 'dist', 'a1', 'weather', 'index.html');
    expect(existsSync(weatherPage), `missing ${weatherPage}`).toBe(true);
    const html = readFileSync(weatherPage, 'utf-8');

    expect(html).toContain('data-arc-module="weather"');
    expect(html).not.toContain('starlight-tab-item');
    expect(html).not.toContain('role="tablist"');
    expect(html).not.toContain('lu-tab-panel');
  });

  it('renders directive admonitions instead of raw directive markers', () => {
    const htmlFiles = [
      ...collectHtmlFiles(join(STARLIGHT_DIR, 'dist', 'a1')),
      ...collectHtmlFiles(join(STARLIGHT_DIR, 'dist', 'a1-v1')),
    ];
    if (htmlFiles.length === 0) return;

    const rawMatches: string[] = [];
    let renderedAdmonitionCount = 0;

    for (const file of htmlFiles) {
      const html = readFileSync(file, 'utf-8');
      const matches = html.match(RAW_ADMONITION_RE);
      if (matches) rawMatches.push(...matches.map((match) => `${file}: ${match}`));
      if (html.includes('class="admonition admonition-')) renderedAdmonitionCount += 1;
    }

    expect(rawMatches).toEqual([]);
    expect(renderedAdmonitionCount).toBeGreaterThan(0);
  });

  // Defect class: notes for lesson authors, or a VERIFY marker, published as lesson text.
  it.each(LEARNER_COPY_PAGES)('shows learners no author-only prose on /%s/', (page) => {
    const file = join(STARLIGHT_DIR, 'dist', page, 'index.html');
    expect(existsSync(file), `missing ${file}`).toBe(true);
    const html = readFileSync(file, 'utf-8');

    // The lesson and Resources panels must be in the text that is checked.
    expect((html.match(/class="lu-tab-panel"/g) || []).length).toBeGreaterThan(1);
    const doc = parsePage(html);
    const prose = visibleText(doc);
    expect(prose.length).toBeGreaterThan(2000);
    if (LEARNER_PROSE_PAGES.includes(page)) expect(authorPhrases(prose)).toEqual([]);
    if (A1_ACTIVITY_PAGES.includes(page)) {
      const exercises = activityText(doc);
      expect(exercises.length, `missing activity payloads on /${page}/`).toBeGreaterThan(0);
      expect(exercises.flatMap(authorPhrases)).toEqual([]);
    }
  });

  // Held-out wording: none of these sentences was ever on a page.
  it.each([
    ['an instruction about the learner', '<p>Here the learner should repeat the line twice.</p>'],
    ['framing through Russian', '<p>Do not teach this ending by way of Russian cases.</p>'],
    ['a planning note', '<aside><p>Recognition-only</p><p>Read it once.</p></aside>'],
    ['a source-process note', '<li>Source index pass for two textbooks.</li>'],
    ['an exposed VERIFY marker', '<p>The stress is on the first syllable. VERIFY</p>'],
  ])('detects %s in rendered text', (_kind, html) => {
    expect(authorProseIn(html)).not.toEqual([]);
  });

  it.each([
    ['a hidden VERIFY comment', '<p>Я знаю, де кафе.</p><!-- VERIFY: source="textbook" -->'],
    ['a learner speaking in a dialogue', '<td>Learner: I am from Canada. I am learning Ukrainian.</td>'],
    ['advice addressed to the learner', '<p>You do not need to explain every ending. Make a plan for tomorrow.</p>'],
    ['a spelling note', '<p>Avoid the Russian-imperial spelling <b>Kiev</b>.</p>'],
  ])('accepts %s', (_kind, html) => {
    expect(authorProseIn(html)).toEqual([]);
  });

  // Defect class: staff wording hidden in the serialized strings a learner sees during an exercise.
  it.each([
    ['Decide whether the sentence fits the lesson.', true],
    ['This spelling is a production target.', true],
    ['Use the planned smooth pattern here.', true],
    ['Ти відповідаєш ні короткою A1-фразою.', true],
    ['Відповідай короткою фразою.', false],
    ['Choose the correct Ukrainian form of the verb.', false],
    ['Mark the sentence false if the verb does not agree with the subject.', false],
    ['Use the genitive after до, as in до бібліотеки.', false],
  ])('checks nested client-only exercise feedback %s', (feedback, staffOnly) => {
    const props = {
      items: [1, [[0, { explanation: [0, feedback] }]]],
    };
    const attribute = JSON.stringify(props).replaceAll('"', '&quot;');
    const html = `<div class="lu-tab-panel"><astro-island client="only" props="${attribute}"></astro-island></div>`;
    expect(authorProseIn(html).length > 0).toBe(staffOnly);
  });

  // Defect class: rewritten true/false wording reverses the intended answer or
  // the new feedback is inaccessible at the width where the learner answers.
  it('keeps archive exercise feedback and scoring usable on phone and desktop', async () => {
    const app = createGhPages404Server({ root: join(STARLIGHT_DIR, 'dist'), host: '127.0.0.1', port: 0 });
    await app.listen();
    try {
      const address = app.server.address();
      if (!address || typeof address === 'string') throw new Error('Missing local preview port');
      const browser = await launchHardenedChromium();
      try {
        for (const viewport of [{ width: 390, height: 844 }, { width: 1280, height: 800 }]) {
          const page = await browser.newPage({ viewport, locale: 'en-US' });
          try {
            const response = await page.goto(`http://127.0.0.1:${address.port}/a1-v1/checkpoint-food-shopping/`);
            expect(response?.ok()).toBe(true);
            await page.getByText('English translation:', { exact: true }).first().waitFor({ state: 'visible' });
            await page.getByRole('tab', { name: /Activities|Зошит/ }).click();
            const row = page.locator('[data-activity="tf-row"]').filter({
              hasText: 'Скільки коштують помідори? asks how many tomatoes there are.',
            });
            await row.getByRole('button', { name: /^(False|Неправда)$/ }).click();
            const feedback = row.locator('[data-activity="tf-row-feedback"]');
            await feedback.waitFor({ state: 'visible' });
            expect(await feedback.getAttribute('data-correct')).toBe('true');
            expect(await feedback.textContent()).toContain('This question asks what the tomatoes cost.');
            const bounds = await feedback.boundingBox();
            expect(bounds?.width).toBeGreaterThan(0);
            expect(bounds!.x).toBeGreaterThanOrEqual(0);
            expect(bounds!.x + bounds!.width).toBeLessThanOrEqual(viewport.width);
          } finally {
            await page.close();
          }
        }
      } finally {
        await browser.close();
      }
    } finally {
      await app.close();
    }
  }, 60_000);

  // Defect class: retired folk or reading URLs lead to a missing or wrong
  // destination, or retired track links leak onto home (#13928, #14078).
  it('redirects every retired folk and reading URL to its notice and keeps old links off home', () => {
    const legacy = JSON.parse(
      readFileSync(join(STARLIGHT_DIR, 'src', 'data', 'folk-legacy-redirects.json'), 'utf-8'),
    ) as { folk: string[]; readings: string[] };

    const homeHtml = readFileSync(join(STARLIGHT_DIR, 'dist', 'index.html'), 'utf-8');
    expect(homeHtml).not.toContain('href="/folk/"');
    expect(homeHtml).not.toContain('href="/readings/"');

    const folkNotice = parsePage(
      readFileSync(join(STARLIGHT_DIR, 'dist', 'folk-stories', 'index.html'), 'utf-8'),
    );
    expect(folkNotice.querySelector('meta[http-equiv="refresh"]')).toBeNull();
    expect(visibleText(folkNotice)).toContain('stories about Ukrainian traditions');
    expect(folkNotice.querySelector('main a[href="/readings/"]')).not.toBeNull();

    const readingsIndex = join(STARLIGHT_DIR, 'dist', 'readings', 'index.html');
    expect(existsSync(readingsIndex), `missing ${readingsIndex}`).toBe(true);
    const readingsHtml = readFileSync(readingsIndex, 'utf-8');
    expect(readingsHtml).not.toContain('data-reading');

    for (const slug of ['', ...legacy.folk]) {
      const target = join(STARLIGHT_DIR, 'dist', 'folk', slug, 'index.html');
      expect(existsSync(target), `missing folk redirect stub: ${target}`).toBe(true);
      const html = readFileSync(target, 'utf-8');
      expect(html).toContain('http-equiv="refresh"');
      expect(html).toMatch(/url=\/folk-stories\/["']/);
    }

    for (const slug of legacy.readings) {
      const target = join(STARLIGHT_DIR, 'dist', 'readings', slug, 'index.html');
      expect(existsSync(target), `missing reading redirect stub: ${target}`).toBe(true);
      const html = readFileSync(target, 'utf-8');
      expect(html).toContain('http-equiv="refresh"');
      expect(html).toMatch(/url=\/readings\/["']/);
    }
  });

  // Defect class: home_page_missing_google_site_verification_meta (#14131 AC-02).
  it('emits the Google Search Console verification meta tag in the built home page head', () => {
    const homeHtml = readFileSync(join(STARLIGHT_DIR, 'dist', 'index.html'), 'utf-8');
    const doc = new DOMParser().parseFromString(homeHtml, 'text/html');
    const metas = [...doc.head.querySelectorAll('meta[name="google-site-verification"]')];
    expect(metas.map((meta) => meta.getAttribute('content'))).toContain(
      '6k4x4JikPHSL3eiMTEwmg3ZB6lOTKvwTYMdACIenZpU',
    );
  });

  // Defect class: client_only_page_drops_propagated_css_module (PR #14164 F1, Astro 7.5.1).
  it('links stylesheets on /practice/ defining every emitted CSS-module class its island chunks import', () => {
    const distDir = join(STARLIGHT_DIR, 'dist');
    const practiceHtml = readFileSync(join(distDir, 'practice', 'index.html'), 'utf-8');
    const doc = new DOMParser().parseFromString(practiceHtml, 'text/html');
    const linkedHrefs = [...doc.querySelectorAll('link[rel="stylesheet"][href]')]
      .map((link) => link.getAttribute('href')!)
      .filter((href) => href.startsWith('/'));
    const linkedCss = linkedHrefs
      .map((href) => readFileSync(join(distDir, href.slice(1)), 'utf-8'))
      .join('\n');
    const astroDir = join(distDir, '_astro');
    const emittedCss = readdirSync(astroDir)
      .filter((name) => name.endsWith('.css'))
      .map((name) => readFileSync(join(astroDir, name), 'utf-8'))
      .join('\n');

    const queue = [...doc.querySelectorAll('astro-island[component-url]')]
      .map((island) => island.getAttribute('component-url')!)
      .filter((url) => url.startsWith('/'));
    expect(queue.length, 'expected at least one client island on /practice/').toBeGreaterThan(0);

    const seen = new Set<string>();
    const cssModuleChunks: string[] = [];
    const missing: string[] = [];
    while (queue.length > 0) {
      const url = queue.shift()!;
      if (seen.has(url)) continue;
      seen.add(url);
      const chunkPath = join(distDir, url.slice(1));
      if (!existsSync(chunkPath)) continue;
      const code = readFileSync(chunkPath, 'utf-8');
      for (const match of code.matchAll(/(?:from|import)\s*["'](\.\/[^"']+\.js)["']/g)) {
        queue.push(`/_astro/${match[1].slice(2)}`);
      }
      if (/\.module\./.test(url)) {
        cssModuleChunks.push(url);
        const classes = [...new Set([...code.matchAll(/_[a-zA-Z0-9-]+_[a-z0-9]{5}_\d+/g)].map((m) => m[0]))];
        for (const cls of classes) {
          const selectorRe = new RegExp(`\\.${cls}(?![a-zA-Z0-9_-])`);
          if (selectorRe.test(emittedCss) && !selectorRe.test(linkedCss)) {
            missing.push(`${url}: ${cls}`);
          }
        }
      }
    }

    expect(cssModuleChunks.length, 'expected /practice/ island graph to reach Activities.module CSS').toBeGreaterThan(0);
    expect(missing).toEqual([]);
  });
});
