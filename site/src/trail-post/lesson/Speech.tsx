import { createContext, Fragment, useContext, useEffect, useId, useMemo, useRef, useState, type ReactNode } from 'react';

export interface Clip {
  id: string;
  uk: string;
  en: string;
  /** Resolve a word whose meaning or reading depends on this phrase. */
  readings?: Record<string, Clip>;
}

export interface Speaker {
  label: Clip;
  portrait: ReactNode;
}

export interface Exchange {
  speaker: Speaker;
  line: Clip;
  /** Seconds from the start of the uncut recording. */
  start?: number;
}

export type AudioFiles = Record<string, string>;
type Playing = { button: string; turn?: string };
interface Player {
  files: AudioFiles;
  playing?: Playing;
  error?: string;
  play: (button: string, url: string, options: Playback) => void;
  words: Map<string, Clip>;
}

interface Playback {
  turn?: string;
  cues?: Exchange[];
  onEnd?: () => void;
}

const Sound = createContext<Player | null>(null);
const useSound = () => {
  const value = useContext(Sound);
  if (!value) throw new Error('Speech needs a lesson player');
  return value;
};
const plain = (s: string) => s.toLowerCase().replace(/[^\p{Script=Cyrillic}]/gu, '');

/** Embedded recordings work from file: URLs. A new play always retires the preceding take. */
export function Speech({ files, words, children }: { files: AudioFiles; words: Clip[]; children: ReactNode }) {
  const audio = useRef<HTMLAudioElement | null>(null);
  const [playing, setPlaying] = useState<Playing>();
  const [error, setError] = useState<string>();
  const vocabulary = useMemo(() => new Map(words.map(w => [plain(w.uk), w])), [words]);
  useEffect(() => () => {
    audio.current?.pause();
    audio.current = null;
  }, []);
  const play: Player['play'] = (button, url, { turn, cues, onEnd }) => {
    audio.current?.pause();
    audio.current = null;
    setError(undefined);
    setPlaying(undefined);
    if (playing?.button === button) return;
    const take = new Audio(url);
    audio.current = take;
    const update = () => {
      if (audio.current !== take) return;
      const active = cues?.findLast(line => line.start !== undefined && line.start <= take.currentTime);
      const current = active ? turn + active.line.id : turn;
      setPlaying(prev => prev?.button === button && prev.turn === current ? prev : { button, turn: current });
    };
    const finish = (failed: boolean) => {
      if (audio.current !== take) return;
      audio.current = null;
      setPlaying(undefined);
      if (failed) setError(button);
      else onEnd?.();
    };
    take.onplaying = update;
    if (cues) take.ontimeupdate = update;
    take.onended = () => finish(false);
    take.onerror = () => finish(true);
    void take.play().catch(() => finish(true));
  };
  return <Sound value={{ files, playing, error, play, words: vocabulary }}>{children}</Sound>;
}

interface PlayProps extends Playback {
  clip: Clip;
  children?: ReactNode;
  label?: string;
  styleName?: string;
  onPress?: () => void;
}

export function Play({ clip, children, label, onPress, styleName = '', ...options }: PlayProps) {
  const { files, playing, play, error } = useSound();
  const id = useId();
  const url = files[clip.id];
  const active = playing?.button === id;
  return <button type="button" className={`sound ${styleName}`} aria-pressed={active} disabled={!url && !onPress}
    aria-label={label} onClick={() => { onPress?.(); if (url) play(id, url, options); }}>
    {children ?? <span aria-hidden="true">{active ? '■' : '▶'}</span>}
    {error === id && <small role="alert">Couldn’t play. Try again.</small>}
  </button>;
}

/** First presentation, later encounter, familiar expression, or an unanswered listening option. */
export type Help = 'first' | 'repeat' | 'known' | 'test';

function Meaning({ text }: { text: string }) {
  const [nameHint, setName] = useState('');
  const { words } = useSound();
  return <small aria-live="polite">{text.split(/([\p{Script=Cyrillic}\u0301]+)/gu).map((part, i) => {
    const name = words.get(plain(part));
    return name ? <Play key={i} clip={name} styleName="name" onPress={() => setName(name.en)}><span lang="uk">{part}</span></Play> : part;
  })}{nameHint && ` (${nameHint})`}</small>;
}

export function Line({ clip, text = clip.uk, mark, turn, help = 'first', focus, portrait = false }:
  { clip: Clip; text?: string; mark?: string; turn?: string; help?: Help; focus?: string; portrait?: boolean }) {
  const { words } = useSound();
  const [hint, show] = useState('');
  const parts = text.split(/\s+/);
  const single = parts.length === 1;
  const meaning = help === 'test' ? '' : hint || (help === 'first' ? clip.en : '');
  if (help === 'known' && !single && !hint) {
    return <Play clip={clip} styleName="word fixed" turn={turn} onPress={() => show(clip.en)}><span lang="uk">{text}</span></Play>;
  }
  return <span className="line">
    <span className="phrase">
      {(!portrait && help !== 'known') &&
        <Play clip={clip} turn={turn} styleName="listen" label={`Play ${text}`} onPress={() => show(clip.en)} />}
      {parts.map((part, i) => {
        if (!plain(part)) return <span key={i}>{part}</span>;
        const word = single ? clip : clip.readings?.[plain(part)] ?? words.get(plain(part));
        if (!word) throw new Error(`No word recording for ${part}`);
        const highlighted = focus && plain(part) === plain(focus);
        return <Fragment key={i}>{i > 0 && ' '}
          <Play clip={word} label={part} turn={single ? turn : undefined} styleName={highlighted ? 'word focus' : 'word'} onPress={() => show(word.en)}>
            <span lang="uk">{mark ? part.split(/(?=\p{Script=Cyrillic})/u).map((bit, j) =>
              mark.includes(plain(bit)) ? <mark key={j}>{bit}</mark> : bit) : part}</span>
          </Play>
        </Fragment>;
      })}
    </span>
    {meaning && <Meaning text={meaning} />}
  </span>;
}

