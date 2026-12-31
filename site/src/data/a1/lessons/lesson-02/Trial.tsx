import { useState, type ReactNode } from 'react';
import { WordList } from './WordList';
import { LessonEnd, Opening, Part, Progress, Subheading } from '../../../../trail-post/lesson/Progress';
import { Badge, Conversation, directions, Line, Play, Speech, Turn, type AudioFiles, type Clip } from '../../../../trail-post/lesson/Speech';
import { Attempt, BuildWord, CoverWords, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { Card, Joined, Trace, WriteHere, Writing } from '../../../../trail-post/lesson/LetterPractice';
import { Album, Bench, Cafe, Chair, Meet, Memories, Photo, Surprise, Table, Yard } from './Illustrations';
import { commands, learner, letters, lines as l, maks, placeOptions, reading, talks as t, vocabulary, words as w } from './sounds';
import '../../../../trail-post/lesson/art.css';
import '../../../../trail-post/lesson/learning.css';
import './trial.css';

const { Cue, Repeat } = directions(commands);
const inline = (clip: Clip, text = clip.uk) => <Line clip={clip} text={text} help="known" />;
const plain = (clip: Clip) => clip.uk.replaceAll('\u0301', '');
const read = (clip: Clip) => <span lang="uk">{clip.uk}</span>;
type Talk = typeof t.chair;
type Subject = Parameters<typeof Photo>[0]['of'];

function Reader({ clips, pause = false }: { clips: Clip[]; pause?: boolean }) {
  return <div className={clips.every(clip => clip.uk.length <= 15) ? "reader short" : "reader"}>{clips.map(line =>
    <Turn key={line.id} exchange={reading(line)} help="repeat" continuation pause={pause} />)}</div>;
}

function LetterCard({ upper, picture }: { upper: string; picture?: Subject }) {
  return <div className="letter-cards">
    {['І', 'Н', 'С', 'Е'].includes(upper) && <Subheading><span lang="uk">{upper} {upper.toLowerCase()}</span></Subheading>}
    <Card letter={letters.find(letter => letter.upper === upper)!} />
    {picture && <Photo of={picture} />}
  </div>;
}

function CopyLetter(props: Parameters<typeof Writing>[0]) {
  const pair = props.upper + ' ' + props.upper.toLowerCase();
  return <div>
    <Writing {...props} />
    <div lang="uk" className="read copy">{pair}　 {pair}</div>
  </div>;
}

function ReadFirst({ talk, main = false }: { talk: Talk; main?: boolean }) {
  return <>
    <div className="read" id={main ? 'main-text' : undefined} lang="uk">{talk.lines.map(({ speaker, line }) =>
      <div key={line.id} className="read-turn">{speaker.portrait} {line.uk}</div>)}</div>
    <Attempt><Conversation {...talk} pause={main} show={talk.lines.map((_, i) => i)} /></Attempt>
  </>;
}

function Start() {
  const { chair, gate } = t;
  return <>
    <Opening id="start" title={inline(chair.lines[0].line)} picture={<div className="cards places"><Chair /><Chair reveal /></div>}>
      <p>In Ukrainian, <i>That’s a cat</i> and <i>Is that a cat?</i> use the same two words in the same order.</p>
    </Opening>
    <p>Compare the way Nina and Maks say {inline(w.cat)} (<i>cat</i>) at the end of each line.</p>
    <Conversation {...chair} show={[0, 1]} introduce={chair.lines.map(item => item.speaker)} />
    <p>To ask the question, let your voice rise on {inline(w.cat)}. Maks starts his answer with {inline(w.yes)} (<i>yes</i>).</p>
    <Part id="places" title={<>{inline(l.mumHere)} {inline(l.dadThere)}</>}>
      <p>Mum is <i>here</i>, beside Nina and Maks. Dad is <i>over there</i>, by the gate.</p>
      <div className="beside">
        <figure><Yard near="Mom" far="Dad" arrows /></figure>
        <div>
          <Reader clips={[l.mumHere, l.dadThere]} />
          <p>{inline(w.here)} — here<br />{inline(w.there)} — over there</p>
        </div>
      </div>
      <Subheading><Cue action="read" /></Subheading>
      <p>Read both parts aloud. Let your voice rise on the word you’re asking about and fall as you finish the answer.</p>
      <ReadFirst talk={gate} />
      <p>Where did your voice rise? Compare it with Nina’s voice on {inline(l.hereQ)} and {inline(l.thereQ)}</p>
      <Subheading><Cue action="read" /></Subheading>
      <div className="beside reference">
        <figure><Yard near="Dad" far="Mom" /></figure>
        <div>
          <p>Mum and Dad have moved. Choose the sentence that matches each person’s new position.</p>
          <SetWithKey count={2} model={<Reader clips={[l.mumThere, l.dadHere]} />}>
            <Question number={1} prompt="👩" options={[l.mumHere, l.mumThere]} answer={1} />
            <Question number={2} prompt="👨‍🦳" options={[l.dadHere, l.dadThere]} answer={0} />
          </SetWithKey>
        </div>
      </div>
    </Part>
  </>;
}

function Cat() {
  return <Part id="cat" title={<><span lang="uk">І і · Н н</span> — {inline(w.cat)}, {inline(w.no)}</>}>
    <LetterCard upper="І" picture="Cat" />
    <p>The vowel in the middle of {inline(w.cat)} (<i>cat</i>) is {inline(w.i)}. Compare it with {inline(w.i)} on its own.</p>
    <Reader clips={[w.i, w.cat]} pause />
    <LetterCard upper="Н" picture="No" />
    <p><b lang="uk">Н</b> looks like an English H. At the beginning of {inline(w.no)} (<i>no</i>), it sounds rather like the <i>n</i> in English <i>no</i>.</p>
    <Repeat />
    <Reader clips={[w.no, w.yes, l.yesNo]} pause />
    <p>{inline(w.yes)} — yes<br />{inline(w.no)} — no</p>
    <p>One-syllable words like {inline(w.cat)}, {inline(w.yes)} and {inline(w.no)} need no stress mark.</p>
    <div className="beside"><figure><Yard near="Cat" far="Dad" /></figure><Conversation {...t.garden} /></div>
    <Cue action="repeat" />
    <Reader clips={[l.catHereQ, l.yesCatHere, l.noDadThere]} pause />
    <Subheading>{inline(l.yesQ)} {inline(l.noQ)}</Subheading>
    <div className="beside reference">
      <figure><Yard near="Mom" far="Dad" cat /></figure>
      <div>
        <p>In this photo, {inline(w.here)} means close to Nina and Maks. Say {inline(w.yes)} or {inline(w.no)} for each question, then tap your answer.</p>
        <SetWithKey count={5} model={<Conversation {...t.positions} />}>
          {[0, 1, 0, 1, 0].map((answer, i) => <Question key={i} number={i + 1} prompt={read(t.positions.lines[2 * i].line)}
            options={['Так.', 'Ні.']} answer={answer} example={t.positions.lines[2 * i + 1].line} />)}
        </SetWithKey>
      </div>
    </div>
    <Subheading><Cue action="write" /> <span lang="uk">І і · Н н</span></Subheading>
    <p>Watch the pen, trace each shape, then write it yourself.</p>
    <div>
      <CopyLetter upper="І" pair="кі" words={['кіт']} />
      <CopyLetter upper="Н" pair="ні" words={['ні']} />
    </div>
    <Trace lines={['ні', 'кі', 'іт']} />
    <CoverWords cover="Hide words" uncover="Show words">
      <Trace lines={['ні', 'кіт']} />
    </CoverWords>
    <p><b>Watch out:</b> Dot the small <b lang="uk">і</b>, not the capital <b lang="uk">І</b>. Add the dot after finishing the word.</p>
    <p>Cover the words. Write <i>no</i> and <i>cat</i> from memory.</p>
    <WriteHere><Attempt><div className="row"><Joined text={w.no.uk} /><Joined text={w.cat.uk} /></div><Trace lines={['ні', 'кіт']} /></Attempt></WriteHere>
    <p>Check the dot and the joins on either side of <b lang="uk">і</b> in {inline(w.cat)}.</p>
  </Part>;
}

export function Juice() {
  const pairs = [[w.not, w.no], [w.cat, w.juice], [w.no, w.not], [w.juice, w.cat]];
  return <Part id="juice" title={<><span lang="uk">Е е · С с</span> — {inline(w.not)}, {inline(w.juice)}</>}>
    <LetterCard upper="Е" />
    <Reader clips={[w.e, w.not, w.no]} pause />
    <p>As the vowel changes from {inline(w.e)} to {inline(w.i)}, the sound at the beginning of the word changes too.</p>
    <p>{inline(w.not)} — not<br />{inline(w.no)} — no</p>
    <p>The <b lang="uk">н</b> in {inline(w.not)} is <b>hard</b>. The <b lang="uk">н</b> in {inline(w.no)} is <b>soft</b>.</p>
    <p><i>Soft</i> doesn’t mean quieter. The middle of your tongue is slightly higher, towards the roof of your mouth, <b>while</b> you make the consonant. In {inline(w.not)}, there’s no such extra lift.</p>
    <p>Listen for soft <b lang="uk">н</b> going straight into <b lang="uk">і</b>, with no extra sound.</p>
    <Cue action="repeat" />
    <Reader clips={[l.notNo, l.noNot]} pause />
    <div className="beside"><figure><Yard far="Cat" /></figure><Conversation {...t.away} /></div>
    <p>{inline(l.catNotHere)} — The cat isn’t here.</p>
    <p>Maks answers Nina’s question with {inline(w.no)} (<i>no</i>). To say <i>not here</i>, he puts {inline(w.not)} (<i>not</i>) before {inline(w.here)} (<i>here</i>).</p>
    <Cue action="repeat" />
    <Reader clips={[l.catHere, l.catNotHere, l.catAway]} pause />
    <LetterCard upper="С" picture="Juice" />
    <p><b lang="uk">С</b> looks like a Latin C. Think of the beginning of <i>see</i>, never the sound of <b lang="uk">К</b>. In {inline(w.juice)}, the consonant is soft.</p>
    <div className="beside">
      <figure><Table window /></figure>
      <div><Cue action="repeat" /><Reader clips={[w.juice, w.cat, l.juiceHere, l.catThere]} pause /></div>
    </div>
    <Subheading><Cue action="listen" /></Subheading>
    <p>Which word do you hear?</p>
    <SetWithKey count={4} model={<Reader clips={[l.listenKey, l.notNo]} />}>
      <div className="cards quiz">{pairs.map((options, i) => <Question key={i} number={i + 1}
        heard={reading(options[1])} options={options} answer={1} />)}</div>
    </SetWithKey>
    <Subheading>{inline(l.notHere)}</Subheading>
    <div className="beside reference">
      <figure><Table family /></figure>
      <div>
        <p>Check each guess against the picture. Choose the correction and say it aloud.</p>
        <SetWithKey count={4} model={<Conversation {...t.mixed} />}>
          {placeOptions.map((options, i) => <Question key={i} number={i + 1} prompt={read(t.mixed.lines[2 * i].line)}
            options={options} answer={[0, 1, 1, 0][i]} />)}
        </SetWithKey>
      </div>
    </div>
    <p>There’s a shorter way to correct a guess. In the last exchange of the next recording, Maks says {inline(w.no)} and gives the right location straight away.</p>
    <Conversation {...t.short} />
    <Subheading><Cue action="write" /> <span lang="uk">Е е · С с</span></Subheading>
    <div>
      <CopyLetter upper="Е" pair="не" words={['не']} />
      <CopyLetter upper="С" pair="сі" words={['сік']} />
    </div>
    <Trace lines={['не', 'сі', 'ік', 'Сі']} />
    <Trace lines={['не', 'ні', 'сік']} />
    <p><b>Watch out:</b> Keep <b lang="uk">с</b> open. Give <b lang="uk">е</b> a visible loop.</p>
    <p>Write the sentences in joined handwriting.</p>
    <p className="read">{read(l.juiceHere)}<br />{read(l.catNotHere)}</p>
    <WriteHere><Attempt><Joined text={l.juiceHere.uk} /><Joined text={l.catNotHere.uk} /><Trace lines={[l.juiceHere.uk, l.catNotHere.uk]} /></Attempt></WriteHere>
    <p>Check that you’ve left a space on each side of {inline(w.not)}.</p>
  </Part>;
}

function Photos() {
  const [shown, show] = useState(new Set<string>());
  return <div className="pictures">{(['Mom', 'Dad', 'Cat', 'Juice'] as const).map((subject, i) => {
    const clip = [l.mum, l.dad, l.cat, l.juice][i];
    return <figure key={subject}>
      <Play clip={clip} label={`Play caption ${i + 1}`} onPress={() => show(new Set(shown).add(clip.id))}>
        <Photo of={subject} />▶
      </Play>
      {shown.has(clip.id) && <figcaption><Line clip={clip} /></figcaption>}
    </figure>;
  })}</div>;
}

/** Scenes where a gesture or the picture changes with a particular hidden prompt. */
function RolePlay({ talk, picture, onReply, lastStep }: {
  lastStep?: ReactNode;
  talk: Talk;
  picture?: (index: number) => ReactNode;
  onReply?: (index: number) => void;
}) {
  const [active, setActive] = useState(talk.lines[0].speaker === learner ? 0 : -1);
  const [prompt, setPrompt] = useState(0);
  const turns = talk.lines.map((item, index) => item.speaker === learner ?
    <div key={item.line.id} className="pause" data-ready={index === active}>
      <Badge person={learner} /> …
    </div> :
    <Turn key={item.line.id} exchange={item} hidden
      onPress={() => { setActive(-1); setPrompt(index); }}
      onEnd={() => { setActive(index + 1); onReply?.(index); }} />);
  return <div className={picture ? 'beside reference' : undefined}>
    {picture && <figure>{picture(Math.max(prompt, active))}</figure>}
    <div className="role-play">
      {turns}
      {lastStep && <>
        <button type="button" className="last-step" aria-pressed={active === talk.lines.length} onClick={() => setActive(talk.lines.length)}>
          {lastStep}
        </button>
        <div className="pause" data-ready={active === talk.lines.length}><Badge person={learner} /> …</div>
      </>}
    </div>
  </div>;
}

export function Guess() {
  const [revealed, reveal] = useState(false);
  return <>
    <div className="reference">
      <div className="frames">
        <Photo of="Juice" /><Photo of="Cocoa" />
        <Surprise reveal={revealed} />
      </div>
      <p>Answer Nina’s question aloud for each picture. Correct any wrong guesses.</p>
      <RolePlay talk={t.guess} onReply={index => { if (index === 4) reveal(true); }} />
    </div>
    <Attempt><Conversation take={t.guess.take} lines={t.guess.lines.filter(turn => turn.speaker === learner)} show={[0, 1, 2]} /></Attempt>
    <p>{inline(l.shortNo)} is enough for the second picture.</p>
    <p>Did you use {inline(w.no)} to answer and {inline(w.not)} to correct the guess?</p>
  </>;
}

function This() {
  const options = [[l.cat, l.notCat], [l.juice, l.notJuice], [l.notJuice, l.juice], [l.dad, l.notDad]];
  return <Part id="this" title={<><span lang="uk">Ц ц</span> — {inline(l.cat)}</>}>
    <LetterCard upper="Ц" picture="This" />
    <p>Say <i>cats</i>. The <i>ts</i> at the end is close to the sound of <b lang="uk">ц</b> at the beginning of {inline(w.this)}. Keep <b lang="uk">ц</b> hard before <b lang="uk">е</b>.</p>
    <div className="beside">
      <div className="cards places"><Photo of="Cat" point /><Photo of="Juice" point /></div>
      <Reader clips={[w.this, l.cat, l.juice]} pause />
    </div>
    <p>{inline(l.cat)} — This is a cat.<br />{inline(l.juice)} — This is juice.</p>
    <p>Start with {inline(w.this)}, then name the person, animal or thing. These sentences need no separate word for <i>is</i>.</p>
    <Cue action="repeat" />
    <Photos />
    <Subheading><Cue action="read" /> {inline(t.chair.lines[0].line)}</Subheading>
    <p>Read Nina’s question and Maks’s answer from the beginning of the lesson aloud.</p>
    <div className="cards places"><Chair /><Chair reveal /></div>
    <ReadFirst talk={t.chair} />
    <p>Did your voice rise on {inline(w.cat)} in the question?</p>
    <Subheading>{inline(t.cups.lines[0].line)}</Subheading>
    <div className="beside drinks reference">
      <div className="cards places">
        <figure><Photo of="Juice" /><figcaption>🥤 {inline(w.juice)}</figcaption></figure>
        <figure><Photo of="Cocoa" /><figcaption>☕ {inline(w.cocoa)}</figcaption></figure>
      </div>
      <Conversation {...t.cups} />
    </div>
    <p>{inline(l.notJuice)} — This isn’t juice.</p>
    <Cue action="repeat" />
    <Reader clips={[l.juice, l.notJuice, l.cocoa]} pause />
    <Subheading><Cue action="read" /> {inline(w.this, 'Це')} … / {inline(l.negative)}</Subheading>
    <div className="reference">
      <ol className="gallery">{(['Cat', 'Cocoa', 'Juice', 'Dad'] as const).map(of => <li key={of}><Photo of={of} /></li>)}</ol>
      <p>Choose the matching sentence.</p>
      <SetWithKey count={4} model={<Reader clips={[l.cat, l.notJuice, l.juice, l.dad]} />}>
        <div className="cards quiz">{options.map((pair, i) => <Question key={i} number={i + 1} options={pair} answer={[0, 1, 1, 0][i]} />)}</div>
      </SetWithKey>
    </div>
    <Subheading><Cue action="listen" /> {inline(t.cups.lines[0].line)}</Subheading>
    <Guess />
    <Subheading><Cue action="write" /> <span lang="uk">Ц ц</span></Subheading>
    <CopyLetter upper="Ц" pair="це" words={['Це', 'це']} />
    <Trace lines={['Це', 'це']} />
    <Trace lines={[l.cat.uk]} />
    <p><b>Watch out:</b> The loop below <b lang="uk">ц</b> is much shorter than the one below <b lang="uk">у</b>.</p>
    <p>Trace the first sentence. Write the second on your own.</p>
    <p className="read">{read(l.cat)}<br />{read(l.notJuice)}</p>
    <WriteHere><Attempt><Joined text={l.cat.uk} highlight="Ц" /><Joined text={l.notJuice.uk} highlight="Ц" /></Attempt></WriteHere>
    <p>Check the little loop and the space after {inline(w.this, 'Це')}.</p>
  </Part>;
}

function Names() {
  return <Part id="names" title={inline(l.name)}>
    <p>Maks asks Olena <i>What’s your name?</i> Listen for her name at the end of her answer.</p>
    <div className="beside">
      <figure><Meet /><figcaption><Badge person={t.name.lines[1].speaker} first /></figcaption></figure>
      <Conversation {...t.name} show={[1]} />
    </div>
    <Subheading><Cue action="repeat" /></Subheading>
    <Reader clips={[l.name]} pause />
    <p>Olena turns to you and asks the same question. When the blue frame around your portrait lights up, answer with your own name.</p>
    <RolePlay talk={t.yourName} picture={() => <Meet pupil />} />
    <Attempt><Conversation {...t.yourName} show={[0, 1]} /></Attempt>
    <p>Your name goes straight after {inline(l.myName, 'Мене́ зва́ти')}.</p>
  </Part>;
}

function Olena() {
  const blends = [l.blendMum, l.blendDad, l.blendCinema, l.blendVillage];
  return <Part id="olena" title={<><span lang="uk">Л л</span> — {inline(l.olena)}</>}>
    <LetterCard upper="Л" picture="Olena" />
    <p>The second letter in {inline(w.olena)} is <b lang="uk">л</b>.</p>
    <Cue action="repeat" />
    <Reader clips={[w.olena, l.olena, l.olenaHere]} pause />
    <p>In {inline(w.olena)}, the <b lang="uk">л</b> comes just before <b lang="uk">е</b> and is hard. Compare it with the soft <b lang="uk">л</b> in the word for <i>summer</i>.</p>
    <figure><Memories /></figure>
    <p>{inline(w.village)} — village<br />{inline(w.summer)} — summer<br />{inline(w.cinema)} — cinema, film</p>
    <Reader clips={[l.villageSummer, l.olenaSummer, l.villageJuice]} pause />
    <p>Hard <b lang="uk">л</b> in {inline(w.village)}, soft <b lang="uk">л</b> in {inline(w.summer)}. The <b lang="uk">с</b> in {inline(w.village)} is hard before <b lang="uk">е</b>.</p>
    <Subheading><Cue action="read" /></Subheading>
    <p>Read the two syllables aloud, then the whole word. Compare the stress with the recording.</p>
    <table className="read" lang="uk"><tbody>{blends.map(line =>
      <tr key={line.id}>{line.uk.split(' — ').map((part, i) => <td key={i}>{part}</td>)}</tr>)}</tbody></table>
    <Attempt><Reader clips={blends} pause /></Attempt>
    <p>In {inline(w.mum)} and {inline(w.dad)}, the first syllable stands out. In {inline(w.cinema)} and {inline(w.village)}, it’s the last.</p>
    <Cue action="repeat" />
    <Reader clips={[l.mumDad, l.cinemaVillage, l.village, l.cinema]} pause />
    <Subheading><Cue action="write" /> <span lang="uk">Л л</span></Subheading>
    <CopyLetter upper="Л" pair="ле" words={['Олена', 'село']} />
    <Trace lines={['ле', 'ел', 'ло']} />
    <Trace lines={['Ол', 'ле', 'на']} />
    <Trace lines={['се', 'ен']} />
    <div className="row">{[w.olena, w.village].map(word => <div key={word.id}>
      <Line clip={word} help="known" mark="stress" /><Joined text={word.uk} quiz />
    </div>)}</div>
    <Trace lines={[plain(w.olena), plain(w.village)]} />
    <p><b>Watch out:</b> Keep the little starting hook of <b lang="uk">л</b>, even inside a word.</p>
    <p>Stress marks are reading aids. You normally leave them out when writing Ukrainian by hand.</p>
    <p>Copy the sentence once. Cover it and write it again.</p>
    <CoverWords cover="Hide words" uncover="Show words"><p className="read">{read(l.olena)}</p></CoverWords>
    <WriteHere><Attempt><Line clip={l.olena} mark="stress" help="repeat" /><Joined text={l.olena.uk} highlight="л" /><Trace lines={['Ол', 'ле', 'ен', 'на', plain(l.olena)]} /></Attempt></WriteHere>
    <p>Check the capital <b lang="uk">О</b> and the joins in <b lang="uk">ле</b> and <b lang="uk">на</b>.</p>
  </Part>;
}

export function Sounds() {
  const rows: [string, Clip, Clip][] = [['Н', w.not, w.no], ['Ц', w.this, w.price], ['Л', w.village, w.summer], ['С', w.village, w.juice]];
  const soft: [string, Clip, number, Clip][] = [
    ['Н', l.softN, 1, l.noCatThere], ['Ц', l.softTs, 0, w.price], ['С', l.softS, 1, l.juiceHere],
  ];
  const stress: [Clip, string[], number][] = [
    [w.cinema, ['і', 'о'], 1], [w.olena, ['О', 'е', 'а'], 1], [w.village, ['е', 'о'], 1], [w.summer, ['і', 'о'], 0],
  ];
  const pairs = [l.noNot, l.summerOlena, l.priceThis, l.juiceVillage, l.villageCinema];
  return <Part id="sounds" title={<><Cue action="listen" /> <Cue action="repeat" /></>}>
    <p>In each row, the letter in bold has a hard sound on the left and a soft sound on the right.</p>
    <div className="beside">
      <table>
        <thead><tr><th /><th>Hard</th><th>Soft</th></tr></thead>
        <tbody>{rows.map(([letter, hard, soft]) => <tr key={letter}>
          <th lang="uk">{letter}</th>{[hard, soft].map(word => <td key={word.id}><Line clip={word} help="known" mark={letter.toLowerCase()} /></td>)}
        </tr>)}</tbody>
      </table>
      <Reader clips={[l.notNo, l.thisPrice, l.villageSummer, l.villageJuice]} pause />
    </div>
    <p>Before <b lang="uk">е</b>, keep the consonant hard: {inline(w.not)}, {inline(w.this)}, {inline(w.village)}, {inline(w.olena)}.</p>
    <p>The consonants in the right column are soft before <b lang="uk">і</b>. The <b lang="uk">к</b> in {inline(w.cat)} and {inline(w.cinema)} is only slightly softer than the <b lang="uk">к</b> at the start of {inline(w.cocoa)}.</p>
    <Reader clips={[l.hard, l.soft, l.catCinema]} pause />
    <Subheading><Cue action="listen" /> ① / ②</Subheading>
    <p>Which recording has the <b>soft</b> sound for the letter shown?</p>
    <p>In the last pair, both words have the same vowel. Listen especially closely to the beginning.</p>
    <div className="cards quiz">
      {soft.map(([letter, pair, answer, example], i) => <Question key={pair.id} number={i + 1}
        prompt={<span lang="uk">{letter}</span>} heard={reading(pair)} options={['①', '②']} answer={answer} example={example} />)}
      <SetWithKey count={1} model={<div className="unlocked">
        <div className="cards places">
          <figure><Photo of="Hatch" /><figcaption><Line clip={w.hatch} /></figcaption></figure>
          <figure><Photo of="Bow" /><figcaption><Line clip={w.bow} /></figcaption></figure>
        </div>
        <Reader clips={[l.softL]} />
        <p>The <b lang="uk">л</b> is soft in {inline(w.hatch)} and hard in {inline(w.bow)}. That one difference in sound changes the meaning.</p>
      </div>}>
        <Question number={4} prompt={<span lang="uk">Л</span>} heard={reading(l.softL)} options={['①', '②']} answer={0} example={w.hatch} />
      </SetWithKey>
    </div>
    <Subheading><Cue action="listen" /></Subheading>
    <p>Tap the stressed vowel.</p>
    <SetWithKey count={4} model={<Reader clips={[l.stressKey, l.priceMum]} />}>
      <div className="cards quiz">{stress.map(([word, options, answer], i) => <Question key={word.id}
        number={i + 1} prompt={<span lang="uk">{plain(word)}</span>} heard={reading(word)} options={options} answer={answer} solution={word} />)}</div>
    </SetWithKey>
    <Subheading><Cue action="read" /> <Cue action="repeat" /></Subheading>
    <p>Try these pairs aloud before you listen. Then repeat any pair you’d like to practise.</p>
    <ol className="read">{pairs.map(pair => <li key={pair.id}>{read(pair)}</li>)}</ol>
    <Attempt><Reader clips={pairs} pause /></Attempt>
    <p>Check the hard consonants before <b lang="uk">е</b> and the final stress in {inline(l.villageCinema)}.</p>
  </Part>;
}

export function PictureMatch() {
  const pictures: [Subject, Subject][] = [['Juice', 'Cocoa'], ['Mom', 'Olena'], ['Cocoa', 'Juice']];
  const answers = t.fix.lines.filter((_, i) => i % 2).map(item => item.line);
  const options = [[answers[0], answers[2]], [l.notOlena, answers[1]], [answers[2], answers[0]]];
  return <SetWithKey count={3} model={<Conversation {...t.fix} />}>
    {pictures.map(([wrong, right], i) => <div key={wrong} className="beside correction reference">
      <div className="cards places"><Photo of={wrong} crossed /><Photo of={right} /></div>
      <Question number={i + 1} prompt={read(t.fix.lines[2 * i].line)} options={options[i]} answer={[0, 1, 0][i]} />
    </div>)}
  </SetWithKey>;
}

function Contrast() {
  const [second, point] = useState(false);
  return <Part id="contrast" title={inline(l.parents)}>
    <div className="beside"><figure><Album second meeting /></figure><Conversation {...t.album} /></div>
    <p>{inline(t.album.lines[1].line)} — And this?</p>
    <div className="beside parents">
      <figure><Album second={second} /></figure>
      <Turn exchange={{ speaker: maks, line: l.maksParents }} help="repeat" onPress={() => point(false)} onEnd={() => point(true)} />
    </div>
    <p>{inline(l.parents)} — This is Mum, and this is Dad.</p>
    <p>Maks uses {inline(w.and)} to contrast the two photos. Depending on the contrast, English can use <i>and</i> or <i>but</i>. Notice the comma before {inline(w.and)} in these sentences.</p>
    <Cue action="repeat" />
    <div className="beside paired">
      <div className="cards places"><Photo of="Juice" /><Photo of="Cocoa" /></div>
      <Turn exchange={reading(l.drinks)} help="repeat" pause />
      <figure><Yard near="Mom" far="Dad" simple /></figure>
      <Turn exchange={reading(l.places)} help="repeat" pause />
      <figure><Yard near="Olena" far="Cat" simple /></figure>
      <Turn exchange={reading(l.olenaCat)} help="repeat" pause />
    </div>
    <p>{inline(l.places)} — Mum’s here, but Dad’s over there.</p>
    <Subheading>{inline(l.correction)}</Subheading>
    <div className="beside"><figure><Table cocoa /></figure><Conversation {...t.correct} /></div>
    <p>{inline(l.correction)} — It’s not juice, it’s cocoa.</p>
    <p>The pattern {inline(l.negate)} lets you correct a guess in one sentence. Put the wrong guess after {inline(w.not)} and the correction after {inline(w.and)}.</p>
    <Cue action="repeat" />
    <Reader clips={[l.correction, l.noJuiceCocoa]} pause />
    <Subheading><Cue action="read" /> {inline(l.contrast)}</Subheading>
    <p>Choose the correction. Say it aloud.</p>
    <PictureMatch />
    <p>The crossed-out picture comes after {inline(w.not)}. The correct one comes after {inline(w.and)}.</p>
    <Subheading>{inline(t.album.lines[1].line)}</Subheading>
    <p>At the start of a sentence, {inline(w.and)} can draw attention to someone or something else.</p>
    <div className="beside paired">
      <div className="cards places album-pair"><Photo of="Village" /><Photo of="Poppy" /></div>
      <Reader clips={[l.villagePoppy]} />
      <figure><Yard far="Dad" simple /></figure>
      <Reader clips={[l.andMum]} />
    </div>
    <p>{inline(t.phone.lines[6].line)} — What about Mum?</p>
    <p>In the pause, ask about the second photo.</p>
    <RolePlay talk={t.askPhoto} picture={index => <Album second={index >= 2} covered={index < 2} />} />
    <Attempt><Conversation {...t.askPhoto} show={[0, 1, 2]} /></Attempt>
    <p>Two words are enough to ask about the next photo — {inline(t.askPhoto.lines[1].line)}</p>
  </Part>;
}

function Handwritten() {
  const sentences = [l.notJuice, l.olenaThere, l.catDad];
  const [highlight, setHighlight] = useState('');
  const printed = [l.catDad, l.notJuice, l.olenaThere];
  return <>
    <Subheading><Cue action="read" /> Someone’s handwriting</Subheading>
    <p>Match each handwritten line to its printed version.</p>
    <SetWithKey count={3} model={<>
      <div className="row">{[...'цлінес'].map(letter => <button key={letter} type="button" lang="uk"
        aria-pressed={highlight === letter} onClick={() => setHighlight(highlight === letter ? '' : letter)}>{letter}</button>)}</div>
      {sentences.map(line => <div key={line.id}>
        <Joined text={line.uk} highlight={highlight} />
        <Reader clips={[line]} />
        <Trace lines={[plain(line).replace(',', ' ')]} />
      </div>)}
    </>}>
      <div className="cards quiz">{sentences.map((line, i) => <Question key={line.id} number={i + 1}
        handwritten={<Joined text={line.uk} quiz />} options={['①', '②', '③']} answer={printed.indexOf(line)} example={line} />)}</div>
      <p>Printed versions:</p>
      {printed.map((line, i) => <div className="read" key={line.id}>{'①②③'[i]} {read(line)}</div>)}
    </SetWithKey>
    <Subheading><Cue action="write" /> A note from memory</Subheading>
    <div className="reference">
      <ol className="gallery"><li><Photo of="Cat" /></li><li><Photo of="Juice" crossed /></li><li><Yard near="Mom" far="Dad" simple /></li></ol>
      <p>Write each caption in Ukrainian from memory, joining the letters in each word.</p>
      <ol><li>This is a cat.</li><li>This isn’t juice.</li><li>Mum’s here, but Dad’s over there.</li></ol>
      <p>Try all three before opening the model.</p>
      <WriteHere><Attempt><ol>{[l.cat, l.notJuice, l.places].map(line => <li key={line.id}>
        <Joined text={line.uk} /><Reader clips={[line]} /><Trace lines={plain(line).replace(/[,.]/g, '').split(' ')} />
      </li>)}</ol></Attempt></WriteHere>
    </div>
    <p>Check your joins, the dot over <b lang="uk">і</b>, the spaces around {inline(w.not)}, and the comma before {inline(w.and)}.</p>
  </>;
}

function Twelve() {
  const words: [Subject, string, Clip][] = [
    ['Cat', 'ткі', w.cat], ['Juice', 'ікс', w.juice], ['Village', 'осле', w.village], ['Cinema', 'ноік', w.cinema],
    ['Poppy', 'кам', { ...w.poppy, en: 'a poppy' }], ['Cocoa', 'окаак', w.cocoa],
  ];
  const photos: [Subject, Subject, Clip][] = [
    ['Mom', 'Dad', l.parents], ['Olena', 'Cat', l.olenaAndCat], ['Village', 'Poppy', l.villagePoppy], ['Juice', 'Cocoa', l.drinks],
  ];
  return <Part id="twelve" title={<><Cue action="read" /> Twelve letters</>}>
    <p>The six letters from Lesson 1 and the six new letters in this lesson are enough to write all the words below.</p>
    <div className="read" lang="uk">А а　 М м　 Т т　 О о　 У у　 К к<br />Н н　 І і　 Е е　 С с　 Ц ц　 Л л</div>
    <Subheading>From letters to words</Subheading>
    <p>Put the letters in order.</p>
    <SetWithKey count={6} model={<Reader clips={[l.catJuice, l.villageCinema, l.poppyCocoa]} />}>
      <div className="cards quiz">{words.map(([subject, tiles, answer], i) =>
        <BuildWord key={subject} number={i + 1} prompt={<Photo of={subject} />} tiles={tiles} answer={answer} />)}</div>
    </SetWithKey>
    <Subheading><Cue action="read" /> From words to sentences</Subheading>
    <p>Read the captions aloud.</p>
    <ol className="gallery captions">{photos.map(([left, right, caption]) => <li key={left}>
      <div className="cards places album-pair"><Photo of={left} /><Photo of={right} /></div>
      <div className="read">{read(caption)}</div>
    </li>)}</ol>
    <Attempt><Reader clips={photos.map(([, , caption]) => caption)} /></Attempt>
    <p>Did you keep <b lang="uk">ц</b> hard in {inline(w.this)} and stress the last vowel in {inline(w.village)}?</p>
    <Handwritten />
  </Part>;
}

export function Counter({ customer }: { customer: boolean }) {
  const talk = customer ? t.customer : t.serve;
  return <>
    <RolePlay talk={talk} picture={index => <Cafe role={customer ? 'customer' : 'server'} hand={index >= (customer ? 2 : 1)} />} />
    <Attempt><Conversation {...talk} show={[0, 1, 2, 3]} /></Attempt>
  </>;
}

function Thanks() {
  return <Part id="thanks" title={inline(w.thanks)}>
    <p>Olena thanks the café worker for her juice. Listen for the two words he says in reply.</p>
    <div className="beside">
      <figure><Cafe hand /></figure>
      <Conversation {...t.thanks} show={[0, 1]} introduce={[t.thanks.lines[1].speaker]} />
    </div>
    <p>Say {inline(l.welcome)} as one expression, with the two words flowing together.</p>
    <Subheading><Cue action="listen" /> <Cue action="repeat" /></Subheading>
    {t.thanks.lines.map(item => <Turn key={item.line.id} exchange={item} pause help="repeat" />)}
    <div className="beside counter"><figure className="cafe-steps"><Cafe two /><Cafe two hand /></figure><Conversation {...t.cafe} /></div>
    <Subheading><Cue action="listen" /></Subheading>
    <p><b>1. You’re receiving a drink.</b></p>
    <p>Ask whether it’s juice. Then thank the person who hands it to you.</p>
    <Counter customer />
    <p>Did you ask first and say {inline(w.thanks)} after receiving the drink?</p>
    <p><b>2. Now switch roles.</b></p>
    <p>You’re handing over the juice. Answer the question and respond to the thanks.</p>
    <Counter customer={false} />
    <p>{inline(w.yes, 'Так.')} is also enough for the first answer.</p>
    <p>Did you reply to {inline(w.thanks)} with {inline(l.welcome)}?</p>
    <Subheading>{inline(l.welcome)}</Subheading>
    <p>Olena uses {inline(l.please, 'будь ла́ска')} to ask for juice. The café worker uses the same words twice, with a different meaning each time.</p>
    <div className="beside counter"><figure className="cafe-steps"><Cafe /><Cafe hand /><Cafe served /></figure><Conversation {...t.please} show={[0, 1]} /></div>
    <p>After {inline(w.thanks)}, the reply means <i>You’re welcome!</i></p>
    <div className="beside price">
      <figure><Photo of="Price" /><figcaption>{inline(w.price)} — price</figcaption></figure>
      <Reader clips={[w.price, l.thisPrice]} pause />
    </div>
    <p>The <b lang="uk">ц</b> is hard before <b lang="uk">е</b> in {inline(w.this)} and soft before <b lang="uk">і</b> in {inline(w.price)}.</p>
  </Part>;
}

export function LastPicture() {
  return <Part id="last" title={<>{inline(l.olena)} {inline(l.andWhat)}</>}>
    <Subheading><Cue action="read" /></Subheading>
    <figure><Yard near="Mom" far="Dad" phone cat /></figure>
    <p>Read Nina’s questions and Maks’s answers aloud before you play the recording.</p>
    <ReadFirst talk={t.phone} main />
    <p>In {inline(t.phone.lines[6].line)}, Nina uses {inline(w.and)} to ask about someone else. In his answer, Maks uses {inline(w.and)} to contrast <i>here</i> and <i>over there</i>.</p>
    <Subheading><Cue action="listen" /> Your turn</Subheading>
    <p>Answer aloud in the pauses. Give full sentences.</p>
    <ol>
      <li>Identify the woman.</li>
      <li>Identify the drink.</li>
      <li>Correct the guess about the cat’s location.</li>
      <li>Confirm where the cat is.</li>
      <li>Say where the woman and the cat are in <b>one sentence</b> using {inline(w.and)}.</li>
    </ol>
    <RolePlay talk={t.bench} picture={index => <Bench focus={Math.floor(index / 2)} />} lastStep={<>5. <span lang="uk">{w.and.uk}</span></>} />
    <Attempt>
      <Conversation {...t.bench} show={[0, 1, 2, 3, 4, 5, 6, 7]} introduce={[t.bench.lines[0].speaker]} />
      <Turn exchange={{ speaker: learner, line: l.yourSentence }} />
      <p>Other possible answers:</p>
      <Turn exchange={{ speaker: learner, line: l.yourCorrection }} />
      <Turn exchange={{ speaker: learner, line: l.yourReverse }} continuation />
    </Attempt>
    <p>Check three things:</p>
    <ul>
      <li>{inline(w.no)} — Did you say no?</li>
      <li>{inline(w.not)} — Did you correct the guess?</li>
      <li>{inline(w.and)} — Did you contrast the two places?</li>
    </ul>
  </Part>;
}

function Review() {
  return <Part id="review" title="A quick review">
    <div className="beside">
      <div>
        <Subheading>To use</Subheading>
        {[l.cat, l.notJuice, l.olena, l.places].map(line => <div key={line.id}>{inline(line)}</div>)}
      </div>
      <div>
        <Subheading>By ear</Subheading>
        {[l.name, l.myName, w.thanks, l.welcome].map(line => <div key={line.id}>{inline(line)}</div>)}
      </div>
    </div>
    <details className="extras">
      <summary>More examples to listen to</summary>
      <div className="beside"><figure><Yard near="Dad" far="Mom" simple /></figure><Reader clips={[l.reversePlaces]} /></div>
      <div className="beside"><figure><Yard near="Mom" far="Dad" simple /></figure><Reader clips={[l.places]} /></div>
      <div className="beside"><figure><Yard near="Cat" far="Olena" simple /></figure><Reader clips={[l.catOlena]} /></div>
      <div className="beside"><figure><Yard near="Olena" far="Cat" simple /></figure><Reader clips={[l.olenaCat]} /></div>
      <div className="beside"><figure><Table reverse /></figure><Conversation {...t.extra} /></div>
      <div className="beside"><div className="cards places"><Chair /><Chair reveal /></div><Conversation {...t.chair} /></div>
    </details>
  </Part>;
}

const parts = {
  start: 'Is that a cat?', places: 'Here and there', cat: 'Cat and no', juice: 'Not and juice',
  this: 'This is…', names: 'Names', thanks: 'Thank you', olena: 'Olena', contrast: 'Compare pictures', sounds: 'Hard and soft',
  twelve: 'Twelve letters', last: 'One last picture', review: 'A quick review', words: 'My words',
};
export default function Trial({ files, sources }: { files: AudioFiles; sources?: AudioFiles }) {
  const [night, setNight] = useState(false);
  return <div data-trail-post="" data-theme={night ? 'dark' : 'light'} className="learning">
    <Speech files={files} sources={sources} words={vocabulary}>
      <main data-a1-lesson="2">
        <Progress lesson={2} parts={parts} night={night} toggle={() => setNight(!night)}>
          <article>
            <Start /><Cat /><Juice /><This /><Names /><Thanks /><Olena /><Contrast /><Sounds /><Twelve /><LastPicture /><Review /><WordList />
            <footer>
              <a href="#start">↑ Back to the start</a>
              <details>
                <summary>Credits · Recordings and videos</summary>
                <p>Letter videos and recordings by <a target="_blank" rel="noreferrer" href="https://www.ukrainianlessons.com/">Anna Ohoiko</a>.</p>
                <p>Isolated vowel · <a href="https://www.ukrainianlessons.com/episode5/">Anna Ohoiko, Ukrainian Lessons Podcast, episode 5</a> (246.425–246.920 s)</p>
                <p>Recordings from the Shtooka Project, converted to MP3 for the course.
                  Halia Raptova and Nicolas Vion · <a href="https://commons.wikimedia.org/wiki/File:Uk-кіно.ogg">cinema</a>,{' '}
                  <a href="https://commons.wikimedia.org/wiki/File:Uk-мак.ogg">poppy</a>,{' '}
                  <a href="https://commons.wikimedia.org/wiki/File:Uk-ціна.ogg">price</a>,{' '}
                  <a href="https://commons.wikimedia.org/wiki/File:Uk-і.ogg">і</a>.
                  Zhenia Muzyka and Nicolas Vion · <a href="https://commons.wikimedia.org/wiki/File:Uk-Ніна.ogg">Nina</a>,{' '}
                  <a href="https://commons.wikimedia.org/wiki/File:Uk-Олена.ogg">Olena</a>.
                  Wikimedia Commons · <a href="https://creativecommons.org/licenses/by/3.0/us/">CC BY 3.0 US</a>.</p>
                <p>The computer-made voices are Achernar, Puck, Leda, Achird and Autonoe
                  from <a target="_blank" rel="noreferrer" href="https://ai.google.dev/gemini-api/docs/speech-generation">Google Gemini</a>.</p>
              </details>
              <LessonEnd message="End of lesson 2." nextLesson={3} />
            </footer>
          </article>
        </Progress>
      </main>
    </Speech>
  </div>;
}
