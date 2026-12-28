import { createContext, useContext, type ComponentType, type ReactNode } from 'react';
import { boldParts, cutAloud, findPhrases, givesAway, recordingOf, touching, type Touch } from './phrases';
import SayWord, { AnswerSound, type ItemSound } from './SayWord';
import { parseMarkdown, ukrainianLang } from './utils';

/**
 * The recordings for the texts of an exercise, in a lesson that gives every recorded word its button
 * (`everyWordAloud`). Without them everything here prints exactly what the exercise printed before.
 */
const Recordings = createContext<ItemSound[] | undefined>(undefined);

/** The recordings for the texts of this exercise, or nothing in a lesson without the switch. */
export const useRecordings = () => useContext(Recordings);

/** Gives an exercise the property `aloud`: the recordings of the lesson that its texts can use. */
export function withRecordings<Props extends object>(Exercise: ComponentType<Props>) {
  return function WithRecordings({ aloud, ...props }: Props & { aloud?: ItemSound[] }) {
    return <Recordings value={aloud}><Exercise {...(props as unknown as Props)} /></Recordings>;
  };
}

interface SpokenProps {
  /**
   * @schemaDescription A text of an exercise.
   * @ukrainianText true
   */
  text: string;
  /**
   * @schemaDescription Set when the text has `**bold**` print.
   * @ukrainianText false
   */
  marks?: boolean;
  /**
   * @schemaDescription What stands directly beside the text, such as the gap of a sentence.
   * @ukrainianText false
   */
  touch?: Touch;
  /**
   * @schemaDescription The answers to choose from. Before the learner has answered, none of them can be heard in this text.
   * @ukrainianText true
   */
  choices?: string[];
  /**
   * @schemaDescription Whether the learner has answered. Leave it out for an instruction, which stays the same.
   * @ukrainianText false
   */
  answered?: boolean;
  /**
   * @schemaDescription Every phrase waits for the answer, for example when the choices are recordings.
   * @ukrainianText false
   */
  wait?: boolean;
}

/** A text of an exercise in which every recorded phrase is its own play button. */
export function Spoken({ text, marks = false, touch, choices, answered, wait = false }: SpokenProps) {
  const sounds = useRecordings();
  if (!sounds || !text) return <>{marks ? parseMarkdown(text) : text}</>;
  const parts = marks ? boldParts(text) : [{ text, bold: false }];
  const touches = touch ? [touch] : touching(parts.map((part) => part.text));
  const isInstruction = answered === undefined;
  return (
    <>
      {parts.map((part, at) => {
        const pieces = cutAloud(part.text, sounds, touches[at]).map(({ text: words, sound }, index) => {
          if (!sound) return words;
          const early = !answered && (wait || (choices !== undefined && givesAway(words, choices, isInstruction ? '' : text)));
          if (early && isInstruction) return words;
          // A word that waits has the room of its button from the start, so nothing moves when the answer brings it.
          return <SayWord key={`${index}${early}`} inline waiting={early} url={sound.url} text={words} />;
        });
        return part.bold ? <strong key={at} lang={ukrainianLang(part.text)}>{pieces}</strong> : <span key={at}>{pieces}</span>;
      })}
    </>
  );
}

interface ChoiceProps {
  text: string;
  /** All choices of the question. If one has a recording, each gets the same room, so the room tells nothing. */
  among: string[];
  answered: boolean;
  children: ReactNode;
}

/** A choice of an answer with its recording beside it, never inside it, once the learner has answered. */
export function Choice({ text, among, answered, children }: ChoiceProps) {
  const sounds = useRecordings();
  if (!sounds || !among.some((choice) => recordingOf(choice, sounds))) return <>{children}</>;
  const sound = answered ? recordingOf(text, sounds) : undefined;
  return (
    <span data-aloud-choice="">
      {children}
      <span data-aloud-room="">{sound && <SayWord inline url={sound.url} label={text} />}</span>
    </span>
  );
}

/** The recordings after an answer, without a second button for one that the feedback above already has. */
export function FeedbackSound({ sounds, above }: { sounds?: ItemSound | ItemSound[]; above: (string | false | undefined)[] }) {
  const all = useRecordings();
  const shown = all && above.flatMap((text) => (text ? findPhrases(text, all).flatMap(({ sound }) => sound?.url ?? []) : []));
  return <AnswerSound sounds={sounds} shown={shown} />;
}
