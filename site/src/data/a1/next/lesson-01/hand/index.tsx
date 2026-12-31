import { useEffect, useRef, useState, type ReactNode } from 'react';
import { HANDWRITING_SLANT, layoutHandwriting } from '../../../../../components/letterStrokes';
import { layout, lean } from './strokes';
import styles from './hand.module.css';

type Model = ReturnType<typeof layout>;

// Use the same scale for all twelve standalone letters, including the widest capital.
function frame(model: Model, text: string) {
  const width = text.length === 1 ? 115 : model.width;
  return `${(model.width - width) / 2 - 12} -33 ${width} 131`;
}

function Lines({ left = -80, right }: { left?: number; right: number }) {
  return <>
    <path d={`M${left} 0H${right} M${left} 36H${right}`} className={styles.rules} />
    <path d={`M${left} 60H${right}`} className={styles.base} />
  </>;
}

function Ink({ model }: { model: Model }) {
  return <g className={styles.ink}>
    {model.strokes.map(({ d }, i) => <path key={i} d={d} />)}
  </g>;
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

/** Plain handwriting for the reference list, reading examples and paper slips. */
export function HandSample({ text }: { text: string }) {
  const model = layout(text);
  return <svg className={styles.paper} role="img" aria-label={`Handwriting for ${text}`}
    viewBox={`-12 -7 ${model.width} 104`} width={model.width * 1.8}>
    <Lines right={Math.max(115, model.width)} />
    <Ink model={model} />
  </svg>;
}

export function WritingLines() {
  const model = layout('мама');
  return <svg role="img" aria-label="Top, middle and base lines with мама leaning to the right"
    className={styles.paper} viewBox="-12 -18 326 95" width="600">
    <g transform="translate(95 0)">
      <Lines left={-12} right={219} />
      <Ink model={model} />
      {[-5, 178].map(x => <g key={x} className={styles.lean}>
        <path d={`M${x} 60L${lean(x,0)} 0l-7 6m7 -6l-0.5 9`} />
      </g>)}
    </g>
    {['top line', 'middle line', 'base line'].map((name, i) =>
      <text className={styles.label} key={name} x="-5" y={[4,40,64][i]}>{name}</text>)}
  </svg>;
}

/** Wrap only at real lifts between words. Keep the numbers large on a phone. */
function Still({ text }: { text: string }) {
  let offset = 0;
  return <div className={styles.still}>
    {text.trim().split(/\s+/).map((word, i) => {
      const model = layout(word);
      const first = offset;
      offset += model.strokes.length;
      return <svg key={i} role="img" className={styles.paper} width={model.width * 1.95}
        aria-label={`Stroke order for ${word}, ${model.strokes.length} pen starts`}
        viewBox={frame(model, text)}>
        <Lines right={Math.max(115, model.width)} />
        <Ink model={model} />
        <Order model={model} offset={first} />
      </svg>;
    })}
  </div>;
}

function Player({ text }: { text: string }) {
  const model = layout(text);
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
        if (time >= 0) {
          // A hollow tip travels through the air. No ink or extra delay at a join.
          const next = paths[i + 1].getPointAtLength(0);
          const t = time / lift;
          x += (next.x - x) * t;
          y += (next.y - y) * t - 10 * Math.sin(Math.PI * t);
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
  }, [speed, paused]);

  function play(rate: number) {
    elapsed.current = 0;
    for (const path of ink.current!.querySelectorAll('path')) path.style.visibility = 'hidden';
    pen.current!.classList.remove(styles.lift);
    pen.current!.setAttribute('transform', `translate(${model.strokes[0].start})`);
    setPaused(false);
    setSpeed(rate);
  }

  return <div className={styles.player}>
    <svg role="img" aria-label={`Watch the pen write ${text}`} className={styles.paper}
      width={model.width * 1.95} viewBox={frame(model, text)}>
      <Lines right={Math.max(115, model.width)} />
      <g opacity={speed ? 0.16 : 1}><Ink model={model} /></g>
      <g ref={ink} display={speed ? undefined : 'none'}><Ink model={model} /></g>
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

// The remaining 27 pairs are for recognition only. Keep the existing shapes,
// stretching the capital from the shared 52 units to 60 before applying the lean.
function OtherPair({ upper }: { upper: string }) {
  const capital = layoutHandwriting(upper);
  const small = layoutHandwriting(upper.toLowerCase());
  const width = capital.width + small.width - 10;
  return <svg className={styles.paper} role="img" aria-label={`Handwriting for ${upper} ${upper.toLowerCase()}`}
    viewBox={`0 -10 ${width} 108`} width={width * 1.8}>
    <Lines right={width} />
    <g className={styles.ink} transform={HANDWRITING_SLANT}>
      <g transform={`translate(0 60) scale(1 ${60 / 52}) translate(0 -60)`}>
        {capital.strokes.map(({ d, x }, i) => <path key={i} d={d} transform={`translate(${x} 0)`} />)}
      </g>
      {small.strokes.map(({ d, x }, i) =>
        <path key={i} d={d} transform={`translate(${capital.width + x - 10} 0)`} />)}
    </g>
  </svg>;
}

export function LetterCard({ upper, name, sound, hint, video }: {
  upper: string; name: ReactNode; sound: ReactNode; hint: ReactNode; video: ReactNode;
}) {
  const pair = `${upper} ${upper.toLowerCase()}`;
  return <div className={styles.lesson}>
    <div className={styles.row}>
      <b lang="uk">{pair}</b>
      {'АМОТУК'.includes(upper) ? <HandSample text={pair} />
        : <OtherPair upper={upper} />}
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

export function HandNote({ message, signature }: { message: string; signature: string }) {
  return <div className={styles.table}>
    <svg viewBox="0 0 100 110" role="img" aria-label="Mug of cocoa">
      <ellipse cx="46" cy="90" rx="43" ry="12" fill="#61341d" opacity=".27" />
      <path d="M69 41 C103 29 104 72 66 74" fill="none" stroke="#e4ede8" strokeWidth="9" />
      <path d="M6 29L12 78C14 98 68 98 70 78L76 29Z" fill="#297878"/>
      <path d="M12 45Q39 66 71 45M13 57Q42 78 70 57" fill="none" stroke="#9cd5c7" strokeWidth="4" />
      <ellipse cx="41" cy="29" rx="33" ry="15" fill="#63351d" stroke="#fff4e2" strokeWidth="5" />
      <path d="M22 30C23 20 57 20 58 28S31 37 34 29Q39 25 43 29" fill="none" stroke="#db9f70" strokeWidth="2"/>
    </svg>
    <div><HandSample text={message} /><HandSample text={signature} /></div>
  </div>;
}
