import React, { useMemo, useState } from 'react';
import { useBakedActivityIsUkrainian } from '../lib/i18n/useChromeLocale';
import styles from './Activities.module.css';
import { deriveSeed, seededRandom, useShuffledLists } from './utils';

interface OddOneOutProps {
  /**
   * @schemaDescription Instruction shown to the learner above the activity.
   * @ukrainianText true
   */
  instruction?: string;
  items: {
    /**
     * @schemaDescription Words shown to the learner.
     * @ukrainianText true
     */
    words: string[];
    /**
     * @schemaDescription Correct value consumed by this component.
     * @ukrainianText false
     */
    correct: number;
    /**
     * @schemaDescription Optional context label for this item.
     * @ukrainianText true
     */
    prompt?: string;
    /**
     * @schemaDescription Feedback explanation shown after the learner answers.
     * @ukrainianText true
     */
    explanation: string;
    /**
     * Per-word feedback aligned by index to `words` (before shuffling).
     * Absent on every existing module, which keeps the single `explanation`.
     * @schemaDescription Feedback for each word, aligned by original index.
     * @ukrainianText true
     */
    optionWhy?: string[];
    kind?: 'letter' | 'form' | 'vocabulary' | 'comprehension';
  }[];
}

/**
 * Writers tend to put the odd word last, so source order leaks the answer.
 * Shuffle the words and remap `correct` to the odd word's new position.
 *
 * The default rng is seeded from the words, so server and client render the
 * same order (no hydration mismatch). Tests pass a stub rng.
 */
export function shuffleOddOneOut(
  words: string[],
  correct: number,
  rng: () => number = seededRandom(deriveSeed(words)),
  optionWhy?: string[],
): { words: string[]; correct: number; optionWhy?: string[] } {
  const order = words.map((_, i) => i);
  for (let i = order.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [order[i], order[j]] = [order[j], order[i]];
  }
  return arrangeOddOneOut(order, words, correct, optionWhy);
}

/** Lay out `words` (and aligned `optionWhy`) in `order`, remapping `correct`. */
function arrangeOddOneOut(
  order: number[],
  words: string[],
  correct: number,
  optionWhy?: string[],
): { words: string[]; correct: number; optionWhy?: string[] } {
  return {
    words: order.map((i) => words[i]),
    correct: order.indexOf(correct),
    optionWhy: optionWhy ? order.map((i) => optionWhy[i]) : undefined,
  };
}

/**
 * Четверте «зайве» — Odd One Out
 * Show 4 words, learner picks the one that doesn't belong.
 * Ukrainian textbook exercise pattern (МійКлас Grade 5).
 */
