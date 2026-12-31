import { useState } from 'react';
import { Progress } from '../../../../trail-post/lesson/Progress';
import { directions, Badge, Conversation, Line, Play, Speaking, Speech, Turn, type AudioFiles, type Clip, type Exchange } from '../../../../trail-post/lesson/Speech';
import { Attempt, BuildWord, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { Alphabet, Card, Joined, Trace, Writing } from '../../../../trail-post/lesson/LetterPractice';
import { Friends, Garden, Indoors, Tile } from './People';
import {
  commands, family, introduce, learner, letters, lines as l, marta, martaAsk, martaName, mates, meeting,
  oleh, olehPleased, read, reading, shop, vocabulary, wave, words as w, yours,
} from './sounds';
import '../../../../trail-post/lesson/art.css';
import '../../../../trail-post/lesson/learning.css';

const { Cue, Repeat, Command } = directions(commands);
const inline = (clip: Clip, text = clip.uk) => <Line clip={clip} text={text} help="known" />;
const today = 'АМТОУК';
const card = (upper: string) => letters.find(item => item.upper === upper)!;
function Pairs({ set = today }: { set?: string }) {
  return <span className="pairs">{[...set].map(upper => {
    const { word, sound, lower } = card(upper);
    return <Play clip={sound ?? word} key={upper} styleName="word"><span lang="uk">{upper} {lower}</span></Play>;
  })}</span>;
}
function Cards({ set }: { set: string }) {
  return <div className="cards letter-cards">{[...set].map(upper => <Card key={upper} letter={card(upper)} />)}</div>;
}
function Reader({ clips, model = false, pauses = false }: { clips: Clip[]; model?: boolean; pauses?: boolean }) {
  return <div className="reader">{clips.map((line, i) =>
    <Turn key={line.id} exchange={reading(line)} help={model ? 'first' : 'repeat'} continuation={i > 0} pause={pauses} />)}</div>;
}

function Greetings() {
  return <>
    <header id="hello">
      <div>
        <h1>1. <Line clip={w.hi} help="repeat" /> — Hi!</h1>
        <p>No reading yet. Listen to your friend and say hello back.</p>
        <p>Tap {inline(w.hi)} to hear it and see what it means. You can do this with Ukrainian words and phrases throughout the course.</p>
      </div>
      <Friends />
    </header>
    <div className="speak-pause">
      <Turn exchange={wave.lines[0]} first /><div className="pause"><Badge person={learner} first /> …</div>
    </div>
    <Attempt><Turn exchange={wave.lines[1]} /></Attempt>
    <p>{inline(w.hi)} is a greeting for friends. Hear the stronger second beat? The little mark above the vowel shows where the stress falls.</p>
    <section id="greet">
      <h2>{inline(w.hi)} · {inline(w.hello)}</h2>
      <div className="cards places"><Friends men /><Indoors shop /></div>
      <Command action="listen" />
      <Command action="repeat" />
      <Turn exchange={mates.lines[0]} first help="known" pause />
      <Turn exchange={{ ...shop.lines[1], line: { ...w.hello, id: shop.lines[1].line.id, en: 'Hello! A polite daytime greeting.' } }} first pause />
      <p>Use {inline(w.hello)} with someone you don't know. You can return either greeting with the same words.</p>
      <Cue action="listen" />
      <ol className="scenes">
        <li><Friends /><Conversation {...wave} /></li>
        <li><Friends men /><Conversation {...mates} introduce={[oleh]} /></li>
        <li><Indoors shop /><Conversation {...shop} introduce={[shop.lines[0].speaker]} /></li>
      </ol>
      <h3>{inline(w.hi)} / {inline(w.hello)}</h3>
      <p>Tap each option to hear it. Choose the greeting that fits, then say it aloud.</p>
      <Question number={1} prompt="It's evening. You meet a close friend." options={[w.hi, w.hello]} answer={0} byEar
        explanation="An informal greeting works in the evening, too." />
      <Question number={2} prompt="It's noon. You enter a bookshop and greet the bookseller." options={[w.hi, w.hello]} answer={1} byEar
        explanation="It's daytime and you're greeting a stranger." />
      <Question number={3} prompt="A friend calls you in the afternoon." options={[w.hello, w.hi]} answer={1} byEar
        explanation="You're talking to a friend." />
      <Question number={4} prompt="It's noon. You greet a pharmacist you've never met." options={[w.hello, w.hi]} answer={0} byEar
        explanation="Use the polite daytime greeting." />
    </section>
  </>;
}

function Names() {
  const practice = [martaAsk, meeting.lines[3], martaName, meeting.lines[4]];
  const repeat: Exchange[] = [martaAsk, meeting.lines[3], { speaker: marta, line: l.back }, meeting.lines[4]];
  return <section id="names">
    <h2><Line clip={l.askName} help="repeat" /> — What's your name?</h2>
    <p>Your friend and the man from the second picture are meeting for the first time at a class. Learn their conversation by ear.</p>
    <div className="beside">
      <figure><Indoors /></figure>
      <div><Repeat />
        {practice.map((item, i) => <Turn key={item.line.id} exchange={item} focus={item.speaker.label.uk}
          continuation={practice[i - 1]?.speaker === item.speaker} pause />)}
      </div>
    </div>
    <div className="beside">
    <figure className="names"><Indoors /><figcaption><Badge person={marta} /><Badge person={oleh} /></figcaption></figure>
    <div><Turn exchange={reading({ ...w.how, uk: 'Як', en: 'how.' })} />
    <Turn exchange={reading(l.askName)} help="repeat" continuation />
    <Turn exchange={reading(l.myName)} continuation /></div>
    </div>
    <p>Listen for {inline(w.how)} at the start of the question. {inline(w.you, 'Вас')} means “you” here. It's polite with one person and also works for several people. With a close friend, you'll learn a different form.</p>
    <h3><Badge person={marta} /> · <Badge person={oleh} /></h3>
    <Cue action="listen" />
    <p>This time, listen to the whole exchange. Notice how she asks his name after giving hers.</p>
    <div id="main-text"><Conversation {...meeting} split={{ index: 2, first: martaName.line, second: l.back }} /></div>
    <h3><Cue action="listen" heading /> · <Cue action="repeat" heading /></h3>
    {repeat.map((item, i) => <Turn key={item.line.id} exchange={item} help="repeat" continuation={repeat[i - 1]?.speaker === item.speaker} pause />)}
    <h3><Cue action="listen" heading /></h3>
    <p>Listen to each line. Tap the two possible replies to hear them. Choose what the other person would say next.</p>
    <Question number={1} heard={meeting.lines[0]} options={[meeting.lines[1].line, meeting.lines[3].line]} answer={0}
      reply={oleh} explanation="Return the greeting first." />
    <Question number={2} heard={martaAsk} options={[olehPleased, meeting.lines[3].line]} answer={1}
      reply={oleh} explanation="She asked for his name." />
    <Question number={3} heard={martaName} options={[olehPleased, yours.lines[2].line]} answer={0}
      reply={oleh} explanation="She's already told him her name." />
    <h3><Badge person={learner} /> — Your turn</h3>
    <p>Imagine you're meeting someone new. Ask their name aloud. Listen to their answer, say you're pleased to meet them and introduce yourself.</p>
    <div className="pause" data-ready="true"><Badge person={learner} /> …</div>
    <Speaking prompts={[introduce.lines[1]]} gaps={['…']} learner={learner} />
    <Attempt label="I’ve replied · Show the model"><Conversation {...introduce} show={[0, 1, 2]} /></Attempt>
    <p>Use your own name in place of {inline(w.marta)}. Did you start with {inline(w.how)}?</p>
  </section>;
}

function Parents() {
  return <>
    <section id="alphabet">
      <h2><Pairs /></h2>
      <p>Ukrainian has 33 letters. Today you'll learn the six in bold. The rest come in lessons 2–6.</p>
      <Alphabet letters={letters} />
      <p>Curious about another letter? Tap it for a preview. There's no need to learn it yet.</p>
      <figure className="cafe street"><div><Line clip={w.coffee} mark="ак" help="known" /> ☕</div></figure>
      <Turn exchange={reading(w.coffee)} />
      <p>You'll be able to read most of this sign by the end of today's lesson.</p>
      <p>Have a pen and some lined paper ready. Each card shows print and joined handwriting.</p>
    </section>
    <section id="mom">
      <h2><Pairs set="АМ" /> → {inline(w.mom)}</h2>
      <Cards set="АМ" />
      <figure><Garden hug /><figcaption>{inline(w.mom)}</figcaption></figure>
      <Repeat />
      <Reader clips={[w.a, w.mom]} pauses />
      <p className="build" lang="uk">м + а → {inline(w.ma)}</p>
      <p className="build" lang="uk">{inline(w.ma)} + {inline(w.ma)} → {inline(w.mom)}</p>
      <Reader clips={[l.blendMom]} />
      <p>Each vowel gives you one beat, or syllable. {inline(w.mom, 'Ма́ма')} has two. The first is stronger.</p>
      <p>{inline(w.mom)}　● ○</p>
      <p>Learn the stress with the word. Everyday Ukrainian usually leaves out the stress mark.</p>
      <Command action="read" />
      <Command action="write" />
      <h3><Cue action="write" heading />: <Pairs set="АМ" /></h3>
      <p>Watch the pen, trace each shape, then try it on paper.</p>
      <p><b lang="uk">А</b> — Up to a point, down to the line, then add the crossbar.</p>
      <p><b lang="uk">а</b> — Close the oval, come down its right side and curve out to the right.</p>
      <Writing upper="А" pair="ма" words={['ма', 'мама']} />
      <p><b lang="uk">М м</b> — Make two pointed peaks. The lowercase letter stays between the two middle lines.</p>
      <Writing upper="М" pair="ма" words={['ма', 'мама']} />
      <p>Now watch the line between the letters.</p>
      <div className="row blends"><Joined text="ма" /><Joined text="ма" /><Joined text="ма́ма" /></div>
      <Trace lines={['ма', 'мама']} />
      <p>Write {inline(w.mom)} without tracing. Leave out the stress mark.</p>
      <Attempt><Joined text="ма́ма" /></Attempt>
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
      <p>The last <b lang="uk">о</b> is unstressed, but you can still hear a clear, rounded <b lang="uk">о</b>.</p>
      <h3><Cue action="read" heading />: {inline(w.mom)} · {inline(w.dad)}</h3>
      <p>Read all four lines aloud before listening.</p>
      <div className="read" lang="uk"><p>ма　ма　ма́ма</p><p>та　то　та́то</p><p>ма́ма　та́то</p><p>та́то　ма́ма</p></div>
      <Attempt><Reader model clips={[l.blendMom, l.blendDad, l.parents, l.reverse]} /></Attempt>
      <p>Did you stress the first syllable in both words?</p>
      <p>{inline(w.mom)}　● ○　　{inline(w.dad)}　● ○</p>
      <h3><Cue action="write" heading />: <Pairs set="ТО" /></h3>
      <p><b lang="uk">Т</b> — Watch the three long strokes and the line across the top.</p>
      <p><b lang="uk">т</b> — Three downstrokes, two rounded arches.</p>
      <Writing upper="Т" pair="та" words={['та', 'то', 'тато']} />
      <div className="compare"><Joined text="м" peaks /><Joined text="т" peaks /><Joined text="м" peaks /><Joined text="т" peaks /></div>
      <div className="compare read" lang="uk">т <i>т</i> <Joined text="т" /></div>
      <p>Pointed <b lang="uk">м</b>, rounded <b lang="uk">т</b>. In books, italic <i lang="uk">т</i> can look like the handwritten letter.</p>
      <p><b lang="uk">О о</b> — Start near the top right. Go round to the left and close the oval.</p>
      <Writing upper="О" pair="то" words={['то', 'тато']} />
      <Joined text="а о а о" />
      <p className="read" lang="uk">та　то　та́то</p>
      <Trace lines={['та', 'то', 'тато']} />
      <p className="read" lang="uk">Та　Та</p>
      <Trace lines={['Та']} />
      <p>Write {inline(w.dad)} on paper, joining the letters.</p>
      <Attempt><Joined text="та́то" /></Attempt>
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
      <p><Pairs set="У" /> looks familiar, but don't guess its sound from its shape. Listen to the vowel on its own and then between the two <b lang="uk">т</b> letters.</p>
      <Repeat />
      <Reader clips={[w.a, w.o]} />
      <Reader clips={[w.u, w.here]} pauses />
      <figure><Tile subject="Here" /><figcaption>{inline(w.here)}</figcaption></figure>
      <p className="build">т + у + т → {inline(w.here)} — here</p>
      <Cards set="К" />
      <figure><Tile subject="Yes" /><figcaption>{inline(w.yes, 'Так!')}</figcaption></figure>
      <p className="build">т + а + к → {inline(w.yes)} — yes</p>
      <Repeat />
      <Reader clips={[{ ...w.here, uk: 'Тут.' }, { ...w.yes, uk: 'Так.' }, l.hereYes, l.yesHere]} pauses />
      <p>{inline(w.here)}　●　　{inline(w.yes)}　●</p>
      <p>One vowel, one syllable. Words with just one syllable don't need a stress mark.</p>
      <h3><Cue action="listen" heading />: {inline(w.a)} · {inline(w.o)} · {inline(w.u)}</h3>
      <p>Which vowel do you hear?</p>
      <SetWithKey count={3} model={<>
        <p>Replay the vowel, then listen for it in the word.</p>
        <Reader clips={[l.uHere, l.aYes, l.oDad]} />
      </>}>
        <Question number={1} heard={reading(w.u)} options={['а', 'о', 'у']} answer={2} example={w.here} />
        <Question number={2} heard={reading(w.a)} options={['у', 'о', 'а']} answer={2} example={w.yes} />
        <Question number={3} heard={reading(w.o)} options={['о', 'а', 'у']} answer={0} example={w.dad} />
      </SetWithKey>
      <h3><Cue action="write" heading />: <Pairs set="УК" /></h3>
      <p><b lang="uk">У у</b> — Watch how far the second stroke goes down. Lowercase <b lang="uk">у</b> has a loop below the line.</p>
      <Writing upper="У" pair="ут" words={['ту', 'ут', 'тут']} />
      <p><b lang="uk">К к</b> — Make the stem first. Add the upper branch, then the lower one. Lowercase <b lang="uk">к</b> is only as tall as <b lang="uk">а</b>.</p>
      <Writing upper="К" pair="ак" words={['ак', 'так']} />
      <Joined text="а к а к" />
      <p className="read" lang="uk">ту　ут　тут</p>
      <Trace lines={['ту', 'ут', 'тут']} />
      <p className="read" lang="uk">та　ак　так</p>
      <Trace lines={['та', 'ак', 'так']} />
      <p>Write {inline(w.here)} and {inline(w.yes)} without tracing.</p>
      <Attempt><div className="row"><Joined text="тут" /><Joined text="так" /></div></Attempt>
      <p>Does <b lang="uk">у</b> go below the line? Does <b lang="uk">к</b> stay inside it?</p>
    </section>
    <section id="build">
      <h2><Cue action="read" heading />: {inline(w.mom)} · {inline(w.dad)} · {inline(w.here)} · {inline(w.yes)}</h2>
      <p>Match each handwritten word to its picture.</p>
      <ol className="gallery">{pictures.map((picture, i) => <li key={i}>{picture}</li>)}</ol>
      <SetWithKey count={4} model={<Reader clips={[l.matched]} />}>
        {[w.dad, w.here, w.mom, w.yes].map((word, i) =>
          <Question key={word.id} number={i + 1} handwritten={<Joined text={word.uk} quiz />}
            solution={word} options={['1', '2', '3', '4']} answer={[3, 2, 1, 0][i]} />)}
      </SetWithKey>
      <h3><Pairs /></h3>
      <p>Build each word from the letters.</p>
      <SetWithKey count={4} model={<Reader clips={[l.built]} />}>
        <BuildWord number={1} prompt={<Tile subject="Mom" />} tiles="амма" answer={w.mom} />
        <BuildWord number={2} prompt={<Tile subject="Dad" />} tiles="отат" answer={w.dad} />
        <BuildWord number={3} prompt={<Tile subject="Here" />} tiles="тту" answer={w.here} />
        <BuildWord number={4} prompt={<Tile subject="Yes" />} tiles="кта" answer={w.yes} />
      </SetWithKey>
    </section>
  </>;
}

function Stress() {
  const pattern = [w.mom, w.dad, w.tomato, w.cocoa];
  return <section id="stress">
    <h2><Cue action="listen" heading />: {inline(w.mom)} · {inline(w.tomato)}</h2>
    <div className="tiles pictures">
      {(['Mom', 'Dad', 'Tomato', 'Cocoa'] as const).map((name, i) =>
        <figure key={name}><Tile subject={name} /><figcaption>{inline(pattern[i])}</figcaption></figure>)}
    </div>
    <p>{inline(w.tomato)} — tomato<br />{inline(w.cocoa)} — cocoa</p>
    <Reader clips={[l.parents, l.food]} />
    <p>Listen for the strongest beat. It isn't always the first one.</p>
    {pattern.map((word, i) => <div key={word.id} className="beat">{inline(word)} <span>{['● ○', '● ○', '○ ●', '○ ● ○'][i]}</span></div>)}
    <p>Remember your first greeting?</p>
    <div className="beat">{inline(w.hi)} <span>○ ●</span></div>
    <p>Tap it to hear that second beat again.</p>
    <Turn exchange={reading(w.hi)} help="known" />
    <p>You'll also hear another word for tomato. Just listen to it for now.</p>
    <Turn exchange={reading(w.secondTomato)} />
    <h3><Cue action="listen" heading /></h3>
    <p>Tap the stressed vowel in each word. The stress marks are hidden.</p>
    <SetWithKey count={4} model={<p>In {inline(w.cocoa)}, the last two vowels belong to separate beats. Listen again: {inline(w.cocoa)}.</p>}>
      <Question number={1} prompt="томат" solution={w.tomato} pattern="○ ●" heard={reading({ ...w.tomato, uk: 'Тома́т.' })} options={['о', 'а']} answer={1} />
      <Question number={2} prompt="мама" solution={w.mom} pattern="● ○" heard={reading({ ...w.mom, uk: 'Ма́ма.' })} options={['а₁', 'а₂']} answer={0} />
      <Question number={3} prompt="какао" solution={w.cocoa} pattern="○ ● ○" heard={reading({ ...w.cocoa, uk: 'Кака́о.' })} options={['а₁', 'а₂', 'о']} answer={1} />
      <Question number={4} prompt="тато" solution={w.dad} pattern="● ○" heard={reading({ ...w.dad, uk: 'Та́то.' })} options={['а', 'о']} answer={0} />
    </SetWithKey>
  </section>;
}

function Location() {
  return <section id="where">
    <h2><Line clip={l.momHere} help="repeat" /> — Mom is here.</h2>
    <figure><Garden siblings /><figcaption className="row">↑ {inline(w.here)}　↑ {inline(w.there)}</figcaption></figure>
    <p>{inline(w.here)} — here<br />{inline(w.there)} — there</p>
    <Cue action="listen" />
    <Reader model clips={[l.momHere, l.dadThere]} />
    <p>Notice what's missing: Ukrainian needs no word for <i>is</i> in sentences like these.</p>
    <figure><Garden poppy="near" /><figcaption>{inline(w.poppy)}</figcaption></figure>
    <Reader model clips={[{ ...w.poppy, uk: 'Мак.', en: 'A poppy.' }, l.poppyHere]} />
    <p>Ukrainian has no articles like <i>a</i> or <i>the</i>. The same word {inline(w.poppy)} works for both.</p>
    <p>{inline(w.poppy)}　●　　{inline(w.there)}　●</p>
    <h3><Line clip={l.askMom} help="repeat" /> — {inline(w.yes, 'Так!')}</h3>
    <p>The same words can become a question. Listen to the change in the voice.</p>
    <Repeat />
    <Reader clips={[l.momHere]} pauses />
    <Reader model clips={[l.askMom, l.yesMom]} pauses />
    <div className="beside">
      <figure><Garden siblings tree /></figure>
      <Conversation {...family} show={[2]} introduce={family.lines.slice(0, 2).map(item => item.speaker)} />
    </div>
    <h3><Cue action="read" heading />: {inline(w.here)} / {inline(w.there)}</h3>
    <p>Choose the sentence that matches each picture.</p>
    <SetWithKey count={4} model={<>
      <p>{inline(w.here, 'Тут')} is close to the speaker. {inline(w.there, 'Там')} points away from the speaker.</p>
      <Reader clips={[l.momPlaces, l.dadPlaces, l.poppyPlaces, l.reversePoppies]} />
    </>}>
      <div className="cards">
        <div><Garden /><Question number={1} options={[l.momHere, l.momThere]} answer={0} /></div>
        <div><Garden far="Mom" /><Question number={2} options={[l.dadThere, l.dadHere]} answer={1} /></div>
        <div><Garden poppy="near" /><Question number={3} options={[l.poppyThere, l.poppyHere]} answer={1} /></div>
        <div><Garden poppy="far" /><Question number={4} options={[l.poppyHere, l.poppyThere]} answer={1} /></div>
      </div>
    </SetWithKey>
    <h3><Cue action="listen" heading />: {inline(w.mom)} / {inline(w.dad)} · {inline(w.here)} / {inline(w.there)}</h3>
    <p>Choose the sentence you hear.</p>
    <SetWithKey count={4} model={<p>Replay the recording and listen for the word in bold.</p>}>
      <Question number={1} heard={reading(l.dadHere)} options={[l.momHere, l.dadHere]} answer={1} focus={w.dad.uk} />
      <Question number={2} heard={reading(l.momThere)} options={[l.momHere, l.momThere]} answer={1} focus={w.there.uk} />
      <Question number={3} heard={reading(l.askThere)} options={[l.askThere, read.lines[0].line]} answer={0} focus={w.there.uk} />
      <Question number={4} heard={reading(l.yesMom)} options={[read.lines[1].line, l.yesMom]} answer={1} focus={w.mom.uk} />
    </SetWithKey>
  </section>;
}

function Review() {
  return <section id="write">
    <h2><Cue action="read" heading /> · <Cue action="write" heading /></h2>
    <p>Six letters. A whole conversation you can read yourself.</p>
    <p>Read both parts aloud before listening. Who's here, and who's there?</p>
    <div className="read" lang="uk">{read.lines.map(({ line }) => <p key={line.id}>— {line.uk}</p>)}</div>
    <Attempt>
      <Conversation {...read} show={[2]} />
      <p><Line clip={l.summary} help="repeat" /> — Dad's here. Mom's there.</p>
      <p>Did your first line sound like a question?</p>
    </Attempt>
    <h3><Cue action="write" heading />: <Pairs /></h3>
    <div className="row blends"><Joined text="Ма" /><Joined text="Та" /></div>
    <Trace lines={['Ма', 'Та']} />
    <p>Write all six pairs in joined handwriting, without tracing.</p>
    <p className="read" lang="uk">А а　М м　Т т　О о　У у　К к</p>
    <p>Now write one sentence from each line. Leave out the stress marks.</p>
    <ol className="read" lang="uk"><li>Ма́ма тут. / Та́то тут.</li><li>Так, та́то тут. / Так, ма́ма тут.</li></ol>
    <p>Use <b lang="uk">ма́ма</b> in one sentence and <b lang="uk">та́то</b> in the other.</p>
    <Attempt>
      <div className="row">{[...today].map(upper => <Joined key={upper} text={upper + ' ' + upper.toLowerCase()} />)}</div>
      <ol>
        <li><Joined text={l.momHere.uk} /><Joined text={read.lines[1].line.uk} /></li>
        <li><Joined text={l.dadHere.uk} /><Joined text={l.yesMom.uk} /></li>
      </ol>
    </Attempt>
    <p>Check the joins within each word and the spaces between words. Find your <b lang="uk">к</b>, your closed <b lang="uk">о</b> and the loop below the line in <b lang="uk">у</b>.</p>
  </section>;
}

function YourTurn() {
  return <section id="speak">
    <h2>{inline(w.hello)} — Your turn</h2>
    <p>You're meeting someone for the first time. Speak when 🎙️ lights up. Try without looking back.</p>
    <ol><li>Return the greeting.</li><li>Give your name <b>and ask theirs</b>.</li><li>Say you're pleased to meet them.</li></ol>
    <Speaking prompts={[yours.lines[0], yours.lines[2], yours.lines[4]]} gaps={['…', '… …?', '…']} learner={learner} />
    <Attempt label="I’ve replied · Show the model">
      <Conversation {...yours} show={[0, 1, 2, 3, 4, 5]} />
      <p>You can also ask {inline(l.askName)} without {inline(w.and, 'А')}.</p>
      <p>Check your three turns:</p>
      <ul><li>{inline(w.hello)}</li><li><Line clip={l.check} help="repeat" /></li><li>{inline(l.pleased)}</li></ul>
      <p>Did you use your own name and ask a question?</p>
    </Attempt>
    <h3><Cue action="listen" heading /> · <Badge person={learner} /></h3>
    <p>One last greeting. This time it's your friend.</p>
    <Speaking prompts={[wave.lines[0]]} gaps={['…']} learner={learner} />
    <Attempt label="I’ve replied · Show the model">
      <Turn exchange={wave.lines[0]} />
      <Turn exchange={wave.lines[1]} />
    </Attempt>
    <p>You can now greet a friend, meet someone new and read a conversation in Ukrainian.</p>
  </section>;
}
const parts = {
  hello: 'Say hello', greet: 'Choose a greeting', names: 'Ask a name', alphabet: 'The alphabet',
  mom: 'Mom', dad: 'Dad', here: 'Here and yes', build: 'Build words', stress: 'Word stress',
  where: 'Here and there', write: 'Read and write', speak: 'Your turn',
};
export default function Trial({ files }: { files: AudioFiles }) {
  const [night, setNight] = useState(false);
  return <div data-trail-post="" data-theme={night ? 'dark' : 'light'} className="learning">
    <Speech files={files} words={vocabulary}>
      <main data-a1-lesson="1">
      <Progress lesson={1} parts={parts} night={night} toggle={() => setNight(!night)} />
      <article>
        <Greetings /><Names /><Parents /><LastLetters /><Stress /><Location /><Review /><YourTurn />
        <footer>
          <a href="#hello">↑ Back to the start</a>
          <p>Letter videos and recordings by <a href="https://www.ukrainianlessons.com/">Anna Ohoiko</a>.
            Additional recordings by Halia Raptova, Zhenia Muzyka and Tohaomg via Wikimedia Commons, and computer voices by Google Gemini.</p>
        </footer>
      </article>
      </main>
    </Speech>
  </div>;
}
