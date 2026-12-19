// @vitest-environment node
import { createHash } from 'node:crypto';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import sharp from 'sharp';
import { afterAll, expect, test } from 'vitest';
import PersonPage, { getStaticPaths } from '../../src/pages/bio/[person].astro';
import { catalog, imagesFor, loadPublished } from '../../src/trail-post/bio/catalog';
import people from '../../src/data/bio/people.json';
import series from '../../src/data/bio/series.json';
import danylo from '../../src/data/bio/entries/danylo-romanovych/entry.json';
import stus from '../../src/data/bio/entries/vasyl-stus/entry.json';
import original from '../../src/data/bio/entries/hryhorii-skovoroda/entry.json';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const root = 'src/data/bio/entries/hryhorii-skovoroda';
const story = storySchema.parse(original);
const windows: Window[] = [];

function parseHtml(html: string) {
  const window = new Window({ url: 'https://learn-ukrainian.github.io/bio/hryhorii-skovoroda/' });
  windows.push(window);
  window.document.write(html);
  return window;
}

afterAll(async () => {
  await Promise.all(windows.map((window) => window.happyDOM.abort()));
});

test('unpublished Hryhorii Skovoroda entry stays hidden from public catalog while preserving person 55 and /bio/hryhorii-skovoroda/ when published (defect class: unpublished_skovoroda_leaks_into_published_catalog)', () => {
  expect(original.published).toBe(false);
  expect(original.person).toBe(55);
  expect(series.order).toContain(55);
  expect(people).toContainEqual({ n: 55, name: 'Григорій Сковорода' });

  const { entries } = catalog();
  expect(entries.some((entry) => entry.person === 55 || entry.slug === 'hryhorii-skovoroda')).toBe(
    false,
  );
  expect(getStaticPaths().map((route) => route.params.person)).not.toContain('hryhorii-skovoroda');

  const temp = mkdtempSync(join(tmpdir(), 'bio-skovoroda-'));
  try {
    const writeEntry = (slug: string, data: unknown) => {
      mkdirSync(join(temp, slug), { recursive: true });
      writeFileSync(join(temp, slug, 'entry.json'), JSON.stringify(data));
    };
    writeEntry('danylo-romanovych', { ...danylo, published: true });
    writeEntry('hryhorii-skovoroda', { ...original, published: true, whats_new: danylo.whats_new });
    writeEntry('vasyl-stus', { ...stus, published: true });

    const published = loadPublished(temp);
    expect(published.map((entry) => [entry.person, entry.slug])).toEqual([
      [10, 'danylo-romanovych'],
      [55, 'hryhorii-skovoroda'],
      [165, 'vasyl-stus'],
    ]);
    expect(published[0].next).toMatchObject({
      title: 'Григорій Сковорода',
      href: '/bio/hryhorii-skovoroda/',
    });
    expect(published[0].next?.body).toHaveLength(3);
    expect(published[1].next).toEqual({
      title: 'Василь Стус',
      href: '/bio/vasyl-stus/',
      body: undefined,
    });
  } finally {
    rmSync(temp, { recursive: true });
  }
});

test('entry without exercises is accepted by schema, renders without practice fold or dead index link, and initializes reader without crashing (defect class: entry_without_exercises_rejected_or_crashes_reader)', async () => {
  expect(story.exercises).toBeUndefined();
  expect(() => validateReferences(story)).not.toThrow();
  expect(() => storySchema.parse({ ...original, exercises: [] })).toThrow();

  const container = await AstroContainer.create();
  const html = await container.renderToString(PersonPage as any, {
    props: { story },
  });
  const win = parseHtml(html);
  const doc = win.document;

  expect(doc.querySelector('.exercises')).toBeNull();
  expect(doc.getElementById('practice')).toBeNull();
  expect(doc.querySelector('#index a[href="#practice"]')).toBeNull();
  expect(doc.querySelectorAll('.chapter')).toHaveLength(9);
  expect(doc.querySelectorAll('.par')).toHaveLength(139);

  // Run initReader() against the rendered DOM without #practice to ensure no crash.
  const prev = {
    window: globalThis.window,
    document: globalThis.document,
    location: globalThis.location,
    localStorage: globalThis.localStorage,
    matchMedia: globalThis.matchMedia,
    getComputedStyle: globalThis.getComputedStyle,
    requestAnimationFrame: globalThis.requestAnimationFrame,
    addEventListener: globalThis.addEventListener,
    innerHeight: globalThis.innerHeight,
    HTMLDetailsElement: globalThis.HTMLDetailsElement,
  };
  try {
    Object.assign(globalThis, {
      window: win,
      document: doc,
      location: win.location,
      localStorage: win.localStorage,
      matchMedia: () => ({ matches: false, addEventListener: () => {} }),
      getComputedStyle: () => ({ scrollPaddingTop: '82px' }),
      requestAnimationFrame: (cb: () => void) => {
        cb();
        return 0;
      },
      addEventListener: () => {},
      innerHeight: 850,
      HTMLDetailsElement: win.HTMLDetailsElement,
    });
    const { initReader } = await import('../../src/trail-post/shell/reader');
    expect(() => initReader()).not.toThrow();
    // In happy-dom all elements sit at top=0 <= scrollPaddingTop, so track() selects the last stop.
    expect(doc.getElementById('town')?.textContent).toBe('Пан-Іванівка');
    expect(doc.getElementById('era')?.textContent).toBe('1794');
    expect(doc.getElementById('chapterlink')?.textContent).toBe('Частина 9 / 9');
  } finally {
    Object.assign(globalThis, prev);
  }
});

