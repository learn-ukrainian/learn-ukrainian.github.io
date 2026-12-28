import { useState, type CSSProperties } from 'react';
import { LETTER_DRAWINGS, type Arrow, type LetterGuide } from './letterGuides';
import { GUIDE_ID, HANDWRITING_SLANT, PRACTICE_ID, layoutHandwriting, strokeStart, strokeTimes } from './letterStrokes';
import { Spoken, withRecordings } from './Spoken';
import styles from './Writing.module.css';

/** Two figures of one size, so that both letters stand at the same height: each is centred in the wider width. */
interface Frame { width: number; bottom: number; top?: number }
const viewBox = (width: number, { width: wide, bottom, top = -12 }: Frame) => `${(width - wide) / 2} ${top} ${wide} ${bottom - top}`;
const MISTAKE_GAP = 22;
/** How much higher ✗ and ✓ stand over a capital, so that they clear its top and a wrong dot above it. */
const CAPITAL_RAISE = 11;
/** Small letters that go below the writing line. */
const BELOW = /[дзруцщф]/;
/** Where a point stands after the slant. Numbers and labels stay upright, so they are placed by hand. */
const slanted = (x: number, y: number) => x - y * Math.tan((25 * Math.PI) / 180);

const Lines = () => (
  <>
    <path className={styles.rule} d="M-400 8H800M-400 36H800" />
    <path className={styles.base} d="M-400 60H800" />
  </>
);

const Arrows = ({ arrows, x, id }: { arrows: readonly Arrow[]; x: number; id: string }) => (
  <>
    <defs>
      <marker id={id} viewBox="0 0 6 6" refX="3" refY="3" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0L6 3L0 6z" /></marker>
    </defs>
    <g className={styles.arrows} transform={HANDWRITING_SLANT}>
      {arrows.map(([d]) => <path key={d} d={d} transform={`translate(${x} 0)`} markerEnd={`url(#${id})`} />)}
    </g>
    {arrows.map(([d, nx, ny], index) => <text key={d} className={styles.order} x={slanted(nx + x, ny - 3)} y={ny}>{index + 1}</text>)}
  </>
);

/** One drawing in joined handwriting that writes itself when asked. Without motion it grows in still steps. */
function Written({ text, name, frame, arrows, join }: { text: string; name: string; frame: Frame; arrows?: readonly Arrow[]; join?: boolean }) {
  const [watching, setWatching] = useState(0);
  const { strokes, width } = layoutHandwriting(text);
  const times = strokeTimes(strokes);
  const second = join ? layoutHandwriting(text[0]).strokes.length : 0;
  return (
    <>
      <svg viewBox={viewBox(width, frame)} role="img" aria-label={name}>
        <Lines />
        <g key={watching} className={`${styles.letter} ${watching ? styles.writing : ''}`} transform={HANDWRITING_SLANT}>
          {strokes.map(({ d, x }, index) => {
            const time = { '--delay': `${times[index].start}s`, '--time': `${times[index].seconds}s` } as CSSProperties;
            return (
              <g key={index} transform={`translate(${x} 0)`} style={time}>
                <path className={styles.ghost} d={d} />
                <path className={styles.stroke} d={d} pathLength={1} />
                {watching > 0 && <circle className={styles.pen} r="2.8" style={{ offsetPath: `path("${d}")` }} />}
              </g>
            );
          })}
          {/* After all strokes, so that no later stroke covers a dot. */}
          {arrows && strokes.map(({ d, x }, index) => <circle key={`start ${index}`} className={styles.start} cx={x + strokeStart(d)[0]} cy={strokeStart(d)[1]} r="2.6" />)}
          {join && <circle className={styles.join} cx={strokes[second].x + strokeStart(strokes[second].d)[0]} cy={strokeStart(strokes[second].d)[1]} r="5" />}
        </g>
        {arrows && <Arrows arrows={arrows} x={strokes[0].x} id={`arrow-${text.codePointAt(0)}`} />}
      </svg>
      <button type="button" onClick={() => setWatching((n) => n + 1)} aria-label={`Watch: ${name}`}>Watch</button>
    </>
  );
}

