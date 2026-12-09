import React, { useId, useState, useMemo } from 'react';
import { useBakedActivityIsUkrainian } from '../lib/i18n/useChromeLocale';
import styles from './Activities.module.css';
import ActivityHelp from './ActivityHelp';
import { useShuffledChoices } from './utils';
import { stripStress } from './graphemes';

interface TranslateItemProps {
  /**
   * @schemaDescription Source value consumed by this component.
   * @ukrainianText false
   */
  source: string;
  /**
   * @schemaDescription Correct answer used for validation and feedback.
   * @ukrainianText true
   */
  answer: string;
  /**
   * @schemaDescription Alternatives value consumed by this component.
   * @ukrainianText true
   */
  alternatives?: string[];
  /**
   * @schemaDescription Feedback explanation shown after the learner answers.
   * @ukrainianText true
   */
  explanation?: string;
  /**
   * @schemaDescription Answer options shown to the learner.
   * @ukrainianText false
   */
  options?: string[];
  /**
   * Per-option feedback aligned by index to `options` (before shuffling).
   * Only used when `options` is explicitly provided; absent on V7 content.
   * @schemaDescription Feedback for each option, aligned by original index.
   * @ukrainianText true
   */
  optionWhy?: string[];
  /**
   * @schemaDescription UI language flag for Ukrainian labels and feedback.
   * @ukrainianText false
   */
  isUkrainian?: boolean;
}