test('Hryhorii Skovoroda prose, fact-check repairs, maps, glossary, years and sources cannot drift from the approved text (defect class: skovoroda_approved_text_or_metadata_drift)', () => {
  validateReferences(story);
  const paragraphs = story.chapters.flatMap((chapter) => chapter.paragraphs);
  const prose = paragraphs.map((paragraph) =>
    paragraph.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''),
  );
  // SHA-256 of JSON.stringify of all 139 approved story paragraphs after the three p4-check repairs.
  expect(createHash('sha256').update(JSON.stringify(prose)).digest('hex')).toBe(
    '48599713e297cdbba1ad9fe9cff45ceb061ac15ddf7053f7114908fe98fd1c8a',
  );
  expect(prose[44]).toContain(
    'Сковорода писав йому, що дехто нерозумно втрутився. Це завадило більше, ніж побоювання, що учневі буде заважко. Хто саме, не сказав.',
  );
  expect(prose[103]).toContain(
    'У квітні писав, що згодом прийде до Якова з недописаною книжкою «Лотова дружина».',
  );
  expect(prose[110]).toContain(
    'У грудні Григорій Савич писав із Гусинки одному з приятелів, що все від Михайла одержав.',
  );

  expect(story.chapters).toHaveLength(9);
  expect(paragraphs).toHaveLength(139);
  expect(story.maps).toHaveLength(3);
  expect(story.stops).toHaveLength(42);
  for (const stop of story.stops) {
    expect(story.maps[stop.map]).toContain(`data-place="${stop.pin}"`);
  }
  expect(story.glossary).toHaveLength(22);
  expect(story.years).toHaveLength(19);
  expect(story.years.filter((y) => y.paragraph === undefined).map((y) => y.date)).toEqual([
    '1736',
    '1750',
    '1798',
  ]);
  expect(story.family.list).toHaveLength(8);
  expect(story.world).toHaveLength(3);
  expect(story.witness).toHaveLength(9);
  expect(story.sources.map((s) => s.id)).toEqual(['ev0', 'ev1', 'ev2', 'dc', 'credit']);
  expect(story.pictures).toHaveLength(3);
  expect(story.era).toBe('pine');
  expect(readFileSync(join(root, 'entry.json'), 'utf8')).not.toMatch(/wave\d+-/);
});

test('Hryhorii Skovoroda reader-visible evidence and source folds contain no OCR scan debris or broken citation splits (defect class: skovoroda_evidence_ocr_debris_or_broken_citation_split)', () => {
  const paragraphs = story.chapters.flatMap((chapter) => chapter.paragraphs);
  const allBlocks = [
    ...paragraphs.map((p) => ({ id: 'p' + p.n, html: p.evidence ?? '' })),
    ...story.sources.flatMap((s) => s.body.map((html, i) => ({ id: `${s.id}.${i}`, html }))),
  ];

  for (const { id, html } of allBlocks) {
    const plain = html.replace(/<[^>]+>/g, '');
    expect(plain, `${id}: line-break hyphen + space`).not.toMatch(
      /[а-яіїєґА-ЯІЇЄҐA-Za-z]-\s+[а-яіїєґА-ЯІЇЄҐA-Za-z]/,
    );
    expect(plain, `${id}: soft hyphen or zero-width char`).not.toMatch(/[\u00ad\u200b-\u200f]/);
    expect(plain, `${id}: stray Greek mu in Cyrillic`).not.toMatch(
      /[\u0400-\u04ff]μ|μ[\u0400-\u04ff]/,
    );
    expect(plain, `${id}: OCR Serbian Dje instead of yat`).not.toMatch(/Ђ/);
    expect(plain, `${id}: mixed Latin/Cyrillic token`).not.toMatch(
      /\b(?=[A-Za-z\u0400-\u04ff]*[A-Za-z])(?=[A-Za-z\u0400-\u04ff]*[\u0400-\u04ff])[A-Za-z\u0400-\u04ff]+\b/,
    );
    expect(plain, `${id}: edition leaf or page marker`).not.toMatch(/\/\s*\d+\s*\/|\\[^\\]+\\/);
    expect(plain, `${id}: tripled Cyrillic letter`).not.toMatch(/([а-яіїєґА-ЯІЇЄҐ])\1\1/);
    expect(plain, `${id}: stray space before comma`).not.toMatch(/\s+,/);
  }

  for (const p of paragraphs) {
    const [prefix] = (p.evidence ?? '').split('<br>');
    expect(prefix.trim(), `p${p.n}: citation prefix ends cleanly before <br>`).toMatch(/\.$/);
  }
});

test('Hryhorii Skovoroda photographs retain both display densities and licences with no oversized originals (defect class: skovoroda_image_density_or_licence_drift)', async () => {
  const files = imagesFor({
    ...story,
    slug: 'hryhorii-skovoroda',
    published: true,
    person: 55,
  });
  expect(files).toHaveLength(8);
  for (const [i, picture] of [story.opening, ...story.pictures].entries()) {
    expect(picture.credit).toMatch(
      /Creative Commons Attribution-Share Alike 4\.0 International|public domain/i,
    );
    for (const scale of [1, 2]) {
      const file = files[2 * i + scale - 1];
      const meta = await sharp(join(root, file)).metadata();
      expect(meta.format).toBe('webp');
      expect(meta.width).toBe(scale * picture.width);
      expect(meta.height).toBe(scale * picture.height);
    }
  }
});
