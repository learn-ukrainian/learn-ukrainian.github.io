import React, { Fragment, useState, useMemo } from 'react';
import styles from './Activities.module.css';
import { parseMarkdown, useShuffledChoices, useShuffledLists } from './utils';
import ActivityHelp from './ActivityHelp';

// Generate consistent colors for option chips
const CHIP_COLORS = [
  '#E53935', '#D81B60', '#8E24AA', '#5E35B1', '#3949AB',
  '#1E88E5', '#039BE5', '#00ACC1', '#00897B', '#43A047',
  '#7CB342', '#FB8C00', '#F4511E', '#6D4C41'
];

/**
 * An option or answer may be the empty string: nothing is inserted into the
 * blank. It renders as a blank clickable slot (no text, no gloss) and grades by
 * comparing the selected value to `answer` like any other choice.
 */
const BLANK_SLOT = '\u00A0';
/** <option value> stand-in for "" so it stays distinct from the unset placeholder. */
const EMPTY_OPTION_VALUE = '__empty__';

/** The texts around the gaps (`___` or longer, `[blank]`). A sentence without a mark has its gap at the end. */
function splitAtGaps(sentence: string): string[] {
  const parts = sentence.split(/_{3,}|\[blank\]/);
  return parts.length > 1 ? parts : [sentence, ''];
}

/**
 * What an answer puts into each gap. For several gaps it holds one text each, as in “з; до”, “або... або”
 * or “написав був”. An answer that cannot be divided that way goes into every gap.
 */
function textsForGaps(answer: string, gaps: number): string[] {
  if (gaps > 1) {
    for (const divider of [/\s*(?:[/;,…]|\.{3})+\s*/, /\s+/]) {
      const texts = answer.trim().split(divider);
      if (texts.length === gaps && texts.every(Boolean)) return texts;
    }
  }
  return Array<string>(gaps).fill(answer);
}

function getChipColor(text: string, index: number): string {
  const charSum = text.split('').reduce((sum, char) => sum + char.charCodeAt(0), 0);
  return CHIP_COLORS[(charSum + index) % CHIP_COLORS.length];
}

interface FillInQuestionProps {
  /**
   * @schemaDescription Sentence shown to the learner.
   * @ukrainianText true
   */
  sentence: string;
  /**
   * @schemaDescription Correct answer used for validation and feedback.
   * @ukrainianText true
   */
  answer: string;
  /**
   * @schemaDescription Answer options shown to the learner.
   * @ukrainianText true
   */
  options?: string[];
}

export function FillInQuestion({ sentence, answer, options = [] }: FillInQuestionProps) {
  const [selected, setSelected] = useState<string | null>(null);
  const [showResult, setShowResult] = useState(false);
  const [draggedOption, setDraggedOption] = useState<string | null>(null);

  // Shuffle (fresh random order after hydration and on every retry) and create
  // colored option chips
  const { choices: shuffledOptions, reshuffle } = useShuffledChoices(options);
  const coloredOptions = useMemo(
    () => shuffledOptions.map((opt, idx) => ({
      text: opt,
      color: getChipColor(opt, idx)
    })),
    [shuffledOptions],
  );

  const handleSelect = (option: string) => {
    if (showResult) return;
    setSelected(option);
    setShowResult(true);
  };

  const handleDragStart = (e: React.DragEvent, option: string) => {
    setDraggedOption(option);
    e.dataTransfer.effectAllowed = 'move';
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    if (draggedOption !== null && !showResult) {
      setSelected(draggedOption);
      setShowResult(true);
    }
    setDraggedOption(null);
  };

  const handleReset = () => {
    reshuffle();
    setSelected(null);
    setShowResult(false);
  };

  const isCorrect = selected === answer;

  const parts = splitAtGaps(sentence);
  const chosenTexts = selected !== null ? textsForGaps(selected, parts.length - 1) : [];
  const selectedColor = coloredOptions.find(o => o.text === selected)?.color;

  return (
    <div className={styles.fillInQuestion} data-activity="fillin-question">
      <p className={styles.sentenceWithBlank}>
        {parts.map((part, at) => (
          <Fragment key={at}>
            {at > 0 && (
              <span
                className={`${styles.blankDropZone} ${showResult ? (isCorrect ? styles.correct : styles.incorrect) : ''}`}
                data-activity="fillin-blank"
                onDragOver={handleDragOver}
                onDrop={handleDrop}
                style={selected !== null && selectedColor ? {
                  backgroundColor: selectedColor,
                  color: 'white',
                  borderStyle: 'solid'
                } : undefined}
              >
                {selected !== null ? chosenTexts[at - 1] || BLANK_SLOT : 'drag here'}
              </span>
            )}
            {parseMarkdown(part)}
          </Fragment>
        ))}
      </p>

      {options.length > 0 && !showResult && (
        <div className={styles.optionChips} data-activity="fillin-chips">
          {coloredOptions.map((option, index) => (
            <button
              key={index}
              className={styles.chipDraggable}
              style={{
                backgroundColor: option.color,
                color: 'white'
              }}
              draggable
              onDragStart={(e) => handleDragStart(e, option.text)}
              onDragEnd={() => setDraggedOption(null)}
              onClick={() => handleSelect(option.text)}
              aria-label={option.text === '' ? 'empty' : undefined}
            >
              {option.text || BLANK_SLOT}
            </button>
          ))}
        </div>
      )}

      {showResult && (
        <div className={styles.buttonRow}>
          <button className={styles.resetButton} onClick={handleReset}>
            Try Again
          </button>
        </div>
      )}

      {showResult && (
        <div
          className={`${styles.feedback} ${isCorrect ? styles.feedbackCorrect : styles.feedbackIncorrect}`}
          data-activity="fillin-feedback"
          data-correct={isCorrect ? 'true' : 'false'}
        >
          {isCorrect ? '✓ Correct!' : `✗ The answer is: ${answer || '(nothing goes here)'}`}
        </div>
      )}
    </div>
  );
}

