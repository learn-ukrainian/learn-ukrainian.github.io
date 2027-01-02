import { HANDWRITING_HEIGHT, HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import type { DrawnScene, PrintScene } from '../../../../trail-post/lesson/lesson';

const ink = '#292938', cream = '#fff3d4', gold = '#eda938', red = '#b73e32', teal = '#146860', blue = '#285a91';
const at = (x: number, y: number, body: string, scale = 1) =>
  `<g transform="translate(${x} ${y}) scale(${scale})">${body}</g>`;
const dot = (x: number, y: number, r: number, fill = ink) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
const line = (d: string, fill = 'none', stroke = ink, width = 3) =>
  `<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${width}" stroke-linejoin="round" stroke-linecap="round"/>`;
const box = (x: number, y: number, w: number, h: number, fill: string, r = 4) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}"/>`;
const picture = (body: string, h = 240, w = 400) => `data:image/svg+xml,${encodeURIComponent(
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}">${body}</svg>`,
)}`;

// Andrii has a blue jacket, Mariia a red scarf and Nina round glasses.
function person(id: number, gaze = 0) {
  const skin = ['#efaa75', '#f7be8a', '#b26b4a', '#e89a6a'][id % 4];
  const hair = [ink, '#7b382a', ink, '#633429', '#c4b5a2'][id % 5];
  const coat = [blue, teal, red, '#55496f', '#934432', '#387457', '#785116'][id % 7];
  const long = id % 4 === 1;
  return (long ? line('M-29 -6 Q-25 -56 10 -36 Q33 -32 31 16 L42 47 H-37Z', hair) : '')
    + line('M-48 83 Q-47 34 -13 31 L13 31 Q47 34 48 83Z', coat)
    + line('M-11 20 V32 L0 48 11 32 V20', skin)
    + line('M-12 30 L0 48 -13 55 -23 34Z M12 30 L0 48 13 55 23 34Z', cream, ink, 2)
    + dot(-25, 2, 6, skin) + dot(25, 2, 6, skin)
    + line('M-26 -8 Q-24 -36 2 -33 Q27 -30 26 -6 L24 9 Q20 29 1 29 Q-22 26 -25 6Z', skin)
    + (id % 4 === 2 ? dot(15, -33, 17, hair) : '')
    + line(long ? 'M-27 4 Q-34 -42 2 -38 Q34 -38 28 9 Q18 1 11 -23 Q0 -10 -24 -8Z'
      : 'M-25 2 Q-38 -19 -20 -30 L-26 -35 Q-9 -34 3 -39 Q33 -40 26 3 L19 -19 Q1 -11 -21 -16Z', hair)
    + at(gaze, 0, dot(-10, -2, 2.6) + dot(10, -2, 2.6)
      + line('M1 0 L-1 6 H2 M-6 13 Q1 19 8 12', 'none', ink, 2)
      + (id % 3 === 2 ? `<g stroke="${ink}" stroke-width="2">${dot(-11, -2, 9, 'none')}${dot(11, -2, 9, 'none')}</g>` + line('M-2 -2H2') : ''))
    + (id === 1 ? line('M-16 29 Q-4 38 16 28 L22 40 -8 48 -20 38Z M-8 48 L-4 78 8 76 1 46', red) : '')
    + (id % 4 === 0 ? line('M-22 6 Q-18 29 0 29 Q21 27 23 6 L15 14 Q0 32 -16 13Z', hair, hair, 1) : '');
}

const book = line('M0 16 Q-12 7 -33 10 V-18 Q-12 -21 0 -12 Q13 -21 33 -18 V10 Q12 7 0 16Z', cream)
  + line('M0 -12V16 M-25 -8L-9 -6 M9 -6L25 -8 M-25 0L-9 2 M9 2L25 0', 'none', teal, 2);
const tools = {
  teachers: book,
  doctors: line('M-21 -23 V-6 A12 12 0 0 0 3 -6 V-23 M-9 6 Q-8 29 11 22 Q23 19 19 -3', 'none', ink, 5)
    + dot(-21, -22, 5) + dot(3, -22, 5) + dot(19, -6, 10) + dot(19, -6, 6, cream),
  students: box(-24, -23, 48, 47, blue) + box(-17, -23, 4, 47, gold) + box(-8, -14, 25, 11, cream)
    + line('M-10 22L20 -6', gold, red, 6),
  engineers: line('M-36 15 H36 M-31 14 Q-1 -39 31 14 M-31 23V-12 M31 23V-12 M-18 0V15 M0 -10V15 M18 0V15', 'none', teal, 5),
  programmers: box(-31, -22, 62, 42, ink) + line('M-36 22H36 M-9 -10L-21 -1 -9 8 M9 -10L21 -1 9 8 M4 -13L-4 11', 'none', cream, 4),
  drivers: dot(0, 0, 29) + dot(0, 0, 22, gold) + line('M-24 -5L0 2 24 -5 M0 2V25', 'none', ink, 7) + dot(0, 0, 9),
  journalists: line('M-9 -5V5 Q-9 20 9 20 Q27 20 27 5V-5 M9 20V28 M-5 28H23', 'none', ink, 4)
    + box(-2, -30, 22, 43, ink, 11) + line('M1 -19H12 M1 -12H12 M1 -5H12', 'none', cream, 2),
};

// Keep the speakers and visitors distinct, with the badges in the same order as the recording.
const pairs = {
  teachers: [0, 1], doctors: [3, 6], students: [4, 5], engineers: [7, 9],
  programmers: [8, 10], drivers: [12, 13], journalists: [11, 14],
} satisfies Record<keyof typeof tools, [number, number]>;

export function portrait(job: keyof typeof tools) {
  const [first, second] = pairs[job];
  return picture(box(0, 0, 400, 240, '#f8dfaf') + box(0, 0, 400, 20, teal)
    + dot(95, 119, 80, cream) + dot(305, 119, 80, cream)
    + at(95, 110, person(first, 3), 1.4) + at(305, 110, person(second, -3), 1.4)
    + box(0, 218, 400, 22, teal) + dot(200, 145, 55, gold) + at(200, 145, tools[job], 1.2));
}

export function photo(count: number, index: number) {
  const back = Math.floor(count / 2);
  const people = Array.from({ length: count }, (_, i) => {
    const row = i < back ? back : count - back;
    const column = i < back ? i : i - back;
    return at(200 + (column - (row - 1) / 2) * 75, i < back ? 58 : 165,
      person((i + index) % 15), 0.76);
  });
  return {
    src: picture(box(0, 0, 400, 240, '#f4daac') + box(24, 10, 352, 166, teal)
      + line('M20 184H380', 'none', ink, 7) + people.join('') + box(0, 225, 400, 15, '#95452d')),
    alt: count ? `Group photo. Back row ${back}, front row ${count - back}.` : 'The empty classroom.',
  };
}

export const cover: DrawnScene = {
  width: 600, height: 400,
  alt: 'Nina points at a photograph on her phone. Andrii leans over to see. Behind him Mariia comes through the door with a bag of books.',
  svg: box(0, 0, 600, 400, 'var(--art-wall)') + box(15, 15, 350, 217, teal)
    + line('M44 195 Q110 84 190 139 T336 80 M44 209H330', 'none', '#92bca1', 4)
    + box(393, 12, 192, 360, '#803c2e') + box(407, 26, 164, 330, 'var(--art-sky)')
    + dot(523, 78, 35, 'var(--art-glow)') + box(409, 211, 160, 145, cream)
    + at(490, 156, person(1, -4), 1.77)
    + line('M440 327L452 388H502L518 305', teal)
    + line('M412 286 Q404 204 469 274', 'none', '#833322', 9)
    + at(451, 273, book, 1.28) + line('M385 268L497 281 485 385 370 372Z', gold)
    + line('M406 279 Q395 351 471 286', 'none', red, 7)
    + at(295, 139, person(0, -4), 2.7) + at(87, 172, person(2, 4), 2.68)
    + box(0, 366, 600, 34, '#7e3b2d')
    + `<g transform="rotate(-10 200 245)">${box(162, 183, 77, 134, ink, 11)}${box(168, 193, 65, 103, cream)}
      ${at(185, 231, person(0), .32)}${at(216, 231, person(1), .32)}${dot(200, 305, 5, cream)}</g>`
    + line('M80 361Q93 319 141 300L175 245Q183 236 190 246L175 277L197 272Q210 273 204 289L185 320L149 333L129 365Z', '#b26b4a')
    + line('M291 366L249 333Q224 334 209 321L205 306L228 298L236 271Q253 267 262 309L335 366Z', '#efaa75'),
};

const entrancePrint = (sky: string, glow: string) => ({
  alt: 'A university entrance beside two No smoking notices. The first reads Не курити! and the second Не палити!',
  src: picture(box(0, 0, 540, 215, sky) + dot(68, 61, 43, glow)
    + box(15, 83, 260, 124, red) + line('M4 86L146 15 287 86Z', cream)
    + dot(146, 58, 18, teal) + line('M146 44 V58 L155 63', 'none', cream, 3)
    + [29, 86, 189, 244].map(x => box(x, 90, 17, 107, cream)).join('')
    + box(119, 112, 55, 85, teal) + line('M146 114V197', 'none', cream)
    + box(4, 198, 282, 17, ink) + box(295, 16, 236, 184, '#794031')
    + ['Не курити!', 'Не палити!'].map((sign, i) => box(306, 29 + i * 86, 214, 72, cream)
      + `<text x="413" y="${75 + i * 86}" text-anchor="middle" fill="${ink}" font-family="sans-serif" font-weight="bold" font-size="32">${sign}</text>`).join(''), 215, 540),
});

export const entrance: PrintScene = {
  day: entrancePrint('#97d6de', '#ffe6a4'),
  night: entrancePrint('#2c436b', '#fcf2cc'),
};

const minibus = {
  src: picture(box(0, 0, 400, 300, cream) + box(12, 12, 376, 51, teal)
    + '<g font-family="sans-serif" font-size="34" text-anchor="middle" fill="#292938">'
    + '<text x="200" y="49" fill="#fff3d4">профе́сія</text><text x="200" y="105">воді́й</text>'
    + '<text x="200" y="280">робо́та</text></g>' + box(20, 118, 360, 119, '#89cdcc')
    + box(20, 203, 360, 34, '#ab8972') + line('M70 208V145Q69 132 85 132H275L313 180H331V208Z', gold)
    + [80, 128, 176, 224].map(x => box(x, 142, 41, 32, teal)).join('')
    + line('M274 143L299 174H274Z', teal, teal) + line('M73 187H328', 'none', red, 6)
    + [116, 288].map(x => dot(x, 207, 18) + dot(x, 207, 8, cream)).join(''), 300),
  alt: 'A driver’s card headed професія, with водій below it and робота under a picture of a minibus.',
};

export const driverCard: PrintScene = { day: minibus, night: minibus };

const sample = layoutHandwriting('Я студентка.');
export const caption: DrawnScene = {
  width: sample.width, height: HANDWRITING_HEIGHT,
  alt: 'Я студентка. in joined handwriting',
  svg: box(0, 0, sample.width, HANDWRITING_HEIGHT, '#fff')
    + line(`M0 60H${sample.width}`, 'none', '#9bc3e6', 1)
    + `<g transform="${HANDWRITING_SLANT}">`
    + sample.strokes.map(({ x, d }) => at(x, 0, line(d, 'none', '#12305c', d.endsWith('h.1') ? 5 : 2.8))).join('')
    + '</g>',
};
