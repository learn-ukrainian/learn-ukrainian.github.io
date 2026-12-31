import { useState, type ReactNode } from 'react';
import { Progress } from '../../../../trail-post/lesson/Progress';
import { Badge, Conversation, directions, Line, Play, Speech, Turn, type AudioFiles, type Clip } from '../../../../trail-post/lesson/Speech';
import { Attempt, BuildWord, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { Card, Joined, Trace, Writing } from '../../../../trail-post/lesson/LetterPractice';
import { Album, Bench, Cafe, Chair, Meet, Photo, Surprise, Table, Yard } from './Illustrations';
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
    {['І', 'Н', 'С', 'Е'].includes(upper) && <h3 lang="uk">{upper} {upper.toLowerCase()}</h3>}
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

function ReadFirst({ talk }: { talk: Talk }) {
  return <>
    <div className="read" lang="uk">{talk.lines.map(({ speaker, line }) =>
      <div key={line.id} className="read-turn">{speaker.portrait} {line.uk}</div>)}</div>
    <Attempt label="Show a sample answer"><Conversation {...talk} show={talk.lines.map((_, i) => i)} /></Attempt>
  </>;
}

function Start() {
  const { chair, gate } = t;
  return <>
    <header id="start">
      <div>
        <h1>2. {inline(chair.lines[0].line)}</h1>
        <p>Six new letters, a family photo album and a rather surprising glass of juice. By the end of this lesson, you’ll be able to say who or what you see, correct a guess and write short sentences in Ukrainian.</p>
        <p>Have a pen and lined paper ready.</p>
      </div>
      <div className="cards places"><Chair /><Chair reveal /></div>
    </header>
    <p>Listen first. Soon you’ll be able to read this conversation yourself.</p>
    <div id="main-text"><Conversation {...chair} show={[0, 1]} introduce={chair.lines.map(item => item.speaker)} /></div>
    <p>A portrait lights up when someone speaks. When yours lights up, it’s your turn.</p>
    <Badge person={learner} first />
    <section id="places">
      <h2>{inline(l.mumHere)} {inline(l.dadThere)}</h2>
      <p>You already know every letter in these two sentences.</p>
      <div className="beside">
        <figure><Yard near="Mom" far="Dad" arrows /></figure>
        <div>
          <Reader clips={[l.mumHere, l.dadThere]} />
          <p>{inline(w.here)} — here<br />{inline(w.there)} — over there</p>
        </div>
      </div>
      <h3><Cue action="read" /></h3>
      <p>Read both parts aloud. Let your voice rise on the word you’re asking about and fall as you finish the answer.</p>
      <ReadFirst talk={gate} />
      <p>Listen to {inline(l.hereQ)} and {inline(l.thereQ)} in the questions. Did your voice rise too?</p>
      <h3><Cue action="read" /></h3>
      <div className="beside">
        <figure><Yard near="Dad" far="Mom" /></figure>
        <div>
          <p>Choose the matching sentences.</p>
          <SetWithKey count={2} model={<Reader clips={[l.mumThere, l.dadHere]} />}>
            <Question number={1} prompt="👩" options={[l.mumHere, l.mumThere]} answer={1} />
            <Question number={2} prompt="👨‍🦳" options={[l.dadHere, l.dadThere]} answer={0} />
          </SetWithKey>
        </div>
      </div>
    </section>
  </>;
}

function Cat() {
  return <section id="cat">
    <h2><span lang="uk">І і · Н н</span> — {inline(w.cat)}, {inline(w.no)}</h2>
    <LetterCard upper="І" picture="Cat" />
    <p>Listen for the same vowel on its own and in the middle of the word.</p>
    <Reader clips={[w.i, w.cat]} pause />
    <LetterCard upper="Н" picture="No" />
    <p><b lang="uk">Н</b> looks like a Latin H. Its sound is much closer to the beginning of <i>no</i>. Listen to the Ukrainian word.</p>
    <Repeat />
    <Reader clips={[w.no, w.yes, l.yesNo]} pause />
    <p>{inline(w.yes)} — yes<br />{inline(w.no)} — no</p>
    <p>One-syllable words like {inline(w.cat)}, {inline(w.yes)} and {inline(w.no)} need no stress mark.</p>
    <div className="beside"><figure><Yard near="Cat" far="Dad" /></figure><Conversation {...t.garden} /></div>
    <Cue action="repeat" />
    <Reader clips={[l.catHereQ, l.yesCatHere, l.noDadThere]} pause />
    <h3>{inline(l.yesQ)} {inline(l.noQ)}</h3>
    <div className="beside fixed-photo">
      <figure><Yard near="Mom" far="Dad" cat /></figure>
      <div>
        <p>Answer aloud, then tap your answer.</p>
        <SetWithKey count={5} model={<Conversation {...t.positions} />}>
          {[0, 1, 0, 1, 0].map((answer, i) => <Question key={i} number={i + 1} prompt={read(t.positions.lines[2 * i].line)}
            options={['Так.', 'Ні.']} answer={answer} example={t.positions.lines[2 * i + 1].line} />)}
        </SetWithKey>
      </div>
    </div>
    <h3><Cue action="write" /> <span lang="uk">І і · Н н</span></h3>
    <p>Watch the pen, trace each shape, then write it yourself.</p>
    <div className="cards">
      <CopyLetter upper="І" pair="кі" words={['кіт']} />
      <CopyLetter upper="Н" pair="ні" words={['ні']} />
    </div>
    <Trace lines={['ні', 'кі', 'іт']} />
    <Trace lines={['ні', 'кіт']} />
    <p><b>Watch out:</b> Dot the small <b lang="uk">і</b>, not the capital <b lang="uk">І</b>. Add the dot after finishing the word.</p>
    <p>Cover the words. Write <i>no</i> and <i>cat</i> from memory.</p>
    <Attempt label="Show a sample answer"><div className="row"><Joined text={w.no.uk} /><Joined text={w.cat.uk} /></div><Trace lines={['ні', 'кіт']} /></Attempt>
    <p>Check the dot and the joins on either side of <b lang="uk">і</b> in {inline(w.cat)}.</p>
  </section>;
}

export function Juice() {
  const pairs = [[w.not, w.no], [w.cat, w.juice], [w.no, w.not], [w.juice, w.cat]];
  return <section id="juice">
    <h2><span lang="uk">Е е · С с</span> — {inline(w.not)}, {inline(w.juice)}</h2>
    <LetterCard upper="Е" />
    <Reader clips={[w.e, w.not, w.no]} pause />
    <p>Listen to the beginning of each word.</p>
    <p>{inline(w.not)} — not<br />{inline(w.no)} — no</p>
    <p>The <b lang="uk">н</b> in {inline(w.not)} is <b>hard</b>. The <b lang="uk">н</b> in {inline(w.no)} is <b>soft</b>.</p>
    <p><i>Soft</i> doesn’t mean quieter. The middle of your tongue is slightly higher, towards the roof of your mouth, <b>while</b> you make the consonant. In {inline(w.not)}, there’s no such extra lift.</p>
    <p>Listen for soft <b lang="uk">н</b> going straight into <b lang="uk">і</b>, with no extra sound.</p>
    <Cue action="repeat" />
    <Reader clips={[l.notNo, l.noNot]} pause />
    <div className="beside"><figure><Yard far="Cat" /></figure><Conversation {...t.away} /></div>
    <p>{inline(l.catNotHere)} — The cat isn’t here.</p>
    <p>{inline(w.no, 'Ні')} answers the question. {inline(w.not, 'Не')} goes before what you’re denying.</p>
    <Cue action="repeat" />
    <Reader clips={[l.catHere, l.catNotHere, l.catAway]} pause />
    <LetterCard upper="С" picture="Juice" />
    <p><b lang="uk">С</b> looks like a Latin C. Think of the beginning of <i>see</i>, never the sound of <b lang="uk">К</b>. In {inline(w.juice)}, the consonant is soft.</p>
    <div className="beside">
      <figure><Table window /></figure>
      <div><Cue action="repeat" /><Reader clips={[w.juice, w.cat, l.juiceHere, l.catThere]} pause /></div>
    </div>
    <h3><Cue action="listen" /></h3>
    <p>Which word do you hear?</p>
    <SetWithKey count={4} model={<Reader clips={[l.listenKey, l.notNo]} />}>
      <div className="cards quiz">{pairs.map((options, i) => <Question key={i} number={i + 1}
        heard={reading(options[1])} options={options} answer={1} />)}</div>
    </SetWithKey>
    <h3>{inline(l.notHere)}</h3>
    <div className="beside fixed-photo">
      <figure><Table family /></figure>
      <div>
        <p>Someone has mixed up the two places. Choose the correction, then say it aloud.</p>
        <SetWithKey count={4} model={<Conversation {...t.mixed} />}>
          {placeOptions.map((options, i) => <Question key={i} number={i + 1} prompt={read(t.mixed.lines[2 * i].line)}
            options={options} answer={[0, 1, 1, 0][i]} />)}
        </SetWithKey>
      </div>
    </div>
    <p>You can also give the correct location straight away.</p>
    <Conversation {...t.short} />
    <h3><Cue action="write" /> <span lang="uk">Е е · С с</span></h3>
    <div className="cards">
      <CopyLetter upper="Е" pair="не" words={['не']} />
      <CopyLetter upper="С" pair="сі" words={['сік']} />
    </div>
    <Trace lines={['не', 'сі', 'ік', 'Сі']} />
    <Trace lines={['не', 'ні', 'сік']} />
    <p><b>Watch out:</b> Keep <b lang="uk">с</b> open. Give <b lang="uk">е</b> a visible loop.</p>
    <p>Write the sentences in joined handwriting.</p>
    <p className="read">{read(l.juiceHere)}<br />{read(l.catNotHere)}</p>
    <Attempt label="Show a sample answer"><Joined text={l.juiceHere.uk} /><Joined text={l.catNotHere.uk} /><Trace lines={[l.juiceHere.uk, l.catNotHere.uk]} /></Attempt>
    <p>Are {inline(w.not)} and {inline(w.here)} separate words?</p>
  </section>;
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
  return <div className={picture ? 'beside' : undefined}>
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
    <div className="frames">
      <Photo of="Juice" /><Photo of="Cocoa" />
      <Surprise reveal={revealed} />
    </div>
    <p>Answer aloud. If the guess is wrong, say so.</p>
    <RolePlay talk={t.guess} onReply={index => { if (index === 4) reveal(true); }} />
    <Attempt label="Show a sample answer"><Conversation {...t.guess} show={[0, 1, 2, 3, 4, 5]} /></Attempt>
    <p>{inline(l.shortNo)} is enough for the second picture.</p>
    <p>Did you use {inline(w.no)} to answer and {inline(w.not)} to correct the guess?</p>
  </>;
}

function This() {
  const options = [[l.cat, l.notCat], [l.juice, l.notJuice], [l.notJuice, l.juice], [l.dad, l.notDad]];
  return <section id="this">
    <h2><span lang="uk">Ц ц</span> — {inline(l.cat)}</h2>
    <LetterCard upper="Ц" picture="This" />
    <p>Listen to the very end of the English word <i>cats</i>. Ukrainian <b lang="uk">Ц</b> has a similar sound, but it can come right at the beginning of a word. Keep it hard before <b lang="uk">е</b>.</p>
    <div className="beside">
      <div className="cards places"><Photo of="Cat" point /><Photo of="Juice" point /></div>
      <Reader clips={[w.this, l.cat, l.juice]} pause />
    </div>
    <p>{inline(l.cat)} — This is a cat.<br />{inline(l.juice)} — This is juice.</p>
    <p>Put {inline(w.this)} before a name or a thing. You don’t need a separate word for <i>is</i>.</p>
    <Cue action="repeat" />
    <Photos />
    <h3><Cue action="read" /> {inline(t.chair.lines[0].line)}</h3>
    <p>Remember those ears behind the chair? This time, read the conversation yourself.</p>
    <div className="cards places"><Chair /><Chair reveal /></div>
    <ReadFirst talk={t.chair} />
    <p>Did your first line sound like a question?</p>
    <h3>{inline(t.cups.lines[0].line)}</h3>
    <div className="beside drinks">
      <div className="cards places">
        <figure><Photo of="Juice" /><figcaption>🥤 {inline(w.juice)}</figcaption></figure>
        <figure><Photo of="Cocoa" /><figcaption>☕ {inline(w.cocoa)}</figcaption></figure>
      </div>
      <Conversation {...t.cups} />
    </div>
    <p>{inline(l.notJuice)} — This isn’t juice.</p>
    <Cue action="repeat" />
    <Reader clips={[l.juice, l.notJuice, l.cocoa]} pause />
    <h3><Cue action="read" /> {inline(w.this, 'Це')} … / {inline(l.negative)}</h3>
    <ol className="gallery">{(['Cat', 'Cocoa', 'Juice', 'Dad'] as const).map(of => <li key={of}><Photo of={of} /></li>)}</ol>
    <p>Choose the matching sentence.</p>
    <SetWithKey count={4} model={<Reader clips={[l.cat, l.notJuice, l.juice, l.dad]} />}>
      <div className="cards quiz">{options.map((pair, i) => <Question key={i} number={i + 1} options={pair} answer={[0, 1, 1, 0][i]} />)}</div>
    </SetWithKey>
    <h3><Cue action="listen" /> {inline(t.cups.lines[0].line)}</h3>
    <Guess />
    <h3><Cue action="write" /> <span lang="uk">Ц ц</span></h3>
    <CopyLetter upper="Ц" pair="це" words={['Це', 'це']} />
    <Trace lines={['Це', 'це']} />
    <Trace lines={[l.cat.uk]} />
    <p><b>Watch out:</b> The loop below <b lang="uk">ц</b> is much shorter than the one below <b lang="uk">у</b>.</p>
    <p>Trace the first sentence. Write the second on your own.</p>
    <p className="read">{read(l.cat)}<br />{read(l.notJuice)}</p>
    <Attempt label="Show a sample answer"><Joined text={l.cat.uk} highlight="Ц" /><Joined text={l.notJuice.uk} highlight="Ц" /></Attempt>
    <p>Check the little loop and the space after {inline(w.this, 'Це')}.</p>
  </section>;
}

function Names() {
  return <section id="names">
    <h2>{inline(l.name)}</h2>
    <p>Put your pen down for a moment. You know this question by ear.</p>
    <div className="beside">
      <figure><Meet /><figcaption><Badge person={t.name.lines[1].speaker} first /></figcaption></figure>
      <Conversation {...t.name} show={[1]} />
    </div>
    <h3><Cue action="repeat" /></h3>
    <Reader clips={[l.name]} pause />
    <p>Now she’s asking you. Answer with your own name.</p>
    <RolePlay talk={t.yourName} picture={() => <Meet pupil />} />
    <Attempt label="Show a sample answer"><Conversation {...t.yourName} show={[0, 1]} /></Attempt>
    <p>Did you finish the sentence with your name?</p>
  </section>;
}

function Olena() {
  const blends = [l.blendMum, l.blendDad, l.blendCinema, l.blendVillage];
  return <section id="olena">
    <h2><span lang="uk">Л л</span> — {inline(l.olena)}</h2>
    <LetterCard upper="Л" picture="Olena" />
    <p>Now you can read her name.</p>
    <Cue action="repeat" />
    <Reader clips={[w.olena, l.olena, l.olenaHere]} pause />
    <p>The <b lang="uk">л</b> in {inline(w.olena)} is hard. Listen for it just before <b lang="uk">е</b>.</p>
    <div className="frames">
      <figure><Photo of="Village" /><figcaption>{inline(w.village)} — village</figcaption></figure>
      <figure><Photo of="Summer" /><figcaption>{inline(w.summer)} — summer</figcaption></figure>
      <figure><Photo of="Cinema" /><figcaption>{inline(w.cinema)} — cinema, film</figcaption></figure>
    </div>
    <Reader clips={[l.villageSummer, l.olenaSummer, l.villageJuice]} pause />
    <p>Hard <b lang="uk">л</b> in {inline(w.village)}, soft <b lang="uk">л</b> in {inline(w.summer)}. The <b lang="uk">с</b> in {inline(w.village)} is hard before <b lang="uk">е</b>.</p>
    <h3><Cue action="read" /></h3>
    <p>Read across each row. Then listen and compare.</p>
    <table className="read" lang="uk"><tbody>{blends.map(line =>
      <tr key={line.id}>{line.uk.split(' — ').map((part, i) => <td key={i}>{part}</td>)}</tr>)}</tbody></table>
    <Attempt label="Show correct answers"><Reader clips={blends} pause /></Attempt>
    <p>In {inline(w.mum)} and {inline(w.dad)}, the first syllable stands out. In {inline(w.cinema)} and {inline(w.village)}, it’s the last.</p>
    <Cue action="repeat" />
    <Reader clips={[l.mumDad, l.cinemaVillage, l.village, l.cinema]} pause />
    <h3><Cue action="write" /> <span lang="uk">Л л</span></h3>
    <CopyLetter upper="Л" pair="ле" words={['Олена', 'село']} />
    <Trace lines={['ле', 'ел', 'ло']} />
    <Trace lines={['Ол', 'ле', 'на']} />
    <Trace lines={['се', 'ен']} />
    <div className="row"><Joined text={w.olena.uk} quiz /><Joined text={w.village.uk} quiz /></div>
    <Trace lines={[plain(w.olena), plain(w.village)]} />
    <p><b>Watch out:</b> Keep the little starting hook of <b lang="uk">л</b>, even inside a word.</p>
    <p>Stress marks are reading aids. You normally leave them out when writing Ukrainian by hand.</p>
    <p>Copy the sentence once. Cover it and write it again.</p>
    <p className="read">{read(l.olena)}</p>
    <Attempt label="Show a sample answer"><Joined text={l.olena.uk} stress highlight="л" /><Trace lines={['Ол', 'ле', 'ен', 'на', plain(l.olena)]} /></Attempt>
    <p>Check the capital <b lang="uk">О</b> and the joins in <b lang="uk">ле</b> and <b lang="uk">на</b>.</p>
  </section>;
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
  return <section id="sounds">
    <h2><Cue action="listen" /> <Cue action="repeat" /></h2>
    <p>You’ve met all these sounds. Now listen to them side by side.</p>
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
    <p>The consonants in the right column are soft before <b lang="uk">і</b>. The <b lang="uk">к</b> in {inline(w.cat)} and {inline(w.cinema)} changes only slightly.</p>
    <Reader clips={[l.hard, l.soft, l.catCinema]} pause />
    <h3><Cue action="listen" /> ① / ②</h3>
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
        <p>That last pair was for your ears only. You’ll learn the new letter in the first word later.</p>
      </div>}>
        <Question number={4} prompt={<span lang="uk">Л</span>} heard={reading(l.softL)} options={['①', '②']} answer={0} example={w.hatch} />
      </SetWithKey>
    </div>
    <h3><Cue action="listen" /></h3>
    <p>Tap the stressed vowel.</p>
    <SetWithKey count={4} model={<Reader clips={[l.stressKey, l.priceMum]} />}>
      <div className="cards quiz">{stress.map(([word, options, answer], i) => <Question key={word.id}
        number={i + 1} prompt={<span lang="uk">{plain(word)}</span>} heard={reading(word)} options={options} answer={answer} solution={word} />)}</div>
    </SetWithKey>
    <h3><Cue action="read" /> <Cue action="repeat" /></h3>
    <p>Try these pairs aloud before you listen. Then repeat any pair you’d like to practise.</p>
    <ol className="read">{pairs.map(pair => <li key={pair.id}>{read(pair)}</li>)}</ol>
    <Attempt label="Show correct answers"><Reader clips={pairs} pause /></Attempt>
    <p>Check the hard consonants before <b lang="uk">е</b> and the final stress in {inline(l.villageCinema)}.</p>
  </section>;
}