interface FillInItem {
  /**
   * @schemaDescription Sentence shown to the learner.
   * @ukrainianText true
   */
  sentence: string;
  /**
   * @schemaDescription Correct answer used for validation and feedback.
   * @ukrainianText true
   */
  answer: string;
  /**
   * @schemaDescription Answer options shown to the learner.
   * @ukrainianText true
   */
  options?: string[];
}

interface FillInProps {
  /**
   * @schemaDescription Array of activity items rendered by the component.
   * @ukrainianText true
   */
  items: FillInItem[];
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

export default function FillIn({ items, instruction, isUkrainian }: FillInProps) {
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [showResults, setShowResults] = useState(false);
  // One fresh random option order per blank, redrawn after hydration and on retry.
  const { lists: shuffledOptionLists, reshuffle: reshuffleBlanks } = useShuffledLists(
    items.map((item) => item.options || []),
  );

  const handleSelect = (index: number, value: string) => {
    if (value === '') return; // the unset placeholder is not an answer
    setAnswers({ ...answers, [index]: value === EMPTY_OPTION_VALUE ? '' : value });
  };

  const allAnswered = Object.keys(answers).length === items.length;
  const headerLabel = isUkrainian ? 'Заповніть пропуски' : 'Fill in the Blank';
  const checkBtnLabel = isUkrainian ? 'Перевірити' : 'Check Answers';
  const retryBtnLabel = isUkrainian ? 'Спробувати знову' : 'Try Again';

  return (
    <div className={styles.activityContainer} data-activity="fill-in">
      <div className={styles.activityHeader}>
        <span className={styles.activityIcon}>✍️</span>
        <span>{headerLabel}</span>
        <ActivityHelp activityType="fill-in" isUkrainian={isUkrainian} />
      </div>
      {instruction && (
        <p className={styles.instruction}><strong>{instruction}</strong></p>
      )}
      <div className={styles.activityContent}>
        {items.map((item, index) => {
          const parts = splitAtGaps(item.sentence);
          const gaps = parts.length - 1;
          const chosenTexts = index in answers ? textsForGaps(answers[index], gaps) : [];
          const isCorrect = index in answers && answers[index] === item.answer;
          const menu = (
            <select
              className={`${styles.fillInSelect} ${showResults ? (isCorrect ? styles.correct : styles.incorrect) : ''
                }`}
              value={index in answers ? answers[index] || EMPTY_OPTION_VALUE : ''}
              onChange={(e) => handleSelect(index, e.target.value)}
              disabled={showResults}
            >
              <option value="" disabled>{isUkrainian ? '— оберіть —' : '— choose —'}</option>
              {shuffledOptionLists[index].map((opt, i) => (
                <option key={i} value={opt === '' ? EMPTY_OPTION_VALUE : opt}>
                  {opt || BLANK_SLOT}
                </option>
              ))}
            </select>
          );

          return (
            <div key={index} className={styles.fillInRow} data-activity="fillin-row">
              <span className={styles.fillInText}>
                {parts.map((part, at) => (
                  <Fragment key={at}>
                    {at > 0 && (gaps === 1 ? menu : (
                      <span
                        className={`${styles.blank} ${showResults ? (isCorrect ? styles.correct : styles.incorrect) : ''}`}
                        data-activity="fillin-blank"
                      >
                        {chosenTexts[at - 1] || BLANK_SLOT}
                      </span>
                    ))}
                    {parseMarkdown(part)}
                  </Fragment>
                ))}
                {/* One choice fills all the gaps, so its menu stands after the sentence and not in a gap. */}
                {gaps > 1 && <> {menu}</>}
              </span>
              {showResults && !isCorrect && (
                <span className={styles.correctHint}>
                  {isUkrainian ? 'Правильно:' : 'Correct:'} {item.answer || (isUkrainian ? '(нічого не вставляємо)' : '(nothing goes here)')}
                </span>
              )}
            </div>
          );
        })}

        <div className={styles.controls}>
          {!showResults ? (
            <button
              className={styles.checkButton}
              onClick={() => setShowResults(true)}
              disabled={!allAnswered}
            >
              {checkBtnLabel}
            </button>
          ) : (
            <button
              className={styles.retryButton}
              onClick={() => {
                reshuffleBlanks();
                setShowResults(false);
                setAnswers({});
              }}
            >
              {retryBtnLabel}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
