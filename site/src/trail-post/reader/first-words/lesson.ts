export const alphabet = 'https://www.ukrainianlessons.com/ukrainian-alphabet/';
export const needs = 'https://www.ukrainianlessons.com/ph-needs/';
export const essential = 'https://www.ukrainianlessons.com/ph-essential/';
export const commons = (text: string) =>
  'https://commons.wikimedia.org/wiki/File:Uk-' + encodeURIComponent(text) + '.ogg';

export const words = {
  mom: { print: 'мама', marked: 'ма́ма', meaning: 'mom', example: '“Who’s that in the photo?”' },
  dad: { print: 'тато', marked: 'та́то', meaning: 'dad', example: '“Who’s picking you up today?”' },
  here: { print: 'тут', marked: 'тут', meaning: 'here', example: '“Where can I sit?” You point beside you.' },
  there: { print: 'там', marked: 'там', meaning: 'there', example: '“Where’s the bus stop?” You point across the street.' },
  yes: { print: 'так', marked: 'так', meaning: 'yes', example: '“Is Mom home?”' },
} as const;

export const typingWords = ['here', 'there', 'yes', 'dad', 'mom'] as const;

// Guides share the pen path’s coordinate space. Each tuple locates the number
// (x, y) and the arrow along that stroke (x, y, clockwise degrees from right).
export const letters = [
  {
    key: 'm', upper: 'М', lower: 'м', video: 'Ez95H4ibuJo', note: 'Like m in “map”. Start 1 and 2 at the top left.',
    motion: 'Draw a vertical line down. Lift your hand. From the top left, slope down to the middle, then up to the top right. Draw the right side straight down.',
    cue: 'map', guides: [[7,15,12,48,90], [24,15,23,41,50], [52,15,52,48,90]],
    strokes: ['M12 28 V62', 'M12 28 L32 52 L52 28', 'M52 28 V62'],
  },
  {
    key: 'a', upper: 'А', lower: 'а', video: 'hvB3VpcR3ZE', note: 'The vowel in “father”. Print has a hook on top. In the guide, draw an oval and a line.',
    motion: 'From the upper right, curve left and around the oval. Lift, then draw the right side down.',
    cue: 'father', guides: [[27,15,22,32,144], [48,15,46,48,90]],
    strokes: ['M46 35 C39 24 17 26 15 46 S36 66 46 53', 'M46 28 V62'],
  },
  {
    key: 't', upper: 'Т', lower: 'т', video: 'm-jcLR_gK0k', note: 'Like t in “stop”. Hand near your lips? No big puff. Keep the bar just under the dotted line.',
    motion: 'Draw the top bar from left to right, then a vertical line down from its center.',
    cue: 'stop', guides: [[10,15,22,29,0], [33,15,32,48,90]],
    strokes: ['M12 29 H52', 'M32 29 V62'],
  },
  {
    key: 'o', upper: 'О', lower: 'о', video: 'gJFxRIPRZbI', note: 'Try the o in “more” without the r. Round your lips and hold it steady.',
    motion: 'Start at the top and draw an oval counterclockwise.',
    cue: 'more', guides: [[32,15,18,37,120]],
    strokes: ['M32 28 A16 17 0 1 0 32 62 A16 17 0 1 0 32 28'],
  },
  {
    key: 'u', upper: 'У', lower: 'у', video: 'VB1O6PmtYRU', note: 'Looks like English y. Say “oo” as in “food”. The capital stops on the line. The small letter dips below.',
    motion: 'Start at the top left and slope down to the right. From the top right, draw a longer stroke down to the left, past the line.',
    cue: 'food', guides: [[13,15,21,43,62], [51,15,43,43,118]],
    strokes: ['M13 28 L32 63', 'M51 28 L25 77 Q22 82 15 81'],
  },
  {
    key: 'k', upper: 'К', lower: 'к', video: 'J7sGEI4-xJo', note: 'Like k in “sky”. Hold a hand near your lips. No big puff. Keep the upright short.',
    motion: 'Draw a vertical line. From the top right, draw a diagonal to its center. Add a diagonal down to the right.',
    cue: 'sky', guides: [[14,15,16,48,90], [48,15,35,35,150], [25,31,37,52,41]],
    strokes: ['M16 28 V62', 'M47 28 L16 46', 'M25 41 L49 62'],
  },
] as const;

// Decoding only. Keep the answers out of the learner’s model words.
export const firstTry = [
  { key: 'poppy', print: 'мак', meaning: 'poppy' },
  { key: 'comma', print: 'ко́ма', meaning: 'comma' },
] as const;

export const rows = [
  ['у', 'к', '', '', ''],
  ['', 'а', '', '', 'о'],
  ['', 'м', '', 'т'],
];

// Capital models share the baseline of their lowercase partners.
export const capitals = {
  m: { strokes: ['M12 12 V62','M12 12 L32 44 L52 12','M52 12 V62'], guides: [[3,10,12,39,90],[25,10,24,31,58],[61,10,52,39,90]] },
  a: { strokes: ['M32 12 L10 62','M32 12 L54 62','M19 43 H45'], guides: [[20,10,21,36,114],[44,10,43,36,66],[6,44,32,43,0]] },
  t: { strokes: ['M10 12 H54','M32 12 V62'], guides: [[1,12,24,12,0],[44,26,32,40,90]] },
  o: { strokes: ['M32 12 A21 25 0 1 0 32 62 A21 25 0 1 0 32 12'], guides: [[32,24,13,26,117]] },
  u: { strokes: ['M10 12 L32 45','M54 12 L26 55 Q21 64 11 61'], guides: [[1,10,21,28,56],[63,10,43,29,123]] },
  k: { strokes: ['M13 12 V62','M52 12 L13 40','M29 29 L54 62'], guides: [[3,10,13,36,90],[62,10,35,24,144],[39,39,46,52,53]] },
} as const;

export type Sound = 'ma' | 'ta' | 'to' | 'jenkala-mom' | 'jenkala-dad' | 'shtooka-there' | keyof typeof words | typeof letters[number]['key'] | typeof firstTry[number]['key'];

export interface Clip {
  word: keyof typeof words;
  clip: string;
  track: string;
  source: string;
  seconds: [number, number];
}