export function PictureMatch() {
  const pictures: [Subject, Subject][] = [['Juice', 'Cocoa'], ['Mom', 'Olena'], ['Cocoa', 'Juice']];
  const answers = t.fix.lines.filter((_, i) => i % 2).map(item => item.line);
  const options = [[answers[0], answers[2]], [l.notOlena, answers[1]], [answers[2], answers[0]]];
  return <SetWithKey count={3} model={<Conversation {...t.fix} />}>
    {pictures.map(([wrong, right], i) => <div key={wrong} className="beside correction">
      <div className="cards places"><Photo of={wrong} crossed /><Photo of={right} /></div>
      <Question number={i + 1} prompt={read(t.fix.lines[2 * i].line)} options={options[i]} answer={[0, 1, 0][i]} />
    </div>)}
  </SetWithKey>;
}

function Contrast() {
  const [second, point] = useState(false);
  return <section id="contrast">
    <h2>{inline(l.parents)}</h2>
    <div className="beside"><figure><Album second meeting /></figure><Conversation {...t.album} /></div>
    <p>{inline(t.album.lines[1].line)} — And this?</p>
    <div className="beside parents">
      <figure><Album second={second} /></figure>
      <Turn exchange={{ speaker: maks, line: l.maksParents }} help="repeat" onPress={() => point(false)} onEnd={() => point(true)} />
    </div>
    <p>{inline(l.parents)} — This is Mum, and this is Dad.</p>
    <p>Use {inline(w.and)} to put two people or things side by side and show a difference. Notice the comma before {inline(w.and)}.</p>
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
    <h3>{inline(l.correction)}</h3>
    <div className="beside"><figure><Table cocoa /></figure><Conversation {...t.correct} /></div>
    <p>{inline(l.correction)} — It’s not juice, it’s cocoa.</p>
    <p>You can correct a guess in one sentence: {inline(l.negate)}</p>
    <Cue action="repeat" />
    <Reader clips={[l.correction, l.noJuiceCocoa]} pause />
    <h3><Cue action="read" /> {inline(l.contrast)}</h3>
    <p>Choose the correction. Say it aloud.</p>
    <PictureMatch />
    <p>The crossed-out picture comes after {inline(w.not)}. The correct one comes after {inline(w.and)}.</p>
    <h3>{inline(t.album.lines[1].line)}</h3>
    <p>At the start of a sentence, {inline(w.and)} can move on to the next thing or person.</p>
    <div className="beside paired">
      <div className="cards places"><Photo of="Village" /><Photo of="Poppy" /></div>
      <Reader clips={[l.villagePoppy]} />
      <figure><Yard far="Dad" simple /></figure>
      <Reader clips={[l.andMum]} />
    </div>
    <p>{inline(t.phone.lines[6].line)} — What about Mum?</p>
    <p>Ask about the second photo.</p>
    <RolePlay talk={t.askPhoto} picture={index => <Album second={index >= 2} covered={index < 2} />} />
    <Attempt label="Show a sample answer"><Conversation {...t.askPhoto} show={[0, 1, 2]} /></Attempt>
    <p>Did your question invite him to name the next person?</p>
  </section>;
}

