import { useState } from 'react';
import { LessonEnd, Opening, Part, Progress, Subheading } from '../../../../trail-post/lesson/Progress';
import { Conversation, directions, Line, Speaking, Speech, Turn, type AudioFiles } from '../../../../trail-post/lesson/Speech';
import { Attempt, CoverWords, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { MyWords } from '../../../../trail-post/lesson/MyWords';
import { commands, learner, people, reading, recordings, say, talks, turn, vocabulary, type Id } from './sounds';
import { BlankCard, Cafe, Camera, Desk, Family, Friends, Gallery, MapPlan, Photo, Phone, Signs, Visitor, pictures } from './Meetup';
import { Card, Captions, Dictation, Joins, Reminder, Stress } from './Practice';
import list from './words-9.json';
import '../../../../trail-post/lesson/art.css';
import '../../../../trail-post/lesson/learning.css';
import './meetup.css';

const { Cue, Repeat } = directions(commands);
const inline = (id: Id, text?: string) => <Line clip={reading(id)} text={text} help="known" />;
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
    <Opening id="start" title={inline('read-1')} picture={<Desk scene="welcome" />}>
      <p>{inline('line-47')} is a polite way to ask <em>What’s your name?</em></p>
      <p>{inline('welcome-3')} <em>My name is Marta.</em></p>
      <p>Say {inline('name-intro')} and add your own name.</p>
    </Opening>
    <Part id="welcome" title={inline('welcome-1')}>
      <p>{inline('word-256')} and {inline('read-10', 'Ма́рта')} meet for the first time at a photo exhibition. Listen for what they both say after giving their names.</p>
      <div id="main-text">
        <p>{listen} {read}</p>
        <Conversation {...talks.welcome} introduce={[people.Marta, people.Olena]} />
      </div>
      <p>They both say {inline('welcome-4')} (<em>Nice to meet you!</em>)</p>
      <p>{inline('read-10', 'Ма́рта')} asks {inline('line-51')} (<em>What should I write here?</em>) To hear the answer again, she says {inline('line-55')} (<em>Please repeat that.</em>) With a friend, say {inline('read-104')}</p>
      <Repeat />
      <Reader ids={['line-47', 'line-51', 'line-55', 'line-59']} pause />
    </Part>
  </>;
}

function NameCard() {
  return <Part id="card" title={inline('read-3')}>
    <p>{inline('read-3')} means <em>name and city</em>. Those are the two things to write on the card.</p>
    <p>You’re a visitor at the welcome desk. {inline('word-256')} hands you a blank card. Answer her aloud in the pauses, using your own name. Then compare your replies with {inline('word-255')}’s example.</p>
    <div className="beside reference">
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
    <Subheading>{inline('read-4')}</Subheading>
    <p>Read the names and cities on the cards that {inline('read-10', 'Ма́рта')} and {inline('read-11', 'Рома́н')} wrote by hand.</p>
    <div className="two"><Card lines={['Ма́рта', 'Ки́їв']} /><Card lines={['Рома́н', 'Оде́са']} /></div>
    <p>{read} {listen}</p>
    <div className="two"><Turn hidden exchange={turn('line-130')} /><Turn hidden exchange={turn('line-132')} /></div>
    <p>Practise joining <strong>мі</strong> in {inline('word-264')} and <strong>їв</strong> in {inline('read-8', 'Ки́їв')}.</p>
    <div>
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
    <p>Write the name and city you practised in lesson 8. If you used an example name or city, use it again here. Write the name on the first line and the city on the second. Use joined handwriting and leave out the stress marks.</p>
    <BlankCard />
    <Attempt><Card lines={['Е́мма', 'Ло́ндон']} /><Turn exchange={turn('line-171')} first help="repeat" /></Attempt>
    <p>{check} Check the capital letter at the start of each line, the joins and the dots above <strong>і</strong> or <strong>ї</strong>.</p>
  </Part>;
}

const verbs = ['read-88', 'read-90', 'read-92', 'read-94'] as const;
const examples = ['line-51', 'line-59', 'read-93', 'line-55'] as const;
const letters = ['А', 'Б', 'В', 'Г'];

