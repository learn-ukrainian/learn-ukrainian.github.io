import {
  createEmptyCard,
  fsrs,
  Rating,
  State,
  type Card as FsrsCard,
  type FSRSParameters,
  type Grade,
  type RecordLogItem,
} from 'ts-fsrs';
import { CEFR_LEVELS, type CefrLevel } from './levels';
import {
  backfillReviewEventsFromSrsReviews,
  foldImportedReviewEvents,
  importReviewEventExport,
  mergeFoldedCardsIntoSrs,
} from './review-event-backfill';
import { loadReviewEventLog, recordCardReviewEvent, type ReviewEventPresentation } from './review-events';
import { PRACTICE_LEVELS } from './runtime-contract';
import { retainWithdrawnPracticeOrigin } from './practice-report';
import { z } from 'astro/zod';

export const SRS_STORAGE_KEY = 'lu-lexicon-srs';
export const SRS_SETTINGS_KEY = 'lu-lexicon-srs-settings';
export const SRS_BACKUP_KEY = 'lu-lexicon-srs.backup';
export const PRACTICE_NEW_CARDS_KEY = 'lu-practice-newcards';
export const PRACTICE_SESSION_STORAGE_KEY = 'lu-practice-session';
export const ZNO_SESSION_STORAGE_KEY = 'lu-zno-session:';
export const ZNO_DUE_SESSION_BUDGET = 8;
export const DAILY_PRACTICE_DECK_KEY = 'lu-daily-practice-deck';
/**
 * Daily practice set size (owner #5502).
 *
 * Prefer 10 / 12 / 15 for viewport density; **12** first: enough for a
 * meaningful day, still keeps the collapsed daily list + primary Start CTA
 * usable without buried scroll at 1366×768 and common phone widths. localStorage
 * snapshot shape is unchanged (same key/version; only the item cap changes).
 */
export const DAILY_PRACTICE_DECK_SIZE = 12;
export const DEFAULT_NEW_PER_SESSION = 8;
export const DEFAULT_NEW_PER_DAY = 20;
export const SESSION_CLOSURE_EXTENSION_MAX = 5;
export const SESSION_ITEM_ESTIMATE_SEC = 20;
/** Levels with published practice shards (C2 ships «скоро» until deck exists). */
export const PUBLISHED_PRACTICE_LEVELS = PRACTICE_LEVELS;

const CURRENT_VERSION = 4;
const SETTINGS_VERSION = 1;
/** Bound synchronous localStorage writes while retaining recent fitting history. */
export const MAX_RAW_REVIEW_LOG_ENTRIES = 2_000;
const RECOVERY_RAW_REVIEW_LOG_ENTRIES = 0;
export const SRS_STORAGE_FULL_WARNING = 'Прогрес не зберігається — сховище переповнене';
/** Shown when browser storage is blocked/disabled and Practice runs on the in-memory fallback. */
export const SRS_STORAGE_UNAVAILABLE_WARNING =
  'Прогрес призупинено, доки сховище браузера не стане доступним.';
const HOUR_MS = 60 * 60 * 1000;
const DAY_MS = 24 * 60 * 60 * 1000;
export const SESSION_RESUME_MAX_MS = 6 * HOUR_MS;
const WIDENED_DUE_WINDOW_MS = 6 * HOUR_MS;
const MIN_WORD_REPEAT_WINDOW = 8;
const DEFAULT_RECOGNITION_STABILITY = 3;

export type PracticeRating = 'again' | 'hard' | 'good' | 'easy';
export const PRACTICE_MODE_DECK_VERSION = 6;
export const PRACTICE_MODES = [
  'flashcards',
  'matching',
  'choice',
  'cloze',
  // Spec v5 (§9, PR #4503) union: all seven approved modes are VALID card modes now.
  'paradigm',
  'stress',
  'heritage',
  'synonym',
  'classify',
  'paronym',
  'antonym',
  'homonym',
  'imperative',
] as const;
const PRACTICE_MODE_SET = new Set<string>(PRACTICE_MODES);

export type PracticeMode = (typeof PRACTICE_MODES)[number];
export type PracticeModeFilter = PracticeMode | 'mixed';
// #8714 ruling A: no synonym card is playable until #8984 admits bound senses.
export const SYNONYM_MODE_ENABLED = false;
// #9160 fallback: legacy meanings have no accepted source/sense admission.
export let MEANING_MODES_ENABLED = false;
const MEANING_MODES = new Set<PracticeModeFilter>(['flashcards', 'matching', 'choice', 'antonym', 'homonym']);

/** Exercise general scheduling in tests without changing the shipped default. */
export function setPracticeMeaningModesForTesting(enabled: boolean): void {
  MEANING_MODES_ENABLED = enabled;
}

export function isPracticeModeEnabled(mode: PracticeModeFilter): boolean {
  return (mode !== 'synonym' || SYNONYM_MODE_ENABLED) &&
    (MEANING_MODES_ENABLED || !MEANING_MODES.has(mode));
}

/** Strip withdrawn inventory from supplied or cached decks before UI accounting. */
export function withoutDisabledPracticeModes(deck: PracticeDeckData): PracticeDeckData {
  return {
    ...deck,
    lexemes: MEANING_MODES_ENABLED ? deck.lexemes : deck.lexemes.map((entry) => {
      const copy = { ...entry, gloss: '', glossClean: '', meaningMcEligible: false };
      retainWithdrawnPracticeOrigin(entry, copy, 'lexeme');
      return copy;
    }),
    index: deck.index.map((item) => {
      const copy = { ...item, modes: item.modes.filter(isPracticeModeEnabled) };
      retainWithdrawnPracticeOrigin(item, copy, 'index');
      return copy;
    }),
    synonym: SYNONYM_MODE_ENABLED ? deck.synonym : [],
  };
}
export type RecallDirection = 'uk-to-meaning' | 'meaning-to-uk';
export type ChoicePolarity = 'word-to-meaning' | 'meaning-to-word';

export interface PracticeParadigm {
  cases: Record<string, Partial<Record<'singular' | 'plural', string>>>;
}

export interface PracticeLexeme {
  lemmaId: string;
  lemma: string;
  lemmaPlain: string;
  ipa: string | null;
  gloss: string;
  glossClean?: string;
  meaningMcEligible?: boolean;
  pos: string | null;
  cefr: string | null;
  heritage: string | null;
  severity: string | null;
  paradigm: PracticeParadigm;
  semanticBucket?: string | null;
  /**
   * #5434 example sentence shown on the daily deck back under the gloss.
   * Absent until the sentence corpus lands — the UI omits the slot quietly.
   */
  example?: string | null;
  /** English rendering of `example` (A1 scaffolding only). */
  exampleEn?: string | null;
  /** Source metadata retained for reviewed static examples. */
  exampleProvenance?: Record<string, unknown>;
}

export interface PracticeDeckEntry extends PracticeLexeme {
  slug?: string;
  example?: string | null;
  audioKey?: null;
}

export interface PracticeIndexItem {
  lemmaId: string;
  lemma: string;
  /** Nullable lexical guidance; null means no CEFR was attested. */
  cefr: string | null;
  modes: PracticeMode[];
  hasCloze: boolean;
  clozeIds: string[];
  newOrder: number;
}

export interface PracticeClozeOption {
  optionId: string;
  label: string;
  lemmaId: string;
  kind: 'answer' | 'same-root-lemma' | 'decoy-lemma' | 'decoy-oblique' | string;
  case?: string;
  pos?: string;
  strategy?: string;
}

/**
 * Deck-authored cloze rule. `lexical_insertion` identity cards (answer = the
 * dictionary spelling, case not decidable from context, #8726) carry only
 * `ruleId` + `trigger`: no case, case label, trigger label or feedback.
 */
export interface PracticeAuthoredCaseRule {
  ruleId: string;
  case?: string;
  caseLabel?: string;
  trigger: string;
  triggerLabel?: string;
  feedback?: string;
}

export interface PracticeDocumentCaseRule {
  code: 'document-context';
  labelUk: string;
  labelEn: string;
  caseLabel?: string;
  feedback?: string;
}

export type PracticeCaseRule = PracticeAuthoredCaseRule | PracticeDocumentCaseRule;

export interface PracticeClozeAttributionSentence {
  sentenceId: string | number;
  author: string;
  license: string;
}

export interface PracticeClozeTatoebaAttribution {
  source: string;
  sourceUrl?: string;
  uk: PracticeClozeAttributionSentence;
  en: PracticeClozeAttributionSentence;
}

/** A visible bibliographic credit for a licensed inventory sentence. */
export interface PracticeClozeSourceAttribution {
  source: string;
  label: string;
  locator?: string;
  title?: string;
}

export type PracticeClozeAttribution = PracticeClozeTatoebaAttribution | PracticeClozeSourceAttribution;

export interface PracticeClozeItem {
  clozeId: string;
  lemmaId: string;
  sentenceFrameId: string;
  sentence: string;
  /** Absent when the sentence cannot decide the slot's case (`lexical_insertion`). */
  blankCase?: string;
  form: string;
  lemma?: string;
  acceptedAlt?: string[];
  caseRule: PracticeCaseRule;
  clozeEn?: string;
  options: PracticeClozeOption[];
  attribution?: PracticeClozeAttribution;
}

export interface PracticeStressItem {
  stressId: string;
  lemmaId: string;
  lemma: string;
  stressed: string;
  unstressed: string;
  stressIndex: number;
  nuclei: { index: number; label: string }[];
  source: string;
}

export interface PracticeClassifyOption {
  value: string;
  labelUk: string;
  labelEn?: string;
}

export interface PracticeClassifySet {
  setId: 'gender' | 'aspect' | 'declension' | 'pos' | string;
  setLabelUk: string;
  setLabelEn?: string;
  answer: string;
  /** All correct values for a polyfunctional POS lemma, in school order. */
  answers?: string[];
  answerLabelUk: string;
  answerLabelEn?: string;
  options: PracticeClassifyOption[];
}

export interface PracticeClassifyItem {
  classifyId: string;
  lemmaId: string;
  lemma: string;
  sets: PracticeClassifySet[];
  source: string;
}

export interface PracticeParadigmItem {
  paradigmId: string;
  lemmaId: string;
  lemma: string;
  slot: {
    case: string;
    number: 'singular' | 'plural';
    labelUk: string;
    labelEn?: string;
  };
  form: string;
  options: { label: string; kind: 'answer' | 'same-paradigm' | string }[];
}

export interface PracticeSynonymItem {
  synonymId: string;
  lemmaId: string;
  targetLemmaId: string;
  polarity: 'synonym' | 'antonym';
  prompt: string;
  answer: string;
  options: { label: string; lemmaId: string; kind: 'answer' | 'distractor' | string }[];
  /** Evidence that admitted the pair: 'ulif-synonyms' or the antonym verdict's dictionary (#8714). */
  source: string;
  /** ULIF sense note of the group's dominant: the sense in which the two words are synonyms. */
  sense?: string;
  evidence?: { source: string; groupId: string; dominant: string; url: string };
}

export interface PracticeHeritageOption {
  label: string;
}

export interface PracticeHeritageItem {
  heritageId: string;
  lemmaId: string;
  srsKey: string;
  lemma?: string;
  nativeLemma?: string;
  calqueLabel?: string;
  kind: 'lexical' | 'sense_restricted' | string;
  /** Curator-adjudicated learner-facing tone for the selected calque context. */
  severity: 'russianism' | 'enrichment';
  prompt: string;
  /** Optional English meaning of the Ukrainian prompt sentence. */
  promptEn?: string;
  answer: string;
  calque: string;
  origin?: string;
  frameIndex?: number;
  cefr: string;
  options: PracticeHeritageOption[];
  rationale: string;
  rationaleUk?: string;
  citations: string[];
  corrections: string[];
  sourceFamily?: string;
  calqueSense?: string;
  authenticSense?: string;
}

export interface PracticeParonymOption {
  label: string;
}

export interface PracticeParonymItem {
  paronymId: string;
  lemmaId: string;
  srsKey: string;
  lemma: string;
  confusable: string;
  distinction_gloss_uk: string;
  frameIndex: number;
  cefr: string;
  prompt: string;
  /** Optional English meaning of the Ukrainian prompt sentence. */
  promptEn?: string;
  answer: string;
  options: PracticeParonymOption[];
  origin?: string;
  citations?: string[];
}

export interface PracticeAntonymOption {
  label: string;
}

export interface PracticeAntonymItem {
  antonymId: string;
  lemmaId: string;
  srsKey: string;
  lemma: string;
  confusable: string;
  distinction_gloss_uk: string;
  frameIndex: number;
  cefr: string;
  prompt: string;
  /** Optional English meaning of the Ukrainian prompt sentence. */
  promptEn?: string;
  answer: string;
  options: PracticeAntonymOption[];
  origin?: string;
  citations?: string[];
}

export type PracticeImperativeErrorCode =
  | 'CORRECT'
  | 'WRONG_PERSON'
  | 'WRONG_MOOD'
  | 'ORTHO_SOFT_SIGN'
  | 'STEM_CLUSTER'
  | 'CALQUE_AUX';

export interface PracticeImperativeOption {
  text: string;
  isCorrect: boolean;
  code?: PracticeImperativeErrorCode;
  explanationUk?: string;
  explanationEn?: string;
}

export type PracticeImperativeSlot = '2sg' | '1pl' | '2pl';
export type PracticeImperativeAspect = 'perf' | 'imperf';

export interface PracticeImperativeItem {
  id: string;
  lemmaId: string;
  srsKey: string;
  lemma: string;
  lemmaPlain?: string;
  aspect: PracticeImperativeAspect;
  slot: PracticeImperativeSlot;
  slotLabelUa: string;
  slotLabelEn?: string;
  target: string;
  targetPlain: string;
  acceptedAnswers: string[];
  options: PracticeImperativeOption[];
  cueSentence?: string;
  cueSentenceEn?: string;
  cefr: string;
  notes?: string;
}

export interface PracticeImperativeShard extends PracticeShardMeta {
  imperative: PracticeImperativeItem[];
}

export interface PracticeShardMeta {
  schema: string;
  schemaVersion: number;
  deckVersion: string;
  level: string;
  source: string;
  fixtureNote?: string;
}

export interface PracticeIndexShard extends PracticeShardMeta {
  items: PracticeIndexItem[];
  counts: {
    lexemes: number;
    cloze: number;
    clozeEligibleLexemes: number;
    clozeCoverage: number;
  };
}

export interface PracticeLexemeShard extends PracticeShardMeta {
  lexemes: PracticeLexeme[];
}

export interface PracticeClozeShard extends PracticeShardMeta {
  cloze: PracticeClozeItem[];
}

export interface PracticeStressShard extends PracticeShardMeta {
  stress: PracticeStressItem[];
}

export interface PracticeClassifyShard extends PracticeShardMeta {
  classify: PracticeClassifyItem[];
}

export interface PracticeParadigmShard extends PracticeShardMeta {
  paradigm: PracticeParadigmItem[];
}

export interface PracticeSynonymShard extends PracticeShardMeta {
  synonym: PracticeSynonymItem[];
}

export interface PracticeHeritageShard extends PracticeShardMeta {
  heritage: PracticeHeritageItem[];
}

export interface PracticeParonymShard extends PracticeShardMeta {
  paronym: PracticeParonymItem[];
}

export interface PracticeDeckData {
  deckVersion: string;
  level: string;
  index: PracticeIndexItem[];
  lexemes: PracticeLexeme[];
  cloze: PracticeClozeItem[];
  stress?: PracticeStressItem[];
  classify?: PracticeClassifyItem[];
  paradigm?: PracticeParadigmItem[];
  synonym?: PracticeSynonymItem[];
  paronym?: PracticeParonymItem[];
  heritage?: PracticeHeritageItem[];
  imperative?: PracticeImperativeItem[];
  fixtureNote?: string;
}

export interface CardState {
  due: number;
  stability: number;
  difficulty: number;
  elapsed_days: number;
  scheduled_days: number;
  learning_steps: number;
  reps: number;
  lapses: number;
  state: State;
  last_review?: number;
}

export interface ReviewLogEntry {
  cardKey: string;
  lemmaId: string;
  mode: PracticeMode;
  rating: PracticeRating;
  state: State;
  due: number;
  stability: number;
  difficulty: number;
  elapsed_days: number;
  last_elapsed_days: number;
  scheduled_days: number;
  learning_steps: number;
  review: number;
  /**
   * §6b weak-area telemetry. Optional, mode-scoped: `blankCase` is the grammatical
   * case of a cloze blank (e.g. `genitive`); `heritageKind` is the heritage-item kind
   * (e.g. `lexical`). Absent for modes that carry no such dimension. Persisted so the
   * client can compute per-case / per-heritage-kind lapse rates without a server.
   */
  blankCase?: string;
  heritageKind?: string;
}

