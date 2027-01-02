import { WordList } from './WordList';
import { useState } from 'react';
import { Opening, Part, Progress, Subheading } from '../../../../trail-post/lesson/Progress';
import { Badge, Conversation, Line, Play, Speaking, Speech, Timed, Turn, type AudioFiles, type Clip } from '../../../../trail-post/lesson/Speech';
import { Attempt, BuildWord, CoverWords, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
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
    <Opening id="start" title={say(c.request)} picture={<Call pair={['Marta','Roman']} tram />}>
      <p>{say(c.request)} — Please say that again.</p>
      <p>It’s a polite way to ask someone to repeat a name you didn’t catch.</p>
    </Opening>
    <Part id="names" title={<>{say(c.ask)}</>}>
      <p>Marta asks a new club member his name. A tram goes by just as he answers.</p>
      <Cue action="listen" />
      <p>Which name does Marta ask him to repeat?</p>
      <Timed clip={tram.take} label="Play the conversation" parts={tram.lines.map(({ speaker, start }) =>
        ({ start: start ?? 0, content: speaker.portrait }))} />
      <SetWithKey count={1} model={<>
        <Conversation {...tram} introduce={[marta, roman]} show={[2]} />
        <p>The second time, Roman says just his name. Marta thanks him with {say(c.thanks,'Дя́кую!')}</p>
      </>}>
        <Question number={1} options={[c.oleh, c.roman, c.andrii]} answer={1} byEar />
      </SetWithKey>
      <Subheading>{say(c.repeat)}</Subheading>
      <Reader clips={[c.repeat, c.request]} />
      <p>{say(c.repeat)} — Say that again!</p>
      <p>Use {say(c.repeat,'Повторі́ть!')} when speaking politely to one person or when speaking to several people.</p>
      <p>In a request, {say(c.please,'будь ла́ска')} means <em>please</em>. In reply to a thank-you, it means <em>you’re welcome</em>.</p>
      <Table rows={[
        [<>{say(c.thanks)} — {say(c.welcome)}</>, 'Thank you! — You’re welcome!'],
        [say(c.request), 'Please say that again.'],
      ]} />
      <p>{say(c.toRepeat)} — to repeat.</p>
      <p>Both {say(c.toRepeat,'повтори́ти')} and {say(c.repeat,'Повторі́ть!')} have the stress on the third syllable. Listen for the change from <b>и</b> to <b>і</b>.</p>
      <Repeat />
      <Reader pause clips={[c.toRepeat, c.repeat, c.request]} />
      <Subheading>🎙️ Your turn</Subheading>
      <p>You’re at another club meeting. You miss the speaker’s name.</p>
      <p>🎙️ marks your turn to speak. Give one reply in each pause.</p>
      <ol><li>Greet him and ask him to repeat his name.</li><li>Thank him when he says it again.</li></ol>
      <Speaking prompts={[again.lines[0],again.lines[2]]} learner={learner} gaps={['…','…']} />
      <Attempt>
        <Conversation {...again} introduce={[andrii, learner]} show={[0,1,2,3]} />
        <p>Did you ask to hear the name again before thanking him?</p>
      </Attempt>
    </Part>
  </>;
}

