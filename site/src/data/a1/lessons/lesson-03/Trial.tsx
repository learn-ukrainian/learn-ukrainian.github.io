import { Fragment, useState } from 'react';
import { Progress } from '../../../../trail-post/lesson/Progress';
import { Badge, Conversation, directions, Line, Speech, Timed, Turn, type AudioFiles, type Clip } from '../../../../trail-post/lesson/Speech';
import { BuildWord, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { Card, Joined, Trace, Writing } from '../../../../trail-post/lesson/LetterPractice';
import { alphabetRows } from '../lesson-01/alphabet';
import { AnimalChoice, Ask, Attempt, Choose, Countdown, Dictation, DrinkNote, HiddenConversation, Listen, Match, Model, Note, PracticeTalk, Reading } from './Exercises';
import { Animal, Crowd, Distance, Meeting, Mystery, Photo, PortraitCard, Search, Snapshot, TableScene, Tile, Town } from './Park';
import { commands, friend, l, marta, olena, onsets, partner, read, roman, scenes as s, vocabulary, w, you } from './sounds';
import '../../../../trail-post/lesson/art.css';
import '../../../../trail-post/lesson/learning.css';
import './park.css';

const { Cue, Repeat } = directions(commands);
const inline = (clip: Clip, text = clip.uk) => <Line clip={clip} text={text} help="known" />;
const vowelOptions = ['и','і'];
const hi = { ...w.pryvit, uk: 'приві́т', en: 'hi' };
const examples = { Р: w.roman, П: w.park, И: w.ty, В: w.vin, Х: w.khto, Д: w.de };
function LetterCard({ upper }: { upper: keyof typeof examples }) {
  const [,lower,,video] = alphabetRows.find(row => row[0] === upper)!;
  const pictures = { Р: <PortraitCard who="Roman" />, П: <Tile item="park" />, И: <Meeting />, В: <PortraitCard who="Roman" />,
    Х: <Mystery kind="who" />, Д: <Mystery kind="where" /> };
  return <div className="cards letter-cards">
    <Card letter={{ upper, lower, video, word: examples[upper], today: true, sound: upper === 'И' ? w.y : undefined }} />
    <figure>{pictures[upper]}</figure>
  </div>;
}

function ParkPhoto() {
  const lines = [l.tseOlena,l.olenaTut,l.juiceHere,l.aKit,l.kitTam];
  return <>
    <header id="photo">
      <Photo />
      <div>
        <h1>3. {inline(l.khtoTse)} {inline(l.deKit)}</h1>
        <Turn exchange={read(l.khtoTse)} />
        <Turn exchange={read(l.deKit)} continuation />
        <p>Just listen for now. By the end of the lesson, you’ll be able to read both questions, ask them yourself and write the answers.</p>
        <p>You’ll need a pen and some lined paper.</p>
      </div>
    </header>
    <section id="near">
      <h2>1. {inline(l.tutQ)} {inline(l.tamQ)}</h2>
      <div className="beside">
        <figure><Distance near="Olena" far="cat" juice /><figcaption className="row">{inline(w.tut)} {inline(w.tam)}</figcaption></figure>
        <div>
          <p>📷 marks where you’re looking from.</p>
          <Cue action="read" />
          <div className="read" lang="uk">{lines.map(line => <p key={line.id}>{line.uk}</p>)}</div>
          <p>Read aloud. Make the question sound different from the statements.</p>
          <Model clips={lines} />
        </div>
      </div>
      <p>Did your voice rise when you asked {inline(l.aKit)}</p>
      <h3>{inline(l.tutQ)} {inline(l.tamQ)}</h3>
      <figure><Distance near="Olena" far="cat" juice /></figure>
      <p>Choose the answers that fit the picture.</p>
      <Choose rows={[
        [l.olenaQ, [l.yesOlena,l.noOlena], 0],
        [l.juiceQ, [l.yesJuice,l.noJuice], 1],
        [s.match.lines[6].line, [l.yesCat,s.match.lines[7].line], 1],
        ['Сік тут, а кіт …', [{ ...w.tut, uk: 'тут.' },{ ...w.tam, uk: 'там.' }], 1, l.juiceCat],
      ]} />
      <p>{inline(w.tut,'Тут')} is close to the camera. {inline(w.tam,'Там')} is farther away.</p>
    </section>
  </>;
}

function ParkLetters() {
  return <section id="park">
    <h2>2. <span lang="uk">Р р • П п</span></h2>
    <h3 lang="uk">Р р</h3>
    <LetterCard upper="Р" />
    <p>Ukrainian <b lang="uk">Р</b> looks like English P. Listen for a quick tap or roll at the beginning of {inline(w.roman)}.</p>
    <p>You can now read another name you’ve heard before.</p>
    <div className="duo portraits">
      <figure><PortraitCard who="Roman" />{inline(w.roman)}</figure>
      <figure><PortraitCard who="Marta" />{inline(w.marta)}</figure>
    </div>
    <Cue action="read" />
    <div lang="uk" className="read"><p>Рома́н • Ма́рта</p><p>Це Рома́н. А це Ма́рта.</p></div>
    <p>Read both names and the two sentences aloud.</p>
    <Attempt><Repeat /><Reading clips={[{...w.roman,uk:w.roman.uk+'.'},{...w.marta,uk:w.marta.uk+'.'},l.tseRoman,l.aTseMarta]} pauses /></Attempt>
    <p>Can you hear <b lang="uk">р</b> at the beginning of {inline(w.roman)} and inside {inline(w.marta)}?</p>
    <h3 lang="uk">П п</h3>
    <LetterCard upper="П" />
    <p>Listen to {inline(w.park)}. The first sound comes without the strong puff of air you may expect at the beginning of an English word. The tap or roll comes after {inline(l.vowelA)}.</p>
    <div className="beside">
      <figure><Distance near="Roman" far="Marta" gate /><figcaption className="row">{inline(w.tut)} {inline(w.tam)}</figcaption></figure>
      <div><Repeat /><Reading clips={[w.park,l.tsePark,l.romanMarta]} pauses /></div>
    </div>
    <details className="practice"><summary lang="uk">✍️ Р р • П п</summary>
      <Cue action="write" />
      <p>Watch each letter take shape. Trace it, then write it twice on paper without tracing.</p>
      <div className="cards"><Writing upper="Р" pair="ар" words={['Роман','Марта']} /><Writing upper="П" pair="па" words={['парк']} /></div>
      <div className="row compare"><Joined text="п" /> • <Joined text="р" highlight="р" /></div>
      <p>Handwritten <b lang="uk">п</b> resembles a handwritten Latin <i>n</i>. It stays inside the writing line. <b lang="uk">р</b> goes below it.</p>
      <Trace lines={['Ро','ар','па','рк','Роман','Марта','парк']} />
      <div className="duo read" lang="uk"><span>Ро → Рома́н</span><span>ар → Ма́рта</span><span>па → парк</span><span>рк → парк</span></div>
      <p>Copy the three words in joined handwriting.</p>
      <p className="read" lang="uk">Рома́н • Ма́рта • парк</p>
      <Attempt><div className="row"><Joined text={w.roman.uk} /> • <Joined text={w.marta.uk} /> • <Joined text={w.park.uk} /></div></Attempt>
      <p>Can you tell <b lang="uk">п</b> and <b lang="uk">р</b> apart in your own writing?</p>
    </details>
  </section>;
}

function Vowels() {
  return <section id="vowels">
    <h2>3. {inline(w.y,'И')} {inline(w.y)} • {inline(w.i,'І')} {inline(w.i)}</h2>
    <div className="beside"><Meeting phone /><Conversation {...s.arrival} show={[0,1]} /></div>
    <p>{inline(w.ty,'Ти')} means <i>you</i> when you’re speaking informally to one person: a friend, a relative or a peer you’re on familiar terms with.</p>
    <LetterCard upper="И" />
    <p>{inline(w.y,'И')} and {inline(w.i,'І')} are different vowels. {inline(w.y,'И')} sounds a little lower and less bright than {inline(w.i,'І')}. Listen to the contrast, then copy the recording.</p>
    <Repeat />
    <Reading clips={[w.i,w.y,l.iY,l.yI]} pauses />
    <div className="duo animals">
      <figure><Animal /><Line clip={w.kit} mark="і" help="repeat" /></figure>
      <figure><Animal whale /><Line clip={w.kyt} mark="и" help="repeat" /></figure>
    </div>
    <Reading clips={[l.kitKyt,l.kytKit,w.ty,l.tyTut,l.tyTam]} pauses />
    <p>One letter makes the difference between a cat and a whale.</p>
    <h3>🎧 {inline(w.kit,'Кіт?')} {inline(w.kyt,'Кит?')}</h3>
    <p>Tap the animal you hear.</p>
    <div className="ear">{[w.kyt,w.kit,w.kit,w.kyt].map((clip,i) => <AnimalChoice key={i} clip={clip} number={i+1} />)}</div>
    <h3>🎧 {inline(w.y,'И?')} {inline(w.i,'І?')}</h3>
    <div className="duo sample"><figure><Tile item="cheese" />{inline(w.syr)}</figure>
      <Reading clips={[w.syr,l.thisCheese]} /></div>
    <p>Now choose the vowel you hear inside each word.</p>
    <SetWithKey count={6} model={<Reading clips={[l.yWords,l.iWords]} pauses />}>
      <Listen clips={[w.ty,w.sik,w.kit,w.kyt,w.ni,{ ...w.syr, en: 'cheese 🧀' }]} options={vowelOptions} answers={[0,1,1,0,1,0]} />
    </SetWithKey>
    <p>Still unsure? Replay the vowels on their own.</p>
    <Reading clips={[l.vowelCheck]} />
    <details className="practice"><summary lang="uk">✍️ И и</summary>
      <Cue action="write" />
      <div className="row compare"><Joined text="и" /> • <Joined text="і" /></div>
      <p>Handwritten {inline(w.y)} loses the straight diagonal you see in print. It resembles a handwritten Latin <i>u</i>. There’s no dot. Handwritten {inline(w.i)} has one downstroke and a dot.</p>
      <Writing upper="И" pair="ти" words={['ти','кит','сир']} />
      <Trace lines={['ти','Ти','ки','ир','кит','сир']} />
      <div className="duo read" lang="uk"><span>ти → ти</span><span>ки → кит 🐋</span><span>ир → сир 🧀</span><span>Ти → Ти тут?</span></div>
      <p>Write the question yourself.</p>
      <p className="read" lang="uk">Ти тут?</p>
      <Attempt><Joined text={l.tyTut.uk} /></Attempt>
      <p>Check the two downstrokes of {inline(w.y)} and the space between the words.</p>
    </details>
  </section>;
}

function Pronouns() {
  const he = { ...w.vin, uk: 'Він' }, she = { ...w.vona, uk: 'Вона́' };
  return <section id="pronouns">
    <h2>4. <span lang="uk">В в</span> • {inline(w.pryvit)}</h2>
    <LetterCard upper="В" />
    <p>Ukrainian <b lang="uk">В</b> looks like English B. Listen to the smooth, continuous sound at the beginning of {inline(w.vin)}.</p>
    <div className="beside">
      <Distance near="Roman" far="Marta" />
      <div><Reading clips={[l.romanHe,l.martaShe]} />
        <div className="duo">
          <Badge person={roman} /><Badge person={marta} />
          <div>{inline(w.vin)} — he</div><div>{inline(w.vona)} — she</div>
          <div>{inline(l.vinTut)}</div><div>{inline(l.vonaTam)}</div>
        </div>
      </div>
    </div>
    <Repeat /><Reading clips={[w.vin,w.vona,l.romanTut,l.martaTam,l.heAndShe]} pauses />
    <p>Notice the two beats in {inline(w.vona)}. The second one is stronger.</p>
    <Reading clips={[l.beatsVona]} pauses />
    <h3>📖 {inline(w.pryvit)}</h3>
    <p>You already know this greeting by ear. Now you know every letter in it.</p>
    <p lang="uk" className="read">П р и в і т</p>
    <Cue action="read" />
    <p lang="uk" className="read">Приві́т!</p>
    <p>Read it aloud before listening.</p>
    <Attempt><Reading clips={[w.pryvit]} pauses /></Attempt>
    <p>Check both vowels: {inline(w.y)} first, then stressed {inline(w.i)}.</p>
    <div className="beside"><Meeting /><Conversation {...s.greet} /></div>
    <h3>{inline(he,'Він?')} {inline(she,'Вона́?')} {inline(w.ty,'Ти?')}</h3>
    <p>Choose the missing word.</p>
    <Choose rows={[
      ['Це та́то. … тут.', [he,she], 0, l.dadHere],
      ['Це Оле́на. … там.', [he,she], 1, l.olenaThere],
      ['Це ма́ма. … тут.', [he,she], 1, l.momHere],
      ['Це Рома́н. … там.', [he,she], 0, l.romanThere],
    ]} pictures={(['Dad','Olena','Mom','Roman'] as const).map(who => <PortraitCard key={who} who={who} observers />)} />
    <Reading clips={[l.heShe]} />
    <div className="duo">{[l.martaHere,l.martaThere].map((line,i) => <div key={line.id}>
      <Meeting direct={i ? 'there' : 'here'} /><Turn exchange={{speaker:marta,line}} pause />
    </div>)}</div>
    <p>{inline(w.vin,'Він')} and {inline(w.vona)} refer to someone you’re talking <i>about</i>. {inline(w.ty,'Ти')} refers to the friend you’re talking <i>to</i>.</p>
    <p>Greet your friend and check whether they’ve reached the meeting point.</p>
    <div className="duo">{['1. 📍 Here?', '2. 📍 Over there?'].map((text,i) =>
      <div key={text}><div className="row"><Badge person={friend} /><Badge person={you} first={i === 0} /></div>{text}</div>)}</div>
    <Attempt><Turn exchange={{speaker:you,line:l.youHere}} /><Turn exchange={{speaker:you,line:l.youThere}} continuation /></Attempt>
    <p>Did you speak directly to your friend?</p>
    <h3 lang="uk">👋 В • И • І • П • Р • Т</h3>
    <p>Build the greeting from the letters. Try without looking back.</p>
    <SetWithKey count={1} model={<p className="read" lang="uk">П → р → и → в → і → т</p>}>
      <BuildWord number={1} prompt={null} tiles="іПтрви" answer={w.pryvit} />
    </SetWithKey>
    <details className="practice"><summary lang="uk">✍️ В в</summary>
      <Cue action="write" />
      <Writing upper="В" pair="во" words={['Він','вона','він','привіт']} />
      <Trace lines={['Ві','во','ив','ві','Він','вона','він','привіт']} />
      <div className="duo read" lang="uk"><span>Ві → Він</span><span>во → вона́</span><span>ві → він</span><span>ив → приві́т</span></div>
      <p>Copy the two sentences.</p>
      <p className="read" lang="uk">{l.heShe.uk}</p>
      <Attempt><Joined text={l.heShe.uk} /></Attempt>
      <p>Check the capital <b lang="uk">В</b> and the small <b lang="uk">в</b>.</p>
      <p>Now watch the whole greeting being written. Trace it, then write it once from memory.</p>
      <Trace lines={['Пр','ри','ив','ві','іт','Привіт!']} />
      <Attempt><Joined text={w.pryvit.uk} /></Attempt>
      <p>Did you put the dot over the right letter?</p>
    </details>
  </section>;
}

function Reveal({ kind }: { kind: 'child' | 'cat' | 'door' }) {
  const [shown, show] = useState(false);
  const scene = kind === 'door' ? s.knock : s[kind];
  return <div className="beside">
    <Mystery kind={kind} reveal={shown} />
    <div><Conversation {...scene} show={kind === 'door' ? [0] : []} />
      <button type="button" className="action" aria-expanded={shown} onClick={() => show(!shown)}>{shown ? 'Back' : 'Next picture'}</button>
    </div>
  </div>;
}

function Names() {
  return <section id="names">
    <h2>5. {inline(w.pryvit)} {inline(l.informal)}</h2>
    <figure><Meeting first /></figure>
    <p>The name question still contains letters you haven’t learned. Listen to it as a whole. There’s no need to read or write it yet.</p>
    <div id="main-text"><Conversation {...s.meet} introduce={[olena]} show={[2,4]} /></div>
    <p>In this question, {inline(w.ty)} changes to {inline(w.tebe)}. The answer is the one you already know.</p>
    <Repeat /><Reading clips={[l.informal,l.meneRoman,l.informal,l.meneMarta]} pauses />
    <p>You can ask the question back in two ways. The short version is optional.</p>
    <div className="reader"><Turn exchange={read(l.askBack)} pause /><Turn exchange={read(l.andYou)} help="repeat" pause continuation /></div>
    <h3>🎧 {inline(l.polite)} {inline(l.informal)}</h3>
    <p>Listen for the change in the middle.</p>
    <Turn exchange={read(l.polite)} help="repeat" focus={w.vas.uk} />
    <Turn exchange={read(l.informal)} help="repeat" focus={w.tebe.uk} />
    <div className="duo">
      <figure><Meeting formal />🤝 {inline(l.polite)}<figcaption>Polite</figcaption></figure>
      <figure><Meeting first />👋 {inline(l.informal)}<figcaption>Informal</figcaption></figure>
    </div>
    <p>Which question do you hear?</p>
    <Listen clips={[l.informal,l.polite,l.informal]} answers={[1,0,1]} options={['🤝','👋']}
      explanations={[`👋 ${l.informal.uk} — Informal.`, `🤝 ${l.polite.uk} — Polite.`, `👋 ${l.informal.uk} — Informal.`]} />
    <h3>Your turn</h3>
    <div className="row"><Badge person={partner} first /><Badge person={you} /></div>
    <p>Reply to the greeting. Then give your name and ask hers in the same turn.</p>
    <PracticeTalk scene={s.name} hints={['👋','…　→　?']}>
      <p>These work too:</p>
      <Turn exchange={{speaker:you,line:l.youLong}} /><Turn exchange={{speaker:you,line:l.youShort}} continuation />
    </PracticeTalk>
    <p>Did you give your own name and ask hers? If you used the short version, try the full question once, too.</p>
  </section>;
}

function Who() {
  return <section id="who">
    <h2>6. <span lang="uk">Х х</span> • {inline(l.khtoTse)}</h2>
    <Reveal kind="child" />
    <LetterCard upper="Х" />
    <p>Ukrainian <b lang="uk">Х</b> looks like English X but makes one sound: a rough, breathy sound from the back of the mouth.</p>
    <p>Listen to {inline(w.khto)}. There’s no vowel between <b lang="uk">х</b> and <b lang="uk">т</b>.</p>
    <Repeat /><Reading clips={[w.khto,l.khtoTse]} pauses />
    <h3>{inline(s.guess.lines[0].line)} {inline(l.khtoTse)}</h3>
    <p>Two questions about the same photo:</p>
    <Conversation {...s.guess} />
    <p>{inline(s.guess.lines[0].line)} checks a guess. {inline(l.khtoTse)} asks who the person is.</p>
    <p>You can also ask {inline(l.khtoTse)} about an animal.</p>
    <Reveal kind="cat" />
    <h3>{inline(l.khtoTam)}</h3>
    <Reveal kind="door" />
    <Cue action="repeat" /><Reading clips={[l.khtoTse,l.khtoTam]} pauses />
    <details className="practice"><summary>Which question fits?</summary>
      <Choose rows={[
        ['Check your guess about the woman.', [l.khtoTam,l.olenaQ,l.khtoTse], 1],
        ['Someone knocks.', [l.khtoTam,s.guess.lines[0].line,l.khtoTse], 0],
        ['You have no idea who’s in the photo.', [l.martaQ,l.khtoTse,l.olenaQ], 1],
      ]} pictures={[<PortraitCard key="a" who="Olena" distant />,<Mystery key="b" kind="door" />,<Mystery key="c" kind="who" />]}
        model={<Conversation {...s.fits} />} />
    </details>
    <h3>{inline(l.khtoTse)} — {inline(w.tse,'Це')} …</h3>
    <p>Ask who it is <b>before</b> the answers appear. Then choose the answer.</p>
    <Choose askFirst rows={[
      [l.khtoTse,[l.tseOlena,l.tseRoman],0],
      [l.khtoTse,[l.tseMarta,l.tseRoman],1],
      [l.khtoTse,[l.tseKit,l.tseTato],0],
      [l.khtoTse,[l.tseMarta,l.tseOlena],0],
    ]} pictures={[<PortraitCard key="a" who="Olena" />,<PortraitCard key="b" who="Roman" />,<Animal key="c" />,<PortraitCard key="d" who="Marta" />]}
      model={<Conversation {...s.identify} />} />
    <h3>Your turn</h3>
    <div className="duo"><Mystery kind="photo" /><Mystery kind="door" /></div>
    <p>Ask a question aloud in each situation.</p>
    <div className="duo"><span>1. 📷</span><span>2. 🚪</span></div>
    <Attempt><Turn exchange={{speaker:you,line:l.youWho}} /><Turn exchange={{speaker:you,line:l.youKnock}} continuation /></Attempt>
    <p>Did you use {inline(w.tse)} for the photo and {inline(w.tam)} for the person behind the door?</p>
    <details className="practice"><summary lang="uk">✍️ Х х</summary>
      <Cue action="write" />
      <Writing upper="Х" pair="хт" words={['Хто']} />
      <Trace lines={['Хт','хт','то','Хто']} />
      <div className="duo read" lang="uk"><span>Хт → Хто</span><span>хт → хто</span><span>то → хто</span></div>
      <p>Copy the question and answer. Cover them and write them again.</p>
      <p className="read" lang="uk">Хто це? Це кіт.</p>
      <Attempt><Joined text="Хто це? Це кіт." /></Attempt>
      <p>Check the join between <b lang="uk">Х</b> and <b lang="uk">т</b>, the space before {inline(w.tse)} and the question mark.</p>
    </details>
  </section>;
}

function Locations() {
  const pictures = [<Distance key="a" near="Mom" />, <Distance key="b" far="Dad" />,
    <Distance key="c" near="Olena" />, <Distance key="d" far="Roman" />,
    <Distance key="e" near="cat" />, <Distance key="f" far="juice" />];
  return <div className="places-table">
    <Conversation {...s.places} />
    <div className="miniatures">{pictures}</div>
  </div>;
}

function Where() {
  return <section id="where">
    <h2>7. <span lang="uk">Д д</span> • {inline(l.deKit)}</h2>
    <div className="beside"><Search /><Conversation {...s.bench} show={[2]} /></div>
    <LetterCard upper="Д" />
    <p>Keep the first sound in {inline(w.de)} hard, just as you learned to do before <b lang="uk">е</b>.</p>
    <Repeat /><Reading clips={[w.de,l.deKit,l.deSik,l.deOlena]} pauses />
    <p>Put {inline(w.de)} before the person or thing you’re looking for.</p>
    <Locations />
    <h3>{inline(l.deVin)} {inline(l.deVona)}</h3>
    <div className="duo">
      <div><Distance near="Olena" far="Roman" point="far" /><Reading clips={[l.tseRoman,l.deVin,l.vinTam]} /></div>
      <div><Distance near="Olena" far="Roman" point="near" /><Reading clips={[l.tseOlena,l.deVona,l.vonaTut]} /></div>
    </div>
    <p>Once you know who you’re talking about, you don’t need to repeat the name.</p>
    <Cue action="read" />
    <p>Read across each row.</p>
    <div className="duo read" lang="uk">
      <span>Де та́то?</span><span>Де він?</span>
      <span>Де ма́ма?</span><span>Де вона́?</span>
      <span>Де Рома́н?</span><span>Де він?</span>
      <span>Де Ма́рта?</span><span>Де вона́?</span>
    </div>
    <Model clips={[l.dadHe,l.momShe,l.romanWhere,l.martaWhere]} />
    <p>Did you keep the same person in both questions?</p>
    <h3>{inline(l.deTy)}</h3>
    <div className="beside"><Crowd /><Conversation {...s.entrance} show={[0]} /></div>
    <Cue action="repeat" /><Reading clips={[l.deTy,l.hiWhere]} pauses />
    <h3>{inline(w.khto,'Хто?')} {inline(w.de,'Де?')}</h3>
    <p>Choose the question that goes with each answer.</p>
    <Choose rows={[
      [l.tseMarta,[l.khtoTse,l.deMarta],0],
      [l.vinTam,[l.khtoTse,s.places.lines[6].line],1],
      [l.tseKit,[l.deKit,l.khtoTse],1],
      [s.bench.lines[3].line,[l.deSik,l.khtoTse],0],
    ]} />
    <p>{inline(l.khtoTse)} asks for an identity. <b lang="uk">Де…?</b> asks for a place.</p>
    <p>Now ask the questions yourself. Speak before the answers play.</p>
    <ol><li>Ask where the woman is.</li><li>Ask who the person in the family photo is.</li></ol>
    <div className="duo">
      <Ask answer={s.ask.lines[1]}><PortraitCard who="Olena" />{inline(w.olena)} 📍?</Ask>
      <Ask answer={s.ask.lines[3]}><Mystery kind="photo" /></Ask>
    </div>
    <Attempt><Conversation {...s.ask} show={[0,1,2,3]} /></Attempt>
    <p>{inline(l.deVona)} also works in the first situation.</p>
    <h3>{inline(w.diakuiu)} — {inline(l.welcome)}</h3>
    <figure><Search guest="Marta" /></figure>
    <p>Listen to the exchange. The last two expressions are still for speaking, not independent reading.</p>
    <HiddenConversation scene={s.juice} />
    <p>Now take the second part. The juice is right beside you.</p>
    <div className="beside"><Search guest="You" /><PracticeTalk scene={s.thanks} /></div>
    <p>{inline(w.tut,'Тут.')} works too. Did you respond to the thanks with {inline(l.welcome)}?</p>
    <details className="practice"><summary lang="uk">✍️ Д д</summary>
      <Cue action="write" />
      <p>Handwritten <b lang="uk">Д</b> and <b lang="uk">д</b> look quite different from their printed forms.</p>
      <Writing upper="Д" pair="де" words={['Де','де']} />
      <Trace lines={['Де','де','ти','ві','во','на']} />
      <div className="duo read" lang="uk"><span>Де → Де</span><span>де → де</span><span>ти → ти</span><span>ві → він</span><span>во → вона́</span><span>на → вона́</span></div>
      <p>Write these three questions on paper.</p>
      <p lang="uk" className="read">Де ти?　Де він?　Де вона́?</p>
      <Attempt>{[l.deTy,l.deVin,l.deVona].map(clip => <Joined key={clip.id} text={clip.uk} />)}</Attempt>
      <p>Check the capital <b lang="uk">Д</b> and its join to <b lang="uk">е</b>. Read your three questions aloud.</p>
      <Reading clips={[l.deTy,l.deVin,l.deVona]} />
    </details>
    <p>You’ve now learned all six new letters. The next few activities put them to work.</p>
  </section>;
}

const digits = [w.odyn,w.dva,w.try];
function Numbers() {
  return <section id="numbers">
    <h2>8. 📷 {inline(l.count,'Оди́н, два, три')}</h2>
    <div className="camera"><Snapshot stage={1} />
      <Timed clip={l.count} parts={digits.map((clip,i) => ({ start: onsets[l.count.id]?.[i] ?? Infinity, content: <figure>
        <b>{i+1}</b><div>{'● '.repeat(i+1)}</div>{inline(clip)}
      </figure> }))} />
    </div>
    <Repeat /><Reading clips={[...digits,l.count]} pauses />
    <p>Listen for {inline(w.y)} in {inline(w.odyn)} and {inline(w.try)}. In {inline(w.odyn)}, it’s the stressed vowel.</p>
    <h3>🎧 1, 2, 3</h3>
    <p>Choose the number you hear.</p>
    <Listen clips={[w.dva,w.odyn,w.try,w.dva]} answers={[1,0,2,1]} options={['1','2','3']} />
    <h3>📷 {inline(l.countdown)}</h3>
    <div className="strip"><Snapshot stage={1} /><Snapshot stage={2} /><Snapshot stage={3} /></div>
    <Conversation {...s.photo} show={[1]} />
    <p>Which order gives the photographer a countdown? Put the words in both rows in the order shown, then tap the row you’d use for the photo.</p>
    <Countdown />
    <p>Now say the numbers yourself. The last row is your countdown.</p>
    <div className="strip read"><span>3 — 1 — 2</span><span>1 — 2 — 3</span><span>3 — 2 — 1</span></div>
    <Attempt>{[l.youNumbers,l.youCount,l.youCountdown].map((line,i) =>
      <Turn key={line.id} exchange={{speaker:you,line}} continuation={i > 0} />)}</Attempt>
    <p>Did you stress the second vowel of {inline(w.odyn)}?</p>
    <details className="practice"><summary lang="uk">✍️ Оди́н • два • три</summary>
      <Cue action="write" />
      <Trace lines={['од','ди','дв','три','один','два']} />
      <div className="duo read" lang="uk"><span>од → оди́н</span><span>ди → оди́н</span><span>дв → два</span><span>три → три</span></div>
      <p>Write the countdown in words.</p>
      <p className="read">3 — 2 — 1</p>
      <Attempt keyOnly><Joined text={l.countdown.uk} stress /></Attempt>
      <p>Check the lower loop of <b lang="uk">д</b> in both {inline(w.dva)} and {inline(w.odyn)}.</p>
    </details>
  </section>;
}

function Beats() {
  const stress = [w.vona,w.slovo,w.odyn,hi,w.olena,w.tato];
  return <section id="beats">
    <h2>9. 🎧 {inline(w.slovo,'Сло́во')} — a word</h2>
    <Reading clips={[w.slovo]} />
    <p>Remember the two beats in {inline(w.vona)}? Each beat is a <b>syllable</b>. Each syllable has one vowel sound.</p>
    <p>Tap once for each beat.</p>
    <Reading clips={[w.kit,w.mama,w.olena]} pauses />
    {[w.kit,w.mama,w.olena].map((clip,i) => <div key={clip.id} className="beats">
      {inline(clip)}
      <Timed clip={clip} parts={['●','●·','·●·'][i].split('').map((beat,j) => ({ start: onsets[clip.id][j], content: beat }))} />
      {inline(digits[i])}
    </div>)}
    <Reading clips={[l.catOne,l.momTwo,l.olenaThree]} />
    <p>Listen to the beats, then to the whole word.</p>
    <Reading clips={[l.beatsMama,l.beatsVona,l.beatsOdyn,l.beatsSlovo,l.beatsOlena]} pauses />
    <p>Two consonants at the beginning don’t make an extra beat.</p>
    <div className="strip">{[w.khto,w.dva,w.try].map((clip,i) =>
      <figure key={clip.id}>●<div><Line clip={clip} help="known" mark={'оаи'[i]} /></div></figure>)}</div>
    <Reading clips={[l.singleBeats]} />
    <h3>🎧 {inline(w.odyn,'Оди́н?')} {inline(w.dva,'Два?')} {inline(w.try,'Три?')}</h3>
    <p>How many syllables do you hear? Tap first, then choose the number.</p>
    <Listen clips={[w.vona,w.khto,w.olena,w.slovo,w.try,hi]} answers={[1,0,2,1,0,1]} options={digits.map(clip => clip.uk)}
      patterns={['во — на → вона́','хто','О — ле — на → Оле́на','сло — во → сло́во','три','при — віт → приві́т']} />
    <p>In 5, {inline(w.try)} means <i>three</i>, but it has only one syllable.</p>
    <h3>🎧 Which beat stands out?</h3>
    <Reading clips={[l.wordShe,l.momOne,l.dadHi]} />
    <div className="duo"><b>● ·</b><b>· ●</b>
      {[w.slovo,w.vona,w.mama,w.odyn,w.tato,hi].map(clip => <Line key={clip.id} clip={clip} help="known" />)}
    </div>
    <p>Listen and select the stressed vowel. The stress marks are hidden this time.</p>
    <SetWithKey count={6} model={<><Cue action="repeat" /><Reading clips={[l.sheOne,l.wordMom,l.olenaHi]} pauses /></>}>
      <Listen clips={stress} answers={[1,0,1,1,1,0]} prompts={stress.map(clip => clip.uk.replaceAll('\u0301',''))}
        options={[['о','а'],['first о','second о'],['о','и'],['и','і'],['О','е','а'],['а','о']]} />
    </SetWithKey>
    <h3>📖 Your turn</h3>
    <p>Read aloud. Tap the beats as you read.</p>
    <div className="read" lang="uk"><p>сло́во • вона́ • оди́н</p><p>три • Оле́на • приві́т</p></div>
    <Attempt>
      <Reading clips={[l.firstRow,l.secondRow]} />
      <div className="strip">{[w.slovo,w.vona,w.odyn,w.try,w.olena,hi].map((clip,i) =>
        <figure key={clip.id}>{inline(clip)}<div>{['● ·','· ●','· ●','●','· ● ·','· ●'][i]}</div></figure>)}</div>
    </Attempt>
    <p>Did you stress the first beat of {inline(w.slovo)} and the second beat of {inline(w.vona)} and {inline(w.odyn)}?</p>
  </section>;
}

function Explore() {
  const items = [
    ['water',w.voda],['coffee',w.kava],['cheese',w.syr],['soup',w.sup],
    ['theatre',w.teatr],['metro',w.metro],['restaurant',w.restoran],['park',w.park],
  ] as const;
  const names = [['Vira',w.vira],['Ivan',w.ivan],['Marta',w.marta],['Pavlo',w.pavlo],['Olena',w.olena],['Dmytro',w.dmytro]] as const;
  return <section id="explore">
    <h2>10. 📖 {inline(l.water)}</h2>
    <p>You can already read your way around part of a Ukrainian city. The pictures will help with the new words. You don’t need to memorise them.</p>
    <div className="items">{items.map(([name,clip]) =>
      <figure key={name}><Tile item={name} />{inline(clip)}</figure>)}</div>
    <Cue action="listen" />
    <Reading clips={[l.waterCoffee,l.cheeseSoup,l.theatreMetro,l.restaurantPark]} />
    <div className="duo"><TableScene /><TableScene square /></div>
    <Cue action="read" />
    <p>Read the lines aloud. Point to the right picture as you read.</p>
    <div className="read" lang="uk">{[l.water,l.cheese,...s.square.lines.map(t => t.line)].map((clip,i) =>
      <p key={clip.id}>{i > 1 && '— '}{clip.uk}</p>)}</div>
    <Attempt><Reading clips={[l.water,l.cheese]} /><Conversation {...s.square} /></Attempt>
    <p>Check the stress: {inline(w.voda)}, but {inline(w.kava)}; {inline(w.teatr)}, {inline(w.metro)}, {inline(w.restoran)}.</p>
    <h3>📖 {inline(w.vin,'Він?')} {inline(w.vona,'Вона́?')}</h3>
    <div className="duo name-grid">
      {inline(w.vona,'Вона́')}{inline(w.vin,'Він')}
      {names.map(([who,clip]) => <div key={who}><PortraitCard who={who} />{inline(clip)}{who !== 'Marta' && who !== 'Olena' && <small>{clip.en}</small>}</div>)}
    </div>
    <p>Notice the endings in these names. All three women’s names end in {inline(l.vowelA)}. The men’s names here end in a consonant or {inline(w.o)}.</p>
    <Reading clips={[l.names,l.viraHere,l.ivanThere,l.pavloDmytro]} />
    <p>Listen to <b lang="uk">в</b> in two different places. Before another consonant in {inline(w.pavlo)}, it sounds more like a brief glide than it does at the beginning of {inline(w.vin)}.</p>
    <Reading clips={[l.glide]} pauses />
    <details><summary lang="uk">✍️ ів • Ів → Іва́н</summary><Trace lines={['ів','Ів','Іван']} /></details>
    <h3 lang="uk">🎧 П • Р • И • В • Х • Д</h3>
    <p>Listen for all six new letters. Choose the missing letter in each word.</p>
    <Listen clips={[w.khto,w.voda,w.restoran,w.de,hi,w.try,w.vin,w.odyn]} answers={[0,1,0,1,2,0,1,0]}
      prompts={['_то','_ода́','_естора́н','_е','_риві́т','тр_','в_н','од_н']}
      options={['хдв','пвр','рпх','вдр','рдп','иі','иі','иі'].map(row => [...row])} />
    <h3>🎧 {inline(w.y,'И')} {inline(w.chy)} {inline(w.i,'І?')}</h3>
    <p><i><Line clip={w.chy} text="Чи" help="repeat" /></i> means <i>or</i> here.</p>
    <details className="practice"><summary>An optional sound check if you still find these vowels difficult.</summary>
      <SetWithKey count={6} model={<Reading clips={[l.lastVowels,l.lastLetters]} />}>
        <Listen clips={[w.vin,w.ty,w.kit,hi,w.syr,w.kyt]} answers={[1,0,1,0,0,0]} options={vowelOptions}
          prompts={['в_н','т_','к_т','пр_ві́т','с_р','к_т']} />
      </SetWithKey>
    </details>
  </section>;
}

function ReadAndWrite() {
  const scripts = [s.dad,s.parents,s.find];
  const pictures = [<div className="duo" key="dad"><PortraitCard who="Dad" /><PortraitCard who="Dad" distant /></div>,
    <Distance key="parents" near="Mom" far="Dad" />, <Distance key="cat" near="cat" far="juice" />];
  return <section id="read">
    <h2>11. 📖 {inline(l.khtoTse)} {inline(l.deVin)}</h2>
    <p>You now know eighteen letters.</p>
    <div className="read" lang="uk"><p>А а • М м • Т т • О о • У у • К к</p>
      <p>Н н • І і • Е е • С с • Ц ц • Л л</p><p>П п • Р р • И и • В в • Х х • Д д</p></div>
    <Cue action="read" />
    <p>Read both parts of each conversation aloud before listening.</p>
    {scripts.map((scene,i) => <div key={scene.take.id} className="beside">
      {pictures[i]}<div className="read"><h3>{i+1}</h3>
        {scene.lines.map(({line}) => <p lang="uk" key={line.id}>— {line.uk}</p>)}</div>
    </div>)}
    <Attempt>{scripts.map(scene => <Conversation key={scene.take.id} {...scene} show={[0,1,2,3]} />)}</Attempt>
    <p>Can you hear the difference between {inline(l.tseTato)} and {inline(s.dad.lines[2].line)}</p>
    <details className="practice"><summary>Match the questions and answers</summary>
      <figure><Distance family near="Mom" far="Dad" point="near" /><figcaption className="row">{inline(w.mama)} {inline(w.tato)}</figcaption></figure>
      <p>Tap a question and its answer. Use each answer once.</p>
      <Match />
      <p>{inline(s.match.lines[6].line)} checks a guess. In this picture the answer begins with {inline(w.ni)}. {inline(l.deSik)} asks for a place.</p>
    </details>
    <details className="practice"><summary>✍️ Read a handwritten note</summary>
      <Note />
    </details>
    <details className="practice"><summary lang="uk">✍️ Ка́ва? Вода́?</summary>
      <div className="row">💧 {inline(w.voda)}　☕ {inline(w.kava)}</div>
      <DrinkNote />
    </details>
    <details className="practice"><summary>✍️ Write what you hear</summary>
      <div className="row"><Cue action="listen" /><Cue action="write" /></div>
      <p>Write each line on paper in joined handwriting. Replay the recording if you need to.</p>
      <Dictation />
      <p>Check all six new letters in your writing: <b lang="uk">П, р, и, в, Х, Д</b>.</p>
    </details>
  </section>;
}

function Call() {
  return <section id="call">
    <h2>12. {inline(l.hiWhere)}</h2>
    <p>Time to use the questions without a script.</p>
    <h3>A meeting in town</h3>
    <div className="row"><Badge person={friend} /><Badge person={you} /></div>
    <figure><Town /><figcaption className="row">{inline(w.metro)} {inline(w.restoran)}</figcaption></figure>
    <p>Call your friend. You’ll speak first.</p>
    <ol><li>Say hello and ask where your friend is.</li><li>Your friend shows a photo. Ask who’s in it.</li>
      <li>Ask where she is.</li><li>Ask where the restaurant is.</li></ol>
    <div className="duo town">
      <Ask answer={s.town.lines[1]} reveal={<Town view="friend" />}><PortraitCard who="Friend" call /></Ask>
      <Ask answer={s.town.lines[3]} reveal={<PortraitCard who="Olena" />}><PortraitCard who="Olena" distant /></Ask>
      <Ask answer={s.town.lines[5]} reveal={<Town view="olena" />}><PortraitCard who="Olena" />📍?</Ask>
      <Ask answer={s.town.lines[7]} reveal={<Town view="friend" />}><Tile item="restaurant" />{inline(w.restoran)}</Ask>
    </div>
    <Attempt><Conversation {...s.town} /></Attempt>
    <p>{inline(l.deOlena)} works too.</p>
    <p>Did you use {inline(w.ty)} when speaking to your friend, {inline(w.khto)} to ask about the person and {inline(w.de)} to ask about a place?</p>
    <details className="practice"><summary>Now you answer</summary>
      <figure><Town view="group" /><figcaption className="row">{inline(w.roman)} {inline(w.olena)} {inline(w.metro)}</figcaption></figure>
      <p>Your friend is looking for the others and needs to find the metro. Answer during the pauses.</p>
      <PracticeTalk scene={s.metro} />
      <p>{inline(l.romanHere)} {inline(l.olenaThereOnly)} work too. Did your answers match what you could see?</p>
    </details>
    <h3>One more conversation</h3>
    <details className="practice"><summary>Optional speaking practice with the familiar park picture.</summary>
      <figure><Distance family near="Mom" far="Dad" /><figcaption className="row">
        {inline(w.mama)} {inline(w.sik)} {inline(w.tato)} {inline(w.kit)}
      </figcaption></figure>
      <p>Greet your friend and answer the questions.</p>
      <PracticeTalk scene={s.call} />
      <p>{inline(l.mamaTut)} and {inline(l.tatoTam)} work too.</p>
    </details>
    <details className="practice"><summary>Now you ask</summary>
      <p>Ask a question before each answer plays.</p>
      <ol><li>Find out who the woman is.</li><li>Ask where she is.</li><li>Ask where the cat is.</li></ol>
      <div className="strip">
        <Ask answer={s.questions.lines[1]}><PortraitCard who="Olena" distant /></Ask>
        <Ask answer={s.questions.lines[3]}><Distance far="Olena" /></Ask>
        <Ask answer={s.questions.lines[5]} reveal={<Distance near="Friend" />}><Mystery kind="where" /></Ask>
      </div>
      <Attempt><Conversation {...s.questions} show={[0,1,2,3,4,5]} /></Attempt>
      <p>For the second question, {inline(l.deOlena)} works just as well.</p>
    </details>
    <h3>One last look</h3>
    <p>Return to the first picture. This time, read the questions yourself.</p>
    <figure><Photo /></figure>
    <p className="read" lang="uk">Хто це?　Де він?　Де кіт?</p>
    <p>Say your answers, then write one question and its answer from memory.</p>
    <Attempt>
      <Conversation {...s.return} show={[0,1,2,3,4,5]} />
      <div className="duo">{s.return.lines.map(({line}) => <Joined key={line.id} text={line.uk} />)}</div>
    </Attempt>
    <p>Check your handwriting against the pair you chose.</p>
    <p>At the beginning, you listened to {inline(l.khtoTse)} and {inline(l.deKit)} Now you can ask both questions, answer them, read them and write them.</p>
  </section>;
}

// Link the exact original for each Commons clip in the offline copy too.
function Originals({ clips }: { clips: Clip[] }) {
  return clips.map((clip,i) => {
    const name = clip.uk.replaceAll('\u0301','');
    const file = clip === w.vira ? `LL-Q8798_(ukr)-Tohaomg-${name}.wav` : `Uk-${name}.ogg`;
    return <Fragment key={clip.id}>{i > 0 && ', '}
      <a href={'https://commons.wikimedia.org/wiki/File:' + file}>{clip.en === 'vowel' ? name : clip.en}</a>
    </Fragment>;
  });
}

const parts = {
  photo: 'The park photo', near: 'Here or there?', park: 'At the park', vowels: 'Cat or whale?',
  pronouns: 'He, she, you', names: 'What’s your name?', who: 'Who’s this?', where: 'Where’s the cat?',
  numbers: 'One, two, three', beats: 'Syllables', explore: 'In town', read: 'Read and write', call: 'One last call',
};

export default function Trial({ files, sources }: { files: AudioFiles; sources?: AudioFiles }) {
  const [night, setNight] = useState(false);
  return <div data-trail-post="" data-theme={night ? 'dark' : 'light'} className="learning park">
    <Speech files={files} sources={sources} words={vocabulary}>
      <main data-a1-lesson="3">
        <Progress lesson={3} parts={parts} night={night} toggle={() => setNight(!night)} />
        <article>
          <ParkPhoto /><ParkLetters /><Vowels /><Pronouns /><Names /><Who /><Where />
          <Numbers /><Beats /><Explore /><ReadAndWrite /><Call />
          <footer>
            <a href="#photo">↑ Back to the start</a>
            <details>
              <summary>Recordings and videos</summary>
              <p>Letter videos and recordings by <a href="https://www.ukrainianlessons.com/">Anna Ohoiko</a>.</p>
              <p>Recordings from the Shtooka Project on Wikimedia Commons, converted to MP3 for the course. Nicolas Vion recorded Halia Raptova (<Originals clips={[l.vowelA,w.i,w.teatr,w.slovo]} />)
                and Zhenia Muzyka (<Originals clips={[w.dmytro,w.ivan,w.olena,w.pavlo]} />).
                {' '}<a href="https://creativecommons.org/licenses/by/3.0/us/">CC BY 3.0 US</a>.</p>
              <p>Tohaomg recorded <Originals clips={[w.vira]} /> for Lingua Libre. Converted to MP3 from Wikimedia Commons.
                {' '}<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</p>
              <p>The computer-made voices Leda, Achernar, Puck, Autonoe and Achird are from
                {' '}<a href="https://ai.google.dev/gemini-api/docs/speech-generation">Google Gemini</a>.</p>
            </details>
          </footer>
        </article>
      </main>
    </Speech>
  </div>;
}
