import { createHash } from 'node:crypto';
import fs from 'node:fs';
import { z } from 'astro/zod';

export const A1_CARD_REVIEW_ENV = 'ATLAS_A1_CARD_REVIEW_PATH';
export const A1_CARD_REVIEW_SCHEMA_VERSION = 'atlas-a1-word-card-preview.v2';
export const VTS_SOURCE_ID = 'vts_busel_slovnyk_me';
export const VTS_NOT_CAPTURED = 'ВТС not captured';
export const LITERARY_SOURCE_ID = 'literary_corpus';
export const UKRLIB_URL = 'https://www.ukrlib.com.ua/';

export const SECTION_ORDER = [
  ['definition_uk', 'Meaning'],
  ['examples', 'Examples and citations'],
  ['pos', 'Part of speech'],
  ['gender', 'Gender'],
  ['aspect', 'Aspect'],
  ['paradigm', 'Forms'],
  ['synonyms', 'Synonyms'],
  ['antonyms', 'Antonyms'],
  ['phraseology', 'Idioms'],
  ['proverbs', 'Proverbs'],
  ['etymology', 'Etymology'],
  ['heritage', 'Pre-Soviet attestation'],
  ['gloss_en', 'English gloss, entry-level'],
  ['cefr', 'CEFR'],
  ['register', 'Register labels'],
  ['wiki_reference', 'References'],
] as const;

export type SectionField = (typeof SECTION_ORDER)[number][0];

const KNOWN_FIELDS = new Set<string>([
  'stress',
  'soviet_colonization_context',
  ...SECTION_ORDER.map(([field]) => field),
]);

const FIELD_TITLES = new Map<string, string>([
  ['stress', 'Stress'],
  ...SECTION_ORDER,
]);

const ACUTE = '\u0301';
const SHA256_RE = /^[a-f0-9]{64}$/;
const SAFE_CARD_ID_RE = /^[A-Za-z0-9][A-Za-z0-9_-]*$/;
const UNSAFE_SLUG_RE = /[/\\?#\u0000-\u001f\u007f]/;

export class A1CardReviewError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'A1CardReviewError';
  }
}

export type ReviewDisplayNode =
  | { kind: 'text'; text: string }
  | { kind: 'list'; items: ReviewDisplayNode[] };

export interface ReviewValueItem {
  field: string;
  sourceId: string;
  sourceLabel: string;
  locator: string;
  scope: 'entry' | 'source_sense' | 'source_group' | 'slot' | 'context';
  sourceKey: string | null;
  display: ReviewDisplayNode;
  safeUrl: string | null;
  isLiterary: boolean;
}

export interface ReviewSection {
  field: string;
  title: string;
  items: ReviewValueItem[];
}

export interface ReviewOccupationContextItem {
  sourceId: string;
  sourceLabel: string;
  locator: string;
  text: string;
  risk: number;
  ideologicalMarkers: string[];
}

export interface ReviewHold {
  reason: string;
  label: string;
  owner: string;
}

export interface ReviewSourceGap {
  source: string;
  admitted: number;
  reasons: Array<{ reason: string; count: number }>;
}

export interface ReviewHeldGapField {
  field: string;
  title: string;
  reasons: string[];
  sourcesSearched: ReviewSourceGap[];
}

export interface ReviewCardModel {
  cardId: string;
  lemma: string;
  heading: string;
  version: string;
  status: 'complete' | 'held';
  atlasSlug: string | null;
  atlasHref: string | null;
  holds: ReviewHold[];
  vtsNotCaptured: boolean;
  heldGapFields: ReviewHeldGapField[];
  sections: ReviewSection[];
  occupationContext: ReviewOccupationContextItem[];
  heldOnlyOnExamples: boolean;
}

export interface ReviewIndexCardSummary {
  cardId: string;
  href: string;
  lemma: string;
  heading: string;
  status: 'complete' | 'held';
  holdLabels: string[];
}

export interface ReviewIndexModel {
  total: number;
  completeCount: number;
  heldCount: number;
  complete: ReviewIndexCardSummary[];
  heldExamplesOnly: ReviewIndexCardSummary[];
  heldOther: ReviewIndexCardSummary[];
}

