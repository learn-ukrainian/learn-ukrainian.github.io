import { useState, type ReactNode } from 'react';
import { LessonEnd, Opening, Part, Progress, Subheading } from '../../../../trail-post/lesson/Progress';
import { Card, Joined } from '../../../../trail-post/lesson/LetterPractice';
import { Conversation, Line, Play, Speech, Timed, Turn, type AudioFiles, type Clip } from '../../../../trail-post/lesson/Speech';
import { Attempt, CoverWords, BuildWord, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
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

// The isolated builder at 9e4dcc9 renders from site/ and cannot import TSV.
// Reuse that rendered label during offline hydration, without another request.
function nextLabel() {
  if (typeof process === 'undefined') return document.querySelector('.finish a')!.textContent!;
  const table = process.getBuiltinModule('node:fs').readFileSync('../plans/a1-course/lessons.tsv', 'utf8');
  const [columns, ...rows] = table
    .trim()
    .split(/\r?\n/)
    .map((row) => row.split('\t'));
  const title = rows.find((row) => row[columns.indexOf('lesson')] === '5')?.[columns.indexOf('title')];
  if (!title) throw new Error('Missing course title for lesson 5');
  return `Lesson 5 — ${title.replaceAll("'", '’')} →`;
}
const next = { nextLesson: 5, nextLabel: nextLabel() };

function letterTitle(upper: string, example: Clip) {
  const [, lower] = alphabetRows.find((row) => row[0] === upper)!;
  return (
    <Play clip={example} styleName="word">
      <span lang="uk">
        {upper} {lower}
      </span>
    </Play>
  );
}

function Letter({ upper, example, scene, children }: { upper: string; example: Clip; scene: Scene; children?: ReactNode }) {
  const [, lower, , video] = alphabetRows.find((row) => row[0] === upper)!;
  const label = word(example, example === c.andrii ? 'Андрі́й' : undefined);
  return (
    <>
      <div className="beside">
        <div className="cards letter-cards">
          <Card letter={{ upper, lower, word: label, video, today: true }} />
        </div>
        <Photo scene={scene}>{children}</Photo>
      </div>
    </>
  );
}

function Welcome() {
  return (
    <>
      <Opening id="hello" title={<>{tap(c.hi)} • From hello to goodbye</>} picture={<Photo scene="greetings" />}>
        <p>
          {tap(c.hi, 'Приві́т!')} means <i>Hi!</i> You can say it to a friend.
        </p>
        <p>How many words do you hear in the second greeting?</p>
        <Drill lines={[c.hi, c.hello]} />
        <p>{tap(c.hello, 'До́брий день!')} has two words. It’s a polite way to say hello during the day.</p>
      </Opening>

      <div className="row">
        <Cue action="listen" />
        <Cue action="repeat" />
        <Cue action="read" />
        <Cue action="write" />
      </div>
      <Part id="photos" title={<>{tap(c.numbers, 'Оди́н, два, три')}</>}>
        <Cue action="read" /> <p>Match each caption to a photo.</p>
        <Match />
      </Part>
    </>
  );
}

function Letters() {
  return (
    <>
      <Part id="bread" title={letterTitle('Б', c.bread)}>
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
        <Pen
          guidance="For each new letter, watch how the pen moves. Trace the letter, then write it on your own."
          upper="Б"
          pair="іб"
          text="Б Б · б б · іб · хліб"
        >
          <Joined text="о б" />
        </Pen>
        <p>
          Keep the oval of <b lang="uk">б</b> between the two guide lines. Only the curved stem rises above the upper line.
        </p>
      </Part>
      <Part id="andrii" title={letterTitle('Й', c.andrii)}>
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
      </Part>
      <Part id="day" title={letterTitle('Ь', c.day)}>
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
              In {tap(c.day, 'день')}, the soft sign marks a soft <b lang="uk">н</b>. In {tap(c.salt, 'сіль')} (salt), it marks a soft{' '}
              <b lang="uk">л</b>.
            </p>
          </div>
        </div>
        <Pen upper="Ь" pair="нь" text="б · ь · нь · день" more={['ень']}>
          <Joined text="б ь" />
        </Pen>
        <p>
          Keep <b lang="uk">ь</b> inside the writing line.
        </p>
      </Part>
      <Part id="door" title={<>{tap(c.hello)}</>}>
        <div className="beside">
          <Photo scene="enter" />
          <div>
            <p>Read the greeting on the door. Andrii and Olena use it when they meet for the first time.</p>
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
        <Subheading>
          <Cue action="listen" />
        </Subheading>
        <PracticePanel title="Build each word. Use every letter once.">
          <Series
            items={[c.day, c.bread, c.good].map((clip, i) => (
              <div className="reference puzzle" key={clip.id}>
                <Photo scene={(['daylight', 'bread', 'covered'] as const)[i]} />
                <BuildWord
                  number={i + 1}
                  prompt={<Turn exchange={read(clip)} hidden />}

                  tiles={['ьдне', 'ібхл', 'рйдиоб'][i]}
                  answer={word(clip)}
                />
              </div>
            ))}
            model={<Reader lines={[c.built]} />}
          />
        </PracticePanel>
      </Part>
      <Part id="badges" title={letterTitle('З', c.sound)}>
        <Letter upper="З" example={c.sound} scene="speaker" />
        <p>
          The letter <b lang="uk">З</b> looks like the number <b lang="uk">3</b>. Listen for the <i>z</i> sound at the beginning of{' '}
          {tap(c.sound, 'звук')}.
        </p>
        <Drill lines={[c.sound, c.sound]} />
        <div className="beside">
          <Photo scene="badges" />
          <Conversation {...talks.badges} />
        </div>
        <p>{tap(c.myName, 'Мене́ зва́ти …')} — My name is …</p>
        <p>
          Look at the beginning of {tap(c.sound, 'звук')} and {tap(c.call, 'зва́ти')}. In both words, go straight from <b lang="uk">з</b> to{' '}
          <b lang="uk">в</b> without adding a vowel.
        </p>
        <Cue action="repeat" />
        <Reader lines={[c.nameAndrii, c.nameOlena]} pause />
        <p>🎙️ Give your own name.</p>
        <Attempt>
          <Turn exchange={samples['you-name-marta']} continuation />
          <p>
            Did you keep <b lang="uk">з</b> and <b lang="uk">в</b> together in {tap(c.call, 'зва́ти')}?
          </p>
        </Attempt>
        <Pen upper="З" pair="зв" text="З З · з з · зв · зва́ти" />
        <p>
          The loop of handwritten <b lang="uk">з</b> goes below the line.
        </p>
      </Part>
      <Part id="table" title={letterTitle('Я', c.i)}>
        <Letter upper="Я" example={c.i} scene="self">
          <Line clip={word(c.i)} help="known" />
        </Letter>
        <p>
          At the beginning of a word, {tap(c.i, 'я')} combines the sound of <b lang="uk">й</b> with {tap(c.but, 'а')}. Together they make
          one syllable.
        </p>
        <div id="main-text">
          <div className="beside">
            <Photo scene="table" />
            <div>
              <p>Listen for two different ways of giving a name as Marta and Roman introduce themselves.</p>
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
        <p>🎙️ Introduce yourself twice. Use your own name after each of these openings.</p>
        <ol lang="uk">
          <li>{tap(c.i)} …</li>
          <li>{tap(c.myName)}</li>
        </ol>
        <Attempt>
          <Turn exchange={samples['you-roman']} first />
          <Turn exchange={samples['you-name-roman']} />
          <p>In the first answer, did you go straight from {tap(c.i, 'Я')} to your name?</p>
        </Attempt>
        <Pen upper="Я" pair="як" text="Я Я · я я · як · Як · Я тут." />
      </Part>
    </>
  );
}

function Names() {
  return (
    <>
      <Part id="names" title={<>{tap(c.askFriend)}</>}>
        <p>Listen for the one word that changes between the informal question and the polite one.</p>
        <Drill lines={[c.askFriend, c.askPolite]} />
        <Drill lines={[c.nameMarta, c.nameAndrii]} />
        <div className="cards">
          <div>Informal {tap(c.askFriend)}</div>
          <div>Polite {tap(c.askPolite)}</div>
        </div>
        <p>
          Both questions mean <i>What's your name?</i> Say each question in full, first with {tap(c.you, 'тебе́')}, then with{' '}
          {tap(c.polite, 'вас')}.
        </p>
        <Subheading>
          {tap(c.hello)} • {tap(c.hi)}
        </Subheading>
        <Cue action="read" />
        <p>Read all three lines of each conversation aloud. Then compare your reading with the recordings.</p>
        <ReadTalks
          scenes={[
            ['badges', talks.polite],
            ['table', talks.casual],
          ]}
        >
          <p>🎙️ Check the order of the speakers.</p>
          <ol>
            <li>
              {tap(c.andrii, 'Андрі́й')} → {tap(c.olena)} → {tap(c.andrii)}
            </li>
            <li>
              {tap(c.marta)} → {tap(c.roman)} → {tap(c.marta, 'Ма́рта.')}
            </li>
          </ol>
          <p>
            Listen for the stress on the last syllable of {tap(c.me, 'мене́')}, {tap(c.you, 'тебе́')} and {tap(c.andrii, 'Андрі́й')}. In{' '}
            {tap(c.call, 'зва́ти')}, the stress falls on the first syllable.
          </p>
        </ReadTalks>
      </Part>
      <Part id="meet" title={<>{tap(c.i)} …</>}>
        <p>
          Meet the organiser at registration, then introduce yourself to another participant at the workshop table. Speak when 🎙️ lights up.
          The examples use two different names. Give your own name both times.
        </p>
        <RolePlay>
          <Conversation {...talks.register} />
          <Conversation {...talks.participant} />
          <Photo scene="both" />
          <p>Both women are called Olena!</p>
          <p>Did you use {tap(c.you, 'тебе́')} when you asked the second woman her name?</p>
        </RolePlay>
      </Part>
      <Part id="shop" title={letterTitle('Г', c.friend)}>
        <Letter upper="Г" example={c.friend} scene="point">
          {tap(c.oleh, 'Оле́г')}
        </Letter>
        <p>
          Ukrainian <b lang="uk">г</b> has a breathy, voiced sound. Compare it with the English <i>g</i> in <i>go</i>. Listen for{' '}
          <b lang="uk">г</b> at the end of both words.
        </p>
        <Drill lines={[c.friend, c.oleh]} />
        <Drill lines={[c.olehFriend, c.thisOleh]} />
        <Cue action="repeat" />
        <Drill lines={[c.friend, c.oleh]} pause />
        <p>
          Keep <b lang="uk">г</b> voiced at the end of {tap(c.friend, 'друг')} and {tap(c.oleh, 'Оле́г')}.
        </p>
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
        <Subheading>
          <Cue action="read" />
        </Subheading>
        <PracticePanel title="Read the three signs. Match each place to its sign.">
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
          Notice how <b lang="uk">г</b> and <b lang="uk">й</b> look in italics: <i>г</i>, <i>й</i>. Compare them with the handwritten
          letters.
        </p>
        <Pen upper="Г" pair="аг" text="Г Г · г г · аг · га · зи · друг · магази́н" more={['аз', 'уг']}>
          <Joined text="Г Б" />
        </Pen>
        <p>
          You now know <b>24 letters</b>.
        </p>
      </Part>
    </>
  );
}

function Labels() {
  const [picked, choose] = useState(0);
  const [heard, set] = useState(false);
  return (
    <Part id="labels" title={<>{tap(c.labels, 'Лі́тера, звук, сло́во')}</>}>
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
      <Subheading>{tap(c.which)}</Subheading>
      <Play clip={c.which} styleName="action" onEnd={() => set(true)}>
        ▶ <i>Letter or sound?</i>
      </Play>
      {heard && <Reader lines={[c.which]} />}
      <Reader lines={[c.or]} />
      <p>
        {tap(c.or, 'чи')} means <i>or</i>. Listen for it between the two choices.
      </p>{' '}
      <p>
        Which label fits <b lang="uk">ь</b>?
      </p>
      <SetWithKey
        count={1}
        model={
          <>
            <p>
              {tap(c.letter, 'лі́тера')} — a letter. The soft sign has no sound of its own. The single dot under <b lang="uk">нь</b>{' '}
              represents a soft <b lang="uk">н</b>.
            </p>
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
    </Part>
  );
}

function Pairs() {
  const pairs = [c.side, c.peak, c.goat, c.braid, c.hunger, c.cold, c.give, c.there];
  const endings = [c.breadLine, c.friendLine, c.olehLine, c.findBread, c.findOleh];
  return (
    <Part
      id="pairs"
      title={
        <>
          <Cue action="listen" />
        </>
      }
    >
      <p>Read {tap(c.listen, 'Слу́хайте.')} aloud, then compare your pronunciation with the recording.</p>
      <Reader lines={[c.listen]} />
      <p>
        Listen to each pair of words. The highlighted consonant on the left is <i>voiced</i>. The one on the right is <i>voiceless</i>. Your
        throat vibrates when you make the voiced sound.
      </p>
      <CoverWords cover="Hide words" uncover="Show words">
        {' '}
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
      </CoverWords>
      <p>In the second pair, the sound changes in the middle of the word. In the other three pairs, it changes at the beginning.</p>
      <Subheading>
        <span lang="uk">Б — П · З — С · Г — Х · Д — Т</span>
      </Subheading>
      <Cue action="listen" />
      <PracticePanel title="Which word do you hear?">
        <WhatYouHear />
      </PracticePanel>
      <Subheading>
        {tap(c.bread)} {tap(c.friend)} {tap(c.oleh)}
      </Subheading>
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
    </Part>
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
    <Part
      id="friends"
      title={
        <>
          {tap(c.friend, 'Друг')} {tap(c.and)} {tap(word(c.friends))}
        </>
      }
    >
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
        Listen to {tap(c.friend, 'друг')} → {tap(c.friends, 'дру́зі')}. The final <b lang="uk">г</b> of {tap(c.friend, 'друг')} changes to a
        soft <b lang="uk">з</b> before {tap(c.and, 'і')} in {tap(c.friends, 'дру́зі')}.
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
        <p>{tap(c.female, 'по́друга')} — a female friend</p>
      </details>
      <Subheading>{tap(c.and, 'І')}</Subheading>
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
      <Subheading>
        {tap(c.and, 'І')} / {tap(word(c.but))}
      </Subheading>
      <p>
        Choose {tap(c.and, 'і')} or {tap(c.but, 'а')}.
      </p>
      <JoinWords />
      <Subheading>
        <Cue action="listen" /> • Two choices
      </Subheading>
      <div className="beside">
        <div className="strip">
          <Photo scene="choices" />
          <Photo scene="foodChoice" />
        </div>
        <Conversation {...talks.choices} />
      </div>
      <p>
        Marta puts {tap(c.or, 'чи')} (<i>or</i>) between the two choices. Listen to which one Roman picks each time.
      </p>
    </Part>
  );
}

function How() {
  return (
    <Part id="how" title={<>{tap(c.how)}</>}>
      <div className="beside">
        <Photo scene="outside" />
        <Conversation {...talks.outside} />
      </div>
      <p>{tap(c.how, 'Як спра́ви?')} — How are things? / How are you?</p> <p>{tap(c.fine, 'До́бре!')} — Fine! / Good!</p>{' '}
      <p>{tap(c.andYou, 'А ти як?')} — And you? (informal, to one person)</p>{' '}
      <p>
        {tap(c.matter, 'спра́ва')} means a matter or an affair. In {tap(c.how, 'Як спра́ви?')}, {tap(c.affairs, 'спра́ви')} refers to how
        things are going.
      </p>
      <Reader lines={[c.matters]} />
      <Drill lines={[c.hello, c.fine]} />
      <p>
        Notice the different endings: {tap(c.good, 'до́брий')} in the greeting, {tap(c.fine, 'до́бре')} in the reply.
      </p>
      <Cue action="repeat" />
      <Reader lines={[c.fine]} pause />
      <Subheading>
        {tap(c.how)} • {tap(c.askFriend)}
      </Subheading>
      <PracticePanel title="Choose the reply that fits.">
        <Replies />
      </PracticePanel>
      <Subheading>🎙️ {tap(c.i)} …</Subheading>
      <div className="beside reference">
        <Photo scene="wave" />
        <div>
          <ByEar exchange={talks.how.lines[0]} prompt="Greet Marta and say you're fine." />
          <Attempt>
            <Conversation {...talks.how} />
            <p>Check the ending of {tap(c.fine, 'до́бре')}.</p>
          </Attempt>
        </div>
      </div>
    </Part>
  );
}

function Goodbye() {
  const [heard, set] = useState(false);
  return (
    <>
      <Part id="goodbye" title={<>Goodbye!</>}>
        <div className="beside">
          <Photo scene="leave" />
          <div>
            <Cue action="listen" />
            {heard ? (
              <Conversation {...talks.leave} />
            ) : (
              <Turn exchange={talks.leave.lines[0]} listenLabel="Goodbye!" hidden onEnd={() => set(true)} />
            )}
            <p>Andrii and Olena say the same words to each other. Repeat the whole phrase, matching the rhythm of the recording.</p>
            <Cue action="repeat" />
            <Drill lines={[c.goodbye, c.goodbye]} hidden />
          </div>
        </div>
        <Subheading>
          <Cue action="listen" />
        </Subheading>
        <p>Which syllable is stressed? Count the syllables from the beginning of the whole phrase.</p>
        <SetWithKey
          count={1}
          model={
            <Timed
              clip={c.goodbye}
              parts={[0, 0.22, 0.38, 0.67, 0.85].map((start, i) => ({ start, content: i === 2 ? <b className="strong-beat">●</b> : '○' }))}
            />
          }
        >
          <Question
            number={1}
            heard={read(c.goodbye)}
            options={['● ○ ○ ○ ○', '○ ● ○ ○ ○', '○ ○ ● ○ ○', '○ ○ ○ ● ○', '○ ○ ○ ○ ●']}
            answer={2}
          />
        </SetWithKey>
        <Subheading>{tap(c.bye)}</Subheading>
        <div className="beside">
          <Photo scene="bye" />
          <Conversation {...talks.bye} />
        </div>
        <p>{tap(c.bye, 'Бува́й!')} — Bye! An informal goodbye to one person.</p>
        <p>Compare the greetings and goodbyes the two friends use with the ones you heard at registration.</p>
        <CoverWords cover="Hide words" uncover="Show words">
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
        </CoverWords>
        <Subheading>
          <Cue action="listen" />
        </Subheading>
        <PracticePanel title="Are the speakers meeting or parting?">
          <Farewells />
        </PracticePanel>
        <Subheading>🎙️</Subheading>
        <div className="beside reference">
          <Photo scene="farewell" />
          <div>
            <ByEar exchange={talks.farewell.lines[0]} prompt="Say goodbye to the organiser." />
            <Attempt>
              <Conversation {...talks.farewell} />
              <p>
                Did you say the whole phrase and stress the syllable <b lang="uk">ба</b>?
              </p>
            </Attempt>
          </div>
        </div>
      </Part>
      <Part
        id="stress"
        title={
          <>
            <Cue action="listen" /> • Stress
          </>
        }
      >
        <PracticePanel title="Listen to each recording, then tap the stressed vowel.">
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
      </Part>
    </>
  );
}

function Finish() {
  const [start, begin] = useState(false);
  const [writing, write] = useState(false);
  return (
    <>
      <Part
        id="describe"
        title={
          <>
            {tap(c.who)} {tap(c.whereShop)}
          </>
        }
      >
        <p>Your turn to describe the workshop photos. Say a full sentence for each picture before opening the examples.</p> <Describe />{' '}
        <p>
          Check {tap(c.i, 'я')}, {tap(c.friend, 'друг')} / {tap(c.friends, 'дру́зі')}, {tap(c.and, 'і')} and the stress in{' '}
          {tap(c.shop, 'магази́н')}.
        </p>
      </Part>
      <Part
        id="extra"
        title={
          <>
            {tap(c.whereShop)} {tap(c.whereBread)} • Extra practice
          </>
        }
      >
        <details>
          <summary>Look where Oleh points in each picture. Notice what’s close to him and what’s farther away.</summary>
          <Cue action="read" /> <p>Read both conversations aloud.</p>
          <ReadTalks
            scenes={[
              ['street', talks['street-shop']],
              ['inside', talks.inside],
            ]}
          >
            <p>Compare the sound of your questions with Roman’s. Listen for the stress on the last syllable of {tap(c.shop, 'магази́н')}.</p>
          </ReadTalks>
          <Subheading>
            {tap(c.here, 'Тут')} / {tap(word(c.there))}
          </Subheading>
          <div className="reference">
            <Photo scene="view" />
            <p>You're standing at the shop entrance. Choose the sentence that matches what you see from there.</p>
            <Replies extra />
          </div>
        </details>
      </Part>
      <Part
        id="event"
        title={
          !writing &&
          !start && (
            <>
              {tap(c.hello)} {tap(c.myName)}
            </>
          )
        }
      >
        {!writing &&
          (!start ? (
            <>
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
        <Subheading>
          <Cue action="write" />
        </Subheading>
        <p>Write the polite daytime greeting from memory.</p>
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
      </Part>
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
          <Progress lesson={4} parts={parts} night={night} toggle={() => toggle(!night)}>
            <article>
              <Welcome />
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
                    converted to MP3 from Wikimedia Commons under <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>
                    .
                  </p>
                  <p>
                    Computer voices Achernar, Puck, Leda, Achird and Autonoe from{' '}
                    <a href="https://ai.google.dev/gemini-api/docs/speech-generation">Google Gemini</a>.
                  </p>
                </details>
                <LessonEnd message="End of lesson 4." {...next} />
              </footer>
            </article>
          </Progress>
        </main>
      </Speech>
    </div>
  );
}
