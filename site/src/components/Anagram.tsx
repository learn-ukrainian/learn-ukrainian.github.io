import React, { useState, useMemo } from 'react';
import { useBakedActivityIsUkrainian } from '../lib/i18n/useChromeLocale';
import styles from './Activities.module.css';
import ActivityHelp from './ActivityHelp';
import { pickChipColor } from './chipColors';
import { shuffleNotCorrect } from './utils';
import { FeedbackSound, Spoken, withRecordings } from './Spoken';
import SayWord, { type ItemSound } from './SayWord';
import { stripStress, toGraphemes } from './graphemes';

interface AnagramQuestionProps {
  /**
   * @schemaDescription Recording to listen to before answering; it plays again after the answer.
   * @ukrainianText false
   */
  sound?: ItemSound;
  /**
   * @schemaDescription Scrambled value consumed by this component.
   * @ukrainianText true
   */
  scrambled: string;
  /**
   * @schemaDescription Correct answer used for validation and feedback.
   * @ukrainianText true
   */
  answer: string;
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
  /**
   * @schemaDescription UI language flag for Ukrainian labels and feedback.
   * @ukrainianText false
   */
  isUkrainian?: boolean;
}

export function AnagramQuestion({ scrambled, answer, hint, explanation, sound, isUkrainian }: AnagramQuestionProps) {
  // Parse scrambled letters (space-separated) and shuffle so they're never in correct order
  const letters = useMemo(() => {
    const rawLetters = scrambled.split(' ').filter(l => l.trim());
    // Tiles carry no stress marks; compare their order with the unstressed answer.
    const correctOrder = toGraphemes(stripStress(answer));

    // Shuffle ensuring letters are NOT in the correct answer order
    const shuffled = shuffleNotCorrect(rawLetters, correctOrder);

    return shuffled.map((letter, idx) => ({
      id: `letter-${idx}`,
      char: letter,
      color: pickChipColor(letter.toLowerCase(), idx)
    }));
  }, [scrambled, answer]);

  const [availableLetters, setAvailableLetters] = useState(letters);
  const [selectedLetters, setSelectedLetters] = useState<typeof letters>([]);
  const [showResult, setShowResult] = useState(false);
  const [draggedLetter, setDraggedLetter] = useState<string | null>(null);

  const handleLetterClick = (letter: typeof letters[0], fromSelected: boolean) => {
    if (showResult) return;

    if (fromSelected) {
      // Move back to available
      setSelectedLetters(prev => prev.filter(l => l.id !== letter.id));
      setAvailableLetters(prev => [...prev, letter]);
    } else {
      // Move to selected
      setAvailableLetters(prev => prev.filter(l => l.id !== letter.id));
      setSelectedLetters(prev => [...prev, letter]);
    }
  };

  const handleDragStart = (e: React.DragEvent, letterId: string) => {
    setDraggedLetter(letterId);
    e.dataTransfer.effectAllowed = 'move';
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
  };

  const handleDropOnAnswer = (e: React.DragEvent) => {
    e.preventDefault();
    if (!draggedLetter || showResult) return;

    const letter = availableLetters.find(l => l.id === draggedLetter);
    if (letter) {
      setAvailableLetters(prev => prev.filter(l => l.id !== draggedLetter));
      setSelectedLetters(prev => [...prev, letter]);
    }
    setDraggedLetter(null);
  };

  const handleDropOnBank = (e: React.DragEvent) => {
    e.preventDefault();
    if (!draggedLetter || showResult) return;

    const letter = selectedLetters.find(l => l.id === draggedLetter);
    if (letter) {
      setSelectedLetters(prev => prev.filter(l => l.id !== draggedLetter));
      setAvailableLetters(prev => [...prev, letter]);
    }
    setDraggedLetter(null);
  };

  const handleCheck = () => {
    setShowResult(true);
  };

  const handleReset = () => {
    setAvailableLetters(letters);
    setSelectedLetters([]);
    setShowResult(false);
  };

  const userAnswer = selectedLetters.map(l => l.char).join('');
  // The answer may carry stress marks (Приві́т) that no tile has.
  const isCorrect = stripStress(userAnswer).toLowerCase() === stripStress(answer).toLowerCase();

  const placeholderLabel = isUkrainian ? 'Перетягніть літери сюди, щоб скласти слово...' : 'Drag letters here to form the word...';
  const checkBtnLabel = isUkrainian ? 'Перевірити' : 'Check Answer';
  const retryBtnLabel = isUkrainian ? 'Спробувати знову' : 'Try Again';
  const correctLabel = isUkrainian ? '✓ Правильно!' : '✓ Correct!';
  const incorrectLabel = isUkrainian ? '✗ Неправильно. Відповідь:' : '✗ The answer is:';

  return (
    <div className={styles.anagramQuestion} data-activity="anagram-question">
      {sound && <SayWord url={sound.url} label="the word" />}
      {hint && <p className={styles.hint}>💡 <Spoken text={hint} choices={[answer]} answered={showResult} /></p>}
      {/* Answer Zone */}
      <div
        className={`${styles.answerZone} ${showResult ? (isCorrect ? styles.correct : styles.incorrect) : ''}`}
        data-activity="answer-zone"
        onDragOver={handleDragOver}
        onDrop={handleDropOnAnswer}
      >
        {selectedLetters.length > 0 ? (
          selectedLetters.map((letter) => (
            <button
              key={letter.id}
              className={styles.letterTile}
              style={{
                backgroundColor: letter.color,
                color: 'white',
                cursor: showResult ? 'default' : 'grab'
              }}
              draggable={!showResult}
              onDragStart={(e) => handleDragStart(e, letter.id)}
              onDragEnd={() => setDraggedLetter(null)}
              onClick={() => handleLetterClick(letter, true)}
              disabled={showResult}
            >
              {letter.char}
            </button>
          ))
        ) : (
          <span className={styles.placeholder}>{placeholderLabel}</span>
        )}
      </div>

      {/* Letter Bank */}
      <div
        className={styles.letterBank}
        data-activity="letter-bank"
        onDragOver={handleDragOver}
        onDrop={handleDropOnBank}
      >
        {availableLetters.map((letter) => (
          <button
            key={letter.id}
            className={styles.letterTile}
            style={{
              backgroundColor: letter.color,
              color: 'white',
              cursor: showResult ? 'default' : 'grab'
            }}
            draggable={!showResult}
            onDragStart={(e) => handleDragStart(e, letter.id)}
            onDragEnd={() => setDraggedLetter(null)}
            onClick={() => handleLetterClick(letter, false)}
            disabled={showResult}
          >
            {letter.char}
          </button>
        ))}
      </div>

      <div className={styles.buttonRow}>
        {!showResult ? (
          <button
            className={styles.submitButton}
            onClick={handleCheck}
            disabled={availableLetters.length > 0}
          >
            {checkBtnLabel}
          </button>
        ) : (
          <button className={styles.resetButton} onClick={handleReset}>
            {retryBtnLabel}
          </button>
        )}
      </div>

      {showResult && (
        <div
          className={`${styles.feedback} ${isCorrect ? styles.feedbackCorrect : styles.feedbackIncorrect}`}
          data-activity="feedback"
          data-correct={isCorrect ? 'true' : 'false'}
        >
          {isCorrect ? correctLabel : <Spoken text={`${incorrectLabel} ${answer}`} />}
          {explanation && <p className={styles.explanation} data-activity="explanation"><Spoken text={explanation} /></p>}
          <FeedbackSound sounds={sound} above={[!isCorrect && `${incorrectLabel} ${answer}`, explanation]} />
        </div>
      )}
    </div>
  );
}

