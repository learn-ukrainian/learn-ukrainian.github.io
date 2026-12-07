import React, { useEffect, useMemo, useRef, useState } from 'react';
import styles from './Activities.module.css';
import { parseMarkdown, useShuffledChoices } from './utils';
import ActivityHelp from './ActivityHelp';

export interface MatchPair {
  /**
   * @schemaDescription Left value consumed by this component.
   * @ukrainianText true
   */
  left: string;
  /**
   * @schemaDescription Right value consumed by this component.
   * @ukrainianText true
   */
  right: string;
  lemmaId?: string;
  /**
   * Feedback shown on a wrong attempt to match this pair's left item.
   * Absent on every existing module, which keeps today's rendering (no
   * feedback text on a wrong attempt).
   * @schemaDescription Feedback explaining why this pair's left item matches its right item.
   * @ukrainianText true
   */
  why?: string;
}

export interface MatchUpProps {
  /**
   * @schemaDescription Pairs value consumed by this component.
   * @ukrainianText true
   */
  pairs: MatchPair[];
  /**
   * @schemaDescription Instruction shown to the learner above the activity.
   * @ukrainianText true
   */
  instruction?: React.ReactNode;
  /**
   * @schemaDescription UI language flag for Ukrainian labels and feedback.
   * @ukrainianText false
   */
  isUkrainian?: boolean;
  /**
   * @schemaDescription Optional practice-only pair-coding mode.
   * @ukrainianText false
   */
  matchedPairCoding?: 'semantic-four';
  /** Called once after every pair is connected correctly. */
  onComplete?: (correct: boolean) => void;
  onMatch?: (pairIndex: number, rating: 'again' | 'hard' | 'good') => void;
  /** Lets a host lock the board after it has recorded the result. */
  disabled?: boolean;
}

interface MatchUpHostProps extends MatchUpProps {
  /** Use only the selected locale and the host's localized help button. */
  localizedChrome?: { help: React.ReactNode };
}

const MATCH_PAIR_HUES = [
  199, 32, 262, 174, 239, 92, 286, 151, 215, 49, 271, 188, 230, 108, 300, 164, 206, 67, 253, 181,
  222, 132, 288, 192, 243, 78, 278, 142, 218, 58,
] as const;
const MATCH_PAIR_COLOR_COUNT = MATCH_PAIR_HUES.length;

const SEMANTIC_FOUR_TOKENS = [
  { name: 'teal' },
  { name: 'orange' },
  { name: 'purple' },
  { name: 'yellow' },
] as const;

const PAIR_CODING_CLASS = 'match-pair-coded';

const MISSHAKE_TIMEOUT_MS = 240;

/** Convert a 1-based match order to a circled digit string. Supports 1–50. */
function circledNumber(n: number): string {
  if (n >= 1 && n <= 20) return String.fromCodePoint(0x245f + n);
  if (n >= 21 && n <= 35) return String.fromCodePoint(0x3250 + n);
  if (n >= 36 && n <= 50) return String.fromCodePoint(0x32a0 + n);
  return String(n);
}

type MatchPairStyle = React.CSSProperties & {
  '--match-pair-hue': string;
};

const getMatchedPairStyle = (index: number, isMatched: boolean): MatchPairStyle | undefined => {
  if (!isMatched) return undefined;
  return { '--match-pair-hue': String(MATCH_PAIR_HUES[index % MATCH_PAIR_COLOR_COUNT]) };
};

const getSemanticTokenStyle = (pairIndex: number): React.CSSProperties | undefined => {
  const token = SEMANTIC_FOUR_TOKENS[pairIndex % SEMANTIC_FOUR_TOKENS.length];
  if (!token) return undefined;
  return {
    '--match-pair-token': token.name,
  } as React.CSSProperties;
};