function Cities() {
  return <Part id="cities" title={inline('read-5')}>
    <p>Read the two handwritten captions as {inline('read-10', 'Ма́рта')} and {inline('read-11', 'Рома́н')} read them aloud. Which photo goes with each caption?</p>
    <div className="reference">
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
          options={[reading('read-6'), reading('read-7')]} answer={1} explanation={reading('line-378').uk} />
        <Question number={2} prompt={<>Which city belongs on the back of the seaside photo?</>}
          options={[reading('read-8'), reading('read-9')]} answer={1} />
        <Question number={3} prompt={<>Whose caption goes with photo <span lang="uk">А</span>?</>}
          options={[reading('read-10'), reading('read-11')]} answer={1} />
      </SetWithKey>
    </div>
    <Subheading>{inline('read-12')}</Subheading>
    <p>{inline('word-279')} introduces herself and asks two questions. Listen for the polite {inline('line-47')} and the much shorter {inline('family-3')} (<em>And this?</em>)</p>
    <div className="beside reference">
      <figure><Visitor /></figure>
      <div>
        <p>{listen} {answer}</p>
        <p>{inline('word-279')} stops to look at your photo. You’re meeting for the first time, so use polite forms. Introduce yourself in the first pause. In the second, tell her what the photo shows. Use the city name on your card.</p>
        <Speak ids={['visitor-1', 'visitor-3']} />
        <Attempt><Conversation {...talks.visitor} introduce={[people.Lesia]} /></Attempt>
      </div>
    </div>
    <p>You could also start with {inline('read-105')}</p>
    <p>{check} Did you use {inline('read-106')} and the name of your city exactly as it appears on your card?</p>
    <Subheading>{inline('read-13')}</Subheading>
    <p>In {inline('line-51')}, {inline('read-90', 'писа́ти')} (<em>to write</em>) is in its dictionary form. A verb can also change to show who is doing the action.</p>
    <p>{inline('read-88', 'Жи́ти')} means <em>to live</em>. {inline('read-107')} means <em>I live</em>. The <strong>в</strong> inside {inline('word-273')} is part of the word. The separate <strong>в</strong> in {inline('read-93', 'Я живу́ в Ки́єві')} means <em>in</em>.</p>
    <p>{inline('read-94', 'Дя́кувати')} means <em>to thank</em>. To say <em>Thank you!</em>, use {inline('word-266', 'Дя́кую!')}</p>
    <Reader ids={['line-265', 'line-267']} />
    <p>{choose} Match each dictionary form to a line you could say.</p>
    <div className="reference">
      <table lang="uk"><tbody>{verbs.map((id, i) => <tr key={id}>
        <td>{i + 1}. {say(id).uk}</td><td>{letters[i]}. {say(examples[i]).uk}</td>
      </tr>)}</tbody></table>
      <div className="cards">{[2, 0, 3, 1].map((key, i) =>
        <div key={i}><SetWithKey count={1} model={<p>{letters[key]} — <Line clip={say(verbs[i])} /> <Line clip={reading(examples[key])} /></p>}>
          <Question number={i + 1} prompt={say(verbs[i]).uk} options={letters} answer={key} />
        </SetWithKey></div>)}</div>
    </div>
  </Part>;
}

