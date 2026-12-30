import React from 'react';
import styles from './Activities.module.css';
import directStyles from './Direct.module.css';
import SayWord from './SayWord';
import YouTubeVideo from './YouTubeVideo';

interface LetterEntry {
  /**
   * @schemaDescription Picture of the letter written by hand.
   * @ukrainianText false
   */
  handwriting?: string;
  /**
   * @schemaDescription Recording of the key word.
   * @ukrainianText false
   */
  sound?: string;
  /**
   * @schemaDescription YouTube id of a video about the letter; it loads only when it is started.
   * @ukrainianText false
   */
  video?: string;
  /**
   * @schemaDescription Upper value consumed by this component.
   * @ukrainianText true
   */
  upper: string;
  /**
   * @schemaDescription Lower value consumed by this component.
   * @ukrainianText true
   */
  lower: string;
  /**
   * @schemaDescription Name value consumed by this component.
   * @ukrainianText true
   */
  name?: string;
  /**
   * @schemaDescription Emoji value consumed by this component.
   * @ukrainianText false
   */
  emoji?: string;
  /**
   * @schemaDescription Key word value consumed by this component.
   * @ukrainianText true
   */
  key_word?: string;
  /**
   * @schemaDescription Note value consumed by this component.
   * @ukrainianText false
   */
  note?: string;
  /**
   * @schemaDescription Sound type value consumed by this component.
   * @ukrainianText false
   */
  sound_type?: string;
}

interface LetterGridProps {
  /**
   * @schemaDescription Letters value consumed by this component.
   * @ukrainianText true
   */
  letters: LetterEntry[];
  /**
   * @schemaDescription Display title shown above the component.
   * @ukrainianText true
   */
  title?: string;
  /**
   * @schemaDescription Instruction shown to the learner above the activity.
   * @ukrainianText true
   */
  instruction?: string;
}

export default function LetterGrid({ letters, title, instruction }: LetterGridProps) {
  if (!letters || letters.length === 0) return null;

  return (
    <div className={directStyles.letterGridContainer} data-activity="letter-grid">
      {title && <h3 className={directStyles.letterGridTitle}>{title}</h3>}
      {instruction && (
        <p className={styles.instruction}>
          <strong>{instruction}</strong>
        </p>
      )}
      <div className={`${directStyles.letterGrid} ${letters.some((letter) => letter.handwriting) ? directStyles.letterGridRich : ''}`}>
        {letters.map((letter) => (
          <div
            key={letter.upper}
            className={`${directStyles.letterCard} ${
              letter.sound_type === 'vowel'
                ? directStyles.letterCardVowel
                : letter.sound_type === 'special'
                ? directStyles.letterCardSpecial
                : directStyles.letterCardConsonant
            }`}
            data-activity="letter-card"
            data-upper={letter.upper}
            data-sound-type={letter.sound_type || 'consonant'}
          >
            <div className={directStyles.letterCardUpper}>{letter.upper}</div>
            <div className={directStyles.letterCardLower}>{letter.lower}</div>
            {letter.handwriting && <img loading="lazy" src={letter.handwriting} alt={`${letter.upper} ${letter.lower} by hand`} className={directStyles.letterCardHand} />}
            {letter.emoji && <div className={directStyles.letterCardEmoji}>{letter.emoji}</div>}
            {letter.key_word && (
              <div className={directStyles.letterCardWord}>
                {letter.sound ? <SayWord url={letter.sound} text={letter.key_word} /> : letter.key_word}
              </div>
            )}
            {letter.note && (
              <div className={directStyles.letterCardNote}>{letter.note}</div>
            )}
            {letter.video && <YouTubeVideo id={letter.video} label={`the letter ${letter.upper}`} onClickOnly />}
          </div>
        ))}
      </div>
    </div>
  );
}
