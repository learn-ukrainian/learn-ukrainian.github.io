// @vitest-environment node
import { createHash } from 'node:crypto';
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import sharp from 'sharp';
import { afterAll, expect, test } from 'vitest';
import PersonPage, { getStaticPaths } from '../../src/pages/bio/[person].astro';
import { catalog, imagesFor } from '../../src/trail-post/bio/catalog';
import { renderBiographyMarkdown } from '../../src/trail-post/bio/markdown';
import people from '../../src/data/bio/people.json';
import series from '../../src/data/bio/series.json';
import original from '../../src/data/bio/entries/vasyl-stus/entry.json';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const root = 'src/data/bio/entries/vasyl-stus';
const story = storySchema.parse(original);
const windows: Window[] = [];

function parseHtml(html: string) {
  const window = new Window();
  windows.push(window);
  window.document.write(html);
  return window.document;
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

function collectStrings(value: unknown): string[] {
  if (typeof value === 'string') return [value];
  if (Array.isArray(value)) return value.flatMap(collectStrings);
  if (value !== null && typeof value === 'object') {
    return Object.values(value).flatMap(collectStrings);
  }
  return [];
}

function isUkrainianWikipediaUrl(rawUrl: string): boolean {
  if (!URL.canParse(rawUrl, 'https://example.invalid')) return false;
  const host = new URL(rawUrl, 'https://example.invalid').hostname.toLowerCase();
  return host === 'uk.wikipedia.org' || host.endsWith('.uk.wikipedia.org');
}

afterAll(async () => {
  await Promise.all(windows.map((window) => window.happyDOM.abort()));
});

test('published Vasyl Stus biography stays in the catalog at person 165 with route /bio/vasyl-stus/ (defect class: stus_missing_from_published_catalog_or_route_drift)', () => {
  expect(original.published).toBe(true);
  expect(original.person).toBe(165);
  expect(series.order).toContain(165);
  expect(people).toContainEqual({ n: 165, name: 'Василь Стус' });

  const { entries } = catalog();
  const stus = entries.find((entry) => entry.person === 165);
  expect(stus).toBeDefined();
  expect(stus).toMatchObject({
    person: 165,
    slug: 'vasyl-stus',
    title: 'Василь Стус',
  });
  expect('/bio/' + stus!.slug + '/').toBe('/bio/vasyl-stus/');
  expect(getStaticPaths().map((route) => route.params.person)).toContain('vasyl-stus');
});

test('Danylo closing link names the next published biography in series order with no stray pair passage (defect class: closing_link_targets_wrong_or_unpublished_biography)', async () => {
  // Independent oracle from raw entry files and series.json (not derived from getStaticPaths).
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
  const danyloOrderIndex = orderedPublished.findIndex(
    (entry) => entry.slug === 'danylo-romanovych',
  );
  expect(danyloOrderIndex).toBeGreaterThan(-1);
  const expectedNext = orderedPublished[danyloOrderIndex + 1];
  expect(expectedNext).toBeDefined();
  const expectedHref = '/bio/' + expectedNext.slug + '/';
  const expectedLabel = 'Далі — ' + expectedNext.title;
  const expectedPassage = series.passages.find(
    (passage) => passage.from === 10 && passage.to === expectedNext.person,
  );

  const routes = getStaticPaths();
  const danyloRoute = routes.find((route) => route.params.person === 'danylo-romanovych');
  expect(danyloRoute).toBeDefined();

  const container = await AstroContainer.create();
  const danyloHtml = await container.renderToString(PersonPage as any, {
    props: danyloRoute!.props,
  });
  const doc = parseHtml(danyloHtml);

  const closingLink = doc.querySelector('.notes > h2#next a');
  expect(closingLink?.textContent?.trim()).toBe(expectedLabel);
  expect(closingLink?.getAttribute('href')).toBe(expectedHref);
  // Traverse following sibling <p> elements directly (happy-dom's `~` combinator only returns the first sibling).
  const nextParagraphs: string[] = [];
  for (
    let el = doc.querySelector('.notes > h2#next')?.nextElementSibling;
    el;
    el = el.nextElementSibling
  ) {
    if (el.tagName === 'P') nextParagraphs.push(el.textContent?.trim() ?? '');
  }
  expect(nextParagraphs).toHaveLength(expectedPassage ? expectedPassage.body.length : 0);

  const contentsLinks = [...doc.querySelectorAll('#index a[href^="/bio/"]')];
  expect(contentsLinks).toHaveLength(1);
  expect(contentsLinks[0].textContent?.trim()).toBe(expectedLabel);
  expect(contentsLinks[0].getAttribute('href')).toBe(expectedHref);
});

test('Vasyl Stus story prose, verse structure, evidence links and glossary indices cannot drift from the approved text (defect class: stus_story_prose_or_structure_drift)', () => {
  validateReferences(story);
  const paragraphs = story.chapters.flatMap((chapter) => chapter.paragraphs);
  const prose = paragraphs.map((paragraph) =>
    paragraph.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''),
  );
  // SHA-256 of JSON.stringify of all 119 approved story paragraphs (with \n line breaks on the 4 verse blocks).
  // Updated from ec141799… for round-2 review fixes (#14149, PR #14202): ¶16 drops duplicate 1965 wedding sentence
  // (kept at ¶27), ¶31 tightens publisher refusal to e28's wording, ¶60 grounds Palimpsesty work in e48 and e39;
  // all 4 authentic Stus verses remain 100% verbatim at [26, 40, 47, 58].
  expect(createHash('sha256').update(JSON.stringify(prose)).digest('hex')).toBe(
    'f0b30270b6f787fbe041a1c099b848afb2f46b336c12c8cd1bf3eef218fe4190',
  );
  expect(story.chapters).toHaveLength(11);
  expect(paragraphs).toHaveLength(119);
  expect(paragraphs.filter((paragraph) => paragraph.verse).map((paragraph) => paragraph.n)).toEqual(
    [26, 40, 47, 58],
  );
  expect(story.glossary).toHaveLength(18);
  expect(story.glossary.find((entry) => entry.word === 'ва\u0301хта')).toEqual({
    word: 'ва\u0301хта',
    meaning: 'Прохідна табору.',
    source: 'Ярослав Гомза, «Спогади»',
  });
  expect(story.stops).toHaveLength(17);
  expect(story.years).toHaveLength(17);
  expect(story.years.at(-1)?.date).toBe('1990');
  expect(story.years.at(-1)?.paragraph).toBeUndefined();
  expect(story.years.at(-1)?.link).toBeUndefined();
  expect(story.family.list).toHaveLength(7);
  expect(story.world).toHaveLength(3);
  expect(story.media).toHaveLength(3);
  expect(story.reading).toHaveLength(1);
  expect(story.witness).toHaveLength(7);
  expect(story.sources).toHaveLength(11);
  expect(story.era).toBe('madder');
});

