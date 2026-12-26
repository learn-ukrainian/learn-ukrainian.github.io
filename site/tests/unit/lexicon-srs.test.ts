import { setPracticeMeaningModesForTesting } from '@site/src/lib/lexicon/srs';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { State } from 'ts-fsrs';
import {
  DAILY_PRACTICE_DECK_KEY,
  DAILY_PRACTICE_DECK_SIZE,
  PRACTICE_MODE_DECK_VERSION,
  PRACTICE_MODES,
  PUBLISHED_PRACTICE_LEVELS,
  MAX_RAW_REVIEW_LOG_ENTRIES,
  PRACTICE_NEW_CARDS_KEY,
  SRS_BACKUP_KEY,
  SRS_SETTINGS_KEY,
  SRS_STORAGE_KEY,
  buildDailyPracticeDeckSnapshot,
  cardKey,
  clearLoadedSrsState,
  countDailyPracticeDone,
  deriveDailyPracticeRows,
  extendWithLowerDecks,
  getDueQueue,
  isPracticeMode,
  loadState,
  masteredCount,
  parseCardKey,
  practiceFsrsParams,
  rateCard,
  readDailyPracticeDeckSnapshot,
  recentSessionHistory,
  refillDailyPracticeDeckSnapshot,
  restoreSrsFromReviewEventExport,
  saveState,
  selectDailyPracticeDeckItems,
  czNorm,
  collectLemmaMorphologyForms,
  isCaseClozeDrill,
  isIdentityClozeInsert,
  isWrongCaseAnswer,
  selectNextPracticeItem,
  seededAnswerIndex,
  lemmaFocusClozeContentKey,
  stripIdentityClozeForLemmaFocus,
  upgradeIdentityClozeToMorphology,
  uaPlural,
  validateClozeOptions,
  writeDailyPracticeDeckSnapshot,
  type CardState,
  type PracticeClozeItem,
  type PracticeDeckData,
  type PracticeHeritageItem,
  type PracticeImperativeItem,
  type PracticeIndexItem,
  type PracticeLexeme,
  type PracticeMode,
  type PracticeParadigmItem,
  type PracticeSelection,
  type ReviewLogEntry,
  type SelectionHistoryItem,
} from '@site/src/lib/lexicon/srs';
import { PRACTICE_LEVELS } from '@site/src/lib/lexicon/runtime-contract';
import { exportReviewEventLog, REVIEW_EVENTS_STORAGE_KEY } from '@site/src/lib/lexicon/review-events';

const NOW = new Date('2026-06-23T12:00:00.000Z');
const HOUR_MS = 60 * 60 * 1000;
const DAY_MS = 24 * 60 * 60 * 1000;

function stateCard(overrides: Partial<ReturnType<typeof rateCard>> = {}) {
  return {
    due: NOW.getTime(),
    stability: 5,
    difficulty: 4,
    elapsed_days: 0,
    scheduled_days: 1,
    learning_steps: 0,
    reps: 2,
    lapses: 0,
    state: 2,
    ...overrides,
  };
}

function reviewEntry(index: number, card = 'alpha'): ReviewLogEntry {
  const reviewedAt = NOW.getTime() + index * 60_000;
  return {
    cardKey: cardKey(card, 'flashcards'),
    lemmaId: card,
    mode: 'flashcards',
    rating: index % 2 === 0 ? 'good' : 'again',
    state: State.Review,
    due: reviewedAt + DAY_MS,
    stability: 5,
    difficulty: 4,
    elapsed_days: 1,
    last_elapsed_days: 1,
    scheduled_days: 1,
    learning_steps: 0,
    review: reviewedAt,
  };
}

class SizeLimitedStorage {
  readonly values = new Map<string, string>();
  readonly writes: string[] = [];
  readonly removals: string[] = [];

  constructor(private readonly maximumBytes: number, seed: Record<string, string> = {}) {
    for (const [key, value] of Object.entries(seed)) this.values.set(key, value);
  }

  getItem(key: string): string | null {
    return this.values.get(key) ?? null;
  }

  setItem(key: string, value: string): void {
    this.writes.push(key);
    const previous = this.values.get(key)?.length ?? 0;
    const nextTotal = [...this.values.values()].reduce((total, stored) => total + stored.length, 0) - previous + value.length;
    if (nextTotal > this.maximumBytes) {
      const error = new Error('storage quota exceeded');
      error.name = 'QuotaExceededError';
      throw error;
    }
    this.values.set(key, value);
  }

  removeItem(key: string): void {
    this.removals.push(key);
    this.values.delete(key);
  }
}

class BackupFailingStorage extends SizeLimitedStorage {
  setItem(key: string, value: string): void {
    if (key === SRS_BACKUP_KEY) {
      const error = new Error('backup unavailable');
      error.name = 'QuotaExceededError';
      throw error;
    }
    super.setItem(key, value);
  }
}

function lexeme(
  lemmaId: string,
  lemma = lemmaId,
  gloss = `${lemmaId} gloss`,
  cefr = 'A1',
): PracticeLexeme {
  return {
    lemmaId,
    lemma,
    lemmaPlain: lemma,
    gloss,
    ipa: null,
    pos: 'noun',
    cefr,
    heritage: null,
    severity: null,
    paradigm: {
      cases: {
        nominative: { singular: lemma },
        accusative: { singular: `${lemma}у` },
        locative: { singular: `${lemma}і` },
      },
    },
  };
}

function deck(ids: string[]): PracticeLexeme[] {
  return ids.map((id) => lexeme(id));
}

function cloze(
  lemmaId: string,
  clozeId: string,
  blankCase: string,
  form: string,
  frame = `${clozeId}-frame`,
): PracticeClozeItem {
  return {
    clozeId,
    lemmaId,
    sentenceFrameId: frame,
    sentence: 'Я бачу ___.',
    blankCase,
    form,
    clozeEn: 'I see it.',
    caseRule: {
      ruleId: `${blankCase}-rule`,
      case: blankCase,
      caseLabel: blankCase,
      trigger: 'trigger',
      triggerLabel: 'trigger',
      feedback: `trigger -> ${blankCase}`,
    },
    options: [
      { optionId: `${clozeId}:a`, label: form, lemmaId, kind: 'answer', case: blankCase },
      { optionId: `${clozeId}:b`, label: lemmaId, lemmaId, kind: 'same-root-lemma', case: 'nominative' },
      {
        optionId: `${clozeId}:c`,
        label: `${lemmaId}-decoy`,
        lemmaId: `${lemmaId}-decoy`,
        kind: 'decoy-lemma',
        case: 'nominative',
      },
      {
        optionId: `${clozeId}:d`,
        label: `${lemmaId}-decoyu`,
        lemmaId: `${lemmaId}-decoy`,
        kind: 'decoy-oblique',
        case: blankCase,
      },
    ],
  };
}

function heritageItem(lemmaId: string, heritageId = `${lemmaId}:heritage:1`): PracticeHeritageItem {
  return {
    heritageId,
    lemmaId,
    srsKey: cardKey(lemmaId, 'heritage'),
    lemma: lemmaId,
    nativeLemma: lemmaId,
    calqueLabel: `${lemmaId}-calque`,
    kind: 'lexical',
    severity: 'enrichment',
    prompt: 'Я бачу ___ щодня.',
    answer: lemmaId,
    calque: `${lemmaId}-calque`,
    origin: 'fixture',
    frameIndex: 1,
    cefr: 'A1',
    options: [
      { label: lemmaId },
      { label: `${lemmaId}-calque` },
      { label: `${lemmaId}-d1` },
      { label: `${lemmaId}-d2` },
    ],
    rationale: 'fixture rationale',
    citations: ['fixture citation'],
    corrections: [lemmaId],
    sourceFamily: 'fixture',
  };
}

function practiceDeck(): PracticeDeckData {
  const lexemes = [lexeme('alpha'), lexeme('beta'), lexeme('gamma'), lexeme('delta')];
  const clozeItems = [
    cloze('alpha', 'alpha-cloze', 'accusative', 'alphaу'),
    cloze('beta', 'beta-cloze', 'locative', 'betaі'),
    cloze('gamma', 'gamma-cloze', 'dative', 'gammaові'),
  ];
  return {
    deckVersion: 'test',
    level: 'A1',
    lexemes,
    cloze: clozeItems,
    index: lexemes.map((entry, index) => ({
      lemmaId: entry.lemmaId,
      lemma: entry.lemma,
      cefr: 'A1',
      modes: ['flashcards', 'matching', 'choice', ...(index < 3 ? ['cloze' as const] : [])],
      hasCloze: index < 3,
      clozeIds: index < 3 ? [clozeItems[index].clozeId] : [],
      newOrder: index,
    })),
  };
}

function modeDeck(rows: { id: string; modes: PracticeMode[] }[]): PracticeDeckData {
  const lexemes = rows.map((row) => lexeme(row.id));
  return {
    deckVersion: 'test',
    level: 'A1',
    lexemes,
    cloze: [],
    stress: rows
      .filter((row) => row.modes.includes('stress'))
      .map((row) => ({
        stressId: `${row.id}:stress`,
        lemmaId: row.id,
        lemma: row.id,
        stressed: `${row.id}́`,
        unstressed: row.id,
        stressIndex: 0,
        nuclei: [{ index: 0, label: row.id[0] ?? 'а' }, { index: 1, label: 'а' }],
        source: 'fixture',
      })),
    classify: rows
      .filter((row) => row.modes.includes('classify'))
      .map((row) => ({
        classifyId: `${row.id}:classify`,
        lemmaId: row.id,
        lemma: row.id,
        source: 'fixture',
        sets: [
          {
            setId: 'gender',
            setLabelUk: 'рід',
            answer: 'masculine',
            answerLabelUk: 'чоловічий',
            options: [
              { value: 'masculine', labelUk: 'чоловічий' },
              { value: 'feminine', labelUk: 'жіночий' },
              { value: 'neuter', labelUk: 'середній' },
            ],
          },
          {
            setId: 'pos',
            setLabelUk: 'частина мови',
            answer: 'noun',
            answerLabelUk: 'іменник',
            options: [
              { value: 'noun', labelUk: 'іменник' },
              { value: 'verb', labelUk: 'дієслово' },
              { value: 'adjective', labelUk: 'прикметник' },
            ],
          },
        ],
      })),
    paradigm: rows
      .filter((row) => row.modes.includes('paradigm'))
      .map((row) => ({
        paradigmId: `${row.id}:paradigm:1`,
        lemmaId: row.id,
        lemma: row.id,
        slot: { case: 'знахідний', number: 'singular', labelUk: 'знахідний відмінок, однина' },
        form: `${row.id}у`,
        options: [
          { label: `${row.id}у`, kind: 'answer' },
          { label: row.id, kind: 'same-paradigm' },
          { label: `${row.id}і`, kind: 'same-paradigm' },
          { label: `${row.id}ом`, kind: 'same-paradigm' },
        ],
      })),
    synonym: rows
      .filter((row) => row.modes.includes('synonym'))
      .map((row) => ({
        synonymId: `${row.id}:synonym`,
        lemmaId: row.id,
        targetLemmaId: `${row.id}-target`,
        polarity: 'synonym' as const,
        prompt: row.id,
        answer: `${row.id}-answer`,
        source: 'fixture',
        options: [
          { label: `${row.id}-answer`, lemmaId: `${row.id}-target`, kind: 'answer' },
          { label: `${row.id}-d1`, lemmaId: `${row.id}-d1`, kind: 'distractor' },
          { label: `${row.id}-d2`, lemmaId: `${row.id}-d2`, kind: 'distractor' },
          { label: `${row.id}-d3`, lemmaId: `${row.id}-d3`, kind: 'distractor' },
        ],
      })),
    heritage: rows
      .filter((row) => row.modes.includes('heritage'))
      .map((row) => heritageItem(row.id)),
    index: rows.map((row, index) => ({
      lemmaId: row.id,
      lemma: row.id,
      cefr: 'A1',
      modes: row.modes,
      hasCloze: false,
      clozeIds: [],
      newOrder: index,
    })),
  };
}

