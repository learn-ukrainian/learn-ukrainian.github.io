// @vitest-environment node
import { createHash } from 'node:crypto';
import { mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import sharp from 'sharp';
import { afterAll, expect, test } from 'vitest';
import PersonPage, { getStaticPaths } from '../../src/pages/bio/[person].astro';
import {
  getStaticPaths as markdownPaths,
  GET as getMarkdown,
} from '../../src/pages/bio/[person].md';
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

const textWindow = new Window();
windows.push(textWindow);

function plainText(html: string): string {
  textWindow.document.body.innerHTML = html;
  textWindow.document.body
    .querySelectorAll('script, style, template')
    .forEach((node) => node.remove());
  return textWindow.document.body.textContent ?? '';
}

function nextSiblings(doc: Window['document']) {
  const paragraphs: string[] = [];
  for (
    let el = doc.querySelector('.notes > h2#next')?.nextElementSibling;
    el;
    el = el.nextElementSibling
  ) {
    if (el.tagName === 'P') paragraphs.push(el.textContent?.trim() ?? '');
  }
  return paragraphs;
}

afterAll(async () => {
  await Promise.all(windows.map((window) => window.happyDOM.abort()));
});

test('published Hryhorii Skovoroda has a static route and links with its published neighbors (defect class: published_skovoroda_missing_from_catalog_routes_or_biography_links)', async () => {
  expect(original.published).toBe(true);
  expect(original.person).toBe(55);
  expect(series.order).toContain(55);
  expect(people).toContainEqual({ n: 55, name: 'Григорій Сковорода' });

  // Independent oracle from raw entry files and series.json (does not hardcode other published slugs).
  const publishedOnDisk = new Map<number, { slug: string; title: string; person: number }>();
  for (const slug of readdirSync('src/data/bio/entries').sort()) {
    const data = JSON.parse(
      readFileSync(join('src/data/bio/entries', slug, 'entry.json'), 'utf8'),
    ) as { published: boolean; person: number; title: string };
    if (!data.published) continue;
    expect(
      series.order,
      `published entry ${slug} (${data.person}) missing from series.json`,
    ).toContain(data.person);
    publishedOnDisk.set(data.person, { slug, title: data.title, person: data.person });
  }
  const orderedPublished = series.order.flatMap((id) => {
    const entry = publishedOnDisk.get(id);
    return entry ? [entry] : [];
  });
  const skovorodaIndex = orderedPublished.findIndex((entry) => entry.person === 55);
  expect(skovorodaIndex).toBeGreaterThan(-1);

  const { entries } = catalog();
  expect(entries.map((entry) => entry.person)).toEqual(
    orderedPublished.map((entry) => entry.person),
  );
  const skovoroda = entries[skovorodaIndex];
  expect(skovoroda).toMatchObject({
    person: 55,
    slug: 'hryhorii-skovoroda',
    title: 'Григорій Сковорода',
    whats_new: {
      en_title: 'Hryhorii Skovoroda',
      uk: expect.stringContaining('Михайла'),
      en: expect.stringContaining('Mykhailo'),
    },
  });
  expect('/bio/' + skovoroda.slug + '/').toBe('/bio/hryhorii-skovoroda/');

  const expectedPrev = orderedPublished[skovorodaIndex - 1];
  expect(expectedPrev).toBeDefined();
  const expectedPrevPassage = series.passages.find(
    (passage) => passage.from === expectedPrev.person && passage.to === 55,
  );
  expect(entries[skovorodaIndex - 1].next).toEqual({
    title: 'Григорій Сковорода',
    href: '/bio/hryhorii-skovoroda/',
    body: expectedPrevPassage?.body,
  });

  const expectedNext = orderedPublished[skovorodaIndex + 1];
  expect(expectedNext).toBeDefined();
  const expectedNextHref = '/bio/' + expectedNext.slug + '/';
  const expectedNextLabel = 'Далі — ' + expectedNext.title;
  const expectedNextPassage = series.passages.find(
    (passage) => passage.from === 55 && passage.to === expectedNext.person,
  );
  expect(skovoroda.next).toEqual({
    title: expectedNext.title,
    href: expectedNextHref,
    body: expectedNextPassage?.body,
  });

  const routes = getStaticPaths();
  expect(routes.map((route) => route.params.person)).toContain('hryhorii-skovoroda');

  const prevRoute = routes.find((route) => route.params.person === expectedPrev.slug);
  const skovorodaRoute = routes.find((route) => route.params.person === 'hryhorii-skovoroda');
  expect(prevRoute).toBeDefined();
  expect(skovorodaRoute).toBeDefined();

  const container = await AstroContainer.create();
  const prevHtml = await container.renderToString(PersonPage as any, {
    props: prevRoute!.props,
  });
  const prevDoc = parseHtml(prevHtml).document;
  const prevClosingLink = prevDoc.querySelector('.notes > h2#next a');
  expect(prevClosingLink?.textContent?.trim()).toBe('Далі — Григорій Сковорода');
  expect(prevClosingLink?.getAttribute('href')).toBe('/bio/hryhorii-skovoroda/');
  expect(nextSiblings(prevDoc)).toHaveLength(expectedPrevPassage?.body.length ?? 0);
  const prevIndexLinks = [...prevDoc.querySelectorAll('#index a[href^="/bio/"]')];
  expect(prevIndexLinks).toHaveLength(1);
  expect(prevIndexLinks[0].textContent?.trim()).toBe('Далі — Григорій Сковорода');
  expect(prevIndexLinks[0].getAttribute('href')).toBe('/bio/hryhorii-skovoroda/');

  const skovorodaHtml = await container.renderToString(PersonPage as any, {
    props: skovorodaRoute!.props,
  });
  const skovorodaDoc = parseHtml(skovorodaHtml).document;
  const skovorodaClosingLink = skovorodaDoc.querySelector('.notes > h2#next a');
  expect(skovorodaClosingLink?.textContent?.trim()).toBe(expectedNextLabel);
  expect(skovorodaClosingLink?.getAttribute('href')).toBe(expectedNextHref);
  expect(nextSiblings(skovorodaDoc)).toHaveLength(
    expectedNextPassage ? expectedNextPassage.body.length : 0,
  );
  const skovorodaIndexLinks = [...skovorodaDoc.querySelectorAll('#index a[href^="/bio/"]')];
  expect(skovorodaIndexLinks).toHaveLength(1);
  expect(skovorodaIndexLinks[0].textContent?.trim()).toBe(expectedNextLabel);
  expect(skovorodaIndexLinks[0].getAttribute('href')).toBe(expectedNextHref);
});

test('Skovoroda links directly to Stus when no intervening story is published, and Danylo renders the three-paragraph passage to Skovoroda', async () => {
  const temp = mkdtempSync(join(tmpdir(), 'bio-skovoroda-'));
  try {
    const writeEntry = (slug: string, data: unknown) => {
      mkdirSync(join(temp, slug), { recursive: true });
      writeFileSync(join(temp, slug, 'entry.json'), JSON.stringify(data));
    };
    writeEntry('danylo-romanovych', { ...danylo, published: true });
    writeEntry('hryhorii-skovoroda', { ...original, published: true });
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

    const container = await AstroContainer.create();
    const html = await container.renderToString(PersonPage as any, {
      props: { story: published[0] },
    });
    expect(nextSiblings(parseHtml(html).document)).toHaveLength(3);
  } finally {
    rmSync(temp, { recursive: true });
  }
});

test('Skovoroda HTML and Markdown cite public sources without corpus IDs or research notes', async () => {
  const slug = 'hryhorii-skovoroda';
  const route = getStaticPaths().find(({ params }) => params.person === slug)!;
  const container = await AstroContainer.create();
  const html = await container.renderToString(PersonPage as any, { props: route.props });
  const twin = markdownPaths().find(({ params }) => params.person === slug)!;
  const response = await getMarkdown(twin as unknown as Parameters<typeof getMarkdown>[0]);
  const markdown = await response.text();

  for (const [format, content] of Object.entries({
    HTML: parseHtml(html).document.body.textContent,
    Markdown: markdown,
  })) {
    expect(content, format).toContain('Що залишилося невідомим');
    expect(content, format).not.toContain('Джерела словника');
    expect(content, format).toContain('лист 9, с. 233–234');
    expect(content, format).toContain('Про 1769 рік див. абзаци 64 і 74');
    expect(content, format).toContain('Василь Томара дякував йому за попередній лист');
    expect
      .soft(content, format)
      .not.toMatch(
        /(?:\b|_)[cs]\d{4}\b|ukrlib-skovoroda|\d+-klas-|Бібліотечний запис [\da-f]{8}|УМІФ \d+|212177/i,
      );
    expect
      .soft(content, format)
      .not.toMatch(
        /вдалося прочитати анотацію|в третьому листі|лист до запрошення|після розповіді про обидві книжки|1744\?|копія slovnyk\.me|[´°]/,
      );
  }
});

test('entry without exercises is accepted by schema, renders without practice fold or dead index link, and initializes reader without crashing (defect class: entry_without_exercises_rejected_or_crashes_reader)', async () => {
  const withoutExercises = storySchema.parse({ ...original, exercises: undefined });
  expect(withoutExercises.exercises).toBeUndefined();
  expect(() => validateReferences(withoutExercises)).not.toThrow();
  expect(() => storySchema.parse({ ...original, exercises: [] })).toThrow();

  const container = await AstroContainer.create();
  const html = await container.renderToString(PersonPage as any, {
    props: { story: withoutExercises },
  });
  const win = parseHtml(html);
  const doc = win.document;

  expect(doc.querySelector('.exercises')).toBeNull();
  expect(doc.getElementById('practice')).toBeNull();
  expect(doc.querySelector('#index a[href="#practice"]')).toBeNull();
  expect(doc.querySelectorAll('.chapter')).toHaveLength(9);
  expect(doc.querySelectorAll('.par')).toHaveLength(135);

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
    expect(doc.getElementById('town')?.textContent).toBe('Іванівка');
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
  // SHA-256 of JSON.stringify of all 135 approved story paragraphs after the rr3 reader-review pass and r1 chronology fix.
  expect(createHash('sha256').update(JSON.stringify(prose)).digest('hex')).toBe(
    'ea9fdc4e11c99c4201d8c269d2682337b53fd0007f524ad5a874be75f7b17d24',
  );
  // Paragraph 74 preserves Kovalynskyi's chronology: retreat -> writing «Наркіс» -> later («Згодом») meat-and-wine slander.
  const p74 = prose[73];
  const retreatPos = p74.indexOf('сховався від лихих язиків');
  const writingPos = p74.indexOf('написав книжку «Наркіс»');
  const laterPos = p74.indexOf('Згодом');
  const slanderPos = p74.indexOf('наклеп — ніби він осуджує м’ясо й вино');
  expect(retreatPos).toBeGreaterThan(-1);
  expect(writingPos).toBeGreaterThan(retreatPos);
  expect(laterPos).toBeGreaterThan(writingPos);
  expect(slanderPos).toBeGreaterThan(laterPos);
  expect(story.unknown).toContain(
    'Пізніший наклеп про м’ясо й вино Ковалинський переказує, а що саме говорили про Сковороду до усамітнення, не розповідає.',
  );

  // «De libertate» Kovrai attribution stays hedged; paragraph 103 names Babai explicitly.
  expect(prose[32]).toMatch(/Імовірно,[\s\S]*«De libertate»/);
  expect(story.years.find((y) => y.paragraph === 25)?.event).toMatch(
    /імовірно,[\s\S]*«De libertate»/,
  );
  expect(prose[102]).toContain('Бабаївський священник Яків Правицький');
  expect(prose[102]).not.toContain('Тамтешній священник');
  expect(prose[45]).toContain(
    'Сковорода писав йому, що дехто нерозумно втрутився. Це завадило більше, ніж побоювання, що учневі буде заважко. Хто саме, не сказав.',
  );
  expect(prose[103]).toContain(
    'У квітні писав, що згодом прийде до Якова з недописаною книжкою «Лотова дружина»',
  );
  expect(prose[106]).toContain(
    'У грудні Григорій Савич писав із Гусинки одному з приятелів, що все від Михайла одержав.',
  );

  expect(story.chapters).toHaveLength(9);
  expect(paragraphs).toHaveLength(135);
  expect(story.maps).toHaveLength(3);
  expect(story.stops).toHaveLength(39);
  for (const stop of story.stops) {
    expect(story.maps[stop.map]).toContain(`data-place="${stop.pin}"`);
  }
  expect(story.glossary).toHaveLength(25);
  expect(story.years).toHaveLength(20);
  expect(story.years.filter((y) => y.paragraph === undefined).map((y) => y.date)).toEqual([
    '1736',
    '1750?',
    '1798',
  ]);
  expect(story.family.list).toHaveLength(7);
  expect(story.world).toHaveLength(3);
  expect(story.witness).toHaveLength(9);
  expect(story.sources.map((s) => s.id)).toEqual(['ev0', 'ev1', 'ev2', 'credit']);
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
    const plain = plainText(html);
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

  const ev1 = story.sources.find((s) => s.id === 'ev1')!;
  expect(ev1.body.length).toBeGreaterThan(0);
  for (const [i, block] of ev1.body.entries()) {
    const bodyMatch = block.match(/<p>([\s\S]*?)<\/p>/);
    expect(bodyMatch, `ev1[${i}] has note paragraph`).not.toBeNull();
    const [prefix] = bodyMatch![1].split('<br>');
    expect(prefix.trim(), `ev1[${i}]: citation prefix ends cleanly before <br>`).toMatch(/\.$/);
  }
});

test('Hryhorii Skovoroda includes open «Після розповіді» on the Danylo model with working anchors and controls (defect class: skovoroda_missing_or_broken_post_story_exercises)', async () => {
  expect(story.exercises).toBeDefined();
  expect(story.exercises!.length).toBeGreaterThanOrEqual(5);

  const container = await AstroContainer.create();
  const html = await container.renderToString(PersonPage as any, { props: { story } });
  const win = parseHtml(html);
  const doc = win.document;

  const practice = doc.getElementById('practice');
  expect(practice).not.toBeNull();
  expect(doc.querySelector('#index a[href="#practice"]')).not.toBeNull();
  expect(practice!.querySelector('p.lede')?.textContent).toContain(
    'Правильних відповідей тут немає',
  );
  expect(practice!.querySelector('nav[aria-label="Три зупинки"]')).not.toBeNull();

  const sections = [...practice!.querySelectorAll('section[id]')];
  expect(sections.map((s) => s.id)).toEqual(['svit', 'fontan', 'svidok']);
  expect(practice!.querySelector('footer')).not.toBeNull();

  // Every internal fragment link inside exercises must resolve in the rendered document.
  for (const link of [...practice!.querySelectorAll('a[href^="#"]')]) {
    const targetId = link.getAttribute('href')!.slice(1);
    expect(doc.getElementById(targetId), `dangling anchor #${targetId}`).not.toBeNull();
  }

  // Initialize reader with #practice present and confirm interactive exercise controls work.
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
    expect(doc.getElementById('svit-after')?.hasAttribute('hidden')).toBe(true);
    expect(doc.getElementById('fontan-end')?.hasAttribute('hidden')).toBe(true);
    (doc.querySelector('#svit .card') as unknown as { click(): void } | null)?.click();
    expect(doc.getElementById('svit-after')?.hasAttribute('hidden')).toBe(false);
    (
      doc.querySelector('#fontan [data-for="f-voc"]') as unknown as { click(): void } | null
    )?.click();
    expect(doc.getElementById('f-voc')?.hasAttribute('hidden')).toBe(false);
    expect(doc.getElementById('fontan-end')?.hasAttribute('hidden')).toBe(false);
  } finally {
    Object.assign(globalThis, prev);
  }
});

