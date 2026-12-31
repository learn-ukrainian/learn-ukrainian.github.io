import { createContext, useContext, useRef, useState, useEffect, type ReactNode } from 'react';
import { type Clip } from './source';

type Player = {
  files: Record<string, string>;
  active?: string;
  message?: string;
  stop: () => void;
  play: (clips: Clip[], gap?: number, ended?: () => void) => void;
};
const Speech = createContext<Player | null>(null);
export const usePlayer = () => useContext(Speech)!;

export function Recordings({ files, children }: { files: Player['files']; children: ReactNode }) {
  const [active, setActive] = useState<string>();
  const [message, notify] = useState<string>();
  const audio = useRef<HTMLAudioElement>(null);
  const generation = useRef(0);
  function stop() {
    ++generation.current;
    audio.current?.pause();
    setActive(undefined);
    notify(undefined);
  }
  useEffect(() => stop, []);
  function play(clips: Clip[], gap = 0, ended?: () => void) {
    stop();
    const turn = generation.current;
    function next(index: number) {
      if (generation.current !== turn) return;
      const clip = clips[index];
      if (!clip || !files[clip.id]) {
        setActive(undefined);
        if (!clip) ended?.();
        else notify('This recording is still being made');
        return;
      }
      const node = new Audio(files[clip.id]);
      audio.current = node;
      setActive(clip.id);
      const fail = () => {
        if (turn === generation.current) {
          setActive(undefined);
          notify('Playback unavailable');
        }
      };
      node.onerror = fail;
      node.onended = () => {
        if (turn !== generation.current) return;
        setActive(undefined);
        if (gap && index + 1 < clips.length) window.setTimeout(() => next(index + 1), gap);
        else next(index + 1);
      };
      node.play().catch(fail);
    }
    next(0);
  }
  return <Speech value={{ files, active, message, stop, play }}>{children}</Speech>;
}

export function Play({
  clip,
  children,
  inline = false,
  onHeard,
  sequence,
  label,
}: {
  clip: Clip;
  children?: ReactNode;
  inline?: boolean;
  onHeard?: () => void;
  sequence?: Clip[];
  label?: string;
}) {
  const { play, active, files } = usePlayer();
  const ready = !!files[clip.id];
  const playing = active === clip.id;
  const name = label ?? (!children ? 'Listen' : undefined);
  if (inline && !ready) return <b>{children}</b>;
  return (
    <button
      type="button"
      className={inline ? 'word' : 'listen'}
      aria-label={name}
      data-playing={playing || undefined}
      data-pending={!ready || undefined}
      title={ready ? clip.voice : 'This recording is still being made'}
      onClick={() => play(sequence ?? [clip], 0, onHeard)}
    >
      {!inline && (
        <span className="triangle" data-ui="" aria-hidden="true">
          ▶
        </span>
      )}
      {children}
    </button>
  );
}