function Thanks() {
  return <Part id="yu" title={<>{say(c.yu, 'Ю ю')} · {say(c.thanks)}</>}>
    <LetterCard upper="Ю" word={c.thanks} sound={c.yu}><Passing /></LetterCard>
    <div className="beside">
      <Call pair={['Marta','Roman']} card={c.roman.uk} />
      <Conversation {...card} />
    </div>
    <p>Look at the last two letters of {say(c.thanks,'Дя́кую!')} The <b>ю</b> comes after <b>у</b>, so you hear <b>й + у</b>.</p>
    <Subheading>{say(c.yulia,'Ю́ля')} · {say(c.thanks,'Дя́кую')} · {say(c.menu,'меню́')}</Subheading>
    <div className="photos">
      <figure><Photo item="yulia" />{say(c.yulia,'Ю́ля')} (Yulia)</figure>
      <figure><Passing /></figure>
      <figure><Photo item="menu" />{say(c.menu,'меню́')}</figure>
    </div>
    <Cue action="listen" />
    <Reader clips={[c.yulia, c.thanks, c.menu]} />
    <p>{say(c.menu,'меню́')} — menu.</p>
    <CoverWords cover="Hide words" uncover="Show words">
    <Table heads={['','What you hear']} rows={[
      [<Line clip={c.yulia} text="Ю́ля" mark="ю" help="known" />, 'й + у at the beginning'],
      [<Line clip={c.thanks} text="Дя́кую" mark="ю" help="known" />, 'й + у after a vowel'],
      [<Line clip={c.menu} text="меню́" mark="ю" help="known" />, 'a soft н followed by у'],
    ]} />
    <p>In {say(c.menu,'меню́')}, there’s no separate й sound between н and у.</p>
    </CoverWords>
    <Cue action="repeat" />
    <Reader pause clips={[c.yulia,c.menu,c.thanks,c.welcome]} />
    <Subheading>{say(c.drill)} / {say(c.repeat)}</Subheading>
    <Reader clips={[c.drill, c.repeat, c.request]} />
    <p>You can now read the familiar instruction <Cue action="repeat" /></p>
    <p>Notice the order in {say(c.drill,'Повто́р-ю-й-те')}: the written <b>й</b> comes <em>after</em> ю.</p>
    <Table rows={[
      [<Cue action="repeat" />, 'The instruction during pronunciation practice.'],
      [say(c.repeat), 'Your request when you missed something.'],
    ]} />
    <Subheading>Print and pen</Subheading>
    <div className="reference">
    <div className="compare">{['о','ю','і'].map((text,i) => <div key={i}>{i+1}.<Joined quiz text={text} /></div>)}</div>
    <Question number={1} prompt="Which handwritten letter is ю?" options={['①','②','③']} answer={1} explanation="ю. Look for a stem joined to an oval." />
    </div>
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
      <p>Choose the expression that fits each situation. Say it aloud before checking.</p>
      <div className="cards">
        <SetWithKey count={4} model={<Reader clips={[c.request,c.thanks,c.welcome,c.drill]} />}>
          <Question number={1} prompt="You didn’t catch a stranger’s name." options={[c.thanks,c.request,c.welcome]} answer={1} />
          <Question number={2} prompt="Someone passes you the bread." options={[c.thanks,c.hello,c.drill]} answer={0} />
          <Question number={3} prompt="Someone thanks you." options={[c.repeat,c.ask,c.welcome]} answer={2} />
          <Question number={4} prompt="Which instruction asks you to repeat after the recording?" options={[c.welcome,c.drill,c.thanks]} answer={1} />
        </SetWithKey>
      </div>
    </details>
  </Part>;
}

function Friends() {
  return <Part id="ch" title={<>Ч ч · {say(c.goodbye)}</>}>
    <LetterCard upper="Ч" word={c.man}><Photo item="man" /></LetterCard>
    <Repeat />
    <Reader pause clips={[c.man,c.isMan,c.read,c.goodbye]} />
    <p>Listen for the same firm consonant in {say(c.man)} and <b>поба́чення</b>.</p>
    <p><Cue action="read" /> means <em>Read.</em> It begins with the same <b>ч</b> sound as {say(c.man,'чолові́к')}.</p>
    <Subheading>{say(c.friendsTitle)}</Subheading>
    <div className="photos"><Photo item="outside" /><Store /></div>
    <Reader clips={[c.twoMen,c.friendship]} />
    <p>In {say(c.isFriend)}, the dash separates the name from what we say about him. There’s no word for <em>is</em> here.</p>
    <Subheading><Cue action="read" /></Subheading>
    <p>Read the friends’ conversation aloud. Then listen to check.</p>
    <ReadFirst lines={store.lines} introduce={oleh} />
    <Attempt><Conversation {...store} introduce={[oleh]} show={[0,1,2,3,4,5,6]} /></Attempt>
    <p>Did your questions sound different from the answers?</p>
    <div className="beside">
      <Store checkout />
      <div><p>{say(c.cashier)} — female cashier.</p>
        <Conversation {...checkout} introduce={[cashier]} /></div>
    </div>
    <p>Notice the space after <b>До</b> and the two <b>н</b> letters in <b>поба́чення</b>.</p>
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
      <div className="reference">
        <Call pair={['Andrii','Olena']} />
        <div><Cue action="read" /><p>Arrange all six lines, greeting first. Olena repeats just her name.</p></div>
      <Sequence lines={[c.request,c.thanks,order.lines[0].line,c.goodbye,order.lines[1].line,order.lines[3].line]}>
        <Conversation {...order} introduce={[olena]} show={[0,1,2,3,4]} />
        <div className="beside"><Call pair={['Andrii','Olena']} wave /><Turn exchange={single.andriiBye} /></div>
        <p>The first time, she introduces herself. The second time, she repeats just her name.</p>
      </Sequence>
    </div>
    </details>
  </Part>;
}

