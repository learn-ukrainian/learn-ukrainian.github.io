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
import { section } from '../../src/trail-post/bio/section';
import people from '../../src/data/bio/people.json';
import series from '../../src/data/bio/series.json';
import danyloOriginal from '../../src/data/bio/entries/danylo-romanovych/entry.json';
import stusOriginal from '../../src/data/bio/entries/vasyl-stus/entry.json';
import original from '../../src/data/bio/entries/ivan-franko/entry.json';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const root = 'src/data/bio/entries/ivan-franko';
const story = storySchema.parse(original);
const windows: Window[] = [];

function parseHtml(html: string) {
  const window = new Window();
  windows.push(window);
  window.document.write(html);
  return window.document;
}

afterAll(async () => {
  await Promise.all(windows.map((window) => window.happyDOM.abort()));
});

test('published Ivan Franko biography stays in the catalog at person 76 with route /bio/ivan-franko/ and dynamic series-order links (defect class: franko_missing_from_published_catalog_route_or_series_order_drift)', async () => {
  expect(original.published).toBe(true);
  expect(original.person).toBe(76);
  expect(series.order).toContain(76);
  expect(people).toContainEqual({ n: 76, name: 'Іван Франко' });

  // Independent oracle from raw entry files and series.json (does not hardcode which other entries are published).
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
  const expectedFrankoIndex = orderedPublished.findIndex((entry) => entry.person === 76);
  expect(expectedFrankoIndex).toBeGreaterThan(-1);

  const { entries } = catalog();
  expect(entries.map((entry) => entry.person)).toEqual(
    orderedPublished.map((entry) => entry.person),
  );
  const franko = entries[expectedFrankoIndex];
  expect(franko).toMatchObject({
    person: 76,
    slug: 'ivan-franko',
    title: 'Іван Франко',
  });
  expect('/bio/' + franko.slug + '/').toBe('/bio/ivan-franko/');

  const routes = getStaticPaths();
  expect(routes.map((route) => route.params.person)).toContain('ivan-franko');
  const frankoRoute = routes.find((route) => route.params.person === 'ivan-franko');
  expect(frankoRoute).toBeDefined();

  const expectedNext = orderedPublished[expectedFrankoIndex + 1];
  const container = await AstroContainer.create();
  const frankoHtml = await container.renderToString(PersonPage as any, {
    props: frankoRoute!.props,
  });
  const doc = parseHtml(frankoHtml);

  if (expectedNext) {
    const expectedHref = '/bio/' + expectedNext.slug + '/';
    const expectedLabel = 'Далі — ' + expectedNext.title;
    const expectedPassage = series.passages.find(
      (passage) => passage.from === 76 && passage.to === expectedNext.person,
    );
    const closingLink = doc.querySelector('.notes > h2#next a');
    expect(closingLink?.textContent?.trim()).toBe(expectedLabel);
    expect(closingLink?.getAttribute('href')).toBe(expectedHref);
    expect(doc.querySelectorAll('.notes > #next ~ p')).toHaveLength(
      expectedPassage ? expectedPassage.body.length : 0,
    );
    const contentsLinks = [...doc.querySelectorAll('#index a[href^="/bio/"]')];
    expect(contentsLinks).toHaveLength(1);
    expect(contentsLinks[0].textContent?.trim()).toBe(expectedLabel);
    expect(contentsLinks[0].getAttribute('href')).toBe(expectedHref);
  } else {
    expect(doc.querySelector('.notes > h2#next')).toBeNull();
    expect(doc.querySelectorAll('#index a[href^="/bio/"]')).toHaveLength(0);
  }

  const expectedPrev = orderedPublished[expectedFrankoIndex - 1];
  if (expectedPrev) {
    const prevEntry = entries[expectedFrankoIndex - 1];
    const expectedPrevPassage = series.passages.find(
      (passage) => passage.from === expectedPrev.person && passage.to === 76,
    );
    expect(prevEntry.next).toEqual({
      title: 'Іван Франко',
      href: '/bio/ivan-franko/',
      body: expectedPrevPassage?.body,
    });
  }
});

