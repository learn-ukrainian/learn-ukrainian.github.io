import { Fragment, useState } from 'react';
import { WordList } from './WordList';
import { LessonEnd, Opening, Part, Progress, Subheading } from '../../../../trail-post/lesson/Progress';
import { Badge, Conversation, directions, Line, Speech, Timed, Turn, type AudioFiles, type Clip } from '../../../../trail-post/lesson/Speech';
import { BuildWord, CoverWords, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { Card, Joined, Trace, WriteHere, Writing } from '../../../../trail-post/lesson/LetterPractice';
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
  const pictures = { Р: <PortraitCard who="Roman" />, П: <Tile item="park" />, И: <Meeting direct="here" />, В: <PortraitCard who="Roman" />,
    Х: <Mystery kind="who" />, Д: <Mystery kind="where" /> };
  return <div className="cards letter-cards">
    <Card letter={{ upper, lower, video, word: examples[upper], today: true, sound: upper === 'И' ? w.y : undefined }} />
    <figure>{pictures[upper]}</figure>
  </div>;
}

function ParkPhoto() {
  const [point, setPoint] = useState(true);
  const lines = [l.tseOlena,l.olenaTut,l.juiceHere,l.aKit,l.kitTam];
  return <>
    <Opening id="photo" title={<>{inline(l.khtoTse)} {inline(l.deKit)}</>} picture={<Photo point={point} />}>
      <Turn exchange={read(l.khtoTse)} onPress={() => setPoint(true)} />
      <Turn exchange={read(l.deKit)} onPress={() => setPoint(false)} continuation />
      <p>{inline(w.khto,'Хто')} means <i>who</i>. The arrow points to Roman, the man in blue.</p>
      <p>{inline(w.de,'Де')} means <i>where</i>. Can you spot the cat?</p>
    </Opening>
    <Part id="near" title={<>{inline(l.tutQ)} {inline(l.tamQ)}</>}>
      <div className="beside">
        <figure className="locations"><Distance near="Olena" far="cat" juice /><figcaption className="row">{inline(w.tut)} {inline(w.tam)}</figcaption></figure>
        <div>
          <p>📷 marks the camera’s position.</p>
          <Cue action="read" />
          <div className="read" lang="uk">{lines.map(line => <p key={line.id}>{line.uk}</p>)}</div>
          <p>Read aloud. Make the question sound different from the statements.</p>
          <Model clips={lines} />
        </div>
      </div>
      <p>Did your voice rise when you asked {inline(l.aKit)}</p>
      <Subheading>{inline(l.tutQ)} {inline(l.tamQ)}</Subheading>
      <div className="reference">
      <figure><Distance near="Olena" far="cat" juice /></figure>
      <p>Choose the answers that fit the picture.</p>
      <Choose rows={[
        [l.olenaQ, [l.yesOlena,l.noOlena], 0],
        [l.juiceQ, [l.yesJuice,l.noJuice], 1],
        [s.match.lines[6].line, [l.yesCat,s.match.lines[7].line], 1],
        ['Сік тут, а кіт …', [{ ...w.tut, uk: 'тут.' },{ ...w.tam, uk: 'там.' }], 1, l.juiceCat],
      ]} />
      </div>
      <p>Olena and the juice are {inline(w.tut)} (<i>here</i>), close to the camera. The cat is {inline(w.tam)} (<i>there</i>), by the tree.</p>
    </Part>
  </>;
}

function ParkLetters() {
  return <Part id="park" title={<span lang="uk">Р р • П п</span>}>
    <Subheading><span lang="uk">Р р</span></Subheading>
    <LetterCard upper="Р" />
    <p>Ukrainian <b lang="uk">Р</b> looks like an English P. Listen for a quick tap or roll at the beginning of <span className="keep">{inline(w.roman)}.</span> Can you find the same letter in {inline(w.marta)}?</p>
    <div className="duo portraits">
      <figure><PortraitCard who="Roman" />{inline(w.roman)}</figure>
      <figure><PortraitCard who="Marta" />{inline(w.marta)}</figure>
    </div>
    <Cue action="read" />
    <div lang="uk" className="read"><p>Рома́н • Ма́рта</p><p>Це Рома́н. А це Ма́рта.</p></div>
    <p>Read both names and the two sentences aloud.</p>
    <Attempt><Repeat /><Reading clips={[{...w.roman,uk:w.roman.uk+'.'},{...w.marta,uk:w.marta.uk+'.'},l.tseRoman,l.aTseMarta]} pauses /></Attempt>
    <p>Can you hear <b lang="uk">р</b> at the beginning of {inline(w.roman)} and inside {inline(w.marta)}?</p>
    <Subheading><span lang="uk">П п</span></Subheading>
    <LetterCard upper="П" />
    <p>Compare {inline(w.park)} with English <i>park</i>. The Ukrainian <b lang="uk">п</b> has less of a puff of air. Listen for the tap or roll of <b lang="uk">р</b> just after {inline(l.vowelA)}.</p>
    <div className="beside">
      <figure className="locations"><Distance near="Roman" far="Marta" gate /><figcaption className="row">{inline(w.tut)} {inline(w.tam)}</figcaption></figure>
      <div><Repeat /><Reading clips={[w.park,l.tsePark,l.romanMarta]} pauses /></div>
    </div>
    <details className="practice"><summary lang="uk">✍️ Р р • П п</summary>
      <Cue action="write" />
      <p>Watch each letter take shape. Trace it, then write it twice on paper without tracing.</p>
      <div><Writing upper="Р" pair="ар" words={['Роман','Марта']} /><Writing upper="П" pair="па" words={['парк']} /></div>
      <div className="row compare"><Joined text="п" /> • <Joined text="р" highlight="р" /></div>
      <p>Handwritten <b lang="uk">п</b> looks like a handwritten English <i>n</i>. Both strokes sit on the line. The long stroke of <b lang="uk">р</b> goes below it.</p>
      <Trace lines={['Ро','ар','па','рк','Роман','Марта','парк']} />
      <div className="duo read" lang="uk"><span>Ро → Рома́н</span><span>ар → Ма́рта</span><span>па → парк</span><span>рк → парк</span></div>
      <p>Copy the three words in joined handwriting.</p>
      <p className="read" lang="uk">Рома́н • Ма́рта • парк</p>
      <WriteHere><Attempt><div className="row"><Joined text={w.roman.uk} /> • <Joined text={w.marta.uk} /> • <Joined text={w.park.uk} /></div></Attempt></WriteHere>
      <p>Can you tell <b lang="uk">п</b> and <b lang="uk">р</b> apart in your own writing?</p>
    </details>
  </Part>;
}