test('Stus notes have no numbering gaps, misplaced clarifications or broken nested quotations (defect class: stus_notes_numbering_or_nested_quote_corruption)', async () => {
  const route = getStaticPaths().find(({ params }) => params.person === 'vasyl-stus')!;
  const container = await AstroContainer.create();
  const doc = parseHtml(await container.renderToString(PersonPage, { props: route.props }));
  const notes = (section: string) =>
    [...doc.querySelectorAll(`#${section} p[id]`)].map((note) => [
      note.id,
      note.querySelector('strong')?.textContent,
    ]);
  expect(notes('ev1')).toEqual(Array.from({ length: 93 }, (_, i) => [`e${i + 1}`, `${i + 1}.`]));
  expect(doc.querySelector('#ev8')).toBeNull();
  expect(doc.querySelector('#sources')?.textContent).not.toMatch(
    /\b(?:22|29|44|66|69|82|87|88)[aа]\./u,
  );
  expect(doc.querySelector('#ev1 blockquote')).toBeNull();
  for (const block of doc.querySelectorAll('#sources p, #sources td')) {
    // A complete excerpt may contain quoted words, but never a second pair of guillemets.
    const outside = block.textContent.replace(/«(?:[^«»„“”"]|„[^«»„“”"]+“)+»/gu, '');
    expect(outside, block.id).not.toMatch(/[«»„“”]/u);
  }
  expect(doc.querySelector('#e10')?.textContent).toContain('«Не одлюби свою тривогу ранню» · ЕСУ');
});

