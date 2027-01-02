/**
 * Loader and fail-closed source validator for rebuilt A1 v9 word cards
 * served at `/lexicon/a1/<slug>/`, one page for each spelling (identity.md §0).
 */

import rawSiteCards from '../../data/a1-v9-word-cards.json';

/** The export writes this file only when it was given the idiom build. Without it no card may name an idiom. */
const [rawIdioms] = Object.values(
  import.meta.glob<unknown>('../../data/a1-v9-word-idioms.json', { eager: true, import: 'default' }),
);

export const A1_V9_SITE_CARDS_SCHEMA = 'a1-v9-site-cards.v1';
export const A1_V9_SITE_IDIOMS_SCHEMA = 'a1-v9-site-idioms.v1';
/** A card may have hundreds of idioms, an idiom a hundred variants: the page shows the first ones and the number. */
const IDIOMS_SHOWN = 10;
const VARIANTS_SHOWN = 10;
const TATOEBA_LICENSE = 'CC BY 2.0 FR';
export const A1_V9_ROUTE_PREFIX = '/lexicon/a1/';

const ALLOWED_DICTIONARY_TABLES = new Set([
  'sum20_articles',
  'sum20_mirror_articles',
  'slovnyk_me_entries',
]);
/** ULIF does not print this slot: an optional form is shown unmarked with a note, a required one is refused. */
export const A1_V9_STRESS_NOT_ATTESTED = 'unresolved:ulif_slot_omitted';
const SHA256_RE = /^[0-9a-f]{64}$/;
const SENSE_ID_RE = /^ws_[0-9a-hjkmnp-tv-z]{12}$/;

export class A1V9SiteCardError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'A1V9SiteCardError';
  }
}

export interface A1V9FormItem {
  plain: string;
  display: string;
  origin: 'vesum' | 'synthesized' | 'ulif';
  stress_state: string;
  stress_evidence: string[];
  vesum_form_id?: number;
  /** The row of the bound ULIF table, for a form that VESUM does not have at this entry. */
  ulif_form_id?: number;
  rule?: string;
  condition?: string;
}

export interface A1V9TableCell {
  state: 'attested' | 'synthesized' | 'absent' | 'empty';
  forms: A1V9FormItem[];
  /** Exported only for a cell that holds a form without an attested stress. */
  obligation?: string;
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

/** The one harder word of a sentence, with its dictionary meaning. */
export interface A1V9MarkedWord {
  word: string;
  /** The sentence in pieces: every second piece is the marked word. */
  text_parts: string[];
  gloss: {
    lemma: string;
    definition: string;
    definition_locator: string;
    source_label: string;
    /** The note («див. …») of an article that only points to `target`, the word that `definition` explains. */
    pointer?: { text: string; target: string; source_label: string };
  };
}

export interface A1V9SenseIdentity {
  sense_id: string | null;
  reason: string | null;
  parent_sense_id: string | null;
  article: {
    table: string;
    id: number;
    sha256: string;
  };
  partition: string;
  locator: string;
  definition_sha256: string;
}

export interface A1V9Example {
  text: string;
  above_level?: A1V9MarkedWord;
  /** Only for a sentence from Tatoeba. Its number is `passage.id`. */
  tatoeba?: { contributor: string; license: string };
  sense_id: string;
  canonical_sense_id: string | null;
  sense_identity: A1V9SenseIdentity;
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
  canonical_sense_id: string | null;
  sense_identity: A1V9SenseIdentity;
  number: number | string | null;
  qualifier: string;
  definition: string;
  definition_locator: string;
}

/** One meaning that a printed definition points to («Присл. до холо́дний 1–3»), as its own article prints it. */
export interface A1V9MeaningReference {
  target: string;
  /** The word that is printed, where its own article only points on to `target`. */
  via?: string;
  number: number | null;
  /** How many shades (1.1, 1.2) the article puts under this meaning; the card names them, the page does not. */
  shades: number;
  definition: string;
  definition_locator: string;
  definition_sha256: string;
  source: { table: string; label: string; id: number };
}

export interface A1V9SiteCard {
  card_id: string;
  slug: string;
  headword: string;
  display_headword: string;
  lesson: number | null;
  /** A proper name has no meaning, no example and no decision, but the kind of name: a VESUM tag and a ULIF note. */
  card_kind?: 'name';
  name_kind?: { label: string; source: string; note?: string; note_source?: string };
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
  meaning?: {
    sense_id: string;
    canonical_sense_id: string | null;
    sense_identity: A1V9SenseIdentity;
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
    /** Every meaning that the definition names, in print order. */
    references?: A1V9MeaningReference[];
  };
  examples?: A1V9Example[];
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
    dictionary?: {
      table: string;
      label: string;
      id: number;
      sha256: string;
      partition: string;
    };
    meaning_form_link_sha256: string;
    decision?: {
      source_file: string;
      file_sha256: string;
      picked_by: { model: string; family: string; task: string };
      approved_by: { model: string; family: string; task: string };
    };
  };
  /** Keys into the idioms document, the most used first, each with the ULIF entry that links it. */
  idioms?: Array<{ key: string; entry: string }>;
}

