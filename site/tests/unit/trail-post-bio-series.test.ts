// @vitest-environment node
/**
 * The checks that hold for every biography. A life is covered as soon as its entry.json exists,
 * public or hidden, so a new life brings no test file of its own.
 *
 * Series-wide apparatus ratchet for every biography listed in site/src/data/bio/series.json.
 *
 * Baseline file: site/tests/unit/fixtures/bio-series-baseline.json
 * - Existing violations on origin/main live in `violations` and may only shrink.
 * - Any violation not in the baseline fails; any baseline entry whose violation is gone also fails.
 * - Exemptions for unconfirmed ULIF stresses live in `stressExemptions` ({ slug, word, reason }).
 * - Recorded reasons for Wikipedia citations live in `wikipediaReasons` ({ slug, url, reason }).
 * - Recorded reasons for all-approximate map stops live in `approxStopsReasons` ({ slug, reason }).
 * - Mistakes that later checks found on published pages live in KNOWN_CASES below, under the same rule.
 *
 * One-off command to shrink the baseline after fixing biographies
 * (preserves existing `stressExemptions`, `wikipediaReasons`, and `approxStopsReasons`;
 * refuses to add new violations unless `ALLOW_BASELINE_BOOTSTRAP=1` on an empty baseline;
 * refused when CI=true):
 *
 *   UPDATE_BIO_SERIES_BASELINE=1 npm --prefix site run test:unit -- tests/unit/trail-post-bio-series.test.ts
 */
import { execFileSync } from 'node:child_process';
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { setImmediate as nextTurn } from 'node:timers/promises';
import { experimental_AstroContainer as AstroContainer } from 'astro/container';
import { Window } from 'happy-dom';
import sharp from 'sharp';
import { afterAll, afterEach, describe, expect, it } from 'vitest';
import people from '../../src/data/bio/people.json';
import PersonPage from '../../src/pages/bio/[person].astro';
import { loadPublished } from '../../src/trail-post/bio/catalog';
import {
  decodeHtmlEntities,
  htmlInlineToMarkdown,
  htmlToMarkdown,
  isFragmentNavigationLabel,
  renderBiographyMarkdown,
} from '../../src/trail-post/bio/markdown';
import { storySchema, validateReferences, type Story } from '../../src/trail-post/shell/story';
import {
  PARAGRAPHS_PER_MINUTE,
  mixedScriptWords,
  proseWithoutUrlsOrCode,
  storyStrings,
  straightTypography,
  variantMissingStress,
  wikipediaUrls,
} from '../helpers/text-checks';

const BIO_DIR = join(process.cwd(), 'src/data/bio');
const ENTRIES_DIR = join(BIO_DIR, 'entries');
const SERIES_PATH = join(BIO_DIR, 'series.json');
const BASELINE_PATH = join(process.cwd(), 'tests/unit/fixtures/bio-series-baseline.json');

type CheckId =
  | 'missing-exercises'
  | 'unstressed-glossary-word'
  | 'verification-dump'
  | 'bare-note-code-markdown'
  | 'straight-typography'
  | 'unknown-not-list'
  | 'wikipedia-without-reason'
  | 'empty-family-note'
  | 'stale-transition-note'
  | 'duplicate-section-heading'
  | 'all-stops-approximate'
  | 'html-only-label-markdown'
  | 'reveal-button-missing-markdown'
  | 'mixed-script-or-invisible-character'
  | 'missing-section-cross-reference'
  | 'in-page-navigation-markdown'
  | 'inert-button'
  | 'paragraph-rhythm'
  | 'picture-credit-address'
  | 'store-id-or-production-note'
  | 'repeated-neighbouring-note'
  | 'second-glossary'
  | 'short-dash';

interface Violation {
  slug: string;
  check: CheckId;
  detail: string;
}

interface StressExemption {
  slug: string;
  word: string;
  reason: string;
}

interface WikipediaReason {
  slug: string;
  url: string;
  reason: string;
}

interface ApproxStopsReason {
  slug: string;
  reason: string;
}

interface Baseline {
  violations: Violation[];
  stressExemptions: StressExemption[];
  wikipediaReasons: WikipediaReason[];
  approxStopsReasons: ApproxStopsReason[];
}

interface LoadedBiography {
  slug: string;
  person: number;
  story: Story;
  markdown: string;
}

const MORPHOLOGY_ROW_RE =
  /(?:називн|родов|давальн|знахідн|орудн|місцев|кличн)\p{Script=Cyrillic}*\s+відмінок|відмінок\s+(?:множини|однини)|відмінкова\s+форма|назва\s+особи|(?:минулий|теперішній|майбутній)\s+час\s+дієслова|форма\s+(?:жіночого|чоловічого|середнього)\s+роду/iu;
const DICTIONARY_NAME_RE =
  /(?:СУМ-20|Словник\s+української\s+мови|Словники\s+України|Великий\s+тлумачний\s+словник|УМІФ|ВЕСУМ|ВТС|slovnyk\.me)/iu;
const DICTIONARY_DUMP_HEADING_RE = /^(?:джерела\s+словника|словник\s*[·:—-]\s*джерела)$/iu;
const DICTIONARY_EXCERPT_ROW_RE = new RegExp(
  `^[\\p{Script=Cyrillic}\\u0301’' -]{2,40}\\s*·\\s*[^·]*${DICTIONARY_NAME_RE.source}[^·]*·\\s*[«"„]`,
  'iu',
);

const NOTE_CODE_ATOM = '(?:[А-ЯІЇЄҐ][а-яіїєґ]?\\d+)';
const ONLY_NOTE_CODES_LINE_RE = new RegExp(
  `^[-*>\\s]*(?:\\*\\*)?${NOTE_CODE_ATOM}(?:\\*\\*)?(?:\\s*[·,;]\\s*(?:\\*\\*)?${NOTE_CODE_ATOM}(?:\\*\\*)?)*$`,
  'u',
);
const TRAILING_NOTE_CODE_RE = new RegExp(
  `(?:^|[\\s.!?:»")])(${NOTE_CODE_ATOM}(?:\\s*·\\s*${NOTE_CODE_ATOM})*)\\s*$`,
  'u',
);
const STANDALONE_NOTE_CODE_RE = new RegExp(
  `(?<![\\p{L}\\d\\[\`])${NOTE_CODE_ATOM}(?![\\p{L}\\d\\]\`])`,
  'gu',
);

const TRANSITION_HEADING_RE = /(?:перехід|^далі$)/iu;

function compareStrings(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}

function sortViolations(violations: Violation[]): Violation[] {
  return [...violations].sort(
    (a, b) =>
      compareStrings(a.slug, b.slug) ||
      compareStrings(a.check, b.check) ||
      compareStrings(a.detail, b.detail),
  );
}

function dedupeViolations(violations: Violation[]): Violation[] {
  const counts = new Map<string, number>();
  return violations.map((v) => {
    const key = `${v.slug}\0${v.check}\0${v.detail}`;
    const seen = (counts.get(key) ?? 0) + 1;
    counts.set(key, seen);
    return seen === 1 ? v : { ...v, detail: `${v.detail} (#${seen})` };
  });
}

function loadSeriesEntries(): LoadedBiography[] {
  const series = JSON.parse(readFileSync(SERIES_PATH, 'utf8')) as { order: number[] };
  const publishedByPerson = new Map(loadPublished().map((entry) => [entry.person, entry]));
  const allByPerson = new Map<number, LoadedBiography>();

  for (const slug of readdirSync(ENTRIES_DIR).sort(compareStrings)) {
    const raw = JSON.parse(readFileSync(join(ENTRIES_DIR, slug, 'entry.json'), 'utf8')) as Record<
      string,
      unknown
    >;
    const person = typeof raw.person === 'number' ? raw.person : -1;
    if (!series.order.includes(person)) continue;
    const published = publishedByPerson.get(person);
    if (published) {
      allByPerson.set(person, {
        slug: published.slug,
        person,
        story: published,
        markdown: renderBiographyMarkdown(published, published.slug),
      });
      continue;
    }
    const story = storySchema.parse(raw);
    validateReferences(story);
    allByPerson.set(person, {
      slug,
      person,
      story,
      markdown: renderBiographyMarkdown(story, slug),
    });
  }

  return series.order.flatMap((person) => {
    const found = allByPerson.get(person);
    return found ? [found] : [];
  });
}

function loadHiddenEntries(): LoadedBiography[] {
  const listed = new Set(seriesEntries.map((entry) => entry.slug));
  return readdirSync(ENTRIES_DIR)
    .sort(compareStrings)
    .filter((slug) => !listed.has(slug))
    .map((slug) => {
      const raw = JSON.parse(readFileSync(join(ENTRIES_DIR, slug, 'entry.json'), 'utf8'));
      const story = storySchema.parse(raw);
      validateReferences(story);
      return { slug, person: raw.person, story, markdown: renderBiographyMarkdown(story, slug) };
    });
}

function stripTagsToPlainText(html: string): string {
  return decodeHtmlEntities(
    html
      .replace(/<svg\b[\s\S]*?<\/svg>/gi, ' ')
      .replace(/<code\b[\s\S]*?<\/code>/gi, ' ')
      .replace(/<[^>]+>/g, ' '),
  )
    .replace(/\s+/g, ' ')
    .trim();
}

function joinPassages(parts: Story['sentence']): string {
  return parts.map((part) => (typeof part === 'string' ? part : part.label)).join('');
}

function splitHtmlNoteUnits(
  html: string,
  baseLocation: string,
): { location: string; html: string }[] {
  const outerDivMatch = html.match(/^\s*<div\b([^>]*)>([\s\S]*)<\/div>\s*$/i);
  const outerDivId = outerDivMatch?.[1].match(/\bid="([^"]+)"/i)?.[1];
  const body = outerDivMatch ? outerDivMatch[2] : html;

  const units: { location: string; html: string }[] = [];
  const itemMatches = [...body.matchAll(/<(li|p|tr)\b([^>]*)>([\s\S]*?)<\/\1>/gi)];
  const leafItems = itemMatches.filter((m) => {
    const tag = m[1].toLowerCase();
    const inner = m[3];
    if (tag === 'li' && /<ul\b|<ol\b/i.test(inner)) return false;
    return true;
  });

  if (leafItems.length === 0) {
    const loc = outerDivId ? `${baseLocation}#${outerDivId}` : baseLocation;
    return [{ location: loc, html }];
  }

  for (const m of leafItems) {
    const attrs = m[2];
    const inner = m[3];
    const id = attrs.match(/\bid="([^"]+)"/i)?.[1] ?? outerDivId;
    if (id) {
      units.push({ location: `${baseLocation}#${id}`, html: m[0] });
      continue;
    }
    const labelMatch = inner.match(/^\s*<(?:strong|b|a)\b[^>]*>([\s\S]*?)<\/(?:strong|b|a)>/i);
    const label = labelMatch ? stripTagsToPlainText(labelMatch[1]).slice(0, 40) : '';
    const loc = label ? `${baseLocation} (${label})` : baseLocation;
    units.push({ location: loc, html: m[0] });
  }
  return units;
}

// --- Check 1: «Після розповіді» missing or empty ---
function detectMissingExercises(entry: LoadedBiography): Violation[] {
  const blocks = entry.story.exercises;
  const hasContent =
    Array.isArray(blocks) &&
    blocks.length > 0 &&
    blocks.some((block) => htmlToMarkdown(block, 3).trim().length > 0);
  if (hasContent) return [];
  return [
    {
      slug: entry.slug,
      check: 'missing-exercises',
      detail: 'missing or empty exercises («Після розповіді»)',
    },
  ];
}

// --- Check 2: Glossary headword of >1 syllable without stress mark (U+0301) ---
function detectUnstressedGlossaryWords(
  entry: LoadedBiography,
  exemptions: StressExemption[],
  usedExemptions: Set<string>,
): Violation[] {
  const byWord = new Map(
    exemptions.filter((item) => item.slug === entry.slug).map((item) => [item.word, item]),
  );
  const violations: Violation[] = [];
  for (const item of entry.story.glossary) {
    const variants = item.word
      .split(',')
      .map((part) => part.trim())
      .filter(Boolean);
    const missingStress = variants.some((variant) => variantMissingStress(variant));
    if (!missingStress) continue;
    const exemption = byWord.get(item.word);
    if (exemption && exemption.reason.trim().length > 0) {
      usedExemptions.add(`${exemption.slug}\0${exemption.word}`);
      continue;
    }
    violations.push({
      slug: entry.slug,
      check: 'unstressed-glossary-word',
      detail: item.word,
    });
  }
  return violations;
}

// --- Check 3: Verification dump in learner-visible text ---
function normalizeHeadword(word: string): string {
  return word
    .replace(/\u0301/g, '')
    .trim()
    .toLowerCase();
}

function detectVerificationDumps(entry: LoadedBiography): Violation[] {
  const violations: Violation[] = [];
  const { story, slug } = entry;
  const glossaryHeadwords = story.glossary.flatMap((g) =>
    g.word
      .split(',')
      .map((part) => normalizeHeadword(part))
      .filter((part) => part.length > 0),
  );

  const checkHtmlForMorphologyTable = (html: string, location: string) => {
    for (const tableMatch of html.matchAll(/<table\b[\s\S]*?<\/table>/gi)) {
      let morphRows = 0;
      for (const rowMatch of tableMatch[0].matchAll(/<tr\b[\s\S]*?<\/tr>/gi)) {
        const rowText = stripTagsToPlainText(rowMatch[0]);
        if (MORPHOLOGY_ROW_RE.test(rowText)) morphRows += 1;
      }
      if (morphRows >= 2) {
        violations.push({
          slug,
          check: 'verification-dump',
          detail: `${location}: morphology-check table`,
        });
      }
    }
  };

  const checkSectionForDictionaryDump = (html: string, location: string, title?: string) => {
    const headings = [
      ...(title ? [title.trim()] : []),
      ...[...html.matchAll(/<h[2-6]\b[^>]*>([\s\S]*?)<\/h[2-6]>/gi)].map((m) =>
        stripTagsToPlainText(m[1]),
      ),
    ];
    const hasDumpHeading = headings.some((h) => DICTIONARY_DUMP_HEADING_RE.test(h));

    const rowItems = [...html.matchAll(/<(?:p|li)\b[^>]*>([\s\S]*?)<\/(?:p|li)>/gi)].map((m) =>
      stripTagsToPlainText(m[1]),
    );
    let dictRowCount = 0;
    for (const row of rowItems) {
      if (DICTIONARY_EXCERPT_ROW_RE.test(row)) {
        dictRowCount += 1;
        continue;
      }
      const norm = row.replace(/\u0301/g, '').toLowerCase();
      const startsWithGlossaryWord = glossaryHeadwords.some(
        (hw) =>
          norm.startsWith(`${hw} `) ||
          norm.startsWith(`${hw}·`) ||
          norm.startsWith(`${hw}—`) ||
          norm.startsWith(`${hw},`),
      );
      if (startsWithGlossaryWord && DICTIONARY_NAME_RE.test(row)) {
        dictRowCount += 1;
      }
    }

    if (hasDumpHeading || dictRowCount >= 3) {
      violations.push({
        slug,
        check: 'verification-dump',
        detail: `${location}: dictionary-excerpt list`,
      });
    }
  };

  for (const source of story.sources) {
    const loc = `sources.${source.id} (${source.title})`;
    const joined = source.body.join('\n');
    checkHtmlForMorphologyTable(joined, loc);
    checkSectionForDictionaryDump(joined, loc, source.title);
  }

  const extraSections: { loc: string; html: string; title?: string }[] = [
    ...(story.afterword
      ? [
          {
            loc: `afterword.${story.afterword.id}`,
            html: story.afterword.body.join('\n'),
            title: story.afterword.title,
          },
        ]
      : []),
    { loc: 'witness', html: story.witness.join('\n') },
    { loc: 'unknown', html: story.unknown },
    { loc: 'visit', html: story.visit.join('\n') },
    ...(story.media ? [{ loc: 'media', html: story.media.join('\n') }] : []),
    ...(story.reading ? [{ loc: 'reading', html: story.reading.join('\n') }] : []),
    ...(story.sentenceNote ? [{ loc: 'sentenceNote', html: story.sentenceNote.join('\n') }] : []),
    ...(story.exercises ? [{ loc: 'exercises', html: story.exercises.join('\n') }] : []),
  ];
  for (const ch of story.chapters) {
    for (const p of ch.paragraphs) {
      if (p.evidence) extraSections.push({ loc: `p.${p.n}.evidence`, html: p.evidence });
    }
  }

  for (const section of extraSections) {
    checkHtmlForMorphologyTable(section.html, section.loc);
    checkSectionForDictionaryDump(section.html, section.loc, section.title);
  }

  return dedupeViolations(violations);
}

