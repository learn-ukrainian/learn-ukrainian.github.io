import type { ReactNode } from 'react';
import { Question } from '../../../../trail-post/lesson/Practice';
import { Badge, Line, Turn, directions, type Clip, type Exchange, type Speaker } from '../../../../trail-post/lesson/Speech';
import { lines as l, reading } from './sounds';

export const { Cue, Repeat } = directions(l);
export const inline = (clip: Clip, text = clip.uk) => <Line clip={clip} text={text} help="known" />;
export const word = (clip: Clip) => clip.uk.replace(/\.$/, '').toLowerCase();
export const sign = (clip: Clip) => word(clip).toUpperCase();

export function Choose({ first = false, listen = false }: { first?: boolean; listen?: boolean }) {
  return <div className="row">
    <Cue action={listen ? 'listen' : 'read'} />
    <b className="cue" lang="uk">Ви́беріть.</b>
    {first && <small>— Read. Choose.</small>}
  </div>;
}

export function Reader({ clips, pause }: { clips: Clip[]; pause?: boolean }) {
  return <div className="reader">{clips.map(line =>
    <Turn key={line.id} exchange={reading(line)} help="repeat" pause={pause} />)}</div>;
}

function Gap({ role }: { role?: Speaker }) {
  return <span className="gap">
    <span className="mic" role="img" aria-label="Your turn">🎙️</span>
    {role && <Badge person={role} />} __________
  </span>;
}

// These prompts stay visible while the learner speaks. The model lives in a separate Attempt.
export function Prompt({ exchange, role, first }: { exchange: Exchange; role?: Speaker; first?: boolean }) {
  return <div className="dialogue">
    {first && <Gap role={role} />}
    <Turn exchange={exchange} help="test" reply={!first && <Gap role={role} />} />
  </div>;
}

export function Table({ rows }: { rows: ReactNode[][] }) {
  return <table><tbody>{rows.map((row, i) => <tr key={i}>{row.map((cell, j) =>
    <td key={j}>{cell}</td>)}</tr>)}</tbody></table>;
}

export function Stress({ number, clip }: { number: number; clip: Clip }) {
  const text = word(clip);
  const vowels = text.match(/[аеєиіїоуюя]/g)!;
  const answer = text.slice(0, text.indexOf('\u0301')).match(/[аеєиіїоуюя]/g)!.length - 1;
  return <Question number={number} heard={reading(clip)} prompt={text.replace('\u0301', '')}
    options={vowels.map((letter, i) => vowels.indexOf(letter) === vowels.lastIndexOf(letter)
      ? letter : letter + '₁₂₃₄'[i])} answer={answer}
    pattern={vowels.map((_, i) => i === answer ? '●' : '○').join(' ')}
    answerInKey explanation={text + ' — ' + vowels[answer]} />;
}