export default function OddOneOut({ instruction, items: sourceItems }: OddOneOutProps) {
  const isUkrainian = useBakedActivityIsUkrainian(undefined, true);
  const headerLabel = isUkrainian ? 'Четверте «зайве»' : 'Odd One Out';
  // Fresh random word order after hydration and on every replay. Words travel
  // with their authored index, so `correct` and `optionWhy` are remapped from it.
  const { lists: wordOrders, reshuffle } = useShuffledLists(
    (sourceItems || []).map((item) => item.words.map((word, index) => ({ word, index }))),
    (entry) => entry.word,
  );
  const items = useMemo(
    () => (sourceItems || []).map((item, n) => ({
      ...item,
      ...arrangeOddOneOut(wordOrders[n].map((entry) => entry.index), item.words, item.correct, item.optionWhy),
    })),
    [sourceItems, wordOrders],
  );
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selected, setSelected] = useState<number | null>(null);
  const [showResult, setShowResult] = useState(false);
  const [score, setScore] = useState(0);
  const [completed, setCompleted] = useState(false);

  if (!items || items.length === 0) return null;

  const current = items[currentIndex];
  const isCorrect = selected === current.correct;

  const handleSelect = (idx: number) => {
    if (showResult) return;
    setSelected(idx);
    setShowResult(true);
    if (idx === current.correct) {
      setScore(s => s + 1);
    }
  };

  const handleNext = () => {
    if (currentIndex + 1 < items.length) {
      setCurrentIndex(i => i + 1);
      setSelected(null);
      setShowResult(false);
    } else {
      setCompleted(true);
    }
  };

  if (completed) {
    return (
      <div className={styles.activityContainer}>
        <div className={styles.activityHeader}>
          <span className={styles.activityIcon}>🎯</span>
          <span className={styles.activityTitle}>{headerLabel}</span>
        </div>
        <div style={{ textAlign: 'center', padding: '2rem' }}>
          <p style={{ fontSize: '1.5rem', fontWeight: 700 }}>
            {score}/{items.length}
          </p>
          <p>{score === items.length
            ? (isUkrainian ? 'Чудово! 🎉' : 'Great job! 🎉')
            : (isUkrainian ? 'Спробуй ще раз!' : 'Try again!')}</p>
          <button
            className={styles.submitButton}
            onClick={() => {
              reshuffle();
              setCurrentIndex(0);
              setSelected(null);
              setShowResult(false);
              setScore(0);
              setCompleted(false);
            }}
          >
            {isUkrainian ? 'Ще раз' : 'Try Again'}
          </button>
        </div>
      </div>
    );
  }

  const hasOptionWhy = Boolean(current.optionWhy);

  return (
    <div className={styles.activityContainer} data-activity="odd-one-out">
      <div className={styles.activityHeader}>
        <span className={styles.activityIcon}>🎯</span>
        <span className={styles.activityTitle}>{headerLabel}</span>
      </div>

      {instruction && (
        <div className={styles.instruction}>
          <p>{instruction}</p>
        </div>
      )}

      <p style={{ margin: '0.5rem 0 1rem', fontSize: '0.875rem', color: 'var(--co-gray-600, #5F6368)' }}>
        {currentIndex + 1} / {items.length}
      </p>

      {current.prompt && (
        <p style={{ margin: '0 0 1rem', fontWeight: 600 }}>
          {current.prompt}
        </p>
      )}

      <div
        data-activity="odd-one-out-options"
        style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', marginBottom: '1rem' }}
      >
        {current.words.map((word, idx) => {
          let bg = '';
          let border = '2px solid var(--co-gray-200, #E8EAED)';
          if (showResult) {
            if (idx === current.correct) {
              bg = 'var(--co-success-bg, rgba(52, 168, 83, 0.1))';
              border = '2px solid var(--co-success, #34A853)';
            } else if (idx === selected && !isCorrect) {
              bg = 'var(--co-error-bg, rgba(234, 67, 53, 0.1))';
              border = '2px solid var(--co-error, #EA4335)';
            }
          } else if (idx === selected) {
            border = '2px solid var(--co-blue-deep, #0057B7)';
          }

          return (
            <button
              key={idx}
              lang={current.kind === 'letter' ? 'uk' : undefined}
              onClick={() => handleSelect(idx)}
              style={{
                padding: '1rem',
                fontSize: '1.2rem',
                fontWeight: 600,
                background: bg || 'var(--co-gray-50, #FAFBFC)',
                border,
                borderRadius: '10px',
                cursor: showResult ? 'default' : 'pointer',
                transition: 'all 0.2s',
              }}
            >
              {word}
            </button>
          );
        })}
      </div>

      {showResult && (
        <div
          data-activity="odd-one-out-feedback"
          data-correct={isCorrect ? 'true' : 'false'}
          {...(hasOptionWhy ? { role: 'status' as const, 'aria-live': 'polite' as const } : {})}
          style={{
            padding: '0.75rem 1rem',
            background: isCorrect ? 'var(--co-success-bg)' : 'var(--co-error-bg)',
            borderRadius: '8px',
            marginBottom: '1rem',
          }}
        >
          <p style={{ margin: 0, fontWeight: 600 }}>
            {isCorrect
              ? (isUkrainian ? '✅ Правильно!' : '✅ Correct!')
              : (isUkrainian ? '❌ Неправильно' : '❌ Incorrect')}
          </p>
          {current.optionWhy ? (
            <>
              {selected !== null && current.optionWhy[selected] && (
                <p style={{ margin: '0.25rem 0 0', fontSize: '0.9rem' }} data-activity="odd-one-out-option-why">
                  {current.optionWhy[selected]}
                </p>
              )}
              {!isCorrect && current.optionWhy[current.correct] && (
                <p style={{ margin: '0.25rem 0 0', fontSize: '0.9rem' }} data-activity="odd-one-out-correct-why">
                  {current.optionWhy[current.correct]}
                </p>
              )}
            </>
          ) : (
            <p style={{ margin: '0.25rem 0 0', fontSize: '0.9rem' }}>
              {current.explanation}
            </p>
          )}
        </div>
      )}

      {showResult && (
        <button className={styles.submitButton} onClick={handleNext}>
          {currentIndex + 1 < items.length
            ? (isUkrainian ? 'Далі →' : 'Next →')
            : (isUkrainian ? 'Результат' : 'Result')}
        </button>
      )}
    </div>
  );
}
