import { useState } from 'react';
import { Script, plain } from './Practice';
import { Sound, Text } from './Sound';
import { letters, reading } from './words';

export function Pair({ pair }: { pair: string }) {
  const capitals = pair.split(' ');
  return <>
    <h3 lang="uk">{capitals.map(c => c + ' ' + c.toLowerCase()).join(' · ')}</h3>
    <table><thead><tr><th>In print</th><th>A close English sound</th></tr></thead>
      <tbody>{capitals.map(capital => {
        const [label, cue] = letters.find(([label]) => label.startsWith(capital))!;
        return <tr key={capital}><td lang="uk"><b>{label}</b></td><td><Text>{cue}</Text></td></tr>;
      })}</tbody>
    </table>
  </>;
}

export function Read({ word }: { word: typeof reading[number] }) {
  const [active, setActive] = useState(-1);
  const lower = plain(word.uk);
  return <div className="read">
    {[lower.toUpperCase(), lower].map(line => <div key={line} className="letters" lang="uk">
      {[...line].map((letter, i) => <span key={i} data-lit={i === active}>{letter}</span>)}
    </div>)}
    <Sound line={word.uk} time={seconds => setActive(word.starts.findLastIndex(start => seconds >= start))} />
    {' · '}{word.en}
  </div>;
}

// Sound windows in the example recordings, in seconds. The soft sign shares the preceding consonant.
const windows: Record<string, [number, number]> = {
  А: [0.13, 0.31], Б: [0.04, 0.18], В: [0.04, 0.17], Г: [0.04, 0.17], Ґ: [0.16, 0.33],
  Д: [0.03, 0.16], Е: [0.12, 0.32], Є: [0.12, 0.51], Ж: [0.21, 0.34], З: [0.02, 0.19],
  И: [0.18, 0.37], І: [0.19, 0.38], Ї: [0.05, 0.37], Й: [0.04, 0.16], К: [0.03, 0.14],
  Л: [0.12, 0.31], М: [0.04, 0.13], Н: [0.55, 0.68], О: [0.51, 0.76], П: [0.03, 0.14],
  Р: [0.04, 0.14], С: [0.04, 0.2], Т: [0.03, 0.1], У: [0.1, 0.28], Ф: [0.04, 0.17],
  Х: [0.46, 0.65], Ц: [0.55, 0.81], Ч: [0.04, 0.22], Ш: [0.03, 0.2], Щ: [0.62, 0.86], Ь: [0.32, 0.49], Ю: [0.05, 0.32], Я: [0.04, 0.48],
};

function Example({ entry }: { entry: typeof letters[number] }) {
  const [lit, setLit] = useState(false);
  const [pair, cue, marked, meaning] = entry;
  const [before, mark, after] = marked.split('**');
  const range = windows[pair[0]];
  return <tr>
    <td><b lang="uk">{pair}</b><Script text={pair} /></td>
    <td><Text>{cue}</Text></td>
    <td>
      <Sound line={before + mark + after} time={seconds => setLit(range && seconds >= range[0] && seconds < range[1])}>
        <span lang="uk">{before}<b data-lit={lit}>{mark}</b>{after}</span>
      </Sound>
      <div>{meaning}</div>
    </td>
  </tr>;
}

export function Alphabet() {
  return <table className="reference">
    <thead><tr><th>Letter card, in print and by hand</th><th>A close English sound</th><th>Word and meaning</th></tr></thead>
    <tbody>{letters.map(entry => <Example key={entry[0]} entry={entry} />)}</tbody>
  </table>;
}