export interface LoadedA1CardReview {
  schemaVersion: typeof A1_CARD_REVIEW_SCHEMA_VERSION;
  paritySha256: string;
  inventorySha256: string;
  cards: ReviewCardModel[];
  index: ReviewIndexModel;
}

export type ReviewStaticPath = {
  params: { path: string | undefined };
  props:
    | { kind: 'index'; paritySha256: string; inventorySha256: string; index: ReviewIndexModel }
    | { kind: 'card'; paritySha256: string; inventorySha256: string; card: ReviewCardModel };
};

const nonemptyString = z.string().refine((v) => v.trim().length > 0, 'must be a non-empty string');

const entryValueSchema = z.object({
  field: nonemptyString,
  source_id: nonemptyString,
  source_label: nonemptyString,
  locator: nonemptyString,
  value: z.union([z.string(), z.array(z.unknown()), z.record(z.string(), z.unknown())]),
  scope: z.enum(['entry', 'source_sense', 'source_group', 'slot', 'context']),
  source_key: z.string().nullable().optional(),
});

const occupationContextValueSchema = z.object({
  text: nonemptyString,
  red_flag: z.boolean().optional(),
  sovietization_risk: z.number().int().nonnegative(),
  sovietization_keywords: z.string().optional(),
  ideological_markers: z.array(z.string()).optional(),
});

const holdSchema = z.object({
  reason: nonemptyString,
  owner: nonemptyString,
});

const gapSourceSchema = z.object({
  admitted: z.number().int().nonnegative(),
  reasons: z.record(z.string(), z.number().int().nonnegative()),
});

const gapLedgerRowSchema = z.object({
  outcome: z.enum(['filled', 'held']),
  reasons: z.array(z.string()),
  sources_searched: z.record(z.string(), gapSourceSchema),
});

const cardSchema = z.object({
  card_id: nonemptyString,
  lemma: nonemptyString,
  atlas_slug: z.string().nullable().optional(),
  status: z.enum(['complete', 'held']),
  version: nonemptyString,
  values: z.array(entryValueSchema),
  gap_ledger: z.record(z.string(), gapLedgerRowSchema).optional().default({}),
  holds: z.array(holdSchema),
});

const paritySchema = z.object({
  schema_version: nonemptyString,
  inventory_sha256: z.string().regex(SHA256_RE, 'inventory_sha256 must be a 64-character hex digest'),
  cards: z.array(cardSchema),
});

function formatZodIssue(error: z.ZodError): string {
  const first = error.issues[0];
  if (!first) return 'invalid parity payload';
  const loc = first.path.length > 0 ? `${first.path.join('.')}: ` : '';
  return `${loc}${first.message}`;
}

/**
 * Mirror `scripts/atlas/word_card_sources.py:stress_forms`:
 * expand multi-acute parts into one acute mark per reading while preserving order.
 */
export function stressForms(head: string): string[] {
  const parts = head.normalize('NFC').split(/([\s-]+)/);
  const options: string[][] = [];

  for (const part of parts) {
    const chars = Array.from(part);
    const positions: number[] = [];
    for (let i = 0; i < chars.length; i++) {
      if (chars[i] === ACUTE) positions.push(i);
    }
    if (positions.length <= 1) {
      options.push([part]);
      continue;
    }
    const plain = chars.filter((ch) => ch !== ACUTE);
    const variants: string[] = [];
    for (const keep of positions) {
      let lettersBefore = 0;
      for (let i = 0; i < keep; i++) {
        if (chars[i] !== ACUTE) lettersBefore++;
      }
      variants.push(
        plain.slice(0, lettersBefore).join('') + ACUTE + plain.slice(lettersBefore).join(''),
      );
    }
    options.push(variants);
  }

  let forms = [''];
  for (const choices of options) {
    const next: string[] = [];
    for (const prefix of forms) {
      for (const choice of choices) {
        next.push(prefix + choice);
      }
    }
    forms = next;
  }

  const seen = new Set<string>();
  const out: string[] = [];
  for (const form of forms) {
    if (!seen.has(form)) {
      seen.add(form);
      out.push(form);
    }
  }
  return out;
}

export function stressReadings(head: string): string {
  return stressForms(head).join(' / ');
}

