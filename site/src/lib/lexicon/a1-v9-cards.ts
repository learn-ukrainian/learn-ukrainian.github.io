/**
 * Loader and fail-closed source validator for rebuilt A1 v9 word cards
 * served at `/lexicon/a1/<slug>/`.
 */

import rawSiteCards from '../../../../data/datasets/word-cards/a1-v9/site-cards.json';

export const A1_V9_SITE_CARDS_SCHEMA = 'a1-v9-site-cards.v1';
export const A1_V9_ROUTE_PREFIX = '/lexicon/a1/';

const ALLOWED_DICTIONARY_TABLES = new Set([
  'sum20_articles',
  'sum20_mirror_articles',
  'slovnyk_me_entries',
]);
const SHA256_RE = /^[0-9a-f]{64}$/;

export class A1V9SiteCardError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'A1V9SiteCardError';
  }
}

export interface A1V9FormItem {
  plain: string;
  display: string;
  origin: 'vesum' | 'synthesized';
  stress_state: string;
  stress_evidence: string[];
  vesum_form_id?: number;
  rule?: string;
  condition?: string;
}

export interface A1V9TableCell {
  state: 'attested' | 'synthesized' | 'absent' | 'empty';
  forms: A1V9FormItem[];
}

export interface A1V9TableRow {
  label: string;
  cells: A1V9TableCell[];
}

export interface A1V9ParadigmTable {
  key: string;
  title: string;
  group: 'core' | 'advanced';
  headers: string[];
  rows: A1V9TableRow[];
}

export interface A1V9Example {
  text: string;
  sense_id: string;
  source_label: string;
  attribution: string;
  passage: {
    table: string;
    id: number;
    chunk_id: string;
    source_file: string;
    span: [number, number];
    chunk_sha256: string;
  };
  value_sha256: string;
  review: {
    id: string;
    reviewer_model: string;
    verdict: string;
  };
}

export interface A1V9OtherSense {
  sense_id: string;
  number: number | string | null;
  qualifier: string;
  definition: string;
  definition_locator: string;
}

export interface A1V9SiteCard {
  card_id: string;
  slug: string;
  headword: string;
  display_headword: string;
  cefr: string;
  lesson: number | null;
  grammar: {
    pos: string | null;
    pos_label: string | null;
    aspect: string | null;
    aspect_label: string | null;
    conjugation: string[];
    gender: string | null;
    gender_label: string | null;
    animacy: string | null;
  };
  stress: {
    state: string;
    readings: Array<{ reading: string; evidence: string[] }>;
    source_label: string;
  };
  meaning: {
    sense_id: string;
    number: number | string | null;
    qualifier: string;
    government: string;
    definition: string;
    definition_locator: string;
    definition_sha256: string;
    source: {
      table: string;
      label: string;
      id: number;
      sha256: string;
      partition: string;
    };
    other_senses: A1V9OtherSense[];
  };
  examples: A1V9Example[];
  forms: {
    profile: string;
    vesum_entry_ids: number[];
    vesum_citation: [number, string];
    tables: A1V9ParadigmTable[];
  };
  provenance: {
    vesum_entry_ids: number[];
    vesum_citation: [number, string];
    ulif_entries: Array<{
      ulif_entry_id: number;
      headword: string;
      label: string;
      sha256: string;
    }>;
    dictionary: {
      table: string;
      label: string;
      id: number;
      sha256: string;
      partition: string;
    };
    meaning_form_link_sha256: string;
    decision: {
      source_file: string;
      file_sha256: string;
      picked_by: { model: string; family: string; task: string };
      approved_by: { model: string; family: string; task: string };
    };
  };
}

export interface A1V9SiteCardsDoc {
  schema: string;
  decisions_dir: string;
  decision_files: string[];
  cards: A1V9SiteCard[];
}

function assertCondition(condition: unknown, reason: string): asserts condition {
  if (!condition) {
    throw new A1V9SiteCardError(reason);
  }
}

function isNonEmptyString(value: unknown): value is string {
  return typeof value === 'string' && value.trim().length > 0;
}

