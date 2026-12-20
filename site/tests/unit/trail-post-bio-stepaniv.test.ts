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

test('Stepaniv retains the approved prose, chapter breaks and glossary definitions (defect class: stepaniv_text_or_glossary_drift)', () => {
  validateReferences(story);
  expect(story.chapters.map((c) => c.paragraphs.length)).toEqual([
    8, 25, 19, 23, 44, 35, 31, 8, 32, 46, 25,
  ]);
  const paragraphs = story.chapters.flatMap((c) => c.paragraphs);
  const prose = paragraphs.map((p) =>
    p.text.map((part) => (typeof part === 'string' ? part : part.label)).join(''),
  );
  expect(prose).toHaveLength(296);
  expect(digest(prose)).toBe('927fda725c86fda6877f3710ef107f81f70e1b02f23c2cdb473b46f6ec9c0531');
  expect(story.glossary).toHaveLength(18);
  expect(digest(story.glossary)).toBe(
    '47f963aca0ff1bdf1193b0960ba44b3ae17186ef60e1e50927671805b771b206',
  );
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
  expect(story.stops).toHaveLength(54);
  expect(digest(story.stops)).toBe(
    '9a965e4a111a93955d9a5bfee4c46900f3814d17981023cae0617da9ecfe0fdf',
  );
  for (const stop of story.stops) {
    if (stop.pin < 0) expect(stop.approx).toBe(true);
    else expect(story.maps[stop.map]).toContain(`data-place="${stop.pin}"`);
  }
});

test('Stepaniv sources avoid skipped heading levels and reader controls have targets (defect class: stepaniv_broken_reader_references)', async () => {
  const container = await AstroContainer.create();
  const route = getStaticPaths().find((path) => path.params.person === slug)!;
  const html = await container.renderToString(PersonPage, { props: route.props });
  expectPublicSources(html);
  const window = new Window();
  try {
    const doc = window.document;
    doc.write(html);
    expect(doc.querySelectorAll('#ev0 h3')).toHaveLength(4);
    expect(doc.querySelector('#ev0 h4')).toBeNull();
    const notes = doc.querySelectorAll('.par .fn');
    expect(notes).toHaveLength(296);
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
    expect(doc.querySelectorAll('#practice [data-reveal]')).toHaveLength(1);
    expect(doc.querySelector('#practice [data-choices]')?.getAttribute('data-choices')).toBe('end');
    for (const button of doc.querySelectorAll('#practice button')) {
      const target = button.getAttribute('aria-controls') ?? button.getAttribute('data-for');
      expect(doc.getElementById(target!)).toBeTruthy();
    }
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
