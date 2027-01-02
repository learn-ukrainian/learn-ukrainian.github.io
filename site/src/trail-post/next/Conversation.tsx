import { useEffect, useRef, useState, type ReactNode } from 'react';
import { lines, cues } from './source';
import { Text, Line, Picture, Hand } from './Reading';
import { usePlayer, Play } from './Speech';
import { useStep } from './place';

export function Opening({ n }: { n: number }) {
  const [heard, set] = useStep(n);
  return (
    <div className="opening">
      <Line n={n} text={lines[n].split(' [')[0]} onHeard={() => set(1)} />
      <Picture n={n} hidden={!heard} />
    </div>
  );
}

export function Pause() {
  const [step, set] = useStep(70);
  const player = usePlayer();
  const timer = useRef<number>(undefined);
  useEffect(() => () => window.clearTimeout(timer.current), []);
  function heard() {
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => set(1), 3000);
  }
  return (
    <div className="exchange">
      <Line n={68} onHeard={heard} />
      <Line n={69} />
      {step > 0 && (
        <div className="choices">
          <button onClick={() => set(2)}>I said it{step === 2 ? ' ✓' : ''}</button>
          <button onClick={() => player.play(cues[68], 0, heard)}>Let me hear it again</button>
        </div>
      )}
    </div>
  );
}

export function Reveal({
  n,
  children,
  play,
  line,
  hint,
  label,
}: {
  n: number;
  children?: ReactNode;
  play?: number;
  line?: number;
  hint?: ReactNode;
  label?: string;
}) {
  const [open, set] = useStep(n);
  const player = usePlayer();
  const button = label ?? lines[n].match(/\*([^*]+)\*/)?.[1];
  return (
    <div className="reveal">
      {n === 204 && <Picture n={n} />}
      <button
        className="action"
        aria-expanded={children ? !!open : undefined}
        onClick={() => {
          if (play) player.play(cues[play]);
          set(1);
        }}
      >
        {line ? <Text n={line} silent /> : button}
        {open ? ' ✓' : ''}
      </button>
      {hint}
      {open > 0 && <div aria-live="polite">{children}</div>}
    </div>
  );
}

export function PictureAnswer({ n }: { n: number }) {
  const [open, set] = useStep(n);
  const { play } = usePlayer();
  return (
    <div className="exchange">
      <button
        className="scene"
        aria-expanded={!!open}
        onClick={() => {
          set(1);
          play(cues[n + 1]);
        }}
      >
        <span data-line={n}>{lines[n].slice(0, 2)}</span> <Picture n={n} />
      </button>
      {open > 0 && <Line n={n + 1} />}
    </div>
  );
}

export function Guided() {
  const [step, set] = useStep(363);
  return (
    <div className="exchange">
      {[364, 366, 368].map(
        (n, i) =>
          step >= i && (
            <div key={n}>
              <Line n={n - 1} text={lines[n - 1].split(' [')[0]} />
              <Hint n={n} />
              <button className="action" onClick={() => set(Math.max(step, i + 1))}>
                I said it{step > i ? ' ✓' : ''}
              </button>
            </div>
          ),
      )}
      {step === 3 && <button onClick={() => set(0)}>Start again</button>}
    </div>
  );
}

function Hint({ n }: { n: number }) {
  const [more, set] = useState(false);
  const { play, files } = usePlayer();
  const [first, ...rest] = cues[n];
  const clips = more ? rest : [first];
  return (
    <div className="hint">
      <button
        data-pending={clips.some((c) => !files[c.id]) || undefined}
        onClick={() => {
          play(clips, n === 366 ? 2500 : 0);
          set(!more);
        }}
      >
        You ·{' '}
        <span className="triangle" aria-hidden="true">
          ▶
        </span>
        {more ? 'Full line' : 'First word'}
      </button>
    </div>
  );
}

export function Lift({ children }: { children: ReactNode }) {
  const [step, set] = useStep(376);
  const { play, stop } = usePlayer();
  const replies = [379, 381, 383, 386];
  const last = cues[replies[step - 1]]?.[0];
  return (
    <div className="exchange">
      <Picture n={374} />
      {step < 5 ? (
        <>
          <button
            className="action"
            onClick={() => {
              if (step < 4) play(cues[replies[step]]);
              else stop();
              set(step + 1);
            }}
          >
            I said it
          </button>
          <div role="status">
            {last && (
              <>
                <p>
                  Maksym · {step} / 4 <Play clip={last} label="Repeat his line" />
                </p>
                <button onClick={() => play([last])}>
                  <span lang="uk">{lines[376].split('**')[1]}</span> · Repeat
                </button>
              </>
            )}
          </div>
        </>
      ) : (
        children
      )}
      {step > 0 && (
        <button
          className="quiet"
          onClick={() => {
            stop();
            set(0);
          }}
        >
          Start again
        </button>
      )}
    </div>
  );
}

export function Recall() {
  const { play } = usePlayer();
  return (
    <div className="pairs">
      {cues[663].map((clip, i) => (
        <button key={i} onClick={() => play([clip])}>
          <Picture n={663} which={(['mum', 'dad', 'here', 'nod'] as const)[i]} />
        </button>
      ))}
    </div>
  );
}

export function Dictation() {
  return (
    <Reveal n={952}>
      <span data-line={952}>
        <Hand text={lines[952].split('*')[3]} />
      </span>
      <Line n={954} />
    </Reveal>
  );
}
