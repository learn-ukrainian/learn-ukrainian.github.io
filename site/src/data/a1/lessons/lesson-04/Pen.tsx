import { Part, Subheading } from '../../../../trail-post/lesson/Progress';
import { Fragment, useState, type ReactNode } from 'react';
import { BlankPad, Joined, Trace, Writing } from '../../../../trail-post/lesson/LetterPractice';
import { Attempt } from '../../../../trail-post/lesson/Practice';
import { Line, Turn } from '../../../../trail-post/lesson/Speech';
import { c, read } from './sounds';
import { Cue, Drill, PracticePanel } from './Practice';

export function Script({ text, highlight = '' }: { text: string; highlight?: string }) {
  return (
    <div className="script">
      {text.split(/(?<=[.!?]) /).map((part, i) => (
        <div key={i}>
          <Joined quiz text={part} highlight={highlight} />
        </div>
      ))}
    </div>
  );
}

export function Pen({
  upper,
  pair,
  text,
  guidance,
  more = [],
  children,
}: {
  upper?: string;
  pair?: string;
  text: string;
  guidance?: string;
  more?: string[];
  children?: ReactNode;
}) {
  const [open, set] = useState(false);
  const items = text.split(' · ');
  const words = items.filter((item) => item.length > 1 && !item.includes(' ')).map((item) => item.replaceAll('\u0301', ''));
  return (
    <div className="writing">
      <Cue action="write" />
      {guidance && <p>{guidance}</p>}
      <details name="writing" onToggle={(event) => set(event.currentTarget.open)}>
        <summary lang="uk">{text}</summary>
        {open && (
          <>
            {upper && pair && <Writing upper={upper} pair={pair} words={words} />}
            {children}
            <Trace lines={Array.from(new Set([...more, ...items]))} />
            <Blank />
          </>
        )}
      </details>
    </div>
  );
}

export function Blank() {
  return (
    <div className="blank">
      <BlankPad />
    </div>
  );
}

const copy = [c.greetName, c.hisFriend, c.pair, c.findYou, c.shopLunch];
const dictation = [c.hisPhoto, c.iHere, c.thisFriend, c.lunch, c.whereShop];

export function Notebook() {
  const [mark, set] = useState('');
  const [checked, check] = useState(false);
  return (
    <Part
      id="notebook"
      title={
        <>
          ✍️ <span lang="uk">Б б · З з · Г г · Й й · Я я · ь</span>
        </>
      }
    >
      <p>
        Compare the printed and handwritten forms of the six letters. Look for the curved mark above <b lang="uk">й</b> and the loop below
        the line in handwritten <b lang="uk">з</b>.
      </p>
      <div className="row letter-strip">
        {['Б б', 'З з', 'Г г', 'Й й', 'Я я', 'ь'].map((pair) => (
          <Joined key={pair} text={pair} highlight={pair.slice(-1)} />
        ))}
      </div>
      <Subheading>
        <Cue action="read" />
      </Subheading>
      <p>Read the five handwritten lines aloud. Then listen and check.</p>
      <ol className="notebook">
        {copy.map((line) => (
          <li key={line.id}>
            <Script text={line.uk} highlight={mark} />
            {checked && <Turn exchange={read(line)} />}
          </li>
        ))}
      </ol>
      <button className="action" type="button" onClick={() => check(!checked)} aria-expanded={checked}>
        {checked ? 'Read again' : 'Check my reading'}
      </button>
      {checked && (
        <>
          <p>
            Find{' '}
            {Array.from('бзгйяь').map((letter, i) => (
              <Fragment key={letter}>
                {i === 5 ? ' and ' : i ? ', ' : ''}
                <button type="button" lang="uk" aria-pressed={mark === letter} onClick={() => set(mark === letter ? '' : letter)}>
                  {letter}
                </button>
              </Fragment>
            ))}{' '}
            in the handwriting. Look for a capital <b lang="uk">Я</b> in the fourth line. Compare any letters you found tricky with the
            printed text.
          </p>
          {mark && <Joined text={mark === 'я' ? 'Я я' : mark} highlight={mark} />}
        </>
      )}
      <Pen text="бр · зі · ази · як" more={['до́брий', 'дру́зі', 'магази́н', 'Як тебе́ зва́ти?']}>
        <p lang="uk">до́брий · дру́зі · магази́н · Як тебе́ зва́ти?</p>
        <p>
          Start with <b lang="uk">зі</b>. If the other joins already feel easy, go straight to the words.
        </p>
      </Pen>
      <Subheading>
        <Cue action="listen" /> <Cue action="write" />
      </Subheading>
      <PracticePanel title="Write what you hear in cursive. You’ll hear each item twice. Leave a space between words. You can omit the stress marks in your notebook.">
        <ol className="dictation">
          {dictation.map((line, i) => (
            <li key={line.id}>
              <div className="row">
                {i + 1}. <Drill lines={[line, line]} hidden />
              </div>
              <Blank />
            </li>
          ))}
        </ol>
        <Attempt answers>
          {dictation.map((line) => (
            <div key={line.id} className="beside">
              <Line clip={line} />
              <Script text={line.uk} highlight="гзі" />
              <Trace lines={[line.uk]} />
            </div>
          ))}
        </Attempt>
      </PracticePanel>
    </Part>
  );
}
