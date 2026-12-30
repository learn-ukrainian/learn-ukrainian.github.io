// @vitest-environment node
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import sharp from 'sharp';
import { expect, test } from 'vitest';
import original from '../../src/data/bio/entries/kost-hordiyenko/entry.json';
import series from '../../src/data/bio/series.json';
import PersonPage, { getStaticPaths } from '../../src/pages/bio/[person].astro';
import { GET as markdown, getStaticPaths as markdownPaths } from '../../src/pages/bio/[person].md';
import { GET as llms } from '../../src/pages/llms.txt';
import { catalog, imagesFor } from '../../src/trail-post/bio/catalog';
import { SITE_ORIGIN } from '../../src/trail-post/bio/markdown';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const slug = 'kost-hordiyenko';
const story = storySchema.parse(original);
const paragraphs = story.chapters.flatMap((c) => c.paragraphs);
const prose = paragraphs.map((p) =>
  p.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''),
);

function checkReaderText(text: string) {
  expect(text).not.toMatch(
    /b01b-|web-sources\.txt|factcheck\.result|\.json\b|\b(?:OPEN|EVIDENCE|AROUND|STORY|ULIF|VESUM|MCP)\b|(?:query|verify|check|search)_[a-z_]+/u,
  );
  expect(text).not.toMatch(
    /[a-f\d]{8}_c\d+|[\w-]+_s\d{4}|(?<!\p{L})(?:Дб|Дж|Л|С|М|Р|Ш|ПВ|Гл)\d+\b|(?<!\d)\d{5,6}(?!\d)/iu,
  );
}

test('person 49 cannot drop out between Mazepa and Orlyk or lose either route in llms.txt', async () => {
  expect(original.published).toBe(true);
  const pos = series.order.indexOf(49);
  expect(series.order.slice(pos - 1, pos + 2)).toEqual([48, 49, 50]);
  const { entries } = catalog();
  expect(entries[pos - 1].next?.href).toBe('/bio/kost-hordiyenko/');
  expect(entries[pos]).toMatchObject({
    person: 49,
    slug,
    title: 'Кость Гордієнко',
    next: { href: '/bio/pylyp-orlyk/' },
  });
  expect(getStaticPaths().map((route) => route.params.person)).toContain(slug);
  expect(markdownPaths().map((route) => route.params.person)).toContain(slug);
  const index = await (await llms({} as Parameters<typeof llms>[0])).text();
  const row = index.split('\n').find((line) => line.includes('/bio/kost-hordiyenko.md'));
  expect(row).toContain('[Кость Гордієнко](' + SITE_ORIGIN + '/bio/kost-hordiyenko.md)');
  expect(row).toContain('[HTML](' + SITE_ORIGIN + '/bio/kost-hordiyenko/)');
});

test('prose drift, missing Markdown notes and leaked working labels break the reading edition', async () => {
  validateReferences(story);
  expect(createHash('sha256').update(JSON.stringify(prose)).digest('hex')).toBe(
    'cf0a6874bc3f01b6f639d71ef690f47f02372e4f2c4e850bf96d492fbee26d08',
  );
  const route = markdownPaths().find((item) => item.params.person === slug);
  expect(route?.props.story.person).toBe(49);
  const response = await markdown(route as unknown as Parameters<typeof markdown>[0]);
  expect(response.status).toBe(200);
  const md = await response.text();
  expect(md).toContain('# Кость Гордієнко');
  paragraphs.forEach(({ n }, i) => {
    expect(md).toContain(prose[i] + ' [' + n + ']');
    expect(md).toContain('**Абзац ' + n + '.**');
  });
  checkReaderText(md.replace(/https?:\/\/\S+/g, ''));
  const practice = md.split('## Після розповіді\n')[1]?.split('\n## ')[0];
  expect(practice).toContain('на отчизну матку нашу');
  expect(practice).toContain('мертвих із гробів багатьох');
  expect(practice).toContain('нижче Переволочанської переправи');
  expect(md).not.toMatch(/^Перекладачі й видання$/m);
  expect(md).not.toMatch(/Петр[оа] І(?!\p{L})|Даніел(?!ь|я)|козацьку піхоту/u);
});

