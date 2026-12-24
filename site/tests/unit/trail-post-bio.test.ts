// @vitest-environment node
import { createHash } from 'node:crypto';
import { mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import sharp from 'sharp';
import { Window } from 'happy-dom';
import { afterAll, expect, test } from 'vitest';
import PersonPage, { getStaticPaths } from '../../src/pages/bio/[person].astro';
import {
  GET as getImage,
  getStaticPaths as imagePaths,
} from '../../src/pages/bio/[person]/[image]';
import {
  GET as getMarkdown,
  getStaticPaths as markdownPaths,
} from '../../src/pages/bio/[person].md';
import {
  catalog,
  imagesFor,
  loadPublished,
  placeInTime,
  yearsOf,
} from '../../src/trail-post/bio/catalog';
import { retired } from '../../src/data/bio/retired.mjs';
import people from '../../src/data/bio/people.json';
import series from '../../src/data/bio/series.json';
import schedule from '../../src/data/bio/timeline.json';
import original from '../../src/data/bio/entries/danylo-romanovych/entry.json';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const root = 'src/data/bio/entries/danylo-romanovych';
const story = storySchema.parse(original);
const textWindow = new Window();

afterAll(async () => {
  await textWindow.happyDOM.abort();
});

function plainText(html: string): string {
  textWindow.document.body.innerHTML = html;
  textWindow.document.body
    .querySelectorAll('script, style, template')
    .forEach((node) => node.remove());
  return textWindow.document.body.textContent ?? '';
}

function editorialLeaks(entry: { unknown: string }) {
  // Restore line boundaries escaped by JSON.stringify, including inside source notes.
  // A web address is not a marker: a publisher keeps its open books under “OPEN%20ACCESS”.
  const json = JSON.stringify(entry)
    .replace(/\\[nrt]/g, ' ')
    .replace(/href=\\"[^"]*"/g, '');
  const pipeline = json.match(/\b(?:OPEN|EVIDENCE|VERIFY|TODO|FIXME|X-Agent|AROUND)\b|<!--/g);
  const unknown = plainText(entry.unknown).replaceAll('\u00a0', ' ');
  // Joined sigla, zero-padded library locators and page citations. A year after У is a date.
  const numbered = unknown.match(
    /(?<![\p{L}\d])[А-ЯІЇЄҐ]{1,3}(?:\d+|\s+0\d{3}|,\s*с\.\s*\d+)(?![\p{L}\d])/gu,
  );
  // Bare source letters such as Б and М і Ц. Allow one-letter words and dotted initials.
  const bare = unknown.match(/(?<![\p{L}\d])[БГҐДКЛМНПРСТФХЦЧШЩЮ](?![\p{L}\d.’]|\s+ст\.)/gu);
  // В can be a preposition, but in “У В стоїть дата” it names a source.
  const cited = unknown.match(/(?<!\p{L})[УуВв]\s+[АВУ](?![\p{L}.])/gu);
  return [...(pipeline ?? []), ...(numbered ?? []), ...(bare ?? []), ...(cited ?? [])];
}

test('published biographies expose neither pipeline markers nor unexplained source codes before the legend', () => {
  for (const entry of loadPublished()) {
    expect(editorialLeaks(entry), entry.slug).toEqual([]);
  }
});

test('the biography guard catches leaked source notes and shorthand without rejecting dates or initials', () => {
  const leaked = { sources: [{ body: ['<p>Note\nOPEN.</p>'] }], unknown: '<p>А 0152</p>' };
  expect(editorialLeaks(leaked)).toEqual(['OPEN', 'А 0152']);
  const markers = ['EVIDENCE', 'VERIFY', 'TODO', 'FIXME', 'X-Agent', 'AROUND', '<!--'];
  const linked = '<a href="https://example.org/OPEN%20ACCESS/book.pdf">OPEN</a>';
  expect(editorialLeaks({ unknown: linked })).toEqual(['OPEN']);
  const nested = { chapters: [{ paragraphs: [{ text: markers }] }], unknown: '' };
  expect(editorialLeaks(nested)).toEqual(markers);
  for (const code of [
    'Ф93',
    'ІК 0579',
    'Л 0019',
    'Г, с. 180',
    'О2',
    'Р4',
    'Б',
    'М і Ц',
    'У В стоїть дата',
  ]) {
    expect(editorialLeaks({ unknown: code }), code).not.toEqual([]);
  }
  expect(
    editorialLeaks({
      unknown: 'У 1893 році. І. Я. Франко. У І ст. XIII століття. 1255 рік. У В. Стуса. П’ятка.',
    }),
  ).toEqual([]);
});

test('public theme cannot drift from the A1 day, night or no-script palette', () => {
  function tokens(path: string) {
    const source = readFileSync('src/trail-post/' + path, 'utf8');
    return Array.from(source.matchAll(/\[data-trail-post\][^{]*\{([^}]+)\}/g))
      .slice(0, 3)
      .map(([, body]) =>
        Object.fromEntries(
          [...body.matchAll(/(--(?:lu|tp)-[\w-]+):\s*([^;]+);/g)]
            .filter(([, key]) => !key.startsWith('--tp-a1-'))
            .map(([, key, value]) => [key, value]),
        ),
      );
  }
  const shell = tokens('shell/tokens.css');
  const a1 = tokens('frame/trail-post-a1.css');
  expect(shell).toHaveLength(3);
  expect(shell[0]['--tp-serif']).toContain('Georgia');
  expect(shell[1]['--lu-bg']).not.toEqual(shell[0]['--lu-bg']);
  expect(shell[0]).toEqual(a1[0]);
  expect(shell[1]).toEqual(a1[1]);
  expect(shell[2]).toEqual(shell[1]);
  expect(a1[2]).toMatchObject(shell[2]);
});

test('exercise SVGs without .lozenge cannot expand to column width', () => {
  const css = readFileSync('src/trail-post/shell/reader.css', 'utf8');
  const rule = css.match(/\.kind\s+svg\s*\{([^}]+)\}/)?.[1] ?? '';
  expect(rule).toMatch(/(?:^|;)\s*width:\s*24px;/);
  expect(rule).toMatch(/(?:^|;)\s*height:\s*24px;/);
  expect(rule).toMatch(/(?:^|;)\s*flex:\s*none;/);
});

