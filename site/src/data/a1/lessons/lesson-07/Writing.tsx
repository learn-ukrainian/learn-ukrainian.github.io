import { useEffect, useState, type ReactNode } from 'react';
import Handwriting, { BlankPad } from '../../../../components/Handwriting';
import { Joined, Trace } from '../../../../trail-post/lesson/LetterPractice';
import { Attempt } from '../../../../trail-post/lesson/Practice';
import { Turn, type Clip } from '../../../../trail-post/lesson/Speech';
import { lines as l, reading } from './sounds';
import { Cue, inline, word } from './Practice';
import { Tile, type Subject } from './Pictures';

const pairs = [l.entrance, l.exit];
const hours = [l.open, l.closed];
const places = [l.metro, l.restaurant, l.restroom];

function Heading({ clips }: { clips: Clip[] }) {
  return <>{inline(l.handwriting)}: {clips.map((clip, i) =>
    <span key={clip.id}>{i > 0 && ', '}{inline(clip, word(clip))}</span>)}</>;
}

function Practice({ clips, joins, twice }: { clips: Clip[]; joins: string[]; twice?: boolean }) {
  return <>
    <Trace lines={joins} />
    <div className={twice ? "trace" : "cards"}>{clips.map(clip => {
      const model = word(clip);
      return <div key={clip.id} className="pen">
        <b lang="uk">{model}</b>
        <Handwriting lines={[model]} copy={model} />
        {twice && <Handwriting lines={[]} copy={model} />}
      </div>;
    })}</div>
  </>;
}

function Cover({ children, covered, cover }: { children: ReactNode; covered: boolean; cover: (value: boolean) => void }) {
  return <>
    <div hidden={covered}>{children}</div>
    <button className="action" type="button" aria-pressed={covered} onClick={() => cover(!covered)}>
      {covered ? 'Show the words' : 'Cover the words'}
    </button>
  </>;
}

export function Dictation() {
  const [covered, cover] = useState(false);
  const answers = [l.exit, l.entrance, l.dictation];
  return <section id="dictation">
    <Cover covered={covered} cover={cover}>
      <h2>2. <Heading clips={pairs} /></h2>
      <p>Watch the pen after <b>в</b>. In {inline(l.exit, word(l.exit))}, make both downstrokes of <b>и</b> before starting <b>х</b>. The <b>і</b> near the end needs a dot in both words.</p>
      <div className="row">{pairs.map(clip => <Joined key={clip.id} text={word(clip)} stress highlight="и" />)}</div>
      <p><Cue action="write" /> Trace each word once. Then write it twice without tracing.</p>
      <Practice clips={pairs} joins={['вх', 'вих', 'хід']} twice />
    </Cover>
    <div className="row"><Cue action="listen" /><Cue action="write" /></div>
    <p>Cover the words above. Write what you hear in connected handwriting.</p>
    {answers.map((line, i) => <div className="dictated" key={line.id}>{i + 1}.
      <Turn exchange={reading(line)} hidden onPress={() => cover(true)} listenLabel={'Listen ' + (i + 1)} />
      <BlankPad />
    </div>)}
    <Attempt answers>
      {answers.map((line, i) => <div key={line.id} className="beside">
        <div className="row">{i + 1}. <Turn exchange={reading(line)} /></div>
        <Joined quiz text={line.uk} highlight="вих" />
      </div>)}
      <p>Check the extra <b>и</b>, the dots over <b>і</b> and the loops below the line.</p>
    </Attempt>
  </section>;
}

