import React, { useEffect, useState, useRef } from 'react';
import { isA1ActivityPage, useBakedActivityIsUkrainian } from '../lib/i18n/useChromeLocale';
import styles from './Activities.module.css';
import directStyles from './Direct.module.css';
import { useShuffledChoices } from './utils';
import { Choice, FeedbackSound, Spoken, withRecordings } from './Spoken';
import { playSound, type ItemSound } from './SayWord';
import type { ChoiceImage } from './Quiz';

interface ImageToLetterItem {
  /**
   * @schemaDescription Recording heard after the answer.
   * @ukrainianText false
   */
  sound?: ItemSound;
  /**
   * @schemaDescription What a drawing shows, without naming the answer.
   * @ukrainianText false
   */
  alt?: string;
  /** @schemaDescription The cited picture's alt text and publication credit. */
  cue_image?: ChoiceImage;
  /**
   * @schemaDescription The question shown with a record-bound picture.
   * @ukrainianText true
   */
  question?: string;
  /**
   * @schemaDescription One emoji, or an image asset path (.png, .jpg, .jpeg, .webp, .svg) shown as a picture.
   * @ukrainianText false
   */
  emoji: string;
  /**
   * @schemaDescription Correct answer used for validation and feedback.
   * @ukrainianText true
   */
  answer: string;
  /**
   * @schemaDescription Distractors value consumed by this component.
   * @ukrainianText false
   */
  distractors: string[];
  /**
   * @schemaDescription Note value consumed by this component.
   * @ukrainianText false
   */
  note?: string;
  /**
   * @schemaDescription Teaching feedback shown after the correct answer.
   * @ukrainianText false
   */
  explanation?: string;
  /**
   * Per-option feedback aligned by index to `[answer, ...distractors]`
   * (before shuffling). Absent on every existing module, which keeps
   * today's rendering (only the note/explanation, shown on a correct pick).
   * @schemaDescription Feedback for each option, aligned by original index.
   * @ukrainianText true
   */
  optionWhy?: string[];
}

interface ImageToLetterProps {
  /**
   * @schemaDescription Array of activity items rendered by the component.
   * @ukrainianText true
   */
  items: ImageToLetterItem[];
  /**
   * @schemaDescription Display title shown above the component.
   * @ukrainianText true
   */
  title?: string;
  /**
   * @schemaDescription Task instruction shown under the header.
   * @ukrainianText false
   */
  instruction?: string;
  /**
   * @schemaDescription UI language flag for Ukrainian labels and feedback.
   * @ukrainianText false
   */
  isUkrainian?: boolean;
}

// Mirrors the asset-path branch of image_to_letter_image_kind() in
// scripts/build/activity_renderer.py, plus drawings kept in a page's own code; anything else is an emoji shown as text.
const IMAGE_ASSET_PATH = /^(?:[A-Za-z0-9_./-]+\.(?:png|jpe?g|webp|svg)|data:image\/svg\+xml,.+)$/;

