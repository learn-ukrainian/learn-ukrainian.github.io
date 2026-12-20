export const alphabet = 'https://www.ukrainianlessons.com/ukrainian-alphabet/';
export const needs = 'https://www.ukrainianlessons.com/ph-needs/';
export const essential = 'https://www.ukrainianlessons.com/ph-essential/';
export const commons = (text: string) =>
  'https://commons.wikimedia.org/wiki/File:Uk-' + encodeURIComponent(text) + '.ogg';

export const words = {
  mom: { print: 'мама', marked: 'ма́ма', meaning: 'mom', example: 'Who’s on the first card?' },
  dad: { print: 'тато', marked: 'та́то', meaning: 'dad', example: 'Who’s on the second card?' },
  here: { print: 'тут', marked: 'тут', meaning: 'here', example: 'Where is the circle? Beside me.' },
  there: { print: 'там', marked: 'там', meaning: 'there', example: 'Where is the circle? Across the table.' },
  yes: { print: 'так', marked: 'так', meaning: 'yes', example: 'Did I point to the right circle?' },
} as const;

export const letters = [
  {
    key: 'a', upper: 'А', lower: 'а', video: 'hvB3VpcR3ZE', note: 'Can you feel your mouth open? This vowel sounds like the start of “ah”.',
    motion: 'The oval starts at the top right. It curves left and around. A straight line down makes the stem on the right. In books, а can have a hook above the oval.',
    strokes: ['M46 35 C39 22 17 26 15 46 S36 71 46 53', 'M46 28 V63'],
  },
  {
    key: 'm', upper: 'М', lower: 'м', video: 'Ez95H4ibuJo', note: 'Your lips close for this hum. It’s like the start of “moon”.',
    motion: 'The first line goes straight down. The next stroke starts again at the top left. It dips about two thirds of the way down. Then it rises to the top right. The final stroke goes straight down from there.',
    strokes: ['M12 27 V63', 'M12 27 L32 52 L52 27', 'M52 27 V63'],
  },
  {
    key: 't', upper: 'Т', lower: 'т', video: 'm-jcLR_gK0k', note: 'A short, crisp sound like the t in “stop”.',
    motion: 'The top stroke goes from left to right. The next starts at its center and goes straight down.',
    strokes: ['M12 28 H52', 'M32 28 V63'],
  },
  {
    key: 'o', upper: 'О', lower: 'о', video: 'gJFxRIPRZbI', note: 'Rounded lips, one steady sound. The recording is your model. The o in “port” comes close for some speakers.',
    motion: 'The pencil starts at the top. It curves left, down and around to the start.',
    strokes: ['M34 27 C8 24 8 65 32 64 S55 26 34 27'],
  },
  {
    key: 'u', upper: 'У', lower: 'у', video: 'VB1O6PmtYRU', note: 'It looks like English y. Its vowel sounds close to the middle of “food”.',
    motion: 'The first stroke slopes down from the top left. The second starts at the top right. It slopes left and continues below the line.',
    strokes: ['M13 28 L32 63', 'M51 28 L25 77 Q22 82 15 81'],
  },
  {
    key: 'k', upper: 'К', lower: 'к', video: 'J7sGEI4-xJo', note: 'A short sound like the k in “sky”.',
    motion: 'First a line straight down. From the top right, a stroke slants toward its middle. The last arm starts near the join. It slopes down to the right.',
    strokes: ['M16 28 V63', 'M47 28 L16 46', 'M25 41 L49 63'],
  },
] as const;

export const anna = {
  here: '21_tut', there: '22_tam', yes: '5_tak',
} as const;
export type Sound = keyof typeof words | typeof letters[number]['key'] | 'ma' | 'ta' | 'to';
