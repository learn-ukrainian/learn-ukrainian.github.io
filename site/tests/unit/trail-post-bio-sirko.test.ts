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
  expect(md).toContain('Л9. Людмила Крилова');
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

test('approved story, euphony corrections and source distinctions survive conversion without editorial leaks', () => {
  validateReferences(story);
  expect(story.chapters).toHaveLength(11);
  expect(paragraphs.map((p) => p.n)).toEqual(Array.from({ length: 92 }, (_, i) => i + 1));
  // The 92 paragraphs after approved euphony edits, rr-sirko-1 reader fixes, and Wikipedia removal.
  expect(createHash('sha256').update(JSON.stringify(prose)).digest('hex')).toBe(
    '37a71239825737bff1eb927c163a5f537fcb07c212df43dc7a1fb755deaf5faa',
  );
  expect(prose[7]).toContain('воював разом із Богданом Хмельницьким');
  expect(prose[13]).toContain('в оповіді про похорон Сірка');
  expect(prose[15]).toContain('із сотню років');
  expect(prose[26]).toContain('А Запорожжям взялися порядкувати вдвох.');
  expect(prose[31]).toContain('із жінки');
  expect(prose[54]).toContain('із шаблями');
  expect(prose[73]).toContain('із Сірком');
  expect(prose[90]).toContain('права рука похованого');
  expect(JSON.stringify(original)).not.toMatch(/wikipedia\.org|ochakiv\.mk\.ua/i);
  expect(story.unknown).toContain('історика XX століття Дмитра Дорошенка');
  expect(story.glossary).toHaveLength(18);
  expect(story.stops).toHaveLength(47);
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
  checkPublicText(JSON.stringify(original));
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
  expect(JSON.stringify(original).match(/Хлібовська/gu)).toHaveLength(10);
});

async function renderReader() {
  const container = await AstroContainer.create();
  const html = await container.renderToString(PersonPage as any, { props: { story } });
  const window = new Window();
  window.document.write(html);
  return window;
}

test('recall questions or an answer key replace the three open reflections after the story', async () => {
  const window = await renderReader();
  try {
    const practice = window.document.querySelector('#practice')!;
    expect(practice.textContent).toContain('Правильних відповідей тут немає');
    expect(
      practice.querySelector('button, .answer, [data-pick], [data-reveal], [data-choices]'),
    ).toBeNull();
    expect(practice.textContent).not.toMatch(/правильна відповідь|відповідь\s*[:—]|абзац|звірте/iu);
    const stops = [...practice.querySelectorAll('section')];
    expect(stops.map((s) => s.querySelector('h2')?.textContent)).toEqual([
      'Одна мить, три голоси',
      'Хто це розповідає',
      'Двоє про одного',
    ]);
    expect(practice.textContent.match(/\?/gu)).toHaveLength(3);
    const prompts = [/для вас звучить/u, /для вас найпереконливіша/u, /ви провели б межу/u];
    for (const [index, stop] of stops.entries()) {
      expect(stop.querySelectorAll('.ask')).toHaveLength(1);
      const question = stop.querySelector('.ask')!.textContent;
      expect(question).toMatch(prompts[index]);
      expect(question).toMatch(/\?$/u);
    }
    expect(stops[0].textContent).toMatch(/1675.*Величк.*польській.*самих бранців/su);
    expect(stops[1].textContent).toMatch(/Коховський.*Величко.*Історія Русів/su);
    expect(stops[2].textContent).toMatch(/Конотоп.*Підгайц.*Руїн/su);
  } finally {
    await window.happyDOM.abort();
  }
});

test('a quotation after the story is missing from its own note or points to a different source', async () => {
  const window = await renderReader();
  try {
    const doc = window.document;
    const practice = doc.querySelector('#practice')!;
    for (const link of practice.querySelectorAll('a')) {
      expect(doc.querySelectorAll(link.getAttribute('href')!)).toHaveLength(1);
    }
    for (const stop of practice.querySelectorAll('section')) {
      const quotes = [...stop.querySelectorAll('a[href^="#e"]')].filter((a) =>
        a.textContent.includes('«'),
      );
      const citeTitles = [...stop.querySelectorAll('cite')].filter((c) =>
        c.textContent.includes('«'),
      );
      expect(quotes.length).toBeGreaterThan(0);
      expect(stop.textContent.match(/«/gu)).toHaveLength(quotes.length + citeTitles.length);
      for (const quote of quotes) {
        const target = quote.getAttribute('href')!;
        expect(quote.textContent).toMatch(/^«[^«»]+»$/u);
        expect(doc.querySelector(`#ev1 ${target} span`)?.textContent, target).toContain(
          quote.textContent,
        );
      }
    }
  } finally {
    await window.happyDOM.abort();
  }
});

test('each story and people link opens its own evidence and the Crimea comparison points to two relevant accounts', async () => {
  const window = await renderReader();
  try {
    const doc = window.document;
    expect(doc.querySelectorAll('.par .fn')).toHaveLength(92);
    for (const { n } of paragraphs) {
      expect(doc.querySelector(`#a${n} .fn`)?.getAttribute('href')).toBe('#e' + n);
      expect(doc.querySelector(`#ev1 #e${n} span`)?.textContent).toMatch(/«|ЦДІАК|Яворницький/);
    }
    const sectionLinks = doc.querySelectorAll('#ev2 h3 a');
    expect(Array.from(sectionLinks, (a) => a.getAttribute('href'))).toEqual([
      '#years',
      '#family',
      '#liudy',
      '#world',
      '#now',
      '#witness',
      '#sentence-source',
    ]);
    for (const link of doc.querySelectorAll('main a[href^="#ref-"], #ev2 a[href^="#"]')) {
      const href = link.getAttribute('href')!;
      expect(doc.querySelectorAll(href), href).toHaveLength(1);
    }
    expect(doc.querySelector('#family > summary')?.textContent).toBe('Рідні');
    expect(doc.querySelectorAll('#family .tree a')).toHaveLength(5);
    const familyAnchors = [...doc.querySelectorAll('#family a[href^="#ref-person"]')];
    expect(familyAnchors.map((a) => a.textContent)).toEqual(['Л1', 'Л1', 'Л2']);
    for (const anchor of familyAnchors) {
      const evidence = doc.querySelector('#ev2 ' + anchor.getAttribute('href'))!;
      expect(evidence.textContent).toMatch(/«|Сегеда/);
    }
    expect(doc.querySelector('#liudy')?.textContent).toBe('Люди в цій історії');
    const peopleRows = doc.querySelectorAll('#liudy + ul li');
    expect(peopleRows).toHaveLength(7);
    peopleRows.forEach((item, i) => {
      const anchor = item.querySelector('a')!;
      expect(anchor.textContent).toBe('Л' + (i + 3));
      const evidence = doc.querySelector('#ev2 ' + anchor.getAttribute('href'))!;
      expect(evidence.querySelector('strong')?.textContent).toBe(
        anchor.textContent + '. ' + item.querySelector('strong')!.textContent,
      );
      expect(evidence.textContent).toMatch(/«|Сегеда/);
    });
    const comparison = doc.querySelector('#svidok')!;
    expect(comparison.querySelector('a[href="#a73"]')?.textContent).toContain(
      'з татарами по-сусідськи',
    );
    expect(comparison.querySelector('a[href="#e15"]')?.textContent).toContain(
      'ніби Сірко вже напав',
    );
    expect(comparison.textContent).toContain('жодної з них він не програв');
    expect(comparison.textContent).toContain('за сотню років по смерті Сірка');
  } finally {
    await window.happyDOM.abort();
  }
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