test('HTML must not expose editorial IDs or point readers at a missing or mismatched note', async () => {
  const container = await AstroContainer.create();
  const html = await container.renderToString(PersonPage as any, { props: { story } });
  const window = new Window();
  try {
    const doc = window.document;
    doc.write(html);
    expect(doc.querySelector('h1')?.textContent).toBe('Кость Гордієнко');
    expect(doc.querySelector('.front figcaption')?.textContent).toBe(
      'Надмогильний хрест Костя Гордієнка на Кам’янській Січі · Віктор Сердюк, 2007 · CC BY-SA 3.0',
    );
    // Keep note numbers separate from years at the start of the next paragraph.
    const walker = doc.createTreeWalker(doc.querySelector('main')!, window.NodeFilter.SHOW_TEXT);
    const text: string[] = [];
    while (walker.nextNode()) text.push(walker.currentNode.textContent ?? '');
    checkReaderText(text.join(' '));
    expect(doc.querySelectorAll('.par .fn')).toHaveLength(paragraphs.length);
    // A paraphrase or a source hidden in the bibliography cannot replace the text being weighed.
    const stops = doc.querySelectorAll('#practice section');
    expect(stops).toHaveLength(3);
    for (const [i, quote] of [
      'рятування милої отчизни України нашої',
      'не тільки з товариства, але й із ченців відкопували',
      'щоб надалі там не споруджували жодних фортець',
    ].entries()) {
      const stop = stops[i];
      expect(stop.querySelector('.sheet')?.textContent).toContain(quote);
      expect(stop.querySelector('.ask')?.textContent).toContain('?');
      expect(stop.querySelector('details.src summary')?.textContent).toBe('Звідки ці слова');
      expect(stop.querySelector('details.src')?.textContent).toContain(quote);
      expect(stop.querySelector('.src a[href*=".pdf#page="]')).toBeTruthy();
    }
    expect(doc.querySelector('#a34')?.textContent).toContain('запорозьку піхоту');
    expect(doc.querySelector('#svidok .cards')?.textContent).toContain('запорозьку піхоту');
    const words = Array.from(doc.querySelectorAll('main .word'), (el) =>
      Number(el.getAttribute('data-word')),
    );
    expect(new Set(words)).toEqual(new Set(story.glossary.keys()));
    for (const { n, evidence } of paragraphs) {
      expect(doc.querySelector('#a' + n + ' .fn')?.getAttribute('href')).toBe('#e' + n);
      const note = doc.querySelector('#ev1 #e' + n + ' span')!;
      expect(note.innerHTML).toBe(evidence);
      expect(note.querySelector('a[href^="https://"]')).toBeTruthy();
    }
    for (const link of doc.querySelectorAll('main a[href^="#"]')) {
      const href = link.getAttribute('href')!;
      expect(doc.querySelectorAll(href), href).toHaveLength(1);
    }
  } finally {
    await window.happyDOM.abort();
  }
});

test('neither density may substitute Yerofiiovych’s cross under Hordiienko’s caption', () => {
  // Both Commons titles name Hordiienko. Keep the pair checked against the inscription.
  const dir = join('src/data/bio/entries', slug);
  expect(story.opening.file).toBe('cross');
  expect(story.opening.credit).toBe(story.opening.caption);
  expect(
    ['cross.webp', 'cross@2x.webp'].map((file) =>
      createHash('sha256')
        .update(readFileSync(join(dir, file)))
        .digest('hex'),
    ),
  ).toEqual([
    '050a296ca2b22f5dbbf61c987f177001c424ad537502a71a9e87540727f9e3cb',
    'baf864af9ea7c6cbcfc97ea9d5af427d1f7f012a1d5c234e621ba2be5b22ffea',
  ]);
});

