// @vitest-environment node
import { createHash } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import sharp from 'sharp';
import { expect, test } from 'vitest';
import original from '../../src/data/bio/entries/viktoriia-amelina/entry.json';
import people from '../../src/data/bio/people.json';
import series from '../../src/data/bio/series.json';
import PersonPage, { getStaticPaths } from '../../src/pages/bio/[person].astro';
import {
  GET as getMarkdown,
  getStaticPaths as markdownPaths,
} from '../../src/pages/bio/[person].md';
import { getStaticPaths as imagePaths } from '../../src/pages/bio/[person]/[image]';
import { GET as getLlms } from '../../src/pages/llms.txt';
import { catalog, imagesFor } from '../../src/trail-post/bio/catalog';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const slug = 'viktoriia-amelina';
const story = storySchema.parse(original);
const paragraphs = story.chapters.flatMap((chapter) => chapter.paragraphs);
const digest = (value: unknown) => createHash('sha256').update(JSON.stringify(value)).digest('hex');

test('published Amelina cannot disappear from the series, routes, images or llms.txt', async () => {
  expect(original.published).toBe(true);
  expect(original.person).toBe(192);
  expect(people).toContainEqual({ n: 192, name: 'Вікторія Амеліна' });
  expect(story.title).toBe('Вікторія Амеліна');
  const reserved = [10, 41, 55, 76, 121, 165, 192];
  expect(series.order.filter((id) => reserved.includes(id))).toEqual(reserved);
  const entries = catalog().entries;
  const entry = entries.find((item) => item.person === 192)!;
  expect(entry).toMatchObject({ slug, title: story.title, published: true });
  expect(entries.map((item) => item.person)).toEqual(
    series.order.filter((id) => entries.some((item) => item.person === id)),
  );
  for (const paths of [getStaticPaths(), markdownPaths()]) {
    expect(paths.filter((path) => path.params.person === slug)).toHaveLength(1);
  }
  const images = imagesFor(entry);
  expect(
    imagePaths()
      .filter((path) => path.params.person === slug)
      .map((path) => path.params.image),
  ).toEqual(images);
  const index = await getLlms({} as Parameters<typeof getLlms>[0]);
  const checkIndex = (text: string) => {
    const line = text.split('\n').find((row) => row.includes('[' + story.title + ']'));
    expect(line).toContain('/bio/' + slug + '.md)');
    expect(line).toContain('/bio/' + slug + '/)');
  };
  checkIndex(await index.text());
  if (existsSync('dist')) {
    checkIndex(readFileSync('dist/llms.txt', 'utf8'));
    for (const file of [
      slug + '.md',
      join(slug, 'index.html'),
      ...images.map((image) => join(slug, image)),
    ]) {
      expect(existsSync(join('dist/bio', file)), file).toBe(true);
    }
  }
});

test('Amelina chapter boundaries, verse, prose and quoted evidence cannot drift from the approved text', () => {
  validateReferences(story);
  expect(story.era).toBe('ochre');
  expect(story.chapters.map((chapter) => chapter.paragraphs.length)).toEqual([
    9, 20, 22, 30, 20, 15,
  ]);
  expect(paragraphs).toHaveLength(116);
  expect(paragraphs.filter((p) => p.verse).map((p) => p.n)).toEqual([57]);
  // JSON array of the approved paragraphs, retaining line breaks in the four-line poem.
  const prose = paragraphs.map((p) =>
    p.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''),
  );
  expect(digest(prose)).toBe('6b499651980b28bb457036937534d8346fbb9bf8ae4567e5b8bddc2e47e98d25');
  expect(paragraphs.every((p) => p.evidence === undefined && Boolean(p.evidenceRefs?.length))).toBe(
    true,
  );
  expect(prose[20]).toContain('Його батьки були полонізованими євреями.');
  const ev1 = story.sources.find((source) => source.id === 'ev1')!;
  expect(ev1.body.find((block) => block.includes('id="e21"'))).toContain(
    'Родина Лемів мала єврейське коріння',
  );
  expect(story.glossary).toHaveLength(23);
  expect(digest(story.glossary)).toBe(
    'cf92dea47f91feba4f87650e16c3994b22ce10604bc853444f3375eddd24ed2e',
  );
  expect(story.stops).toHaveLength(22);
  expect(digest(story.stops)).toBe(
    '7da2087407a52bdd6c2699d3f66a8a41a9536a9d3bd56364d55be4cf7e9b460f',
  );
});

