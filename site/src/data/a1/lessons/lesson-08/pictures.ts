import { HANDWRITING_SLANT, layoutHandwriting, letterImage } from '../../../../components/letterStrokes';
import type { DrawnScene, LessonPicture } from '../../../../trail-post/lesson/lesson';

const ink = '#38251e';
const paper = '#fff4d9';
const red = '#b63824';
const teal = '#176353';
const gold = '#f1b238';
const at = (x: number, y: number, drawing: string, scale = 1, angle = 0) =>
  `<g transform="translate(${x} ${y}) rotate(${angle}) scale(${scale})">${drawing}</g>`;
const line = (d: string, fill = 'none', stroke = ink, width = 3) =>
  `<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"/>`;
const dot = (x: number, y: number, r: number, fill = ink) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
const box = (x: number, y: number, w: number, h: number, fill: string, r = 0) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}"/>`;
const repeat = (n: number, draw: (i: number) => string) => Array.from({ length: n }, (_, i) => draw(i)).join('');
const picture = (body: string, alt: string, width = 300, height = 180): LessonPicture => ({
  alt, src: 'data:image/svg+xml,' + encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width * 2}" height="${height * 2}" viewBox="0 0 ${width} ${height}">${body}</svg>`,
  ),
});

function sitter(coat: string, hair: string, style: 'bun' | 'beard' | 'fringe') {
  return (style === 'bun' ? dot(15, -28, 16, hair) : '')
    + line('M-34 74 Q-33 24 0 25 Q33 24 34 74 Z', coat)
    + line('M-16 30 L0 47 L16 30 M0 47 V72', 'none', paper, 5)
    + line('M-26 -5 Q-26 -35 0 -35 Q26 -35 26 -6 V6 Q24 32 0 32 Q-26 30 -26 -5Z', '#f7be84')
    + (style === 'fringe' ? line('M-27 4 Q-36 -36 2 -36 Q34 -36 27 3 L16 -14 L13 -6 L2 -16 L-7 -7 L-14 -14Z', hair)
      : line('M-26 3 Q-37 -36 0 -36 Q32 -39 26 3 Q16 -5 11 -22 Q-4 -9 -21 -9Z', hair))
    + dot(-10, 0, 3) + dot(10, 0, 3)
    + (style === 'beard' ? line('M-24 6 Q0 25 24 6 Q23 35 0 35 Q-23 34 -24 6Z', hair) : '')
    + line('M-6 13 Q0 19 6 13', 'none', style === 'beard' ? paper : ink, 2);
}
const mother = sitter(red, '#6d3423', 'bun');
const father = sitter(teal, ink, 'beard');
const child = sitter(gold, '#9d4c27', 'fringe');
const cat = line('M18 18 Q43 24 36 -6', 'none', '#bd5d25', 9)
  + line('M-20 27 Q-22 -8 0 -8 Q22 -8 22 27Z', '#df7628')
  + line('M-22 -10 L-22 -35 L-9 -24 Q0 -27 10 -24 L22 -35 V-7 Q21 10 0 10 Q-22 8 -22 -10Z', gold)
  + dot(-10, -12, 3) + dot(10, -12, 3) + dot(0, -6, 2)
  + line('M-5 -3 L-27 -6 M5 -3 L27 -6 M-5 0 L-26 4 M5 0 L26 4', 'none', ink, 1.5);
const sky = box(0, 0, 300, 180, '#95d5cb') + dot(240, 40, 26, gold)
  + line('M0 113 Q75 35 147 106 Q235 50 300 94 V180 H0Z', '#789747', 'none');
const water = box(0, 118, 300, 62, '#236c94') + repeat(8, i =>
  at(i * 35, 136 + (i % 3) * 13, line('M0 0 Q12 6 27 0', 'none', paper)));
