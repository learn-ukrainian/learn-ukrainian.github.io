import React, { useRef, useState } from 'react';
import styles from './Activities.module.css';
import ActivityHelp from './ActivityHelp';
import { stripStress } from './graphemes';
import { AnswerSound, type ItemSound } from './SayWord';
import { ukrainianLang } from './utils';

interface MarkTheWordsProps {
  /**
   * @schemaDescription Text passage shown to the learner.
   * @ukrainianText true
   */
  text: string;
  /**
   * @schemaDescription Words to select in the passage.
   * @ukrainianText true
   */
  answers: string[];
  /**
   * @schemaDescription Instruction shown to the learner above the activity.
   * @ukrainianText true
   */
  instruction?: string;
  /**
   * @schemaDescription UI language flag for Ukrainian labels and feedback.
   * @ukrainianText false
   */
  isUkrainian?: boolean;
}

export interface MarkTheWordsActivityProps extends Omit<MarkTheWordsProps, 'answers'> {
  correctWords: string[];
  /**
   * @schemaDescription Recording heard after the answer.
   * @ukrainianText false
   */
  sound?: ItemSound;
  /**
   * @schemaDescription What the learner marks, named in the feedback (words by default).
   * @ukrainianText false
   */
  unit?: 'words' | 'letters';
  /** Called once when the learner checks the marked words. */
  onComplete?: (correct: boolean) => void;
  /** Lets a host lock the activity after it has recorded the result. */
  disabled?: boolean;
}

