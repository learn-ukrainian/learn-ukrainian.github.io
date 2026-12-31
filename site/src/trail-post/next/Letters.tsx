import { useState } from 'react';
import { HandSample } from '../../data/a1/next/lesson-01/hand';
import { letterImage } from '../../components/letterStrokes';
import { alphabetRows } from './alphabet';
import { lines } from './source';
import { Text } from './Reading';
import { usePlayer } from './Speech';

function Card({ index }: { index: number }) {
  const [capital, small, , video] = alphabetRows[index];
  const print = capital + ' ' + small;
  return (
    <div className="card">
      {'АМОТУК'.includes(capital) ? (
        <HandSample text={print} />
      ) : (
        <img alt={'Handwriting for ' + print} src={letterImage(print)} />
      )}
      <p>
        <Text n={1124 + index} silent />
      </p>
      <a target="_blank" rel="noreferrer" href={'https://www.youtube.com/watch?v=' + video}>
        Video · Anna Ohoiko ↗ <small>(online)</small>
      </a>
    </div>
  );
}

export function Spelling({ n }: { n: number }) {
  const grid = n === 445;
  const [chosen, set] = useState(-1);
  const { stop } = usePlayer();
  const letters = grid
    ? lines[n].slice(0, -1).split(', ')
    : Array.from(lines[n].replaceAll('*', ''));
  return (
    <>
      <div className={grid ? 'alphabet' : 'letters'} data-line={n} lang="uk">
        {letters.map((letter, i) => (
          <button
            key={i}
            aria-expanded={chosen === i}
            onClick={() => {
              stop();
              set(chosen === i ? -1 : i);
            }}
          >
            {letter}
          </button>
        ))}
      </div>
      {chosen >= 0 && (
        <Card
          key={chosen}
          index={alphabetRows.findIndex(([capital]) => capital === letters[chosen][0])}
        />
      )}
    </>
  );
}

export function Directory() {
  const [chosen, set] = useState(-1);
  const { stop } = usePlayer();
  return alphabetRows.map(([capital], i) => (
    <div key={capital}>
      <button
        className="entry"
        aria-expanded={chosen === i}
        onClick={() => {
          stop();
          set(i === chosen ? -1 : i);
        }}
      >
        <Text n={1124 + i} silent />
      </button>
      {chosen === i && <Card index={i} />}
    </div>
  ));
}