const crown = (fill: string) => line('M-25 -20 L-28 -48 L-13 -35 L0 -54 L13 -35 L28 -48 L25 -20 Q0 -28 -25 -20Z', fill);
const violet = '#8a6fa8';
const blue = '#236c94';
// At the party every child wears a paper crown. Mariia is the one in blue.
const guests = [sitter('#ebcc94', ink, 'fringe') + crown(teal), sitter(violet, '#6d3423', 'bun') + crown(paper)];
const mariia = sitter(blue, '#9d4c27', 'fringe') + crown(gold);
const first = sky + at(44, 73, mother) + at(114, 73, father) + at(172, 101, guests[0], .52) + at(214, 101, guests[1], .52)
  + at(262, 96, mariia, .62) + at(262, 126, cat, .56)
  + line('M243 124 Q247 141 262 141 Q277 141 281 124', 'none', ink, 10) + line('M243 124 Q247 141 262 141 Q277 141 281 124', 'none', blue, 6)
  + box(0, 142, 300, 38, '#ebcc94');
// Mariia’s mum from behind: hair in place of the face, and one arm held out to the children.
const back = line('M-18 42 Q-36 46 -48 58', 'none', ink, 15) + line('M-18 42 Q-36 46 -48 58', 'none', red, 11) + dot(-51, 61, 6, '#f7be84') + line('M-31 78 Q-33 26 0 25 Q33 26 31 78 Z', red)
  + line('M-26 -5 Q-26 -35 0 -35 Q26 -35 26 -6 V6 Q24 33 0 33 Q-26 30 -26 -5Z', '#6d3423') + dot(0, -30, 15, '#5a2a1c')
  + line('M-15 6 Q-10 22 0 25 M15 6 Q10 22 0 25', 'none', '#5a2a1c', 2);
const flower = (x: number, y: number, fill: string) => line(`M${x} ${y} v14`, 'none', '#3f6b35', 2) + dot(x, y, 4.5, fill) + dot(x, y, 1.6, paper);
const second = sky + line('M0 128 Q80 108 160 122 Q230 134 300 116 V180 H0Z', '#a9b85f', 'none')
  + line('M66 128 Q84 140 101 127 M133 127 Q148 140 164 124 M190 130 L195 134', 'none', '#f7be84', 5)
  + at(246, 74, back) + at(48, 103, mariia, .56, -8) + at(117, 101, guests[1], .56, 7) + at(177, 98, guests[0], .56, -6)
  + box(0, 146, 300, 34, '#789747') + repeat(10, i => flower(14 + i * 30, 150 + (i % 3) * 6, [red, gold, violet][i % 3]));
const motherCrop = sky + at(145, 78, mother, 1.35);
const friends = sky + at(85, 84, sitter('#236c94', '#934923', 'fringe'), 1.25) + at(216, 84, sitter(teal, ink, 'bun'), 1.25);
const shop = sky + box(14, 33, 272, 138, '#c96736') + box(23, 45, 254, 117, '#ffe4a0')
  + repeat(5, i => box(32 + 49 * i, 75, 39, i === 2 ? 87 : 65, teal))
  + repeat(11, i => box(18 + 24 * i, 33, 24, 37, i % 2 ? red : paper, 6))
  + at(273, 141, child, .48);
const city = sky + repeat(9, i => box(i * 35, 83 - (i % 3) * 14, 32, 62, i % 2 ? '#c35633' : paper))
  + repeat(3, i => at(79 + 35 * i, i === 1 ? 44 : 60,
    box(-16, 0, 32, 70, paper) + line('M-17 0 Q-20 -9 0 -25 Q20 -9 17 0Z', gold) + box(-5, 9, 10, 20, teal, 5)))
  + water + line('M0 106 H300 M15 133 Q68 78 123 133 Q180 78 236 133 Q270 96 300 121', 'none', ink, 6);
const sea = box(0, 0, 300, 180, '#91d6db') + dot(236, 49, 26, gold) + box(0, 88, 300, 65, '#236c94')
  + water + line('M78 104 H182 L159 124 H98Z', red) + line('M130 96 V18 L76 96Z M139 96 V36 L177 96Z', paper);
const small = sky + box(0, 132, 300, 48, '#dbad78') + at(95, 123, cat, .55)
  + line('M162 37 H232 L219 142 H177Z', red) + line('M230 54 Q287 39 266 86 L223 105', 'none', red, 12);
const portrait = sky + at(145, 108, cat, 1.85) + line('M117 129 L170 142 L171 124 L117 144Z', red);

