// @vitest-environment node
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import sharp from 'sharp';
import { expect, test } from 'vitest';
import original from '../../src/data/bio/entries/ivan-sirko/entry.json';
import people from '../../src/data/bio/people.json';
import series from '../../src/data/bio/series.json';
import PersonPage, { getStaticPaths } from '../../src/pages/bio/[person].astro';
import { GET as markdown, getStaticPaths as markdownPaths } from '../../src/pages/bio/[person].md';
import { GET as llms } from '../../src/pages/llms.txt';
import { catalog, imagesFor } from '../../src/trail-post/bio/catalog';
import { SITE_ORIGIN } from '../../src/trail-post/bio/markdown';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const slug = 'ivan-sirko';
const story = storySchema.parse(original);
const paragraphs = story.chapters.flatMap((c) => c.paragraphs);
const prose = paragraphs.map((p) =>
  p.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''),
);

test('person 41 cannot disappear from the published sequence, HTML, Markdown or llms.txt', async () => {
  expect(original.published).toBe(true);
  expect(people).toContainEqual({ n: 41, name: 'Іван Сірко' });
  expect(series.order.filter((n) => [10, 41, 55].includes(n))).toEqual([10, 41, 55]);
  const { entries } = catalog();
  const i = entries.findIndex((entry) => entry.person === 41);
  expect(entries[i]).toMatchObject({ slug, title: 'Іван Сірко' });
  expect(entries[i - 1].next?.href).toBe('/bio/ivan-sirko/');
  expect(entries[i].next?.href).toBe('/bio/' + entries[i + 1].slug + '/');
  expect(getStaticPaths().map((route) => route.params.person)).toContain(slug);
  const route = markdownPaths().find((item) => item.params.person === slug);
  expect(route?.props.story.person).toBe(41);
  const response = await markdown(route as unknown as Parameters<typeof markdown>[0]);
  expect(response.status).toBe(200);
  const md = await response.text();
  expect(md).toContain('# Іван Сірко');
  expect(md).toContain('Кистю на грудях. [92]');
  expect(md).toContain('Л8. Людмила Крилова, Галина Лебединська й Сергій Сегеда');
  const index = await (await llms({} as Parameters<typeof llms>[0])).text();
  const row = index.split('\n').find((line) => line.includes('/bio/ivan-sirko.md'));
  expect(row).toContain('[Іван Сірко](' + SITE_ORIGIN + '/bio/ivan-sirko.md)');
  expect(row).toContain('[HTML](' + SITE_ORIGIN + '/bio/ivan-sirko/)');
  checkPublicText(md);
});

function checkPublicText(text: string) {
  expect(text).not.toMatch(
    /(?<!\p{L})Дб(?!\p{L})|b01b-|web-sources\.txt|panel2-|\.json\b|\b(?:scenes|people|places_terms|contradictions|too_thin|OPEN|EVIDENCE|AROUND)\b/u,
  );
  expect(text).not.toMatch(
    /[a-f\d]{8}_c(?:\d+|NNNN)|[\w-]+_s(?:\d{4}|NNNN)|(?<!\p{L})(?:Ш|Гл|Г|В|Я|Д|Н|ПВ|Щ|К|Л|Ав)\s+\d{4}\b/iu,
  );
  expect(text).not.toMatch(
    /Мовна перевірка|Перевірка змін і словника|Межа перевірки|stops me|оцінки 9\/10|git diff/i,
  );
  expect(text).not.toMatch(
    /sources\.|\b(?:query|verify|check|search)_[a-z_]+|3633:0|\b(?:6721|9603|\d{5,6})\b/i,
  );
}

