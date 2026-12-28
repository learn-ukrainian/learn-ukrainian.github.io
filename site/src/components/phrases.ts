import type { ItemSound } from './SayWord';

/**
 * Finds the Ukrainian phrases of a text and the recording of each one. The page and the writers' report
 * (scripts/a1_course/aloud.py) both use it, so the report never promises a button that the page does not have.
 *
 * - A phrase is a word on its own or a whole sentence. Several sentences in a row are one phrase if one recording says
 *   them all. A sentence is never put together from recordings of its words.
 * - A recording fits when it has exactly the same words. Capital letters, the kind of apostrophe and every mark except
 *   the question mark do not count. A missing stress mark does not count either; two different stresses are two words.
 * - Of several recordings with the same words, the one with the same final mark is taken, else the first in the list.
 * - A letter by itself and a word taken apart into letters or syllables are not phrases, nor is a sentence with a gap to fill.
 * - “Мене́ зва́ти …” is a phrase if a recording ends with “…” too. Without one, the “…” is a gap like any other.
 */
export interface Phrase { start: number; end: number; text: string; sound?: ItemSound }
/** What stands directly before or after a text and belongs to its sentence. */
export interface Touch { before?: 'word' | 'gap'; after?: 'word' | 'gap' }
export interface Piece { text: string; sound?: ItemSound }

const LETTER = '\\p{Script=Cyrillic}';
/** A whole word, or a part of one beside a gap (“тр___”). An ending such as “-ти” is no word. */
const WORD = `(?<![\\p{L}\\p{M}-])${LETTER}(?:[${LETTER}\\u0301'’ʼ-]*[${LETTER}\\u0301])?(?![\\p{L}\\p{M}-])`;
/** A gap to fill: “___”, or “…” in the place of a word. */
const GAP = '_{2,}|(?<=^|[\\s“«(])…';
const UNIT = `(?:${WORD}|${GAP})+`;
/** Only spaces, commas, dashes and the points between syllables hold the words of a sentence together. */
const SENTENCE = new RegExp(`${UNIT}(?:[\\s,–—·-]+${UNIT})*[?!.…]*`, 'gu');
/** What holds the words of a sentence together, and nothing else. */
const HOLDS = /^[\s,–—·-]*$/;
/** A sentence with a gap inside, or a word in syllables (“во · да́”), is not a phrase that anyone says. */
const NOT_WHOLE = /_{2}|(?:^|\s)…(?![?!.…]*$)|·/;
/** “Це …” with nothing after it is either a gap to fill or a phrase that the speaker leaves open. */
const LEFT_OPEN = /\s…[?!.…]*$/;
/** The question mark of “Which word comes after кафе́?” belongs to the English question. */
const ASKED_IN_ENGLISH = /(?:^|[.!?:…]\s+)(?:which|what|where|who|when|why|how|is|are|do|does|did|can|could|will|would)\b[^.!?…]*[A-Za-z,]\s+$/i;
/** The answer to such a question can be heard in the word it asks about. */
const ABOUT_THE_SOUND = /\b(?:stress(?:ed)?|syllables?|vowels?|consonants?|sounds?|letters?|hear)\b/i;
const LETTER_AFTER_COMMA = new RegExp(`,\\s+${LETTER}$`, 'u');
const ENDS_IN_WORD = new RegExp(`[${LETTER}\\u0301]\\s*$`, 'u');
const STARTS_WITH_WORD = new RegExp(`^\\s*${LETTER}`, 'u');

const bare = (text: string) => text.replaceAll('\u0301', '');