test('Amelina HTML and Markdown hide editorial codes and keep reader targets intact', async () => {
  const container = await AstroContainer.create();
  const html = await container.renderToString(PersonPage, { props: { story } });
  const window = new Window();
  try {
    const doc = window.document;
    doc.write(html);
    const route = markdownPaths().find((path) => path.params.person === slug)!;
    expect(route).toBeDefined();
    const response = await getMarkdown(route as Parameters<typeof getMarkdown>[0]);
    expect(response.status).toBe(200);
    const markdown = await response.text();
    const open = doc.querySelector('#open')!;
    const questions = markdown
      .split('## Що залишилося невідомим')[1]
      ?.split('## Що залишилося сьогодні')[0];
    expect(open.querySelectorAll('li')).toHaveLength(9);
    // Naming the sources must preserve the references behind each statement.
    expect(
      Array.from(open.querySelectorAll('a[href^="#ref"]'), (link) => link.getAttribute('href')),
    ).toEqual([1, 6, 20, 1, 3, 12, 23, 3, 8, 9, 10, 8, 9, 13, 11, 6, 13].map((n) => '#ref' + n));
    expect(doc.querySelector('#lex')).toBeNull();
    expect(doc.querySelector('img[src="amelina.webp"]')?.getAttribute('alt')).toContain(
      'Вікторії Амеліної',
    );
    for (const text of [open.textContent, questions]) {
      expect(text).toContain('Софією Челяк');
      expect(text).not.toMatch(/(?<!\p{L})[АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТФХЦ](?!\p{L})/u);
    }
    for (const text of [html, markdown]) {
      expect(text).not.toMatch(
        /№\s*\d{5,}|копія slovnyk\.me|Unicode|<code\b|дев'ятеро|\x60дев’ятеро\x60/iu,
      );
      expect(text).not.toMatch(
        /скриня скриню|світлині світлини|рукопису рукописи|Голодомор Голодомору/u,
      );
      expect(text).toContain('вра́зливість, вразли́вість');
      expect(text).toContain('дев’ятеро говорять');
      expect(text).toContain('Амеліна пояснює: «Це питання');
      expect(text).toContain('додавала: «Це питання');
      for (const clause of [
        'сказала так',
        'говорила так',
        'Вікторія відповіла',
        'сказала про подругу',
      ]) {
        expect(text).toContain(clause + ':');
      }
    }
    expect(doc.querySelectorAll('.geo')).toHaveLength(5);
    expect(doc.querySelectorAll('[data-place] title')).toHaveLength(14);
    expect(doc.querySelector('[data-place="10"] title')?.textContent).toBe(
      'Донецьк · Обласний центр, орієнтир на карті',
    );
    expect(doc.querySelector('#geog')?.textContent).toContain('Обласний центр, орієнтир на карті');
    expect(doc.querySelector('#geog')?.textContent).not.toContain('Олена Стяжкіна');
    for (const stop of story.stops) {
      // Negative pins show a region without suggesting an exact location.
      if (stop.pin >= 0) expect(story.maps[stop.map]).toContain(`data-place="${stop.pin}"`);
    }
    expect(doc.querySelectorAll('.par .fn')).toHaveLength(116);
    expect(doc.querySelectorAll('#ev1 .inside > div[id^="e"]')).toHaveLength(75);
    expect(doc.querySelectorAll('#ev0 li')).toHaveLength(27);
    expect(doc.querySelectorAll('#ev0 li a[href^="https://"]')).toHaveLength(27);
    for (const note of doc.querySelectorAll('#ev1 .inside > div[id^="e"], #ev2 li, #open li')) {
      expect(note.textContent).not.toMatch(/(?:[А-ЯІЇЄҐ], |у рядку )\d{2,}/u);
      for (const link of note.querySelectorAll('a[href^="#ref"]')) {
        const target = doc.querySelector(link.getAttribute('href')!);
        if (note.closest('#open')) {
          expect(target?.closest('#ev0')).toBeTruthy();
          expect(questions).toContain(link.textContent);
        } else {
          expect(target?.querySelector('strong')?.textContent).toBe(link.textContent);
        }
      }
    }
    for (const n of [85, 86, 87]) {
      expect(paragraphs.find((p) => p.n === n)?.evidenceRefs).toContain('85-87');
    }
    const trains = doc.getElementById('e85-87')!;
    expect(trains.textContent).toContain('Перестрибуючи з потягу на потяг');
    expect(trains.querySelector('a[href="#ref3"]')?.textContent).toBe('В');
    expect(doc.querySelectorAll('#years .dates li')).toHaveLength(13);
    expect(doc.querySelectorAll('#family li')).toHaveLength(12);
    const words = Array.from(doc.querySelectorAll('.par .word'), (button) =>
      Number(button.getAttribute('data-word')),
    );
    expect(new Set(words)).toEqual(new Set(story.glossary.keys()));
    expect(doc.querySelectorAll('#practice section')).toHaveLength(3);
    // Without the reader's icon size, each exercise ornament fills the entire column.
    expect(doc.querySelectorAll('#practice .kind svg.lozenge')).toHaveLength(3);
    expect(doc.querySelectorAll('#practice [data-pick] .card')).toHaveLength(3);
    expect(doc.querySelectorAll('#practice [data-reveal]')).toHaveLength(0);
    expect(
      Array.from(doc.querySelectorAll('#slovo [role="tab"]'), (tab) =>
        tab.getAttribute('aria-controls'),
      ),
    ).toEqual(['p-virshi', 'p-dity', 'p-rukopys']);
    expect(doc.querySelector('#practice [data-choices]')?.getAttribute('data-choices')).toBe(
      'pravosuddia-end',
    );
    for (const link of doc.querySelectorAll('.story a[href^="#"], .story [aria-controls]')) {
      const id = link.getAttribute('aria-controls') ?? link.getAttribute('href')!.slice(1);
      expect(doc.getElementById(id), id).not.toBeNull();
    }
  } finally {
    await window.happyDOM.abort();
  }
});

