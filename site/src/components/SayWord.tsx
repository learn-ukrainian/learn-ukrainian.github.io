import { useEffect, useRef, useState } from 'react';
import { getPageClipPlayer, type ClipPlaybackState } from '../lib/audio/clip-playback';
import { playSound } from './playSound';
import styles from './SayWord.module.css';
import { ukrainianLang } from './utils';

export { playSound };

/** One recording. Exercises play it after an answer; exercises by ear also play it before. */
export interface ItemSound {
  /** Address of the recording. */
  url: string;
  /** The Ukrainian word or phrase that is heard. */
  text: string;
}

export interface SayWordProps {
  /**
   * @schemaDescription Address of the recording.
   * @ukrainianText false
   */
  url: string;
  /**
   * @schemaDescription The word or phrase on the button; leave it out when the learner must not see it yet.
   * @ukrainianText true
   */
  text?: string;
  /**
   * @schemaDescription Part of the text to show in colour, such as the vowel a row is about.
   * @ukrainianText true
   */
  mark?: string;
  /**
   * @schemaDescription Spoken label for a button without text, in English.
   * @ukrainianText false
   */
  label?: string;
  /**
   * @schemaDescription A small button inside a text or beside a choice of an answer.
   * @ukrainianText false
   */
  inline?: boolean;
  /**
   * @schemaDescription Prints the text in italics, for a word that shows the shapes of italic letters.
   * @ukrainianText false
   */
  italic?: boolean;
  /**
   * @schemaDescription Prints the text in the room of its button, without a button that would give the answer away.
   * @ukrainianText false
   */
  waiting?: boolean;
  /**
   * @schemaDescription UI language flag for Ukrainian accessible labels.
   * @ukrainianText false
   */
  isUkrainian?: boolean;
}

/**
 * A word that is its own play button. Without hydration it is plain HTML:
 * the page's script then plays every `[data-say]` button.
 */
export default function SayWord({ url, text, mark, label, inline, italic, waiting, isUkrainian }: SayWordProps) {
  const [state, setState] = useState<ClipPlaybackState>('idle');
  const at = text && mark ? text.indexOf(mark) : -1;
  // The mark of a small button comes from lesson.css, so a sentence with buttons still reads as its own text.
  const content = (
    <>
      <span className={styles.icon} aria-hidden="true">{inline ? null : '▶'}</span>
      {text && (
        <span className={styles.text} lang={ukrainianLang(text)}>
          {italic ? <i>{text}</i> : at < 0 ? text : <>{text.slice(0, at)}<b>{mark}</b>{text.slice(at + mark!.length)}</>}
        </span>
      )}
    </>
  );
  if (waiting) return <span className={styles.say} data-inline="" data-waiting="">{content}</span>;
  return (
    <button
      type="button"
      className={styles.say}
      data-say={url}
      data-state={state}
      data-inline={inline ? '' : undefined}
      aria-label={text ? undefined : (isUkrainian ? `Послухати ${label ?? 'запис'}` : `Play ${label ?? 'the recording'}`)}
      onClick={() => { playSound(url, setState); }}
    >
      {content}
    </button>
  );
}

export interface WholeConversationProps extends ItemSound {
  isUkrainian?: boolean;
}

/** One recording of a whole conversation. A second press stops it, and so does any other recording on the page. */
export function WholeConversation({ url, isUkrainian }: WholeConversationProps) {
  const [state, setState] = useState<ClipPlaybackState>('idle');
  const started = useRef<number | null>(null);
  /** Stops this recording, never one that another button has started since. */
  const stop = () => { if (started.current !== null) getPageClipPlayer().stop(started.current); };
  useEffect(() => stop, []);
  return (
    <button
      type="button"
      className={styles.say}
      data-say={url}
      data-whole=""
      data-state={state}
      aria-pressed={state === 'playing'}
      onClick={() => {
        if (state === 'playing') stop();
        else started.current = playSound(url, setState);
      }}
    >
      <span className={styles.icon} aria-hidden="true" />
      <span className={styles.text}>{isUkrainian ? 'Послухати діалог' : 'Play the conversation'}</span>
    </button>
  );
}

/**
 * Shown with the feedback: the first recording plays at once, and each one can be heard again. `shown` names the
 * recordings that already have a button in the text of the feedback.
 */
export function AnswerSound({ sounds, shown = [] }: { sounds?: ItemSound | ItemSound[]; shown?: string[] }) {
  const all = sounds ? [sounds].flat() : [];
  const list = all.filter(({ url }) => !shown.includes(url));
  const first = useRef(all[0]?.url);
  useEffect(() => { playSound(first.current); }, []);
  return <WordRow sounds={list} />;
}

/** Recordings side by side; nothing plays before the learner taps one. */
export function WordRow({ sounds }: { sounds: ItemSound[] }) {
  if (!sounds.length) return null;
  return (
    <div className={styles.answer} data-activity="answer-sound">
      {sounds.map(({ url, text }) => <SayWord key={url} url={url} text={text} />)}
    </div>
  );
}