/** The words of a text in small letters, with “?” where it asks. */
function wordsOf(text: string): string[] {
  const found = text.toLowerCase().replace(/['ʼ]/g, '’').match(/\p{L}(?:[\p{L}\u0301’-]*[\p{L}\u0301])?|\d+|\?[\s?!.…]*/gu) ?? [];
  return found.map((word) => (word.startsWith('?') ? '?' : word));
}

export function sameWords(one: string, other: string): boolean {
  const [mine, theirs] = [wordsOf(one), wordsOf(other)];
  return mine.length === theirs.length && mine.every((word, index) => {
    const twin = theirs[index];
    return word === twin || (bare(word) === bare(twin) && (bare(word) === word || bare(twin) === twin));
  });
}

const isPhrase = (text: string) => wordsOf(text).some((word) => bare(word).length > 1);
const finalMark = (text: string) => /[!…]*$/.exec(text.trim())![0];

export function recordingOf(text: string, sounds: ItemSound[]): ItemSound | undefined {
  if (!isPhrase(text)) return undefined;
  const fits = sounds.filter((sound) => sameWords(text, sound.text));
  return fits.find((sound) => finalMark(sound.text) === finalMark(text)) ?? fits[0];
}

export function findPhrases(text: string, sounds: ItemSound[], touch: Touch = {}): Phrase[] {
  const sentences = [...text.matchAll(SENTENCE)].map((match) => {
    const start = match.index;
    let own = match[0];
    if (own.endsWith('?') && !/\s/.test(own) && ASKED_IN_ENGLISH.test(text.slice(0, start))) own = own.replace(/[?!.…]+$/, '');
    // “In Оле́на, Л comes before the vowel”: the letter is not part of the name.
    own = own.replace(LETTER_AFTER_COMMA, '');
    return { start, end: start + own.length };
  });
  const soundOf = (phrase: string) => {
    const sound = recordingOf(phrase, sounds);
    return LEFT_OPEN.test(phrase) && !/…[?!.…]*$/.test(sound?.text ?? '') ? undefined : sound;
  };
  const found: Phrase[] = [];
  for (let first = 0; first < sentences.length;) {
    const { start } = sentences[first];
    /** What a phrase that ends with this sentence goes on with: nothing, if it is whole. */
    const goesOn = (last: number) => {
      const { end } = sentences[last];
      const phrase = text.slice(start, end);
      if (NOT_WHOLE.test(phrase) || (LEFT_OPEN.test(phrase) && !soundOf(phrase))) return 'gap';
      return (HOLDS.test(text.slice(0, start)) && touch.before)
        || (HOLDS.test(text.slice(end)) && !/[?!.…]$/.test(phrase) && touch.after) || undefined;
    };
    let last = first;
    while (last + 1 < sentences.length && /^[\s–—-]+$/.test(text.slice(sentences[last].end, sentences[last + 1].start))) last += 1;
    let sound: ItemSound | undefined;
    // The longest run of whole sentences that one recording says.
    for (; ; last -= 1) {
      sound = goesOn(last) ? undefined : soundOf(text.slice(start, sentences[last].end));
      if (sound || last === first) break;
    }
    const { end } = sentences[last];
    if (isPhrase(text.slice(start, end)) && goesOn(last) !== 'gap') found.push({ start, end, text: text.slice(start, end), sound });
    first = last + 1;
  }
  return found;
}

/** The text cut into what stays print and what becomes a button. */
export function cutAloud(text: string, sounds: ItemSound[], touch?: Touch): Piece[] {
  const pieces: Piece[] = [];
  let at = 0;
  for (const { start, end, text: phrase, sound } of findPhrases(text, sounds, touch)) {
    if (!sound) continue;
    if (start > at) pieces.push({ text: text.slice(at, start) });
    pieces.push({ text: phrase, sound });
    at = end;
  }
  if (at < text.length) pieces.push({ text: text.slice(at) });
  return pieces;
}

/** For the parts of one line, such as plain and bold print: which of them stand inside a sentence that goes on. */
export function touching(parts: string[]): Touch[] {
  const joins = parts.slice(1).map((part, index) => (
    ENDS_IN_WORD.test(parts[index]) && STARTS_WITH_WORD.test(part) ? 'word' as const : undefined
  ));
  return parts.map((_, index) => ({ before: joins[index - 1], after: joins[index] }));
}

/** The parts of a text with `**bold**` print, as `parseMarkdown` prints them. */
export const boldParts = (text: string) => text.split(/(\*\*[^*]+\*\*)/g).filter(Boolean)
  .map((part) => (part.startsWith('**') && part.endsWith('**') ? { text: part.slice(2, -2), bold: true } : { text: part, bold: false }));

/** The same parts, each with what stands beside it. `touch` is what stands beside the whole text, such as a gap. */
export function printedParts(text: string, touch: Touch = {}) {
  const parts = boldParts(text);
  const joins = touching(parts.map((part) => part.text));
  const first = parts.findIndex((part) => !HOLDS.test(part.text));
  const last = parts.findLastIndex((part) => !HOLDS.test(part.text));
  return parts.map((part, at) => ({
    ...part,
    touch: { before: at === first ? touch.before : joins[at].before, after: at === last ? touch.after : joins[at].after },
  }));
}

/** True when a button would tell the learner the answer: the phrase is one of the choices, or the question asks for its sound. */
export const givesAway = (phrase: string, choices: string[], question = '') =>
  ABOUT_THE_SOUND.test(question) || choices.some((choice) => sameWords(choice, phrase));
