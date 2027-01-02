import { useState, type ReactNode } from 'react';
import { Attempt, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { BlankPad, Card, Joined, Trace, Writing } from '../../../../trail-post/lesson/LetterPractice';
import { directions, Line, Turn, type Clip, type Exchange, type Help, type Speaker } from '../../../../trail-post/lesson/Speech';
import { alphabetRows } from '../lesson-01/alphabet';
import { c, commands, reading } from './sounds';

export const { Cue, Repeat } = directions(commands);
export const say = (clip: Clip, text = clip.uk) => <Line clip={clip} text={text} help="known" />;
export const printed = (clip: Clip, uk = clip.uk.replace(/\.$/, '')) => ({ ...clip, uk });

export function Reader({ clips, pause, help = 'repeat' }: { clips: Clip[]; pause?: boolean; help?: Help }) {
  return <div className="reader">{clips.map(line =>
    <Turn key={line.id} exchange={reading(line)} pause={pause} help={help} />)}</div>;
}

export function ReadFirst({ lines, introduce }: { lines: Exchange[]; introduce?: Speaker }) {
  return <div className="read">{lines.map(({ speaker, line },i) =>
    <p key={line.id}>{speaker.portrait} <small><span lang="uk">{speaker.label.uk}</span>{speaker === introduce &&
      lines.findIndex(item => item.speaker === speaker) === i && ' (' + speaker.label.en + ')'}: </small><span lang="uk">{line.uk}</span></p>)}</div>;
}

export function Table({ rows, heads }: { rows: ReactNode[][]; heads?: string[] }) {
  return <table>
    {heads && <thead><tr>{heads.map(text => <th key={text}>{text}</th>)}</tr></thead>}
    <tbody>{rows.map(([left, right], i) => <tr key={i}><td>{left}</td><td>{right}</td></tr>)}</tbody>
  </table>;
}

export function LetterCard({ upper, word, sound, children }: {
  upper: string; word: Clip; sound?: Clip; children: ReactNode;
}) {
  const [, lower, , video] = alphabetRows.find(row => row[0] === upper)!;
  return <div className="beside letter-cards">
    <Card hideMeaning letter={{ upper, lower, word, video, sound, today: true }} />
    <figure className="example">{children}</figure>
  </div>;
}

export function Script({ text, quiz = false, highlight }: { text: string; quiz?: boolean; highlight?: string }) {
  return <Joined text={text} stress quiz={quiz} highlight={highlight} />;
}

export function Pen({ upper, joins, words, compare, highlight, children }: {
  upper: string; joins: string[]; words: string[]; compare?: string; highlight?: string; children?: ReactNode;
}) {
  const plain = words.map(word => word.replace(/[!\u0301]/gu, ''));
  return <div className="beside">
    <Writing upper={upper} pair={joins[0]} words={plain} />
    <div>
      {compare && <Script text={compare} />}
      <Trace lines={joins} />
      {children}
      <div className="row">{words.map(word => <Script key={word} text={word} highlight={highlight} />)}</div>
      <Trace lines={words} />
    </div>
  </div>;
}

export function HearLetter({ clips, letters, answers }: { clips: Clip[]; letters: string; answers: number[] }) {
  return <div className="cards ear">{clips.map((clip,i) =>
    <Question key={clip.id} number={i+1} heard={reading(clip)} options={[...letters]} answer={answers[i]} example={clip} />)}</div>;
}

export function Sequence({ lines, children }: { lines: Clip[]; children: ReactNode }) {
  const [picked, choose] = useState<number[]>([]);
  const done = picked.length === lines.length;
  const key = [3, 5, 1, 6, 2, 4];
  return <fieldset className="question order">
    <legend>1.</legend>
    {lines.map(({ id, uk }, i) => <button className="choice" type="button" key={id}
      disabled={picked.includes(i+1)} onClick={() => choose([...picked, i+1])}>{i+1}. <span lang="uk">{uk}</span></button>)}
    <div className="row">
      <output>{picked.join(' → ')}</output>
      <button type="button" disabled={!picked.length} onClick={() => choose(picked.slice(0,-1))}>Undo</button>
      <button type="button" disabled={!picked.length} onClick={() => choose([])}>Reset</button>
    </div>
    {done && <div role="status" className="feedback">
      <strong>{picked.every((n,i) => n === key[i]) ? '✓ Correct' : 'Try again'}</strong>
      <p>{key.join(' → ')}</p>{children}
    </div>}
  </fieldset>;
}

// The two identical vowels in a word must be separate, addressable choices.
function Stress({ clip, number, explanation }: { clip: Clip; number: number; explanation: string }) {
  const [picked, choose] = useState<number>();
  const done = picked !== undefined;
  const answer = clip.uk.indexOf('\u0301') - 1;
  return <fieldset className="question stress">
    <legend>{number}.</legend>
    <Turn exchange={reading(clip)} hidden={!done} />
    <span lang="uk">{[...clip.uk.replace('\u0301', '')].map((letter,i) =>
      /[аеєиіїоуюя]/iu.test(letter) ? <button className="choice" type="button" key={i} aria-pressed={i === picked}
        data-result={done && i === answer ? 'right' : i === picked ? 'wrong' : ''}
        onClick={() => choose(i)}>{letter}</button> : letter)}</span>
    {done && <div className="feedback" role="status">
      <strong>{picked === answer ? '✓ Correct' : 'Try again'}</strong>
      <div><Line clip={clip} help="repeat" mark="stress" /> — {explanation}</div>
    </div>}
  </fieldset>;
}

export function Stresses() {
  const entries: [Clip,string][] = [
    [c.toRepeat,'the first и'], [c.repeat,'і'], [c.live,'the first и'], [c.living,'у'],
    [c.kyievi,'и'], [printed(c.ukraine),'ї'], [c.goodbye,'а'],
  ];
  return <div className="cards ear">{entries.map(([clip, explanation], i) =>
    <Stress key={clip.id} clip={clip} number={i+1} explanation={explanation} />)}</div>;
}

// The learner taps the beat without starting a recording or revealing a meaning.
export function AccentCaption({ text }: { text: string }) {
  const [marked, setMarked] = useState<number[]>([]);
  return <div className="accents">{text.split(/(\s+)/).map((word,i) => {
    const accent = word.indexOf('\u0301') - 1;
    if (accent < 0) return word;
    const active = marked.includes(i);
    return <button type="button" className="word" key={i} aria-pressed={active}
      onClick={() => setMarked(active ? marked.filter(index => index !== i) : [...marked,i])}>
      {active ? <>{word.slice(0,accent)}<mark>{word.slice(accent,accent+2)}</mark>{word.slice(accent+2)}</> : word}
    </button>;
  })}</div>;
}

export function Dictation() {
  const clips = [c.pleased, c.isSchool, c.dictation, c.ukraine, c.liveKyiv, c.liveOdesa];
  return <div className="cards dictation">{clips.map((clip,i) => <div key={clip.id}>
    <div className="row"><b>{i+1}.</b><Turn exchange={reading(clip)} hidden listenLabel={'Listen ' + (i+1)} /></div>
    <BlankPad /><Attempt><Script text={clip.uk} quiz /><Line clip={clip} /></Attempt>
  </div>)}</div>;
}

export function AlbumQuestions({ children }: { children: ReactNode }) {
  const questions: [Clip, Clip[], number][] = [
    [c.cityChoice, [c.kyiv, printed(c.odesa,'Оде́са.')], 0],
    [c.whoOleh, [printed(c.friend,'Друг.'), printed(c.dad,'Та́то.')], 0],
    [c.whereSchool, [c.schoolHere, c.schoolThere], 0],
    [c.whereShop, [c.shopHere, c.shopThere], 1],
  ];
  return <div className="cards"><SetWithKey count={4} model={children}>
    {questions.map(([prompt, options, answer], i) => <Question key={prompt.id} number={i+1} prompt={<span lang="uk">{prompt.uk}</span>} options={options} answer={answer} />)}
  </SetWithKey></div>;
}