/**
 * Summary retained when raw review entries age out of the bounded fitting window.
 * The key in `reviewAggregates` is the card key; the aggregate deliberately keeps
 * the rating distribution and temporal span needed for future parameter fitting.
 */
export interface ReviewLogAggregate {
  ratings: Record<PracticeRating, number>;
  firstReview: number;
  lastReview: number;
}

/** Optional per-review dimension metadata threaded from the active selection. */
export interface ReviewMeta {
  blankCase?: string;
  heritageKind?: string;
  /** §10.1 presentation — ignored by FSRS; kept for restore / slot rotation. */
  slotId?: string;
  clozeId?: string;
  polarity?: string;
  optionSetId?: string;
}

export interface SrsSettings {
  version: typeof SETTINGS_VERSION;
  params: FSRSParameters;
}

export interface SrsFlags {
  corrupt: boolean;
  migrationFailed: boolean;
  migrated: boolean;
  backupWritten: boolean;
  storageWriteFailed: boolean;
  storageFull: boolean;
  settingsCorrupt: boolean;
}

export interface LoadedSrsState {
  version: typeof CURRENT_VERSION;
  cards: Map<string, CardState>;
  reviews: ReviewLogEntry[];
  reviewAggregates: Record<string, ReviewLogAggregate>;
  settings: SrsSettings;
  flags: SrsFlags;
  raw: string | null;
}

export interface SelectionHistoryItem {
  itemId: string;
  lemmaId: string;
  mode: PracticeMode;
  clozeId?: string;
  sentenceFrameId?: string;
  blankCase?: string;
  classifySetId?: string;
  heritageId?: string;
  recallDirection?: RecallDirection;
  choicePolarity?: ChoicePolarity;
  lapsed?: boolean;
}

/**
 * #6132: seed for a freshly started session's spacing/anti-monotony history — the
 * learner's most recent SAME LOCAL CALENDAR DAY reviews, converted from the
 * persisted (cross-session) `reviews` log. `selectNextPracticeItem`'s history param
 * resets to `[]` at the start of every new session; without a seed, `applySpacingFilters`
 * (word-repeat window) and `candidatePenalty` (mode anti-monotony) start blind, so a
 * second same-day session opened with the same opening picks as the first. `reviews` is
 * append-only chronological, so the tail is already the most recent.
 */
export function recentSessionHistory(
  reviews: ReviewLogEntry[],
  nowTime: number,
  limit = 12,
): SelectionHistoryItem[] {
  const now = new Date(nowTime);
  const sameDay = reviews.filter((entry) => {
    const at = new Date(entry.review);
    return (
      at.getFullYear() === now.getFullYear() &&
      at.getMonth() === now.getMonth() &&
      at.getDate() === now.getDate()
    );
  });
  return sameDay.slice(-limit).map((entry) => ({
    itemId: `${entry.lemmaId}:${entry.mode}`,
    lemmaId: entry.lemmaId,
    mode: entry.mode,
    blankCase: entry.blankCase,
  }));
}

export interface PracticeSelection {
  itemId: string;
  lemma: PracticeLexeme;
  indexItem: PracticeIndexItem;
  mode: PracticeMode;
  cardKey: string;
  cardState: CardState | null;
  due: number;
  lapsed: boolean;
  cloze?: PracticeClozeItem;
  stress?: PracticeStressItem;
  classify?: PracticeClassifyItem;
  classifySetId?: string;
  paradigm?: PracticeParadigmItem;
  synonym?: PracticeSynonymItem;
  paronym?: PracticeParonymItem;
  heritage?: PracticeHeritageItem;
  imperative?: PracticeImperativeItem;
  recallDirection: RecallDirection;
  choicePolarity: ChoicePolarity;
}

export type SessionBudget = number | 'until-zero';

export interface PracticeSessionSnapshot {
  sessionSeed: number;
  history: SelectionHistoryItem[];
  budget: SessionBudget;
  completed: number;
  modeFilter: PracticeModeFilter;
  level: string;
  /** The selected deck filter ('all', 'virtual_teacher_lesson', or a custom set id) the
   * session was drawn from — validated on resume so a snapshot never gets replayed
   * against a pool other than the one it started with. */
  deckId: string;
  /** `dateSeed()` of the day the session started — the daily pool rotates by day, so a
   * snapshot surviving past midnight is validated against this before resuming. */
  dateSeed: number;
  startedAt: number;
  /** Resume helpers — not part of selector state; safe to persist for closure rule. */
  extensionUsed?: number;
  sessionNewIntroduced?: number;
  plannedReviews?: number;
  plannedNew?: number;
  plannedTotal?: number;
  reviewsCompleted?: number;
  unresolvedCardKeys?: string[];
}

/**
 * Unfinished sessions are isolated by mode. This prevents the selection, history, and
 * progress of one drill from being restored into another drill's session.
 */
export type PracticeSessionSnapshots = Partial<Record<PracticeModeFilter, PracticeSessionSnapshot>>;

interface PersistedPracticeSessionSnapshots {
  version: 2;
  byMode: PracticeSessionSnapshots;
}

export interface NewCardsDailyState {
  date: string;
  count: number;
}

/**
 * #5852 fix-forward (post-D2 #5837): the item now carries its own display
 * payload — lemma/gloss/cefr/pos/example — so `PracticeDailyDeck` can render
 * the card straight from the pick, without depending on the lemma existing in
 * the (much smaller) practice-lexemes map, which is #5856 fix-forward: the map
 * stays optional fallback/enrichment for `pos` (and `ipa`, which the pick
 * payload never carries), never a requirement to render. `example`/
 * `exampleEn`/`exampleProvenance` stay optional since the SRS-index-driven
 * builders below have no example data.
 */
export interface DailyPracticeDeckItem {
  lemmaId: string;
  origin: 'due' | 'new';
  lemma: string;
  gloss: string | null;
  /** False only for displayable custom-deck keys without an Atlas lexeme match. */
  hasAtlasEntry?: boolean;
  cefr: string | null;
  pos: string | null;
  example?: string | null;
  exampleEn?: string | null;
  exampleProvenance?: {
    source: 'textbook' | 'ulp';
    label: string;
    locator?: string;
    title?: string;
  } | null;
  /**
   * Cleaned Kaikki/Wiktionary etymology surfaced as a beauty signal on the
   * daily card flip side. Null/absent when no usable origin is available.
   */
  etymology?: string | null;
}

export interface DailyPracticeDeckSnapshot {
  version: 2;
  date: string;
  level: CefrLevel;
  deckVersion: string;
  createdAt: number;
  items: DailyPracticeDeckItem[];
}

export interface DailyPracticeRowState {
  item: DailyPracticeDeckItem;
  state: 'due' | 'new' | 'done';
  /**
   * Latest review timestamp (ms) for the lemma, when the review log has one.
   * Drives the #5432-7 "why this word?" line: due rows show last-seen relative
   * time, done rows are done today by derivation, new rows have no history.
   */
  lastSeenAt: number | null;
}

export interface SessionScopeStats {
  dueReviews: number;
  plannedNew: number;
  plannedTotal: number;
  estimatedMinutes: number;
}

export interface SessionPoolConstraintState {
  allowNewInPool: boolean;
  newRemainingSession: number;
  newRemainingDaily: number;
  sessionNewIntroduced: number;
}

export interface SelectPracticeOptions {
  now?: Date | number;
  history?: SelectionHistoryItem[];
  modeFilter?: PracticeModeFilter;
  minRecognitionStability?: number;
  clozeSoftCap?: number;
  dueWindowMs?: number;
  wordRepeatWindow?: number;
  sessionSeed?: number;
  /** §6b session pool constraint — eligibility filter only; ordering unchanged. */
  poolFilter?: (candidate: PracticeSelection) => boolean;
}

interface PersistedSrsSchemaV4 {
  version: typeof CURRENT_VERSION;
  cards: Record<string, CardState>;
  reviews?: ReviewLogEntry[];
  reviewAggregates?: Record<string, ReviewLogAggregate>;
  lastSavedAt?: number;
}

export interface StorageLike {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}

export type ParsedCardKey =
  | { lemmaId: string; mode: PracticeMode; slot?: string; quarantined: false }
  | { lemmaId: string; mode: null; rawMode: string; slot?: string; quarantined: true };

const FSRS6_DEFAULT_PARAMS: FSRSParameters = {
  request_retention: 0.9,
  maximum_interval: 36500,
  w: [
    0.212, 1.2931, 2.3065, 8.2956, 6.4133, 0.8334, 3.0194, 0.001, 1.8722,
    0.1666, 0.796, 1.4835, 0.0614, 0.2629, 1.6483, 0.6014, 1.8729, 0.5425,
    0.0912, 0.0658, 0.1542,
  ],
  enable_fuzz: false,
  enable_short_term: true,
  learning_steps: ['1m', '10m'],
  relearning_steps: ['10m'],
};

const RATING_TO_FSRS: Record<PracticeRating, Grade> = {
  again: Rating.Again,
  hard: Rating.Hard,
  good: Rating.Good,
  easy: Rating.Easy,
};

function hashString(value: string): number {
  let hash = 2166136261;
  for (let index = 0; index < value.length; index += 1) {
    hash ^= value.charCodeAt(index);
    hash = Math.imul(hash, 16777619);
  }
  return hash >>> 0;
}

function mulberry32(seed: number): () => number {
  let value = seed >>> 0;
  return () => {
    value = (value + 0x6d2b79f5) >>> 0;
    let result = Math.imul(value ^ (value >>> 15), 1 | value);
    result ^= result + Math.imul(result ^ (result >>> 7), 61 | result);
    return ((result ^ (result >>> 14)) >>> 0) / 4294967296;
  };
}

export function seededPracticeHash(sessionSeed: number | undefined, value: string): number {
  const seed = (Number.isFinite(sessionSeed) ? sessionSeed : 0) as number;
  return Math.floor(mulberry32((seed >>> 0) ^ hashString(value))() * 4294967296);
}

export function seededAnswerIndex(
  sessionSeed: number | undefined,
  itemId: string,
  optionCount: number,
): number {
  if (optionCount <= 0) return 0;
  return seededPracticeHash(sessionSeed, `choice:${itemId}`) % optionCount;
}

const memoryStore = new Map<string, string>();
const memoryStorage: StorageLike = {
  getItem: (key) => memoryStore.get(key) ?? null,
  setItem: (key, value) => {
    memoryStore.set(key, value);
  },
  removeItem: (key) => {
    memoryStore.delete(key);
  },
};

let activeState: LoadedSrsState | null = null;
let activeStorage: StorageLike | null = null;
let activeReviewsRecorded = false;
let backupAttempted = new WeakSet<StorageLike>();
/** True when `resolveStorage` fell back because browser localStorage is unusable. */
let practiceStorageEphemeral = false;

/**
 * Prefer `window.localStorage`, but probe a read first.
 *
 * Chrome `--disable-local-storage` (and some private-mode builds) expose a Storage
 * object whose `getItem`/`setItem` throw `SecurityError`. Returning that object
 * made `loadState` / `nextDuePreviewTime` throw during Practice render and trip
 * the error boundary (#6780). Quota-full storage still allows `getItem`, so a
 * read probe does not mis-classify the existing quota-recovery path.
 */
function resolveStorage(): StorageLike {
  if (typeof window === 'undefined') {
    practiceStorageEphemeral = false;
    return memoryStorage;
  }
  try {
    const storage = window.localStorage;
    void storage.getItem('__lu_srs_probe__');
    practiceStorageEphemeral = false;
    return storage;
  } catch {
    practiceStorageEphemeral = true;
    return memoryStorage;
  }
}

function currentStorage(): StorageLike {
  return activeStorage ?? resolveStorage();
}

/** The storage practice persists to (localStorage, or the in-memory fallback when blocked). */
export function practiceStorage(): StorageLike {
  return currentStorage();
}

/** Whether Practice is using the session-only in-memory store (blocked localStorage). */
export function isPracticeStorageEphemeral(): boolean {
  if (activeStorage === memoryStorage) return true;
  resolveStorage();
  return practiceStorageEphemeral;
}

/**
 * Drop the cached SRS hydrate so the next read re-resolves browser storage.
 * Used after storage availability changes (and in unit tests that stub localStorage).
 */
export function clearLoadedSrsState(): void {
  activeState = null;
  activeStorage = null;
  activeReviewsRecorded = false;
  backupAttempted = new WeakSet();
  practiceStorageEphemeral = false;
  memoryStore.clear();
}

function emptyFlags(): SrsFlags {
  return {
    corrupt: false,
    migrationFailed: false,
    migrated: false,
    backupWritten: false,
    storageWriteFailed: false,
    storageFull: false,
    settingsCorrupt: false,
  };
}

function cloneParams(params: FSRSParameters = FSRS6_DEFAULT_PARAMS): FSRSParameters {
  return {
    ...params,
    w: [...params.w],
    learning_steps: [...params.learning_steps],
    relearning_steps: [...params.relearning_steps],
  };
}

/**
 * The site's FSRS-6 scheduler parameters (always site constants, never read
 * from browser storage). Other practice stores — e.g. the teacher deck (#8843)
 * — schedule with the same parameters while keeping their own card state.
 */
export function practiceFsrsParams(): FSRSParameters {
  return cloneParams(currentState().settings.params);
}

function defaultSettings(): SrsSettings {
  return {
    version: SETTINGS_VERSION,
    params: cloneParams(),
  };
}

function loadSettings(storage: StorageLike): { settings: SrsSettings; corrupt: boolean } {
  const raw = storage.getItem(SRS_SETTINGS_KEY);
  if (!raw) return { settings: defaultSettings(), corrupt: false };
  try {
    const parsed = JSON.parse(raw) as Partial<SrsSettings> | null;
    if (
      !parsed ||
      typeof parsed !== 'object' ||
      parsed.version !== SETTINGS_VERSION ||
      !parsed.params ||
      typeof parsed.params !== 'object' ||
      Array.isArray(parsed.params)
    ) {
      return { settings: defaultSettings(), corrupt: true };
    }
    return {
      // Scheduler parameters are site constants; stored values are ignored (#13501).
      settings: defaultSettings(),
      corrupt: false,
    };
  } catch {
    return { settings: defaultSettings(), corrupt: true };
  }
}

function toTime(value: Date | number | string | undefined | null): number | null {
  if (value === undefined || value === null) return null;
  const time = value instanceof Date ? value.getTime() : new Date(value).getTime();
  return Number.isFinite(time) ? time : null;
}

function finiteNumber(value: unknown, fallback: number): number {
  return typeof value === 'number' && Number.isFinite(value) ? value : fallback;
}

function normalizeStateValue(value: unknown): State {
  return value === State.Learning || value === State.Review || value === State.Relearning
    ? value
    : State.New;
}

function normalizeCard(raw: unknown): CardState | null {
  if (!raw || typeof raw !== 'object') return null;
  const source = raw as Record<string, unknown>;
  const due = toTime(source.due as Date | number | string | undefined);
  if (due === null) return null;
  const lastReview = toTime(source.last_review as Date | number | string | undefined);
  return {
    due,
    stability: finiteNumber(source.stability, 0),
    difficulty: finiteNumber(source.difficulty, 0),
    elapsed_days: finiteNumber(source.elapsed_days, 0),
    scheduled_days: finiteNumber(source.scheduled_days, 0),
    learning_steps: finiteNumber(source.learning_steps, 0),
    reps: finiteNumber(source.reps, 0),
    lapses: finiteNumber(source.lapses, 0),
    state: normalizeStateValue(source.state),
    ...(lastReview === null ? {} : { last_review: lastReview }),
  };
}

function normalizeCards(rawCards: unknown, migrateLegacyKeys = false): Map<string, CardState> | null {
  if (!rawCards || typeof rawCards !== 'object' || Array.isArray(rawCards)) return null;
  const cards = new Map<string, CardState>();
  for (const [rawKey, rawCard] of Object.entries(rawCards as Record<string, unknown>)) {
    const normalized = normalizeCard(rawCard);
    if (!normalized) return null;
    const key = migrateLegacyKeys && !rawKey.includes('::') ? cardKey(rawKey, 'flashcards') : rawKey;
    cards.set(key, normalized);
  }
  return cards;
}

function isPracticeRating(value: unknown): value is PracticeRating {
  return value === 'again' || value === 'hard' || value === 'good' || value === 'easy';
}

export function isPracticeMode(value: unknown): value is PracticeMode {
  return typeof value === 'string' && PRACTICE_MODE_SET.has(value);
}