test('missing, string-valued or retired publication flags cannot create person or image routes', () => {
  const temp = mkdtempSync(join(tmpdir(), 'bio-flags-'));
  try {
    const record = (slug: string, published: unknown) => {
      mkdirSync(join(temp, slug), { recursive: true });
      writeFileSync(join(temp, slug, 'entry.json'), JSON.stringify({ ...original, published }));
    };
    record('entry', false);
    expect(loadPublished(temp)).toEqual([]);
    for (const invalid of ['true', 1, undefined]) {
      record('entry', invalid);
      expect(() => loadPublished(temp)).toThrow(/published/);
    }
    record('entry', true);
    expect(loadPublished(temp).map((e) => e.slug)).toEqual(['entry']);
    record(retired[0], true);
    expect(() => loadPublished(temp)).toThrow(/retired/);
  } finally {
    rmSync(temp, { recursive: true });
  }
});

// The work grows with every life, so the usual five seconds are too short on a busy machine.
test('every public life keeps its page, its Markdown file and both sizes of every picture (defect class: bio_public_life_route_missing)', async () => {
  const container = await AstroContainer.create();
  // Each call reads and checks every life again, so they stay outside the loop.
  const [routes, exported, images] = [getStaticPaths(), markdownPaths(), imagePaths()];
  for (const life of catalog().entries) {
    const own = (path: { params: { person: string } }) => path.params.person === life.slug;
    const pages = routes.filter(own);
    const exports = exported.filter(own);
    expect([pages.length, exports.length], life.slug).toEqual([1, 1]);
    // What an address answers is this life, not the life of another address.
    const html = await container.renderToString(PersonPage as any, pages[0] as any);
    const text = plainText(html);
    const markdown = await (await getMarkdown(exports[0] as any)).text();
    const opening = life.chapters[0].paragraphs[0].text
      .map((part) => (typeof part === 'string' ? part : part.label))
      .join('');
    for (const passage of [life.title, opening]) {
      expect(text, life.slug).toContain(passage);
      expect(markdown, life.slug).toContain(passage);
    }
    // Spelled out here, so a picture lost inside imagesFor is noticed too.
    const expected = [life.opening, ...life.pictures].flatMap(({ file }) => [
      file + '.webp',
      file + '@2x.webp',
    ]);
    const served = images.filter(own);
    expect(
      served.map((path) => path.params.image),
      life.slug,
    ).toEqual(expected);
    // Each address answers with the bytes of its own file.
    for (const route of served) {
      const name = life.slug + '/' + route.params.image;
      const answer = await getImage(route as any);
      expect(answer.status, name).toBe(200);
      const file = readFileSync('src/data/bio/entries/' + name);
      expect(file.equals(await answer.bytes()), name).toBe(true);
    }
    // And the addresses a browser asks for from the page are those same files.
    const page = 'https://example.org/bio/' + life.slug + '/';
    const asked = [...html.matchAll(/<img [^>]*?src="([^"]*)" srcset="([^"]*) 1x, ([^"]*) 2x"/g)];
    expect(
      asked.map(([, ...urls]) => urls.map((url) => new URL(url, page).href)),
      life.slug,
    ).toEqual(
      [life.opening, ...life.pictures].map(({ file }) =>
        ['.webp', '.webp', '@2x.webp'].map((size) => page + file + size),
      ),
    );
  }
}, 30_000);