function Handwritten() {
  const sentences = [l.notJuice, l.olenaThere, l.catDad];
  const [highlight, setHighlight] = useState('');
  const printed = [l.catDad, l.notJuice, l.olenaThere];
  return <>
    <h3><Cue action="read" /> Someone’s handwriting</h3>
    <p>Match each handwritten line to its printed version.</p>
    <SetWithKey count={3} model={<>
      <div className="row">{[...'цлінес'].map(letter => <button key={letter} type="button" lang="uk"
        aria-pressed={highlight === letter} onClick={() => setHighlight(highlight === letter ? '' : letter)}>{letter}</button>)}</div>
      {sentences.map(line => <div key={line.id}>
        <Joined text={line.uk} highlight={highlight} stress />
        <Reader clips={[line]} />
        <Trace lines={[plain(line).replace(',', ' ')]} />
      </div>)}
    </>}>
      <div className="cards quiz">{sentences.map((line, i) => <Question key={line.id} number={i + 1}
        handwritten={<Joined text={line.uk} quiz />} options={['①', '②', '③']} answer={printed.indexOf(line)} example={line} />)}</div>
      <p>Printed versions:</p>
      {printed.map((line, i) => <div className="read" key={line.id}>{'①②③'[i]} {read(line)}</div>)}
    </SetWithKey>
    <h3><Cue action="write" /> A note from memory</h3>
    <ol className="gallery"><li><Photo of="Cat" /></li><li><Photo of="Juice" crossed /></li><li><Yard near="Mom" far="Dad" simple /></li></ol>
    <p>Write a caption for each picture on paper. Use joined handwriting.</p>
    <ol><li>This is a cat.</li><li>This isn’t juice.</li><li>Mum’s here, but Dad’s over there.</li></ol>
    <p>Try all three before opening the model.</p>
    <Attempt label="Show a sample answer"><ol>{[l.cat, l.notJuice, l.places].map(line => <li key={line.id}>
      <Joined text={line.uk} /><Reader clips={[line]} /><Trace lines={plain(line).replace(/[,.]/g, '').split(' ')} />
    </li>)}</ol></Attempt>
    <p>Check your joins, the dot over <b lang="uk">і</b>, the spaces around {inline(w.not)}, and the comma before {inline(w.and)}.</p>
  </>;
}