export function Badge({ person, first = false }: { person: Speaker; first?: boolean }) {
  const [shown, show] = useState(false);
  return <Play clip={person.label} styleName="badge" onPress={() => show(true)}>
    {person.portrait}
    <span><b lang="uk">{person.label.uk}</b>{(first || shown) && <small>{person.label.en}</small>}</span>
  </Play>;
}

interface TurnProps {
  exchange: Exchange;
  first?: boolean;
  help?: Help;
  pause?: boolean;
  continuation?: boolean;
  listenLabel?: string;
  focus?: string;
  scope?: string;
  hidden?: boolean;
  onEnd?: () => void;
  children?: ReactNode;
}

export function Turn({ exchange, hidden, first, help = 'first', pause, continuation, listenLabel, focus, scope, onEnd, children }: TurnProps) {
  const [translated, translate] = useState(false);
  const [named, name] = useState(false);
  const { playing } = useSound();
  const { speaker, line } = exchange;
  const id = useId();
  const turn = scope ? scope + line.id : id;
  const voice = hidden ? listenLabel ?? 'Play the prompt' : `Play ${line.uk}`;
  return <div className="turn" data-speaking={playing?.turn === turn}>
    <Play clip={line} turn={turn} onEnd={onEnd} label={voice} styleName="face"
      onPress={hidden ? undefined : () => translate(true)}>
      {speaker.portrait}<span aria-hidden="true" className="triangle">▶</span>
      {hidden && <span>{listenLabel ?? 'Listen'}</span>}
    </Play>
    {!hidden && <div>
      {!continuation && <Play clip={speaker.label} styleName="who" onPress={() => name(true)}>
        <span lang="uk">{speaker.label.uk}</span>{(first || named) && ' · ' + speaker.label.en}
      </Play>}
      {children ?? <Line clip={line} turn={turn} help={translated ? 'first' : help} portrait focus={focus} />}
      {pause && <small className="pause">Your turn</small>}
    </div>}
  </div>;
}

interface ConversationProps {
  take: Clip;
  lines: Exchange[];
  introduce?: Speaker[];
  show?: number[];
  split?: { index: number; first: Clip; second: Clip };
}

export function Conversation({ take, lines, introduce = [], show = [], split }: ConversationProps) {
  const scope = useId();
  return <div className="dialogue">
    <Play clip={take} cues={lines} turn={scope} styleName="action">▶ Play the conversation</Play>
    {lines.map((item, i) => <Turn key={item.line.id} exchange={item} scope={scope}
      help={show.includes(i) ? 'first' : 'repeat'} continuation={lines[i - 1]?.speaker === item.speaker}
      first={introduce.includes(item.speaker) && lines.find(other => other.speaker === item.speaker) === item}>
      {split?.index === i ? <span>
        <Line clip={split.first} turn={scope + item.line.id} help="repeat" />{' '}
        <Line clip={split.second} turn={scope + item.line.id} />
      </span> : undefined}
    </Turn>)}
  </div>;
}

/** The learner advances at their own pace, so a long answer cannot be cut off. */
export function Speaking({ prompts, learner, gaps }: { prompts: Exchange[]; learner: Speaker; gaps: string[] }) {
  const [active, setActive] = useState(prompts.length ? -1 : 0);
  return <div>{gaps.map((gap, i) => <div key={i} className="speak-pause">
    {prompts[i] && <Turn exchange={prompts[i]} hidden onEnd={() => setActive(i)} />}
    <div className="pause" data-ready={active === i}><Badge person={learner} /> {gap}</div>
  </div>)}</div>;
}

const icons = { listen: '🎧', repeat: '🔁', read: '📖', write: '✍️' };
type Action = keyof typeof icons;
export function directions(commands: Record<Action, Clip>) {
  function Cue({ action, heading = false }: { action: Action; heading?: boolean }) {
    const cue = commands[action];
    return <span className="cue">{icons[action]} <Line clip={cue} text={heading ? cue.uk.slice(0, -1) : cue.uk} help="known" /></span>;
  }
  const Repeat = () => <div className="row"><Cue action="listen" /><Cue action="repeat" /></div>;
  function Command({ action }: { action: Action }) {
    return <div className="cue">{icons[action]} <Line clip={commands[action]} help="known" /> — <small>{commands[action].en}</small></div>;
  }
  return { Cue, Repeat, Command };
}