export const prints = {
  family: picture(first, 'From left to right, a woman in red, a man in green with a beard and three children in paper crowns. The child in blue on the far right is holding a ginger kitten.'),
  other: picture(second, 'In a garden a woman in red, seen from behind, is leading three children in paper crowns by the hand. The child in blue is on the far left.'),
  mother: picture(motherCrop, 'The woman in red from the photograph'),
  friends: picture(friends, 'Two friends, one in blue and one in green'),
  cat: picture(portrait, 'A ginger cat with a red bow'),
  small: picture(small, 'A kitten beside a much taller mug'),
  shop: picture(shop, 'A shop with five tall sections behind a striped awning'),
  city: picture(city, 'A view of Kyiv with golden domes and a bridge over the river'),
  sea: picture(sea, 'A single sailing boat on the open sea'),
};
export function pointed(x: number, y: number, alt: string, angle = 0) {
  return picture(first + at(x, y, line('M-11 0 H11 L0 16Z', red, paper), 1, angle), alt);
}

const print = (body: string) => box(-9, -9, 318, 202, paper) + body;
export const cover: DrawnScene = {
  width: 600, height: 400, alt: 'Overhead view of a café table with loose photographs, a blank card and a pen beside a cup of coffee.',
  svg: box(0, 0, 600, 400, 'var(--art-ground)') + repeat(6, i => line(`M0 ${i * 73}h600`, 'none', 'var(--art-wall)', 7))
    + at(66, 131, print(city), .87, -13) + at(210, 14, print(sea), .81, 8)
    + at(48, 36, print(first), .84, 6) + at(239, 211, box(0, 0, 304, 171, paper, 7), 1, -6)
    + at(504, 187, line('M0 0 L15 0 V144 L8 164 L0 144Z', teal) + box(0, 29, 15, 7, gold) + box(0, 138, 15, 7, gold), 1, 21)
    + dot(131, 301, 83, teal) + dot(131, 301, 72, paper) + dot(131, 301, 65, red)
    + line('M172 289 Q223 280 181 329', 'none', paper, 13) + dot(131, 301, 55, paper) + dot(131, 301, 45, ink)
    + line('M101 285 Q115 256 148 274', 'none', '#bc7c49', 6),
};

// The apostrophe stands above the break in the pen line. Each side keeps the school's own joins.
function writing(text: string) {
  const { strokes } = layoutHandwriting(text);
  return `<g transform="${HANDWRITING_SLANT}" fill="none" stroke="#12305c" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round">`
    + strokes.map(({ d, x }) => `<path transform="translate(${x} 0)" d="${d}"/>`).join('') + '</g>';
}
export function written(text: string) {
  if (text !== 'ім’я') return letterImage(text);
  const x = layoutHandwriting('ім').width;
  return picture(box(0, 0, 160, 92, '#fff') + line('M0 60H160', 'none', '#9bc3e6', 1)
    + writing('ім') + at(x - 9, 0, writing('я')) + at(x - 12, 19, line('M0 0 Q4 3 -3 10', 'none', '#12305c')), '', 160, 92).src;
}

export const card: DrawnScene = {
  width: 620, height: 192, alt: 'On the ruled card the name and city from Mariia’s model are on separate lines. Beside it is a blank card.',
  svg: box(0, 0, 300, 192, '#fff', 8) + box(320, 0, 300, 192, paper, 8)
    + [39, 67, 133, 161].map(y => line(`M0 ${y}h300`, 'none', '#99bad9', 1.5)).join('')
    + at(28, 7, writing('Марія')) + at(28, 101, writing('Київ')),
};

export const doors: DrawnScene = {
  width: 600, height: 230, alt: 'Café at closing time. The left door has a reversible sign, the middle door has an arrow and the right door has a toilet symbol.',
  svg: box(0, 0, 600, 230, 'var(--art-wall)') + [38, 243, 430].map(x =>
    box(x, 35, 126, 181, teal, 4) + box(x + 10, 48, 106, 114, paper) + dot(x + 108, 183, 7, gold)).join('')
    + line('M64 98 L100 62 L139 98') + box(58, 95, 86, 46, red, 4)
    + line('M267 110 H346 L319 88 M346 110 L319 132', 'none', teal, 9)
    + dot(467, 76, 10, ink) + dot(516, 76, 10, ink) + line('M467 101 V144 M516 101 V144 M451 114 H483 M500 114 H532', 'none', ink, 11)
    + repeat(20, i => box(i * 30, 0, 30, 28, i % 2 ? red : paper, 5)),
};