test('Ivan Franko prose, verse blocks, fact-check repairs, glossary, map stops and evidence references match the approved text (defect class: franko_story_prose_or_references_drift)', () => {
  validateReferences(story);
  const paragraphs = story.chapters.flatMap((chapter) => chapter.paragraphs);
  const prose = paragraphs.map((paragraph) =>
    paragraph.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''),
  );
  // SHA-256 of JSON.stringify of all 146 approved story paragraphs (with \n line breaks on the 2 verse blocks).
  expect(createHash('sha256').update(JSON.stringify(prose)).digest('hex')).toBe(
    'ba0936cbae56360b30c1c6b4177f8996d1e0e10f52161f56e4e56c8800ef88cb',
  );
  expect(story.chapters).toHaveLength(7);
  expect(paragraphs).toHaveLength(146);
  expect(paragraphs.filter((paragraph) => paragraph.verse).map((paragraph) => paragraph.n)).toEqual(
    [12, 116],
  );
  expect(story.era).toBe('indigo');
  expect(story.glossary).toHaveLength(22);
  expect(story.glossary.find((entry) => entry.word === 'паліту́рник')).toEqual({
    word: 'паліту́рник',
    meaning: 'Майстер, який оправляє книжки.',
    source: 'ВЕСУМ · УМІФ · СУМ-20',
  });
  expect(story.stops).toHaveLength(31);
  const reachablePins = new Set(story.stops.map((stop) => stop.pin).filter((pin) => pin >= 0));
  expect(reachablePins.size).toBe(18);
  for (const stop of story.stops) {
    expect(stop.pin).toBeGreaterThanOrEqual(0);
    expect(story.maps[stop.map]).toContain(`data-place="${stop.pin}"`);
  }
  expect(story.years).toHaveLength(21);
  expect(story.years.at(-1)?.date).toBe('1917–1922');
  expect(story.years.at(-1)?.paragraph).toBeUndefined();
  expect(story.years.at(-1)?.link).toBeUndefined();
  expect(story.family.list).toHaveLength(8);
  expect(story.witness).toHaveLength(10);
  expect(story.sources).toHaveLength(5);
  expect(story.afterword?.id).toBe('homecoming');
  expect(story.afterword?.body).toHaveLength(4);
  expect(story.sentenceNote).toHaveLength(2);

  // Pin all seven final fact-check repairs (c0c81-franko-p5-check).
  const fullProse = prose.join('\n');
  expect(fullProse).toContain('Ольгу в Харкові вчили французькою і російською.');
  expect(fullProse).not.toContain('французькою й російською');
  expect(story.years.find((row) => row.date === '1876')?.event).toBe(
    'Драгоманов емігрує до Женеви, де засновує вільну українську друкарню.',
  );
  expect(fullProse).toContain(
    'Сповідатися в отця Василя Давидяка відмовився. У своєму домі 28 травня 1916 року й помер.',
  );
  expect(fullProse).toContain('«Накладом Ольги Франко». Угоду підписала Ольга, гроші дав книгар.');
  expect(fullProse).toContain(
    'поліція перехопила його листа до Франкового товариша Михайла Павлика.',
  );
  expect(fullProse).toContain(
    'У листі Драгоманов пропонував, щоб Франко поїхав на Закарпаття записувати пісні й розпитувати людей, як вони господарюють.',
  );
  expect(fullProse).toContain('Заарештували Франка, Михайла Павлика, цілу редакцію «Друга».');
  expect(fullProse).toContain('У жовтні Іван писав Ольжиній приятельці Олені Пчілці');
  expect(story.family.list!.join('\n')).not.toContain('Михайлина');
});

