import { useRef, useState, type CSSProperties, type PointerEvent } from 'react';
import activity from './Activities.module.css';
import { HANDWRITING_HEIGHT, layoutHandwriting } from './handwriting';
import styles from './Writing.module.css';

function Pad({ text }: { text: string }) {
  const { strokes, width } = layoutHandwriting(text);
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
        aria-label={`Joined handwriting to trace: ${text}`}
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
        <path className={styles.rule} d={`M0 60H${width}M0 36H${width}`} />
        <g
          key={watching}
          className={`${styles.model} ${watching ? styles.watching : ''}`}
          transform="skewX(-14)"
        >
          {strokes.map(({ d, x }, index) => (
            <path
              key={index}
              d={d}
              pathLength={1}
              transform={`translate(${x} 0)`}
              style={{ '--delay': `${index * 0.8}s` } as CSSProperties}
            />
          ))}
        </g>
        <g className={styles.ink}>{ink.map((d, index) => <path key={index} d={d} />)}</g>
      </svg>
      <div className={styles.tools}>
        <button type="button" onClick={() => setWatching((n) => n + 1)} aria-label={`Watch ${text} being written`}>
          Watch
        </button>
        <button type="button" disabled={!ink.length} onClick={() => setInk([])} aria-label={`Clear ${text}`}>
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
}

/** Joined handwriting to watch, trace on the screen and copy on paper. */
export default function Handwriting({ lines, instruction }: HandwritingProps) {
  return (
    <div className={activity.activityContainer} data-activity="handwriting">
      <div className={activity.activityHeader}>
        <span className={activity.activityIcon}>✏️</span>
        <span>Write by hand</span>
      </div>
      {instruction && <p className={activity.instruction}><strong>{instruction}</strong></p>}
      <div className={styles.pads}>{lines.map((text) => <Pad key={text} text={text} />)}</div>
    </div>
  );
}
