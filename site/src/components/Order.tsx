import React, { useState, useMemo } from 'react';
import { useBakedActivityIsUkrainian } from '../lib/i18n/useChromeLocale';
import styles from './Activities.module.css';
import ActivityHelp from './ActivityHelp';
import { Choice, Spoken, withRecordings } from './Spoken';
import { AnswerSound, playSound, WholeConversation, type ItemSound } from './SayWord';
import { shuffleNotCorrect } from './utils';

interface OrderProps {
  /**
   * @schemaDescription One recording of all lines in the right order; its button comes when the learner has that order.
   * @ukrainianText true
   */
  conversation?: ItemSound;
  /**
   * @schemaDescription Recordings by line; a line plays when it is tapped.
   * @ukrainianText false
   */
  sounds?: Record<string, string>;
  /**
   * @schemaDescription Array of activity items rendered by the component.
   * @ukrainianText true
   */
  items: string[];
  /**
   * @schemaDescription Zero-based order indices for the correct sequence.
   * @ukrainianText false
   */
  correct_order: number[];
  /**
   * Feedback shown after checking, correct or not. Absent on every existing
   * module, which keeps today's rendering (no explanation shown).
   * @schemaDescription Feedback explanation shown after the learner checks the order.
   * @ukrainianText true
   */
  explanation?: string;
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

function Order({ items, correct_order, explanation, instruction, isUkrainian: bakedIsUkrainian, sounds, conversation }: OrderProps) {
  const isUkrainian = useBakedActivityIsUkrainian(bakedIsUkrainian);
  const correctSequence = useMemo(() => correct_order.map(i => items[i]), [items, correct_order]);

  const shuffled = useMemo(() => {
    const indexed = items.map((text, i) => ({ text, origIdx: i }));
    const shuffledItems = shuffleNotCorrect(
      indexed.map(x => x.text),
      correctSequence
    );
    return shuffledItems.map((text, i) => ({ id: `line-${i}`, text }));
  }, [items, correctSequence]);

  const [available, setAvailable] = useState(shuffled);
  const [selected, setSelected] = useState<typeof shuffled>([]);
  const [showResult, setShowResult] = useState(false);

  const handleClick = (item: typeof shuffled[0], fromSelected: boolean) => {
    if (showResult) return;
    playSound(sounds?.[item.text]);
    if (fromSelected) {
      setSelected(prev => prev.filter(x => x.id !== item.id));
      setAvailable(prev => [...prev, item]);
    } else {
      setAvailable(prev => prev.filter(x => x.id !== item.id));
      setSelected(prev => [...prev, item]);
    }
  };

  const handleCheck = () => setShowResult(true);

  const handleReset = () => {
    setAvailable(shuffled);
    setSelected([]);
    setShowResult(false);
  };

  const isCorrect = selected.map(s => s.text).join('\n') === correctSequence.join('\n');

  const headerLabel = isUkrainian ? 'Розставте в правильному порядку' : 'Put in the Correct Order';
  const checkLabel = isUkrainian ? 'Перевірити' : 'Check';
  const retryLabel = isUkrainian ? 'Спробувати знову' : 'Try Again';
  const correctMsg = isUkrainian ? '✓ Правильно!' : '✓ Correct!';
  const incorrectMsg = isUkrainian ? '✗ Правильний порядок:' : '✗ Correct order:';
  const englishPlaceholder = bakedIsUkrainian === undefined
    ? 'Click the lines in sequence.'
    : 'Click lines to arrange them in order...';

  const hasExplanation = Boolean(explanation);

  return (
    <div className={styles.activityContainer} data-activity="order">
      <div className={styles.activityHeader}>
        <span className={styles.activityIcon}>📋</span>
        <span>{headerLabel}</span>
        <ActivityHelp activityType="order" isUkrainian={isUkrainian} />
      </div>
      {instruction && (
        <p className={styles.instruction}><strong><Spoken text={instruction} choices={items} /></strong></p>
      )}
      <div className={styles.activityContent}>
        {/* Selected (answer) zone */}
        <div
          data-activity="order-selected"
          className={`${styles.sentenceBuilder} ${showResult ? (isCorrect ? styles.correct : styles.incorrect) : ''}`}
          style={{ minHeight: '80px', flexDirection: 'column', gap: '0.4rem' }}
        >
          {selected.length > 0 ? (
            selected.map((item, idx) => (
              <Choice key={item.id} text={item.text} among={sounds ? [] : items} answered={showResult} isUkrainian={isUkrainian}>
              <button
                className={styles.wordTile}
                style={{ width: '100%', textAlign: 'left', padding: '0.5rem 0.75rem', cursor: showResult ? 'default' : 'pointer' }}
                onClick={() => handleClick(item, true)}
                disabled={showResult}
              >
                {idx + 1}. {item.text}
              </button>
              </Choice>
            ))
          ) : (
            <span className={styles.placeholder}>
              {isUkrainian ? 'Натисніть на рядки, щоб розставити їх у порядку...' : englishPlaceholder}
            </span>
          )}
        </div>

        {/* Available lines */}
        <div data-activity="order-available" className={styles.wordBank} style={{ flexDirection: 'column', gap: '0.4rem' }}>
          {available.map((item) => (
            <button
              key={item.id}
              className={styles.wordTile}
              style={{ width: '100%', textAlign: 'left', padding: '0.5rem 0.75rem', cursor: showResult ? 'default' : 'pointer' }}
              onClick={() => handleClick(item, false)}
              disabled={showResult}
            >
              {item.text}
            </button>
          ))}
        </div>

        <div className={styles.buttonRow}>
          {!showResult ? (
            <button
              className={styles.submitButton}
              onClick={handleCheck}
              disabled={available.length > 0}
            >
              {checkLabel}
            </button>
          ) : (
            <button className={styles.resetButton} onClick={handleReset}>
              {retryLabel}
            </button>
          )}
        </div>

        {showResult && (
          <div
            className={`${styles.feedback} ${isCorrect ? styles.feedbackCorrect : styles.feedbackIncorrect}`}
            data-activity="order-feedback"
            data-correct={isCorrect ? 'true' : 'false'}
            {...(hasExplanation ? { role: 'status' as const, 'aria-live': 'polite' as const } : {})}
          >
            {isCorrect ? correctMsg : (
              <div>
                <p>{incorrectMsg}</p>
                {correctSequence.map((line, i) => (
                  <p key={i}>{i + 1}. {line}</p>
                ))}
              </div>
            )}
            {explanation && (
              <p className={styles.explanation} data-activity="order-explanation"><Spoken text={explanation} /></p>
            )}
            {conversation && isCorrect && <div><WholeConversation {...conversation} isUkrainian={isUkrainian} /></div>}
            {sounds && <AnswerSound sounds={correct_order.map((index) => ({ url: sounds[items[index]], text: items[index] }))} />}
          </div>
        )}
      </div>
    </div>
  );
}

export default withRecordings(Order);
