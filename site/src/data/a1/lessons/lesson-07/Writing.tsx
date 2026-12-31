import { Fragment } from 'react';
import { Part, Subheading } from '../../../../trail-post/lesson/Progress';
import { handwritingText } from '../../../../components/letterStrokes';
import Handwriting, { BlankPad } from '../../../../components/Handwriting';
import { Joined, Trace } from '../../../../trail-post/lesson/LetterPractice';
import { Attempt, CoverWords } from '../../../../trail-post/lesson/Practice';
import { Turn, type Clip } from '../../../../trail-post/lesson/Speech';
import { lines as l, reading } from './sounds';
import { Cue, inline, word } from './Practice';
import { Tile, type Subject } from './Pictures';

const pairs = [l.entrance, l.exit];
const hours = [l.open, l.closed];
const places = [l.metro, l.restaurant, l.restroom];

function heading(clips: Clip[]) {
  return <>{inline(l.handwriting)}: {clips.map((clip, i) =>
    <Fragment key={clip.id}>{i > 0 && ' '}
      <span className="keep">{inline(clip, word(clip))}{i < clips.length - 1 && ','}</span>
    </Fragment>)}</>;
}

function Practice({ clips, joins, twice }: { clips: Clip[]; joins: string[]; twice?: boolean }) {
  return <>
    <Trace lines={joins} />
    <div className="trace">{clips.map(clip => {
      const model = handwritingText(word(clip));
      return <div key={clip.id} className="pen">
        <b lang="uk">{model}</b>
        <Handwriting lines={[model]} copy={model} />
        {twice && <Handwriting lines={[]} copy={model} />}
      </div>;
    })}</div>
  </>;
}

export function Dictation() {
  const answers = [l.exit, l.entrance, l.dictation];
  return <Part id="dictation" title={heading(pairs)}>
    <CoverWords cover="Hide words" uncover="Show words">
      <p>In {inline(l.entrance, word(l.entrance))}, the pen goes straight from <b>в</b> to <b>х</b>. In {inline(l.exit, word(l.exit))}, finish both strokes of <b>и</b> before joining it to <b>х</b>. Dot the <b>і</b> in both words. Leave out the stress marks in your handwriting.</p>
      <div className="row">{pairs.map(clip => <Joined key={clip.id} text={word(clip)} highlight="и" />)}</div>
      <p><Cue action="write" /> Trace each word once. Then write it twice without tracing.</p>
      <Practice clips={pairs} joins={['вх', 'вих', 'хід']} twice />
      <div className="row"><Cue action="listen" /><Cue action="write" /></div>
      <p>Practise <b>В</b>, {inline(l.here)}, {inline(l.vowelA)}, {inline(l.there)}.</p>
      <Trace lines={['В', 'тут', 'а', 'там']} />
    </CoverWords>
    <p>Cover the words. Write what you hear in joined letters. Start each line with a capital and end with a period.</p>
    {answers.map((line, i) => <div className="dictated" key={line.id}>
      <div className="row">{i + 1}. <Turn exchange={reading(line)} hidden listenLabel={'Listen ' + (i + 1)} /></div>
      <BlankPad />
      {i === 2 && <BlankPad />}
    </div>)}
    <Attempt answers>
      {answers.map((line, i) => <div key={line.id} className="beside">
        <div className="row">{i + 1}. <Turn exchange={reading({ ...line, uk: handwritingText(line.uk) })} /></div>
        {i === 2 ? <div><Joined quiz text="Вхід тут," highlight="Вх" /><Joined quiz text="а вихід там." highlight="вих" /></div>
          : <Joined quiz text={line.uk} />}
      </div>)}
      <p>Check the extra <b>и</b>, the dots over <b>і</b> and the loops below the line.</p>
    </Attempt>
  </Part>;
}

export function OpeningHours() {
  return <Part id="write-hours" title={heading(hours)}>
    <CoverWords cover="Hide words" uncover="Show words">
      <p>Follow the loop of <b>д</b> below the line and back up towards <b>ч</b>. In the other word, move straight from {inline(l.vowelA)} to <b>ч</b>.</p>
      <p>From <b>ч</b> onwards, the two words are identical.</p>
      <div className="prefixes">
        <Joined text={word(l.open)} highlight="від" />
        <Joined text={word(l.closed)} highlight="за" />
      </div>
      <p><Cue action="write" /> Trace, then write each word yourself.</p>
      <Practice clips={hours} joins={['дч', 'ач', 'чи', 'ин', 'не', 'ен', 'но']} />
    </CoverWords>
    <p>Cover both words. Write each sign in joined letters. Start with a capital.</p>
    {(['locked', 'shop'] as const).map((subject, i) => <div className="reference sign-pad" key={subject}>
      <Tile subject={subject} blank />
      <div>{i + 1}. <BlankPad /></div>
    </div>)}
    <Attempt>
      <div className="trace">{[l.closed, l.open].map((clip, i) => <div key={clip.id}>
        <Tile subject={i ? 'shop' : 'locked'} label={clip.uk} />
        <div className="row">{i + 1}. {inline(clip, handwritingText(clip.uk.slice(0, -1)))}</div>
      </div>)}</div>
      <p>Check the beginnings and count the letters: eight in {inline(l.closed, word(l.closed))}, nine in {inline(l.open, word(l.open))}.</p>
    </Attempt>
  </Part>;
}

export function WritePlaces() {
  return <>
    <Subheading>{heading(places)}</Subheading>
    <p>Watch <b>р</b> and <b>у</b> dip below the line. Count the three downstrokes in <b>т</b>.</p>
    <div className="row">{places.map((clip, i) =>
      <Joined key={clip.id} text={word(clip)} highlight={['тр', 'ст', 'уа'][i]} />)}</div>
    <p><Cue action="write" /> Trace each word, then write it once.</p>
    <Practice clips={places} joins={['тр', 'ро', 'ст', 'ра', 'уа', 'ал', 'ле']} />
    <p>Check your joins against the models.</p>
  </>;
}

const signs: [Subject, string, Clip][] = [
  ['enter', 'Entrance', l.entrance], ['metro', 'Metro', l.metro], ['restaurant', 'Restaurant', l.restaurant],
  ['shop', 'Open', l.open], ['restroom', 'Restroom', l.restroom], ['leave', 'Exit', l.exit], ['shutters', 'Closed', l.closed],
];

export function SevenSigns() {
  return <Part id="seven" title={<><Cue action="write" /> <Cue action="read" /></>}>
    <p>Write seven signs from memory in joined letters. Start each with a capital. Read them aloud.</p>
    <div className="signs">{signs.map(([subject, hint], i) => <div className="sign-line reference" key={subject}>
      <Tile subject={subject} /><div>{i + 1}. {hint} — <BlankPad /></div>
    </div>)}</div>
    <Attempt>
      <div className="signs">{signs.map(([subject, , clip], i) => <div key={subject} className="sign-line reference">
        <Tile subject={subject} />
        <div><Joined text={clip.uk.slice(0, -1)} quiz /><div className="row">{i + 1}. <Turn exchange={reading(clip)} help="repeat" /></div></div>
      </div>)}</div>
      <p>Compare your spelling and joins with the handwritten examples. Listen for the stressed syllable in each word. Write any signs you missed again.</p>
    </Attempt>
  </Part>;
}
