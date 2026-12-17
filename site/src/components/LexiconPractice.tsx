import { type CSSProperties, type ReactElement, type ReactNode, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import MatchUp, { type MatchPair } from './MatchUp';
import { parseMarkdown, seededShuffle, shuffle } from '../../../packages/activity-kit/src/components/utils';
import PracticeDailyDeck from './PracticeDailyDeck';
import PracticeErrorBoundary from './PracticeErrorBoundary';
import PracticeFlashcard from './PracticeFlashcard';
import { practiceDisplayGloss, practiceHeritageBoxes } from '../lib/lexicon/practice-shard-fetch';
import { dictionaryExerciseCounts, filterPracticeExercises } from '../lib/lexicon/practice-withdrawals';
import PracticeFormRail, { type FormRailVerdict } from './PracticeFormRail';
import PracticeSessionSummary, { type SessionMissItem, type SessionSummaryStats } from './PracticeSessionSummary';
import PracticeStress from './PracticeStress';
import { ErrorCorrectionItem } from './ErrorCorrection';
import { FillInQuestion } from './FillIn';
import { MarkTheWordsActivity } from './MarkTheWords';
import { UnjumbleQuestion } from './Unjumble';
import ChromeText, { ChromeDual } from '../lib/i18n/ChromeText';
import { CHROME_STRINGS, type ChromeKey } from '../lib/i18n/chrome';
import {
  DEFAULT_NEW_PER_DAY,
  DAILY_PRACTICE_DECK_SIZE,
  PUBLISHED_PRACTICE_LEVELS,
  SRS_STORAGE_FULL_WARNING,
  SRS_STORAGE_UNAVAILABLE_WARNING,
  buildSessionPoolConstraintState,
  classifyDailyPracticeOrigin,
  clearPracticeSessionSnapshots,
  combinePracticeShards,
  deriveDailyPracticeRows,
  extendWithLowerDecks,
  itemIdPresentInDeck,
  computeSessionScope,
  czNorm,
  isCaseClozeDrill,
  isPracticeNewCard,
  isPracticeSessionResumable,
  isPracticeModeEnabled,
  MEANING_MODES_ENABLED,
  isPracticeStorageEphemeral,
  isWrongCaseAnswer,
  loadState,
  masteredCount,
  nextDuePreviewTime,
  parseCardKey,
  previewRatingIntervals,
  rateCard,
  recentSessionHistory,
  resolveSessionCompletion,
  readNewCardsDailyState,
  readPracticeSessionSnapshots,
  selectNextPracticeItem,
  seededAnswerIndex,
  sessionPoolAllowsCandidate,
  lemmaFocusClozeContentKey,
  stripIdentityClozeForLemmaFocus,
  stripStressMarks,
  withoutDisabledPracticeModes,
  uaPlural,
  validateClozeOptions,
  writeNewCardsDailyState,
  writePracticeSessionSnapshot,
  type ChoicePolarity,
  type DailyPracticeDeckSnapshot,
  type PracticeClozeItem,
  type PracticeClozeShard,
  type PracticeDeckData,
  type PracticeHeritageItem,
  type PracticeHeritageShard,
  type PracticeImperativeErrorCode,
  type PracticeImperativeItem,
  type PracticeImperativeSlot,
  type PracticeParonymItem,
  type PracticeParonymShard,
  type PracticeIndexItem,
  type PracticeIndexShard,
  type PracticeLexeme,
  type PracticeLexemeShard,
  type PracticeModeFilter,
  type PracticeRating,
  type PracticeSelection,
  type PracticeSessionIdentity,
  type PracticeSessionSnapshot,
  type PracticeSessionSnapshots,
  type PracticeStressItem,
  type ReviewLogEntry,
  type ReviewMeta,
  type SelectionHistoryItem,
  type SessionBudget,
  type SessionScopeStats,
  type PracticeClassifySet,
} from '../lib/lexicon/srs';
import { ensureReviewEventLogReady } from '../lib/lexicon/review-events';
import {
  focusModeForWeakness,
  matchesWeakness,
  weakCaseChips,
  type WeakArea,
} from '../lib/lexicon/weak-areas';
import {
  CEFR_LEVELS,
  LEARNER_LEVEL_STORAGE_KEY,
  calculateModeLevelRequirement,
  firstUkrainianLetter,
  isCefrAtLeast,
  normalizeCefrLevel,
  parseCefrLevel,
  type CefrLevel,
  type ModeLevelRequirement,
  type UkrainianLetter,
} from '../lib/lexicon/levels';
import { dateSeed, deckSeed, pickDaily, reRollSeed, type DailyWord } from '../lib/lexicon/daily';
import { pickDailyForLevel } from '../lib/lexicon/daily-card';
import {
  filterTeacherClozeItems,
  getArtifactPracticeDeck,
  getCachedLowercaseLemmaKeySet,
  getTeacherLessonVirtualDeck,
  getTeacherTableVirtualDeck,
  readLocalCustomSets,
  saveLocalCustomSet,
  deleteLocalCustomSet,
  type CustomSet,
} from '../lib/lexicon/custom-decks';
import { syncCustomSetsToDrive, requestGoogleAccessToken, setInMemoryAccessToken, getInMemoryAccessToken, isGoogleSyncConfigured } from '../lib/lexicon/google-drive-sync';
import ReportProblemAction from './practice/ReportProblemAction';
import { selectionReport } from '../lib/lexicon/practice-report-selection';
import { bindDailyReport } from '../lib/lexicon/practice-report-daily';
import { usablePracticeSentenceEnglish } from '../lib/lexicon/practice-sentence-en';
import { heritageMatchPairSource, selectHeritagePracticePresentation, type HeritagePracticeContext } from '../lib/lexicon/practice-activity-adapters';
import { type SearchRow } from '../lib/lexicon/search';
import { withholdUnsourcedDescription } from '../lib/lexicon/unsourced-description';
import {
  appendDrillFields,
  concatDrillFields,
  fetchPracticeDrillFields,
  getShardJson,
  isMissingShard,
} from '../lib/lexicon/practice-shard-fetch';
import { LexiconCustomDeckManager } from './LexiconCustomDeckManager';
import TeacherDeckPractice from './practice/TeacherDeckPractice';
import { loadTeacherDeck } from '../lib/lexicon/teacher-deck';
import ZnoPractice, { ZNO_PRACTICE_DECK_META, type ZnoSessionControls } from './ZnoPractice';
import { useZnoPracticeOverlay, ZNO_MODE_META } from './useZnoPracticeOverlay';
import ErrorCorrectionPractice from './ErrorCorrectionPractice';
import { useErrorCorrectionPracticeOverlay } from './useErrorCorrectionPracticeOverlay';
import cultureErrorCorrectionsData from '../data/practice-error-corrections.json';
import {
  ALL_NUMBERS,
  ALL_UKRAINIAN_CASES,
  CASE_LABELS_MAP,
  CASE_PRESETS,
  NUMBER_LABELS_MAP,
  detectPreset,
  loadCaseFilter,
  matchesCaseFilter,
  saveCaseFilter,
  type CaseFilterState,
  type CasePresetId,
  type UkrainianCaseKey,
  type UkrainianNumberKey,
} from '../lib/lexicon/case-filter';
import MechanicsPractice from './practice/MechanicsPractice';
import SettingsDrawer from './practice/SettingsDrawer';
import PracticeTrackTabs, { type PracticeTrackId } from './practice/PracticeTrackTabs';
import VocabularyTrack from './practice/VocabularyTrack';
import GrammarTrack from './practice/GrammarTrack';
import CoursesTrack from './practice/CoursesTrack';
import {
  ALL_MECHANICS_POS_KEYS,
  MECHANICS_DECK_META,
  loadMechanicsDeck,
  type MechanicsPosKey,
  type NormalizedMechanicsCard,
} from '../lib/lexicon/mechanics-deck-loader';


/**
 * Practice chrome labels — pure locale via ChromeText CSS (data-chrome-locale).
 * A1 English scaffolding is for item content glosses only (#5503), never dual chrome.
 */
function PracticeChromeLabel({ k }: { k: ChromeKey }): ReactElement {
  return <ChromeText k={k} />;
}

/** Dynamic chrome phrases (interpolated numbers) — pure locale via CSS, never slash-dual. */
function PracticeChromeDual({ uk, en }: { uk: string; en: string }): ReactElement {
  return <ChromeDual en={en} uk={uk} />;
}

interface AtlasDeckMatch {
  lemma: string;
  slug: string;
  gloss: string | null;
  cefr: string | null;
}

interface DeckKeyResolution {
  practice: PracticeLexeme | null;
  atlas: AtlasDeckMatch | null;
}

function cleanDeckKey(key: string): string {
  return key.replace(/\(.*?\)/g, '').trim() || key;
}

function keyLookupVariants(key: string): string[] {
  return Array.from(new Set([key, cleanDeckKey(key)].map((value) => value.toLocaleLowerCase())));
}

function practiceLexemesByKey(lexemes: readonly PracticeLexeme[]): Map<string, PracticeLexeme> {
  const byKey = new Map<string, PracticeLexeme>();
  for (const entry of lexemes) {
    byKey.set(entry.lemmaId.toLocaleLowerCase(), entry);
    byKey.set(entry.lemma.toLocaleLowerCase(), entry);
  }
  return byKey;
}

function searchRowsByKey(rows: readonly SearchRow[]): Map<string, SearchRow> {
  const byKey = new Map<string, SearchRow>();
  for (const entry of rows) {
    byKey.set(entry.s.toLocaleLowerCase(), entry);
    byKey.set(entry.l.toLocaleLowerCase(), entry);
  }
  return byKey;
}

/**
 * Resolve deck keys through the practice cores first, then Atlas's prefix shards.
 * The complete index is deliberately reserved for a missing/broken shard manifest
 * or a shard lookup that cannot find an exact key: it is a compatibility fallback,
 * not the normal custom-deck transport.
 */
async function resolveDeckKeyMetadata(
  lemmaKeys: readonly string[],
  lexemes: readonly PracticeLexeme[],
  cache: Map<string, Promise<unknown>>,
): Promise<Map<string, DeckKeyResolution>> {
  const practiceByKey = practiceLexemesByKey(lexemes);
  const resolutions = new Map<string, DeckKeyResolution>();
  const unresolved: string[] = [];

  for (const key of lemmaKeys) {
    const practice = keyLookupVariants(key)
      .map((variant) => practiceByKey.get(variant))
      .find((entry): entry is PracticeLexeme => Boolean(entry)) ?? null;
    resolutions.set(key, { practice, atlas: null });
    if (!practice) unresolved.push(key);
  }

  // The common case is a deck entirely covered by the practice cores. Do not
  // download any Atlas index artifact in that case.
  if (unresolved.length === 0) return resolutions;

  // Resolve unresolved custom-deck keys from the per-letter Atlas browse shards
  // (`/lexicon/browse/{letter}.json`). Soft-empty on any fault: this path only
  // resolves optional glosses for custom-deck keys and never fails a session.
  const browsePaths = Array.from(
    new Set(
      unresolved.flatMap((key) =>
        keyLookupVariants(key)
          .map((variant) => firstUkrainianLetter(variant))
          .filter((letter): letter is UkrainianLetter => letter !== null)
          .map((letter) => `/lexicon/browse/${encodeURIComponent(letter)}.json`),
      ),
    ),
  );
  const rows = (
    await Promise.all(
      browsePaths.map((path) => getShardJson<SearchRow[]>(path, cache).catch(() => [])),
    )
  ).flat();

  const atlasByKey = searchRowsByKey(rows);
  for (const key of unresolved) {
    const atlasRow = keyLookupVariants(key)
      .map((variant) => atlasByKey.get(variant))
      .find((entry): entry is SearchRow => Boolean(entry));
    if (!atlasRow) continue;
    const gloss = cleanGloss(withholdUnsourcedDescription(atlasRow.g) ?? '');
    resolutions.set(key, {
      practice: null,
      atlas: {
        lemma: atlasRow.l,
        slug: atlasRow.s,
        // Search-index text can be a dictionary definition. Only retain the
        // same concise first-sense labels eligible for practice cards.
        gloss: isPhraseGloss(gloss) ? null : gloss,
        cefr: atlasRow.c ?? null,
      },
    });
  }
  return resolutions;
}

function ensureDeckCustomSetCoverage(
  deck: PracticeDeckData,
  lemmaKeys: string[],
  resolutions: ReadonlyMap<string, DeckKeyResolution>,
): PracticeDeckData {
  if (!deck || !lemmaKeys || lemmaKeys.length === 0) return deck;
  const existingIndexLemmas = new Set<string>();
  for (const item of deck.index ?? []) {
    existingIndexLemmas.add(item.lemmaId.toLocaleLowerCase());
    existingIndexLemmas.add(item.lemma.toLocaleLowerCase());
  }
  const newIndexItems: PracticeIndexItem[] = [];
  const newLexemes: PracticeLexeme[] = [];

  const clozeByLemma = new Map<string, string[]>();
  for (const c of deck.cloze ?? []) {
    const key1 = (c.lemmaId || '').toLowerCase();
    const key2 = (c.lemma || '').toLowerCase();
    if (key1) {
      if (!clozeByLemma.has(key1)) clozeByLemma.set(key1, []);
      clozeByLemma.get(key1)!.push(c.clozeId);
    }
    if (key2 && key2 !== key1) {
      if (!clozeByLemma.has(key2)) clozeByLemma.set(key2, []);
      clozeByLemma.get(key2)!.push(c.clozeId);
    }
  }

  let indexModified = false;
  const updatedIndex = (deck.index ?? []).map((item) => {
    const keyLower = item.lemmaId.toLowerCase();
    const customClozeIds = clozeByLemma.get(keyLower) ?? [];
    if (customClozeIds.length === 0) return item;

    const mergedClozeIds = Array.from(new Set([...(item.clozeIds ?? []), ...customClozeIds]));
    const hasCloze = mergedClozeIds.length > 0;
    const modesSet = new Set(item.modes ?? []);
    modesSet.add('flashcards');
    if (hasCloze) modesSet.add('cloze');

    const nextModes = Array.from(modesSet) as PracticeIndexItem['modes'];
    const modesChanged = nextModes.length !== (item.modes ?? []).length;
    const clozeIdsChanged = mergedClozeIds.length !== (item.clozeIds ?? []).length;
    const hasClozeChanged = hasCloze !== item.hasCloze;

    if (modesChanged || clozeIdsChanged || hasClozeChanged) {
      indexModified = true;
      return {
        ...item,
        clozeIds: mergedClozeIds,
        hasCloze,
        modes: nextModes,
      };
    }
    return item;
  });

  let orderCounter = (deck.index ?? []).length + 1;
  for (const key of lemmaKeys) {
    const keyLower = key.toLowerCase();
    if (!existingIndexLemmas.has(keyLower)) {
      existingIndexLemmas.add(keyLower);
      const cleanKey = cleanDeckKey(key);
      const atlas = resolutions.get(key)?.atlas ?? null;
      const matchedClozeIds = clozeByLemma.get(keyLower) ?? [];
      const hasCloze = matchedClozeIds.length > 0;

      // Learner-layout P0-3 / Opus P0-2: an unmatched custom-deck key has no resolved
      // practice-core content — claiming the full mode list here promised exercises
      // (e.g. a "5" on the Heritage card) that the active session then couldn't
      // deliver, landing the learner in an instant empty-mode dead end. Only claim
      // the modes this key actually resolves content for; other modes appear once
      // real shard data resolves them (same honesty rule as the built shards).
      newIndexItems.push({
        lemmaId: atlas?.slug ?? key,
        lemma: atlas?.lemma ?? cleanKey,
        cefr: atlas?.cefr ?? null,
        modes: hasCloze ? ['flashcards', 'cloze'] : ['flashcards'],
        hasCloze,
        clozeIds: matchedClozeIds,
        newOrder: orderCounter++,
      });

      newLexemes.push({
        lemmaId: atlas?.slug ?? key,
        lemma: atlas?.lemma ?? cleanKey,
        lemmaPlain: atlas?.lemma ?? cleanKey,
        ipa: null,
        gloss: atlas?.gloss ?? cleanKey,
        pos: null,
        cefr: atlas?.cefr ?? null,
        heritage: null,
        severity: null,
        paradigm: { cases: {} },
      });
    }
  }

  if (newIndexItems.length === 0 && !indexModified) return deck;

  return {
    ...deck,
    index: [...updatedIndex, ...newIndexItems],
    lexemes: [...(deck.lexemes ?? []), ...newLexemes],
  };
}


interface LexiconPracticeProps {
  deckLevel?: string;
  shardBaseUrl?: string;
  initialDeck?: PracticeDeckData | PracticeLexeme[];
  initialMode?: PracticeModeFilter;
  autoStart?: boolean;
}

interface StreakState {
  version: 1;
  current: number;
  lastPracticeDate: string | null;
}

interface ChoiceOption {
  label: string;
  correct: boolean;
  kind?: 'answer' | 'calque' | 'distractor';
  /** Imperative misconception metadata carried from the shard (#8159). */
  code?: PracticeImperativeErrorCode;
  explanationUk?: string;
  explanationEn?: string;
}

/**
 * Shared className + data-* attrs for every `.mc-opt` choice button (classify,
 * paradigm, synonym, word-to-meaning choice, paronym, heritage). Marks the
 * learner's own pick — right or wrong — not just the correct answer: before
 * this, a wrong pick rendered identically to an untouched distractor and the
 * learner could not tell which option they had chosen (#6620).
 */
function mcOptionAttrs(option: ChoiceOption, answerLocked: boolean, selected: boolean) {
  const correct = answerLocked && option.correct;
  const wrong = answerLocked && selected && !option.correct;
  const classes = ['mc-opt'];
  if (selected) classes.push('selected');
  if (correct) classes.push('correct');
  if (wrong) classes.push('wrong');
  return {
    className: classes.join(' '),
    'data-selected': selected ? 'true' : undefined,
    'data-correct': correct ? 'true' : undefined,
    'data-wrong': wrong ? 'true' : undefined,
  } as const;
}

interface HeritageFeedback {
  kind: 'correct' | 'calque' | 'wrong';
  textUk: string;
  textEn?: string;
  citations?: string[];
}

function heritageSeverityLabel(severity: PracticeHeritageItem['severity']): { uk: string; en: string } {
  return severity === 'russianism'
    ? { uk: 'Російська калька', en: 'Russian calque' }
    : { uk: 'Лексичне збагачення', en: 'Vocabulary enrichment' };
}

/**
 * Correct/wrong teaching feedback shown under a locked drill: paronym distinctions
 * plus the generic choice/classify/stress feedback (#6722 — those three used to lock
 * with only a red ✗/green outline and no explanatory sentence).
 */
interface DrillFeedback {
  kind: 'correct' | 'wrong';
  textUk: string;
  textEn?: string;
}

interface ClozeFeedback {
  kind: 'correct' | 'case-miss' | 'wrong-word';
  textUk: string;
  textEn?: string;
}

/** Result of scoring an item, carried until the learner completes/advances it. */
interface CompletionOutcome {
  nextUnresolved: Set<string>;
  nextDeferred: PracticeLexeme[];
}

const STREAK_KEY = 'lu-lexicon-practice-streak';
const DAILY_REROLL_KEY = 'lu-lexicon-daily-reroll';
const MASTERED_THRESHOLD = 21;
type SessionPhase = 'idle' | 'active' | 'summary';

// Load/error chrome strings live in CHROME_STRINGS (practice.loadError / retry / poolMiss).

function makePracticeSessionSeed(): number {
  return (Date.now() ^ Math.floor(Math.random() * 4294967296)) >>> 0;
}

const CASE_GLOSSES: Record<string, string> = {
  'називний': 'nominative',
  'родовий': 'genitive',
  'давальний': 'dative',
  'знахідний': 'accusative',
  'орудний': 'instrumental',
  'місцевий': 'locative',
  'кличний': 'vocative',
  'однина': 'singular',
  'множина': 'plural',
  'чоловічий': 'masculine',
  'жіночий': 'feminine',
  'середній': 'neuter',
  'рід': 'gender',
  'відмінок': 'case',
};

function translateGrammarTerm(ukLabel: string): string {
  if (!ukLabel) return '';
  const norm = ukLabel.toLowerCase().trim();
  const parts = norm.split(/[\s,]+/);
  if (norm.includes('відмінок')) {
    const caseName = parts.find(p => p !== 'відмінок' && p !== 'і' && CASE_GLOSSES[p]);
    const caseEn = caseName ? CASE_GLOSSES[caseName] : '';
    const otherParts = parts.filter(p => p !== 'відмінок' && p !== caseName).map(p => CASE_GLOSSES[p] || p);
    if (caseEn) {
      const caseStr = `${caseEn} case`;
      return otherParts.length > 0 ? `${caseStr}, ${otherParts.join(', ')}` : caseStr;
    }
  }

  if (norm.includes('рід')) {
    const genderName = parts.find(p => p !== 'рід' && CASE_GLOSSES[p]);
    const genderEn = genderName ? CASE_GLOSSES[genderName] : '';
    const otherParts = parts.filter(p => p !== 'рід' && p !== genderName).map(p => CASE_GLOSSES[p] || p);
    if (genderEn) {
      const genderStr = `${genderEn} gender`;
      return otherParts.length > 0 ? `${genderStr}, ${otherParts.join(', ')}` : genderStr;
    }
  }

  const translatedParts = parts.map(part => {
    if (CASE_GLOSSES[part]) return CASE_GLOSSES[part];
    for (const [uk, en] of Object.entries(CASE_GLOSSES)) {
      if (part.includes(uk)) return en;
    }
    return part;
  });

  return translatedParts.join(', ');
}

function translateStorageWarning(warning: string | null): { uk: string; en: string } | null {
  if (!warning) return null;
  if (warning.includes('переповнене') || warning.includes('SRS_STORAGE_FULL_WARNING')) {
    return {
      uk: 'Прогрес не зберігається — сховище переповнене',
      en: 'Progress not saved — storage is full',
    };
  }
  if (warning.includes('сховище браузера') || warning === SRS_STORAGE_UNAVAILABLE_WARNING) {
    return {
      uk: SRS_STORAGE_UNAVAILABLE_WARNING,
      en: 'Progress suspended until browser storage becomes available.',
    };
  }
  return { uk: warning, en: warning };
}

const RATING_LABELS: Record<PracticeRating, { uk: string; en: string }> = {
  again: { uk: 'Ще раз', en: 'Again' },
  hard: { uk: 'Важко', en: 'Hard' },
  good: { uk: 'Добре', en: 'Good' },
  easy: { uk: 'Легко', en: 'Easy' },
};

type VisiblePracticeModeFilter = Extract<
  PracticeModeFilter,
  | 'mixed'
  | 'flashcards'
  | 'matching'
  | 'choice'
  | 'cloze'
  | 'stress'
  | 'classify'
  | 'paradigm'
  | 'synonym'
  | 'paronym'
  | 'heritage'
  | 'imperative'
>;

/** Track 1 (Vocabulary): Core drills focusing on word acquisition and retrieval */
const VOCAB_MODE_ORDER: VisiblePracticeModeFilter[] = [
  'mixed',
  'flashcards',
  'cloze',
  'matching',
  'choice',
];

/** Track 1 (Lexical Relations): Nuanced relationships between Ukrainian words */
const LEXICAL_RELATIONS_ORDER: VisiblePracticeModeFilter[] = [
  'synonym',
  'paronym',
  'heritage',
];

/** Track 2 (Grammar & Parts of Speech): Morphological, declension, stress & POS drills */
const GRAMMAR_MODE_ORDER: VisiblePracticeModeFilter[] = [
  'paradigm',
  'imperative',
  'stress',
  'classify',
];

/**
 * All practice mode cards across tracks.
 * Derived directly from the 3 progressive disclosure tracks to guarantee
 * 100% coverage parity and prevent orphan mode additions.
 */
const MODE_CARD_ORDER: VisiblePracticeModeFilter[] = [
  ...VOCAB_MODE_ORDER,
  ...LEXICAL_RELATIONS_ORDER,
  ...GRAMMAR_MODE_ORDER,
];

const GRAMMAR_FOCUS_TAGS: Record<string, { uk: string; en: string }> = {
  paradigm: { uk: 'Іменник', en: 'Noun' },
  imperative: { uk: 'Дієслово', en: 'Verb' },
  stress: { uk: 'Фонетика', en: 'Phonetics' },
  classify: { uk: 'Частини мови', en: 'Parts of speech' },
};

const MODE_META: Record<
  VisiblePracticeModeFilter,
  {
    title: string;
    en: string;
    description: string;
    descriptionEn: string;
    step: string;
    stepEn: string;
    accent: 'blue' | 'teal' | 'purple' | 'orange';
  }
> = {
  mixed: {
    title: 'Мікс',
    en: 'Mixed',
    description: 'Чергуйте картки, добір, вибір і пропуски, щоб не звикати до одного типу підказки.',
    descriptionEn: 'Rotate flashcards, matching, choice, and fill-in-the-blank options to avoid getting used to a single prompt type.',
    step: 'Змішана сесія',
    stepEn: 'Mixed session',
    accent: 'orange',
  },
  flashcards: {
    title: 'Флешкартки',
    en: 'Flashcards',
    description: 'Картка за карткою з інтервальним повторенням. Згадайте значення, тоді оцініть відповідь.',
    descriptionEn: 'Card by card with spaced repetition. Recall the meaning, then rate your response.',
    step: 'Розпізнавання',
    stepEn: 'Recognition',
    accent: 'blue',
  },
  matching: {
    title: 'Добір пар',
    en: 'Matching',
    description: 'З’єднайте українські слова з їхніми значеннями для швидкого закріплення зв’язків.',
    descriptionEn: 'Connect Ukrainian words with their meanings to quickly reinforce associations.',
    step: 'Зіставлення',
    stepEn: 'Matching',
    accent: 'teal',
  },
  choice: {
    title: 'Вибір',
    en: 'Choice',
    description: 'Оберіть правильне значення або слово серед близьких варіантів з цієї ж колоди.',
    descriptionEn: 'Select the correct meaning or word from close alternatives within the same deck.',
    step: 'Перевірка',
    stepEn: 'Verification',
    accent: 'purple',
  },
  cloze: {
    title: 'Пропуск',
    en: 'Cloze',
    description: 'Впишіть слово у потрібній формі. Відмінок має збігатися з реченням.',
    descriptionEn: 'Write the word in the correct form. The case must match the sentence.',
    step: 'Відмінювання',
    stepEn: 'Declension',
    accent: 'orange',
  },
  stress: {
    title: 'Наголос',
    en: 'Stress',
    description: 'Оберіть голосну, на яку падає наголос у слові.',
    descriptionEn: 'Select the vowel that carries the stress in the word.',
    step: 'Форма слова',
    stepEn: 'Word Form',
    accent: 'teal',
  },
  classify: {
    title: 'Група',
    en: 'Classify',
    description: 'Визначте граматичну групу слова за даними VESUM.',
    descriptionEn: 'Determine the grammatical group of the word based on VESUM data.',
    step: 'Морфологія',
    stepEn: 'Morphology',
    accent: 'purple',
  },
  paradigm: {
    title: 'Форма',
    en: 'Paradigm',
    description: 'Оберіть форму слова для потрібного відмінка й числа.',
    descriptionEn: 'Select the correct word form for the required case and number.',
    step: 'Парадигма',
    stepEn: 'Paradigm',
    accent: 'blue',
  },
  synonym: {
    title: 'Синоніми',
    en: 'Synonyms',
    description: 'Доберіть синонім або антонім до українського слова.',
    descriptionEn: 'Match a synonym or antonym for the Ukrainian word.',
    step: 'Лексика',
    stepEn: 'Vocabulary',
    accent: 'orange',
  },
  paronym: {
    title: 'Пароніми',
    en: 'Paronyms',
    description: 'Розрізняйте близькі за звуковим складом, але різні за значенням слова.',
    descriptionEn: 'Distinguish words that sound similar but have different meanings.',
    step: 'Лексика',
    stepEn: 'Vocabulary',
    accent: 'purple',
  },
  heritage: {
    title: 'Спадщина',
    en: 'Heritage',
    description: 'Оберіть питоме українське слово.',
    descriptionEn: 'Choose the native Ukrainian word.',
    step: 'Питома лексика',
    stepEn: 'Native vocabulary',
    accent: 'teal',
  },
  imperative: {
    title: 'Наказовий спосіб',
    en: 'Imperative Mood',
    description: 'Тренування форм наказового способу: 2-га ос. однини, 1-ша та 2-га ос. множини.',
    descriptionEn: 'Practice imperative mood forms: 2nd person singular, 1st and 2nd person plural.',
    step: 'Форми дієслів',
    stepEn: 'Verb Forms',
    accent: 'purple',
  },
};

const CULTURE_DECK_META = {
  title: 'Культура мовлення',
  en: 'Culture of Speech',
  description: 'Знаходьте та виправляйте лексичні помилки, кальки й суржик за шкільними підручниками.',
  descriptionEn: 'Find and edit lexical errors, calques, and surzhyk based on Ukrainian school textbooks.',
  step: 'Редагування',
  stepEn: 'Error editing',
  accent: 'orange' as const,
  itemCount: (cultureErrorCorrectionsData as { drills?: unknown[] })?.drills?.length ?? 0,
};

function visiblePracticeMode(mode: PracticeModeFilter): VisiblePracticeModeFilter {
  return mode in MODE_META ? (mode as VisiblePracticeModeFilter) : 'mixed';
}

/** P0-3: the mode count must be part of the card's accessible name, not aria-hidden. */
function modeCountAccessibleSuffix(count: number, chromeLocale: 'en' | 'uk'): string {
  return chromeLocale === 'uk'
    ? `${count} ${uaPlural(count, { one: 'вправа', few: 'вправи', many: 'вправ' })}`
    : `${count} ${count === 1 ? 'exercise' : 'exercises'}`;
}

const HERITAGE_COLORS: Record<string, string> = {
  native: 'var(--lu-teal)',
  inherited: 'var(--lu-teal)',
  borrowed: 'var(--lu-purple)',
  loanword: 'var(--lu-purple)',
  calque: 'var(--lu-orange)',
  avoid: 'var(--lu-red)',
};

const MEANING_MC_MAX_WORDS = 4;
const MEANING_MC_MAX_CHARS = 32;
const FUNCTION_POS = new Set([
  'adp',
  'conj',
  'conjunction',
  'det',
  'determiner',
  'interj',
  'interjection',
  'particle',
  'prep',
  'preposition',
  'pron',
  'pronoun',
  'sconj',
]);
const FUNCTION_GLOSS_HEADWORDS = new Set([
  'and',
  'because',
  'but',
  'if',
  'nor',
  'or',
  'than',
  'that',
  'though',
  'unless',
  'until',
  'when',
  'where',
  'whether',
  'while',
  'yet',
]);

function cleanGloss(gloss: string): string {
  return gloss.split(/[;,]/, 1)[0].replace(/\s+/g, ' ').trim();
}

function glossLabel(entry: PracticeLexeme): string {
  return entry.glossClean?.trim() || cleanGloss(entry.gloss);
}

function glossHeadword(entry: PracticeLexeme): string {
  return glossLabel(entry).toLocaleLowerCase('en-US').split(/\s+/)[0] ?? '';
}

export function isEnglishLearnerGloss(label: string): boolean {
  const clean = label.trim();
  if (!clean) return false;
  const latinLetters = clean.match(/\p{Script=Latin}/gu)?.length ?? 0;
  const cyrillicLetters = clean.match(/\p{Script=Cyrillic}/gu)?.length ?? 0;
  return latinLetters > cyrillicLetters;
}

function postAnswerSentenceEnglish(
  feedback: HeritageFeedback | DrillFeedback | ClozeFeedback | null,
  raw: string | null | undefined,
): string | null {
  // Intentional all-level post-answer English answer key; this is not dual-chrome.
  return feedback ? usablePracticeSentenceEnglish(raw) : null;
}

function isPhraseGloss(label: string): boolean {
  const clean = label.replace(/\s+/g, ' ').trim();
  // Count alphanumeric tokens (ignoring standalone punctuation) to match the
  // Python deck generator's `_meaning_label_word_count` regex exactly, so the
  // served deck and this runtime guard never disagree on eligibility.
  const wordCount = clean ? (clean.match(/[^\W_]+(?:[-'][^\W_]+)?/gu) || []).length : 0;
  return (
    !clean ||
    clean.length > MEANING_MC_MAX_CHARS ||
    wordCount > MEANING_MC_MAX_WORDS ||
    clean.includes('?') ||
    clean.includes('(') ||
    clean.includes(')')
  );
}

export function isMeaningMcEligible(entry: PracticeLexeme): boolean {
  if (!MEANING_MODES_ENABLED) return false;
  const label = glossLabel(entry);
  if (entry.meaningMcEligible === false) return false;
  // Judge the CLEAN first-sense label, not the raw multi-sense gloss: a word like
  // "dog; hound" has a perfectly concise glossClean ("dog") and must stay eligible.
  if (!isEnglishLearnerGloss(label)) return false;
  if (isPhraseGloss(label)) return false;
  if (FUNCTION_GLOSS_HEADWORDS.has(glossHeadword(entry))) return false;
  if (entry.pos && FUNCTION_POS.has(entry.pos.toLocaleLowerCase('en-US'))) return false;
  return entry.meaningMcEligible ?? true;
}

function todayKey(date = new Date()): string {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

function previousDayKey(date = new Date()): string {
  const previous = new Date(date);
  previous.setDate(previous.getDate() - 1);
  return todayKey(previous);
}

/**
 * #6132: re-roll count for today's featured/daily pick set — how many times the
 * learner has tapped «Перемішати» since the calendar day started. Scoped to
 * `dateKey` so a day change (not just a page reload) resets the draw back to the
 * default (count 0), matching the existing dateSeed(today) behavior it composes with.
 */
function readDailyReRollCount(dateKey: string): number {
  if (typeof window === 'undefined') return 0;
  try {
    const raw = window.localStorage.getItem(DAILY_REROLL_KEY);
    if (!raw) return 0;
    const parsed = JSON.parse(raw) as { date?: string; count?: number };
    return parsed.date === dateKey && typeof parsed.count === 'number' ? parsed.count : 0;
  } catch {
    return 0;
  }
}

function writeDailyReRollCount(dateKey: string, count: number): void {
  if (typeof window === 'undefined') return;
  try {
    window.localStorage.setItem(DAILY_REROLL_KEY, JSON.stringify({ date: dateKey, count }));
  } catch {
    // Persisting the re-roll count is best-effort; the in-memory count still applies.
  }
}

function readStreak(): StreakState {
  try {
    const raw = window.localStorage.getItem(STREAK_KEY);
    if (!raw) return { version: 1, current: 0, lastPracticeDate: null };
    const parsed = JSON.parse(raw) as Partial<StreakState>;
    if (parsed.version !== 1 || typeof parsed.current !== 'number') {
      return { version: 1, current: 0, lastPracticeDate: null };
    }
    return {
      version: 1,
      current: parsed.current,
      lastPracticeDate: parsed.lastPracticeDate ?? null,
    };
  } catch {
    return { version: 1, current: 0, lastPracticeDate: null };
  }
}

function writeStreak(streak: StreakState): void {
  try {
    window.localStorage.setItem(STREAK_KEY, JSON.stringify(streak));
  } catch {
    // SRS storage warning is handled by the caller.
  }
}

function recordStreak(date = new Date()): StreakState {
  const current = readStreak();
  const today = todayKey(date);
  if (current.lastPracticeDate === today) return current;
  const nextCount = current.lastPracticeDate === previousDayKey(date) ? current.current + 1 : 1;
  const next = { version: 1 as const, current: nextCount, lastPracticeDate: today };
  writeStreak(next);
  return next;
}

function heritageTagColor(heritage: string | null): string | undefined {
  if (!heritage) return undefined;
  return HERITAGE_COLORS[heritage.toLowerCase()] ?? 'var(--lu-text-muted)';
}

/** P0-4: heritage on the flashcard back must be a text chip, not color-only. */
const HERITAGE_LABEL_KEYS: Record<string, ChromeKey> = {
  native: 'practice.heritageNative',
  inherited: 'practice.heritageInherited',
  borrowed: 'practice.heritageBorrowed',
  loanword: 'practice.heritageBorrowed',
  calque: 'practice.heritageCalque',
  avoid: 'practice.heritageAvoid',
  russianism: 'practice.heritageRussianism',
};

function heritagePresentation(entry: PracticeLexeme, chromeLocale: 'en' | 'uk') {
  const boxes = practiceHeritageBoxes(entry);
  const label = boxes.usageLabel;
  const box = boxes.red ?? boxes.yellow ?? (label.scope !== 'unresolved' ? boxes.green : undefined);
  if (box) {
    const registerTitleKeys: Record<string, ChromeKey> = {
      arch: 'practice.heritageArchaism', dial: 'practice.heritageDialect',
      hist: 'practice.heritageHistorism', borr: 'practice.heritageBorrowing',
    };
    const titleKey = label.scope === 'sense' ? 'practice.heritageCalqueSense'
      : label.scope === 'phrase' ? 'practice.heritageCalquePhrase'
      : boxes.red ? 'practice.heritageEditorialWarning'
      : boxes.yellow ? 'practice.heritageCalqueCaution'
      : (registerTitleKeys[label.code ?? ''] ?? 'practice.heritageAttestedForm');
    const context = label.scope === 'sense' || label.scope === 'phrase' ? label.evidence : null;
    const authority = label.authority.length > 0 ? label.authority.join(', ')
      : boxes.yellow ? CHROME_STRINGS[chromeLocale]['practice.heritageNoVerifiedExcerpt'] : null;
    return {
      text: [CHROME_STRINGS[chromeLocale][titleKey], context, authority].filter(Boolean).join(' · '),
      color: boxes.red ? 'var(--lu-red)' : boxes.yellow ? 'var(--lu-orange)' : 'var(--lu-teal)',
    };
  }
  const heritage = entry.heritage?.toLowerCase();
  if (!heritage) return {};
  const key = HERITAGE_LABEL_KEYS[heritage];
  const rawLabel = key ? CHROME_STRINGS[chromeLocale][key] : undefined;
  // Only norm claims need scope qualification; provenance keeps its raw chip.
  if (rawLabel && (heritage === 'calque' || heritage === 'avoid' || heritage === 'russianism')) {
    return {
      text: CHROME_STRINGS[chromeLocale]['practice.heritageUnresolvedNote'].replace('{label}', rawLabel),
      color: 'var(--lu-text-muted)',
    };
  }
  return { text: rawLabel, color: heritageTagColor(entry.heritage) };
}

function displayPracticeForm(value: string, learnerLevel: CefrLevel): string {
  return learnerLevel === 'A1' ? value : stripStressMarks(value);
}

export function cardData(entry: PracticeLexeme, learnerLevel: CefrLevel, chromeLocale: 'en' | 'uk') {
  const heritage = heritagePresentation(entry, chromeLocale);
  return {
    front: displayPracticeForm(entry.lemma, learnerLevel),
    pronunciationLemma: entry.lemma || entry.lemmaPlain,
    back: practiceDisplayGloss(entry),
    subtitle: entry.ipa ?? entry.pos ?? undefined,
    tag: entry.cefr ?? undefined,
    tagColor: heritage.color,
    heritageLabel: heritage.text,
  };
}

function clozeExample(cloze: PracticeClozeItem): { example: string; exampleEn: string | null } | null {
  const sentence = cloze.sentence?.trim();
  const form = cloze.form?.trim();
  if (!sentence || !form || !/_{3,}/.test(sentence)) return null;

  return {
    example: sentence.replace(/_{3,}/g, form),
    exampleEn: cloze.clozeEn?.trim() || null,
  };
}

export function addDailyExamples(
  lexemes: Map<string, PracticeLexeme>,
  clozeItems: readonly PracticeClozeItem[],
): Map<string, PracticeLexeme> {
  const fallbackByLemma = new Map<string, { example: string; exampleEn: string | null }>();
  for (const item of clozeItems) {
    if (fallbackByLemma.has(item.lemmaId)) continue;
    const example = clozeExample(item);
    if (example) fallbackByLemma.set(item.lemmaId, example);
  }

  const enriched = new Map<string, PracticeLexeme>();
  for (const [lemmaId, lexeme] of lexemes) {
    if (lexeme.example?.trim()) {
      enriched.set(lemmaId, lexeme);
      continue;
    }
    const fallback = fallbackByLemma.get(lemmaId);
    enriched.set(
      lemmaId,
      fallback
        ? { ...lexeme, example: fallback.example, exampleEn: lexeme.exampleEn ?? fallback.exampleEn }
        : lexeme,
    );
  }
  return enriched;
}

function hasLoadedDrillShards(deck: PracticeDeckData | null): boolean {
  return Boolean(
    deck &&
      (deck.cloze.length > 0 ||
        (deck.stress?.length ?? 0) > 0 ||
        (deck.classify?.length ?? 0) > 0 ||
        (deck.paradigm?.length ?? 0) > 0 ||
        (deck.synonym?.length ?? 0) > 0 ||
        (deck.paronym?.length ?? 0) > 0 ||
        (deck.heritage?.length ?? 0) > 0 ||
        (deck.imperative?.length ?? 0) > 0),
  );
}

function normalizeInitialDeck(initialDeck?: PracticeDeckData | PracticeLexeme[]): PracticeDeckData | null {
  if (!initialDeck) return null;
  if (!Array.isArray(initialDeck)) return withoutDisabledPracticeModes(filterPracticeExercises(initialDeck));
  const lexemes = initialDeck.map((entry) => {
    const legacy = entry as PracticeLexeme & { slug?: string; example?: string | null };
    const lemmaId = legacy.lemmaId ?? legacy.slug ?? legacy.lemma;
    const glossClean = legacy.glossClean ?? cleanGloss(legacy.gloss);
    const meaningMcEligible = legacy.meaningMcEligible ?? (
      isEnglishLearnerGloss(glossClean) && !isPhraseGloss(glossClean)
    );
    return {
      ...entry,
      lemmaId,
      lemmaPlain: legacy.lemmaPlain ?? czNorm(legacy.lemma),
      glossClean,
      meaningMcEligible,
      severity: legacy.severity ?? null,
      paradigm: legacy.paradigm ?? { cases: {} },
    };
  });
  const deckGuidanceLevel = lexemes.find((entry) => entry.cefr)?.cefr ?? 'unknown';
  return withoutDisabledPracticeModes({
    deckVersion: 'test-fixture',
    level: deckGuidanceLevel,
    index: lexemes.map((entry, index) => ({
      lemmaId: entry.lemmaId,
      lemma: entry.lemma,
      cefr: entry.cefr ?? null,
      modes: entry.meaningMcEligible ? ['flashcards', 'matching', 'choice'] : ['flashcards'],
      hasCloze: false,
      clozeIds: [],
      newOrder: index,
    })),
    lexemes,
    cloze: [],
    stress: [],
    classify: [],
    paradigm: [],
    synonym: [],
  });
}

function historyFromSelection(selection: PracticeSelection): SelectionHistoryItem {
  return {
    itemId: selection.itemId,
    lemmaId: selection.lemma.lemmaId,
    mode: selection.mode,
    clozeId: selection.cloze?.clozeId,
    sentenceFrameId: selection.cloze?.sentenceFrameId,
    blankCase: selection.cloze?.blankCase,
    classifySetId: selection.classifySetId,
    heritageId: selection.heritage?.heritageId,
    recallDirection: selection.recallDirection,
    choicePolarity: selection.choicePolarity,
    lapsed: selection.lapsed,
  };
}

/**
 * #6132: a fresh session's `history` starts from the learner's most recent same-day
 * reviews instead of always `[]`, so `selectNextPracticeItem`'s spacing/anti-monotony
 * logic reacts immediately — without this, starting a second same-day session opened
 * with the exact same opening picks as the first.
 */
function seedCrossSessionHistory(now: Date): SelectionHistoryItem[] {
  return recentSessionHistory(loadState().reviews, now.getTime());
}

function reviewLemmaId(selection: PracticeSelection): string {
  const parsed = parseCardKey(selection.cardKey);
  if (!parsed.quarantined && parsed.mode === selection.mode) return parsed.lemmaId;
  return selection.lemma.lemmaId;
}

function reviewMetaFromSelection(selection: PracticeSelection): ReviewMeta {
  const polarity = selection.mode === 'choice' ? selection.choicePolarity : selection.synonym?.polarity;
  return {
    ...(selection.cloze?.blankCase ? { blankCase: selection.cloze.blankCase } : {}),
    ...(selection.heritage?.kind ? { heritageKind: selection.heritage.kind } : {}),
    ...(selection.cloze?.clozeId ? { clozeId: selection.cloze.clozeId } : {}),
    ...(polarity ? { polarity } : {}),
    ...(selection.classifySetId ? { optionSetId: selection.classifySetId } : {}),
    ...(selection.paradigm?.paradigmId
      ? { slotId: selection.paradigm.paradigmId }
      : selection.heritage?.heritageId
        ? { slotId: selection.heritage.heritageId }
        : selection.stress?.stressId
          ? { slotId: selection.stress.stressId }
          : selection.imperative?.slot
            ? { slotId: selection.imperative.slot }
            : {}),
  };
}

function orderedChoiceOptions(
  selection: PracticeSelection,
  deck: PracticeDeckData,
  polarity: ChoicePolarity,
  sessionSeed: number,
  learnerLevel: CefrLevel,
): ChoiceOption[] {
  if (!isMeaningMcEligible(selection.lemma)) return [];
  const distractors = meaningDistractors(selection.lemma, deck, 3);
  if (distractors.length < 3) return [];
  const answer = polarity === 'word-to-meaning'
    ? practiceDisplayGloss(selection.lemma, true)
    : displayPracticeForm(selection.lemma.lemma, learnerLevel);
  const options = [
    { label: answer, correct: true },
    ...distractors.map((entry) => ({
      label: polarity === 'word-to-meaning' ? practiceDisplayGloss(entry, true) : displayPracticeForm(entry.lemma, learnerLevel),
      correct: false,
    })),
  ];
  const answerIndex = seededAnswerIndex(sessionSeed, selection.itemId, options.length);
  const [first] = options.splice(0, 1);
  options.splice(answerIndex, 0, first);
  return options;
}

function cefrRank(level: string | null | undefined): number {
  const rank = CEFR_LEVELS.indexOf(level as CefrLevel);
  return rank >= 0 ? rank : CEFR_LEVELS.length;
}

export function meaningDistractors(
  answer: PracticeLexeme,
  deck: PracticeDeckData,
  limit: number,
): PracticeLexeme[] {
  const answerHeadword = glossHeadword(answer);
  const answerLength = glossLabel(answer).length;
  const answerRank = cefrRank(answer.cefr);
  const candidatePool = deck.lexemes.filter(
    (candidate) =>
      candidate.lemmaId !== answer.lemmaId &&
      isMeaningMcEligible(candidate) &&
      glossHeadword(candidate) !== answerHeadword,
  );

  // Build concentric CEFR rings around the answer. Distractors stay
  // semantically comparable because we exhaust the closest ring before
  // moving outward; this prevents a B1 answer from being undermined by A1
  // distractors or an A1 answer from being ambushed by C1 vocabulary.
  const rings = new Map<number, PracticeLexeme[]>();
  for (const candidate of candidatePool) {
    const gap = Math.abs(cefrRank(candidate.cefr) - answerRank);
    const bucket = rings.get(gap) ?? [];
    bucket.push(candidate);
    rings.set(gap, bucket);
  }
  const sortedGaps = [...rings.keys()].sort((left, right) => left - right);

  const seenLabels = new Set<string>();
  const result: PracticeLexeme[] = [];
  for (const gap of sortedGaps) {
    const ring = rings.get(gap) ?? [];
    const picked = ring
      .sort((left, right) => {
        const leftPos = left.pos === answer.pos ? 0 : 1;
        const rightPos = right.pos === answer.pos ? 0 : 1;
        if (leftPos !== rightPos) return leftPos - rightPos;
        const leftLen = Math.abs(glossLabel(left).length - answerLength);
        const rightLen = Math.abs(glossLabel(right).length - answerLength);
        return leftLen - rightLen || left.lemmaId.localeCompare(right.lemmaId);
      })
      .filter((entry) => {
        const key = glossLabel(entry).toLocaleLowerCase('en-US');
        if (seenLabels.has(key)) return false;
        seenLabels.add(key);
        return true;
      });
    result.push(...picked);
    if (result.length >= limit) break;
  }
  return result.slice(0, limit);
}

function matchingPairs(selection: PracticeSelection, deck: PracticeDeckData, learnerLevel: CefrLevel) {
  if (!isMeaningMcEligible(selection.lemma)) return [];
  const distractors = meaningDistractors(selection.lemma, deck, 5);
  if (distractors.length < 2) return [];
  const entries = [selection.lemma, ...distractors];
  if (!entries.every(isMeaningMcEligible)) return [];
  return entries.map((entry) => ({
    left: displayPracticeForm(entry.lemma, learnerLevel),
    right: practiceDisplayGloss(entry, true),
    lemmaId: entry.lemmaId,
    source: entry,
  }));
}

export function nextMatchingPromptIndex(
  currentPromptIndex: number | null,
  matchedPairIndexes: ReadonlySet<number>,
  pairCount: number,
): number | null {
  if (currentPromptIndex === null || !matchedPairIndexes.has(currentPromptIndex)) {
    return currentPromptIndex;
  }
  for (let index = 0; index < pairCount; index += 1) {
    if (!matchedPairIndexes.has(index)) return index;
  }
  return null;
}

function choicePrompt(selection: PracticeSelection, learnerLevel: CefrLevel): { uk: string; en: string } {
  const lemma = displayPracticeForm(selection.lemma.lemma, learnerLevel);
  if (selection.choicePolarity === 'word-to-meaning') {
    return {
      uk: `Що означає «${lemma}»?`,
      en: `What does «${lemma}» mean?`,
    };
  }
  return {
    uk: `Яке слово означає «${practiceDisplayGloss(selection.lemma, true)}»?`,
    en: `Which word means «${practiceDisplayGloss(selection.lemma, true)}»?`,
  };
}

/**
 * #6722: 'choice' ('Вибір') used to lock with only a red ✗/green outline — the pair
 * itself (word ↔ gloss) is already attested in the deck payload for both MC
 * directions, so restate it as the teaching sentence, same bar as paronym.
 */
function choiceFeedbackFor(
  selection: PracticeSelection,
  option: ChoiceOption,
  learnerLevel: CefrLevel,
): DrillFeedback {
  const lemma = displayPracticeForm(selection.lemma.lemma, learnerLevel);
  const gloss = practiceDisplayGloss(selection.lemma, true);
  const pair = `«${lemma}» = ${gloss}.`;
  return option.correct
    ? { kind: 'correct', textUk: `Правильно! ${pair}`, textEn: `Correct! ${pair}` }
    : { kind: 'wrong', textUk: `Неправильно. ${pair}`, textEn: `Incorrect. ${pair}` };
}

/**
 * #6801: antonym/homonym index modes currently lack dedicated renderers, so
 * `buildStaticCandidates` emits bare selections that fall through to the same
 * word↔gloss MC surface as Вибір («Що означає …?» / «Яке слово означає …?»).
 * Teaching feedback must follow that surface — not only `mode === 'choice'` —
 * otherwise a mixed-session miss shows the status line with no red panel.
 */
function isMeaningChoiceSurface(selection: PracticeSelection): boolean {
  return (
    selection.mode === 'choice' ||
    selection.mode === 'antonym' ||
    selection.mode === 'homonym'
  );
}

/**
 * #6789: matching used to leave a wrong pair as a bare «Спробуйте ще раз» notice
 * with no explanatory sentence, unlike choice/classify/stress (#6722). The tapped
 * left tile's word ↔ gloss pair is already attested deck payload (same `left`/
 * `right` the board renders), so restate it — same bar, same wording as choice.
 */
function matchMissFeedback(pair: MatchPair): DrillFeedback {
  const text = `«${pair.left}» = ${pair.right}.`;
  return { kind: 'wrong', textUk: `Неправильно. ${text}`, textEn: `Incorrect. ${text}` };
}

function classifySet(selection: PracticeSelection): PracticeClassifySet | null {
  const sets = selection.classify?.sets ?? [];
  if (!sets.length) return null;
  return sets.find((set) => set.setId === selection.classifySetId) ?? sets[0] ?? null;
}

/**
 * #6722: 'classify' ('Група') teaching sentence — names the correct VESUM group
 * (`answerLabelUk`/`answerLabelEn` are already curated deck fields, same set used
 * to render the option list) instead of leaving the learner to infer it from color.
 */
function classifyFeedbackFor(
  selection: PracticeSelection,
  option: ChoiceOption,
  learnerLevel: CefrLevel,
): DrillFeedback | null {
  const set = classifySet(selection);
  if (!set) return null;
  const lemma = displayPracticeForm(selection.lemma.lemma, learnerLevel);
  const answerEn = set.answerLabelEn || translateGrammarTerm(set.answerLabelUk);
  const setLabelEn = set.setLabelEn || translateGrammarTerm(set.setLabelUk);
  const textUk = `«${lemma}» — ${set.answerLabelUk} (${set.setLabelUk}).`;
  const textEn = `«${lemma}» is ${answerEn} (${setLabelEn}).`;
  return option.correct
    ? { kind: 'correct', textUk: `Правильно! ${textUk}`, textEn: `Correct! ${textEn}` }
    : { kind: 'wrong', textUk: `Неправильно. ${textUk}`, textEn: `Incorrect. ${textEn}` };
}

/**
 * #6816: 'synonym' mode (antonym-polarity items included — the prompt already reads
 * «Оберіть антонім/синонім до …») locked with only a red ✗/green outline — handleChoice
 * never built teaching feedback for mode==='synonym' (isMeaningChoiceSurface excludes it,
 * selection.classify is unset for this mode), so a miss showed the status line only.
 * Widening isMeaningChoiceSurface to cover 'synonym' would be wrong: it would restate the
 * unrelated word↔gloss pair (#6807) instead of the antonym/synonym relation the learner was
 * actually asked about. Restate the attested prompt ↔ correct-option pair from
 * `selection.synonym` instead — same deck payload the option list and prompt already render.
 */
export function synonymFeedbackFor(
  selection: PracticeSelection,
  option: ChoiceOption,
  learnerLevel: CefrLevel,
): DrillFeedback | null {
  const synonym = selection.synonym;
  if (!synonym) return null;
  const answer = synonym.options.find((candidate) => candidate.kind === 'answer');
  if (!answer) return null;
  const answerLabel = displayPracticeForm(answer.label, learnerLevel);
  const isAntonym = synonym.polarity === 'antonym';
  const textUk = isAntonym
    ? `Антонім до «${synonym.prompt}» — «${answerLabel}».`
    : `Синонім до «${synonym.prompt}» — «${answerLabel}».`;
  const textEn = isAntonym
    ? `Antonym for «${synonym.prompt}» — «${answerLabel}».`
    : `Synonym for «${synonym.prompt}» — «${answerLabel}».`;
  return option.correct
    ? { kind: 'correct', textUk: `Правильно! ${textUk}`, textEn: `Correct! ${textEn}` }
    : { kind: 'wrong', textUk: `Неправильно. ${textUk}`, textEn: `Incorrect. ${textEn}` };
}

/**
 * #8167: Teaching feedback sentence for nominal declension drills.
 * Explains which case form is required and gives English scaffolding.
 */
function paradigmFeedbackFor(
  selection: PracticeSelection,
  option: ChoiceOption,
  learnerLevel: CefrLevel,
): DrillFeedback | null {
  const paradigm = selection.paradigm;
  if (!paradigm) return null;
  const slotUk = paradigm.slot.labelUk;
  const slotEn = paradigm.slot.labelEn || translateGrammarTerm(slotUk);
  const lemma = selection.lemma.lemma;
  const answer = paradigm.options.find((candidate) => candidate.kind === 'answer');
  if (!answer) return null;
  const answerLabel = displayPracticeForm(answer.label, learnerLevel);
  const optionLabel = displayPracticeForm(option.label, learnerLevel);

  if (option.correct) {
    return {
      kind: 'correct',
      textUk: `Правильно! Для «${lemma}» (${slotUk}) правильно «${answerLabel}».`,
      textEn: `Correct! The ${slotEn} form of "${lemma}" is "${answerLabel}".`,
    };
  }

  return {
    kind: 'wrong',
    textUk: `Неправильно. Для «${lemma}» (${slotUk}) потрібна форма «${answerLabel}» (а «${optionLabel}» — інша форма).`,
    textEn: `Incorrect. The ${slotEn} form of "${lemma}" is "${answerLabel}" (while "${optionLabel}" is a different form).`,
  };
}

function drillChoiceOptions(
  selection: PracticeSelection,
  showEnglishSubtitles: boolean,
  learnerLevel: CefrLevel,
): ChoiceOption[] | null {
  const selectedSet = classifySet(selection);
  if (selectedSet) {
    return selectedSet.options.map((option) => ({
      label: showEnglishSubtitles
        ? (option.labelEn
           ? `${option.labelUk} (${option.labelEn})`
           : (translateGrammarTerm(option.labelUk) !== option.labelUk
              ? `${option.labelUk} (${translateGrammarTerm(option.labelUk)})`
              : option.labelUk))
        : option.labelUk,
      correct: selectedSet.answers?.includes(option.value) ?? option.value === selectedSet.answer,
    }));
  }
  if (selection.paradigm) {
    return selection.paradigm.options.map((option) => ({
      label: displayPracticeForm(option.label, learnerLevel),
      correct: option.kind === 'answer',
    }));
  }
  if (selection.synonym) {
    return selection.synonym.options.map((option) => ({
      label: displayPracticeForm(option.label, learnerLevel),
      correct: option.kind === 'answer',
    }));
  }
  return null;
}

function heritageOptions(item: PracticeHeritageItem): ChoiceOption[] {
  const answer = czNorm(item.answer);
  const calque = czNorm(item.calque);
  return item.options.map((option) => {
    const label = czNorm(option.label);
    const correct = label === answer;
    return {
      label: option.label,
      correct,
      kind: correct ? 'answer' : label === calque ? 'calque' : 'distractor',
    };
  });
}

function heritageFeedbackFor(item: PracticeHeritageItem, option: ChoiceOption): HeritageFeedback {
  if (option.correct) {
    return {
      kind: 'correct',
      textUk: 'Правильно',
      textEn: 'Correct',
    };
  }
  if (option.kind === 'calque') {
    return {
      kind: 'calque',
      textUk: item.rationaleUk ? `⚠️ калька; ${item.rationaleUk}` : '⚠️ калька',
      textEn: item.rationaleUk && item.rationale ? `⚠️ calque; ${item.rationale}` : '⚠️ calque',
      citations: item.citations,
    };
  }
  return {
    kind: 'wrong',
    textUk: 'Ще раз',
    textEn: 'Again',
  };
}

/**
 * #6722: 'stress' ('Наголос') teaching sentence — restates the fully-marked form
 * (`item.stressed` is already the attested deck field the flashcard back uses)
 * so a wrong pick shows where the stress actually falls, not just a red ✗.
 */
function stressFeedbackFor(item: PracticeStressItem, correct: boolean): DrillFeedback {
  const textUk = `Наголос: «${item.stressed}».`;
  const textEn = `Stress: «${item.stressed}».`;
  return correct
    ? { kind: 'correct', textUk: `Правильно! ${textUk}`, textEn: `Correct! ${textEn}` }
    : { kind: 'wrong', textUk: `Неправильно. ${textUk}`, textEn: `Incorrect. ${textEn}` };
}

/** #8159: imperative slot chrome — pronoun chip plus fallback slot labels when a shard row omits them. */
const IMPERATIVE_SLOT_META: Record<PracticeImperativeSlot, { pronoun: string; uk: string; en: string }> = {
  '2sg': {
    pronoun: 'ти',
    uk: '2-га особа однини (ти)',
    en: '2nd person singular (informal you)',
  },
  '1pl': {
    pronoun: 'ми',
    uk: '1-ша особа множини (заклик до дії)',
    en: "1st person plural (let's...)",
  },
  '2pl': {
    pronoun: 'ви',
    uk: '2-га особа множини (ви)',
    en: '2nd person plural (polite/plural you)',
  },
};

function imperativeAspectLabel(aspect: PracticeImperativeItem['aspect']): { uk: string; en: string } {
  return aspect === 'perf'
    ? { uk: 'доконаний вид', en: 'perfective aspect' }
    : { uk: 'недоконаний вид', en: 'imperfective aspect' };
}

/**
 * #8159: misconception copy per distractor family (IMPERATIVE-PRACTICE-SPEC §4).
 * Shard rows may carry a per-option `explanationUk`/`explanationEn`; these are the
 * fallbacks when they don't, so a locked miss always teaches the specific error.
 */
const IMPERATIVE_CODE_FEEDBACK: Record<Exclude<PracticeImperativeErrorCode, 'CORRECT'>, { uk: string; en: string }> = {
  WRONG_PERSON: {
    uk: 'Це форма іншої особи — зверніть увагу, до кого звертаються (ти, ми чи ви).',
    en: 'This form addresses a different person — check who is being addressed (ти, ми, or ви).',
  },
  WRONG_MOOD: {
    uk: 'Це форма дійсного способу (теперішній час: що ми робимо?), а не наказ чи заклик. Порівняйте: «ро́бимо» (дійсний спосіб) — «робі́мо» (наказовий спосіб).',
    en: 'This is the indicative mood (present tense: what are we doing?), not a command. Compare: «ро́бимо» (indicative) vs «робі́мо» (imperative).',
  },
  ORTHO_SOFT_SIGN: {
    uk: "Губні (б, п, в, м, ф) та шиплячі (ж, ч, ш, щ) в українському наказовому способі м'якого знака не мають: сип, постав, ріж.",
    en: 'Labials (б, п, в, м, ф) and hushers (ж, ч, ш, щ) never take a soft sign in the Ukrainian imperative: сип, постав, ріж.',
  },
  STEM_CLUSTER: {
    uk: "Після збігу приголосних із сонорним (р, л, м, н) у кінці основи обов'язково пишеться закінчення -и: провітри, підкресли.",
    en: 'Stems ending in a consonant cluster with a sonorant (р, л, м, н) require the -и ending: провітри, підкресли.',
  },
  CALQUE_AUX: {
    uk: 'В українській мові заклик до спільної дії передається синтетичною формою (робімо!), а не калькою «давайте робити».',
    en: 'Ukrainian expresses "let\'s" with a synthetic form (робімо!), not the calque «давайте робити».',
  },
};

function imperativeOptions(item: PracticeImperativeItem): ChoiceOption[] {
  return item.options.map((option) => ({
    label: option.text,
    correct: option.isCorrect,
    code: option.code,
    explanationUk: option.explanationUk,
    explanationEn: option.explanationEn,
  }));
}

/**
 * #8159: 'imperative' ('Наказовий спосіб') teaching feedback. A wrong pick names the
 * correct target form and explains the specific misconception (`option.code`); a correct
 * pick restates the target and, for accepted literary variants shorter than the target
 * (e.g. -ім vs -імо, §116 Правопис 2019), notes the most common norm.
 */
function imperativeFeedbackFor(item: PracticeImperativeItem, option: ChoiceOption): DrillFeedback {
  const slot = IMPERATIVE_SLOT_META[item.slot];
  const slotUk = item.slotLabelUa || slot.uk;
  const slotEn = item.slotLabelEn || slot.en;
  if (option.correct) {
    const chosen = czNorm(option.label);
    const isVariant = chosen !== czNorm(item.targetPlain || item.target)
      && item.acceptedAnswers.some((answer) => czNorm(answer) === chosen);
    const variantNoteUk = isVariant
      ? ` Форма «${option.label}» є допустимим варіантом, але найуживанішою літературною нормою є «${item.target}».`
      : '';
    const variantNoteEn = isVariant
      ? ` «${option.label}» is an accepted variant, but «${item.target}» is the most common literary norm.`
      : '';
    const notesUk = item.notes ? ` ${item.notes}` : '';
    return {
      kind: 'correct',
      textUk: `Правильно! «${item.target}» — ${slotUk}.${variantNoteUk}${notesUk}`,
      textEn: `Correct! «${item.target}» — ${slotEn}.${variantNoteEn}`,
    };
  }
  const codeFeedback = option.code && option.code !== 'CORRECT' ? IMPERATIVE_CODE_FEEDBACK[option.code] : null;
  const explanationUk = option.explanationUk ?? codeFeedback?.uk
    ?? 'Це не та форма наказового способу, яку вимагає ця граматична позиція.';
  const explanationEn = option.explanationEn ?? codeFeedback?.en
    ?? 'This is not the imperative form this grammatical slot requires.';
  return {
    kind: 'wrong',
    textUk: `Неправильно. Правильна форма — «${item.target}». ${explanationUk}`,
    textEn: `Incorrect. The correct form is «${item.target}». ${explanationEn}`,
  };
}

export function drillChoicePrompt(
  selection: PracticeSelection,
  learnerLevel: CefrLevel,
): { promptUk: string; promptEn: string; subtitleUk: string; subtitleEn?: string } | null {
  if (selection.stress) {
    return {
      promptUk: `Де наголос у слові «${selection.stress.unstressed}»?`,
      promptEn: `Where is the stress in the word «${selection.stress.unstressed}»?`,
      subtitleUk: 'Оберіть наголошену голосну',
      subtitleEn: 'Select the stressed vowel',
    };
  }
  const selectedSet = classifySet(selection);
  const lemma = displayPracticeForm(selection.lemma.lemma, learnerLevel);
  if (selectedSet) {
    const setLabelUk = selectedSet.setLabelUk;
    const setLabelEn = selectedSet.setLabelEn || translateGrammarTerm(setLabelUk);
    const hasMultipleAnswers = (selectedSet.answers?.length ?? 0) > 1;
    return {
      promptUk: `До якої групи належить «${lemma}»?`,
      promptEn: `Which group does «${lemma}» belong to?`,
      subtitleUk: hasMultipleAnswers
        ? `${setLabelUk} · можливі кілька правильних відповідей`
        : setLabelUk,
      subtitleEn: hasMultipleAnswers
        ? `${setLabelEn} · Multiple answers may be correct`
        : setLabelEn,
    };
  }
  if (selection.paradigm) {
    const slotUk = selection.paradigm.slot.labelUk;
    const slotEn = selection.paradigm.slot.labelEn || translateGrammarTerm(slotUk);
    return {
      promptUk: `Яка форма від «${lemma}»?`,
      promptEn: `Which form is from «${lemma}»?`,
      subtitleUk: slotUk,
      subtitleEn: slotEn,
    };
  }
  if (selection.synonym) {
    const isAntonym = selection.synonym.polarity === 'antonym';
    // #8714: a ULIF-admitted pair is a synonym in one dictionary sense; show it.
    const sense = selection.synonym.sense;
    return {
      promptUk: isAntonym
        ? `Оберіть антонім до «${selection.synonym.prompt}»`
        : `Оберіть синонім до «${selection.synonym.prompt}»`,
      promptEn: isAntonym
        ? `Choose an antonym for «${selection.synonym.prompt}»`
        : `Choose a synonym for «${selection.synonym.prompt}»`,
      subtitleUk: sense ? `у значенні «${sense}»` : 'Оберіть правильну відповідь',
      subtitleEn: sense ? `in the sense «${sense}»` : 'Select the correct answer',
    };
  }
  return null;
}

function clozeParts(item: PracticeClozeItem): [string, string] {
  const [before, ...after] = item.sentence.split('___');
  return [before, after.join('___')];
}

function slotPromptParts(prompt: string): [string, string] {
  const [before, ...after] = prompt.split('___');
  return [before, after.join('___')];
}

function shouldLoadCloze(mode: PracticeModeFilter): boolean {
  return ['mixed', 'cloze', 'stress', 'classify', 'paradigm', 'synonym', 'paronym', 'heritage', 'imperative'].includes(mode);
}

function sessionScopeIndexForMode(
  index: PracticeIndexItem[],
  modeFilter: PracticeModeFilter,
): PracticeIndexItem[] {
  const enabled = index
    .map((item) => ({ ...item, modes: item.modes.filter(isPracticeModeEnabled) }))
    .filter((item) => item.modes.length > 0);
  if (modeFilter === 'mixed') return enabled;
  return enabled
    .filter((item) => item.modes.includes(modeFilter))
    .map((item) => ({ ...item, modes: [modeFilter] }));
}

/**
 * #6734 residual (A1 Пароніми): `sessionScopeIndexForMode` only trusts the DECLARED
 * `.modes` flag baked into the index shard at build time. For modes backed by their own
 * per-lemma content shard (paronym, synonym, heritage) the index and content shards can
 * drift out of sync — a stale/partial republish leaves the index still claiming
 * eligibility for a lemma while the content shard that lemma's item would come from has
 * no matching row. Left unchecked, that opens a session with plannedTotal > 0 (e.g. a
 * live 0/8 Пароніми session) and zero real candidates: stuck forever instead of the
 * empty-mode message a genuinely empty mode already surfaces (#6741). Cross-check the
 * declared scope against the deck's actually-loaded content before treating an item as
 * playable — a mode with no dedicated content shard (flashcards, matching, cloze, …)
 * passes through unchanged.
 */
function withLoadedModeContent(
  index: PracticeIndexItem[],
  deck: PracticeDeckData | null,
  modeFilter: PracticeModeFilter,
): PracticeIndexItem[] {
  if (!deck) return index;
  const contentByMode: Partial<Record<PracticeModeFilter, { lemmaId: string }[] | undefined>> = {
    synonym: deck.synonym,
    paronym: deck.paronym,
    heritage: deck.heritage,
    imperative: deck.imperative,
  };
  const content = contentByMode[modeFilter];
  if (!content) return index;
  const lemmaIdsWithContent = new Set(content.map((item) => item.lemmaId));
  return index.filter((item) => lemmaIdsWithContent.has(item.lemmaId));
}

/**
 * #6734: idle modeCounts load every published level's index (learner level is a
 * preference, not a shard cap), but a newly started session plans against the
 * selected level first. Counting higher-level synonym lemmas on an A1 home made
 * Синоніми look stocked (live: 287) while the A1 plan was 0/0 and then briefly
 * served a bled-in antonym-polarity item. Mode-card honesty follows the selected
 * learner level's CEFR when the index mixes levels — empty stays empty even when
 * antonym (or higher-level synonym) inventory exists elsewhere.
 *
 * Single-CEFR indexes (a level shard, or an `initialDeck` fixture) are left intact
 * so a learnerLevel/deckLevel mismatch cannot zero out a real mode card.
 */
function indexForModeCounts(
  index: PracticeIndexItem[],
  learnerLevel: CefrLevel,
): PracticeIndexItem[] {
  const levels = new Set<CefrLevel>();
  for (const item of index) {
    const level = parseCefrLevel(item.cefr);
    if (level) levels.add(level);
  }
  if (levels.size <= 1) return index;
  return index.filter((item) => parseCefrLevel(item.cefr) === learnerLevel);
}

/** Shared match test for the Selected Deck filter (Teacher Lesson or a Custom Set),
 * keyed on lemmaId/lemma the same way for both index-level planning and per-candidate
 * selection — a single definition so the two can never drift apart. */
function deckFilterAllowsLemma(
  lemmaId: string,
  lemma: string,
  allowedKeys: ReadonlySet<string> | null,
): boolean {
  if (!allowedKeys) return true;
  return allowedKeys.has(lemmaId.toLowerCase()) || allowedKeys.has(lemma.toLowerCase());
}

/** Narrow a level's practice index to the active deck filter BEFORE computing session
 * scope, so a session's planned total/due count/estimate reflect the SELECTED deck
 * rather than the full level (F2 follow-up, PR #5837 review: "the chosen set actually
 * drives the next session" applies to the session's size, not just its item content —
 * without this, switching to a 1-word custom deck still planned a session sized off the
 * full level index). */
function filterIndexByDeckFilter(
  index: PracticeIndexItem[],
  allowedKeys: ReadonlySet<string> | null,
): PracticeIndexItem[] {
  if (!allowedKeys) return index;
  return index.filter((item) => deckFilterAllowsLemma(item.lemmaId, item.lemma, allowedKeys));
}

/**
 * Resolves the active deck once per render. `null` deliberately preserves the
 * existing fail-open behaviour for "all" and a deleted custom-deck selection.
 */
function resolveDeckLemmaKeySet(
  deckFilter: string,
  customSets: CustomSet[],
): ReadonlySet<string> | null {
  if (deckFilter === 'all') return null;
  if (deckFilter === 'virtual_teacher_lesson') {
    return getCachedLowercaseLemmaKeySet(getTeacherLessonVirtualDeck().lemma_keys);
  }
  if (deckFilter === 'virtual_teacher_table') {
    return getCachedLowercaseLemmaKeySet(getTeacherTableVirtualDeck().lemma_keys);
  }
  const customSet = customSets.find((set) => set.id === deckFilter);
  return customSet ? getCachedLowercaseLemmaKeySet(customSet.lemma_keys) : null;
}

/**
 * D10 (design delta 2026-07-27): the raw lemma keys owned by the active deck filter,
 * or `null` for 'all' — meaning the atlas-global daily pool applies unchanged (D2).
 * Mirrors `deckFilterAllowsLemma`'s own key resolution so the daily zone can never
 * disagree with the session/estimate machinery about which deck owns which lemma.
 */
function resolveDeckLemmaKeys(deckFilter: string, customSets: CustomSet[]): string[] | null {
  if (deckFilter === 'all') return null;
  if (deckFilter === 'virtual_teacher_lesson') return getTeacherLessonVirtualDeck().lemma_keys;
  if (deckFilter === 'virtual_teacher_table') return getTeacherTableVirtualDeck().lemma_keys;
  return customSets.find((s) => s.id === deckFilter)?.lemma_keys ?? [];
}

/** Capture explicit context separately from the display-level fallback. */
function readLearnerContext(): HeritagePracticeContext {
  if (typeof window === 'undefined') return { source: 'unknown' };
  try {
    const level = parseCefrLevel(window.localStorage.getItem(LEARNER_LEVEL_STORAGE_KEY));
    return level ? { source: 'stored', level } : { source: 'unknown' };
  } catch {
    return { source: 'unknown' };
  }
}

function writeLearnerLevel(level: CefrLevel): void {
  if (typeof window === 'undefined') return;
  try {
    window.localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, level);
  } catch {
    // Persisting the preference is best-effort; the in-memory selection still applies.
  }
}

/** All published practice shards; learner level is a preference, not a hard cap. */
function levelsForPractice(): CefrLevel[] {
  return [...PUBLISHED_PRACTICE_LEVELS] as CefrLevel[];
}

/** Concatenate per-level decks into one cumulative deck (CEFR shards are disjoint). */
function mergeDecks(decks: PracticeDeckData[], level: CefrLevel): PracticeDeckData {
  if (decks.length === 0) throw new Error('mergeDecks called with no decks');
  // Delegate to the shared extend for consistency (new deck identity for selector cache).
  const [first, ...rest] = decks;
  const base = { ...first, level };
  return extendWithLowerDecks(base, rest);
}

/** Encode an Atlas lemma route from the verified lemmaId. */
function atlasLemmaHref(lemmaId: string): string {
  return `/lexicon/${encodeURIComponent(lemmaId)}/`;
}

/** Resolve either a practice item id or the bare lemma that Atlas links provide. */
function resolvePracticeIndexItem(
  index: PracticeIndexItem[],
  target: string,
): PracticeIndexItem | null {
  const normalizedTarget = czNorm(target);
  if (!normalizedTarget) return null;

  return (
    [...index]
      .reverse()
      .find((item) => item.lemmaId === target || czNorm(item.lemma) === normalizedTarget) ?? null
  );
}

/** Pure-locale practice chrome message (both locales in DOM; CSS shows one). */
function PureLocalePracticeMessage({ uk, en }: { uk: string; en: string }) {
  return <ChromeDual uk={uk} en={en} />;
}

/** Bare hard-stem adjective case labels (`знахідний`) → «у знахідний відмінок». */
function casePhraseAccusative(caseLabel: string): string {
  return `у ${caseLabel} відмінок`;
}

/** Convert a 1-based match order to a circled digit string. Supports 1–50. */
function circledNumber(n: number): string {
  if (n >= 1 && n <= 20) return String.fromCodePoint(0x245f + n);
  if (n >= 21 && n <= 35) return String.fromCodePoint(0x3250 + n);
  if (n >= 36 && n <= 50) return String.fromCodePoint(0x32a0 + n);
  return String(n);
}

const PRACTICE_MATCH_TOKENS = ['teal', 'orange', 'purple', 'yellow'] as const;
const PRACTICE_MATCH_PAIR_CODING_CLASS = 'match-pair-coded';
/**
 * #6721: long enough for the red shake on a wrong pair to actually register —
 * the shared activity-kit board clears it after 240ms, which read as "tiles just
 * deselect" (silent swallowed error) in the production learner pass.
 */
const PRACTICE_MATCH_MISS_FLASH_MS = 700;

/**
 * #6721: practice-owned matching board. The shared activity-kit MatchUp swallows
 * a wrong pair — a sub-visible flicker, no copy, no feedback — so a mismatch
 * trained nothing. This board keeps the same DOM contract (match-up.css classes,
 * data-activity/data-pair-coding attributes, semantic-four pair coding and miss
 * → good/hard/again rating) but makes every mismatch explicit: a red shake on
 * both tiles plus a «Спробуйте ще раз» notice that stays until the learner acts.
 */
function PracticeMatchBoard({
  pairs,
  instruction,
  isUkrainian,
  showEnglishSubtitles,
  onComplete,
  onMatch,
}: {
  pairs: MatchPair[];
  instruction?: ReactNode;
  isUkrainian: boolean;
  showEnglishSubtitles: boolean;
  onComplete(): void;
  onMatch?: (pairIndex: number, rating: PracticeRating) => void;
}) {
  const [selectedLeft, setSelectedLeft] = useState<number | null>(null);
  const [matched, setMatched] = useState<ReadonlySet<number>>(() => new Set());
  const [matchedOrder, setMatchedOrder] = useState<ReadonlyMap<number, number>>(() => new Map());
  const [wrongPair, setWrongPair] = useState<{ left: number; right: number } | null>(null);
  const [misses, setMisses] = useState<Record<number, number>>({});
  const [missNotice, setMissNotice] = useState(false);
  const [missTeach, setMissTeach] = useState<DrillFeedback | null>(null);
  const completedRef = useRef(false);
  const missTimerRef = useRef<number | null>(null);

  useEffect(
    () => () => {
      if (missTimerRef.current !== null) window.clearTimeout(missTimerRef.current);
    },
    [],
  );

  // Deterministic right-column order (content-seeded), stable across re-renders.
  const shuffledRight = useMemo(() => shuffle(pairs.map((_, index) => index)), [pairs]);

  const allMatched = pairs.length > 0 && matched.size === pairs.length;
  useEffect(() => {
    if (allMatched && !completedRef.current) {
      completedRef.current = true;
      onComplete();
    }
  }, [allMatched, onComplete]);

  function handleLeftClick(index: number) {
    if (matched.has(index) || wrongPair) return;
    setSelectedLeft(index);
    setMissNotice(false);
    setMissTeach(null);
  }

  function handleRightClick(originalIndex: number) {
    if (selectedLeft === null || matched.has(originalIndex) || wrongPair) return;
    if (selectedLeft === originalIndex) {
      const nextMatched = new Set(matched);
      nextMatched.add(originalIndex);
      const nextOrder = new Map(matchedOrder);
      nextOrder.set(originalIndex, nextMatched.size);
      const currentMisses = misses[selectedLeft] ?? 0;
      const rating: PracticeRating =
        currentMisses === 0 ? 'good' : currentMisses === 1 ? 'hard' : 'again';
      setMatched(nextMatched);
      setMatchedOrder(nextOrder);
      setSelectedLeft(null);
      setMissNotice(false);
      setMissTeach(null);
      onMatch?.(selectedLeft, rating);
      return;
    }
    // Wrong pair: count the miss (feeds the eventual rating), flash red, and
    // keep a visible «try again» notice — never silently deselect (#6721).
    // #6789: the notice alone de-selects but doesn't teach anything — pair it
    // with the attested word ↔ gloss the learner missed (same bar as choice).
    setMisses((prev) => ({ ...prev, [selectedLeft]: (prev[selectedLeft] ?? 0) + 1 }));
    setWrongPair({ left: selectedLeft, right: originalIndex });
    setMissNotice(true);
    setMissTeach(matchMissFeedback(pairs[selectedLeft]!));
    if (missTimerRef.current !== null) window.clearTimeout(missTimerRef.current);
    missTimerRef.current = window.setTimeout(() => {
      setWrongPair(null);
      setSelectedLeft(null);
    }, PRACTICE_MATCH_MISS_FLASH_MS);
  }

  const pairTag = (originalIndex: number): string | null => {
    const order = matchedOrder.get(originalIndex);
    return order === undefined ? null : circledNumber(order);
  };

  const pairAccessibleName = (
    originalIndex: number,
    side: 'left' | 'right',
  ): string | undefined => {
    if (!matched.has(originalIndex)) return undefined;
    const pair = pairs[originalIndex];
    if (!pair) return undefined;
    const order = matchedOrder.get(originalIndex);
    const tag = order ? circledNumber(order) : '';
    const partner = side === 'left' ? pair.right : pair.left;
    if (isUkrainian) {
      return `${pair.left} — ${pair.right}, пара ${tag}, з’єднано з ${partner}`;
    }
    return `${pair.left} — ${pair.right}, pair ${tag}, matched with ${partner}`;
  };

  return (
    <div data-activity="match-up">
      {instruction ? (
        <p aria-live="polite">
          <strong>{instruction}</strong>
        </p>
      ) : null}
      <div
        aria-live="polite"
        style={{
          position: 'absolute',
          width: '1px',
          height: '1px',
          padding: 0,
          margin: '-1px',
          overflow: 'hidden',
          clip: 'rect(0, 0, 0, 0)',
          whiteSpace: 'nowrap',
          border: 0,
        }}
      >
        {isUkrainian
          ? `З’єднано ${matched.size} з ${pairs.length}`
          : `Matched ${matched.size} of ${pairs.length}`}
      </div>
      <div className="matchUpContainer" data-pair-coding="semantic-four">
        <div className="matchColumn" data-activity="match-left-column">
          {pairs.map((pair, index) => (
            <button
              key={`left-${index}`}
              className={`matchItem ${matched.has(index) ? 'matched' : ''} ${
                selectedLeft === index ? 'selected' : ''
              } ${wrongPair?.left === index ? 'wrong' : ''} ${
                matched.has(index) ? PRACTICE_MATCH_PAIR_CODING_CLASS : ''
              }`}
              data-activity="match-left-tile"
              data-matched={matched.has(index) ? 'true' : 'false'}
              data-pair-coding="semantic-four"
              data-pair-token={index % PRACTICE_MATCH_TOKENS.length}
              data-selected={selectedLeft === index ? 'true' : 'false'}
              data-original-index={index}
              aria-pressed={selectedLeft === index}
              aria-label={pairAccessibleName(index, 'left')}
              style={
                {
                  '--match-pair-token': PRACTICE_MATCH_TOKENS[index % PRACTICE_MATCH_TOKENS.length],
                } as CSSProperties
              }
              onClick={() => handleLeftClick(index)}
              disabled={matched.has(index)}
            >
              {parseMarkdown(pair.left)}
              {pairTag(index) ? (
                <span className="matchPairTag" aria-hidden="true">
                  {pairTag(index)}
                </span>
              ) : null}
            </button>
          ))}
        </div>
        <div className="matchColumn" data-activity="match-right-column">
          {shuffledRight.map((originalIndex, displayIndex) => (
            <button
              key={`right-${displayIndex}`}
              className={`matchItem ${matched.has(originalIndex) ? 'matched' : ''} ${
                wrongPair?.right === originalIndex ? 'wrong' : ''
              } ${matched.has(originalIndex) ? PRACTICE_MATCH_PAIR_CODING_CLASS : ''}`}
              data-activity="match-right-tile"
              data-matched={matched.has(originalIndex) ? 'true' : 'false'}
              data-original-index={originalIndex}
              data-pair-coding="semantic-four"
              data-pair-token={originalIndex % PRACTICE_MATCH_TOKENS.length}
              aria-label={pairAccessibleName(originalIndex, 'right')}
              style={
                {
                  '--match-pair-token':
                    PRACTICE_MATCH_TOKENS[originalIndex % PRACTICE_MATCH_TOKENS.length],
                } as CSSProperties
              }
              onClick={() => handleRightClick(originalIndex)}
              disabled={matched.has(originalIndex)}
            >
              {parseMarkdown(pairs[originalIndex]!.right)}
              {pairTag(originalIndex) ? (
                <span className="matchPairTag" aria-hidden="true">
                  {pairTag(originalIndex)}
                </span>
              ) : null}
            </button>
          ))}
        </div>
      </div>
      {missNotice ? (
        <p
          className="lexicon-practice-warning practice-match-miss"
          role="status"
          data-testid="practice-match-miss"
        >
          <ChromeDual uk="✗ Спробуйте ще раз" en="✗ Try again" />
        </p>
      ) : null}
      <DrillFeedbackPanel
        feedback={missTeach}
        testId="practice-match-teach"
        showEnglishSubtitles={showEnglishSubtitles}
      />
      {allMatched ? (
        <p
          className="lexicon-practice-muted practice-match-success"
          role="status"
          data-activity="match-feedback"
          data-correct="true"
        >
          <ChromeDual uk="✓ Все з’єднано правильно!" en="All matched correctly!" />
        </p>
      ) : null}
    </div>
  );
}

/** Digit 1–n shortcuts for multiple-choice option lists (drill/choice). */
function DigitChoiceShortcuts({
  options,
  answerLocked,
  onChoice,
}: {
  options: ChoiceOption[];
  answerLocked: boolean;
  onChoice(option: ChoiceOption): void;
}) {
  useEffect(() => {
    if (answerLocked || options.length === 0) return undefined;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.altKey || event.ctrlKey || event.metaKey) return;
      const target = event.target as HTMLElement | null;
      if (target?.closest?.('button, a, input, textarea, select, [role="button"]')) return;
      const digit = Number.parseInt(event.key, 10);
      if (!Number.isFinite(digit) || digit < 1 || digit > options.length) return;
      event.preventDefault();
      onChoice(options[digit - 1]!);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [answerLocked, onChoice, options]);
  return null;
}

/**
 * #8167: Interactive Case Selector bar for nominal declension drills.
 * Supports quick presets (All Oblique, Vocative Only, Dative & Locative Contrast, Plural Endings),
 * individual case multi-select, and number scope toggles.
 */
export function CaseSelectorBar({
  filter,
  onPresetSelect,
  onToggleCase,
  onToggleNumber,
  chromeLocale,
}: {
  filter: CaseFilterState;
  onPresetSelect: (presetId: CasePresetId) => void;
  onToggleCase: (c: UkrainianCaseKey) => void;
  onToggleNumber: (n: UkrainianNumberKey) => void;
  chromeLocale: 'uk' | 'en';
}) {
  return (
    <div className="lexicon-case-selector-bar" data-testid="practice-case-selector">
      <div className="case-selector-presets" role="group" aria-label="Швидкі набори відмінків">
        <span className="case-selector-heading">
          {chromeLocale === 'uk' ? 'Набори:' : 'Presets:'}
        </span>
        {Object.values(CASE_PRESETS).map((preset) => {
          const isActive = filter.activePreset === preset.id;
          return (
            <button
              key={preset.id}
              type="button"
              className={`case-preset-chip ${isActive ? 'active' : ''}`}
              data-testid={`case-preset-${preset.id}`}
              data-active={isActive ? 'true' : 'false'}
              onClick={() => onPresetSelect(preset.id)}
            >
              {chromeLocale === 'uk' ? preset.labelUk : preset.labelEn}
            </button>
          );
        })}
      </div>
      <div className="case-selector-toggles">
        <div className="case-toggle-group" role="group" aria-label="Відмінки">
          <span className="case-selector-heading">
            {chromeLocale === 'uk' ? 'Відмінки:' : 'Cases:'}
          </span>
          <div className="case-chip-list">
            {ALL_UKRAINIAN_CASES.map((caseKey) => {
              const checked = filter.cases.includes(caseKey);
              const meta = CASE_LABELS_MAP[caseKey];
              return (
                <label
                  key={caseKey}
                  className={`case-checkbox-chip ${checked ? 'selected' : ''}`}
                  data-testid={`case-chip-${caseKey}`}
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => onToggleCase(caseKey)}
                    aria-label={chromeLocale === 'uk' ? meta.uk : meta.en}
                  />
                  <span>{chromeLocale === 'uk' ? meta.uk : meta.en}</span>
                </label>
              );
            })}
          </div>
        </div>
        <div className="number-toggle-group" role="group" aria-label="Число">
          <span className="case-selector-heading">
            {chromeLocale === 'uk' ? 'Число:' : 'Number:'}
          </span>
          <div className="case-chip-list">
            {ALL_NUMBERS.map((numKey) => {
              const checked = filter.numbers.includes(numKey);
              const meta = NUMBER_LABELS_MAP[numKey];
              return (
                <label
                  key={numKey}
                  className={`case-checkbox-chip ${checked ? 'selected' : ''}`}
                  data-testid={`number-chip-${numKey}`}
                >
                  <input
                    type="checkbox"
                    checked={checked}
                    onChange={() => onToggleNumber(numKey)}
                    aria-label={chromeLocale === 'uk' ? meta.uk : meta.en}
                  />
                  <span>{chromeLocale === 'uk' ? meta.uk : meta.en}</span>
                </label>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}

interface ModeCardProps {
  practiceMode: VisiblePracticeModeFilter;
  meta: (typeof MODE_META)[VisiblePracticeModeFilter];
  modeCount: number;
  modeDataLoaded: boolean;
  isRecommended?: boolean;
  focusTag?: { uk: string; en: string };
  levelRequirement?: ModeLevelRequirement;
  chromeLocale: 'en' | 'uk';
  onHover: (mode: VisiblePracticeModeFilter | null) => void;
  onSelect: (mode: VisiblePracticeModeFilter) => void;
}

function ModeCard({
  practiceMode,
  meta,
  modeCount,
  modeDataLoaded,
  isRecommended,
  focusTag,
  levelRequirement,
  chromeLocale,
  onHover,
  onSelect,
}: ModeCardProps) {
  const isLevelGated = levelRequirement?.isGated ?? false;
  const modeEmpty = practiceMode !== 'mixed' && modeDataLoaded && modeCount === 0;
  return (
    <button
      key={practiceMode}
      type="button"
      className="k3-mode-card"
      data-mode={practiceMode}
      data-accent={meta.accent}
      data-recommended={isRecommended ? 'true' : undefined}
      data-mode-count={modeCount}
      data-mode-empty={modeEmpty ? 'true' : undefined}
      data-level-gated={isLevelGated ? 'true' : undefined}
      disabled={modeEmpty && !isLevelGated}
      aria-disabled={modeEmpty ? 'true' : undefined}
      title={
        isLevelGated && levelRequirement?.tooltip
          ? chromeLocale === 'uk'
            ? levelRequirement.tooltip.uk
            : levelRequirement.tooltip.en
          : undefined
      }
      aria-describedby="mode-detail-line"
      onMouseEnter={() => onHover(practiceMode)}
      onMouseLeave={() => onHover(null)}
      onFocus={() => onHover(practiceMode)}
      onBlur={() => onHover(null)}
      onClick={() => onSelect(practiceMode)}
    >
      {isRecommended ? (
        <span className="k3-mode-card-recommended-badge">
          <span aria-hidden="true">★ </span>
          {chromeLocale === 'uk' ? 'Рекомендовано' : 'Recommended'}
        </span>
      ) : null}
      {focusTag ? (
        <span className="k3-mode-card-pos-badge">
          {chromeLocale === 'uk' ? focusTag.uk : focusTag.en}
        </span>
      ) : null}
      {isLevelGated && levelRequirement?.badgeText ? (
        <span
          className="k3-mode-card-level-badge"
          data-testid={`practice-mode-level-badge-${practiceMode}`}
        >
          {levelRequirement.badgeText}
        </span>
      ) : null}
      <span className="k3-mode-title">{chromeLocale === 'uk' ? meta.title : meta.en}</span>
      <span className="k3-mode-step">{chromeLocale === 'uk' ? meta.step : meta.stepEn}</span>
      <span className="k3-mode-desc">
        {chromeLocale === 'uk' ? meta.description : meta.descriptionEn}
      </span>
      {modeEmpty ? (
        <span className="k3-mode-empty-note">
          {isLevelGated && levelRequirement?.note ? (
            chromeLocale === 'uk' ? levelRequirement.note.uk : levelRequirement.note.en
          ) : (
            <ChromeText k="practice.modeNoExercises" />
          )}
        </span>
      ) : null}
      <span
        className="k3-mode-count"
        data-testid={`practice-mode-count-${practiceMode}`}
      >
        <span aria-hidden="true">{modeCount}</span>
        <span className="sr-only">
          {modeCountAccessibleSuffix(modeCount, chromeLocale)}
        </span>
      </span>
    </button>
  );
}

export default function LexiconPractice(props: LexiconPracticeProps) {
  return (
    <PracticeErrorBoundary>
      <LexiconPracticeIsland {...props} />
    </PracticeErrorBoundary>
  );
}

function LexiconPracticeIsland({
  deckLevel = 'A1',
  shardBaseUrl = '/lexicon',
  initialDeck,
  initialMode = 'mixed',
  autoStart = false,
}: LexiconPracticeProps) {
  const [deck, setDeck] = useState<PracticeDeckData | null>(() => normalizeInitialDeck(initialDeck));
  const [clozeLoaded, setClozeLoaded] = useState(() => {
    const normalized = normalizeInitialDeck(initialDeck);
    return hasLoadedDrillShards(normalized);
  });
  const [sessionPhase, setSessionPhase] = useState<SessionPhase>(
    autoStart && isPracticeModeEnabled(initialMode) ? 'active' : 'idle',
  );
  const [sessionSeed, setSessionSeed] = useState(() => makePracticeSessionSeed());
  const [mode, setMode] = useState<PracticeModeFilter>(() =>
    initialMode === 'cloze' && dictionaryExerciseCounts(deck?.level ?? deckLevel, deck?.deckVersion)?.cloze === 0
      ? 'mixed' : initialMode,
  );
  const [sessionBudget, setSessionBudget] = useState<SessionBudget>(20);
  const [sessionPlan, setSessionPlan] = useState<SessionScopeStats | null>(null);
  const [plannedReviews, setPlannedReviews] = useState(0);
  const [plannedTotal, setPlannedTotal] = useState(0);
  const [sessionCompleted, setSessionCompleted] = useState(0);
  const [reviewsCompleted, setReviewsCompleted] = useState(0);
  const [sessionNewIntroduced, setSessionNewIntroduced] = useState(0);
  const [extensionUsed, setExtensionUsed] = useState(0);
  const [unresolvedCardKeys, setUnresolvedCardKeys] = useState<Set<string>>(() => new Set());
  const [deferredLemmas, setDeferredLemmas] = useState<PracticeLexeme[]>([]);
  const [sessionCorrect, setSessionCorrect] = useState(0);
  const [sessionLapsed, setSessionLapsed] = useState(0);
  const [advancedToReview, setAdvancedToReview] = useState<string[]>([]);
  /**
   * #6722: every lemma missed this session (deduplicated, most-recent-last) — the
   * results screen used to dead-end without ever surfacing which two words the
   * learner actually got wrong.
   */
  const [sessionMisses, setSessionMisses] = useState<SessionMissItem[]>([]);
  const [resumeSnapshots, setResumeSnapshots] = useState<PracticeSessionSnapshots>({});
  const [heritageContext, setHeritageContext] = useState<HeritagePracticeContext>(readLearnerContext);
  const [learnerLevel, setLearnerLevel] = useState<CefrLevel>(() =>
    heritageContext.source === 'unknown' ? normalizeCefrLevel(deckLevel) : heritageContext.level,
  );
  const [focusedLemmaId, setFocusedLemmaId] = useState<string | null>(null);
  const [focusLookupMiss, setFocusLookupMiss] = useState(false);
  // §6b weak-area focus: when set, the session poolFilter is narrowed to this weakness.
  const [focusWeakness, setFocusWeakness] = useState<WeakArea | null>(null);
  const [reviewLog, setReviewLog] = useState<ReviewLogEntry[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ uk: string; en?: string } | null>(null);
  const [revision, setRevision] = useState(0);
  const [history, setHistory] = useState<SelectionHistoryItem[]>([]);
  // Advance only when Next presents another item; retained history is capped at 50.
  const [presentationSeq, setPresentationSeq] = useState(0);
  const [answerLocked, setAnswerLocked] = useState(false);
  // After ANY answer (correct or wrong), park the scored outcome here instead of
  // auto-advancing so the learner explicitly continues via «Далі →» or Enter.
  const [pendingOutcome, setPendingOutcome] = useState<CompletionOutcome | null>(null);
  const [streak, setStreak] = useState<StreakState>({
    version: 1,
    current: 0,
    lastPracticeDate: null,
  });
  const [, setMastered] = useState(0);
  const [dailyNewCount, setDailyNewCount] = useState(0);
  const [storageWarning, setStorageWarning] = useState<string | null>(null);
  const [clozeInput, setClozeInput] = useState('');
  const [clozeFeedback, setClozeFeedback] = useState<ClozeFeedback | null>(null);
  const [clozeAttemptRecorded, setClozeAttemptRecorded] = useState(false);
  // Opus P0-6: a case-miss used to clear the input and loop forever with no lock —
  // a learner who knew the word but not the case could cycle its paradigm
  // indefinitely. Cap case-misses so the second one locks and reveals via the
  // existing PracticeFormRail path, same as any other locked cloze result.
  const [clozeCaseMissCount, setClozeCaseMissCount] = useState(0);
  const clozeCaseMissOutcomeRef = useRef<CompletionOutcome | null>(null);
  const [heritageFeedback, setHeritageFeedback] = useState<HeritageFeedback | null>(null);
  const [paronymFeedback, setParonymFeedback] = useState<DrillFeedback | null>(null);
  const [stressSelectedPosition, setStressSelectedPosition] = useState<number | null>(null);
  const [paradigmSelectedLabel, setParadigmSelectedLabel] = useState<string | null>(null);
  const [paronymSelectedLabel, setParonymSelectedLabel] = useState<string | null>(null);
  const [heritageSelectedLabel, setHeritageSelectedLabel] = useState<string | null>(null);
  /** Generic wrong/selected marking for classify/paradigm/synonym/choice MC lists
   * (paronym and heritage keep their own dedicated state above — those feed
   * PracticeFormRail/slot copy, not just the option list). */
  const [choiceSelectedLabel, setChoiceSelectedLabel] = useState<string | null>(null);
  /**
   * #6722: explanatory correct/wrong sentence for choice ('Вибір'), classify ('Група'),
   * and stress ('Наголос') drills — brings them up to the paronym-drill bar instead of
   * leaving a bare red ✗ / green outline with no teaching content.
   */
  const [choiceFeedback, setChoiceFeedback] = useState<DrillFeedback | null>(null);
  const [caseFilter, setCaseFilter] = useState<CaseFilterState>(() => loadCaseFilter());

  function handleCasePresetSelect(presetId: CasePresetId) {
    const preset = CASE_PRESETS[presetId];
    if (!preset) return;
    const next: CaseFilterState = {
      cases: [...preset.cases],
      numbers: [...preset.numbers],
      activePreset: presetId,
    };
    setCaseFilter(next);
    saveCaseFilter(next);
  }

  function handleToggleCase(c: UkrainianCaseKey) {
    const current = new Set(caseFilter.cases);
    if (current.has(c)) {
      if (current.size > 1) current.delete(c);
    } else {
      current.add(c);
    }
    const nextCases = ALL_UKRAINIAN_CASES.filter((item) => current.has(item));
    const next: CaseFilterState = {
      cases: nextCases,
      numbers: caseFilter.numbers,
      activePreset: detectPreset(nextCases, caseFilter.numbers),
    };
    setCaseFilter(next);
    saveCaseFilter(next);
  }

  function handleToggleNumber(n: UkrainianNumberKey) {
    const current = new Set(caseFilter.numbers);
    if (current.has(n)) {
      if (current.size > 1) current.delete(n);
    } else {
      current.add(n);
    }
    const nextNumbers = ALL_NUMBERS.filter((item) => current.has(item));
    const next: CaseFilterState = {
      cases: caseFilter.cases,
      numbers: nextNumbers,
      activePreset: detectPreset(caseFilter.cases, nextNumbers),
    };
    setCaseFilter(next);
    saveCaseFilter(next);
  }

  const [customSets, setCustomSets] = useState<CustomSet[]>(() => readLocalCustomSets());
  const [selectedDeckFilter, setSelectedDeckFilter] = useState<string>('all');
  const [deckPickerOpen, setDeckPickerOpen] = useState(false);
  const [isDriveSyncing, setIsDriveSyncing] = useState(false);
  const [driveSyncMsg, setDriveSyncMsg] = useState<string | null>(null);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newSetTitle, setNewSetTitle] = useState('');
  const [newSetLemmas, setNewSetLemmas] = useState('');
  // D7: changing deck/level while a session is active or resumable offers a fresh
  // session instead of silently discarding progress. `pendingDeckSwitch` holds the
  // NOT-YET-APPLIED choice; the chip visually reverts until the learner decides.
  const [pendingDeckSwitch, setPendingDeckSwitch] = useState<
    { kind: 'deck'; value: string } | { kind: 'level'; value: CefrLevel } | null
  >(null);
  const switchAcceptBtnRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    if (pendingDeckSwitch) {
      const focusAccept = () => {
        switchAcceptBtnRef.current?.focus();
      };
      focusAccept();
      const timer = setTimeout(focusAccept, 50);
      return () => clearTimeout(timer);
    }
  }, [pendingDeckSwitch]);

  const deckLemmaKeySet = useMemo(
    () => resolveDeckLemmaKeySet(selectedDeckFilter, customSets),
    [customSets, selectedDeckFilter],
  );

  const [activeMechanicsPos, setActiveMechanicsPos] = useState<MechanicsPosKey | null>(null);
  const [activeMechanicsCards, setActiveMechanicsCards] = useState<NormalizedMechanicsCard[] | null>(null);
  const [activeMechanicsLoading, setActiveMechanicsLoading] = useState(false);
  const [hoveredMechanicsPos, setHoveredMechanicsPos] = useState<MechanicsPosKey | null>(null);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [activeTrack, setActiveTrack] = useState<PracticeTrackId>('all');

  const handleSelectMechanicsMode = useCallback(async (pos: MechanicsPosKey) => {
    try {
      setActiveMechanicsLoading(true);
      const loaded = await loadMechanicsDeck(pos);
      setActiveMechanicsCards(loaded);
      setActiveMechanicsPos(pos);
    } catch (err) {
      console.error(`Failed to load mechanics deck for ${pos}:`, err);
    } finally {
      setActiveMechanicsLoading(false);
    }
  }, []);

  const handleGoogleDriveSync = useCallback(async () => {
    setIsDriveSyncing(true);
    setDriveSyncMsg('Авторизація через Google...');
    try {
      let token = getInMemoryAccessToken();
      if (!token) {
        token = await requestGoogleAccessToken();
      }
      setDriveSyncMsg('Синхронізація з Google Drive...');
      const result = await syncCustomSetsToDrive(token);
      setIsDriveSyncing(false);
      if (result.success) {
        setDriveSyncMsg(`Успішно! Синхронізовано колод: ${result.customSetsSynced}`);
        setCustomSets(readLocalCustomSets());
      } else {
        setDriveSyncMsg(`Помилка: ${result.message}`);
      }
    } catch (err: any) {
      setIsDriveSyncing(false);
      setDriveSyncMsg(err?.message || 'Google Auth Error');
    }
  }, []);

  const handleCreateCustomSetSubmit = useCallback((e: React.FormEvent) => {
    e.preventDefault();
    if (!newSetTitle.trim()) return;
    const lemmas = newSetLemmas
      .split(/[\n,;]+/)
      .map((s) => s.trim())
      .filter(Boolean);
    const created = saveLocalCustomSet({
      title: newSetTitle.trim(),
      lemma_keys: lemmas,
    });
    setCustomSets(readLocalCustomSets());
    setSelectedDeckFilter(created.id);
    setShowCreateModal(false);
    setNewSetTitle('');
    setNewSetLemmas('');
  }, [newSetTitle, newSetLemmas]);

  const [dueShards, setDueShards] = useState<PracticeIndexShard[] | null>(null);
  const dueIndex = useMemo(() => dueShards?.flatMap(shard => shard.items ?? []) ?? null, [dueShards]);
  const [dailySnapshot, setDailySnapshot] = useState<DailyPracticeDeckSnapshot | null>(null);
  // #6723: the daily snapshot is rebuilt every time the learner re-enters idle
  // (after a session, a level switch, a re-roll). `deriveDailyPracticeRows` only
  // counts reviews NEWER than `snapshot.createdAt`, so a fresh `createdAt` on every
  // rebuild hid the just-finished session from the stats tiles (ВИВЧЕНО stayed 0,
  // НОВІ stayed 12). Pin the day's baseline to the FIRST build so today's earlier
  // reviews survive later rebuilds. Keyed by calendar day, not level/deck: a level
  // switch must not erase this morning's progress from the tiles either.
  const dailySnapshotBaselineRef = useRef<{ date: string; createdAt: number } | null>(null);
  const [dailyLexemes, setDailyLexemes] = useState<Map<string, PracticeLexeme>>(() => new Map());
  const [dailySnapshotLoading, setDailySnapshotLoading] = useState(false);
  const [dailyReRollCount, setDailyReRollCount] = useState(() => readDailyReRollCount(todayKey()));
  // #6146: the calendar day `dailyReRollCount` was established for. `useState`'s
  // initializer only runs at mount, so a tab left open across local midnight would
  // otherwise keep applying yesterday's re-roll offset to today's `dateSeed` — the
  // picks-fetch effect below and the midnight timer both compare against this to
  // catch the rollover and reset the count back to the day's default draw (0).
  const dailyReRollDateRef = useRef(todayKey());
  // #6132: explicit re-draw of today's featured set — see the effect below that folds
  // this count into the pickDaily seed via `reRollSeed`.
  const reRollDailyPicks = useCallback(() => {
    const dateKey = todayKey();
    // #6146: a tap landing before the day-rollover reset has run (midnight timer not
    // yet fired, effect not yet re-run) must not continue incrementing yesterday's
    // count — start the new day's re-roll sequence at 1, not stale-count + 1.
    const dayChanged = dailyReRollDateRef.current !== dateKey;
    dailyReRollDateRef.current = dateKey;
    setDailyReRollCount((count) => {
      const next = (dayChanged ? 0 : count) + 1;
      writeDailyReRollCount(dateKey, next);
      return next;
    });
  }, []);
  // #6146: catch a day rollover while the tab stays open (idle, no props changing) by
  // arming a timer for the next local midnight rather than polling. On fire, reset the
  // re-roll count if the day actually advanced, then rearm for the following midnight.
  useEffect(() => {
    let timeoutId: ReturnType<typeof setTimeout>;
    const armForNextMidnight = () => {
      const now = new Date();
      const nextMidnight = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1, 0, 0, 5);
      timeoutId = setTimeout(() => {
        const currentDateKey = todayKey();
        if (dailyReRollDateRef.current !== currentDateKey) {
          dailyReRollDateRef.current = currentDateKey;
          setDailyReRollCount(0);
        }
        armForNextMidnight();
      }, Math.max(0, nextMidnight.getTime() - now.getTime()));
    };
    armForNextMidnight();
    return () => clearTimeout(timeoutId);
  }, []);
  const [hoveredMode, setHoveredMode] = useState<VisiblePracticeModeFilter | null>(null);
  const {
    hoveredZnoDeckId,
    setHoveredZnoDeckId,
    setActiveZnoDeckId,
    activeZnoDeck,
    activeZnoDeckLoading,
    activeZnoDeckError,
    retryActiveZnoDeck,
  } = useZnoPracticeOverlay();
  const znoSessionControlsRef = useRef<ZnoSessionControls>(null);
  const [hoveredCultureDeck, setHoveredCultureDeck] = useState(false);
  const {
    activeCulturePractice,
    setActiveCulturePractice,
    cultureDrills,
    cultureLoading,
    cultureError,
    retryCulturePractice,
  } = useErrorCorrectionPracticeOverlay();
  const [publishedLevels] = useState<Set<CefrLevel>>(
    () => new Set(PUBLISHED_PRACTICE_LEVELS as unknown as CefrLevel[]),
  );
  const stageRef = useRef<HTMLDivElement | null>(null);
  const stageShellRef = useRef<HTMLDivElement | null>(null);
  const secondaryToolsRef = useRef<HTMLDetailsElement | null>(null);
  const deckRequestId = useRef(0);
  const sessionStartedAtRef = useRef(Date.now());
  const didInitRef = useRef(false);
  // Consumption source of truth for the parked answer outcome. `advancePending`
  // claims it via this ref (not the closed-over `pendingOutcome` state) so a rapid
  // double-advance (double-Enter, or Enter+click) before React re-renders resolves to
  // exactly ONE `advanceSelection` — the second call reads a null ref and no-ops.
  const pendingOutcomeRef = useRef<CompletionOutcome | null>(null);
  // The answer is committed when the learner rates it, while «Далі →» only
  // dismisses the teaching feedback and reveals the next card. Keep that
  // committed count outside React state so a rapid Enter/click can never make
  // the advance path count the same answer twice.
  const pendingCompletionRef = useRef<number | null>(null);
  const advanceButtonRef = useRef<HTMLButtonElement | null>(null);
  // Selection ref used to stabilize the in-flight item across live deck merges (pool growth from
  // background level shards). Within one presentation we keep returning the
  // prior selection object so a B1 card is not yanked when an A1/A2 shard lands mid-item.
  const committedSelectionRef = useRef<{ selection: PracticeSelection; presentationSeq: number } | null>(null);
  // Deduping cache for shard JSON fetches (by full URL) so index shards fetched by the eager
  // due-count effect are not re-fetched by ensure, and no shard is fetched twice.
  const shardJsonCacheRef = useRef(new Map<string, Promise<unknown>>());
  // #8843: a deck with its own served artifacts (the teacher deck) practises in
  // `TeacherDeckPractice`, never through the CEFR shards or their key fallback.
  const artifactDeck = useMemo(() => getArtifactPracticeDeck(selectedDeckFilter), [selectedDeckFilter]);
  const [artifactSessionActive, setArtifactSessionActive] = useState(false);
  const loadArtifactDeck = useCallback(() => {
    if (!artifactDeck) return Promise.reject(new Error('no artifact deck selected'));
    return loadTeacherDeck(artifactDeck.id, artifactDeck.practice, shardBaseUrl, (url) =>
      getShardJson(url, shardJsonCacheRef.current),
    );
  }, [artifactDeck, shardBaseUrl]);
  const [chromeLocale, setChromeLocale] = useState<'en' | 'uk'>(() =>
    typeof document !== 'undefined'
      ? ((document.documentElement.dataset.chromeLocale as 'en' | 'uk') || 'en')
      : 'en',
  );
  useEffect(() => {
    if (typeof document === 'undefined') return;
    const el = document.documentElement;
    setChromeLocale((el.dataset.chromeLocale as 'en' | 'uk') || 'en');
    const obs = new MutationObserver(() =>
      setChromeLocale((el.dataset.chromeLocale as 'en' | 'uk') || 'en'),
    );
    obs.observe(el, { attributes: true, attributeFilter: ['data-chrome-locale'] });
    return () => obs.disconnect();
  }, []);
  // Content glosses only (A1 pedagogy + EN chrome). Practice chrome is pure
  // chromeLocale via ChromeText/ChromeDual — never slash-dual (#5503).
  const showEnglishSubtitles = learnerLevel === 'A1' || chromeLocale === 'en';

  // D10: the Words-of-the-Day zone's source line names the active deck. `null`
  // for 'all' (and for a stale/deleted deck id) falls back to the plain title.
  const activeDeckTitles = useMemo(() => {
    if (selectedDeckFilter === 'all') return null;
    if (selectedDeckFilter === 'virtual_teacher_lesson') {
      return { uk: 'Відібрана добірка', en: 'Curated Deck' };
    }
    if (selectedDeckFilter === 'virtual_teacher_table') {
      const teacherTableDeck = getTeacherTableVirtualDeck();
      return { uk: teacherTableDeck.titleUk, en: teacherTableDeck.title };
    }
    const title = customSets.find((s) => s.id === selectedDeckFilter)?.title;
    return title ? { uk: title, en: title } : null;
  }, [selectedDeckFilter, customSets]);
  const modeDetail = hoveredCultureDeck
    ? CULTURE_DECK_META
    : hoveredZnoDeckId
      ? ZNO_MODE_META[hoveredZnoDeckId]
      : hoveredMechanicsPos
        ? {
            description: MECHANICS_DECK_META[hoveredMechanicsPos].descriptionUk,
            descriptionEn: MECHANICS_DECK_META[hoveredMechanicsPos].descriptionEn,
          }
        : MODE_META[hoveredMode ?? 'mixed'];

  // #6544: compact above-fold chip label (keeps Drive/Manage folded per #6336).
  const activeDeckChipLabel = useMemo(() => {
    if (selectedDeckFilter === 'virtual_teacher_lesson') {
      return CHROME_STRINGS[chromeLocale]['practice.deckCurated'];
    }
    if (selectedDeckFilter === 'virtual_teacher_table') {
      const teacherTableDeck = getTeacherTableVirtualDeck();
      return chromeLocale === 'uk' ? teacherTableDeck.titleUk : teacherTableDeck.title;
    }
    if (selectedDeckFilter === 'all') {
      return `${CHROME_STRINGS[chromeLocale]['practice.deckAllWords']} (${learnerLevel})`;
    }
    return customSets.find((s) => s.id === selectedDeckFilter)?.title
      ?? CHROME_STRINGS[chromeLocale]['practice.deckAllWords'];
  }, [selectedDeckFilter, customSets, chromeLocale, learnerLevel]);

  const activeDeckChipIcon =
    selectedDeckFilter === 'virtual_teacher_lesson'
      ? '🎓'
      : selectedDeckFilter === 'virtual_teacher_table'
        ? '📋'
      : selectedDeckFilter === 'all'
        ? '🌐'
        : '⭐';

  const matchedSelectedRatingRef = useRef<PracticeRating | null>(null);
  const matchingTargetOutcomeRef = useRef<CompletionOutcome | null>(null);

  // Reset all per-item feedback/lock state. Shared by the selection-change effect and
  // `advancePending` so a wrong answer that re-surfaces the SAME item (a lapsed card the
  // selector picks again — same `itemId`, so the effect does not re-fire) still starts
  // clean: no stale lock, cloze input/feedback, or parked outcome.
  const resetItemFeedback = useCallback(() => {
    setAnswerLocked(false);
    setClozeInput('');
    setClozeFeedback(null);
    setClozeAttemptRecorded(false);
    setClozeCaseMissCount(0);
    clozeCaseMissOutcomeRef.current = null;
    setHeritageFeedback(null);
    setParonymFeedback(null);
    setStressSelectedPosition(null);
    setParadigmSelectedLabel(null);
    setParonymSelectedLabel(null);
    setHeritageSelectedLabel(null);
    setChoiceSelectedLabel(null);
    setChoiceFeedback(null);
    setPendingOutcome(null);
    pendingOutcomeRef.current = null;
    pendingCompletionRef.current = null;
    matchedSelectedRatingRef.current = null;
    matchingTargetOutcomeRef.current = null;
  }, []);

  useEffect(() => {
    if (didInitRef.current) return;
    didInitRef.current = true;

    const state = loadState();
    // §10.1: hydrate IndexedDB review-event log (migrates localStorage once).
    void ensureReviewEventLogReady();
    setStreak(readStreak());
    setMastered(masteredCount(MASTERED_THRESHOLD));
    setDailyNewCount(readNewCardsDailyState().count);
    setReviewLog([...state.reviews]);

    if (state.flags.storageFull) {
      setStorageWarning(SRS_STORAGE_FULL_WARNING);
    } else if (
      isPracticeStorageEphemeral() ||
      state.flags.storageWriteFailed ||
      state.flags.corrupt ||
      state.flags.migrationFailed
    ) {
      setStorageWarning(SRS_STORAGE_UNAVAILABLE_WARNING);
    }

    if (typeof window !== 'undefined') {
      const params = new URLSearchParams(window.location.search);
      const target = params.get('lemmaId');
      if (target) {
        // Keep #4744's single reactive auto-start path: initialize the resolved focus,
        // then let the focusedLemmaId effect below create the session exactly once.
        clearPracticeSessionSnapshots();
        setResumeSnapshots({});
        void initializeFocusedPractice(target);
      } else {
        const snapshots = readPracticeSessionSnapshots();
        const identity = currentSessionIdentity();
        const resumableSnapshots = Object.fromEntries(
          Object.entries(snapshots).filter(([, snapshot]) =>
            isPracticeSessionResumable(snapshot, Date.now(), identity),
          ),
        ) as PracticeSessionSnapshots;
        setResumeSnapshots(resumableSnapshots);
        const clozeLink = params.get('mode') === 'cloze' || params.get('resume') === 'cloze';
        if (dictionaryCounts?.cloze === 0 && (clozeLink || (autoStart && initialMode === 'cloze' && !deck))) {
          // Resume only a matching mixed session. A cloze snapshot has a different plan.
          const mixed = resumableSnapshots.mixed;
          void beginSession('mixed', mixed?.budget, mixed);
        }
      }
    }
  }, []);

  useEffect(() => {
    const normalized = normalizeInitialDeck(initialDeck);
    if (normalized) {
      setDeck(normalized);
      setClozeLoaded(hasLoadedDrillShards(normalized));
    }
  }, [initialDeck]);

  useEffect(() => {
    // A lazy cloze fallback already starts through beginSession after hydration.
    const isAutoStartTrigger = (autoStart && (initialMode !== 'cloze' || initialDeck)) || Boolean(focusedLemmaId);
    if (!isAutoStartTrigger || !deck || plannedTotal > 0) return;

    if (focusedLemmaId) {
      // Lemma deep-link: only that word. Identity cloze (blank = citation form)
      // is trivial when the URL already names the target — upgrade to morphology
      // / case drills from the paradigm when possible, else drop cloze mode.
      const filtered = stripIdentityClozeForLemmaFocus(deck, focusedLemmaId);
      const alreadyFocused =
        deck.index.length === filtered.index.length &&
        deck.index.every((item) => item.lemmaId === focusedLemmaId);
      // Compare cloze *content* (form/sentence/blankCase/options), not only ids/modes:
      // morphology upgrade keeps clozeId stable (CF P2 content-blind guard).
      const clozeAlreadyStripped =
        alreadyFocused &&
        lemmaFocusClozeContentKey(deck, focusedLemmaId) ===
          lemmaFocusClozeContentKey(filtered, focusedLemmaId);
      if (!clozeAlreadyStripped) {
        setDeck(filtered);
        return;
      }
    }

    const scopedIndex = withLoadedModeContent(
      sessionScopeIndexForMode(filterIndexByDeckFilter(deck.index, deckLemmaKeySet), mode),
      deck,
      mode,
    );
    // #6734: autoStart must not open an empty-mode session that later bleeds
    // antonym-polarity synonym rows (beginSession already refuses this path).
    if (scopedIndex.length === 0) {
      setPlannedTotal(0);
      setExtensionUsed(0);
      setSessionCompleted(0);
      return;
    }
    const plan = computeSessionScope(scopedIndex, sessionBudget, { dailyNewCount });
    resetSessionTracking(plan, sessionBudget);

    // Persist an initial snapshot for this newly started session so it is resumable.
    const nextSeed = makePracticeSessionSeed();
    setSessionSeed(nextSeed);
    sessionStartedAtRef.current = Date.now();
    const seededHistory = seedCrossSessionHistory(new Date());
    setHistory(seededHistory);
    const reviewSlots = sessionBudget === 'until-zero' ? plan.dueReviews : Math.min(plan.dueReviews, sessionBudget);
    const snapshot: PracticeSessionSnapshot = {
      sessionSeed: nextSeed,
      history: seededHistory,
      budget: sessionBudget,
      completed: 0,
      modeFilter: mode,
      level: learnerLevel,
      deckId: selectedDeckFilter,
      dateSeed: dateSeed(new Date()),
      startedAt: sessionStartedAtRef.current,
      extensionUsed: 0,
      sessionNewIntroduced: 0,
      plannedReviews: reviewSlots,
      plannedNew: plan.plannedNew,
      plannedTotal: plan.plannedTotal,
      reviewsCompleted: 0,
      unresolvedCardKeys: [],
    };
    writePracticeSessionSnapshot(mode, snapshot);
    setResumeSnapshots((snapshots) => ({ ...snapshots, [mode]: snapshot }));
  }, [
    autoStart,
    deck,
    deckLemmaKeySet,
    dailyNewCount,
    focusedLemmaId,
    initialDeck,
    initialMode,
    learnerLevel,
    mode,
    plannedTotal,
    sessionBudget,
  ]);

  useEffect(() => {
    const page = document.querySelector('.lexicon-practice-page');
    if (!page) return undefined;
    if (sessionPhase === 'active') {
      page.setAttribute('data-in-session', 'true');
    } else {
      page.removeAttribute('data-in-session');
    }
    return () => page.removeAttribute('data-in-session');
  }, [sessionPhase]);

  // #8382: On mobile viewports, smoothly scroll the active exercise card into view upon
  // session initiation so the learner isn't left looking at the bottom of the page or
  // the daily deck hero card after tapping a mode.
  useEffect(() => {
    if (sessionPhase === 'active') {
      const isMobile =
        typeof window !== 'undefined' &&
        (window.innerWidth <= 820 ||
          (Boolean(window.matchMedia) && window.matchMedia('(max-width: 820px)').matches));
      if (isMobile) {
        const prefersReducedMotion =
          typeof window !== 'undefined' &&
          Boolean(window.matchMedia) &&
          window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        const scrollTarget = () => {
          const target = stageShellRef.current ?? stageRef.current;
          target?.scrollIntoView({
            behavior: prefersReducedMotion ? 'instant' : 'smooth',
            block: 'start',
          });
        };
        if (typeof requestAnimationFrame === 'function') {
          requestAnimationFrame(scrollTarget);
        } else {
          setTimeout(scrollTarget, 0);
        }
      }
    }
  }, [sessionPhase]);

  // §6b: the weak-area chips are derived from `reviewLog` and only surface on the idle
  // home. Re-derive the log from storage every time we (re)enter idle so the chips reflect
  // the JUST-finished session's ratings — the in-session `refreshProgress` updates apply to
  // the active React tree, but a return to idle from summary/«Додому» must re-read the
  // persisted log so a newly-fixed (or newly-weak) case is shown or dropped immediately.
  useEffect(() => {
    if (!didInitRef.current || sessionPhase !== 'idle') return;
    setReviewLog([...loadState().reviews]);
  }, [sessionPhase]);

  // Eager-load ONLY the lightweight per-level index shards on mount (and on a
  // pre-session level change) so the «До повторення» tile reflects the
  // learner's real SRS due-count immediately — the most motivating number on the
  // home, and the reason a returning learner opens this page. The heavy
  // lexeme/cloze shards stay lazy until a mode actually starts (ensureDeck). Once a
  // full deck is loaded its own `index` supersedes this. The `cancelled` flag drops
  // a stale fetch when the learner switches level before it resolves.
  useEffect(() => {
    if (deck) {
      setDueShards(null);
      return;
    }
    let cancelled = false;
    void (async () => {
      try {
        const batches = await Promise.all(
          levelsForPractice().map(async (shardLevel) => {
            const url = `${shardBaseUrl}/practice-index.${shardLevel}.json`;
            try {
              return await getShardJson<PracticeIndexShard>(url, shardJsonCacheRef.current);
            } catch {
              return null;
            }
          }),
        );
        if (!cancelled) setDueShards(batches.filter(shard => shard !== null));
      } catch {
        if (!cancelled) setDueShards(null);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [deck, learnerLevel, shardBaseUrl]);

  // D2 (design delta 2026-07-26): the Words-of-the-Day zone renders the SAME 12
  // lemmas as /words-of-the-day/ — pickDailyForLevel(pool, level, dateSeed(now), 12)
  // over /lexicon/daily-pool.json (#6727: filter to the selected CEFR, then shuffle
  // only that subset — never re-rank-and-reshuffle the full 300). Recomputed fresh
  // from (pool, level, date) on every run rather than reused from a persisted
  // snapshot, so there is no stale cache to silently pin the carousel on one
  // word across days (confirmed live bug: борщ every visit, while the page
  // itself showed a rotating 12). Loads lexeme cores only for the levels
  // represented among today's picks so the preview rows have verified
  // lemma/gloss/pos data. The daily pool and practice-core shards are built
  // independently, so an orphaned pool row is normalized into a displayable
  // preview card from its verified pool metadata rather than rendering as —.
  //
  // D10 (amendment, 2026-07-27): 'All Words' keeps the above unchanged. Any other
  // deck filter draws the daily picks FROM THAT DECK instead — pickDaily(deckPool,
  // dateSeed(now) + deckSeed(deckId), 12) — so the featured zone (and its default
  // session) react to the learner's deck choice, not just the atlas-global pool.
  //
  // #6132: the operator's complaint was the SAME 12 every session that day, with no
  // way to see a different set without waiting for UTC midnight. `dailyReRollCount`
  // (persisted per calendar day) folds into the seed via `reRollSeed` — a re-roll tap
  // still produces a deterministic, testable draw, it just adds a third seed term.
  useEffect(() => {
    if (sessionPhase !== 'idle') return;
    if (artifactDeck) {
      // The artifact deck shows its own day plan; no CEFR daily picks for it.
      setDailySnapshot(null);
      setDailySnapshotLoading(false);
      return;
    }

    // #6146: defends against the midnight timer not having fired yet (e.g. this effect
    // re-runs from an unrelated dependency change in the first seconds of a new day) —
    // re-check the rollover here too rather than trusting the timer alone. Bail this run;
    // the reset below re-triggers the effect (dailyReRollCount is a dependency) with the
    // correct day-zero count.
    const currentDateKey = todayKey();
    if (dailyReRollDateRef.current !== currentDateKey) {
      dailyReRollDateRef.current = currentDateKey;
      if (dailyReRollCount !== 0) {
        setDailyReRollCount(0);
        return;
      }
    }

    let cancelled = false;
    setDailySnapshotLoading(true);

    void (async () => {
      try {
        const now = new Date();
        const dateKey = todayKey(now);
        const state = loadState();
        const indexSource = deck?.index ?? dueIndex ?? [];
        const deckLemmaKeys = resolveDeckLemmaKeys(selectedDeckFilter, customSets);

        let picks: DailyWord[] = [];
        let representedLevels: Set<string>;

        if (deckLemmaKeys === null) {
          const pool = await getShardJson<DailyWord[]>(
            '/lexicon/daily-pool.json',
            shardJsonCacheRef.current,
          );
          picks = pickDailyForLevel(
            pool,
            learnerLevel,
            dateSeed(now) + reRollSeed(dailyReRollCount),
            DAILY_PRACTICE_DECK_SIZE,
          );

          // Fetch lexeme cores only for levels represented among today's picks —
          // or all selected-level cores for the defined fallback when the daily
          // pool is empty.
          const levelsForDailyPreview = picks.length > 0
            ? picks.map((word) => word.cefr)
            : levelsForPractice();
          representedLevels = new Set(
            levelsForDailyPreview.filter((cefr): cefr is string => Boolean(cefr)),
          );
        } else {
          // A deck's words can sit at any level (or none — an unverified custom
          // import). Resolve its keys across the learner's complete accessible
          // range used for atlas-global picks. That gives level-less custom keys
          // their verified metadata without treating a missing CEFR as A1.
          representedLevels = new Set<string>(levelsForPractice());
        }

        // The atlas branch can skip this fetch once `deck` already covers the
        // learner's levels. The deck-scoped branch cannot: `deck` only gets
        // per-lemma coverage for the ACTIVE deck filter when a drill mode has
        // loaded cloze (`ensureDeckCustomSetCoverage`), which the idle setup
        // screen has often never triggered — so it fetches independently.
        const levelEntries = deck && deckLemmaKeys === null
          ? []
          : await Promise.all(
              Array.from(representedLevels).map(async (level) => {
                try {
                  const [lexemeShard, clozeShard] = await Promise.all([
                    getShardJson<PracticeLexemeShard>(
                      `${shardBaseUrl}/practice-lexemes.${level}.json`,
                      shardJsonCacheRef.current,
                    ),
                    getShardJson<PracticeClozeShard>(
                      `${shardBaseUrl}/practice-cloze.${level}.json`,
                      shardJsonCacheRef.current,
                    ).catch(() => null),
                  ]);
                  return {
                    lexemes: lexemeShard.lexemes ?? [],
                    cloze: clozeShard?.cloze ?? [],
                  };
                } catch {
                  return { lexemes: [], cloze: [] };
                }
              }),
            );

        if (cancelled) return;
        const merged = new Map<string, PracticeLexeme>();
        for (const entry of deck?.lexemes ?? []) {
          merged.set(entry.lemmaId, entry);
        }
        for (const entry of levelEntries.flatMap((batch) => batch.lexemes)) {
          merged.set(entry.lemmaId, entry);
        }
        const lexemes = addDailyExamples(merged, [
          ...(deck?.cloze ?? []),
          ...levelEntries.flatMap((batch) => batch.cloze),
        ]);
        // Both the preview and the live session use this one resolver. It skips
        // Atlas entirely when practice cores already cover the selected deck,
        // otherwise it probes only the relevant search-prefix shards.
        const deckKeyResolutions = deckLemmaKeys === null
          ? new Map<string, DeckKeyResolution>()
          : await resolveDeckKeyMetadata(
              deckLemmaKeys,
              Array.from(lexemes.values()),
              shardJsonCacheRef.current,
            );

        let displayablePicks: DailyWord[];
        if (deckLemmaKeys !== null) {
          // Case-insensitive lookup, matching `deckFilterAllowsLemma`'s own
          // lemmaId-or-lemma comparison — deck keys are free-form learner input.
          const lexemesByLower = new Map<string, PracticeLexeme>();
          for (const entry of lexemes.values()) {
            lexemesByLower.set(entry.lemmaId.toLowerCase(), entry);
            lexemesByLower.set(entry.lemma.toLowerCase(), entry);
          }
          const deckPool: DailyWord[] = deckLemmaKeys.map((key) => {
            const match = lexemes.get(key) ?? lexemesByLower.get(key.toLowerCase()) ?? null;
            const cleanKey = cleanDeckKey(key);
            const atlasMatch = deckKeyResolutions.get(key)?.atlas ?? null;
            // Practice lexemes are richer than the search index. If neither
            // source recognizes a deck key, preserve the unlinked orphan card.
            return {
              lemma: match?.lemma ?? atlasMatch?.lemma ?? cleanKey,
              slug: match?.lemmaId ?? atlasMatch?.slug ?? key,
              gloss: match?.gloss ?? atlasMatch?.gloss ?? cleanKey,
              hasAtlasEntry: Boolean(match ?? atlasMatch),
              cefr: match?.cefr ?? atlasMatch?.cefr ?? undefined,
              pos: match?.pos ?? undefined,
              example: match?.example ?? undefined,
              exampleEn: match?.exampleEn ?? undefined,
            };
          });
          displayablePicks = pickDaily(
            deckPool,
            dateSeed(now) + deckSeed(selectedDeckFilter) + reRollSeed(dailyReRollCount),
            DAILY_PRACTICE_DECK_SIZE,
          );
        } else {
          for (const word of picks) {
            if (lexemes.has(word.slug)) continue;
            // The daily pool is itself a verified learner-facing source. Preserve
            // its unified pick even when the independently generated practice
            // shard lacks that lemma, using the metadata available on the row.
            lexemes.set(word.slug, {
              lemmaId: word.slug,
              lemma: word.lemma,
              lemmaPlain: word.lemma,
              ipa: null,
              gloss: word.gloss ?? word.lemma,
              pos: null,
              cefr: word.cefr ?? null,
              heritage: null,
              severity: null,
              paradigm: { cases: {} },
            });
          }
          // A genuinely empty daily pool has no unified pick set. In that case,
          // deterministically use the selected level's curated practice cores
          // rather than render an empty daily card.
          const fallbackPool: DailyWord[] = Array.from(lexemes.values()).map((lexeme) => ({
            lemma: lexeme.lemma,
            slug: lexeme.lemmaId,
            gloss: lexeme.gloss,
            hasAtlasEntry: true,
            cefr: lexeme.cefr ?? undefined,
          }));
          displayablePicks = picks.length > 0
            ? picks
            : pickDaily(fallbackPool, dateSeed(now) + reRollSeed(dailyReRollCount), DAILY_PRACTICE_DECK_SIZE);
        }

        const baseline = dailySnapshotBaselineRef.current;
        const createdAt = baseline && baseline.date === dateKey ? baseline.createdAt : now.getTime();
        dailySnapshotBaselineRef.current = { date: dateKey, createdAt };

        const snapshot: DailyPracticeDeckSnapshot = {
          version: 2,
          date: dateKey,
          level: learnerLevel,
          deckVersion: deckLemmaKeys !== null ? selectedDeckFilter : 'daily-pool',
          createdAt,
          items: displayablePicks.map((word) => bindDailyReport({
            lemmaId: word.slug,
            origin: classifyDailyPracticeOrigin(word.slug, indexSource, state.cards, now),
            lemma: word.lemma,
            gloss: word.gloss,
            hasAtlasEntry: word.hasAtlasEntry ?? true,
            cefr: word.cefr ?? null,
            pos: word.pos ?? null,
            example: word.example ?? null,
            exampleEn: word.exampleEn ?? null,
            exampleProvenance: word.exampleProvenance ?? null,
            etymology: word.etymology ?? null,
          }, word)),
        };

        if (cancelled) return;
        setDailyLexemes(lexemes);
        setDailySnapshot(snapshot);
      } catch {
        if (!cancelled) setDailySnapshot(null);
      } finally {
        if (!cancelled) setDailySnapshotLoading(false);
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [
    deck?.index,
    deck?.lexemes,
    deck?.cloze,
    dueIndex,
    learnerLevel,
    sessionPhase,
    shardBaseUrl,
    selectedDeckFilter,
    customSets,
    dailyReRollCount,
    artifactDeck,
  ]);

  // Cached index shards can predate #8714; never count withdrawn modes on the home.
  const indexForStats = sessionScopeIndexForMode(deck?.index ?? dueIndex ?? [], 'mixed').filter(
    (item) => !focusedLemmaId || item.lemmaId === focusedLemmaId
  );

  // #6132 mode honesty: the lightweight index shard (`dueIndex`, or `deck.index` once
  // loaded) already carries each lemma's available modes, so the mode grid can show a
  // real per-mode count for the ACTIVE deck filter before the learner ever taps a card
  // — instead of mixed silently collapsing toward whichever modes happen to have
  // content and leaving an empty tap as the only way to discover a mode has nothing.
  // Multiple drills can share a lemma. Use verified exercise totals for the
  // dictionary, keeping filtered sets and independent decks scoped to their index.
  const dictionaryVersion = deck?.deckVersion ?? dueShards?.find(shard => shard.level === learnerLevel)?.deckVersion
    ?? (Array.isArray(initialDeck) ? undefined : initialDeck?.deckVersion);
  const dictionaryCounts = selectedDeckFilter === 'all' && !Array.isArray(initialDeck)
    ? dictionaryExerciseCounts(learnerLevel, dictionaryVersion)
    : undefined;
  const modeCounts = useMemo(() => {
    const filtered = filterIndexByDeckFilter(
      indexForModeCounts(indexForStats, learnerLevel),
      deckLemmaKeySet,
    );
    const counts: Partial<Record<VisiblePracticeModeFilter, number>> = {
      mixed: filtered.filter((item) => item.modes.some(isPracticeModeEnabled)).length,
    };
    for (const visibleMode of MODE_CARD_ORDER) {
      if (visibleMode === 'mixed') continue;
      counts[visibleMode] = isPracticeModeEnabled(visibleMode)
        ? filtered.filter((item) => item.modes.includes(visibleMode)).length : 0;
    }
    if (dictionaryCounts && !focusedLemmaId) {
      for (const kind of ['cloze', 'classify', 'heritage', 'paronym'] as const) {
        if (counts[kind]) counts[kind] = dictionaryCounts[kind];
      }
    }
    return counts;
  }, [deckLemmaKeySet, dictionaryCounts, focusedLemmaId, indexForStats, learnerLevel]);
  // P0-3: a mode is only disabled once the index has actually loaded and confirms
  // zero content — not during the transient pre-load tick where every count is 0.
  // A real custom deck's synthesized items (`ensureDeckCustomSetCoverage`) only exist
  // on the full `deck` built by `ensureDeck()` — the lightweight idle `dueIndex` never
  // carries them — so for a custom deck, wait for `deck` itself rather than trusting
  // a `dueIndex`-only count of 0 that would otherwise disable every mode forever.
  const isCustomDeckSelected = selectedDeckFilter !== 'all' && selectedDeckFilter !== 'virtual_teacher_lesson';
  const modeDataLoaded = isCustomDeckSelected ? deck !== null : deck !== null || dueIndex !== null;

  const sessionPoolConstraints = useMemo(
    () =>
      buildSessionPoolConstraintState({
        plannedReviews,
        reviewsCompleted,
        sessionNewIntroduced,
        dailyNewCount,
      }),
    [dailyNewCount, plannedReviews, reviewsCompleted, sessionNewIntroduced],
  );

  const poolFilter = useCallback(
    (candidate: PracticeSelection) => {
      if (!sessionPoolAllowsCandidate(candidate, sessionPoolConstraints)) return false;
      // #8713: 'antonym'/'homonym' index modes have no dedicated renderer and fall
      // through to the same word<->meaning surface as 'choice' (isMeaningChoiceSurface),
      // but unlike 'choice' their index list is never filtered to MC-eligible lemmas
      // upstream. Apply the same eligibility rule the Choice tile already applies so
      // Mixed never lands on a card `orderedChoiceOptions` can't build (the "No cards
      // available" dead end).
      if (isMeaningChoiceSurface(candidate) && !isMeaningMcEligible(candidate.lemma)) return false;
      // A weak-area focus session narrows the pool to items matching the tapped
      // weakness on top of the normal §6b session constraints (no parallel path).
      if (focusWeakness && !matchesWeakness(candidate, focusWeakness)) return false;
      if (!matchesCaseFilter(candidate, caseFilter)) return false;
      return true;
    },
    [caseFilter, focusWeakness, sessionPoolConstraints],
  );

  // Pass a deck-scoped index into the selector, rather than constructing every
  // candidate and rejecting it later in poolFilter. The wrapper is memoized by the
  // loaded deck and active key-set, so FSRS revision ticks still refresh due state
  // without rebuilding the full all-level candidate universe for curated/custom decks.
  const selectionDeck = useMemo(() => {
    if (!deck || !deckLemmaKeySet) return deck;
    const index = filterIndexByDeckFilter(deck.index, deckLemmaKeySet);
    return index.length === deck.index.length ? deck : { ...deck, index };
  }, [deck, deckLemmaKeySet]);

  // Case shortcuts from earlier reviews would open cloze-only sessions.
  const weakChips = useMemo(() => dictionaryCounts?.cloze === 0 ? [] : weakCaseChips(reviewLog),
    [dictionaryCounts, reviewLog]);

  const selection = useMemo(() => {
    if (!selectionDeck || sessionPhase !== 'active') return null;
    // #6734: refuse selection only when this mode's scoped index is empty (e.g. A1
    // synonym with antonym-only inventory). Keying off plannedTotal was too broad —
    // autoStart remounts and borrowed-due picks can have plannedTotal 0 while real
    // mode inventory still exists, which starved heritage / remount flows.
    const scopedIndex = withLoadedModeContent(
      sessionScopeIndexForMode(filterIndexByDeckFilter(selectionDeck.index, deckLemmaKeySet), mode),
      selectionDeck,
      mode,
    );
    if (scopedIndex.length === 0) return null;
    const fresh = selectNextPracticeItem(selectionDeck, {
      history,
      modeFilter: mode,
      now: new Date(),
      sessionSeed,
      poolFilter: sessionPhase === 'active' ? poolFilter : undefined,
    });
    // Stabilize in-flight selection across live merges from background level shards.
    // The selector cache (per deck identity) produces a new pool, but we keep the exact
    // prior selection object (for the same presentation) so the user is not yanked mid-item
    // and #4740/#4744 flows are unperturbed. Once Next advances the presentation, a fresh pick
    // uses the grown pool.
    const committed = committedSelectionRef.current;
    const committedStillValid =
      committed &&
      committed.presentationSeq === presentationSeq &&
      itemIdPresentInDeck(selectionDeck, committed.selection.itemId);
    // #8732: while an answer dwells (rated, waiting for «Далі →»/Enter), the rating
    // itself bumps `revision`/`reviewsCompleted`/`sessionNewIntroduced` synchronously —
    // before the learner ever clicks Next — which can flip `poolFilter` against the very
    // card just answered (e.g. a session boundary just crossed), or even empty the pool
    // outright (`fresh` turns null). Neither may ever change what's on screen before an
    // explicit Next; only an actual filter change on an UNanswered card may reshuffle it.
    if (pendingOutcome !== null && committedStillValid) {
      return committed.selection;
    }
    if (
      committedStillValid &&
      fresh &&
      fresh.itemId !== committed.selection.itemId &&
      (!poolFilter || poolFilter(committed.selection))
    ) {
      return committed.selection;
    }
    return fresh;
  }, [
    deckLemmaKeySet,
    history,
    mode,
    pendingOutcome,
    presentationSeq,
    poolFilter,
    revision,
    selectionDeck,
    sessionPhase,
    sessionSeed,
  ]);

  // Pin the board for the life of the selection to avoid mid-board changes.
  const pairsRef = useRef<{ itemId: string; pairs: ReturnType<typeof matchingPairs> } | null>(null);
  const pairs = useMemo(() => {
    if (!selection || selection.mode !== 'matching' || !deck) return [];
    if (pairsRef.current && pairsRef.current.itemId === selection.itemId) {
      return pairsRef.current.pairs;
    }
    const computed = matchingPairs(selection, deck, learnerLevel);
    pairsRef.current = { itemId: selection.itemId, pairs: computed };
    return computed;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [learnerLevel, selection?.itemId]);

  useEffect(() => {
    resetItemFeedback();
    if (selection) {
      // Record for stabilization across future deck swaps (bg merges).
      committedSelectionRef.current = { selection, presentationSeq };
      window.setTimeout(() => stageRef.current?.focus({ preventScroll: true }), 0);
    }
    // A same-item Next must re-commit even after retained history reaches its cap.
  }, [selection?.itemId, presentationSeq, resetItemFeedback]);

  // Rate the selected lemma if matched but never completed (due to session abort/unmount)
  useEffect(() => {
    const prevSelection = selection;
    return () => {
      if (matchedSelectedRatingRef.current && prevSelection) {
        try {
          rateCard(
            prevSelection.lemma.lemmaId,
            prevSelection.mode,
            matchedSelectedRatingRef.current,
            new Date(),
            reviewMetaFromSelection(prevSelection),
          );
        } catch (e) {
          // ignore or handle storage warning
        }
        matchedSelectedRatingRef.current = null;
      }
    };
  }, [selection]);

  const handleMatchingMatch = useCallback((pairIndex: number, rating: PracticeRating) => {
    const pair = pairs[pairIndex];
    if (!pair || !pair.lemmaId) return;

    if (pairIndex === 0) {
      if (sessionCompleted === 0) {
        matchedSelectedRatingRef.current = rating;
      } else {
        if (selection) {
          const outcome = recordReview(selection, rating);
          matchingTargetOutcomeRef.current = outcome;
        }
      }
    } else {
      try {
        rateCard(pair.lemmaId, 'matching', rating, new Date());
      } catch (e) {
        setStorageWarning(SRS_STORAGE_UNAVAILABLE_WARNING);
      }
    }
  }, [pairs, selection, sessionCompleted]);

  // While an answer dwells, Enter is a second way to advance (alongside the
  // «Далі →» button) — the disabled option buttons blur to <body>, so we listen at
  // the window level rather than on the stage. Bail when focus is already on an
  // interactive control (Atlas links, «← Додому», the «Далі →» button itself).
  useEffect(() => {
    if (!pendingOutcome) return undefined;
    const handleEnter = (event: KeyboardEvent) => {
      if (event.key !== 'Enter') return;
      const target = event.target as HTMLElement | null;
      if (target?.closest?.('button, a, input, textarea, select, [role="button"]')) return;
      event.preventDefault();
      advancePending();
    };
    window.addEventListener('keydown', handleEnter);
    return () => window.removeEventListener('keydown', handleEnter);
  }, [pendingOutcome, selection]);

  // Answer dwell: move focus to «Далі →» so keyboard/SR users keep their place
  // after the clicked (now-disabled) option blurs to <body>. Do not reset the
  // viewport here: on touch devices that can put the sticky course navigation
  // beneath the finishing pointer event, including its /a2/ link.
  useLayoutEffect(() => {
    if (!pendingOutcome) return;
    advanceButtonRef.current?.focus({ preventScroll: true });
  }, [pendingOutcome]);

  useEffect(() => {
    if (sessionPhase !== 'active') return;
    const previousTitle = document.title;
    document.title = `${MODE_META[visiblePracticeMode(mode)].title} — Практика слів дня`;
    return () => {
      document.title = previousTitle;
    };
  }, [mode, sessionPhase]);

  async function ensureDeck(
    includeCloze = shouldLoadCloze(mode),
    options: { level?: CefrLevel; force?: boolean; deckFilter?: string } = {},
  ): Promise<PracticeDeckData | null> {
    // `level`/`force`/`deckFilter` are passed explicitly on a level or deck change so we
    // don't read the stale `learnerLevel`/`deck`/`selectedDeckFilter` closures before
    // their state updates have flushed.
    const level = options.level ?? learnerLevel;
    const force = options.force ?? false;
    const deckFilter = options.deckFilter ?? selectedDeckFilter;
    const current = force ? null : deck;
    if (current && (!includeCloze || clozeLoaded)) {
      setError(null);
      return current;
    }
    const requestId = ++deckRequestId.current;
    setLoading(true);
    setError(null);
    try {
      let nextDeck = current;
      let nextClozeLoaded = clozeLoaded;
      const levels = levelsForPractice();
      const targetLevel = levels.includes(level) ? level : levels[0]!;
      const otherLevels = levels.filter((lv) => lv !== targetLevel);
      const needDrills = includeCloze && (force || !clozeLoaded);
      const deckLemmaKeys = resolveDeckLemmaKeys(deckFilter, customSets);
      let deckKeyResolutions: Map<string, DeckKeyResolution> | null = null;

      if (!nextDeck) {
        // PROGRESSIVE: Load the SELECTED level's core shards (index + lexemes) FIRST.
        // The session can start on this deck immediately; every other published level
        // is backgrounded because the learner level is a preference, not a cap.
        const indexUrl = `${shardBaseUrl}/practice-index.${targetLevel}.json`;
        const lexUrl = `${shardBaseUrl}/practice-lexemes.${targetLevel}.json`;
        const [indexShard, lexemeShard] = await Promise.all([
          getShardJson<PracticeIndexShard>(indexUrl, shardJsonCacheRef.current),
          getShardJson<PracticeLexemeShard>(lexUrl, shardJsonCacheRef.current),
        ]);
        nextDeck = combinePracticeShards(indexShard, lexemeShard);
        if (deckLemmaKeys !== null) {
          deckKeyResolutions = await resolveDeckKeyMetadata(
            deckLemmaKeys,
            nextDeck.lexemes ?? [],
            shardJsonCacheRef.current,
          );
          nextDeck = ensureDeckCustomSetCoverage(nextDeck, deckLemmaKeys, deckKeyResolutions);
        }
        // The first committed deck must already contain Atlas-enriched custom
        // entries; background growth may safely extend it after this.
        if (deckRequestId.current === requestId) setDeck(nextDeck);

        // Fire-and-forget background load of the remaining *cores*. Merge into live pool
        // as they arrive; selector cache per deck identity (#4656) receives the new deck
        // object and recomputes candidates for the grown pool on next select (stabilized
        // for in-flight item).
        if (otherLevels.length > 0) {
          void (async () => {
            const bgId = deckRequestId.current;
            const otherCores = (
              await Promise.all(
                otherLevels.map(async (lv) => {
                  try {
                    const iUrl = `${shardBaseUrl}/practice-index.${lv}.json`;
                    const lUrl = `${shardBaseUrl}/practice-lexemes.${lv}.json`;
                    const [i, l] = await Promise.all([
                      getShardJson<PracticeIndexShard>(iUrl, shardJsonCacheRef.current),
                      getShardJson<PracticeLexemeShard>(lUrl, shardJsonCacheRef.current),
                    ]);
                    return combinePracticeShards(i, l);
                  } catch {
                    // Failed background shard degrades gracefully; session continues.
                    return null;
                  }
                }),
              )
            ).filter((d): d is PracticeDeckData => d !== null);
            if (deckRequestId.current !== bgId || otherCores.length === 0) return;
            setDeck((prev) => {
              if (!prev) return mergeDecks(otherCores, level);
              return extendWithLowerDecks(prev, otherCores);
            });
          })();
        }
      }

      if (needDrills) {
        // Load drill shards for the *selected* level (may block this call if mode requires
        // them, e.g. initialMode=cloze or mixed). Other drill shards are background.
        // This also defers drill-kind shards for basic modes (flashcards etc) until a
        // drill mode surfaces (optional path kept clean).
        const drillFields = await fetchPracticeDrillFields(
          shardBaseUrl,
          targetLevel,
          shardJsonCacheRef.current,
        );
        nextDeck = appendDrillFields(nextDeck!, drillFields);

        // Merge teacher deck pre-generated cloze items if active
        if (deckFilter === 'virtual_teacher_lesson') {
          try {
            const teacherClozeShard = await getShardJson<{ cloze?: PracticeClozeItem[] }>(
              `${shardBaseUrl}/practice-cloze.teacher.json`,
              shardJsonCacheRef.current,
            );
            if (teacherClozeShard?.cloze && teacherClozeShard.cloze.length > 0) {
              nextDeck = {
                ...nextDeck!,
                cloze: [
                  ...(nextDeck!.cloze ?? []),
                  ...filterTeacherClozeItems(teacherClozeShard.cloze),
                ],
              };
            }
          } catch (err) {
            // Teacher cloze is optional when unpublished (404); real faults surface.
            if (!isMissingShard(err)) throw err;
          }
        }

        // Merge custom set document cloze items if active
        if (deckFilter !== 'all' && deckFilter !== 'virtual_teacher_lesson') {
          const activeSet = customSets.find((s) => s.id === deckFilter);
          if (activeSet) {
            if (activeSet.cloze_items && activeSet.cloze_items.length > 0) {
              nextDeck = {
                ...nextDeck,
                cloze: [...(nextDeck.cloze ?? []), ...activeSet.cloze_items],
              };
            }
          }
        }

        nextClozeLoaded = true;

        // Background drills for the remaining published levels (merge live when they land).
        if (otherLevels.length > 0) {
          void (async () => {
            const bgId = deckRequestId.current;
            try {
              const otherDrillBatches = await Promise.all(
                otherLevels.map((lv) =>
                  fetchPracticeDrillFields(shardBaseUrl, lv, shardJsonCacheRef.current),
                ),
              );
              if (deckRequestId.current !== bgId) return;
              setDeck((prev) => {
                if (!prev) return prev;
                return appendDrillFields(prev, concatDrillFields(otherDrillBatches));
              });
            } catch {
              // Selected-level drills already committed; skip broken background
              // enrichment rather than rewriting it as empty arrays (#6768).
            }
          })();
        }
      }

      // A custom/teacher deck may contain a valid Atlas word outside the
      // practice-core lexemes. Resolve it before committing the deck, so the
      // actual session (including a flashcard-only session) receives the same
      // real slug and card-safe gloss as the idle preview.
      if (deckLemmaKeys !== null) {
        deckKeyResolutions ??= await resolveDeckKeyMetadata(
          deckLemmaKeys,
          nextDeck!.lexemes ?? [],
          shardJsonCacheRef.current,
        );
        // Re-run the synchronous merge after a custom cloze document was added,
        // so its IDs attach to the already-resolved custom index item.
        nextDeck = ensureDeckCustomSetCoverage(nextDeck!, deckLemmaKeys, deckKeyResolutions);
      }

      // Ignore the result if a newer fetch (e.g. a later level switch) has superseded this one.
      if (deckRequestId.current !== requestId) return nextDeck!;
      setDeck(nextDeck!);
      setClozeLoaded(nextClozeLoaded);
      setError(null);
      return nextDeck!;
    } catch {
      if (deckRequestId.current === requestId) {
        setError(CHROME_STRINGS.uk['practice.loadError']);
      }
      return null;
    } finally {
      if (deckRequestId.current === requestId) setLoading(false);
    }
  }

  async function initializeFocusedPractice(target: string) {
    setLoading(true);
    setError(null);
    setFocusLookupMiss(false);

    try {
      const initialDeck = deck;
      const initialMatch = initialDeck
        ? resolvePracticeIndexItem(initialDeck.index, target)
        : null;
      let matchedIndexItem = initialMatch;
      if (!matchedIndexItem) {
        const indexShards = await Promise.all(
          levelsForPractice().map(async (level) => {
            try {
              return await getShardJson<PracticeIndexShard>(
                `${shardBaseUrl}/practice-index.${level}.json`,
                shardJsonCacheRef.current,
              );
            } catch (err) {
              // A 404 means the level is not published yet: skip it and keep
              // scanning the remaining shards — the focused lemma may live in
              // another published level. Any other fault is a real load failure
              // and must surface as the fetch-error fallback.
              if ((err as { status?: number } | null)?.status === 404) return null;
              throw err;
            }
          }),
        );
        matchedIndexItem = resolvePracticeIndexItem(
          indexShards.flatMap((shard) => shard?.items ?? []),
          target,
        );
      }

      if (!matchedIndexItem) {
        setFocusedLemmaId(null);
        setFocusLookupMiss(true);
        setSessionPhase('idle');
        return;
      }

      // The cumulative index is small. A null lexical CEFR is transported in
      // the first published shard; keep that transport fact separate from the
      // missing lexical metadata rather than assigning it A1.
      const matchedLevel = matchedIndexItem.cefr
        ? normalizeCefrLevel(matchedIndexItem.cefr, learnerLevel)
        : levelsForPractice()[0]!;
      let loadedDeck = initialMatch
        ? initialDeck
        : await ensureDeck(shouldLoadCloze('mixed'), { level: matchedLevel, force: true });
      if (!loadedDeck && !initialMatch) {
        // A failed shared shard promise is evicted by getShardJson. Retry the focused
        // deck once so a transient init failure cannot outlive the successful exercise.
        loadedDeck = await ensureDeck(shouldLoadCloze('mixed'), { level: matchedLevel, force: true });
      }
      if (!loadedDeck) return;

      const resolvedItem = resolvePracticeIndexItem(loadedDeck.index, target);
      if (!resolvedItem) {
        // An index/lexeme deploy mismatch is a real data-load fault, not a word that
        // simply is not in the learner's available practice pool.
        setError(CHROME_STRINGS.uk['practice.loadError']);
        setSessionPhase('idle');
        return;
      }

      setError(null);
      setFocusedLemmaId(resolvedItem.lemmaId);
      setMode('mixed');
      setSessionBudget(10);
      setSessionPhase('active');
    } catch {
      // Only request failures reach the load fallback. A completed lookup miss remains
      // a usable hub with a concise bilingual notice.
      setError(CHROME_STRINGS.uk['practice.loadError']);
      setSessionPhase('idle');
    } finally {
      setLoading(false);
    }
  }

  function resetSessionTracking(plan: SessionScopeStats, budget: SessionBudget) {
    const reviewSlots =
      budget === 'until-zero' ? plan.dueReviews : Math.min(plan.dueReviews, budget);
    setSessionPlan(plan);
    setPlannedReviews(reviewSlots);
    setPlannedTotal(plan.plannedTotal);
    setSessionCompleted(0);
    setReviewsCompleted(0);
    setSessionNewIntroduced(0);
    setExtensionUsed(0);
    setUnresolvedCardKeys(new Set());
    setDeferredLemmas([]);
    setSessionCorrect(0);
    setSessionLapsed(0);
    setAdvancedToReview([]);
    setSessionMisses([]);
  }

  function buildSessionSnapshot(
    overrides: Partial<PracticeSessionSnapshot> = {},
  ): PracticeSessionSnapshot {
    return {
      sessionSeed,
      history,
      budget: sessionBudget,
      completed: sessionCompleted,
      modeFilter: mode,
      level: learnerLevel,
      deckId: selectedDeckFilter,
      dateSeed: dateSeed(new Date()),
      startedAt: sessionStartedAtRef.current,
      extensionUsed,
      sessionNewIntroduced,
      plannedReviews,
      plannedNew: sessionPlan?.plannedNew ?? 0,
      plannedTotal,
      reviewsCompleted,
      unresolvedCardKeys: [...unresolvedCardKeys],
      ...overrides,
    };
  }

  function clearResumeSnapshot(nextMode: PracticeModeFilter) {
    writePracticeSessionSnapshot(nextMode, null);
    setResumeSnapshots((snapshots) => {
      const nextSnapshots = { ...snapshots };
      delete nextSnapshots[nextMode];
      return nextSnapshots;
    });
  }

  function clearResumeSnapshots() {
    clearPracticeSessionSnapshots();
    setResumeSnapshots({});
  }

  function persistSessionSnapshot(
    overrides: Partial<PracticeSessionSnapshot> = {},
    options: { force?: boolean } = {},
  ) {
    if (!options.force && sessionPhase !== 'active') return;
    const snapshot = buildSessionSnapshot(overrides);
    writePracticeSessionSnapshot(mode, snapshot);
    setResumeSnapshots((snapshots) => ({ ...snapshots, [mode]: snapshot }));
  }

  /**
   * #6720: ONE denominator for the whole round. The target is frozen at session
   * start (or restored from a resume snapshot). Lapsed-card re-serves still extend
   * the round internally (`resolveSessionCompletion`/`extensionUsed`), but they
   * must never move the badge denominator mid-round (live: 1/6 → 10/11 while the
   * summary said 8/10).
   */
  function effectiveSessionTarget(): number {
    return plannedTotal;
  }

  function openSummary(deferred: PracticeLexeme[] = deferredLemmas) {
    if (deferred.length) setDeferredLemmas(deferred);
    clearResumeSnapshot(mode);
    setSessionPhase('summary');
  }

  async function beginSession(
    nextMode: PracticeModeFilter = 'mixed',
    budget: SessionBudget = sessionBudget,
    resume?: PracticeSessionSnapshot,
    // §6b: the weak-area focus is passed EXPLICITLY here (never read from `focusWeakness`
    // setState timing before the call) so the empty-pool probe below and the session's
    // `poolFilter` see the same, deterministic value. A resumed session passes no focus,
    // so `focusWeakness` is always cleared on resume — the focus is session-transient by
    // design and is intentionally NOT persisted to `PracticeSessionSnapshot`.
    focus: WeakArea | null = null,
    // F1 (PR #5837 review): an accepted level/deck switch passes the ACCEPTED values here
    // explicitly, so the deck load and the persisted snapshot use them directly instead of
    // racing the `learnerLevel`/`selectedDeckFilter` state updates that triggered this call.
    overrides?: { level?: CefrLevel; deckFilter?: string },
  ) {
    // A pinned selection is only valid within the session that created it. Without this
    // reset, returning home with an empty history lets the selector reuse the previous
    // mode's card when the learner starts a different mode.
    committedSelectionRef.current = null;
    const effectiveDeckFilter = overrides?.deckFilter ?? selectedDeckFilter;
    if (getArtifactPracticeDeck(effectiveDeckFilter)) {
      // Its sessions run in TeacherDeckPractice (#8843); a CEFR session would fall
      // back to showing each table key as its own meaning.
      setSessionPhase('idle');
      return;
    }
    setMode(nextMode);
    setSessionBudget(budget);
    setError(null);
    setFocusLookupMiss(false);
    const effectiveLevel = overrides?.level ?? learnerLevel;
    let loadedDeck = await ensureDeck(
      shouldLoadCloze(nextMode),
      overrides ? { level: overrides.level, deckFilter: overrides.deckFilter, force: true } : undefined,
    );
    if (!loadedDeck) return;
    if (nextMode === 'cloze' && effectiveDeckFilter === 'all' &&
        dictionaryExerciseCounts(effectiveLevel, loadedDeck.deckVersion)?.cloze === 0) {
      nextMode = 'mixed';
      resume = undefined;
      focus = null;
      setMode(nextMode);
    }
    if (focusedLemmaId) {
      loadedDeck = {
        ...loadedDeck,
        index: loadedDeck.index.filter((item) => item.lemmaId === focusedLemmaId),
      };
      setDeck(loadedDeck);
    }
    // A focus session must never strand the learner in an itemless «active» phase. Probe
    // the loaded deck under the SAME combined filter the session would apply (weakness +
    // §6b pool constraints); if nothing matches, clear the focus, surface the idle notice,
    // and stay on the home rather than opening an empty session.
    if (
      focus &&
      !selectNextPracticeItem(loadedDeck, {
        modeFilter: nextMode,
        now: new Date(),
        sessionSeed: makePracticeSessionSeed(),
        poolFilter: (candidate) =>
          sessionPoolAllowsCandidate(candidate, sessionPoolConstraints) &&
          matchesWeakness(candidate, focus),
      })
    ) {
      setFocusWeakness(null);
      setFeedback({
        uk: 'Немає вправ для цього фокуса — колода оновиться після практики',
        en: 'No exercises for this focus — the deck will refresh after practice',
      });
      clearResumeSnapshot(nextMode);
      setSessionPhase('idle');
      return;
    }
    setFocusWeakness(focus);
    // A session is starting for real — drop any stale idle notice (e.g. the empty-focus
    // message) so the active status line reads «Сесія …» cleanly.
    setFeedback(null);
    const index = withLoadedModeContent(
      sessionScopeIndexForMode(
        filterIndexByDeckFilter(
          loadedDeck.index,
          resolveDeckLemmaKeySet(effectiveDeckFilter, customSets),
        ),
        nextMode,
      ),
      loadedDeck,
      nextMode,
    );
    const plan = computeSessionScope(index, budget, { dailyNewCount });
    // #6734: never open a 0/0 synonym (or any mode) session when the selected-level
    // scope is empty — even if background shards later bleed higher-level items in.
    if (index.length === 0) {
      setFeedback({
        uk: CHROME_STRINGS.uk['practice.modeNoExercises'],
        en: CHROME_STRINGS.en['practice.modeNoExercises'],
      });
      clearResumeSnapshot(nextMode);
      setSessionPhase('idle');
      return;
    }
    const nextSeed = resume?.sessionSeed ?? makePracticeSessionSeed();
    const seededHistory = resume ? resume.history : seedCrossSessionHistory(new Date());
    if (resume) {
      sessionStartedAtRef.current = resume.startedAt;
      setSessionSeed(nextSeed);
      setHistory(seededHistory);
      setSessionCompleted(resume.completed);
      setPlannedReviews(resume.plannedReviews ?? plan.dueReviews);
      setPlannedTotal(resume.plannedTotal ?? plan.plannedTotal);
      setReviewsCompleted(resume.reviewsCompleted ?? 0);
      setSessionNewIntroduced(resume.sessionNewIntroduced ?? 0);
      setExtensionUsed(resume.extensionUsed ?? 0);
      setUnresolvedCardKeys(new Set(resume.unresolvedCardKeys ?? []));
      setSessionPlan(plan);
    } else {
      sessionStartedAtRef.current = Date.now();
      committedSelectionRef.current = null;
      setSessionSeed(nextSeed);
      setHistory(seededHistory);
      resetSessionTracking(plan, budget);
    }
    setSessionPhase('active');
    const reviewSlots = budget === 'until-zero' ? plan.dueReviews : Math.min(plan.dueReviews, budget);
    const snapshot: PracticeSessionSnapshot = {
      sessionSeed: nextSeed,
      history: seededHistory,
      budget,
      completed: resume?.completed ?? 0,
      modeFilter: nextMode,
      level: effectiveLevel,
      deckId: effectiveDeckFilter,
      dateSeed: dateSeed(new Date()),
      startedAt: sessionStartedAtRef.current,
      extensionUsed: resume?.extensionUsed ?? 0,
      sessionNewIntroduced: resume?.sessionNewIntroduced ?? 0,
      plannedReviews: resume?.plannedReviews ?? reviewSlots,
      plannedNew: plan.plannedNew,
      plannedTotal: resume?.plannedTotal ?? plan.plannedTotal,
      reviewsCompleted: resume?.reviewsCompleted ?? 0,
      unresolvedCardKeys: resume?.unresolvedCardKeys ?? [],
    };
    writePracticeSessionSnapshot(nextMode, snapshot);
    setResumeSnapshots((snapshots) => ({ ...snapshots, [nextMode]: snapshot }));
  }

  async function startSession(
    budget: SessionBudget = 20,
    nextMode: PracticeModeFilter = 'mixed',
    focus: WeakArea | null = null,
    overrides?: { level?: CefrLevel; deckFilter?: string },
  ) {
    committedSelectionRef.current = null;
    clearResumeSnapshot(nextMode);
    await beginSession(nextMode, budget, undefined, focus, overrides);
  }

  function currentSessionIdentity(): PracticeSessionIdentity {
    return { level: learnerLevel, deckId: selectedDeckFilter, dateSeed: dateSeed(new Date()) };
  }

  async function resumeSession(nextMode: PracticeModeFilter) {
    const snapshot = resumeSnapshots[nextMode];
    if (
      !snapshot ||
      snapshot.modeFilter !== nextMode ||
      !isPracticeSessionResumable(snapshot, Date.now(), currentSessionIdentity())
    ) {
      return;
    }
    // A resumed session starts with NO focus: the weakness is session-transient (never
    // persisted to the snapshot), so `beginSession(..., focus=null)` clears `focusWeakness`.
    await beginSession(nextMode, snapshot.budget, snapshot, null);
  }

  /**
   * D5: «Почати наново» discards the resumable snapshot outright (no confirmation
   * modal — sessions are cheap) and seeds a brand-new session for it instead.
   */
  async function restartMixedSession() {
    committedSelectionRef.current = null;
    clearResumeSnapshots();
    setFocusWeakness(null);
    await startSession(sessionBudget, 'mixed');
  }

  async function startFocusMode(nextMode: PracticeModeFilter) {
    const req = calculateModeLevelRequirement(
      nextMode,
      learnerLevel,
      modeCounts[nextMode as VisiblePracticeModeFilter] ?? 0,
    );
    if (req.isGated && req.feedback) {
      setFeedback({
        uk: req.feedback.uk,
        en: req.feedback.en,
      });
      return;
    }
    setFocusWeakness(null);
    if (
      nextMode === 'mixed' &&
      resumeSnapshots.mixed &&
      isPracticeSessionResumable(resumeSnapshots.mixed, Date.now(), currentSessionIdentity())
    ) {
      await resumeSession('mixed');
    } else {
      await startSession(sessionBudget, nextMode, null);
    }
  }

  /**
   * §6b: tapping a weak-area chip starts a focus session filtered to that weakness.
   * The weakness is passed EXPLICITLY through `startSession` → `beginSession` (not via a
   * pre-start `setFocusWeakness`), so the empty-pool probe and the session `poolFilter`
   * share one deterministic value and an itemless focus never strands the learner.
   */
  async function startWeakAreaFocus(weakness: WeakArea) {
    await startSession(sessionBudget, focusModeForWeakness(weakness), weakness);
  }

  function clearFocus() {
    setFocusedLemmaId(null);
    setFocusLookupMiss(false);
    setFocusWeakness(null);
    setDeck(null);
    setDueShards(null);
    committedSelectionRef.current = null;
    clearResumeSnapshots();
    setSessionPhase('idle');
  }

  async function changeLevel(nextLevel: CefrLevel) {
    if (nextLevel === learnerLevel || !publishedLevels.has(nextLevel)) return;
    setLearnerLevel(nextLevel);
    setHeritageContext({ source: 'local', level: nextLevel });
    writeLearnerLevel(nextLevel);
    setClozeLoaded(false);
    setHistory([]);
    committedSelectionRef.current = null;
    clearResumeSnapshots();
    setFeedback(null);
    if (sessionPhase === 'active') {
      await ensureDeck(shouldLoadCloze(mode), { level: nextLevel, force: true });
    } else {
      setDeck(null);
      setSessionPhase('idle');
    }
  }

  // D7: a session in progress (active) or resumable (idle with a stored snapshot) is
  // "law" until the learner explicitly agrees to trade it in — so a deck/level tap
  // parks the choice in `pendingDeckSwitch` and asks, instead of silently recomputing
  // out from under a session the learner may still want to finish.
  function hasActiveOrResumableSession(): boolean {
    return sessionPhase === 'active' || Boolean(resumeSnapshots.mixed);
  }

  function requestDeckSwitch(nextDeckFilter: string) {
    if (nextDeckFilter === selectedDeckFilter) {
      setDeckPickerOpen(false);
      return;
    }
    if (hasActiveOrResumableSession()) {
      setPendingDeckSwitch({ kind: 'deck', value: nextDeckFilter });
      setIsSettingsOpen(false);
      return;
    }
    setSelectedDeckFilter(nextDeckFilter);
    setDeckPickerOpen(false);
  }

  function openSecondaryToolsPanel() {
    setDeckPickerOpen(false);
    setIsSettingsOpen(true);
    const panel = secondaryToolsRef.current;
    if (panel) {
      panel.open = true;
    }
  }

  function requestLevelSwitch(nextLevel: CefrLevel) {
    if (nextLevel === learnerLevel || !publishedLevels.has(nextLevel)) return;
    if (hasActiveOrResumableSession()) {
      setPendingDeckSwitch({ kind: 'level', value: nextLevel });
      setIsSettingsOpen(false);
      return;
    }
    void changeLevel(nextLevel);
  }

  function declineDeckSwitch() {
    setPendingDeckSwitch(null);
    const settingsToggle = document.querySelector<HTMLButtonElement>('[data-testid="practice-settings-toggle"]');
    settingsToggle?.focus();
  }

  async function acceptDeckSwitch() {
    if (!pendingDeckSwitch) return;
    const change = pendingDeckSwitch;
    setPendingDeckSwitch(null);
    setDeckPickerOpen(false);
    setSessionPhase('idle');
    clearResumeSnapshots();
    setClozeLoaded(false);
    setHistory([]);
    committedSelectionRef.current = null;
    // F1 (PR #5837 review): the accepted level/deck is threaded through `startSession` as
    // an explicit override rather than relied upon via `learnerLevel`/`selectedDeckFilter`
    // state — those setters below schedule a re-render but do NOT update the closures this
    // same synchronous call chain reads, so without the override the session that follows
    // would silently load the PRIOR level/deck while the UI claims the accepted one.
    const overrides: { level?: CefrLevel; deckFilter?: string } =
      change.kind === 'deck' ? { deckFilter: change.value } : { level: change.value };
    if (change.kind === 'deck') {
      setSelectedDeckFilter(change.value);
    } else {
      setLearnerLevel(change.value);
      setHeritageContext({ source: 'local', level: change.value });
      writeLearnerLevel(change.value);
    }
    await startSession(sessionBudget, 'mixed', null, overrides);
  }

  function refreshProgress() {
    const state = loadState();
    setMastered(masteredCount(MASTERED_THRESHOLD));
    setReviewLog([...state.reviews]);
    if (state.flags.storageFull) {
      setStorageWarning(SRS_STORAGE_FULL_WARNING);
    } else if (
      isPracticeStorageEphemeral() ||
      state.flags.storageWriteFailed ||
      state.flags.corrupt ||
      state.flags.migrationFailed
    ) {
      setStorageWarning(SRS_STORAGE_UNAVAILABLE_WARNING);
    } else if (storageWarning === SRS_STORAGE_FULL_WARNING) {
      setStorageWarning(null);
    }
    setRevision((value) => value + 1);
  }

  function recordReview(
    current: PracticeSelection,
    rating: PracticeRating,
  ): { nextUnresolved: Set<string>; nextDeferred: PracticeLexeme[] } {
    const wasNew = isPracticeNewCard(current.cardState);
    const nextUnresolved = new Set(unresolvedCardKeys);
    let nextDeferred = [...deferredLemmas];
    try {
      rateCard(reviewLemmaId(current), current.mode, rating, new Date(), reviewMetaFromSelection(current));
      setStreak(recordStreak());
      if (rating === 'good' || rating === 'easy') {
        setSessionCorrect((value) => value + 1);
      }
      if (rating === 'again') {
        setSessionLapsed((value) => value + 1);
        // #6722: surface on the results screen — dedupe by lemma, keep the latest miss.
        setSessionMisses((items) => [
          ...items.filter((entry) => entry.lemmaId !== current.lemma.lemmaId),
          { lemmaId: current.lemma.lemmaId, lemma: current.lemma.lemma, gloss: practiceDisplayGloss(current.lemma, true), report: selectionReport(current, current.mode === 'heritage' && current.heritage && mode === 'mixed' ? selectHeritagePracticePresentation(current.heritage, sessionSeed, deck?.heritage ?? [], heritageContext).kind : 'mc') },
        ]);
      }
      if (wasNew && rating !== 'again') {
        const daily = readNewCardsDailyState();
        const nextDaily = { date: daily.date, count: daily.count + 1 };
        writeNewCardsDailyState(nextDaily);
        setDailyNewCount(nextDaily.count);
        setSessionNewIntroduced((value) => value + 1);
      }
      if (!wasNew) {
        setReviewsCompleted((value) => value + 1);
      }
      if (wasNew && (rating === 'good' || rating === 'easy')) {
        setAdvancedToReview((items) =>
          items.includes(current.lemma.lemma) ? items : [...items, current.lemma.lemma],
        );
      }
      if (rating === 'again') {
        nextUnresolved.add(current.cardKey);
        if (!nextDeferred.some((entry) => entry.lemmaId === current.lemma.lemmaId)) {
          nextDeferred = [...nextDeferred, current.lemma];
        }
      } else if (rating === 'good' || rating === 'easy') {
        if (nextUnresolved.delete(current.cardKey)) {
          nextDeferred = nextDeferred.filter((entry) => entry.lemmaId !== current.lemma.lemmaId);
        }
      }
      setUnresolvedCardKeys(nextUnresolved);
      setDeferredLemmas(nextDeferred);
      setFeedback({
        uk: `${current.lemma.lemma}: ${RATING_LABELS[rating].uk}`,
        en: `${current.lemma.lemma}: ${RATING_LABELS[rating].en}`,
      });
    } catch {
      setStorageWarning(SRS_STORAGE_UNAVAILABLE_WARNING);
    }
    return { nextUnresolved, nextDeferred };
  }

  function commitAnsweredSelection(
    current: PracticeSelection,
    outcome: CompletionOutcome,
  ) {
    const nextCompleted = sessionCompleted + 1;
    setSessionCompleted(nextCompleted);
    refreshProgress();
    // Persist the answered card immediately, but leave in-memory history alone
    // until «Далі →» so its feedback remains visible during the dwell state.
    persistSessionSnapshot({
      completed: nextCompleted,
      history: [...history.slice(-49), historyFromSelection(current)],
    });
    pendingCompletionRef.current = nextCompleted;
    pendingOutcomeRef.current = outcome;
    setPendingOutcome(outcome);
  }

  function advanceSelection(
    current: PracticeSelection,
    outcome: CompletionOutcome,
    completed: number,
  ) {
    setHistory((items) => [...items.slice(-49), historyFromSelection(current)]);
    const decision = resolveSessionCompletion({
      completed,
      plannedTotal,
      extensionUsed,
      unresolvedCount: outcome.nextUnresolved.size,
    });
    if (decision === 'continue' || decision === 'extend') {
      setPresentationSeq((value) => value + 1);
    }
    if (decision === 'continue') return;
    if (decision === 'extend') {
      setExtensionUsed((value) => value + 1);
      return;
    }
    if (decision === 'summary-with-deferred') {
      openSummary(outcome.nextDeferred);
      return;
    }
    openSummary();
  }

  function handleFlashcardRating(rating: PracticeRating) {
    if (!selection || answerLocked || pendingOutcomeRef.current) return;
    const outcome = recordReview(selection, rating);
    setAnswerLocked(true);
    commitAnsweredSelection(selection, outcome);
  }

  function handleMatchingComplete() {
    if (!selection) return;
    let outcome: CompletionOutcome | null;
    if (sessionCompleted === 0) {
      const rating = matchedSelectedRatingRef.current || 'good';
      matchedSelectedRatingRef.current = null;
      outcome = recordReview(selection, rating);
    } else {
      outcome = matchingTargetOutcomeRef.current;
      matchingTargetOutcomeRef.current = null;
      if (!outcome) {
        outcome = recordReview(selection, 'good');
      }
    }
    setAnswerLocked(true);
    commitAnsweredSelection(selection, outcome);
  }

  /** Complete the parked selection once the learner chooses to advance. */
  function advancePending() {
    // Claim the outcome via the ref FIRST so a second synchronous invocation (a rapid
    // double-Enter, or Enter racing a «Далі» click) reads null and no-ops — the closed-over
    // `pendingOutcome` state is stale within the same tick and cannot guard against this.
    const outcome = pendingOutcomeRef.current;
    const completed = pendingCompletionRef.current;
    if (!outcome || !selection || completed === null) return;
    resetItemFeedback();
    advanceSelection(selection, outcome, completed);
  }

  function handleStressSelect(position: number) {
    if (!selection?.stress || answerLocked) return;
    setStressSelectedPosition(position);
    const correct = position === selection.stress.stressIndex;
    const rating = correct ? 'good' : 'again';
    const outcome = recordReview(selection, rating);
    setChoiceFeedback(stressFeedbackFor(selection.stress, correct));
    setFeedback({
      uk: `${selection.stress.unstressed}: ${correct ? 'Правильно' : 'Ще раз'}`,
      en: `${selection.stress.unstressed}: ${correct ? 'Correct' : 'Again'}`,
    });
    setAnswerLocked(true);
    commitAnsweredSelection(selection, outcome);
  }

  function handleChoice(option: ChoiceOption) {
    if (!selection || answerLocked) return;
    const rating = option.correct ? 'good' : 'again';
    const outcome = recordReview(selection, rating);
    const nextHeritageFeedback = selection.heritage
      ? heritageFeedbackFor(selection.heritage, option)
      : null;
    const nextParonymFeedback = selection.paronym
      ? paronymFeedbackFor(selection.paronym, option)
      : null;
    // #6722: bring 'choice' ('Вибір') and 'classify' ('Група') up to the paronym bar —
    // a teaching sentence, not just a red ✗ / green outline.
    // #6801: antonym/homonym reuse the meaning-choice surface in mixed sessions —
    // teach those misses too (see isMeaningChoiceSurface).
    // #6816: 'synonym' mode gets its own prompt↔answer teaching sentence — never routed
    // through isMeaningChoiceSurface (see synonymFeedbackFor for why).
    const nextChoiceFeedback =
      isMeaningChoiceSurface(selection)
        ? choiceFeedbackFor(selection, option, learnerLevel)
        : selection.imperative
          ? imperativeFeedbackFor(selection.imperative, option)
          : selection.classify
            ? classifyFeedbackFor(selection, option, learnerLevel)
            : selection.synonym
              ? synonymFeedbackFor(selection, option, learnerLevel)
              : selection.paradigm
                ? paradigmFeedbackFor(selection, option, learnerLevel)
                : null;
    setAnswerLocked(true);
    setChoiceSelectedLabel(option.label);
    if (selection.paradigm) setParadigmSelectedLabel(option.label);
    if (selection.paronym) setParonymSelectedLabel(option.label);
    if (selection.heritage) setHeritageSelectedLabel(option.label);
    setHeritageFeedback(nextHeritageFeedback);
    setParonymFeedback(nextParonymFeedback);
    setChoiceFeedback(nextChoiceFeedback);
    setFeedback({
      uk: option.correct ? `${selection.lemma.lemma}: Правильно` : `${selection.lemma.lemma}: Ще раз`,
      en: option.correct ? `${selection.lemma.lemma}: Correct` : `${selection.lemma.lemma}: Again`,
    });
    // Correct and wrong both dwell — never auto-advance; learner continues via «Далі →» / Enter.
    commitAnsweredSelection(selection, outcome);
  }

  function handleHeritageActivityComplete(correct: boolean) {
    if (!selection || answerLocked) return;
    const rating: PracticeRating = correct ? 'good' : 'again';
    const outcome = recordReview(selection, rating);
    setAnswerLocked(true);
    setFeedback({
      uk: `${selection.lemma.lemma}: ${correct ? 'Правильно' : 'Ще раз'}`,
      en: `${selection.lemma.lemma}: ${correct ? 'Correct' : 'Again'}`,
    });
    commitAnsweredSelection(selection, outcome);
  }

  function submitCloze(value: string, source: 'typed' | 'chip') {
    if (!selection?.cloze) return;
    const answer = value.trim();
    if (source === 'chip') {
      // Suggestions populate the input; only the explicit Check action commits.
      if (!answerLocked) setClozeInput(answer);
      return;
    }
    if (answerLocked || !answer) return;
    const cloze = selection.cloze;
    const correct = czNorm(answer) === czNorm(cloze.form);
    const caseDrill = isCaseClozeDrill(cloze, selection.lemma);
    const caseMiss = isWrongCaseAnswer(answer, selection.lemma, cloze);

    if (correct) {
      const outcome = clozeAttemptRecorded
        ? { nextUnresolved: new Set(unresolvedCardKeys), nextDeferred: [...deferredLemmas] }
        : recordReview(selection, 'good');
      const rule = cloze.caseRule;
      const isDoc = 'code' in rule && rule.code === 'document-context';
      let labelUk: string;
      let labelEn: string;
      if (isDoc) {
        labelUk = rule.labelUk || '';
        labelEn = rule.labelEn || '';
      } else if (caseDrill) {
        const caseLabel = 'caseLabel' in rule && rule.caseLabel ? rule.caseLabel : '';
        labelUk = caseLabel;
        labelEn = translateGrammarTerm(caseLabel);
      } else {
        // Identity inserts name the dictionary form only when the deck rule
        // does; a case-free `lexical_insertion` card gets no label (#8726).
        const triggerLabel = 'triggerLabel' in rule && rule.triggerLabel ? rule.triggerLabel : '';
        labelUk = triggerLabel;
        labelEn = triggerLabel ? 'dictionary form' : '';
      }

      setClozeFeedback({
        kind: 'correct',
        textUk: labelUk ? `✓ ${cloze.form} (${labelUk})` : `✓ ${cloze.form}`,
        textEn: labelEn ? `✓ ${cloze.form} (${labelEn})` : `✓ ${cloze.form}`,
      });
      setAnswerLocked(true);
      commitAnsweredSelection(selection, outcome);
      return;
    }

    if (caseMiss) {
      if (!clozeAttemptRecorded) {
        clozeCaseMissOutcomeRef.current = recordReview(selection, 'hard');
        setClozeAttemptRecorded(true);
      }
      const nextCaseMissCount = clozeCaseMissCount + 1;
      setClozeCaseMissCount(nextCaseMissCount);
      const exhausted = nextCaseMissCount >= 2;
      // Keep the typed value (select it, don't clear it) — a chip tap that put the
      // right lemma in the box must not be destroyed on the first case-miss.
      const rule = cloze.caseRule;
      const caseLabel = 'caseLabel' in rule && rule.caseLabel ? rule.caseLabel : '';
      const feedback = 'feedback' in rule && rule.feedback ? `: ${rule.feedback}` : '';
      const textUk = caseLabel
        ? `→ Правильне слово. Тепер постав його ${casePhraseAccusative(caseLabel)}${feedback}`
        : `→ Правильне слово. Тепер обери правильну форму${feedback}`;
      const textEn = caseLabel
        ? `→ Correct word. Now put it in the ${translateGrammarTerm(caseLabel)}${feedback}`
        : `→ Correct word. Now choose the correct form${feedback}`;
      setClozeFeedback({
        kind: 'case-miss',
        textUk,
        textEn,
      });
      if (exhausted) {
        setAnswerLocked(true);
        if (clozeCaseMissOutcomeRef.current) {
          commitAnsweredSelection(selection, clozeCaseMissOutcomeRef.current);
        }
      }
      return;
    }

    if (!clozeAttemptRecorded) {
      const outcome = recordReview(selection, 'again');
      setClozeAttemptRecorded(true);
      setClozeFeedback({
        kind: 'wrong-word',
        textUk: '✗ Не те слово',
        textEn: '✗ Not that word',
      });
      setAnswerLocked(true);
      commitAnsweredSelection(selection, outcome);
      return;
    }

    setClozeFeedback({
      kind: 'wrong-word',
      textUk: '✗ Не те слово',
      textEn: '✗ Not that word',
    });
    setAnswerLocked(true);
  }

  const homeScope = useMemo(
    () =>
      indexForStats.length
        ? computeSessionScope(
            filterIndexByDeckFilter(indexForStats, deckLemmaKeySet),
            sessionBudget,
            { dailyNewCount },
          )
        : null,
    [dailyNewCount, deckLemmaKeySet, indexForStats, sessionBudget],
  );
  const dailyRows = useMemo(
    () =>
      dailySnapshot
        ? deriveDailyPracticeRows(dailySnapshot, null, reviewLog, new Date())
        : { pendingDue: [], pendingNew: [], done: [] },
    [dailySnapshot, reviewLog],
  );
  // #6839: the k3-stats tile row used to read straight off `dailyRows`, i.e.
  // snapshot-membership — with ~1,371 A1 items and only 12 in the daily
  // snapshot, a normal `Mix` session essentially never lands on a snapshot
  // lemma, so the tiles structurally couldn't move for a typical session.
  // Drive them off the session's own live counters instead — `dailyRows`
  // still backs the "Words of the day" deck list below (#6786 deck labels
  // stay snapshot-scoped), just not these three numbers.
  const dashboardStats = useMemo(
    () => ({
      due: reviewsCompleted,
      new: dailyNewCount,
      done: reviewsCompleted + sessionNewIntroduced,
    }),
    [dailyNewCount, reviewsCompleted, sessionNewIntroduced],
  );
  const stageMode: PracticeModeFilter = selection?.mode ?? mode;
  const visibleStageMode = visiblePracticeMode(stageMode);
  const stageTitleUk =
    mode === 'mixed' && selection && visibleStageMode !== 'mixed'
      ? `Мікс · ${MODE_META[visibleStageMode].title}`
      : MODE_META[visibleStageMode].title;
  const stageTitleEn =
    mode === 'mixed' && selection && visibleStageMode !== 'mixed'
      ? `Mixed · ${MODE_META[visibleStageMode].en}`
      : MODE_META[visibleStageMode].en;
  // #6720: re-served lapsed cards push `sessionCompleted` past the frozen target —
  // clamp the numerator so the badge never overshoots its own denominator.
  // #8732: a deliberate round EXTENSION (`extensionUsed`, distinct from ordinary live
  // due-count jitter #6720 guards against) genuinely adds cards to the round, so fold it
  // into the pill's own denominator too — otherwise extension/requeue cards keep showing
  // the pre-extension total (e.g. stuck at "8/8") with no visible progress at all.
  const progressTarget = effectiveSessionTarget() + extensionUsed;
  const progressLabel = `${Math.min(sessionCompleted, progressTarget)}/${progressTarget}`;
  const dailySnapshotIds = useMemo(
    () => new Set(dailySnapshot?.items.map((item) => item.lemmaId) ?? []),
    [dailySnapshot],
  );
  const summaryStats: SessionSummaryStats = {
    correct: sessionCorrect,
    lapsed: sessionLapsed,
    roundSize: effectiveSessionTarget(),
    advancedToReview: advancedToReview.filter((lemma) =>
      dailySnapshotIds.size === 0
        ? true
        : Array.from(dailyLexemes.values()).some(
            (entry) => entry.lemma === lemma && dailySnapshotIds.has(entry.lemmaId),
          ),
    ),
    streak: streak.current,
    nextDueLabel: formatNextDueLabel(nextDuePreviewTime()),
    deferredLemmas: deferredLemmas.filter((entry) => dailySnapshotIds.has(entry.lemmaId)),
    // #6722: unlike advancedToReview/deferredLemmas, misses are not scoped to the
    // daily ring — the learner missed the word in THIS session regardless of deck.
    misses: sessionMisses,
  };

  function finishPractice() {
    setSessionPhase('idle');
    setFocusWeakness(null);
    setHistory([]);
    setDeck(null);
    setClozeLoaded(false);
  }

  // P0-2: every active-phase empty state gets the same three-part block instead of
  // a text-only dead end — what happened, the single best next action as a primary
  // button, and (where it makes sense) up to two real-content secondary modes.
  function renderPracticeEmptyState(
    messageKey: ChromeKey,
    testId: string,
    secondaryModes: VisiblePracticeModeFilter[] = [],
  ) {
    const primaryIsFlashcards = messageKey === 'practice.clozePreparing' && (modeCounts.flashcards ?? 0) > 0;
    return (
      <div className="practice-empty-state" data-testid={testId}>
        <p className="lexicon-practice-muted">
          <PracticeChromeLabel k={messageKey} />
        </p>
        <button
          type="button"
          className="btn btn-accent practice-empty-primary"
          data-testid={`${testId}-primary`}
          onClick={() => {
            if (primaryIsFlashcards) {
              void startFocusMode('flashcards');
            } else {
              finishPractice();
            }
          }}
        >
          <PracticeChromeLabel k={primaryIsFlashcards ? 'practice.startFlashcardsCta' : 'practice.backToModes'} />
        </button>
        {secondaryModes.length > 0 ? (
          <div className="practice-empty-secondary">
            {secondaryModes
              .filter((secondaryMode) => (modeCounts[secondaryMode] ?? 0) > 0)
              .map((secondaryMode) => {
                const meta = MODE_META[secondaryMode];
                const count = modeCounts[secondaryMode] ?? 0;
                return (
                  <button
                    key={secondaryMode}
                    type="button"
                    className="btn practice-empty-secondary-btn"
                    onClick={() => void startFocusMode(secondaryMode)}
                  >
                    <ChromeDual uk={`${meta.title} · ${count}`} en={`${meta.en} · ${count}`} />
                  </button>
                );
              })}
          </div>
        ) : null}
      </div>
    );
  }

  // #6544 deck switcher; also shown on an artifact deck's own overview (#8843).
  const activeDeckSwitcher = (
    <div className="k3-active-deck" data-testid="practice-active-deck">
      <span className="k3-session-label"><ChromeText k="practice.deckLabel" /></span>
      <button
        type="button"
        className={`k3-active-deck-chip${deckPickerOpen ? ' open' : ''}`}
        data-testid="practice-active-deck-chip"
        aria-expanded={deckPickerOpen}
        aria-controls="practice-active-deck-menu"
        onClick={() => setDeckPickerOpen((open) => !open)}
      >
        <span aria-hidden="true">{activeDeckChipIcon}</span>
        <span className="k3-active-deck-name">{activeDeckChipLabel}</span>
        <span className="sr-only"><ChromeText k="practice.deckChange" /></span>
      </button>
      {deckPickerOpen ? (
        <div
          id="practice-active-deck-menu"
          className="k3-active-deck-menu"
          data-testid="practice-active-deck-menu"
          role="listbox"
          aria-label={CHROME_STRINGS[chromeLocale]['practice.deckChange']}
        >
          <button
            type="button"
            role="option"
            aria-selected={selectedDeckFilter === 'all'}
            className={selectedDeckFilter === 'all' ? 'active' : undefined}
            data-testid="practice-deck-option-all"
            onClick={() => requestDeckSwitch('all')}
          >
            {selectedDeckFilter === 'all' ? '✓ ' : ''}🌐{' '}
            {chromeLocale === 'uk'
              ? `Всі слова (${learnerLevel})`
              : `All Words (${learnerLevel})`}
          </button>
          <button
            type="button"
            role="option"
            aria-selected={selectedDeckFilter === 'virtual_teacher_lesson'}
            className={
              selectedDeckFilter === 'virtual_teacher_lesson' ? 'active' : undefined
            }
            data-testid="practice-deck-option-virtual_teacher_lesson"
            onClick={() => requestDeckSwitch('virtual_teacher_lesson')}
          >
            {selectedDeckFilter === 'virtual_teacher_lesson' ? '✓ ' : ''}🎓{' '}
            <ChromeText k="practice.deckCurated" />
          </button>
          <button
            type="button"
            role="option"
            aria-selected={selectedDeckFilter === 'virtual_teacher_table'}
            className={
              selectedDeckFilter === 'virtual_teacher_table' ? 'active' : undefined
            }
            data-testid="practice-deck-option-virtual_teacher_table"
            onClick={() => requestDeckSwitch('virtual_teacher_table')}
          >
            {selectedDeckFilter === 'virtual_teacher_table' ? '✓ ' : ''}📋{' '}
            {chromeLocale === 'uk'
              ? getTeacherTableVirtualDeck().titleUk
              : getTeacherTableVirtualDeck().title}
          </button>
          {customSets.map((set) => (
            <button
              key={set.id}
              type="button"
              role="option"
              aria-selected={selectedDeckFilter === set.id}
              className={selectedDeckFilter === set.id ? 'active' : undefined}
              data-testid={`practice-deck-option-${set.id}`}
              onClick={() => requestDeckSwitch(set.id)}
            >
              {selectedDeckFilter === set.id ? '✓ ' : ''}⭐ {set.title} ({set.lemma_keys.length})
            </button>
          ))}
          <button
            type="button"
            className="k3-active-deck-manage"
            data-testid="practice-deck-open-secondary"
            onClick={openSecondaryToolsPanel}
          >
            <ChromeText k="practice.deckManageMore" />
          </button>
        </div>
      ) : null}
      {pendingDeckSwitch ? (
        <div className="k3-switch-offer" data-testid="practice-switch-session-offer" role="status">
          <span><ChromeText k="practice.switchSessionOffer" /></span>
          <div className="k3-switch-offer-actions">
            <button
              ref={switchAcceptBtnRef}
              type="button"
              className="btn btn-sm btn-accent"
              data-testid="practice-switch-session-accept"
              onClick={() => {
                void acceptDeckSwitch();
              }}
            >
              <ChromeText k="practice.switchSessionAccept" />
            </button>
            <button
              type="button"
              className="btn btn-sm"
              data-testid="practice-switch-session-decline"
              onClick={declineDeckSwitch}
            >
              <ChromeText k="practice.switchSessionDecline" />
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );

  return (
    <section className="lexicon-practice" aria-label={CHROME_STRINGS[chromeLocale]['practice.ariaLabel']}>
      <p className="lexicon-practice-status" aria-live="polite">
        {feedback ? (
          <PureLocalePracticeMessage uk={feedback.uk} en={feedback.en ?? feedback.uk} />
        ) : sessionPhase === 'active' ? (
          <>
            <PracticeChromeDual uk={`Сесія ${progressLabel}`} en={`Session ${progressLabel}`} />
          </>
        ) : sessionPhase !== 'idle' ? (
          <>
            <PracticeChromeLabel k="practice.sessionComplete" />
          </>
        ) : null}
      </p>

      {storageWarning && (() => {
        const warn = translateStorageWarning(storageWarning);
        return warn ? (
          <p className="lexicon-practice-warning" role="alert">
            <PureLocalePracticeMessage uk={warn.uk} en={warn.en ?? warn.uk} />
          </p>
        ) : null;
      })()}

      {focusLookupMiss && (
        <p className="lexicon-practice-warning" role="status" data-testid="practice-lemma-missing">
          <PureLocalePracticeMessage
            uk={CHROME_STRINGS.uk['practice.poolMiss']}
            en={CHROME_STRINGS.en['practice.poolMiss']}
          />
        </p>
      )}

      {sessionPhase === 'idle' && !activeZnoDeck && !activeZnoDeckLoading && !activeCulturePractice && !cultureLoading && !activeMechanicsPos && !activeMechanicsLoading && (
        <>
          {focusedLemmaId && (
            <div
              className="k3-decks-wrapper shadow-sm rounded-xl p-3 my-2 bg-base-200/50"
              data-testid="practice-dashboard-decks"
              style={{
                background: 'var(--lu-surface-raised)',
                border: '1px solid var(--lu-teal, #146e78)',
                padding: '0.75rem 1rem',
                borderRadius: '8px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                color: 'var(--lu-text)',
                marginBottom: '0.5rem'
              }}
            >
              <span>
                🎯 <strong>
                  <PracticeChromeLabel k="practice.focusPractice" />
                </strong> «{focusedLemmaId}»
              </span>
              <button
                type="button"
                data-testid="practice-clear-focus"
                onClick={clearFocus}
                style={{
                  padding: '4px 8px',
                  fontSize: '0.8rem',
                  border: '1px solid var(--lu-border)',
                  borderRadius: '4px',
                  background: 'var(--lu-surface)',
                  color: 'var(--lu-text-muted)',
                  cursor: 'pointer',
                }}
              >
                <PracticeChromeLabel k="practice.clearFocus" />
              </button>
            </div>
          )}

          <div className={`k3-practice-dashboard${artifactDeck ? ' teacher-deck-dashboard' : ''}`}>
            <div
              className="k3-hero"
              data-testid="practice-dashboard-hero"
              style={artifactSessionActive ? { display: 'none' } : undefined}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '0.75rem' }}>
                <div>
                  <h1><ChromeText k="practice.heroTitle" /></h1>
                  <p className="k3-hero-subtitle"><ChromeText k="practice.heroSubtitle" /></p>
                </div>
                <button
                  type="button"
                  className="btn btn-sm k3-settings-btn"
                  data-testid="practice-settings-toggle"
                  aria-label={chromeLocale === 'uk' ? 'Налаштування та синхронізація' : 'Settings and sync'}
                  onClick={() => setIsSettingsOpen((prev) => !prev)}
                  style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '0.4rem',
                    padding: '0.4rem 0.8rem',
                    borderRadius: '8px',
                    border: '1px solid var(--lu-border, rgba(255,255,255,0.15))',
                    background: 'var(--lu-bg-card, rgba(255,255,255,0.05))',
                    cursor: 'pointer',
                  }}
                >
                  <span aria-hidden="true">⚙️</span>
                  <span>{chromeLocale === 'uk' ? 'Налаштування' : 'Settings'}</span>
                </button>
              </div>
              <p className="k3-hero-epigraph" lang="uk">
                «Мова — це серце народу: гине мова — гине народ» — Іван Огієнко
              </p>

              <div
                className="k3-levels"
                role="group"
                aria-label={CHROME_STRINGS[chromeLocale]['practice.level']}
                // An artifact deck has no CEFR level scope.
                style={artifactDeck ? { display: 'none' } : undefined}
              >
                <span className="k3-levels-label"><ChromeText k="practice.level" /></span>
                {CEFR_LEVELS.map((level) => {
                  const published = publishedLevels.has(level);
                  return (
                    <button
                      type="button"
                      key={level}
                      className={learnerLevel === level ? 'active' : ''}
                      aria-pressed={learnerLevel === level}
                      disabled={!published}
                      title={published ? undefined : CHROME_STRINGS[chromeLocale]['practice.c2Soon']}
                      onClick={() => requestLevelSwitch(level)}
                    >
                      {level}
                      {!published ? (
                        <span className="k3-level-soon"><ChromeText k="practice.c2Soon" /></span>
                      ) : null}
                    </button>
                  );
                })}
              </div>
            </div>

            {artifactDeck ? (
              <TeacherDeckPractice
                key={artifactDeck.id}
                deckId={artifactDeck.id}
                titleUk={artifactDeck.titleUk}
                titleEn={artifactDeck.title}
                config={artifactDeck.practice}
                chromeLocale={chromeLocale}
                loadDeck={loadArtifactDeck}
                deckSwitcher={<div className="k3-session-overview">{activeDeckSwitcher}</div>}
                onSessionActiveChange={setArtifactSessionActive}
              />
            ) : (
            <>
            <div className="k3-stats" data-testid="practice-dashboard-stats" role="group" aria-label={CHROME_STRINGS[chromeLocale]['practice.stats']}>
              <div className="k3-stat">
                <span className="k3-stat-value">{dashboardStats.due}</span>
                <span className="k3-stat-label"><ChromeText k="practice.statusDue" /></span>
              </div>
              <div className="k3-stat">
                <span className="k3-stat-value">{dashboardStats.new}</span>
                <span className="k3-stat-label"><ChromeText k="practice.statusNew" /></span>
              </div>
              <div className="k3-stat">
                <span className="k3-stat-value">{dashboardStats.done}</span>
                <span className="k3-stat-label"><ChromeText k="practice.statusDone" /></span>
              </div>
              <div className="k3-stat">
                <span className="k3-stat-value">🔥 {streak.current}</span>
                <span className="k3-stat-label"><ChromeText k="practice.streak" /></span>
              </div>
            </div>

            <div className="k3-words" data-testid="practice-dashboard-words">
              {dailySnapshotLoading || !dailySnapshot ? (
                <div className="practice-daily-deck k3-words-loading" data-testid="practice-daily-deck-loading" aria-busy="true">
                  <div className="daily-deck-header">
                    <h2>
                      {activeDeckTitles ? (
                        <ChromeDual
                          uk={`Слова дня — ${activeDeckTitles.uk}`}
                          en={`Words of the day — ${activeDeckTitles.en}`}
                        />
                      ) : (
                        <ChromeText k="practice.wordsTitle" />
                      )}
                    </h2>
                    <span className="daily-deck-position daily-deck-reserve" aria-hidden="true">
                      <ChromeDual
                        uk={`1 з ${DAILY_PRACTICE_DECK_SIZE}`}
                        en={`1 / ${DAILY_PRACTICE_DECK_SIZE}`}
                      />
                    </span>
                    <button type="button" className="daily-deck-reroll daily-deck-reserve" tabIndex={-1} aria-hidden="true">
                      <span aria-hidden="true">🔀</span> <ChromeText k="practice.reRoll" />
                    </button>
                  </div>
                  <div className="daily-deck-preview-shell">
                    <div className="flashcard daily-preview-card">
                      <div className="flashcard-inner">
                        <div className="flashcard-front">
                          <span className="flashcard-word">—</span>
                        </div>
                      </div>
                    </div>
                  </div>
                  <div className="daily-deck-preview-actions daily-deck-reserve" aria-hidden="true">
                    <span className="daily-deck-atlas-link">
                      <ChromeText k="practice.openInAtlas" /> →
                    </span>
                    <div className="daily-deck-voice-slot">
                      <span aria-hidden="true">🎙</span>
                      <ChromeText k="practice.voiceSlot" />
                    </div>
                  </div>
                  <div className="practice-report daily-deck-reserve" aria-hidden="true">
                    <button type="button" className="btn" tabIndex={-1} style={{ minWidth: 44, minHeight: 44 }}>
                      {'\u00a0'}
                    </button>
                  </div>
                  <details className="daily-deck-details">
                    <summary>
                      <ChromeText k="practice.showWords" />
                      <span className="daily-deck-counters daily-deck-reserve" aria-hidden="true">
                        <span className="counter due">
                          <span aria-hidden="true">✦</span> 0 <ChromeText k="practice.statusDue" />
                        </span>
                        <span className="counter new">
                          <span aria-hidden="true">↻</span> {DAILY_PRACTICE_DECK_SIZE}{' '}
                          <ChromeText k="practice.statusNew" />
                        </span>
                        <span className="counter done">
                          <span aria-hidden="true">✓</span> 0 <ChromeText k="practice.statusDone" />
                        </span>
                      </span>
                    </summary>
                  </details>
                </div>
              ) : (
                <PracticeDailyDeck
                  snapshot={dailySnapshot}
                  rows={dailyRows}
                  lexemes={dailyLexemes}
                  atlasLemmaHref={atlasLemmaHref}
                  chromeLocale={chromeLocale}
                  learnerLevel={learnerLevel}
                  deckTitleUk={activeDeckTitles?.uk}
                  deckTitleEn={activeDeckTitles?.en}
                  onReRoll={reRollDailyPicks}
                />
              )}
            </div>

            <div className="k3-session" data-testid="practice-dashboard-session">
              <div className="k3-session-overview">
                {/*
                 * #6544: surface the active deck above the fold with a compact
                 * switcher. Full Drive sync + Manage/Import stay folded below
                 * the mode grid (HARD-1/HARD-2 fold gates from #6336).
                 */}
                {activeDeckSwitcher}
                <div
                  className="k3-session-size"
                  role="group"
                  aria-label={CHROME_STRINGS[chromeLocale]['practice.sessionTitle']}
                >
                  <span className="k3-session-label"><ChromeText k="practice.sessionSizeLabel" /></span>
                  <div className="k3-session-budgets">
                    {([10, 20, 'until-zero'] as const).map((budget) => (
                      <button
                        key={String(budget)}
                        type="button"
                        className={sessionBudget === budget ? 'active' : ''}
                        aria-pressed={sessionBudget === budget}
                        data-testid={`practice-session-budget-${budget === 'until-zero' ? 'until-zero' : budget}`}
                        onClick={() => setSessionBudget(budget)}
                      >
                        <ChromeText
                          k={
                            budget === 10
                              ? 'practice.sessionSize10'
                              : budget === 20
                                ? 'practice.sessionSize20'
                                : 'practice.sessionSizeUntilZero'
                          }
                        />
                      </button>
                    ))}
                  </div>
                </div>
                {homeScope ? (
                  <p className="k3-session-scope" data-testid="practice-session-scope">
                    <ChromeDual
                      uk={`${homeScope.dueReviews} до повторення + ${homeScope.plannedNew} нових ≈ ${homeScope.estimatedMinutes} хв`}
                      en={`${homeScope.dueReviews} due + ${homeScope.plannedNew} new ≈ ${homeScope.estimatedMinutes} min`}
                    />
                  </p>
                ) : null}
              </div>
              <button
                type="button"
                className="btn btn-accent k3-session-primary"
                data-testid="practice-start-session"
                disabled={loading}
                onClick={() => {
                  setFocusWeakness(null);
                  if (resumeSnapshots.mixed) {
                    void resumeSession('mixed');
                  } else {
                    void startSession(sessionBudget, 'mixed');
                  }
                }}
              >
                <ChromeText k={resumeSnapshots.mixed ? 'practice.sessionResume' : 'practice.sessionStart'} />
              </button>
              {resumeSnapshots.mixed ? (
                <button
                  type="button"
                  className="btn k3-session-reset"
                  data-testid="practice-reset-session"
                  data-reset-mode="mixed"
                  onClick={() => void restartMixedSession()}
                >
                  <ChromeText k="practice.sessionRestart" />
                </button>
              ) : null}
            </div>

            <div className="k3-secondary" data-testid="practice-dashboard-secondary">
            {weakChips.length > 0 ? (
              <div className="lexicon-weak-areas" data-testid="practice-weak-areas">
                <div
                  className="lexicon-weak-chips"
                  role="group"
                  aria-label={CHROME_STRINGS[chromeLocale]['practice.weakAreas']}
                >
                  {weakChips.map((weakness) => (
                    <button
                      type="button"
                      key={`${weakness.dimension}:${weakness.key}`}
                      className="lexicon-weak-chip"
                      data-testid={`practice-weak-chip-${weakness.key}`}
                      onClick={() => void startWeakAreaFocus(weakness)}
                    >
                      {weakness.label}
                    </button>
                  ))}
                </div>
              </div>
            ) : null}

            <div className="k3-modes">
              <h2><ChromeText k="practice.modesTitle" /></h2>
              <p id="mode-detail-line" aria-live="polite" className="k3-mode-detail">
                {chromeLocale === 'uk'
                  ? modeDetail.description
                  : modeDetail.descriptionEn}
              </p>

              {/* Progressive Disclosure 3-Track Navigation Tabs */}
              <PracticeTrackTabs
                activeTrack={activeTrack}
                onSelectTrack={setActiveTrack}
                chromeLocale={chromeLocale}
              />

              {/* Track 1: Словниковий запас (Vocabulary & Lexical Relations) */}
              <div
                style={{
                  display: activeTrack === 'all' || activeTrack === 'vocab' ? 'block' : 'none',
                }}
              >
                <VocabularyTrack
                  chromeLocale={chromeLocale}
                  weakChips={[]}
                  onStartWeakAreaFocus={(w) => void startWeakAreaFocus(w)}
                  renderModeCard={(mode, isRecommended) => {
                    if (mode === 'cloze' && dictionaryCounts?.cloze === 0) return null;
                    if (mode === 'paronym' && dictionaryCounts && dictionaryCounts.paronym < 20) return null;
                    const req = calculateModeLevelRequirement(
                      mode,
                      learnerLevel,
                      modeCounts[mode as VisiblePracticeModeFilter] ?? 0,
                    );
                    return (
                      <ModeCard
                        key={mode}
                        practiceMode={mode as VisiblePracticeModeFilter}
                        meta={MODE_META[mode as VisiblePracticeModeFilter]}
                        modeCount={modeCounts[mode as VisiblePracticeModeFilter] ?? 0}
                        modeDataLoaded={modeDataLoaded}
                        isRecommended={isRecommended}
                        levelRequirement={req}
                        chromeLocale={chromeLocale}
                        onHover={setHoveredMode}
                        onSelect={(m) => void startFocusMode(m)}
                      />
                    );
                  }}
                />
              </div>

              {/* Track 2: Граматика та частини мови (Grammar & Parts of Speech) */}
              <div
                style={{
                  display: activeTrack === 'all' || activeTrack === 'grammar' ? 'block' : 'none',
                }}
              >
                <GrammarTrack
                  chromeLocale={chromeLocale}
                  onSelectMechanicsMode={(pos) => void handleSelectMechanicsMode(pos)}
                  onHoverMechanicsPos={setHoveredMechanicsPos}
                  renderBaseModeCard={(mode) => {
                    const req = calculateModeLevelRequirement(
                      mode,
                      learnerLevel,
                      modeCounts[mode as VisiblePracticeModeFilter] ?? 0,
                    );
                    return (
                      <ModeCard
                        key={mode}
                        practiceMode={mode as VisiblePracticeModeFilter}
                        meta={MODE_META[mode as VisiblePracticeModeFilter]}
                        modeCount={modeCounts[mode as VisiblePracticeModeFilter] ?? 0}
                        modeDataLoaded={modeDataLoaded}
                        focusTag={GRAMMAR_FOCUS_TAGS[mode]}
                        levelRequirement={req}
                        chromeLocale={chromeLocale}
                        onHover={setHoveredMode}
                        onSelect={(m) => void startFocusMode(m)}
                      />
                    );
                  }}
                  caseSelectorNode={
                    <CaseSelectorBar
                      filter={caseFilter}
                      onPresetSelect={handleCasePresetSelect}
                      onToggleCase={handleToggleCase}
                      onToggleNumber={handleToggleNumber}
                      chromeLocale={chromeLocale}
                    />
                  }
                />
              </div>

              {/* Track 3: Тематичні курси та ЗНО / НМТ (Exams & Specialized Decks) */}
              <div
                style={{
                  display: activeTrack === 'all' || activeTrack === 'courses' ? 'block' : 'none',
                }}
              >
                <CoursesTrack
                  chromeLocale={chromeLocale}
                  onSelectZnoDeck={(deckId) => setActiveZnoDeckId(deckId)}
                  onSelectCulturePractice={() => setActiveCulturePractice(true)}
                  onHoverZnoDeck={setHoveredZnoDeckId}
                  onHoverCultureDeck={setHoveredCultureDeck}
                />
              </div>
            </div>
            </div>
            </>
            )}
          </div>

          {/*
           * Opus P0-1: account sync and deck management are power-user actions, not
           * the first thing a learner should be asked to decide. They used to render
           * above the whole dashboard, pushing the primary Start/Resume CTA down and
           * putting the HARD-1/HARD-2 above-the-fold gates at risk. Folded here,
           * below the mode grid, behind the same disclosure pattern the page already
           * uses for secondary material.
           */}
          <SettingsDrawer
            isOpen={isSettingsOpen}
            isSuspended={showCreateModal}
            onClose={() => setIsSettingsOpen(false)}
            chromeLocale={chromeLocale}
            isDriveConfigured={isGoogleSyncConfigured()}
            isDriveSyncing={isDriveSyncing}
            driveSyncMsg={driveSyncMsg}
            onGoogleDriveSync={() => void handleGoogleDriveSync()}
            selectedDeckFilter={selectedDeckFilter}
            learnerLevel={learnerLevel}
            customSets={customSets}
            onRequestDeckSwitch={(id) => requestDeckSwitch(id)}
            onOpenCustomDeckManager={() => setShowCreateModal(true)}
            secondaryToolsRef={secondaryToolsRef}
          />

          {showCreateModal ? (
            <LexiconCustomDeckManager
              chromeLocale={chromeLocale}
              activeDeckFilter={selectedDeckFilter}
              shardBaseUrl={shardBaseUrl}
              onSelectDeckFilter={(id) => {
                // F2 (PR #5837 review): route through the same guarded switch flow as the
                // deck-filter chips — the manager must offer a fresh session too, not
                // silently swap the deck under an active/resumable one.
                setCustomSets(readLocalCustomSets());
                requestDeckSwitch(id);
              }}
              onClose={() => {
                setShowCreateModal(false);
                setCustomSets(readLocalCustomSets());
              }}
            />
          ) : null}
        </>
      )}
      {loading && (
        <p className="lexicon-practice-muted">
          <PracticeChromeLabel k="practice.loading" />
        </p>
      )}
      {error && !selection && (
        <div className="lexicon-practice-fallback" data-testid="practice-fetch-error">
          <p className="lexicon-practice-warning">
            <PureLocalePracticeMessage
              uk={error}
              en={CHROME_STRINGS.en['practice.loadError']}
            />
          </p>
          <button type="button" className="btn btn-accent" onClick={() => window.location.reload()}>
            <ChromeText k="practice.retry" />
          </button>
        </div>
      )}

      {sessionPhase === 'summary' && (
        <PracticeSessionSummary
          stats={summaryStats}
          chromeLocale={chromeLocale}
          // #M-13 immersion: A2+ never gets English raised back up — the miss
          // review shows the UA lemma + an Atlas link always, the gloss only
          // where content glosses are already the level's norm (A1/EN chrome).
          showMissGloss={MEANING_MODES_ENABLED && showEnglishSubtitles}
          onAnotherSession={() => {
            // A fresh «another session» is never a focus session — startSession(focus=null)
            // clears any weakness so the next session is the full pool for `mode`.
            void startSession(sessionBudget, mode, null);
          }}
          onDone={finishPractice}
        />
      )}

      {activeZnoDeckLoading && (
        <p className="lexicon-practice-muted" role="status" data-testid="practice-zno-loading">
          <PracticeChromeLabel k="practice.loading" />
        </p>
      )}

      {activeZnoDeckError && (
        <div className="lexicon-practice-fallback" role="alert" data-testid="practice-zno-error">
          <p className="lexicon-practice-warning">
            <PracticeChromeLabel k="practice.loadError" />
          </p>
          <button type="button" className="btn btn-accent" onClick={retryActiveZnoDeck}>
            <PracticeChromeLabel k="practice.retry" />
          </button>
          <button type="button" className="stage-back" onClick={() => setActiveZnoDeckId(null)}>
            <PracticeChromeLabel k="practice.home" />
          </button>
        </div>
      )}

      {activeZnoDeck && (
        <div className="lexicon-practice-stage-shell" data-testid="practice-zno-session">
          <div className="lexicon-practice-stage-bar">
            <button type="button" className="stage-back" onClick={() => znoSessionControlsRef.current?.endSession()}>
              <PracticeChromeLabel k="practice.home" />
            </button>
            <h2>ЗНО / НМТ · {activeZnoDeck.title}</h2>
            <span className="queue-pill" data-testid="practice-zno-session-count">
              {activeZnoDeck.items.length}
            </span>
          </div>
          <div className="lexicon-practice-stage" tabIndex={-1}>
            <ZnoPractice deck={activeZnoDeck} sessionControlsRef={znoSessionControlsRef} onBackToDecks={() => setActiveZnoDeckId(null)} />
          </div>
        </div>
      )}

      {cultureLoading && (
        <p className="lexicon-practice-muted" role="status" data-testid="practice-culture-loading">
          <PracticeChromeLabel k="practice.loading" />
        </p>
      )}

      {cultureError && (
        <div className="lexicon-practice-fallback" role="alert" data-testid="practice-culture-error">
          <p className="lexicon-practice-warning">
            <PracticeChromeLabel k="practice.loadError" />
          </p>
          <button type="button" className="btn btn-accent" onClick={retryCulturePractice}>
            <PracticeChromeLabel k="practice.retry" />
          </button>
          <button type="button" className="stage-back" onClick={() => setActiveCulturePractice(false)}>
            <PracticeChromeLabel k="practice.home" />
          </button>
        </div>
      )}

      {activeCulturePractice && cultureDrills && (
        <div className="lexicon-practice-stage-shell" data-testid="practice-culture-session">
          <div className="lexicon-practice-stage-bar">
            <button type="button" className="stage-back" onClick={() => setActiveCulturePractice(false)}>
              <PracticeChromeLabel k="practice.home" />
            </button>
            <h2>
              {chromeLocale === 'uk'
                ? 'Культура мовлення · Редагування помилок'
                : 'Culture of Speech · Error Editing'}
            </h2>
            <span className="queue-pill" data-testid="practice-culture-session-count">
              {cultureDrills.length}
            </span>
          </div>
          <div className="lexicon-practice-stage" tabIndex={-1}>
            <ErrorCorrectionPractice
              items={cultureDrills}
              onBackToDecks={() => setActiveCulturePractice(false)}
              chromeLocale={chromeLocale}
              randomize={true}
            />
          </div>
        </div>
      )}

      {activeMechanicsLoading && (
        <p className="lexicon-practice-muted" role="status" data-testid="practice-mechanics-loading">
          <PracticeChromeLabel k="practice.loading" />
        </p>
      )}

      {activeMechanicsPos && activeMechanicsCards && (
        <MechanicsPractice
          meta={MECHANICS_DECK_META[activeMechanicsPos]}
          cards={activeMechanicsCards}
          chromeLocale={chromeLocale}
          onBackToTracks={() => {
            setActiveMechanicsPos(null);
            setActiveMechanicsCards(null);
          }}
        />
      )}

      {sessionPhase === 'active' && (
        <div className="lexicon-practice-stage-shell" ref={stageShellRef} data-testid="practice-stage-shell">
          <div className="lexicon-practice-stage-bar">
            <button type="button" className="stage-back" onClick={finishPractice}>
              <PracticeChromeLabel k="practice.home" />
            </button>
            <h2>
              <PracticeChromeDual uk={stageTitleUk} en={stageTitleEn} />
            </h2>
            <span
              className="queue-pill"
              aria-label={`${CHROME_STRINGS[chromeLocale]['practice.progress']} ${progressLabel}`}
              data-testid="practice-session-progress"
            >
              {progressLabel}
            </span>
            {/* Reserve the advance control's space so answer feedback cannot wrap
                the toolbar and shift the exercise beneath a finishing pointer. */}
            <button
              ref={advanceButtonRef}
              type="button"
              className="btn btn-accent queue-next-btn"
              data-testid={pendingOutcome ? 'practice-advance-button' : undefined}
              disabled={!pendingOutcome}
              aria-hidden={!pendingOutcome || undefined}
              style={{ visibility: pendingOutcome ? 'visible' : 'hidden' }}
              onClick={advancePending}
            >
              <PracticeChromeLabel k="practice.nextArrow" />
            </button>
          </div>

          {deck && deck.index.length === 0 &&
            renderPracticeEmptyState('practice.noCards', 'practice-no-cards')}

          {deck && deck.index.length > 0 && (
            <div className="lexicon-practice-stage" ref={stageRef} tabIndex={-1}>
              {(mode === 'paradigm' || selection?.mode === 'paradigm') && (
                <CaseSelectorBar
                  filter={caseFilter}
                  onPresetSelect={handleCasePresetSelect}
                  onToggleCase={handleToggleCase}
                  onToggleNumber={handleToggleNumber}
                  chromeLocale={chromeLocale}
                />
              )}
              {selection ? (
                <PracticeItem
                    key={`${selection.cardKey}:${presentationSeq}`}
                    selection={selection}
                    deck={deck}
                    pairs={pairs}
                    sessionSeed={sessionSeed}
                    presentationSeq={presentationSeq}
                    answerLocked={answerLocked}
                    clozeInput={clozeInput}
                    clozeFeedback={clozeFeedback}
                    heritageFeedback={heritageFeedback}
                    paronymFeedback={paronymFeedback}
                    choiceFeedback={choiceFeedback}
                    stressSelectedPosition={stressSelectedPosition}
                    paradigmSelectedLabel={paradigmSelectedLabel}
                    paronymSelectedLabel={paronymSelectedLabel}
                    heritageSelectedLabel={heritageSelectedLabel}
                    choiceSelectedLabel={choiceSelectedLabel}
                    onClozeInput={setClozeInput}
                    onFlashcardRating={handleFlashcardRating}
                    onChoice={handleChoice}
                    onStressSelect={handleStressSelect}
                    onMatchingComplete={handleMatchingComplete}
                    onMatchingMatch={handleMatchingMatch}
                    onClozeSubmit={submitCloze}
                    onHeritageActivityComplete={handleHeritageActivityComplete}
                    presentationVariants={mode === 'mixed'}
                    heritageContext={heritageContext}
                    onBackToModes={finishPractice}
                    showEnglishSubtitles={showEnglishSubtitles}
                    chromeLocale={chromeLocale}
                    learnerLevel={learnerLevel}
                  />
              ) : mode === 'cloze' && deck.cloze.length === 0 ? (
                renderPracticeEmptyState('practice.clozePreparing', 'practice-cloze-empty', ['matching', 'choice'])
              ) : mode === 'heritage' && (deck.heritage?.length ?? 0) === 0 ? (
                renderPracticeEmptyState('practice.heritagePreparing', 'practice-heritage-empty', ['flashcards', 'choice'])
              ) : mode === 'paronym' && (deck.paronym?.length ?? 0) === 0 ? (
                renderPracticeEmptyState('practice.paronymPreparing', 'practice-paronym-empty', ['flashcards', 'choice'])
              ) : (
                renderPracticeEmptyState('practice.allCaughtUp', 'practice-all-caught-up')
              )}
              {selection && !loading && <PracticeItemReports selection={selection} deck={deck} pairs={pairs} sessionSeed={sessionSeed} presentationVariants={mode === 'mixed'} heritageContext={heritageContext} learnerLevel={learnerLevel} chromeLocale={chromeLocale} />}
            </div>
          )}
        </div>
      )}
    </section>
  );
}

function PracticeItemReports({ selection, deck, pairs, sessionSeed, presentationVariants, heritageContext, learnerLevel, chromeLocale }: {
  selection: PracticeSelection; deck: PracticeDeckData; pairs: ReturnType<typeof matchingPairs>;
  sessionSeed: number; presentationVariants: boolean; heritageContext: HeritagePracticeContext;
  learnerLevel: CefrLevel; chromeLocale: 'en' | 'uk';
}) {
  const report = selectionReport(selection);
  if (!report.records.length) return null;
  if (selection.mode === 'matching') return <ul>{pairs.map((pair) => <li key={pair.lemmaId}>
    <span lang="uk">{pair.left}</span>
    <ReportProblemAction records={[pair.source]} type="matching-pair" context={pair.left} chromeLocale={chromeLocale} />
  </li>)}</ul>;
  if (selection.mode === 'heritage' && selection.heritage) {
    const presentation = presentationVariants
      ? selectHeritagePracticePresentation(selection.heritage, sessionSeed, deck.heritage ?? [], heritageContext)
      : { kind: 'mc' as const };
    if (presentation.kind === 'match-up') return <ul>{presentation.item.pairs.map((pair, i) => {
      const source = heritageMatchPairSource(pair);
      return <li key={i}><span lang="uk">{pair.left}</span><ReportProblemAction records={source ? [source] : []} type="heritage:match-up" context={pair.left} chromeLocale={chromeLocale} /></li>;
    })}</ul>;
    return <ReportProblemAction {...report} type={`heritage:${presentation.kind}`} chromeLocale={chromeLocale} />;
  }
  const hasDrill = report.records.length > 2;
  if (selection.mode !== 'flashcards' && !hasDrill) {
    if (selection.mode === 'synonym' || selection.mode === 'imperative' || !orderedChoiceOptions(selection, deck, selection.choicePolarity, sessionSeed, learnerLevel).length) return null;
    return <ReportProblemAction {...report} records={[...report.records, ...meaningDistractors(selection.lemma, deck, 3)]} type="meaning-choice" chromeLocale={chromeLocale} />;
  }
  return <ReportProblemAction {...report} chromeLocale={chromeLocale} />;
}

function formatNextDueLabel(nextDue: Date | null): { uk: string; en: string } | null {
  if (!nextDue) return null;
  const hours = nextDue.getHours().toString().padStart(2, '0');
  const minutes = nextDue.getMinutes().toString().padStart(2, '0');
  const remainingMs = nextDue.getTime() - Date.now();
  const remaining = Math.max(1, Math.ceil(remainingMs / (60 * 60 * 1000)));
  const hoursWord = uaPlural(remaining, { one: 'година', few: 'години', many: 'годин' });
  return {
    uk: `ще ${remaining} ${hoursWord} о ${hours}:${minutes}`,
    en: `in ${remaining}h at ${hours}:${minutes}`,
  };
}

/**
 * #6722: shared correct/wrong teaching sentence for choice ('Вибір'), classify
 * ('Група'), and stress ('Наголос') drills — same visual language as the paronym
 * feedback block (`.mc-feedback` mirrors `.paronym-feedback` in practice.astro).
 */
function DrillFeedbackPanel({
  feedback,
  testId,
  showEnglishSubtitles,
}: {
  feedback: DrillFeedback | null;
  testId: string;
  showEnglishSubtitles: boolean;
}) {
  if (!feedback) return null;
  return (
    <div
      className={`mc-feedback ${feedback.kind}`}
      role={feedback.kind === 'wrong' ? 'alert' : 'status'}
      aria-live="polite"
      data-testid={testId}
    >
      <p>
        <span lang="uk">{feedback.textUk}</span>
        {showEnglishSubtitles && feedback.textEn ? (
          <span className="btn-sub" lang="en">/ {feedback.textEn}</span>
        ) : null}
      </p>
    </div>
  );
}

// #6821: exported so a unit test can drive the mode==='synonym'-without-`.synonym`
// fail-closed branch directly — buildStaticCandidates never emits that combination
// in practice (see the #6816 point 2 comment below), so there's no deck fixture
// that reaches it through the full LexiconPractice tree.
export function PracticeItem({
  selection,
  deck,
  pairs,
  sessionSeed,
  presentationSeq,
  answerLocked,
  clozeInput,
  clozeFeedback,
  heritageFeedback,
  paronymFeedback,
  choiceFeedback,
  stressSelectedPosition,
  paradigmSelectedLabel,
  paronymSelectedLabel,
  heritageSelectedLabel,
  choiceSelectedLabel,
  onClozeInput,
  onFlashcardRating,
  onChoice,
  onStressSelect,
  onMatchingComplete,
  onMatchingMatch,
  onClozeSubmit,
  onHeritageActivityComplete,
  presentationVariants,
  heritageContext,
  onBackToModes,
  showEnglishSubtitles,
  chromeLocale,
  learnerLevel,
}: {
  selection: PracticeSelection;
  deck: PracticeDeckData;
  pairs: ReturnType<typeof matchingPairs>;
  sessionSeed: number;
  presentationSeq: number;
  answerLocked: boolean;
  clozeInput: string;
  clozeFeedback: ClozeFeedback | null;
  heritageFeedback: HeritageFeedback | null;
  paronymFeedback: DrillFeedback | null;
  choiceFeedback: DrillFeedback | null;
  stressSelectedPosition: number | null;
  paradigmSelectedLabel: string | null;
  paronymSelectedLabel: string | null;
  heritageSelectedLabel: string | null;
  choiceSelectedLabel: string | null;
  onClozeInput(value: string): void;
  onFlashcardRating(rating: PracticeRating): void;
  onChoice(option: ChoiceOption): void;
  onStressSelect(position: number): void;
  onMatchingComplete(): void;
  onMatchingMatch?: (pairIndex: number, rating: PracticeRating) => void;
  onClozeSubmit(value: string, source: 'typed' | 'chip'): void;
  onHeritageActivityComplete(correct: boolean): void;
  presentationVariants: boolean;
  heritageContext: HeritagePracticeContext;
  /** P0-2: option-build failures (empty matching/choice pools) get a real exit, not just prose. */
  onBackToModes(): void;
  showEnglishSubtitles: boolean;
  chromeLocale: 'en' | 'uk';
  learnerLevel: CefrLevel;
}) {
  const [matchingPromptIndex, setMatchingPromptIndex] = useState<number | null>(0);
  const matchedPairIndexesRef = useRef<Set<number>>(new Set());
  // MatchUp intentionally resets when its pair-array prop changes. Keep an
  // adapted heritage board referentially stable while the host locks and shows
  // feedback, otherwise its successful board would clear before the learner
  // could see the green state.
  const heritagePresentation = useMemo(
    () => (
      selection.mode === 'heritage' && selection.heritage && presentationVariants
        ? selectHeritagePracticePresentation(selection.heritage, sessionSeed, deck.heritage ?? [], heritageContext)
        : { kind: 'mc' as const }
    ),
    [deck.heritage, heritageContext, presentationVariants, selection.heritage, selection.mode, sessionSeed],
  );

  if (selection.mode === 'flashcards') {
    const intervalPreviews = previewRatingIntervals(
      selection.lemma.lemmaId,
      selection.mode,
      new Date(),
    );
    return (
      <PracticeFlashcard
        card={cardData(selection.lemma, learnerLevel, chromeLocale)}
        ratingLabels={RATING_LABELS}
        intervalPreviews={intervalPreviews}
        onRate={onFlashcardRating}
        chromeLocale={chromeLocale}
      />
    );
  }

  if (selection.mode === 'stress' && selection.stress) {
    const drillPrompt = drillChoicePrompt(selection, learnerLevel);
    return (
      <div className="lexicon-stress" data-testid="practice-stress-stage">
        {drillPrompt ? (
          <p className="lexicon-choice-prompt mc-q" data-testid="practice-form-prompt">
            <span lang="uk">
              {drillPrompt.promptUk}
              {drillPrompt.subtitleUk ? (
                <>
                  {' '}
                  <span className="mc-descriptor">— {drillPrompt.subtitleUk}</span>
                </>
              ) : null}
            </span>
            {showEnglishSubtitles ? (
              <span
                className="btn-sub"
                lang="en"
                style={{
                  display: 'inline',
                  fontSize: '0.85em',
                  fontWeight: 'normal',
                  color: 'var(--lu-text-muted)',
                }}
              >
                {' '}
                / {drillPrompt.promptEn}
                {drillPrompt.subtitleEn ? ` — ${drillPrompt.subtitleEn}` : ''}
              </span>
            ) : null}
          </p>
        ) : null}
        <PracticeStress
          item={selection.stress}
          selectedPosition={stressSelectedPosition}
          answerLocked={answerLocked}
          onSelect={onStressSelect}
        />
        <DrillFeedbackPanel
          feedback={choiceFeedback}
          testId="practice-stress-feedback"
          showEnglishSubtitles={showEnglishSubtitles}
        />
      </div>
    );
  }

  if (selection.mode === 'cloze' && selection.cloze) {
    const cloze = selection.cloze;
    const railVerdict: FormRailVerdict = !clozeFeedback
      ? 'idle'
      : clozeFeedback.kind === 'correct'
        ? 'correct'
        : 'wrong';
    return (
      <div className="lexicon-cloze-wrapper">
        <PracticeCloze
          selection={selection}
          input={clozeInput}
          feedback={clozeFeedback}
          answerLocked={answerLocked}
          onInput={onClozeInput}
          onSubmit={onClozeSubmit}
          showEnglishSubtitles={showEnglishSubtitles}
          learnerLevel={learnerLevel}
          chromeLocale={chromeLocale}
        />
        {answerLocked ? (
          <PracticeFormRail
            source={{
              label: displayPracticeForm(cloze.form, learnerLevel),
              value: displayPracticeForm(selection.lemma.lemma, learnerLevel),
            }}
            actual={{
              label: displayPracticeForm(clozeInput, learnerLevel),
              value: displayPracticeForm(clozeInput, learnerLevel),
            }}
            verdict={railVerdict}
            chromeLocale={chromeLocale}
          />
        ) : null}
      </div>
    );
  }

  if (selection.mode === 'heritage' && selection.heritage) {
    const presentation = heritagePresentation;
    if (presentation.kind === 'error-correction') {
      return (
        <div data-testid="practice-heritage-error-correction">
          <ErrorCorrectionItem
            {...presentation.item}
            isUkrainian={chromeLocale === 'uk'}
            disabled={answerLocked}
            onComplete={onHeritageActivityComplete}
          />
        </div>
      );
    }
    if (presentation.kind === 'unjumble') {
      return (
        <div data-testid="practice-heritage-unjumble">
          <UnjumbleQuestion
            {...presentation.item}
            isUkrainian={chromeLocale === 'uk'}
            disabled={answerLocked}
            onComplete={onHeritageActivityComplete}
          />
        </div>
      );
    }
    if (presentation.kind === 'fill-in') {
      return (
        <div data-testid="practice-heritage-fill-in">
          <FillInQuestion
            {...presentation.item}
            isUkrainian={chromeLocale === 'uk'}
            disabled={answerLocked}
            onComplete={onHeritageActivityComplete}
          />
        </div>
      );
    }
    if (presentation.kind === 'match-up') {
      return (
        <div data-testid="practice-heritage-match-up">
          <MatchUp
            {...presentation.item}
            instruction="З’єднайте кальку з питомим українським відповідником."
            isUkrainian={chromeLocale === 'uk'}
            disabled={answerLocked}
            onComplete={onHeritageActivityComplete}
          />
        </div>
      );
    }
    if (presentation.kind === 'mark-the-words') {
      return (
        <div data-testid="practice-heritage-mark-the-words">
          <MarkTheWordsActivity
            {...presentation.item}
            isUkrainian={chromeLocale === 'uk'}
            disabled={answerLocked}
            onComplete={onHeritageActivityComplete}
          />
        </div>
      );
    }
    return (
      <PracticeHeritage
        item={selection.heritage}
        feedback={heritageFeedback}
        answerLocked={answerLocked}
        selectedLabel={heritageSelectedLabel}
        chromeLocale={chromeLocale}
        onChoice={onChoice}
        showEnglishSubtitles={showEnglishSubtitles}
        learnerLevel={learnerLevel}
      />
    );
  }

  if (selection.mode === 'paronym' && selection.paronym) {
    return (
      <PracticeParonym
        item={selection.paronym}
        presentationKey={`${sessionSeed}:${presentationSeq}`}
        feedback={paronymFeedback}
        answerLocked={answerLocked}
        selectedLabel={paronymSelectedLabel}
        chromeLocale={chromeLocale}
        onChoice={onChoice}
        showEnglishSubtitles={showEnglishSubtitles}
        learnerLevel={learnerLevel}
      />
    );
  }

  if (selection.mode === 'imperative' && selection.imperative) {
    return (
      <PracticeImperative
        item={selection.imperative}
        feedback={choiceFeedback}
        answerLocked={answerLocked}
        selectedLabel={choiceSelectedLabel}
        chromeLocale={chromeLocale}
        onChoice={onChoice}
        showEnglishSubtitles={showEnglishSubtitles}
      />
    );
  }

  const drillOptions = drillChoiceOptions(selection, showEnglishSubtitles, learnerLevel);
  const drillPrompt = drillChoicePrompt(selection, learnerLevel);
  if (drillOptions && drillPrompt) {
    return (
      <div className="lexicon-choice" data-testid={`practice-${selection.mode}`}>
        <DigitChoiceShortcuts
          options={drillOptions}
          answerLocked={answerLocked}
          onChoice={onChoice}
        />
        <p className="lexicon-choice-prompt mc-q" data-testid="practice-form-prompt">
          <span lang="uk">
            {drillPrompt.promptUk}
            {drillPrompt.subtitleUk ? (
              <>
                {' '}
                <span className="mc-descriptor">— {drillPrompt.subtitleUk}</span>
              </>
            ) : null}
          </span>
          {showEnglishSubtitles ? (
            <span
              className="btn-sub"
              lang="en"
              style={{
                display: 'inline',
                fontSize: '0.85em',
                fontWeight: 'normal',
                color: 'var(--lu-text-muted)',
              }}
            >
              {' '}
              / {drillPrompt.promptEn}
              {drillPrompt.subtitleEn ? ` — ${drillPrompt.subtitleEn}` : ''}
            </span>
          ) : null}
        </p>
        <ul className="lexicon-option-list mc-options">
          {drillOptions.map((option, index) => (
            <li key={`${option.label}-${index}`}>
              <button
                {...mcOptionAttrs(option, answerLocked, choiceSelectedLabel === option.label)}
                type="button"
                disabled={answerLocked}
                onClick={() => onChoice(option)}
              >
                <span className="mc-key">{index + 1}</span>
                <span>{option.label}</span>
              </button>
            </li>
          ))}
        </ul>
        {/* #6801: teach whenever feedback was computed — not classify-only.
            Choice (and antonym/homonym surfaces that reuse this MC list) used to
            compute choiceFeedback then mount nothing here. */}
        {choiceFeedback ? (
          <DrillFeedbackPanel
            feedback={choiceFeedback}
            testId={
              selection.mode === 'classify'
                ? 'practice-classify-feedback'
                : selection.mode === 'synonym'
                  ? 'practice-synonym-feedback'
                  : selection.mode === 'paradigm'
                    ? 'practice-paradigm-feedback'
                    : 'practice-choice-feedback'
            }
            showEnglishSubtitles={showEnglishSubtitles}
          />
        ) : null}
        {selection.mode === 'paradigm' && answerLocked && paradigmSelectedLabel !== null ? (
          <PracticeFormRail
            source={{
              label: displayPracticeForm(selection.lemma.lemma, learnerLevel),
              value: displayPracticeForm(selection.lemma.lemma, learnerLevel),
            }}
            actual={{
              label: displayPracticeForm(paradigmSelectedLabel, learnerLevel),
              value: displayPracticeForm(paradigmSelectedLabel, learnerLevel),
            }}
            verdict={drillOptions.some((o) => o.correct && o.label === paradigmSelectedLabel) ? 'correct' : 'wrong'}
            chromeLocale={chromeLocale}
          />
        ) : null}
      </div>
    );
  }

  if (selection.mode === 'matching') {
    if (!pairs.length) {
      return (
        <div className="practice-empty-state" data-testid="practice-match-empty">
          <p className="lexicon-practice-muted">
            <PracticeChromeLabel k="practice.noMatchCards" />
          </p>
          <button
            type="button"
            className="btn btn-accent practice-empty-primary"
            onClick={onBackToModes}
          >
            <PracticeChromeLabel k="practice.backToModes" />
          </button>
        </div>
      );
    }
    const matchedCount = matchedPairIndexesRef.current.size;
    const totalPairs = pairs.length;
    return (
      <div data-testid="practice-matching">
        <PracticeMatchBoard
          key={selection.cardKey}
          pairs={pairs}
          instruction={(
            <ChromeDual
              uk={`Доберіть пари · ${matchedCount} з ${totalPairs}`}
              en={`Match pairs · ${matchedCount} of ${totalPairs}`}
            />
          )}
          isUkrainian={chromeLocale === 'uk'}
          showEnglishSubtitles={showEnglishSubtitles}
          onComplete={onMatchingComplete}
          onMatch={(pairIndex, rating) => {
            matchedPairIndexesRef.current.add(pairIndex);
            setMatchingPromptIndex((currentPromptIndex) => {
              return nextMatchingPromptIndex(
                currentPromptIndex,
                matchedPairIndexesRef.current,
                pairs.length,
              );
            });
            onMatchingMatch?.(pairIndex, rating);
          }}
        />
      </div>
    );
  }

  // #6816 point 2: buildStaticCandidates (srs.ts) only ever emits a mode==='synonym'
  // selection paired with a matched PracticeSynonymItem, so `.synonym` is never absent in
  // practice — but drillChoiceOptions/drillChoicePrompt above already treat a missing
  // `.synonym` as "no synonym drill" (both return null), which would otherwise let a
  // synonym-mode selection fall through to the word↔gloss meaning-choice surface below and
  // invent an unrelated pair. Fail closed instead: never let 'synonym' mode reach the
  // fallback meant for bare 'choice'/'antonym'/'homonym' selections. Same for #8159
  // 'imperative': a missing `.imperative` item must not degrade into a meaning drill.
  if (selection.mode === 'synonym' || selection.mode === 'imperative') {
    return (
      <div className="practice-empty-state" data-testid="practice-choice-empty">
        <p className="lexicon-practice-muted">
          <PracticeChromeLabel k="practice.noChoiceCards" />
        </p>
        <button
          type="button"
          className="btn btn-accent practice-empty-primary"
          onClick={onBackToModes}
        >
          <PracticeChromeLabel k="practice.backToModes" />
        </button>
      </div>
    );
  }
  const options = orderedChoiceOptions(selection, deck, selection.choicePolarity, sessionSeed, learnerLevel);
  if (!options.length) {
    return (
      <div className="practice-empty-state" data-testid="practice-choice-empty">
        <p className="lexicon-practice-muted">
          <PracticeChromeLabel k="practice.noChoiceCards" />
        </p>
        <button
          type="button"
          className="btn btn-accent practice-empty-primary"
          onClick={onBackToModes}
        >
          <PracticeChromeLabel k="practice.backToModes" />
        </button>
      </div>
    );
  }
  const prompt = choicePrompt(selection, learnerLevel);
  return (
    <div className="lexicon-choice" data-testid={`practice-${selection.mode}`}>
      <DigitChoiceShortcuts
        options={options}
        answerLocked={answerLocked}
        onChoice={onChoice}
      />
      <p className="lexicon-choice-prompt mc-q">
        <span lang="uk">{prompt.uk}</span>
        {showEnglishSubtitles ? (
          <span className="btn-sub" lang="en" style={{ display: 'block', fontSize: '0.85em', fontWeight: 'normal', color: 'var(--lu-text-muted)', marginTop: '0.25rem' }}>
            / {prompt.en}
          </span>
        ) : null}
      </p>
      <p className="mc-sub">
        <PracticeChromeLabel k="practice.chooseCorrect" />
      </p>
      <ul className="lexicon-option-list mc-options">
        {options.map((option, index) => (
          <li key={`${option.label}-${index}`}>
            <button
              {...mcOptionAttrs(option, answerLocked, choiceSelectedLabel === option.label)}
              type="button"
              disabled={answerLocked}
              onClick={() => onChoice(option)}
            >
              <span className="mc-key">{index + 1}</span>
              <span>{option.label}</span>
            </button>
          </li>
        ))}
      </ul>
      <DrillFeedbackPanel
        feedback={choiceFeedback}
        testId="practice-choice-feedback"
        showEnglishSubtitles={showEnglishSubtitles}
      />
    </div>
  );
}

/**
 * #8733: every published Paronym card had `answer === options[0]`, leaking the
 * answer by position. `seededShuffle` derives its seed from array content alone (SSR-safe
 * determinism), so salt each option with `presentationKey` first — otherwise
 * reshuffling the same card's unchanged content always reproduces the same order,
 * including when an SRS requeue re-serves the identical card later in the session.
 * Exported so a unit test can drive the shuffle directly (see PracticeItem for the
 * same convention).
 */
export function paronymOptions(item: PracticeParonymItem, presentationKey: string): ChoiceOption[] {
  const base = item.options.map((option) => ({
    label: option.label,
    correct: option.label === item.answer,
  }));
  return seededShuffle(base.map((option) => ({ ...option, presentationKey }))).map((option) => ({
    label: option.label,
    correct: option.correct,
  }));
}

function paronymFeedbackFor(item: PracticeParonymItem, option: ChoiceOption): DrillFeedback {
  if (option.correct) {
    return {
      kind: 'correct',
      textUk: `Правильно! ${item.distinction_gloss_uk}`,
      textEn: 'Correct!',
    };
  }
  return {
    kind: 'wrong',
    textUk: `Неправильно. ${item.distinction_gloss_uk}`,
    textEn: 'Incorrect.',
  };
}

function PracticeParonym({
  item,
  presentationKey,
  feedback,
  answerLocked,
  selectedLabel,
  chromeLocale,
  onChoice,
  showEnglishSubtitles,
  learnerLevel,
}: {
  item: PracticeParonymItem;
  presentationKey: string;
  feedback: DrillFeedback | null;
  answerLocked: boolean;
  selectedLabel: string | null;
  chromeLocale: 'en' | 'uk';
  onChoice(option: ChoiceOption): void;
  showEnglishSubtitles: boolean;
  learnerLevel: CefrLevel;
}) {
  const [before, after] = slotPromptParts(item.prompt).map((part) => displayPracticeForm(part, learnerLevel));
  // Stable while this card stays on screen (re-renders don't change `item`/`presentationKey`);
  // a fresh order is computed whenever a new presentation of this card begins.
  const options = useMemo(
    () => paronymOptions(item, presentationKey),
    [item, presentationKey],
  );
  const slotText = feedback?.kind === 'correct' ? displayPracticeForm(item.answer, learnerLevel) : '___';
  const sentenceEnglish = postAnswerSentenceEnglish(feedback, item.promptEn);
  return (
    <div className="lexicon-paronym" data-testid="practice-paronym">
      <p className="paronym-task">
        <PracticeChromeLabel k="practice.chooseParonym" />
      </p>
      <p className="paronym-sentence">
        <span>{before}</span>
        <span className={feedback?.kind === 'correct' ? 'paronym-slot filled' : 'paronym-slot'}>
          {slotText}
        </span>
        <span>{after}</span>
      </p>
      {sentenceEnglish ? (
        <p className="cz-translate" data-testid="practice-paronym-sentence-en" lang="en">
          {sentenceEnglish}
        </p>
      ) : null}
      <ul className="lexicon-option-list mc-options">
        {options.map((option, index) => (
          <li key={`${option.label}-${index}`}>
            <button
              {...mcOptionAttrs(option, answerLocked, selectedLabel === option.label)}
              type="button"
              disabled={answerLocked}
              onClick={() => onChoice(option)}
            >
              <span>{displayPracticeForm(option.label, learnerLevel)}</span>
            </button>
          </li>
        ))}
      </ul>
      {feedback ? (
        <div
          className={`paronym-feedback ${feedback.kind}`}
          role={feedback.kind === 'wrong' ? 'alert' : 'status'}
          aria-live="polite"
          data-testid="practice-paronym-feedback"
        >
          <p>
            <span lang="uk">{feedback.textUk}</span>
            {showEnglishSubtitles && feedback.textEn ? (
              <span className="btn-sub" lang="en">/ {feedback.textEn}</span>
            ) : null}
          </p>
          <PracticeFormRail
            source={{
              label: `${displayPracticeForm(item.lemma, learnerLevel)} / ${displayPracticeForm(item.confusable, learnerLevel)}`,
              value: displayPracticeForm(item.lemma, learnerLevel),
            }}
            actual={{
              label: displayPracticeForm(selectedLabel ?? '', learnerLevel),
              value: displayPracticeForm(selectedLabel ?? '', learnerLevel),
            }}
            verdict={feedback.kind}
            chromeLocale={chromeLocale}
          />
          <div style={{ marginTop: '0.4rem' }}>
            <a
              href={atlasLemmaHref(item.lemmaId)}
              target="_blank"
              rel="noopener noreferrer"
              aria-label={CHROME_STRINGS[chromeLocale]['practice.openInAtlasTab']}
              style={{ fontSize: '0.85rem', textDecoration: 'underline', color: 'inherit', fontWeight: 'bold' }}
            >
              <PracticeChromeLabel k="practice.openInAtlasArrow" />
            </a>
          </div>
        </div>
      ) : null}
    </div>
  );
}

function PracticeHeritage({
  item,
  feedback,
  answerLocked,
  selectedLabel,
  chromeLocale,
  onChoice,
  showEnglishSubtitles,
  learnerLevel,
}: {
  item: PracticeHeritageItem;
  feedback: HeritageFeedback | null;
  answerLocked: boolean;
  selectedLabel: string | null;
  chromeLocale: 'en' | 'uk';
  onChoice(option: ChoiceOption): void;
  showEnglishSubtitles: boolean;
  learnerLevel: CefrLevel;
}) {
  const [before, after] = slotPromptParts(item.prompt).map((part) => displayPracticeForm(part, learnerLevel));
  const options = heritageOptions(item);
  const slotText = feedback?.kind === 'correct'
    ? displayPracticeForm(selectedLabel ?? item.answer, learnerLevel)
    : '___';
  const sentenceEnglish = postAnswerSentenceEnglish(feedback, item.promptEn);
  const severityLabel = heritageSeverityLabel(item.severity);
  return (
    <div className="lexicon-heritage" data-testid="practice-heritage">
      <p className="heritage-task">
        <PracticeChromeLabel k="practice.chooseNative" />
      </p>
      <p className="heritage-severity" data-testid="practice-heritage-severity">
        <span lang="uk">{severityLabel.uk}</span>
        {showEnglishSubtitles ? <span className="btn-sub" lang="en">/ {severityLabel.en}</span> : null}
      </p>
      <p className="heritage-sentence">
        <span>{before}</span>
        <span className={feedback?.kind === 'correct' ? 'heritage-slot filled' : 'heritage-slot'}>
          {slotText}
        </span>
        <span>{after}</span>
      </p>
      {sentenceEnglish ? (
        <p className="cz-translate" data-testid="practice-heritage-sentence-en" lang="en">
          {sentenceEnglish}
        </p>
      ) : null}
      <ul className="lexicon-option-list mc-options">
        {options.map((option, index) => (
          <li key={`${option.label}-${index}`}>
            <button
              {...mcOptionAttrs(option, answerLocked, selectedLabel === option.label)}
              type="button"
              disabled={answerLocked}
              onClick={() => onChoice(option)}
            >
              <span>{displayPracticeForm(option.label, learnerLevel)}</span>
            </button>
          </li>
        ))}
      </ul>
      {feedback ? (
        <div
          className={`heritage-feedback ${feedback.kind}`}
          role={feedback.kind === 'wrong' ? 'alert' : 'status'}
          aria-live="polite"
          data-testid="practice-heritage-feedback"
        >
          <p>
            <span lang="uk">{feedback.textUk}</span>
            {showEnglishSubtitles && feedback.textEn ? (
              <span className="btn-sub" lang="en">/ {feedback.textEn}</span>
            ) : null}
          </p>
          {feedback.kind === 'calque' && feedback.citations?.length ? (
            <p className="heritage-citation">
              <PracticeChromeDual
                uk={`Джерело: ${feedback.citations.join('; ')}`}
                en={`Source: ${feedback.citations.join('; ')}`}

              />
            </p>
          ) : null}
          <PracticeFormRail
            source={{
              label: displayPracticeForm(item.nativeLemma ?? item.lemma ?? '', learnerLevel),
              value: displayPracticeForm(item.nativeLemma ?? item.lemma ?? '', learnerLevel),
            }}
            actual={{
              label: displayPracticeForm(item.answer, learnerLevel),
              value: displayPracticeForm(item.answer, learnerLevel),
            }}
            verdict={feedback.kind}
            chromeLocale={chromeLocale}
          />
          <div style={{ marginTop: '0.4rem' }}>
            <a
              href={atlasLemmaHref(item.lemmaId)}
              target="_blank"
              rel="noopener noreferrer"
              aria-label={CHROME_STRINGS[chromeLocale]['practice.openInAtlasTab']}
              style={{ fontSize: '0.85rem', textDecoration: 'underline', color: 'inherit', fontWeight: 'bold' }}
            >
              <PracticeChromeLabel k="practice.openInAtlasArrow" />
            </a>
          </div>
        </div>
      ) : null}
    </div>
  );
}

/**
 * #8159: 'imperative' ('Наказовий спосіб') stage. Stress marks are rendered RAW
 * (never routed through displayPracticeForm): the WRONG_MOOD distractor differs
 * from the target only by stress («ро́бимо» indicative vs «робі́мо» imperative),
 * so stripping marks above A1 would collapse two options into visual duplicates.
 */
function PracticeImperative({
  item,
  feedback,
  answerLocked,
  selectedLabel,
  chromeLocale,
  onChoice,
  showEnglishSubtitles,
}: {
  item: PracticeImperativeItem;
  feedback: DrillFeedback | null;
  answerLocked: boolean;
  selectedLabel: string | null;
  chromeLocale: 'en' | 'uk';
  onChoice(option: ChoiceOption): void;
  showEnglishSubtitles: boolean;
}) {
  const options = imperativeOptions(item);
  const slot = IMPERATIVE_SLOT_META[item.slot];
  const aspect = imperativeAspectLabel(item.aspect);
  const cue = item.cueSentence?.trim() || null;
  const cueEnglish = cue ? usablePracticeSentenceEnglish(item.cueSentenceEn) : null;
  return (
    <div className="lexicon-imperative" data-testid="practice-imperative">
      <DigitChoiceShortcuts
        options={options}
        answerLocked={answerLocked}
        onChoice={onChoice}
      />
      <p className="imperative-task">
        <PracticeChromeDual
          uk="Оберіть правильну форму наказового способу."
          en="Choose the correct imperative form."
        />
      </p>
      <div className="imperative-banner" data-testid="practice-imperative-banner">
        <span className="imperative-slot-pronoun" lang="uk" aria-hidden="true">
          {slot.pronoun}
        </span>
        <span className="imperative-slot-label">
          <span lang="uk">{item.slotLabelUa || slot.uk}</span>
          {showEnglishSubtitles ? (
            <span className="btn-sub" lang="en"> / {item.slotLabelEn || slot.en}</span>
          ) : null}
        </span>
      </div>
      <p className="imperative-lemma-row">
        <span className="imperative-lemma" lang="uk">{item.lemma}</span>
        <span
          className={`imperative-aspect ${item.aspect}`}
          data-testid="practice-imperative-aspect"
        >
          <span lang="uk">{aspect.uk}</span>
          {showEnglishSubtitles ? (
            <span className="btn-sub" lang="en"> / {aspect.en}</span>
          ) : null}
        </span>
      </p>
      {cue ? (
        <p className="imperative-cue" lang="uk" data-testid="practice-imperative-cue">
          {cue}
        </p>
      ) : null}
      {cueEnglish && showEnglishSubtitles ? (
        <p className="cz-translate" data-testid="practice-imperative-cue-en" lang="en">
          {cueEnglish}
        </p>
      ) : null}
      <ul className="lexicon-option-list mc-options">
        {options.map((option, index) => (
          <li key={`${option.label}-${index}`}>
            <button
              {...mcOptionAttrs(option, answerLocked, selectedLabel === option.label)}
              type="button"
              disabled={answerLocked}
              onClick={() => onChoice(option)}
            >
              <span className="mc-key">{index + 1}</span>
              <span lang="uk">{option.label}</span>
            </button>
          </li>
        ))}
      </ul>
      <DrillFeedbackPanel
        feedback={feedback}
        testId="practice-imperative-feedback"
        showEnglishSubtitles={showEnglishSubtitles}
      />
      {feedback ? (
        <div style={{ marginTop: '0.4rem' }}>
          <a
            href={atlasLemmaHref(item.lemmaId)}
            target="_blank"
            rel="noopener noreferrer"
            aria-label={CHROME_STRINGS[chromeLocale]['practice.openInAtlasTab']}
            style={{ fontSize: '0.85rem', textDecoration: 'underline', color: 'inherit', fontWeight: 'bold' }}
          >
            <PracticeChromeLabel k="practice.openInAtlasArrow" />
          </a>
        </div>
      ) : null}
    </div>
  );
}

function PracticeCloze({
  selection,
  input,
  feedback,
  answerLocked,
  onInput,
  onSubmit,
  showEnglishSubtitles,
  learnerLevel,
  chromeLocale,
}: {
  selection: PracticeSelection;
  input: string;
  feedback: ClozeFeedback | null;
  answerLocked: boolean;
  onInput(value: string): void;
  onSubmit(value: string, source: 'typed' | 'chip'): void;
  showEnglishSubtitles: boolean;
  learnerLevel: CefrLevel;
  chromeLocale: 'en' | 'uk';
}) {
  const clozeInputRef = useRef<HTMLInputElement | null>(null);
  // Opus P0-6: a case-miss keeps the typed value (it is not cleared) — select it
  // instead so the next keystroke replaces it cleanly, rather than requiring a
  // manual clear before the learner can try the correct case.
  useEffect(() => {
    if (feedback?.kind === 'case-miss' && !answerLocked) {
      clozeInputRef.current?.select();
    }
  }, [feedback, answerLocked]);
  const cloze = selection.cloze;
  if (!cloze) return null;
  const [before, after] = clozeParts(cloze).map((part) => displayPracticeForm(part, learnerLevel));
  const caseDrill = isCaseClozeDrill(cloze, selection.lemma);
  const displayLemma = displayPracticeForm(selection.lemma.lemma, learnerLevel);
  // Case drills name the dictionary form on purpose (inflect it).
  // Non-case / dictionary-form inserts must NOT name the answer — that turns
  // a real blank (e.g. textbook inventory with ___) into a giveaway.
  const clozePrompt = caseDrill
    ? {
      uk: `Поставте слово „${displayLemma}” у правильному відмінку.`,
      en: `Put the word „${displayLemma}” in the correct case.`,
    }
    : {
      uk: 'Вставте пропущене слово.',
      en: 'Fill in the missing word.',
    };

  const optionErrors = validateClozeOptions(cloze);
  const blankText = feedback?.kind === 'correct' ? cloze.form : input.trim() || '?';
  const displayBlankText = displayPracticeForm(blankText, learnerLevel);
  const usableEnglish = usablePracticeSentenceEnglish(cloze.clozeEn);
  // A1/EN chrome gets scaffolding before an answer; the answer-key remains all-level.
  const sentenceEnglish = feedback || showEnglishSubtitles ? usableEnglish : null;
  const blankClass = [
    'cz-blank',
    displayBlankText !== '?' ? 'filled' : '',
    feedback?.kind === 'wrong-word' ? 'bad' : '',
    feedback?.kind === 'case-miss' ? 'case-miss' : '',
  ]
    .filter(Boolean)
    .join(' ');
  return (
    <div className="lexicon-cloze" data-testid="practice-cloze">
      <p className="cz-task">
        <PracticeChromeDual {...clozePrompt} />
      </p>
      <p className="cz-sentence">
        <span>{before}</span>
        <span className={blankClass}>{displayBlankText}</span>
        <span>{after}</span>
      </p>
      {sentenceEnglish ? (
        <p
          className="lexicon-cloze-translation cz-translate"
          data-testid="practice-cloze-sentence-en"
          lang="en"
        >
          {sentenceEnglish}
        </p>
      ) : null}
      {cloze.attribution && 'uk' in cloze.attribution ? (
        <p className="lexicon-cloze-attribution">
          <PracticeChromeLabel k="practice.sentenceWith" />{' '}
          {cloze.attribution.sourceUrl ? (
            <a href={cloze.attribution.sourceUrl}>{cloze.attribution.source}</a>
          ) : (
            cloze.attribution.source
          )}
          : {cloze.attribution.uk.author} ({cloze.attribution.uk.license})
          {showEnglishSubtitles ? (
            <>
              {' '}
              / {cloze.attribution.en.author} ({cloze.attribution.en.license})
            </>
          ) : null}
        </p>
      ) : cloze.attribution ? (
        <p className="lexicon-cloze-attribution" data-testid="practice-cloze-source-attribution">
          <PracticeChromeLabel k="practice.sourcePrefix" /> {cloze.attribution.label} ({cloze.attribution.source})
          {cloze.attribution.title ? ` — ${cloze.attribution.title}` : ''}
          {cloze.attribution.locator ? `, ${cloze.attribution.locator}` : ''}
        </p>
      ) : null}
      <form
        className="lexicon-cloze-row cz-input-row"
        onSubmit={(event) => {
          event.preventDefault();
          onSubmit(input, 'typed');
        }}
      >
        <input
          ref={clozeInputRef}
          className="cz-input"
          value={input}
          disabled={answerLocked}
          placeholder={CHROME_STRINGS[chromeLocale]['practice.typeWord']}
          autoComplete="off"
          autoCapitalize="off"
          autoCorrect="off"
          spellCheck={false}
          lang="uk"
          aria-label={clozePrompt[chromeLocale]}
          onChange={(event) => onInput(event.currentTarget.value)}
        />
        <button className="btn btn-accent" type="submit" disabled={answerLocked}>
          <PracticeChromeLabel k="practice.check" />
        </button>
      </form>
      {optionErrors.length > 0 ? (
        <p className="lexicon-practice-warning">
          <PracticeChromeLabel k="practice.clozeOptionsFailed" />
        </p>
      ) : (
        <>
          <div className="cz-or">
            <PracticeChromeLabel k="practice.orChoose" />
          </div>
          <ul className="lexicon-option-list lexicon-cloze-options cz-options">
          {cloze.options.map((option) => (
            <li key={option.optionId}>
              <button
                type="button"
                className={`cz-chip${answerLocked && option.label === cloze.form ? ' correct' : ''}`}
                disabled={answerLocked}
                onClick={() => onSubmit(option.label, 'chip')}
              >
                {displayPracticeForm(option.label, learnerLevel)}
              </button>
            </li>
          ))}
          </ul>
        </>
      )}
      {feedback && (
        <div>
          <p
            className={`lexicon-cloze-feedback ${feedback.kind}`}
            role={feedback.kind === 'wrong-word' ? 'alert' : 'status'}
            aria-live="polite"
          >
            <span lang="uk">{feedback.textUk}</span>
            {showEnglishSubtitles && feedback.textEn ? (
              <span className="btn-sub" lang="en">/ {feedback.textEn}</span>
            ) : null}
          </p>
          <div style={{ marginTop: '0.4rem' }}>
            <a
              href={atlasLemmaHref(selection.lemma.lemmaId)}
              target="_blank"
              rel="noopener noreferrer"
              aria-label={CHROME_STRINGS[chromeLocale]['practice.openInAtlasTab']}
              style={{ fontSize: '0.85rem', textDecoration: 'underline', color: 'inherit', fontWeight: 'bold' }}
            >
              <PracticeChromeLabel k="practice.openInAtlasArrow" />
            </a>
          </div>
        </div>
      )}
    </div>
  );
}