export default function MatchUp({
  pairs,
  instruction,
  isUkrainian,
  localizedChrome,
  matchedPairCoding,
  onComplete,
  onMatch,
  disabled = false,
}: MatchUpHostProps) {
  const [selectedLeft, setSelectedLeft] = useState<number | null>(null);
  const [matched, setMatched] = useState<Map<number, number>>(new Map());
  const matchedRef = useRef<Map<number, number>>(new Map());
  const matchedRight = new Map(Array.from(matched, ([left, right]) => [right, left]));
  const [matchedOrder, setMatchedOrder] = useState<Map<number, number>>(new Map());
  const matchedOrderRef = useRef<Map<number, number>>(new Map());
  const [wrongPair, setWrongPair] = useState<{ left: number; right: number } | null>(null);
  // Unlike wrongPair (cleared after the shake animation), this persists
  // until the next attempt, so the pair's `why` stays readable.
  const [wrongPairWhy, setWrongPairWhy] = useState<string | undefined>(undefined);
  const [misses, setMisses] = useState<Record<number, number>>({});
  const completedRef = useRef(false);
  const hadIncorrectAttemptRef = useRef(false);

  // Reset state when pairs change (attempt counting resets between boards)
  useEffect(() => {
    setSelectedLeft(null);
    setMatched(new Map());
    matchedRef.current = new Map();
    setMatchedOrder(new Map());
    matchedOrderRef.current = new Map();
    setWrongPair(null);
    setWrongPairWhy(undefined);
    setMisses({});
    completedRef.current = false;
    hadIncorrectAttemptRef.current = false;
  }, [pairs]);

  // Right side: fresh random order after hydration (and whenever the board
  // resets for new pairs). Entries carry their authored pair index to identify
  // each individual right tile, including tiles with identical labels.
  const rightEntries = useMemo(
    () => pairs.map((pair, originalIndex) => ({ right: pair.right, originalIndex })),
    [pairs],
  );
  const { choices: shuffledRightEntries } = useShuffledChoices(rightEntries, (e) => e.right);
  const shuffledRight = useMemo(
    () => shuffledRightEntries.map((e) => e.originalIndex),
    [shuffledRightEntries],
  );

  const handleLeftClick = (index: number) => {
    if (disabled || matchedRef.current.has(index) || wrongPair) return;
    setSelectedLeft(index);
    setWrongPair(null);
    setWrongPairWhy(undefined);
  };

  const handleRightClick = (originalIndex: number) => {
    if (
      disabled ||
      selectedLeft === null ||
      matchedRef.current.has(selectedLeft) ||
      Array.from(matchedRef.current.values()).includes(originalIndex) ||
      wrongPair
    )
      return;

    if (pairs[selectedLeft].right === pairs[originalIndex].right) {
      // Correct match
      matchedRef.current.set(selectedLeft, originalIndex);
      const nextOrder = matchedRef.current.size;
      matchedOrderRef.current = new Map(matchedOrderRef.current).set(selectedLeft, nextOrder);

      const currentMisses = misses[selectedLeft] || 0;
      const rating = currentMisses === 0 ? 'good' : currentMisses === 1 ? 'hard' : 'again';
      onMatch?.(selectedLeft, rating);

      setMatched(new Map(matchedRef.current));
      setMatchedOrder(new Map(matchedOrderRef.current));
      setSelectedLeft(null);
      setWrongPairWhy(undefined);
    } else {
      // Wrong match
      hadIncorrectAttemptRef.current = true;
      setMisses((prev) => ({
        ...prev,
        [selectedLeft]: (prev[selectedLeft] || 0) + 1,
      }));
      setWrongPair({ left: selectedLeft, right: originalIndex });
      setWrongPairWhy(pairs[selectedLeft]?.why);
      setTimeout(() => {
        setWrongPair(null);
        setSelectedLeft(null);
      }, MISSHAKE_TIMEOUT_MS);
    }
  };

  const allMatched = matched.size === pairs.length;

  useEffect(() => {
    if (allMatched && !completedRef.current) {
      completedRef.current = true;
      onComplete?.(!hadIncorrectAttemptRef.current);
    }
    if (!allMatched) completedRef.current = false;
  }, [allMatched, onComplete]);

  const pairTag = (originalIndex: number): string | null => {
    if (matchedPairCoding !== 'semantic-four') return null;
    const order = matchedOrder.get(originalIndex);
    if (order === undefined) return null;
    return circledNumber(order);
  };

  const pairAccessibleName = (
    originalIndex: number,
    side: 'left' | 'right',
  ): string | undefined => {
    const leftIndex = side === 'left' ? originalIndex : matchedRight.get(originalIndex);
    if (matchedPairCoding !== 'semantic-four' || leftIndex === undefined || !matched.has(leftIndex))
      return undefined;
    const pair = pairs[leftIndex];
    if (!pair) return undefined;
    const order = matchedOrder.get(leftIndex);
    const tag = order ? circledNumber(order) : '';
    const partner = side === 'left' ? pair.right : pair.left;
    if (isUkrainian) {
      return `${pair.left} — ${pair.right}, пара ${tag}, з’єднано з ${partner}`;
    }
    return `${pair.left} — ${pair.right}, pair ${tag}, matched with ${partner}`;
  };

  const instructionId = `match-up-instruction-${Math.random().toString(36).slice(2)}`;
  const progressRegionId = `match-up-progress-${Math.random().toString(36).slice(2)}`;

  const headerLabel = isUkrainian ? (
    <span lang="uk">Знайдіть пару</span>
  ) : localizedChrome ? (
    <span lang="en">Match Up</span>
  ) : (
    <>
      <span lang="uk">Знайдіть пару</span>
      {' / '}
      <span style={{ fontSize: '0.8rem', opacity: 0.8 }} lang="en">
        Match Up
      </span>
    </>
  );
  const successLabel = isUkrainian ? (
    <span lang="uk">✓ Все з’єднано правильно!</span>
  ) : localizedChrome ? (
    <span lang="en">✓ All matched correctly!</span>
  ) : (
    <>
      <span lang="uk">✓ Все з’єднано правильно!</span>
      {' / '}
      <span style={{ fontSize: '0.9rem', opacity: 0.8 }} lang="en">
        All matched correctly!
      </span>
    </>
  );

  return (
    <div className={styles.activityContainer} data-activity="match-up">
      <div className={styles.activityHeader}>
        <span className={styles.activityIcon}>🔗</span>
        <span>{headerLabel}</span>
        {localizedChrome ? localizedChrome.help : <ActivityHelp activityType="match-up" isUkrainian={isUkrainian} />}
      </div>
      {instruction && (
        <p
          id={instructionId}
          className={styles.instruction}
          aria-live={matchedPairCoding === 'semantic-four' ? 'polite' : undefined}
        >
          <strong>{instruction}</strong>
        </p>
      )}
      {matchedPairCoding === 'semantic-four' && (
        <div
          id={progressRegionId}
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
      )}
      <div className="matchUpContainer" data-pair-coding={matchedPairCoding}>
        <div className="matchColumn" data-activity="match-left-column">
          {pairs.map((pair, index) => (
            <button
              key={`left-${index}`}
              className={`matchItem ${matched.has(index) ? 'matched' : ''} ${
                selectedLeft === index ? 'selected' : ''
              } ${wrongPair?.left === index ? 'wrong' : ''} ${
                matchedPairCoding === 'semantic-four' && matched.has(index) ? PAIR_CODING_CLASS : ''
              }`}
              data-activity="match-left-tile"
              data-matched={matched.has(index) ? 'true' : 'false'}
              data-pair-color={matched.has(index) ? index % MATCH_PAIR_COLOR_COUNT : undefined}
              data-pair-coding={matchedPairCoding}
              data-pair-token={
                matchedPairCoding === 'semantic-four'
                  ? index % SEMANTIC_FOUR_TOKENS.length
                  : undefined
              }
              data-selected={selectedLeft === index ? 'true' : 'false'}
              data-original-index={index}
              aria-pressed={selectedLeft === index}
              aria-label={pairAccessibleName(index, 'left')}
              style={
                matchedPairCoding === 'semantic-four'
                  ? getSemanticTokenStyle(index)
                  : getMatchedPairStyle(index, matched.has(index))
              }
              onClick={() => handleLeftClick(index)}
              disabled={disabled || matched.has(index)}
            >
              {parseMarkdown(pair.left)}
              {matchedPairCoding === 'semantic-four' && pairTag(index) ? (
                <span className="matchPairTag" aria-hidden="true">
                  {pairTag(index)}
                </span>
              ) : null}
            </button>
          ))}
        </div>
        <div className="matchColumn" data-activity="match-right-column">
          {shuffledRight.map((originalIndex, displayIndex) => {
            const isMatched = matchedRight.has(originalIndex);
            const leftIndex = matchedRight.get(originalIndex) ?? originalIndex;
            return (
              <button
                key={`right-${displayIndex}`}
                className={`matchItem ${isMatched ? 'matched' : ''} ${
                  wrongPair?.right === originalIndex ? 'wrong' : ''
                } ${matchedPairCoding === 'semantic-four' && isMatched ? PAIR_CODING_CLASS : ''}`}
                data-activity="match-right-tile"
                data-matched={isMatched ? 'true' : 'false'}
                data-original-index={originalIndex}
                data-pair-color={isMatched ? leftIndex % MATCH_PAIR_COLOR_COUNT : undefined}
                data-pair-coding={matchedPairCoding}
                data-pair-token={
                  matchedPairCoding === 'semantic-four'
                    ? leftIndex % SEMANTIC_FOUR_TOKENS.length
                    : undefined
                }
                style={
                  matchedPairCoding === 'semantic-four'
                    ? getSemanticTokenStyle(leftIndex)
                    : getMatchedPairStyle(leftIndex, isMatched)
                }
                aria-label={pairAccessibleName(originalIndex, 'right')}
                onClick={() => handleRightClick(originalIndex)}
                disabled={disabled || isMatched}
              >
                {parseMarkdown(pairs[originalIndex].right)}
                {matchedPairCoding === 'semantic-four' && isMatched && pairTag(leftIndex) ? (
                  <span className="matchPairTag" aria-hidden="true">
                    {pairTag(leftIndex)}
                  </span>
                ) : null}
              </button>
            );
          })}
        </div>
      </div>
      {!allMatched && wrongPairWhy && (
        <div
          className={`${styles.feedback} ${styles.feedbackIncorrect}`}
          data-activity="match-wrong-why"
          role="status"
          aria-live="polite"
        >
          {wrongPairWhy}
        </div>
      )}
      {allMatched && (
        <div
          className={`${styles.feedback} ${styles.feedbackCorrect}`}
          data-activity="match-feedback"
          data-correct="true"
          {...(pairs.some((p) => p.why)
            ? { role: 'status' as const, 'aria-live': 'polite' as const }
            : {})}
        >
          {successLabel}
        </div>
      )}
    </div>
  );
}