export function safeHttpUrl(value: unknown): string | null {
  if (typeof value !== 'string') return null;
  const trimmed = value.trim();
  if (!trimmed) return null;
  try {
    const parsed = new URL(trimmed);
    if (parsed.protocol === 'http:' || parsed.protocol === 'https:') {
      return parsed.href;
    }
    return null;
  } catch {
    return null;
  }
}

/**
 * Mirror `scripts/atlas/a1_card_projection.py:render_value` as a safe data tree
 * (rendered through Astro text interpolation with zero raw HTML injection).
 */
export function buildDisplayNode(value: unknown): ReviewDisplayNode {
  if (typeof value === 'string') {
    return { kind: 'text', text: value };
  }
  if (Array.isArray(value)) {
    return { kind: 'list', items: value.map((item) => buildDisplayNode(item)) };
  }
  if (value !== null && typeof value === 'object') {
    const record = value as Record<string, unknown>;
    if (Object.hasOwn(record, 'rows')) {
      return buildDisplayNode(record.rows);
    }
    if (Object.hasOwn(record, 'left') && Object.hasOwn(record, 'right')) {
      return buildDisplayNode([record.left, record.right]);
    }
    if (Object.hasOwn(record, 'text')) {
      return buildDisplayNode(record.text);
    }
    return buildDisplayNode(Object.values(record));
  }
  return { kind: 'text', text: String(value) };
}

function formatHoldLabel(reason: string): string {
  return reason.replaceAll('_', ' ');
}

function formatFieldTitle(field: string): string {
  return FIELD_TITLES.get(field) ?? field.replaceAll('_', ' ');
}

function validateAtlasSlug(cardId: string, slug: string | null | undefined): string | null {
  if (slug == null) return null;
  if (slug.trim().length === 0 || slug === '.' || slug === '..' || UNSAFE_SLUG_RE.test(slug)) {
    throw new A1CardReviewError(`Invalid atlas_slug on card ${cardId}`);
  }
  return slug;
}