function isPositiveInt(value: unknown): value is number {
  return typeof value === 'number' && Number.isInteger(value) && value > 0;
}

function isSha256(value: unknown): value is string {
  return typeof value === 'string' && SHA256_RE.test(value);
}

/** Validate that one exported A1 v9 card retains verified sources for every field. */
export function validateA1V9SiteCard(raw: unknown): A1V9SiteCard {
  assertCondition(raw !== null && typeof raw === 'object', 'card_malformed');
  const card = raw as A1V9SiteCard;

  assertCondition(isNonEmptyString(card.card_id), 'card_id_missing');
  assertCondition(isNonEmptyString(card.slug), 'slug_missing');
  assertCondition(isNonEmptyString(card.headword), 'headword_missing');
  assertCondition(isNonEmptyString(card.display_headword), 'display_headword_missing');

  // Stress source
  assertCondition(card.stress && typeof card.stress === 'object', 'stress_source_missing');
  assertCondition(isNonEmptyString(card.stress.source_label), 'stress_source_missing');
  if (card.stress.state !== 'none') {
    assertCondition(
      card.stress.state === 'marked' && Array.isArray(card.stress.readings) && card.stress.readings.length > 0,
      'stress_source_missing',
    );
    for (const reading of card.stress.readings) {
      assertCondition(
        isNonEmptyString(reading?.reading) &&
          Array.isArray(reading?.evidence) &&
          reading.evidence.length > 0 &&
          reading.evidence.every(isNonEmptyString),
        'stress_source_missing',
      );
    }
  }

  // Meaning and named dictionary source (#14025)
  const meaning = card.meaning;
  assertCondition(meaning && typeof meaning === 'object', 'meaning_source_missing');
  assertCondition(isNonEmptyString(meaning.sense_id), 'meaning_sense_missing');
  assertCondition(isNonEmptyString(meaning.definition), 'meaning_sense_missing');
  assertCondition(isNonEmptyString(meaning.definition_locator), 'meaning_locator_missing');
  assertCondition(isSha256(meaning.definition_sha256), 'meaning_source_missing');
  assertCondition(
    meaning.source &&
      ALLOWED_DICTIONARY_TABLES.has(meaning.source.table) &&
      isNonEmptyString(meaning.source.label) &&
      isPositiveInt(meaning.source.id) &&
      isSha256(meaning.source.sha256),
    'meaning_source_missing',
  );

  // Example provenance and independent approval
  assertCondition(Array.isArray(card.examples) && card.examples.length > 0, 'example_source_missing');
  for (const ex of card.examples) {
    assertCondition(
      isNonEmptyString(ex?.text) &&
        isNonEmptyString(ex?.source_label) &&
        isNonEmptyString(ex?.attribution) &&
        isSha256(ex?.value_sha256),
      'example_source_missing',
    );
    assertCondition(
      ex.passage &&
        isNonEmptyString(ex.passage.table) &&
        isPositiveInt(ex.passage.id) &&
        Array.isArray(ex.passage.span) &&
        ex.passage.span.length === 2 &&
        typeof ex.passage.span[0] === 'number' &&
        typeof ex.passage.span[1] === 'number' &&
        ex.passage.span[1] > ex.passage.span[0] &&
        isSha256(ex.passage.chunk_sha256),
      'example_provenance_missing',
    );
    assertCondition(
      ex.review &&
        ex.review.verdict === 'APPROVE' &&
        isNonEmptyString(ex.review.reviewer_model) &&
        isNonEmptyString(ex.review.id),
      'example_review_missing',
    );
  }

  // VESUM forms and per-form stress sources
  const forms = card.forms;
  assertCondition(forms && typeof forms === 'object', 'forms_source_missing');
  assertCondition(
    Array.isArray(forms.vesum_entry_ids) &&
      forms.vesum_entry_ids.length > 0 &&
      forms.vesum_entry_ids.every(isPositiveInt),
    'vesum_source_missing',
  );
  assertCondition(
    Array.isArray(forms.vesum_citation) &&
      forms.vesum_citation.length === 2 &&
      isPositiveInt(forms.vesum_citation[0]) &&
      isNonEmptyString(forms.vesum_citation[1]),
    'vesum_source_missing',
  );
  assertCondition(Array.isArray(forms.tables), 'forms_source_missing');
  let attestedForms = 0;
  for (const table of forms.tables) {
    assertCondition(
      isNonEmptyString(table?.key) && isNonEmptyString(table?.title) && Array.isArray(table?.rows),
      'forms_source_missing',
    );
    for (const row of table.rows) {
      assertCondition(isNonEmptyString(row?.label) && Array.isArray(row?.cells), 'forms_source_missing');
      for (const cell of row.cells) {
        if (cell.state === 'empty' || cell.state === 'absent') continue;
        assertCondition(
          (cell.state === 'attested' || cell.state === 'synthesized') &&
            Array.isArray(cell.forms) &&
            cell.forms.length > 0,
          'forms_source_missing',
        );
        for (const item of cell.forms) {
          assertCondition(isNonEmptyString(item?.plain) && isNonEmptyString(item?.display), 'forms_source_missing');
          if (cell.state === 'attested') {
            attestedForms += 1;
            assertCondition(item.origin === 'vesum' && isPositiveInt(item.vesum_form_id), 'forms_source_missing');
          } else {
            assertCondition(item.origin === 'synthesized' && isNonEmptyString(item.rule), 'forms_source_missing');
          }
          if (item.stress_state !== 'none') {
            assertCondition(
              item.stress_state === 'marked' &&
                Array.isArray(item.stress_evidence) &&
                item.stress_evidence.length > 0 &&
                item.stress_evidence.every(isNonEmptyString),
              'form_stress_source_missing',
            );
          }
        }
      }
    }
  }
  if (forms.profile === 'verb_paired' || forms.profile === 'nominal') {
    assertCondition(attestedForms > 0, 'forms_source_missing');
  }

  // Provenance: ULIF + cross-family decision
  const prov = card.provenance;
  assertCondition(prov && typeof prov === 'object', 'provenance_missing');
  assertCondition(
    Array.isArray(prov.ulif_entries) &&
      prov.ulif_entries.length > 0 &&
      prov.ulif_entries.every(
        (u) => isPositiveInt(u?.ulif_entry_id) && isNonEmptyString(u?.headword) && isSha256(u?.sha256),
      ),
    'ulif_source_missing',
  );
  assertCondition(isSha256(prov.meaning_form_link_sha256), 'provenance_missing');
  assertCondition(
    prov.decision &&
      isNonEmptyString(prov.decision.source_file) &&
      isSha256(prov.decision.file_sha256) &&
      isNonEmptyString(prov.decision.picked_by?.model) &&
      isNonEmptyString(prov.decision.picked_by?.family) &&
      isNonEmptyString(prov.decision.approved_by?.model) &&
      isNonEmptyString(prov.decision.approved_by?.family) &&
      prov.decision.picked_by.family !== prov.decision.approved_by.family,
    'decision_provenance_missing',
  );

  return card;
}

/** Validate and load an `a1-v9-site-cards.v1` document. */
export function loadA1V9SiteCards(rawDoc: unknown = rawSiteCards): A1V9SiteCard[] {
  assertCondition(rawDoc !== null && typeof rawDoc === 'object', 'site_cards_doc_malformed');
  const doc = rawDoc as A1V9SiteCardsDoc;
  assertCondition(doc.schema === A1_V9_SITE_CARDS_SCHEMA, 'site_cards_schema_mismatch');
  assertCondition(Array.isArray(doc.cards) && doc.cards.length > 0, 'site_cards_empty');

  const seenSlugs = new Set<string>();
  const cards = doc.cards.map((raw) => {
    const card = validateA1V9SiteCard(raw);
    assertCondition(!seenSlugs.has(card.slug), `duplicate_site_slug:${card.slug}`);
    seenSlugs.add(card.slug);
    return card;
  });
  return cards;
}

export function a1V9StaticPaths(rawDoc: unknown = rawSiteCards) {
  return loadA1V9SiteCards(rawDoc).map((card) => ({
    params: { slug: card.slug },
    props: { card },
  }));
}
