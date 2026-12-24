// @vitest-environment node
import { createHash } from 'node:crypto';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import sharp from 'sharp';
import { expect, test } from 'vitest';
import original from '../../src/data/bio/entries/olena-stepaniv/entry.json';
import people from '../../src/data/bio/people.json';
import series from '../../src/data/bio/series.json';
import PersonPage, { getStaticPaths } from '../../src/pages/bio/[person].astro';
import {
  GET as getMarkdown,
  getStaticPaths as markdownPaths,
} from '../../src/pages/bio/[person].md';
import { GET as getLlmsTxt } from '../../src/pages/llms.txt';
import { catalog, imagesFor } from '../../src/trail-post/bio/catalog';
import { storySchema, validateReferences } from '../../src/trail-post/shell/story';

const slug = 'olena-stepaniv';
const story = storySchema.parse(original);
const digest = (data: unknown) => createHash('sha256').update(JSON.stringify(data)).digest('hex');

const htmlPath = '/bio/olena-stepaniv/';
const markdownPath = '/bio/olena-stepaniv.md';

function expectPublicSources(text: string) {
  expect(text).not.toMatch(
    /(?:\b|_)[cs]\d{4}\b|\b[\da-f]{8}_[cs]|\b\d+-klas-|uni-istoriya-|antonenko-davydovych-|slovnyk\.me|Мовні свідчення|ідентифікатори записів|[Рр]ядки\s+\d|(?:УЛІФ|СУМ-20|ВЕСУМ)|№\s*\d{4,}/u,
  );
  expect(text).not.toMatch(
    /(?<!\p{L})(?:Я[ЛРСТД]|РД|ГЛ|ГД|УЛЕ|ВЩ|ВС)(?!\p{L})|(?<!\p{L})[ЕЛРСІЖПДУГФХКТМВЩ],\s*(?:\d|с\.)/u,
  );
  expect(text).toContain('Львівський краєвид');
  expect(text).toContain('Лісовичі');
  expect(text).toContain('Лисовичі');
  expect(text).not.toMatch(/Примітка 5 подає|покажчику місць|Докази? \d|Чого ми досі не знаємо/);
}

// І, У and В also introduce ordinary sentences. Flag them in citation contexts.
function expectNoSourceCodes(questions: string) {
  expect(questions).not.toMatch(
    /(?<!\p{L})(?:[ЕЛРСЖПДГФХКТМЩ]|[ІУВ](?=,|\.| — | (?:називає|подає|пише|згадує)))(?!\p{L})/u,
  );
}

