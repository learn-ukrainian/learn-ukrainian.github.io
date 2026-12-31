import { useState } from 'react';
import { Progress } from '../../../../trail-post/lesson/Progress';
import { Conversation, directions, Line, Speaking, Speech, Turn, type AudioFiles } from '../../../../trail-post/lesson/Speech';
import { Attempt, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { MyWords } from '../../../../trail-post/lesson/MyWords';
import { commands, learner, people, recordings, say, talks, turn, vocabulary, type Id } from './sounds';
import { BlankCard, Cafe, Camera, Desk, Family, Friends, Gallery, MapPlan, Photo, Phone, Signs, Visitor, pictures } from './Meetup';
import { Card, Captions, Dictation, Joins, Reminder, Stress } from './Practice';
import list from './words-9.json';
import '../../../../trail-post/lesson/art.css';
import '../../../../trail-post/lesson/learning.css';
import './meetup.css';

const { Cue, Repeat } = directions(commands);
const inline = (id: Id, text?: string) => <Line clip={say(id)} text={text} help="known" />;
const choose = <span className="cue">{inline('read-86')}</span>;
const ask = <span className="cue">{inline('read-87')}</span>;
const answer = <span className="cue">{inline('read-83')}</span>;
const check = <span className="cue">{inline('read-84')}</span>;
const listen = <Cue action="listen" />;
const read = <Cue action="read" />;

function Reader({ ids, pause }: { ids: Id[]; pause?: boolean }) {
  return <div className="reader">{ids.map(id => <Turn key={id} exchange={turn(id)} help="repeat" pause={pause} />)}</div>;
}

// Some exchanges start with the learner, or end with a reply that needs no further pause.
function Speak({ ids, first, last }: { ids: Id[]; first?: boolean; last?: Id }) {
  return <div className="prompts">
    <Speaking learner={learner} prompts={ids.map(turn)} learnerFirst={first} gaps={ids.map(() => '…')} />
    {last && <Turn exchange={turn(last)} hidden />}
  </div>;
}

function Welcome() {
  return <>
    <header id="start">
      <div>
        <h1>9. {inline('read-1')}</h1>
        <p>Your first conversation in Ukrainian — from saying hello to saying goodbye.</p>
        <p>You're going to a photography meetup. Your friends {inline('read-10', 'Ма́рта')} and {inline('read-11', 'Рома́н')} are already there. You'll meet other people, talk about photos and even take a turn welcoming visitors.</p>
      </div>
      <div className="note">
        <p>Have a pen and paper ready. Allow about 40–45 minutes.</p>
        <p><strong>Speak during the pauses.</strong> Try each conversation before opening the model. In the models, {inline('word-255')} takes your part. Use your own name and city.</p>
      </div>
    </header>
    <section id="welcome">
      <h2>1. {inline('welcome-1')}</h2>
      <p>{inline('word-256')} is welcoming visitors. {inline('read-10', 'Ма́рта')} is meeting her for the first time. They use polite forms with each other.</p>
      <div className="beside" id="main-text">
        <figure><Desk scene="welcome" /></figure>
        <div>
          <p>{listen} {read}</p>
          <Conversation {...talks.welcome} introduce={[people.Marta, people.Olena]} />
        </div>
      </div>
      <p>Missed something? {inline('read-10', 'Ма́рта')} uses the polite form {inline('line-55')} With a friend, say {inline('read-104')}</p>
      <Repeat />
      <Reader ids={['line-47', 'line-51', 'line-55', 'line-59']} pause />
    </section>
  </>;
}

function NameCard() {
  return <section id="card">
    <h2>2. {inline('read-3')}</h2>
    <p>Now it's your turn at the welcome desk. {inline('word-256')} hands you a blank card.</p>
    <div className="beside">
      <figure><Desk scene="card" /></figure>
      <div>
        <p>{listen} {answer}</p>
        <ol>
          <li>Return the greeting.</li>
          <li>Introduce yourself. Ask what to write.</li>
          <li>Ask her to repeat the instructions.</li>
          <li>Thank her.</li>
        </ol>
        <Speak ids={['card-1', 'card-3', 'card-5', 'card-7']} last="card-9" />
      </div>
    </div>
    <Attempt><Conversation {...talks.card} introduce={[people.Emma]} /></Attempt>
    <p>{check} Did you introduce yourself, ask a question and get the information repeated?</p>
    <h3>{inline('read-4')}</h3>
    <p>Look at your friends' handwritten cards.</p>
    <div className="two"><Card lines={['Ма́рта', 'Ки́їв']} /><Card lines={['Рома́н', 'Оде́са']} /></div>
    <p>{read} {listen}</p>
    <div className="two"><Turn hidden exchange={turn('line-130')} /><Turn hidden exchange={turn('line-132')} /></div>
    <p>Before making your card, practise two joins.</p>
    <div className="beside">
      <div>
        <p><strong>мі</strong></p>
        <p>Start with the little rising curve of <strong>м</strong>. Go up, down, up and down again, rounding the bottom of each long downward stroke. Continue straight into <strong>і</strong>. Finish the join before adding the dot.</p>
        <Joins pair="мі" word="мі́сто" />
      </div>
      <div>
        <p><strong>їв</strong></p>
        <p>Write <strong>ї</strong> with its two dots. From its rounded bottom, go up into the tall loop of <strong>в</strong>. Come down and form its small lower oval.</p>
        <Joins pair="їв" word="Ки́їв" />
      </div>
    </div>
    <p><Cue action="write" /></p>
    <ol>
      <li><span lang="uk">мі</span> — {inline('word-264')}</li>
      <li><span lang="uk">їв</span> — {inline('read-8', 'Ки́їв')}</li>
    </ol>
    <Reader ids={['line-157']} />
    <p><span className="cue">✍️ {inline('read-70')}</span></p>
    <p>Make your own card in joined handwriting. Use the Ukrainian spellings from lesson 8. Leave out the stress marks.</p>
    <BlankCard />
    <Attempt><Card lines={['Е́мма', 'Ло́ндон']} /><Turn exchange={turn('line-171')} first help="repeat" /></Attempt>
    <p>{check} Check both capital letters, the joins and any dots above your letters. Keep your card — you'll use it again.</p>
  </section>;
}

const verbs = ['read-88', 'read-90', 'read-92', 'read-94'] as const;
const examples = ['line-51', 'line-59', 'read-93', 'line-55'] as const;
const letters = ['А', 'Б', 'В', 'Г'];

function Cities() {
  return <section id="cities">
    <h2>3. {inline('read-5')}</h2>
    <p>Two photos have come loose from their handwritten captions. Help put them back together.</p>
    <div className="two">
      <figure><Photo subject="sea" /><figcaption>А</figcaption></figure>
      <figure><Photo subject="city" /><figcaption>Б</figcaption></figure>
    </div>
    <Captions />
    <p>{read} {listen}</p>
    <div className="two"><Turn hidden exchange={turn('line-185')} /><Turn hidden exchange={turn('line-187')} /></div>
    <p>{choose}</p>
    <SetWithKey count={3} model={<>{check}<Captions matched /></>}>
      <Question number={1} prompt={<>Which photo would you choose for a postcard of the capital?</>}
        options={[say('read-6'), say('read-7')]} answer={1} explanation={say('line-378').uk} />
      <Question number={2} prompt={<>Which city belongs on the back of the seaside photo?</>}
        options={[say('read-8'), say('read-9')]} answer={1} />
      <Question number={3} prompt={<>Whose caption goes with photo <span lang="uk">А</span>?</>}
        options={[say('read-10'), say('read-11')]} answer={1} />
    </SetWithKey>
    <h3>{inline('read-12')}</h3>
    <p>A visitor called {inline('word-279')} stops to look at your photo. You're meeting for the first time. Use polite forms.</p>
    <div className="beside">
      <figure><Visitor /></figure>
      <div>
        <p>{listen} {answer}</p>
        <p>Introduce yourself. Then tell her what the photo shows. Use the city name on your card.</p>
        <Speak ids={['visitor-1', 'visitor-3']} />
        <Attempt><Conversation {...talks.visitor} introduce={[people.Lesia]} /></Attempt>
      </div>
    </div>
    <p>You could also start with {inline('read-105')}</p>
    <p>{check} Did you use {inline('read-106')} and the name of your city exactly as it appears on your card?</p>
    <h3>{inline('read-13')}</h3>
    <p>A quick look back at the words you've used today.</p>
    <p>{inline('read-88', 'Жи́ти')} means <em>to live</em>. {inline('read-107')} means <em>I live</em>. The <strong>в</strong> inside {inline('word-273')} is part of the word. The separate <strong>в</strong> in {inline('read-93', 'Я живу́ в Ки́єві')} means <em>in</em>.</p>
    <p>{inline('read-94', 'Дя́кувати')} means <em>to thank</em>. You already know how to do it: {inline('word-266', 'Дя́кую!')}</p>
    <Reader ids={['line-265', 'line-267']} />
    <p>{choose} Match each dictionary form to a line you could say.</p>
    <table lang="uk"><tbody>{verbs.map((id, i) => <tr key={id}>
      <td>{i + 1}. {say(id).uk}</td><td>{letters[i]}. {say(examples[i]).uk}</td>
    </tr>)}</tbody></table>
    <div className="cards">{[2, 0, 3, 1].map((key, i) =>
      <div key={i}><SetWithKey count={1} model={<p>{letters[key]} — <Line clip={say(verbs[i])} /> <Line clip={say(examples[key])} /></p>}>
        <Question number={i + 1} prompt={say(verbs[i]).uk} options={letters} answer={key} />
      </SetWithKey></div>)}</div>
  </section>;
}

function Exhibition() {
  return <section id="exhibition">
    <h2>4. {inline('read-14')}</h2>
    <p>The next wall shows everyday life in Ukrainian cities. Look at the three numbered photographs.</p>
    <Gallery subjects={['shop', 'restaurant', 'school']} />
    <Repeat />
    <Reader ids={['line-295']} pause />
    <p>{choose} Give each photograph its caption.</p>
    <SetWithKey count={3} model={<Reader ids={['line-324', 'line-326', 'line-328']} />}>
      <Question number={1} prompt={say('read-15').uk}
        options={[say('line-324'), say('read-17'), say('read-18')]} answer={0} />
      <Question number={2} prompt={say('read-19').uk}
        options={[say('read-17'), say('read-18'), say('line-326')]} answer={2} />
      <Question number={3} prompt={say('read-21').uk}
        options={[say('line-328'), say('read-23'), say('read-24')]} answer={0} />
    </SetWithKey>
    <h3>{inline('cafe-1')}</h3>
    <p>Around the corner, three photographers have caught details you might walk past.</p>
    <Gallery subjects={['poppy', 'button', 'cinema']} />
    <p>{listen} {choose} Match the labels to the photographs.</p>
    <Reader ids={['line-340']} />
    <Question number={1}
      options={[say('read-95'), say('line-362', 'кіно́'), say('read-97')]} answer={0} />
    <Question number={2}
      options={[say('line-362', 'Кіно́'), say('read-97', 'ґу́дзик'), say('read-95', 'мак.')]} answer={1} />
    <Question number={3}
      options={[say('read-97', 'Ґу́дзик'), say('read-95', 'мак'), say('line-362', 'кіно́.')]} answer={2} />
    <h3>{inline('read-26')}</h3>
    <p>Listen to five captions from the exhibition. Tap the stressed vowel in the highlighted word.</p>
    <p>{listen} {choose}</p>
    <Stress />
  </section>;
}

function FriendsAtTheMeetup() {
  return <section id="friends">
    <h2>5. {inline('read-27')}</h2>
    <p>Your phone rings. It's {inline('read-11', 'Рома́н')}, your friend. You use {inline('word-293')} with each other. He's looking for you in the crowd.</p>
    <figure><Phone /></figure>
    <p>{listen} {choose} Choose what you could say next. Then say it aloud.</p>
    <SetWithKey count={2} model={<Conversation {...talks.phone} introduce={[people.Roman]} />}>
      <Question number={1} heard={turn('phone-1')}
        options={[say('read-28'), say('desk-16'), say('line-374')]} answer={0} />
      <Question number={2} heard={turn('phone-3')}
        options={[say('where-2'), say('phone-4'), say('where-4')]} answer={1} />
    </SetWithKey>
    <p>You recognise {inline('word-299')} (<em>a matter</em>) and {inline('word-294')} (<em>things, affairs</em>). In conversation, listen for the whole question: {inline('read-109')}</p>
    <h3>{inline('read-34')}</h3>
    <p>{inline('read-11', 'Рома́н')} comes over with a friend. You're all peers and use {inline('word-293')}. You haven't met his friend before.</p>
    <div className="beside">
      <figure><Friends /></figure>
      <div>
        <p>{listen} {read}</p>
        <Conversation {...talks.friend} introduce={[people.Oleh]} />
      </div>
    </div>
    <p>{inline('read-10', 'Ма́рта')} joins you and looks at the photo on the phone.</p>
    <div className="beside">
      <figure><Friends pointing /></figure>
      <Conversation {...talks.friends} />
    </div>
    <h3>{inline('read-35')}</h3>
    <p>{choose} Which pair of lines fits each first meeting?</p>
    <Question number={1} prompt={<>An adult you don't know at a welcome desk.</>}
      options={[say('read-36'), say('read-1')]} answer={1} />
    <Question number={2} prompt={<>A new acquaintance in your informal group of friends.</>}
      options={[say('read-36'), say('read-1')]} answer={0} />
    <h3>{inline('read-37')}</h3>
    <p>Try the meeting with {inline('word-302')} a different way. This time, <strong>ask his name before giving yours</strong>.</p>
    <ol>
      <li>Greet him first.</li>
      <li>Ask his name.</li>
      <li>Listen for his question and answer it.</li>
      <li>Respond to his last line.</li>
    </ol>
    <Speak first ids={['friend-4', 'line-509', 'friend-8']} />
    <Attempt><Reader ids={['friend-3', 'line-523', 'line-525', 'friend-7']} /></Attempt>
    <p>{check} Did you recognise the short question asking your name in return? You don't need to use that short question yourself.</p>
  </section>;
}

function FamilyPhotos() {
  return <section id="family">
    <h2>6. {inline('read-38')}</h2>
    <p>{inline('read-10', 'Ма́рта')} shows you and your friends some family photos on her phone.</p>
    <div className="beside">
      <figure><Family /></figure>
      <div>
        <p>{listen} {read}</p>
        <Conversation {...talks.family} />
      </div>
    </div>
    <h3>{inline('read-39')}</h3>
    <p>Her parents are coming to the meetup for a family photograph. Listen to the difference between asking and telling.</p>
    <Repeat />
    <Reader ids={['line-563', 'line-567', 'line-571', 'line-575']} pause />
    <p>The words stay the same. Let your voice do the work.</p>
    <p>{listen} {choose} What did you hear?</p>
    <div className="cards">
      <Question number={1} heard={turn('line-575')}
        options={[say('line-571'), say('line-575')]} answer={1} />
      <Question number={2} heard={turn('line-563')}
        options={[say('line-567'), say('line-563')]} answer={1} />
      <Question number={3} heard={turn('line-571')}
        options={[say('line-575'), say('line-571')]} answer={1} />
      <Question number={4} heard={turn('line-567')}
        options={[say('line-563'), say('line-567')]} answer={1} />
    </div>
    <h3>{inline('read-40')}</h3>
    <p>{inline('read-10', 'Ма́рта')} is setting up the camera behind a tall display panel. You can see who's arrived; she can't.</p>
    <div className="beside">
      <figure><Camera scene="before" /></figure>
      <div>
        <p>{listen} {answer}</p>
        <p>Tell her where each parent is. You can use their names in the family or {inline('word-296')} and {inline('word-298')}.</p>
        <Speak ids={['parents-1', 'parents-3']} />
      </div>
    </div>
    <div className="beside">
      <figure><Camera scene="hidden" /></figure>
      <div>
        <p>Now you're behind the camera. Ask where her mother is, then where her father is.</p>
        <p>{ask}</p>
        <Speak first ids={['parents-6']} last="parents-8" />
      </div>
    </div>
    <Attempt>
      <Conversation {...talks.parents} />
      <div className="two"><Camera scene="before" /><Camera scene="after" /></div>
      <p>You could also use these shorter answers for the first picture:</p>
      <Conversation {...talks.where} />
    </Attempt>
    <p>{check} In the first picture: {inline('read-110')} Did you ask two questions beginning with {inline('word-292')} when you changed places?</p>
  </section>;
}

// Read independently first. Each answer unlocks its own spoken model.
function ReadQuestion({ number, id, options, correct }: { number: number; id: Id; options: Id[]; correct: number }) {
  const { speaker, line } = turn(id);
  const roman = speaker === people.Roman;
  const model = roman ? <Turn exchange={turn(id)} /> : <Line clip={line} />;
  return <div><SetWithKey count={1} model={model}>
    <Question number={number} answer={correct} options={options.map(option => say(option))}
      prompt={<span className="printed" lang="uk">{roman && <>{speaker.portrait} {speaker.label.uk}: </>}{line.uk}</span>} />
  </SetWithKey></div>;
}

function Break() {
  return <section id="cafe">
    <h2>7. {inline('read-41')}</h2>
    <p>Time for a break. {inline('read-11', 'Рома́н')} has found a table in the café.</p>
    <div className="beside">
      <figure><Cafe scene="meal" /></figure>
      <div>
        <p>{listen} {read}</p>
        <Conversation {...talks.cafe} />
      </div>
    </div>
    <h3>{inline('read-42')}</h3>
    <p>{choose} Which question would get each answer from {inline('read-11', 'Рома́н')}?</p>
    <ReadQuestion number={1} id="friend-2" options={['cafe-1', 'friend-1', 'where-1']} correct={1} />
    <ReadQuestion number={2} id="roman-718" options={['read-45', 'friend-1', 'cafe-1']} correct={2} />
    <ReadQuestion number={3} id="roman-723" options={['read-46', 'read-47', 'cafe-1']} correct={0} />
    <ReadQuestion number={4} id="roman-728" options={['read-48', 'read-49', 'friend-1']} correct={1} />
    <ReadQuestion number={5} id="roman-733" options={['cafe-1', 'friend-1', 'where-1']} correct={2} />
    <h3>{inline('more-1')}</h3>
    <div className="two"><Cafe scene="empty" /><Cafe scene="full" /></div>
    <p>{answer} Accept the first offer. Decline the second.</p>
    <Speak ids={['more-1', 'more-3']} />
    <Attempt>
      <Conversation {...talks.more} />
      <p>Another way to accept:</p>
      <Turn exchange={turn('line-778')} help="repeat" />
    </Attempt>
    <p>{check} Did you say yes the first time and no the second?</p>
    <h3>{inline('read-37')}</h3>
    <div className="beside">
      <figure><Cafe scene="offer" /></figure>
      <div>
        <p>Offer {inline('read-11', 'Рома́н')} more juice. Then answer his question and respond to his thanks.</p>
        <Speak first ids={['bread-2', 'bread-4']} />
        <Attempt><Conversation {...talks.bread} /></Attempt>
      </div>
    </div>
    <p>{check} Did {inline('read-111')} work both as <em>please</em> and as <em>you're welcome</em>?</p>
  </section>;
}

function Directions() {
  return <section id="directions">
    <h2>8. {inline('read-51')}</h2>
    <p>{inline('word-256')} needs someone to cover the welcome desk for ten minutes. Before you take her place, get your bearings.</p>
    <div className="beside">
      <figure><MapPlan /></figure>
      <div>
        <p>{read}</p>
        <table lang="uk"><tbody>
          <tr><td>ВХІД</td><td>КАФЕ́</td></tr>
          <tr><td>ВИ́ХІД</td><td>ТУАЛЕ́Т</td></tr>
          <tr><td>РЕСТОРА́Н</td><td>МЕТРО́</td></tr>
        </tbody></table>
        <figure><Signs /></figure>
      </div>
    </div>
    <Reader ids={['line-834', 'line-836', 'line-838', 'line-840', 'line-842']} />
    <p>{choose} Use the signs and your position on the plan.</p>
    <div className="cards">
      <ReadQuestion number={1} id="read-52" options={['read-53', 'read-54']} correct={0} />
      <ReadQuestion number={2} id="leaving-1" options={['read-56', 'leaving-2']} correct={1} />
      <ReadQuestion number={3} id="read-58" options={['next-11', 'read-60']} correct={0} />
      <ReadQuestion number={4} id="read-61" options={['read-62', 'next-9']} correct={1} />
      <ReadQuestion number={5} id="read-64" options={['read-65', 'read-66']} correct={0} />
      <div><SetWithKey count={1} model={<Line clip={say('line-842')} />}>
        <Question number={6} prompt={<span lang="uk">{say('line-842').uk}</span>}
          options={['No smoking.', 'No entry.']} answer={0} />
      </SetWithKey></div>
    </div>
    <h3>{inline('read-4')}</h3>
    <p>Make a small handwritten reminder for the desk.</p>
    <p><Cue action="write" /></p>
    <p>Look at the beginnings of these two words. The rest is the same.</p>
    <Reminder />
    <p>Trace both words once. Then write them beside the two places, keeping the model in view. Leave out the stress marks in your handwriting.</p>
    <ol><li>{inline('read-68')}</li><li>{inline('read-69')}</li></ol>
    <Attempt><Reminder complete /></Attempt>
    <p>{check} Did you keep <strong>від</strong> and <strong>за</strong> attached to the rest of each word?</p>
    <h3>✍️ {inline('read-70')}</h3>
    <p>Cover the signs. Write the two short words you hear in joined handwriting.</p>
    <Dictation ids={['line-909', 'line-913']} />
    <p>{check} Look closely at the beginning of each word: <strong>ви</strong> or <strong>в</strong>.</p>
    <p>Want one more go? Cover your handwritten reminder and try the two longer words from memory.</p>
    <Dictation ids={['line-930', 'line-934']} />
  </section>;
}

function DeskDuty() {
  return <section id="desk">
    <h2>9. {inline('read-1')}</h2>
    <p>You're at the welcome desk now. A new visitor arrives. You've never met. Use polite forms.</p>
    <div className="beside">
      <figure><Desk scene="man" /></figure>
      <div>
        <p>Start the conversation yourself. Listen carefully — you won't see the visitor's lines.</p>
        <ul>
          <li>Greet him first.</li>
          <li>Introduce yourself and ask his name.</li>
          <li>If noise covers his name, ask him to repeat it.</li>
          <li>Acknowledge the introduction.</li>
          <li>Help him complete his card and find his way.</li>
          <li>Respond to his thanks and his goodbye.</li>
        </ul>
      </div>
    </div>
    <p>{listen} {ask} {answer}</p>
    <Speak first ids={['desk-2', 'desk-4', 'desk-6', 'desk-8', 'desk-10', 'desk-12', 'desk-14', 'desk-16']} />
    <Attempt><Conversation {...talks.desk} introduce={[people.Andrii]} /></Attempt>
    <p>{check}</p>
    <ul>
      <li>Did you start the conversation?</li>
      <li>Did you ask his name and get him to repeat it?</li>
      <li>Did you answer both of his questions?</li>
      <li>Did you choose the right word for <em>here</em>?</li>
      <li>Did you respond when he said goodbye?</li>
    </ul>
    <h3>{inline('more-1')}</h3>
    <p>One more visitor. No list of lines this time.</p>
    <div className="two"><Desk scene="woman" /><Desk scene="pointing" /></div>
    <p>Greet the visitor. Introduce yourself, ask her name and respond to whatever she says. End the conversation politely.</p>
    <p>{listen} {ask} {answer}</p>
    <Speak first ids={['next-2', 'next-4', 'next-6', 'next-8', 'next-10', 'next-12', 'next-14']} />
    <Attempt><Conversation {...talks.next} introduce={[people.Mariia]} /></Attempt>
    <p>{check} Did your answers change when the visitor's questions changed? That's the goal. You don't need to reproduce the model word for word.</p>
    <p>If you got stuck, replay just that conversation. This time, look away from the words and use the picture.</p>
  </section>;
}

function Leaving() {
  return <section id="leaving">
    <h2>10. {inline('read-71')}</h2>
    <p>{inline('word-256')} is back at the desk. It's time for you to leave the meetup.</p>
    <h3>{inline('leaving-3')}</h3>
    <div className="beside">
      <figure><Desk scene="leaving" /></figure>
      <div>
        <p>{ask}</p>
        <ol>
          <li>Ask where the exit is.</li>
          <li>Ask where the metro is.</li>
          <li>Thank her and say goodbye first.</li>
        </ol>
        <Speak first ids={['leaving-2', 'leaving-4']} last="leaving-6" />
        <Attempt><Conversation {...talks.leaving} /></Attempt>
      </div>
    </div>
    <p>{check} Did you find out about both places and finish the conversation yourself?</p>
    <h3>{inline('read-73')}</h3>
    <p>{listen} {choose} Three moments, three different replies.</p>
    <Question number={1} prompt={<>Оле́на is seeing you off in the afternoon.</>} heard={turn('leaving-6')}
      options={[say('friend-3'), say('desk-16'), say('line-1186')]} answer={1} />
    <Question number={2} prompt={<>Much later, you're ending a phone call with Рома́н. You're both going to bed.</>} heard={turn('line-1186')}
      options={[say('welcome-1'), say('welcome-4'), say('line-1186')]} answer={2} />
    <Question number={3} prompt={<>Ма́рта greets you the next morning.</>} heard={turn('line-1196')}
      options={[say('line-1226'), say('desk-16'), say('line-55')]} answer={0} />
    <h3>{inline('read-79')}</h3>
    <p><em>And you?</em> One last turn without any choices on the screen. Answer {inline('read-10', 'Ма́рта')} in your own voice.</p>
    <p>{listen} {answer}</p>
    <Speak ids={['line-1196']} />
    <Attempt><Reader ids={['phone-2', 'line-1226']} /></Attempt>
    <p>{check} Did you greet your friend and answer her question?</p>
    <p>Today you started conversations, asked for help, helped someone else and said goodbye — all in Ukrainian.</p>
    <Reader ids={['line-1234']} />
  </section>;
}

const parts = {
  start: 'Photography meetup', welcome: 'Say hello', card: 'Make a card', cities: 'Match the photos',
  exhibition: 'At the exhibition', friends: 'Meet a friend', family: 'Family photos', cafe: 'At the café',
  directions: 'Find your way', desk: 'Welcome visitors', leaving: 'Say goodbye', words: list.heading,
};

export default function Trial({ files, sources }: { files: AudioFiles; sources?: AudioFiles }) {
  const [night, setNight] = useState(false);
  return <div data-trail-post="" data-theme={night ? 'dark' : 'light'} className="learning meetup">
    <Speech files={files} sources={sources} words={vocabulary}>
      <main data-a1-lesson="9">
        <Progress lesson={9} parts={parts} night={night} toggle={() => setNight(!night)} />
        <article>
          <Welcome /><NameCard /><Cities /><Exhibition /><FriendsAtTheMeetup />
          <FamilyPhotos /><Break /><Directions /><DeskDuty /><Leaving />
          <MyWords list={list} recordings={recordings} pictures={pictures} />
          <footer>
            <a href="#start">↑ Back to the start</a>
            <details>
              <summary>Recordings</summary>
              <p>Recordings by <a href="https://www.ukrainianlessons.com/">Anna Ohoiko, Ukrainian Lessons</a>.</p>
              <p>Recordings from the Shtooka Project by Halia Raptova, Zhenia Muzyka and Nicolas Vion
                via Wikimedia Commons, converted to MP3 under <a href="https://creativecommons.org/licenses/by/3.0/us/">CC BY 3.0 US</a>.</p>
              <p>Tohaomg recorded <a href="https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-Tohaomg-Київ.wav">Kyiv</a>,{' '}
                <a href="https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-Tohaomg-Марта.wav">Marta</a> and{' '}
                <a href="https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-Tohaomg-Жовте_море.wav">the sea</a> for Lingua Libre.
                Converted to MP3 from Wikimedia Commons under <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</p>
              <p>The computer-made voices are Achernar, Puck, Leda, Achird and Autonoe
                from <a href="https://ai.google.dev/gemini-api/docs/speech-generation">Google Gemini</a>.</p>
            </details>
          </footer>
        </article>
      </main>
    </Speech>
  </div>;
}
