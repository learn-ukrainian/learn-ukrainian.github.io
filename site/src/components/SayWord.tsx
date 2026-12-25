import { useEffect, useRef, useState } from 'react';
import { getPageClipPlayer, type ClipPlaybackState } from '../lib/audio/clip-playback';
import styles from './SayWord.module.css';
import { ukrainianLang } from './utils';

/** One recording. Exercises play it after an answer; exercises by ear also play it before. */
export interface ItemSound {
  /** Address of the recording. */
  url: string;
  /** The Ukrainian word or phrase that is heard. */
  text: string;
}

/** Plays one recording through the page's shared player, so only one voice speaks at a time. */
export function playSound(url: string | undefined, onChange: (state: ClipPlaybackState) => void = () => {}): number | null {
  if (!url) return null;
  const result = getPageClipPlayer().play({ url }, { onStateChange: onChange });
  if (!result.ok) onChange('error');
  return result.ok ? result.token : null;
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
}

/**
 * A word that is its own play button. Without hydration it is plain HTML:
 * the page's script then plays every `[data-say]` button.
 */
export default function SayWord({ url, text, mark, label }: SayWordProps) {
  const [state, setState] = useState<ClipPlaybackState>('idle');
  const at = text && mark ? text.indexOf(mark) : -1;
  return (
    <button
      type="button"
      className={styles.say}
      data-say={url}
      data-state={state}
      aria-label={text ? undefined : `Play ${label ?? 'the recording'}`}
      onClick={() => { playSound(url, setState); }}
    >
      <span className={styles.icon} aria-hidden="true">▶</span>
      {text && (
        <span className={styles.text} lang={ukrainianLang(text)}>
          {at < 0 ? text : <>{text.slice(0, at)}<b>{mark}</b>{text.slice(at + mark!.length)}</>}
        </span>
      )}
    </button>
  );
}

/** Shown with the feedback: the first recording plays at once, and each one can be heard again. */
export function AnswerSound({ sounds }: { sounds?: ItemSound | ItemSound[] }) {
  const list = sounds ? [sounds].flat() : [];
  const first = useRef(list[0]?.url);
  useEffect(() => { playSound(first.current); }, []);
  if (!list.length) return null;
  return (
    <div className={styles.answer} data-activity="answer-sound">
      {list.map(({ url, text }) => <SayWord key={url} url={url} text={text} />)}
    </div>
  );
}
