import type { DrawnScene, LessonPicture } from '../../../../trail-post/lesson/lesson';

// Original drawings for the evening course. The people and the badges keep their looks in every picture.
const ink = '#472a23';
const paper = '#fff4d9';
const red = '#bd4021';
const green = '#176353';
const blue = '#2265a2';
const gold = '#efab32';
const skin = '#f4be90';
const c = (name: string) => `var(--art-${name})`;
const at = (x: number, y: number, body: string, scale = 1, turn = 0) =>
  `<g transform="translate(${x} ${y}) rotate(${turn}) scale(${scale})">${body}</g>`;
const path = (d: string, fill = 'none', width = 2.6, stroke = ink) =>
  `<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"/>`;
const box = (x: number, y: number, w: number, h: number, fill: string, r = 0, width = 2.6) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" stroke="${ink}" stroke-width="${width}"/>`;
const plain = (x: number, y: number, w: number, h: number, fill: string) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}"/>`;
const dot = (x: number, y: number, r: number, fill = ink, width = 0) =>
  `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${ink}" stroke-width="${width}"/>`;
const repeat = (n: number, draw: (i: number) => string) => Array.from({ length: n }, (_, i) => draw(i)).join('');
const picture = (body: string, alt: string, width = 300, height = 180): LessonPicture => ({
  alt, src: 'data:image/svg+xml,' + encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width * 2}" height="${height * 2}" viewBox="0 0 ${width} ${height}">${body}</svg>`,
  ),
});

/** Head and shoulders on a base at y = 100; the face is about 50 wide. */
const people = {
  olena: { coat: red, hair: '#7a4a21', style: 'long' },
  andrii: { coat: green, hair: '#33241c', style: 'short' },
  nina: { coat: blue, hair: '#5b2b22', style: 'bob' },
  other: { coat: gold, hair: '#c98a3d', style: 'bun' },
} as const;
function person(who: keyof typeof people) {
  const { coat, hair, style } = people[who];
  const back = {
    long: path('M-31 6Q-38 -42 0 -42Q38 -42 31 6L36 52H-36Z', hair),
    bob: path('M-33 18Q-40 -43 0 -43Q40 -43 33 18Q20 28 0 26Q-20 28 -33 18Z', hair),
    bun: dot(0, -44, 14, hair, 2.6),
    short: '',
  }[style];
  const top = {
    long: path('M-27 2Q-32 -37 0 -37Q32 -37 27 2Q22 -12 6 -22Q-8 -6 -27 2Z', hair),
    bob: path('M-28 -2Q-30 -38 0 -38Q30 -38 28 -2Q14 -13 0 -13Q-14 -13 -28 -2Z', hair),
    bun: path('M-27 0Q-33 -37 0 -37Q33 -37 27 0Q20 -20 0 -22Q-20 -20 -27 0Z', hair),
    short: path('M-27 0Q-35 -38 -2 -38Q33 -40 27 0Q22 -8 19 -20Q0 -12 -19 -20Q-22 -8 -27 0Z', hair),
  }[style];
  return back
    + path('M-50 100Q-52 44 -16 38H16Q52 44 50 100Z', coat)
    + path('M-10 22V40Q0 52 10 40V22Z', skin)
    + (style === 'short' ? path('M-16 38L0 56L16 38', 'none', 5, paper) + path('M0 56V98', 'none', 5, paper)
      : path('M-16 38Q0 62 16 38', 'none', 5, paper))
    + path('M-26 -8Q-26 -36 0 -36Q26 -36 26 -8V4Q22 30 0 30Q-22 30 -26 4Z', skin)
    + top + dot(-10, 0, 2.8) + dot(10, 0, 2.8)
    + path('M0 2L-2 9H2', 'none', 1.8) + path('M-8 16Q0 23 8 16', 'none', 2.2)
    + (style === 'bun' ? path('M-20 0a10 9 0 1 0 20 0a10 9 0 1 0 -20 0M0 0a10 9 0 1 0 20 0a10 9 0 1 0 -20 0', 'none', 2) : '');
}

const text = (x: number, y: number, size: number, words: string) =>
  `<text x="${x}" y="${y}" text-anchor="middle" font-family="Arial, 'Noto Sans', sans-serif" font-size="${size}" font-weight="700" fill="${ink}">${words}</text>`;