function Twelve() {
  const words: [Subject, string, Clip][] = [
    ['Cat', 'ткі', w.cat], ['Juice', 'ікс', w.juice], ['Village', 'осле', w.village], ['Cinema', 'ноік', w.cinema],
    ['Poppy', 'кам', { ...w.poppy, en: 'a poppy' }], ['Tomato', 'татом', w.tomato],
  ];
  const photos: [Subject, Subject, Clip][] = [
    ['Mom', 'Dad', l.parents], ['Olena', 'Cat', l.olenaAndCat], ['Village', 'Poppy', l.villagePoppy], ['Juice', 'Cocoa', l.drinks],
  ];
  return <section id="twelve">
    <h2><Cue action="read" /> Twelve letters</h2>
    <p>You can now read and write all twelve:</p>
    <div className="read" lang="uk">А а　 М м　 Т т　 О о　 У у　 К к<br />Н н　 І і　 Е е　 С с　 Ц ц　 Л л</div>
    <h3>From letters to words</h3>
    <p>Put the letters in order. The last two pictures bring back words from Lesson 1.</p>
    <SetWithKey count={6} model={<Reader clips={[l.catJuice, l.villageCinema, l.poppyTomato]} />}>
      <div className="cards quiz">{words.map(([subject, tiles, answer], i) =>
        <BuildWord key={subject} number={i + 1} prompt={<Photo of={subject} />} tiles={tiles} answer={answer} />)}</div>
    </SetWithKey>
    <h3><Cue action="read" /> From words to sentences</h3>
    <p>Read the captions aloud.</p>
    <ol className="gallery captions">{photos.map(([left, right, caption]) => <li key={left}>
      <div className="cards places"><Photo of={left} /><Photo of={right} /></div>
      <div className="read">{read(caption)}</div>
    </li>)}</ol>
    <Attempt label="Show correct answers"><Reader clips={photos.map(([, , caption]) => caption)} /></Attempt>
    <p>Did you keep <b lang="uk">ц</b> hard in {inline(w.this)} and stress the last vowel in {inline(w.village)}?</p>
    <Handwritten />
  </section>;
}