test('biography text, source links and dictionary indices survive conversion of the approved story', () => {
  validateReferences(story);
  const paragraphs = story.chapters.flatMap((c) => c.paragraphs);
  const prose = paragraphs.map((p) =>
    p.text.map((t) => (typeof t === 'string' ? t : t.label)).join(''),
  );
  // From the approved page, in document order, with no whitespace normalization.
  // JSON.stringify([...document.querySelectorAll('.par p')].map(p => p.textContent))
  expect(createHash('sha256').update(JSON.stringify(prose)).digest('hex')).toBe(
    '9d3a0ae4d985f04e50019579268325ba359e55f52ee7d5d0a87bbf302d41dfd2',
  );
  expect(paragraphs).toHaveLength(88);
  expect(story.glossary).toHaveLength(22);
  expect(story.stops).toHaveLength(45);
  for (const stop of story.stops) {
    if (stop.pin >= 0) expect(story.maps[stop.map]).toContain(`data-place="${stop.pin}"`);
  }
  expect(() => validateReferences({ ...story, glossary: [] })).toThrow(/Missing word/);
  expect(() =>
    validateReferences({ ...story, years: [{ ...story.years[0], paragraph: 999 }] }),
  ).toThrow(/story target/);
  expect(() => validateReferences({ ...story, stops: story.stops.slice(1) })).toThrow(
    /map sequence/,
  );
});

test('photographs retain both display densities and their licence with no oversized originals', async () => {
  const files = imagesFor({ ...story, slug: 'test', published: true, person: 10 });
  expect(files).toHaveLength(8);
  for (const [i, picture] of [story.opening, ...story.pictures].entries()) {
    expect(picture.credit).toContain(
      i === 0 ? 'Суспільне надбання (PD-US-expired)' : 'CC BY-SA 4.0',
    );
    for (const scale of [1, 2]) {
      const file = files[2 * i + scale - 1];
      expect(await sharp(join(root, file)).metadata()).toMatchObject({
        format: 'webp',
        width: scale * picture.width,
        height: scale * picture.height,
      });
    }
  }
});

test('catalog names exclude Latin transcriptions even outside the timeline', () => {
  expect(people.filter(({ name }) => /\p{Script=Latin}/u.test(name))).toEqual([]);
});

test('every person in the plan has checked years and a place in time (defect class: person_without_stage_or_years)', () => {
  const everyone = people.map(({ n }) => ({ person: n }));
  const placed = placeInTime(people, schedule, everyone);
  expect(placed.map(({ entry }) => entry.person)).toEqual(people.map(({ n }) => n));
  for (const { from, to, years } of placed) {
    expect(from, years).toBeGreaterThan(800);
    expect(to, years).toBeGreaterThanOrEqual(from);
  }
});

test('year labels give the years a reader can search by (defect class: approximate_or_living_dates_misread)', () => {
  expect(yearsOf('бл. 1201–1264')).toEqual({ from: 1201, to: 1264 });
  expect(yearsOf('?–972')).toEqual({ from: 972, to: 972 });
  expect(yearsOf('?–1733', ['1702', '24 листопада 1708', '1990'])).toEqual({
    from: 1702,
    to: 1733,
  });
  expect(yearsOf('бл. 1740–?', ['1768', '1927'])).toEqual({ from: 1740, to: 1768 });
  expect(yearsOf('нар. 1930')).toEqual({ from: 1930, to: new Date().getFullYear() });
  expect(() => yearsOf('невідомо')).toThrow(/No year/);
});