test('Amelina «Після розповіді» uses the open 3-stop Danylo model with no Yes/No quiz or stale template labels (defect class: amelina_quiz_or_template_labels_reintroduced)', async () => {
  expect(story.exercises).toHaveLength(6);
  const joined = story.exercises!.join('\n');
  expect(story.exercises![0]).toContain('Правильних відповідей тут немає');
  expect(story.exercises![1]).toContain('<nav aria-label="Три зупинки">');
  expect(story.exercises![5]).toMatch(/^<footer>[\s\S]*<\/footer>$/);
  for (const staleLabel of ['Порівняння варіантів', 'Оцінка джерела', 'Дискусія']) {
    expect(joined).not.toContain(staleLabel);
  }
  expect(joined).not.toMatch(/<p>(?:Так|Ні)\./u);
  expect(joined).not.toContain('Виберіть відповідь і звірте її з оповіддю');
  expect(joined).toContain('id="dim"');
  expect(joined).toContain('id="slovo"');
  expect(joined).toContain('id="pravosuddia"');
});

test('Amelina links Kyiv to ESU article-11194, keeps Stop 2 free of recall reveals, and preserves interview order and verse lineation (defect class: amelina_wrong_esu_or_recall_reveal_or_quote_drift)', () => {
  // F1: Kyiv map source must point to ESU article-11194 (city of Kyiv), not article-11195.
  const geog = story.sources.find((source) => source.id === 'geog')!.body.join('\n');
  expect(geog).toContain('https://esu.com.ua/article-11194');
  expect(geog).not.toContain('https://esu.com.ua/article-11195');

  const stop1 = story.exercises![2];
  const stop2 = story.exercises![3];

  // F2: Stop 2 invites interpretation alongside quoted evidence, with no recall prompt or answer reveal.
  expect(stop2).not.toContain('data-reveal');
  expect(stop2).not.toContain('class="answer"');
  expect(stop2).not.toContain('А що вона написала про порятунок чужого рукопису?');
  expect(stop2).toContain('id="p-rukopys"');
  expect(stop2).toContain('«намагатися щось передати світу і не змогти»');
  expect(stop2).toContain('«А поки письменника читають, він живий».');

  // F3: Stop 1 does not falsely claim immediacy; Stop 2 preserves the exact verse line break from paragraph 57 without an inserted slash.
  expect(stop1).not.toContain('Відразу після цих слів');
  const verse = paragraphs.find((p) => p.n === 57)!.text.join('');
  const verseLines = verse.split('\n').slice(2);
  expect(verseLines).toEqual([
    'і всі його мертві — це мої мертві',
    'і всі вцілілі — це мої сестри',
  ]);
  const expectedBreak = verseLines.join('<br>');
  expect(stop2).not.toContain('мої мертві / і всі вцілілі');
  expect(stop2).toContain(`<blockquote>«${expectedBreak}»</blockquote>`);
  expect(stop2).toContain(`<q>${expectedBreak}</q>`);
});

