import { Opening, Part, Subheading } from '../../../../trail-post/lesson/Progress';
import { Conversation, Turn } from '../../../../trail-post/lesson/Speech';
import { Attempt, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { lines as l, scenes, marta, roman } from './sounds';
import { Choose, Cue, inline, Prompt, Reader, Repeat, sign, Table, word } from './Practice';
import { Doors, Scene, Tile, type Subject } from './Pictures';

export function Arrival() {
  return <>
    <Opening id="start" title={<>{inline(l.whereEntrance)} — Where’s the entrance?</>} picture={null}>
      <p>{inline(l.entrance, sign(l.entrance))} means <i>entrance</i>. Add <b>И</b> after <b>В</b> and the sign reads {inline(l.exit, sign(l.exit))} — <i>exit</i>.</p>
    </Opening>
    <Part id="friends" title={inline(l.friends)}>
      <div className="beside reference">
        <figure><Scene name="friends" /></figure>
        <div>
          <p>In {inline(l.whereEntrance)}, {inline(l.where)} means <i>where</i>. Listen for {inline(l.there)} (<i>there</i>) in {inline(l.roman)}’s answer.</p>
          <div className="row"><Cue action="listen" /><Cue action="read" /></div>
          <Conversation {...scenes.shopDoors} introduce={[marta, roman]} />
        </div>
      </div>
      <Table rows={[[inline(l.entrance, sign(l.entrance)), 'Entrance'], [inline(l.exit, sign(l.exit)), 'Exit']]} />
      <p>{inline(l.entrance, 'Вхід')} has one syllable. {inline(l.exit, 'Ви́хід')} has two, with the stress on <b>и</b>. Most signs leave out the stress mark.</p>
      <div className="row"><Cue action="read" /><Cue action="repeat" /></div>
      <Reader clips={[l.entrance, l.exit, l.thisEntrance, l.thisExit, l.whereEntrance, l.whereExit]} pause />
      <Subheading>{inline(l.doorChoice)}</Subheading>
      <p>{inline(l.or)} means <i>or</i> here.</p>
      <div className="beside reference">
        <Doors kind="two" />
        <div>
          <Choose first />
          <Question number={1} prompt="You want to go in." options={['①', '②']} answer={1} example={{ ...l.entrance, uk: sign(l.entrance) + '.' }} />
          <Question number={2} prompt="You want to leave." options={['①', '②']} answer={0} example={{ ...l.exit, uk: sign(l.exit) + '.' }} />
        </div>
      </div>
      <Subheading>{inline(l.position)}</Subheading>
      <div className="beside reference">
        <Scene name="opposite" />
        <div>
          <p>{inline(l.here, 'Тут')} means <i>here</i>, close to the person speaking. {inline(l.there, 'Там')} means <i>there</i>, farther away.</p>
          <p><Cue action="listen" /> Which door is beside each speaker?</p>
          <Conversation {...scenes.opposite} />
          <Table rows={[
            [inline(l.marta), inline(l.roman)],
            [inline(l.entranceFact), inline(scenes.shopDoors.lines[3].line)],
            [inline(l.exitThere), inline(l.exitFact)],
          ]} />
        </div>
      </div>
    </Part>
  </>;
}

const gallery: Subject[] = ['phone', 'restaurant', 'metro', 'photo', 'restroom', 'cafe'];
const international = [
  [l.metro, 3], [l.photo, 4], [l.restroom, 5], [l.phone, 1], [l.restaurant, 2], [l.cafe, 6],
] as const;

export function International() {
  return <Part id="international" title={inline(l.what)}>
    <p>Three of these words are familiar from earlier lessons — {inline(l.cafe)}, {inline(l.phone)} and {inline(l.photo)}. The other three sound similar to their English equivalents.</p>
    <SetWithKey count={6} model={<>
      <Repeat />
      <Reader clips={[l.sayMetro, l.sayPhoto, l.sayRestroom, l.sayPhone, l.sayRestaurant, l.sayCafe]} pause />
      <p>The letter <b>Р</b> stands for the <i>r</i> sound in both {inline(l.restaurant, sign(l.restaurant))} and {inline(l.metro, sign(l.metro))}.</p>
    </>}>
      <div className="reference">
        <ol className="gallery">{gallery.map(subject => <li key={subject}><Tile subject={subject} /></li>)}</ol>
        <p><Cue action="read" /> Read each word aloud and match it to a picture.</p>
        <div className="cards">{international.map(([clip, picture], i) =>
          <Question key={clip.id} number={i + 1} prompt={<span lang="uk">{sign(clip)}</span>}
            options={['1', '2', '3', '4', '5', '6']} answer={picture - 1}
            explanation={sign(clip) + ' — ' + picture + ', ' + clip.en + '.'} />
        )}</div>
      </div>
    </SetWithKey>
  </Part>;
}

const directions = [
  ['You need the restroom.', 2, l.restroom],
  ['You want to take the subway.', 1, l.metro],
  ['You’re meeting someone for dinner at the restaurant.', 0, l.restaurant],
  ['You need to buy bread at the shop.', 0, l.shop],
] as const;

export function Directions() {
  const asks = [l.askMetro, l.askRestaurant, l.askRestroom];
  return <Part id="directions" title={inline(scenes.square.lines[0].line)}>
    <div className="row"><Cue action="listen" /><Cue action="read" /></div>
    <div id="main-text">
      <div className="beside reference"><Scene name="square" /><Conversation {...scenes.square} /></div>
      <div className="beside reference"><Scene name="hall" /><Conversation {...scenes.hall} /></div>
    </div>
    <Choose />
    <p>{inline(l.shop)} looks like the English word <i>magazine</i>. On a street sign it means <i>shop</i>.</p>
    <div className="beside reference">
      <figure className="signpost" lang="uk">{[l.restaurant, l.metro, l.restroom, l.shop].map((clip, i) =>
        <b key={clip.id}>{['←', '↑', '→', '←'][i]}　{sign(clip)}</b>)}</figure>
      <div>
        <p>Which arrow will you follow?</p>
        {directions.map(([prompt, answer, clip], i) => <Question key={clip.id} prompt={prompt} number={i + 1}
          options={['←', '↑', '→']} answer={answer} example={{ ...clip, uk: sign(clip) }} />)}
      </div>
    </div>
    <p><Cue action="read" /> Each question starts with {inline(l.where, 'Де')} (<i>where</i>). The next word names the place.</p>
    <Reader clips={[l.compareShop, l.compareCafe, l.compareDoors]} />
    <p><b lang="uk">Запита́йте.</b> — Ask a question.</p>
    <p>Each card shows a place. Ask where it is in Ukrainian. Say the question aloud during the pause.</p>
    <ol className="scenes">{(['findMetro', 'findRestaurant', 'findRestroom'] as const).map((name, i) =>
      <li key={name} className="reference"><Scene name={name} />
        <Prompt role={i === 1 ? roman : marta} exchange={i === 1 ? { speaker: marta, line: l.martaThere } : { speaker: roman, line: l.romanThere }} first />
      </li>)}</ol>
    <Attempt>
      {asks.map((line, i) => <div className="row" key={line.id}>{i + 1}. <Turn exchange={{ speaker: i === 1 ? roman : marta, line }} /></div>)}
      <p>Check that each question starts with {inline(l.where, 'Де')} and names the place on the card.</p>
    </Attempt>
  </Part>;
}

export function OpenClosed() {
  const yesOpen = scenes.lunchCall.lines[5];
  const noClosed = scenes.lunchCall.lines[9];
  return <Part id="open" title={inline(l.openAsk)}>
    <div className="row"><Cue action="listen" /><Cue action="read" /></div>
    <div className="beside reference"><Scene name="bakery" /><Conversation {...scenes.bakery} /></div>
    <p>{inline(scenes.bakery.lines[0].line)} — Is it open here?<br />
      {inline(scenes.bakery.lines[2].line)} — What about over there?</p>
    <Table rows={[[inline(l.open, sign(l.open)), 'Open'], [inline(l.closed, sign(l.closed)), 'Closed']]} />
    <p>The first part tells you which sign you’re reading. <b>від</b> goes with <i>open</i> and <b>за</b> with <i>closed</i>. The rest sounds the same.</p>
    <Table rows={[
      ['Beginning', 'Rest of the word', ''],
      ['від', 'чи́нено', inline(l.open, word(l.open))],
      ['за', 'чи́нено', inline(l.closed, word(l.closed))],
    ]} />
    <Cue action="repeat" />
    <Reader clips={[l.openClosed, l.openYes, l.openNo]} pause />
    <p>{inline(l.closedAsk)} means <i>Is it closed?</i> If it’s open, say {inline(l.no)}.</p>
    <Table rows={[
      ['', 'Open', 'Closed'],
      [inline(l.openAsk), inline(yesOpen.line), inline(noClosed.line)],
      [inline(l.closedAsk), inline(l.noOpen), inline(l.yesClosed)],
    ]} />
    <Reader clips={[l.closedNo, l.closedYes]} pause />
    <Subheading>{inline(l.yesNo)}</Subheading>
    <p>You’re {inline(l.roman)}. Only you can see inside. Look at each picture and answer {inline(l.marta)}’s question.</p>
    <p><b lang="uk">Відповіда́йте.</b> — Answer aloud. Start with {inline(l.yes)} or {inline(l.no)}, then say whether the place is open or closed.</p>
    <ol className="scenes">{(['serve', 'locked', 'bread'] as const).map((subject, i) =>
      <li className="reference" key={subject}><Tile subject={subject} />
        <Prompt role={roman} exchange={{ speaker: marta, line: i === 2 ? l.askClosed : l.askOpen }} />
      </li>)}</ol>
    <Attempt>
      {[yesOpen, noClosed, { speaker: roman, line: l.noOpen }].map((exchange, i) =>
        <div className="row" key={exchange.line.id}>{i + 1}. <Turn exchange={exchange} /></div>)}
      <p>In picture 3 the shop is open. {inline(l.marta)} asks whether it’s <i>closed</i>, so the answer starts with {inline(l.no)}.</p>
    </Attempt>
  </Part>;
}