export function Counter({ customer }: { customer: boolean }) {
  const talk = customer ? t.customer : t.serve;
  return <>
    <RolePlay talk={talk} picture={index => <Cafe role={customer ? 'customer' : 'server'} hand={index >= (customer ? 2 : 1)} />} />
    <Attempt label="Show a sample answer"><Conversation {...talk} show={[0, 1, 2, 3]} /></Attempt>
  </>;
}

function Thanks() {
  return <section id="thanks">
    <h2>{inline(w.thanks)}</h2>
    <p>At the café, listen to what happens when someone hands you a drink. Learn these expressions by ear.</p>
    <div className="beside">
      <figure><Cafe hand /></figure>
      <Conversation {...t.thanks} show={[0, 1]} introduce={[t.thanks.lines[1].speaker]} />
    </div>
    <p>Learn the reply as one expression.</p>
    <h3><Cue action="listen" /> <Cue action="repeat" /></h3>
    {t.thanks.lines.map(item => <Turn key={item.line.id} exchange={item} pause help="repeat" />)}
    <div className="beside counter"><figure className="cafe-steps"><Cafe two /><Cafe two hand /></figure><Conversation {...t.cafe} /></div>
    <h3><Cue action="listen" /></h3>
    <p><b>1. You’re receiving a drink.</b></p>
    <p>Ask whether it’s juice. Then thank the person who hands it to you.</p>
    <Counter customer />
    <p>Did you ask first and say {inline(w.thanks)} after receiving the drink?</p>
    <p><b>2. Now switch roles.</b></p>
    <p>You’re handing over the juice. Answer the question and respond to the thanks.</p>
    <Counter customer={false} />
    <p>{inline(w.yes, 'Так.')} is also enough for the first answer.</p>
    <p>Did you reply to {inline(w.thanks)} with {inline(l.welcome)}?</p>
    <h3>{inline(l.welcome)}</h3>
    <p>The same expression can do three different jobs. Just listen.</p>
    <div className="beside counter"><figure className="cafe-steps"><Cafe /><Cafe hand /><Cafe served /></figure><Conversation {...t.please} show={[0, 1]} /></div>
    <p>After {inline(w.thanks)}, the reply means <i>You’re welcome!</i></p>
    <div className="beside price">
      <figure><Photo of="Price" /><figcaption>{inline(w.price)} — price</figcaption></figure>
      <Reader clips={[w.price, l.thisPrice]} pause />
    </div>
    <p>Hear the difference? Hard <b lang="uk">ц</b> in {inline(w.this)}, soft <b lang="uk">ц</b> in {inline(w.price)}.</p>
  </section>;
}

