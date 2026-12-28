import React, { useState } from 'react';
import { isA1ActivityPage, useBakedActivityIsUkrainian } from '../lib/i18n/useChromeLocale';
import styles from './Activities.module.css';
import { toGraphemes } from './graphemes';
import { FeedbackSound, Spoken, withRecordings } from './Spoken';
import SayWord, { type ItemSound } from './SayWord';

/** Characters treated as a syllable break inside an `answer` string. */
const SPLIT_MARKER = /^[-\s·]$/;

interface DivideWordsItem {
  /**
   * @schemaDescription Recording to listen to before answering; it plays again after the answer.
   * @ukrainianText false
   */
  sound?: ItemSound;
  /**
   * @schemaDescription Ukrainian word shown to the learner.
   * @ukrainianText true
   */
  word: string;
  /**
   * @schemaDescription Correct answer used for validation and feedback.
   * @ukrainianText true
   */
  answer: string; // correct division, e.g. "мо-ло-ко"
  /**
   * @schemaDescription Hint value consumed by this component.
   * @ukrainianText true
   */
  hint?: string;
  /**
   * @schemaDescription Feedback explanation shown after the learner answers.
   * @ukrainianText true
   */
  explanation?: string;
}

interface DivideWordsProps {
  /**
   * @schemaDescription UI language flag for Ukrainian labels and feedback.
   * @ukrainianText false
   */
  isUkrainian?: boolean;
  /**
   * @schemaDescription Instruction shown to the learner above the activity.
   * @ukrainianText true
   */
  instruction?: string;
  /**
   * @schemaDescription Array of activity items rendered by the component.
   * @ukrainianText true
   */
  items: DivideWordsItem[];
}

/**
 * Поділи слова на склади — Divide Words into Syllables
 * Learner taps between letters to insert hyphens, then checks.
 * Ukrainian textbook exercise pattern (МійКлас Grade 5).
 */
