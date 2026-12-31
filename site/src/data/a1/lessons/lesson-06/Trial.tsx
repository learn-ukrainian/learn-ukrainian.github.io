import { useState } from 'react';
import { Opening, Part, Progress, Subheading } from '../../../../trail-post/lesson/Progress';
import { Badge, Conversation, Line, Speech, Turn, directions, type AudioFiles, type Clip } from '../../../../trail-post/lesson/Speech';
import { Attempt, CoverWords, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { Card, Joined, Trace, Writing } from '../../../../trail-post/lesson/LetterPractice';
import { alphabetRows } from '../lesson-01/alphabet';
import { commands, lines as l, marta, reading, roman, spoken, talks, vocabulary, w } from './sounds';
import { Jam, Juice, Location, Lunch, Menu, Photo, Tile } from './CafeArt';
import { AlphabetChart, Ask, ContactOrder, Dictation, HearLetter, Order, Reader, Respond, Script, Situations, Stress, capital, inline, quiet, word } from './Exercises';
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
    <Opening id="start" title={inline(l.whatThis)} picture={
      <figure><Lunch /><figcaption className="friends"><Badge person={marta} first /><Badge person={roman} first /></figcaption></figure>
    }>
      <p>{inline(l.whatThis)} — What's this?</p>
    </Opening>
    <Turn exchange={talks.menu.lines[0]} help="repeat" />
    <p>{inline(w.what, capital(w.what))} means “what” and {inline(w.this)} means “this”. There’s no separate word for “is” in this question.</p>
    <Part id="soup" title="Щ щ">
      <LetterCard upper="Щ" item="soup" />
      <Cue action="listen" />
      <Reader rows={[[word(w.school), word(w.man), word(w.what)], l.schoolManWhat, twice(w.soup)]} />
      <p>Say the <b>ш</b> at the start of {inline(w.school)}. Go straight into the <b>ч</b> at the start of {inline(w.man)}. The letter <b>щ</b> stands for both sounds together.</p>
      <p><b lang="uk">щ → ш + ч</b></p>
      <Cue action="repeat" />
      <Reader rows={[twice(w.what), twice(w.soup)]} repeat />
      <p>Keep both sounds at the end of {inline(w.soup)}. Don’t add a vowel after them.</p>
      <Subheading>{inline(l.whatSoup)}</Subheading>
      <div className="reference beside">
        <figure><Menu /></figure>
        <div><Cue action="listen" /><Conversation {...talks.menu} /></div>
      </div>
      <p>{inline(l.whatThis)} — What's this?<br />{inline(l.thisSoup)} — It's borshch.</p>
      <p>When {inline(w.marta)} points to the bread, she shortens her question to {inline(l.andThis)} — And this?</p>
      {readRepeat}
      <Reader rows={[[l.whatThis, l.thisSoup], [l.whatThis, l.thisBread]]} repeat />
      <p>The same two sounds come at the beginning of {inline(w.what)} and at the end of {inline(w.soup)}.</p>
    </Part>
  </>;
}

