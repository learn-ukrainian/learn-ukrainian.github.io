import { useState } from 'react';
import { Progress } from '../../../../trail-post/lesson/Progress';
import { Badge, Conversation, directions, Line, Play, Speaking, Speech, Turn, type AudioFiles, type Clip } from '../../../../trail-post/lesson/Speech';
import { Attempt, BuildWord, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { Card, Joined, Trace, Writing } from '../../../../trail-post/lesson/LetterPractice';
import { Album, Bench, Cafe, Chair, Meet, Photo, Surprise, Table, Yard } from './Illustrations';
import { commands, learner, letters, lines as l, reading, talks as t, vocabulary, words as w } from './sounds';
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
  return <div className={clips.every(clip => clip.uk.length < 10) ? "reader short" : "reader"}>{clips.map((line, i) =>
    <Turn key={line.id} exchange={reading(line)} help="repeat" continuation={i > 0} pause={pause} />)}</div>;
}

function LetterCard({ upper, picture }: { upper: string; picture?: Subject }) {
  return <div className="letter-cards">
    <Card letter={letters.find(letter => letter.upper === upper)!} />
    {picture && <Photo of={picture} />}
  </div>;
}

function ReadFirst({ talk, pause = false }: { talk: Talk; pause?: boolean }) {
  return <>
    <div className="read" lang="uk">{talk.lines.map(({ line }, i) =>
      <div key={line.id} className={i % 2 ? '' : 'new-pair'}>— {line.uk}</div>)}</div>
    <Attempt>{pause ?
      talk.lines.map(item => <Turn key={item.line.id} exchange={item} pause />) :
      <Conversation {...talk} show={talk.lines.map((_, i) => i)} />}
    </Attempt>
  </>;
}

function Start() {
  const { chair, gate } = t;
  return <>
    <header id="start">
      <div>
        <h1>2. {inline(chair.lines[0].line)} — Is that a cat?</h1>
        <p>Today you’ll learn six more letters, identify people and things, and put someone right when they guess wrong.</p>
      </div>
      <div className="cards places"><Chair /><Chair reveal /></div>
    </header>
    <p>Listen first. You’ll be able to read these lines yourself soon.</p>
    <div id="main-text"><Conversation {...chair} show={[0, 1]} introduce={chair.lines.map(item => item.speaker)} /></div>
    <p>Tap a portrait to hear the speaker’s role. When your own portrait lights up, it’s your turn.</p>
    <div className="row">{chair.lines.map(({ speaker }) => <Badge key={speaker.label.id} person={speaker} />)}<Badge person={learner} first /></div>
    <section id="places">
      <h2>{inline(l.mumHere)} {inline(l.dadThere)}</h2>
      <div className="beside">
        <figure><Yard near="Mom" far="Dad" arrows /></figure>
        <div>
          <Reader clips={[l.mumHere, l.dadThere]} />
          <p>{inline(w.here)} — here<br />{inline(w.there)} — over there</p>
        </div>
      </div>
      <Cue action="read" />
      <p>Read aloud. Make the question sound different from the answer.</p>
      <ReadFirst talk={gate} />
      <p>Compare the questions with your own.</p>
      <h3><Cue action="read" /></h3>
      <div className="beside">
        <figure><Yard near="Dad" far="Mom" /></figure>
        <div>
          <p>Choose the sentence that matches each person’s position.</p>
          <Question number={1} prompt="👩" options={[l.mumHere, l.mumThere]} answer={1} />
          <Question number={2} prompt="👨‍🦳" options={[l.dadHere, l.dadThere]} answer={0} />
        </div>
      </div>
      <p>The gate is {inline(w.there)}. The speakers’ position is {inline(w.here)}.</p>
    </section>
  </>;
}

