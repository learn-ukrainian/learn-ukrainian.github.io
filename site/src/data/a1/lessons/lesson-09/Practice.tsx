import { useState } from 'react';
import { Attempt } from '../../../../trail-post/lesson/Practice';
import { BlankPad, Joined, Trace } from '../../../../trail-post/lesson/LetterPractice';
import { Line, Turn } from '../../../../trail-post/lesson/Speech';
import { HANDWRITING_HEIGHT, HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import { Photo } from './Meetup';
import { say, turn, type Id } from './sounds';

const plain = (s: string) => s.replaceAll('\u0301', '');

export function Card({ lines }: { lines: string[] }) {
  return <div className="paper-card">{lines.map(line =>
    <Joined key={line} text={line} quiz stress={false} />)}</div>;
}

export function Captions({ matched = false }: { matched?: boolean }) {
  return <div className="cards captions">{(['line-185', 'line-187'] as const).map((id, i) =>
    <div key={id}>
      {matched && <Photo subject={i ? 'sea' : 'city'} />}
      <Card lines={say(id).uk.split(/(?<=\.) /)} />
      {matched && <Turn exchange={turn(id)} first help="repeat" />}
    </div>)}</div>;
}

export function Joins({ pair, word }: { pair: string; word: string }) {
  return <div className="blends">
    <div className="two"><Joined text={pair} /><Joined text={word} /></div>
    <Trace lines={[pair, plain(word)]} />
  </div>;
}

// Highlight only the prefix in the joined model, never a later occurrence of the same letter.
function Prefix({ text, prefix }: { text: string; prefix: string }) {
  const bare = plain(text);
  const at = bare.indexOf(prefix);
  const start = layoutHandwriting(bare.slice(0, at)).strokes.length;
  const end = layoutHandwriting(bare.slice(0, at + prefix.length)).strokes.length;
  const { strokes, width } = layoutHandwriting(bare);
  return <svg viewBox={`0 0 ${width} ${HANDWRITING_HEIGHT}`} role="img" aria-label={`Joined handwriting: ${bare}`}>
    <path d={`M0 36H${width}M0 60H${width}`} stroke="#9bc3e6" />
    <g transform={HANDWRITING_SLANT} fill="none" strokeLinecap="round" strokeLinejoin="round" strokeWidth="2.8">
      {strokes.map(({ d, x }, i) => <path key={i} d={d} transform={`translate(${x} 0)`}
        stroke={i >= start && i < end ? '#ad3923' : '#12305c'} />)}
    </g>
  </svg>;
}

export function Reminder({ complete = false }: { complete?: boolean }) {
  const words = ['відчи́нено', 'зачи́нено'];
  const prefixes = ['від', 'за'];
  if (complete) return <div className="paper-card">{(['read-68', 'read-69'] as const).map((id, i) =>
    <Prefix key={id} text={say(id).uk} prefix={prefixes[i]} />)}</div>;
  return <>
    <div className="two">{words.map((word, i) => <div key={word}>
      <strong lang="uk"><mark>{prefixes[i]}</mark>{word.slice(prefixes[i].length)}</strong>
      <Prefix text={word} prefix={prefixes[i]} />
    </div>)}</div>
    <Trace lines={words.map(plain)} />
  </>;
}

export function Dictation({ ids }: { ids: Id[] }) {
  return <div className="dictation">
    <div>{ids.map(id => <div key={id}>
      <Turn exchange={turn(id)} hidden /><BlankPad />
    </div>)}</div>
    <Attempt answers>
      <div className="two">{ids.map((id, i) => <div key={id}>
        <Turn exchange={turn(id)} />
        {ids[0] === 'line-909' && <Prefix text={plain(say(id).uk).toLowerCase().slice(0, -1)} prefix={i ? 'в' : 'ви'} />}
      </div>)}</div>
    </Attempt>
  </div>;
}

const captions = [
  ['cinema', 'line-362', 'Кіно́'],
  ['school', 'line-366', 'Чолові́к'],
  ['restaurant', 'line-326', 'Мале́нький'],
  ['phone', 'line-374', 'Телефо́н'],
  ['city', 'line-378', 'Столи́ця'],
] as const;

// Keep the surrounding stress marks. Only the vowel being tested loses its accent.
export function Stress() {
  const [index, select] = useState(0);
  const [picks, choose] = useState<Record<number, number[]>>({});
  const attempts = picks[index] ?? [];
  const picked = attempts.at(-1);
  const [subject, id, answer] = captions[index];
  const exchange = turn(id);
  const sentence = exchange.line.uk;
  const start = sentence.toLowerCase().indexOf(answer.toLowerCase());
  const word = plain(sentence.slice(start, start + answer.length));
  const vowels = [...word.matchAll(/[аеєиіїоуюя]/giu)].map(m => m.index);
  const correct = answer.indexOf('\u0301') - 1;
  const locked = picked === correct;
  const done = locked || attempts.length === 2;
  const pick = (i: number) => {
    if (!locked) choose({ ...picks, [index]: [...attempts.slice(0, 1), i] });
  };
  return <fieldset className="question stress">
    <legend>{index + 1} / {captions.length}</legend>
    <div className="beside reference">
      <figure><Photo subject={subject} /></figure>
      <div>
        <Turn hidden exchange={exchange} />
        <p lang="uk">{sentence.slice(0, start)}<mark>{[...word].map((letter, i) => vowels.includes(i) ?
          <button type="button" className="choice" key={i} aria-pressed={picked === i} aria-disabled={locked}
            aria-label={`${letter}, ${vowels.indexOf(i) + 1}`}
            onClick={() => pick(i)}>{letter}</button> : letter)}</mark>{sentence.slice(start + answer.length)}</p>
        {attempts.length === 1 && !locked && <div className="feedback" role="status">
          <strong>Try again</strong>{' '}
          <button type="button" onClick={() => pick(attempts[0])}>Show the answer</button>
        </div>}
        {done && <div className="feedback" role="status">
          <strong>{locked ? '✓ Correct' : 'Try again'}</strong>{' '}
          <button type="button" className="retry" onClick={() => choose({ ...picks, [index]: [] })}>↻ Retry</button>
          <p lang="uk">{answer} — {word[correct]}, {vowels.indexOf(correct) + 1}.</p>
          <Line clip={exchange.line} />
        </div>}
      </div>
    </div>
    <div className="row">
      <button type="button" disabled={!index} onClick={() => select(index - 1)}>← Back</button>
      {index + 1 < captions.length && <button type="button" className="action" disabled={!done} onClick={() => select(index + 1)}>Next →</button>}
    </div>
  </fieldset>;
}
