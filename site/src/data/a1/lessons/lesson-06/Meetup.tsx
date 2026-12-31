import { useEffect, useRef, useState, type ReactNode } from 'react';
import { Conversation, Line, Play, Speaking, Turn, directions, type Clip } from '../../../../trail-post/lesson/Speech';
import { Attempt, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { Part, Subheading } from '../../../../trail-post/lesson/Progress';
import { Trace } from '../../../../trail-post/lesson/LetterPractice';
import { Ask, Reader, Respond, Script, Situations, Stress, capital, inline } from './Exercises';
import { Juice, Location, Night, Photo, Tile } from './CafeArt';
import { commands, learner, lines as l, marta, oleh, reading, roman, spoken, talks, w } from './sounds';

const { Cue } = directions(commands);
const titleCase = (clip: Clip) => ({ ...clip, uk: capital(clip) });

function ReadFirst({ number, picture, lines, prompt, options, answer, heading }: {
  number: number; picture: ReactNode; heading?: Clip; lines: Clip[]; prompt: string | Clip; options: Clip[]; answer: number;
}) {
  return <div className="reference beside read-first">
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
  const rows = [
    [w.toLive, l.liveExample], [w.repeatVerb, l.repeatExample], [w.very, l.veryExample], [w.woman, l.womanExample],
    [w.man, l.manExample], [w.food, l.foodExample], [w.letter, l.letterExample], [w.sound, l.soundExample],
  ];
  return <details>
    <summary lang="uk">{l.examples.uk}</summary>
    <Play clip={l.examples} label={l.examples.uk} styleName="listen" />
    <p>Ре́пліка — a line someone says.</p>
    <div className="examples">
      <div><b>{inline(w.word, capital(w.word))}</b><b>Ре́пліка</b></div>
      {rows.map(([entry, clip]) => {
        const at = clip.uk.indexOf(' ') + 1;
        return <div key={clip.id}>
          {inline(entry, clip.uk.slice(0, at - 1))}
          <Play clip={clip}><span lang="uk">{clip.uk.slice(at)}</span></Play>
        </div>;
      })}
    </div>
  </details>;
}

export function Meetup() {
  const [speaking, setSpeaking] = useState(false);
  return <Part id="meetup" title={<><Cue action="read" /> {l.whoThis.uk}</>}>
    <p>Read each text and choose your answer. Then play the recording to check your reading.</p>
    <Situations>
      <div><Subheading>1. {l.nameOleh.uk.slice(0, -1)}</Subheading>
        <ReadFirst number={1} picture={<div className="id-card"><Tile item="oleh" /><b lang="uk">{w.oleh.uk}</b></div>} lines={[l.nameOleh, l.olehLives]}
          prompt="Where does he live?" options={[w.kyiv, w.odesa]} answer={0} />
      </div>
      <div><Subheading>2. {l.meeting.uk}</Subheading>
        <div hidden={speaking}>
          <p>{w.marta.uk} and {w.oleh.uk} are meeting for the first time. They speak politely to each other.</p>
          <div className="reference beside">
            <figure><Photo scene="meet" /></figure>
            <div>
              <div id="main-text">{talks.meetup.lines.map(({ speaker, line }) => <div className="row printed" key={line.id}>
                {speaker.portrait}<span lang="uk">{line.uk}</span>
              </div>)}</div>
              <SetWithKey count={1} model={<><Line clip={l.meeting} /><Conversation {...talks.meetup} introduce={[oleh]} /></>}>
                <Question number={2} prompt={<>Which line does {w.marta.uk} use when she doesn’t hear the name clearly?</>}
                  options={[l.yourName, l.repeatPlease, l.manyThanks]} answer={1} />
              </SetWithKey>
            </div>
          </div>
        </div>
        {speaking && <button type="button" onClick={() => setSpeaking(false)}>Show the dialogue</button>}
      </div>
      <div><Subheading>3. {capital(w.photo)}</Subheading>
        <ReadFirst number={3} picture={<Photo scene="people" />} lines={[l.photoFriends]} prompt={l.whoHere}
          options={[w.andrii, w.yulia]} answer={1} />
      </div>
      <div><Subheading>4. {l.whereCafe.uk}</Subheading>
        <ReadFirst number={4} heading={l.whereCafe} picture={<Photo scene="street" />} lines={[l.street]} prompt="What does the first sentence say the building is?"
          options={[w.school, w.shop, w.cafe].map(titleCase)} answer={2} />
      </div>
    </Situations>
    <Subheading>Your turn</Subheading>
    <p>You’re meeting {inline(w.oleh)} for the first time. The café noise makes his name hard to hear. In the first pause, ask him to repeat it. In the second, thank him.</p>
    <div onClick={() => setSpeaking(true)}>
      <Speaking prompts={[spoken(oleh, l.introduce), spoken(oleh, l.olehAgain)]} learner={learner} gaps={['1. __________', '2. __________']} />
      <Turn exchange={spoken(oleh, l.olehWelcome)} hidden listenLabel="Hear the reply" />
      <Attempt>
        <Turn exchange={spoken(oleh, l.introduce)} /><Turn exchange={spoken(learner, l.youRepeat)} />
        <Turn exchange={spoken(oleh, l.olehAgain)} /><Turn exchange={spoken(learner, l.youThanks)} />
        <Turn exchange={spoken(learner, l.youVery)} /><Turn exchange={spoken(oleh, l.olehWelcome)} />
      </Attempt>
    </div>
    <p>{inline(w.repeatVerb, capital(w.repeatVerb))} means “to repeat”. To ask someone politely, say {inline(l.repeatPlease)} — Please repeat that.</p>
    <Examples />
  </Part>;
}

const notes = [
  [l.groupNote, 4, 'Оле́г, Ю́ля, Андрі́й.'], [l.yevaNote, 3, 'Є́ва.'], [l.porchNote, 2, 'Ґа́нок, кіт і м’яч.'],
  [l.schoolNote, 5, 'Шко́ла й кафе́.'], [l.foodNote, 1, 'Хліб, джем і борщ.'],
  [l.thisBall, 2, l.thisBall.uk], [l.thisButton, 1, l.thisButton.uk],
] as const;

function Note({ index, done, finish }: { index: number; done: boolean; finish: (done: boolean) => void }) {
  const [show, setShow] = useState(false);
  const [line, answer, description] = notes[index];
  useEffect(() => { if (!done) setShow(false); }, [done]);
  const number = index < 5 ? index + 1 : index - 4;
  const writing = <Script text={line.uk} quiz />;
  return <div className="album-note">
    <SetWithKey count={1} model={<>
      <NoteReveal finish={finish} />
      <Play hidden clip={line} styleName="listen" label={'Narrator. Play note ' + number} />
      {show && <Line clip={line} />}
    </>}>
      <Question number={number} answer={answer - 1} options={index < 5 ? ['1', '2', '3', '4', '5'] : ['1', '2']}
        explanation={index < 5 ? description : undefined}
        handwritten={done ? <button type="button" className="paper-note" aria-expanded={show} aria-label="Show printed note"
          onClick={() => setShow(!show)}>{writing}</button> : writing} />
    </SetWithKey>
  </div>;
}

// The shared question mounts the key after a correct answer or the second try.
function NoteReveal({ finish }: { finish: (done: boolean) => void }) {
  useEffect(() => {
    finish(true);
    return () => finish(false);
  }, [finish]);
  return null;
}

export function Album() {
  const [picks, setPicks] = useState<boolean[]>([]);
  const [callbacks] = useState(() => notes.map((_, i) => (done: boolean) =>
    setPicks(previous => { const next = [...previous]; next[i] = done; return next; })));
  const note = (i: number) => <Note key={i} index={i} done={picks[i]} finish={callbacks[i]} />;
  return <Part id="album" title={<><Cue action="read" /> Письмо́ від руки́</>}>
    <p>Письмо́ від руки́ — handwriting.</p>
    <p>Read the handwritten notes. Look for names, objects and places that you can recognise in the photos.</p>
    <div className="reference matches">
      <ol className="gallery">{(['meal', 'porch', 'yeva', 'group', 'buildings'] as const).map(scene =>
        <li key={scene}><Photo scene={scene} /></li>)}</ol>
      <div><p>For each note, choose the number of the matching photo.</p><Situations>{[0, 1, 2, 3, 4].map(note)}</Situations></div>
    </div>
    <p>Play the recordings and follow the handwritten words with your finger. Tap a note to compare it with the printed version.</p>
    <Subheading>{l.whatThis.uk}</Subheading>
    <p>Look at the objects the arrows point to in these two close-ups.</p>
    <div className="reference matches">
      <ol className="gallery"><li><Photo scene="buttonDetail" /></li><li><Photo scene="ballDetail" /></li></ol>
      <div><p>For each handwritten caption, choose picture 1 or 2.</p>{[5, 6].map(note)}</div>
    </div>
    {picks.filter(Boolean).length === notes.length && <details>
      <summary>Look closer</summary>
      <div className="reference beside"><figure><Photo scene="collage" /></figure><div lang="uk" className="read">{l.findFood.uk}<br />{l.findThings.uk}</div></div>
      <div className="reference beside"><figure><Photo scene="step" /></figure><div lang="uk" className="read">{l.findPorch.uk}</div></div>
      <SetWithKey count={1} model={<Reader rows={[l.findFood, l.findThings, l.findPorch]} />}>
        <Question number={1} prompt="Which pair is not food?" options={[l.soupBread, l.buttonBall]} answer={1} />
      </SetWithKey>
    </details>}
  </Part>;
}

export function ConversationPractice() {
  return <Part id="conversation" title={inline(l.questions)}>
    <p>Ask and answer aloud from memory. Use the pictures and the English prompts to help you.</p>
    <Subheading>1. You ask</Subheading>
    <p>Ask {inline(w.roman)} each question in Ukrainian. Speak in the pause before he answers.</p>
    <Situations>
      <div className="reference"><Ask prompt={<p>1. Who’s this? __________?</p>} before={<Photo scene="silhouette" />} after={<Tile item="oleh" />} reply={spoken(roman, l.thisOleh)} sample={l.youWho} /></div>
      <div className="reference"><Ask prompt={<p>2. What's this? __________?</p>} before={<Photo scene="covered" />} after={<Tile item="soup" />} reply={spoken(roman, l.menuSoup)} sample={l.youWhat} /></div>
      <div className="reference"><Ask prompt={<p>3. Where’s the phone? __________?</p>} before={<Location scene="search" />} after={<Location scene="found" />} reply={spoken(roman, l.phoneThere)} sample={l.youWhere} /></div>
    </Situations>
    <p>Check the first word of each question. {inline(w.who, capital(w.who))} asks about people and animals, {inline(w.what)} about things and {inline(w.where)} about places.</p>
    <Subheading>2. You answer</Subheading>
    <p>Look at each photo and answer {inline(w.marta)}’s question during the pause.</p>
    <Situations>{[l.askMenu, l.isBread, l.isShop, l.askMenu].map((line, i) => <div className="reference" key={i}>
      {[<Photo key="print" scene="framed" />, <Tile key="soup" item="soup" />, <Tile key="cafe" item="cafe" />, <Tile key="phone" item="phone" />][i]}
      <Respond prompt={spoken(marta, line)} answers={[[l.sayPhoto], [l.saySoup, l.rejectBread], [l.sayCafe, l.rejectShop], [l.sayPhone]][i]} />
    </div>)}</Situations>
    <p>Use {inline(w.no)} to reject a wrong guess. If you repeat the incorrect word, put {inline(w.not)} before it.</p>
    <p>Both the short and long answers are correct.</p>
    <Subheading>3. Your turn</Subheading>
    <Situations>
      <div className="reference"><Ask prompt={<p>1. Speak first. Ask politely for more juice. __________</p>} before={<Juice scene="ask" />} reply={spoken(roman, l.welcome)} sample={l.youRequest} /></div>
      <div className="reference"><Photo scene="card" /><p>2. Wait for {inline(w.marta)}’s question. Which label goes beside {inline(w.roman)}’s name? __________</p>
        <Respond hidden prompt={spoken(marta, l.askMenu)} after={spoken(marta, l.thank)} answers={[l.sayName, l.youName]}>
          <div className="id-card"><Tile item="roman" />{inline(l.nameRoman, l.nameRoman.uk.slice(0, -1))}</div>
        </Respond></div>
    </Situations>
    <Attempt label="Listen after your turn"><Reader rows={[l.morePlease, l.thisName]} repeat /></Attempt>
    <p>Did you pronounce both sounds of <b>щ</b> in {inline(w.more)}? Did you stress the last syllable of {inline(w.name)}?</p>
  </Part>;
}

export function GoodNight({ last, setLast }: { last: boolean; setLast: (last: boolean) => void }) {
  const [finished, finish] = useState(false);
  const lastLine = useRef<HTMLDivElement>(null);
  useEffect(() => { lastLine.current?.scrollIntoView({ block: last ? 'start' : 'center' }); }, [last, finished]);
  return <Part id="night" title={last ? null : inline(w.night)}>
    <div hidden={last}>
      <div className="reference beside"><figure><Night /></figure><div><Cue action="listen" /><Conversation {...talks.night} /></div></div>
      <p>{inline(w.night)} — Good night!</p>
      <p>Use {inline(w.night)} to wish someone a good night when you part for the evening or when they go to bed. You wouldn’t use it to greet someone.</p>
      <div className="row"><Cue action="read" /><Cue action="repeat" /></div>
      <Reader rows={[l.hello, w.bye, w.night]} repeat />
      <Subheading><Cue action="listen" /></Subheading>
      <p>Choose the picture that fits what you hear.</p>
      <div className="reference">
        <ol className="gallery farewell"><li><Photo scene="greet" /></li><li><Night /></li><li><Photo scene="leave" /></li></ol>
        {[w.bye, w.night, l.hello].map((clip, i) => <Question key={clip.id} number={i + 1}
          heard={reading(clip)} options={['1', '2', '3']} answer={2 - i} />)}
      </div>
      <Subheading><Cue action="listen" /> <Cue action="repeat" /></Subheading>
      <p>Tap the stressed vowel, then say the whole word.</p>
      <Stress clip={w.night} />
      <Subheading>Your last line</Subheading>
      <div className="reference">
        <figure><Night last /></figure>
        <p>It’s time to end your call with {inline(w.marta)}. Wish her good night first.</p>
        <p>__________!</p>
        <Ask before={null} reply={spoken(marta, l.martaNight)} sample={l.youNight} />
      </div>
      <p>This time {inline(w.marta)} speaks first. Reply aloud, then write your reply by hand.</p>
      {!finished && <button type="button" className="action" onClick={() => setLast(true)}>Your last line</button>}
    </div>
    {(last || finished) && <div className="reference last-line" ref={lastLine}>
      <figure><Night last /></figure>
      <Speaking learner={learner} prompts={[spoken(marta, l.martaNight)]} gaps={['__________!']} />
      <Cue action="write" />
      {!finished ? <button type="button" className="action" onClick={() => { finish(true); setLast(false); }}>Show a sample answer</button> :
        <div className="model">
          <Turn exchange={spoken(learner, l.youNight)} />
          <Script text={w.night.uk} /><Trace lines={[w.night.uk]} />
          <p>Read what you wrote aloud. In {inline(w.night)}, the middle of the three syllables takes the stress.</p>
        </div>}
    </div>}
  </Part>;
}
