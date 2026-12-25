// The two entrances with 410 lives and 140 history stories, built outside the site.
import { readdirSync, readFileSync, rmSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { gzipSync } from 'node:zlib';
import { AxeBuilder } from '@axe-core/playwright';
import type { Page } from '@playwright/test';
import { expect, test } from './support/hardened-browser.mjs';
import { buildEntrances } from '../src/trail-post/entrance/build-fixture.mjs';

test.describe.configure({ mode: 'default' });

let root: string;
const files = new Map<string, string>();
test.beforeAll(async () => {
  test.setTimeout(120_000);
  root = await buildEntrances();
  const dist = join(root, 'dist');
  for (const file of readdirSync(dist, { recursive: true, encoding: 'utf8' }))
    if (/\.(?:html|css|js|webp|svg|woff2?)$/.test(file))
      files.set('/' + file.replace(/index\.html$/, ''), join(dist, file));
});
test.afterAll(() => {
  if (root) rmSync(root, { recursive: true });
});

/** Serve the test build. Name the drawings a page asks for and add up what the host sends, fonts aside. */
async function serve(page: Page, baseURL: string | undefined) {
  const seen = { bytes: 0, drawings: [] as string[] };
  await page.route(
    (url) => url.origin === baseURL && files.has(url.pathname),
    (route) => {
      const path = files.get(new URL(route.request().url()).pathname)!;
      // The host sends pages, styles and drawings compressed.
      if (path.endsWith('.webp')) seen.bytes += statSync(path).size;
      else if (!/\.woff2?$/.test(path)) seen.bytes += gzipSync(readFileSync(path)).length;
      return route.fulfill({ path });
    },
  );
  page.on('request', (request) => {
    const drawing = new URL(request.url()).pathname.match(
      /((?:ERA|songbook|register)[^/]*)\.svg$/,
    )?.[1];
    if (drawing) seen.drawings.push(drawing);
  });
  return seen;
}

const pages = [
  { path: '/bio/', stories: 410 },
  { path: '/hist/', stories: 140 },
];

const lessons = () =>
  readdirSync(join(root, 'src/data/history/lessons')).map((slug) => ({
    href: '/hist/' + slug + '/',
    when: '',
    ...(JSON.parse(
      readFileSync(join(root, 'src/data/history/lessons', slug, 'lesson.json'), 'utf8'),
    ) as { year: number; until?: number; when?: string }),
  }));

/** The drawings that do not belong to the theme. Vite puts a hash behind the name. */
const wrongTheme = (drawings: string[], theme: 'light' | 'dark') =>
  drawings.filter((name) => /-night/.test(name) !== (theme === 'dark'));

for (const width of [390, 1440])
  for (const theme of ['light', 'dark'] as const)
    test(`hundreds of stories stay readable and light at ${width}px ${theme} (defect class: entrance_overflow_heavy_first_view_or_flat_list)`, async ({
      page,
      baseURL,
    }) => {
      const seen = await serve(page, baseURL);
      await page.setViewportSize({ width, height: 900 });
      for (const { path, stories } of pages) {
        seen.bytes = 0;
        seen.drawings.length = 0;
        await page.goto(path + '?theme=' + theme, { waitUntil: 'networkidle' });
        expect.soft(seen.bytes, path).toBeLessThan(60 * 1024);
        expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
        await expect(page.locator('section.era')).toHaveCount(12);
        await expect(page.locator('.finder li')).toHaveCount(stories);
        for (const era of await page.locator('section.era').all())
          expect(await era.locator('.story:visible').count()).toBeLessThanOrEqual(6);
        await expect(page.locator('.era .scene img:visible')).toHaveCount(12);
        expect(seen.drawings, path).not.toEqual([]);
        expect(wrongTheme(seen.drawings, theme), path).toEqual([]);
        const { violations } = await new AxeBuilder({ page }).analyze();
        expect(
          violations.filter(({ impact }) => impact === 'serious' || impact === 'critical'),
        ).toEqual([]);
      }
    });

test('the drawings follow the chosen theme and not the system (defect class: both_drawings_or_wrong_drawing_loaded)', async ({
  page,
  baseURL,
}) => {
  const seen = await serve(page, baseURL);
  await page.emulateMedia({ colorScheme: 'dark' });
  await page.goto('/bio/?theme=light', { waitUntil: 'networkidle' });
  expect(seen.drawings).not.toEqual([]);
  expect(wrongTheme(seen.drawings, 'light')).toEqual([]);
  const cover = page.locator('.cover img');
  const shown = () => cover.evaluate((img: HTMLImageElement) => img.currentSrc);
  expect(await shown()).not.toContain('-night');
  await page.locator('#theme').click();
  await expect.poll(shown).toContain('-night');
});

test('a reader finds a story by name, place and year (defect class: story_not_found)', async ({
  page,
  baseURL,
}) => {
  await serve(page, baseURL);
  await page.goto('/bio/');
  const field = page.getByRole('searchbox');
  const rows = page.locator('.finder li:visible');
  await field.fill('скоровода');
  await expect(page.getByRole('status')).toHaveText('Нічого не знайдено.');
  await expect(rows).toHaveCount(0);
  await field.fill('сковорода');
  await expect(rows).toHaveCount(1);
  await expect(rows).toContainText('Григорій Сковорода');
  await field.fill('Гетьманщина Сковорода');
  await expect(rows).toHaveCount(1);
  await field.fill('Галич');
  const inTown = await rows.count();
  expect(inTown).toBeGreaterThan(1);
  await expect(page.getByRole('status')).toHaveText('Знайдено: ' + inTown);
  // The test people get other towns when a life is added, so the year comes from one of them.
  const year = Number(await rows.first().getAttribute('data-from'));
  await field.fill('Галич ' + year);
  expect(await rows.count()).toBeGreaterThan(0);
  expect(await rows.count()).toBeLessThan(inTown);
  for (const row of await rows.all()) {
    expect(Number(await row.getAttribute('data-from'))).toBeLessThanOrEqual(year);
    expect(Number(await row.getAttribute('data-to'))).toBeGreaterThanOrEqual(year);
  }
  const place = page.locator('.places button').first();
  await place.click();
  await expect(field).toHaveValue((await place.textContent())!);
  expect(await rows.count()).toBeGreaterThan(1);
});

test('a reader finds a lesson by each year its date names (defect class: year_of_a_lesson_not_found)', async ({
  page,
  baseURL,
}) => {
  await serve(page, baseURL);
  await page.goto('/hist/');
  const all = lessons();
  const ancient = all.find(({ when }) => /^близько/.test(when))!;
  const span = all.find(({ when }) => /^\d+–\d+$/.test(when))!;
  const centuries = all.find(({ when }) => /^[IVX]+ століття$/.test(when))!;
  const bare = all.find(({ when }) => !when)!; // Its period also names 2019.
  for (const [query, { href }] of [
    [String(-ancient.year), ancient],
    [String(ancient.year), ancient],
    [-ancient.year + ' року до н. е.', ancient],
    [-ancient.year + ' р. до н.е.', ancient],
    [-ancient.year + ' до нашої ери', ancient],
    [String(span.year), span],
    [String(span.until), span],
    [span.when, span],
    [span.when.replace('–', '-'), span],
    [span.until + ' рік', span],
    [String(centuries.year), centuries],
    [String(centuries.year + 50), centuries],
    [String(Math.abs(bare.year)), bare],
    ['Нове Місто ' + span.year, span],
    ['Старого ' + span.year, span],
  ] as const) {
    await page.getByRole('searchbox').fill(query);
    await expect(page.locator(`.finder li:visible a[href="${href}"]`), query).toHaveCount(1);
  }
  for (const [query, { href }] of [
    ['-' + span.until, span],
    [String(-ancient.year).slice(1) + ' до н. е.', ancient],
    [String(span.year).slice(-2), span],
    [span.year + ' до н. е.', span],
    ['2019', bare],
  ] as const) {
    await page.getByRole('searchbox').fill(query);
    await expect(page.locator(`.finder li:visible a[href="${href}"]`), query).toHaveCount(0);
  }
});

test('every era leads to its page and names stories of the other section (defect class: era_without_its_links)', async ({
  page,
  baseURL,
}) => {
  await serve(page, baseURL);
  const read = async (path: string) => {
    await page.goto(path);
    return page.locator('section.era').evaluateAll((all) =>
      all.map((era) => {
        const links = (selector: string) =>
          [...document.querySelectorAll(selector)].map((a) => a.getAttribute('href')!);
        const at = '#' + era.id;
        return {
          id: era.id,
          name: links(at + ' h2 a'),
          all: links(`.finder [data-era="${era.id}"] a`),
          shown: links(at + ' .story a'),
          beside: links(at + ' .beside a'),
        };
      }),
    );
  };
  const [lives, events] = [await read('/bio/'), await read('/hist/')];
  expect(lives).toHaveLength(12);
  lives.forEach((life, i) => {
    const address = '/hist/era/' + life.id + '/';
    for (const [here, there] of [
      [life, events[i]],
      [events[i], life],
    ]) {
      const first = here.beside.slice(0, 3);
      expect(here.name).toEqual([address]);
      expect(here.shown, address).toHaveLength(Math.min(here.all.length, 6));
      expect(new Set(here.shown).size, address).toBe(here.shown.length);
      expect(here.all).toEqual(expect.arrayContaining(here.shown));
      expect(first, address).toHaveLength(Math.min(there.all.length, 3));
      expect(new Set(first).size, address).toBe(first.length);
      expect(there.all).toEqual(expect.arrayContaining(first));
      expect(here.beside.slice(3)).toEqual(there.all.length > 3 ? [address] : []);
    }
  });
});

test('the largest era shows all its people and events, stage by stage (defect class: story_lost_on_era_page)', async ({
  page,
  baseURL,
}) => {
  await serve(page, baseURL);
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto('/bio/');
  const era = page.locator('#resistance');
  const promised = Number((await era.locator('.all').textContent())!.match(/\d+/)![0]);
  await era.locator('.all').click();
  await expect(page).toHaveURL(/\/hist\/era\/resistance\/$/);
  await expect(page.locator('.people .story')).toHaveCount(promised);
  const stages = (
    JSON.parse(readFileSync(join(root, 'src/data/history/eras.json'), 'utf8')) as {
      id: string;
      stages: { id: string; from: number }[];
    }[]
  ).flatMap(({ id: era, stages }) => stages.map((stage) => ({ ...stage, era })));
  for (const { id } of stages.filter(({ era }) => era === 'resistance')) {
    const links = await page
      .locator(`#${id} .events .story a`)
      .evaluateAll((all) => all.map((a) => a.getAttribute('href')));
    const events = lessons().filter(
      ({ year }) => stages.findLast(({ from }) => from <= year)!.id === id,
    );
    expect(events.length, id).toBeGreaterThan(0);
    expect(links.sort(), id).toEqual(events.map(({ href }) => href).sort());
  }
  const stage = page.locator('section.stage.both').first();
  const [events, people] = await Promise.all(
    ['.events', '.people'].map((side) => stage.locator(side).boundingBox()),
  );
  expect(people!.x).toBeGreaterThan(events!.x + events!.width - 1);
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
  await page.locator('.onward a[rel=next]').click();
  await expect(page).toHaveURL(/\/hist\/era\/independence\/$/);
});

test.describe('without JavaScript', () => {
  test.use({ javaScriptEnabled: false });
  for (const theme of ['light', 'dark'] as const)
    test(`one drawing of each pair is loaded, ${theme} (defect class: both_drawings_or_wrong_drawing_loaded)`, async ({
      page,
      baseURL,
    }) => {
      const seen = await serve(page, baseURL);
      await page.emulateMedia({ colorScheme: theme });
      await page.goto('/bio/', { waitUntil: 'networkidle' });
      expect(new Set(seen.drawings).size).toBe(13);
      expect(wrongTheme(seen.drawings, theme)).toEqual([]);
    });

  test('the plain list shows the first and last year of every lesson (defect class: year_needs_script)', async ({
    page,
    baseURL,
  }) => {
    await serve(page, baseURL);
    await page.goto('/hist/');
    await page.locator('.finder summary').click();
    for (const { href, year, until = year } of lessons()) {
      const row = page.locator('.finder li:visible', { has: page.locator(`a[href="${href}"]`) });
      for (const shown of [year, until]) await expect(row).toContainText(String(Math.abs(shown)));
      if (year < 0) await expect(row).toContainText('до н. е.');
    }
  });

  test('the plain list opens and links every life with its places (defect class: list_needs_script)', async ({
    page,
    baseURL,
  }) => {
    await serve(page, baseURL);
    await page.goto('/bio/');
    await expect(page.getByRole('searchbox')).toBeHidden();
    await page.locator('.finder summary').click();
    const links = page.locator('.finder li a:visible');
    const hrefs = await links.evaluateAll((all) => all.map((a) => a.getAttribute('href')));
    const lives = readdirSync(join(root, 'src/data/bio/entries'));
    expect(hrefs.sort()).toEqual(lives.map((slug) => '/bio/' + slug + '/').sort());
    const read = new Map(
      await page
        .locator('.finder li')
        .evaluateAll((all) =>
          (all as HTMLElement[]).map(
            (row) =>
              [
                row.querySelector('a')!.getAttribute('href')!.split('/')[2],
                row.innerText.split(' · ').slice(1),
              ] as const,
          ),
        ),
    );
    for (const slug of lives) {
      const { stops } = JSON.parse(
        readFileSync(join(root, 'src/data/bio/entries', slug, 'entry.json'), 'utf8'),
      ) as { stops: { town: string }[] };
      const places = new Set(stops.flatMap(({ town }) => town.split(' · ')));
      expect(new Set(read.get(slug)), slug).toEqual(places);
    }
  });
});
