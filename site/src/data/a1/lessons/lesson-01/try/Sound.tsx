import { useState, type ReactNode } from 'react';
import { parseProse } from '../../../../../trail-post/lesson/lesson';
import styles from '../../../../../components/SayWord.module.css';
import { clips } from './clips';

export function Text({ children }: { children: string }) {
  return parseProse(children).map((token, i) => {
    if (token.type === 'uk') return <strong lang="uk" key={i}>{token.text}</strong>;
    if (token.type === 'em') return <em key={i}>{token.text}</em>;
    if (token.type === 'text') return token.text;
    throw new Error('Unexpected link or recording in offline prose');
  });
}

// Keep Olena’s introduction in the original take, between the two silent gaps.
const introduction = 'Мене́ зва́ти Оле́на.';
const olena = 'До́брий день! Мене́ зва́ти Оле́на. Як вас зва́ти?';
const source = (line: string) => clips[line === introduction ? olena : line];
declare const __OFFLINE_AUDIO__: Record<string, string>;
let stop: (() => void) | undefined;

interface Playback {
  time?: (seconds: number) => void;
  done?: () => void;
  fail?: () => void;
}

/** One voice at a time, including the replays on answering. Timings follow the media clock. */
export function play(line: string, { time, done, fail }: Playback = {}) {
  stop?.();
  const excerpt = line === introduction;
  const url = source(line);
  const audio = new Audio(typeof __OFFLINE_AUDIO__ === 'undefined' ? url : __OFFLINE_AUDIO__[url]);
  if (excerpt) audio.currentTime = 1.12;
  let frame = 0;
  const cancel = () => {
    if (stop !== cancel) return;
    stop = undefined;
    cancelAnimationFrame(frame);
    audio.pause();
    time?.(-1);
  };
  stop = cancel;
  const finish = () => {
    if (stop !== cancel) return;
    cancel();
    done?.();
  };
  const tick = () => {
    if (stop !== cancel) return;
    if (excerpt && audio.currentTime >= 2.94) return finish();
    time?.(audio.currentTime);
    frame = requestAnimationFrame(tick);
  };
  audio.onended = finish;
  audio.play().then(tick).catch(() => {
    if (stop !== cancel) return;
    cancel();
    fail?.();
  });
}

interface SoundProps extends Playback {
  line: string;
  label?: string;
  children?: ReactNode;
}

export function Sound({ line, label, children, time, done }: SoundProps) {
  const [playing, setPlaying] = useState(false);
  const [failed, setFailed] = useState(false);
  if (failed || !source(line)) {
    return <span>{children} <small>recording to come</small></span>;
  }
  return <button type="button" className={styles.say} data-say={source(line)} aria-label={label}
    data-state={playing ? 'playing' : 'idle'} onClick={() => play(line, {
      time: seconds => { setPlaying(seconds >= 0); time?.(seconds); },
      done, fail: () => setFailed(true),
    })}>
    <span className={styles.icon} aria-hidden="true">▶</span>
    <span lang={children ? undefined : "uk"}>{children ?? line}</span>
  </button>;
}