test('Stus HTML and Markdown do not leak editorial labels, source codes, record IDs or file names (defect class: stus_pipeline_note_or_store_id_leak)', async () => {
  const route = getStaticPaths().find(({ params }) => params.person === 'vasyl-stus')!;
  const container = await AstroContainer.create();
  const doc = parseHtml(await container.renderToString(PersonPage, { props: route.props }));
  // Keep table cells and paragraphs separate even where Astro emits adjacent tags.
  for (const block of doc.querySelectorAll('p, li, th, td, summary, h2, h3')) {
    block.before('\n');
    block.after('\n');
  }
  const markdown = renderBiographyMarkdown(route.props.story);

  function leaks(rendered: string) {
    // Link destinations can contain filenames. Check the visible labels, outside quotations.
    const text = rendered
      .replace(/\]\(https?:\/\/\S+\)/g, ']')
      .replace(/«(?:[^«»\n]|«[^«»\n]*»)*»|“[^”\n]*”|"[^"\n]*"/g, '…')
      .replaceAll('|', '\n')
      .replace(/[*`]/g, '');
    const labels =
      /(?<!\p{L})(?:[Дд]оказ(?:и|у|і|ів|ах)?\s+\d+|[ЗДРМЦ]\d+)(?!\p{L})|^[ \t]*(?:Докази[ \t]*$|Л\.(?![ \t]*\p{Lu}))/gmu;
    // Allow initials, page numbers, in-word apostrophes and the conjunction in "А, втім".
    // А, В, І, О and У are also ordinary words.
    const codes =
      /(?<![\p{L}\d])(?!А,[ \t]+\p{Ll})(?:УП|[БДМСНГШП]|[АВІОУ](?=[,.]|[ \t]+(?:0\d{3}|—|і |та |підтверджує|дає)|[ \t]*$))(?![\p{L}\d]|['’]\p{L}|\.[ \t]*[\p{Lu}\d])/gmu;
    const records =
      /[a-f0-9]{8}_c\d+|\d+-klas-[\w-]+|ukrlib-[\w-]+|[\w.-]+\.pdf|запис\s+\d{6,}|(?<!\d)0\d{3}(?!\d)|[Бб]ібліотечні записи/gu;
    const editing =
      /[Вв]ідкрито звичайну сторінку|повторно відкрит|наданою архівною копією|в оповіді скорочено|епізод перенесено/gu;
    return [labels, codes, records, editing].flatMap((pattern) =>
      Array.from(text.matchAll(pattern), (match) => match[0].trim()),
    );
  }

  expect(leaks('В. Овсієнко, ч. 1, п. 6, 1985 р. С. 5. «А 0378, Б, Доказ 3»')).toEqual([]);
  expect(leaks('П’ять років. Б’ють у дзвін. М’яч. А, втім, ні.')).toEqual([]);
  expect(leaks("П'ять років. Б'ють у дзвін. М'яч.")).toEqual([]);
  expect(leaks('А, Б, УП.')).toEqual(['А', 'Б', 'УП']);
  expect(leaks('| Рік | Докази |\n**З8.** Б, Д, А 0378.')).toEqual([
    'Докази',
    'З8',
    'Б',
    'Д',
    'А',
    '0378',
  ]);
  for (const [format, text] of Object.entries({ html: doc.body.textContent, markdown })) {
    expect(text).toContain('Основні джерела');
    expect.soft(leaks(text), format).toEqual([]);
  }
});

test('Stus «Після розповіді» provides three open Danylo-model stops with resolved anchors, no recall reveal, and an accurate memo-vs-eyewitness distinction (defect class: stus_after_story_recall_reveal_or_memo_misrepresentation)', async () => {
  expect(story.exercises).toHaveLength(6);
  const route = getStaticPaths().find(({ params }) => params.person === 'vasyl-stus')!;
  const container = await AstroContainer.create();
  const doc = parseHtml(await container.renderToString(PersonPage, { props: route.props }));
  const exRoot = doc.querySelector('.exercises');
  expect(exRoot).not.toBeNull();
  expect(exRoot!.querySelector('p.lede')?.textContent).toContain('Правильних відповідей тут немає');
  expect(exRoot!.querySelector('nav[aria-label="Три зупинки"]')).not.toBeNull();
  const sections = [...exRoot!.querySelectorAll('section[id]')];
  expect(sections.map((section) => section.id)).toEqual(['kuchyno', 'kino', 'dvoie']);
  expect(exRoot!.querySelector('footer')).not.toBeNull();
  for (const link of exRoot!.querySelectorAll('a[href^="#"]')) {
    const targetId = link.getAttribute('href')!.slice(1);
    expect(doc.getElementById(targetId), `dangling anchor #${targetId}`).not.toBeNull();
  }

  for (const control of exRoot!.querySelectorAll('[aria-controls]')) {
    const targetId = control.getAttribute('aria-controls')!;
    expect(doc.getElementById(targetId), `dangling aria-controls #${targetId}`).not.toBeNull();
  }

  // AC-01 regression (defect class: stus_after_story_answer_or_reveal_panel): the entire
  // «Після розповіді» section (all three stops, not only Stop 2) must stay open interpretive
  // reflection with zero data-reveal toggles, zero .answer panels, and zero [data-choices]
  // click-to-reveal answer groups.
  expect(exRoot!.querySelectorAll('[data-reveal], .answer, [data-choices]')).toHaveLength(0);
  expect(story.exercises!.join('\n')).not.toMatch(
    /\bdata-reveal\b|\bdata-choices\b|\bclass="[^"]*\banswer\b/i,
  );

  const kino = exRoot!.querySelector('section#kino');
  expect(kino).not.toBeNull();
  expect(kino!.querySelector('p.coda')?.textContent).toContain(
    'систематичне порушення норм поведінки',
  );

  // F2 regression (defect class: stus_stop2_memo_omission_misrepresentation): Stop 2 must reflect
  // that Stus's 7 September 1965 memo recounts his intervention and summarizes what he said,
  // contrasting that with Kotsiubynska's eyewitness account of how he spoke and reacted in the hall.
  const memoNote = kino!.querySelector('#c-n0')?.textContent ?? '';
  const eyewitnessNote = kino!.querySelector('#c-n1')?.textContent ?? '';
  expect(memoNote).not.toMatch(/про власні вигуки[^.]*не йдеться/i);
  expect(memoNote).toContain('виступив у залі');
  expect(memoNote).toContain('переказує зміст сказаного');
  expect(eyewitnessNote).toContain('як саме він говорив');
  expect(eyewitnessNote).toContain('тремтів');

  // Stop 3 (#dvoie) regression (defect class: stus_stop3_answer_panel_regression): Stop 3 pairs
  // the two-period tabs with open [data-pick="d"] reflection cards and notes (zero .answer panels).
  const dvoie = exRoot!.querySelector('section#dvoie');
  expect(dvoie).not.toBeNull();
  expect(dvoie!.querySelectorAll('[data-tabs] [role="tab"]')).toHaveLength(2);
  expect(dvoie!.querySelectorAll('[data-pick="d"] .card')).toHaveLength(3);
  expect(dvoie!.querySelectorAll('[data-pick="d"] .note')).toHaveLength(3);
  expect(dvoie!.querySelector('#d-after')).not.toBeNull();
  expect(dvoie!.querySelector('p.coda')?.textContent).toContain('«Це тато»');
});