/** One idiom: every variant to which its dictionary gives the same article. Stored once however many cards name it. */
export interface A1V9Idiom {
  /** The most used first, each with the ULIF entries of the cards it belongs to. */
  variants: Array<{ text: string; entries: string[] }>;
  articles: Array<{ note: string; senses: Array<{ number: number | null; note: string; text: string }> }>;
  /** «вульг.», «лайл.» or «грубо», where the dictionary prints it. Such an idiom is counted but not shown. */
  marks: string[];
  source: string;
}

export interface A1V9IdiomsDoc {
  schema: string;
  sources: Record<string, { label: string; citation: string }>;
  idioms: Record<string, A1V9Idiom>;
}

export interface A1V9CardIdioms {
  total: number;
  shown: Array<
    Omit<A1V9Idiom, 'source' | 'variants'> & {
      key: string;
      /** The first variants that belong to this card, and how many there are. */
      variants: string[];
      variantTotal: number;
      source: { label: string; citation: string };
    }
  >;
}

export interface A1V9SiteCardsDoc {
  schema: string;
  decisions_dir: string;
  decision_files: string[];
  cards: A1V9SiteCard[];
  linked_forms?: A1V9LinkedForm[];
  /** Decided cards that lack a source. They have no page; the list is for the people who repair them. */
  refused?: Array<{ card_id: string; word: string; reason: string }>;
}

/** An inflected form that shares its spelling with another entry. It is an alias, never a card. */
export interface A1V9LinkedForm {
  card_id: string;
  slug: string;
  word: string;
  target_card_id: string;
}

/** Everything that is written the same way: one page, one section for each card. */
export interface A1V9SpellingPage {
  slug: string;
  cards: A1V9SiteCard[];
  linkedForms: Array<{ word: string; target: A1V9SiteCard }>;
  /** By card ID, only for cards with an idiom to show. */
  idioms: Record<string, A1V9CardIdioms>;
}

export const a1V9EntryAnchor = (card: A1V9SiteCard) => `entry-${card.card_id}`;
export const a1V9EntryPath = (card: A1V9SiteCard) =>
  `${A1_V9_ROUTE_PREFIX}${card.slug}/#${a1V9EntryAnchor(card)}`;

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

/** A form after a preposition («до ме́не»), as ULIF prints it beside the bare form. */
export const isA1V9PrepositionalForm = (item: A1V9FormItem) =>
  item.origin === 'synthesized' && item.rule === 'ulif_prepositional_variant' && isNonEmptyString(item.condition);