function Yeva() {
  return <Part id="ye" title={<>{say(c.ye, 'Є є')} · {say(c.yeva,'Є́ва')}</>}>
    <LetterCard upper="Є" word={printed(c.yeva)} sound={c.ye}>
      <div className="photos">
        <figure><Photo item="yeva" />{say(c.yeva,'Є́ва')} (Yeva)</figure>
        <figure><Photo item="blue" />{say(c.blue,'си́нє')}</figure>
      </div>
    </LetterCard>
    <Cue action="listen" />
    <Reader clips={[printed(c.e,"Е."),printed(c.ye,"Є."),c.meetYeva,c.nice,c.blue]} />
    <p>{say(c.nice,'приє́мно')} — pleasant, nice.<br />{say(c.blue,'си́нє')} — blue.</p>
    <p>Like <b>ю</b>, <b>є</b> can represent two sounds or soften the consonant before it.</p>
    <Table heads={['','What you hear']} rows={[
      [<Line clip={c.yeva} text="Є́ва" mark="є" help="known" />, 'й + е at the beginning'],
      [<Line clip={c.nice} text="приє́мно" mark="є" help="known" />, 'й + е after a vowel'],
      [<Line clip={c.blue} text="си́нє" mark="є" help="known" />, 'a soft н followed by е'],
    ]} />
    <p>Compare {say(c.e)} and {say(c.ye,'є')}. Listen for the brief й sound at the beginning of {say(c.yeva,'Є́ва')}.</p>
    <Cue action="repeat" />
    <Reader pause clips={[c.yeva,c.nice,c.blue]} />
    <p>Compare the endings of {say(c.menu,'меню́')} and {say(c.blue,'си́нє')}. Both have a soft <b>н</b>, followed by <b>у</b> in the first word and <b>е</b> in the second.</p>
    <details className="exercise">
      <summary>✍️ Є є</summary>
      <p>Curve left and down, make the short middle stroke, then round the lower part and exit to the right.</p>
      <p>Keep <b>є</b> open on the right.</p>
      <Cue action="write" />
      <Pen upper="Є" joins={['Єв','иє','єм']} words={['Є́ва','приє́мно']} compare="с є  с є" />
      <Reader clips={[c.yePractice]} />
    </details>
  </Part>;
}

