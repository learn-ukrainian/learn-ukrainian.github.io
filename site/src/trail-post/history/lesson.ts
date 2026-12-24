// The shape of one history lesson. README.md in this folder explains each part.
import { z } from 'astro/zod';
import { publication } from '../publication.ts';
import { tone } from '../shell/story.ts';

const plain = z.string().trim().min(1);
const id = z.string().regex(/^[a-z][a-z0-9-]*$/);

// Ids the page itself uses. A lesson must not claim them.
const RESERVED = new Set(
  'top main theme contents index progress remember resume dictionary zoom back here lesson'.split(
    ' ',
  ),
);

// Text fragments are versioned with the lesson. They may carry links, emphasis
// and historic letters. They may not carry scripts, styles or handlers.
const TAGS = new Set('a b br details em i small span strong sub summary sup'.split(' '));
const ATTRIBUTES: Record<string, RegExp> = {
  href: /^(?:https?:\/\/[^\s]+|#[a-z][a-z0-9-]*)$/,
  class: /^(?:word|old|glag|nb|quote|hint)$/,
  lang: /^[a-z]{2,3}$/,
};
function badMarkup(html: string) {
  for (const [whole, name, attributes] of html.matchAll(/<\/?([^\s/>]*)([^>]*)>/g)) {
    if (!TAGS.has(name)) return whole;
    const rest = attributes.replace(/\s([a-z]+)="([^"]*)"/g, (match, key: string, value: string) =>
      ATTRIBUTES[key]?.test(value.replaceAll('&amp;', '&')) ? '' : match,
    );
    if (rest.trim()) return whole;
  }
}
const html = plain.superRefine((value, ctx) => {
  const bad = badMarkup(value);
  if (bad) ctx.addIssue({ code: 'custom', message: 'Markup not allowed in a lesson: ' + bad });
});
// One <svg> with shapes and lettering. Nothing that loads, runs or links.
const SHAPES = new Set(
  (
    'svg g path circle rect line polyline polygon ellipse text tspan textPath title desc defs ' +
    'marker clipPath mask pattern linearGradient radialGradient stop'
  ).split(' '),
);
const drawing = plain.refine(
  (svg) =>
    /^<svg [\s\S]*<\/svg>$/.test(svg) &&
    svg.split('<svg').length === 2 &&
    [...svg.matchAll(/<\/?([^\s/>]*)/g)].every(([, name]) => SHAPES.has(name)) &&
    !/\s(?:on\w+|style|(?:xlink:)?href)=/i.test(svg),
  'Expected one plain SVG drawing',
);