function Vowels() {
  return <Part id="vowels" title={<>{inline(w.y,'И')} {inline(w.y)} • {inline(w.i,'І')} {inline(w.i)}</>}>
    <div className="beside phone-call"><Meeting phone /><Conversation {...s.arrival} show={[0,1]} /></div>
    <p>Marta and Roman are friends. Marta uses {inline(w.ty)} (<i>you</i>) to speak to Roman. Use {inline(w.ty)} when speaking informally to one person, such as a friend or a family member.</p>
    <LetterCard upper="И" />
    <p>{inline(w.y,'И')} and {inline(w.i,'І')} are different vowels. {inline(w.y,'И')} sounds a little lower and less bright than {inline(w.i,'І')}. Listen to the two sounds in both orders and repeat them in the pauses.</p>
    <Repeat />
    <Reading clips={[w.i,w.y,l.iY,l.yI]} pauses />
    <div className="duo animals">
      <figure><Animal /><Line clip={w.kit} mark="і" help="repeat" /></figure>
      <figure><Animal whale /><Line clip={w.kyt} mark="и" help="repeat" /></figure>
    </div>
    <Reading clips={[l.kitKyt,l.kytKit,w.ty,l.tyTut,l.tyTam]} pauses />
    <p>One letter makes the difference between a cat and a whale.</p>
    <Subheading>🎧 {inline(w.kit,'Кіт?')} {inline(w.kyt,'Кит?')}</Subheading>
    <p>Tap the animal you hear.</p>
    <div className="ear">{[w.kyt,w.kit,w.kit,w.kyt].map((clip,i) => <AnimalChoice key={i} clip={clip} number={i+1} />)}</div>
    <Subheading>🎧 {inline(w.y,'И?')} {inline(w.i,'І?')}</Subheading>
    <div className="duo sample"><figure><Tile item="cheese" />{inline(w.syr)}</figure>
      <Reading clips={[w.syr,l.thisCheese]} /></div>
    <p>Which vowel do you hear in each word?</p>
    <SetWithKey count={6} model={<Reading clips={[l.yWords,l.iWords]} pauses />}>
      <Listen clips={[w.ty,w.sik,w.kit,w.kyt,w.ni,{ ...w.syr, en: 'cheese 🧀' }]} options={vowelOptions} answers={[0,1,1,0,1,0]} />
    </SetWithKey>
    <p>Compare the two vowels on their own. Listen for the change from {inline(w.y)} to {inline(w.i)} and back again.</p>
    <Reading clips={[l.vowelCheck]} />
    <details className="practice"><summary lang="uk">✍️ И и</summary>
      <Cue action="write" />
      <div className="row compare"><b lang="uk">и</b> • <Joined text="и" /> • <Joined text="і" /></div>
      <p>Handwritten {inline(w.y)} loses the straight diagonal you see in print. It resembles a handwritten Latin <i>u</i>. There’s no dot. Handwritten {inline(w.i)} has one downstroke and a dot.</p>
      <Writing upper="И" pair="ти" words={['ти','кит','сир']} />
      <Trace lines={['ти','Ти','ки','ир','кит','сир']} />
      <div className="duo read" lang="uk"><span>ти → ти</span><span>ки → кит 🐋</span><span>ир → сир 🧀</span><span>Ти → Ти тут?</span></div>
      <p>Write the question yourself.</p>
      <p className="read" lang="uk">Ти тут?</p>
      <WriteHere><Attempt><Joined text={l.tyTut.uk} /></Attempt></WriteHere>
      <p>Check the two downstrokes of {inline(w.y)} and the space between the words.</p>
    </details>
  </Part>;
}

