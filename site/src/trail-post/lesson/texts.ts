import { findPhrases, printedParts, recordingOf, sameWords, touching, type Touch } from '../../components/phrases';
import type { ItemSound } from '../../components/SayWord';
import { numberExercises, parseProse, type Lesson, type LessonBlock, type LessonExercise } from './lesson';

/** A text of a lesson in which the page puts play buttons. */
interface LessonText {
  /** Where the learner reads it, in the words of the writers' report. */
  place: string;
  text: string;
  touch?: Touch;
  /** The text is one answer or one tile, not a sentence with phrases in it. */
  isOne?: boolean;
  /** It already plays a recording of its own. */
  plays?: boolean;
}

const some = (place: string, ...texts: (string | undefined)[]): LessonText[] => texts.flatMap((text) => (text ? [{ place, text }] : []));
/** A text with `**bold**` print, cut into the same parts as on the page. */
const marked = (place: string, text = '', beside?: Touch): LessonText[] => (
  printedParts(text, beside).map((part) => ({ place, text: part.text, touch: part.touch }))
);
const each = (place: string, texts: string[], sounds?: Record<string, string>): LessonText[] => (
  texts.map((text) => ({ place, text, isOne: true, plays: Boolean(sounds?.[text]) }))
);
const prose = (place: string, text: string, sounds?: Lesson['sounds']): LessonText[] => {
  const tokens = parseProse(text, sounds);
  const touches = touching(tokens.map((token) => (token.type === 'sound' ? token.sound.text : token.text)));
  return tokens.flatMap((token, at) => (token.type === 'sound' || token.type === 'link' ? [] : [{ place, text: token.text, touch: touches[at] }]));
};

/** The texts of an exercise. Titles, letters, and words that are taken apart are not among them. */
function textsOfExercise(task: LessonExercise): LessonText[] {
  const instruction = some('instruction', typeof task.instruction === 'string' ? task.instruction : undefined);
  switch (task.kind) {
    case 'quiz': return [...instruction, ...(task.questions ?? []).flatMap(({ question, options, explanation, optionWhy = [] }) => [
      ...marked('question', question),
      ...each('choice', options.map(({ text }) => text)),
      ...some('explanation', ...(optionWhy.length ? optionWhy : [explanation])),
    ])];
    case 'picture-to-letter': return [...instruction, ...task.items.flatMap(({ question, answer, distractors, note, explanation, optionWhy = [] }) => [
      ...some('question', question),
      ...each('choice', [answer, ...distractors]),
      ...some('explanation', ...optionWhy, note, explanation),
    ])];
    case 'fill-in': return [...instruction, ...task.items.flatMap(({ sentence, options = [], explanation, optionWhy = [], mode }) => {
      const [before, after] = sentence.split(/_{3,}|\[blank\]/);
      return [
        ...(mode === 'orthography' ? [] : [
          ...marked('question', before, { after: 'gap' }), ...marked('question', after, { before: 'gap' }), ...each('choice', options),
        ]),
        ...some('explanation', ...(optionWhy.length ? optionWhy : [explanation])),
      ];
    })];
    case 'handwriting': return [...instruction, ...some('word to copy', task.copy)];
    case 'watch': return [...instruction, ...task.items.flatMap(({ word, note, explanation }) => [
      ...some('word beside a video', word), ...some('explanation', note, explanation),
    ])];
    case 'syllables': return [...instruction, ...some('explanation', ...task.items.map(({ explanation }) => explanation))];
    case 'divide': return [...instruction, ...some('explanation', ...task.items.flatMap(({ hint, explanation }) => [hint, explanation]))];
    case 'anagram': return [...instruction, ...(task.items ?? []).flatMap(({ hint, explanation }) => [
      ...some('hint', hint), ...some('explanation', explanation),
    ])];
    case 'match': return [...instruction, ...each('tile', task.pairs.map(({ left }) => left), task.sounds),
      ...each('tile', task.pairs.map(({ right }) => right), task.whole), ...some('explanation', ...task.pairs.map(({ why }) => why))];
    case 'order': return [...instruction, ...each('tile', task.items, task.sounds), ...some('explanation', task.explanation)];
    case 'talk': return [...instruction, ...(task.exchanges ?? []).map(({ text, audioUrl }) => ({ place: 'line', text, plays: Boolean(audioUrl) }))];
    case 'sort': return [...instruction, ...some('group name', ...Object.keys(task.groups)), ...Object.values(task.groups).flat().flatMap((item) => (
      typeof item === 'string' ? each('tile', [item], task.sounds) : [...each('tile', [item.text], task.sounds), ...some('explanation', item.why)]
    ))];
    case 'error-correction': return [...instruction, ...(task.items ?? []).flatMap(({ sentence, options = [], explanation, optionWhy = [] }) => [
      ...marked('question', sentence),
      ...each('choice', options),
      ...some('explanation', ...(optionWhy.length ? optionWhy : [explanation])),
    ])];
    case 'true-false': return [...instruction, ...task.items.flatMap(({ statement, explanation, optionWhy = [] }) => [
      ...marked('question', statement), ...some('explanation', ...(optionWhy.length ? optionWhy : [explanation])),
    ])];
    case 'unjumble': return [...instruction, ...task.items.flatMap(({ hint, explanation }) => [...some('hint', hint), ...some('explanation', explanation)])];
    case 'find': case 'stress': case 'type': return instruction;
  }
}