/** A form that only ULIF prints at this entry («лю́ті»): it names its row, and its stress comes from that row. */
export const isA1V9UlifForm = (item: A1V9FormItem) =>
  item.origin === 'ulif' &&
  isPositiveInt(item.ulif_form_id) &&
  item.stress_evidence.every((row) => row === `ulif_forms:${item.ulif_form_id}`);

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

  if (card.card_kind === 'name') {
    const kind = card.name_kind;
    assertCondition(isNonEmptyString(kind?.label) && isNonEmptyString(kind.source), 'name_kind_source_missing');
    assertCondition(
      kind.note === undefined || (isNonEmptyString(kind.note) && isNonEmptyString(kind.note_source)),
      'name_note_source_missing',
    );
  } else {
    validateMeaningAndExamples(card);
  }
  validateFormsAndProvenance(card);
  return card;
}

function validateSenseIdentity(
  canonicalSenseId: unknown,
  identity: unknown,
  expectedLocator: string,
  seenWs: Set<string>,
): A1V9SenseIdentity {
  assertCondition(identity !== null && typeof identity === 'object', 'sense_identity_missing');
  const ident = identity as A1V9SenseIdentity;
  const ws = ident.sense_id;
  const reason = ident.reason;
  if (ws !== null) {
    assertCondition(typeof ws === 'string' && SENSE_ID_RE.test(ws) && reason === null, 'sense_identity_invalid');
    assertCondition(!seenWs.has(ws), 'sense_identity_duplicate');
    seenWs.add(ws);
  } else {
    assertCondition(isNonEmptyString(reason), 'sense_identity_invalid');
  }
  assertCondition(canonicalSenseId === ws, 'sense_identity_mismatch');
  assertCondition(
    ident.parent_sense_id === null ||
      (ws !== null &&
        typeof ident.parent_sense_id === 'string' &&
        SENSE_ID_RE.test(ident.parent_sense_id) &&
        ident.parent_sense_id !== ws),
    'sense_identity_invalid',
  );
  assertCondition(
    ident.article &&
      ALLOWED_DICTIONARY_TABLES.has(ident.article.table) &&
      isPositiveInt(ident.article.id) &&
      isSha256(ident.article.sha256),
    'sense_identity_article_missing',
  );
  assertCondition(isNonEmptyString(ident.partition), 'sense_identity_missing');
  assertCondition(
    isNonEmptyString(ident.locator) &&
      ident.locator === expectedLocator &&
      ident.locator.startsWith(`${ident.article.table}:${ident.article.id} [`) &&
      isSha256(ident.definition_sha256),
    'sense_identity_mismatch',
  );
  return ident;
}

function sameSenseIdentity(a: A1V9SenseIdentity, b: A1V9SenseIdentity): boolean {
  return (
    a.sense_id === b.sense_id &&
    a.reason === b.reason &&
    a.parent_sense_id === b.parent_sense_id &&
    a.partition === b.partition &&
    a.locator === b.locator &&
    a.definition_sha256 === b.definition_sha256 &&
    a.article?.table === b.article.table &&
    a.article?.id === b.article.id &&
    a.article?.sha256 === b.article.sha256
  );
}

