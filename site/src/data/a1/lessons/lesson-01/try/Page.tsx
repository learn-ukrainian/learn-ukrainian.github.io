import { useEffect, useState } from 'react';
import { A1_ORNAMENT_IDS, buildOrnamentSpriteMarkup, getOrnamentSymbolId } from '../../../../../trail-post/art/motifs';
import { initTrail } from '../../../../../trail-post/lesson/trail';
import type { PrintScene } from '../../../../../trail-post/lesson/lesson';
import icons from '../../../../../../public/a1/lesson-01/walk.svg?raw';
import type { Sign } from '../pictures';
import metro from '../metro-sign.webp?inline';
import { birds, reader, shelf, street } from '../scenes';
import { Board, Exercise, Hunt, Icon, Quiz } from './Exercises';
import { Conversation, Repeat } from './Meeting';
import { Guides, Pads, Script, plain } from './Practice';
import { Alphabet, Pair, Read } from './Reading';
import { Sound, Text } from './Sound';
import { check, hunts, names, pictures, printed, signs, writtenLetters, writtenWords } from './questions';
import { reading, stops } from './words';

function Print({ scene }: { scene: PrintScene }) {
  return <figure className="scene">{(['day', 'night'] as const).map(time =>
    <img key={time} className={'art-' + time} {...scene[time]} width="600" height="400" />)}</figure>;
}

function Walk() {
  return <>
    {stops.map(stop => <div className="stop" key={stop.uk}>
      <h3>{stop.title}</h3>
      <div className="shop">
        {stop.sign === 'metro' && <img src={metro} alt="Green М at the metro entrance" />}
        <Board kind={stop.sign} />
      </div>
      <p className="alone"><Sound line={stop.uk} /> · {stop.en}</p>
      {stop.text.map(text => <p key={text}><Text>{text}</Text></p>)}
    </div>)}
    <p>For now the signs are familiar pictures, and you’ll read the words yourself a little later.</p>
    <Quiz number={1} title="Five pictures" task="Listen to each recording and choose the picture that goes with it." items={pictures} />
    <Quiz number={2} title="Five signs" task="Choose what each sign means, then play the recording." items={signs} />
  </>;
}

function List({ words }: { words: readonly { uk: string; en: string; sign?: Sign }[] }) {
  return <table><thead><tr><th>Ukrainian</th><th>English</th></tr></thead>
    <tbody>{words.map(({ uk, en, sign }) => <tr key={uk}>
      <td><Sound line={uk} /></td>
      <td>{en}{sign && <Board kind={sign} />}</td>
    </tr>)}</tbody>
  </table>;
}

function Six() {
  return <>
    <Print scene={shelf} />
    <p><Text>The five familiar capitals have one more for company, **У**. The first two alone, **А** and **М**, are enough to read a whole word.</Text></p>
    <Pair pair="А М" />
    <Read word={reading[0]} />
    <p><Text>The first two letters come round again in exactly the same order. First **м** and **а**, then another **м** and **а**.</Text></p>
    <p><Text>In English, the *a* in *cat*, *cake* and *father* has three different sounds. In **ма́ма**, both letters **а** sound much like the *a* in *father*. The first gets a little more emphasis.</Text></p>
    <Pair pair="Т О" />
    <Read word={reading[1]} />
    <p><Text>There’s a familiar pattern here, too. The first and third letters are identical. This time the two vowels are different. Even without the stress, the last **о** of **та́то** keeps its clear, round sound. If *saw* and *father* have the same vowel in your English, the difference is easier to hear in the recording.</Text></p>
    <List words={reading.slice(0, 2)} />
    <p><Text>In print, small **т** looks like a little capital **Т**. Both have a straight bar across the top.</Text></p>
    <Pair pair="У К" />
    <p><Text>There’s very little puff of air after Ukrainian **т** and **к**, even at the beginning of a word.</Text></p>
    <p><Text>Capital **У** looks rather like an English Y. Its sound is the one English often writes with two letters, *oo*. Small **у** has a tail that goes below the writing line.</Text></p>
    <Read word={reading[2]} />
    <p><Text>There’s a **т** at each end of **тут**. Between them is the sound of **у**.</Text></p>
    <Read word={reading[3]} />
    <p><Text>The first two sounds of **так** are the beginning of **та́то**. A short **к** finishes the word.</Text></p>
    <p><Text>**Так.** is a whole answer in Ukrainian, just as “Yes.” is in English.</Text></p>
    <Exercise number={3} title="Capitals and small letters" task="Listen to the word and tap all three letters in each row that have the sound shown.">
      {hunts.map((item, i) => <Hunt key={item.target} item={item} number={i + 1} />)}
    </Exercise>
    <Quiz number={4} title="Four words in print" task="Read each word aloud, choose its meaning and compare your pronunciation with the recording." items={printed} />
  </>;
}

