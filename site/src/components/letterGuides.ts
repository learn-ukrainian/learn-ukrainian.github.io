/**
 * How each joined letter is written. A lesson names its letters: `letterGuides('А', 'М')`. A letter that is taught for
 * the first time gets its entry here, after its form in letterStrokes.ts is compared with a Ukrainian school source.
 */

/** An arrow beside the letter, with its number. Same coordinates as the letter in letterStrokes.ts, before the slant. */
export type Arrow = readonly [d: string, numberX: number, numberY: number];

interface Drawing {
  capital: readonly Arrow[];
  small: readonly Arrow[];
  /** The usual mistake: width and strokes. */
  mistake: readonly [number, ...string[]];
}

export interface LetterGuide {
  /**
   * @schemaDescription The letter as a capital.
   * @ukrainianText true
   */
  capital: string;
  /**
   * @schemaDescription The same letter as a small letter.
   * @ukrainianText true
   */
  small: string;
  /**
   * @schemaDescription How the capital is written: where the pen starts, its strokes in order and its height.
   * @ukrainianText false
   */
  capitalText: string;
  /**
   * @schemaDescription How the small letter is written: where the pen starts, its strokes in order and its height.
   * @ukrainianText false
   */
  smallText: string;
  /**
   * @schemaDescription The letter that follows in the drawing of the join.
   * @ukrainianText true
   */
  next: string;
  /**
   * @schemaDescription How the small letter joins the next one.
   * @ukrainianText false
   */
  joinText: string;
  /**
   * @schemaDescription What goes wrong in the usual mistake, shown beside the right form.
   * @ukrainianText false
   */
  mistakeText: string;
}

const HOOK_UP = 'M-2 57 C1 66 11 67 17 60';

export const LETTER_DRAWINGS: Record<string, Drawing> = {
  А: {
    capital: [[HOOK_UP, -6, 58], ['M40 4 V28', 40, -2], ['M43 37 H50', 13, 40]],
    small: [['M20 31 C12 30 5 36 3 45', 9, 29], ['M31 38 V50', 33, 34]],
    mistake: [38, 'M13 38 C9 41 8 45 8 49 C8 56 11 60 15 60 C20 60 24 51 26 36 V53 C26 58 28 60 31 60 C34 60 36 57 38 53'],
  },
  М: {
    capital: [[HOOK_UP, -6, 58], ['M40 4 V26', 40, -2], ['M37 65 C42 68 47 66 50 60', 43, 76], ['M60 4 V28', 60, -2]],
    small: [['M-3 57 C-1 65 7 66 12 61', -7, 58], ['M20 22 V32', 20, 18], ['M19 65 C23 68 27 66 30 61', 24, 76], ['M36 22 V32', 36, 18]],
    mistake: [56, 'M10 36 V60 V50 C12 42 16 36 21 36 C25 36 26 39 26 43 V60 V50 C28 42 32 36 37 36 C41 36 42 39 42 43 V53 C42 58 44 60 47 60 C51 60 53 57 56 53'],
  },
  Т: {
    capital: [['M24 13 V32', 21, 2], ['M37 13 V32', 34, 2], ['M50 13 V32', 47, 2], ['M0 20 C-3 9 1 3 10 2', 1, 29]],
    small: [['M5 38 V52', 1, 46], ['M14 32 C17 27 23 27 27 33', 13, 29], ['M30 32 C33 27 39 27 43 33', 30, 28]],
    mistake: [40, 'M10 36 V60 V50 C12 42 16 36 21 36 C25 36 26 39 26 43 V53 C26 58 28 60 31 60 C35 60 37 57 40 53'],
  },
  О: {
    capital: [['M25 2 C14 -1 3 14 0 30', 31, 5]],
    small: [['M19 31 C11 30 4 36 2 45', 24, 33]],
    mistake: [27, 'M22 42 C21 38 19 36 16 36 C10 36 7 42 7 49 C7 56 10 60 14 60 C19 60 22 57 25 53'],
  },
  У: {
    capital: [['M-1 14 C3 4 9 1 16 3', -4, 22], ['M13 40 C16 47 25 49 30 40', 8, 43], ['M42 12 V32', 43, 7], ['M34 64 C29 68 21 67 17 61', 38, 68]],
    small: [['M5 37 V50', 5, 33], ['M5 60 C7 66 13 67 17 63', 1, 61], ['M30 37 V47', 30, 33], ['M9 90 C4 83 7 75 13 69', 2, 88]],
    mistake: [36, 'M10 36 V53 C10 58 12 60 15 60 C20 60 23 49 25 36 V53 C25 58 27 60 30 60 C33 60 35 57 37 53'],
  },
  К: {
    capital: [['M1 12 C7 12 11 9 15 4', -4, 16], ['M14 22 V42', 8, 36], ['M41 2 C34 2 30 10 27 19', 49, 5], ['M39 35 C40 42 38 46 38 52', 42, 34]],
    small: [['M3 38 V52', -3, 46], ['M31 29 C24 25 17 27 14 34', 37, 32], ['M32 43 V51', 38, 49]],
    mistake: [34, 'M10 8 V60', 'M26 41 C26 38 25 36 22 36 C17 36 17 46 10 47 C17 45 21 46 21 50 C21 53 20 54 20 56 C20 59 22 60 25 60 C29 60 31 57 34 53'],
  },
};