test('additive afterword and sentenceNote slots render in StoryReader for Franko while leaving Danylo and Stus unchanged and rejecting invalid shapes (defect class: additive_afterword_or_sentence_note_regression_or_collision)', async () => {
  const container = await AstroContainer.create();
  const frankoHtml = await container.renderToString(PersonPage as any, {
    props: { story, section },
  });
  const doc = parseHtml(frankoHtml);

  const notes = doc.querySelector('.notes');
  const homecomingHeading = notes?.querySelector('h2#homecoming');
  const yearsFold = notes?.querySelector('details#years');
  expect(homecomingHeading?.textContent?.trim()).toBe('Хто повернувся додому');
  expect(yearsFold).toBeTruthy();
  expect(
    homecomingHeading!.compareDocumentPosition(yearsFold!) & 4, // DOCUMENT_POSITION_FOLLOWING
  ).toBe(4);
  expect(doc.querySelector('#index a[href="#homecoming"]')?.textContent?.trim()).toBe(
    'Хто повернувся додому',
  );
  expect(notes?.querySelector('a[href="#updates"]')).toBeTruthy();
  expect(doc.querySelector('#sources details#updates')).toBeTruthy();

  const sentencePs = [...doc.querySelectorAll('.sentence > p')].map((p) => p.textContent?.trim());
  expect(sentencePs).toEqual([
    'Іван Франко, «У кузні».',
    'Із цього невеликого оповідання можна почати читати Франка.',
    'А тоді взятися за «Украдене щастя». Хоча б для того, щоб довідатися, що відповів Микола.',
  ]);

  // Every internal hash link in the rendered page must resolve to an existing element ID.
  const deadLinks: string[] = [];
  for (const anchor of doc.querySelectorAll('a[href^="#"]')) {
    const href = anchor.getAttribute('href')!;
    if (href === '#') continue;
    if (!doc.getElementById(href.slice(1))) deadLinks.push(href);
  }
  expect(deadLinks).toEqual([]);

  // Existing biographies without afterword or sentenceNote keep their exact single-attribution sentence and no afterword.
  for (const existing of [danyloOriginal, stusOriginal]) {
    const parsed = storySchema.parse(existing);
    const rendered = await container.renderToString(PersonPage as any, {
      props: { story: parsed, section },
    });
    const existingDoc = parseHtml(rendered);
    expect(existingDoc.querySelector('#homecoming')).toBeNull();
    expect(existingDoc.querySelectorAll('.sentence > p')).toHaveLength(1);
  }

  // Negative guards for afterword and sentenceNote schemas and reserved DOM IDs.
  expect(() =>
    validateReferences({
      ...story,
      afterword: { id: 'years', title: 'Collision', body: ['<p>Body</p>'] },
    }),
  ).toThrow(/Reserved afterword id/);
  expect(() =>
    storySchema.parse({
      ...original,
      afterword: { id: 'Bad ID', title: 'Invalid', body: ['<p>Body</p>'] },
    }),
  ).toThrow();
  expect(() =>
    storySchema.parse({
      ...original,
      afterword: { id: 'homecoming', title: 'Empty', body: [] },
    }),
  ).toThrow();
  expect(() =>
    storySchema.parse({
      ...original,
      sentenceNote: [],
    }),
  ).toThrow();
});

test('Ivan Franko photographs retain both display densities, dimensions and Wikimedia Commons licences (defect class: franko_image_density_dimension_or_licence_drift)', async () => {
  const files = imagesFor({ ...story, slug: 'ivan-franko', published: true, person: 76 });
  expect(files).toHaveLength(6);
  expect(story.opening.credit).toMatch(/Public Domain Mark 1\.0/);
  expect(story.pictures[0].credit).toMatch(/CC BY-SA 3\.0/);
  expect(story.pictures[1].credit).toMatch(/CC BY-SA 4\.0/);

  for (const [i, picture] of [story.opening, ...story.pictures].entries()) {
    for (const scale of [1, 2]) {
      const file = files[2 * i + scale - 1];
      const meta = await sharp(join(root, file)).metadata();
      expect(meta.format).toBe('webp');
      expect(meta.width).toBe(scale * picture.width);
      // Allow 1px rounding on @2x height from odd-source-height downscaling (home@2x is 1500x1125 for 750x563).
      expect(Math.abs((meta.height ?? 0) - scale * picture.height)).toBeLessThanOrEqual(
        scale === 2 ? 1 : 0,
      );
    }
  }
});