function Writing() {
  return <>
    <p>In print the letters stand apart. In joined handwriting the last stroke of one letter often begins the next.</p>
    <table>
      <thead><tr><th>Print</th><th>Joined handwriting</th></tr></thead>
      <tbody>{reading.map(({ uk }) => <tr key={uk}>
        <td lang="uk"><b>{uk}</b></td><td><Script text={plain(uk)} /></td>
      </tr>)}</tbody>
    </table>
    <p><Text>There’s quite a change in **т**. The straight bar across the top disappears. In its place are two rounded arches, rather like an English handwritten *m*.</Text></p>
    <p><Text>The handwritten Ukrainian **м** has two sharp points. In some books an italic **т** has the same two arches as the handwritten letter.</Text></p>
    <div className="contrast">{['м', 'т'].map(letter => <div key={letter}>
      <b lang="uk">{letter}</b><Script text={letter} contrast />
    </div>)}</div>
    <h3>How the six letters are written</h3>
    <p>The dark line is the writing line. Small letters usually reach the middle line and capitals reach the top. The letters lean a little to the right.</p>
    <Guides />
    <Exercise number={5} title="Tracing and copying" task="Watch each letter being written, trace it twice and copy it on the empty line. The capital letters are optional practice."><Pads /></Exercise>
    <Exercise number={6} title="Four words by hand" note="Everyday handwriting usually leaves out the stress marks, just like street signs." task="Trace each word, then copy it on the empty line and read it aloud."><Pads words /></Exercise>
    <Quiz number={7} title="Handwritten letters" task="Choose the printed letter that matches each handwritten one." items={writtenLetters} />
    <Quiz number={8} title="Handwritten words" task="Choose the printed word that matches the handwriting." items={writtenWords} />
  </>;
}

function Meeting() {
  const [heard, setHeard] = useState(false);
  return <>
    <Print scene={birds} />
    <Sound line="Приві́т!" done={() => setHeard(true)}>{heard ? 'Приві́т!' : 'Listen'}</Sound>
    <p>Hi!</p>
    <p><Text>**Приві́т!** is a familiar greeting between friends and family.</Text></p>
    <h3>Ivan and Olena</h3>
    <p><Text>Ivan and Olena are meeting for the first time. They use a more polite greeting than **Приві́т!** The conversation is just for listening. There’s no need to remember the lines.</Text></p>
    <div id="main-text"><Conversation /></div>
    <Quiz number={9} title="Two names" task="Listen to the two introductions again and choose the name you hear in each one." items={names} />
    <Exercise number={10} title="Hi!" task="Listen to the greeting and repeat it during the pause."><Repeat /></Exercise>
  </>;
}

function Vocabulary() {
  return <>
    <Print scene={reader} />
    <h3>Four words to read and write</h3>
    <List words={reading} />
    <h3>A greeting by ear</h3>
    <List words={[{ uk: 'Приві́т!', en: 'Hi!' }]} />
    <h3>On the streets of Kyiv</h3>
    <List words={stops} />
  </>;
}

const parts = [
  ['walk', 'A walk through Kyiv', <Walk />],
  ['six', 'Six letters', <Six />],
  ['writing', 'Joined handwriting', <Writing />],
  ['meeting', 'Meeting someone', <Meeting />],
  ['words', 'Words from this lesson', <Vocabulary />],
  ['check', 'A short check', <Quiz number={11} task="Answer the five questions from memory." items={check} />],
  ['alphabet', 'The Ukrainian alphabet', <>
    <h3>All 33 letters for reference</h3>
    <p>Each letter card shows the printed and handwritten forms together. The recording gives the Ukrainian word. The blue highlight follows the sound of the letter in bold. For the soft sign, it follows the sound of the consonant just before it.</p><p>The English sounds are approximate. There’s no need to learn all 33 letters now.</p>
    <Alphabet />
  </>],
] as const;