test('Hryhorii Skovoroda removes the «Джерела словника» verification dump while keeping per-word glossary sources (defect class: skovoroda_dictionary_verification_dump_reintroduced)', () => {
  expect(story.sources.some((s) => s.id === 'dc')).toBe(false);
  expect(story.sources.some((s) => /Джерела словника/i.test(s.title))).toBe(false);
  expect(story.glossary).toHaveLength(25);
  for (const item of story.glossary) {
    expect(item.source.trim().length, `glossary source for ${item.word}`).toBeGreaterThan(0);
  }
});

test('Hryhorii Skovoroda glossary carries ULIF-verified U+0301 stress on every polysyllabic headword (defect class: skovoroda_unstressed_polysyllabic_glossary_headwords)', () => {
  const vowelRe = /[аеєиіїоуюя]/giu;
  const polysyllabic = story.glossary.filter((item) =>
    item.word.split(',').some((variant) => (variant.match(vowelRe) ?? []).length > 1),
  );
  expect(polysyllabic).toHaveLength(19);
  for (const item of polysyllabic) {
    for (const variant of item.word.split(',').map((v) => v.trim())) {
      expect(variant, `missing U+0301 stress in ${item.word}`).toContain('\u0301');
    }
  }
  expect(story.glossary.map((item) => item.word)).toContain('не\u0301біж, небі\u0301ж');
});

