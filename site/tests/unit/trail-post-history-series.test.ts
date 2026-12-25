// @vitest-environment node
// Runs on every history lesson in the repository, hidden or published. Guards a page that
// drifted from its approved text, and the defects that the biographies are checked for:
// straight quotes, mixed scripts, words without stress, Wikipedia as a source, a choppy story.
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join } from 'node:path';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { describe, expect, it } from 'vitest';
import HistoryLesson from '../../src/trail-post/history/HistoryLesson.astro';
import {
  filesFor,
  loadLesson,
  readingMinutes,
  withoutTags,
} from '../../src/trail-post/history/catalog';
import { blocksOf, rowsOf, type LessonData } from '../../src/trail-post/history/lesson';
import { compareWithApproved, differs, firstDifference } from '../../src/trail-post/history/proof';
import { lessonFrom, page } from '../helpers/history-lesson';
import {
  PARAGRAPHS_PER_MINUTE,
  mixedScriptWords,
  storyStrings,
  straightTypography,
  variantMissingStress,
  wikipediaUrls,
} from '../helpers/text-checks';

const root = join(process.cwd(), 'src/data/history/lessons');
const slugs = readdirSync(root).sort();
// Names that their owners write in two scripts.
const NAMES = new Set(['Ukraїner']);

const plain = (html: string) => withoutTags(html).replaceAll('&nbsp;', ' ');
// A lesson corrected after its approval lists every correction as a piece of the approved page
// and what it became: history-corrections/<slug>.json. A piece stands on the page once, or as
// often as the third value says. Any other change still fails.
const corrections = join(process.cwd(), 'tests/unit/history-corrections');
function corrected(source: string, slug: string) {
  const file = join(corrections, slug + '.json');
  const list: [string, string, number?][] = existsSync(file)
    ? JSON.parse(readFileSync(file, 'utf8'))
    : [];
  return list.reduce((text, [from, to, times = 1]) => {
    const parts = text.split(from);
    if (parts.length !== times + 1)
      throw new Error(`${parts.length - 1} times on the approved page, not ${times}: ` + from);
    return parts.join(to);
  }, source);
}
/** A quoted old spelling keeps the look of its source, so it carries no stress. */
const headwords = (html: string) =>
  plain(html)
    .split(',')
    .filter((variant) => !variant.includes('«'))
    .map((variant) => variant.replace(/^\s*також /, ''));

function defects({ cover, title, label, period, nav, sections }: LessonData) {
  const lesson = { cover, title, label, period, nav, sections };
  const rows = blocksOf(lesson).flatMap(rowsOf);
  const texts = storyStrings(lesson);
  const paragraphs = rows.flatMap((row) => row.body).filter((part) => part.type === 'text').length;
  const titles = sections.flatMap((section) => section.title ?? []);
  return [
    ...texts.flatMap(({ location, text }) => {
      // The words of a drawing stand apart. Inline markup elsewhere can split one word.
      const read = text.startsWith('<svg') ? text.replace(/<[^>]*>/g, ' ') : plain(text);
      return [
        ...straightTypography(read),
        ...mixedScriptWords(read).filter((word) => !NAMES.has(word)),
        ...(/\p{Cf}/u.test(read) ? ['invisible character'] : []),
      ].map((found) => location + ' | ' + found);
    }),
    ...texts.flatMap(({ text }) => wikipediaUrls(text)),
    // This address of an inscription in Saint Sophia opens an empty page; /inscriptions/id/ is right.
    ...texts.flatMap(
      ({ text }) => text.match(/saintsophia\.dh\.gu\.se\/inscriptions\/inscription\/\d*/g) ?? [],
    ),
    ...blocksOf(lesson)
      .flatMap((block) => (block.type === 'words' ? block.items : []))
      .filter(({ word }) => headwords(word).some(variantMissingStress))
      .map(({ word }) => 'no stress | ' + word),
    ...titles.filter((name, i) => titles.indexOf(name) !== i).map((name) => 'twice | ' + name),
    // Every picture says where it comes from: in its caption or in a note beside it.
    ...rows
      .filter((row) => !row.notes.length)
      .flatMap((row) => row.body.flatMap((part) => (part.type === 'pictures' ? part.items : [])))
      .concat(cover ?? [])
      .filter((picture) => !/<a /.test((picture.caption ?? '') + (picture.label ?? '')))
      .map((picture) => 'no credit | ' + picture.file),
    ...(paragraphs / readingMinutes({ sections }) > PARAGRAPHS_PER_MINUTE
      ? ['choppy | ' + paragraphs + ' paragraphs']
      : []),
  ];
}

describe.each(slugs)('history lesson %s', (slug) => {
  const lesson = loadLesson(slug);
  const approved = readFileSync(join(process.cwd(), '..', lesson.approved.page));

  it('is the approved text with its listed corrections, on the page as well', async () => {
    expect(createHash('sha256').update(approved).digest('hex')).toBe(lesson.approved.sha256);
    const source = corrected(approved.toString('utf8'), slug);
    const comparison = compareWithApproved(source, lesson);
    expect(differs(comparison), JSON.stringify(comparison)).toBe(false);
    const container = await AstroContainer.create();
    const html = await container.renderToString(HistoryLesson, { props: { lesson } });
    expect(firstDifference(source, html)).toBeUndefined();
  });

  it('has every file, and no other', () => {
    expect(readdirSync(join(root, slug)).sort()).toEqual(
      [...filesFor(lesson), 'lesson.json'].sort(),
    );
  });

  it('passes the checks of the biographies', () => {
    expect(defects(lesson)).toEqual([]);
  });
});

describe('checks of the biographies on a lesson', () => {
  it.each([
    ['a straight apostrophe', 'Тут напис.', "Тут ім'я.", /apostrophe/],
    ['mixed scripts', 'Тут напис.', 'Тут нaпис.', /нaпис/],
    ['an invisible character', 'Тут напис.', 'Тут на\u200bпис.', /invisible/],
    ['Wikipedia', 'https://example.org/', 'https://uk.wikipedia.org/', /wikipedia/],
    [
      'a dead address of an inscription',
      'https://example.org/',
      'https://saintsophia.dh.gu.se/inscriptions/inscription/88/',
      /inscription\/88/,
    ],
    ['a word without stress', 'на́пис</dt>', 'напис</dt>', /no stress/],
    ['two parts with one name', '<h2>План</h2>', '<h2>Напис</h2>', /twice/],
    ['a mistake in a drawing', '<text>Вівтар</text>', '<text>Вівтaр</text>', /Вівтaр/],
  ])('sees %s', (_, from, to, message) => {
    expect(page).toContain(from);
    expect(defects(lessonFrom(page.replace(from, to))).join('\n')).toMatch(message);
  });

  it('reads text without its tags, also after a tag that is never closed (defect class: tag_left_in_plain_text)', () => {
    expect(withoutTags('<p>Він <b>пі</b>шов.</p>')).toBe('Він пішов.');
    expect(withoutTags('Він пішов. <script src="a.js"')).toBe('Він пішов. ');
  });

  it('sees a picture without a credit, and nothing else on a clean page', () => {
    // The caption of the sample page names no source.
    expect(defects(lessonFrom(page))).toEqual(['no credit | wall']);
  });
});