export function parseCardKey(key: string): ParsedCardKey {
  const parts = key.split('::');
  if (parts.length === 1) {
    return {
      lemmaId: key,
      mode: 'flashcards',
      quarantined: false,
    };
  }
  const lemmaId = parts[0] || key;
  const rawMode = parts[1];
  const slot = parts.length > 2 ? parts.slice(2).join('::') : undefined;
  if (!isPracticeMode(rawMode)) {
    return {
      lemmaId,
      mode: null,
      rawMode,
      ...(slot ? { slot } : {}),
      quarantined: true,
    };
  }
  return {
    lemmaId,
    mode: rawMode,
    ...(slot ? { slot } : {}),
    quarantined: false,
  };
}

function normalizeReview(raw: unknown): ReviewLogEntry | null {
  if (!raw || typeof raw !== 'object') return null;
  const source = raw as Record<string, unknown>;
  const due = toTime(source.due as Date | number | string | undefined);
  const review = toTime(source.review as Date | number | string | undefined);
  if (due === null || review === null) return null;
  const rating = source.rating;
  if (!isPracticeRating(rating)) return null;
  const legacySlug = typeof source.slug === 'string' ? source.slug : null;
  const lemmaId = typeof source.lemmaId === 'string' ? source.lemmaId : legacySlug;
  if (!lemmaId) return null;
  const mode = isPracticeMode(source.mode) ? source.mode : 'flashcards';
  const key = typeof source.cardKey === 'string' ? source.cardKey : cardKey(lemmaId, mode);
  return {
    cardKey: key,
    lemmaId,
    mode,
    rating,
    state: normalizeStateValue(source.state),
    due,
    stability: finiteNumber(source.stability, 0),
    difficulty: finiteNumber(source.difficulty, 0),
    elapsed_days: finiteNumber(source.elapsed_days, 0),
    last_elapsed_days: finiteNumber(source.last_elapsed_days, 0),
    scheduled_days: finiteNumber(source.scheduled_days, 0),
    learning_steps: finiteNumber(source.learning_steps, 0),
    review,
    ...(typeof source.blankCase === 'string' ? { blankCase: source.blankCase } : {}),
    ...(typeof source.heritageKind === 'string' ? { heritageKind: source.heritageKind } : {}),
  };
}

function normalizeReviews(rawReviews: unknown): ReviewLogEntry[] | null {
  if (rawReviews === undefined) return [];
  if (!Array.isArray(rawReviews)) return null;
  const reviews: ReviewLogEntry[] = [];
  for (const raw of rawReviews) {
    const review = normalizeReview(raw);
    if (!review) return null;
    reviews.push(review);
  }
  return reviews;
}

function emptyRatingCounts(): Record<PracticeRating, number> {
  return { again: 0, hard: 0, good: 0, easy: 0 };
}

function normalizeReviewAggregate(raw: unknown): ReviewLogAggregate | null {
  if (!raw || typeof raw !== 'object') return null;
  const source = raw as Record<string, unknown>;
  const ratings = source.ratings;
  const firstReview = toTime(source.firstReview as Date | number | string | undefined);
  const lastReview = toTime(source.lastReview as Date | number | string | undefined);
  if (!ratings || typeof ratings !== 'object' || firstReview === null || lastReview === null) return null;
  const sourceRatings = ratings as Record<string, unknown>;
  const normalizedRatings = emptyRatingCounts();
  for (const rating of Object.keys(normalizedRatings) as PracticeRating[]) {
    const value = sourceRatings[rating];
    if (typeof value !== 'number' || !Number.isSafeInteger(value) || value < 0) return null;
    normalizedRatings[rating] = value;
  }
  return { ratings: normalizedRatings, firstReview, lastReview };
}

function normalizeReviewAggregates(raw: unknown): Record<string, ReviewLogAggregate> | null {
  if (raw === undefined) return {};
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return null;
  const aggregates: Record<string, ReviewLogAggregate> = {};
  for (const [key, value] of Object.entries(raw as Record<string, unknown>)) {
    if (!key) return null;
    const aggregate = normalizeReviewAggregate(value);
    if (!aggregate) return null;
    aggregates[key] = aggregate;
  }
  return aggregates;
}

function addReviewToAggregates(
  review: ReviewLogEntry,
  reviewAggregates: Record<string, ReviewLogAggregate>,
): void {
  const aggregate = reviewAggregates[review.cardKey];
  if (aggregate) {
    aggregate.ratings[review.rating] += 1;
    aggregate.firstReview = Math.min(aggregate.firstReview, review.review);
    aggregate.lastReview = Math.max(aggregate.lastReview, review.review);
    return;
  }
  const ratings = emptyRatingCounts();
  ratings[review.rating] = 1;
  reviewAggregates[review.cardKey] = {
    ratings,
    firstReview: review.review,
    lastReview: review.review,
  };
}

function compactReviewHistory(
  reviews: ReviewLogEntry[],
  reviewAggregates: Record<string, ReviewLogAggregate>,
  maximumRawEntries: number,
): boolean {
  const entriesToCompact = Math.max(0, reviews.length - maximumRawEntries);
  if (entriesToCompact === 0) return false;
  for (const review of reviews.splice(0, entriesToCompact)) {
    addReviewToAggregates(review, reviewAggregates);
  }
  return true;
}

function hydrateStore(
  store: PersistedSrsSchemaV4,
  settings: SrsSettings,
  raw: string | null,
  flags: SrsFlags,
): LoadedSrsState | null {
  const cards = normalizeCards(store.cards);
  const reviews = normalizeReviews(store.reviews);
  const reviewAggregates = normalizeReviewAggregates(store.reviewAggregates);
  if (!cards || !reviews || !reviewAggregates) return null;
  return {
    version: CURRENT_VERSION,
    cards,
    reviews,
    reviewAggregates,
    settings,
    flags,
    raw,
  };
}

function migrateToCurrent(parsed: Record<string, unknown>): PersistedSrsSchemaV4 | null {
  if (parsed.version === CURRENT_VERSION) return parsed as unknown as PersistedSrsSchemaV4;
  if (parsed.version !== 1 && parsed.version !== 2 && parsed.version !== 3) return null;
  const cards = normalizeCards(parsed.cards, true);
  const reviews = normalizeReviews(parsed.reviews);
  const reviewAggregates = normalizeReviewAggregates(parsed.reviewAggregates);
  if (!cards || !reviews || !reviewAggregates) return null;
  compactReviewHistory(reviews, reviewAggregates, MAX_RAW_REVIEW_LOG_ENTRIES);
  return {
    version: CURRENT_VERSION,
    cards: Object.fromEntries(cards),
    reviews,
    reviewAggregates,
    lastSavedAt: Date.now(),
  };
}

function serializeState(state: LoadedSrsState, savedAt: number): string {
  const store: PersistedSrsSchemaV4 = {
    version: CURRENT_VERSION,
    cards: Object.fromEntries(state.cards),
    reviews: state.reviews,
    reviewAggregates: state.reviewAggregates,
    lastSavedAt: savedAt,
  };
  return JSON.stringify(store);
}

function serializeSettings(settings: SrsSettings): string {
  return JSON.stringify({
    version: SETTINGS_VERSION,
    params: settings.params,
  });
}

export function loadState(
  storage: StorageLike = resolveStorage(),
  now: Date | number = Date.now(),
): LoadedSrsState {
  let resolved = storage;
  let raw: string | null;
  try {
    raw = resolved.getItem(SRS_STORAGE_KEY);
  } catch {
    // Explicit broken Storage (or a stale activeStorage) must not crash render.
    resolved = memoryStorage;
    practiceStorageEphemeral = true;
    raw = memoryStorage.getItem(SRS_STORAGE_KEY);
  }
  if (activeState && activeStorage === resolved && activeState.raw === raw) {
    if (activeState.flags.storageWriteFailed) return activeState;
    if (raw) {
      // Settings live under a separate key and can change independently.
      const { settings, corrupt } = loadSettings(resolved);
      activeState.settings = settings;
      activeState.flags.settingsCorrupt = corrupt;
      if (!activeReviewsRecorded) maybeBackfillReviewEvents(activeState, resolved);
      return activeState;
    }
  }

  activeReviewsRecorded = false;
  activeStorage = resolved;
  const { settings, corrupt: settingsCorrupt } = loadSettings(resolved);
  if (!raw) {
    activeState = {
      version: CURRENT_VERSION,
      cards: new Map(),
      reviews: [],
      reviewAggregates: {},
      settings,
      flags: { ...emptyFlags(), settingsCorrupt },
      raw: null,
    };
    return activeState;
  }

  let parsed: Record<string, unknown>;
  try {
    parsed = JSON.parse(raw) as Record<string, unknown>;
  } catch {
    activeState = {
      version: CURRENT_VERSION,
      cards: new Map(),
      reviews: [],
      reviewAggregates: {},
      settings,
      flags: { ...emptyFlags(), corrupt: true, settingsCorrupt },
      raw,
    };
    return activeState;
  }

  if (parsed.version === CURRENT_VERSION) {
    const state = hydrateStore(parsed as unknown as PersistedSrsSchemaV4, settings, raw, {
      ...emptyFlags(),
      settingsCorrupt,
    });
    if (state) {
      if (compactReviewHistory(state.reviews, state.reviewAggregates, MAX_RAW_REVIEW_LOG_ENTRIES)) {
        persistWithQuotaRecovery(state, resolved, toTime(now) ?? Date.now());
      }
      activeState = state;
      maybeBackfillReviewEvents(state, resolved);
      return state;
    }
    activeState = {
      version: CURRENT_VERSION,
      cards: new Map(),
      reviews: [],
      reviewAggregates: {},
      settings,
      flags: { ...emptyFlags(), corrupt: true, settingsCorrupt },
      raw,
    };
    return activeState;
  }

  try {
    const migrated = migrateToCurrent(parsed);
    if (!migrated) throw new Error('unsupported SRS schema');
    const state = hydrateStore(migrated, settings, raw, {
      ...emptyFlags(),
      migrated: true,
      settingsCorrupt,
    });
    if (!state) throw new Error('migrated SRS schema is invalid');
    activeState = state;
    persistWithQuotaRecovery(state, resolved, toTime(now) ?? Date.now());
    maybeBackfillReviewEvents(state, resolved);
    return state;
  } catch {
    activeState = {
      version: CURRENT_VERSION,
      cards: new Map(),
      reviews: [],
      reviewAggregates: {},
      settings,
      flags: { ...emptyFlags(), migrationFailed: true, settingsCorrupt },
      raw,
    };
    return activeState;
  }
}

function maybeBackfillReviewEvents(state: LoadedSrsState, storage: StorageLike): void {
  if (state.reviews.length === 0) {
    activeReviewsRecorded = true;
    return;
  }
  try {
    const { added, skippedExisting } = backfillReviewEventsFromSrsReviews(
      state.reviews,
      storage,
      {
        deckVersion: PRACTICE_MODE_DECK_VERSION,
        fsrsParamsVersion: state.settings.version,
      },
      state.reviewAggregates,
    );
    // An event log that is not readable yet accounts for none of them: check again on the next load.
    activeReviewsRecorded = added + skippedExisting === state.reviews.length;
  } catch {
    // Event-log backfill is progressive enhancement; derived SRS already loaded.
  }
}

function currentState(): LoadedSrsState {
  return activeState ?? loadState();
}

export function saveState(
  state: LoadedSrsState = currentState(),
  storage: StorageLike = resolveStorage(),
  savedAt: number = Date.now(),
): { ok: boolean; error?: unknown } {
  if (state.flags.corrupt || state.flags.migrationFailed) {
    return { ok: false, error: new Error('SRS storage is corrupt') };
  }
  const previousRaw = state.raw;
  let nextRaw: string;
  try {
    nextRaw = serializeState(state, savedAt);
  } catch (error) {
    return { ok: false, error };
  }
  try {
    storage.setItem(SRS_STORAGE_KEY, nextRaw);
  } catch (error) {
    return { ok: false, error };
  }

  state.raw = nextRaw;
  activeState = state;
  activeStorage = storage;
  // Direct saves may introduce reviews without recording their events.
  activeReviewsRecorded = false;
  state.flags.backupWritten = false;

  try {
    storage.setItem(SRS_SETTINGS_KEY, serializeSettings(state.settings));
  } catch {
    // Scheduling state is already durable. Settings are unchanged during ratings and can retry later.
  }

  if (previousRaw && previousRaw !== nextRaw && !backupAttempted.has(storage)) {
    backupAttempted.add(storage);
    try {
      storage.setItem(SRS_BACKUP_KEY, previousRaw);
      state.flags.backupWritten = true;
    } catch {
      // A backup must never turn a successful primary write into lost progress.
    }
  }
  return { ok: true };
}

function isQuotaExceededError(error: unknown): boolean {
  if (!error || typeof error !== 'object') return false;
  const candidate = error as { name?: unknown; code?: unknown };
  return (
    candidate.name === 'QuotaExceededError' ||
    candidate.name === 'NS_ERROR_DOM_QUOTA_REACHED' ||
    candidate.code === 22 ||
    candidate.code === 1014
  );
}

function persistWithQuotaRecovery(
  state: LoadedSrsState,
  storage: StorageLike,
  savedAt: number,
): { ok: boolean; error?: unknown } {
  let result = saveState(state, storage, savedAt);
  if (result.ok) {
    state.flags.storageWriteFailed = false;
    state.flags.storageFull = false;
    return result;
  }
  if (!isQuotaExceededError(result.error)) {
    state.flags.storageWriteFailed = true;
    activeState = state;
    return result;
  }

  try {
    storage.removeItem(SRS_BACKUP_KEY);
  } catch {
    // Continue to the retry; a storage implementation may allow writes despite a failed removal.
  }
  result = saveState(state, storage, savedAt);
  if (result.ok) {
    state.flags.storageWriteFailed = false;
    state.flags.storageFull = false;
    return result;
  }
  if (!isQuotaExceededError(result.error)) {
    state.flags.storageWriteFailed = true;
    activeState = state;
    return result;
  }

  compactReviewHistory(state.reviews, state.reviewAggregates, RECOVERY_RAW_REVIEW_LOG_ENTRIES);
  result = saveState(state, storage, savedAt);
  if (result.ok) {
    state.flags.storageWriteFailed = false;
    state.flags.storageFull = false;
    return result;
  }

  state.flags.storageWriteFailed = true;
  if (isQuotaExceededError(result.error)) {
    state.flags.storageFull = true;
    activeState = state;
  }
  return result;
}

export function fsrsCardFromState(card: CardState): FsrsCard {
  return {
    due: new Date(card.due),
    stability: card.stability,
    difficulty: card.difficulty,
    scheduled_days: card.scheduled_days,
    learning_steps: card.learning_steps,
    reps: card.reps,
    lapses: card.lapses,
    state: card.state,
    ...(card.last_review === undefined ? {} : { last_review: new Date(card.last_review) }),
  };
}

export function stateFromFsrsCard(card: FsrsCard): CardState {
  return {
    due: card.due.getTime(),
    stability: card.stability,
    difficulty: card.difficulty,
    // ts-fsrs 6 dropped elapsed_days; the stored shapes keep it as an unread 0.
    elapsed_days: 0,
    scheduled_days: card.scheduled_days,
    learning_steps: card.learning_steps,
    reps: card.reps,
    lapses: card.lapses,
    state: card.state,
    ...(card.last_review ? { last_review: card.last_review.getTime() } : {}),
  };
}

function serializeReview(
  key: string,
  lemmaId: string,
  mode: PracticeMode,
  rating: PracticeRating,
  record: RecordLogItem,
  meta?: ReviewMeta,
): ReviewLogEntry {
  return {
    cardKey: key,
    lemmaId,
    mode,
    rating,
    state: record.log.state,
    due: record.log.due.getTime(),
    stability: record.log.stability,
    difficulty: record.log.difficulty,
    elapsed_days: 0,
    last_elapsed_days: 0,
    scheduled_days: record.log.scheduled_days,
    learning_steps: record.log.learning_steps,
    review: record.log.review.getTime(),
    ...(meta?.blankCase ? { blankCase: meta.blankCase } : {}),
    ...(meta?.heritageKind ? { heritageKind: meta.heritageKind } : {}),
  };
}

function presentationFromMeta(meta?: ReviewMeta): ReviewEventPresentation | undefined {
  if (!meta) return undefined;
  const presentation: ReviewEventPresentation = {
    ...(meta.slotId ? { slotId: meta.slotId } : {}),
    ...(meta.clozeId ? { clozeId: meta.clozeId } : {}),
    ...(meta.polarity ? { polarity: meta.polarity } : {}),
    ...(meta.optionSetId ? { optionSetId: meta.optionSetId } : {}),
  };
  return presentation.slotId || presentation.clozeId || presentation.polarity || presentation.optionSetId
    ? presentation
    : undefined;
}