test('missing author, licence or incorrectly scaled WebP breaks an illustration pair', async () => {
  const files = imagesFor({ ...story, slug, published: true, person: 49 });
  expect(files).toHaveLength(6);
  const authors = ['Віктор Сердюк', 'Håkan Henriksson', 'Володимир Дзюбак'];
  const licences = ['CC BY-SA 3.0', 'CC BY 3.0', 'CC BY-SA 4.0'];
  for (const [i, image] of [story.opening, ...story.pictures].entries()) {
    expect(image.credit).toContain('https://commons.wikimedia.org/wiki/File:');
    expect(image.credit).toContain(authors[i]);
    expect(image.credit).toMatch(/, 20\d\d · <a href="https:\/\/creativecommons\.org\/licenses\//);
    expect(image.credit).toContain(licences[i]);
    for (const scale of [1, 2]) {
      const file = join('src/data/bio/entries', slug, files[2 * i + scale - 1]);
      expect(await sharp(file).metadata()).toMatchObject({
        format: 'webp',
        width: image.width * scale,
        height: image.height * scale,
      });
    }
  }
});

test('series pass preserves a neutral place heading, sourced evidence, clean Ukrainian prose, media recordings, post-story section order, bound word punctuation, and zero Wikipedia links (defect classes: bio_visit_heading_missing, bio_sources_family_heading_mismatch, bio_vague_evidence_citation, bio_wording_regression, bio_wikipedia_citation_leak, bio_media_recording_drift, bio_html_post_story_section_order_drift, bio_orphaned_punctuation_after_glossary_word)', async () => {
  expect(story.visit[0]).toBe('<h3>Місця цієї історії</h3>');
  const visitHtml = story.visit.join('\n');
  for (const noteId of ['#ref-note12', '#ref-note13', '#ref-note14', '#ref-note15']) {
    expect(visitHtml).toContain(`href="${noteId}"`);
  }

  const p30 = paragraphs.find((p) => p.n === 30);
  expect(p30?.evidence).toContain('див. розділ IX праці Оглоблина');

  expect(prose[36]).not.toContain('пощади не буде');
  expect(prose[36]).toContain('їх не помилують');

  const rawEntry = readFileSync(join('src/data/bio/entries', slug, 'entry.json'), 'utf8');
  expect(rawEntry.toLowerCase()).not.toContain('wikipedia.org');

  const publishedRoute = getStaticPaths().find((route) => route.params.person === slug);
  expect(publishedRoute).toBeDefined();
  const container = await AstroContainer.create();
  const html = await container.renderToString(PersonPage as any, {
    props: publishedRoute!.props,
  });
  const window = new Window();
  try {
    const doc = window.document;
    doc.write(html);
    const peopleHeading = doc.querySelector('#family > summary')?.textContent;
    expect(peopleHeading).toBe('Сучасники');
    expect(doc.querySelector('#ev2 h3 a[href="#family"]')?.textContent).toBe(
      `Люди · ${peopleHeading}`,
    );
    const visitHeading = doc.querySelector('#now ~ h3');
    expect(visitHeading?.tagName).toBe('H3');
    expect(visitHeading?.textContent).toBe('Місця цієї історії');
    const mediaHeading = doc.querySelector('#media');
    expect(mediaHeading?.tagName).toBe('H3');
    const recordings = [...doc.querySelectorAll('a.record')];
    expect(recordings).toHaveLength(2);
    expect(mediaHeading?.nextElementSibling).toBe(recordings[0]);
    expect(recordings[0].nextElementSibling).toBe(recordings[1]);
    expect(recordings.map((a) => a.querySelector('small')?.textContent)).toEqual([
      'Громадське радіо, подкаст «Громадська хвиля» · 36:33',
      'Громадське радіо, подкаст «Ранкова хвиля» · 23:38',
    ]);
    for (const a of recordings) {
      expect(a.getAttribute('href')).toMatch(/^https:\/\/hromadske\.radio\/podcasts\//);
    }
    const sectionSelectors = [
      '#witness',
      '#open',
      '#now',
      '#media',
      '.sentence',
      '#practice',
      '#next',
      '#sources',
    ];
    const sectionNodes = sectionSelectors.map((selector) => {
      const el = doc.querySelector(selector);
      expect(el, `missing ${selector}`).not.toBeNull();
      return el!;
    });
    for (let i = 1; i < sectionNodes.length; i++) {
      expect(
        Boolean(sectionNodes[i - 1].compareDocumentPosition(sectionNodes[i]) & 4),
        `expected ${sectionSelectors[i - 1]} before ${sectionSelectors[i]}`,
      ).toBe(true);
    }
    const sources = sectionNodes.at(-1)!;
    expect(sources.tagName).toBe('DETAILS');
    expect(sources.hasAttribute('open')).toBe(false);
    expect(doc.querySelector('.notes')?.lastElementChild).toBe(sources);
    const barePunctButtons = [...doc.querySelectorAll('button.word')].filter((button) => {
      if (button.parentElement?.classList.contains('word-bound')) return false;
      const next = button.nextSibling;
      return next?.nodeType === 3 && /^[,.;:!?…»)\]]/.test(next.textContent ?? '');
    });
    expect(barePunctButtons, 'bare button.word followed by closing punctuation').toHaveLength(0);
    expect(doc.querySelector('#world .word-bound')?.textContent).toBe('курфюрстові,');
  } finally {
    await window.happyDOM.abort();
  }
});
