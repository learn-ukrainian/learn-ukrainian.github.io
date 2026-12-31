import { useState, type ReactNode } from 'react';
import { Progress } from '../../../../trail-post/lesson/Progress';
import { Card, Joined } from '../../../../trail-post/lesson/LetterPractice';
import { Conversation, Line, Play, Speech, Timed, Turn, type AudioFiles, type Clip } from '../../../../trail-post/lesson/Speech';
import { Attempt, BuildWord, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { alphabetRows } from '../lesson-01/alphabet';
import {
  ByEar,
  Cue,
  Describe,
  Drill,
  Farewells,
  JoinWords,
  Match,
  PracticePanel,
  Reader,
  ReadTalks,
  Replies,
  RolePlay,
  Series,
  Stress,
  WhatYouHear,
  tap,
  word,
} from './Practice';
import { Photo, type Scene } from './Workshop';
import { Blank, Notebook, Pen, Script } from './Pen';
import { c, people, read, samples, talks, vocabulary } from './sounds';
import { WordList } from './WordList';
import '../../../../trail-post/lesson/art.css';
import '../../../../trail-post/lesson/learning.css';
import './workshop.css';

function Letter({ upper, example, scene, children }: { upper: string; example: Clip; scene: Scene; children?: ReactNode }) {
  const [, lower, , video] = alphabetRows.find((row) => row[0] === upper)!;
  const label = word(example, example === c.andrii ? 'Андрі́й' : undefined);
  return (
    <>
      <h2>
        <Play clip={example} styleName="word">
          <span lang="uk">
            {upper} {lower}
          </span>
        </Play>
      </h2>
      <div className="beside">
        <div className="cards letter-cards">
          <Card letter={{ upper, lower, word: label, video, today: true }} />
        </div>
        <Photo scene={scene}>{children}</Photo>
      </div>
    </>
  );
}

function Opening() {
  return (
    <>
      <header id="hello">
        <div>
          <h1>4. {tap(c.hi)} • From hello to goodbye</h1>
          <p>
            You can already read {tap(c.hi, 'Приві́т!')} Today you’ll open the door to a photography workshop, introduce yourself and learn to
            say goodbye.
          </p>
          <Drill lines={[c.hi, c.hello]} />
          <p>You know both greetings by ear. Soon you’ll be able to write both, too.</p>
        </div>
        <Photo scene="wave" />
      </header>
      <p>Have a pen and lined paper ready. For each new letter, watch the strokes, trace them, then try without tracing.</p>
      <div className="row">
        <Cue action="listen" />
        <Cue action="repeat" />
        <Cue action="read" />
        <Cue action="write" />
      </div>
      <section id="photos">
        <h2>{tap(c.numbers, 'Оди́н, два, три')}</h2>
        <Cue action="read" /> <p>Match each caption to a photo.</p>
        <Match />
      </section>
    </>
  );
}

function Letters() {
  return (
    <>
      <section id="bread">
        <Letter upper="Б" example={c.bread} scene="bread" />
        <p>
          Listen to the last sound in {tap(c.bread, 'хліб')}. It's <i>voiced</i>: you can feel a little vibration in your throat. Keep that
          sound at the end of the word.
        </p>
        <div className="beside">
          <Photo scene="lunch">
            {tap(word(c.bread))} · {tap(word(c.juice))}
          </Photo>
          <div>
            <Cue action="listen" />
            <Drill lines={[c.bread, c.thisBread, c.askBread]} />
            <Cue action="repeat" />
            <Reader lines={[c.thisBread, c.askBread]} pause />
          </div>
        </div>
        <p>Same words, different intonation. Can you hear the question?</p>
        <Pen upper="Б" pair="іб" text="Б Б · б б · іб · хліб">
          <Joined text="о б" />
        </Pen>
        <p>
          Keep the oval of <b lang="uk">б</b> on the line. Only its curved stem rises above it.
        </p>
      </section>
      <section id="andrii">
        <Letter upper="Й" example={c.andrii} scene="Andrii" />
        <p>
          Compare <b lang="uk">И</b> and <b lang="uk">Й</b>. The little curved mark changes the sound. <b lang="uk">Й</b> is a consonant. It
          doesn't add a syllable.
        </p>
        <div className="beside">
          <Photo scene="door" />
          <div>
            <Drill lines={[c.andrii, c.andrii]} />
            <Drill lines={[c.good, c.good]} />
          </div>
        </div>
        <p>{tap(c.good, 'до́брий')} — good</p>{' '}
        <p>
          Listen for the difference between <b lang="uk">ій</b> and <b lang="uk">ий</b>.
        </p>
        <Drill lines={[c.nameGood, c.goodName]} />
        <Cue action="repeat" />
        <Drill lines={[c.andrii, c.good]} pause />
        <Pen upper="Й" pair="ій" text="И Й · и й · ій · ий · Андрі́й">
          <Joined text="И Й и й" />
        </Pen>
        <p>Finish the letters first. Then add the dot and the curved mark.</p>
      </section>
      <section id="day">
        <Letter upper="Ь" example={c.day} scene="daylight" />
        <p>{tap(c.day, 'день')} — day</p>{' '}
        <p>
          The <b>soft sign</b> has no sound of its own. In {tap(c.day, 'день')}, it tells you to pronounce the preceding <b lang="uk">н</b>{' '}
          softly.
        </p>
        <Drill lines={[c.oneDay, c.oneDay]} />
        <div className="row">
          <Line clip={word(c.one)} mark="н" help="known" />
          <Line clip={word(c.day)} mark="нь" help="known" />
          <Timed
            clip={c.day}
            parts={['д', 'е', 'нь'].map((part, i) => ({
              start: [0, 0.13, 0.31][i],
              content: (
                <span lang="uk">
                  {part}
                  <br />●
                </span>
              ),
            }))}
          />
        </div>
        <p>
          {tap(c.one, 'оди́н')} ends in a hard consonant. {tap(c.day, 'день')} ends in a soft one. Each ending has just one consonant sound.
        </p>
        <Cue action="repeat" />
        <Drill lines={[c.one, c.day]} pause />
        <p>
          A word never begins with <b lang="uk">ь</b>. You'll see <b lang="uk">Ь</b> in all-capital print: {tap(c.day, 'ДЕНЬ')}.
        </p>
        <div className="beside">
          <Photo scene="salt">
            <Line clip={word(c.salt)} mark="ль" help="known" />
          </Photo>
          <div>
            <Drill lines={[c.day, c.salt]} />
            <p>
              In {tap(c.salt, 'сіль')} (salt), the soft sign goes with <b lang="uk">л</b> instead. This extra word will appear in a photograph
              later.
            </p>
          </div>
        </div>
        <Pen upper="Ь" pair="нь" text="б · ь · нь · день" more={['ень']}>
          <Joined text="б ь" />
        </Pen>
        <p>
          Keep <b lang="uk">ь</b> inside the writing line.
        </p>
      </section>
      <section id="door">
        <h2>{tap(c.hello)}</h2>
        <div className="beside">
          <Photo scene="enter" />
          <div>
            <p>Now you can read the whole greeting. The visitor and the organiser greet each other politely.</p>{' '}
            <Conversation {...talks.door} introduce={[people.Andrii, people.Olena]} />
          </div>
        </div>
        <div className="row">
          <p>{tap(c.good, 'до́брий')} — good</p> <p>{tap(c.day, 'день')} — day</p>{' '}
          <p>{tap(c.hello, 'До́брий день!')} — Hello! / Good afternoon!</p>
        </div>
        <p>Listen to the two words separately. Then say them as one greeting.</p>
        <Cue action="repeat" />
        <Drill lines={[c.good, c.day]} pause />
        <Reader lines={[c.hello]} pause />
        <Pen text="об · бр · рий · до́брий" more={['ень', 'До́брий день!']}>
          <p>{tap(c.hello)}</p>
          <Script text={c.hello.uk} />
        </Pen>
        <p>
          After the tall stroke of <b lang="uk">б</b>, lift your pen. Start <b lang="uk">р</b> back on the writing line.
        </p>
        <h3>
          <Cue action="listen" />
        </h3>
        <PracticePanel title="Build each word. Use every letter once.">
          <Series
            items={[c.day, c.bread, c.good].map((clip, i) => (
              <BuildWord
                key={clip.id}
                number={i + 1}
                prompt={
                  <div className="row">
                    <Photo scene={(['daylight', 'bread', 'covered'] as const)[i]} />
                    <Turn exchange={read(clip)} hidden />
                  </div>
                }
                tiles={['ьдне', 'ібхл', 'рйдиоб'][i]}
                answer={word(clip)}
              />
            ))}
            model={<Reader lines={[c.built]} />}
          />
        </PracticePanel>
      </section>
      <section id="badges">
        <Letter upper="З" example={c.sound} scene="speaker" />
        <p>
          <b lang="uk">З</b> looks like the number <b>3</b>, but it's a letter. Listen to the beginning of {tap(c.sound, 'звук')}.
        </p>
        <Drill lines={[c.sound, c.sound]} />
        <div className="beside">
          <Photo scene="badges" />
          <Conversation {...talks.badges} />
        </div>
        <p>You already know {tap(c.myName, 'Мене́ зва́ти …')} — My name is … . Now you can read it.</p>{' '}
        <p>
          Keep <b lang="uk">зв</b> together, without an extra vowel.
        </p>
        <Cue action="repeat" />
        <Reader lines={[c.nameAndrii, c.nameOlena]} pause />
        <p>🎙️ Give your own name.</p>
        <Attempt>
          <Turn exchange={samples['you-name-marta']} continuation />
          <p>Use your own name after {tap(c.myName, 'Мене́ зва́ти …')}.</p>
        </Attempt>
        <Pen upper="З" pair="зв" text="З З · з з · зв · зва́ти" />
        <p>
          The loop of handwritten <b lang="uk">з</b> goes below the line.
        </p>
      </section>
      <section id="table">
        <Letter upper="Я" example={c.i} scene="self">
          <Line clip={word(c.i)} help="known" />
        </Letter>
        <p>
          At the beginning of a word, {tap(c.i, 'я')} combines the sound of <b lang="uk">й</b> with {tap(c.but, 'а')}. Together they make one
          syllable.
        </p>
        <div id="main-text">
          <div className="beside">
            <Photo scene="table" />
            <div>
              <p>Two participants meet informally.</p>
              <Conversation {...talks.table} />
            </div>
          </div>
          <p>{tap(c.iMarta, 'Я Ма́рта.')} — I'm Marta.</p> <p>{tap(c.askFriend, 'Як тебе́ зва́ти?')} — What's your name? (informal)</p>{' '}
          <p>
            {tap(c.i, 'Я')} means <i>I</i>. There's no separate word for <i>am</i> here.
          </p>
          <Conversation {...talks['two-names']} />
        </div>
        <div className="beside">
          <Photo scene="find" />
          <Conversation {...talks.find} />
        </div>
        <Cue action="repeat" />
        <Reader lines={[c.iMarta, c.nameMarta, c.hereExclaim]} pause />
        <p>🎙️ Now introduce yourself in both ways.</p>
        <ol lang="uk">
          <li>Я …</li>
          <li>Мене́ зва́ти …</li>
        </ol>
        <Attempt>
          <Turn exchange={samples['you-roman']} first />
          <Turn exchange={samples['you-name-roman']} />
          <p>Did you use the same name both times?</p>
        </Attempt>
        <Pen upper="Я" pair="як" text="Я Я · я я · як · Як · Я тут." />
      </section>
    </>
  );
}

function Names() {
  return (
    <>
      <section id="names">
        <h2>{tap(c.askFriend)}</h2>
        <p>Now you can read both ways of asking someone's name.</p>
        <Drill lines={[c.askFriend, c.askPolite]} />
        <Drill lines={[c.nameMarta, c.nameAndrii]} />
        <div className="cards">
          <div>Informal {tap(c.askFriend)}</div>
          <div>Polite {tap(c.askPolite)}</div>
        </div>
        <p>
          Both questions mean <i>What's your name?</i> Learn each as a complete question.
        </p>
        <h3>
          {tap(c.hello)} • {tap(c.hi)}
        </h3>
        <Cue action="read" /> <p>Read both parts of each conversation aloud. Then check against the recordings.</p>
        <ReadTalks
          scenes={[
            ['badges', talks.polite],
            ['table', talks.casual],
          ]}
        >
          <p>🎙️ Read all three turns in each conversation.</p>
          <ol>
            <li>
              {tap(c.andrii, 'Андрі́й')} → {tap(c.olena)} → {tap(c.andrii)}
            </li>
            <li>
              {tap(c.marta)} → {tap(c.roman)} → {tap(c.marta, 'Ма́рта.')}
            </li>
          </ol>
          <p>
            Play the complete conversations above. Check {tap(c.me, 'мене́')}, {tap(c.call, 'зва́ти')}, {tap(c.you, 'тебе́')} and{' '}
            {tap(c.andrii, 'Андрі́й')}.
          </p>
        </ReadTalks>
      </section>
      <section id="meet">
        <h2>{tap(c.i)} …</h2>
        <p>Meet two people yourself. Speak when 🎙️ lights up.</p>
        <RolePlay>
          <Conversation {...talks.register} />
          <Conversation {...talks.participant} />
          <Photo scene="both" />
          <p>Two people at the workshop have the same name!</p> <p>Did you use your own name and ask a complete question?</p>
        </RolePlay>
      </section>
      <section id="shop">
        <Letter upper="Г" example={c.friend} scene="point">
          {tap(c.oleh, 'Оле́г')}
        </Letter>
        <p>
          Listen closely to <b lang="uk">г</b>. It's a voiced, breathy sound, not the English <i>g</i> in <i>go</i>. You'll meet a different
          letter for that sound in Lesson 6.
        </p>
        <Drill lines={[c.friend, c.oleh]} />
        <Drill lines={[c.olehFriend, c.thisOleh]} />
        <Cue action="repeat" />
        <Drill lines={[c.friend, c.oleh]} pause />
        <p>Keep the voice in the last sound.</p>
        <div className="beside">
          <Photo scene="shop">{tap(c.shop, 'МАГАЗИ́Н')}</Photo>
          <div>
            <p>{tap(c.shop, 'магази́н')} — shop, store. Not a magazine!</p>
            <Drill lines={[c.shop, c.thisShop]} />
            <Drill lines={[c.whereShop, c.shopThere]} />
          </div>
        </div>
        <p>
          Hear <b lang="uk">г</b> in the middle of {tap(c.shop, 'магази́н')}, then <b lang="uk">з</b>. The last syllable carries the stress.
        </p>
        <h3>
          <Cue action="read" />
        </h3>
        <PracticePanel title="Read the signs. Which one takes you to each place?">
          <Match signs />
        </PracticePanel>
        <div className="compare read">
          {['г', 'й'].map((letter, i) => (
            <div key={letter}>
              {letter} <i>{letter}</i>
              <Joined text={letter} quiz />
              {tap(word(i ? c.good : c.shop))}
            </div>
          ))}
        </div>
        <p>
          Notice how <b lang="uk">г</b> and <b lang="uk">й</b> look in italics: <i>г</i>, <i>й</i>. Compare them with the handwritten letters.
        </p>
        <Pen upper="Г" pair="аг" text="Г Г · г г · аг · га · зи · друг · магази́н" more={['аз', 'уг']}>
          <Joined text="Г Б" />
        </Pen>
        <p>
          You now know <b>24 letters</b>.
        </p>
      </section>
    </>
  );
}

function Labels() {
  const [picked, choose] = useState(0);
  const [heard, set] = useState(false);
  return (
    <section id="labels">
      <h2>{tap(c.labels, 'Лі́тера, звук, сло́во')}</h2>
      <div className="strip">
        <div>
          <b lang="uk">Б</b>
          <Line clip={word(c.letter)} />
        </div>
        <div>
          🔊
          <Line clip={{ ...word(c.sound), en: 'a sound' }} />
        </div>
        <div>
          {tap(word(c.bread))}
          <Line clip={word(c.word)} />
        </div>
      </div>
      <Reader lines={[c.labels, c.labelExamples]} />
      <p>Look again at {tap(c.day, 'день')}.</p>
      <div className="note">
        {tap(word(c.word))}: {tap(word(c.day))}
        <div className="row">
          {tap(word(c.letter))}:
          <button type="button" className="units" lang="uk" aria-pressed={picked === 1} onClick={() => choose(1)}>
            {['д', 'е', 'н', 'ь'].map((letter) => (
              <span key={letter}>{letter}</span>
            ))}
          </button>
        </div>
        <div className="row">
          {tap(word(c.sound))}:
          <button type="button" className="units" aria-pressed={picked === 2} onClick={() => choose(2)}>
            <span>●</span>
            <span>●</span>
            <span>●</span>
          </button>
        </div>
      </div>
      <p>Four letters. Three sounds.</p>
      <h3>{tap(c.which)}</h3>
      <Play clip={c.which} styleName="action" onEnd={() => set(true)}>
        ▶ <i>Letter or sound?</i>
      </Play>
      {heard && <Reader lines={[c.which]} />}
      <Reader lines={[c.or]} />
      <p>
        You'll learn <b lang="uk">Ч</b> next lesson. For now, listen for {tap(c.or, 'чи')} — <i>or</i>.
      </p>{' '}
      <p>
        Which label fits <b lang="uk">ь</b>?
      </p>
      <SetWithKey
        count={1}
        model={
          <>
            <p>{tap(c.letter, 'лі́тера')} — a letter. The sound belongs to the preceding consonant.</p>
            <Reader lines={[c.aLetter]} />
          </>
        }
      >
        <Question number={1} options={[word(c.letter), word(c.sound)]} answer={0} />
      </SetWithKey>
      <details>
        <summary>More examples</summary>
        {['З', 'день', 'хліб', 'Й', '🔊'].map((text, i) => (
          <details key={text}>
            <summary lang="uk">{text}</summary>
            <Line clip={word([c.letter, c.word, c.word, c.letter, c.sound][i])} />
          </details>
        ))}
      </details>
    </section>
  );
}

function Pairs() {
  const pairs = [c.side, c.peak, c.goat, c.braid, c.hunger, c.cold, c.give, c.there];
  const endings = [c.breadLine, c.friendLine, c.olehLine, c.findBread, c.findOleh];
  return (
    <section id="pairs">
      <h2>
        <Cue action="listen" />
      </h2>
      <p>You can now read this familiar instruction.</p>
      <Reader lines={[c.listen]} />
      <p>Some consonants come in pairs. One has voice; the other doesn't. Listen for the highlighted consonants, not the meanings.</p>
      <div className="contrast">
        <b>〰 Voiced</b>
        <b>💨 Voiceless</b>
        {pairs.map((clip, i) => (
          <div key={i}>
            <b lang="uk">{'БПЗСГХДТ'[i]}</b> — <Line clip={word(clip)} help="known" mark={'бпзсгхдт'[i]} />
            <small>({clip.en})</small>
          </div>
        ))}
      </div>
      <div className="cards">
        {[c.peaks, c.braids, c.coldPair, c.givePair].map((clip) => (
          <Drill key={clip.id} lines={[clip, clip]} />
        ))}
      </div>
      <p>These extra words are for listening practice. You don't need to memorise them.</p>
      <h3 lang="uk">Б — П · З — С · Г — Х · Д — Т</h3>
      <Cue action="listen" />
      <PracticePanel title="Which word do you hear?">
        <WhatYouHear />
      </PracticePanel>
      <h3>
        {tap(c.bread)} {tap(c.friend)} {tap(c.oleh)}
      </h3>
      <p>Ukrainian voiced consonants normally stay voiced at the end of a word.</p>
      <Cue action="read" />
      <p>
        Read aloud. Keep the final <b lang="uk">б</b> and <b lang="uk">г</b> clear.
      </p>
      <ol lang="uk">
        {endings.map((line) => (
          <li key={line.id}>{line.uk}</li>
        ))}
      </ol>
      <Attempt>
        <Reader lines={endings} pause />
        <p>
          Check that {tap(c.bread, 'хліб')} ends with the voiced partner of <b lang="uk">п</b>, and {tap(c.friend, 'друг')},{' '}
          {tap(c.oleh, 'Оле́г')} with the voiced partner of <b lang="uk">х</b>. Don't add a vowel after the last consonant.
        </p>
      </Attempt>
    </section>
  );
}

function Friends() {
  const photos: [Scene, Clip][] = [
    ['lunch', c.lunch],
    ['parents', c.parents],
    ['duo', c.romanOleh],
    ['lunch', c.lunchHere],
    ['split', c.lunchApart],
    ['near', c.friendsHere],
    ['far', c.friendsApart],
  ];
  const show = ([scene, line]: [Scene, Clip]) => (
    <div key={line.id}>
      <Photo scene={scene} />
      <Turn exchange={read(line)} help="repeat" />
    </div>
  );
  return (
    <section id="friends">
      <h2>
        {tap(c.friend, 'Друг')} {tap(c.and)} {tap(word(c.friends))}
      </h2>
      <div className="beside">
        <Photo scene="photos" />
        <Conversation {...talks.photos} />
      </div>
      <p>{tap(c.heFriend, 'Він до́брий друг.')} — He's a good friend.</p> <p>{tap(c.andThis, 'А це?')} — And this one?</p>{' '}
      <p>{tap(c.thisUs, 'Це Оле́г і я.')} — That's Oleh and me.</p>
      <div className="cards">
        <Photo scene="friend">{tap(c.olehIs)}</Photo>
        <Photo scene="duo">{tap(c.twoFriends)}</Photo>
      </div>
      <Reader lines={[c.bothForms, c.friendNames]} />
      <div className="row">
        <p>{tap(c.friend, 'друг')} — a male friend</p> <p>{tap(c.friends, 'дру́зі')} — friends</p> <p>{tap(c.and, 'і')} — and</p>
      </div>
      <p>
        Learn {tap(c.friend, 'друг')} → {tap(c.friends, 'дру́зі')} together. Notice the change from <b lang="uk">г</b> to <b lang="uk">з</b>.
        Listen for the soft consonant before {tap(c.and, 'і')}.
      </p>
      <Cue action="repeat" />
      <Reader lines={[c.bothForms, c.goodFriend]} pause />
      <Drill lines={[c.romanOleh, c.olehMe]} pause />
      <div className="row">
        <p>{tap(c.olehIs, 'Оле́г — друг.')}</p> <p>{tap(c.heFriend, 'Він до́брий друг.')}</p>
      </div>
      <p>
        There's no separate word for <i>is</i>. Notice where the dash appears in the first example.
      </p>
      <details>
        <summary lang="uk">по́друга</summary>
        <Photo scene="female" />
        <Turn exchange={samples['marta-friend']} />
        <p>{tap(c.female, 'по́друга')} — a female friend. An extra word for your own photos.</p>
      </details>
      <h3>{tap(c.and, 'І')}</h3>
      <div className="examples">{photos.slice(0, 3).map(show)}</div>
      <p>
        Use {tap(c.and, 'і')} to put things together. Use {tap(c.but, 'а')} to contrast them.
      </p>
      <div className="examples">{photos.slice(3).map(show)}</div>
      <div className="beside">
        <Photo scene="towel" />
        <div>
          <Reader lines={[c.breadSalt]} />
          <p>{tap(c.breadSalt, 'Хліб і сіль')} — bread and salt. In Ukraine, they're a traditional way to welcome honoured guests.</p>
        </div>
      </div>
      <h3>
        {tap(c.and, 'І')} / {tap(word(c.but))}
      </h3>
      <p>
        Choose {tap(c.and, 'і')} or {tap(c.but, 'а')}.
      </p>
      <JoinWords />
      <h3>
        <Cue action="listen" /> • Two choices
      </h3>
      <div className="beside">
        <div className="strip">
          <Photo scene="choices" />
          <Photo scene="foodChoice" />
        </div>
        <Conversation {...talks.choices} />
      </div>
      <p>Listen for {tap(c.or, 'чи')} again. Marta is offering a choice. You don't need to read the questions yet.</p>
    </section>
  );
}

function How() {
  return (
    <section id="how">
      <h2>{tap(c.how)}</h2>
      <div className="beside">
        <Photo scene="outside" />
        <Conversation {...talks.outside} />
      </div>
      <p>{tap(c.how, 'Як спра́ви?')} — How are things? / How are you?</p> <p>{tap(c.fine, 'До́бре!')} — Fine! / Good!</p>{' '}
      <p>{tap(c.andYou, 'А ти як?')} — And you? (informal, to one person)</p>{' '}
      <p>
        {tap(c.matter, 'спра́ва')} means a matter or an affair. In {tap(c.how, 'Як спра́ви?')}, {tap(c.affairs, 'спра́ви')} refers to how things
        are going.
      </p>
      <Reader lines={[c.matters]} />
      <Drill lines={[c.hello, c.fine]} />
      <p>
        Notice the different endings: {tap(c.good, 'до́брий')} in the greeting, {tap(c.fine, 'до́бре')} in the reply.
      </p>
      <Cue action="repeat" />
      <Reader lines={[c.fine]} pause />
      <h3>
        {tap(c.how)} • {tap(c.askFriend)}
      </h3>
      <PracticePanel title="Choose the reply that fits.">
        <Replies />
      </PracticePanel>
      <h3>🎙️ {tap(c.i)} …</h3>
      <div className="beside">
        <Photo scene="wave" />
        <div>
          <ByEar exchange={talks.how.lines[0]} prompt="Greet Marta and say you're fine." />
          <Attempt>
            <Conversation {...talks.how} />
            <p>Check the ending of {tap(c.fine, 'до́бре')}.</p>
          </Attempt>
        </div>
      </div>
    </section>
  );
}

function Goodbye() {
  const [heard, set] = useState(false);
  return (
    <>
      <section id="goodbye">
        <h2>Goodbye!</h2>
        <div className="beside">
          <Photo scene="leave" />
          <div>
            <Cue action="listen" />
            {heard ? (
              <Conversation {...talks.leave} />
            ) : (
              <Turn exchange={talks.leave.lines[0]} listenLabel="Goodbye!" hidden onEnd={() => set(true)} />
            )}
            <p>
              You'll learn <b lang="uk">Ч</b> next lesson. For now, learn the whole phrase by ear.
            </p>
            <Cue action="repeat" />
            <Drill lines={[c.goodbye, c.goodbye]} hidden />
          </div>
        </div>
        <h3>
          <Cue action="listen" />
        </h3>
        <p>Which beat is strongest? Count from the beginning of the whole phrase.</p>
        <SetWithKey
          count={1}
          model={
            <Timed
              clip={c.goodbye}
              parts={[0, 0.22, 0.38, 0.67, 0.85].map((start, i) => ({ start, content: i === 2 ? <b className="strong-beat">●</b> : '○' }))}
            />
          }
        >
          <Question number={1} heard={read(c.goodbye)} options={['● ○ ○ ○ ○', '○ ● ○ ○ ○', '○ ○ ● ○ ○', '○ ○ ○ ● ○', '○ ○ ○ ○ ●']} answer={2} />
        </SetWithKey>
        <h3>{tap(c.bye)}</h3>
        <div className="beside">
          <Photo scene="bye" />
          <Conversation {...talks.bye} />
        </div>
        <p>{tap(c.bye, 'Бува́й!')} — Bye! An informal goodbye to one person.</p> <p>You already know every letter in this extra word.</p>
        <table>
          <thead>
            <tr>
              <th />
              <th>Arriving</th>
              <th>Leaving</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th>At registration</th>
              <td>{tap(c.hello)}</td>
              <td>{tap(c.goodbye)}</td>
            </tr>
            <tr>
              <th>With a friend</th>
              <td>{tap(c.hi)}</td>
              <td>{tap(c.bye)}</td>
            </tr>
          </tbody>
        </table>
        <Drill lines={[c.hello, c.goodbye]} />
        <Drill lines={[c.hi, c.bye]} />
        <h3>
          <Cue action="listen" />
        </h3>
        <PracticePanel title="Are the speakers meeting or parting?">
          <Farewells />
        </PracticePanel>
        <h3>🎙️</h3>
        <div className="beside">
          <Photo scene="farewell" />
          <div>
            <ByEar exchange={talks.farewell.lines[0]} prompt="Say goodbye to the organiser." />
            <Attempt>
              <Conversation {...talks.farewell} />
              <p>
                Did you say the whole phrase, with the strongest beat on <b lang="uk">ба</b>?
              </p>
            </Attempt>
          </div>
        </div>
      </section>
      <section id="stress">
        <h2>
          <Cue action="listen" /> • Stress
        </h2>
        <PracticePanel title="Tap the stressed vowel in each word. Listen before choosing.">
          <Stress>
            <Drill lines={[c.matter, c.affairs, c.how]} />
            <p>
              The stress stays on the first {tap(c.but, 'а')} in {tap(c.matter, 'спра́ва')} and {tap(c.affairs, 'спра́ви')}.
            </p>
            <Cue action="repeat" />
            <Drill lines={[c.shop, word(c.fine, 'До́бре.'), c.friends]} pause />
            <Drill lines={[c.good, c.andrii]} pause />
          </Stress>
        </PracticePanel>
      </section>
    </>
  );
}

function Finish() {
  const [start, begin] = useState(false);
  const [writing, write] = useState(false);
  return (
    <>
      <section id="describe">
        <h2>
          {tap(c.who)} {tap(c.whereShop)}
        </h2>
        <p>Your turn to describe the workshop photos. Say a full sentence for each picture before opening the examples.</p> <Describe />{' '}
        <p>
          Check {tap(c.i, 'я')}, {tap(c.friend, 'друг')} / {tap(c.friends, 'дру́зі')}, {tap(c.and, 'і')} and the stress in{' '}
          {tap(c.shop, 'магази́н')}.
        </p>
      </section>
      <section id="extra">
        <details>
          <summary>
            <span lang="uk">Де магази́н? Де хліб?</span> • Extra practice
          </summary>
          <p>
            Want more practice with {tap(c.here, 'тут')} and {tap(c.there, 'там')}? Follow the pointing hand.
          </p>
          <Cue action="read" /> <p>Read both conversations aloud.</p>
          <ReadTalks
            scenes={[
              ['street', talks['street-shop']],
              ['inside', talks.inside],
            ]}
          >
            <p>Check your question intonation and the stress in {tap(c.shop, 'магази́н')}. Did you follow the pointing hand in both pictures?</p>
          </ReadTalks>
          <h3>
            {tap(c.here, 'Тут')} / {tap(word(c.there))}
          </h3>
          <Photo scene="view" /> <p>Choose the sentence that matches your view.</p> <Replies extra />
        </details>
      </section>
      <section id="event">
        {!writing &&
          (!start ? (
            <>
              <h2>
                {tap(c.hello)} {tap(c.myName)}
              </h2>
              <p>One last conversation. You're attending a new photography workshop. Speak without looking back at the lesson.</p>
              <button type="button" className="action" onClick={() => begin(true)}>
                Start
              </button>
            </>
          ) : (
            <RolePlay final>
              <Conversation {...talks.event} show={[0, 1, 2, 3, 4]} />
              <Turn exchange={samples['you-name-marta']} />
              <Conversation {...talks['next-day']} show={[0, 1]} />
              <Conversation {...talks.after} show={[0, 1, 2, 3]} />
              <p>Did you greet the organiser politely, use your own name, ask a question and say goodbye from memory?</p>
            </RolePlay>
          ))}
        <h3>
          <Cue action="write" />
        </h3>
        <p>One last thing. Put the screen aside and write your daytime greeting from memory.</p>
        {!writing ? (
          <button type="button" className="action" onClick={() => write(true)}>
            Write from memory
          </button>
        ) : (
          <>
            <Blank />
            <Attempt>
              <Line clip={c.hello} />
              <Script text={c.hello.uk} highlight="бйь" />
              <p>Check four things:</p>{' '}
              <p>
                <b lang="uk">б</b> — the tall curved stroke;
              </p>{' '}
              <p>
                <b lang="uk">й</b> — the little curved mark;
              </p>{' '}
              <p>
                <b lang="uk">ь</b> — the soft sign;
              </p>{' '}
              <p>{tap(c.hello, 'До́брий день!')} — a space between the words.</p>
              <Drill lines={[c.hello, c.goodbye]} />
            </Attempt>
            <button type="button" onClick={() => write(false)}>
              Back to the conversation
            </button>
          </>
        )}
      </section>
    </>
  );
}

const parts = {
  hello: 'From hello to goodbye',
  photos: 'Match the photos',
  bread: 'Bread',
  andrii: 'Andrii',
  day: 'The soft sign',
  door: 'A daytime greeting',
  badges: 'Name cards',
  table: 'At the table',
  names: 'Asking names',
  meet: 'Meet two people',
  shop: 'At the shop',
  labels: 'Letters and sounds',
  pairs: 'Listen for pairs',
  friends: 'Friends',
  how: 'How are you?',
  goodbye: 'Goodbye!',
  stress: 'Stress',
  notebook: 'Handwriting',
  describe: 'Describe the photos',
  extra: 'Extra practice',
  event: 'One last conversation',
  words: 'My words',
};

export default function Trial({ files, sources }: { files: AudioFiles; sources?: AudioFiles }) {
  const [night, toggle] = useState(false);
  return (
    <div data-trail-post="" data-theme={night ? 'dark' : 'light'} className="learning workshop">
      <Speech files={files} sources={sources} words={vocabulary}>
        <main data-a1-lesson="4">
          <Progress lesson={4} parts={parts} night={night} toggle={() => toggle(!night)} />
          <article>
            <Opening />
            <Letters />
            <Names />
            <Labels />
            <Pairs />
            <Friends />
            <How />
            <Goodbye />
            <Notebook />
            <Finish />
            <WordList />
            <footer>
              <a href="#hello">↑ Back to the start</a>
              <details>
                <summary>Recordings and videos</summary>
                <p>
                  Letter videos and recordings by <a href="https://www.ukrainianlessons.com/">Anna Ohoiko</a>, © Ukrainian Lessons.{' '}
                  <a href="https://www.ukrainianlessons.com/terms-and-conditions/">Terms of use</a>
                </p>
                <p>
                  Shtooka Project recordings from Wikimedia Commons by Halia Raptova and Nicolas Vion (
                  <a href="https://commons.wikimedia.org/wiki/File:Uk-і.ogg">and</a>,{' '}
                  <a href="https://commons.wikimedia.org/wiki/File:Uk-слово.ogg">word</a>) and Zhenia Muzyka and Nicolas Vion (
                  <a href="https://commons.wikimedia.org/wiki/File:Uk-Андрій.ogg">Andrii</a>,{' '}
                  <a href="https://commons.wikimedia.org/wiki/File:Uk-Олена.ogg">Olena</a>). Converted to MP3 under{' '}
                  <a href="https://creativecommons.org/licenses/by/3.0/us/">CC BY 3.0 US</a>.
                </p>
                <p>
                  <a href="https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-Tohaomg-Марта.wav">Marta</a> by Tohaomg, Lingua Libre,
                  converted to MP3 from Wikimedia Commons under <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.
                </p>
                <p>
                  Computer voices Achernar, Puck, Leda, Achird and Autonoe from{' '}
                  <a href="https://ai.google.dev/gemini-api/docs/speech-generation">Google Gemini</a>.
                </p>
              </details>
            </footer>
          </article>
        </main>
      </Speech>
    </div>
  );
}
