import { WordList } from './WordList';
import { useState } from 'react';
import { Progress } from '../../../../trail-post/lesson/Progress';
import { Badge, Conversation, Line, Play, Speaking, Speech, Timed, Turn, type AudioFiles, type Clip } from '../../../../trail-post/lesson/Speech';
import { Attempt, BuildWord, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { BlankPad, Joined, Trace } from '../../../../trail-post/lesson/LetterPractice';
import { Call, Figurehead, MapCard, Passing, Photo, Store, type Subject } from './ClubArt';
import {
  AccentCaption, AlbumQuestions, Cue, Dictation, HearLetter, LetterCard, Pen, Reader, ReadFirst, Repeat, Script, Sequence,
  Stresses, Table, printed, say,
} from './Practice';
import {
  again, andrii, bag, c, card, cashier, checkout, cities, farewell, join, learner, marta, meeting,
  oleh, olena, order, panorama, pins, point, roman, single, store, tram, vocabulary, welcome, well, yeva, yourMap,
} from './sounds';
import '../../../../trail-post/lesson/art.css';
import '../../../../trail-post/lesson/learning.css';
import './club.css';

function Names() {
  return <>
    <header>
      <div>
        <h1>5. {say(c.request)}</h1>
        <p>Six new letters will bring you to <b>30 out of 33</b>. You’ll write expressions you already know by ear, ask someone to repeat something and tell people where you live.</p>
        <p>Have a pen, lined paper and headphones ready. Allow about <b>55–60 minutes</b>, including the videos. There’s a good stopping point after <b>Ї ї</b> if you’d prefer two shorter sessions.</p>
        <p>🎙️ marks your turn to speak.</p>
      </div>
      <Call pair={['Marta','Roman']} tram />
    </header>
    <section id="names">
      <h2>1. {say(c.ask)}</h2>
      <p>The host and the new club member are meeting for the first time. They speak politely. A passing tram makes it hard to hear.</p>
      <Cue action="listen" />
      <p>Which name does the host need to hear again?</p>
      <Timed clip={tram.take} label="Play the conversation" parts={tram.lines.map(({ speaker, start }) =>
        ({ start: start ?? 0, content: speaker.portrait }))} />
      <SetWithKey count={1} model={<>
        <Conversation {...tram} introduce={[marta, roman]} show={[2]} />
        <p>{say(c.request)} — Please say that again.</p>
        <p>You know the last line by ear. You’ll learn to read it shortly.</p>
      </>}>
        <Question number={1} options={[c.oleh, c.roman, c.andrii]} answer={1} byEar />
      </SetWithKey>
      <h3>{say(c.repeat)}</h3>
      <Reader clips={[c.repeat, c.request]} />
      <p>{say(c.repeat)} — Say that again!</p>
      <p>Use this request with someone you address politely or with several people. Adding {say(c.please)} makes the request more courteous.</p>
      <Table rows={[
        [<>{say(c.thanks)} — {say(c.welcome)}</>, 'Thank you! — You’re welcome!'],
        [say(c.request), 'Please say that again.'],
      ]} />
      <p>{say(c.toRepeat)} — to repeat.</p>
      <p>Stress the third syllable in both. Listen for <b>и → і</b>.</p>
      <Repeat />
      <Reader pause clips={[c.toRepeat, c.repeat, c.request]} />
      <h3>🎙️ Your turn</h3>
      <p>You’re at another club meeting. You miss the speaker’s name.</p>
      <ol><li>Greet him and ask him to repeat it.</li><li>Thank him when you hear it again.</li></ol>
      <Speaking prompts={[again.lines[0],again.lines[2]]} learner={learner} gaps={['…','…']} />
      <Attempt>
        <Conversation {...again} introduce={[andrii, learner]} show={[0,1,2,3]} />
        <p>Did you ask to hear the name again before thanking him?</p>
      </Attempt>
    </section>
  </>;
}

function Thanks() {
  return <section id="yu">
    <h2>2. {say(c.yu, 'Ю ю')} · {say(c.thanks)}</h2>
    <LetterCard upper="Ю" word={c.thanks} sound={c.yu}><Passing /></LetterCard>
    <div className="beside">
      <Call pair={['Marta','Roman']} card={c.roman.uk} />
      <Conversation {...card} />
    </div>
    <p>Now you can read both lines.</p>
    <h3>{say(c.yulia,'Ю́ля')} · {say(c.thanks,'Дя́кую')} · {say(c.menu,'меню́')}</h3>
    <div className="photos">
      <figure><Photo item="yulia" />{say(c.yulia,'Ю́ля')} (Yulia)</figure>
      <figure><Passing /></figure>
      <figure><Photo item="menu" />{say(c.menu,'меню́')}</figure>
    </div>
    <Cue action="listen" />
    <Reader clips={[c.yulia, c.thanks, c.menu]} />
    <p>{say(c.menu,'меню́')} — menu.</p>
    <Table heads={['','What you hear']} rows={[
      [<Line clip={c.yulia} text="Ю́ля" mark="ю" help="known" />, 'й + у at the beginning'],
      [<Line clip={c.thanks} text="Дя́кую" mark="ю" help="known" />, 'й + у after a vowel'],
      [<Line clip={c.menu} text="меню́" mark="ю" help="known" />, 'a soft н followed by у'],
    ]} />
    <p>In {say(c.menu,'меню́')}, there’s no separate й sound between н and у.</p>
    <Cue action="repeat" />
    <Reader pause clips={[c.yulia,c.menu,c.thanks,c.welcome]} />
    <h3>{say(c.drill)} / {say(c.repeat)}</h3>
    <Reader clips={[c.drill, c.repeat, c.request]} />
    <p>You can now read the familiar instruction <Cue action="repeat" /></p>
    <p>Notice the order in {say(c.drill,'Повто́р-ю-й-те')}: the written <b>й</b> comes <em>after</em> ю.</p>
    <Table rows={[
      [<Cue action="repeat" />, 'The instruction during pronunciation practice.'],
      [say(c.repeat), 'Your request when you missed something.'],
    ]} />
    <h3>Print and pen</h3>
    <div className="compare">{['о','ю','і'].map((text,i) => <div key={i}>{i+1}.<Joined quiz text={text} /></div>)}</div>
    <Question number={1} prompt="Which handwritten letter is ю?" options={['①','②','③']} answer={1} explanation="ю. Look for a stem joined to an oval." />
    <details className="exercise">
      <summary>✍️ Ю ю</summary>
      <ol><li>Draw the slanting stem.</li><li>Add a short bridge halfway up.</li><li>Draw the oval on the right, touching the bridge.</li></ol>
      <p>Leave enough room for the oval.</p>
      <Cue action="write" />
      <p>Trace the first example. Write the next one yourself.</p>
      <Pen upper="Ю" compare="о ю і ю" joins={['ую','рю','юй','ню']} words={['меню́','Дя́кую!','Будь ла́ска!']} highlight="ую" />
      <Reader clips={[c.yuPractice]} />
    </details>
    <details className="exercise">
      <summary>Which expression fits?</summary>
      <p>Choose your reply. Say it aloud before checking.</p>
      <div className="cards">
        <SetWithKey count={4} model={<Reader clips={[c.request,c.thanks,c.welcome,c.drill]} />}>
          <Question number={1} prompt="You didn’t catch a stranger’s name." options={[c.thanks,c.request,c.welcome]} answer={1} />
          <Question number={2} prompt="Someone passes you the bread." options={[c.thanks,c.hello,c.drill]} answer={0} />
          <Question number={3} prompt="Someone thanks you." options={[c.repeat,c.ask,c.welcome]} answer={2} />
          <Question number={4} prompt="You hear an instruction during pronunciation practice. Which one asks you to repeat after the recording?" options={[c.welcome,c.drill,c.thanks]} answer={1} />
        </SetWithKey>
      </div>
    </details>
  </section>;
}

function Friends() {
  return <section id="ch">
    <h2>3. Ч ч · {say(c.goodbye)}</h2>
    <LetterCard upper="Ч" word={c.man}><Photo item="man" /></LetterCard>
    <Repeat />
    <Reader pause clips={[c.man,c.isMan,c.read,c.goodbye]} />
    <p>Listen for the same firm consonant in {say(c.man)} and {say(c.goodbye,'поба́чення')}.</p>
    <p>You can now read <Cue action="read" /></p>
    <h3>{say(c.friendsTitle)}</h3>
    <div className="photos"><Photo item="outside" /><Store /></div>
    <Reader clips={[c.twoMen,c.friendship]} />
    <p>In {say(c.isFriend)}, the dash separates the name from what we say about him. There’s no word for <em>is</em> here.</p>
    <h3><Cue action="read" /></h3>
    <p>Read the friends’ conversation aloud. Then listen to check.</p>
    <ReadFirst lines={store.lines} introduce={oleh} />
    <Attempt><Conversation {...store} introduce={[oleh]} show={[0,1,2,3,4,5,6]} /></Attempt>
    <p>Did your questions sound different from the answers?</p>
    <div className="beside">
      <Store checkout />
      <div><p>{say(c.cashier)} — female cashier.</p>
        <Conversation {...checkout} introduce={[cashier]} /></div>
    </div>
    <p>Notice the space after {say(c.goodbye,'До')} and the two <b>н</b> letters in {say(c.goodbye,'поба́чення')}.</p>
    <details className="exercise">
      <summary>✍️ Ч ч</summary>
      <p>Start with a short downstroke. Curve right <b>above</b> the baseline, rise, then make the full downstroke and turn right.</p>
      <p>In <b>и</b>, both downstrokes reach the baseline. In <b>ч</b>, only the second does.</p>
      <Cue action="write" />
      <Pen upper="Ч" compare="ч и" joins={['чо','ач','че','ння','чення']} words={['чолові́к','До поба́чення!']} />
      <Reader clips={[c.chPractice]} />
    </details>
    <details className="exercise">
      <summary>Put the conversation in order</summary>
      <div className="beside">
        <Call pair={['Andrii','Olena']} />
        <div><Cue action="read" /><p>Arrange all six lines, greeting first. Olena repeats just her name.</p></div>
      </div>
      <Sequence lines={[c.request,c.thanks,order.lines[0].line,c.goodbye,order.lines[1].line,order.lines[3].line]}>
        <Conversation {...order} introduce={[olena]} show={[0,1,2,3,4]} />
        <div className="beside"><Call pair={['Andrii','Olena']} wave /><Turn exchange={single.andriiBye} /></div>
        <p>The first time, she introduces herself. The second time, she repeats just her name.</p>
      </Sequence>
    </details>
  </section>;
}

function Yeva() {
  return <section id="ye">
    <h2>4. {say(c.ye, 'Є є')} · {say(c.yeva,'Є́ва')}</h2>
    <LetterCard upper="Є" word={printed(c.yeva)} sound={c.ye}>
      <div className="photos">
        <figure><Photo item="yeva" />{say(c.yeva,'Є́ва')} (Yeva)</figure>
        <figure><Photo item="blue" />{say(c.blue,'си́нє')}</figure>
      </div>
    </LetterCard>
    <Cue action="listen" />
    <Reader clips={[printed(c.e,"Е."),printed(c.ye,"Є."),c.meetYeva,c.nice,c.blue]} />
    <p>{say(c.nice,'приє́мно')} — pleasant, nice.<br />{say(c.blue,'си́нє')} — blue.</p>
    <p>The pattern is like {say(c.yu,'ю')}.</p>
    <Table heads={['','What you hear']} rows={[
      [<Line clip={c.yeva} text="Є́ва" mark="є" help="known" />, 'й + е at the beginning'],
      [<Line clip={c.nice} text="приє́мно" mark="є" help="known" />, 'й + е after a vowel'],
      [<Line clip={c.blue} text="си́нє" mark="є" help="known" />, 'a soft н followed by е'],
    ]} />
    <p>Compare {say(c.e)} and {say(c.ye,'є')}. Listen for the brief й sound at the beginning of {say(c.yeva,'Є́ва')}.</p>
    <Cue action="repeat" />
    <Reader pause clips={[c.yeva,c.nice,c.blue]} />
    <p>You don’t need to memorize the colour word. Listen to its ending.</p>
    <details className="exercise">
      <summary>✍️ Є є</summary>
      <p>Curve left and down, make the short middle stroke, then round the lower part and exit to the right.</p>
      <p>Keep <b>є</b> open on the right.</p>
      <Cue action="write" />
      <Pen upper="Є" joins={['Єв','иє','єм']} words={['Є́ва','приє́мно']} compare="с є  с є" />
      <Reader clips={[c.yePractice]} />
    </details>
  </section>;
}

function Maps() {
  const sounds: [Clip,string,string,number,string?][] = [
    [printed(c.thanks,'Дя́кую'),'ю','у',1], [printed(c.menu),'ю','у',0,'у, with a soft н before it'],
    [printed(c.nice),'є','е',1], [printed(c.blue),'є','е',0,'е, with a soft н before it'],
    [printed(c.ukraine),'ї','і',1],
  ];
  return <section id="yi">
    <h2>5. {say(c.yi,'Ї ї')} · {say(c.ukraine,'Украї́на')}</h2>
    <LetterCard upper="Ї" word={printed(c.ukraine)} sound={c.yi}>
      <div className="photos">
        <figure><MapCard city="europe" />{say(c.ukraine,'Украї́на')}</figure>
        <figure><MapCard city="kyiv" />{say(c.ukraine,'Украї́на')}, {say(c.kyiv,'Ки́їв')}</figure>
      </div>
    </LetterCard>
    <p>{say(c.kyiv,'Ки́їв')} — Kyiv, the capital of Ukraine.</p>
    <Repeat />
    <Reader pause clips={[printed(c.vowelI,"І."),printed(c.yi,"Ї."),c.ukraine,c.isUkraine,c.showKyiv]} />
    <p><b>Ї always represents two sounds: й + і.</b> Together they form just one syllable.</p>
    <p>{say(c.ukraine,'Украї́на')} has four syllables. {say(c.kyiv,'Ки́їв')} has two.</p>
    <Reader pause clips={[c.ukraineParts,c.kyivParts]} />
    <h3>Ї at the beginning</h3>
    <div className="beside">
      <figure className="example"><Photo item="food" /></figure>
      <div>
        <Cue action="listen" />
        <div className="row">{[c.showFood,c.breadFood].map((clip,i) =>
          <Play key={clip.id} clip={clip} hidden styleName="listen" label={'Listen ' + (i+1)} />)}</div>
        <p>Listen to the beginning of the word for <em>food</em>. You’ll learn its remaining unfamiliar letter later today.</p>
        <div className="row">{[c.foodCountry,c.countryFood].map((clip,i) =>
          <Play key={clip.id} clip={clip} hidden styleName="listen" label={'Listen to pair ' + (i+1)} />)}</div>
        <p>The same <b>й + і</b> comes at the beginning of one word and after a vowel in the other.</p>
      </div>
    </div>
    <details className="exercise">
      <summary>✍️ Ї ї</summary>
      <p>Draw the <b>І</b> or <b>і</b> shape without dots. Finish the joined strokes, lift your pen and add <b>two dots</b>.</p>
      <Cue action="write" />
      <div className="compare"><Joined text="І Ї" /><Joined text="і ї" /></div>
      <Pen upper="Ї" joins={['аї','їна','иїв','аїн']} words={['Украї́на','Ки́їв']} />
      <p>The dots belong to the letter. The accent is just a reading aid.</p>
    </details>
    <h3>{say(c.where)} {say(c.kyiv,'Ки́їв?')}</h3>
    <div className="beside map-talk">
      <MapCard host="Yeva" city="kyiv" />
      <div><Cue action="listen" /><Conversation {...point} introduce={[yeva]} /></div>
    </div>
    <h3>🎙️ Your turn</h3>
    <p>Answer the host’s questions. Point to the city as you speak.</p>
    <div className="beside map-turn">
      <MapCard city="prompt" />
      <Speaking prompts={[yourMap.lines[0],yourMap.lines[2]]} learner={learner} gaps={['…','…']} />
    </div>
    <Attempt>
      <Conversation {...yourMap} show={[0,1,2,3]} />
      <p>Did you stress <b>ї</b> in {say(c.ukraine,'Украї́на')} and <b>и</b> in {say(c.kyiv,'Ки́їв')}?</p>
    </Attempt>
    <h3>{say(c.yu)}, {say(c.ye)} {say(c.or)} {say(c.yi)}?</h3>
    <p>{say(c.or)} — or.</p>
    <Cue action="listen" />
    <p>Choose the letter you hear in each word.</p>
    <HearLetter clips={[c.ukraine,c.yeva,c.thanks,c.kyiv,c.menu,c.nice]} letters="ЮЄЇ" answers={[2,1,0,2,0,1]} />
    <details className="exercise">
      <summary>One sound or two?</summary>
      <Cue action="read" />
      <p>Choose what the highlighted letter represents.</p>
      <div className="cards">
        <SetWithKey count={5} model={<Reader clips={[c.thanksMenu,c.niceBlue,c.countryCapital]} />}>
          {sounds.map(([clip,letter,vowel,answer,explanation],i) =>
            <Question key={clip.id} number={i+1} prompt={<span lang="uk">{clip.uk.split(/(?=\p{Script=Cyrillic})/u)
              .map((bit,j) => bit.toLowerCase().startsWith(letter) ? <mark key={j}>{bit}</mark> : bit)}</span>}
              options={[vowel, 'й + ' + vowel]} answer={answer} example={clip} explanation={explanation} />)}
        </SetWithKey>
      </div>
    </details>
    <p>After a consonant, <b>ю</b> and <b>є</b> can mark its softness. <b>Ї</b> always keeps both sounds.</p>
    <div className="note"><p><b>28 out of 33 letters!</b></p> <p>This is a good place to rest your writing hand. Two letters remain in today’s lesson.</p></div>
  </section>;
}

function Photos({ items, numbered = false }: { items: Subject[]; numbered?: boolean }) {
  return <div className="photos">{items.map((item,i) => <figure key={item}>
    <Photo item={item} />{numbered && <b>{i+1}</b>}
  </figure>)}</div>;
}

function School() {
  const commands = [c.write, c.drill, c.listen, c.read];
  return <section id="sh">
    <h2>6. Ш ш · {say(c.school)}</h2>
    <LetterCard upper="Ш" word={c.school}><Photo item="school" /></LetterCard>
    <div className="photos">{(['school','shop','village'] as const).map(item =>
      <figure key={item}><Photo item={item} />{say(c[item])}</figure>)}</div>
    <Cue action="listen" />
    <Reader clips={[c.showSchool,c.showShop,c.showVillage]} />
    <p>Remember {say(c.village)}? It means <em>village</em>.</p>
    <h3>{say(c.whereSchool)}</h3>
    <div className="beside village">
      <figure><Photo item="village" /></figure>
      <Conversation {...panorama} />
    </div>
    <Cue action="repeat" />
    <Reader pause clips={[c.school,c.whereSchool,c.schoolHere,c.write]} />
    <p>In {say(c.school)}, go straight from <b>ш</b> to <b>к</b> without adding a vowel.</p>
    <p>You can now read <Cue action="write" /></p>
    <details className="exercise">
      <summary>✍️ Ш ш</summary>
      <p>Make three evenly spaced downstrokes. Turn at the bottom of each one. Rise to the top again between strokes.</p>
      <p>Check the curves: <b>ш</b> curves at the bottom; handwritten <b>т</b> has arches at the top.</p>
      <Cue action="write" />
      <Pen upper="Ш" compare="и ш  т ш" joins={['шк','иш','ші','иші']} words={['шко́ла','Пиші́ть.']} />
      <Reader clips={[c.shPractice]} />
    </details>
    <details className="exercise">
      <summary>Four instructions you can now read</summary>
      <p>Match each instruction to its symbol. Try without audio.</p>
      <div className="cards symbols">
        <SetWithKey count={4} model={<Reader clips={commands} help="first" />}>
          {commands.map((clip,i) => <Question key={clip.id} number={i+1} prompt={<span lang="uk">{clip.uk}</span>}
            options={['🎧','📖','✍️','🔁']} answer={[2,3,0,1][i]} example={clip} />)}
        </SetWithKey>
      </div>
    </details>
  </section>;
}

function Magazine() {
  const [focus, setFocus] = useState(0);
  return <section id="zh">
    <h2>7. Ж ж · {say(c.woman)}</h2>
    <LetterCard upper="Ж" word={c.woman}><Photo item="woman" /></LetterCard>
    <figure className="example">
      <Photo item="pair" />
      <div className="row people-labels">{say(c.woman)} {say(c.man)} {say(c.school)}</div>
    </figure>
    <Repeat />
    <Reader pause clips={[c.woman,c.man,c.twoPeople,c.couple]} />
    <h3>Ж {say(c.or)} Ш?</h3>
    <p>Remember the pairs <b>Б — П</b>, <b>З — С</b>, <b>Г — Х</b>, <b>Д — Т</b>?</p>
    <p>Here’s another pair: <b>Ж — Ш</b>. The first is voiced; the second is voiceless.</p>
    <p>Two extra words will help you hear the difference. You don’t need to memorize them.</p>
    <div className="photos">
      <figure><Photo item="embers" />{say(c.embers)} — <em>glowing embers</em></figure>
      <figure><Photo item="layer" />{say(c.layer)} — <em>a layer</em></figure>
    </div>
    <Cue action="listen" />
    <Reader clips={[c.embersLayer,c.layerEmbers,c.womanSchool,c.schoolWoman]} />
    <Cue action="repeat" />
    <Reader pause clips={[c.embersLayer,c.layerEmbers,c.contrast]} />
    <h3>Ж, Ш {say(c.or)} Ч?</h3>
    <Cue action="listen" />
    <p>Choose the first letter of each word.</p>
    <HearLetter clips={[c.layer,c.man,c.embers,c.woman,c.school,c.read]} letters="ЖШЧ" answers={[1,2,0,0,1,2]} />
    <p>If you confused 1 and 3, play them together once more. Only the first sound changes.</p>
    <details className="exercise">
      <summary>✍️ Ж ж</summary>
      <p>Think of three parts:</p>
      <ol><li>A curve opening to the left.</li><li>A slanting stem through the middle.</li><li>A curve opening to the right.</li></ol>
      <p>Join the sides to the middle at half height. Leave space for both curves.</p>
      <Cue action="write" />
      <Pen upper="Ж" joins={['жі','жи','уж','же','їж','уже']} words={['жі́нка']} />
      <Reader clips={[printed(c.woman,'жі́нка.')]} />
    </details>
    <h3>{say(c.foodTitle)}</h3>
    <div className="photos">
      <figure><Photo item="cover" />↑ {say(c.food)}</figure>
      <figure><Photo item="magazine" />↑ {say(c.magazine)}</figure>
    </div>
    <p>The club is choosing a cover photograph for its magazine. Here {say(c.conjunction)} means <em>and</em>.</p>
    <Cue action="listen" />
    <Reader clips={[c.foodCaption,c.magazineCaption,c.breadFood]} />
    <p>{say(c.food)} — food.<br />{say(c.magazine)} — magazine.</p>
    <p>Now you can read the word you heard earlier.</p>
    <Reader clips={[c.foodCountry,c.countryFood]} />
    <Table rows={[
      [<Line clip={c.food} mark="ї" help="known" />, 'й + і at the beginning'],
      [<Line clip={printed(c.ukraine)} mark="ї" help="known" />, 'й + і after a vowel'],
      [<Line clip={printed(c.kyiv)} mark="ї" help="known" />, 'й + і after a vowel'],
    ]} />
    <details className="exercise">
      <summary>The magazine needs captions</summary>
      <div className="album"><Photos numbered items={['magazine','village','woman','plate','man','school']} /></div>
      <Cue action="read" />
      <p>Choose captions for the first two photographs and the food photograph. Then put the letters in order for the other three.</p>
      <div className="cards">
        <SetWithKey count={6} model={<>
          <div className="note">
            {[[c.woman,c.isWoman],[c.man,c.isMan],[c.school,c.isSchool]].map(([word,line],i) =>
              <p key={word.id}>{[3,5,6][i]}. {say(word)} — {say(line)}</p>)}
          </div>
          <Reader clips={[c.captionsOne,c.captionsTwo]} />
        </>}>
          <Question number={1} options={[c.isFood,c.isMagazine,c.isBread]} answer={1} />
          <Question number={2} options={[c.isVillage,c.isSchool,c.isShop]} answer={0} />
          <BuildWord number={3} prompt={<Photo item="woman" />} tiles="нажкі" answer={c.woman} />
          <Question number={4} options={[c.isBread,c.isJuice,c.isFood]} answer={2} />
          <BuildWord number={5} prompt={<Photo item="man" />} tiles="воічкло" answer={c.man} />
          <BuildWord number={6} prompt={<Photo item="school" />} tiles="акшло" answer={c.school} />
        </SetWithKey>
      </div>
      <p>{say(c.food)} means food in general. {say(c.bread)} is one particular food: bread.</p>
    </details>
    <h3>🎙️ The cover photograph</h3>
    <div className="covers" data-focus={focus}><Photos items={['her','him']} /></div>
    <p>Name each person, then identify the building in a sentence beginning with {say(c.this)}.</p>
    <div className="row">{[0,1,2].map(i => <button type="button" key={i} aria-pressed={i===focus}
      onClick={() => setFocus(i)}>{i+1}. 🎙️ …</button>)}</div>
    <Attempt>
      {[single.coverWoman,single.coverMan,single.coverSchool].map(item =>
        <Turn key={item.line.id} exchange={item} />)}
      <p>Check the first consonants: <b>ж</b>, <b>ч</b>, <b>ш</b>.</p>
    </Attempt>
  </section>;
}

function Polite() {
  return <section id="pleased">
    <h2>8. {say(c.pleased)}</h2>
    <p>All the letters in this familiar expression are yours now.</p>
    <div className="beside">
      <Call pair={['Marta','Olena']} />
      <div>
        <Cue action="read" />
        <p>Try the conversation before playing the recording.</p>
        <ReadFirst lines={welcome.lines} />
      </div>
    </div>
    <Attempt>
      <Conversation {...welcome} show={[0,1,2,3]} />
      <p>Check the stress: {say(c.pleased)}</p>
    </Attempt>
    <h3>{say(c.very,'Ду́же')}</h3>
    <p>{say(c.pleased)} — Very nice to meet you!</p>
    <p>{say(c.very)} means <em>very</em> or <em>very much</em>. For now, use it before {say(c.fine,'до́бре')}, {say(c.thanks,'дя́кую')} or {say(c.nice,'приє́мно')}.</p>
    <Cue action="listen" />
    <Reader clips={[c.goodPair,c.thanksPair,c.pleased]} />
    <Table rows={[[say(c.fine),'Good!'],[say(c.veryGood),'Very good!'],[say(c.thanks),'Thank you!'],[say(c.manyThanks),'Thank you very much!']]} />
    <Cue action="repeat" />
    <Reader pause clips={[c.veryGood,c.manyThanks,c.pleased]} />
    <h3>🎙️ Your turn</h3>
    <p>Use {say(c.very)} in three different replies. Start each situation separately.</p>
    <p><b>1.</b> A friend asks how you are. You’re doing very well.</p>
    <Speaking prompts={[well.lines[0]]} gaps={['…']} learner={learner} />
    <p><b>2.</b> A stranger returns your missing bag. Thank her warmly.</p>
    <div className="beside">
      <figure className="example"><Passing bag /></figure>
      <div><Speaking prompts={[bag.lines[0]]} gaps={['…']} learner={learner} />
        <p>Here {say(bag.lines[0].line)} accompanies the gesture of handing something over: <em>Here you are!</em></p></div>
    </div>
    <p><b>3.</b> You meet a new member of the club.</p>
    <Speaking prompts={[join.lines[0]]} gaps={['…']} learner={learner} />
    <Attempt>
      {[well,bag,join].map(({ take,lines },i) => <div key={take.id} className="row">
        <b>{i+1}.</b><Play clip={take} styleName="listen" label={'Play conversation ' + (i+1)} />
        <Turn exchange={lines[1]} />
      </div>)}
      <p>Did you stress the first vowel of {say(c.very)} and use a different expression each time?</p>
    </Attempt>
    <h3><Cue action="write" /></h3>
    <Trace lines={['уже','иєм',c.manyThanks.uk]} />
    <div className="row"><Script text={c.manyThanks.uk} highlight="уже" /><Script text={c.pleased.uk} highlight="иєм" /></div>
    <BlankPad />
  </section>;
}

const inOdesa = printed(c.inOdesa,'в Оде́сі');
function Cities() {
  const kyiv = printed(c.kyiv);
  return <section id="cities">
    <h2>9. {say(c.liveKyiv)}</h2>
    <div className="photos">
      <figure><MapCard host="Roman" city="kyiv" />{say(kyiv)}</figure>
      <figure><MapCard host="Olena" city="odesa" />{say(c.odesa)}</figure>
    </div>
    <p>The club members are putting pins on the map for the cities where they live.</p>
    <Cue action="listen" />
    <div id="main-text"><Conversation {...pins} show={[0,1]} /></div>
    <p>{say(c.liveKyiv)} — I live in Kyiv.<br />{say(c.liveOdesa)} — I live in Odesa.</p>
    <Reader clips={[c.live,c.living,c.liveKyiv]} />
    <Table rows={[[say(c.live),'to live'],[say(c.iLive),'I live'],[say(c.preposition),'in'],
      [say(c.inKyiv),'in Kyiv'],[say(inOdesa),'in Odesa']]} />
    <p>The stress moves: {say(c.live)} → {say(c.living)}.</p>
    <p>The city name changes too. Learn the whole place expression for now.</p>
    <Table heads={['On the map','What you say']} rows={[
      [say(kyiv), say(c.liveKyiv)], [say(c.odesa),say(c.liveOdesa)],
    ]} />
    <p>Look closely: {say(kyiv)} → {say(c.kyievi)}.</p>
    <p>The <b>ї</b> changes to <b>є</b>, and <b>і</b> appears at the end. The stress stays on <b>и</b>.</p>
    <p>For now, practise with these two cities. You’ll learn how to use your own city’s name later in the course.</p>
    <h3><Cue action="listen" /> <Cue action="repeat" /></h3>
    <p>Write {say(c.preposition)} as a separate word. In {say(c.livingKyiv)}, listen for a very short sound close to {say(c.u)}. It doesn’t add a syllable.</p>
    <Reader pause clips={[c.live,c.living,c.livingKyiv,c.liveKyiv,c.inOdesa,c.liveOdesa]} />
    <h3>{say(kyiv)} {say(c.or)} {say(c.kyievi,'Ки́єві?')}</h3>
    <Cue action="read" />
    <p>Choose the city form that completes each sentence.</p>
    <SetWithKey count={4} model={<>
      <div className="cards">{[c.isKyiv,c.liveKyiv,c.liveOdesa,c.isOdesa].map((line,i) =>
        <div key={line.id}>{i+1}. <Line clip={line} /></div>)}</div>
      <Conversation {...cities} show={[0,1]} />
    </>}>
      <div className="city-pairs">
        <div><div className="city-photo"><Photo item="kyiv" /><Figurehead role="Roman" /></div><Question number={1} prompt="Це …" options={[kyiv,c.kyievi]} answer={0} /></div>
        <div><MapCard city="kyiv" host="Roman" /><Question number={2} prompt="Я живу́ в …" options={[c.kyievi,kyiv]} answer={0} /></div>
        <div><MapCard city="odesa" host="Olena" /><Question number={3} prompt="Я живу́ в …" options={[c.odesa,c.odesi]} answer={1} /></div>
        <div><div className="city-photo"><Photo item="odesa" /><Figurehead role="Olena" /></div><Question number={4} prompt="Це …" options={[c.odesi,c.odesa]} answer={1} /></div>
      </div>
    </SetWithKey>
    <h3>✍️ {say(kyiv)} → {say(c.inKyiv)}</h3>
    <Cue action="write" />
    <div className="row"><Script text="жи́ти" /><Script text="живу́" /></div>
    <div className="row"><Script text="Ки́їв" highlight="ї" /><Script text="в Ки́єві" highlight="є" /></div>
    <Trace lines={['живу','иєві','в','жити','Київ','в Києві']} />
    <Script text={c.liveKyiv.uk} highlight="в" />
    <BlankPad />
    <details className="exercise">
      <summary>Where does each person live?</summary>
      <Cue action="listen" />
      <p>Choose the place expression you hear.</p>
      <SetWithKey count={3} model={<div className="reader">
        {[single.andriiCity,single.martaCity,single.olehCity].map(({speaker},i) =>
          <div className="row" key={speaker.label.id}><Badge person={speaker} /> <Line clip={i ? c.liveKyiv : c.liveOdesa} /></div>)}
      </div>}>
        {[single.andriiCity,single.martaCity,single.olehCity].map((exchange,i) =>
          <Question key={exchange.line.id} number={i+1} heard={exchange} options={[c.inKyiv,inOdesa]} answer={i ? 0 : 1} />)}
      </SetWithKey>
    </details>
    <h3>🎙️ Your pin on the map</h3>
    <div className="beside">
      <figure className="example"><MapCard city="kyiv" host="Marta" />{say(kyiv)}</figure>
      <div>
        <p>Thank the host and tell the group where you live.</p>
        <Badge person={learner} /> …
        <Attempt>
          <Turn exchange={single.yourPin} />
          <p>You can also say {say(c.thanksCity)}</p>
          <p>Did you include {say(c.preposition)}?</p>
        </Attempt>
      </div>
    </div>
  </section>;
}

function Stress() {
  return <section id="stress">
    <h2>10. Find the stress</h2>
    <Cue action="listen" />
    <p>Select the stressed vowel. Then say each word or expression with the recording.</p>
    <Stresses />
    <h3>Listen to the pairs</h3>
    <Repeat />
    <Reader pause clips={[c.repeatPair,c.livePair]} />
    <p>The stress moves only in the second pair.</p>
    <details className="exercise">
      <summary>Words from the photographs</summary>
      <div className="album"><Photos items={['woman','man','school']} /><Photos items={['food','cover']} /></div>
      <Cue action="read" />
      <p>Read the captions aloud. Tap the stressed syllable as you read.</p>
      <div className="read" lang="uk">
        <AccentCaption text="жі́нка　чолові́к　шко́ла" />
        <AccentCaption text="ї́жа　журна́л" />
        <AccentCaption text="Дя́кую!　Ду́же дя́кую!" />
      </div>
      <Attempt>
        <Reader clips={[c.peopleSchool,c.foodMagazine,c.thanksPair]} help="first" />
        <p>Listen especially for the last syllable in {say(c.man)} and {say(c.magazine)}.</p>
      </Attempt>
    </details>
  </section>;
}

function Album() {
  const captions = [single.albumCity, single.albumFriend, single.albumSchool];
  return <section id="album">
    <h2>11. A handwritten photo album</h2>
    <Cue action="read" />
    <p>Read the handwritten captions. Choose the answers before playing the audio.</p>
    <div className="album">
      {(['kyiv','friends','buildings'] as const).map((item,i) => <div className="caption" key={item}>
        <Photo item={item} />
        <div>{captions[i].line.uk.match(/[^.,]+[.,]/g)?.map(part => <Script key={part} text={part.trim()} quiz />)}</div>
      </div>)}
    </div>
    <AlbumQuestions>
      <div>{captions.map((item,i) => <Turn key={item.line.id} exchange={item} pause={i<2} />)}</div>
      <p>Compare {say(c.school)} and {say(c.shop)} in print and handwriting. Did you recognize the handwritten <b>ш</b>?</p>
    </AlbumQuestions>
    <details className="exercise">
      <summary>One more page</summary>
      <Photos items={['bread','magazine','plate']} numbered />
      <Script text={single.albumMagazine.line.uk} quiz />
      <Script text={single.albumBread.line.uk} quiz />
      <p>Match each caption to a photograph.</p>
      <div className="cards">
        <SetWithKey count={2} model={<div><Turn exchange={single.albumMagazine} /><Turn exchange={single.albumBread} /></div>}>
          <Question number={1} options={['①','②','③']} answer={1} example={single.albumMagazine.line} />
          <Question number={2} options={['①','②','③']} answer={0} example={single.albumBread.line} />
        </SetWithKey>
      </div>
    </details>
  </section>;
}

function Notebook() {
  return <section id="notebook">
    <h2>12. From sound to handwriting</h2>
    <div className="row"><Cue action="listen" /><Cue action="write" /></div>
    <p>Write each line by hand without looking back. Play it again if you need to. You can leave out the stress marks.</p>
    <Dictation />
    <p>Check the two dots on <b>ї</b>, the middle stroke of <b>є</b>, and the three downstrokes in <b>ш</b>.</p>
    <p>Did you leave spaces on both sides of <b>в</b>?</p>
    <details className="exercise">
      <summary>Two useful words for your notebook</summary>
      <div className="photos">
        <figure><MapCard city="kyiv" /><em>to live</em></figure>
        <figure><Call pair={['Marta','Roman']} tram /><em>to repeat</em></figure>
      </div>
      <p>🎙️ Say the Ukrainian word for each card. Then give the expression you would actually use.</p>
      <ol><li><em>To live</em> → Tell someone you live in Kyiv.</li><li><em>To repeat</em> → Ask someone to repeat what they said.</li></ol>
      <Attempt>
        <Turn exchange={single.notebookLive} />
        <Turn exchange={single.notebookRepeat} />
        <p>Check that you changed {say(c.live)} to {say(c.living)} and {say(c.toRepeat)} to {say(c.repeat)}</p>
      </Attempt>
    </details>
    <details className="exercise">
      <summary>Now from memory</summary>
      <Cue action="write" />
      <p>Close the examples above. Write two short messages without listening to a recording.</p>
      <ol><li>Thank someone.</li><li>Say goodbye.</li></ol>
      <BlankPad />
      <Attempt>
        <div className="row">1. <Script text={c.thanks.uk} quiz /> / <Script text={c.manyThanks.uk} quiz /></div>
        <div className="row">2. <Script text={c.goodbye.uk} quiz /></div>
        <Reader clips={[c.thanksPair,c.goodbye]} help="first" />
        <p>Check the bridge in <b>ю</b>, the space after {say(c.goodbye,'До')} and both <b>н</b> letters in <b>поба́чення</b>.</p>
      </Attempt>
    </details>
  </section>;
}

// The learner chooses when the last answer is finished. Cue the change of scene at that gesture.
function endScene(event: React.ToggleEvent<HTMLDetailsElement>) {
  if (!event.currentTarget.open || !window.AudioContext) return;
  const audio = new AudioContext();
  const note = audio.createOscillator();
  const level = audio.createGain();
  level.gain.setValueAtTime(.08, audio.currentTime);
  level.gain.exponentialRampToValueAtTime(.001, audio.currentTime + .28);
  note.frequency.value = 660;
  note.connect(level).connect(audio.destination);
  note.onended = () => { void audio.close(); };
  note.start();
  note.stop(audio.currentTime + .3);
}

function Meeting() {
  const [city, choose] = useState<Clip>();
  const final = [c.thanks,c.pleased,c.liveKyiv,c.goodbye];
  return <section id="meeting">
    <h2>13. Your first club meeting</h2>
    <div className="beside">
      <Call pair={['Marta','Roman']} tram />
      <div>
        <p>You’re a new member. For this conversation, imagine you live in Kyiv.</p>
        <Cue action="listen" />
        <p>Speak whenever 🎙️ appears.</p>
      </div>
    </div>
    <ol><li>You miss the host’s name. Greet her and ask her to repeat it.</li><li>Thank her.</li><li>Introduce yourself. Say you’re pleased to meet her.</li><li>Tell the group where you live.</li><li>Respond to her thanks.</li><li>Say goodbye at the end of the meeting.</li></ol>
    <h3>The introduction</h3>
    <div className="beside introduction">
      <Speaking prompts={meeting.lines.filter(turn => turn.speaker === marta)} learner={learner} gaps={['…','…','…','…','…']} />
      <figure className="example"><MapCard city="both" host="Marta" /><mark>{say(c.kyiv,'Ки́їв')}</mark></figure>
    </div>
    <details className="exercise" onToggle={endScene}>
      <summary>At the end of the meeting</summary>
      <div className="photos"><Photo item="magazine" /><Call pair={['Marta','Roman']} wave /></div>
      <Speaking prompts={farewell.lines.slice(0,1)} learner={learner} gaps={['…']} />
      <Attempt>
        <Conversation {...meeting} show={meeting.lines.map((_,i) => i)} />
        <Call pair={['Marta','Roman']} wave />
        <Conversation {...farewell} show={[0,1]} />
        <p>You can also say {say(c.name)} or {say(c.manyThanks)}</p>
        <p>Could you ask for a repetition, thank the host and give your name and city without reading your lines?</p>
      </Attempt>
    </details>
    <h3>One last try</h3>
    <p>Choose a city and give a short introduction from memory. You can use your own name.</p>
    <div className="row">{[c.inKyiv,inOdesa].map(line => <Play key={line.id} clip={line} styleName="choice"
      current={city === line} onPress={() => choose(line)}><span lang="uk">{line.uk}</span></Play>)}</div>
    <div className="pause" data-ready={!!city}><Badge person={learner} /> …</div>
    <Attempt>
      <Turn exchange={single.lastKyiv} />
      <Turn exchange={single.lastOdesa} />
      <p>Check that you said {say(c.living)} rather than {say(c.live)} and included {say(c.preposition)} before the city.</p>
    </Attempt>
    <h3>30 out of 33 letters!</h3>
    <div className="read" lang="uk">Ю ю　Є є　Ї ї　Ч ч　Ш ш　Ж ж</div>
    <Cue action="read" />
    <p>Read these four lines aloud before playing the recording.</p>
    <div className="read">{final.map(line => <p key={line.id} lang="uk">{line.uk}</p>)}</div>
    <Attempt><Reader clips={final} help="first" /></Attempt>
    <p>Could you read all four lines without help?</p>
    <p>Only three letters of the Ukrainian alphabet remain.</p>
  </section>;
}

const parts = {
  names: 'Ask to repeat', yu: 'Ю', ch: 'Ч', ye: 'Є', yi: 'Ї', sh: 'Ш', zh: 'Ж',
  pleased: 'Meeting people', cities: 'Where you live', stress: 'Find the stress', album: 'Photo album',
  notebook: 'Handwriting', meeting: 'Club meeting', words: 'My words',
};
export default function Trial({ files, sources }: { files: AudioFiles; sources?: AudioFiles }) {
  const [night, setNight] = useState(false);
  return <div data-trail-post="" data-theme={night ? 'dark' : 'light'} className="learning club">
    <Speech files={files} sources={sources} words={vocabulary}>
      <main data-a1-lesson="5">
        <Progress lesson={5} parts={parts} night={night} toggle={() => setNight(!night)} />
        <article id="start">
          <Names /><Thanks /><Friends /><Yeva /><Maps /><School /><Magazine />
          <Polite /><Cities /><Stress /><Album /><Notebook /><Meeting />
          <WordList />
          <footer>
            <a href="#start">↑ Back to the start</a>
            <details>
              <summary>Recordings and videos</summary>
              <p>Letter videos and recordings by <a href="https://www.ukrainianlessons.com/">Anna Ohoiko</a>, © Ukrainian Lessons.
                <a href="https://www.ukrainianlessons.com/terms-and-conditions/"> Terms of use</a></p>
              <p>Halia Raptova, Zhenia Muzyka and Nicolas Vion recorded
                <a href="https://commons.wikimedia.org/wiki/File:Uk-журнал.ogg"> magazine</a>,
                <a href="https://commons.wikimedia.org/wiki/File:Uk-і.ogg"> і</a>,
                <a href="https://commons.wikimedia.org/wiki/File:Uk-Андрій.ogg"> Andrii</a> and
                <a href="https://commons.wikimedia.org/wiki/File:Uk-Олена.ogg"> Olena</a> for the Shtooka Project.
                Converted to MP3 from Wikimedia Commons under <a href="https://creativecommons.org/licenses/by/3.0/us/">CC BY 3.0 US</a>.</p>
              <p>Tohaomg recorded <a href="https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-Tohaomg-Київ.wav">Kyiv</a> and
                <a href="https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-Tohaomg-Марта.wav"> Marta</a> for Lingua Libre.
                Converted to MP3 from Wikimedia Commons under <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</p>
              <p>The computer-made voices are Achernar, Puck, Leda, Achird and Autonoe from
                <a href="https://ai.google.dev/gemini-api/docs/speech-generation"> Google Gemini</a>.</p>
            </details>
          </footer>
        </article>
      </main>
    </Speech>
  </div>;
}