export function cardKey(lemmaId: string, mode: PracticeMode, slot?: string): string {
  return slot ? `${lemmaId}::${mode}::${slot}` : `${lemmaId}::${mode}`;
}

export function rateCard(
  lemmaId: string,
  rating: PracticeRating,
  reviewDate?: Date | number,
): CardState;
export function rateCard(
  lemmaId: string,
  mode: PracticeMode,
  rating: PracticeRating,
  reviewDate?: Date | number,
  meta?: ReviewMeta,
): CardState;
export function rateCard(
  lemmaId: string,
  modeOrRating: PracticeMode | PracticeRating,
  ratingOrDate?: PracticeRating | Date | number,
  maybeDate?: Date | number,
  meta?: ReviewMeta,
): CardState {
  const mode = isPracticeRating(modeOrRating) ? 'flashcards' : modeOrRating;
  const rating = isPracticeRating(modeOrRating) ? modeOrRating : ratingOrDate;
  if (!isPracticeRating(rating)) {
    throw new Error('rating is required');
  }
  const rawDate = isPracticeRating(modeOrRating) ? ratingOrDate : maybeDate;
  const reviewDate = rawDate instanceof Date ? rawDate : new Date(rawDate ?? Date.now());
  // Check for a newer snapshot from another tab before mutating or saving it.
  const state = loadState(currentStorage());
  const earlierRecorded = activeReviewsRecorded || state.reviews.length === 0;
  const scheduler = fsrs(state.settings.params);
  const parsed = lemmaId.includes('::') ? parseCardKey(lemmaId) : null;
  const effectiveLemmaId = parsed && !parsed.quarantined ? parsed.lemmaId : lemmaId;
  const effectiveMode = parsed && !parsed.quarantined && parsed.mode ? parsed.mode : mode;
  const slot = parsed && !parsed.quarantined ? parsed.slot : (effectiveMode === 'imperative' ? meta?.slotId : undefined);
  const key = parsed && !parsed.quarantined
    ? lemmaId
    : cardKey(effectiveLemmaId, effectiveMode, slot);
  const effectiveMeta = meta
    ? { ...meta, ...(slot && !meta.slotId ? { slotId: slot } : {}) }
    : slot
      ? { slotId: slot }
      : undefined;
  const currentCard = state.cards.get(key);
  const fsrsCard = currentCard ? fsrsCardFromState(currentCard) : createEmptyCard(reviewDate);
  const record = scheduler.next(fsrsCard, reviewDate, RATING_TO_FSRS[rating]);
  const next = stateFromFsrsCard(record.card);
  state.cards.set(key, next);
  state.reviews.push(serializeReview(key, effectiveLemmaId, effectiveMode, rating, record, effectiveMeta));
  compactReviewHistory(state.reviews, state.reviewAggregates, MAX_RAW_REVIEW_LOG_ENTRIES);
  const storage = currentStorage();
  persistWithQuotaRecovery(state, storage, reviewDate.getTime());
  try {
    const event = recordCardReviewEvent(
      {
        lemmaId: effectiveLemmaId,
        mode: effectiveMode,
        rating,
        reviewedAt: reviewDate,
        deckVersion: PRACTICE_MODE_DECK_VERSION,
        fsrsParamsVersion: state.settings.version,
        presentation: presentationFromMeta(effectiveMeta),
      },
      storage,
    );
    activeReviewsRecorded = earlierRecorded && event !== null;
  } catch {
    // Event log is progressive enhancement; derived SRS state already persisted.
  }
  return next;
}

/**
 * §10.2 local restore: ingest an export, fold with the §10.1 clock clamp, and
 * write derived cards. Cards with no events are left on today's SRS state.
 */
export function restoreSrsFromReviewEventExport(
  raw: unknown,
  storage: StorageLike = resolveStorage(),
  now: Date | number = Date.now(),
) {
  const imported = importReviewEventExport(raw, storage);
  const receivedAt = toTime(now) ?? Date.now();
  if (!imported.ok) {
    return { ...imported, updated: 0, persisted: false };
  }
  const state = loadState(storage, receivedAt);
  const folded = foldImportedReviewEvents(
    loadReviewEventLog(storage).events,
    state.settings.params,
    receivedAt,
  );
  const { updated } = mergeFoldedCardsIntoSrs(state.cards, folded);
  const saved = saveState(state, storage, receivedAt);
  // Read storage again rather than let the next answer save cards that were refused here.
  if (!saved.ok && !state.flags.storageWriteFailed) activeState = null;
  return { ...imported, updated, persisted: saved.ok };
}

export function masteredCount(threshold = 21, mode: PracticeMode = 'flashcards'): number {
  const state = currentState();
  let count = 0;
  for (const [key, card] of state.cards.entries()) {
    const parsed = parseCardKey(key);
    if (!parsed.quarantined && parsed.mode === mode && card.stability >= threshold) count += 1;
  }
  return count;
}

function lexemeId(entry: Pick<PracticeLexeme, 'lemmaId'> | { slug?: string; lemma?: string }): string {
  if ('lemmaId' in entry && entry.lemmaId) return entry.lemmaId;
  const fallback = entry as { slug?: string; lemma?: string };
  return fallback.slug ?? fallback.lemma ?? '';
}

export function getDueQueue<T extends Pick<PracticeLexeme, 'lemmaId'> | PracticeDeckEntry>(
  entries: T[],
  now: Date | number = Date.now(),
  mode: PracticeMode = 'flashcards',
): T[] {
  const state = currentState();
  const nowTime = toTime(now) ?? Date.now();
  return [...entries]
    .filter((entry) => {
      const key = cardKey(lexemeId(entry), mode);
      const card = state.cards.get(key);
      return !card || card.due <= nowTime;
    })
    .sort((left, right) => {
      const leftCard = state.cards.get(cardKey(lexemeId(left), mode));
      const rightCard = state.cards.get(cardKey(lexemeId(right), mode));
      const leftDue = leftCard?.due ?? 0;
      const rightDue = rightCard?.due ?? 0;
      return leftDue - rightDue || lexemeId(left).localeCompare(lexemeId(right));
    });
}

interface DeckMaps {
  lexemes: Map<string, PracticeLexeme>;
  cloze: Map<string, PracticeClozeItem>;
  stress: Map<string, PracticeStressItem>;
  classify: Map<string, PracticeClassifyItem>;
  paradigm: Map<string, PracticeParadigmItem[]>;
  synonym: Map<string, PracticeSynonymItem[]>;
  paronym: Map<string, PracticeParonymItem[]>;
  heritage: Map<string, PracticeHeritageItem[]>;
  imperative: Map<string, PracticeImperativeItem[]>;
}

const deckMapsCache = new WeakMap<PracticeDeckData, DeckMaps>();
const staticCandidateCache = new WeakMap<PracticeDeckData, Map<PracticeModeFilter, PracticeSelection[]>>();

function deckMaps(deck: PracticeDeckData): DeckMaps {
  const cached = deckMapsCache.get(deck);
  if (cached) return cached;
  const groupByLemma = <T extends { lemmaId: string }>(items: T[] | undefined) => {
    const grouped = new Map<string, T[]>();
    for (const item of items ?? []) {
      const bucket = grouped.get(item.lemmaId) ?? [];
      bucket.push(item);
      grouped.set(item.lemmaId, bucket);
    }
    return grouped;
  };
  const maps = {
    lexemes: new Map(deck.lexemes.map((lexeme) => [lexeme.lemmaId, lexeme])),
    cloze: new Map(deck.cloze.map((item) => [item.clozeId, item])),
    stress: new Map((deck.stress ?? []).map((item) => [item.lemmaId, item])),
    classify: new Map((deck.classify ?? []).map((item) => [item.lemmaId, item])),
    paradigm: groupByLemma(deck.paradigm),
    synonym: groupByLemma(deck.synonym),
    paronym: groupByLemma(deck.paronym),
    heritage: groupByLemma(deck.heritage),
    imperative: groupByLemma(deck.imperative),
  };
  deckMapsCache.set(deck, maps);
  return maps;
}

function recognitionMastered(
  lemmaId: string,
  state: LoadedSrsState,
  threshold: number,
): boolean {
  return (['flashcards', 'matching'] as PracticeMode[]).some((mode) => {
    const card = state.cards.get(cardKey(lemmaId, mode));
    return Boolean(card && card.stability >= threshold);
  });
}

function makeItemId(lemmaId: string, mode: PracticeMode, clozeId?: string): string {
  return clozeId ? `${lemmaId}:${mode}:${clozeId}` : `${lemmaId}:${mode}`;
}

function lastRecallDirection(history: SelectionHistoryItem[]): RecallDirection | undefined {
  for (let index = history.length - 1; index >= 0; index -= 1) {
    const direction = history[index].recallDirection;
    if (direction) return direction;
  }
  return undefined;
}

function directionFor(candidateKey: string, last: RecallDirection | undefined): RecallDirection {
  if (last === 'uk-to-meaning') return 'meaning-to-uk';
  if (last === 'meaning-to-uk') return 'uk-to-meaning';
  return candidateKey.length % 2 === 0 ? 'uk-to-meaning' : 'meaning-to-uk';
}

function lastChoicePolarity(history: SelectionHistoryItem[]): ChoicePolarity | undefined {
  for (let index = history.length - 1; index >= 0; index -= 1) {
    const polarity = history[index].choicePolarity;
    if (polarity) return polarity;
  }
  return undefined;
}

function polarityFor(candidateKey: string, last: ChoicePolarity | undefined): ChoicePolarity {
  if (last === 'word-to-meaning') return 'meaning-to-word';
  if (last === 'meaning-to-word') return 'word-to-meaning';
  return candidateKey.length % 2 === 0 ? 'word-to-meaning' : 'meaning-to-word';
}

function sessionCounts(history: SelectionHistoryItem[]): Record<PracticeMode, number> {
  const counts = Object.fromEntries(PRACTICE_MODES.map((mode) => [mode, 0])) as Record<PracticeMode, number>;
  for (const item of history) {
    counts[item.mode] += 1;
  }
  return counts;
}

interface CandidatePenaltyContext {
  counts: Record<PracticeMode, number>;
  availableModes: Set<PracticeMode>;
  recent: SelectionHistoryItem[];
  lastThreeModes: Set<PracticeMode>;
  candidateCases: Set<string>;
  recentCases: Set<string>;
  last: SelectionHistoryItem | undefined;
  expectedModeCount: number;
}

function candidatePenaltyContext(
  candidates: PracticeSelection[],
  history: SelectionHistoryItem[],
): CandidatePenaltyContext {
  const availableModes = new Set<PracticeMode>();
  const candidateCases = new Set<string>();
  for (const candidate of candidates) {
    availableModes.add(candidate.mode);
    if (candidate.cloze?.blankCase) candidateCases.add(candidate.cloze.blankCase);
  }
  const recent = history.slice(-12);
  const recentCases = new Set<string>();
  for (const item of history.slice(-8)) {
    if (item.mode === 'cloze' && item.blankCase) recentCases.add(item.blankCase);
  }
  const total = Math.max(1, history.length);
  return {
    counts: sessionCounts(history),
    availableModes,
    recent,
    lastThreeModes: new Set(history.slice(-3).map((item) => item.mode)),
    candidateCases,
    recentCases,
    last: history.at(-1),
    expectedModeCount: total / Math.max(1, availableModes.size),
  };
}

function candidatePenalty(
  candidate: PracticeSelection,
  context: CandidatePenaltyContext,
  historyLength: number,
  clozeSoftCap: number,
  nowTime: number,
): number {
  if (candidate.lapsed) return -100_000;
  let penalty = 0;
  if (context.lastThreeModes.has(candidate.mode)) penalty += 18;
  if (historyLength < 8 && !context.counts[candidate.mode] && context.availableModes.size > 1) {
    penalty -= 45;
  }
  penalty -= Math.max(0, context.expectedModeCount - context.counts[candidate.mode]) * 3;

  if (candidate.mode === 'cloze' && context.recent.length >= 4) {
    const clozeRatio =
      context.recent.filter((item) => item.mode === 'cloze').length / context.recent.length;
    if (clozeRatio >= clozeSoftCap && candidate.due > nowTime) penalty += 35;
  }

  if (candidate.cloze) {
    if (context.candidateCases.size >= 3 && context.recentCases.size < 3) {
      penalty += candidate.cloze.blankCase && context.recentCases.has(candidate.cloze.blankCase) ? 16 : -12;
    }
    if (context.last?.sentenceFrameId === candidate.cloze.sentenceFrameId) penalty += 60;
  }
  return penalty;
}

function applySpacingFilters(
  pool: PracticeSelection[],
  history: SelectionHistoryItem[],
  wordRepeatWindow: number,
): PracticeSelection[] {
  const last = history.at(-1);
  let filtered = pool.filter(
    (candidate) => candidate.lapsed || !last || candidate.itemId !== last.itemId,
  );
  filtered = filtered.filter(
    (candidate) =>
      candidate.lapsed ||
      !candidate.cloze ||
      !last?.sentenceFrameId ||
      candidate.cloze.sentenceFrameId !== last.sentenceFrameId,
  );
  // A new mixed session can contain several independently-scheduled modes for
  // one lemma. When every eligible card is new, keep that lemma out until the
  // learner has seen the available variety; otherwise the fixed eight-card
  // window makes a small curated deck feel repetitive. Any due/lapsed card
  // keeps the established bounded window and its SRS priority.
  const spacingHistory = pool.every((candidate) => !candidate.cardState)
    ? history
    : history.slice(-wordRepeatWindow);
  const wordSpaced = filtered.filter(
    (candidate) =>
      candidate.lapsed ||
      !spacingHistory.some((item) => item.lemmaId === candidate.lemma.lemmaId),
  );
  return wordSpaced.length > 0 ? wordSpaced : filtered;
}

const URGENCY_BUCKET_MS = 4 * HOUR_MS;

function urgencyBucket(candidate: PracticeSelection, nowTime: number): number {
  if (candidate.lapsed) return -1_000_000_000;
  if (!candidate.cardState) return 1;
  return Math.floor((candidate.due - nowTime) / URGENCY_BUCKET_MS);
}

/**
 * Prefer items near the selected learner level. CEFR is a tiebreak only: due and
 * lapsed urgency still wins, higher/lower levels remain eligible, and an unknown
 * level receives no invented placement and sorts after known guidance.
 */
function levelMatchBias(candidate: PracticeSelection, deckLevel: string): number {
  const deckRank = cefrRank(deckLevel);
  const itemRank = cefrRank(candidate.indexItem.cefr);
  if (deckRank >= CEFR_LEVELS.length) return 0;
  if (itemRank >= CEFR_LEVELS.length) return CEFR_LEVELS.length * 2 + 1;
  // Prefer the learner's level, then the lower level when equally distant.
  return Math.abs(deckRank - itemRank) * 2 + (itemRank > deckRank ? 1 : 0);
}

function applyPoolFilter(
  pool: PracticeSelection[],
  poolFilter?: (candidate: PracticeSelection) => boolean,
): PracticeSelection[] {
  if (!poolFilter) return pool;
  return pool.filter(poolFilter);
}

function rankCandidates(
  pool: PracticeSelection[],
  history: SelectionHistoryItem[],
  clozeSoftCap: number,
  nowTime: number,
  deckLevel: string,
  sessionSeed: number | undefined,
): PracticeSelection | null {
  // Urgency is the PRIMARY sort key (lapsed first, then most-overdue); the soft
  // anti-monotony penalty is only a TIEBREAK within the same urgency bucket. Adding the
  // penalty to the urgency score (as before) let a +18–60 penalty leak across hour-buckets
  // and overtake a genuinely-more-due card — variety must never delay a due/lapsed card.
  const context = candidatePenaltyContext(pool, history);
  const ranked = pool.map((candidate) => ({
    candidate,
    urgency: urgencyBucket(candidate, nowTime),
    penalty: candidatePenalty(candidate, context, history.length, clozeSoftCap, nowTime),
    levelBias: levelMatchBias(candidate, deckLevel),
    seedHash: seededPracticeHash(sessionSeed, candidate.itemId),
  }));
  return (
    ranked.sort((left, right) => {
      return (
        left.urgency - right.urgency ||
        left.penalty - right.penalty ||
        left.levelBias - right.levelBias ||
        left.seedHash - right.seedHash ||
        left.candidate.itemId.localeCompare(right.candidate.itemId)
      );
    })[0]?.candidate ?? null
  );
}

function cachedSelection(
  selection: Omit<PracticeSelection, 'cardState' | 'due' | 'lapsed' | 'recallDirection' | 'choicePolarity'>,
): PracticeSelection {
  return {
    ...selection,
    cardState: null,
    due: 0,
    lapsed: false,
    recallDirection: 'uk-to-meaning',
    choicePolarity: 'word-to-meaning',
  };
}