function Exhibition() {
  return <Part id="exhibition" title={inline('read-14')}>
    <p>Look at the three numbered photographs. Say each number in Ukrainian after the speaker.</p>
    <div className="reference">
      <Gallery subjects={['shop', 'restaurant', 'school']} />
      <Repeat />
      <Reader ids={['line-295']} pause />
      <p>{choose} Give each photograph its caption.</p>
      <SetWithKey count={3} model={<Reader ids={['line-324', 'line-326', 'line-328']} />}>
        <Question number={1} prompt={say('read-15').uk}
          options={[reading('line-324'), reading('read-17'), reading('read-18')]} answer={0} />
        <Question number={2} prompt={say('read-19').uk}
          options={[reading('read-17'), reading('read-18'), reading('line-326')]} answer={2} />
        <Question number={3} prompt={say('read-21').uk}
          options={[reading('line-328'), reading('read-23'), reading('read-24')]} answer={0} />
      </SetWithKey>
    </div>
    <Subheading>{inline('cafe-1')}</Subheading>
    <p>Which Ukrainian word names what you see in each photo?</p>
    <div className="reference">
      <Gallery subjects={['poppy', 'button', 'cinema']} />
      <p>{listen} {choose} Match the labels to the photographs.</p>
      <Reader ids={['line-340']} />
      <Question number={1}
        options={[reading('read-95'), reading('line-362', 'кіно́'), reading('read-97')]} answer={0} />
      <Question number={2}
        options={[reading('line-362', 'Кіно́'), reading('read-97', 'ґу́дзик'), reading('read-95', 'мак.')]} answer={1} />
      <Question number={3}
        options={[reading('read-97', 'Ґу́дзик'), reading('read-95', 'мак'), reading('line-362', 'кіно́.')]} answer={2} />
    </div>
    <Subheading>{inline('read-26')}</Subheading>
    <p>Listen to each caption. Tap the vowel you hear stressed in the highlighted word.</p>
    <p>{listen} {choose}</p>
    <Stress />
  </Part>;
}

function FriendsAtTheMeetup() {
  return <Part id="friends" title={inline('read-27')}>
    <p>{inline('read-11', 'Рома́н')} calls {inline('word-255')}. They’re friends, so he uses {inline('word-293')} when he asks {inline('phone-3')} (<em>Where are you?</em>)</p>
    <div className="reference">
      <figure><Phone /></figure>
      <p>{listen} {choose} Take {inline('word-255')}’s part in the call. {inline('read-11', 'Рома́н')} is looking for you in the crowd. Choose a reply to each question and say it aloud.</p>
      <SetWithKey count={2} model={<Conversation {...talks.phone} introduce={[people.Roman]} />}>
        <Question number={1} heard={turn('phone-1')}
          options={[reading('read-28'), reading('desk-16'), reading('line-374')]} answer={0} />
        <Question number={2} heard={turn('phone-3')}
          options={[reading('where-2'), reading('phone-4'), reading('where-4')]} answer={1} />
      </SetWithKey>
    </div>
    <p>{inline('word-299', 'Спра́ва')} means <em>a matter</em> and {inline('word-294')} means <em>things, affairs</em>. Together, the two words in {inline('read-109')} mean <em>How are things?</em></p>
    <Subheading>{inline('read-34')}</Subheading>
    <p>{inline('word-255')} meets a friend of {inline('read-11', 'Рома́н')}’s. They’re about the same age and use {inline('word-293')}. Listen for how {inline('word-255')} asks his name.</p>
    <div className="beside reference">
      <figure><Friends /></figure>
      <div>
        <p>{listen} {read}</p>
        <Conversation {...talks.friendA} followedBy={talks.friendB} introduce={[people.Oleh]} />
      </div>
    </div>
    <p>{inline('read-10', 'Ма́рта')} points to one of the two men in the photo. Listen to how {inline('word-255')} identifies him.</p>
    <div className="beside reference">
      <figure><Friends pointing /></figure>
      <Conversation {...talks.friends} />
    </div>
    <Subheading>{inline('read-35')}</Subheading>
    <p>{choose} Which pair of lines fits each first meeting?</p>
    <Question number={1} prompt={<>Two adults meeting for the first time at a welcome desk.</>}
      options={[reading('read-36'), reading('read-1')]} answer={1} />
    <Question number={2} prompt={<>Two people meeting through friends in a group where everyone uses {inline('word-293')}.</>}
      options={[reading('read-36'), reading('read-1')]} answer={0} />
    <Subheading>{inline('read-37')}</Subheading>
    <p>{inline('word-255')} gave her name first. Try the meeting with {inline('word-302')} a different way. This time, <strong>ask his name before giving yours</strong>.</p>
    <ol>
      <li>Greet him first.</li>
      <li>Ask his name.</li>
      <li>Listen for his question and answer it.</li>
      <li>Respond to his last line.</li>
    </ol>
    <Speak first ids={['friend-4', 'line-509', 'friend-8']} />
    <Attempt><Reader ids={['friend-3', 'line-523', 'line-525', 'friend-7']} /></Attempt>
    <p>{check} After {inline('word-302')} gave his name, did you hear him ask <em>And yours?</em> Did you answer with your own name?</p>
  </Part>;
}

