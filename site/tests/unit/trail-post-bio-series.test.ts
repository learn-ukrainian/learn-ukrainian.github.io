// @vitest-environment node
/**
 * Series-wide apparatus ratchet for every biography listed in site/src/data/bio/series.json.
 *
 * Baseline file: site/tests/unit/fixtures/bio-series-baseline.json
 * - Existing violations on origin/main live in `violations` and may only shrink.
 * - Any violation not in the baseline fails; any baseline entry whose violation is gone also fails.
 * - Exemptions for unconfirmed ULIF stresses live in `stressExemptions` ({ slug, word, reason }).
 * - Recorded reasons for uk.wikipedia.org citations live in `wikipediaReasons` ({ slug, url, reason }).
 *
 * One-off command to regenerate the baseline from the current biography entries
 * (preserves existing `stressExemptions` and `wikipediaReasons`; refused when CI=true):
 *
 *   UPDATE_BIO_SERIES_BASELINE=1 npm --prefix site run test:unit -- tests/unit/trail-post-bio-series.test.ts
 */
import { readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { loadPublished } from '../../src/trail-post/bio/catalog';
import {
  decodeHtmlEntities,
  htmlToMarkdown,
  renderBiographyMarkdown,
} from '../../src/trail-post/bio/markdown';
import { storySchema, validateReferences, type Story } from '../../src/trail-post/shell/story';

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
  | 'empty-family-note';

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

interface Baseline {
  violations: Violation[];
  stressExemptions: StressExemption[];
  wikipediaReasons: WikipediaReason[];
}

interface LoadedBiography {
  slug: string;
  person: number;
  story: Story;
  markdown: string;
}

const UKRAINIAN_VOWEL_RE = /[аеєиіїоуюя]/giu;
const CYRILLIC_TOKEN_RE = /[\p{Script=Cyrillic}\u0301’'-]+/gu;
const MORPHOLOGY_ROW_RE =
  /(?:називн|родов|давальн|знахідн|орудн|місцев|кличн)\w*\s+відмінок|відмінок\s+(?:множини|однини)|відмінкова\s+форма|назва\s+особи|(?:минулий|теперішній|майбутній)\s+час\s+дієслова|форма\s+(?:жіночого|чоловічого|середнього)\s+роду/iu;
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

const STRAIGHT_APOS_WORD_RE =
  /[\p{Script=Cyrillic}\u0301’'-]*\p{Script=Cyrillic}'\p{Script=Cyrillic}[\p{Script=Cyrillic}\u0301’'-]*/gu;
const PAIRED_STRAIGHT_QUOTE_UK_RE = /"[^"\n]*\p{Script=Cyrillic}[^"\n]*"/gu;
const STRAY_STRAIGHT_QUOTE_UK_RE =
  /(?:^|[\s(«—–:,])"\p{Script=Cyrillic}[\p{Script=Cyrillic}\u0301’'-]*|[\p{Script=Cyrillic}\u0301’'-]*"(?=$|[\s.,;:!?)»—–])/gu;

const UK_WIKI_URL_RE = /https?:\/\/uk\.wikipedia\.org[^\s"'<>]+/gi;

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
function variantNeedsStress(variant: string): boolean {
  const tokens = variant.match(CYRILLIC_TOKEN_RE) ?? [];
  return tokens.some((token) => (token.match(UKRAINIAN_VOWEL_RE) ?? []).length > 1);
}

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
    const missingStress = variants.some(
      (variant) => variantNeedsStress(variant) && !variant.includes('\u0301'),
    );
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

function detectBareNoteCodesInMarkdown(entry: LoadedBiography): Violation[] {
  const violations: Violation[] = [];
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

    const stripped = stripMarkdownProtectedSpans(trimmed).trim();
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

    if (!inSources) {
      const tokens = [...stripped.matchAll(STANDALONE_NOTE_CODE_RE)].map((m) => m[0]);
      for (const token of tokens) {
        violations.push({
          slug: entry.slug,
          check: 'bare-note-code-markdown',
          detail: `${currentSection} | ${token} | ${summarizeMarkdownLine(trimmed)}`,
        });
      }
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
    const cleaned = text
      .replace(/```[\s\S]*?```/g, ' ')
      .replace(/`[^`]*`/g, ' ')
      .replace(/https?:\/\/\S+/g, ' ');

    for (const m of cleaned.matchAll(STRAIGHT_APOS_WORD_RE)) {
      violations.push({
        slug: entry.slug,
        check: 'straight-typography',
        detail: `${location} | apostrophe | ${m[0]}`,
      });
    }

    const withoutPairedQuotes = cleaned.replace(PAIRED_STRAIGHT_QUOTE_UK_RE, (match) => {
      violations.push({
        slug: entry.slug,
        check: 'straight-typography',
        detail: `${location} | quote | ${match}`,
      });
      return ' '.repeat(match.length);
    });

    for (const m of withoutPairedQuotes.matchAll(STRAY_STRAIGHT_QUOTE_UK_RE)) {
      violations.push({
        slug: entry.slug,
        check: 'straight-typography',
        detail: `${location} | quote | ${m[0].trim()}`,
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

// --- Check 7: Note citing uk.wikipedia.org without a recorded reason ---
function extractUkWikipediaUrls(html: string): string[] {
  const found = new Set<string>();
  for (const m of html.matchAll(/\bhref="([^"]+)"/gi)) {
    const href = decodeHtmlEntities(m[1]).trim();
    if (/^https?:\/\/uk\.wikipedia\.org\b/i.test(href)) {
      found.add(href);
    }
  }
  const withoutTags = html.replace(/<[^>]+>/g, ' ');
  for (const m of withoutTags.matchAll(UK_WIKI_URL_RE)) {
    const url = decodeHtmlEntities(m[0]).replace(/[.,;:!?]+$/, '');
    found.add(url);
  }
  return [...found].sort(compareStrings);
}

function detectWikipediaWithoutReason(
  entry: LoadedBiography,
  reasons: WikipediaReason[],
  usedReasons: Set<string>,
): Violation[] {
  const { story, slug } = entry;
  const reasonByUrl = new Map(reasons.filter((r) => r.slug === slug).map((r) => [r.url, r]));

  const noteUnits: { location: string; html: string }[] = [
    { location: 'opening.credit', html: story.opening.credit },
  ];
  for (const pic of story.pictures) {
    noteUnits.push({ location: `pictures.${pic.file}.credit`, html: pic.credit });
  }
  for (const ch of story.chapters) {
    for (const p of ch.paragraphs) {
      if (p.evidence) noteUnits.push({ location: `p.${p.n}.evidence`, html: p.evidence });
    }
  }
  for (const source of story.sources) {
    for (const block of source.body) {
      noteUnits.push(...splitHtmlNoteUnits(block, `sources.${source.id}`));
    }
  }
  const extraGroups: [string, string[] | undefined][] = [
    ['afterword', story.afterword?.body],
    ['witness', story.witness],
    ['unknown', [story.unknown]],
    ['visit', story.visit],
    ['media', story.media],
    ['reading', story.reading],
    ['sentenceNote', story.sentenceNote],
    ['exercises', story.exercises],
    ['family.list', story.family.list],
  ];
  for (const [name, blocks] of extraGroups) {
    if (!blocks) continue;
    for (const block of blocks) {
      noteUnits.push(...splitHtmlNoteUnits(block, name));
    }
  }
  for (const group of ['before', 'beside', 'after'] as const) {
    for (const member of story.family[group]) {
      if (member.note) {
        noteUnits.push({ location: `family.${group}.${member.name}`, html: member.note });
      }
    }
  }

  const violations: Violation[] = [];
  for (const unit of noteUnits) {
    const urls = extractUkWikipediaUrls(unit.html);
    for (const url of urls) {
      const recorded = reasonByUrl.get(url);
      if (recorded && recorded.reason.trim().length > 0) {
        usedReasons.add(`${recorded.slug}\0${recorded.url}`);
        continue;
      }
      violations.push({
        slug,
        check: 'wikipedia-without-reason',
        detail: `${unit.location} | ${url}`,
      });
    }
  }

  return dedupeViolations(violations);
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

function runCheckAcrossEntries(
  check: CheckId,
  entries: LoadedBiography[],
  baseline: Baseline,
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
      violations = entries.flatMap((entry) =>
        detectWikipediaWithoutReason(entry, baseline.wikipediaReasons, used),
      );
      const unusedExemptions = baseline.wikipediaReasons
        .filter((item) => !slugs.has(item.slug) || !used.has(`${item.slug}\0${item.url}`))
        .map((item) => `${item.slug} | ${item.url}`);
      return { violations: sortViolations(violations), unusedExemptions, invalidReasons };
    }
    case 'empty-family-note':
      violations = entries.flatMap(detectEmptyFamilyNotes);
      break;
  }

  return { violations: sortViolations(violations), unusedExemptions: [], invalidReasons };
}

function compareRatchet(
  check: CheckId,
  entries: LoadedBiography[],
  baseline: Baseline,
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
  } = runCheckAcrossEntries(check, entries, baseline);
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
  };
  return [
    '{',
    `  "violations": ${formatArray(sorted.violations)},`,
    `  "stressExemptions": ${formatArray(sorted.stressExemptions)},`,
    `  "wikipediaReasons": ${formatArray(sorted.wikipediaReasons)}`,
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
];

function loadBaseline(): Baseline {
  return JSON.parse(readFileSync(BASELINE_PATH, 'utf8')) as Baseline;
}

const seriesEntries = loadSeriesEntries();

if (process.env.UPDATE_BIO_SERIES_BASELINE === '1') {
  if (process.env.CI === 'true') {
    throw new Error('UPDATE_BIO_SERIES_BASELINE=1 is forbidden in CI');
  }
  const existing = loadBaseline();
  const generated: Violation[] = [];
  for (const check of ALL_CHECKS) {
    generated.push(...runCheckAcrossEntries(check, seriesEntries, existing).violations);
  }
  writeFileSync(
    BASELINE_PATH,
    formatBaselineJson({
      violations: generated,
      stressExemptions: existing.stressExemptions,
      wikipediaReasons: existing.wikipediaReasons,
    }),
    'utf8',
  );
}

const checkedInBaseline = loadBaseline();

function assertRatchetClean(check: CheckId, entries: LoadedBiography[], baseline: Baseline) {
  const result = compareRatchet(check, entries, baseline);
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
      credit: 'Архівна збірка · Суспільне надбання',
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

describe('biography series apparatus checks (site/src/data/bio/series.json)', () => {
  it('catches missing or empty «Після розповіді» (exercises) across the series (defect class: bio_series_missing_exercises)', () => {
    expect(seriesEntries.length).toBeGreaterThan(0);
    assertRatchetClean('missing-exercises', seriesEntries, checkedInBaseline);
  });

  it('catches polysyllabic glossary headwords without U+0301 stress across the series (defect class: bio_series_unstressed_glossary_headword)', () => {
    assertRatchetClean('unstressed-glossary-word', seriesEntries, checkedInBaseline);
  });

  it('catches morphology-check tables and dictionary-excerpt verification dumps across the series (defect class: bio_series_verification_dump)', () => {
    assertRatchetClean('verification-dump', seriesEntries, checkedInBaseline);
  });

  it('catches bare note codes outside brackets in the Markdown edition across the series (defect class: bio_series_bare_note_code_markdown)', () => {
    assertRatchetClean('bare-note-code-markdown', seriesEntries, checkedInBaseline);
  });

  it('catches straight Cyrillic apostrophes and straight Ukrainian double quotes outside URLs and code across the series (defect class: bio_series_straight_typography)', () => {
    assertRatchetClean('straight-typography', seriesEntries, checkedInBaseline);
  });

  it('catches «Що залишилося невідомим» rendered as plain paragraphs instead of a list across the series (defect class: bio_series_unknown_not_list)', () => {
    assertRatchetClean('unknown-not-list', seriesEntries, checkedInBaseline);
  });

  it('catches uk.wikipedia.org citations without a recorded reason across the series (defect class: bio_series_wikipedia_without_reason)', () => {
    assertRatchetClean('wikipedia-without-reason', seriesEntries, checkedInBaseline);
  });

  it('catches family nodes with an empty note across the series (defect class: bio_series_empty_family_note)', () => {
    assertRatchetClean('empty-family-note', seriesEntries, checkedInBaseline);
  });
});

describe('synthetic defect detection, real-entry anchors, and ratchet mechanics', () => {
  const emptyBaseline: Baseline = {
    violations: [],
    stressExemptions: [],
    wikipediaReasons: [],
  };

  it('passes all 8 checks on a clean synthetic biography entry (defect class: bio_series_false_positive_on_clean_entry)', () => {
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

  it('fails check 2 on unstressed polysyllabic headwords and honors recorded stressExemptions (defect class: bio_series_unstressed_glossary_synthetic)', () => {
    const unstressed = makeCleanSyntheticEntry({
      glossary: [
        { word: 'кузня', meaning: 'Майстерня коваля.', source: 'УМІФ' },
        { word: 'ціп', meaning: 'Знаряддя.', source: 'УМІФ' },
      ],
    });
    expect(
      runCheckAcrossEntries('unstressed-glossary-word', [unstressed], emptyBaseline).violations,
    ).toEqual([{ slug: 'synthetic-life', check: 'unstressed-glossary-word', detail: 'кузня' }]);

    const withExemption: Baseline = {
      violations: [],
      stressExemptions: [
        { slug: 'synthetic-life', word: 'кузня', reason: 'Unconfirmed in ULIF (synthetic test)' },
      ],
      wikipediaReasons: [],
    };
    assertRatchetClean('unstressed-glossary-word', [unstressed], withExemption);

    const staleExemption = compareRatchet(
      'unstressed-glossary-word',
      [makeCleanSyntheticEntry()],
      withExemption,
    );
    expect(staleExemption.unusedExemptions).toEqual(['synthetic-life | кузня']);
  });

  it('fails check 3 on synthetic morphology tables and dictionary-excerpt dumps, and catches real Danylo and Skovoroda dumps (defect class: bio_series_verification_dump_synthetic_and_real)', () => {
    const withMorphTable = makeCleanSyntheticEntry({
      sources: [
        { id: 'ev1', title: 'Абзаци оповіді', body: [] },
        {
          id: 'ev8',
          title: 'Мовні джерела',
          body: [
            '<table><thead><tr><th>Форма</th><th>Пояснення</th></tr></thead><tbody>' +
              '<tr><td>вихователь</td><td>Назва особи</td></tr>' +
              '<tr><td>дітям</td><td>Давальний відмінок множини слова <em>дитина</em></td></tr>' +
              '</tbody></table>',
          ],
        },
        { id: 'credit', title: 'Світлини', body: ['<p>Музей.</p>'] },
      ],
    });
    expect(detectVerificationDumps(withMorphTable)).toEqual([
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

    const danylo = seriesEntries.find((e) => e.slug === 'danylo-romanovych');
    const skovoroda = seriesEntries.find((e) => e.slug === 'hryhorii-skovoroda');
    expect(danylo).toBeDefined();
    expect(skovoroda).toBeDefined();
    expect(detectVerificationDumps(danylo!).map((v) => v.detail)).toContain(
      'sources.ev8 (Мовні джерела): morphology-check table',
    );
    expect(detectVerificationDumps(skovoroda!).map((v) => v.detail)).toContain(
      'sources.dc (Джерела словника): dictionary-excerpt list',
    );
  });

  it('fails check 4 on bare note codes outside brackets while allowing bracketed markers in Markdown (defect class: bio_series_bare_note_code_synthetic)', () => {
    const withBareCodes = makeCleanSyntheticEntry({
      witness: ['<p>Текст свідчення. <a href="#ref1">Дж3</a></p>'],
      sentenceNote: ['<p><a href="#r1">Р1</a> · <a href="#r2">Р2</a></p>'],
    });
    const hits = detectBareNoteCodesInMarkdown(withBareCodes);
    expect(hits.map((v) => v.detail)).toEqual([
      '## Звідки ми це знаємо | Дж3 | Текст свідчення. Дж3',
      '## Одне речення | Р1 · Р2',
    ]);

    const withBracketedCode = makeCleanSyntheticEntry({
      witness: ['<p>Текст свідчення [Л1].</p>'],
    });
    expect(detectBareNoteCodesInMarkdown(withBracketedCode)).toEqual([]);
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

  it('fails check 7 on uk.wikipedia.org citations without a reason and passes with a recorded reason (defect class: bio_series_wikipedia_without_reason_synthetic)', () => {
    const url = 'https://uk.wikipedia.org/wiki/Київ';
    const withWiki = makeCleanSyntheticEntry({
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
        detail: `sources.geo (Київ) | ${url}`,
      },
    ]);

    const withReason: Baseline = {
      violations: [],
      stressExemptions: [],
      wikipediaReasons: [
        { slug: 'synthetic-life', url, reason: 'Map coordinates only (synthetic test)' },
      ],
    };
    assertRatchetClean('wikipedia-without-reason', [withWiki], withReason);

    const staleReason = compareRatchet(
      'wikipedia-without-reason',
      [makeCleanSyntheticEntry()],
      withReason,
    );
    expect(staleReason.unusedExemptions).toEqual([`synthetic-life | ${url}`]);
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

  it('ratchet fails when a still-present baseline entry is deleted or a fixed entry is left behind (defect class: bio_series_ratchet_enforces_exact_diff)', () => {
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

    // Emptying the checked-in baseline on origin/main surfaces real violations across checks.
    const allLiveViolations = sortViolations(
      ALL_CHECKS.flatMap(
        (check) => runCheckAcrossEntries(check, seriesEntries, emptyBaseline).violations,
      ),
    );
    expect(allLiveViolations.length).toBeGreaterThan(0);
    expect(checkedInBaseline.violations).toEqual(sortViolations(checkedInBaseline.violations));
    expect(allLiveViolations).toEqual(checkedInBaseline.violations);
  });
});
