// Brings an approved lesson folder into the site. README.md shows the steps.
//   node src/trail-post/history/import.ts <folder> --slug sofia --year 1018 --era pine [--cover onuph]
// A second run keeps what was set by hand: year, era, cover, announcement and `published`.
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { basename, join, resolve } from 'node:path';
import { parseArgs } from 'node:util';
import sharp from 'sharp';
import { z } from 'astro/zod';
import { convertPage, parsePage } from './convert.ts';
import { lessonSchema, picturesOf, validateLesson } from './lesson.ts';
import { compareWithApproved, differs } from './proof.ts';

const { values, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    slug: { type: 'string' },
    year: { type: 'string' },
    era: { type: 'string' },
    cover: { type: 'string' },
    out: { type: 'string', default: 'src/data/history/lessons' },
  },
});
const [folder] = positionals;
if (!folder || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(values.slug ?? ''))
  throw new Error('Usage: import.ts <lesson folder> --slug <slug> --year <year> --era <tone>');
const render = resolve(folder, 'render');
const sha256 = (data: Buffer) => createHash('sha256').update(data).digest('hex');

// The folder lists the hash of every approved file. Take only those exact files.
const sums = new Map(
  readFileSync(join(render, 'SHA256SUMS'), 'utf8')
    .trim()
    .split('\n')
    .map((line) => line.trim().split(/\s+\*?/))
    .map(([sum, name]) => [basename(name), sum]),
);
function approved(name: string) {
  const data = readFileSync(join(render, name));
  if (sums.get(name) !== sha256(data)) throw new Error('Not the approved file: ' + name);
  return data;
}

const page = approved('draft.html');
const source = page.toString('utf8');
const target = join(values.out, values.slug!);
const file = join(target, 'lesson.json');
const before = existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')) : {};
const converted = convertPage(source);

// The opening picture of the page is approved text and always comes along. Only a page
// without one takes a picture from the lesson: the one named now, or the one set before.
const inLesson = (name: string) => picturesOf(converted).find((p) => p.file === name);
if (values.cover && converted.cover) throw new Error('The page has its own opening picture');
const wanted = converted.cover ? undefined : (values.cover ?? before.cover?.file);
if (wanted && !inLesson(wanted)) throw new Error('No such picture in the lesson: ' + wanted);
const cover = converted.cover ?? (values.cover ? inLesson(values.cover) : before.cover);

const result = lessonSchema.safeParse({
  published: before.published ?? false,
  approved: {
    page: 'plans/history-drafts/' + basename(resolve(folder)) + '/render/draft.html',
    sha256: sha256(page),
  },
  year: values.year ? Number(values.year) : before.year,
  era: values.era ?? before.era,
  ...converted,
  cover,
  whats_new: before.whats_new,
});
if (!result.success) throw new Error(z.prettifyError(result.error));
const lesson = result.data;
validateLesson(lesson);
const comparison = compareWithApproved(source, wanted ? { ...lesson, cover: undefined } : lesson);
if (differs(comparison))
  throw new Error('The lesson differs from the approved page: ' + JSON.stringify(comparison));

// Prepare every file first. A wrong picture then leaves the lesson on disk as it was.
const files: [string, string | Buffer][] = [[file, JSON.stringify(lesson, null, 2) + '\n']];
const extension = new Map(
  [...source.matchAll(/<img\b[^>]*\ssrc="([^"]+)\.(\w+)"/g)].map(([, name, ext]) => [name, ext]),
);
for (const name of new Set(picturesOf(lesson).map((p) => p.file))) {
  const image = sharp(approved(name + '.' + extension.get(name)));
  for (const [suffix, width] of [
    ['.webp', 760],
    ['@2x.webp', 1600],
  ] as const) {
    const resized = image.clone().resize({ width, withoutEnlargement: true });
    files.push([join(target, name + suffix), await resized.webp({ quality: 82 }).toBuffer()]);
  }
}
mkdirSync(target, { recursive: true });
for (const [path, data] of files) writeFileSync(path, data);
console.log('Imported ' + file + '. Words, links and pictures equal the approved page.');
if (wanted) console.log('Set by hand, not on the page: the opening picture ' + wanted + '.');

// Sentences that the old page kept in its script do not come along. Name them.
const script = Array.from(parsePage(source).querySelectorAll('script'))
  .map((el) => el.textContent)
  .join('\n');
const spoken = [...script.matchAll(/(['"])((?:(?!\1).)*[а-яіїєґ](?:(?!\1).)*)\1/gi)]
  .map(([, , text]) => text)
  .filter((text) => text.split(' ').length > 4);
if (spoken.length) console.log('Only in the script of the old page:\n- ' + spoken.join('\n- '));
process.exit(0);