function flashcardDeck(
  rows: { id: string; cefr?: string }[],
  level = 'A1',
  deckVersion = 'test',
): PracticeDeckData {
  const lexemes = rows.map((row) => lexeme(row.id, row.id, `${row.id} gloss`, row.cefr ?? 'A1'));
  return {
    deckVersion,
    level,
    lexemes,
    cloze: [],
    stress: [],
    classify: [],
    paradigm: [],
    synonym: [],
    heritage: [],
    index: lexemes.map((entry, index) => ({
      lemmaId: entry.lemmaId,
      lemma: entry.lemma,
      cefr: entry.cefr ?? 'A1',
      modes: ['flashcards'],
      hasCloze: false,
      clozeIds: [],
      newOrder: index,
    })),
  };
}

function selectionHistory(selection: PracticeSelection): SelectionHistoryItem {
  return {
    itemId: selection.itemId,
    lemmaId: selection.lemma.lemmaId,
    mode: selection.mode,
    clozeId: selection.cloze?.clozeId,
    sentenceFrameId: selection.cloze?.sentenceFrameId,
    blankCase: selection.cloze?.blankCase,
    classifySetId: selection.classifySetId,
    recallDirection: selection.recallDirection,
    choicePolarity: selection.choicePolarity,
    lapsed: selection.lapsed,
  };
}

function newCardSequence(testDeck: PracticeDeckData, seed: number, count: number): PracticeSelection[] {
  const history: SelectionHistoryItem[] = [];
  const selections: PracticeSelection[] = [];
  for (let index = 0; index < count; index += 1) {
    const selection = selectNextPracticeItem(testDeck, {
      now: NOW,
      modeFilter: 'flashcards',
      history,
      sessionSeed: seed,
    });
    if (!selection) throw new Error(`expected selection ${index}`);
    selections.push(selection);
    history.push(selectionHistory(selection));
  }
  return selections;
}

function dailyIndex(ids: string[], cefr = 'A1'): PracticeIndexItem[] {
  return ids.map((id, index) => ({
    lemmaId: id,
    lemma: id,
    cefr,
    modes: ['flashcards', 'matching'],
    hasCloze: false,
    clozeIds: [],
    newOrder: index,
  }));
}

function makeCards(records: Record<string, Partial<CardState>>): Map<string, CardState> {
  const map = new Map<string, CardState>();
  for (const [key, overrides] of Object.entries(records)) {
    map.set(key, stateCard(overrides));
  }
  return map;
}

function review(
  lemmaId: string,
  rating: ReviewLogEntry['rating'],
  reviewedAt: number,
  mode: PracticeMode = 'flashcards',
): ReviewLogEntry {
  return {
    cardKey: cardKey(lemmaId, mode),
    lemmaId,
    mode,
    rating,
    state: State.Review,
    due: reviewedAt + DAY_MS,
    stability: 5,
    difficulty: 4,
    elapsed_days: 1,
    last_elapsed_days: 1,
    scheduled_days: 1,
    learning_steps: 0,
    review: reviewedAt,
  };
}

beforeEach(() => {
  setPracticeMeaningModesForTesting(true);
  clearLoadedSrsState();
  localStorage.clear();
  loadState(localStorage, NOW);
});