function FamilyPhotos() {
  return <Part id="family" title={inline('read-38')}>
    <p>{inline('read-10', 'Ма́рта')} shows {inline('word-255')} some family photos. Listen for the full question {inline('friend-1')} and the shorter {inline('family-3')}</p>
    <div className="beside reference">
      <figure><Family /></figure>
      <div>
        <p>{listen} {read}</p>
        <Conversation {...talks.family} />
      </div>
    </div>
    <Subheading>{inline('read-39')}</Subheading>
    <p>{inline('line-563')} means <em>Is Mum here?</em> {inline('line-567')} means <em>Mum is here.</em> Listen to how the speaker’s voice changes.</p>
    <Repeat />
    <Reader ids={['line-563', 'line-567', 'line-571', 'line-575']} pause />
    <p>{listen} {choose} The words are the same in each pair. Did you hear a question or a statement?</p>
    <div className="cards">
      <Question number={1} heard={turn('line-575')}
        options={[reading('line-571'), reading('line-575')]} answer={1} />
      <Question number={2} heard={turn('line-563')}
        options={[reading('line-567'), reading('line-563')]} answer={1} />
      <Question number={3} heard={turn('line-571')}
        options={[reading('line-575'), reading('line-571')]} answer={1} />
      <Question number={4} heard={turn('line-567')}
        options={[reading('line-563'), reading('line-567')]} answer={1} />
    </div>
    <Subheading>{inline('read-40')}</Subheading>
    <p>The first picture shows what {inline('word-255')} can see. Use {inline('word-261')} (<em>here</em>) for someone close to her and {inline('word-297')} (<em>there</em>) for someone farther away.</p>
    <div className="beside reference">
      <figure><Camera scene="before" /></figure>
      <div>
        <p>{listen} {answer}</p>
        <p>Take {inline('word-255')}’s place in the first picture. {inline('read-10', 'Ма́рта')} can’t see her parents from behind the screen. Tell her where they are. You can say {inline('word-306')} and {inline('word-305')} or use {inline('word-296')} and {inline('word-298')}.</p>
        <Speak ids={['parents-1', 'parents-3']} />
      </div>
    </div>
    <div className="beside reference">
      <figure><Camera scene="hidden" /></figure>
      <div>
        <p>Now you’re behind the camera and {inline('read-10', 'Ма́рта')}’s parents have moved. Ask where her mother is, then where her father is. Listen to each answer.</p>
        <p>{ask}</p>
        <Speak first ids={['parents-6']} last="parents-8" />
      </div>
    </div>
    <Attempt>
      <Conversation {...talks.parents} />
      <div className="two"><Camera scene="before" /><Camera scene="after" /></div>
      <p>Listen to the shorter answers {inline('word-255')} gives when {inline('read-10', 'Ма́рта')} asks about the first picture using {inline('word-296')} and {inline('word-298')}.</p>
      <Conversation {...talks.where} />
    </Attempt>
    <p>{check} Compare your first two answers with {inline('read-110')} Did both of your questions about the second picture begin with {inline('word-292')}?</p>
  </Part>;
}

// Read independently first. Each answer unlocks its own spoken model.
function ReadQuestion({ number, id, options, correct }: { number: number; id: Id; options: Id[]; correct: number }) {
  const { speaker, line } = turn(id);
  const roman = speaker === people.Roman;
  const model = roman ? <Turn exchange={turn(id)} /> : <Line clip={line} />;
  return <div><SetWithKey count={1} model={model}>
    <Question number={number} answer={correct} options={options.map(option => reading(option))}
      prompt={<span className="printed" lang="uk">{roman && <>{speaker.portrait} {speaker.label.uk}: </>}{line.uk}</span>} />
  </SetWithKey></div>;
}

