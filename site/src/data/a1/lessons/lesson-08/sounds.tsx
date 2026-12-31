import { Fragment, useState } from 'react';
import { Conversation, directions, Line, Play, Turn, type Clip, type Exchange, type Speaker } from '../../../../trail-post/lesson/Speech';
import { Portrait } from '../lesson-01/People';
import { recordings, roles, scenes } from './recordings';

export const paths = Object.fromEntries(Object.entries(recordings).map(([id, [, , file]]) =>
  [id, file ?? `/audio/a1/lesson-08/${id}.mp3`]));
export const readings = {};

const key = (uk: string) => uk.toLowerCase().replace(uk.includes(' ') ? /\.$/ : /[.!]$/, '');
const clips = new Map<string, Clip>();
function sound(id: string): Clip {
  const [uk, en] = recordings[id];
  return { id, uk, en };
}
for (const id of Object.keys(recordings)) {
  if (roles[id] || id.startsWith('conversation-')) continue;
  const clip = sound(id);
  clips.set(key(clip.uk), clip);
}
function lookup(uk: string) {
  return clips.get(key(uk));
}
export function clip(uk: string): Clip {
  const take = lookup(uk);
  if (!take) throw new Error('Missing reading for ' + uk);
  return { ...take, uk };
}

export const vocabulary = [...clips.values()].filter(item => !item.uk.includes(' ') && !item.uk.includes('?'));
export const { Cue, Repeat } = directions({
  listen: clip('Слу́хайте.'), read: clip('Чита́йте.'), repeat: clip('Повто́рюйте.'), write: clip('Пиші́ть.'),
});
export const people: Record<string, Speaker> = {
  Mariia: { label: clip('Марі́я'), portrait: <Portrait person="Daughter" /> },
  Roman: { label: clip('Рома́н'), portrait: <Portrait person="Visitor" /> },
  Narrator: { label: { uk: 'Диктор', id: '', en: 'Narrator' }, portrait: <Portrait person="Narrator" /> },
};

export function exchange(id: string): Exchange {
  return { speaker: people[roles[id] ?? 'Narrator'], line: sound(id) };
}

export function Talk({ scene }: { scene: keyof typeof scenes }) {
  const lines = scenes[scene].map(exchange);
  return <Conversation take={sound('conversation-lesson-08-' + scene)} lines={lines}
    introduce={scene === 'club' ? [people.Roman, people.Mariia] : []} />;
}

// A title is one tap. Once opened, let the learner explore its words, even
// when the author supplied no English gloss for the title as a whole.
function Phrase({ text, take }: { text: string; take?: Clip }) {
  const [open, show] = useState(false);
  if (!open && take) {
    return <Play clip={take} styleName="word fixed" onPress={() => show(true)}>
      <span lang="uk">{text}</span>
    </Play>;
  }
  return <span lang="uk">
    {take && <Play clip={take} styleName="listen" label={'Play ' + text} />}
    {text.split(' ').map((part, i) => {
      const word = lookup(part.replace(/[.:,?!]$/, ''));
      return <Fragment key={i}>{i > 0 && ' '}{word ? <Line clip={word} text={part} help="known" /> : part}</Fragment>;
    })}
  </span>;
}

export function Say({ text }: { text: string }) {
  const take = lookup(text) ?? lookup(text + '!');
  if (!take?.en && text.includes(' ')) return <Phrase text={text} take={take} />;
  return take ? <Line clip={take} text={text} help="known" /> : <span lang="uk">{text}</span>;
}

export function Reader({ lines, pause = false }: { lines: string[]; pause?: boolean }) {
  return <div className="reader">{lines.map((uk, i) =>
    <Turn key={i} exchange={{ speaker: people.Narrator, line: clip(uk) }} help="repeat" pause={pause} />
  )}</div>;
}

export const mic = <span className="mic" aria-label="Your turn">🎙️</span>;