function Maps() {
  const sounds: [Clip,string,string,number,string?][] = [
    [printed(c.thanks,'Дя́кую'),'ю','у',1], [printed(c.menu),'ю','у',0,'у, with a soft н before it'],
    [printed(c.nice),'є','е',1], [printed(c.blue),'є','е',0,'е, with a soft н before it'],
    [printed(c.ukraine),'ї','і',1],
  ];
  return <Part id="yi" title={<>{say(c.yi,'Ї ї')} · {say(c.ukraine,'Украї́на')}</>}>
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
    <Subheading>Ї at the beginning</Subheading>
    <div className="beside">
      <figure className="example"><Photo item="food" /></figure>
      <div>
        <Cue action="listen" />
        <div className="row">{[c.showFood,c.breadFood].map((clip,i) =>
          <Play key={clip.id} clip={clip} hidden styleName="listen" label={'Listen ' + (i+1)} />)}</div>
        <p>The word for <em>food</em> begins with <b>й + і</b>. Listen for the same two sounds in {say(c.ukraine,'Украї́на')}.</p>
        <div className="row">{[c.foodCountry,c.countryFood].map((clip,i) =>
          <Play key={clip.id} clip={clip} hidden styleName="listen" label={'Listen to pair ' + (i+1)} />)}</div>
        <p>In {say(c.ukraine,'Украї́на')}, you hear <b>й + і</b> just after <b>а</b>.</p>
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
    <Subheading>{say(c.where)} {say(c.kyiv,'Ки́їв?')}</Subheading>
    <div className="beside map-talk">
      <MapCard host="Yeva" city="kyiv" />
      <div><Cue action="listen" /><Conversation {...point} introduce={[yeva]} /></div>
    </div>
    <Subheading>🎙️ Your turn</Subheading>
    <p>Answer Marta’s questions in the pauses. Point to Kyiv as you give your second answer.</p>
    <div className="beside map-turn">
      <MapCard city="prompt" />
      <Speaking prompts={[yourMap.lines[0],yourMap.lines[2]]} learner={learner} gaps={['…','…']} />
    </div>
    <Attempt>
      <Conversation {...yourMap} show={[0,1,2,3]} />
      <p>Did you stress <b>ї</b> in {say(c.ukraine,'Украї́на')} and <b>и</b> in {say(c.kyiv,'Ки́їв')}?</p>
    </Attempt>
    <Subheading>{say(c.yu)}, {say(c.ye)} {say(c.or)} {say(c.yi)}?</Subheading>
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
    <div className="note"><b>28 out of 33 letters!</b></div>
  </Part>;
}

function Photos({ items, numbered = false }: { items: Subject[]; numbered?: boolean }) {
  return <div className="photos">{items.map((item,i) => <figure key={item}>
    <Photo item={item} />{numbered && <b>{i+1}</b>}
  </figure>)}</div>;
}

function School() {
  const commands = [c.write, c.drill, c.listen, c.read];
  return <Part id="sh" title={<>Ш ш · {say(c.school)}</>}>
    <LetterCard upper="Ш" word={c.school}><Photo item="school" /></LetterCard>
    <div className="photos">{(['school','shop','village'] as const).map(item =>
      <figure key={item}><Photo item={item} />{say(c[item])}</figure>)}</div>
    <Cue action="listen" />
    <Reader clips={[c.showSchool,c.showShop,c.showVillage]} />
    <p>{say(c.village)} — village.</p>
    <Subheading>{say(c.whereSchool)}</Subheading>
    <div className="beside village">
      <figure><Photo item="village" /></figure>
      <Conversation {...panorama} />
    </div>
    <Cue action="repeat" />
    <Reader pause clips={[c.school,c.whereSchool,c.schoolHere,c.write]} />
    <p>In {say(c.school)}, go straight from <b>ш</b> to <b>к</b> without adding a vowel.</p>
    <p><Cue action="write" /> means <em>Write.</em> Here <b>ш</b> comes between two vowels.</p>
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
  </Part>;
}

