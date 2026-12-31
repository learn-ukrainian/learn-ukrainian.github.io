import { useEffect, useRef, useState, type ReactNode } from 'react';
import { Conversation, Line, Play, Speaking, Turn, directions, type Clip } from '../../../../trail-post/lesson/Speech';
import { Attempt, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { Trace } from '../../../../trail-post/lesson/LetterPractice';
import { Ask, Reader, Respond, Script, Situations, Stress, capital, inline } from './Exercises';
import { Juice, Location, Night, Photo, Tile } from './CafeArt';
import { commands, learner, lines as l, marta, oleh, reading, roman, spoken, talks, w } from './sounds';

const { Cue, Repeat } = directions(commands);
const titleCase = (clip: Clip) => ({ ...clip, uk: capital(clip) });

function ReadFirst({ number, picture, lines, prompt, options, answer, heading }: {
  number: number; picture: ReactNode; heading?: Clip; lines: Clip[]; prompt: string | Clip; options: Clip[]; answer: number;
}) {
  return <div className="beside read-first">
    <figure>{picture}</figure>
    <div>
      <div className="read-copy">{lines.map(clip => <p key={clip.id} className="read" lang="uk">{clip.uk}</p>)}</div>
      <SetWithKey count={1} model={<>
        {heading && <Line clip={heading} />}
        <Reader rows={typeof prompt === 'string' ? lines : [...lines, prompt]} />
      </>}>
        <Question number={number} prompt={typeof prompt === 'string' ? prompt : prompt.uk} options={options} answer={answer} />
      </SetWithKey>
    </div>
  </div>;
}

function Examples() {
  const rows = [l.liveExample, l.repeatExample, l.veryExample, l.womanExample, l.manExample, l.foodExample, l.letterExample, l.soundExample];
  return <details>
    <summary lang="uk">{l.examples.uk}</summary>
    <Play clip={l.examples} label={l.examples.uk} styleName="listen" />
    <p>Ре́пліка — a line someone says.</p>
    <div className="examples">
      <div><b>{inline(w.word, capital(w.word))}</b><b>Ре́пліка</b></div>
      {rows.map(clip => {
        const at = clip.uk.indexOf(' ') + 1;
        return <Play key={clip.id} clip={clip}><span lang="uk">{clip.uk.slice(0, at)}</span><span lang="uk">{clip.uk.slice(at)}</span></Play>;
      })}
    </div>
  </details>;
}

export function Meetup() {
  const [speaking, setSpeaking] = useState(false);
  return <section id="meetup">
    <h2>11. <Cue action="read" /> {l.whoThis.uk}</h2>
    <p>You’re helping {inline(w.marta)} prepare name cards for a photography meetup at the café.</p>
    <p>Read the messages before playing the recordings.</p>
    <Situations>
      <div><h3>1. {l.nameOleh.uk.slice(0, -1)}</h3>
        <ReadFirst number={1} picture={<div className="id-card"><Tile item="oleh" /><b lang="uk">{w.oleh.uk}</b></div>} lines={[l.nameOleh, l.olehLives]}
          prompt="Where does he live?" options={[w.kyiv, w.odesa]} answer={0} />
      </div>
      <div><h3>2. {l.meeting.uk}</h3>
        <div hidden={speaking}>
          <p>{w.marta.uk} and {w.oleh.uk} are meeting for the first time. They speak politely to each other.</p>
          <div className="beside">
            <figure><Photo scene="meet" /></figure>
            <div>
              {talks.meetup.lines.map(({ speaker, line }) => <div className="row printed" key={line.id}>
                {speaker.portrait}<span lang="uk">{line.uk}</span>
              </div>)}
              <SetWithKey count={1} model={<><Line clip={l.meeting} /><Conversation {...talks.meetup} introduce={[oleh]} /></>}>
                <Question number={2} prompt={<>Which line does {w.marta.uk} use when she doesn’t hear the name clearly?</>}
                  options={[l.yourName, l.repeatPlease, l.manyThanks]} answer={1} />
              </SetWithKey>
            </div>
          </div>
        </div>
        {speaking && <button type="button" onClick={() => setSpeaking(false)}>Show the dialogue</button>}
      </div>
      <div><h3>3. {capital(w.photo)}</h3>
        <ReadFirst number={3} picture={<Photo scene="people" />} lines={[l.photoFriends]} prompt={l.whoHere}
          options={[w.andrii, w.yulia]} answer={1} />
      </div>
      <div><h3>4. {l.whereCafe.uk}</h3>
        <ReadFirst number={4} heading={l.whereCafe} picture={<Photo scene="street" />} lines={[l.street]} prompt="What is the first building?"
          options={[w.school, w.shop, w.cafe].map(titleCase)} answer={2} />
      </div>
    </Situations>
    <h3>Your turn</h3>
    <p>You’re meeting {inline(w.oleh)} for the first time. His name is hard to hear over the noise.</p>
    <p>Ask him to repeat it, then thank him.</p>
    <div onClick={() => setSpeaking(true)}>
      <Speaking prompts={[spoken(oleh, l.introduce), spoken(oleh, l.olehAgain)]} learner={learner} gaps={['1. __________', '2. __________']} />
      <Turn exchange={spoken(oleh, l.olehWelcome)} hidden listenLabel="Hear the reply" />
      <Attempt>
        <Turn exchange={spoken(oleh, l.introduce)} /><Turn exchange={spoken(learner, l.youRepeat)} />
        <Turn exchange={spoken(oleh, l.olehAgain)} /><Turn exchange={spoken(learner, l.youThanks)} />
        <Turn exchange={spoken(learner, l.youVery)} /><Turn exchange={spoken(oleh, l.olehWelcome)} />
      </Attempt>
    </div>
    <p>Check that you made a polite request rather than just saying the word {inline(w.repeatVerb)} — to repeat.</p>
    <Examples />
  </section>;
}

const notes = [
  [l.groupNote, 4, 'Оле́г, Ю́ля, Андрі́й.'], [l.yevaNote, 3, 'Є́ва.'], [l.porchNote, 2, 'Ґа́нок, кіт і м’яч.'],
  [l.schoolNote, 5, 'Шко́ла й кафе́.'], [l.foodNote, 1, 'Хліб, джем і борщ.'],
  [l.thisBall, 2, l.thisBall.uk], [l.thisButton, 1, l.thisButton.uk],
] as const;

function Note({ index, picked, choose }: { index: number; picked?: number; choose: (value: number) => void }) {
  const [show, setShow] = useState(false);
  const [line, answer, description] = notes[index];
  const tried = picked !== undefined;
  const number = index < 5 ? index + 1 : index - 4;
  const writing = <Script text={line.uk} quiz />;
  return <fieldset className="question album-note">
    <legend>{number}.</legend>
    {tried ? <button type="button" className="paper-note" aria-expanded={show} aria-label="Show printed note"
      onClick={() => setShow(!show)}>{writing}</button> : writing}
    <div className="options">
      {(index < 5 ? [1, 2, 3, 4, 5] : [1, 2]).map(n =>
        <div className="option" key={n} data-result={tried && n === answer ? 'right' : n === picked ? 'wrong' : ''}>
          <button type="button" className="choice" aria-pressed={n === picked} onClick={() => choose(n)}>{n}</button>
        </div>)}
      {tried && <Play hidden clip={line} styleName="listen" label={'Narrator. Play note ' + number} />}
    </div>
    {tried && <div role="status"><strong>{picked === answer ? '✓ Correct' : 'Try again'}</strong> {answer}
      {index < 5 && <span lang="uk"> — {description}</span>}
    </div>}
    {show && <Line clip={line} />}
  </fieldset>;
}

export function Album() {
  const [picks, setPicks] = useState<Record<number, number>>({});
  const note = (i: number) => <Note key={i} index={i} picked={picks[i]} choose={value => setPicks({ ...picks, [i]: value })} />;
  return <section id="album">
    <h2>12. <Cue action="read" /> Письмо́ від руки́</h2>
    <p>Письмо́ від руки́ — handwriting.</p>
    <p>{inline(w.marta)} has printed some photos from the meetup. She’s written the captions by hand, but they’ve got mixed up.</p>
    <p>Can you put them back together?</p>
    <div className="matches">
      <ol className="gallery">{(['meal', 'porch', 'yeva', 'group', 'buildings'] as const).map(scene =>
        <li key={scene}><Photo scene={scene} /></li>)}</ol>
      <div><p>Match each handwritten note to a photo.</p><Situations>{[0, 1, 2, 3, 4].map(note)}</Situations></div>
    </div>
    <p>Now play the recordings. Follow each handwritten word with your finger.</p>
    <h3>{l.whatThis.uk}</h3>
    <p>Two of the photos have tiny details you might have missed.</p>
    <div className="matches">
      <ol className="gallery"><li><Photo scene="buttonDetail" /></li><li><Photo scene="ballDetail" /></li></ol>
      <div><p>Choose the matching detail.</p>{[5, 6].map(note)}</div>
    </div>
    {Object.keys(picks).length === notes.length && <details>
      <summary>Look closer</summary>
      <div className="beside"><figure><Photo scene="collage" /></figure><div lang="uk" className="read">{l.findFood.uk}<br />{l.findThings.uk}</div></div>
      <div className="beside"><figure><Photo scene="step" /></figure><div lang="uk" className="read">{l.findPorch.uk}</div></div>
      <SetWithKey count={1} model={<Reader rows={[l.findFood, l.findThings, l.findPorch]} />}>
        <Question number={1} prompt="Which pair is not food?" options={[l.soupBread, l.buttonBall]} answer={1} />
      </SetWithKey>
    </details>}
    <p>You’ve just read Ukrainian handwriting without a printed version to help you.</p>
  </section>;
}

export function ConversationPractice() {
  return <section id="conversation">
    <h2>13. {inline(l.questions)}</h2>
    <p>Now it’s your conversation. Speak without looking back at the earlier dialogues.</p>
    <h3>1. You ask</h3>
    <p>Ask {inline(w.roman)}:</p>
    <Situations>
      <div><p>1. Who’s this? __________?</p>
        <Ask before={<Photo scene="silhouette" />} after={<Tile item="oleh" />} reply={spoken(roman, l.thisOleh)} sample={l.youWho} /></div>
      <div><p>2. What's this? __________?</p>
        <Ask before={<Photo scene="covered" />} after={<Tile item="soup" />} reply={spoken(roman, l.menuSoup)} sample={l.youWhat} /></div>
      <div><p>3. Where’s the phone? __________?</p>
        <Ask before={<Location scene="search" />} after={<Location scene="found" />} reply={spoken(roman, l.phoneThere)} sample={l.youWhere} /></div>
    </Situations>
    <p>Check that you asked about a person, a thing and a location, in that order.</p>
    <h3>2. You answer</h3>
    <p>Answer {inline(w.marta)} in the pauses.</p>
    <Situations>{[l.askMenu, l.isBread, l.isShop, l.askMenu].map((line, i) => <div key={i}>
      {[<Photo key="print" scene="framed" />, <Tile key="soup" item="soup" />, <Tile key="cafe" item="cafe" />, <Tile key="phone" item="phone" />][i]}
      <Respond prompt={spoken(marta, line)} answers={[[l.sayPhoto], [l.saySoup, l.rejectBread], [l.sayCafe, l.rejectShop], [l.sayPhone]][i]} />
    </div>)}</Situations>
    <p>Use {inline(w.no)} to reject a wrong guess. If you repeat the incorrect word, put {inline(w.not)} before it.</p>
    <p>Both the short and long answers are correct.</p>
    <h3>3. Your turn</h3>
    <Situations>
      <div><p>1. Speak first. Ask politely for more juice. __________</p>
        <Ask before={<Juice scene="ask" />} reply={spoken(roman, l.welcome)} sample={l.youRequest} /></div>
      <div><p>2. Wait for {inline(w.marta)}’s question. Which label goes beside {inline(w.roman)}’s name? __________</p>
        <Photo scene="card" /><Respond hidden prompt={spoken(marta, l.askMenu)} after={spoken(marta, l.thank)} answers={[l.sayName, l.youName]}>
          <div className="id-card"><Tile item="roman" />{inline(l.nameRoman, l.nameRoman.uk.slice(0, -1))}</div>
        </Respond></div>
    </Situations>
    <Attempt label="Listen after your turn"><Reader rows={[l.morePlease, l.thisName]} repeat /></Attempt>
    <p>Check that you pronounced both sounds in {inline(w.more)} and stressed the last syllable of {inline(w.name)}.</p>
  </section>;
}

export function GoodNight({ last, setLast }: { last: boolean; setLast: (last: boolean) => void }) {
  const [finished, finish] = useState(false);
  const lastLine = useRef<HTMLDivElement>(null);
  useEffect(() => { lastLine.current?.scrollIntoView({ block: 'center' }); }, [last, finished]);
  return <section id="night">
    <div hidden={last}>
      <h2>14. {inline(w.night)}</h2>
      <div className="beside"><figure><Night /></figure><div><Cue action="listen" /><Conversation {...talks.night} /></div></div>
      <p>{inline(w.night)} — Good night!</p>
      <p>Say it when parting for the night or when someone is going to bed. It’s a wish, not a greeting when you arrive.</p>
      <div className="row"><Cue action="read" /><Cue action="repeat" /></div>
      <Reader rows={[l.hello, w.bye, w.night]} repeat />
      <h3><Cue action="listen" /></h3>
      <p>Choose the picture that fits what you hear.</p>
      <ol className="gallery farewell"><li><Photo scene="greet" /></li><li><Night /></li><li><Photo scene="leave" /></li></ol>
      {[w.bye, w.night, l.hello].map((clip, i) => <Question key={clip.id} number={i + 1}
        heard={reading(clip)} options={['1', '2', '3']} answer={2 - i} />)}
      <Repeat />
      <p>Tap the stressed vowel, then say the whole word.</p>
      <Stress clip={w.night} />
      <h3>Your last line</h3>
      <p>It’s time to end your call with {inline(w.marta)}. Wish her good night first.</p>
      <p>__________!</p>
      <Ask before={<figure><Night last /></figure>} reply={spoken(marta, l.martaNight)} sample={l.youNight} />
      <p>Now listen once more. Reply aloud, then write your reply on that last line in your notebook.</p>
      {!finished && <button type="button" className="action" onClick={() => setLast(true)}>Your last line</button>}
    </div>
    {(last || finished) && <div className="last-line" ref={lastLine}>
      <figure><Night last /></figure>
      <Speaking learner={learner} prompts={[spoken(marta, l.martaNight)]} gaps={['__________!']} />
      <Cue action="write" />
      {!finished ? <button type="button" className="action" onClick={() => { finish(true); setLast(false); }}>Show a sample answer</button> :
        <div className="model">
          <Turn exchange={spoken(learner, l.youNight)} />
          <Script text={w.night.uk} /><Trace lines={[w.night.uk]} />
          <p>One word. Three syllables.</p>
          <p>And now you can write it in a language whose entire alphabet you know.</p>
        </div>}
    </div>}
  </section>;
}