export function LastPicture() {
  return <section id="last">
    <h2>{inline(l.olena)} {inline(l.andWhat)}</h2>
    <h3><Cue action="read" /></h3>
    <figure><Yard near="Mom" far="Dad" phone cat /></figure>
    <p>Read both parts of the conversation without the recording first.</p>
    <ReadFirst talk={t.phone} />
    <p>Every letter in this conversation is one you now know.</p>
    <h3><Cue action="listen" /> Your turn</h3>
    <p>Answer aloud in the pauses. Give full sentences.</p>
    <ol>
      <li>Identify the woman.</li>
      <li>Identify the drink.</li>
      <li>Correct the guess about the cat’s location.</li>
      <li>Confirm where the cat is.</li>
      <li>Say where the woman and the cat are in <b>one sentence</b> using {inline(w.and)}.</li>
    </ol>
    <RolePlay talk={t.bench} picture={index => <Bench focus={Math.floor(index / 2)} />} lastStep={<>5. <span lang="uk">{w.and.uk}</span></>} />
    <Attempt label="Show a sample answer">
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
  </section>;
}

function Review() {
  const use: [Clip[], string][] = [
    [[w.this], 'this, that'], [[w.yes, w.no], 'yes / no'], [[w.not], 'not'], [[w.here, w.there], 'here / over there'],
    [[w.and], 'and, but'], [[w.cat], 'cat'], [[w.juice], 'juice'], [[w.mum, w.dad], 'Mum / Dad'],
  ];
  return <section id="review" className="review">
    <h2>A quick review</h2>
    <div className="beside">
      <div>
        <h3>To use</h3>
        <table><tbody>{use.map(([[first, second], meaning]) => <tr key={first.id}>
          <td>{inline(first)}{second && <> / {inline(second)}</>}</td><td>{meaning}</td>
        </tr>)}</tbody></table>
        {[l.cat, l.notJuice, l.olena, l.places].map(line => <div key={line.id}>{inline(line)}</div>)}
      </div>
      <div>
        <h3>By ear</h3>
        {[l.name, t.yourName.lines[1].line, w.thanks, l.welcome].map(line => <div key={line.id}>{inline(line)}</div>)}
        <h3>To recognise</h3>
        <table><tbody>{[w.village, w.cinema, w.poppy, w.cocoa, w.tomato, w.summer, w.price].map(word => <tr key={word.id}>
          <td>{inline(word)}</td><td>{word === w.tomato ? <>tomato (usually {inline(w.secondTomato)})</> : word.en}</td>
        </tr>)}</tbody></table>
      </div>
    </div>
    <details className="extras">
      <summary>More examples to listen to</summary>
      <div className="beside">
        <figure><Yard near="Dad" far="Mom" simple /></figure><Reader clips={[l.reversePlaces]} />
        <figure><Yard near="Mom" far="Dad" simple /></figure><Reader clips={[l.places]} />
        <figure><Yard near="Cat" far="Olena" simple /></figure><Reader clips={[l.catOlena]} />
        <figure><Yard near="Olena" far="Cat" simple /></figure><Reader clips={[l.olenaCat]} />
        <figure><Table reverse /></figure><Conversation {...t.extra} />
        <div className="cards places"><Chair /><Chair reveal /></div><Conversation {...t.chair} />
      </div>
    </details>
  </section>;
}