function Magazine() {
  const [focus, setFocus] = useState(0);
  return <Part id="zh" title={<>Ж ж · {say(c.woman)}</>}>
    <LetterCard upper="Ж" word={c.woman}><Photo item="woman" /></LetterCard>
    <figure className="example">
      <Photo item="pair" />
      <div className="row people-labels">{say(c.woman)} {say(c.man)} {say(c.school)}</div>
    </figure>
    <Repeat />
    <Reader pause clips={[c.woman,c.man,c.twoPeople,c.couple]} />
    <Subheading>Ж {say(c.or)} Ш?</Subheading>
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
    <Subheading>Ж, Ш {say(c.or)} Ч?</Subheading>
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
    <Subheading>{say(c.foodTitle)}</Subheading>
    <div className="photos">
      <figure><Photo item="cover" />↑ {say(c.food)}</figure>
      <figure><Photo item="magazine" />↑ {say(c.magazine)}</figure>
    </div>
    <p>In {say(c.foodTitle,'Ї́жа й журна́л')}, the word {say(c.conjunction,'й')} means <em>and</em>.</p>
    <Cue action="listen" />
    <Reader clips={[c.foodCaption,c.magazineCaption,c.breadFood]} />
    <p>{say(c.food)} — food.<br />{say(c.magazine)} — magazine.</p>
    <p>Look at the first two letters of {say(c.food,'ї́жа')}. The <b>ї</b> gives you <b>й + і</b>, followed by <b>ж</b>.</p>
    <Reader clips={[c.foodCountry,c.countryFood]} />
    <Table rows={[
      [<Line clip={c.food} mark="ї" help="known" />, 'й + і at the beginning'],
      [<Line clip={printed(c.ukraine)} mark="ї" help="known" />, 'й + і after a vowel'],
      [<Line clip={printed(c.kyiv)} mark="ї" help="known" />, 'й + і after a vowel'],
    ]} />
    <details className="exercise">
      <summary>The magazine needs captions</summary>
      <div className="reference">
      <div className="album"><Photos numbered items={['magazine','village','woman','plate','man','school']} /></div>
      <Cue action="read" />
      <p>Choose a caption for photographs 1, 2 and 4. For photographs 3, 5 and 6, put the letters in order to make a word.</p>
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
      </div>
      <p>{say(c.food)} means food in general. {say(c.bread)} is one particular food: bread.</p>
    </details>
    <Subheading>🎙️ The cover photograph</Subheading>
    <div className="reference">
    <div className="covers" data-focus={focus}><Photos items={['her','him']} /></div>
    <p>Begin each of your three sentences with {say(c.this,'Це')}. Say who’s in the first photograph, who’s in the second and what the building is.</p>
    <div className="row">{[0,1,2].map(i => <button type="button" key={i} aria-pressed={i===focus}
      onClick={() => setFocus(i)}>{i+1}. 🎙️ …</button>)}</div>
    </div>
    <Attempt>
      {[single.coverWoman,single.coverMan,single.coverSchool].map(item =>
        <Turn key={item.line.id} exchange={item} />)}
      <p>Check the first consonants: <b>ж</b>, <b>ч</b>, <b>ш</b>.</p>
    </Attempt>
  </Part>;
}

function Polite() {
  return <Part id="pleased" title={<>{say(c.pleased)}</>}>
    <p>Marta and Olena are meeting for the first time. Both use {say(c.pleased,'Ду́же приє́мно!')} after they introduce themselves.</p>
    <div className="beside">
      <Call pair={['Marta','Olena']} />
      <div>
        <Cue action="read" />
        <p>Read their conversation aloud. Then listen and compare your pronunciation with theirs.</p>
        <ReadFirst lines={welcome.lines} />
      </div>
    </div>
    <Attempt>
      <Conversation {...welcome} show={[0,1,2,3]} />
      <p>Check the stress: {say(c.pleased)}</p>
    </Attempt>
    <Subheading>{say(c.very,'Ду́же')}</Subheading>
    <p>{say(c.pleased)} — Very nice to meet you!</p>
    <p>{say(c.very,'ду́же')} means <em>very</em> or <em>very much</em>. Listen to how it changes the meaning of {say(c.fine,'до́бре')} and {say(c.thanks,'дя́кую')}.</p>
    <Cue action="listen" />
    <CoverWords cover="Hide words" uncover="Show words">
    <Reader clips={[c.goodPair,c.thanksPair,c.pleased]} />
    <Table rows={[[say(c.fine),'Good!'],[say(c.veryGood),'Very good!'],[say(c.thanks),'Thank you!'],[say(c.manyThanks),'Thank you very much!']]} />
    <Cue action="repeat" />
    <Reader pause clips={[c.veryGood,c.manyThanks,c.pleased]} />
    </CoverWords>
    <Subheading>🎙️ Your turn</Subheading>
    <p>Give a different reply to each recording. Begin all three replies with {say(c.very,'ду́же')}.</p>
    <p><b>1.</b> A friend asks how you are. You’re doing very well.</p>
    <Speaking prompts={[well.lines[0]]} gaps={['…']} learner={learner} />
    <p><b>2.</b> A stranger hands you the bag you lost. Thank her warmly.</p>
    <div className="beside">
      <figure className="example"><Passing bag /></figure>
      <div><Speaking prompts={[bag.lines[0]]} gaps={['…']} learner={learner} />
        <p>When someone hands you something, {say(bag.lines[0].line)} can mean <em>Here you are!</em></p></div>
    </div>
    <p><b>3.</b> You meet Olena, a new member of the club. Tell her it’s very nice to meet her.</p>
    <Speaking prompts={[join.lines[0]]} gaps={['…']} learner={learner} />
    <Attempt>
      {[well,bag,join].map(({ take,lines },i) => <div key={take.id} className="row">
        <b>{i+1}.</b><Play clip={take} styleName="listen" label={'Play conversation ' + (i+1)} />
        <Turn exchange={lines[1]} />
      </div>)}
      <p>Did you stress the first vowel of {say(c.very)} and use a different expression each time?</p>
    </Attempt>
    <Subheading><Cue action="write" /></Subheading>
    <Trace lines={['уже','иєм',c.manyThanks.uk]} />
    <div className="row"><Script text={c.manyThanks.uk} highlight="уже" /><Script text={c.pleased.uk} highlight="иєм" /></div>
    <BlankPad />
  </Part>;
}