export function OpeningHours() {
  const [covered, cover] = useState(false);
  return <section id="write-hours">
    <Cover covered={covered} cover={cover}>
      <h2>6. <Heading clips={hours} /></h2>
      <p>Follow the loop of <b>д</b> below the line and back up towards <b>ч</b>. In the other word, move straight from <b>а</b> to <b>ч</b>.</p>
      <p>From <b>ч</b> onwards, the two words are identical.</p>
      <div className="prefixes">
        <Joined text={word(l.open)} stress highlight="від" />
        <Joined text={word(l.closed)} stress highlight="за" />
      </div>
      <p><Cue action="write" /> Trace, then write each word yourself.</p>
      <Practice clips={hours} joins={['дч', 'ач', 'чи', 'ин', 'не', 'ен', 'но']} />
    </Cover>
    <p>Now cover both words. Write a sign for each door in connected handwriting.</p>
    <div className="trace"><Tile subject="locked" blank /><Tile subject="shop" blank /></div>
    <div className="trace" onPointerDown={() => cover(true)}><div>1. <BlankPad /></div><div>2. <BlankPad /></div></div>
    <Attempt>
      <div className="trace">{[l.closed, l.open].map((clip, i) => <div key={clip.id}>
        <Tile subject={i ? 'shop' : 'locked'} label={clip.uk} />
        <div className="row">{i + 1}. {inline(clip)}</div>
      </div>)}</div>
      <p>Check the beginnings and count the letters: eight in {inline(l.closed, word(l.closed))}, nine in {inline(l.open, word(l.open))}.</p>
    </Attempt>
  </section>;
}

export function WritePlaces() {
  return <>
    <h3><Heading clips={places} /></h3>
    <p>Watch how the pen moves below the line in <b>р</b> and <b>у</b>. Notice the three downstrokes in handwritten <b>т</b>.</p>
    <p><Cue action="write" /> Trace each word, then write it once.</p>
    <Practice clips={places} joins={['тр', 'ро', 'ст', 'ра', 'уа', 'ал', 'ле']} />
    <Attempt>
      <div className="row">{places.map((clip, i) =>
        <Joined key={clip.id} text={word(clip)} stress highlight={['тр', 'ст', 'уа'][i]} />)}</div>
      <p>Check the joins against the handwritten models.</p>
    </Attempt>
  </>;
}

const signs: [Subject, string, Clip][] = [
  ['enter', 'Entrance', l.entrance], ['metro', 'Metro', l.metro], ['restaurant', 'Restaurant', l.restaurant],
  ['shop', 'Open', l.open], ['restroom', 'Restroom', l.restroom], ['leave', 'Exit', l.exit], ['shutters', 'Closed', l.closed],
];

export function SevenSigns() {
  const [covered, cover] = useState(false);
  function showSection(id: string) {
    requestAnimationFrame(() => document.getElementById(id)?.scrollIntoView());
  }
  useEffect(() => {
    if (!covered) return;
    const reveal = () => {
      cover(false);
      showSection(window.location.hash.slice(1));
    };
    window.addEventListener('hashchange', reveal);
    return () => window.removeEventListener('hashchange', reveal);
  }, [covered]);
  return <section id="seven" data-covered={covered}>
    <h2>12. <Cue action="write" /> <Cue action="read" /></h2>
    <p>Make your own set of seven signs. Cover the rest of the lesson. Write from memory, then read your signs aloud.</p>
    <button className="action" type="button" aria-pressed={covered} onClick={() => {
      cover(!covered);
      showSection('seven');
    }}>
      {covered ? 'Show the lesson' : 'Cover the rest of the lesson'}
    </button>
    <div className="cards">{signs.map(([subject, hint], i) => <div className="sign-line" key={subject}>
      <Tile subject={subject} /><div>{i + 1}. {hint} — <BlankPad /></div>
    </div>)}</div>
    <Attempt>
      <div className="cards">{signs.map(([subject, , clip], i) => <div key={subject} className="sign-line">
        <Tile subject={subject} />
        <div><Joined text={clip.uk.slice(0, -1)} quiz /><div className="row">{i + 1}. <Turn exchange={reading(clip)} help="repeat" /></div></div>
      </div>)}</div>
      <p>Compare spelling, joins and stress. Rewrite only the signs you missed.</p>
    </Attempt>
  </section>;
}