export function parseA1CardReviewBytes(bytes: Buffer): LoadedA1CardReview {
  const paritySha256 = createHash('sha256').update(bytes).digest('hex');

  let decoded: string;
  try {
    decoded = new TextDecoder('utf-8', { fatal: true }).decode(bytes);
  } catch {
    throw new A1CardReviewError('ATLAS_A1_CARD_REVIEW_PATH is not valid UTF-8');
  }

  let parsedJson: unknown;
  try {
    parsedJson = JSON.parse(decoded);
  } catch (err) {
    const detail = err instanceof Error ? err.message : 'parse error';
    throw new A1CardReviewError(`Invalid JSON in ATLAS_A1_CARD_REVIEW_PATH: ${detail}`);
  }

  if (parsedJson !== null && typeof parsedJson === 'object' && !Array.isArray(parsedJson)) {
    const rawVersion = (parsedJson as Record<string, unknown>).schema_version;
    if (rawVersion !== A1_CARD_REVIEW_SCHEMA_VERSION) {
      throw new A1CardReviewError(
        `Unsupported schema_version "${String(rawVersion)}" (expected "${A1_CARD_REVIEW_SCHEMA_VERSION}")`,
      );
    }
  }

  const parsed = paritySchema.safeParse(parsedJson);
  if (!parsed.success) {
    throw new A1CardReviewError(`Invalid parity payload: ${formatZodIssue(parsed.error)}`);
  }

  const seenCardIds = new Set<string>();
  const cards: ReviewCardModel[] = [];

  for (const rawCard of parsed.data.cards) {
    const cardId = rawCard.card_id;
    if (!SAFE_CARD_ID_RE.test(cardId)) {
      throw new A1CardReviewError(`Invalid card_id "${cardId}"`);
    }
    if (seenCardIds.has(cardId)) {
      throw new A1CardReviewError(`Duplicate card_id "${cardId}"`);
    }
    seenCardIds.add(cardId);

    if (rawCard.status === 'complete' && rawCard.holds.length > 0) {
      throw new A1CardReviewError(`Card "${cardId}" is marked complete but has holds`);
    }
    if (rawCard.status === 'held' && rawCard.holds.length === 0) {
      throw new A1CardReviewError(`Card "${cardId}" is marked held but has no hold reasons`);
    }

    const atlasSlug = validateAtlasSlug(cardId, rawCard.atlas_slug);
    const byField = new Map<string, ReviewValueItem[]>();
    const occupationContext: ReviewOccupationContextItem[] = [];
    let firstStressHeading: string | null = null;

    for (const rawValue of rawCard.values) {
      if (!KNOWN_FIELDS.has(rawValue.field)) {
        throw new A1CardReviewError(
          `Unknown card field "${rawValue.field}" on card "${cardId}"`,
        );
      }

      if (rawValue.scope === 'slot' && (!rawValue.source_key || rawValue.source_key.trim().length === 0)) {
        throw new A1CardReviewError(
          `Slot value for field "${rawValue.field}" on card "${cardId}" is missing source_key`,
        );
      }

      if (rawValue.field === 'soviet_colonization_context') {
        if (rawValue.scope !== 'context') {
          throw new A1CardReviewError(
            `Occupation context on card "${cardId}" must have scope "context"`,
          );
        }
        const ctxParsed = occupationContextValueSchema.safeParse(rawValue.value);
        if (!ctxParsed.success) {
          throw new A1CardReviewError(
            `Malformed occupation context on card "${cardId}": ${formatZodIssue(ctxParsed.error)}`,
          );
        }
        const markers =
          ctxParsed.data.ideological_markers ??
          (ctxParsed.data.sovietization_keywords ?? '')
            .split(',')
            .map((m) => m.trim())
            .filter(Boolean);
        occupationContext.push({
          sourceId: rawValue.source_id,
          sourceLabel: rawValue.source_label,
          locator: rawValue.locator,
          text: ctxParsed.data.text,
          risk: ctxParsed.data.sovietization_risk,
          ideologicalMarkers: markers,
        });
        continue;
      }

      if (rawValue.scope === 'context') {
        throw new A1CardReviewError(
          `Unexpected context-scoped field "${rawValue.field}" on card "${cardId}"`,
        );
      }

      if (rawValue.field === 'stress') {
        if (typeof rawValue.value !== 'string' || rawValue.value.trim().length === 0) {
          throw new A1CardReviewError(`Malformed stress value on card "${cardId}"`);
        }
        const formatted = stressReadings(rawValue.value);
        if (firstStressHeading === null) {
          firstStressHeading = formatted;
        }
        const list = byField.get('stress') ?? [];
        list.push({
          field: 'stress',
          sourceId: rawValue.source_id,
          sourceLabel: rawValue.source_label,
          locator: rawValue.locator,
          scope: rawValue.scope,
          sourceKey: rawValue.source_key ?? null,
          display: { kind: 'text', text: formatted },
          safeUrl: null,
          isLiterary: false,
        });
        byField.set('stress', list);
        continue;
      }

      const list = byField.get(rawValue.field) ?? [];
      list.push({
        field: rawValue.field,
        sourceId: rawValue.source_id,
        sourceLabel: rawValue.source_label,
        locator: rawValue.locator,
        scope: rawValue.scope,
        sourceKey: rawValue.source_key ?? null,
        display: buildDisplayNode(rawValue.value),
        safeUrl: rawValue.field === 'wiki_reference' ? safeHttpUrl(rawValue.value) : null,
        isLiterary: rawValue.source_id === LITERARY_SOURCE_ID,
      });
      byField.set(rawValue.field, list);
    }

    const sections: ReviewSection[] = [];
    const stressItems = byField.get('stress');
    if (stressItems && stressItems.length > 0) {
      sections.push({ field: 'stress', title: 'Stress', items: stressItems });
    }
    for (const [field, title] of SECTION_ORDER) {
      const items = byField.get(field);
      if (items && items.length > 0) {
        sections.push({ field, title, items });
      }
    }

    const holds: ReviewHold[] = rawCard.holds.map((hold) => ({
      reason: hold.reason,
      label: formatHoldLabel(hold.reason),
      owner: hold.owner,
    }));

    const gapLedger = rawCard.gap_ledger;
    const defGap = Object.hasOwn(gapLedger, 'definition_uk') ? gapLedger.definition_uk : undefined;
    const vtsReasons =
      defGap && Object.hasOwn(defGap.sources_searched, VTS_SOURCE_ID)
        ? defGap.sources_searched[VTS_SOURCE_ID]?.reasons
        : undefined;
    const vtsNotCaptured = Boolean(
      defGap?.outcome === 'held' &&
        vtsReasons &&
        Object.hasOwn(vtsReasons, VTS_NOT_CAPTURED) &&
        (vtsReasons[VTS_NOT_CAPTURED] ?? 0) > 0,
    );

    const heldGapFields: ReviewHeldGapField[] = [];
    for (const [field, row] of Object.entries(gapLedger)) {
      if (row.outcome !== 'held') continue;
      heldGapFields.push({
        field,
        title: formatFieldTitle(field),
        reasons: row.reasons,
        sourcesSearched: Object.entries(row.sources_searched).map(([source, info]) => ({
          source,
          admitted: info.admitted,
          reasons: Object.entries(info.reasons).map(([reason, count]) => ({ reason, count })),
        })),
      });
    }

    const heldLedgerFields = heldGapFields.map((entry) => entry.field);
    const heldOnlyOnExamples =
      rawCard.status === 'held' &&
      heldLedgerFields.length === 1 &&
      heldLedgerFields[0] === 'examples' &&
      rawCard.holds.every((hold) => hold.reason === 'required_examples');

    cards.push({
      cardId,
      lemma: rawCard.lemma,
      heading: firstStressHeading ?? rawCard.lemma,
      version: rawCard.version,
      status: rawCard.status,
      atlasSlug,
      atlasHref: atlasSlug ? `/lexicon/${encodeURIComponent(atlasSlug)}/` : null,
      holds,
      vtsNotCaptured,
      heldGapFields,
      sections,
      occupationContext,
      heldOnlyOnExamples,
    });
  }

  const toSummary = (card: ReviewCardModel): ReviewIndexCardSummary => ({
    cardId: card.cardId,
    href: `/lexicon-review/a1/${card.cardId}/`,
    lemma: card.lemma,
    heading: card.heading,
    status: card.status,
    holdLabels: card.holds.map((h) => h.reason.replace(/^required_/, '').replaceAll('_', ' ')),
  });

  const complete = cards.filter((c) => c.status === 'complete').map(toSummary);
  const heldExamplesOnly = cards.filter((c) => c.status === 'held' && c.heldOnlyOnExamples).map(toSummary);
  const heldOther = cards.filter((c) => c.status === 'held' && !c.heldOnlyOnExamples).map(toSummary);

  return {
    schemaVersion: A1_CARD_REVIEW_SCHEMA_VERSION,
    paritySha256,
    inventorySha256: parsed.data.inventory_sha256,
    cards,
    index: {
      total: cards.length,
      completeCount: complete.length,
      heldCount: heldExamplesOnly.length + heldOther.length,
      complete,
      heldExamplesOnly,
      heldOther,
    },
  };
}

