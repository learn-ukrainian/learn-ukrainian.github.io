import { createContext, Fragment, useContext, useEffect, useId, useMemo, useRef, useState, type ReactNode } from 'react';

export interface Clip {
  id: string;
  uk: string;
  en: string;
  /** Resolve a word whose meaning or reading depends on this phrase. */
  readings?: Record<string, Clip>;
  /** A drill of separate sounds with a pause between them. Never used for dialogue. */
  drill?: Clip[];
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
type Playing = { button: string; turn?: string; part?: number };
interface Player {
  files: AudioFiles;
  sources?: AudioFiles;
  completed?: string;
  playing?: Playing;
  error?: string;
  video: (button: string) => void;
  play: (button: string, urls: string[], options: Playback) => void;
  words: Map<string, Clip>;
}

interface Playback {
  turn?: string;
  cues?: { start?: number; line: Pick<Clip, 'id'> }[];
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
export function Speech({ files, sources, words, children }: { files: AudioFiles; sources?: AudioFiles; words: Clip[]; children: ReactNode }) {
  const audio = useRef<HTMLAudioElement | null>(null);
  const [completed, setCompleted] = useState<string>();
  const [playing, setPlaying] = useState<Playing>();
  const [error, setError] = useState<string>();
  const vocabulary = useMemo(() => new Map(words.map(w => [plain(w.uk), w])), [words]);
  useEffect(() => () => {
    audio.current?.pause();
    audio.current = null;
  }, []);
  const claim = (button: string) => {
    audio.current?.pause();
    audio.current = null;
    setError(undefined);
    setCompleted(undefined);
    setPlaying(undefined);
    return playing?.button !== button;
  };
  const video = (button: string) => {
    if (claim(button)) setPlaying({ button });
  };
  const play: Player['play'] = (button, urls, { turn, cues, onEnd }) => {
    if (!claim(button)) return;
    let index = 0;
    const take = new Audio(urls[0]);
    audio.current = take;
    let highlighted: string | undefined;
    const update = () => {
      if (audio.current !== take) return;
      const active = cues?.findLast(line => line.start !== undefined && line.start <= take.currentTime);
      const current = active ? turn + active.line.id : turn;
      if (current === undefined || highlighted !== current) {
        highlighted = current;
        setPlaying({ button, turn: current, part: urls.length > 1 ? index : undefined });
      }
    };
    const finish = (failed: boolean) => {
      if (audio.current !== take) return;
      audio.current = null;
      setPlaying(undefined);
      if (failed) setError(button);
      else { setCompleted(turn); onEnd?.(); }
    };
    // timeupdate alone can skip a short syllable. Sample the media clock only
    // while this take owns the player, and re-render only at a change of part.
    const follow = () => {
      if (audio.current !== take) return;
      update();
      if (cues && !take.paused) requestAnimationFrame(follow);
    };
    take.onplaying = follow;
    if (cues) take.ontimeupdate = update;
    const start = () => void take.play().catch(() => finish(true));
    take.onerror = () => finish(true);
    take.onended = () => {
      if (audio.current !== take) return;
      if (++index === urls.length) return finish(false);
      setPlaying({ button, turn });
      // Reuse the element the learner started, including on mobile. A new play
      // or unmount drops ownership, so an old gap cannot restart playback.
      globalThis.setTimeout(() => {
        if (audio.current !== take) return;
        highlighted = undefined;
        take.src = urls[index];
        start();
      }, 300);
    };
    start();
  };
  return <Sound value={{ files, sources, completed, playing, error, play, video, words: vocabulary }}>{children}</Sound>;
}

// Opt-in only. A plain card never contacts the video host until its link is followed.
export function VowelVideo({ videoId, start, end }: { videoId: string; start: number; end: number }) {
  const button = useId();
  const { playing, video } = useSound();
  if (!Number.isInteger(start) || !Number.isInteger(end) || start < 0 || end <= start) {
    throw new Error('The vowel needs a start and end in whole seconds.');
  }
  const open = playing?.button === button;
  return <div className="vowel-video">
    <button type="button" className="action" aria-expanded={open} onClick={() => video(button)}>
      {open ? 'Close video' : 'Play the vowel'}
    </button>
    {open && <iframe title="Anna Ohoiko · Vowel" allow="autoplay; encrypted-media" allowFullScreen
      src={`https://www.youtube-nocookie.com/embed/${videoId}?start=${start}&end=${end}&autoplay=1&playsinline=1`} />}
  </div>;
}

interface PlayProps extends Playback {
  clip: Clip;
  children?: ReactNode;
  label?: string;
  styleName?: string;
  current?: boolean;
  hidden?: boolean;
  onPress?: () => void;
}

export function Play({ clip, children, label, onPress, hidden, current, styleName = '', ...options }: PlayProps) {
  const { files, sources, playing, play, error } = useSound();
  const id = useId();
  const urls = clip.drill?.map(part => files[part.id]) ?? [files[clip.id]];
  const available = urls.length > 0 && urls.every(Boolean);
  const active = playing?.button === id;
  return <button type="button" className={`sound ${styleName}`} aria-pressed={active} aria-current={current} disabled={!available && !onPress}
    data-say={available && !hidden ? sources?.[clip.id] : undefined} data-whole={options.cues ? true : undefined}
    aria-label={label} onClick={() => { onPress?.(); if (available) play(id, urls, options); }}>
    {children ?? <span aria-hidden="true">{active ? '■' : '▶'}</span>}
    {error === id && <small role="alert">Couldn’t play. Try again.</small>}
  </button>;
}

/** Mark the active syllable, word or number without adding a transcript of the recording. */
export function Timed({ clip, parts, label = 'Play the recording' }: {
  clip: Clip; parts: { start: number; content: ReactNode }[]; label?: string;
}) {
  const scope = useId();
  const { playing } = useSound();
  const cues = parts.map(({ start }, i) => ({ start, line: { id: String(i) } }));
  return <div className="row timed">
    <Play clip={clip} cues={cues} turn={scope} styleName="listen" label={label} />
    {parts.map(({ content }, i) =>
      <div key={i} aria-current={playing?.turn === scope + i}>{content}</div>)}
  </div>;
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
  const { words, playing } = useSound();
  const [hint, show] = useState('');
  const parts = text.split(/\s+/);
  const single = parts.length === 1;
  const meaning = help === 'test' ? '' : hint || (help === 'first' ? clip.en : '');
  if (help === 'known' && !single && !hint) {
    return <Play clip={clip} styleName="word fixed" turn={turn} onPress={() => show(clip.en)}><span lang="uk">{text}</span></Play>;
  }
  return <span className="line">
    <span className="phrase">
      {(!portrait && (help !== 'known' || (!single && hint))) &&
        <Play clip={clip} turn={turn} styleName="listen" label={`Play ${text}`} onPress={() => show(clip.en)} />}
      {parts.map((part, i) => {
        if (!plain(part)) return <span key={i}>{part}</span>;
        const word = single ? clip : clip.drill?.[i] ?? clip.readings?.[plain(part)] ?? words.get(plain(part));
        if (!word) throw new Error(`No word recording for ${part}`);
        const highlighted = focus && plain(part) === plain(focus);
        return <Fragment key={i}>{i > 0 && ' '}
          <Play clip={word} label={part} turn={single ? turn : undefined}
            current={clip.drill && playing?.turn === turn && playing?.part === i}
            styleName={highlighted ? 'word focus' : 'word'} onPress={() => show(word.en)}>
            <span lang="uk">{mark ? part.split(/(?=\p{Script=Cyrillic})/u).map((bit, j) =>
              (mark === 'stress' ? bit.includes('\u0301') : mark.includes(plain(bit))) ? <mark key={j}>{bit}</mark> : bit) : part}</span>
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
  reply?: ReactNode;
  continuation?: boolean;
  listenLabel?: string;
  onPress?: () => void;
  focus?: string;
  scope?: string;
  hidden?: boolean;
  onEnd?: () => void;
  children?: ReactNode;
}

export function Turn({ exchange, hidden, first, help = 'first', pause, reply, continuation, listenLabel, onPress, focus, scope, onEnd, children }: TurnProps) {
  const [plays, replay] = useState(0);
  const [named, name] = useState(false);
  const { playing, completed } = useSound();
  const { speaker, line } = exchange;
  const role = speaker.label.uk.replace(/[\s:\u0301\ufe0f]|🎙|🔊/gu, '').toLowerCase();
  const narrator = role === 'диктор' || (role === '' && speaker.label.uk.includes('🔊'));
  const id = useId();
  const turn = scope ? scope + line.id : id;
  const voice = hidden ? listenLabel ?? 'Play the prompt' : `Play ${line.uk}`;
  return <div className="turn" data-speaking={playing?.turn === turn}>
    <Play clip={line} turn={turn} onEnd={onEnd} label={narrator && hidden ? 'Narrator. ' + voice : voice} styleName="face"
      hidden={hidden} onPress={hidden ? onPress : () => { onPress?.(); replay(n => n + 1); }}>
      {speaker.portrait}<span aria-hidden="true" className="triangle">▶</span>
      {hidden && <span>{listenLabel ?? 'Listen'}</span>}
    </Play>
    {!hidden && <div>
      {narrator && <span className="visually-hidden">Narrator</span>}
      {!narrator && !continuation && <Play clip={speaker.label} styleName="who" onPress={() => name(true)}>
        <span lang="uk">{speaker.label.uk}</span>{(first || named) && ' · ' + speaker.label.en}
      </Play>}
      {children ?? <Line key={plays} clip={line} turn={turn} help={plays ? 'first' : help} portrait focus={focus} />}
      {pause && <small className="pause">Your turn</small>}
      {reply && <div className="pause" data-ready={completed === turn}>{reply}</div>}
    </div>}
  </div>;
}

interface ConversationProps {
  take: Clip;
  lines: Exchange[];
  introduce?: Speaker[];
  pause?: boolean;
  show?: number[];
  split?: { index: number; first: Clip; second: Clip };
}

export function Conversation({ take, lines, introduce = [], show = [], pause, split }: ConversationProps) {
  const scope = useId();
  return <div className="dialogue">
    <Play clip={take} cues={lines} turn={scope} styleName="action">▶ Play the conversation</Play>
    {lines.map((item, i) => <Turn key={item.line.id} exchange={item} scope={scope} pause={pause && i === lines.length - 1}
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
export function Speaking({ prompts, learner, gaps, learnerFirst = false, firstGap = '…' }: {
  prompts: Exchange[]; learner: Speaker; gaps: string[]; learnerFirst?: boolean; firstGap?: string;
}) {
  const { completed, playing } = useSound();
  const scope = useId();
  const [first, setFirst] = useState(learnerFirst);
  return <div>
    {learnerFirst && <div className="pause" data-ready={first && !playing}><Badge person={learner} /> {firstGap}</div>}
    {gaps.map((gap, i) => <div key={i} className="speak-pause">
      {prompts[i] && <Turn exchange={prompts[i]} scope={scope + i} hidden onPress={() => setFirst(false)} />}
      <div className="pause" data-ready={completed === scope + i + prompts[i]?.line.id}>
        <Badge person={learner} /> {gap}
      </div>
    </div>)}
  </div>;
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