export function MarkTheWordsActivity({
  text,
  correctWords,
  instruction,
  unit = 'words',
  sound,
  isUkrainian,
  onComplete,
  disabled = false,
}: MarkTheWordsActivityProps) {
  const [markedIndices, setMarkedIndices] = useState<Set<number>>(new Set());
  const [submitted, setSubmitted] = useState(false);
  const completionReportedRef = useRef(false);

  // Split text into words while preserving punctuation and spaces. Word characters include the
  // Ukrainian apostrophes and the stress mark, so `приві́т` and `мʼята` stay one word.
  const tokens = text.match(/[\u0301\wа-яіїєґА-ЯІЇЄҐ'’ʼ-]+|[^\s\u0301\wа-яіїєґА-ЯІЇЄҐ'’ʼ-]+|\s+/gi) || [];

  // Normalize for comparison
  const normalizedCorrect = correctWords.map((w) => stripStress(w).toLowerCase().trim());

  const handleWordClick = (idx: number) => {
    if (disabled || submitted) return;

    const token = tokens[idx];
    const cleanWord = token.replace(/[^\u0301\wа-яіїєґА-ЯІЇЄҐ'’ʼ-]/gi, '');
    if (!cleanWord) return;

    const newMarked = new Set(markedIndices);
    if (newMarked.has(idx)) {
      newMarked.delete(idx);
    } else {
      newMarked.add(idx);
    }
    setMarkedIndices(newMarked);
  };

  const handleSubmit = () => {
    if (disabled || submitted) return;
    setSubmitted(true);
    if (!completionReportedRef.current) {
      completionReportedRef.current = true;
      onComplete?.(isFullyCorrect);
    }
  };

  const handleReset = () => {
    if (disabled) return;
    setMarkedIndices(new Set());
    setSubmitted(false);
    completionReportedRef.current = false;
  };

  const isWordCorrect = (word: string) => {
    const cleanWord = word.replace(/[^\u0301\wа-яіїєґА-ЯІЇЄҐ'’ʼ-]/gi, '').toLowerCase();
    return normalizedCorrect.includes(stripStress(cleanWord));
  };

  const getWordClass = (token: string, idx: number) => {
    const cleanWord = token.replace(/[^\u0301\wа-яіїєґА-ЯІЇЄҐ'’ʼ-]/gi, '');
    if (!cleanWord) return '';

    const isMarked = markedIndices.has(idx);
    const isCorrect = isWordCorrect(token);

    if (!submitted) {
      return isMarked ? styles.marked : '';
    }

    // After submission
    if (isMarked && isCorrect) return styles.correctMark;
    if (isMarked && !isCorrect) return styles.wrongMark;
    if (!isMarked && isCorrect) return styles.missedMark;
    return '';
  };

  // Calculate score
  const markedArray = Array.from(markedIndices);
  const correctMarks = markedArray.filter((idx) => isWordCorrect(tokens[idx])).length;
  const wrongMarks = markedArray.filter((idx) => !isWordCorrect(tokens[idx])).length;

  // Total instances of correct words available in the text
  const totalCorrectInstances = tokens.filter((t) => {
    const clean = t.replace(/[^\u0301\wа-яіїєґА-ЯІЇЄҐ'’ʼ-]/gi, '');
    return clean && isWordCorrect(t);
  }).length;

  const missedMarks = totalCorrectInstances - correctMarks;

  const isFullyCorrect = correctMarks === totalCorrectInstances && wrongMarks === 0;

  const checkBtnLabel = isUkrainian ? 'Перевірити' : 'Check Answer';
  const retryBtnLabel = isUkrainian ? 'Спробувати знову' : 'Try Again';
  const unitUk = unit === 'letters' ? 'літери' : 'слова';
  const successLabel = isUkrainian
    ? `✓ Чудово! Ви знайшли всі правильні ${unitUk}.`
    : `✓ You found all the correct ${unit}.`;
  const correctPlural = isUkrainian ? 'правильно' : 'correct';
  const incorrectPlural = isUkrainian ? 'неправильно' : 'incorrect';
  const missedLabel = isUkrainian ? 'Пропущено' : 'Missed';
  const correctWordsLabel = isUkrainian ? `Правильні ${unitUk}:` : `Correct ${unit}:`;

  return (
    <div>
      {instruction && (
        <p className={styles.instruction}>
          <strong>{instruction}</strong>
        </p>
      )}
      <p className={styles.markWordsText} lang={ukrainianLang(text)}>
        {tokens.map((token, idx) => {
          const cleanWord = token.replace(/[^\u0301\wа-яіїєґА-ЯІЇЄҐ'’ʼ-]/gi, '');

          // Non-word tokens (punctuation, spaces)
          if (!cleanWord) {
            return <span key={idx}>{token}</span>;
          }

          return (
            <span
              key={idx}
              className={`${styles.markableWord} ${getWordClass(token, idx)}`}
              onClick={() => handleWordClick(idx)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' || event.key === ' ') {
                  event.preventDefault();
                  handleWordClick(idx);
                }
              }}
              role="button"
              tabIndex={disabled || submitted ? -1 : 0}
              aria-pressed={markedIndices.has(idx)}
              aria-disabled={disabled || submitted}
            >
              {token}
            </span>
          );
        })}
      </p>

      {!submitted && (
        <div className={styles.buttonRow}>
          <button className={styles.submitButton} onClick={handleSubmit} disabled={disabled}>
            {checkBtnLabel}
          </button>
        </div>
      )}

      {submitted && (
        <>
          <div
            className={`${styles.feedback} ${isFullyCorrect ? styles.feedbackCorrect : styles.feedbackIncorrect}`}
          >
            {isFullyCorrect ? (
              successLabel
            ) : (
              <>
                {correctMarks > 0 && (
                  <span>
                    ✓ {correctMarks} {correctPlural}.{' '}
                  </span>
                )}
                {wrongMarks > 0 && (
                  <span>
                    ✗ {wrongMarks} {incorrectPlural}.{' '}
                  </span>
                )}
                {missedMarks > 0 && (
                  <span>
                    {missedLabel}: {missedMarks}.{' '}
                  </span>
                )}
                <br />
                <span>
                  {correctWordsLabel} <strong>{correctWords.join(', ')}</strong>
                </span>
              </>
            )}
            <AnswerSound sounds={sound} />
          </div>
          <div className={styles.buttonRow}>
            <button className={styles.resetButton} onClick={handleReset} disabled={disabled}>
              {retryBtnLabel}
            </button>
          </div>
        </>
      )}
    </div>
  );
}

// Keep pre-regeneration MDX readable until its nested children have been replaced.
type LegacyProps = { children: React.ReactNode; isUkrainian?: boolean };

export default function MarkTheWords(props: MarkTheWordsProps | LegacyProps) {
  const { isUkrainian } = props;
  const headerLabel = isUkrainian ? 'Відмітьте слова' : 'Mark the Words';

  return (
    <div className={styles.activityContainer}>
      <div className={styles.activityHeader}>
        <span className={styles.activityIcon}>🎯</span>
        <span>{headerLabel}</span>
        <ActivityHelp activityType="mark-the-words" isUkrainian={isUkrainian} />
      </div>
      <div className={styles.activityContent}>
        {'answers' in props ? (
          <MarkTheWordsActivity
            text={props.text}
            instruction={props.instruction}
            correctWords={props.answers}
            isUkrainian={isUkrainian}
          />
        ) : props.children}
      </div>
    </div>
  );
}