const picture = z.object({
  file: z.string().regex(/^[a-z0-9-]+$/),
  width: z.int().positive(),
  height: z.int().positive(),
  alt: plain,
  label: html.optional(),
  caption: html.optional(),
  // A picture the reader opens on request. The text is the question to answer first.
  fold: html.optional(),
});
const part = z.discriminatedUnion('type', [
  z.object({ type: z.literal('text'), html }),
  z.object({ type: z.literal('heading'), label: html.optional(), html }),
  z.object({
    type: z.literal('pictures'),
    across: z.literal(true).optional(),
    items: z.array(picture).nonempty(),
  }),
  z.object({ type: z.literal('list'), items: z.array(html).nonempty() }),
  z.object({
    type: z.literal('table'),
    head: z.array(html).nonempty(),
    rows: z.array(z.array(html).nonempty()).nonempty(),
  }),
]);
const row = z.object({
  type: z.literal('row'),
  id: id.optional(),
  kind: z.enum(['lead', 'myth']).optional(),
  // Where the story is now: a stop on the map and the words for the strip on top.
  at: z.object({ stop: plain, label: plain.optional() }).optional(),
  body: z.array(part),
  notes: z.array(z.object({ id, n: plain.optional(), html })).default([]),
});
const map = z.object({
  type: z.literal('map'),
  id: id.optional(),
  title: plain.optional(),
  drawings: z.array(drawing).nonempty(),
  // What the lines and colours mean. The swatch is a small drawing.
  legend: z
    .array(z.object({ swatch: drawing.optional(), html }))
    .nonempty()
    .optional(),
  // Close-ups of the first drawing. Each shows the layer with the same name.
  views: z
    .array(
      z.object({
        name: id,
        label: plain.optional(),
        box: z.tuple([z.number(), z.number(), z.number(), z.number()]),
      }),
    )
    .optional(),
  stops: z
    .array(
      z.object({
        // The number or letter on the map. A place without one has a name such as h24.
        mark: plain,
        square: z.literal(true).optional(),
        name: plain,
        place: html.optional(),
        html: html.optional(),
        to: id.optional(),
        // The words of the link, when they are not the usual ones.
        go: plain.optional(),
      }),
    )
    .nonempty(),
});
const block = z.discriminatedUnion('type', [
  row,
  map,
  z.object({ type: z.literal('beside'), picture: row, rows: z.array(row).nonempty() }),
  z.object({
    type: z.literal('aside'),
    id: id.optional(),
    title: html,
    rows: z.array(row).nonempty(),
  }),
  z.object({
    type: z.literal('dates'),
    heads: z.tuple([plain, plain]).optional(),
    rows: z
      .array(z.object({ date: plain, here: html.optional(), world: html.optional() }))
      .nonempty(),
  }),
  z.object({
    type: z.literal('words'),
    items: z.array(z.object({ id, word: html, meaning: html })).nonempty(),
  }),
  z.object({
    type: z.literal('questions'),
    items: z.array(z.object({ html, source: html.optional() })).nonempty(),
  }),
]);

export const lessonSchema = z
  .object({
    published: z.boolean(),
    // The approved page this lesson was imported from.
    approved: z.object({ page: plain, sha256: z.string().regex(/^[0-9a-f]{64}$/) }),
    // The year the story begins, negative before our era. It orders the section.
    year: z.int(),
    // The last year, when the story takes more than one.
    until: z.int().optional(),
    era: tone,
    // For lists: the time alone and the main places. The period holds both and more.
    when: plain.optional(),
    place: z.array(plain).nonempty().optional(),
    title: plain,
    label: plain.optional(),
    period: plain,
    // The lesson brings a font, letters.woff2, for historic letters.
    letters: z.literal(true).optional(),
    // The opening picture of the approved page. A page without one may borrow a picture
    // from the lesson; the editor names it with --cover.
    cover: picture.extend({ borrowed: z.literal(true).optional() }).optional(),
    nav: z.array(z.object({ to: id, label: plain })).default([]),
    sections: z
      .array(z.object({ id, title: plain.optional(), blocks: z.array(block).nonempty() }))
      .nonempty(),
    whats_new: publication.optional(),
  })
  .refine((lesson) => !lesson.published || lesson.whats_new, {
    path: ['whats_new'],
    message: 'A published lesson needs its announcement',
  })
  .refine(
    ({ year, until, when }) => {
      if (until !== undefined) {
        if (until <= year || !when) return until > year;
        // A day or a century may stand in `when`, but «80–40» is two years. A year there must be
        // the first or the last, and a time that begins before our era says so.
        const time = when.replace(/(\d)\s(?=\d{3}(?!\d))/g, '$1');
        const named = /^\d+–\d+(\sдо\sн\.\sе\.)?$/.test(time) ? /\d+/g : /\d{3,}/g;
        const ends = [year, until].map(Math.abs);
        return (
          /до\sн\.\sе\./.test(time) === year < 0 &&
          (time.match(named) ?? []).every((number) => ends.includes(Number(number)))
        );
      }
      const one = when?.match(/^(?:близько\s)?(\d[\d\s]*?)(?:\s(?:рік|року))?(\sдо\sн\.\sе\.)?$/);
      return !when || (one && Number(one[1].replace(/\s/g, '')) * (one[2] ? -1 : 1) === year);
    },
    {
      path: ['until'],
      message:
        '`when` names `year` alone, or the lesson has its last year here, a later one, and names no other',
    },
  );