interface AnagramItem {
  /**
   * @schemaDescription Recording to listen to before answering; it plays again after the answer.
   * @ukrainianText false
   */
  sound?: ItemSound;
  /**
   * @schemaDescription Scrambled value consumed by this component.
   * @ukrainianText true
   */
  scrambled: string;
  /**
   * @schemaDescription Correct answer used for validation and feedback.
   * @ukrainianText true
   */
  answer: string;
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

interface AnagramProps {
  /**
   * @schemaDescription Array of activity items rendered by the component.
   * @ukrainianText true
   */
  items?: AnagramItem[];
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

function Anagram({ items, instruction, children, isUkrainian: bakedIsUkrainian }: AnagramProps) {
  const isUkrainian = useBakedActivityIsUkrainian(bakedIsUkrainian);
  const headerLabel = isUkrainian ? 'Переставте літери' : 'Unscramble the Letters';

  return (
    <div className={styles.activityContainer}>
      <div className={styles.activityHeader}>
        <span className={styles.activityIcon}>🔤</span>
        <span>{headerLabel}</span>
        <ActivityHelp activityType="anagram" isUkrainian={isUkrainian} />
      </div>
      {instruction && (
        <p className={styles.instruction}><strong><Spoken text={instruction} choices={items?.map(({ answer }) => answer)} /></strong></p>
      )}
      <div className={styles.activityContent}>
        {items ? items.map((item, index) => (
          <AnagramQuestion
            key={index}
            scrambled={item.scrambled}
            answer={item.answer}
            hint={item.hint}
            explanation={item.explanation}
            sound={item.sound}
            isUkrainian={isUkrainian}
          />
        )) : children}
      </div>
    </div>
  );
}

export default withRecordings(Anagram);