function selectionSnapshot(selection: PracticeSelection): PracticeSelection {
  return { ...selection };
}

function buildStaticCandidates(deck: PracticeDeckData, modeFilter: PracticeModeFilter): PracticeSelection[] {
  const maps = deckMaps(deck);
  const candidates: PracticeSelection[] = [];

  for (const indexItem of deck.index) {
    const lemma = maps.lexemes.get(indexItem.lemmaId);
    if (!lemma) continue;
    const modes = indexItem.modes.filter(
      (mode): mode is PracticeMode =>
        isPracticeMode(mode) && isPracticeModeEnabled(mode) && (modeFilter === 'mixed' || mode === modeFilter),
    );
    for (const mode of modes) {
      if (mode === 'cloze') {
        for (const clozeId of indexItem.clozeIds) {
          const cloze = maps.cloze.get(clozeId);
          if (!cloze) continue;
          const key = cardKey(indexItem.lemmaId, 'cloze');
          candidates.push(
            cachedSelection({
              itemId: makeItemId(indexItem.lemmaId, mode, clozeId),
              lemma,
              indexItem,
              mode,
              cardKey: key,
              cloze,
            }),
          );
        }
        continue;
      }
      if (mode === 'stress') {
        const stress = maps.stress.get(indexItem.lemmaId);
        if (!stress) continue;
        const key = cardKey(indexItem.lemmaId, mode);
        candidates.push(
          cachedSelection({
            itemId: makeItemId(indexItem.lemmaId, mode, stress.stressId),
            lemma,
            indexItem,
            mode,
            cardKey: key,
            stress,
          }),
        );
        continue;
      }
      if (mode === 'classify') {
        const classify = maps.classify.get(indexItem.lemmaId);
        if (!classify || classify.sets.length === 0) continue;
        const key = cardKey(indexItem.lemmaId, mode);
        for (const set of classify.sets) {
          candidates.push(
            cachedSelection({
              itemId: makeItemId(indexItem.lemmaId, mode, `${classify.classifyId}:${set.setId}`),
              lemma,
              indexItem,
              mode,
              cardKey: key,
              classify,
              classifySetId: set.setId,
            }),
          );
        }
        continue;
      }
      if (mode === 'paradigm') {
        const items = maps.paradigm.get(indexItem.lemmaId) ?? [];
        for (const paradigm of items) {
          const key = cardKey(indexItem.lemmaId, mode);
          candidates.push(
            cachedSelection({
              itemId: makeItemId(indexItem.lemmaId, mode, paradigm.paradigmId),
              lemma,
              indexItem,
              mode,
              cardKey: key,
              paradigm,
            }),
          );
        }
        continue;
      }
      if (mode === 'synonym') {
        const items = maps.synonym.get(indexItem.lemmaId) ?? [];
        for (const synonym of items) {
          const key = cardKey(indexItem.lemmaId, mode);
          candidates.push(
            cachedSelection({
              itemId: makeItemId(indexItem.lemmaId, mode, synonym.synonymId),
              lemma,
              indexItem,
              mode,
              cardKey: key,
              synonym,
            }),
          );
        }
        continue;
      }
      if (mode === 'heritage') {
        const items = maps.heritage.get(indexItem.lemmaId) ?? [];
        for (const heritage of items) {
          candidates.push(
            cachedSelection({
              itemId: makeItemId(indexItem.lemmaId, mode, heritage.heritageId),
              lemma,
              indexItem,
              mode,
              cardKey: heritage.srsKey,
              heritage,
            }),
          );
        }
        continue;
      }
      if (mode === 'paronym') {
        const items = maps.paronym.get(indexItem.lemmaId) ?? [];
        for (const paronym of items) {
          candidates.push(
            cachedSelection({
              itemId: makeItemId(indexItem.lemmaId, mode, paronym.paronymId),
              lemma,
              indexItem,
              mode,
              cardKey: paronym.srsKey,
              paronym,
            }),
          );
        }
        continue;
      }
      if (mode === 'imperative') {
        const items = maps.imperative.get(indexItem.lemmaId) ?? [];
        for (const imperative of items) {
          candidates.push(
            cachedSelection({
              itemId: makeItemId(indexItem.lemmaId, mode, imperative.id),
              lemma,
              indexItem,
              mode,
              cardKey: imperative.srsKey || cardKey(indexItem.lemmaId, mode, imperative.slot),
              imperative,
            }),
          );
        }
        continue;
      }
      const key = cardKey(indexItem.lemmaId, mode);
      candidates.push(
        cachedSelection({
          itemId: makeItemId(indexItem.lemmaId, mode),
          lemma,
          indexItem,
          mode,
          cardKey: key,
        }),
      );
    }
  }

  return candidates;
}

function staticCandidatesFor(deck: PracticeDeckData, modeFilter: PracticeModeFilter): PracticeSelection[] {
  let byMode = staticCandidateCache.get(deck);
  if (!byMode) {
    byMode = new Map();
    staticCandidateCache.set(deck, byMode);
  }
  const cached = byMode.get(modeFilter);
  if (cached) return cached;
  const candidates = buildStaticCandidates(deck, modeFilter);
  byMode.set(modeFilter, candidates);
  return candidates;
}

function refreshedCandidates(
  deck: PracticeDeckData,
  state: LoadedSrsState,
  history: SelectionHistoryItem[],
  modeFilter: PracticeModeFilter,
  minRecognitionStability: number,
  nowTime: number,
): PracticeSelection[] {
  const candidates: PracticeSelection[] = [];
  const staticCandidates = staticCandidatesFor(deck, modeFilter);
  const clozeRecognition = new Map<string, boolean>();
  const recallDirection = lastRecallDirection(history);
  const choicePolarity = lastChoicePolarity(history);

  for (const candidate of staticCandidates) {
    if (candidate.mode === 'cloze' && modeFilter !== 'cloze') {
      let mastered = clozeRecognition.get(candidate.indexItem.lemmaId);
      if (mastered === undefined) {
        mastered = recognitionMastered(candidate.indexItem.lemmaId, state, minRecognitionStability);
        clozeRecognition.set(candidate.indexItem.lemmaId, mastered);
      }
      if (!mastered) continue;
    }
    const card = state.cards.get(candidate.cardKey) ?? null;
    candidate.cardState = card;
    candidate.due = card?.due ?? 0;
    candidate.lapsed = Boolean(card && card.lapses > 0 && card.due <= nowTime);
    candidate.recallDirection = directionFor(candidate.cardKey, recallDirection);
    candidate.choicePolarity = polarityFor(candidate.cardKey, choicePolarity);
    candidates.push(candidate);
  }

  return candidates;
}

export function selectNextPracticeItem(
  deck: PracticeDeckData,
  options: SelectPracticeOptions = {},
): PracticeSelection | null {
  const state = currentState();
  const nowTime = toTime(options.now ?? Date.now()) ?? Date.now();
  const history = options.history ?? [];
  const modeFilter = options.modeFilter ?? 'mixed';
  const minRecognitionStability = options.minRecognitionStability ?? DEFAULT_RECOGNITION_STABILITY;
  const clozeSoftCap = options.clozeSoftCap ?? 0.25;
  const dueWindowMs = options.dueWindowMs ?? 0;
  const wordRepeatWindow = Math.max(
    MIN_WORD_REPEAT_WINDOW,
    options.wordRepeatWindow ?? MIN_WORD_REPEAT_WINDOW,
  );
  const candidates = refreshedCandidates(
    deck,
    state,
    history,
    modeFilter,
    minRecognitionStability,
    nowTime,
  );

  const overduePool = applyPoolFilter(
    candidates.filter((candidate) => candidate.due <= nowTime),
    options.poolFilter,
  );
  const windowPool = applyPoolFilter(
    candidates.filter((candidate) => candidate.due <= nowTime + Math.max(dueWindowMs, WIDENED_DUE_WINDOW_MS)),
    options.poolFilter,
  );
  let scheduledPool = overduePool.length ? overduePool : windowPool;
  scheduledPool = applySpacingFilters(scheduledPool, history, wordRepeatWindow);
  if (!scheduledPool.length && windowPool.length) scheduledPool = windowPool;
  if (!scheduledPool.length) {
    const eligibleBorrowed = applyPoolFilter(
      candidates.filter((candidate) => candidate.due > nowTime),
      options.poolFilter,
    );
    const borrowedPool = eligibleBorrowed
      .sort((left, right) => {
        const dueWindowLeft = Math.floor(left.due / (12 * HOUR_MS));
        const dueWindowRight = Math.floor(right.due / (12 * HOUR_MS));
        if (dueWindowLeft !== dueWindowRight) {
          return dueWindowLeft - dueWindowRight;
        }
        if (options.sessionSeed !== undefined) {
          return (
            seededPracticeHash(options.sessionSeed, left.itemId) -
            seededPracticeHash(options.sessionSeed, right.itemId)
          );
        }
        return left.due - right.due;
      })
      .slice(0, Math.max(1, Math.min(12, eligibleBorrowed.length)));
    scheduledPool = applySpacingFilters(borrowedPool, history, wordRepeatWindow);
    if (!scheduledPool.length) scheduledPool = borrowedPool;
  }
  if (!scheduledPool.length) return null;

  const selection = rankCandidates(scheduledPool, history, clozeSoftCap, nowTime, deck.level, options.sessionSeed);
  return selection ? selectionSnapshot(selection) : null;
}