test('Hryhorii Skovoroda renders «Що залишилося невідомим» as a list and merges adjacent duplicate notes into ranges with clean typography (defect class: skovoroda_unknown_not_list_or_unmerged_duplicate_notes)', async () => {
  const container = await AstroContainer.create();
  const html = await container.renderToString(PersonPage as any, { props: { story } });
  const doc = parseHtml(html).document;

  const openInside = doc.querySelector('#open .inside');
  expect(openInside?.querySelector('ul')).not.toBeNull();
  expect(openInside?.querySelectorAll('ul > li')).toHaveLength(18);
  expect(openInside?.querySelectorAll(':scope > p')).toHaveLength(0);

  const paragraphs = story.chapters.flatMap((chapter) => chapter.paragraphs);
  expect(paragraphs.every((p) => p.evidence === undefined && Boolean(p.evidenceRefs?.length))).toBe(
    true,
  );
  const refFor = (n: number) => paragraphs.find((p) => p.n === n)?.evidenceRefs;
  expect([refFor(3), refFor(4), refFor(5)]).toEqual([['3-5'], ['3-5'], ['3-5']]);
  expect([refFor(15), refFor(16)]).toEqual([['15-16'], ['15-16']]);
  expect([refFor(28), refFor(29)]).toEqual([['28-29'], ['28-29']]);
  expect([refFor(92), refFor(93), refFor(94)]).toEqual([['92-94'], ['92-94'], ['92-94']]);
  expect([refFor(133), refFor(134)]).toEqual([['133-134'], ['133-134']]);

  const ev1 = story.sources.find((s) => s.id === 'ev1')!;
  expect(ev1.body).toHaveLength(128);
  const stripNoteBody = (block: string) =>
    block
      .replace(/^<div[^>]*><span class="back">[\s\S]*?<\/span><p><strong>[^<]*<\/strong>\s*/, '')
      .replace(/<\/p><\/div>$/, '');
  for (let i = 1; i < ev1.body.length; i += 1) {
    expect(
      stripNoteBody(ev1.body[i]),
      `adjacent duplicate ev1 notes at ${i - 1} and ${i}`,
    ).not.toBe(stripNoteBody(ev1.body[i - 1]));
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

test('Hryhorii Skovoroda post-story stops preserve historian attribution, verbatim epitaph quotation, and documented school departure reasons (defect class: skovoroda_exercises_misattributed_historian_altered_epitaph_or_ungrounded_departure_claim)', async () => {
  const container = await AstroContainer.create();
  const html = await container.renderToString(PersonPage as any, { props: { story } });
  const doc = parseHtml(html).document;

  // F1: Archival comparison cards in #svidok credit Maksym Yaremenko (2022) instead of
  // displaying modern historian prose under primary archival document headings.
  for (const panelId of ['p-rik', 'p-kyiv', 'p-tokai']) {
    const figures = [...doc.querySelectorAll(`#${panelId} figure`)];
    expect(figures, `#${panelId} comparison pair`).toHaveLength(2);
    const historianCaption = figures[1].querySelector('figcaption');
    expect(historianCaption?.textContent, `#${panelId} historian attribution`).toContain(
      'Максим Яременко',
    );
    expect(historianCaption?.querySelector('span')?.textContent?.trim()).toBe('2022');
  }

  // F2: Epitaph reflection in #svit-after quotes paragraph 131 verbatim rather than putting an
  // altered shortened phrase inside quotation marks.
  const paragraph131 = story.chapters
    .flatMap((chapter) => chapter.paragraphs)
    .find((p) => p.n === 131);
  const p131Text = paragraph131!.text
    .map((part) => (typeof part === 'string' ? part : part.label))
    .join('');
  const epitaphMatch = p131Text.match(/«[^»]+»/);
  expect(epitaphMatch).not.toBeNull();
  const svitAfterText = doc.getElementById('svit-after')?.textContent ?? '';
  expect(svitAfterText).toContain(epitaphMatch![0]);
  expect(svitAfterText).not.toMatch(/«світ не спіймав»/i);

  // F3: #svit-n2 distinguishes the affirmative Pereiaslav and 1769 dismissals (after refusal /
  // teaching dispute) from the 1764 departure under hostile new leadership (paragraph 56), without
  // claiming all three followed refusals to yield to bishops, negating either dismissal, grouping
  // 1764 with the dismissals, wrapping/hiding clauses in HTML tags or attributes (e.g. <s>, <del>,
  // hidden, style), or appending/inserting any retraction anywhere in the note.
  const expectedSvitN2InnerHtml =
    '<p>У Переяславі його звільнили після відмови переробляти свою книжку на вимогу єпископа (<a href="#a21">абзаци 21–23</a>). У Харкові він відмовився від чернецтва, де йому обіцяли славу й достаток (<a href="#a38">абзац 38</a>), улітку 1764 року мусив залишити колегіум через неприхильність нового єпископа й ректора (<a href="#a56">абзац 56</a>), а навесні 1769 року його знову звільнили, коли новому єпископові не сподобалося, що людина без духовного сану навчає про Бога інакше, ніж заведено (<a href="#a62">абзаци 62–64</a>). А коли Михайло запропонував грошей на останню дорогу, Сковорода запитав, чи ж він іще не навчився довіряти Богові — і Михайло зі своїми грішми замовк (<a href="#a126">абзаци 126–127</a>).</p>';
  const expectedSvitN2OuterHtml = `<div class="note" id="svit-n2">${expectedSvitN2InnerHtml}</div>`;

  const rawExercisesHtml = (story.exercises ?? []).join('');
  expect(
    rawExercisesHtml.match(/id="svit-n2"/g) ?? [],
    'raw story.exercises must declare id="svit-n2" exactly once',
  ).toHaveLength(1);
  const rawSvitN2El = parseHtml(rawExercisesHtml).document.getElementById('svit-n2');
  expect(rawSvitN2El, 'raw entry.json #svit-n2 element').not.toBeNull();
  expect(
    rawSvitN2El!.innerHTML.trim(),
    'raw entry.json #svit-n2 innerHTML must match verified HTML verbatim',
  ).toBe(expectedSvitN2InnerHtml);
  expect(
    rawExercisesHtml,
    'raw entry.json #svit-n2 markup must match verified outer HTML verbatim',
  ).toContain(expectedSvitN2OuterHtml);

  expect(
    doc.querySelectorAll('#svit-n2'),
    '#svit-n2 must appear once in rendered DOM',
  ).toHaveLength(1);
  expect(
    doc.querySelectorAll('#practice style'),
    '#practice must not contain inline <style> tags',
  ).toHaveLength(0);
  const svitN2El = doc.getElementById('svit-n2');
  expect(svitN2El, '#svit-n2 note element').not.toBeNull();
  expect(svitN2El!.tagName, '#svit-n2 tag name').toBe('DIV');
  const svitN2Attrs = Object.fromEntries(
    [...svitN2El!.attributes].map((attr) => [attr.name, attr.value]),
  );
  expect(
    svitN2Attrs,
    '#svit-n2 must have only class="note" and id="svit-n2" (no hidden, style, aria-hidden, or unexpected attributes)',
  ).toEqual({
    class: 'note',
    id: 'svit-n2',
  });
  expect(svitN2El!.parentElement?.tagName, '#svit-n2 parent element tag').toBe('DIV');
  expect(svitN2El!.parentElement?.getAttribute('class'), '#svit-n2 parent class').toBe('cell');
  for (let ancestor = svitN2El!.parentElement; ancestor; ancestor = ancestor.parentElement) {
    expect(
      ['S', 'DEL', 'STRIKE', 'TEMPLATE', 'NOSCRIPT'],
      `#svit-n2 must not be wrapped in <${ancestor.tagName.toLowerCase()}>`,
    ).not.toContain(ancestor.tagName);
    expect(
      ancestor.hasAttribute('hidden'),
      `#svit-n2 ancestor <${ancestor.tagName.toLowerCase()}> must not be hidden`,
    ).toBe(false);
    expect(
      ancestor.hasAttribute('style'),
      `#svit-n2 ancestor <${ancestor.tagName.toLowerCase()}> must not carry inline style`,
    ).toBe(false);
    expect(
      ancestor.hasAttribute('aria-hidden'),
      `#svit-n2 ancestor <${ancestor.tagName.toLowerCase()}> must not set aria-hidden`,
    ).toBe(false);
  }

  // Exact DOM allowlist inside #svit-n2: sole child node is an unattributed <p> whose child nodes
  // are strictly text nodes and the verified <a href="..."> elements (zero <s>, <del>, <span>,
  // comments, extra elements, or extra attributes).
  const svitN2ChildNodes = [...svitN2El!.childNodes];
  expect(svitN2ChildNodes, '#svit-n2 must have exactly one direct child node').toHaveLength(1);
  expect(svitN2ChildNodes[0].nodeType, '#svit-n2 sole child must be an element node').toBe(1);
  expect(svitN2El!.querySelectorAll('p'), '#svit-n2 paragraph count').toHaveLength(1);
  const svitN2Paragraph = svitN2El!.children[0];
  expect(svitN2Paragraph.tagName, '#svit-n2 sole child element must be <p>').toBe('P');
  expect(
    [...svitN2Paragraph.attributes],
    '#svit-n2 <p> must have no attributes (no style, hidden, aria-hidden, or class)',
  ).toHaveLength(0);
  for (const node of [...svitN2Paragraph.childNodes]) {
    const isTextNode = node.nodeType === 3;
    const isAnchorElement = node.nodeType === 1 && node.nodeName === 'A';
    expect(
      isTextNode || isAnchorElement,
      `#svit-n2 <p> may contain only text nodes and <a> elements (found nodeType=${node.nodeType}, nodeName=${node.nodeName})`,
    ).toBe(true);
  }
  const svitN2DescendantElements = [...svitN2Paragraph.querySelectorAll('*')];
  expect(
    svitN2DescendantElements.map((el) => el.tagName),
    '#svit-n2 <p> must contain only <a> elements (zero <s>, <del>, <span>, or other elements)',
  ).toEqual(['A', 'A', 'A', 'A', 'A']);
  for (const anchor of svitN2DescendantElements) {
    expect(
      [...anchor.attributes].map((attr) => attr.name),
      `#svit-n2 anchor ${anchor.getAttribute('href')} must have only the href attribute`,
    ).toEqual(['href']);
    expect(
      [...anchor.childNodes].every((child) => child.nodeType === 3),
      `#svit-n2 anchor ${anchor.getAttribute('href')} must contain only text nodes`,
    ).toBe(true);
  }
  expect(
    svitN2DescendantElements.map((anchor) => [anchor.getAttribute('href'), anchor.textContent]),
    '#svit-n2 anchors must match the exact verified hrefs and labels',
  ).toEqual([
    ['#a21', 'абзаци 21–23'],
    ['#a38', 'абзац 38'],
    ['#a56', 'абзац 56'],
    ['#a62', 'абзаци 62–64'],
    ['#a126', 'абзаци 126–127'],
  ]);

  expect(
    svitN2El!.innerHTML.trim(),
    'rendered #svit-n2 innerHTML must match verified HTML verbatim',
  ).toBe(expectedSvitN2InnerHtml);
  expect(
    svitN2El!.innerHTML.trim(),
    'rendered #svit-n2 innerHTML must equal raw entry.json #svit-n2 innerHTML',
  ).toBe(rawSvitN2El!.innerHTML.trim());
  const svitN2Text = (svitN2El!.innerHTML ?? '')
    .replace(/<[^>]+>/g, ' ')
    .replace(/\s+/g, ' ')
    .replace(/\s+([.,;:!?»)])/g, '$1')
    .replace(/([«(])\s+/g, '$1')
    .trim();
  expect((svitN2El!.textContent ?? '').replace(/\s+/g, ' ').trim()).toBe(svitN2Text);
  expect(svitN2Text).not.toMatch(/тричі[\s\S]*не поступившись перед єпископами/i);
  expect(svitN2Text).not.toMatch(/тричі[\s\S]*звільн/i);
  expect(svitN2Text, '#svit-n2 must not negate a dismissal').not.toMatch(
    /(?<![\p{L}])(?:не|ані|без)(?![\p{L}])[^.;!?]*?(?<![\p{L}])звільн\p{L}*/iu,
  );
  expect(
    svitN2Text,
    '#svit-n2 must not contain retraction or voluntary-departure language anywhere in the note',
  ).not.toMatch(
    /відставк|помилков|спрост|неправд|ворож|керівництв|начальств|пішов|сам\s+подав|добровільн/iu,
  );
  expect(svitN2Text.match(/звільн\p{L}*/giu) ?? [], '#svit-n2 dismissal count').toHaveLength(2);

  const pereiaslavClause = svitN2Text.match(/[^.]*Переяславі[^.]*абзаци 21–23\)/);
  expect(pereiaslavClause, '#svit-n2 Pereiaslav dismissal clause').not.toBeNull();
  expect(pereiaslavClause![0].trim()).toMatch(
    /^У Переяславі його звільнили після відмови переробляти[\s\S]*вимогу єпископа\s*\(абзаци 21–23\)$/,
  );
  expect(pereiaslavClause![0]).not.toMatch(
    /(?<![\p{L}])(?:не|ані|без)(?![\p{L}])|неприхильн|ворож|залиш\p{L}*|пішов|1764|1769/iu,
  );
  expect(doc.querySelector('#svit-n2 a[href="#a21"]')).not.toBeNull();

  const departure1764Clause = svitN2Text.match(/[^.,;]*1764 року[^.]*?абзац 56\)/);
  expect(departure1764Clause, '#svit-n2 1764 hostile-leadership departure clause').not.toBeNull();
  expect(departure1764Clause![0]).toMatch(
    /мусив залишити колегіум[\s\S]*неприхильність нового єпископа й ректора/,
  );
  expect(departure1764Clause![0]).not.toMatch(/звільн|відмов|1769/i);
  expect(doc.querySelector('#svit-n2 a[href="#a56"]')).not.toBeNull();

  const svitN2Outside1764 = svitN2Text.replace(departure1764Clause![0], '');
  expect(
    svitN2Outside1764,
    '#svit-n2 must not contain retraction, hostile-leadership, or voluntary-departure language outside the 1764 clause',
  ).not.toMatch(
    /відставк|помилков|спрост|неправд|неприхильн|ворож|керівництв|начальств|залиш|пішов|сам\s+подав|добровільн/iu,
  );

  const dismissal1769Clause = svitN2Text.match(/[^.,;]*1769 року[^.]*?абзаци 62–64\)/);
  expect(dismissal1769Clause, '#svit-n2 1769 teaching-dispute dismissal clause').not.toBeNull();
  const dismissal1769Text = dismissal1769Clause![0].trim();
  expect(dismissal1769Text).toMatch(
    /^(?:а\s+)?навесні 1769 року його знову звільнили,\s*коли новому єпископові не сподобалося,\s*що людина без духовного сану навчає про Бога інакше,\s*ніж заведено\s*\(абзаци 62–64\)$/,
  );
  expect(svitN2Text).toMatch(
    /\(абзац 56\),\s*а навесні 1769 року його знову звільнили,\s*коли новому єпископові не сподобалося,\s*що людина без духовного сану навчає про Бога інакше,\s*ніж заведено\s*\(абзаци 62–64\)\./,
  );
  expect(dismissal1769Text, '#svit-n2 1769 dismissal must be affirmative').not.toMatch(
    /(?<![\p{L}])(?:не|ані|без)(?![\p{L}])[^.,;]*?(?<![\p{L}])звільн\p{L}*/iu,
  );
  expect(dismissal1769Text).not.toMatch(
    /неприхильн|ворож|керівництв|начальств|залиш\p{L}*|пішов|відставк|1764/iu,
  );
  expect(doc.querySelector('#svit-n2 a[href="#a62"]')).not.toBeNull();

  const expectedSvitN2Sentences = [
    'У Переяславі його звільнили після відмови переробляти свою книжку на вимогу єпископа (абзаци 21–23).',
    'У Харкові він відмовився від чернецтва, де йому обіцяли славу й достаток (абзац 38), улітку 1764 року мусив залишити колегіум через неприхильність нового єпископа й ректора (абзац 56), а навесні 1769 року його знову звільнили, коли новому єпископові не сподобалося, що людина без духовного сану навчає про Бога інакше, ніж заведено (абзаци 62–64).',
    'А коли Михайло запропонував грошей на останню дорогу, Сковорода запитав, чи ж він іще не навчився довіряти Богові — і Михайло зі своїми грішми замовк (абзаци 126–127).',
  ];
  const svitN2Sentences = svitN2Text
    .split(/(?<=[.!?])\s+/)
    .map((sentence) => sentence.trim())
    .filter(Boolean);
  expect(svitN2Sentences, '#svit-n2 must contain only the three verified sentences').toEqual(
    expectedSvitN2Sentences,
  );
  expect(svitN2Text, '#svit-n2 whole-note normalized text integrity').toBe(
    expectedSvitN2Sentences.join(' '),
  );
});