const inOdesa = printed(c.inOdesa,'в Оде́сі');
function Cities() {
  const kyiv = printed(c.kyiv);
  return <Part id="cities" title={<>{say(c.liveKyiv)}</>}>
    <div className="photos">
      <figure><MapCard host="Roman" city="kyiv" />{say(kyiv)}</figure>
      <figure><MapCard host="Olena" city="odesa" />{say(c.odesa)}</figure>
    </div>
    <p>Listen for the city names as Roman and Olena say where they live.</p>
    <Cue action="listen" />
    <div id="main-text"><Conversation {...pins} show={[0,1]} />
    <p>{say(c.liveKyiv)} — I live in Kyiv.<br />{say(c.liveOdesa)} — I live in Odesa.</p>
    </div>
    <Reader clips={[c.live,c.living,c.liveKyiv]} />
    <Table rows={[[say(c.live),'to live'],[say(c.iLive),'I live'],[say(c.preposition),'in'],
      [say(c.inKyiv),'in Kyiv'],[say(inOdesa),'in Odesa']]} />
    <p>The stress moves from the first syllable in {say(c.live,'жи́ти')} to the last in {say(c.living,'живу́')}.</p>
    <p>The city name also changes after {say(c.preposition,'в')}. Learn {say(c.inKyiv,'в Ки́єві')} and {say(c.inOdesa,'в Оде́сі')} as whole phrases.</p>
    <CoverWords cover="Hide words" uncover="Show words">
    <Table heads={['On the map','What you say']} rows={[
      [say(kyiv), say(c.liveKyiv)], [say(c.odesa),say(c.liveOdesa)],
    ]} />
    </CoverWords>
    <p>In {say(kyiv)} → {say(c.kyievi)}, the <b>ї</b> changes to <b>є</b>, and <b>і</b> appears at the end. The stress stays on <b>и</b>.</p>
    <p>In {say(c.odesa)} → {say(c.odesi)}, the final <b>а</b> changes to <b>і</b>. The stress stays on <b>е</b>.</p>
    <Subheading><Cue action="listen" /> <Cue action="repeat" /></Subheading>
    <p>Write {say(c.preposition)} as a separate word. In {say(c.livingKyiv)}, listen for a very short sound close to {say(c.u)}. It doesn’t add a syllable.</p>
    <Reader pause clips={[c.live,c.living,c.livingKyiv,c.liveKyiv,c.inOdesa,c.liveOdesa]} />
    <Subheading>{say(kyiv)} {say(c.or)} {say(c.kyievi,'Ки́єві?')}</Subheading>
    <Cue action="read" />
    <p>Choose the city form that completes each sentence.</p>
    <SetWithKey count={4} model={<>
      <div className="cards">{[c.isKyiv,c.liveKyiv,c.isOdesa,c.liveOdesa].map((line,i) =>
        <div key={line.id}>{i+1}. <Line clip={line} /></div>)}</div>
      <Conversation {...cities} show={[0,1]} />
    </>}>
      <div className="city-pairs">
        <div className="reference"><div className="city-photo"><Photo item="kyiv" /><Figurehead role="Roman" /></div><Question number={1} prompt="Це …" options={[kyiv,c.kyievi]} answer={0} /></div>
        <div className="reference"><MapCard city="kyiv" host="Roman" /><Question number={2} prompt="Я живу́ в …" options={[c.kyievi,kyiv]} answer={0} /></div>
        <div className="reference"><div className="city-photo"><Photo item="odesa" /><Figurehead role="Olena" /></div><Question number={3} prompt="Це …" options={[c.odesi,c.odesa]} answer={1} /></div>
        <div className="reference"><MapCard city="odesa" host="Olena" /><Question number={4} prompt="Я живу́ в …" options={[c.odesa,c.odesi]} answer={1} /></div>
      </div>
    </SetWithKey>
    <Subheading>✍️ {say(kyiv)} → {say(c.inKyiv)}</Subheading>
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
    <Subheading>🎙️ Your pin on the map</Subheading>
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
  </Part>;
}