test('Amelina removes the duplicate sources.lex glossary and fixes the duplicate Карта heading (defect class: amelina_duplicate_lex_or_karta_heading)', async () => {
  expect(story.sources.some((source) => source.id === 'lex')).toBe(false);
  expect(JSON.stringify(story)).not.toContain('#lex');
  const geog = story.sources.find((source) => source.id === 'geog')!;
  expect(geog.title).toBe('До карти');
  const route = markdownPaths().find((path) => path.params.person === slug)!;
  const markdown = await (await getMarkdown(route as Parameters<typeof getMarkdown>[0])).text();
  const kartaHeadings = markdown.split('\n').filter((line) => line.trim() === '### Карта');
  expect(kartaHeadings).toHaveLength(1);
});

test('Amelina groups identical paragraph notes into ordered ranges with one consistent prefix style (defect class: amelina_unmerged_adjacent_notes_or_inconsistent_prefix)', () => {
  const ev1 = story.sources.find((source) => source.id === 'ev1')!;
  expect(ev1.body).toHaveLength(75);
  const refFor = (n: number) => paragraphs.find((p) => p.n === n)?.evidenceRefs;
  expect([refFor(1), refFor(2), refFor(3)]).toEqual([['1-42'], ['2-42'], ['3']]);
  expect([refFor(4), refFor(5)]).toEqual([['4-5'], ['4-5']]);
  expect([refFor(16), refFor(17)]).toEqual([['12-16', '16-17'], ['16-17']]);
  expect([refFor(53), refFor(54), refFor(55), refFor(56)]).toEqual([
    ['53-56'],
    ['53-56'],
    ['53-56'],
    ['53-56'],
  ]);
  expect([refFor(88), refFor(89), refFor(90), refFor(91), refFor(92)]).toEqual([
    ['88-92'],
    ['88-92'],
    ['88-92'],
    ['88-92'],
    ['88-92'],
  ]);

  const stripPrefix = (block: string) =>
    block
      .replace(
        /^<div[^>]*><span class="back">[\s\S]*?<\/span><p><strong>Абзац(?:и)?\s+\d+(?:–\d+)?(?:,\s*\d+(?:–\d+)?)*\.\s*/,
        '',
      )
      .replace(/<\/p><\/div>$/, '');

  const seen = new Set<string>();
  for (let i = 0; i < ev1.body.length; i += 1) {
    expect(ev1.body[i]).toMatch(/<p><strong>Абзац(?:и)?\s+\d+(?:–\d+)?(?:,\s*\d+(?:–\d+)?)*\.\s+/u);
    expect(ev1.body[i]).not.toContain(' \u2013 ');
    expect(ev1.body[i]).not.toContain('<br><br>');
    const normalized = stripPrefix(ev1.body[i]);
    expect(seen.has(normalized), `duplicate note at index ${i}`).toBe(false);
    seen.add(normalized);
  }
});

