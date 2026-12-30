import { useMemo, useState } from 'react';
import styles from './Activities.module.css';
import { stripStress } from './graphemes';
import PracticeStress from './PracticeStress';
import { Spoken, withRecordings } from './Spoken';
import SayWord, { AnswerSound, type ItemSound } from './SayWord';

const VOWELS = /[аеєиіїоуюя]/i;
const PLACES = ['first', 'second', 'third', 'fourth', 'fifth'];

export interface StressWordsProps {
  /**
   * @schemaDescription Words with their stress mark and recording; the mark is hidden until the answer.
   * @ukrainianText true
   */
  sounds: ItemSound[];
  /**
   * @schemaDescription Instruction shown to the learner above the exercise.
   * @ukrainianText false
   */
  instruction?: string;
}

/** Runs the site's stress exercise through a list of recorded words. */
function StressWords({ sounds, instruction }: StressWordsProps) {
  const [index, setIndex] = useState(0);
  const [picked, setPicked] = useState<number | null>(null);
  const sound = sounds[index];
  const item = useMemo(() => {
    const unstressed = stripStress(sound.text);
    return {
      stressed: sound.text,
      unstressed,
      stressIndex: sound.text.indexOf('\u0301') - 1,
      nuclei: [...unstressed].flatMap((char, position) => (VOWELS.test(char) ? [{ index: position, label: char }] : [])),
    };
  }, [sound]);
  const place = PLACES[item.nuclei.findIndex((nucleus) => nucleus.index === item.stressIndex)];
  const answered = picked !== null;
  const right = picked === item.stressIndex;
  const last = index === sounds.length - 1;

  return (
    <div className={styles.activityContainer} data-activity="stress-words">
      <div className={styles.activityHeader}>
        <span className={styles.activityIcon}>🎵</span>
        <span>Stressed vowels</span>
      </div>
      {instruction && <p className={styles.instruction}><strong><Spoken text={instruction} choices={sounds.map(({ text }) => text)} /></strong></p>}
      <p>{index + 1} / {sounds.length}</p>
      <SayWord key={sound.url} url={sound.url} label="the word" />
      <PracticeStress item={item} selectedPosition={picked} answerLocked={answered} onSelect={setPicked} />
      {answered && (
        <>
          <div role="status" data-activity="stress-feedback" className={`${styles.feedback} ${right ? styles.feedbackCorrect : styles.feedbackIncorrect}`} data-correct={right}>
            {right ? '✓ Correct!' : '✗ Not quite.'} The {place} vowel is stressed.
            <AnswerSound sounds={sound} />
          </div>
          <button type="button" className={styles.submitButton} onClick={() => { setIndex(last ? 0 : index + 1); setPicked(null); }}>
            {last ? 'Start again' : 'Next →'}
          </button>
        </>
      )}
    </div>
  );
}

export default withRecordings(StressWords);