function WhoOrWhat() {
  const questions = [
    ['bread', false, 1, l.whatBread], ['roman', false, 0, l.whoRoman], ['cat', true, 1, l.whoCat],
    ['juice', true, 0, l.whatJuice], ['soup', false, 1, l.whatSoup], ['marta', true, 1, l.whoMarta],
  ] as const;
  return <Part id="who" title={inline(l.whoWhat)}>
    <div className="triptych">{(['marta', 'cat', 'soup'] as const).map((item, i) => <figure key={item}>
      <Tile item={item} /><Turn exchange={reading([l.whoMarta, l.whoCat, l.whatSoup][i])} help="repeat" />
    </figure>)}</div>
    <p>Use {inline(w.who)} for a person or animal and {inline(w.what)} for a thing.</p>
    {readRepeat}
    <Reader rows={[[l.whoThis, l.whatThis], [l.isCat, l.thisCat], [l.isSoup, l.thisSoup]]} repeat />
    <ul><li>To find out what something is, ask {inline(l.whatThis)} — What's this?</li><li>To check a guess, ask {inline(l.isSoup)} — Is this borshch?</li></ul>
    <Subheading>{inline(l.chooseQuestion)}</Subheading>
    <p>Choose the question for each picture. Say it aloud before checking.</p>
    <Situations>{questions.map(([item, reversed, answer, model], i) => <div key={item} className="reference pick-picture">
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
      <CoverWords cover="Hide words" uncover="Show words">
        <div className="copies">{['Що　що　що', 'борщ　борщ', l.whatThis.uk, l.thisSoup.uk].map(text => <Script key={text} text={text} />)}</div>
      </CoverWords>
      <p>Cover the examples. Write the question and answer once more.</p>
      <p>__________?　__________.</p>
      <Attempt><Reader rows={[l.whatThis, l.thisSoup]} /></Attempt>
      <p>Check your <b>Щ</b> and <b>щ</b>. Both need a little loop below the line to distinguish them from <b>Ш</b> and <b>ш</b>.</p>
    </details>
  </Part>;
}

function MoreJuice() {
  return <Part id="more" title={inline(l.moreQ)}>
    <Cue action="listen" />
    <Situations>{(['offer', 'pour', 'decline', 'request'] as const).map(scene => <div key={scene}>
      <div className="reference beside"><figure><Juice scene={scene} /></figure><Conversation {...talks[scene]} /></div>
      {scene === 'pour' && <><p>{inline(l.moreQ)} — More?</p><p>Listen to how {inline(w.marta)} politely declines an offer, then asks for more.</p></>}
    </div>)}</Situations>
    <p>{inline(l.morePlease)} — More, please!</p>
    <Cue action="repeat" />
    <Reader rows={[[l.whatQ, l.moreQ], l.whatThis, l.morePlease, l.yesPlease, l.noThanks]} repeat />
    <Subheading>Your turn</Subheading>
    <p>Speak in each pause. You start the first exchange.</p>
    <Situations>
      <div className="reference"><Juice scene="youOffer" /><p>1. Offer {inline(w.roman)} more juice. __________</p>
        <Ask before={null} reply={spoken(roman, l.romanYes)} sample={l.youMore} /></div>
      <div className="reference"><Juice scene="accept" /><p>2. Accept {inline(w.marta)}’s offer. __________</p>
        <Respond hidden prompt={spoken(marta, l.martaMore)} answers={[l.youYes, l.youRequest]} /></div>
      <div className="reference"><Juice scene="refuse" /><p>3. Decline politely. __________</p>
        <Respond hidden prompt={spoken(marta, l.martaMore)} answers={[l.youNo]} /></div>
    </Situations>
    <p>Did your offer sound like a question? Did you pronounce both sounds in <b>щ</b>?</p>
  </Part>;
}

function Photos() {
  const objects = ['photo', 'phone', 'cafe'] as const;
  return <>
    <Part id="photo" title="Ф ф">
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
    </Part>
    <Part id="where" title={inline(l.wherePhone)}>
      <div className="reference beside">
        <figure><Location scene="find" /></figure>
        <div><Cue action="listen" /><Conversation {...talks.find} /></div>
      </div>
      <Cue action="read" /><Reader rows={[l.nearFar, l.cafeLocation]} />
      <div className="reference beside"><figure><Location scene="terrace" /></figure><Conversation {...talks.terrace} /></div>
      <p>{inline(l.whereThis)} — Where is this?</p>
      <Subheading>{inline(l.hereThere)}</Subheading>
      <div className="reference beside"><figure><Location scene="seat" /></figure>
        <div>
          <p>The picture shows the view from your seat at the café. Answer {inline(w.marta)}’s questions aloud.</p>
          <Situations>{[l.askPhone, l.askPhoto, l.askSoup, l.askSchool].map((line, i) =>
            <Respond key={line.id} prompt={spoken(marta, line)} answers={[[l.youPhone, l.youThere], [l.youPhoto, l.youHere], [l.youSoup], [l.youSchool, l.youThere]][i]} />)}
          </Situations>
        </div>
      </div>
      <p>Use {inline(w.here)} for what’s near you, {inline(w.there)} for what’s farther away.</p>
    </Part>
  </>;
}

function Porch() {
  const pair = [word(w.hanna), word(w.porch)];
  return <Part id="porch" title="Ґ ґ">
    <LetterCard upper="Ґ" item="porch" />
    <p><b>Ґ</b> and <b>Г</b> are different letters. Notice the little upward turn on printed <b>Ґ</b>.</p>
    <div className="row compare contrast">{(['hanna', 'porch'] as const).map(item =>
      <figure key={item}><Tile item={item} /><Line clip={w[item]} help="known" mark={w[item].uk[0].toLowerCase()} /></figure>)}</div>
    <p>{inline(w.hanna)} is a woman’s name.</p>
    <Cue action="listen" /><Reader rows={[pair, l.hannaPorch, l.thisHanna]} />
    <p>Listen to the beginnings. <b>Г</b> has a continuous, breathy sound. <b>Ґ</b> begins with a brief stop and release.</p>
    <Cue action="repeat" /><Reader rows={[pair, [word(w.porch), l.thisPorch]]} repeat />
    <Subheading>Г чи Ґ?</Subheading>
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
      <CoverWords cover="Hide words" uncover="Show words">
        <div className="copies"><Script text="Ґа　ґа　ґу" /><Script text="Ґа́нок　ґа́нок" /></div>
      </CoverWords>
      <p>Cover the models. Write both forms from memory.</p>
      <p>__________　__________</p>
      <Attempt><Joined text="Ґ ґ" /></Attempt>
      <p>Can you distinguish both of your letters from <b>Г г</b>?</p>
    </details>
  </Part>;
}

function Alphabet() {
  return <Part id="alphabet" title={inline(w.alphabet, capital(w.alphabet))}>
    <Reader rows={[twice(w.alphabet), l.fourWords]} />
    <p>{inline(w.alphabet, capital(w.alphabet))} — alphabet.</p>
    <p>Here are all <b>33 Ukrainian letters</b> in print and handwriting. The three in colour are <b>Ґ</b>, <b>Ф</b> and <b>Щ</b>.</p>
    <AlphabetChart />
    <p>Read these groups in alphabetical order.</p>
    <ul className="neighbours" lang="uk">{['Г → Ґ → Д', 'Е → Є → Ж', 'И → І → Ї → Й', 'У → Ф → Х', 'Ш → Щ → Ь → Ю → Я'].map(row => <li key={row}>{row}</li>)}</ul>
    <Subheading>Put the letters in order</Subheading>
    <p>Use the alphabet above for the first row. Then try without it.</p>
    <div className="cards">
      {letterRows.slice(0, 3).map(([letters, answer], i) =>
        <Order key={letters} number={i + 1} letters={letters} answer={answer} />)}
    </div>
    <Subheading>{inline(l.names)}</Subheading>
    <p>{inline(l.whoElse)} — And who else?</p>
    <p>Put the names in alphabetical order, as in a contact list. Look at the first letter of each name.</p>
    <ContactOrder />
    <details><summary>More practice</summary>
      <div className="cards">{letterRows.slice(3).map(([letters, answer], i) =>
        <Order key={letters} number={i + 1} letters={letters} answer={answer} />)}</div>
    </details>
  </Part>;
}

function Sounds() {
  const [extra, setExtra] = useState(false);
  const items: [Clip, string[], number][] = [
    [w.school, ['щ', 'ш'], 1], [w.photo, ['ф', 'х'], 0], [w.jam, ['ж', 'дж'], 1], [w.more, ['ш', 'щ'], 1],
    [w.bell, ['з', 'дз'], 1], [w.button, ['дж', 'дз'], 1], [w.phone, ['ф', 'х'], 0],
  ];
  const pair = <button type="button" className="choice" onClick={() => setExtra(!extra)} aria-expanded={extra}>дж</button>;
  return <Part id="sounds" title={inline(l.combinations)}>
    <p>In {inline(w.soup)}, one letter represents two sounds. In {inline(w.jam)} and {inline(w.bell)}, two letters represent one sound.</p>
    <Subheading>дж</Subheading>
    <div className="reference beside">
      <figure><Jam /><Line clip={w.jam} mark="дж" help="known" /> — jam</figure>
      <div><Cue action="listen" /><Reader rows={[twice(w.jam), l.thisJam, l.breadJam]} /></div>
    </div>
    <p>In {inline(w.jam)}, the letters <b>дж</b> make one sound. Don’t pause between them.</p>
    <Cue action="repeat" /><Reader rows={[[word(w.jam), l.thisJam]]} repeat />
    <Subheading>дз</Subheading>
    <div className="reference beside">
      <figure><Tile item="bell" /><Line clip={w.bell} mark="дз" help="known" /> — bell</figure>
      <Reader rows={[twice(w.bell), [word(w.sound), word(w.bell)]]} />
    </div>
    <p>In {inline(w.bell)}, <b>дз</b> also makes one sound.</p>
    <div className="reference beside">
      <figure className="button-word"><Photo scene="sleeve" /><Line clip={w.button} mark="ґдз" help="known" /> — button on clothing</figure>
      <div><Repeat /><Reader rows={[[word(w.porch), word(w.button)], [word(w.bell), word(w.button)], l.bellButton, [l.thisButton, l.thisJam]]} repeat /></div>
    </div>
    <p>Listen for <b>дз</b> at the beginning of {inline(w.bell)} and in the middle of {inline(w.button)}.</p>
    <table><thead><tr><th>{inline(w.word, capital(w.word))}</th><th>Listen for</th></tr></thead>
      <tbody>{[w.jam, w.bell, w.button].map((clip, i) => <tr key={clip.id} className={i === 2 ? 'button-word' : ''}>
        <td><Line clip={clip} mark={['дж', 'дз', 'ґдз'][i]} help="known" /></td><td>{[pair, 'дз', 'ґ, дз'][i]}</td>
      </tr>)}</tbody>
    </table>
    <Subheading>{inline(l.letterSound)}</Subheading>
    <p>{inline(w.letter, capital(w.letter))} — letter. {inline(w.sound, capital(w.sound))} — sound.</p>
    <table><thead><tr><th>{inline(w.word, capital(w.word))}</th><th>Letters highlighted</th><th>Sounds they represent</th></tr></thead>
      <tbody>{[w.soup, w.jam, w.bell].map((clip, i) => <tr key={clip.id}>
        <td><Line clip={clip} mark={['щ', 'дж', 'дз'][i]} help="known" /></td><td>{i ? 2 : 1}</td><td>{i ? 1 : 2}</td>
      </tr>)}</tbody>
    </table>
    <Reader rows={[[word(w.one), word(w.two)], [word(w.two), word(w.one)]]} repeat />
    <div className="row"><button type="button" className="choice" aria-expanded={extra} onClick={() => setExtra(!extra)}>ж</button>{pair}</div>
    {extra && <div className="note"><Reader rows={[[word(w.womanDrill), word(w.jam)]]} repeat /><p>{inline(w.woman, capital(w.woman))} — woman.</p></div>}
    <details className="pen-lesson"><summary>✍️ {w.write.uk} дж, дз</summary>
      <Trace lines={['дж', 'дз', 'джем', 'дзвін', 'ґудзик']} />
      <div className="copies"><Script text="дж　дз　дж　дз" /><Script text="джем　дзвін" /><Script text="ґу́дзик　Ґу́дзик" /></div>
      <p>In these words, each letter pair makes one sound.</p>
    </details>
    <Subheading><Cue action="listen" /></Subheading>
    <p>Choose the letter or pair of letters that matches what you hear. In 1–5, listen to the beginning of the word. In 6–7, listen to the middle.</p>
    <Situations>{items.map(([clip, options, answer], i) => <div key={clip.id}>
      <HearLetter number={i + 1} clip={clip} options={options} answer={answer} middle={i >= 5} />
    </div>)}</Situations>
  </Part>;
}

function Names() {
  return <Part id="name" title={inline(w.name, capital(w.name))}>
    <CoverWords cover="Hide words" uncover="Show words">
      <div className="cards">{(['marta', 'roman'] as const).map(name =>
        <div className="id-card" key={name}><Tile item={name} />
          <span lang="uk">Ім<mark>’</mark>я́: {w[name].uk}</span>
        </div>)}</div>
      <Cue action="listen" /><Reader rows={[word(w.name), l.nameMarta, l.nameRoman]} />
      <p>{inline(w.name, capital(w.name))} — name, first name.</p>
      <p>The mark <b>’</b> is an apostrophe.</p>
      <p>In {inline(w.name)}, the <b>м</b> stays hard. After the apostrophe, <b>я</b> represents <b>й + а</b>, as in the word {inline(w.i)} (“I”).</p>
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
      <Subheading>{inline(l.fields)}</Subheading>
    </CoverWords>
    <p>Cover the examples. Say the two missing labels, then write them by hand.</p>
    <div className="card">
      <p>1. __________: <b lang="uk">{w.marta.uk}</b></p>
      <div className="row">2. __________: <div className="print"><Tile item="marta" /></div></div>
      <Attempt><Reader rows={[l.nameMarta, word(w.photo), [word(w.name), word(w.photo)]]} />
        <p>Check the apostrophe in the first label and the two ovals in the capital letter of the second.</p>
      </Attempt>
    </div>
    <Subheading>{inline(w.and, capital(w.and))} {inline(w.where)} ’, дж {inline(w.plus)} дз?</Subheading>
    <p>Where do they go in the alphabet?</p>
    <p>The apostrophe isn’t a letter. <b>Дж</b> and <b>дз</b> are combinations of letters. None of the three has a separate place in the alphabet.</p>
    <AlphabetChart compact /><div className="row read" lang="uk">дж　дз　’</div>
  </Part>;
}

function ListenAndWrite() {
  return <Part id="dictation" title={<><Cue action="listen" /> <Cue action="write" /></>}>
    <Subheading><Cue action="listen" /> <Cue action="repeat" /></Subheading>
    <p>Listen, tap the stressed vowel and repeat the word.</p>
    <Situations>{[w.phone, w.name, w.button, w.cafe, w.photo, w.porch].map((clip, i) =>
      <Stress key={clip.id} clip={clip} number={i + 1} />)}</Situations>
    <Cue action="listen" /><Reader rows={[[word(w.alphabet), word(w.altStress)]]} />
    <p>Both stresses are correct. In this lesson, you’ll usually hear {inline(w.alphabet)}.</p>
    <Subheading><Cue action="write" /></Subheading>
    <p>Write each line by hand without looking at the screen. Each line plays twice.</p>
    <Dictation />
    <p>Check your capital letters, joins and punctuation. Stress marks are optional in your handwriting. Apostrophes are not.</p>
  </Part>;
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
        <Progress lesson={6} parts={parts} night={night} toggle={() => setNight(!night)}>
          <article>
            <AtTheCafe /><WhoOrWhat /><MoreJuice /><Photos /><Porch /><Alphabet /><Sounds /><Names /><ListenAndWrite />
            <Meetup /><Album /><ConversationPractice /><GoodNight last={last} setLast={setLast} />
            <div className="ending" aria-hidden={last} inert={last}><WordList /></div>
          </article>
        </Progress>
      </main>
    </Speech>
  </div>;
}
