import { HANDWRITING_SLANT, layoutHandwriting } from '../../../../components/letterStrokes';
import type { DrawnScene, LessonPicture } from '../../../../trail-post/lesson/lesson';

// Original drawings for the library club. The people and the badges keep their looks in every picture.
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
function person(who: 'olha' | 'nazar') {
  const guest = who === 'olha';
  const hair = guest ? '#723928' : '#352628';
  const gaze = guest ? 3 : -3;
  return (guest ? path('M-31 6Q-38 -42 0 -42Q38 -42 31 6L36 54Q0 68 -36 54Z', hair) : '')
    + path('M-50 100Q-52 44 -16 38H16Q52 44 50 100Z', guest ? red : blue)
    + path('M-10 22V40Q0 52 10 40V22Z', skin)
    + (guest ? path('M-16 38Q0 62 16 38', 'none', 5, paper)
      : path('M-16 38L0 56L16 38M0 56V98', 'none', 5, paper))
    + path('M-26 -8Q-26 -36 0 -36Q26 -36 26 -8V4Q22 30 0 30Q-22 30 -26 4Z', skin)
    + (guest ? path('M-27 2Q-32 -37 0 -37Q32 -37 27 2Q22 -12 6 -22Q-8 -6 -27 2Z', hair)
      : path('M-27 0Q-35 -38 -2 -38Q33 -40 27 0Q22 -8 19 -20Q0 -12 -19 -20Z', hair))
    + at(gaze, 0, dot(-10, 0, 2.8) + dot(10, 0, 2.8) + path('M0 2L-2 9H2', 'none', 1.8)
      + path('M-8 16Q0 23 8 16', 'none', 2.2))
    + (guest ? dot(-25, 13, 3.4, gold, 1.3) : path('M-17 -7Q-12 -11 -7 -8M5 -8Q10 -12 15 -8', 'none', 2));
}

const text = (x: number, y: number, size: number, words: string) =>
  `<text x="${x}" y="${y}" text-anchor="middle" font-family="Arial, 'Noto Sans', sans-serif" font-size="${size}" font-weight="700" fill="${ink}">${words}</text>`;
/** A name badge, 250 × 140. The dots of the ribbon are the only ornament, so the names stay easy to read. */
const badge = (lines: readonly string[], ribbon = red) =>
  box(0, 0, 250, 140, paper, 10) + path('M1 30V11Q1 1 11 1H239Q249 1 249 11V30Z', ribbon)
  + box(105, 9, 40, 10, '#38251e', 5, 0) + repeat(4, i => dot(24 + 20 * i, 15, 3, gold) + dot(166 + 20 * i, 15, 3, gold))
  + path('M22 82H228M22 124H228', 'none', 1.4, '#b79a78')
  + lines.map((line, i) => text(125, 73 + 42 * i, 30, line)).join('');

const notebook = box(0, 0, 78, 96, green, 6) + path('M11 1V95M65 1V95', 'none', 3, gold)
  + box(21, 21, 34, 20, paper, 2, 1.5) + path('M25 29H51M25 35H44', 'none', 1, blue);
const guestList = box(0, 0, 172, 102, paper, 4)
  + box(58, -5, 56, 13, gold, 3, 2)
  + repeat(2, i => at(0, 40 * i, box(12, 21, 15, 15, paper, 2, 1.5)
    + text(72, 38, 24, 'Ольга') + path('M116 36H158', 'none', 3, '#917560')));
const pencil = box(0, 0, 86, 11, gold, 2, 1.7) + path('M0 0L-14 5L0 11Z', paper, 1.7)
  + path('M-9 4L-14 5L-9 7Z', ink, 1) + box(76, 0, 10, 11, red, 2, 1);
const shelf = repeat(2, row => at(0, 66 * row,
  repeat(10, i => {
    const h = 36 + (i * 13 + row * 7) % 23;
    return box(i * 16, 60 - h, 16, h, [green, gold, red, paper, blue][(row + i) % 5], 2, 1.5)
      + path(`M${i * 16 + 3} 50h10`, 'none', 2, ink);
  }) + box(-6, 60, 172, 8, '#af6644', 2)));