export function loadA1CardReview(filePath?: string): LoadedA1CardReview | null {
  const configured = filePath ?? process.env[A1_CARD_REVIEW_ENV];
  if (configured === undefined || configured === '') {
    return null;
  }
  if (configured.trim().length === 0) {
    throw new A1CardReviewError(`${A1_CARD_REVIEW_ENV} is blank`);
  }

  let bytes: Buffer;
  try {
    bytes = fs.readFileSync(configured);
  } catch (err) {
    const code =
      err && typeof err === 'object' && 'code' in err ? String((err as { code: unknown }).code) : 'read error';
    throw new A1CardReviewError(`Cannot read ${A1_CARD_REVIEW_ENV} (${code})`);
  }

  return parseA1CardReviewBytes(bytes);
}

export function a1CardReviewStaticPaths(filePath?: string): ReviewStaticPath[] {
  const loaded = loadA1CardReview(filePath);
  if (!loaded) return [];

  return [
    {
      params: { path: undefined },
      props: {
        kind: 'index',
        paritySha256: loaded.paritySha256,
        inventorySha256: loaded.inventorySha256,
        index: loaded.index,
      },
    },
    ...loaded.cards.map(
      (card): ReviewStaticPath => ({
        params: { path: card.cardId },
        props: {
          kind: 'card',
          paritySha256: loaded.paritySha256,
          inventorySha256: loaded.inventorySha256,
          card,
        },
      }),
    ),
  ];
}