test('unverified dates, partial lists, duplicate IDs and unknown stages stop the build (defect class: unchecked_date_or_missing_person_published)', () => {
  const { dates } = schedule;
  const place = (rows: unknown[]) => placeInTime(people, { dates: rows }, [{ person: 10 }]);
  expect(place(dates)).toEqual([
    { entry: { person: 10 }, years: 'бл. 1201–1264', stage: 'danylo', from: 1201, to: 1264 },
  ]);
  expect(() => place(dates.slice(1))).toThrow(/exactly once/);
  expect(() => place([dates[1], ...dates.slice(1)])).toThrow(/exactly once/);
  const twice = [people[1], ...people.slice(1)];
  expect(() => placeInTime(twice, { dates }, [{ person: 10 }])).toThrow(/exactly once/);
  for (const invalid of [
    { checked: false },
    { years: '' },
    { years: 'невідомо' },
    { source: 'no source' },
    { stage: 'no-such-stage' },
  ])
    expect(() => place([{ ...dates[0], ...invalid }, ...dates.slice(1)])).toThrow();
});

test('published readers always lead to the next published title and route in series order', () => {
  const temp = mkdtempSync(join(tmpdir(), 'bio-series-'));
  const record = (person: number, published = true) => {
    const folder = join(temp, 'life-' + person);
    mkdirSync(folder, { recursive: true });
    writeFileSync(
      join(folder, 'entry.json'),
      JSON.stringify({
        ...original,
        published,
        person,
        title: 'Life ' + person,
      }),
    );
  };
  const check = (entries: ReturnType<typeof loadPublished>, expected: number[]) => {
    expect(entries.map((e) => e.person)).toEqual(expected);
    entries.forEach((entry, i) => {
      const after = entries[i + 1];
      if (!after) expect(entry.next).toBeUndefined();
      else {
        expect(entry.next?.title).toBe(after.title);
        expect(entry.next?.href).toBe('/bio/' + after.slug + '/');
        if (entry.person === 10 && after.person === 55) {
          expect(createHash('sha256').update(JSON.stringify(entry.next?.body)).digest('hex')).toBe(
            'c0e4c23f5f5e35261d222d6c7564b2270a20105dd6bbbfcadc4a02a88168fb17',
          );
        } else expect(entry.next?.body).toBeUndefined();
      }
    });
  };
  try {
    const published = readdirSync('src/data/bio/entries')
      .map((slug) =>
        JSON.parse(readFileSync(join('src/data/bio/entries', slug, 'entry.json'), 'utf8')),
      )
      .filter((e) => e.published)
      .map((e) => e.person);
    check(
      catalog().entries,
      series.order.filter((id) => published.includes(id)),
    );
    record(10);
    record(76);
    check(loadPublished(temp), [10, 76]);
    record(55);
    check(loadPublished(temp), [10, 55, 76]);
    const reorder = (order: number[]) => loadPublished(temp, { ...series, order });
    check(reorder([55, 10, 76]), [55, 10, 76]);
    check(reorder([10, 76, 55]), [10, 76, 55]);
    record(76, false);
    check(reorder([10, 76, 55]), [10, 55]);
    record(55, false);
    check(loadPublished(temp), [10]);
    expect(() => reorder([55])).toThrow(/life-10.*10.*series/);
    expect(() => reorder([10, 10])).toThrow(/Duplicate.*series/);
  } finally {
    rmSync(temp, { recursive: true });
  }
});

