import React, { Fragment, useRef, useState, useMemo } from 'react';
import styles from './Activities.module.css';
import { parseMarkdown, useShuffledChoices, useShuffledLists } from './utils';
import ActivityHelp from './ActivityHelp';
import { pickChipColor } from './chipColors';
import { stripStress } from './graphemes';
import type { Touch } from './phrases';
import { Choice, FeedbackSound, Spoken, withRecordings } from './Spoken';
import SayWord, { type ItemSound } from './SayWord';
import {
  chromeFacingBilingual,
  useActivityIsUkrainian,
  useChromeLocale,
} from '../lib/i18n/useChromeLocale';

/**
 * An option or answer may be the empty string: nothing is inserted into the
 * blank. Chips show a blank slot, but native menus need visible option text.
 * Both grade the original value against `answer` like any other choice.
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

export interface FillInQuestionProps {
  /** One-based letter to cover in the completed spelling, counting the gap but ignoring accents. */
  maskLetter?: number;
  /**
   * @schemaDescription Recording to listen to before answering; it plays again after the answer.
   * @ukrainianText false
   */
  sound?: ItemSound;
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
  /** Feedback shown after the learner submits an answer. */
  explanation?: string;
  /**
   * Per-option feedback aligned by index to `options` (before shuffling).
   * Only consumed in `form-choice` / `orthography` mode; absent on every
   * existing module, which keeps today's single-explanation rendering.
   * @schemaDescription Feedback for each option, aligned by original index.
   * @ukrainianText true
   */
  optionWhy?: string[];
  /**
   * Fresh-build item mode. Absent on every existing module, which keeps today's rendering.
   * @ukrainianText false
   */
  mode?: 'form-choice' | 'orthography';
  /**
   * UI language flag for Ukrainian labels and feedback.
   * @ukrainianText false
   */
  isUkrainian?: boolean;
  /** Called once when the learner locks an answer. */
  onComplete?: (correct: boolean) => void;
  /** Lets a host lock this item after it has recorded the result. */
  disabled?: boolean;
}

