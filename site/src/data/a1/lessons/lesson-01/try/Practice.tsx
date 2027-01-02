import { useState, type CSSProperties } from 'react';
import Handwriting from '../../../../../components/Handwriting';
import { HANDWRITING_SLANT, layoutHandwriting, strokeStart, strokeTimes } from '../../../../../components/letterStrokes';
import styles from '../../../../../components/Writing.module.css';
import { Sound, Text } from './Sound';
import { guides, reading } from './words';

export const plain = (text: string) => text.replaceAll('́', '');

/** Use the course stroke model for still examples, moving pens and marked joins. */
export function Script({ text, joinAt, watch, contrast, label }: {
  text: string; joinAt?: number; watch?: boolean; contrast?: boolean; label?: string;
}) {
  const [run, setRun] = useState(0);
  const { strokes, width } = layoutHandwriting(text);
  const times = strokeTimes(strokes);
  const join = joinAt && strokes[layoutHandwriting(text.slice(0, joinAt)).strokes.length];
  const wide = Math.max(width + 10, 88);
  return <div className="script">
    <svg viewBox={`${(width - wide) / 2} 0 ${wide} 92`} role="img" aria-label={label || text}>
      <path className={styles.rule} d="M-50 8H400M-50 36H400" />
      <path className={styles.base} d="M-50 60H400" />
      <g key={run} className={`${styles.letter} ${run ? styles.writing : ''}`} transform={HANDWRITING_SLANT}>
        {strokes.map(({ d, x }, i) => (
          <g key={i} transform={`translate(${x} 0)`} style={{
            '--time': `${times[i].seconds}s`, '--delay': `${times[i].start}s`,
          } as CSSProperties}>
            <path className={styles.ghost} d={d} />
            <path className={styles.stroke} d={d} pathLength={1} />
            {run > 0 && <circle className={styles.pen} r="2.8" style={{ offsetPath: `path("${d}")` }} />}
          </g>
        ))}
        {join && <circle className={styles.join} cx={join.x + strokeStart(join.d)[0]} cy={strokeStart(join.d)[1]} r="6" />}
        {contrast && (text === 'м' ? [18, 34] : [21, 37]).map(x =>
          <circle key={x} cx={strokes[0].x + x} cy="36" r="5.5" stroke="#196ddd" strokeWidth="2" fill="none" />)}
      </g>
    </svg>
    {watch && <button type="button" aria-label={`Watch ${text}`} onClick={() => setRun(run + 1)}>Watch</button>}
  </div>;
}

export function Guides() {
  return guides.map(({ capital, small, word, upper, lower, join, joinAt }) =>
    <div key={capital} className="guide-card">
      <h4 lang="uk">{capital} {small}</h4>
      <div className="models">
        <Script text={capital} watch /><p><strong>Capital.</strong> {upper}</p>
        <Script text={small} watch /><p><strong>Small.</strong> {lower}</p>
        <Script text={word} joinAt={joinAt} watch /><p><Text>{join}</Text></p>
      </div>
    </div>);
}

function Practice({ model, tip, uk, en }: { model: string; tip: string; uk?: string; en?: string }) {
  const [tried, setTried] = useState(false);
  const trace = uk ? model : model.split(' ').map(letter => letter + ' ' + letter).join('   ');
  return <div className="practice-row" onPointerUpCapture={event => {
    if ((event.target as Element).closest('svg')) setTried(true);
  }}>
    <h4 lang="uk">{uk || model}</h4>
    <Handwriting lines={[trace]} copy={model} />
    <div role="status">{tried && <>
      <p><Text>{tip}</Text></p>
      {uk && <><Sound line={uk} /> · {en}</>}
    </>}</div>
  </div>;
}

export function Pads({ words = false }: { words?: boolean }) {
  return words
    ? reading.map(({ uk, en, tip }) => <Practice key={uk} model={plain(uk)} {...{ uk, en, tip }} />)
    : guides.map(({ capital, small, tip }) => <Practice key={capital} model={capital + ' ' + small} tip={tip} />);
}
