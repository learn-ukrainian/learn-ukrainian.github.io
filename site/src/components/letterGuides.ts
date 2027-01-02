/**
 * How each joined letter is written. A lesson names its letters: `letterGuides('А', 'М')`. A letter that is taught for
 * the first time gets its entry here, after its form in letterStrokes.ts is compared with a Ukrainian school source.
 */

/** An arrow beside the letter, with its number. Same coordinates as the letter in letterStrokes.ts, before the slant. */
export type Arrow = readonly [d: string, numberX: number, numberY: number];

interface Drawing {
  /** Missing when no word begins with the letter. */
  capital?: readonly Arrow[];
  small: readonly Arrow[];
  /** The usual mistake: width and strokes. */
  mistake: readonly [number, ...string[]];
  /** Set when the mistake is made in the capital: the right form beside it is then the capital too. */
  mistakeInCapital?: true;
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
   * @schemaDescription How the capital is written: where the pen starts, its strokes in order and its height. Left out for Ь, which begins no word.
   * @ukrainianText false
   */
  capitalText?: string;
  /**
   * @schemaDescription How the small letter is written: where the pen starts, its strokes in order and its height.
   * @ukrainianText false
   */
  smallText: string;
  /**
   * @schemaDescription The letter that follows in the drawing of the join.
   * @ukrainianText true
   */
  next?: string;
  /**
   * @schemaDescription Instead of next: the letter in front, for a letter that is joined at its own start.
   * @ukrainianText true
   */
  before?: string;
  /**
   * @schemaDescription How the small letter is joined to its neighbour.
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
  Ю: {
    capital: [['M1 12 Q9 12 16 4', -3, 17], ['M14 22 V42', 8, 36], ['M22 30 H32', 26, 25], ['M46 3 Q34 3 30 20', 54, 6]],
    small: [['M5 38 V54', 3, 34], ['M12 43 H21', 16, 38], ['M36 31 Q24 30 21 41', 42, 33]],
    mistake: [44, 'M10 36 V60', 'M37 42 C36 38 34 36 31 36 C25 36 22 42 22 49 C22 56 26 60 30 60 C36 60 38 54 38 47 C38 45 38 43 37 42'],
  },
  Є: {
    capital: [['M28 3 C15 1 4 11 1 27', 36, 6], ['M13 40 H24', 18, 50]],
    small: [['M19 31 Q7 30 2 44', 25, 33], ['M12 52 H19', 19, 70]],
    mistake: [25, 'M22 42 C21 38 19 36 16 36 C10 36 7 42 7 49 C7 56 10 60 14 60 C19 60 22 57 25 53'],
  },
  Ї: {
    capital: [['M14 22 V42', 7, 36], ['M6 4 L9 4', 0, 7], ['M34 4 L31 4', 40, 7]],
    small: [['M5 38 V52', 1, 45], ['M-4 22 L1 24', -9, 22], ['M24 22 L19 24', 28, 21]],
    mistake: [22, 'M10 36 V53 C10 58 12 60 15 60 C18 60 20 57 22 53', 'M10 26 h.1'],
  },
  Ч: {
    capital: [['M-1 14 Q7 1 16 3', -4, 23], ['M12 39 Q24 49 32 35', 8, 44], ['M41 12 V34', 41, 5]],
    small: [['M4 36 Q2 49 9 52', 0, 30], ['M29 36 V50', 29, 32]],
    mistake: [37, 'M10 36 V53 C10 58 12 60 15 60 C20 60 23 49 25 36 V53 C25 58 27 60 30 60 C33 60 35 57 37 53'],
  },
  Ш: {
    capital: [['M20 14 V36', 18, 4], ['M43 14 V36', 43, 4], ['M66 14 V36', 66, 4]],
    small: [['M5 38 V53', 5, 33], ['M25 21 V31', 25, 18], ['M45 21 V31', 45, 18]],
    mistake: [37, 'M10 36 V53 C10 58 12 60 15 60 C20 60 23 49 25 36 V53 C25 58 27 60 30 60 C33 60 35 57 37 53'],
  },
  Ж: {
    capital: [['M6 4 Q17 -1 24 11', 0, 8], ['M39 10 V27', 39, 4], ['M20 31 L29 26', 14, 33], ['M62 3 Q48 2 42 16', 69, 6]],
    small: [['M5 33 Q12 26 19 33', 0, 32], ['M27 21 V31', 27, 18], ['M16 62 L28 56', 12, 68], ['M51 31 Q44 27 38 33', 57, 34]],
    mistake: [56, 'M6 41 C11 32 18 36 18 47 C18 58 10 63 5 56', 'M27 36 V60', 'M49 41 C47 32 37 36 37 48 C37 62 49 63 56 53'],
  },
  Щ: {
    capital: [['M20 14 V36', 18, 4], ['M43 14 V36', 43, 4], ['M66 14 V36', 66, 4], ['M80 55 V70', 86, 62]],
    small: [['M5 38 V53', 5, 33], ['M25 21 V31', 25, 18], ['M45 21 V31', 45, 18], ['M55 55 V70', 61, 62]],
    mistake: [57, 'M10 36 V53 C10 58 12 60 15 60 C20 60 23 49 25 36 V53 C25 58 27 60 30 60 C35 60 38 49 40 36 V53 C40 58 42 60 46 60 C50 60 54 57 57 53'],
  },
  Ф: {
    capital: [['M24 3 Q7 0 2 17', 32, 4], ['M37 3 Q53 0 56 17', 48, 1], ['M35 41 V53', 43, 47]],
    small: [['M19 30 Q8 28 3 41', 17, 26], ['M28 30 Q40 28 44 41', 38, 26], ['M29 64 V80', 36, 74]],
    mistake: [46, 'M23 46 C20 39 12 43 12 51 C12 61 20 63 23 55 C24 52 24 49 23 46', 'M23 41 C26 31 39 36 39 48 C39 62 26 64 23 55 C22 50 22 46 23 41', 'M23 36 V88', 'M34 59 C39 58 43 56 46 53'],
  },
  Ґ: {
    capital: [['M14 18 V40', 8, 29], ['M22 2 Q30 5 36 0', 19, 0]],
    small: [['M4 37 V50', -1, 33], ['M11 30 Q19 32 24 27', 8, 25]],
    mistake: [25, 'M10 36 V51 C10 57 8 60 5 60 C2 60 1 58 1 56 C5 63 17 60 25 53', 'M10 36 H24'],
  },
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
  І: {
    capital: [['M1 12 C7 12 11 9 15 4', -4, 16], ['M14 22 V42', 8, 36], ['M16 65 C11 68 4 67 0 61', 20, 72]],
    small: [['M5 38 V52', -2, 48], ['M12 65 C16 67 20 65 23 61', 8, 72], ['M20 21 L14 25', 25, 23]],
    mistake: [26, 'M3 17 C9 17 15 13 20 8 V44 C20 55 17 60 11 60 C6 60 3 58 3 53', 'M20 -2 h.1'],
    mistakeInCapital: true,
  },
  Л: {
    capital: [[HOOK_UP, -6, 58], ['M40 4 V28', 40, -2], ['M37 65 C42 68 47 66 50 60', 43, 76]],
    small: [['M-3 57 C-1 65 7 66 12 61', -7, 58], ['M24 34 V46', 24, 30], ['M19 65 C23 68 28 66 31 61', 24, 76]],
    mistake: [32, 'M6 60 C11 58 15 49 18 36 V53 C18 58 20 60 23 60 C27 60 29 57 32 53'],
  },
  Ц: {
    capital: [['M-1 14 C2 5 6 2 12 2', -4, 23], ['M12 26 V44', 7, 38], ['M24 53 C30 48 34 36 36 24', 25, 44], ['M49 12 V32', 51, 8], ['M59 64 V70 C59 77 56 81.5 50 81.5', 67, 77]],
    small: [['M5 38 V50', -2, 48], ['M12 65 C17 67 21 66 24 62', 8, 72], ['M30 37 V47', 32, 33], ['M40 64 V68 C40 74.5 37 78.5 31 78.5', 48, 75]],
    mistake: [43, 'M10 36 V53 C10 58 12 60 15 60 C20 60 23 49 25 36 V53 C25 58 27 60 29 60 C32 60 33.5 57 34 53 V74 C34 84 32 88 28 88 C24 88 22 85 22 81 C22 73 32 64 43 53'],
  },
  Н: {
    capital: [['M1 12 C7 12 11 9 15 4', -4, 16], ['M14 22 V42', 8, 36], ['M36 34 C43 30 48 23 51 15', 56, 25], ['M43 41 V53', 50, 46]],
    small: [['M5 38 V52', -2, 48], ['M12 53 H21', 18, 71], ['M31 36 V47', 33, 32]],
    mistake: [37, 'M10 36 V60', 'M10 57 H25', 'M25 36 V53 C25 58 27 60 30 60 C33 60 35 57 37 53'],
  },
  С: {
    capital: [['M36 17 C36 7 31 2 23 2', 40, 20], ['M0 28 C-2 38 -1 46 2 53', -6, 44], ['M16 66 C23 67 30 64 35 59', 11, 73]],
    small: [['M26 40 C25 33 21 30 14 31', 30, 41], ['M11 66 C16 67 21 64 25 59', 6, 72]],
    mistake: [27, 'M22 42 C21 38 19 36 16 36 C10 36 7 42 7 49 C7 56 10 60 14 60 C20 60 23 54 23 47 C23 45 22.6 43.5 22 42'],
  },
  Е: {
    capital: [['M36 17 C36 7 31 2 23 2', 40, 20], ['M5 16 C4 23 7 29 12 32', 0, 20], ['M-1 42 C-2 52 2 61 9 65', -7, 54]],
    small: [['M15 56 C22 54 27 48 28 42', 35, 48], ['M16 31 C9 31 4 37 2 45', 17, 27], ['M11 66 C16 67 21 65 25 61', 6, 73]],
    mistake: [25, 'M8 49 C13 43 17 39.5 20 38 C19 36.5 18 36 16 36 C11 36 7 42 7 49 C7 56 10 60 14 60 C19 60 22 57 25 53'],
  },
  П: {
    capital: [['M12 14 V34', 11, 44], ['M34 16 V36', 33, 46], ['M1 20 C-2 11 2 3 12 3', -3, 28]],
    small: [['M5 38 V52', -2, 50], ['M14 32 C17 27 23 27 27 33', 13, 29], ['M31 40 V50', 36, 40]],
    mistake: [37, 'M10 36 V53 C10 58 12 60 15 60 C20 60 23 49 25 36 V53 C25 58 27 60 30 60 C33 60 35 57 37 53'],
  },
  Р: {
    capital: [['M12 16 V36', 11, 46], ['M1 18 C4 9 12 3 22 3', -4, 26]],
    small: [['M5 40 V60', -2, 54], ['M14 32 C17 27 23 27 27 33', 13, 29], ['M31 40 V50', 35, 40]],
    mistake: [40, 'M16 36 V84', 'M16 42 C19 37 22 36 26 36 C32 36 34 42 34 48 C34 55 31 60 25 60 C21 60 18 58 16 55'],
  },
  И: {
    capital: [['M-1 14 C2 5 6 2 12 2', -4, 23], ['M12 26 V44', 7, 38], ['M24 53 C30 48 34 36 36 24', 25, 44], ['M49 14 V34', 51, 10]],
    small: [['M5 38 V50', -2, 48], ['M12 65 C17 67 22 66 25 62', 6, 70], ['M30 38 V48', 34, 37]],
    mistake: [38, 'M7 36 L16 60 L26 36 V53 C26 58 28 60 31 60 C34 60 36 57 38 53'],
  },
  В: {
    capital: [['M12 16 V36', 11, 46], ['M1 18 C4 9 12 3 22 3', -4, 26], ['M46 34 C50 40 50 48 46 55', 54, 48]],
    small: [['M18 30 C24 23 28 17 28 11', 31, 26], ['M5 16 V34', -2, 28], ['M20 64 C27 62 30 55 30 48', 23, 75]],
    mistake: [30, 'M10 42 C16 34 23 22 23 14 C23 10 21 8 18 8 C12 8 10 16 10 24 V50 C10 57 13 60 17 60 C22 60 26 57 30 53'],
  },
  Х: {
    capital: [['M-1 14 C2 5 8 2 15 3', -4, 23], ['M52 14 C49 5 43 2 36 3', 56, 23]],
    small: [['M0 38 C2 32 7 30 13 32', -3, 46], ['M33 38 C32 32 27 30 21 31', 39, 45]],
    mistake: [42, 'M4 41 C6 37 8 36 10 36 C14 36 16 42 16 48 C16 56 14 60 10 60 C7 60 5 58 4 55', 'M37 41 C36 37 34 36 31 36 C26 36 24 42 24 48 C24 56 27 60 31 60 C36 60 39 57 42 53'],
  },
  Д: {
    capital: [['M27 16 V36', 28, 46], ['M14 66 C22 65 28 66 34 66', 6, 73], ['M54 40 C56 28 53 15 46 8', 59, 50]],
    small: [['M20 31 C12 30 5 36 3 45', 9, 29], ['M31 42 V60', 34, 40], ['M8 84 C8 76 14 69 21 64', 3, 92]],
    mistake: [38, 'M14 36 V53 C14 58 16 60 19 60 C24 60 28 49 30 36 V72 C30 83 28 88 23 88 C19 88 17 85 17 81 C17 73 27 64 38 53'],
  },
  Г: {
    capital: [['M12 14 V34', 11, 44], ['M1 20 C-2 11 2 3 12 3', -3, 28]],
    small: [['M3 38 C5 32 9 30 14 31', -3, 44], ['M4 55 C4 63 10 66 18 64', -1, 66]],
    mistake: [28, 'M8 36 H22 L8 60 H20 C23 60 25 57 28 53'],
  },
  З: {
    capital: [['M3 12 C6 6 11 3 18 3', -3, 19], ['M38 38 C41 48 37 58 29 63', 44, 52]],
    small: [['M3 38 C5 32 9 30 14 31', -3, 44], ['M26 63 C27 74 25 82 21 88', 31, 80], ['M2 84 C2 76 9 69 16 64', -1, 72]],
    mistake: [36, 'M16 41 C17 38 20 36 23 36 C27 36 30 39 30 43 C30 50 25 55 19 57 C25 56 29 60 29 68 C29 80 26 88 21 88 C17 88 15 85 14 81'],
  },
  Б: {
    capital: [['M12 16 V36', 11, 46], ['M1 20 C-2 11 2 3 12 3', -3, 28], ['M32 26 C42 26 48 34 48 43', 45, 27]],
    small: [['M16 31 C8 31 2 38 2 47', 6, 32], ['M12 25 C12 14 17 6 25 4', 9, 18]],
    mistake: [27, 'M22 42 C21 38 19 36 16 36 C10 36 7 42 7 49 C7 56 10 60 14 60 C20 60 23 54 23 47 C23 45 22.6 43.5 22 42'],
  },
  Й: {
    capital: [['M-1 14 C2 5 6 2 12 2', -4, 23], ['M12 26 V44', 7, 38], ['M24 53 C30 48 34 36 36 24', 25, 44], ['M49 14 V34', 51, 10], ['M25 -2 C27 2 34 2 36 -2', 20, 1]],
    small: [['M5 38 V50', -2, 48], ['M12 65 C17 67 22 66 25 62', 6, 70], ['M30 38 V48', 34, 37], ['M12 18 C14 23 21 23 23 18', 6, 24]],
    mistake: [37, 'M10 36 V53 C10 58 12 60 15 60 C20 60 23 49 25 36 V53 C25 58 27 60 30 60 C33 60 35 57 37 53'],
  },
  Я: {
    capital: [[HOOK_UP, -6, 58], ['M26 3 C15 3 8 11 8 21', 9, 9], ['M44 14 V34', 47, 10]],
    small: [['M-3 57 C-1 65 7 66 12 61', -7, 58], ['M15 31 C8 31 3 36 3 43', 5, 32], ['M29 38 V49', 33, 36]],
    mistake: [36, 'M24 36 C21 36 19 36 17 36 C11 36 8 39 8 42 C8 46 11 48 15 48 C19 48 22 44 24 36 V53 C24 58 26 60 29 60 C32 60 34 57 36 53'],
  },
  Ь: {
    small: [['M5 38 V50', -2, 48], ['M15 65 C23 65 28 60 28 53', 25, 72]],
    mistake: [27, 'M10 8 V53 C10 58 12 60 16 60 C21 60 23 57 23 53 C23 49 20 47 17 47 C14 47 12 48 10 50'],
  },
};

const TEXTS: Record<string, Omit<LetterGuide, 'capital' | 'small'>> = {
  Ю: {
    capitalText: 'The first stroke starts just below the top line, rises to it and comes down to a hook on the writing line. A short bridge halfway down leads to the oval. The oval starts at the top and curves left.',
    smallText: 'The straight stroke runs from the middle line to the writing line. The bridge and the oval fit between those lines.',
    next: 'т',
    joinText: 'The stroke leaves the right side of the oval and rises to the top of т.',
    mistakeText: 'Without the bridge the oval stands apart. The bridge touches both sides.',
  },
  Є: {
    capitalText: 'The curve begins on the right, rises to the top line and sweeps left and down to the writing line. A short stroke runs from the middle of the curve to the right.',
    smallText: 'The curve reaches only the middle line. The short stroke goes halfway between that line and the writing line.',
    next: 'в',
    joinText: 'The lower curve sweeps up into the loop of в, as in the city name.',
    mistakeText: 'Without the short stroke, є becomes с.',
  },
  Ї: {
    capitalText: 'The first stroke rises to the top line, comes straight down and curls to the left on the writing line. Lift the pen and put two dots side by side above the top line.',
    smallText: 'The pen goes down from the middle line and turns to the right on the writing line. Lift the pen for each of the two dots.',
    next: 'ж',
    joinText: 'The turn at the bottom leads up to the left curve of ж in їжа.',
    mistakeText: 'One dot gives і. The two dots of ї stand side by side.',
  },
  Ч: {
    capitalText: 'A short curve rises to the top line and turns down into a cup. The pen climbs back to the top line and comes straight down to the writing line, then out to the right.',
    smallText: 'The cup starts at the middle line. Only the second stroke reaches the writing line.',
    next: 'о',
    joinText: 'The turn on the writing line leads up to the oval of о in чоловік.',
    mistakeText: 'If both strokes reach the writing line, ч looks like и.',
  },
  Ш: {
    capitalText: 'A short curve at the top left leads into the first of three downstrokes. Each starts at the top line and turns on the writing line.',
    smallText: 'The first stroke starts on the middle line. The next two rise to that same height before coming down.',
    next: 'к',
    joinText: 'After the third turn, the pen rises to the first stroke of к in школа.',
    mistakeText: 'Two downstrokes give и. All three are needed for ш.',
  },
  Ж: {
    capitalText: 'The left curve starts just below the top line and turns back to the left at the writing line. A straight stroke runs down the centre. A sloping stroke crosses it. The right curve starts at the top right and opens to the right.',
    smallText: 'The curves and the centre stroke all fit between the middle line and the writing line. The sloping stroke joins the curves across the centre.',
    next: 'а',
    joinText: 'The right curve turns on the writing line and leads up to the oval of а at the end of їжа.',
    mistakeText: 'Both curves are separate from the centre stroke. Draw the sloping stroke across the centre to join them.',
  },
  Щ: {
    capitalText: 'Start as for Ш. After the third turn, bring the pen below the writing line. Loop to the left and cross the downstroke on the way up.',
    smallText: 'All three downstrokes start at the middle line. Only the little loop dips below the writing line.',
    next: 'о',
    joinText: 'The stroke coming out of the loop rises straight into the oval of о in що.',
    mistakeText: 'Without the little loop below the line you have ш.',
  },
  Ф: {
    capitalText: 'Start near the top line, between the two ovals. Draw the left oval, then the right. Bring the pen down through the middle and hook it to the left on the writing line.',
    smallText: 'The two ovals fit between the middle line and the writing line. The straight stroke runs down between them and continues about the height of an oval below the writing line.',
    next: 'о',
    joinText: 'Lift the pen. From the bottom of the right oval, rise to the top of о in фото.',
    mistakeText: 'Here the left oval is too small. Both ovals should touch the same two lines.',
  },
  Ґ: {
    capitalText: 'Start on the top line and draw down to a hook on the left. Lift the pen, return to the start and draw a short stroke to the right, turning up at the tip.',
    smallText: 'Start at the middle line. The tip of the short stroke rises just above it.',
    next: 'у',
    joinText: 'The hook on the writing line sweeps back up to у in ґудзик.',
    mistakeText: 'A flat top looks like a printed г. Turn up the tip for ґ.',
  },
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
  І: {
    capitalText: 'It starts just below the top line, on the left. A short curve rises to the top line. Then a long straight stroke comes down and curls to the left on the writing line.',
    smallText: 'Straight down from the middle line, then a turn on the writing line and out to the right. The dot comes last.',
    next: 'т',
    joinText: 'The last stroke of і runs up to the top of т.',
    mistakeText: 'A dot above the capital. Only small і has a dot.',
  },
  Л: {
    capitalText: 'A small hook just above the writing line, a long stroke up to a point on the top line, then straight down and out to the right. The pen stays on the paper.',
    smallText: 'The same path, only as high as the middle line.',
    next: 'о',
    joinText: 'The last stroke of л runs up to the top of о. The oval then goes back to the left.',
    mistakeText: 'The hook is missing. Without it, л gets lost in the letter before it.',
  },
  Ц: {
    capitalText: 'It begins on the left, with a small curve just below the top line. The pen goes down, turns on the writing line and climbs back to the top line. It comes down again, turns on the writing line and rises a little to the right. From there it makes a small loop to the left, below the writing line.',
    smallText: 'It begins like і, then climbs back to the middle line and comes down again. The second turn and the small loop are the same as in the capital.',
    next: 'е',
    joinText: 'The loop of ц comes back up and leads into е.',
    mistakeText: 'The loop grows too long. Then ц looks like у.',
  },
  Н: {
    capitalText: 'The first stroke is the same as capital І. The second begins halfway down the first, sweeps up to the right and turns over to the left at the top line in a narrow loop. Then it comes straight down and out to the right.',
    smallText: 'A straight stroke down from the middle line, and a short, level bar from halfway down that stroke to the right. The last stroke comes down from the middle line and turns out to the right.',
    next: 'а',
    joinText: 'The last stroke of н runs up to the top of а. The oval then goes back to the left.',
    mistakeText: 'The bar sits too low or too high. It belongs halfway up.',
  },
  С: {
    capitalText: 'One curve. It starts just below the top line, on the right, goes up and over to the left, down to the writing line and out to the right.',
    smallText: 'The same curve, only as high as the middle line.',
    next: 'і',
    joinText: 'The last stroke of с runs up to the top of і.',
    mistakeText: 'The curve closes. Then с becomes о.',
  },
  Е: {
    capitalText: 'One stroke, two curves. It starts just below the top line, on the right. The pen goes up and over to the left and turns in about halfway down. Then it makes a larger curve to the left, down to the writing line and out to the right.',
    smallText: 'It starts inside the letter, just below halfway. The pen rises to the right, turns over at the middle line, comes down on the left and runs out to the right. That leaves a small open loop at the top.',
    next: 'л',
    joinText: 'The last stroke of е rises only a little, then dips into the small hook of л.',
    mistakeText: 'The loop is squeezed flat. Then е looks like с.',
  },
  П: {
    capitalText: 'The pen starts at the top line and comes straight down to the writing line, ending in a small hook to the left. The second stroke comes down beside the first and turns out to the right. The bar comes last. It starts with a small curve on the left and runs to the right along the top line.',
    smallText: 'The pen starts at the middle line and comes straight down to the writing line. It goes back up the same stroke and over into a round arch, comes down again and turns out to the right.',
    next: 'р',
    joinText: 'In привіт, the last stroke of п runs up to the middle line, where р begins.',
    mistakeText: 'The arch of п is at the top. With the curve at the bottom, it becomes и.',
  },
  Р: {
    capitalText: 'The pen starts at the top line and comes straight down to the writing line, ending in a small hook to the left. The second stroke starts on the left, between the middle line and the top line. It rises to the top line, curves over to the right, comes down and turns in a little to the left. It stops above the middle line, short of the first stroke.',
    smallText: 'The pen starts at the middle line and goes straight down, well below the writing line. It goes back up the same stroke and over into a round arch at the middle line, comes down to the writing line and turns out to the right.',
    next: 'и',
    joinText: 'In три, the last stroke of р runs up to the middle line, where и begins.',
    mistakeText: 'Closing the arch of р gives it its printed shape. By hand it stays open at the bottom.',
  },
  И: {
    capitalText: 'The pen starts on the left, just below the top line, and a small curve leads up to it. A long stroke comes down, turns on the writing line and goes back up to the top line. The last stroke comes down and turns out to the right.',
    smallText: 'The pen starts at the middle line, comes down, turns on the writing line and goes back up. The last stroke comes down and turns out to the right.',
    next: 'в',
    joinText: 'In привіт, the last stroke of и runs straight into в.',
    mistakeText: 'A sharp corner on the writing line makes и look like an English v. The turn is round, as in a handwritten u.',
  },
  В: {
    capitalText: 'The first stroke is the same as in Р. The second starts on the left, between the middle line and the top line. It rises to the top line and makes two curves on the right, one below the other. The lower curve turns back to the left on the writing line and ends in a small hook.',
    smallText: 'The pen starts near the middle line, goes up to the top line and loops over to the left. A long stroke comes down to the writing line. It turns right, goes back up to the middle line and curves to the left to close a small oval.',
    next: 'і',
    joinText: 'Before most letters, the oval of в stays a little open. A small curve leads from it to the next letter, as in він.',
    mistakeText: 'Without the turn back to the left, в looks like a tall English e.',
  },
  Х: {
    capitalText: 'Two curves meet in the middle, back to back. The pen starts at the upper left, curves right and ends in a hook to the left on the writing line. The second stroke starts at the upper right, curves left and ends in a hook to the right.',
    smallText: 'The same two curves fit between the middle line and the writing line.',
    next: 'т',
    joinText: 'In хто, the second curve of х runs up to the middle line, where т begins.',
    mistakeText: 'If the curves don’t touch, х looks like a pair of brackets facing outwards.',
  },
  Д: {
    capitalText: 'The pen starts at the top line and comes down to the writing line. It makes a small flat loop to the left and runs on to the right. Without a break it goes up the right side and over the top, and ends on the left, above the middle line.',
    smallText: 'The pen draws the oval of а, then goes straight down below the writing line. It makes a loop to the left and comes back up, crossing the downward stroke at the writing line.',
    next: 'е',
    joinText: 'In де, the loop of д runs on through the writing line into е.',
    mistakeText: 'If the oval is open at the top, д looks like у.',
  },
  Г: {
    capitalText: 'The first stroke slopes down from the top line and curls to the left at the writing line. The second starts with a small hook on the left and runs to the right along the top line.',
    smallText: 'A single wave. The pen starts on the left, just below the middle line. It curves up to that line and over to the right, then slants down to the left until it reaches the writing line. There it curves to the right and up.',
    next: 'а',
    joinText: 'The end of the wave runs up to the top of а. The oval then goes back to the left.',
    mistakeText: 'Both turns in small г are rounded. Sharp corners make it look like an English z.',
  },
  З: {
    capitalText: 'It starts on the left, just below the top line. The pen curves to the right and back to the left, makes a small notch, then repeats the curve. The second curve ends on the writing line with a small curl to the left. When a letter follows, the pen lifts and joins it from the bottom of that curve.',
    smallText: 'It begins on the left, just below the middle line. The pen curves up and over to the right, then down to a small notch just above the writing line. It dips below the line and loops back up on the left.',
    next: 'и',
    joinText: 'The loop of з crosses the writing line and runs up to the top of и.',
    mistakeText: 'If the second half ends in an open curve and not in a loop, small з looks like the number 3.',
  },
  Б: {
    capitalText: 'The first stroke slopes down from the top line and curls to the left at the writing line. The second is the bar along the top line, with the same small hook on the left as in Г. The third leaves the stem near the middle line, curves out to the right and down to the writing line, and ends in a small curl beside the stem.',
    smallText: 'It begins with an oval. The pen starts on the right at the middle line, curves round to the left and down to the writing line, then comes up the right side to close the oval. It continues to the top line and turns a little to the right.',
    next: 'р',
    joinText: 'The pen lifts. A stroke from the bottom of the oval runs up to the top of р.',
    mistakeText: 'Small б is as tall as a capital. If the pen stops at the middle line, all that’s left is an о.',
  },
  Й: {
    capitalText: 'This is the capital И of lesson 3 with a small curved mark. The mark comes last.',
    smallText: 'It starts like и. The pen goes from the middle line down to the writing line, turns to the right and climbs back to the middle line. It comes down to the writing line again and turns out to the right. The curved mark above the letter comes last, from left to right.',
    next: 'о',
    joinText: 'The turn to the right at the writing line runs up to the top of о. The oval then goes back to the left. The curved mark still comes last.',
    mistakeText: 'Without the mark, the letter is и.',
  },
  Я: {
    capitalText: 'It follows the same path as the small letter, with the oval just below the top line.',
    smallText: 'One continuous stroke. The pen starts on the left with a hook on the writing line. It climbs to the right as far as the middle line, goes round to the left and closes a small oval. Back at the middle line, it comes straight down to the writing line and turns out to the right.',
    before: 'л',
    joinText: 'The hook joins я to the letter before it.',
    mistakeText: 'Without the hook, я looks like the number 9.',
  },
  Ь: {
    smallText: 'The pen starts at the middle line and comes straight down to the writing line. It turns right, curves up and back to the left and closes a small oval against the stem. No word begins with the soft sign, so it has no capital in ordinary handwriting.',
    before: 'н',
    joinText: 'The letter before ь joins at the top of the stem.',
    mistakeText: 'If the stem rises above the middle line, ь looks like a handwritten в.',
  },
};

/** What HandwritingGuide needs to teach these letters, given as capitals. */
export function letterGuides(...capitals: string[]): LetterGuide[] {
  return capitals.map((capital) => {
    if (!TEXTS[capital] || !LETTER_DRAWINGS[capital]) throw new Error(`Nothing teaches how to write “${capital}” yet; add it to letterGuides.ts.`);
    return { capital, small: capital.toLowerCase(), ...TEXTS[capital] };
  });
}