function validateMeaningAndExamples(card: A1V9SiteCard): void {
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
  const seenWs = new Set<string>();
  const primaryIdentity = validateSenseIdentity(
    meaning.canonical_sense_id,
    meaning.sense_identity,
    meaning.definition_locator,
    seenWs,
  );
  assertCondition(Array.isArray(meaning.other_senses), 'meaning_sense_missing');
  for (const other of meaning.other_senses) {
    assertCondition(
      other && typeof other === 'object' && isNonEmptyString(other.sense_id) && isNonEmptyString(other.definition),
      'meaning_sense_missing',
    );
    assertCondition(isNonEmptyString(other.definition_locator), 'meaning_locator_missing');
    validateSenseIdentity(other.canonical_sense_id, other.sense_identity, other.definition_locator, seenWs);
  }

  if (meaning.references !== undefined) {
    const { references } = meaning;
    assertCondition(
      Array.isArray(references) &&
        references.length > 0 &&
        references.every(
          (reference) =>
            isNonEmptyString(reference?.target) &&
            isNonEmptyString(reference.definition) &&
            isNonEmptyString(reference.definition_locator) &&
            isSha256(reference.definition_sha256) &&
            ALLOWED_DICTIONARY_TABLES.has(reference.source?.table) &&
            isNonEmptyString(reference.source.label) &&
            isPositiveInt(reference.source.id) &&
            // Of several meanings each needs its number: without it the learner cannot tell them apart.
            (references.length === 1 || isPositiveInt(reference.number)),
        ),
      'meaning_reference_source_missing',
    );
  }

  // Example provenance and independent approval
  assertCondition(Array.isArray(card.examples) && card.examples.length > 0, 'example_source_missing');
  for (const ex of card.examples) {
    assertCondition(
      ex?.sense_id === meaning.sense_id &&
        ex.canonical_sense_id === meaning.canonical_sense_id &&
        ex.sense_identity !== null &&
        typeof ex.sense_identity === 'object' &&
        sameSenseIdentity(ex.sense_identity, primaryIdentity),
      'example_sense_identity_mismatch',
    );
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
    if (ex.passage.table === 'tatoeba') {
      assertCondition(
        isNonEmptyString(ex.tatoeba?.contributor) &&
          ex.tatoeba.license === TATOEBA_LICENSE &&
          ex.attribution === `Tatoeba, речення ${ex.passage.id}, ${ex.tatoeba.contributor}, ${ex.tatoeba.license}`,
        'tatoeba_credit_missing',
      );
    }
    if (ex.above_level !== undefined) validateMarkedWord(ex.text, ex.above_level);
  }
}

/** A word as the builder compares it: no stress mark, one apostrophe, small letters. */
const bareWord = (printed: string): string =>
  printed.replaceAll('\u0301', '').replace(/[’ʼ]/g, "'").toLowerCase();

function validateMarkedWord(text: string, marked: A1V9MarkedWord): void {
  const { gloss, text_parts: parts } = marked;
  assertCondition(
    isNonEmptyString(gloss?.lemma) &&
      isNonEmptyString(gloss.definition) &&
      isNonEmptyString(gloss.definition_locator) &&
      isNonEmptyString(gloss.source_label),
    'marked_word_meaning_missing',
  );
  if (gloss.pointer !== undefined) {
    const { text: note, target, source_label: source } = gloss.pointer;
    assertCondition([note, target, source].every(isNonEmptyString), 'marked_word_pointer_missing');
  }
  assertCondition(
    Array.isArray(parts) &&
      parts.length >= 3 &&
      parts.length % 2 === 1 &&
      parts.join('') === text &&
      parts.every((part, idx) => idx % 2 === 0 || bareWord(part) === marked.word),
    'marked_word_not_in_the_sentence',
  );
}

function validateFormsAndProvenance(card: A1V9SiteCard): void {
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
            assertCondition(
              (item.origin === 'vesum' && isPositiveInt(item.vesum_form_id)) ||
                isA1V9PrepositionalForm(item) ||
                isA1V9UlifForm(item),
              'forms_source_missing',
            );
          } else {
            assertCondition(item.origin === 'synthesized' && isNonEmptyString(item.rule), 'forms_source_missing');
          }
          if (item.stress_state === A1_V9_STRESS_NOT_ATTESTED) {
            assertCondition(cell.obligation === 'optional', 'form_stress_source_missing');
          } else if (item.stress_state !== 'none') {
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
  if (card.card_kind === 'name') return;
  const { table, id, sha256 } = card.meaning!.source;
  assertCondition(
    prov.dictionary?.table === table && prov.dictionary.id === id && prov.dictionary.sha256 === sha256,
    'meaning_source_missing',
  );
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
}

/** Validate and load an `a1-v9-site-cards.v1` document. */
export function loadA1V9SiteCards(rawDoc: unknown = rawSiteCards): A1V9SiteCard[] {
  assertCondition(rawDoc !== null && typeof rawDoc === 'object', 'site_cards_doc_malformed');
  const doc = rawDoc as A1V9SiteCardsDoc;
  assertCondition(doc.schema === A1_V9_SITE_CARDS_SCHEMA, 'site_cards_schema_mismatch');
  assertCondition(Array.isArray(doc.cards) && doc.cards.length > 0, 'site_cards_empty');

  const seenIds = new Set<string>();
  return doc.cards.map((raw) => {
    const card = validateA1V9SiteCard(raw);
    assertCondition(!seenIds.has(card.card_id), `duplicate_card_id:${card.card_id}`);
    seenIds.add(card.card_id);
    return card;
  });
}

