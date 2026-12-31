import { Conversation, Turn } from '../../../../trail-post/lesson/Speech';
import { Attempt, Question } from '../../../../trail-post/lesson/Practice';
import { lines as l, scenes, marta, roman, reading } from './sounds';
import { Choose, Cue, inline, Prompt } from './Practice';
import { Doors, Scene, Tile } from './Pictures';

export function LunchCall() {
  return <section id="lunch">
    <h2>13. {inline(l.whereYou)}</h2>
    <p>{inline(l.marta)} and {inline(l.roman)} have arranged to meet for lunch. They’re friends, so they use {inline(l.you)} with each other.</p>
    <div className="beside">
      <Scene name="bench" />
      <div>
        <p><b lang="uk">Відповіда́йте.</b> Help {inline(l.marta)} find her phone.</p>
        <Prompt exchange={{ speaker: marta, line: l.askPhone }} />
        <Attempt>
          <Turn exchange={reading(l.phoneHere)} />
          <p>Did you name the object and say where it is?</p>
        </Attempt>
      </div>
    </div>
    <div className="beside">
      <Scene name="call" />
      <div>
        <p><b lang="uk">Відповіда́йте.</b> Take {inline(l.roman)}’s part. Wave as you answer the first question. Then help {inline(l.marta)} find the entrance.</p>
        {scenes.lunchCall.lines.filter(turn => turn.speaker === marta).map(exchange =>
          <Prompt key={exchange.line.id} exchange={exchange} role={roman} />)}
      </div>
    </div>
    <Attempt>
      <Conversation {...scenes.lunchCall} />
      <p>{inline(l.marta)} says {inline(l.there)} because she’s across the square. For {inline(l.roman)}, the restaurant is {inline(l.here)}.</p>
      <p>Did you answer from {inline(l.roman)}’s position?</p>
    </Attempt>
  </section>;
}

export function Restaurant() {
  return <section id="food">
    <h2>14. {inline(l.food)}</h2>
    <p>The friends have found each other. They're inside the restaurant, looking at photos on the menu.</p>
    <div className="beside">
      <Scene name="menu" />
      <div>
        <div className="row"><Cue action="listen" /><Cue action="read" /></div>
        <Conversation {...scenes.menu} />
      </div>
    </div>
    <div className="beside"><Scene name="pitcher" /><Conversation {...scenes.pitcher} /></div>
    <div className="beside">
      <Scene name="refill" />
      <div>
        <Choose listen />
        <p>What is {inline(l.roman)} offering more of?</p>
        <Conversation {...scenes.moreJuice} />
        <div className="offer"><Question number={1} options={[l.bread, l.juice, l.soup].map((clip, index) =>
          ({ ...clip, uk: (index + 1) + '. ' + clip.uk }))} answer={1} /></div>
      </div>
    </div>
    <h3>{inline(l.more)}</h3>
    <p><b lang="uk">Відповіда́йте.</b> Take {inline(l.marta)}’s part. Accept the first offer and politely decline the second.</p>
    <ol className="scenes">{(['juice', 'basket'] as const).map(subject =>
      <li key={subject}><Tile subject={subject} /><Prompt role={marta} exchange={{ speaker: roman, line: l.more }} /></li>)}</ol>
    <Attempt>
      <div className="row">1. <Turn exchange={scenes.moreJuice.lines[1]} /></div>
      <div className="row">2. <Turn exchange={{ speaker: marta, line: l.noThanks }} /></div>
      <p>You can also accept with <b lang="uk">Так, будь ла́ска!</b></p>
    </Attempt>
  </section>;
}

export function Leaving() {
  const { lines } = scenes.leaving;
  return <section id="leaving">
    <h2>15. {inline(lines[0].line)}</h2>
    <p>Lunch is over. One last sign to find.</p>
    <div className="beside">
      <Doors kind="last" />
      <div>
        <Choose />
        <Question number={1} prompt={l.whereExit.uk} options={['①', '②', '③']} answer={1}
          example={{ ...l.exit, uk: 'ВИ́ХІД.' }} />
      </div>
    </div>
    <p><b lang="uk">Запита́йте. Відповіда́йте.</b></p>
    <div className="trace"><Scene name="far" /><Scene name="near" /></div>
    <p>First, be {inline(l.roman)}. Ask where the exit is. Then be {inline(l.marta)} and tell him you've found it.</p>
    <ol className="rounds">
      <li><Prompt exchange={lines[1]} role={roman} first /></li>
      <li><Prompt exchange={lines[2]} role={marta} /></li>
    </ol>
    <Attempt>
      <Conversation {...scenes.leaving} />
      <p>{inline(l.whereExit)} works too. Did your first line sound like a question and your last one like a happy discovery?</p>
      <h3>{inline(l.great)}</h3>
    </Attempt>
  </section>;
}