function textsOfBlock(block: LessonBlock, sounds: Lesson['sounds']): LessonText[] {
  if ('p' in block) return prose('text', block.p, sounds);
  if ('pictures' in block) return block.pictures.flatMap(({ caption }) => (caption ? prose('caption', caption, sounds) : []));
  if ('words' in block) return block.words.flatMap(({ place, en }) => prose('beside a word', place ?? en));
  if ('list' in block) return block.list.flatMap(({ en }) => prose('beside a word', en));
  if ('table' in block) return block.table.flat().flatMap((cell) => prose('table', cell, sounds));
  if ('guide' in block) return block.guide.letters.flatMap(({ capitalText, smallText, joinText, mistakeText }) => (
    some('handwriting guide', capitalText, smallText, joinText, mistakeText)
  ));
  return 'exercise' in block ? textsOfExercise(block.exercise) : [];
}

/** The phrases of a text, each with its recording if there is one. */
const phrasesOf = ({ text, touch, isOne }: LessonText, recordings: ItemSound[]) => {
  const sound = isOne && recordingOf(text, recordings);
  return sound ? [{ text, sound }] : findPhrases(text, recordings, touch).map((phrase) => (isOne ? { text: phrase.text, sound: undefined } : phrase));
};

/** The recordings that the texts of one block can use. */
export function soundsForBlock(block: LessonBlock, recordings: ItemSound[]): ItemSound[] {
  const used = new Set<ItemSound | undefined>(textsOfBlock(block, {}).flatMap((text) => phrasesOf(text, recordings).map(({ sound }) => sound)));
  const whole = 'exercise' in block && block.exercise.kind === 'match' ? Object.values(block.exercise.whole ?? {}) : [];
  return recordings.filter((sound) => used.has(sound) || whole.includes(sound.url));
}

/**
 * True when not every statement of a true-or-false exercise has a recording. A button that stood there from the start could
 * then tell which statements are true.
 */
export const statementsWait = (task: LessonExercise, recordings: ItemSound[]) => task.kind === 'true-false' && !task.items.every(({ statement }) => {
  const found = marked('question', statement).flatMap((text) => phrasesOf(text, recordings).map(({ sound }) => sound));
  return found.length > 0 && found.every(Boolean);
});

export interface SilentText { lesson: number; section: string; exercise: number | null; place: string; text: string }

/** Every Ukrainian word or phrase of a lesson that no recording says, once for each place where it stands. */
export function silentTexts(lesson: Lesson): SilentText[] {
  const recordings = Object.values(lesson.sounds);
  const numbers = numberExercises(lesson);
  const { cover } = lesson;
  const found = [
    { section: 'cover', exercise: null, texts: [cover.lead, ...cover.text].flatMap((text) => prose('text', text, lesson.sounds)) },
    ...lesson.parts.flatMap(({ id, blocks }) => blocks.map((block) => (
      { section: id, exercise: numbers.get(block) ?? null, texts: textsOfBlock(block, lesson.sounds) }
    ))),
  ];
  return found.flatMap(({ section, exercise, texts }) => {
    const silent = texts.filter(({ plays }) => !plays).flatMap((text) => (
      phrasesOf(text, recordings).filter(({ sound }) => !sound).map((phrase) => ({ place: text.place, text: phrase.text }))
    ));
    return silent
      .filter(({ place, text }, index) => silent.findIndex((other) => other.place === place && sameWords(other.text, text)) === index)
      .map((one) => ({ lesson: lesson.number, section, exercise, ...one }));
  });
}
