import { useState } from 'react';
import { lines, cues, shuffled } from './source';
import { Picture, Text, Line } from './Reading';
import { usePlayer } from './Speech';
import { useStep } from './place';
import { Spelling } from './Letters';

type Exercise = {
  answer: number;
  right?: number;
  wrong: number;
  options?: string[];
  key?: number;
};
const letters = Array.from('РЕСТОРАН');
const signs = ['the taxi', 'the museum', 'the restaurant', 'the chemist’s', 'coffee'];
const numbers = ['one', 'two', 'three', 'four'];
const pictures = ['the atom', 'the poppy', 'the cocoa', 'the eye'];
const family = ['Mum', 'Dad'];
export const exercises: Record<number, Exercise> = {
  135: { answer: 137, right: 138, wrong: 139 },
  141: { answer: 143, right: 144, wrong: 145 },
  147: { answer: 149, right: 150, wrong: 151 },
  423: { answer: 424, right: 425, wrong: 426, options: letters },
  428: { answer: 429, right: 430, wrong: 431, options: letters },
  433: { answer: 434, right: 435, wrong: 436, options: letters },
  454: { answer: 456, wrong: 457, options: signs, key: 1 },
  461: { answer: 462, wrong: 463, options: signs, key: 0 },
  542: { answer: 544, wrong: 545, options: numbers, key: 2 },
  548: { answer: 549, wrong: 550, options: numbers, key: 2 },
  565: { answer: 566, right: 567, wrong: 568, options: pictures, key: 0 },
  570: { answer: 571, right: 572, wrong: 573, options: pictures, key: 1 },
  575: { answer: 576, right: 577, wrong: 578, options: pictures, key: 2 },
  580: { answer: 581, right: 582, wrong: 583, options: pictures, key: 3 },
  636: { answer: 638, wrong: 639, options: ['a cat', 'a whale', 'a corner'], key: 1 },
  641: { answer: 642, wrong: 643, options: ['a castle', 'a lock'], key: 1 },
  645: { answer: 646, wrong: 647, options: ['at the beginning', 'at the end'], key: 1 },
  709: { answer: 710, wrong: 711, options: ['telling', 'asking'] },
  792: { answer: 793, wrong: 794, options: family },
  796: { answer: 797, wrong: 798, options: family },
  819: { answer: 821, right: 822, wrong: 823 },
  825: { answer: 827, right: 828, wrong: 829 },
  831: { answer: 833, right: 834, wrong: 835 },
  967: { answer: 969, right: 970, wrong: 971 },
  973: { answer: 975, right: 976, wrong: 977 },
};

const body = (n: number) => lines[n].slice(lines[n].indexOf(': ') + 2);
export function Question({ n }: { n: number }) {
  const { answer, right, wrong, options, key } = exercises[n];
  const choices =
    options ??
    body(n + 1)
      .split(' / ')
      .map((s) => s.replace('▶ ', ''));
  const [order] = useState(() => {
    const ids = choices.map((_, i) => i);
    // Keep the letters in the order they appear on the sign.
    return options === letters ? ids : shuffled(ids);
  });
  const [step, set] = useStep(n);
  const picked = step - 1;
  const correct = (i: number) =>
    n === 147 || (key === undefined ? choices[i] === body(answer).replaceAll('*', '') : key === i);
  const success = step > 0 && correct(picked);
  const player = usePlayer();
  const isMatch = options === pictures;
  // An answer cue can immediately follow its prompt. Never attach it to a choice.
  const choiceAudio = lines[n + 1].startsWith('Choices:') ? cues[n + 1] : undefined;
  function choose(i: number) {
    const sample = choiceAudio?.[i];
    if (sample) player.play([sample]);
    else if (correct(i) && cues[answer]) player.play(cues[answer]);
    else player.stop();
    set(i + 1);
  }
  const note = n === 147 && picked === 1 ? wrong : success ? right : wrong;
  return (
    <section className="question" data-question={n} aria-labelledby={'prompt-' + n}>
      <div id={'prompt-' + n}>
        {options === signs ? <Spelling n={n} /> : <Line n={n} silent={isMatch} />}
      </div>
      {lines[n + 1].startsWith('Hint:') && <Line n={n + 1} />}
      <div className={'choices ' + (isMatch ? 'pairs' : options === letters ? 'letters' : '')}>
        {order.map((i) => {
          const sample = choiceAudio?.[i];
          return (
            <button
              key={i}
              className={picked === i ? (success ? 'correct' : 'retry') : ''}
              onClick={() => choose(i)}
              lang={sample || options === letters ? 'uk' : 'en'}
              aria-pressed={i === picked}
            >
              {sample && <span aria-hidden="true">▶ </span>}
              {isMatch ? (
                <Picture n={563} which={(['atom', 'poppy', 'cocoa', 'eye'] as const)[i]} />
              ) : (
                choices[i]
              )}
            </button>
          );
        })}
      </div>
      <div role="status" aria-atomic="true">
        {step > 0 && (
          <div className={'response ' + (success ? 'yes' : 'no')}>
            <strong data-ui="">{success ? 'Correct' : 'Try again'}</strong>
            {success && (!right || isMatch) && <Line n={answer} text={body(answer)} />}
            {note && <Line n={note} text={body(note)} />}
          </div>
        )}
      </div>
    </section>
  );
}
