import React, { useState } from 'react';
import { useBakedActivityIsUkrainian } from '../lib/i18n/useChromeLocale';
import styles from './Activities.module.css';
import { FeedbackSound, Spoken, withRecordings } from './Spoken';
import SayWord, { type ItemSound } from './SayWord';

interface CountSyllablesItem {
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
   * @schemaDescription Correct value consumed by this component.
   * @ukrainianText false
   */
  correct: number;
  /**
   * @schemaDescription English translation or gloss.
   * @ukrainianText true
   */
  translation?: string;
  /**
   * @schemaDescription Feedback explanation shown after the learner answers.
   * @ukrainianText true
   */
  explanation?: string;
}

interface CountSyllablesProps {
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
  items: CountSyllablesItem[];
  /**
   * @schemaDescription Max Count value consumed by this component.
   * @ukrainianText false
   */
  maxCount?: number;
}

/**
 * Один, два, три, чотири, п'ять — Count Syllables
 * Given a word, learner picks the syllable count.
 * Ukrainian textbook exercise pattern (МійКлас Grade 5).
 */
function CountSyllables({ instruction, items, maxCount = 6, isUkrainian: bakedIsUkrainian }: CountSyllablesProps) {
  const isUkrainian = useBakedActivityIsUkrainian(bakedIsUkrainian, true);
  const headerLabel = isUkrainian ? 'Порахуй склади' : 'Count the Syllables';
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selected, setSelected] = useState<number | null>(null);
  const [showResult, setShowResult] = useState(false);
  const [score, setScore] = useState(0);
  const [completed, setCompleted] = useState(false);

  if (!items || items.length === 0) return null;

  const current = items[currentIndex];
  const isCorrect = selected === current.correct;
  const syllableLabel = isUkrainian
    ? (current.correct === 1 ? 'склад' : current.correct < 5 ? 'склади' : 'складів')
    : (current.correct === 1 ? 'syllable' : 'syllables');

  const handleSelect = (n: number) => {
    if (showResult) return;
    setSelected(n);
    setShowResult(true);
    if (n === current.correct) setScore(s => s + 1);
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
          <span className={styles.activityIcon}>🔢</span>
          <span className={styles.activityTitle}>{headerLabel}</span>
        </div>
        <div style={{ textAlign: 'center', padding: '2rem' }}>
          <p style={{ fontSize: '1.5rem', fontWeight: 700 }}>
            {score}/{items.length}
          </p>
          <p>{score === items.length
            ? (isUkrainian ? 'Чудово! 🎉' : 'All correct.')
            : (isUkrainian ? 'Спробуй ще раз!' : 'Try again!')}</p>
          <button
            className={styles.submitButton}
            onClick={() => {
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

  return (
    <div className={styles.activityContainer}>
      <div className={styles.activityHeader}>
        <span className={styles.activityIcon}>🔢</span>
        <span className={styles.activityTitle}>{headerLabel}</span>
      </div>

      {instruction && (
        <div className={styles.instruction}>
          <p><Spoken text={instruction} choices={items.map(({ word }) => word)} /></p>
        </div>
      )}

      <p style={{ margin: '0.5rem 0 0.5rem', fontSize: '0.875rem', color: 'var(--co-gray-600, #5F6368)' }}>
        {currentIndex + 1} / {items.length}
      </p>

      <div style={{ textAlign: 'center', margin: '1.5rem 0' }}>
        <p style={{ fontSize: '2.5rem', fontWeight: 800, margin: '0 0 0.25rem' }}>
          {current.word}
        </p>
        {current.translation && (
          <p style={{ fontSize: '0.9rem', color: 'var(--co-gray-600)', margin: 0, fontStyle: 'italic' }}>
            {current.translation}
          </p>
        )}
        {current.sound && <SayWord url={current.sound.url} label="the word" />}
      </div>

      <div style={{
        display: 'flex',
        justifyContent: 'center',
        gap: '8px',
        marginBottom: '1rem',
      }}>
        {Array.from({ length: maxCount }, (_, i) => i + 1).map(n => {
          let bg = 'var(--co-gray-50, #FAFBFC)';
          let border = '2px solid var(--co-gray-200, #E8EAED)';
          let color = 'inherit';

          if (showResult) {
            if (n === current.correct) {
              bg = 'var(--co-success, #34A853)';
              border = '2px solid var(--co-success)';
              color = 'white';
            } else if (n === selected && !isCorrect) {
              bg = 'var(--co-error, #EA4335)';
              border = '2px solid var(--co-error)';
              color = 'white';
            }
          } else if (n === selected) {
            border = '2px solid var(--co-blue-deep, #0057B7)';
            bg = 'rgba(0, 87, 183, 0.1)';
          }

          return (
            <button
              key={n}
              onClick={() => handleSelect(n)}
              style={{
                width: '48px',
                height: '48px',
                fontSize: '1.25rem',
                fontWeight: 700,
                background: bg,
                border,
                borderRadius: '50%',
                cursor: showResult ? 'default' : 'pointer',
                color,
                transition: 'all 0.15s',
              }}
            >
              {n}
            </button>
          );
        })}
      </div>

      {showResult && (
        <div style={{
          textAlign: 'center',
          padding: '0.5rem',
          marginBottom: '0.5rem',
        }}>
          <p style={{ margin: 0, fontWeight: 600 }}>
            {isCorrect ? '✅' : '❌'} {current.correct} {syllableLabel}
          </p>
          {current.explanation && (
            <p style={{ margin: '0.25rem 0 0', fontSize: '0.9rem' }}>
              <Spoken text={current.explanation} />
            </p>
          )}
          <FeedbackSound sounds={current.sound} above={[current.explanation]} />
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

export default withRecordings(CountSyllables);