describe('lexicon SRS facade', () => {
  test('parses legacy no-separator card keys as flashcards', () => {
    expect(parseCardKey('alpha')).toEqual({
      lemmaId: 'alpha',
      mode: 'flashcards',
      quarantined: false,
    });
  });

  test('parses known card-key modes and schedules backed wave-1 drills', () => {
    for (const mode of PRACTICE_MODES) {
      expect(isPracticeMode(mode)).toBe(true);
      expect(parseCardKey(`alpha::${mode}`)).toEqual({
        lemmaId: 'alpha',
        mode,
        quarantined: false,
      });
    }

    for (const slot of ['2sg', '1pl', '2pl'] as const) {
      expect(parseCardKey(`alpha::imperative::${slot}`)).toEqual({
        lemmaId: 'alpha',
        mode: 'imperative',
        slot,
        quarantined: false,
      });
    }

    for (const mode of ['paradigm', 'stress', 'classify', 'heritage'] as const) {
      const selection = selectNextPracticeItem(modeDeck([{ id: `${mode}-alpha`, modes: [mode] }]), {
        now: NOW,
      });
      expect(selection?.mode).toBe(mode);
    }
    expect(selectNextPracticeItem(modeDeck([{ id: 'synonym-alpha', modes: ['synonym'] }]), { now: NOW })).toBeNull();
    expect(selectNextPracticeItem(modeDeck([{ id: 'paronym-alpha', modes: ['paronym'] }]), { now: NOW })).toBeNull();
  });

  test('imperative SRS keys round-trip through rating, reload, and reselection for all three slots', () => {
    const slots = ['2sg', '1pl', '2pl'] as const;
    const imperativeItems: PracticeImperativeItem[] = slots.map((slot) => ({
      id: `imp_robyty_${slot}`,
      lemmaId: 'робити',
      srsKey: `робити::imperative::${slot}`,
      lemma: 'роби́ти',
      lemmaPlain: 'робити',
      aspect: 'imperf',
      slot,
      slotLabelUa: slot === '2sg' ? '2-га особа однини' : slot === '1pl' ? '1-ша особа множини' : '2-га особа множини',
      target: slot === '2sg' ? 'роби́' : slot === '1pl' ? 'робі́мо' : 'робі́ть',
      targetPlain: slot === '2sg' ? 'роби' : slot === '1pl' ? 'робімо' : 'робіть',
      acceptedAnswers: [slot === '2sg' ? 'роби' : slot === '1pl' ? 'робімо' : 'робіть'],
      options: [{ text: 'роби́', isCorrect: true, code: 'CORRECT' }],
      cefr: 'A2',
    }));

    const deck: PracticeDeckData = {
      ...modeDeck([{ id: 'робити', modes: ['imperative'] }]),
      imperative: imperativeItems,
    };

    // 1. Initial selection: all three slots are new with cardState: null
    const initialCandidates = slots.map((slot) => {
      const key = `робити::imperative::${slot}`;
      const parsed = parseCardKey(key);
      expect(parsed).toEqual({
        lemmaId: 'робити',
        mode: 'imperative',
        slot,
        quarantined: false,
      });
      return key;
    });

    const state1 = loadState(localStorage, NOW);
    for (const key of initialCandidates) {
      expect(state1.cards.get(key)).toBeUndefined();
    }

    const firstSelection = selectNextPracticeItem(deck, { now: NOW, modeFilter: 'imperative' });
    expect(firstSelection).not.toBeNull();
    expect(firstSelection?.mode).toBe('imperative');
    expect(firstSelection?.cardState).toBeNull();
    expect(initialCandidates).toContain(firstSelection?.cardKey);

    // 2. Rate each slot independently
    const reviewTimes = [NOW.getTime(), NOW.getTime() + 1000, NOW.getTime() + 2000];
    slots.forEach((slot, idx) => {
      const rated = rateCard('робити', 'imperative', 'good', reviewTimes[idx], { slotId: slot });
      expect(rated.reps).toBe(1);
      expect(rated.state).toBe(State.Learning);
    });

    // Verify all 3 slots have distinct active card states in current state
    const state2 = loadState(localStorage, NOW);
    for (const slot of slots) {
      const key = `робити::imperative::${slot}`;
      const card = state2.cards.get(key);
      expect(card).toBeDefined();
      expect(card?.reps).toBe(1);
    }

    // 3. Reselection immediately finds non-null cardState for the rated slot
    const secondSelection = selectNextPracticeItem(deck, { now: NOW.getTime() + 3000, modeFilter: 'imperative' });
    expect(secondSelection).not.toBeNull();
    expect(secondSelection?.cardState).not.toBeNull();
    expect(secondSelection?.cardState?.reps).toBe(1);

    // 4. Reload from storage: no quarantine, card states preserved
    const reloaded = loadState(localStorage, NOW.getTime() + 4000);
    for (const slot of slots) {
      const key = `робити::imperative::${slot}`;
      const card = reloaded.cards.get(key);
      expect(card).toBeDefined();
      expect(card?.reps).toBe(1);
    }

    // 5. Direct cardKey rating also updates the specific slot
    rateCard('робити::imperative::1pl', 'easy', NOW.getTime() + 5000);
    const state3 = loadState(localStorage, NOW.getTime() + 5000);
    expect(state3.cards.get('робити::imperative::1pl')?.reps).toBe(2);
    expect(state3.cards.get('робити::imperative::2sg')?.reps).toBe(1);
    expect(state3.cards.get('робити::imperative::2pl')?.reps).toBe(1);

    // 6. Export review event log and restore into fresh storage:
    // preserves 3 independent slot cards, does not collapse into single key
    const exported = exportReviewEventLog(localStorage, NOW.getTime() + 6000);
    const destStorage = new (class {
      readonly values = new Map<string, string>();
      getItem(k: string) { return this.values.get(k) ?? null; }
      setItem(k: string, v: string) { this.values.set(k, v); }
      removeItem(k: string) { this.values.delete(k); }
    })();

    const restored = restoreSrsFromReviewEventExport(exported, destStorage, NOW.getTime() + 6000);
    expect(restored.ok).toBe(true);
    expect(restored.ok && restored.updated).toBe(3);

    const destState = loadState(destStorage, NOW.getTime() + 6000);
    expect(destState.cards.get('робити::imperative::1pl')?.reps).toBe(2);
    expect(destState.cards.get('робити::imperative::2sg')?.reps).toBe(1);
    expect(destState.cards.get('робити::imperative::2pl')?.reps).toBe(1);
    expect(destState.cards.get('робити::imperative')).toBeUndefined();
  });

  test('extendWithLowerDecks preserves and concatenates imperative items during background deck merging', () => {
    const slots = ['2sg', '1pl', '2pl'] as const;
    const imperativeItems: PracticeImperativeItem[] = slots.map((slot) => ({
      id: `imp_robyty_${slot}`,
      lemmaId: 'робити',
      srsKey: `робити::imperative::${slot}`,
      lemma: 'роби́ти',
      lemmaPlain: 'робити',
      aspect: 'imperf',
      slot,
      slotLabelUa: slot === '2sg' ? '2-га особа однини' : slot === '1pl' ? '1-ша особа множини' : '2-га особа множини',
      target: slot === '2sg' ? 'роби́' : slot === '1pl' ? 'робі́мо' : 'робі́ть',
      targetPlain: slot === '2sg' ? 'роби' : slot === '1pl' ? 'робімо' : 'робіть',
      acceptedAnswers: [slot === '2sg' ? 'роби' : slot === '1pl' ? 'робімо' : 'робіть'],
      options: [{ text: 'роби́', isCorrect: true, code: 'CORRECT' }],
      cefr: 'A2',
    }));

    // Base deck (A2) with imperative drills loaded first
    const baseDeck: PracticeDeckData = {
      ...modeDeck([{ id: 'робити', modes: ['imperative'] }]),
      level: 'A2',
      imperative: imperativeItems,
    };

    // Verify selection succeeds before background core shards arrive
    const beforeMerge = selectNextPracticeItem(baseDeck, { now: NOW, modeFilter: 'imperative' });
    expect(beforeMerge).not.toBeNull();
    expect(beforeMerge?.mode).toBe('imperative');

    // Lower deck (e.g. A1 background core shard) arrives with additional core items
    const lowerDeck: PracticeDeckData = {
      ...modeDeck([{ id: 'читати', modes: ['flashcards'] }]),
      level: 'A1',
    };

    // Background merge occurs: extendWithLowerDecks(baseDeck, [lowerDeck])
    const mergedDeck = extendWithLowerDecks(baseDeck, [lowerDeck]);

    // Imperative items must be preserved on the merged deck
    expect(mergedDeck.imperative).toBeDefined();
    expect(mergedDeck.imperative).toHaveLength(3);
    expect(mergedDeck.imperative?.map((item) => item.id)).toEqual(imperativeItems.map((item) => item.id));

    // Selection after merge must continue to find imperative candidates
    const afterMerge = selectNextPracticeItem(mergedDeck, { now: NOW, modeFilter: 'imperative' });
    expect(afterMerge).not.toBeNull();
    expect(afterMerge?.mode).toBe('imperative');
    expect(afterMerge?.lemma.lemmaId).toBe('робити');

    // Also verify concatenation when lower deck also carries imperative items
    const lowerWithImp: PracticeDeckData = {
      ...modeDeck([{ id: 'пити', modes: ['imperative'] }]),
      level: 'A1',
      imperative: [
        {
          id: 'imp_pyty_2sg',
          lemmaId: 'пити',
          srsKey: 'пити::imperative::2sg',
          lemma: 'пи́ти',
          lemmaPlain: 'пити',
          aspect: 'imperf',
          slot: '2sg',
          slotLabelUa: '2-га особа однини',
          target: 'пий',
          targetPlain: 'пий',
          acceptedAnswers: ['пий'],
          options: [{ text: 'пий', isCorrect: true, code: 'CORRECT' }],
          cefr: 'A1',
        },
      ],
    };

    const combined = extendWithLowerDecks(baseDeck, [lowerWithImp]);
    expect(combined.imperative).toHaveLength(4);
    expect(combined.imperative?.map((i) => i.lemmaId)).toContain('робити');
    expect(combined.imperative?.map((i) => i.lemmaId)).toContain('пити');
  });

  test('emits heritage candidates from published items in mixed and focus modes', () => {
    const testDeck = modeDeck([{ id: 'heritage-alpha', modes: ['heritage'] }]);

    const mixed = selectNextPracticeItem(testDeck, { now: NOW, modeFilter: 'mixed' });
    const focused = selectNextPracticeItem(testDeck, { now: NOW, modeFilter: 'heritage' });

    expect(mixed?.mode).toBe('heritage');
    expect(mixed?.heritage?.heritageId).toBe('heritage-alpha:heritage:1');
    expect(mixed?.cardKey).toBe(cardKey('heritage-alpha', 'heritage'));
    expect(focused?.mode).toBe('heritage');
    expect(focused?.heritage?.heritageId).toBe('heritage-alpha:heritage:1');
    expect(focused?.cardKey).toBe(cardKey('heritage-alpha', 'heritage'));
  });

  test('classify rotates outcome sets while keeping one SRS card key', () => {
    const testDeck = modeDeck([{ id: 'classify-alpha', modes: ['classify'] }]);
    const first = selectNextPracticeItem(testDeck, { now: NOW, modeFilter: 'classify' });

    if (!first) throw new Error('expected classify selection');
    expect(first?.mode).toBe('classify');
    expect(first?.cardKey).toBe(cardKey('classify-alpha', 'classify'));
    expect(first?.classifySetId).toBe('gender');

    const history: SelectionHistoryItem[] = [
      {
        itemId: first.itemId,
        lemmaId: first.lemma.lemmaId,
        mode: first.mode,
        classifySetId: first.classifySetId,
      },
    ];
    const rotated = selectNextPracticeItem(testDeck, { now: NOW, modeFilter: 'classify', history });

    expect(rotated?.cardKey).toBe(first.cardKey);
    expect(rotated?.classifySetId).toBe('pos');
  });

  test('quarantines explicit unknown card-key modes without rewriting stored state', () => {
    const listeningCard = stateCard({ due: NOW.getTime() - HOUR_MS, stability: 99 });
    const garbageCard = stateCard({ due: NOW.getTime() - DAY_MS, stability: 88 });
    const raw = JSON.stringify({
      version: 3,
      cards: {
        'alpha::listening': listeningCard,
        'beta::garbage': garbageCard,
      },
      reviews: [],
      lastSavedAt: NOW.getTime(),
    });
    localStorage.setItem(SRS_STORAGE_KEY, raw);

    const state = loadState(localStorage, NOW);

    expect(parseCardKey('alpha::listening')).toEqual({
      lemmaId: 'alpha',
      mode: null,
      rawMode: 'listening',
      quarantined: true,
    });
    expect(parseCardKey('beta::garbage')).toEqual({
      lemmaId: 'beta',
      mode: null,
      rawMode: 'garbage',
      quarantined: true,
    });
    expect([...state.cards.keys()]).toEqual(['alpha::listening', 'beta::garbage']);
    expect(
      selectNextPracticeItem(modeDeck([{ id: 'alpha', modes: ['listening' as PracticeMode] }]), {
        now: NOW,
      }),
    ).toBeNull();

    expect(saveState(state, localStorage, NOW.getTime())).toEqual({ ok: true });
    const saved = JSON.parse(localStorage.getItem(SRS_STORAGE_KEY) ?? '{}');
    expect(saved.cards['alpha::listening']).toEqual(listeningCard);
    expect(saved.cards['beta::garbage']).toEqual(garbageCard);
  });

  test('stability counters and selector debt skip quarantined unknown-mode cards', () => {
    const state = loadState(localStorage, NOW);
    state.cards.set('alpha::garbage', stateCard({ stability: 99, due: NOW.getTime() - DAY_MS }));
    state.cards.set('beta::listening', stateCard({ stability: 99, due: NOW.getTime() - DAY_MS }));
    state.cards.set(
      cardKey('gamma', 'choice'),
      stateCard({ stability: 5, due: NOW.getTime() - HOUR_MS }),
    );

    expect(masteredCount(21)).toBe(0);
    expect(masteredCount(21, 'choice')).toBe(0);

    const selection = selectNextPracticeItem(
      modeDeck([
        { id: 'alpha', modes: ['garbage' as PracticeMode] },
        { id: 'gamma', modes: ['choice'] },
      ]),
      {
        now: NOW,
        history: [
          { itemId: 'choice-1', lemmaId: 'choice-1', mode: 'choice' },
          { itemId: 'choice-2', lemmaId: 'choice-2', mode: 'choice' },
        ],
      },
    );

    expect(selection?.lemma.lemmaId).toBe('gamma');
    expect(selection?.mode).toBe('choice');
  });

  test('practice mode set is coupled to the deck-version sentinel', () => {
    const versionByModeSet: Record<string, number> = {
      'flashcards|matching|choice|cloze|paradigm|stress|heritage|synonym|classify|paronym': 3,
      'flashcards|matching|choice|cloze|paradigm|stress|heritage|synonym|classify|paronym|antonym': 4,
      'flashcards|matching|choice|cloze|paradigm|stress|heritage|synonym|classify|paronym|antonym|homonym': 5,
      'flashcards|matching|choice|cloze|paradigm|stress|heritage|synonym|classify|paronym|antonym|homonym|imperative': 6,
    };

    expect(versionByModeSet[PRACTICE_MODES.join('|')]).toBe(PRACTICE_MODE_DECK_VERSION);
  });

  test('schedules deterministically with FSRS defaults', () => {
    const first = rateCard('alpha', 'good', NOW);
    localStorage.clear();
    loadState(localStorage, NOW);
    const second = rateCard('alpha', 'good', NOW);

    expect(second).toEqual(first);
    expect(first.reps).toBe(1);
    expect(first.due).toBe(new Date('2026-06-23T12:10:00.000Z').getTime());
  });

  test('keys cards by lemmaId and mode', () => {
    rateCard('alpha', 'choice', 'easy', NOW);
    const state = loadState(localStorage, NOW);

    expect(state.cards.has(cardKey('alpha', 'choice'))).toBe(true);
    expect(state.cards.has(cardKey('alpha', 'flashcards'))).toBe(false);
    expect(state.reviews[0]).toMatchObject({
      lemmaId: 'alpha',
      mode: 'choice',
      cardKey: cardKey('alpha', 'choice'),
    });
  });

  test('migrates legacy storage into flashcard card keys and writes backup', () => {
    const oldRaw = JSON.stringify({
      version: 1,
      cards: {
        alpha: {
          due: '2026-06-24T12:00:00.000Z',
          stability: 12,
          difficulty: 4,
          elapsed_days: 0,
          scheduled_days: 1,
          learning_steps: 2,
          lapses: 0,
          state: 2,
        },
      },
      reviews: [],
    });
    localStorage.setItem(SRS_STORAGE_KEY, oldRaw);

    const state = loadState(localStorage, NOW);

    expect(state.flags.migrated).toBe(true);
    expect(state.flags.backupWritten).toBe(true);
    expect(localStorage.getItem(SRS_BACKUP_KEY)).toBe(oldRaw);
    expect(state.cards.get(cardKey('alpha', 'flashcards'))?.due).toBe(
      new Date('2026-06-24T12:00:00.000Z').getTime(),
    );
  });

  test('refreshing a saved answer neither parses the schedule again nor scans events for backfill', () => {
    const storage = new SizeLimitedStorage(Number.MAX_SAFE_INTEGER);
    loadState(storage, NOW);
    rateCard('alpha', 'good', NOW);
    const saved = storage.getItem(SRS_STORAGE_KEY);
    const reads = vi.spyOn(storage, 'getItem');
    const parse = vi.spyOn(JSON, 'parse');
    try {
      const state = loadState(storage, NOW);
      expect(state.reviews.map((review) => review.lemmaId)).toEqual(['alpha']);
      expect(reads).toHaveBeenCalledWith(SRS_STORAGE_KEY);
      expect(parse).not.toHaveBeenCalledWith(saved);
      expect(reads).not.toHaveBeenCalledWith(REVIEW_EVENTS_STORAGE_KEY);
    } finally {
      parse.mockRestore();
      reads.mockRestore();
    }
  });

  test('a rating from a stale tab preserves the other tab’s newer cards and reviews', () => {
    const other = new SizeLimitedStorage(Number.MAX_SAFE_INTEGER);
    loadState(other, NOW);
    rateCard('alpha', 'good', NOW);
    const newer = other.getItem(SRS_STORAGE_KEY)!;
    loadState(localStorage, NOW);
    localStorage.setItem(SRS_STORAGE_KEY, newer);

    rateCard('beta', 'hard', NOW.getTime() + HOUR_MS);

    const stored = JSON.parse(localStorage.getItem(SRS_STORAGE_KEY)!);
    expect(Object.keys(stored.cards)).toEqual(['alpha::flashcards', 'beta::flashcards']);
    expect(stored.reviews.map((review: ReviewLogEntry) => review.lemmaId)).toEqual(['alpha', 'beta']);
  });

  test('a restore that storage refuses is not kept as saved progress', () => {
    const storage = new SizeLimitedStorage(Number.MAX_SAFE_INTEGER);
    loadState(storage, NOW);
    rateCard('alpha', 'good', NOW);
    const exported = exportReviewEventLog(storage, NOW.getTime());
    exported.events = exported.events.map((event) => ({
      ...event,
      eventId: `${event.eventId.slice(0, -1)}${event.eventId.endsWith('0') ? '1' : '0'}`,
      lemmaId: 'beta',
    }));
    const write = storage.setItem.bind(storage);
    vi.spyOn(storage, 'setItem').mockImplementation((key, value) => {
      if (key === SRS_STORAGE_KEY) throw new Error('refused');
      write(key, value);
    });

    expect(restoreSrsFromReviewEventExport(exported, storage, NOW)).toMatchObject({ ok: true, persisted: false });
    expect([...loadState(storage, NOW).cards.keys()]).toEqual(['alpha::flashcards']);
  });

  test('repeated ratings keep the first backup and still persist every primary update', () => {
    const storage = new SizeLimitedStorage(Number.MAX_SAFE_INTEGER);
    loadState(storage, NOW);
    rateCard('alpha', 'good', NOW);
    const first = storage.getItem(SRS_STORAGE_KEY);
    rateCard('beta', 'hard', NOW.getTime() + HOUR_MS);
    rateCard('gamma', 'good', NOW.getTime() + 2 * HOUR_MS);

    expect(storage.writes.filter((key) => key === SRS_BACKUP_KEY)).toHaveLength(1);
    expect(storage.getItem(SRS_BACKUP_KEY)).toBe(first);
    expect(JSON.parse(storage.getItem(SRS_STORAGE_KEY)!).reviews).toHaveLength(3);
  });

  test('progress saved by the previous version is read whole and saved back in the format that version reads', () => {
    // Written by the code before answers reused the loaded state (72b6b73f0c), after full storage folded reviews into totals.
    const previous =
      '{"version":4,"cards":{"alpha::flashcards":{"due":1782065130000,"stability":5.31879273,"difficulty":4.75285849,"elapsed_days":0,"scheduled_days":0,"learning_steps":1,"reps":2,"lapses":0,"state":1,"last_review":1782064800000},"beta::choice":{"due":1782069000000,"stability":1.88678762,"difficulty":6.40211507,"elapsed_days":0,"scheduled_days":0,"learning_steps":1,"reps":2,"lapses":0,"state":1,"last_review":1782068400000},"робити::imperative::1pl":{"due":1782763200000,"stability":8.2956,"difficulty":1,"elapsed_days":0,"scheduled_days":8,"learning_steps":0,"reps":1,"lapses":0,"state":2,"last_review":1782072000000}},"reviews":[{"cardKey":"beta::choice","lemmaId":"beta","mode":"choice","rating":"good","state":1,"due":1781960400000,"stability":0.212,"difficulty":6.4133,"elapsed_days":0,"last_elapsed_days":0,"scheduled_days":0,"learning_steps":0,"review":1782068400000},{"cardKey":"робити::imperative::1pl","lemmaId":"робити","mode":"imperative","rating":"easy","state":0,"due":1782072000000,"stability":0,"difficulty":0,"elapsed_days":0,"last_elapsed_days":0,"scheduled_days":0,"learning_steps":0,"review":1782072000000}],"reviewAggregates":{"alpha::flashcards":{"ratings":{"again":0,"hard":1,"good":1,"easy":0},"firstReview":1781956800000,"lastReview":1782064800000},"beta::choice":{"ratings":{"again":1,"hard":0,"good":0,"easy":0},"firstReview":1781960400000,"lastReview":1781960400000}},"lastSavedAt":1782072000000}';
    const saved = JSON.parse(previous);
    const storage = new SizeLimitedStorage(Number.MAX_SAFE_INTEGER, { [SRS_STORAGE_KEY]: previous });

    const state = loadState(storage, NOW);
    expect(Object.fromEntries(state.cards)).toEqual(saved.cards);
    expect(state.reviews).toEqual(saved.reviews);
    expect(state.reviewAggregates).toEqual(saved.reviewAggregates);
    expect(storage.getItem(SRS_STORAGE_KEY)).toBe(previous);

    rateCard('gamma', 'good', NOW);
    const next = JSON.parse(storage.getItem(SRS_STORAGE_KEY)!);
    const { 'gamma::flashcards': added, ...others } = next.cards;
    expect(next).toEqual({
      version: saved.version,
      cards: next.cards,
      reviews: [...saved.reviews, next.reviews.at(-1)],
      reviewAggregates: saved.reviewAggregates,
      lastSavedAt: NOW.getTime(),
    });
    expect(others).toEqual(saved.cards);
    expect(Object.keys(added).sort()).toEqual(Object.keys(saved.cards['alpha::flashcards']).sort());
    expect(Object.keys(next.reviews.at(-1)).sort()).toEqual(Object.keys(saved.reviews[0]).sort());
  });

  test('backs up existing raw state before save overwrites', () => {
    rateCard('alpha', 'good', NOW);
    const before = localStorage.getItem(SRS_STORAGE_KEY);

    rateCard('alpha', 'hard', new Date('2026-06-23T12:10:00.000Z'));

    expect(localStorage.getItem(SRS_BACKUP_KEY)).toBe(before);
  });

  test('writes the primary state before the best-effort backup', () => {
    const storage = new SizeLimitedStorage(Number.MAX_SAFE_INTEGER);
    loadState(storage, NOW);
    rateCard('alpha', 'good', NOW);
    storage.writes.length = 0;

    rateCard('alpha', 'hard', new Date('2026-06-23T12:10:00.000Z'));

    expect(storage.writes.indexOf(SRS_STORAGE_KEY)).toBeLessThan(
      storage.writes.indexOf(SRS_BACKUP_KEY),
    );
  });

  test('keeps a successful primary state when the backup write fails', () => {
    const storage = new BackupFailingStorage(Number.MAX_SAFE_INTEGER);
    const state = loadState(storage, NOW);
    rateCard('alpha', 'good', NOW);

    rateCard('alpha', 'hard', new Date('2026-06-23T12:10:00.000Z'));

    const persisted = JSON.parse(storage.getItem(SRS_STORAGE_KEY) ?? '{}');
    expect(persisted.cards[cardKey('alpha', 'flashcards')].reps).toBe(2);
    expect(state.flags.backupWritten).toBe(false);
    expect(state.flags.storageWriteFailed).toBe(false);
  });

  test('recovers a rating by dropping the backup when it is the quota blocker', () => {
    const seedStorage = new SizeLimitedStorage(Number.MAX_SAFE_INTEGER);
    loadState(seedStorage, NOW);
    rateCard('alpha', 'good', NOW);
    const previousRaw = seedStorage.getItem(SRS_STORAGE_KEY);
    const settingsRaw = seedStorage.getItem(SRS_SETTINGS_KEY);
    if (!previousRaw) throw new Error('expected seeded SRS state');

    const probeStorage = new SizeLimitedStorage(Number.MAX_SAFE_INTEGER, {
      [SRS_STORAGE_KEY]: previousRaw,
      ...(settingsRaw ? { [SRS_SETTINGS_KEY]: settingsRaw } : {}),
    });
    loadState(probeStorage, NOW);
    rateCard('alpha', 'hard', new Date('2026-06-23T12:10:00.000Z'));
    const nextRaw = probeStorage.getItem(SRS_STORAGE_KEY);
    const nextSettingsRaw = probeStorage.getItem(SRS_SETTINGS_KEY);
    if (!nextRaw || !nextSettingsRaw) throw new Error('expected next persisted SRS state');

    const storage = new SizeLimitedStorage(nextRaw.length + nextSettingsRaw.length + 1, {
      [SRS_STORAGE_KEY]: previousRaw,
      [SRS_BACKUP_KEY]: previousRaw,
      [SRS_SETTINGS_KEY]: nextSettingsRaw,
    });
    loadState(storage, NOW);

    rateCard('alpha', 'hard', new Date('2026-06-23T12:10:00.000Z'));

    const persisted = JSON.parse(storage.getItem(SRS_STORAGE_KEY) ?? '{}');
    expect(persisted.cards[cardKey('alpha', 'flashcards')].reps).toBe(2);
    expect(storage.removals).toContain(SRS_BACKUP_KEY);
    expect(loadState(storage, NOW).flags.storageFull).toBe(false);
  });

  test('keeps the rating in memory and exposes a storage-full state after exhausted recovery', () => {
    const storage = new SizeLimitedStorage(1);
    loadState(storage, NOW);

    const card = rateCard('alpha', 'good', NOW);
    const state = loadState(storage, NOW);

    expect(state.cards.get(cardKey('alpha', 'flashcards'))).toEqual(card);
    expect(state.flags.storageFull).toBe(true);
  });

  test('migrates and compacts oversized review history without changing card schedules', () => {
    const cards = {
      [cardKey('alpha', 'flashcards')]: stateCard({ due: NOW.getTime() + DAY_MS, stability: 12 }),
      [cardKey('beta', 'choice')]: stateCard({ due: NOW.getTime() + 2 * DAY_MS, stability: 24 }),
    };
    const reviews = Array.from({ length: MAX_RAW_REVIEW_LOG_ENTRIES + 3 }, (_unused, index) =>
      reviewEntry(index, index % 2 === 0 ? 'alpha' : 'beta'),
    );
    const oldRaw = JSON.stringify({
      version: 3,
      cards,
      reviews,
      lastSavedAt: NOW.getTime(),
    });
    const storage = new SizeLimitedStorage(Number.MAX_SAFE_INTEGER, { [SRS_STORAGE_KEY]: oldRaw });

    const state = loadState(storage, NOW);
    const saved = JSON.parse(storage.getItem(SRS_STORAGE_KEY) ?? '{}');

    expect(state.flags.migrated).toBe(true);
    expect(JSON.stringify(saved.cards)).toBe(JSON.stringify(cards));
    expect(saved.reviews).toEqual(reviews.slice(-MAX_RAW_REVIEW_LOG_ENTRIES));
    expect(saved.reviewAggregates[cardKey('alpha', 'flashcards')]).toEqual({
      ratings: { again: 0, hard: 0, good: 2, easy: 0 },
      firstReview: reviews[0].review,
      lastReview: reviews[2].review,
    });
    expect(saved.reviewAggregates[cardKey('beta', 'flashcards')]).toEqual({
      ratings: { again: 1, hard: 0, good: 0, easy: 0 },
      firstReview: reviews[1].review,
      lastReview: reviews[1].review,
    });
  });

  test('bounds persisted review-state size across simulated long-term sessions', () => {
    const sessions = MAX_RAW_REVIEW_LOG_ENTRIES * 3;
    const reviews = Array.from({ length: sessions }, (_unused, index) =>
      reviewEntry(index, `card-${index % 4}`),
    );
    const oldRaw = JSON.stringify({ version: 3, cards: {}, reviews, lastSavedAt: NOW.getTime() });
    const storage = new SizeLimitedStorage(Number.MAX_SAFE_INTEGER, { [SRS_STORAGE_KEY]: oldRaw });

    const state = loadState(storage, NOW);
    const savedRaw = storage.getItem(SRS_STORAGE_KEY) ?? '';
    const aggregatedCount = Object.values(state.reviewAggregates).reduce(
      (total, aggregate) => total + Object.values(aggregate.ratings).reduce((sum, count) => sum + count, 0),
      0,
    );

    expect(state.reviews).toHaveLength(MAX_RAW_REVIEW_LOG_ENTRIES);
    expect(aggregatedCount).toBe(sessions - MAX_RAW_REVIEW_LOG_ENTRIES);
    expect(savedRaw.length).toBeLessThan(oldRaw.length / 2);
  });

  test('keeps corrupt storage and surfaces fallback flag', () => {
    localStorage.setItem(SRS_STORAGE_KEY, '{not json');

    const state = loadState(localStorage, NOW);
    const result = saveState(state, localStorage, NOW.getTime());

    expect(state.flags.corrupt).toBe(true);
    expect(result.ok).toBe(false);
    expect(localStorage.getItem(SRS_STORAGE_KEY)).toBe('{not json');
  });

  test('ignores stored FSRS parameters so low request_retention cannot bypass the 36500-day cap or corrupt state (defect class: stored_fsrs_params_override_site_constants)', () => {
    const existingCard = stateCard({ due: NOW.getTime() + DAY_MS, stability: 5 });
    const storedProgress = JSON.stringify({
      version: 4,
      cards: { [cardKey('beta', 'flashcards')]: existingCard },
      reviews: [],
      lastSavedAt: NOW.getTime(),
    });
    const learnerDailyNew = JSON.stringify({ date: '2026-06-23', count: 3 });

    localStorage.setItem(SRS_STORAGE_KEY, storedProgress);
    localStorage.setItem(PRACTICE_NEW_CARDS_KEY, learnerDailyNew);
    localStorage.setItem(
      SRS_SETTINGS_KEY,
      JSON.stringify({
        version: 1,
        params: {
          request_retention: 0.05,
          maximum_interval: 5,
          enable_fuzz: true,
          enable_short_term: false,
          w: [0.1],
          learning_steps: ['99m'],
          relearning_steps: ['99m'],
        },
      }),
    );

    const loaded = loadState(localStorage, NOW);
    expect(loaded.flags.corrupt).toBe(false);
    expect(loaded.flags.settingsCorrupt).toBe(false);
    const params = practiceFsrsParams();
    expect(params.request_retention).toBe(0.9);
    expect(params.maximum_interval).toBe(36500);
    expect(params.enable_fuzz).toBe(false);
    expect(params.enable_short_term).toBe(true);
    expect(params.w).toHaveLength(21);
    expect(params.learning_steps).toEqual(['1m', '10m']);
    expect(params.relearning_steps).toEqual(['10m']);

    const rated = rateCard('alpha', 'easy', NOW);
    expect(Number.isFinite(rated.due)).toBe(true);
    expect(rated.scheduled_days).toBeGreaterThan(0);
    expect(rated.scheduled_days).toBeLessThanOrEqual(36500);

    const reloaded = loadState(localStorage, NOW);
    expect(reloaded.flags.corrupt).toBe(false);
    expect(reloaded.cards.get(cardKey('beta', 'flashcards'))).toEqual(existingCard);
    expect(localStorage.getItem(PRACTICE_NEW_CARDS_KEY)).toBe(learnerDailyNew);

    for (const badSettings of [
      '{bad json',
      'null',
      JSON.stringify({ version: 1, params: null }),
      JSON.stringify({ version: 1, params: [] }),
      JSON.stringify({ version: 2, params: {} }),
    ]) {
      localStorage.setItem(SRS_SETTINGS_KEY, badSettings);
      const fallback = loadState(localStorage, NOW);
      expect(fallback.flags.corrupt).toBe(false);
      expect(fallback.flags.settingsCorrupt).toBe(true);
      expect(practiceFsrsParams().request_retention).toBe(0.9);
      expect(practiceFsrsParams().maximum_interval).toBe(36500);
    }
  });

  test('due queue includes new cards and excludes future reviews per mode', () => {
    const entries = deck(['alpha', 'beta']);

    rateCard('alpha', 'flashcards', 'good', NOW);

    expect(getDueQueue(entries, NOW).map((entry) => entry.lemmaId)).toEqual(['beta']);
  });

  test('counts mastered cards for the requested mode', () => {
    const state = loadState(localStorage, NOW);
    state.cards.set(cardKey('alpha', 'flashcards'), stateCard({ stability: 30 }));
    state.cards.set(cardKey('alpha', 'choice'), stateCard({ stability: 30 }));
    state.cards.set(cardKey('beta', 'flashcards'), stateCard({ stability: 5 }));

    expect(masteredCount(21)).toBe(1);
    expect(masteredCount(21, 'choice')).toBe(1);
  });

  test('selector keeps lapsed cards ahead of hard variety drops', () => {
    const state = loadState(localStorage, NOW);
    state.cards.set(cardKey('alpha', 'choice'), stateCard({ lapses: 1, due: NOW.getTime() - 1000 }));
    const selection = selectNextPracticeItem(practiceDeck(), {
      now: NOW,
      modeFilter: 'choice',
      history: [
        {
          itemId: 'alpha:choice',
          lemmaId: 'alpha',
          mode: 'choice',
        },
      ],
    });

    expect(selection?.lemma.lemmaId).toBe('alpha');
    expect(selection?.lapsed).toBe(true);
  });

  test('selector applies soft variety across realistic due-time spread', () => {
    const state = loadState(localStorage, NOW);
    state.cards.set(cardKey('alpha', 'flashcards'), stateCard({ due: NOW.getTime() - 45 * 60 * 1000 }));
    state.cards.set(cardKey('beta', 'choice'), stateCard({ due: NOW.getTime() - 5 * 60 * 1000 }));
    const history: SelectionHistoryItem[] = [
      { itemId: 'old-flash-1', lemmaId: 'old-1', mode: 'flashcards' },
      { itemId: 'old-flash-2', lemmaId: 'old-2', mode: 'flashcards' },
      { itemId: 'old-flash-3', lemmaId: 'old-3', mode: 'flashcards' },
    ];

    const selection = selectNextPracticeItem(modeDeck([
      { id: 'alpha', modes: ['flashcards'] },
      { id: 'beta', modes: ['choice'] },
    ]), {
      now: NOW,
      history,
    });

    expect(selection?.mode).toBe('choice');
    expect(selection?.lemma.lemmaId).toBe('beta');
  });

  test('soft variety never overtakes a genuinely more-due card (no penalty leak across urgency buckets)', () => {
    const state = loadState(localStorage, NOW);
    // alpha is ~10h more overdue but in the recently-spammed mode (max variety penalty);
    // beta is only just due in a fresh mode. The more-due card MUST still win — the soft
    // penalty (tens) must never overtake hours of real urgency.
    state.cards.set(cardKey('alpha', 'flashcards'), stateCard({ due: NOW.getTime() - 10 * HOUR_MS }));
    state.cards.set(cardKey('beta', 'choice'), stateCard({ due: NOW.getTime() }));
    const history: SelectionHistoryItem[] = [
      { itemId: 'h1', lemmaId: 'h1', mode: 'flashcards' },
      { itemId: 'h2', lemmaId: 'h2', mode: 'flashcards' },
      { itemId: 'h3', lemmaId: 'h3', mode: 'flashcards' },
    ];

    const selection = selectNextPracticeItem(modeDeck([
      { id: 'alpha', modes: ['flashcards'] },
      { id: 'beta', modes: ['choice'] },
    ]), {
      now: NOW,
      history,
    });

    expect(selection?.lemma.lemmaId).toBe('alpha');
  });

  test('selector never borrows not-due cards while overdue cards exist', () => {
    const state = loadState(localStorage, NOW);
    state.cards.set(cardKey('alpha', 'flashcards'), stateCard({ due: NOW.getTime() - HOUR_MS }));
    state.cards.set(cardKey('beta', 'choice'), stateCard({ due: NOW.getTime() + DAY_MS }));

    const selection = selectNextPracticeItem(modeDeck([
      { id: 'alpha', modes: ['flashcards'] },
      { id: 'beta', modes: ['choice'] },
    ]), {
      now: NOW,
      history: [
        { itemId: 'choice-1', lemmaId: 'x1', mode: 'choice' },
        { itemId: 'choice-2', lemmaId: 'x2', mode: 'choice' },
        { itemId: 'choice-3', lemmaId: 'x3', mode: 'choice' },
      ],
    });

    expect(selection?.lemma.lemmaId).toBe('alpha');
    expect(selection?.due).toBeLessThanOrEqual(NOW.getTime());
  });

  test('selector widens the due window before borrowing farther not-due cards', () => {
    const state = loadState(localStorage, NOW);
    state.cards.set(cardKey('alpha', 'flashcards'), stateCard({ due: NOW.getTime() + 2 * HOUR_MS }));
    state.cards.set(cardKey('beta', 'flashcards'), stateCard({ due: NOW.getTime() + 2 * DAY_MS }));

    const selection = selectNextPracticeItem(modeDeck([
      { id: 'alpha', modes: ['flashcards'] },
      { id: 'beta', modes: ['flashcards'] },
    ]), {
      now: NOW,
      history: [{ itemId: 'recent-alpha', lemmaId: 'alpha', mode: 'flashcards' }],
    });

    expect(selection?.lemma.lemmaId).toBe('alpha');
  });

  test('selector mode debt surfaces a starved due mode', () => {
    const state = loadState(localStorage, NOW);
    state.cards.set(cardKey('alpha', 'flashcards'), stateCard({ due: NOW.getTime() - 10 * 60 * 1000 }));
    state.cards.set(cardKey('beta', 'choice'), stateCard({ due: NOW.getTime() - 10 * 60 * 1000 }));
    state.cards.set(cardKey('gamma', 'matching'), stateCard({ due: NOW.getTime() - 10 * 60 * 1000 }));

    const history: SelectionHistoryItem[] = [
      { itemId: 'f1', lemmaId: 'f1', mode: 'flashcards' },
      { itemId: 'f2', lemmaId: 'f2', mode: 'flashcards' },
      { itemId: 'c1', lemmaId: 'c1', mode: 'choice' },
      { itemId: 'c2', lemmaId: 'c2', mode: 'choice' },
    ];
    const selection = selectNextPracticeItem(modeDeck([
      { id: 'alpha', modes: ['flashcards'] },
      { id: 'beta', modes: ['choice'] },
      { id: 'gamma', modes: ['matching'] },
    ]), {
      now: NOW,
      history,
    });

    expect(selection?.mode).toBe('matching');
  });

  test('selector uses the session seed only as a stable tied-new-card tiebreak', () => {
    const testDeck = flashcardDeck(
      Array.from({ length: 30 }, (_, index) => ({ id: `seeded-${String(index).padStart(2, '0')}` })),
    );

    const firstRun = newCardSequence(testDeck, 12345, 10).map((selection) => selection.itemId);
    const secondRun = newCardSequence(testDeck, 12345, 10).map((selection) => selection.itemId);
    const differentSeedRun = newCardSequence(testDeck, 54321, 10).map((selection) => selection.itemId);

    expect(secondRun).toEqual(firstRun);
    expect(differentSeedRun).not.toEqual(firstRun);
  });

  test('a curated mixed session keeps explicit item and lemma variety while every card is new', () => {
    const allowedIds = Array.from({ length: 48 }, (_, index) => `curated-${index}`);
    const fullDeck = modeDeck([
      ...allowedIds.map((id) => ({ id, modes: ['flashcards', 'matching', 'choice'] as PracticeMode[] })),
      ...Array.from({ length: 48 }, (_, index) => ({
        id: `outside-${index}`,
        modes: ['flashcards', 'matching', 'choice'] as PracticeMode[],
      })),
    ]);
    const allowed = new Set(allowedIds);
    const curatedDeck = {
      ...fullDeck,
      index: fullDeck.index.filter((item) => allowed.has(item.lemmaId)),
    };
    const history: SelectionHistoryItem[] = [];
    const selections: PracticeSelection[] = [];

    // No cards are rated in this simulation: all draws remain new and due. Across
    // 24 draws, the selector must still avoid a repetitive curated-session opening.
    for (let draw = 0; draw < 24; draw += 1) {
      const selection = selectNextPracticeItem(curatedDeck, {
        now: NOW,
        history,
        modeFilter: 'mixed',
        sessionSeed: 6251,
      });
      if (!selection) throw new Error(`expected curated selection ${draw}`);
      selections.push(selection);
      history.push(selectionHistory(selection));
    }

    const uniqueItemRatio = new Set(selections.map((selection) => selection.itemId)).size / selections.length;
    const uniqueLemmaRatio = new Set(selections.map((selection) => selection.lemma.lemmaId)).size / selections.length;
    expect(uniqueItemRatio).toBeGreaterThanOrEqual(0.95);
    expect(uniqueLemmaRatio).toBeGreaterThanOrEqual(0.9);
    expect(selections.every((selection) => allowed.has(selection.lemma.lemmaId))).toBe(true);
  });

  test('selector returns immutable snapshots of cached candidates', () => {
    const testDeck = flashcardDeck([{ id: 'snapshot' }]);
    const first = selectNextPracticeItem(testDeck, {
      now: NOW,
      modeFilter: 'flashcards',
      sessionSeed: 12345,
    });
    if (!first) throw new Error('expected first selection');
    const firstPolarity = first.choicePolarity;

    selectNextPracticeItem(testDeck, {
      now: NOW,
      modeFilter: 'flashcards',
      history: [selectionHistory(first)],
      sessionSeed: 12345,
    });

    expect(first.choicePolarity).toBe(firstPolarity);
  });

  test('due and lapsed cards beat tied new cards regardless of seed', () => {
    const state = loadState(localStorage, NOW);
    state.cards.set(cardKey('due-review', 'flashcards'), stateCard({ due: NOW.getTime() }));
    const testDeck = flashcardDeck([
      { id: 'fresh-a' },
      { id: 'fresh-b' },
      { id: 'due-review' },
      { id: 'fresh-c' },
    ]);

    for (const seed of [1, 987654321]) {
      const selection = selectNextPracticeItem(testDeck, {
        now: NOW,
        modeFilter: 'flashcards',
        sessionSeed: seed,
      });
      expect(selection?.lemma.lemmaId).toBe('due-review');
      expect(selection?.cardState).toBeTruthy();
    }

    state.cards.set(cardKey('lapsed-review', 'flashcards'), stateCard({ lapses: 1, due: NOW.getTime() - HOUR_MS }));
    const lapsedDeck = flashcardDeck([
      { id: 'fresh-a' },
      { id: 'lapsed-review' },
      { id: 'fresh-b' },
    ]);
    for (const seed of [1, 987654321]) {
      const selection = selectNextPracticeItem(lapsedDeck, {
        now: NOW,
        modeFilter: 'flashcards',
        sessionSeed: seed,
      });
      expect(selection?.lemma.lemmaId).toBe('lapsed-review');
      expect(selection?.lapsed).toBe(true);
    }
  });

  test('B1 decks introduce B1 new cards before same-urgency lower-level cards', () => {
    const testDeck = flashcardDeck(
      [
        ...Array.from({ length: 10 }, (_, index) => ({ id: `a1-${index}`, cefr: 'A1' })),
        ...Array.from({ length: 10 }, (_, index) => ({ id: `a2-${index}`, cefr: 'A2' })),
        ...Array.from({ length: 10 }, (_, index) => ({ id: `b1-${index}`, cefr: 'B1' })),
      ],
      'B1',
    );

    const firstIntroductions = newCardSequence(testDeck, 20260706, 8);

    expect(firstIntroductions.map((selection) => selection.indexItem.cefr)).toEqual(
      Array.from({ length: 8 }, () => 'B1'),
    );
  });

  test('B1 sessions prefer B1 due reviews over same-urgency lower-level reviews', () => {
    const state = loadState(localStorage, NOW);
    state.cards.set(cardKey('a1-word', 'flashcards'), stateCard({ due: NOW.getTime() - HOUR_MS }));
    state.cards.set(cardKey('b1-word', 'flashcards'), stateCard({ due: NOW.getTime() - HOUR_MS }));
    saveState(state, localStorage, NOW.getTime());

    const testDeck = flashcardDeck(
      [
        { id: 'a1-word', cefr: 'A1' },
        { id: 'b1-word', cefr: 'B1' },
      ],
      'B1',
    );
    const selection = selectNextPracticeItem(testDeck, { now: NOW, modeFilter: 'flashcards' });

    expect(selection?.lemma.lemmaId).toBe('b1-word');
    expect(selection?.indexItem.cefr).toBe('B1');
  });

  test('A2 sessions prefer A2 due reviews over same-urgency A1 reviews', () => {
    const state = loadState(localStorage, NOW);
    state.cards.set(cardKey('a1-word', 'flashcards'), stateCard({ due: NOW.getTime() - HOUR_MS }));
    state.cards.set(cardKey('a2-word', 'flashcards'), stateCard({ due: NOW.getTime() - HOUR_MS }));
    saveState(state, localStorage, NOW.getTime());

    const testDeck = flashcardDeck(
      [
        { id: 'a1-word', cefr: 'A1' },
        { id: 'a2-word', cefr: 'A2' },
      ],
      'A2',
    );
    const selection = selectNextPracticeItem(testDeck, { now: NOW, modeFilter: 'flashcards' });

    expect(selection?.lemma.lemmaId).toBe('a2-word');
    expect(selection?.indexItem.cefr).toBe('A2');
  });

  test('urgency still beats level bias for lower-level overdue cards', () => {
    const state = loadState(localStorage, NOW);
    state.cards.set(cardKey('a1-word', 'flashcards'), stateCard({ due: NOW.getTime() - 3 * HOUR_MS }));
    state.cards.set(cardKey('b1-word', 'flashcards'), stateCard({ due: NOW.getTime() }));
    saveState(state, localStorage, NOW.getTime());

    const testDeck = flashcardDeck(
      [
        { id: 'a1-word', cefr: 'A1' },
        { id: 'b1-word', cefr: 'B1' },
      ],
      'B1',
    );
    const selection = selectNextPracticeItem(testDeck, { now: NOW, modeFilter: 'flashcards' });

    expect(selection?.lemma.lemmaId).toBe('a1-word');
  });

  test('seeded answer placement varies correct-answer positions across a session', () => {
    const positions = new Set(
      Array.from({ length: 20 }, (_, index) =>
        seededAnswerIndex(20260706, `choice-fixture-${index}:choice`, 4),
      ),
    );

    expect(positions.size).toBeGreaterThanOrEqual(3);
    expect(seededAnswerIndex(111, 'choice-fixture-0:choice', 4)).not.toBe(
      seededAnswerIndex(222, 'choice-fixture-0:choice', 4),
    );
  });

  test('selector bounds candidate reads against quadratic ranking scans', () => {
    const candidateCount = 512;
    const testDeck = flashcardDeck(
      Array.from({ length: candidateCount }, (_, index) => ({
        id: `bench-${String(index).padStart(5, '0')}`,
      })),
    );
    const history: SelectionHistoryItem[] = [
      { itemId: 'history-choice-1', lemmaId: 'history-choice-1', mode: 'choice' },
      { itemId: 'history-choice-2', lemmaId: 'history-choice-2', mode: 'choice' },
    ];

    selectNextPracticeItem(testDeck, { now: NOW, modeFilter: 'flashcards', sessionSeed: 123456789 });
    let modeReads = 0;
    const selection = selectNextPracticeItem(testDeck, {
      now: NOW,
      modeFilter: 'flashcards',
      history,
      sessionSeed: 123456789,
      poolFilter(candidate) {
        // Observe full-pool mode scans through the real candidates passed before ranking.
        const { mode } = candidate;
        Object.defineProperty(candidate, 'mode', {
          configurable: true,
          get() {
            modeReads += 1;
            return mode;
          },
        });
        return true;
      },
    });

    expect(selection?.mode).toBe('flashcards');
    // Allow several linear passes over the pool. Rebuilding the mode context
    // for every ranked candidate would read candidateCount squared modes.
    expect(modeReads).toBeLessThanOrEqual(12 * candidateCount);
  });

  test('explicit cloze mode reaches authored cloze before recognition mastery', () => {
    const selection = selectNextPracticeItem(practiceDeck(), {
      now: NOW,
      modeFilter: 'cloze',
    });

    expect(selection?.mode).toBe('cloze');
    expect(['alpha-cloze', 'beta-cloze', 'gamma-cloze']).toContain(selection?.cloze?.clozeId);
  });

  test('cloze soft cap yields to lapsed cloze pressure', () => {
    const state = loadState(localStorage, NOW);
    state.cards.set(cardKey('alpha', 'flashcards'), stateCard({ stability: 6 }));
    state.cards.set(cardKey('alpha', 'cloze'), stateCard({ lapses: 1, due: NOW.getTime() - DAY_MS }));
    const clozeHeavyHistory: SelectionHistoryItem[] = Array.from({ length: 8 }, (_, index) => ({
      itemId: `old-${index}`,
      lemmaId: 'alpha',
      mode: 'cloze',
    }));

    const selection = selectNextPracticeItem(practiceDeck(), {
      now: NOW,
      history: clozeHeavyHistory,
    });

    expect(selection?.mode).toBe('cloze');
    expect(selection?.lapsed).toBe(true);
  });

  test('cloze soft cap exempts overdue non-lapsed cloze', () => {
    const state = loadState(localStorage, NOW);
    state.cards.set(cardKey('alpha', 'flashcards'), stateCard({ stability: 6, due: NOW.getTime() + DAY_MS }));
    state.cards.set(cardKey('alpha', 'cloze'), stateCard({ due: NOW.getTime() - HOUR_MS, lapses: 0 }));
    state.cards.set(cardKey('beta', 'choice'), stateCard({ due: NOW.getTime() }));
    const baseDeck = practiceDeck();
    const testDeck: PracticeDeckData = {
      ...baseDeck,
      lexemes: baseDeck.lexemes.slice(0, 2),
      cloze: [baseDeck.cloze[0]],
      index: [
        { ...baseDeck.index[0], modes: ['cloze'], clozeIds: [baseDeck.cloze[0].clozeId], hasCloze: true },
        { ...baseDeck.index[1], modes: ['choice'], clozeIds: [], hasCloze: false },
      ],
    };
    const clozeHeavyHistory: SelectionHistoryItem[] = [
      ...Array.from({ length: 4 }, (_, index) => ({
        itemId: `old-cloze-${index}`,
        lemmaId: `old-cloze-${index}`,
        mode: 'cloze' as const,
      })),
      ...Array.from({ length: 4 }, (_, index) => ({
        itemId: `old-choice-${index}`,
        lemmaId: `old-choice-${index}`,
        mode: 'choice' as const,
      })),
    ];

    const selection = selectNextPracticeItem(testDeck, {
      now: NOW,
      history: clozeHeavyHistory,
    });

    expect(selection?.mode).toBe('cloze');
    expect(selection?.lapsed).toBe(false);
  });

  test('validates cloze option sets and Ukrainian plural forms', () => {
    expect(validateClozeOptions(cloze('alpha', 'alpha-cloze', 'accusative', 'alphaу'))).toEqual([]);
    const identity = cloze('alpha', 'alpha-identity', 'nominative', 'alpha');
    identity.options = [
      { optionId: 'identity:a', label: 'alpha', lemmaId: 'alpha', kind: 'answer', case: 'nominative', pos: 'noun' },
      { optionId: 'identity:b', label: 'beta', lemmaId: 'beta', kind: 'decoy-lemma', case: 'nominative', pos: 'noun' },
      { optionId: 'identity:c', label: 'gamma', lemmaId: 'gamma', kind: 'decoy-lemma', case: 'nominative', pos: 'noun' },
      { optionId: 'identity:d', label: 'delta', lemmaId: 'delta', kind: 'decoy-lemma', case: 'nominative', pos: 'noun' },
    ];
    expect(validateClozeOptions(identity)).toEqual([]);
    expect(uaPlural(0)).toBe('правильних');
    expect(uaPlural(1)).toBe('правильна');
    expect(uaPlural(2)).toBe('правильні');
    expect(uaPlural(5)).toBe('правильних');
    expect(uaPlural(11)).toBe('правильних');
    expect(uaPlural(21)).toBe('правильна');
  });

  test('lemma-focus upgrades identity cloze to morphology and keeps real case drills', () => {
    // Studying «новий» with a blank for «новий» itself is trivial — upgrade to a
    // declined form from the paradigm, or keep an existing case drill.
    const novyi = lexeme('новий', 'новий');
    novyi.paradigm = {
      cases: {
        nominative: { singular: 'новий' },
        genitive: { singular: 'нового' },
        dative: { singular: 'новому' },
        accusative: { singular: 'новий' },
        instrumental: { singular: 'новим' },
        locative: { singular: 'новому' },
      },
    };
    const identity = cloze('новий', 'novyi-identity', 'nominative', 'новий');
    identity.sentence = '1 січня — ___ рік.';
    const caseDrill = cloze('новий', 'novyi-case', 'genitive', 'нового');
    caseDrill.sentence = 'Колір ___ автомобіля.';

    const full: PracticeDeckData = {
      deckVersion: 'test-v1',
      level: 'A1',
      index: [
        {
          lemmaId: 'новий',
          lemma: 'новий',
          cefr: 'A1',
          modes: ['flashcards', 'cloze', 'matching'],
          hasCloze: true,
          clozeIds: ['novyi-identity', 'novyi-case'],
          newOrder: 0,
        },
        {
          lemmaId: 'дім',
          lemma: 'дім',
          cefr: 'A1',
          modes: ['flashcards'],
          hasCloze: false,
          clozeIds: [],
          newOrder: 1,
        },
      ],
      lexemes: [novyi, lexeme('дім')],
      cloze: [identity, caseDrill],
    };

    expect(isIdentityClozeInsert(identity, novyi)).toBe(true);
    expect(isCaseClozeDrill(caseDrill, novyi)).toBe(true);

    // Apostrophe / casefold identity must use czNorm, not raw NFC equality.
    const appeared = lexeme("з'явитися", "З’явитися");
    const identityApostrophe = cloze("з'явитися", "appear-id", 'nominative', "З’явитися");
    expect(isCaseClozeDrill(identityApostrophe, appeared)).toBe(false);
    expect(isWrongCaseAnswer("з'явитися", appeared, identityApostrophe)).toBe(false);
    expect(isWrongCaseAnswer('зʼявився', appeared, identityApostrophe)).toBe(false);

    const upgraded = upgradeIdentityClozeToMorphology(identity, novyi);
    expect(upgraded).not.toBeNull();
    expect(upgraded!.form).not.toBe('новий');
    expect(czNorm(upgraded!.form)).not.toBe(czNorm('новий'));
    expect(isCaseClozeDrill(upgraded!, novyi)).toBe(true);
    // Synthetic morphology frame — do not keep the textbook «___ рік» with a wrong case.
    expect(upgraded!.sentence).toBe('___');

    const focused = stripIdentityClozeForLemmaFocus(full, 'новий');
    expect(focused.index).toHaveLength(1);
    expect(focused.index[0]?.lemmaId).toBe('новий');
    expect(focused.index[0]?.clozeIds).toEqual(['novyi-identity', 'novyi-case']);
    expect(focused.index[0]?.hasCloze).toBe(true);
    expect(focused.index[0]?.modes).toContain('cloze');
    const morph = focused.cloze.find((c) => c.clozeId === 'novyi-identity');
    expect(morph?.form).not.toBe('новий');
    expect(focused.cloze.find((c) => c.clozeId === 'novyi-case')?.form).toBe('нового');

    // Indeclinable / empty paradigm → cloze mode drops (nothing to inflect).
    const particle = lexeme('і', 'і');
    particle.pos = 'conj';
    particle.paradigm = { cases: {} };
    const onlyIdentity: PracticeDeckData = {
      deckVersion: 'test-v1',
      level: 'A1',
      index: [
        {
          lemmaId: 'і',
          lemma: 'і',
          cefr: 'A1',
          modes: ['flashcards', 'cloze'],
          hasCloze: true,
          clozeIds: ['i-identity'],
          newOrder: 0,
        },
      ],
      lexemes: [particle],
      cloze: [cloze('і', 'i-identity', 'nominative', 'і')],
    };
    const stripped = stripIdentityClozeForLemmaFocus(onlyIdentity, 'і');
    expect(stripped.index[0]?.clozeIds).toEqual([]);
    expect(stripped.index[0]?.hasCloze).toBe(false);
    expect(stripped.index[0]?.modes).toEqual(['flashcards']);
  });

  test('lemma-focus never teaches plural «прикраси» inside the singular «Різдвяна ___» frame (#7613)', () => {
    // Production B1 regression: a paradigm drill's distractor labels
    // (прикраси/прикрас/прикрасі on a називний/однина slot) were ingested as
    // attested nominative singulars, and the Ukrainian paradigm key «називний»
    // never matched the English `nominative` lookup — so the identity cloze was
    // "upgraded" to plural «прикраси» while keeping the singular textbook frame.
    const prykrasa = lexeme('прикраса', 'прикраса', 'прикраса gloss', 'B1');
    prykrasa.paradigm = {
      cases: {
        // Ukrainian case keys, as in practice-lexemes.B1.json.
        називний: { singular: 'прикраса', plural: 'прикраси' },
      },
    };
    const identity = cloze('прикраса', 'prykrasa-identity', 'nominative', 'прикраса');
    identity.sentence = 'Різдвяна ___ на палиці.';
    identity.attribution = { source: 'textbook', label: 'Підручник', locator: 'с. 12' };
    const caseDrill = cloze('прикраса', 'prykrasa-case', 'орудний', 'прикрасою');
    caseDrill.sentence = 'Ялинка сяє ___.';

    const drill: PracticeParadigmItem = {
      paradigmId: 'prykrasa-paradigm-nom-sg',
      lemmaId: 'прикраса',
      lemma: 'прикраса',
      slot: { case: 'називний', number: 'singular', labelUk: 'Називний, однина' },
      form: 'прикраса',
      options: [
        { label: 'прикраса', kind: 'answer' },
        { label: 'прикраси', kind: 'same-paradigm' },
        { label: 'прикрас', kind: 'same-paradigm' },
        { label: 'прикрасі', kind: 'same-paradigm' },
      ],
    };

    const prykrasaDeck: PracticeDeckData = {
      deckVersion: 'test-v1',
      level: 'B1',
      index: [
        {
          lemmaId: 'прикраса',
          lemma: 'прикраса',
          cefr: 'B1',
          modes: ['flashcards', 'cloze', 'paradigm'],
          hasCloze: true,
          clozeIds: ['prykrasa-identity', 'prykrasa-case'],
          newOrder: 0,
        },
      ],
      lexemes: [prykrasa],
      cloze: [identity, caseDrill],
      paradigm: [drill],
    };

    // Distractor labels are not attested nominative singulars: only the drill
    // answer «прикраса» enters the bank; «прикрас»/«прикрасі» never do.
    const bank = collectLemmaMorphologyForms(prykrasa, prykrasaDeck);
    expect(
      bank.filter((row) => row.caseName === 'nominative').map((row) => row.form),
    ).toEqual(['прикраса', 'прикраси']);
    expect(bank.some((row) => row.form === 'прикрас' || row.form === 'прикрасі')).toBe(false);

    // Thin real morphology (only називний attested) yields fewer than four real
    // option forms, so the identity insert is dropped instead of being
    // "upgraded" to «прикраси» under the singular «Різдвяна ___» frame.
    const upgraded = upgradeIdentityClozeToMorphology(identity, prykrasa, prykrasaDeck);
    expect(upgraded).toBeNull();

    const focused = stripIdentityClozeForLemmaFocus(prykrasaDeck, 'прикраса');
    expect(focused.index[0]?.clozeIds).toEqual(['prykrasa-case']);
    expect(focused.index[0]?.hasCloze).toBe(true);
    expect(focused.index[0]?.modes).toContain('cloze');

    const taughtIds = new Set(focused.index.flatMap((row) => row.clozeIds));
    const taught = focused.cloze.filter((item) => taughtIds.has(item.clozeId));
    expect(taught.length).toBeGreaterThan(0);
    for (const item of taught) {
      expect(validateClozeOptions(item)).toEqual([]);
      // «Різдвяна» (singular adjective) + plural «прикраси» is never taught.
      expect(item.sentence.includes('Різдвяна') && czNorm(item.form) === czNorm('прикраси')).toBe(
        false,
      );
    }

    // When richer morphology does allow an upgrade, the original textbook frame
    // and its attribution are never kept under a different form.
    const rich = lexeme('прикраса', 'прикраса', 'прикраса gloss', 'B1');
    rich.paradigm = {
      cases: {
        називний: { singular: 'прикраса', plural: 'прикраси' },
        родовий: { singular: 'прикраси', plural: 'прикрас' },
        давальний: { singular: 'прикрасі' },
        орудний: { singular: 'прикрасою' },
      },
    };
    const richDeck: PracticeDeckData = { ...prykrasaDeck, lexemes: [rich] };
    const upgradedRich = upgradeIdentityClozeToMorphology(identity, rich, richDeck);
    expect(upgradedRich).not.toBeNull();
    expect(czNorm(upgradedRich!.form)).not.toBe(czNorm('прикраса'));
    expect(upgradedRich!.sentence).toBe('___');
    expect(upgradedRich!.clozeEn).toBeUndefined();
    expect(upgradedRich!.attribution).toBeUndefined();
    expect(upgradedRich!.sentence.includes('Різдвяна')).toBe(false);
  });

  test('lemma-focus content key changes when identity cloze is upgraded in place', () => {
    // CF P2: id/mode-only guards miss in-place morphology rewrites (same clozeId).
    const novyi = lexeme('новий', 'новий');
    novyi.paradigm = {
      cases: {
        nominative: { singular: 'новий' },
        genitive: { singular: 'нового' },
        dative: { singular: 'новому' },
        accusative: { singular: 'новий' },
        instrumental: { singular: 'новим' },
        locative: { singular: 'новому' },
      },
    };
    const identity = cloze('новий', 'novyi-identity', 'nominative', 'новий');
    identity.sentence = '1 січня — ___ рік.';
    const deck: PracticeDeckData = {
      deckVersion: 'test-v1',
      level: 'A1',
      index: [
        {
          lemmaId: 'новий',
          lemma: 'новий',
          cefr: 'A1',
          modes: ['flashcards', 'cloze'],
          hasCloze: true,
          clozeIds: ['novyi-identity'],
          newOrder: 0,
        },
      ],
      lexemes: [novyi],
      cloze: [identity],
    };
    const before = lemmaFocusClozeContentKey(deck, 'новий');
    const focused = stripIdentityClozeForLemmaFocus(deck, 'новий');
    const after = lemmaFocusClozeContentKey(focused, 'новий');
    expect(before).not.toBe(after);
    const twice = stripIdentityClozeForLemmaFocus(focused, 'новий');
    expect(lemmaFocusClozeContentKey(twice, 'новий')).toBe(after);
    expect(focused.index[0]?.clozeIds).toEqual(['novyi-identity']);
    const morph = focused.cloze.find((c) => c.clozeId === 'novyi-identity');
    expect(morph?.form).not.toBe('новий');
  });
});