export function czNorm(value: string): string {
  return value
    .normalize('NFD')
    .replace(/\u0301/g, '')
    .replace(/[’ʼ`]/g, "'")
    .trim()
    .toLocaleLowerCase('uk-UA');
}

export function isWrongCaseAnswer(value: string, lemma: PracticeLexeme, cloze: PracticeClozeItem): boolean {
  // Identity inserts are dictionary-form recall, never case drills — do not
  // route wrong answers through the «put it in the nominative» path.
  if (!isCaseClozeDrill(cloze, lemma)) return false;
  const normalized = czNorm(value);
  if (!normalized || normalized === czNorm(cloze.form)) return false;
  if (normalized === czNorm(lemma.lemma)) return true;
  for (const caseForms of Object.values(lemma.paradigm.cases)) {
    for (const form of Object.values(caseForms)) {
      if (form && czNorm(form) === normalized && normalized !== czNorm(cloze.form)) return true;
    }
  }
  return false;
}

const NON_CASE_CLOZE_POS = new Set(['adv', 'prep', 'conj', 'part']);

/**
 * Case drills ask for an inflected form of a known dictionary headword.
 * Identity inserts blank the citation form itself (form ≈ lemma).
 */
export function isCaseClozeDrill(
  cloze: PracticeClozeItem,
  lemma: Pick<PracticeLexeme, 'lemma' | 'pos'>,
): boolean {
  // Document-imported clozes are in-context vocabulary insertions, not authored case drills
  if ('code' in cloze.caseRule && cloze.caseRule.code === 'document-context') {
    return false;
  }
  // Deterministic prompt heuristic: czNorm-equal answer is an insertion,
  // never a case drill. Likewise, VESUM indeclinable POS tags must not receive
  // case wording. Otherwise a changed form remains a case drill: authored clozes
  // carry case-rule feedback and their chips may distinguish case variants.
  const normalizedForm = czNorm(cloze.form);
  const normalizedLemma = czNorm(lemma.lemma);
  if (!normalizedForm || normalizedForm === normalizedLemma) return false;
  return !NON_CASE_CLOZE_POS.has((lemma.pos ?? '').trim().toLocaleLowerCase());
}

/** True when the blank is the same word the learner already knows they are drilling. */
export function isIdentityClozeInsert(
  cloze: PracticeClozeItem,
  lemma: Pick<PracticeLexeme, 'lemma' | 'pos'>,
): boolean {
  return !isCaseClozeDrill(cloze, lemma);
}

const CASE_LABEL_UK: Record<string, string> = {
  nominative: 'називний',
  genitive: 'родовий',
  dative: 'давальний',
  accusative: 'знахідний',
  instrumental: 'орудний',
  locative: 'місцевий',
  vocative: 'кличний',
};

function paradigmCaseForms(
  lemma: PracticeLexeme,
): Array<{ caseName: string; number: string; form: string }> {
  const out: Array<{ caseName: string; number: string; form: string }> = [];
  for (const [caseName, numbers] of Object.entries(lemma.paradigm.cases ?? {})) {
    if (!numbers) continue;
    // #7613: practice shards key cases in Ukrainian (e.g. `називний`); normalize
    // to the English keys the cloze/morphology logic compares against.
    const normalizedCase = UK_CASE_TO_KEY[caseName.trim().toLowerCase()] ?? caseName;
    for (const [number, form] of Object.entries(numbers)) {
      const trimmed = form?.trim();
      if (trimmed) out.push({ caseName: normalizedCase, number, form: trimmed });
    }
  }
  return out;
}

const UK_CASE_TO_KEY: Record<string, string> = {
  називний: 'nominative',
  родовий: 'genitive',
  давальний: 'dative',
  знахідний: 'accusative',
  орудний: 'instrumental',
  місцевий: 'locative',
  кличний: 'vocative',
  nominative: 'nominative',
  genitive: 'genitive',
  dative: 'dative',
  accusative: 'accusative',
  instrumental: 'instrumental',
  locative: 'locative',
  vocative: 'vocative',
};

/**
 * Collect non-citation morphology for a lemma from the lexeme paradigm **and**
 * other deck surfaces (paradigm drills, other cloze forms). Empty enrichment
 * paradigms are common; search the rest of the deck before giving up.
 */
export function collectLemmaMorphologyForms(
  lemma: PracticeLexeme,
  deck?: Pick<PracticeDeckData, 'cloze' | 'paradigm'> | null,
): Array<{ caseName: string; number: string; form: string }> {
  const out: Array<{ caseName: string; number: string; form: string }> = [];
  const seen = new Set<string>();
  const push = (caseName: string, number: string, form: string) => {
    const trimmed = form.trim();
    if (!trimmed) return;
    const key = `${caseName}\0${czNorm(trimmed)}`;
    if (seen.has(key)) return;
    seen.add(key);
    out.push({ caseName, number, form: trimmed });
  };

  for (const row of paradigmCaseForms(lemma)) {
    push(row.caseName, row.number, row.form);
  }

  if (!deck) return out;

  for (const cloze of deck.cloze ?? []) {
    if (cloze.lemmaId !== lemma.lemmaId) continue;
    const caseName =
      UK_CASE_TO_KEY[(cloze.blankCase || '').toLowerCase()] ?? (cloze.blankCase || 'oblique');
    push(caseName, 'singular', cloze.form);
    for (const opt of cloze.options ?? []) {
      if (opt.lemmaId === lemma.lemmaId && opt.label) {
        const optCase =
          UK_CASE_TO_KEY[(opt.case || '').toLowerCase()] ?? (opt.case || 'oblique');
        push(optCase, 'singular', opt.label);
      }
    }
  }

  for (const item of deck.paradigm ?? []) {
    if (item.lemmaId !== lemma.lemmaId) continue;
    const rawCase = item.slot?.case || '';
    const caseName =
      UK_CASE_TO_KEY[rawCase.toLowerCase()] ??
      UK_CASE_TO_KEY[rawCase] ??
      'oblique';
    const number = item.slot?.number === 'plural' ? 'plural' : 'singular';
    // #7613: only the drill answer (`item.form`) is an attested form of this
    // slot. Distractor `options[].label` entries are other slots' forms —
    // ingesting them under the answer's case fabricated nominative singulars
    // like plural «прикраси» on a називний/однина slot.
    if (item.form) push(caseName, number, item.form);
  }

  return out;
}

function pickParadigmForm(
  lemma: PracticeLexeme,
  caseName: string,
): string | null {
  // #7613: paradigm case keys may be Ukrainian (`називний`) or English
  // (`nominative`) depending on the shard — compare normalized keys.
  const wanted = UK_CASE_TO_KEY[caseName.trim().toLowerCase()] ?? caseName.trim();
  for (const [key, numbers] of Object.entries(lemma.paradigm.cases ?? {})) {
    if (!numbers) continue;
    const normalized = UK_CASE_TO_KEY[key.trim().toLowerCase()] ?? key.trim();
    if (normalized !== wanted) continue;
    return numbers.singular?.trim() || numbers.plural?.trim() || null;
  }
  return null;
}

function stablePickIndex(seed: string, modulo: number): number {
  if (modulo <= 0) return 0;
  let h = 0;
  for (let i = 0; i < seed.length; i += 1) {
    h = (h * 31 + seed.charCodeAt(i)) >>> 0;
  }
  return h % modulo;
}

function morphologyOptions(
  lemma: PracticeLexeme,
  answerCase: string,
  answerForm: string,
  formBank?: Array<{ caseName: string; number: string; form: string }>,
): PracticeClozeOption[] {
  const pos = lemma.pos ?? 'noun';
  const seen = new Set<string>([czNorm(answerForm)]);
  const options: PracticeClozeOption[] = [
    {
      optionId: `${lemma.lemmaId}:answer`,
      label: answerForm,
      lemmaId: lemma.lemmaId,
      kind: 'answer',
      case: answerCase,
      pos,
    },
  ];

  // Citation form as same-root distractor when it differs from the answer.
  if (czNorm(lemma.lemma) !== czNorm(answerForm)) {
    options.push({
      optionId: `${lemma.lemmaId}:lemma`,
      label: lemma.lemma,
      lemmaId: lemma.lemmaId,
      kind: 'same-root-lemma',
      case: 'nominative',
      pos,
    });
    seen.add(czNorm(lemma.lemma));
  }

  const bank = formBank ?? paradigmCaseForms(lemma);
  for (const row of bank) {
    if (options.length >= 4) break;
    const key = czNorm(row.form);
    if (seen.has(key)) continue;
    seen.add(key);
    options.push({
      optionId: `${lemma.lemmaId}:para:${row.caseName}:${row.number}:${key}`,
      label: row.form,
      lemmaId: lemma.lemmaId,
      kind: row.caseName === 'nominative' ? 'same-root-lemma' : 'decoy-oblique',
      case: row.caseName,
      pos,
    });
  }

  // Never fabricate non-word distractors (CF F1). Thin banks return short lists;
  // caller must abandon the upgrade rather than teach invented strings.
  return options;
}

/**
 * Turn a trivial identity insert into a real case/morphology drill for the same
 * lemma. Prefer non-base forms from the lexeme paradigm, then **search** the
 * rest of the practice deck (other cloze/paradigm surfaces) for declined forms.
 * Returns null when no non-citation morphology is available.
 */
export function upgradeIdentityClozeToMorphology(
  cloze: PracticeClozeItem,
  lemma: PracticeLexeme,
  deck?: Pick<PracticeDeckData, 'cloze' | 'paradigm'> | null,
): PracticeClozeItem | null {
  if (!isIdentityClozeInsert(cloze, lemma)) return cloze;
  if (NON_CASE_CLOZE_POS.has((lemma.pos ?? '').trim().toLocaleLowerCase())) return null;

  const formBank = collectLemmaMorphologyForms(lemma, deck);
  // #7613: blankCase arrives in English from the cloze shard but may be
  // Ukrainian in other surfaces — normalize before comparing to bank rows.
  const rawBlankCase = (cloze.blankCase || 'nominative').trim() || 'nominative';
  const blankCase = UK_CASE_TO_KEY[rawBlankCase.toLowerCase()] ?? rawBlankCase;
  const fromBlank =
    pickParadigmForm(lemma, blankCase) ||
    formBank.find((row) => row.caseName === blankCase && czNorm(row.form) !== czNorm(lemma.lemma))
      ?.form ||
    null;
  let caseName = blankCase;
  let form = fromBlank;
  // #7613: never keep the original textbook sentence under a different form
  // (stress-insensitive). Only the original blank word itself may keep its
  // frame; anything else falls through to the synthetic '___' frame below.
  let keepSentence = Boolean(
    fromBlank &&
      czNorm(fromBlank) === czNorm(cloze.form) &&
      czNorm(fromBlank) !== czNorm(lemma.lemma),
  );

  if (!keepSentence) {
    // Never use unresolved 'oblique' tags or invent a case (no genitive guess).
    // Prefer non-nominative known cases; fall back to any non-base form that
    // still has a concrete case label (may include nominative variants).
    const knownNonBase = (row: { form: string; caseName: string }) =>
      czNorm(row.form) !== czNorm(lemma.lemma) &&
      Boolean(row.caseName) &&
      row.caseName !== 'oblique';
    const nonNominative = formBank.filter(
      (row) => knownNonBase(row) && row.caseName !== 'nominative',
    );
    const anyKnownCase = formBank.filter((row) => knownNonBase(row));
    const pool = nonNominative.length > 0 ? nonNominative : anyKnownCase;
    if (pool.length === 0) return null;
    const pick = pool[stablePickIndex(cloze.clozeId, pool.length)]!;
    caseName = pick.caseName;
    form = pick.form;
    keepSentence = false;
  }

  if (!form || czNorm(form) === czNorm(lemma.lemma)) return null;

  const caseLabel = CASE_LABEL_UK[caseName] ?? caseName;
  const options = morphologyOptions(lemma, caseName, form, formBank);
  // Need four distinct real forms (answer + three distractors). No invented pads (CF F1).
  if (options.length < 4) {
    return null;
  }
  const rewritten: PracticeClozeItem = {
    ...cloze,
    form,
    blankCase: caseName,
    sentence: keepSentence && /_{3,}/.test(cloze.sentence) ? cloze.sentence : '___',
    clozeEn: keepSentence ? cloze.clozeEn : undefined,
    caseRule: {
      ruleId: `${caseName}-morphology`,
      case: caseName,
      caseLabel,
      trigger: 'lemma-focus-morphology',
      triggerLabel: 'відмінювання',
      feedback: `«${lemma.lemma}» → ${caseLabel}: ${form}`,
    },
    options,
    // Drop textbook attribution on synthetic frames so we do not pretend a
    // school page asked for a different case than the original extract.
    attribution: keepSentence ? cloze.attribution : undefined,
  };
  return rewritten;
}

/**
 * Lemma-focused practice (`?lemmaId=…`) already names the target word.
 * Identity clozes (blank = citation form) are trivial; upgrade them to
 * morphology/case drills when the paradigm allows, otherwise drop them.
 */
export function stripIdentityClozeForLemmaFocus(
  deck: PracticeDeckData,
  lemmaId: string,
): PracticeDeckData {
  const target = lemmaId.trim();
  if (!target) return deck;

  const clozeById = new Map(deck.cloze.map((item) => [item.clozeId, item]));
  const lexemeById = new Map(deck.lexemes.map((item) => [item.lemmaId, item]));
  const rewrittenCloze = new Map<string, PracticeClozeItem>();

  const index = deck.index
    .filter((item) => item.lemmaId === target)
    .map((item) => {
      const lexeme = lexemeById.get(item.lemmaId);
      if (!lexeme) {
        return {
          ...item,
          clozeIds: [],
          hasCloze: false,
          modes: item.modes.filter((mode) => mode !== 'cloze'),
        };
      }

      const keptIds: string[] = [];
      for (const clozeId of item.clozeIds) {
        const cloze = clozeById.get(clozeId);
        if (!cloze) continue;
        if (isCaseClozeDrill(cloze, lexeme)) {
          keptIds.push(clozeId);
          continue;
        }
        const upgraded = upgradeIdentityClozeToMorphology(cloze, lexeme, deck);
        if (upgraded) {
          rewrittenCloze.set(upgraded.clozeId, upgraded);
          keptIds.push(upgraded.clozeId);
        }
      }

      const modes =
        keptIds.length > 0 ? item.modes : item.modes.filter((mode) => mode !== 'cloze');

      return {
        ...item,
        clozeIds: keptIds,
        hasCloze: keptIds.length > 0,
        modes,
      };
    });

  if (rewrittenCloze.size === 0) {
    return { ...deck, index };
  }

  const cloze = deck.cloze.map((item) => rewrittenCloze.get(item.clozeId) ?? item);
  // Include any upgraded ids that were not in the original cloze list (should not happen).
  for (const [id, item] of rewrittenCloze) {
    if (!cloze.some((row) => row.clozeId === id)) cloze.push(item);
  }

  return { ...deck, index, cloze };
}

/**
 * Content fingerprint for lemma-focus strip freshness: clozeIds/modes alone are not
 * enough because upgradeIdentityClozeToMorphology keeps the same clozeId while
 * rewriting form/sentence/blankCase (CF: clozeAlreadyStripped content-blind).
 */
export function lemmaFocusClozeContentKey(deck: PracticeDeckData, lemmaId: string): string {
  const target = lemmaId.trim();
  if (!target) return '';
  const clozeById = new Map(deck.cloze.map((item) => [item.clozeId, item]));
  const item = deck.index.find((row) => row.lemmaId === target);
  if (!item) return '';
  const payload = item.clozeIds.map((clozeId) => {
    const cloze = clozeById.get(clozeId);
    if (!cloze) return `${clozeId}:missing`;
    return [
      clozeId,
      cloze.form,
      cloze.sentence,
      cloze.blankCase ?? '',
      (cloze.options ?? []).map((opt) => `${opt.kind}:${opt.label}`).join('|'),
    ].join('\t');
  });
  return [item.clozeIds.join('\0'), item.modes.join('\0'), ...payload].join('\n');
}

export function validateClozeOptions(cloze: PracticeClozeItem): string[] {
  const errors: string[] = [];
  if (cloze.options.length < 4) {
    errors.push('option set must contain at least four options');
  }
  const labels = cloze.options.map((option) => option.label);
  const normalized = labels.map(czNorm);
  if (new Set(normalized).size !== normalized.length) {
    errors.push('option labels must be unique after normalization');
  }
  const answerCount = normalized.filter((label) => label === czNorm(cloze.form)).length;
  if (answerCount !== 1) {
    errors.push('answer form must be present exactly once');
  }
  const accepted = new Set(
    [cloze.form, ...(cloze.acceptedAlt ?? [])]
      .filter((value): value is string => Boolean(value))
      .map(czNorm),
  );
  const distractorLeak = cloze.options.some(
    (option) => option.kind !== 'answer' && accepted.has(czNorm(option.label)),
  );
  if (distractorLeak) {
    errors.push('accepted alternate must not equal a distractor');
  }
  const obliqueTotal = cloze.options.filter((option) => option.case && option.case !== 'nominative').length;
  const obliqueDistractors = cloze.options.filter(
    (option) => option.kind !== 'answer' && option.case && option.case !== 'nominative',
  ).length;
  if (cloze.blankCase && cloze.blankCase !== 'nominative' && (obliqueTotal < 2 || obliqueDistractors < 1)) {
    errors.push('option set must contain the answer plus at least one oblique distractor');
  }
  const posValues = new Set(cloze.options.map((option) => option.pos).filter(Boolean));
  if (posValues.size > 1) {
    errors.push('option set must stay within one POS bucket');
  }
  const rootCounts = new Map<string, number>();
  for (const option of cloze.options) {
    rootCounts.set(option.lemmaId, (rootCounts.get(option.lemmaId) ?? 0) + 1);
  }
  const pairCount = [...rootCounts.values()].filter((count) => count >= 2).length;
  if (pairCount === 1) {
    errors.push('option set must not contain exactly one same-root pair');
  }
  const lengths = labels.map((label) => label.length);
  if (lengths.length && Math.max(...lengths) - Math.min(...lengths) > 12) {
    errors.push('option label lengths exceed bounded distribution');
  }
  return errors;
}

export function uaPlural(
  count: number,
  forms: { one: string; few: string; many: string } = {
    one: 'правильна',
    few: 'правильні',
    many: 'правильних',
  },
): string {
  const abs = Math.abs(count);
  const mod10 = abs % 10;
  const mod100 = abs % 100;
  if (mod100 >= 11 && mod100 <= 14) return forms.many;
  if (mod10 === 1) return forms.one;
  if (mod10 >= 2 && mod10 <= 4) return forms.few;
  return forms.many;
}

/**
 * Remove generated stress marks (combining acute U+0301) from a display form,
 * preserving original casing — mirrors `_strip_stress` in the deck generator.
 * Owner correction 2026-07-18 (#5433): accent glyphs render only for A1
 * scaffolding; A2+ default surfaces show the bare form. `lemmaPlain` is NOT
 * reused for this because it is casefolded for matching, not display.
 */
export function stripStressMarks(value: string): string {
  return value.normalize('NFD').replace(/́/g, '').normalize('NFC');
}

/**
 * #5432-7 relative last-seen phrase for the daily-row "why this word?" line.
 * Day boundaries are local midnights (учора = yesterday, not "24h ago").
 * Returns null when the timestamp is unusable, so the row shows the bare
 * state line instead of a broken phrase.
 */
export function formatLastSeenAgo(
  lastSeenAt: number,
  now: Date | number = Date.now(),
): { uk: string; en: string } | null {
  const nowTime = toTime(now) ?? Date.now();
  if (!Number.isFinite(lastSeenAt) || lastSeenAt > nowTime) return null;
  const midnightNow = localMidnightTimestamp(nowTime);
  const midnightThen = localMidnightTimestamp(lastSeenAt);
  const days = Math.max(0, Math.round((midnightNow - midnightThen) / 86_400_000));
  if (days <= 0) return { uk: 'сьогодні', en: 'today' };
  if (days === 1) return { uk: 'учора', en: 'yesterday' };
  if (days < 7) {
    const dayWord = uaPlural(days, { one: 'день', few: 'дні', many: 'днів' });
    return { uk: `${days} ${dayWord} тому`, en: `${days} days ago` };
  }
  if (days < 31) {
    const weeks = Math.floor(days / 7);
    if (weeks <= 1) return { uk: 'тиждень тому', en: 'a week ago' };
    const weekWord = uaPlural(weeks, { one: 'тиждень', few: 'тижні', many: 'тижнів' });
    return { uk: `${weeks} ${weekWord} тому`, en: `${weeks} weeks ago` };
  }
  const months = Math.floor(days / 30);
  if (months <= 1) return { uk: 'місяць тому', en: 'a month ago' };
  const monthWord = uaPlural(months, { one: 'місяць', few: 'місяці', many: 'місяців' });
  return { uk: `${months} ${monthWord} тому`, en: `${months} months ago` };
}

export function combinePracticeShards(
  indexShard: PracticeIndexShard,
  lexemeShard: PracticeLexemeShard,
  clozeShard?: PracticeClozeShard,
  modeShards: {
    stress?: PracticeStressShard;
    classify?: PracticeClassifyShard;
    paradigm?: PracticeParadigmShard;
    synonym?: PracticeSynonymShard;
    paronym?: PracticeParonymShard;
    heritage?: PracticeHeritageShard;
  } = {},
): PracticeDeckData {
  const deck: PracticeDeckData = {
    deckVersion: indexShard.deckVersion,
    level: indexShard.level,
    index: indexShard.items,
    lexemes: lexemeShard.lexemes,
    cloze: clozeShard?.cloze ?? [],
    stress: modeShards.stress?.stress ?? [],
    classify: modeShards.classify?.classify ?? [],
    paradigm: modeShards.paradigm?.paradigm ?? [],
    synonym: modeShards.synonym?.synonym ?? [],
    paronym: modeShards.paronym?.paronym ?? [],
    heritage: modeShards.heritage?.heritage ?? [],
    fixtureNote: indexShard.fixtureNote,
  };
  return MEANING_MODES_ENABLED ? deck : withoutDisabledPracticeModes(deck);
}

/**
 * Extend a base deck (initially the selected level only) with other level decks.
 * Produces a new deck object so WeakMap selector caches (#4656) key off the new identity.
 */
export function extendWithLowerDecks(base: PracticeDeckData, lowers: PracticeDeckData[]): PracticeDeckData {
  if (!lowers.length) return base;
  return {
    deckVersion: base.deckVersion || lowers[0]?.deckVersion || `cumulative-${base.level}`,
    level: base.level,
    index: [...base.index, ...lowers.flatMap((d) => d.index)],
    lexemes: [...base.lexemes, ...lowers.flatMap((d) => d.lexemes)],
    cloze: [...(base.cloze ?? []), ...lowers.flatMap((d) => d.cloze ?? [])],
    stress: [...(base.stress ?? []), ...lowers.flatMap((d) => d.stress ?? [])],
    classify: [...(base.classify ?? []), ...lowers.flatMap((d) => d.classify ?? [])],
    paradigm: [...(base.paradigm ?? []), ...lowers.flatMap((d) => d.paradigm ?? [])],
    synonym: [...(base.synonym ?? []), ...lowers.flatMap((d) => d.synonym ?? [])],
    paronym: [...(base.paronym ?? []), ...lowers.flatMap((d) => d.paronym ?? [])],
    heritage: [...(base.heritage ?? []), ...lowers.flatMap((d) => d.heritage ?? [])],
    imperative: [...(base.imperative ?? []), ...lowers.flatMap((d) => d.imperative ?? [])],
    fixtureNote: base.fixtureNote ?? lowers.find((d) => d.fixtureNote)?.fixtureNote,
  };
}

/** Returns whether an itemId built from a prior selection is still present after a live pool merge. */
export function itemIdPresentInDeck(deck: PracticeDeckData, itemId: string): boolean {
  if (!itemId) return false;
  const parts = itemId.split(':');
  const lemmaId = parts[0];
  const mode = parts[1] as PracticeMode | undefined;
  if (mode && !isPracticeModeEnabled(mode)) return false;
  const idxItem = deck.index.find((i) => i.lemmaId === lemmaId);
  if (!idxItem || !mode) return false;
  if (mode === 'cloze') {
    return !!idxItem.hasCloze || (idxItem.clozeIds?.length ?? 0) > 0;
  }
  return idxItem.modes.includes(mode);
}

export function isPracticeNewCard(card: CardState | null | undefined): boolean {
  if (!card) return true;
  return card.reps === 0 && card.state === State.New;
}

export function isDueReviewCard(card: CardState | null | undefined, nowTime: number): boolean {
  if (!card || isPracticeNewCard(card)) return false;
  return card.due <= nowTime;
}

export function countDueReviewCards(
  index: PracticeIndexItem[],
  now: Date | number = Date.now(),
): number {
  const state = currentState();
  const nowTime = toTime(now) ?? Date.now();
  let count = 0;
  for (const item of index) {
    for (const mode of item.modes) {
      if (!isPracticeMode(mode)) continue;
      const card = state.cards.get(cardKey(item.lemmaId, mode));
      if (isDueReviewCard(card, nowTime)) count += 1;
    }
  }
  return count;
}

export function countAvailableNewCards(
  index: PracticeIndexItem[],
  now: Date | number = Date.now(),
): number {
  const state = currentState();
  const nowTime = toTime(now) ?? Date.now();
  let count = 0;
  for (const item of index) {
    for (const mode of item.modes) {
      if (!isPracticeMode(mode)) continue;
      const card = state.cards.get(cardKey(item.lemmaId, mode));
      if (isPracticeNewCard(card) && (!card || card.due <= nowTime)) count += 1;
    }
  }
  return count;
}

export function readNewCardsDailyState(
  storage: StorageLike = resolveStorage(),
  dateKey = todayDateKey(),
): NewCardsDailyState {
  try {
    const raw = storage.getItem(PRACTICE_NEW_CARDS_KEY);
    if (!raw) return { date: dateKey, count: 0 };
    const parsed = JSON.parse(raw) as Partial<NewCardsDailyState>;
    if (parsed.date !== dateKey || typeof parsed.count !== 'number') {
      return { date: dateKey, count: 0 };
    }
    return { date: dateKey, count: parsed.count };
  } catch {
    return { date: dateKey, count: 0 };
  }
}

export function writeNewCardsDailyState(
  state: NewCardsDailyState,
  storage: StorageLike = resolveStorage(),
): void {
  try {
    storage.setItem(PRACTICE_NEW_CARDS_KEY, JSON.stringify(state));
  } catch {
    // Best-effort persistence.
  }
}

export function todayDateKey(date = new Date()): string {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

export function computeSessionScope(
  index: PracticeIndexItem[],
  budget: SessionBudget,
  options: {
    now?: Date | number;
    newPerSession?: number;
    newPerDay?: number;
    dailyNewCount?: number;
  } = {},
): SessionScopeStats {
  const now = options.now ?? Date.now();
  const newPerSession = options.newPerSession ?? DEFAULT_NEW_PER_SESSION;
  const newPerDay = options.newPerDay ?? DEFAULT_NEW_PER_DAY;
  const dailyNewCount = options.dailyNewCount ?? readNewCardsDailyState(resolveStorage(), todayDateKey(new Date(now))).count;
  const dueReviews = countDueReviewCards(index, now);
  const availableNew = countAvailableNewCards(index, now);
  const remainingDailyNew = Math.max(0, newPerDay - dailyNewCount);
  const maxNew = Math.min(newPerSession, remainingDailyNew, availableNew);
  if (budget === 'until-zero') {
    const plannedTotal = dueReviews + maxNew;
    return {
      dueReviews,
      plannedNew: maxNew,
      plannedTotal,
      estimatedMinutes: Math.max(1, Math.ceil((plannedTotal * SESSION_ITEM_ESTIMATE_SEC) / 60)),
    };
  }
  const reviewSlots = Math.min(dueReviews, budget);
  const newSlots = Math.min(maxNew, Math.max(0, budget - reviewSlots));
  const plannedTotal = reviewSlots + newSlots;
  return {
    dueReviews,
    plannedNew: newSlots,
    plannedTotal,
    estimatedMinutes: Math.max(1, Math.ceil((plannedTotal * SESSION_ITEM_ESTIMATE_SEC) / 60)),
  };
}

export function computeTodayRingDenominator(
  index: PracticeIndexItem[],
  options: {
    now?: Date | number;
    newPerDay?: number;
    dailyNewCount?: number;
  } = {},
): number {
  const now = options.now ?? Date.now();
  const newPerDay = options.newPerDay ?? DEFAULT_NEW_PER_DAY;
  const dailyNewCount = options.dailyNewCount ?? readNewCardsDailyState(resolveStorage(), todayDateKey(new Date(now))).count;
  const dueReviews = countDueReviewCards(index, now);
  const availableNew = countAvailableNewCards(index, now);
  const remainingDailyNew = Math.max(0, newPerDay - dailyNewCount);
  return dueReviews + Math.min(remainingDailyNew, availableNew);
}

export function buildSessionPoolConstraintState(options: {
  plannedReviews: number;
  reviewsCompleted: number;
  sessionNewIntroduced: number;
  newPerSession?: number;
  newPerDay?: number;
  dailyNewCount?: number;
}): SessionPoolConstraintState {
  const newPerSession = options.newPerSession ?? DEFAULT_NEW_PER_SESSION;
  const newPerDay = options.newPerDay ?? DEFAULT_NEW_PER_DAY;
  const dailyNewCount = options.dailyNewCount ?? 0;
  const newRemainingSession = Math.max(0, newPerSession - options.sessionNewIntroduced);
  const newRemainingDaily = Math.max(0, newPerDay - dailyNewCount);
  const reviewsSatisfied =
    options.plannedReviews <= 0 || options.reviewsCompleted >= options.plannedReviews;
  return {
    allowNewInPool: reviewsSatisfied && newRemainingSession > 0 && newRemainingDaily > 0,
    newRemainingSession,
    newRemainingDaily,
    sessionNewIntroduced: options.sessionNewIntroduced,
  };
}

export function sessionPoolAllowsCandidate(
  candidate: PracticeSelection,
  constraints: SessionPoolConstraintState,
): boolean {
  if (!isPracticeNewCard(candidate.cardState)) return true;
  if (!constraints.allowNewInPool) return false;
  if (constraints.newRemainingDaily <= 0) return false;
  if (constraints.newRemainingSession <= 0) return false;
  return true;
}

export function formatFsrsIntervalUk(from: Date, to: Date): string {
  const deltaMs = Math.max(0, to.getTime() - from.getTime());
  const minutes = Math.max(1, Math.round(deltaMs / (60 * 1000)));
  if (minutes < 60) return `${minutes} хв`;
  const days = Math.max(1, Math.round(deltaMs / DAY_MS));
  if (days < 30) return `${days} д`;
  const months = Math.max(1, Math.round(days / 30));
  return `${months} міс`;
}

const FSRS_RATING_ORDER: PracticeRating[] = ['again', 'hard', 'good', 'easy'];

export function previewRatingIntervals(
  lemmaId: string,
  mode: PracticeMode,
  now: Date | number = Date.now(),
): Record<PracticeRating, string> {
  const reviewDate = now instanceof Date ? now : new Date(now);
  const state = currentState();
  const scheduler = fsrs(state.settings.params);
  const existing = state.cards.get(cardKey(lemmaId, mode));
  const fsrsCard = existing ? fsrsCardFromState(existing) : createEmptyCard(reviewDate);
  const records = scheduler.repeat(fsrsCard, reviewDate);
  const previews = {} as Record<PracticeRating, string>;
  for (const rating of FSRS_RATING_ORDER) {
    const grade = RATING_TO_FSRS[rating];
    const record = records[grade];
    previews[rating] = formatFsrsIntervalUk(reviewDate, record.card.due);
  }
  return previews;
}

function isPracticeModeFilter(value: unknown): value is PracticeModeFilter {
  return value === 'mixed' || isPracticeMode(value);
}

const znoSessionSchema = z.object({
  version: z.literal(1),
  contentRevision: z.string(),
  queue: z.array(z.string()),
  answers: z.array(z.tuple([z.string(), z.number().int().nonnegative()])),
  repetitions: z.array(z.tuple([z.string(), z.number().int().nonnegative()])),
  retryUsed: z.boolean(),
  phase: z.discriminatedUnion('kind', [
    z.object({ kind: z.literal('summary') }),
    ...(['first', 'retry', 'review'] as const).map((kind) => z.object({
      kind: z.literal(kind),
      items: z.array(z.string()).nonempty(),
      index: z.number().int().nonnegative(),
      selectedIndex: z.number().int().nonnegative().nullable(),
    })),
  ]),
});

export type ZnoSessionSnapshot = z.infer<typeof znoSessionSchema>;

/** Frozen unique due IDs followed by bounded new IDs; future cards never qualify. */
export function selectZnoSessionTaskIds(
  taskIds: readonly string[],
  dueOnly = false,
): string[] {
  const cards = loadState().cards;
  const ids = [...new Set(taskIds)];
  const due = ids.filter((id) => {
    const card = cards.get(cardKey(id, 'choice'));
    return card !== undefined && card.due <= Date.now();
  }).sort((left, right) =>
    (cards.get(cardKey(left, 'choice'))?.due ?? 0) - (cards.get(cardKey(right, 'choice'))?.due ?? 0));
  if (dueOnly) return due.slice(0, ZNO_DUE_SESSION_BUDGET);
  return [...due, ...ids.filter((id) => !cards.has(cardKey(id, 'choice'))).slice(0, DEFAULT_NEW_PER_SESSION)];
}

export function readZnoSessionSnapshot(deckId: string):
  | { kind: 'empty' }
  | { kind: 'invalid' }
  | { kind: 'saved'; snapshot: ZnoSessionSnapshot } {
  const key = ZNO_SESSION_STORAGE_KEY + deckId;
  try {
    const storage = resolveStorage();
    const raw = memoryStorage.getItem(key) ?? storage.getItem(key);
    if (!raw) return { kind: 'empty' };
    const parsed = znoSessionSchema.safeParse(JSON.parse(raw));
    return parsed.success ? { kind: 'saved', snapshot: parsed.data } : { kind: 'invalid' };
  } catch {
    return { kind: 'invalid' };
  }
}

/** Retain the newest snapshot in memory on failure, including an overlay remount. */
export function writeZnoSessionSnapshot(deckId: string, snapshot: ZnoSessionSnapshot): boolean {
  const key = ZNO_SESSION_STORAGE_KEY + deckId;
  const raw = JSON.stringify(snapshot);
  const storage = resolveStorage();
  try {
    storage.setItem(key, raw);
    if (storage === memoryStorage) return false;
    memoryStorage.removeItem(key);
    return !activeState || (!activeState.flags.storageWriteFailed && activeStorage !== memoryStorage)
      || persistWithQuotaRecovery(activeState, storage, Date.now()).ok;
  } catch {
    memoryStorage.setItem(key, raw);
    return false;
  }
}

function parsePracticeSessionSnapshot(value: unknown): PracticeSessionSnapshot | null {
  try {
    const parsed = value as Partial<PracticeSessionSnapshot>;
    if (
      !parsed ||
      typeof parsed !== 'object' ||
      typeof parsed.sessionSeed !== 'number' ||
      !Array.isArray(parsed.history) ||
      (typeof parsed.budget !== 'number' && parsed.budget !== 'until-zero') ||
      typeof parsed.completed !== 'number' ||
      !isPracticeModeFilter(parsed.modeFilter) ||
      typeof parsed.level !== 'string' ||
      typeof parsed.deckId !== 'string' ||
      typeof parsed.dateSeed !== 'number' ||
      typeof parsed.startedAt !== 'number'
    ) {
      return null;
    }
    return parsed as PracticeSessionSnapshot;
  } catch {
    return null;
  }
}

/**
 * Read the mode-indexed session store. A pre-mode-scoping legacy snapshot is accepted
 * and placed under its own stored mode; the next write upgrades it to the current envelope.
 * (A legacy snapshot predates `deckId`/`dateSeed` too, so in practice it now fails
 * `parsePracticeSessionSnapshot` and is discarded — a fresh start, same as any other
 * schema mismatch.)
 */
export function readPracticeSessionSnapshots(
  storage: StorageLike = resolveStorage(),
): PracticeSessionSnapshots {
  try {
    const raw = storage.getItem(PRACTICE_SESSION_STORAGE_KEY);
    if (!raw) return {};
    const parsed = JSON.parse(raw) as unknown;
    const legacySnapshot = parsePracticeSessionSnapshot(parsed);
    if (legacySnapshot) return { [legacySnapshot.modeFilter]: legacySnapshot };

    const persisted = parsed as Partial<PersistedPracticeSessionSnapshots>;
    if (
      !persisted ||
      typeof persisted !== 'object' ||
      persisted.version !== 2 ||
      !persisted.byMode ||
      typeof persisted.byMode !== 'object' ||
      Array.isArray(persisted.byMode)
    ) {
      return {};
    }

    const snapshots: PracticeSessionSnapshots = {};
    for (const [mode, candidate] of Object.entries(persisted.byMode)) {
      if (!isPracticeModeFilter(mode)) continue;
      const snapshot = parsePracticeSessionSnapshot(candidate);
      if (snapshot?.modeFilter === mode) snapshots[mode] = snapshot;
    }
    return snapshots;
  } catch {
    return {};
  }
}

export function readPracticeSessionSnapshot(
  mode: PracticeModeFilter,
  storage: StorageLike = resolveStorage(),
): PracticeSessionSnapshot | null {
  return readPracticeSessionSnapshots(storage)[mode] ?? null;
}

export function writePracticeSessionSnapshot(
  mode: PracticeModeFilter,
  snapshot: PracticeSessionSnapshot | null,
  storage: StorageLike = resolveStorage(),
): void {
  try {
    const snapshots = readPracticeSessionSnapshots(storage);
    if (snapshot && snapshot.modeFilter !== mode) return;
    if (snapshot) {
      snapshots[mode] = snapshot;
    } else {
      delete snapshots[mode];
    }
    if (Object.keys(snapshots).length === 0) {
      storage.removeItem(PRACTICE_SESSION_STORAGE_KEY);
      return;
    }
    const persisted: PersistedPracticeSessionSnapshots = { version: 2, byMode: snapshots };
    storage.setItem(PRACTICE_SESSION_STORAGE_KEY, JSON.stringify(persisted));
  } catch {
    // Best-effort persistence.
  }
}

export function clearPracticeSessionSnapshots(storage: StorageLike = resolveStorage()): void {
  try {
    storage.removeItem(PRACTICE_SESSION_STORAGE_KEY);
  } catch {
    // Best-effort persistence.
  }
}

export interface PracticeSessionIdentity {
  level: string;
  deckId: string;
  dateSeed: number;
}

/**
 * `expected` is the pool the learner is CURRENTLY set up for (level, deck filter, and
 * today's date seed). A snapshot drawn from a different pool — a stale level, a deck
 * filter that has since changed, or a session left over from a previous day — is never
 * resumable: it must fail closed to a fresh start rather than silently replay against
 * whatever pool happens to be active now (F2, PR #5837 review).
 */
export function isPracticeSessionResumable(
  snapshot: PracticeSessionSnapshot | null,
  now: Date | number = Date.now(),
  expected?: PracticeSessionIdentity,
): boolean {
  if (!snapshot) return false;
  if (!isPracticeModeEnabled(snapshot.modeFilter) ||
      snapshot.history.some((item) => !isPracticeModeEnabled(item.mode)) ||
      snapshot.unresolvedCardKeys?.some((key) => !isPracticeModeEnabled(parseCardKey(key)?.mode ?? 'mixed'))) return false;
  if (
    expected &&
    (snapshot.level !== expected.level ||
      snapshot.deckId !== expected.deckId ||
      snapshot.dateSeed !== expected.dateSeed)
  ) {
    return false;
  }
  const nowTime = toTime(now) ?? Date.now();
  if (nowTime - snapshot.startedAt >= SESSION_RESUME_MAX_MS) return false;
  const plannedTotal = snapshot.plannedTotal ?? snapshot.budget;
  if (typeof plannedTotal === 'number' && snapshot.completed >= plannedTotal) {
    const unresolved = snapshot.unresolvedCardKeys?.length ?? 0;
    if (unresolved === 0) return false;
  }
  return true;
}

export function nextDuePreviewTime(now: Date | number = Date.now()): Date | null {
  const state = currentState();
  const nowTime = toTime(now) ?? Date.now();
  let nextDue: number | null = null;
  for (const card of state.cards.values()) {
    if (card.due <= nowTime) continue;
    if (nextDue === null || card.due < nextDue) nextDue = card.due;
  }
  return nextDue === null ? null : new Date(nextDue);
}

export type SessionCompletionDecision = 'continue' | 'extend' | 'summary' | 'summary-with-deferred';

export function resolveSessionCompletion(options: {
  completed: number;
  plannedTotal: number;
  extensionUsed: number;
  unresolvedCount: number;
  maxExtension?: number;
}): SessionCompletionDecision {
  const maxExtension = options.maxExtension ?? SESSION_CLOSURE_EXTENSION_MAX;
  const target = options.plannedTotal + options.extensionUsed;
  if (options.completed < target) return 'continue';
  if (options.unresolvedCount > 0 && options.extensionUsed < maxExtension) return 'extend';
  if (options.unresolvedCount > 0) return 'summary-with-deferred';
  return 'summary';
}

function dailyPracticeDeckStorageKey(date: string, level: CefrLevel): string {
  return `${date}:${level}`;
}

function localMidnightTimestamp(timestamp: number): number {
  const date = new Date(timestamp);
  date.setHours(0, 0, 0, 0);
  return date.getTime();
}

function isValidDailyPracticeDeckOrigin(value: unknown): value is 'due' | 'new' {
  return value === 'due' || value === 'new';
}

function isValidDailyPracticeDeckExampleProvenance(
  value: unknown,
): value is NonNullable<DailyPracticeDeckItem['exampleProvenance']> {
  if (!value || typeof value !== 'object') return false;
  const source = value as Record<string, unknown>;
  if (source.source !== 'textbook' && source.source !== 'ulp') return false;
  if (typeof source.label !== 'string' || !source.label) return false;
  if (source.locator !== undefined && typeof source.locator !== 'string') return false;
  if (source.title !== undefined && typeof source.title !== 'string') return false;
  return true;
}

function normalizeDailyPracticeDeckSnapshot(
  value: unknown,
): DailyPracticeDeckSnapshot | null {
  if (!value || typeof value !== 'object') return null;
  const source = value as Record<string, unknown>;
  // #5852: bumped from 1 to 2 when items started carrying their own display
  // payload — a v1-shaped snapshot has no lemma/gloss/example, so it is
  // discarded here (never migrated) and the caller rebuilds a fresh v2 one.
  if (source.version !== 2) return null;
  if (typeof source.date !== 'string' || !source.date) return null;
  if (typeof source.deckVersion !== 'string' || !source.deckVersion) return null;
  if (typeof source.createdAt !== 'number' || !Number.isFinite(source.createdAt)) return null;
  const level = source.level;
  if (typeof level !== 'string' || !CEFR_LEVELS.includes(level as CefrLevel)) return null;
  const rawItems = source.items;
  if (!Array.isArray(rawItems) || rawItems.length === 0) return null;
  const items: DailyPracticeDeckItem[] = [];
  for (const raw of rawItems) {
    if (!raw || typeof raw !== 'object') return null;
    const item = raw as Record<string, unknown>;
    if (typeof item.lemmaId !== 'string' || !item.lemmaId) return null;
    if (!isValidDailyPracticeDeckOrigin(item.origin)) return null;
    if (typeof item.lemma !== 'string' || !item.lemma) return null;
    if (typeof item.gloss !== 'string' && item.gloss !== null) return null;
    if (typeof item.hasAtlasEntry !== 'boolean' && item.hasAtlasEntry !== undefined) return null;
    if (typeof item.cefr !== 'string' && item.cefr !== null) return null;
    if (typeof item.pos !== 'string' && item.pos !== null) return null;
    const example =
      typeof item.example === 'string' || item.example === null ? item.example : undefined;
    const exampleEn =
      typeof item.exampleEn === 'string' || item.exampleEn === null ? item.exampleEn : undefined;
    const exampleProvenance =
      item.exampleProvenance === null || isValidDailyPracticeDeckExampleProvenance(item.exampleProvenance)
        ? (item.exampleProvenance as DailyPracticeDeckItem['exampleProvenance'] | null)
        : undefined;
    const etymology =
      typeof item.etymology === 'string' || item.etymology === null ? item.etymology : undefined;
    items.push({
      lemmaId: item.lemmaId,
      origin: item.origin,
      lemma: item.lemma,
      gloss: item.gloss,
      ...(item.hasAtlasEntry !== undefined ? { hasAtlasEntry: item.hasAtlasEntry } : {}),
      cefr: item.cefr,
      pos: item.pos,
      ...(example !== undefined ? { example } : {}),
      ...(exampleEn !== undefined ? { exampleEn } : {}),
      ...(exampleProvenance !== undefined ? { exampleProvenance } : {}),
      ...(etymology !== undefined ? { etymology } : {}),
    });
  }
  return {
    version: 2,
    date: source.date,
    level: level as CefrLevel,
    deckVersion: source.deckVersion,
    createdAt: source.createdAt,
    items,
  };
}

export function validateDailyPracticeDeckSnapshot(
  value: unknown,
  date: string,
  level: CefrLevel,
  deckVersion: string,
): DailyPracticeDeckSnapshot | null {
  const snapshot = normalizeDailyPracticeDeckSnapshot(value);
  if (!snapshot) return null;
  if (
    snapshot.date !== date ||
    snapshot.level !== level ||
    snapshot.deckVersion !== deckVersion
  ) {
    return null;
  }
  const seen = new Set<string>();
  for (const item of snapshot.items) {
    if (seen.has(item.lemmaId)) return null;
    seen.add(item.lemmaId);
  }
  return snapshot;
}

function cefrRank(cefr: string | null | undefined): number {
  const rank = CEFR_LEVELS.indexOf(cefr as CefrLevel);
  return rank >= 0 ? rank : CEFR_LEVELS.length;
}

export function selectDailyPracticeDeckItems(
  indexItems: PracticeIndexItem[],
  cards: ReadonlyMap<string, CardState> | null | undefined,
  now: Date | number = Date.now(),
): DailyPracticeDeckItem[] {
  const nowTime = toTime(now) ?? Date.now();
  const seen = new Set<string>();
  const dueLemmas: Array<{
    lemmaId: string;
    lemma: string;
    earliestDue: number;
    cefr: string | null;
    newOrder: number;
  }> = [];
  const newLemmas: Array<{ lemmaId: string; lemma: string; cefr: string | null; newOrder: number }> = [];

  for (const item of indexItems) {
    const { lemmaId, lemma, cefr, newOrder, modes } = item;
    if (seen.has(lemmaId)) continue;
    seen.add(lemmaId);

    let isDue = false;
    let earliestDue = Number.POSITIVE_INFINITY;
    let allNewOrAbsent = true;
    for (const mode of modes) {
      if (!isPracticeMode(mode)) continue;
      const card = cards?.get(cardKey(lemmaId, mode)) ?? null;
      if (isDueReviewCard(card, nowTime)) {
        isDue = true;
        earliestDue = Math.min(earliestDue, card!.due);
      }
      if (!isPracticeNewCard(card)) {
        allNewOrAbsent = false;
      }
    }

    if (isDue) {
      dueLemmas.push({ lemmaId, lemma, earliestDue, cefr, newOrder });
    } else if (allNewOrAbsent) {
      newLemmas.push({ lemmaId, lemma, cefr, newOrder });
    }
  }

  dueLemmas.sort((left, right) => {
    return (
      left.earliestDue - right.earliestDue ||
      cefrRank(left.cefr) - cefrRank(right.cefr) ||
      left.newOrder - right.newOrder ||
      left.lemmaId.localeCompare(right.lemmaId)
    );
  });
  newLemmas.sort((left, right) => {
    return (
      cefrRank(left.cefr) - cefrRank(right.cefr) ||
      left.newOrder - right.newOrder ||
      left.lemmaId.localeCompare(right.lemmaId)
    );
  });

  const combined: DailyPracticeDeckItem[] = [
    ...dueLemmas.map((entry) => ({
      lemmaId: entry.lemmaId,
      origin: 'due' as const,
      lemma: entry.lemma,
      gloss: null,
      cefr: entry.cefr,
      pos: null,
    })),
    ...newLemmas.map((entry) => ({
      lemmaId: entry.lemmaId,
      origin: 'new' as const,
      lemma: entry.lemma,
      gloss: null,
      cefr: entry.cefr,
      pos: null,
    })),
  ];
  return combined.slice(0, DAILY_PRACTICE_DECK_SIZE);
}

/**
 * Design delta 2026-07-26 (D2): the Words-of-the-Day zone's featured set is now
 * chosen by `pickDaily` over `/lexicon/daily-pool.json`, not by SRS due/new
 * priority — but each featured lemma still shows an honest due/new marker. This
 * classifies ONE already-chosen lemma (reusing the exact due-card check from
 * `selectDailyPracticeDeckItems`) instead of selecting *which* lemmas qualify.
 */
export function classifyDailyPracticeOrigin(
  lemmaId: string,
  indexItems: PracticeIndexItem[],
  cards: ReadonlyMap<string, CardState> | null | undefined,
  now: Date | number = Date.now(),
): 'due' | 'new' {
  const nowTime = toTime(now) ?? Date.now();
  const item = indexItems.find((entry) => entry.lemmaId === lemmaId);
  if (!item) return 'new';
  for (const mode of item.modes) {
    if (!isPracticeMode(mode)) continue;
    const card = cards?.get(cardKey(lemmaId, mode)) ?? null;
    if (isDueReviewCard(card, nowTime)) return 'due';
  }
  return 'new';
}

export function buildDailyPracticeDeckSnapshot(
  indexItems: PracticeIndexItem[],
  cards: ReadonlyMap<string, CardState> | null | undefined,
  options: {
    level: CefrLevel;
    deckVersion: string;
    date?: string;
    now?: Date | number;
  },
): DailyPracticeDeckSnapshot {
  const nowTime = toTime(options.now ?? Date.now()) ?? Date.now();
  return {
    version: 2,
    date: options.date ?? todayDateKey(new Date(nowTime)),
    level: options.level,
    deckVersion: options.deckVersion,
    createdAt: nowTime,
    items: selectDailyPracticeDeckItems(indexItems, cards, nowTime),
  };
}

export function refillDailyPracticeDeckSnapshot(
  saved: unknown,
  indexItems: PracticeIndexItem[],
  cards: ReadonlyMap<string, CardState> | null | undefined,
  options: {
    date: string;
    level: CefrLevel;
    deckVersion: string;
    now?: Date | number;
  },
): DailyPracticeDeckSnapshot {
  const nowTime = toTime(options.now ?? Date.now()) ?? Date.now();
  const validated = validateDailyPracticeDeckSnapshot(
    saved,
    options.date,
    options.level,
    options.deckVersion,
  );
  if (!validated) {
    return buildDailyPracticeDeckSnapshot(indexItems, cards, {
      level: options.level,
      deckVersion: options.deckVersion,
      date: options.date,
      now: nowTime,
    });
  }

  const validIndexIds = new Set(indexItems.map((item) => item.lemmaId));
  const kept: DailyPracticeDeckItem[] = [];
  const seen = new Set<string>();
  for (const item of validated.items) {
    if (!validIndexIds.has(item.lemmaId)) continue;
    if (seen.has(item.lemmaId)) continue;
    seen.add(item.lemmaId);
    kept.push(item);
  }

  const remainingSlots = DAILY_PRACTICE_DECK_SIZE - kept.length;
  if (remainingSlots <= 0) {
    return {
      ...validated,
      createdAt: nowTime,
      items: kept,
    };
  }

  const excluded = new Set(seen);
  const refill = selectDailyPracticeDeckItems(
    indexItems.filter((item) => !excluded.has(item.lemmaId)),
    cards,
    nowTime,
  );
  const refillItems = refill.slice(0, remainingSlots);

  return {
    version: 2,
    date: options.date,
    level: options.level,
    deckVersion: options.deckVersion,
    createdAt: nowTime,
    items: [...kept, ...refillItems],
  };
}

interface PersistedDailyPracticeDecks {
  version: 1;
  byKey: Record<string, DailyPracticeDeckSnapshot>;
}

export function readDailyPracticeDeckSnapshot(
  storage: StorageLike = resolveStorage(),
  date: string = todayDateKey(),
  level: CefrLevel = 'A1',
  deckVersion?: string,
): DailyPracticeDeckSnapshot | null {
  try {
    const raw = storage.getItem(DAILY_PRACTICE_DECK_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as unknown;
    const persisted = parsed as Partial<PersistedDailyPracticeDecks>;
    if (
      !persisted ||
      typeof persisted !== 'object' ||
      persisted.version !== 1 ||
      !persisted.byKey ||
      typeof persisted.byKey !== 'object' ||
      Array.isArray(persisted.byKey)
    ) {
      return null;
    }
    const key = dailyPracticeDeckStorageKey(date, level);
    const candidate = persisted.byKey[key];
    if (!candidate) return null;
    if (deckVersion !== undefined) {
      return validateDailyPracticeDeckSnapshot(candidate, date, level, deckVersion);
    }
    return normalizeDailyPracticeDeckSnapshot(candidate);
  } catch {
    return null;
  }
}

export function writeDailyPracticeDeckSnapshot(
  snapshot: DailyPracticeDeckSnapshot,
  storage: StorageLike = resolveStorage(),
): void {
  try {
    const raw = storage.getItem(DAILY_PRACTICE_DECK_KEY);
    let persisted: PersistedDailyPracticeDecks = { version: 1, byKey: {} };
    if (raw) {
      const parsed = JSON.parse(raw) as unknown;
      const candidate = parsed as Partial<PersistedDailyPracticeDecks>;
      if (
        candidate &&
        typeof candidate === 'object' &&
        candidate.version === 1 &&
        candidate.byKey &&
        typeof candidate.byKey === 'object' &&
        !Array.isArray(candidate.byKey)
      ) {
        persisted = candidate as PersistedDailyPracticeDecks;
      }
    }
    const key = dailyPracticeDeckStorageKey(snapshot.date, snapshot.level);
    persisted.byKey[key] = snapshot;
    storage.setItem(DAILY_PRACTICE_DECK_KEY, JSON.stringify(persisted));
  } catch {
    // Best-effort persistence.
  }
}

export function deriveDailyPracticeRows(
  snapshot: DailyPracticeDeckSnapshot,
  cards: ReadonlyMap<string, CardState> | null | undefined,
  reviews: ReviewLogEntry[],
  now: Date | number = Date.now(),
): { pendingDue: DailyPracticeRowState[]; pendingNew: DailyPracticeRowState[]; done: DailyPracticeRowState[] } {
  const nowTime = toTime(now) ?? Date.now();
  const threshold = Math.max(localMidnightTimestamp(nowTime), snapshot.createdAt);
  const latestByLemma = new Map<string, { review: number; rating: PracticeRating }>();
  const lastSeenByLemma = new Map<string, number>();
  for (const review of reviews) {
    const seen = lastSeenByLemma.get(review.lemmaId);
    if (seen === undefined || review.review > seen) {
      lastSeenByLemma.set(review.lemmaId, review.review);
    }
    if (review.review <= threshold) continue;
    const existing = latestByLemma.get(review.lemmaId);
    if (!existing || review.review > existing.review) {
      latestByLemma.set(review.lemmaId, { review: review.review, rating: review.rating });
    }
  }

  const successful = new Set<string>();
  for (const [lemmaId, latest] of latestByLemma.entries()) {
    if (latest.rating !== 'again') {
      successful.add(lemmaId);
    }
  }

  const pendingDue: DailyPracticeRowState[] = [];
  const pendingNew: DailyPracticeRowState[] = [];
  const done: DailyPracticeRowState[] = [];

  for (const item of snapshot.items) {
    const lastSeenAt = lastSeenByLemma.get(item.lemmaId) ?? null;
    if (successful.has(item.lemmaId)) {
      done.push({ item, state: 'done', lastSeenAt });
    } else if (item.origin === 'due') {
      pendingDue.push({ item, state: 'due', lastSeenAt });
    } else {
      pendingNew.push({ item, state: 'new', lastSeenAt: null });
    }
  }

  return { pendingDue, pendingNew, done };
}

export function countDailyPracticeDone(
  snapshot: DailyPracticeDeckSnapshot,
  reviews: ReviewLogEntry[],
  now: Date | number = Date.now(),
): number {
  return deriveDailyPracticeRows(snapshot, null, reviews, now).done.length;
}