test('published Stepaniv appears in reading order, on both routes and in llms.txt (defect class: stepaniv_missing_publication)', async () => {
  expect(original).toMatchObject({
    published: true,
    person: 121,
    title: 'Олена Степанів',
    era: 'quiet',
  });
  expect(people).toContainEqual({ n: 121, name: original.title });
  expect(series.order.filter((n) => [76, 121, 165].includes(n))).toEqual([76, 121, 165]);
  const root = 'src/data/bio/entries';
  const published = new Map<number, string>();
  for (const dir of readdirSync(root)) {
    const data = JSON.parse(readFileSync(join(root, dir, 'entry.json'), 'utf8'));
    if (data.published) published.set(data.person, dir);
  }
  const expected = series.order.flatMap((id) => published.get(id) ?? []);
  const { entries } = catalog();
  expect(entries.map((entry) => entry.slug)).toEqual(expected);
  const position = expected.indexOf(slug);
  expect(position).toBeGreaterThan(0);
  expect(entries[position]).toMatchObject({ person: 121, slug, title: original.title });
  expect(entries[position - 1].next?.href).toBe(htmlPath);
  const next = expected[position + 1];
  expect(entries[position].next?.href).toBe(next && '/bio/' + next + '/');

  const page = getStaticPaths().find((route) => route.params.person === slug);
  const twin = markdownPaths().find((route) => route.params.person === slug);
  expect(page?.props.story.person).toBe(121);
  expect(twin?.props.story.person).toBe(121);
  const response = await getMarkdown(twin as unknown as Parameters<typeof getMarkdown>[0]);
  expect(response.status).toBe(200);
  const md = await response.text();
  expect(md).toContain('# ' + original.title);
  expect(md).toContain(htmlPath);
  expect(md.match(/^#{2,3} Словник$/gm)).toHaveLength(1);
  expect(md.match(/25\. Докір товаришок\./g)).toHaveLength(1);
  const reflection = md.split('## Після розповіді')[1].split('\n## ')[0];
  const glossary = md.split('## Словник')[1].split('\n## ')[0];
  expect(reflection).toContain('Правильних відповідей тут немає');
  expect(reflection.match(/\?/g)).toHaveLength(3);
  expect(reflection.match(/Звідки ці слова/g)).toHaveLength(3);
  expect(reflection).toContain('На бігу довідалась я, що наших багато попало в полон');
  expect(md).not.toContain('від іншого стрільця');
  const recordings = md.split('## Записи')[1].split('\n## ')[0];
  expect(recordings).toMatch(/Матері-засновниці.*21:10.*open\.spotify\.com/u);
  expect(recordings).toMatch(/Громадське радіо.*13:07.*hromadske\.radio/u);
  expect(reflection).not.toMatch(/абзац/iu);
  for (const { word } of story.glossary) expect(glossary).toContain(`- **${word}**`);
  const questions = md.split('## Що залишилося невідомим')[1].split('## Що залишилося сьогодні')[0];
  expectNoSourceCodes(questions);
  expectPublicSources(md);

  const indexResponse = await getLlmsTxt({} as Parameters<typeof getLlmsTxt>[0]);
  expect(indexResponse.status).toBe(200);
  const index = await indexResponse.text();
  const line = index.split('\n').find((row) => row.includes('[' + original.title + ']'));
  expect(line).toContain(markdownPath);
  expect(line).toContain(htmlPath);
  if (existsSync('dist')) {
    expect(readFileSync('dist/llms.txt', 'utf8')).toBe(index);
    expect(readFileSync('dist' + markdownPath, 'utf8')).toBe(md);
    expectPublicSources(readFileSync('dist' + htmlPath + 'index.html', 'utf8'));
  }
});

test('Stepaniv retains the revised prose, chapter breaks and glossary definitions (defect class: stepaniv_text_or_glossary_drift)', () => {
  validateReferences(story);
  expect(story.chapters.map((c) => c.paragraphs.length)).toEqual([
    6, 16, 13, 16, 30, 22, 22, 5, 21, 26, 20,
  ]);
  const paragraphs = story.chapters.flatMap((c) => c.paragraphs);
  const prose = paragraphs.map((p) =>
    p.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''),
  );
  expect(prose).toHaveLength(197);
  expect(digest(prose)).toBe('98ac3eb98f148054e592b545cbd9f184e50aad46ed101f3e90f8491467465ea6');
  // Distinguish a changed paragraph break from a change to the words themselves.
  expect(digest(prose.join(' '))).toBe(
    '02c3b56f63d774a9787a6377bc98018ee397490890aa21949339435c41a1ada2',
  );
  expect(prose).toEqual(
    expect.arrayContaining([
      'Уже без номера.',
      '«Скінчилося!»',
      '«Стільки було й пожитку з моєї шаблі на світовій війні».',
    ]),
  );
  for (const transition of [
    'Пізно.',
    'І Олена.',
    'Вона відмовилася.',
    'Залишився.',
    'Чотири рази.',
  ]) {
    expect(prose).not.toContain(transition);
  }
  expect(story.glossary).toHaveLength(26);
  const unmarked = story.glossary.map((g) => ({ ...g, word: g.word.replaceAll('\u0301', '') }));
  expect(digest(unmarked)).toBe('5c00ca90441b673f588bab05e42a7cf27f714243632cddcb6370257b5b917134');
  expect(story.years).toHaveLength(15);
  expect(story.family.list).toHaveLength(8);
  expect(story.world).toHaveLength(5);
  expect(story.witness).toHaveLength(6);
  expect(story.unknown.match(/<li>/g)).toHaveLength(8);
  expect(story.sources.map((source) => source.id)).toEqual(['ev0', 'ev1', 'ev3', 'credit']);
  expect(JSON.stringify(original)).not.toMatch(
    /\b(?:verify|query|check|search)_[a-z_]+\b|\b[\w-]+\.txt\b/,
  );
});

test('Stepaniv’s dated stops select the correct drawing and leave uncertain locations unpinned (defect class: stepaniv_wrong_map_or_pin)', () => {
  expect(story.maps).toHaveLength(2);
  expect(story.stops).toHaveLength(53);
  expect(digest(story.stops)).toBe(
    '06a7108d7fb58e31752f01b50f8e76672cb1d2db4f73a71f8e1f095e63a06a7d',
  );
  for (const stop of story.stops) {
    if (stop.pin < 0) expect(stop.approx).toBe(true);
    else expect(story.maps[stop.map]).toContain(`data-place="${stop.pin}"`);
  }
});

test('Stepaniv map stops reject non-place labels and straight typography (defect class: stepaniv_non_place_stop)', () => {
  const placesByMap = story.maps.map(
    (svg) =>
      new Set(
        [...svg.matchAll(/<text\b[^>]*>([^<]+)<\/text>/gu)].map(([, name]) => name.toLowerCase()),
      ),
  );
  // The memoir locates Roman’s camp in this region, beyond the drawing’s extent.
  placesByMap[1].add('забайкалля');

  expect(story.stops.filter(({ town, map }) => !placesByMap[map].has(town.toLowerCase()))).toEqual(
    [],
  );
  for (const { town, date } of story.stops) {
    expect(`${date} · ${town}`).not.toMatch(/['"]/u);
  }
});

test('Stepaniv polysyllabic glossary headwords carry a combining acute (defect class: unstressed-glossary-word)', () => {
  const unmarked = story.glossary
    .flatMap(({ word }) => word.split(', '))
    .filter((word) => (word.match(/[аеєиіїоуюя]/giu)?.length ?? 0) > 1 && !word.includes('\u0301'));

  // The feminine rank is attested in VESUM, but has no corresponding ULIF record.
  expect(unmarked).toEqual(['хорунжа']);
});

test('Stepaniv glossary loses or misplaces verified stresses (defect class: stepaniv_glossary_stress_loss)', () => {
  // ULIF has no хорунжа, gives торф without an accent and accepts both stresses of співаник.
  expect(story.glossary.map((g) => g.word)).toEqual([
    'однострі́й',
    'багне́т',
    'чота́',
    'со́тня',
    'припа́дковий',
    'хорунжа',
    'хору́нжий',
    'мря́ка',
    'жовні́р',
    'розпи́ска',
    'спі́ваник, співа́ник',
    'артиле́рія',
    'чета́р',
    'со́тник',
    'нічичи́рк',
    'дру́жба',
    'торф',
    'паліту́рниця',
    'зака́з',
    'деся́тник',
    'встид',
    'пожи́ток',
    'старшина́',
    'припоручи́ти',
    'пова́жно',
    'пора́дня',
  ]);
});

async function renderReader() {
  const container = await AstroContainer.create();
  const route = getStaticPaths().find((path) => path.params.person === slug)!;
  const html = await container.renderToString(PersonPage, { props: route.props });
  expectPublicSources(html);
  const window = new Window();
  window.document.write(html);
  return window;
}

test('Stepaniv reflections regress to a recall quiz or detach quotations from notes (defect class: stepaniv_recall_quiz)', async () => {
  const window = await renderReader();
  try {
    const doc = window.document;
    const practice = doc.querySelector('#practice')!;
    expect(practice.textContent).toContain('Правильних відповідей тут немає');
    expect(practice.textContent).not.toMatch(/абзац|звірте|правильна відповідь/iu);
    expect(practice.querySelector('button, [data-pick], [data-reveal], [data-choices]')).toBeNull();
    const sections = [...practice.querySelectorAll('section')];
    expect(sections.map((s) => s.querySelector('h2')?.textContent)).toEqual([
      'Олена і її чота',
      'Хто це розповідає',
      'Два вибори',
    ]);
    expect(sections[0].textContent).toMatch(/1914.*вересня 1914.*1919.*1934.*жіночих частин/u);
    expect(sections[1].textContent).toMatch(
      /спогадах 1930-х.*щоденнику Гандзя Дмитерко.*історик Ярослав Дашкевич.*в’язнем/u,
    );
    expect(sections[2].textContent).toMatch(/1939.*Роман Дашкевич.*Олена.*1944.*Альпах/u);
    expect(doc.body.textContent).not.toContain('від іншого стрільця');
    expect(sections[1].textContent).toMatch(/довідалась.*20 грудня.*29 грудня.*30 грудня/u);
    const noteIds = [
      [28, 25, 66, 76, 78],
      [72, 72, 43, 142],
      [117, 152],
    ];
    for (const [i, section] of sections.entries()) {
      expect(section.textContent.match(/\?/g)).toHaveLength(1);
      expect(section.querySelector('.ask')?.textContent).toMatch(/^(Як |Що ви ).+\?$/u);
      expect(section.querySelector('details.src summary')?.textContent).toBe('Звідки ці слова');
      const quotes = [...section.querySelectorAll('p')].flatMap((p) =>
        [...p.textContent.matchAll(/«([^»]+)»/gu)].map((match) => match[1]),
      );
      expect(quotes).toHaveLength(noteIds[i].length);
      for (const [j, quote] of quotes.entries()) {
        const id = noteIds[i][j];
        expect(section.querySelector(`.src a[href="#e${id}"]`)).toBeTruthy();
        const note = doc.querySelector(`#e${id}`)!;
        expect(note.textContent).toContain(quote);
        expect(
          [...note.querySelectorAll('.back a')].some((a) =>
            doc.querySelector(a.getAttribute('href')! + ' p')?.textContent.includes(quote),
          ),
        ).toBe(true);
      }
    }
    for (const a of practice.querySelectorAll('a')) {
      expect(doc.querySelector(a.getAttribute('href')!)).toBeTruthy();
    }
  } finally {
    await window.happyDOM.abort();
  }
});

test('Stepaniv’s geography and recordings lose their sources or story links (defect class: stepaniv_detached_evidence)', async () => {
  const window = await renderReader();
  try {
    const doc = window.document;
    expect(story.role).toBe('Хорунжа й географка');
    expect(doc.querySelector('#a127 p')?.textContent).toMatch(/1929.*географічну комісію.*1933/u);
    expect(doc.querySelector('#e98 .back a[href="#a127"]')).toBeTruthy();
    expect(doc.querySelector('#a131 p')?.textContent).toMatch(/Кубійович.*Київ і про Львів/u);
    expect(doc.querySelector('#a132 p')?.textContent).toContain('Другий том так і не вийшов');
    for (const id of [131, 132]) {
      expect(doc.querySelector(`#e102 .back a[href="#a${id}"]`)).toBeTruthy();
    }
    const heading = doc.querySelector('#media')!;
    const recordings = [...doc.querySelectorAll('a.record')];
    expect(heading.nextElementSibling).toBe(recordings[0]);
    expect(recordings[0].nextElementSibling?.nextElementSibling).toBe(recordings[1]);
    expect(recordings.map((a) => a.querySelector('small')?.textContent)).toEqual([
      'Матері-засновниці · 21:10',
      'Громадське радіо · 13:07',
    ]);
    expect(recordings[0].getAttribute('href')).toContain('3fWEnfZUvjjT6Vm64nV7bF?t=1270');
    expect(recordings[1].getAttribute('href')).toMatch(/^https:\/\/hromadske\.radio\//);
    const links = recordings.flatMap((recording) => [
      ...recording.nextElementSibling!.querySelectorAll('a'),
    ]);
    expect(links.map((a) => a.getAttribute('href'))).toEqual([
      '#a17',
      '#holosy',
      '#a126',
      '#svidok',
    ]);
    for (const link of links) expect(doc.querySelector(link.getAttribute('href')!)).toBeTruthy();
    const mapHeading = [...doc.querySelectorAll('#ev3 p > strong')].find(
      (label) => label.textContent === 'Карта.',
    );
    const landmarks = mapHeading?.parentElement?.nextElementSibling;
    expect(landmarks?.tagName).toBe('UL');
    expect(landmarks?.querySelectorAll('li')).toHaveLength(17);
    expect(
      [...landmarks!.querySelectorAll('a[href^="https://esu.com.ua/article-"]')].map(
        (a) => a.textContent,
      ),
    ).toEqual([
      'Львів',
      'Болехів',
      'Маківка',
      'Збруч',
      'Кам’янець-Подільський',
      'Личаківський цвинтар',
      'Відень',
      'Київ',
    ]);
    expect(
      [...landmarks!.querySelectorAll('a[href^="https://resource.history.org.ua/"]')].map(
        (a) => a.textContent,
      ),
    ).toEqual(['Стрий', 'Свалява', 'Ходорів', 'Старокостянтинів']);
    expect(landmarks?.querySelectorAll('a')).toHaveLength(12);
    expect(doc.querySelector('#ev3 a[href*="wikipedia.org"]')).toBeNull();
  } finally {
    await window.happyDOM.abort();
  }
});

test('Stepaniv map repeats a stop or source headings and family order drift (defect class: stepaniv_apparatus_mismatch)', async () => {
  const window = await renderReader();
  try {
    const doc = window.document;
    const stops = [...doc.querySelectorAll('#years details a')].map((a) => a.textContent);
    expect(new Set(stops).size).toBe(53);
    expect(stops).toHaveLength(53);
    expect(stops.slice(-2)).toEqual([
      '13 липня 1963 · Личаківський цвинтар',
      '11 липня 2013 · Львів',
    ]);
    const headings = [...doc.querySelectorAll('#ev3 h4')];
    const targets = [
      '#years summary',
      '#family summary',
      '#world summary',
      '#places',
      '#witness',
      '.sentence .part',
    ];
    expect(headings.map((h) => h.textContent)).toEqual(
      targets.map((selector) => doc.querySelector(selector)!.textContent.trim()),
    );
    const people = [...doc.querySelectorAll('#family li strong')];
    const sources = [...headings[1].nextElementSibling!.querySelectorAll('li strong')];
    expect(sources).toHaveLength(people.length);
    expect(people[6].textContent).toBe('Іван Чмола');
    expect(sources[6].textContent).toBe('Іван Чмола.');
    expect(doc.querySelector('#ev3')!.textContent.match(/Іван Чмола/g)).toHaveLength(1);
    expect(doc.querySelector('#ev3')!.textContent).not.toContain('Рідні й товариші');
  } finally {
    await window.happyDOM.abort();
  }
});

test('Stepaniv sources avoid skipped heading levels and reader controls have targets (defect class: stepaniv_broken_reader_references)', async () => {
  const window = await renderReader();
  try {
    const doc = window.document;
    expect(doc.querySelectorAll('#ev0 h3')).toHaveLength(4);
    expect(doc.querySelector('#ev0 h4')).toBeNull();
    const notes = doc.querySelectorAll('.par .fn');
    expect(notes).toHaveLength(197);
    const evidence = [...doc.querySelectorAll('#ev1 div[id^="e"]')];
    expect(evidence).toHaveLength(154);
    for (const [i, block] of evidence.entries()) {
      expect(block.id).toBe('e' + (i + 1));
      expect(block.querySelector('strong')?.textContent).toMatch(
        new RegExp('^' + (i + 1) + '\\. '),
      );
      const backLinks = block.querySelectorAll('.back a');
      expect(backLinks.length).toBeGreaterThan(0);
      for (const back of backLinks) {
        const paragraph = Number(back.getAttribute('href')?.slice(2));
        expect(notes[paragraph - 1]?.getAttribute('data-e')?.split(',')).toContain(String(i + 1));
      }
    }
    for (const [i, note] of notes.entries()) {
      const refs = note.getAttribute('data-e')!.split(',');
      expect(note.getAttribute('href')).toBe('#e' + refs[0]);
      for (const ref of refs) {
        expect(doc.querySelector(`#ev1 #e${ref} .back a[href="#a${i + 1}"]`)).toBeTruthy();
      }
    }
    expect(doc.querySelector('#ev3 a[href="#e44"]')?.textContent).toBe('примітці 44');
    expect(doc.querySelector('#e44')?.textContent).toMatch(/Лисовичі й Лісовичі/);
    expect(doc.querySelector('#e152')?.textContent).toContain('Скінчилося!');
    expectNoSourceCodes(doc.querySelector('#open')!.textContent);
    for (const image of [story.opening, ...story.pictures]) {
      expect(doc.querySelector(`img[src="${image.file}.webp"]`)?.getAttribute('srcset')).toContain(
        image.file + '@2x.webp 2x',
      );
    }
    expect(doc.querySelectorAll('#practice section')).toHaveLength(3);
  } finally {
    await window.happyDOM.abort();
  }
});

test.each([
  { width: 1440, count: 1, column: '', ratio: '1.6 / 1' },
  { width: 1440, count: 2, column: '', ratio: '1.6 / 1' },
  { width: 1440, count: 3, column: '1/-1', ratio: '2 / 1', position: '50% 45%' },
  { width: 1440, count: 4, column: '', ratio: '1.6 / 1' },
  { width: 1440, count: 5, column: '1/-1', ratio: '2 / 1', position: '50% 45%' },
  { width: 390, count: 2, column: '', ratio: '2 / 1', position: '50% 20%' },
])(
  '$count photos at $width px avoid orphan columns and cropped heads (defect class: gallery_banner_overcrop)',
  async ({ width, count, column, ratio, position }) => {
    const window = new Window({ width, height: 900 });
    try {
      const css = readFileSync('src/trail-post/shell/reader.css', 'utf8');
      const photo = '<figure class="real"><img></figure>';
      window.document.body.innerHTML = `<style>${css}</style>
        <div data-trail-post><div class="story"><div class="relics">${photo.repeat(count)}</div></div></div>`;
      const first = window.document.querySelector('figure')!;
      const image = window.getComputedStyle(first.querySelector('img')!);
      expect(window.getComputedStyle(first).gridColumn).toBe(column);
      expect(image.aspectRatio).toBe(ratio);
      if (position) expect(image.objectPosition).toBe(position);
    } finally {
      await window.happyDOM.abort();
    }
  },
);

test('Stepaniv photographs keep both WebP sizes and their credits (defect class: stepaniv_image_pair_or_credit_loss)', async () => {
  const photos = [story.opening, ...story.pictures];
  expect(photos.map((p) => [p.file, p.width, p.height])).toEqual([
    ['olena', 450, 674],
    ['rada', 338, 195],
    ['lychakiv', 512, 355],
  ]);
  const files = imagesFor(catalog().entries.find((entry) => entry.slug === slug)!);
  expect(files).toHaveLength(6);
  for (const [i, photo] of photos.entries()) {
    expect(photo.credit).toContain('commons.wikimedia.org/wiki/File:');
    expect(photo.credit).toMatch(
      [
        /1915.*Фотограф невідомий.*Public Domain/,
        /1912.*Фотограф невідомий.*Public Domain/,
        /2008.*Dmytro Petishkin.*CC BY 4\.0/,
      ][i],
    );
    for (const scale of [1, 2]) {
      const file = files[2 * i + scale - 1];
      const meta = await sharp(join('src/data/bio/entries', slug, file)).metadata();
      if (existsSync('dist')) {
        expect(readFileSync('dist' + htmlPath + file)).toEqual(
          readFileSync(join('src/data/bio/entries', slug, file)),
        );
      }
      expect(meta).toMatchObject({
        format: 'webp',
        width: photo.width * scale,
        height: photo.height * scale,
      });
    }
  }
});