const parts = {
  start: 'Is that a cat?', places: 'Here and there', cat: 'Cat and no', juice: 'Not and juice',
  this: 'This is…', names: 'Names', thanks: 'Thank you', olena: 'Olena', contrast: 'Compare pictures', sounds: 'Hard and soft',
  twelve: 'Twelve letters', last: 'One last picture', review: 'A quick review',
};
export default function Trial({ files, sources }: { files: AudioFiles; sources?: AudioFiles }) {
  const [night, setNight] = useState(false);
  return <div data-trail-post="" data-theme={night ? 'dark' : 'light'} className="learning">
    <Speech files={files} sources={sources} words={vocabulary}>
      <main data-a1-lesson="2">
        <Progress lesson={2} parts={parts} night={night} toggle={() => setNight(!night)} />
        <article>
          <Start /><Cat /><Juice /><This /><Names /><Thanks /><Olena /><Contrast /><Sounds /><Twelve /><LastPicture /><Review />
          <footer>
            <a href="#start">↑ Back to the start</a>
            <p>Letter videos and recordings by <a href="https://www.ukrainianlessons.com/">Anna Ohoiko</a>.
              Additional recordings by Halia Raptova and Zhenia Muzyka via Wikimedia Commons, and computer voices by Google Gemini.</p>
          </footer>
        </article>
      </main>
    </Speech>
  </div>;
}