function Stress() {
  return <Part id="stress" title={<>Find the stress</>}>
    <Cue action="listen" />
    <p>Select the stressed vowel. Then say each word or expression with the recording.</p>
    <Stresses />
    <Subheading>Listen to the pairs</Subheading>
    <Repeat />
    <Reader pause clips={[c.repeatPair,c.livePair]} />
    <p>The stress moves only in the second pair.</p>
    <details className="exercise">
      <summary>Words from the photographs</summary>
      <div className="reference">
      <div className="album"><Photos items={['woman','man','school']} /><Photos items={['food','cover']} /></div>
      <Cue action="read" />
      <p>Read each line aloud. Tap the stressed syllable as you read.</p>
      <div className="read" lang="uk">
        <AccentCaption text="жі́нка　чолові́к　шко́ла" />
        <AccentCaption text="ї́жа　журна́л" />
        <AccentCaption text="Дя́кую!　Ду́же дя́кую!" />
      </div>
      </div>
      <Attempt>
        <Reader clips={[c.peopleSchool,c.foodMagazine,c.thanksPair]} help="first" />
        <p>Listen especially for the last syllable in {say(c.man)} and {say(c.magazine)}.</p>
      </Attempt>
    </details>
  </Part>;
}

function Album() {
  const captions = [single.albumCity, single.albumFriend, single.albumSchool];
  return <Part id="album" title={<>A handwritten photo album</>}>
    <Cue action="read" />
    <p>Read the handwritten captions. Choose the answers before playing the audio.</p>
    <div className="reference">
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
    </div>
    <details className="exercise">
      <summary>One more page</summary>
      <div className="reference">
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
      </div>
    </details>
  </Part>;
}