function Pronouns() {
  const he = { ...w.vin, uk: 'Він' }, she = { ...w.vona, uk: 'Вона́' };
  return <Part id="pronouns" title={<><span lang="uk">В в</span> • {inline(w.pryvit)}</>}>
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
    <p>Listen to the two syllables in {inline(w.vona)}. The second syllable is stressed.</p>
    <Reading clips={[l.beatsVona]} pauses />
    <Subheading>📖 {inline(w.pryvit)}</Subheading>
    <p>The Ukrainian word for <i>hi</i> contains both {inline(w.y)} and {inline(w.i)}.</p>
    <p lang="uk" className="read">П р и в і т</p>
    <Cue action="read" />
    <p lang="uk" className="read">Приві́т!</p>
    <p>Read it aloud before listening.</p>
    <Attempt><Reading clips={[w.pryvit]} pauses /></Attempt>
    <p>The first vowel is {inline(w.y)}. The second is {inline(w.i)}, and it carries the stress.</p>
    <div className="beside"><Meeting /><Conversation {...s.greet} /></div>
    <Subheading>{inline(he,'Він?')} {inline(she,'Вона́?')} {inline(w.ty,'Ти?')}</Subheading>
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
    <p>The narrator uses {inline(w.vin)} (<i>he</i>) and {inline(w.vona)} (<i>she</i>) to talk <i>about</i> people. Marta uses {inline(w.ty)} (<i>you</i>) because she’s speaking directly <i>to</i> Roman.</p>
    <p>You’re meeting a friend at the park. In each picture, say hi and ask whether your friend has reached the meeting point.</p>
    <div className="duo">{['1. 📍 Here?', '2. 📍 Over there?'].map((text,i) =>
      <div key={text}><div className="row"><Badge person={friend} /><Badge person={you} first={i === 0} /></div>{text}</div>)}</div>
    <Attempt><Turn exchange={{speaker:you,line:l.youHere}} /><Turn exchange={{speaker:you,line:l.youThere}} continuation /></Attempt>
    <p>Did you use {inline(w.ty)} to speak directly to your friend in both questions? Only the last word changes.</p>
    <Subheading><span lang="uk">👋 В • И • І • П • Р • Т</span></Subheading>
    <p>Build the greeting from the letters. Try without looking back.</p>
    <SetWithKey count={1} model={<p className="read" lang="uk">П → р → и → в → і → т</p>}>
      <BuildWord number={1} prompt={null} tiles="іПтрви" answer={w.pryvit} />
    </SetWithKey>
    <details className="practice"><summary lang="uk">✍️ В в</summary>
      <Cue action="write" />
      <Writing upper="В" pair="во" words={['Він','вона','він','привіт']} />
      <Trace lines={['Ві','во','ві','ив','Він','вона','він','привіт']} />
      <div className="duo read" lang="uk"><span>Ві → Він</span><span>во → вона́</span><span>ві → він</span><span>ив → приві́т</span></div>
      <p>Copy the two sentences.</p>
      <p className="read" lang="uk">{l.heShe.uk}</p>
      <WriteHere><Attempt><Joined text={l.heShe.uk} /></Attempt></WriteHere>
      <p>Check the capital <b lang="uk">В</b> at the start of both sentences.</p>
      <p>Watch how the letters join in {inline(w.pryvit)} Trace the greeting, then write it once from memory.</p>
      <CoverWords cover="Hide words" uncover="Show words">
        <Trace lines={['Пр','ри','ив','ві','іт','Привіт!']} />
      </CoverWords>
      <WriteHere><Attempt><Joined text={w.pryvit.uk} /></Attempt></WriteHere>
      <p>Did you put the dot over the right letter?</p>
    </details>
  </Part>;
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
  return <Part id="names" title={<>{inline(w.pryvit)} {inline(l.informal)}</>}>
    <figure><Meeting first /></figure>
    <p>Olena and Roman are meeting for the first time. Listen for the question Olena asks after they say hi.</p>
    <Conversation {...s.meet} introduce={[olena]} show={[2,4]} />
    <p>In {inline(l.informal)}, the word for <i>you</i> changes from {inline(w.ty)} to {inline(w.tebe)}. To answer, say {inline(l.myName)} followed by your name.</p>
    <Repeat /><Reading clips={[l.informal,l.meneRoman,l.informal,l.meneMarta]} pauses />
    <p>After giving his name, Roman asks {inline(l.andYou)} (<i>And you?</i>). Listen to the full question and the shorter version.</p>
    <div className="reader"><Turn exchange={read(l.askBack)} pause /><Turn exchange={read(l.andYou)} help="repeat" pause continuation /></div>
    <Subheading>🎧 {inline(l.polite)} {inline(l.informal)}</Subheading>
    <p>Listen for {inline(w.vas)} or {inline(w.tebe)} between {inline(w.yak,'Як')} and {inline(w.zvaty)}.</p>
    <Turn exchange={read(l.polite)} help="repeat" focus={w.vas.uk} />
    <Turn exchange={read(l.informal)} help="repeat" focus={w.tebe.uk} />
    <div className="reference">
    <div className="duo">
      <figure><Meeting formal />🤝 {inline(l.polite)}<figcaption>Polite</figcaption></figure>
      <figure><Meeting first />👋 {inline(l.informal)}<figcaption>Informal</figcaption></figure>
    </div>
    <p>Which question do you hear?</p>
    <Listen clips={[l.informal,l.polite,l.informal]} answers={[1,0,1]} options={['🤝','👋']}
      explanations={[`👋 ${l.informal.uk} — Informal.`, `🤝 ${l.polite.uk} — Polite.`, `👋 ${l.informal.uk} — Informal.`]} />
    </div>
    <Subheading>Your turn</Subheading>
    <div className="row"><Badge person={partner} first /><Badge person={you} /></div>
    <p>You’re meeting someone for the first time. In the first pause, say hi back. In the second, give your own name and ask for hers.</p>
    <PracticeTalk scene={s.name} hints={['👋','🎙️ …　→　👩 ?']}>
      <p>Here are two other ways to ask her name after giving yours.</p>
      <Turn exchange={{speaker:you,line:l.youLong}} /><Turn exchange={{speaker:you,line:l.youShort}} continuation />
    </PracticeTalk>
    <p>If you said {inline(l.andYou)}, try the full question {inline(l.askBack)} as well.</p>
  </Part>;
}

