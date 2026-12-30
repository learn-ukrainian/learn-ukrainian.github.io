// @vitest-environment node
import { mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import type { AstroComponentFactory } from 'astro/runtime/server/index.js';
import { Window } from 'happy-dom';
import { expect, test } from 'vitest';
import PersonPage from '../../src/pages/bio/[person].astro';
import { loadPublished } from '../../src/trail-post/bio/catalog';
import {
  SITE_ORIGIN,
  htmlToMarkdown,
  renderBiographyMarkdown,
  renderLlmsTxt,
} from '../../src/trail-post/bio/markdown';
import { GET as getPersonMarkdown, getStaticPaths } from '../../src/pages/bio/[person].md';
import { GET as getLlmsTxt } from '../../src/pages/llms.txt';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const ENTRIES_DIR = 'src/data/bio/entries';
const RAW_HTML_TAG_RE = /<\/?[a-zA-Z][a-zA-Z0-9-]*(?:\s[^>]*)?>/;
const RAW_ENTITY_RE = /&(?:amp|lt|gt|quot|apos|nbsp|mdash|ndash|laquo|raquo|#x?[0-9a-fA-F]+);/;

function readAllEntries() {
  return readdirSync(ENTRIES_DIR)
    .sort()
    .map((slug) => ({
      slug,
      raw: JSON.parse(readFileSync(join(ENTRIES_DIR, slug, 'entry.json'), 'utf8')) as Record<
        string,
        unknown
      >,
    }));
}

function joinPassages(parts: (string | { word: number; label: string })[]) {
  return parts.map((part) => (typeof part === 'string' ? part : part.label)).join('');
}

test.each(['Люди в цій історії', undefined])(
  'the people list and navigation use heading %s while HTML and Markdown preserve authored sources',
  async (heading) => {
    const expected = heading ?? 'Рідні й близькі';
    const sourceTitle = 'Рідні й близькі';
    const sourceLink = 'Люди · Рідні й близькі';
    const citation = '«Рідні й близькі», п. 3';
    const entry = JSON.parse(
      readFileSync(join(ENTRIES_DIR, 'danylo-romanovych/entry.json'), 'utf8'),
    );
    const story = storySchema.parse({
      ...entry,
      family: { list: ['Іван Мазепа'], ...(heading && { heading }) },
      sources: [
        ...entry.sources,
        {
          id: 'people',
          title: sourceTitle,
          body: [
            `<h3><a href="#family">${sourceLink}</a></h3>`,
            `<h4>${sourceTitle}</h4>`,
            `<p>${citation}</p>`,
          ],
        },
      ],
    });
    const container = await AstroContainer.create();
    const html = await container.renderToString(PersonPage as AstroComponentFactory, {
      props: { story },
    });
    const md = renderBiographyMarkdown(story, 'example');
    const window = new Window();
    try {
      const doc = window.document;
      doc.write(html);
      for (const [selector, label] of [
        ['#family > summary', expected],
        ['header a[href="#family"]', expected],
        ['#index a[href="#family"]', expected],
        ['#sources #people > summary', sourceTitle],
        ['#sources #people a[href="#family"]', sourceLink],
      ]) {
        const element = doc.querySelector(selector);
        expect(element?.textContent, selector).toBe(label);
        expect(element, selector).toHaveAccessibleName(label);
      }
      expect(doc.querySelector('#people h4')?.textContent).toBe(sourceTitle);
      expect(doc.querySelector('#people p')?.textContent).toBe(citation);
      expect(md).toContain(`\n## ${expected}\n`);
      expect(md).toContain(`\n### ${sourceTitle}\n`);
      expect(md).toContain(`\n##### ${sourceLink}\n`);
      expect(md).toContain(`\n###### ${sourceTitle}\n`);
      expect(md).toContain(citation);
    } finally {
      await window.close();
    }
  },
);

test.each([
  { list: ['Іван Мазепа'], heading: '  ' },
  { beside: [{ name: 'Іван Мазепа', note: '' }], heading: 'Люди' },
])('rejects a blank or listless heading in %j', (family) => {
  expect(storySchema.shape.family.safeParse(family).success).toBe(false);
});

test('published biography markdown twins match entry.json across story, glossary, and sources without raw HTML leaks (defect class: published_bio_markdown_drops_story_glossary_sources_or_leaks_html)', async () => {
  const published = loadPublished();
  expect(published.length).toBeGreaterThan(0);

  const staticPaths = getStaticPaths();
  expect(staticPaths.map((item) => item.params.person)).toEqual(published.map((s) => s.slug));

  for (const pathEntry of staticPaths) {
    const story = pathEntry.props.story;
    const response = await getPersonMarkdown({
      params: pathEntry.params,
      props: pathEntry.props,
    } as unknown as Parameters<typeof getPersonMarkdown>[0]);

    expect(response.status).toBe(200);
    expect(response.headers.get('Content-Type')).toBe('text/markdown; charset=utf-8');

    const md = await response.text();
    expect(md).toContain(`# ${story.title}`);
    expect(md).toContain(`${story.role} · ${story.period} · ${story.duration}`);
    expect(md).toContain(`${SITE_ORIGIN}/bio/${story.slug}/`);
    expect(md).not.toMatch(RAW_HTML_TAG_RE);
    expect(md).not.toMatch(RAW_ENTITY_RE);

    for (const chapter of story.chapters) {
      expect(md).toContain(`## Частина ${chapter.number}. ${chapter.title}`);
      for (const p of chapter.paragraphs) {
        const expectedText = joinPassages(p.text);
        const expectedMarker =
          p.evidenceRefs?.length &&
          !(p.evidenceRefs.length === 1 && p.evidenceRefs[0] === String(p.n))
            ? `[${p.n}; джерела: ${p.evidenceRefs.join(', ')}]`
            : `[${p.n}]`;
        if (p.verse) {
          for (const line of expectedText
            .split('\n')
            .map((l) => l.trim())
            .filter(Boolean)) {
            expect(md).toContain(`> ${line}`);
          }
          expect(md).toContain(`> ${expectedMarker}`);
        } else {
          expect(md).toContain(`${expectedText} ${expectedMarker}`);
        }
      }
    }

    if (story.afterword) {
      expect(md).toContain(`## ${story.afterword.title}`);
    }

    expect(md).toContain('## Одне речення');
    expect(md).toContain(`> ${joinPassages(story.sentence)}`);
    expect(md).toContain(`— ${story.attribution}`);

    expect(md).toContain('## Словник');
    for (const entry of story.glossary) {
      expect(md).toContain(`- **${entry.word}** — ${entry.meaning} (${entry.source})`);
    }

    expect(md).toContain('## Джерела');
    for (const source of story.sources) {
      expect(md).toContain(`### ${source.title}`);
    }
    const paragraphsWithEvidence = story.chapters
      .flatMap((c) => c.paragraphs)
      .filter((p) => Boolean(p.evidence));
    if (paragraphsWithEvidence.length > 0) {
      for (const p of paragraphsWithEvidence) {
        const plainExcerpt = htmlToMarkdown(p.evidence!, 4).slice(0, 40);
        expect(md).toContain(plainExcerpt);
      }
    }
    for (const pic of [story.opening, ...story.pictures]) {
      const creditPlain = htmlToMarkdown(pic.credit);
      expect(md).toContain(creditPlain);
    }
  }
});

test('all four entry schema variants render cleanly without errors, dropped sections, or raw HTML tags (defect class: bio_markdown_renderer_breaks_or_drops_optional_schema_variants)', () => {
  const allEntries = readAllEntries();
  expect(allEntries.map((e) => e.slug)).toEqual(
    expect.arrayContaining([
      'danylo-romanovych',
      'vasyl-stus',
      'ivan-franko',
      'hryhorii-skovoroda',
    ]),
  );

  for (const { slug, raw } of allEntries) {
    const story = storySchema.parse(raw);
    validateReferences(story);
    const md = renderBiographyMarkdown(story, slug);

    expect(md).toContain(`# ${story.title}`);
    expect(md).not.toMatch(RAW_HTML_TAG_RE);
    expect(md).not.toMatch(RAW_ENTITY_RE);
    expect(md).not.toContain('[](');

    if (story.afterword) {
      expect(md).toContain(`## ${story.afterword.title}`);
    }
    if (story.world?.length) {
      expect(md).toContain('## Тим часом у світі');
    }
    if (story.media?.length) {
      expect(md).toContain('## Записи');
    }
    if (story.reading?.length) {
      expect(md).toContain('## Читати далі');
    }
    if (story.sentenceNote?.length) {
      for (const noteBlock of story.sentenceNote) {
        expect(md).toContain(htmlToMarkdown(noteBlock, 3));
      }
    }
    if (story.exercises?.length) {
      expect(md).toContain('## Після розповіді');
    } else {
      expect(md).not.toContain('## Після розповіді');
    }

    for (const entry of story.glossary) {
      expect(md).toContain(`- **${entry.word}** — ${entry.meaning}`);
    }
    for (const source of story.sources) {
      expect(md).toContain(`### ${source.title}`);
    }
  }
});

test('unpublished entries are excluded from person markdown static paths and from llms.txt (defect class: unpublished_biography_draft_leaks_into_markdown_endpoint_or_llms_txt)', async () => {
  const allEntries = readAllEntries();
  const publishedSlugs = new Set(
    allEntries.filter((e) => e.raw.published === true).map((e) => e.slug),
  );
  const unpublishedEntries = allEntries.filter((e) => e.raw.published !== true);

  const pathSlugs = getStaticPaths().map((p) => p.params.person);
  expect(new Set(pathSlugs)).toEqual(publishedSlugs);

  const llmsResponse = await getLlmsTxt({} as unknown as Parameters<typeof getLlmsTxt>[0]);
  expect(llmsResponse.status).toBe(200);
  expect(llmsResponse.headers.get('Content-Type')).toBe('text/plain; charset=utf-8');
  const llmsBody = await llmsResponse.text();

  for (const draft of unpublishedEntries) {
    expect(pathSlugs).not.toContain(draft.slug);
    expect(llmsBody).not.toContain(draft.slug);
    expect(llmsBody).not.toContain(String(draft.raw.title));
  }

  // Also verify with a synthetic directory mixing published=true and published=false entries.
  const temp = mkdtempSync(join(tmpdir(), 'bio-md-unpublished-'));
  try {
    const sample = JSON.parse(
      readFileSync(join(ENTRIES_DIR, 'danylo-romanovych', 'entry.json'), 'utf8'),
    ) as Record<string, unknown>;
    mkdirSync(join(temp, 'published-life'), { recursive: true });
    writeFileSync(
      join(temp, 'published-life', 'entry.json'),
      JSON.stringify({ ...sample, published: true, person: 10, title: 'Опублікований життєпис' }),
    );
    mkdirSync(join(temp, 'secret-draft'), { recursive: true });
    writeFileSync(
      join(temp, 'secret-draft', 'entry.json'),
      JSON.stringify({ ...sample, published: false, person: 55, title: 'Чернетка життєпису' }),
    );
    const loaded = loadPublished(temp, { order: [10, 55], passages: [] });
    expect(loaded.map((s) => s.slug)).toEqual(['published-life']);
    const rendered = renderLlmsTxt(loaded);
    expect(rendered).toContain(`${SITE_ORIGIN}/bio/published-life.md`);
    expect(rendered).not.toContain('secret-draft');
    expect(rendered).not.toContain('Чернетка життєпису');
  } finally {
    rmSync(temp, { recursive: true, force: true });
  }
});

test('llms.txt follows the llms.txt convention and matches loadPublished order and titles (defect class: llms_txt_format_order_or_url_mismatch)', async () => {
  const published = loadPublished();
  const response = await getLlmsTxt({} as unknown as Parameters<typeof getLlmsTxt>[0]);
  const body = await response.text();
  const lines = body.trimEnd().split('\n');

  expect(lines[0]).toMatch(/^# .+/);
  expect(lines.some((line) => line.startsWith('> '))).toBe(true);
  expect(lines).toContain('## Biographies');

  const biographies = lines.indexOf('## Biographies');
  expect(lines.slice(lines.indexOf('## Updates'), biographies)).toEqual([
    '## Updates',
    '',
    `- [Що нового / What’s new](${SITE_ORIGIN}/whats-new/) — Bilingual reading updates ([Atom](${SITE_ORIGIN}/whats-new/atom.xml))`,
    '',
  ]);
  const bulletLines = lines.slice(biographies + 1).filter((line) => line.startsWith('- ['));
  expect(bulletLines).toHaveLength(published.length);

  published.forEach((story, index) => {
    const expectedLine = `- [${story.title}](${SITE_ORIGIN}/bio/${story.slug}.md): ${story.role} · ${story.period} · ${story.duration} ([HTML](${SITE_ORIGIN}/bio/${story.slug}/))`;
    expect(bulletLines[index]).toBe(expectedLine);
  });
});

test('htmlToMarkdown converts inline formatting, links, entities, tables, lists, and strips decorative SVG cleanly (defect class: html_to_markdown_corrupts_inline_markup_entities_or_tables)', () => {
  const fragment = [
    '<p>Цитата: <em>курсив</em>, <strong>жирний</strong>, <mark>виділення</mark>, <code>code_id</code>, <a href="https://example.org/a?x=1&amp;y=2">посилання &laquo;тест&raquo; &mdash; тут</a>.</p>',
    '<p><svg aria-hidden="true" viewBox="0 0 64 64"><path d="M0 0"></path></svg><button class="word">домовині</button> і <a href="#updates">Джерела про дітей</a>.</p>',
    '<table><thead><tr><th>Рік</th><th>Подія</th></tr></thead><tbody><tr><td>1253</td><td>Коронація <em>Данила</em></td></tr></tbody></table>',
    '<ul><li>Перший<ul><li>Вкладений</li></ul></li><li><q>Дай Галич!</q><span class="src-w">Літопис руський, 1989</span><span class="src-id">Номер: <code>c0104</code></span></li></ul>',
    '<figure><figcaption>Дмитро Дорошенко<span>1932</span></figcaption><blockquote><p>Цитата.</p></blockquote></figure>',
  ].join('\n');

  const md = htmlToMarkdown(fragment, 3);
  expect(md).toContain(
    'Цитата: *курсив*, **жирний**, **виділення**, `code_id`, [посилання «тест» — тут](https://example.org/a?x=1&y=2).',
  );
  expect(md).toContain('домовині і Джерела про дітей.');
  expect(md).toContain('| Рік | Подія |\n| --- | --- |\n| 1253 | Коронація *Данила* |');
  expect(md).toContain('- Перший\n\n  - Вкладений');
  expect(md).toContain('- «Дай Галич!» — Літопис руський, 1989 — Номер: `c0104`');
  expect(md).toContain('**Дмитро Дорошенко (1932)**');
  expect(md).not.toContain('Дорошенко1932');
  expect(md).not.toMatch(RAW_HTML_TAG_RE);
  expect(md).not.toMatch(RAW_ENTITY_RE);
});

test('Markdown export brackets bare note codes in fragment links (defect class: bio_markdown_bare_note_code_unbracketed)', () => {
  const fragment = [
    '<p>A witness. <sup><a href="#witness"><strong>Дж1</strong></a></sup></p>',
    '<p><a href="#quote">Р1 &middot; Р2</a></p>',
    '<p><a href="#first">С1</a> · <a href="#second">С2</a></p>',
  ].join('\n');

  expect(htmlToMarkdown(fragment)).toBe('A witness. [Дж1]\n\n[Р1 · Р2]\n\n[С1] · [С2]');
});

test('Markdown exports numbered superscript notes with exactly one pair of brackets (defect class: bio_series_bare_note_code_markdown_numeric)', () => {
  const fragment = [
    '<p>Перший. <sup><a href="#ref-note1">1</a></sup></p>',
    '<p>Другий. <sup><a href="#ref-note2"><b>[2]</b></a></sup></p>',
    '<p>Третій. [<sup><a href="#ref-note3">3</a></sup>]</p>',
    '<p><a href="#a12">Дванадцятий абзац</a> і <sup>²</sup>.</p>',
  ].join('\n');
  expect(htmlToMarkdown(fragment)).toBe(
    'Перший. [прим. 1]\n\nДругий. [прим. 2]\n\nТретій. [прим. 3]\n\nДванадцятий абзац і ².',
  );
});

test('Markdown removes fragment navigation and its empty parentheses while preserving paragraph citations (defect class: bio_series_in_page_navigation_markdown_export)', () => {
  const fragment = [
    '<nav><ul><li><a href="#story"><b>Меню</b><span>До оповіді</span></a></li></ul></nav>',
    '<p>Див. «Що залишилося сьогодні» (<a href="#now"><em>перейти до світлин</em></a>).</p>',
    '<p>Збереглося <a href="#now">Світлини &nearr;</a> чимало.</p>',
    '<p>Розповідь (<a href="#a91">абзаци 91–93</a>). <a href="#a91">Абзац 91 ↗</a></p>',
    '<span class="back">↑ Абзац <a href="#a91">91</a></span><p>Джерело.</p>',
    '<p class="noteLink">Для порівняння · <a href="#e1">Свідчення ↗</a></p>',
  ].join('\n');
  expect(htmlToMarkdown(fragment)).toBe(
    'Див. «Що залишилося сьогодні».\n\nЗбереглося чимало.\n\nРозповідь (абзаци 91–93). Абзац 91\n\nДжерело.',
  );
});

test('Markdown export omits HTML-only tablist, button, only-js controls, and dangling internal # anchors (defect class: bio_markdown_leaks_html_only_controls_or_dangling_anchors)', () => {
  const fragment = [
    '<div role="tablist"><div>Tab label</div><button>Tab action</button></div>',
    '<span class="control only-js"><strong>Script action</strong></span>',
    '<p><button>Inline action</button><a href="#section">Skip to the story ↗</a></p>',
    '<button class="btn">Show more</button>',
    '<div><a href="#section">Back to the story</a></div>',
    '<details><summary>Empty fold</summary> <!-- Nothing here --> <p> </p></details>',
    '<details><summary>Controls only</summary><button>Reveal answer</button></details>',
    '<summary>Bare summary</summary>',
    '<p>What did <a href="#person">the witness</a> see?</p>',
  ].join('\n');

  expect(htmlToMarkdown(fragment)).toBe('What did the witness see?');
});

test('Danylo’s Markdown keeps choice labels paired with their responses instead of dropping them', async () => {
  const path = getStaticPaths().find(({ params }) => params.person === 'danylo-romanovych')!;
  const response = await getPersonMarkdown(
    path as unknown as Parameters<typeof getPersonMarkdown>[0],
  );
  const md = await response.text();
  const exercise = md.split('### Двоє про одного\n\n')[1]?.split('\n\n## ')[0] ?? '';

  expect(exercise).toContain('#### До Грушевського\n\nТоді найважче пояснити корону й Холм.');
  expect(exercise).toContain('#### До Дорошенка\n\nТоді найважче пояснити Болохівську землю.');
  expect(exercise).toContain('#### Не можу вибрати\n\nІ не треба.');
  expect(exercise).not.toMatch(RAW_HTML_TAG_RE);
  expect(exercise).not.toMatch(/data-for|aria-pressed/);
});

test('exercise export prevents swapped or duplicated labels and does not repeat existing tab headings', () => {
  const fragment = [
    '<div data-tabs>',
    '<div role="tablist" class="only-js">',
    '<button role="tab" aria-controls="a">Existing heading</button>',
    '<button role="tab" aria-controls="b">Second tab</button>',
    '</div>',
    '<div role="tabpanel" id="a"><div><h3>Existing heading</h3></div><p>First panel.</p></div>',
    '<div role="tabpanel" id="b"><p>Second panel.</p></div>',
    '</div>',
    '<div data-choices="end">',
    '<div class="only-js"><button data-for="right"> Right&nbsp;<span>side</span> </button>',
    '<button data-for="left">Left side</button></div>',
    '<p id="left">Left response.</p>',
    '<div id="right"><p>Right response.</p><p>More context.</p></div>',
    '<div id="end">Conclusion.</div>',
    '</div>',
    '<button data-for="missing">Ignore me</button>',
    '<p id="unrelated">Unrelated paragraph.</p>',
  ].join('\n');

  expect(htmlToMarkdown(fragment)).toBe(
    [
      '#### Existing heading',
      'First panel.',
      '#### Second tab',
      'Second panel.',
      '#### Left side',
      'Left response.',
      '#### Right side',
      'Right response.',
      'More context.',
      'Conclusion.',
      'Unrelated paragraph.',
    ].join('\n\n'),
  );
});

test('Markdown export keeps data-reveal prompts paired before their controlled answers without HTML or attribute leaks (defect class: bio_markdown_reveal_button_dropped)', () => {
  const fragment = [
    '<section>',
    '<h2>Хто це розповідає</h2>',
    '<button id="more-a" data-reveal class="btn only-js" aria-expanded="false" aria-controls="ans-a">Чи назвав Величко місце зупинки?</button>',
    '<div class="answer" id="ans-a"><p>Ні. Він згадує його раніше.</p></div>',
    '<button id="more-b" data-reveal="" class="btn only-js" aria-expanded="false" aria-controls="ans-b">А хто поїхав <span>замість &laquo;нього&raquo;</span>?</button>',
    '<div class="answer" id="ans-b"><p>Брат Василько.</p><p>Холм не здався.</p></div>',
    '<button data-reveal aria-controls="missing">Dangling reveal</button>',
    '</section>',
  ].join('\n');

  const md = htmlToMarkdown(fragment, 3);
  expect(md).toBe(
    [
      '### Хто це розповідає',
      '#### Чи назвав Величко місце зупинки?',
      'Ні. Він згадує його раніше.',
      '#### А хто поїхав замість «нього»?',
      'Брат Василько.',
      'Холм не здався.',
    ].join('\n\n'),
  );
  expect(md.indexOf('Чи назвав Величко місце зупинки?')).toBeLessThan(
    md.indexOf('Ні. Він згадує його раніше.'),
  );
  expect(md.indexOf('А хто поїхав замість «нього»?')).toBeLessThan(md.indexOf('Брат Василько.'));
  expect(md).not.toContain('Dangling reveal');
  expect(md).not.toMatch(RAW_HTML_TAG_RE);
  expect(md).not.toMatch(RAW_ENTITY_RE);
  expect(md).not.toMatch(/data-reveal|aria-controls|aria-expanded|only-js/);
});

test('a card with data-reveal emits one prompt before its answer (defect class: bio_series_card_reveal_duplicate)', () => {
  const fragment = [
    '<button class="card" data-reveal aria-controls="answer">A card prompt</button>',
    '<div id="answer"><p>The answer.</p></div>',
  ].join('\n');
  expect(htmlToMarkdown(fragment, 3)).toBe('#### A card prompt\n\nThe answer.');
});

test('Markdown export preserves quote cards, glossary words, external links, and non-empty details (defect class: bio_markdown_drops_cards_words_links_or_nonempty_details)', () => {
  const fragment = [
    '<details><summary>Read the quotations</summary>',
    '<button class="card"><q>A quotation</q></button>',
    '<figure><figcaption>Author</figcaption><blockquote>Another quotation</blockquote>',
    '<a href="#chapter">Return to the chapter</a></figure>',
    '<p>What does <button class="word">this word</button> mean?</p>',
    '<p><a href="https://example.org/book">Read the book</a> or <a href="/bio/">see the series</a>.</p>',
    '</details>',
  ].join('\n');

  expect(htmlToMarkdown(fragment)).toBe(
    [
      '**Read the quotations**',
      '«A quotation»',
      '**Author**',
      '> Another quotation',
      'What does this word mean?',
      `[Read the book](https://example.org/book) or [see the series](${SITE_ORIGIN}/bio/).`,
    ].join('\n\n'),
  );
});

test('Markdown export escapes backslashes alongside brackets in link labels (defect class: bio_markdown_incomplete_link_label_backslash_escaping)', () => {
  expect(htmlToMarkdown('<p><a href="https://example.org/x">a\\]b [c] d\\\\e</a></p>')).toBe(
    '[a\\\\\\]b \\[c\\] d\\\\\\\\e](https://example.org/x)',
  );
});

test('Markdown export escapes backslashes alongside pipes in table cells without double-escaping link labels (defect class: bio_markdown_incomplete_table_cell_backslash_escaping)', () => {
  const tableHtml = [
    '<table><thead><tr><th>Key</th><th>Value</th></tr></thead><tbody>',
    '<tr><td>pipe</td><td>a|b and a\\|b and a\\\\|b</td></tr>',
    '<tr><td>link</td><td><a href="https://example.org/t">x[y] and a\\|b</a></td></tr>',
    '<tr><td>url</td><td><a href="https://example.org/a|b">u</a></td></tr>',
    '<tr><td>code</td><td><code>a|b and a\\|b</code></td></tr>',
    '<tr><td>anchor</td><td><a href="#note">a\\|b</a></td></tr>',
    '</tbody></table>',
  ].join('');

  expect(htmlToMarkdown(tableHtml)).toBe(
    [
      '| Key | Value |',
      '| --- | --- |',
      '| pipe | a\\|b and a\\\\\\|b and a\\\\\\\\\\|b |',
      '| link | [x\\[y\\] and a\\\\\\|b](https://example.org/t) |',
      '| url | [u](https://example.org/a%7Cb) |',
      '| code | `a\\|b and a\\\\\\|b` |',
      '| anchor | a\\\\\\|b |',
    ].join('\n'),
  );
});

test('biography Markdown renders post-story headings in CTO-approved order with «Після розповіді» before «Далі», «Словник», and «Джерела» (defect class: bio_markdown_post_story_heading_order_drift)', async () => {
  const paths = getStaticPaths();
  expect(paths.length).toBeGreaterThan(1);

  for (const pathEntry of paths) {
    const story = pathEntry.props.story;
    const response = await getPersonMarkdown({
      params: pathEntry.params,
      props: pathEntry.props,
    } as unknown as Parameters<typeof getPersonMarkdown>[0]);
    const md = await response.text();
    const h2Headings = [...md.matchAll(/^## (.+)$/gm)].map((m) => m[1]);

    const expectedTail = [
      'Звідки ми це знаємо',
      'Що залишилося невідомим',
      'Що залишилося сьогодні',
      ...(story.media?.length ? ['Записи'] : []),
      ...(story.reading?.length ? ['Читати далі'] : []),
      'Одне речення',
      ...(story.exercises?.length ? ['Після розповіді'] : []),
      ...(story.next ? [`Далі — ${story.next.title}`] : []),
      'Словник',
      'Джерела',
    ];

    const start = h2Headings.indexOf('Звідки ми це знаємо');
    expect(start, story.slug).toBeGreaterThan(-1);
    expect(h2Headings.slice(start), story.slug).toEqual(expectedTail);
  }
});