export function FillInQuestion({
  sentence,
  maskLetter,
  answer,
  options = [],
  explanation,
  optionWhy,
  mode,
  sound,
  isUkrainian,
  onComplete,
  disabled = false,
}: FillInQuestionProps) {
  const [selected, setSelected] = useState<string | null>(null);
  const [showResult, setShowResult] = useState(false);
  const [draggedOption, setDraggedOption] = useState<string | null>(null);
  const [typedAnswer, setTypedAnswer] = useState('');
  const completionReportedRef = useRef(false);

  // Shuffle (fresh random order after hydration and on every retry) and create
  // colored option chips, keeping each option's original (pre-shuffle) index so
  // per-option feedback can be looked up after the learner answers.
  const indexedOptions = useMemo(
    () => options.map((opt, origIndex) => ({ text: opt, origIndex })),
    [options],
  );
  const { choices: shuffledChoices, reshuffle } = useShuffledChoices(indexedOptions, (o) => o.text);
  const coloredOptions = useMemo(() => {
    return shuffledChoices.map((entry, idx) => ({
      text: entry.text,
      origIndex: entry.origIndex,
      color: pickChipColor(entry.text, idx),
    }));
  }, [shuffledChoices]);

  // A typed answer cannot carry stress marks, so it matches a stressed key without them.
  // Choice modes compare option text exactly: stress may be what tells two options apart.
  const matchesAnswer = (value: string) =>
    options.length === 0 ? stripStress(value) === stripStress(answer) : value === answer;

  const complete = (value: string) => {
    if (disabled || showResult) return;
    const correct = matchesAnswer(value);
    setSelected(value);
    setShowResult(true);
    if (!completionReportedRef.current) {
      completionReportedRef.current = true;
      onComplete?.(correct);
    }
  };

  const handleSelect = (option: string) => {
    if (disabled || showResult) return;
    complete(option);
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
    if (draggedOption !== null && !showResult && !disabled) {
      complete(draggedOption);
    }
    setDraggedOption(null);
  };

  const handleReset = () => {
    if (disabled) return;
    reshuffle();
    setSelected(null);
    setShowResult(false);
    setTypedAnswer('');
    completionReportedRef.current = false;
  };

  const isCorrect = selected !== null && matchesAnswer(selected);
  const selectedOrigIndex = selected !== null ? coloredOptions.find((o) => o.text === selected)?.origIndex : undefined;
  const correctOrigIndex = options.indexOf(answer);
  const chosenWhy = selectedOrigIndex !== undefined ? optionWhy?.[selectedOrigIndex] : undefined;
  const correctWhy = correctOrigIndex >= 0 ? optionWhy?.[correctOrigIndex] : undefined;

  const parts = splitAtGaps(sentence);
  const gaps = parts.length - 1;
  const chosenTexts = selected !== null ? textsForGaps(selected, gaps) : [];
  const selectedColor = coloredOptions.find((o) => o.text === selected)?.color;
  const dragHereLabel = isUkrainian ? 'перетягніть сюди' : 'drag here';
  const retryLabel = isUkrainian ? 'Спробувати знову' : 'Try Again';
  const correctLabel = isUkrainian ? '✓ Правильно!' : '✓ Correct!';
  const answerLabel = isUkrainian ? '✗ Правильна відповідь:' : '✗ The answer is:';
  const checkLabel = isUkrainian ? 'Перевірити' : 'Check Answer';
  const emptyAnswerLabel = isUkrainian ? '(нічого не вставляємо)' : '(nothing goes here)';
  const emptyChoiceLabel = isUkrainian ? 'Порожньо' : 'empty';

  if (mode === 'form-choice' || mode === 'orthography') {
    let modeParts = parts;
    // Keep a neighbouring gap's answer out of both the question and its replay label.
    let replay = sound;
    if (mode === 'orthography' && maskLetter !== undefined) {
      let position = 0;
      const cover = (text: string) => text.replace(/\p{L}\p{M}*/gu, letter =>
        ++position === maskLetter ? '•' : letter);
      const answerTexts = textsForGaps(answer, gaps);
      modeParts = parts.map((part, at) => {
        if (at > 0) position += answerTexts[at - 1].match(/\p{L}/gu)?.length ?? 0;
        return cover(part);
      });
      position = 0;
      if (sound) replay = { ...sound, text: cover(sound.text) };
    }
    const slotClass =
      mode === 'orthography'
        ? styles.orthographySlot
        : `${styles.modeBlank} ${showResult ? (isCorrect ? styles.correct : styles.incorrect) : ''}`;
    // A spelling exercise prints parts of words, which nobody has recorded.
    const print = (part: string, touch: Touch) => mode === 'orthography' ? parseMarkdown(part)
      : <Spoken marks text={part} touch={touch} choices={options} answered={showResult} />;
    return (
      <div className={styles.fillInQuestion} data-activity="fillin-question" data-mode={mode}>
        {sound && <SayWord url={sound.url} label={isUkrainian ? 'слово з пропуском' : 'the word with the gap'} isUkrainian={isUkrainian} />}
        <p className={styles.sentenceWithBlank}>
          {modeParts.map((part, at) => (
            <Fragment key={at}>
              {at > 0 && (
                <span
                  className={slotClass}
                  data-activity="fillin-blank"
                  {...(mode === 'orthography' ? { 'data-orthography-slot': 'true' } : {})}
                >
                  {chosenTexts[at - 1] || BLANK_SLOT}
                </span>
              )}
              {print(part, { before: at > 0 ? 'gap' : undefined, after: at < gaps ? 'gap' : undefined })}
            </Fragment>
          ))}
        </p>
        {options.length > 0 && (
          <div className={styles.optionChips} data-activity="fillin-chips">
            {coloredOptions.map((option, index) => (
              <Choice key={index} text={option.text} among={mode === 'orthography' ? [] : options} answered={showResult} isUkrainian={isUkrainian}>
              <button
                type="button"
                className={styles.chip}
                aria-pressed={selected === option.text}
                onClick={() => handleSelect(option.text)}
                aria-label={option.text === '' ? emptyChoiceLabel : undefined}
                disabled={disabled || showResult}
              >
                {option.text || BLANK_SLOT}
              </button>
              </Choice>
            ))}
          </div>
        )}
        {showResult && (
          <div className={styles.buttonRow}>
            <button type="button" className={styles.resetButton} onClick={handleReset} disabled={disabled}>
              {retryLabel}
            </button>
          </div>
        )}
        {showResult && (
          <div
            className={`${styles.feedback} ${isCorrect ? styles.feedbackCorrect : styles.feedbackIncorrect}`}
            data-activity="fillin-feedback"
            data-correct={isCorrect ? 'true' : 'false'}
            {...(optionWhy ? { role: 'status' as const, 'aria-live': 'polite' as const } : {})}
          >
            {isCorrect ? correctLabel : <Spoken text={`${answerLabel} ${answer || emptyAnswerLabel}`} />}
            {optionWhy ? (
              <>
                {chosenWhy && (
                  <p className={styles.explanation} data-activity="fillin-option-why"><Spoken text={chosenWhy} /></p>
                )}
                {!isCorrect && correctWhy && (
                  <p className={styles.explanation} data-activity="fillin-correct-why"><Spoken text={correctWhy} /></p>
                )}
              </>
            ) : (
              explanation && (
                <p className={styles.explanation} data-activity="fillin-explanation">
                  <Spoken text={explanation} />
                </p>
              )
            )}
            <FeedbackSound sounds={replay} above={[!isCorrect && `${answerLabel} ${answer}`, ...(optionWhy ? [chosenWhy, !isCorrect && correctWhy] : [explanation])]} />
          </div>
        )}
      </div>
    );
  }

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
                style={
                  selected !== null && selectedColor
                    ? {
                        backgroundColor: selectedColor,
                        color: 'white',
                        borderStyle: 'solid',
                      }
                    : undefined
                }
              >
                {options.length === 0 && !showResult ? (
                  // One field takes the whole answer; a further gap waits empty for its part.
                  at > 1 ? BLANK_SLOT : (
                    <input
                      aria-label={isUkrainian ? 'Ваша відповідь' : 'Your answer'}
                      className={styles.fillInSelect}
                      value={typedAnswer}
                      onChange={(event) => setTypedAnswer(event.target.value)}
                      onKeyDown={(event) => {
                        if (event.key === 'Enter' && typedAnswer.trim()) complete(typedAnswer.trim());
                      }}
                      disabled={disabled}
                    />
                  )
                ) : (
                  selected !== null ? chosenTexts[at - 1] || BLANK_SLOT : dragHereLabel
                )}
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
                color: 'white',
              }}
              draggable
              onDragStart={(e) => handleDragStart(e, option.text)}
              onDragEnd={() => setDraggedOption(null)}
              onClick={() => handleSelect(option.text)}
              aria-label={option.text === '' ? emptyChoiceLabel : undefined}
              disabled={disabled}
            >
              {option.text || BLANK_SLOT}
            </button>
          ))}
        </div>
      )}

      {options.length === 0 && !showResult && (
        <div className={styles.buttonRow}>
          <button
            className={styles.submitButton}
            onClick={() => complete(typedAnswer.trim())}
            disabled={disabled || !typedAnswer.trim()}
          >
            {checkLabel}
          </button>
        </div>
      )}

      {showResult && (
        <div className={styles.buttonRow}>
          <button className={styles.resetButton} onClick={handleReset} disabled={disabled}>
            {retryLabel}
          </button>
        </div>
      )}

      {showResult && (
        <div
          className={`${styles.feedback} ${isCorrect ? styles.feedbackCorrect : styles.feedbackIncorrect}`}
          data-activity="fillin-feedback"
          data-correct={isCorrect ? 'true' : 'false'}
        >
          {isCorrect ? correctLabel : <Spoken text={`${answerLabel} ${answer || emptyAnswerLabel}`} />}
          {explanation && <p>{parseMarkdown(explanation)}</p>}
        </div>
      )}
    </div>
  );
}

