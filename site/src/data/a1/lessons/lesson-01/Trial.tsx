import { useState } from 'react';
import { LessonEnd, Opening, Part, Progress, Subheading } from '../../../../trail-post/lesson/Progress';
import { WordList } from './WordList';
import { directions, Badge, Conversation, Line, Play, Speaking, Speech, Turn, type AudioFiles, type Clip, type Exchange } from '../../../../trail-post/lesson/Speech';
import { Attempt, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { Alphabet, Card, CopyPairs, Joined, Trace, WriteHere, Writing } from '../../../../trail-post/lesson/LetterPractice';
import { Cinema, Friends, Garden, Indoors, Pharmacy, Tile } from './People';
import {
  commands, family, introduce, learner, letters, lines as l, marta, martaAsk, martaName, mates, meeting,
  oleh, olehPleased, ownNames, phone, read, reading, replyHi, shop, vocabulary, wave, words as w, yours,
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
    <Opening id="hello" title={<>{inline(w.hi)} — Hi!</>} picture={<Friends />}>
      <p>Friends often greet each other with {inline(w.hi)} (“Hi!”). Say it back in the pause after Marta.</p>
    </Opening>
    <div className="speak-pause">
      <Turn exchange={wave} first reply={<><Badge person={learner} first /> …</>} />
    </div>
    <Attempt><Turn exchange={replyHi} /></Attempt>
    <p>Tap {inline(w.hi)} to hear it again. Tap other words and phrases to see what they mean.</p>
    <p>A syllable ({inline(w.syllable)}) is a part of a word with one vowel sound. Listen for the two syllables in {inline(w.hi)} Stress the second syllable (●).</p>
    <p>{inline(w.hi)}　○ ●</p>
    <p>The mark over {inWord(w.hi, 'і')} shows which syllable to stress.</p>
    <Part id="greet" title={<>{inline(w.hi)} · {inline(w.hello)}</>}>
      <Command action="listen" />
      <Command action="repeat" />
      <p>Listen for the greeting in each conversation and repeat it in the pause that follows.</p>
      <Repeat />
      <ol className="scenes">
        <li><Friends men /><Conversation {...mates} introduce={[mates.lines[0].speaker, oleh]} pause /></li>
        <li><Indoors shop /><Conversation {...shop} introduce={shop.lines.map(item => item.speaker)} show={[0]} pause /></li>
      </ol>
      <p>{inline(w.hi)} — for friends.</p>
      <p>{inline(w.hello)} — a polite daytime greeting, especially with strangers.</p>
      <p>You can return either greeting with the same words.</p>
      <Subheading><Badge person={learner} />: {inline(w.hi)} / {inline(w.hello)}</Subheading>
      <p>Listen to both greetings. Choose one for each situation and say it aloud.</p>
      <SetWithKey count={2} model={<ol>
        <li><Line clip={w.hello} /><div>A polite greeting for a stranger.</div></li>
        <li><Line clip={w.hi} /><div>Fine with a friend in the evening, too.</div></li>
      </ol>}>
        <div className="cards">
          <div><Pharmacy /><Question number={1} prompt="It's noon. A pharmacist you've never met greets you."
            options={[w.hi, w.hello]} answer={1} byEar answerInKey /></div>
          <div><Cinema /><Question number={2} prompt="It's evening. Your friend Marta is waiting for you outside the cinema."
            options={[w.hello, w.hi]} answer={1} byEar answerInKey /></div>
        </div>
        <Reader clips={[w.hi, w.hello]} />
      </SetWithKey>
    </Part>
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
  return <Part id="names" title={<Line clip={l.askName} help="repeat" />}>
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
        <Subheading>{inline(l.askName)} · {inline(l.myName)}</Subheading>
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
    <p>Say {inline(l.myName, 'Мене́ зва́ти')} followed by your own name.</p>
    <Turn exchange={reading(l.myName)} help="repeat" continuation reply={gap} />
    <Attempt>{ownNames.map(item => <Turn key={item.line.id} exchange={item} />)}</Attempt>
    <p>Both introductions begin with {inline(l.myName, 'Мене́ зва́ти')}. Only the name changes.</p>
    <Subheading><Badge person={marta} /> · <Badge person={oleh} /></Subheading>
    <p>Listen for {inline(w.and, 'А')} (“And”) when Marta asks Oleh's name.</p>
    <Cue action="listen" />
    <div id="main-text"><Conversation {...meeting} split={{ index: 2, first: martaName.line, second: l.back }} /></div>
    <Cue action="repeat" />
    <Turn exchange={{ speaker: marta, line: l.back }} help="repeat" pause />
    <Subheading><Cue action="listen" heading /></Subheading>
    <p>For each line from Marta, listen to Oleh's two possible replies. Choose the one that fits best.</p>
    <Question number={1} heard={meeting.lines[0]} options={[meeting.lines[1].line, meeting.lines[3].line]} answer={0}
      reply={oleh} optionLabel={l.variant} />
    <Question number={2} heard={martaAsk} options={[olehPleased, meeting.lines[3].line]} answer={1}
      reply={oleh} explanation="   Marta asks for his name." optionLabel={l.variant} />
    <Question number={3} heard={martaName} options={[olehPleased, yours.lines[2].line]} answer={0}
      reply={oleh} explanation="   She's just introduced herself." optionLabel={l.variant} />
    <Subheading><Badge person={learner} /> — Your turn</Subheading>
    <p>You're meeting Oleh for the first time.</p>
    <ol><li>Ask his name.</li><li>After he answers, say “Nice to meet you!” and give your own name.</li></ol>
    <Speaking learnerFirst firstGap="…?" prompts={[introduce.lines[1]]} gaps={['… …']} learner={learner}
      firstExample={introduce.lines[0].line} examples={[introduce.lines[2].line]} />
    <Attempt><Conversation {...introduce} show={[0, 1, 2]} /></Attempt>
    <p>Check that your question starts with {inline(w.how)} and your introduction ends with your own name.</p>
  </Part>;
}

function Parents() {
  return <>
    <Part id="alphabet" title={<Pairs />}>
      <p>The Ukrainian alphabet has 33 letters. The six in bold are enough to read a short conversation. Lessons 2–6 cover the rest.</p>
      <p>Tap any letter to explore it.</p>
      <Alphabet letters={letters} playOnOpen />
      <figure className="cafe street"><div><Line clip={w.coffee} help="known" /> ☕</div></figure>
      <Turn exchange={reading(w.coffee)} help="repeat" />
      <p>The coffee shop sign starts with {inWord(w.coffee, 'К')}. The letter {inWord(w.coffee, 'А')} appears twice.</p>
    </Part>
    <Part id="mom" title={<><Pairs set="АМ" /> → {inline(w.mom)}</>}>
      <p>Each card shows the same letter in print and in joined handwriting. Listen for the sound of {inWord(w.mom, 'м')} at the start of {inline(w.mom)}.</p>
      <Cards set="АМ" />
      <figure><Garden hug /><figcaption>{inline(w.mom)}</figcaption></figure>
      <Repeat />
      <Reader clips={[w.a, w.mom]} pauses />
      <p className="build" lang="uk">м + а → {inline(w.ma)}</p>
      <p className="build" lang="uk">{inline(w.ma)} + {inline(w.ma)} → {inline(w.mom)}</p>
      <Reader clips={[l.blendMom]} pauses />
      <p>{inline(w.mom, 'Ма́ма')} has two vowels and two syllables. The stress falls on the first syllable in {inline(w.mom)} and the second in {inline(w.hi)}</p>
      <p>{inline(w.mom)}　● ○</p>
      <p>{inline(w.hi)}　○ ●</p>
      <p>Everyday Ukrainian writing usually leaves out the stress mark, so it helps to learn the stress along with each new word.</p>
      <Command action="read" />
      <Command action="write" />
      <Subheading><Cue action="write" heading />: <Pairs set="АМ" /></Subheading>
      <p>Watch the pen. Trace each shape once, then write it yourself.</p>
      <p><b lang="uk">А</b> — Up to a point, down to the line, then add the crossbar.</p>
      <p><b lang="uk">а</b> — Close the oval, come down its right side and curve out to the right.</p>
      <Writing upper="А" pair="ма" words={['ма', 'мама']} />
      <p><b lang="uk">М м</b> — Two pointed peaks. Keep lowercase <b lang="uk">м</b> inside the small-letter lines.</p>
      <Writing upper="М" pair="ма" words={['ма', 'мама']} />
      <p>Watch how the last stroke of <b lang="uk">м</b> leads into the oval of <b lang="uk">а</b>.</p>
      <div className="row blends"><Joined text="ма" /><Joined text="ам" /><Joined text="ма" /></div>
      <p className="read" lang="uk">ма　ма　ма́ма</p>
      <Trace lines={['ма', 'ам', 'мама']} />
      <Cue action="write" />
      <p>Write {inline(w.mom)} on paper without the stress mark.</p>
      <WriteHere><Attempt><Joined text="ма́ма" /></Attempt></WriteHere>
      <p>Can you follow the connecting line through all four letters?</p>
    </Part>
    <Part id="dad" title={<><Pairs set="ТО" /> → {inline(w.dad)}</>}>
      <Cards set="ТО" />
      <figure><Garden /><figcaption className="row">{inline(w.mom)} {inline(w.dad)}</figcaption></figure>
      <Repeat />
      <Reader clips={[w.o, w.dad]} pauses />
      <p className="build" lang="uk">т + а → {inline(w.ta)}</p>
      <p className="build" lang="uk">т + о → {inline(w.to)}</p>
      <p className="build" lang="uk">{inline(w.ta)} + {inline(w.to)} → {inline(w.dad)}</p>
      <Reader clips={[l.blendDad, l.oDad]} />
      <p>The last <b lang="uk">о</b> is unstressed. Keep the <b lang="uk">о</b> clear and rounded without stretching it.</p>
      <Subheading><Cue action="read" heading />: {inline(w.mom)} · {inline(w.dad)}</Subheading>
      <p>Read all four lines aloud, then compare your pronunciation with the recording.</p>
      <div className="read" lang="uk"><p>ма　ма　ма́ма</p><p>та　то　та́то</p><p>Ма́ма. Та́то.</p><p>Та́то. Ма́ма.</p></div>
      <Attempt label="🎧 Show a sample answer"><Reader model clips={[l.blendMom, l.blendDad, l.parents, l.reverse]} /></Attempt>
      <p>{inline(w.mom)}　● ○　　{inline(w.dad)}　● ○</p>
      <p>Did you stress the first syllable in both words?</p>
      <Subheading><Cue action="write" heading />: <Pairs set="ТО" /></Subheading>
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
      <p>Write {inline(w.dad)} in joined handwriting without the stress mark.</p>
      <WriteHere><Attempt><Joined text="та́то" /></Attempt></WriteHere>
      <p>Check both <b lang="uk">т</b> shapes and the closed final <b lang="uk">о</b>.</p>
    </Part>
  </>;
}

function LastLetters() {
  const pictures = (['Yes', 'Mom', 'Here', 'Dad'] as const).map(subject => <Tile key={subject} subject={subject} />);
  return <>
    <Part id="here" title={<><Pairs set="УК" /> → {inline(w.here)} · {inline(w.yes)}</>}>
      <Cards set="У" />
      <p>Ukrainian {inline(w.u)} looks like an English <i>y</i>. To hear its sound, listen to the vowel between the two <b lang="uk">т</b> letters in {inline(w.here)}.</p>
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
      <Subheading><Cue action="listen" heading />: {inline(w.a)} · {inline(w.o)} · {inline(w.u)}</Subheading>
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
      <Subheading><Cue action="write" heading />: <Pairs set="УК" /></Subheading>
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
      <p>Write {inline(w.here)} and {inline(w.yes)} in joined handwriting.</p>
      <WriteHere><Attempt><div className="row"><Joined text="тут" /><Joined text="так" /></div></Attempt></WriteHere>
      <p>Does <b lang="uk">у</b> loop below the line? Is <b lang="uk">к</b> the same height as <b lang="uk">а</b>?</p>
    </Part>
    <Part id="build" title={<><Cue action="read" heading />: {inline(w.mom)} · {inline(w.dad)} · {inline(w.here)} · {inline(w.yes)}</>}>
      <p>Match each handwritten word to its picture.</p>
      <SetWithKey count={4} model={<Reader clips={[l.matched]} />}>
        <div className="matches">
          <ol className="gallery">{pictures.map((picture, i) => <li key={i}>{picture}</li>)}</ol>
          <div>{[w.dad, w.here, w.mom, w.yes].map((word, i) =>
            <Question key={word.id} number={i + 1} handwritten={<Joined text={word.uk} quiz />}
              solution={word} options={['1', '2', '3', '4']} answer={[3, 2, 1, 0][i]} />)}</div>
        </div>
      </SetWithKey>
    </Part>
  </>;
}

export function Stress() {
  const pattern = [w.mom, w.dad, w.eye, w.cocoa];
  return <Part id="stress" title={<><Cue action="listen" heading />: {inline(w.mom)} · {inline(w.hi)}</>}>
    <Reader clips={[l.parents, w.hi]} />
    {[w.mom, w.dad, w.hi].map((word, i) => <div key={word.id} className="beat">{inline(word)} <span>{i === 2 ? '○ ●' : '● ○'}</span></div>)}
    <p>In {inline(w.mom)} and {inline(w.dad)}, the first syllable is stressed. In {inline(w.hi)}, it's the second.</p>
    <p>The next four words include two new ones, both spelt with letters you've learnt.</p>
    <SetWithKey count={4} model={<>
      <div className="tiles pictures">
        {(['Mom', 'Dad', 'Eye', 'Cocoa'] as const).map((name, i) =>
          <figure key={name}><Tile subject={name} /><figcaption><Line clip={pattern[i]} mark="stress" help="known" /></figcaption></figure>)}
      </div>
      <Reader model clips={[l.parents, l.eyeCocoa]} />
      <p>{inline(w.mom)}　● ○　　{inline(w.eye)}　● ○</p>
      <p>{inline(w.dad)}　● ○　　{inline(w.cocoa)}　○ ● ○</p>
      <p>In {inline(w.cocoa)}, the last two vowels belong to separate syllables.</p>
      <Cue action="read" />
      <div className="read" lang="uk"><p>о́ко　кака́о</p><p>кака́о　о́ко</p></div>
      <Attempt label="🎧 Show a sample answer"><Reader model clips={[l.eyeCocoa, l.cocoaEye]} /></Attempt>
      <p>Did you hear two syllables in {inline(w.eye)} and three in {inline(w.cocoa)}?</p>
    </>}>
      <div className="reference">
        <div className="row food"><Tile subject="Eye" /><Tile subject="Cocoa" /></div>
        <Subheading><Cue action="listen" heading /></Subheading>
        <p>Choose the vowel in the stressed syllable. The small numbers tell the vowels apart. <b lang="uk">о₁</b> is the first <b lang="uk">о</b> and <b lang="uk">о₂</b> is the second. The same applies to <b lang="uk">а</b>.</p>
        <Question number={1} prompt="око" solution={w.eye} pattern="● ○" heard={reading({ ...w.eye, uk: 'О́ко.' })} options={['о₁', 'о₂']} answer={0} />
        <Question number={2} prompt="мама" solution={w.mom} pattern="● ○" heard={reading({ ...w.mom, uk: 'Ма́ма.' })} options={['а₁', 'а₂']} answer={0} />
        <Question number={3} prompt="какао" solution={w.cocoa} pattern="○ ● ○" heard={reading({ ...w.cocoa, uk: 'Кака́о.' })} options={['а₁', 'а₂', 'о']} answer={1} />
        <Question number={4} prompt="тато" solution={w.dad} pattern="● ○" heard={reading({ ...w.dad, uk: 'Та́то.' })} options={['а', 'о']} answer={0} />
      </div>
    </SetWithKey>
  </Part>;
}

function Location() {
  return <Part id="where" title={<Line clip={l.momHere} help="repeat" />}>
    <figure><Garden siblings /><figcaption className="row">↑ {inline(w.here)}　↑ {inline(w.there)}</figcaption></figure>
    <p>{inline(w.here)} — here　　{inline(w.there)} — there</p>
    <Cue action="listen" />
    <Reader model clips={[l.momHere, l.dadThere]} />
    <p>English uses three words in “Mom is here.” Ukrainian needs only two. Say {inline(l.momHere)} without adding a word for <i>is</i>.</p>
    <figure><Garden poppy="near" /><figcaption>{inline(w.poppy)}</figcaption></figure>
    <Reader model clips={[{ ...w.poppy, uk: 'Мак.', en: 'A poppy.' }, l.poppyHere]} />
    <p>Ukrainian has no articles like <i>a</i> or <i>the</i>. The same word {inline(w.poppy)} works for both.</p>
    <p>{inline(w.poppy)}　●　　{inline(w.there)}　●</p>
    <Subheading><Cue action="read" heading />: {inline(w.here)} / {inline(w.there)}</Subheading>
    <p>In both pictures, the son is speaking. He uses {inline(w.here)} for things close to him and {inline(w.there)} for things farther away.</p>
    <p>Choose the sentence in each pair that matches the picture.</p>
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
    <Subheading><Line clip={l.askMom} help="repeat" /> — {inline(w.yes, 'Так!')}</Subheading>
    <Cue action="listen" />
    <div className="beside">
      <figure><Garden siblings tree /></figure>
      <Conversation {...family} show={[0, 1, 2]} introduce={family.lines.slice(0, 2).map(item => item.speaker)} />
    </div>
    <p>{inline(l.momHere)} and {inline(l.askMom)} have exactly the same words. Listen to how the voice falls in the statement and rises in the question.</p>
    <Repeat />
    <Reader clips={[l.momHere, l.askMom, l.yesMom]} pauses />
    <Subheading><Cue action="listen" heading />: . / ?</Subheading>
    <p>Is each sentence a statement or a question? Choose <b>.</b> or <b>?</b> to match the speaker's voice.</p>
    <SetWithKey count={4} model={<>
      <p>Compare each pair. Copy the change in pitch.</p>
      <Reader model clips={[l.dadTone, l.momTone]} />
    </>}>
      {[l.askThere, l.momHere, l.dadThere, l.askMom].map((line, i) =>
        <Question key={line.id} number={i + 1} heard={reading(line)} options={['.', '?']} answer={[1, 0, 0, 1][i]} example={line} compare={i % 2 ? l.momTone : l.dadTone} />)}
    </SetWithKey>
    <Subheading><Cue action="listen" heading /> · <Badge person={learner} /></Subheading>
    <p>You're the brother in the picture. Both parents are beside you. Answer your sister's questions aloud in full sentences.</p>
    <div className="beside">
      <Garden phone />
      <Speaking prompts={[phone.lines[0], phone.lines[2]]} gaps={['…', '…']} learner={learner}
        examples={[phone.lines[1].line, phone.lines[3].line]} />
    </div>
    <Attempt><Conversation {...phone} show={[0, 1, 2, 3]} /></Attempt>
    <p>In conversation, {inline(w.yes, 'Так!')} (“Yes!”) is enough. For this exercise, use a full sentence.</p>
  </Part>;
}

function Review() {
  return <Part id="write" title={<><Cue action="read" heading /> · <Cue action="write" heading /></>}>
    <p>The entire conversation between the brother and sister uses the six letters from this lesson. Which parent is here and which is there?</p>
    <p>Read both parts aloud, then listen to check.</p>
    <div className="read" lang="uk">{read.lines.map(({ line, speaker }) =>
      <p key={line.id}>{speaker.portrait} — {line.uk}</p>)}</div>
    <Attempt label="🎧 Show a sample answer">
      <Conversation {...read} show={[2]} />
      <figure><Garden son far="Mom" /></figure>
      <p>{inline(l.summary)} — Dad's here. Mom's there.</p>
      <p>Did your voice rise in the first line?</p>
    </Attempt>
    <Subheading><Cue action="write" heading />: <span lang="uk">Ма · Та</span></Subheading>
    <div className="row blends"><Joined text="Ма" /><Joined text="Та" /></div>
    <Trace lines={['Ма', 'Та']} />
    <div className="row blends"><Joined text="та" /><Joined text="ам" /><Joined text="ак" /></div>
    <Trace lines={['там', 'Так']} />
    <p>Choose one pair of sentences and copy both in joined handwriting without the stress marks.</p>
    <CopyPairs pairs={[<>Так, ма́ма тут.<br />Та́то там.</>, <>Так, та́то тут.<br />Ма́ма там.</>]} />
    <Attempt>
      <ol>
        <li><Joined text={l.yesMom.uk} /><Joined text={l.dadThere.uk} /></li>
        <li><Joined text={read.lines[1].line.uk} /><Joined text={l.momThere.uk} /></li>
      </ol>
      <div className="row">{[...today].map(upper => <Joined key={upper} text={upper + ' ' + upper.toLowerCase()} />)}</div>
    </Attempt>
    <p>The coloured strokes show where the letters join. Check the spaces between words. Is <b lang="uk">к</b> as tall as <b lang="uk">а</b>? Does <b lang="uk">о</b> close at the top? Does the loop of <b lang="uk">у</b> go below the line?</p>
    <Subheading>{inline(w.coffee)} · {inline(w.marta)}</Subheading>
    <p>Compare the letters on the coffee shop sign with the letters in Marta's name.</p>
    <figure className="cafe street"><div><Line clip={w.coffee} mark="ак" help="known" /> ☕</div>
      <div>{marta.portrait} <Line clip={w.marta} mark="мат" help="known" /></div>
    </figure>
    <p>The highlighted letters make up three of the four letters in {inline(w.coffee)} and four of the five in {inline(w.marta)}. Follow the letters as you hear each word. Lesson 3 covers the two remaining letters, <Pairs set="В" /> and <Pairs set="Р" />.</p>
    <Turn exchange={reading(w.coffee)} />
    <Turn exchange={reading({ ...w.marta, uk: 'Ма́рта.' })} continuation help="repeat" />
    <Turn exchange={wave} help="known" />
  </Part>;
}

function YourTurn() {
  return <Part id="speak" title={<><Badge person={learner} /> · <Badge person={oleh} /></>}>
    <p>You're meeting Oleh for the first time. This time he starts the conversation. Try all three replies from memory, then listen to the sample and practise any reply you found difficult.</p>
    <ol><li>Return Oleh's greeting.</li><li>Give your name <b>and ask his</b>.</li><li>Say you're pleased to meet him.</li></ol>
    <div className="beside">
      <Indoors solo />
      <Speaking prompts={[yours.lines[0], yours.lines[2], yours.lines[4]]} gaps={['…', '… …?', '…']} learner={learner}
        examples={[yours.lines[1].line, yours.lines[3].line, yours.lines[5].line]} />
    </div>
    <Attempt>
      <Conversation {...yours} show={[0, 1, 2, 3, 4, 5]} />
      <p>You can also ask {inline(l.askName)} without {inline(w.and, 'А')}.</p>
      <p>Compare your replies with these three lines. The dots stand for your name.</p>
      <ul><li>{inline(w.hello)}</li><li><Line clip={l.check} help="repeat" /></li><li>{inline(l.pleased)}</li></ul>
      <p>The second reply has two parts. Did you give your name and ask for Oleh's?</p>
    </Attempt>
    <Subheading><Cue action="listen" heading /> · <Badge person={learner} /></Subheading>
    <p>Your friend Marta says hello. Reply in the pause.</p>
    <Speaking prompts={[wave]} gaps={['…']} learner={learner} examples={[w.hi]} />
    <Attempt><Turn exchange={replyHi} /></Attempt>
    <p className="complete">Marta and Oleh used different greetings. In both cases, the same words work as a reply. {inline(w.hi)} is a friendly “Hi!” and {inline(w.hello)} is a polite daytime “Hello!”</p>
  </Part>;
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
      <Progress lesson={1} parts={parts} night={night} toggle={() => setNight(!night)}>
        <article>
          <Greetings /><Names /><Parents /><LastLetters /><Stress /><Location /><Review /><YourTurn /><WordList />
          <footer>
            <a href="#hello">↑ Back to the start</a>
            <details>
              <summary>Credits · Recordings and videos</summary>
              <p>Letter videos and recordings by <a target="_blank" rel="noreferrer" href="https://www.ukrainianlessons.com/">Anna Ohoiko</a>.</p>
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
                <a target="_blank" rel="noreferrer" href="https://commons.wikimedia.org/wiki/File:Uk-відвідувач.ogg"> visitor</a>,
                <a target="_blank" rel="noreferrer" href="https://commons.wikimedia.org/wiki/File:Uk-мак.ogg"> poppy</a> and
                <a target="_blank" rel="noreferrer" href="https://commons.wikimedia.org/wiki/File:Uk-око.ogg"> eye</a>. We trimmed the quiet around “eye” and adjusted its volume.
                Zhenia Muzyka and Nicolas Vion recorded <a target="_blank" rel="noreferrer" href="https://commons.wikimedia.org/wiki/File:Uk-Іван.ogg">Ivan</a>.
                All seven recordings are available on Wikimedia Commons under <a target="_blank" rel="noreferrer" href="https://creativecommons.org/licenses/by/3.0/us/">CC BY 3.0 US</a>.</p>
              <p>Tohaomg recorded <a target="_blank" rel="noreferrer" href="https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-Tohaomg-Київ.wav">Kyiv</a> and
                <a target="_blank" rel="noreferrer" href="https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-Tohaomg-Марта.wav"> Marta</a> for Lingua Libre.
                Converted to MP3 from Wikimedia Commons under <a target="_blank" rel="noreferrer" href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</p>
              <p>The computer-made voices are Achernar, Puck, Leda, Achird and Autonoe
                from <a target="_blank" rel="noreferrer" href="https://ai.google.dev/gemini-api/docs/speech-generation">Google Gemini</a>.</p>
            </details>
            <LessonEnd message="End of lesson 1." nextLesson={2} nextLabel="Lesson 2 — This is… →" />
          </footer>
        </article>
      </Progress>
      </main>
    </Speech>
  </div>;
}
