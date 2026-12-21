export const ohoiko = 'https://www.ukrainianlessons.com/';
export const alphabet = ohoiko + 'ukrainian-alphabet/';
export const commons = (text: string) =>
  'https://commons.wikimedia.org/wiki/File:Uk-' + encodeURIComponent(text) + '.ogg';

// Every Ukrainian word on the page. The dictionary prints this list.
export const words = {
  mom: { print: 'мама', marked: 'ма́ма', meaning: 'mom' },
  dad: { print: 'тато', marked: 'та́то', meaning: 'dad' },
  here: { print: 'тут', marked: 'тут', meaning: 'here' },
  there: { print: 'там', marked: 'там', meaning: 'there' },
  yes: { print: 'так', marked: 'так', meaning: 'yes' },
  comma: { print: 'кома', marked: 'ко́ма', meaning: 'comma' },
  atom: { print: 'атом', marked: 'а́том', meaning: 'atom' },
  poppy: { print: 'мак', marked: 'мак', meaning: 'poppy' },
  corner: { print: 'кут', marked: 'кут', meaning: 'corner' },
} as const;

export type Word = keyof typeof words;
export const core = ['mom', 'dad', 'here', 'there', 'yes'] as const satisfies readonly Word[];
export const fresh = ['comma', 'atom', 'poppy', 'corner'] as const satisfies readonly Word[];

// Guides share the pen path’s coordinate space. Each tuple locates the number
// (x, y) and the arrow along that stroke (x, y, clockwise degrees from right).
export const letters = [
  {
    key: 'm', upper: 'М', lower: 'м', video: 'Ez95H4ibuJo', cue: 'm in “map”',
    note: 'Say m as in “map”. Capital and small letters have the same shape.',
    guides: [[7,15,12,48,90], [24,15,23,41,50], [52,15,52,48,90]],
    strokes: ['M12 28 V62', 'M12 28 L32 52 L52 28', 'M52 28 V62'],
  },
  {
    key: 'a', upper: 'А', lower: 'а', video: 'hvB3VpcR3ZE', cue: 'a in “father”',
    note: 'Say a as in “father”. In print the small letter often has a hook on top. By hand, draw an oval and a line.',
    guides: [[27,15,22,32,144], [48,15,46,48,90]],
    strokes: ['M46 35 C39 24 17 26 15 46 S36 66 46 53', 'M46 28 V62'],
  },
  {
    key: 't', upper: 'Т', lower: 'т', video: 'm-jcLR_gK0k', cue: 't in “stop”',
    note: 'Say t as in “stop”, without a puff of air. The small letter looks like the capital, only shorter.',
    guides: [[10,15,22,29,0], [33,15,32,48,90]],
    strokes: ['M12 29 H52', 'M32 29 V62'],
  },
  {
    key: 'o', upper: 'О', lower: 'о', video: 'gJFxRIPRZbI', cue: 'o in “more”',
    note: 'Say the o in “more”, but stop before the r. Round your lips and keep them round.',
    guides: [[32,15,18,37,120]],
    strokes: ['M32 28 A16 17 0 1 0 32 62 A16 17 0 1 0 32 28'],
  },
  {
    key: 'u', upper: 'У', lower: 'у', video: 'VB1O6PmtYRU', cue: 'oo in “food”',
    note: 'It looks like an English y, but it is a vowel. Say oo as in “food”. The small letter goes below the line.',
    guides: [[13,15,21,43,62], [51,15,43,43,118]],
    strokes: ['M13 28 L32 63', 'M51 28 L25 77 Q22 82 15 81'],
  },
  {
    key: 'k', upper: 'К', lower: 'к', video: 'J7sGEI4-xJo', cue: 'k in “sky”',
    note: 'Say k as in “sky”, without a puff of air. The small letter is no taller than the other small letters.',
    guides: [[14,15,16,48,90], [48,15,35,35,150], [25,31,37,52,41]],
    strokes: ['M16 28 V62', 'M47 28 L16 46', 'M25 41 L49 62'],
  },
] as const;

export const capitals = {
  m: { strokes: ['M12 12 V62','M12 12 L32 44 L52 12','M52 12 V62'], guides: [[3,10,12,39,90],[25,10,24,31,58],[61,10,52,39,90]] },
  a: { strokes: ['M32 12 L10 62','M32 12 L54 62','M19 43 H45'], guides: [[20,10,21,36,114],[44,10,43,36,66],[6,44,32,43,0]] },
  t: { strokes: ['M10 12 H54','M32 12 V62'], guides: [[1,12,24,12,0],[44,26,32,40,90]] },
  o: { strokes: ['M32 12 A21 25 0 1 0 32 62 A21 25 0 1 0 32 12'], guides: [[32,24,13,26,117]] },
  u: { strokes: ['M10 12 L32 45','M54 12 L26 55 Q21 64 11 61'], guides: [[1,10,21,28,56],[63,10,43,29,123]] },
  k: { strokes: ['M13 12 V62','M52 12 L13 40','M29 29 L54 62'], guides: [[3,10,13,36,90],[62,10,35,24,144],[39,39,46,52,53]] },
} as const;

export type Letter = typeof letters[number];
export type Model = Pick<Letter, 'strokes' | 'guides'> | typeof capitals[keyof typeof capitals];
export const small = (char: string) => letters.find(letter => letter.lower === char)!;

// Rows of the standard Ukrainian keyboard, reduced to today’s keys.
export const rows = [['у', 'к'], ['а', 'о'], ['м', 'т']] as const;

export type Sound = Word | `${typeof core[number]}-2` | Letter['key'] | 'ma' | 'ta' | 'to';

// Lesson text only: tags each run of Ukrainian so it is read and styled as Ukrainian.
export const uk = (text: string) =>
  text.replace(/[\u0400-\u04FF][\u0400-\u04FF\u0301]*/g, run => `<b lang="uk">${run}</b>`);
