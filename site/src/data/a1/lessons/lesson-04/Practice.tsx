import { Subheading } from '../../../../trail-post/lesson/Progress';
import { Fragment, useRef, useState, type ReactNode } from 'react';
import { Attempt, Question, SetWithKey } from '../../../../trail-post/lesson/Practice';
import { Badge, Conversation, Line, Play, Turn, directions, type Clip, type Exchange } from '../../../../trail-post/lesson/Speech';
import { c, read, samples, talks, type Talk } from './sounds';
import { Photo, type Scene } from './Workshop';

export const { Cue } = directions(c);
export const word = (clip: Clip, uk = clip.uk.replace(/\.$/, '').toLowerCase()): Clip => ({ ...clip, uk });
export const tap = (clip: Clip, text = clip.uk) => <Line clip={clip} text={text} help="known" />;
export function Reader({ lines, pause, show }: { lines: Clip[]; pause?: boolean; show?: boolean }) {
  return (
    <div className="reader">
      {lines.map((line, i) => (
        <Turn key={i} exchange={read(line)} pause={pause} help={show ? 'first' : 'repeat'} />
      ))}
    </div>
  );
}

/** Play the original clips in order, preserving a pause between items. */
export function Drill({ lines, pause, hidden }: { lines: Clip[]; pause?: boolean; hidden?: boolean }) {
  const clip = { id: '', uk: lines.map((l) => l.uk).join(' '), en: lines.map((l) => l.en).join(' '), drill: lines };
  return (
    <Turn exchange={read(clip)} hidden={hidden} pause={pause} help="repeat">
      <span>
        {lines.map((line, i) => (
          <Fragment key={i}>
            {i > 0 ? ' ' : null}
            {tap(line)}
          </Fragment>
        ))}
      </span>
    </Turn>
  );
}

// Only mount an exercise's key after an attempt. A separate panel for each
// item also keeps the preceding answer out of sight on a small screen.
export function Series({ items, model, after }: { items: ReactNode[]; model?: ReactNode; after?: ReactNode[] }) {
  const [index, go] = useState(0);
  return (
    <div className="series">
      {items.map(
        (item, i) =>
          i <= index && (
            <div key={i} hidden={i !== index}>
              <SetWithKey
                count={1}
                model={
                  <>
                    {after?.[i]}
                    {i + 1 < items.length ? (
                      <button type="button" className="action" onClick={() => go(i + 1)}>
                        Next · {i + 2}/{items.length}
                      </button>
                    ) : (
                      model
                    )}
                  </>
                }
              >
                {item}
              </SetWithKey>
            </div>
          ),
      )}
      {index > 0 && (
        <button type="button" onClick={() => go(index - 1)}>
          Back
        </button>
      )}
    </div>
  );
}

export function Match({ signs = false }: { signs?: boolean }) {
  const questions = signs ? ['The bread shelf.', 'The shop entrance.', 'The juice shelf.'] : [c.photoRoman.uk, c.cat.uk, c.photoOlena.uk];
  const options = [c.one, c.two, c.three].map((clip) => word(clip));
  const order = [2, 0, 1];
  const photos: Scene[] = signs ? ['shop', 'juice', 'bread'] : ['cat', 'Olena', 'Roman'];
  const labels = signs ? [c.shop, c.juice, c.bread] : [c.kitten, c.olena, c.roman];
  return (
    <div className="beside reference">
      <ol className="gallery">
        {photos.map((scene, i) => (
          <li key={scene}>
            {signs ? (
              <div className="shop-sign" lang="uk">
                {labels[i].uk.toUpperCase().replace(/[.\u0301]/g, '')}
              </div>
            ) : (
              <Photo scene={scene} />
            )}
          </li>
        ))}
      </ol>
      <SetWithKey
        count={3}
        model={
          <>
            {signs && (
              <div className="strip">
                {photos.map((scene, i) => (
                  <Photo key={scene} scene={scene}>
                    {tap(labels[i], labels[i].uk.toUpperCase())}
                  </Photo>
                ))}
              </div>
            )}
            <ol className="key">
              {order.map((i) => (
                <li key={i}>
                  {tap([c.one, c.two, c.three][i], ['Оди́н.', 'Два.', 'Три.'][i])}{' '}
                  {tap(labels[i], signs ? labels[i].uk.toUpperCase() : labels[i].uk)}
                </li>
              ))}
            </ol>
            {signs ? <Drill lines={[c.bread, c.shop, c.juice]} /> : <Reader lines={[c.numbers, c.photoRoman, c.cat, c.photoOlena]} show />}
          </>
        }
      >
        <div>
          {questions.map((q, i) => (
            <Question key={i} number={i + 1} prompt={<span lang={signs ? 'en' : 'uk'}>{q}</span>} options={options} answer={order[i]} />
          ))}
        </div>
      </SetWithKey>
    </div>
  );
}

