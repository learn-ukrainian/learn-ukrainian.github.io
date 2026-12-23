/**
 * Joined Ukrainian handwriting, drawn for this site: width, then one path per pen stroke.
 * Lines: capitals reach 8, small letters 36, the writing line is 60. Every letter ends
 * where the next one starts, so a word is one joined line.
 */
const GLYPHS: Record<string, readonly [number, ...string[]]> = {
  а: [30, 'M0 53 C2 52 3 51 3 48 C4 35 16 35 20 40 C16 35 3 35 3 49 C3 62 17 63 20 48 V37 V54 C20 61 26 61 30 53'],
  м: [41, 'M0 53 C1 61 6 62 9 53 L14 36 L21 59 L30 36 V54 C30 61 36 61 41 53'],
  т: [41, 'M0 53 C3 49 6 42 7 36 V60 V47 C8 39 10 36 13 36 C17 36 18 39 18 44 V60 V47 C19 39 21 36 24 36 C28 36 29 39 29 44 V54 C29 61 36 61 41 53'],
  о: [24, 'M0 53 C2 52 3 51 3 48 C4 40 8 36 14 36 C6 36 3 43 3 49 C3 56 6 60 11 60 C17 60 21 54 21 47 C21 40 18 36 14 36'],
  у: [33, 'M0 53 C3 49 6 42 7 36 V51 C7 62 20 62 23 50 V36 V69 C23 82 8 83 7 75 C6 68 20 64 33 53'],
  к: [34, 'M0 53 C3 49 6 42 7 36 V60', 'M27 38 C21 33 17 47 7 48 C17 45 19 51 21 56 C23 62 30 61 34 53'],
  М: [60, 'M2 55 C4 62 9 61 12 52 L24 8 L32 58 L48 8 V52 C48 61 55 61 60 53'],
  А: [46, 'M2 55 C5 63 12 59 16 48 L34 8 V52 C34 61 41 61 46 53', 'M13 45 C19 40 25 46 34 41'],
  Т: [56, 'M12 14 C10 26 9 40 9 52 C9 58 6 61 2 57', 'M28 13 V60', 'M44 13 V52 C44 61 51 61 56 53', 'M5 19 C8 7 17 9 28 13 C38 16 46 14 50 7'],
  О: [44, 'M30 9 C12 5 4 24 4 38 C4 52 12 61 22 60 C35 59 42 44 40 27 C39 15 32 9 25 14'],
  У: [46, 'M4 15 C7 6 14 8 15 18 C16 32 22 38 30 33 C38 27 42 17 44 8 L36 46 C33 60 20 64 12 55'],
  К: [48, 'M12 8 C13 24 11 46 4 59', 'M44 11 C34 7 27 34 11 36 C22 32 28 40 32 51 C35 62 43 62 48 53'],
};

/** Printed letters: width, then for each stroke its path and the place of its number. */
const PRINT: Record<string, readonly [number, ...(readonly [string, number, number])[]]> = {
  М: [58, ['M8 8 V60', 2, 14], ['M8 8 L27 46 L46 8 V60', 15, 11]],
  м: [42, ['M6 36 V60', 0, 42], ['M6 36 L18 55 L30 36 V60', 12, 36]],
  А: [58, ['M27 8 L7 60', 14, 14], ['M27 8 L47 60', 35, 14], ['M14 42 H40', 24, 39]],
  а: [38, ['M25 41 C20 34 5 34 5 48 C5 62 20 62 25 55', 13, 33], ['M25 36 V60', 28, 36]],
  Т: [56, ['M6 8 H46', 0, 11], ['M26 8 V60', 29, 18]],
  т: [38, ['M4 36 H30', 4, 33], ['M17 36 V60', 20, 46]],
  О: [58, ['M27 8 C14 8 6 19 6 34 C6 49 14 60 27 60 C40 60 48 49 48 34 C48 19 40 8 27 8', 25, 19]],
  о: [38, ['M17 36 C10 36 5 41 5 48 C5 55 10 60 17 60 C24 60 29 55 29 48 C29 41 24 36 17 36', 15, 33]],
  У: [56, ['M6 8 L26 40', 2, 16], ['M46 8 L25 52 C21 60 14 62 8 58', 46, 18]],
  у: [38, ['M5 36 L17 58', 0, 44], ['M29 36 L15 66 C12 73 8 74 4 72', 29, 44]],
  К: [56, ['M8 8 V60', 2, 14], ['M42 8 L8 38', 31, 13], ['M18 30 L44 60', 29, 37]],
  к: [38, ['M6 36 V60', 0, 42], ['M27 36 L6 51', 17, 38], ['M13 46 L28 60', 23, 50]],
};

export const HANDWRITING_HEIGHT = 92;

export interface Stroke { d: string; x: number; number?: { text: string; x: number; y: number } }

export function layoutHandwriting(text: string, print = false) {
  let x = print ? 10 : 22;
  const strokes: Stroke[] = [];
  for (const char of text) {
    if (char === ' ') x += 22;
    else if (char === '.') {
      strokes.push({ d: 'M4 59 h.1', x });
      x += 8;
    } else if (print) {
      const glyph = PRINT[char];
      if (!glyph) throw new Error(`No printed letter for "${char}".`);
      const [width, ...parts] = glyph;
      const left = x;
      strokes.push(...parts.map(([d, nx, ny], index) => ({ d, x: left, number: { text: `${index + 1}`, x: left + nx, y: ny } })));
      x += width;
    } else {
      const glyph = GLYPHS[char];
      if (!glyph) throw new Error(`No handwriting for "${char}".`);
      const [width, ...paths] = glyph;
      strokes.push(...paths.map((d) => ({ d, x })));
      x += width;
    }
  }
  return { strokes, width: x + 14 };
}

/** The same writing as a still picture, for exercises that show an image. */
export function handwritingImage(text: string): string {
  const { strokes, width } = layoutHandwriting(text);
  const paths = strokes.map(({ d, x }) => `<path transform="translate(${x} 0)" d="${d}"/>`).join('');
  return `data:image/svg+xml,${encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${HANDWRITING_HEIGHT}" width="${width * 2}" height="${HANDWRITING_HEIGHT * 2}"><rect width="100%" height="100%" rx="6" fill="#fff"/><path d="M0 60H${width}" stroke="#9bc3e6"/><g transform="skewX(-14)" fill="none" stroke="#12305c" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round">${paths}</g></svg>`,
  )}`;
}
