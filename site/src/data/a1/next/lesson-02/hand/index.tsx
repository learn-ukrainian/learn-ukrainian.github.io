import { useEffect, useMemo, useRef, useState, type ComponentProps, type ReactNode } from 'react';
import { LetterCard as EarlierCard } from '../../lesson-01/hand';
import styles from '../../lesson-01/hand/hand.module.css';
import { layout } from './strokes';

export { WritingLines } from '../../lesson-01/hand';

type Model = ReturnType<typeof layout>;
const lineHeight = 108;

// Keep even a full sentence legible on a phone. Break only at a space,
// where the pen would be in the air anyway.
function page(text: string, single = text.length === 1) {
  const words = text.trim().split(/\s+/);
  const rows: Model[] = [];
  let line = words[0];
  for (const word of words.slice(1)) {
    const next = line + ' ' + word;
    if (layout(next).width > 280) {
      rows.push(layout(line));
      line = word;
    } else {
      line = next;
    }
  }
  rows.push(layout(line));
  const width = Math.max(...rows.map(row => row.width));
  const left = single ? (width - 115) / 2 - 12 : -12;
  const height = 131 + (rows.length - 1) * lineHeight;
  const viewBox = [left, -33, single ? 115 : width, height].join(' ');
  return { rows, width, height, viewBox };
}

type Page = ReturnType<typeof page>;

function Lines({ rows, width }: Page) {
  const right = Math.max(115, width);
  return rows.map((_, i) => <g key={i} transform={`translate(0 ${i * lineHeight})`}>
    <path d={`M-80 0H${right} M-80 36H${right}`} className={styles.rules} />
    <path d={`M-80 60H${right}`} className={styles.base} />
  </g>);
}

function Ink({ rows }: Page) {
  return rows.map(({ strokes }, i) => <g key={i} className={styles.ink} transform={`translate(0 ${i * lineHeight})`}>
    {strokes.map(({ d }, j) => <path key={j} d={d} />)}
  </g>);
}

export function HandSample({ text }: { text: string }) {
  const sheet = page(text);
  return <svg className={styles.paper} role="img" aria-label={`Handwriting for ${text}`}
    viewBox={`-12 -7 ${sheet.width} ${sheet.height - 27}`} width={sheet.width * 1.8}>
    <Lines {...sheet} />
    <Ink {...sheet} />
  </svg>;
}

function Order({ model, offset }: { model: Model; offset: number }) {
  return <g className={styles.order}>
    {model.arrows.map(([x, y, angle], i) =>
      <path key={i} transform={`translate(${x} ${y}) rotate(${angle})`} d="M4 0L-3 -3.4L-2 0L-3 3.4Z" />)}
    {model.strokes.map(({ start: [x,y], number: [nx,ny] }, i) =>
      <g key={i}>
        <line x1={nx} y1={ny} x2={x} y2={y} />
        <circle cx={x} cy={y} r="2.6" />
        <circle cx={nx} cy={ny} r="6.3" />
        <text x={nx} y={ny + 3.1} fontSize={offset + i >= 9 ? 8 : 9}>{offset + i + 1}</text>
      </g>)}
  </g>;
}

function Still({ text }: { text: string }) {
  let offset = 0;
  return <div className={styles.still}>
    {text.trim().split(/\s+/).map((word, i) => {
      const sheet = page(word, text.length === 1);
      const model = sheet.rows[0];
      const first = offset;
      offset += model.strokes.length;
      return <svg key={i} role="img" className={styles.paper} width={sheet.width * 1.95}
        aria-label={`Stroke order for ${word}, ${model.strokes.length} pen starts`} viewBox={sheet.viewBox}>
        <Lines {...sheet} />
        <Ink {...sheet} />
        <Order model={model} offset={first} />
      </svg>;
    })}
  </div>;
}