/** A close view of the list leaves the surnames unreadable until Olha answers. */
export const cover: DrawnScene = {
  width: 600, height: 400,
  alt: 'At a library desk, Olha holds a green notebook. Nazar has a pencil by two entries beginning with Ольга.',
  svg: [
    plain(0, 0, 600, 400, c('wall')),
    at(25, 23, shelf), at(415, 23, shelf),
    plain(219, 18, 162, 143, '#343968'),
    path('M352 33A20 20 0 1 0 369 61A22 22 0 0 1 352 33Z', paper, 0),
    dot(239, 45, 2.6, paper), dot(319, 80, 2, paper), dot(266, 61, 2, paper),
    path('M219 128L249 104L276 128L298 106L330 129L355 110L381 134V161H219Z', '#18213e', 0),
    path('M238 134h10m12 0h8m26 0h8m54 2h10', 'none', 6, gold),
    path('M219 18H381V161H219ZM300 18V161M219 93H381', 'none', 7, '#63342b'),
    at(159, 177, person('olha'), 1.71), at(439, 194, person('nazar'), 1.56),
    plain(0, 280, 600, 120, c('bark')), path('M0 280H600', 'none', 4),
    path('M0 376H600M0 386H600', 'none', 2, c('gold')),
    at(130, 266, notebook, 1.14, -13),
    path('M113 295Q119 288 130 295L148 311Q152 328 130 329Q103 322 113 295Z', skin),
    at(249, 280, guestList, 1.03, -3), at(423, 322, pencil, 1.17, -25),
    path('M455 310Q451 296 465 288Q481 280 492 294Q510 312 484 322Q471 326 455 310Z', skin),
  ].join(''),
};
const arrow = (y: number) => path(`M2 ${y}H22M15 ${y - 7}L23 ${y}L15 ${y + 7}`, 'none', 5, red);
const marked = (lines: string[], row: 0 | 1, ribbon: string, alt: string) =>
  picture(at(30, 8, badge(lines, ribbon)) + arrow(row ? 114 : 72), alt, 300, 158);
/** One badge starts with the first name, the other with the surname. The arrow shows the line in question. */
export const fields = {
  nameFirst: (row: 0 | 1) => marked(['Ольга', 'Мельник'], row, red, `Badge with Ольга above Мельник. The arrow points to the ${row ? 'bottom' : 'top'} line.`),
  surnameFirst: (row: 0 | 1) => marked(['Мельник', 'Назар'], row, blue, `Badge with Мельник above Назар. The arrow points to the ${row ? 'bottom' : 'top'} line.`),
};

const sky = plain(0, 0, 300, 180, '#95d5cb');
export const clubPhoto = picture(
  plain(0, 0, 300, 180, '#f7dda4') + at(93, 0, shelf, 0.72)
    + at(64, 72, person('olha'), 1.06) + at(232, 80, person('nazar'), 1.02)
    + plain(0, 128, 300, 52, '#995432') + at(49, 121, notebook, 0.6, -8) + at(151, 119, guestList, 0.56, 2),
  'Olha with a green notebook on the left and Nazar with the guest list on the right.',
);
/** A pear-shaped dome of a Kyiv church on its drum, with the lantern and the cross above it. */
const dome = (w: number) =>
  box(-w * 0.62, -w * 0.7, w * 1.24, w * 0.9, paper, 0, 2)
  + path(`M${-w * 0.7} ${-w * 0.7}C${-w * 1.25} ${-w * 1.5} ${-w * 0.35} ${-w * 1.75} ${-w * 0.2} ${-w * 2.2}H${w * 0.2}C${w * 0.35} ${-w * 1.75} ${w * 1.25} ${-w * 1.5} ${w * 0.7} ${-w * 0.7}Z`, gold, 2)
  + path(`M${-w * 0.2} ${-w * 2.2}Q${-w * 0.42} ${-w * 2.6} 0 ${-w * 2.85}Q${w * 0.42} ${-w * 2.6} ${w * 0.2} ${-w * 2.2}Z`, gold, 1.8)
  + path(`M0 ${-w * 2.85}V${-w * 3.5}M${-w * 0.2} ${-w * 3.2}H${w * 0.2}`, 'none', 2);