function Notebook() {
  return <Part id="notebook" title={<>From sound to handwriting</>}>
    <div className="row"><Cue action="listen" /><Cue action="write" /></div>
    <p>Write each line by hand without looking back. Play it again if you need to. You can leave out the stress marks.</p>
    <Dictation />
    <p>Check the two dots on <b>ї</b>, the middle stroke of <b>є</b>, and the three downstrokes in <b>ш</b>.</p>
    <p>Did you leave spaces on both sides of <b>в</b>?</p>
    <details className="exercise">
      <summary>Two useful words for your notebook</summary>
      <div className="reference">
      <div className="photos">
        <figure><MapCard city="kyiv" /><em>to live</em></figure>
        <figure><Call pair={['Marta','Roman']} tram /><em>to repeat</em></figure>
      </div>
      <p>🎙️ Give the Ukrainian verb for each card. Then use it in a reply of your own.</p>
      <ol><li><em>To live</em> → Tell someone you live in Kyiv.</li><li><em>To repeat</em> → Ask someone politely to repeat what they said.</li></ol>
      </div>
      <CoverWords cover="Hide words" uncover="Show words">
      <Attempt>
        <Turn exchange={single.notebookLive} />
        <Turn exchange={single.notebookRepeat} />
        <p>Check that you changed {say(c.live)} to {say(c.living)} and {say(c.toRepeat)} to {say(c.repeat)}</p>
      </Attempt>
      </CoverWords>
    </details>
    <details className="exercise">
      <summary>Now from memory</summary>
      <Cue action="write" />
      <p>Write two short messages from memory, without looking back or playing the recording.</p>
      <ol><li>Thank someone.</li><li>Say goodbye.</li></ol>
      <BlankPad />
      <BlankPad />
      <Attempt>
        <div className="row">1. <Script text={c.thanks.uk} quiz /> / <Script text={c.manyThanks.uk} quiz /></div>
        <div className="row">2. <Script text={c.goodbye.uk} quiz /></div>
        <Reader clips={[c.thanksPair,c.goodbye]} help="first" />
        <p>Check the bridge in <b>ю</b>, the space after <b>До</b> and both <b>н</b> letters in <b>поба́чення</b>.</p>
      </Attempt>
    </details>
  </Part>;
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
  return <Part id="meeting" title={<>Your first club meeting</>}>
    <div className="beside">
      <Call pair={['Marta','Roman']} tram />
      <div>
        <p>You’re a new member. For this conversation, imagine you live in Kyiv.</p>
        <Cue action="listen" />
        <p>🎙️ Speak in each pause.</p>
      </div>
    </div>
    <ol><li>You miss the host’s name. Greet her and ask her to repeat it.</li><li>Thank her.</li><li>Introduce yourself. Say you’re pleased to meet her.</li><li>Tell the group where you live.</li><li>Respond to her thanks.</li><li>Say goodbye at the end of the meeting.</li></ol>
    <Subheading>The introduction</Subheading>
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
        <p>For thanks, try {say(c.manyThanks,'Ду́же дя́кую!')} To introduce yourself, try {say(c.name,'Мене́ зва́ти …')}</p>
        <p>Could you ask for a repetition, thank the host and give your name and city without reading your lines?</p>
      </Attempt>
    </details>
    <Subheading>One last try</Subheading>
    <p>Choose a city card and imagine you live there. Introduce yourself to the group from memory. Greet everyone, give your name and say where you live. You can use your own name.</p>
    <div className="row">{[c.inKyiv,inOdesa].map(line => <Play key={line.id} clip={line} styleName="choice"
      current={city === line} onPress={() => choose(line)}><span lang="uk">{line.uk}</span></Play>)}</div>
    <div className="pause" data-ready={!!city}><Badge person={learner} /> …</div>
    <Attempt>
      <Turn exchange={single.lastKyiv} />
      <Turn exchange={single.lastOdesa} />
      <p>Check that you said {say(c.living)} rather than {say(c.live)} and included {say(c.preposition)} before the city.</p>
    </Attempt>
    <Subheading>30 out of 33 letters!</Subheading>
    <div className="read" lang="uk">Ю ю　Є є　Ї ї　Ч ч　Ш ш　Ж ж</div>
    <Cue action="read" />
    <p>Read these four lines aloud before playing the recording.</p>
    <div className="read">{final.map(line => <p key={line.id} lang="uk">{line.uk}</p>)}</div>
    <Attempt><Reader clips={final} help="first" /></Attempt>
    <p>Could you read all four lines without help?</p>
    <p>Only three letters of the Ukrainian alphabet remain.</p>
  </Part>;
}

const parts = {
  start: 'Please say that again.', names: 'Ask to repeat', yu: 'Ю', ch: 'Ч', ye: 'Є', yi: 'Ї', sh: 'Ш', zh: 'Ж',
  pleased: 'Meeting people', cities: 'Where you live', stress: 'Find the stress', album: 'Photo album',
  notebook: 'Handwriting', meeting: 'Club meeting', words: 'My words',
};
export default function Trial({ files, sources }: { files: AudioFiles; sources?: AudioFiles }) {
  const [night, setNight] = useState(false);
  return <div data-trail-post="" data-theme={night ? 'dark' : 'light'} className="learning club">
    <Speech files={files} sources={sources} words={vocabulary}>
      <main data-a1-lesson="5">
        <Progress lesson={5} parts={parts} night={night} toggle={() => setNight(!night)}>
        <article>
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
        </Progress>
      </main>
    </Speech>
  </div>;
}