// The lesson 1 player is private. Keep its two rates and hollow lifting
// nib, measuring the actual paths and accounting for line breaks.
function Player({ text }: { text: string }) {
  const sheet = useMemo(() => page(text), [text]);
  const ink = useRef<SVGGElement>(null);
  const pen = useRef<SVGGElement>(null);
  const [speed, setSpeed] = useState(0);
  const [paused, setPaused] = useState(false);
  const elapsed = useRef(0);

  useEffect(() => {
    if (!speed || paused) return;
    const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
    const stop = () => setSpeed(0);
    if (motion.matches) return stop();
    motion.addEventListener('change', stop);
    const nib = pen.current!;
    const paths = Array.from(ink.current!.querySelectorAll('path'));
    const offsets = sheet.rows.flatMap((row, i) => row.strokes.map(() => i * lineHeight));
    const lengths = paths.map(path => path.getTotalLength());
    const lift = 620;
    let frame: number;
    let previous: number | undefined;
    function tick(now: number) {
      elapsed.current += now - (previous ?? now);
      previous = now;
      let time = elapsed.current;
      for (let i = 0; i < paths.length; i++) {
        const length = lengths[i];
        const duration = Math.max(220, length * 1000 / speed);
        const progress = Math.min(1, time / duration);
        const path = paths[i];
        path.style.visibility = 'visible';
        path.style.strokeDasharray = `${length * progress} ${length + 1}`;
        time -= duration;
        if (time >= lift && i + 1 < paths.length) {
          time -= lift;
          continue;
        }
        if (time >= 0 && i === paths.length - 1) return stop();
        let { x, y } = path.getPointAtLength(length * progress);
        y += offsets[i];
        if (time >= 0) {
          const next = paths[i + 1].getPointAtLength(0);
          const t = time / lift;
          x += (next.x - x) * t;
          y += (next.y + offsets[i + 1] - y) * t - 10 * Math.sin(Math.PI * t);
        }
        nib.setAttribute('transform', `translate(${x} ${y})`);
        nib.classList.toggle(styles.lift, time >= 0);
        break;
      }
      frame = requestAnimationFrame(tick);
    }
    frame = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(frame);
      motion.removeEventListener('change', stop);
    };
  }, [speed, paused, sheet]);

  function play(rate: number) {
    elapsed.current = 0;
    for (const path of ink.current!.querySelectorAll('path')) path.style.visibility = 'hidden';
    pen.current!.classList.remove(styles.lift);
    pen.current!.setAttribute('transform', `translate(${sheet.rows[0].strokes[0].start})`);
    setPaused(false);
    setSpeed(rate);
  }

  return <div className={styles.player}>
    <svg role="img" aria-label={`Watch the pen write ${text}`} className={styles.paper}
      width={sheet.width * 1.95} viewBox={sheet.viewBox}>
      <Lines {...sheet} />
      <g opacity={speed ? 0.16 : 1}><Ink {...sheet} /></g>
      <g ref={ink} display={speed ? undefined : 'none'}><Ink {...sheet} /></g>
      <g ref={pen} className={styles.pen} visibility={speed ? 'visible' : 'hidden'}>
        <path d="M0 0L1 -8L9 -21L15 -17L7 -4Z" />
        <circle r="3" />
      </g>
    </svg>
    <div className={styles.controls}>
      <button type="button" onClick={() => speed ? setPaused(!paused) : play(42)}>
        {speed ? paused ? 'Continue' : 'Pause' : 'Watch'}
      </button>
      <button type="button" onClick={() => play(23)}>Slowly again</button>
    </div>
  </div>;
}

/** Pass the lesson's own description as children. A new example resets playback. */
export function Handwriting({ text, children }: { text: string; children?: ReactNode }) {
  return <div className={styles.lesson}>
    <div className={text.length === 1 ? styles.single : styles.row}>
      <b lang="uk">{text}</b>
      <Player key={text} text={text} />
      <Still text={text} />
    </div>
    <small>Start at each dot in number order. Lift between numbers.</small>
    {children && <details><summary>How to write it</summary>{children}</details>}
  </div>;
}

export function LetterCard(props: ComponentProps<typeof EarlierCard>) {
  const { upper, name, sound, hint, video } = props;
  if (!'НІЕСЦЛ'.includes(upper)) return <EarlierCard {...props} />;
  const pair = `${upper} ${upper.toLowerCase()}`;
  return <div className={styles.lesson}>
    <div className={styles.row}>
      <b lang="uk">{pair}</b>
      <HandSample text={pair} />
    </div>
    <div>Name <b lang="uk">{name}</b> · {sound}</div>
    <div>{hint}</div>
    {video}
  </div>;
}

export function HandReveal({ lines, label }: { lines: readonly string[]; label: string }) {
  return <details className={styles.lesson}>
    <summary>{label}</summary>
    {lines.map((text, i) => <HandSample text={text} key={i} />)}
  </details>;
}