test('Ivan Franko «Після розповіді» provides three open Danylo-model stops without answer keys or dangling anchors (defect class: franko_exercises_stub_or_missing_open_stops)', async () => {
  expect(story.exercises).toBeDefined();
  expect(story.exercises).toHaveLength(6);

  const container = await AstroContainer.create();
  const frankoHtml = await container.renderToString(PersonPage as any, {
    props: { story, section },
  });
  const doc = parseHtml(frankoHtml);

  const practice = doc.querySelector('#practice');
  expect(practice).toBeTruthy();
  expect(practice?.querySelector('.lede')?.textContent).toContain(
    'Правильних відповідей тут немає',
  );

  const navLinks = [...(practice?.querySelectorAll('nav[aria-label="Три зупинки"] a') ?? [])].map(
    (anchor) => anchor.getAttribute('href'),
  );
  expect(navLinks).toEqual(['#shliub', '#dvoie', '#svidky']);

  const sections = [...(practice?.querySelectorAll('section[id]') ?? [])];
  expect(sections.map((el) => el.id)).toEqual(['shliub', 'dvoie', 'svidky']);
  for (const sec of sections) {
    expect(sec.querySelector('.ask')?.textContent?.trim()).toMatch(/\?/);
    expect(sec.querySelector('details.src > summary')?.textContent?.trim()).toBe('Звідки ці слова');
  }
  expect(
    practice?.querySelector('#shliub [data-pick="m"]')?.querySelectorAll('.card'),
  ).toHaveLength(3);
  expect(
    practice?.querySelector('#dvoie [data-choices="dvoie-end"]')?.querySelectorAll('button'),
  ).toHaveLength(3);
  expect(
    practice?.querySelector('#svidky [data-tabs]')?.querySelectorAll('[role="tab"]'),
  ).toHaveLength(3);
  expect(practice?.querySelector('[data-reveal]')).toBeNull();
  expect(practice?.querySelector('footer')).toBeTruthy();
  expect(practice?.querySelector('a[href="#a130"]')).toBeNull();

  // Defect class: franko_stop3_recall_qa_or_answer_reveal_regression
  // Stop 3 panels present contrasting primary voices for the open comparison prompt — never factual recall Q&A or answer reveals.
  const stop3 = practice?.querySelector('#svidky');
  const stop3Panels = [...(stop3?.querySelectorAll('[role="tabpanel"]') ?? [])];
  expect(stop3Panels).toHaveLength(3);
  for (const panel of stop3Panels) {
    // Strip verbatim blockquotes so historical quotations with '?' wouldn't false-positive, then assert zero recall questions in framing or glosses.
    const panelClone = panel.cloneNode(true) as typeof panel;
    for (const bq of panelClone.querySelectorAll('blockquote')) bq.remove();
    expect(panelClone.textContent).not.toMatch(/\?/);
    expect(panelClone.querySelector('.ask, .answer, [data-reveal]')).toBeNull();
    for (const gloss of panel.querySelectorAll('.gloss')) {
      expect(gloss.textContent).not.toMatch(/підтверджу|правильн|насправді|відповід/iu);
    }
  }

  // Defect class: franko_stop3_pavlyk_quote_wording_alteration
  // Preserve Pavlyk's exact original wording «доси» from Salii (2022, p. 34) in both panel and source list.
  const stop3Panel1Quotes = [...(stop3?.querySelectorAll('#p-s1 blockquote') ?? [])].map(
    (el) => el.textContent ?? '',
  );
  const stop3PavlykSources = [...(stop3?.querySelectorAll('details.src q') ?? [])]
    .map((el) => el.textContent ?? '')
    .filter((text) => text.includes('власти'));
  expect(
    stop3Panel1Quotes.some((q) => q.includes('власти й доси не знають, що лист був до мене')),
  ).toBe(true);
  expect(stop3PavlykSources).toEqual(['власти й доси не знають, що лист був до мене']);
  expect(stop3?.textContent).not.toContain('власти й досі');

  // Defect class: franko_stop2_ungrounded_timing_or_note81_misattribution
  // Stop 2 «Різні миті» keeps timing as an open reading (never claiming Petro places it at first news at home)
  // and aligns Petro Franko's citation with note 81 («Спогади про батька», «Спогади про Івана Франка», 2011, с. 653).
  const stop2 = practice?.querySelector('#dvoie');
  const dTimeText = stop2?.querySelector('#d-time')?.textContent ?? '';
  expect(dTimeText).toMatch(/можлив|не називає/iu);
  expect(dTimeText).not.toMatch(/першу звістку|вдома/iu);
  const stop2PetroCaption = stop2?.querySelector('figure figcaption')?.textContent ?? '';
  const stop2SrcText = stop2?.querySelector('details.src')?.textContent ?? '';
  expect(stop2PetroCaption).toContain('Спогади про батька');
  expect(stop2PetroCaption).not.toContain('Іван Франко з близька');
  expect(stop2SrcText).toContain('Спогади про батька');
  expect(stop2SrcText).toContain('Спогади про Івана Франка');
  expect(stop2SrcText).toContain('653');
  expect(stop2SrcText).not.toContain('Іван Франко з близька');
});

