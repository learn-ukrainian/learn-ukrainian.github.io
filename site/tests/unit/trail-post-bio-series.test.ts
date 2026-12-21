// @vitest-environment node
/**
 * Series-wide apparatus ratchet for every biography listed in site/src/data/bio/series.json.
 *
 * Baseline file: site/tests/unit/fixtures/bio-series-baseline.json
 * - Existing violations on origin/main live in `violations` and may only shrink.
 * - Any violation not in the baseline fails; any baseline entry whose violation is gone also fails.
 * - Exemptions for unconfirmed ULIF stresses live in `stressExemptions` ({ slug, word, reason }).
 * - Recorded reasons for uk.wikipedia.org citations live in `wikipediaReasons` ({ slug, url, reason }).
 * - Recorded reasons for all-approximate map stops live in `approxStopsReasons` ({ slug, reason }).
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
import { Window } from 'happy-dom';
import { afterAll, describe, expect, it } from 'vitest';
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
  | 'empty-family-note'
  | 'stale-transition-note'
  | 'duplicate-section-heading'
  | 'all-stops-approximate'
  | 'html-only-label-markdown'
  | 'reveal-button-missing-markdown';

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

const UKRAINIAN_VOWEL_RE = /[аеєиіїоуюя]/giu;
const CYRILLIC_TOKEN_RE = /[\p{Script=Cyrillic}\u0301’'-]+/gu;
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

const STRAIGHT_APOS_WORD_RE =
  /[\p{Script=Cyrillic}\u0301’'-]*\p{Script=Cyrillic}'\p{Script=Cyrillic}[\p{Script=Cyrillic}\u0301’'-]*/gu;
