import { Part, Subheading } from '../../../../trail-post/lesson/Progress';
import { Conversation, Play, Turn } from '../../../../trail-post/lesson/Speech';
import { Attempt, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { lines as l, scenes, marta, roman, reading } from './sounds';
import { Choose, Cue, inline, Prompt, word } from './Practice';
import { Doors, Scene, Tile } from './Pictures';

export function LunchCall() {
  return <Part id="lunch" title={inline(l.whereYou)}>
    <p>{inline(l.whereYou)} means <i>Where are you?</i> {inline(l.marta)} and {inline(l.roman)} use {inline(l.you)} with each other because they’re friends.</p>
    <div className="beside reference">
      <Scene name="bench" />
      <div>
        <p><b lang="uk">Відповіда́йте.</b> You’re beside the phone. Help {inline(l.marta)} find it. Answer her question in a full sentence.</p>
        <Prompt exchange={{ speaker: marta, line: l.askPhone }} />
        <Attempt>
          <Turn exchange={reading(l.phoneHere)} />
          <p>In {inline(l.phoneHere)} (<i>The phone is here.</i>), the first word names the object and the second tells us where it is.</p>
        </Attempt>
      </div>
    </div>
    <div className="beside reference">
      <Scene name="call" />
      <div>
        <p><b lang="uk">Відповіда́йте.</b> You’re {inline(l.roman)}, standing at the restaurant entrance. {inline(l.marta)} is across the square by the metro. Wave to her and answer her questions during the pauses.</p>
        {scenes.lunchCall.lines.filter(turn => turn.speaker === marta).map(exchange =>
          <Prompt key={exchange.line.id} exchange={exchange} role={roman} />)}
      </div>
    </div>
    <Attempt>
      <Conversation {...scenes.lunchCall} />
      <p>Listen for {inline(l.there)} in {inline(l.marta)}’s question and {inline(l.here)} in {inline(l.roman)}’s reply. They’re talking about the same restaurant from opposite sides of the square.</p>
    </Attempt>
  </Part>;
}

export function Restaurant() {
  return <Part id="food" title={inline(l.food)}>
    <p>The friends look at the menu. Both red and green borshch are Ukrainian dishes.</p>
    <div className="beside reference">
      <Scene name="menu" />
      <div>
        <div className="row"><Cue action="listen" /><Cue action="read" /></div>
        <Conversation {...scenes.menu} />
      </div>
    </div>
    <div className="beside reference"><Scene name="pitcher" /><Conversation {...scenes.pitcher} /></div>
    <p>{inline(l.bread, word(l.bread))} — bread · {inline(l.juice, word(l.juice))} — juice · {inline(l.soup, word(l.soup))} — borshch</p>
    <Choose listen />
    <p>What does {inline(l.roman)} offer {inline(l.marta)}?</p>
    <SetWithKey count={1} model={<div className="beside reference">
      <Scene name="refill" /><Conversation {...scenes.moreJuice} />
    </div>}>
      <Play clip={scenes.moreJuice.take} styleName="action conversation" hidden stopContent="■ Stop the conversation">▶ Play the conversation</Play>
      <div className="offer"><Question number={1} options={[l.bread, l.juice, l.soup].map((clip, index) =>
        ({ ...clip, uk: (index + 1) + '. ' + clip.uk }))} answer={1} /></div>
    </SetWithKey>
    <Subheading>{inline(l.more)}</Subheading>
    <p>{inline(l.more)} means <i>Would you like some more?</i> here.</p>
    <p><b lang="uk">Відповіда́йте.</b> You’re {inline(l.marta)}. Accept {inline(l.roman)}’s offer of more juice. Decline the bread with {inline(l.no)} and {inline(l.thanks, 'дя́кую')}.</p>
    <ol className="scenes">{(['juice', 'basket'] as const).map(subject =>
      <li key={subject} className="reference"><Tile subject={subject} /><Prompt role={marta} exchange={{ speaker: roman, line: l.more }} /></li>)}</ol>
    <Attempt>
      <div className="row">1. <Turn exchange={scenes.moreJuice.lines[1]} /></div>
      <div className="row">2. <Turn exchange={{ speaker: marta, line: l.noThanks }} /></div>
      <p>You can also accept with <span className="keep">{inline(l.yes, 'Так')},</span> {inline(l.welcome, 'будь ла́ска!')}</p>
    </Attempt>
  </Part>;
}

export function Leaving() {
  const { lines } = scenes.leaving;
  return <Part id="leaving" title={inline(lines[0].line)}>
    <p>Compare the two signs that start with <b>В</b>. Look closely at the second letter.</p>
    <div className="beside reference">
      <Doors kind="last" />
      <div>
        <Choose />
        <Question number={1} prompt={l.whereExit.uk} options={['①', '②', '③']} answer={1}
          example={{ ...l.exit, uk: 'ВИХІД.' }} />
      </div>
    </div>
    <p><b lang="uk">Запита́йте. Відповіда́йте.</b></p>
    <div className="reference">
      <div className="trace"><Scene name="far" /><Scene name="near" /></div>
      <p>In the first picture, you’re {inline(l.roman)}. Ask where the exit is. In the second, you’re {inline(l.marta)}. Answer {inline(l.roman)}’s question with a pleased exclamation.</p>
      <ol className="rounds">
        <li><Prompt exchange={lines[1]} role={roman} first /></li>
        <li><Prompt exchange={lines[2]} role={marta} /></li>
      </ol>
    </div>
    <Attempt>
      <Conversation {...scenes.leaving} />
      <p>You can also ask {inline(l.whereExit)} The exit is {inline(l.there)} when the friends are across the room and {inline(l.here)} when they reach the door.</p>
    </Attempt>
    <p>{inline(l.great)} — Very good!</p>
  </Part>;
}