export const tiles = {
  metro: picture(sky + plain(0, 150, 300, 30, '#f9e3ae')
    + path('M84 150V92Q84 78 98 78H202Q216 78 216 92V150Z', '#f9e3ae') + path('M102 150V96H198V150Z', '#172e2c')
    + path('M112 150L134 104H166L188 150Z', '#6ca4b9') + path('M118 138H182M124 126H176M129 115H171', 'none', 3)
    + path('M116 66L132 16L150 48L168 16L184 66H168L163 46L150 68L137 46L132 66Z', '#65be86'), 'Stairs going down under a big green letter М'),
  restaurant: picture(plain(0, 0, 300, 180, '#9b4b28') + dot(150, 94, 66, paper, 3) + dot(150, 94, 46, '#f7dda4', 2)
    + path('M126 98Q130 72 154 78Q180 76 176 102Q160 116 138 110Q126 108 126 98Z', green) + dot(144, 92, 7, red, 1.6) + dot(162, 98, 7, gold, 1.6)
    + path('M58 32V64Q58 72 50 72Q42 72 42 64V32M50 32V152', 'none', 7, paper) + path('M248 152V32Q230 52 236 92H248', paper, 5, paper), 'A plate of food between a fork and a knife'),
  country: picture(plain(0, 0, 300, 180, '#fff1cf') + path('M74 20V172', 'none', 8, '#9b4b28')
    + path('M78 26Q128 10 172 28Q214 44 252 28V82Q214 98 172 82Q128 66 78 82Z', blue) + path('M78 82Q128 66 172 82Q214 98 252 82V136Q214 152 172 136Q128 120 78 136Z', '#f3c332') + dot(74, 16, 7, gold, 2.6), 'A flag with a blue half above a yellow half'),
  capital: picture(sky + dot(252, 38, 18, gold) + path('M0 126Q80 84 150 112Q220 84 300 122V180H0Z', '#387a62')
    + box(84, 84, 132, 58, paper) + repeat(3, i => path(`M${104 + i * 38} 128V110Q${112 + i * 38} 100 ${120 + i * 38} 110V128Z`, green, 1.8))
    + at(103, 84, dome(14)) + at(197, 84, dome(14)) + at(150, 84, dome(21))
    + plain(0, 142, 300, 38, blue) + repeat(6, i => path(`M${16 + i * 48} ${156 + (i % 2) * 10}q9 6 20 0`, 'none', 3, paper)), 'Golden domes of Kyiv above the river'),
  sea: picture(plain(0, 0, 300, 92, '#91d6db') + dot(62, 44, 22, gold) + plain(0, 92, 300, 88, blue)
    + repeat(10, i => path(`M${10 + (i % 5) * 60} ${118 + Math.floor(i / 5) * 32}q11 7 24 0`, 'none', 3, paper))
    + path('M138 116H234L214 138H156Z', red) + path('M184 108V26L138 108ZM194 108V46L228 108Z', paper), 'A sailing boat on open water'),
};

const byPen = (word: string) => {
  const { strokes, width } = layoutHandwriting(word);
  return at(-width / 2 + 16, 0, `<g transform="${HANDWRITING_SLANT}" fill="none" stroke="#12305c" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round">`
    + strokes.map(({ d, x }) => `<path transform="translate(${x} 0)" d="${d}"/>`).join('') + '</g>');
};
/** A badge in the school hand: the learner reads it here and writes one on paper. */
export const handwritten: DrawnScene = {
  width: 420, height: 230, alt: 'Olha’s badge in joined handwriting, with the first name above the surname',
  svg: at(20, 12, box(0, 0, 380, 206, paper, 12) + path('M1 34V13Q1 1 13 1H367Q379 1 379 13V34Z', red) + box(170, 11, 40, 11, '#38251e', 5, 0)
    + path('M30 110H350M30 182H350', 'none', 1.4, '#99bad9') + at(190, 50, byPen('Ольга')) + at(190, 122, byPen('Мельник'))),
};