test('Stus header duration, ULIF glossary stresses, map approx flags, and authoritative non-Wikipedia sources meet the series bar (defect class: stus_series_metadata_or_source_regression)', () => {
  // AC-04: reading time in duration
  expect(story.duration).toMatch(/^\d+ частин · ≈ \d+ хв читання$/);

  // AC-04: all 18 glossary headwords carry ULIF-verified U+0301 stress in exact text order (ва́хта between бла́говість and клопота́ння)
  expect(story.glossary.map((item) => item.word)).toEqual([
    'навшпи\u0301ньки',
    'ке\u0301лія',
    'сльота\u0301вий',
    'оббрі\u0301хувати',
    'склепи\u0301ти',
    'тру\u0301тень',
    'окра\u0301сти',
    'засла\u0301ння',
    'бла\u0301говість',
    'ва\u0301хта',
    'напризволя\u0301ще',
    'клопота\u0301ння',
    'дисиде\u0301нт',
    'натруди\u0301ти',
    'на\u0301ри',
    'стри\u0301жень',
    'домови\u0301на',
    'ві\u0301ко',
  ]);

  // AC-04: named towns/cities use approx: false; only regional pins (Мордовія, Колима) use approx: true
  const approxTowns = new Set(story.stops.filter((stop) => stop.approx).map((stop) => stop.town));
  const exactTowns = new Set(story.stops.filter((stop) => !stop.approx).map((stop) => stop.town));
  expect([...approxTowns].sort()).toEqual(['Колима', 'Мордовія']);
  expect(exactTowns.size).toBeGreaterThanOrEqual(9);
  expect(story.stops.filter((stop) => stop.approx)).toHaveLength(3);
  expect(story.stops.filter((stop) => !stop.approx)).toHaveLength(14);

  // AC-02 & AC-04: zero uk.wikipedia.org links and zero spaced en dashes used as dashes in prose/sources/exercises
  for (const value of collectStrings(original)) {
    for (const rawUrl of value.match(/(?:https?:)?\/\/[^\s"'<>)]+/gi) ?? []) {
      expect(isUkrainianWikipediaUrl(rawUrl), rawUrl).toBe(false);
    }
    if (value.includes('<')) {
      textWindow.document.body.innerHTML = value;
      for (const anchor of textWindow.document.body.querySelectorAll('a[href]')) {
        const href = anchor.getAttribute('href') ?? '';
        expect(isUkrainianWikipediaUrl(href), href).toBe(false);
      }
    }
  }
  const proseTexts = story.chapters.flatMap((ch) =>
    ch.paragraphs.map((p) =>
      p.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''),
    ),
  );
  for (const text of proseTexts) {
    expect(text).not.toContain(' – ');
    expect(text).not.toMatch(/[!?…]»\./);
  }
  for (const section of story.sources) {
    for (const block of section.body) {
      const visible = plainText(block);
      expect(visible, section.id).not.toContain(' – ');
      expect(visible, section.id).not.toMatch(/[\u0400-\u04ff]['`][\u0400-\u04ff]/);
    }
  }
});

test('Stus post-story note uses plural «примітки 42» and main «Звідки ми це знаємо» covers 1990 rehabilitation in HTML and Markdown (defect class: bio_stus_reader_microfixes)', async () => {
  const route = getStaticPaths().find(({ params }) => params.person === 'vasyl-stus')!;
  const container = await AstroContainer.create();
  const doc = parseHtml(await container.renderToString(PersonPage, { props: route.props }));
  const markdown = renderBiographyMarkdown(route.props.story);

  // (a) Plural «примітки 44» before multiple note numbers in post-story source note (#ev9) without -а suffixes
  const ev9Text = doc.querySelector('#ev9')?.textContent ?? '';
  expect(ev9Text).toContain('примітки 44, 55, 71, 77 і 90');
  expect(ev9Text).not.toContain('примітка 44, 55');
  expect(markdown).toContain('примітки 44, 55, 71, 77 і 90');
  expect(markdown).not.toContain('примітка 44, 55');

  // (b) Main «Звідки ми це знаємо» (witness) covers rehabilitation & 1990 Верховний Суд УРСР rulings
  const witnessParagraphs: string[] = [];
  for (
    let el = doc.querySelector('h2#witness')?.nextElementSibling;
    el && el.id !== 'open';
    el = el.nextElementSibling
  ) {
    if (el.tagName === 'P') witnessParagraphs.push(el.textContent?.trim() ?? '');
  }
  const witnessHtmlText = witnessParagraphs.join('\n');
  expect(witnessHtmlText).toMatch(/реабілітаці/i);
  expect(witnessHtmlText).toContain('Анатолія Музики');
  expect(witnessHtmlText).toContain('Верховного Суду УРСР');
  expect(witnessHtmlText).toContain('15 червня 1990 року');
  expect(witnessHtmlText).toContain('2 серпня 1990 року');
  expect(witnessHtmlText).toContain('відсутність складу злочину');

  const witnessMdMatch = markdown.match(
    /## Звідки ми це знаємо\n\n([\s\S]*?)\n\n## Що залишилося невідомим/,
  );
  expect(witnessMdMatch).not.toBeNull();
  const witnessMdText = witnessMdMatch![1];
  expect(witnessMdText).toMatch(/реабілітаці/i);
  expect(witnessMdText).toContain('Анатолія Музики');
  expect(witnessMdText).toContain('Верховного Суду УРСР');
  expect(witnessMdText).toContain('15 червня 1990 року');
  expect(witnessMdText).toContain('2 серпня 1990 року');
  expect(witnessMdText).toContain('відсутність складу злочину');
});

test('optional reader schema guards reject dangling evidenceRefs, dual evidence modes and half-linked year rows', () => {
  const firstParagraph = story.chapters[0].paragraphs[0];
  expect(() =>
    storySchema.parse({
      ...original,
      chapters: [
        {
          ...original.chapters[0],
          paragraphs: [
            { ...firstParagraph, evidence: 'Duplicate inline note' },
            ...original.chapters[0].paragraphs.slice(1),
          ],
        },
        ...original.chapters.slice(1),
      ],
    }),
  ).toThrow(/evidence or evidenceRefs/);

  expect(() =>
    storySchema.parse({
      ...original,
      chapters: [
        {
          ...original.chapters[0],
          paragraphs: [
            { n: firstParagraph.n, text: firstParagraph.text },
            ...original.chapters[0].paragraphs.slice(1),
          ],
        },
        ...original.chapters.slice(1),
      ],
    }),
  ).toThrow(/evidence or evidenceRefs/);

  expect(() =>
    validateReferences({
      ...story,
      chapters: [
        {
          ...story.chapters[0],
          paragraphs: [
            { ...firstParagraph, evidenceRefs: ['9999'] },
            ...story.chapters[0].paragraphs.slice(1),
          ],
        },
        ...story.chapters.slice(1),
      ],
    }),
  ).toThrow(/Missing evidence target/);

  expect(() =>
    storySchema.parse({
      ...original,
      years: [{ date: '1990', event: 'Rehabilitation', paragraph: 1 }],
    }),
  ).toThrow(/Year link and paragraph/);

  expect(() =>
    storySchema.parse({
      ...original,
      years: [{ date: '1990', event: 'Rehabilitation', link: 'Orphan link' }],
    }),
  ).toThrow(/Year link and paragraph/);

  expect(() => storySchema.parse({ ...original, family: {} })).toThrow(/tree rows or a list/);

  expect(() => validateReferences({ ...story, glossary: [] })).toThrow(/Missing word/);
  expect(() => validateReferences({ ...story, stops: story.stops.slice(1) })).toThrow(
    /Invalid map sequence/,
  );
});

test('Vasyl Stus photographs retain both display densities and licences with no oversized originals', async () => {
  const files = imagesFor({ ...story, slug: 'vasyl-stus', published: true, person: 165 });
  expect(files).toHaveLength(8);
  for (const [i, picture] of [story.opening, ...story.pictures].entries()) {
    expect(picture.credit).toMatch(/Creative Commons Attribution-Share Alike (?:3\.0|4\.0)/);
    for (const scale of [1, 2]) {
      const file = files[2 * i + scale - 1];
      const meta = await sharp(join(root, file)).metadata();
      expect(meta.format).toBe('webp');
      expect(meta.width).toBe(scale * picture.width);
      // Allow 1px rounding on @2x height from odd-source-height downscaling (kino@2x is 1480x987 for 740x493).
      expect(Math.abs((meta.height ?? 0) - scale * picture.height)).toBeLessThanOrEqual(
        scale === 2 ? 1 : 0,
      );
    }
  }
});

test('Stus map keeps Horlivka beside its Donetsk pin, draws the book route without a Brussels stop pin, marks Far East distance break, and avoids consecutive duplicate stops (defect class: stus_map_horlivka_label_drift_or_book_route_missing)', () => {
  const doc = parseHtml(story.maps[0]);
  const horlivka = doc.querySelector('g[data-place="2"] text');
  expect(horlivka?.textContent?.trim()).toBe('Горлівка');
  expect(horlivka?.getAttribute('text-anchor')).toBe('middle');
  expect(Math.abs(Number(horlivka?.getAttribute('x')))).toBeLessThanOrEqual(5);
  expect(Number(horlivka?.getAttribute('y'))).toBe(-13);

  // Book route path drawn between Prague (pin 9) and London (pin 10); non-stop Brussels pin (11) removed
  expect(doc.querySelector('path.book-route')).not.toBeNull();
  expect(doc.querySelector('g[data-place="11"]')).toBeNull();
  expect(story.maps[0]).toContain('ШЛЯХ КНИЖКИ · КИЇВ → ПРАГА → ЛОНДОН');
  expect(story.maps[0]).toContain('ДАЛЕКИЙ СХІД');

  // Stop list has no consecutive duplicate towns
  for (let i = 1; i < story.stops.length; i++) {
    expect(
      story.stops[i].town,
      `consecutive duplicate stop ${story.stops[i].town} at index ${i}`,
    ).not.toBe(story.stops[i - 1].town);
  }
});

test('Stus photo credits include titles and CC BY-SA 4.0 crop/resize disclosure, and apparatus has zero orphaned witness entries, -а suffixes or Wikipedia links (defect class: stus_cc_bysa_attribution_or_apparatus_regression)', async () => {
  // CC BY-SA 4.0 photo titles and modification note
  expect(story.opening.credit).toContain('Пам’ятник Василеві Стусу у Вінниці');
  expect(story.pictures[0].credit).toContain('кінотеатр «Україна»');
  expect(story.pictures[1].credit).toContain('Коридор табору біля Кучина');
  expect(story.pictures[2].credit).toContain('Хрест на могилі Василя Стуса');
  const creditSection = story.sources.find((s) => s.id === 'credit');
  expect(creditSection?.body.join(' ')).toContain('обрізано');
  expect(creditSection?.body.join(' ')).toContain('зменшено');

  // 1:1 witness/ev5 correspondence (zero orphaned entries)
  const ev5 = story.sources.find((s) => s.id === 'ev5');
  expect(ev5?.body).toHaveLength(story.witness.length);
  expect(ev5?.body.join(' ')).not.toContain('Протест у кінотеатрі.');
  expect(ev5?.body.join(' ')).not.toContain('Дорога на заслання.');

  // Zero -a/-а note suffixes anywhere in serialized entry and zero Wikipedia links
  const serialized = JSON.stringify(original);
  expect(serialized).not.toMatch(/#e\d+a\b/u);
  expect(serialized).not.toMatch(/wikipedia\.org/i);

  // Apparatus visit, world, and media entries stay present
  expect(story.visit.join(' ')).toContain('2018');
  expect(story.world?.join(' ')).toContain('Солідарність');
  expect(story.world?.join(' ')).toContain('Берлінський мур');
  expect(story.media?.join(' ')).toContain('youtube.com/watch?v=-UX548HiRso');
  expect(story.media?.join(' ')).toContain('stus.center/tags/golos-vasilya-stusa-16050');
  expect(story.media?.join(' ')).toContain('youtube.com/watch?v=0tb_EFKX-aY');
});

test('every Stus map stop after the opening paragraph names its place in strictly increasing order (defect class: stus_map_stop_paragraph_place_mismatch)', () => {
  const placePatterns: Record<string, RegExp> = {
    Донецьк: /(?<!\p{L})Донецьк\p{L}*/iu,
    Рахнівка: /(?<!\p{L})Рахнів[кц]\p{L}*/iu,
    Таужне: /(?<!\p{L})Таужн\p{L}*/iu,
    Горлівка: /(?<!\p{L})Горлів[кц]\p{L}*/iu,
    Київ: /(?<!\p{L})Ки[їє]в\p{L}*/iu,
    Прага: /(?<!\p{L})Пра[гз]\p{L}*/iu,
    Лондон: /(?<!\p{L})Лондон\p{L}*/iu,
    Мордовія: /(?<!\p{L})Мордові\p{L}*/iu,
    Колима: /(?<!\p{L})Колим\p{L}*/iu,
    Кучино: /(?<!\p{L})Кучин\p{L}*/iu,
    Перм: /(?<!\p{L})Перм\p{L}*/iu,
  };

  const paragraphByNumber = new Map<number, string>(
    story.chapters
      .flatMap((chapter) => chapter.paragraphs)
      .map((paragraph) => [
        paragraph.n,
        paragraph.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''),
      ]),
  );

  // Stop 0 is fixed at paragraph 1 by validateReferences.
  expect(story.stops[0]?.paragraph).toBe(1);

  for (let i = 1; i < story.stops.length; i++) {
    const stop = story.stops[i];
    expect(
      stop.paragraph,
      `stop ${i} (${stop.town}) must follow stop ${i - 1} in strictly increasing paragraph order`,
    ).toBeGreaterThan(story.stops[i - 1].paragraph);

    const pattern = placePatterns[stop.town];
    expect(pattern, `missing place-matching pattern for stop town "${stop.town}"`).toBeDefined();

    const text = paragraphByNumber.get(stop.paragraph);
    expect(text, `missing paragraph ${stop.paragraph} for stop ${stop.town}`).toBeDefined();
    expect(
      text,
      `map stop ${i} (${stop.town} at ¶${stop.paragraph}) points to a paragraph that does not name "${stop.town}": ${text}`,
    ).toMatch(pattern);
  }
});
