import { useState, type ReactNode } from 'react';
import HandwritingGuide from '../../components/HandwritingGuide';
import Handwriting, { BlankPad } from '../../components/Handwriting';
import { letterGuides } from '../../components/letterGuides';
import { HANDWRITING_HEIGHT, HANDWRITING_SLANT, joinsLetters, layoutHandwriting, letterImage, stressStrokes, strokeStart } from '../../components/letterStrokes';
import { Line, Play, VowelVideo, type Clip } from './Speech';
export { BlankPad };

export function WriteHere({ children }: { children: ReactNode }) {
  const [open, setOpen] = useState(false);
  return <div className="write-here">
    <button type="button" aria-expanded={open} onClick={() => setOpen(!open)}>✎ {open ? 'Hide pad' : 'Write'}</button>
    {children}
    <div hidden={!open}><BlankPad /></div>
  </div>;
}

export function CopyPairs({ pairs }: { pairs: ReactNode[] }) {
  const [picked, pick] = useState<number>();
  return <>
    <ol className="copy-pairs" lang="uk">
      {pairs.map((pair, i) => <li key={i}>
        <button type="button" aria-pressed={picked === i} onClick={() => pick(i)}>
          <span aria-hidden="true">{i + 1}. ✎</span>{pair}
        </button>
      </li>)}
    </ol>
    {pairs.map((_, i) => <div key={i} hidden={picked !== i}><BlankPad /><BlankPad /></div>)}
  </>;
}

export interface Letter {
  upper: string;
  lower: string;
  word: Clip;
  video: string;
  segment?: { start: number; end: number };
  sound?: Clip;
  today: boolean;
}

export function Card({ letter, hideMeaning = false }: { letter: Letter; hideMeaning?: boolean }) {
  const { upper, lower, word, video, sound } = letter;
  const print = upper + ' ' + lower;
  return <div className="card">
    <div className="forms">
      <div><small>Print</small><b lang="uk">{print}</b></div>
      <div><small>Handwriting</small><img alt={`Joined handwriting for ${print}`} src={letterImage(upper === 'Ь' ? lower : print)} /></div>
    </div>
    <div className="row">
      {sound && !letter.segment && <div><small>Sound</small><Line clip={sound} /></div>}
      <div><small>Word</small><Line clip={word} mark={lower} help={hideMeaning ? 'repeat' : 'first'} /></div>
    </div>
    {letter.segment && <VowelVideo videoId={video} {...letter.segment} />}
    <a target="_blank" rel="noreferrer" href={`https://www.youtube.com/watch?v=${video}`}>Video · Anna Ohoiko · <span lang="uk">{print}</span> ↗</a>
  </div>;
}

export function Alphabet({ letters, playOnOpen = false }: { letters: Letter[]; playOnOpen?: boolean }) {
  const [picked, choose] = useState<Letter>();
  return <>
    <div className="alphabet" aria-label="Explore the alphabet">
      {letters.map(letter => playOnOpen ? <Play key={letter.upper} clip={letter.sound ?? letter.word}
        today={letter.today} expanded={picked === letter} onPress={() => choose(letter)}>
        <span lang="uk">{letter.upper} {letter.lower}</span>
      </Play> : <button key={letter.upper} type="button" lang="uk"
        data-today={letter.today} aria-expanded={picked === letter} onClick={() => choose(picked === letter ? undefined : letter)}>
        {letter.upper} {letter.lower}
      </button>)}
    </div>
    {picked && <Card letter={picked} />}
  </>;
}

/** Reuse the course's single guide and practice anchors only in the open set. */
export function Writing({ upper, pair, words }: { upper: string; pair: string; words: string[] }) {
  const [open, setOpen] = useState(false);
  const [trying, setTrying] = useState(false);
  const [guide] = letterGuides(upper);
  const before = pair[1] === guide.small ? pair[0] : undefined;
  const letters = [{ ...guide, before, next: before ? undefined : pair[1],
    joinText: pair, mistakeText: 'Compare the two shapes.' }];
  return <div className="pen">
    <details name="pen" onToggle={e => setOpen(e.currentTarget.open)}>
      <summary>Watch the pen strokes and joins</summary>
      {open && <HandwritingGuide letters={letters} words={words} />}
    </details>
    <div className="trace">
      {(guide.capitalText ? [upper, guide.small] : [guide.small]).map((item, index) => <div key={item}>
        <p lang="uk">{item}　{item}</p>
        <Handwriting lines={[item]} guided={open && !index} copy={trying ? item : undefined} />
      </div>)}
    </div>
    <button className="try" type="button" aria-expanded={trying} onClick={() => setTrying(!trying)}>
      {trying ? 'Hide practice' : 'Try it'}
    </button>
    {trying && <small className="self-check">Self-check · <b>Your ink</b> · <b>Model</b></small>}
  </div>;
}