function Who() {
  return <Part id="who" title={<><span lang="uk">Х х</span> • {inline(l.khtoTse)}</>}>
    <Reveal kind="child" />
    <LetterCard upper="Х" />
    <p>Ukrainian <b lang="uk">Х</b> looks like an English X. It makes one rough, breathy sound at the back of the mouth.</p>
    <p>Listen to the start of {inline(w.khto)}. Go straight from <b lang="uk">х</b> to <b lang="uk">т</b> without adding a vowel.</p>
    <Repeat /><Reading clips={[w.khto,l.khtoTse]} pauses />
    <Subheading>{inline(s.guess.lines[0].line)} {inline(l.khtoTse)}</Subheading>
    <p>Compare these two ways to ask about the boy in the photo.</p>
    <Conversation {...s.guess} />
    <p>{inline(s.guess.lines[0].line)} checks a guess. {inline(l.khtoTse)} asks who the person is.</p>
    <p>You can also ask {inline(l.khtoTse)} about an animal.</p>
    <Reveal kind="cat" />
    <Subheading>{inline(l.khtoTam)}</Subheading>
    <Reveal kind="door" />
    <Cue action="repeat" /><Reading clips={[l.khtoTse,l.khtoTam]} pauses />
    <details className="practice"><summary>Which question fits?</summary>
      <Choose rows={[
        ['Check your guess about the woman.', [l.khtoTam,l.olenaQ,l.khtoTse], 1],
        ['Someone knocks.', [l.khtoTam,s.guess.lines[0].line,l.khtoTse], 0],
        ['Ask who’s in the old photo.', [l.martaQ,l.khtoTse,l.olenaQ], 1],
      ]} pictures={[<PortraitCard key="a" who="Olena" blurred />,<Mystery key="b" kind="door" />,<PortraitCard key="c" who="Marta" vintage />]}
        model={<Conversation {...s.fits} />} />
    </details>
    <Subheading>{inline(l.khtoTse)} — {inline(w.tse,'Це')} …</Subheading>
    <p>Ask who it is <b>before</b> the answers appear. Then choose the answer.</p>
    <Choose askFirst rows={[
      [l.khtoTse,[l.tseOlena,l.tseRoman],0],
      [l.khtoTse,[l.tseMarta,l.tseRoman],1],
      [l.khtoTse,[l.tseKit,l.tseTato],0],
      [l.khtoTse,[l.tseMarta,l.tseOlena],0],
    ]} pictures={[<PortraitCard key="a" who="Olena" />,<PortraitCard key="b" who="Roman" />,<Animal key="c" />,<PortraitCard key="d" who="Marta" />]}
      model={<Conversation {...s.identify} />} />
    <Subheading>Your turn</Subheading>
    <div className="duo"><Mystery kind="photo" /><Mystery kind="door" /></div>
    <p>Ask about the person in the photo, then about the person behind the door.</p>
    <div className="duo"><span>1. 📷</span><span>2. 🚪</span></div>
    <Attempt><Turn exchange={{speaker:you,line:l.youWho}} /><Turn exchange={{speaker:you,line:l.youKnock}} continuation /></Attempt>
    <p>Did you use {inline(w.tse)} for the photo and {inline(w.tam)} for the person behind the door?</p>
    <details className="practice"><summary lang="uk">✍️ Х х</summary>
      <Cue action="write" />
      <Writing upper="Х" pair="хт" words={['Хто']} />
      <Trace lines={['Хт','хт','то','Хто']} />
      <div className="duo read" lang="uk"><span>Хт → Хто</span><span>хт → хто</span><span>то → хто</span></div>
      <p>Copy the question and answer. Cover them and write them again.</p>
      <CoverWords cover="Hide words" uncover="Show words"><p className="read" lang="uk">Хто це? Це кіт.</p></CoverWords>
      <WriteHere><Attempt><Joined text="Хто це? Це кіт." /></Attempt></WriteHere>
      <p>Check the join between <b lang="uk">Х</b> and <b lang="uk">т</b>, the space before {inline(w.tse)} and the question mark.</p>
    </details>
  </Part>;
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
  return <Part id="where" title={<><span lang="uk">Д д</span> • {inline(l.deKit)}</>}>
    <div className="beside"><Search /><Conversation {...s.bench} show={[2]} /></div>
    <LetterCard upper="Д" />
    <p>In {inline(w.de)}, keep the <b lang="uk">д</b> hard before <b lang="uk">е</b>.</p>
    <Repeat /><Reading clips={[w.de,l.deKit,l.deSik,l.deOlena]} pauses />
    <p>To ask <i>where</i>, start with {inline(w.de)} and add the name of the person or thing.</p>
    <Locations />
    <Subheading>{inline(l.deVin)} {inline(l.deVona)}</Subheading>
    <div className="duo">
      <div><Distance near="Olena" far="Roman" point="far" /><Reading clips={[l.tseRoman,l.deVin,l.vinTam]} /></div>
      <div><Distance near="Olena" far="Roman" point="near" /><Reading clips={[l.tseOlena,l.deVona,l.vonaTut]} /></div>
    </div>
    <p>Once it’s clear who you mean, you can replace the name with {inline(w.vin)} or {inline(w.vona)}.</p>
    <Cue action="read" />
    <p>Read both questions in each row aloud. The second asks about the same person as the first.</p>
    <div className="duo read" lang="uk">
      <span>Де та́то?</span><span>Де він?</span>
      <span>Де ма́ма?</span><span>Де вона́?</span>
      <span>Де Рома́н?</span><span>Де він?</span>
      <span>Де Ма́рта?</span><span>Де вона́?</span>
    </div>
    <Model clips={[l.dadHe,l.momShe,l.romanWhere,l.martaWhere]} />
    <p>Which two words does {inline(w.vin)} replace? Which two does {inline(w.vona)} replace?</p>
    <Subheading>{inline(l.deTy)}</Subheading>
    <div className="beside"><Crowd /><Conversation {...s.entrance} show={[0]} /></div>
    <Cue action="repeat" /><Reading clips={[l.deTy,l.hiWhere]} pauses />
    <Subheading>{inline(w.khto,'Хто?')} {inline(w.de,'Де?')}</Subheading>
    <p>Choose the question that goes with each answer.</p>
    <Choose rows={[
      [l.tseMarta,[l.khtoTse,l.deMarta],0],
      [l.vinTam,[l.khtoTse,s.places.lines[6].line],1],
      [l.tseKit,[l.deKit,l.khtoTse],1],
      [s.bench.lines[3].line,[l.deSik,l.khtoTse],0],
    ]} reverse />
    <p>A reply to {inline(l.khtoTse)} tells you who it is. A reply to {inline(w.de,'Де…?')} tells you where.</p>
    <p>For each picture, ask the question aloud before the answer plays.</p>
    <ol><li>Ask where the woman is.</li><li>Ask who the person in the family photo is.</li></ol>
    <div className="duo">
      <Ask answer={s.ask.lines[1]}><PortraitCard who="Olena" />{inline(w.olena)} 📍?</Ask>
      <Ask answer={s.ask.lines[3]}><Mystery kind="photo" /></Ask>
    </div>
    <Attempt><Conversation {...s.ask} show={[0,1,2,3]} /></Attempt>
    <p>{inline(l.deVona)} also works in the first situation.</p>
    <Subheading>{inline(w.diakuiu)} — {inline(l.welcome)}</Subheading>
    <figure><Search guest="Marta" /></figure>
    <p>Olena asks where the juice is. Listen to how she thanks Marta and how Marta replies.</p>
    <HiddenConversation scene={s.juice} />
    <p>Take Marta’s place beside the glass of juice. Answer Olena’s question in the first pause and respond to her thanks in the second.</p>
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
      <WriteHere><Attempt>{[l.deTy,l.deVin,l.deVona].map(clip => <Joined key={clip.id} text={clip.uk} />)}</Attempt></WriteHere>
      <p>Check the capital <b lang="uk">Д</b> and its join to <b lang="uk">е</b>. Read your three questions aloud.</p>
      <Reading clips={[l.deTy,l.deVin,l.deVona]} />
    </details>
    <p>The <b lang="uk">д</b> in {inline(w.de)} also appears in {inline(w.odyn)} (<i>one</i>) and {inline(w.dva)} (<i>two</i>).</p>
  </Part>;
}