// Stress marks annotate the model. Compare ordinary spelling with case and
// apostrophe variants folded, preserving punctuation and internal spacing.
function normalizeTypedTranslation(value: string) {
  return stripStress(value).replace(/['ʼ`‘]/g, '’').replace(/\r\n?/g, '\n').toLowerCase().trim();
}

export function TranslateItem({
  source,
  answer,
  alternatives = [],
  explanation,
  options = [],
  optionWhy,
  isUkrainian,
}: TranslateItemProps) {
  const sourceId = useId();
  const typed = options.length === 0 && answer.trim() !== '';
  const [typedAnswer, setTypedAnswer] = useState('');
  const [selected, setSelected] = useState<string | null>(null);
  const [submitted, setSubmitted] = useState(false);

  // Keep the legacy empty choice for published questions with no answer key.
  // Preserve original indices for feedback after shuffling the choices.
  const sourceOptions = useMemo(() => {
    const opts = typed ? [] : options.length > 0 ? options : [answer, ...alternatives];
    return opts.map((text, origIndex) => ({ text, origIndex }));
  }, [typed, options, answer, alternatives]);
  const { choices: displayOptions, reshuffle } = useShuffledChoices(sourceOptions, (o) => o.text);

  const handleSelect = (option: string) => {
    if (submitted) return;
    setSelected(option);
    setSubmitted(true);
  };

  const handleReset = () => {
    setTypedAnswer('');
    setSelected(null);
    setSubmitted(false);
    reshuffle();
  };

  const allCorrectAnswers = [answer, ...alternatives];
  const comparisonKey = typed ? normalizeTypedTranslation : (value: string) => value.toLowerCase().trim();
  const isCorrect = selected && allCorrectAnswers.some(a => comparisonKey(a) === comparisonKey(selected));
  const selectedOrigIndex = selected !== null
    ? displayOptions.find((o) => o.text === selected)?.origIndex
    : undefined;
  const correctOrigIndex = options.indexOf(answer);

  const getOptionClass = (option: string) => {
    if (!submitted) return '';

    const isThisCorrect = allCorrectAnswers.some(
      a => a.toLowerCase().trim() === option.toLowerCase().trim()
    );
    const isSelected = selected === option;

    if (isSelected && isThisCorrect) return styles.correct;
    if (isSelected && !isThisCorrect) return styles.incorrect;
    if (!isSelected && isThisCorrect && !isCorrect) return styles.correct; // show correct if user was wrong
    return '';
  };

  const correctLabel = isUkrainian ? '✓ Правильно!' : '✓ Correct!';
  const incorrectLabel = isUkrainian ? '✗ Правильний переклад:' : '✗ The correct translation is:';
  const alsoAcceptedLabel = isUkrainian ? 'також приймається:' : 'also accepted:';
  const retryBtnLabel = isUkrainian ? 'Спробувати знову' : 'Try Again';

  return (
    <div className={styles.translateItem} data-activity="translate-item">
      <div className={styles.sourceText} data-activity="translate-source" id={typed ? sourceId : undefined}>
        {source}
      </div>

      {typed ? (
        <form
          className={styles.translateOptions}
          onSubmit={(event) => {
            event.preventDefault();
            if (typedAnswer.trim()) handleSelect(typedAnswer);
          }}
        >
          <textarea
            className={`${styles.textInput} ${styles.translateResponse}`}
            aria-label={isUkrainian ? 'Ваша відповідь' : 'Your answer'}
            aria-describedby={sourceId}
            autoComplete="off"
            autoCapitalize="off"
            spellCheck={false}
            rows={2}
            value={typedAnswer}
            onChange={(event) => setTypedAnswer(event.target.value)}
            disabled={submitted}
          />
          <div className={styles.buttonRow}>
            <button type="submit" className={styles.checkButton} disabled={submitted || !typedAnswer.trim()}>
              {isUkrainian ? 'Перевірити' : 'Check'}
            </button>
          </div>
        </form>
      ) : (
        <div className={styles.translateOptions} data-activity="translate-options">
          {displayOptions.map((option, idx) => (
            <button
              key={idx}
              className={`${styles.translateOption} ${getOptionClass(option.text)}`}
              data-activity="translate-option"
              onClick={() => handleSelect(option.text)}
              disabled={submitted}
            >
              {option.text}
            </button>
          ))}
        </div>
      )}

      {submitted && (
        <>
          <div
            className={`${styles.feedback} ${isCorrect ? styles.feedbackCorrect : styles.feedbackIncorrect}`}
            data-activity="translate-feedback"
            data-correct={isCorrect ? 'true' : 'false'}
            role={typed || optionWhy ? 'status' : undefined}
            aria-live={typed || optionWhy ? 'polite' : undefined}
          >
            {isCorrect ? correctLabel : incorrectLabel}
            {(typed || !isCorrect) && (
              <>
                {' '}<strong className={typed ? styles.translateModel : undefined}>{answer}</strong>
                {alternatives.length > 0 && (
                  <span> ({alsoAcceptedLabel} {alternatives.join(', ')})</span>
                )}
              </>
            )}
            {!typed && optionWhy ? (
              <>
                {selectedOrigIndex !== undefined && optionWhy[selectedOrigIndex] && (
                  <div className={styles.explanation} data-activity="translate-option-why">{optionWhy[selectedOrigIndex]}</div>
                )}
                {!isCorrect && correctOrigIndex >= 0 && optionWhy[correctOrigIndex] && (
                  <div className={styles.explanation} data-activity="translate-correct-why">{optionWhy[correctOrigIndex]}</div>
                )}
              </>
            ) : (
              explanation && (
                <div className={styles.explanation}>{explanation}</div>
              )
            )}
          </div>
          <div className={styles.buttonRow}>
            <button className={styles.resetButton} onClick={handleReset}>
              {retryBtnLabel}
            </button>
          </div>
        </>
      )}
    </div>
  );
}

// Generator format question
interface GeneratorTranslateQuestion {
  /**
   * @schemaDescription Source value consumed by this component.
   * @ukrainianText false
   */
  source: string;
  /**
   * @schemaDescription Answer options shown to the learner.
   * @ukrainianText true
   */
  options?: Array<{ text: string; correct: boolean }>;
  /**
   * @schemaDescription Model answer revealed after Check when there are no options.
   * @ukrainianText true
   */
  answer?: string;
  /**
   * @schemaDescription Other accepted typed translations.
   * @ukrainianText true
   */
  alternatives?: string[];
  /**
   * @schemaDescription Feedback explanation shown after the learner answers.
   * @ukrainianText true
   */
  explanation?: string;
  /**
   * Per-option feedback aligned by index to `options`. Absent on V7 content.
   * @schemaDescription Feedback for each option, aligned by original index.
   * @ukrainianText true
   */
  optionWhy?: string[];
}

interface TranslateProps {
  /**
   * @schemaDescription Array of questions rendered by the component.
   * @ukrainianText true
   */
  questions?: GeneratorTranslateQuestion[];
  /**
   * @schemaDescription Direction value consumed by this component.
   * @ukrainianText false
   */
  direction?: 'to-uk' | 'to-en';
  /**
   * @schemaDescription Instruction shown to the learner above the activity.
   * @ukrainianText true
   */
  instruction?: string;
  /**
   * @schemaDescription Nested MDX content rendered inside the component.
   * @ukrainianText false
   */
  children?: React.ReactNode;
  /**
   * @schemaDescription UI language flag for Ukrainian labels and feedback.
   * @ukrainianText false
   */
  isUkrainian?: boolean;
}

export default function Translate({ questions, direction = 'to-uk', instruction, children, isUkrainian: bakedIsUkrainian }: TranslateProps) {
  const isUkrainian = useBakedActivityIsUkrainian(bakedIsUkrainian);
  let title = direction === 'to-uk' ? 'Translate to Ukrainian' : 'Translate to English';
  if (isUkrainian) {
    title = direction === 'to-uk' ? 'Перекладіть на українську' : 'Перекладіть на англійську';
  }
  const icon = direction === 'to-uk' ? '🇺🇦' : '🇬🇧';

  // Transform generator format to TranslateItem props
  const transformedItems = useMemo(() => {
    if (!questions) return null;

    return questions.map(q => {
      const choices = q.options ?? [];
      const options = choices.map(o => o.text);
      const answer = options.length > 0 ? choices.find(o => o.correct)?.text ?? '' : q.answer ?? '';

      return {
        source: q.source,
        answer,
        alternatives: options.length === 0 && answer.trim() ? q.alternatives : undefined,
        options,
        explanation: q.explanation,
        optionWhy: q.optionWhy,
      };
    });
  }, [questions]);
  const hasTypedItem = transformedItems?.some(item => item.options.length === 0 && item.answer.trim());

  return (
    <div className={styles.activityContainer} data-activity="translate" data-direction={direction}>
      <div className={styles.activityHeader}>
        <span className={styles.activityIcon}>{icon}</span>
        <span>{title}</span>
        <ActivityHelp activityType={hasTypedItem ? 'translate-write' : 'translate'} isUkrainian={isUkrainian} />
      </div>
      {instruction && (
        <p className={styles.instruction}><strong>{instruction}</strong></p>
      )}
      <div className={styles.activityContent}>
        {transformedItems ? transformedItems.map((item, idx) => (
          <TranslateItem
            key={idx}
            {...item}
            isUkrainian={isUkrainian}
          />
        )) : children}
      </div>
    </div>
  );
}