interface FillInItem {
  /**
   * @schemaDescription One-based letter to cover in the completed spelling, counting the gap but ignoring accents.
   * @ukrainianText false
   */
  maskLetter?: number;
  /**
   * @schemaDescription Recording to listen to before answering; it plays again after the answer.
   * @ukrainianText false
   */
  sound?: ItemSound;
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
  /** Feedback shown after the learner submits an answer. */
  explanation?: string;
  /**
   * Per-option feedback aligned by index to `options`. Only used in
   * `form-choice` / `orthography` mode; absent on V7 content.
   * @schemaDescription Feedback for each option, aligned by original index.
   * @ukrainianText true
   */
  optionWhy?: string[];
  /**
   * @schemaDescription Fresh-build mode. Items without it keep the select renderer.
   * @ukrainianText false
   */
  mode?: 'form-choice' | 'orthography';
}

interface FillInProps {
  /**
   * @schemaDescription Keeps labels, help and feedback in English whatever the site language is, for learners who cannot read Ukrainian yet.
   * @ukrainianText false
   */
  englishOnly?: boolean;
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
  /**
   * @schemaDescription Keeps labels, help and feedback in Ukrainian whatever the site language is, including during SSR.
   * @ukrainianText false
   */
  ukrainianOnly?: boolean;
}