const digits = [w.odyn,w.dva,w.try];
function Numbers() {
  return <Part id="numbers" title={<>📷 {inline(l.count,'Оди́н, два, три')}</>}>
    <div className="camera"><Snapshot stage={0} />
      <Timed clip={l.count} parts={digits.map((clip,i) => ({ start: onsets[l.count.id]?.[i] ?? Infinity, content: <figure>
        <b>{i+1}</b><div>{'● '.repeat(i+1)}</div>{inline(clip)}
      </figure> }))} />
    </div>
    <Repeat /><Reading clips={[...digits,l.count]} pauses />
    <p>Listen for {inline(w.y)} in {inline(w.odyn)} and {inline(w.try)}. In {inline(w.odyn)}, it’s the stressed vowel.</p>
    <Subheading>🎧 1, 2, 3</Subheading>
    <p>Choose the number you hear.</p>
    <Listen clips={[w.dva,w.odyn,w.try,w.dva]} answers={[1,0,2,1]} options={['1','2','3']} />
    <Subheading>📷 {inline(l.countdown)}</Subheading>
    <div className="reference">
    <div className="strip"><Snapshot stage={1} /><Snapshot stage={2} /><Snapshot stage={3} /></div>
    <Conversation {...s.photo} show={[1]} />
    <p>Put the words in each row in the order shown by the numbers. Then tap the row that matches Roman’s countdown.</p>
    <Countdown />
    </div>
    <p>Read each row aloud. Say the last row as a countdown.</p>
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
      <WriteHere><Attempt keyOnly><Joined text={l.countdown.uk} /></Attempt></WriteHere>
      <p>Check the lower loop of <b lang="uk">д</b> in both {inline(w.dva)} and {inline(w.odyn)}.</p>
    </details>
  </Part>;
}