test('approved story, euphony corrections, Ruin transitions, glossary and URL host filters survive conversion without editorial leaks (defect class: sirko_prose_transition_glossary_or_unverified_host_regression)', () => {
  validateReferences(story);
  expect(story.chapters).toHaveLength(11);
  expect(story.chapters[10].title).toBe('Два обличчя');
  expect(paragraphs.map((p) => p.n)).toEqual(Array.from({ length: 92 }, (_, i) => i + 1));
  // The 92 paragraphs after approved euphony edits, rr-sirko-1 reader fixes, Wikipedia removal,
  // and per-life rendered-page review fixes.
  expect(createHash('sha256').update(JSON.stringify(prose)).digest('hex')).toBe(
    '31d9d0642a52681057f5a528ebf2e203b1c29ededfa133009950fcb611c89bbe',
  );
  expect(prose[7]).toContain('воював разом із Богданом Хмельницьким');
  expect(prose[13]).toContain('в оповіді про похорон Сірка');
  expect(prose[15]).toContain('із сотню років');
  expect(prose[21]).toContain('Під час тих осінніх походів 1667 року, зокрема до Кафи');
  expect(prose[26]).toContain('А Запорожжям взялися порядкувати вдвох.');
  expect(prose[29]).toContain('А в київському архіві');
  expect(prose[29]).toContain('В описі документа це вмістилося в одне речення.');
  expect(prose[31]).toContain('із жінки');
  expect(prose[34]).toContain(
    'На Січі стався розкол: частина запорожців обрала собі іншого гетьмана — Петра Суховія',
  );
  expect(prose[35]).toContain('Сірко, який не пішов за Суховієм, прийшов гетьманові на порятунок.');
  expect(prose[38]).toContain('На той час він уже полишив Поділля');
  expect(prose[41]).toContain('коли Сірко був поза Січчю, на Лівобережжі');
  expect(prose[54]).toContain('А коли лави ворогів на вулицях порідшали');
  expect(prose[54]).toContain('із шаблями');
  expect(prose[56]).toContain('Далі Величко згадує');
  expect(prose[73]).toContain('із Сірком');
  expect(prose[75]).toContain('З ім’ям Сірка пов’язаний ще один лист.');
  expect(prose[87]).toContain(
    'Минуло майже вісімдесят років — і погляд Сірка спробували повернути вже не з натурників, а за черепом.',
  );
  expect(prose[90]).toContain('права рука похованого');

  // Verify blocked domains via URL hostname parsing plus plain lowercase substring checks
  // (no unanchored hostname regex alternation — PR #14197 review-of-record note).
  const rawEntry = JSON.stringify(original);
  const rawEntryLower = rawEntry.toLowerCase();
  expect(rawEntryLower).not.toContain('wikipedia.org');
  expect(rawEntryLower).not.toContain('ochakiv.mk.ua');
  for (const [rawUrl] of rawEntry.matchAll(/https?:\/\/[^"\\<>\s)]+/gi)) {
    const host = new URL(rawUrl).hostname.toLowerCase();
    expect(host === 'wikipedia.org' || host.endsWith('.wikipedia.org'), rawUrl).toBe(false);
    expect(host === 'ochakiv.mk.ua' || host.endsWith('.ochakiv.mk.ua'), rawUrl).toBe(false);
  }

  expect(story.unknown).toContain('історика XX століття Дмитра Дорошенка');
  expect(story.glossary).toHaveLength(30);
  const glossaryWords = story.glossary.map((item) => item.word);
  expect(glossaryWords).toEqual(
    expect.arrayContaining([
      'старши́на',
      'квати́рка',
      'віко́нниця',
      'дрючо́к',
      'підво́да',
      'повиту́ха',
      'при́ступ',
      'обляга́ти, облягти́',
      'бусурма́н',
      'порохови́й льох',
      'за́грава, загра́ва',
      'спа́ти',
    ]),
  );
  expect(story.stops).toHaveLength(40);
  const stopKeys = story.stops.map((stop) => `${stop.date} · ${stop.town}`);
  expect(new Set(stopKeys).size).toBe(story.stops.length);
  expect(story.stops.map((stop) => stop.town)).not.toEqual(
    expect.arrayContaining(['Місце народження', 'Родина', 'Запорожці']),
  );
  expect(story.maps).toHaveLength(3);
  for (const stop of story.stops) {
    if (stop.pin >= 0) expect(story.maps[stop.map]).toContain(`data-place="${stop.pin}"`);
  }
  expect(story.maps.join('')).not.toMatch(/Усерд|data-place="12"/);
  checkPublicText(rawEntry);
});

test('a misspelt Глібовськ credit in any biography misidentifies the textbook author', () => {
  const entries = import.meta.glob('../../src/data/bio/entries/*/entry.json', {
    eager: true,
    import: 'default',
  });
  expect(Object.values(entries)).toContainEqual(original);
  for (const [file, entry] of Object.entries(entries)) {
    expect(JSON.stringify(entry), file).not.toContain('Глібовськ');
  }
  expect(JSON.stringify(original).match(/Хлібовська/gu)).toHaveLength(13);
});

async function renderReader() {
  const container = await AstroContainer.create();
  const html = await container.renderToString(PersonPage as any, { props: { story } });
  const window = new Window();
  window.document.write(html);
  return window;
}

test('after-story reflections follow the Danylo interactive model with open questions, real historian debate, and no answer key or recall (defect class: sirko_practice_static_cards_recall_or_missing_historian_debate)', async () => {
  const window = await renderReader();
  try {
    const practice = window.document.querySelector('#practice')!;
    expect(practice.textContent).toContain('Правильних відповідей тут немає');
    expect(practice.textContent).not.toMatch(/правильна відповідь|відповідь\s*[:—]|абзац|звірте/iu);
    const stops = [...practice.querySelectorAll('section')];
    expect(stops.map((s) => s.querySelector('h2')?.textContent)).toEqual([
      'Одна мить, два голоси й тиша',
      'Хто це розповідає',
      'Двоє про одного',
    ]);
    expect(stops.every((s) => s.querySelectorAll('.ask').length === 1)).toBe(true);
    for (const stop of stops) {
      expect(stop.querySelector('.ask')!.textContent).toMatch(/\?$/u);
      expect(stop.querySelector('details.src > summary')?.textContent).toBe('Звідки ці слова');
    }

    // Stop 1 (#holosy): interactive card picker with two textual accounts + silence of captives.
    const holosy = practice.querySelector('#holosy')!;
    expect(holosy.querySelector('[data-pick="a"]')).not.toBeNull();
    expect(holosy.querySelectorAll('[data-pick="a"] button.card')).toHaveLength(3);
    expect(holosy.querySelector('#a-after')).not.toBeNull();
    expect(holosy.textContent).toMatch(/Величко.*Польська віршована хроніка.*Самі бранці/su);

    // Stop 2 (#svidok): interactive source-criticism card picker.
    const svidok = practice.querySelector('#svidok')!;
    expect(svidok.querySelector('[data-pick="c"]')).not.toBeNull();
    expect(svidok.querySelectorAll('[data-pick="c"] button.card')).toHaveLength(3);
    expect(svidok.querySelector('#c-after')).not.toBeNull();
    expect(svidok.textContent).toMatch(/Коховський.*Величко.*Історія Русів/su);

    // Stop 3 (#dvoie): real historian debate (Yavornytskyi vs Doroshenko) with tabs & counter-prompts.
    const dvoie = practice.querySelector('#dvoie')!;
    expect(dvoie.querySelector('[data-tabs]')).not.toBeNull();
    expect(dvoie.querySelectorAll('[role="tab"]')).toHaveLength(2);
    expect(dvoie.querySelectorAll('[role="tabpanel"]')).toHaveLength(2);
    expect(dvoie.querySelector('[data-choices="end"]')).not.toBeNull();
    expect(dvoie.querySelectorAll('[data-choices="end"] button[data-for]')).toHaveLength(3);
    expect(dvoie.querySelector('#end')).not.toBeNull();
    expect(dvoie.textContent).toMatch(/Дмитро Яворницький.*Дмитро Дорошенко/su);
    expect(practice.querySelector('footer')).not.toBeNull();
  } finally {
    await window.happyDOM.abort();
  }
});

test('every quotation after the story is attributed inside its own source disclosure without ghost paragraph links (defect class: sirko_practice_ghost_quote_or_unattributed_citation)', async () => {
  const window = await renderReader();
  try {
    const doc = window.document;
    const practice = doc.querySelector('#practice')!;
    for (const link of practice.querySelectorAll('a')) {
      expect(doc.querySelectorAll(link.getAttribute('href')!)).toHaveLength(1);
    }
    // No ghost links claiming absent verbatim quotes live inside §16 or §69.
    expect(practice.querySelectorAll('a[href="#a16"], a[href="#a69"]')).toHaveLength(0);
    expect(practice.textContent).not.toContain('Отож хай кожен розкаже свою думку щиро');

    for (const stop of practice.querySelectorAll('section')) {
      const srcItems = [...stop.querySelectorAll('details.src li')];
      expect(srcItems.length).toBeGreaterThanOrEqual(3);
      const srcQuotes = srcItems.map((li) => li.querySelector('q')?.textContent ?? '');
      const cardQuotes = [...stop.querySelectorAll('.card .say, blockquote')].map((el) =>
        el.textContent.replace(/^[«]|[»]$/gu, ''),
      );
      expect(cardQuotes.length).toBeGreaterThanOrEqual(3);
      for (const quote of cardQuotes) {
        const prefix = quote.slice(0, 28);
        expect(
          srcQuotes.some((sq) => sq.includes(prefix)),
          `Missing <details class="src"> attribution for "${quote}"`,
        ).toBe(true);
      }
    }
  } finally {
    await window.happyDOM.abort();
  }
});

test('footnote numbering ascends in visual page order and every story, people, and family link resolves cleanly (defect class: sirko_footnote_order_inversion_or_broken_reference)', async () => {
  const window = await renderReader();
  try {
    const doc = window.document;
    expect(doc.querySelectorAll('.par .fn')).toHaveLength(92);
    for (const { n } of paragraphs) {
      expect(doc.querySelector(`#a${n} .fn`)?.getAttribute('href')).toBe('#e' + n);
      expect(doc.querySelector(`#ev1 #e${n} span`)?.textContent?.trim().length).toBeGreaterThan(5);
    }
    const sectionLinks = doc.querySelectorAll('#ev2 h3 a');
    expect(Array.from(sectionLinks, (a) => a.getAttribute('href'))).toEqual([
      '#liudy',
      '#years',
      '#family',
      '#world',
      '#witness',
      '#now',
      '#sentence-source',
    ]);
    for (const link of doc.querySelectorAll('main a[href^="#ref-"], #ev2 a[href^="#"]')) {
      const href = link.getAttribute('href')!;
      expect(doc.querySelectorAll(href), href).toHaveLength(1);
    }

    // Visual order: #liudy renders before #family, so Л1–Л8 must precede Л9–Л10.
    expect(doc.querySelector('#liudy')?.textContent).toBe('Люди в цій історії');
    const peopleRows = doc.querySelectorAll('#liudy + ul li');
    expect(peopleRows).toHaveLength(8);
    const peopleText = [...peopleRows].map((li) => li.textContent).join('\n');
    expect(peopleText).toContain('Богдан і Юрій Хмельницькі та Іван Виговський');
    expect(peopleText).toContain('Веспасіан Коховський, Григорій Грабянка й Самійло Величко');
    expect(peopleText).toContain('Ілля Рєпін і Дмитро Яворницький');
    expect(peopleText).toContain(
      'Сірко допоміг йому під Підгайцями, а Собеський по смерті Сірка взяв під опіку його сина Романа.',
    );

    peopleRows.forEach((item, i) => {
      const anchor = item.querySelector('a')!;
      expect(anchor.textContent).toBe('Л' + (i + 1));
      const evidence = doc.querySelector('#ev2 ' + anchor.getAttribute('href'))!;
      expect(evidence.querySelector('strong')?.textContent).toBe(
        anchor.textContent + '. ' + item.querySelector('strong')!.textContent,
      );
    });

    expect(doc.querySelector('#family > summary')?.textContent).toBe('Рідні');
    expect(doc.querySelectorAll('#family .tree a')).toHaveLength(5);
    const familyAnchors = [...doc.querySelectorAll('#family a[href^="#ref-person"]')];
    expect(familyAnchors.map((a) => a.textContent)).toEqual(['Л9', 'Л9', 'Л10']);
    for (const anchor of familyAnchors) {
      const evidence = doc.querySelector('#ev2 ' + anchor.getAttribute('href'))!;
      expect(evidence.textContent).toMatch(/Мицик|Сегеда/);
    }

    // Confirm #liudy precedes #family in DOM order and Л-numbers strictly ascend across main.
    const liudyEl = doc.querySelector('#liudy')!;
    const familyEl = doc.querySelector('#family')!;
    expect(liudyEl.compareDocumentPosition(familyEl) & 4).toBe(4);
    const renderedPersonLabels = [...doc.querySelectorAll('main a[href^="#ref-person"]')].map((a) =>
      Number(a.textContent.replace('Л', '')),
    );
    for (let i = 1; i < renderedPersonLabels.length; i++) {
      expect(renderedPersonLabels[i]).toBeGreaterThanOrEqual(renderedPersonLabels[i - 1]);
    }
  } finally {
    await window.happyDOM.abort();
  }
});

test('map stops match named places without consecutive duplicate towns and limit Chortomlyk Sich repetition (defect class: sirko_map_stops_mismatch_or_duplicate_sequence)', () => {
  expect(story.stops).toHaveLength(40);
  const sichCount = story.stops.filter((s) => s.town === 'Чортомлицька Січ').length;
  expect(sichCount).toBeLessThanOrEqual(6);
  for (let i = 1; i < story.stops.length; i++) {
    expect(story.stops[i].town).not.toBe(story.stops[i - 1].town);
  }
  const stop85 = story.stops.find((s) => s.paragraph === 85);
  expect(stop85).toMatchObject({ town: 'Чортомлицька Січ', map: 1 });
  const stop29 = story.stops.find((s) => s.paragraph === 29);
  expect(stop29).toMatchObject({ town: 'Харків' });

  const placeAliases: Record<string, RegExp> = {
    'Чортомлицька Січ': /Січ|Запорожж/iu,
    Львів: /Льв/iu,
    Київ: /Києв|Київ/iu,
    'Степ понад Дніпром': /Криму|Величко не каже/iu,
  };
  for (const stop of story.stops) {
    const text = prose[stop.paragraph - 1];
    const matcher =
      placeAliases[stop.town] ?? new RegExp(stop.town.split(/[,\s]/u)[0].slice(0, 4), 'iu');
    expect(text, `Stop p.${stop.paragraph} (${stop.town}) not grounded in paragraph`).toMatch(
      matcher,
    );
  }
});

test('one sentence replaces the tripled Velychko panegyric and sources use concise citations with single-witness daggers (defect class: sirko_sentence_triple_repetition_or_bloated_sources)', () => {
  const sentenceText = story.sentence
    .map((part) => (typeof part === 'string' ? part : part.label))
    .join('');
  expect(sentenceText).toContain('при коші, на полі 2 серпня');
  expect(sentenceText).not.toContain('за батька свого шанувало');
  expect(story.sourceIntro).toContain('†');
  expect(story.sources.map((s) => s.title)).toContain('Праці та записи');
  const fullVelychkoImprint =
    /Самійло Величко, «Літопис», том другий, переклад Валерія Шевчука\. Київ, 1991\./gu;
  expect(JSON.stringify(original).match(fullVelychkoImprint)).toHaveLength(1);
  const daggerNotes = paragraphs.filter((p) => (p.evidence ?? '').includes('†'));
  expect(daggerNotes.length).toBeGreaterThanOrEqual(20);
  expect(paragraphs[66].evidence).toContain('Спіте');
  expect(paragraphs[80].evidence).toContain('цьогобічному');
});

test('years timeline, world context, witness framing, stone caption and visit museum link match rendered-page fixes (defect class: sirko_apparatus_coverage_caption_or_visit_link_regression)', () => {
  expect(story.years).toHaveLength(12);
  expect(story.years.map((y) => y.date)).toEqual(
    expect.arrayContaining(['Близько 1618', '1648', '1664', '1667', '1668', '1–2 серпня 1680']),
  );
  const yearLinks = story.years.map((y) => y.link);
  expect(yearLinks).toContain('Кватирка ↗');
  expect(yearLinks).toContain('Куди кому додому ↗');

  const world = story.world ?? [];
  expect(world).toHaveLength(3);
  expect(world[0]).toContain('<strong>1648.</strong>');
  expect(world[1]).toContain('<strong>1652.</strong>');
  expect(world[2]).toContain('<strong>1666.</strong>');
  expect(world.join('\n')).not.toContain('Собеський');

  expect(story.witness).toHaveLength(4);
  expect(story.witness[3]).toContain('XIX–XX століттях');

  const stonePic = story.pictures.find((p) => p.file === 'stone');
  expect(stonePic?.caption).toContain('Сторожовій могилі');
  expect(stonePic?.caption).toContain('1680');

  const visitHtml = story.visit.join('\n');
  expect(visitHtml).toContain('https://www.museum.dp.ua/uk/');
});

test('all four credited illustrations keep their original WebP dimensions at both densities (defect class: sirko_cover_or_illustration_webp_dimensions_drift)', async () => {
  const files = imagesFor({ ...story, slug, published: true, person: 41 });
  expect(files).toHaveLength(8);
  expect(story.opening).toMatchObject({ file: 'merefa', width: 360, height: 480 });
  expect(await sharp(join('src/data/bio/entries', slug, 'merefa.webp')).metadata()).toMatchObject({
    format: 'webp',
    width: 360,
    height: 480,
  });
  expect(
    await sharp(join('src/data/bio/entries', slug, 'merefa@2x.webp')).metadata(),
  ).toMatchObject({
    format: 'webp',
    width: 720,
    height: 960,
  });
  for (const [i, image] of [story.opening, ...story.pictures].entries()) {
    expect(image.credit).toContain('commons.wikimedia.org');
    expect(image.credit).toContain(image.file === 'repin' ? 'Суспільне надбання' : 'CC BY-SA 4.0');
    // The supplied higher-density files round odd source heights independently.
    const doubleHeight = [960, 887, 651, 731][i];
    for (const scale of [1, 2]) {
      const file = join('src/data/bio/entries', slug, files[2 * i + scale - 1]);
      expect(await sharp(file).metadata()).toMatchObject({
        format: 'webp',
        width: image.width * scale,
        height: scale === 1 ? image.height : doubleHeight,
      });
    }
  }
});

test('maps[1] places Chortomlyk Sich SSE of Kapulivka, Nikopol on the right bank east of Sich, and Hrushivka east of Nikopol without the 1956 Kakhovka Reservoir fill (defect class: sirko_map1_wrong_settlement_order_or_reservoir_anachronism)', () => {
  const map1 = story.maps[1];
  expect(map1).toContain('viewBox="0 0 360 292"');
  expect(map1).not.toContain('V300 H-10Z');
  const pinCenter = (place: number) => {
    const match = map1.match(
      new RegExp(
        `<g data-place="${place}">[\\s\\S]*?<circle class="pin" cx="([\\d.]+)" cy="([\\d.]+)"`,
      ),
    );
    expect(match, `missing pin data-place="${place}"`).not.toBeNull();
    return { cx: Number(match![1]), cy: Number(match![2]) };
  };
  const sich = pinCenter(13);
  const kapulivka = pinCenter(19);
  const hrushivka = pinCenter(20);
  const nikopol = pinCenter(18);
  expect(sich.cy).toBeGreaterThan(kapulivka.cy);
  expect(sich.cx).toBeGreaterThan(kapulivka.cx);
  expect(nikopol.cx).toBeGreaterThan(sich.cx);
  expect(hrushivka.cx).toBeGreaterThan(nikopol.cx);
  for (const pin of [kapulivka, sich, nikopol, hrushivka]) {
    expect(pin.cx).toBeGreaterThan(15);
    expect(pin.cx).toBeLessThan(345);
    expect(pin.cy).toBeGreaterThan(15);
    expect(pin.cy).toBeLessThan(277);
  }
  const textAnchors = [...map1.matchAll(/<text\b[^>]*\bx="([\d.]+)"[^>]*\by="([\d.]+)"/g)];
  expect(textAnchors.length).toBeGreaterThanOrEqual(6);
  for (const [, rawX, rawY] of textAnchors) {
    const x = Number(rawX);
    const y = Number(rawY);
    expect(x).toBeGreaterThan(10);
    expect(x).toBeLessThan(350);
    expect(y).toBeGreaterThan(15);
    expect(y).toBeLessThan(285);
  }
});

test('visit opens with the standard Куди можна поїхати heading and media lists verified non-Wikipedia recordings (defect class: sirko_missing_visit_heading_or_unverified_media_records)', async () => {
  expect(story.visit[0]).toBe('<h3>Куди можна поїхати</h3>');
  expect(story.media?.length).toBeGreaterThanOrEqual(2);
  const mediaHtml = story.media!.join('\n');
  expect(mediaHtml.toLowerCase()).not.toContain('wikipedia.org');
  const records = [...mediaHtml.matchAll(/<a class="record" href="(https:\/\/[^"]+)">/g)];
  expect(records.length).toBeGreaterThanOrEqual(2);
  for (const [, href] of records) {
    const host = new URL(href).hostname.toLowerCase();
    expect(host === 'wikipedia.org' || host.endsWith('.wikipedia.org')).toBe(false);
    expect(href.toLowerCase()).not.toContain('wikipedia.org');
  }
  const window = await renderReader();
  try {
    const doc = window.document;
    expect(doc.querySelector('#now ~ h3')?.textContent).toBe('Куди можна поїхати');
    const mediaHeading = doc.querySelector('#media');
    expect(mediaHeading?.textContent).toBe('Записи');
    const renderedRecords = [...doc.querySelectorAll('.notes a.record')];
    expect(renderedRecords.length).toBe(records.length);
    for (const record of renderedRecords) {
      expect(mediaHeading!.compareDocumentPosition(record) & 4).toBe(4);
    }
  } finally {
    await window.happyDOM.abort();
  }
});
