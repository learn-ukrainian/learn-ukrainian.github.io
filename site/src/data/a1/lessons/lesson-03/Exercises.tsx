import { useId, useState, type ReactNode } from 'react';
import { Attempt as RevealAnswer, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { Joined } from '../../../../trail-post/lesson/LetterPractice';
import { Badge, Conversation, Line, Play, Speaking, Timed, Turn, type Clip, type Exchange } from '../../../../trail-post/lesson/Speech';
import { Animal, Drinks } from './Park';
import { l, onsets, read, scenes, w, you } from './sounds';

export function Attempt({ children, keyOnly = false }: { children: ReactNode; keyOnly?: boolean }) {
  return <RevealAnswer label={keyOnly ? 'Show correct answers' : 'Show a sample answer'}>{children}</RevealAnswer>;
}

export function Reading({ clips, pauses = false, focus }: { clips: Clip[]; pauses?: boolean; focus?: string }) {
  return <div className="reader">{clips.map((line, i) =>
    <Turn key={i} exchange={read(line)} continuation={i > 0} help="repeat" pause={pauses} focus={focus} />)}
  </div>;
}

export function Model({ clips, children }: { clips: Clip[]; children?: ReactNode }) {
  return <Attempt keyOnly>{children}<Reading clips={clips} /></Attempt>;
}

export function Listen({ clips, answers, options, prompts, patterns, explanations }: {
  clips: Clip[]; answers: number[]; options: string[] | string[][]; prompts?: string[]; patterns?: string[]; explanations?: string[];
}) {
  const choices = Array.isArray(options[0]) ? options as string[][] : clips.map(() => options as string[]);
  const short = !prompts && options.length === 2 && options.every(option => typeof option === 'string' && option.length === 1);
  return <div className={short ? 'ear short' : 'ear'}>{clips.map((clip,i) =>
    <Question key={i} number={i+1} prompt={prompts?.[i]} heard={read(clip)}
      options={choices[i]}
      answer={answers[i]} solution={explanations ? undefined : clip} pattern={patterns?.[i]} explanation={explanations?.[i]} />)}
  </div>;
}

type Row = [prompt: Clip | string, choices: Clip[], answer: number, solution?: Clip];
/** A reading prompt is silent while the learner decides. Reveal both the prompt and the complete answer afterwards. */
export function Choose({ rows, pictures, model, askFirst }: { rows: Row[]; askFirst?: boolean; pictures?: ReactNode[]; model?: ReactNode }) {
  return <SetWithKey count={rows.length} model={model}>
    <div className="reading-grid">{rows.map(([prompt, choices, answer, solution], i) =>
      <ReadingChoice key={i} number={i+1} askFirst={askFirst} prompt={prompt} choices={choices} answer={answer} solution={solution} picture={pictures?.[i]} />)}
    </div>
  </SetWithKey>;
}

function ReadingChoice({ number, prompt, choices, answer, picture, solution, askFirst }: {
  askFirst?: boolean;
  number: number; prompt: Row[0]; choices: Clip[]; answer: number; picture?: ReactNode; solution?: Clip;
}) {
  const [asked, setAsked] = useState(!askFirst);
  const [tried, setTried] = useState(false);
  return <div className="reading-item" onClick={e => {
    if ((e.target as Element).closest('.choice')) setTried(true);
  }}>
    {picture}
    {!asked ? <div className="row">
      {number}. 📷 <Badge person={you} /> ? <button type="button" onClick={() => setAsked(true)}>I’ve asked</button>
    </div> : <Question number={number} prompt={tried && typeof prompt !== 'string'
      ? <Line clip={prompt} /> : askFirst ? '📷' : typeof prompt === 'string' && !/\p{Script=Cyrillic}/u.test(prompt)
        ? prompt : <span lang="uk">{typeof prompt === 'string' ? prompt : prompt.uk}</span>}
      options={choices} answer={answer} />}
    {tried && solution && <Line clip={solution} />}
  </div>;
}

export function AnimalChoice({ number, clip }: { number: number; clip: Clip }) {
  const [picked, choose] = useState<Clip>();
  return <fieldset className="question animals">
    <legend>{number}.</legend>
    <Turn exchange={read(clip)} hidden={!picked} />
    <div className="options">{[w.kit,w.kyt].map(animal =>
      <button key={animal.id} type="button" className="option choice" aria-pressed={animal === picked}
        data-result={!picked ? '' : animal === clip ? 'right' : animal === picked ? 'wrong' : ''} onClick={() => choose(animal)}>
        <Animal whale={animal === w.kyt} />
      </button>)}</div>
    {picked && <div role="status" className="feedback"><strong>{picked === clip ? '✓ Correct' : 'Try again'}</strong>
      {clip === w.kit ? ' 🐈 — ' : ' 🐋 — '}<Line clip={clip} mark={clip === w.kit ? 'і' : 'и'} /></div>}
  </fieldset>;
}

export function Countdown() {
  const [ready, setReady] = useState([false, false]);
  const [picked, choose] = useState<number>();
  const row = (i: number, done: boolean) => {
    setReady(old => old.map((ok,j) => i === j ? done : ok));
    choose(undefined);
  };
  return <>
    <div className="cards orders">
      <NumberOrder onChange={done => row(0, done)} />
      <NumberOrder reverse onChange={done => row(1, done)} />
    </div>
    {ready.every(Boolean) && <div className="row">
      {[1,2].map(n => <button key={n} type="button" aria-pressed={picked === n} aria-label={'Photograph with row ' + n}
        onClick={() => choose(n)}>📷 {n}</button>)}
      <strong role="status">{picked && (picked === 2 ? '✓ Correct 📷' : 'Try again')}</strong>
    </div>}
  </>;
}

export function NumberOrder({ reverse = false, onChange }: { reverse?: boolean; onChange?: (done: boolean) => void }) {
  const [used, setUsed] = useState<Clip[]>([]);
  const bank = reverse ? [w.dva,w.odyn,w.try] : [w.try,w.odyn,w.dva];
  const target = reverse ? [w.try,w.dva,w.odyn] : [w.odyn,w.dva,w.try];
  const ordered = (row: Clip[]) => target.every((clip,i) => clip === row[i]);
  function update(row: Clip[]) {
    setUsed(row);
    onChange?.(ordered(row));
  }
  return <fieldset className="question order">
    <legend>{reverse ? '2. 3 → 2 → 1' : '1. 1 → 2 → 3'}</legend>
    <div className="row">{bank.map(clip =>
      <button type="button" className="choice" key={clip.id} disabled={used.includes(clip)} lang="uk"
        onClick={() => update([...used,clip])}>{clip.uk}</button>)}
      <button type="button" disabled={!used.length} onClick={() => update([])}>Reset</button>
    </div>
    <div lang="uk">{used.map(clip => clip.uk).join(' → ')}</div>
    {used.length === 3 && <div role="status" className="feedback">
      <strong>{ordered(used) ? '✓ Correct' : 'Try again'}</strong>
      <Line clip={reverse ? l.reverse : l.count} text={target.map(clip => clip.uk).join(' → ')} />
    </div>}
  </fieldset>;
}

const pairs = scenes.match.lines;
const rightColumn = [1,3,0,4,2];
export function Match() {
  const [selected, select] = useState<number>();
  const [matched, setMatched] = useState<number[]>([]);
  const [wrong, setWrong] = useState<number>();
  function pair(i: number) {
    if (selected === undefined) return;
    if (selected !== i) return setWrong(i);
    setMatched([...matched, i]);
    setWrong(undefined);
    select(undefined);
  }
  return <div className="question">
    <div className="pair-grid">
      {rightColumn.map((answer,i) =>
        <div key={i}>
          <button type="button" disabled={matched.includes(i)} aria-pressed={selected === i}
            onClick={() => { select(i); setWrong(undefined); }}>{i+1}. <span lang="uk">{pairs[2*i].line.uk}</span></button>
          <button type="button" disabled={selected === undefined || matched.includes(answer)}
            data-wrong={wrong === answer} onClick={() => pair(answer)}>
            <span lang="uk">{pairs[2*answer+1].line.uk}</span>
          </button>
        </div>)}
    </div>
    <div role="status">{wrong !== undefined ? 'Try again' : matched.length > 0 && `✓ Correct · ${matched.length}/5`}</div>
    {matched.length === 5 && <Conversation {...scenes.match} show={pairs.map((_,i) => i)} />}
  </div>;
}

type Dialogue = { take: Clip; lines: Exchange[] };
export function PracticeTalk({ scene, children, hints }: {
  scene: Dialogue; children?: ReactNode; hints?: string[];
}) {
  const prompts = scene.lines.filter((item,i) => item.speaker !== you && scene.lines[i+1]?.speaker === you);
  const last = scene.lines.at(-1);
  return <>
    <Speaking prompts={prompts} gaps={hints ?? prompts.map(() => '…')} learner={you} />
    {last && last.speaker !== you && <Turn exchange={last} hidden />}
    <Attempt><Conversation {...scene} show={scene.lines.map((_,i) => i)} />{children}</Attempt>
  </>;
}

export function Ask({ answer, children, reveal }: { answer: Exchange; children: ReactNode; reveal?: ReactNode }) {
  const [asked, setAsked] = useState(false);
  return <div className="ask">
    {asked && reveal ? reveal : children}
    <div className="row"><Badge person={you} /> … <Turn exchange={answer} hidden onPress={() => setAsked(true)} /></div>
  </div>;
}

export function HiddenConversation({ scene }: { scene: Dialogue }) {
  const scope = useId();
  return <div className="row">
    <Play clip={scene.take} turn={scope} cues={scene.lines} hidden styleName="action">▶ Play the conversation</Play>
    {scene.lines.map((turn,i) => <Turn key={i} scope={scope} exchange={turn} hidden listenLabel={String(i+1)} />)}
  </div>;
}

const note = [l.hiHere, l.noteParents, l.noteCat];

function NoteLine({ clip }: { clip: Clip }) {
  const starts = onsets[clip.id];
  const words = clip.uk.split(' ');
  // Each highlight encloses the same printed and handwritten word. Until the
  // take has word cues, keep the line intact, including its punctuation.
  const parts = starts?.length === words.length
    ? words.map((word,i) => ({ start: starts[i], content: <><Joined text={word} stress />{' '}</> }))
    : [{ start: 0, content: <Joined text={clip.uk} stress /> }];
  return <Timed clip={clip} parts={parts} />;
}

export function Note() {
  return <>
    <div className="paper">{note.map(clip => <Joined key={clip.id} text={clip.uk} quiz />)}</div>
    <p>Read the note and choose the correct answers.</p>
    <Choose rows={[
      [scenes.places.lines[0].line, [l.vonaTut,l.vonaTam], 0],
      [scenes.places.lines[2].line, [l.vinTut,l.vinTam], 1],
      [l.catThereQ, [l.yesCatThere,l.noCatHere], 1],
      [l.deSik, [scenes.places.lines[11].line, scenes.bench.lines[3].line], 0],
    ]} model={<div className="model paper">{note.map(clip => <NoteLine key={clip.id} clip={clip} />)}</div>} />
  </>;
}

export function DrinkNote() {
  const [choice, choose] = useState<number>();
  return <>
    <div className="paper"><Joined text={w.pryvit.uk} quiz /><Joined text={l.drinks.uk} quiz /></div>
    <p>Which picture matches the note?</p>
    <div className="duo">{['☕ 📷 ··· 💧','💧 📷 ··· ☕'].map((caption,i) =>
      <button key={i} type="button" className="choice" aria-pressed={choice === i} onClick={() => choose(i)}>
        <Drinks waterFirst={i === 1} /><span aria-hidden="true">{i+1}. {caption}</span>
      </button>)}</div>
    {choice !== undefined && <div className="feedback">
      <div role="status">{choice === 0 ? '✓ Correct' : 'Try again'} · 1. ☕ 📷 ··· 💧</div>
      <Reading clips={[w.pryvit,l.drinks]} />
      <div className="paper">
        <Joined text={w.pryvit.uk} stress />
        <div className="row">{l.drinks.uk.split(' ').map((word,i) =>
          <Joined key={word} text={word} highlight={i === 0 ? 'ва' : i === 3 ? 'од' : ''} stress />)}</div>
      </div>
    </div>}
  </>;
}

export function Dictation() {
  const clips = [w.pryvit, l.khtoTse, l.tseMama, l.deVona, l.vonaTut];
  return <>
    <div className="row">{clips.map((clip,i) => <Turn key={i} exchange={read(clip)} hidden listenLabel={String(i+1)} />)}</div>
    <Attempt keyOnly>{clips.map((clip,i) => <div className="row" key={clip.id}>
      {i+1}. <Line clip={clip} /><Joined text={clip.uk} quiz />
    </div>)}</Attempt>
  </>;
}