/** A name badge, 250 × 140. The dots of the ribbon are the only ornament, so the names stay easy to read. */
const badge = (lines: readonly string[], ribbon = red) =>
  box(0, 0, 250, 140, paper, 10) + path('M1 30V11Q1 1 11 1H239Q249 1 249 11V30Z', ribbon)
  + box(105, 9, 40, 10, '#38251e', 5, 0) + repeat(4, i => dot(24 + 20 * i, 15, 3, gold) + dot(166 + 20 * i, 15, 3, gold))
  + path('M22 82H228M22 124H228', 'none', 1.4, '#b79a78')
  + lines.map((line, i) => text(125, 73 + 42 * i, 30, line)).join('');

const sun = `<g class="art-day">${`<circle cx="104" cy="112" r="21" fill="${c('glow')}"/>`}</g>`
  + `<path class="art-night" d="M112 88A24 24 0 1 0 128 124A20 20 0 0 1 112 88Z" fill="${c('glow')}"/>`;
/** The two badges as they lie on the desk. Letters in the page can be hidden for practice. */
export const pair: DrawnScene = {
  width: 580, height: 170, alt: 'Two badges with the same first name. One has the surname Коваленко, the other Мельник.',
  svg: at(20, 14, badge(['Ніна', 'Коваленко'])) + at(310, 14, badge(['Ніна', 'Мельник'], green)),
};
const sky = plain(0, 0, 300, 180, '#95d5cb');
export const couple = picture(
  sky + path('M0 128Q76 74 150 116Q232 70 300 112V180H0Z', '#789747', 0) + at(96, 82, person('olena'), 1.05) + at(208, 78, person('andrii'), 1.05),
  'A woman with long hair in red and a man in green',
);
export function contact(ending: string): LessonPicture {
  return picture(box(8, 6, 284, 168, ink, 21) + box(16, 14, 268, 152, paper, 16, 0)
    + at(80, 57, person('nina'), 0.88)
    + text(201, 49, 23, 'Ніна') + text(201, 82, 19, 'мобільний')
    + text(201, 128, 26, '••• ' + ending),
  `Nina in blue. Her contact reads Ніна, мобільний. The last four digits are ${ending === '••••' ? 'covered' : ending}.`);
}

// The faces and badge from lesson 10 and the masked contact from 13 travel with
// the review. Those lessons can still be edited and published independently.
export const cover: DrawnScene = {
  width: 600, height: 400,
  alt: 'Nina in blue holds two badges behind the desk. A woman in round glasses has just arrived. Olena waves from the classroom.',
  svg: [
    plain(0, 0, 600, 400, c('wall')),
    repeat(10, i => plain(16 + i * 62, 0, 3, 346, c('stone'))),
    box(30, 42, 154, 179, c('sky'), 5, 6), sun,
    path('M33 176Q85 138 122 163L181 132V218H33Z', c('hill'), 0),
    repeat(3, i => at(42 + i * 45, 164 - 10 * i, box(0, 0, 33, 54 + 10 * i, c('milk'))
      + path('M-3 0L17 -16L36 0Z', c('roof')) + box(12, 9, 10, 15, c('window')))),
    path('M108 45V218M34 134H181', 'none', 6, '#63342b'),
    box(394, 27, 180, 335, c('bark'), 3, 5), box(407, 40, 154, 320, c('deep')),
    path('M490 41V62', 'none', 4, paper), path('M463 84Q490 41 517 84Z', gold),
    at(473, 148, person('olena'), .94),
    path('M509 200Q527 221 531 160', 'none', 19, red),
    path('M523 160L510 146Q507 138 515 141L522 146L518 125Q519 118 524 124L529 139L529 119Q533 113 536 121L536 140L542 125Q549 121 548 130L541 156Q538 165 523 160Z', skin, 2),
    at(256, 150, person('nina'), 1.53),
    path('M0 266H460L544 336H0Z', c('stone'), 4),
    box(-4, 336, 548, 70, c('bark')), plain(0, 349, 544, 4, gold),
    repeat(11, i => at(23 + i * 48, 378, path('M-13 0L0 -13L13 0L0 13Z', gold, 0) + dot(0, 0, 5, red))),
    at(169, 231, badge(['Ніна']), .39, -10), at(253, 213, badge(['Ніна'], green), .39, 9),
    dot(178, 260, 12, skin, 2), dot(342, 261, 12, skin, 2),
    at(74, 287, badge([]), .28, 8),
    at(414, 255, person('other'), 1.68),
    path('M395 326Q459 369 495 392', 'none', 10, green),
  ].join(''),
};