const mark = (i: number) => <svg aria-hidden="true" viewBox="0 0 64 64"><use href={'#' + getOrnamentSymbolId(A1_ORNAMENT_IDS[i])} /></svg>;

function Theme() {
  const [dark, setDark] = useState(matchMedia('(prefers-color-scheme: dark)').matches);
  useEffect(() => { document.documentElement.dataset.theme = dark ? 'dark' : 'light'; }, [dark]);
  return <button type="button" onClick={() => setDark(!dark)}>{dark ? '☀ Day' : '☾ Night'}</button>;
}

export function Page() {
  useEffect(() => initTrail(), []);
  return <main className="tp-lesson" data-a1-lesson="1">
    <div hidden dangerouslySetInnerHTML={{ __html: buildOrnamentSpriteMarkup(A1_ORNAMENT_IDS) + icons }} />
    <div className="tp-wrap topbar">{mark(0)}<strong>Learn Ukrainian</strong><Theme /></div>
    <header className="cover">
      <div className="tp-wrap cover-in">
        <div className="intro">
          <p className="kicker">Lesson 1</p>
          <h1>Ukrainian letters on the streets of Kyiv</h1>
          <p className="lead">Ukrainian uses the Cyrillic alphabet. There are 33 letters, and quite a few of them already look familiar.</p>
          <p className="first" lang="uk">А · М · Т · О · К</p>
          <p>These five capitals have much the same shapes and sounds as English letters.</p><p>And sometimes a word that looks quite unfamiliar on paper sounds very familiar indeed.</p>
        </div>
        <figure className="scene street">
          <svg viewBox="0 0 600 400" role="img" aria-label={street.alt} dangerouslySetInnerHTML={{ __html: street.svg }} />
          <Icon name="A taxi" />
        </figure>
      </div>
      <div className="trim" aria-hidden="true">{mark(0)}</div>
    </header>
    <div className="tp-wrap way">
      <nav className="trail" aria-label="Parts of this lesson" data-trail="">
        <button type="button" aria-expanded="false" aria-controls="trail-parts">{mark(0)}<b>{parts[0][1]}</b><span>1 / {parts.length}</span></button>
        <ol id="trail-parts">{parts.map(([id, title], i) =>
          <li key={id}><a href={'#' + id}>{mark(i)}<span>{title}</span></a></li>)}</ol>
      </nav>
      <article>{parts.map(([id, title, content], i) =>
        <section key={id} id={id}>
          <div className="part" aria-hidden="true"><span className="stamp">{mark(i)}</span></div>
          <h2><span>{i + 1}.</span> {title}</h2>
          {content}
        </section>)}
        <footer className="credits">
          <h2>Voices and pictures</h2>
          <p>Anna Ohoiko of Ukrainian Lessons reads most of the words. The computer-made voices of <a href="https://ai.google.dev/gemini-api/docs/speech-generation">Google Gemini</a> are Leda and Puck.</p>
          <p>Halia Raptova and Nicolas Vion, The Shtooka Project, via Wikimedia Commons.
            {' '}{['дах', 'пала́ц', 'ю́шка'].map(word =>
              <a key={word} href={'https://commons.wikimedia.org/wiki/File:Uk-' + plain(word) + '.ogg'} lang="uk">{word} </a>)}
            (<a href="https://creativecommons.org/licenses/by/3.0/us/">CC BY 3.0 US</a>).
            The clips were trimmed at the ends, levelled and converted to MP3.</p>
          <p>Illustrations and handwriting by Learn Ukrainian. The birds, ram and embroidered sleeve follow objects in the Ivan Honchar Museum in Kyiv. The drawings are available under CC BY-SA 4.0.</p>
        </footer>
      </article>
    </div>
  </main>;
}