function Break() {
  return <Part id="cafe" title={inline('read-41')}>
    <p>{inline('word-255')} asks {inline('read-11', 'Рома́н')} about the food and drinks on the table. Which question asks what something is? Which asks where it is?</p>
    <div className="beside reference">
      <figure><Cafe scene="meal" /></figure>
      <div>
        <p>{listen} {read}</p>
        <Conversation {...talks.cafe} />
      </div>
    </div>
    <Subheading>{inline('read-42')}</Subheading>
    <p>{choose} Which question would get each answer from {inline('read-11', 'Рома́н')}?</p>
    <ReadQuestion number={1} id="friend-2" options={['cafe-1', 'friend-1', 'where-1']} correct={1} />
    <ReadQuestion number={2} id="roman-718" options={['read-45', 'friend-1', 'cafe-1']} correct={2} />
    <ReadQuestion number={3} id="roman-723" options={['read-46', 'read-47', 'cafe-1']} correct={0} />
    <ReadQuestion number={4} id="roman-728" options={['read-48', 'read-49', 'friend-1']} correct={1} />
    <ReadQuestion number={5} id="roman-733" options={['cafe-1', 'friend-1', 'where-1']} correct={2} />
    <Subheading>{inline('more-1')}</Subheading>
    <div className="reference">
      <div className="two"><Cafe scene="empty" /><Cafe scene="full" /></div>
      <p>{answer} {inline('read-11', 'Рома́н')} offers more juice with one word, {inline('more-1')} (<em>More?</em>) Your glass is nearly empty. Accept his first offer. When you have enough, decline the second.</p>
      <Speak ids={['more-1', 'more-3']} />
      <Attempt>
        <Conversation {...talks.more} />
        <p>{inline('word-255')} can also ask for more by repeating the word {inline('word-316')}.</p>
        <Turn exchange={turn('line-778')} help="repeat" />
      </Attempt>
    </div>
    <p>{check} Did you say yes the first time and no the second?</p>
    <Subheading>{inline('read-37')}</Subheading>
    <div className="beside reference">
      <figure><Cafe scene="offer" /></figure>
      <div>
        <p>Now you have the jug. Offer {inline('read-11', 'Рома́н')} more juice. Use the picture to answer his question, then reply when he thanks you.</p>
        <Speak first ids={['bread-2', 'bread-4']} />
        <Attempt><Conversation {...talks.bread} /></Attempt>
      </div>
    </div>
    <p>{check} In {inline('more-2')}, the last two words mean <em>please</em>. What does {inline('read-111', 'Будь ла́ска!')} mean after {inline('word-266', 'Дя́кую!')}?</p>
  </Part>;
}

function Directions() {
  return <Part id="directions" title={inline('read-51')}>
    <p>Find the desk on the plan. Use {inline('word-261')} (<em>here</em>) for places by the desk and {inline('word-297')} (<em>there</em>) for places farther away.</p>
    <div className="reference">
      <div className="plan">
        <MapPlan />
        <Signs />
      </div>
      <p>{read}</p>
      <CoverWords cover="Hide words" uncover="Show words">
        <table lang="uk"><tbody>
          <tr><td>ВХІД</td><td>КАФЕ́</td></tr>
          <tr><td>ВИ́ХІД</td><td>ТУАЛЕ́Т</td></tr>
          <tr><td>РЕСТОРА́Н</td><td>МЕТРО́</td></tr>
        </tbody></table>
      </CoverWords>
      <Reader ids={['line-834', 'line-836', 'line-838', 'line-840', 'line-842']} />
      <p>{choose} Answer from the welcome desk marked on the plan. Use the signs to help you choose.</p>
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
    </div>
    <Subheading>{inline('read-4')}</Subheading>
    <p>Write a note for the welcome desk saying which place is open and which is closed.</p>
    <p><Cue action="write" /></p>
    <p>Look at the beginnings of these two words. The rest is the same.</p>
    <Reminder />
    <p>Trace both words once. Then write them beside the two places, keeping the model in view. Leave out the stress marks in your handwriting.</p>
    <CoverWords cover="Hide words" uncover="Show words">
      <ol><li>{inline('read-68')}</li><li>{inline('read-69')}</li></ol>
    </CoverWords>
    <Attempt><Reminder complete /></Attempt>
    <p>{check} Did you keep <strong>від</strong> and <strong>за</strong> attached to the rest of each word?</p>
    <Subheading>✍️ {inline('read-70')}</Subheading>
    <p>Cover the signs. Write the two short words you hear in joined handwriting.</p>
    <Dictation ids={['line-909', 'line-913']} />
    <p>{check} Did you start {inline('line-909', 'ви́хід')} with <strong>ви</strong> and {inline('line-913', 'вхід')} with just <strong>в</strong>?</p>
    <p>For extra practice, cover your two handwritten lines and write the longer words from memory as you hear them.</p>
    <Dictation ids={['line-930', 'line-934']} />
  </Part>;
}