const PAIRED_STRAIGHT_QUOTE_UK_RE = /"[^"\n]*\p{Script=Cyrillic}[^"\n]*"/gu;
const STRAY_STRAIGHT_QUOTE_UK_RE =
  /(?:^|[\s(«—–:,])"\p{Script=Cyrillic}[\p{Script=Cyrillic}\u0301’'-]*|[\p{Script=Cyrillic}\u0301’'-]*"(?=$|[\s.,;:!?)»—–])/gu;

const UK_WIKI_URL_RE = /https?:\/\/uk\.wikipedia\.org[^\s"'<>]+/gi;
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
function variantMissingStress(variant: string): boolean {
  const tokens = variant.match(CYRILLIC_TOKEN_RE) ?? [];
  return tokens.some((token, idx) => {
    const syllables = (token.match(UKRAINIAN_VOWEL_RE) ?? []).length;
    if (syllables <= 1) return false;
    // Non-initial capitalized tokens in multi-word headwords (e.g. «На́кладом Ольги Франко»)
    // are proper names rather than the glossed headword; every other polysyllabic token must
    // carry its own U+0301 stress mark.
    if (idx > 0 && /^\p{Lu}/u.test(token)) return false;
    return !token.includes('\u0301');
  });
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

function detectBareNoteCodesInMarkdown(entry: LoadedBiography): Violation[] {
  const sourceAnchorNoteCodes = new Set<string>();
  const sourceHtml = [
    ...entry.story.sources.flatMap((s) => s.body),
    ...entry.story.chapters.flatMap((c) =>
      c.paragraphs.flatMap((p) => (p.evidence ? [p.evidence] : [])),
    ),
  ];
  for (const html of sourceHtml) {
    for (const m of html.matchAll(/<a\b[^>]*href=(?:"#[^"]+"|'#[^']+')[^>]*>([\s\S]*?)<\/a>/gi)) {
      const label = stripTagsToPlainText(m[1]).replace(/\s*↗$/, '').trim();
      if (ONLY_NOTE_CODES_LINE_RE.test(label)) {
        for (const token of label.matchAll(STANDALONE_NOTE_CODE_RE)) {
          sourceAnchorNoteCodes.add(token[0]);
        }
      }
    }
  }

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

    const tokens = [...stripped.matchAll(STANDALONE_NOTE_CODE_RE)].map((m) => m[0]);
    for (const token of tokens) {
      if (!inSources || sourceAnchorNoteCodes.has(token)) {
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
  for (const m of html.matchAll(/\bhref=(?:"([^"]+)"|'([^']+)')/gi)) {
    const rawHref = m[1] ?? m[2] ?? '';
    const href = decodeHtmlEntities(rawHref).trim();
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
    ['world', story.world],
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
function collectHtmlBlocksForControlCheck(story: Story): string[] {
  return [
    ...(story.afterword?.body ?? []),
    ...story.witness,
    story.unknown,
    ...story.visit,
    ...(story.media ?? []),
    ...(story.reading ?? []),
    ...(story.sentenceNote ?? []),
    ...(story.exercises ?? []),
    ...(story.family.list ?? []),
    ...story.sources.flatMap((s) => s.body),
  ];
}

function collectEmptyDetailsLabels(html: string): {
  emptyFoldLabels: string[];
  bareSummaryLabels: string[];
} {
  const emptyFoldLabels: string[] = [];
  const tokenRe = /<\/?details\b[^>]*>/gi;
  const stack: { openStart: number; innerStart: number }[] = [];
  const topLevelRanges: [number, number][] = [];

  for (const m of html.matchAll(tokenRe)) {
    const tag = m[0];
    const index = m.index!;
    if (/^<\/details/i.test(tag)) {
      const frame = stack.pop();
      if (!frame) continue;
      const inner = html.slice(frame.innerStart, index);
      // Extract the direct <summary> for this <details> element (at nesting depth 0).
      const directSummary = findDirectSummary(inner);
      if (directSummary) {
        const label = stripTagsToPlainText(directSummary.inner);
        const rest = inner.slice(0, directSummary.start) + inner.slice(directSummary.end);
        if (label && htmlToMarkdown(rest, 3).trim().length === 0) {
          emptyFoldLabels.push(label);
        }
      }
      if (stack.length === 0) {
        topLevelRanges.push([frame.openStart, index + tag.length]);
      }
    } else if (!tag.endsWith('/>')) {
      stack.push({ openStart: index, innerStart: index + tag.length });
    }
  }

  let outsideDetails = '';
  let cursor = 0;
  for (const [start, end] of topLevelRanges) {
    outsideDetails += html.slice(cursor, start) + ' ';
    cursor = end;
  }
  outsideDetails += html.slice(cursor);

  const bareSummaryLabels: string[] = [];
  for (const m of outsideDetails.matchAll(/<summary\b[^>]*>([\s\S]*?)<\/summary>/gi)) {
    const label = stripTagsToPlainText(m[1]);
    if (label) bareSummaryLabels.push(label);
  }
  return { emptyFoldLabels, bareSummaryLabels };
}

function findDirectSummary(
  detailsInner: string,
): { start: number; end: number; inner: string } | null {
  const re = /<\/?(?:details|summary)\b[^>]*>/gi;
  let detailsDepth = 0;
  let summaryStart = -1;
  let summaryInnerStart = -1;

  for (const m of detailsInner.matchAll(re)) {
    const tag = m[0];
    const index = m.index!;
    if (/^<details\b/i.test(tag) && !tag.endsWith('/>')) {
      detailsDepth += 1;
    } else if (/^<\/details/i.test(tag)) {
      detailsDepth = Math.max(0, detailsDepth - 1);
    } else if (detailsDepth === 0 && /^<summary\b/i.test(tag) && summaryStart === -1) {
      summaryStart = index;
      summaryInnerStart = index + tag.length;
    } else if (detailsDepth === 0 && /^<\/summary/i.test(tag) && summaryStart !== -1) {
      return {
        start: summaryStart,
        end: index + tag.length,
        inner: detailsInner.slice(summaryInnerStart, index),
      };
    }
  }
  return null;
}

function detectHtmlOnlyLabelsInMarkdown(entry: LoadedBiography): Violation[] {
  const htmlBlocks = collectHtmlBlocksForControlCheck(entry.story);
  const controlLines = new Set<string>();
  const emptyFoldLines = new Set<string>();
  const bareSummaryLines = new Set<string>();
  const danglingAnchorLines = new Set<string>();

  // Read the labels from the HTML so a correct exporter cannot hide them from the check.
  for (const html of htmlBlocks) {
    for (const m of html.matchAll(
      /<div\b[^>]*(?:role="tablist"|class="[^"]*\bonly-js\b[^"]*")[^>]*>([\s\S]*?)<\/div>/gi,
    )) {
      const label = stripTagsToPlainText(m[1]);
      if (label) controlLines.add(label);
    }
    // Every <button> except quote cards (.card) and inline glossary words (.word) is an HTML-only control.
    for (const m of html.matchAll(/<button\b([^>]*)>([\s\S]*?)<\/button>/gi)) {
      const [, doubleQuoted, singleQuoted] = m[1].match(/\bclass=(?:"([^"]*)"|'([^']*)')/i) ?? [];
      const classes = (doubleQuoted ?? singleQuoted ?? '').split(/\s+/);
      if (classes.includes('card') || classes.includes('word')) continue;
      const label = stripTagsToPlainText(m[2]);
      if (label) controlLines.add(label);
    }
    const { emptyFoldLabels, bareSummaryLabels } = collectEmptyDetailsLabels(html);
    for (const label of emptyFoldLabels) emptyFoldLines.add(label);
    for (const label of bareSummaryLabels) bareSummaryLines.add(label);

    for (const m of html.matchAll(/<a\b[^>]*href=(?:"#[^"]+"|'#[^']+')[^>]*>([\s\S]*?)<\/a>/gi)) {
      const label = stripTagsToPlainText(m[1]).replace(/\s*↗$/, '').trim();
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

  const lines = entry.markdown.split('\n');
  const violations: Violation[] = [];
  let currentSection = '#';
  let inSources = false;
  let inCodeFence = false;

  const isJoinedControlLine = (line: string): boolean => {
    if (controlLines.has(line)) return true;
    if (!line.includes(' · ')) return false;
    const parts = line.split(' · ').map((part) => part.trim());
    return parts.length >= 2 && parts.every((part) => controlLines.has(part));
  };

  for (let i = 0; i < lines.length; i += 1) {
    const trimmed = lines[i].trim();
    if (/^```/.test(trimmed)) {
      inCodeFence = !inCodeFence;
      continue;
    }
    if (inCodeFence || !trimmed) continue;
    if (trimmed.startsWith('## ')) {
      currentSection = trimmed;
      inSources = trimmed === '## Джерела';
      continue;
    }

    const label = trimmed.replace(/\*\*/g, '');
    if (isJoinedControlLine(label)) {
      let nextIdx = i + 1;
      while (nextIdx < lines.length && !lines[nextIdx].trim()) nextIdx += 1;
      const nextLine = lines[nextIdx]?.trim() ?? '';
      // A <figcaption> renders as **Name** directly above a blockquote (> ...); do not confuse
      // a quote attribution with an interactive button that happens to share the same text.
      if (/^\*\*[^*]+\*\*$/.test(trimmed) && nextLine.startsWith('> ')) {
        continue;
      }
      violations.push({
        slug: entry.slug,
        check: 'html-only-label-markdown',
        detail: `${currentSection} | control | ${trimmed}`,
      });
      continue;
    }

    if (emptyFoldLines.has(label)) {
      violations.push({
        slug: entry.slug,
        check: 'html-only-label-markdown',
        detail: `${currentSection} | empty-fold | ${trimmed}`,
      });
      continue;
    }

    if (bareSummaryLines.has(label)) {
      let nextIdx = i + 1;
      while (nextIdx < lines.length && !lines[nextIdx].trim()) nextIdx += 1;
      const nextLine = lines[nextIdx]?.trim() ?? '';
      const nextLabel = nextLine.replace(/\*\*/g, '');
      if (!nextLine || /^#{1,6}\s+/.test(nextLine) || bareSummaryLines.has(nextLabel)) {
        violations.push({
          slug: entry.slug,
          check: 'html-only-label-markdown',
          detail: `${currentSection} | empty-fold | ${trimmed}`,
        });
      }
      continue;
    }

    if (!inSources && danglingAnchorLines.has(trimmed)) {
      violations.push({
        slug: entry.slug,
        check: 'html-only-label-markdown',
        detail: `${currentSection} | dangling-anchor | ${trimmed}`,
      });
    }
  }

  return dedupeViolations(violations);
}

const htmlParseWindow = new Window();
afterAll(async () => {
  await htmlParseWindow.happyDOM.abort();
});

// --- Check 13: data-reveal button visible text missing before its controlled panel in Markdown ---
function collectHtmlSectionsForRevealCheck(story: Story): {
  location: string;
  html: string;
  baseHeadingLevel: number;
  keepStandaloneFragments: boolean;
}[] {
  return [
    ...(story.afterword
      ? [
          {
            location: `afterword.${story.afterword.id}`,
            html: story.afterword.body.join('\n'),
            baseHeadingLevel: 3,
            keepStandaloneFragments: false,
          },
        ]
      : []),
    {
      location: 'witness',
      html: story.witness.join('\n'),
      baseHeadingLevel: 3,
      keepStandaloneFragments: false,
    },
    {
      location: 'unknown',
      html: story.unknown,
      baseHeadingLevel: 3,
      keepStandaloneFragments: false,
    },
    {
      location: 'visit',
      html: story.visit.join('\n'),
      baseHeadingLevel: 3,
      keepStandaloneFragments: false,
    },
    ...(story.media?.length
      ? [
          {
            location: 'media',
            html: story.media.join('\n'),
            baseHeadingLevel: 3,
            keepStandaloneFragments: false,
          },
        ]
      : []),
    ...(story.reading?.length
      ? [
          {
            location: 'reading',
            html: story.reading.join('\n'),
            baseHeadingLevel: 3,
            keepStandaloneFragments: false,
          },
        ]
      : []),
    ...(story.sentenceNote?.length
      ? [
          {
            location: 'sentenceNote',
            html: story.sentenceNote.join('\n'),
            baseHeadingLevel: 3,
            keepStandaloneFragments: false,
          },
        ]
      : []),
    ...(story.next?.body?.length
      ? [
          {
            location: 'next.body',
            html: story.next.body.join('\n'),
            baseHeadingLevel: 3,
            keepStandaloneFragments: false,
          },
        ]
      : []),
    ...(story.exercises?.length
      ? [
          {
            location: 'exercises',
            html: story.exercises.join('\n'),
            baseHeadingLevel: 3,
            keepStandaloneFragments: false,
          },
        ]
      : []),
    ...(story.family.list?.length
      ? [
          {
            location: 'family.list',
            html: story.family.list.join('\n'),
            baseHeadingLevel: 3,
            keepStandaloneFragments: false,
          },
        ]
      : []),
    ...story.sources.map((source) => ({
      location: `sources.${source.id}`,
      html: source.body.join('\n'),
      baseHeadingLevel: 4,
      keepStandaloneFragments: true,
    })),
  ];
}

function detectRevealButtonsMissingInMarkdown(entry: LoadedBiography): Violation[] {
  const violations: Violation[] = [];
  const doc = htmlParseWindow.document;

  for (const section of collectHtmlSectionsForRevealCheck(entry.story)) {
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
            entry.markdown.includes(label) ||
            (escapedLabel !== label && entry.markdown.includes(escapedLabel));
          if (!hasLabel) {
            violations.push({
              slug: entry.slug,
              check: 'reveal-button-missing-markdown',
              detail: `${section.location}#${targetId} | ${label}`,
            });
          }
          continue;
        }

        const panelIndex = entry.markdown.indexOf(panelMd);
        if (panelIndex === -1) {
          violations.push({
            slug: entry.slug,
            check: 'reveal-button-missing-markdown',
            detail: `${section.location}#${targetId} | controlled panel missing in Markdown | ${label}`,
          });
          continue;
        }

        const beforePanel = entry.markdown.slice(0, panelIndex);
        const labelIndex = Math.max(
          beforePanel.lastIndexOf(label),
          escapedLabel !== label ? beforePanel.lastIndexOf(escapedLabel) : -1,
        );
        if (labelIndex === -1) {
          violations.push({
            slug: entry.slug,
            check: 'reveal-button-missing-markdown',
            detail: `${section.location}#${targetId} | ${label}`,
          });
        }
      }
    } finally {
      doc.body.innerHTML = '';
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
    case 'stale-transition-note':
      violations = entries.flatMap((entry) => detectStaleTransitionNotes(entry, entries));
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
  const updated = shrinkBaseline(existing, generated, process.env.ALLOW_BASELINE_BOOTSTRAP === '1');
  writeFileSync(BASELINE_PATH, formatBaselineJson(updated), 'utf8');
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

  it('catches transition notes naming a different life than the page «Далі» link across the series (defect class: bio_series_stale_transition_note)', () => {
    assertRatchetClean('stale-transition-note', seriesEntries, checkedInBaseline);
  });

  it('catches duplicate section headings within one page across the series (defect class: bio_series_duplicate_section_heading)', () => {
    assertRatchetClean('duplicate-section-heading', seriesEntries, checkedInBaseline);
  });

  it('catches biographies where every map stop is flagged approximate (>3 stops) without a recorded reason across the series (defect class: bio_series_all_stops_approximate)', () => {
    assertRatchetClean('all-stops-approximate', seriesEntries, checkedInBaseline);
  });

  it('catches HTML-only control, fold, or button labels left in the Markdown edition across the series (defect class: bio_series_html_only_label_markdown)', () => {
    assertRatchetClean('html-only-label-markdown', seriesEntries, checkedInBaseline);
  });

  it('catches data-reveal button prompts missing before their controlled panels in Markdown across the series (defect class: bio_series_reveal_button_missing_markdown)', () => {
    assertRatchetClean('reveal-button-missing-markdown', seriesEntries, checkedInBaseline);
  });
});

describe('synthetic defect detection, real-entry anchors, and ratchet mechanics', () => {
  const emptyBaseline: Baseline = {
    violations: [],
    stressExemptions: [],
    wikipediaReasons: [],
    approxStopsReasons: [],
  };

  it('passes all 13 checks on a clean synthetic biography entry (defect class: bio_series_false_positive_on_clean_entry)', () => {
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

  it('fails check 4 on bare note codes outside brackets (including internal source anchors) while allowing bracketed markers in Markdown (defect class: bio_series_bare_note_code_synthetic)', () => {
    const entry = makeCleanSyntheticEntry({
      witness: ['<p>Текст свідчення. <a href="#ref1">Дж3</a></p>'],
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
        '## Одне речення',
        'Р1 · Р2',
        '## Джерела',
        'У свідченні Дж3 згадано лист.',
      ].join('\n\n'),
    };
    const hits = detectBareNoteCodesInMarkdown(regressed);
    expect(hits.map((v) => v.detail)).toEqual([
      '## Звідки ми це знаємо | Дж3 | Текст свідчення. Дж3',
      '## Одне речення | Р1 · Р2',
      '## Джерела | Дж3 | У свідченні Дж3 згадано лист.',
    ]);
    expect(entry.markdown).toContain('Текст свідчення. [Дж3]');
    expect(entry.markdown).toContain('[Р1] · [Р2]');
    expect(entry.markdown).toContain('У свідченні [Дж3] згадано лист.');
    expect(detectBareNoteCodesInMarkdown(entry)).toEqual([]);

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
        detail: `sources.geo (Київ) | ${url}`,
      },
      {
        slug: 'synthetic-life',
        check: 'wikipedia-without-reason',
        detail: `world | ${url}`,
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
