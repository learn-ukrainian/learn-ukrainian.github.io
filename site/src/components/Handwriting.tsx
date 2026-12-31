import { useRef, useState, type CSSProperties, type PointerEvent } from 'react';
import activity from './Activities.module.css';
import { Spoken, withRecordings } from './Spoken';
import { GUIDE_ID, HANDWRITING_HEIGHT, HANDWRITING_SLANT, PRACTICE_ID, handwritingText, layoutHandwriting, strokeTimes } from './letterStrokes';
import styles from './Writing.module.css';

/** The same ruled line and ink controls, without receiving a dictation answer. */
export function BlankPad() {
  return <Pad text="" blank />;
}

function Pad({ text, print = false, copy = false, blank = false }: { text: string; print?: boolean; copy?: boolean; blank?: boolean }) {
  const { strokes, width } = blank ? { strokes: [], width: 360 } : layoutHandwriting(text, print);
  const times = strokeTimes(strokes);
  const [shown, setShown] = useState(!copy && !blank);
  const [ink, setInk] = useState<string[]>([]);
  const [watching, setWatching] = useState(0);
  const pen = useRef<number | null>(null);

  const at = (event: PointerEvent<SVGSVGElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    // The drawing keeps its shape inside the box, so one scale fits both directions.
    const scale = Math.min(box.width / width, box.height / HANDWRITING_HEIGHT) || 1;
    const x = (event.clientX - box.left - (box.width - width * scale) / 2) / scale;
    const y = (event.clientY - box.top - (box.height - HANDWRITING_HEIGHT * scale) / 2) / scale;
    return `${x.toFixed(1)} ${y.toFixed(1)}`;
  };

  return (
    <div className={`${styles.pad} ${text.length > 5 ? styles.wide : ''}`} data-handwriting={text}>
      <svg
        viewBox={`0 0 ${width} ${HANDWRITING_HEIGHT}`}
        role="img"
        aria-label={blank ? 'Blank writing line' : copy ? `Empty line for ${text}` : `${print ? 'Printed letters' : 'Joined handwriting'} to trace: ${text}`}
        onPointerDown={(event) => {
          if (!event.isPrimary || event.button !== 0) return;
          event.currentTarget.setPointerCapture?.(event.pointerId);
          pen.current = event.pointerId;
          const start = at(event);
          setInk((lines) => [...lines, `M${start} h.1`]);
        }}
        onPointerMove={(event) => {
          if (pen.current !== event.pointerId) return;
          const next = at(event);
          setInk((lines) => [...lines.slice(0, -1), `${lines[lines.length - 1]} L${next}`]);
        }}
        onPointerUp={() => { pen.current = null; }}
        onPointerCancel={() => { pen.current = null; }}
      >
        <path className={styles.rule} d={`M0 36H${width}${print ? '' : `M0 8H${width}`}`} />
        <path className={styles.base} d={`M0 60H${width}`} />
        {shown && <g
          key={watching}
          className={`${styles.model} ${watching ? styles.watching : ''}`}
          transform={print ? undefined : HANDWRITING_SLANT}
        >
          {strokes.map(({ d, x }, index) => (
            <path
              key={index}
              d={d}
              pathLength={1}
              transform={`translate(${x} 0)`}
              style={{ '--delay': `${times[index].start}s`, '--time': `${times[index].seconds}s` } as CSSProperties}
            />
          ))}
        </g>}
        {shown && strokes.map(({ number }) => number && (
          <text key={`${number.x} ${number.y}`} className={styles.number} x={number.x} y={number.y}>{number.text}</text>
        ))}
        <g className={styles.ink}>{ink.map((d, index) => <path key={index} d={d} />)}</g>
      </svg>
      <div className={styles.tools}>
        {blank ? null : copy ? (
          <button type="button" aria-pressed={shown} onClick={() => setShown(!shown)} aria-label={`Compare with ${text}`}>
            Compare
          </button>
        ) : (
          <button type="button" onClick={() => setWatching((n) => n + 1)} aria-label={`Watch ${text} being written`}>
            Watch
          </button>
        )}
        <button type="button" disabled={!ink.length} onClick={() => setInk([])} aria-label={blank ? 'Clear' : `Clear ${text}`}>
          Clear
        </button>
      </div>
    </div>
  );
}

export interface HandwritingProps {
  /**
   * @schemaDescription Letters, words or sentences shown in joined handwriting, one tracing pad each.
   * @ukrainianText true
   */
  lines: string[];
  /**
   * @schemaDescription Instruction shown to the learner above the pads.
   * @ukrainianText false
   */
  instruction?: string;
  /**
   * @schemaDescription Shows printed letters with numbered strokes instead of joined handwriting.
   * @ukrainianText false
   */
  print?: boolean;
  /**
   * @schemaDescription One word to write on an empty line, without a model to trace.
   * @ukrainianText true
   */
  copy?: string;
  /**
   * @schemaDescription Set when a HandwritingGuide stands before the practice: the two then link to each other.
   * @ukrainianText false
   */
  guided?: boolean;
}

/** Printed letters or joined handwriting to watch, trace on the screen and copy without help. */
function Handwriting({ lines, instruction, print, copy, guided }: HandwritingProps) {
  if (copy) copy = handwritingText(copy);
  return (
    <div className={`${activity.activityContainer} ${styles.practice}`} data-activity="handwriting" id={guided ? PRACTICE_ID : undefined}>
      <div className={activity.activityHeader}>
        <span className={activity.activityIcon}>✏️</span>
        <span>{print ? 'Write the printed letters' : 'Joined handwriting'}</span>
      </div>
      {instruction && <p className={activity.instruction}><strong><Spoken text={instruction} /></strong></p>}
      {guided && <p><a href={`#${GUIDE_ID}`}>How the letters are written</a></p>}
      <div className={styles.pads}>{lines.map((text) => <Pad key={text} text={handwritingText(text)} print={print} />)}</div>
      {copy && (
        <div className={styles.copy}>
          <p>Word to copy — <b lang="uk"><Spoken text={copy} /></b></p>
          <Pad text={copy} copy />
        </div>
      )}
    </div>
  );
}

export default withRecordings(Handwriting);