test('Ivan Franko apparatus removes stale Stus transition, duplicate photo credits, dictionary dump, straight quotes and Wikipedia citations (defect class: franko_apparatus_stale_transition_duplicate_photo_or_dump_regression)', () => {
  const sourcesById = new Map(story.sources.map((source) => [source.id, source]));
  const ev0 = sourcesById.get('ev0')!.body.join('\n');
  const ev1 = sourcesById.get('ev1')!.body.join('\n');
  const ev2 = sourcesById.get('ev2')!.body.join('\n');
  const updates = sourcesById.get('updates')!.body.join('\n');

  expect(ev2).not.toContain('Василь Стус');
  expect(ev2).toContain('Олена Степанів');

  expect(updates).not.toContain('Світлини · Wikimedia Commons');
  expect(updates).not.toContain('Словник · джерела');
  expect(updates).not.toContain('УМІФ, №');
  expect(sourcesById.get('credit')?.title).toBe('Світлини · Wikimedia Commons');

  expect(ev1).not.toContain('"Громади"');
  expect(ev1).toContain('„Громади“');

  const allSourceHtml = story.sources.flatMap((source) => source.body).join('\n');
  expect(allSourceHtml).not.toContain('uk.wikipedia.org');
  expect(ev0).toContain('resource.history.org.ua');
  expect(ev2).toContain('esu.com.ua/article-891955');
});

test('Ivan Franko map stops name verified geographic places, include Dovhopole pin and Bukovyna/inset labels, avoid consecutive duplicates, and do not mark known cities as approximate (defect class: franko_map_stops_non_place_missing_pin_duplicates_or_blanket_approximate)', () => {
  expect(story.stops.every((stop) => stop.approx)).toBe(false);
  expect(story.stops.filter((stop) => stop.approx)).toHaveLength(0);

  const svg = story.maps[0];
  expect(svg).toContain('data-place="17"');
  expect(svg).toContain('>Довгополе<');
  expect(svg).toContain('>Буковина<');
  expect(svg).toContain('>Поза Галичиною<');
  expect(svg).not.toContain('>Європа<');

  const stopDovhopole = story.stops.find((stop) => stop.paragraph === 101);
  expect(stopDovhopole).toEqual({
    paragraph: 101,
    pin: 17,
    town: 'Довгополе',
    date: '1898',
    map: 0,
    approx: false,
  });
  expect(story.stops.some((stop) => /Лист до/i.test(stop.town))).toBe(false);
  expect(story.stops.every((stop) => stop.pin >= 0)).toBe(true);

  // Zero consecutive duplicate towns in the map stop list.
  for (let i = 1; i < story.stops.length; i += 1) {
    expect(story.stops[i].town, `duplicate consecutive stop at index ${i}`).not.toBe(
      story.stops[i - 1].town,
    );
  }

  // Non-biographical stops carry explicit parenthetical context.
  expect(story.stops.find((stop) => stop.pin === 10)?.town).toBe('Тухля (повість «Захар Беркут»)');
  expect(story.stops.find((stop) => stop.pin === 16)?.town).toBe('Харків (навчання Ольги)');
  expect(story.stops.find((stop) => stop.pin === 12)?.town).toBe('Женева (друкарня Драгоманова)');

  // Every map stop points to a paragraph that names its place.
  const paragraphText = new Map(
    story.chapters
      .flatMap((chapter) => chapter.paragraphs)
      .map((p) => [
        p.n,
        p.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''),
      ]),
  );
  const placePatterns: Record<number, RegExp> = {
    0: /Нагуєвич/iu,
    1: /Ясениц/iu,
    2: /Дрогобич/iu,
    3: /Льв(?:ів|ов)/iu,
    4: /Борислав/iu,
    5: /Лолин/iu,
    6: /Коломи/iu,
    7: /Яблунів/iu,
    8: /Берез/iu,
    9: /Криворівн/iu,
    10: /Тухл/iu,
    11: /Чернівц/iu,
    12: /Женев/iu,
    13: /Відн/iu,
    14: /Краков/iu,
    15: /Ки(?:їв|єв)/iu,
    16: /Харков/iu,
    17: /Довгопол/iu,
  };
  for (const stop of story.stops) {
    const text = paragraphText.get(stop.paragraph) ?? '';
    expect(text, `stop p.${stop.paragraph} (${stop.town}) must name its place`).toMatch(
      placePatterns[stop.pin],
    );
  }

  const stopKyivUndated = story.stops.find((stop) => stop.paragraph === 103);
  expect(stopKyivUndated?.town).toBe('Київ');
  expect(stopKyivUndated?.approx).toBe(false);
});