const TEXTS: Record<string, Omit<LetterGuide, 'capital' | 'small'>> = {
  А: {
    capitalText: 'A small hook on the writing line, a long stroke up to the top line, then straight down and out to the right. The bar comes last.',
    smallText: 'The pen starts at the upper right, goes round to the left and closes the oval. Then it comes down and turns out to the right.',
    next: 'м',
    joinText: 'The last stroke of а becomes the hook of м.',
    mistakeText: 'With an open top, а looks like и.',
  },
  М: {
    capitalText: 'It starts with the same hook as А. The pen goes up, down, up and down again without leaving the paper. Both points touch the top line, and the last stroke turns out to the right.',
    smallText: 'The same path, only as high as the middle line.',
    next: 'а',
    joinText: 'The last stroke of м runs up to the top of а. The oval then goes back to the left.',
    mistakeText: 'м has sharp points. With round arches it becomes т.',
  },
  Т: {
    capitalText: 'Three strokes down from the top line. The first ends in a hook to the left, the third turns out to the right. The long bar comes last, from a short curve on the left.',
    smallText: 'Straight down from the middle line, back up the same stroke and over into the first arch. The second arch turns out to the right.',
    next: 'о',
    joinText: 'The last stroke of т runs up to the top of о.',
    mistakeText: 'т has two arches. With only one it becomes п.',
  },
  О: {
    capitalText: 'One narrow oval between the writing line and the top line. The pen starts at the upper right, goes to the left and ends where it began.',
    smallText: 'The same oval, only as high as the middle line.',
    next: 'к',
    joinText: 'о has no last stroke of its own. A short line leads from its side to the top of к.',
    mistakeText: 'The oval has to close. Left open, о becomes с.',
  },
  У: {
    capitalText: 'It starts just below the top line, curves up to it and comes down to the middle, then goes back up to the top line. The long stroke down ends in a hook to the left, on the writing line.',
    smallText: 'Down from the middle line, round on the writing line and back up. Then a long stroke goes below the writing line, and its loop comes back up to the right.',
    next: 'т',
    joinText: 'The loop of у runs up to the top of т.',
    mistakeText: 'у needs its loop. Without it, the letter becomes и.',
  },
  К: {
    capitalText: 'First the long stroke, from a short curve at the top line to a hook on the writing line. The second stroke starts at the upper right, touches the first in the middle and goes down and out.',
    smallText: 'A short straight stroke, then a second one from the upper right. It touches the first stroke and goes down and out.',
    next: 'а',
    joinText: 'The last stroke of к runs up to the top of а.',
    mistakeText: 'к is no taller than а. A long first stroke belongs to the English k.',
  },
};

/** What HandwritingGuide needs to teach these letters, given as capitals. */
export function letterGuides(...capitals: string[]): LetterGuide[] {
  return capitals.map((capital) => {
    if (!TEXTS[capital] || !LETTER_DRAWINGS[capital]) throw new Error(`Nothing teaches how to write “${capital}” yet; add it to letterGuides.ts.`);
    return { capital, small: capital.toLowerCase(), ...TEXTS[capital] };
  });
}