function DeskDuty() {
  return <Part id="desk" title={inline('read-1')}>
    <p>Practise a polite introduction using your own name. Remember what {inline('word-256')} told {inline('read-10', 'Ма́рта')} to write on the card. Use the plan to answer questions about where things are.</p>
    <div className="reference">
      <figure><Desk scene="man" /></figure>
      <div>
        <p>Take {inline('word-256')}’s place at the welcome desk. A visitor comes up to you. Speak in each pause, including the first one. The visitor’s words are on the recording only.</p>
        <ul>
          <li>Say hello first.</li>
          <li>Introduce yourself and ask his name.</li>
          <li>Ask him to repeat his name.</li>
          <li>Say it’s nice to meet him.</li>
          <li>Help him fill in his card and find his way.</li>
          <li>Reply when he thanks you and when he says goodbye.</li>
        </ul>
      </div>
      <p>{listen} {ask} {answer}</p>
      <Speak first ids={['desk-2', 'desk-4', 'desk-6', 'desk-8', 'desk-10', 'desk-12', 'desk-14', 'desk-16']} />
    </div>
    <Attempt><Conversation {...talks.desk} introduce={[people.Andrii]} /></Attempt>
    <p>{check}</p>
    <ul>
      <li>Did you start the conversation?</li>
      <li>Did you ask his name and get him to repeat it?</li>
      <li>Did you answer both of his questions?</li>
      <li>Did you choose the right word for <em>here</em>?</li>
      <li>Did you respond when he said goodbye?</li>
    </ul>
    <Subheading>{inline('more-1')}</Subheading>
    <p>The second conversation starts with the same greeting. Listen for the different questions.</p>
    <div className="reference">
      <div className="two"><Desk scene="woman" /><Desk scene="pointing" /></div>
      <p>Welcome the next visitor to the desk. Give your name and ask hers. Use the picture and the signs to answer her questions. End the conversation politely.</p>
      <p>{listen} {ask} {answer}</p>
      <Speak first ids={['next-2', 'next-4', 'next-6', 'next-8', 'next-10', 'next-12', 'next-14']} />
      <Attempt><Conversation {...talks.next} introduce={[people.Mariia]} /></Attempt>
    </div>
    <p>{check} Did your replies answer the questions you heard? Your wording can differ from {inline('word-255')}’s.</p>
    <p>If you missed a question, replay the conversation with the picture in view and the example covered.</p>
  </Part>;
}

function Leaving() {
  return <Part id="leaving" title={inline('read-71')}>
    <p>To ask where a place is, start with {inline('word-292', 'Де')} (<em>Where</em>) and add the name of the place.</p>
    <Subheading>{inline('leaving-3')}</Subheading>
    <div className="beside reference">
      <figure><Desk scene="leaving" /></figure>
      <div>
        <p>{ask}</p>
        <ol>
          <li>On your way out of the exhibition, stop at {inline('word-256')}’s desk and ask where the exit is.</li>
          <li>Ask where the metro is.</li>
          <li>Thank her and say goodbye first.</li>
        </ol>
        <Speak first ids={['leaving-2', 'leaving-4']} last="leaving-6" />
        <Attempt><Conversation {...talks.leaving} /></Attempt>
      </div>
    </div>
    <p>{check} Did you ask about both places and say goodbye before {inline('word-256')} did?</p>
    <Subheading>{inline('read-73')}</Subheading>
    <p>{listen} {choose} Choose a reply that fits what each person says and the time of day.</p>
    <Question number={1} prompt={<>{inline('word-256')} is seeing you off in the afternoon.</>} heard={turn('leaving-6')}
      options={[reading('friend-3'), reading('desk-16'), reading('line-1186')]} answer={1} />
    <Question number={2} prompt={<>You’re ending a phone call with {inline('read-11', 'Рома́н')}. You’re both going to bed.</>} heard={turn('line-1186')}
      options={[reading('welcome-1'), reading('welcome-4'), reading('line-1186')]} answer={2} />
    <Question number={3} prompt={<>{inline('read-10', 'Ма́рта')} greets you the next morning.</>} heard={turn('line-1196')}
      options={[reading('line-1226'), reading('desk-16'), reading('line-55')]} answer={0} />
    <Subheading>{inline('read-79')}</Subheading>
    <p><em>And you?</em> Say hello to {inline('read-10', 'Ма́рта')} and tell her how you’re doing. Choose your own words.</p>
    <p>{listen} {answer}</p>
    <Speak ids={['line-1196']} />
    <Attempt><Reader ids={['phone-2', 'line-1226']} /></Attempt>
    <p>{check} Did you return the greeting and answer {inline('read-109')}</p>
    <Reader ids={['line-1234']} />
  </Part>;
}