test('Amelina cites authoritative Ukrainian sources with zero uk.wikipedia.org URLs (defect class: amelina_unjustified_wikipedia_links)', () => {
  const serialized = JSON.stringify(story);
  for (const [url] of serialized.matchAll(/https?:\/\/[^\s"'<>\\()]+/gi)) {
    expect(new URL(url).hostname.toLowerCase(), url).not.toBe('uk.wikipedia.org');
  }
  const ev0 = story.sources.find((source) => source.id === 'ev0')!.body.join('\n');
  const geog = story.sources.find((source) => source.id === 'geog')!.body.join('\n');
  expect(ev0).toContain('resource.history.org.ua');
  expect(ev0).toContain('esu.com.ua');
  expect(geog).toContain('resource.history.org.ua');
  expect(geog).toContain('esu.com.ua');
});

test('Amelina photographs retain both WebP sizes, authors, years and licences', async () => {
  const files = imagesFor({ ...story, person: 192, slug, published: true });
  const pictures = [story.opening, ...story.pictures];
  const expected = [
    ['amelina', 300, 450, 'Osabadash · 2015', 'CC BY-SA 4.0'],
    ['lviv', 720, 472, 'George Chernilevsky · 2015', 'Public Domain'],
    ['niu', 380, 285, 'ApprentiDiderot · 2019', 'CC BY-SA 4.0'],
    ['vakulenko', 380, 569, 'Марія Лисицька-Бескорса · 2020', 'CC BY-SA 4.0'],
  ] as const;
  expect(files).toHaveLength(8);
  for (const [i, [file, width, height, author, licence]] of expected.entries()) {
    const picture = pictures[i];
    expect(picture).toMatchObject({ file, width, height });
    for (const text of [picture.credit, picture.caption]) {
      expect(text).toContain('https://commons.wikimedia.org/wiki/File:');
      expect(text).toContain(author);
      expect(text).toContain(licence);
    }
    for (const scale of [1, 2]) {
      const path = join('src/data/bio/entries', slug, files[2 * i + scale - 1]);
      expect(await sharp(path).metadata()).toMatchObject({
        format: 'webp',
        width: width * scale,
        height: height * scale,
      });
    }
  }
});

test('Amelina family list links Tetiana Teren to her first appearance (¶78) and groups relatives before friends/colleagues (defect class: amelina_broken_family_first_appearance_link)', () => {
  const list = story.family.list!;
  const teren = list.find((item) => item.includes('Тетяна Терен'))!;
  expect(teren).toContain('href="#a78"');
  expect(teren).toContain('Абзац 78 ↗');
  expect(teren).not.toContain('#a99');

  // Relatives from the story appear first, followed by non-relatives in ascending paragraph order.
  expect(list.slice(0, 4).map((item) => item.match(/<strong>([^<]+)<\/strong>/)?.[1])).toEqual([
    'Батьки Вікторії.',
    'Дід зі Слобожанщини.',
    'Алекс.',
    'Син Вікторії.',
  ]);
  const nonRelativeRefs = list.slice(4).map((item) => Number(item.match(/href="#a(\d+)"/)?.[1]));
  expect(nonRelativeRefs).toEqual([...nonRelativeRefs].sort((a, b) => a - b));
});

test('Amelina unifies inner quotes to „…“, fixes «з письменницькою» euphony, clarifies ¶3 year, and modernizes the «руко́пис» gloss (defect class: amelina_inner_quote_drift_or_euphony_or_anachronistic_gloss)', () => {
  const serialized = JSON.stringify(story);
  // Zero English closing curly quotes (U+201D); all inner quotes use Ukrainian „…“ (U+201E…U+201C).
  expect(serialized).not.toContain('\u201d');
  expect(serialized).toContain('„Дім для Дома“');
  expect(serialized).toContain('„justice“');

  const textOf = (n: number) =>
    paragraphs
      .find((p) => p.n === n)!
      .text.map((part) => (typeof part === 'string' ? part : part.label))
      .join('');

  expect(textOf(3)).toContain('І 2021 року знову так зватиметься.');
  expect(textOf(3)).not.toContain('І за рік знову');
  expect(textOf(10)).toContain('Львівській політехніці');
  expect(textOf(43)).toContain('в розмові з письменницькою організацією');
  expect(textOf(43)).not.toContain('в розмові із письменницькою');

  const rukopys = story.glossary.find((item) => item.word === 'руко́пис')!;
  expect(rukopys.meaning).not.toContain('на машинці');
  expect(rukopys.meaning).toContain('видання друком');

  for (const headword of [
    'полонізо́ваний',
    'позивни́й',
    'непопра́вний',
    'примудри́тися',
    'протипіхо́тний',
    'впорядкува́ти',
  ]) {
    expect(
      story.glossary.some((item) => item.word === headword),
      headword,
    ).toBe(true);
  }
});

test('Amelina timeline includes February 2022 full-scale invasion milestone and self-contained entries, and photo captions give respectful context (defect class: amelina_missing_feb2022_timeline_or_bare_photo_captions)', () => {
  const feb2022 = story.years.find((y) => y.date === 'Лютий 2022');
  expect(feb2022).toBeDefined();
  expect(feb2022!.paragraph).toBe(52);
  expect(feb2022!.event).toContain('повномасштабного вторгнення');
  expect(feb2022!.event).toContain('Truth Hounds');

  expect(story.years.find((y) => y.date === '2017')?.event).toContain('Дім для Дома');
  expect(story.years.find((y) => y.date === '2021')?.event).toContain('фестиваль');
  expect(story.years.find((y) => y.date === '24 вересня 2022')?.event).toContain('Вакуленка');
  expect(story.years.find((y) => y.date === '24 вересня 2022')?.event).toContain('щоденник');

  const vakulenko = story.pictures.find((pic) => pic.file === 'vakulenko')!;
  expect(vakulenko.caption).toContain('1972–2022');
  expect(vakulenko.caption).toContain('щоденник');
  expect(vakulenko.caption).toContain('2020');

  const lviv = story.pictures.find((pic) => pic.file === 'lviv')!;
  expect(lviv.caption).toContain('Дім для Дома');
  const niu = story.pictures.find((pic) => pic.file === 'niu')!;
  expect(niu.caption).toContain('2019');
  expect(niu.caption).toContain('окупації');
});

test('Amelina map stops eliminate duplicates, Україна stubs, and fictional novel locations while matching «До карти» (defect class: amelina_duplicate_or_stub_or_mismatched_map_stops)', () => {
  const keys = story.stops.map((s) => `${s.date} · ${s.town}`);
  expect(new Set(keys).size).toBe(keys.length);
  expect(story.stops.some((s) => s.town === 'Україна')).toBe(false);
  expect(story.stops.some((s) => s.date === 'У романі')).toBe(false);
  expect(keys).not.toContain('Весна 2020 · Нью-Йорк · Донеччина');
  expect(story.stops.some((s) => s.town === 'Нью-Йорк · США' && s.pin === 12)).toBe(true);
  const geog = story.sources.find((s) => s.id === 'geog')!.body.join('\n');
  expect(geog).toContain('Канада');
  expect(geog).toContain('Нью-Йорк · США');
});

test('Amelina Stop 2 cites the Sloviansk dialogue, «Що залишилося невідомим» avoids fictional-character bloat, and «Записи» lists verified Ukrainian recordings (defect class: amelina_missing_stop2_citation_or_unknown_bloat_or_missing_media)', () => {
  const stop2 = story.exercises![3];
  const srcSection = stop2.split('<details class="src">')[1] ?? '';
  expect(srcSection).toContain('Дуже втомлена принцеса');
  expect(srcSection).toContain('href="#e88-92"');

  expect(story.unknown).not.toContain('розпорядження про надання квартири Ціликам');
  expect(story.unknown).not.toContain('Як саме потрапляла на територію танкового заводу');
  expect(story.unknown).not.toContain('<strong>Вік.</strong>');

  expect(story.sources.find((s) => s.id === 'ev0')?.title).toBe('Список джерел');
  expect(story.sources.some((s) => s.id === 'lang' && s.title === 'Мовні джерела')).toBe(true);

  expect(story.media).toBeDefined();
  expect(story.media!.length).toBeGreaterThanOrEqual(3);
  for (const item of story.media!) {
    expect(item).toContain('class="record"');
    expect(item).toMatch(/href="https:\/\/(?:www\.youtube\.com\/watch\?v=|hromadske\.radio\/)/);
  }
});

test('every Amelina map stop points to a paragraph that names the stop place (defect class: amelina_map_stop_paragraph_place_mismatch)', () => {
  const placePatterns: Record<string, RegExp> = {
    'Нью-Йорк · Донеччина': /Нью-Йорк|Донеччин/u,
    'Нью-Йорк · США': /Нью-Йорк/u,
    Луганськ: /Луганськ/u,
    Львів: /Львів|Львов/u,
    Канада: /Канад/u,
    Донеччина: /Донеччин/u,
    Франкфурт: /Франкфурт/u,
    Бостон: /Бостон/u,
    Капитолівка: /Капитолів/u,
    Харків: /Харків|Харков/u,
    Ізюм: /Ізюм/u,
    'Слов’янськ': /Слов’янськ/u,
    Київ: /Київ|Києв/u,
    Краматорськ: /Краматорськ/u,
    Дніпро: /Дніпр/u,
  };
  const byNumber = new Map(
    paragraphs.map((p) => [
      p.n,
      p.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''),
    ]),
  );
  for (const stop of story.stops) {
    const pattern = placePatterns[stop.town];
    expect(pattern, `unmapped stop town: ${stop.town}`).toBeDefined();
    const text = byNumber.get(stop.paragraph);
    expect(text, `missing paragraph ${stop.paragraph} for ${stop.town}`).toBeDefined();
    expect(
      text,
      `stop «${stop.date} · ${stop.town}» points to ¶${stop.paragraph}, which does not name the place`,
    ).toMatch(pattern);
  }
  const nyUsa = story.stops.find((s) => s.town === 'Нью-Йорк · США');
  expect(nyUsa).toBeDefined();
  expect(nyUsa!.paragraph).toBe(43);
});

test('Amelina preserves notebook supposition, § 164 п. 3 citation, Lviv setting, master degree wording, and post-colon title note (defect class: amelina_r2_supposition_citation_setting_degree_title_drift)', () => {
  const parents = story.family.list![0];
  expect(parents).toContain('За словами Вікторії');
  expect(parents).toContain('мав бути зошит');
  expect(parents).not.toContain('Мати берегла зошит');

  const lang = story.sources.find((source) => source.id === 'lang')!.body.join('\n');
  expect(lang).toContain('§ 164, п. 3 — уніфіковані внутрішні лапки');
  expect(lang).not.toContain('§ 167 — оформлення прямої мови та уніфіковані внутрішні лапки');

  const lviv = story.pictures.find((pic) => pic.file === 'lviv')!;
  expect(lviv.alt).toContain('Історичний центр Львова');
  expect(lviv.caption).toContain('Історичний центр Львова');
  expect(lviv.alt).not.toContain('Старе місто');
  expect(lviv.caption).not.toContain('Старе місто');

  const p10 = paragraphs
    .find((p) => p.n === 10)!
    .text.map((part) => (typeof part === 'string' ? part : part.label))
    .join('');
  expect(p10).toContain('здобула ступінь магістра');
  expect(p10).not.toContain('фах магістра');

  const stop3 = story.exercises![4];
  expect(stop3).toContain('частини після двокрапки');
  expect(stop3).not.toContain('(українською — «Дивлячись на жінок, які дивляться на війну»)');
});