function Syllables() {
  const stress = [w.vona,w.slovo,w.odyn,hi,w.olena,w.tato];
  return <Part id="beats" title={<>🎧 {inline(w.slovo,'Сло́во')} — a word</>}>
    <Reading clips={[w.slovo]} />
    <p>In {inline(w.vona)}, you hear {inline(w.o)} in the first syllable and {inline(l.vowelA)} in the second. Each syllable has one vowel sound.</p>
    <p>Tap once for each syllable.</p>
    <Reading clips={[w.kit,w.mama,w.olena]} pauses />
    <b>{inline(w.slovo,'Сло́во')}</b>
    {[w.kit,w.mama,w.olena].map((clip,i) => <div key={clip.id} className="beats">
      {inline(clip)}
      <Timed clip={clip} parts={['●','●·','·●·'][i].split('').map((beat,j) => ({ start: onsets[clip.id][j], content: beat }))} />
      {inline(digits[i])}
    </div>)}
    <Reading clips={[l.catOne,l.momTwo,l.olenaThree]} />
    <p>Listen to the syllables separately, then to the whole word.</p>
    <Reading clips={[l.beatsMama,l.beatsVona,l.beatsOdyn,l.beatsSlovo,l.beatsOlena]} pauses />
    <p>Two consonants at the start of a word don’t add an extra syllable.</p>
    <div className="strip">{[w.khto,w.dva,w.try].map((clip,i) =>
      <figure key={clip.id}>●<div><Line clip={clip} help="known" mark={'оаи'[i]} /></div></figure>)}</div>
    <Reading clips={[l.singleBeats]} />
    <Subheading>🎧 {inline(w.odyn,'Оди́н?')} {inline(w.dva,'Два?')} {inline(w.try,'Три?')}</Subheading>
    <p>How many syllables do you hear? Tap first, then choose the number.</p>
    <Listen clips={[w.vona,w.khto,w.olena,w.slovo,w.try,hi]} answers={[1,0,2,1,0,1]} options={digits.map(clip => clip.uk)}
      patterns={['во — на → вона́','хто','О — ле — на → Оле́на','сло — во → сло́во','три','при — віт → приві́т']} />
    <p>In 5, {inline(w.try)} means <i>three</i>, but it has only one syllable.</p>
    <Subheading>🎧 Which syllable is stressed?</Subheading>
    <Reading clips={[l.wordShe,l.momOne,l.dadHi]} />
    <div className="duo"><b>● ·</b><b>· ●</b>
      {[w.slovo,w.vona,w.mama,w.odyn,w.tato,hi].map(clip => <Line key={clip.id} clip={clip} help="known" />)}
    </div>
    <p>Listen and select the stressed vowel. The stress marks are hidden this time.</p>
    <SetWithKey count={6} model={<><Cue action="repeat" /><Reading clips={[l.sheOne,l.wordMom,l.olenaHi]} pauses /></>}>
      <Listen clips={stress} answers={[1,0,1,1,1,0]} prompts={stress.map(clip => clip.uk.replaceAll('\u0301',''))}
        options={[['о','а'],['first о','second о'],['о','и'],['и','і'],['О','е','а'],['а','о']]} />
    </SetWithKey>
    <Subheading>📖 Your turn</Subheading>
    <p>Read aloud, tapping once for each syllable.</p>
    <div className="read" lang="uk"><p>сло́во • вона́ • оди́н</p><p>три • Оле́на • приві́т</p></div>
    <Attempt>
      <Reading clips={[l.firstRow,l.secondRow]} />
      <div className="strip">{[w.slovo,w.vona,w.odyn,w.try,w.olena,hi].map((clip,i) =>
        <figure key={clip.id}>{inline(clip)}<div>{['● ·','· ●','· ●','●','· ● ·','· ●'][i]}</div></figure>)}</div>
    </Attempt>
    <p>Did you stress the first syllable of {inline(w.slovo)} and the second syllable of {inline(w.vona)} and {inline(w.odyn)}?</p>
  </Part>;
}