/** The usual mistake and the right form, side by side. */
function Mistake({ guide, frame }: { guide: LetterGuide; frame: Frame }) {
  const { mistake: [wrongWidth, ...wrong], mistakeInCapital } = LETTER_DRAWINGS[guide.capital];
  const letter = mistakeInCapital ? guide.capital : guide.small;
  const right = layoutHandwriting(letter);
  // The marks stand above the letter: over the middle of a small one, over the top of a capital, which leans further.
  const [markY, leanY] = mistakeInCapital ? [3 - CAPITAL_RAISE, 8] : [3, 48];
  const x = 30 + wrongWidth + MISTAKE_GAP;
  const width = x + right.width - 30;
  return (
    <svg viewBox={viewBox(width, frame)} role="img" aria-label={`${letter}: a usual mistake, then the right form`}>
      <Lines />
      <g transform={HANDWRITING_SLANT}>
        <g className={styles.mistake} transform="translate(30 0)">{wrong.map((d) => <path key={d} d={d} />)}</g>
        <g className={styles.letter}>{right.strokes.map(({ d }) => <path key={d} className={styles.stroke} d={d} transform={`translate(${x} 0)`} />)}</g>
      </g>
      <text className={styles.no} x={slanted(30 + wrongWidth / 2, leanY)} y={markY}>✗</text>
      <text className={styles.yes} x={slanted(x + right.width / 2 - 15, leanY)} y={markY}>✓</text>
    </svg>
  );
}

export interface HandwritingGuideProps {
  /**
   * @schemaDescription The letters to teach, made by letterGuides() from their capitals.
   * @ukrainianText false
   */
  letters: LetterGuide[];
  /**
   * @schemaDescription Two or three words of the lesson, written as one joined line.
   * @ukrainianText true
   */
  words: string[];
}

/** Teaches how joined letters are written: start, order of the strokes, height, join and usual mistake. The practice follows it. */
function HandwritingGuide({ letters, words }: HandwritingGuideProps) {
  const line = { width: Math.max(...words.map((word) => layoutHandwriting(word).width)), bottom: words.some((word) => BELOW.test(word)) ? 94 : 72 };
  return (
    <div className={styles.guide} id={GUIDE_ID} data-activity="handwriting-guide">
      <ul className={styles.key}>
        <li><svg viewBox="0 0 12 12" aria-hidden="true"><circle className={styles.start} cx="6" cy="6" r="4" /></svg> The pen starts here. Another dot shows where it is lifted and starts again.</li>
        <li><b className={styles.keyNumber}>1</b> The numbered arrows show the way of the pen.</li>
        <li><svg viewBox="0 0 24 12" aria-hidden="true"><path className={styles.base} d="M0 6H24" /></svg> The writing line. The two thinner lines above it are the middle line and the top line.</li>
      </ul>
      {letters.map((guide) => {
        const drawing = LETTER_DRAWINGS[guide.capital];
        const wide = (text: string) => layoutHandwriting(text).width;
        const below = BELOW.test(guide.small);
        const [first, second] = guide.before ? [guide.before, guide.small] : [guide.small, guide.next ?? ''];
        const pair = first + second;
        const letters = { width: Math.max(guide.capitalText ? wide(guide.capital) : 0, wide(guide.small)) + 16, bottom: below ? 100 : 80 };
        const { mistake: [wrongWidth], mistakeInCapital } = drawing;
        const pairs = {
          width: Math.max(wide(pair), wrongWidth + MISTAKE_GAP + wide(mistakeInCapital ? guide.capital : guide.small)),
          bottom: BELOW.test(pair) ? 94 : 72,
          top: mistakeInCapital ? -12 - CAPITAL_RAISE : -12,
        };
        return (
          <section key={guide.capital} className={styles.card} aria-label={`${guide.capital} ${guide.small}`}>
            <p className={styles.print}><b lang="uk">{guide.capital} {guide.small}</b> <span>in print</span></p>
            <div className={styles.figures}>
              {guide.capitalText && <div><Written text={guide.capital} frame={letters} name={`capital ${guide.capital} in handwriting`} arrows={drawing.capital} /><p><Spoken text={guide.capitalText} /></p></div>}
              <div><Written text={guide.small} frame={letters} name={`small ${guide.small} in handwriting`} arrows={drawing.small} /><p><Spoken text={guide.smallText} /></p></div>
              <div><Written text={pair} frame={pairs} name={`${first} joined to ${second}`} join /><p><b>Join.</b> <Spoken text={guide.joinText} /></p></div>
              <div><Mistake guide={guide} frame={pairs} /><p><b>A usual mistake.</b> <Spoken text={guide.mistakeText} /></p></div>
            </div>
          </section>
        );
      })}
      <section className={styles.card} aria-label="Whole words">
        <p className={styles.print}><b>Whole words</b></p>
        <div className={styles.words}>{words.map((word) => <div key={word}><Written text={word} frame={line} name={`${word} in joined handwriting`} /></div>)}</div>
      </section>
      <p><a href={`#${PRACTICE_ID}`}>On to the handwriting practice</a></p>
    </div>
  );
}

export default withRecordings(HandwritingGuide);