test('Hryhorii Skovoroda notes fix OCR/corrupt-translation defects, unify Pelageia, and contain zero Wikipedia links (defect class: skovoroda_note_ocr_corrupt_quote_or_wikipedia_regression)', () => {
  const raw = readFileSync(join(root, 'entry.json'), 'utf8');
  expect(raw).not.toMatch(/wikipedia\.org/i);
  expect(raw).not.toContain('Потоп Зміни');
  expect(raw).toContain('«Потоп Зміин»');
  expect(raw).not.toContain('презирливого й утримуючого');
  expect(raw).toContain('проницающій и содержащій оное ум не виден');
  expect(raw).not.toContain('коли я був У твоєму віці');
  expect(raw).toContain('коли я був у твоєму віці');
  expect(raw).not.toContain('схожий(м)');
  expect(raw).not.toMatch(/zmist\.pl\.ua|ЗМІСТ/i);
  expect(raw).not.toContain('Пелагія');
  expect(raw).toContain('Пелагея');
  expect(raw).not.toContain('зворотньому');
  expect(raw).toContain('на зворотному шляху');
  expect(story.sourceIntro).toContain('староукраїнською книжною мовою доби бароко');
});

test('Hryhorii Skovoroda map includes Petersburg (1742–1744), removes false approximate flags and duplicate stops, and keeps Ivanivka label beside its pin (defect class: skovoroda_map_missing_petersburg_false_approx_or_duplicate_stops)', () => {
  const partIIStops = story.stops.filter((s) => s.paragraph >= 7 && s.paragraph <= 19);
  expect(partIIStops.map((s) => [s.town, s.date])).toEqual([
    ['Чорнухи', '1722?'],
    ['Київ', 'XVIII століття'],
    ['Глухів', '1742'],
    ['Москва', 'Грудень 1742'],
    ['Петербург', '1742–1744'],
    ['Токай', 'Дата непевна'],
    ['Відень', 'Дата непевна'],
  ]);
  const petersburgEarly = partIIStops.find((s) => s.town === 'Петербург')!;
  expect(petersburgEarly).toMatchObject({ pin: 14, map: 2, approx: false });

  // Only Huzhvynske has approximate coordinates per sources; Ostrohozk and Khotetove are exact.
  expect(story.stops.filter((s) => s.approx).map((s) => s.town)).toEqual(['Гужвинське']);
  expect(story.stops.find((s) => s.town === 'Острогозьк')?.approx).toBe(false);
  expect(story.stops.find((s) => s.town === 'Хотетове')?.approx).toBe(false);

  // No back-to-back Chornukhy, Babai, or Husynka duplicates, and no same-letter Ivanivka split.
  expect(story.stops.filter((s) => s.town === 'Чорнухи')).toHaveLength(1);
  expect(story.stops.filter((s) => s.town === 'Бабаї')).toHaveLength(1);
  expect(story.stops.some((s) => s.town === 'Іванівка' && s.date === 'Осінь 1790')).toBe(false);
  expect(story.maps[1]).toContain(
    '<g data-place="7" transform="translate(55 125)"><circle class="halo" r="11"></circle><circle class="pin" r="4"></circle><text x="9" y="-9" text-anchor="start">Іванівка</text></g>',
  );
});