function DivideWords({ instruction, items, isUkrainian: bakedIsUkrainian }: DivideWordsProps) {
  const isUkrainian = useBakedActivityIsUkrainian(bakedIsUkrainian, true);
  const headerLabel = isUkrainian ? 'Поділи на склади' : 'Divide into Syllables';
  const [currentIndex, setCurrentIndex] = useState(0);
  const [splits, setSplits] = useState<Set<number>>(new Set());
  const [showResult, setShowResult] = useState(false);
  const [score, setScore] = useState(0);
  const [completed, setCompleted] = useState(false);

  if (!items || items.length === 0) return null;

  const current = items[currentIndex];
  const letters = toGraphemes(current.word);

  // Parse correct split positions from an answer like "мо-ло-ко", "ру ка́",
  // or "ру·ка́" — hyphen, space, and middle dot all mark a syllable break.
  const getCorrectSplits = (): Set<number> => {
    const result = new Set<number>();
    let pos = 0;
    for (const g of toGraphemes(current.answer)) {
      if (SPLIT_MARKER.test(g)) {
        result.add(pos);
      } else {
        pos++;
      }
    }
    return result;
  };

  const correctSplits = getCorrectSplits();

  const toggleSplit = (afterIndex: number) => {
    if (showResult) return;
    const next = new Set(splits);
    if (next.has(afterIndex)) {
      next.delete(afterIndex);
    } else {
      next.add(afterIndex);
    }
    setSplits(next);
  };

  const checkAnswer = () => {
    setShowResult(true);
    // Check if splits match exactly
    const isCorrect =
      splits.size === correctSplits.size &&
      [...splits].every(s => correctSplits.has(s));
    if (isCorrect) setScore(s => s + 1);
  };

  const handleNext = () => {
    if (currentIndex + 1 < items.length) {
      setCurrentIndex(i => i + 1);
      setSplits(new Set());
      setShowResult(false);
    } else {
      setCompleted(true);
    }
  };

  const isCorrect =
    splits.size === correctSplits.size &&
    [...splits].every(s => correctSplits.has(s));

  if (completed) {
    return (
      <div className={styles.activityContainer}>
        <div className={styles.activityHeader}>
          <span className={styles.activityIcon}>✂️</span>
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
              setCurrentIndex(0);
              setSplits(new Set());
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

  return (
    <div className={styles.activityContainer} data-activity="divide-words">
      <div className={styles.activityHeader}>
        <span className={styles.activityIcon}>✂️</span>
        <span className={styles.activityTitle}>{headerLabel}</span>
      </div>

      {instruction && (
        <div className={styles.instruction}>
          <p><Spoken text={instruction} choices={items.map(({ word }) => word)} /></p>
        </div>
      )}

      <p style={{ margin: '0.5rem 0 1rem', fontSize: '0.875rem', color: 'var(--co-gray-600, #5F6368)' }}>
        {currentIndex + 1} / {items.length} — {isUkrainian
          ? 'Натисни між літерами, щоб розділити на склади'
          : 'Click between letters to divide the word into syllables'}
      </p>

      <div
        data-activity="divide-words-letters"
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          gap: '0',
          flexWrap: 'wrap',
          margin: '1.5rem 0',
        }}>
        {letters.map((letter, idx) => (
          <React.Fragment key={idx}>
            <span
              data-activity="divide-words-letter"
              style={{
                fontSize: '2rem',
                fontWeight: 700,
                padding: '0.25rem 0.15rem',
                userSelect: 'none',
              }}>
              {letter}
            </span>
            {idx < letters.length - 1 && (
              <button
                data-activity="divide-words-split"
                data-split-index={idx + 1}
                onClick={() => toggleSplit(idx + 1)}
                style={{
                  width: '24px',
                  height: '40px',
                  border: 'none',
                  background: 'transparent',
                  cursor: showResult ? 'default' : 'pointer',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  padding: 0,
                  fontSize: '1.5rem',
                  color: splits.has(idx + 1)
                    ? showResult
                      ? correctSplits.has(idx + 1)
                        ? 'var(--co-success, #34A853)'
                        : 'var(--co-error, #EA4335)'
                      : 'var(--co-blue-deep, #0057B7)'
                    : showResult && correctSplits.has(idx + 1)
                      ? 'var(--co-error, #EA4335)'
                      : 'var(--co-gray-300, #DADCE0)',
                  fontWeight: 700,
                  transition: 'all 0.15s',
                }}
                aria-label={isUkrainian && isA1ActivityPage() ? `Поділити після «${letter}»` : `Split after ${letter}`}
              >
                {splits.has(idx + 1) ? '-' : '·'}
              </button>
            )}
          </React.Fragment>
        ))}
      </div>

      {current.sound && <div style={{ textAlign: 'center', marginBottom: '1rem' }}><SayWord url={current.sound.url} label="the word" /></div>}

      {showResult && (
        <div style={{
          padding: '0.75rem 1rem',
          background: isCorrect ? 'var(--co-success-bg)' : 'var(--co-error-bg)',
          borderRadius: '8px',
          marginBottom: '1rem',
          textAlign: 'center',
        }}>
          <p style={{ margin: 0, fontWeight: 600 }}>
            {isCorrect
              ? (isUkrainian ? '✅ Правильно!' : '✅ Correct!')
              : `❌ ${isUkrainian ? 'Правильно:' : 'Correct answer:'} ${current.answer}`}
          </p>
          {current.hint && (
            <p style={{ margin: '0.25rem 0 0', fontSize: '0.9rem' }}><Spoken text={current.hint} /></p>
          )}
          {current.explanation && (
            <p style={{ margin: '0.25rem 0 0', fontSize: '0.9rem' }}><Spoken text={current.explanation} /></p>
          )}
          <FeedbackSound sounds={current.sound} above={[current.explanation]} />
        </div>
      )}

      {!showResult ? (
        <button
          className={styles.submitButton}
          onClick={checkAnswer}
        >
          {isUkrainian ? 'Перевірити' : 'Check'}
        </button>
      ) : (
        <button className={styles.submitButton} onClick={handleNext}>
          {currentIndex + 1 < items.length
            ? (isUkrainian ? 'Далі →' : 'Next →')
            : (isUkrainian ? 'Результат' : 'Result')}
        </button>
      )}
    </div>
  );
}

export default withRecordings(DivideWords);