const parts = {
  start: 'What’s your name?', welcome: 'Say hello', card: 'Make a card', cities: 'Match the photos',
  exhibition: 'At the exhibition', friends: 'Meet a friend', family: 'Family photos', cafe: 'At the café',
  directions: 'Find your way', desk: 'Welcome visitors', leaving: 'Say goodbye', words: list.heading,
};

export default function Trial({ files, sources }: { files: AudioFiles; sources?: AudioFiles }) {
  const [night, setNight] = useState(false);
  return <div data-trail-post="" data-theme={night ? 'dark' : 'light'} className="learning meetup">
    <Speech files={files} sources={sources} words={vocabulary}>
      <main data-a1-lesson="9">
        <Progress lesson={9} parts={parts} night={night} toggle={() => setNight(!night)}>
        <article>
          <Welcome /><NameCard /><Cities /><Exhibition /><FriendsAtTheMeetup />
          <FamilyPhotos /><Break /><Directions /><DeskDuty /><Leaving />
          <MyWords list={list} recordings={recordings} pictures={pictures} />
          <footer>
            <a href="#start">↑ Back to the start</a>
            <details>
              <summary>Recordings</summary>
              <p>Recordings by <a href="https://www.ukrainianlessons.com/">Anna Ohoiko, Ukrainian Lessons</a>.</p>
              <p>Recordings from the Shtooka Project by Halia Raptova and Nicolas Vion ·{' '}
                {['ґудзик', 'і', 'кіно', 'мак', 'кафе', 'увага', 'вхід', 'моє', 'маленький', 'ще', 'добрий', 'добре', 'писати'].map(word =>
                  <a key={word} href={'https://commons.wikimedia.org/wiki/File:Uk-' + word + '.ogg'}>{word}{' '}</a>)}
                · Zhenia Muzyka and Nicolas Vion ·{' '}
                {['Олена', 'Андрій', 'Марія'].map(word =>
                  <a key={word} href={'https://commons.wikimedia.org/wiki/File:Uk-' + word + '.ogg'}>{word}{' '}</a>)}
                · Svitlana Churak · <a href="https://commons.wikimedia.org/wiki/File:Uk-ім’я.ogg">ім’я</a>{' '}
                via Wikimedia Commons, converted to MP3 under <a href="https://creativecommons.org/licenses/by/3.0/us/">CC BY 3.0 US</a>.</p>
              <p>Tohaomg recorded <a href="https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-Tohaomg-Київ.wav">Kyiv</a>,{' '}
                <a href="https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-Tohaomg-Марта.wav">Marta</a> and{' '}
                <a href="https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-Tohaomg-Жовте_море.wav">the sea</a> for Lingua Libre.
                Converted to MP3 from Wikimedia Commons under <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</p>
              <p>The computer-made voices are Achernar, Puck, Leda, Achird and Autonoe
                from <a href="https://ai.google.dev/gemini-api/docs/speech-generation">Google Gemini</a>.</p>
            </details>
            <LessonEnd message="End of lesson 9." nextLesson={10} />
          </footer>
        </article>
        </Progress>
      </main>
    </Speech>
  </div>;
}
