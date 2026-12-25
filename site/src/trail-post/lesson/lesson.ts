import type { ComponentProps } from 'react';
import type Anagram from '../../components/Anagram';
import type CountSyllables from '../../components/CountSyllables';
import type DialogueBox from '../../components/DialogueBox';
import type FillIn from '../../components/FillIn';
import type GroupSort from '../../components/GroupSort';
import type Handwriting from '../../components/Handwriting';
import type HandwritingGuide from '../../components/HandwritingGuide';
import type ImageToLetter from '../../components/ImageToLetter';
import type LetterGrid from '../../components/LetterGrid';
import type { MarkTheWordsActivityProps } from '../../components/MarkTheWords';
import type MatchUpAloud from '../../components/MatchUpAloud';
import type OddOneOut from '../../components/OddOneOut';
import type Order from '../../components/Order';
import type Quiz from '../../components/Quiz';
import type { ItemSound } from '../../components/SayWord';
import type StressWords from '../../components/StressWords';
import type { TrueFalseQuestionProps } from '../../components/TrueFalse';
import type TypeWords from '../../components/TypeWords';
import type { UnjumbleQuestionProps } from '../../components/Unjumble';
import type WatchAndRepeat from '../../components/WatchAndRepeat';
import type { A1OrnamentId } from '../art/motifs';

/**
 * What a lesson of the A1 course gives to LessonPage.astro. A new lesson is a folder with this data;
 * it needs no page code. design.md describes how to add one.
 *
 * `Prose` is plain text with four marks: `{key}` is a word that plays its recording, `**і**` is Ukrainian
 * print, `*m*` is an English letter or word spoken about, and `[text](https://…)` is a link.
 */
export type Prose = string;

/** A drawing that stands in the page. Its colours come from `--art-*` in art.css, so it also has a night. */
export interface DrawnScene { svg: string; width: number; height: number; alt: string }
/** A print of 600 × 400 from art/scenes: one file for day, one for night. The browser loads only the one it shows. */
export interface PrintScene { day: { src: string; alt: string }; night: { src: string; alt: string } }
export type LessonScene = DrawnScene | PrintScene;
export interface LessonPicture { src: string; alt: string; caption?: Prose }
export interface LessonWord extends ItemSound {
  en: string;
  /** The letter to show in blue. */
  mark?: string;
  /** Shown in place of the English meaning. */
  place?: string;
  image?: string;
}

type Task<Kind extends string, Props> = { kind: Kind; name: string } & Omit<Props, 'isUkrainian' | 'englishOnly' | 'children'>;
/** One exercise. The page numbers them in order and keeps their directions and answers in English. */
export type LessonExercise =
  | Task<'quiz', ComponentProps<typeof Quiz>>
  | Task<'find', { instruction: string; rows: (MarkTheWordsActivityProps & { instruction: string })[] }>
  | Task<'picture-to-letter', ComponentProps<typeof ImageToLetter>>
  | Task<'handwriting', ComponentProps<typeof Handwriting> & { sounds: ItemSound[] }>
  | Task<'watch', ComponentProps<typeof WatchAndRepeat>>
  | Task<'fill-in', ComponentProps<typeof FillIn>>
  | Task<'syllables', ComponentProps<typeof CountSyllables>>
  | Task<'stress', ComponentProps<typeof StressWords>>
  | Task<'anagram', ComponentProps<typeof Anagram>>
  | Task<'type', ComponentProps<typeof TypeWords>>
  | Task<'match', ComponentProps<typeof MatchUpAloud>>
  | Task<'order', ComponentProps<typeof Order>>
  | Task<'talk', ComponentProps<typeof DialogueBox> & { instruction: string }>
  | Task<'sort', ComponentProps<typeof GroupSort>>
  | Task<'odd-one-out', ComponentProps<typeof OddOneOut> & { sounds: ItemSound[] }>
  | Task<'true-false', { instruction: string; items: (TrueFalseQuestionProps & { image: { src: string; alt: string }; sound: ItemSound })[] }>
  | Task<'unjumble', { instruction: string; items: (UnjumbleQuestionProps & { sound: ItemSound })[] }>;

export type LessonBlock =
  | { p: Prose }
  | { heading: string }
  | { scene: LessonScene }
  | { pictures: LessonPicture[] }
  | { row: ItemSound[] }
  | { words: LessonWord[] }
  | { list: LessonWord[]; columns?: 2 }
  | { letters: string[] }
  /** Rows of short texts: a conversation with its English, or a word beside its syllables. */
  | { table: Prose[][]; head?: string[] }
  | { byHand: { letter: string; image: string }[] }
  | { guide: ComponentProps<typeof HandwritingGuide> }
  | { alphabet: ComponentProps<typeof LetterGrid>['letters'] }
  | { vowels: { letter: string; alone: LessonWord; words: LessonWord[] }[] }
  | { exercise: LessonExercise };

export interface LessonPart { id: string; title: string; blocks: LessonBlock[]; mark?: A1OrnamentId }
export interface Lesson {
  number: number;
  title: string;
  /** What the lesson teaches, under the title. */
  subtitle?: string;
  description: string;
  cover: { scene: LessonScene; lead: Prose; text: Prose[] };
  parts: LessonPart[];
  credits: { title: string; text: Prose[] };
  /** Every recording that `{key}` can name in the text. */
  sounds: Record<string, ItemSound>;
}

export type ProseToken =
  | { type: 'text' | 'uk' | 'em'; text: string }
  | { type: 'sound'; sound: ItemSound }
  | { type: 'link'; text: string; href: string };

// An address may hold a pair of brackets, as many file names on Commons do.
const PROSE_MARK = /(\{[^}]+\}|\*\*[^*]+\*\*|\*[^*]+\*|\[[^\]]+\]\(https:\/\/(?:[^()\s]|\([^()\s]*\))+\))/;

export function parseProse(prose: Prose, sounds: Lesson['sounds'] = {}): ProseToken[] {
  return prose.split(PROSE_MARK).filter(Boolean).map((part): ProseToken => {
    if (part.startsWith('{')) {
      const sound = sounds[part.slice(1, -1)];
      if (!sound) throw new Error(`The lesson text names a recording that does not exist: ${part}`);
      return { type: 'sound', sound };
    }
    if (part.startsWith('**')) return { type: 'uk', text: part.slice(2, -2) };
    if (part.startsWith('*')) return { type: 'em', text: part.slice(1, -1) };
    const link = /^\[([^\]]+)\]\((https:\/\/.+)\)$/.exec(part);
    return link ? { type: 'link', text: link[1], href: link[2] } : { type: 'text', text: part };
  });
}

/** The number of each exercise, counted through the whole lesson. */
export function numberExercises(lesson: Lesson): Map<LessonBlock, number> {
  return new Map(lesson.parts.flatMap(({ blocks }) => blocks).filter((block) => 'exercise' in block).map((block, index) => [block, index + 1]));
}