test('rendered biography HTML orders post-story sections and #index links in CTO-approved sequence with #sources last (defect class: bio_html_post_story_section_or_index_order_drift)', async () => {
  const container = await AstroContainer.create();
  const routes = getStaticPaths();
  expect(routes.length).toBeGreaterThan(0);

  for (const route of routes) {
    const story = route.props.story;
    const html = await container.renderToString(PersonPage as any, { props: route.props });
    const win = new Window();
    try {
      win.document.write(html);
      const doc = win.document;

      const expectedSelectors = [
        ...(story.afterword ? [`#${story.afterword.id}`] : []),
        '#years',
        '#family',
        ...(story.world?.length ? ['#world'] : []),
        '#witness',
        '#open',
        '#now',
        ...(story.media?.length ? ['#media'] : []),
        ...(story.reading?.length ? ['#reading'] : []),
        '.sentence',
        ...(story.exercises?.length ? ['#practice'] : []),
        ...(story.next ? ['#next'] : []),
        '#sources',
      ];
      const nodes = expectedSelectors.map((selector) => {
        const el = doc.querySelector(selector);
        expect(el, `${story.slug} missing ${selector}`).not.toBeNull();
        return el!;
      });
      for (let i = 1; i < nodes.length; i++) {
        const pos = nodes[i - 1].compareDocumentPosition(nodes[i]);
        expect(
          Boolean(pos & 4),
          `${story.slug}: expected ${expectedSelectors[i - 1]} before ${expectedSelectors[i]}`,
        ).toBe(true);
      }

      const indexHrefs = [...doc.querySelectorAll('#index .links a')]
        .map((a) => a.getAttribute('href'))
        .filter((href) => href && !href.startsWith('#ch'));
      const expectedIndexHrefs = [
        ...(story.afterword ? [`#${story.afterword.id}`] : []),
        '#years',
        '#family',
        ...(story.world?.length ? ['#world'] : []),
        '#witness',
        '#now',
        ...(story.media?.length ? ['#media'] : []),
        ...(story.reading?.length ? ['#reading'] : []),
        ...(story.exercises?.length ? ['#practice'] : []),
        ...(story.next ? [story.next.href] : []),
        '#sources',
      ];
      expect(indexHrefs, `${story.slug} #index link order`).toEqual(expectedIndexHrefs);

      const toolHrefs = [...doc.querySelectorAll('.mast .tools > a')].map((a) =>
        a.getAttribute('href'),
      );
      expect(toolHrefs, `${story.slug} masthead tools`).toEqual(['#years', '#family', '#sources']);
    } finally {
      await win.happyDOM.abort();
    }
  }
});

test('Passage binds opening and trailing punctuation to glossary word buttons without altering button text or data-word (defect class: bio_glossary_word_punctuation_detached)', async () => {
  const container = await AstroContainer.create();
  const routes = getStaticPaths();

  for (const [slug, parId, expectedWord, expectedBound, expectedHead, expectedTail] of [
    ['ivan-sirko', 'a79', 'гетьмана', 'гетьмана,', null, null],
    ['vasyl-stus', 'a40', 'трутнів', 'трутнів.', null, null],
    ['vasyl-stus', 'a58', 'вахти', 'вахти,', null, null],
    ['danylo-romanovych', 'a50', 'Рать', '«Рать', null, null],
    ['olena-stepaniv', 'a173', 'Хорунжий', '«Хорунжий', null, null],
    [
      'ivan-franko',
      'a87',
      'Накладом Ольги Франко',
      '«Накладом Ольги Франко».',
      'Накладом',
      'Франко',
    ],
  ] as const) {
    const route = routes.find((r) => r.params.person === slug);
    expect(route, `missing route for ${slug}`).toBeDefined();
    const html = await container.renderToString(PersonPage as any, { props: route!.props });
    const win = new Window();
    try {
      win.document.write(html);
      const par = win.document.getElementById(parId)!;
      expect(par, `${slug} #${parId}`).not.toBeNull();
      const bound = [...par.querySelectorAll('.word-bound')].find(
        (el) => el.textContent === expectedBound,
      );
      expect(bound, `${slug} #${parId} .word-bound for ${expectedBound}`).toBeDefined();
      const button = bound!.querySelector('button.word');
      expect(button?.textContent).toBe(expectedWord);
      expect(button?.getAttribute('data-word')).toMatch(/^\d+$/);
      if (expectedHead || expectedTail) {
        expect(bound!.classList.contains('word-bound-wrap')).toBe(true);
        if (expectedHead) {
          expect(button?.querySelector('.word-head')?.textContent).toBe(expectedHead);
        }
        if (expectedTail) {
          expect(button?.querySelector('.word-tail')?.textContent).toBe(expectedTail);
        }
      } else {
        expect(bound!.classList.contains('word-bound-wrap')).toBe(false);
      }
    } finally {
      await win.happyDOM.abort();
    }
  }
});

