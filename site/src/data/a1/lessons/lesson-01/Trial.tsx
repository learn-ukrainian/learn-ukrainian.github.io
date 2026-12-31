import { useState } from 'react';
import { Progress } from '../../../../trail-post/lesson/Progress';
import { WordList } from './WordList';
import { directions, Badge, Conversation, Line, Play, Speaking, Speech, Turn, type AudioFiles, type Clip, type Exchange } from '../../../../trail-post/lesson/Speech';
import { Attempt, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { Alphabet, Card, CopyPairs, Joined, Trace, WriteHere, Writing } from '../../../../trail-post/lesson/LetterPractice';
import { Cinema, Friends, Garden, Indoors, Pharmacy, Tile } from './People';
import {
  commands, family, introduce, learner, letters, lines as l, marta, martaAsk, martaName, mates, meeting,
  oleh, olehPleased, ownNames, phone, read, reading, shop, vocabulary, wave, words as w, yours,
} from './sounds';
import '../../../../trail-post/lesson/art.css';
import '../../../../trail-post/lesson/learning.css';

const { Cue, Repeat, Command } = directions(commands);
const inline = (clip: Clip, text = clip.uk) => <Line clip={clip} text={text} help="known" />;
const inWord = (clip: Clip, letter: string) => inline({ ...clip, en: clip.uk + ' — ' + clip.en }, letter);
const today = 'АМТОУК';
const card = (upper: string) => letters.find(item => item.upper === upper)!;
function Pair({ upper }: { upper: string }) {
  const { word, sound, lower } = card(upper);
  const [shown, show] = useState(false);
  return <Play clip={sound ?? word} styleName="word" onPress={() => show(true)}>
    <span lang="uk">{upper} {lower}</span>
    {shown && <small>{sound ? "Sound" : "Word"} · {sound?.en ?? word.en}</small>}
  </Play>;
}
function Pairs({ set = today }: { set?: string }) {
  return <span className="pairs">{[...set].map(upper => <Pair key={upper} upper={upper} />)}</span>;
}
function Cards({ set }: { set: string }) {
  return <div className="cards letter-cards">{[...set].map(upper => <Card key={upper} letter={card(upper)} />)}</div>;
}
function Reader({ clips, model = false, pauses = false }: { clips: Clip[]; model?: boolean; pauses?: boolean }) {
  return <div className="reader">{clips.map((line, i) =>
    <Turn key={line.id} exchange={reading(line)} help={model ? 'first' : 'repeat'} continuation={i > 0} pause={pauses} />)}</div>;
}

const gap = <><Badge person={learner} /> …</>;

export function Greetings() {
  return <>
    <header id="hello">
      <div>
        <h1>1. {inline(w.hi)} — Hi!</h1>
        <p>Today you'll introduce yourself, then read and write Ukrainian. You'll need a pen and lined paper later. First, listen to Marta and say hello back!</p>
      </div>
      <Friends />
    </header>
    <div className="speak-pause">
      <Turn exchange={wave.lines[0]} first reply={<><Badge person={learner} first /> …</>} />
    </div>
    <Attempt><Turn exchange={wave.lines[1]} /></Attempt>
    <p>Tap {inline(w.hi)} here to hear it again. Tap other words and phrases for their meanings.</p>
    <p>Say two beats. Make the second stronger (●).</p>
    <p>{inline(w.hi)}　○ ●</p>
    <p>The mark over {inWord(w.hi, 'і')} shows the stress.</p>
    <section id="greet">
      <h2>{inline(w.hi)} · {inline(w.hello)}</h2>
      <Command action="listen" />
      <Command action="repeat" />
      <p>After each conversation, repeat the whole greeting.</p>
      <Repeat />
      <ol className="scenes">
        <li><Friends men /><Conversation {...mates} introduce={[mates.lines[0].speaker, oleh]} pause /></li>
        <li><Indoors shop /><Conversation {...shop} introduce={shop.lines.map(item => item.speaker)} show={[0]} pause /></li>
      </ol>
      <p>{inline(w.hi)} — for friends.</p>
      <p>{inline(w.hello)} — a polite daytime greeting, especially with strangers.</p>
      <p>You can return either greeting with the same words.</p>
      <h3><Badge person={learner} />: {inline(w.hi)} / {inline(w.hello)}</h3>
      <p>Listen to both greetings. Choose one and say it aloud.</p>
      <SetWithKey count={2} model={<ol>
        <li><Line clip={w.hello} /><div>A polite greeting for a stranger.</div></li>
        <li><Line clip={w.hi} /><div>Fine with a friend in the evening, too.</div></li>
      </ol>}>
        <div className="cards">
          <div><Pharmacy /><Question number={1} prompt="It's noon. You've never met the pharmacist."
            options={[w.hi, w.hello]} answer={1} byEar answerInKey /></div>
          <div><Cinema /><Question number={2} prompt="It's evening. You're meeting your friend."
            options={[w.hello, w.hi]} answer={1} byEar answerInKey /></div>
        </div>
        <Reader clips={[w.hi, w.hello]} />
      </SetWithKey>
    </section>
  </>;
}

function Class({ names }: { names: number[] }) {
  return <figure className="names">
    <Indoors />
    {[w.marta, w.oleh].map((name, i) => names.includes(i) &&
      <div key={i} className={i ? 'right-card' : 'left-card'}>{inline(name)}</div>)}
  </figure>;
}

function Names() {
  const practice = [martaAsk, meeting.lines[3], martaName, meeting.lines[4]];
  const [names, addName] = useState<number[]>([]);
  return <section id="names">
    <h2><Line clip={l.askName} help="repeat" /></h2>
    <p>{inline(w.marta)} and {inline(w.oleh)} meet for the first time in class. Repeat each line in full.</p>
    <div className="beside">
      <Class names={names} />
      <div><Repeat />
        {practice.map((item, i) => <Turn key={item.line.id} exchange={item} focus={item.speaker.label.uk}
          onPress={() => {
            if (i === 1 || i === 2) addName(previous => [...new Set([...previous, 2 - i])]);
          }} continuation={practice[i - 1]?.speaker === item.speaker} pause />)}
      </div>
    </div>
    <div className="beside">
      <Class names={[0, 1]} />
      <div>
        <h3>{inline(l.askName)} · {inline(l.myName)}</h3>
        <Reader model clips={[
          { ...w.how, uk: 'Як', en: 'how.' }, { ...w.you, uk: 'Вас', en: 'you.' },
          { ...w.me, uk: 'Мене́', en: 'me.' }, { ...w.call, uk: 'Зва́ти', en: 'to call, to name.' },
        ]} />
      </div>
    </div>
    <p>{inline(l.askName)} Think “What do people call you?”</p>
    <p>{inline(l.myName)} Think “They call me …”</p>
    <p>{inline(w.you, 'Вас')} is polite with one person. It also works for several people.</p>
    <Cue action="listen" />
    {[l.askName, l.nameMarta, l.nameOleh].map((line, i) =>
      <Turn key={line.id} exchange={reading(line)} focus={w.call.uk} help="repeat" continuation={i > 0} />)}
    <p>Say the whole line with your own name.</p>
    <Turn exchange={reading(l.myName)} help="repeat" continuation reply={gap} />
    <Attempt>{ownNames.map(item => <Turn key={item.line.id} exchange={item} />)}</Attempt>
    <p>Keep {inline(l.myName, 'Мене́ зва́ти')} and change the name.</p>
    <h3><Badge person={marta} /> · <Badge person={oleh} /></h3>
    <p>Listen for {inline(w.and, 'А')} (“And”) when Marta asks Oleh's name.</p>
    <Cue action="listen" />
    <div id="main-text"><Conversation {...meeting} split={{ index: 2, first: martaName.line, second: l.back }} /></div>
    <Cue action="repeat" />
    <Turn exchange={{ speaker: marta, line: l.back }} help="repeat" pause />
    <h3><Cue action="listen" heading /></h3>
    <p>What comes next? Listen to Marta and both replies. Choose one.</p>
    <Question number={1} heard={meeting.lines[0]} options={[meeting.lines[1].line, meeting.lines[3].line]} answer={0}
      reply={oleh} optionLabel={l.variant} />
    <Question number={2} heard={martaAsk} options={[olehPleased, meeting.lines[3].line]} answer={1}
      reply={oleh} explanation="   Marta asks for his name." optionLabel={l.variant} />
    <Question number={3} heard={martaName} options={[olehPleased, yours.lines[2].line]} answer={0}
      reply={oleh} explanation="   She's just introduced herself." optionLabel={l.variant} />
    <h3><Badge person={learner} /> — Your turn</h3>
    <p>Imagine you're meeting {inline(w.oleh)} for the first time.</p>
    <ol><li>You go first. Ask his name.</li><li>Listen, then say you're pleased to meet him and introduce yourself.</li></ol>
    <Speaking learnerFirst firstGap="…?" prompts={[introduce.lines[1]]} gaps={['… …']} learner={learner}
      firstExample={introduce.lines[0].line} examples={[introduce.lines[2].line]} />
    <Attempt><Conversation {...introduce} show={[0, 1, 2]} /></Attempt>
    <p>Did you start with {inline(w.how)} and give your own name instead of {inline(w.marta)}?</p>
  </section>;
}

function Parents() {
  return <>
    <section id="alphabet">
      <h2><Pairs /></h2>
      <p>Ukrainian has 33 letters. Learn the six in bold today and the rest in lessons 2–6.</p>
      <p>Tap any letter for a preview.</p>
      <Alphabet letters={letters} playOnOpen />
      <figure className="cafe street"><div><Line clip={w.coffee} help="known" /> ☕</div></figure>
      <Turn exchange={reading(w.coffee)} help="repeat" />
      <p>Soon you'll spot {inWord(w.coffee, 'К')} once and {inWord(w.coffee, 'А')} twice.</p>
    </section>
    <section id="mom">
      <h2><Pairs set="АМ" /> → {inline(w.mom)}</h2>
      <p>Each card shows print and joined handwriting. For {inWord(w.mom, 'м')}, listen to the first sound in {inline(w.mom)}.</p>
      <Cards set="АМ" />
      <figure><Garden hug /><figcaption>{inline(w.mom)}</figcaption></figure>
      <Repeat />
      <Reader clips={[w.a, w.mom]} pauses />
      <p className="build" lang="uk">м + а → {inline(w.ma)}</p>
      <p className="build" lang="uk">{inline(w.ma)} + {inline(w.ma)} → {inline(w.mom)}</p>
      <Reader clips={[l.blendMom]} pauses />
      <p>Each vowel gives you one beat, or syllable. {inline(w.mom, 'Ма́ма')} has two. The first is stronger.</p>
      <p>{inline(w.mom)}　● ○</p>
      <p>{inline(w.hi)}　○ ●</p>
      <p>Learn the stress with the word. Everyday Ukrainian usually leaves out the stress mark.</p>
      <Command action="read" />
      <Command action="write" />
      <h3><Cue action="write" heading />: <Pairs set="АМ" /></h3>
      <p>Watch the pen. Trace each shape once, then write it yourself.</p>
      <p><b lang="uk">А</b> — Up to a point, down to the line, then add the crossbar.</p>
      <p><b lang="uk">а</b> — Close the oval, come down its right side and curve out to the right.</p>
      <Writing upper="А" pair="ма" words={['ма', 'мама']} />
      <p><b lang="uk">М м</b> — Two pointed peaks. Keep lowercase <b lang="uk">м</b> inside the small-letter lines.</p>
      <Writing upper="М" pair="ма" words={['ма', 'мама']} />
      <p>Now follow the pen from one letter into the next.</p>
      <div className="row blends"><Joined text="ма" /><Joined text="ам" /><Joined text="ма" /></div>
      <p className="read" lang="uk">ма　ма　ма́ма</p>
      <Trace lines={['ма', 'ам', 'мама']} />
      <Cue action="write" />
      <p>Write {inline(w.mom)} on paper without the stress mark.</p>
      <WriteHere><Attempt><Joined text="ма́ма" /></Attempt></WriteHere>
      <p>Can you follow the connecting line through all four letters?</p>
    </section>
    <section id="dad">
      <h2><Pairs set="ТО" /> → {inline(w.dad)}</h2>
      <Cards set="ТО" />
      <figure><Garden /><figcaption className="row">{inline(w.mom)} {inline(w.dad)}</figcaption></figure>
      <Repeat />
      <Reader clips={[w.o, w.dad]} pauses />
      <p className="build" lang="uk">т + а → {inline(w.ta)}</p>
      <p className="build" lang="uk">т + о → {inline(w.to)}</p>
      <p className="build" lang="uk">{inline(w.ta)} + {inline(w.to)} → {inline(w.dad)}</p>
      <Reader clips={[l.blendDad, l.oDad]} />
      <p>The last <b lang="uk">о</b> is unstressed. Keep the <b lang="uk">о</b> clear and rounded without stretching it.</p>
      <h3><Cue action="read" heading />: {inline(w.mom)} · {inline(w.dad)}</h3>
      <p>Read aloud. Then listen and compare all four lines.</p>
      <div className="read" lang="uk"><p>ма　ма　ма́ма</p><p>та　то　та́то</p><p>Ма́ма. Та́то.</p><p>Та́то. Ма́ма.</p></div>
      <Attempt label="🎧 Show a sample answer"><Reader model clips={[l.blendMom, l.blendDad, l.parents, l.reverse]} /></Attempt>
      <p>{inline(w.mom)}　● ○　　{inline(w.dad)}　● ○</p>
      <p>Did you stress the first syllable in both words?</p>
      <h3><Cue action="write" heading />: <Pairs set="ТО" /></h3>
      <p>The handwritten <b lang="uk">Т</b> looks very different from printed <b lang="uk">Т</b>. Both handwritten <b lang="uk">Т</b> and <b lang="uk">т</b> have <b>three downstrokes</b>.</p>
      <div className="compare read" lang="uk">Т <Joined text="Т" numbered /></div>
      <p><b lang="uk">т</b> — Three downstrokes joined by two rounded arches.</p>
      <Writing upper="Т" pair="та" words={['та', 'то', 'тато']} />
      <div className="compare"><Joined text="м" peaks /><Joined text="т" peaks /><Joined text="м" peaks /><Joined text="т" peaks /></div>
      <div className="compare read" lang="uk">т <i>т</i> <Joined text="т" /></div>
      <p><b lang="uk">м</b> — pointed.　<b lang="uk">т</b> — rounded.</p>
      <p>In books, italic <i lang="uk">т</i> can look like handwritten <b lang="uk">т</b>.</p>
      <p><b lang="uk">О о</b> — Start near the top right. Go round to the left and close the oval.</p>
      <Writing upper="О" pair="то" words={['то', 'тато']} />
      <Joined text="а о а о" tails />
      <p><b lang="uk">а</b> has a little tail at the bottom right. <b lang="uk">о</b> has none.</p>
      <p className="read" lang="uk">та　то　та́то</p>
      <Trace lines={['та', 'то', 'тато']} />
      <p className="read" lang="uk">Та　Та</p>
      <Trace lines={['Та']} />
      <Cue action="write" />
      <p>Write {inline(w.dad)} on paper. Join the letters. Skip the stress mark.</p>
      <WriteHere><Attempt><Joined text="та́то" /></Attempt></WriteHere>
      <p>Check both <b lang="uk">т</b> shapes and the closed final <b lang="uk">о</b>.</p>
    </section>
  </>;
}

function LastLetters() {
  const pictures = (['Yes', 'Mom', 'Here', 'Dad'] as const).map(subject => <Tile key={subject} subject={subject} />);
  return <>
    <section id="here">
      <h2><Pairs set="УК" /> → {inline(w.here)} · {inline(w.yes)}</h2>
      <Cards set="У" />
      <p><Pairs set="У" /> looks familiar. Don't guess its sound from its shape. Listen for it between the two <b lang="uk">т</b> letters.</p>
      <Repeat />
      <Reader clips={[w.a, w.o, w.u, w.here]} pauses />
      <figure><Tile subject="Here" /><figcaption>{inline(w.here)}</figcaption></figure>
      <p className="build">т + у + т → {inline(w.here)}</p>
      <Cards set="К" />
      <figure><Tile subject="Yes" /><figcaption>{inline(w.yes, 'Так!')}</figcaption></figure>
      <p className="build">т + а + к → {inline(w.yes)}</p>
      <Repeat />
      <Reader clips={[{ ...w.here, uk: 'Тут.' }, { ...w.yes, uk: 'Так.' }, l.hereYes, l.yesHere]} pauses />
      <p>{inline(w.here)}　●　　{inline(w.yes)}　●</p>
      <p>One vowel, one syllable. No stress mark needed.</p>
      <h3><Cue action="listen" heading />: {inline(w.a)} · {inline(w.o)} · {inline(w.u)}</h3>
      <details className="vowel-practice">
        <summary>Practise</summary>
        <Reader clips={[l.aYes, l.oDad, l.uHere]} />
      </details>
      <p>Which vowel do you hear on its own?</p>
      <SetWithKey count={3} model={<>
        <p>Listen for the same vowel in the word.</p>
        <Reader clips={[l.uHere, l.aYes, l.oDad]} />
      </>}>
        <Question number={1} heard={reading(w.u)} options={['а', 'о', 'у']} answer={2} example={w.here} previews={[w.a, w.o, w.u]} />
        <Question number={2} heard={reading(w.a)} options={['у', 'о', 'а']} answer={2} example={w.yes} previews={[w.u, w.o, w.a]} />
        <Question number={3} heard={reading(w.o)} options={['о', 'а', 'у']} answer={0} example={w.dad} previews={[w.o, w.a, w.u]} />
      </SetWithKey>
      <h3><Cue action="write" heading />: <Pairs set="УК" /></h3>
      <p><b lang="uk">У у</b> — Watch how far the second stroke goes down. Lowercase <b lang="uk">у</b> has a loop below the line.</p>
      <Writing upper="У" pair="ут" words={['ту', 'ут', 'тут']} />
      <p><b lang="uk">К к</b> — Draw the stem. Join the two branches in one stroke, starting at the top.</p>
      <Writing upper="К" pair="ак" words={['ак', 'так']} />
      <Joined text="а к а к" />
      <p>Lowercase <b lang="uk">к</b> is only as tall as <b lang="uk">а</b>.</p>
      <p className="read" lang="uk">ту　ут　тут</p>
      <Trace lines={['ту', 'ут', 'тут']} />
      <p className="read" lang="uk">та　ак　так</p>
      <Trace lines={['та', 'ак', 'так']} />
      <Cue action="write" />
      <p>Write {inline(w.here)} and {inline(w.yes)} on paper.</p>
      <WriteHere><Attempt><div className="row"><Joined text="тут" /><Joined text="так" /></div></Attempt></WriteHere>
      <p>Does <b lang="uk">у</b> loop below the line? Is <b lang="uk">к</b> the same height as <b lang="uk">а</b>?</p>
    </section>
    <section id="build">
      <h2><Cue action="read" heading />: {inline(w.mom)} · {inline(w.dad)} · {inline(w.here)} · {inline(w.yes)}</h2>
      <p>You've written four words. Can you recognise them in someone else's handwriting?</p>
      <p>Match each word to its picture.</p>
      <SetWithKey count={4} model={<Reader clips={[l.matched]} />}>
        <div className="matches">
          <ol className="gallery">{pictures.map((picture, i) => <li key={i}>{picture}</li>)}</ol>
          <div>{[w.dad, w.here, w.mom, w.yes].map((word, i) =>
            <Question key={word.id} number={i + 1} handwritten={<Joined text={word.uk} quiz />}
              solution={word} options={['1', '2', '3', '4']} answer={[3, 2, 1, 0][i]} />)}</div>
        </div>
      </SetWithKey>
    </section>
  </>;
}

function Stress() {
  const pattern = [w.mom, w.dad, w.tomato, w.cocoa];
  return <section id="stress">
    <h2><Cue action="listen" heading />: {inline(w.mom)} · {inline(w.hi)}</h2>
    <Reader clips={[l.parents, w.hi]} />
    {[w.mom, w.dad, w.hi].map((word, i) => <div key={word.id} className="beat">{inline(word)} <span>{i === 2 ? '○ ●' : '● ○'}</span></div>)}
    <p>The strongest beat isn't always the first one.</p>
    <p>Now try two more words. You already know every letter in them.</p>
    <div className="row food"><Tile subject="Tomato" /><Tile subject="Cocoa" /></div>
    <h3><Cue action="listen" heading /></h3>
    <p>Listen for the strongest beat. Choose its vowel. <b lang="uk">а₁</b> = first <b lang="uk">а</b>, <b lang="uk">а₂</b> = second <b lang="uk">а</b>.</p>
    <SetWithKey count={4} model={<>
      <div className="tiles pictures">
        {(['Mom', 'Dad', 'Tomato', 'Cocoa'] as const).map((name, i) =>
          <figure key={name}><Tile subject={name} /><figcaption><Line clip={pattern[i]} mark="stress" help="known" /></figcaption></figure>)}
      </div>
      <Reader model clips={[l.parents, l.food]} />
      <p>{inline(w.mom)}　● ○　　{inline(w.tomato)}　○ ●</p>
      <p>{inline(w.dad)}　● ○　　{inline(w.cocoa)}　○ ● ○</p>
      <p>In {inline(w.cocoa)}, the last two vowels belong to separate beats.</p>
      <Cue action="read" />
      <div className="read" lang="uk"><p>тома́т　кака́о</p><p>кака́о　тома́т</p></div>
      <Attempt label="🎧 Show a sample answer"><Reader model clips={[l.food, l.reverseFood]} /></Attempt>
      <p>Did you hear two beats in {inline(w.tomato)} and three in {inline(w.cocoa)}?</p>
      <p>You can already read {inline(w.tomato)}. People usually say {inline(w.secondTomato)}. Just listen.</p>
      <Turn exchange={reading(w.secondTomato)} />
    </>}>
      <Question number={1} prompt="томат" solution={w.tomato} pattern="○ ●" heard={reading({ ...w.tomato, uk: 'Тома́т.' })} options={['о', 'а']} answer={1} />
      <Question number={2} prompt="мама" solution={w.mom} pattern="● ○" heard={reading({ ...w.mom, uk: 'Ма́ма.' })} options={['а₁', 'а₂']} answer={0} />
      <Question number={3} prompt="какао" solution={w.cocoa} pattern="○ ● ○" heard={reading({ ...w.cocoa, uk: 'Кака́о.' })} options={['а₁', 'а₂', 'о']} answer={1} />
      <Question number={4} prompt="тато" solution={w.dad} pattern="● ○" heard={reading({ ...w.dad, uk: 'Та́то.' })} options={['а', 'о']} answer={0} />
    </SetWithKey>
  </section>;
}

function Location() {
  return <section id="where">
    <h2><Line clip={l.momHere} help="repeat" /></h2>
    <figure><Garden siblings /><figcaption className="row">↑ {inline(w.here)}　↑ {inline(w.there)}</figcaption></figure>
    <p>{inline(w.here)} — here　　{inline(w.there)} — there</p>
    <Cue action="listen" />
    <Reader model clips={[l.momHere, l.dadThere]} />
    <p>Say both words together. Ukrainian needs no word for <i>is</i> here.</p>
    <figure><Garden poppy="near" /><figcaption>{inline(w.poppy)}</figcaption></figure>
    <Reader model clips={[{ ...w.poppy, uk: 'Мак.', en: 'A poppy.' }, l.poppyHere]} />
    <p>Ukrainian has no articles like <i>a</i> or <i>the</i>. The same word {inline(w.poppy)} works for both.</p>
    <p>{inline(w.poppy)}　●　　{inline(w.there)}　●</p>
    <h3><Cue action="read" heading />: {inline(w.here)} / {inline(w.there)}</h3>
    <p>The son is speaking. {inline(w.here, 'Тут')} is near him. {inline(w.there, 'Там')} is farther away.</p>
    <p>Choose one sentence from each pair.</p>
    <SetWithKey count={4} model={<>
      <Reader model clips={[l.momPoppy, l.dadPoppy]} />
    </>}>
      <div className="cards picture-questions">
        <div><Garden son poppy="near" />
          <Question number={1} options={[l.momHere, l.momThere]} answer={0} />
          <Question number={2} options={[l.poppyThere, l.poppyHere]} answer={1} />
        </div>
        <div><Garden son far="Mom" poppy="far" />
          <Question number={3} options={[l.dadThere, l.dadHere]} answer={1} />
          <Question number={4} options={[l.poppyHere, l.poppyThere]} answer={1} />
        </div>
      </div>
    </SetWithKey>
    <h3><Line clip={l.askMom} help="repeat" /> — {inline(w.yes, 'Так!')}</h3>
    <Cue action="listen" />
    <div className="beside">
      <figure><Garden siblings tree /></figure>
      <Conversation {...family} show={[0, 1, 2]} introduce={family.lines.slice(0, 2).map(item => item.speaker)} />
    </div>
    <p>Same words. Listen for the voice to fall in the statement and rise in the question.</p>
    <Repeat />
    <Reader clips={[l.momHere, l.askMom, l.yesMom]} pauses />
    <h3><Cue action="listen" heading />: . / ?</h3>
    <p>Statement or question? Choose the punctuation you hear.</p>
    <SetWithKey count={4} model={<>
      <p>Compare each pair. Copy the change in pitch.</p>
      <Reader model clips={[l.dadTone, l.momTone]} />
    </>}>
      {[l.askThere, l.momHere, l.dadThere, l.askMom].map((line, i) =>
        <Question key={line.id} number={i + 1} heard={reading(line)} options={['.', '?']} answer={[1, 0, 0, 1][i]} example={line} compare={i % 2 ? l.momTone : l.dadTone} />)}
    </SetWithKey>
    <h3><Cue action="listen" heading /> · <Badge person={learner} /></h3>
    <p>Both parents are here. Give two full answers aloud.</p>
    <div className="beside">
      <Garden phone />
      <Speaking prompts={[phone.lines[0], phone.lines[2]]} gaps={['…', '…']} learner={learner}
        examples={[phone.lines[1].line, phone.lines[3].line]} />
    </div>
    <Attempt><Conversation {...phone} show={[0, 1, 2, 3]} /></Attempt>
    <p>{inline(w.yes, 'Так!')} works too.</p>
  </section>;
}

function Review() {
  return <section id="write">
    <h2><Cue action="read" heading /> · <Cue action="write" heading /></h2>
    <p>Six letters. A whole conversation you can read yourself.</p>
    <p>Read both parts aloud before listening. Who's here, and who's there?</p>
    <div className="read" lang="uk">{read.lines.map(({ line, speaker }) =>
      <p key={line.id}>{speaker.portrait} — {line.uk}</p>)}</div>
    <Attempt label="🎧 Show a sample answer">
      <Conversation {...read} show={[2]} />
      <figure><Garden son far="Mom" /></figure>
      <p>{inline(l.summary)} — Dad's here. Mom's there.</p>
      <p>Did your voice rise in the first line?</p>
    </Attempt>
    <h3><Cue action="write" heading />: <span lang="uk">Ма · Та</span></h3>
    <div className="row blends"><Joined text="Ма" /><Joined text="Та" /></div>
    <Trace lines={['Ма', 'Та']} />
    <div className="row blends"><Joined text="та" /><Joined text="ам" /><Joined text="ак" /></div>
    <Trace lines={['там', 'Так']} />
    <p>Copy one pair on paper in joined handwriting. Leave out the stress marks.</p>
    <CopyPairs pairs={[<>Так, ма́ма тут.<br />Та́то там.</>, <>Так, та́то тут.<br />Ма́ма там.</>]} />
    <Attempt>
      <ol>
        <li><Joined text={l.yesMom.uk} /><Joined text={l.dadThere.uk} /></li>
        <li><Joined text={read.lines[1].line.uk} /><Joined text={l.momThere.uk} /></li>
      </ol>
      <div className="row">{[...today].map(upper => <Joined key={upper} text={upper + ' ' + upper.toLowerCase()} />)}</div>
    </Attempt>
    <p>Colour shows the joins. Check spaces, <b lang="uk">к</b>, the closed <b lang="uk">о</b> and the loop below the line in <b lang="uk">у</b>.</p>
    <h3>{inline(w.coffee)} · {inline(w.marta)}</h3>
    <p>Remember the coffee shop?</p>
    <figure className="cafe street"><div><Line clip={w.coffee} mark="ак" help="known" /> ☕</div>
      <div>{marta.portrait} <Line clip={w.marta} mark="мат" help="known" /></div>
    </figure>
    <p>You recognise three letters in {inline(w.coffee)} and four in {inline(w.marta)}. Just listen to the complete words. <Pairs set="В" /> and <Pairs set="Р" /> come in lesson 3.</p>
    <Turn exchange={reading(w.coffee)} />
    <Turn exchange={reading({ ...w.marta, uk: 'Ма́рта.' })} continuation help="repeat" />
    <Turn exchange={wave.lines[0]} help="known" />
  </section>;
}

function YourTurn() {
  return <section id="speak">
    <h2><Badge person={learner} /> · <Badge person={oleh} /></h2>
    <p>You're meeting Oleh for the first time. Try the whole conversation from memory.</p>
    <p>Stuck? Listen to the sample answer and try again.</p>
    <ol><li>Return Oleh's greeting.</li><li>Give your name <b>and ask his</b>.</li><li>Say you're pleased to meet him.</li></ol>
    <div className="beside">
      <Indoors solo />
      <Speaking prompts={[yours.lines[0], yours.lines[2], yours.lines[4]]} gaps={['…', '… …?', '…']} learner={learner}
        examples={[yours.lines[1].line, yours.lines[3].line, yours.lines[5].line]} />
    </div>
    <Attempt>
      <Conversation {...yours} show={[0, 1, 2, 3, 4, 5]} />
      <p>You can also ask {inline(l.askName)} without {inline(w.and, 'А')}.</p>
      <p>Check your three turns. The dots stand for your name.</p>
      <ul><li>{inline(w.hello)}</li><li><Line clip={l.check} help="repeat" /></li><li>{inline(l.pleased)}</li></ul>
      <p>Did you ask his name too?</p>
    </Attempt>
    <h3><Cue action="listen" heading /> · <Badge person={learner} /></h3>
    <p>One last greeting. This time it's your friend.</p>
    <Speaking prompts={[wave.lines[0]]} gaps={['…']} learner={learner} examples={[wave.lines[1].line]} />
    <Attempt>
      <Conversation {...wave} show={[0, 1]} />
    </Attempt>
    <p className="complete">You can now greet a friend, meet someone new, read a conversation and write your first Ukrainian sentences.</p>
  </section>;
}

const parts = {
  hello: 'Say hello', greet: 'Choose a greeting', names: 'Ask a name', alphabet: 'The alphabet',
  mom: 'Mom', dad: 'Dad', here: 'Here and yes', build: 'Read handwriting', stress: 'Word stress',
  where: 'Here and there', write: 'Read and write', speak: 'Your turn', words: 'My words',
};
export default function Trial({ files, sources }: { files: AudioFiles; sources?: AudioFiles }) {
  const [night, setNight] = useState(false);
  return <div data-trail-post="" data-theme={night ? 'dark' : 'light'} className="learning">
    <Speech files={files} sources={sources} words={vocabulary}>
      <main data-a1-lesson="1">
      <Progress lesson={1} parts={parts} night={night} toggle={() => setNight(!night)} />
      <article>
        <Greetings /><Names /><Parents /><LastLetters /><Stress /><Location /><Review /><YourTurn /><WordList />
        <footer>
          <a href="#hello">↑ Back to the start</a>
          <details>
            <summary>Recordings and videos</summary>
            <p>Letter videos and recordings by <a target="_blank" rel="noreferrer" href="https://www.ukrainianlessons.com/">Anna Ohoiko</a>.</p>
            <p>The everyday word for tomato comes from
              <a target="_blank" rel="noreferrer" href="https://www.ukrainianlessons.com/vocabulary-fruits-and-vegetables/"> Fruits and Vegetables</a> by Anna Ohoiko,
              © Ukrainian Lessons. <a target="_blank" rel="noreferrer" href="https://www.ukrainianlessons.com/terms-and-conditions/">Terms of use</a></p>
            <p>Isolated vowels by Anna Ohoiko, Ukrainian Lessons Podcast</p>
            <ul>
              <li>{inline(w.a)} · <a target="_blank" rel="noreferrer" href="https://www.ukrainianlessons.com/episode5/">Episode 5</a> (246.425–246.920 s)</li>
              <li>{inline(w.o)} · <a target="_blank" rel="noreferrer" href="https://www.ukrainianlessons.com/episode67/">Season 2, episode 67</a> (773.735–774.105 s)</li>
              <li>{inline(w.u)} · <a target="_blank" rel="noreferrer" href="https://www.ukrainianlessons.com/episode22/">Episode 22</a> (531.230–531.610 s)</li>
            </ul>
            <p>Recordings from the Shtooka Project, converted to MP3 for the course.
              Halia Raptova and Nicolas Vion recorded
              <a target="_blank" rel="noreferrer" href="https://commons.wikimedia.org/wiki/File:Uk-ґудзик.ogg"> button</a>,
              <a target="_blank" rel="noreferrer" href="https://commons.wikimedia.org/wiki/File:Uk-журнал.ogg"> magazine</a>,
              <a target="_blank" rel="noreferrer" href="https://commons.wikimedia.org/wiki/File:Uk-варіант.ogg"> option</a>,
              <a target="_blank" rel="noreferrer" href="https://commons.wikimedia.org/wiki/File:Uk-відвідувач.ogg"> visitor</a> and
              <a target="_blank" rel="noreferrer" href="https://commons.wikimedia.org/wiki/File:Uk-мак.ogg"> poppy</a>.
              Zhenia Muzyka and Nicolas Vion recorded <a target="_blank" rel="noreferrer" href="https://commons.wikimedia.org/wiki/File:Uk-Іван.ogg">Ivan</a>.
              All six recordings are available on Wikimedia Commons under <a target="_blank" rel="noreferrer" href="https://creativecommons.org/licenses/by/3.0/us/">CC BY 3.0 US</a>.</p>
            <p>Tohaomg recorded <a target="_blank" rel="noreferrer" href="https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-Tohaomg-Київ.wav">Kyiv</a> and
              <a target="_blank" rel="noreferrer" href="https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-Tohaomg-Марта.wav"> Marta</a> for Lingua Libre.
              Converted to MP3 from Wikimedia Commons under <a target="_blank" rel="noreferrer" href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</p>
            <p>The computer-made voices are Achernar, Puck, Leda, Achird and Autonoe
              from <a target="_blank" rel="noreferrer" href="https://ai.google.dev/gemini-api/docs/speech-generation">Google Gemini</a>.</p>
          </details>
        </footer>
      </article>
      </main>
    </Speech>
  </div>;
}
