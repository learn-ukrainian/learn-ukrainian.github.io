import { Part, Subheading } from '../../../../trail-post/lesson/Progress';
import { Attempt, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { Play, Turn } from '../../../../trail-post/lesson/Speech';
import { lines as l, marta, reading } from './sounds';
import { Choose, Cue, inline, Reader, Repeat, sign, Stress, Table } from './Practice';
import { WritePlaces } from './Writing';
import { Doors, Scene, Tile } from './Pictures';

const tones = [l.openFact, l.openAsk, l.openJoy];
export function Intonation() {
  return <Part id="intonation" title={<>{[l.open, l.openAsk, l.openJoy].map(clip => <span key={clip.id}>{inline(clip)} </span>)}</>}>
    <p>{inline(l.marta)} says {inline(l.open, 'Відчи́нено')} three ways. Notice the punctuation after the word.</p>
    <ol className="gallery">{(['calm', 'unsure', 'relieved'] as const).map(subject =>
      <li key={subject}><Tile subject={subject} /></li>)}</ol>
    <p><Cue action="listen" /> What changes in her voice?</p>
    {tones.map((line, i) => <div className="row" key={line.id}>
      {i + 1}. <Turn exchange={{ speaker: marta, line }} help="repeat" />
    </div>)}
    <Table rows={[
      ['', 'Listen for'],
      [inline(l.open), <><b>Statement:</b> a calm, settled ending.</>],
      [inline(l.openAsk), <><b>Question:</b> a lift in pitch on the word being questioned.</>],
      [inline(l.openJoy), <><b>Exclamation:</b> a more expressive change in pitch and stronger emphasis.</>],
    ]} />
    <p>An exclamation can express delight, surprise or relief. It doesn't have to be loud.</p>
    <p>The word stress stays on <b>и</b> in all three recordings.</p>
    <Repeat />
    <p>To ask “Is the exit <i>here</i>?”, lift your voice on {inline(l.here)}.</p>
    <Reader clips={[l.exitFact, l.exitAsk, l.exitJoy]} pause />
  </Part>;
}

const quiz = [l.metroAsk, l.entranceJoy, l.entranceFact, l.metroFact, l.entranceAsk, l.metroJoy];
const replay = [l.entranceFact, l.entranceAsk, l.entranceJoy];

export function Punctuation() {
  return <Part id="punctuation" title={<>. ? !</>}>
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
    <Subheading>{inline(l.closed, 'Зачи́нено…')}</Subheading>
    <p>Say {inline(l.closed, 'Зачи́нено')} three ways. Use just that one word each time.</p>
    <ol>
      <li>Ask a friend whether the shop is closed.</li>
      <li>You’ve come all this way and it’s closed! Let the disappointment show in your voice.</li>
      <li>Tell a friend calmly that the shop is closed.</li>
    </ol>
    <p>Compare your three versions with the recording.</p>
    <Attempt>
      {[l.closedAsk, l.closedSad, l.closed].map((line, i) =>
        <div className="row" key={line.id}>{i + 1}. <Turn exchange={reading(line)} /></div>)}
      <p>Listen again to the question and the disappointed exclamation. Can you hear the difference in pitch?</p>
    </Attempt>
  </Part>;
}

export function WordStress() {
  return <Part id="stress" title={<><Cue action="listen" /> <span lang="uk">Ви́беріть.</span></>}>
    <p>Tap the stressed vowel in each word.</p>
    <div className="cards">{[l.restaurant, l.exit, l.closed, l.restroom, l.open, l.metro].map((clip, i) =>
      <Stress key={clip.id} number={i + 1} clip={clip} />)}</div>
    <WritePlaces />
  </Part>;
}

const warnings = [l.warning, l.secondWarning, l.warningEntrance, l.warningClosed];
const meanings = [
  ['Attention! No smoking!', 'Attention! Closed!', 'Attention! Exit!'],
  ['No entrance!', 'No smoking!', 'Closed!'],
  ['Attention! The exit is over there.', 'Attention! The entrance is here.', 'Attention! The entrance is over there.'],
  ['Attention! Open.', 'Attention! Closed.', 'Attention! No smoking.'],
];

export function Warnings() {
  return <Part id="warnings" title={inline(l.attention)}>
    <div className="beside reference">
      <Scene name="warning" />
      <div>
        <div className="row"><Cue action="read" /><Cue action="listen" /></div>
        <Turn exchange={reading(l.warning)} help="repeat" />
        <p>{inline(l.attention)} — Attention!<br />{inline(l.noSmoking)} — No smoking!</p>
      </div>
    </div>
    <p>Another sign uses a different word for <i>to smoke</i>.</p>
    <div className="beside reference"><Scene name="secondWarning" /><Turn exchange={reading(l.secondWarning)} help="repeat" /></div>
    <p>Both signs give the same warning. {inline(l.smoke)} and {inline(l.light)} mean <i>to smoke</i> here. {inline(l.not)} means <i>not</i> or <i>don’t</i>.</p>
    <Table rows={[
      [inline(l.notCafe), 'No, this isn’t a café.'],
      [inline(l.noSmoking), 'No smoking!'],
      [inline(l.secondWarning), 'No smoking!'],
    ]} />
    <p>In the first example, {inline(l.no)} answers a question. In both warnings, {inline(l.not)} comes before the verb.</p>
    <Choose />
    <p>Choose the English meaning of each notice.</p>
    <SetWithKey count={4} model={<Reader clips={warnings} />}>
      <div className="cards notices">{warnings.map((line, i) => <Question key={line.id} number={i + 1}
        prompt={<span lang="uk">{line.uk.toUpperCase()}</span>} options={meanings[i]} answer={[0, 1, 2, 1][i]} />)}</div>
    </SetWithKey>
  </Part>;
}

export function Facades() {
  return <Part id="facades" title={<>{inline(l.whereOpen)} {inline(l.whereEntrance)}</>}>
    <p><Cue action="read" /> Find somewhere to eat. These signs have no stress marks.</p>
    <SetWithKey count={5} model={<Reader clips={[l.shopSign, l.restaurantSign, l.cafeSign, l.doorSigns]} />}>
      <div className="reference">
        <Doors kind="fronts" />
        <p><b lang="uk">Ви́беріть.</b></p>
        <Question number={1} prompt={l.whereOpen.uk} options={['Магази́н', 'Рестора́н', 'Кафе́']} answer={1} example={l.restaurant} />
        <Question number={2} prompt={l.whereClosed.uk}
          options={['Магази́н і кафе́', 'Рестора́н і кафе́', 'Магази́н і рестора́н']} answer={0} explanation="Магази́н і кафе́." />
      </div>
      <div className="reference">
        <Doors kind="restaurant" />
        <Question number={3} prompt={l.whereEntrance.uk} options={['④', '⑤']} answer={1}
          example={{ ...l.entrance, uk: sign(l.entrance) + '.' }} />
        <Question number={4} prompt={l.whereExit.uk} options={['④', '⑤']} answer={0}
          example={{ ...l.exit, uk: 'ВИХІД.' }} />
        <Question number={5} prompt="What does the notice between the doors prohibit?"
          options={['Entering', 'Smoking', 'Leaving']} answer={1} example={l.noSmoking} />
      </div>
    </SetWithKey>
  </Part>;
}