describe('recentSessionHistory (#6132 cross-session anti-repeat)', () => {
  test('seeds from the same-day tail of the persisted review log', () => {
    const reviews = [reviewEntry(0, 'alpha'), reviewEntry(1, 'beta'), reviewEntry(2, 'gamma')];
    const history = recentSessionHistory(reviews, NOW.getTime());

    expect(history).toHaveLength(3);
    expect(history.map((item) => item.lemmaId)).toEqual(['alpha', 'beta', 'gamma']);
    expect(history.every((item) => item.mode === 'flashcards')).toBe(true);
  });

  test('drops reviews from a different local calendar day', () => {
    const yesterday: ReviewLogEntry = {
      ...reviewEntry(0, 'stale'),
      review: NOW.getTime() - DAY_MS,
    };
    const today = reviewEntry(1, 'fresh');

    const history = recentSessionHistory([yesterday, today], NOW.getTime());

    expect(history.map((item) => item.lemmaId)).toEqual(['fresh']);
  });

  test('caps to the most recent `limit` entries, keeping chronological order', () => {
    const reviews = Array.from({ length: 20 }, (_, index) => reviewEntry(index, `word-${index}`));

    const history = recentSessionHistory(reviews, NOW.getTime(), 5);

    expect(history).toHaveLength(5);
    expect(history.map((item) => item.lemmaId)).toEqual([
      'word-15',
      'word-16',
      'word-17',
      'word-18',
      'word-19',
    ]);
  });

  test('an empty review log seeds an empty history (first-ever session)', () => {
    expect(recentSessionHistory([], NOW.getTime())).toEqual([]);
  });
});