test('Ivan Franko sources, unknown section, and photo credits remove dead notes, out-of-order jumps, legacy section titles, editorial residue, and raw English metadata (defect class: franko_sources_unknown_or_credit_editorial_residue_regression)', () => {
  const ev1 = story.sources.find((s) => s.id === 'ev1')!;
  const ev2 = story.sources.find((s) => s.id === 'ev2')!;
  const updates = story.sources.find((s) => s.id === 'updates')!;

  // All ev1 notes are contiguous 1..87 in exact narrative first-use order with zero unreferenced notes.
  const definedIds = ev1.body
    .map((block) => block.match(/^<div id="e(\d+)">/)?.[1])
    .filter((id): id is string => Boolean(id))
    .map(Number);
  expect(definedIds).toEqual(Array.from({ length: 87 }, (_, i) => i + 1));

  const seenFirstUse: number[] = [];
  const seenSet = new Set<number>();
  for (const p of story.chapters.flatMap((c) => c.paragraphs)) {
    for (const ref of p.evidenceRefs ?? []) {
      const n = Number(ref);
      if (!seenSet.has(n)) {
        seenSet.add(n);
        seenFirstUse.push(n);
      }
    }
  }
  expect(seenFirstUse).toEqual(definedIds);

  // Current section names in ev2, no legacy working titles anywhere in sources.
  const ev2Html = ev2.body.join('\n');
  expect(ev2Html).toContain('<h4>Рідні й близькі</h4>');
  expect(ev2Html).toContain('<h4>Тим часом у світі</h4>');
  expect(ev2Html).toContain('<h4>Що залишилося сьогодні</h4>');
  expect(ev2Html).toContain('<h4>Звідки ми це знаємо</h4>');
  const allSourcesHtml = story.sources.flatMap((s) => s.body).join('\n');
  expect(allSourcesHtml).not.toContain('Свої люди');
  expect(allSourcesHtml).not.toContain('Куди можна піти');
  expect(allSourcesHtml).not.toContain('Звідки ми знаємо');
  expect(updates.body.join('\n')).not.toContain('у вправі');
  expect(updates.body.join('\n')).not.toContain('нових записів');

  // Reader-facing «Що залишилося невідомим»: concise, no unmentioned topics or audit jargon.
  const unknownItems = [...story.unknown.matchAll(/<li>/g)];
  expect(unknownItems.length).toBe(12);
  expect(story.unknown).not.toMatch(
    /Джеджалик|москвофільств|Перепоховання|Інтернаціоналу|Докази 42|використаному раніше|залишено в доказах|не використано/iu,
  );

  // Photo credits localized in Ukrainian (no raw English dates or Creative Commons prose).
  const credits = [story.opening.credit, ...story.pictures.map((pic) => pic.credit)];
  for (const credit of credits) {
    expect(credit).not.toMatch(/15 January 2008|public domain|Unported|International/);
  }
  expect(story.opening.credit).toContain('Суспільне надбання');
  expect(story.pictures[0].credit).toContain('15 січня 2008 року');
  expect(story.pictures[1].credit).toContain('Архівна світлина');
});

