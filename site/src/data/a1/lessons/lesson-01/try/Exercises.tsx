import { useLayoutEffect, useRef, useState, type ReactNode } from 'react';
import { sign, type Sign } from '../pictures';
import { plain, Script } from './Practice';
import { play, Sound, Text } from './Sound';
import { hunts, type Question } from './questions';
import { stops } from './words';

const icons: Record<string, string> = {
  'A taxi': 'taxi', 'A theatre': 'stage', 'A metro train': 'train', 'A cup of coffee': 'cup', 'A restaurant': 'dinner',
};
export function Icon({ name }: { name: string }) {
  return <svg viewBox="0 0 160 110" role="img" aria-label={name}><use href={'#' + icons[name]} /></svg>;
}

export function Board({ kind, close = false }: { kind: Sign; close?: boolean }) {
  const title = plain(stops.find(stop => stop.sign === kind)!.uk).toUpperCase();
  const image = sign(kind, title, close);
  if (close || kind === 'metro' || kind === 'restaurant') return <img className="board" src={image} alt={title} lang="uk" />;
  return <svg className="board" viewBox="0 0 200 120" role="img" aria-label={title} lang="uk">
    <image width="200" height="120" href={image} />
    {kind === 'taxi' && <>
      <rect width="200" height="60" fill="#85ccca" />
      <path d="M56 61L63 30H119L126 61Z" fill="#fff1cf" stroke="#472a23" strokeWidth="2.5" />
      <path d="M46 39L31 34M50 24L39 13M135 39L150 34M130 24L141 13" stroke="#fff1cf" strokeWidth="4" />
      <text x="91" y="52" textAnchor="middle" fill="#472a23" fontWeight="bold" fontSize="16">{title}</text>
    </>}
    {kind === 'theatre' && [49, 129].map(x =>
      <g key={x} transform={`translate(${x} 61)`}>
        <rect width="23" height="36" fill="#176353" stroke="#472a23" />
        <path d="M1 1L11 7L1 21ZM22 1L12 7L22 21Z" fill="#ad2136" />
        <circle cx="11" cy="15" r="5" fill="#efab32" />
        <path d="M4 28H19M7 32H16" stroke="#fff1cf" />
      </g>)}
    {kind === 'cafe' && <>
      <rect x="38" y="8" width="124" height="98" rx="3" fill="#29766b" stroke="#472a23" strokeWidth="3" />
      <text x="100" y="38" textAnchor="middle" letterSpacing="1.5" fontSize="24" fontWeight="bold" fill="#fff1cf">{title}</text>
      <path d="M76 67H118Q118 95 97 95T76 67" fill="#fff1cf" />
      <path d="M118 70C137 66 137 87 113 84M89 61Q84 57 89 49M103 61Q98 57 103 49" stroke="#fff1cf" strokeWidth="3" fill="none" />
    </>}
  </svg>;
}

interface Task { number: number; title?: string; task: string; note?: string }

export function Exercise({ number, title, note, task, children }: Task & { children: ReactNode }) {
  return <div className="exercise" data-exercise={number}>
    <h3 className="name"><span>Exercise {number}. </span>{title}</h3>
    {note && <p>{note}</p>}
    <p className="task">{task}</p>
    {children}
  </div>;
}

function Result({ correct, answer, feedback, recording, reset }: {
  correct: boolean; answer: string; feedback: string; recording?: string; reset: () => void;
}) {
  return <div className="result" data-correct={correct}>
    <div role="status">
      <strong>{correct ? 'Correct' : 'The answer is'} · {answer}</strong>
      <p><Text>{feedback}</Text></p>
    </div>
    {recording && <Sound line={recording} />}
    <button type="button" className="retry" onClick={reset}>Try again</button>
  </div>;
}

function useRetryFocus(answered: boolean) {
  const first = useRef<HTMLButtonElement>(null);
  const wasAnswered = useRef(false);
  useLayoutEffect(() => {
    if (wasAnswered.current && !answered) first.current?.focus();
    wasAnswered.current = answered;
  }, [answered]);
  return first;
}

export function Choice({ item, number }: { item: Question; number: number }) {
  const [picked, setPicked] = useState<number>();
  const { prompt, handwriting, sign, choices, answer, listen, recording, pictures } = item;
  const answered = picked !== undefined;
  const first = useRetryFocus(answered);
  return <div className="find" role="group" aria-label={`Question ${number}`}>
    <div className="question">
      <b>{number}.</b>
      {prompt && <strong><Text>{prompt}</Text></strong>}
      {listen && recording && <Sound line={recording} label={`Recording ${number}`}>Recording {number}</Sound>}
    </div>
    {handwriting && <Script text={handwriting} label={answered ? handwriting : 'Handwritten sample'} />}
    {sign && <Board kind={sign} close />}
    <div className="choices">
      {choices.map((choice, i) => <button key={choice} type="button" ref={i === 0 ? first : undefined} disabled={answered}
        data-grade={answered ? i === answer ? 'yes' : i === picked ? 'no' : undefined : undefined}
        onClick={() => {
          setPicked(i);
          if (listen && recording) play(recording);
        }}>
        <small>{'abc'[i]})</small>
        {pictures ? <Icon name={choice} /> : <span lang={/[а-яі]/i.test(choice) ? 'uk' : 'en'}>{choice}</span>}
      </button>)}
    </div>
    {answered && <Result correct={picked === answer} answer={`${'abc'[answer]} · ${item.result}`}
      feedback={item.feedback} recording={recording} reset={() => setPicked(undefined)} />}
  </div>;
}

export function Quiz({ items, ...props }: Task & { items: Question[] }) {
  return <Exercise {...props}>{items.map((item, i) => <Choice key={i} item={item} number={i + 1} />)}</Exercise>;
}

export function Hunt({ item, number }: { item: typeof hunts[number]; number: number }) {
  const [picked, setPicked] = useState<number[]>([]);
  const letters = item.row.split(' ');
  const right = letters.map(letter => letter.toLowerCase() === item.target);
  const answered = picked.length === 3;
  const first = useRetryFocus(answered);
  return <div className="find" role="group" aria-label={`Row ${number}`}>
    <div className="question"><b>{number}.</b><span><Text>{item.cue}</Text></span>
      <Sound line={item.recording} label={`Recording ${number}`}>Listen</Sound>
    </div>
    <div className="choices hunt">
      {letters.map((letter, i) => <button type="button" key={i} lang="uk" ref={i === 0 ? first : undefined} disabled={answered}
        aria-pressed={picked.includes(i)}
        data-grade={answered ? right[i] ? 'yes' : picked.includes(i) ? 'no' : undefined : undefined}
        onClick={() => setPicked(picked.includes(i) ? picked.filter(n => n !== i) : [...picked, i])}>{letter}</button>)}
    </div>
    {answered && <Result correct={picked.every(i => right[i])} feedback={item.feedback}
      answer={letters.filter((_, i) => right[i]).join(' · ')} recording={item.recording} reset={() => setPicked([])} />}
  </div>;
}
