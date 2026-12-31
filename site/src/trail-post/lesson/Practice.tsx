import { createContext, useContext, useId, useState, type ReactNode } from 'react';
import { Line, Play, Turn, type Clip, type Exchange, type Speaker } from './Speech';

const Attempts = createContext<(n: number) => void>(() => {});

/** A recording of the entire answer key must wait for every item in the set. */
export function SetWithKey({ children, count, model }: { children: ReactNode; count: number; model: ReactNode }) {
  const [tried, setTried] = useState(new Set<number>());
  return <Attempts value={n => setTried(previous => new Set(previous).add(n))}>
    {children}
    {tried.size === count && model}
  </Attempts>;
}

interface QuestionProps {
  number: number;
  prompt?: ReactNode;
  heard?: Exchange;
  options: (Clip | string)[];
  answer: number;
  /** A reading question must not give away its words before the first attempt. */
  byEar?: boolean;
  reply?: Speaker;
  optionLabel?: Clip;
  handwritten?: ReactNode;
  solution?: Clip;
  explanation?: string;
  focus?: string;
  pattern?: string;
  example?: Clip;
}

export function Question({ number, prompt, heard, options, answer, byEar, reply, handwritten, solution,
  explanation, focus, pattern, example, optionLabel }: QuestionProps) {
  const [picked, choose] = useState<number>();
  const attempted = useContext(Attempts);
  const scope = useId();
  const done = picked !== undefined;
  const correct = options[answer];
  return <fieldset className={handwritten ? "question match" : "question"}>
    <legend>{number}.</legend>
    {prompt && <b className="prompt">{prompt}</b>}
    {heard && <Turn exchange={heard} hidden={!done} />}
    {handwritten}
    <div className="options">
      {options.map((option, i) => {
        const supported = typeof option !== 'string' && (byEar || done || !!reply);
        const text = typeof option === 'string' ? option : option.uk;
        const name = reply && !done ? `reply ${i + 1}` : text;
        return <div key={i} className="option" data-result={done && i === answer ? 'right' : i === picked ? 'wrong' : ''}>
          <button type="button" className="choice" aria-pressed={i === picked}
            aria-label={supported ? `Choose ${name}` : undefined} onClick={() => { choose(i); attempted(number); }}>
            {supported ? (i === picked ? '●' : '○') : <span lang={/[а-яієїґ]/i.test(text) ? 'uk' : undefined}>{text}</span>}
          </button>
          {supported && (reply && !done ?
            <Turn exchange={{ speaker: reply, line: option }} hidden scope={scope} listenLabel={`Reply ${i + 1}`} /> :
            <Line clip={option} help={done ? 'first' : 'test'} />)}
        </div>;
      })}
    </div>
    {done && <div className="feedback" role="status">
      <strong>{answer === picked ? '✓ Correct' : 'Try again'}</strong>
      <div>{optionLabel ? <><Line clip={optionLabel} help="known" /> {answer + 1}.</> : 'Answer'} {typeof correct === 'string' ?
        <>{solution && <><Line clip={solution} help="repeat" mark={pattern ? 'stress' : undefined} /> {pattern} — </>}
          {correct}{solution && <> — {solution.en}</>}{example && <> — <Line clip={example} /></>}</> :
        reply ? <Turn exchange={{ speaker: reply, line: correct }} /> : <Line clip={correct} focus={focus} />}</div>
      {explanation && <p>{explanation}</p>}
    </div>}
  </fieldset>;
}

export function BuildWord({ number, prompt, tiles, answer }: { number: number; prompt: ReactNode; tiles: string; answer: Clip }) {
  const [used, setUsed] = useState<number[]>([]);
  const attempted = useContext(Attempts);
  const attempt = used.map(i => tiles[i]).join('');
  const done = used.length === tiles.length;
  const target = answer.uk.replace(/[\u0301.!?,]/gu, '');
  return <fieldset className="question builder">
    <legend>{number}.</legend>
    {prompt}
    <div className="tiles">{[...tiles].map((letter, i) =>
      <button type="button" key={i} disabled={used.includes(i)} lang="uk" onClick={() => {
        setUsed([...used, i]);
        if (used.length + 1 === tiles.length) attempted(number);
      }}>{letter}</button>
    )}</div>
    <div className="row">
      <output lang="uk">{attempt.padEnd(tiles.length, '·')}</output>
      <button type="button" disabled={!used.length} onClick={() => setUsed(used.slice(0, -1))}>Undo</button>
      <button type="button" disabled={!used.length} onClick={() => setUsed([])}>Reset</button>
    </div>
    {done && <div className="feedback" role="status">
      <strong>{attempt.toLowerCase() === target.toLowerCase() ? '✓ Correct' : 'Try again'}</strong>
      <div><span lang="uk">{[...target].join(' + ')} → </span><Line clip={answer} /></div>
    </div>}
  </fieldset>;
}

/** Mount the model only after an attempt, including for assistive technology. */
export function Attempt({ children, answers = false, label }: {
  children: ReactNode; answers?: boolean; label?: string;
}) {
  const showLabel = label ?? (answers ? 'Show correct answers' : 'Show a sample answer');
  const hideLabel = answers ? 'Hide correct answers' : 'Hide sample answer';
  const [open, setOpen] = useState(false);
  return <div className="attempt">
    <button type="button" className="action" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? hideLabel : showLabel}</button>
    {open && <div className="model">{children}</div>}
  </div>;
}
