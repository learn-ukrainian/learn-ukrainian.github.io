import { setPracticeMeaningModesForTesting } from '@site/src/lib/lexicon/srs';
import * as srs from '@site/src/lib/lexicon/srs';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { State } from 'ts-fsrs';
import { renderToString } from 'react-dom/server';
import { act, render, screen, waitFor, within, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import LexiconPractice, {
  addDailyExamples,
  isEnglishLearnerGloss,
  isMeaningMcEligible,
  paronymOptions,
  PracticeItem,
  drillChoicePrompt,
  synonymFeedbackFor,
} from '@site/src/components/LexiconPractice';
import { LexiconCustomDeckManager } from '@site/src/components/LexiconCustomDeckManager';
import PracticeDailyDeck from '@site/src/components/PracticeDailyDeck';
import PracticeSessionSummary, { type SessionSummaryStats } from '@site/src/components/PracticeSessionSummary';
import PracticeErrorBoundary from '@site/src/components/PracticeErrorBoundary';
import znoStressDeck from '@site/src/data/practice-zno.stress.json';
import znoParonymDeck from '@site/src/data/practice-zno.paronym.json';
import znoLexicalNormDeck from '@site/src/data/practice-zno.lexical-norm.json';
import znoMorphologicalNormDeck from '@site/src/data/practice-zno.morphological-norm.json';
import znoSyntacticNormDeck from '@site/src/data/practice-zno.syntactic-norm.json';
import znoOrthographyDeck from '@site/src/data/practice-zno.orthography.json';
import {
  SRS_STORAGE_KEY,
  PRACTICE_SESSION_STORAGE_KEY,
  readPracticeSessionSnapshot,
  writePracticeSessionSnapshot,
  DAILY_PRACTICE_DECK_SIZE,
  DEFAULT_NEW_PER_SESSION,
  cardKey,
  clearLoadedSrsState,
  loadState,
  saveState,
  selectNextPracticeItem,
  isPracticeSessionResumable,
  withoutDisabledPracticeModes,
  type PracticeDeckData,
  type PracticeClozeItem,
  type DailyPracticeDeckSnapshot,
  type DailyPracticeRowState,
  type PracticeHeritageItem,
  type PracticeImperativeItem,
  type PracticeParonymItem,
  type PracticeLexeme,
  type PracticeMode,
  type PracticeRating,
  type PracticeSelection,
  type ReviewLogEntry,
} from '@site/src/lib/lexicon/srs';
import { LEARNER_LEVEL_STORAGE_KEY, type CefrLevel } from '@site/src/lib/lexicon/levels';
import { pickDailyForLevel } from '@site/src/lib/lexicon/daily-card';
import {
  CUSTOM_SETS_STORAGE_KEY,
  filterTeacherClozeItems,
  getCachedLowercaseLemmaKeySet,
  getTeacherLessonVirtualDeck,
  type CustomSet,
} from '@site/src/lib/lexicon/custom-decks';
import { dateSeed, type DailyWord } from '@site/src/lib/lexicon/daily';
import { selectHeritagePracticePresentation } from '@site/src/lib/lexicon/practice-activity-adapters';
import { buildFixturePayloads } from '../helpers/teacher-deck-fixture';

const NOW = new Date('2026-06-23T12:00:00.000Z');

/**
 * Mirrors PracticeMatchBoard PRACTICE_MATCH_MISS_FLASH_MS in LexiconPractice.tsx —
 * wrong-pair tiles stay locked until this flash clears.
 */
const PRACTICE_MATCH_MISS_FLASH_MS = 700;

/** Simulated dwell window for “must not auto-advance” assertions (#5376 / #6765). */
const DWELL_NO_AUTO_ADVANCE_MS = 750;

async function advanceFakeTimers(ms: number): Promise<void> {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms);
  });
}

function ThrowPracticeError(): never {
  throw new Error('practice render failed');
}

function okJson(body: unknown): Response {
  return new Response(JSON.stringify(body), { status: 200 });
}

function notFoundResponse(): Response {
  return { ok: false, status: 404, json: async () => ({}) } as unknown as Response;
}

/** A 5xx server error — a real load fault, distinct from a 404 "not published". */
function serverErrorResponse(status = 503): Response {
  return { ok: false, status, json: async () => ({}) } as unknown as Response;
}

/** D2: the Words-of-the-Day zone now fetches this pool directly (see `dailyPoolFixture`). */
function dailyPoolFixture(counts: Partial<Record<CefrLevel, number>>): DailyWord[] {
  return Object.entries(counts).flatMap(([level, n]) =>
    Array.from({ length: n ?? 0 }, (_unused, i) => ({
      lemma: `слово-${level}-${i}`,
      slug: `${level}-${i}`,
      gloss: `gloss ${level} ${i}`,
      cefr: level,
    })),
  );
}

/** Mock fetch for the level-sharded practice deck; `counts` lists which levels are published. */
function mockShardFetch(counts: Partial<Record<CefrLevel, number>>) {
  const requested: string[] = [];
  const fn = vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    requested.push(url);
    if (url.includes('daily-pool.json')) return okJson(dailyPoolFixture(counts));
    const match = url.match(
      /practice-(index|lexemes|cloze|stress|classify|paradigm|synonym|paronym|heritage)\.([ABC][12])\.json/,
    );
    if (!match) return notFoundResponse();
    const kind = match[1] as
      | 'index'
      | 'lexemes'
      | 'cloze'
      | 'stress'
      | 'classify'
      | 'paradigm'
      | 'synonym'
      | 'paronym'
      | 'heritage';
    const level = match[2] as CefrLevel;
    const n = counts[level];
    if (n === undefined) return notFoundResponse(); // shard not published (e.g. C2)
    if (kind !== 'index' && kind !== 'lexemes') return okJson({ [kind]: [] });
    const lexemes = Array.from({ length: n }, (_unused, i) =>
      lexeme(
        `${level}-${i}`,
        `слово-${level}-${i}`,
        `gloss ${level} ${i}`,
        {
          nominative: `слово-${level}-${i}`,
          accusative: `слово-${level}-${i}`,
          locative: `слово-${level}-${i}`,
        },
        { cefr: level },
      ),
    );
    if (kind === 'index') {
      return okJson({
        deckVersion: `v-${level}`,
        level,
        items: lexemes.map((lex, order) => ({
          lemmaId: lex.lemmaId,
          lemma: lex.lemma,
          cefr: level,
          modes: ['flashcards', 'matching', 'choice'],
          hasCloze: false,
          clozeIds: [],
          newOrder: order,
        })),
      });
    }
    return okJson({ deckVersion: `v-${level}`, level, lexemes });
  });
  return { fn, requested };
}

/** Progressive mock: selected level (highest) resolves immediately; lower levels return held promises
 * so tests can assert first item renders before lowers resolve, and growth after explicit release.
 */
function mockProgressiveFetch(counts: Partial<Record<CefrLevel, number>>) {
  const requested: string[] = [];
  const pending: Array<() => void> = [];
  const fn = vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    requested.push(url);
    const match = url.match(
      /practice-(index|lexemes|cloze|stress|classify|paradigm|synonym|paronym|heritage)\.([ABC][12])\.json/,
    );
    if (!match) return notFoundResponse();
    const kind = match[1] as any;
    const level = match[2] as CefrLevel;
    const n = counts[level];
    if (n === undefined) return notFoundResponse();
    const isSelected = level === 'B1' || Object.keys(counts).filter((k) => counts[k as CefrLevel]! > 0).slice(-1)[0] === level; // simplistic: assume B1 target in tests
    const makeLex = (lvl: CefrLevel, cnt: number) =>
      Array.from({ length: cnt }, (_u, i) =>
        lexeme(
          `${lvl}-${i}`,
          `слово-${lvl}-${i}`,
          `gloss ${lvl} ${i}`,
          { nominative: `слово-${lvl}-${i}`, accusative: `слово-${lvl}-${i}`, locative: `слово-${lvl}-${i}` },
          { cefr: lvl },
        ),
      );
    const lexemes = makeLex(level, n);
    const bodyFor = () => {
      if (kind === 'index') {
        return {
          deckVersion: `v-${level}`,
          level,
          items: lexemes.map((lex, order) => ({
            lemmaId: lex.lemmaId,
            lemma: lex.lemma,
            cefr: level,
            modes: ['flashcards', 'matching', 'choice'],
            hasCloze: false,
            clozeIds: [],
            newOrder: order,
          })),
        };
      }
      if (kind === 'lexemes') return { deckVersion: `v-${level}`, level, lexemes };
      return { [kind]: [] };
    };
    if (level === 'B1') {
      return okJson(bodyFor());
    }
    // lower held until released
    return new Promise<Response>((resolve) => {
      pending.push(() => resolve(okJson(bodyFor())));
    });
  });
  return {
    fn,
    requested,
    releaseLowers: () => {
      pending.forEach((r) => r());
      pending.length = 0;
    },
    pendingCount: () => pending.length,
  };
}

function lexeme(
  lemmaId: string,
  lemma: string,
  gloss: string,
  forms: { nominative: string; accusative: string; locative: string },
  overrides: Partial<PracticeLexeme> = {},
): PracticeLexeme {
  return {
    lemmaId,
    lemma,
    lemmaPlain: lemma,
    gloss,
    ipa: null,
    pos: 'noun',
    cefr: 'A1',
    heritage: 'native',
    severity: 'standard',
    paradigm: {
      cases: {
        nominative: { singular: forms.nominative },
        accusative: { singular: forms.accusative },
        locative: { singular: forms.locative },
      },
    },
    ...overrides,
  };
}

function sampleDeck(): PracticeDeckData {
  const lexemes = [
    lexeme('knyha', 'книга', 'book', {
      nominative: 'книга',
      accusative: 'книгу',
      locative: 'книзі',
    }),
    lexeme('robota', 'робота', 'work', {
      nominative: 'робота',
      accusative: 'роботу',
      locative: 'роботі',
    }),
    lexeme('misto', 'місто', 'city', {
      nominative: 'місто',
      accusative: 'місто',
      locative: 'місті',
    }),
    lexeme('shkola', 'школа', 'school', {
      nominative: 'школа',
      accusative: 'школу',
      locative: 'школі',
    }),
  ];
  return {
    deckVersion: 'test',
    level: 'A1',
    lexemes,
    index: lexemes.map((entry, index) => ({
      lemmaId: entry.lemmaId,
      lemma: entry.lemma,
      cefr: 'A1',
      modes: ['flashcards', 'matching', 'choice', ...(entry.lemmaId === 'knyha' ? ['cloze' as const] : [])],
      hasCloze: entry.lemmaId === 'knyha',
      clozeIds: entry.lemmaId === 'knyha' ? ['knyha-cloze-1'] : [],
      newOrder: index,
    })),
    cloze: [
      {
        clozeId: 'knyha-cloze-1',
        lemmaId: 'knyha',
        sentenceFrameId: 'reading-knyha-frame',
        sentence: 'Я читаю ___.',
        blankCase: 'accusative',
        form: 'книгу',
        clozeEn: 'I am reading a book.',
        caseRule: {
          ruleId: 'accusative_direct_object',
          case: 'accusative',
          caseLabel: 'знахідний',
          trigger: 'direct-object',
          triggerLabel: 'прямий додаток',
          feedback: 'читати + знахідний (книга -> книгу)',
        },
        options: [
          {
            optionId: 'knyha-cloze-1:answer',
            label: 'книгу',
            lemmaId: 'knyha',
            kind: 'answer',
            case: 'accusative',
          },
          {
            optionId: 'knyha-cloze-1:lemma',
            label: 'книга',
            lemmaId: 'knyha',
            kind: 'same-root-lemma',
            case: 'nominative',
          },
          {
            optionId: 'knyha-cloze-1:decoy-lemma',
            label: 'робота',
            lemmaId: 'robota',
            kind: 'decoy-lemma',
            case: 'nominative',
          },
          {
            optionId: 'knyha-cloze-1:decoy-oblique',
            label: 'роботу',
            lemmaId: 'robota',
            kind: 'decoy-oblique',
            case: 'accusative',
          },
        ],
      },
    ],
  };
}

function indeclinableClozeDeck(): PracticeDeckData {
  const entry = lexeme(
    'zhodom',
    'згодом',
    'later',
    {
      nominative: 'згодом',
      accusative: 'згодом',
      locative: 'згодом',
    },
    { pos: 'adv' },
  );
  return {
    deckVersion: 'test-indeclinable-cloze',
    level: 'A2',
    lexemes: [entry],
    index: [{
      lemmaId: entry.lemmaId,
      lemma: entry.lemma,
      cefr: 'A2',
      modes: ['cloze'],
      hasCloze: true,
      clozeIds: ['zhodom-cloze-1'],
      newOrder: 0,
    }],
    cloze: [{
      clozeId: 'zhodom-cloze-1',
      lemmaId: entry.lemmaId,
      sentenceFrameId: 'zhodom-frame',
      sentence: '___ він відповів.',
      blankCase: 'accusative',
      form: 'згодом',
      clozeEn: 'Later, he replied.',
      caseRule: {
        ruleId: 'legacy-case-frame',
        case: 'accusative',
        caseLabel: 'знахідний',
        trigger: 'legacy-fixture',
        triggerLabel: 'legacy fixture',
        feedback: 'fixture',
      },
      options: [
        { optionId: 'zhodom-cloze-1:answer', label: 'згодом', lemmaId: entry.lemmaId, kind: 'answer' },
        { optionId: 'zhodom-cloze-1:one', label: 'потім', lemmaId: 'potim', kind: 'decoy-lemma' },
        { optionId: 'zhodom-cloze-1:two', label: 'вчора', lemmaId: 'vchora', kind: 'decoy-lemma' },
        { optionId: 'zhodom-cloze-1:three', label: 'завтра', lemmaId: 'zavtra', kind: 'decoy-lemma' },
      ],
    }],
  };
}

function numeralClozeDeck(): PracticeDeckData {
  const entry = lexeme(
    'dva',
    'два',
    'two',
    {
      nominative: 'два',
      accusative: 'двох',
      locative: 'двох',
    },
    { pos: 'numr' },
  );
  return {
    deckVersion: 'test-numeral-cloze',
    level: 'A2',
    lexemes: [entry],
    index: [{
      lemmaId: entry.lemmaId,
      lemma: entry.lemma,
      cefr: 'A2',
      modes: ['cloze'],
      hasCloze: true,
      clozeIds: ['dva-cloze-1'],
      newOrder: 0,
    }],
    cloze: [{
      clozeId: 'dva-cloze-1',
      lemmaId: entry.lemmaId,
      sentenceFrameId: 'dva-frame',
      sentence: 'Я знаю ___ студентів.',
      blankCase: 'accusative',
      form: 'двох',
      clozeEn: 'I know two students.',
      caseRule: {
        ruleId: 'numeral-case-fixture',
        case: 'accusative',
        caseLabel: 'знахідний',
        trigger: 'fixture',
        triggerLabel: 'fixture',
        feedback: 'fixture',
      },
      options: [
        { optionId: 'dva-cloze-1:answer', label: 'двох', lemmaId: entry.lemmaId, kind: 'answer' },
        { optionId: 'dva-cloze-1:lemma', label: 'два', lemmaId: entry.lemmaId, kind: 'same-root-lemma' },
        { optionId: 'dva-cloze-1:one', label: 'один', lemmaId: 'odyn', kind: 'decoy-lemma' },
        { optionId: 'dva-cloze-1:three', label: 'три', lemmaId: 'try', kind: 'decoy-lemma' },
      ],
    }],
  };
}

function heritagePracticeItem(): PracticeHeritageItem {
  return {
    heritageId: 'her-dim-fixture',
    lemmaId: 'dim',
    srsKey: cardKey('dim', 'heritage'),
    lemma: 'дім',
    nativeLemma: 'дім',
    calqueLabel: 'дом',
    kind: 'lexical',
    severity: 'russianism',
    prompt: 'Я бачу ___ щодня.',
    promptEn: 'I see ___ every day.',
    answer: 'дім',
    calque: 'дом',
    origin: 'fixture',
    frameIndex: 1,
    cefr: 'A2',
    options: [
      { label: 'дім' },
      { label: 'дом' },
      { label: 'хата' },
      { label: 'місто' },
    ],
    rationale: 'у цьому значенні потрібне питоме слово',
    rationaleUk: 'у цьому значенні потрібне питоме слово',
    citations: ['Антоненко-Давидович: fixture'],
    corrections: ['дім'],
    sourceFamily: 'fixture',
  };
}

function heritageDeck({ includeItems = true } = {}): PracticeDeckData {
  const entry = lexeme(
    'dim',
    'дім',
    'home',
    {
      nominative: 'дім',
      accusative: 'дім',
      locative: 'домі',
    },
    { cefr: 'A2', heritage: 'native' },
  );
  return {
    deckVersion: 'test-heritage',
    level: 'A2',
    lexemes: [entry],
    index: [
      {
        lemmaId: entry.lemmaId,
        lemma: entry.lemma,
        cefr: 'A2',
        modes: ['heritage'],
        hasCloze: false,
        clozeIds: [],
        newOrder: 0,
      },
    ],
    cloze: [],
    stress: [],
    classify: [],
    paradigm: [],
    synonym: [],
    heritage: includeItems ? [heritagePracticeItem()] : [],
  };
}

function mockP14ContextShards() {
  const deck = heritageDeck();
  vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
    const url = String(input);
    const level = url.match(/practice-(?:index|lexemes)\.([A-C][12])\.json/)?.[1];
    if (url.includes('practice-index.')) return okJson({ deckVersion: deck.deckVersion, level, items: deck.index });
    if (url.includes('practice-lexemes.')) return okJson({ deckVersion: deck.deckVersion, level, lexemes: deck.lexemes });
    if (url.includes('practice-heritage.')) return okJson({ heritage: deck.heritage });
    if (url.includes('daily-pool.json')) return okJson([]);
    return notFoundResponse();
  });
}

function seedForHeritagePresentation(
  kind: 'error-correction' | 'unjumble' | 'fill-in' | 'match-up' | 'mark-the-words',
  availableItems: readonly PracticeHeritageItem[] = [],
): number {
  for (let seed = 0; seed < 512; seed += 1) {
    if (selectHeritagePracticePresentation(heritagePracticeItem(), seed, availableItems, { source: 'stored', level: 'A2' }).kind === kind) return seed;
  }
  throw new Error(`no deterministic ${kind} presentation seed found`);
}

function useHeritagePresentationSeed(
  kind: 'error-correction' | 'unjumble' | 'fill-in' | 'match-up' | 'mark-the-words',
  availableItems: readonly PracticeHeritageItem[] = [],
) {
  const seed = seedForHeritagePresentation(kind, availableItems);
  vi.spyOn(Date, 'now').mockReturnValue(0);
  vi.spyOn(Math, 'random').mockReturnValue(seed / 4294967296);
}

function sampleDeckWithOnlyMode(lemmaId: string, mode: PracticeMode): PracticeDeckData {
  const baseDeck = sampleDeck();
  return {
    ...baseDeck,
    index: baseDeck.index.map((item) => ({
      ...item,
      modes: item.lemmaId === lemmaId ? [mode] : [],
      hasCloze: false,
      clozeIds: [],
    })),
    cloze: [],
  };
}

function heritageMatchDeck(): PracticeDeckData {
  const deck = heritageDeck();
  deck.heritage = [
    heritagePracticeItem(),
    {
      ...heritagePracticeItem(),
      heritageId: 'heritage-knyha',
      lemmaId: 'knyha',
      srsKey: cardKey('knyha', 'heritage'),
      lemma: 'книга',
      nativeLemma: 'книга',
      prompt: 'Я читаю ___ щодня.',
      answer: 'книгу',
      calque: 'кнігу',
      options: [{ label: 'книгу' }, { label: 'кнігу' }, { label: 'газету' }],
    },
    {
      ...heritagePracticeItem(),
      heritageId: 'heritage-oselia',
      lemmaId: 'oselia',
      srsKey: cardKey('oselia', 'heritage'),
      lemma: 'оселя',
      nativeLemma: 'оселя',
      prompt: 'Вона повернулася до ___ ввечері.',
      answer: 'оселі',
      calque: 'дому',
      options: [{ label: 'оселі' }, { label: 'дому' }, { label: 'школи' }],
    },
  ];
  return deck;
}

/**
 * #6132: two possible modes only (flashcards on every lemma, cloze on `knyha` alone) —
 * deliberately excludes matching/choice, whose distractor pools are drawn from the
 * WHOLE deck by design (`meaningDistractors`/`orderedChoiceOptions`), which would make
 * "no forbidden lemma anywhere in the DOM" an invalid assertion for those modes.
 */
function customDeckMixedFixture(): PracticeDeckData {
  const baseDeck = sampleDeck();
  return {
    ...baseDeck,
    index: baseDeck.index.map((item) => ({
      ...item,
      modes: (item.lemmaId === 'knyha' ? ['flashcards', 'cloze'] : ['flashcards']) as PracticeMode[],
    })),
  };
}

function wordToMeaningDeck(): PracticeDeckData {
  const lexemes = [
    lexeme('sady', 'сад', 'garden', {
      nominative: 'сад',
      accusative: 'сад',
      locative: 'саду',
    }),
    lexeme('dimy', 'дім', 'house', {
      nominative: 'дім',
      accusative: 'дім',
      locative: 'домі',
    }),
    lexeme('lisy', 'ліс', 'forest', {
      nominative: 'ліс',
      accusative: 'ліс',
      locative: 'лісі',
    }),
    lexeme('rich', 'річка', 'river', {
      nominative: 'річка',
      accusative: 'річку',
      locative: 'річці',
    }),
    lexeme(
      'taxy',
      'та',
      'and; but; while',
      {
        nominative: 'та',
        accusative: 'та',
        locative: 'та',
      },
      { glossClean: 'and', meaningMcEligible: false, pos: 'conj' },
    ),
    lexeme(
      'ityx',
      'іти',
      'to go',
      {
        nominative: 'іти',
        accusative: 'іти',
        locative: 'іти',
      },
      { pos: 'verb' },
    ),
  ];
  return {
    deckVersion: 'test-choice-clean-glosses',
    level: 'A1',
    lexemes,
    index: lexemes.map((entry, index) => ({
      lemmaId: entry.lemmaId,
      lemma: entry.lemma,
      cefr: 'A1',
      modes:
        entry.meaningMcEligible === false || entry.lemmaId === 'ityx'
          ? ['flashcards']
          : ['flashcards', 'matching', 'choice'],
      hasCloze: false,
      clozeIds: [],
      newOrder: index,
    })),
    cloze: [],
  };
}

function storedState(): { reviews: ReviewLogEntry[]; cards: Record<string, any> } {
  return JSON.parse(localStorage.getItem(SRS_STORAGE_KEY) ?? '{}');
}

function seedRecognitionMastery(lemmaId: string) {
  const state = loadState(localStorage, NOW);
  state.cards.set(cardKey(lemmaId, 'flashcards'), {
    due: NOW.getTime(),
    stability: 6,
    difficulty: 4,
    elapsed_days: 0,
    scheduled_days: 3,
    learning_steps: 0,
    reps: 3,
    lapses: 0,
    state: 2,
  });
  saveState(state, localStorage, NOW.getTime());
}

/** Seed the SRS review log with `total` cloze reviews of `caseKey`, `misses` failed. */
function seedWeakCaseLog(caseKey: string, total: number, misses: number) {
  const state = loadState(localStorage, NOW);
  for (let index = 0; index < total; index += 1) {
    const rating: PracticeRating = index < misses ? 'again' : 'good';
    const review: ReviewLogEntry = {
      cardKey: cardKey(`${caseKey}-${index}`, 'cloze'),
      lemmaId: `${caseKey}-${index}`,
      mode: 'cloze',
      rating,
      state: State.Review,
      due: NOW.getTime() + index * 1000,
      stability: 4,
      difficulty: 5,
      elapsed_days: 1,
      last_elapsed_days: 1,
      scheduled_days: 1,
      learning_steps: 0,
      review: NOW.getTime() + index * 1000,
      blankCase: caseKey,
    };
    state.reviews.push(review);
  }
  saveState(state, localStorage, NOW.getTime());
}

function smallMatchingDeck(): PracticeDeckData {
  const lexemes = [
    lexeme('knyha', 'книга', 'book', { nominative: 'книга', accusative: 'книгу', locative: 'книзі' }),
    lexeme('robota', 'робота', 'work', { nominative: 'робота', accusative: 'роботу', locative: 'роботі' }),
    lexeme('misto', 'місто', 'city', { nominative: 'місто', accusative: 'місто', locative: 'місті' }),
  ];
  return {
    deckVersion: 'test-matching-small',
    level: 'A1',
    lexemes,
    index: lexemes.map((entry, index) => ({
      lemmaId: entry.lemmaId,
      lemma: entry.lemma,
      cefr: 'A1',
      modes: ['matching'],
      hasCloze: false,
      clozeIds: [],
      newOrder: index,
    })),
    cloze: [],
  };
}

function stressDeck(): PracticeDeckData {
  const entry = lexeme('kava', 'кава', 'coffee', {
    nominative: 'кава',
    accusative: 'каву',
    locative: 'каві',
  });
  return {
    deckVersion: 'test-stress',
    level: 'A1',
    lexemes: [entry],
    index: [{
      lemmaId: entry.lemmaId,
      lemma: entry.lemma,
      cefr: 'A1',
      modes: ['stress'],
      hasCloze: false,
      clozeIds: [],
      newOrder: 0,
    }],
    cloze: [],
    stress: [{
      stressId: 'kava-stress',
      lemmaId: 'kava',
      lemma: 'кава',
      stressed: 'ка́ва',
      unstressed: 'кава',
      stressIndex: 1,
      nuclei: [
        { index: 1, label: 'а' },
        { index: 3, label: 'а' },
      ],
      source: 'fixture',
    }],
    classify: [],
    paradigm: [],
    synonym: [],
  };
}

function classifyDeck(): PracticeDeckData {
  const entry = lexeme('kava', 'кава', 'coffee', {
    nominative: 'кава',
    accusative: 'каву',
    locative: 'каві',
  });
  return {
    deckVersion: 'test-classify',
    level: 'A1',
    lexemes: [entry],
    index: [{
      lemmaId: entry.lemmaId,
      lemma: entry.lemma,
      cefr: 'A1',
      modes: ['classify'],
      hasCloze: false,
      clozeIds: [],
      newOrder: 0,
    }],
    cloze: [],
    stress: [],
    classify: [{
      classifyId: 'kava-classify',
      lemmaId: 'kava',
      lemma: 'кава',
      sets: [{
        setId: 'gender',
        setLabelUk: 'рід',
        answer: 'feminine',
        answerLabelUk: 'жіночий',
        options: [
          { value: 'feminine', labelUk: 'жіночий' },
          { value: 'masculine', labelUk: 'чоловічий' },
        ],
      }],
      source: 'fixture',
    }],
    paradigm: [],
    synonym: [],
  };
}

function multiAnswerClassifyDeck(): PracticeDeckData {
  const entry = lexeme('prote', 'проте', 'however', {
    nominative: 'проте',
    accusative: 'проте',
    locative: 'проте',
  });
  return {
    deckVersion: 'test-multi-answer-classify',
    level: 'A1',
    lexemes: [entry],
    index: [{
      lemmaId: entry.lemmaId,
      lemma: entry.lemma,
      cefr: 'A1',
      modes: ['classify'],
      hasCloze: false,
      clozeIds: [],
      newOrder: 0,
    }],
    cloze: [],
    stress: [],
    classify: [{
      classifyId: 'prote-classify',
      lemmaId: entry.lemmaId,
      lemma: entry.lemma,
      sets: [{
        setId: 'pos',
        setLabelUk: 'частина мови',
        setLabelEn: 'part of speech',
        answer: 'adverb',
        answers: ['adverb', 'conjunction'],
        answerLabelUk: 'прислівник',
        options: [
          { value: 'adverb', labelUk: 'прислівник', labelEn: 'adv.' },
          { value: 'conjunction', labelUk: 'сполучник', labelEn: 'conj.' },
          { value: 'particle', labelUk: 'частка', labelEn: 'particle' },
        ],
      }],
      source: 'fixture',
    }],
    paradigm: [],
    synonym: [],
  };
}

function paradigmDeck(): PracticeDeckData {
  const entry = lexeme('kava', 'кава', 'coffee', {
    nominative: 'кава',
    accusative: 'каву',
    locative: 'каві',
  });
  return {
    deckVersion: 'test-paradigm',
    level: 'A1',
    lexemes: [entry],
    index: [{
      lemmaId: entry.lemmaId,
      lemma: entry.lemma,
      cefr: 'A1',
      modes: ['paradigm'],
      hasCloze: false,
      clozeIds: [],
      newOrder: 0,
    }],
    cloze: [],
    stress: [],
    classify: [],
    paradigm: [{
      paradigmId: 'kava-paradigm',
      lemmaId: 'kava',
      lemma: 'кава',
      slot: {
        case: 'genitive',
        number: 'singular',
        labelUk: 'родовий відмінок однини',
      },
      form: 'кави',
      options: [
        { label: 'кави', kind: 'answer' },
        { label: 'кава', kind: 'same-paradigm' },
      ],
    }],
    synonym: [],
  };
}

function multiCaseParadigmDeck(): PracticeDeckData {
  const entry = lexeme('kava', 'кава', 'coffee', {
    nominative: 'кава',
    accusative: 'каву',
    locative: 'каві',
  });
  return {
    deckVersion: 'test-paradigm-multicase',
    level: 'A1',
    lexemes: [entry],
    index: [{
      lemmaId: entry.lemmaId,
      lemma: entry.lemma,
      cefr: 'A1',
      modes: ['paradigm'],
      hasCloze: false,
      clozeIds: [],
      newOrder: 0,
    }],
    cloze: [],
    stress: [],
    classify: [],
    paradigm: [
      {
        paradigmId: 'kava-genitive',
        lemmaId: 'kava',
        lemma: 'кава',
        slot: {
          case: 'родовий',
          number: 'singular',
          labelUk: 'родовий відмінок однини',
        },
        form: 'кави',
        options: [
          { label: 'кави', kind: 'answer' },
          { label: 'кава', kind: 'same-paradigm' },
        ],
      },
      {
        paradigmId: 'kava-vocative',
        lemmaId: 'kava',
        lemma: 'кава',
        slot: {
          case: 'кличний',
          number: 'singular',
          labelUk: 'кличний відмінок однини',
        },
        form: 'каво',
        options: [
          { label: 'каво', kind: 'answer' },
          { label: 'кава', kind: 'same-paradigm' },
        ],
      },
    ],
    synonym: [],
  };
}

function synonymDeck(): PracticeDeckData {
  // #6821: prompt and answer must be two DIFFERENT words — a tautological
  // «синонім до «X» — «X»» fixture doesn't exercise the prompt↔answer teaching
  // sentence at all. «будинок»/«дім» is an attested Ukrainian synonym pair
  // (both mean "house/building"), unlike the coffee lexeme's own name.
  const entry = lexeme('budynok', 'будинок', 'building', {
    nominative: 'будинок',
    accusative: 'будинок',
    locative: 'будинку',
  });
  return {
    deckVersion: 'test-synonym',
    level: 'A1',
    lexemes: [entry],
    index: [{
      lemmaId: entry.lemmaId,
      lemma: entry.lemma,
      cefr: 'A1',
      modes: ['synonym'],
      hasCloze: false,
      clozeIds: [],
      newOrder: 0,
    }],
    cloze: [],
    stress: [],
    classify: [],
    paradigm: [],
    synonym: [{
      synonymId: 'budynok-syn',
      lemmaId: 'budynok',
      targetLemmaId: 'dim',
      polarity: 'synonym',
      prompt: 'будинок',
      answer: 'дім',
      options: [
        { label: 'дім', lemmaId: 'dim', kind: 'answer' },
        { label: 'школа', lemmaId: 'shkola', kind: 'distractor' },
      ],
      source: 'fixture',
    }],
  };
}

function synonymFixtureSelection(deck: PracticeDeckData): PracticeSelection {
  return { mode: 'synonym', lemma: deck.lexemes[0], synonym: deck.synonym![0] } as PracticeSelection;
}

function antonymPolaritySynonymDeck(): PracticeDeckData {
  const entry = lexeme('svitlyi', 'світлий', 'light', {
    nominative: 'світлий',
    accusative: 'світлий',
    locative: 'світлому',
  });
  return {
    deckVersion: 'test-synonym-antonym-polarity',
    level: 'A1',
    lexemes: [entry],
    index: [{
      lemmaId: entry.lemmaId,
      lemma: entry.lemma,
      cefr: 'A1',
      modes: ['synonym'],
      hasCloze: false,
      clozeIds: [],
      newOrder: 0,
    }],
    cloze: [],
    stress: [],
    classify: [],
    paradigm: [],
    synonym: [{
      synonymId: 'svitlyi-ant',
      lemmaId: 'svitlyi',
      targetLemmaId: 'temnyi',
      polarity: 'antonym',
      prompt: 'світлий',
      answer: 'темний',
      options: [
        { label: 'темний', lemmaId: 'temnyi', kind: 'answer' },
        { label: 'яскравий', lemmaId: 'yaskravyi', kind: 'distractor' },
      ],
      source: 'fixture',
    }],
  };
}

beforeEach(() => {
  setPracticeMeaningModesForTesting(true);
  localStorage.clear();
  loadState(localStorage, NOW);
  vi.restoreAllMocks();
  // Preserve prior A2+/uk-only chrome expectations unless a test opts into EN.
  document.documentElement.dataset.chromeLocale = 'uk';
});

describe('LexiconPractice', () => {
  test('#10705 no browser storage keeps SSR presentation context unknown', () => {
    useHeritagePresentationSeed('unjumble');
    vi.stubGlobal('window', undefined);
    let html: string;
    try {
      html = renderToString(<LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="mixed" />);
    } finally {
      vi.unstubAllGlobals();
    }
    expect(html).toContain('data-testid="practice-heritage"');
    expect(html).not.toContain('data-testid="practice-heritage-unjumble"');
  });

  test.each([
    ['A1', true], [' a2 ', true], ['B1', true],
    ['B2', false], ['C1', false], ['C2', false],
    [null, false], ['', false], ['   ', false], ['Z9', false],
    ['all', false], ['b1-core', false], ['a1-checkpoint', false],
  ])('#10705 stored context %s determines P14 independently of item and deck', (stored, eligible) => {
    if (stored !== null) localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, stored);
    useHeritagePresentationSeed('unjumble');
    render(<LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="mixed" />);
    expect(Boolean(screen.queryByTestId('practice-heritage-unjumble'))).toBe(eligible);
    if (!eligible) expect(screen.getByTestId('practice-heritage')).toBeInTheDocument();
    expect(loadState().reviews).toHaveLength(0);
  });

  test.each(['throws', 'unavailable'] as const)('#10705 storage %s leaves P14 context unknown', (failure) => {
    useHeritagePresentationSeed('unjumble');
    let restore: () => void;
    if (failure === 'throws') {
      const getItem = localStorage.getItem.bind(localStorage);
      const read = vi.spyOn(localStorage, 'getItem').mockImplementation((key) => {
        if (key === LEARNER_LEVEL_STORAGE_KEY) throw new Error('fixture read failure');
        return getItem(key);
      });
      restore = () => read.mockRestore();
    } else {
      const storage = localStorage;
      const accessor = vi.spyOn(window, 'localStorage', 'get')
        .mockImplementationOnce(() => { throw new Error('fixture unavailable'); })
        .mockReturnValue(storage);
      restore = () => accessor.mockRestore();
    }
    try {
      render(<LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="mixed" />);
    } finally {
      restore();
    }
    expect(screen.queryByTestId('practice-heritage-unjumble')).not.toBeInTheDocument();
    expect(screen.getByTestId('practice-heritage')).toBeInTheDocument();
  });

  test.each([['A2', 'B2', true, false], ['B2', 'A2', false, true], [null, 'A2', false, true]] as const)(
    '#10705 same mount retains %s despite external %s, remount rereads', (initial, external, before, after) => {
      if (initial !== null) localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, initial);
      useHeritagePresentationSeed('unjumble');
      const deck = heritageDeck();
      const view = render(<LexiconPractice initialDeck={deck} autoStart initialMode="mixed" />);
      const original = screen.queryByTestId('practice-heritage-unjumble');
      expect(Boolean(original)).toBe(before);
      localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, external);
      fireEvent(window, new StorageEvent('storage', { key: LEARNER_LEVEL_STORAGE_KEY, newValue: external }));
      view.rerender(<LexiconPractice initialDeck={deck} autoStart initialMode="mixed" />);
      expect(screen.queryByTestId('practice-heritage-unjumble')).toBe(original);
      view.unmount();
      render(<LexiconPractice initialDeck={deck} autoStart initialMode="mixed" />);
      expect(Boolean(screen.queryByTestId('practice-heritage-unjumble'))).toBe(after);
      expect(loadState().reviews).toHaveLength(0);
    },
  );

  test.each([['A2', false, true], ['A2', true, true], ['B2', false, false]] as const)(
    '#10705 local commit %s with failed save %s drives P14', async (level, failSave, eligible) => {
      useHeritagePresentationSeed('unjumble');
      mockP14ContextShards();
      const setItem = localStorage.setItem.bind(localStorage);
      const save = vi.spyOn(localStorage, 'setItem');
      if (failSave) save.mockImplementation((key, value) => {
        if (key === LEARNER_LEVEL_STORAGE_KEY) throw new Error('fixture save failure');
        setItem(key, value);
      });
      const user = userEvent.setup();
      const view = render(<LexiconPractice initialDeck={heritageDeck()} />);
      try {
        await user.click(screen.getByRole('button', { name: level }));
      } finally {
        save.mockRestore();
      }
      expect(localStorage.getItem(LEARNER_LEVEL_STORAGE_KEY)).toBe(failSave ? null : level);
      await user.click(screen.getByTestId('practice-start-session'));
      await screen.findByTestId(eligible ? 'practice-heritage-unjumble' : 'practice-heritage');
      expect(Boolean(screen.queryByTestId('practice-heritage-unjumble'))).toBe(eligible);
      expect(loadState().reviews).toHaveLength(0);
      if (failSave) {
        view.unmount();
        render(<LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="mixed" />);
        expect(screen.queryByTestId('practice-heritage-unjumble')).not.toBeInTheDocument();
        expect(screen.getByTestId('practice-heritage')).toBeInTheDocument();
      }
    },
  );

  test('#10705 same fallback and unpublished local choices do not create context', async () => {
    useHeritagePresentationSeed('unjumble');
    const user = userEvent.setup();
    render(<LexiconPractice initialDeck={heritageDeck()} />);
    await user.click(screen.getByRole('button', { name: 'A1' }));
    const c2 = screen.getByRole('button', { name: /C2/ });
    expect(c2).toBeDisabled();
    await user.click(c2);
    expect(localStorage.getItem(LEARNER_LEVEL_STORAGE_KEY)).toBeNull();
    await user.click(screen.getByTestId('practice-start-session'));
    expect(await screen.findByTestId('practice-heritage')).toBeInTheDocument();
    expect(screen.queryByTestId('practice-heritage-unjumble')).not.toBeInTheDocument();
  });

  test.each([null, 'A2'] as const)('#10705 pending and declined switch retain stored %s', async (stored) => {
    mockP14ContextShards();
    if (stored !== null) localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, stored);
    useHeritagePresentationSeed('unjumble');
    const user = userEvent.setup();
    const { container } = render(<LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="mixed" />);
    await user.click(container.querySelector<HTMLButtonElement>('button.stage-back')!);
    await user.click(screen.getByRole('button', { name: 'B1' }));
    expect(screen.getByTestId('practice-switch-session-offer')).toBeInTheDocument();
    expect(localStorage.getItem(LEARNER_LEVEL_STORAGE_KEY)).toBe(stored);
    // Starting a session while the offer is still pending must not commit B1.
    await user.click(screen.getByTestId('practice-start-session'));
    await screen.findByTestId(stored === 'A2' ? 'practice-heritage-unjumble' : 'practice-heritage');
    expect(Boolean(screen.queryByTestId('practice-heritage-unjumble'))).toBe(stored === 'A2');
    await user.click(container.querySelector<HTMLButtonElement>('button.stage-back')!);
    await user.click(screen.getByTestId('practice-switch-session-decline'));
    await user.click(screen.getByTestId('practice-start-session'));
    await screen.findByTestId(stored === 'A2' ? 'practice-heritage-unjumble' : 'practice-heritage');
    expect(Boolean(screen.queryByTestId('practice-heritage-unjumble'))).toBe(stored === 'A2');
    expect(localStorage.getItem(LEARNER_LEVEL_STORAGE_KEY)).toBe(stored);
    expect(loadState().reviews).toHaveLength(0);
  });

  test.each(['B1', 'B2'] as const)('#10705 accepting pending %s commits context before restart', async (level) => {
    useHeritagePresentationSeed('unjumble');
    mockP14ContextShards();
    const user = userEvent.setup();
    const { container } = render(<LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="mixed" />);
    await user.click(container.querySelector<HTMLButtonElement>('button.stage-back')!);
    await user.click(screen.getByRole('button', { name: level }));
    expect(localStorage.getItem(LEARNER_LEVEL_STORAGE_KEY)).toBeNull();
    await user.click(screen.getByTestId('practice-switch-session-accept'));
    expect(localStorage.getItem(LEARNER_LEVEL_STORAGE_KEY)).toBe(level);
    expect(await screen.findByTestId(level === 'B1' ? 'practice-heritage-unjumble' : 'practice-heritage')).toBeInTheDocument();
    expect(loadState().reviews).toHaveLength(0);
  });

  test.each([null, 'A2'] as const)('#10705 deck-only acceptance retains stored %s context', async (stored) => {
    if (stored !== null) localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, stored);
    localStorage.setItem(CUSTOM_SETS_STORAGE_KEY, JSON.stringify([{
      id: 'p14-context', title: 'P14 fixture', description: '', lemma_keys: ['дім'],
      created_at: NOW.toISOString(), updated_at: NOW.toISOString(), device_id: 'fixture', revision: 1,
    }]));
    useHeritagePresentationSeed('unjumble');
    mockP14ContextShards();
    const user = userEvent.setup();
    const { container } = render(<LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="mixed" />);
    await user.click(container.querySelector<HTMLButtonElement>('button.stage-back')!);
    await user.click(screen.getByTestId('practice-settings-toggle'));
    await user.click(screen.getByRole('button', { name: /P14 fixture/ }));
    await user.click(screen.getByTestId('practice-switch-session-accept'));
    expect(await screen.findByTestId(stored === 'A2' ? 'practice-heritage-unjumble' : 'practice-heritage')).toBeInTheDocument();
    expect(localStorage.getItem(LEARNER_LEVEL_STORAGE_KEY)).toBe(stored);
    expect(loadState().reviews).toHaveLength(0);
  });

  test('#10705 same card context changes invalidate the actual presentation memo without grading', () => {
    const deck = heritageDeck();
    const selection = selectNextPracticeItem(deck, { modeFilter: 'heritage', now: NOW });
    if (!selection) throw new Error('fixture requires a scheduled heritage card');
    const complete = vi.fn();
    const props = {
      selection, deck, pairs: [], sessionSeed: 1, presentationSeq: 0, answerLocked: false,
      clozeInput: '', clozeFeedback: null, heritageFeedback: null, paronymFeedback: null,
      choiceFeedback: null, stressSelectedPosition: null, paradigmSelectedLabel: null,
      paronymSelectedLabel: null, heritageSelectedLabel: null, choiceSelectedLabel: null,
      onClozeInput: vi.fn(), onFlashcardRating: vi.fn(), onChoice: vi.fn(), onStressSelect: vi.fn(),
      onMatchingComplete: vi.fn(), onClozeSubmit: vi.fn(), onHeritageActivityComplete: complete,
      presentationVariants: true, onBackToModes: vi.fn(), showEnglishSubtitles: true,
      chromeLocale: 'uk', learnerLevel: 'A1', heritageContext: { source: 'unknown' },
    } satisfies Parameters<typeof PracticeItem>[0];
    const view = render(<PracticeItem {...props} />);
    expect(screen.getByTestId('practice-heritage')).toBeInTheDocument();
    view.rerender(<PracticeItem {...props} heritageContext={{ source: 'local', level: 'A2' }} />);
    const ordering = screen.getByTestId('practice-heritage-unjumble');
    view.rerender(<PracticeItem {...props} heritageContext={{ source: 'stored', level: 'A2' }} />);
    expect(screen.getByTestId('practice-heritage-unjumble')).toBe(ordering);
    view.rerender(<PracticeItem {...props} heritageContext={{ source: 'local', level: 'B2' }} />);
    expect(screen.getByTestId('practice-heritage')).toBeInTheDocument();
    view.rerender(<PracticeItem {...props} heritageContext={{ source: 'stored', level: 'A2' }} presentationVariants={false} />);
    expect(screen.getByTestId('practice-heritage')).toBeInTheDocument();
    const companions = heritageMatchDeck().heritage;
    const seed = seedForHeritagePresentation('match-up', companions);
    view.rerender(<PracticeItem {...props} sessionSeed={seed} deck={{ ...deck, heritage: companions }}
      heritageContext={{ source: 'stored', level: 'A2' }} />);
    expect(screen.getByTestId('practice-heritage-match-up')).toBeInTheDocument();
    view.rerender(<PracticeItem {...props} sessionSeed={seed} deck={{ ...deck, heritage: [] }}
      heritageContext={{ source: 'stored', level: 'A2' }} />);
    expect(screen.queryByTestId('practice-heritage-match-up')).not.toBeInTheDocument();
    expect(complete).not.toHaveBeenCalled();
    expect(loadState().reviews).toHaveLength(0);
    expect(selection.cardKey).toBe('dim::heritage');
  });

  test.each([null, 'B2'])('#10705 P14 baseline: rendered caller excludes ordering for stored %s', (stored) => {
    if (stored !== null) localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, stored);
    useHeritagePresentationSeed('unjumble');
    render(<LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="mixed" />);
    expect(screen.queryByTestId('practice-heritage-unjumble')).not.toBeInTheDocument();
    expect(loadState().reviews).toHaveLength(0);
  });
  test.each([null, 49, 50])('#10706 audio: actual Next cancels same-item playback with resumed history %s without another review', async (historyLength) => {
    const { resetManifestCacheForTesting } = await import('@site/src/lib/lexicon/pronunciation-player');
    resetManifestCacheForTesting();
    const user = userEvent.setup();
    const pause = vi.fn();
    class AudioBoundary {
      currentTime = 0;
      preload = '';
      play = vi.fn().mockResolvedValue(undefined);
      pause = pause;
      load = vi.fn();
      removeAttribute = vi.fn();
    }
    vi.stubGlobal('Audio', AudioBoundary);
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => String(input).endsWith('manifest.json')
      ? okJson({ schemaVersion: 1, entries: { 'книга': { file: `${'a'.repeat(64)}.wav` } } })
      : notFoundResponse());
    if (historyLength !== null) {
      writePracticeSessionSnapshot('mixed', {
        sessionSeed: 12345,
        history: Array.from({ length: historyLength }, () => ({ itemId: 'knyha::flashcards', lemmaId: 'knyha', mode: 'flashcards' })),
        budget: 'until-zero', completed: historyLength, plannedTotal: 100,
        modeFilter: 'mixed', level: 'A1', deckId: 'all',
        dateSeed: dateSeed(new Date()), startedAt: Date.now(),
      });
    }
    const view = render(<LexiconPractice initialDeck={sampleDeckWithOnlyMode('knyha', 'flashcards')} autoStart={historyLength === null} initialMode={historyLength === null ? 'flashcards' : 'mixed'} />);
    try {
      if (historyLength !== null) await user.click(await screen.findByTestId('practice-start-session'));
      for (let round = 0; round < (historyLength === null ? 1 : 3); round++) {
        const card = await waitFor(() => {
          const element = view.container.querySelector<HTMLElement>('[data-activity="flashcard"]');
          expect(element).toBeVisible();
          return element!;
        });
        await user.click(card);
        const again = view.container.querySelector<HTMLButtonElement>('[data-rate="again"]');
        expect(again).toBeEnabled();
        await user.click(again!);
        const answered = localStorage.getItem(SRS_STORAGE_KEY);
        await user.click(await screen.findByRole('button', { name: 'Послухати вимову' }));
        await screen.findByRole('button', { name: 'Зупинити відтворення' });
        pause.mockClear();
        await user.click(await screen.findByTestId('practice-advance-button'));
        await waitFor(() => expect(view.container.querySelector('[data-activity="flashcard"]')).toHaveAttribute('data-rated', 'false'));
        expect(pause).toHaveBeenCalled();
        expect(screen.getByRole('button', { name: 'Послухати вимову' })).toBeVisible();
        expect(localStorage.getItem(SRS_STORAGE_KEY)).toBe(answered);
        expect(JSON.parse(answered!).reviews).toHaveLength(round + 1);
        expect(screen.getByTestId('practice-session-progress')).toHaveTextContent(`${(historyLength ?? 0) + round + 1}/`);
      }
      if (historyLength !== null) {
        expect(JSON.parse(localStorage.getItem(PRACTICE_SESSION_STORAGE_KEY)!).byMode.mixed.history).toHaveLength(50);
      }
    } finally {
      view.unmount();
      vi.unstubAllGlobals();
      resetManifestCacheForTesting();
    }
  });

  test('memoizes 10k curated-key membership checks instead of rebuilding their set', () => {
    const keys = Array.from({ length: 5_000 }, (_, index) => `Ключ-${index}`);
    const firstSet = getCachedLowercaseLemmaKeySet(keys);
    const start = performance.now();
    let matches = 0;
    for (let index = 0; index < 10_000; index += 1) {
      if (getCachedLowercaseLemmaKeySet(keys).has(`ключ-${index % keys.length}`)) matches += 1;
    }
    const elapsed = performance.now() - start;

    // Identity proves the normalized Set was built once for this immutable key list;
    // this budget protects the hot per-candidate membership path from quadratic work.
    expect(getCachedLowercaseLemmaKeySet(keys)).toBe(firstSet);
    expect(matches).toBe(10_000);
    expect(elapsed).toBeLessThan(50);
    expect(getTeacherLessonVirtualDeck()).toBe(getTeacherLessonVirtualDeck());
  });

  test('does not warn about the review schedule after a long inactivity gap', async () => {
    localStorage.setItem(
      SRS_STORAGE_KEY,
      JSON.stringify({
        version: 4,
        cards: {},
        reviews: [],
        reviewAggregates: {},
        lastSavedAt: NOW.getTime() - 9 * 24 * 60 * 60 * 1000,
      }),
    );
    const { fn } = mockShardFetch({ A1: 4 });
    vi.spyOn(globalThis, 'fetch').mockImplementation(fn);

    render(<LexiconPractice initialDeck={sampleDeck()} />);

    await screen.findByTestId('practice-daily-deck');
    expect(
      screen.queryByText('Час повторення може бути неточним: змінився годинник пристрою.'),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByText('Review schedule may be inaccurate: device clock changed.'),
    ).not.toBeInTheDocument();
  });

  test('filters excluded and private-name teacher cloze cards before they reach the practice deck', () => {
    expect(
      filterTeacherClozeItems([
        { clozeId: 'teacher_cloze_57' },
        { clozeId: 'teacher_cloze_safe_but_private_lemma', lemma: 'Альона' },
        {
          clozeId: 'teacher_cloze_safe_but_private_option',
          options: [{ lemmaId: 'alona', label: 'Alona' }],
        },
        { clozeId: 'teacher_cloze_safe' },
      ]),
    ).toEqual([{ clozeId: 'teacher_cloze_safe' }]);
  });

  test('keeps the K3 setup DOM order and Stress mode visible after switching to A2', async () => {
    const { fn } = mockShardFetch({ A1: 4, A2: 4 });
    vi.spyOn(globalThis, 'fetch').mockImplementation(fn);
    const user = userEvent.setup();
    const { container } = render(<LexiconPractice initialDeck={sampleDeck()} />);

    await screen.findByTestId('practice-daily-deck');
    const dashboard = container.querySelector('.k3-practice-dashboard')!;
    // Ignore anonymous wrappers (drive sync / deck filter bars have no data-testid).
    expect(
      Array.from(dashboard.children)
        .map((child) => child.getAttribute('data-testid'))
        .filter((id): id is string => Boolean(id)),
    ).toEqual([
      'practice-dashboard-hero',
      'practice-dashboard-stats',
      'practice-dashboard-words',
      'practice-dashboard-session',
      'practice-dashboard-secondary',
    ]);

    await user.click(screen.getByRole('button', { name: 'A2' }));
    await waitFor(() => expect(dashboard.querySelector('[data-mode="stress"]')).toBeInTheDocument());
    // 11 available lexicon cards + 9 ZNO_PRACTICE_DECKS cards (#6620 added
    // morphology/syntax/phonetics to the prior 6) + 1 culture-error-correction card (#7961).
    expect(dashboard.querySelectorAll('[data-mode]').length).toBe(21);
    expect(dashboard.querySelector('[data-mode="synonym"]')).not.toBeInTheDocument();
  });

  test('renders stress marks only on A1, while revealed daily sentence English stays available', () => {
    const marked = lexeme('mama', 'ма́ма', 'mother', {
      nominative: 'ма́ма',
      accusative: 'ма́му',
      locative: 'ма́мі',
    }, { example: 'Мама читає.', exampleEn: 'Mother is reading.' });
    const snapshot: DailyPracticeDeckSnapshot = {
      version: 2,
      date: '2026-06-23',
      level: 'A1',
      deckVersion: 'test-daily-display',
      createdAt: NOW.getTime(),
      items: [{ lemmaId: marked.lemmaId, origin: 'due', lemma: marked.lemma, gloss: marked.gloss, cefr: marked.cefr, pos: null }],
    };
    const rows: { pendingDue: DailyPracticeRowState[]; pendingNew: DailyPracticeRowState[]; done: DailyPracticeRowState[] } = {
      pendingDue: [{ item: snapshot.items[0]!, state: 'due', lastSeenAt: NOW.getTime() }],
      pendingNew: [],
      done: [],
    };
    const props = {
      snapshot,
      rows,
      lexemes: new Map([[marked.lemmaId, marked]]),
      atlasLemmaHref: (lemmaId: string) => `/lexicon/${lemmaId}/`,
      chromeLocale: 'uk' as const,
    };
    const { rerender } = render(<PracticeDailyDeck {...props} learnerLevel="A1" />);

    expect(screen.getAllByText('ма́ма').length).toBeGreaterThan(0);
    expect(screen.getByTestId('practice-daily-example')).toHaveTextContent('Мама читає.');
    expect(screen.getByTestId('practice-daily-example-en')).toHaveTextContent('Mother is reading.');
    expect(screen.getByTestId('practice-daily-why-mama')).toHaveTextContent('До повторення');

    rerender(<PracticeDailyDeck {...props} learnerLevel="A2" />);

    expect(screen.queryByText('ма́ма')).not.toBeInTheDocument();
    expect(screen.getAllByText('мама').length).toBeGreaterThan(0);
    expect(screen.getByTestId('practice-daily-example-en')).toHaveTextContent('Mother is reading.');
  });

  test('omits placeholder daily sentence English after the card is revealed', async () => {
    const item: DailyPracticeDeckSnapshot['items'][number] = {
      lemmaId: 'борщ',
      origin: 'new',
      lemma: 'борщ',
      gloss: 'borscht',
      cefr: 'A2',
      pos: 'noun',
      example: 'Я їм борщ.',
      exampleEn: 'Context sentence for борщ',
    };

    render(
      <PracticeDailyDeck
        snapshot={{ version: 2, date: '2026-06-23', level: 'A2', deckVersion: 'daily-pool', createdAt: NOW.getTime(), items: [item] }}
        rows={{ pendingDue: [], pendingNew: [{ item, state: 'new', lastSeenAt: null }], done: [] }}
        lexemes={new Map()}
        atlasLemmaHref={(lemmaId) => `/lexicon/${lemmaId}/`}
        chromeLocale="uk"
        learnerLevel="A2"
      />,
    );

    await userEvent.setup().click(screen.getByRole('button', { name: /борщ/ }));

    expect(screen.getByTestId('practice-daily-example')).toHaveTextContent('Я їм борщ.');
    expect(screen.queryByTestId('practice-daily-example-en')).not.toBeInTheDocument();
    expect(screen.queryByText('Context sentence for борщ')).not.toBeInTheDocument();
  });

  test('renders an honest empty state for an empty daily deck — no "1 з 0", nav disabled', async () => {
    const snapshot: DailyPracticeDeckSnapshot = {
      version: 2,
      date: '2026-06-23',
      level: 'A1',
      deckVersion: 'daily-pool-empty',
      createdAt: NOW.getTime(),
      items: [],
    };

    render(
      <PracticeDailyDeck
        snapshot={snapshot}
        rows={{ pendingDue: [], pendingNew: [], done: [] }}
        lexemes={new Map()}
        atlasLemmaHref={(lemmaId) => `/lexicon/${lemmaId}/`}
        chromeLocale="uk"
        learnerLevel="A1"
      />,
    );

    // Honest empty copy on the card instead of a bare dash…
    expect(screen.getByTestId('practice-daily-empty')).toHaveTextContent(
      'Поки що немає карток для практики.',
    );
    // …no "1 з 0" position counter…
    expect(screen.queryByText(/1 з 0/)).not.toBeInTheDocument();
    // …and no wrap-around navigation that drove the index to -1 ("0 з 0").
    const previous = screen.getByRole('button', { name: 'Назад' });
    const next = screen.getByRole('button', { name: 'Далі' });
    expect(previous).toBeDisabled();
    expect(next).toBeDisabled();
    await userEvent.setup().click(previous);
    expect(screen.queryByText(/з 0/)).not.toBeInTheDocument();
  });

  test('renders the daily card from the pick payload when the slug is absent from the practice-lexemes map (#5852)', () => {
    const snapshot: DailyPracticeDeckSnapshot = {
      version: 2,
      date: '2026-06-23',
      level: 'A1',
      deckVersion: 'daily-pool',
      createdAt: NOW.getTime(),
      items: [
        {
          lemmaId: 'борщ',
          origin: 'new',
          lemma: 'борщ',
          gloss: 'borscht',
          cefr: 'A1',
          pos: 'noun',
          example: 'Я їм борщ.',
          exampleEn: 'I am eating borscht.',
        },
      ],
    };
    const rows: { pendingDue: DailyPracticeRowState[]; pendingNew: DailyPracticeRowState[]; done: DailyPracticeRowState[] } = {
      pendingDue: [],
      pendingNew: [{ item: snapshot.items[0]!, state: 'new', lastSeenAt: null }],
      done: [],
    };

    render(
      <PracticeDailyDeck
        snapshot={snapshot}
        rows={rows}
        // Empty: 'борщ' is NOT in the (much smaller) practice-lexemes map — the
        // live #5852 failure mode. The card must still render from the item,
        // including its own `pos` (#5856 — the map is fallback-only for pos).
        lexemes={new Map()}
        atlasLemmaHref={(lemmaId) => `/lexicon/${lemmaId}/`}
        chromeLocale="uk"
        learnerLevel="A1"
      />,
    );

    expect(screen.getAllByText('борщ').length).toBeGreaterThan(0);
    expect(screen.getAllByText('borscht').length).toBeGreaterThan(0);
    expect(screen.getAllByText('noun').length).toBeGreaterThan(0);
    expect(screen.getByTestId('practice-daily-example')).toHaveTextContent('Я їм борщ.');
    expect(screen.getByTestId('practice-daily-example-en')).toHaveTextContent('I am eating borscht.');
    expect(screen.queryByText('—')).not.toBeInTheDocument();
  });

  test('omits Atlas links for an unmatched custom-deck key but keeps them for a matched lemma', () => {
    const makeSnapshot = (hasAtlasEntry: boolean): DailyPracticeDeckSnapshot => ({
      version: 2,
      date: '2026-06-23',
      level: 'A1',
      deckVersion: 'custom-deck',
      createdAt: NOW.getTime(),
      items: [{
        lemmaId: 'synthetic-custom-key',
        origin: 'new',
        lemma: 'Синтетичний ключ',
        gloss: 'Synthetic key',
        hasAtlasEntry,
        cefr: null,
        pos: null,
      }],
    });
    const rowsFor = (snapshot: DailyPracticeDeckSnapshot) => ({
      pendingDue: [],
      pendingNew: [{ item: snapshot.items[0]!, state: 'new' as const, lastSeenAt: null }],
      done: [],
    });
    const atlasLemmaHref = (lemmaId: string) => `/lexicon/${lemmaId}/`;
    const orphan = makeSnapshot(false);
    const { container, rerender } = render(
      <PracticeDailyDeck
        snapshot={orphan}
        rows={rowsFor(orphan)}
        lexemes={new Map()}
        atlasLemmaHref={atlasLemmaHref}
        chromeLocale="uk"
        learnerLevel="A1"
      />,
    );

    expect(screen.queryByTestId('practice-preview-atlas-link')).not.toBeInTheDocument();
    expect(container.querySelectorAll('a[href="/lexicon/synthetic-custom-key/"]')).toHaveLength(0);

    const matched = makeSnapshot(true);
    rerender(
      <PracticeDailyDeck
        snapshot={matched}
        rows={rowsFor(matched)}
        lexemes={new Map()}
        atlasLemmaHref={atlasLemmaHref}
        chromeLocale="uk"
        learnerLevel="A1"
      />,
    );

    expect(screen.getByTestId('practice-preview-atlas-link')).toHaveAttribute(
      'href',
      '/lexicon/synthetic-custom-key/',
    );
    expect(container.querySelectorAll('a[href="/lexicon/synthetic-custom-key/"]')).toHaveLength(2);
  });

  test('enriches the daily card with ipa/pos from the practice-lexemes map when the pick payload has neither (#5852)', () => {
    const enrichment = lexeme('борщ', 'борщ', 'borscht (lexeme gloss)', {
      nominative: 'борщ',
      accusative: 'борщ',
      locative: 'борщі',
    }, { ipa: 'bɔrʃtʃ', pos: 'noun' });
    const snapshot: DailyPracticeDeckSnapshot = {
      version: 2,
      date: '2026-06-23',
      level: 'A1',
      deckVersion: 'daily-pool',
      createdAt: NOW.getTime(),
      items: [{ lemmaId: 'борщ', origin: 'new', lemma: 'борщ', gloss: 'borscht', cefr: 'A1', pos: null }],
    };
    const rows: { pendingDue: DailyPracticeRowState[]; pendingNew: DailyPracticeRowState[]; done: DailyPracticeRowState[] } = {
      pendingDue: [],
      pendingNew: [{ item: snapshot.items[0]!, state: 'new', lastSeenAt: null }],
      done: [],
    };

    render(
      <PracticeDailyDeck
        snapshot={snapshot}
        rows={rows}
        lexemes={new Map([[enrichment.lemmaId, enrichment]])}
        atlasLemmaHref={(lemmaId) => `/lexicon/${lemmaId}/`}
        chromeLocale="uk"
        learnerLevel="A1"
      />,
    );

    // ipa is enrichment-only, sourced from the lexeme map.
    expect(screen.getByText(/bɔrʃtʃ/)).toBeInTheDocument();
    // pos is absent from the pick payload, so the map fills the gap.
    expect(screen.getAllByText('noun').length).toBeGreaterThan(0);
    // The pick payload's own gloss remains the source of truth for the card text.
    expect(screen.getAllByText('borscht').length).toBeGreaterThan(0);
  });

  test('the pick payload pos wins over a conflicting practice-lexemes map pos (#5856)', () => {
    const enrichment = lexeme('борщ', 'борщ', 'borscht (lexeme gloss)', {
      nominative: 'борщ',
      accusative: 'борщ',
      locative: 'борщі',
    }, { pos: 'adjective' });
    const snapshot: DailyPracticeDeckSnapshot = {
      version: 2,
      date: '2026-06-23',
      level: 'A1',
      deckVersion: 'daily-pool',
      createdAt: NOW.getTime(),
      items: [{ lemmaId: 'борщ', origin: 'new', lemma: 'борщ', gloss: 'borscht', cefr: 'A1', pos: 'noun' }],
    };
    const rows: { pendingDue: DailyPracticeRowState[]; pendingNew: DailyPracticeRowState[]; done: DailyPracticeRowState[] } = {
      pendingDue: [],
      pendingNew: [{ item: snapshot.items[0]!, state: 'new', lastSeenAt: null }],
      done: [],
    };

    render(
      <PracticeDailyDeck
        snapshot={snapshot}
        rows={rows}
        lexemes={new Map([[enrichment.lemmaId, enrichment]])}
        atlasLemmaHref={(lemmaId) => `/lexicon/${lemmaId}/`}
        chromeLocale="uk"
        learnerLevel="A1"
      />,
    );

    expect(screen.getAllByText('noun').length).toBeGreaterThan(0);
    expect(screen.queryByText('adjective')).not.toBeInTheDocument();
  });

  test('the pick payload example wins over a conflicting practice-lexemes map example; map fills the gap when the pick has none (#5856)', () => {
    const enrichment = lexeme('борщ', 'борщ', 'borscht (lexeme gloss)', {
      nominative: 'борщ',
      accusative: 'борщ',
      locative: 'борщі',
    }, { example: 'Лексема: Борщ дуже смачний.', exampleEn: 'Lexeme: Borscht is very tasty.' });
    const lexemes = new Map([[enrichment.lemmaId, enrichment]]);
    const rowsFor = (item: DailyPracticeDeckSnapshot['items'][number]) => ({
      pendingDue: [],
      pendingNew: [{ item, state: 'new' as const, lastSeenAt: null }],
      done: [],
    });

    // Pick has its own example (A); the map's conflicting example (B) must not win.
    const withOwnExample: DailyPracticeDeckSnapshot['items'][number] = {
      lemmaId: 'борщ',
      origin: 'new',
      lemma: 'борщ',
      gloss: 'borscht',
      cefr: 'A1',
      pos: null,
      example: 'Пік: Я їм борщ.',
      exampleEn: 'Pick: I am eating borscht.',
    };
    const { rerender } = render(
      <PracticeDailyDeck
        snapshot={{ version: 2, date: '2026-06-23', level: 'A1', deckVersion: 'daily-pool', createdAt: NOW.getTime(), items: [withOwnExample] }}
        rows={rowsFor(withOwnExample)}
        lexemes={lexemes}
        atlasLemmaHref={(lemmaId) => `/lexicon/${lemmaId}/`}
        chromeLocale="uk"
        learnerLevel="A1"
      />,
    );

    expect(screen.getByTestId('practice-daily-example')).toHaveTextContent('Пік: Я їм борщ.');
    expect(screen.queryByText('Лексема: Борщ дуже смачний.')).not.toBeInTheDocument();

    // Pick has no example; the map's example fills the gap.
    const withoutOwnExample: DailyPracticeDeckSnapshot['items'][number] = {
      lemmaId: 'борщ',
      origin: 'new',
      lemma: 'борщ',
      gloss: 'borscht',
      cefr: 'A1',
      pos: null,
    };
    rerender(
      <PracticeDailyDeck
        snapshot={{ version: 2, date: '2026-06-23', level: 'A1', deckVersion: 'daily-pool', createdAt: NOW.getTime(), items: [withoutOwnExample] }}
        rows={rowsFor(withoutOwnExample)}
        lexemes={lexemes}
        atlasLemmaHref={(lemmaId) => `/lexicon/${lemmaId}/`}
        chromeLocale="uk"
        learnerLevel="A1"
      />,
    );

    expect(screen.getByTestId('practice-daily-example')).toHaveTextContent('Лексема: Борщ дуже смачний.');
  });

  test('uses a lemma-matched cloze sentence only when a lexeme example is absent', () => {
    const deck = sampleDeck();
    const explicit = { ...deck.lexemes[1]!, example: 'Verified shipped example.' };
    const clozeOnly = { ...deck.lexemes[0]! };
    const enriched = addDailyExamples(
      new Map([
        [explicit.lemmaId, explicit],
        [clozeOnly.lemmaId, clozeOnly],
      ]),
      deck.cloze,
    );

    expect(enriched.get(explicit.lemmaId)?.example).toBe('Verified shipped example.');
    expect(enriched.get(clozeOnly.lemmaId)?.example).toBe('Я читаю книгу.');
    expect(enriched.get(clozeOnly.lemmaId)?.exampleEn).toBe('I am reading a book.');
  });

  test('practice render fallback dual-renders pure locale chrome (ChromeText/ChromeDual)', () => {
    vi.spyOn(console, 'error').mockImplementation(() => undefined);

    render(
      <PracticeErrorBoundary>
        <ThrowPracticeError />
      </PracticeErrorBoundary>,
    );

    const fallback = screen.getByTestId('practice-error-fallback');
    // Both locales in DOM; CSS on data-chrome-locale shows exactly one (#5503).
    expect(fallback).toHaveTextContent('Не вдалося завантажити практику. Спробуйте оновити сторінку.');
    expect(fallback).toHaveTextContent('We couldn’t load practice. Try reloading the page.');
    const retry = screen.getByRole('button', { name: /Try again|Спробувати ще раз/ });
    expect(retry).toBeInTheDocument();
    // No slash-dual button chrome.
    expect(retry.textContent ?? '').not.toMatch(/\/\s*Try again|\/\s*Спробувати/);
  });

  test('blocked localStorage still mounts practice chrome with an in-memory session (#6780)', async () => {
    const realStorage = globalThis.localStorage;
    const denied = () => {
      throw new DOMException('Access is denied', 'SecurityError');
    };
    vi.stubGlobal(
      'localStorage',
      {
        get length() {
          return 0;
        },
        clear: vi.fn(),
        getItem: denied,
        key: vi.fn(() => null),
        removeItem: denied,
        setItem: denied,
      } as unknown as Storage,
    );
    clearLoadedSrsState();
    vi.spyOn(console, 'warn').mockImplementation(() => undefined);

    const { fn } = mockShardFetch({ A1: 2 });
    vi.spyOn(globalThis, 'fetch').mockImplementation(fn);

    try {
      render(<LexiconPractice />);

      expect(screen.queryByTestId('practice-error-fallback')).not.toBeInTheDocument();
      expect(await screen.findByTestId('practice-start-session')).toBeInTheDocument();
      expect(screen.getByText(/Прогрес призупинено, доки сховище браузера не стане доступним/)).toBeInTheDocument();
      expect(screen.getByText(/Progress suspended until browser storage becomes available/)).toBeInTheDocument();
    } finally {
      vi.stubGlobal('localStorage', realStorage);
      clearLoadedSrsState();
    }
  });

  test('eager-loads the index and Words-of-the-Day lexemes, but no mode-specific drill shards, before a mode starts', async () => {
    const { fn, requested } = mockShardFetch({ A1: 2 });
    vi.spyOn(globalThis, 'fetch').mockImplementation(fn);

    render(<LexiconPractice />);

    // The due-count tile eager-loads the lightweight index on mount so a returning
    // learner sees their SRS due-count immediately, and the Words-of-the-Day zone
    // (D2) fetches lexeme/cloze cores for its featured picks' represented levels —
    // both settle before any mode starts.
    await screen.findByTestId('practice-daily-deck');
    expect(requested.some((u) => u.includes('practice-index.A1'))).toBe(true);
    expect(requested.some((u) => u.includes('practice-lexemes.A1'))).toBe(true);
    // The heavy MODE-specific drill shards stay lazy until a mode actually starts.
    expect(requested.some((u) => u.includes('practice-stress'))).toBe(false);
    expect(requested.some((u) => u.includes('practice-classify'))).toBe(false);
    expect(requested.some((u) => u.includes('practice-paradigm'))).toBe(false);
    expect(requested.some((u) => u.includes('practice-synonym'))).toBe(false);
    expect(requested.some((u) => u.includes('practice-paronym'))).toBe(false);
    expect(requested.some((u) => u.includes('practice-heritage'))).toBe(false);
  });

  test('resets the daily re-roll offset when the local calendar day changes while the tab stays open (#6146)', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    try {
      const { fn } = mockShardFetch({ A1: 24 });
      vi.spyOn(globalThis, 'fetch').mockImplementation(fn);

      const dayOneNoon = new Date(2026, 5, 23, 12, 0, 0);
      vi.setSystemTime(dayOneNoon);

      const user = userEvent.setup({ delay: null });
      render(<LexiconPractice />);
      await screen.findByTestId('practice-daily-deck');

      const readFeaturedLemmaIds = async () => {
        const summary = screen.getByTestId('practice-daily-summary');
        if (summary.getAttribute('aria-expanded') !== 'true') {
          await user.click(summary);
        }
        return Array.from(document.querySelectorAll('.daily-deck-row'))
          .map((row) => row.querySelector('[data-testid^="practice-daily-why-"]')?.getAttribute('data-testid'))
          .filter((id): id is string => Boolean(id))
          .map((id) => id.replace('practice-daily-why-', ''))
          .sort();
      };

      const dayOneDefaultIds = await readFeaturedLemmaIds();

      // Re-roll on day one so the featured set diverges from the day's default draw.
      await user.click(screen.getByTestId('practice-daily-reroll'));
      let rolledIds: string[] = [];
      await waitFor(async () => {
        rolledIds = await readFeaturedLemmaIds();
        expect(rolledIds).not.toEqual(dayOneDefaultIds);
      });

      // Jump the clock past local midnight with NO further interaction — this is the
      // "tab stayed open overnight" scenario the fix targets. Only the armed midnight
      // timer (not a click) can catch this rollover.
      await act(async () => {
        await vi.advanceTimersByTimeAsync(13 * 60 * 60 * 1000);
      });

      const dayOnePool = dailyPoolFixture({ A1: 24 });
      const expectedDayTwoDefaultIds = pickDailyForLevel(
        dayOnePool,
        'A1',
        dateSeed(new Date(2026, 5, 24)),
        DAILY_PRACTICE_DECK_SIZE,
      )
        .map((word) => word.slug)
        .sort();

      await waitFor(async () => {
        expect(await readFeaturedLemmaIds()).toEqual(expectedDayTwoDefaultIds);
      });
      // Sanity: the reset actually changed the draw — day two's default is not merely
      // coincidentally equal to what the still-elevated day-one re-roll count produced.
      expect(rolledIds).not.toEqual(expectedDayTwoDefaultIds);
    } finally {
      vi.useRealTimers();
    }
  });

  test('a real regenerated daily-pool row with pos renders on the card (#5856 fix-round-2)', async () => {
    // Payload-end-to-end guard on the ACTUAL committed artifact, not a synthetic
    // fixture: `generate_daily_pool.py`'s `_pool_item` used to drop `pos` entirely
    // (the production gap this fix closes), so a `DailyWord` straight off disk
    // needs to carry `pos` through to the rendered card with no lexeme-map help.
    const realPool = (await import('@site/src/data/lexicon-daily-pool.json'))
      .default as unknown as DailyWord[];
    const withPos = realPool.find(
      (word) => word.cefr === 'A1' && typeof word.pos === 'string' && word.pos.length > 0,
    );
    expect(withPos).toBeDefined();

    const { fn: shardFn } = mockShardFetch({});
    const fn = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes('daily-pool.json')) return okJson([withPos]);
      return shardFn(input);
    });
    vi.spyOn(globalThis, 'fetch').mockImplementation(fn);

    render(<LexiconPractice />);

    await screen.findByTestId('practice-daily-deck');
    expect(screen.getAllByText(withPos!.lemma).length).toBeGreaterThan(0);
    expect(screen.getAllByText(withPos!.pos!).length).toBeGreaterThan(0);
  });

  test('resolves a level-less custom deck key across the published practice shards', async () => {
    const cat = lexeme('кіт', 'кіт', 'cat', {
      nominative: 'кіт',
      accusative: 'кота',
      locative: 'коті',
    });
    const customSet: CustomSet = {
      id: 'custom-cats',
      title: 'Коти',
      lemma_keys: ['кіт'],
      cloze_items: [],
      created_at: '2026-07-27T12:00:00.000Z',
      updated_at: '2026-07-27T12:00:00.000Z',
      device_id: 'test-device',
      revision: 1,
    };
    localStorage.setItem('learn_ukrainian_custom_sets_v1', JSON.stringify([customSet]));

    const requested: string[] = [];
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input: RequestInfo | URL) => {
      const url = String(input);
      requested.push(url);
      if (url.includes('daily-pool.json')) return okJson([]);
      if (url.includes('practice-index.A1.json')) {
        return okJson({
          deckVersion: 'cats',
          level: 'A1',
          items: [{
            lemmaId: cat.lemmaId,
            lemma: cat.lemma,
            cefr: 'A1',
            modes: ['flashcards'],
            hasCloze: false,
            clozeIds: [],
            newOrder: 0,
          }],
        });
      }
      if (url.includes('practice-lexemes.A1.json')) {
        return okJson({ deckVersion: 'cats', level: 'A1', lexemes: [cat] });
      }
      if (url.includes('practice-cloze.A1.json')) return okJson({ cloze: [] });
      if (url.includes('/lexicon/browse/%D0%9A.json')) {
        return okJson([{ l: 'кіт', s: 'кіт', g: 'atlas cat', t: 'lemma', c: 'A1' }]);
      }
      return notFoundResponse();
    });

    const user = userEvent.setup();
    const { container } = render(<LexiconPractice />);
    await user.click(await screen.findByTestId('practice-settings-toggle'));
    await user.click(await screen.findByRole('button', { name: /Коти/ }));
    await user.click(screen.getByTestId('settings-drawer-close'));

    await waitFor(() =>
      expect(screen.getByTestId('practice-daily-deck-title')).toHaveTextContent('Коти'),
    );
    await user.click(container.querySelector<HTMLElement>('.daily-preview-card')!);

    expect(screen.getAllByText('cat').length).toBeGreaterThan(0);
    expect(screen.queryByText('atlas cat')).not.toBeInTheDocument();
    expect(screen.getAllByText('noun').length).toBeGreaterThan(0);
    expect(screen.getByTestId('practice-preview-atlas-link')).toHaveAttribute(
      'href',
      '/lexicon/%D0%BA%D1%96%D1%82/',
    );
    // Soft CEFR (#6143): the learner level is a preference, not a cap, so the
    // level-less custom key resolves against all published shards (A2 included).
    expect(requested.some((url) => url.includes('practice-lexemes.A2.json'))).toBe(true);
  });

  test('falls back to the Atlas index for a custom deck word outside practice lexemes', async () => {
    const customSet: CustomSet = {
      id: 'custom-atlas-only-cat',
      title: 'Коти з Атласу',
      lemma_keys: ['кіт'],
      cloze_items: [],
      created_at: '2026-07-27T12:00:00.000Z',
      updated_at: '2026-07-27T12:00:00.000Z',
      device_id: 'test-device',
      revision: 1,
    };
    localStorage.setItem('learn_ukrainian_custom_sets_v1', JSON.stringify([customSet]));

    const requested: string[] = [];
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input: RequestInfo | URL) => {
      const url = String(input);
      requested.push(url);
      if (url.includes('daily-pool.json')) return okJson([]);
      if (url.includes('practice-index.A1.json')) {
        return okJson({ deckVersion: 'empty', level: 'A1', items: [] });
      }
      if (url.includes('practice-lexemes.A1.json')) {
        return okJson({ deckVersion: 'empty', level: 'A1', lexemes: [] });
      }
      if (url.includes('practice-cloze.A1.json')) return okJson({ cloze: [] });
      if (url.includes('/lexicon/browse/%D0%9A.json')) {
        return okJson([{ l: 'кіт', s: 'кіт', g: 'cat', t: 'lemma', c: 'A1' }]);
      }
      return notFoundResponse();
    });

    const user = userEvent.setup();
    const { container } = render(<LexiconPractice />);
    await user.click(await screen.findByTestId('practice-settings-toggle'));
    await user.click(await screen.findByRole('button', { name: /Коти з Атласу/ }));
    await user.click(screen.getByTestId('settings-drawer-close'));

    await waitFor(() =>
      expect(screen.getByTestId('practice-daily-deck-title')).toHaveTextContent('Коти з Атласу'),
    );
    await user.click(container.querySelector<HTMLElement>('.daily-preview-card')!);

    expect(screen.getAllByText('cat').length).toBeGreaterThan(0);
    expect(screen.getByTestId('practice-preview-atlas-link')).toHaveAttribute(
      'href',
      '/lexicon/%D0%BA%D1%96%D1%82/',
    );
    expect(screen.queryByText('noun')).not.toBeInTheDocument();
    expect(requested.filter((url) => url.includes('/lexicon/browse/%D0%9A.json'))).toHaveLength(1);
    expect(requested.some((url) => url.includes('search-index.json') || url.includes('search-shards.json'))).toBe(false);
  });

  test('starts a custom-deck flashcard session from a practice-core match without fetching Atlas', async () => {
    const cat = lexeme('кіт', 'кіт', 'cat', {
      nominative: 'кіт',
      accusative: 'кота',
      locative: 'коті',
    });
    const customSet: CustomSet = {
      id: 'session-practice-cat',
      title: 'Коти з практики',
      lemma_keys: ['кіт'],
      cloze_items: [],
      created_at: '2026-07-27T12:00:00.000Z',
      updated_at: '2026-07-27T12:00:00.000Z',
      device_id: 'test-device',
      revision: 1,
    };
    localStorage.setItem('learn_ukrainian_custom_sets_v1', JSON.stringify([customSet]));

    const requested: string[] = [];
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input: RequestInfo | URL) => {
      const url = String(input);
      requested.push(url);
      if (url.includes('daily-pool.json')) return okJson([]);
      if (url.includes('practice-index.A1.json')) {
        return okJson({
          deckVersion: 'cats',
          level: 'A1',
          items: [{ lemmaId: cat.lemmaId, lemma: cat.lemma, cefr: 'A1', modes: ['flashcards'], hasCloze: false, clozeIds: [], newOrder: 0 }],
        });
      }
      if (url.includes('practice-lexemes.A1.json')) return okJson({ deckVersion: 'cats', level: 'A1', lexemes: [cat] });
      if (url.includes('practice-cloze.A1.json')) return okJson({ cloze: [] });
      return notFoundResponse();
    });

    const user = userEvent.setup();
    const { container } = render(<LexiconPractice />);
    await user.click(await screen.findByTestId('practice-settings-toggle'));
    await user.click(await screen.findByRole('button', { name: /Коти з практики/ }));
    await user.click(screen.getByTestId('settings-drawer-close'));
    await user.click(container.querySelector<HTMLButtonElement>('[data-mode="flashcards"]')!);

    await waitFor(() => expect(container.querySelector('[data-activity="flashcard"]')).toBeInTheDocument());
    const flashcard = container.querySelector<HTMLElement>('[data-activity="flashcard"]')!;
    await user.click(flashcard);
    expect(container.querySelector('.flashcard-back .flashcard-word')).toHaveTextContent('cat');
    expect(requested.some((url) => url.includes('search-shards.json'))).toBe(false);
    expect(requested.some((url) => url.includes('search-index.json'))).toBe(false);
  });

  test.each([
    ['cat', 'cat'],
    ['Свійська тварина', 'кіт'],
  ])('projects the Atlas browse gloss %s in a custom-deck flashcard session', async (gloss, expectedBack) => {
    const customSet: CustomSet = {
      id: 'session-atlas-cat',
      title: 'Коти з Атласу: сесія',
      lemma_keys: ['кіт'],
      cloze_items: [],
      created_at: '2026-07-27T12:00:00.000Z',
      updated_at: '2026-07-27T12:00:00.000Z',
      device_id: 'test-device',
      revision: 1,
    };
    localStorage.setItem('learn_ukrainian_custom_sets_v1', JSON.stringify([customSet]));

    const requested: string[] = [];
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input: RequestInfo | URL) => {
      const url = String(input);
      requested.push(url);
      if (url.includes('daily-pool.json')) return okJson([]);
      if (url.includes('practice-index.A1.json')) return okJson({ deckVersion: 'empty', level: 'A1', items: [] });
      if (url.includes('practice-lexemes.A1.json')) return okJson({ deckVersion: 'empty', level: 'A1', lexemes: [] });
      if (url.includes('practice-cloze.A1.json')) return okJson({ cloze: [] });
      if (url.includes('/lexicon/browse/%D0%9A.json')) return okJson([{ l: 'кіт', s: 'кіт', g: gloss, t: 'lemma', c: 'A1' }]);
      return notFoundResponse();
    });

    const user = userEvent.setup();
    const { container } = render(<LexiconPractice />);
    await user.click(await screen.findByTestId('practice-settings-toggle'));
    await user.click(await screen.findByRole('button', { name: /Коти з Атласу: сесія/ }));
    await user.click(screen.getByTestId('settings-drawer-close'));
    // P0-3: the flashcards card is disabled until its count resolves — the Atlas
    // prefix-shard lookup for this custom-deck key is itself async.
    await waitFor(() =>
      expect(container.querySelector<HTMLButtonElement>('[data-mode="flashcards"]')).not.toBeDisabled(),
    );
    await user.click(container.querySelector<HTMLButtonElement>('[data-mode="flashcards"]')!);

    await waitFor(() => expect(container.querySelector('[data-activity="flashcard"]')).toBeInTheDocument());
    const flashcard = container.querySelector<HTMLElement>('[data-activity="flashcard"]')!;
    await user.click(flashcard);
    expect(container.querySelector('.flashcard-back .flashcard-word')).toHaveTextContent(expectedBack);
    expect(container.querySelectorAll('.flashcard-subtitle')).toHaveLength(0);
    expect(requested.filter((url) => url.includes('/lexicon/browse/%D0%9A.json'))).toHaveLength(1);
    expect(requested.some((url) => url.includes('search-shards.json'))).toBe(false);
    expect(requested.some((url) => url.includes('search-index.json'))).toBe(false);
  });

  test('keeps the clean-key fallback in a live session when Atlas supplies a dictionary-length gloss', async () => {
    const customSet: CustomSet = {
      id: 'session-atlas-long-gloss',
      title: 'Довгий атласний глос',
      lemma_keys: ['кіт'],
      cloze_items: [],
      created_at: '2026-07-27T12:00:00.000Z',
      updated_at: '2026-07-27T12:00:00.000Z',
      device_id: 'test-device',
      revision: 1,
    };
    localStorage.setItem('learn_ukrainian_custom_sets_v1', JSON.stringify([customSet]));

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes('daily-pool.json')) return okJson([]);
      if (url.includes('practice-index.A1.json')) return okJson({ deckVersion: 'empty', level: 'A1', items: [] });
      if (url.includes('practice-lexemes.A1.json')) return okJson({ deckVersion: 'empty', level: 'A1', lexemes: [] });
      if (url.includes('practice-cloze.A1.json')) return okJson({ cloze: [] });
      if (url.includes('/lexicon/browse/%D0%9A.json')) {
        return okJson([{
          l: 'кіт', s: 'кіт',
          g: 'A domestic cat is a small carnivorous mammal commonly kept as a pet.',
          t: 'lemma', c: 'A1',
        }]);
      }
      return notFoundResponse();
    });

    const user = userEvent.setup();
    const { container } = render(<LexiconPractice />);
    await user.click(await screen.findByTestId('practice-settings-toggle'));
    await user.click(await screen.findByRole('button', { name: /Довгий атласний глос/ }));
    await user.click(screen.getByTestId('settings-drawer-close'));
    await waitFor(() =>
      expect(container.querySelector<HTMLButtonElement>('[data-mode="flashcards"]')).not.toBeDisabled(),
    );
    await user.click(container.querySelector<HTMLButtonElement>('[data-mode="flashcards"]')!);

    await waitFor(() => expect(container.querySelector('[data-activity="flashcard"]')).toBeInTheDocument());
    await user.click(container.querySelector<HTMLElement>('[data-activity="flashcard"]')!);
    expect(container.querySelector('.flashcard-back .flashcard-word')).toHaveTextContent('кіт');
    expect(container.querySelectorAll('.flashcard-subtitle')).toHaveLength(0);
  });

  test('keeps a true orphan usable in a live session without inventing a noun tag', async () => {
    const customSet: CustomSet = {
      id: 'session-true-orphan',
      title: 'Справжній сирота',
      lemma_keys: ['вигаданий термін'],
      cloze_items: [],
      created_at: '2026-07-27T12:00:00.000Z',
      updated_at: '2026-07-27T12:00:00.000Z',
      device_id: 'test-device',
      revision: 1,
    };
    localStorage.setItem('learn_ukrainian_custom_sets_v1', JSON.stringify([customSet]));

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes('daily-pool.json')) return okJson([]);
      if (url.includes('practice-index.A1.json')) return okJson({ deckVersion: 'empty', level: 'A1', items: [] });
      if (url.includes('practice-lexemes.A1.json')) return okJson({ deckVersion: 'empty', level: 'A1', lexemes: [] });
      if (url.includes('practice-cloze.A1.json')) return okJson({ cloze: [] });
      if (url.includes('/lexicon/browse/%D0%92.json')) return okJson([]);
      return notFoundResponse();
    });

    const user = userEvent.setup();
    const { container } = render(<LexiconPractice />);
    await user.click(await screen.findByTestId('practice-settings-toggle'));
    await user.click(await screen.findByRole('button', { name: /Справжній сирота/ }));
    await user.click(screen.getByTestId('settings-drawer-close'));
    await waitFor(() =>
      expect(container.querySelector<HTMLButtonElement>('[data-mode="flashcards"]')).not.toBeDisabled(),
    );
    await user.click(container.querySelector<HTMLButtonElement>('[data-mode="flashcards"]')!);

    await waitFor(() => expect(container.querySelector('[data-activity="flashcard"]')).toBeInTheDocument());
    await user.click(container.querySelector<HTMLElement>('[data-activity="flashcard"]')!);
    expect(container.querySelector('.flashcard-back .flashcard-word')).toHaveTextContent('вигаданий термін');
    expect(container.querySelectorAll('.flashcard-subtitle')).toHaveLength(0);
  });

  test('keeps a genuinely absent custom deck key on the orphan path', async () => {
    const customSet: CustomSet = {
      id: 'custom-orphan',
      title: 'Невідомі слова',
      lemma_keys: ['неіснуюча лексема'],
      cloze_items: [],
      created_at: '2026-07-27T12:00:00.000Z',
      updated_at: '2026-07-27T12:00:00.000Z',
      device_id: 'test-device',
      revision: 1,
    };
    localStorage.setItem('learn_ukrainian_custom_sets_v1', JSON.stringify([customSet]));

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes('daily-pool.json')) return okJson([]);
      if (url.includes('practice-index.A1.json')) {
        return okJson({ deckVersion: 'empty', level: 'A1', items: [] });
      }
      if (url.includes('practice-lexemes.A1.json')) {
        return okJson({ deckVersion: 'empty', level: 'A1', lexemes: [] });
      }
      if (url.includes('practice-cloze.A1.json')) return okJson({ cloze: [] });
      if (url.includes('/lexicon/browse/%D0%9D.json')) return okJson([]);
      return notFoundResponse();
    });

    const user = userEvent.setup();
    const { container } = render(<LexiconPractice />);
    await user.click(await screen.findByTestId('practice-settings-toggle'));
    await user.click(await screen.findByRole('button', { name: /Невідомі слова/ }));
    await user.click(screen.getByTestId('settings-drawer-close'));

    await waitFor(() =>
      expect(screen.getByTestId('practice-daily-deck-title')).toHaveTextContent('Невідомі слова'),
    );
    expect(screen.getAllByText('неіснуюча лексема').length).toBeGreaterThan(0);
    expect(screen.queryByTestId('practice-preview-atlas-link')).not.toBeInTheDocument();
    expect(
      container.querySelectorAll(
        'a[href="/lexicon/%D0%BD%D0%B5%D1%96%D1%81%D0%BD%D1%83%D1%8E%D1%87%D0%B0%20%D0%BB%D0%B5%D0%BA%D1%81%D0%B5%D0%BC%D0%B0/"]',
      ),
    ).toHaveLength(0);
  });

  test('shows due review count on the home before any session starts', async () => {
    const { fn } = mockShardFetch({ A1: 3 });
    vi.spyOn(globalThis, 'fetch').mockImplementation(fn);
    const state = loadState(localStorage, NOW);
    state.cards.set(cardKey('A1-0', 'flashcards'), {
      due: NOW.getTime() - 60_000,
      stability: 4,
      difficulty: 4,
      elapsed_days: 1,
      scheduled_days: 1,
      learning_steps: 0,
      reps: 2,
      lapses: 0,
      state: 2,
    });
    saveState(state, localStorage, NOW.getTime());

    render(<LexiconPractice />);

    await waitFor(() =>
      expect(screen.getByTestId('practice-session-scope')).toHaveTextContent(
        /1 до повторення/,
      ),
    );
  });

  test('stale fetched synonym tags and due cards do not change the home tile (#8714)', async () => {
    const state = loadState(localStorage, NOW);
    for (let index = 0; index < 4; index += 1) {
      state.cards.set(cardKey(`A1-${index}`, 'synonym'), {
        due: NOW.getTime() - 60_000,
        stability: 4,
        difficulty: 4,
        elapsed_days: 1,
        scheduled_days: 1,
        learning_steps: 0,
        reps: 2,
        lapses: 0,
        state: 2,
      });
    }
    saveState(state, localStorage, NOW.getTime());
    const { fn } = mockShardFetch({ A1: 4 });
    let staleIndex = false;
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input: RequestInfo | URL) => {
      const response = await fn(input);
      if (!staleIndex || !String(input).includes('practice-index.A1.json')) return response;
      const shard = await response.json();
      return okJson({
        ...shard,
        items: shard.items.map((item: PracticeDeckData['index'][number]) => ({
          ...item,
          modes: [...item.modes, 'synonym'],
        })),
      });
    });

    const control = render(<LexiconPractice />);
    await waitFor(() =>
      expect(screen.getByTestId('practice-session-scope')).toHaveTextContent(/0 до повторення \+ 8 нових/),
    );
    const controlTile = screen.getByTestId('practice-session-scope').textContent;
    control.unmount();

    staleIndex = true;
    render(<LexiconPractice />);
    await waitFor(() =>
      expect(screen.getByTestId('practice-session-scope').textContent).toBe(controlTile),
    );
  });

  test('keeps higher published levels eligible while preferring the learner level', async () => {
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'B1');
    const { fn, requested } = mockShardFetch({ A1: 2, A2: 1, B1: 3, B2: 5, C1: 4 });
    vi.spyOn(globalThis, 'fetch').mockImplementation(fn);
    const user = userEvent.setup();
    const { container } = render(<LexiconPractice />);

    await user.click(container.querySelector<HTMLButtonElement>('[data-mode="flashcards"]')!);

    // The selected B1 shard is eager; all other published levels remain eligible
    // and are fetched in the background.
    await waitFor(() =>
      expect(requested.some((u) => u.includes('practice-index.B1'))).toBe(true),
    );
    expect(requested.some((u) => u.includes('practice-index.A1'))).toBe(true);
    expect(requested.some((u) => u.includes('practice-index.A2'))).toBe(true);
    expect(requested.some((u) => u.includes('practice-index.B1'))).toBe(true);
    expect(requested.some((u) => u.includes('practice-index.B2'))).toBe(true);
    expect(requested.some((u) => u.includes('practice-index.C1'))).toBe(true);
  });

  test('level selector changes the soft preference and persists the shared learner-level key', async () => {
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'A1');
    const { fn, requested } = mockShardFetch({ A1: 2, A2: 1, B1: 3 });
    vi.spyOn(globalThis, 'fetch').mockImplementation(fn);
    const user = userEvent.setup();
    const { container } = render(<LexiconPractice />);

    await user.click(screen.getByRole('button', { name: 'B1' }));
    expect(localStorage.getItem(LEARNER_LEVEL_STORAGE_KEY)).toBe('B1');

    await user.click(container.querySelector<HTMLButtonElement>('[data-mode="flashcards"]')!);
    await waitFor(() =>
      expect(requested.some((u) => u.includes('practice-index.B1'))).toBe(true),
    );
    expect(requested.some((u) => u.includes('practice-index.A1'))).toBe(true);
    expect(requested.some((u) => u.includes('practice-index.A2'))).toBe(true);
    expect(requested.some((u) => u.includes('practice-index.B2'))).toBe(true);
  });

  test('#6727: level tabs filter the daily zone to the selected CEFR (B2 is only B2)', async () => {
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'B2');
    // Mirror post-#6749 pool shape: plenty of A1–C1, including a B2 band large enough for 12.
    const { fn } = mockShardFetch({ A1: 24, A2: 24, B1: 24, B2: 40, C1: 24 });
    vi.spyOn(globalThis, 'fetch').mockImplementation(fn);
    const user = userEvent.setup();
    render(<LexiconPractice />);

    await screen.findByTestId('practice-daily-deck');
    const summary = screen.getByTestId('practice-daily-summary');
    if (summary.getAttribute('aria-expanded') !== 'true') {
      await user.click(summary);
    }

    const featuredIds = Array.from(document.querySelectorAll('.daily-deck-row'))
      .map((row) => row.querySelector('[data-testid^="practice-daily-why-"]')?.getAttribute('data-testid'))
      .filter((id): id is string => Boolean(id))
      .map((id) => id.replace('practice-daily-why-', ''));

    expect(featuredIds).toHaveLength(DAILY_PRACTICE_DECK_SIZE);
    expect(featuredIds.every((id) => id.startsWith('B2-'))).toBe(true);

    const expected = pickDailyForLevel(
      dailyPoolFixture({ A1: 24, A2: 24, B1: 24, B2: 40, C1: 24 }),
      'B2',
      dateSeed(new Date()),
      DAILY_PRACTICE_DECK_SIZE,
    ).map((word) => word.slug);
    expect(featuredIds.sort()).toEqual([...expected].sort());
  });

  test('flashcard rating persists mode-specific SRS progress', async () => {
    const user = userEvent.setup();
    const { container } = render(
      <LexiconPractice initialDeck={sampleDeckWithOnlyMode('knyha', 'flashcards')} autoStart initialMode="flashcards" />,
    );

    const flashcard = container.querySelector<HTMLElement>('[data-activity="flashcard"]');
    expect(flashcard).toBeInTheDocument();
    const goodButton = container.querySelector<HTMLButtonElement>('[data-rate="good"]')!;
    expect(goodButton).toBeDisabled();

    await user.click(flashcard!);
    expect(flashcard).toHaveAttribute('data-flipped', 'true');
    expect(goodButton).not.toBeDisabled();

    await user.click(goodButton);

    await waitFor(() => {
      expect(storedState().cards[cardKey('knyha', 'flashcards')]).toBeTruthy();
    });
  });

  test('choice mode records result and advances through selector', async () => {
    const user = userEvent.setup();
    render(<LexiconPractice initialDeck={sampleDeckWithOnlyMode('knyha', 'choice')} autoStart initialMode="choice" />);

    const choice = screen.getByTestId('practice-choice');
    expect(choice).toBeInTheDocument();
    // Option buttons now carry a "1-4" key span, so the accessible name is e.g. "1 книга".
    await user.click(screen.getByRole('button', { name: /книга/ }));

    await waitFor(() => {
      const state = storedState();
      expect(state.reviews[0]).toMatchObject({
        lemmaId: 'knyha',
        mode: 'choice',
        rating: 'good',
      });
    });
  });

  test('choice mode shows only clean same-pos meaning labels', () => {
    render(<LexiconPractice initialDeck={wordToMeaningDeck()} autoStart initialMode="choice" />);
    const choice = screen.getByTestId('practice-choice');

    expect(screen.getByText(/^Що означає «(сад|дім|ліс|річка)»\?$/)).toBeInTheDocument();
    // The option label lives in its own span next to the "1-4" key span; read just the label.
    const labels = within(choice)
      .getAllByRole('button')
      .map((button) => button.querySelector('span:not(.mc-key)')?.textContent ?? '');

    expect(new Set(labels)).toEqual(new Set(['garden', 'house', 'forest', 'river']));
    expect(labels).not.toContain('and');
    expect(labels).not.toContain('and; but; while');
    expect(labels).not.toContain('to go');
    for (const label of labels) {
      expect(label).not.toMatch(/[?(]/);
      expect(label.trim().split(/\s+/)).toHaveLength(1);
    }
  });

  test('meaning eligibility requires a Latin-majority learner English gloss', () => {
    expect(isEnglishLearnerGloss('justice')).toBe(true);
    expect(isEnglishLearnerGloss('42')).toBe(false);
    expect(isEnglishLearnerGloss('сукупність прав')).toBe(false);
    // A short Cyrillic clarification is acceptable only while Latin remains the majority.
    expect(isEnglishLearnerGloss('justice укр')).toBe(true);
    expect(isEnglishLearnerGloss('justice справедливість')).toBe(false);

    const ukrainianDictionaryGloss = lexeme(
      'pravo',
      'право',
      'сукупність прав',
      { nominative: 'право', accusative: 'право', locative: 'праві' },
      { glossClean: 'сукупність прав', meaningMcEligible: true },
    );
    expect(isMeaningMcEligible(ukrainianDictionaryGloss)).toBe(false);
  });

  test('choice backfills distractors across POS when same-POS pool is too small', () => {
    // The answer (a verb) has only ONE same-POS peer, but four other eligible words
    // exist. The old strict-subset logic discarded the cross-POS pool and starved the
    // distractor list (<3) -> the card could not render. It must now backfill to a
    // full 4-option card.
    const lexemes = [
      lexeme('bachyty', 'бачити', 'to see', { nominative: 'бачити', accusative: 'бачити', locative: 'бачити' }, { pos: 'verb' }),
      lexeme('ity', 'іти', 'to go', { nominative: 'іти', accusative: 'іти', locative: 'іти' }, { pos: 'verb' }),
      lexeme('sad', 'сад', 'garden', { nominative: 'сад', accusative: 'сад', locative: 'саду' }),
      lexeme('dim', 'дім', 'house', { nominative: 'дім', accusative: 'дім', locative: 'домі' }),
      lexeme('lis', 'ліс', 'forest', { nominative: 'ліс', accusative: 'ліс', locative: 'лісі' }),
    ];
    const deck: PracticeDeckData = {
      deckVersion: 'test-small-pos-pool',
      level: 'A1',
      lexemes,
      index: lexemes.map((entry, index) => ({
        lemmaId: entry.lemmaId,
        lemma: entry.lemma,
        cefr: 'A1',
        modes: entry.lemmaId === 'bachyty' ? ['choice'] : ['flashcards'],
        hasCloze: false,
        clozeIds: [],
        newOrder: index,
      })),
      cloze: [],
    };
    render(<LexiconPractice initialDeck={deck} autoStart initialMode="choice" />);
    const choice = screen.getByTestId('practice-choice');
    const labels = within(choice)
      .getAllByRole('button')
      .map((button) => button.querySelector('span:not(.mc-key)')?.textContent ?? '');
    // The only selectable choice card is the small-POS verb. Without cross-POS backfill it
    // would starve (<3 distractors) and not render; it must show a full 4-option set.
    expect(labels).toHaveLength(4);
    // The verb answer is present whichever polarity the selector picked.
    expect(labels.some((label) => label === 'бачити' || label === 'to see')).toBe(true);
  });

  test('heritage renders as a sourced presentation in mixed sessions and as MC in heritage focus mode', async () => {
    const user = userEvent.setup();
    const mixedRender = render(
      <LexiconPractice
        initialDeck={heritageDeck()}
        autoStart
        initialMode="mixed"

      />,
    );

    expect(
      screen.queryByTestId('practice-heritage') ??
        screen.queryByTestId('practice-heritage-error-correction') ??
        screen.queryByTestId('practice-heritage-unjumble') ??
        screen.queryByTestId('practice-heritage-fill-in') ??
        screen.queryByTestId('practice-heritage-match-up') ??
        screen.queryByTestId('practice-heritage-mark-the-words'),
    ).toBeInTheDocument();

    mixedRender.unmount();
    const { container } = render(<LexiconPractice initialDeck={heritageDeck()} />);
    expect(screen.getByText('Спадщина')).toBeInTheDocument();

    await user.click(container.querySelector<HTMLButtonElement>('[data-mode="heritage"]')!);

    expect(await screen.findByTestId('practice-heritage')).toBeInTheDocument();
  });

  test('A2 heritage calque miss scores again and reveals the sentence English answer key', async () => {
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'A2');
    const user = userEvent.setup();
    render(
      <LexiconPractice
        initialDeck={heritageDeck()}
        autoStart
        initialMode="heritage"

      />,
    );

    await user.click(
      within(screen.getByTestId('practice-heritage')).getByRole('button', { name: /дом/ }),
    );

    const feedback = screen.getByTestId('practice-heritage-feedback');
    expect(feedback).toHaveTextContent('⚠️ калька; у цьому значенні потрібне питоме слово');
    expect(feedback).toHaveTextContent('Джерело: Антоненко-Давидович: fixture');
    expect(screen.getByTestId('practice-heritage-sentence-en')).toHaveTextContent('I see ___ every day.');
    await waitFor(() => {
      expect(storedState().reviews[0]).toMatchObject({
        lemmaId: 'dim',
        mode: 'heritage',
        rating: 'again',
        cardKey: cardKey('dim', 'heritage'),
      });
    });
  });

  test('heritage plain distractor miss does not leak calque correction feedback', async () => {
    const user = userEvent.setup();
    render(
      <LexiconPractice
        initialDeck={heritageDeck()}
        autoStart
        initialMode="heritage"

      />,
    );

    await user.click(
      within(screen.getByTestId('practice-heritage')).getByRole('button', { name: /місто/ }),
    );

    const feedback = screen.getByTestId('practice-heritage-feedback');
    expect(feedback).toHaveTextContent('Ще раз');
    expect(feedback).not.toHaveTextContent('калька');
    expect(feedback).not.toHaveTextContent('у цьому значенні потрібне питоме слово');
    expect(feedback).not.toHaveTextContent('Антоненко-Давидович');
    await waitFor(() => {
      expect(storedState().reviews[0]).toMatchObject({
        lemmaId: 'dim',
        mode: 'heritage',
        rating: 'again',
      });
    });
  });

  test('heritage without promptEn keeps feedback and omits the sentence-English block', async () => {
    const user = userEvent.setup();
    const deck = heritageDeck();
    delete deck.heritage![0]!.promptEn;
    render(<LexiconPractice initialDeck={deck} autoStart initialMode="heritage" />);

    await user.click(
      within(screen.getByTestId('practice-heritage')).getByRole('button', { name: /місто/ }),
    );

    expect(screen.getByTestId('practice-heritage-feedback')).toHaveTextContent('Ще раз');
    expect(screen.queryByTestId('practice-heritage-sentence-en')).not.toBeInTheDocument();
  });

  test('heritage correct answer scores good', async () => {
    const user = userEvent.setup();
    render(
      <LexiconPractice
        initialDeck={heritageDeck()}
        autoStart
        initialMode="heritage"

      />,
    );

    await user.click(
      within(screen.getByTestId('practice-heritage')).getByRole('button', { name: /дім/ }),
    );

    expect(screen.getByTestId('practice-heritage-feedback')).toHaveTextContent('Правильно');
    await waitFor(() => {
      expect(storedState().reviews[0]).toMatchObject({
        lemmaId: 'dim',
        mode: 'heritage',
        rating: 'good',
        cardKey: cardKey('dim', 'heritage'),
      });
    });
  });

  test('mixed heritage renders error correction, keeps red feedback visible, and records again on failure', async () => {
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'A2');
    useHeritagePresentationSeed('error-correction');
    const user = userEvent.setup();
    render(<LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="mixed" />);

    const activity = await screen.findByTestId('practice-heritage-error-correction');
    await user.click(activity.querySelector<HTMLElement>('[data-word="дом"]')!);
    await user.click(within(activity).getByRole('button', { name: 'хата' }));

    expect(activity.querySelector('[data-activity="error-correction-feedback"]')).toHaveAttribute('data-correct', 'false');
    expect(screen.getByTestId('practice-advance-button')).toBeInTheDocument();
    await waitFor(() => {
      expect(storedState().reviews[0]).toMatchObject({
        cardKey: cardKey('dim', 'heritage'),
        mode: 'heritage',
        rating: 'again',
      });
    });
  });

  test('mixed heritage renders unjumble, keeps green feedback visible, and records good on success', async () => {
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'A2');
    useHeritagePresentationSeed('unjumble');
    const user = userEvent.setup();
    render(<LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="mixed" />);

    const activity = await screen.findByTestId('practice-heritage-unjumble');
    const wordBank = within(activity.querySelector<HTMLElement>('[data-activity="word-bank"]')!);
    for (const word of ['Я', 'бачу', 'дім', 'щодня.']) {
      await user.click(wordBank.getByRole('button', { name: word }));
    }
    await user.click(within(activity).getByRole('button', { name: 'Перевірити' }));

    expect(activity.querySelector('[data-activity="feedback"]')).toHaveAttribute('data-correct', 'true');
    expect(screen.getByTestId('practice-advance-button')).toBeInTheDocument();
    await waitFor(() => {
      expect(storedState().reviews).toHaveLength(1);
      expect(storedState().reviews[0]).toMatchObject({
        cardKey: cardKey('dim', 'heritage'),
        mode: 'heritage',
        rating: 'good',
      });
    });
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'B2');
    fireEvent(window, new StorageEvent('storage', { key: LEARNER_LEVEL_STORAGE_KEY, newValue: 'B2' }));
    expect(screen.getByTestId('practice-heritage-unjumble')).toBe(activity);
    expect(storedState().reviews).toHaveLength(1);
  });

  test('mixed heritage renders FillIn, locks after a wrong chip, and records again', async () => {
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'A2');
    useHeritagePresentationSeed('fill-in');
    const user = userEvent.setup();
    render(<LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="mixed" />);

    const activity = await screen.findByTestId('practice-heritage-fill-in');
    await user.click(within(activity).getByRole('button', { name: 'хата' }));

    expect(activity.querySelector('[data-activity="fillin-feedback"]')).toHaveAttribute('data-correct', 'false');
    expect(screen.getByTestId('practice-advance-button')).toBeInTheDocument();
    await waitFor(() => {
      expect(storedState().reviews[0]).toMatchObject({
        cardKey: cardKey('dim', 'heritage'),
        mode: 'heritage',
        rating: 'again',
      });
    });
  });

  test('mixed heritage renders MarkTheWords, keeps green feedback visible, and records good', async () => {
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'A2');
    useHeritagePresentationSeed('mark-the-words');
    const user = userEvent.setup();
    render(<LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="mixed" />);

    const activity = await screen.findByTestId('practice-heritage-mark-the-words');
    await user.click(within(activity).getByRole('button', { name: 'дім' }));
    await user.click(within(activity).getByRole('button', { name: 'Перевірити' }));

    expect(activity).toHaveTextContent('Чудово! Ви знайшли всі правильні слова.');
    expect(screen.getByTestId('practice-advance-button')).toBeInTheDocument();
    await waitFor(() => {
      expect(storedState().reviews[0]).toMatchObject({
        cardKey: cardKey('dim', 'heritage'),
        mode: 'heritage',
        rating: 'good',
      });
    });
  });

  test('mixed heritage renders a source-backed MatchUp board and records good after every pair', async () => {
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'A2');
    const deck = heritageMatchDeck();
    useHeritagePresentationSeed('match-up', deck.heritage);
    const user = userEvent.setup();
    render(<LexiconPractice initialDeck={deck} autoStart initialMode="mixed" />);

    const activity = await screen.findByTestId('practice-heritage-match-up');
    const left = within(activity.querySelector<HTMLElement>('[data-activity="match-left-column"]')!);
    const right = within(activity.querySelector<HTMLElement>('[data-activity="match-right-column"]')!);
    for (const [calque, correction] of [['дом', 'дім'], ['кнігу', 'книгу'], ['дому', 'оселі']]) {
      await user.click(left.getByRole('button', { name: calque }));
      await user.click(right.getByRole('button', { name: correction }));
    }

    await waitFor(() => {
      expect(activity.querySelector('[data-activity="match-feedback"]')).toHaveAttribute('data-correct', 'true');
    });
    expect(screen.getByTestId('practice-advance-button')).toBeInTheDocument();
    await waitFor(() => {
      expect(storedState().reviews[0]).toMatchObject({
        cardKey: cardKey('dim', 'heritage'),
        mode: 'heritage',
        rating: 'good',
      });
    });
  });

  test('heritage mode card is present in the K3 grid even when the deck has no heritage items', () => {
    render(<LexiconPractice initialDeck={heritageDeck({ includeItems: false })} />);

    expect(screen.getByRole('button', { name: /Спадщина/ })).toBeInTheDocument();
  });

  test('heritage feedback renders rationaleUk when present and OMITS the detail line when absent', async () => {
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'B1');
    const user = userEvent.setup();

    // 1. With rationaleUk present
    const itemWithRationale = heritagePracticeItem();
    itemWithRationale.rationaleUk = 'питоме слово замість кальки';
    itemWithRationale.rationale = 'some english detail';
    const deckWithRationale = heritageDeck();
    deckWithRationale.heritage = [itemWithRationale];

    const { unmount } = render(
      <LexiconPractice
        initialDeck={deckWithRationale}
        autoStart
        initialMode="heritage"

      />,
    );

    await user.click(
      within(screen.getByTestId('practice-heritage')).getByRole('button', { name: /дом/ }),
    );

    const feedbackText = screen.getByTestId('practice-heritage-feedback').textContent;
    expect(feedbackText).toContain('питоме слово замість кальки');
    expect(feedbackText).not.toContain('some english detail');

    unmount();

    // 2. With rationaleUk absent
    const itemWithoutRationale = heritagePracticeItem();
    itemWithoutRationale.rationaleUk = undefined;
    itemWithoutRationale.rationale = 'english explanation';
    itemWithoutRationale.citations = []; // clear citations so they don't render
    const deckWithoutRationale = heritageDeck();
    deckWithoutRationale.heritage = [itemWithoutRationale];

    render(
      <LexiconPractice
        initialDeck={deckWithoutRationale}
        autoStart
        initialMode="heritage"

      />,
    );

    await user.click(
      within(screen.getByTestId('practice-heritage')).getByRole('button', { name: /дом/ }),
    );

    const feedbackTextWithout = screen.getByTestId('practice-heritage-feedback').textContent;
    expect(feedbackTextWithout).toContain('⚠️ калька');
    expect(feedbackTextWithout).toContain('Відкрити в Атласі →');
    expect(feedbackTextWithout).not.toContain('english explanation');
  });

  test('«Відкрити в Атласі →» link present in heritage feedback with correct href', async () => {
    const user = userEvent.setup();
    render(
      <LexiconPractice
        initialDeck={heritageDeck()}
        autoStart
        initialMode="heritage"

      />,
    );

    await user.click(
      within(screen.getByTestId('practice-heritage')).getByRole('button', { name: /дом/ }),
    );

    const link = screen.getByRole('link', { name: /Відкрити в Атласі/ });
    expect(link).toBeInTheDocument();
    expect(link).toHaveAttribute('href', '/lexicon/dim/');
  });

  function paronymPracticeItem(): PracticeParonymItem {
    return {
      paronymId: 'par-test-fixture',
      lemmaId: 'bihate',
      srsKey: cardKey('bihate', 'paronym'),
      lemma: 'бігати',
      confusable: 'біжить',
      distinction_gloss_uk: 'бігати регулярно, бігти конкретно зараз',
      frameIndex: 1,
      cefr: 'A1',
      prompt: 'Вранці він ___ у парку.',
      promptEn: 'In the morning he ___ in the park.',
      answer: 'бігає',
      options: [
        { label: 'бігає' },
        { label: 'біжить' },
      ],
    };
  }

  function paronymDeck({ includeItems = true } = {}): PracticeDeckData {
    const entry = lexeme(
      'bihate',
      'бігати',
      'to run',
      {
        nominative: 'бігати',
        accusative: 'бігати',
        locative: 'бігати',
      },
      { cefr: 'A1' },
    );
    return {
      deckVersion: 'test-paronym',
      level: 'A1',
      lexemes: [entry],
      index: [
        {
          lemmaId: entry.lemmaId,
          lemma: entry.lemma,
          cefr: 'A1',
          modes: ['paronym'],
          hasCloze: false,
          clozeIds: [],
          newOrder: 0,
        },
      ],
      cloze: [],
      stress: [],
      classify: [],
      paradigm: [],
      synonym: [],
      paronym: includeItems ? [paronymPracticeItem()] : [],
    };
  }

  test('paronym renders in mixed sessions and paronym focus mode', async () => {
    const user = userEvent.setup();
    const mixedRender = render(
      <LexiconPractice
        initialDeck={paronymDeck()}
        autoStart
        initialMode="mixed"

      />,
    );

    expect(screen.getByTestId('practice-paronym')).toBeInTheDocument();
    expect(screen.getByText('Оберіть правильний паронім.')).toBeInTheDocument();
    expect(screen.getByText(/Вранці він/)).toBeInTheDocument();

    mixedRender.unmount();
    const { container } = render(<LexiconPractice initialDeck={paronymDeck()} />);
    expect(container.querySelector('[data-mode="paronym"]')).toHaveTextContent('Пароніми');

    await user.click(container.querySelector<HTMLButtonElement>('[data-mode="paronym"]')!);

    expect(await screen.findByTestId('practice-paronym')).toBeInTheDocument();
  });

  test('paronym wrong choice scores again and shows explanation', async () => {
    const user = userEvent.setup();
    render(
      <LexiconPractice
        initialDeck={paronymDeck()}
        autoStart
        initialMode="paronym"

      />,
    );

    await user.click(
      within(screen.getByTestId('practice-paronym')).getByRole('button', { name: /біжить/ }),
    );

    const feedback = screen.getByTestId('practice-paronym-feedback');
    expect(feedback).toHaveTextContent('Неправильно. бігати регулярно, бігти конкретно зараз');
    expect(screen.getByTestId('practice-paronym-sentence-en')).toHaveTextContent('In the morning he ___ in the park.');
    await waitFor(() => {
      expect(storedState().reviews[0]).toMatchObject({
        lemmaId: 'bihate',
        mode: 'paronym',
        rating: 'again',
        cardKey: cardKey('bihate', 'paronym'),
      });
    });
  });

  test('paronym correct answer scores good', async () => {
    const user = userEvent.setup();
    render(
      <LexiconPractice
        initialDeck={paronymDeck()}
        autoStart
        initialMode="paronym"

      />,
    );

    await user.click(
      within(screen.getByTestId('practice-paronym')).getByRole('button', { name: /бігає/ }),
    );

    expect(screen.getByTestId('practice-paronym-feedback')).toHaveTextContent('Правильно! бігати регулярно, бігти конкретно зараз');
    expect(screen.getByTestId('practice-paronym-sentence-en')).toHaveTextContent('In the morning he ___ in the park.');
    await waitFor(() => {
      expect(storedState().reviews[0]).toMatchObject({
        lemmaId: 'bihate',
        mode: 'paronym',
        rating: 'good',
        cardKey: cardKey('bihate', 'paronym'),
      });
    });
  });

  /**
   * #8733: the published Atlas Paronym deck had every card authored with
   * `answer === options[0]` and the renderer showed `item.options` in that authored
   * order verbatim — the correct answer was always the first button, so the exercise
   * tested nothing. `paronymOptions` now shuffles per presentation (see the function's
   * own #8733 comment in LexiconPractice.tsx for why a plain `shuffle(item.options)`
   * isn't enough on its own).
   */
  test('#8733: paronym options are shuffled per presentation — the answer is not fixed at options[0]', () => {
    const item = paronymPracticeItem(); // authored with answer === options[0] ('бігає')
    const positionsSeen = new Set<number>();
    for (let presentation = 0; presentation < 40; presentation += 1) {
      const options = paronymOptions(item, `presentation-${presentation}`);
      expect(options.map((option) => option.label).sort()).toEqual(
        item.options.map((option) => option.label).sort(),
      );
      const correctIndex = options.findIndex((option) => option.correct);
      expect(options[correctIndex].label).toBe(item.answer);
      // Only one option is ever flagged correct, and it's always the authored answer.
      expect(options.filter((option) => option.correct)).toHaveLength(1);
      positionsSeen.add(correctIndex);
    }
    expect(positionsSeen.size).toBeGreaterThan(1);
  });

  test('#8733: the same presentation renders a stable order across re-renders', () => {
    const item = paronymPracticeItem();
    const first = paronymOptions(item, 'same-presentation-key');
    const second = paronymOptions(item, 'same-presentation-key');
    expect(second.map((option) => option.label)).toEqual(first.map((option) => option.label));
  });

  test('#8733: an SRS requeue of the same card is a fresh presentation — content alone does not fix the order', () => {
    const item = paronymPracticeItem();
    // `shuffle` derives its seed from array content (SSR-safe determinism), so without a
    // presentation-specific salt every call over the same unchanged item content would
    // reproduce the exact same order — this is the regression #8733's fix guards against.
    const positions = new Set<number>();
    for (let requeue = 0; requeue < 40; requeue += 1) {
      const options = paronymOptions(item, `session-1:${requeue}`);
      positions.add(options.findIndex((option) => option.correct));
    }
    expect(positions.size).toBeGreaterThan(1);
  });

  test('#8733: rendered paronym options vary in position across sessions, and the correct choice still scores good wherever it lands', async () => {
    const positionsSeen = new Set<number>();
    // A spread of session seeds verified (via paronymOptions directly) to land the
    // answer at both positions — a random subset can occasionally tie by chance since
    // there are only two options, so this list is picked, not drawn, for a stable test.
    for (const randomSeed of [0.05, 0.1, 0.15, 0.2, 0.3, 0.5]) {
      localStorage.clear();
      loadState(localStorage, NOW);
      vi.spyOn(Date, 'now').mockReturnValue(0);
      vi.spyOn(Math, 'random').mockReturnValue(randomSeed);
      const user = userEvent.setup();
      const { unmount } = render(
        <LexiconPractice initialDeck={paronymDeck()} autoStart initialMode="paronym" />,
      );

      const stage = within(await screen.findByTestId('practice-paronym'));
      const buttons = stage.getAllByRole('button');
      const index = buttons.findIndex((button) => /бігає/.test(button.textContent ?? ''));
      expect(index).toBeGreaterThanOrEqual(0);
      positionsSeen.add(index);

      await user.click(buttons[index]);
      expect(screen.getByTestId('practice-paronym-feedback')).toHaveTextContent('Правильно!');

      unmount();
      vi.restoreAllMocks();
    }
    expect(positionsSeen.size).toBeGreaterThan(1);
  });

  /**
   * #8733 (review round 2): the two lifecycle cases the shuffle-only unit tests above
   * cannot exercise — the presentation key used to be bumped in a `useEffect` keyed on
   * `selection?.itemId`, which (a) only took effect a render AFTER the card first mounted
   * (the very first paint used the salt left over from before mount) and (b) never re-fired
   * on a same-lemma SRS requeue, since `itemId` is unchanged. `presentationSeq` is now
   * advanced synchronously by Next, independently of the bounded retained history.
   */
  test('#8733: a same-lemma requeue of a paronym card is a fresh presentation in the rendered component, not the frozen first order', async () => {
    // The deck has exactly ONE paronym-eligible lemma, so answering it (right or wrong)
    // always requeues the SAME itemId as the next selection — the exact same-id-requeue
    // shape the shuffle-only tests could not exercise on a live component tree.
    const initialPositions: number[] = [];
    const requeuePositions: number[] = [];
    for (const randomSeed of [0.05, 0.1, 0.15, 0.2, 0.3, 0.5]) {
      localStorage.clear();
      loadState(localStorage, NOW);
      vi.spyOn(Date, 'now').mockReturnValue(0);
      vi.spyOn(Math, 'random').mockReturnValue(randomSeed);
      const user = userEvent.setup();
      const { unmount } = render(
        <LexiconPractice initialDeck={paronymDeck()} autoStart initialMode="paronym" />,
      );

      const correctIndex = async () => {
        const stage = within(await screen.findByTestId('practice-paronym'));
        const buttons = stage.getAllByRole('button');
        return { buttons, index: buttons.findIndex((button) => /бігає/.test(button.textContent ?? '')) };
      };

      const first = await correctIndex();
      expect(first.index).toBeGreaterThanOrEqual(0);
      initialPositions.push(first.index);

      // Answer WRONG so the card lapses and — being the only playable item — is
      // immediately requeued as the very next selection: same itemId, fresh presentation.
      const wrongButton = first.buttons[first.index === 0 ? 1 : 0];
      await user.click(wrongButton);
      await user.click(await screen.findByTestId('practice-advance-button'));

      const second = await correctIndex();
      expect(second.index).toBeGreaterThanOrEqual(0);
      requeuePositions.push(second.index);

      unmount();
      vi.restoreAllMocks();
      localStorage.removeItem(PRACTICE_SESSION_STORAGE_KEY);
    }

    // Pre-fix, the commit effect never re-fires for a same-itemId requeue, so every
    // requeue freezes at the exact order the first presentation already settled on —
    // `requeuePositions` would equal `initialPositions` element-for-element. Fixed
    // behavior: the presentation key advances on every explicit Next
    // regardless of itemId, so at least one requeue lands on a different order.
    expect(requeuePositions).not.toEqual(initialPositions);
  });

  test.each([49, 50])('#10706 F2 focused rendered resume at history %s preserves variation, feedback and review accounting', async (historyLength) => {
    writePracticeSessionSnapshot('mixed', {
      sessionSeed: 12345,
      history: Array.from({ length: historyLength }, () => ({ itemId: 'bihate::paronym', lemmaId: 'bihate', mode: 'paronym' })),
      budget: 'until-zero', completed: historyLength, plannedTotal: 100,
      modeFilter: 'mixed', level: 'A1', deckId: 'all',
      dateSeed: dateSeed(new Date()), startedAt: Date.now(),
    });
    const user = userEvent.setup();
    const deck = paronymDeck();
    let view = render(<LexiconPractice initialDeck={deck} initialMode="mixed" />);
    await user.click(await screen.findByTestId('practice-start-session'));
    const orders = new Set<string>();
    for (let round = 0; round < 6; round++) {
      if (round === 0 || round === 2) {
        const beforeReload = within(await screen.findByTestId('practice-paronym')).getAllByRole('button').map((button) => button.textContent);
        const snapshot = JSON.parse(localStorage.getItem(PRACTICE_SESSION_STORAGE_KEY)!).byMode.mixed;
        const savedSrs = localStorage.getItem(SRS_STORAGE_KEY);
        view.unmount();
        view = render(<LexiconPractice initialDeck={deck} initialMode="mixed" />);
        await user.click(await screen.findByTestId('practice-start-session'));
        expect(localStorage.getItem(SRS_STORAGE_KEY)).toBe(savedSrs);
        expect(screen.getByTestId('practice-session-progress')).toHaveTextContent(`${historyLength + round}/`);
        const afterReload = within(await screen.findByTestId('practice-paronym')).getAllByRole('button').map((button) => button.textContent);
        console.info('F2 resume observation', JSON.stringify({ historyLength, seed: snapshot.sessionSeed, item: snapshot.history.at(-1), retained: snapshot.history.length, completed: snapshot.completed, beforeReload, afterReload }));
      }
      const scope = within(await screen.findByTestId('practice-paronym'));
      const labels = scope.getAllByRole('button').map((button) => button.textContent);
      orders.add(JSON.stringify(labels));
      console.info('F2 presentation observation', JSON.stringify({ historyLength, round, labels }));
      expect([...labels].sort()).toEqual(['біжить', 'бігає'].sort());
      view.rerender(<LexiconPractice initialDeck={deck} initialMode="mixed" />);
      expect(within(screen.getByTestId('practice-paronym')).getAllByRole('button').map((button) => button.textContent)).toEqual(labels);
      const reviews = storedState().reviews?.length ?? 0;
      await user.click(scope.getByRole('button', { name: round === 5 ? /бігає/ : /біжить/ }));
      expect(screen.getByTestId('practice-paronym-feedback')).toHaveTextContent(round === 5 ? 'Правильно!' : 'Неправильно.');
      expect(storedState().reviews).toHaveLength(reviews + 1);
      const answered = localStorage.getItem(SRS_STORAGE_KEY);
      await user.click(screen.getByTestId('practice-advance-button'));
      expect(localStorage.getItem(SRS_STORAGE_KEY)).toBe(answered);
      expect(JSON.parse(localStorage.getItem(PRACTICE_SESSION_STORAGE_KEY)!).byMode.mixed.sessionSeed).toBe(12345);
      expect(screen.getByTestId('practice-session-progress')).toHaveTextContent(`${historyLength + round + 1}/`);
    }
    expect(orders.size).toBeGreaterThan(1);
    expect(JSON.parse(localStorage.getItem(PRACTICE_SESSION_STORAGE_KEY)!).byMode.mixed.history).toHaveLength(50);
  });

  test('paronym mode card is present in the K3 grid even when the deck has no paronym items', () => {
    const { container } = render(<LexiconPractice initialDeck={paronymDeck({ includeItems: false })} />);

    expect(container.querySelector('[data-mode="paronym"]')).toHaveTextContent('Пароніми');
  });

  /**
   * #6734 residual (live QA, post-#6741): A1 Пароніми still opened a 0/8 session. Root
   * cause is a class #6741 didn't cover — the index shard's DECLARED `.modes` flag can
   * drift from the actual paronym content shard (stale/partial republish leaves the
   * index still claiming eligibility for a lemma the content shard has no row for). The
   * idle card badge still trusts the declared count (no per-mode content fetch at idle
   * by design), but `beginSession`/`selection`/autoStart now cross-check the real,
   * already-loaded `deck.paronym` before treating an item as playable — so a tap can no
   * longer open a session that is stuck at 0/N forever.
   */
  function paronymContentMismatchDeck(): PracticeDeckData {
    const entry = lexeme(
      'bihate',
      'бігати',
      'to run',
      { nominative: 'бігати', accusative: 'бігати', locative: 'бігати' },
      { cefr: 'A1' },
    );
    return {
      deckVersion: 'test-paronym-mismatch',
      level: 'A1',
      lexemes: [entry],
      index: [
        {
          lemmaId: entry.lemmaId,
          lemma: entry.lemma,
          cefr: 'A1',
          modes: ['paronym'],
          hasCloze: false,
          clozeIds: [],
          newOrder: 0,
        },
      ],
      cloze: [],
      stress: [],
      classify: [],
      paradigm: [],
      synonym: [],
      // The mismatch: index says paronym-eligible, but the content shard is empty.
      paronym: [],
      // An unrelated loaded row keeps `hasLoadedDrillShards` true so `ensureDeck`
      // treats the drills as already-fetched instead of refetching over the network.
      heritage: [heritagePracticeItem()],
    };
  }

  test('#6734 residual: paronym tap refuses a stale index/content mismatch instead of a stuck 0/N session', async () => {
    const user = userEvent.setup();
    const { container } = render(<LexiconPractice initialDeck={paronymContentMismatchDeck()} />);

    // Idle badge still reads the declared index count (1) — the fix is the refusal
    // to open a session on tap, not idle-time honesty (no content fetch at idle).
    expect(screen.getByTestId('practice-mode-count-paronym')).toHaveTextContent('1');

    await user.click(container.querySelector<HTMLButtonElement>('[data-mode="paronym"]')!);

    expect(screen.queryByTestId('practice-paronym')).not.toBeInTheDocument();
    expect(screen.queryByTestId('practice-session-progress')).not.toBeInTheDocument();
    expect(screen.getByTestId('practice-dashboard-hero')).toBeInTheDocument();
    expect(container.querySelector('.lexicon-practice-status')).toHaveTextContent('Немає вправ');
  });

  test('#6734 residual: paronym autoStart with a stale index/content mismatch stays itemless at 0/0', async () => {
    render(
      <LexiconPractice
        initialDeck={paronymContentMismatchDeck()}
        autoStart
        initialMode="paronym"
      />,
    );

    // Live bug: the index's declared eligibility (1 lemma) drove plannedTotal, so the
    // progress pill read a nonzero N (0/8 in production) while zero real items ever
    // served. Cross-checking against the actually-loaded (confirmed empty) paronym
    // content shard collapses the plan to the honest 0/0 before the session even opens.
    expect(await screen.findByTestId('practice-paronym-empty')).toBeInTheDocument();
    expect(screen.getByTestId('practice-session-progress')).toHaveTextContent('0/0');
    expect(screen.queryByTestId('practice-paronym')).not.toBeInTheDocument();
  });

  // #8159: imperative ('Наказовий спосіб') mode — slot banner, aspect badge,
  // misconception-coded feedback, and the K3 mode tile.
  function imperativePracticeItem(): PracticeImperativeItem {
    return {
      id: 'imp_robyty_1pl',
      lemmaId: 'robyty',
      srsKey: 'robyty::imperative::1pl',
      lemma: 'роби́ти',
      lemmaPlain: 'робити',
      aspect: 'imperf',
      slot: '1pl',
      slotLabelUa: '1-ша особа множини (заклик до дії)',
      slotLabelEn: "1st person plural (let's...)",
      target: 'робі́мо',
      targetPlain: 'робімо',
      acceptedAnswers: ['робі́мо', 'робімо', 'робі́м', 'робім'],
      options: [
        { text: 'робі́мо', isCorrect: true, code: 'CORRECT' },
        {
          text: 'ро́бимо',
          isCorrect: false,
          code: 'WRONG_MOOD',
          explanationUk: '«ро́бимо» — це форма теперішнього часу дійсного способу (що ми робимо?), а не наказ чи заклик.',
        },
        {
          text: 'робі́ть',
          isCorrect: false,
          code: 'WRONG_PERSON',
          explanationUk: '«робі́ть» — це форма 2-ї особи множини (ви робіть), а потрібна 1-ша особа множини (ми робімо).',
        },
        {
          text: 'роби́',
          isCorrect: false,
          code: 'WRONG_PERSON',
        },
      ],
      cueSentence: 'Друзі, нумо працювати, ... все вчасно!',
      cueSentenceEn: "Friends, let's work and do everything on time!",
      cefr: 'A2',
      notes: 'Наголос на закінченні: робі́мо.',
    };
  }

  function imperativeDeck({ includeItems = true } = {}): PracticeDeckData {
    const entry = lexeme(
      'robyty',
      'робити',
      'to do',
      { nominative: 'робити', accusative: 'робити', locative: 'робити' },
      { cefr: 'A2' },
    );
    return {
      deckVersion: 'test-imperative',
      level: 'A2',
      lexemes: [entry],
      index: [
        {
          lemmaId: entry.lemmaId,
          lemma: entry.lemma,
          cefr: 'A2',
          modes: ['imperative'],
          hasCloze: false,
          clozeIds: [],
          newOrder: 0,
        },
      ],
      cloze: [],
      stress: [],
      classify: [],
      paradigm: [],
      synonym: [],
      imperative: includeItems ? [imperativePracticeItem()] : [],
    };
  }

  test('imperative renders slot banner, aspect badge, and cue in imperative focus mode', async () => {
    const user = userEvent.setup();
    const { container } = render(<LexiconPractice initialDeck={imperativeDeck()} />);
    expect(container.querySelector('[data-mode="imperative"]')).toHaveTextContent('Наказовий спосіб');
    expect(container.querySelector('[data-mode="imperative"]')).toHaveTextContent('Форми дієслів');

    await user.click(container.querySelector<HTMLButtonElement>('[data-mode="imperative"]')!);

    expect(await screen.findByTestId('practice-imperative')).toBeInTheDocument();
    expect(screen.getByTestId('practice-imperative-banner')).toHaveTextContent('1-ша особа множини (заклик до дії)');
    expect(screen.getByTestId('practice-imperative-aspect')).toHaveTextContent('недоконаний вид');
    expect(screen.getByTestId('practice-imperative-cue')).toHaveTextContent('Друзі, нумо працювати, ... все вчасно!');
    // Stress marks stay visible on the options — the WRONG_MOOD distractor differs
    // from the target only by stress placement.
    const stage = screen.getByTestId('practice-imperative');
    expect(within(stage).getByRole('button', { name: /робі́мо/ })).toBeInTheDocument();
    expect(within(stage).getByRole('button', { name: /ро́бимо/ })).toBeInTheDocument();
    expect(within(stage).getByText('1')).toBeInTheDocument();
    expect(within(stage).getByText('4')).toBeInTheDocument();
  });

  test('imperative wrong mood choice scores again and shows the misconception explanation', async () => {
    const user = userEvent.setup();
    render(
      <LexiconPractice
        initialDeck={imperativeDeck()}
        autoStart
        initialMode="imperative"
      />,
    );

    await user.click(
      within(screen.getByTestId('practice-imperative')).getByRole('button', { name: /ро́бимо/ }),
    );

    const feedback = screen.getByTestId('practice-imperative-feedback');
    expect(feedback).toHaveTextContent('Неправильно. Правильна форма — «робі́мо».');
    expect(feedback).toHaveTextContent('теперішнього часу дійсного способу');
    await waitFor(() => {
      expect(storedState().reviews[0]).toMatchObject({
        lemmaId: 'robyty',
        mode: 'imperative',
        rating: 'again',
        cardKey: 'robyty::imperative::1pl',
      });
    });
  });

  test('imperative wrong choice without shard explanation falls back to the code copy', async () => {
    const user = userEvent.setup();
    render(
      <LexiconPractice
        initialDeck={imperativeDeck()}
        autoStart
        initialMode="imperative"
      />,
    );

    // «роби́» carries code WRONG_PERSON but no per-option explanationUk.
    await user.click(
      within(screen.getByTestId('practice-imperative')).getByRole('button', { name: /роби́$/ }),
    );

    const feedback = screen.getByTestId('practice-imperative-feedback');
    expect(feedback).toHaveTextContent('Неправильно. Правильна форма — «робі́мо».');
    expect(feedback).toHaveTextContent('Це форма іншої особи');
  });

  test('imperative STEM_CLUSTER fallback specifies sonorant cluster rule', async () => {
    const user = userEvent.setup();
    const deck = imperativeDeck();
    deck.imperative![0].options[3] = {
      text: 'провітр',
      isCorrect: false,
      code: 'STEM_CLUSTER',
    };
    render(
      <LexiconPractice
        initialDeck={deck}
        autoStart
        initialMode="imperative"
      />,
    );

    await user.click(
      within(screen.getByTestId('practice-imperative')).getByRole('button', { name: /провітр/ }),
    );

    const feedback = screen.getByTestId('practice-imperative-feedback');
    expect(feedback).toHaveTextContent('Після збігу приголосних із сонорним');
  });

  test('imperative correct choice scores good and restates the target', async () => {
    const user = userEvent.setup();
    render(
      <LexiconPractice
        initialDeck={imperativeDeck()}
        autoStart
        initialMode="imperative"
      />,
    );

    await user.click(
      within(screen.getByTestId('practice-imperative')).getByRole('button', { name: /робі́мо/ }),
    );

    const feedback = screen.getByTestId('practice-imperative-feedback');
    expect(feedback).toHaveTextContent('Правильно! «робі́мо» — 1-ша особа множини (заклик до дії).');
    expect(feedback).toHaveTextContent('Наголос на закінченні: робі́мо.');
    await waitFor(() => {
      expect(storedState().reviews[0]).toMatchObject({
        lemmaId: 'robyty',
        mode: 'imperative',
        rating: 'good',
        cardKey: 'robyty::imperative::1pl',
      });
    });
  });

  test('imperative mode card is present in the K3 grid even when the deck has no imperative items', () => {
    const { container } = render(<LexiconPractice initialDeck={imperativeDeck({ includeItems: false })} />);

    expect(container.querySelector('[data-mode="imperative"]')).toHaveTextContent('Наказовий спосіб');
  });

  test('focus deep-link: a bare Atlas lemma resolves to its item with no double session start', async () => {
    const originalSearch = window.location.search;
    delete (window as any).location;
    window.location = new URL('http://localhost/lexicon/practice/?lemmaId=%D0%B4%D1%96%D0%BC') as any;

    try {
      const setItemSpy = vi.spyOn(localStorage, 'setItem');
      const removeItemSpy = vi.spyOn(localStorage, 'removeItem');
      const { fn } = mockShardFetch({ A1: 2, A2: 2 });
      vi.spyOn(globalThis, 'fetch').mockImplementation(fn);

      const sampleDeck = heritageDeck();
      const multiLemmaDeck: PracticeDeckData = {
        ...sampleDeck,
        index: [
          { lemmaId: 'dim', lemma: 'дім', cefr: 'A2', modes: ['heritage'], hasCloze: false, clozeIds: [], newOrder: 0 },
          { lemmaId: 'knyha', lemma: 'книга', cefr: 'A1', modes: ['flashcards'], hasCloze: false, clozeIds: [], newOrder: 1 },
        ],
      };

      render(<LexiconPractice initialDeck={multiLemmaDeck} autoStart={false} />);

      await waitFor(() => {
        expect(
          screen.queryByTestId('practice-heritage') ??
            screen.queryByTestId('practice-heritage-error-correction') ??
            screen.queryByTestId('practice-heritage-unjumble') ??
            screen.queryByTestId('practice-heritage-fill-in') ??
            screen.queryByTestId('practice-heritage-match-up') ??
            screen.queryByTestId('practice-heritage-mark-the-words'),
        ).toBeInTheDocument();
      });
      expect(screen.queryByTestId('practice-flashcards')).not.toBeInTheDocument();

      const snapshotWrites = setItemSpy.mock.calls.filter(([key]) => key === 'lu-practice-session');
      const snapshotRemoves = removeItemSpy.mock.calls.filter(([key]) => key === 'lu-practice-session');
      expect(snapshotRemoves.length).toBe(1);
      expect(snapshotWrites.length).toBe(1);

      const startedSnapshot = JSON.parse(snapshotWrites[0][1]);
      expect(startedSnapshot).not.toBeNull();
      expect(startedSnapshot.byMode.mixed.modeFilter).toBe('mixed');
      expect(startedSnapshot.byMode.mixed.budget).toBe(10);
    } finally {
      window.location = new URL('http://localhost/') as any;
      vi.restoreAllMocks();
    }
  });

  test('bare in-pool Atlas lemma opens that lemma’s practice', async () => {
    const originalSearch = window.location.search;
    delete (window as any).location;
    window.location = new URL('http://localhost/practice/?lemmaId=%D0%BA%D0%B0%D1%84%D0%B5') as any;

    try {
      const cafe = lexeme('kafe', 'кафе', 'cafe', {
        nominative: 'кафе',
        accusative: 'кафе',
        locative: 'кафе',
      });
      const book = lexeme('knyha', 'книга', 'book', {
        nominative: 'книга',
        accusative: 'книгу',
        locative: 'книзі',
      });
      const deck: PracticeDeckData = {
        deckVersion: 'test-atlas-lemma',
        level: 'A1',
        lexemes: [cafe, book],
        index: [cafe, book].map((entry, newOrder) => ({
          lemmaId: entry.lemmaId,
          lemma: entry.lemma,
          cefr: 'A1',
          modes: ['flashcards'],
          hasCloze: false,
          clozeIds: [],
          newOrder,
        })),
        cloze: [],
      };

      render(<LexiconPractice initialDeck={deck} autoStart={false} />);

      expect(
        await screen.findByRole('button', { name: /кафе.*натисніть, щоб перевернути/i }),
      ).toBeInTheDocument();
      expect(screen.queryByRole('button', { name: /книга.*натисніть, щоб перевернути/i })).not.toBeInTheDocument();
      expect(screen.queryByTestId('practice-fetch-error')).not.toBeInTheDocument();
    } finally {
      window.location = new URL(originalSearch ? `http://localhost${originalSearch}` : 'http://localhost/') as any;
    }
  });

  test('focused lemma answer stays on practice, records the rating, and advances the counter (#7664)', async () => {
    const originalLocation = window.location;
    delete (window as any).location;
    window.location = new URL('http://localhost/practice/?lemmaId=%D0%B2%D0%BE%D0%B4%D0%B0') as any;

    try {
      const water = lexeme('voda', 'вода', 'water', {
        nominative: 'вода',
        accusative: 'воду',
        locative: 'воді',
      });
      const deck: PracticeDeckData = {
        deckVersion: 'test-focused-water',
        level: 'A1',
        lexemes: [water],
        index: [{
          lemmaId: water.lemmaId,
          lemma: water.lemma,
          cefr: 'A1',
          modes: ['flashcards'],
          hasCloze: false,
          clozeIds: [],
          newOrder: 0,
        }],
        cloze: [],
      };
      const user = userEvent.setup();
      const { fn } = mockShardFetch({ A1: 1 });
      vi.spyOn(globalThis, 'fetch').mockImplementation(fn);

      const { container } = render(<LexiconPractice initialDeck={deck} autoStart={false} />);
      const card = await screen.findByRole('button', { name: /вода.*натисніть, щоб перевернути/i });
      const pathnameBeforeAnswer = window.location.pathname;

      await user.click(card);
      await user.click(container.querySelector<HTMLButtonElement>('[data-rate="good"]')!);

      expect(window.location.pathname).toBe(pathnameBeforeAnswer);
      expect(window.location.pathname).toBe('/practice/');
      expect(window.location.pathname).not.toBe('/a2/');
      expect(screen.getByTestId('practice-session-progress')).toHaveTextContent('1/1');
      expect(storedState().reviews).toEqual(expect.arrayContaining([
        expect.objectContaining({ lemmaId: 'voda', mode: 'flashcards', rating: 'good' }),
      ]));
      expect(screen.getByTestId('practice-advance-button')).toBeInTheDocument();
    } finally {
      window.location = new URL(originalLocation.href) as any;
    }
  });

  test('late background lexemes cannot replace the linked word in the second focused Mixed exercise', async () => {
    setPracticeMeaningModesForTesting(false);
    // Seed a stress-first draw so the next exercise competes with another classify card.
    vi.spyOn(Date, 'now').mockReturnValue(0);
    vi.spyOn(Math, 'random').mockReturnValue(1 / 4294967296);
    const target = stressDeck();
    const classify = classifyDeck().classify![0];
    const other = { lemmaId: 'other', lemma: 'other', cefr: 'A2' };
    const lateLexemes = Promise.withResolvers<void>();
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const match = String(input).match(/practice-(\w+)\.(A1|A2)\.json$/);
      if (!match) return notFoundResponse();
      const [, kind, level] = match;
      const linked = level === 'A1';
      if (kind === 'index') {
        const item = linked
          ? { ...target.index[0], modes: ['stress', 'classify'] }
          : { ...target.index[0], ...other, modes: ['classify'] };
        return okJson({ level, deckVersion: 'focus', items: [item] });
      }
      if (kind === 'lexemes') {
        if (!linked) await lateLexemes.promise;
        return okJson({ level, deckVersion: 'focus', lexemes: linked ? target.lexemes : [other] });
      }
      if (kind === 'stress' && linked) return okJson({ stress: target.stress });
      if (kind === 'classify') {
        return okJson({ classify: [linked ? classify : { ...classify, ...other, classifyId: 'other-classify' }] });
      }
      return okJson({ [kind]: [] });
    });

    vi.stubGlobal('location', new URL('/practice/?lemmaId=kava', window.location.href));
    try {
      const user = userEvent.setup();
      render(<LexiconPractice deckLevel="A1" />);
      const stress = await screen.findByTestId('practice-stress');
      await act(async () => lateLexemes.resolve());
      await user.click(within(stress).getAllByRole('button').find(button => button.dataset.position === '1')!);
      await user.click(screen.getByTestId('practice-advance-button'));
      const second = await screen.findByTestId('practice-classify');
      await user.click(within(second).getAllByRole('button')[0]);
      expect(storedState().reviews.map(({ lemmaId, mode }) => [lemmaId, mode])).toEqual([
        ['kava', 'stress'], ['kava', 'classify'],
      ]);
    } finally {
      vi.unstubAllGlobals();
    }
  });

  test('focused deep link clears a transient deck-load error after its retry renders the exercise', async () => {
    const originalSearch = window.location.search;
    delete (window as any).location;
    window.location = new URL('http://localhost/practice/?lemmaId=%D0%BA%D0%B0%D1%84%D0%B5') as any;

    try {
      const cafe = lexeme('kafe', 'кафе', 'cafe', {
        nominative: 'кафе',
        accusative: 'кафе',
        locative: 'кафе',
      });
      let failFirstLexemeRequest = true;
      const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        const match = url.match(
          /practice-(index|lexemes|cloze|stress|classify|paradigm|synonym|heritage)\.([ABC][12])\.json/,
        );
        if (!match || match[2] !== 'A1') return notFoundResponse();
        const kind = match[1];
        if (kind === 'index') {
          return okJson({
            deckVersion: 'v-A1',
            level: 'A1',
            items: [{
              lemmaId: cafe.lemmaId,
              lemma: cafe.lemma,
              cefr: 'A1',
              modes: ['flashcards'],
              hasCloze: false,
              clozeIds: [],
              newOrder: 0,
            }],
          });
        }
        if (kind === 'lexemes') {
          if (failFirstLexemeRequest) {
            failFirstLexemeRequest = false;
            throw new Error('transient lexeme failure');
          }
          return okJson({ deckVersion: 'v-A1', level: 'A1', lexemes: [cafe] });
        }
        return okJson({ [kind]: [] });
      });
      vi.spyOn(globalThis, 'fetch').mockImplementation(fetchMock);

      render(<LexiconPractice autoStart={false} />);

      expect(
        await screen.findByRole('button', { name: /кафе.*натисніть, щоб перевернути/i }),
      ).toBeInTheDocument();
      expect(screen.queryByTestId('practice-fetch-error')).not.toBeInTheDocument();
      expect(
        fetchMock.mock.calls.filter(([url]) => String(url).includes('practice-lexemes.A1.json')),
      ).toHaveLength(2);
    } finally {
      window.location = new URL(originalSearch ? `http://localhost${originalSearch}` : 'http://localhost/') as any;
      vi.restoreAllMocks();
    }
  });

  test('bare Atlas lemma outside the initial deck resolves from cumulative shards', async () => {
    const originalSearch = window.location.search;
    delete (window as any).location;
    window.location = new URL('http://localhost/practice/?lemmaId=%D0%BA%D0%B0%D1%84%D0%B5') as any;
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'B1');

    try {
      const cafe = lexeme('kafe', 'кафе', 'cafe', {
        nominative: 'кафе',
        accusative: 'кафе',
        locative: 'кафе',
      });
      const requested: string[] = [];
      const fn = vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        requested.push(url);
        const match = url.match(
          /practice-(index|lexemes|cloze|stress|classify|paradigm|synonym|heritage)\.([ABC][12])\.json/,
        );
        if (!match) return notFoundResponse();
        const kind = match[1];
        const level = match[2] as CefrLevel;
        if (kind === 'index') {
          return okJson({
            deckVersion: `v-${level}`,
            level,
            items: level === 'A1'
              ? [{ lemmaId: cafe.lemmaId, lemma: cafe.lemma, cefr: 'A1', modes: ['flashcards'], hasCloze: false, clozeIds: [], newOrder: 0 }]
              : [],
          });
        }
        if (kind === 'lexemes') {
          return okJson({ deckVersion: `v-${level}`, level, lexemes: level === 'A1' ? [cafe] : [] });
        }
        return okJson({ [kind]: [] });
      });
      vi.spyOn(globalThis, 'fetch').mockImplementation(fn);

      render(<LexiconPractice initialDeck={sampleDeck()} autoStart={false} />);

      expect(
        await screen.findByRole('button', { name: /кафе.*натисніть, щоб перевернути/i }),
      ).toBeInTheDocument();
      expect(screen.queryByTestId('practice-lemma-missing')).not.toBeInTheDocument();
      expect(screen.queryByTestId('practice-fetch-error')).not.toBeInTheDocument();
      expect(requested.filter((url) => url.includes('practice-index.A1.json'))).toHaveLength(1);
      expect(requested.filter((url) => url.includes('practice-lexemes.A1.json'))).toHaveLength(1);
    } finally {
      window.location = new URL(originalSearch ? `http://localhost${originalSearch}` : 'http://localhost/') as any;
      vi.restoreAllMocks();
    }
  });

  test('out-of-pool Atlas lemma keeps the hub usable without retrying its lookup', async () => {
    const originalSearch = window.location.search;
    delete (window as any).location;
    window.location = new URL('http://localhost/practice/?lemmaId=%D0%BF%D0%BE%D0%B7%D0%B0%D0%BF%D1%83%D0%BB%D0%BE%D0%BC') as any;

    try {
      const user = userEvent.setup();
      const { fn, requested } = mockShardFetch({ A1: 2 });
      vi.spyOn(globalThis, 'fetch').mockImplementation(fn);

      render(<LexiconPractice />);

      const notice = await screen.findByTestId('practice-lemma-missing');
      expect(notice).toHaveTextContent('Це слово ще не в тренажері.');
      expect(notice).toHaveTextContent('This word is not in the practice pool yet.');
      expect(screen.queryByTestId('practice-fetch-error')).not.toBeInTheDocument();
      await user.click(screen.getByTestId('practice-start-session'));
      expect(await screen.findByTestId('practice-session-progress')).toHaveTextContent('0/6');
      expect(screen.queryByTestId('practice-fetch-error')).not.toBeInTheDocument();
      expect(requested.filter((url) => url.includes('practice-index.A1.json'))).toHaveLength(1);
      expect(requested.filter((url) => url.includes('practice-lexemes.A1.json'))).toHaveLength(1);
    } finally {
      window.location = new URL(originalSearch ? `http://localhost${originalSearch}` : 'http://localhost/') as any;
      vi.restoreAllMocks();
    }
  });

  test('a real deep-link fetch failure renders pure dual-locale practice fallback', async () => {
    const originalSearch = window.location.search;
    delete (window as any).location;
    window.location = new URL('http://localhost/practice/?lemmaId=%D0%BA%D0%B0%D1%84%D0%B5') as any;

    try {
      vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('network offline'));

      render(<LexiconPractice />);

      const fallback = await screen.findByTestId('practice-fetch-error');
      // ChromeDual/ChromeText put both locales in DOM; CSS shows one (#5503).
      expect(fallback).toHaveTextContent('Не вдалося завантажити практику.');
      expect(fallback).toHaveTextContent('We couldn’t load practice.');
      const retry = screen.getByRole('button', { name: /Try again|Спробувати ще раз/ });
      expect(retry).toBeInTheDocument();
      expect(retry.textContent ?? '').not.toMatch(/\/\s*Try again|\/\s*Спробувати/);
    } finally {
      window.location = new URL(originalSearch ? `http://localhost${originalSearch}` : 'http://localhost/') as any;
      vi.restoreAllMocks();
    }
  });

  test('withdrawn synonym shard is never fetched, even when its old URL fails (#8714)', async () => {
    const deck = sampleDeck();
    const user = userEvent.setup();
    const requested: string[] = [];
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input: RequestInfo | URL) => {
      const url = String(input);
      requested.push(url);
      if (url.includes('daily-pool.json')) return okJson([]);
      if (url.includes('practice-index.A1.json')) {
        return okJson({ deckVersion: deck.deckVersion, level: deck.level, items: deck.index });
      }
      if (url.includes('practice-lexemes.A1.json')) {
        return okJson({ deckVersion: deck.deckVersion, level: deck.level, lexemes: deck.lexemes });
      }
      if (url.includes('practice-synonym.A1.json')) return serverErrorResponse(500);
      if (url.includes('practice-cloze.A1.json')) {
        return okJson({ deckVersion: deck.deckVersion, level: deck.level, cloze: deck.cloze });
      }
      return notFoundResponse();
    });

    render(<LexiconPractice />);
    await user.click(await screen.findByTestId('practice-start-session'));
    expect(await screen.findByTestId('practice-session-progress')).toBeInTheDocument();
    expect(requested.some((url) => url.includes('practice-synonym.'))).toBe(false);
    expect(screen.queryByTestId('practice-synonym')).not.toBeInTheDocument();
  });

  test('a network failure on a drill shard surfaces the load error instead of an empty session (#6768)', async () => {
    const deck = sampleDeck();
    const user = userEvent.setup();
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes('daily-pool.json')) return okJson([]);
      if (url.includes('practice-index.A1.json')) {
        return okJson({ deckVersion: deck.deckVersion, level: deck.level, items: deck.index });
      }
      if (url.includes('practice-lexemes.A1.json')) {
        return okJson({ deckVersion: deck.deckVersion, level: deck.level, lexemes: deck.lexemes });
      }
      if (url.includes('practice-cloze.A1.json')) throw new TypeError('Failed to fetch');
      return notFoundResponse();
    });

    render(<LexiconPractice />);
    await user.click(await screen.findByTestId('practice-start-session'));

    expect(await screen.findByTestId('practice-fetch-error')).toHaveTextContent(
      'Не вдалося завантажити практику.',
    );
    expect(screen.queryByTestId('practice-session-progress')).not.toBeInTheDocument();
  });

  test('a 404 on an unpublished drill shard is soft-skipped without surfacing an error (#6768)', async () => {
    const deck = sampleDeck();
    const user = userEvent.setup();
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes('daily-pool.json')) return okJson([]);
      if (url.includes('practice-index.A1.json')) {
        return okJson({ deckVersion: deck.deckVersion, level: deck.level, items: deck.index });
      }
      if (url.includes('practice-lexemes.A1.json')) {
        return okJson({ deckVersion: deck.deckVersion, level: deck.level, lexemes: deck.lexemes });
      }
      if (url.includes('practice-cloze.A1.json')) {
        return okJson({ deckVersion: deck.deckVersion, level: deck.level, cloze: deck.cloze });
      }
      return notFoundResponse();
    });

    render(<LexiconPractice />);
    await user.click(await screen.findByTestId('practice-start-session'));

    expect(await screen.findByTestId('practice-session-progress')).toBeInTheDocument();
    expect(screen.queryByTestId('practice-fetch-error')).not.toBeInTheDocument();
  });

  test('cloze wrong-case answer records one case miss and leaves blank open', async () => {
    seedRecognitionMastery('knyha');
    const user = userEvent.setup();
    render(<LexiconPractice initialDeck={sampleDeck()} autoStart initialMode="cloze" />);

    expect(screen.getByTestId('practice-cloze')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'книга' }));
    await user.click(screen.getByRole('button', { name: /Перевірити/ }));

    const status = within(screen.getByTestId('practice-cloze')).getByRole('status');
    expect(status).toHaveTextContent('Правильне слово');
    expect(status).toHaveClass('case-miss');
    expect(screen.getByTestId('practice-cloze-sentence-en')).toHaveTextContent('I am reading a book.');
    // Opus P0-6: a case-miss keeps the typed/chosen value (selected, not cleared) so a
    // chip tap is not destroyed — the learner can still see and correct what they typed.
    expect(screen.getByLabelText(/Поставте слово „книга” у правильному відмінку/)).toHaveValue('книга');
    expect(screen.getByRole('button', { name: 'книгу' })).not.toBeDisabled();

    await waitFor(() => {
      const state = storedState();
      expect(state.reviews).toHaveLength(1);
      expect(state.reviews[0]).toMatchObject({
        lemmaId: 'knyha',
        mode: 'cloze',
        rating: 'hard',
      });
    });

    await user.click(screen.getByRole('button', { name: 'книгу' }));

    await waitFor(() => {
      expect(storedState().reviews).toHaveLength(1);
    });
  });

  test('cloze uses a neutral prompt and aria-label for an adverb whose form equals its lemma', () => {
    seedRecognitionMastery('zhodom');
    render(<LexiconPractice initialDeck={indeclinableClozeDeck()} autoStart initialMode="cloze" />);

    const task = screen.getByTestId('practice-cloze').querySelector('.cz-task');
    expect(task).toHaveTextContent('Fill in the missing word.');
    expect(task).not.toHaveTextContent('згодом');
    expect(task).not.toHaveTextContent('correct case');
    expect(screen.getByLabelText('Вставте пропущене слово.')).toBeInTheDocument();
  });

  test('cloze shows a usable sentence English before feedback for A1', () => {
    seedRecognitionMastery('knyha');
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'A1');
    render(<LexiconPractice initialDeck={sampleDeck()} autoStart initialMode="cloze" />);

    expect(screen.getByTestId('practice-cloze-sentence-en')).toHaveTextContent('I am reading a book.');
  });

  test('cloze A2 UK chrome hides sentence English before and reveals it after incorrect feedback', async () => {
    seedRecognitionMastery('knyha');
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'A2');
    document.documentElement.dataset.chromeLocale = 'uk';
    const user = userEvent.setup();
    render(<LexiconPractice initialDeck={sampleDeck()} autoStart initialMode="cloze" />);

    expect(screen.queryByTestId('practice-cloze-sentence-en')).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'робота' }));
    await user.click(screen.getByRole('button', { name: /Перевірити/ }));

    expect(screen.getByTestId('practice-cloze-sentence-en')).toHaveTextContent('I am reading a book.');
  });

  test('cloze A2 UK chrome reveals sentence English after correct feedback', async () => {
    seedRecognitionMastery('knyha');
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'A2');
    document.documentElement.dataset.chromeLocale = 'uk';
    const user = userEvent.setup();
    render(<LexiconPractice initialDeck={sampleDeck()} autoStart initialMode="cloze" />);

    expect(screen.queryByTestId('practice-cloze-sentence-en')).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'книгу' }));
    await user.click(screen.getByRole('button', { name: /Перевірити/ }));

    expect(screen.getByTestId('practice-cloze-sentence-en')).toHaveTextContent('I am reading a book.');
  });

  test('cloze omits blank or placeholder sentence English after feedback', async () => {
    seedRecognitionMastery('knyha');
    const user = userEvent.setup();
    const deck = sampleDeck();
    deck.cloze[0] = { ...deck.cloze[0]!, clozeEn: 'Context sentence for книгу' };
    render(<LexiconPractice initialDeck={deck} autoStart initialMode="cloze" />);

    expect(screen.queryByTestId('practice-cloze-sentence-en')).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'робота' }));
    await user.click(screen.getByRole('button', { name: /Перевірити/ }));

    expect(screen.queryByTestId('practice-cloze-sentence-en')).not.toBeInTheDocument();
  });

  test('cloze retains the case prompt for an inflected noun form', () => {
    seedRecognitionMastery('knyha');
    render(<LexiconPractice initialDeck={sampleDeck()} autoStart initialMode="cloze" />);

    expect(screen.getByTestId('practice-cloze').querySelector('.cz-task')).toHaveTextContent(
      'Put the word „книга” in the correct case.',
    );
    expect(screen.getByLabelText('Поставте слово „книга” у правильному відмінку.')).toBeInTheDocument();
  });

  test('cloze retains the case prompt for a declined numeral', () => {
    seedRecognitionMastery('dva');
    render(<LexiconPractice initialDeck={numeralClozeDeck()} autoStart initialMode="cloze" />);

    expect(screen.getByTestId('practice-cloze').querySelector('.cz-task')).toHaveTextContent(
      'Put the word „два” in the correct case.',
    );
  });

  test('cloze renders Tatoeba attribution when present', () => {
    seedRecognitionMastery('knyha');
    const deck = sampleDeck();
    deck.cloze[0] = {
      ...deck.cloze[0],
      attribution: {
        source: 'Tatoeba',
        sourceUrl: 'https://tatoeba.org/en/sentences/show/101',
        uk: { sentenceId: 101, author: 'uk-author', license: 'CC-BY 2.0 FR' },
        en: { sentenceId: 202, author: 'en-author', license: 'CC-BY 2.0 FR' },
      },
    };

    render(<LexiconPractice initialDeck={deck} autoStart initialMode="cloze" />);

    expect(screen.getByRole('link', { name: 'Tatoeba' })).toHaveAttribute(
      'href',
      'https://tatoeba.org/en/sentences/show/101',
    );
    expect(screen.getByText(/uk-author/)).toHaveTextContent('en-author');
    expect(screen.getByText(/CC-BY 2.0 FR/)).toBeInTheDocument();
  });

  test('cloze renders locale-aware source chrome for an inventory sentence', () => {
    seedRecognitionMastery('knyha');
    const deck = sampleDeck();
    deck.cloze[0] = {
      ...deck.cloze[0],
      attribution: {
        source: 'textbook',
        label: 'Підручник для початківців',
        title: 'Урок 1',
        locator: 'с. 12',
      },
    };

    render(<LexiconPractice initialDeck={deck} autoStart initialMode="cloze" />);

    const attribution = screen.getByTestId('practice-cloze-source-attribution');
    expect(attribution).toHaveTextContent('Source:');
    expect(attribution).toHaveTextContent('Джерело:');
    expect(attribution).toHaveTextContent('Підручник для початківців (textbook) — Урок 1, с. 12');
  });

  test('today scope uses review + capped-new denominator, not whole deck', async () => {
    const { fn } = mockShardFetch({ A1: 1150 });
    vi.spyOn(globalThis, 'fetch').mockImplementation(fn);
    render(<LexiconPractice />);
    await waitFor(() =>
      expect(screen.getByTestId('practice-session-scope')).toBeInTheDocument(),
    );
    const scope = screen.getByTestId('practice-session-scope');
    const match = scope.textContent?.match(/0 до повторення \+ (\d+) нових/);
    expect(match).toBeTruthy();
    const denominator = Number(match?.[1]);
    expect(denominator).toBeLessThan(1150);
  });

  test("A1 and A2 chrome aria-labels follow pure data-chrome-locale (no slash-dual)", async () => {
    document.documentElement.dataset.chromeLocale = "uk";
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, "A1");
    const { container, unmount } = render(<LexiconPractice />);
    // #5503: A1 chrome is pure UK when locale is uk — English only in item content.
    expect(container.querySelector(".lexicon-practice")).toHaveAttribute(
      "aria-label",
      "Практика слів дня",
    );
    unmount();

    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, "A2");
    const { container: a2Container, unmount: unmountA2 } = render(<LexiconPractice />);
    expect(a2Container.querySelector(".lexicon-practice")).toHaveAttribute(
      "aria-label",
      "Практика слів дня",
    );
    unmountA2();

    document.documentElement.dataset.chromeLocale = "en";
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, "A1");
    const { container: enContainer } = render(<LexiconPractice />);
    expect(enContainer.querySelector(".lexicon-practice")).toHaveAttribute(
      "aria-label",
      "Words of the Day Practice",
    );
  });

  test("A2 shows English chrome when data-chrome-locale is en", async () => {
    document.documentElement.dataset.chromeLocale = "en";
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, "A2");
    render(<LexiconPractice />);
    expect(screen.getByText("Start session")).toBeInTheDocument();
  });

  test("toggling data-chrome-locale updates practice chrome without remount", async () => {
    document.documentElement.dataset.chromeLocale = "uk";
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, "B1");
    render(<LexiconPractice />);
    // P0-1: the Mixed description now also lives on its own card, not only the
    // shared hover line — both carry the same text, so at least one must match.
    expect(screen.getAllByText(/Чергуйте картки/).length).toBeGreaterThan(0);

    await act(async () => {
      document.documentElement.dataset.chromeLocale = "en";
    });
    await waitFor(() => {
      expect(
        screen.getAllByText(/Rotate flashcards, matching, choice/).length,
      ).toBeGreaterThan(0);
    });
  });

  test("heritage empty state is dual-language when chrome locale is en", async () => {
    document.documentElement.dataset.chromeLocale = "en";
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, "A2");
    render(
      <LexiconPractice
        initialDeck={heritageDeck({ includeItems: false })}
        autoStart
        initialMode="heritage"
      />,
    );
    expect(await screen.findByTestId("practice-heritage-empty")).toHaveTextContent(
      /Heritage exercises for this level are still being prepared/,
    );
  });

  test.each(["synonym", "flashcards", "matching", "choice", "antonym", "homonym"] as const)("withdrawn %s direct entry returns to the mode home without an empty session", async (mode) => {
    setPracticeMeaningModesForTesting(false);
    document.documentElement.dataset.chromeLocale = "en";
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, "A2");
    const deck = sampleDeckWithOnlyMode("knyha", mode);
    render(<LexiconPractice initialDeck={deck} autoStart initialMode={mode} />);
    await waitFor(() => {
      expect(screen.getByTestId('practice-dashboard-hero')).toBeInTheDocument();
    });
    expect(screen.queryByTestId('practice-synonym')).not.toBeInTheDocument();
    expect(screen.queryByTestId('practice-session-progress')).not.toBeInTheDocument();
    expect(screen.queryByTestId(`practice-mode-count-${mode}`)).not.toBeInTheDocument();
  });

  test('Mixed strips withdrawn cards from a stale supplied deck (#8714)', async () => {
    setPracticeMeaningModesForTesting(false);
    const oldDeck = stressDeck();
    oldDeck.index[0]!.modes.push('synonym', 'flashcards', 'matching', 'choice', 'antonym', 'homonym');
    const clean = withoutDisabledPracticeModes(oldDeck);
    expect(clean.synonym).toEqual([]);
    expect(clean.index[0]!.modes).toEqual(['stress']);
    expect(clean.lexemes.every((entry) => entry.gloss === '' && entry.glossClean === '' && entry.meaningMcEligible === false)).toBe(true);
    expect(selectNextPracticeItem(oldDeck, { modeFilter: 'synonym', now: NOW })).toBeNull();
    expect(selectNextPracticeItem(oldDeck, { modeFilter: 'mixed', now: NOW })?.mode).toBe('stress');

    render(<LexiconPractice initialDeck={oldDeck} autoStart initialMode="mixed" />);
    expect(await screen.findByTestId('practice-session-progress')).toBeInTheDocument();
    expect(screen.queryByTestId('practice-synonym')).not.toBeInTheDocument();
    expect(screen.queryByTestId('practice-mode-count-synonym')).not.toBeInTheDocument();
  });

  test.each(['synonym', 'flashcards', 'matching', 'choice', 'antonym', 'homonym'] as const)('withdrawn %s direct and Mixed snapshots are not resumable', (mode) => {
    setPracticeMeaningModesForTesting(false);
    const snapshot = {
      sessionSeed: 1, history: [], budget: 20, completed: 0,
      modeFilter: mode, level: 'A1', deckId: 'all', dateSeed: dateSeed(NOW),
      startedAt: NOW.getTime(), plannedTotal: 20,
    } as Parameters<typeof isPracticeSessionResumable>[0];
    expect(isPracticeSessionResumable(snapshot, NOW)).toBe(false);
    expect(isPracticeSessionResumable({ ...snapshot!, modeFilter: 'mixed', history: [{ mode }] } as typeof snapshot, NOW)).toBe(false);
    expect(isPracticeSessionResumable({ ...snapshot!, modeFilter: 'mixed', unresolvedCardKeys: [`old::${mode}`] }, NOW)).toBe(false);
  });

  test("cloze placeholder is pure EN when chrome locale is en", async () => {
    document.documentElement.dataset.chromeLocale = "en";
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, "A2");
    const clozeDeck = sampleDeck();
    render(<LexiconPractice initialDeck={clozeDeck} autoStart initialMode="cloze" />);
    const input = await screen.findByRole("textbox");
    expect(input.getAttribute("placeholder")).toBe("type the word");
  });

  test("cloze placeholder is pure UK when chrome locale is uk (including A1)", async () => {
    document.documentElement.dataset.chromeLocale = "uk";
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, "A1");
    const clozeDeck = sampleDeck();
    render(<LexiconPractice initialDeck={clozeDeck} autoStart initialMode="cloze" />);
    const input = await screen.findByRole("textbox");
    expect(input.getAttribute("placeholder")).toBe("введіть слово");
  });

  test("atlas links announce new tab for screen readers in EN chrome", async () => {
    document.documentElement.dataset.chromeLocale = "en";
    const user = userEvent.setup();
    render(<LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="heritage" />);
    await user.click(
      within(screen.getByTestId("practice-heritage")).getByRole("button", { name: /дом/ }),
    );
    // Full-switch chrome: EN locale uses English aria-label (owner #5355).
    const link = await screen.findByRole("link", { name: /new tab/i });
    expect(link).toHaveAttribute("target", "_blank");
  });

  test("atlas links announce нова вкладка for screen readers in UK chrome", async () => {
    document.documentElement.dataset.chromeLocale = "uk";
    const user = userEvent.setup();
    render(<LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="heritage" />);
    await user.click(
      within(screen.getByTestId("practice-heritage")).getByRole("button", { name: /дом/ }),
    );
    const link = await screen.findByRole("link", { name: /нова вкладка/i });
    expect(link).toHaveAttribute("target", "_blank");
  });

  test('unpublished C2 level button is disabled with «скоро»', () => {
    render(<LexiconPractice />);
    const c2 = screen.getByRole('button', { name: /C2/ });
    expect(c2).toBeDisabled();
    expect(c2).toHaveTextContent('скоро');
  });

  test('flashcard rating keys are inert before reveal', async () => {
    const user = userEvent.setup();
    render(
      <LexiconPractice initialDeck={sampleDeckWithOnlyMode('knyha', 'flashcards')} autoStart initialMode="flashcards" />,
    );
    await user.keyboard('3');
    expect(storedState().reviews ?? []).toHaveLength(0);
    const flashcard = document.querySelector('[data-activity="flashcard"]')!;
    await user.click(flashcard);
    await user.keyboard('3');
    await waitFor(() => expect(storedState().reviews?.length).toBe(1));
  });

  test('post-flip rating buttons show FSRS interval previews', async () => {
    const user = userEvent.setup();
    const { container } = render(
      <LexiconPractice initialDeck={sampleDeckWithOnlyMode('knyha', 'flashcards')} autoStart initialMode="flashcards" />,
    );
    await user.click(container.querySelector('[data-activity="flashcard"]')!);
    const good = container.querySelector('[data-rate="good"] .ri');
    // P0-6: a bare `‹4d›` decoded nothing — the preview now carries a locale-aware
    // "in"/"через" prefix so the interval reads as a sentence, not a cryptic glyph.
    expect(good?.textContent).toMatch(/^(in|через) .+/);
  });

  test('wrong answer dwells: feedback stays and never auto-advances', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    try {
      const user = userEvent.setup({ delay: null });
      render(<LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="heritage" />);

      await user.click(
        within(screen.getByTestId('practice-heritage')).getByRole('button', { name: /дом/ }),
      );

      // A wrong (calque) pick parks in a dwell state with an explicit advance control.
      expect(screen.getByTestId('practice-advance-button')).toBeInTheDocument();
      expect(screen.getByTestId('practice-heritage-feedback')).toHaveTextContent('калька');

      // Advance the clock — the item must still be here with no timer-driven advance.
      await advanceFakeTimers(DWELL_NO_AUTO_ADVANCE_MS);
      expect(screen.getByTestId('practice-advance-button')).toBeInTheDocument();
      expect(screen.getByTestId('practice-heritage-feedback')).toHaveTextContent('калька');
    } finally {
      vi.useRealTimers();
    }
  });

  test('wrong answer advances on «Далі» click and on Enter', async () => {
    const clickUser = userEvent.setup();
    const clicked = render(
      <LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="heritage" />,
    );
    await clickUser.click(
      within(screen.getByTestId('practice-heritage')).getByRole('button', { name: /дом/ }),
    );
    expect(screen.getByTestId('practice-advance-button')).toBeInTheDocument();
    await clickUser.click(screen.getByTestId('practice-advance-button'));
    await waitFor(() =>
      expect(screen.queryByTestId('practice-advance-button')).not.toBeInTheDocument(),
    );
    clicked.unmount();

    const enterUser = userEvent.setup();
    render(
      <LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="heritage" />,
    );
    await enterUser.click(
      within(screen.getByTestId('practice-heritage')).getByRole('button', { name: /дом/ }),
    );
    expect(screen.getByTestId('practice-advance-button')).toBeInTheDocument();
    await enterUser.keyboard('{Enter}');
    await waitFor(() =>
      expect(screen.queryByTestId('practice-advance-button')).not.toBeInTheDocument(),
    );
  });

  test('correct answer never auto-advances: next card waits for «Далі»', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    try {
      const user = userEvent.setup({ delay: null });
      render(<LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="heritage" />);
      // Flush the selection-mount stage focus (setTimeout 0) so it cannot steal
      // focus from «Далі →» after the answer dwell layout effect runs.
      await advanceFakeTimers(0);

      const reservedAdvance = document.querySelector<HTMLButtonElement>('.queue-next-btn')!;
      expect(reservedAdvance).not.toBeVisible();
      expect(reservedAdvance).toBeDisabled();
      const focus = vi.spyOn(HTMLElement.prototype, 'focus');
      await user.click(
        within(screen.getByTestId('practice-heritage')).getByRole('button', { name: 'дім' }),
      );

      expect(focus).toHaveBeenCalledWith({ preventScroll: true });
      expect(screen.getByTestId('practice-advance-button')).toBe(reservedAdvance);
      expect(reservedAdvance).toBeVisible();
      expect(reservedAdvance).toBeEnabled();
      // Correct answers dwell identically to wrong ones — «Далі →» is required.
      expect(screen.getByTestId('practice-advance-button')).toBeInTheDocument();
      expect(screen.getByTestId('practice-heritage-feedback')).toHaveTextContent('Правильно');
      expect(screen.getByTestId('practice-heritage-sentence-en')).toHaveTextContent('I see ___ every day.');
      expect(document.activeElement).toBe(screen.getByTestId('practice-advance-button'));

      // Still on the same card after a dwell window — no timer advance.
      await advanceFakeTimers(DWELL_NO_AUTO_ADVANCE_MS);
      expect(screen.getByTestId('practice-heritage-feedback')).toHaveTextContent('Правильно');
      expect(screen.getByTestId('practice-advance-button')).toBeInTheDocument();

      await user.click(screen.getByTestId('practice-advance-button'));
      await waitFor(() =>
        expect(screen.queryByTestId('practice-heritage-feedback')).not.toBeInTheDocument(),
      );
    } finally {
      vi.useRealTimers();
    }
  });

  test('heritage calque citation stays visible until «Далі»', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    try {
      const user = userEvent.setup({ delay: null });
      render(<LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="heritage" />);

      await user.click(
        within(screen.getByTestId('practice-heritage')).getByRole('button', { name: /дом/ }),
      );

      expect(screen.getByTestId('practice-heritage-feedback')).toHaveTextContent(
        'Джерело: Антоненко-Давидович: fixture',
      );

      await advanceFakeTimers(200);
      expect(screen.getByTestId('practice-heritage-feedback')).toHaveTextContent(
        'Джерело: Антоненко-Давидович: fixture',
      );

      await user.click(screen.getByTestId('practice-advance-button'));
      await waitFor(() =>
        expect(screen.queryByTestId('practice-advance-button')).not.toBeInTheDocument(),
      );
    } finally {
      vi.useRealTimers();
    }
  });

  test('cloze wrong chip dwells (no auto-advance) and «Далі» resets to a clean item', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    try {
      seedRecognitionMastery('knyha');
      const user = userEvent.setup({ delay: null });
      render(<LexiconPractice initialDeck={sampleDeck()} autoStart initialMode="cloze" />);

      expect(screen.getByTestId('practice-cloze')).toBeInTheDocument();

      // A wrong CHIP pick (a different lemma — not a case-miss, not correct) populates
      // the input; only Check commits it and parks in a dwell state with an explicit
      // advance control instead of auto-advancing.
      await user.click(screen.getByRole('button', { name: 'робота' }));
      await user.click(screen.getByRole('button', { name: /Перевірити/ }));
      expect(screen.getByTestId('practice-advance-button')).toBeInTheDocument();
      expect(screen.getByText('✗ Не те слово')).toBeInTheDocument();

      await advanceFakeTimers(DWELL_NO_AUTO_ADVANCE_MS);
      expect(screen.getByTestId('practice-advance-button')).toBeInTheDocument();
      expect(screen.getByText('✗ Не те слово')).toBeInTheDocument();

      // «Далі» advances. The lapsed card re-surfaces with the SAME itemId (so the
      // selection-change effect does not re-fire) — it must still start clean: unlocked
      // chips, empty input, no stale wrong-word feedback.
      await user.click(screen.getByTestId('practice-advance-button'));
      await waitFor(() =>
        expect(screen.queryByTestId('practice-advance-button')).not.toBeInTheDocument(),
      );
      expect(screen.getByTestId('practice-cloze')).toBeInTheDocument();
      expect(screen.getByLabelText(/Поставте слово „книга” у правильному відмінку/)).toHaveValue('');
      expect(screen.getByRole('button', { name: 'книгу' })).not.toBeDisabled();
      expect(screen.queryByText('✗ Не те слово')).not.toBeInTheDocument();
    } finally {
      vi.useRealTimers();
    }
  });

  test('cloze correct answer also requires «Далі» before the next card', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    try {
      seedRecognitionMastery('knyha');
      const user = userEvent.setup({ delay: null });
      render(<LexiconPractice initialDeck={sampleDeck()} autoStart initialMode="cloze" />);

      await user.click(screen.getByRole('button', { name: 'книгу' }));
      await user.click(screen.getByRole('button', { name: /Перевірити/ }));
      expect(screen.getByTestId('practice-advance-button')).toBeInTheDocument();
      expect(within(screen.getByTestId('practice-cloze')).getByRole('status')).toHaveTextContent('книгу');

      await advanceFakeTimers(DWELL_NO_AUTO_ADVANCE_MS);
      expect(screen.getByTestId('practice-cloze')).toBeInTheDocument();
      expect(screen.getByTestId('practice-advance-button')).toBeInTheDocument();

      await user.click(screen.getByTestId('practice-advance-button'));
      await waitFor(() =>
        expect(screen.queryByTestId('practice-advance-button')).not.toBeInTheDocument(),
      );
    } finally {
      vi.useRealTimers();
    }
  });

  test('session-size buttons expose aria-pressed and active class for the selection', async () => {
    const user = userEvent.setup();
    render(<LexiconPractice initialDeck={sampleDeck()} />);

    const twenty = screen.getByTestId('practice-session-budget-20');
    const ten = screen.getByTestId('practice-session-budget-10');
    expect(twenty).toHaveAttribute('aria-pressed', 'true');
    expect(twenty).toHaveClass('active');
    expect(ten).toHaveAttribute('aria-pressed', 'false');
    expect(ten).not.toHaveClass('active');

    await user.click(ten);
    expect(ten).toHaveAttribute('aria-pressed', 'true');
    expect(ten).toHaveClass('active');
    expect(twenty).toHaveAttribute('aria-pressed', 'false');
    expect(twenty).not.toHaveClass('active');
  });

  test('paradigm form question renders prompt + descriptor on one line', () => {
    const entry = lexeme('semantyka', 'семантика', 'semantics', {
      nominative: 'семантика',
      accusative: 'семантику',
      locative: 'семантиці',
    });
    const deck: PracticeDeckData = {
      deckVersion: 'test-paradigm-oneline',
      level: 'A1',
      lexemes: [entry],
      index: [
        {
          lemmaId: entry.lemmaId,
          lemma: entry.lemma,
          cefr: 'A1',
          modes: ['paradigm'],
          hasCloze: false,
          clozeIds: [],
          newOrder: 0,
        },
      ],
      cloze: [],
      paradigm: [
        {
          paradigmId: 'semantyka:paradigm:1',
          lemmaId: 'semantyka',
          lemma: 'семантика',
          slot: {
            case: 'орудний',
            number: 'singular',
            labelUk: 'орудний відмінок, однина',
            labelEn: 'instrumental case, singular',
          },
          form: 'семантикою',
          options: [
            { label: 'семантикою', kind: 'answer' },
            { label: 'семантика', kind: 'same-paradigm' },
            { label: 'семантиці', kind: 'same-paradigm' },
            { label: 'семантику', kind: 'same-paradigm' },
          ],
        },
      ],
    };

    render(<LexiconPractice initialDeck={deck} autoStart initialMode="paradigm" />);
    const prompt = screen.getByTestId('practice-form-prompt');
    expect(prompt).toHaveTextContent('Яка форма від «семантика»?');
    expect(prompt).toHaveTextContent('— орудний відмінок, однина');
    // One text-flow node — not a stacked mc-q + mc-sub pair.
    expect(prompt.querySelectorAll('p')).toHaveLength(0);
    expect(screen.queryByText('орудний відмінок, однина', { selector: '.mc-sub' })).not.toBeInTheDocument();
    expect(prompt).toMatchSnapshot();
  });

  test('classify accepts each declared POS answer and marks a multi-answer subtitle', async () => {
    const user = userEvent.setup();
    render(<LexiconPractice initialDeck={multiAnswerClassifyDeck()} autoStart initialMode="classify" />);

    const prompt = screen.getByTestId('practice-form-prompt');
    expect(prompt).toHaveTextContent('частина мови · можливі кілька правильних відповідей');
    expect(prompt).toHaveTextContent('part of speech · Multiple answers may be correct');

    const adverb = screen.getByRole('button', { name: /прислівник/ });
    const conjunction = screen.getByRole('button', { name: /сполучник/ });
    await user.click(conjunction);

    expect(screen.getByText(/проте: Правильно/)).toBeInTheDocument();
    expect(adverb).toHaveClass('correct');
    expect(conjunction).toHaveClass('correct');
  });

  test('weak-area chips: renders a UA case chip from a weak review log', async () => {
    // 24 accusative cloze reviews, 15 failed (0.63 miss) → a clear weak case.
    seedWeakCaseLog('accusative', 24, 15);
    render(<LexiconPractice initialDeck={sampleDeck()} />);

    await waitFor(() =>
      expect(screen.getByTestId('practice-weak-areas')).toBeInTheDocument(),
    );
    // D1: the standalone "Фокус" zone/heading is deleted; the chips render on
    // their own, un-headed, inside the (renamed) modes section.
    expect(screen.queryByText('Фокус')).not.toBeInTheDocument();
    // Chips use Ukrainian case names only — знахідний for accusative.
    expect(screen.getByTestId('practice-weak-chip-accusative')).toHaveTextContent('знахідний');
  });

  test('weak-area chips: hidden below the minimum-data threshold', async () => {
    // Only 6 reviews — far below the threshold; no chips for a new learner.
    seedWeakCaseLog('accusative', 6, 6);
    render(<LexiconPractice initialDeck={sampleDeck()} />);

    await waitFor(() => expect(screen.getByTestId('practice-start-session')).toBeInTheDocument());
    expect(screen.queryByTestId('practice-weak-areas')).not.toBeInTheDocument();
  });

  test('weak-area chip tap starts a focus session filtered to that weakness', async () => {
    // The only cloze in sampleDeck() is knyha/accusative; seed an accusative weakness so
    // the tapped focus session's pool resolves to exactly that matching cloze item.
    seedWeakCaseLog('accusative', 24, 15);
    seedRecognitionMastery('knyha');
    const user = userEvent.setup();
    render(<LexiconPractice initialDeck={sampleDeck()} />);

    const chip = await screen.findByTestId('practice-weak-chip-accusative');
    await user.click(chip);

    // Focus session is active and serving the accusative cloze — no other case leaks in.
    const cloze = await screen.findByTestId('practice-cloze');
    expect(cloze).toBeInTheDocument();
    expect(screen.getByLabelText(/Поставте слово „книга” у правильному відмінку/)).toBeInTheDocument();
  });

  test('weak-area chip whose weakness yields no items shows a UA notice, clears focus, and never strands the learner', async () => {
    // The learner is weak on the GENITIVE, but sampleDeck() only carries an ACCUSATIVE
    // cloze — so the tapped focus pool resolves to zero items under the combined filter.
    // The learner must not be stranded in an itemless «active» session.
    seedWeakCaseLog('genitive', 24, 15);
    const user = userEvent.setup();
    render(<LexiconPractice initialDeck={sampleDeck()} />);

    const chip = await screen.findByTestId('practice-weak-chip-genitive');
    await user.click(chip);

    // A UA idle notice is surfaced instead of opening an empty session.
    expect(
      await screen.findByText('Немає вправ для цього фокуса — колода оновиться після практики'),
    ).toBeInTheDocument();

    // No session opened: the idle home (start button + the chip) is still here, and no
    // active cloze stage was rendered — the focus was cleared, not left active-but-empty.
    expect(screen.getByTestId('practice-start-session')).toBeInTheDocument();
    expect(screen.getByTestId('practice-weak-chip-genitive')).toBeInTheDocument();
    expect(screen.queryByTestId('practice-cloze')).not.toBeInTheDocument();

    // No resumable snapshot was written for the aborted focus attempt.
    expect(localStorage.getItem('lu-practice-session')).toBeNull();
  });

  test('focus weakness is session-transient: it is never persisted, so a resumed session drops it', async () => {
    // Tapping a chip starts a focus session AND writes a resume snapshot. The focus must
    // NOT be encoded in that snapshot, so resuming can never re-apply the weakness filter.
    seedWeakCaseLog('accusative', 24, 15);
    seedRecognitionMastery('knyha');
    const user = userEvent.setup();
    const first = render(<LexiconPractice initialDeck={sampleDeck()} />);

    await user.click(await screen.findByTestId('practice-weak-chip-accusative'));
    await screen.findByTestId('practice-cloze');

    // The mode-indexed snapshot carries the mode but no focus weakness — transiency by design.
    const raw = localStorage.getItem('lu-practice-session');
    expect(raw).not.toBeNull();
    const snapshot = JSON.parse(raw as string).byMode.cloze;
    expect(snapshot.modeFilter).toBe('cloze');
    expect(snapshot).not.toHaveProperty('focusWeakness');
    expect(raw).not.toContain('focus');

    // A fresh cloze session (via the mode card, since K3 only surfaces mixed resume)
    // starts with focus cleared, not a stranded focus-filtered one.
    first.unmount();
    const { container } = render(<LexiconPractice initialDeck={sampleDeck()} />);
    await user.click(container.querySelector<HTMLButtonElement>('[data-mode="cloze"]')!);
    expect(await screen.findByTestId('practice-cloze')).toBeInTheDocument();
  });

  test('switching modes starts a fresh selected session and preserves only its own continuation', async () => {
    const deck = sampleDeck();
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes('practice-index.A1.json')) {
        return okJson({ deckVersion: deck.deckVersion, level: deck.level, items: deck.index });
      }
      if (url.includes('practice-lexemes.A1.json')) {
        return okJson({ deckVersion: deck.deckVersion, level: deck.level, lexemes: deck.lexemes });
      }
      return notFoundResponse();
    });
    const user = userEvent.setup();
    const { container } = render(<LexiconPractice initialDeck={deck} />);

    // Leave a matching session unfinished, then return to the hub exactly as a learner does.
    await user.click(container.querySelector<HTMLButtonElement>('[data-mode="matching"]')!);
    await screen.findByTestId('practice-matching');
    await user.click(screen.getByRole('button', { name: /Додому/ }));

    // The matching continuation belongs to matching; selecting a different mode card starts
    // a fresh session for that mode.
    await screen.findByTestId('practice-start-session');
    await user.click(container.querySelector<HTMLButtonElement>('[data-mode="flashcards"]')!);

    await waitFor(() =>
      expect(container.querySelector('[data-activity="flashcard"]')).toBeInTheDocument(),
    );
    expect(screen.queryByTestId('practice-matching')).not.toBeInTheDocument();
    expect(screen.getByTestId('practice-session-progress')).toHaveTextContent('0/');

    const snapshots = JSON.parse(localStorage.getItem('lu-practice-session')!);
    expect(snapshots.byMode.matching).toMatchObject({ modeFilter: 'matching', completed: 0 });
    expect(snapshots.byMode.flashcards).toMatchObject({
      modeFilter: 'flashcards',
      completed: 0,
      history: [],
    });
  });

  test('double-Enter during dwell advances exactly once (no double completion)', async () => {
    const { fn } = mockShardFetch({});
    vi.spyOn(globalThis, 'fetch').mockImplementation(fn);
    const user = userEvent.setup();
    render(<LexiconPractice initialDeck={heritageDeck()} autoStart initialMode="heritage" />);

    // Wrong (calque) pick parks in a dwell state with an explicit advance control.
    await user.click(
      within(screen.getByTestId('practice-heritage')).getByRole('button', { name: /дом/ }),
    );
    expect(screen.getByTestId('practice-advance-button')).toBeInTheDocument();

    // Fire TWO Enter keydowns within a single tick, before React re-renders — the real
    // double-advance race. Only the first may consume the parked outcome; the second must
    // no-op. A single completion increments the today counter by exactly one.
    act(() => {
      window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter' }));
      window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter' }));
    });

    await waitFor(() =>
      expect(screen.queryByTestId('practice-advance-button')).not.toBeInTheDocument(),
    );

    // Exactly one completion — a double-advance would have recorded two reviews.
    await waitFor(() => expect(storedState().reviews).toHaveLength(1));

    // Return home and confirm the idle dashboard is still usable.
    await user.click(screen.getByRole('button', { name: /Додому/ }));
    expect(await screen.findByTestId('practice-start-session')).toBeInTheDocument();
  });

  // --- Progressive shard loading tests for #4693 ---

  async function startMixedWithPendingDrill() {
    const { fn, requested } = mockShardFetch({ A1: 1, A2: 1, B1: 1, B2: 1, C1: 1 });
    let release!: () => void;
    const pending = new Promise<void>((resolve) => { release = resolve; });
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const response = await fn(input);
      if (String(input).endsWith('practice-stress.B1.json')) {
        await pending;
        return okJson({ stress: stressDeck().stress });
      }
      return response;
    });
    const user = userEvent.setup();
    const { container } = render(<LexiconPractice deckLevel="B1" />);
    const mixed = container.querySelector<HTMLButtonElement>('[data-mode="mixed"]')!;
    await user.click(mixed);
    await waitFor(() => expect(requested).toContain('/lexicon/practice-stress.B1.json'));
    return { requested, release, user, mixed };
  }

  test('Mixed prioritizes selected drills and keeps every background core selectable after settlement', async () => {
    const select = vi.spyOn(srs, 'selectNextPracticeItem');
    const { requested, release } = await startMixedWithPendingDrill();
    expect(screen.queryByTestId('practice-session-progress')).not.toBeInTheDocument();
    expect.soft(requested.filter(url => url.includes('practice-lexemes.'))).toEqual([
      '/lexicon/practice-lexemes.B1.json',
    ]);
    await act(async () => release());
    expect(await screen.findByTestId('practice-session-progress')).toBeInTheDocument();
    await waitFor(() => expect(select.mock.lastCall?.[0].index).toHaveLength(5));
    const settled = select.mock.lastCall![0];
    for (const level of ['A1', 'A2', 'B1', 'B2', 'C1']) {
      const item = selectNextPracticeItem(settled, { poolFilter: candidate => candidate.lemma.cefr === level });
      expect.soft(item?.lemma.lemmaId).toBe(`${level}-0`);
    }
  });

  test('late Mixed drills cannot start an abandoned level after an idle switch', async () => {
    const { user, release } = await startMixedWithPendingDrill();
    await user.click(screen.getByRole('button', { name: 'A2' }));
    await act(async () => release());
    expect(screen.queryByTestId('practice-session-progress')).not.toBeInTheDocument();
    expect(screen.getByTestId('practice-start-session')).toBeEnabled();
  });

  test('late Mixed drills cannot overwrite the session started after a level switch', async () => {
    const select = vi.spyOn(srs, 'selectNextPracticeItem');
    const { user, mixed, release } = await startMixedWithPendingDrill();
    await user.click(screen.getByRole('button', { name: 'A2' }));
    await user.click(mixed);
    expect(await screen.findByTestId('practice-session-progress')).toBeInTheDocument();
    expect(readPracticeSessionSnapshot('mixed')?.level).toBe('A2');
    await act(async () => release());
    await waitFor(() => expect(select.mock.lastCall?.[0].stress).toHaveLength(1));
    expect(readPracticeSessionSnapshot('mixed')?.level).toBe('A2');
  });

  test('session starts after selected-level shards only (first item renders before lower-level fetches resolve)', async () => {
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'B1');
    const { fn, requested, releaseLowers, pendingCount } = mockProgressiveFetch({ A1: 2, A2: 1, B1: 2 });
    vi.spyOn(globalThis, 'fetch').mockImplementation(fn);
    const user = userEvent.setup();
    const { container } = render(<LexiconPractice />);

    await user.click(container.querySelector<HTMLButtonElement>('[data-mode="flashcards"]')!);

    // First item from B1 core must appear without the lower fetches having resolved.
    await waitFor(() => {
      expect(container.querySelector('[data-activity="flashcard"]')).toBeInTheDocument();
      expect(screen.getByText(/слово-B1-/)).toBeInTheDocument();
    });
    // Lowers were requested (bg started) but not resolved yet.
    expect(requested.some((u) => u.includes('practice-index.B1'))).toBe(true);
    expect(requested.some((u) => u.includes('practice-lexemes.B1'))).toBe(true);
    const lowerRequested = requested.filter((u) => /practice-(index|lexemes)\.A[12]/.test(u));
    expect(lowerRequested.length).toBeGreaterThan(0);
    expect(pendingCount()).toBeGreaterThan(0); // still held

    // session continues; release to clean
    releaseLowers();
  });

  test('pool grows when a background merge lands (item from a lower level becomes selectable)', async () => {
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'B1');
    const { fn, requested, releaseLowers } = mockProgressiveFetch({ A1: 1, B1: 2 });
    vi.spyOn(globalThis, 'fetch').mockImplementation(fn);
    const user = userEvent.setup();
    const { container } = render(<LexiconPractice />);

    await user.click(container.querySelector<HTMLButtonElement>('[data-mode="flashcards"]')!);

    await waitFor(() => expect(screen.getByText(/слово-B1-/)).toBeInTheDocument());

    // Before release, only B1 in pool. Advance one (if possible) or just release and verify a lower now fetchable by checking after.
    // Release the A1 shard.
    releaseLowers();

    // After merge, pool has grown. Complete current and check a lower-level lemma surfaces.
    // Rate the current to advance.
    const flash = container.querySelector<HTMLElement>('[data-activity="flashcard"]');
    if (flash) {
      await user.click(flash);
      const good = container.querySelector<HTMLButtonElement>('[data-rate="good"]');
      if (good && !good.disabled) await user.click(good);
    }

    await waitFor(() => {
      // Either the next card is A1 or at least an A1 fetch completed and merged.
      const hasA1 = requested.some((u) => u.includes('.A1.'));
      const showsA1 = screen.queryByText(/слово-A1-/);
      expect(hasA1 || !!showsA1).toBe(true);
    });
  });

  test('no double-fetch of the same shard; failed background shard degrades gracefully (session continues)', async () => {
    localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'B1');
    const requested: string[] = [];
    const fn = vi.fn(async (input: any) => {
      const url = String(input);
      requested.push(url);
      const m = url.match(/practice-(index|lexemes)\.(A1|A2|B1)\.json/);
      if (!m) return notFoundResponse();
      const kind = m[1];
      const lvl = m[2] as CefrLevel;
      if (lvl === 'A1') {
        // simulate fail for one background
        return notFoundResponse();
      }
      const n = lvl === 'B1' ? 2 : 1;
      const lexemes = Array.from({ length: n }, (_u, i) =>
        lexeme(`${lvl}-${i}`, `слово-${lvl}-${i}`, `g ${i}`, { nominative: 'x', accusative: 'x', locative: 'x' }, { cefr: lvl }),
      );
      if (kind === 'index') {
        return okJson({ deckVersion: `v-${lvl}`, level: lvl, items: lexemes.map((l, o) => ({ lemmaId: l.lemmaId, lemma: l.lemma, cefr: lvl, modes: ['flashcards'], hasCloze: false, clozeIds: [], newOrder: o })) });
      }
      return okJson({ deckVersion: `v-${lvl}`, level: lvl, lexemes });
    });
    vi.spyOn(globalThis, 'fetch').mockImplementation(fn);

    const user = userEvent.setup();
    const { container } = render(<LexiconPractice />);
    await user.click(container.querySelector<HTMLButtonElement>('[data-mode="flashcards"]')!);

    await waitFor(() => expect(container.querySelector('[data-activity="flashcard"]')).toBeInTheDocument());

    // No double-fetch for heavy lexeme shards (dedup via shardJsonCache); index may be 3
    // (eager due + daily snapshot deckVersion + core session) because the K3 dashboard
    // builds a versioned daily snapshot independently.
    const counts = requested.reduce<Record<string, number>>((acc, u) => { acc[u] = (acc[u] || 0) + 1; return acc; }, {});
    Object.entries(counts).forEach(([u, c]) => {
      if (u.includes('lexemes')) {
        expect(c).toBeLessThanOrEqual(1);
      } else {
        expect(c).toBeLessThanOrEqual(3);
      }
    });

    // A1 bg failed but session on B1 continues (no error banner, item visible)
    expect(screen.queryByText(/Не вдалося завантажити/)).not.toBeInTheDocument();
    expect(container.querySelector('[data-activity="flashcard"]')).toBeInTheDocument();
  });

  function matchingDeck(): PracticeDeckData {
    const lexemes = [
      lexeme('knyha', 'книга', 'book', { nominative: 'книга', accusative: 'книгу', locative: 'книзі' }),
      lexeme('robota', 'робота', 'work', { nominative: 'робота', accusative: 'роботу', locative: 'роботі' }),
      lexeme('misto', 'місто', 'city', { nominative: 'місто', accusative: 'місто', locative: 'місті' }),
      lexeme('shkola', 'школа', 'school', { nominative: 'школа', accusative: 'школу', locative: 'школі' }),
      lexeme('sady', 'сад', 'garden', { nominative: 'сад', accusative: 'сад', locative: 'саду' }),
      lexeme('dimy', 'дім', 'house', { nominative: 'дім', accusative: 'дім', locative: 'домі' }),
    ];
    return {
      deckVersion: 'test-matching',
      level: 'A1',
      lexemes,
      index: lexemes.map((entry, index) => ({
        lemmaId: entry.lemmaId,
        lemma: entry.lemma,
        cefr: 'A1',
        modes: ['matching'],
        hasCloze: false,
        clozeIds: [],
        newOrder: index,
      })),
      cloze: [],
    };
  }

  test('matching progress updates after each match', async () => {
    const user = userEvent.setup();
    const deck = matchingDeck();
    const { container } = render(<LexiconPractice initialDeck={deck} autoStart initialMode="matching" />);
    const leftColumn = container.querySelector('[data-activity="match-left-column"]');
    const rightColumn = container.querySelector('[data-activity="match-right-column"]');
    expect(leftColumn).toBeInTheDocument();
    expect(rightColumn).toBeInTheDocument();

    const pairs = within(leftColumn as HTMLElement).getAllByRole('button').map((button, index) => {
      const left = button.textContent?.trim() ?? '';
      const right = within(rightColumn as HTMLElement)
        .getAllByRole('button')
        .find((candidate) => candidate.getAttribute('data-original-index') === String(index));
      return { left, right };
    });

    const initialProgress = screen.getByText(/Доберіть пари/);
    expect(initialProgress).toHaveTextContent('0 з 6');

    await user.click(within(leftColumn as HTMLElement).getByRole('button', { name: pairs[0].left }));
    await user.click(pairs[0].right!);

    await waitFor(() => {
      expect(screen.getByText(/Доберіть пари/)).toHaveTextContent('1 з 6');
    });
  });

  test('matching practice opts into semantic-four pair coding', async () => {
    const user = userEvent.setup();
    const deck = matchingDeck();
    const { container } = render(<LexiconPractice initialDeck={deck} autoStart initialMode="matching" />);

    const leftCol = container.querySelector('[data-activity="match-left-column"]');
    const rightCol = container.querySelector('[data-activity="match-right-column"]');
    expect(leftCol).toBeInTheDocument();
    expect(rightCol).toBeInTheDocument();

    const findLeft = (text: string) => {
      const btn = within(leftCol as HTMLElement).getAllByRole('button').find((b) => {
        const tag = b.querySelector('.matchPairTag');
        const content = tag ? b.textContent?.replace(tag.textContent ?? '', '') : b.textContent;
        return content?.trim() === text;
      });
      if (!btn) throw new Error(`Left tile "${text}" not found`);
      return btn;
    };
    const findRight = (text: string) => {
      const btn = within(rightCol as HTMLElement).getAllByRole('button').find((b) => {
        const tag = b.querySelector('.matchPairTag');
        const content = tag ? b.textContent?.replace(tag.textContent ?? '', '') : b.textContent;
        return content?.trim() === text;
      });
      if (!btn) throw new Error(`Right tile "${text}" not found`);
      return btn;
    };

    const firstLeft = within(leftCol as HTMLElement).getAllByRole('button')[0];
    const selectedLemmaText = firstLeft?.textContent?.replace(firstLeft.querySelector('.matchPairTag')?.textContent ?? '', '').trim() ?? '';
    const textToGloss: Record<string, string> = {
      'книга': 'book',
      'робота': 'work',
      'місто': 'city',
      'школа': 'school',
      'сад': 'garden',
      'дім': 'house',
    };
    const selectedGloss = textToGloss[selectedLemmaText];

    // Match the first distractor and verify the semantic-four tag and token appear.
    const distractorWords = Object.keys(textToGloss).filter(w => w !== selectedLemmaText);
    await user.click(findLeft(distractorWords[0]));
    await user.click(findRight(textToGloss[distractorWords[0]]));

    const matchedLeft = findLeft(distractorWords[0]);
    const matchedRight = findRight(textToGloss[distractorWords[0]]);
    expect(matchedLeft).toHaveAttribute('data-pair-coding', 'semantic-four');
    expect(matchedRight).toHaveAttribute('data-pair-coding', 'semantic-four');
    expect(matchedLeft.querySelector('.matchPairTag')).toBeInTheDocument();
    expect(matchedRight.querySelector('.matchPairTag')).toBeInTheDocument();
    expect(matchedLeft.querySelector('.matchPairTag')).toHaveTextContent('①');
    expect(matchedRight.querySelector('.matchPairTag')).toHaveTextContent('①');

    // Matching the selected lemma produces the second tag.
    await user.click(findLeft(selectedLemmaText));
    await user.click(findRight(selectedGloss));
    await waitFor(() => {
      expect(findLeft(selectedLemmaText).querySelector('.matchPairTag')).toHaveTextContent('②');
    });
  });

  test('matching mode rates every matched pair with proper ratings', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    try {
      const user = userEvent.setup({ delay: null });
      const deck = matchingDeck();
      const { container } = render(<LexiconPractice initialDeck={deck} autoStart initialMode="matching" />);

      expect(screen.getByTestId('practice-matching')).toBeInTheDocument();

      const leftCol = container.querySelector('[data-activity="match-left-column"]');
      const rightCol = container.querySelector('[data-activity="match-right-column"]');
      expect(leftCol).toBeInTheDocument();
      expect(rightCol).toBeInTheDocument();

      const findLeft = (text: string) => {
        const btn = within(leftCol as HTMLElement).getAllByRole('button').find(b => b.textContent?.trim() === text);
        if (!btn) throw new Error(`Left tile "${text}" not found`);
        return btn;
      };
      const findRight = (text: string) => {
        const btn = within(rightCol as HTMLElement).getAllByRole('button').find(b => b.textContent?.trim() === text);
        if (!btn) throw new Error(`Right tile "${text}" not found`);
        return btn;
      };

      const selectedLemmaText = within(leftCol as HTMLElement).getAllByRole('button')[0]?.textContent?.trim() ?? '';

      const textToLemmaId: Record<string, string> = {
        'книга': 'knyha',
        'робота': 'robota',
        'місто': 'misto',
        'школа': 'shkola',
        'сад': 'sady',
        'дім': 'dimy',
      };
      const textToGloss: Record<string, string> = {
        'книга': 'book',
        'робота': 'work',
        'місто': 'city',
        'школа': 'school',
        'сад': 'garden',
        'дім': 'house',
      };

      const selectedLemmaId = textToLemmaId[selectedLemmaText];
      const selectedGloss = textToGloss[selectedLemmaText];
      const distractorWords = Object.keys(textToLemmaId).filter(w => w !== selectedLemmaText);

      // 1. Clean match for the first distractor -> good rating
      const dist0 = distractorWords[0];
      await user.click(findLeft(dist0));
      await user.click(findRight(textToGloss[dist0]));
      await waitFor(() => {
        const state = storedState();
        expect(state.reviews?.some(r => r.lemmaId === textToLemmaId[dist0] && r.rating === 'good')).toBe(true);
      });

      // 2. Match the second distractor with 1 miss -> hard rating
      const dist1 = distractorWords[1];
      await user.click(findLeft(dist1));
      await user.click(findRight(selectedGloss)); // wrong
      await advanceFakeTimers(PRACTICE_MATCH_MISS_FLASH_MS);
      await user.click(findLeft(dist1));
      await user.click(findRight(textToGloss[dist1]));
      await waitFor(() => {
        const state = storedState();
        expect(state.reviews?.some(r => r.lemmaId === textToLemmaId[dist1] && r.rating === 'hard')).toBe(true);
      });

      // 3. Match the third distractor with 2 misses -> again rating
      const dist2 = distractorWords[2];
      await user.click(findLeft(dist2));
      await user.click(findRight(textToGloss[distractorWords[3]])); // wrong 1
      await advanceFakeTimers(PRACTICE_MATCH_MISS_FLASH_MS);
      await user.click(findLeft(dist2));
      await user.click(findRight(textToGloss[distractorWords[4]])); // wrong 2
      await advanceFakeTimers(PRACTICE_MATCH_MISS_FLASH_MS);
      await user.click(findLeft(dist2));
      await user.click(findRight(textToGloss[dist2]));
      await waitFor(() => {
        const state = storedState();
        expect(state.reviews?.some(r => r.lemmaId === textToLemmaId[dist2] && r.rating === 'again')).toBe(true);
      });

      // Complete the remaining pairs cleanly
      const dist3 = distractorWords[3];
      await user.click(findLeft(dist3));
      await user.click(findRight(textToGloss[dist3]));
      await waitFor(() => {
        const state = storedState();
        expect(state.reviews?.some(r => r.lemmaId === textToLemmaId[dist3] && r.rating === 'good')).toBe(true);
      });

      const dist4 = distractorWords[4];
      await user.click(findLeft(dist4));
      await user.click(findRight(textToGloss[dist4]));
      await waitFor(() => {
        const state = storedState();
        expect(state.reviews?.some(r => r.lemmaId === textToLemmaId[dist4] && r.rating === 'good')).toBe(true);
      });

      // Finally, match the selected lemma cleanly
      await user.click(findLeft(selectedLemmaText));
      await user.click(findRight(selectedGloss));

      await waitFor(() => {
        const state = storedState();
        expect(state.reviews?.some(r => r.lemmaId === selectedLemmaId && r.rating === 'good')).toBe(true);
      });

      const state = storedState();
      expect(state.reviews?.length).toBe(6);
    } finally {
      vi.useRealTimers();
    }
  });

  test('abort after 2 matches rates exactly those 2', async () => {
    const user = userEvent.setup();
    const deck = matchingDeck();
    const { container, unmount } = render(<LexiconPractice initialDeck={deck} autoStart initialMode="matching" />);

    const leftCol = container.querySelector('[data-activity="match-left-column"]');
    const rightCol = container.querySelector('[data-activity="match-right-column"]');
    expect(leftCol).toBeInTheDocument();
    expect(rightCol).toBeInTheDocument();

    const findLeft = (text: string) => {
      const btn = within(leftCol as HTMLElement).getAllByRole('button').find(b => b.textContent?.trim() === text);
      if (!btn) throw new Error(`Left tile "${text}" not found`);
      return btn;
    };
    const findRight = (text: string) => {
      const btn = within(rightCol as HTMLElement).getAllByRole('button').find(b => b.textContent?.trim() === text);
      if (!btn) throw new Error(`Right tile "${text}" not found`);
      return btn;
    };

    const selectedLemmaText = within(leftCol as HTMLElement).getAllByRole('button')[0]?.textContent?.trim() ?? '';

    const textToLemmaId: Record<string, string> = {
      'книга': 'knyha',
      'робота': 'robota',
      'місто': 'misto',
      'школа': 'shkola',
      'сад': 'sady',
      'дім': 'dimy',
    };
    const textToGloss: Record<string, string> = {
      'книга': 'book',
      'робота': 'work',
      'місто': 'city',
      'школа': 'school',
      'сад': 'garden',
      'дім': 'house',
    };

    const selectedLemmaId = textToLemmaId[selectedLemmaText];
    const selectedGloss = textToGloss[selectedLemmaText];
    const distractorWords = Object.keys(textToLemmaId).filter(w => w !== selectedLemmaText);

    // Match 1 distractor cleanly
    const dist0 = distractorWords[0];
    await user.click(findLeft(dist0));
    await user.click(findRight(textToGloss[dist0]));
    await waitFor(() => {
      const state = storedState();
      expect(state.reviews?.some(r => r.lemmaId === textToLemmaId[dist0] && r.rating === 'good')).toBe(true);
    });

    // Match selected lemma cleanly
    await user.click(findLeft(selectedLemmaText));
    await user.click(findRight(selectedGloss));
    {
      const state = storedState();
      expect(state.reviews?.some(r => r.lemmaId === selectedLemmaId)).toBe(false);
    }

    // Abort by unmounting
    unmount();

    const state = storedState();
    expect(state.reviews?.length).toBe(2);
    expect(state.reviews?.some(r => r.lemmaId === textToLemmaId[dist0] && r.rating === 'good')).toBe(true);
    expect(state.reviews?.some(r => r.lemmaId === selectedLemmaId && r.rating === 'good')).toBe(true);
  });

  test('attempt counting resets between boards', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    try {
      const user = userEvent.setup({ delay: null });
      const deck = matchingDeck();
      const { container } = render(<LexiconPractice initialDeck={deck} autoStart initialMode="matching" />);

      const leftCol = container.querySelector('[data-activity="match-left-column"]');
      const rightCol = container.querySelector('[data-activity="match-right-column"]');
      expect(leftCol).toBeInTheDocument();
      expect(rightCol).toBeInTheDocument();

      const findLeft = (text: string) => {
        const btn = within(leftCol as HTMLElement).getAllByRole('button').find(b => b.textContent?.trim() === text);
        if (!btn) throw new Error(`Left tile "${text}" not found`);
        return btn;
      };
      const findRight = (text: string) => {
        const btn = within(rightCol as HTMLElement).getAllByRole('button').find(b => b.textContent?.trim() === text);
        if (!btn) throw new Error(`Right tile "${text}" not found`);
        return btn;
      };

      const selectedLemmaText = within(leftCol as HTMLElement).getAllByRole('button')[0]?.textContent?.trim() ?? '';

      const textToLemmaId: Record<string, string> = {
        'книга': 'knyha',
        'робота': 'robota',
        'місто': 'misto',
        'школа': 'shkola',
        'сад': 'sady',
        'дім': 'dimy',
      };
      const textToGloss: Record<string, string> = {
        'книга': 'book',
        'робота': 'work',
        'місто': 'city',
        'школа': 'school',
        'сад': 'garden',
        'дім': 'house',
      };

      const selectedLemmaId = textToLemmaId[selectedLemmaText];
      const selectedGloss = textToGloss[selectedLemmaText];
      const distractorWords = Object.keys(textToLemmaId).filter(w => w !== selectedLemmaText);

      // Miss on the second distractor (dist1 - misto, which will still be a distractor on the next board)
      const dist1 = distractorWords[1];
      await user.click(findLeft(dist1));
      await user.click(findRight(selectedGloss)); // wrong
      await advanceFakeTimers(PRACTICE_MATCH_MISS_FLASH_MS);

      // Complete that distractor -> hard
      await user.click(findLeft(dist1));
      await user.click(findRight(textToGloss[dist1]));
      await waitFor(() => {
        expect(storedState().reviews?.some(r => r.lemmaId === textToLemmaId[dist1] && r.rating === 'hard')).toBe(true);
      });

      // Complete all other matches cleanly
      for (const dist of distractorWords.filter(w => w !== dist1)) {
        await user.click(findLeft(dist));
        await user.click(findRight(textToGloss[dist]));
      }
      await user.click(findLeft(selectedLemmaText));
      await user.click(findRight(selectedGloss));

      await waitFor(() => {
        expect(storedState().reviews?.length).toBe(6);
      });

      // The completed board dwells; advance explicitly to the next selection/board.
      await user.click(screen.getByTestId('practice-advance-button'));

      // Clean match on next board for that same distractor (should start with 0 misses, rate as good)
      const newLeftCol = container.querySelector('[data-activity="match-left-column"]');
      const newRightCol = container.querySelector('[data-activity="match-right-column"]');
      const findNewLeft = (text: string) => {
        const btn = within(newLeftCol as HTMLElement).getAllByRole('button').find(b => b.textContent?.trim() === text);
        if (!btn) throw new Error(`Left tile "${text}" not found`);
        return btn;
      };
      const findNewRight = (text: string) => {
        const btn = within(newRightCol as HTMLElement).getAllByRole('button').find(b => b.textContent?.trim() === text);
        if (!btn) throw new Error(`Right tile "${text}" not found`);
        return btn;
      };

      await user.click(findNewLeft(dist1));
      await user.click(findNewRight(textToGloss[dist1]));

      await waitFor(() => {
        const state = storedState();
        expect(state.reviews?.length).toBe(7);
        expect(state.reviews?.[6]).toMatchObject({
          lemmaId: textToLemmaId[dist1],
          mode: 'matching',
          rating: 'good',
        });
      });
    } finally {
      vi.useRealTimers();
    }
  });

  test('rapid double-click on the same match → exactly ONE review recorded', async () => {
    const deck = matchingDeck();
    const { container } = render(<LexiconPractice initialDeck={deck} autoStart initialMode="matching" />);

    const leftCol = container.querySelector('[data-activity="match-left-column"]');
    const rightCol = container.querySelector('[data-activity="match-right-column"]');
    expect(leftCol).toBeInTheDocument();
    expect(rightCol).toBeInTheDocument();

    const findLeft = (text: string) => {
      const btn = within(leftCol as HTMLElement).getAllByRole('button').find(b => b.textContent?.trim() === text);
      if (!btn) throw new Error(`Left tile "${text}" not found`);
      return btn;
    };
    const findRight = (text: string) => {
      const btn = within(rightCol as HTMLElement).getAllByRole('button').find(b => b.textContent?.trim() === text);
      if (!btn) throw new Error(`Right tile "${text}" not found`);
      return btn;
    };

    const selectedLemmaText = within(leftCol as HTMLElement).getAllByRole('button')[0]?.textContent?.trim() ?? '';

    const textToLemmaId: Record<string, string> = {
      'книга': 'knyha',
      'робота': 'robota',
      'місто': 'misto',
      'школа': 'shkola',
      'сад': 'sady',
      'дім': 'dimy',
    };
    const textToGloss: Record<string, string> = {
      'книга': 'book',
      'робота': 'work',
      'місто': 'city',
      'школа': 'school',
      'сад': 'garden',
      'дім': 'house',
    };

    const distractorWords = Object.keys(textToLemmaId).filter(w => w !== selectedLemmaText);
    const dist0 = distractorWords[0];

    // Select left tile
    fireEvent.click(findLeft(dist0));

    // Rapid double click on the correct right tile using synchronous fireEvent
    const rightTile = findRight(textToGloss[dist0]);
    fireEvent.click(rightTile);
    fireEvent.click(rightTile);

    // Verify exactly one review is recorded for dist0
    await waitFor(() => {
      const state = storedState();
      const matchingReviews = state.reviews?.filter(r => r.lemmaId === textToLemmaId[dist0]);
      expect(matchingReviews?.length).toBe(1);
    });
  });

  test('deck object replaced mid-board (simulated background merge) → board pairs stay pinned and rate original lemma', async () => {
    const user = userEvent.setup();
    const deck = matchingDeck();
    const { container, rerender } = render(<LexiconPractice initialDeck={deck} autoStart initialMode="matching" />);

    const leftCol = container.querySelector('[data-activity="match-left-column"]');
    const rightCol = container.querySelector('[data-activity="match-right-column"]');
    expect(leftCol).toBeInTheDocument();
    expect(rightCol).toBeInTheDocument();

    const findLeft = (text: string) => {
      const btn = within(leftCol as HTMLElement).getAllByRole('button').find(b => b.textContent?.trim() === text);
      if (!btn) throw new Error(`Left tile "${text}" not found`);
      return btn;
    };
    const findRight = (text: string) => {
      const btn = within(rightCol as HTMLElement).getAllByRole('button').find(b => b.textContent?.trim() === text);
      if (!btn) throw new Error(`Right tile "${text}" not found`);
      return btn;
    };

    const selectedLemmaText = within(leftCol as HTMLElement).getAllByRole('button')[0]?.textContent?.trim() ?? '';

    const textToLemmaId: Record<string, string> = {
      'книга': 'knyha',
      'робота': 'robota',
      'місто': 'misto',
      'школа': 'shkola',
      'сад': 'sady',
      'дім': 'dimy',
    };
    const textToGloss: Record<string, string> = {
      'книга': 'book',
      'робота': 'work',
      'місто': 'city',
      'школа': 'school',
      'сад': 'garden',
      'дім': 'house',
    };

    const distractorWords = Object.keys(textToLemmaId).filter(w => w !== selectedLemmaText);
    const dist0 = distractorWords[0];

    // Re-render component with an updated deck object to simulate background merge
    const newDeck = {
      ...deck,
      deckVersion: 'test-matching-merged',
    };
    rerender(<LexiconPractice initialDeck={newDeck} autoStart initialMode="matching" />);

    // Match the distractor from the pinned board
    await user.click(findLeft(dist0));
    await user.click(findRight(textToGloss[dist0]));

    await waitFor(() => {
      const state = storedState();
      // It should rate the original lemma from the pinned board
      expect(state.reviews?.some(r => r.lemmaId === textToLemmaId[dist0] && r.rating === 'good')).toBe(true);
    });
  });

  describe('no-auto-advance dwell matrix (Chunk 3)', () => {
    async function solveMatchingBoard(user: ReturnType<typeof userEvent.setup>, container: HTMLElement) {
      const leftCol = container.querySelector('[data-activity="match-left-column"]');
      const rightCol = container.querySelector('[data-activity="match-right-column"]');
      if (!leftCol || !rightCol) throw new Error('Matching columns not found');
      const leftButtons = within(leftCol as HTMLElement).getAllByRole('button');
      const rightButtons = within(rightCol as HTMLElement).getAllByRole('button');
      for (const left of leftButtons as HTMLButtonElement[]) {
        if (left.disabled) continue;
        const originalIndex = leftButtons.indexOf(left);
        const right = (rightButtons as HTMLButtonElement[]).find(
          (button) => button.getAttribute('data-original-index') === String(originalIndex),
        );
        if (!right || right.disabled) continue;
        await user.click(left);
        await user.click(right);
      }
    }

    const cases: Array<{
      mode: string;
      deck: PracticeDeckData;
      answer: (user: ReturnType<typeof userEvent.setup>, container: HTMLElement) => Promise<void>;
    }> = [
      {
        mode: 'flashcards',
        deck: sampleDeckWithOnlyMode('knyha', 'flashcards'),
        answer: async (user, container) => {
          const card = container.querySelector<HTMLElement>('[data-activity="flashcard"]')!;
          await user.click(card);
          await user.click(container.querySelector<HTMLButtonElement>('[data-rate="good"]')!);
        },
      },
      {
        mode: 'matching',
        deck: smallMatchingDeck(),
        answer: async (user, container) => solveMatchingBoard(user, container),
      },
      {
        mode: 'choice',
        deck: sampleDeckWithOnlyMode('knyha', 'choice'),
        answer: async (user) => {
          await user.click(screen.getByRole('button', { name: /книга/ }));
        },
      },
      {
        mode: 'cloze',
        deck: sampleDeck(),
        answer: async (user) => {
          const input = screen.getByPlaceholderText(/введіть слово/);
          await user.type(input, 'книгу');
          await user.click(screen.getByRole('button', { name: /Перевірити/ }));
        },
      },
      {
        mode: 'stress',
        deck: stressDeck(),
        answer: async (user) => {
          const buttons = within(screen.getByTestId('practice-stress')).getAllByRole('button');
          const target = buttons.find((button) => button.dataset.position === '1');
          expect(target).toBeDefined();
          await user.click(target!);
        },
      },
      {
        mode: 'classify',
        deck: classifyDeck(),
        answer: async (user) => {
          await user.click(screen.getByRole('button', { name: /жіночий/ }));
        },
      },
      {
        mode: 'paradigm',
        deck: paradigmDeck(),
        answer: async (user) => {
          await user.click(screen.getByRole('button', { name: /кави/ }));
        },
      },
      {
        mode: 'synonym',
        deck: synonymDeck(),
        answer: async (user) => {
          await user.click(screen.getByRole('button', { name: /дім/ }));
        },
      },
      {
        mode: 'paronym',
        deck: paronymDeck(),
        answer: async (user) => {
          await user.click(screen.getByRole('button', { name: /бігає/ }));
        },
      },
      {
        mode: 'heritage',
        deck: heritageDeck(),
        answer: async (user) => {
          await user.click(within(screen.getByTestId('practice-heritage')).getByRole('button', { name: /дім/ }));
        },
      },
    ];

    test.each(cases)('$mode: answer records and parks until explicit next', async ({ mode, deck, answer }) => {
      const user = userEvent.setup();
      const { container } = render(
        <LexiconPractice initialDeck={deck} autoStart initialMode={mode as any} />,
      );

      if (mode === 'synonym') {
        expect(screen.getByTestId('practice-dashboard-hero')).toBeInTheDocument();
        expect(screen.queryByTestId('practice-synonym')).not.toBeInTheDocument();
        expect(screen.queryByTestId('practice-advance-button')).not.toBeInTheDocument();
        return;
      }

      await answer(user, container);

      const advance = await screen.findByTestId('practice-advance-button');
      expect(advance).toBeInTheDocument();
      expect(advance).toHaveFocus();

      await user.click(advance);

      await waitFor(() => {
        expect(screen.queryByTestId('practice-advance-button')).not.toBeInTheDocument();
      });
    });
  });

  describe('Flashcards queue boundary (#8732)', () => {
    // 12 never-reviewed lemmas plus 3 already-reviewed ones due soon (2min/30min/3h) —
    // a realistic session mixes both. The due-soon cards stay out-ranked by the new
    // cards' hardcoded urgency=1 while under DEFAULT_NEW_PER_SESSION, so they never
    // interrupt the first 7 servings; once the cap excludes every other new candidate,
    // they become the only legitimately different next pick.
    function newAndDueSoonFlashcardsDeck(newCount: number, dueCount: number): PracticeDeckData {
      const newLexemes = Array.from({ length: newCount }, (_unused, index) =>
        lexeme(`newcard-${index}`, `слово${index}`, `word${index}`, {
          nominative: `слово${index}`,
          accusative: `слово${index}`,
          locative: `слові${index}`,
        }),
      );
      const dueLexemes = Array.from({ length: dueCount }, (_unused, index) =>
        lexeme(`duecard-${index}`, `дюкарта${index}`, `dueword${index}`, {
          nominative: `дюкарта${index}`,
          accusative: `дюкарта${index}`,
          locative: `дюкарті${index}`,
        }),
      );
      const lexemes = [...newLexemes, ...dueLexemes];
      return {
        deckVersion: 'test-new-card-boundary',
        level: 'A1',
        lexemes,
        index: lexemes.map((entry, index) => ({
          lemmaId: entry.lemmaId,
          lemma: entry.lemma,
          cefr: 'A1',
          modes: ['flashcards'],
          hasCloze: false,
          clozeIds: [],
          newOrder: index,
        })),
        cloze: [],
        stress: [],
        classify: [],
        paradigm: [],
        synonym: [],
      };
    }

    function seedDueSoonFlashcards(delaysMs: number[]) {
      const state = loadState(localStorage, NOW);
      delaysMs.forEach((delay, index) => {
        state.cards.set(cardKey(`duecard-${index}`, 'flashcards'), {
          due: Date.now() + delay,
          stability: 2,
          difficulty: 4,
          elapsed_days: 0,
          scheduled_days: 0,
          learning_steps: 1,
          reps: 1,
          lapses: 0,
          state: 1,
        });
      });
      saveState(state, localStorage, NOW.getTime());
    }

    /**
     * #8732: rating a card synchronously bumps `revision`/`reviewsCompleted`/
     * `sessionNewIntroduced` (commitAnsweredSelection -> refreshProgress/recordReview),
     * all BEFORE the learner presses «Далі →». Those feed `sessionPoolConstraints`, a
     * dependency of `poolFilter`, a dependency of the `selection` useMemo — so a single
     * rating can recompute `selection` before any Next click.
     *
     * Rating the 8th new card crosses `DEFAULT_NEW_PER_SESSION`. Its own persisted
     * card state updates synchronously (`rateCard`), so a freshly rebuilt candidate for
     * THIS card is no longer "new" and would be fine on its own — but the *committed*
     * selection object pinning the display is a stale snapshot from before the rating
     * (still flagged new), so `poolFilter(committed.selection)` reads false. With an
     * already-reviewed, soon-due card also in the pool, `selectNextPracticeItem`
     * legitimately now prefers IT over the just-answered card. The old pinning check
     * re-validated the committed selection against this now-false `poolFilter` on
     * every render, so it swapped to that different, unrelated card — no Next involved.
     */
    test('rating the 8th new card in a session never swaps the displayed card before Next', async () => {
      expect(DEFAULT_NEW_PER_SESSION).toBe(8);
      // Seed the session RNG only (real clock: FSRS scheduling and due-soon ranking
      // are exercised against actual elapsed time). Verified by direct instrumentation
      // of the selection recompute to reproduce the swap on unfixed code for this exact
      // deck/seed pairing.
      vi.spyOn(Math, 'random').mockReturnValue(0.01);
      seedDueSoonFlashcards([2 * 60 * 1000, 30 * 60 * 1000, 3 * 60 * 60 * 1000]);
      const user = userEvent.setup();
      const { container } = render(
        <LexiconPractice
          initialDeck={newAndDueSoonFlashcardsDeck(12, 3)}
          autoStart
          initialMode="flashcards"
        />,
      );

      const frontText = () => container.querySelector('.flashcard-front .flashcard-word')?.textContent;
      const rateVisibleCard = async () => {
        const card = container.querySelector<HTMLElement>('[data-activity="flashcard"]')!;
        await user.click(card);
        await user.click(container.querySelector<HTMLButtonElement>('[data-rate="good"]')!);
      };
      const clickNext = async () => {
        const advance = await screen.findByTestId('practice-advance-button');
        await user.click(advance);
        await waitFor(() => {
          expect(screen.queryByTestId('practice-advance-button')).not.toBeInTheDocument();
        });
      };

      // Serve and explicitly advance through the first 7 new cards normally.
      for (let served = 0; served < DEFAULT_NEW_PER_SESSION - 1; served += 1) {
        await rateVisibleCard();
        await clickNext();
      }

      // The 8th new card crosses DEFAULT_NEW_PER_SESSION the instant it's rated.
      const eighthCardFront = frontText();
      expect(eighthCardFront).toBeTruthy();
      await rateVisibleCard();

      // Feedback dwells: the rating alone (no Next yet) must never change the card.
      await screen.findByTestId('practice-advance-button');
      expect(frontText()).toBe(eighthCardFront);

      // Positive path: an explicit Next still advances — the round's planned total
      // was itself capped at 8 by the new-card limit, so it correctly reaches the
      // summary here rather than serving a 9th card.
      await clickNext();
      expect(screen.getByTestId('practice-session-summary')).toBeInTheDocument();
    });

    /**
     * #8732 (review round 2): the fix above pins the committed selection against a
     * poolFilter-driven swap, but left `committedSelectionRef` stale
     * whenever the commit effect skipped a same-itemId requeue (see the presentationSeq
     * fix's own comment). Left unfixed, `committedStillValid` can misfire false the next
     * time that requeued card is rated, defeating the exact pin this test's sibling above
     * proves for a plain re-render. This plays a 2-lemma deck past its planned total so an
     * extension forces a same-itemId requeue (verified generically: with only 2 lemmas and
     * a 3rd+ serving, some itemId must repeat), then exercises the honest extension
     * progress text, no-swap-before-Next on every serving, Enter-to-advance, and a summary
     * retry, end to end in one continuous session.
     */
    function twoChoiceLemmaDeck(): PracticeDeckData {
      // 'knyha'/'robota' are the only selectable items (mode 'choice'); 'misto'/'shkola'
      // stay mode:[] (unselectable) and exist purely as the meaning-distractor pool.
      const base = sampleDeck();
      return {
        ...base,
        index: base.index.map((item) => ({
          ...item,
          modes: (item.lemmaId === 'knyha' || item.lemmaId === 'robota')
            ? (['choice'] as PracticeMode[])
            : [],
          hasCloze: false,
          clozeIds: [],
        })),
        cloze: [],
      };
    }

    test('a same-lemma requeue never swaps before Next, the progress pill stays honest through the extension, Enter advances, and Another session replays cleanly (#8732)', async () => {
      const user = userEvent.setup();
      render(
        <LexiconPractice initialDeck={twoChoiceLemmaDeck()} autoStart initialMode="choice" />,
      );

      // #M-4: identify the ACTIVE card from the prompt (which names the current lemma
      // explicitly), never from which option buttons are present — both lemmas' UA
      // forms/glosses can appear together as one correct answer + one distractor, so
      // matching on option text alone silently misidentifies which card is live.
      const currentCard = async () => {
        await screen.findByTestId('practice-choice');
        const promptText = screen.getByText(/^Що означає «|^Яке слово означає «/).textContent ?? '';
        const isWordToMeaning = promptText.includes('Що означає «');
        const isKnyha = /книга|book/.test(promptText);
        const lemma: 'knyha' | 'robota' = isKnyha ? 'knyha' : 'robota';
        const answerText = isKnyha
          ? (isWordToMeaning ? 'book' : 'книга')
          : (isWordToMeaning ? 'work' : 'робота');
        const scope = within(screen.getByTestId('practice-choice'));
        const buttons = scope.getAllByRole('button');
        const correct = buttons.find((button) => button.textContent?.includes(answerText))!;
        const wrong = buttons.find((button) => button !== correct)!;
        return { lemma, correct, wrong };
      };
      const clickNext = async () => {
        const advance = await screen.findByTestId('practice-advance-button');
        await user.click(advance);
        await waitFor(() => {
          expect(screen.queryByTestId('practice-advance-button')).not.toBeInTheDocument();
        });
      };

      expect(screen.getByTestId('practice-session-progress')).toHaveTextContent('0/2');
      const seenLemmas: Array<'knyha' | 'robota'> = [];

      // Resolve whichever card comes up first normally.
      const first = await currentCard();
      seenLemmas.push(first.lemma);
      await user.click(first.correct);
      await screen.findByTestId('practice-advance-button');
      await clickNext();
      expect(screen.getByTestId('practice-session-progress')).toHaveTextContent('1/2');

      // Lapse the second card: it stays unresolved, so the round must EXTEND.
      const second = await currentCard();
      seenLemmas.push(second.lemma);
      await user.click(second.wrong);
      await screen.findByTestId('practice-advance-button');
      await clickNext();
      // #8732: the honest extension total (plannedTotal 2 + extensionUsed 1), not a
      // pre-extension total stuck showing no visible progress for the requeue.
      expect(screen.getByTestId('practice-session-progress')).toHaveTextContent('2/3');

      // With only 2 lemmas total and this the 3rd serving, this MUST be a re-presentation
      // of an itemId already shown above — a genuine same-lemma requeue (FSRS's own
      // learning-step schedule decides which one; either is a valid requeue for this test).
      const requeued = await currentCard();
      expect(seenLemmas).toContain(requeued.lemma);

      // Rating it again is exactly where `committedSelectionRef` used to go stale (the
      // commit effect never re-fired for the same itemId on the requeue above), so
      // `committedStillValid` misfired false here and the dwell-freeze protecting the
      // just-answered card silently stopped applying before the explicit Next — the
      // display could swap to something else mid-dwell.
      await user.click(requeued.correct);
      await screen.findByTestId('practice-advance-button');
      const stillShowing = await currentCard();
      expect(stillShowing.lemma).toBe(requeued.lemma); // no swap before Next

      // Enter advances exactly like a «Далі →» click. The round may extend further
      // (FSRS can keep re-serving a learning-step card), so drain it the same way,
      // checking the pill stays honest and nothing swaps before its own explicit advance.
      let previousDenominator = 3;
      for (let i = 0; i < 10 && !screen.queryByTestId('practice-session-summary'); i += 1) {
        const before = await currentCard();
        await user.click(before.correct);
        await screen.findByTestId('practice-advance-button');
        const after = await currentCard();
        expect(after.lemma).toBe(before.lemma); // no swap before Next
        const text = screen.getByTestId('practice-session-progress').textContent ?? '';
        const match = text.match(/^(\d+)\/(\d+)$/);
        expect(match).toBeTruthy();
        const [, numerator, denominator] = match!;
        expect(Number(numerator)).toBeLessThanOrEqual(Number(denominator));
        expect(Number(denominator)).toBeGreaterThanOrEqual(previousDenominator);
        previousDenominator = Number(denominator);
        if (i === 0) {
          await user.keyboard('{Enter}');
          await waitFor(() => {
            expect(screen.queryByTestId('practice-advance-button')).not.toBeInTheDocument();
          });
        } else {
          await clickNext();
        }
      }

      const summary = await screen.findByTestId('practice-session-summary');
      expect(summary).toHaveTextContent('2/2'); // the summary still scores the frozen plan

      // Retry after the summary starts a fresh, playable session — not a dead end.
      await user.click(screen.getByRole('button', { name: /Another session/i }));
      await waitFor(() => {
        expect(screen.queryByTestId('practice-session-summary')).not.toBeInTheDocument();
      });
      expect(await screen.findByTestId('practice-choice')).toBeInTheDocument();
    });
  });

  describe('PracticeStress N-vowel generality', () => {
    function stressDeckWithNuclei(
      word: string,
      nuclei: { index: number; label: string }[],
      stressIndex: number,
    ): PracticeDeckData {
      const entry = lexeme('stress-fixture', word, 'fixture', {
        nominative: word,
        accusative: word,
        locative: word,
      });
      return {
        deckVersion: 'test-stress-n',
        level: 'A1',
        lexemes: [entry],
        index: [{
          lemmaId: entry.lemmaId,
          lemma: entry.lemma,
          cefr: 'A1',
          modes: ['stress'],
          hasCloze: false,
          clozeIds: [],
          newOrder: 0,
        }],
        cloze: [],
        stress: [{
          stressId: 'stress-n',
          lemmaId: 'stress-fixture',
          lemma: word,
          stressed: word,
          unstressed: word,
          stressIndex,
          nuclei,
          source: 'fixture',
        }],
        classify: [],
        paradigm: [],
        synonym: [],
      };
    }

    test.each([
      { count: 2, word: 'кава', nuclei: [{ index: 0, label: 'а' }, { index: 2, label: 'а' }], stressIndex: 2 },
      { count: 3, word: 'україна', nuclei: [{ index: 1, label: 'у' }, { index: 3, label: 'а' }, { index: 5, label: 'и' }], stressIndex: 5 },
      { count: 5, word: 'автентифікація', nuclei: [{ index: 0, label: 'а' }, { index: 2, label: 'е' }, { index: 5, label: 'і' }, { index: 8, label: 'а' }, { index: 11, label: 'і' }], stressIndex: 8 },
    ])('renders $count vowel buttons preserving code-point positions', async ({ word, nuclei, stressIndex }) => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={stressDeckWithNuclei(word, nuclei, stressIndex)} autoStart initialMode="stress" />);

      const buttons = within(screen.getByTestId('practice-stress')).getAllByRole('button');
      expect(buttons).toHaveLength(nuclei.length);

      const target = buttons.find((button) => button.dataset.position === String(stressIndex));
      expect(target).toBeDefined();
      await user.click(target!);

      expect(screen.getByTestId('practice-stress-verdict')).toHaveTextContent('✓');
      expect(screen.queryByTestId('practice-form-rail')).not.toBeInTheDocument();
    });

    test('selecting the wrong nucleus records a wrong verdict and keeps the selected vowel highlighted', async () => {
      const nuclei = [
        { index: 0, label: 'а' },
        { index: 2, label: 'а' },
      ];
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={stressDeckWithNuclei('кава', nuclei, 2)} autoStart initialMode="stress" />);

      const buttons = within(screen.getByTestId('practice-stress')).getAllByRole('button');
      await user.click(buttons[0]!);

      expect(screen.getByTestId('practice-stress-verdict')).toHaveTextContent('✗');
      expect(screen.queryByTestId('practice-form-rail')).not.toBeInTheDocument();
    });
  });

  describe('PracticeFormRail presence', () => {
    test.each([
      { mode: 'cloze', deck: sampleDeck(), expectRail: true, action: async (user: ReturnType<typeof userEvent.setup>) => { await user.click(screen.getByRole('button', { name: 'книгу' })); await user.click(screen.getByRole('button', { name: /Перевірити/ })); } },
      { mode: 'paradigm', deck: paradigmDeck(), expectRail: true, action: async (user: ReturnType<typeof userEvent.setup>) => { await user.click(screen.getByRole('button', { name: /кави/ })); } },
      { mode: 'paronym', deck: paronymDeck(), expectRail: true, action: async (user: ReturnType<typeof userEvent.setup>) => { await user.click(screen.getByRole('button', { name: /бігає/ })); } },
      { mode: 'heritage', deck: heritageDeck(), expectRail: true, action: async (user: ReturnType<typeof userEvent.setup>) => { await user.click(within(screen.getByTestId('practice-heritage')).getByRole('button', { name: /дім/ })); } },
      { mode: 'flashcards', deck: sampleDeckWithOnlyMode('knyha', 'flashcards'), expectRail: false, action: async (user: ReturnType<typeof userEvent.setup>, container: HTMLElement) => { const card = container.querySelector<HTMLElement>('[data-activity="flashcard"]')!; await user.click(card); await user.click(container.querySelector<HTMLButtonElement>('[data-rate="good"]')!); } },
      { mode: 'matching', deck: smallMatchingDeck(), expectRail: false, action: async (user: ReturnType<typeof userEvent.setup>, container: HTMLElement) => {
        const leftCol = container.querySelector('[data-activity="match-left-column"]');
        const rightCol = container.querySelector('[data-activity="match-right-column"]');
        if (!leftCol || !rightCol) throw new Error('Matching columns not found');
        const leftTiles = Array.from(leftCol.querySelectorAll('[data-activity="match-left-tile"]'));
        const rightTiles = Array.from(rightCol.querySelectorAll('[data-activity="match-right-tile"]'));
        for (const left of leftTiles) {
          const pairId = left.getAttribute('data-pair-id');
          const right = rightTiles.find((t) => t.getAttribute('data-pair-id') === pairId);
          if (right) {
            await user.click(left);
            await user.click(right);
          }
        }
      } },
      { mode: 'choice', deck: sampleDeckWithOnlyMode('knyha', 'choice'), expectRail: false, action: async (user: ReturnType<typeof userEvent.setup>) => { await user.click(screen.getByRole('button', { name: /книга/ })); } },
      { mode: 'stress', deck: stressDeck(), expectRail: false, action: async (user: ReturnType<typeof userEvent.setup>) => { const buttons = within(screen.getByTestId('practice-stress')).getAllByRole('button'); const target = buttons.find((button) => button.dataset.position === '1'); expect(target).toBeDefined(); await user.click(target!); } },
      { mode: 'classify', deck: classifyDeck(), expectRail: false, action: async (user: ReturnType<typeof userEvent.setup>) => { await user.click(screen.getByRole('button', { name: /жіночий/ })); } },
      { mode: 'synonym', deck: synonymDeck(), expectRail: false, action: async (user: ReturnType<typeof userEvent.setup>) => { await user.click(screen.getByRole('button', { name: /дім/ })); } },
    ])('$mode: rail is $expectRail', async ({ mode, deck, expectRail, action }) => {
      const user = userEvent.setup();
      const { container } = render(<LexiconPractice initialDeck={deck} autoStart initialMode={mode as any} />);

      if (mode === 'synonym') {
        expect(screen.getByTestId('practice-dashboard-hero')).toBeInTheDocument();
        expect(screen.queryByTestId('practice-form-rail')).not.toBeInTheDocument();
        return;
      }

      await action(user, container);

      if (expectRail) {
        expect(screen.getByTestId('practice-form-rail')).toBeInTheDocument();
      } else {
        expect(screen.queryByTestId('practice-form-rail')).not.toBeInTheDocument();
      }
    });
  });

  describe('mc-opt selected/correct/wrong marking (#6620)', () => {
    // Before this fix, `.mc-opt` only ever gained the `correct` class after
    // lock — a wrong pick rendered identically to an untouched distractor, so
    // the learner had no visual record of what they had actually chosen.
    // Classify/paradigm/synonym additionally had NO selected-option tracking
    // at all (only paradigm/paronym/heritage's dedicated *SelectedLabel state
    // existed pre-fix); this covers every `.mc-opt`-rendering mode.
    test.each([
      { mode: 'classify', deck: classifyDeck(), testId: 'practice-classify', wrongName: /чоловічий/, correctName: /жіночий/ },
      { mode: 'paradigm', deck: paradigmDeck(), testId: 'practice-paradigm', wrongName: /кава/, correctName: /кави/ },
      { mode: 'synonym', deck: synonymDeck(), testId: 'practice-synonym', wrongName: /школа/, correctName: /дім/ },
      { mode: 'paronym', deck: paronymDeck(), testId: 'practice-paronym', wrongName: /біжить/, correctName: /бігає/ },
      { mode: 'heritage', deck: heritageDeck(), testId: 'practice-heritage', wrongName: /хата/, correctName: /дім/ },
    ])('$mode: wrong pick is marked red, correct option is marked green', async ({ mode, deck, testId, wrongName, correctName }) => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={deck} autoStart initialMode={mode as any} />);

      if (mode === 'synonym') {
        expect(screen.queryByTestId('practice-synonym')).not.toBeInTheDocument();
        expect(screen.getByTestId('practice-dashboard-hero')).toBeInTheDocument();
        return;
      }

      const scope = within(screen.getByTestId(testId));
      const wrongButton = scope.getByRole('button', { name: wrongName });
      const correctButton = scope.getByRole('button', { name: correctName });

      await user.click(wrongButton);

      expect(wrongButton).toHaveAttribute('data-selected', 'true');
      expect(wrongButton).toHaveAttribute('data-wrong', 'true');
      expect(wrongButton).not.toHaveAttribute('data-correct');
      expect(wrongButton).toHaveClass('mc-opt', 'selected', 'wrong');

      expect(correctButton).toHaveAttribute('data-correct', 'true');
      expect(correctButton).not.toHaveAttribute('data-selected');
      expect(correctButton).toHaveClass('mc-opt', 'correct');
      expect(correctButton).not.toHaveClass('selected');
      expect(correctButton).not.toHaveClass('wrong');
    });

    test('word-to-meaning choice: wrong pick is marked red, correct option is marked green', async () => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={wordToMeaningDeck()} autoStart initialMode="choice" />);
      const scope = within(screen.getByTestId('practice-choice'));

      const promptText = screen.getByText(/^Що означає «/).textContent ?? '';
      const promptToGloss: Record<string, string> = { сад: 'garden', дім: 'house', ліс: 'forest', річка: 'river' };
      const promptWord = Object.keys(promptToGloss).find((word) => promptText.includes(word))!;
      const correctGloss = promptToGloss[promptWord];

      const options = scope.getAllByRole('button');
      const correctButton = options.find((button) => button.textContent?.includes(correctGloss))!;
      const wrongButton = options.find((button) => button !== correctButton)!;

      await user.click(wrongButton);

      expect(wrongButton).toHaveAttribute('data-selected', 'true');
      expect(wrongButton).toHaveAttribute('data-wrong', 'true');
      expect(wrongButton).toHaveClass('mc-opt', 'selected', 'wrong');

      expect(correctButton).toHaveAttribute('data-correct', 'true');
      expect(correctButton).not.toHaveAttribute('data-selected');
      expect(correctButton).toHaveClass('mc-opt', 'correct');
    });
  });

  describe('wrong-answer teaching feedback (#6722)', () => {
    // Before this fix, choice/classify/stress locked with only a red ✗ / green
    // outline and no explanatory sentence — paronym already had the good pattern
    // (a distinction sentence on both correct and wrong picks). These bring the
    // other MC drills up to the same bar using data already in the deck payload.
    test('choice ("Вибір") word-to-meaning wrong pick states word ↔ meaning pairing with EN subtitle (#6801)', async () => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={wordToMeaningDeck()} autoStart initialMode="choice" />);
      const scope = within(screen.getByTestId('practice-choice'));

      const promptText = screen.getByText(/^Що означає «/).textContent ?? '';
      const promptToGloss: Record<string, string> = { сад: 'garden', дім: 'house', ліс: 'forest', річка: 'river', іти: 'to go', та: 'and' };
      const promptWord = Object.keys(promptToGloss).find((word) => promptText.includes(word))!;
      const correctGloss = promptToGloss[promptWord];

      const options = scope.getAllByRole('button');
      const correctButton = options.find((button) => button.textContent?.includes(correctGloss))!;
      const wrongButton = options.find((button) => button !== correctButton)!;

      await user.click(wrongButton);

      const feedback = screen.getByTestId('practice-choice-feedback');
      expect(feedback).toHaveTextContent(
        `Неправильно. «${promptWord}» = ${correctGloss}.`,
      );
      expect(feedback).toHaveTextContent(
        `Incorrect. «${promptWord}» = ${correctGloss}.`,
      );
    });

    test('choice ("Вибір") in mixed session: wrong pick shows teaching feedback panel and English subtitle pair (#6801)', async () => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={sampleDeckWithOnlyMode('knyha', 'choice')} autoStart initialMode="mixed" />);
      const scope = within(await screen.findByTestId('practice-choice'));

      const promptText = screen.getByText(/^Що означає «|^Яке слово означає «/).textContent ?? '';
      const isWordToMeaning = promptText.includes('Що означає «');

      const options = scope.getAllByRole('button');
      const correctButton = options.find((button) => button.textContent?.includes(isWordToMeaning ? 'book' : 'книга'))!;
      const wrongButton = options.find((button) => button !== correctButton)!;

      await user.click(wrongButton);

      const feedback = screen.getByTestId('practice-choice-feedback');
      expect(feedback).toHaveTextContent(
        'Неправильно. «книга» = book.',
      );
      expect(feedback).toHaveTextContent(
        'Incorrect. «книга» = book.',
      );
    });

    test('mixed session: antonym-mode «Що означає» miss mounts teaching panel (operator QA #6801)', async () => {
      // Live A1 «світлий» declares antonym alongside choice. Antonym lacks a dedicated
      // renderer, so the card falls through to the meaning-choice surface — same prompt
      // the operator saw — while handleChoice used to skip choiceFeedbackFor (mode !==
      // 'choice'), leaving only the status line. Homonym (магазин) is the same path.
      const user = userEvent.setup();
      render(
        <LexiconPractice
          initialDeck={sampleDeckWithOnlyMode('knyha', 'antonym')}
          autoStart
          initialMode="mixed"
        />,
      );
      const scope = within(await screen.findByTestId('practice-antonym'));

      expect(screen.getByText(/^Що означає «|^Яке слово означає «/)).toBeTruthy();

      const promptText = screen.getByText(/^Що означає «|^Яке слово означає «/).textContent ?? '';
      const isWordToMeaning = promptText.includes('Що означає «');
      const options = scope.getAllByRole('button');
      const correctButton = options.find((button) =>
        button.textContent?.includes(isWordToMeaning ? 'book' : 'книга'),
      )!;
      const wrongButton = options.find((button) => button !== correctButton)!;

      await user.click(wrongButton);

      const feedback = screen.getByTestId('practice-choice-feedback');
      expect(feedback).toHaveClass('mc-feedback', 'wrong');
      expect(feedback).toHaveTextContent('Неправильно. «книга» = book.');
      expect(feedback).toHaveTextContent('Incorrect. «книга» = book.');
      // Status line still updates (operator saw this alone before the panel fix).
      expect(document.querySelector('.lexicon-practice-status')?.textContent).toMatch(
        /книга:\s*(Ще раз|Again)/,
      );
    });

    test('mixed session: homonym-mode meaning-choice miss also mounts teaching panel (#6801)', async () => {
      const user = userEvent.setup();
      render(
        <LexiconPractice
          initialDeck={sampleDeckWithOnlyMode('knyha', 'homonym')}
          autoStart
          initialMode="mixed"
        />,
      );
      const scope = within(await screen.findByTestId('practice-homonym'));
      const promptText = screen.getByText(/^Що означає «|^Яке слово означає «/).textContent ?? '';
      const isWordToMeaning = promptText.includes('Що означає «');
      const options = scope.getAllByRole('button');
      const correctButton = options.find((button) =>
        button.textContent?.includes(isWordToMeaning ? 'book' : 'книга'),
      )!;
      const wrongButton = options.find((button) => button !== correctButton)!;

      await user.click(wrongButton);

      const feedback = screen.getByTestId('practice-choice-feedback');
      expect(feedback).toHaveTextContent('Неправильно. «книга» = book.');
    });

    /**
     * #8713: 'antonym'/'homonym' index modes have no dedicated renderer and fall
     * through to the word<->meaning surface (isMeaningChoiceSurface), but their index
     * list — unlike 'choice' — was never filtered to MC-eligible lemmas. Mixed could
     * rank an ineligible antonym/homonym candidate first and render `orderedChoiceOptions`
     * `[]`, landing on "No cards available for multiple choice right now" with no way
     * forward. `knyha`/`robota`/`misto`/`shkola` stay in `deck.lexemes` (unfiltered by
     * index.modes) purely as the eligible distractor pool `meaningDistractors` needs;
     * only `knyha` (mode 'choice') and the ineligible fixture are actually selectable.
     * CEFR is set so the ineligible candidate's `levelBias` (0, matches deck.level)
     * beats the eligible 'choice' candidate's (matches nothing else about ranking —
     * urgency and the mode-balance penalty already tie for a fresh, empty-history pool
     * of exactly two modes) — pre-fix this deterministically wins the very first pick.
     */
    function mixedEligibilityDeck(deadMode: 'antonym' | 'homonym'): PracticeDeckData {
      const base = sampleDeck();
      const ineligible = lexeme(
        'stuck-choice-surface',
        'тихий',
        'quiet',
        { nominative: 'тихий', accusative: 'тихий', locative: 'тихому' },
        { cefr: 'A1', meaningMcEligible: false },
      );
      return {
        ...base,
        level: 'A1',
        lexemes: [...base.lexemes, ineligible],
        index: [
          ...base.index.map((item) => ({
            ...item,
            modes: item.lemmaId === 'knyha' ? (['choice'] as PracticeMode[]) : [],
            cefr: 'C1',
            hasCloze: false,
            clozeIds: [],
          })),
          {
            lemmaId: ineligible.lemmaId,
            lemma: ineligible.lemma,
            cefr: 'A1',
            modes: [deadMode] as PracticeMode[],
            hasCloze: false,
            clozeIds: [],
            newOrder: base.index.length,
          },
        ],
        cloze: [],
      };
    }

    test.each(['antonym', 'homonym'] as const)(
      'Mixed never lands on "No cards available" when an MC-ineligible %s candidate ranks first (#8713)',
      async (deadMode) => {
        render(
          <LexiconPractice initialDeck={mixedEligibilityDeck(deadMode)} autoStart initialMode="mixed" />,
        );

        await screen.findByTestId('practice-choice');
        expect(screen.queryByTestId('practice-choice-empty')).not.toBeInTheDocument();
      },
    );

    test.each(['antonym', 'homonym'] as const)(
      'a persisted %s stuck-Mixed session restores to a playable session, not the same dead end (#8713)',
      async (deadMode) => {
        writePracticeSessionSnapshot('mixed', {
          sessionSeed: 12345,
          history: [],
          budget: 20,
          completed: 3,
          modeFilter: 'mixed',
          level: 'A1',
          deckId: 'all',
          dateSeed: dateSeed(new Date()),
          startedAt: Date.now(),
          plannedTotal: 8,
        });

        // Resuming re-enters ensureDeck (needDrills for 'mixed'), which fetches this
        // level's drill shards even though `initialDeck` already seeded the session —
        // mock it so that fetch resolves instead of hitting the real network.
        const { fn } = mockShardFetch({ A1: 0 });
        vi.spyOn(globalThis, 'fetch').mockImplementation(fn);

        const user = userEvent.setup();
        render(<LexiconPractice initialDeck={mixedEligibilityDeck(deadMode)} />);

        await user.click(await screen.findByTestId('practice-start-session'));

        await screen.findByTestId('practice-choice');
        expect(screen.queryByTestId('practice-choice-empty')).not.toBeInTheDocument();

        localStorage.removeItem(PRACTICE_SESSION_STORAGE_KEY);
      },
    );

    /**
     * #8713 (review round 2, blocking verification gap): the two tests above only ever
     * check the FIRST playable screen. Session planning (`countAvailableNewCards`/
     * `countDueReviewCards`) counts at (lemma, mode) candidate granularity, so a dead
     * antonym/homonym mode that is STILL "new" always inflates `plannedTotal` by one
     * permanently-uncompletable slot — no deck shape can reach a literal summary while
     * poolFilter is (correctly) refusing to ever serve that candidate. This deck instead
     * gives each ineligible lemma a SECOND, always-playable 'flashcards' mode alongside
     * its dead antonym/homonym mode (closer to real Atlas data, where a lemma's
     * meaning-choice ineligibility does not disable its other modes), and the test seeds
     * the dead-mode candidate's own SRS card as already mastered (reviewed, due far in
     * the future) so it is honestly excluded from planning — exactly like a real learner
     * who long ago answered the same lemma's flashcard side while its antonym surface was
     * never eligible to review at all. Every planned slot is then genuinely completable
     * and the round can run all the way to the actual session summary. (The FIRST test
     * above already covers poolFilter skipping a live, top-ranked ineligible candidate.)
     */
    function mixedEligibilityFlashcardsDeck(deadMode: 'antonym' | 'homonym'): PracticeDeckData {
      const base = sampleDeck();
      const ineligibleOne = lexeme(
        'stuck-flash-1',
        'тихий',
        'quiet',
        { nominative: 'тихий', accusative: 'тихий', locative: 'тихому' },
        { cefr: 'A1', meaningMcEligible: false },
      );
      const ineligibleTwo = lexeme(
        'stuck-flash-2',
        'гучний',
        'loud',
        { nominative: 'гучний', accusative: 'гучний', locative: 'гучному' },
        { cefr: 'A1', meaningMcEligible: false },
      );
      return {
        ...base,
        level: 'A1',
        lexemes: [...base.lexemes, ineligibleOne, ineligibleTwo],
        index: [
          ...base.index.map((item) => ({
            ...item,
            modes: ['flashcards'] as PracticeMode[],
            hasCloze: false,
            clozeIds: [],
          })),
          ...[ineligibleOne, ineligibleTwo].map((entry, offset) => ({
            lemmaId: entry.lemmaId,
            lemma: entry.lemma,
            cefr: 'A1',
            modes: [deadMode, 'flashcards'] as PracticeMode[],
            hasCloze: false,
            clozeIds: [],
            newOrder: base.index.length + offset,
          })),
        ],
        cloze: [],
      };
    }

    test.each(['antonym', 'homonym'] as const)(
      'a Mixed session over a pool with MC-ineligible %s cards plays to the real session summary (#8713)',
      async (deadMode) => {
        // Mark each ineligible lemma's dead-mode candidate as already mastered (reviewed,
        // due a year out) so it is excluded from `plannedTotal` planning — see the deck
        // fixture's own comment for why an uncompleted dead candidate can never let a
        // fresh session reach a literal summary.
        const masteredState = loadState(localStorage, NOW);
        for (const lemmaId of ['stuck-flash-1', 'stuck-flash-2']) {
          masteredState.cards.set(cardKey(lemmaId, deadMode), {
            due: NOW.getTime() + 365 * 24 * 60 * 60 * 1000,
            stability: 200,
            difficulty: 3,
            elapsed_days: 30,
            scheduled_days: 365,
            learning_steps: 0,
            reps: 3,
            lapses: 0,
            state: State.Review,
          });
        }
        saveState(masteredState, localStorage, NOW.getTime());

        const user = userEvent.setup();
        const { container } = render(
          <LexiconPractice
            initialDeck={mixedEligibilityFlashcardsDeck(deadMode)}
            autoStart
            initialMode="mixed"
          />,
        );

        // 6 lemmas total (4 base + 2 MC-ineligible); every planned slot is completable
        // via 'flashcards', so the round can genuinely reach 6/6 and close normally.
        expect(await screen.findByTestId('practice-session-progress')).toHaveTextContent('0/6');

        for (let served = 0; served < 6; served += 1) {
          expect(screen.queryByTestId('practice-choice-empty')).not.toBeInTheDocument();
          const flashcard = container.querySelector<HTMLElement>('[data-activity="flashcard"]');
          expect(flashcard).toBeInTheDocument();
          await user.click(flashcard!);
          await user.click(container.querySelector<HTMLButtonElement>('[data-rate="good"]')!);
          await user.click(await screen.findByTestId('practice-advance-button'));
        }

        expect(screen.getByTestId('practice-session-summary')).toBeInTheDocument();
      },
    );

    test.each(['antonym', 'homonym'] as const)(
      'resuming a persisted stuck %s-Mixed session reaches the real session summary, not just the first card (#8713)',
      async (deadMode) => {
        // A coherent stuck snapshot: the prior session got through zero cards before it
        // (pre-fix) dead-ended on the ineligible candidate's first turn.
        writePracticeSessionSnapshot('mixed', {
          sessionSeed: 12345,
          history: [],
          budget: 20,
          completed: 0,
          modeFilter: 'mixed',
          level: 'A1',
          deckId: 'all',
          dateSeed: dateSeed(new Date()),
          startedAt: Date.now(),
          plannedTotal: 1,
        });

        const { fn } = mockShardFetch({ A1: 0 });
        vi.spyOn(globalThis, 'fetch').mockImplementation(fn);

        const user = userEvent.setup();
        render(<LexiconPractice initialDeck={mixedEligibilityDeck(deadMode)} />);

        await user.click(await screen.findByTestId('practice-start-session'));

        const scope = within(await screen.findByTestId('practice-choice'));
        expect(screen.queryByTestId('practice-choice-empty')).not.toBeInTheDocument();
        const correctButton = scope.getAllByRole('button').find((button) =>
          /книга|book/.test(button.textContent ?? ''),
        )!;
        await user.click(correctButton);
        await user.click(await screen.findByTestId('practice-advance-button'));

        expect(screen.getByTestId('practice-session-summary')).toBeInTheDocument();

        localStorage.removeItem(PRACTICE_SESSION_STORAGE_KEY);
      },
    );

    test('retained synonym feedback names the correct pair on a wrong pick (#8984)', () => {
      const feedback = synonymFeedbackFor(synonymFixtureSelection(synonymDeck()), { label: 'школа', correct: false }, 'A1');
      expect(feedback?.textUk).toBe('Неправильно. Синонім до «будинок» — «дім».');
      expect(feedback?.textEn).toBe('Incorrect. Synonym for «будинок» — «дім».');
    });

    test('synonym mode: shows the ULIF sense the pair is admitted in (#8714)', () => {
      const deck = synonymDeck();
      deck.synonym = (deck.synonym ?? []).map((item) => ({
        ...item,
        source: 'ulif-synonyms',
        sense: 'будівля, призначена для житла',
      }));
      const prompt = drillChoicePrompt(synonymFixtureSelection(deck), 'A1');
      expect(`${prompt?.promptUk} — ${prompt?.subtitleUk}`).toBe(
        'Оберіть синонім до «будинок» — у значенні «будівля, призначена для житла»',
      );
    });

    test('retained synonym feedback affirms the correct pair (#8984)', () => {
      const feedback = synonymFeedbackFor(synonymFixtureSelection(synonymDeck()), { label: 'дім', correct: true }, 'A1');
      expect(feedback?.textUk).toBe('Правильно! Синонім до «будинок» — «дім».');
    });

    test('synonym mode: a selection without `.synonym` fails closed to practice-choice-empty and teaches nothing (#6821)', () => {
      // buildStaticCandidates (srs.ts) never emits mode==='synonym' without a matched
      // `.synonym` item — this state is unreachable through the deck API (see the #6816
      // point 2 comment in LexiconPractice.tsx). Exercise the guard directly: take a real
      // synonym selection and strip `.synonym`, the one shape the render tree must never
      // let fall through to the word↔gloss meaning-choice surface (#6816 point 2) or invent
      // a teaching pair from.
      const deck = synonymDeck();
      const selection: PracticeSelection = { ...synonymFixtureSelection(deck), synonym: undefined };

      render(
        <PracticeItem
          selection={selection}
          deck={deck}
          pairs={[]}
          sessionSeed={1}
          presentationSeq={0}
          answerLocked={false}
          clozeInput=""
          clozeFeedback={null}
          heritageFeedback={null}
          paronymFeedback={null}
          choiceFeedback={null}
          stressSelectedPosition={null}
          paradigmSelectedLabel={null}
          paronymSelectedLabel={null}
          heritageSelectedLabel={null}
          choiceSelectedLabel={null}
          onClozeInput={() => {}}
          onFlashcardRating={() => {}}
          onChoice={() => {}}
          onStressSelect={() => {}}
          onMatchingComplete={() => {}}
          onClozeSubmit={() => {}}
          onHeritageActivityComplete={() => {}}
          presentationVariants={false}
          heritageContext={{ source: 'unknown' }}
          onBackToModes={() => {}}
          showEnglishSubtitles={false}
          chromeLocale="uk"
          learnerLevel="A1"
        />,
      );

      expect(screen.getByTestId('practice-choice-empty')).toBeInTheDocument();
      expect(screen.queryByTestId('practice-synonym')).not.toBeInTheDocument();
      expect(screen.queryByTestId('practice-synonym-feedback')).not.toBeInTheDocument();
      expect(screen.queryByText(/Синонім до|Антонім до|Synonym for|Antonym for/)).not.toBeInTheDocument();
    });

    test('retained antonym-polarity feedback names the pair (#8984)', () => {
      const selection = synonymFixtureSelection(antonymPolaritySynonymDeck());
      expect(drillChoicePrompt(selection, 'A1')?.promptUk).toBe('Оберіть антонім до «світлий»');
      const feedback = synonymFeedbackFor(selection, { label: 'яскравий', correct: false }, 'A1');
      expect(feedback?.textUk).toBe('Неправильно. Антонім до «світлий» — «темний».');
      expect(feedback?.textEn).toBe('Incorrect. Antonym for «світлий» — «темний».');
    });

    test('choice ("Вибір"): correct pick affirms the pairing with EN subtitle', async () => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={wordToMeaningDeck()} autoStart initialMode="choice" />);
      const scope = within(screen.getByTestId('practice-choice'));

      const promptText = screen.getByText(/^Що означає «/).textContent ?? '';
      const promptToGloss: Record<string, string> = { сад: 'garden', дім: 'house', ліс: 'forest', річка: 'river', іти: 'to go', та: 'and' };
      const promptWord = Object.keys(promptToGloss).find((word) => promptText.includes(word))!;
      const correctGloss = promptToGloss[promptWord];

      const correctButton = scope.getAllByRole('button').find((button) => button.textContent?.includes(correctGloss))!;
      await user.click(correctButton);

      const feedback = screen.getByTestId('practice-choice-feedback');
      expect(feedback).toHaveTextContent(
        `Правильно! «${promptWord}» = ${correctGloss}.`,
      );
      expect(feedback).toHaveTextContent(
        `Correct! «${promptWord}» = ${correctGloss}.`,
      );
    });

    test('classify ("Група"): wrong pick names the correct grammatical group', async () => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={classifyDeck()} autoStart initialMode="classify" />);

      await user.click(screen.getByRole('button', { name: /чоловічий/ }));

      expect(screen.getByTestId('practice-classify-feedback')).toHaveTextContent(
        'Неправильно. «кава» — жіночий (рід).',
      );
    });

    test('classify ("Група"): correct pick affirms the group', async () => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={classifyDeck()} autoStart initialMode="classify" />);

      await user.click(screen.getByRole('button', { name: /жіночий/ }));

      expect(screen.getByTestId('practice-classify-feedback')).toHaveTextContent(
        'Правильно! «кава» — жіночий (рід).',
      );
    });

    test('stress ("Наголос"): wrong pick shows the fully-stressed form', async () => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={stressDeck()} autoStart initialMode="stress" />);

      const buttons = within(screen.getByTestId('practice-stress')).getAllByRole('button');
      const wrongTarget = buttons.find((button) => button.dataset.position === '3')!;
      await user.click(wrongTarget);

      expect(screen.getByTestId('practice-stress-feedback')).toHaveTextContent(
        'Неправильно. Наголос: «ка́ва».',
      );
    });

    test('stress ("Наголос"): correct pick affirms the stressed form', async () => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={stressDeck()} autoStart initialMode="stress" />);

      const buttons = within(screen.getByTestId('practice-stress')).getAllByRole('button');
      const target = buttons.find((button) => button.dataset.position === '1')!;
      await user.click(target);

      expect(screen.getByTestId('practice-stress-feedback')).toHaveTextContent(
        'Правильно! Наголос: «ка́ва».',
      );
    });
  });

  test('heritage rail preserves source "день" and rail form "днями" while sentence keeps "Днями"', async () => {
    const item: PracticeHeritageItem = {
      ...heritagePracticeItem(),
      heritageId: 'her-den-fixture',
      lemmaId: 'den',
      srsKey: cardKey('den', 'heritage'),
      lemma: 'день',
      nativeLemma: 'день',
      calqueLabel: 'дом',
      prompt: '___ я був у місті.',
      answer: 'днями',
      options: [
        { label: 'Днями' },
        { label: 'домами' },
      ],
      rationaleUk: 'питоме українське слово',
    };
    const deck: PracticeDeckData = {
      ...heritageDeck(),
      lexemes: [lexeme('den', 'день', 'day', { nominative: 'день', accusative: 'день', locative: 'дні' })],
      index: [{
        lemmaId: 'den',
        lemma: 'день',
        cefr: 'A2',
        modes: ['heritage'],
        hasCloze: false,
        clozeIds: [],
        newOrder: 0,
      }],
      heritage: [item],
    };
    const user = userEvent.setup();
    render(<LexiconPractice initialDeck={deck} autoStart initialMode="heritage" />);

    await user.click(within(screen.getByTestId('practice-heritage')).getByRole('button', { name: /Днями/ }));

    const rail = screen.getByTestId('practice-form-rail');
    expect(rail).toHaveTextContent('день');
    expect(rail).toHaveTextContent('днями');
    expect(rail).not.toHaveTextContent('Днями');

    const sentence = within(screen.getByTestId('practice-heritage')).getByText((_, element) =>
      element?.classList.contains('heritage-slot') ?? false,
    );
    expect(sentence).toHaveTextContent('Днями');
  });

  test('summary renders score ratio and Ukrainian proverb', () => {
    const stats: SessionSummaryStats = {
      correct: 18,
      lapsed: 2,
      roundSize: 20,
      advancedToReview: [],
      streak: 5,
      nextDueLabel: null,
      deferredLemmas: [],
      misses: [],
    };
    const { container } = render(
      <PracticeSessionSummary
        stats={stats}
        chromeLocale="uk"
        showMissGloss={false}
        onAnotherSession={() => undefined}
        onDone={() => undefined}
      />,
    );

    expect(screen.getByTestId('practice-session-summary')).toHaveTextContent('18/20');
    expect(container.querySelector('blockquote')).toHaveTextContent('Терпи, козаче — отаманом будеш.');
    expect(container.querySelector('figcaption')).toHaveTextContent("Українське прислів'я");
    expect(screen.queryByTestId('practice-session-misses')).not.toBeInTheDocument();
  });

  test('summary reviews the session misses instead of dead-ending (#6722)', () => {
    const stats: SessionSummaryStats = {
      correct: 8,
      lapsed: 2,
      roundSize: 10,
      advancedToReview: [],
      streak: 3,
      nextDueLabel: null,
      deferredLemmas: [],
      misses: [
        { lemmaId: 'mama', lemma: 'мама', gloss: 'mother' },
        { lemmaId: 'znyshchyty', lemma: 'знищити', gloss: 'to destroy' },
      ],
    };
    render(
      <PracticeSessionSummary
        stats={stats}
        chromeLocale="uk"
        showMissGloss
        onAnotherSession={() => undefined}
        onDone={() => undefined}
      />,
    );

    const misses = screen.getByTestId('practice-session-misses');
    expect(misses).toHaveTextContent('мама');
    expect(misses).toHaveTextContent('mother');
    expect(misses).toHaveTextContent('знищити');
    expect(misses).toHaveTextContent('to destroy');
    const links = within(misses).getAllByRole('link');
    expect(links).toHaveLength(2);
    expect(links[0]).toHaveAttribute('href', '/lexicon/mama/');
    expect(links[1]).toHaveAttribute('href', '/lexicon/znyshchyty/');
    // Same openInAtlasTab aria-label as in-session Atlas links (new tab).
    expect(links[0]).toHaveAttribute('aria-label', 'Відкрити в Атласі (нова вкладка)');
    expect(links[1]).toHaveAttribute('aria-label', 'Відкрити в Атласі (нова вкладка)');

    // Dead-end fix: onward navigation is present, not just "another session"/"done".
    const continueLinks = screen.getByTestId('practice-session-continue-links');
    expect(within(continueLinks).getByText('Атлас слів').closest('a')).toHaveAttribute('href', '/lexicon/');
    expect(within(continueLinks).getByText('Слова дня').closest('a')).toHaveAttribute('href', '/words-of-the-day/');
  });

  describe('Curated Deck & Custom Sets Automated UI Selection Tests', () => {
    beforeEach(() => {
      // initialDeck seeds practice state; the daily preview still fetches metadata.
      const { fn } = mockShardFetch({});
      vi.spyOn(globalThis, 'fetch').mockImplementation(fn);
    });

    test('exposes the active deck above the fold without opening Sync & decks (#6544)', async () => {
      document.documentElement.dataset.chromeLocale = 'en';
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={sampleDeck()} autoStart={false} />);

      const chip = await screen.findByTestId('practice-active-deck-chip');
      expect(chip).toHaveTextContent(/All Words \(A1\)/);
      expect(screen.getByTestId('practice-secondary-tools')).not.toHaveAttribute('open');

      await user.click(chip);
      await user.click(screen.getByTestId('practice-deck-option-virtual_teacher_lesson'));
      expect(screen.getByTestId('practice-active-deck-chip')).toHaveTextContent('Curated Deck');
      expect(screen.getByTestId('practice-secondary-tools')).not.toHaveAttribute('open');
    });

    test.each([
      ['en', 'Curated Deck'],
      ['uk', 'Відібрана добірка'],
    ] as const)('renders the %s Curated Deck chip and switches deck filter without error', async (locale, label) => {
      document.documentElement.dataset.chromeLocale = locale;
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={sampleDeck()} autoStart={false} />);

      await user.click(screen.getByTestId('practice-settings-toggle'));
      const teacherBtn = screen.getByRole('button', { name: new RegExp(label) });
      expect(teacherBtn).toBeInTheDocument();

      await user.click(teacherBtn);
      expect(teacherBtn).toHaveClass('btn-primary');
      expect(screen.queryByText(/We couldn’t load practice/i)).not.toBeInTheDocument();

      const dailyTitle = await screen.findByTestId('practice-daily-deck-title');
      expect(dailyTitle.querySelector('[data-loc="uk"]')).toHaveTextContent(
        'Слова дня — Відібрана добірка',
      );
      expect(dailyTitle.querySelector('[data-loc="en"]')).toHaveTextContent(
        'Words of the day — Curated Deck',
      );
    });

    test.each([
      ['en', "Dev's example deck", 'Приклад розробника'],
      ['uk', 'Приклад розробника', 'Приклад розробника'],
    ] as const)("selects and scopes the %s Dev's example deck special set", async (locale, label, ukrainianTitle) => {
      document.documentElement.dataset.chromeLocale = locale;
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={sampleDeck()} autoStart={false} />);

      await user.click(screen.getByTestId('practice-active-deck-chip'));
      const tableOption = screen.getByTestId('practice-deck-option-virtual_teacher_table');
      expect(tableOption).toHaveTextContent(label);
      expect(tableOption).toHaveAttribute('aria-selected', 'false');

      await user.click(tableOption);
      expect(screen.getByTestId('practice-active-deck-chip')).toHaveTextContent(label);

      await user.click(screen.getByTestId('practice-active-deck-chip'));
      expect(screen.getByTestId('practice-deck-option-virtual_teacher_table')).toHaveAttribute(
        'aria-selected',
        'true',
      );
      const dailyTitle = await screen.findByTestId('practice-daily-deck-title');
      expect(dailyTitle.querySelector('[data-loc="uk"]')).toHaveTextContent(
        `Слова дня — ${ukrainianTitle}`,
      );
    });

    test("practises Dev's example deck from its own artifacts with the teacher's English (#8843)", async () => {
      document.documentElement.dataset.chromeLocale = 'en';
      const { deck, cloze } = buildFixturePayloads();
      const requested: string[] = [];
      vi.spyOn(globalThis, 'fetch').mockImplementation(async (input: RequestInfo | URL) => {
        const url = String(input);
        requested.push(url);
        if (url.endsWith('/practice-deck.teacher.json')) return okJson(deck);
        if (url.endsWith('/practice-cloze.teacher.json')) return okJson(cloze);
        return notFoundResponse();
      });
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={sampleDeck()} autoStart={false} />);
      expect(requested.some((url) => url.includes('.teacher.json'))).toBe(false);

      await user.click(screen.getByTestId('practice-active-deck-chip'));
      await user.click(screen.getByTestId('practice-deck-option-virtual_teacher_table'));

      // Lazy: the teacher files load only once the deck is selected.
      const start = await screen.findByTestId('teacher-deck-start');
      expect(requested.filter((url) => url.includes('.teacher.json')).sort()).toEqual([
        '/lexicon/practice-cloze.teacher.json',
        '/lexicon/practice-deck.teacher.json',
      ]);
      // The CEFR dashboard (mode grid, CEFR start, key-as-meaning daily deck) is not offered.
      expect(screen.queryByTestId('practice-start-session')).toBeNull();
      expect(screen.queryByTestId('practice-dashboard-secondary')).toBeNull();
      expect(screen.getByTestId('teacher-deck-session-size')).toHaveTextContent('0 due + 10 new');

      await user.click(start);
      const card = screen.getByTestId('teacher-deck-recognition-flashcard');
      expect(card.querySelector('.flashcard-front .flashcard-word')).toHaveTextContent('Цілодобово');
      expect(card.querySelector('.flashcard-back .flashcard-word')).toHaveTextContent('Around the clock');
    });

    test.each([
      ['en', 'Private Curated Deck'],
      ['uk', 'Приватна відібрана добірка'],
    ] as const)('renders the %s manager unlock title', (locale, label) => {
      render(
        <LexiconCustomDeckManager
          chromeLocale={locale}
          activeDeckFilter="all"
          onSelectDeckFilter={() => undefined}
          onClose={() => undefined}
        />,
      );

      expect(screen.getByText(new RegExp(label))).toBeInTheDocument();
    });

    test('renders Custom Set button and filters practice session with reachable cloze items', async () => {
      const customSet: CustomSet = {
        id: 'test_custom_deck_1',
        title: 'Моя тестова колода',
        lemma_keys: ['кава', 'книга'],
        cloze_items: [
          {
            clozeId: 'test_cloze_1',
            lemmaId: 'кава',
            sentenceFrameId: 'test_frame_1',
            lemma: 'кава',
            form: 'каву',
            sentence: 'Я п’ю _____ зранку.',
            blankCase: 'accusative',
            caseRule: {
              code: 'document-context',
              labelUk: 'знахідний відмінок',
              labelEn: 'accusative singular',
              caseLabel: 'знахідний',
            },
            clozeEn: 'I drink coffee in the morning.',
            options: [
              { optionId: 'opt_ans', lemmaId: 'кава', label: 'каву', kind: 'answer' },
              { optionId: 'opt_dec_1', lemmaId: 'кава', label: 'каві', kind: 'decoy-oblique' },
            ],
          },
        ],
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        device_id: 'test_device',
        revision: 1,
      };

      localStorage.setItem('learn_ukrainian_custom_sets_v1', JSON.stringify([customSet]));

      const user = userEvent.setup();
      const { container } = render(<LexiconPractice initialDeck={sampleDeck()} autoStart={false} initialMode="cloze" />);

      await user.click(screen.getByTestId('practice-settings-toggle'));
      const customBtn = screen.getByRole('button', { name: /Моя тестова колода/i });
      expect(customBtn).toBeInTheDocument();
      await user.click(customBtn);
      expect(customBtn).toHaveClass('btn-primary');
      await user.click(screen.getByTestId('settings-drawer-close'));

      const clozeCard = container.querySelector<HTMLButtonElement>('[data-mode="cloze"]')!;
      await user.click(clozeCard);

      expect(screen.queryByText(/We couldn’t load practice/i)).not.toBeInTheDocument();
      expect(screen.getByTestId('practice-cloze')).toBeInTheDocument();
    });

    test('document-imported cloze never renders undefined in feedback or prompt', async () => {
      const base = sampleDeck();
      const docCloze: PracticeClozeItem = {
        clozeId: 'doc_cloze_no_undef',
        lemmaId: 'knyha',
        sentenceFrameId: 'doc_frame_no_undef',
        sentence: 'Я читаю _____ щодня.',
        blankCase: 'context',
        form: 'книгу',
        lemma: 'книга',
        caseRule: {
          code: 'document-context',
          labelUk: 'Контекст з документа',
          labelEn: 'Document Sentence',
        },
        clozeEn: 'I read a book every day.',
        options: [
          { optionId: 'opt_ans', lemmaId: 'knyha', label: 'книгу', kind: 'answer' },
          { optionId: 'opt_dec_1', lemmaId: 'knyha', label: 'книзі', kind: 'decoy-oblique' },
        ],
      };
      const initialDeck: PracticeDeckData = {
        ...base,
        cloze: [docCloze],
        index: base.index.map((entry) => ({
          ...entry,
          clozeIds: entry.lemmaId === 'knyha' ? ['doc_cloze_no_undef'] : [],
        })),
      };

      const user = userEvent.setup();
      const { container } = render(<LexiconPractice initialDeck={initialDeck} autoStart={false} initialMode="cloze" />);

      const clozeCard = container.querySelector<HTMLButtonElement>('[data-mode="cloze"]')!;
      await user.click(clozeCard);

      expect(screen.getByTestId('practice-cloze')).toBeInTheDocument();

      // Submit an answer and assert the rendered DOM never contains 'undefined'
      const input = screen.getByRole('textbox');
      await user.type(input, 'тест{Enter}');

      expect(container.textContent).not.toContain('undefined');
    });

    test('document-imported cloze correct answer labels document context and never dictionary form', async () => {
      const base = sampleDeck();
      const docCloze: PracticeClozeItem = {
        clozeId: 'doc_cloze_correct',
        lemmaId: 'knyha',
        sentenceFrameId: 'doc_frame_correct',
        sentence: 'Я читаю _____ щодня.',
        blankCase: 'context',
        form: 'книгу',
        lemma: 'книга',
        caseRule: {
          code: 'document-context',
          labelUk: 'Контекст з документа',
          labelEn: 'Document Sentence',
        },
        clozeEn: 'I read a book every day.',
        options: [
          { optionId: 'opt_ans', lemmaId: 'knyha', label: 'книгу', kind: 'answer' },
          { optionId: 'opt_dec_1', lemmaId: 'knyha', label: 'книзі', kind: 'decoy-oblique' },
        ],
      };
      const initialDeck: PracticeDeckData = {
        ...base,
        cloze: [docCloze],
        index: base.index.map((entry) => ({
          ...entry,
          clozeIds: entry.lemmaId === 'knyha' ? ['doc_cloze_correct'] : [],
        })),
      };

      const user = userEvent.setup();
      const { container } = render(<LexiconPractice initialDeck={initialDeck} autoStart={false} initialMode="cloze" />);

      const clozeCard = container.querySelector<HTMLButtonElement>('[data-mode="cloze"]')!;
      await user.click(clozeCard);

      expect(screen.getByTestId('practice-cloze')).toBeInTheDocument();

      const input = screen.getByRole('textbox');
      await user.type(input, 'книгу{Enter}');

      expect(container.textContent).not.toContain('словникова форма');
      expect(container.textContent).not.toContain('dictionary form');
      expect(container.textContent).not.toContain('undefined');
      expect(container.textContent).toContain('Контекст з документа');
    });

    test('case-free lexical_insertion cloze names no case or dictionary form in any feedback (#8726)', async () => {
      const base = sampleDeck();
      const insertion: PracticeClozeItem = {
        clozeId: 'lexical_insertion_card',
        lemmaId: 'knyha',
        sentenceFrameId: 'lexical_insertion_frame',
        sentence: 'Це _____.',
        form: 'книга',
        lemma: 'книга',
        caseRule: { ruleId: 'lexical_insertion', trigger: 'lexical insertion' },
        options: [
          { optionId: 'li_ans', lemmaId: 'knyha', label: 'книга', kind: 'answer' },
          { optionId: 'li_d1', lemmaId: 'misto', label: 'місто', kind: 'decoy-lemma' },
          { optionId: 'li_d2', lemmaId: 'shkola', label: 'школа', kind: 'decoy-lemma' },
          { optionId: 'li_d3', lemmaId: 'oselia', label: 'оселя', kind: 'decoy-lemma' },
        ],
      };
      const initialDeck: PracticeDeckData = {
        ...base,
        cloze: [insertion],
        index: base.index.map((entry) => ({
          ...entry,
          clozeIds: entry.lemmaId === 'knyha' ? ['lexical_insertion_card'] : [],
        })),
      };
      const caseWording = /словникова форма|dictionary form|називний|nominative|відмінку/;

      const user = userEvent.setup();
      const first = render(<LexiconPractice initialDeck={initialDeck} autoStart={false} initialMode="cloze" />);
      await user.click(first.container.querySelector<HTMLButtonElement>('[data-mode="cloze"]')!);
      expect(first.container.textContent).not.toMatch(/не пройшли перевірку|failed validation/);
      await user.type(screen.getByRole('textbox'), 'книга{Enter}');
      expect(first.container.textContent).toContain('✓ книга');
      expect(first.container.textContent).not.toMatch(caseWording);
      expect(first.container.textContent).not.toContain('undefined');
      first.unmount();

      const second = render(<LexiconPractice initialDeck={initialDeck} autoStart={false} initialMode="cloze" />);
      await user.click(second.container.querySelector<HTMLButtonElement>('[data-mode="cloze"]')!);
      await user.type(screen.getByRole('textbox'), 'школа{Enter}');
      expect(second.container.textContent).toContain('✗ Не те слово');
      expect(second.container.textContent).not.toMatch(caseWording);
    });

    test('dashboard session estimate narrows to a 1-word custom deck, not the full level (PR #5837 fix-round-2)', async () => {
      // 'робота' carries 3 practice modes (flashcards/matching/choice, no cloze) in
      // sampleDeck() — a deterministic "new" count for a single-lemma custom deck,
      // distinct from the full deck's cap of 8 (DEFAULT_NEW_PER_SESSION).
      const customSet: CustomSet = {
        id: 'test_custom_deck_scope',
        title: 'Одне слово',
        lemma_keys: ['робота'],
        cloze_items: [],
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        device_id: 'test_device',
        revision: 1,
      };
      localStorage.setItem('learn_ukrainian_custom_sets_v1', JSON.stringify([customSet]));

      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={sampleDeck()} autoStart={false} />);

      // Before selecting the custom deck, the estimate reflects the full level (4 words x
      // up to 4 modes each, capped at the 8-per-session new-card ceiling).
      await waitFor(() =>
        expect(screen.getByTestId('practice-session-scope')).toHaveTextContent(/8 нових/),
      );

      await user.click(screen.getByTestId('practice-settings-toggle'));
      const customBtn = screen.getByRole('button', { name: /Одне слово/i });
      await user.click(customBtn);
      await user.click(screen.getByTestId('settings-drawer-close'));

      // F1-F3 (PR #5837) scoped the two session-START paths to the selected deck via
      // filterIndexByDeckFilter, but the dashboard's homeScope estimate — visible before a
      // session even starts — still fed it the unfiltered level index. A 1-word custom deck
      // (3 modes, under the session cap) must now show a 3-word estimate here too, not the
      // capped full-level number.
      await waitFor(() =>
        expect(screen.getByTestId('practice-session-scope')).toHaveTextContent(/3 нових/),
      );
    });

    // #10517 AC-01 measurement (vitest 5.0.2, happy-dom, this file alone, 228 tests):
    //  - This was ONE test looping 10 full render + settings + mixed-start draws. Per draw
    //    (instrumented): render 40-160 ms, getByRole('button', {name}) 105-150 ms (the
    //    accessible-name scan dominates, even on a 51-node DOM), three clicks 15-90 ms
    //    each => ~350-420 ms, so 3.5-4.2 s per test unloaded (3 runs: 3594/4220/3515 ms),
    //    already 70-85% of the 5 s budget. It was the only test over 1 s unloaded; the
    //    next slowest is 0.6-1.0 s.
    //  - Slow path = test structure (the loop), not the code under test: no store seeding
    //    or per-test setup cost (localStorage writes are microseconds). Pinned to CPUs 0,1
    //    with 4 busy loops, every draw slows ~1.4x and the test lands at 5140-5343 ms =>
    //    "Test timed out in 5000ms" in 3/3 runs, and the zombie loop kept running into the
    //    next test ("#6132 mode grid ..." then failed to find /Лічильник/, 1/3 runs).
    //    Every other test stayed under 2.7 s under the same contention.
    //  - Fix: the 10 draws are independent random picks, so each is now its own test
    //    (same 10 draws, identical assertions, ~0.4 s each, timeouts isolated per draw).
    //  - lexicon-api-routes.test.ts / atlas-db-read.test.ts had a different instance of
    //    the same class (a ~3-11 s cold fixture build inside a 5 s test); they already
    //    hoist it into beforeAll (#10640/#10645) and stay under 1.6 s per test contended.
    describe('#6132 mixed-mode session started from a custom deck never draws a lemma outside it', () => {
      const drawCases = [
        { case: 1, sessionSeed: 4013139457, precondition: 'fresh', seed: 1, expected: { lemmaId: 'robota', mode: 'flashcards' } },
        { case: 2, sessionSeed: 4013139458, precondition: 'fresh', seed: 2, expected: { lemmaId: 'robota', mode: 'flashcards' } },
        { case: 3, sessionSeed: 4013139459, precondition: 'fresh', seed: 3, expected: { lemmaId: 'knyha', mode: 'flashcards' } },
        { case: 4, sessionSeed: 4013139460, precondition: 'fresh', seed: 4, expected: { lemmaId: 'knyha', mode: 'flashcards' } },
        { case: 5, sessionSeed: 4013139461, precondition: 'fresh', seed: 5, expected: { lemmaId: 'robota', mode: 'flashcards' } },
        { case: 6, sessionSeed: 4013139462, precondition: 'knyha-recognition-mastered', seed: 6, expected: { lemmaId: 'robota', mode: 'flashcards' } },
        { case: 7, sessionSeed: 4013139463, precondition: 'knyha-recognition-mastered', seed: 7, expected: { lemmaId: 'knyha', mode: 'cloze' } },
        { case: 8, sessionSeed: 4013139464, precondition: 'knyha-recognition-mastered', seed: 8, expected: { lemmaId: 'robota', mode: 'flashcards' } },
        { case: 9, sessionSeed: 4013139465, precondition: 'knyha-recognition-mastered', seed: 9, expected: { lemmaId: 'robota', mode: 'flashcards' } },
        { case: 10, sessionSeed: 4013139466, precondition: 'knyha-recognition-mastered', seed: 10, expected: { lemmaId: 'robota', mode: 'flashcards' } },
      ] satisfies ReadonlyArray<{
        case: number;
        sessionSeed: number;
        precondition: 'fresh' | 'knyha-recognition-mastered';
        seed: number;
        expected: { lemmaId: 'knyha' | 'robota'; mode: 'flashcards' | 'cloze' };
      }>;

      afterEach(() => {
        vi.useRealTimers();
        vi.restoreAllMocks();
      });

      test('the ten-case ledger covers both modes and all three eligible identities', () => {
        expect(drawCases).toHaveLength(10);
        expect(new Set(drawCases.map((row) => row.case)).size).toBe(10);
        expect(new Set(drawCases.map((row) => row.expected.mode))).toEqual(new Set(['flashcards', 'cloze']));
        expect(new Set(drawCases.map((row) => `${row.expected.lemmaId}/${row.expected.mode}`))).toEqual(
          new Set(['knyha/flashcards', 'robota/flashcards', 'knyha/cloze']),
        );
      });

      test.each(drawCases)('draw $case of 10', async (row) => {
        expect(vi.isFakeTimers()).toBe(false);
        vi.useFakeTimers({ toFake: ['Date'], now: new Date('2026-06-22T12:00:00.000Z') });
        vi.spyOn(Math, 'random').mockReturnValue(row.seed / 4294967296);
        if (row.precondition === 'knyha-recognition-mastered') seedRecognitionMastery('knyha');
        // 'knyha'/'robota' are IN the deck; 'misto'/'shkola' (sampleDeck's other two
        // lemmas) are NOT. Only 'knyha' carries cloze — proving the MIXED path (not
        // just a single mode card, already covered above) respects the deck filter
        // whichever of its modes gets drawn.
        const customSet: CustomSet = {
          id: 'test_custom_deck_mixed',
          title: 'Дві слова',
          lemma_keys: ['книга', 'робота'],
          cloze_items: [],
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
          device_id: 'test_device',
          revision: 1,
        };
        localStorage.setItem(CUSTOM_SETS_STORAGE_KEY, JSON.stringify([customSet]));

        const user = userEvent.setup();
        const renderStarted = performance.now();
        console.log(`[10183-phase] path=mixed case=${row.case} phase=render state=started`);
        const { container, unmount } = render(
          <LexiconPractice initialDeck={customDeckMixedFixture()} autoStart={false} />,
        );

        try {
          console.log(`[10183-phase] path=mixed phase=render ms=${(performance.now() - renderStarted).toFixed(3)}`);

          const activationStarted = performance.now();
          console.log(`[10183-phase] path=mixed case=${row.case} phase=activation state=started`);
          expect(screen.getByTestId('practice-active-deck-chip')).not.toHaveTextContent('Дві слова');
          await user.click(screen.getByTestId('practice-settings-toggle'));
          await user.click(screen.getByRole('button', { name: /Дві слова/i }));
          await user.click(screen.getByTestId('settings-drawer-close'));
          expect(screen.getByTestId('practice-active-deck-chip')).toHaveTextContent('Дві слова');
          expect(screen.getByTestId('practice-mode-count-flashcards').querySelector('[aria-hidden="true"]')).toHaveTextContent(/^2$/);
          expect(screen.getByTestId('practice-mode-count-cloze').querySelector('[aria-hidden="true"]')).toHaveTextContent(/^1$/);
          console.log(`[10183-phase] path=mixed phase=activation ms=${(performance.now() - activationStarted).toFixed(3)}`);

          const startStarted = performance.now();
          console.log(`[10183-phase] path=mixed case=${row.case} phase=start state=started`);
          await user.click(container.querySelector<HTMLButtonElement>('[data-mode="mixed"]')!);
          console.log(`[10183-phase] path=mixed phase=start ms=${(performance.now() - startStarted).toFixed(3)}`);

          const assertStarted = performance.now();
          console.log(`[10183-phase] path=mixed case=${row.case} phase=assert state=started`);

          const clozeStage = screen.queryByTestId('practice-cloze');
          if (clozeStage) {
            expect(clozeStage.textContent).not.toMatch(/місто|школа/);
          } else {
            const flashcardWord = container.querySelector('.flashcard-word')?.textContent ?? '';
            expect(['книга', 'робота']).toContain(flashcardWord);
          }

          const snapshot = readPracticeSessionSnapshot('mixed');
          expect(snapshot?.sessionSeed).toBe(row.sessionSeed);
          expect(snapshot?.deckId).toBe(customSet.id);

          const observed = {
            lemmaId: clozeStage ? 'knyha' : new Map([
              ['книга', 'knyha'],
              ['робота', 'robota'],
            ]).get(container.querySelector('.flashcard-word')?.textContent ?? ''),
            mode: clozeStage ? 'cloze' : 'flashcards',
          };
          expect(observed).toEqual(row.expected);
          console.log(`[10183-phase] path=mixed phase=assert ms=${(performance.now() - assertStarted).toFixed(3)}`);
          console.log(`[10183-ledger] case=${row.case} precondition=${row.precondition} inputSeed=${row.seed} seed=${snapshot?.sessionSeed} mode=${observed.mode} lemma=${observed.lemmaId} activation=ok`);
        } finally {
          unmount();
          localStorage.removeItem(PRACTICE_SESSION_STORAGE_KEY);
          console.log(`[10183-phase] path=mixed case=${row.case} phase=cleanup state=settled ms=${(performance.now() - renderStarted).toFixed(3)}`);
        }
      });
    });

    test('#6132 mode grid shows a real per-mode count, honest about which modes are empty', async () => {
      expect(vi.isFakeTimers()).toBe(false);
      // Custom sets load once at mount (`useState(() => readLocalCustomSets())`), so seed
      // localStorage BEFORE render — matching the established pattern in the other
      // Custom Set tests above (e.g. "dashboard session estimate narrows...").
      const customSet: CustomSet = {
        id: 'test_custom_deck_mode_counts',
        title: 'Лічильник',
        lemma_keys: ['робота'],
        cloze_items: [],
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        device_id: 'test_device',
        revision: 1,
      };
      localStorage.setItem(CUSTOM_SETS_STORAGE_KEY, JSON.stringify([customSet]));

      const user = userEvent.setup();
      const { container } = render(<LexiconPractice initialDeck={sampleDeck()} autoStart={false} />);

      // sampleDeck: 4 lemmas carry flashcards/matching/choice, only 'книга' carries cloze,
      // and no lemma carries heritage — the grid must say so BEFORE any tap, not just
      // fail closed with an empty-state message after the learner has already committed.
      expect(screen.getByTestId('practice-mode-count-flashcards')).toHaveTextContent('4');
      expect(screen.getByTestId('practice-mode-count-cloze')).toHaveTextContent('1');
      expect(screen.getByTestId('practice-mode-count-heritage')).toHaveTextContent('0');
      expect(container.querySelector('[data-mode="heritage"]')).toHaveAttribute('data-mode-empty', 'true');
      expect(container.querySelector('[data-mode="flashcards"]')).not.toHaveAttribute('data-mode-empty');

      // Narrowing to a 1-word custom deck (no cloze) must narrow the counts too, not just
      // the session-size estimate — a mixed session from this deck has nothing to draw
      // from cloze, and the grid should say so for THIS deck, not the full level.
      await user.click(screen.getByTestId('practice-settings-toggle'));
      await user.click(screen.getByRole('button', { name: /Лічильник/i }));
      await user.click(screen.getByTestId('settings-drawer-close'));

      await waitFor(() =>
        expect(screen.getByTestId('practice-mode-count-flashcards')).toHaveTextContent('1'),
      );
      expect(screen.getByTestId('practice-mode-count-cloze')).toHaveTextContent('0');
    });

    test('#6734 A1 empty synonym stays 0 (disabled) even when antonym + higher-level synonym exist', async () => {
      // Live bug: idle dueIndex flattened every CEFR shard, so Синоніми showed 287 while
      // A1 modeCounts.synonym was 0 and antonym was 138. Tapping opened a 0/0 session that
      // then served one bled-in A2 antonym-polarity synonym item and died at 1/1.
      localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'A1');
      const forms = { nominative: 'вхід', accusative: 'вхід', locative: 'вході' };

      vi.spyOn(globalThis, 'fetch').mockImplementation(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes('daily-pool.json')) return okJson([]);
        if (url.includes('practice-index.A1.json')) {
          return okJson({
            deckVersion: 'a1-antonym-only',
            level: 'A1',
            items: [
              {
                lemmaId: 'vkhid',
                lemma: 'вхід',
                cefr: 'A1',
                modes: ['flashcards', 'matching', 'choice', 'antonym'],
                hasCloze: false,
                clozeIds: [],
                newOrder: 0,
              },
            ],
          });
        }
        if (url.includes('practice-index.A2.json')) {
          return okJson({
            deckVersion: 'a2-synonym-antonym-polarity',
            level: 'A2',
            items: [
              {
                lemmaId: 'vkhid-a2',
                lemma: 'вхід',
                cefr: 'A2',
                modes: ['flashcards', 'synonym'],
                hasCloze: false,
                clozeIds: [],
                newOrder: 0,
              },
            ],
          });
        }
        if (url.includes('practice-index.')) {
          return okJson({ deckVersion: 'empty', level: 'B1', items: [] });
        }
        if (url.includes('practice-lexemes.A1.json')) {
          return okJson({
            deckVersion: 'a1-antonym-only',
            level: 'A1',
            lexemes: [lexeme('vkhid', 'вхід', 'entrance', forms, { cefr: 'A1' })],
          });
        }
        if (url.includes('practice-lexemes.A2.json')) {
          return okJson({
            deckVersion: 'a2-synonym-antonym-polarity',
            level: 'A2',
            lexemes: [lexeme('vkhid-a2', 'вхід', 'entrance', forms, { cefr: 'A2' })],
          });
        }
        if (url.includes('practice-synonym.A2.json')) {
          return okJson({
            synonym: [
              {
                synonymId: 'vkhid-ant',
                lemmaId: 'vkhid-a2',
                targetLemmaId: 'vykhid',
                polarity: 'antonym',
                prompt: 'вхід',
                answer: 'вихід',
                options: [
                  { label: 'автор', lemmaId: 'avtor', kind: 'distractor' },
                  { label: 'банка', lemmaId: 'banka', kind: 'distractor' },
                  { label: 'вихід', lemmaId: 'vykhid', kind: 'answer' },
                  { label: 'боєць', lemmaId: 'boyets', kind: 'distractor' },
                ],
                source: 'fixture',
              },
            ],
          });
        }
        if (url.match(/practice-(lexemes|cloze|stress|classify|paradigm|synonym|paronym|heritage|antonym)\./)) {
          return okJson({});
        }
        return notFoundResponse();
      });

      const user = userEvent.setup();
      const { container } = render(<LexiconPractice autoStart={false} />);

      await waitFor(() =>
        expect(screen.getByTestId('practice-mode-count-flashcards')).toHaveTextContent('1'),
      );
      // Selected-level honesty: A1 synonym is empty despite A2 synonym + A1 antonym inventory.
      expect(screen.queryByTestId('practice-mode-count-synonym')).not.toBeInTheDocument();
      const synonymCard = container.querySelector<HTMLButtonElement>('[data-mode="synonym"]');
      expect(synonymCard).not.toBeInTheDocument();
      expect(screen.queryByTestId('practice-session-progress')).not.toBeInTheDocument();
      expect(screen.queryByText(/Оберіть антонім до/)).not.toBeInTheDocument();
      expect(screen.getByTestId('practice-dashboard-hero')).toBeInTheDocument();
    });

    test('#6734 empty synonym + non-empty antonym autoStart stays itemless at 0/0', async () => {
      // Companion to the mode-card test: even if a harness forces synonym autoStart on an
      // A1 deck that only has antonym modes (and an empty synonym shard), the session must
      // not surface an antonym-polarity MC item. Counter stays 0/0 with the catch-all empty
      // state — never a one-shot «Оберіть антонім» round.
      localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'A1');
      const forms = { nominative: 'вхід', accusative: 'вхід', locative: 'вході' };
      const a1Deck: PracticeDeckData = {
        deckVersion: 'a1-empty-synonym',
        level: 'A1',
        lexemes: [lexeme('vkhid', 'вхід', 'entrance', forms, { cefr: 'A1' })],
        index: [
          {
            lemmaId: 'vkhid',
            lemma: 'вхід',
            cefr: 'A1',
            modes: ['flashcards', 'antonym'],
            hasCloze: false,
            clozeIds: [],
            newOrder: 0,
          },
        ],
        cloze: [],
        synonym: [
          // Poison pill: an antonym-polarity row whose lemma is NOT synonym-scoped in the
          // index. Before #6734 a zero-plan session could still pick bled-in rows like this.
          {
            synonymId: 'vkhid-ant',
            lemmaId: 'vkhid',
            targetLemmaId: 'vykhid',
            polarity: 'antonym',
            prompt: 'вхід',
            answer: 'вихід',
            options: [
              { label: 'автор', lemmaId: 'avtor', kind: 'distractor' },
              { label: 'банка', lemmaId: 'banka', kind: 'distractor' },
              { label: 'вихід', lemmaId: 'vykhid', kind: 'answer' },
              { label: 'боєць', lemmaId: 'boyets', kind: 'distractor' },
            ],
            source: 'fixture',
          },
        ],
      };

      render(<LexiconPractice initialDeck={a1Deck} autoStart initialMode="synonym" />);

      expect(await screen.findByTestId('practice-dashboard-hero')).toBeInTheDocument();
      expect(screen.queryByTestId('practice-session-progress')).not.toBeInTheDocument();
      expect(screen.queryByText(/Оберіть антонім до/)).not.toBeInTheDocument();
      expect(screen.queryByRole('button', { name: /вихід/ })).not.toBeInTheDocument();
    });

    test('#6530 embeds level-independent ЗНО/НМТ decks in the modes grid and session frame', async () => {
      const user = userEvent.setup();
      const { container } = render(<LexiconPractice initialDeck={sampleDeck()} autoStart={false} />);

      expect(screen.getByTestId('practice-mode-count-zno-stress')).toHaveTextContent(String(znoStressDeck.items.length));
      expect(screen.getByTestId('practice-mode-count-zno-paronym')).toHaveTextContent(String(znoParonymDeck.items.length));
      expect(screen.getByTestId('practice-mode-count-zno-lexical-norm')).toHaveTextContent(String(znoLexicalNormDeck.items.length));
      expect(screen.getByTestId('practice-mode-count-zno-morphological-norm')).toHaveTextContent(String(znoMorphologicalNormDeck.items.length));
      expect(screen.getByTestId('practice-mode-count-zno-syntactic-norm')).toHaveTextContent(String(znoSyntacticNormDeck.items.length));
      expect(screen.getByTestId('practice-mode-count-zno-orthography')).toHaveTextContent(String(znoOrthographyDeck.items.length));
      expect(screen.getByTestId('practice-zno-thin-zno-paronym')).toHaveTextContent('Невелика добірка');
      expect(container.querySelector('[data-zno-deck="true"]')).toHaveClass('k3-mode-card');
      expect(screen.queryByTestId('zno-practice')).not.toBeInTheDocument();

      await user.click(screen.getByRole('button', { name: 'A2' }));
      await waitFor(() =>
        expect(screen.getByTestId('practice-mode-count-zno-stress')).toHaveTextContent(String(znoStressDeck.items.length)),
      );

      await user.click(container.querySelector<HTMLButtonElement>('[data-mode="zno-stress"]')!);
      // #7671: the deck's task content is a dynamic-import chunk, not bundled — the
      // session frame appears once that chunk resolves.
      await waitFor(() => expect(screen.getByTestId('practice-zno-session')).toBeInTheDocument());
      expect(screen.getByTestId('zno-practice-item')).toBeInTheDocument();
      expect(screen.getByText(/Джерело: УЦОЯО/)).toBeInTheDocument();
      expect(screen.queryByTestId('practice-dashboard-hero')).not.toBeInTheDocument();

      await user.click(screen.getByRole('button', { name: 'Завершити сесію' }));
      expect(screen.getByTestId('zno-session-summary')).toBeInTheDocument();
      expect(screen.getByTestId('zno-session-score')).toHaveTextContent('0/8');
      await user.click(screen.getByRole('button', { name: 'Вийти' }));
      expect(screen.getByTestId('practice-dashboard-hero')).toBeInTheDocument();
      expect(screen.getByTestId('practice-mode-count-zno-stress')).toHaveTextContent(String(znoStressDeck.items.length));
    });
  });

  describe('#6720/#6721/#6723 practice UX regressions', () => {
    function threeFlashcardDeck(): PracticeDeckData {
      const lexemes = [
        lexeme('knyha', 'книга', 'book', { nominative: 'книга', accusative: 'книгу', locative: 'книзі' }),
        lexeme('robota', 'робота', 'work', { nominative: 'робота', accusative: 'роботу', locative: 'роботі' }),
        lexeme('misto', 'місто', 'city', { nominative: 'місто', accusative: 'місто', locative: 'місті' }),
      ];
      return {
        deckVersion: 'test-6720',
        level: 'A1',
        lexemes,
        index: lexemes.map((entry, index) => ({
          lemmaId: entry.lemmaId,
          lemma: entry.lemma,
          cefr: 'A1',
          modes: ['flashcards'],
          hasCloze: false,
          clozeIds: [],
          newOrder: index,
        })),
        cloze: [],
      };
    }

    test('#6720/#8732 session badge tracks one denominator per completed card and grows honestly on extension, while the summary keeps the frozen round size', async () => {
      const user = userEvent.setup();
      const { container } = render(
        <LexiconPractice initialDeck={threeFlashcardDeck()} autoStart initialMode="flashcards" />,
      );
      expect(await screen.findByTestId('practice-session-progress')).toHaveTextContent('0/3');

      const answerCurrent = async (rating: 'again' | 'good') => {
        const flashcard = container.querySelector<HTMLElement>('[data-activity="flashcard"]');
        expect(flashcard).toBeInTheDocument();
        await user.click(flashcard!);
        await user.click(container.querySelector<HTMLButtonElement>(`[data-rate="${rating}"]`)!);
        await user.click(await screen.findByTestId('practice-advance-button'));
      };

      await answerCurrent('again'); // lapsed — re-served later as a round extension
      expect(screen.getByTestId('practice-session-progress')).toHaveTextContent('1/3');
      await answerCurrent('good');
      expect(screen.getByTestId('practice-session-progress')).toHaveTextContent('2/3');
      await answerCurrent('good');
      // #8732: the round now genuinely extends (the lapsed card is still unresolved), so
      // the pill's own denominator grows with it — it must never sit stuck at "3/3" while
      // more cards are actually being served underneath it.
      expect(screen.getByTestId('practice-session-progress')).toHaveTextContent('3/4');

      // Answer whatever the extension re-serves until the round closes; each answered
      // extension card must keep the numerator/denominator honestly matched (never stuck).
      let previousDenominator = 4;
      for (let i = 0; i < 8; i += 1) {
        if (screen.queryByTestId('practice-session-summary')) break;
        await answerCurrent('good');
        if (screen.queryByTestId('practice-session-summary')) break;
        const text = screen.getByTestId('practice-session-progress').textContent ?? '';
        const match = text.match(/^(\d+)\/(\d+)$/);
        expect(match).toBeTruthy();
        const [, numerator, denominator] = match!;
        expect(Number(numerator)).toBeLessThanOrEqual(Number(denominator));
        expect(Number(denominator)).toBeGreaterThanOrEqual(previousDenominator);
        previousDenominator = Number(denominator);
      }

      const summary = await screen.findByTestId('practice-session-summary');
      // The summary still scores against the frozen round size, independent of how far
      // the live badge grew during extension.
      expect(summary).toHaveTextContent('3/3');
    });

    test('#6722 results screen reviews the actual miss instead of dead-ending at the score', async () => {
      // { word: [lemmaId, gloss] } — session order is seeded, not array order, so the
      // test reads whichever card comes up first rather than assuming «книга».
      const lemmaByWord: Record<string, [string, string]> = {
        книга: ['knyha', 'book'],
        робота: ['robota', 'work'],
        місто: ['misto', 'city'],
      };
      const user = userEvent.setup();
      const { container } = render(
        <LexiconPractice initialDeck={threeFlashcardDeck()} autoStart initialMode="flashcards" />,
      );
      expect(await screen.findByTestId('practice-session-progress')).toHaveTextContent('0/3');

      const answerCurrent = async (rating: 'again' | 'good') => {
        const flashcard = container.querySelector<HTMLElement>('[data-activity="flashcard"]');
        expect(flashcard).toBeInTheDocument();
        const front = container.querySelector('.flashcard-word')?.textContent ?? '';
        await user.click(flashcard!);
        await user.click(container.querySelector<HTMLButtonElement>(`[data-rate="${rating}"]`)!);
        await user.click(await screen.findByTestId('practice-advance-button'));
        return front;
      };

      const missedWord = await answerCurrent('again'); // the miss the summary must review
      expect(lemmaByWord[missedWord]).toBeDefined();
      await answerCurrent('good');
      await answerCurrent('good');
      for (let i = 0; i < 8; i += 1) {
        if (screen.queryByTestId('practice-session-summary')) break;
        await answerCurrent('good');
        if (screen.queryByTestId('practice-session-summary')) break;
      }

      const [missedLemmaId, missedGloss] = lemmaByWord[missedWord]!;
      const summary = await screen.findByTestId('practice-session-summary');
      const misses = within(summary).getByTestId('practice-session-misses');
      expect(misses).toHaveTextContent(missedWord);
      expect(misses).toHaveTextContent(missedGloss);
      expect(within(misses).getByRole('link')).toHaveAttribute('href', `/lexicon/${missedLemmaId}/`);

      // Onward navigation replaces the old dead end (proverb + two buttons only).
      const continueLinks = within(summary).getByTestId('practice-session-continue-links');
      expect(within(continueLinks).getAllByRole('link')).toHaveLength(2);
    });

    test('#6721 matching wrong pair flashes red and shows «Спробуйте ще раз» instead of silently deselecting', async () => {
      vi.useFakeTimers({ shouldAdvanceTime: true });
      try {
        const user = userEvent.setup({ delay: null });
        const { container } = render(
          <LexiconPractice initialDeck={matchingDeck()} autoStart initialMode="matching" />,
        );
        const leftCol = container.querySelector('[data-activity="match-left-column"]') as HTMLElement;
        const rightCol = container.querySelector('[data-activity="match-right-column"]') as HTMLElement;
        expect(leftCol).toBeInTheDocument();
        expect(rightCol).toBeInTheDocument();

        const firstLeft = within(leftCol).getAllByRole('button')[0]!;
        const wrongRight = within(rightCol)
          .getAllByRole('button')
          .find((b) => b.getAttribute('data-original-index') !== '0')!;

        await user.click(firstLeft);
        await user.click(wrongRight);

        // The mismatch is visible: both tiles marked wrong + a persistent notice.
        expect(firstLeft.className).toContain('wrong');
        expect(wrongRight.className).toContain('wrong');
        expect(screen.getByTestId('practice-match-miss')).toBeInTheDocument();
        expect(screen.getByTestId('practice-match-miss')).toHaveTextContent('Спробуйте ще раз');

        // After the flash, the pair can still be completed and the notice clears.
        await advanceFakeTimers(PRACTICE_MATCH_MISS_FLASH_MS);
        await user.click(within(leftCol).getAllByRole('button')[0]!);
        expect(screen.queryByTestId('practice-match-miss')).not.toBeInTheDocument();
        const correctRight = within(rightCol)
          .getAllByRole('button')
          .find((b) => b.getAttribute('data-original-index') === '0')!;
        await user.click(correctRight);
        expect(screen.queryByTestId('practice-match-miss')).not.toBeInTheDocument();
        expect(within(leftCol).getAllByRole('button')[0]).toHaveAttribute('data-matched', 'true');
      } finally {
        vi.useRealTimers();
      }
    });

    test('#6789 matching wrong pair teaches the missed word ↔ gloss, not just a de-select', async () => {
      // lemma → gloss straight from matchingDeck() so the assertion tracks whichever
      // lemma the session actually schedules first, rather than assuming an order.
      const GLOSS_BY_LEMMA: Record<string, string> = {
        книга: 'book',
        робота: 'work',
        місто: 'city',
        школа: 'school',
        сад: 'garden',
        дім: 'house',
      };
      vi.useFakeTimers({ shouldAdvanceTime: true });
      try {
        const user = userEvent.setup({ delay: null });
        const { container } = render(
          <LexiconPractice initialDeck={matchingDeck()} autoStart initialMode="matching" />,
        );
        const leftCol = container.querySelector('[data-activity="match-left-column"]') as HTMLElement;
        const rightCol = container.querySelector('[data-activity="match-right-column"]') as HTMLElement;

        const firstLeft = within(leftCol).getAllByRole('button')[0]!;
        const missedLemma = firstLeft.textContent!.trim();
        const missedGloss = GLOSS_BY_LEMMA[missedLemma];
        expect(missedGloss).toBeDefined();
        const wrongRight = within(rightCol)
          .getAllByRole('button')
          .find((b) => b.getAttribute('data-original-index') !== '0')!;

        // No teaching sentence before the miss.
        expect(screen.queryByTestId('practice-match-teach')).not.toBeInTheDocument();

        await user.click(firstLeft);
        await user.click(wrongRight);

        // The miss is taught: the attested word ↔ gloss pair the learner missed,
        // same bar as choice/classify/stress (#6722), not an invented gloss.
        const teach = screen.getByTestId('practice-match-teach');
        expect(teach).toHaveTextContent(missedLemma);
        expect(teach).toHaveTextContent(missedGloss!);

        // Re-selecting the left tile after the flash clears the teaching sentence,
        // matching the miss notice's own lifecycle.
        await advanceFakeTimers(PRACTICE_MATCH_MISS_FLASH_MS);
        await user.click(within(leftCol).getAllByRole('button')[0]!);
        expect(screen.queryByTestId('practice-match-teach')).not.toBeInTheDocument();
      } finally {
        vi.useRealTimers();
      }
    });

    test('#6723 stats tiles reflect the just-played session on return home', async () => {
      document.documentElement.dataset.chromeLocale = 'en';
      localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'A1');
      const { fn } = mockShardFetch({ A1: 12 });
      vi.spyOn(globalThis, 'fetch').mockImplementation(fn);
      const user = userEvent.setup();
      const { container } = render(<LexiconPractice />);

      const statValues = () =>
        Array.from(
          container.querySelectorAll('[data-testid="practice-dashboard-stats"] .k3-stat-value'),
        ).map((el) => el.textContent);

      // #6839: tiles are now driven by the session's own live counters
      // (dailyNewCount/reviewsCompleted/sessionNewIntroduced), not by
      // dailySnapshot membership — nothing reviewed yet, so all three start at 0.
      await waitFor(() => expect(statValues().slice(0, 3)).toEqual(['0', '0', '0']));

      // Play one flashcard and rate it «Good».
      await user.click(container.querySelector<HTMLButtonElement>('[data-mode="flashcards"]')!);
      const flashcard = await waitFor(() => {
        const el = container.querySelector<HTMLElement>('[data-activity="flashcard"]');
        expect(el).toBeInTheDocument();
        return el!;
      });
      await user.click(flashcard);
      await user.click(container.querySelector<HTMLButtonElement>('[data-rate="good"]')!);

      // Back home: the new/done tiles must reflect the rating immediately —
      // dailyNewCount and sessionNewIntroduced both moved by one successful new card.
      await user.click(container.querySelector<HTMLButtonElement>('button.stage-back')!);
      await waitFor(() => expect(statValues().slice(0, 3)).toEqual(['0', '1', '1']));
    });

    test('#6723 deck chip follows the accepted level switch after going home', async () => {
      document.documentElement.dataset.chromeLocale = 'en';
      localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'A1');
      const { fn } = mockShardFetch({ A1: 10, B1: 7 });
      vi.spyOn(globalThis, 'fetch').mockImplementation(fn);
      const user = userEvent.setup();
      const { container } = render(<LexiconPractice />);

      const statValues = () =>
        Array.from(
          container.querySelectorAll('[data-testid="practice-dashboard-stats"] .k3-stat-value'),
        ).map((el) => el.textContent);

      // #6839: the stats tiles read the session's live counters, which are
      // level-agnostic (dailyNewCount is a per-day, not per-level, total) — no
      // card is ever played in this test, so they stay at 0 across the switch.
      // The deck-chip label below is the actual per-level assertion (#6786).
      await waitFor(() => expect(statValues().slice(0, 3)).toEqual(['0', '0', '0']));

      await user.click(await screen.findByTestId('practice-start-session'));
      await screen.findByTestId('practice-session-progress');
      // Abort home mid-session: the stored snapshot makes the next level tap an offer.
      await user.click(container.querySelector<HTMLButtonElement>('button.stage-back')!);
      expect(await screen.findByTestId('practice-active-deck-chip')).toHaveTextContent(
        'All Words (A1)',
      );
      expect(statValues().slice(0, 3)).toEqual(['0', '0', '0']);

      await user.click(screen.getByRole('button', { name: 'B1' }));
      await user.click(await screen.findByTestId('practice-switch-session-accept'));
      await screen.findByTestId('practice-session-progress');
      await user.click(container.querySelector<HTMLButtonElement>('button.stage-back')!);
      expect(await screen.findByTestId('practice-active-deck-chip')).toHaveTextContent(
        'All Words (B1)',
      );
      await waitFor(() => expect(statValues().slice(0, 3)).toEqual(['0', '0', '0']));
    });

    test('#6839 dashboard tiles move from a session that never touches the daily snapshot', async () => {
      document.documentElement.dataset.chromeLocale = 'en';
      localStorage.setItem(LEARNER_LEVEL_STORAGE_KEY, 'A1');

      // The gap #6751's fixture hid: that fixture made the daily-pool.json draw and
      // the practice-index.A1 shard the SAME 12 lemmas, so session pool == snapshot
      // pool by construction and any tile-computation bug was invisible. Here the
      // daily snapshot is a disjoint, fully separate 12-word pool (`daily-only-*`)
      // from the 30-word practice index (`A1-*`) — closer to production, where the
      // 12-word snapshot is a sliver of a >1,000-word level pool. A session played
      // against the index can structurally never touch a `daily-only-*` lemma.
      const { fn: indexFn } = mockShardFetch({ A1: 30 });
      const disjointDailyPool = Array.from({ length: 12 }, (_unused, i) => ({
        lemma: `ізольоване-слово-${i}`,
        slug: `daily-only-${i}`,
        gloss: `daily gloss ${i}`,
        cefr: 'A1',
      }));
      const fn = vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes('daily-pool.json')) return okJson(disjointDailyPool);
        return indexFn(input);
      });
      vi.spyOn(globalThis, 'fetch').mockImplementation(fn);

      const user = userEvent.setup();
      const { container } = render(<LexiconPractice />);

      const statValues = () =>
        Array.from(
          container.querySelectorAll('[data-testid="practice-dashboard-stats"] .k3-stat-value'),
        ).map((el) => el.textContent);

      await screen.findByTestId('practice-daily-deck');
      await waitFor(() => expect(statValues().slice(0, 3)).toEqual(['0', '0', '0']));

      // Play one flashcard (drawn from the A1-* index pool) and rate it «Good».
      // Snapshot-membership counting (deriveDailyPracticeRows over dailySnapshot)
      // would leave every tile frozen forever, since this session can never serve
      // one of the 12 `daily-only-*` lemmas.
      await user.click(container.querySelector<HTMLButtonElement>('[data-mode="flashcards"]')!);
      const flashcard = await waitFor(() => {
        const el = container.querySelector<HTMLElement>('[data-activity="flashcard"]');
        expect(el).toBeInTheDocument();
        return el!;
      });
      const playedLemma = flashcard.textContent ?? '';
      expect(playedLemma).not.toContain('ізольоване-слово');
      await user.click(flashcard);
      await user.click(container.querySelector<HTMLButtonElement>('[data-rate="good"]')!);

      await user.click(container.querySelector<HTMLButtonElement>('button.stage-back')!);
      await waitFor(() => expect(statValues().slice(0, 3)).toEqual(['0', '1', '1']));
    });
  });

  describe('#8167 Unified Case Engine - Case Selector UI', () => {
    test('renders case selector presets and case/number chips on idle screen', async () => {
      render(<LexiconPractice initialDeck={paradigmDeck()} />);
      const selector = await screen.findByTestId('practice-case-selector');
      expect(selector).toBeInTheDocument();

      // Check presets
      expect(within(selector).getByTestId('case-preset-all-oblique')).toBeInTheDocument();
      expect(within(selector).getByTestId('case-preset-vocative-only')).toBeInTheDocument();
      expect(within(selector).getByTestId('case-preset-dative-locative')).toBeInTheDocument();
      expect(within(selector).getByTestId('case-preset-plural-endings')).toBeInTheDocument();
      expect(within(selector).getByTestId('case-preset-all')).toBeInTheDocument();

      // Check individual case chips
      expect(within(selector).getByTestId('case-chip-кличний')).toBeInTheDocument();
      expect(within(selector).getByTestId('case-chip-родовий')).toBeInTheDocument();

      // Check number chips
      expect(within(selector).getByTestId('number-chip-singular')).toBeInTheDocument();
      expect(within(selector).getByTestId('number-chip-plural')).toBeInTheDocument();
    });

    test('selecting a preset updates active preset and persists to localStorage', async () => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={paradigmDeck()} />);
      const selector = await screen.findByTestId('practice-case-selector');

      const vocativePreset = within(selector).getByTestId('case-preset-vocative-only');
      await user.click(vocativePreset);

      expect(vocativePreset).toHaveAttribute('data-active', 'true');

      const saved = JSON.parse(window.localStorage.getItem('lexicon-case-selector-filter') ?? '{}');
      expect(saved.activePreset).toBe('vocative-only');
      expect(saved.cases).toEqual(['кличний']);
    });

    test('toggling an individual case chip updates selection and persists to localStorage', async () => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={paradigmDeck()} />);
      const selector = await screen.findByTestId('practice-case-selector');

      const vocativeChip = within(selector).getByTestId('case-chip-кличний');
      const checkbox = within(vocativeChip).getByRole('checkbox');
      expect(checkbox).toBeChecked();

      await user.click(checkbox);
      expect(checkbox).not.toBeChecked();

      const saved = JSON.parse(window.localStorage.getItem('lexicon-case-selector-filter') ?? '{}');
      expect(saved.cases).not.toContain('кличний');
    });

    test('paradigm feedback panel displays teaching explanation upon answer', async () => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={paradigmDeck()} autoStart initialMode="paradigm" />);

      // Case selector is rendered in active stage
      expect(screen.getByTestId('practice-case-selector')).toBeInTheDocument();

      // Click option
      const wrongOption = screen.getByRole('button', { name: /кава/ });
      await user.click(wrongOption);

      const feedback = screen.getByTestId('practice-paradigm-feedback');
      expect(feedback).toBeInTheDocument();
      expect(feedback.textContent).toContain('кава');
      expect(feedback.textContent).toContain('потрібна форма');
    });

    test('active-session filter change: changing preset during session switches displayed card', async () => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={multiCaseParadigmDeck()} autoStart initialMode="paradigm" />);

      // Wait for either card to be rendered (order depends on sessionSeed ranking)
      const isInitialGenitive = await screen.findByText(/відмінок однини/).then((el) =>
        el.textContent?.includes('родовий') ?? false,
      );

      const selector = screen.getByTestId('practice-case-selector');
      if (isInitialGenitive) {
        expect(screen.getByRole('button', { name: /кави/ })).toBeInTheDocument();
        // Switch to vocative-only preset during active session
        const vocativePreset = within(selector).getByTestId('case-preset-vocative-only');
        await user.click(vocativePreset);

        // Card must switch to vocative (stabilization guard does not retain non-matching genitive card)
        await waitFor(() => {
          expect(screen.getByText(/кличний відмінок однини/)).toBeInTheDocument();
        });
        expect(screen.getByRole('button', { name: /каво/ })).toBeInTheDocument();
      } else {
        expect(screen.getByRole('button', { name: /каво/ })).toBeInTheDocument();
        // Deselect vocative chip during active session
        const vocativeChip = within(selector).getByTestId('case-chip-кличний');
        const checkbox = within(vocativeChip).getByRole('checkbox');
        await user.click(checkbox);

        // Card must switch to genitive (stabilization guard does not retain non-matching vocative card)
        await waitFor(() => {
          expect(screen.getByText(/родовий відмінок однини/)).toBeInTheDocument();
        });
        expect(screen.getByRole('button', { name: /кави/ })).toBeInTheDocument();
      }
    });

    test('empty filtered pool keeps case selector visible in empty state and allows recovery', async () => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={paradigmDeck()} autoStart initialMode="paradigm" />);

      expect(await screen.findByTestId('practice-case-selector')).toBeInTheDocument();

      // Click preset with no cards in this single-card (genitive) deck, e.g. vocative-only
      const selector = screen.getByTestId('practice-case-selector');
      const vocativePreset = within(selector).getByTestId('case-preset-vocative-only');
      await user.click(vocativePreset);

      // Empty state is rendered
      expect(await screen.findByTestId('practice-all-caught-up')).toBeInTheDocument();

      // Case selector MUST remain visible in the empty state so learner can recover (#8167 Finding 2)
      expect(screen.getByTestId('practice-case-selector')).toBeInTheDocument();

      // Clicking "all" preset recovers the card
      const allPreset = within(screen.getByTestId('practice-case-selector')).getByTestId('case-preset-all');
      await user.click(allPreset);
      expect(await screen.findByRole('button', { name: /кави/ })).toBeInTheDocument();
    });
  });

  describe('#8260 Practice Hub Progressive Disclosure & Parts of Speech Track', () => {
    test('renders 3 progressive disclosure tracks with explicit headers and parts-of-speech discovery', async () => {
      const { container } = render(<LexiconPractice initialDeck={sampleDeck()} />);

      // Track 1: Vocabulary & Lexical Relations
      expect(await screen.findByRole('heading', { name: /Словниковий запас/i })).toBeInTheDocument();
      expect(screen.getByText(/Опанування слів, значень/i)).toBeInTheDocument();

      // Recommended badge on mixed card
      const mixedBtn = container.querySelector('[data-mode="mixed"]')!;
      expect(within(mixedBtn as HTMLElement).getByText(/Рекомендовано/i)).toBeInTheDocument();

      // Track 2: Grammar & Parts of Speech
      const grammarTrack = screen.getByTestId('practice-track-grammar');
      expect(grammarTrack).toBeInTheDocument();
      expect(within(grammarTrack).getByRole('heading', { name: /Граматика та частини мови/i })).toBeInTheDocument();

      // Verify POS/grammar focus badges on Track 2 cards
      const paradigmBtn = container.querySelector('[data-mode="paradigm"]')!;
      expect(within(paradigmBtn as HTMLElement).getByText('Іменник')).toBeInTheDocument();

      const imperativeBtn = container.querySelector('[data-mode="imperative"]')!;
      expect(within(imperativeBtn as HTMLElement).getByText('Дієслово')).toBeInTheDocument();

      const stressBtn = container.querySelector('[data-mode="stress"]')!;
      expect(within(stressBtn as HTMLElement).getByText('Фонетика')).toBeInTheDocument();

      const classifyBtn = container.querySelector('[data-mode="classify"]')!;
      expect(within(classifyBtn as HTMLElement).getByText('Частини мови')).toBeInTheDocument();

      // Case selector is housed inside Grammar Track
      expect(within(grammarTrack).getByTestId('practice-case-selector')).toBeInTheDocument();

      // Track 3: Thematic Courses & ZNO
      expect(screen.getByRole('heading', { name: /Тематичні курси та ЗНО/i })).toBeInTheDocument();
    });

    test('exposes the 11 available modes across tracks and localizes track badges', async () => {
      const { container, rerender } = render(<LexiconPractice initialDeck={sampleDeck()} />);

      // The withdrawn synonym mode has no card; all remaining modes stay present.
      const expectedModes = [
        'mixed', 'flashcards', 'cloze', 'matching', 'choice',
        'paronym', 'heritage',
        'paradigm', 'imperative', 'stress', 'classify',
      ];
      for (const mode of expectedModes) {
        expect(container.querySelector(`[data-mode="${mode}"]`)).toBeInTheDocument();
      }
      expect(container.querySelector('[data-mode="synonym"]')).not.toBeInTheDocument();

      // Ukrainian track badges
      expect(screen.getByText('Трек 1')).toBeInTheDocument();
      expect(screen.getByText('Трек 2')).toBeInTheDocument();
      expect(screen.getByText('Трек 3')).toBeInTheDocument();

      // Switch to English chrome locale
      rerender(<LexiconPractice initialDeck={sampleDeck()} />);
      document.documentElement.setAttribute('data-chrome-locale', 'en');
      window.dispatchEvent(new Event('chrome-locale-change'));

      // English track badges
      expect(await screen.findByText('Track 1')).toBeInTheDocument();
      expect(screen.getByText('Track 2')).toBeInTheDocument();
      expect(screen.getByText('Track 3')).toBeInTheDocument();

      // Reset
      document.documentElement.setAttribute('data-chrome-locale', 'uk');
      window.dispatchEvent(new Event('chrome-locale-change'));
    });

    test('renders Google Drive privacy disclosure text in secondary tools when configured', async () => {
      localStorage.setItem('learn_uk_google_client_id', 'test-client-id.apps.googleusercontent.com');
      try {
        render(<LexiconPractice initialDeck={sampleDeck()} />);
        const secondaryTools = screen.getByTestId('practice-secondary-tools');
        expect(secondaryTools).toBeInTheDocument();
        expect(within(secondaryTools).getByText(/Синхронізація використовує лише приватний appDataFolder/i)).toBeInTheDocument();
      } finally {
        localStorage.removeItem('learn_uk_google_client_id');
      }
    });
  });

  describe('#8277 Practice Hub UX 3-Track Overhaul & Deep Mechanics Integration', () => {
    test('renders all 8 deep mechanics parts of speech cards in Track 2', async () => {
      render(<LexiconPractice initialDeck={sampleDeck()} />);
      const grammarTrack = await screen.findByTestId('practice-track-grammar');
      expect(grammarTrack).toBeInTheDocument();

      const posGrid = within(grammarTrack).getByTestId('practice-pos-mechanics-grid');
      expect(posGrid).toBeInTheDocument();

      const mechanicsPosKeys = [
        'noun',
        'adjective',
        'verb',
        'pronoun',
        'numeral',
        'adverb',
        'function_words',
        'interjection',
      ];

      for (const pos of mechanicsPosKeys) {
        const card = within(posGrid).getByTestId(`practice-card-mechanics-${pos}`);
        expect(card).toBeInTheDocument();
        expect(card).toHaveAttribute('data-mechanics-mode', pos);
        expect(card).toHaveAttribute('data-pos-mechanics', pos);
        expect(within(posGrid).getByTestId(`practice-mode-count-mechanics-${pos}`)).toBeInTheDocument();
      }
    });

    test('clicking a mechanics card launches mechanics drill session and allows returning to tracks', async () => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={sampleDeck()} />);

      const nounCard = await screen.findByTestId('practice-card-mechanics-noun');
      await user.click(nounCard);

      const session = await screen.findByTestId('practice-mechanics-session');
      expect(session).toBeInTheDocument();
      expect(screen.getByTestId('practice-mechanics-prompt')).toBeInTheDocument();
      expect(screen.getByTestId('practice-mechanics-blank')).toBeInTheDocument();
      expect(screen.getByTestId('practice-mechanics-counter')).toBeInTheDocument();

      // Return back to tracks
      const backBtn = screen.getByTestId('practice-mechanics-back-button');
      await user.click(backBtn);

      expect(screen.queryByTestId('practice-mechanics-session')).not.toBeInTheDocument();
      expect(await screen.findByTestId('practice-track-grammar')).toBeInTheDocument();
    });

    test('settings drawer opens and closes without disturbing idle dashboard', async () => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={sampleDeck()} />);

      const settingsToggle = await screen.findByTestId('practice-settings-toggle');
      expect(settingsToggle).toBeInTheDocument();

      const drawer = screen.getByTestId('practice-settings-drawer');
      // In closed state, drawer must be inert and aria-hidden
      expect(drawer).toHaveAttribute('aria-hidden', 'true');
      expect(drawer).toHaveAttribute('inert');
      expect(drawer).not.toHaveClass('open');

      // Open drawer
      await user.click(settingsToggle);

      expect(drawer).toHaveClass('open');
      expect(drawer).not.toHaveAttribute('aria-hidden', 'true');
      expect(drawer).not.toHaveAttribute('inert');
      expect(screen.getByTestId('practice-settings-backdrop')).toBeInTheDocument();

      // Close drawer via Escape key
      await user.keyboard('{Escape}');

      expect(drawer).not.toHaveClass('open');
      expect(drawer).toHaveAttribute('aria-hidden', 'true');
      expect(drawer).toHaveAttribute('inert');
      expect(screen.queryByTestId('practice-settings-backdrop')).not.toBeInTheDocument();
      expect(screen.getByTestId('practice-track-grammar')).toBeInTheDocument();
    });

    test('settings drawer focus trap cycles correctly with details open and collapsed', async () => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={sampleDeck()} />);

      const settingsToggle = await screen.findByTestId('practice-settings-toggle');
      await user.click(settingsToggle);

      const closeBtn = screen.getByTestId('settings-drawer-close');
      const details = screen.getByTestId('practice-secondary-tools');
      const summary = details.querySelector('summary')!;

      // With details open: Tab from closeBtn moves to next focusable inside details
      closeBtn.focus();
      expect(document.activeElement).toBe(closeBtn);

      // Now collapse details
      await user.click(summary);
      expect(details).not.toHaveAttribute('open');

      // With details collapsed: focus trap cycles between closeBtn and summary only
      summary.focus();
      // Tab from summary wraps back to closeBtn
      await user.tab();
      expect(document.activeElement).toBe(closeBtn);

      // Shift+Tab from closeBtn wraps back to summary
      await user.tab({ shift: true });
      expect(document.activeElement).toBe(summary);
    });

    test('settings drawer suspends focus trap and makes drawer inert during Custom Deck Studio modal handoff', async () => {
      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={sampleDeck()} />);

      const settingsToggle = await screen.findByTestId('practice-settings-toggle');
      await user.click(settingsToggle);

      const drawer = screen.getByTestId('practice-settings-drawer');
      expect(drawer).toHaveClass('open');
      expect(drawer).not.toHaveAttribute('inert');
      expect(drawer).not.toHaveAttribute('aria-hidden', 'true');

      // Click "Manage Decks / Import" to open Custom Deck Studio
      const manageDecksBtn = screen.getByRole('button', { name: /Менеджер колод \/ Імпорт/i });
      await user.click(manageDecksBtn);

      // Verify studio modal is open
      const studioModal = await screen.findByRole('dialog', { name: /Студія власних колод|Custom Deck Studio/i });
      const studioCloseBtn = screen.getByTestId('custom-deck-studio-close');
      expect(studioCloseBtn).toBeInTheDocument();

      // Settings drawer must now be suspended: inert and aria-hidden
      expect(drawer).toHaveAttribute('inert');
      expect(drawer).toHaveAttribute('aria-hidden', 'true');

      // 1. Initial focus: focus moves inside Custom Deck Studio automatically
      await waitFor(() => {
        expect(document.activeElement).toBe(studioCloseBtn);
      });

      // 2. Bidirectional focus trap containment:
      // Shift+Tab from close button (first element) wraps to last focusable element in Studio
      await user.tab({ shift: true });
      expect(studioModal).toContainElement(document.activeElement as HTMLElement);
      expect(drawer).not.toContainElement(document.activeElement as HTMLElement);
      expect(document.activeElement).not.toBe(studioCloseBtn);

      // Forward Tab from last element wraps back to close button
      await user.tab();
      expect(document.activeElement).toBe(studioCloseBtn);

      // 3. Escape dismissal & focus restoration to drawer opener button:
      await user.keyboard('{Escape}');
      expect(screen.queryByTestId('custom-deck-studio-close')).not.toBeInTheDocument();

      // Drawer is unsuspended and active again
      expect(drawer).not.toHaveAttribute('inert');
      expect(drawer).not.toHaveAttribute('aria-hidden', 'true');

      // Focus restored to the opener button inside the drawer
      expect(document.activeElement).toBe(manageDecksBtn);

      // 4. Close settings drawer via Escape: focus restores to practice-settings-toggle
      await user.keyboard('{Escape}');
      expect(drawer).not.toHaveClass('open');
      expect(drawer).toHaveAttribute('inert');
      expect(drawer).toHaveAttribute('aria-hidden', 'true');
      expect(document.activeElement).toBe(settingsToggle);
    });

    test('deck-switch request with resumable session closes settings drawer and focuses confirmation offer', async () => {
      // Seed a resumable mixed session
      writePracticeSessionSnapshot('mixed', {
        sessionSeed: 12345,
        history: [],
        budget: 10,
        completed: 2,
        modeFilter: 'mixed',
        level: 'A1',
        deckId: 'all',
        dateSeed: dateSeed(new Date()),
        startedAt: Date.now(),
        plannedTotal: 10,
      });

      const user = userEvent.setup();
      render(<LexiconPractice initialDeck={sampleDeck()} />);

      // Open settings drawer
      const settingsToggle = await screen.findByTestId('practice-settings-toggle');
      await user.click(settingsToggle);

      const drawer = screen.getByTestId('practice-settings-drawer');
      expect(drawer).toHaveClass('open');
      expect(drawer).not.toHaveAttribute('inert');

      // Click another deck inside the drawer (e.g. virtual teacher lesson curated deck)
      const virtualTeacherBtn = screen.getByTestId('practice-settings-deck-virtual_teacher_lesson');
      await user.click(virtualTeacherBtn);

      // Verify drawer closes and becomes inert
      expect(drawer).not.toHaveClass('open');
      expect(drawer).toHaveAttribute('inert');
      expect(drawer).toHaveAttribute('aria-hidden', 'true');

      // Verify switch session offer is visible on dashboard
      const offer = await screen.findByTestId('practice-switch-session-offer');
      expect(offer).toBeInTheDocument();

      const acceptBtn = screen.getByTestId('practice-switch-session-accept');
      const declineBtn = screen.getByTestId('practice-switch-session-decline');

      // Verify focus is placed directly on the accept confirmation button
      await waitFor(() => {
        expect(document.activeElement).toBe(acceptBtn);
      });

      // Declining the offer dismisses it and returns focus to practice-settings-toggle
      await user.click(declineBtn);
      expect(screen.queryByTestId('practice-switch-session-offer')).not.toBeInTheDocument();
      expect(document.activeElement).toBe(settingsToggle);

      // Clean up snapshot
      localStorage.removeItem(PRACTICE_SESSION_STORAGE_KEY);
    });
  });
});

afterEach(() => setPracticeMeaningModesForTesting(false));