describe('daily practice deck (K3 chunk 1)', () => {
  test('daily deck size is 12 for viewport density (#5502)', () => {
    // Owner preference: try 12 first among 10/12/15 so the setup list + Start CTA fit.
    expect(DAILY_PRACTICE_DECK_SIZE).toBe(12);
  });

  test('selects exactly DAILY_PRACTICE_DECK_SIZE unique lemmas when enough data exists', () => {
    const ids = Array.from({ length: 30 }, (_, index) => `w${String(index).padStart(2, '0')}`);
    const index = dailyIndex(ids);
    const cards = makeCards({});
    const items = selectDailyPracticeDeckItems(index, cards, NOW);
    expect(items).toHaveLength(DAILY_PRACTICE_DECK_SIZE);
    const uniqueIds = new Set(items.map((item) => item.lemmaId));
    expect(uniqueIds.size).toBe(DAILY_PRACTICE_DECK_SIZE);
  });

  test('orders due before new and applies deterministic tie-breakers', () => {
    const index = dailyIndex(['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h']);
    const cards = makeCards({
      [cardKey('a', 'flashcards')]: { due: NOW.getTime() - 2 * HOUR_MS, reps: 1, state: State.Review },
      [cardKey('c', 'flashcards')]: { due: NOW.getTime() - HOUR_MS, reps: 1, state: State.Review },
      [cardKey('b', 'flashcards')]: { due: NOW.getTime() + HOUR_MS, reps: 1, state: State.Review },
    });
    const items = selectDailyPracticeDeckItems(index, cards, NOW);
    const ids = items.map((item) => item.lemmaId);
    expect(ids.slice(0, 2)).toEqual(['a', 'c']);
    expect(items[0]?.origin).toBe('due');
    expect(items[1]?.origin).toBe('due');
    // 'b' is reviewed but not due, so it is not eligible.
    expect(ids).not.toContain('b');
    for (const item of items.slice(2)) {
      expect(item.origin).toBe('new');
    }
  });

  test('multiple due modes for one lemma consume one daily slot', () => {
    const index = dailyIndex(['only']);
    const cards = makeCards({
      [cardKey('only', 'flashcards')]: { due: NOW.getTime() - HOUR_MS, reps: 1, state: State.Review },
      [cardKey('only', 'matching')]: { due: NOW.getTime() - 2 * HOUR_MS, reps: 1, state: State.Review },
    });
    const items = selectDailyPracticeDeckItems(index, cards, NOW);
    expect(items).toHaveLength(1);
    expect(items[0]?.lemmaId).toBe('only');
    expect(items[0]?.origin).toBe('due');
  });

  test('reviewed-but-not-due lemmas do not displace due or new candidates', () => {
    const index = dailyIndex(['due-one', 'reviewed-future', 'new-one']);
    const cards = makeCards({
      [cardKey('due-one', 'flashcards')]: { due: NOW.getTime() - HOUR_MS, reps: 1, state: State.Review },
      [cardKey('reviewed-future', 'flashcards')]: { due: NOW.getTime() + DAY_MS, reps: 1, state: State.Review },
    });
    const items = selectDailyPracticeDeckItems(index, cards, NOW);
    const ids = items.map((item) => item.lemmaId);
    expect(ids).toEqual(['due-one', 'new-one']);
  });

  test('uses the actual eligible count as denominator when fewer than daily size lemmas exist', () => {
    const index = dailyIndex(['a', 'b', 'c']);
    const cards = makeCards({});
    const items = selectDailyPracticeDeckItems(index, cards, NOW);
    expect(items).toHaveLength(3);
    expect(new Set(items.map((item) => item.lemmaId)).size).toBe(3);
  });

  test('published levels stay A1 through C1 and C2 is not added', () => {
    expect(PUBLISHED_PRACTICE_LEVELS).toEqual(['A1', 'A2', 'B1', 'B2', 'C1']);
    expect(PUBLISHED_PRACTICE_LEVELS).toBe(PRACTICE_LEVELS);
  });

  test('a valid snapshot is stable after SRS mutations and page reload', () => {
    const index = dailyIndex(['a', 'b', 'c', 'd']);
    const cards = makeCards({});
    const snapshot = buildDailyPracticeDeckSnapshot(index, cards, {
      level: 'A1',
      deckVersion: 'v1',
      date: '2026-06-23',
      now: NOW,
    });
    writeDailyPracticeDeckSnapshot(snapshot, localStorage);

    rateCard('a', 'flashcards', 'good', NOW);

    const restored = readDailyPracticeDeckSnapshot(localStorage, '2026-06-23', 'A1', 'v1');
    expect(restored).toEqual(snapshot);
    expect(localStorage.getItem(DAILY_PRACTICE_DECK_KEY)).toContain('v1');
  });

  test('invalidates snapshot on date, level, or deckVersion mismatch', () => {
    const index = dailyIndex(['a']);
    const cards = makeCards({});
    const snapshot = buildDailyPracticeDeckSnapshot(index, cards, {
      level: 'A1',
      deckVersion: 'v1',
      date: '2026-06-23',
      now: NOW,
    });
    writeDailyPracticeDeckSnapshot(snapshot, localStorage);

    expect(readDailyPracticeDeckSnapshot(localStorage, '2026-06-24', 'A1', 'v1')).toBeNull();
    expect(readDailyPracticeDeckSnapshot(localStorage, '2026-06-23', 'A2', 'v1')).toBeNull();
    expect(readDailyPracticeDeckSnapshot(localStorage, '2026-06-23', 'A1', 'v2')).toBeNull();
  });

  test('corrupt JSON falls back to null without blocking', () => {
    localStorage.setItem(DAILY_PRACTICE_DECK_KEY, '{not json');
    expect(readDailyPracticeDeckSnapshot(localStorage, '2026-06-23', 'A1', 'v1')).toBeNull();
  });

  test('refill drops missing IDs and deterministically replaces them', () => {
    const index = dailyIndex(['keep', 'fill-a', 'fill-b', 'fill-c']);
    const cards = makeCards({});
    const saved = buildDailyPracticeDeckSnapshot(index, cards, {
      level: 'A1',
      deckVersion: 'v1',
      date: '2026-06-23',
      now: NOW,
    });
    const tampered = {
      ...saved,
      items: [
        { lemmaId: 'keep', origin: 'due' as const },
        { lemmaId: 'missing', origin: 'new' as const },
        { lemmaId: 'missing', origin: 'new' as const },
      ],
    };
    const refilled = refillDailyPracticeDeckSnapshot(tampered, index, cards, {
      date: '2026-06-23',
      level: 'A1',
      deckVersion: 'v1',
      now: NOW,
    });
    const ids = refilled.items.map((item) => item.lemmaId);
    expect(ids[0]).toBe('keep');
    expect(ids).not.toContain('missing');
    expect(new Set(ids).size).toBe(ids.length);
    expect(ids.length).toBeLessThanOrEqual(DAILY_PRACTICE_DECK_SIZE);
    expect(ids).toContain('fill-a');
  });

  test('refill reuses valid IDs when deck version changes', () => {
    const index = dailyIndex(['keep', 'fill-a', 'fill-b']);
    const cards = makeCards({});
    const saved = buildDailyPracticeDeckSnapshot(index, cards, {
      level: 'A1',
      deckVersion: 'v1',
      date: '2026-06-23',
      now: NOW,
    });
    const refilled = refillDailyPracticeDeckSnapshot(saved, index, cards, {
      date: '2026-06-23',
      level: 'A1',
      deckVersion: 'v2',
      now: NOW,
    });
    expect(refilled.deckVersion).toBe('v2');
    expect(refilled.items.map((item) => item.lemmaId)[0]).toBe('keep');
  });

  test('again moves a completed lemma back to pending due; success moves it back to done', () => {
    const index = dailyIndex(['a']);
    const cards = makeCards({
      [cardKey('a', 'flashcards')]: { due: NOW.getTime() - HOUR_MS, reps: 1, state: State.Review },
    });
    const snapshot = buildDailyPracticeDeckSnapshot(index, cards, {
      level: 'A1',
      deckVersion: 'v1',
      date: '2026-06-23',
      now: NOW,
    });

    const t1 = NOW.getTime() + 1 * 60_000;
    const t2 = NOW.getTime() + 2 * 60_000;
    const t3 = NOW.getTime() + 3 * 60_000;

    const afterGood = deriveDailyPracticeRows(snapshot, cards, [review('a', 'good', t1)], NOW);
    expect(afterGood.done).toHaveLength(1);
    expect(afterGood.pendingDue).toHaveLength(0);

    const afterAgain = deriveDailyPracticeRows(
      snapshot,
      cards,
      [review('a', 'good', t1), review('a', 'again', t2)],
      NOW,
    );
    expect(afterAgain.done).toHaveLength(0);
    expect(afterAgain.pendingDue).toHaveLength(1);

    const afterSuccess = deriveDailyPracticeRows(
      snapshot,
      cards,
      [review('a', 'good', t1), review('a', 'again', t2), review('a', 'hard', t3)],
      NOW,
    );
    expect(afterSuccess.done).toHaveLength(1);
    expect(afterSuccess.pendingDue).toHaveLength(0);
    expect(countDailyPracticeDone(snapshot, [review('a', 'hard', t3)], NOW)).toBe(1);
  });

  test('deriveDailyPracticeRows groups done rows after pending due and pending new', () => {
    const index = dailyIndex(['due-one', 'new-one', 'done-one']);
    const cards = makeCards({
      [cardKey('due-one', 'flashcards')]: { due: NOW.getTime() - HOUR_MS, reps: 1, state: State.Review },
    });
    const snapshot = buildDailyPracticeDeckSnapshot(index, cards, {
      level: 'A1',
      deckVersion: 'v1',
      date: '2026-06-23',
      now: NOW,
    });
    const reviewedAt = NOW.getTime() + 60_000;
    const rows = deriveDailyPracticeRows(snapshot, cards, [review('done-one', 'good', reviewedAt)], NOW);
    expect(rows.pendingDue.map((row) => row.item.lemmaId)).toEqual(['due-one']);
    expect(rows.pendingNew.map((row) => row.item.lemmaId)).toEqual(['new-one']);
    expect(rows.done.map((row) => row.item.lemmaId)).toEqual(['done-one']);
  });
});

afterEach(() => setPracticeMeaningModesForTesting(false));