export function ReadTalks({ scenes, children }: { scenes: [Scene, Talk][]; children: ReactNode }) {
  const [checked, check] = useState(false);
  return (
    <>
      <ol className="scenes">
        {scenes.map(([scene, talk]) => (
          <li key={scene} className="reference">
            <Photo scene={scene} />
            {checked ? (
              <Conversation {...talk} />
            ) : (
              <div className="dialogue">
                {talk.lines.map(({ speaker, line }) => (
                  <div key={line.id} className="turn">
                    {speaker.portrait}
                    <div lang="uk">
                      <small>{speaker.label.uk}</small>
                      {line.uk}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </li>
        ))}
      </ol>
      <button type="button" className="action" aria-expanded={checked} onClick={() => check(!checked)}>
        {checked ? 'Read again' : 'Check my reading'}
      </button>
      {checked && children}
    </>
  );
}

export function ByEar({ exchange, prompt }: { exchange: Exchange; prompt: string }) {
  const [heard, set] = useState(false);
  return (
    <div className="speak-pause">
      <Turn exchange={exchange} hidden onPress={() => set(false)} onEnd={() => set(true)} />
      <div className="pause" data-ready={heard}>
        <span className="mic">🎙️</span> {prompt}
      </div>
    </div>
  );
}

export function WhatYouHear() {
  const options = [
    [c.side, c.peak],
    [c.goat, c.braid],
    [c.hunger, c.cold],
    [c.there, c.give],
    [c.cold, c.hunger],
    [c.braid, c.goat],
    [c.give, c.there],
    [c.peak, c.side],
  ];
  const keys = [1, 0, 1, 1, 1, 0, 1, 1];
  return (
    <Series
      items={options.map((pair, i) => (
        <Question
          key={i}
          number={i + 1}
          heard={read(pair[keys[i]])}
          options={pair.map((clip) => word(clip))}
          answer={keys[i]}
          focus={word(pair[keys[i]]).uk}
          explanation={'ПЗХДГСТБ'[i]}
        />
      ))}
    />
  );
}

export function Replies({ extra = false }: { extra?: boolean }) {
  const questions: [Clip, Clip[], number][] = extra
    ? [
        [c.whereMarta, [c.sheHere, c.sheThere], 0],
        [c.whereRoman, [c.heHere, c.heThere], 1],
        [c.whereOleh, [c.heThere, c.heHere], 1],
        [c.whereBread, [c.breadHere, c.breadThere], 1],
        [c.whereJuice, [c.juiceHere, c.juiceThere], 0],
        [c.askPair, [c.yesPair, c.noPair], 0],
        [c.askLunch, [c.yesLunch, c.noLunch], 1],
      ]
    : [
        [c.how, [c.nameMarta, c.fine, c.iHere], 1],
        [c.askFriend, [c.iOleh, c.fine, c.heThere], 0],
        [c.whereYou, [c.thisFriend, c.iHere, c.thisBread], 1],
        [c.who, [c.thisAndrii, c.fine, c.yesHere], 0],
        [c.whereShop, [c.thisShop, c.shopThere, c.thisJuice], 1],
        [c.whereOlena, [c.heHere, c.iAndrii, c.sheThere], 2],
      ];
  const answers = [c.viewMarta, c.viewRoman, c.viewOleh, c.viewBread, c.viewJuice, c.viewPair, c.viewLunch];
  return (
    <Series
      items={questions.map(([question, options, key], i) => (
        <Question key={question.id} number={i + 1} prompt={<span lang="uk">{question.uk}</span>} options={options} answer={key} />
      ))}
      after={questions.map(([q, options, key], i) =>
        extra ? <Reader key={q.id} lines={[answers[i]]} show /> : <Drill key={q.id} lines={[q, options[key]]} />,
      )}
    />
  );
}

export function JoinWords() {
  const full = [c.pair, c.contrast, c.bothFriends, c.instead, c.hereLunch, c.apart];
  return (
    <Series
      items={full.map((line, i) => (
        <Question
          key={line.id}
          number={i + 1}
          prompt={<span lang="uk">{line.uk.replace(/ (і|а) /, ' … ')}</span>}
          options={[word(c.and), word(c.but)]}
          answer={i % 2}
        />
      ))}
      after={full.map((line) => (
        <Reader key={line.id} lines={[line]} show />
      ))}
    />
  );
}

export function Farewells() {
  const clips = [talks.leave, talks.arrive, talks.welcome, talks.thanks, talks.bye];
  return (
    <Series
      items={clips.map((t, i) => (
        <div key={t.take.id}>
          <div className="row">
            {t.lines.map(({ speaker, line }) => (
              <Fragment key={line.id}>{speaker.portrait}</Fragment>
            ))}
            <Play clip={t.take} hidden styleName="listen" label="Play the conversation" />
          </div>
          <Question number={i + 1} options={['→ 🚪 Meeting', '🚪 → 👋 Parting']} answer={[1, 0, 0, 1, 1][i]} />
        </div>
      ))}
      after={clips.map((t) => (
        <Conversation key={t.take.id} {...t} />
      ))}
    />
  );
}

export function Stress({ children }: { children: ReactNode }) {
  const list = [c.shop, c.fine, c.friends, c.letter, c.good, c.andrii, c.how];
  const [index, go] = useState(0);
  const [picked, pick] = useState<number>();
  const clip = list[index];
  const text = (index < 5 ? clip.uk.toLowerCase() : clip.uk).replace(/[.!]/g, '');
  const answer = text.indexOf('\u0301') - 1;
  const [shown, show] = useState(false);
  const done = picked === answer || shown;
  const last = index === list.length - 1;
  return (
    <div className="question" key={index}>
      <div className="row">
        {index + 1}. <Turn hidden exchange={read(clip)} />
        <span className="stress" lang="uk">
          {[...text.replace('\u0301', '')].map((letter, i) =>
            i > text.indexOf(' ') && /[аеєиіїоуюя]/i.test(letter) ? (
              <button
                type="button"
                key={i}
                aria-pressed={i === picked}
                data-result={done && i === answer ? 'right' : i === picked ? 'wrong' : ''}
                disabled={done}
                onClick={() => {
                  if (picked !== undefined) show(true);
                  pick(i);
                }}
              >
                {letter}
              </button>
            ) : (
              letter
            ),
          )}
        </span>
      </div>
      {last && (
        <p>
          — choose a vowel in <b lang="uk">справи</b>
        </p>
      )}
      {picked !== undefined && !done && (
        <div className="feedback" role="status">
          Try again{' '}
          <button type="button" onClick={() => show(true)}>
            Show the answer
          </button>
        </div>
      )}
      {done && (
        <div role="status" className="feedback">
          <strong>{picked === answer ? '✓ Correct' : 'Try again'}</strong>
          <Line clip={clip} text={text} mark="stress" /> — {text[answer]}
          <button
            type="button"
            onClick={() => {
              pick(undefined);
              show(false);
            }}
          >
            Retry
          </button>
          {last ? (
            children
          ) : (
            <button
              type="button"
              className="action"
              onClick={() => {
                pick(undefined);
                show(false);
                go(index + 1);
              }}
            >
              Next · {index + 2}/7
            </button>
          )}
        </div>
      )}
    </div>
  );
}

export function Describe() {
  const scenes: Scene[] = ['group', 'friend', 'duo', 'lunch', 'ask'];
  const hints = [
    'Identify yourself.',
    'Describe your friend.',
    'Identify the pair as friends.',
    'Name both things.',
    'Point out the shop.',
  ];
  const [i, go] = useState(0);
  const lines = talks.describe.lines;
  return (
    <div className="beside reference" key={i}>
      <Photo scene={scenes[i]} />
      <div>
        <Turn
          exchange={lines[2 * i]}
          help="test"
          reply={
            <>
              <span className="mic">🎙️</span>
              {i + 1}. {hints[i]}
            </>
          }
        />
        <Attempt>
          <Turn exchange={lines[2 * i + 1]} first />
          {i === 1 && (
            <>
              {' '}
              / <Turn exchange={samples['you-good-friend']} />
            </>
          )}
          {i === 4 && <Conversation {...talks.describe} />}
        </Attempt>
        <div className="row">
          {i > 0 && (
            <button type="button" onClick={() => go(i - 1)}>
              Back
            </button>
          )}
          {i < 4 && (
            <button type="button" className="action" onClick={() => go(i + 1)}>
              Next · {i + 2}/5
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

export function RolePlay({ final = false, children }: { final?: boolean; children: ReactNode }) {
  const [i, go] = useState(0);
  const steps: [string, Scene, Exchange | undefined, string][] = final
    ? [
        ['1. At registration', 'event', talks.event.lines[0], '1. Return the greeting.'],
        ['1. At registration', 'event', talks.event.lines[2], '2. Give your name.'],
        ['1. At registration', 'event', talks.event.lines[4], ''],
        ['2. The next day', 'again', talks['next-day'].lines[0], "3. Say you're fine."],
        ['3. After the workshop', 'after', undefined, '4. Ask where the shop is.'],
        ['3. After the workshop', 'after', talks.after.lines[1], '5. Thank the organiser and say goodbye.'],
        ['3. After the workshop', 'after', talks.after.lines[3], ''],
      ]
    : [
        ['1. At registration', 'register', talks.register.lines[0], 'Return the greeting.'],
        ['1. At registration', 'register', talks.register.lines[2], 'Give your name.'],
        [
          '2. At the workshop table',
          'participant',
          talks.participant.lines[0],
          'Greet her, introduce yourself using я, and ask her name informally.',
        ],
        ['2. At the workshop table', 'participant', talks.participant.lines[2], ''],
      ];
  const [title, scene, exchange, hint] = steps[i];
  return (
    <div key={i}>
      <Subheading>{title}</Subheading>
      <div className="beside reference">
        <Photo scene={scene} />
        <div>
          {final && i === 4 && <p>You need some bread and juice. Ask before you leave.</p>}
          {final && exchange && <Badge person={exchange.speaker} first={i === 0} />}
          {!final && exchange ? (
            <Turn
              exchange={exchange}
              first={i === 2}
              help="test"
              reply={
                hint && (
                  <>
                    <span className="mic">🎙️</span> {hint}
                  </>
                )
              }
            />
          ) : exchange ? (
            hint ? (
              <ByEar exchange={exchange} prompt={hint} />
            ) : (
              <Turn exchange={exchange} hidden />
            )
          ) : (
            <div className="pause" data-ready="true">
              <span className="mic">🎙️</span>
              {hint}
            </div>
          )}
          <div className="row">
            {i > 0 && (
              <button type="button" onClick={() => go(i - 1)}>
                Back
              </button>
            )}
            {i < steps.length - 1 && (
              <button type="button" className="action" onClick={() => go(i + 1)}>
                Next
              </button>
            )}
          </div>
        </div>
      </div>
      {i === steps.length - 1 && <Attempt>{children}</Attempt>}
    </div>
  );
}

// A modal keeps previously worked examples out of sight and out of keyboard
// navigation. The same buttons and handwriting pads work inside the panel.
export function PracticePanel({ title, children }: { title: string; children: ReactNode }) {
  const panel = useRef<HTMLDialogElement>(null);
  return (
    <>
      <button className="action" type="button" onClick={() => panel.current?.showModal()}>
        {title}
      </button>
      <dialog ref={panel} aria-label={title}>
        <div className="row">
          <b>{title}</b>
          <button type="button" onClick={() => panel.current?.close()}>
            Close
          </button>
        </div>
        {children}
      </dialog>
    </>
  );
}
