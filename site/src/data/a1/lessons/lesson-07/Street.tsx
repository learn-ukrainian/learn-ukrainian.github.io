import { Conversation, Line, Turn } from '../../../../trail-post/lesson/Speech';
import { Attempt, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { lines as l, scenes, marta, roman } from './sounds';
import { Choose, Cue, inline, Prompt, Reader, Repeat, sign, Table, word } from './Practice';
import { Doors, Scene, Tile, type Subject } from './Pictures';

export function Arrival() {
  return <>
    <header id="start">
      <div>
        <h1>7. <Line clip={l.whereEntrance} help="repeat" /> — Where’s the entrance?</h1>
        <p>Today you’ll read Ukrainian street signs, find your way around town and hear how the same words can sound like a statement, a question or an exclamation.</p>
        <p>Have a pen and paper ready. Allow about 40 minutes.</p>
      </div>
    </header>
    <section id="friends">
      <h2>1. {inline(l.friends)}</h2>
      <div className="beside">
        <figure><Scene name="friends" /></figure>
        <div>
          <p>{inline(l.marta)} and {inline(l.roman)} are friends. They want to go into the shop.</p>
          <div className="row"><Cue action="listen" /><Cue action="read" /></div>
          <div id="main-text"><Conversation {...scenes.shopDoors} introduce={[marta, roman]} /></div>
        </div>
      </div>
      <Table rows={[[inline(l.entrance, sign(l.entrance)), 'Entrance'], [inline(l.exit, sign(l.exit)), 'Exit']]} />
      <p>One extra letter changes the meaning. Look for <b>и</b> after <b>в</b>. Listen for the extra syllable, too.</p>
      <div className="row"><Cue action="read" /><Cue action="repeat" /></div>
      <Reader clips={[l.entrance, l.exit, l.thisEntrance, l.thisExit, l.whereEntrance, l.whereExit]} pause />
      <h3>{inline(l.doorChoice)}</h3>
      <p>{inline(l.or)} means <i>or</i> here.</p>
      <div className="beside">
        <Doors kind="two" />
        <div>
          <Choose first />
          <Question number={1} prompt="You want to go in." options={['①', '②']} answer={1} example={{ ...l.entrance, uk: sign(l.entrance) + '.' }} />
          <Question number={2} prompt="You want to leave." options={['①', '②']} answer={0} example={{ ...l.exit, uk: sign(l.exit) + '.' }} />
        </div>
      </div>
      <h3>{inline(l.position)}</h3>
      <div className="beside">
        <Scene name="opposite" />
        <div>
          <p><Cue action="listen" /> Notice how the answer changes with the speaker’s position.</p>
          <Conversation {...scenes.opposite} />
          <Table rows={[
            [inline(l.marta), inline(l.roman)],
            [inline(l.entranceFact), inline(scenes.shopDoors.lines[3].line)],
            [inline(l.exitThere), inline(l.exitFact)],
          ]} />
        </div>
      </div>
    </section>
  </>;
}

const gallery: Subject[] = ['phone', 'restaurant', 'metro', 'photo', 'restroom', 'cafe'];
const international = [
  [l.metro, 3], [l.photo, 4], [l.restroom, 5], [l.phone, 1], [l.restaurant, 2], [l.cafe, 6],
] as const;

export function International() {
  return <section id="international">
    <h2>3. {inline(l.what)}</h2>
    <p>You already know {inline(l.cafe)}, {inline(l.phone)} and {inline(l.photo)}. Can you recognise three more international words?</p>
    <SetWithKey count={6} model={<>
      <Repeat />
      <Reader clips={[l.sayMetro, l.sayPhoto, l.sayRestroom, l.sayPhone, l.sayRestaurant, l.sayCafe]} pause />
      <p>Notice <b>Р</b> in {inline(l.restaurant, sign(l.restaurant))} and {inline(l.metro, sign(l.metro))}. Read it as the Ukrainian letter you learned.</p>
      <p>And remember: {inline(l.shop)} means <i>shop</i>, not <i>magazine</i>.</p>
    </>}>
      <ol className="gallery">{gallery.map(subject => <li key={subject}><Tile subject={subject} /></li>)}</ol>
      <p><Cue action="read" /> Match each word to a picture. Try reading it aloud before listening.</p>
      <div className="cards">{international.map(([clip, picture], i) =>
        <Question key={clip.id} number={i + 1} prompt={<span lang="uk">{sign(clip)}</span>}
          options={['1', '2', '3', '4', '5', '6']} answer={picture - 1}
          explanation={sign(clip) + ' — ' + picture + ', ' + clip.en + '.'} />
      )}</div>
    </SetWithKey>
  </section>;
}

const directions = [
  ['You need the restroom.', 2, l.restroom],
  ['You want to take the subway.', 1, l.metro],
  ['You’re meeting someone for dinner at the restaurant.', 0, l.restaurant],
  ['You need to buy bread at the shop.', 0, l.shop],
] as const;

export function Directions() {
  const asks = [l.askMetro, l.askRestaurant, l.askRestroom];
  return <section id="directions">
    <h2>4. {inline(scenes.square.lines[0].line)}</h2>
    <div className="row"><Cue action="listen" /><Cue action="read" /></div>
    <div className="beside"><Scene name="square" /><Conversation {...scenes.square} /></div>
    <div className="beside"><Scene name="hall" /><Conversation {...scenes.hall} /></div>
    <Choose />
    <div className="beside">
      <figure className="signpost" lang="uk">{[l.restaurant, l.metro, l.restroom, l.shop].map((clip, i) =>
        <b key={clip.id}>{['←', '↑', '→', '←'][i]}　{sign(clip)}</b>)}</figure>
      <div>
        <p>Which arrow will you follow?</p>
        {directions.map(([prompt, answer, clip], i) => <Question key={clip.id} prompt={prompt} number={i + 1}
          options={['←', '↑', '→']} answer={answer} example={{ ...clip, uk: sign(clip) }} />)}
      </div>
    </div>
    <p><b lang="uk">Запита́йте.</b> — Ask a question.</p>
    <p>Now imagine the sign is missing. Take the part with the blank line. Ask where to find the place in each picture.</p>
    <ol className="scenes">{(['findMetro', 'findRestaurant', 'findRestroom'] as const).map((name, i) =>
      <li key={name}><Scene name={name} />
        <Prompt role={i === 1 ? roman : marta} exchange={i === 1 ? { speaker: marta, line: l.martaThere } : { speaker: roman, line: l.romanThere }} first />
      </li>)}</ol>
    <Attempt>
      {asks.map((line, i) => <div className="row" key={line.id}>{i + 1}. <Turn exchange={{ speaker: i === 1 ? roman : marta, line }} /></div>)}
      <p>Did you start with {inline(l.where, 'Де')} and name the right place?</p>
      <p><Cue action="read" /> Compare these questions. Only the place changes.</p>
      <Reader clips={[l.compareShop, l.compareCafe, l.compareDoors]} />
    </Attempt>
  </section>;
}

export function OpenClosed() {
  const yesOpen = scenes.lunchCall.lines[5];
  const noClosed = scenes.lunchCall.lines[9];
  return <section id="open">
    <h2>5. {inline(l.openAsk)}</h2>
    <div className="row"><Cue action="listen" /><Cue action="read" /></div>
    <div className="beside"><Scene name="bakery" /><Conversation {...scenes.bakery} /></div>
    <p>{inline(scenes.bakery.lines[0].line)} — Is it open here?<br />
      {inline(scenes.bakery.lines[2].line)} — What about over there?</p>
    <Table rows={[[inline(l.open, sign(l.open)), 'Open'], [inline(l.closed, sign(l.closed)), 'Closed']]} />
    <p>Look at the beginning: <b>від</b> or <b>за</b>. The rest of the word sounds the same.</p>
    <Table rows={[
      ['Beginning', 'Rest of the word', ''],
      ['від', 'чи́нено', inline(l.open, word(l.open))],
      ['за', 'чи́нено', inline(l.closed, word(l.closed))],
    ]} />
    <Cue action="repeat" />
    <Reader clips={[l.openClosed, l.openYes, l.openNo]} pause />
    <h3>{inline(l.yesNo)}</h3>
    <p>Take {inline(l.roman)}’s part. You can see inside each place; {inline(l.marta)} can’t.</p>
    <ol className="gallery">{(['serve', 'locked', 'bread'] as const).map(subject =>
      <li key={subject}><Tile subject={subject} /></li>)}</ol>
    <p><b lang="uk">Відповіда́йте.</b> — Answer aloud. Say whether it’s open or closed, not just yes or no.</p>
    <ol className="rounds">{[l.askOpen, l.askOpen, l.askClosed].map((line, i) =>
      <li key={i}><Prompt role={roman} exchange={{ speaker: marta, line }} /></li>)}</ol>
    <Attempt>
      {[yesOpen, noClosed, { speaker: roman, line: l.noOpen }].map((exchange, i) =>
        <div className="row" key={exchange.line.id}>{i + 1}. <Turn exchange={exchange} /></div>)}
      <p>In 3, the question was <i>Is it closed?</i> You need {inline(l.no)} even though the shop is open.</p>
      <p>Compare:</p>
      <Table rows={[
        ['', 'Open', 'Closed'],
        [inline(l.openAsk), inline(yesOpen.line), inline(noClosed.line)],
        [inline(l.closedAsk), inline(l.noOpen), inline(l.yesClosed)],
      ]} />
      <Reader clips={[l.closedNo, l.closedYes]} />
    </Attempt>
  </section>;
}