function FillIn({ items, instruction, isUkrainian: bakedIsUkrainian, englishOnly = false, ukrainianOnly = false }: FillInProps) {
  const liveIsUkrainian = useActivityIsUkrainian(bakedIsUkrainian);
  const liveLocale = useChromeLocale();
  const isUkrainian = ukrainianOnly ? true : englishOnly ? false : liveIsUkrainian;
  const locale = ukrainianOnly ? 'uk' : englishOnly ? 'en' : liveLocale;

  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [showResults, setShowResults] = useState(false);
  // One fresh random option order per blank, redrawn after hydration and on retry.
  const { lists: shuffledOptionLists, reshuffle: reshuffleBlanks } = useShuffledLists(
    items.map((item) => item.options || []),
  );
  const batchItems = items.filter((item) => item.mode !== 'form-choice' && item.mode !== 'orthography');
  const emptyChoiceLabel = isUkrainian ? 'Порожньо' : 'empty';

  const handleSelect = (index: number, value: string) => {
    if (value === '') return; // the unset placeholder is not an answer
    setAnswers({ ...answers, [index]: value === EMPTY_OPTION_VALUE ? '' : value });
  };

  const allAnswered = Object.keys(answers).length === batchItems.length;
  const wrong = items.flatMap((item, index) =>
    index in answers && answers[index] !== item.answer ? [index] : [],
  );
  const retry = () => {
    const kept = wrong.length ? { ...answers } : {};
    for (const index of wrong) delete kept[index];
    setAnswers(kept);
    setShowResults(false);
    reshuffleBlanks();
  };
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
      {chromeFacingBilingual(instruction, locale) && (
        <p className={styles.instruction}>
          <strong><Spoken text={chromeFacingBilingual(instruction, locale)!} choices={items.flatMap(({ answer, options = [] }) => [answer, ...options])} /></strong>
        </p>
      )}
      {batchItems.some(item => item.options?.includes('')) && (
        <p className={styles.instruction}>
          {emptyChoiceLabel} {isUkrainian ? '(нічого не вставляємо)' : '(nothing goes here)'}
        </p>
      )}
      <div className={styles.activityContent}>
        {items.map((item, index) => {
          if (item.mode === 'form-choice' || item.mode === 'orthography') {
            return (
              <FillInQuestion
                key={index}
                sentence={item.sentence}
                maskLetter={item.maskLetter}
                answer={item.answer}
                options={item.options}
                explanation={item.explanation}
                optionWhy={item.optionWhy}
                isUkrainian={isUkrainian}
                mode={item.mode}
                sound={item.sound}
              />
            );
          }
          const parts = splitAtGaps(item.sentence);
          const gaps = parts.length - 1;
          const chosenTexts = index in answers ? textsForGaps(answers[index], gaps) : [];
          const incorrect = showResults && wrong.includes(index);
          const menu = (
            <select
              aria-label={isUkrainian ? `Пропуск ${index + 1} з ${items.length}` : `Blank ${index + 1} of ${items.length}`}
              aria-invalid={incorrect}
              style={{
                minHeight: 44, maxWidth: '100%', fontSize: '1rem', paddingInline: '0.5rem',
                borderRadius: 6, opacity: 1,
              }}
              className={showResults ? (incorrect ? styles.feedbackIncorrect : styles.feedbackCorrect) : undefined}
              value={index in answers ? answers[index] || EMPTY_OPTION_VALUE : ''}
              onChange={(e) => handleSelect(index, e.target.value)}
              disabled={showResults}
            >
              <option value="" disabled>{isUkrainian ? '— оберіть —' : '— choose —'}</option>
              {shuffledOptionLists[index].map((opt, i) => (
                <option key={i} value={opt === '' ? EMPTY_OPTION_VALUE : opt}>
                  {opt || emptyChoiceLabel}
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
                        className={`${styles.blank} ${showResults ? (incorrect ? styles.incorrect : styles.correct) : ''}`}
                        data-activity="fillin-blank"
                      >
                        {chosenTexts[at - 1] || BLANK_SLOT}
                      </span>
                    ))}
                    <Spoken
                      marks
                      text={part}
                      touch={{ before: at > 0 ? 'gap' : undefined, after: at < gaps ? 'gap' : undefined }}
                      choices={item.options}
                      answered={showResults}
                    />
                  </Fragment>
                ))}
                {/* One choice fills all the gaps, so its menu stands after the sentence and not in a gap. */}
                {gaps > 1 && <> {menu}</>}
              </span>
              {showResults && item.explanation && <p className={styles.feedback}><Spoken marks text={item.explanation} /></p>}
              {incorrect && (
                <span className={`${styles.feedback} ${styles.feedbackIncorrect}`}>
                  {isUkrainian ? 'Правильна відповідь:' : 'The answer is:'} <Spoken text={item.answer || emptyChoiceLabel} />
                </span>
              )}
            </div>
          );
        })}

        {batchItems.length > 0 && (
          <div>
            <div role="status" aria-live="polite">
              {showResults && (
                <div className={`${styles.feedback} ${wrong.length ? styles.feedbackIncorrect : styles.feedbackCorrect}`}>
                  {wrong.length
                    ? `✗ ${isUkrainian ? 'Неправильно' : 'Incorrect'}: ${wrong.map(i => i + 1).join(', ')}`
                    : isUkrainian ? '✓ Правильно!' : '✓ Correct!'}
                </div>
              )}
            </div>
            <div className={styles.controls}>
              {showResults ? (
                <button className={styles.retryButton} onClick={retry}>{retryBtnLabel}</button>
              ) : (
                <button className={styles.checkButton} onClick={() => setShowResults(true)} disabled={!allAnswered}>
                  {checkBtnLabel}
                </button>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default withRecordings(FillIn);