function Explore() {
  const items = [
    ['water',w.voda],['coffee',w.kava],['cheese',w.syr],['soup',w.sup],
    ['theatre',w.teatr],['metro',w.metro],['restaurant',w.restoran],['park',w.park],
  ] as const;
  const names = [['Vira',w.vira],['Ivan',w.ivan],['Marta',w.marta],['Pavlo',w.pavlo],['Olena',w.olena],['Dmytro',w.dmytro]] as const;
  return <Part id="explore" title={<>📖 {inline(l.water)}</>}>
    <p>Follow each row from left to right as you listen. The pictures show what the words mean.</p>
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
    <p>In {inline(w.kava)}, the first vowel carries the stress. In {inline(w.voda)}, {inline(w.teatr)}, {inline(w.metro)} and {inline(w.restoran)}, it’s the last vowel.</p>
    <Subheading>📖 {inline(w.vin,'Він?')} {inline(w.vona,'Вона́?')}</Subheading>
    <div className="duo name-grid">
      {inline(w.vona,'Вона́')}{inline(w.vin,'Він')}
      {names.map(([who,clip]) => <div key={who}><PortraitCard who={who} />{inline(clip)}{who !== 'Marta' && who !== 'Olena' && <small>— {clip.en}</small>}</div>)}
    </div>
    <p>Notice the endings in these names. All three women’s names end in {inline(l.vowelA)}. The men’s names here end in a consonant or {inline(w.o)}.</p>
    <Reading clips={[l.names,l.viraHere,l.ivanThere,l.pavloDmytro]} />
    <p>Listen to <b lang="uk">в</b> in two different places. Before another consonant in {inline(w.pavlo)}, it sounds more like a brief glide than it does at the beginning of {inline(w.vin)}.</p>
    <Reading clips={[l.glide]} pauses />
    <details><summary lang="uk">✍️ ів • Ів → Іва́н</summary><Trace lines={['ів','Ів','Іван']} /></details>
    <Subheading><span lang="uk">🎧 П • Р • И • В • Х • Д</span></Subheading>
    <p>Listen to each word and choose the letter that fills the gap.</p>
    <Listen clips={[w.khto,w.voda,w.restoran,w.de,hi,w.try,w.vin,w.odyn]} answers={[0,1,0,1,2,0,1,0]}
      prompts={['_то','_ода́','_естора́н','_е','_риві́т','тр_','в_н','од_н']}
      options={['хдв','пвр','рпх','вдр','рдп','иі','иі','иі'].map(row => [...row])} />
    <Subheading>🎧 {inline(w.y,'И')} {inline(w.chy)} {inline(w.i,'І?')}</Subheading>
    <p><i><Line clip={w.chy} text="Чи" help="repeat" /></i> means <i>or</i> here.</p>
    <details className="practice"><summary>For extra practice, listen to each word and choose {inline(w.y)} or {inline(w.i)} for the gap.</summary>
      <SetWithKey count={6} model={<Reading clips={[l.lastVowels,l.lastLetters]} />}>
        <Listen clips={[w.vin,w.ty,w.kit,hi,w.syr,w.kyt]} answers={[1,0,1,0,0,0]} options={vowelOptions}
          prompts={['в_н','т_','к_т','пр_ві́т','с_р','к_т']} />
      </SetWithKey>
    </details>
  </Part>;
}

function ReadAndWrite() {
  const scripts = [s.dad,s.parents,s.find];
  const pictures = [<div className="duo" key="dad"><PortraitCard who="Dad" /><PortraitCard who="Dad" distant /></div>,
    <Distance key="parents" near="Mom" far="Dad" />, <Distance key="cat" near="cat" far="juice" />];
  return <Part id="read" title={<>📖 {inline(l.khtoTse)} {inline(l.deVin)}</>}>
    <p>These eighteen letters are enough to read all three conversations below.</p>
    <div className="read" lang="uk"><p>А а • М м • Т т • О о • У у • К к</p>
      <p>Н н • І і • Е е • С с • Ц ц • Л л</p><p>П п • Р р • И и • В в • Х х • Д д</p></div>
    <Cue action="read" />
    <p>Read both parts of each conversation aloud before listening.</p>
    {scripts.map((scene,i) => <div key={scene.take.id} className="beside">
      {pictures[i]}<div className="read"><Subheading>{i+1}</Subheading>
        {scene.lines.map(({line}) => <p lang="uk" key={line.id}>— {line.uk}</p>)}</div>
    </div>)}
    <Attempt>{scripts.map(scene => <Conversation key={scene.take.id} {...scene} show={[0,1,2,3]} />)}</Attempt>
    <p>Can you hear the difference between {inline(l.tseTato)} and {inline(s.dad.lines[2].line)}</p>
    <details className="practice"><summary>Match the questions and answers</summary>
      <div className="reference">
      <figure className="locations"><Distance family near="Mom" far="Dad" point="near" /><figcaption className="row">{inline(w.mama)} {inline(w.tato)}</figcaption></figure>
      <p>Tap a question and its answer. Use each answer once.</p>
      <Match />
      </div>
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
      <WriteHere><Dictation /></WriteHere>
      <p>Check all six new letters in your writing: <b lang="uk">П, р, и, в, Х, Д</b>.</p>
    </details>
  </Part>;
}