function Cat() {
  const questions = [t.gate.lines[0].line, t.garden.lines[0].line, t.gate.lines[2].line, l.mumThereQ, t.window.lines[4].line];
  const answers = [l.yesMum, l.noCat, l.yesDad, l.noMum, l.yesCat];
  return <section id="cat">
    <h2><span lang="uk">І і · Н н</span> — {inline(w.cat)}, {inline(w.no)}</h2>
    <p>Each card shows print and handwriting. Play the recording and watch the short video.</p>
    <LetterCard upper="І" picture="Cat" />
    <p>Listen for the same clear vowel on its own and in the middle of the word.</p>
    <Reader clips={[w.i, w.cat]} pause />
    <LetterCard upper="Н" picture="No" />
    <p><b lang="uk">Н</b> looks like a Latin H, but listen for a nasal sound rather than a breath.</p>
    <Repeat />
    <Reader clips={[w.no, w.yes, l.yesNo]} pause />
    <p>{inline(w.yes)} — yes<br />{inline(w.no)} — no</p>
    <p>One-syllable words like {inline(w.cat)}, {inline(w.yes)} and {inline(w.no)} need no stress mark.</p>
    <div className="beside"><figure><Yard near="Cat" far="Dad" /></figure><Conversation {...t.garden} /></div>
    <h3>{inline(l.yesQ)} {inline(l.noQ)}</h3>
    <div className="beside">
      <figure><Yard near="Mom" far="Dad" cat /></figure>
      <div>
        <p>Answer aloud, then tap your answer.</p>
        {questions.map((question, i) => <Question key={question.id} number={i + 1} prompt={read(question)}
          options={['Так.', 'Ні.']} answer={i % 2} solution={answers[i]} />)}
      </div>
    </div>
    <h3><Cue action="write" /> <span lang="uk">І і · Н н</span></h3>
    <Turn exchange={reading(commands.write)} help="known" />
    <p>Watch the pen, trace each shape, then write it on paper.</p>
    <div className="cards">
      <Writing upper="І" pair="кі" words={['кіт']} />
      <Writing upper="Н" pair="ні" words={['ні']} />
    </div>
    <Trace lines={['ні', 'кі', 'іт']} />
    <Trace lines={['ні', 'кіт']} />
    <p><b>Watch out:</b> Dot the small <b lang="uk">і</b>, not the capital <b lang="uk">І</b>.</p>
    <p>Cover the words. Write <i>no</i> and <i>cat</i> from memory.</p>
    <Attempt><div className="row"><Joined text={w.no.uk} /><Joined text={w.cat.uk} /></div><Trace lines={['ні', 'кіт']} /></Attempt>
    <p>Check the dot and the joins on either side of <b lang="uk">і</b> in {inline(w.cat)}.</p>
  </section>;
}

