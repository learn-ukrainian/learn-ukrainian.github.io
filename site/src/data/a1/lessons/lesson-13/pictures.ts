import type { DrawnScene, LessonPicture } from '../../../../trail-post/lesson/lesson';

// Keep the two portraits from lesson 10 even when the lessons are built separately.
const ink = '#472a23';
const paper = '#fff4d9';
const red = '#bd4021';
const green = '#176353';
const blue = '#2265a2';
const skin = '#f4be90';
const c = (name: string) => `var(--art-${name})`;
const at = (x: number, y: number, body: string, scale = 1, turn = 0) =>
  `<g transform="translate(${x} ${y}) rotate(${turn}) scale(${scale})">${body}</g>`;
const path = (d: string, fill = 'none', width = 2.6, stroke = ink) =>
  `<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"/>`;
const box = (x: number, y: number, w: number, h: number, fill: string, r = 0, width = 2.6) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" stroke="${ink}" stroke-width="${width}"/>`;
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
  nina: { coat: blue, hair: '#5b2b22', style: 'bob' },
} as const;
function person(who: keyof typeof people) {
  const { coat, hair, style } = people[who];
  const back = {
    long: path('M-31 6Q-38 -42 0 -42Q38 -42 31 6L36 52H-36Z', hair),
    bob: path('M-33 18Q-40 -43 0 -43Q40 -43 33 18Q20 28 0 26Q-20 28 -33 18Z', hair),
  }[style];
  const top = {
    long: path('M-27 2Q-32 -37 0 -37Q32 -37 27 2Q22 -12 6 -22Q-8 -6 -27 2Z', hair),
    bob: path('M-28 -2Q-30 -38 0 -38Q30 -38 28 -2Q14 -13 0 -13Q-14 -13 -28 -2Z', hair),
  }[style];
  return back
    + path('M-50 100Q-52 44 -16 38H16Q52 44 50 100Z', coat)
    + path('M-10 22V40Q0 52 10 40V22Z', skin)
    + path('M-16 38Q0 62 16 38', 'none', 5, paper)
    + path('M-26 -8Q-26 -36 0 -36Q26 -36 26 -8V4Q22 30 0 30Q-22 30 -26 4Z', skin)
    + top + dot(-10, 0, 2.8) + dot(10, 0, 2.8)
    + path('M0 2L-2 9H2', 'none', 1.8) + path('M-8 16Q0 23 8 16', 'none', 2.2);
}
const text = (x: number, y: number, size: number, words: string) =>
  `<text x="${x}" y="${y}" text-anchor="middle" font-family="Arial, 'Noto Sans', sans-serif" font-size="${size}" font-weight="700" fill="${ink}">${words}</text>`;

const map = box(0, 0, 100, 72, paper, 4)
  + path('M0 10Q50 73 100 48', 'none', 10, '#72bdbf')
  + path('M14 54V24H54V12H81V35H63', 'none', 4, red)
  + dot(14, 54, 6, green) + dot(63, 35, 6, red);
const phone = (screen: string) => box(-39, -65, 78, 130, ink, 12)
  + box(-34, -56, 68, 105, paper, 6, 0) + dot(0, 56, 4, paper) + screen;

export const cover: DrawnScene = {
  width: 600, height: 360,
  alt: 'Olena shows Nina the map on her phone. Nina holds up her own screen beside it.',
  svg: box(2, 2, 596, 356, c('sky'), 28)
    + dot(475, 62, 33, c('glow')) + dot(487, 52, 29, c('sky'))
    + repeat(6, i => at(54 + i * 87, 30 + (i % 3) * 23,
      path('M0 -9L2 -2L8 0L2 2L0 9L-2 2L-8 0L-2 -2Z', c('star'), 0)))
    + repeat(7, i => at(5 + i * 84, 125 - (i % 3) * 13,
      box(0, 0, 84, 120, i % 2 ? c('wall') : c('plaster'))
      + path('M0 0L42 -38L84 0Z', c('roof'))
      + box(12, 14, 22, 38, c('window'), 6) + box(50, 14, 22, 38, c('window'), 6)))
    + at(135, 120, person('olena'), 2.05, 7) + at(465, 120, person('nina'), 2.05, -7)
    + box(3, 277, 594, 80, c('ground'), 24)
    + at(244, 266, map, 1.15, 5)
    + at(231, 210, phone(at(-30, -32, map, 0.6) + dot(0, 29, 9, green)), 1.12, -9)
    + at(369, 210, phone(at(0, -21, person('nina'), 0.46) + text(0, 41, 18, '••••')), 1.12, 9)
    + path('M113 273Q142 244 187 238L199 226Q209 220 213 233L217 265Q215 283 170 291Z', skin)
    + path('M487 273Q458 244 413 238L401 226Q391 220 387 233L383 265Q385 283 430 291Z', skin),
};

export function contact(ending: string): LessonPicture {
  return picture(box(8, 6, 284, 168, ink, 21) + box(16, 14, 268, 152, paper, 16, 0)
    + at(80, 57, person('nina'), 0.88)
    + text(201, 49, 23, 'Ніна') + text(201, 82, 19, 'мобільний')
    + text(201, 128, 26, '••• ' + ending),
  `Nina in blue. Her contact reads Ніна, мобільний. The last four digits are ${ending === '••••' ? 'covered' : ending}.`);
}

const tile = box(0, 0, 48, 52, green, 9)
  + dot(24, 17, 9, paper) + path('M8 44Q9 28 24 28Q39 28 40 44Z', paper, 0);
export function tray(count: number): LessonPicture {
  const slots = Array.from({ length: 10 }, (_, i) => i < count);
  return picture(box(3, 3, 294, 134, paper, 13) + slots.map((full, i) =>
    at(14 + i % 5 * 56, 13 + Math.floor(i / 5) * 61, full ? tile : box(0, 0, 48, 52, '#e1d2b5', 9, 1))
  ).join(''), [slots.slice(0, 5), slots.slice(5)].map(row => row.map(full => full ? 'contact' : 'empty').join(', ')).join('. Next row, '), 300, 140);
}