/** Reuse the full tracing pad for the selected join instead of stacking all the canvases. */
export function Trace({ lines }: { lines: string[] }) {
  const [picked, choose] = useState<string>();
  return <div className="joins">
    <div className="row">{lines.map(line => <button key={line} type="button" aria-expanded={picked === line}
      onClick={() => choose(picked === line ? undefined : line)}>Watch <span lang="uk">{line}</span></button>)}</div>
    {picked && <Handwriting key={picked} lines={[picked]} />}
  </div>;
}

/** Commas occupy a space in the course stroke layout. Draw the punctuation separately. */
export function Joined({ text, quiz, peaks, stress = quiz, highlight = '', highlightCapitals, numbered, tails }: {
  text: string; quiz?: boolean; peaks?: boolean; stress?: boolean; highlight?: string; highlightCapitals?: boolean;
  numbered?: boolean; tails?: boolean;
}) {
  const bare = text.replaceAll('\u0301', '').replaceAll(',', ' ');
  const { strokes, width } = layoutHandwriting(bare);
  const joins = new Set<number>();
  const emphasized = new Set<number>();
  const accents = stress ? stressStrokes(text.replaceAll(',', ' ')) : [];
  const commas: number[] = [];
  const endings: number[] = [];
  // A lead into an oval can add a separate stroke. Count the drawn prefix for each letter.
  let start = 0;
  let index = 0;
  for (const char of text) {
    if (char === '\u0301') continue;
    const prefix = layoutHandwriting(bare.slice(0, index + 1));
    const end = prefix.strokes.length;
    if (index && joinsLetters(bare[index - 1], bare[index])) joins.add(start);
    if (char === ',') commas.push(prefix.width - 19);
    if (tails && char === 'а') endings.push(strokes[end - 1].x);
    if (highlightCapitals ? /\p{Lu}/u.test(char) : highlight.toLowerCase().includes(char.toLowerCase())) {
      for (let i = start; i < end; i++) emphasized.add(i);
    }
    start = end;
    index++;
  }
  return <figure className="joined">
    {!quiz && <figcaption lang="uk">{text}</figcaption>}
    <svg viewBox={`0 0 ${width} ${HANDWRITING_HEIGHT}`} role="img" aria-label={quiz ? 'Handwritten word' : `Joins in ${text}`}>
      <path d={`M0 36H${width}M0 60H${width}`} stroke="#9bc3e6" />
      <g transform={HANDWRITING_SLANT} fill="none" strokeLinecap="round" strokeLinejoin="round">
        {strokes.map(({ d, x }, i) => <g key={i} transform={`translate(${x} 0)`}>
          <path d={d} stroke={emphasized.has(i) ? '#b03822' : '#12305c'} strokeWidth="2.8" />
          {!quiz && joins.has(i) && <circle cx={strokeStart(d)[0]} cy={strokeStart(d)[1]} r="5" stroke="#be4022" strokeWidth="1.6" />}
        </g>)}
        {commas.map(x => <path key={x} d={`M${x} 57q1 6 -4 9`} stroke="#12305c" strokeWidth="3" />)}
        {accents.map(({ x, d }) => <path key={x} d={d} transform={`translate(${x} 0)`} stroke="#a12f1c" strokeWidth="2.5" />)}
        {endings.map(x => <path key={x} d="M26 36V53C26 58 28 60 31 60C34 60 36 57 38 53"
          transform={`translate(${x} 0)`} stroke="#b03822" strokeWidth="3.3" />)}
        {numbered && strokes.slice(0, 3).map(({ d, x }, i) => <text key={i} x={x + strokeStart(d)[0] - 3}
          y="76" fontSize="12" fontWeight="bold" fill="#b03822">{i + 1}</text>)}
        {peaks && <path transform={`translate(${strokes[0].x} 0)`} stroke="#c04324" strokeWidth="3.6"
          d={text === 'м' ? 'M15 43L18 36V43M31 43L34 36V43' : 'M14 42Q22 29 26 43M30 42Q39 29 42 43'} />}
      </g>
    </svg>
  </figure>;
}
