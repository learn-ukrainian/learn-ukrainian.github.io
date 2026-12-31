import { useState } from 'react';
import { Progress } from '../../../../trail-post/lesson/Progress';
import { Badge, Conversation, Line, Speech, Turn, directions, type AudioFiles, type Clip } from '../../../../trail-post/lesson/Speech';
import { Attempt, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { Card, Joined, Trace, Writing } from '../../../../trail-post/lesson/LetterPractice';
import { alphabetRows } from '../lesson-01/alphabet';
import { commands, lines as l, marta, reading, roman, spoken, talks, vocabulary, w } from './sounds';
import { Jam, Juice, Location, Lunch, Menu, Photo, Tile } from './CafeArt';
import { AlphabetChart, Ask, Dictation, HearLetter, Order, Reader, Respond, Script, Situations, Stress, capital, inline, quiet, word } from './Exercises';
import { Album, ConversationPractice, GoodNight, Meetup } from './Meetup';
import { letterRows } from './practice';
import { WordList } from './WordList';
import '../../../../trail-post/lesson/art.css';
import '../../../../trail-post/lesson/learning.css';
import './lesson-06.css';

const { Cue, Repeat } = directions(commands);
const readRepeat = <div className="row"><Cue action="read" /><Cue action="repeat" /></div>;
const twice = (clip: Clip) => [word(clip), word(clip)];

function LetterCard({ upper, item }: { upper: string; item: 'soup' | 'photo' | 'porch' }) {
  const [, lower, , video] = alphabetRows.find(row => row[0] === upper)!;
  return <div className="new-letter">
    <Card letter={{ upper, lower, video, today: true, word: w[item] }} /><Tile item={item} />
  </div>;
}

function AtTheCafe() {
  return <>
    <header id="start">
      <div>
        <h1>6. <Line clip={l.whatThis} help="repeat" /></h1>
        <p>Three more letters and you’ll know the whole Ukrainian alphabet!</p>
        <p>Today you’ll ask what something is, discover how two letters can make one sound, and learn what an apostrophe does. Then you’ll read a handwritten photo album and say good night.</p>
        <p>Have a pen and lined paper ready.</p>
      </div>
      <figure><Lunch /><figcaption>You’re at a café with two friends: <Badge person={marta} first /> and <Badge person={roman} first />.</figcaption></figure>
    </header>
    <Turn exchange={talks.menu.lines[0]} help="repeat" />
    <p>{inline(l.whatThis)} — What's this?</p>
    <p>Listen for now. You’ll be able to read that first letter in a moment.</p>
    <section id="soup">
      <h2>1. Щ щ</h2>
      <LetterCard upper="Щ" item="soup" />
      <Cue action="listen" />
      <Reader rows={[[word(w.school), word(w.man), word(w.what)], l.schoolManWhat, twice(w.soup)]} />
      <p><b>Щ</b> represents two sounds: the first sound in {inline(w.school)} followed immediately by the first sound in {inline(w.man)}.</p>
      <p><b lang="uk">щ → ш + ч</b></p>
      <p>One letter, two sounds.</p>
      <Cue action="repeat" />
      <Reader rows={[twice(w.what), twice(w.soup)]} repeat />
      <p>Keep both sounds at the end of {inline(w.soup)}. Don’t add a vowel after them.</p>
      <h3>{inline(l.whatSoup)}</h3>
      <div className="beside">
        <figure><Menu /></figure>
        <div><Cue action="listen" /><Conversation {...talks.menu} /></div>
      </div>
      <p>{inline(l.whatThis)} — What's this?<br />{inline(l.thisSoup)} — It's borshch.</p>
      {readRepeat}
      <Reader rows={[[l.whatThis, l.thisSoup], [l.whatThis, l.thisBread]]} repeat />
      <p>Now you can read the title of this lesson yourself!</p>
    </section>
  </>;
}

function WhoOrWhat() {
  const questions = [
    ['bread', false, 1, l.whatBread], ['roman', false, 0, l.whoRoman], ['cat', true, 1, l.whoCat],
    ['juice', true, 0, l.whatJuice], ['soup', false, 1, l.whatSoup], ['marta', true, 1, l.whoMarta],
  ] as const;
  return <section id="who">
    <h2>2. {inline(l.whoWhat)}</h2>
    <div className="triptych">{(['marta', 'cat', 'soup'] as const).map((item, i) => <figure key={item}>
      <Tile item={item} /><Turn exchange={reading([l.whoMarta, l.whoCat, l.whatSoup][i])} help="repeat" />
    </figure>)}</div>
    <p>Use {inline(w.who)} for a person or animal and {inline(w.what)} for a thing.</p>
    {readRepeat}
    <Reader rows={[[l.whoThis, l.whatThis], [l.isCat, l.thisCat], [l.isSoup, l.thisSoup]]} repeat />
    <p>Notice the difference:</p>
    <ul><li>{inline(l.whatThis)} — What's this?</li><li>{inline(l.isSoup)} — Is this borshch?</li></ul>
    <h3>{inline(l.chooseQuestion)}</h3>
    <p>Choose the question for each picture. Say it aloud before checking.</p>
    <Situations>{questions.map(([item, reversed, answer, model], i) => <div key={item} className="pick-picture">
      <SetWithKey count={1} model={<Reader rows={[model]} repeat />}>
        <Tile item={item} />
        <Question number={i + 1} options={reversed ? [l.whatThis, l.whoThis] : [l.whoThis, l.whatThis]} answer={answer} byEar />
      </SetWithKey>
    </div>)}</Situations>
    <details className="pen-lesson"><summary>✍️ {w.write.uk} Щ щ</summary>
      <svg aria-hidden="true" width="0" height="0" style={{ position: 'absolute' }}>
        <defs>
          <linearGradient id="below-baseline" gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="60" y2="61">
            <stop stopColor="#12305c" /><stop offset="1" stopColor="#b03822" />
          </linearGradient>
        </defs>
      </svg>
      <div className="compare loops"><Joined text="Ш Щ" highlight="Щ" /><Joined text="ш щ ц" highlight="щц" /></div>
      <p>Start with the familiar handwritten <b>ш</b>.</p>
      <ol>
        <li>Make three slanting downstrokes, curving right at the bottom and rising between strokes.</li>
        <li>After the third stroke, continue a little to the right along the baseline.</li>
        <li>Make a small loop below the line, as in handwritten <b>ц</b>. Bring the pen back up to join the next letter.</li>
      </ol>
      <p>For <b>Щ</b>, make the three strokes capital height. Keep the loop small.</p>
      <Writing upper="Щ" pair="що" words={['Що', 'що', 'борщ']} />
      <Cue action="write" />
      <div className="copies"><Script text="Ш Щ　Ш Щ　Щ Щ" /><Script text="ш щ　ш щ　щ щ" /></div>
      <Trace lines={['Що', 'що', 'рщ', 'борщ']} />
      <Cue action="write" />
      <div className="copies">{['Що　що　що', 'борщ　борщ', l.whatThis.uk, l.thisSoup.uk].map(text => <Script key={text} text={text} />)}</div>
      <p>Cover the examples. Write the question and answer once more.</p>
      <p>__________?　__________.</p>
      <Attempt><Reader rows={[l.whatThis, l.thisSoup]} /></Attempt>
      <p>Check both sizes of <b>щ</b>. Can you distinguish them from <b>ш</b> by the little loop?</p>
    </details>
  </section>;
}

function MoreJuice() {
  return <section id="more">
    <h2>3. {inline(l.moreQ)}</h2>
    <Cue action="listen" />
    <Situations>{(['offer', 'pour', 'decline', 'request'] as const).map(scene => <div key={scene}>
      <div className="beside"><figure><Juice scene={scene} /></figure><Conversation {...talks[scene]} /></div>
      {scene === 'pour' && <><p>{inline(l.moreQ)} — More?</p><p>Now the glass is full.</p></>}
    </div>)}</Situations>
    <p>{inline(l.morePlease)} — More, please!</p>
    <Cue action="repeat" />
    <Reader rows={[[l.whatQ, l.moreQ], l.whatThis, l.morePlease, l.yesPlease, l.noThanks]} repeat />
    <h3>Your turn</h3>
    <p>Speak during each pause. In the first picture, you speak first.</p>
    <Situations>
      <div><p>1. Offer {inline(w.roman)} more juice. __________</p>
        <Ask before={<Juice scene="youOffer" />} reply={spoken(roman, l.romanYes)} sample={l.youMore} /></div>
      <div><p>2. Accept {inline(w.marta)}’s offer. __________</p><Juice scene="accept" />
        <Respond hidden prompt={spoken(marta, l.martaMore)} answers={[l.youYes, l.youRequest]} /></div>
      <div><p>3. Decline politely. __________</p><Juice scene="refuse" />
        <Respond hidden prompt={spoken(marta, l.martaMore)} answers={[l.youNo]} /></div>
    </Situations>
    <p>Did your offer sound like a question? Did you pronounce both sounds in <b>щ</b>?</p>
  </section>;
}

function Photos() {
  const objects = ['photo', 'phone', 'cafe'] as const;
  return <>
    <section id="photo">
      <h2>4. Ф ф</h2>
      <LetterCard upper="Ф" item="photo" />
      <div className="triptych">{objects.map(item => <figure key={item}><Tile item={item} />{inline(w[item])}</figure>)}</div>
      <Repeat />
      <Reader rows={objects.map(item => twice(w[item]))} repeat />
      <table><thead><tr><th>{inline(w.word, capital(w.word))}</th><th>Meaning</th></tr></thead>
        <tbody>{objects.map(item => <tr key={item}><td>{inline(w[item])}</td><td>{w[item].en}</td></tr>)}</tbody></table>
      <p>Listen for <b>ф</b> at the beginning of {inline(w.photo)} and inside {inline(w.phone)} and {inline(w.cafe)}.</p>
      <Cue action="read" /><Reader rows={[l.threeWords, l.threeThings, l.isCafe, l.isSchool]} />
      <details className="pen-lesson"><summary>✍️ {w.write.uk} Ф ф</summary>
        <div className="compare stroke-colours"><Joined text="Ф" /><Joined text="ф" /></div>
        <p>Both letters have two ovals and a central stroke. Watch where that stroke ends.</p>
        <div className="cards">
          <div><b>Ф</b><ol>
            <li>Draw the large left oval.</li>
            <li>Draw the right oval.</li>
            <li>Lift your pen. Draw the central stroke from the top down to the baseline. Hook left, then sweep right into the join.</li>
          </ol></div>
          <div><b>ф</b><ol>
            <li>Draw a small left oval within the writing line.</li>
            <li>Draw the right oval.</li>
            <li>Draw the central stroke down <b>below</b> the baseline. Lift your pen and join from the bottom of the right oval.</li>
          </ol></div>
        </div>
        <Writing upper="Ф" pair="фо" words={['Фото', 'кафе', 'телефон']} />
        <Cue action="write" /><Script text="Ф Ф Ф　ф ф ф" />
        <Trace lines={['Фо', 'фо', 'афе', 'ефо']} />
        <div className="copies"><Script text="Фо　фо　афе　ефо" /><Script text="Фо́то　фо́то" /><Script text="кафе́　телефо́н" /></div>
        <Reader rows={[l.writeThree, l.photoPhone]} />
        <Cue action="write" /><Script text={l.photoPhone.uk} />
        <p>Check the two ovals. In this handwriting model, only the lowercase <b>ф</b> extends below the line.</p>
      </details>
    </section>
    <section id="where">
      <h2>5. {inline(l.wherePhone)}</h2>
      <div className="beside">
        <figure><Location scene="find" /></figure>
        <div><Cue action="listen" /><Conversation {...talks.find} /></div>
      </div>
      <Cue action="read" /><Reader rows={[l.nearFar, l.cafeLocation]} />
      <div className="beside"><figure><Location scene="terrace" /></figure><Conversation {...talks.terrace} /></div>
      <p>{inline(l.whereThis)} — Where is this?</p>
      <h3>{inline(l.hereThere)}</h3>
      <div className="beside"><figure><Location scene="seat" /></figure>
        <div>
          <p>Look from your seat. Answer {inline(w.marta)} aloud.</p>
          <Situations>{[l.askPhone, l.askPhoto, l.askSoup, l.askSchool].map((line, i) =>
            <Respond key={line.id} prompt={spoken(marta, line)} answers={[[l.youPhone, l.youThere], [l.youPhoto, l.youHere], [l.youSoup], [l.youSchool, l.youThere]][i]} />)}
          </Situations>
        </div>
      </div>
      <p>Use {inline(w.here)} for what’s near you, {inline(w.there)} for what’s farther away.</p>
    </section>
  </>;
}

function Porch() {
  const pair = [word(w.hanna), word(w.porch)];
  return <section id="porch">
    <h2>6. Ґ ґ</h2>
    <p>One last letter!</p>
    <LetterCard upper="Ґ" item="porch" />
    <p><b>Ґ</b> and <b>Г</b> are different letters. Notice the little upward turn on printed <b>Ґ</b>.</p>
    <div className="row compare contrast">{(['hanna', 'porch'] as const).map(item =>
      <figure key={item}><Tile item={item} /><Line clip={w[item]} help="known" mark={w[item].uk[0].toLowerCase()} /></figure>)}</div>
    <p>{inline(w.hanna)} is a woman’s name.</p>
    <Cue action="listen" /><Reader rows={[pair, l.hannaPorch, l.thisHanna]} />
    <p>Listen to the beginnings. <b>Г</b> has a continuous, breathy sound. <b>Ґ</b> begins with a brief stop and release.</p>
    <Cue action="repeat" /><Reader rows={[pair, [word(w.porch), l.thisPorch]]} repeat />
    <h3>Г чи Ґ?</h3>
    <p>Чи — or.</p>
    <p>Listen and choose the first letter.</p>
    <HearLetter number={1} clip={w.porch} options={['Г', 'Ґ']} answer={1} />
    <HearLetter number={2} clip={w.hanna} options={['Г', 'Ґ']} answer={0} />
    <SetWithKey count={1} model={<>
      <Line clip={w.hunger} mark="г" />
      <details><summary>More listening</summary>
        <Reader rows={[[word(w.hunger), word(w.porch)], l.hungerPorch, l.olehFriend]} />
      </details>
    </>}>
      <Question number={3} heard={reading(word(w.hunger))} options={['Ґ', 'Г']} answer={1} />
    </SetWithKey>
    <details className="pen-lesson"><summary>✍️ {w.write.uk} Ґ ґ</summary>
      <div className="compare bars"><Joined text="Г Ґ" highlight="Ґ" /><Joined text="г ґ" highlight="ґ" /></div>
      <div className="cards">
        <div><b>Ґ</b><ol>
          <li>Draw the long slanting stroke down to the baseline, curving left at the bottom.</li>
          <li>Lift your pen. Add the upper stroke from left to right, turning its end upwards.</li>
        </ol></div>
        <div><b>ґ</b><ol>
          <li>Draw down from the middle line.</li>
          <li>Hook left at the baseline, then sweep up to the right.</li>
          <li>Lift your pen. Add the upper bar as in <b>Ґ</b>.</li>
        </ol></div>
      </div>
      <Writing upper="Ґ" pair="ґа" words={['Ґанок', 'ґанок']} />
      <Cue action="write" />
      <div className="copies"><Script text="Г Ґ　Г Ґ　Ґ Ґ" /><Script text="г ґ　г ґ　ґ ґ" /></div>
      <Trace lines={['Ґа', 'ґа', 'ґу', 'Ґанок', 'ґанок']} />
      <div className="copies"><Script text="Ґа　ґа　ґу" /><Script text="Ґа́нок　ґа́нок" /></div>
      <p>Cover the models. Write both forms from memory.</p>
      <p>__________　__________</p>
      <Attempt><Joined text="Ґ ґ" /></Attempt>
      <p>Can you distinguish both of your letters from <b>Г г</b>?</p>
    </details>
  </section>;
}

function Alphabet() {
  return <section id="alphabet">
    <h2>7. {inline(w.alphabet, capital(w.alphabet))}</h2>
    <Reader rows={[twice(w.alphabet), l.fourWords]} />
    <p>{inline(w.alphabet, capital(w.alphabet))} — alphabet.</p>
    <p>You’ve done it. You can now read and write all <b>33 Ukrainian letters</b>.</p>
    <AlphabetChart />
    <p>Notice these neighbours:</p>
    <ul className="neighbours" lang="uk">{['Г → Ґ → Д', 'Е → Є → Ж', 'И → І → Ї → Й', 'У → Ф → Х', 'Ш → Щ → Ь → Ю → Я'].map(row => <li key={row}>{row}</li>)}</ul>
    <h3>Put the letters in order</h3>
    <p>Use the alphabet above for the first row. Then try without it.</p>
    <div className="cards">
      {letterRows.slice(0, 3).map(([letters, answer], i) =>
        <Order key={letters} number={i + 1} letters={letters} answer={answer} />)}
    </div>
    <h3>{inline(l.names)}</h3>
    <p>{inline(l.whoElse)} — And who else?</p>
    <p>Put the names in alphabetical order, as in a contact list. Look at the first letter of each name.</p>
    <Order />
    <details><summary>More practice</summary>
      <div className="cards">{letterRows.slice(3).map(([letters, answer], i) =>
        <Order key={letters} number={i + 1} letters={letters} answer={answer} />)}</div>
    </details>
  </section>;
}

function Sounds() {
  const [extra, setExtra] = useState(false);
  const items: [Clip, string[], number][] = [
    [w.school, ['щ', 'ш'], 1], [w.photo, ['ф', 'х'], 0], [w.jam, ['ж', 'дж'], 1], [w.more, ['ш', 'щ'], 1],
    [w.bell, ['з', 'дз'], 1], [w.button, ['дж', 'дз'], 1], [w.phone, ['ф', 'х'], 0],
  ];
  const pair = <button type="button" className="choice" onClick={() => setExtra(!extra)} aria-expanded={extra}>дж</button>;
  return <section id="sounds">
    <h2>8. {inline(l.combinations)}</h2>
    <p>You know all the letters. Now listen to what happens when two of them work together.</p>
    <h3>дж</h3>
    <div className="beside">
      <figure><Jam /><Line clip={w.jam} mark="дж" help="known" /> — jam</figure>
      <div><Cue action="listen" /><Reader rows={[twice(w.jam), l.thisJam, l.breadJam]} /></div>
    </div>
    <p>In {inline(w.jam)}, the letters <b>дж</b> make one sound. Don’t pause between them.</p>
    <Cue action="repeat" /><Reader rows={[[word(w.jam), l.thisJam]]} repeat />
    <h3>дз</h3>
    <div className="beside">
      <figure><Tile item="bell" /><Line clip={w.bell} mark="дз" help="known" /> — bell</figure>
      <Reader rows={[twice(w.bell), [word(w.sound), word(w.bell)]]} />
    </div>
    <p>In {inline(w.bell)}, <b>дз</b> also makes one sound.</p>
    <div className="beside">
      <figure className="button-word"><Photo scene="sleeve" /><Line clip={w.button} mark="ґдз" help="known" /> — button on clothing</figure>
      <div><Repeat /><Reader rows={[[word(w.porch), word(w.button)], [word(w.bell), word(w.button)], l.bellButton, [l.thisButton, l.thisJam]]} repeat /></div>
    </div>
    <p>You’ve heard <b>дз</b> at the beginning of one word and inside another.</p>
    <table><thead><tr><th>{inline(w.word, capital(w.word))}</th><th>Listen for</th></tr></thead>
      <tbody>{[w.jam, w.bell, w.button].map((clip, i) => <tr key={clip.id} className={i === 2 ? 'button-word' : ''}>
        <td><Line clip={clip} mark={['дж', 'дз', 'ґдз'][i]} help="known" /></td><td>{[pair, 'дз', 'ґ, дз'][i]}</td>
      </tr>)}</tbody>
    </table>
    <h3>{inline(l.letterSound)}</h3>
    <p>{inline(w.letter, capital(w.letter))} — letter. {inline(w.sound, capital(w.sound))} — sound.</p>
    <table><thead><tr><th>{inline(w.word, capital(w.word))}</th><th>Letters highlighted</th><th>Sounds they represent</th></tr></thead>
      <tbody>{[w.soup, w.jam, w.bell].map((clip, i) => <tr key={clip.id}>
        <td><Line clip={clip} mark={['щ', 'дж', 'дз'][i]} help="known" /></td><td>{i ? 2 : 1}</td><td>{i ? 1 : 2}</td>
      </tr>)}</tbody>
    </table>
    <Reader rows={[[word(w.one), word(w.two)], [word(w.two), word(w.one)]]} repeat />
    <div className="row"><button type="button" className="choice" aria-expanded={extra} onClick={() => setExtra(!extra)}>ж</button>{pair}</div>
    {extra && <div className="note"><Reader rows={[[word(w.heat), word(w.jam)]]} repeat /><p>{inline(w.heat, capital(w.heat))} — heat.</p></div>}
    <details className="pen-lesson"><summary>✍️ {w.write.uk} дж, дз</summary>
      <Trace lines={['дж', 'дз', 'джем', 'дзвін', 'ґудзик']} />
      <div className="copies"><Script text="дж　дз　дж　дз" /><Script text="джем　дзвін" /><Script text="ґу́дзик　Ґу́дзик" /></div>
      <p>In these words, each letter pair makes one sound.</p>
    </details>
    <h3><Cue action="listen" /></h3>
    <p>Which letter or combination do you hear? Choose the beginning in 1–5 and the highlighted sound position inside the word in 6–7.</p>
    <Situations>{items.map(([clip, options, answer], i) => <div key={clip.id}>
      <HearLetter number={i + 1} clip={clip} options={options} answer={answer} middle={i >= 5} />
    </div>)}</Situations>
  </section>;
}

function Names() {
  const [covered, cover] = useState(false);
  return <section id="name">
    <div hidden={covered}>
      <h2>9. {inline(w.name, capital(w.name))}</h2>
      <div className="cards">{(['marta', 'roman'] as const).map(name =>
        <div className="id-card" key={name}><Tile item={name} />
          <span lang="uk">Ім<mark>’</mark>я́: {w[name].uk}</span>
        </div>)}</div>
      <Cue action="listen" /><Reader rows={[word(w.name), l.nameMarta, l.nameRoman]} />
      <p>{inline(w.name, capital(w.name))} — name, first name.</p>
      <p>The mark <b>’</b> is an apostrophe.</p>
      <p>In {inline(w.name)}, the <b>м</b> stays hard. The <b>я</b> after the apostrophe represents <b>й + а</b>, just as it does at the beginning of {inline(w.i)}.</p>
      <div className="spelling" lang="uk"><span>і<u>м</u><mark>’</mark>я<em>́</em></span><span>↙　↘</span><span>й　 а</span></div>
      <p>The apostrophe has no sound of its own. Don’t insert a pause.</p>
      <figure className="row compare"><Tile item="ball" /><b lang="uk">і<mark>м’я́</mark>　<mark>м’я</mark>ч</b> — ball</figure>
      <Cue action="repeat" />
      <Reader rows={[[word(w.i), word(w.name)], [word(w.ball), word(w.name)], [l.whatThis, l.thisBall], [l.nameOlena, l.nameAndrii]]} repeat />
      <details className="pen-lesson"><summary>✍️ {w.write.uk} ім’я́</summary>
        <Trace lines={['ім', 'я', w.name.uk, w.ball.uk]} />
        <ol>
          <li>Write <b>ім</b>.</li>
          <li>Leave a small space for the apostrophe and write <b>я</b>.</li>
          <li>Add the apostrophe above the line between <b>м</b> and <b>я</b>.</li>
        </ol>
        <p>The apostrophe belongs to the word. The stress mark is a reading aid.</p>
        <Cue action="write" />
        <div className="copies"><Script text="ім’я́　ім’я́" /><Script text={l.nameMarta.uk} /><Script text="м’яч　м’яч" /><Script text={l.thisBall.uk} /></div>
      </details>
      <h3>{inline(l.fields)}</h3>
    </div>
    <p>Cover the examples. Say the two missing labels, then write them by hand.</p>
    <button className="action" type="button" onClick={() => { cover(!covered); document.getElementById('name')?.scrollIntoView(); }}>{covered ? 'Show the examples' : 'Cover the examples'}</button>
    {covered && <div className="card">
      <p>1. __________: <b lang="uk">{w.marta.uk}</b></p>
      <div className="row">2. __________: <div className="print"><Tile item="marta" /></div></div>
      <Attempt><Reader rows={[l.nameMarta, word(w.photo), [word(w.name), word(w.photo)]]} />
        <p>Check the apostrophe in the first label and the two ovals in the capital letter of the second.</p>
      </Attempt>
    </div>}
    <h3>{inline(w.and, capital(w.and))} {inline(w.where)} ’, дж {inline(w.plus)} дз?</h3>
    <p>Where do they go in the alphabet?</p>
    <p>The apostrophe isn’t a letter. <b>Дж</b> and <b>дз</b> are combinations of letters. None of the three has a separate place in the alphabet.</p>
    <AlphabetChart compact /><div className="row read" lang="uk">дж　дз　’</div>
    <p>All 33 letters are still there.</p>
  </section>;
}

function ListenAndWrite() {
  return <section id="dictation">
    <h2>10. <Cue action="listen" /> <Cue action="write" /></h2>
    <Repeat />
    <p>Listen, tap the stressed vowel and repeat the word.</p>
    <Situations>{[w.phone, w.name, w.button, w.cafe, w.photo, w.porch].map((clip, i) =>
      <Stress key={clip.id} clip={clip} number={i + 1} />)}</Situations>
    <Cue action="listen" /><Reader rows={[[word(w.alphabet), word(w.altStress)]]} />
    <p>Both stresses are correct. In this lesson, you’ll usually hear {inline(w.alphabet)}.</p>
    <h3><Cue action="write" /></h3>
    <p>Now put your phone or computer where you can hear it without seeing the screen. Write each line by hand.</p>
    <p>You’ll hear it twice.</p>
    <Dictation />
    <p>Check your capital letters, joins and punctuation. Stress marks are optional in your handwriting. Apostrophes are not.</p>
    <p>Keep one more line free in your notebook. You’ll use it at the very end.</p>
  </section>;
}

const parts = {
  start: 'At the café', soup: 'Щ щ', who: 'Who or what?', more: 'More juice', photo: 'Ф ф',
  where: 'Here or there?', porch: 'Ґ ґ', alphabet: 'Alphabet', sounds: 'Two letters', name: 'First name',
  dictation: 'Dictation', meetup: 'The meetup', album: 'Photo album', conversation: 'Your conversation',
  night: 'Your last line', words: 'My words',
};
const gaps = { pause: quiet(1.5), write: quiet(7) };
export default function Trial({ files, sources }: { files: AudioFiles; sources?: AudioFiles }) {
  const [night, setNight] = useState(false);
  const [last, setLast] = useState(false);
  return <div data-trail-post="" data-theme={night ? 'dark' : 'light'} className="learning">
    <Speech files={{ ...files, ...gaps }} sources={sources} words={vocabulary}>
      <main data-a1-lesson="6">
        <Progress lesson={6} parts={parts} night={night} toggle={() => setNight(!night)} />
        <article id="main-text">
          <AtTheCafe /><WhoOrWhat /><MoreJuice /><Photos /><Porch /><Alphabet /><Sounds /><Names /><ListenAndWrite />
          <Meetup /><Album /><ConversationPractice /><GoodNight last={last} setLast={setLast} />
          {!last && <WordList />}
        </article>
      </main>
    </Speech>
  </div>;
}
