import { useState } from 'react';
import { Sound } from './Sound';
import { dialogue } from './words';

export function Conversation() {
  const [heard, setHeard] = useState<string[]>([]);
  const lines = dialogue.map(turn => turn.lines.map(([uk]) => uk).join(' '));
  const all = lines.join(' ');
  return <>
    <Sound line={all} done={() => setHeard(lines)}>Whole conversation</Sound>
    {dialogue.map(({ speaker, lines: turns }, i) => {
      const line = lines[i];
      return <div className="turn" key={i}>
        <Sound line={line} done={() => setHeard(previous => [...previous, line])}>{speaker}</Sound>
        <div>{turns.map(([uk, en]) => <div key={uk}>
          {heard.includes(line) && <b lang="uk">{uk} </b>}{en}
        </div>)}</div>
      </div>;
    })}
  </>;
}

export function Repeat() {
  const [phase, setPhase] = useState('Listen');
  return <div className="repeat">
    <Sound line="Приві́т!" time={seconds => { if (seconds >= 0) setPhase('Listen'); }}
      done={() => setPhase('Your turn')}>Speaker</Sound>
    <div role="status">
      {phase === 'Your turn' && <div className="pause" onAnimationEnd={() => setPhase('Model')}>Your turn</div>}
      {phase === 'Model' && <>
        <Sound line="Приві́т!" /> · Hi!
        <p>The second part of the greeting stands out more clearly than the first.</p>
      </>}
    </div>
  </div>;
}
