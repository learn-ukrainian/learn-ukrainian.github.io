// Compares an approved page with the lesson made from it. Nothing may be lost,
// added or changed: words, stress marks, links, pictures and their descriptions.
import type { Element } from 'happy-dom';
import { navOf, parsePage, scriptOf } from './convert.ts';
import { blocksOf, GO, picturesOf, type LessonData } from './lesson.ts';

// Controls of the one-file page. The site has its own.
const CONTROLS = [
  'button:not(.photo)',
  'dialog',
  '.jump',
  '.ref',
  '.here',
  '.follow',
  '.rail .card',
  '.mapside .card',
  '.card .pl',
  '.key .n',
  'details.note > summary',
].join();
// The headings of the dates. On a phone the page repeats them in every line.
const HEADS = '.tlh, .tl-head, .yr.top, .who, .tag, .wh';

// The script of the one-file page may hold words for its controls, and no others.
const SCRIPTED = new Set([
  'Показати карту',
  'Сховати карту',
  'Назад до розповіді',
  'Назад до карти',
  GO,
]);
const spokenBy = (script: string) =>
  [...script.matchAll(/(['"`])((?:(?!\1).)*[а-яіїєґ](?:(?!\1).)*)\1/gi)]
    .map(([, , text]) => decode(text).trim())
    .filter((text) => !SCRIPTED.has(text));

const decode = (html: string) =>
  html
    .replace(/<[^>]*>/g, ' ')
    .replaceAll('&nbsp;', '\u00a0')
    .replaceAll('&lt;', '<')
    .replaceAll('&gt;', '>')
    .replaceAll('&quot;', '"')
    .replaceAll('&amp;', '&');
// A no-break space is part of the approved text, so it does not split a token.
const tokens = (text: string) => text.split(/[ \t\r\n]+/).filter(Boolean);
const hrefs = (html: string) =>
  [...html.matchAll(/<a\b[^>]*\shref="([^"]+)"/g)].map(([, href]) => href.replaceAll('&amp;', '&'));

function difference(before: string[], after: string[]) {
  const count = new Map<string, number>();
  for (const item of before) count.set(item, (count.get(item) ?? 0) + 1);
  for (const item of after) count.set(item, (count.get(item) ?? 0) - 1);
  const pick = (sign: number) =>
    [...count].filter(([, n]) => n * sign > 0).map(([item, n]) => item + ' ×' + Math.abs(n));
  return { lost: pick(1), added: pick(-1) };
}

// Fields that name things for the program. The reader never sees them as text.
const SILENT = new Set('type id kind file to go mark at n alt views heads'.split(' '));
function visible(value: unknown, key = ''): string[] {
  if (SILENT.has(key)) return [];
  if (typeof value === 'string') return [value];
  if (!value || typeof value !== 'object') return [];
  return Object.entries(value).flatMap(([name, item]) => visible(item, name));
}

/** Removes the controls and the repeated headings, so only the text of the lesson is left. */
function strip(main: Element) {
  const page = main.ownerDocument;
  // One drawing may borrow a group from another. The reader sees it in both.
  for (const use of Array.from(main.querySelectorAll('.geo use'))) {
    use.replaceWith(page.getElementById(use.getAttribute('href')!.slice(1))!.cloneNode(true));
  }
  for (const control of Array.from(main.querySelectorAll(CONTROLS + ',' + HEADS))) {
    // In some keys the name of the stop is itself the control.
    if (!control.closest('.nm') && !control.querySelector('.nm')) control.remove();
  }
}

export function compareWithApproved(source: string, data: LessonData) {
  // A borrowed opening picture is not on the approved page.
  const lesson = data.cover?.borrowed ? { ...data, cover: undefined } : data;
  const page = parsePage(source);
  const main = page.querySelector('main')!;
  const pictures = Array.from(main.querySelectorAll('img')).map((img) =>
    [
      img.getAttribute('src')!.replace(/\.[a-z]+$/, ''),
      img.getAttribute('width'),
      img.getAttribute('height'),
      img.getAttribute('alt'),
    ].join(' | '),
  );
  // A stop links to the story from its name or from a link of its own.
  const jumps = Array.from(main.querySelectorAll('.key a.jump')).map(
    (a) => (a.closest('.nm') ? GO : a.textContent.trim()) + ' → ' + a.getAttribute('href'),
  );
  const heads = Array.from(main.querySelectorAll('.tlh, .tl-head, .yr.top')).flatMap((el) =>
    Array.from(el.children)
      .slice(-2)
      .map((column) => column.textContent.trim()),
  );
  strip(main);
  for (const link of Array.from(main.querySelectorAll('.nm a')))
    link.replaceWith(...link.childNodes);
  const { title, label, period, cover, sections } = lesson;
  const own = visible({ title, label, period, cover, sections });
  const blocks = blocksOf(lesson);
  const kept = blocks.flatMap((b) => (b.type === 'dates' ? (b.heads ?? []) : []));
  const targets = blocks.flatMap((b) =>
    b.type === 'map'
      ? b.stops.flatMap((stop) => (stop.to ? [(stop.go ?? GO) + ' → #' + stop.to] : []))
      : [],
  );
  const all = own.map(decode).join('\n');
  const contents = (nav: LessonData['nav']) => nav.map(({ to, label }) => label + ' → #' + to);
  return {
    contents: difference(contents(navOf(page)), contents(lesson.nav)),
    words: difference(
      tokens(decode(main.innerHTML)),
      own.flatMap((text) => tokens(decode(text))),
    ),
    script: { lost: spokenBy(scriptOf(page)).filter((text) => !all.includes(text)), added: [] },
    links: difference([...hrefs(main.innerHTML), ...jumps], [...own.flatMap(hrefs), ...targets]),
    heads: difference(heads, kept),
    pictures: difference(
      pictures,
      picturesOf(lesson).map((p) => [p.file, p.width, p.height, p.alt].join(' | ')),
    ),
  };
}

type Comparison = ReturnType<typeof compareWithApproved>;
export const differs = (comparison: Comparison) =>
  Object.values(comparison).some(({ lost, added }) => lost.length || added.length);

// What the page of the site adds around the lesson.
const ADDED = [
  '.start',
  '.bookmark',
  '.l-borrowed',
  '.l-views',
  '.l-card',
  '.l-mark',
  '.l-own',
  '.l-dates .l-label',
  '.l-note > .l-n',
  '.l-next',
  '.l-back',
  '.l-here',
  'dialog',
].join();

/** The first place where the page of the site reads differently from the approved page. */
export function firstDifference(source: string, rendered: string) {
  const [approved, own] = [source, rendered].map((html) => parsePage(html).querySelector('main')!);
  strip(approved);
  // Some pages keep the map beside the whole story. The site shows it at the list of places.
  approved.querySelector('ol.key')?.before(...approved.querySelectorAll('.rail svg.geo'));
  for (const added of Array.from(own.querySelectorAll(ADDED))) added.remove();
  const [before, after] = [approved, own].map((main) => tokens(decode(main.innerHTML)));
  const at = before.findIndex((word, i) => word !== after[i]);
  if (at < 0 && before.length === after.length) return;
  const place = at < 0 ? before.length : at;
  return [before, after].map((words) => words.slice(Math.max(0, place - 4), place + 6).join(' '));
}