function Call() {
  return <Part id="call" title={<>{inline(l.hiWhere)}</>}>
    <p>Use the pictures to ask questions and give answers during the pauses.</p>
    <Subheading>A meeting in town</Subheading>
    <div className="row phone"><PortraitCard who="Friend" call />{inline(friend.label)}</div>
    <figure><Town /></figure>
    <div className="items">
      <figure><Tile item="restaurant" />{inline(w.restoran)}</figure>
      <figure><Tile item="metro" />{inline(w.metro)}</figure>
    </div>
    <p>Call your friend. You’ll speak first.</p>
    <ol><li>Say hello and ask where your friend is.</li><li>Your friend shows a photo. Ask who’s in it.</li>
      <li>Ask where she is.</li><li>Ask where the restaurant is.</li></ol>
    <div className="duo town">
      <Ask answer={s.town.lines[1]} reveal={<Town view="friend" />}><PortraitCard who="Friend" call /></Ask>
      <Ask answer={s.town.lines[3]} reveal={<PortraitCard who="Olena" />}><PortraitCard who="Olena" blurred /></Ask>
      <Ask answer={s.town.lines[5]} reveal={<Town view="olena" />}><PortraitCard who="Olena" />📍?</Ask>
      <Ask answer={s.town.lines[7]} reveal={<Town view="friend" />}><Tile item="restaurant" />{inline(w.restoran)}</Ask>
    </div>
    <details className="practice">
      <summary>Show a sample answer</summary>
      <div id="main-text"><Conversation {...s.town} /></div>
    </details>
    <p>{inline(l.deOlena)} works too.</p>
    <p>Did you use {inline(w.ty)} when speaking to your friend, {inline(w.khto)} to ask about the person and {inline(w.de)} to ask about a place?</p>
    <details className="practice"><summary>Now you answer</summary>
      <div className="reference">
      <figure><Town view="group" /><figcaption className="row">{inline(w.roman)} {inline(w.olena)} {inline(w.metro)}</figcaption></figure>
      <p>Your friend asks where Roman, Olena and the metro are. Use the picture to answer during the pauses.</p>
      <PracticeTalk scene={s.metro} />
      </div>
      <p>{inline(l.romanHere)} {inline(l.olenaThereOnly)} work too. Did your answers match what you could see?</p>
    </details>
    <Subheading>One more conversation</Subheading>
    <details className="practice"><summary>Optional speaking practice with the familiar park picture.</summary>
      <div className="reference">
      <figure><Distance family near="Mom" far="Dad" /><figcaption className="row">
        {inline(w.mama)} {inline(w.sik)} {inline(w.tato)} {inline(w.kit)}
      </figcaption></figure>
      <p>Greet your friend and answer the questions.</p>
      <PracticeTalk scene={s.call} />
      </div>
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
    <Subheading>One last look</Subheading>
    <p>Look at the first photo again. The arrow shows who the first question is about. Read all three questions aloud.</p>
    <figure><Photo /></figure>
    <p className="read" lang="uk">Хто це?<br />Де він?<br />Де кіт?</p>
    <p>Say your answers, then write one question and its answer from memory.</p>
    <WriteHere><Attempt>
      <Conversation {...s.return} show={[0,1,2,3,4,5]} />
      <div className="duo">{s.return.lines.map(({line}) => <Joined key={line.id} text={line.uk} />)}</div>
    </Attempt></WriteHere>
    <p>Compare your question and answer with the handwritten model. Check the capital letters, the joins and the question mark.</p>
  </Part>;
}

// Link the exact original for each Commons clip in the offline copy too.
function Originals({ clips }: { clips: Clip[] }) {
  return clips.map((clip,i) => {
    const name = clip.uk.replaceAll('\u0301','');
    const file = clip === w.vira || clip === w.marta ? `LL-Q8798_(ukr)-Tohaomg-${name}.wav` : `Uk-${name}.ogg`;
    return <Fragment key={clip.id}>{i > 0 && ', '}
      <a target="_blank" rel="noreferrer" href={'https://commons.wikimedia.org/wiki/File:' + file}>{clip.en === 'vowel' ? name : clip.en}</a>
    </Fragment>;
  });
}

const parts = {
  photo: 'The park photo', near: 'Here or there?', park: 'At the park', vowels: 'Cat or whale?',
  pronouns: 'He, she, you', names: 'What’s your name?', who: 'Who’s this?', where: 'Where’s the cat?',
  numbers: 'One, two, three', beats: 'Syllables', explore: 'In town', read: 'Read and write', call: 'One last call', words: 'My words',
};

export default function Trial({ files, sources }: { files: AudioFiles; sources?: AudioFiles }) {
  const [night, setNight] = useState(false);
  return <div data-trail-post="" data-theme={night ? 'dark' : 'light'} className="learning park">
    <Speech files={files} sources={sources} words={vocabulary}>
      <main data-a1-lesson="3">
        <Progress lesson={3} parts={parts} night={night} toggle={() => setNight(!night)}>
        <article>
          <ParkPhoto /><ParkLetters /><Vowels /><Pronouns /><Names /><Who /><Where />
          <Numbers /><Syllables /><Explore /><ReadAndWrite /><Call /><WordList />
          <footer>
            <a href="#photo">↑ Back to the start</a>
            <details>
              <summary>Credits · Recordings and videos</summary>
              <p>Letter videos and recordings by <a target="_blank" rel="noreferrer" href="https://www.ukrainianlessons.com/">Anna Ohoiko</a>.</p>
              <p>Isolated vowels by Anna Ohoiko, Ukrainian Lessons Podcast ·
                {' '}<a target="_blank" rel="noreferrer" href="https://www.ukrainianlessons.com/episode5/">Episode 5</a> (246.425–246.920 s) ·
                {' '}<a target="_blank" rel="noreferrer" href="https://www.ukrainianlessons.com/episode67/">Season 2, episode 67</a> (773.735–774.105 s)</p>
              <p>Recordings from the Shtooka Project on Wikimedia Commons, converted to MP3 for the course. Nicolas Vion recorded Halia Raptova (<Originals clips={[w.i,w.teatr,w.slovo]} />)
                and Zhenia Muzyka (<Originals clips={[w.dmytro,w.ivan,w.olena,w.pavlo]} />).
                {' '}<a target="_blank" rel="noreferrer" href="https://creativecommons.org/licenses/by/3.0/us/">CC BY 3.0 US</a>.</p>
              <p>Tohaomg recorded <Originals clips={[w.vira,w.marta]} /> for Lingua Libre. Converted to MP3 from Wikimedia Commons.
                {' '}<a target="_blank" rel="noreferrer" href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</p>
              <p>The computer-made voices Leda, Achernar, Puck, Autonoe and Achird are from
                {' '}<a target="_blank" rel="noreferrer" href="https://ai.google.dev/gemini-api/docs/speech-generation">Google Gemini</a>.</p>
            </details>
            <LessonEnd message="End of lesson 3." nextLesson={4} />
          </footer>
        </article>
        </Progress>
      </main>
    </Speech>
  </div>;
}
