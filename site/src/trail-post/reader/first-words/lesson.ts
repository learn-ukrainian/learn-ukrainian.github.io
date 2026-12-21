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

// Each numbered guide has a label x and the stroke’s starting x/y in the copy SVG.
export const letters = [
  {
    key: 'm', upper: 'М', lower: 'м', video: 'Ez95H4ibuJo', note: 'Like the m in “map”. Keep the sides straight.',
    motion: 'Draw a vertical line down. Lift your hand. From the top left, slope down to the middle, then up to the top right. Draw the right side straight down.',
    starts: [[3,12,28], [21,12,28], [52,52,28]],
    strokes: ['M12 28 V62', 'M12 28 L32 52 L52 28', 'M52 28 V62'],
  },
  {
    key: 'a', upper: 'А', lower: 'а', video: 'hvB3VpcR3ZE', note: 'Like the vowel in “father”. Draw an oval with a stroke down the right.',
    motion: 'Draw an oval, then a vertical stroke on the right.',
    starts: [[30,46,35], [55,46,28]],
    strokes: ['M46 35 C39 24 17 26 15 46 S36 66 46 53', 'M46 28 V62'],
  },
  {
    key: 't', upper: 'Т', lower: 'т', video: 'm-jcLR_gK0k', note: 'Like the t in “stop”. Draw the bar first.',
    motion: 'Draw the top bar from left to right, then a vertical line down from its center.',
    starts: [[12,12,29], [32,32,29]],
    strokes: ['M12 29 H52', 'M32 29 V62'],
  },
  {
    key: 'o', upper: 'О', lower: 'о', video: 'gJFxRIPRZbI', note: 'Round your lips for a steady “oh”. Don’t let it turn into “oo”.',
    motion: 'Start at the top and draw an oval counterclockwise.',
    starts: [[32,32,28]],
    strokes: ['M32 28 A16 17 0 1 0 32 62 A16 17 0 1 0 32 28'],
  },
  {
    key: 'u', upper: 'У', lower: 'у', video: 'VB1O6PmtYRU', note: 'It looks like English y, but it always sounds like “oo” in “food”.',
    motion: 'Start at the top left and slope down to the right. From the top right, draw a longer stroke down to the left, past the line.',
    starts: [[13,13,28], [51,51,28]],
    strokes: ['M13 28 L32 63', 'M51 28 L25 77 Q22 82 15 81'],
  },
  {
    key: 'k', upper: 'К', lower: 'к', video: 'J7sGEI4-xJo', note: 'Like the k in “sky”. Keep both slants between the lines.',
    motion: 'Draw a vertical line. From the top right, draw a diagonal to its center. Add a diagonal down to the right.',
    starts: [[9,16,28], [50,47,28], [29,25,41]],
    strokes: ['M16 28 V62', 'M47 28 L16 46', 'M25 41 L49 62'],
  },
] as const;

// Decoding only. Keep these out of the model words and teacher cues.
export const firstTry = [
  { key: 'poppy', print: 'мак', meaning: 'poppy' },
  { key: 'comma', print: 'ко́ма', meaning: 'comma' },
] as const;

export type Sound = keyof typeof words | typeof letters[number]['key'] | typeof firstTry[number]['key'];

export interface Clip {
  word: keyof typeof words;
  clip: string;
  track: string;
  source: string;
  seconds: [number, number];
}