test('rendered #sources disclosure avoids consecutive duplicate «Джерела» summary headings while preserving #ev0 and anchors (defect class: bio_sources_duplicate_consecutive_heading)', async () => {
  const container = await AstroContainer.create();
  const routes = getStaticPaths();

  for (const route of routes) {
    const html = await container.renderToString(PersonPage as any, { props: route.props });
    const win = new Window();
    try {
      win.document.write(html);
      const doc = win.document;
      const outer = doc.querySelector('#sources > summary')?.textContent?.trim();
      expect(outer, route.params.person).toBe('Джерела');
      const childSummaries = [
        ...doc.querySelectorAll('#sources > .inside > details > summary'),
      ].map((el) => el.textContent?.trim());
      expect(childSummaries.length, route.params.person).toBeGreaterThan(0);
      expect(childSummaries[0], `${route.params.person} first child summary`).not.toBe(outer);
      expect(doc.getElementById('ev0'), `${route.params.person} #ev0 preserved`).not.toBeNull();
    } finally {
      await win.happyDOM.abort();
    }
  }
});

test('FamilyTree visually distinguishes the main biography figure and separates spouse connectors from child branches (defect class: bio_family_tree_conflates_spouses_siblings_or_omits_subject)', async () => {
  const container = await AstroContainer.create();
  const routes = getStaticPaths();

  for (const [slug, expectedSelf, expectedSpouse, expectedChildren, expectedShare] of [
    ['danylo-romanovych', 'Данило', 'Дружини', ['Сини', 'Дочки'], '0.75'],
    [
      'ivan-sirko',
      'Іван Сірко',
      'Софія Сірчиха',
      ['Петро й Роман Сірченки', 'Дві дочки Сірка'],
      '0.5',
    ],
  ] as const) {
    const route = routes.find((r) => r.params.person === slug);
    expect(route, `missing route for ${slug}`).toBeDefined();
    const html = await container.renderToString(PersonPage as any, { props: route!.props });
    const win = new Window();
    try {
      win.document.write(html);
      const doc = win.document;
      const beside = doc.querySelector('#family .tree [data-gen="beside"]');
      expect(beside?.getAttribute('style'), `${slug} --kin-share`).toContain(
        `--kin-share: ${expectedShare}`,
      );
      const selfNode = doc.querySelector('#family .tree [data-self="true"]');
      expect(selfNode?.textContent?.trim(), `${slug} self node`).toBe(expectedSelf);
      const spouseBranch = doc.querySelector('#family .tree [data-relation="spouse"]');
      expect(spouseBranch?.querySelector('.spouse-link'), `${slug} spouse link`).not.toBeNull();
      expect(
        spouseBranch?.querySelector('.spouse-link .descent-stem'),
        `${slug} descent stem anchored on marriage bar`,
      ).not.toBeNull();
      expect(spouseBranch?.textContent?.trim(), `${slug} spouse node`).toBe(expectedSpouse);
      const childNodes = [...doc.querySelectorAll('#family .tree [data-gen="after"] a')].map((a) =>
        a.textContent?.trim(),
      );
      expect(childNodes, `${slug} children`).toEqual([...expectedChildren]);
    } finally {
      await win.happyDOM.abort();
    }
  }
});

test('reader.css keeps .inside prose spacing at low specificity, bounds .word-bound-wrap to 100% width, and preserves natural landscape aspect ratios in mixed portrait pairs (defect classes: bio_inside_prose_margin_clobbers_practice_components, bio_word_bound_wrap_overflows_narrow_viewport_at_large_font, bio_mixed_relics_pair_crops_landscape_image)', () => {
  const css = readFileSync('src/trail-post/shell/reader.css', 'utf8');
  expect(css).toMatch(/:where\(\.inside\)\s+p\s*\{/);
  expect(css).toMatch(/:where\(\.inside\)\s+ul\s*\{/);
  expect(css).not.toMatch(/^\s*\.inside\s+[pu]l?\s*\{/m);
  const wordBoundWrapRule = css.match(/\.word-bound-wrap\s*\{([^}]+)\}/)?.[1] ?? '';
  expect(wordBoundWrapRule).toMatch(/display:\s*inline-flex;/);
  expect(wordBoundWrapRule).toMatch(/max-width:\s*100%;/);
  const mixedLandscapeRule =
    css.match(
      /\.relics:has\(\.real\.portrait\)\s+\.real:not\(:first-child:nth-last-child\(odd\)\):not\(\.portrait\)\s+img\s*\{([^}]+)\}/,
    )?.[1] ?? '';
  expect(mixedLandscapeRule).toMatch(/aspect-ratio:\s*auto;/);
  expect(mixedLandscapeRule).not.toMatch(/aspect-ratio:\s*4\s*\/\s*3/);
});
