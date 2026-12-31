import { useState, type ReactNode } from 'react';
import { Badge, Line, Play, Speaking, Turn, type Clip, type Exchange } from '../../../../trail-post/lesson/Speech';
import { Attempt, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { Joined, Trace } from '../../../../trail-post/lesson/LetterPractice';
import { letterImage } from '../../../../components/letterStrokes';
import { alphabetRows } from '../lesson-01/alphabet';
import { learner, lines as l, reading, spoken, w } from './sounds';
import { stressChoices } from './practice';
import { Tile, type Name } from './CafeArt';

export const inline = (clip: Clip, text = clip.uk) => <Line clip={clip} text={text} help="known" />;
export const capital = (clip: Clip) => clip.uk[0].toUpperCase() + clip.uk.slice(1);
export const word = (clip: Clip): Clip => ({ ...clip, uk: capital(clip) + '.' });

// Gaps are part of playback, so stopping the player or starting another line cancels them too.
export function quiet(seconds: number) {
  const size = 8000 * seconds;
  const header = new DataView(new ArrayBuffer(44));
  for (const [offset, label] of [[0, 'RIFF'], [8, 'WAVEfmt '], [36, 'data']] as const) {
    for (let i = 0; i < label.length; i++) header.setUint8(offset + i, label.charCodeAt(i));
  }
  for (const [offset, value] of [[4, 36 + size], [16, 16], [24, 8000], [28, 8000], [40, size]]) header.setUint32(offset, value, true);
  for (const [offset, value] of [[20, 1], [22, 1], [32, 1], [34, 8]]) header.setUint16(offset, value, true);
  return 'data:audio/wav;base64,' + btoa(String.fromCharCode(...new Uint8Array(header.buffer)) + '\x80'.repeat(size));
}
const pause = { id: 'pause', uk: '', en: '' };
const write = { ...pause, id: 'write' };
function sequence(parts: Clip[]): Clip {
  return { id: parts.map(p => p.id).join('-'), uk: parts.map(p => p.uk).join(' '),
    en: parts.map(p => p.en).join(' '), drill: parts.flatMap((part, i) => i ? [pause, part] : [part]) };
}

function Sequence({ parts, repeat }: { parts: Clip[]; repeat: boolean }) {
  const [played, show] = useState(false);
  const clip = sequence(parts);
  // Pause clips have no printed word. Preserve the matching recording for each stress variant.
  const drill = parts.every(part => !part.uk.includes(' ')) ? parts : undefined;
  return <Turn exchange={reading(clip)} pause={repeat} onPress={() => show(true)}>
    <Line clip={{ ...clip, drill }} help={played ? 'first' : 'repeat'} portrait />
  </Turn>;
}

export function Reader({ rows, repeat = false }: { rows: (Clip | Clip[])[]; repeat?: boolean }) {
  return <div className="reader">{rows.map((row, i) => Array.isArray(row)
    ? <Sequence key={i} parts={row} repeat={repeat} />
    : <Turn key={i} exchange={reading(row)} help="repeat" pause={repeat} />)}</div>;
}

/** Keep all situations in order and allow returning without losing an answer. */
export function Situations({ children }: { children: ReactNode[] }) {
  const [picked, choose] = useState(0);
  return <div className="situations">
    <div className="row" role="group" aria-label="Choose an item">{children.map((_, i) => <button key={i} type="button" className="choice"
      aria-pressed={i === picked} onClick={() => choose(i)}>{i + 1}</button>)}</div>
    {children.map((child, i) => <div key={i} hidden={i !== picked}>{child}</div>)}
  </div>;
}

export function Respond({ prompt, answers, after, hidden = false, children }: {
  prompt: Exchange; answers: Clip[]; after?: Exchange; hidden?: boolean; children?: ReactNode;
}) {
  const [attempted, setAttempted] = useState(false);
  return <>
    {hidden ? <Speaking prompts={[prompt]} learner={learner} gaps={['__________']} /> :
      <Turn exchange={prompt} help="repeat" reply={<><Badge person={learner} /> __________</>} />}
    {after && <Turn exchange={after} hidden={!attempted} listenLabel="Hear the reply" onPress={() => setAttempted(true)} />}
    <Attempt>
      {hidden && <Turn exchange={prompt} />}
      {answers.map(line => <Turn key={line.id} exchange={spoken(learner, line)} />)}
      {children}
    </Attempt>
  </>;
}

export function Ask({ before, after, reply, sample }: {
  before: ReactNode; after?: ReactNode; reply: Exchange; sample: Clip;
}) {
  const [answered, answer] = useState(false);
  return <>
    {answered && after ? after : before}
    <div className="speak-pause">
      <div className="pause" data-ready={!answered}><Badge person={learner} /> …</div>
      <Turn exchange={reply} hidden={!answered} listenLabel="Hear the reply" onPress={() => answer(true)} />
    </div>
    <Attempt><Turn exchange={spoken(learner, sample)} />{!answered && <Turn exchange={reply} />}</Attempt>
  </>;
}

// Allow wrapping between words while keeping each handwritten word and its punctuation together.
export function Script({ text, quiz = false, highlight = '' }: { text: string; quiz?: boolean; highlight?: string }) {
  return <div className="script">
    {!quiz && <div lang="uk">{text}</div>}
    <div className="hand-line">{text.split(/[ 　]/u).map((token, i) =>
      <Joined key={i} text={token} quiz stress highlight={highlight} />)}
    </div>
  </div>;
}

export function AlphabetChart({ compact = false }: { compact?: boolean }) {
  const [picked, select] = useState('');
  return <>
    <div className={compact ? 'alphabet compact' : 'alphabet full'}>
      {alphabetRows.map(([upper, lower]) => {
        const text = upper + ' ' + lower;
        return <button key={upper} lang="uk" type="button" aria-expanded={picked === text}
          data-today={(compact ? 'ДЖЗ' : 'ҐФЩ').includes(upper)} onClick={() => select(picked === text ? '' : text)}>
          {compact ? upper : text}
          {!compact && <img alt="" src={letterImage(upper === 'Ь' ? lower : text)} />}
        </button>;
      })}
    </div>
    {picked && <div className="compare read" lang="uk">{picked}<Joined text={picked.startsWith('Ь') ? 'ь' : picked} quiz /></div>}
  </>;
}

const contacts: Name[] = ['roman', 'olena', 'hanna', 'marta', 'andrii'];
export function Order({ number, letters, answer }: { number?: number; letters?: string; answer?: string }) {
  const [used, setUsed] = useState<number[]>([]);
  const tiles = letters ? [...letters] : contacts.map(key => w[key].uk);
  const done = used.length === tiles.length;
  const target = answer ? [...answer] : l.contacts.uk.slice(0, -1).split('. ');
  const correct = used.every((n, i) => tiles[n] === target[i]);
  return <fieldset className="question builder">
    {number && <legend>{number}.</legend>}
    <div className={letters ? 'tiles' : 'contact-list'}>{tiles.map((text, i) => <div key={text}>
      {!letters && <><Tile item={contacts[i]} /><Play clip={w[contacts[i]]} label={'Play ' + text} styleName="listen" /></>}
      <button type="button" lang="uk" disabled={used.includes(i)} onClick={() => setUsed([...used, i])}>{text}</button>
    </div>)}</div>
    <div className="row">
      <output lang="uk">{tiles.map((_, i) => tiles[used[i]] ?? (letters ? '·' : '__________')).join('　')}</output>
      <button type="button" disabled={!used.length} onClick={() => setUsed(used.slice(0, -1))}>Undo</button>
      <button type="button" disabled={!used.length} onClick={() => setUsed([])}>Reset</button>
    </div>
    {done && <div className="feedback" role="status">
      <strong>{correct ? '✓ Correct' : 'Try again'}</strong>
      {letters ? <div lang="uk">{target.join('　')}</div> : <Line clip={l.contacts} help="repeat" />}
    </div>}
  </fieldset>;
}

export function HearLetter({ number, clip, options, answer, middle }: {
  number: number; clip: Clip; options: string[]; answer: number; middle?: boolean;
}) {
  return <SetWithKey count={1} model={<Line clip={clip} mark={options[answer].toLowerCase()} />}>
    <Question number={number} prompt={middle && <span aria-label="Inside the word">· ◉ ·</span>}
      options={options} answer={answer} heard={reading(word(clip))} />
  </SetWithKey>;
}

export function Stress({ clip, number }: { clip: Clip; number?: number }) {
  const [chosen, choose] = useState<number>();
  const letters = stressChoices(clip.uk);
  const done = chosen !== undefined;
  return <fieldset className="question accent">
    {number && <legend>{number}.</legend>}
    <div className="row">
      <Turn hidden exchange={reading(clip)} />
      <div className="stress-word" lang="uk">{letters.map(({ letter, vowel, stressed }, i) =>
        vowel ? <button type="button" key={i} aria-pressed={chosen === i}
          data-result={done && stressed ? 'right' : i === chosen ? 'wrong' : ''} onClick={() => choose(i)}>
          {letter}{done && stressed && '\u0301'}
        </button> : letter)}</div>
    </div>
    {done && <div className="feedback" role="status">
      <strong>{letters[chosen].stressed ? '✓ Correct' : 'Try again'}</strong> <Line clip={clip} mark="stress" />
    </div>}
  </fieldset>;
}

const dictation = [l.whatThis, l.thisCafe, l.photoHere, word(w.name), l.thisBall];
export function Dictation() {
  const all = { id: 'dictation', uk: '', en: '', drill: dictation.flatMap(line => [line, pause, line, write]) };
  return <>
    <Play clip={all} turn="dictation" hidden styleName="action">▶ Play all five lines</Play>
    {dictation.map((line, i) => <div className="row" key={line.id}>{i + 1}.
      <Turn hidden exchange={reading(sequence([line, line]))} listenLabel={'Listen ' + (i + 1)} /> __________
    </div>)}
    <Attempt answers>{dictation.map(line => <div key={line.id}>
      <Script text={line.uk} highlight="ЩФ’" /><Line clip={line} help="repeat" />
    </div>)}<Trace lines={dictation.map(line => line.uk)} /></Attempt>
  </>;
}