/** The idioms that a card names, each with its meaning and its source, or the build stops. */
function resolveIdioms(card: A1V9SiteCard, rawDoc: unknown): A1V9CardIdioms {
  const doc = rawDoc as A1V9IdiomsDoc | undefined;
  assertCondition(doc?.schema === A1_V9_SITE_IDIOMS_SCHEMA, 'idioms_doc_missing');
  const all = card.idioms!.map(({ key, entry }) => {
    const idiom = doc.idioms[key];
    const source = doc.sources[idiom?.source ?? ''];
    assertCondition(
      idiom &&
        Array.isArray(idiom.marks) &&
        idiom.articles?.length > 0 &&
        idiom.articles.every(({ senses }) => senses?.length > 0 && senses.every(({ text }) => isNonEmptyString(text))),
      `idiom_meaning_missing:${key}`,
    );
    assertCondition(isNonEmptyString(source?.label) && isNonEmptyString(source.citation), `idiom_source_missing:${key}`);
    const variants = (idiom.variants ?? []).filter(({ entries }) => entries.includes(entry)).map(({ text }) => text);
    assertCondition(variants.length > 0 && variants.every(isNonEmptyString), `idiom_variant_missing:${key}`);
    return { ...idiom, key, source, variants: variants.slice(0, VARIANTS_SHOWN), variantTotal: variants.length };
  });
  return { total: all.length, shown: all.filter(({ marks }) => marks.length === 0).slice(0, IDIOMS_SHOWN) };
}

/** One page for each spelling, in the same order whatever the order of the document. */
export function a1V9SpellingPages(
  rawDoc: unknown = rawSiteCards,
  idiomsDoc: unknown = rawIdioms,
): A1V9SpellingPage[] {
  const cards = loadA1V9SiteCards(rawDoc);
  const byId = new Map(cards.map((card) => [card.card_id, card]));
  const pages = new Map<string, A1V9SpellingPage>();
  const pageFor = (slug: string) => {
    const page = pages.get(slug) ?? { slug, cards: [], linkedForms: [], idioms: {} };
    pages.set(slug, page);
    return page;
  };
  const byText = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0);

  for (const card of cards) {
    const page = pageFor(card.slug);
    page.cards.push(card);
    const idioms = card.idioms?.length ? resolveIdioms(card, idiomsDoc) : undefined;
    if (idioms?.shown.length) page.idioms[card.card_id] = idioms;
  }
  for (const form of (rawDoc as A1V9SiteCardsDoc).linked_forms ?? []) {
    const target = byId.get(form?.target_card_id);
    assertCondition(isNonEmptyString(form?.slug) && isNonEmptyString(form?.word), 'linked_form_malformed');
    assertCondition(target, `linked_form_target_missing:${form.card_id}`);
    assertCondition(!byId.has(form.card_id), `linked_form_is_a_card:${form.card_id}`);
    pageFor(form.slug).linkedForms.push({ word: form.word, target });
  }
  for (const page of pages.values()) {
    page.cards.sort((a, b) => (a.lesson ?? Infinity) - (b.lesson ?? Infinity) || byText(a.card_id, b.card_id));
    page.linkedForms.sort((a, b) => byText(a.target.card_id, b.target.card_id));
  }
  return [...pages.values()].sort((a, b) => byText(a.slug, b.slug));
}

export function a1V9StaticPaths(rawDoc: unknown = rawSiteCards, idiomsDoc: unknown = rawIdioms) {
  return a1V9SpellingPages(rawDoc, idiomsDoc).map((page) => ({ params: { slug: page.slug }, props: { page } }));
}