// --- Check 4: Bare note code in the Markdown edition ---
function stripMarkdownProtectedSpans(line: string): string {
  return line
    .replace(/`[^`]*`/g, '')
    .replace(/\[[^\]]*\]\([^)]*\)/g, '')
    .replace(/\[[^\]]*\]/g, '')
    .replace(/https?:\/\/\S+/g, '');
}

function summarizeMarkdownLine(line: string): string {
  const clean = line
    .replace(/^[-*>\s]+/, '')
    .replace(/\*\*/g, '')
    .replace(/\s+/g, ' ')
    .trim();
  return clean.length <= 56 ? clean : `${clean.slice(0, 56).trimEnd()}…`;
}

function parseFragment(html: string) {
  const template = htmlParseWindow.document.createElement('template');
  template.innerHTML = html;
  return template;
}

function fragmentLinks(template: ReturnType<typeof parseFragment>) {
  return [...template.content.querySelectorAll('a[href]')].filter((a) =>
    a.getAttribute('href')!.trim().startsWith('#'),
  );
}

function linkLabel(link: { textContent: string }): string {
  return link.textContent.replace(/\s+/g, ' ').trim().replace(/\s*↗$/, '');
}

// Match occurrences in source order, even when two lines differ only by a link.
// The exporter prefixes paragraph evidence and brackets internal codes.
function sourceLineKey(line: string): string {
  return line
    .trim()
    .replace(/^\*\*Абзац \d+\.\*\* /, '')
    .replace(/[[\]]/g, '')
    .replace(/\s+/g, ' ');
}

function sourceNoteLines(story: Story) {
  const lines = new Map<string, string[][]>();
  const record = (line: string) => {
    const key = sourceLineKey(line);
    if (!key.match(STANDALONE_NOTE_CODE_RE)) return;
    const occurrences = lines.get(key) ?? [];
    occurrences.push(stripMarkdownProtectedSpans(line).match(STANDALONE_NOTE_CODE_RE) ?? []);
    lines.set(key, occurrences);
  };
  // Bracket links ourselves so a regression in the exporter cannot hide a leak.
  const bracketLinks = (html: string) => {
    const template = parseFragment(html);
    for (const link of fragmentLinks(template)) {
      const label = linkLabel(link);
      if (ONLY_NOTE_CODES_LINE_RE.test(label)) link.replaceWith(`[${label}]`);
    }
    return template.innerHTML;
  };
  for (const source of story.sources) record(`### ${source.title}`);
  for (const picture of [story.opening, ...story.pictures]) {
    record(`- ${htmlInlineToMarkdown(bracketLinks(picture.credit))}`);
  }
  for (const { html, baseHeadingLevel } of sourceSections(story)) {
    htmlToMarkdown(bracketLinks(html), baseHeadingLevel, true).split('\n').forEach(record);
  }
  return lines;
}

