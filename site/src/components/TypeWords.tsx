import { useId, useRef, useState } from 'react';
import activity from './Activities.module.css';
import { stripStress } from './graphemes';
import { Spoken, withRecordings } from './Spoken';
import SayWord, { AnswerSound, playSound, type ItemSound } from './SayWord';
import styles from './Writing.module.css';

export interface TypeWordsItem {
  /**
   * @schemaDescription Recording to listen to before answering; it plays again after the answer.
   * @ukrainianText false
   */
  sound?: ItemSound;
  /**
   * @schemaDescription What to type, given in English.
   * @ukrainianText false
   */
  prompt: string;
  /**
   * @schemaDescription Every answer that counts as right; the first one is shown on request.
   * @ukrainianText true
   */
  answers: string[];
  /**
   * @schemaDescription Optional picture beside the prompt.
   * @ukrainianText false
   */
  image?: { src: string; alt: string };
}

export interface TypeWordsProps {
  /**
   * @schemaDescription Words or sentences to type, shown one at a time.
   * @ukrainianText true
   */
  items: TypeWordsItem[];
  /**
   * @schemaDescription Rows of the on-page keyboard, holding only letters already taught.
   * @ukrainianText true
   */
  rows: string[][];
  /**
   * @schemaDescription Instruction shown to the learner above the exercise.
   * @ukrainianText false
   */
  instruction?: string;
}

/** Small letters, single spaces, and no mark at the end of the sentence. */
const clean = (text: string) =>
  stripStress(text).toLowerCase().replace(/\s+/g, ' ').trim().replace(/ ?[.?!…]+$/, '');

/** True when the text ends as a question. */
const asks = (text: string) => /\?[\s.?!…]*$/.test(text);

/** Names the first letter to look at, measured against the closest right answer. */
export function typingReply(value: string, answers: string[]): string {
  const typed = clean(value);
  if (!typed) return 'Type your answer first.';
  if (/[a-z]/.test(typed)) return 'Those are English letters. The Ukrainian keys are below.';
  if (/[.,:;?!…]/.test(typed)) return 'There’s a punctuation mark inside your answer.';
  const firstMiss = (answer: string) => {
    const index = [...answer].findIndex((char, i) => char !== typed[i]);
    return index < 0 ? answer.length : index;
  };
  const best = answers.map(clean).sort((a, b) => firstMiss(b) - firstMiss(a))[0];
  if (best === typed) {
    const question = answers.some((answer) => clean(answer) === typed && asks(answer));
    if (asks(value) === question) return '';
    return question
      ? 'The letters are right. You are asking here, so end with a question mark.'
      : 'The spelling is right, but here you are telling someone something. Leave off the question mark.';
  }
  if (answers.some((answer) => clean(answer).split(' ').slice(1).includes(typed))) {
    return 'That word is right. Now type the whole sentence.';
  }
  const miss = firstMiss(best);
  if (miss >= best.length) return 'There’s something extra at the end.';
  if (miss >= typed.length) return 'Something is missing at the end.';
  return best[miss] === ' '
    ? 'Almost. Put a space between the two words.'
    : `Not yet. Look at letter ${[...best.slice(0, miss)].filter((char) => char !== ' ').length + 1}.`;
}

/** Typing with a small keyboard that has only the letters taught so far. */
function TypeWords({ items, rows, instruction }: TypeWordsProps) {
  const [index, setIndex] = useState(0);
  const [value, setValue] = useState('');
  const [reply, setReply] = useState('');
  const [right, setRight] = useState(false);
  const [ownKeyboard, setOwnKeyboard] = useState(false);
  const field = useRef<HTMLInputElement>(null);
  const promptId = useId();
  const item = items[index];
  const last = index === items.length - 1;

  const write = (next: string) => {
    if (right) return;
    setValue(next);
    setReply('');
  };
  const check = () => {
    const problem = typingReply(value, item.answers);
    setRight(!problem);
    setReply(problem || 'Right!');
    if (problem) playSound(item.sound?.url);
  };
  const go = (next: number) => {
    setIndex(next);
    setValue('');
    setReply('');
    setRight(false);
    field.current?.focus();
  };

  return (
    <div className={activity.activityContainer} data-activity="type-words">
      <div className={activity.activityHeader}>
        <span className={activity.activityIcon}>⌨️</span>
        <span>Type</span>
      </div>
      {instruction && <p className={activity.instruction}><strong><Spoken text={instruction} choices={items.flatMap(({ answers }) => answers)} /></strong></p>}
      <form onSubmit={(event) => { event.preventDefault(); if (!right) check(); else if (!last) go(index + 1); }}>
        <p className={styles.count}>{index + 1} of {items.length}</p>
        <label className={styles.prompt}>
          {item.image && <img src={item.image.src} alt={item.image.alt} />}
          <span id={promptId}>{item.prompt}</span>
        </label>
        {item.sound && <SayWord key={item.sound.url} url={item.sound.url} label="the word" />}
        <input
          ref={field}
          className={styles.field}
          lang="uk"
          aria-labelledby={promptId}
          value={value}
          readOnly={right}
          inputMode={ownKeyboard ? 'text' : 'none'}
          autoComplete="off"
          autoCapitalize="none"
          spellCheck={false}
          onChange={(event) => write(event.target.value)}
        />
        <div className={styles.keys} role="group" aria-label="Ukrainian keyboard">
          {rows.map((row) => (
            <div key={row.join('')} lang="uk">
              {row.map((key) => <button key={key} type="button" onClick={() => write(value + key)}>{key}</button>)}
            </div>
          ))}
          <div>
            <button type="button" onClick={() => write(`${value} `)}>Space</button>
            <button type="button" onClick={() => write(value.slice(0, -1))}>Delete</button>
          </div>
        </div>
        <p role="status" className={`${styles.reply} ${right ? styles.right : styles.wrong}`} data-correct={reply ? right : undefined}>
          {reply}
        </p>
        {right && <AnswerSound sounds={item.sound} />}
        <div className={styles.tools}>
          {!(right && last) && <button type="submit" className={styles.main}>{right ? 'Next' : 'Check'}</button>}
          {!right && reply && (
            <button type="button" onClick={() => { write(item.answers[0]); field.current?.focus(); }}>Show me</button>
          )}
          {last && right && <button type="button" onClick={() => go(0)}>Start again</button>}
          <button type="button" aria-pressed={ownKeyboard} onClick={() => { setOwnKeyboard(!ownKeyboard); field.current?.focus(); }}>
            Use my own keyboard
          </button>
        </div>
      </form>
    </div>
  );
}

export default withRecordings(TypeWords);