export const GO = 'До розповіді';
export type LessonData = z.infer<typeof lessonSchema>;
export type Block = LessonData['sections'][number]['blocks'][number];
export type Row = z.infer<typeof row>;
export type Picture = z.infer<typeof picture>;
export type MapBlock = z.infer<typeof map>;

export function rowsOf(block: Block): Row[] {
  if (block.type === 'row') return [block];
  if (block.type === 'aside') return block.rows;
  return block.type === 'beside' ? [block.picture, ...block.rows] : [];
}
export const blocksOf = (lesson: Pick<LessonData, 'sections'>) =>
  lesson.sections.flatMap((s) => s.blocks);
export const picturesOf = (lesson: Pick<LessonData, 'cover' | 'sections'>) => [
  ...(lesson.cover ? [lesson.cover] : []),
  ...blocksOf(lesson)
    .flatMap(rowsOf)
    .flatMap((r) => r.body)
    .flatMap((p) => (p.type === 'pictures' ? p.items : [])),
];

const strings = (value: unknown): string[] =>
  typeof value === 'string'
    ? [value]
    : value && typeof value === 'object'
      ? Object.values(value).flatMap(strings)
      : [];

/** Every link, map stop and picture must lead somewhere. */
export function validateLesson(lesson: LessonData) {
  const blocks = blocksOf(lesson);
  const rows = blocks.flatMap(rowsOf);
  const maps = blocks.filter((b) => b.type === 'map');
  const stops = maps.flatMap((m) => m.stops);
  const words = blocks.flatMap((b) => (b.type === 'words' ? b.items : []));
  const ids = [
    ...lesson.sections.map((s) => s.id),
    ...blocks.flatMap((b) => ('id' in b && b.type !== 'row' ? (b.id ?? []) : [])),
    ...rows.flatMap((r) => [...(r.id ? [r.id] : []), ...r.notes.map((n) => n.id)]),
    ...words.map((w) => w.id),
  ];
  const known = new Set(ids);
  if (known.size !== ids.length)
    throw new Error('Duplicate id: ' + ids.find((x, i) => ids.indexOf(x) !== i));
  for (const taken of ids) if (RESERVED.has(taken)) throw new Error('Reserved id: ' + taken);

  const wordIds = new Set(words.map((w) => w.id));
  for (const [, attributes, target] of strings([lesson.cover, lesson.sections])
    .join('\n')
    .matchAll(/<a\b([^>]*?)href="#([^"]+)"/g)) {
    if (!known.has(target)) throw new Error('Missing link target: ' + target);
    if (attributes.includes('class="word"') && !wordIds.has(target))
      throw new Error('Missing word: ' + target);
  }
  for (const { to } of [...lesson.nav, ...stops.flatMap((s) => (s.to ? [{ to: s.to }] : []))]) {
    if (!known.has(to)) throw new Error('Missing link target: ' + to);
  }
  for (const { drawings, stops: listed, views = [] } of maps) {
    const drawn = new Set(
      [...drawings.join('').matchAll(/\bdata-stop="([^"]+)"/g)].map(([, mark]) => mark),
    );
    const marks = listed.map((s) => s.mark);
    if (new Set(marks).size !== marks.length) throw new Error('Duplicate map stop');
    for (const mark of marks) if (!drawn.has(mark)) throw new Error('Stop not drawn: ' + mark);
    for (const mark of drawn)
      if (!marks.includes(mark)) throw new Error('Stop not explained: ' + mark);
    for (const { name } of views) {
      if (!drawings[0].includes('data-view="' + name + '"'))
        throw new Error('Missing map layer: ' + name);
    }
  }
  for (const { at } of rows) {
    if (at && !stops.some((s) => s.mark === at.stop)) throw new Error('Missing stop: ' + at.stop);
  }
  const numbers = rows.flatMap((r) => r.notes.flatMap((n) => n.n ?? []));
  if (new Set(numbers).size !== numbers.length) throw new Error('Duplicate note number');
}