function detectBareNoteCodesInMarkdown(entry: LoadedBiography): Violation[] {
  const violations: Violation[] = [];
  const notes = new Map<string, number>();
  const renderedNotes = new Map<string, number>();
  for (const { text } of storyStrings(entry.story)) {
    if (!text.includes('#ref-note')) continue;
    for (const link of parseFragment(text).content.querySelectorAll('sup > a[href]')) {
      const number = link
        .getAttribute('href')!
        .trim()
        .match(/^#ref-note(\d+)$/)?.[1];
      if (number) notes.set(number, (notes.get(number) ?? 0) + 1);
    }
  }
  for (const [, number] of entry.markdown.matchAll(/\[прим\. (\d+)\]/gu)) {
    renderedNotes.set(number, (renderedNotes.get(number) ?? 0) + 1);
  }
  for (const [number, expected] of notes) {
    const actual = renderedNotes.get(number) ?? 0;
    if (actual !== expected) {
      violations.push({
        slug: entry.slug,
        check: 'bare-note-code-markdown',
        detail: `#ref-note${number} | expected ${expected} [прим. ${number}] marker(s), found ${actual}`,
      });
    }
  }
  const sourceLines = sourceNoteLines(entry.story);
  const lines = entry.markdown.split('\n');
  let currentSection = '#';
  let inSources = false;
  let inCodeFence = false;

  for (const line of lines) {
    const trimmed = line.trim();
    if (/^```/.test(trimmed)) {
      inCodeFence = !inCodeFence;
      continue;
    }
    if (inCodeFence || !trimmed) continue;
    if (line.startsWith('## ')) {
      currentSection = trimmed;
      if (trimmed === '## Джерела') inSources = true;
      continue;
    }

    const plain = inSources ? sourceLines.get(sourceLineKey(trimmed))?.shift() : undefined;
    const stripped = stripMarkdownProtectedSpans(trimmed)
      .replace(STANDALONE_NOTE_CODE_RE, (code) => {
        if (!plain) return code;
        const index = plain.indexOf(code);
        if (index < 0) return code;
        plain.splice(index, 1);
        return '';
      })
      .trim();
    if (!stripped) continue;

    if (ONLY_NOTE_CODES_LINE_RE.test(stripped)) {
      violations.push({
        slug: entry.slug,
        check: 'bare-note-code-markdown',
        detail: `${currentSection} | ${stripped}`,
      });
      continue;
    }

    const trailing = stripped.match(TRAILING_NOTE_CODE_RE);
    if (trailing) {
      violations.push({
        slug: entry.slug,
        check: 'bare-note-code-markdown',
        detail: `${currentSection} | ${trailing[1]} | ${summarizeMarkdownLine(trimmed)}`,
      });
      continue;
    }

    for (const token of stripped.match(STANDALONE_NOTE_CODE_RE) ?? []) {
      violations.push({
        slug: entry.slug,
        check: 'bare-note-code-markdown',
        detail: `${currentSection} | ${token} | ${summarizeMarkdownLine(trimmed)}`,
      });
    }
  }

  return dedupeViolations(violations);
}

// --- Check 5: Straight apostrophe between Cyrillic or straight double quote around Ukrainian ---
function extractMapTextLabels(svg: string): string {
  return [...svg.matchAll(/<text\b[^>]*>([\s\S]*?)<\/text>/gi)]
    .map((m) => stripTagsToPlainText(m[1]))
    .filter(Boolean)
    .join(' ');
}

function collectLearnerVisibleTexts(story: Story): { location: string; text: string }[] {
  const items: { location: string; text: string }[] = [
    { location: 'title', text: story.title },
    { location: 'role', text: story.role },
    { location: 'period', text: story.period },
    { location: 'duration', text: story.duration },
    { location: 'attribution', text: story.attribution },
    { location: 'opening.alt', text: story.opening.alt },
    { location: 'opening.caption', text: stripTagsToPlainText(story.opening.caption) },
    { location: 'opening.credit', text: stripTagsToPlainText(story.opening.credit) },
    { location: 'sentence', text: joinPassages(story.sentence) },
    { location: 'sourceIntro', text: stripTagsToPlainText(story.sourceIntro) },
  ];

  for (const pic of story.pictures) {
    items.push({ location: `pictures.${pic.file}.alt`, text: pic.alt });
    items.push({
      location: `pictures.${pic.file}.caption`,
      text: stripTagsToPlainText(pic.caption),
    });
    items.push({
      location: `pictures.${pic.file}.credit`,
      text: stripTagsToPlainText(pic.credit),
    });
  }

  for (const ch of story.chapters) {
    items.push({ location: `chapter.${ch.number}.title`, text: ch.title });
    for (const p of ch.paragraphs) {
      items.push({ location: `p.${p.n}`, text: joinPassages(p.text) });
      if (p.evidence) {
        items.push({ location: `p.${p.n}.evidence`, text: stripTagsToPlainText(p.evidence) });
      }
    }
  }

  story.maps.forEach((svg, idx) => {
    const labels = extractMapTextLabels(svg);
    if (labels) items.push({ location: `maps.${idx}`, text: labels });
  });

  for (const stop of story.stops) {
    items.push({ location: `stops.p${stop.paragraph}`, text: `${stop.date} ${stop.town}` });
  }

  for (const entry of story.glossary) {
    items.push({
      location: `glossary.${entry.word}`,
      text: `${entry.word} — ${entry.meaning} (${entry.source})`,
    });
  }

  for (const y of story.years) {
    items.push({ location: `years.${y.date}`, text: `${y.date} ${y.event}` });
  }

  if (story.family.list) {
    for (const block of story.family.list) {
      for (const unit of splitHtmlNoteUnits(block, 'family.list')) {
        items.push({ location: unit.location, text: stripTagsToPlainText(unit.html) });
      }
    }
  } else {
    for (const group of ['before', 'beside', 'after'] as const) {
      for (const member of story.family[group]) {
        items.push({
          location: `family.${group}.${member.name}`,
          text: `${member.name} ${stripTagsToPlainText(member.note)}`,
        });
      }
    }
  }

  if (story.afterword) {
    items.push({ location: `afterword.${story.afterword.id}.title`, text: story.afterword.title });
    for (const block of story.afterword.body) {
      for (const unit of splitHtmlNoteUnits(block, `afterword.${story.afterword.id}`)) {
        items.push({ location: unit.location, text: stripTagsToPlainText(unit.html) });
      }
    }
  }

  const htmlBlockGroups: [string, string[] | undefined][] = [
    ['world', story.world],
    ['witness', story.witness],
    ['unknown', [story.unknown]],
    ['visit', story.visit],
    ['media', story.media],
    ['reading', story.reading],
    ['sentenceNote', story.sentenceNote],
    ['exercises', story.exercises],
  ];
  for (const [name, blocks] of htmlBlockGroups) {
    if (!blocks) continue;
    for (const block of blocks) {
      for (const unit of splitHtmlNoteUnits(block, name)) {
        items.push({ location: unit.location, text: stripTagsToPlainText(unit.html) });
      }
    }
  }

  for (const source of story.sources) {
    items.push({ location: `sources.${source.id}.title`, text: source.title });
    for (const block of source.body) {
      for (const unit of splitHtmlNoteUnits(block, `sources.${source.id}`)) {
        items.push({ location: unit.location, text: stripTagsToPlainText(unit.html) });
      }
    }
  }

  return items;
}

function detectStraightTypography(entry: LoadedBiography): Violation[] {
  const violations: Violation[] = [];
  for (const { location, text } of collectLearnerVisibleTexts(entry.story)) {
    for (const found of straightTypography(text)) {
      violations.push({
        slug: entry.slug,
        check: 'straight-typography',
        detail: `${location} | ${found}`,
      });
    }
  }

  return dedupeViolations(violations);
}

// --- Check 6: «Що залишилося невідомим» rendered as plain paragraphs instead of a list ---
function detectUnknownNotList(entry: LoadedBiography): Violation[] {
  const html = entry.story.unknown;
  const hasListHtml = /<(?:ul|ol)\b[\s\S]*?<li\b/i.test(html);
  const md = htmlToMarkdown(html, 3);
  const lines = md.split('\n').filter((line) => line.trim().length > 0);
  const allListLines =
    lines.length > 0 && lines.every((line) => /^(?:-\s+|\d+\.\s+| {2,})/.test(line));
  if (hasListHtml && allListLines) return [];
  return [
    {
      slug: entry.slug,
      check: 'unknown-not-list',
      detail: 'unknown field rendered as plain paragraphs instead of a list',
    },
  ];
}

// --- Check 7: Every Wikipedia citation requires a reason and counts toward the series ceiling ---
function collectWikipediaCitations(entry: LoadedBiography) {
  return storyStrings(entry.story).flatMap(({ location, text }) => {
    const urls = new Set<string>();
    let visible = text;
    if (text.includes('<')) {
      const root = parseFragment(text).content;
      for (const link of root.querySelectorAll('a[href]')) {
        const href = link.getAttribute('href')!.trim();
        const url = URL.parse(
          href.startsWith('//') ? 'https:' + href : href.includes('://') ? href : 'https://' + href,
        );
        if (url && /^https?:$/.test(url.protocol) && /(^|\.)wikipedia\.org$/i.test(url.hostname))
          urls.add(href);
      }
      root.querySelectorAll('*').forEach((node) => {
        node.before(' ');
        node.after(' ');
      });
      visible = root.textContent;
    }
    for (const url of wikipediaUrls(visible)) urls.add(url);
    return [...urls].map((url) => ({ slug: entry.slug, location, url }));
  });
}

// --- Check 8: Family node with an empty note ---
function detectEmptyFamilyNotes(entry: LoadedBiography): Violation[] {
  const { family } = entry.story;
  const violations: Violation[] = [];
  if (family.list) {
    family.list.forEach((item, idx) => {
      if (htmlToMarkdown(item, 3).trim().length === 0) {
        violations.push({
          slug: entry.slug,
          check: 'empty-family-note',
          detail: `family.list[${idx}]`,
        });
      }
    });
    return violations;
  }
  for (const group of ['before', 'beside', 'after'] as const) {
    for (const member of family[group]) {
      if (htmlToMarkdown(member.note, 3).trim().length === 0) {
        violations.push({
          slug: entry.slug,
          check: 'empty-family-note',
          detail: `family.${group}: ${member.name}`,
        });
      }
    }
  }
  return dedupeViolations(violations);
}

// --- Check 9: Transition note naming a different life than «Далі» ---
function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function extractTransitionSegments(story: Story): { location: string; text: string }[] {
  const segments: { location: string; text: string }[] = [];
  if (story.next?.body?.length) {
    segments.push({
      location: 'next.body',
      text: stripTagsToPlainText(story.next.body.join('\n')),
    });
  }
  for (const source of story.sources) {
    const joined = source.body.join('\n');
    if (TRANSITION_HEADING_RE.test(source.title.trim())) {
      segments.push({
        location: `sources.${source.id} (${source.title})`,
        text: stripTagsToPlainText(joined),
      });
      continue;
    }
    const headingRe = /<h([2-6])\b[^>]*>([\s\S]*?)<\/h\1>/gi;
    const headings = [...joined.matchAll(headingRe)].map((m) => ({
      level: Number(m[1]),
      title: stripTagsToPlainText(m[2]),
      index: m.index!,
      end: m.index! + m[0].length,
    }));
    for (let i = 0; i < headings.length; i += 1) {
      const h = headings[i];
      if (!TRANSITION_HEADING_RE.test(h.title)) continue;
      const nextSameOrHigher = headings.slice(i + 1).find((other) => other.level <= h.level);
      const slice = joined.slice(h.end, nextSameOrHigher ? nextSameOrHigher.index : undefined);
      segments.push({
        location: `sources.${source.id} (${h.title})`,
        text: stripTagsToPlainText(slice),
      });
    }
  }
  return segments;
}

function detectStaleTransitionNotes(
  entry: LoadedBiography,
  allEntries: LoadedBiography[],
): Violation[] {
  const expectedNextTitle = entry.story.next?.title;
  const otherTitles = allEntries
    .filter((other) => other.slug !== entry.slug && other.story.title !== expectedNextTitle)
    .map((other) => other.story.title);
  if (otherTitles.length === 0) return [];

  const violations: Violation[] = [];
  for (const seg of extractTransitionSegments(entry.story)) {
    for (const title of otherTitles) {
      const titleRe = new RegExp(`(?<!\\p{L})${escapeRegExp(title)}(?!\\p{L})`, 'iu');
      if (titleRe.test(seg.text)) {
        violations.push({
          slug: entry.slug,
          check: 'stale-transition-note',
          detail: `${seg.location}: names «${title}» instead of «${expectedNextTitle ?? 'none'}»`,
        });
      }
    }
  }
  return dedupeViolations(violations);
}

// --- Check 10: Duplicate section headings within one page ---
function extractVisibleHeadingText(rawHeading: string): string {
  // markdown.ts emits **...**, *...*, `...`, and [label](url) for inline heading markup,
  // never underscore emphasis; keep literal underscores intact.
  return rawHeading
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/`([^`]*)`/g, '$1')
    .replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/\*([^*]+)\*/g, '$1')
    .replace(/\\([\\*`[\]])/g, '$1')
    .trim()
    .replace(/\s+/g, ' ');
}

function detectDuplicateSectionHeadings(entry: LoadedBiography): Violation[] {
  const lines = entry.markdown.split('\n');
  const byLevelAndText = new Map<string, { level: number; text: string; count: number }>();
  const withinSourcesByText = new Map<
    string,
    { text: string; count: number; levels: Set<number> }
  >();
  let inSources = false;
  let inCodeFence = false;

  for (const line of lines) {
    const trimmed = line.trim();
    if (/^```/.test(trimmed)) {
      inCodeFence = !inCodeFence;
      continue;
    }
    if (inCodeFence) continue;
    const m = trimmed.match(/^(#{1,6})\s+(.+)$/);
    if (!m) continue;

    const level = m[1].length;
    const text = extractVisibleHeadingText(m[2]);
    const norm = text.toLowerCase();

    if (level === 2) {
      inSources = norm === 'джерела';
    }

    const levelKey = `${level}\0${norm}`;
    const existing = byLevelAndText.get(levelKey);
    if (existing) {
      existing.count += 1;
    } else {
      byLevelAndText.set(levelKey, { level, text, count: 1 });
    }

    if (inSources && level >= 3) {
      const srcExisting = withinSourcesByText.get(norm);
      if (srcExisting) {
        srcExisting.count += 1;
        srcExisting.levels.add(level);
      } else {
        withinSourcesByText.set(norm, { text, count: 1, levels: new Set([level]) });
      }
    }
  }

  const violations: Violation[] = [];
  const reportedTexts = new Set<string>();
  for (const { level, text, count } of byLevelAndText.values()) {
    if (count > 1) {
      reportedTexts.add(text.toLowerCase());
      violations.push({
        slug: entry.slug,
        check: 'duplicate-section-heading',
        detail: `${'#'.repeat(level)} ${text} (×${count})`,
      });
    }
  }
  for (const [norm, { text, count }] of withinSourcesByText.entries()) {
    if (count > 1 && !reportedTexts.has(norm)) {
      violations.push({
        slug: entry.slug,
        check: 'duplicate-section-heading',
        detail: `## Джерела | ${text} (×${count})`,
      });
    }
  }
  return dedupeViolations(violations);
}

// --- Check 11: Every map stop flagged approximate (>3 stops) without recorded reason ---
function detectAllStopsApproximate(
  entry: LoadedBiography,
  reasons: ApproxStopsReason[],
  usedReasons: Set<string>,
): Violation[] {
  const { stops } = entry.story;
  if (stops.length <= 3 || !stops.every((stop) => stop.approx)) return [];
  const recorded = reasons.find((item) => item.slug === entry.slug);
  if (recorded && recorded.reason.trim().length > 0) {
    usedReasons.add(recorded.slug);
    return [];
  }
  return [
    {
      slug: entry.slug,
      check: 'all-stops-approximate',
      detail: `all ${stops.length} map stops flagged approximate`,
    },
  ];
}

// --- Check 12: HTML-only control, fold, or button labels left in the Markdown edition ---
function detectHtmlOnlyLabelsInMarkdown(entry: LoadedBiography): Violation[] {
  const controlLines = new Set<string>();
  const emptyFoldLines = new Set<string>();
  const bareSummaryLines = new Set<string>();
  const danglingAnchorLines = new Set<string>();

  const labelOf = (node: { textContent: string }) => node.textContent.replace(/\s+/g, ' ').trim();
  // The exporter joins each section's array items before reading folds and siblings.
  for (const { html } of collectHtmlSections(entry.story)) {
    const template = parseFragment(html);
    const root = template.content;
    for (const summary of root.querySelectorAll('summary')) {
      const label = labelOf(summary);
      if (!label) continue;
      const details = summary.closest('details');
      if (!details) bareSummaryLines.add(label);
      else if (
        summary.parentElement === details &&
        details.querySelector(':scope > summary') === summary
      ) {
        const copy = details.cloneNode(true);
        copy.querySelector(':scope > summary')!.remove();
        if (!htmlToMarkdown(copy.innerHTML, 3).trim()) emptyFoldLines.add(label);
      }
    }
    root.querySelectorAll('svg,code').forEach((node) => node.replaceWith(' '));
    for (const div of root.querySelectorAll('div[role="tablist"],div.only-js')) {
      const label = labelOf(div);
      if (label) controlLines.add(label);
    }
    const control = 'button:not(.card):not(.word)';
    for (const button of root.querySelectorAll(control)) {
      let group = labelOf(button);
      if (!group) continue;
      controlLines.add(group);
      // A dot can be part of a label. Join only consecutive siblings, in DOM order.
      for (let next = button.nextSibling; next; next = next.nextSibling) {
        if (
          next instanceof htmlParseWindow.Comment ||
          (next instanceof htmlParseWindow.Text && !next.textContent.trim())
        )
          continue;
        if (!(next instanceof htmlParseWindow.Element) || !next.matches(control)) break;
        group += ' · ' + labelOf(next);
        controlLines.add(group);
      }
    }
    for (const link of fragmentLinks(template)) {
      const label = linkLabel(link);
      if (
        label &&
        !/^\d+$/.test(label) &&
        !ONLY_NOTE_CODES_LINE_RE.test(label) &&
        !/^[А-ЯІЇЄҐ]$/u.test(label)
      ) {
        danglingAnchorLines.add(label);
      }
    }
  }

  const lines = entry.markdown
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean);
  const violations: Violation[] = [];
  let currentSection = '#';
  let inCodeFence = false;
  for (const [i, line] of lines.entries()) {
    if (line.startsWith('```')) {
      inCodeFence = !inCodeFence;
      continue;
    }
    if (inCodeFence) continue;
    if (line.startsWith('## ')) {
      currentSection = line;
      continue;
    }

    const label = line.replace(/\*\*/g, '');
    const next = lines[i + 1] ?? '';
    let kind: string;
    if (controlLines.has(label)) {
      // A bold figcaption above a quote is the attribution, even if a button shares its name.
      if (/^\*\*[^*]+\*\*$/.test(line) && next.startsWith('> ')) continue;
      kind = 'control';
    } else if (emptyFoldLines.has(label)) {
      kind = 'empty-fold';
    } else if (bareSummaryLines.has(label)) {
      if (next && !/^#{1,6}\s+/.test(next) && !bareSummaryLines.has(next.replace(/\*\*/g, '')))
        continue;
      kind = 'empty-fold';
    } else if (currentSection !== '## Джерела' && danglingAnchorLines.has(line)) {
      kind = 'dangling-anchor';
    } else continue;
    violations.push({
      slug: entry.slug,
      check: 'html-only-label-markdown',
      detail: `${currentSection} | ${kind} | ${line}`,
    });
  }

  return dedupeViolations(violations);
}

const htmlParseWindow = new Window({
  settings: {
    disableJavaScriptEvaluation: true,
    disableJavaScriptFileLoading: true,
    disableCSSFileLoading: true,
  },
});
afterAll(async () => {
  await htmlParseWindow.happyDOM.close();
});
// happy-dom holds its query results in WeakRefs, and those keep every parsed page in memory until
// the event loop turns. Synchronous cases never let it turn: 41 lives filled the 2 GB heap.
afterEach(() => nextTurn());

// --- Check 13: data-reveal button visible text missing before its controlled panel in Markdown ---
function section(
  location: string,
  content: string | string[],
  baseHeadingLevel = 3,
  keepStandaloneFragments = false,
) {
  const html = Array.isArray(content) ? content.join('\n') : content;
  return { location, html, baseHeadingLevel, keepStandaloneFragments };
}

function sourceSections(story: Story) {
  return [
    section('sourceIntro', story.sourceIntro, 3, true),
    ...story.chapters.flatMap((chapter) =>
      chapter.paragraphs.flatMap((p) =>
        p.evidence ? [section(`p.${p.n}.evidence`, p.evidence, 4, true)] : [],
      ),
    ),
    ...story.sources.map((source) => section(`sources.${source.id}`, source.body, 4, true)),
  ];
}

function collectHtmlSections(story: Story) {
  return [
    ...(story.afterword ? [section(`afterword.${story.afterword.id}`, story.afterword.body)] : []),
    section('witness', story.witness),
    section('unknown', story.unknown),
    section('visit', story.visit),
    section('media', story.media ?? []),
    section('reading', story.reading ?? []),
    section('sentenceNote', story.sentenceNote ?? []),
    section('next.body', story.next?.body ?? []),
    section('exercises', story.exercises ?? []),
    section('family.list', story.family.list ?? [], 3, true),
    section('world', story.world ?? [], 3, true),
    ...(['before', 'beside', 'after'] as const).flatMap((group) =>
      story.family[group].map((member) => section(`family.${group}.${member.name}`, member.note)),
    ),
    ...sourceSections(story),
  ].filter(({ html }) => html);
}

function detectRevealButtonsMissingInMarkdown(entry: LoadedBiography): Violation[] {
  const violations: Violation[] = [];
  const doc = htmlParseWindow.document;
  const markdown = entry.markdown.replace(/^(?: {2,}|- )(?=\S)/gm, '');

  for (const section of collectHtmlSections(entry.story)) {
    if (!/data-reveal/i.test(section.html)) continue;
    doc.body.innerHTML = section.html;
    try {
      const buttons = Array.from(doc.body.querySelectorAll('button[data-reveal]'));
      for (const button of buttons) {
        const scratch = doc.createElement('div');
        scratch.innerHTML = button.innerHTML;
        scratch.querySelectorAll('svg, script, style, template').forEach((node) => node.remove());
        const label = (scratch.textContent ?? '').replace(/\s+/g, ' ').trim();
        if (!label) continue;

        const targetId = button.getAttribute('aria-controls')?.trim();
        if (!targetId) {
          violations.push({
            slug: entry.slug,
            check: 'reveal-button-missing-markdown',
            detail: `${section.location} | missing aria-controls | ${label}`,
          });
          continue;
        }
        const panel = doc.getElementById(targetId);
        if (!panel) {
          violations.push({
            slug: entry.slug,
            check: 'reveal-button-missing-markdown',
            detail: `${section.location}#${targetId} | missing controlled element | ${label}`,
          });
          continue;
        }

        const panelMd = htmlToMarkdown(
          panel.outerHTML,
          section.baseHeadingLevel,
          section.keepStandaloneFragments,
        ).trim();
        const escapedLabel = label.replace(/[\\`*_[\]<>~&#]/g, '\\$&');
        if (!panelMd) {
          const hasLabel =
            markdown.includes(label) || (escapedLabel !== label && markdown.includes(escapedLabel));
          if (!hasLabel) {
            violations.push({
              slug: entry.slug,
              check: 'reveal-button-missing-markdown',
              detail: `${section.location}#${targetId} | ${label}`,
            });
          }
          continue;
        }

        const panelIndex = markdown.indexOf(panelMd);
        if (panelIndex === -1) {
          violations.push({
            slug: entry.slug,
            check: 'reveal-button-missing-markdown',
            detail: `${section.location}#${targetId} | controlled panel missing in Markdown | ${label}`,
          });
          continue;
        }

        const promptHeading = `${'#'.repeat(Math.min(6, section.baseHeadingLevel + 1))} ${escapedLabel}`;
        const beforePanel = markdown.slice(0, panelIndex).trimEnd();
        if (!beforePanel.endsWith(promptHeading)) {
          violations.push({
            slug: entry.slug,
            check: 'reveal-button-missing-markdown',
            detail: `${section.location}#${targetId} | ${label}`,
          });
        } else if (button.classList.contains('card')) {
          const previousBlock = beforePanel
            .slice(0, -promptHeading.length)
            .trimEnd()
            .split('\n')
            .at(-1);
          if (previousBlock && extractVisibleHeadingText(previousBlock) === label) {
            violations.push({
              slug: entry.slug,
              check: 'reveal-button-missing-markdown',
              detail: `${section.location}#${targetId} | duplicate card prompt | ${label}`,
            });
          }
        }
      }
    } finally {
      doc.body.innerHTML = '';
    }
  }

  return dedupeViolations(violations);
}

// A source code left unexpanded, or a Latin letter posing as a Ukrainian word.
const STRAY_MARK_RE = /\{[A-Z]+\d*:\d+\}|(?<=[а-яіїєґ][,;]? )[aceiopxy](?= [а-яіїєґ])/g;

function detectMixedScriptsAndInvisibleCharacters(entry: LoadedBiography): Violation[] {
  const check = 'mixed-script-or-invisible-character';
  const { slug, story, markdown } = entry;
  const violations: Violation[] = [];
  const template = htmlParseWindow.document.createElement('template');
  const passages = [
    { location: 'sentence', text: joinPassages(story.sentence) },
    ...story.chapters.flatMap((chapter) =>
      chapter.paragraphs.map((p) => ({ location: `p.${p.n}`, text: joinPassages(p.text) })),
    ),
  ];

  for (const { location, text } of [
    ...storyStrings(story),
    ...passages,
    { location: 'Markdown', text: markdown },
  ]) {
    // The pinned Stus quotation has one discretionary source hyphen. The exporter
    // removes it, and any additional hyphen of this kind still fails this check.
    const raw =
      slug === 'vasyl-stus' && location === 'sources.6.body.0'
        ? text.replace(
            '«Маю себе за лю\u00ADдину, що пише вірші.»',
            '«Маю себе за людину, що пише вірші.»',
          )
        : text;
    let visible = raw;
    let decoded = raw;
    if (location !== 'Markdown' && /[<&]/.test(raw)) {
      template.innerHTML = raw;
      const fragment = template.content;
      decoded = fragment.textContent;
      fragment.querySelectorAll('pre,code,script,style').forEach((node) => node.replaceWith(' '));
      // The reader displays the attribution in captions on a separate line.
      if (location.endsWith('.caption')) {
        fragment.querySelectorAll('small').forEach((node) => node.before(' '));
      }
      // Inline markup can split a single word. Block boundaries separate words.
      fragment
        .querySelectorAll(
          'article,aside,blockquote,br,details,div,figcaption,figure,h1,h2,h3,h4,h5,h6,li,p,section,summary,td,th,text',
        )
        .forEach((node) => {
          node.before(' ');
          node.after(' ');
        });
      visible = fragment.textContent;
    }
    const invisible = new Set((raw + decoded).match(/\p{Cf}/gu));
    for (const char of invisible) {
      const codePoint = char.codePointAt(0)!.toString(16).toUpperCase().padStart(4, '0');
      violations.push({ slug, check, detail: `${location} | U+${codePoint}` });
    }

    for (const [found] of visible.matchAll(STRAY_MARK_RE)) {
      violations.push({ slug, check, detail: `${location} | ${found}` });
    }

    // Preserve the publisher's mixed-script masthead in this Franko citation only.
    if (slug === 'ivan-franko' && visible.includes('«Родинні трагедії Івана Франка»')) {
      visible = visible.replace(
        '«НейроNEWS», 2018, № 1 (94), с. 56–62.',
        '2018, № 1 (94), с. 56–62.',
      );
    }
    for (const word of mixedScriptWords(visible)) {
      violations.push({ slug, check, detail: `${location} | ${word}` });
    }
  }
  return violations;
}

function sectionName(text: string): string {
  return extractVisibleHeadingText(text)
    .normalize('NFC')
    .replace(/[.:!?]$/u, '')
    .toLowerCase();
}

function detectMissingSectionCrossReferences(entry: LoadedBiography): Violation[] {
  const sections = new Map<string, Set<string>>();
  const parents: { level: number; items: Set<string> }[] = [];
  const lines = proseWithoutUrlsOrCode(entry.markdown).split('\n');

  for (const line of lines) {
    const heading = line.trim().match(/^(#{1,6})\s+(.+)$/);
    if (heading) {
      const level = heading[1].length;
      const name = sectionName(heading[2]);
      while (parents.length && parents[parents.length - 1].level >= level) parents.pop();
      for (const parent of parents) parent.items.add(name);
      const items = sections.get(name) ?? new Set<string>();
      sections.set(name, items);
      parents.push({ level, items });
      continue;
    }
    // Witness notes can name an item with a bold run-in heading instead of an ATX heading.
    const item = line.trim().match(/^(?:(?:[-*+] |\d+\. ))?\*\*(.+?)\*\*/)?.[1];
    if (item) for (const parent of parents) parent.items.add(sectionName(item));
  }

  const references = lines
    .join('\n')
    .matchAll(
      /(?<!\p{L})(?:див\.\s+(?:(?:у|в)\s+)?розділ(?:і)?|(?:у|в)\s+розділі)\s+«([^»\n]+)»(?:\s*,\s*«([^»\n]+)»)?/giu,
    );
  const violations: Violation[] = [];
  for (const [reference, section, item] of references) {
    const items = sections.get(sectionName(section));
    if (!items || (item && !items.has(sectionName(item)))) {
      violations.push({
        slug: entry.slug,
        check: 'missing-section-cross-reference',
        detail: reference,
      });
    }
  }
  return dedupeViolations(violations);
}

function detectInPageNavigationLeaks(entry: LoadedBiography): Violation[] {
  const normalize = (text: string) => text.replace(/\s+/g, ' ').trim();
  const markdown = entry.markdown
    .split('\n')
    .map((line) => extractVisibleHeadingText(line.replace(/\[↗\]\([^)]*\)/g, '')));
  const lines = new Set(markdown.map((line) => line.replace(/^(?:[-*+] |\d+\. )/, '')));
  const violations: Violation[] = [];
  const template = htmlParseWindow.document.createElement('template');

  const fragments = [
    ...collectHtmlSections(entry.story).map(({ location, html }) => ({
      location,
      html,
    })),
    ...[entry.story.opening, ...entry.story.pictures].flatMap((picture) => [
      { location: `${picture.file}.caption`, html: picture.caption },
      { location: `${picture.file}.credit`, html: picture.credit },
    ]),
  ];
  for (const { location, html } of fragments) {
    if (!/<a\b/i.test(html)) continue;
    template.innerHTML = html;
    for (const anchor of template.content.querySelectorAll('a[href]')) {
      const target = anchor.getAttribute('href')?.trim() ?? '';
      if (!target.startsWith('#')) continue;
      const label = normalize(anchor.textContent);
      const wrapper = anchor.closest('.back,.noteLink');
      const nav = anchor.closest('nav');
      let leaked: string | undefined;
      if (wrapper) {
        const control = normalize(wrapper.textContent.replace(/↗/g, ''));
        if (lines.has(control)) leaked = control;
      } else if (nav) {
        const menuItem = normalize(
          Array.from(anchor.children, (node) => node.textContent).join(' — '),
        );
        leaked = [menuItem, label].find((item) => item && lines.has(item));
      } else if (isFragmentNavigationLabel(label)) {
        const plain = label.replace(/\s*↗$/, '');
        const context = anchor.closest('p,li,td,th,figcaption')?.textContent;
        const candidate = context
          ? normalize(context).replace(label, plain || label)
          : plain || label;
        if (markdown.some((line) => line.includes(candidate))) leaked = label;
      }
      if (leaked) {
        violations.push({
          slug: entry.slug,
          check: 'in-page-navigation-markdown',
          detail: `${location} | ${target} | ${leaked}`,
        });
      }
    }
  }
  return dedupeViolations(violations);
}

function detectInertButtons(entry: LoadedBiography): Violation[] {
  const doc = htmlParseWindow.document;
  const fragments = [
    { location: 'exercises', text: (entry.story.exercises ?? []).join('\n') },
    ...storyStrings(entry.story).filter(({ location }) => !location.startsWith('exercises.')),
  ];

  // The reader wires exercises inside #practice and glossary buttons throughout the page.
  // ARIA announces a relationship but does not implement a click handler.
  const template = doc.createElement('template');
  const violations: Violation[] = [];
  for (const { location, text } of fragments) {
    if (!/<button\b/i.test(text)) continue;
    template.innerHTML = text;
    const target = (id: string | null) => (id ? template.content.getElementById(id) : null);
    for (const button of template.content.querySelectorAll('button')) {
      const controls = target(button.getAttribute('aria-controls'));
      const word = button.getAttribute('data-word');
      const pick = button.closest('[data-pick]')?.getAttribute('data-pick');
      const choices = button.closest('[data-choices]')?.getAttribute('data-choices') ?? null;
      const form = button.getAttribute('form');
      const hasForm = form ? target(form)?.localName === 'form' : button.closest('form') !== null;
      const hasNativeAction =
        (hasForm && ['submit', 'reset'].includes(button.type)) ||
        (button.hasAttribute('command') && target(button.getAttribute('commandfor'))) ||
        target(button.getAttribute('popovertarget'))?.hasAttribute('popover');
      const hasGlossaryAction =
        button.classList.contains('word') &&
        word !== null &&
        /^\d+$/.test(word) &&
        Number(word) < entry.story.glossary.length;
      const hasExerciseAction =
        location === 'exercises' &&
        ((button.hasAttribute('data-reveal') && controls) ||
          (button.getAttribute('role') === 'tab' && button.closest('[data-tabs]') && controls) ||
          (button.classList.contains('card') && pick && target(`${pick}-after`) && controls) ||
          (target(choices) && target(button.getAttribute('data-for'))));
      if (
        button.hasAttribute('disabled') ||
        button.getAttribute('onclick')?.trim() ||
        hasNativeAction ||
        hasGlossaryAction ||
        hasExerciseAction
      )
        continue;
      violations.push({
        slug: entry.slug,
        check: 'inert-button',
        detail: `${location} | ${button.textContent.replace(/\s+/g, ' ').trim()}`,
      });
    }
  }
  return violations;
}

// The biography owner signed off on these seven initial lives (C-12588).
// Use the original count / displayed minutes so rounding cannot loosen their ceilings.
const LEGACY_PARAGRAPHS_PER_MINUTE: Readonly<Record<string, number>> = {
  'danylo-romanovych': 88 / 18,
  'hryhorii-skovoroda': 139 / 15,
  'vasyl-stus': 118 / 17,
  'viktoriia-amelina': 116 / 15,
  'ivan-franko': 152 / 18,
  'olena-stepaniv': 197 / 26,
  'ivan-sirko': 92 / 20,
};

function detectChoppyNarrative(entry: LoadedBiography): Violation[] {
  const check = 'paragraph-rhythm';
  // StoryReader.astro displays story.duration directly beside the reading link.
  const minutes = Number(entry.story.duration.match(/(\d+)\s+хв(?:илин[аи]?)?(?!\p{L})/u)?.[1]);
  if (!Number.isSafeInteger(minutes) || minutes < 1) {
    return [{ slug: entry.slug, check, detail: `invalid reading time: ${entry.story.duration}` }];
  }
  const paragraphs = entry.story.chapters.reduce(
    (count, chapter) => count + chapter.paragraphs.length,
    0,
  );
  const ceiling = LEGACY_PARAGRAPHS_PER_MINUTE[entry.slug] ?? PARAGRAPHS_PER_MINUTE;
  const rate = paragraphs / minutes;
  return rate > ceiling
    ? [
        {
          slug: entry.slug,
          check,
          detail: `${paragraphs} / ${minutes} = ${rate.toFixed(2)} p/min (limit ${ceiling.toFixed(2)})`,
        },
      ]
    : [];
}

// --- Check: every picture links to its Commons file page and to the free licence it names ---
const FREE_LICENCE_PATH_RE =
  /^\/(?:licenses\/by(?:-sa)?\/(?:[123]\.0|2\.5|4\.0)(?:\/[a-z]{2})?|publicdomain\/(?:mark|zero)\/1\.0)\/$/;

// The one picture from another place: a page of 1591, printed in an article of the Ostroh Academy.
const PICTURE_OUTSIDE_COMMONS: Readonly<Record<string, string>> = {
  'kryshtof-kosynskyi/lyst-1591':
    'https://heritage.oa.edu.ua/assets/files/teslenko_u_peredden.pdf#page=7',
};

function creditAddressKind(href: string): 'file' | 'licence' | 'other' {
  const url = URL.parse(href);
  if (url?.origin === 'https://commons.wikimedia.org') {
    const isFile =
      /^\/wiki\/File:./.test(url.pathname) ||
      (url.pathname === '/' && /^\?curid=\d+$/.test(url.search));
    if (isFile) return 'file';
  }
  if (url?.origin === 'https://creativecommons.org' && FREE_LICENCE_PATH_RE.test(url.pathname)) {
    return 'licence';
  }
  return 'other';
}

/** The words that a credit must use for a licence address, e.g. /licenses/by-sa/2.0/fr/ → CC BY-SA 2.0 FR. */
function licenceLabel(href: string): string {
  const [, , name, version, country] = new URL(href).pathname.split('/');
  if (name === 'mark') return 'суспільне надбання';
  if (name === 'zero') return 'CC0';
  return ['CC', name, version, country].filter(Boolean).join(' ').toUpperCase();
}

function detectPictureCreditAddresses(entry: LoadedBiography): Violation[] {
  const check = 'picture-credit-address';
  const { slug, story } = entry;
  const template = htmlParseWindow.document.createElement('template');
  return [story.opening, ...story.pictures].flatMap(({ file, credit }) => {
    template.innerHTML = credit;
    const links = [...template.content.querySelectorAll('a')];
    const hrefs = links.map((link) => link.getAttribute('href') ?? '');
    const outside = PICTURE_OUTSIDE_COMMONS[`${slug}/${file}`];
    const kinds = hrefs.map((href) => (href === outside ? 'file' : creditAddressKind(href)));
    const problems = hrefs.filter((_, i) => kinds[i] === 'other').map((href) => `wrong: ${href}`);
    if (!kinds.includes('file')) problems.push('no Commons file page');
    for (const [i, link] of links.entries()) {
      const label = link.textContent.replaceAll('\u00a0', ' ');
      if (kinds[i] === 'licence' && label !== licenceLabel(hrefs[i])) {
        problems.push(`${label} leads to ${hrefs[i]}`);
      }
    }
    // The first seven lives name some licences in words, without a link.
    if (!kinds.includes('licence') && !(slug in LEGACY_PARAGRAPHS_PER_MINUTE)) {
      problems.push('no free licence');
    }
    return problems.map((problem) => ({ slug, check, detail: `${file} | ${problem}` }));
  });
}

// --- Check: IDs of our stores and notes of our own production in the list of sources ---
// Record and file names, a source letter with a zero-padded record number, a dictionary record.
const STORE_ID_RE =
  /[0-9a-f]{8}_c\d+|\d+-klas-[\w-]+|ukrlib-[\w-]+|[\w.-]+\.(?:pdf|djvu|txt|json|md)(?!\w)|(?<![\p{L}\d])[А-ЯІЇЄҐ]{1,2} 0\d{3}(?!\d)|(?<!\p{L})запис \d{6,}/gu;
// Only sentences about our own checking and editing. «Лист скорочено» tells the reader about a
// quotation, and «столицю перенесено до Києва» tells history: both stay.
const PRODUCTION_NOTE_RE =
  /(?<!\p{L})(?:(?:звірено|перевірено) (?:за|з|із)|відкрито (?:звичайну|титульну) сторінку|в оповіді скорочено|в оповідь не перенесено|(?:епізод|розповідь|припущення)(?: \p{L}+){0,4} перенесено до)(?!\p{L})/giu;

/** The text of a fragment with the content of <code>, where record IDs like to stand. */
function fragmentText(html: string): string {
  return decodeHtmlEntities(html.replace(/<[^>]+>/g, ' '))
    .replace(/\s+/g, ' ')
    .trim();
}

/** Only our own words: a quotation keeps the wording and the dash of its source. */
function withoutQuotations(text: string): string {
  const shorter = text.replace(/«[^«»]*»|„[^„“”]*[“”]|“[^“”]*”/g, '…');
  return shorter === text ? text : withoutQuotations(shorter);
}

function detectStoreIdsAndProductionNotes(entry: LoadedBiography): Violation[] {
  const { slug, story } = entry;
  const check = 'store-id-or-production-note';
  const violations: Violation[] = [];
  for (const { location, html } of sourceSections(story)) {
    const text = fragmentText(html).replace(/https?:\/\/\S+/g, ' ');
    const found = [...(text.match(STORE_ID_RE) ?? [])];
    // The introduction may say how the facts were checked.
    if (location !== 'sourceIntro') {
      found.push(...(withoutQuotations(text).match(PRODUCTION_NOTE_RE) ?? []));
    }
    for (const match of found) violations.push({ slug, check, detail: `${location} | ${match}` });
  }
  return dedupeViolations(violations);
}

// --- Check: the same note twice in neighbouring places ---
function detectRepeatedNeighbouringNotes(entry: LoadedBiography): Violation[] {
  const { slug, story } = entry;
  const check = 'repeated-neighbouring-note';
  const withoutParagraphNumber = (note: string) =>
    note.replace(/^(?:Абзац\p{L}* )?\d+\p{L}?(?:[–-]\d+\p{L}?)?\. ?/u, '');
  const lists = [
    story.chapters.flatMap(({ paragraphs }) =>
      paragraphs.map((p) => ({
        place: `p.${p.n}`,
        note: withoutParagraphNumber(fragmentText(p.evidence ?? '')),
      })),
    ),
    ...story.sources.map(({ id, body }) =>
      [...parseFragment(body.join('\n')).content.querySelectorAll('p,li,tr')]
        .filter((node) => !node.closest('blockquote') && !node.querySelector('p,li,tr'))
        .map((node, index) => {
          const note = fragmentText(node.innerHTML);
          return {
            place: `sources.${id}.${index + 1}`,
            // Only ev1 numbers its notes by paragraph. Elsewhere the number is a year and counts.
            note: id === 'ev1' ? withoutParagraphNumber(note) : note,
          };
        }),
    ),
  ];
  return lists.flatMap((notes) =>
    notes.flatMap(({ place, note }, index) => {
      const before = notes[index - 1];
      if (!note || note !== before?.note || /^Там само(?!\p{L})/u.test(note)) return [];
      return [{ slug, check, detail: `${place} repeats ${before.place}` }];
    }),
  );
}

// --- Check: a glossary block that stands twice ---
function detectSecondGlossary(entry: LoadedBiography): Violation[] {
  const { slug, story } = entry;
  const check = 'second-glossary';
  const plain = (html: string) => fragmentText(html).replaceAll('\u0301', '').toLowerCase();
  const meanings = story.glossary.map(({ meaning }) => plain(meaning));
  const cards = story.glossary.map(({ word, meaning }) => plain(`${word} — ${meaning}`));
  const places = cards.flatMap((card, index) =>
    cards.indexOf(card) < index ? [`glossary | ${story.glossary[index].word}`] : [],
  );
  // A note may explain a few words again. Half of the meanings in one section are a copy.
  for (const { location, html } of collectHtmlSections(story)) {
    const text = plain(html);
    const copied = meanings.filter((meaning) => text.includes(meaning)).length;
    if (copied >= Math.max(2, meanings.length / 2)) places.push(location);
  }
  return places.map((detail) => ({ slug, check, detail }));
}

// --- Check: a short dash (–) between spaces where the long one (—) belongs ---
const NUMBER = '(?:\\d|(?<!\\p{L})[IVXLC]+(?!\\p{L}))';
const RANGE_START_RE = new RegExp(`${NUMBER}\\S*(?: \\S+)?$`, 'u');
const RANGE_END_RE = new RegExp(`^(?:\\S+ )?\\S*${NUMBER}`, 'u');

function detectShortDashes(entry: LoadedBiography): Violation[] {
  const { slug, story } = entry;
  const check = 'short-dash';
  const passages = [
    { location: 'sentence', text: joinPassages(story.sentence) },
    ...story.chapters.flatMap((chapter) =>
      chapter.paragraphs.map((p) => ({ location: `p.${p.n}`, text: joinPassages(p.text) })),
    ),
  ];
  // A passage with a dictionary word is stored in parts, which only make sense joined.
  const strings = storyStrings(story).filter(
    ({ location }) => !/^sentence\.|^chapters\.\d+\.paragraphs\.\d+\.text\./.test(location),
  );
  const violations: Violation[] = [];
  for (const { location, text } of [...passages, ...strings]) {
    if (!text.includes('–')) continue;
    const { content } = parseFragment(text);
    content.querySelectorAll('q,blockquote,cite,code').forEach((node) => node.replaceWith('…'));
    content
      .querySelectorAll('p,li,td,th,h3,h4,div,br,figcaption,text')
      .forEach((node) => node.after(' '));
    const own = withoutQuotations(content.textContent.replace(/\s+/g, ' '));
    for (const { index } of own.matchAll(/(?<= )–(?= )/g)) {
      const before = own.slice(0, index).trimEnd();
      const after = own.slice(index + 1).trimStart();
      // «XI – початок XII століття» and «27 травня – 5 червня» are ranges.
      if (RANGE_START_RE.test(before) && RANGE_END_RE.test(after)) continue;
      const [left, right] = [before.split(' ').at(-1)!, after.split(' ')[0]];
      // A foreign title keeps its own dash.
      if (/\p{Script=Latin}/u.test(left + right)) continue;
      violations.push({ slug, check, detail: `${location} | ${left} – ${right}` });
    }
  }
  return dedupeViolations(violations);
}

function runCheckAcrossEntries(
  check: CheckId,
  entries: LoadedBiography[],
  baseline: Baseline,
  allEntries = entries,
): { violations: Violation[]; unusedExemptions: string[]; invalidReasons: string[] } {
  const used = new Set<string>();
  const invalidReasons: string[] = [];
  const slugs = new Set(entries.map((e) => e.slug));
  let violations: Violation[] = [];

  switch (check) {
    case 'missing-exercises':
      violations = entries.flatMap(detectMissingExercises);
      break;
    case 'unstressed-glossary-word': {
      const seen = new Set<string>();
      for (const item of baseline.stressExemptions) {
        const key = `${item.slug}\0${item.word}`;
        if (!item.reason.trim())
          invalidReasons.push(`empty stressExemption reason: ${item.slug} / ${item.word}`);
        if (seen.has(key))
          invalidReasons.push(`duplicate stressExemption: ${item.slug} / ${item.word}`);
        seen.add(key);
      }
      violations = entries.flatMap((entry) =>
        detectUnstressedGlossaryWords(entry, baseline.stressExemptions, used),
      );
      const unusedExemptions = baseline.stressExemptions
        .filter((item) => !slugs.has(item.slug) || !used.has(`${item.slug}\0${item.word}`))
        .map((item) => `${item.slug} | ${item.word}`);
      return { violations: sortViolations(violations), unusedExemptions, invalidReasons };
    }
    case 'verification-dump':
      violations = entries.flatMap(detectVerificationDumps);
      break;
    case 'bare-note-code-markdown':
      violations = entries.flatMap(detectBareNoteCodesInMarkdown);
      break;
    case 'straight-typography':
      violations = entries.flatMap(detectStraightTypography);
      break;
    case 'unknown-not-list':
      violations = entries.flatMap(detectUnknownNotList);
      break;
    case 'wikipedia-without-reason': {
      const seen = new Set<string>();
      for (const item of baseline.wikipediaReasons) {
        const key = `${item.slug}\0${item.url}`;
        if (!item.reason.trim())
          invalidReasons.push(`empty wikipediaReason: ${item.slug} / ${item.url}`);
        if (seen.has(key))
          invalidReasons.push(`duplicate wikipediaReason: ${item.slug} / ${item.url}`);
        seen.add(key);
      }
      const citations = entries.flatMap(collectWikipediaCitations);
      const urls = new Set(citations.map(({ url }) => url));
      if (urls.size > baseline.wikipediaReasons.length) {
        invalidReasons.push(
          `Wikipedia citation count ${urls.size} exceeds the ${baseline.wikipediaReasons.length} recorded reasons`,
        );
      }
      const recorded = new Set(
        baseline.wikipediaReasons
          .filter(({ reason }) => reason.trim())
          .map(({ slug, url }) => `${slug}\0${url}`),
      );
      for (const { slug, location, url } of citations) {
        const key = `${slug}\0${url}`;
        if (recorded.has(key)) {
          used.add(key);
        } else {
          violations.push({ slug, check, detail: `${location} | ${url}` });
        }
      }
      const unusedExemptions = baseline.wikipediaReasons
        .filter((item) => !slugs.has(item.slug) || !used.has(`${item.slug}\0${item.url}`))
        .map((item) => `${item.slug} | ${item.url}`);
      return { violations: sortViolations(violations), unusedExemptions, invalidReasons };
    }
    case 'empty-family-note':
      violations = entries.flatMap(detectEmptyFamilyNotes);
      break;
    case 'stale-transition-note':
      violations = entries.flatMap((entry) => detectStaleTransitionNotes(entry, allEntries));
      break;
    case 'duplicate-section-heading':
      violations = entries.flatMap(detectDuplicateSectionHeadings);
      break;
    case 'all-stops-approximate': {
      const seen = new Set<string>();
      for (const item of baseline.approxStopsReasons) {
        if (!item.reason.trim()) invalidReasons.push(`empty approxStopsReason: ${item.slug}`);
        if (seen.has(item.slug)) invalidReasons.push(`duplicate approxStopsReason: ${item.slug}`);
        seen.add(item.slug);
      }
      violations = entries.flatMap((entry) =>
        detectAllStopsApproximate(entry, baseline.approxStopsReasons, used),
      );
      const unusedExemptions = baseline.approxStopsReasons
        .filter((item) => !slugs.has(item.slug) || !used.has(item.slug))
        .map((item) => item.slug);
      return { violations: sortViolations(violations), unusedExemptions, invalidReasons };
    }
    case 'html-only-label-markdown':
      violations = entries.flatMap(detectHtmlOnlyLabelsInMarkdown);
      break;
    case 'reveal-button-missing-markdown':
      violations = entries.flatMap(detectRevealButtonsMissingInMarkdown);
      break;
    case 'mixed-script-or-invisible-character':
      violations = entries.flatMap(detectMixedScriptsAndInvisibleCharacters);
      break;
    case 'missing-section-cross-reference':
      violations = entries.flatMap(detectMissingSectionCrossReferences);
      break;
    case 'in-page-navigation-markdown':
      violations = entries.flatMap(detectInPageNavigationLeaks);
      break;
    case 'inert-button':
      violations = entries.flatMap(detectInertButtons);
      break;
    case 'paragraph-rhythm':
      violations = entries.flatMap(detectChoppyNarrative);
      break;
    case 'picture-credit-address':
      violations = entries.flatMap(detectPictureCreditAddresses);
      break;
    case 'store-id-or-production-note':
      violations = entries.flatMap(detectStoreIdsAndProductionNotes);
      break;
    case 'repeated-neighbouring-note':
      violations = entries.flatMap(detectRepeatedNeighbouringNotes);
      break;
    case 'second-glossary':
      violations = entries.flatMap(detectSecondGlossary);
      break;
    case 'short-dash':
      violations = entries.flatMap(detectShortDashes);
      break;
  }

  return { violations: sortViolations(violations), unusedExemptions: [], invalidReasons };
}

function compareRatchet(
  check: CheckId,
  entries: LoadedBiography[],
  baseline: Baseline,
  allEntries = entries,
): {
  unexpected: Violation[];
  stale: Violation[];
  unusedExemptions: string[];
  invalidReasons: string[];
} {
  const {
    violations: actual,
    unusedExemptions,
    invalidReasons,
  } = runCheckAcrossEntries(check, entries, baseline, allEntries);
  const expected = sortViolations(baseline.violations.filter((v) => v.check === check));

  const keyOf = (v: Violation) => `${v.slug}\0${v.check}\0${v.detail}`;
  const expectedKeys = new Set(expected.map(keyOf));
  const actualKeys = new Set(actual.map(keyOf));

  return {
    unexpected: actual.filter((v) => !expectedKeys.has(keyOf(v))),
    stale: expected.filter((v) => !actualKeys.has(keyOf(v))),
    unusedExemptions,
    invalidReasons,
  };
}

function formatBaselineJson(baseline: Baseline): string {
  const formatArray = <T>(items: T[]): string => {
    if (items.length === 0) return '[]';
    return `[\n${items.map((item) => `    ${JSON.stringify(item)}`).join(',\n')}\n  ]`;
  };
  const sorted: Baseline = {
    violations: sortViolations(baseline.violations),
    stressExemptions: [...baseline.stressExemptions].sort(
      (a, b) => compareStrings(a.slug, b.slug) || compareStrings(a.word, b.word),
    ),
    wikipediaReasons: [...baseline.wikipediaReasons].sort(
      (a, b) => compareStrings(a.slug, b.slug) || compareStrings(a.url, b.url),
    ),
    approxStopsReasons: [...baseline.approxStopsReasons].sort((a, b) =>
      compareStrings(a.slug, b.slug),
    ),
  };
  return [
    '{',
    `  "violations": ${formatArray(sorted.violations)},`,
    `  "stressExemptions": ${formatArray(sorted.stressExemptions)},`,
    `  "wikipediaReasons": ${formatArray(sorted.wikipediaReasons)},`,
    `  "approxStopsReasons": ${formatArray(sorted.approxStopsReasons)}`,
    '}',
    '',
  ].join('\n');
}

const ALL_CHECKS: CheckId[] = [
  'missing-exercises',
  'unstressed-glossary-word',
  'verification-dump',
  'bare-note-code-markdown',
  'straight-typography',
  'unknown-not-list',
  'wikipedia-without-reason',
  'empty-family-note',
  'stale-transition-note',
  'duplicate-section-heading',
  'all-stops-approximate',
  'html-only-label-markdown',
  'reveal-button-missing-markdown',
  'mixed-script-or-invisible-character',
  'missing-section-cross-reference',
  'in-page-navigation-markdown',
  'inert-button',
  'paragraph-rhythm',
  'picture-credit-address',
  'store-id-or-production-note',
  'repeated-neighbouring-note',
  'second-glossary',
  'short-dash',
];

function loadBaseline(): Baseline {
  const parsed = JSON.parse(readFileSync(BASELINE_PATH, 'utf8')) as Partial<Baseline>;
  return {
    violations: parsed.violations ?? [],
    stressExemptions: parsed.stressExemptions ?? [],
    wikipediaReasons: parsed.wikipediaReasons ?? [],
    approxStopsReasons: parsed.approxStopsReasons ?? [],
  };
}

function violationKey(v: Violation): string {
  return `${v.slug}\0${v.check}\0${v.detail}`;
}

function findAddedBaselineViolations(
  baseViolations: Violation[],
  proposed: Violation[],
): Violation[] {
  const baseKeys = new Set(baseViolations.map(violationKey));
  return proposed.filter((v) => !baseKeys.has(violationKey(v)));
}

function findAddedKnownCases(baseSource: string, cases: Violation[]): Violation[] {
  return cases.filter(
    ({ slug, check, detail }) =>
      !baseSource.includes(`{ slug: '${slug}', check: '${check}', detail: '${detail}' }`),
  );
}

function shrinkBaseline(existing: Baseline, actual: Violation[], allowBootstrap = false): Baseline {
  const added = findAddedBaselineViolations(existing.violations, actual);
  if (added.length > 0 && !(allowBootstrap && existing.violations.length === 0)) {
    throw new Error(
      `Baseline may only shrink; refusing to add ${added.length} new violation(s): ` +
        added
          .slice(0, 5)
          .map((v) => `${v.slug}/${v.check}: ${v.detail}`)
          .join('; '),
    );
  }
  return {
    violations: sortViolations(actual),
    stressExemptions: existing.stressExemptions,
    wikipediaReasons: existing.wikipediaReasons,
    approxStopsReasons: existing.approxStopsReasons,
  };
}

interface BaseBaselineReader {
  hasBaseRef: () => boolean;
  pathExistsInBase: () => boolean;
  readBaseFixture: () => string;
}

function loadBaseBaselineWithReader(reader: BaseBaselineReader): Baseline | null {
  if (!reader.hasBaseRef()) return null;
  if (!reader.pathExistsInBase()) return null;
  // Once the fixture exists on the base ref, read/parse errors must fail loudly rather than
  // silently disabling the shrink-only check.
  const raw = reader.readBaseFixture();
  const parsed = JSON.parse(raw) as Partial<Baseline>;
  return {
    violations: parsed.violations ?? [],
    stressExemptions: parsed.stressExemptions ?? [],
    wikipediaReasons: parsed.wikipediaReasons ?? [],
    approxStopsReasons: parsed.approxStopsReasons ?? [],
  };
}

function loadBaseMainBaseline(): Baseline | null {
  const baseRef = 'origin/main';
  const relPath = 'site/tests/unit/fixtures/bio-series-baseline.json';
  return loadBaseBaselineWithReader({
    hasBaseRef: () => {
      try {
        execFileSync('git', ['rev-parse', '--verify', '--quiet', baseRef], {
          encoding: 'utf8',
          stdio: ['ignore', 'pipe', 'ignore'],
          timeout: 15000,
        });
        return true;
      } catch {
        if (process.env.CI === 'true') {
          throw new Error(
            `Base ref ${baseRef} is unavailable in CI; cannot verify shrink-only baseline`,
          );
        }
        return false;
      }
    },
    pathExistsInBase: () => {
      const out = execFileSync('git', ['ls-tree', '--full-tree', baseRef, '--', relPath], {
        encoding: 'utf8',
        stdio: ['ignore', 'pipe', 'pipe'],
        timeout: 15000,
      });
      return out.trim().length > 0;
    },
    readBaseFixture: () =>
      execFileSync('git', ['show', `${baseRef}:${relPath}`], {
        encoding: 'utf8',
        stdio: ['ignore', 'pipe', 'pipe'],
        timeout: 30000,
      }),
  });
}

// Mistakes that stood on published pages when their check began. Repair the page and delete the
// line; a new line is refused.
// prettier-ignore
const KNOWN_CASES: Violation[] = [
  { slug: 'danylo-romanovych', check: 'store-id-or-production-note', detail: 'sources.ev8 | звірено з' },
  { slug: 'ivan-franko', check: 'store-id-or-production-note', detail: 'sources.ev1 | звірено за' },
  { slug: 'ivan-franko', check: 'store-id-or-production-note', detail: 'sources.ev1 | розповідь перенесено до' },
  { slug: 'ivan-franko', check: 'store-id-or-production-note', detail: 'sources.ev1 | Припущення про ревматоїдний поліартрит перенесено до' },
  { slug: 'anna-yaroslavna', check: 'repeated-neighbouring-note', detail: 'p.3 repeats p.2' },
  { slug: 'ivan-bohun', check: 'repeated-neighbouring-note', detail: 'p.8 repeats p.7' },
  { slug: 'ivan-bohun', check: 'repeated-neighbouring-note', detail: 'p.78 repeats p.77' },
  { slug: 'ivan-bohun', check: 'repeated-neighbouring-note', detail: 'p.97 repeats p.96' },
  { slug: 'ivan-sirko', check: 'repeated-neighbouring-note', detail: 'p.7 repeats p.6' },
  { slug: 'ivan-sirko', check: 'repeated-neighbouring-note', detail: 'p.50 repeats p.49' },
  { slug: 'ivan-sirko', check: 'repeated-neighbouring-note', detail: 'p.53 repeats p.52' },
  { slug: 'ivan-sirko', check: 'repeated-neighbouring-note', detail: 'p.54 repeats p.53' },
  { slug: 'ivan-sirko', check: 'repeated-neighbouring-note', detail: 'p.55 repeats p.54' },
  { slug: 'ivan-sirko', check: 'repeated-neighbouring-note', detail: 'p.56 repeats p.55' },
  { slug: 'ivan-sirko', check: 'repeated-neighbouring-note', detail: 'p.57 repeats p.56' },
  { slug: 'ivan-sirko', check: 'repeated-neighbouring-note', detail: 'p.60 repeats p.59' },
  { slug: 'ivan-sirko', check: 'repeated-neighbouring-note', detail: 'p.61 repeats p.60' },
  { slug: 'ivan-sirko', check: 'repeated-neighbouring-note', detail: 'p.64 repeats p.63' },
  { slug: 'ivan-sirko', check: 'repeated-neighbouring-note', detail: 'p.65 repeats p.64' },
  { slug: 'ivan-sirko', check: 'repeated-neighbouring-note', detail: 'p.66 repeats p.65' },
  { slug: 'ivan-sirko', check: 'repeated-neighbouring-note', detail: 'p.85 repeats p.84' },
  { slug: 'kost-hordiyenko', check: 'repeated-neighbouring-note', detail: 'p.28 repeats p.27' },
  { slug: 'ostafii-dashkevych', check: 'repeated-neighbouring-note', detail: 'p.108 repeats p.107' },
];

const seriesEntries = loadSeriesEntries();

if (process.env.UPDATE_BIO_SERIES_BASELINE === '1') {
  if (process.env.CI === 'true') {
    throw new Error('UPDATE_BIO_SERIES_BASELINE=1 is forbidden in CI');
  }
  const existing = loadBaseline();
  const known = new Set(KNOWN_CASES.map(violationKey));
  const generated: Violation[] = [];
  for (const check of ALL_CHECKS) {
    const { violations } = runCheckAcrossEntries(check, seriesEntries, existing);
    generated.push(...violations.filter((violation) => !known.has(violationKey(violation))));
    await nextTurn(); // see the afterEach above
  }
  const updated = shrinkBaseline(existing, generated, process.env.ALLOW_BASELINE_BOOTSTRAP === '1');
  writeFileSync(BASELINE_PATH, formatBaselineJson(updated), 'utf8');
}

const checkedInBaseline = loadBaseline();

function assertRatchetClean(
  check: CheckId,
  entries: LoadedBiography[],
  baseline: Baseline,
  allEntries = entries,
) {
  const result = compareRatchet(check, entries, baseline, allEntries);
  expect(
    result,
    `Ratchet mismatch for ${check}: unexpected=${result.unexpected.length}, stale=${result.stale.length}, unusedExemptions=${result.unusedExemptions.length}, invalidReasons=${result.invalidReasons.length}`,
  ).toEqual({
    unexpected: [],
    stale: [],
    unusedExemptions: [],
    invalidReasons: [],
  });
}

function makeCleanSyntheticEntry(overrides: Partial<Story> = {}): LoadedBiography {
  const story = storySchema.parse({
    title: 'Синтетичний життєпис',
    role: 'Письменник',
    period: '1800–1860',
    era: 'pine',
    duration: '5 хвилин',
    opening: {
      file: 'portrait',
      width: 600,
      height: 800,
      alt: 'Портрет у світлому залі',
      caption: 'Портрет, 1850',
      credit:
        '<a href="https://commons.wikimedia.org/wiki/File:Portrait.jpg">Портрет</a> · ' +
        '<a href="https://creativecommons.org/publicdomain/mark/1.0/">суспільне надбання</a>',
    },
    chapters: [
      {
        number: 'I',
        title: 'Початок',
        paragraphs: [
          {
            n: 1,
            text: ['У місті працювала ', { word: 0, label: 'кузня' }, ', де майстер вів облік.'],
            evidence: 'Архівний опис 1840 року, с. 12.',
          },
        ],
      },
    ],
    maps: ['<svg viewBox="0 0 100 100"><text x="10" y="10">Київ</text></svg>'],
    stops: [{ paragraph: 1, pin: 0, town: 'Київ', date: '1840', map: 0, approx: false }],
    glossary: [
      {
        word: 'ку́зня',
        meaning: 'Майстерня коваля.',
        source: '«Словники України» (УМІФ)',
      },
      {
        word: 'ціп',
        meaning: 'Знаряддя для молотьби.',
        source: '«Словники України» (УМІФ)',
      },
    ],
    years: [{ paragraph: 1, date: '1840', event: 'Початок праці', link: 'абз. 1' }],
    family: {
      before: [{ name: 'Іван', note: 'Батько, сільський майстер.' }],
      beside: [{ name: 'Марія', note: 'Дружина, вела родинний архів.' }],
      after: [],
    },
    witness: ['<p>Листи й спогади сучасників зберігаються в архіві.</p>'],
    unknown: '<ul><li>Точний день переїзду не зафіксовано в жодному листі.</li></ul>',
    sourceIntro: '<p>Усі факти звірено за архівними виданнями.</p>',
    sources: [
      {
        id: 'ev1',
        title: 'Абзаци оповіді',
        body: [],
      },
      {
        id: 'credit',
        title: 'Світлини',
        body: ['<p>Портрет із відкритої колекції музею.</p>'],
      },
    ],
    pictures: [],
    visit: ['<p>У музеї міста зберігається рукописний зошит.</p>'],
    sentence: ['Слово тримає пам’ять.'],
    attribution: 'З листа 1852 року',
    exercises: ['<p>Які два факти в тексті спираються на різні свідчення?</p>'],
    ...overrides,
  });
  validateReferences(story);
  return {
    slug: 'synthetic-life',
    person: 999,
    story,
    markdown: renderBiographyMarkdown(story, 'synthetic-life'),
  };
}

// One case per life and check, so that no time limit depends on how many lives there are.
describe.each(seriesEntries)('biography series apparatus checks of /bio/$slug/', (entry) => {
  const own = <T extends { slug: string }>(items: T[]) =>
    items.filter(({ slug }) => slug === entry.slug);
  const baseline: Baseline = {
    violations: own([...checkedInBaseline.violations, ...KNOWN_CASES]),
    stressExemptions: own(checkedInBaseline.stressExemptions),
    wikipediaReasons: own(checkedInBaseline.wikipediaReasons),
    approxStopsReasons: own(checkedInBaseline.approxStopsReasons),
  };
  const assertLifeClean = (check: CheckId) =>
    assertRatchetClean(check, [entry], baseline, seriesEntries);

  it('catches missing or empty «Після розповіді» (exercises) (defect class: bio_series_missing_exercises)', () => {
    assertLifeClean('missing-exercises');
  });

  it('catches polysyllabic glossary headwords without U+0301 stress (defect class: bio_series_unstressed_glossary_headword)', () => {
    assertLifeClean('unstressed-glossary-word');
  });

  it('catches morphology-check tables and dictionary-excerpt verification dumps (defect class: bio_series_verification_dump)', () => {
    assertLifeClean('verification-dump');
  });

  it('catches bare note codes outside brackets in the Markdown edition (defect class: bio_series_bare_note_code_markdown)', () => {
    assertLifeClean('bare-note-code-markdown');
  });

  it('catches straight Cyrillic apostrophes and straight Ukrainian double quotes outside URLs and code (defect class: bio_series_straight_typography)', () => {
    assertLifeClean('straight-typography');
  });

  it('catches «Що залишилося невідомим» rendered as plain paragraphs instead of a list (defect class: bio_series_unknown_not_list)', () => {
    assertLifeClean('unknown-not-list');
  });

  it('requires a recorded reason for every Wikipedia citation (defect class: bio_series_wikipedia_without_reason)', () => {
    assertLifeClean('wikipedia-without-reason');
  });

  it('catches family nodes with an empty note (defect class: bio_series_empty_family_note)', () => {
    assertLifeClean('empty-family-note');
  });

  it('catches transition notes naming a different life than the page «Далі» link (defect class: bio_series_stale_transition_note)', () => {
    assertLifeClean('stale-transition-note');
  });

  it('catches duplicate section headings within one page (defect class: bio_series_duplicate_section_heading)', () => {
    assertLifeClean('duplicate-section-heading');
  });

  it('catches biographies where every map stop is flagged approximate (>3 stops) without a recorded reason (defect class: bio_series_all_stops_approximate)', () => {
    assertLifeClean('all-stops-approximate');
  });

  it('catches HTML-only control, fold, or button labels left in the Markdown edition (defect class: bio_series_html_only_label_markdown)', () => {
    assertLifeClean('html-only-label-markdown');
  });

  it('catches data-reveal button prompts missing before their controlled panels in Markdown (defect class: bio_series_reveal_button_missing_markdown)', () => {
    assertLifeClean('reveal-button-missing-markdown');
  });

  it('catches mixed Latin/Cyrillic tokens and invisible format characters (defect class: bio_series_mixed_script_or_invisible_character)', () => {
    assertLifeClean('mixed-script-or-invisible-character');
  });

  it('catches cross-references to missing sections or items within the wrong section (defect class: bio_series_missing_section_cross_reference)', () => {
    assertLifeClean('missing-section-cross-reference');
  });

  it('catches in-page navigation labels leaking into Markdown (defect class: bio_series_in_page_navigation_markdown)', () => {
    assertLifeClean('in-page-navigation-markdown');
  });

  it('catches buttons without working targets or bindings (defect class: bio_series_inert_button)', () => {
    assertLifeClean('inert-button');
  });

  it('caps story paragraphs per displayed reading minute (defect class: bio_series_paragraph_rhythm)', () => {
    assertLifeClean('paragraph-rhythm');
  });

  it('requires a Commons file page and a free licence behind every picture (defect class: bio_series_picture_credit_address)', () => {
    assertLifeClean('picture-credit-address');
  });

  it('catches store IDs and notes of our own production in the list of sources (defect class: bio_series_store_id_or_production_note)', () => {
    assertLifeClean('store-id-or-production-note');
  });

  it('catches the same note twice in neighbouring places (defect class: bio_series_repeated_neighbouring_note)', () => {
    assertLifeClean('repeated-neighbouring-note');
  });

  it('catches a glossary that stands twice (defect class: bio_series_second_glossary)', () => {
    assertLifeClean('second-glossary');
  });

  it('catches a short dash where a long one belongs, outside quotations (defect class: bio_series_short_dash)', () => {
    assertLifeClean('short-dash');
  });
});

it('records violations, exemptions and reasons only for lives of the series (defect class: bio_series_baseline_names_unknown_life)', () => {
  const slugs = seriesEntries.map(({ slug }) => slug);
  expect(slugs).not.toHaveLength(0);
  const recorded = [...Object.values(checkedInBaseline).flat(), ...KNOWN_CASES] as {
    slug: string;
  }[];
  expect(recorded.filter(({ slug }) => !slugs.includes(slug))).toEqual([]);
});

it('adds no Wikipedia citation to those recorded on main (defect class: bio_series_wikipedia_without_reason)', () => {
  const base = loadBaseMainBaseline();
  if (base) {
    const recordedOnBase = new Set(base.wikipediaReasons.map(({ slug, url }) => `${slug}\0${url}`));
    expect(
      checkedInBaseline.wikipediaReasons.filter(
        ({ slug, url }) => !recordedOnBase.has(`${slug}\0${url}`),
      ),
    ).toEqual([]);
  }
});

it('adds no known case to those recorded on main (defect class: bio_series_known_case_added)', () => {
  if (!loadBaseMainBaseline()) return;
  const file = 'origin/main:site/tests/unit/trail-post-bio-series.test.ts';
  const base = execFileSync('git', ['show', file], { encoding: 'utf8', timeout: 30000 });
  // The list itself reaches main with the change that brings it.
  if (!base.includes('const KNOWN_CASES')) return;
  expect(findAddedKnownCases(base, KNOWN_CASES)).toEqual([]);
});

const hiddenEntries = loadHiddenEntries();
it.each(hiddenEntries)(
  'holds the hidden life $slug outside the series to the same checks, with no exemption (defect class: bio_hidden_life_unchecked_before_publication)',
  (entry) => {
    const empty = {
      violations: [],
      stressExemptions: [],
      wikipediaReasons: [],
      approxStopsReasons: [],
    };
    for (const check of ALL_CHECKS) assertRatchetClean(check, [entry], empty);
  },
);

// The first eight lives have no draft in the repository and follow older rules for stops, years
// and picture sizes, so they keep tests of their own. The list is closed: a later life has a draft.
const FIRST_LIVES = new Set([...Object.keys(LEGACY_PARAGRAPHS_PER_MINUTE), 'kost-hordiyenko']);
const DRAFT_FOLDERS: Readonly<Record<string, string>> = { 'olha-kyivska': 'olha-team' };
// The plan calls four people by another name than their page does.
const NAMES_IN_PLAN: Readonly<Record<string, string>> = {
  'danylo-romanovych': 'Данило Галицький',
  nestor: 'Нестор',
  sviatoslav: 'Святослав',
  volodymyr: 'Володимир Великий',
};
// The cards of these lives translate the quotations; the sources below them keep the old spelling.
const TRANSLATED_CARDS = new Set(['kryshtof-kosynskyi', 'severyn-nalyvaiko']);
const everyLife = [...seriesEntries, ...hiddenEntries];

it('keeps every life of the series public (defect class: bio_listed_life_unpublished)', () => {
  const { order } = JSON.parse(readFileSync(SERIES_PATH, 'utf8')) as { order: number[] };
  expect(loadPublished().map(({ person }) => person)).toEqual(order);
});

// The lives whose own tests ended when this one began, with their approved number of exercises.
const APPROVED_EXERCISES: Readonly<Record<string, number>> = {
  'olha-kyivska': 3,
  sviatoslav: 4,
  volodymyr: 3,
  yaroslav: 4,
  'anna-yaroslavna': 3,
  monomakh: 4,
  nestor: 4,
  'roman-mstyslavych': 4,
  'mykhailo-chernihivskyi': 4,
  'lev-danylovych': 3,
  'yurii-lvovych': 4,
  'kostiantyn-ostrozkyi': 4,
  roksolana: 3,
};

it('keeps the approved lives and all their exercises (defect class: bio_life_or_exercise_lost)', () => {
  const kept = everyLife.flatMap(({ slug, story }) =>
    slug in APPROVED_EXERCISES
      ? [[slug, story.exercises?.join('').match(/<section\b/g)?.length] as const]
      : [],
  );
  expect(Object.fromEntries(kept)).toEqual(APPROVED_EXERCISES);
});

it('keeps every life under its own person in the plan (defect class: bio_wrong_person_number)', () => {
  for (const { slug, person, story } of everyLife) {
    const name = people.find(({ n }) => n === person)?.name;
    expect(name, slug).toBe(NAMES_IN_PLAN[slug] ?? story.title);
  }
});

const laterLives = everyLife.filter(({ slug }) => !FIRST_LIVES.has(slug));
describe.each(laterLives)('the life at /bio/$slug/', ({ slug, story, markdown }) => {
  const paragraphs = story.chapters.flatMap((chapter) => chapter.paragraphs);

  it('cannot drift from the checked draft or lose a source note (defect class: bio_page_differs_from_draft)', async () => {
    const file = join('../plans/bio-drafts', DRAFT_FOLDERS[slug] ?? slug, 'draft.md');
    // A draft ends a line of verse with a backslash and writes a source link as [name](address).
    const draft = readFileSync(file, 'utf8').replace(/\\$/gm, '');
    expect(draft.match(STRAY_MARK_RE)).toBeNull();
    const passages = draft.split(/\n{2,}/).flatMap((block) => {
      const found = block.match(/^([\s\S]+)\[\^(\d+)\]$/);
      return found ? [{ n: Number(found[2]), text: found[1] }] : [];
    });
    const notes = [...draft.matchAll(/^\[\^(\d+)\]: (.+)$/gm)].map(([, n, note]) => ({
      n: Number(n),
      note: note.replace(/\[([^\]]+)\]\(https?:[^)\s]+\)/g, '$1'),
    }));
    expect(paragraphs.map(({ n, text }) => ({ n, text: joinPassages(text) }))).toEqual(passages);
    expect(passages.map(({ n }) => n)).toEqual(passages.map((_, i) => i + 1));
    expect(notes.map(({ n }) => n)).toEqual(passages.map(({ n }) => n));

    const container = await AstroContainer.create();
    const window = new Window();
    try {
      const doc = window.document;
      doc.write(await container.renderToString(PersonPage, { props: { story } }));
      const shown = [...doc.querySelectorAll('article .par')].map((par) => ({
        text: par.querySelector('p')?.textContent,
        note: par.querySelector('.fn')?.getAttribute('href'),
      }));
      expect(shown).toEqual(
        passages.map(({ n, text }) => ({ text: text.replaceAll('\n', ''), note: '#e' + n })),
      );
      for (const { n, note } of notes) {
        expect(doc.querySelector('#e' + n + ' span')?.textContent).toBe(n + '. ' + note);
      }
      for (const { n, text } of passages) {
        if (!text.includes('\n')) expect(markdown).toContain(text + ' [' + n + ']');
      }
      // A note that points to another note must not lead nowhere.
      for (const link of doc.querySelectorAll('a[href^="#e"]')) {
        expect(doc.querySelector(link.getAttribute('href')!), link.outerHTML).not.toBeNull();
      }

      const prompts = [...doc.querySelectorAll('#practice section')];
      const questions = prompts.map((prompt) => prompt.querySelector('.coda')?.textContent ?? '');
      expect(prompts).not.toHaveLength(0);
      // The part of the draft with the exercises. Each has a heading, or a bold name in a list.
      const practice = draft.split(/\n(?=## )/).find((part) => part.includes(questions[0])) ?? '';
      const names = practice.match(/^### /gm) ?? practice.match(/^(?:-|\d+\.) \*\*/gm);
      expect(prompts).toHaveLength(names?.length ?? 0);
      for (const [i, prompt] of prompts.entries()) {
        const question = questions[i];
        expect(question).toMatch(/\?$/);
        expect(practice).toContain(question);
        expect(markdown).toContain(question);
        // Every quotation a reader compares is listed with its source.
        const sources = [...prompt.querySelectorAll('.src q')].map((q) => q.textContent);
        const cards = [...prompt.querySelectorAll('.say')].map((card) =>
          card.textContent.replace(/^«|»$/g, ''),
        );
        if (TRANSLATED_CARDS.has(slug)) expect(sources).toHaveLength(cards.length);
        else expect(sources).toEqual(expect.arrayContaining(cards));
      }
    } finally {
      await window.happyDOM.close();
    }
  });

  it('leads from stops, years and dictionary words to the right place (defect class: bio_wrong_story_target)', () => {
    const words = paragraphs.flatMap(({ text }) =>
      text.flatMap((part) => (typeof part === 'string' ? [] : [part.word])),
    );
    expect(new Set(words)).toEqual(new Set(story.glossary.map((_, i) => i)));
    const template = htmlParseWindow.document.createElement('template');
    for (const stop of story.stops) {
      if (stop.pin < 0) continue;
      template.innerHTML = story.maps[stop.map];
      const place = template.content.querySelector('[data-place="' + stop.pin + '"] text');
      expect(place?.textContent).toBe(stop.town);
    }
    for (const { paragraph, link } of story.years) {
      const chapter = story.chapters.find((c) => c.paragraphs.some((p) => p.n === paragraph));
      // A date that the story does not tell has no link.
      expect(link).toBe(paragraph === undefined ? undefined : chapter?.title + ' ↗');
    }
  });

  it('keeps both sizes of every picture and no other file (defect class: bio_picture_file_wrong)', async () => {
    const files = ['entry.json'];
    for (const picture of [story.opening, ...story.pictures]) {
      for (const scale of [1, 2]) {
        const file = picture.file + (scale === 2 ? '@2x' : '') + '.webp';
        files.push(file);
        expect(await sharp(join(ENTRIES_DIR, slug, file)).metadata(), file).toMatchObject({
          format: 'webp',
          width: scale * picture.width,
          height: scale * picture.height,
        });
      }
    }
    expect(readdirSync(join(ENTRIES_DIR, slug)).sort()).toEqual(files.sort());
  });
});

describe('synthetic defect detection, real-entry anchors, and ratchet mechanics', () => {
  const emptyBaseline: Baseline = {
    violations: [],
    stressExemptions: [],
    wikipediaReasons: [],
    approxStopsReasons: [],
  };

  it('passes all checks on a clean synthetic biography entry (defect class: bio_series_false_positive_on_clean_entry)', () => {
    const clean = makeCleanSyntheticEntry();
    for (const check of ALL_CHECKS) {
      expect(runCheckAcrossEntries(check, [clean], emptyBaseline).violations, check).toEqual([]);
    }
  });

  it('fails check 1 on a synthetic entry with missing or blank exercises (defect class: bio_series_missing_exercises_synthetic)', () => {
    const missing = makeCleanSyntheticEntry({ exercises: undefined });
    const blank = makeCleanSyntheticEntry({ exercises: ['<p>   </p>'] });
    expect(detectMissingExercises(missing)).toHaveLength(1);
    expect(detectMissingExercises(blank)).toHaveLength(1);
  });

  it('fails check 2 on unstressed polysyllabic headwords (including multi-word entries) and honors recorded stressExemptions (defect class: bio_series_unstressed_glossary_synthetic)', () => {
    const unstressed = makeCleanSyntheticEntry({
      glossary: [
        { word: 'кузня', meaning: 'Майстерня коваля.', source: 'УМІФ' },
        { word: 'кошови́й отаман', meaning: 'Очільник Січі.', source: 'УМІФ' },
        { word: 'На́кладом Ольги Франко', meaning: 'Видавнича помітка.', source: 'УМІФ' },
        { word: 'ціп', meaning: 'Знаряддя.', source: 'УМІФ' },
      ],
    });
    expect(
      runCheckAcrossEntries('unstressed-glossary-word', [unstressed], emptyBaseline).violations,
    ).toEqual([
      { slug: 'synthetic-life', check: 'unstressed-glossary-word', detail: 'кошови́й отаман' },
      { slug: 'synthetic-life', check: 'unstressed-glossary-word', detail: 'кузня' },
    ]);

    const withExemption: Baseline = {
      violations: [],
      stressExemptions: [
        { slug: 'synthetic-life', word: 'кошови́й отаман', reason: 'Synthetic multi-word test' },
        { slug: 'synthetic-life', word: 'кузня', reason: 'Unconfirmed in ULIF (synthetic test)' },
      ],
      wikipediaReasons: [],
      approxStopsReasons: [],
    };
    assertRatchetClean('unstressed-glossary-word', [unstressed], withExemption);

    const staleExemption = compareRatchet(
      'unstressed-glossary-word',
      [makeCleanSyntheticEntry()],
      withExemption,
    );
    expect(staleExemption.unusedExemptions).toEqual([
      'synthetic-life | кошови́й отаман',
      'synthetic-life | кузня',
    ]);
  });

  it('fails check 3 on synthetic morphology tables (including Cyrillic case names) and dictionary-excerpt dumps (defect class: bio_series_verification_dump_synthetic)', () => {
    const withCaseNameTable = makeCleanSyntheticEntry({
      sources: [
        { id: 'ev1', title: 'Абзаци оповіді', body: [] },
        {
          id: 'ev8',
          title: 'Мовні джерела',
          body: [
            '<table><thead><tr><th>Форма</th><th>Пояснення</th></tr></thead><tbody>' +
              '<tr><td>князь</td><td>Називний відмінок слова <em>князь</em></td></tr>' +
              '<tr><td>князя</td><td>Родовий відмінок слова <em>князь</em></td></tr>' +
              '</tbody></table>',
          ],
        },
        { id: 'credit', title: 'Світлини', body: ['<p>Музей.</p>'] },
      ],
    });
    expect(detectVerificationDumps(withCaseNameTable)).toEqual([
      {
        slug: 'synthetic-life',
        check: 'verification-dump',
        detail: 'sources.ev8 (Мовні джерела): morphology-check table',
      },
    ]);

    const withDictDump = makeCleanSyntheticEntry({
      sources: [
        { id: 'ev1', title: 'Абзаци оповіді', body: [] },
        {
          id: 'dc',
          title: 'Джерела словника',
          body: ['<p>кузня · Словник української мови у 20 томах · «Майстерня коваля»</p>'],
        },
        { id: 'credit', title: 'Світлини', body: ['<p>Музей.</p>'] },
      ],
    });
    expect(detectVerificationDumps(withDictDump)).toEqual([
      {
        slug: 'synthetic-life',
        check: 'verification-dump',
        detail: 'sources.dc (Джерела словника): dictionary-excerpt list',
      },
    ]);

    const withUntitledRows = makeCleanSyntheticEntry({
      sources: [
        { id: 'ev1', title: 'Абзаци оповіді', body: [] },
        {
          id: 'notes',
          title: 'Додаток',
          body: [
            '<p>півчий · Словник української мови у 20 томах · «Учасник хору»</p>',
            '<p>жупан · Великий тлумачний словник · «Верхній одяг»</p>',
            '<p>родовід · Словник української мови у 20 томах · «Історія роду»</p>',
          ],
        },
        { id: 'credit', title: 'Світлини', body: ['<p>Музей.</p>'] },
      ],
    });
    expect(detectVerificationDumps(withUntitledRows)).toHaveLength(1);
  });

  it('fails check 4 on bare note codes and missing numbered note markers while allowing bracketed markers in Markdown (defect class: bio_series_bare_note_code_synthetic)', () => {
    const entry = makeCleanSyntheticEntry({
      witness: [
        '<p>Текст свідчення. <a href="#ref1">Дж3</a></p>',
        '<p>Згадано лист.<sup><a href="#ref-note1">1</a></sup></p>',
      ],
      sentenceNote: ['<p><a href="#r1">Р1</a> · <a href="#r2">Р2</a></p>'],
      sources: [
        { id: 'ev1', title: 'Абзаци оповіді', body: [] },
        {
          id: 'ev2',
          title: 'Примітки',
          body: ['<p>У свідченні <a href="#ref3">Дж3</a> згадано лист.</p>'],
        },
        { id: 'credit', title: 'Світлини', body: ['<p>Музей.</p>'] },
      ],
    });
    const regressed: LoadedBiography = {
      ...entry,
      markdown: [
        '## Звідки ми це знаємо',
        'Текст свідчення. Дж3',
        'Згадано лист.1',
        '## Одне речення',
        'Р1 · Р2',
        '## Джерела',
        'У свідченні Дж3 згадано лист.',
      ].join('\n\n'),
    };
    const hits = detectBareNoteCodesInMarkdown(regressed);
    expect(hits.map((v) => v.detail)).toEqual([
      '#ref-note1 | expected 1 [прим. 1] marker(s), found 0',
      '## Звідки ми це знаємо | Дж3 | Текст свідчення. Дж3',
      '## Одне речення | Р1 · Р2',
      '## Джерела | Дж3 | У свідченні Дж3 згадано лист.',
    ]);
    expect(entry.markdown).toContain('Текст свідчення. [Дж3]');
    expect(entry.markdown).toContain('[прим. 1]');
    expect(entry.markdown).toContain('[Р1] · [Р2]');
    expect(entry.markdown).toContain('У свідченні [Дж3] згадано лист.');
    expect(detectBareNoteCodesInMarkdown(entry)).toEqual([]);

    const withBracketedCode = makeCleanSyntheticEntry({
      witness: ['<p>Текст свідчення [Л1].</p>'],
    });
    expect(detectBareNoteCodesInMarkdown(withBracketedCode)).toEqual([]);
  });

  it('distinguishes linked source codes from plain bibliography sigla, including sourceIntro', () => {
    const entry = makeCleanSyntheticEntry({
      opening: { ...makeCleanSyntheticEntry().story.opening, credit: 'Portrait Ф90 archive.' },
      sourceIntro: '<p>See <a href = "#ref">Ф90</a> here.</p>',
      sources: [
        ...makeCleanSyntheticEntry().story.sources,
        {
          id: 'ref',
          title: 'Books (Ф90)',
          body: [
            '<p>Book Ф90\u00a0edition.</p>',
            '<p>Compare Ф90 with <a href="#ref">Ф90</a> below.</p>',
          ],
        },
      ],
    });
    expect(detectBareNoteCodesInMarkdown(entry)).toEqual([]);
    const markdown = entry.markdown.replaceAll('[Ф90]', 'Ф90');
    expect(detectBareNoteCodesInMarkdown({ ...entry, markdown }).map((v) => v.detail)).toEqual([
      '## Джерела | Ф90 | See Ф90 here.',
      '## Джерела | Ф90 | Compare Ф90 with Ф90 below.',
    ]);
  });

  it('counts only Wikipedia anchor hrefs and bare URLs, ignoring data-href and non-links', () => {
    const wiki = 'https://en.wikipedia.org/wiki/';
    const entry = makeCleanSyntheticEntry({
      world: [
        `<a data-href="${wiki}Fake" href="/other">Other</a><span href="${wiki}Wrong">Text</span>
        <a href = "${wiki}Real">Real</a> ${wiki}Bare.`,
      ],
    });
    expect(collectWikipediaCitations(entry).map((c) => c.url)).toEqual([
      wiki + 'Real',
      wiki + 'Bare',
    ]);
  });

  it('keeps dots inside button labels and never joins controls across prose or paragraphs', () => {
    const entry = makeCleanSyntheticEntry({
      exercises: [
        '<p><button>Show</button></p><p><button>Hide</button></p>',
        '<button>Part A · Part B</button> <button>Close</button>',
        '<button>Left</button> or <button>Right</button>',
        '<button>One</button>',
        '<button>Two</button>',
      ],
    });
    const markdown = 'Show · Hide\nLeft · Right\nOne · Two\nPart A · Part B · Close';
    expect(detectHtmlOnlyLabelsInMarkdown({ ...entry, markdown }).map((v) => v.detail)).toEqual([
      '# | control | One · Two',
      '# | control | Part A · Part B · Close',
    ]);
  });

  it('recognizes nested empty folds and exact fragment links through quoted greater-than signs', () => {
    const entry = makeCleanSyntheticEntry({
      exercises: [
        '<details><summary>Outer</summary>',
        'Body<details title="a > b"><summary>Inner</summary></details></details>',
        '<a data-href="#fake">Fake</a><a title="a > b" href = "#real">Real</a>',
        '<sup><a data-href="#ref-note1">1</a></sup>',
      ],
    });
    expect.soft(detectBareNoteCodesInMarkdown(entry)).toEqual([]);
    const markdown = 'Outer\nInner\nFake\nReal';
    expect(detectHtmlOnlyLabelsInMarkdown({ ...entry, markdown }).map((v) => v.detail)).toEqual([
      '# | empty-fold | Inner',
      '# | dangling-anchor | Real',
    ]);
  });

  it('fails check 5 on straight Cyrillic apostrophes and straight Ukrainian quotes while ignoring URLs and code (defect class: bio_series_straight_typography_synthetic)', () => {
    const withTypos = makeCleanSyntheticEntry({
      witness: [
        '<p>Тут в\'язень сказав "слово", а в коді <code>"цитата" і сім\'я</code> та посилання <a href="https://uk.wikipedia.org/wiki/Слов\'янськ">Слов’янськ</a>.</p>',
      ],
    });
    expect(detectStraightTypography(withTypos).map((v) => v.detail)).toEqual([
      "witness | apostrophe | в'язень",
      'witness | quote | "слово"',
    ]);
  });

  it('fails check 6 when «Що залишилося невідомим» is rendered as plain paragraphs (defect class: bio_series_unknown_not_list_synthetic)', () => {
    const paragraphsOnly = makeCleanSyntheticEntry({
      unknown: '<p>Перший абзац без списку.</p><p>Другий абзац.</p>',
    });
    expect(detectUnknownNotList(paragraphsOnly)).toHaveLength(1);
  });

  it('fails check 7 on uk.wikipedia.org citations without a reason (including single-quoted links and world notes) and passes with a recorded reason (defect class: bio_series_wikipedia_without_reason_synthetic)', () => {
    const url = 'https://uk.wikipedia.org/wiki/Київ';
    const withWiki = makeCleanSyntheticEntry({
      world: [`<p>Подія у <a href='${url}'>Києві</a>.</p>`],
      sources: [
        { id: 'ev1', title: 'Абзаци оповіді', body: [] },
        {
          id: 'geo',
          title: 'Карта',
          body: [`<ul><li><a href="${url}">Київ</a> — координати</li></ul>`],
        },
        { id: 'credit', title: 'Світлини', body: ['<p>Музей.</p>'] },
      ],
    });
    expect(
      runCheckAcrossEntries('wikipedia-without-reason', [withWiki], emptyBaseline).violations,
    ).toEqual([
      {
        slug: 'synthetic-life',
        check: 'wikipedia-without-reason',
        detail: `sources.1.body.0 | ${url}`,
      },
      {
        slug: 'synthetic-life',
        check: 'wikipedia-without-reason',
        detail: `world.0 | ${url}`,
      },
    ]);

    const withReason: Baseline = {
      violations: [],
      stressExemptions: [],
      wikipediaReasons: [
        { slug: 'synthetic-life', url, reason: 'Map coordinates only (synthetic test)' },
      ],
      approxStopsReasons: [],
    };
    assertRatchetClean('wikipedia-without-reason', [withWiki], withReason);

    const staleReason = compareRatchet(
      'wikipedia-without-reason',
      [makeCleanSyntheticEntry()],
      withReason,
    );
    expect(staleReason.unusedExemptions).toEqual([`synthetic-life | ${url}`]);

    const additional = 'https://en.m.wikipedia.org/wiki/Kyiv';
    const secondLife = {
      ...makeCleanSyntheticEntry({
        sourceIntro: `<a href=${additional}>Kyiv</a> and https://wikipedia.org.example/wiki/Kyiv.`,
      }),
      slug: 'second-life',
    };
    expect(compareRatchet('wikipedia-without-reason', [withWiki, secondLife], withReason)).toEqual({
      unexpected: [
        {
          slug: 'second-life',
          check: 'wikipedia-without-reason',
          detail: `sourceIntro | ${additional}`,
        },
      ],
      stale: [],
      unusedExemptions: [],
      invalidReasons: ['Wikipedia citation count 2 exceeds the 1 recorded reasons'],
    });
    expect(
      compareRatchet('wikipedia-without-reason', [withWiki], emptyBaseline).invalidReasons,
    ).toEqual(['Wikipedia citation count 1 exceeds the 0 recorded reasons']);
  });

  it('flags mixed letters and invisible characters while allowing URLs, attributes and code examples (defect class: bio_series_mixed_script_or_invisible_character_synthetic)', () => {
    const protectedText = makeCleanSyntheticEntry({
      sourceIntro:
        '<p title="Киïв">Київ, Kyiv, <code>Киïв</code>, <a href="https://example.org/Киïв">Київ</a>.</p>',
    });
    expect(detectMixedScriptsAndInvisibleCharacters(protectedText)).toEqual([]);
    const broken = makeCleanSyntheticEntry({
      witness: ['<p>Ки<em>ï</em>в&ZeroWidthSpace;. Контроль\u200C\u200D\uFEFF\u2060.</p>'],
    });
    expect(
      new Set(
        detectMixedScriptsAndInvisibleCharacters(broken).map(
          ({ detail }) => detail.split(' | ')[1],
        ),
      ),
    ).toEqual(new Set(['Киïв', 'U+200B', 'U+200C', 'U+200D', 'U+FEFF', 'U+2060']));
  });

  it('flags an unexpanded source code and a lone Latin letter between Ukrainian words (defect class: bio_series_source_code_or_lone_latin_letter_synthetic)', () => {
    const broken = makeCleanSyntheticEntry({
      witness: ['<p>Запис <b>{PVL:12}</b> про місто, <em>i</em> про людей.</p>'],
    });
    expect(
      detectMixedScriptsAndInvisibleCharacters(broken)
        .filter(({ detail }) => detail.startsWith('witness'))
        .map(({ detail }) => detail.split(' | ')[1]),
    ).toEqual(['{PVL:12}', 'i']);
  });

  it('rejects a look-alike host, a wrong path, a licence that is not free or not the one named, and a missing link behind a picture (defect class: bio_series_picture_credit_address_synthetic)', () => {
    const file = 'https://commons.wikimedia.org/wiki/File:Portrait.jpg';
    const licence = 'https://creativecommons.org/licenses/by-sa/4.0/';
    const problems = (...hrefs: string[]) => {
      const entry = makeCleanSyntheticEntry();
      entry.story.opening.credit = hrefs
        .map((href) => `<a href="${href}">CC BY-SA 4.0</a>`)
        .join(' · ');
      return detectPictureCreditAddresses(entry).map(({ detail }) => detail);
    };
    expect(problems(file, licence)).toEqual([]);
    const other = 'https://creativecommons.org/licenses/by/4.0/';
    expect(problems(file, other)).toEqual([`portrait | CC BY-SA 4.0 leads to ${other}`]);
    for (const wrong of [
      'https://commons.wikimedia.org.example.net/wiki/File:Portrait.jpg',
      'https://example.net/?u=https://commons.wikimedia.org/wiki/File:Portrait.jpg',
      'http://commons.wikimedia.org/wiki/File:Portrait.jpg',
      'https://commons.wikimedia.org/wiki/Portrait.jpg',
    ]) {
      expect(problems(wrong, licence)).toEqual([
        `portrait | wrong: ${wrong}`,
        'portrait | no Commons file page',
      ]);
    }
    for (const wrong of [
      'https://creativecommons.org.example.net/licenses/by-sa/4.0/',
      'https://example.net/creativecommons.org/licenses/by-sa/4.0/',
      'https://creativecommons.org/licenses/by-nc/4.0/',
      'https://creativecommons.org/licenses/by-sa/4.0/evil',
    ]) {
      expect(problems(file, wrong)).toEqual([
        `portrait | wrong: ${wrong}`,
        'portrait | no free licence',
      ]);
    }
    expect(problems()).toEqual(['portrait | no Commons file page', 'portrait | no free licence']);
  });

  // The body of ev1 holds the notes to the paragraphs, the body of ev2 the notes to the years.
  const withSources = (ev1: string[], ev2: string[] = []) =>
    makeCleanSyntheticEntry({
      sources: [
        { id: 'ev1', title: 'Абзаци оповіді', body: ev1 },
        { id: 'ev2', title: 'До хронології', body: ev2 },
        { id: 'credit', title: 'Світлини', body: [] },
      ],
    });

  it('rejects store IDs and notes of our own production, and keeps addresses, quotations and history (defect class: bio_series_store_id_or_production_note_synthetic)', () => {
    const found = (note: string) =>
      detectStoreIdsAndProductionNotes(withSources([`<p>${note}</p>`])).map(({ detail }) =>
        detail.replace('sources.ev1 | ', ''),
      );
    for (const [note, match] of [
      ['Відтворено за <code>adaa4e99_c0000</code>.', 'adaa4e99_c0000'],
      ['Записи 11-klas-istoriya-ukr-gisem-2024_s.', '11-klas-istoriya-ukr-gisem-2024_s'],
      ['Відтворено за ukrlib-stus.', 'ukrlib-stus'],
      ['Копія vlukbit_2014_8_8.pdf.', 'vlukbit_2014_8_8.pdf'],
      ['Г 0177, с. 101.', 'Г 0177'],
      ['УМІФ, запис 148470, опока.', 'запис 148470'],
      ['Текст звірено з наданою копією.', 'звірено з'],
      ['Відкрито звичайну сторінку публікації.', 'Відкрито звичайну сторінку'],
      ['Роботу редактором в оповіді скорочено.', 'в оповіді скорочено'],
      ['Цей епізод перенесено до З8.', 'епізод перенесено до'],
    ]) {
      expect(found(note), note).toEqual([match]);
    }
    for (const note of [
      '<a href="https://example.org/ukrlib-stus/book.pdf">Книжка, с. 8</a>.',
      'https://example.org/book.pdf',
      '«Текст звірено з рукописом», писав видавець.',
      'Лист скорочено.',
      'Столицю перенесено до Києва 1934 року.',
      'Архів, ф. 3, № 1177, запис 1708 року.',
    ]) {
      expect(found(note), note).toEqual([]);
    }
  });

  it('rejects one note under two neighbouring paragraphs, and keeps years, distant notes and «Там само» (defect class: bio_series_repeated_neighbouring_note_synthetic)', () => {
    const details = (entry: LoadedBiography) =>
      detectRepeatedNeighbouringNotes(entry).map(({ detail }) => detail);
    const withEvidence = (...evidence: string[]) => {
      const entry = makeCleanSyntheticEntry();
      const [paragraph] = entry.story.chapters[0].paragraphs;
      entry.story.chapters[0].paragraphs = evidence.map((note, index) => ({
        ...paragraph,
        n: index + 1,
        evidence: note,
      })) as (typeof entry.story.chapters)[0]['paragraphs'];
      return entry;
    };
    expect(details(withEvidence('<b>1.</b> Літопис.', '<b>2.</b> Літопис.'))).toEqual([
      'p.2 repeats p.1',
    ]);
    expect(details(withEvidence('1. Літопис.', '2. Грушевський.', '3. Літопис.'))).toEqual([]);
    expect(details(withEvidence('1. Там само.', '2. Там само.'))).toEqual([]);
    const notes = ['<p>4. Луганськ. А.</p>', '<p>Абзац 5. Луганськ. А.</p>'];
    expect(details(withSources(notes))).toEqual(['sources.ev1.2 repeats sources.ev1.1']);
    // Two years may rest on one source: the year makes each note its own.
    const years = ['<p>980. Літопис.</p>', '<p>988. Літопис.</p>'];
    expect(details(withSources([], years))).toEqual([]);
    expect(details(withSources([], [years[0], years[0]]))).toHaveLength(1);
  });

  it('rejects a glossary copied into the sources or pasted twice, and keeps one word explained again (defect class: bio_series_second_glossary_synthetic)', () => {
    const { glossary } = makeCleanSyntheticEntry().story;
    const rows = glossary.map(({ word, meaning }) => `<p><b>${word}</b> — ${meaning}</p>`);
    const details = (entry: LoadedBiography) =>
      detectSecondGlossary(entry).map(({ detail }) => detail);
    expect(details(withSources([], rows))).toEqual(['sources.ev2']);
    expect(details(withSources([], rows.slice(0, 1)))).toEqual([]);
    expect(details(makeCleanSyntheticEntry({ glossary: [...glossary, ...glossary] }))).toEqual([
      'glossary | ку́зня',
      'glossary | ціп',
    ]);
  });

  it('rejects a short dash in our own words, and keeps ranges, quotations and foreign titles (defect class: bio_series_short_dash_synthetic)', () => {
    const inNote = (note: string) =>
      detectShortDashes(withSources([`<p>${note}</p>`])).map(({ detail }) =>
        detail.replace('sources.0.body.0 | ', ''),
      );
    expect(inNote('Київ – столиця. 1654 – рік ради.')).toEqual(['Київ – столиця.', '1654 – рік']);
    for (const note of [
      'Київ — столиця.',
      'XI – початок XII століття, 27 травня – 5 червня 1620, арк. 50 зв. – 51.',
      'Пише: «Лізка – така, “Костя – той” і край».',
      '<q>Київ – столиця</q>',
      'Bogdan Chmielnicki – szkic.',
    ]) {
      expect(inNote(note), note).toEqual([]);
    }
    // A dictionary word splits a passage into parts; the dash stands at the edge of one.
    const split = makeCleanSyntheticEntry({
      sentence: [{ word: 0, label: 'Кузня' }, ' – місце праці.'],
    });
    expect(detectShortDashes(split).map(({ detail }) => detail)).toEqual([
      'sentence | Кузня – місце',
    ]);
  });

  it('rejects a missing section and a real item named under the wrong section (defect class: bio_series_missing_section_cross_reference_synthetic)', () => {
    const entry = makeCleanSyntheticEntry({
      witness: ['<p><strong>Перший день.</strong> Розповідь очевидця.</p>'],
      visit: ['<h3>Музей</h3><p>У місті.</p>'],
      sourceIntro: [
        'У розділі «Прогалина» є згадки.',
        'Див. розділ «Звідки ми це знаємо», «Музей».',
        'Див. розділ «Звідки ми це знаємо», «Перший день».',
        'Див. у розділі «Що залишилося сьогодні», «Музей».',
      ].join(' '),
    });
    expect(detectMissingSectionCrossReferences(entry).map(({ detail }) => detail)).toEqual([
      'У розділі «Прогалина»',
      'Див. розділ «Звідки ми це знаємо», «Музей»',
    ]);
  });

  it('rejects exported inline jump labels, exercise menus including spaced child labels, and back-jumps (defect class: bio_series_in_page_navigation_markdown_synthetic)', () => {
    const entry = makeCleanSyntheticEntry({
      exercises: [
        '<nav><ol><li><a href="#story"><b>Меню</b><span>До оповіді</span></a></li><li><a href="#holosy"><b>Чия «отчизна»?</b> <span>Два листи Гордієнка й одна рада</span></a></li></ol></nav>',
        '<p>Зверніть увагу (<a href="#now">перейти до світлин</a>).</p>',
        '<p>Оповідь (<a href="#a1">абзац 1</a>).</p>',
        '<span class="back">↑ Абзац <a href="#a1">1</a></span>',
      ],
    });
    expect(detectInPageNavigationLeaks(entry)).toEqual([]);
    const regressed = {
      ...entry,
      markdown:
        '1. **Меню** — До оповіді\n2. **Чия «отчизна»?** Два листи Гордієнка й одна рада\n\nЗверніть увагу (перейти до світлин).\n\nОповідь (абзац 1).\n\n↑ Абзац 1',
    };
    expect(detectInPageNavigationLeaks(regressed).map(({ detail }) => detail)).toEqual([
      'exercises | #story | Меню — До оповіді',
      'exercises | #holosy | Чия «отчизна»? Два листи Гордієнка й одна рада',
      'exercises | #now | перейти до світлин',
      'exercises | #a1 | ↑ Абзац 1',
    ]);
  });

  it('rejects inert buttons even when ARIA names an existing target (defect class: bio_series_inert_button_synthetic)', () => {
    const entry = makeCleanSyntheticEntry({
      exercises: [
        '<button>Без дії</button><button aria-controls="answer">Лише ARIA</button>',
        '<button data-reveal aria-controls="missing">Без цілі</button>',
        '<button data-reveal aria-controls="answer">Показати</button><div id="answer">Відповідь</div>',
        '<div data-tabs><button role="tab" aria-controls="panel">Вкладка</button><div id="panel" role="tabpanel">Панель</div></div>',
        '<button disabled>Недоступно</button>',
      ],
      world: ['<button class="word" data-word="0">кузня</button>'],
    });
    expect(detectInertButtons(entry).map(({ detail }) => detail)).toEqual([
      'exercises | Без дії',
      'exercises | Лише ARIA',
      'exercises | Без цілі',
    ]);
  });

  it('rejects choppy new and signed-off stories and unreadable durations (defect class: bio_series_paragraph_rhythm_synthetic)', () => {
    const short = makeCleanSyntheticEntry({ duration: '1 частина · ≈ 2 хв читання' });
    const chapter = short.story.chapters[0];
    chapter.paragraphs = Array.from({ length: 13 }, (_, index) => ({
      ...chapter.paragraphs[0],
      n: index + 1,
    }));
    expect(detectChoppyNarrative(short)).toEqual([]);
    expect(detectChoppyNarrative({ ...short, slug: 'danylo-romanovych' })).toHaveLength(1);
    chapter.paragraphs.push({ ...chapter.paragraphs[0], n: 14 });
    expect(detectChoppyNarrative(short).map(({ detail }) => detail)).toEqual([
      '14 / 2 = 7.00 p/min (limit 6.50)',
    ]);
    // «11 частин» is the header that the page of Stus once had, without any time.
    for (const duration of ['1 частина · ≈ 0 хв читання', '11 частин']) {
      short.story.duration = duration;
      expect(detectChoppyNarrative(short).map(({ detail }) => detail)).toEqual([
        `invalid reading time: ${duration}`,
      ]);
    }
  });

  it('fails check 8 on a family node with an empty note (defect class: bio_series_empty_family_note_synthetic)', () => {
    const emptyNode = makeCleanSyntheticEntry({
      family: {
        before: [{ name: 'Іван', note: '' }],
        beside: [],
        after: [],
      },
    });
    expect(detectEmptyFamilyNotes(emptyNode)).toEqual([
      { slug: 'synthetic-life', check: 'empty-family-note', detail: 'family.before: Іван' },
    ]);
  });

  it('fails check 9 when a transition note or manifest passage names a different life than «Далі» (defect class: bio_series_stale_transition_note_synthetic)', () => {
    const nextLife = {
      ...makeCleanSyntheticEntry({ title: 'Наступна постать' }),
      slug: 'next-life',
    };
    const otherLife = {
      ...makeCleanSyntheticEntry({ title: 'Інша постать' }),
      slug: 'other-life',
    };
    const staleEntry = makeCleanSyntheticEntry({
      sources: [
        { id: 'ev1', title: 'Абзаци оповіді', body: [] },
        {
          id: 'ev2',
          title: 'Докази до супроводу',
          body: [
            '<h4>Одне речення і перехід</h4>',
            '<p><strong>Інша постать.</strong> Посилання на перехід до іншого життєпису.</p>',
          ],
        },
        { id: 'credit', title: 'Світлини', body: ['<p>Музей.</p>'] },
      ],
    });
    staleEntry.story.next = {
      title: 'Наступна постать',
      href: '/bio/next-life/',
      body: ['<p>Далі — Інша постать.</p>'],
    };

    expect(detectStaleTransitionNotes(staleEntry, [staleEntry, nextLife, otherLife])).toEqual([
      {
        slug: 'synthetic-life',
        check: 'stale-transition-note',
        detail: 'next.body: names «Інша постать» instead of «Наступна постать»',
      },
      {
        slug: 'synthetic-life',
        check: 'stale-transition-note',
        detail:
          'sources.ev2 (Одне речення і перехід): names «Інша постать» instead of «Наступна постать»',
      },
    ]);
  });

  it('fails check 10 on duplicate visible section headings at the same level, with formatting, or within «Джерела» while preserving literal underscores (defect class: bio_series_duplicate_section_heading_synthetic)', () => {
    const dupSources = makeCleanSyntheticEntry({
      sources: [
        { id: 'ev1', title: 'Абзаци оповіді', body: [] },
        {
          id: 'dup',
          title: 'Світлини',
          body: [
            '<h4>Примітки</h4><p>А.</p><h4><em>Примітки</em></h4><p>Б.</p>',
            '<h4>A_B_C</h4><p>В.</p><h4>ABC</h4><p>Г.</p>',
          ],
        },
        { id: 'credit', title: 'Світлини', body: ['<p>Другий блок.</p>'] },
      ],
    });
    expect(detectDuplicateSectionHeadings(dupSources)).toEqual([
      {
        slug: 'synthetic-life',
        check: 'duplicate-section-heading',
        detail: '### Світлини (×2)',
      },
      {
        slug: 'synthetic-life',
        check: 'duplicate-section-heading',
        detail: '###### Примітки (×2)',
      },
    ]);
  });

  it('fails check 11 when all map stops (>3) are flagged approximate and honors approxStopsReasons (defect class: bio_series_all_stops_approximate_synthetic)', () => {
    const allApprox = makeCleanSyntheticEntry({
      chapters: [
        {
          number: 'I',
          title: 'Початок',
          paragraphs: [1, 2, 3, 4].map((n) => ({
            n,
            text: ['Абзац ', { word: 0, label: 'кузня' }, '.'],
            evidence: `Архів ${n}.`,
          })),
        },
      ],
      stops: [1, 2, 3, 4].map((n) => ({
        paragraph: n,
        pin: 0,
        town: `Місто ${n}`,
        date: `184${n}`,
        map: 0,
        approx: true,
      })),
    });
    expect(
      runCheckAcrossEntries('all-stops-approximate', [allApprox], emptyBaseline).violations,
    ).toEqual([
      {
        slug: 'synthetic-life',
        check: 'all-stops-approximate',
        detail: 'all 4 map stops flagged approximate',
      },
    ]);

    const withReason: Baseline = {
      violations: [],
      stressExemptions: [],
      wikipediaReasons: [],
      approxStopsReasons: [
        {
          slug: 'synthetic-life',
          reason: 'Every medieval stop has uncertain location (synthetic)',
        },
      ],
    };
    assertRatchetClean('all-stops-approximate', [allApprox], withReason);

    const staleReason = compareRatchet(
      'all-stops-approximate',
      [makeCleanSyntheticEntry()],
      withReason,
    );
    expect(staleReason.unusedExemptions).toEqual(['synthetic-life']);
  });

  it('fails check 12 on leaked controls, empty folds, orphan summaries, and dangling internal anchors in Markdown (defect class: bio_series_html_only_label_markdown_synthetic)', () => {
    const entry = makeCleanSyntheticEntry({
      witness: ['<p>Свідчення очевидця.</p>', '<p><a href="#sources">Джерела про дітей ↗</a></p>'],
      exercises: [
        '<div class="seg only-js" role="tablist"><button role="tab">Варіант А</button><button role="tab">Варіант Б</button></div>',
        '<div class="only-js"><strong>Toggle hints</strong></div>',
        '<p><button type="button">Показати відповідь</button><button type="button">Сховати відповідь</button></p>',
        '<button class="btn">Не можу вибрати</button>',
        '<details><summary>Перекладачі й видання</summary></details><p>Наступний абзац поза згорткою.</p>',
        '<details><summary>Зовнішня згортка</summary><p>Текст зовнішньої згортки.</p><details><summary>Порожня внутрішня згортка</summary></details></details>',
        '<summary><strong>Orphan summary</strong></summary>',
      ],
    });
    const regressed: LoadedBiography = {
      ...entry,
      markdown: [
        '## Звідки ми це знаємо',
        'Свідчення очевидця.',
        'Джерела про дітей',
        '## Після розповіді',
        'Варіант А · Варіант Б',
        '**Toggle hints**',
        '**Показати відповідь** · Сховати відповідь',
        '**Не можу вибрати**',
        '**Перекладачі й видання**',
        'Наступний абзац поза згорткою.',
        '**Зовнішня згортка**',
        'Текст зовнішньої згортки.',
        'Порожня внутрішня згортка',
        '**Orphan summary**',
      ].join('\n\n'),
    };
    expect(detectHtmlOnlyLabelsInMarkdown(regressed).map((v) => v.detail)).toEqual([
      '## Звідки ми це знаємо | dangling-anchor | Джерела про дітей',
      '## Після розповіді | control | Варіант А · Варіант Б',
      '## Після розповіді | control | **Toggle hints**',
      '## Після розповіді | control | **Показати відповідь** · Сховати відповідь',
      '## Після розповіді | control | **Не можу вибрати**',
      '## Після розповіді | empty-fold | **Перекладачі й видання**',
      '## Після розповіді | empty-fold | Порожня внутрішня згортка',
      '## Після розповіді | empty-fold | **Orphan summary**',
    ]);
    expect(entry.markdown).toContain('Наступний абзац поза згорткою.');
    expect(entry.markdown).toContain('**Зовнішня згортка**\n\nТекст зовнішньої згортки.');
    expect(detectHtmlOnlyLabelsInMarkdown(entry)).toEqual([]);
  });

  it('fails check 13 when a data-reveal button prompt is missing or appears after its controlled panel in Markdown (defect class: bio_series_reveal_button_missing_markdown_synthetic)', () => {
    const entry = makeCleanSyntheticEntry({
      exercises: [
        '<section><h2>Перевірка</h2><button id="more" data-reveal class="btn only-js" aria-expanded="false" aria-controls="reveal-ans">Хто поїхав замість нього?</button><div class="answer" id="reveal-ans"><p>Брат і син.</p></div></section>',
      ],
    });

    const missingPrompt: LoadedBiography = {
      ...entry,
      markdown: ['## Після розповіді', '### Перевірка', 'Брат і син.'].join('\n\n'),
    };
    expect(detectRevealButtonsMissingInMarkdown(missingPrompt)).toEqual([
      {
        slug: 'synthetic-life',
        check: 'reveal-button-missing-markdown',
        detail: 'exercises#reveal-ans | Хто поїхав замість нього?',
      },
    ]);

    const promptAfterAnswer: LoadedBiography = {
      ...entry,
      markdown: [
        '## Після розповіді',
        '### Перевірка',
        'Брат і син.',
        '#### Хто поїхав замість нього?',
      ].join('\n\n'),
    };
    expect(detectRevealButtonsMissingInMarkdown(promptAfterAnswer)).toEqual([
      {
        slug: 'synthetic-life',
        check: 'reveal-button-missing-markdown',
        detail: 'exercises#reveal-ans | Хто поїхав замість нього?',
      },
    ]);

    expect(detectRevealButtonsMissingInMarkdown(entry)).toEqual([]);
    expect(detectHtmlOnlyLabelsInMarkdown(entry)).toEqual([]);
  });

  it('checks reveal prompts in world notes, family notes, source introductions, and paragraph evidence (defect class: bio_series_reveal_button_section_coverage)', () => {
    const reveal = (id: string) =>
      `<button data-reveal aria-controls="${id}">Prompt ${id}</button><div id="${id}"><p>Answer ${id}.</p></div>`;
    const { chapters } = makeCleanSyntheticEntry().story;
    chapters[0].paragraphs[0].evidence = reveal('evidence');
    const entry = makeCleanSyntheticEntry({
      chapters,
      world: [reveal('world')],
      family: { before: [{ name: 'Іван', note: reveal('family') }], beside: [], after: [] },
      sourceIntro: reveal('intro'),
    });
    expect(detectRevealButtonsMissingInMarkdown(entry)).toEqual([]);
    const regressed = { ...entry, markdown: entry.markdown.replace(/#{4,5} Prompt \w+/g, '') };
    expect(detectRevealButtonsMissingInMarkdown(regressed).map(({ detail }) => detail)).toEqual([
      'world#world | Prompt world',
      'family.before.Іван#family | Prompt family',
      'sourceIntro#intro | Prompt intro',
      'p.1.evidence#evidence | Prompt evidence',
    ]);
  });

  it('rejects a reveal card that appears both alone and before the panel (defect class: bio_series_card_reveal_duplicate_synthetic)', () => {
    const entry = makeCleanSyntheticEntry({
      exercises: [
        '<button class="card" data-reveal aria-controls="answer">Card prompt</button><div id="answer"><p>Answer.</p></div>',
      ],
    });
    const regressed = {
      ...entry,
      markdown: entry.markdown.replace('#### Card prompt', 'Card prompt\n\n#### Card prompt'),
    };
    expect(detectRevealButtonsMissingInMarkdown(entry)).toEqual([]);
    expect(detectRevealButtonsMissingInMarkdown(regressed).map(({ detail }) => detail)).toEqual([
      'exercises#answer | duplicate card prompt | Card prompt',
    ]);
  });

  it('ratchet fails on deleted live entries, stale entries, baseline growth, or unreadable base fixture (defect class: bio_series_ratchet_enforces_shrink_only_exact_diff)', () => {
    const defective = makeCleanSyntheticEntry({ exercises: undefined });
    const clean = makeCleanSyntheticEntry();
    const expectedViolation: Violation = {
      slug: 'synthetic-life',
      check: 'missing-exercises',
      detail: 'missing or empty exercises («Після розповіді»)',
    };
    const exactBaseline: Baseline = {
      violations: [expectedViolation],
      stressExemptions: [],
      wikipediaReasons: [],
      approxStopsReasons: [],
    };

    // Baseline matches -> passes.
    assertRatchetClean('missing-exercises', [defective], exactBaseline);

    // Deleting a baseline entry whose defect still exists -> fails as unexpected.
    const deleted = compareRatchet('missing-exercises', [defective], emptyBaseline);
    expect(deleted.unexpected).toEqual([expectedViolation]);
    expect(deleted.stale).toEqual([]);

    // Leaving a baseline entry whose defect is fixed -> fails as stale.
    const leftover = compareRatchet('missing-exercises', [clean], exactBaseline);
    expect(leftover.unexpected).toEqual([]);
    expect(leftover.stale).toEqual([expectedViolation]);

    // A known case that main does not record is refused.
    const recorded = `{ slug: 'synthetic-life', check: 'missing-exercises', detail: '${expectedViolation.detail}' },`;
    expect(findAddedKnownCases(recorded, [expectedViolation])).toEqual([]);
    expect(findAddedKnownCases('', [expectedViolation])).toEqual([expectedViolation]);

    // Regeneration helper allows shrinking to zero and refuses adding new violations.
    expect(shrinkBaseline(exactBaseline, []).violations).toEqual([]);
    const extraViolation: Violation = {
      slug: 'synthetic-life',
      check: 'bare-note-code-markdown',
      detail: '## Звідки ми це знаємо | Дж4 | Новий код Дж4',
    };
    expect(() => shrinkBaseline(exactBaseline, [expectedViolation, extraViolation])).toThrow(
      /Baseline may only shrink/,
    );

    // Base fixture loader skips only when path is absent from base tree; read/parse failures throw.
    expect(
      loadBaseBaselineWithReader({
        hasBaseRef: () => true,
        pathExistsInBase: () => false,
        readBaseFixture: () => {
          throw new Error('must not be called when absent');
        },
      }),
    ).toBeNull();
    expect(() =>
      loadBaseBaselineWithReader({
        hasBaseRef: () => true,
        pathExistsInBase: () => true,
        readBaseFixture: () => {
          throw new Error('fatal: bad object');
        },
      }),
    ).toThrow(/fatal: bad object/);

    // Once the baseline exists on origin/main, checked-in violation keys may only shrink.
    const baseMainBaseline = loadBaseMainBaseline();
    if (baseMainBaseline) {
      expect(
        findAddedBaselineViolations(baseMainBaseline.violations, checkedInBaseline.violations),
      ).toEqual([]);
    }
  });
});
