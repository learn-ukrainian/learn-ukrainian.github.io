import { Attempt, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { Play, Turn } from '../../../../trail-post/lesson/Speech';
import { lines as l, marta, reading } from './sounds';
import { Choose, Cue, inline, Reader, Repeat, sign, Stress, Table } from './Practice';
import { WritePlaces } from './Writing';
import { Doors, Scene, Tile } from './Pictures';

const tones = [l.openFact, l.openAsk, l.openJoy];
export function Intonation() {
  return <section id="intonation">
    <h2>7. {tones.map(clip => <span key={clip.id}>{inline(clip)} </span>)}</h2>
    <p>Imagine three different moments outside the same shop.</p>
    <ol className="gallery">{(['calm', 'unsure', 'relieved'] as const).map(subject =>
      <li key={subject}><Tile subject={subject} /></li>)}</ol>
    <p><Cue action="listen" /> The word stays the same. What changes in {inline(l.marta)}’s voice?</p>
    {tones.map((line, i) => <div className="row" key={line.id}>
      {i + 1}. <Turn exchange={{ speaker: marta, line }} help="repeat" />
    </div>)}
    <Table rows={[
      ['', 'Listen for'],
      [inline(l.openFact), <><b>Statement:</b> a calm, settled ending.</>],
      [inline(l.openAsk), <><b>Question:</b> a lift in pitch on the word being questioned.</>],
      [inline(l.openJoy), <><b>Exclamation:</b> a more expressive change in pitch and stronger emphasis.</>],
    ]} />
    <p>An exclamation can express delight, surprise or relief. It doesn't have to be loud.</p>
    <p>The word stress stays on <b>и</b> in all three recordings.</p>
    <Repeat />
    <p>Match the speaker’s voice, not just the words.</p>
    <Reader clips={[l.exitFact, l.exitAsk, l.exitJoy]} pause />
  </section>;
}

const quiz = [l.metroAsk, l.entranceJoy, l.entranceFact, l.metroFact, l.entranceAsk, l.metroJoy];
const replay = [l.entranceFact, l.entranceAsk, l.entranceJoy];

export function Punctuation() {
  return <section id="punctuation">
    <h2>8. . ? !</h2>
    <Choose listen />
    <p>Choose the punctuation that matches the voice.</p>
    <SetWithKey count={quiz.length} model={<>
      <p>Replay 3, 5 and 2 together. Listen to the change in pitch.</p>
      <Play clip={{ ...l.entranceFact, drill: replay }} styleName="action">▶ Replay 3, 5 and 2</Play>
      <Reader clips={replay} />
    </>}>
      <p className="marks">Statement · Question · Exclamation</p>
      <div className="cards">{quiz.map((line, i) =>
        <Question key={line.id} number={i + 1} heard={reading(line)} options={['.', '?', '!']} answer={[1, 2, 0, 0, 1, 2][i]} />
      )}</div>
    </SetWithKey>
    <h3>{inline(l.closed, 'Зачи́нено…')}</h3>
    <p>Now try all three voices yourself. Use just {inline(l.closed, 'Зачи́нено')} each time.</p>
    <ol>
      <li>You’re asking whether the shop is closed.</li>
      <li>You’re disappointed. You’ve come all this way and it’s closed!</li>
      <li>You’re calmly telling a friend it’s closed.</li>
    </ol>
    <p>Speak before you play the model.</p>
    <Attempt>
      {[l.closedAsk, l.closedSad, l.closed].map((line, i) =>
        <div className="row" key={line.id}>{i + 1}. <Turn exchange={reading(line)} /></div>)}
      <p>Could someone tell when you expected an answer and when you were disappointed?</p>
    </Attempt>
  </section>;
}

export function WordStress() {
  return <section id="stress">
    <h2>9. <Cue action="listen" /> <span lang="uk">Ви́беріть.</span></h2>
    <p>Tap the stressed vowel in each word.</p>
    <div className="cards">{[l.restaurant, l.exit, l.closed, l.restroom, l.open, l.metro].map((clip, i) =>
      <Stress key={clip.id} number={i + 1} clip={clip} />)}</div>
    <WritePlaces />
  </section>;
}

const warnings = [l.warning, l.secondWarning, l.warningEntrance, l.warningClosed];
const meanings = [
  ['Attention! No smoking!', 'Attention! Closed!', 'Attention! Exit!'],
  ['No entrance!', 'No smoking!', 'Closed!'],
  ['Attention! The exit is over there.', 'Attention! The entrance is here.', 'Attention! The entrance is over there.'],
  ['Attention! Open.', 'Attention! Closed.', 'Attention! No smoking.'],
];

export function Warnings() {
  return <section id="warnings">
    <h2>10. {inline(l.attention)}</h2>
    <div className="beside">
      <Scene name="warning" />
      <div>
        <div className="row"><Cue action="read" /><Cue action="listen" /></div>
        <Turn exchange={reading(l.warning)} help="repeat" />
        <p>{inline(l.attention)} — Attention!<br />{inline(l.noSmoking)} — No smoking!</p>
      </div>
    </div>
    <p>You may also see this version:</p>
    <div className="beside"><Scene name="secondWarning" /><Turn exchange={reading(l.secondWarning)} help="repeat" /></div>
    <p>On these signs, {inline(l.smoke)} and {inline(l.light)} both mean <i>to smoke</i>. The word {inline(l.not)} tells you not to do it.</p>
    <Table rows={[
      [inline(l.notCafe), 'No, this isn’t a café.'],
      [inline(l.noSmoking), 'No smoking!'],
      [inline(l.secondWarning), 'No smoking!'],
    ]} />
    <p>You only need to recognise these warnings.</p>
    <Choose />
    <p>No pictures this time. Choose the meaning of each notice.</p>
    <SetWithKey count={4} model={<Reader clips={warnings} />}>
      <div className="cards notices">{warnings.map((line, i) => <Question key={line.id} number={i + 1}
        prompt={<span lang="uk">{line.uk.toUpperCase()}</span>} options={meanings[i]} answer={[0, 1, 2, 1][i]} />)}</div>
    </SetWithKey>
  </section>;
}

export function Facades() {
  return <section id="facades">
    <h2>11. {inline(l.whereOpen)} {inline(l.whereEntrance)}</h2>
    <p><Cue action="read" /> You’re looking for somewhere to eat. Read the signs without playing any audio.</p>
    <div className="beside"><Doors kind="fronts" /><Doors kind="restaurant" /></div>
    <p><b lang="uk">Ви́беріть.</b></p>
    <SetWithKey count={5} model={<Reader clips={[l.shopSign, l.restaurantSign, l.cafeSign, l.doorSigns]} />}>
      <div className="cards">
        <Question number={1} prompt={l.whereOpen.uk} options={['Магази́н', 'Рестора́н', 'Кафе́']} answer={1} example={l.restaurant} />
        <Question number={2} prompt={l.whereClosed.uk}
          options={['Магази́н і кафе́', 'Рестора́н і кафе́', 'Магази́н і рестора́н']} answer={0} explanation="Магази́н і кафе́." />
        <Question number={3} prompt={l.whereEntrance.uk} options={['④', '⑤']} answer={1}
          example={{ ...l.entrance, uk: sign(l.entrance) + '.' }} />
        <Question number={4} prompt={l.whereExit.uk} options={['④', '⑤']} answer={0}
          example={{ ...l.exit, uk: sign(l.exit) + '.' }} />
        <Question number={5} prompt="What does the notice between the doors prohibit?"
          options={['Entering', 'Smoking', 'Leaving']} answer={1} example={l.noSmoking} />
      </div>
    </SetWithKey>
  </section>;
}