const portrait = (who: keyof typeof people, alt: string) =>
  picture(sky + at(150, 73, person(who), 1.18), alt);
export const host = portrait('nina', 'The host in blue');
export const visitor = portrait('other', 'The visitor in gold with round glasses');

export const ten = picture(repeat(10, i =>
  at(6 + (i % 5) * 59, i < 5 ? 13 : 60, badge([], i % 2 ? green : red), .21)), 'Two rows of five blank badges', 300, 103);

export const faces: DrawnScene = {
  width: 600, height: 180, alt: 'The host in blue on the left and the visitor in gold with round glasses on the right.',
  svg: sky + at(300, 0, sky) + at(150, 73, person('nina'), 1.18) + at(450, 73, person('other'), 1.18),
};

export const pins: DrawnScene = {
  width: 300, height: 180, alt: 'A flag by країна and a round pin by університет on a sketch map.',
  svg: box(6, 8, 288, 164, '#e0ecd9', 7) + path('M10 80Q74 96 107 49T224 40L292 22M84 169L93 89L247 135L292 100', 'none', 12, paper)
  + path('M148 9Q201 55 146 84T132 170', 'none', 8, '#64adbf')
  + path('M43 90V29L113 42L43 59Z', red) + dot(43, 91, 4)
  + path('M217 106L209 83A22 22 0 1 1 225 83Z', blue) + dot(217, 63, 8, paper)
  + text(63, 119, 18, 'країна') + text(215, 136, 18, 'університет'),
};

export const notes = ['Good evening!', 'Добрий вечір!'].map((greeting, i) =>
  picture(box(8, 14, 284, 152, paper, 7) + box(118, 5, 64, 18, i ? gold : green, 2)
    + text(150, 80, 27, greeting) + path('M37 125H263', 'none', 3, blue),
  'A note reading “' + greeting + '” with a blank line below it.'));

export const work = [
  picture(sky + at(74, 71, person('other')) + at(158, 53, box(0, 0, 119, 86, blue, 5)
    + box(12, -8, 108, 84, paper, 3) + repeat(4, i => plain(23, 8 + 14 * i, 80, 2, green))), 'The visitor with her course notes'),
  picture(sky + box(135, 22, 151, 110, green, 4) + path('M158 60H259M158 84H219', 'none', 5, paper)
    + at(74, 71, person('nina')), 'The host beside a classroom board'),
];

export const desk = picture(
  plain(0, 0, 400, 221, '#efd09d') + at(17, 15, box(0, 0, 84, 99, blue, 5)
    + repeat(6, i => box(-4, 6 + 15 * i, 12, 6, paper, 3)) + box(17, 21, 54, 25, paper, 2), 1, -4)
  + at(139, 14, box(0, 0, 11, 109, gold, 2) + path('M0 109L6 130L11 109Z', paper) + dot(6, 128, 2), 1, 10)
  + at(168, 12, box(0, 0, 13, 118, blue, 5) + box(-3, 0, 19, 41, green, 4) + path('M1 118L7 127L12 118Z', ink), 1, -7)
  + at(227, 22, box(0, 0, 116, 121, green, 5) + repeat(3, i => box(103, 10 + i * 34, 30, 30, paper, 2)
    + text(118, 31 + i * 34, 20, 'АБВ'[i])) + path('M15 1V120', 'none', 4, gold), 1, -5)
  + at(52, 140, box(0, 0, 97, 77, red, 6) + path('M8 8H89V69H8Z', 'none', 3, gold) + dot(48, 37, 17, gold), 1, -6)
  + at(236, 136, box(0, 0, 90, 68, paper, 2) + dot(42, 26, 13, ink) + path('M18 57Q42 21 68 57Z', ink), 1, 8),
  'A spiral notebook, a pencil, a pen, a dictionary with alphabet tabs, a red book and an old photograph.', 400, 221);

export const ear = picture(
  dot(150, 90, 78, '#95d5cb') + path('M121 81C103 4 230 21 183 97C170 112 176 149 148 147Q127 145 128 121', skin, 6)
    + path('M136 74C137 44 179 56 166 81Q161 91 149 91Q161 107 146 116M94 69Q110 89 94 109M78 59Q101 89 78 119', 'none', 5),
  'An ear beside two sound waves.');