export function Juice() {
  const pairs = [[w.not, w.no], [w.cat, w.juice], [w.no, w.not], [w.juice, w.cat], [w.not, w.no], [w.not, w.no]];
  const key = [1, 1, 1, 1, 0, 1];
  const window = t.window.lines.map(item => item.line);
  const replies = [[window[1], l.noJuiceThere], [t.garden.lines[1].line, window[3]], [l.noCatHere, window[5]], [window[7], l.yesJuiceThere]];
  return <section id="juice">
    <h2><span lang="uk">Е е · С с</span> — {inline(w.not)}, {inline(w.juice)}</h2>
    <LetterCard upper="Е" />
    <Reader clips={[w.e, w.not, w.no]} pause />
    <p>Listen to the beginning of each word.</p>
    <p>In {inline(w.not)}, the consonant is <b>hard</b>. In {inline(w.no)}, it’s <b>soft</b>. The softness belongs to the consonant itself. Don’t add another sound between <b lang="uk">н</b> and <b lang="uk">і</b>.</p>
    <p>{inline(w.not)} — not<br />{inline(w.no)} — no</p>
    <Cue action="repeat" />
    <Reader clips={[l.notNo, l.noNot, l.catHere, l.catNotHere]} pause />
    <p>{inline(l.catNotHere)} — The cat isn’t here.</p>
    <div className="beside"><figure><Yard far="Cat" /></figure><Conversation {...t.away} /></div>
    <p>{inline(w.no, 'Ні')} answers the question. {inline(w.not, 'Не')} goes before what you’re denying.</p>
    <LetterCard upper="С" picture="Juice" />
    <p><b lang="uk">С</b> looks like a Latin C. It has a hissing sound, never the sound of <b lang="uk">К</b>. In {inline(w.juice)}, it’s soft.</p>
    <Reader clips={[w.juice, w.cat, l.juiceHere, l.catThere]} pause />
    <h3><Cue action="listen" /></h3>
    <p>Which word do you hear?</p>
    <div className="cards quiz">{pairs.map((options, i) => <Question key={i} number={i + 1}
      heard={reading(options[key[i]])} options={options} answer={key[i]} />)}</div>
    <p>Compare {inline(l.notNo)} again. Can you hear the difference in both the consonant and the vowel?</p>
    <h3>{inline(l.notHere)}</h3>
    <div className="beside">
      <figure><Table window /></figure>
      <div>
        <p>Choose the complete reply. Then say it aloud.</p>
        <SetWithKey count={4} model={<Conversation {...t.window} show={[0, 1, 2, 3, 4, 5, 6, 7]} />}>
          {replies.map((options, i) => <Question key={i} number={i + 1} prompt={read(window[2 * i])}
            options={options} answer={[0, 1, 1, 0][i]} />)}
        </SetWithKey>
      </div>
    </div>
    <h3><Cue action="write" /> <span lang="uk">Е е · С с</span></h3>
    <div className="cards">
      <Writing upper="Е" pair="не" words={['не']} />
      <Writing upper="С" pair="сі" words={['сік']} />
    </div>
    <Trace lines={['не', 'сі', 'ік']} />
    <Trace lines={['не', 'ні', 'сік']} />
    <p><b>Watch out:</b> Keep <b lang="uk">с</b> open. Give <b lang="uk">е</b> a visible loop.</p>
    <p>Write the sentences in joined handwriting.</p>
    <p className="read">{read(l.juiceHere)}<br />{read(l.catNotHere)}</p>
    <Attempt><Joined text={l.juiceHere.uk} /><Joined text={l.catNotHere.uk} /><Trace lines={[l.juiceHere.uk, l.catNotHere.uk]} /></Attempt>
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

function Guess() {
  const [revealed, reveal] = useState(false);
  const [active, setActive] = useState(-1);
  return <>
    <div className="frames">
      <Photo of="Juice" /><Photo of="Cocoa" />
      <button type="button" aria-label="Look behind the glass" aria-pressed={revealed} onClick={() => reveal(!revealed)}>
        <Surprise reveal={revealed} />
      </button>
    </div>
    <p>Answer the question about each picture. Correct the last two guesses.</p>
    {t.guess.lines.map((item, i) => i % 2 ? null :
      <div key={item.line.id} className="speak-pause">
        {i / 2 + 1}. <Turn exchange={item} hidden onPress={() => setActive(-1)} onEnd={() => { setActive(i); if (i === 4) reveal(true); }} />
        <div className="pause" data-ready={active === i}><Badge person={learner} /> …</div>
      </div>)}
    <Attempt><Conversation {...t.guess} show={[0, 1, 2, 3, 4, 5]} /></Attempt>
    <p>Did you use {inline(w.no)} to answer and {inline(w.not)} to correct the guess?</p>
  </>;
}

function This() {
  const options = [[l.cat, l.notCat], [l.juice, l.notJuice], [l.notJuice, l.juice], [l.dad, l.notDad]];
  return <section id="this">
    <h2><span lang="uk">Ц ц</span> — {inline(l.cat)}</h2>
    <LetterCard upper="Ц" picture="This" />
    <p><b lang="uk">Ц</b> begins with a very brief stop that opens straight into a hiss. Listen for one consonant sound. Keep it hard before <b lang="uk">е</b>.</p>
    <Reader clips={[w.this, l.cat, l.juice]} pause />
    <p>{inline(l.cat)} — This is a cat.<br />{inline(l.juice)} — This is juice.</p>
    <p>Put {inline(w.this)} before a name or a thing. You don’t need a separate word for <i>is</i>.</p>
    <Photos />
    <h3><Cue action="read" /> {inline(t.chair.lines[0].line)}</h3>
    <p>Remember the ears behind the chair? Read the conversation from the beginning of the lesson yourself.</p>
    <div className="cards places"><Chair /><Chair reveal /></div>
    <ReadFirst talk={t.chair} />
    <p>Did your first line sound like a question?</p>
    <h3>{inline(t.cups.lines[0].line)}</h3>
    <div className="beside">
      <div className="cards places">
        <figure><Photo of="Juice" /><figcaption>🥤 {inline(w.juice)}</figcaption></figure>
        <figure><Photo of="Cocoa" /><figcaption>☕ {inline(w.cocoa)}</figcaption></figure>
      </div>
      <Reader clips={[l.juice, l.notJuice, l.cocoa]} />
    </div>
    <p>{inline(l.notJuice)} — This isn’t juice.</p>
    <div className="beside"><div className="cards places"><Table /><Table cocoa /></div><Conversation {...t.cups} /></div>
    <h3><Cue action="read" /> {inline(w.this, 'Це')} … / {inline(l.negative)}</h3>
    <ol className="gallery">{(['Cat', 'Cocoa', 'Juice', 'Dad'] as const).map(of => <li key={of}><Photo of={of} /></li>)}</ol>
    <p>Choose the sentence that matches each picture.</p>
    <div className="cards quiz">{options.map((pair, i) => <Question key={i} number={i + 1} options={pair} answer={[0, 1, 1, 0][i]} />)}</div>
    <h3><Cue action="listen" /> Your turn</h3>
    <Guess />
    <h3><Cue action="write" /> <span lang="uk">Ц ц</span></h3>
    <Writing upper="Ц" pair="це" words={['Це', 'це']} />
    <Trace lines={['Це', 'це']} />
    <Trace lines={[l.cat.uk]} />
    <p><b>Watch out:</b> The loop below <b lang="uk">ц</b> is much shorter than the one below <b lang="uk">у</b>.</p>
    <p>Trace the first sentence. Write the second on your own.</p>
    <p className="read">{read(l.cat)}<br />{read(l.notJuice)}</p>
    <Attempt><Joined text={l.cat.uk} highlight="Ц" /><Joined text={l.notJuice.uk} highlight="Ц" /></Attempt>
    <p>Check the little loop and the space after {inline(w.this, 'Це')}.</p>
  </section>;
}

function Olena() {
  const blends = [l.blendMum, l.blendDad, l.blendCinema, l.blendVillage];
  return <section id="olena">
    <h2><span lang="uk">Л л</span> — {inline(l.olena)}</h2>
    <p>You already know how to ask someone’s name. Listen and repeat the question. No need to read these lines yet.</p>
    <Reader clips={[l.name]} pause />
    <div className="beside">
      <figure><Meet /><figcaption><Badge person={t.name.lines[1].speaker} first /></figcaption></figure>
      <Conversation {...t.name} show={[1]} />
    </div>
    <LetterCard upper="Л" picture="Olena" />
    <p>Now you know every letter in her name.</p>
    <Reader clips={[w.olena, l.olena, l.olenaHere]} pause />
    <p>The <b lang="uk">л</b> in {inline(w.olena)} is hard. Listen for it just before <b lang="uk">е</b>.</p>
    <h3><Cue action="read" /></h3>
    <p>Read across each row. Then listen and compare.</p>
    <div className="beside">
      <table className="read" lang="uk"><tbody>{blends.map(line =>
        <tr key={line.id}>{line.uk.split(' — ').map((part, i) => <td key={i}>{part}</td>)}</tr>)}</tbody></table>
      <div className="cards places">
        <figure><Photo of="Village" /><figcaption>{inline(w.village)} — village</figcaption></figure>
        <figure><Photo of="Cinema" /><figcaption>{inline(w.cinema)} — cinema, film</figcaption></figure>
      </div>
    </div>
    <Attempt><Reader clips={blends} pause /></Attempt>
    <p>In {inline(w.mum)} and {inline(w.dad)}, the first syllable stands out. In {inline(w.cinema)} and {inline(w.village)}, it’s the last.</p>
    <Cue action="repeat" />
    <Reader clips={[l.mumDad, l.cinemaVillage, l.village, l.cinema]} pause />
    <h3><Cue action="write" /> <span lang="uk">Л л</span></h3>
    <Writing upper="Л" pair="ле" words={['Олена', 'село']} />
    <Trace lines={['ле', 'ел', 'ло']} />
    <Trace lines={['Ол', 'ле', 'на']} />
    <div className="row"><Joined text={w.olena.uk} quiz /><Joined text={w.village.uk} quiz /></div>
    <Trace lines={[plain(w.olena), plain(w.village)]} />
    <p><b>Watch out:</b> Keep the little starting hook of <b lang="uk">л</b>, even inside a word.</p>
    <p>Stress marks are reading aids. You normally leave them out when writing Ukrainian by hand.</p>
    <p>Copy the sentence once. Cover it and write it again.</p>
    <p className="read">{read(l.olena)}</p>
    <Attempt><Joined text={l.olena.uk} stress highlight="л" /><Trace lines={['Ол', 'ле', 'на', plain(l.olena)]} /></Attempt>
    <p>Check the capital <b lang="uk">О</b> and the joins in <b lang="uk">ле</b> and <b lang="uk">на</b>.</p>
  </section>;
}

function Sounds() {
  const rows: [string, Clip, Clip][] = [['Н', w.not, w.no], ['Ц', w.this, w.price], ['Л', w.village, w.summer], ['С', w.village, w.juice]];
  const soft: [string, Clip, number, Clip][] = [
    ['Н', l.notNo, 1, w.no], ['Л', l.summerVillage, 0, w.summer], ['Ц', l.thisPrice, 1, w.price], ['Н', l.noNot, 0, w.no],
    ['Ц', l.priceThis, 0, w.price], ['Л', l.olenaSummer, 1, w.summer], ['С', l.juiceVillage, 0, w.juice], ['С', l.villageJuice, 1, w.juice],
  ];
  const stress: [Clip, string[], number][] = [
    [w.summer, ['і', 'о'], 0], [w.village, ['е', 'о'], 1], [w.olena, ['О', 'е', 'а'], 1],
    [w.cinema, ['і', 'о'], 1], [w.price, ['і', 'а'], 1], [w.mum, ['① а', '② а'], 0],
  ];
  const pairs = [l.noNot, l.summerOlena, l.priceThis, l.juiceVillage, l.villageCinema];
  return <section id="sounds">
    <h2>{inline(l.notNo)} · {inline(l.thisPrice)} · {inline(l.villageSummer)}</h2>
    <p>Two more words will help you hear hard and soft consonants. You don’t need to memorise them.</p>
    <div className="beside">
      <div className="cards places">
        <figure><Photo of="Price" /><figcaption>{inline(w.price)} — price</figcaption></figure>
        <figure><Photo of="Summer" /><figcaption>{inline(w.summer)} — summer</figcaption></figure>
      </div>
      <Reader clips={[w.price, w.summer]} pause />
    </div>
    <h3><Cue action="listen" /> <Cue action="repeat" /></h3>
    <p>Listen for the highlighted consonant. Go from hard to soft.</p>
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
    <p>Before <b lang="uk">і</b>, the consonants in the right column are soft. The <b lang="uk">к</b> in {inline(w.cat)} and {inline(w.cinema)} changes only slightly.</p>
    <Reader clips={[l.hard, l.soft, l.catCinema]} pause />
    <h3><Cue action="listen" /></h3>
    <p>You’ll hear two words each time. Which one has the <b>soft</b> sound for the letter shown?</p>
    <div className="cards quiz">{soft.map(([letter, pair, answer, example], i) => <Question key={pair.id}
      number={i + 1} prompt={<span lang="uk">{letter}</span>} heard={reading(pair)} options={['①', '②']} answer={answer} example={example} />)}</div>
    <h3><Cue action="listen" /> Find the stress.</h3>
    <p>Select the stressed vowel in each word.</p>
    <div className="cards quiz">{stress.map(([word, options, answer], i) => <Question key={word.id}
      number={i + 1} prompt={<span lang="uk">{plain(word)}</span>} heard={reading(word)} options={options} answer={answer} solution={word} />)}</div>
    <h3><Cue action="read" /> <Cue action="repeat" /></h3>
    <p>Read each pair aloud before playing the recording.</p>
    <ol className="read">{pairs.map(pair => <li key={pair.id}>{read(pair)}</li>)}</ol>
    <Attempt><Reader clips={pairs} pause /></Attempt>
    <p>Check the hard consonants before <b lang="uk">е</b> and the final stress in {inline(l.villageCinema)}.</p>
  </section>;
}

export function PictureMatch() {
  const options = [l.places, l.olenaCat, l.reversePlaces, l.catOlena];
  const key = [2, 3, 0, 1];
  const [picked, pick] = useState<number>();
  const [attempts, record] = useState<Record<number, number>>({});
  return <div className="picture-match">
    <div className="match-options">
      {options.map((line, i) => <button key={line.id} type="button" className="choice" lang="uk"
        aria-pressed={picked === i} onClick={() => pick(i)}>{'АБВГ'[i]}. {line.uk}</button>)}
    </div>
    <div className="cards places">
      {[<Yard near="Dad" far="Mom" simple />, <Yard near="Cat" far="Olena" simple />,
        <Yard near="Mom" far="Dad" simple />, <Yard near="Olena" far="Cat" simple />].map((image, i) =>
        <div key={i}>
          <button type="button" disabled={picked === undefined} aria-label={`Picture ${i + 1}`}
            onClick={() => { if (picked !== undefined) record({ ...attempts, [i]: picked }); }}>
            {i + 1}. {image}
          </button>
          {i in attempts && <div role="status" className="feedback">
            <strong>{attempts[i] === key[i] ? '✓ Correct' : 'Try again'}</strong>
            <Line clip={options[key[i]]} />
          </div>}
        </div>)}
    </div>
  </div>;
}

function Contrast() {
  const [second, point] = useState(false);
  const pictures: [Subject, Subject][] = [['Juice', 'Cocoa'], ['Mom', 'Olena'], ['Cocoa', 'Juice']];
  const correction = t.correct.lines[1].line;
  const options = [[correction, l.notCocoa], [l.notOlena, l.yourCorrection], [l.notCocoa, correction]];
  return <section id="contrast">
    <h2>{inline(l.parents)}</h2>
    <div className="beside">
      <figure><Album second={second} /></figure>
      <div>
        <Turn exchange={reading(l.mum)} help="repeat" onPress={() => point(false)} />
        <Turn exchange={reading(l.dad)} help="repeat" continuation onPress={() => point(true)} />
        <Turn exchange={reading(l.parents)} help="repeat" continuation onPress={() => point(false)} onEnd={() => point(true)} />
      </div>
    </div>
    <p>{inline(l.parents)} — This is Mum, and this is Dad.</p>
    <p>Use {inline(w.and)} to set two people or things side by side and show a difference. Notice the comma before {inline(w.and)}.</p>
    <Cue action="repeat" />
    <div className="beside">
      <div className="cards places"><Photo of="Juice" /><Photo of="Cocoa" /></div>
      <Turn exchange={reading(l.drinks)} help="repeat" pause />
      <figure><Yard near="Mom" far="Dad" simple /></figure>
      <Turn exchange={reading(l.places)} help="repeat" pause />
      <figure><Yard near="Olena" far="Cat" simple /></figure>
      <Turn exchange={reading(l.olenaCat)} help="repeat" pause />
    </div>
    <p>{inline(l.places)} — Mum’s here, but Dad’s over there.</p>
    <p>You can also correct a guess in one sentence.</p>
    <div className="beside"><figure><Table cocoa /></figure><Conversation {...t.correct} /></div>
    <p>{inline(l.correction)} — It’s not juice, it’s cocoa.</p>
    <h3><Cue action="read" /> Match the pictures.</h3>
    <p>Tap a sentence, then its picture. You don’t need to read the small labels.</p>
    <PictureMatch />
    <h3>{inline(l.contrast)}</h3>
    <p>Choose the correction. Say it aloud.</p>
    {pictures.map(([wrong, right], i) => <div key={wrong} className="beside">
      <div className="cards places"><Photo of={wrong} crossed /><Photo of={right} /></div>
      <Question number={i + 1} prompt={read([t.cups.lines[0].line, t.bench.lines[0].line, l.cocoaQ][i])}
        options={options[i]} answer={[0, 1, 0][i]} />
    </div>)}
    <p>The crossed-out picture comes after {inline(w.not)}. The correct one comes after {inline(w.and)}.</p>
    <h3>{inline(t.album.lines[1].line)}</h3>
    <div className="beside"><figure><Album second meeting /></figure><Conversation {...t.album} /></div>
    <p>{inline(t.album.lines[1].line)} — And this?</p>
    <p>At the start of a sentence, {inline(w.and)} moves on to the next thing or person.</p>
    <Reader clips={[l.villagePoppy, l.andMum]} />
    <p>{inline(t.phone.lines[6].line)} — What about Mum?</p>
  </section>;
}

function Handwritten() {
  const sentences = [l.notJuice, l.olenaThere, l.catDad];
  const [highlight, setHighlight] = useState('');
  const printed = [l.catDad, l.notJuice, l.olenaThere];
  return <>
    <h3><Cue action="write" /> Read someone’s handwriting</h3>
    <p>Match each handwritten line to its printed version.</p>
    <p>Printed versions:</p>
    {printed.map((line, i) => <div className="read" key={line.id}>{'①②③'[i]} {read(line)}</div>)}
    <div className="cards quiz">{sentences.map((line, i) => <Question key={line.id} number={i + 1}
      handwritten={<Joined text={line.uk} quiz />} options={['①', '②', '③']} answer={printed.indexOf(line)} example={line} />)}</div>
    <p>Copy one of the three lines without tracing.</p>
    <Attempt>
      <div className="row">{[...'цлінес'].map(letter => <button key={letter} type="button" lang="uk"
        aria-pressed={highlight === letter} onClick={() => setHighlight(highlight === letter ? '' : letter)}>{letter}</button>)}</div>
      {sentences.map(line => <div key={line.id}>
      <Joined text={line.uk} highlight={highlight} stress /><Trace lines={[plain(line).replace(',', ' ')]} />
    </div>)}</Attempt>
    <p>Compare your letter shapes and spaces with the line you chose.</p>
    <h3><Cue action="write" /> A note from memory</h3>
    <ol className="gallery"><li><Photo of="Cat" /></li><li><Photo of="Juice" crossed /></li><li><Yard near="Mom" far="Dad" simple /></li></ol>
    <p>Write a caption for each picture on paper. Use joined handwriting.</p>
    <ol><li>This is a cat.</li><li>This isn’t juice.</li><li>Mum’s here, but Dad’s over there.</li></ol>
    <p>Try all three before opening the model.</p>
    <Attempt><ol>{[l.cat, l.notJuice, l.places].map(line => <li key={line.id}>
      <Joined text={line.uk} /><Trace lines={plain(line).replace(/[,.]/g, '').split(' ')} />
    </li>)}</ol></Attempt>
    <p>Check your joins, the dot over <b lang="uk">і</b>, the spaces around {inline(w.not)}, and the comma before {inline(w.and)}.</p>
  </>;
}

function Twelve() {
  const words: [Subject, string, Clip][] = [
    ['Cat', 'ткі', w.cat], ['Juice', 'ікс', w.juice], ['Village', 'осле', w.village], ['Cinema', 'ноік', w.cinema],
    ['Poppy', 'кам', { ...w.poppy, en: 'a poppy' }], ['Tomato', 'татом', { ...w.tomato, en: 'a tomato' }],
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
    <p>Read the captions aloud before playing the recording.</p>
    <ol className="gallery captions">{photos.map(([left, right, caption]) => <li key={left}>
      <div className="cards places"><Photo of={left} /><Photo of={right} /></div>
      <div className="read">{read(caption)}</div>
    </li>)}</ol>
    <Attempt><Reader clips={photos.map(([, , caption]) => caption)} /></Attempt>
    <p>Did you keep <b lang="uk">ц</b> hard in {inline(w.this)} and stress the last vowel in {inline(w.village)}?</p>
    <Handwritten />
  </section>;
}

export function Counter({ customer }: { customer: boolean }) {
  const talk = customer ? t.customer : t.serve;
  const [active, setActive] = useState(customer ? 0 : -1);
  return <>
    <div className="beside">
      <figure><Cafe role={customer ? 'customer' : 'server'} hand={active >= 1} /></figure>
      <div>{talk.lines.map((item, index) => item.speaker === learner ?
        <div key={item.line.id} className="pause" data-ready={index === active}>
          <Badge person={learner} /> …
        </div> :
        <Turn key={item.line.id} exchange={item} hidden onPress={() => setActive(-1)} onEnd={() => setActive(index + 1)} />)}
      </div>
    </div>
    <Attempt><Conversation {...talk} show={[0, 1, 2, 3]} /></Attempt>
  </>;
}

function Thanks() {
  return <section id="thanks">
    <h2>{inline(w.thanks)} — Thank you!</h2>
    <p>These expressions contain letters you’ll learn later. For now, learn them by ear.</p>
    <div className="beside">
      <figure><Cafe hand /></figure>
      <Conversation {...t.thanks} show={[0, 1]} introduce={[t.thanks.lines[1].speaker]} />
    </div>
    <p>Learn the reply as one expression.</p>
    <h3><Cue action="listen" /> <Cue action="repeat" /></h3>
    {t.thanks.lines.map(item => <Turn key={item.line.id} exchange={item} pause help="repeat" />)}
    <div className="beside"><figure><Cafe two /></figure><Conversation {...t.cafe} /></div>
    <h3><Cue action="listen" /> Your turn</h3>
    <p><b>1. You’re receiving a drink.</b></p>
    <p>Ask whether it’s juice, then thank the person who hands it to you.</p>
    <Counter customer />
    <p>Did you ask a question first and say {inline(w.thanks)} after receiving the drink?</p>
    <p><b>2. Now switch roles.</b></p>
    <p>You’re handing over the juice. Answer the question and respond to the thanks.</p>
    <Counter customer={false} />
    <p>{inline(w.yes, 'Так.')} is also enough for the first answer.</p>
    <p>Did you reply to {inline(w.thanks)} with {inline(l.welcome)}?</p>
    <h3>One expression, different situations</h3>
    <p>You may also hear the same expression when someone asks for something or hands it over. Just listen.</p>
    <div className="beside"><figure><Cafe hand /></figure><Conversation {...t.please} show={[0, 1]} /></div>
    <p>After {inline(w.thanks)}, the reply means <i>You’re welcome!</i></p>
  </section>;
}

function LastPicture() {
  const [focus, setFocus] = useState(-1);
  return <section id="last">
    <h2>{inline(l.olena)} {inline(l.andWhat)}</h2>
    <p>One last picture. This time, you supply the answers.</p>
    <div className="beside">
      <figure><Bench focus={focus} /></figure>
      <div>
        <p>Answer aloud in the pauses. Give a full sentence, not just <i>yes</i> or <i>no</i>.</p>
        {t.bench.lines.filter(item => item.speaker !== learner).map((question, i) =>
          <div key={question.line.id} onClickCapture={() => setFocus(i)}>
            <Speaking prompts={[question]} learner={learner} gaps={['…']} />
          </div>)}
      </div>
    </div>
    <p>Now say where the woman and the cat are in <b>one sentence</b> using {inline(w.and)}.</p>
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
    <h3><Cue action="read" /> <Cue action="repeat" /></h3>
    <p>Read both parts of the conversation without the recording first.</p>
    <figure><Yard near="Mom" far="Dad" phone cat /></figure>
    <ReadFirst talk={t.phone} pause />
    <p>Compare your questions and answers with the recording. Every letter in this conversation is one you now know.</p>
  </section>;
}

function Review() {
  const use: [Clip[], string][] = [
    [[w.this], 'this, that'], [[w.yes, w.no], 'yes / no'], [[w.not], 'not'], [[w.here, w.there], 'here / over there'],
    [[w.and], 'and, but'], [[w.cat], 'cat'], [[w.juice], 'juice'], [[w.mum, w.dad], 'Mum / Dad'],
  ];
  return <section id="review">
    <h2>A quick review</h2>
    <div className="beside">
      <div>
        <p><b>To use</b></p>
        <table><tbody>{use.map(([[first, second], meaning]) => <tr key={first.id}>
          <td>{inline(first)}{second && <> / {inline(second)}</>}</td><td>{meaning}</td>
        </tr>)}</tbody></table>
        {[l.cat, l.notJuice, l.olena, l.places].map(line => <div key={line.id}>{inline(line)}</div>)}
      </div>
      <div>
        <p><b>By ear</b></p>
        {[l.name, w.thanks, l.welcome].map(line => <div key={line.id}>{inline(line)}</div>)}
        <p><b>To recognise</b></p>
        <table><tbody>{[w.village, w.cinema, w.poppy, w.cocoa, w.tomato, w.summer, w.price].map(word => <tr key={word.id}>
          <td>{inline(word)}</td><td>{word.en}</td>
        </tr>)}</tbody></table>
      </div>
    </div>
  </section>;
}

const parts = {
  start: 'Is that a cat?', places: 'Here and there', cat: 'Cat and no', juice: 'Not and juice',
  this: 'This is…', olena: 'Olena', sounds: 'Hard and soft', contrast: 'Compare pictures',
  twelve: 'Twelve letters', thanks: 'Thank you', last: 'One last picture', review: 'A quick review',
};
export default function Trial({ files, sources }: { files: AudioFiles; sources?: AudioFiles }) {
  const [night, setNight] = useState(false);
  return <div data-trail-post="" data-theme={night ? 'dark' : 'light'} className="learning">
    <Speech files={files} sources={sources} words={vocabulary}>
      <main data-a1-lesson="2">
        <Progress lesson={2} parts={parts} night={night} toggle={() => setNight(!night)} />
        <article>
          <Start /><Cat /><Juice /><This /><Olena /><Sounds /><Contrast /><Twelve /><Thanks /><LastPicture /><Review />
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