test('Ivan Franko prose, glossary, world, visit links, recordings, and «Після розповіді» verbatim quotes match rendered-page review repairs (defect class: franko_prose_glossary_world_visit_media_or_exercise_quotes_regression)', async () => {
  const paragraphs = story.chapters.flatMap((c) => c.paragraphs);
  const fullProse = paragraphs
    .map((p) => p.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''))
    .join('\n');

  // Targeted prose repairs.
  expect(fullProse).toContain('забороняли друк українською');
  expect(fullProse).not.toContain('обмежували друк українською');
  expect(fullProse).toContain('Прожив на них три дні.');
  expect(fullProse).not.toContain('Прожив ними три дні.');
  expect(fullProse).toContain('У повісті монголи в Тухлі');
  expect(fullProse).toContain('не затвердило цього рішення');
  expect(fullProse).toContain('в листі з Довгополого');
  expect(fullProse).toContain('25-річчя його літературної праці');
  expect(fullProse).toContain('світоглядні суперечки');

  // Five new verified B2 glossary words present and linked in prose.
  const newWords = ['нада́рмо', 'при́крий', 'сухо́ти', 'докона́ти', 'гризо́та'];
  const linkedIndices = new Set(
    paragraphs
      .flatMap((p) => p.text)
      .filter((part): part is { word: number; label: string } => typeof part !== 'string')
      .map((part) => part.word),
  );
  for (const word of newWords) {
    const idx = story.glossary.findIndex((entry) => entry.word === word);
    expect(idx, `glossary missing ${word}`).toBeGreaterThan(-1);
    expect(linkedIndices.has(idx), `glossary word ${word} not linked in prose`).toBe(true);
  }

  // «Тим часом у світі», museum links in «Що залишилося сьогодні», and «Записи».
  expect(story.world).toHaveLength(4);
  const visitHtml = story.visit.join('\n');
  expect(visitHtml).toContain('https://dimfranka.lviv.ua/');
  expect(visitHtml).toContain('https://kamenyar.info/');
  expect(visitHtml).toContain('https://lviv-lychakiv.com.ua/');
  expect(story.media).toBeDefined();
  const mediaHtml = story.media!.join('\n');
  expect(mediaHtml).toContain('https://www.youtube.com/watch?v=51AH5J6Rmcw');
  expect(mediaHtml).toContain('https://www.youtube.com/watch?v=s55Q4jsTfpA');
  expect(mediaHtml).toContain(
    'https://hromadske.radio/podcasts/hromadska-hvylya/ivan-franko-komisar-chy-vil-ukrayinskoyi-literatury',
  );

  // «Після розповіді»: language notes for Olha & зрезигнований, and verbatim quotes in Stop 3 (#svidky).
  const container = await AstroContainer.create();
  const html = await container.renderToString(PersonPage as any, { props: { story, section } });
  const doc = parseHtml(html);

  expect(doc.querySelector('#m-n1')?.textContent).toContain('предложення');
  expect(doc.querySelector('#dvoie .gloss')?.textContent).toContain('Зрезигнований');

  const stop3Quotes = [...doc.querySelectorAll('#svidky [role="tabpanel"] blockquote')].map(
    (el) => el.textContent?.trim() ?? '',
  );
  expect(stop3Quotes).toHaveLength(6);
  for (const quote of stop3Quotes) {
    expect(quote, 'Stop 3 blockquote must be a direct quotation, not a paraphrase').toMatch(
      /^«.*»\.?$/u,
    );
  }
  expect(stop3Quotes[0]).toContain('адресованого мені листа від М. Драгоманова');
  expect(stop3Quotes[3]).toContain('Врятував Франка готельний слуга');
  expect(doc.querySelector('#svidky')?.textContent).not.toContain(
    'Через шістнадцять років після арешту Франко згадував',
  );
  expect(doc.querySelector('#svidky')?.textContent).not.toContain('Описує готельного слугу');
});