test('Hryhorii Skovoroda exercises align card 3 heading, remove absent Zemborskyi, and verify all paragraph cross-references (defect class: skovoroda_exercises_heading_mismatch_or_broken_paragraph_refs)', async () => {
  const container = await AstroContainer.create();
  const html = await container.renderToString(PersonPage as any, { props: { story } });
  const doc = parseHtml(html).document;

  const card3Btn = doc.querySelector('button[aria-controls="svit-n2"]');
  expect(card3Btn?.textContent).not.toContain('Перед останньою дорогою');
  expect(card3Btn?.textContent).toContain('Відмови — від Переяслава до останньої дороги');
  expect(card3Btn?.textContent).toContain('1750-ті — 1794');

  const svitN0Text = doc.getElementById('svit-n0')?.textContent ?? '';
  expect(svitN0Text).not.toContain('Земборських');
  expect(svitN0Text).toContain('Сошальських');
  expect(svitN0Text).toContain('Андрія Ковалівського');

  const paragraphs = story.chapters.flatMap((c) => c.paragraphs);
  const validNums = new Set(paragraphs.map((p) => p.n));

  // Verify every #aN href and every "абзац(и) N" mention in exercises and ev2 resolves to 1..135.
  const refBlocks = [
    ...(story.exercises ?? []),
    ...(story.sources.find((s) => s.id === 'ev2')?.body ?? []),
  ];
  for (const block of refBlocks) {
    for (const m of block.matchAll(/#a(\d+)/g)) {
      expect(validNums.has(Number(m[1])), `dangling #a${m[1]}`).toBe(true);
    }
    for (const m of block.matchAll(/абзац(?:и)?\s+(\d+)(?:–(\d+))?/gi)) {
      expect(validNums.has(Number(m[1])), `invalid paragraph ref ${m[0]}`).toBe(true);
      if (m[2]) {
        expect(validNums.has(Number(m[2])), `invalid paragraph range end ${m[0]}`).toBe(true);
      }
    }
  }
});

test('Hryhorii Skovoroda includes прихо́дько glossary, philosophical prose anchors, grave survival note, and verified media recordings (defect class: skovoroda_missing_glossary_philosophy_grave_or_media_repairs)', () => {
  const prose = story.chapters
    .flatMap((c) => c.paragraphs)
    .map((p) => p.text.map((t) => (typeof t === 'string' ? t : t.label)).join(''))
    .join('\n');

  expect(prose).toContain('«сродній праці»');
  expect(prose).toContain('«De libertate»');
  expect(prose).toContain('«Бджола та Шершень»');
  expect(prose).toContain('соляний стовп');
  expect(prose).toContain('наклеп');
  expect(prose).toContain('Григорій вар Сава Сковорода, Даниїл Мейнгард');

  const prykhodko = story.glossary.find((g) => g.word === 'прихо\u0301дько');
  expect(prykhodko).toBeDefined();
  expect(prykhodko?.source).toContain('Українського мовно-інформаційного фонду');
  expect(story.glossary.find((g) => g.word === 'гаря\u0301чка')).toBeDefined();
  expect(story.glossary.find((g) => g.word === 'вісь')).toBeDefined();

  expect(story.visit.join('\n')).toContain('Сама могила вціліла.');
  expect(story.media).toBeDefined();
  expect(story.media!.filter((block) => block.includes('class="record"'))).toHaveLength(3);
  expect(story.media!.join('\n')).not.toMatch(/wikipedia\.org/i);
  const nakypiloRecord = story.media!.find((block) => block.includes('4O1ExsDgars'));
  expect(nakypiloRecord).toBeDefined();
  expect(nakypiloRecord).toContain('<small>Радіо «Накипіло»</small>');
  expect(nakypiloRecord).not.toContain('Парамоновим');
});