function ImageToLetter({
  items,
  title,
  instruction,
  isUkrainian: bakedIsUkrainian,
}: ImageToLetterProps) {
  const isUkrainian = useBakedActivityIsUkrainian(bakedIsUkrainian, true);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [wrongCount, setWrongCount] = useState(0);
  const [showHint, setShowHint] = useState(false);
  const [answered, setAnswered] = useState(false);
  const [selectedAnswer, setSelectedAnswer] = useState<string | null>(null);
  const [completedCount, setCompletedCount] = useState(0);
  // Unlike selectedAnswer (cleared after the shake animation), this persists
  // until the next attempt or the next card, so per-option feedback stays
  // readable rather than flashing for 400ms.
  const [attemptedOption, setAttemptedOption] = useState<string | null>(null);

  if (!items || items.length === 0) return null;

  const item = items[currentIndex];
  const total = items.length;
  const isComplete = completedCount >= total;

  // Fresh random order after hydration and for each card
  const { choices: options, reshuffle } = useShuffledChoices([item.answer, ...item.distractors]);
  // The delayed reshuffle after a wrong pick only applies while that card is
  // still the active, unanswered one.
  const activeCard = useRef({ currentIndex, answered });
  activeCard.current = { currentIndex, answered };
  const pendingReshuffles = useRef(new Set<ReturnType<typeof setTimeout>>());
  useEffect(() => {
    const timers = pendingReshuffles.current;
    return () => timers.forEach((timer) => clearTimeout(timer));
  }, []);

  const headerLabel =
    title || (isUkrainian ? 'Яка перша буква?' : 'Which first letter?');
  const doneLabel = isUkrainian ? 'Вправу завершено!' : 'Exercise complete!';

  const isLast = currentIndex >= total - 1;
  const nextLabel = isLast
    ? isUkrainian ? 'Завершити' : 'Finish'
    : isUkrainian ? 'Далі →' : 'Next →';

  const handleNext = () => {
    setCompletedCount((c) => c + 1);
    if (!isLast) {
      reshuffle();
      setCurrentIndex((i) => i + 1);
      setAnswered(false);
      setSelectedAnswer(null);
      setAttemptedOption(null);
      setWrongCount(0);
      setShowHint(false);
    }
  };

  const handleOptionClick = (option: string) => {
    if (answered) return;

    setSelectedAnswer(option);
    setAttemptedOption(option);

    if (option === item.answer) {
      // Stay on the card so the learner reads the note/explanation; the
      // explicit Next/Finish button advances or completes.
      setAnswered(true);
    } else {
      playSound(item.sound?.url);
      const newWrong = wrongCount + 1;
      setWrongCount(newWrong);
      if (newWrong >= 2) {
        setShowHint(true);
      }
      // Clear wrong selection after shake animation, then offer the next
      // attempt in a fresh order (the attempted option's feedback stays put).
      const cardAtClick = currentIndex;
      const timer = setTimeout(() => {
        pendingReshuffles.current.delete(timer);
        setSelectedAnswer(null);
        if (activeCard.current.currentIndex === cardAtClick && !activeCard.current.answered) reshuffle();
      }, 400);
      pendingReshuffles.current.add(timer);
    }
  };

  // Original (pre-shuffle) option order: option_why is aligned to it, with
  // the key always at index 0.
  const originalOrder = [item.answer, ...item.distractors];
  const attemptedOrigIndex = attemptedOption !== null ? originalOrder.indexOf(attemptedOption) : -1;
  const isAttemptCorrect = attemptedOption === item.answer;

  if (isComplete) {
    return (
      <div className={styles.activityContainer}>
        <div className={styles.activityHeader}>
          <span className={styles.activityIcon}>🖼️</span>
          <span>{headerLabel}</span>
        </div>
        <div
          className={`${styles.feedback} ${styles.feedbackCorrect}`}
          style={{ textAlign: 'center' }}
        >
          {doneLabel} ✓
        </div>
      </div>
    );
  }

  return (
    <div className={styles.activityContainer} data-activity="image-to-letter">
      <div className={styles.activityHeader}>
        <span className={styles.activityIcon}>🖼️</span>
        <span>{headerLabel}</span>
      </div>

      {instruction && (
        <p className={styles.instruction}>
          <strong><Spoken text={instruction} choices={items.flatMap(({ answer, distractors }) => [answer, ...distractors])} /></strong>
        </p>
      )}

      {/* Progress bar */}
      <div className={directStyles.warProgress}>
        <span>
          {completedCount + 1} / {total}
        </span>
        <div className={directStyles.warProgressBar}>
          <div
            className={directStyles.warProgressFill}
            style={{ width: `${(completedCount / total) * 100}%` }}
          />
        </div>
      </div>

      <div className={directStyles.itlCard}>
        {item.question && <p className={styles.questionText}><Spoken text={item.question} choices={originalOrder} answered={answered} /></p>}
        {/* Large emoji, or the picture for an asset path (alt must not name the answer) */}
        {IMAGE_ASSET_PATH.test(item.emoji) ? (
          <img
            src={item.emoji}
            alt={item.alt ?? item.cue_image?.alt ?? (isUkrainian && isA1ActivityPage() ? 'Зображення' : 'Picture prompt')}
            className={directStyles.itlImage}
            data-activity="itl-image"
          />
        ) : (
          <div className={directStyles.itlEmoji}>{item.emoji}</div>
        )}
        {item.cue_image && (
          <small><a href={item.cue_image.credit_url}>{item.cue_image.credit}</a></small>
        )}

        {/* Hint: show the correct answer highlighted */}
        {showHint && (
          <div className={directStyles.itlHint}>
            {isUkrainian ? 'Підказка: ' : 'Hint: '}
            <strong>{item.answer}</strong>
          </div>
        )}

        {/* Letter options */}
        <div className={directStyles.itlOptions} data-activity="itl-options">
          {options.map((option) => {
            let className = directStyles.itlOption;
            if (answered && option === item.answer) {
              className += ` ${directStyles.itlOptionCorrect}`;
            } else if (selectedAnswer === option && option !== item.answer) {
              className += ` ${directStyles.itlOptionWrong}`;
            }

            return (
              <Choice key={option} text={option} among={originalOrder} answered={answered}>
              <button
                className={className}
                onClick={() => handleOptionClick(option)}
                disabled={answered}
              >
                {option}
              </button>
              </Choice>
            );
          })}
        </div>

        {/* Per-option feedback: the chosen option's why, then — if wrong —
            the correct option's why. Absent optionWhy keeps today's
            correct-only note/explanation rendering. */}
        {item.optionWhy && attemptedOption !== null && (
          <div role="status" aria-live="polite" data-activity="itl-option-why-panel">
            {attemptedOrigIndex >= 0 && item.optionWhy[attemptedOrigIndex] && (
              <p className={directStyles.warNote} data-activity="itl-option-why">
                <Spoken text={item.optionWhy[attemptedOrigIndex]} />
              </p>
            )}
            {!isAttemptCorrect && item.optionWhy[0] && (
              <p className={directStyles.warNote} data-activity="itl-correct-why">
                <Spoken text={item.optionWhy[0]} />
              </p>
            )}
          </div>
        )}
        {/* Note and explanation shown after correct answer */}
        {answered && item.note && (
          <p className={directStyles.warNote}><Spoken text={item.note} /></p>
        )}
        {answered && item.explanation && (
          <p className={directStyles.warNote}><Spoken text={item.explanation} /></p>
        )}
        {answered && <FeedbackSound sounds={item.sound} above={[item.optionWhy?.[0], item.note, item.explanation]} />}

        {answered && (
          <button className={styles.submitButton} onClick={handleNext}>
            {nextLabel}
          </button>
        )}
      </div>
    </div>
  );
}

export default withRecordings(ImageToLetter);
